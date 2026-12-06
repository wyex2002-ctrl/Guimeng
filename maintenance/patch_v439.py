"""Rebind Tab to match V (map toggle) and add Normal/Boss Auto-Battle with floating HUD, Scheme 1 roaming, Scheme A manual pause, and Phase-2 skill hook."""

from argparse import ArgumentParser
from pathlib import Path

from ljtool import Proto
from patch_v139 import ad, gcid, jump
from patch_v392 import HERE, edit_source
from patch_v397_test import build
from patch_v438 import OUTPUT as BASE


BASE_SHA = 'c6b60eb66bb198e33a65651b71fee0573eb875b1fe47899603febfc3f6f8cb3f'
OLD, NEW = b'1.438', b'1.439'
OUTPUT = HERE / 'game_v439.res'
KEY_HANDLER_PROTO = 52


def edit_database(database):
    p52 = database.protos[KEY_HANDLER_PROTO]
    assert p52.bc[370] == ad('ISNEN', 0, 29)
    assert p52.bc[371] == jump(371, 416, 2)
    assert p52.bc[372] == jump(372, 392, 2)
    assert p52.bc[416] == ad('ISNEN', 0, 26)
    assert p52.bc[418] == ad('GGET', 2, gcid(p52, 'Ux雌'))
    # Tab (keycode 9) jumps directly into V's map toggle branch, leaving 反击选择框 in System Assist intact.
    p52.bc[372] = jump(372, 418, 2)
    database.protos[KEY_HANDLER_PROTO] = Proto(p52.rebuild(), KEY_HANDLER_PROTO)


