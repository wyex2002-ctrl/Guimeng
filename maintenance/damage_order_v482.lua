 local periodic_skill_depth=0
 local function periodic_skill(fn,...)
  periodic_skill_depth=periodic_skill_depth+1
  local ok,err=pcall(fn,...)
  periodic_skill_depth=periodic_skill_depth-1
  if not ok then error(err,0) end
 end
 local function damage_channels(base,element,defense,magic,remaining,element_factor)
  local r=math.max(0,remaining)
  local main,added=base*r,element*r
  if r==0 then return 0,main,added,0,0 end
  if magic~=nil then
   local main_ready,added_ready=main*element_factor,added*element_factor
   return math.max(0,main_ready-defense)+math.max(0,added_ready-magic),main,added,main_ready,added_ready
  end
  local ready=(main+added)*element_factor
  return math.max(0,ready-defense),main,added,ready,nil
 end
 local function trace_damage(target,base,element,defense,magic,remaining,element_factor,result,main,added,main_ready,added_ready)
  local info={rate=math.max(0,1-remaining)*100,main=main,added=added,
              main_ready=main_ready,added_ready=added_ready}
  local shield=S.__gm_combat_log_v474('shield_rate',target)
  if shield and shield>0 then
   local without=damage_channels(base,element,defense,magic,remaining+shield/100,element_factor)
   info.shield_pct,info.shield=shield,math.max(0,math.floor(without)-math.floor(result))
  end
  return info
 end
 local function native_damage(source,target,base,magic,defense,magic_defense,scale,reduction)
  if periodic_skill_depth>0 or scale<=0 then return end
  if reduction==nil then
   local attrs=target.属性
   local attributes=rawget(attrs,'属性集')
   local bonus=finite(rawget(attrs,'附加_伤害减免'))
   local baseline=type(attributes)=='table' and finite(rawget(attributes,'伤害减免'))
   if baseline or bonus then
    reduction=(baseline or 0)+(bonus or 0)
   else
    reduction=number(rawget(attrs,'伤害减免'))
   end
  end
  local remaining=1-math.max(0,number(reduction))/100
  base,magic=base*scale,magic*scale
  local result,main,added,main_ready,added_ready=damage_channels(base,magic,defense,magic_defense,remaining,1)
  local log=S.__gm_combat_log_v474
  if log('has_hit',target) then
   local trace=trace_damage(target,base,magic,defense,magic_defense,remaining,1,result,main,added,main_ready,added_ready)
   log('native_order',source,target,base,magic,defense,magic_defense,result,trace,scale)
  end
  return math.round(result)
 end
