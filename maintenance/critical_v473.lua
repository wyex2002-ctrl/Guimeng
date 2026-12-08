 local crit_stat='暴击伤害'
 local crit_at_200={武器=50,项链=40,戒指=30}
 local function critical_range(item,quality,rank)
  local cap=crit_at_200[item.子类]
  local tier_multiplier=tier_multipliers[rank]
  if not cap or not tier_multiplier then return end
  -- Integer percentages keep exact bounds at the rounding boundaries.
  local q=math.max(15,tonumber(quality) or 200)
  local budget=q*cap*math.floor(tier_multiplier*100+0.5)
  return math.ceil(budget/105000),math.ceil(budget/35000)
 end
 local function critical_limit(item)
  local extra=item.附加
  local count=type(extra)=='table' and tonumber(extra.条数) or nil
  if not count or count<1 then return nil end
  local _,high=critical_range(item,extra.等级,math.min(7,math.max(3,count+1)))
  return high
 end
 local function critical_percent(side,points)
  points=tonumber(points) or 0
  local bag=S.包裹物品组
  if type(bag)=='table' and points>0 then
   local start=side=='merc' and 397 or 1
   local excess=0
   for i=start,start+12 do
    local slot=bag[i]
    local item=type(slot)=='table' and slot.道具 or nil
    if type(item)=='table' and crit_at_200[item.子类] then
     local attr=item.属性
     local value=tonumber(type(attr)=='table' and attr[crit_stat] or item[crit_stat]) or 0
     local limit=critical_limit(item)
     if limit then excess=excess+math.max(0,value-limit) end
    end
   end
   points=math.max(0,points-excess)
  end
  return 125+points
 end
