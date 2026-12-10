assert(jit.arch=='x86')
if mode=='hot' then require('jit.opt').start('hotloop=1','hotexit=1') end
local keys,rows=assert(loadfile('tables.lua'))()
local types={'火','冰','雷','风','神','暗','幻'}
local function eq(a,b,label)
 assert(a==b,(label or '')..' expected '..tostring(b)..', got '..tostring(a))
end
local function copy(table_value,deep)
 if type(table_value)~='table' then return table_value end
 local out={}
 for k,v in pairs(rawget(table_value,'__数据') or table_value) do
  out[k]=deep and copy(v,true) or v
 end
 return out
end
local function fixture(version)
 local S,_,_,clock,_,_,exits,E=boot(version,'fallback')
 local U,G=E.Ux雌,E.Gly独
 E.table=setmetatable({copy=copy},{__index=table})
 E.Ae冻集={}
 S.script_setting.Gly独=G
 G.错误=function(message) error(message,2) end
 local function native(name,upvalue)
  local fn=setfenv(assert(loadfile(name..'.ljbc')),E)
  if upvalue then assert(debug.setupvalue(fn,1,upvalue),name) end
  return fn
 end
 local log,element=S.__gm_combat_log_v474,S.__gm_element_v392
 E.__gm_combat_log_v474,E.__gm_element_v392,E.__gm_affix_v392=log,element,S.__gm_affix_v392
 S.数据保护=native('protect',S)
 S.游戏属性组={}
 local positions={}
 for i,key in ipairs(keys) do
  positions[i],positions[i+7]='攻'..types[i]..'元素',key
  E.FXru胃啪.属性=E.FXru胃啪.属性 or {}
  E.FXru胃啪.属性[positions[i]]=20
 end
 for name,row in pairs(rows) do
  local a={名称=name,显示名=name,附加={等级=30,BOSS=0},属性集={},drop_item='旧掉落',
           hp=600,maxhp=600,最大生命值=600,最小防御=6,最大防御=6,最小魔防=4,最大魔防=4,
           伤害减免=10,抵抗暴击=20,抵抗几率=100,击中回血=8,击中回蓝=0}
  for i,k in ipairs(keys) do
   a[k],a.属性集[k],a[positions[i]]=row[i],row[i],0
  end
  S.游戏属性组[name]=S.数据保护(a,true)
 end
 E.Sys={get=native(version..'_get',S)}
 local roll=100
 G.取随机数=function() return roll end
 U.胚子考虑=function() return {元素位置=positions,行会选中={}} end
 U.主角暴击几率,U.主角暴击伤害,U.主角击中回血,U.主角击中回蓝=0,0,0,0
 U.窗口相关={加血加蓝=function() end,佣兵窗口=function() end,佣兵修炼=function() end}
 S.Hero.id=0
 local spawn,receive,hero_attack=native('spawn_attributes'),native('receive_event'),native('hero_attack')
 local function new_monster(name)
  local target={绑定属性=name,id=50001,HP=600,名称显示方式=1,可视=true,跳跃信息={},剩余掉血值=0,
                BUFF组={},控制托管=true,事件回调=function() end}
  spawn(target)
  return target
 end
 local function hud(target)
  U.鼠标事件ID,U.怪物描述=target.id,nil
  G.屏幕宽度=1024
  local text
  G.屏幕气泡=function(value) text=value end
  native('target_hud',{id=target.id,对象=target})()
  return assert(text,target.属性.名称..' did not render')
 end
 local function hit(target,kind)
  local tag='实际命中'..kind
  log('start',S.Hero,target,tag)
  local result=hero_attack(unpack({target.id,tag,1,target,{行会选中={}},
      {佣兵={技能={}}},{施放位置='目标',伤害方式='破坏'},0,[15]=100,[18]=0,[20]=6,[21]=kind},1,170))
  log('apply_hit',receive,tag,target,S.Hero,result[1],false,0,0)
  return result[1],600-target.属性.hp
 end
 return {S=S,U=U,E=E,element=element,spawn=new_monster,get=E.Sys.get,hud=hud,hit=hit,
         flush=function() clock(2);S.__gm_combat_log_tick_v474() end,exits=exits}
end

