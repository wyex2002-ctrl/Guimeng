local bot=game.__gm_autobattle_v439
local get=load_bc('public')
debug.setupvalue(get,1,game)
local engine_get=E.Sys.get
E.Sys.get=function(key,...)
 if key=='__gm_bot_receipt_v455' then return get(key,...) end
 return engine_get(key,...)
end
local state=bot.get_state()
local function eq(actual,expected) assert(actual==expected,tostring(actual)..' ~= '..tostring(expected)) end
local hero_pickup=setfenv(assert(loadfile('hero_pickup.ljbc')),{Ux雌=U})
E.Sys.run=(function(run)
 return function(op,id,args,...)
  if op=='fun' and id==1 then return true,hero_pickup(unpack(args)) end
  if op=='使用道具' then return id.名称=='金币_小' end
  return run(op,id,args,...)
 end
end)(E.Sys.run)
game.屏幕事件组={{属性={hp=10,附加={BOSS=0}},地图格子={x=13,y=12},
                 是否有效=true,所属阵营='敌方'}}
hero.当前状态=0
hero.属性.攻击距离=1
hero.开始物理攻击动作=noop
hero.抵达目标点=true
assert(bot.set_mode(1,true)==1)
local coin=spawn(0,nil,{名称='金币_小',分类='特殊',附加={金币=16},叠加=0,数量=1})
assert(coin:拾取(1))
eq(state.returns.gold,16)

local six=spawn(100,6)
local five=spawn(200,5)
local seven=spawn(300,7)
assert(six:拾取(1) and five:拾取(1) and seven:拾取(1))
eq(state.returns.gear,1)
local run=E.Sys.run
E.Sys.run=function(op,...)
 if op=='增加物品' then return false end
 return run(op,...)
end
local full=spawn(400,6)
assert(not full:拾取(1) and not full.已经消失)
eq(state.returns.gear,1)
E.Sys.run=run

game.__gm_set_auto_pickup_mode_v300(5,true)
fx.名称显示方式=1
local auto=spawn(1000,3)
frame(2999)
assert(not auto.已经消失)
frame(3000)
assert(auto.已经消失)
eq(state.returns.gold,141)
eq(state.returns.gear,1)
print('PASS native gold, successful six-affix pickup, full-bag rejection and automatic sale')

local open=setfenv(assert(loadfile('manual.lua')),E)()
local dialog,win,box={},{可视=true},{}
E.Q_提示框=dialog
hero.背包格子={{32,0,true}}
models[32]={道具=gear('草鞋',3,250)}
box.格子组,box.标识=models,32
box.使用=function() error('unexpected use') end
G.取控件对象=function(name)
 if name=='背包窗口' then return win end
 if name=='物品格子32' then return box end
end
box.重置道具=function(name) assert(name==nil); models[32].道具=nil end
G.询问=function(_,yes) dialog.确定_回调方法=yes; dialog.可视=true end
local good=U.窗口相关.界面切换
U.窗口相关.界面切换=function() error('sale rejected') end
assert(open(U,G,win,hero))
dialog.确定_回调方法()
dialog.可视=false
eq(state.returns.gold,141)
U.窗口相关.界面切换=good
assert(open(U,G,win,hero))
local confirm=assert(dialog.确定_回调方法)
confirm()
confirm()
dialog.可视=false
eq(state.returns.gold,266)
eq(models[32].道具,nil)
print('PASS one-click sale credits once after confirmation and excludes failed payment')

local db=setmetatable({__gm_bot_combat_xp_v455=game.__gm_bot_combat_xp_v455},
                      {__index=function(_,key) if key~='Sys' then return E[key] end end})
local awards={}
local award=setfenv(assert(loadfile('xp.ljbc')),db)
debug.setupvalue(award,1,awards)
awards.经验获得=award
hero.属性.经验值=90
hero.属性.等级=53
hero.属性.下级所需经验=100
hero.绑定成长={起始等级=1,最高等级=54}
hero.属性更新=noop
hero.回调脚本.获得经验=101
hero.回调脚本.升级=102
local merc={id=831,宠物配置={},属性={当前经验值=0,等级=53,击杀经验=0,hp=100},
            事件回调=function() return true,nil end}
E.Sys.run=function(op,id,...)
 if op=='fun' and (id==101 or id==102) then return true,nil end
 return run(op,id,...)
end
local hero_exp,merc_exp=load_bc('hero_xp'),load_bc('merc_xp')
setmetatable(fx,{__index=function(_,k)
 if k=='经验' then return hero.属性.经验值 end
 if k=='等级' then return hero.属性.等级 end
 end,__newindex=function(t,k,v)
 if k=='经验' then hero_exp(hero,v-hero.属性.经验值,4) else rawset(t,k,v) end
 end})
fx.HP=100
U.佣兵对象=setmetatable({id=merc.id,属性=merc.属性,等级=53,HP=100},
 {__index=function(_,k) if k=='经验' then return merc.属性.当前经验值 end end,
  __newindex=function(t,k,v)
   if k=='经验' then merc_exp(merc,v-merc.属性.当前经验值,4) else rawset(t,k,v) end
  end})
U.主角死亡惩罚=0
U.主角击杀经验=0
U.胚子考虑=function() return {} end
role.爽不精英={0,0,0,0,0,0,0,0,0}
E.物品格子12={重置道具=function() end}
G.取物品数量=function() return 0 end
E.物品格子408={道具=nil}
E.佣兵头像={可视=true}
E.佣兵经验选择框={选中=false}
E.佣兵经验滑块条={位置=50}
award(53,60,1)
eq(state.returns.hero_xp,60)
eq(state.returns.merc_xp,60)
eq(hero.属性.等级,54)
eq(hero.属性.经验值,50)
award(53,100,1,'聚灵符咒_灵领取')
eq(state.returns.hero_xp,60)
eq(state.returns.merc_xp,60)
eq(merc.属性.当前经验值,110)
E.物品格子12.道具={名称='聚灵符咒_小',附加={最小储存=90,最大储存=100,最小次数=10,聚灵符咒=1}}
award(53,100,2)
eq(E.物品格子12.道具.附加.最小储存,0)
eq(state.returns.hero_xp,60)
eq(state.returns.merc_xp,160)
eq(merc.属性.当前经验值,260)
award(999,120,2)
eq(state.returns.hero_xp,60)
eq(state.returns.merc_xp,160)
print('PASS native ordinary XP split, level-up and cap, manual Spirit talisman, nested legacy auto-claim, other awards excluded')

local prev=state.returns
assert(bot.set_mode(2,true)==2 and state.returns==prev)
bot.stop(nil,true)
eq(state.returns,prev)
U.版本选择='前尘忆梦'
eq(bot.set_mode(1,true),0)
assert(not game.__gm_bot_combat_xp_v455('hero',fx,123))
game.__gm_bot_receipt_v455('sale',9)
eq(state.returns.gold,266)
U.版本选择='来世续缘'
assert(bot.set_mode(1,true)==1 and state.returns~=prev)
eq(state.returns.gold,0)
eq(state.returns.ms,0)
eq(exit_count(),0)
print('PASS mode handoff, stopped totals, new session and the other story')
