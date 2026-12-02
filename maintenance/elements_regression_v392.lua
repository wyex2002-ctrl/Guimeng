for _,mid in ipairs({12,14,22,26}) do assert(loadfile('m'..mid..'.ljbc')) end
local game,_,_,_,_,_,_,env=boot('new')
local U=env.Ux雌
local function eq(a,b)
 assert(a==b,tostring(a)..' expected '..tostring(b)..' at '..debug.traceback())
end
local function close(a,b) assert(math.abs(a-b)<0.000001,tostring(a)..' expected '..tostring(b)) end
local function copy(t)
 local c={}; for k,v in pairs(t) do c[k]=v end; return c
end
assert(game.__gm_affix_v392 and game.__gm_element_v392 and game.__gm_poison_v392)
local ac,el,po=game.__gm_affix_v392,game.__gm_element_v392,game.__gm_poison_v392
local config=assert(loadfile('affix_config.ljbc'))()
assert(config.攻击属性 and config.极品数值)
local db={table={copy=copy,remove=table.remove},Ux雌={独角兽下=function() return config end},
 Gly独={取随机数=math.random},__gm_affix_v392=ac}
setmetatable(db,{__index=_G})
local gen=setfenv(assert(loadfile('affix.ljbc')),db)
local function gear(kind)
 return setmetatable({子类=kind,分类='装备',职业要求='战士',附加={},价格=100},{__index=function() return 0 end})
end
local prices={150,250,250,250,500}
math.randomseed(392)
for _,kind in ipairs({'武器','头盔','衣服','鞋子','项链','戒指','手镯','勋章','饰品'}) do
 local crit,pen,speed=false,false,false
 for old=3,7 do
  for _=1,200 do
   local item=gear(kind)
   if kind=='武器' then item.攻冰元素=5; item.攻火元素=9 end
   local out=gen(item,155,old)
   eq(out,item)
   eq(item.附加.条数,old-1)
   eq(item.价格,prices[old-2])
   if kind=='武器' then eq(item.攻冰元素,5);eq(item.攻火元素,9);eq(item.攻雷元素,0) end
   if kind=='衣服' then assert(item.移动速度==0 or (item.移动速度>=1 and item.移动速度<=3)) end
   crit=crit or item.暴击几率>0;pen=pen or item.真伤几率>0;speed=speed or item.移动速度>0
  end
 end
 if kind=='衣服' or kind=='勋章' or kind=='饰品' then assert(crit and pen) end
 if kind=='衣服' then assert(speed) end
end
for _,kind in ipairs({'坐骑','符咒'}) do
 local a=gen(gear(kind),155,7)
 eq(a.附加.条数,nil); eq(a.价格,100)
end
local helm=gear('头盔');helm.名称='霸龙头盔';helm.防暗元素=4
ac('base',helm);eq(helm.防暗元素,0);eq(helm.附加.__gm_all_strong_v392,1)
U.版本选择='前尘忆梦'
local old=gen(gear('武器'),155,7)
eq(old.附加.条数,7);eq(old.价格,500)
U.版本选择='来世续缘'
print('AFFIX_PASS')

local keys={'攻火元素','攻冰元素','攻雷元素','攻风元素','攻神元素','攻暗元素','攻幻元素'}
local function sampled_rates(kind,rank,modern)
 U.版本选择=modern and '来世续缘' or '前尘忆梦'
 local attack,strong=0,0
 for _=1,1600 do
  local item=gen(gear(kind),150,rank)
  local count=0
  for _,name in ipairs(keys) do if item[name]>0 then count=count+1 end end
  if modern and kind=='武器' then assert(count<=1) end
  if count>0 or item.附加.__gm_all_attack_v392 then attack=attack+1 end
  if item.附加.__gm_all_strong_v392 then strong=strong+1 end
 end
 return attack/1600,strong/1600
end
for _,case in ipairs({{'武器',3},{'头盔',5},{'戒指',7},{'手镯',6}}) do
 local old_rate=sampled_rates(case[1],case[2],false)
 local new_rate,new_strong=sampled_rates(case[1],case[2],true)
 assert(math.abs(old_rate-new_rate)<0.07,case[1]..' '..old_rate..' '..new_rate)
 if case[1]=='头盔' or case[1]=='手镯' then assert(math.abs(new_strong-0.08)<0.03) end
end
U.版本选择='来世续缘'
print('AFFIX_RATE_PASS')

local hero={id=0,属性={攻火元素=20,攻冰元素=20}}
local glyph={id=1,属性={},所属阵营='敌方'}
local merc={id=2,属性={}}
U.佣兵对象=merc
env.FXru胃啪=hero
local glyphs={[0]=hero,[1]=glyph,[2]=merc}
env.Gly独.事件对象=function(id) return glyphs[id] end
env.Gly独.取随机数=function(lo,hi) return lo end
local extra=8
local function equip(i,kind,attrs,ext,name)
 game.包裹物品组[i]={道具={子类=kind,分类='装备',属性=attrs,附加=ext or {},名称=name}}
