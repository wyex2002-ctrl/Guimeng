 local defensive_names={魔法盾=true,阴阳法环=true,幽灵盾=true,神圣战甲术=true}
 local function defensive_states(target)
  local buffs=read(native_actor(target),'BUFF组')
  if type(buffs)~='table' then return end
  local names={}
  for i=1,#buffs do
   local buff=buffs[i]
   local identify,removed,destroyed=read(buff,'取标识'),read(buff,'已经消失'),read(buff,'已销毁')
   if type(identify)=='function' then
    local name=identify()
    if defensive_names[name] and not (removed and removed() or destroyed and destroyed()) then
     names[#names+1]=name
    end
   end
  end
  if #names>0 then return table.concat(names,',') end
 end
