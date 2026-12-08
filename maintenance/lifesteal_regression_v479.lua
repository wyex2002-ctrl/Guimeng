assert(jit.arch=='x86')
if mode=='hot' then require('jit.opt').start('hotloop=1','hotexit=1') end

local function eq(actual,expected,label)
 assert(actual==expected, (label or '')..' expected '..tostring(expected)..', got '..tostring(actual))
end

local function fixture(disabled)
 local S,_,_,clock,_,_,exits,E=boot('new','fallback')
 E.io=io
 for _,key in ipairs({'__gm_affix_v392','__gm_element_v392','__gm_combat_log_v474'}) do
  eq(S.script_setting[key],S[key],'script callback visibility')
  eq(S.pl_setting[key],S[key],'player callback visibility')
  E[key]=S.script_setting[key]
 end
 local path='Log/guimeng_combat_latest.txt'
 os.remove(path)
 os.remove('Log/guimeng_combat.off')
 if disabled then assert(io.open('Log/guimeng_combat.off','wb')):close() end
 local U=E.Ux雌
 local log,tick=S.__gm_combat_log_v474,S.__gm_combat_log_tick_v474
 tick()
 local function native(name)
  return setfenv(assert(loadfile(name..'.ljbc')),E)
 end
 local function at(fn,registers)
  return fn(unpack(registers,1,127))
 end
 local hero,proxy,merc=S.Hero,E.FXru胃啪,{id=23,HP=500,MP=20,属性={
  hp=500,maxhp=500,当前生命值=500,最大生命值=500,当前法力值=20,最大法力值=100,
  击中回血=8,击中回蓝=0,暴击几率=20,暴击伤害=0}}
 setmetatable(proxy,{__index=function(_,key) error('unexpected hero proxy field '..key) end})
 proxy.MP=20
 hero.id=0
 U.佣兵对象=merc
 U.主角HP,U.主角MAXHP,U.主角MP,U.主角MAXMP=500,500,20,100
 U.主角击中回血,U.主角击中回蓝,U.主角暴击几率,U.主角暴击伤害=8,3,20,0
 U.窗口相关={加血加蓝=native('hero_heal'),佣兵窗口=native('merc_heal'),佣兵修炼=function() end}
 U.托管显示.飘字=function() end
 E.物品格子18={}
 E.Ae冻集={}
 local attacks={hero=native('hero_attack'),merc=native('merc_attack')}
 local scripts={hero=native('hero_script'),merc=native('merc_script')}
 local receive=native('receive')
 local reward,kills,callbacks=0,0,0
 local function add_exp(_,exp) reward=reward+exp end
 hero.EXP增加,merc.EXP增加=add_exp,add_exp
 local target={id=50001,名称='测试怪',可视=true,控制托管=true,跳跃信息={},BUFF组={},剩余掉血值=0,
               属性={hp=100,maxhp=100,伤害减免=90,经验值=23,经验倍数=1,抵抗暴击=20,抵抗几率=100}}
 local expected_killer
 target.死亡=function(_,killer) eq(killer,expected_killer,'kill credit'); kills=kills+1 end
 target.被击中=receive
 local blocked=false
 target.事件回调=function(_,name)
  eq(name,'受伤')
  callbacks=callbacks+1
  return nil,blocked or nil
 end
 local roll=100
 E.Gly独.取随机数=function() return roll end
 local function hit(role,label,base,pos,outcome,micro)
  expected_killer=role=='hero' and hero.id or merc.id
  local function scripted(_,_,args)
   eq(args[1],target.id)
   eq(args[2],label)
   local result=at(scripts[role],{target.id,label,1,target,
           {行会选中={微幅吸血=micro}}, {佣兵={技能={}}}, {施放位置=pos or '目标'},
           outcome or 0,[12]=roll,[15]=base,[18]=outcome or 0})
   assert(type(result)=='table')
   return nil,result
  end
  if role=='hero' then
   E.Sys={run=function(_,_,args) return scripted(nil,nil,args) end}
   hero.回调脚本={发生伤害=true}
   return attacks.hero(hero,target,label,1)
  end
  merc.事件回调=scripted
  return attacks.merc(merc,target,label,1)
 end
 local function hp(new_target,new_hero,new_merc)
  target.属性.hp=new_target
  proxy.HP,U.主角HP,hero.属性.hp=new_hero,new_hero,new_hero
  merc.HP,merc.属性.hp,merc.属性.当前生命值=new_merc,new_merc,new_merc
 end
 local function check(label,enemy,h,m)
  eq(target.属性.hp,enemy,label..' monster HP')
  eq(proxy.HP,h,label..' hero HP')
  eq(merc.HP,m,label..' merc HP')
 end

 hp(100,500,500)
 hit('hero','满血普攻',20)
 check('full HP still attacks',72,500,500)
 eq(proxy.MP,23,'existing on-hit mana')
 roll=1
 hp(100,450,500)
 hit('hero','基础暴击',16)
 check('base crit',70,460,500)
 eq(U.主角击中回血,8,'old affix amount untouched')
 U.主角暴击伤害=275
 hp(15,496,500)
 hit('hero','吸血补刀',2)
 check('overkill limited to 7 damage and missing HP',0,500,500)
 eq(kills,1)
 eq(reward,23)
 hp(1,450,500)
 hit('hero','主伤害先击杀',2)
 check('already lethal',0,450,500)
 eq(kills,2)
 eq(reward,46)
 roll=100
 hp(100,450,500)
 hit('hero','原伤害全免',0)
 check('true damage after 100 percent mitigation',92,458,500)
 hp(100,450,500)
 hit('hero','地面技能',20,'地面')
 check('non-target skill',80,450,500)
 hp(100,450,500)
 hit('hero','躲避',20,'目标',-1)
 check('miss',100,450,500)
 hp(100,450,500)
 blocked=true
 hit('hero','免疫命中',10)
 check('immunity veto',100,450,500)
 blocked=false
 hp(100,450,450)
 hit('merc','刺客普通攻击',20,'目标',0,true)
 check('independent 5 percent micro leech',72,450,459)
 roll=1
 merc.属性.暴击伤害=75
 hp(100,450,450)
 hit('merc','佣兵暴击',20)
 check('merc critical hit',44,450,466)

 -- A damage event without the original on-hit hook cannot reuse the completed hit.
 log('apply_hit',receive,'后续伤害',target,merc,1,false,0,0)
 check('one true damage per hit',43,450,466)
 eq(callbacks,11,'one defender callback per attack')
 eq(exits(),0)
 clock(2); tick()
 if disabled then
  eq(io.open(path,'rb'),nil,'logging opt-out')
  return
 end
 local t=read_file(path)
 local function has(phrase) assert(t:find(phrase,1,true),phrase..'\n'..t) end
 has('技能=满血普攻  吸血点数=8  暴击倍率百分比=100  吸血伤害=8  实际扣血=8  实际回血=0')
 has('技能=基础暴击  吸血点数=8  暴击倍率百分比=125  吸血伤害=10  实际扣血=10  实际回血=10')
 has('技能=吸血补刀  吸血点数=8  暴击倍率百分比=400  吸血伤害=32  实际扣血=7  实际回血=4')
 has('技能=主伤害先击杀  吸血点数=8  暴击倍率百分比=400  吸血伤害=32  实际扣血=0  实际回血=0')
 has('送入结算=20  实际扣血=20  过杀=0  其余未扣血差额=0  目标血量原值=100  目标血量结算后=80')
 local _,lines=t:gsub('  吸血  来源=', '')
 eq(lines,7,'seven separate lifesteal entries')
 assert(not t:find('来源=吸血',1,true),'no duplicate generic heal row')
 return S,E,native,at
