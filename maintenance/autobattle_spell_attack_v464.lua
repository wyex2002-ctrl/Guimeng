 local function ranged_attack_executor(hero,target,ctx,reach,slot)
  if ranged_input_busy(hero) then
   clear_route(hero,false)
   return true
  end
  -- The bot owns movement and the attack target while ranged mode is active.
  hero.攻击目标=nil
  local pos,goal=hero.地图格子,target.地图格子
  if not in_attack_range(pos,goal,reach,true) then
   if hero.当前状态 and hero.当前状态>2 then return true end
   clear_attack(hero)
   return start_route(hero,goal,ctx,reach,true)
  end
  clear_route(hero,true)
  if not slot or hero.抵达目标点==false or hero.当前状态~=0 or
     (hero.硬直 or 0)>0 or hero.属性.禁攻击 then return true end

  -- The native method validates the explicit target and owns cost and cooldown.
  clear_attack(hero)
  state.spell_key=slot.key
  local cast=hero:技能释放(slot.name,true,target,nil,false)
  if hero.下次技能==slot.name then
   hero.下次技能=nil
   if hero.__gm_queued_skill_v155==slot.name then
    hero.__gm_queued_skill_v155,hero.__gm_queued_target_v155=nil,nil
   end
  end
  if hero.攻击目标==target then hero.攻击目标=nil end
  if hero.远程目标==target then
   state.attack,state.attack_hero=target,hero
  end
  if cast then
   if not state.ranged_lock and is_ranged_enemy(target) then state.ranged_lock={target=target} end
  else
   slot.bot_retry_until=ctx.time+400
  end
  return true
 end