local old,new=fixture('old'),fixture('new')
local count,weak,adjustments=0,0,0
for name,row in pairs(rows) do
 local a,b=old.spawn(name),new.spawn(name)
 local template=new.get('char',name)
 for i,k in ipairs(keys) do
  local raw=row[i]
  local displayed=raw<0 and math.min(-1,-math.floor(-raw/5+0.5)) or math.floor(raw/5+0.5)
  eq(template[k],displayed,name..' template value')
  eq(template.属性集[k],displayed,name..' base stat')
  eq(b.属性[k],displayed,name..' spawned stat')
  eq(new.S.游戏属性组[name][k],raw,'stock lookup remains available')
  local element='攻'..types[i]..'元素'
  for _,kind in ipairs({'破坏','自然'}) do
   local skill={伤害方式=kind}
   local prev=old.element('out','hero',element,a,skill,20)
   local next=new.element('out','hero',element,b,skill,20)
   eq(next.delta,prev.delta,name..' elemental damage')
   eq(next.factor,prev.factor,name..' exact elemental factor')
   eq(next.log_resist_units,prev.log_resist_units,name..' exact input units')
   eq(next.log_resist,displayed,name..' visible resistance')
   for _,pierce in ipairs({0,2}) do
    eq(new.element('normal_damage',next,100,6,nil,pierce),old.element('normal_damage',prev,100,6,nil,pierce),
       name..' normal damage before rounding')
   end
  end
  count=count+1
  if raw<0 and raw>=-2 then
   weak=weak+1
   eq(displayed,-1,name..' still marked weak')
  end
  if raw%5~=0 then adjustments=adjustments+1 end
 end
end
eq(count,1827)
eq(weak,5)
eq(adjustments,246)
local a,b=old.spawn('尸王'),new.spawn('尸王')
local function status_hit(fixture,target)
 local damage
 fixture.element('periodic_skill',function()
  local ctx=fixture.element('out','hero','攻火元素',target,{伤害方式='破坏'},20)
  damage=fixture.element('normal_damage',ctx,100,6,nil,0)
 end)
 return damage
end
eq(status_hit(new,b),status_hit(old,a),'bound periodic damage unchanged')
-- The displayed base differs, but applying the same temporary stat delta must preserve combat.
a.属性.防火元素,b.属性.防火元素=-1,0
local skill={伤害方式='破坏'}
local xa=old.element('out','hero','攻火元素',a,skill,20)
local xb=new.element('out','hero','攻火元素',b,skill,20)
eq(xb.factor,xa.factor,'changed resistance')
eq(xb.delta,xa.delta,'temporary weakness')

local old_hud=new.U.版本选择
new.U.版本选择=nil
eq(new.get('char','尸王'),new.S.游戏属性组['尸王'],'only active Laishi receives alternate templates')
new.U.版本选择=old_hud
for _,sample in ipairs({{new,'骷髅弓箭手','防火元素)+3'},{new,'尸王','防火元素)-1'},
                        {new,'魔神怪','防风元素)-5'},{old,'骷髅弓箭手','防火元素)+15'}}) do
 local text=sample[1].hud(sample[1].spawn(sample[2]))
 assert(text:find(sample[3],1,true),text)
end
rawget(new.S.游戏属性组['尸王'],'__数据').drop_item='更新后的掉落'
eq(new.get('char','尸王').drop_item,'更新后的掉落','existing template updates still reach new spawns')

os.remove('Log/guimeng_combat_latest.txt')
new.E.io=io
for _,name in ipairs({'骷髅弓箭手','尸王','魔神怪','祖玛卫士','赤龙女王'}) do
 local kind=name=='魔神怪' and '攻风元素' or name=='赤龙女王' and '攻冰元素' or '攻火元素'
 local aa,ahp=old.hit(old.spawn(name),kind)
 local bb,bhp=new.hit(new.spawn(name),kind)
 eq(aa,bb,name..' native hit')
 eq(ahp,bhp,name..' native HP deduction')
 print(name,kind,bb,bhp)
end
new.flush()
local text=read_file('Log/guimeng_combat_latest.txt')
assert(text:find('目标元素抗性=-1  目标原始元素抗性=-2  目标元素抗性换算值=-0.4',1,true))
assert(text:find('附伤元素倍率=2  元素整体倍率=1.02',1,true))
eq(old.exits(),0)
eq(new.exits(),0)
print('MONSTER_RESIST_V485_PASS',mode,count,'template values, exact damage, native HUD, HP and periodic')
