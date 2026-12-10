 local cisha_casts=setmetatable({},{__mode='k'})
 local cisha_hit
 local function cisha_distance(origin,target)
  local point=type(target)=='table' and target.地图格子
  if origin and type(origin.x)=='number' and type(origin.y)=='number'
   and point and type(point.x)=='number' and type(point.y)=='number' then
   return math.max(math.abs(point.x-origin.x),math.abs(point.y-origin.y))
  end
 end
 local function cisha_shift()
  local engine,keys=get_env_val('引擎'),get_env_val('L常量')
  if engine and type(engine.取按键事件)=='function' and keys and keys.键_SHIFT then
   return engine:取按键事件(keys.键_SHIFT) and '按住' or '未按'
  end
  return '未记录'
 end
 local function capture_cisha(instance)
  local info=instance.技能信息
  local caster=instance.施法者
  if not caster or not info or not info.对象 or info.对象.名称~='刺杀剑术' then return end
  local origin,target=caster.地图格子,instance.目标
  local launch={}
  local faction=caster.所属阵营=='敌方' and '友方' or '敌方'
  for _,obj in pairs(S.屏幕事件组 or {}) do
   if type(obj)=='table' and obj~=caster and obj.所属阵营==faction then
    launch[obj]=cisha_distance(origin,obj)
   end
  end
  if type(target)=='table' and target~=caster then launch[target]=cisha_distance(origin,target) end
  cisha_casts[instance]={launch=launch,shift=cisha_shift()}
 end
 local function prepare_cisha(instance)
  local info=instance.技能信息
  if not info or not info.对象 or info.对象.名称~='刺杀剑术' then return end
  local caster=instance.施法者
  local origin=caster and caster.地图格子
  if not origin or type(origin.x)~='number' or type(origin.y)~='number' then return end
  local hits,locked=instance.命中目标组,instance.__gm_cisha_target_v139
  local cast=cisha_casts[instance] or {launch={},shift='未记录'}
  local first,rest={},{}
  for i=1,#hits do
   local entry=hits[i]
   local target=entry[1]
   local distance=cisha_distance(origin,target)
   local moved=target==locked and distance and distance>2
   local near=distance and distance<=1
   if near or distance==2 or moved then
    cast[target]={cast=cast,grid=near and 1 or 2,target=target,distance=distance,moved=moved,
                  launch=cast.launch[target]}
   end
   if near then first[#first+1]=entry else rest[#rest+1]=entry end
  end
  -- Resolve near hits first so a miss or an immune target can leave the leech for the far hit.
  for i=1,#first do hits[i]=first[i] end
  for i=1,#rest do hits[#first+i]=rest[i] end
  cisha_casts[instance]=cast
 end
