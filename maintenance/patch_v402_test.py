"""Route manual stack actions through the inventory guard in Laishi."""

from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path

from ljdis import OPS
from ljtool import rc4
from patch_v139 import ad
from patch_v201 import set_string
from patch_v289 import splice
from patch_v363 import transaction_fragment
from patch_v372 import ARCHIVE_CIPHER, bump_versions, module_packet, update_database_tag
from patch_v392 import HERE, edit_source
from patch_v401_test import OUTPUT as BASE
from resource_tools import decode

OUTPUT = HERE / 'game_v402_test.res'
BASE_SHA = '478325b601e012f3254f46ad11d64c137ba61b4b07afff780e4487815b8fc6df'
OLD, NEW = b'1.401', b'1.402'


def patch_controls(controls):
    for idx, entry, changes in ((11, (), ((174, 197, 202, 32),)),
                                (12, (0,), ((92, 114, 119, 16), (130, 152, 157, 16))),
                                (17, (0,), ()), (19, (0,), ())):
        p = controls.protos[idx]
        edits, branches = {}, []
        for first in (*entry, *(change[0] for change in changes)):
            assert OPS[p.bc[first] & 255] == 'GGET' and p.gc(p.bc[first] >> 16) == 'Ux雌'.encode('gbk')
            edits.update({pc: [] for pc in range(first, first + 6)})
        for _, check, legacy, register in changes:
            assert p.bc[check] == ad('IST', 0, register) and OPS[p.bc[legacy] & 255] == 'TSETS'
            edits[check] = [ad('ISEQP', register, 0), 0, p.bc[check]]
            branches.append((check, 1, legacy, register))
        controls.protos[idx] = splice(p, edits, branches)


def patch_split(database):
    p = database.protos[25]
    assert p.nbc == 58 and p.uv == b'\x05\xc0' and p.bc[39] == ad('UGET', 6, 0)
    reg = p.frame
    p.frame += 7
    code, jumps = transaction_fragment(p, 39, reg, 'split_stack', 'count', (reg + 6, 1, 0),
                                       prefix=[ad('UGET', reg + 6, 0)], rejected=0, skip_original=True)
    jumps = [(pc, offset, 57 if target == 40 else target, limit) for pc, offset, target, limit in jumps]
    database.protos[25] = splice(p, {39: code + [p.bc[39]]}, jumps)


def edit_core(core):
    core = edit_source(core, "local GAME_PATCH_VER='1.401'", "local GAME_PATCH_VER='1.402'")
    anchor = ' S.__gm_stack_count_v363=set_stack_count\n'
    return edit_source(core, anchor, anchor + (HERE / 'inventory_v402.lua').read_text(encoding='utf-8') + '\n')


def edit_runtime(source):
    source = edit_source(source, '-- Guimeng v1.401 runtime helper', '-- Guimeng v1.402 runtime helper')
    source = edit_source(source, "  if phase=='merge_stacks' then return S.__gm_merge_stacks_v388(name,quantity,amount) end\n", '')
    source = edit_source(source, "  if phase=='transfer' then return S.__gm_verify_transfer_v363(name,kind) end\n"
                         "  if phase=='transfer_count' then return S.__gm_stack_count_v363(name,quantity) end\n", '')
    anchor = ' S.__gm_inventory_transaction_v363=function(phase,kind,name,quantity,amount,currency,other,template)\n'
    return edit_source(source, anchor, anchor +
        "  if phase=='merge_stacks' then return S.__gm_sort_merge_v401(name,quantity,amount) end\n"
        "  if phase=='transfer' or phase=='transfer_count' then\n"
        "   local u=get_U()\n"
        "   local story=u and u.版本选择\n"
        "   if story=='前尘忆梦' then\n"
        "    if phase=='transfer' then return true end\n"
        "    return nil\n"
        "   end\n"
        "   if story~='来世续缘' then return false end\n"
        "   if phase=='transfer' then return S.__gm_verify_transfer_v363(name,kind) end\n"
        "   return S.__gm_stack_count_v363(name,quantity)\n"
        "  end\n"
        "  if phase=='split_stack' then return is_laishi() and S.__gm_split_stack_v402(name,quantity,amount) end\n")


def build(output):
    base = BASE.read_bytes()
    assert sha256(base).hexdigest() == BASE_SHA
    outer, modules = decode(base, (12, 14, 34))
    database, system, controls = (modules[i] for i in (12, 14, 34))
    original_packet = outer.protos[0].gc(12)
    bump_versions(database, system, OLD, NEW)
    patch_split(database)
    patch_controls(controls)
    packet = module_packet(database)
    set_string(outer.protos[0], 12, packet)
    set_string(outer.protos[0], 34, module_packet(controls).hex().upper().encode('ascii'))
    offset = update_database_tag(system, outer, base, original_packet, packet, old_version=OLD,
                                 edit_runtime=edit_runtime, edit_core=edit_core)
    set_string(outer.protos[0], 14, module_packet(system).hex().upper().encode('ascii'))
    body = outer.rebuild()
    start = len(body) + len(base[-10:]) - offset
    assert body[start:start + len(packet)] == packet
    result = rc4(body, ARCHIVE_CIPHER) + base[-10:]
    output.write_bytes(result)
    print(output, len(result), sha256(result).hexdigest())


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build(parser.parse_args().out)
