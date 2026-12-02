local function fixture(label, story, system_story)
 local S,_,_,_,_,_,exits,E=boot(label,'fallback')
 local api=S.__gm_ac_api_v355
 local boxes={}
 for id=31,126 do boxes[id]={id=id} end
 S.包裹物品组=boxes
 E.Ux雌.版本选择=story
 E.Ux雌.胚子考虑=function() return {装备操作=0} end
 S.script_setting={Ux雌=E.Ux雌}
 local function copy(list)
  local result={}
  for k,v in pairs(list) do result[k]=v end
  return result
 end
 local system=setmetatable({Q_鼠标={},table=setmetatable({copy=copy},{__index=table})},{__index=_G})
 system.Ux雌=system_story and E.Ux雌 or nil
 local function native(index,env,upvalue)
  local callback=setfenv(assert(loadfile(label..'_'..index..'.ljbc')),env)
  if upvalue then assert(debug.setupvalue(callback,1,upvalue)) end
  return callback
 end
 system.Sys={get=native(460,system,S)}
 native(616,system)(S)
 E.Gly独.从ID取格子=function(id) return {id=id,道具=boxes[id].道具} end
 E.Gly独.整理物品=native(116,system,S)
 local function seed(id,name,count,attrs)
  local item={名称=name,显示名=name,分类='道具',子类='消耗品',叠加=1,数量=count,价格=21,
              附加={叠加上限=999},属性=attrs or {}}
  if story=='来世续缘' then assert(S.__gm_stack_count_v363(item,count)) end
  boxes[id].道具=item
  return item
 end
 return S,api,boxes,seed,native(226,E),exits
end

local function contents(boxes,name)
 local counts,total={},0
 for _,slot in pairs(boxes) do
  local item=slot.道具
  if item and item.名称==name then
   counts[#counts+1]=item.数量
   total=total+item.数量
  end
 end
 table.sort(counts)
 return table.concat(counts,','),total
end

local potion='金创药_小'
do
 local _,api,boxes,seed,sort=fixture('old','来世续缘',false)
 for i=32,35 do seed(i,potion,1) end
 assert(api.audit_owned_slots(boxes,true))
 sort()
 assert(contents(boxes,potion)=='4')
 local ok,why=api.audit_owned_slots(boxes,true)
 assert(not ok and why=='E_ITEM_SIG_MISMATCH',tostring(why))
 print('BASELINE_BUTTON_SIGNATURE_MISMATCH_REPRODUCED')
end

-- Fixed build checks.
for _,has_native_story in ipairs({false,true}) do
 local _,api,boxes,seed,sort,exits=fixture('new','来世续缘',has_native_story)
 for i=32,35 do seed(i,potion,1) end
 seed(36,potion,1,{最大生命=5})
 seed(37,'魔法药_小',997)
 seed(38,'魔法药_小',4)
 seed(39,'回城卷',8)
 seed(40,'回城卷',1)
 assert(api.audit_owned_slots(boxes,true))
 sort()
 assert(contents(boxes,potion)=='1,4')
 assert(contents(boxes,'魔法药_小')=='2,999')
 assert(contents(boxes,'回城卷')=='9')
 assert(api.audit_owned_slots(boxes,true) and exits()==0)
 sort()
 assert(contents(boxes,potion)=='1,4' and api.audit_owned_slots(boxes,true))
end
print('SORT_BUTTON_COUNTS_SIGNATURES_AND_REPEAT_PASS')

do
 local _,_,boxes,seed,sort,exits=fixture('new','来世续缘',false)
 local a=seed(32,potion,1)
 local b=seed(33,potion,1)
 b.数量=2
 sort()
 assert(a.数量==1 and b.数量==2 and exits()==1)
 assert(contents(boxes,potion)=='1,2')
end

do
 local _,_,boxes,seed,sort,exits=fixture('new','前尘忆梦',true)
 seed(32,potion,1)
 seed(33,potion,1)
 sort()
 assert(contents(boxes,potion)=='2' and exits()==0)
end
print('TAMPER_GUARD_AND_OTHER_STORY_PASS')

do
 local S,api,boxes,seed,sort,exits=fixture('new','来世续缘',false)
 seed(32,potion,1)
 seed(33,potion,1)
 S.__gm_sort_merge_v401=nil
 sort()
 assert(contents(boxes,potion)=='1,1' and api.audit_owned_slots(boxes,true) and exits()==0)
end
print('MISSING_GUARD_LEAVES_STACKS_UNCHANGED')
