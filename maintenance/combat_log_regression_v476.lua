assert(jit.arch=='x86')
if mode=='hot' then require('jit.opt').start('hotloop=1','hotexit=1') end

local path_log='Log/guimeng_combat_latest.txt'
local function eq(a,b) assert(a==b,tostring(a)..' ~= '..tostring(b)) end
local function contains(s,word) assert(s:find(word,1,true),word..'\n'..s) end
local function fixture(label)
 local S,_,_,clock,_,_,exits,E=boot(label,'fallback')
 local U=E.Ux雌
 E.io=io
 E.__gm_affix_v392=S.__gm_affix_v392
 local rolls=0
 E.Gly独.取随机数=function() rolls=rolls+1 return 1 end
 local hero={id=0,名称='主角',属性={hp=100,crit=1.5}}
 local merc={id=50001,名称='佣兵',属性={hp=100,crit=1.5,暴击伤害=40,暴击几率=20}}
 local target={id=50057,名称='骷髅战士',属性={hp=500,防火元素=0,抵抗暴击=20,元素躲避=0}}
 local function public(obj,hero_api)
  return setmetatable({}, {__index=function(_,key)
   if key=='属性' then return obj.属性 end
   if key=='HP' then return obj.属性.hp end
   if key=='id' and not hero_api then return obj.id end
   error('unknown public property: '..key)
  end})
 end
 local proxy=public(target)
 assert(proxy~=target and rawget(proxy,'id')==nil and proxy.id==target.id)
 S.Hero,E.FXru胃啪=hero,public(hero,true)
 U.佣兵对象=public(merc)
 U.主角暴击伤害,U.主角暴击几率=33,20
 target.被击中=function(dst,src,amount,crit)
  assert(dst==target and (src==hero or src==merc))
  eq(crit,true)
  dst.属性.hp=dst.属性.hp-amount
 end
 local log,tick=S.__gm_combat_log_v474,S.__gm_combat_log_tick_v474
 local function native(filename,regs)
  return setfenv(assert(loadfile(filename..'.ljbc')),E)(unpack(regs,1,110))
 end
 local function hit(side,name,normal)
  local source=side=='hero' and hero or merc
  log('start',source,target,name)
  local bypass
  if label=='new' then
   bypass=native('pierce_'..side,{target.id,[12]=normal and 80 or 23,[18]=0,[22]=42,[23]=42,[24]=30,[25]=30})
   eq(bypass,normal and 0 or 2)
  end
  local ctx=S.__gm_element_v392('out',side,'攻火元素',proxy,{伤害方式='物理'},26)
  local before=S.__gm_element_v392('calculate',ctx,120,normal and 20 or 0,3,bypass)
  eq(before,normal and 123 or 143)
  local after=native(label..'_'..side,{target.id,[4]=proxy,[5]={行会选中={}},[6]={佣兵={技能={}}},[12]=1,[15]=before})
  eq(after,normal and 195 or 236)
  eq(native('hit_'..side,{source,target,name,[13]={after,1,0}}),after)
 end
 tick()
 hit('hero','普通攻击',true)
 if label=='new' then hit('merc','刺客普通攻击',false) end
 eq(rolls,0)
 eq(exits(),0)
 clock(2)
 tick()
 return read_file(path_log)
end

local old_log=fixture('old')
contains(old_log,'送入结算=195')
assert(not old_log:find('暴击倍率百分比=',1,true))
os.remove(path_log)
local new_log=fixture('new')
contains(new_log,'结果=暴击  暴击伤害=195  暴击前=123  暴击倍率百分比=158  暴击后=195')
contains(new_log,'结果=暴击  暴击伤害=236  暴击前=143  暴击倍率百分比=165  暴击后=236')
contains(new_log,'防御前=120  防御类型=物防  防御扣减参数=20  魔防扣减参数=3')
contains(new_log,'破防=未触发  破防掷点=80  破防判定阈值=42  目标破防抵抗=30')
contains(new_log,'破防=已触发  破防掷点=23  破防判定阈值=42  目标破防抵抗=30')
contains(new_log,'元素类型=攻火元素  攻击元素点数=26  目标元素抗性=0')
contains(new_log,'元素对伤害净影响=23  防御元素结算后=123')
contains(new_log,'送入结算=195  实际扣血=195')
print('COMBAT_V476_PASS',mode,'proxy separation reproduced; hero/merc critical factors, fire damage, defense and pierce explained; damage unchanged')
