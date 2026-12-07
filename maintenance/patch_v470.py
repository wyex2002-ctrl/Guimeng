"""Adjust the equipment affix pools for Laishi."""
from argparse import ArgumentParser
from pathlib import Path

from patch_v392 import edit_source
from patch_v397_test import build
from patch_v469 import HERE, OUTPUT as BASE

BASE_SHA = 'ae2718442f6475f5c1ad188c72914b31be418e210af82add13bec5fde1520a9a'
OLD, NEW = b'1.469', b'1.470'
OUTPUT = HERE / 'game_v470.res'


def edit_runtime(source):
    source = edit_source(source, " local function prepare(item,pool,rank,quality)\n",
        """ local health_potion_slots={衣服=true,头盔=true,戒指=true,手镯=true,勋章=true,饰品=true}
 local critical_damage_slots={武器=true,项链=true,戒指=true}
 local excluded_shoe_affixes={蓝恢复量=true,生命值=true,法力值=true}
 local function prepare(item,pool,rank,quality)
""")
    source = edit_source(source, "   else ordinary=ordinary+1 end\n",
        """   elseif kind=='鞋子' and excluded_shoe_affixes[key] then
    table.remove(pool,i)
   else ordinary=ordinary+1 end
""")
    # Keep the existing elemental odds, which are computed from the legacy pool.
    source = edit_source(source, "  if kind=='衣服' then pool[#pool+1]='移动速度' end\n",
        """  if kind=='衣服' then pool[#pool+1]='移动速度' end
  if health_potion_slots[kind] then pool[#pool+1]='红恢复量' end
  if critical_damage_slots[kind] then pool[#pool+1]='暴击伤害' end
  if kind=='武器' then pool[#pool+1]='击中回血' end
""")
    for marker in (b'[boot] v=1.469', b'[save_ready] v=1.469', b"' v=1.469 mode='",
                   b'-- Guimeng v1.469 runtime helper'):
        assert source.count(marker) == 1
        source = source.replace(marker, marker.replace(OLD, NEW))
    return source


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build(parser.parse_args().out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW, edit=edit_runtime)
