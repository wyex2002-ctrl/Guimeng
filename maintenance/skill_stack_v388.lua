 S.__gm_replace_class_skills_v388=function(role)
  if not ac.ready or ac.locked or S.__gm_loading_save_v299
   or type(role)~='table' or unproxy(role)~=unproxy(current_skill_role())
   or not audit_learned_skills(role) then return false end
  local state=learned_state.owners[1]
  if not state then return false end
  local kept,rows={},{}
  for _,key in ipairs({'采集','挖矿','防御'}) do
   if state.rows[key] then
    kept[key]=role.技能[key]
    rows[key]=state.rows[key]
   end
  end
  role.技能=kept
  local installed=unproxy(role.技能)
  if type(installed)~='table' then return trigger_silent_exit('E_SKILL_TABLE','skill') end
  for key,row in pairs(installed) do
   if not rows[key] or not same_skill_row(rows[key],row) then
    return trigger_silent_exit('E_SKILL_RECORD','skill')
   end
  end
  for key in pairs(rows) do
   if installed[key]==nil then return trigger_silent_exit('E_SKILL_RECORD','skill') end
  end
  state.map,state.rows=installed,rows
  return true
 end

 S.__gm_merge_stacks_v388=function(target,source,moved)
  if not ac.ready or ac.locked or S.__gm_loading_save_v299
   or type(target)~='table' or type(source)~='table'
   or target.分类=='装备' or source.分类=='装备'
   or unproxy(target)==unproxy(source) or target.名称~=source.名称 then return false end
  local into,from=target.数量,source.数量
  if not is_finite_num(into) or into<1 or into%1~=0
   or not is_finite_num(from) or from<1 or from>999 or from%1~=0
   or not is_finite_num(moved) or moved<1 or moved%1~=0 or moved>from
   or into+moved>999 then return false end
  for _,item in ipairs({target,source}) do
   local extra=item.附加
   if observed_items[unproxy(item)] or type(extra)=='table'
    and (extra.__gm_isig~=nil or extra.__gm_uid~=nil) then
    local ok,reason=verify_item_v355(item)
    if not ok then return trigger_silent_exit(reason,'stack') end
   end
  end
  return set_stack_count(target,into+moved) and set_stack_count(source,from-moved)
 end
