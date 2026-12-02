"""Match character-panel attack-element names and colors to equipment tooltips."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v392 import HERE, edit_source
from patch_v397_test import build
from patch_v398_test import OUTPUT as BASE

OUTPUT = HERE / 'game_v399_test.res'
BASE_SHA = '4803b6e1bbe529269c73f088bf8d834a3c08bbe0adfe17c41f975faf3b049534'


def edit_runtime(source):
    source = edit_source(source,
        ' local weapon_slot={hero=1,merc=397}\n',
        ' local weapon_slot={hero=1,merc=397}\n'
        ' local panel_attack_prefix={}\n'
        ' do\n'
        '  -- 按装备信息的顺序配色：火、冰、雷、风、圣、暗、幻。\n'
        '  local colors={-19301,-5248513,-6534,-5442124,-2856,-2573825,-18200}\n'
        '  for i,e in ipairs(MIR3_ATK_ELEMS) do\n'
        "   panel_attack_prefix[e[1]]='#c('..colors[i]..')攻击元素:('..e[2]..')'..e[3]..'+'\n"
        '  end\n'
        ' end\n')
    source = edit_source(source,
        "  if action=='panel' then\n"
        "   local object=actor(a)\n"
        "   if not object then return nil end\n"
        "   local now,weapon,bonus=current(a,object.属性)\n"
        "   if bonus<=0 then return nil end\n"
        "   local bonus_text='元素攻击:全属性+'..bonus\n"
        "   if item_attr(weapon,b)<=0 then\n"
        "    bonus_text='#c(-5592406)'..bonus_text..'（武器无元素属性，未生效）'\n"
        "   end\n"
        "   return '#c(-5385052)'..c..':+'..now.values[b]..'\\n'..bonus_text\n"
        "  end\n",
        "  if action=='panel' then\n"
        "   local object,prefix=actor(a),panel_attack_prefix[b]\n"
        "   if not object or not prefix then return nil end\n"
        "   local now,weapon,bonus=current(a,object.属性)\n"
        "   local tip=prefix..now.values[b]\n"
        "   if bonus<=0 then return tip end\n"
        "   if item_attr(weapon,b)<=0 then\n"
        "    return tip..'\\n#c(-5592406)攻击元素:  武器无对应元素，未生效'\n"
        "   end\n"
        "   return tip..'\\n#c(-8323328)攻击元素:全属性+'..bonus\n"
        "  end\n")
    return edit_source(source, '-- Guimeng v1.398 runtime helper', '-- Guimeng v1.399 runtime helper')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build(parser.parse_args().out, base_path=BASE, base_sha=BASE_SHA, old=b'1.398', new=b'1.399', edit=edit_runtime)
