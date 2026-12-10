 local function monster_resistance(attrs,key,shown)
  local extra=attrs.附加
  local profile=type(extra)=='table' and monster_resistance_profiles[rawget(unproxy(extra),'__gm_resist_template_v485')]
  local original=profile and profile[monster_resistance_index[key]]
  if original then
   local units=0
   if shown>0 then units=math.min(10,math.max(1,math.floor(shown+0.5))) end
   if shown<0 then units=math.max(-10,math.min(-1,math.ceil(shown-0.5))) end
   return original,units,1-units*0.05
  end
  local units=shown/5
  local periodic=periodic_skill_depth>0
  local factor=1-(periodic and math.min(10,units) or units)*0.05
  return shown,units,periodic and factor or math.max(0,factor)
 end
