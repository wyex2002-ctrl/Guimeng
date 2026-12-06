-- Normal and Boss auto-battle. The HUD below shares this controller's state.
do
 local VIEW_RADIUS=11
 local GUARD_CLEAR=8
 local GUARD_LIMIT=12
 local PORTAL_RADIUS=2
 local SEGMENT=16
 local STUCK_MS=2500
 local PICKUP_WAIT_MS=2800
 local MANUAL_IDLE_MS=2000
 local BOSS_HANDOFF_MS=5000
 local HUD_WIN_ID=599
 local HUD_WIN_NAME='挂机控制栏_v439'
 local windows={'对话窗口','商店窗口','商店窗口2'}
 local state={mode=0,status='已关闭',blacklist={},roam_idx=1}

 local function distance(x,y,a,b)
  return math.max(math.abs(x-a),math.abs(y-b))
 end

 local function get_hero()
  local hero=S.Hero
  if type(hero)=='table' and type(hero.地图格子)=='table' then return hero end
 end

 local function get_map_id()
  local map=G_ROOT.Q_地图
  local ae=G_ROOT.Ae冻集
  return (map and map.__gm_range_state) or (ae and ae.地图名称)
 end

 local function blocking_ui_open()
  for _,name in ipairs(windows) do
   local window=get_env_val(name)
   if window and window.可视 then return true end
  end
 end

 local function is_boss(obj)
  local extra=obj.属性 and obj.属性.附加
  local flag=type(extra)=='table' and extra.BOSS
  -- The native monster tables use numeric zero as a Boss marker.
  return flag and flag~=''
 end

 local function alive(obj)
  return obj and obj.属性 and (tonumber(obj.属性.hp) or 0)>0
 end

 local function hostile(obj)
  return obj.所属阵营=='敌方' and (obj.主人id==nil or obj.主人id==-1) and
         not (type(obj.宠物配置)=='table' and obj.宠物配置.主人~=nil)
 end

 local function valid_position(pos)
  return type(pos)=='table' and type(pos.x)=='number' and type(pos.y)=='number'
 end

 local function boss_anchor(obj)
  local spawn=obj.原始格子
  if valid_position(spawn) then return {x=spawn.x,y=spawn.y} end
 end

 local function boss_is_dead(obj)
  local hp=obj.属性 and tonumber(obj.属性.hp)
  return (hp~=nil and hp<=0) or obj.已经死亡==true
 end

 local function attackable(obj)
  local pos=obj.地图格子
  return alive(obj) and not (obj.del__ or obj.已经消失 or obj.不可选中 or obj.出生中)
   and obj.是否有效 and obj.可视~=false and type(pos)=='table'
   and type(pos.x)=='number' and type(pos.y)=='number'
 end

 local function near_portal(pos,portals,radius)
  for _,portal in ipairs(portals) do
   if distance(pos.x,pos.y,portal.x,portal.y)<=radius then return true end
  end
  return false
 end

 local function collect(hero,t)
  local enemies,bosses,spawns,portals,seen={},{},{},{},{}
  local count=0
  for _,obj in pairs(S.屏幕事件组 or {}) do
   if type(obj)=='table' and obj~=hero then
    if obj.标记=='地图传送' then
     local pos=obj.地图格子
     if type(pos)=='table' and type(pos.x)=='number' and type(pos.y)=='number' then portals[#portals+1]=pos end
    elseif hostile(obj) then
     count=count+1
     local spawn=obj.原始格子
     if type(spawn)=='table' and type(spawn.x)=='number' and type(spawn.y)=='number' then
      local key=spawn.x..':'..spawn.y
      if not seen[key] then seen[key]=true; spawns[#spawns+1]=spawn end
     end
     local blocked=state.blacklist[obj]
     if blocked and t>=blocked then state.blacklist[obj]=nil;blocked=nil end
     if not blocked and attackable(obj) then
      enemies[#enemies+1]=obj
      if is_boss(obj) then bosses[#bosses+1]=obj end
     end
    end
   end
  end
  return enemies,bosses,spawns,portals,count
 end

 local function suppress_retaliation()
  if state.mode==0 or state.paused then return end
  local u=get_U()
  local pc=u and type(u.胚子考虑)=='function' and u.胚子考虑()
  if type(pc)=='table' then pc.反击目标=nil;pc.反击对象=nil end
 end

 local function clear_route(hero,stop)
  local route=state.route
  state.route=nil
  if not route or route.hero~=hero then return end
  local owns_path=hero.自动寻路==route.path
  if hero.移动_寻路==route.drive then hero.移动_寻路=route.native_drive end
  if hero.自动寻路_fun==route.callback then hero.自动寻路_fun=nil end
  if owns_path then
   hero.自动寻路=nil
   -- Stop snaps to the destination while a step is in flight.
   if stop and hero.抵达目标点~=false then hero:停止() end
  end
 end

 local function clear_attack(hero)
  if hero and state.attack and state.attack_hero==hero then
   if hero.攻击目标==state.attack then hero.攻击目标=nil end
   if hero.远程目标==state.attack then hero.远程目标=nil end
  end
  state.attack,state.attack_hero=nil,nil
 end

 local function show_hint(message)
  local u=get_U()
  local display=u and u.托管显示
  if display and type(display.屏幕提示)=='function' then pcall(display.屏幕提示,message,-1) end
 end

 local function stop_bot(reason,silent)
  local active=state.mode~=0
  state.mode=0
  clear_route(state.hero,true)
  clear_attack(state.hero)
  state.hero,state.target,state.boss_target,state.guard=nil,nil,nil,nil
  state.last_boss_death,state.boss_spawn=nil,nil
  state.roam,state.pause_until,state.pickup_until,state.failed_goal=nil,nil,nil,nil
  state.pickup_x,state.pickup_y,state.last_tick=nil,nil,nil
  state.paused=false
  state.status=reason or '已关闭'
  if active and reason and not silent then show_hint(reason) end
 end

 local function note_boss_death(obj,spawn,pos,t)
  local anchor=spawn or (valid_position(pos) and {x=pos.x,y=pos.y})
  if not anchor then return end
  if state.mode==2 then
   state.guard=state.guard or anchor
  elseif state.mode==1 and valid_position(pos) then
   state.last_boss_death={anchor=anchor,x=pos.x,y=pos.y,t=t}
  end
  if state.boss_target==obj then state.boss_target,state.boss_spawn=nil,nil end
 end

 local function allied_kill(hero,killer_id)
  if killer_id==nil or killer_id==-1 then return false end
  if killer_id==hero.id then return true end
  local killer=type(S.get)=='function' and S.get('obj',killer_id)
  return type(killer)=='table' and killer.所属阵营==hero.所属阵营 and hero.所属阵营~=nil
 end

 local function watch_boss_death(obj,killer_id)
  local hero=state.hero
  if not hero or state.guard or state.map~=get_map_id() or type(obj)~='table' or not hostile(obj) then return end
  local tracked=state.boss_target==obj
  local pos=obj.地图格子
  if not tracked then
   local p=hero.地图格子
   if not is_boss(obj) or not valid_position(pos) or distance(p.x,p.y,pos.x,pos.y)>GUARD_LIMIT or
      not allied_kill(hero,killer_id) then return end
  end
  local spawn=(tracked and state.boss_spawn) or boss_anchor(obj)
  if valid_position(pos) then pos={x=pos.x,y=pos.y} end
  return function()
   if state.hero==hero and state.map==get_map_id() and
      (boss_is_dead(obj) or obj.彻底消失 or obj.已经消失) then
    note_boss_death(obj,spawn,pos,now_ms() or 0)
   end
  end
 end

 local function set_mode(mode,silent)
  local previous=state.mode
  if mode==previous or (mode~=1 and mode~=2) then stop_bot('挂机已关闭',silent);return 0 end
  local hero=get_hero()
  local map=get_map_id()
  local t=now_ms() or 0
  local target,spawn,guard
  if mode==2 and previous==1 and hero and hero==state.hero and map==state.map then
   local p=hero.地图格子
   target,spawn=state.boss_target,state.boss_spawn
   if target and boss_is_dead(target) then note_boss_death(target,spawn,target.地图格子,t) end
   local recent=state.last_boss_death
   if recent and t>=recent.t and t-recent.t<=BOSS_HANDOFF_MS and
      distance(p.x,p.y,recent.x,recent.y)<=GUARD_LIMIT then guard=recent.anchor end
   if target and not attackable(target) then target,spawn=nil,nil end
  end
  stop_bot(nil,true)
  if not is_laishi() or not alive(hero) or blocking_ui_open() then return 0 end
  local p=hero.地图格子
  state.mode,state.hero,state.map=mode,hero,map
  state.boss_target,state.boss_spawn,state.guard=target,spawn,guard
  state.x,state.y,state.progress=p.x,p.y,t
  state.blacklist=setmetatable({},{__mode='k'})
  state.status=mode==2 and (guard and '【Boss挂机】守点待机' or '【Boss挂机】寻Boss中') or '【普通挂机】启动中'
  if not silent then show_hint(mode==2 and '已开启 Boss 挂机' or '已开启普通挂机') end
  return mode
 end

 local function notify_manual_input(t,stop_route)
  if state.mode==0 or state.in_bot_call then return false end
  t=t or now_ms()
  if not t then return false end
  clear_route(state.hero,stop_route~=false)
  clear_attack(state.hero)
  state.target,state.roam,state.pickup_until=nil,nil,nil
  state.paused,state.pause_until=true,t+MANUAL_IDLE_MS
  state.status='【挂机暂停】手动操作中'
  return true
 end

 local function hook_hero_input()
  local hero=get_hero()
  if not hero or type(hero.输入控制)~='function' then return false end
  if hero==state.input_hero and hero.输入控制==state.input_wrapped then return true end
  local orig=hero.输入控制
  local wrapped=function(self,...)
   local screen=G_ROOT.Ae冻集
   local prompt=G_ROOT.Q_提示框
   local mouse=G_ROOT.Q_鼠标
   if state.mode==0 or self~=state.hero or state.in_bot_call or (screen and screen.UI焦点) or
      (prompt and prompt.可视) or (mouse and mouse.被占用) then
    return orig(self,...)
   end
   local engine,keys=G_ROOT.引擎,G_ROOT.L常量
   if engine and keys and type(engine.取按键按下)=='function' and
      (engine:取按键按下(keys.键_鼠标左) or engine:取按键按下(keys.键_鼠标右)) then
    notify_manual_input()
    return orig(self,...)
   end
   local move,atk,ranged,path=self.移动目标,self.攻击目标,self.远程目标,self.自动寻路
   local a,b,c=orig(self,...)
   if self.移动目标~=move or self.攻击目标~=atk or self.远程目标~=ranged or self.自动寻路~=path then
    notify_manual_input(nil,false)
   end
   return a,b,c
  end
  state.input_hero,state.input_wrapped=hero,wrapped
  hero.输入控制=wrapped
  return true
 end

 local function melee_distance(x,y,a,b)
  local measure=G_ROOT.取两格子间距离
  return type(measure)=='function' and measure(x,y,a,b) or distance(x,y,a,b)
 end

 local function allowed_tile(tile,ctx)
  local guard=ctx.guard
  return not near_portal(tile,ctx.portals,1) and
   (not guard or distance(tile.x,tile.y,guard.x,guard.y)<=GUARD_LIMIT)
 end

 local function drive_route(hero,route)
  local pos,path=hero.地图格子,route.path
  local target=route.target
  local at=target and target.地图格子
  if target and (not attackable(target) or not allowed_tile(at,route.context) or
     melee_distance(pos.x,pos.y,at.x,at.y)<=route.reach) then
   clear_route(hero,true)
   return true
  end
  local first,second=path[1],path[2]
  local move=G_ROOT.Q_地图.取格子信息
  if not first or not allowed_tile(first,route.context) or move(first.x,first.y,'障碍',hero)~=0 then return false end
  local dx,dy=first.x-pos.x,first.y-pos.y
  local run_limit=hero.主角配置.右键步距
  local dest=first
  local reach_at_first=target and melee_distance(first.x,first.y,at.x,at.y)<=route.reach
  if run_limit>=2 and second and not reach_at_first and
     not (target and at.x==second.x and at.y==second.y) and
     second.x-first.x==dx and second.y-first.y==dy and allowed_tile(second,route.context) and
     move(second.x,second.y,'障碍',hero)==0 then dest=second end
  if not hero:移动到(2,dest.x,dest.y) then return false end
  local reached=hero.目标格子
  -- Native movement can shorten a run when its second tile becomes blocked.
  if reached.x==first.x and reached.y==first.y then return true end
  if dest==second and reached.x==second.x and reached.y==second.y then
   table.remove(path,1)
   return true
  end
  return false
 end

 local function start_route(hero,point,ctx,reach)
  -- Match manual right-click movement in m26/25 and m26/36.
  local speed=hero.右键速度*hero.本次移动速度倍数/10
  local route=state.route
  if route and hero.自动寻路==route.path and route.goal==ctx.goal then
   hero.键盘移动速度=speed
   return true
  end
  clear_route(hero,true)
  if hero.抵达目标点==false then return true end
  local origin=hero.地图格子
  if origin.x==point.x and origin.y==point.y then return true end
  if type(hero.寻找路径)~='function' or type(hero.移动_寻路)~='function' then return false end
  if not reach and near_portal(point,ctx.portals,PORTAL_RADIUS) then return false end
  local path=hero:寻找路径(point.x,point.y,reach~=nil)
  if type(path)~='table' or #path==0 then return false end
  local segment={}
  for i=1,#path do
   local tile=path[i]
   if tile.x==point.x and tile.y==point.y and reach then break end
   if not allowed_tile(tile,ctx) then return false end
   if #segment<SEGMENT then segment[#segment+1]=tile end
   if reach and melee_distance(tile.x,tile.y,point.x,point.y)<=reach then break end
  end
  local finish=segment[#segment]
  if not finish then return false end
  route={hero=hero,path=segment,goal=ctx.goal,context=ctx,reach=reach,
         target=reach and ctx.goal,native_drive=hero.移动_寻路}
  route.callback=function(code)
   if state.route~=route then return end
   clear_route(hero,false)
   if code==-1 then state.failed_goal=route.goal end
  end
  route.drive=function(self)
   if self.自动寻路~=route.path then return route.native_drive(self) end
   if not drive_route(self,route) then route.callback(-1) end
  end
  state.route=route
  -- Keep the native per-frame path update and use its right-click move for each stride.
  hero.自动寻路,hero.自动寻路_fun,hero.移动_寻路=segment,route.callback,route.drive
  hero.寻路_目标格子x,hero.寻路_目标格子y=finish.x,finish.y
  hero.智能模式=false
  hero.键盘动作,hero.键盘移动帧率=hero.主角配置.右键动作,10
  hero.键盘移动速度=speed
  hero:移动_寻路()
  return state.failed_goal~=ctx.goal
 end

 local function default_attack_executor(hero,target,ctx)
  local pos,goal=hero.地图格子,target.地图格子
  local reach=tonumber(hero.属性.攻击距离) or 1
  if melee_distance(pos.x,pos.y,goal.x,goal.y)>reach then
   clear_attack(hero)
   if hero.当前状态 and hero.当前状态>2 then return true end
   return start_route(hero,goal,ctx,reach)
  end
  clear_route(hero,true)
  if hero.抵达目标点==false then return true end
  if state.attack~=target or hero.攻击目标~=target or hero.当前状态==0 then
   -- Native m26/28 uses mode 1 for the bound left-click attack.
   hero.技能模式,hero.下次技能=1,nil
   hero.攻击目标=target
   state.attack,state.attack_hero=target,hero
   if hero.当前状态==0 and type(hero.开始物理攻击动作)=='function' then
    hero:开始物理攻击动作(nil,true)
   end
  end
  return true
 end

 local function execute_attack(hero,target,ctx)
  return (state.custom_executor or default_attack_executor)(hero,target,ctx)
 end

 local function register_attack_executor(fn)
  if fn~=nil and type(fn)~='function' then return false end
  state.custom_executor=fn
  return true
 end

 local function nearest(list,pos,portals,anchor,radius,current,keep_radius)
  local best,best_dist,best_offset=nil,math.huge,math.huge
  for _,obj in ipairs(list) do
   local at=obj.地图格子
   local limit=(obj==current and keep_radius) or radius
   if (not limit or distance(anchor.x,anchor.y,at.x,at.y)<=limit) and not near_portal(at,portals,1) then
    local d=melee_distance(pos.x,pos.y,at.x,at.y)
    local dx,dy=pos.x-at.x,pos.y-at.y
    local offset=dx*dx+dy*dy
    if d<best_dist or (d==best_dist and (offset<best_offset or (offset==best_offset and obj==current))) then
     best,best_dist,best_offset=obj,d,offset
    end
   end
  end
  return best
 end

 local function fight(hero,target,portals,guard,t,active)
  if state.boss_target~=target and is_boss(target) then
   state.boss_target,state.boss_spawn=target,boss_anchor(target)
  end
  if target~=state.target then
   clear_attack(hero)
   state.target,state.progress=target,t
  end
  local pos,goal=hero.地图格子,target.地图格子
  local reach=tonumber(hero.属性.攻击距离) or 1
  if active or melee_distance(pos.x,pos.y,goal.x,goal.y)<=reach then
   state.pickup_until,state.pickup_x,state.pickup_y=nil,nil,nil
  end
  if state.failed_goal==target or
     (melee_distance(pos.x,pos.y,goal.x,goal.y)>reach and t-state.progress>=STUCK_MS) or
     not execute_attack(hero,target,{mode=state.mode,goal=target,portals=portals,guard=guard}) then
   state.blacklist[target]=t+12000
   state.target,state.failed_goal=nil,nil
   clear_attack(hero)
   clear_route(hero,true)
  end
 end

 local function wait_for_pickup(hero,t)
  if get_auto_mode()==0 or auto_state.full_notified then return false end
  local pos=hero.地图格子
  if pos.x~=state.pickup_x or pos.y~=state.pickup_y then
   state.pickup_x,state.pickup_y,state.pickup_until=pos.x,pos.y,nil
  end
  if state.pickup_until and t>=state.pickup_until then return false end
  local map=G_ROOT.Q_地图 and G_ROOT.Q_地图.__gm_range_state
  local ground=map and map.地面物品组
  if not ground or next(ground)==nil or type(map.到逻辑格子)~='function' then return false end
  -- The pickup scheduler already knows when nearby drops become collectable.
  if auto_state.scan_map==map and auto_state.scan_x==pos.x and auto_state.scan_y==pos.y and auto_state.wake then
   state.pickup_until=state.pickup_until or t+PICKUP_WAIT_MS
   return true
  end
  -- Also give a newly dropped item time to land before leaving this tile.
  for y=math.max(0,pos.y-PICKUP_RADIUS),math.min((map.地图格子行数 or 0)-1,pos.y+PICKUP_RADIUS) do
   for x=math.max(0,pos.x-PICKUP_RADIUS),math.min((map.地图格子列数 or 0)-1,pos.x+PICKUP_RADIUS) do
    local bucket=ground[map.到逻辑格子(x,y)]
    if bucket then
     for _,obj in ipairs(bucket) do
      if obj.物品 and not obj.del__ and not obj.已经消失 then
       state.pickup_until=state.pickup_until or t+PICKUP_WAIT_MS
       return true
      end
     end
    end
   end
  end
  return false
 end

 local function tick(t)
  if state.mode==0 then return false end
  t=t or now_ms()
  if not t or (state.last_tick and t>=state.last_tick and t-state.last_tick<100) then return false end
  state.last_tick=t
  local hero=get_hero()
  if hero~=state.hero or (S.Game_State~=nil and S.Game_State~=1) or S.__gm_loading_save_v299
     or not is_laishi() or not alive(hero) or hero.del__ or hero.已经死亡 then
   stop_bot('角色离开或死亡，挂机已停止');return false
  end
  local map=get_map_id()
  if state.map and map and map~=state.map then stop_bot('切换地图，挂机已停止');return false end
  if blocking_ui_open() then stop_bot('打开交互界面，挂机已停止');return false end
  state.map=map or state.map
  if state.paused then
   if t<state.pause_until then return true end
   state.paused=false
   state.progress=t
  end
  local screen=G_ROOT.Ae冻集
  local mask=screen and screen.遮罩信息
  if (screen and ((screen.逻辑暂停 or 0)>0 or screen.游戏暂停 or screen.逻辑跳过 or
      (mask and mask.启动 and mask.触发))) or (type(hero.剧情表)=='table' and #hero.剧情表>0) then
   clear_attack(hero)
   clear_route(hero,true)
   state.progress=t
   return true
  end
  suppress_retaliation()
  local pos=hero.地图格子
  if pos.x~=state.x or pos.y~=state.y then state.x,state.y,state.progress=pos.x,pos.y,t end
  local mode=state.mode
  local label=mode==2 and '【Boss挂机】' or '【普通挂机】'
  local tracked=state.boss_target
  if tracked and boss_is_dead(tracked) then
   note_boss_death(tracked,state.boss_spawn,tracked.地图格子,t)
  end
  local guard=state.guard
  local enemies,bosses,spawns,portals,count=collect(hero,t)
  if count==0 and not guard then stop_bot('当前地图无可攻击怪物，挂机已停止');return false end
  local boss=mode==2 and nearest(bosses,pos,portals,guard,guard and GUARD_LIMIT,state.target)
  if boss and (not guard or distance(pos.x,pos.y,guard.x,guard.y)<=GUARD_LIMIT) then
   state.status=label..'击杀Boss'
   fight(hero,boss,portals,guard,t,true)
   return true
  end
  local target=nearest(enemies,pos,portals,guard or pos,guard and GUARD_CLEAR or VIEW_RADIUS,
                       state.target,guard and GUARD_LIMIT)
  local within_guard=not guard or distance(pos.x,pos.y,guard.x,guard.y)<=GUARD_LIMIT
  if target and within_guard then
   state.status=label..(guard and '守点清怪' or '战斗中')
   fight(hero,target,portals,guard,t,true)
   return true
  end
  clear_attack(hero)
  if within_guard and wait_for_pickup(hero,t) then
   clear_route(hero,true)
   state.status=label..'等待拾取'
   return true
  end
  if guard then
   state.target=nil
   state.status=label..'守点待机'
   if distance(pos.x,pos.y,guard.x,guard.y)>2 then
    if not (state.failed_goal==guard and t<(state.return_retry or 0)) then
     state.failed_goal=nil
     if not start_route(hero,guard,{goal=guard,portals=portals}) then
      state.failed_goal,state.return_retry=guard,t+STUCK_MS
     end
    end
   else clear_route(hero,true) end
   return true
  end
  target=nearest(enemies,pos,portals,nil,nil,state.target)
  if target then
   state.status=label..'寻怪中'
   fight(hero,target,portals,nil,t,false)
   return true
  end
  state.target=nil
  if state.roam and (distance(pos.x,pos.y,state.roam.x,state.roam.y)<=2 or
       state.failed_goal==state.roam or t-state.progress>=STUCK_MS) then state.roam=nil end
  if not state.roam then
   for offset=1,#spawns do
    local i=(state.roam_idx+offset-2)%#spawns+1
    local spawn=spawns[i]
    if distance(pos.x,pos.y,spawn.x,spawn.y)>2 and not near_portal(spawn,portals,PORTAL_RADIUS) then
     state.roam,state.roam_idx,state.progress=spawn,i%#spawns+1,t
     break
    end
   end
  end
  if state.roam then
   state.failed_goal=nil
   state.status=label..'巡逻等刷'
   if not start_route(hero,state.roam,{goal=state.roam,portals=portals}) then state.roam=nil end
  else
   clear_route(hero,true)
   state.status=label..'待机中'
  end
  return true
 end
