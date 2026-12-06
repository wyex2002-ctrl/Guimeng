"""Preserve live LuaJIT 2.0 registers across JMP snapshot boundaries."""

from argparse import ArgumentParser
from collections import defaultdict
from hashlib import sha256
from pathlib import Path

from bytecode_relocate import BRANCHES, replace_instructions
from ljtool import Proto, rc4
from patch_v139 import ad
from patch_v201 import set_string
from patch_v372 import ARCHIVE_CIPHER, bump_versions, module_packet, update_database_tag
from patch_v392 import HERE, edit_source
from patch_v423 import OUTPUT as BASE
from register_gaps_v406 import Flow, captures, initialisers, span
from resource_tools import decode
from test_v296 import COND_OPS


BASE_SHA = '20f672bae953487fd65b6757e2fbe9531df3d10c4ecee77251532a872361a45e'
OUTPUT = HERE / 'game_v424.res'
OLD, NEW = b'1.423', b'1.424'
MODULES = range(2, 86, 2)


class JumpLiveness(Flow):
    def successors(self, pc, op):
        edges = super().successors(pc, op)
        if op in ('CALL', 'CALLM', 'ITERC', 'ITERN'):
            # The callee uses the stack at and above the call base. Reads
            # beyond that call do not keep those pre-call values alive.
            overwritten = span(self.fields[pc][0], self.proto.frame)
            return [(target, writes | overwritten, limit) for target, writes, limit in edges]
        return edges

    def read_mask(self, pc, op):
        reads = super().read_mask(pc, op)
        if op == 'FNEW':
            # A recursive local can capture the slot the closure itself fills.
            return reads & ~(1 << self.fields[pc][0])
        if op in ('CALLM', 'CALLMT', 'RETM', 'TSETM') and pc > 1:
            close, producer = pc - 1, pc - 2
            if (self.pred[pc] == [close] and self.ops[close] == 'UCLO'
                    and self.pred[close] == [producer]
                    and self.ops[producer] in ('VARG', 'CALL', 'CALLM')
                    and self.fields[producer][1] == 0):
                # Closing upvalues between the producer and consumer leaves
                # the freshly produced multireturn segment intact.
                return reads & span(0, self.fields[producer][0])
        return reads


def prepare_proto(mid, proto):
    if (mid, proto.idx) != (34, 27):
        return proto
    proto = Proto(proto.raw, proto.idx)
    helper, = (pc for pc, instruction in enumerate(proto.bc)
               if instruction == ad('FNEW', 20, 63) and proto.bc[pc + 2] == ad('KPRI', 22, 1))
    # Ordinary icon drawing passes false to the helper. Its optional
    # advanced-draw values are unused and have not all been populated here.
    for offset, dest, source in ((5, 25, 12), (6, 26, 13), (7, 27, 14)):
        assert proto.bc[helper + offset] == ad('MOV', dest, source)
        proto.bc[helper + offset] = ad('KPRI', dest, 0)
    return Proto(proto.rebuild(), proto.idx)


def jump_changes(flow):
    """Return verified boundary changes, dead-slot padding and unproven edges."""
    if 'JMP' not in flow.ops:
        return {}, {}, []
    physical = flow.missing(recorder=False)
    live = JumpLiveness(flow.proto, flow.captured).live()
    opened = flow.open_captures()
    jumps, padding, uncertain = {}, {}, []
    sources = defaultdict(list)
    for pc, edges in enumerate(flow.edges):
        if physical[pc] is None:
            continue
        for target, written, boundary in edges:
            if boundary is None:
                continue
            jump = pc + (flow.ops[pc] in COND_OPS)
            if flow.ops[jump] != 'JMP':
                continue
            dropped = (live[target] | opened[pc]) & span(boundary, flow.proto.frame) & ~written
            required = (dropped & ~physical[pc]).bit_length()
            if dropped & physical[pc]:
                uncertain.append((jump, target, dropped & physical[pc]))
            if required > boundary:
                jumps[jump] = max(jumps.get(jump, 0), required)
            sources[jump].append(pc)

    for jump, required in jumps.items():
        for pc in set(sources[jump]):
            holes = physical[pc] & span(flow.fields[jump][0], required)
            if holes:
                # Never overwrite an operand, open upvalue or possible value
                # used on either successor. Keep condition/JMP pairs adjacent.
                assert not holes & (live[pc] | opened[pc]), (flow.proto.idx, pc, holes)
                assert not pc or flow.ops[pc - 1] not in COND_OPS, (flow.proto.idx, pc)
                padding[pc] = holes
    return jumps, padding, uncertain


