 local function spell_cast(caster,name,config,hp,mp)
  if not side(caster) or type(name)~='string' or name=='' or name=='普通攻击' or name=='刺客普通攻击' then return end
  enqueue('施法','施法者',actor_name(caster),'技能',name,'伤害方式',read(config,'伤害方式'),
          '目标类型',read(config,'目标类型'),'技能类型',read(config,'类型'),'耗血',hp,'耗蓝',mp)
 end
 local function cast_hero(caster,name,skill,hp,mp)
  spell_cast(caster,name,read(skill,'对象'),hp,mp)
 end
 local function cast_event(caster,config,instance)
  if type(instance)=='table' then spell_cast(caster,read(config,'名称'),config) end
 end
 local function status_applied(buff)
  local target,source=read(buff,'作用对象'),read(buff,'来源对象')
  if not (side(target) or side(source)) then return end
  local name,skill=periodic_details(buff)
  if not name then return end
  local config,attrs=read(buff,'配置表'),read(buff,'属性')
  local keys={'伤害减免','抵抗真伤','抵抗暴击','最大防御','最大魔防','生命值','法力值','最大生命','最大法力',
              '攻击速度','移动速度','禁止移动','禁止攻击'}
  local effects={}
  for _,key in ipairs(keys) do
   local amount=finite(read(config,key)) or finite(read(attrs,key))
   if amount and amount~=0 then effects[#effects+1]=key..'='..field(amount) end
  end
  enqueue('状态生效','来源',actor_name(source),'目标',actor_name(target),'技能',skill,'状态',name,
          '持续时间',read(buff,'持续时间'),'触发间隔',read(buff,'触发间隔'),
          '伤害减免百分比',read(config,'伤害减免'),'破防抵抗',read(config,'抵抗真伤'),
          '生命每跳',read(attrs,'生命值'),'法力每跳',read(attrs,'法力值'),
          '效果',#effects>0 and table.concat(effects,',') or nil)
 end
