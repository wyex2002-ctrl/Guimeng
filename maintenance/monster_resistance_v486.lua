 local function monster_resistance(attrs,key,shown)
  local extra=attrs.附加
  local profile=type(extra)=='table' and monster_resistance_profiles[rawget(unproxy(extra),'__gm_resist_template_v485')]
  local original=profile and profile[monster_resistance_index[key]]
  local periodic=periodic_skill_depth>0
  if original then
   if not periodic then
    local rounded=shown<0 and math.ceil(shown-0.5) or math.floor(shown+0.5)
    local units=math.max(-10,math.min(10,rounded))
    return original,units,1-units*0.05
   end
   local rating=monster_resistance_values[original]
   local bonus=shown-rating[1]
   if bonus==0 then return original,rating[2],rating[3] end
   original=original+bonus
  else
   original=shown
  end
  local units=original/5
  local used=periodic and math.min(10,units) or units
  local factor=1-used*0.05
  return original,units,periodic and factor or math.max(0,factor)
 end
