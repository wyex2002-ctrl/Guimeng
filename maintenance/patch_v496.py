"""Draw one weapon element candidate alongside the ordinary affixes."""

from argparse import ArgumentParser
from pathlib import Path

from ljtool import Proto
from patch_v139 import abc
from patch_v392 import edit_source
from patch_v397_test import build
from patch_v495 import HERE, OUTPUT as BASE


BASE_SHA = 'f05a27630bec262e63fd6cba50bca0b94aad1c84de28f84f2204d3baeb84e8f5'
OUTPUT = HERE / 'game_v496.res'


def edit_database(database):
    # Each math.ceil and random call produces one number. Explicit result counts
    # avoid a stale multi-result stack when the hot trace rejoins the crit roll.
    generator = database.protos[196]
    calls = {
        898: (abc('CALL', 14, 0, 2), abc('CALL', 14, 2, 2)),
        899: (abc('CALLM', 12, 2, 1), abc('CALL', 12, 2, 3)),
        920: (abc('CALL', 16, 0, 2), abc('CALL', 16, 2, 2)),
        921: (abc('CALLM', 14, 0, 1), abc('CALL', 14, 2, 3)),
        922: (abc('CALLM', 12, 2, 1), abc('CALL', 12, 2, 3)),
    }
    for pc, (previous, updated) in calls.items():
        assert generator.bc[pc] == previous
        generator.bc[pc] = updated
    database.protos[196] = Proto(generator.rebuild(), generator.idx)


def edit_runtime(source):
    source = edit_source(source, ' local function prepare(item,pool,rank,quality)\n',
                         " local weapon_element='__gm_pick_weapon_element_v496'\n local function prepare(item,pool,rank,quality)\n")
    source = edit_source(source, "  if kind=='武器' or attack_slots[kind] then\n",
                         '  if attack_slots[kind] then\n')
    source = edit_source(source, "  if kind=='武器' then pool[#pool+1]='击中回血' end\n  local natural=0\n"
                         "  if kind=='武器' then\n",
                         "  if kind=='武器' then\n   pool[#pool+1]='击中回血'\n   local natural=0\n")
    source = edit_source(source, '   if natural>=2 then chances=0 end\n',
                         '   if natural<2 then pool[#pool+1]=weapon_element end\n')
    start = source.index(b'  local w=state.weights\n')
    stop = source.index(b'  state.left=r-1\n', start)
    previous = source[start:stop].decode('gbk')
    weighted = previous.replace('  local index\n', '')
    weighted = weighted.replace('   local key=state.weapon and element_names[rand(1,7)] or attack\n'
                                '   pool[#pool+1]=key\n', '   pool[#pool+1]=attack\n')
    source = edit_source(source, previous, """  local index
  if state.weapon then
   if #pool==0 then return -1 end
   index=rand(1,#pool)
   if pool[index]==weapon_element then
    pool[index]=element_names[rand(1,#element_names)]
   end
  else
""" + ''.join(' ' + line for line in weighted.splitlines(keepends=True)) + '  end\n')
    for marker in ('[boot] v=1.495', '[save_ready] v=1.495', "' v=1.495 mode='",
                   '-- Guimeng v1.495 runtime helper', '[归梦战斗日志] v1.495'):
        source = edit_source(source, marker, marker.replace('1.495', '1.496'))
    return source


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build(parser.parse_args().out, base_path=BASE, base_sha=BASE_SHA, old=b'1.495', new=b'1.496',
          edit=edit_runtime, edit_database=edit_database)
