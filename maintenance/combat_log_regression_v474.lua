assert(jit.arch=='x86')
if mode=='hot' then require('jit.opt').start('hotloop=1','hotexit=1') end

local path_log='Log/guimeng_combat_latest.txt'
local function eq(a,b) assert(a==b,tostring(a)..' ~= '..tostring(b)) end
local function actor(id,name,hp,mp)
 local attr={hp=hp,mp=mp,maxhp=500,maxmp=200,crit=1.5,暴击几率=20,暴击伤害=33,抵抗暴击=20,伤害减免=15}
 attr.当前生命值,attr.最大生命值,attr.当前法力值,attr.最大法力值=hp,500,mp,200
 return setmetatable({id=id,名称=name,属性=attr},{
  __index=function(_,k) if k=='HP' then return attr.hp elseif k=='MP' then return attr.mp end end,
  __newindex=function(obj,k,v)
   if k=='HP' then attr.hp=math.min(v,attr.maxhp); attr.当前生命值=attr.hp
   elseif k=='MP' then attr.mp=math.min(v,attr.maxmp); attr.当前法力值=attr.mp
   else rawset(obj,k,v) end
  end,
 })
end

local function fixture(label,disabled)
 local S,_,_,clock,_,_,exits,E=boot(label,'fallback')
 local U=E.Ux雌
 E.io=io
 local h,m,t=actor(0,'主角',480,120),actor(17,'佣兵',490,180),actor(85,'测试怪',500,0)
 E.FXru胃啪,U.佣兵对象=h,m
 E.__gm_affix_v392=S.__gm_affix_v392
 local log=S.__gm_combat_log_v474 or function() end
 local tick=S.__gm_combat_log_tick_v474 or function() end
 local draws,landed,hit_amount=0,0,0
 E.引擎.取随机整数=function() draws=draws+1 return 1 end
 E.Gly独.取随机数=function() return 1 end
 E.math=setmetatable({round=function(x) return math.floor(x+0.5) end},{__index=math})
 E.物品格子18={}
 U.主角HP,U.主角MAXHP,U.主角MP,U.主角MAXMP=h.HP,500,h.MP,200
 U.托管显示.飘字=function() end
 t.被击中=function(self,source,amount,crit,flinch,reason,explain,update,flash)
  landed,hit_amount=landed+1,amount
  assert(source==h or source==m)
  if reason==1 or reason==0 then eq(flinch,0); eq(flash,true) end
  if amount>0 then self.HP=math.max(0,self.HP-math.max(0,amount-10)) end
 end
 local function load(name) return setfenv(assert(loadfile(label..'_'..name..'.ljbc')),E) end
 local native_hero,native_event,miss=load('hero'),load('event'),load('hero_miss')
 local function call(fn,regs) return fn(unpack(regs,1,104)) end
 local config={暴击几率=100,命中闪烁=true,受伤几率=0,击退几率=0,击退距离=0}
 local function swing(fn,source,points,ordinary,forced)
  U.主角暴击伤害,m.属性.暴击伤害=points,points
  config.暴击几率=forced
  log('start',source,t)
  local result
  if fn==native_hero then
   result=call(fn,{source,t,'普通攻击',1,[9]=config,[14]={暴击=ordinary},[16]=false,[18]=100})
  else
   result=call(fn,{source,t,'测试技能',1,[11]=config,[14]=false,[15]=100,[22]={暴击=ordinary}})
  end
  eq(result,hit_amount)
  return result
 end
 tick()
 eq(swing(native_hero,h,0,100,100),125)
 eq(swing(native_hero,h,33,0,100),158)
 eq(swing(native_event,m,83,100,100),208)
 eq(swing(native_hero,h,33,0,0),100)
 eq(draws,5)
 log('start',h,t)
 call(miss,{h,t,'普通攻击'})
 eq(hit_amount,-1)
 eq(landed,5)
 for _,v in ipairs({{'hero_script',h},{'merc_script',m}}) do
  U.主角暴击几率,U.主角暴击伤害,m.属性.暴击伤害=20,33,33
  log('start',v[2],t)
  local ctx=S.__gm_element_v392('out',v[2]==h and 'hero' or 'merc',nil,t,{伤害方式='物理'})
  eq(S.__gm_element_v392('calculate',ctx,120,20),100)
  local amount=call(load(v[1]),{[4]=t,[5]={行会选中={}},[6]={佣兵={技能={}}},[12]=1,[15]=100})
  eq(amount,158)
  log('apply_hit',t.被击中,'脚本技能',t,v[2],amount,true,0,1,nil,nil,true)
 end
 load('hero_recover')(50,1)
 U.主角HP=h.HP
 load('hero_recover')(20,1)
 load('hero_recover')(100)
 load('merc_recover')('恢复',0,25)
 load('merc_recover')('恢复',1,30)
 eq(h.HP,500); eq(h.MP,200); eq(m.HP,500); eq(m.MP,200)
 eq(exits(),0)
 if label=='new' and not disabled then
  assert(not io.open(path_log,'rb'),'combat touched disk before the frame tick')
 elseif disabled then
  assert(read_file(path_log):find('v1.474',1,true))
 end
 clock(2)
 tick()
 return log,tick,clock,t,h,E
end

fixture('old')
local log,tick,clock,target,hero,E=fixture('new')
local function has(value)
 local text=read_file(path_log)
 assert(text:find(value,1,true),value..'\n'..text)
end
has('技能结算基值=100  技能系数=1  暴击前=100  暴击倍率百分比=125')
has('暴击前=100  暴击倍率百分比=158')
has('暴击前=100  暴击倍率百分比=208')
has('送入结算=125  实际扣血=115  未扣血差额=10')
has('结果=未命中')
has('防御前=120  防御扣减参数=20')
has('暴击后=158')
has('治疗  目标=主角#0  请求=50  即时到账=20  即时未到账=30')
has('治疗  目标=主角#0  请求=20  即时到账=0  即时未到账=20')
has('回蓝  目标=主角#0  请求=100  即时到账=80  即时未到账=20')
has('治疗  目标=佣兵#17  请求=25  即时到账=10  即时未到账=15')
has('回蓝  目标=佣兵#17  请求=30  即时到账=20  即时未到账=10')

local captured=read_file(path_log)
local optout=assert(io.open('Log/guimeng_combat.off','wb'))
optout:close()
fixture('new',true)
os.remove('Log/guimeng_combat.off')
eq(read_file(path_log),captured)

local function harmless() end
for i=1,530 do log('apply_hit',harmless,'缓冲测试',target,hero,0,false) end
clock(3)
E.io={open=function() return nil end}
tick()
eq(read_file(path_log),captured)
clock(4)
E.io=io
tick()
has('[缓冲已满] 省略 18 条')
for i=1,10 do
 for j=1,512 do log('apply_hit',harmless,string.rep('x',128),target,hero,0,false) end
 clock(4+i)
 tick()
end
assert(#read_file(path_log)<=1024*1024+128,'latest log exceeded its size limit')
print('COMBAT_LOG_PASS',mode,'baseline combat, 125/158/208 percent, missed hit, damage stages, recovery, opt-out, I/O failure and rotation')