NEW_AUTOBATTLE_BLOCK = """
-- Auto-battle system (Normal & Boss modes, Scheme 1 map-wide roaming, floating HUD, Scheme A manual pause, Phase-2 skill hook).
do
 local VIEW_RADIUS=11
 local BOSS_GUARD_CLEAR_R=8
 local BOSS_GUARD_LEASH_R=12
 local BOSS_GUARD_SENSE_R=14
 local PORTAL_SAFE_R=2
 local ROAM_SEG_STEP=16
 local PICKUP_WAIT_MAX_MS=2800
 local STUCK_MS=2500
 local CHASE_TIMEOUT_MS=6000
 local BLACKLIST_MS=12000
 local MANUAL_MIN_PAUSE_MS=1000
 local MANUAL_IDLE_RESUME_MS=2000
 local TICK_INTERVAL_MS=100

 local HUD_WIN_ID=599
 local HUD_WIN_NAME='挂机控制栏_v439'
 local BTN_NORMAL_NAME='挂机按钮_普通_v439'
 local BTN_BOSS_NAME='挂机按钮_Boss_v439'
 local BLOCKING_WINDOWS={'对话窗口','商店窗口','仓库窗口','行会仓库'}

 local state={
  mode=0,               -- 0=off, 1=normal, 2=boss
  status='已关闭',
  paused=false,
  pause_min_until=0,
  last_manual_ms=0,
  last_tick_ms=0,
  last_map=nil,
  in_bot_call=false,
  target=nil,
  target_since_ms=0,
  roam_target=nil,
  roam_idx=1,
  pickup_wait_since=0,
  last_pos_x=nil,
  last_pos_y=nil,
  last_move_ms=0,
  guard_active=false,
  guard_x=nil,
  guard_y=nil,
  guard_boss_name=nil,
  blacklist={},
  custom_executor=nil,
  hud_win=nil,
  hud_group=nil,
  btn_normal=nil,
  btn_boss=nil,
  input_orig=nil,
  input_wrapped=nil,
 }

 local function cheb(x1,y1,x2,y2)
  local dx=x1-x2; if dx<0 then dx=-dx end
  local dy=y1-y2; if dy<0 then dy=-dy end
  return dx>dy and dx or dy
 end

 local function get_hero()
  local h=G_ROOT.FXru胃啪
  if type(h)=='table' and type(h.地图格子)=='table' then return h end
  local sys=G_ROOT.Sys
  if type(sys)=='table' and type(sys.get)=='function' then
   local ok,r=pcall(sys.get,'控制对象')
   if ok and type(r)=='table' and type(r.地图格子)=='table' then return r end
  end
  return nil
 end

 local function get_map_id()
  local u=get_U()
  if type(u)=='table' and u.地图名称~=nil then return u.地图名称 end
  local map=G_ROOT.Q_地图
  if type(map)=='table' and map.__gm_range_state~=nil then return map.__gm_range_state end
  return nil
 end

 local function is_boss_obj(obj)
  local attr=type(obj)=='table' and obj.属性 or nil
  local ext=type(attr)=='table' and attr.附加 or nil
  local b=type(ext)=='table' and ext.BOSS or nil
  return b~=nil and b~=false and b~='' and b~=0
 end

 local function is_valid_monster(obj,hero)
  if type(obj)~='table' or obj==hero then return false end
  if obj.所属阵营~='敌方' or obj.标记=='地图传送' then return false end
  if obj.del__ or obj.已经消失 or obj.不可选中 or obj.出生中 then return false end
  if obj.是否有效==false or obj.可视==false or obj.当前状态=='死亡' then return false end
  local pet=obj.宠物配置
  if type(pet)=='table' and pet.主人~=nil then return false end
  local attr=obj.属性
  if type(attr)~='table' or (tonumber(attr.hp) or 0)<=0 then return false end
  local g=obj.地图格子
  if type(g)~='table' or type(g.x)~='number' or type(g.y)~='number' then return false end
  return true
 end

 local function is_blacklisted(obj,t)
  local until_t=state.blacklist[obj]
  if until_t then
   if t<until_t then return true end
   state.blacklist[obj]=nil
  end
  return false
 end

 local function blacklist_obj(obj,t)
  if obj~=nil then state.blacklist[obj]=t+BLACKLIST_MS end
 end

 local function near_portal(tx,ty,portals,radius)
  local r=radius or PORTAL_SAFE_R
  for i=1,#portals do
   local p=portals[i]
   if cheb(tx,ty,p.x,p.y)<=r then return true end
  end
  return false
 end

 local function path_hits_portal(path,portals)
  if type(path)~='table' then return false end
  for i=1,#path do
   local step=path[i]
   if type(step)=='table' and type(step.x)=='number' and type(step.y)=='number' then
    if near_portal(step.x,step.y,portals,1) then return true end
   end
  end
  return false
 end

 local function collect_map_state(hero,t)
  local events=S.屏幕事件组 or G_ROOT.屏幕事件组
  local portals,mobs,bosses,spawns={},{},{},{}
  local enemy_count=0
  local seen_spawns={}
  if type(events)~='table' then
   return portals,mobs,bosses,spawns,0
  end
  for _,obj in pairs(events) do
   if type(obj)=='table' and obj~=hero then
    local g=obj.地图格子
    if obj.标记=='地图传送' and type(g)=='table' and type(g.x)=='number' and type(g.y)=='number' then
     portals[#portals+1]={x=g.x,y=g.y}
    elseif obj.所属阵营=='敌方' then
     local pet=obj.宠物配置
     if not (type(pet)=='table' and pet.主人~=nil) then
      enemy_count=enemy_count+1
      local og=obj.原始格子
      if type(og)=='table' and type(og.x)=='number' and type(og.y)=='number' then
       local sk=og.x..':'..og.y
       if not seen_spawns[sk] then
        seen_spawns[sk]=true
        spawns[#spawns+1]={x=og.x,y=og.y}
       end
      end
      if is_valid_monster(obj,hero) and not is_blacklisted(obj,t) then
       if is_boss_obj(obj) then
        bosses[#bosses+1]=obj
       else
        mobs[#mobs+1]=obj
       end
      end
     end
    end
   end
  end
  return portals,mobs,bosses,spawns,enemy_count
 end

 local function has_pending_pickup(hero)
  local u=get_U()
  local pc=(type(u)=='table' and type(u.胚子考虑)=='function') and u.胚子考虑() or nil
  local pickup_on=(type(pc)=='table' and tonumber(pc.自动拾取) and tonumber(pc.自动拾取)>0)
   or (tonumber(S.__gm_auto_pickup_mode_v384) and tonumber(S.__gm_auto_pickup_mode_v384)>0)
  if not pickup_on then return false end
  local map=G_ROOT.Q_地图
  local st=type(map)=='table' and map.__gm_range_state or nil
  local ground=(type(st)=='table' and st.地面物品组) or (type(map)=='table' and map.地面物品组) or nil
  if type(ground)~='table' then return false end
  local hg=hero.地图格子
  local to_cell=(type(st)=='table' and st.到逻辑格子) or (type(map)=='table' and map.到逻辑格子)
  if type(to_cell)=='function' and type(hg)=='table' then
   for dx=-11,11 do
    for dy=-11,11 do
     local bucket=ground[to_cell(hg.x+dx,hg.y+dy)]
     if type(bucket)=='table' and next(bucket)~=nil then return true end
    end
   end
   return false
  end
  for _,bucket in pairs(ground) do
   if type(bucket)=='table' and next(bucket)~=nil then return true end
  end
  return false
 end

 local function blocking_ui_open()
  for i=1,#BLOCKING_WINDOWS do
   local w=G_ROOT[BLOCKING_WINDOWS[i]]
   if type(w)=='table' and w.可视==true then return true end
  end
  return false
 end

 local function suppress_retaliation()
  if state.mode==0 or state.paused then return end
  local u=get_U()
  local pc=(type(u)=='table' and type(u.胚子考虑)=='function') and u.胚子考虑() or nil
  if type(pc)=='table' then
   pc.反击目标=nil
   pc.反击对象=nil
  end
 end

 local function clear_hero_bot_motion(hero)
  if type(hero)~='table' then return end
  state.in_bot_call=true
  hero.自动寻路=nil
  if hero.攻击目标==state.target then hero.攻击目标=nil end
  if type(hero.停止)=='function' then pcall(hero.停止,hero) end
  state.in_bot_call=false
 end

 local function drop_target(hero)
  if type(hero)=='table' and state.target~=nil and hero.攻击目标==state.target then
   state.in_bot_call=true
   hero.攻击目标=nil
   hero.自动寻路=nil
   state.in_bot_call=false
  end
  state.target=nil
 end

 local function move_to_tile(hero,tx,ty,portals,on_fail)
  if type(hero)~='table' or type(hero.地图格子)~='table' then return false end
  if near_portal(tx,ty,portals,PORTAL_SAFE_R) then
   if type(on_fail)=='function' then on_fail() end
   return false
  end
  local map=G_ROOT.Q_地图
  if type(map)=='table' and type(map.取格子信息)=='function' then
   local ok_o,obs=pcall(map.取格子信息,tx,ty,'障碍',hero)
   if ok_o and obs and obs~=0 then
    if type(on_fail)=='function' then on_fail() end
    return false
   end
  end
  local sx,sy=tx,ty
  if type(hero.寻找路径)=='function' then
   state.in_bot_call=true
   local ok_p,path=pcall(hero.寻找路径,hero,tx,ty,true)
   state.in_bot_call=false
   if ok_p and type(path)=='table' then
    if #path==0 then
     if type(on_fail)=='function' then on_fail() end
     return false
    end
    if path_hits_portal(path,portals) then
     if type(on_fail)=='function' then on_fail() end
     return false
    end
    if #path>ROAM_SEG_STEP then
     local seg=path[ROAM_SEG_STEP]
     if type(seg)=='table' and type(seg.x)=='number' and type(seg.y)=='number' then
      sx,sy=seg.x,seg.y
     end
    end
   end
  end
  if type(hero.移动_自动寻路)~='function' then return false end
  local attr=type(hero.属性)=='table' and hero.属性 or nil
  local spd=((type(attr)=='table' and tonumber(attr.移动速度)) or 5)/5*200
  local cb=function(code)
   if code==-1 and type(on_fail)=='function' then on_fail() end
  end
  state.in_bot_call=true
  local ok_m=pcall(hero.移动_自动寻路,hero,sx,sy,'跑动',spd,10,cb,true)
  state.in_bot_call=false
  return ok_m
 end

 local function default_attack_executor(hero,target,ctx)
  if type(hero)~='table' or type(target)~='table' then return false end
  local hg,tg=hero.地图格子,target.地图格子
  if type(hg)~='table' or type(tg)~='table' then return false end
  state.in_bot_call=true
  hero.技能模式=0
  hero.下次技能=nil
  hero.攻击目标=target
  local d=cheb(hg.x,hg.y,tg.x,tg.y)
  local attr=type(hero.属性)=='table' and hero.属性 or nil
  local rng=(type(attr)=='table' and tonumber(attr.攻击距离)) or 1
  local close_r=rng+2; if close_r<4 then close_r=4 end
  if d>close_r then
   state.in_bot_call=false
   move_to_tile(hero,tg.x,tg.y,ctx and ctx.portals or {},ctx and ctx.on_path_fail)
   return true
  end
  hero.自动寻路=nil
  state.in_bot_call=false
  return true
 end

 local function execute_attack(hero,target,ctx)
  local fn=state.custom_executor or default_attack_executor
  return fn(hero,target,ctx)
 end

 local function register_attack_executor(fn)
  if fn==nil or type(fn)=='function' then
   state.custom_executor=fn
   return true
  end
  return false
 end

 local function stop_bot(reason,silent)
  local prev=state.mode
  state.mode=0
  state.paused=false
  state.pause_min_until=0
  state.target=nil
  state.roam_target=nil
  state.pickup_wait_since=0
  state.guard_active=false
  state.guard_x=nil
  state.guard_y=nil
  state.guard_boss_name=nil
  state.status=reason or '已关闭'
  local hero=get_hero()
  if prev~=0 and hero then clear_hero_bot_motion(hero) end
  if prev~=0 and not silent and reason then
   local u=get_U()
   local disp=type(u)=='table' and u.托管显示 or nil
   if type(disp)=='table' and type(disp.屏幕提示)=='function' then
    pcall(disp.屏幕提示,reason,-1)
   end
  end
 end

 local function set_mode(new_mode,silent)
  new_mode=tonumber(new_mode) or 0
  if new_mode==0 or new_mode==state.mode then
   stop_bot('挂机已关闭',silent)
   return state.mode
  end
  local hero=get_hero()
  if not hero or (type(hero.属性)=='table' and (tonumber(hero.属性.hp) or 0)<=0) then
   stop_bot('角色未就绪，无法开启挂机',silent)
   return 0
  end
  if blocking_ui_open() then
   stop_bot('请先关闭对话/商店/仓库界面',silent)
   return 0
  end
  state.mode=new_mode
  state.paused=false
  state.pause_min_until=0
  state.target=nil
  state.roam_target=nil
  state.pickup_wait_since=0
  state.blacklist={}
  state.last_map=get_map_id()
  state.last_pos_x=hero.地图格子.x
  state.last_pos_y=hero.地图格子.y
  state.last_move_ms=now_ms()
  state.guard_active=false
  state.guard_x=nil
  state.guard_y=nil
  state.guard_boss_name=nil
  state.status=(new_mode==2) and '【Boss挂机】寻Boss中' or '【普通挂机】启动中'
  if not silent then
   local u=get_U()
   local disp=type(u)=='table' and u.托管显示 or nil
   if type(disp)=='table' and type(disp.屏幕提示)=='function' then
    local msg=(new_mode==2) and '已开启 Boss 挂机' or '已开启普通挂机'
    pcall(disp.屏幕提示,msg,-1)
   end
  end
  return state.mode
 end

 local function notify_manual_input(t_override)
  if state.mode==0 or state.in_bot_call then return false end
  local t=t_override or now_ms()
  state.last_manual_ms=t
  local min_until=t+MANUAL_MIN_PAUSE_MS
  if min_until>state.pause_min_until then state.pause_min_until=min_until end
  if not state.paused then
   state.paused=true
   state.target=nil
   state.roam_target=nil
   state.pickup_wait_since=0
  end
  state.status='【挂机暂停】手动操作中'
  return true
 end

 local function hook_hero_input()
  local hero_cls=S.Hero
  if type(hero_cls)~='table' then return false end
  local cur=hero_cls.输入控制
  if type(cur)~='function' then return false end
  if cur==state.input_wrapped then return true end
  state.input_orig=cur
  state.input_wrapped=function(self,...)
   if state.mode==0 or state.in_bot_call then
    return state.input_orig(self,...)
   end
   local scr=G_ROOT.Ae冻集
   if type(scr)=='table' and scr.UI焦点~=nil then
    return state.input_orig(self,...)
   end
   local prev_move=self.移动目标
   local prev_atk=self.攻击目标
   local prev_rng=self.远程目标
   local prev_path=self.自动寻路
   local r1,r2,r3=state.input_orig(self,...)
   if not state.in_bot_call then
    local manual=(self.移动目标~=prev_move)
     or (self.远程目标~=prev_rng)
     or (self.攻击目标~=prev_atk and self.攻击目标~=state.target)
     or (prev_path~=nil and self.自动寻路==nil)
    if manual then
     notify_manual_input(now_ms())
    end
   end
   return r1,r2,r3
  end
  hero_cls.输入控制=state.input_wrapped
  return true
 end

 local function pick_nearest(list,x,y,max_r,portals,from_x,from_y)
  local best,best_d=nil,999999
  local cx,cy=from_x or x, from_y or y
  for i=1,#list do
   local obj=list[i]
   local g=obj.地图格子
   if not near_portal(g.x,g.y,portals,1) then
    local dc=cheb(cx,cy,g.x,g.y)
    if not max_r or dc<=max_r then
     local dh=cheb(x,y,g.x,g.y)
     if dh<best_d then best,best_d=obj,dh end
    end
   end
  end
  return best,best_d
 end

 local function update_guard_anchor(boss)
  if type(boss)~='table' then return end
  local og=boss.原始格子
  local g=(type(og)=='table' and type(og.x)=='number' and type(og.y)=='number') and og or boss.地图格子
  if type(g)=='table' and type(g.x)=='number' and type(g.y)=='number' then
   state.guard_active=true
   state.guard_x=g.x
   state.guard_y=g.y
   local attr=type(boss.属性)=='table' and boss.属性 or nil
   state.guard_boss_name=(type(attr)=='table' and attr.名称) or 'Boss'
  end
 end

 local function tick(now_override)
  if state.mode==0 then return false end
  local t=now_override or now_ms()
  if not now_override and (t-state.last_tick_ms)<TICK_INTERVAL_MS then return false end
  state.last_tick_ms=t

  local hero=get_hero()
  if not hero or hero.del__ or hero.已经死亡 or (type(hero.属性)=='table' and (tonumber(hero.属性.hp) or 0)<=0) then
   stop_bot('角色死亡，挂机已停止',false)
   return false
  end
  local cur_map=get_map_id()
  if state.last_map~=nil and cur_map~=nil and cur_map~=state.last_map then
   stop_bot('切换地图，挂机已停止',false)
   return false
  end
  state.last_map=cur_map
  if blocking_ui_open() then
   stop_bot('打开交互界面，挂机已停止',false)
   return false
  end

  if state.paused then
   if t>=state.pause_min_until and (t-state.last_manual_ms)>=MANUAL_IDLE_RESUME_MS then
    state.paused=false
    state.last_pos_x=hero.地图格子.x
    state.last_pos_y=hero.地图格子.y
    state.last_move_ms=t
    state.status=(state.mode==2) and '【Boss挂机】恢复中' or '【普通挂机】恢复中'
   else
    state.status='【挂机暂停】手动操作中'
    return true
   end
  end

  suppress_retaliation()

  local hg=hero.地图格子
  local hx,hy=hg.x,hg.y
  if state.last_pos_x==nil or cheb(hx,hy,state.last_pos_x,state.last_pos_y)>0 then
   state.last_pos_x,state.last_pos_y,state.last_move_ms=hx,hy,t
  end

  local portals,mobs,bosses,spawns,enemy_count=collect_map_state(hero,t)
  if enemy_count==0 then
   stop_bot('当前地图无可攻击怪物，挂机已停止',false)
   return false
  end

  -- Check if tracked Boss died -> lock Boss guard point
  if state.mode==2 and state.target and is_boss_obj(state.target) and not is_valid_monster(state.target,hero) then
   update_guard_anchor(state.target)
   state.target=nil
  end

  local pfx=(state.mode==2) and '【Boss挂机】' or '【普通挂机】'

  -- Guard-point phase (Boss killed & guard point locked)
  if state.mode==2 and state.guard_active and state.guard_x and state.guard_y then
   local boss_near=pick_nearest(bosses,hx,hy,BOSS_GUARD_SENSE_R,portals,state.guard_x,state.guard_y)
   if not boss_near and #bosses>0 then boss_near=pick_nearest(bosses,hx,hy,nil,portals) end
   if boss_near then
    update_guard_anchor(boss_near)
    if state.target~=boss_near then
     state.target=boss_near
     state.target_since_ms=t
     state.last_move_ms=t
    end
    state.status=pfx..'击杀Boss'
    execute_attack(hero,boss_near,{mode=2,portals=portals,on_path_fail=function() blacklist_obj(boss_near,t); state.target=nil end})
    return true
   end

   local dist_guard=cheb(hx,hy,state.guard_x,state.guard_y)
   if dist_guard>BOSS_GUARD_LEASH_R then
    drop_target(hero)
    state.status=pfx..'返回守点'
    move_to_tile(hero,state.guard_x,state.guard_y,portals)
    return true
   end

   if state.target and is_valid_monster(state.target,hero) and not is_blacklisted(state.target,t) then
    local tg=state.target.地图格子
    if cheb(tg.x,tg.y,state.guard_x,state.guard_y)<=BOSS_GUARD_LEASH_R and (t-state.target_since_ms)<=CHASE_TIMEOUT_MS then
     state.status=pfx..'守点清怪'
     execute_attack(hero,state.target,{mode=2,portals=portals,on_path_fail=function() blacklist_obj(state.target,t); drop_target(hero) end})
     return true
    end
    blacklist_obj(state.target,t)
    drop_target(hero)
   end

   local mob_near=pick_nearest(mobs,hx,hy,BOSS_GUARD_CLEAR_R,portals,state.guard_x,state.guard_y)
   if mob_near then
    state.target=mob_near
    state.target_since_ms=t
    state.last_move_ms=t
    state.status=pfx..'守点清怪'
    execute_attack(hero,mob_near,{mode=2,portals=portals,on_path_fail=function() blacklist_obj(mob_near,t); drop_target(hero) end})
    return true
   end

   drop_target(hero)
   if dist_guard>2 then
    state.status=pfx..'回守点待机'
    move_to_tile(hero,state.guard_x,state.guard_y,portals)
   else
    state.status=pfx..'守点待机'
   end
   return true
  end

  -- Boss Mode (before first Boss kill): prioritize any Boss on map immediately
  if state.mode==2 and #bosses>0 then
   local b=pick_nearest(bosses,hx,hy,nil,portals)
   if b then
    if state.target~=b then
     state.target=b
     state.target_since_ms=t
     state.last_move_ms=t
    end
    state.roam_target=nil
    update_guard_anchor(b)
    state.status=pfx..(cheb(hx,hy,b.地图格子.x,b.地图格子.y)<=VIEW_RADIUS and '击杀Boss' or '赶往Boss')
    execute_attack(hero,b,{mode=2,portals=portals,on_path_fail=function() blacklist_obj(b,t); state.target=nil end})
    return true
   end
  end

  -- Current target validation & stuck check
  if state.target then
   local ok_t=is_valid_monster(state.target,hero) and not is_blacklisted(state.target,t)
   if ok_t then
    local tg=state.target.地图格子
    local dt=cheb(hx,hy,tg.x,tg.y)
    local stuck=(dt>3 and (t-state.last_move_ms)>=STUCK_MS)
    local timed_out=(dt>2 and (t-state.target_since_ms)>=CHASE_TIMEOUT_MS)
    if stuck or timed_out then
     blacklist_obj(state.target,t)
     drop_target(hero)
    end
   else
    drop_target(hero)
   end
  end

  -- Layer 1: Viewport monster (always preempts far roaming)
  local view_mob=pick_nearest(mobs,hx,hy,VIEW_RADIUS,portals)
  if view_mob then
   if state.target~=view_mob then
    state.target=view_mob
    state.target_since_ms=t
    state.last_move_ms=t
   end
   state.roam_target=nil
   state.pickup_wait_since=0
   state.status=pfx..'战斗中'
   execute_attack(hero,view_mob,{mode=state.mode,portals=portals,on_path_fail=function() blacklist_obj(view_mob,t); state.target=nil end})
   return true
  end

  -- Before roaming away from cleared viewport, wait briefly for v1.410 2s auto-pickup
  if has_pending_pickup(hero) then
   if state.pickup_wait_since==0 then state.pickup_wait_since=t end
   if (t-state.pickup_wait_since)<PICKUP_WAIT_MAX_MS then
    state.status=pfx..'等待拾取'
    return true
   end
  end
  state.pickup_wait_since=0

  -- Layer 2: Scheme 1 map-wide live monster segmented guidance
  local far_mob=pick_nearest(mobs,hx,hy,nil,portals)
  if far_mob then
   if state.target~=far_mob then
    state.target=far_mob
    state.target_since_ms=t
    state.last_move_ms=t
   end
   local tg=far_mob.地图格子
   state.status=pfx..'寻怪中'
   move_to_tile(hero,tg.x,tg.y,portals,function() blacklist_obj(far_mob,t); state.target=nil end)
   return true
  end

  -- Layer 3: Fallback patrol across map spawn points when cleared
  if #spawns>0 then
   if not state.roam_target or cheb(hx,hy,state.roam_target.x,state.roam_target.y)<=2 or (t-state.last_move_ms)>=STUCK_MS then
    local picked=nil
    for step=1,#spawns do
     local idx=((state.roam_idx+step-2)%#spawns)+1
     local pt=spawns[idx]
     if not near_portal(pt.x,pt.y,portals,PORTAL_SAFE_R) and cheb(hx,hy,pt.x,pt.y)>2 then
      picked=pt
      state.roam_idx=(idx%#spawns)+1
      break
     end
    end
    state.roam_target=picked
    state.last_move_ms=t
   end
   if state.roam_target then
    state.status=pfx..'巡逻等刷'
    move_to_tile(hero,state.roam_target.x,state.roam_target.y,portals,function() state.roam_target=nil end)
    return true
   end
  end

  state.status=pfx..'待机中'
  return true
 end

 local function sync_hud()
  if not is_laishi() then
   if type(state.hud_win)=='table' then state.hud_win.可视=false end
   return false
  end
  local bw=G_ROOT.底部窗口
  local hero=get_hero()
  local show_hud=(hero~=nil) and (type(bw)~='table' or bw.可视~=false)

  local win=state.hud_win
  if type(win)~='table' and type(S.取窗口对象)=='function' then
   local ok_w,rw=pcall(S.取窗口对象,HUD_WIN_ID)
   if ok_w and type(rw)=='table' then win=rw end
  end
  if type(win)~='table' and type(G_ROOT.类_窗口_基础)=='table' and type(G_ROOT.类_窗口_基础.创建)=='function' and type(G_ROOT.__Res)=='function' then
   local scr=G_ROOT.Ae冻集
   local sw=(type(scr)=='table' and tonumber(scr.屏幕宽度)) or 800
   local hx=math.floor((sw-178)/2)
   local ok_c,nw=pcall(G_ROOT.类_窗口_基础.创建,HUD_WIN_ID,HUD_WIN_NAME,hx,6,178,48,0,0,0,0,G_ROOT.__Res(1,{'0',0,0,0}),'[配置]\\n鼠标穿透=0\\n九宫模式=0')
   if ok_c and type(nw)=='table' then
    win=nw
    if type(Sys)=='table' and type(Sys.add)=='function' then
     pcall(Sys.add,'界面窗口',win)
     pcall(Sys.add,'tbl_controls',HUD_WIN_NAME,win)
    end
   end
  end
  if type(win)~='table' or type(win.控件组)~='table' then return false end
  state.hud_win=win

  local scr=G_ROOT.Ae冻集
  local sw=(type(scr)=='table' and tonumber(scr.屏幕宽度)) or 800
  win.x=math.floor((sw-178)/2)
  win.y=6
  win.可视=show_hud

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
    tip(tip_text,0,250,mp.x+10,mp.y+18,true,0,0,0,nil,-1)
   end
   win:增加控件(10,bname,bx,0,0,86,24,'',skin,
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
    if not show_hud then return end
    sx=sx or 1; sy=sy or 1
    local active=(state.mode==target_mode)
    if left_sp and mid_sp and right_sp then
     if draw then draw(x,y,sx,sy,angle,0,0) end
     local hovered=type(obj.是否有焦点)=='function' and obj.是否有焦点()
     local tint=active and (state.paused and -21198 or -8204545) or (hovered and -1 or -2105377)
     left_sp.置颜色(tint); mid_sp.置颜色(tint); right_sp.置颜色(tint)
     left_sp.显示(x,y,sx,sy)
     mid_sp.显示(x+16*sx,y,50/18*sx,sy)
     right_sp.显示(x+66*sx,y,sx,sy)
    elseif draw then
     draw(x,y,sx,sy,angle,color,alpha)
    end
    local ly=active and l_on or l_off
    local lw=active and w_on or w_off
    local tx=math.floor(x+(86*sx-lw)/2)
    local ty=math.floor(y+(24*sy-fh)/2)
    local col=active and (state.paused and -21198 or -16711936) or -1
    font.显示_高级(tx,ty,ly,0,col)
    if target_mode==1 and state.mode~=0 then
     local st_txt=tostring(state.status or '')
     local st_l=font.解析(st_txt,0,0)
     local st_w=font.取宽度(st_txt,0)
     local st_col=state.paused and -21198 or (state.mode==2 and -8204545 or -16711936)
     font.显示_高级(math.floor(x+(178-st_w)/2),math.floor(y+27),st_l,0,st_col)
    end
   end
   return ctrl
  end

  state.hud_group=win.控件组
  state.btn_normal=add_mode_btn(BTN_NORMAL_NAME,0,1,'普通挂机','普通:开','【普通挂机】自动近战普攻打怪，屏幕清完后分段寻怪。再次点击关闭。')
  state.btn_boss=add_mode_btn(BTN_BOSS_NAME,92,2,'Boss挂机','Boss:开','【Boss挂机】先寻怪兼监测Boss，见Boss优先击杀，死后守点8～12格。再次点击关闭。')
  return true
 end

 S.__gm_autobattle_v439={
  set_mode=set_mode,
  stop=stop_bot,
  get_state=function() return state end,
  tick=tick,
  sync_hud=sync_hud,
  hook_hero_input=hook_hero_input,
  notify_manual_input=notify_manual_input,
  register_attack_executor=register_attack_executor,
  execute_attack=execute_attack,
  default_attack_executor=default_attack_executor,
  suppress_retaliation=suppress_retaliation,
 }
end"""


