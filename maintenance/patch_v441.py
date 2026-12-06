"""Fix enter-game crash by using native font.显示配置 and sprite.显示_高级 in auto-battle HUD rendering."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v392 import HERE, edit_source
from patch_v397_test import build
from patch_v440 import OUTPUT as BASE


BASE_SHA = 'ecd4cbae5828643bd4419a4e495c8089e981bd2058421804f28486653a43e507'
OLD, NEW = b'1.440', b'1.441'
OUTPUT = HERE / 'game_v441.res'


def edit_runtime(source):
    old_sprites = (
        "   if type(G_ROOT.Q__)=='table' and type(G_ROOT.Q__.创建精灵)=='function' then\n"
        "    left_sp=G_ROOT.Q__.创建精灵(skin,0,0,16,24)\n"
        "    mid_sp=G_ROOT.Q__.创建精灵(skin,8,0,18,24)\n"
        "    right_sp=G_ROOT.Q__.创建精灵(skin,60,0,20,24)\n"
        "   end\n"
        "   local l_off=font.解析(label_off,0,0)\n"
        "   local l_on=font.解析(label_on,0,0)\n"
        "   local w_off=font.取宽度(label_off,0)\n"
        "   local w_on=font.取宽度(label_on,0)\n"
        "   local fh=font.取高度(label_off,0)\n"
    )
    new_sprites = (
        "   if type(G_ROOT.Q__)=='table' and type(G_ROOT.Q__.创建精灵)=='function' then\n"
        "    left_sp=G_ROOT.Q__.创建精灵(skin,0,0,16,25)\n"
        "    mid_sp=G_ROOT.Q__.创建精灵(skin,8,0,18,25)\n"
        "    right_sp=G_ROOT.Q__.创建精灵(skin,60,0,20,25)\n"
        "   end\n"
        "   local l_off=font.解析(label_off,0,0)\n"
        "   local l_on=font.解析(label_on,0,0)\n"
        "   local w_off=font.取宽度(label_off,0)\n"
        "   local w_on=font.取宽度(label_on,0)\n"
        "   local fh=font.取高度(label_off,0)\n"
        "   local last_st_txt,last_st_l,last_st_w=nil,nil,0\n"
    )
    source = edit_source(source, old_sprites, new_sprites)

    old_draw = (
        "     local hovered=type(obj.是否有焦点)=='function' and obj.是否有焦点()\n"
        "     local tint=active and (state.paused and -21198 or -8204545) or (hovered and -1 or -2105377)\n"
        "     left_sp.置颜色(tint); mid_sp.置颜色(tint); right_sp.置颜色(tint)\n"
        "     left_sp.显示(x,y,sx,sy)\n"
        "     mid_sp.显示(x+16*sx,y,40/18*sx,sy)\n"
        "     right_sp.显示(x+56*sx,y,sx,sy)\n"
        "    elseif draw then\n"
        "     draw(x,y,sx,sy,angle,color,alpha)\n"
        "    end\n"
        "    local ly=active and l_on or l_off\n"
        "    local lw=active and w_on or w_off\n"
        "    local tx=math.floor(x+(76*sx-lw)/2)\n"
        "    local ty=math.floor(y+(24*sy-fh)/2)\n"
        "    local col=active and (state.paused and -21198 or -16711936) or -1\n"
        "    font.显示_高级(tx,ty,ly,0,col)\n"
        "    if target_mode==1 and state.mode~=0 then\n"
        "     local st_txt=tostring(state.status or '')\n"
        "     local st_l=font.解析(st_txt,0,0)\n"
        "     local st_w=font.取宽度(st_txt,0)\n"
        "     local st_col=state.paused and -21198 or (state.mode==2 and -8204545 or -16711936)\n"
        "     font.显示_高级(math.floor(x+(156-st_w)/2),math.floor(y+27),st_l,0,st_col)\n"
        "    end\n"
    )
    new_draw = (
        "     local hovered=type(obj.是否有焦点)=='function' and obj.是否有焦点()\n"
        "     local shade=active and (state.paused and -21198 or -8204545) or (hovered and -1 or -1315861)\n"
        "     local a_byte=math.floor(255*(alpha or 1))\n"
        "     local tint=type(G_ROOT.SETA)=='function' and G_ROOT.SETA(shade,a_byte) or shade\n"
        "     left_sp.置颜色(tint); mid_sp.置颜色(tint); right_sp.置颜色(tint)\n"
        "     local sy_fit=(24/25)*sy\n"
        "     left_sp.显示_高级(x,y,angle or 0,sx,sy_fit)\n"
        "     mid_sp.显示_高级(x+16*sx,y,angle or 0,(40/18)*sx,sy_fit)\n"
        "     right_sp.显示_高级(x+56*sx,y,angle or 0,sx,sy_fit)\n"
        "    elseif draw then\n"
        "     draw(x,y,sx,sy,angle,color,alpha)\n"
        "    end\n"
        "    local ly=active and l_on or l_off\n"
        "    local lw=active and w_on or w_off\n"
        "    local tx=x+(76-lw)*sx/2\n"
        "    local ty=y+(24-fh)*sy/2\n"
        "    local col=active and (state.paused and -21198 or -16711936) or -1\n"
        "    font.显示配置(ly,tx,ty,col,-15724528)\n"
        "    if target_mode==1 and state.mode~=0 then\n"
        "     local st_txt=tostring(state.status or '')\n"
        "     if st_txt~=last_st_txt then\n"
        "      last_st_txt=st_txt\n"
        "      last_st_l=font.解析(st_txt,0,0)\n"
        "      last_st_w=font.取宽度(st_txt,0)\n"
        "     end\n"
        "     local st_col=state.paused and -21198 or (state.mode==2 and -8204545 or -16711936)\n"
        "     font.显示配置(last_st_l,math.floor(x+(156-last_st_w)/2),math.floor(y+27),st_col,-15724528)\n"
        "    end\n"
    )
    source = edit_source(source, old_draw, new_draw)

    for marker in ('boot', 'save_ready'):
        source = edit_source(source, f'[{marker}] v=1.440', f'[{marker}] v=1.441')
    return edit_source(source, '-- Guimeng v1.440 runtime helper', '-- Guimeng v1.441 runtime helper')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    args = parser.parse_args()
    build(args.out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW, edit=edit_runtime)
