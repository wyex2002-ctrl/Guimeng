assert(jit.arch=='x86')
if mode=='hot' then require('jit.opt').start('hotloop=1','hotexit=1') end

local function eq(a,b) assert(a==b,tostring(a)..' ~= '..tostring(b)) end
local function fixture(label)
 local S,_,_,clock,_,_,exits,E=boot(label,'fallback')
 local U=E.Ux雌
 local bad={}
 local native={id=0,名称='主角',属性={hp=90,maxhp=100,mp=60,maxmp=100,crit=1.5,伤害减免=60}}
 local strict=setmetatable({}, {
  __index=function(_,key)
   if key=='HP' then return native.属性.hp end
   if key=='MP' then return native.属性.mp end
   if key=='属性' then return native.属性 end
   bad[#bad+1]=key
   error('FXru胃啪对象中不存在属性:'..key)
  end,
  __newindex=function(_,key,value)
   if key=='HP' then native.属性.hp=math.min(value,native.属性.maxhp); U.主角HP=native.属性.hp; return end
   if key=='MP' then native.属性.mp=math.min(value,native.属性.maxmp); U.主角MP=native.属性.mp; return end
   error(key)
  end,
 })
 local t={id=84,名称='蝎子',属性={hp=100,maxhp=100,mp=0,maxmp=25,crit=1.5}}
 S.Hero,E.FXru胃啪=native,strict
 U.主角HP,U.主角MAXHP,U.主角MP,U.主角MAXMP=90,100,60,100
 U.主角暴击伤害=33
 U.托管显示.飘字=function() end
 E.物品格子18={}
 E.io=io
 E.math=setmetatable({round=function(x) return math.floor(x+0.5) end},{__index=math})
 E.引擎.取随机整数=function() return 1 end
 E.__gm_affix_v392=S.__gm_affix_v392
 return S,E,clock,bad,native,strict,t,exits
end

local function reproduce(S,target,hero)
 local log=S.__gm_combat_log_v474
 log('start',hero,target,'普通攻击')
 local ctx=S.__gm_element_v392('out','hero',nil,target,{伤害方式='物理'})
 eq(S.__gm_element_v392('calculate',ctx,120,20),100)
end
local old,_,_,old_bad,old_hero,_,old_target=fixture('old')
reproduce(old,old_target,old_hero)
-- v1.474 used to pcall the Lua probe after invoking the real engine's invalid-field handler.
old.__gm_combat_log_v474('script_pre','hero',old_target,100)
eq(old_bad[1],'id')

local S,E,clock,bad,h,public,t,exits=fixture('new')
local log,tick=S.__gm_combat_log_v474,S.__gm_combat_log_tick_v474
local function load(name)
 return setfenv(assert(loadfile(name..'.ljbc')),E)
end
local function call(fn,r) return fn(unpack(r,1,112)) end
local function has(text,value) assert(text:find(value,1,true),value..'\n'..text) end
local function lack(text,value) assert(not text:find(value,1,true),value..'\n'..text) end
local target_loss=load('event_loss')
local hero_loss=load('hero_loss')
local function hit(self,source,amount)
 local remaining
 if self==h then remaining=call(hero_loss,{self,source,amount,[14]=self.属性.hp})
 else remaining=call(target_loss,{self,source,amount,[17]=self.属性.hp}) end
 self.属性.hp=math.max(0,remaining)
end
t.被击中,h.被击中=hit,hit

tick()
reproduce(S,t,h)
log('script_pre','hero',t,100)
eq(S.__gm_affix_v392('crit_damage','hero',100,33,t),158)
log('apply_hit',hit,'普通攻击',t,h,158,true)
eq(t.属性.hp,0)
eq(#bad,0)

local shield={取标识=function() return '魔法盾' end,已经消失=function() return false end,
              已销毁=function() return false end,取属性表=function() return {伤害减免=50} end}
h.BUFF组={shield}
log('start',t,h,'测试来袭')
local reduced=call(load('incoming'),{0,[7]=100,[17]=0.4})
eq(reduced,40)
log('apply_hit',hit,'测试来袭',h,t,reduced,false)
eq(h.属性.hp,50)

local wrapped=load('hero')
t.属性.hp=100
log('start',h,t,'普通攻击')
eq(call(wrapped,{h,t,'普通攻击',1,[9]={暴击几率=0,受伤几率=0},[14]={暴击=100},[16]=false,[18]=100}),158)
eq(t.属性.hp,0)

local merc={id=17,名称='佣兵',属性={hp=80,maxhp=100,mp=60,maxmp=100,crit=1.5,暴击伤害=50,
                                          当前生命值=80,最大生命值=100,当前法力值=60,最大法力值=100}}
setmetatable(merc,{
 __index=function(self,key) return key=='HP' and self.属性.hp or key=='MP' and self.属性.mp end,
 __newindex=function(self,key,value)
  if key=='HP' then self.属性.hp=math.min(self.属性.maxhp,value)
  elseif key=='MP' then self.属性.mp=math.min(self.属性.maxmp,value)
  else rawset(self,key,value) end
 end,
})
E.Ux雌.佣兵对象=merc
t.属性.hp=100
log('start',merc,t,'佣兵攻击')
eq(call(load('event'),{merc,t,'佣兵攻击',1,[11]={暴击几率=0,受伤几率=0,击退几率=0,击退距离=0},
                       [14]=false,[15]=100,[22]={暴击=100}}),175)
eq(t.属性.hp,0)
log('merc_auto_potion',{名称='佣兵药水'})
load('merc_recover')('恢复',0,35)
eq(merc.HP,100)

local hero_recover=load('hero_recover')
E.Ux雌.窗口相关={加血加蓝=hero_recover}
E.Ux雌.主角HP=50
local persistent={状态={标识='疗愈测试'},绑定技能='回春测试',来源对象=h}
local function script_main(action, callback, args)
 eq(action,'fun'); eq(callback,11); eq(args[1],8)
 hero_recover(15,1)
 hero_recover(12)
 call(load('buff_item'),{[6]=persistent})
 return true,77
end
eq(call(load('item'),{[4]={名称='测试药水'},[5]=script_main,[6]='fun',[7]=11,[8]={8}}),true)
eq(public.HP,65)
eq(public.MP,72)
call(load('auto_hero'),{{加蓝红={3,4}}})
eq(public.HP,68)
eq(public.MP,76)

local function buff_fn(name,buff)
 local fn=load(name)
 assert(debug.setupvalue(fn,1,buff))
 return fn
end
local function heal(dst,amount,limit)
 eq(limit,100)
 dst.属性.hp=math.min(limit,dst.属性.hp+amount)
end
local function mana(dst,amount,limit)
 eq(limit,100)
 dst.属性.mp=math.min(limit,dst.属性.mp+amount)
end
call(buff_fn('buff_hp',persistent),{heal,h,37,100})
call(buff_fn('buff_mp',persistent),{mana,h,31,100})
eq(h.属性.hp,100)
eq(h.属性.mp,100)
t.属性.hp=7
local poison={状态={标识='中毒'},绑定技能='施毒术',来源对象=h}
call(buff_fn('buff_damage',poison),{hit,t,h,24,false,0,0,'状态'})
eq(t.属性.hp,0)
eq(#bad,0)
eq(exits(),0)

clock(2)
tick()
local log_file=read_file('Log/guimeng_combat_latest.txt')
has(log_file,'防御前=120  防御扣减参数=20')
has(log_file,'暴击倍率百分比=158  暴击后=158')
has(log_file,'送入结算=158  实际扣血=100  过杀=58  其余未扣血差额=0')
has(log_file,'护盾吸收=50  送入结算=40  实际扣血=40  过杀=0')
has(log_file,'暴击倍率百分比=175  送入结算=175')
has(log_file,'治疗  目标=佣兵#17  来源=佣兵药水  请求=35  即时到账=20')
has(log_file,'治疗  目标=主角#0  来源=测试药水  请求=15  即时到账=15')
has(log_file,'回蓝  目标=主角#0  来源=测试药水  请求=12  即时到账=12')
has(log_file,'持续治疗  目标=主角#0  来源=自动恢复')
has(log_file,'持续回蓝  目标=主角#0  来源=自动恢复')
has(log_file,'持续治疗  目标=主角#0  触发者=主角#0  来源=测试药水  技能=回春测试  状态=疗愈测试  请求=37  即时到账=32')
has(log_file,'持续回蓝  目标=主角#0  触发者=主角#0  来源=测试药水  技能=回春测试  状态=疗愈测试  请求=31  即时到账=24')
has(log_file,'持续伤害  来源=主角#0  目标=蝎子#84  技能=施毒术  状态=中毒')
has(log_file,'送入结算=24  实际扣血=7  过杀=17')
lack(log_file,'未扣血差额=58')
print('COMBAT_V475_PASS',mode,'reproduced invalid hero proxy read; no unknown properties after repair; native shield, overkill, potion, passive and buff settlement traces')
