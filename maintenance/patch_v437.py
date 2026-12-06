"""Color max-level skill tooltips: blue for lv5-capable skills < lv5, orange for non-lv5 or lv5-maxed."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v392 import HERE, edit_source
from patch_v397_test import build
from patch_v436 import OUTPUT as BASE


BASE_SHA = '13c1359ae54257b317181d709e16a6099350bbffb81086270ce7fff8c53586f7'
OLD, NEW = b'1.436', b'1.437'
OUTPUT = HERE / 'game_v437.res'

COL_SKILL_BLUE = '#c(-8204545)'
COL_SKILL_ORANGE = '#c(-21198)'

CAN_LV5_SKILLS = (
    # 59 Hero skills
    '乾坤大挪移', '养生术', '冰咆哮', '冰月震天', '冰沙掌', '凝血离魂', '击风', '分身术',
    '刺杀剑术', '十方斩', '半月弯刀', '地狱火', '地狱雷光', '基本剑术', '大火球', '天打雷劈',
    '妙影无踪', '幽灵盾', '异形换位', '强魔震法', '快刀斩麻', '怒神霹雳', '攻杀剑术', '斗转星移',
    '施毒大法', '施毒术', '旋风墙', '月魂灵波', '横扫千军', '火墙', '灭魂火符', '灵魂火符',
    '炎天火雨', '烈火剑法', '爆裂火焰', '猛虎强势', '疾光电影', '破血狂杀', '神圣战甲术', '移花接木',
    '移花接玉', '空拳刀法', '精神力战法', '群体治愈术', '翔空剑法', '莲月剑法', '诱惑之光', '超强召唤神兽',
    '超强召唤骷髅', '运气术', '金刚之躯', '铁布衫', '闪电雷鸣', '阴阳法环', '雷电术', '风震天',
    '魄冰刺', '魔法盾', '龙卷风',
    # 15 Mercenary skills
    '专心', '垂柳舞', '最后抵抗', '月桂', '残月之乱', '深渊', '满月饿狼', '疾风',
    '白莲', '盛开', '磨炼', '红莲', '罗刹降临', '蔓藤舞', '蝉舞',
)


def _can_lv5_lua_table():
    rows = []
    for i in range(0, len(CAN_LV5_SKILLS), 6):
        entries = ','.join(f"['{name}']=true" for name in CAN_LV5_SKILLS[i:i + 6])
        rows.append('  ' + entries + ',')
    return ' local CAN_LV5_SKILLS={\n' + '\n'.join(rows) + '\n }\n'


def edit_runtime(source):
    merc_anchor = (
        "  ['罗刹降临']=true,['疾风']=true,['最后抵抗']=true,['蝉舞']=true,['专心']=true,\n"
        " }\n"
    )
    source = edit_source(source, merc_anchor, merc_anchor + _can_lv5_lua_table())

    old_max = (
        "     if lvl>=cap then\n"
        "      text=text..'\\n#R当前等级 : '..lvl..'级'..tag..'(满级)  修炼值 : 已满'\n"
        "     else\n"
    )
    new_max = (
        "     if lvl>=cap then\n"
        "      local can5=type(name)=='string' and CAN_LV5_SKILLS[name]==true\n"
        f"      local col=(can5 and lvl<5) and '{COL_SKILL_BLUE}' or '{COL_SKILL_ORANGE}'\n"
        "      text=text..'\\n'..col..'当前等级 : '..lvl..'级'..tag..'(满级)  修炼值 : 已满#W'\n"
        "     else\n"
    )
    source = edit_source(source, old_max, new_max)

    export_anchor = " S.__gm_sync_skill_tooltip_v436=sync_skill_tooltip\n"
    source = edit_source(
        source,
        export_anchor,
        export_anchor + " S.__gm_can_lv5_skill_v437=function(name) return CAN_LV5_SKILLS[name]==true end\n",
    )

    for marker in ('boot', 'save_ready'):
        source = edit_source(source, f'[{marker}] v=1.436', f'[{marker}] v=1.437')
    return edit_source(source, '-- Guimeng v1.436 runtime helper', '-- Guimeng v1.437 runtime helper')


if __name__ == '__main__':
    snippet = _can_lv5_lua_table() + COL_SKILL_BLUE + COL_SKILL_ORANGE
    for ch in snippet:
        b = ch.encode('gbk')
        assert not (len(b) == 2 and b[1] == 0x5C), f'GBK 0x5C hazard: {ch!r}'
    assert len(CAN_LV5_SKILLS) == 74 and len(set(CAN_LV5_SKILLS)) == 74
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    args = parser.parse_args()
    build(args.out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW, edit=edit_runtime)
