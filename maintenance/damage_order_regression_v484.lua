assert(jit.arch=='x86')
if mode=='hot' then require('jit.opt').start('hotloop=1','hotexit=1') end
local function eq(a,b,label)
 assert(a==b,(label or '')..' expected '..tostring(b)..', got '..tostring(a))
end

local path='Log/guimeng_combat_latest.txt'
local function fixture(disabled)
 os.remove(path)
 os.remove('Log/guimeng_combat.off')
 if disabled then assert(io.open('Log/guimeng_combat.off','wb')):close() end
 local S,role,_,clock,_,_,exits,E=boot('new','fallback')
 local U,G,hero=E.Ux雌,E.Gly独,S.Hero
 E.io=io
 E.Ae冻集={}
 E.math=setmetatable({round=function(n) return math.floor(n+0.5) end},{__index=math})
 S.script_setting.Gly独=G
 for _,key in ipairs({'__gm_affix_v392','__gm_element_v392','__gm_combat_log_v474'}) do
  eq(S.script_setting[key],S[key],key)
  eq(S.pl_setting[key],S[key],key)
  E[key]=S[key]
 end
 local function native(name,upvalue)
  local fn=setfenv(assert(loadfile(name..'.ljbc')),E)
  if upvalue then assert(debug.setupvalue(fn,1,upvalue),name) end
  return fn
 end
 local function actor(id,name)
  return {id=id,名称=name,HP=500,可视=true,跳跃信息={},控制托管=true,BUFF组={},剩余掉血值=0,
          所属阵营='敌方',事件回调=function() end,
          属性={hp=500,maxhp=500,最小防御=0,最大防御=0,最小魔防=0,最大魔防=0,
                伤害减免=0,抵抗暴击=20,抵抗几率=100,击中回蓝=0,击中回血=8,暴击几率=10,暴击伤害=0}}
 end
 local mob,merc=actor(50120,'测试怪'),actor(17,'佣兵')
 merc.所属阵营='友方'
 merc.属性.最大生命值=500
 hero.id,hero.实时移动速度,hero.本次移动速度倍数,hero.BUFF组=0,0,0,{}
 local attrs=hero.属性
 attrs.名称,attrs.maxhp='法师',500
 local base={最小防御=26,最大防御=26,最小魔防=2,最大魔防=2,防冰元素=5,攻火元素=20,元素躲避=0,伤害减免=10}
 attrs.属性集,hero.自定义属性表=base,{}
 for key in pairs(base) do
  hero.自定义属性表[key]=true
  attrs['附加_'..key]=0
 end
 attrs.附加_防冰元素,attrs.附加_最小魔防,attrs.附加_最大魔防=5,2,2
 setmetatable(attrs,{__index=function() return 0 end})
 G.错误=function(message) error(message,2) end
 local public=setmetatable({}, {__index=native('public_index',S)})
 E.FXru胃啪=public
 S.屏幕事件组,S.事件闭包表={merc,mob},{[17]=merc,[50120]=mob}
 U.佣兵对象=merc
 G.事件对象=native('event_object',S)
 eq(G.事件对象(0),nil,'hero uses the public API')
 eq(public.属性.防冰元素,10,'public resistance')
 eq(public.属性.最小魔防,4,'public magic defense')

 local roll=100
 G.取随机数=function() return roll end
 G.取出技能信息=function(name) return {显示名=name} end
 G.创建动画=function() return {播放_绑定=function() end} end
 U.游戏动画={}
 U.大堵塞就=native('shield_rules')
 U.胚子考虑=function() return {行会选中={}} end
 U.主角最小破坏,U.主角最大破坏=0,0
 U.主角最小自然,U.主角最大自然=0,0
 U.主角最小灵魂,U.主角最大灵魂=0,0
 U.主角MAXHP,U.主角击中回血,U.主角击中回蓝=500,0,0
 U.主角暴击几率,U.主角暴击伤害=10,0
 U.窗口相关={
  加血加蓝=function(n,kind) if kind then attrs.hp=math.min(500,attrs.hp+n) end end,
  佣兵窗口=function() end,佣兵修炼=function() end,
 }
 role.技能={魔法盾={5}}
 local function add(target,name,source,attribute)
  eq(name,'魔法盾')
  eq(source,0)
  target.BUFF组[1]={取标识=function() return name end,取属性表=function() return attribute end,
                  解除判断=function() return false end}
  target.属性.附加_伤害减免=attribute.伤害减免
  return true
 end
 local function clear(target)
  target.BUFF组[1]=nil
  target.属性.附加_伤害减免=0
 end
 hero.增加状态,hero.清除状态=add,clear
 public.增加状态=function(...) return hero:增加状态(...) end
 public.删除状态=function() clear(hero) end
 merc.增加状态,merc.清除状态=add,clear
 merc.属性.属性集={伤害减免=10}
 S.__gm_install_merc_shield_v348()

 local log,tick,element=S.__gm_combat_log_v474,S.__gm_combat_log_tick_v474,S.__gm_element_v392
 local incoming,receive_hero,receive_event=native('incoming'),native('receive_hero'),native('receive_event')
 local attack={附加={攻击元素='攻冰元素'},攻冰元素=24,百分伤害=0,
               真伤几率=30,暴击几率=0,暴击伤害=0,击中回血=0}
 local function hit(tag,want,crit,guard,kind)
  attrs.hp=500
  log('start',mob,hero,tag)
  U.主角伤害减免=public.属性.伤害减免
  local result=incoming(unpack({0,tag,1,{显示名=kind or '物理'},attack,0,[8]=110,[9]=1,[11]=20,[12]=40,
      [14]=30,[15]=30,[17]=1,[18]=100,[21]={行会选中={警觉戒备=guard}}},1,149))
  eq(result[1],want,tag)
  eq(result[2],crit and 1 or roll==1 and 2 or 0,tag..' result')
  log('apply_hit',receive_hero,tag,hero,mob,result[1],crit,0,0)
  eq(attrs.hp,500-want,tag..' native HP')
 end
 tick()
 hit('只有装备减伤',77)
 native('shield',{id='魔法盾'})(nil,{0},nil,nil,nil,nil)
 eq(hero.BUFF组[1].取属性表().伤害减免,40,'actual level 5 cast')
 eq(merc.BUFF组[1].取属性表().伤害减免,40,'actual shield sync')
 eq(public.属性.伤害减免,50,'aggregate input')
 hit('主角魔法盾',34)
 hit('魔法命中',38,false,nil,'魔法')
 roll,attack.暴击几率=1,60
 hit('警觉破防暴击',83,true,1)
 roll,attack.暴击几率=100,0

 local function at(name,registers)
  return native(name)(unpack(registers,1,170))
 end
 local function outgoing(side,tag,resist,want,crit,kind)
  local source=side=='hero' and hero or merc
  mob.属性.hp,mob.属性.防火元素=500,resist
  log('start',source,mob,tag)
  roll=crit and 1 or 100
  local config={施放位置='目标',伤害方式=kind or '破坏'}
  local result=at(side..'_attack',{mob.id,tag,1,mob,{行会选中={}},
      {佣兵={技能={}}},config,0,[15]=100,[18]=0,[19]=20,[20]=0,[21]='攻火元素'})
  eq(result[1],want,tag)
  log('apply_hit',receive_event,tag,mob,source,result[1],crit,0,0)
  return 500-mob.属性.hp
 end
 eq(outgoing('hero','强元素',50,60),60)
 eq(outgoing('hero','中性',0,120),120)
 eq(outgoing('hero','弱元素',-30,182),182)
 eq(outgoing('hero','极弱元素',-50,210),210)
 eq(outgoing('merc','佣兵弱元素',-30,182),190,'merc native lifesteal remains 8')
 eq(outgoing('hero','魔法弱元素',-30,182,false,'自然'),182)

 mob.属性.最小魔防,mob.属性.最大魔防=4,4
 mob.属性.伤害减免=10
 U.主角击中回血=8
 attrs.hp=480
 eq(outgoing('hero','弱元素暴击吸血',-30,201,true),211,'201 normal critical plus 10 true damage')
 eq(attrs.hp,490,'heal equals true damage actually lost')
 U.主角击中回血=0
 mob.属性.伤害减免,mob.属性.最小魔防,mob.属性.最大魔防=0,0,0

 log('start',mob,merc,'原生物法')
 local amount=at('native_hurt',{mob,merc,'原生物法',1,
                               [22]=110,[23]=24,[26]=30,[27]=4})
 eq(amount,42,'native rounds 41.76')
 log('apply_hit',receive_event,'原生物法',merc,mob,amount,false,0,0)
 eq(merc.属性.hp,458,'native merc HP')
 merc.BUFF组[1].已经消失=function() return true end
 merc.属性.附加_伤害减免=0
 eq(log('shield_rate',merc),0,'expired shield')

 local legacy
 at('periodic_skill',{[9]=function()
  mob.属性.防火元素=-30
  local ctx=element('out','hero','攻火元素',mob,{伤害方式='破坏'},20)
  legacy=element('normal_damage',ctx,100,0,nil,0)
 end})
 assert(math.abs(legacy-200.2)<0.0001,'bound periodic elemental damage')
 local periodic=native('periodic_hp_loss',{状态={标识='中毒'},作用对象=hero,来源对象=mob})
 attrs.hp=500
 periodic(receive_hero,hero,mob,24,false,0,0,'状态')
 eq(attrs.hp,476,'direct periodic unaffected by shield')
 clock(2); tick()
 eq(exits(),0)

 if disabled then
  eq(io.open(path,'rb'),nil,'log opt-out')
  return
 end
 local data=read_file(path)
 local function has(tag,fragment)
  for line in data:gmatch('[^\n]+') do
   if line:find('技能='..tag..'  结果=',1,true) then
    assert(line:find(fragment,1,true),line)
    return line
   end
  end
  error(tag)
 end
 has('主角魔法盾','魔法盾减免百分比=40  魔法盾减伤后基础=66  魔法盾减伤后附伤=14.4')
 has('主角魔法盾','元素乘区后基础=59.4  元素乘区后附伤=12.96')
 has('主角魔法盾','防御元素结算后=38.36  其他减伤百分比=10  其他减伤扣除=3.836  其他减伤后=34.524')
 has('主角魔法盾','护盾吸收=43  送入结算=34  实际扣血=34')
 has('强元素','目标元素抗性=50  目标元素抗性换算值=10')
 has('中性','目标元素抗性=0  目标元素抗性换算值=0')
 has('弱元素','目标元素抗性=-30  目标元素抗性换算值=-6')
 has('弱元素','本次元素附伤=40  附伤元素倍率=2  元素整体倍率=1.3')
 has('极弱元素','目标元素抗性=-50  目标元素抗性换算值=-10')
 has('警觉破防暴击','防御扣减参数=0  魔防扣减参数=4  破防=已触发')
 has('警觉破防暴击','其他减伤百分比=19')
 has('原生物法','送入结算=42  实际扣血=42')
 assert(data:find('吸血伤害=10  实际扣血=10  实际回血=10',1,true),data)
 print(has('主角魔法盾','实际扣血=34'))
 print(has('弱元素','实际扣血=182'))
end

fixture(false)
fixture(true)
print('DAMAGE_ORDER_V484_PASS',mode,'shield, all elemental branches, pierce, critical, native, periodic, lifesteal and log opt-out')