end
game.包裹物品组={}
equip(1,'武器',{攻火元素=20,攻冰元素=20})
equip(3,'头盔',{}, {__gm_all_attack_v392=extra})
local enabled,key=el('select','hero')
assert(enabled and key=='攻火元素')
eq(el('sum','hero'),56)
local public=setfenv(assert(loadfile('attr_get.ljbc')),setmetatable({
 __gm_element_v392=el,Ae冻集={自定义属性表={'攻火元素','攻冰元素'}}},{__index=_G}))
debug.setupvalue(public,1,{对象={id=0,属性={属性集={攻火元素=20,攻冰元素=20},附加_攻火元素=0,附加_攻冰元素=0}}})
local exported=public({})
eq(exported.攻火元素,28);eq(exported.攻冰元素,28)
eq(el('sum','hero',exported),56)
glyph.属性={防火元素=-30,最小魔防=100,最大魔防=100}
local c=el('out','hero',key,glyph,{伤害方式='破坏'})
close(el('calculate',c,200,0),200*1.14*1.3)
local native_damage=setfenv(assert(loadfile('native_damage.ljbc')),
 setmetatable({__gm_element_v392=el},{__index=_G}))
close(native_damage(c,200,0),200*1.14*1.3)
glyph.属性.防火元素=30
c=el('out','hero',key,glyph,{伤害方式='自然'})
close(el('calculate',c,200,20),96*0.7)
glyph.属性.防火元素=0
glyph.属性.最小防御=0;glyph.属性.最大防御=-30
close(el('calculate',el('out','hero',nil,glyph,{伤害方式='破坏'}),200,0),230)
local shot={}
el('capture',shot,'hero')
equip(1,'武器',{攻雷元素=15});hero.属性={攻雷元素=15}
local old_hit=el('hit',shot,function()
 local _,e=el('select','hero')
 eq(e,'攻火元素');return el('value','hero',nil,e)
end,hero,glyph,'普通攻击',100)
eq(old_hit,28);local _,now=el('select','hero');eq(now,'攻雷元素')
equip(1,'武器',{});local _,untagged=el('select','hero');eq(untagged,nil)
print('ELEMENT_PASS')

local target={id=1,所属阵营='敌方',HP=100,属性={hp=100},BUFF组={},地图格子={x=1,y=1}}
local book={技能={施毒术={0},施毒大法={0}}}
U.啾啾啵啵=function() return book end
equip(4,'项链',{}, {},'血花落照')
local e={__gm_poison_v392=po,__gm_element_v392=el}
setmetatable(e,{__index=_G})
local add=setfenv(assert(loadfile('status.ljbc')),e)
function target:清除状态(name)
 for _,buff in ipairs(self.BUFF组) do if buff.名字==name then buff.gone=true end end
end
e.类_BUFF图标类=function(cfg,obj,zero,visible,data)
 local buff={名字=cfg.tag,data=data}
 buff.已经消失=function() return buff.gone end
 return buff
end
local mock_rank={位置=2,减少生命=2,削弱防御=3}
local generated=assert(loadfile('native_poison.ljbc'))
setfenv(generated,e)
debug.setupvalue(generated,1,{id='施毒术'})
local area=assert(loadfile('area_poison.ljbc'))
setfenv(area,e)
debug.setupvalue(area,1,{id='施毒大法'})
local timer_random=function(a,b) assert(a<=b);return a end
e.Ux雌={大堵塞就=function()return {施毒术={mock_rank},施毒大法={mock_rank}} end,
          啾啾啵啵=function() return book end,窗口相关={元素窗口=function()end}}
e.FXru胃啪={HP=100,MP=0,属性=setmetatable({攻火元素=50},{__index=function()return 0 end})}
e.Gly独={事件对象=function()return {HP=target.HP,地图格子=target.地图格子,
 增加状态=function(...) return add(target,...) end} end,
 取出技能信息=function(n)return {显示名=n}end,取随机数=timer_random,取事件列表=function()return {1}end}
target.地图坐标={x=1,y=1}
math.round=math.round or function(x)return math.floor(x+0.5)end
function e.SysGet(group,name)
 if group=='status' then return {不可叠加=true,tag=name} end
 if group=='skill' then
  return {脚本={技能命中=generated}}
 end
