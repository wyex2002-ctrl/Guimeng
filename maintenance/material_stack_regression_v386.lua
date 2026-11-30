local function noop() end
local function load_native(file,env,upvalue)
 local f=setfenv(assert(loadfile(file..'.ljbc')),env)
 if upvalue then debug.setupvalue(f,1,upvalue) end
 return f
end
for _,mid in ipairs({12,14,34}) do assert(loadfile('m'..mid..'.ljbc')) end
local function environment(label)
 local S,role,_,_,_,_,exits,E=boot(label,'fallback')
 E.Ux雌.托管显示.屏幕提示=noop
 E.Ux雌.游戏音效={按键音效1={播放=noop}}
 E.Ux雌.大堵塞就=function() return {采集={},挖矿={}} end
 E.对话窗口={对话=noop,关闭=noop}
 E.Ux雌.窗口相关={界面切换=noop}
 E.L常量={颜色_黄=0,颜色_红=-1,键_SHIFT=1,键_CTRL=2}
 E.__gm_inventory_transaction_v363=S.__gm_inventory_transaction_v363
 E.Sys={get=load_native('m14_460',E,S),run=noop}
 E.Gly独.取物品数量=function() return 0 end
 E.Q_鼠标={被占用=false,格子标识=0}
 return S,role,E,exits
end

local old,oldrole,oldenv,oldexits=environment('old')
assert(old.__gm_check_skill_cast_v363())
load_native('old_lesson',oldenv)()
assert(oldrole.技能.采集[3]==3 and not old.__gm_check_skill_cast_v363() and oldexits()==1)
for _,skill in ipairs{{9405,9406,9408,'采集','太俊'},{9935,9936,9938,'挖矿','啊康'}} do
 for i=1,3 do
  local S,role,E,exits=environment('new')
  if i==1 then role.任务[skill[5]]=0 end
  local native=load_native('m12_'..skill[i],E,{})
  assert(S.__gm_check_skill_cast_v363())
  native()
  local learned=assert(role.技能[skill[4]],'lesson did not teach skill: '..skill[i])
  assert(learned[1]==0 and learned[2]==0 and learned[3]==3)
  assert(S.__gm_check_skill_cast_v363() and exits()==0)
  native()
  assert(role.技能[skill[4]]==learned)
  learned[2]=999
  assert(not S.__gm_check_skill_cast_v363() and exits()==1,'unauthorized edit was missed')
 end
end
print('SKILL_NPC_REGRESSION_PASS')

local S,role,E,exits=environment('new')
local function copy(t,deep)
 if type(t)~='table' then return t end
 local r={}
 for k,v in pairs(t) do r[k]=deep and type(v)=='table' and copy(v,true) or v end
 return r
end
E.table=setmetatable({copy=copy},{__index=table})
local function material(name,quality)
 return {名称=name,显示名=name,分类='道具',子类='其他',叠加=0,价格=101,
         属性=setmetatable({},{__call=function(t)return t end}),地面精灵=true,附加={商店='材料店',缴交=0,品质=quality},风格提示={}}
end
local names=assert(loadfile('names.lua'))()
local name='食人花树叶'
S.游戏道具组={}
for _,n in ipairs(names) do S.游戏道具组[n]=material(n) end
for _,n in ipairs({'羊角','羊毛','猪肉'}) do S.游戏道具组[n]=material(n,8) end
S.__gm_sync_material_stack_v386()
local info=load_native('m14_223',E,S)
local validate=load_native('m12_33',E)
E.__gm_merc_name_v253=function(_,n)return n end
for _,n in ipairs(names) do
 local item=assert(info(n))
 assert(item.可叠加 and item.附加.叠加上限==999)
 item.数量=999
 assert(validate({道具=item}))
 for _,bad in ipairs({0,1.5,1000}) do item.数量=bad;assert(not validate({道具=item})) end
 local drop=assert(S.__gm_build_live_drop_item_v332(n))
 assert(drop.叠加==1 and drop.附加.叠加上限==999)
end
for _,n in ipairs({'羊角','羊毛','猪肉'}) do
 local item=info(n)
 assert(not item.可叠加 and item.附加.品质==8 and not item.附加.叠加上限)
end
E.Ux雌.版本选择='前尘忆梦'
S.__gm_sync_material_stack_v386()
assert(not info(name).可叠加 and not info(name).附加.叠加上限)
E.Ux雌.版本选择='来世续缘'
S.__gm_sync_material_stack_v386()
assert(info(name).可叠加)

local function stack(n)
 local item=copy(S.游戏道具组[name],true)
 item.数量=n
 return item
end
local slots={[32]={},[33]={},[34]={}}
S.包裹物品组=slots
S.Hero.背包格子={{32,{},true},{33,{},true},{34,{},true}}
S.取包裹剩余空位=function(kind)
 if kind~='不限制' then return 0 end
 local n=0
 for _,slot in pairs(slots) do if not slot.道具 then n=n+1 end end
 return n
