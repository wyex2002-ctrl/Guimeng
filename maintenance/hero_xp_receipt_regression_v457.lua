local prior=version=='old'
U.主角经验倍率=2
award(3,300,2)
eq(merc.属性.当前经验值,30)
eq(hero.属性.经验值,300)
eq(totals.hero_xp,300)
eq(totals.merc_xp,30)
eq(notices[1],'佣兵获得经验值 30')
eq(notices[2],prior and '获得经验值(多倍) 600' or '获得经验值 300')

E.佣兵头像.可视=false
hero.属性.经验值=90
hero.属性.下级所需经验=100
hero.绑定成长={起始等级=1,最高等级=53}
notices={}
award(3,20,2)
eq(hero.属性.经验值,100)
eq(totals.hero_xp,310)
eq(notices[1],prior and '获得经验值(多倍) 80' or '获得经验值 10')
notices={}
award(3,20,2)
eq(totals.hero_xp,310)
eq(#notices,prior and 1 or 0)

E.物品格子18.道具={}
hero.属性.经验值=50
notices={}
award(3,20,2)
eq(hero.属性.经验值,50)
eq(totals.hero_xp,310)
eq(#notices,prior and 1 or 0)
E.物品格子18.道具=nil

bot.stop(nil,true)
notices={}
award(3,20,2)
eq(hero.属性.经验值,90)
eq(totals.hero_xp,310)
eq(notices[1],prior and '获得经验值(多倍) 80' or '获得经验值 40')

local bar=load_bc('bar',db)
U.主角当前经验值=90
U.主角升级所需经验值=100
E.标签17={标题='90/100'}
bar()
eq(E.标签17.标题,prior and '180/200' or '90/100')
U.版本选择='前尘忆梦'
bar()
eq(E.标签17.标题,'180/200')
eq(exit_count(),0)
print(prior and 'PASS old client reports 600 for 300 real XP and 80 at cap/gated awards'
             or 'PASS actual hero XP notice matches stored amount, cap, blocked receipt, inactive bot and unscaled bar')
