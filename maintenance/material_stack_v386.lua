 do
  local names={
-- @MATERIALS@
  }
  local previous_db,previous_story
  S.__gm_sync_material_stack_v386=function()
   local db=unproxy(S.游戏道具组)
   if type(db)~='table' then return end
   local enabled=is_laishi()
   if db==previous_db and enabled==previous_story then return end
   local complete=true
   for name in pairs(names) do
    local item=unproxy(db[name])
    local extra=type(item)=='table' and unproxy(item.附加) or nil
    if type(extra)=='table' then
     item.叠加=enabled and 1 or 0
     extra.叠加上限=enabled and 999 or nil
    else
     complete=false
    end
   end
   if complete then previous_db,previous_story=db,enabled end
  end

  local comparison={'名称','显示名','分类','子类','价格','禁止出售','禁止丢弃','任务关联','剧情关联'}
  local ignored={__gm_isig=true,__gm_uid=true,叠加上限=true,商店目标=true}
  local function equal_fields(left,right,skip)
   left,right=unproxy(left),unproxy(right)
   if left==right then return true end
   if type(left)~='table' or type(right)~='table' then return false end
   for key,value in pairs(left) do
    if not (skip and skip[key]) and right[key]~=value then return false end
   end
   for key in pairs(right) do
    if not (skip and skip[key]) and left[key]==nil then return false end
   end
   return true
  end

  S.__gm_material_amount_v386=function(item,count)
   if not names[item.名称] or not is_laishi() then return true end
   return type(count)=='number' and count>=1 and count<=999 and count%1==0
  end

  S.__gm_material_stack_v386=function(left,right)
   if not names[left.名称] or not is_laishi() then return false end
   if right==nil then return true end
   for _,key in ipairs(comparison) do
    if left[key]~=right[key] then return true,false end
   end
   return true,equal_fields(left.属性,right.属性)
    and equal_fields(left.附加,right.附加,ignored)
  end

  S.__gm_drag_material_stack_v386=function(control,source,target,mouse)
   local from,to=source.道具,target.道具
   local eligible,compatible=S.__gm_material_stack_v386(from,to)
   if not eligible or not compatible or not control.能否放下(control)
    or not S.__gm_verify_transfer_v363(control,'swap') then return false end
   local count,existing=from.数量,to.数量
   if type(count)~='number' or count<1 or count>999 or count%1~=0
    or type(existing)~='number' or existing<1 or existing>999 or existing%1~=0 then return false end
   local moved=math.min(count,999-existing)
   if moved==0 then return true end
   if not S.__gm_stack_count_v363(to,existing+moved)
    or not S.__gm_stack_count_v363(from,count-moved) then return false end
   from.叠加,to.叠加=1,1
   if moved==count then
    if mouse.物品来源 then mouse.物品来源.拿起=false end
    source.道具=nil
    mouse.被占用,mouse.格子标识=false,0
   end
   return true
  end
 end
