do
 local requests=setmetatable({},{__mode='k'})
 local function potion_mana(action,a,b,c,d,e)
  if not is_laishi() then return end
  if action=='low' then
   local actor,enabled,low,group=a,b,c,d
   if group~=2 or not requests[actor] then return low end
   local u=get_U()
   local merc=actor==u.佣兵对象 and actor
   local mp=finite(merc and merc.属性.当前法力值 or u.主角MP)
   local request=requests[actor]
   if not enabled or not mp or e>=request.expires or mp>=request.cost then
    requests[actor]=nil
    return low
   end
   return true
  end
  if action=='used' then
   if a and (b==2 or b=='compound') then requests[a]=nil end
   return
  end
  local u=get_U()
  local merc=action=='merc' and u.佣兵对象
  local actor=merc or get_env_val('FXru胃啪')
  local cost=finite(a)
  local mp=finite(b) or finite(merc and merc.属性.当前法力值 or u.主角MP)
  local maximum=finite(merc and merc.属性.最大法力值 or u.主角MAXMP)
  if not actor or (action=='merc' and not merc) or not cost or not mp or not maximum
     or cost<=0 or cost>maximum or mp>=cost or (c and c>0 and (finite(u.主角HP) or 0)<c) then return end
  local g=get_env_val('Gly独')
  if not g or type(g.__gm_potion_ms_v294)~='function' then return end
  if d then
   local target=g.事件对象(d)
   if not target or target.HP<=0 then return end
  end
  requests[actor]={cost=cost,expires=g.__gm_potion_ms_v294()+3500}
 end
 S.__gm_potion_mana_v504=potion_mana
 G_ROOT.__gm_potion_mana_v504=S.__gm_potion_mana_v504
end
