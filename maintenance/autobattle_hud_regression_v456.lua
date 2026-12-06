local S,role,_,_,_,_,exit_count,E=boot('new','fallback')
local U,fx,hero=E.Ux雌,E.FXru胃啪,S.Hero
local function eq(a,b) assert(a==b,tostring(a)..' ~= '..tostring(b)) end
local db=setmetatable({__gm_bot_combat_xp_v455=S.__gm_bot_combat_xp_v455},
                       {__index=function(_,key) if key~='Sys' then return E[key] end end})
local function load_bc(name,env) return setfenv(assert(loadfile(name..'.ljbc')),env or E) end
local get=load_bc('public')
debug.setupvalue(get,1,S)
local hero_callback,merc_callback=load_bc('hero_callback',db),load_bc('merc_callback',db)
local hero_exp,merc_exp=load_bc('hero_xp'),load_bc('merc_xp')
E.Sys={get=get,run=function(kind,id,args)
 eq(kind,'fun')
 eq(id,101)
 return true,hero_callback(unpack(args))
end}
E.格式化数值=tostring
E.L常量={颜色_绿=-1}
E.物品格子12={}
E.物品格子408={}
E.物品格子15={}
E.物品格子18={}
E.佣兵头像={可视=true}
E.佣兵经验选择框={选中=false}
E.佣兵经验滑块条={位置=50}
U.主角死亡惩罚=0
U.主角击杀经验=0
U.主角经验倍率=1
U.胚子考虑=function() return {} end
role.爽不精英={0,0,0,0,0,0,0,0,0}
local notices={}
U.托管显示.屏幕提示=function(s) notices[#notices+1]=s end
local merc={id=831,宠物配置={},属性={当前经验值=0,等级=53,击杀经验=0},
            事件回调=function(_,name,args)
             eq(name,'获得经验')
             return true,merc_callback(unpack(args))
            end}
hero.属性.经验值,hero.属性.等级=0,53
hero.回调脚本={获得经验=101}
fx.属性,fx.等级=hero.属性,53
setmetatable(fx,{__index=function(_,k) if k=='经验' then return hero.属性.经验值 end end,
 __newindex=function(t,k,v)
  if k=='经验' then hero_exp(hero,v-hero.属性.经验值,4) else rawset(t,k,v) end
 end})
U.佣兵对象=setmetatable({id=merc.id,属性=merc.属性,等级=53,HP=100},
 {__index=function(_,k) if k=='经验' then return merc.属性.当前经验值 end end,
  __newindex=function(t,k,v)
   if k=='经验' then merc_exp(merc,v-merc.属性.当前经验值,4) else rawset(t,k,v) end
  end})
local award=load_bc('xp',db)
debug.setupvalue(award,1,{经验获得=award})
local bot=S.__gm_autobattle_v439
eq(bot.set_mode(1,true),1)
local totals=bot.get_state().returns
local function kill(kind,amount,hero_expected,merc_expected)
 local h,m=hero.属性.经验值,merc.属性.当前经验值
 local rh,rm=totals.hero_xp,totals.merc_xp
 notices={}
 award(3,amount,kind)
 eq(hero.属性.经验值-h,hero_expected)
 eq(merc.属性.当前经验值-m,merc_expected)
 eq(totals.hero_xp-rh,hero_expected)
 eq(totals.merc_xp-rm,merc_expected)
 eq(notices[1],'佣兵获得经验值 '..merc_expected)
 eq(notices[2],'获得经验值 '..hero_expected)
end
kill(2,300,300,30)
kill(1,150,15,150)
eq(totals.hero_xp,315)
eq(totals.merc_xp,180)
print('PASS low-level kills: hero 300 / mercenary 30, then hero 15 / mercenary 150; messages match applied XP and 315 / 180 totals')
award(3,500,1,'聚灵符咒_灵领取')
eq(totals.hero_xp,315)
eq(totals.merc_xp,180)
eq(exit_count(),0)
print('PASS Spirit talisman can increase real XP without increasing either counter')

-- HUD cases
local st=ab.get_state()
assert(ab.sync_hud())
local win=st.hud_win
local main,reset=st.btn_main,st.btn_reset
assert(main and reset and reset.可视==false and reset.y>=145 and main.y==0)
assert(win.窗口宽度==168 and win.窗口高度>=reset.y+reset.高度)
local function draw()
 drawn_texts,drawn_x,drawn_y={},{},{}
 main.对象.显示(win.坐标.x+main.x,win.坐标.y,1,1,0,-1,1)
 reset.对象.显示(win.坐标.x+reset.x,win.坐标.y+reset.y,1,1,0,-1,1)
end
draw()
assert(#drawn_texts==1 and drawn_texts[1]=='挂机')
main.脚本.Main()
assert(ab.sync_hud() and reset.可视 and st.mode==1)
local session=st.returns
session.gold,session.hero_xp,session.merc_xp,session.gear=100,200,100,2
session.ms=59999
draw()
assert(drawn_texts[5]=='暗金装备 2 件' and drawn_texts[6]=='每小时金币 统计中')
for i=2,7 do assert(drawn_x[i]==win.坐标.x+reset.x) end
assert(drawn_texts[9]=='重置统计' and drawn_y[9]>drawn_y[7])
session.ms=60000
draw()
assert(drawn_texts[6]=='每小时金币 6,000' and drawn_texts[7]=='每小时经验 9,000')
session.gold,session.hero_xp,session.ms=200,300,69999
draw()
assert(drawn_texts[2]=='金币 200' and drawn_texts[3]=='主角经验 300')
assert(drawn_texts[6]=='每小时金币 6,000' and drawn_texts[7]=='每小时经验 9,000')
session.ms=70000
draw()
assert(drawn_texts[6]=='每小时金币 10,286' and drawn_texts[7]=='每小时经验 10,286')

clock(20)
ab.stop(nil,true)
assert(ab.sync_hud() and reset.可视)
clock(29.999)
assert(ab.sync_hud() and reset.可视)
draw()
assert(drawn_texts[2]=='金币 200')
clock(30)
assert(ab.sync_hud() and not reset.可视)
draw()
assert(#drawn_texts==1)
main.脚本.Main()
assert(ab.sync_hud() and reset.可视 and st.returns==session and session.ms==70000)
draw()
assert(drawn_texts[2]=='金币 200')
reset.脚本.Main()
assert(st.mode==1 and st.returns~=session and st.returns.ms==0)
draw()
assert(drawn_texts[2]=='金币 0' and drawn_texts[6]=='每小时金币 统计中')
assert(exits()==0)
print('PASS left alignment, reset below the panel, 10-second hourly cadence, delayed hide, and resume without losing totals or effective time')
