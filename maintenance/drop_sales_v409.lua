local game,role,_,_,_,_,_,E=boot('new')
local U,G=E.Ux雌,E.Gly独

local function load_in(file,env)
 return setfenv(assert(loadfile(file..'.ljbc')),env)
end

E.max=math.max
E.lookupHelixNumber=load_in('helix',E)
E.Ae冻=U
E.table=setmetatable({copy=function(src)
 local dst={}
 for k,v in pairs(src) do dst[k]=v end
 return dst
end},{__index=table})
E.math=setmetatable({round=function(x) return math.floor(x+0.5) end},{__index=math})
E.引擎.置随机数种子=function() end
E.引擎.取随机整数=function() return 1 end
local old_drop,new_drop=load_in('old_drop',E),load_in('new_drop',E)
local function drop(fn,count,kind)
 local terrain_calls,results,templates,rows=0,{},{},{}
 for i=1,count do
  templates[i]={名称='素材'..i,叠加=1,附加={},属性={}}
  rows[i]={道具标识=i,掉落数量=i%3+1,最小几率=1}
 end
 E.Q_地图={取格子信息=function(x,y,layer)
  assert(layer=='原始障碍')
  terrain_calls=terrain_calls+1
  if kind=='sealed' or (kind=='corridor' and (x~=10 or y>12)) or
    (kind=='border' and (x<9 or (x+y)%3==0)) then return 1 end
  return 0
 end}
 E.Sys={get=function(action,i) assert(action=='item'); return templates[i] end,
  run=function(action,a,b,c,d,e,f,g)
   if action=='数据保护' then return a end
   if action=='掉落物前置处理' then assert(e==77); return false,d,c end
   assert(action=='掉落物品' and a==true and f==10 and g==10)
   results[#results+1]=b.名称..'|'..c..'|'..d..'|'..e
  end}
 fn({id=77,宠物配置={},地图格子={x=10,y=10},属性={掉宝数据表=rows,掉宝倍数=1}})
 return table.concat(results,';'),terrain_calls,#results
end
for _,case in ipairs({{24,'open'},{80,'open'},{100,'border'},{32,'corridor'},{21,'sealed'}}) do
 local count,kind=unpack(case)
 local old,old_calls,old_n=drop(old_drop,count,kind)
 local new,new_calls,new_n=drop(new_drop,count,kind)
 assert(old==new and old_n==new_n,kind)
 assert(old_n==(kind=='sealed' and 0 or count))
 assert(old_calls==169 and new_calls<=old_calls)
 if kind=='open' then assert(new_calls==count) end
 print('DROP_POSITIONS_PASS',kind,count,'terrain queries',old_calls,new_calls)
end
U.版本选择='前尘忆梦'
local old_original=drop(old_drop,20,'open')
local new_original,queries=drop(new_drop,20,'open')
assert(old_original==new_original and queries==169)
U.版本选择='来世续缘'

local hero=game.Hero
local bank=E.FXru胃啪
local payouts,ledger,callbacks,sounds=0,0,0,0
local credit=load_in('credit',E)
debug.setupvalue(credit,1,{})
U.啾啾啵啵=function() return role end
U.人物选择=1
U.游戏音效={金币音效={播放=function() sounds=sounds+1 end}}
U.窗口相关={界面切换=function(pay,unused,reason)
 payouts=payouts+1
 return credit(pay,unused,reason)
end}
E.金币标签={}
E.包裹声望标签={}
E.声望标签={}
E.格式化数值=tostring
E.__gm_ledger_event_v363=function(owner,kind,amount)
 assert(owner==role and kind=='gold_in')
 ledger=ledger+amount
end
bank.金币=500
role.胶布香港={500,501,0,1}
E.Ae冻集={屏幕焦点=true}
E.Sys={get=function(name)
 if name=='hero' or name=='控制对象' then return hero end
 if name=='item_arr' then return game.包裹物品组 end
 return {}
end,run=function(kind,id,params)
 assert(kind=='fun')
 callbacks=callbacks+1
 if id==2 then return false end
 return true,false
end}
G.取包裹空位=function() return 0 end
local ground={}
E.Q_地图={__gm_range_state={地图格子行数=30,地图格子列数=30,地面物品组=ground,
                           到逻辑格子=function(x,y) return x+y*30 end}}
hero.地图格子={x=10,y=10}
local function item(price,qty,flags)
 local data={名称='测试武器',分类='装备',子类='武器',附加={},属性={},价格=price,叠加=(qty>1 and 1 or 0)}
 local o={物品=data,格子={x=10,y=10},数量=qty,Hero={回调脚本={拾取=1}},拾取=function() return false end}
 for k,v in pairs(flags or {}) do data[k]=v end
 ground[310]=ground[310] or {}
 ground[310][#ground[310]+1]=o
 return o
end
local function sell() return game.__gm_run_range_pickup_v299(U,G,true,2) end
local a,b=item(11,1),item(9,3)
local protected=item(31,1,{禁止出售=true})
local denied=item(51,1)
denied.Hero.回调脚本.拾取=2
ground[310][#ground[310]+1]=a -- shared cell reference must be charged once
assert(sell() and payouts==1 and sounds==1 and callbacks==3)
assert(bank.金币==521 and ledger==21 and a.已经消失 and b.已经消失)
assert(not protected.已经消失 and not denied.已经消失)

ground[310]={}
local pile1,pile2=item(1200000,1),item(1200000,1)
assert(sell() and payouts==3 and sounds==3 and pile1.已经消失 and pile2.已经消失)
assert(bank.金币==1200521 and ledger==1200021)

ground[310]={}
local keep=item(7,1)
U.窗口相关.界面切换=function() error('before credit') end
assert(sell() and not keep.已经消失 and bank.金币==1200521)
U.窗口相关.界面切换=function(...) credit(...); error('after credit') end
assert(sell() and keep.已经消失 and bank.金币==1200525 and ledger==1200025)
assert(sell() and bank.金币==1200525)
print('BULK_SALES_PASS native wallet, ledger, sound, protection, refusal, duplicate, overflow threshold and credit errors')

ground[310]={}
for i=1,100 do item(11,1) end
local before,old_sounds,old_callbacks=bank.金币,sounds,callbacks
local group_calls=0
U.窗口相关.界面切换=function(pay,...)
 group_calls=group_calls+1
 assert(pay==600)
 return credit(pay,...)
end
assert(sell())
assert(group_calls==1 and bank.金币==before+600 and sounds==old_sounds+1 and callbacks==old_callbacks+100)
for _,o in ipairs(ground[310]) do assert(o.已经消失) end
print('BULK_SALES_100_PASS',group_calls,'credit dispatch',callbacks-old_callbacks,'item callbacks')
