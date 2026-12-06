local f=fixture('new','来世续缘',true)
local S,E,api=f.S,f.E,f.api
local U,G=E.Ux雌,E.Gly独
local key='__gm_equipment_locked_v421'
local notices,paints,left_clicks={}, {},0
local color
E.托管显示=U.托管显示
U.托管显示.屏幕提示=function(msg) notices[#notices+1]=msg end
E.Ae冻集={屏幕焦点=true}
E.Q__={创建精灵=function()
 return {置颜色=function(value) color=value end, 显示_高级=function(x,y,_,w,h)
  paints[#paints+1]={x,y,w,h,color}
 end}
end}
local function load_native(file,env)
 return setfenv(assert(loadfile(file..'.ljbc')),env or E)
end
local function gear(name)
 return S.数据保护({名称=name,显示名=name,分类='装备',子类='武器',叠加=0,数量=1,价格=101,
         颜色值=-1,附加={},属性={最大破坏=3}},true)
end
local old=boot('old').__gm_ac_api_v355
local item=gear('木剑')
assert(old.sign_item(item) and api.verify_item(item))
f.boxes[32].道具=item
local original_sig,uid=item.附加.__gm_isig,item.附加.__gm_uid
local slot=f.objects[32]
slot.可用=true
slot.坐标={x=100,y=200}
slot.偏移X,slot.偏移Y=10,7
slot.宽度,slot.高度=42,42
slot.包围盒={检测_点=function(_,x,y) return x>=110 and x<152 and y>=207 and y<249 end}
slot.更新道具属性=noop
slot.被单击=function() left_clicks=left_clicks+1 end
local down=false
E.取鼠标左键按下=function() return down end
E.取鼠标右键按下=function() return false end
local update=f.native(34,2,E)
local draw=load_native('draw')
local icon_left=152-icon_size-1
local click_x=icon_left+3
update(slot,135,210)
draw(slot,135,210,10,7)
assert(#paints==6 and paints[1][1]==icon_left and paints[1][2]==208)
assert(paints[1][3]==icon_size and paints[1][4]==icon_size)
local open_outline,open_color=paints[3][4],paints[3][5]
paints={}
draw(slot,170,210,10,7)
assert(#paints==0)
down=true
update(slot,120,230)
assert(left_clicks==1 and not item.附加[key])
update(slot,click_x,211)
down=false
assert(left_clicks==1 and item.附加[key] and item.附加.__gm_uid==uid)
assert(item.附加.__gm_isig~=original_sig and api.verify_item(item))
draw(slot,click_x,211,10,7)
assert(#paints==6 and paints[3][4]>open_outline and paints[3][5]~=open_color)
update(slot,click_x,211)
assert(item.附加[key])
assert(not item.禁止出售 and not item.禁止丢弃)
if icon_size==9 then
 paints={}
 update(slot,170,210)
 draw(slot,170,210,10,7)
 assert(not slot.焦点 and #paints==6 and paints[1][3]==9 and paints[1][4]==9)
 local warehouse=setmetatable({标识=201},{__index=slot})
 f.boxes[201].道具=item
 paints={}
 draw(warehouse,170,210,10,7)
 assert(#paints==0)
 f.boxes[201].道具=nil
end

-- Execute the new guards in the otherwise unchanged native NPC and drop branches.
local npc1,npc2,drop=load_native('npc1'),load_native('npc2'),load_native('drop')
E.Q_鼠标.物品来源=item
assert(npc1(slot) and npc2(slot) and drop())
assert(notices[#notices-2]=='装备已锁定，无法出售' and notices[#notices-1]=='装备已锁定，无法出售')
assert(notices[#notices]=='装备已锁定，无法丢弃')
assert(not S.__gm_inventory_transaction_v363('begin','sale',slot,51))

local unprotected=f.boxes[33]
unprotected.道具=gear('铁剑')
assert(api.sign_item(unprotected.道具))
local gold=E.FXru胃啪
gold.金币=250
local role=U.啾啾啵啵()
role.胶布香港={250,251,0,1}
local pay=load_native('new_12_194')
E.是否为调试版=function() return false end
E.格式化数值=tostring
E.金币标签,E.包裹声望标签,E.声望标签={},{},{}
U.游戏音效={金币音效={播放=noop}}
U.窗口相关={界面切换=pay}
E.__gm_ledger_event_v363=S.__gm_ledger_event_v363
local dialog,win={}, {可视=true}
E.Q_提示框=dialog
local public_slot=setmetatable({重置道具=function() unprotected.道具=nil end},{__index=function(_,key)
 error('private slot field: '..key)
end})
G.取控件对象=function(name)
 if name=='背包窗口' then return win end
 if name=='物品格子32' then return slot end
 if name=='物品格子33' then return public_slot end
end
G.询问=function(text,yes)
 assert(text:find('背包内装备：1件',1,true))
 dialog.可视=true
 dialog.确定_回调方法=yes
end
local manual=setfenv(assert(loadfile('manual.lua')),E)()
assert(manual(U,G,win,S.Hero))
dialog.确定_回调方法()
dialog.可视=false
assert(f.boxes[32].道具==item and not unprotected.道具 and gold.金币==301)
assert(item.附加[key] and api.verify_item(item))
print('PASS native mouse click, open and closed glyph geometry, one-click sale, both NPC entrances and ground drop notices')

-- The original movement and sort functions must carry the same signed item.
f.move(32,201)
assert(f.boxes[201].道具==item and not f.boxes[32].道具 and api.verify_item(item))
f.move(201,32)
assert(f.boxes[32].道具==item and not f.boxes[201].道具)
f.move(32,229)
assert(f.boxes[229].道具==item and not f.boxes[32].道具)
f.move(229,35)
assert(f.boxes[35].道具==item and not f.boxes[229].道具)
for id=31,126 do if not f.boxes[id] then f.boxes[id]={} end end
U.胚子考虑=function() return {装备操作=0} end
G.从ID取格子=function(id) return {id=id,道具=f.boxes[id].道具} end
G.整理物品=f.native(14,116,f.system,S)
f.native(12,226,E)()
local id
for i,model in pairs(f.boxes) do if model.道具==item then id=i end end
assert(id and id~=35 and f.boxes[id].道具.附加[key] and f.audit())

-- Save through the real A/B writer, then load with another runtime instance.
local save,record,_,clock,_,_,exits,env=boot('new')
local signed=save.__gm_ac_api_v355
files[path]=assert(signed.wrap_dat_bytes(path,data))
assert(select(2,save.__gm_wal_try_load_v343(path,base,false))==false)
save.包裹物品组[1].道具=item
save.界面_窗口_数组={{控件组={{类型=6,名称='测试装备',对象={标识=1}}}}}
local function tick(t) clock(t);save.__gm_wal_frame_tick_v343() end
tick(1)
tick(3.999)
assert(not save.__gm_wal_state_v343.job)
for i=1,500 do
 tick(4)
 if files[path..'.wal.a.commit'] then break end
end
assert(files[path..'.wal.a.commit'])
local restarted=boot('new')
local recovered,denied=restarted.__gm_wal_try_load_v343(path,base,false)
assert(recovered and not denied)
local stored=recovered[1].测试装备
assert(stored.附加[key] and stored.附加.__gm_uid==uid and restarted.__gm_ac_api_v355.verify_item(stored))
stored.附加[key]=nil
assert(not restarted.__gm_ac_api_v355.verify_item(stored))
stored.附加[key]=true
assert(restarted.__gm_ac_api_v355.verify_item(stored) and exits()==0)
print('PASS native bag sorting, both warehouses and save/reload of the independently signed lock')

-- Inside the bag, clicking again restores the ordinary sale/drop conditions.
f.boxes[id].道具=nil
f.boxes[32].道具=item
down=true
update(slot,click_x,211)
down=false
assert(not item.附加[key] and item.附加.__gm_isig==original_sig)
assert(not npc1(slot) and not npc2(slot) and not drop())
if icon_size==9 then
 paints={}
 update(slot,170,210)
 draw(slot,170,210,10,7)
 assert(#paints==0)
end
item.附加[key]=true
U.版本选择='前尘忆梦'
paints={}
draw(slot,click_x,211,10,7)
down=true
update(slot,click_x,211)
assert(left_clicks==2 and #paints==0 and not npc1(slot) and not npc2(slot) and not drop())
assert(f.exits()==0)
print('PASS unlock, original item signature compatibility and original story isolation')
