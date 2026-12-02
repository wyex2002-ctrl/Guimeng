-- Shared element calculations for the original hit callbacks and skill readers.
do
 local elements={'攻火元素','攻冰元素','攻雷元素','攻风元素','攻神元素','攻暗元素','攻幻元素'}
 local resistance={}
 for _,key in ipairs(elements) do resistance[key]='防'..string.sub(key,3) end
 local snapshots=setmetatable({},{__mode='k'})
 local activated
 local weapon_slot={hero=1,merc=397}
 local function number(value)
  return type(value)=='number' and value==value and value~=math.huge and value~=-math.huge and value or 0
 end
 local function item_attr(item,key)
  local attr=item and item.属性
  local value=type(attr)=='table' and attr[key] or nil
  return number(value==nil and item and item[key] or value)
 end
 local function equipment(side)
  local slot=weapon_slot[side]
  local bag=S.包裹物品组
  if not slot or type(bag)~='table' then return nil,{},0,0,false end
  local start=side=='merc' and 397 or 1
  local weapon,mark=nil,nil
  local attack,strong,blood=0,0,false
  for i=start,start+12 do
   local cell=bag[i]
   local item=type(cell)=='table' and cell.道具 or nil
   if type(item)=='table' and item.分类=='装备' then
    if item.子类=='武器' then weapon=item elseif item.子类=='饰品' then mark=item end
    local extra=item.附加
    if type(extra)=='table' then
     attack=attack+math.max(0,number(extra.__gm_all_attack_v392))
     strong=strong+math.max(0,number(extra.__gm_all_strong_v392))
    end
    if item.名称=='血花落照' then blood=true end
   end
  end
  return weapon,mark,attack,strong,blood
 end
 local function actor(side)
  if side=='merc' then
   local u=get_U()
   return u and u.佣兵对象
  end
  return get_env_val('FXru胃啪')
 end
 local function actor_side(id)
  if id==0 then return 'hero' end
  if id==nil then return nil end
  local merc=actor('merc')
  if merc and merc.id==id then return 'merc' end
 end
 local function current(side,attributes)
  local weapon,mark,attack,strong,blood=equipment(side)
  local obj=attributes and nil or actor(side)
  local source=attributes or (obj and obj.属性) or {}
  local values,selected,high,armed={},nil,-1,false
  for _,key in ipairs(elements) do
   local own=item_attr(weapon,key)>0
   local value=math.max(0,number(source[key])+(own and not source.__gm_augmented_v392 and attack or 0))
   if own then armed=true end
   values[key]=value
   if (own or item_attr(mark,key)>0) and value>high then selected,high=key,value end
  end
  return {values=values,selected=armed and selected or nil,strong=strong,blood=blood}
 end
 local function sum(side,attributes)
  local now=current(side,attributes)
  local value=0
  for _,key in ipairs(elements) do value=value+now.values[key] end
  return value
 end
 local function element_context(side,key,target,skill,source_a)
  local rkey=resistance[key]
  local id=target and target.id
  local dest=target and target.属性 or {}
  local side_to=actor_side(id)
  local physical=skill~='自然' and skill~='灵魂' and skill~='魔法'
  local ctx={delta=0,weak=1,factor=1,physical=physical,target=dest,player=side_to,
             ignore=skill=='破防' or skill=='无视'}
  if not rkey then return ctx end
  local original=number(dest[rkey])
  local raw=side_to and math.max(0,original) or original
  local extra=0
  if side_to then
   local _,_,_,strong=equipment(side_to)
   local enchants=S.__gm_enchant_strength_v392
   extra=strong+(enchants and enchants[side_to] or 0)
  end
  local shot=activated and activated.side==side and activated or nil
  local points=source_a or (shot or current(side)).values[key] or 0
  local r=side_to and 0 or original
  local delta=r>0 and -3*points or (r<0 and 2*points or points)
  local weak=r<0 and 1+points*0.005 or 1
  local dodge=number(dest.元素躲避)
  local g=get_env_val('Gly独')
  if delta>0 and dodge>0 and g and g.取随机数(1,100)<dodge then delta,weak=0,1 end
  ctx.delta,ctx.weak,ctx.factor=delta,weak,1-math.min(10,extra+raw/5)*0.05
  return ctx
 end
 local function defense_roll(a,b)
  local lo,hi=math.floor(math.min(a,b)),math.ceil(math.max(a,b))
  if lo==hi then return lo end
  local g=get_env_val('Gly独')
  return g and g.取随机数(lo,hi) or lo
 end
 local function calculate(ctx,base,defense,magic,bypass)
  if type(ctx)~='table' then return nil end
  defense=number(defense)
  local attrs=ctx.target
  if not ctx.ignore and bypass~=2 and defense>=0 then
   local lo=number(ctx.physical and attrs.最小防御 or attrs.最小魔防)
   local hi=number(ctx.physical and attrs.最大防御 or attrs.最大魔防)
   if ctx.player then
    lo=number(attrs.最小防御)+number(attrs.最小魔防)
    hi=number(attrs.最大防御)+number(attrs.最大魔防)
   end
   if hi<0 then defense=defense_roll(lo,hi) end
  end
  if ctx.physical and ctx.delta>0 then
   local m=number(magic)
   if not ctx.ignore and (magic==nil or (m>=0 and number(attrs.最大魔防)<0)) then
    m=defense_roll(number(attrs.最小魔防),number(attrs.最大魔防))
   end
   return (math.max(0,base-defense)+math.max(0,ctx.delta-m))*ctx.weak*ctx.factor
  end
  return math.max(0,base+ctx.delta-defense)*ctx.weak*ctx.factor
 end
 local merc_melee={刺客普通攻击=true,刺客双手攻击=true,佣兵_跳斩=true}
 local function ranged_primary(skill)
  if type(skill)~='table' or skill.目标类型~='敌方' or skill.施放位置~='目标'
   or (skill.施法距离 or 0)<=1 or (skill.类型~=0 and skill.类型~=1)
   or (skill.穿透模式 or 0)>0 or (skill.地表持续时间 or 0)>0 or type(skill.作用范围)~='table' then return false end
  for direction=1,8 do
   local area=skill.作用范围[direction]
   if type(area)~='table' or #area>1 then return false end
   local point=area[1]
   if point and (point.x~=0 or point.y~=0) then return false end
  end
  return true
 end
 local function hit(instance,fn,source,target,skill,ratio,extra,token,original)
  local old=activated
  local shot=snapshots[instance]
  activated=shot
  local attrs=target and target.属性
  local hp=attrs and attrs.hp
  local ok,result=pcall(fn,source,target,skill,ratio,extra,token,original)
  activated=old
  if not ok then error(result,0) end
  if shot and shot.side=='merc' and not shot.used and instance.目标==target
   and (merc_melee[skill] or ranged_primary(instance.对象))
   and hp and attrs.hp<hp and type(result)=='table' and (result[2]==0 or result[2]==1) then
   shot.used=true
   if S.__gm_poison_v392 then S.__gm_poison_v392('blood',target,'merc') end
  end
  return result
 end
 local enchants={玄武天王核心=true,青龙天王核心=true,朱雀天王核心=true,白虎天王核心=true,
  赤龙的法器=true,沃玛教主的利爪=true,触龙神的毒囊=true,骷髅教主的火种=true,罪孽教主的长舌=true,
  牛魔王的尖角=true,震天魔神的权杖=true,霸王教主的巨刃=true,火影的光辉=true,骷髅魔王的火种=true,阎昆魔素=true}
 S.__gm_enchant_strength_v392={hero=0,merc=0}
 S.__gm_resist_enchant_v392=enchants
 S.__gm_defense_key_v392={}
 for _,key in pairs(resistance) do S.__gm_defense_key_v392[key]=true end
 local function control(action,a,b,c,d,e,...)
  if action=='hit' then return hit(a,b,c,d,e,...) end
  if not is_laishi() then return nil end
  if action=='capture' then
   local side=type(b)=='string' and b or actor_side(b and b.id)
   if side then
    local shot=current(side)
    shot.side=side
    snapshots[a]=shot
   end
  end
  if action=='sum' then return sum(a,b) end
  if action=='value' then
   local shot=activated and activated.side==a and activated or current(a,b)
   return shot.values[c]
  end
  if action=='select' then
   local shot=activated and activated.side==a and activated or current(a)
   return true,(type(b)=='table' and b.元素) or shot.selected
  end
  if action=='out' then return element_context(a,b,c,d and d.伤害方式,e) end
  if action=='unstamped' and type(a)~='table' then return element_context(nil,nil,b,c and c.伤害方式) end
  if action=='effective' then
   local side=actor_side(a and a.id)
   if side then
    local values=current(side,b).values
    for key,value in pairs(values) do b[key]=value end
    b.__gm_augmented_v392=true
   end
  end
  if action=='base_only' and type(a)=='table' then return b end
  if action=='active' then return true end
  if action=='in' then
   local g=get_env_val('Gly独')
   local target=g and g.事件对象(a)
   local key=b and b.附加 and b.附加.攻击元素
   return element_context(nil,key,target,c and c.显示名,key and number(b[key]))
  end
  if action=='calculate' then return calculate(a,b,c,d,e) end
  if action=='round' then return math.floor(math.max(0,a)) end
  if action=='blood' then local _,_,_,_,enabled=equipment(a); return enabled end
 end
 S.__gm_element_v392=control
 G_ROOT.__gm_element_v392=control
end