end
S.取包裹指定物品个数=function(n)
 local count=0
 for _,slot in pairs(slots) do
  local item=slot.道具
  if item and n==item.名称 then count=count+item.数量 end
 end
 return count
end
S.__gm_potion_merge_v158=noop
S.数据保护=function(t) return t end
S.Hero.回调脚本={};S.qs_item_box=noop
S.脚本关联处理=noop
S.屏幕提示=noop
E.intable=function(t,value) for _,v in pairs(t) do if v==value then return true end end end
for _,slot in pairs(slots) do slot.__p=noop;slot.重置道具=function(item) slot.道具=item end end
local api=S.__gm_ac_api_v355
local function seed(sid,n)
 local it=stack(n)
 slots[sid].道具=it
 assert(S.__gm_stack_count_v363(it,n))
 return it
end
local add=load_native('m14_456',E,S)
local remove=load_native('m14_441',E,S)
local a=seed(32,998)
assert(add(name,1))
assert(a.数量==999 and not slots[33].道具 and api.verify_item(a))
assert(add(name,1))
local b=assert(slots[33].道具)
assert(a.数量==999 and b.数量==1 and b.叠加==1)
assert(S.__gm_stack_count_v363(b,1))
remove(name,5)
assert(a.数量==994 and b.数量==1 and api.verify_item(a))
-- Bound/unbound copies need separate slots. A full bag must reject
-- a pickup that cannot merge, leaving the signed stacks intact.
for _,invalid in ipairs({0,1000,1.5}) do
 assert(not add(name,invalid))
end
local incoming=stack(1)
incoming.任务关联='测试关联'
assert(add(incoming,1))
assert(slots[34].道具.任务关联=='测试关联' and a.数量==994 and b.数量==1)
local accepted,slot=add(incoming,1)
assert(not accepted or (type(slot)=='number' and slot~=0),'reported success without a slot')
assert(slots[34].道具.数量==2 and a.数量==994)
slots[34].道具=material('羊角',8)
slots[34].道具.数量=1
slots[33].道具=seed(33,999)
a=seed(32,999)
local acquired=add(name,1)
assert(not acquired,'claimed a pickup with no free slot or stack capacity')
assert(a.数量==999 and slots[33].道具.数量==999)
slots[34].道具=nil
a=seed(32,994)
print('NATIVE_ADD_AND_REMOVE_PASS')

local function left_control()
 return {格子组=slots,标识=32,能否放下=function() return true end}
end
E.Q_鼠标={被占用=true,占用类型='道具',格子标识=33,物品来源=slots[33]}
local source=seed(33,10)
local drag=load_native('m34_11',E)
assert(drag(left_control()))
assert(a.数量==999 and source.数量==5 and api.verify_item(a) and api.verify_item(source), a.数量.."/"..source.数量.."/"..exits())
assert(drag(left_control()) and source.数量==5 and E.Q_鼠标.被占用)
remove(name,6)
assert(drag(left_control()))
assert(a.数量==998 and not slots[33].道具 and not E.Q_鼠标.被占用 and api.verify_item(a))
print('NATIVE_DRAG_AND_CAP_PASS')

local complete=load_native('m12_9223',E,{})
local rewards=0
E.Gly独={取物品数量=S.取包裹指定物品个数,减少物品=remove,
         增加物品=function() rewards=rewards+1 end}
role.任务.成赫=0
slots[32].道具=seed(32,4)
complete()
assert(slots[32].道具.数量==4 and rewards==0 and role.任务.成赫==0)
a=seed(32,7)
complete()
assert(a.数量==2 and rewards==2 and role.任务.成赫==1 and api.verify_item(a))
complete()
assert(a.数量==2 and rewards==2)
print('NATIVE_QUEST_COUNT_PASS')

-- The native shop callback uses the inventory transaction bridge for the sale.
-- Isolate its price calculation and slot consumption from account settlement.
local paid=0
local shop_state={商店类型='材料店',行会选中={}}
E.商店窗口={可视=true}
E.商店窗口2={可视=true}
E.佣兵窗口={可视=false}
E.行会仓库={可视=false}
E.仓库窗口={可视=false}
E.Ux雌.呦西鸽子=function() return slots end
E.Ux雌.胚子考虑=function() return shop_state end
E.Ux雌.开挖机的={孔爱琴泥=noop}
E.Ux雌.窗口相关={界面切换=function(val) paid=paid+val end,王二狗水=noop,信息窗口=noop}
E.Gly独.取按键状态=function(k) return k==2 end
E.Gly独.从ID取格子=function(id) return slots[id] end
E.__gm_inventory_transaction_v363=function() return true end
E.Sys.get=function() return E.__gm_inventory_transaction_v363 end
E.__gm_oil_event_v245=noop
local sale=load_native('m12_37',E)
seed(32,7)
assert(sale(3,32))
assert(paid==51*7 and not slots[32].道具 and exits()==0)
print('NATIVE_SHOP_QUANTITY_PASS')
