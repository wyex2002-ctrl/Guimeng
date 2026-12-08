 local function queue_lifesteal(role,target_id,points)
  local hit=pending[target_id]
  if hit and hit.role==role then hit.leech_points=finite(points) end
  return true
 end
 local function settle_lifesteal(hit,source,level)
  if not hit or hit.leech_damage==nil or hit.leech_loss~=nil or hit.source~=actor_key(source) then return end
  hit.leech_loss=math.min(math.max(0,level),hit.leech_damage)
  return level-hit.leech_loss
 end
 local function heal_lifesteal(hit)
  local amount=hit.leech_loss
  if amount<=0 then return 0 end
  local U=get_U()
  local target=actor(hit.role)
  local before=recover_value(target,'hp')
  if not before or before<=0 then return 0 end
  local maxhp=hit.role=='hero' and U.主角MAXHP or target.属性.最大生命值
  if before>=maxhp then return 0 end
  local heal=math.min(amount,maxhp-before)
  local recover=U.窗口相关
  if hit.role=='hero' then
   recover.加血加蓝(heal,1)
  else
   recover.佣兵窗口('恢复',0,heal)
  end
  return math.max(0,recover_value(target,'hp')-before)
 end
 local function record_lifesteal(hit,skill,target,source,healed)
  enqueue('吸血','来源',actor_name(source),'目标',actor_name(target),'技能',skill,
          '吸血点数',hit.leech_points,'暴击倍率百分比',hit.leech_percent,
          '吸血伤害',hit.leech_damage,'实际扣血',hit.leech_loss,'实际回血',healed)
 end
