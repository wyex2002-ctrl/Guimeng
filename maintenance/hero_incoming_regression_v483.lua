assert(jit.arch=='x86')
if mode=='hot' then require('jit.opt').start('hotloop=1','hotexit=1') end
local function eq(a,b,label)
 assert(a==b,(label or '')..' expected '..tostring(b)..', got '..tostring(a))
end

local path='Log/guimeng_combat_latest.txt'
local function fixture(version,with_shield,expected)
 os.remove(path)
 local S,role,_,clock,_,_,exits,E=boot(version,'fallback')
 local U,hero,G=E.Ux雌,S.Hero,E.Gly独
 E.io=io
 E.math=setmetatable({round=function(n) return math.floor(n+0.5) end},{__index=math})
 S.script_setting.Gly独=G
 for _,key in ipairs({'__gm_affix_v392','__gm_element_v392','__gm_combat_log_v474'}) do
  eq(S.script_setting[key],S[key],key)
  E[key]=S.script_setting[key]
 end
 local function native(name,upvalue)
  local fn=setfenv(assert(loadfile(name..'.ljbc')),E)
  if upvalue then assert(debug.setupvalue(fn,1,upvalue),name) end
  return fn
 end
 local mob={id=50120,名称='测试怪',属性={hp=600,maxhp=600}}
 local merc={id=17,属性={最小魔防=4,最大魔防=4,防冰元素=10}}
 hero.id,hero.实时移动速度,hero.BUFF组=0,0,{}
 hero.本次移动速度倍数=0
 S.屏幕事件组,S.事件闭包表={merc},{[17]=merc,[50120]=mob}
 U.佣兵对象=merc
 G.事件对象=native('event_object',S)
 eq(G.事件对象(0),nil,'native event lookup does not resolve the hero')
 eq(G.事件对象(17),merc,'native merc event lookup')
 G.错误=function(message) error(message,2) end

 local stats=hero.属性
 stats.名称,stats.maxhp='法师',500
 local attributes={最小防御=26,最大防御=26,最小魔防=2,最大魔防=2,防冰元素=5,元素躲避=0,伤害减免=10}
 stats.属性集=attributes
 hero.自定义属性表={}
 for key in pairs(attributes) do
  hero.自定义属性表[key]=true
  stats['附加_'..key]=0
 end
 stats.附加_防冰元素,stats.附加_最小魔防,stats.附加_最大魔防=5,2,2
 setmetatable(stats,{__index=function() return 0 end})
 local public=setmetatable({}, {__index=native('hero_public_index',S)})
 E.FXru胃啪=public
 eq(public.属性.防冰元素,10,'native public resistance includes bonus')
 eq(public.属性.最小魔防,4,'native public magic defense includes bonus')
 eq(public.属性.最大魔防,4,'native public max magic defense includes bonus')

 local roll=100
 G.取随机数=function() return roll end
 G.取出技能信息=function(name) return {显示名=name} end
 G.创建动画=function() return {播放_绑定=function() end} end
 U.游戏动画={}
 U.大堵塞就=native('rules')
 U.胚子考虑=function() return {行会选中={}} end
 U.主角最小破坏,U.主角最大破坏=0,0
 U.主角最小自然,U.主角最大自然=0,0
 U.主角最小灵魂,U.主角最大灵魂=0,0
 role.技能={魔法盾={5}}
 merc.BUFF组={}
 local function add(target,name,source,attribute)
  eq(name,'魔法盾')
  eq(source,0)
  target.BUFF组[1]={取标识=function() return name end,取属性表=function() return attribute end}
  target.属性.附加_伤害减免=attribute.伤害减免
  return true
 end
 local function clear(target)
  target.BUFF组[1]=nil
  target.属性.附加_伤害减免=0
 end
 public.增加状态=function(...) return add(hero,...) end
 public.删除状态=function() clear(hero) end
 merc.增加状态,merc.清除状态=add,clear
 S.__gm_install_merc_shield_v348()

 if with_shield then
  native('shield',{id='魔法盾'})(nil,{0},nil,nil,nil,nil)
  eq(hero.BUFF组[1].取属性表().伤害减免,40,'actual level 5 cast')
 end
 U.主角伤害减免=public.属性.伤害减免
 eq(U.主角伤害减免,with_shield and 50 or 10,'gear plus active shield')
 local incoming,receive,periodic=native('incoming'),native('receive'),native('periodic')
 local log,tick=S.__gm_combat_log_v474,S.__gm_combat_log_tick_v474
 local element=S.__gm_element_v392
 tick()

 local attack={附加={攻击元素='攻冰元素'},攻冰元素=24,百分伤害=0,
               真伤几率=30,暴击几率=0,暴击伤害=0,击中回血=0}
 local skill={显示名='物理'}
 local init=public.属性
 local combined=init.最小防御+init.最小魔防
 local function hit(tag,want,critical)
  stats.hp=500
  log('start',mob,hero,tag)
  local result=incoming(unpack({0,tag,1,skill,attack,0,[8]=110,[9]=1,[11]=20,[12]=40,[14]=combined,[15]=combined,[17]=1,[18]=100,
                               [21]={行会选中={}}},1,149))
  eq(result[1],want,tag)
  eq(result[2],critical and 1 or 0,tag..' result')
  log('apply_hit',receive,tag,hero,mob,result[1],critical,0,0)
  eq(stats.hp,500-want,tag..' native HP write')
 end
 hit('元素命中',expected,false)
 local bound_damage
 if with_shield then
  periodic(unpack({[9]=function()
   local ctx=element('in',0,attack,skill)
   eq(ctx.factor,1,'bound periodic retains its original fallback')
   bound_damage=element('normal_damage',ctx,110,combined,nil,0,0.5)
  end},1,149))
  eq(bound_damage,104,'bound periodic retains its original calculation')
 end
 if version=='new' then
  local merc_ctx=element('in',17,attack,skill)
  eq(merc_ctx.target,merc.属性,'nonhero still resolves through the event table')
  if with_shield then
   roll,attack.暴击几率=1,60
   hit('破防暴击',84,true)
  end
 end
 clock(2); tick()
 eq(exits(),0)

 local log_data=read_file(path)
 local function line_for(tag)
  for line in log_data:gmatch('[^\n]+') do
   if line:find('技能='..tag..'  结果=',1,true) then return line end
  end
  error(tag)
 end
 local line=line_for('元素命中')
 local function has(value,logged)
  assert((logged or line):find(value,1,true),value..' missing from '..(logged or line))
 end
 if version=='old' then
  assert(not line:find('目标元素抗性=',1,true),line)
 else
  has('目标元素抗性=10')
  has('元素减伤系数=0.9')
  has('防御扣减参数=30  魔防扣减参数=4')
  if with_shield then
   has('减伤前基础=110  百分比减伤率=50  基础减伤后=55  附伤减伤后=12')
   has('元素乘区后基础=49.5  元素乘区后附伤=10.8')
   has('魔法盾减免百分比=40  护盾吸收=48  送入结算=26  实际扣血=26')
   has('防御扣减参数=0  魔防扣减参数=4  破防=已触发',line_for('破防暴击'))
   has('暴击前=56  暴击倍率百分比=150  暴击固定加伤=0  暴击后=84',line_for('破防暴击'))
  else
   has('百分比减伤率=10')
   has('送入结算=74  实际扣血=74')
  end
 end
 print(line)
end

fixture('old',true,37)
fixture('new',false,74)
fixture('new',true,26)
print('HERO_INCOMING_V483_PASS',mode,'actual shield cast, public hero stats, HP, pierce, critical and periodic')