end
e.Sys={get=e.SysGet,run=function(_,callback,args)callback(unpack(args));return true end}
env.Sys=e.Sys
hero.属性={攻火元素=50}
eq(el('sum','hero'),50)
area(0,{1},0,0)
eq(#target.BUFF组,1);eq(target.BUFF组[1].data.生命值,-22)
target.BUFF组[1].gone=true
target.BUFF组={}
add(target,'灰色药粉',0,{生命值=-22,持续时间=30})
add(target,'黄色药粉',0,{最大防御=-38,最大魔防=-38,持续时间=30})
assert(po('blood',target,'hero'))
eq(#target.BUFF组,4)
eq(target.BUFF组[3].data.生命值,-44)
eq(target.BUFF组[4].data.最大魔防,-106)
assert(target.BUFF组[1].gone and target.BUFF组[2].gone)
assert(not po('blood',target,'hero'))
assert(not add(target,'灰色药粉',0,{生命值=-22,持续时间=30}))
assert(not target.BUFF组[3].gone)
target.BUFF组[3].gone=true
assert(not po('blood',target,'hero'))
target.BUFF组[4].gone=true
assert(po('blood',target,'hero'))
print('POISON_PASS')

local item={名称='新测试项链',分类='装备',子类='项链',价格=100,数量=1,属性={},附加={条数=3,
 __gm_all_attack_v392=8,__gm_all_strong_v392=1,__gm_affix_tier_v392=1}}
assert(game.__gm_can_bulk_sell_v300(item,1,env.Gly独,U))
item.附加.条数=4
assert(not game.__gm_can_bulk_sell_v300(item,1,env.Gly独,U))
U.版本选择='前尘忆梦'
assert(game.__gm_can_bulk_sell_v300(item,1,env.Gly独,U))
U.版本选择='来世续缘'
print('BLUE_PASS')

local tip=game.__gm_format_equip_tooltip_v311
local helmet={名称='霸龙头盔',分类='装备',子类='头盔',属性={},附加={条数=5,
 __gm_all_attack_v392=8,__gm_all_strong_v392=2,__gm_affix_tier_v392=1}}
local formatted=tip('霸龙头盔\n需要等级:45',helmet)
assert(formatted:find('攻击元素：全属性+8',1,true))
assert(formatted:find('强元素：全属性x2',1,true))
local scroll={名称='玄武天王核心',分类='物品',附加={套装属性='玄武天王核心'}}
local scroll_tip=tip('玄武天王核心图纸\n#c(-5385052)+30冰(寒冰)抗性',scroll)
assert(scroll_tip:find('强元素：全属性x1',1,true) and not scroll_tip:find('冰(寒冰)',1,true))
print('TOOLTIP_PASS')

local gear_api=game.__gm_ac_api_v355
item.附加.条数=3
game.游戏道具组={[item.名称]={数据={名称=item.名称,属性={},附加={},地面精灵=true}}}
local dropped=assert(game.__gm_build_live_drop_item_v332(item.名称,item))
eq(dropped.附加.__gm_all_attack_v392,8)
eq(dropped.附加.__gm_all_strong_v392,1)
eq(dropped.附加.条数,3)
assert(gear_api.sign_item(dropped))
assert(gear_api.verify_item(dropped))
dropped.附加.__gm_all_attack_v392=9
assert(not gear_api.verify_item(dropped))
dropped.附加.__gm_all_attack_v392=8
assert(gear_api.verify_item(dropped))
print('ITEM_AUTH_PASS')

local persist,role,_,clock=boot('new')
local api=persist.__gm_ac_api_v355
local official=assert(api.wrap_dat_bytes(path,data))
files[path]=official
assert(select(2,persist.__gm_wal_try_load_v343(path,base,false))==false)
persist.包裹物品组[1].道具=dropped
persist.界面_窗口_数组={{控件组={{类型=6,名称='测试装备',对象={标识=1}}}}}
local function tick(seconds)
 clock(seconds)
 persist.__gm_wal_frame_tick_v343()
end
local function restore_gear()
 local restored=boot('new')
 local saved,denied=restored.__gm_wal_try_load_v343(path,base,false)
 assert(saved and not denied)
 local gear=saved[1].测试装备
 assert(restored.__gm_ac_api_v355.verify_item(gear))
 eq(gear.附加.__gm_all_attack_v392,8)
 eq(gear.附加.__gm_all_strong_v392,1)
 eq(gear.附加.__gm_affix_tier_v392,1)
 eq(gear.附加.条数,3)
 return saved[8].金币
end
tick(1)
role.金币=350
tick(4)
for i=1,500 do
 if not persist.__gm_wal_state_v343.job then break end
 tick(4)
end
local a,b=path..'.wal.a',path..'.wal.b'
local marker=assert(files[a..'.commit'],'first A/B save did not publish its marker')
local a_bytes=assert(files[a])
eq(restore_gear(),350)
role.金币=450
disk.holds=true
tick(8)
for i=1,500 do
 if files[b] then break end
 tick(8)
end
assert(files[b] and not files[b..'.commit'])
disk.holds=false
eq(restore_gear(),350)
persist.__gm_ac_api_v355.trigger_exit('TEST_LOCK','test')
tick(8)
assert(files[path]==official and files[a]==a_bytes and files[a..'.commit']==marker)
assert(not files[b..'.commit'])
print('WAL_PASS')
