 local cisha_casts=setmetatable({},{__mode='k'})
 local cisha_hit
 local function prepare_cisha(instance)
  local info=instance.技能信息
  if not info or not info.对象 or info.对象.名称~='刺杀剑术' then return end
  local caster=instance.施法者
  local origin=caster and caster.地图格子
  if not origin or type(origin.x)~='number' or type(origin.y)~='number' then return end
  local hits=instance.命中目标组
  local cast={}
  local first,rest={},{}
  for i=1,#hits do
   local entry=hits[i]
   local target=entry[1]
   local point=target and target.地图格子
   local distance=point and type(point.x)=='number' and type(point.y)=='number'
                     and math.max(math.abs(point.x-origin.x),math.abs(point.y-origin.y))
   if distance and distance<=1 then
    cast[target]={cast=cast,grid=1,target=target}
    first[#first+1]=entry
   else
    if distance==2 then cast[target]={cast=cast,grid=2,target=target} end
    rest[#rest+1]=entry
   end
  end
  -- Resolve near hits first so a miss or an immune target can leave the leech for the far hit.
  for i=1,#first do hits[i]=first[i] end
  for i=1,#rest do hits[#first+i]=rest[i] end
  cisha_casts[instance]=cast
 end
