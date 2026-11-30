 local function check_template_row(state,name,expected,observed)
  local stage='templates'
  if observed then
   for i,key in ipairs(state.fields) do
    if observed[i]~=expected[i] then
     stage=stage..':'..state.key..':'..tostring(name)..':'..key
     return trigger_silent_exit('E_RUNTIME_TEMPLATE',stage)
    end
   end
   return true
  end
  return trigger_silent_exit('E_RUNTIME_TEMPLATE',stage..':'..state.key..':'..tostring(name)..':missing')
 end

 do
  local state=template_states[2]
  local pending={}
  local indices={}
  for i,key in ipairs(state.fields) do indices[key]=i end
  local mana,percentage=indices.消耗魔法,indices.消耗魔法_百分比

  S.__gm_plan_skill_template_v389=function(name,options)
   if not is_laishi() or not ac.ready then return true end
   if ac.locked then return false end
   pending[name]=nil
   local before=state.rows and state.rows[name]
   if not before then return true end
   local map=S[state.key]
   if not check_template_row(state,name,before,template_projection(map[name],state.fields)) then
    return false
   end
   local plan={}
   for i=1,#state.fields do plan[i]=before[i] end
   -- Match the native setter's option order and its two representations of mana.
   for key,value in pairs(options) do
    local i=indices[key]
    if i==percentage then
     plan[percentage],plan[mana]=true,value
    elseif i then
     if i==mana then plan[percentage]=false end
     plan[i]=value
    end
   end
   plan[mana]=S.__gm_half_mp_value_v389(name,plan[mana])
   pending[name]=plan
   return true
  end

  S.__gm_finish_skill_template_v389=function(name)
   local plan=pending[name]
   pending[name]=nil
   if not plan then return true end
   if ac.locked then return false end
   local map=S[state.key]
   if not check_template_row(state,name,plan,template_projection(map[name],state.fields)) then
    return false
   end
   state.rows[name]=plan
   return true
  end
 end
