"""Adjust Laishi affix counts and their attribute multipliers."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v139 import abc, ad, gcid
from patch_v392 import AFFIX, HERE, edit_source
from patch_v397_test import build
from patch_v417 import OUTPUT as BASE, checked_splice


BASE_SHA = '501411a3ccd77b09957e95924a6512e2ddc3f5d16bc2e9de867605bf72e336cd'
OLD, NEW = b'1.417', b'1.418'
OUTPUT = HERE / 'game_v418.res'


def affix_call(p, scratch, action, arg):
    return [ad('GGET', scratch, gcid(p, AFFIX)), ad('ISF', 0, scratch), 0,
            ad('KSTR', scratch + 1, gcid(p, action)), ad('MOV', scratch + 2, arg),
            abc('CALL', scratch, 2, 3), ad('ISEQP', scratch, 0), 0]


def patch_generator(database):
    p = database.protos[196]
    roll, scale = 1238, 828
    assert p.bc[roll] == ad('KSHORT', 7, 42) and p.bc[scale] == ad('ISNEN', 2, 15)
    roll_code = [*affix_call(p, 7, 'roll_rank', 6), ad('MOV', 2, 7), 0, p.bc[roll]]
    # Read the multiplier from the pool that was prepared for this item.
    scale_code = [abc('TGETS', 12, 5, gcid(p, '__gm_element')), ad('ISF', 0, 12), 0,
                  abc('TGETS', 12, 12, gcid(p, 'multiplier')), abc('MULVV', 7, 7, 12),
                  0, p.bc[scale]]
    checked_splice(database, 196, {roll: roll_code, scale: scale_code}, [
        (roll, 2, (roll, 10), 7), (roll, 7, (roll, 10), 8), (roll, 9, 511, 7),
        (scale, 2, (scale, 6), 12), (scale, 5, 843, 12),
    ])


def patch_item_limits(database):
    for index, start, resume, scratch, item, output in (
        (275, 165, 222, 11, 1, 9),
        (321, 835, 892, 9, 0, 7),
    ):
        p = database.protos[index]
        edits = {}
        # A single multiplier lookup supersedes the four tier lookups on
        # these paths. The old comparisons still handle legacy equipment.
        for offset in range(start, start + 46, 15):
            previous = affix_call(p, scratch, 'forge_tier', item)
            assert all(p.bc[offset + i] == word for i, word in enumerate(previous) if i not in (2, 7))
            edits.update((pc, []) for pc in range(offset, offset + 9))
        assign = (abc('MULVV', output, output, scratch) if index == 275
                  else ad('MOV', output, scratch))
        edits[start] = [*affix_call(p, scratch, 'forge_multiplier', item), assign, 0]
        checked_splice(database, index, edits, [(start, 2, start + 9, scratch),
                      (start, 7, start + 9, scratch + 1), (start, 9, resume, scratch - 1)])


def edit_database(database):
    patch_generator(database)
    patch_item_limits(database)


def edit_runtime(source):
    source = edit_source(source, " local tier='__gm_affix_tier_v392'\n",
        " local tier='__gm_affix_tier_v392'\n"
        " local tier_multipliers={[3]=1.0,[4]=1.2,[5]=1.4,[6]=1.55,[7]=1.75}\n")
    source = edit_source(source, "pool.__gm_element={left=slots,actual=0,weapon=kind=='武器',",
        "pool.__gm_element={left=slots,actual=0,weapon=kind=='武器',multiplier=tier_multipliers[rank],")
    source = edit_source(source, "  if action=='generation_rank' then\n",
        "  if action=='roll_rank' then\n"
        "   if a<=50 then return 3 end\n"
        "   if a<=80 then return 4 end\n"
        "   if a<=92 then return 5 end\n"
        "   if a<=98 then return 6 end\n"
        "   return 7\n"
        "  elseif action=='generation_rank' then\n")
    source = edit_source(source, "  elseif action=='title_color' or action=='forge_tier' then\n"
        "   if action=='forge_tier' then b=a.附加 end\n",
        "  elseif action=='title_color' or action=='forge_tier' or action=='forge_multiplier' then\n"
        "   if action~='title_color' then b=a.附加 end\n")
    source = edit_source(source, "    if action=='forge_tier' then return math.max(3,count+1) end\n",
        "    local rank=math.max(3,count+1)\n"
        "    if action=='forge_tier' then return rank end\n"
        "    if action=='forge_multiplier' then return tier_multipliers[rank] end\n")
    for stage in ('boot', 'save_ready'):
        source = edit_source(source, f'[{stage}] v=1.417', f'[{stage}] v=1.418')
    return edit_source(source, '-- Guimeng v1.417 runtime helper', '-- Guimeng v1.418 runtime helper')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build(parser.parse_args().out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW,
          edit=edit_runtime, edit_database=edit_database)
