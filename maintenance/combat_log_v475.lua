do
 local pending,recovery,active,hints={},{},{},{}
 local item_sources=setmetatable({},{__mode='k'})
 local items={}
 local lines={}
 local dropped,bytes,next_flush=0,0,0
 local initialized,disabled=false,false
 local path='Log/guimeng_combat_latest.txt'
 local function field(x)
  if type(x)=='number' then return string.format('%.10g',x) end
  if type(x)=='string' then return (x:gsub('[%c]',' '):sub(1,128)) end
  return '-'
 end
 local function actor(side)
  local U=get_U()
  if side=='merc' then return U and U.佣兵对象 end
  return get_env_val('FXru胃啪')
 end
 local function read(obj,key)
  if type(obj)~='table' then return end
  local value=rawget(obj,key)
  if value~=nil then return value end
  local backing=rawget(obj,'__数据')
  if type(backing)=='table' then return rawget(backing,key) end
 end
 local function actor_key(obj)
  if type(obj)~='table' then return obj end
  -- The public hero API does not expose id. An unknown key invokes the engine's exit handler.
  if obj==S.Hero or obj==actor('hero') then return 0 end
  local id=read(obj,'id')
  if id~=nil then return id end
  if obj==actor('merc') then return obj.id end
  return obj
 end
 local function side(obj)
  if type(obj)~='table' then return end
  local id=actor_key(obj)
  if id==0 then return 'hero' end
  local merc=actor('merc')
  if merc and (obj==merc or id==actor_key(merc)) then return 'merc' end
 end
 local function actor_name(obj)
  if type(obj)~='table' then return '-' end
  local role=side(obj)
  local name=read(obj,'名称') or read(obj,'名字') or read(read(obj,'属性'),'名称')
  name=name or (role=='hero' and '主角' or role=='merc' and '佣兵') or '角色'
  return field(name)..'#'..field(actor_key(obj))
 end
 local function native_actor(obj)
  if obj==actor('hero') and type(S.Hero)=='table' then return S.Hero end
  return obj
 end
 local function attribute(obj,key)
  return read(read(native_actor(obj),'属性'),key)
 end
 local function shield_percent(obj)
  local buffs=read(native_actor(obj),'BUFF组')
  if type(buffs)~='table' then return 0 end
  local sum=0
  for i=1,#buffs do
   local buff=buffs[i]
   local name,removed,destroyed,attributes=read(buff,'取标识'),read(buff,'已经消失'),read(buff,'已销毁'),read(buff,'取属性表')
   if name and attributes and name()=='魔法盾' and not (removed and removed() or destroyed and destroyed()) then
    sum=sum+math.max(0,finite(read(attributes(),'伤害减免')) or 0)
   end
  end
  return sum
 end
 local function enqueue(kind,...)
  if #lines>=512 then
   dropped=dropped+1
   return
  end
  local row={os.date('%H:%M:%S'),kind}
  for i=1,select('#',...),2 do
   local key,value=select(i,...)
   if value~=nil then row[#row+1]=key..'='..field(value) end
  end
  lines[#lines+1]=table.concat(row,'  ')
 end
 local function start(source,target,skill)
  if (side(source) or side(target)) and type(target)=='table' then
   pending[actor_key(target)]={source=actor_key(source),skill=skill}
  end
 end
 local function stage(action,source,target,a,b,c,d,e,f,g)
  if source=='hero' or source=='merc' then source=actor(source) end
  if action=='incoming_reduce' then
   if target==0 then target=actor('hero')
   else
    local merc=actor('merc')
    if not merc or actor_key(merc)~=target then return end
    target=merc
   end
  end
  local hit=pending[actor_key(target)]
  if not hit or (source~=nil and hit.source~=actor_key(source)) then return end
  if action=='native_base' then hit.base,hit.skill_scale=a,b
  elseif action=='element' then
   hit.roll,hit.defense,hit.magic_defense,hit.element,hit.weak,hit.resist,hit.after_defense=a,b,c,d,e,f,g
  elseif action=='reduction' then
   hit.before_reduce,hit.reduce=a,b
   local total=math.max(0,finite(attribute(target,'伤害减免')) or 0)
   local shield=math.min(total,shield_percent(target))
   hit.shield=math.max(0,b-math.ceil(a*(total-shield)/100))
  elseif action=='incoming_reduce' then
   local shield=shield_percent(target)
   hit.shield=math.max(0,math.floor(a*(b+shield/100))-math.floor(a*b))
  elseif action=='script_pre' or action=='native_pre' then hit.before_crit=a
  elseif action=='native_crit' then hit.before_crit,hit.crit_percent=a,b*100
  elseif action=='script_crit' then hit.before_crit,hit.crit_percent,hit.after_crit=a,b,c
  end
 end
 local function value(obj,key)
  return finite(attribute(obj,key))
 end
 local function hit_snapshot(source,target)
  if not (side(source) or side(target)) then return end
  local key=actor_key(target)
  local context=pending[key]
  if context and context.source==actor_key(source) then pending[key]=nil else context={} end
  context.hp=value(target,'hp')
  context.mitigation=value(target,'伤害减免')
  return context
 end
 local function hit_record(hit,skill,target,source,amount,crit)
  local hp=value(target,'hp')
  local after=hp and math.max(0,hp)
  local lost=hit.hp and after and math.max(0,hit.hp-after)
  local outcome=amount==-1 and '未命中' or (crit and '暴击' or '普通')
  local remaining=amount and lost and amount>=0 and math.max(0,amount-lost) or nil
  enqueue(hit.periodic and '持续伤害' or '伤害','来源',actor_name(source),'目标',actor_name(target),'技能',skill,
          '状态',hit.status,'药水或道具',hit.item,'结果',outcome,
          '防御前',hit.roll,'防御扣减参数',hit.defense,'魔防扣减参数',hit.magic_defense,
          '元素伤害差值',hit.element,'弱元素系数',hit.weak,'元素减伤系数',hit.resist,'防御元素结算后',hit.after_defense,
          '技能结算基值',hit.base,'技能系数',hit.skill_scale,'减伤前',hit.before_reduce,'属性减伤量',hit.reduce,
          '暴击前',hit.before_crit,'暴击倍率百分比',hit.crit_percent,'暴击后',hit.after_crit,
          '目标减伤属性',hit.mitigation,'护盾吸收',hit.shield,'送入结算',amount and math.max(0,amount),'实际扣血',lost,
          '过杀',hit.overkill or (after and after>0 and 0 or nil),
          '其余未扣血差额',remaining and math.max(0,remaining-(hit.overkill or 0)),
          '目标血量原值',hit.hp,'目标血量结算后',after)
 end
 local function apply_hit(original,skill,target,source,amount,crit,periodic,status,item,...)
  local ok,hit=pcall(hit_snapshot,source,target)
  if not ok or not hit then return original(target,source,amount,crit,...) end
  hit.periodic,hit.status,hit.item=periodic,status,item
  local key=actor_key(target)
  local prior=active[key]
  active[key]=hit
  original(target,source,amount,crit,...)
  active[key]=prior
  pcall(hit_record,hit,skill,target,source,amount,crit)
 end
 local function health_loss(target,level)
  local hit=active[actor_key(target)]
  if hit then hit.overkill=math.max(0,-level) end
 end
 local function recover_value(target,key)
  return (type(target)=='table' and finite(target[key:upper()])) or value(target,key)
 end
 local function recovery_start(recipient,kind,requested)
  local hint=hints[recipient] or (recipient=='hero' and items[#items])
  hints[recipient]=nil
  if type(requested)~='number' or requested<=0 then return end
  local target=actor(recipient)
  local key=(recipient=='hero' and kind~=nil or recipient=='merc' and kind==0) and 'hp' or 'mp'
  local skill
  if not hint then
   local actor_id=actor_key(target)
   for _,hit in pairs(pending) do
    if hit.source==actor_id then skill=hit.skill; break end
   end
  end
  recovery[recipient]={target=target,key=key,requested=requested,before=recover_value(target,key),hint=hint,skill=skill}
 end
 local function record_recovery(entry)
  local target,key,requested,before=entry.target,entry.key,entry.requested,entry.before
  local after=recover_value(target,key)
  local maximum=value(target,'max'..key)
  local change=before and after and after-before
  local got=change and math.max(0,change)
  local action=key=='hp' and '治疗' or '回蓝'
  enqueue(entry.periodic and '持续'..action or action,'目标',actor_name(target),'触发者',entry.source,
          '来源',entry.hint,'技能',entry.skill,'状态',entry.status,'请求',requested,
          '即时到账',got,'即时未到账',got and math.max(0,requested-got),'原值',before,'结算后',after,'上限',maximum)
 end
 local function recovery_end(recipient)
  local entry=recovery[recipient]
  recovery[recipient]=nil
  if entry then
   entry.periodic=entry.hint=='自动恢复'
   record_recovery(entry)
  end
 end
 local function periodic_details(buff)
  local status=read(read(buff,'状态'),'标识')
  return status,read(buff,'绑定技能'),read(buff,'来源对象'),item_sources[buff]
 end
 local function periodic_restore(key,original,buff,target,amount,limit)
  local status,skill,source,item=periodic_details(buff)
  local entry
  if type(amount)=='number' and amount>0 and (side(target) or side(source)) then
   entry={target=target,key=key,requested=amount,before=value(target,key),periodic=true,
          skill=skill,status=status,source=actor_name(source),hint=item}
  end
  original(target,amount,limit)
  if entry then pcall(record_recovery,entry) end
 end
 local function flush()
  if #lines==0 then return end
  local text=table.concat(lines,'\n')..'\n'
  if dropped>0 then text=('[缓冲已满] 省略 %d 条\n'):format(dropped)..text end
  local reset=bytes==0 or bytes+#text>1024*1024
  local out=io.open(path,reset and 'wb' or 'ab')
  if not out then return end
  if reset then out:write('[归梦战斗日志] v1.475 ',os.date('%Y-%m-%d %H:%M:%S'),'\n') end
  local wrote=out:write(text)
  local closed=out:close()
  if not wrote or not closed then return end
  bytes=(reset and 0 or bytes)+#text
  lines,dropped={},0
 end
 local function tick()
  if not is_laishi() then return end
  if not initialized then
   initialized=true
   local flag=io.open('Log/guimeng_combat.off','rb')
   if flag then flag:close(); disabled=true end
  end
  if disabled then return end
  if next(pending) then pending={} end
  if next(active) then active={} end
  if next(hints) then hints={} end
  if #items>0 then items={} end
  if #lines==0 then return end
  local time=os.time()
  if time<next_flush and next_flush-time==1 then return end
  next_flush=time+1
  flush()
 end
 S.__gm_combat_log_tick_v474=tick
 S.__gm_combat_log_v474=function(action,...)
  local logging=not disabled and is_laishi()
  if action=='apply_hit' then
   local original,skill,target,source,amount,crit=...
   if not logging then return original(target,source,amount,crit,select(7,...)) end
   return apply_hit(original,skill,target,source,amount,crit,false,nil,nil,select(7,...))
  elseif action=='periodic_damage' then
   local original,buff,target,source,amount,crit=...
   if not logging then return original(target,source,amount,crit,select(7,...)) end
   local status,skill,_,item=periodic_details(buff)
   return apply_hit(original,skill,target,source,amount,crit,true,status,item,select(7,...))
  elseif action=='periodic_hp' or action=='periodic_mp' then
   local original,buff,target,amount,limit=...
   if not logging then return original(target,amount,limit) end
   return periodic_restore(action=='periodic_hp' and 'hp' or 'mp',original,buff,target,amount,limit)
  end
  if not logging then return end
  if action=='start' then pcall(start,...)
  elseif action=='item_enter' then local item=...; items[#items+1]=read(item,'名称') or false
  elseif action=='item_leave' then if #items>0 then items[#items]=nil end
  elseif action=='item_buff' then
   local buff=...
   local item=items[#items]
   if item and type(buff)=='table' then item_sources[buff]=item end
  elseif action=='health_loss' then pcall(health_loss,...)
  elseif action=='recover_hint' then local recipient,hint=...; hints[recipient]=hint
  elseif action=='merc_potion' then
   local slot=...
   local U=get_U()
   local bag=U and U.佣兵背包
   local name=read(read(read(bag,slot),'道具'),'名称')
   if name then hints.merc=name end
  elseif action=='merc_auto_potion' then
   local item=...
   hints.merc=read(item,'名称')
  elseif action=='recover_start' then pcall(recovery_start,...)
  elseif action=='recover_end' then pcall(recovery_end,...)
  else pcall(stage,action,...) end
 end
 G_ROOT.__gm_combat_log_v474=S.__gm_combat_log_v474
end
