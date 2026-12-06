"""Trim '关闭：未开启' from auto-battle tooltip and shift the '挂机' button 4px upward."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v392 import HERE, edit_source
from patch_v397_test import build
from patch_v442 import OUTPUT as BASE


BASE_SHA = '3e96d9b55d8e088a30539365ccbc3afb13b680af048450a0322b28a174391a60'
OLD, NEW = b'1.442', b'1.443'
OUTPUT = HERE / 'game_v443.res'


def edit_runtime(source):
    source = edit_source(
        source,
        "  '#c('..tostring(COL_AUTO_OFF)..')关闭：未开启（点击切换）\\n'..\n",
        "  '#c('..tostring(COL_AUTO_OFF)..')点击切换\\n'..\n",
    )

    old_pos = (
        "   local nx=sw-HUD_W-4\n"
        "   local ny=map_bottom+4\n"
        "   if ny+HUD_H+20>bottom_y-4 then\n"
        "    nx=math.max(6,bx-HUD_W-4)\n"
        "    ny=6\n"
        "   end\n"
        "   return nx,ny,big\n"
        "  end\n\n"
        "  local small=get_hud_win(546,'小图窗口')\n"
        "  if type(small)=='table' and small.可视==true then\n"
        "   local sx,sy=wxy(small)\n"
        "   local sw_m=tonumber(small.窗口宽度 or small.宽度) or 156\n"
        "   local sh_m=tonumber(small.窗口高度 or small.高度) or 156\n"
        "   local nx=(sx>0 and (sx+sw_m-HUD_W)) or (sw-HUD_W-4)\n"
        "   local ny=sy+sh_m+4\n"
        "   return nx,ny,nil\n"
        "  end\n\n"
        "  local nomap=get_hud_win(550,'无图窗口')\n"
        "  if type(nomap)=='table' and nomap.可视==true then\n"
        "   local _,uy=wxy(nomap)\n"
        "   local uh_m=tonumber(nomap.窗口高度 or nomap.高度) or 46\n"
        "   return sw-HUD_W-4,uy+uh_m+4,nil\n"
        "  end\n\n"
        "  return sw-HUD_W-4,6,nil"
    )
    new_pos = (
        "   local nx=sw-HUD_W-4\n"
        "   local ny=map_bottom\n"
        "   if ny+HUD_H+20>bottom_y-4 then\n"
        "    nx=math.max(6,bx-HUD_W-4)\n"
        "    ny=2\n"
        "   end\n"
        "   return nx,ny,big\n"
        "  end\n\n"
        "  local small=get_hud_win(546,'小图窗口')\n"
        "  if type(small)=='table' and small.可视==true then\n"
        "   local sx,sy=wxy(small)\n"
        "   local sw_m=tonumber(small.窗口宽度 or small.宽度) or 156\n"
        "   local sh_m=tonumber(small.窗口高度 or small.高度) or 156\n"
        "   local nx=(sx>0 and (sx+sw_m-HUD_W)) or (sw-HUD_W-4)\n"
        "   local ny=sy+sh_m\n"
        "   return nx,ny,nil\n"
        "  end\n\n"
        "  local nomap=get_hud_win(550,'无图窗口')\n"
        "  if type(nomap)=='table' and nomap.可视==true then\n"
        "   local _,uy=wxy(nomap)\n"
        "   local uh_m=tonumber(nomap.窗口高度 or nomap.高度) or 46\n"
        "   return sw-HUD_W-4,uy+uh_m,nil\n"
        "  end\n\n"
        "  return sw-HUD_W-4,2,nil"
    )
    source = edit_source(source, old_pos, new_pos)

    for marker in ('boot', 'save_ready'):
        source = edit_source(source, f'[{marker}] v=1.442', f'[{marker}] v=1.443')
    return edit_source(source, '-- Guimeng v1.442 runtime helper', '-- Guimeng v1.443 runtime helper')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    args = parser.parse_args()
    build(args.out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW, edit=edit_runtime)
