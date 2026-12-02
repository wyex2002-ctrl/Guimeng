local function noop() end
local function copy(t,deep)
 if type(t)~='table' then return t end
 local result={}
 for k,v in pairs(t) do result[k]=deep and copy(v,true) or v end
 return result
end
local potion,blue,sun='金创药_小','魔法药_小','强效太阳水'
local function fixture(label,story,protected)
 local S,_,_,_,_,_,exits,E=boot(label,'fallback')
 local U,api=E.Ux雌,S.__gm_ac_api_v355
 U.版本选择=story or '来世续缘'
 local boxes,mouse,objects={},{},{}
 local system=setmetatable({Q_鼠标=mouse,table=setmetatable({copy=copy},{__index=table})},{__index=_G})
 E.Q_鼠标=mouse
 E.到数值=tonumber
 local function native(mid,index,env,upvalue)
  local f=setfenv(assert(loadfile(label..'_'..mid..'_'..index..'.ljbc')),env)
  if upvalue then assert(debug.setupvalue(f,1,upvalue)) end
  return f
 end
 system.Sys={get=native(14,460,system,S),run=noop}
 E.Sys=system.Sys
 E.物品格子18={}
 E.L常量={颜色_红=-1}
 S.script_setting={Ux雌=U,Gly独=E.Gly独}
 S.包裹物品组=boxes
 S.数据保护=protected and native(14,502,system,S) or function(t) return t end
 S.qs_item_box,S.脚本关联处理,S.屏幕提示=noop,noop,noop
 S.格式化道具属性,S.更新道具属性=noop,noop
 S.Hero.回调脚本={}
 S.Hero.背包格子={{32,{},true},{33,{},true},{34,{},true},{35,{},true}}
 S.Hero.属性更新=noop
 S.界面_窗口_数组={}
 S.取包裹剩余空位=function(kind)
  if kind~='不限制' then return 0 end
  local free=0
  for _,entry in ipairs(S.Hero.背包格子) do if not boxes[entry[1]].道具 then free=free+1 end end
  return free
 end
 S.取包裹指定物品个数=function(name)
  local total=0
  for _,entry in ipairs(S.Hero.背包格子) do
   local item=boxes[entry[1]].道具
   if item and item.名称==name then total=total+item.数量 end
  end
  return total
 end
 system.intable=function(t,v) for _,value in pairs(t) do if value==v then return true end end end
 S.增加物品=native(14,456,system,S)
 local reset=native(14,481,system,S)
 native(14,616,system)(S)
 E.Gly独.增加物品=native(14,87,system,S)
 E.Gly独.取道具信息_格子=function(id) return boxes[id].道具 end
 E.Gly独.取包裹空位=function() return S.取包裹剩余空位('不限制') end
 E.Gly独.错误=error
 local function template(name,target)
  return {名称=name,显示名=name,分类='消耗品',子类='消耗品',叠加=1,数量=1,价格=21,
          附加={叠加上限=999,目标=target},属性={}}
 end
 S.游戏道具组={}
 for _,name in ipairs({potion,blue,sun}) do
  S.游戏道具组[name]=template(name)
  S.游戏道具组[name..'_包']=template(name..'_包',name)
 end
 local function seed(id,name,count,attrs)
  local item=copy(S.游戏道具组[name],true)
  item.数量=count
  if attrs then item.属性=attrs end
  item=S.数据保护(item,true)
  if U.版本选择=='来世续缘' then assert(S.__gm_stack_count_v363(item,count)) end
  boxes[id].道具=item
  return item
 end
 for _,id in ipairs({32,33,34,35,201,202,229}) do
  boxes[id]={}
  local control={格子ID=id,标识=id,格子组=boxes,类型='物品',限制类型={},能否放下=function() return true end,
                 主角纸娃娃更新=noop,弹簧效果刷新=noop,物品进入=noop,物品离开=noop}
  control.对象=control
  control.重置道具=function(name,count) return reset(control,name,count) end
  objects[id]=setmetatable(control,{__index=function(_,key) if key=='道具' then return boxes[id].道具 end end})
 end
 local backpack={}
 for i=7,86 do backpack[i]=objects[i==7 and 33 or 34] end
 U.呦西鸽子=function() return backpack end
 local function split(src,count)
  E.购买输入框1={内容=tostring(count)}
  native(12,25,E,objects[src])()
 end
 local function move(src,dst,entry)
  native(34,17,system)(objects[src])
  assert(mouse.被占用 and mouse.格子标识==src)
  native(34,entry or 12,system)(objects[dst])
 end
 local function audit()
  return api.audit_owned_slots(boxes,true)
 end
 local function unpack(factory,id,name)
  local main=native(12,factory,E)().Main
  if main(id)~=true then return false end
  native(14,441,system,S)(name,1)
  return true
 end
 return {S=S,boxes=boxes,seed=seed,move=move,split=split,unpack=unpack,audit=audit,exits=exits,
         api=api,mouse=mouse,objects=objects,native=native,system=system}
