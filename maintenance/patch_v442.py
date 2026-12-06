"""Convert auto-battle HUD to a compact single '挂机' button cycling Off -> Normal -> Boss with matching font & tooltip colors."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v392 import HERE, edit_source
from patch_v397_test import build
from patch_v441 import OUTPUT as BASE


BASE_SHA = '4890d979a0aba9a3833c598e590107d3164e9180468eb4ed4930b12221ec44dd'
OLD, NEW = b'1.441', b'1.442'
OUTPUT = HERE / 'game_v442.res'


NEW_HUD_BLOCK = """ local HUD_W=54
 local HUD_H=24
 local BTN_MAIN_NAME='挂机按钮_v442'
 local COL_AUTO_OFF=-4210753       -- 0xFFBFBFBF light grey (off)
 local COL_AUTO_NORMAL=-11739014   -- 0xFF4CE07A emerald green (normal mode)
 local COL_AUTO_BOSS=-21198        -- 0xFFFFAD32 warm orange-gold (boss mode)
 local COL_AUTO_PAUSED=-256        -- 0xFFFFFF00 bright yellow (paused status)
 local AUTO_TIP_TEXT=
  '#c('..tostring(COL_AUTO_OFF)..')关闭：未开启（点击切换）\\n'..
  '#c('..tostring(COL_AUTO_NORMAL)..')普通模式：攻击所有敌人\\n'..
  '#c('..tostring(COL_AUTO_BOSS)..')boss模式：优先击杀boss，并守重生点#W'

 local function cycle_mode()
  local next_mode=(state.mode+1)%3
  local res=set_mode(next_mode,false)
  local u=get_U()
  if type(u)=='table' and type(u.游戏音效)=='table' and u.游戏音效.按键音效1 then
   call_proxy_method(u.游戏音效.按键音效1,'播放')
  end
  return res
 end

 local function compute_hud_pos()
  local gly=G_ROOT.Gly独
  local scr=G_ROOT.Ae冻集
  local sw=(type(gly)=='table' and tonumber(gly.屏幕宽度)) or (type(scr)=='table' and tonumber(scr.屏幕宽度)) or 800
  local sh=(type(gly)=='table' and tonumber(gly.屏幕高度)) or (type(scr)=='table' and tonumber(scr.屏幕高度)) or 600
  local bw=get_hud_win(512,'底部窗口')
  local _,bottom_y=wxy(bw)
  if not bw or bottom_y<=0 then bottom_y=sh-56 end

  local big=get_hud_win(548,'大图窗口')
  if type(big)=='table' and big.可视==true then
   local bx,by=wxy(big)
   local lbl=G_ROOT.坐标标签1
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
   local ny=map_bottom+4
   if ny+HUD_H+20>bottom_y-4 then
    nx=math.max(6,bx-HUD_W-4)
    ny=6
   end
   return nx,ny,big
  end

  local small=get_hud_win(546,'小图窗口')
  if type(small)=='table' and small.可视==true then
   local sx,sy=wxy(small)
   local sw_m=tonumber(small.窗口宽度 or small.宽度) or 156
   local sh_m=tonumber(small.窗口高度 or small.高度) or 156
   local nx=(sx>0 and (sx+sw_m-HUD_W)) or (sw-HUD_W-4)
   local ny=sy+sh_m+4
   return nx,ny,nil
  end

  local nomap=get_hud_win(550,'无图窗口')
  if type(nomap)=='table' and nomap.可视==true then
   local _,uy=wxy(nomap)
   local uh_m=tonumber(nomap.窗口高度 or nomap.高度) or 46
   return sw-HUD_W-4,uy+uh_m+4,nil
  end

  return sw-HUD_W-4,6,nil
 end

 local function ensure_hud_registered(win)
  local sys=G_ROOT.Sys or get_env_val('Sys')
  if not state.hud_registered then
   if type(sys)=='table' and type(sys.add)=='function' then
    pcall(sys.add,'界面窗口',win)
    pcall(sys.add,'tbl_controls',HUD_WIN_NAME,win)
   end
   state.hud_registered=true
  end
  local arr=S.界面_窗口_数组
  if type(arr)=='table' then
   local found=false
   for i=1,#arr do
    if arr[i]==win then found=true; break end
   end
   if not found then arr[#arr+1]=win end
  end
  if type(S.tbl_controls)=='table' and S.tbl_controls[HUD_WIN_NAME]==nil then
   S.tbl_controls[HUD_WIN_NAME]=win
  end
  G_ROOT[HUD_WIN_NAME]=win
 end

 local function sync_hud()
  if not is_laishi() then
   state.hud_visible=false
   if type(state.hud_win)=='table' then
    if type(state.hud_win.关闭)=='function' then pcall(state.hud_win.关闭,state.hud_win) end
    state.hud_win.可视=false
   end
   return false
  end
  local bw=get_hud_win(512,'底部窗口')
  local hero=get_hero()
  local show_hud=(hero~=nil) and (type(bw)~='table' or bw.可视~=false)

  local win=state.hud_win
  if type(win)~='table' then win=get_hud_win(HUD_WIN_ID,HUD_WIN_NAME) end
  if type(win)~='table' then
   local win_cls=G_ROOT.类_窗口_基础 or get_env_val('类_窗口_基础')
   if type(win_cls)=='table' and type(win_cls.创建)=='function' and type(G_ROOT.__Res)=='function' then
    local nx,ny=compute_hud_pos()
    local ok_c,nw=pcall(win_cls.创建,HUD_WIN_ID,HUD_WIN_NAME,nx,ny,HUD_W,HUD_H,0,1,0,0,G_ROOT.__Res(1,{'0',0,0,0}),'[配置]\\n鼠标穿透=0\\n九宫模式=0')
    if ok_c and type(nw)=='table' then
     win=nw
     win.脚本={Main=function() end}
    end
   end
  end
  if type(win)~='table' or type(win.控件组)~='table' then return false end
  state.hud_win=win
  if type(win.脚本)~='table' then win.脚本={Main=function() end} end
  ensure_hud_registered(win)

  local nx,ny,big=compute_hud_pos()
  if nx~=state.hud_x or ny~=state.hud_y then
   if type(win.置位置)=='function' then
    pcall(win.置位置,win,nx,ny)
   else
    win.x=nx; win.y=ny
    if type(win.坐标)=='table' then win.坐标.x=nx; win.坐标.y=ny end
   end
   state.hud_x,state.hud_y=nx,ny
  end

  if type(big)=='table' and type(big.最后激活时间)=='number' then
   local bt=big.最后激活时间
   if (tonumber(win.最后激活时间) or 0)<=bt then
    win.最后激活时间=bt+1
   end
  end

  local prev_vis=state.hud_visible
  state.hud_visible=show_hud
  if show_hud and not prev_vis then
   if type(win.打开)=='function' then pcall(win.打开,win) end
   win.可视=true; win.ready=true; win.焦点=true
  elseif not show_hud and prev_vis then
   if type(win.关闭)=='function' then pcall(win.关闭,win) end
   win.可视=false
  else
   win.可视=show_hud
   if show_hud then win.ready=true end
  end

  if win.控件组==state.hud_group and state.btn_main then
   return true
  end
  if type(win.增加控件)~='function' or type(G_ROOT.__Res)~='function' then return false end

  local font=G_ROOT.__Res(2,'400132927.img')
  local skin=G_ROOT.__Res(1,'-1480207602.img',0)
  if not (font and skin) then return false end

  local btn_self={id=BTN_MAIN_NAME}
  local function on_hover()
   local tip=S.气泡提示
   if type(tip)~='function' then return end
   local sc=G_ROOT.Ae冻集
   local mp=sc and sc.鼠标_屏幕坐标
   if not mp then return end
   local sw=(type(sc)=='table' and tonumber(sc.屏幕宽度)) or 800
   local sh=(type(sc)=='table' and tonumber(sc.屏幕高度)) or 600
   local tx=mp.x+10
   if tx+225>sw then tx=math.max(8,mp.x-225) end
   local ty=mp.y+18
   if ty+80>sh then ty=math.max(8,mp.y-80) end
   tip(AUTO_TIP_TEXT,0,220,tx,ty,true,0,0,0,nil,-1)
  end

  win:增加控件(10,BTN_MAIN_NAME,0,0,0,HUD_W,HUD_H,'',skin,
   '[控件]\\n按下效果=0\\n按钮类型=1\\n像素检测=假\\n透明色=0\\n',{function()
    return {getself=function() return btn_self end,Main=cycle_mode,鼠标焦点=on_hover}
   end})
  local ctrl=win.控件组[#win.控件组]
  local obj=ctrl and ctrl.对象
  if type(obj)~='table' then return false end

  local draw=obj.显示
  local destroy=obj.销毁
  local left_sp,mid_sp,right_sp
  if type(G_ROOT.Q__)=='table' and type(G_ROOT.Q__.创建精灵)=='function' then
   left_sp=G_ROOT.Q__.创建精灵(skin,0,0,16,25)
   mid_sp=G_ROOT.Q__.创建精灵(skin,8,0,18,25)
   right_sp=G_ROOT.Q__.创建精灵(skin,60,0,20,25)
  end
  local lbl_layout=font.解析('挂机',0,0)
  local lbl_w=font.取宽度('挂机',0)
  local lbl_h=font.取高度('挂机',0)
  local last_st_txt,last_st_l,last_st_w=nil,nil,0

  obj.销毁=function()
   if left_sp and left_sp.销毁 then left_sp.销毁() end
   if mid_sp and mid_sp.销毁 then mid_sp.销毁() end
   if right_sp and right_sp.销毁 then right_sp.销毁() end
   if type(destroy)=='function' then destroy() end
  end
  obj.显示=function(x,y,sx,sy,angle,color,alpha)
   if not state.hud_visible then return end
   sx=sx or 1; sy=sy or 1
   if left_sp and mid_sp and right_sp then
    if draw then draw(x,y,sx,sy,angle,0,0) end
    local hovered=type(obj.是否有焦点)=='function' and obj.是否有焦点()
    local eng=G_ROOT.引擎
    local L=G_ROOT.L常量
    local pressed=hovered and eng and L and eng:取按键事件(L.键_鼠标左)
    if pressed then y=y+sy end
    local shade=pressed and -3355444 or (hovered and -1 or -1315861)
    local a_byte=math.floor(255*(alpha or 1))
    local tint=type(G_ROOT.SETA)=='function' and G_ROOT.SETA(shade,a_byte) or shade
    left_sp.置颜色(tint); mid_sp.置颜色(tint); right_sp.置颜色(tint)
    local sy_fit=(HUD_H/25)*sy
    left_sp.显示_高级(x,y,angle or 0,sx,sy_fit)
    mid_sp.显示_高级(x+16*sx,y,angle or 0,((HUD_W-36)/18)*sx,sy_fit)
    right_sp.显示_高级(x+(HUD_W-20)*sx,y,angle or 0,sx,sy_fit)
   elseif draw then
    draw(x,y,sx,sy,angle,color,alpha)
   end
   local tx=x+(HUD_W-lbl_w)*sx/2
   local ty=y+(HUD_H-lbl_h)*sy/2
   local col=(state.mode==1 and COL_AUTO_NORMAL) or (state.mode==2 and COL_AUTO_BOSS) or COL_AUTO_OFF
   font.显示配置(lbl_layout,tx,ty,col,-15724528)
   if state.mode~=0 then
    local st_txt=tostring(state.status or '')
    if st_txt~=last_st_txt then
     last_st_txt=st_txt
     last_st_l=font.解析(st_txt,0,0)
     last_st_w=font.取宽度(st_txt,0)
    end
    local st_col=state.paused and COL_AUTO_PAUSED or (state.mode==2 and COL_AUTO_BOSS or COL_AUTO_NORMAL)
    local st_x=math.floor(x+HUD_W*sx-last_st_w)
    if st_x<6 then st_x=6 end
    font.显示配置(last_st_l,st_x,math.floor(y+27),st_col,-15724528)
   end
  end

  state.hud_group=win.控件组
  state.btn_main=ctrl
  state.btn_normal=nil
  state.btn_boss=nil
  return true
 end
"""


def edit_runtime(source):
    source = edit_source(
        source,
        "  hud_registered=false,\n }",
        "  hud_registered=false,\n  btn_main=nil,\n }",
    )

    old_start = " local function compute_hud_pos()\n"
    old_end = " S.__gm_autobattle_v439={\n"
    i0 = source.index(old_start.encode('gbk'))
    i1 = source.index(old_end.encode('gbk'), i0)
    source = source[:i0] + NEW_HUD_BLOCK.encode('gbk') + source[i1:]

    export_anchor = "  sync_hud=sync_hud,\n"
    source = edit_source(source, export_anchor, export_anchor + "  cycle_mode=cycle_mode,\n")

    for marker in ('boot', 'save_ready'):
        source = edit_source(source, f'[{marker}] v=1.441', f'[{marker}] v=1.442')
    return edit_source(source, '-- Guimeng v1.441 runtime helper', '-- Guimeng v1.442 runtime helper')


if __name__ == '__main__':
    for ch in NEW_HUD_BLOCK:
        b = ch.encode('gbk')
        assert not (len(b) == 2 and b[1] == 0x5C), f'GBK 0x5C hazard: {ch!r}'
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    args = parser.parse_args()
    build(args.out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW, edit=edit_runtime)
