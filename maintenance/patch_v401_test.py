"""Use the internal signed stack operation when the bag button merges items."""

from argparse import ArgumentParser
from pathlib import Path

from bytecode_relocate import BRANCHES, numeric_and_debug
from ljdis import OPS
from ljtool import Proto
from patch_v139 import abc, ad, rebuild_proto
from patch_v282 import small_key
from patch_v289 import splice
from patch_v392 import HERE, edit_source
from patch_v397_test import build
from patch_v400_test import OUTPUT as BASE

OUTPUT = HERE / 'game_v401_test.res'
BASE_SHA = 'b398336e01e80c5e041d695670b8b19514e9a4c17f3e9e0d5b3e99b88b8b652f'
MERGE = '__gm_sort_merge_v401'


def patch_sorter(system):
    p = system.protos[615]
    first, rejected, original, accepted, reg = 72, 97, 100, 104, 18
    assert p.frame == 24 and p.nuv == 4 and p.params == 3
    assert p.bc[first] == ad('GGET', reg, 8) and p.gc(8) == 'Ux雌'.encode('gbk')
    assert p.bc[94] == abc('CALL', reg, 2, 6)
    assert p.bc[rejected] == ad('KPRI', reg, 0) and OPS[p.bc[original] & 255] == 'TSETS'
    assert not any(first < pc + 1 + (ins >> 16) - 32768 < rejected
                   for pc, ins in enumerate(p.bc)
                   if not first <= pc < rejected and OPS[ins & 255] in BRANCHES)
    code = [ad('UGET', reg, p.nuv), abc('TGETS', reg, reg, small_key(p, MERGE)), ad('ISF', 0, reg), 0,
            ad('MOV', reg + 1, 14), ad('MOV', reg + 2, 8), ad('MOV', reg + 3, 15),
            abc('CALL', reg, 2, 4), ad('ISEQP', reg, 0), 0, ad('IST', 0, reg), 0]
    edits = {pc: [] for pc in range(first, rejected)}
    edits[first] = code
    q = splice(p, edits, [(first, 3, rejected, reg), (first, 9, original, reg), (first, 11, accepted, reg)])

    # Capture the internal system object from the installer (m14/616, R0).
    numeric, debug = numeric_and_debug(q)
    if debug:
        width = 1 if q.lines < 256 else 2 if q.lines < 65536 else 4
        offset = q.nbc * width
        for _ in range(q.nuv):
            offset = debug.index(b'\0', offset) + 1
        debug = debug[:offset] + b'S\0' + debug[offset:]
        q.raw = q.raw[:q.kend] + numeric + debug
        q.ndbg = len(debug)
    q.uv += b'\x00\xc0'
    q.nuv += 1
    system.protos[615] = Proto(rebuild_proto(q), 615)


def edit_core(core):
    return edit_source(core, ' S.__gm_stack_count_v363=set_stack_count\n',
        ' S.__gm_stack_count_v363=set_stack_count\n'
        f' S.{MERGE}=function(target,source,moved)\n'
        '  local u=get_U()\n'
        '  local story=u and u.版本选择\n'
        "  if story=='前尘忆梦' then return nil end\n"
        "  if story~='来世续缘' then return false end\n"
        '  return S.__gm_merge_stacks_v388(target,source,moved)\n'
        ' end\n')


def edit_runtime(source):
    return edit_source(source, '-- Guimeng v1.400 runtime helper', '-- Guimeng v1.401 runtime helper')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build(parser.parse_args().out, base_path=BASE, base_sha=BASE_SHA, old=b'1.400', new=b'1.401',
          edit=edit_runtime, edit_system=patch_sorter, edit_core=edit_core)
