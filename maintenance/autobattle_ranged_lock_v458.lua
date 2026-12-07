 local function is_ranged_enemy(target)
  -- Use the same binding and skill distance as the native enemy AI.
  local name=target.临时绑定技能
  if name==nil or name=='无' then name=target.绑定技能 end
  if type(name)=='string' and name~='' and name~='无' and type(S.get)=='function' then
   local skill=S.get('skill',name)
   local reach=type(skill)=='table' and finite(skill.施法距离)
   if reach then return reach>=3 end
  end
  return (finite(target.本次攻击距离) or finite(target.属性.攻击距离) or 0)>=3
 end

 local function pursued_ranged_enemy(hero,guard,t)
  local lock=state.ranged_lock
  if not lock then return end
  local target=lock.target
  local at,pos=target.地图格子,hero.地图格子
  if state.target~=target or not attackable(target) or target.已经死亡 then return end
  if guard then
   if distance(at.x,at.y,guard.x,guard.y)>GUARD_LIMIT or
      distance(pos.x,pos.y,guard.x,guard.y)>GUARD_LIMIT then return end
  elseif distance(pos.x,pos.y,at.x,at.y)>VIEW_RADIUS then
   state.blacklist[target]=t+12000
   return
  end

  local d=melee_distance(pos.x,pos.y,at.x,at.y)
  local reach=tonumber(hero.属性.攻击距离) or 1
  if d<=reach then
   lock.best,lock.progress=nil,t
  elseif not lock.best or d<lock.best or t<lock.progress then
   lock.best,lock.progress=d,t
  elseif t-lock.progress>=4000 then
   state.blacklist[target]=t+12000
   return
  end
  if state.failed_goal==target then
   state.failed_goal=nil
   state.blacklist[target]=t+12000
   return
  end
  return target
 end
