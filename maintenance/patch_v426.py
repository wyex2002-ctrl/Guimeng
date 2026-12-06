"""Show HP/MP/exp slider ratios, fix the rate button look, and persist rate state."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v392 import HERE, edit_source
from patch_v397_test import build
from patch_v425 import OUTPUT as BASE


BASE_SHA = 'b959a9e266aaed2d2a2c5c4b95e8b2afffd20defabad576d57679fe97bb6f57e'
OLD, NEW = b'1.425', b'1.426'
OUTPUT = HERE / 'game_v426.res'


NEW_TEST_RATES_BLOCK = """-- Persisted testing rates toggle with clean 3-slice stone button.
do
 local enabled=false
 local loaded_path=nil
 local group_ref,button
 local name='测试倍率按钮_v394'
 local function config_path()
  local u=get_U()
  local debug_fn=G_ROOT.是否为调试版 or (type(S.script_setting)=='table' and S.script_setting.是否为调试版)
  local is_debug=(type(debug_fn)=='function') and debug_fn() or false
  local jlw=(type(u)=='table' and type(u.金轮法王)=='function') and u.金轮法王() or 0
  if not is_debug and type(jlw)=='number' and jlw~=0 then
   local g=get_env_val('Gly独')
   local acc=type(g)=='table' and type(g.账号信息)=='table' and g.账号信息.账号名称 or ''
   if type(acc)=='string' and #acc>0 then
    return 'GameDate/'..acc..'_0.dat'
   end
  end
  return 'GameDate/归梦_0.dat'
 end
 local function read_ini(path,sec,key)
  local core=G_ROOT.核心
  local fn=(type(core)=='table' and type(core.读配置项)=='function' and core.读配置项)
   or (type(S.script_setting)=='table' and type(S.script_setting.读配置项)=='function' and S.script_setting.读配置项)
   or (type(G_ROOT.读配置项)=='function' and G_ROOT.读配置项)
  if type(fn)~='function' then return nil end
  local ok,val=pcall(fn,path,sec,key)
  if ok then return val end
  return nil
 end
 local function write_ini(path,sec,key,val)
  local core=G_ROOT.核心
  local fn=(type(core)=='table' and type(core.写配置项)=='function' and core.写配置项)
   or (type(S.script_setting)=='table' and type(S.script_setting.写配置项)=='function' and S.script_setting.写配置项)
   or (type(G_ROOT.写配置项)=='function' and G_ROOT.写配置项)
  if type(fn)~='function' then return false end
  local ok=pcall(fn,path,sec,key,val)
  return ok and true or false
 end
 local function ensure_loaded()
  local path=config_path()
  if loaded_path==path then return end
  loaded_path=path
  local raw=read_ini(path,'Guimeng','TestRates')
  enabled=(raw=='1' or raw==1 or raw==true or raw=='true')
 end
 local function save_state()
  local path=config_path()
  loaded_path=path
  write_ini(path,'Guimeng','TestRates',enabled and '1' or '0')
 end
 local function install(win)
  ensure_loaded()
  local group=win.控件组
  if group==group_ref and button then
   button.可视=is_laishi()
   return
  end
  if not is_laishi() or type(win.增加控件)~='function' or type(G_ROOT.__Res)~='function' then return end
  local font=G_ROOT.__Res(2,'400132927.img')
  local skin=G_ROOT.__Res(1,'-1480207602.img',0)
  if not (font and skin) then return end
  local labels={'倍率：关','倍率：开'}
  local layouts={font.解析(labels[1],0,0),font.解析(labels[2],0,0)}
  local widths={font.取宽度(labels[1],0),font.取宽度(labels[2],0)}
  local height=font.取高度(labels[1],0)
  local bw,bh=70,25
  local self={id=name}
  local function click()
   if not is_laishi() then return end
   ensure_loaded()
   enabled=not enabled
   save_state()
   local u=get_U()
   if type(u)=='table' and type(u.游戏音效)=='table' and u.游戏音效.按键音效1 then
    call_proxy_method(u.游戏音效.按键音效1,'播放')
   end
   local checkpoint=S.__gm_diag_checkpoint_v159
   if type(checkpoint)=='function' then pcall(checkpoint,'test_rates.toggle',enabled and 'on' or 'off') end
   local display=u and u.托管显示
   if display and type(display.屏幕提示)=='function' then
    local text=enabled and '测试倍率已开启。掉落×30，极品×20，击杀经验×50，击杀声望×10。' or '测试倍率已关闭。'
    display.屏幕提示(text,-1)
   end
  end
  local function hover()
   local tip=S.气泡提示
   if type(tip)~='function' then return end
   local screen=G_ROOT.Ae冻集
   local x=screen and screen.鼠标_屏幕坐标
   if not x then return end
   tip('【测试倍率】掉落×30，极品×20（概率最高100%）。\\n击杀经验×50，击杀声望×10。\\n常规掉落和极品在怪物生成时抽取。切换后等怪物刷新或切图。',
       0,270,x.x+10,x.y+16,false,0,0,0,nil,-1)
  end
  win:增加控件(10,name,165,348,0,bw,bh,'',skin,
   '[控件]\\n按下效果=0\\n按钮类型=1\\n像素检测=假\\n透明色=0\\n',{function()
    return {getself=function() return self end,Main=click,鼠标焦点=hover}
   end})
  local ctrl=group[#group]
  local object=ctrl and ctrl.对象
  if type(object)~='table' then return end
  group_ref,button=group,ctrl
  local draw=object.显示
  local destroy=object.销毁
  local left_sp,mid_sp,right_sp
  if type(G_ROOT.Q__)=='table' and type(G_ROOT.Q__.创建精灵)=='function' then
   left_sp=G_ROOT.Q__.创建精灵(skin,0,0,16,25)
   mid_sp=G_ROOT.Q__.创建精灵(skin,8,0,18,25)
   right_sp=G_ROOT.Q__.创建精灵(skin,60,0,20,25)
  end
  object.销毁=function()
   if left_sp and left_sp.销毁 then left_sp.销毁() end
   if mid_sp and mid_sp.销毁 then mid_sp.销毁() end
   if right_sp and right_sp.销毁 then right_sp.销毁() end
   if type(destroy)=='function' then destroy() end
  end
  object.显示=function(x,y,sx,sy,angle,color,alpha)
   if not is_laishi() then return end
   sx=sx or 1; sy=sy or 1
   if left_sp and mid_sp and right_sp then
    if draw then draw(x,y,sx,sy,angle,0,0) end
    local hovered=type(object.是否有焦点)=='function' and object.是否有焦点()
    local eng=G_ROOT.引擎
    local L=G_ROOT.L常量
    local pressed=hovered and eng and L and eng:取按键事件(L.键_鼠标左)
    if pressed then y=y+sy end
    local shade=pressed and -3355444 or (hovered and -1 or -1315861)
    local a_byte=math.floor(255*(alpha or 1))
    local tint=type(G_ROOT.SETA)=='function' and G_ROOT.SETA(shade,a_byte) or shade
    left_sp.置颜色(tint); mid_sp.置颜色(tint); right_sp.置颜色(tint)
    local sy_fit=(bh/25)*sy
    left_sp.显示_高级(x,y,angle or 0,sx,sy_fit)
    mid_sp.显示_高级(x+16*sx,y,angle or 0,((bw-36)/18)*sx,sy_fit)
    right_sp.显示_高级(x+(bw-20)*sx,y,angle or 0,sx,sy_fit)
   else
    if draw then draw(x,y,sx,sy,angle,color,alpha) end
   end
   local index=enabled and 2 or 1
   font.显示配置(layouts[index],x+(bw-widths[index])*sx/2,
                 y+(bh-height)*sy/2,enabled and -16711936 or -1,-15724528)
  end
 end
 local function scale(kind,value)
  ensure_loaded()
  if not enabled or not is_laishi() or type(value)~='number' then return nil end
  if kind=='drop' and value<=30 then return 1 end
  if kind=='gather' then return math.min(1,value*30) end
  if kind=='quality' then return math.ceil(value/20) end
  if kind=='exp' and value>0 then return math.max(value,math.min(2147483647,value*50)) end
  if kind=='rep' and value>0 then return value*10 end
 end
 S.__gm_install_test_rates_v394=install
 S.__gm_sync_test_rates_v426=ensure_loaded
 S.__gm_test_rates_v394=scale
 G_ROOT.__gm_test_rates_v394=scale
 if type(S.script_setting)=='table' then S.script_setting.__gm_test_rates_v394=scale end
 if type(S.pl_setting)=='table' then S.pl_setting.__gm_test_rates_v394=scale end
end

-- Display percentage and max-based threshold beside Hero Assist & Mercenary sliders.
do
 local box_w,box_h=67,22
 local cached_font=nil
 local function get_font()
  if cached_font then return cached_font end
  if type(G_ROOT.__Res)=='function' then
   cached_font=G_ROOT.__Res(2,'400132927.img')
  end
  return cached_font
 end
 local function hero_max(u_key,attr_key)
  local u=get_U()
  local v=type(u)=='table' and tonumber(u[u_key]) or nil
  if v and v>0 then return v end
  local hero_attr=get_env_val('FXru胃啪')
  v=type(hero_attr)=='table' and tonumber(hero_attr[attr_key]) or nil
  if v and v>0 then return v end
  local sh=type(S.Hero)=='table' and S.Hero.属性 or nil
  v=type(sh)=='table' and tonumber(sh[attr_key]) or nil
  return (v and v>0) and v or nil
 end
 local function merc_max(attr_key)
  local u=get_U()
  local m=type(u)=='table' and u.佣兵对象 or nil
  local a=type(m)=='table' and m.属性 or nil
  local v=type(a)=='table' and tonumber(a[attr_key]) or nil
  return (v and v>0) and v or nil
 end
 local SPECS_SYS={
  ['加红滑块条']={dx=188,max_fn=function() return hero_max('主角MAXHP','最大生命值') end},
  ['加蓝滑块条']={dx=188,max_fn=function() return hero_max('主角MAXMP','最大法力值') end},
 }
 local SPECS_MERC={
  ['佣兵经验滑块条']={dx=144,max_fn=nil},
  ['佣兵加红滑块条']={dx=144,max_fn=function() return merc_max('最大生命值') end},
  ['佣兵加蓝滑块条']={dx=144,max_fn=function() return merc_max('最大法力值') end},
 }
 local wrapped_objs=setmetatable({},{__mode='k'})
 local function read_pct(ctrl,obj,name)
  local raw=nil
  if type(obj.取刻度)=='function' then
   local ok,v=pcall(obj.取刻度)
   if ok then raw=tonumber(v) end
  end
  if raw==nil and type(S.script_setting)=='table' and type(S.script_setting[name])=='table' then
   raw=tonumber(S.script_setting[name].位置)
  end
  if raw==nil then raw=tonumber(ctrl.位置) or 0 end
  return math.max(0,math.min(100,math.floor(raw+0.5)))
 end
 local function hook_slider(ctrl,name,spec)
  local obj=type(ctrl)=='table' and ctrl.对象 or nil
  if type(obj)~='table' or wrapped_objs[obj] then return end
  wrapped_objs[obj]=true
  local orig_pos=obj.置位置
  local orig_draw=obj.显示
  local sx_pos,sy_pos=0,0
  local cache={}
  obj.置位置=function(px,py,...)
   if type(px)=='number' then
    sx_pos=px
    sy_pos=tonumber(py) or 0
   end
   if type(orig_pos)=='function' then return orig_pos(px,py,...) end
  end
  obj.显示=function(...)
   if type(orig_draw)=='function' then orig_draw(...) end
   local font=get_font()
   if not font then return end
   local pct=read_pct(ctrl,obj,name)
   local mv=spec.max_fn and spec.max_fn() or nil
   local threshold=(type(mv)=='number' and mv>0) and math.floor(mv*pct/100) or nil
   local line=threshold and (pct..'% '..threshold) or (pct..'%')
   if cache.text~=line then
    local w=font.取宽度(line,0)
    local h=font.取高度(line,0)
    cache.text=line
    cache.h=h
    if w<=box_w or not threshold then
     cache.mode=1
     cache.l1=font.解析(line,0,0)
     cache.w1=w
    else
     local s1=pct..'%'
     local s2=tostring(threshold)
     cache.mode=2
     cache.l1=font.解析(s1,0,0)
     cache.l2=font.解析(s2,0,0)
     cache.w1=font.取宽度(s1,0)
     cache.w2=font.取宽度(s2,0)
    end
   end
   local bx,by=sx_pos+spec.dx,sy_pos
   if cache.mode==1 then
    font.显示配置(cache.l1,bx+(box_w-cache.w1)/2,by+(box_h-cache.h)/2,-1,-15724528)
   else
    font.显示配置(cache.l1,bx+(box_w-cache.w1)/2,by-1,-1,-15724528)
    font.显示配置(cache.l2,bx+(box_w-cache.w2)/2,by+10,-1,-15724528)
   end
  end
 end
 local function hook_win(win_id,win_name,specs)
  local win=nil
  if type(S.取窗口对象)=='function' then
   local ok,res=pcall(S.取窗口对象,win_id)
   if ok and type(res)=='table' then win=res end
  end
  if type(win)~='table' or type(win.控件组)~='table' then
   win=get_wh_win(win_name)
  end
  if type(win)~='table' or type(win.控件组)~='table' then return false end
  for i=1,#win.控件组 do
   local c=win.控件组[i]
   local spec=type(c)=='table' and specs[c.名称] or nil
   if spec then hook_slider(c,c.名称,spec) end
  end
  return true
 end
 local function sync_sliders()
  local ok1=hook_win(561,'系统窗口',SPECS_SYS)
  local ok2=hook_win(569,'佣兵设置',SPECS_MERC)
  return ok1 or ok2
 end
 S.__gm_sync_slider_labels_v426=sync_sliders
end"""


def edit_runtime(source):
    old_block = (
        "-- Optional session-only testing rates. The regular persistence hooks stay in place.\n"
        "do\n"
        " local enabled=false\n"
        " local group_ref,button\n"
        " local name='测试倍率按钮_v394'\n"
        " local function install(win)\n"
        "  local group=win.控件组\n"
        "  if group==group_ref and button then\n"
        "   button.可视=is_laishi()\n"
        "   return\n"
        "  end\n"
        "  if not is_laishi() or type(win.增加控件)~='function' or type(G_ROOT.__Res)~='function' then return end\n"
        "  local font=G_ROOT.__Res(2,'400132927.img')\n"
        "  local skin=G_ROOT.__Res(1,'-1480207602.img',0)\n"
        "  if not (font and skin) then return end\n"
        "  local labels={'倍率：关','倍率：开'}\n"
        "  local layouts={font.解析(labels[1],0,0),font.解析(labels[2],0,0)}\n"
        "  local widths={font.取宽度(labels[1],0),font.取宽度(labels[2],0)}\n"
        "  local height=font.取高度(labels[1],0)\n"
        "  local self={id=name}\n"
        "  local function click()\n"
        "   if not is_laishi() then return end\n"
        "   enabled=not enabled\n"
        "   local checkpoint=S.__gm_diag_checkpoint_v159\n"
        "   if type(checkpoint)=='function' then pcall(checkpoint,'test_rates.toggle',enabled and 'on' or 'off') end\n"
        "   local u=get_U()\n"
        "   local display=u and u.托管显示\n"
        "   if display and type(display.屏幕提示)=='function' then\n"
        "    local text=enabled and '测试倍率已开启。掉落×30，极品×20，击杀经验×50，击杀声望×10。' or '测试倍率已关闭。'\n"
        "    display.屏幕提示(text,-1)\n"
        "   end\n"
        "  end\n"
        "  local function hover()\n"
        "   local tip=S.气泡提示\n"
        "   if type(tip)~='function' then return end\n"
        "   local screen=G_ROOT.Ae冻集\n"
        "   local x=screen and screen.鼠标_屏幕坐标\n"
        "   if not x then return end\n"
        "   tip('【测试倍率】掉落×30，极品×20（概率最高100%）。\\n击杀经验×50，击杀声望×10。\\n常规掉落和极品在怪物生成时抽取。切换后等怪物刷新或切图。',\n"
        "       0,270,x.x+10,x.y+16,false,0,0,0,nil,-1)\n"
        "  end\n"
        "  win:增加控件(10,name,166,348,0,68,25,'',skin,\n"
        "   '[控件]\\n按下效果=0\\n按钮类型=1\\n像素检测=假\\n透明色=0\\n',{function()\n"
        "    return {getself=function() return self end,Main=click,鼠标焦点=hover}\n"
        "   end})\n"
        "  local ctrl=group[#group]\n"
        "  local object=ctrl and ctrl.对象\n"
        "  if type(object)~='table' then return end\n"
        "  group_ref,button=group,ctrl\n"
        "  local draw=object.显示\n"
        "  object.显示=function(x,y,sx,sy,angle,color,alpha)\n"
        "   if not is_laishi() then return end\n"
        "   if draw then draw(x,y,sx,sy,angle,color,alpha) end\n"
        "   local index=enabled and 2 or 1\n"
        "   font.显示配置(layouts[index],x+(68-widths[index])*(sx or 1)/2,\n"
        "                 y+(25-height)*(sy or 1)/2,enabled and -16711936 or -1,-15724528)\n"
        "  end\n"
        " end\n"
        " local function scale(kind,value)\n"
        "  if not enabled or not is_laishi() or type(value)~='number' then return nil end\n"
        "  if kind=='drop' and value<=30 then return 1 end\n"
        "  if kind=='gather' then return math.min(1,value*30) end\n"
        "  if kind=='quality' then return math.ceil(value/20) end\n"
        "  if kind=='exp' and value>0 then return math.max(value,math.min(2147483647,value*50)) end\n"
        "  if kind=='rep' and value>0 then return value*10 end\n"
        " end\n"
        " S.__gm_install_test_rates_v394=install\n"
        " S.__gm_test_rates_v394=scale\n"
        " G_ROOT.__gm_test_rates_v394=scale\n"
        " if type(S.script_setting)=='table' then S.script_setting.__gm_test_rates_v394=scale end\n"
        " if type(S.pl_setting)=='table' then S.pl_setting.__gm_test_rates_v394=scale end\n"
        "end"
    )
    source = edit_source(source, old_block, NEW_TEST_RATES_BLOCK)
    source = edit_source(
        source,
        "  if type(win)~='table' or type(win.控件组)~='table' then return false end\n"
        "  S.__gm_install_test_rates_v394(win)\n",
        "  if type(S.__gm_sync_slider_labels_v426)=='function' then pcall(S.__gm_sync_slider_labels_v426) end\n"
        "  if type(win)~='table' or type(win.控件组)~='table' then return false end\n"
        "  S.__gm_install_test_rates_v394(win)\n",
    )
    source = edit_source(
        source,
        "  if save_btn_state_v342.last_laishi~=cur_laishi or (cur_laishi and not save_btn_state_v342.btn_installed) then\n"
        "   pcall(sync_save_btn_v342)\n"
        "  end\n",
        "  if save_btn_state_v342.last_laishi~=cur_laishi or (cur_laishi and not save_btn_state_v342.btn_installed) then\n"
        "   pcall(sync_save_btn_v342)\n"
        "  end\n"
        "  if type(S.__gm_sync_slider_labels_v426)=='function' then pcall(S.__gm_sync_slider_labels_v426) end\n",
    )
    source = edit_source(
        source,
        " pcall(sync_gem_split_v330,false)\n"
        " pcall(sync_save_btn_v342)\n",
        " pcall(sync_gem_split_v330,false)\n"
        " pcall(sync_save_btn_v342)\n"
        " if type(S.__gm_sync_test_rates_v426)=='function' then pcall(S.__gm_sync_test_rates_v426) end\n"
        " if type(S.__gm_sync_slider_labels_v426)=='function' then pcall(S.__gm_sync_slider_labels_v426) end\n",
    )
    for marker in ('boot', 'save_ready'):
        source = edit_source(source, f'[{marker}] v=1.425', f'[{marker}] v=1.426')
    return edit_source(source, '-- Guimeng v1.425 runtime helper', '-- Guimeng v1.426 runtime helper')


if __name__ == '__main__':
    for ch in NEW_TEST_RATES_BLOCK:
        b = ch.encode('gbk')
        assert not (len(b) == 2 and b[1] == 0x5C), f'GBK 0x5C hazard: {ch!r}'
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build(parser.parse_args().out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW, edit=edit_runtime)