end

do
 local old=fixture('old')
 old.seed(32,potion,1)
 old.seed(33,potion,2)
 old.move(32,33,11)
 local ok,reason=old.audit()
 assert(not ok and reason=='E_ITEM_SIG_MISMATCH')
 local split=fixture('old')
 split.seed(32,potion,7,{最大生命=4})
 split.split(32,3)
 assert(split.boxes[32].道具.属性.最大生命~=4 and split.boxes[33].道具.属性.最大生命~=4)
 print('OLD_MANUAL_MERGE_MISMATCH_AND_SPLIT_ATTRIBUTE_LOSS_REPRODUCED')
end

for _,label in ipairs({'old','new'}) do
 for i,name in ipairs({potion,blue,sun}) do
  local f=fixture(label)
  local pack=name..'_包'
  local old=f.seed(32,pack,2)
  f.seed(33,name,997)
  assert(f.unpack(({985,1020,2423})[i],32,pack),label..' '..name..' unpack')
  assert(old.数量==1 and f.boxes[33].道具.数量==999 and f.boxes[34].道具.数量==4)
  assert(f.audit() and f.exits()==0)
  f.seed(35,sun==name and potion or sun,1)
  -- Recreate a clean full-inventory case with normally acquired items.
  f.seed(34,name,999)
  assert(not f.unpack(({985,1020,2423})[i],32,pack))
  assert(old.数量==1 and f.audit() and f.exits()==0)
 end
end
print('POTION_PACKS_AND_FULL_BAG_PASS')

do
 local f=fixture('new',nil,true)
 local source=f.seed(32,potion,7,{最大生命=4})
 f.split(32,3)
 local part=f.boxes[33].道具
 assert(source.数量==4 and part.数量==3 and part.属性.最大生命==4)
 assert(part.附加~=source.附加 and part.属性~=source.属性 and f.audit())
 f.split(32,4)
 assert(source.数量==4 and not f.boxes[34].道具)
 f.move(33,32,11)
 assert(source.数量==7 and not f.boxes[33].道具 and f.audit())
 f.move(32,201)
 assert(not f.boxes[32].道具 and f.boxes[201].道具==source and f.audit())
 f.move(201,32)
 assert(f.boxes[32].道具==source and not f.boxes[201].道具 and f.audit())
 f.move(32,229)
 assert(not f.boxes[32].道具 and f.boxes[229].道具==source and f.audit())
 f.move(229,32)
 assert(f.boxes[32].道具==source and not f.boxes[229].道具 and f.audit() and f.exits()==0)
end
print('SPLIT_REMERGE_WAREHOUSE_AND_GUILD_ROUNDTRIP_PASS')

do
 local f=fixture('new')
 local target=f.seed(201,potion,997)
 f.seed(32,potion,5)
 f.move(32,201)
 assert(f.boxes[32].道具.数量==3 and target.数量==999 and f.audit())
 local bad=fixture('new')
 local item=bad.seed(32,potion,7)
 item.数量=8
 bad.split(32,3)
 assert(item.数量==8 and not bad.boxes[33].道具 and bad.exits()==1)
 local bad_move=fixture('new')
 local edited=bad_move.seed(32,potion,5)
 edited.数量=6
 bad_move.native(34,17,bad_move.system)(bad_move.objects[32])
 assert(not bad_move.mouse.被占用 and bad_move.exits()==1)
 local normal=fixture('new','前尘忆梦')
 normal.seed(32,potion,5)
 normal.seed(33,potion,1)
 normal.move(32,33,11)
 assert(normal.boxes[33].道具.数量==6 and normal.exits()==0)
end
print('WAREHOUSE_CAPACITY_AND_TAMPER_GUARDS_PASS')

do
 local old,new=fixture('old').api,fixture('new').api
 assert(new.unwrap_dat_bytes(path,assert(old.wrap_dat_bytes(path,data)))==data)
 assert(old.unwrap_dat_bytes(path,assert(new.wrap_dat_bytes(path,data)))==data)
end
print('SIGNED_SAVE_FORMAT_ROUNDTRIP_PASS')
