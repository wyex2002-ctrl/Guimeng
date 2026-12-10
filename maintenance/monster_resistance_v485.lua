 local monster_resistance_index={}
 for index,key in ipairs(monster_resistance_keys) do monster_resistance_index[key]=index end

 local function copy_template_fields(source)
  local out={}
  if type(source)=='table' then
   for key,value in pairs(unproxy(source)) do out[key]=value end
  end
  return out
 end

 local function monster_template(name,stock)
  local profile=monster_resistance_profiles[name]
  if not profile or type(stock)~='table' then return stock end
  local template=copy_template_fields(stock)
  local stats,extra=copy_template_fields(template.属性集),copy_template_fields(template.附加)
  for index,key in ipairs(monster_resistance_keys) do
   local shown=monster_resistance_values[profile[index]][1]
   template[key],stats[key]=shown,shown
  end
  extra.__gm_resist_template_v485=name
  template.属性集,template.附加=S.数据保护(stats),S.数据保护(extra)
  return S.数据保护(template)
 end

 local function monster_resistance(attrs,key,shown)
  local extra=attrs.附加
  local profile=type(extra)=='table' and monster_resistance_profiles[rawget(unproxy(extra),'__gm_resist_template_v485')]
  local original=profile and profile[monster_resistance_index[key]]
  if original then
   -- A temporary attribute change still contributes its original units.
   original=original+(shown-monster_resistance_values[original][1])
  else
   original=shown
  end
  local cached=monster_resistance_values[original]
  if cached then return original,cached[2],cached[periodic_skill_depth>0 and 4 or 3] end
  local units=original/5
  local used=periodic_skill_depth>0 and math.min(10,units) or units
  local factor=1-used*0.05
  return original,units,periodic_skill_depth>0 and factor or math.max(0,factor)
 end
