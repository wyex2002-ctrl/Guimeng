"""Restore the original monster hit roll ahead of the element damage hook."""

from argparse import ArgumentParser
from pathlib import Path

from bytecode_relocate import BRANCHES, replace_instructions
from ljtool import Proto
from patch_v139 import OPS
from patch_v392 import HERE, edit_source
from patch_v397_test import build
from patch_v432 import OUTPUT as BASE


BASE_SHA = '782aec7a2fc0756de715d8257caa5cd8894105f5733346345e5f69ec6cea92c9'
OLD, NEW = b'1.432', b'1.433'
OUTPUT = HERE / 'game_v433.res'
ELEMENT_ENTRY, HIT_ENTRY, ON_HIT = 426, 439, 464


def restore_hit_order(database):
    callbacks = [proto for proto in database.protos
                 if all(key in proto.kgc for key in (b'__gm_element_v392', b'in', b'__gm_hit_factor_v260'))]
    assert len(callbacks) == 247
    for proto in callbacks:
        code = proto.bc
        branches = {pc: pc + 1 + (word >> 16) - 32768 for pc, word in enumerate(code)
                    if OPS[word & 255] in BRANCHES}
        assert proto.nbc == 698 and branches[428] == branches[436] == HIT_ENTRY
        assert branches[438] == 491 and branches[461] == ON_HIT
        assert OPS[code[ELEMENT_ENTRY] & 255] == 'GGET' and OPS[code[463] & 255] == 'RET1'
        assert {pc for pc, target in branches.items() if HIT_ENTRY <= target < ON_HIT
                and not HIT_ENTRY <= pc < ON_HIT} == {428, 436}

        # Move the original dice roll and miss return before element setup.
        # A hit continues into the hook. If the hook is inactive, it continues
        # into the old post-hit calculation, without a second hit roll.
        edits = {ELEMENT_ENTRY: code[HIT_ENTRY:ON_HIT] + [code[ELEMENT_ENTRY]]}
        edits.update({pc: [] for pc in range(HIT_ENTRY, ON_HIT)})
        raw, positions = replace_instructions(proto, edits)
        patched = Proto(raw, proto.idx)
        hit_start = positions[ELEMENT_ENTRY]
        for old_pc, target in branches.items():
            if HIT_ENTRY <= old_pc < ON_HIT:
                assert HIT_ENTRY <= target <= ON_HIT
                pc = hit_start + old_pc - HIT_ENTRY
                dest = hit_start + target - HIT_ENTRY
                patched.bc[pc] = (code[old_pc] & 65535) | ((32768 + dest - pc - 1) << 16)
        database.protos[proto.idx] = Proto(patched.rebuild(), proto.idx)


def edit_runtime(source):
    for marker in ('boot', 'save_ready'):
        source = edit_source(source, f'[{marker}] v={OLD.decode()}', f'[{marker}] v={NEW.decode()}')
    return edit_source(source, '-- Guimeng v1.432 runtime helper', '-- Guimeng v1.433 runtime helper')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    args = parser.parse_args()
    build(args.out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW,
          edit=edit_runtime, edit_database=restore_hit_order)
