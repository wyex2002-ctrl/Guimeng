"""Add the Laishi yellow auto-pickup mode for equipment up to four affixes."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v392 import HERE, edit_source
from patch_v397_test import build
from patch_v448 import OUTPUT as BASE


BASE_SHA = 'a772755559c1cd666b018e23ceaab0410a99d3df63a8f5d9ee5a4c86ca859d9c'
OLD, NEW = b'1.448', b'1.449'
OUTPUT = HERE / 'game_v449.res'
BLUE_TIP = "  '#c('..tostring(COL_MODE2_TEXT)..')【拾取】出售白装、1～3 词条装备、普通技能书和普通怪物材料，保留重要稀有物品'"


def edit_runtime(source):
    replacements = (
        (' local TIP_TEXT=',
         ' local COL_MODE4_TEXT=-732322     -- 0xFFF4D35E bright yellow\n\n local TIP_TEXT='),
        (BLUE_TIP, BLUE_TIP[:-1] + "\\n'..\n"
         "  '#c('..tostring(COL_MODE4_TEXT)..')【拾取】出售白装、1～4 词条装备、普通技能书和普通怪物材料，保留重要稀有物品'"),
        ('if m==1 or m==2 or m==3 then return m end',
         'if m==1 or m==2 or m==3 or m==4 then return m end'),
        ('if m~=1 and m~=2 and m~=3 then m=0 end',
         'if m~=1 and m~=2 and m~=3 and m~=4 then m=0 end'),
        ("     col=COL_MODE2_TEXT\n    elseif m==3 then",
         "     col=COL_MODE2_TEXT\n    elseif m==4 then\n"
         "     msg='自动拾取已开启（黄色档，出售至4词条）'\n"
         "     col=COL_MODE4_TEXT\n    elseif m==3 then"),
        ('local next_mode={[0]=3,[3]=1,[1]=2,[2]=0}',
         'local next_mode={[0]=3,[3]=1,[1]=2,[2]=4,[4]=0}'),
        ('    dot_col=COL_DOT_M2\n    text_col=color or -1\n   elseif mode==3 then',
         '    dot_col=COL_DOT_M2\n    text_col=color or -1\n   elseif mode==4 then\n'
         '    shade=(hovered and not pressed) and -10134 or -2049467\n'
         '    dot_col=COL_MODE4_TEXT\n    text_col=color or -1\n   elseif mode==3 then'),
        (' local function can_bulk_sell_ground(it,qty,G,U)',
         ' local function can_bulk_sell_ground(it,qty,G,U,mode)'),
        ("if affixes and affixes>=4 then return false,'高词条装备保留' end",
         "if affixes and affixes>(mode==4 and 4 or 3) then return false,'高词条装备保留' end"),
        ('if mode~=1 and mode~=2 then return false end',
         'if mode~=1 and mode~=2 and mode~=4 then return false end'),
        ('local bulk_mode=(is_auto==true and auto_mode==2)',
         'local bulk_mode=(is_auto==true and (auto_mode==2 or auto_mode==4))'),
        ('sale_ok,sale_kind=can_bulk_sell_ground(it,n,G,U)',
         'sale_ok,sale_kind=can_bulk_sell_ground(it,n,G,U,auto_mode)'),
    )
    for old, new in replacements:
        for char in new:
            encoded = char.encode('gbk')
            assert not (len(encoded) == 2 and encoded[1] == 0x5c), char
        source = edit_source(source, old, new)
    for marker in ('boot', 'save_ready'):
        source = edit_source(source, f'[{marker}] v={OLD.decode()}', f'[{marker}] v={NEW.decode()}')
    return edit_source(source, '-- Guimeng v1.448 runtime helper', '-- Guimeng v1.449 runtime helper')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    args = parser.parse_args()
    build(args.out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW, edit=edit_runtime)