end

local S,E,native,at=fixture(false)
fixture(true)
local U=E.Ux雌
local cfg=native('config')()
local enchant=native('enchants')()['罪孽教主的长舌']
eq(enchant[1].击中回血,8,'original +8 enchant data')
eq(cfg.极品数值.击中回血,0.1,'original serialized config')
U.独角兽下=function() return cfg end
local rank,top,prepared,used,key
local function copy(t)
 local out={}
 for k,v in pairs(t) do out[k]=v end
 return out
end
E.物品格子18={}
E.是否为调试版=function() return false end
E.文本加解密=function(t) return t end
E.table=setmetatable({copy=copy},{__index=table})
E.math=setmetatable({round=function(x) return math.floor(x+0.5) end},{__index=math})
E.Gly独.取随机数=function(lo,hi)
 if not prepared and hi==5000 then return lo end
 if not prepared and hi==100 then return rank end
 return top and hi or lo
end
E.Gly独.取道具信息_名称=function(name)
 return setmetatable({名称=name,子类='武器',分类='装备',职业要求='战士',附加={},价格=100},
                     {__index=function() return 0 end})
end
U.主角装备几率=0
U.粑粑麻麻=function() return 0 end
U.胚子考虑=function() return {行会选中={}} end
U.啾啾啵啵=function() return {} end
E.__gm_affix_v392=function(action,a,b,c,d)
 local fn=S.__gm_affix_v392
 if action=='prepare' then prepared=true end
 if action=='pick' and not used then
  local chosen=fn(action,a,function(lo,hi)
   if hi~=1000000 then for i,k in ipairs(a) do if k==key then return i end end end
   return hi
  end)
  if chosen and a[chosen]==key then used=true end
  return chosen
 end
 return fn(action,a,b,c,d)
end
local gen=native('generator')
local function sample(quality,roll,high,stat)
 rank,top,prepared,used,key=roll,high,false,false,stat
 local item=gen('测试装备',quality)
 assert(used,'native generator selected target affix')
 return item
end
for _,v in ipairs({{50,4,11},{100,8,22},{150,11,33},{200,15,44},{220,17,49}}) do
 local q,lo,hi=unpack(v)
 local minimum=sample(q,99,false,'击中回血')
 local maximum=sample(q,99,true,'击中回血')
 eq(minimum.击中回血,lo,q..' minimum')
 eq(maximum.击中回血,hi,q..' maximum')
 eq(maximum.附加.条数,6,'six-affix tier')
end
local item={名称='旧装',子类='武器',分类='装备',击中回血=39,
            附加={等级=220,条数=6,__gm_affix_tier_v392=1}}
eq(at(native('forge'),{[2]=item,[9]='击中回血'}),49,'forge upper bound')
eq(at(native('tooltip'),{item,[4]='词条',[5]={击中回血=0},[7]=cfg.极品数值,[8]=1.75}),
   '词条\n#md#c(-5385052)吸血+39','old item presentation')
eq(at(native('upgrade'),{[2]={'击中回血',39,220}}),28,'quality upgrade increment')
eq(item.击中回血,39,'stored old item points')
print('LIFESTEAL_PASS',mode,'native hero/merc hits, crit, capped heals, mitigation, miss, death/EXP, log off, generator, enchant, forge and tooltip')
