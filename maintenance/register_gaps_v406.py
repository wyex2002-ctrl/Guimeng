"""Find and initialise dead LuaJIT 2.0 call-frame slots without clearing live values."""

from collections import deque
from struct import iter_unpack

from bytecode_relocate import BRANCHES, replace_instructions
from ljdis import OPS
from ljtool import Proto
from patch_v139 import abc, ad, rebuild_proto
from test_v296 import COND_OPS, TERM_OPS, WRITES_A


CALLS = {'CALL', 'CALLM', 'CALLT', 'CALLMT', 'ITERC'}
MULTIPLE = {'CALLM', 'CALLMT'}
CONSUMERS = MULTIPLE | {'RETM', 'TSETM'}
MOVES = {'MOV', 'NOT', 'UNM', 'LEN', 'USETV', 'IST', 'ISF', 'ISTC', 'ISFC'}
REGCOMP = {'ISLT', 'ISGE', 'ISLE', 'ISGT', 'ISEQV', 'ISNEV'}


def span(start, end):
    return ((1 << end) - 1) ^ ((1 << start) - 1) if end > start else 0


def registers(mask):
    while mask:
        bit = mask & -mask
        yield bit.bit_length() - 1
        mask ^= bit


def captures(module):
    """Protect parent slots that a child can read through an open upvalue."""
    stack, owners = [], []
    for p in module.protos:
        masks = {}
        for i, constant in enumerate(p.kgc):
            if constant != ('child',):
                continue
            local = 0
            for (descriptor,) in iter_unpack('<H', stack.pop().uv):
                if descriptor & 0x8000:
                    local |= 1 << (descriptor & 0x3fff)
            masks[p.nkgc - 1 - i] = local
        owners.append(masks)
        stack.append(p)
    assert len(stack) == 1
    return owners


