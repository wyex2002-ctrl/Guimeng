 local function split_reduction(target,remaining)
  local shield=S.__gm_combat_log_v474('shield_rate',target) or 0
  local other=math.max(0,100-remaining*100-shield)
  return shield,math.max(0,1-other/100)
 end
 local function damage_channels(base,element,defense,magic,shield,element_factor,other)
  local shield_remaining=math.max(0,1-shield/100)
  local main,added=base*shield_remaining,element*shield_remaining
  if shield_remaining==0 then return 0,main,added,0,0,0 end
  local main_ready,added_ready=main*element_factor,added*element_factor
  local after_defense
  if magic~=nil then
   after_defense=math.max(0,main_ready-defense)+math.max(0,added_ready-magic)
  else
   after_defense=math.max(0,main_ready+added_ready-defense)
  end
  return after_defense*other,main,added,main_ready,added_ready,after_defense
 end
 local function trace_damage(base,element,defense,magic,shield,element_factor,other,
                             result,main,added,main_ready,added_ready,after_defense,round)
  local info={shield_pct=shield,main=main,added=added,main_ready=main_ready,added_ready=added_ready,
              other_pct=(1-other)*100,other_loss=after_defense-result,after_defense=after_defense,final=result}
  if shield>0 then
   local without=damage_channels(base,element,defense,magic,0,element_factor,other)
   info.shield=math.max(0,round(without)-round(result))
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
  local shield,other=split_reduction(target,1-number(reduction)/100)
  base,magic=base*scale,magic*scale
  local result,main,added,main_ready,added_ready,after_defense=damage_channels(base,magic,defense,magic_defense,shield,1,other)
  local log=S.__gm_combat_log_v474
  if log('has_hit',target) then
   local trace=trace_damage(base,magic,defense,magic_defense,shield,1,other,
                            result,main,added,main_ready,added_ready,after_defense,math.round)
   log('native_order',source,target,base,magic,defense,magic_defense,result,trace,scale)
  end
  return math.round(result)
 end
