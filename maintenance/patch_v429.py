"""Simplify potion slider tooltips (percentages only) and remove vertical tick lines."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v392 import HERE, edit_source
from patch_v397_test import build
from patch_v428 import OUTPUT as BASE


BASE_SHA = 'fb11a1cb208c6ed7179ceb718532d189b1fb497e3b4a6d785ca9d5f1492e50cc'
OLD, NEW = b'1.428', b'1.429'
OUTPUT = HERE / 'game_v429.res'


NEW_SLIDER_BLOCK = """-- Display percentage, max-based threshold, and simplified potion tier tooltips on sliders.
do
 local box_w,box_h=67,22
 local POTIONS_HP={
  {label='金创药(小)',base=30,factor=0.2,comp=false},
  {label='金创药(中)',base=70,factor=0.5,comp=false},
  {label='金创药(大)',base=110,factor=1,comp=false},
  {label='金创药(特)',base=170,factor=1.5,comp=false},
  {label='金创药(特大)',base=200,factor=2,comp=false},
  {label='太阳水',base=70,factor=1,comp=true},
  {label='强效太阳水',base=110,factor=1,comp=true},
  {label='万年雪霜',base=170,factor=1,comp=true},
 }
 local POTIONS_MP={
  {label='魔法药(小)',base=40,factor=0.2,comp=false},
  {label='魔法药(中)',base=110,factor=0.5,comp=false},
  {label='魔法药(大)',base=180,factor=1,comp=false},
  {label='魔法药(特)',base=250,factor=1.5,comp=false},
  {label='魔法药(特大)',base=300,factor=2,comp=false},
  {label='太阳水',base=110,factor=1,comp=true},
  {label='强效太阳水',base=180,factor=1,comp=true},
  {label='万年雪霜',base=250,factor=1,comp=true},
 }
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
 local function hero_qi_level()
  local u=get_U()
  if type(u)~='table' or type(u.啾啾啵啵)~='function' then return nil end
  local ok,role=pcall(u.啾啾啵啵)
  if not ok or type(role)~='table' or type(role.技能)~='table' then return nil end
  local qi=role.技能.运气术
  if type(qi)~='table' then return nil end
  local lvl=tonumber(qi[1])
  if lvl and lvl>=0 then return lvl end
  return nil
 end
 local function hero_equip_bonus(u_key)
  local u=get_U()
  local v=type(u)=='table' and tonumber(u[u_key]) or 0
  return v or 0
 end
 local function merc_equip_bonus(attr_key)
  local u=get_U()
  local m=type(u)=='table' and u.佣兵对象 or nil
  local a=type(m)=='table' and m.属性 or nil
  local v=type(a)=='table' and tonumber(a[attr_key]) or 0
  return v or 0
 end
 local function effective_heal(base,factor,qi_rate,eq_bonus)
  local val=base
  if qi_rate>0 then val=val+math.ceil(base*qi_rate) end
  return val+math.ceil(eq_bonus*factor)
 end
 local SPECS_SYS={
  ['加红滑块条']={
   dx=188,w=182,h=22,kind='hp',actor='hero',potions=POTIONS_HP,
   max_fn=function() return hero_max('主角MAXHP','最大生命值') end,
   bonus_fn=function() return hero_equip_bonus('主角红恢复量') end,
  },
  ['加蓝滑块条']={
   dx=188,w=182,h=22,kind='mp',actor='hero',potions=POTIONS_MP,
   max_fn=function() return hero_max('主角MAXMP','最大法力值') end,
   bonus_fn=function() return hero_equip_bonus('主角蓝恢复量') end,
  },
 }
 local SPECS_MERC={
  ['佣兵经验滑块条']={dx=144,w=138,h=22,max_fn=nil},
  ['佣兵加红滑块条']={
   dx=144,w=138,h=22,kind='hp',actor='merc',potions=POTIONS_HP,
   max_fn=function() return merc_max('最大生命值') end,
   bonus_fn=function() return merc_equip_bonus('红恢复量') end,
  },
  ['佣兵加蓝滑块条']={
   dx=144,w=138,h=22,kind='mp',actor='merc',potions=POTIONS_MP,
   max_fn=function() return merc_max('最大法力值') end,
   bonus_fn=function() return merc_equip_bonus('蓝恢复量') end,
  },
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
  local orig_update=obj.更新
  local sx_pos,sy_pos=0,0
  local cache={}
  local tick_cache={}
  local function refresh_tip(mv)
   if not spec.potions or type(mv)~='number' or mv<=0 then return end
   local qi_lvl=(spec.actor=='hero') and hero_qi_level() or nil
   local qi_key=qi_lvl or -1
   local eq_bonus=spec.bonus_fn and spec.bonus_fn() or 0
   if tick_cache.mv==mv and tick_cache.qi==qi_key and tick_cache.eq==eq_bonus then
    return
   end
   tick_cache.mv=mv; tick_cache.qi=qi_key; tick_cache.eq=eq_bonus
   local qi_rate=qi_lvl and ((qi_lvl+2)/10) or 0
   local tip_lines={}
   if spec.kind=='hp' then
    tip_lines[1]='【HP药水正好回满档位】上限 '..mv
   else
    tip_lines[1]='【MP药水正好回满档位】上限 '..mv
   end
   local norm_lines,comp_lines={},{}
   for i=1,#spec.potions do
    local p=spec.potions[i]
    local heal=effective_heal(p.base,p.factor,qi_rate,eq_bonus)
    local entry
    if heal>0 and heal<mv then
     local pct_exact=(mv-heal)*100/mv
     entry=p.label..': '..math.floor(pct_exact)..'%'
    else
     entry=p.label..': 0%(满)'
    end
    if p.comp then
     comp_lines[#comp_lines+1]=entry
    else
     norm_lines[#norm_lines+1]=entry
    end
   end
   for i=1,#norm_lines do tip_lines[#tip_lines+1]=norm_lines[i] end
   for i=1,#comp_lines do tip_lines[#tip_lines+1]=comp_lines[i] end
   tick_cache.tip=table.concat(tip_lines,'\\n')
  end
  obj.置位置=function(px,py,...)
   if type(px)=='number' then
    sx_pos=px
    sy_pos=tonumber(py) or 0
   end
   if type(orig_pos)=='function' then return orig_pos(px,py,...) end
  end
  if spec.potions and type(orig_update)=='function' then
   obj.更新=function(...)
    orig_update(...)
    if type(obj.是否有焦点)=='function' and obj.是否有焦点() then
     local mv=spec.max_fn and spec.max_fn() or nil
     if type(mv)=='number' and mv>0 then
      refresh_tip(mv)
      local tip=S.气泡提示
      if tick_cache.tip and type(tip)=='function' then
       local E=G_ROOT.Ae冻集
       local mp=type(E)=='table' and E.鼠标_屏幕坐标
       local sw=(type(E)=='table' and tonumber(E.屏幕宽度)) or 800
       local sh=(type(E)=='table' and tonumber(E.屏幕高度)) or 600
       local mx=(type(mp)=='table' and tonumber(mp.x)) or (sx_pos+(tonumber(ctrl.宽) or spec.w or 182))
       local my=(type(mp)=='table' and tonumber(mp.y)) or sy_pos
       local tip_w,tip_h=245,180
       local tx=mx+16
       if tx+tip_w>sw then tx=math.max(8,mx-tip_w-8) end
       local ty=my+16
       if ty+tip_h>sh then ty=math.max(8,my-tip_h-8) end
       if ty<8 then ty=8 end
       tip(tick_cache.tip,0,235,tx,ty,true,0,0,0,nil,-1)
      end
     end
    end
   end
  end
  obj.显示=function(...)
   if type(orig_draw)=='function' then orig_draw(...) end
   local font=get_font()
   if not font then return end
   local mv=spec.max_fn and spec.max_fn() or nil
   local pct=read_pct(ctrl,obj,name)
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
 local CHECKS_SYS={['加红选择框']=true,['加蓝选择框']=true}
 local CHECKS_MERC={['佣兵加红选择框']=true,['佣兵加蓝选择框']=true}
 local function hook_check(ctrl)
  local obj=type(ctrl)=='table' and ctrl.对象 or nil
  if type(obj)~='table' then return end
  if not wrapped_objs[obj] then
   wrapped_objs[obj]=true
   local orig_set=obj.置状态
   if type(orig_set)=='function' then
    obj.置状态=function(v,...)
     if v==nil then v=false end
     return orig_set(v,...)
    end
   end
  end
  if type(obj.取状态)=='function' and obj.取状态()==nil and type(obj.置状态)=='function' then
   obj.置状态(false)
  end
 end
 local function hook_win(win_id,win_name,specs,checks)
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
   local cname=type(c)=='table' and c.名称 or nil
   local spec=cname and specs[cname] or nil
   if spec then hook_slider(c,cname,spec) end
   if cname and checks and checks[cname] then hook_check(c) end
  end
  return true
 end
 local function sync_sliders()
  local ok1=hook_win(561,'系统窗口',SPECS_SYS,CHECKS_SYS)
  local ok2=hook_win(569,'佣兵设置',SPECS_MERC,CHECKS_MERC)
  return ok1 or ok2
 end
 S.__gm_sync_slider_labels_v426=sync_sliders
end"""


def edit_runtime(source):
    old_block = (
        "-- Display percentage, max-based threshold, potion tier ticks, and hover tooltips on sliders.\n"
        "do\n"
        " local box_w,box_h=67,22\n"
    ).encode('gbk')
    end_marker = b" S.__gm_sync_slider_labels_v426=sync_sliders\nend"
    start_idx = source.index(old_block)
    end_idx = source.index(end_marker, start_idx) + len(end_marker)
    source = source[:start_idx] + NEW_SLIDER_BLOCK.encode('gbk') + source[end_idx:]
    for marker in ('boot', 'save_ready'):
        source = edit_source(source, f'[{marker}] v=1.428', f'[{marker}] v=1.429')
    return edit_source(source, '-- Guimeng v1.428 runtime helper', '-- Guimeng v1.429 runtime helper')


if __name__ == '__main__':
    for ch in NEW_SLIDER_BLOCK:
        b = ch.encode('gbk')
        assert not (len(b) == 2 and b[1] == 0x5C), f'GBK 0x5C hazard: {ch!r}'
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build(parser.parse_args().out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW, edit=edit_runtime)