def fix_proto(flow, jumps, padding):
    proto = Proto(flow.proto.raw, flow.proto.idx)
    for pc, boundary in jumps.items():
        assert flow.fields[pc][0] < boundary <= proto.frame
        proto.bc[pc] = (proto.bc[pc] & ~0xff00) | (boundary << 8)
    if not padding:
        return Proto(proto.rebuild(), proto.idx)
    edits = {pc: [*initialisers(mask), proto.bc[pc]] for pc, mask in padding.items()}
    raw, mapping = replace_instructions(proto, edits)
    result = Proto(raw, proto.idx)
    # The relocator moves branches outside replacement fragments. The
    # original instruction at the end of a fragment can also be a JMP.
    for pc, fragment in edits.items():
        if flow.ops[pc] in BRANCHES:
            target = pc + 1 + (proto.bc[pc] >> 16) - 32768
            relocated = mapping[pc] + len(fragment) - 1
            delta = mapping[target] - relocated - 1
            assert -32768 <= delta < 32768
            result.bc[relocated] = (result.bc[relocated] & 65535) | ((delta + 32768) << 16)
    return Proto(result.rebuild(), proto.idx)


def edit_runtime(source):
    for marker in ('boot', 'save_ready'):
        source = edit_source(source, f'[{marker}] v=1.423', f'[{marker}] v=1.424')
    return edit_source(source, '-- Guimeng v1.423 runtime helper', '-- Guimeng v1.424 runtime helper')


def build(base_path, output):
    base = base_path.read_bytes()
    if sha256(base).hexdigest() != BASE_SHA:
        raise ValueError('Expected v1.423 as build input')
    outer, modules = decode(base, MODULES)
    root = outer.protos[0]
    original_packet = root.gc(12)
    changed = set()
    for mid, module in modules.items():
        for proto, captured in zip(module.protos, captures(module), strict=True):
            prepared = prepare_proto(mid, proto)
            flow = Flow(prepared, captured)
            jumps, padding, _ = jump_changes(flow)
            if jumps:
                module.protos[proto.idx] = fix_proto(flow, jumps, padding)
                changed.add(mid)
            elif prepared is not proto:
                module.protos[proto.idx] = prepared
                changed.add(mid)

    database, system = modules[12], modules[14]
    bump_versions(database, system, OLD, NEW)
    packet = module_packet(database)
    set_string(root, 12, packet)
    for mid in sorted(changed - {12, 14}):
        set_string(root, mid, module_packet(modules[mid]).hex().upper().encode('ascii'))
    offset = update_database_tag(
        system, outer, base, original_packet, packet, old_version=OLD, edit_runtime=edit_runtime,
        edit_core=lambda core: edit_source(core, "local GAME_PATCH_VER='1.423'", "local GAME_PATCH_VER='1.424'"),
    )
    set_string(root, 14, module_packet(system).hex().upper().encode('ascii'))
    body = outer.rebuild()
    start = len(body) + len(base[-10:]) - offset
    assert body[start:start + len(packet)] == packet
    result = rc4(body, ARCHIVE_CIPHER) + base[-10:]
    output.write_bytes(result)
    print(output, len(result), sha256(result).hexdigest())


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--base', type=Path, default=BASE)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    args = parser.parse_args()
    build(args.base, args.out)
