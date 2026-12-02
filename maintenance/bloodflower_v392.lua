-- Track the native poison status objects so expiry is owned by the engine.
do
 local green,red='灰色药粉','黄色药粉'
 local states=setmetatable({},{__mode='k'})
 local active_blood
 local function current(target,name)
  local row=states[target]
  local value=row and row[name]
  if value and (value.buff.已经消失() or value.buff.del__) then
   row[name]=nil; return nil
  end
  return value
 end
 local function strength(name,data)
  if type(data)~='table' then return 0,0 end
  if name==green then return -(tonumber(data.生命值) or 0),0 end
  return -(tonumber(data.最大防御) or 0),-(tonumber(data.最大魔防) or 0)
 end
 local function blood(target,side)
  if type(target)~='table' or target.所属阵营~='敌方' or target.已经死亡 or target.已经消失 then return false end
  local attrs=target.属性
  if not attrs or (tonumber(attrs.hp) or 0)<=0 then return false end
  if not S.__gm_element_v392('blood',side) or active_blood then return false end
  local old_green,old_red=current(target,green),current(target,red)
  if (old_green and old_green.blood) or (old_red and old_red.blood) then return false end
  local u=get_U()
  local role=u and u.啾啾啵啵 and u.啾啾啵啵()
  local known=type(role)=='table' and type(role.技能)=='table' and role.技能.施毒术
  if not known then return false end
  local sys=get_env_val('Sys')
  local skill=sys and sys.get('skill','施毒术')
  local callback=skill and skill.脚本 and skill.脚本.技能命中
  if type(callback)~='function' then return false end
  local pos=target.地图坐标
  local ctx={id=target.id,applied=false}
  active_blood=ctx
  local args={0,{target.id},pos and math.round(pos.x) or 0,pos and math.round(pos.y) or 0,'__gm_poison_green_v282'}
  local ok,err=pcall(function()
   sys.run('fun',callback,args)
   args[5]='__gm_poison_red_v282'
   sys.run('fun',callback,args)
  end)
  active_blood=nil
  if not ok then error(err,0) end
  return ctx.applied
 end
 local function action(mode,target,name,data,buff)
  if not is_laishi() then return nil end
  if mode=='blood' then return blood(target,name) end
  if name~=green and name~=red then return nil end
  local ctx=active_blood
  local triggered=ctx and ctx.id==target.id and type(data)=='table'
  if mode=='allow' then
   local original=current(target,name)
   if triggered then
    if name==green then data.生命值=(tonumber(data.生命值) or 0)*2
    else
     data.最大防御=(tonumber(data.最大防御) or 0)*2
     data.最大魔防=(tonumber(data.最大魔防) or 0)*2
    end
    data.__gm_blood_v392=true
   end
   if original and (original.blood or triggered) then
    local one,two=strength(name,data)
    if one<=original.one and two<=original.two then return false end
   end
  elseif mode=='record' then
   local row=states[target]
   if not row then row={};states[target]=row end
   local one,two=strength(name,data)
   row[name]={buff=buff,one=one,two=two,blood=triggered and data.__gm_blood_v392==true}
   if row[name].blood then ctx.applied=true end
  end
 end
 S.__gm_poison_v392=action
 G_ROOT.__gm_poison_v392=action
end