def edit_runtime(source):
    anchor = " S.__gm_can_lv5_skill_v437=function(name) return CAN_LV5_SKILLS[name]==true end\nend"
    source = edit_source(source, anchor, anchor + NEW_AUTOBATTLE_BLOCK)

    pickup_anchor = "  if type(S.__gm_sync_skill_tooltip_v436)=='function' then pcall(S.__gm_sync_skill_tooltip_v436) end\n"
    pickup_hook = (
        "  if type(S.__gm_autobattle_v439)=='table' then\n"
        "   pcall(S.__gm_autobattle_v439.hook_hero_input)\n"
        "   pcall(S.__gm_autobattle_v439.sync_hud)\n"
        "   pcall(S.__gm_autobattle_v439.tick)\n"
        "  end\n"
    )
    source = edit_source(source, pickup_anchor, pickup_anchor + pickup_hook)

    boot_anchor = (
        " if type(S.__gm_sync_slider_labels_v426)=='function' then pcall(S.__gm_sync_slider_labels_v426) end\n"
        " if type(S.__gm_sync_skill_tooltip_v436)=='function' then pcall(S.__gm_sync_skill_tooltip_v436) end\n"
    )
    boot_hook = (
        " if type(S.__gm_autobattle_v439)=='table' then\n"
        "  pcall(S.__gm_autobattle_v439.hook_hero_input)\n"
        "  pcall(S.__gm_autobattle_v439.sync_hud)\n"
        " end\n"
    )
    source = edit_source(source, boot_anchor, boot_anchor + boot_hook)

    for marker in ('boot', 'save_ready'):
        source = edit_source(source, f'[{marker}] v=1.438', f'[{marker}] v=1.439')
    return edit_source(source, '-- Guimeng v1.438 runtime helper', '-- Guimeng v1.439 runtime helper')


if __name__ == '__main__':
    for ch in NEW_AUTOBATTLE_BLOCK:
        b = ch.encode('gbk')
        assert not (len(b) == 2 and b[1] == 0x5C), f'GBK 0x5C hazard: {ch!r}'
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    args = parser.parse_args()
    build(args.out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW,
          edit=edit_runtime, edit_database=edit_database)
