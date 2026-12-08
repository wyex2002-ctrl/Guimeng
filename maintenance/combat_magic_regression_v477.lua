assert(jit.arch=='x86')
if mode=='hot' then require('jit.opt').start('hotloop=1','hotexit=1') end

local function eq(a,b) assert(a==b,tostring(a)..' ~= '..tostring(b)) end
local function has(log,phrase) assert(log:find(phrase,1,true),phrase..'\n'..log) end
local function load(name,env)
 local f=assert(loadfile(name..'.ljbc'))
 return setfenv(f,env)
end
local function call(fn,regs) return fn(unpack(regs,1,128)) end
local old,_,_,_,_,_,_,oldE=boot('old','fallback')
local S,_,_,clock,_,_,exits,E=boot('new','fallback')
local function sandbox(source,bootstrap,env)
 -- Recreate the native sandbox with no fallback to the runtime globals.
 local script=call(load(bootstrap,env),{[12]=source,[13]={}})
 return script
end
local prior=sandbox(old,'old_sandbox',oldE)
local current=sandbox(S,'new_sandbox',E)
eq(prior.__gm_combat_log_v474,nil)
eq(current.__gm_combat_log_v474,S.__gm_combat_log_v474)
eq(type(prior.__gm_element_v392),'function')
eq(current.__gm_element_v392,S.__gm_element_v392)

E.io=io
local h={id=0,名称='主角',属性={hp=500,mp=200,伤害减免=50}}
local m={id=17,名称='佣兵',属性={hp=500}}
local t={id=85,名称='目标',属性={hp=500}}
S.Hero,E.FXru胃啪,E.Ux雌.佣兵对象=h,h,m
local log,tick=S.__gm_combat_log_v474,S.__gm_combat_log_tick_v474
local casts=0
function h.HP改变(self,amount) self.属性.hp=self.属性.hp+amount; casts=casts+1 end
function h.MP改变(self,amount) self.属性.mp=self.属性.mp+amount; casts=casts+1 end
local function damage(dst,src,amount) dst.属性.hp=math.max(0,dst.属性.hp-amount) end

tick()
log('start',h,t,'雷电术')
local hero_roll=load('pierce_hero',current)
eq(call(hero_roll,{85,[12]=23,[18]=0,[23]=39.99999999999999,[25]=30}),2)
call(load('inputs',E),{h,t,[22]={物理伤害=0,魔法伤害=120},[24]={物理防御=12,魔法防御=18}})
log('apply_hit',damage,'雷电术',t,h,120,false)

log('start',m,t,'风震天')
local merc_roll=load('pierce_merc',current)
eq(call(merc_roll,{85,[12]=42,[18]=0,[22]=42,[24]=12}),0)
log('apply_hit',damage,'风震天',t,m,64,false)

log('start',t,h,'怪物攻击')
local monster_roll=load('pierce_monster',current)
eq(call(monster_roll,{0,[6]=0,[12]=8,[22]=96,[23]=34}),0)
log('apply_hit',damage,'怪物攻击',h,t,10,false)

local hero_cast=load('hero_cast',E)
for _,spell in ipairs({{'雷电术','自然',27},{'魔法盾','魔法',12},{'阴阳法环','灵魂',20}}) do
 local name,kind,mp=unpack(spell)
 call(hero_cast,{h,name,[14]={对象={名称=name,伤害方式=kind,目标类型='自身'}},[16]=0,[17]=mp})
end
eq(h.属性.mp,141)
eq(casts,6)
local instance={}
eq(call(load('event_cast',E),{[2]={名称='风震天',伤害方式='魔法'},[3]=m,[24]=instance}),instance)

local status=load('status',E)
local function apply(name,src,dst,duration,config)
 local buff={状态={标识=name},来源对象=src,作用对象=dst,持续时间=duration,触发间隔=0,配置表=config}
 local public={取标识=function() return name end,取属性表=function() return config end}
 eq(call(status,{[6]=buff,[8]=public}),public)
 return public
end
local shield=apply('魔法盾',h,h,0,{伤害减免=50,抵抗真伤=25})
local ring=apply('阴阳法环',h,h,33,{最大魔防=12})
h.BUFF组={shield,ring}
log('start',t,h,'测试来袭')
log('incoming_reduce',nil,0,100,0.5)
log('apply_hit',damage,'测试来袭',h,t,50,false)

clock(2)
tick()
local text=read_file('Log/guimeng_combat_latest.txt')
has(text,'破防掷点=23  破防判定阈值=39.999999999999993  目标破防抵抗=30  掷点判定=触发')
has(text,'破防掷点=42  破防判定阈值=42  目标破防抵抗=12  掷点判定=未触发')
has(text,'破防掷点=96  破防判定阈值=34  目标破防抵抗=8  掷点判定=未触发')
has(text,'技能物伤参数=0  技能魔伤参数=120  目标物防参数=12  目标魔防参数=18')
has(text,'技能=雷电术  伤害方式=自然  目标类型=自身  耗血=0  耗蓝=27')
has(text,'技能=魔法盾  伤害方式=魔法  目标类型=自身  耗血=0  耗蓝=12')
has(text,'技能=阴阳法环  伤害方式=灵魂  目标类型=自身  耗血=0  耗蓝=20')
has(text,'施法  施法者=佣兵#17  技能=风震天')
has(text,'状态=魔法盾  持续时间=0  触发间隔=0  伤害减免百分比=50  破防抵抗=25')
has(text,'状态=阴阳法环  持续时间=33  触发间隔=0  效果=最大魔防=12')
has(text,'目标防护状态=魔法盾,阴阳法环  魔法盾减免百分比=50  护盾吸收=50  送入结算=50')
eq(exits(),0)
print('COMBAT_V477_PASS',mode,'native sandbox export, three actual pierce comparisons, spell resource changes, named and active shield states, native magic inputs')
