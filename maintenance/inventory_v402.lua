 local function copy_stack_row(row)
  local copy={}
  for key,value in pairs(unproxy(row)) do copy[key]=value end
  return copy
 end

 S.__gm_split_stack_v402=function(source,target,count)
  if not ac.ready or ac.locked or S.__gm_loading_save_v299
   or type(source)~='table' or type(target)~='table' then return false end
  local source_id=source.格子ID or source.标识 or source.id
  local target_id=target.格子ID or target.标识 or target.id
  local bag=S.包裹物品组
  local from=type(bag)=='table' and bag[source_id]
  local to=type(bag)=='table' and bag[target_id]
  local item=type(from)=='table' and from.道具
  if type(item)~='table' or type(to)~='table' or from==to or to.道具~=nil
   or item.分类=='装备' then return false end
  local total=item.数量
  if not is_finite_num(total) or total%1~=0 or total>999999
   or not is_finite_num(count) or count%1~=0 or count<=0 or count>=total then return false end
  local extra=item.附加
  if observed_items[unproxy(item)] or type(extra)=='table'
   and (extra.__gm_isig~=nil or extra.__gm_uid~=nil) then
   local ok,reason=verify_item_v355(item)
   if not ok then return trigger_silent_exit(reason,'split') end
  end

  local split=copy_stack_row(item)
  local protect=S.数据保护
  for _,key in ipairs({'属性','附加'}) do
   if type(split[key])=='table' then
    local copied=copy_stack_row(split[key])
    split[key]=type(protect)=='function' and protect(copied,true) or copied
   end
  end
  split.数量=count
  if type(protect)=='function' then split=protect(split) end
  if item_payload_str(split,true)~=item_payload_str(item,true) then return false end
  if not set_stack_count(item,total-count) then return false end
  sign_item_v355(split)
  to.道具=split
  if unproxy(to.道具)~=unproxy(split) then
   set_stack_count(item,total)
   return false
  end
  if type(S.__gm_on_slot_item_v299)=='function' then S.__gm_on_slot_item_v299(target_id,'split_stack') end
  if type(S.脚本关联处理)=='function' then
   if split.任务关联 then S.脚本关联处理('道具重置修改') end
   if split.剧情关联 then S.脚本关联处理('道具重置修改',1) end
  end
  return true
 end
