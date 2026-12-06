local game,role,_,_,_,_,exit_count,E=boot('new')
local U,G,fx=E.Ux雌,E.Gly独,E.FXru胃啪
local hero=game.Hero
local epoch=0
local calls,payments,notices=0,0,{}
local reason='__gm_alt_sale_v283'
local native=setfenv(assert(loadfile('wallet.ljbc')),E)
local accounting=setfenv(assert(loadfile('accounting.ljbc')),E)
debug.setupvalue(native,1,{胶布香港=accounting})
E.__gm_ledger_event_v363=assert(game.__gm_ledger_event_v363)
E.是否为调试版=function() return role.会计师~=nil end
E.调试输出2=function() end
E.金币标签,E.包裹声望标签,E.声望标签={},{},{}
E.格式化数值=tostring
E.引擎.取运行时间=function() return epoch/1000 end
E.Ae冻集={屏幕焦点=true}
U.游戏音效={金币音效={播放=function() end}}
U.窗口相关={界面切换=native}
U.托管显示.屏幕提示=function(text) notices[#notices+1]=text end
fx.金币=500
role.胶布香港={500,501,0,1}
game.控制对象=hero
game.Game_State=1
game.__gm_set_auto_pickup_mode_v300(2,true)

local models=game.包裹物品组
local map={地图格子列数=30,地图格子行数=30,地面物品组={},到逻辑格子=function(x,y) return x+y*30 end}
E.Q_地图={__gm_range_state=map}
hero.地图格子={x=12,y=12}
local getters={hero=hero,item_arr=models,item_box={},['控制对象']=hero}
E.Sys={get=function(k) return getters[k] end,run=function(action,id,args)
 assert(action=='fun' and args[1]==1)
 calls=calls+1
 if id==2 then return true,true end
 if id==3 then error('controlled callback exception') end
 if id==nil then return nil,nil end
 return true,false
end}
G.取包裹空位=function(kind) return kind=='不限制' and 4 or 0 end
local function bank(gold,earned)
 local ledger=role.__gm_ac_v355 and role.__gm_ac_v355.ledger
 assert(fx.金币==gold and role.胶布香港[1]==gold and role.胶布香港[2]==gold+1)
 assert((ledger and ledger.gold_in or 0)==earned)
end
local function gear(name,count,price)
 return {名称=name,显示名=name,分类='装备',子类='鞋子',价格=price or 101,数量=1,
         叠加=0,颜色值=-1,附加={条数=count},属性={最大破坏=3}}
end
local function book(name,rank,caption)
 return {名称=name,显示名=caption or name,分类='道具',子类='消耗品',价格=21,叠加=0,
         附加={商店='书店',强化书=rank}}
end
local function place(it,id,x,y)
 x,y=x or 12,y or 12
 local o={物品=it,格子={x=x,y=y},数量=1,Hero={回调脚本={拾取=id}},落地=true}
 o.拾取=function(self) self.已入包=true;self.已经消失=true;return true end
 local key=map.到逻辑格子(x,y)
 local bucket=map.地面物品组[key] or {}
 map.地面物品组[key]=bucket
 bucket[#bucket+1]=o
 E.__gm_ground_landed_v410(o)
 return o
end
local function scan(t,mode,manual)
 epoch=t
 assert(game.__gm_run_range_pickup_v299(U,G,not manual,mode or 2,t))
end
local function frame(t)
 epoch=t
 game.__gm_pickup_frame_v299(U,G)
end

-- Run the native wallet until its first persistent assignment fails.
local wallet=role.胶布香港
role.胶布香港=setmetatable({},{__index=wallet,__newindex=function() error('before wallet write') end})
local a=place(gear('草鞋',3),1)
local b=place(book('火球术',nil,'火球术(残篇)'),nil)
local denied=place(gear('竹剑',3),2)
local throwing=place(gear('短剑',3),3)
local fourth=place(book('四级大火球',4),1)
local fifth=place(book('五级超强召唤骷髅',5),1)
frame(0)
frame(1999)
assert(calls==0)
frame(2000)
assert(not a.已经消失 and not b.已经消失 and fourth.已入包 and fifth.已入包 and calls==4)
bank(500,0)
local failure_messages=0
for _,message in ipairs(notices) do if message:find('未到账',1,true) then failure_messages=failure_messages+1 end end
assert(failure_messages==1)
frame(2499)
frame(3499)
assert(calls==4)
frame(3500)
assert(calls==4 and not a.已经消失 and not b.已经消失)
for _,message in ipairs(notices) do if message:find('未到账',1,true) then failure_messages=failure_messages-1 end end
assert(failure_messages==0)
role.胶布香港=wallet
U.窗口相关.界面切换=function(pay,unused,tag)
 assert(pay==62 and tag==reason)
 payments=payments+1
 native(pay,unused,tag)
 error('after complete credit')
end
frame(5000)
assert(calls==4 and payments==1 and a.已经消失 and b.已经消失 and not b.已入包,
 tostring(calls)..' callbacks, '..tostring(payments)..' payments, gold '..tostring(fx.金币))
assert(not denied.已经消失 and not throwing.已经消失)
bank(562,62)
frame(7500)
assert(calls==4 and payments==1)

map.地面物品组={}
U.窗口相关.界面切换=native
local ordinary,advanced,rare,material,boss=place(book('Q火球术',nil,'火球术(秘籍)'),1),
 place(book('超强召唤神兽'),1),place(gear('草鞋',4),1),
 place({名称='食人花树叶',分类='道具',价格=15,叠加=0,附加={}},1),
 place({名称='沃玛号角',分类='道具',价格=15,叠加=0,附加={}},1)
scan(9500)
assert(ordinary.已经消失 and not ordinary.已入包 and advanced.已经消失 and not advanced.已入包)
assert(rare.已入包 and boss.已入包 and material.已经消失 and not material.已入包)
bank(592,92)

map.地面物品组={}
local valuable=place(gear('短剑',3,2000001),1)
role.会计师={592,0}
U.窗口相关.界面切换=function(pay)
 assert(pay==1000001)
 accounting(pay,'金币')
 fx.金币=fx.金币+pay
 error('before dual balance and ledger')
end
scan(11500)
assert(not valuable.已经消失 and role.会计师[1]==592)
bank(592,92)
U.窗口相关.界面切换=native
scan(13000)
assert(valuable.已经消失 and role.会计师[1]==1000593,
 tostring(valuable.已经消失)..', account '..tostring(role.会计师[1])..', gold '..tostring(fx.金币))
bank(1000593,1000093)
role.会计师=nil

map.地面物品组={}
G.取道具信息_名称=function() return {附加={},颜色值=-1,最大破坏=3} end
U.独角兽下=function() return {极品数值={}} end
local white=place(gear('草鞋'),1)
local white_book=place(book('火球术'),1)
scan(15000,3)
assert(white.已入包 and white_book.已入包)
local green,green_book=place(gear('草鞋'),1),place(book('火球术'),1)
scan(17000,1)
assert(green.已经消失 and not green.已入包 and green_book.已入包)
bank(1000644,1000144)

-- Execute the actual fallback string with the new runtime dispatcher absent.
map.地面物品组={}
local fallback=setfenv(assert(loadfile('fallback.lua')),E)
local far=place(gear('草鞋'),1,23,23)
local too_far=place(gear('草鞋'),1,24,23)
E.__gm_pickup_frame_v299=nil
fallback(U,G)
assert(far.已入包 and not too_far.已经消失)
bank(1000644,1000144)
map.地面物品组={}
U.版本选择='前尘忆梦'
local old_near,old_far=place(gear('草鞋'),1,17,12),place(gear('草鞋'),1,18,12)
fallback(U,G)
assert(old_near.已经消失 and not old_near.已入包 and not old_far.已经消失)
U.版本选择='来世续缘'

-- Use the shipped confirmation flow with controlled UI controls.
local open=setfenv(assert(loadfile('manual.lua')),E)()
local dialog,win,box={},{可视=true},{}
E.Q_提示框=dialog
hero.背包格子={{32,0,true},{33,0,true},{34,0,true}}
local sold_item=gear('强化草鞋',6)
local protected=gear('血花落照',3)
local mark=gear('火之印记',3)
models[32],models[33],models[34]={道具=sold_item},{道具=protected},{道具=mark}
box.格子组,box.标识=models,32
local quoted
G.取控件对象=function(name)
 if name=='背包窗口' then return win end
 if name=='物品格子32' then return box end
end
G.询问=function(text,yes)
 quoted=text
 dialog.确定_回调方法=yes
 dialog.可视=true
end
local function sell()
 assert(open(U,G,win,hero))
 assert(quoted:find('背包内装备：1件',1,true))
 local confirm=assert(dialog.确定_回调方法)
 confirm()
 confirm()
 dialog.可视=false
end
local clears=0
box.重置道具=function() clears=clears+1; error('slot did not clear') end
local before=fx.金币
local earned=role.__gm_ac_v355.ledger.gold_in
U.窗口相关.界面切换=function() end
sell()
assert(models[32].道具==sold_item and clears==0 and notices[#notices]:find('已出售0',1,true))
bank(before,earned)
U.窗口相关.界面切换=native
sell()
assert(models[32].道具==sold_item and clears==1)
bank(before,earned)
box.重置道具=function() clears=clears+1; models[32].道具=nil; error('after slot clear') end
sell()
assert(clears==2 and models[32].道具==nil and models[33].道具==protected and models[34].道具==mark)
bank(before+51,earned+51)
assert(not game.__gm_ac_locked_v355 and exit_count()==0)
print('PASS three modes, ordinary and protected books, native wallet and ledger, retries, manual confirmation, legacy Alt and both stories')

do
 local save,record,_,clock,_,_,exits,env=boot('new')
 local api=save.__gm_ac_api_v355
 local official=assert(api.wrap_dat_bytes(path,data))
 files[path]=official
 assert(select(2,save.__gm_wal_try_load_v343(path,base,false))==false)
 local credit=setfenv(assert(loadfile('wallet.ljbc')),env)
 env.__gm_ledger_event_v363=save.__gm_ledger_event_v363
 env.FXru胃啪.金币=250
 env.金币标签,env.包裹声望标签,env.声望标签={},{},{}
 env.格式化数值=tostring
 env.Ux雌.游戏音效={金币音效={播放=function() end}}
 record.胶布香港={250,251,0,1}
 local function tick(seconds)
  clock(seconds)
  save.__gm_wal_frame_tick_v343()
 end
 local function drive(seconds,done)
  for i=1,500 do
   tick(seconds)
   if done() then return end
  end
  error('save did not reach expected phase')
 end
 local function recovered()
  local fresh=boot('new')
  local saved,denied=fresh.__gm_wal_try_load_v343(path,base,false)
  assert(saved and not denied)
  return saved[8]
 end
 local a,b=path..'.wal.a',path..'.wal.b'
 tick(1)
 assert(env.__gm_settle_sale_v420(env.Ux雌,credit,51))
 tick(3.999)
 assert(not save.__gm_wal_state_v343.job and not files[a..'.commit'])
 drive(4,function() return files[a..'.commit']~=nil end)
 local marker,body=files[a..'.commit'],files[a]
 local saved=recovered()
 assert(saved.胶布香港[1]==301 and saved.胶布香港[2]==302 and saved.__gm_ac_v355.ledger.gold_in==51)
 assert(env.__gm_settle_sale_v420(env.Ux雌,credit,9))
 disk.holds=true
 drive(7,function() return files[b]~=nil end)
 assert(not files[b..'.commit'] and recovered().胶布香港[1]==301)
 api.trigger_exit('TEST_LOCK','test')
 tick(7)
 disk.holds=false
 tick(7)
 assert(exits()==1 and not env.__gm_settle_sale_v420(env.Ux雌,credit,10))
 assert(files[path]==official and files[a..'.commit']==marker and files[a]==body and not files[b..'.commit'])
 assert(recovered().__gm_ac_v355.ledger.gold_in==51)
 print('PASS sale balance and ledger survive three-second A/B save, interrupted write and save lock')
end
