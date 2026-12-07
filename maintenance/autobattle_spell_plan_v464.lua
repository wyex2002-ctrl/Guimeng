 local function in_attack_range(origin,goal,reach,ranged)
  if ranged then return G_ROOT.判断是否在攻击范围(origin,goal,reach)>=0 end
  return melee_distance(origin.x,origin.y,goal.x,goal.y)<=reach
 end

 local function ranged_input_busy(hero)
  local input=hero.__gm_repeat_skill_v229
  return input.keys_held or input.mouse_busy or hero.下次技能~=nil
 end

 local function can_pay_for_spell(attr,skill)
  local mp=finite(skill.消耗魔法) or 0
  local hp=finite(skill.消耗生命) or 0
  if skill.消耗魔法_百分比 then mp=math.ceil(mp*(finite(attr.maxmp) or 0)/100) end
  if skill.消耗生命_百分比 then hp=math.ceil(hp*(finite(attr.maxhp) or 0)/100) end
  return (finite(attr.mp) or 0)>=mp and attr.hp>=hp
 end

 local function select_bot_spell(hero,target,t)
  local repeat_state=hero.__gm_repeat_skill_v229
  local slots=repeat_state and repeat_state.slots
  if not slots or not repeat_state.active or target.屏幕可视==false or
     type(hero.技能释放)~='function' or type(G_ROOT.判断是否在攻击范围)~='function' then return end
  local pos,goal=hero.地图格子,target.地图格子
  local max_reach,ready_reach,first,first_range,second,second_range
  for key,slot in pairs(slots) do
   local info=hero.技能信息 and hero.技能信息[slot.name]
   local skill=info and info.对象
   local reach=skill and finite(skill.施法距离)
   if reach and reach>1 and info.可用~=false and skill.施放位置=='目标' and skill.目标类型=='敌方' and
      slot.entry.绑定技能==slot.name and
      slot.entry.键值==key and slot.entry.事件==slot.event and can_pay_for_spell(hero.属性,skill) then
    max_reach=math.max(max_reach or 0,reach)
    if not info.开始CD效果 and info.可触发~=false and
       (not slot.bot_retry_until or t>=slot.bot_retry_until) then
     ready_reach=math.max(ready_reach or 0,reach)
     if in_attack_range(pos,goal,reach,true) then
      if key~=state.spell_key then first,first_range=slot,reach
      else second,second_range=slot,reach end
     end
    end
   end
  end
  if first then return first_range,first end
  if second then return second_range,second end
  return ready_reach or max_reach
 end
