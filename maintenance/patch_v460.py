"""Anchor the auto-battle panel to the rendered large map."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v392 import HERE, edit_source
from patch_v397_test import build
from patch_v459 import OUTPUT as BASE

BASE_SHA = '16508193476123fdee8311cb757b777cce4b3e5dfbbc58563168d616fa568b93'
OLD, NEW = b'1.459', b'1.460'
OUTPUT = HERE / 'game_v460.res'


def edit_runtime(source):
    for old in ('[boot] v=1.459', '[save_ready] v=1.459', "' v=1.459 mode='",
                '-- Guimeng v1.459 runtime helper'):
        source = edit_source(source, old, old.replace('1.459', '1.460'))
    return edit_source(source, """   local lbl=G_ROOT.坐标标签1
   local map_bottom=nil
   if type(lbl)=='table' then
    local _,ly=wxy(lbl)
    if ly>0 then map_bottom=by+ly+18 end
   end
   if not map_bottom then
    local bh=tonumber(big.窗口高度 or big.高度) or 380
    map_bottom=by+bh
   end
   if map_bottom<by+160 then map_bottom=by+160 end
   local nx=sw-HUD_W-4
   local ny=map_bottom
""", """   -- The map layout puts the coordinate label 14 px above the
   -- image bottom and offsets the 380 px window to center the image.
   local label=get_env_val('坐标标签1')
   local _,label_y=wxy(label)
   local height=tonumber(big.窗口高度 or big.高度) or 380
   local map_bottom=by+height
   if label_y>0 then
    map_bottom=by+label_y+15
   elseif by<0 then
    -- Recover the visible height from the native centering offset.
    map_bottom=height+2*(by+1)+1
   end
   local nx=sw-HUD_W-4
   local ny=math.max(0,map_bottom)+4
""")


def build_patch(output):
    build(output, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW, edit=edit_runtime)


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=OUTPUT)
    build_patch(parser.parse_args().out)