class Flow:
    def __init__(self, proto, captured):
        self.proto = proto
        self.full = span(0, proto.frame)
        self.ops = [OPS[word & 255] for word in proto.bc]
        self.fields = [(word >> 8 & 255, word >> 24, word >> 16 & 255, word >> 16)
                       for word in proto.bc]
        self.captured = captured
        self.edges = [self.successors(pc, op) for pc, op in enumerate(self.ops)]
        self.pred = [[] for _ in self.ops]
        for pc, edges in enumerate(self.edges):
            for successor, *_ in edges:
                self.pred[successor].append(pc)

    def successors(self, pc, op):
        a, b, c, d = self.fields[pc]
        dst = pc + 1 + d - 32768
        init = 0
        if op in TERM_OPS:
            return []
        if op in COND_OPS:
            # Compare bytecodes consume the following JMP. Its A field can
            # shrink the recorder on either outcome, before an optional copy.
            if pc + 1 < len(self.ops) and self.ops[pc + 1] == 'JMP':
                boundary, _, _, displacement = self.fields[pc + 1]
                copied = 1 << a if op in ('ISTC', 'ISFC') else 0
                return [(pc + 2 + displacement - 32768, copied, boundary), (pc + 2, 0, boundary)]
            return [(n, 0, None) for n in (pc + 1, pc + 2) if n < len(self.ops)]
        if op in ('JMP', 'UCLO', 'ISNEXT'):
            return [(dst, 0, a if op == 'JMP' else None)]
        if op in ('FORI', 'FORL', 'IFORL'):
            return [(pc + 1, (1 << (a + 3)) if op == 'FORI' else 0, None),
                    (dst, (1 << (a + 3)) if op != 'FORI' else 0, None)]
        if op in ('ITERL', 'IITERL'):
            return [(pc + 1, 0, None), (dst, 1 << (a - 1), None)]
        if op == 'KNIL':
            init = span(a, d + 1)
        elif op in ('CALL', 'CALLM', 'ITERC', 'ITERN', 'VARG'):
            init = span(a, a + (1 if b == 0 else max(0, b - 1)))
        elif op in WRITES_A and op != 'ISNEXT':
            init = 1 << a
        return [(pc + 1, init, a if op in ('LOOP', 'ILOOP') else None)] if pc + 1 < len(self.ops) else []

    def read_mask(self, pc, op):
        a, b, c, d = self.fields[pc]
        if op in MOVES:
            return 1 << d
        if op in REGCOMP:
            return (1 << a) | (1 << d)
        if op in COND_OPS or op in ('RET1', 'GSET'):
            return 1 << a
        if op in ('ADDVN', 'SUBVN', 'MULVN', 'DIVVN', 'MODVN',
                  'ADDNV', 'SUBNV', 'MULNV', 'DIVNV', 'MODNV', 'TGETS', 'TGETB'):
            return 1 << b
        if op in ('ADDVV', 'SUBVV', 'MULVV', 'DIVVV', 'MODVV', 'POW', 'TGETV'):
            return (1 << b) | (1 << c)
        if op == 'CAT':
            return span(b, c + 1)
        if op == 'TSETV':
            return (1 << a) | (1 << b) | (1 << c)
        if op in ('TSETS', 'TSETB'):
            return (1 << a) | (1 << b)
        if op == 'FNEW':
            return self.captured[d]
        if op in ('CALL', 'CALLT'):
            return span(a, a + (c if op == 'CALL' else d))
        if op in ('CALLM', 'CALLMT', 'RETM', 'TSETM'):
            return span(a - (op == 'TSETM'), self.proto.frame)
        if op in ('ITERC', 'ITERN', 'ISNEXT'):
            return span(a - 3, a)
        if op == 'RET':
            return span(a, a + d - 1)
        if op in ('FORI', 'FORL', 'IFORL'):
            return span(a, a + 3)
        if op in ('ITERL', 'IITERL'):
            return 1 << a
        return 0

    def live(self):
        live = [0] * len(self.ops)
        work = deque(range(len(live) - 1, -1, -1))
        reads = [self.read_mask(pc, op) for pc, op in enumerate(self.ops)]
        while work:
            pc = work.popleft()
            value = reads[pc]
            a, b, _, _ = self.fields[pc]
            for s, defined, _ in self.edges[pc]:
                if (s == pc + 1 and b == 0 and self.ops[pc] in ('CALL', 'CALLM', 'VARG')
                        and self.ops[s] in CONSUMERS):
                    # The consumer reads fresh dynamic results. Values used
                    # after it still participate in ordinary liveness.
                    value |= reads[s] & span(0, a) & ~defined
                    for after, output, _ in self.edges[s]:
                        value |= live[after] & ~(output | defined)
                else:
                    value |= live[s] & ~defined
            if value != live[pc]:
                live[pc] = value
                work.extend(self.pred[pc])
                work.extend(p - 1 for p in self.pred[pc] if p and self.ops[p] in CONSUMERS)
        return live

    def open_captures(self):
        """Slots a closure created on a path to this point can still read."""
        opened = [None] * len(self.ops)
        opened[0] = 0
        work = [0]
        while work:
            pc = work.pop()
            value = opened[pc]
            a, _, _, d = self.fields[pc]
            if self.ops[pc] == 'FNEW':
                value |= self.captured[d]
            elif self.ops[pc] == 'UCLO':
                value &= span(0, a)
            for s, _, _ in self.edges[pc]:
                if opened[s] is None or value & ~opened[s]:
                    opened[s] = value if opened[s] is None else value | opened[s]
                    work.append(s)
        return opened

    def missing(self, pad=None, recorder=True):
        pad = pad or {}
        missing = [None] * len(self.ops)
        missing[0] = self.full & ~span(0, self.proto.params)
        work = [0]
        while work:
            pc = work.pop()
            value = missing[pc] & ~pad.get(pc, 0)
            for s, defined, boundary in self.edges[pc]:
                gap = value
                if recorder and boundary is not None:
                    gap |= span(boundary, self.proto.frame)
                gap &= ~defined
                prior = missing[s]
                if prior is None or gap & ~prior:
                    missing[s] = gap if prior is None else prior | gap
                    work.append(s)
        return missing

    def gaps(self, missing, pad=None):
        pad = pad or {}
        for pc, op in enumerate(self.ops):
            if op in CALLS and missing[pc]:
                a = self.fields[pc][0]
                mask = missing[pc] & span(0, a) & ~pad.get(pc, 0)
                if mask:
                    yield pc, mask

    def live_jump_repairs(self, live, gaps):
        """Retain already initialised live values at jumps that drop them."""
        actual_missing = self.missing(recorder=False)
        wanted = [0] * len(self.ops)
        work = []
        for pc, gap in gaps:
            wanted[pc] = gap & live[pc] & ~actual_missing[pc]
            if wanted[pc]:
                work.append(pc)
        changes = {}
        while work:
            pc = work.pop()
            for prev in self.pred[pc]:
                if actual_missing[prev] is None:
                    continue
                for successor, defined, boundary in self.edges[prev]:
                    if successor != pc:
                        continue
                    reads = wanted[pc] & ~defined & live[prev] & ~actual_missing[prev]
                    if not reads:
                        continue
                    if boundary is not None:
                        jump = prev + (self.ops[prev] in COND_OPS)
                        if self.ops[jump] == 'JMP' and reads.bit_length() > boundary:
                            changes[jump] = max(changes.get(jump, 0), reads.bit_length())
                    if reads & ~wanted[prev]:
                        wanted[prev] |= reads
                        work.append(prev)
        return changes


