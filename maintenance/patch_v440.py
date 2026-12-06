"""Fix auto-battle HUD registration/rendering and move it to top-right below the active map with enlarged-map avoidance."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v392 import HERE, edit_source
from patch_v397_test import build
from patch_v439 import OUTPUT as BASE


BASE_SHA = '64b955a3cea4c75714ea6cf006763a0e80857778cd41ec9916a2e68f57a790df'
OLD, NEW = b'1.439', b'1.440'
OUTPUT = HERE / 'game_v440.res'


NEW_SYNC_HUD = """ local function get_hud_win(id,gname)
  if type(S.取窗口对象)=='function' then
   local ok_w,rw=pcall(S.取窗口对象,id)
   if ok_w and type(rw)=='table' then return rw end
  end
  local w=G_ROOT[gname]
  if type(w)=='table' then return w end
  return nil
 end

 local function wxy(w)
  if type(w)~='table' then return 0,0 end
  local pos=w.坐标
  local wx=(type(pos)=='table' and tonumber(pos.x)) or tonumber(w.x) or 0
  local wy=(type(pos)=='table' and tonumber(pos.y)) or tonumber(w.y) or 0
  return wx,wy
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
   local nx=sw-156-2
   local ny=map_bottom+4
   if ny+46>bottom_y-4 then
    nx=math.max(6,bx-160)
    ny=6
   end
   return nx,ny,big
  end

  local small=get_hud_win(546,'小图窗口')
  if type(small)=='table' and small.可视==true then
   local sx,sy=wxy(small)
   local sh_m=tonumber(small.窗口高度 or small.高度) or 156
   local nx=(sx>0 and sx) or (sw-156)
   local ny=sy+sh_m+4
   return nx,ny,nil
  end

  local nomap=get_hud_win(550,'无图窗口')
  if type(nomap)=='table' and nomap.可视==true then
   local _,uy=wxy(nomap)
   local uh_m=tonumber(nomap.窗口高度 or nomap.高度) or 46
   return sw-156-2,uy+uh_m+4,nil
  end

  return sw-156-2,6,nil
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
    local ok_c,nw=pcall(win_cls.创建,HUD_WIN_ID,HUD_WIN_NAME,nx,ny,156,46,0,1,0,0,G_ROOT.__Res(1,{'0',0,0,0}),'[配置]\\n鼠标穿透=0\\n九宫模式=0')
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

  if win.控件组==state.hud_group and state.btn_normal and state.btn_boss then
   return true
  end
  if type(win.增加控件)~='function' or type(G_ROOT.__Res)~='function' then return false end

  local font=G_ROOT.__Res(2,'400132927.img')
  local skin=G_ROOT.__Res(1,'-1480207602.img',0)
  if not (font and skin) then return false end

  local function add_mode_btn(bname,bx,target_mode,label_off,label_on,tip_text)
   local btn_self={id=bname}
   local function on_click()
    set_mode(target_mode,false)
    local u=get_U()
    if type(u)=='table' and type(u.游戏音效)=='table' and u.游戏音效.按键音效1 then
     call_proxy_method(u.游戏音效.按键音效1,'播放')
    end
   end
   local function on_hover()
    local tip=S.气泡提示
    if type(tip)~='function' then return end
    local sc=G_ROOT.Ae冻集
    local mp=sc and sc.鼠标_屏幕坐标
    if not mp then return end
    local tx=math.max(8,mp.x-255)
    local ty=mp.y+18
    tip(tip_text,0,250,tx,ty,true,0,0,0,nil,-1)
   end
   win:增加控件(10,bname,bx,0,0,76,24,'',skin,
    '[控件]\\n按下效果=0\\n按钮类型=1\\n像素检测=假\\n透明色=0\\n',{function()
     return {getself=function() return btn_self end,Main=on_click,鼠标焦点=on_hover}
    end})
   local ctrl=win.控件组[#win.控件组]
   local obj=ctrl and ctrl.对象
   if type(obj)~='table' then return ctrl end
   local draw=obj.显示
   local destroy=obj.销毁
   local left_sp,mid_sp,right_sp
   if type(G_ROOT.Q__)=='table' and type(G_ROOT.Q__.创建精灵)=='function' then
    left_sp=G_ROOT.Q__.创建精灵(skin,0,0,16,24)
    mid_sp=G_ROOT.Q__.创建精灵(skin,8,0,18,24)
    right_sp=G_ROOT.Q__.创建精灵(skin,60,0,20,24)
   end
   local l_off=font.解析(label_off,0,0)
   local l_on=font.解析(label_on,0,0)
   local w_off=font.取宽度(label_off,0)
   local w_on=font.取宽度(label_on,0)
   local fh=font.取高度(label_off,0)
   obj.销毁=function()
    if left_sp and left_sp.销毁 then left_sp.销毁() end
    if mid_sp and mid_sp.销毁 then mid_sp.销毁() end
    if right_sp and right_sp.销毁 then right_sp.销毁() end
    if type(destroy)=='function' then destroy() end
   end
   obj.显示=function(x,y,sx,sy,angle,color,alpha)
    if not state.hud_visible then return end
    sx=sx or 1; sy=sy or 1
    local active=(state.mode==target_mode)
    if left_sp and mid_sp and right_sp then
     if draw then draw(x,y,sx,sy,angle,0,0) end
     local hovered=type(obj.是否有焦点)=='function' and obj.是否有焦点()
     local tint=active and (state.paused and -21198 or -8204545) or (hovered and -1 or -2105377)
     left_sp.置颜色(tint); mid_sp.置颜色(tint); right_sp.置颜色(tint)
     left_sp.显示(x,y,sx,sy)
     mid_sp.显示(x+16*sx,y,40/18*sx,sy)
     right_sp.显示(x+56*sx,y,sx,sy)
    elseif draw then
     draw(x,y,sx,sy,angle,color,alpha)
    end
    local ly=active and l_on or l_off
    local lw=active and w_on or w_off
    local tx=math.floor(x+(76*sx-lw)/2)
    local ty=math.floor(y+(24*sy-fh)/2)
    local col=active and (state.paused and -21198 or -16711936) or -1
    font.显示_高级(tx,ty,ly,0,col)
    if target_mode==1 and state.mode~=0 then
     local st_txt=tostring(state.status or '')
     local st_l=font.解析(st_txt,0,0)
     local st_w=font.取宽度(st_txt,0)
     local st_col=state.paused and -21198 or (state.mode==2 and -8204545 or -16711936)
     font.显示_高级(math.floor(x+(156-st_w)/2),math.floor(y+27),st_l,0,st_col)
    end
   end
   return ctrl
  end

  state.hud_group=win.控件组
  state.btn_normal=add_mode_btn(BTN_NORMAL_NAME,0,1,'普通挂机','普通:开','【普通挂机】自动近战普攻打怪，屏幕清完后分段寻怪。再次点击关闭。')
  state.btn_boss=add_mode_btn(BTN_BOSS_NAME,80,2,'Boss挂机','Boss:开','【Boss挂机】先寻怪兼监测Boss，见Boss优先击杀，死后守点8～12格。再次点击关闭。')
  return true
 end
"""


def edit_runtime(source):
    source = edit_source(
        source,
        "  input_orig=nil,\n  input_wrapped=nil,\n }",
        "  input_orig=nil,\n  input_wrapped=nil,\n  hud_visible=false,\n  hud_x=nil,\n  hud_y=nil,\n  hud_registered=false,\n }",
    )

    old_start = " local function sync_hud()\n"
    old_end = " S.__gm_autobattle_v439={\n"
    i0 = source.index(old_start.encode('gbk'))
    i1 = source.index(old_end.encode('gbk'), i0)
    source = source[:i0] + NEW_SYNC_HUD.encode('gbk') + source[i1:]

    export_anchor = "  sync_hud=sync_hud,\n"
    source = edit_source(source, export_anchor, export_anchor + "  compute_hud_pos=compute_hud_pos,\n")

    for marker in ('boot', 'save_ready'):
        source = edit_source(source, f'[{marker}] v=1.439', f'[{marker}] v=1.440')
    return edit_source(source, '-- Guimeng v1.439 runtime helper', '-- Guimeng v1.440 runtime helper')


if __name__ == '__main__':
    for ch in NEW_SYNC_HUD:
        b = ch.encode('gbk')
        assert not (len(b) == 2 and b[1] == 0x5C), f'GBK 0x5C hazard: {ch!r}'
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    args = parser.parse_args()
    build(args.out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW, edit=edit_runtime)
