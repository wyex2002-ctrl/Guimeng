"""Add 10 auto-upgrade-to-lv5 skills to 84-skill lv5 map and color capped 残篇 tooltips purple without '(满级)'."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v392 import HERE, edit_source
from patch_v397_test import build
import patch_v437
from patch_v437 import COL_SKILL_BLUE, COL_SKILL_ORANGE, OUTPUT as BASE


BASE_SHA = 'da5a2c2eddfb2fe11251c8c6966b066263569a3710ba1c29d2ff193aef0ee307'
OLD, NEW = b'1.437', b'1.438'
OUTPUT = HERE / 'game_v438.res'

COL_SKILL_PURPLE = '#c(-3116801)'

AUTO_LV5_SKILLS = (
    '火球术', '冰月神掌', '霹雳掌', '风掌', '治愈术',
    '瞬回术', '月魂断玉', '隐身术', '召唤骷髅', '召唤神兽',
)
CAN_LV5_SKILLS = tuple(sorted(set(patch_v437.CAN_LV5_SKILLS) | set(AUTO_LV5_SKILLS)))


def _auto_lv5_lua_rows():
    rows = []
    for i in range(0, len(AUTO_LV5_SKILLS), 5):
        entries = ','.join(f"['{name}']=true" for name in AUTO_LV5_SKILLS[i:i + 5])
        rows.append('  ' + entries + ',')
    return '\n'.join(rows) + '\n'


def edit_runtime(source):
    table_tail = (
        "  ['蔓藤舞']=true,['蝉舞']=true,\n"
        " }\n"
    )
    source = edit_source(
        source,
        table_tail,
        "  ['蔓藤舞']=true,['蝉舞']=true,\n"
        + _auto_lv5_lua_rows()
        + " }\n",
    )

    old_max = (
        "     if lvl>=cap then\n"
        "      local can5=type(name)=='string' and CAN_LV5_SKILLS[name]==true\n"
        f"      local col=(can5 and lvl<5) and '{COL_SKILL_BLUE}' or '{COL_SKILL_ORANGE}'\n"
        "      text=text..'\\n'..col..'当前等级 : '..lvl..'级'..tag..'(满级)  修炼值 : 已满#W'\n"
        "     else\n"
    )
    new_max = (
        "     if lvl>=cap then\n"
        "      if cap<3 then\n"
        f"       text=text..'\\n{COL_SKILL_PURPLE}当前等级 : '..lvl..'级(残篇)  修炼值 : 已满#W'\n"
        "      else\n"
        "       local can5=type(name)=='string' and CAN_LV5_SKILLS[name]==true\n"
        f"       local col=(can5 and lvl<5) and '{COL_SKILL_BLUE}' or '{COL_SKILL_ORANGE}'\n"
        "       text=text..'\\n'..col..'当前等级 : '..lvl..'级(满级)  修炼值 : 已满#W'\n"
        "      end\n"
        "     else\n"
    )
    source = edit_source(source, old_max, new_max)

    for marker in ('boot', 'save_ready'):
        source = edit_source(source, f'[{marker}] v=1.437', f'[{marker}] v=1.438')
    return edit_source(source, '-- Guimeng v1.437 runtime helper', '-- Guimeng v1.438 runtime helper')


if __name__ == '__main__':
    assert len(CAN_LV5_SKILLS) == 84 and len(set(CAN_LV5_SKILLS)) == 84
    snippet = _auto_lv5_lua_rows() + COL_SKILL_PURPLE
    for ch in snippet:
        b = ch.encode('gbk')
        assert not (len(b) == 2 and b[1] == 0x5C), f'GBK 0x5C hazard: {ch!r}'
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    args = parser.parse_args()
    build(args.out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW, edit=edit_runtime)