def initialisers(mask):
    runs = []
    for reg in registers(mask):
        if runs and reg == runs[-1][1] + 1:
            runs[-1] = (runs[-1][0], reg)
        else:
            runs.append((reg, reg))
    return [ad('KNIL', lo, hi) if lo != hi else ad('KPRI', lo, 0) for lo, hi in runs]


def repair(proto, captured, reviewed=None):
    flow = Flow(proto, captured)
    prior = list(flow.gaps(flow.missing()))
    if not prior:
        return proto, {}, {}, {}
    live = flow.live()
    jumps = flow.live_jump_repairs(live, prior)
    if jumps:
        proto = Proto(proto.raw, proto.idx)
        for pc, boundary in jumps.items():
            assert boundary <= proto.frame
            proto.bc[pc] = (proto.bc[pc] & ~0xff00) | (boundary << 8)
        proto = Proto(rebuild_proto(proto), proto.idx)
        flow = Flow(proto, captured)
        prior = list(flow.gaps(flow.missing()))
    pad = dict(reviewed or {})
    opened = flow.open_captures()
    for pc, mask in prior:
        # The variable-argument call reads the previous instruction's result
        # count. Leave it adjacent to its producer.
        if flow.ops[pc] in MULTIPLE or (pc and flow.ops[pc - 1] in COND_OPS):
            continue
        safe = mask & ~(live[pc] | opened[pc])
        if safe:
            pad[pc] = pad.get(pc, 0) | safe
    if pad:
        edits = {pc: initialisers(mask) + [proto.bc[pc]] for pc, mask in pad.items()}
        raw, at = replace_instructions(proto, edits)
        repaired = Proto(raw, proto.idx)
        for pc, word in enumerate(proto.bc):
            qp = at[pc] + len(edits.get(pc, ())) - bool(pc in edits)
            if flow.ops[pc] in BRANCHES:
                old_target = pc + 1 + (word >> 16) - 32768
                new_word = repaired.bc[qp]
                assert new_word & 65535 == word & 65535
                assert qp + 1 + (new_word >> 16) - 32768 == at[old_target]
            else:
                assert repaired.bc[qp] == word
        assert repaired.uv == proto.uv and repaired.kgc == proto.kgc
        assert (repaired.flags, repaired.params, repaired.frame) == (proto.flags, proto.params, proto.frame)
        relocated = Flow(repaired, captured)
        assert set(relocated.gaps(relocated.missing())) == {
            (at[pc] + (len(edits[pc]) - 1 if pc in edits else 0), mask)
            for pc, mask in flow.gaps(flow.missing(pad), pad)
        }, proto.idx
    else:
        repaired = proto
    return repaired, {pc: list(registers(mask)) for pc, mask in pad.items()}, jumps, {
        pc: list(registers(mask)) for pc, mask in flow.gaps(flow.missing(pad), pad)
    }


def compact_render_hook(proto, captured):
    """Use the original renderer's next free slot for the pre-draw hook."""
    flow = Flow(proto, captured)
    start = 552
    assert flow.ops[start:start + 5] == ['FNEW', 'MOV', 'KPRI', 'CALL', 'TGETS']
    assert [flow.fields[pc][0] for pc in range(start, start + 5)] == [20, 21, 22, 20, 8]
    assert not (flow.live()[start] | flow.open_captures()[start]) & span(8, 11)
    assert not flow.read_mask(start, 'FNEW') & span(8, 11)
    proto = Proto(proto.raw, proto.idx)
    for pc, new_a in zip(range(start, start + 4), (8, 9, 10, 8), strict=True):
        proto.bc[pc] = (proto.bc[pc] & ~0xff00) | (new_a << 8)
    assert proto.bc[start + 3] == abc('CALL', 8, 1, 3)
    return Proto(rebuild_proto(proto), proto.idx)
