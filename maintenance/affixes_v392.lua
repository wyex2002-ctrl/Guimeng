-- Installed by the existing Laishi runtime. The native generator keeps its
-- quality calculations, templates and output shape.
do
 local attack='__gm_all_attack_v392'
 local strong='__gm_all_strong_v392'
 local tier='__gm_affix_tier_v392'
 local element_names={'攻火元素','攻冰元素','攻雷元素','攻风元素','攻神元素','攻暗元素','攻幻元素'}
 local elements={}
 local resists={}
 for i,key in ipairs(element_names) do
  elements[key]=true
  resists['防'..string.sub(key,3)]=true
 end
 local attack_slots={头盔=true,项链=true,戒指=true,手镯=true,勋章=true,饰品=true}
 local strong_slots={衣服=true,头盔=true,鞋子=true,手镯=true,勋章=true,饰品=true}
 local crit_slots={衣服=true,勋章=true,饰品=true}
 local rank_cache={}
 local function legacy_attack_chance(n,a,d,rank)
  if a==0 then return 0 end
  local key=((n*8+d)*8+a)*8+rank
  local cached=rank_cache[key]
  if cached then return cached end
  -- Follow only paths on which no attack element has appeared yet. The
  -- remaining defense cap counts picks of distinct legacy resistances.
  local function miss(ordinary,defense,left,cap)
   if left==0 then return 1 end
   local allowed=cap>0 and defense or 0
   local p=ordinary==0 and 1 or 0.35
   local m=p*allowed/(a+allowed)
   local value=0
   if m>0 then value=m*miss(ordinary,defense-1,left-1,cap-1) end
   if ordinary>0 then value=value+(1-p)*miss(ordinary-1,defense,left-1,cap) end
   return value
  end
  local value=1-miss(n,d,rank,2)
  rank_cache[key]=value
  return value
 end
 local function strong_chance(quality)
  if quality>=150 then return 12/150 end
  if quality>=120 then return 9/150 end
  if quality>=80 then return 6/150 end
  if quality>=50 then return 4/150 end
  if quality>=30 then return 2/150 end
  return 1/150
 end
 local function prepare(item,pool,rank,quality)
  local kind=item.子类
  local ordinary,a,d=0,0,0
  for i=#pool,1,-1 do
   local key=pool[i]
   if elements[key] then a=a+1; table.remove(pool,i)
   elseif resists[key] then d=d+1; table.remove(pool,i)
   elseif (kind=='项链' or kind=='戒指') and (key=='最大防御' or key=='最大魔防') then
    table.remove(pool,i)
   else ordinary=ordinary+1 end
  end
  if kind=='项链' or kind=='戒指' then d=0 end
  local chances=0
  if kind=='武器' or attack_slots[kind] then
   chances=legacy_attack_chance(ordinary,a,d,rank)
  end
  if crit_slots[kind] then
   pool[#pool+1]='暴击几率'; pool[#pool+1]='真伤几率'
  end
  if kind=='衣服' then pool[#pool+1]='移动速度' end
  local natural=0
  if kind=='武器' then
   for _,key in ipairs(element_names) do if (tonumber(item[key]) or 0)>0 then natural=natural+1 end end
   if natural>=2 then chances=0 end
  end
  local s=strong_slots[kind] and strong_chance(quality) or 0
  local slots=math.max(0,rank-1)
  if kind=='坐骑' or kind=='符咒' then slots=0 end
  local both=slots>1 and chances*s or 0
  pool.__gm_element={left=slots,actual=0,weapon=kind=='武器',
   weights={math.max(0,1-chances-s+both),chances-both,s-both,both}}
  return true
 end
 local function pick(pool,rand)
  local state=pool.__gm_element
  if not state then return nil end
  local r=state.left
  if r<=0 then return -1 end
  local w=state.weights
  local total=w[1]+w[2]+w[3]+w[4]
  local value=rand(1,1000000)*total*r/1000000
  local wa,ws=w[2]+w[4],w[3]+w[4]
  local index
  if total>0 and value<=wa then
   w[1],w[2],w[3],w[4]=w[2],0,w[4],0
   local key=state.weapon and element_names[rand(1,7)] or attack
   pool[#pool+1]=key
   index=#pool
  elseif total>0 and value<=wa+ws then
   w[1],w[2],w[3],w[4]=w[3],w[4],0,0
   pool[#pool+1]=strong
   index=#pool
  elseif #pool>0 then
   w[1],w[2],w[3],w[4]=w[1]*r,w[2]*(r-1),w[3]*(r-1),w[4]*math.max(0,r-2)
   index=rand(1,#pool)
  else return -1 end
  state.left=r-1
  state.actual=state.actual+1
  return index
 end
 local function affix_action(action,a,b,c,d)
  if not is_laishi() then return nil end
  if action=='base' then
   if a.分类=='装备' then
    a.附加[tier]=1
    if a.名称=='霸龙头盔' then a.防暗元素=0; a.附加[strong]=1 end
   end
  elseif action=='prepare' then return prepare(a,b,c,d)
  elseif action=='pick' then return pick(a,b)
  elseif action=='count' then return a.__gm_element and a.__gm_element.left
  elseif action=='done' then return a.__gm_element and a.__gm_element.actual
  elseif action=='store' then
   if b==attack or b==strong then
    local value=b==strong and (a.子类=='衣服' and 2 or 1) or c
    a.附加[b]=(tonumber(a.附加[b]) or 0)+value
    return true
   end
  end
 end
 S.__gm_affix_v392=affix_action
end
