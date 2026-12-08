assert(jit.arch=='x86')
if mode=='hot' then require('jit.opt').start('hotloop=1','hotexit=1') end

local S,_,_,_,_,_,exits,E=boot('new','fallback')
local oldS=boot('old','fallback')
local U=E.Ux雌
local cfg=assert(loadfile('config.ljbc'))()
local enchants=assert(loadfile('enchants.ljbc'))()
assert(cfg.极品数值.暴击伤害==0.3)
for _,name in ipairs({'杀魔','师玉','九梦','虎战领主之爪'}) do
 assert(enchants[name][1].暴击伤害==50)
end

local function item(kind,quality,count,points)
 return {名称='测试装备',子类=kind,分类='装备',暴击伤害=points,
         附加={等级=quality,条数=count,__gm_affix_tier_v392=1}}
end

local function equal(actual,expected,label)
 assert(actual==expected, label..' expected '..tostring(expected)..', got '..tostring(actual))
end

local rank_roll,high,kind,key,used,prepared,fallback,crit_roll,draw_count
local function pick_rolled_affix(action,a,b,c,d)
 if action=='prepare' then prepared=true end
 local fn=(fallback and oldS or S).__gm_affix_v392
 if action=='pick' and not used then
  local chosen=fn(action,a,function(lo,hi)
   if hi~=1000000 then
    for i,name in ipairs(a) do if name==key then return i end end
   end
   return hi
  end)
  if chosen and a[chosen]==key then used=true end
  return chosen
 end
 return fn(action,a,b,c,d)
end

local function random(lo,hi)
 if not prepared then
  if hi==5000 then return lo end
  if hi==100 then return rank_roll end
 end
 return high and hi or lo
end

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
E.Gly独.取随机数=random
E.Gly独.取道具信息_名称=function(name)
 return setmetatable({名称=name,子类=kind,分类='装备',职业要求='战士',附加={},价格=100},
                     {__index=function() return 0 end})
end
U.独角兽下=function() return cfg end
U.主角装备几率=0
U.粑粑麻麻=function() return 0 end
U.胚子考虑=function() return {行会选中={}} end
U.啾啾啵啵=function() return {} end
E.__gm_affix_v392=pick_rolled_affix

local function native(name)
 return setfenv(assert(loadfile(name..'.ljbc')),E)
end

local gen=native('generator')
local function sample(category,quality,roll,take_high,old,affix)
 kind,rank_roll,high,used,prepared,fallback,key=category,roll,take_high,false,false,old,affix
 local out=gen('测试装备',quality)
 assert(used and type(out[key])=='number',key)
 return out
end

local fractions={100,120,140,155,175}
local rolls={1,51,81,93,99}
for _,slot in ipairs({{'武器',50},{'项链',40},{'戒指',30}}) do
 local sub,cap=unpack(slot)
 for _,q in ipairs({15,30,50,80,100,120,140,150,160,170,180,190,199,200,201,220}) do
  for rank,roll in ipairs(rolls) do
   local budget=q*cap*fractions[rank]
   local lo,hi=math.ceil(budget/105000),math.ceil(budget/35000)
   local first=sample(sub,q,roll,false,false,'暴击伤害')
   local last=sample(sub,q,roll,true,false,'暴击伤害')
   equal(first.暴击伤害,lo,'roll lower '..q..'/'..rank)
   equal(last.暴击伤害,hi,'roll upper '..q..'/'..rank)
   equal(last.附加.条数,rank+1,'unchanged affix count')
   equal(last.附加.等级,q,'saved quality')
   if q==200 then
    local same=sample(sub,q,roll,true,true,'最大破坏')
    local updated=sample(sub,q,roll,true,false,'最大破坏')
    equal(updated.最大破坏,same.最大破坏,'other affix')
    equal(updated.颜色值,same.颜色值,'colour')
    equal(updated.价格,same.价格,'price')
   end
  end
 end
end

local function run_at(fn,registers)
 return fn(unpack(registers,1,80))
end

local forge,replace,tip,tip_limit=native('forge'),native('replace'),native('tooltip_value'),native('tooltip_limit')
local old_ring=item('戒指',220,6,116)
local function forge_max(key)
 return run_at(forge,{[2]=old_ring,[9]=key,[10]=0.3*1.75})
end
local function replacement(key,value)
 return run_at(replace,{[2]=old_ring,[8]=key,[10]=value})
end
equal(forge_max('暴击伤害'),33,'220-quality forge cap')
equal(forge_max('最大破坏'),116,'other forge cap')
equal(replacement('暴击伤害',116),33,'220-quality transfer cap')
equal(replacement('暴击伤害',33),33,'legitimate transfer above the 200-quality value')
equal(replacement('最大破坏',116),116,'other transfer')
equal(run_at(tip,{old_ring,[11]=116}),33,'hover effective item value')
equal(run_at(tip_limit,{old_ring,[11]=33,[13]=116}),33,'hover maximum')
assert(old_ring.暴击伤害==116 and old_ring.附加.等级==220,'saved item mutation')

local hero_script,merc_script=native('hero_script'),native('merc_script')
local native_hero,native_event=native('native_hero'),native('native_event')
local hero={id=0,属性={crit=1.5}}
local merc={id=17,属性={crit=1.5,暴击几率=20,暴击伤害=0}}
local enemy={id=85,属性={crit=1.5}}
local target={属性={抵抗暴击=20}}
U.佣兵对象=merc
U.主角暴击几率=20
E.__gm_affix_v392=S.__gm_affix_v392
E.Gly独.取随机数=function() return crit_roll end
E.引擎.取随机整数=function() draw_count=draw_count+1 return crit_roll end
local function script_test(fn,points,roll,damage)
 U.主角暴击伤害,merc.属性.暴击伤害,crit_roll=points,points,roll
 return run_at(fn,{[4]=target,[5]={行会选中={}},[6]={佣兵={技能={}}},[12]=roll,[15]=damage})
end
local function engine_test(fn,actor,points,ordinary,forced,damage)
 local stats={暴击=ordinary,暴击伤害=points}
 U.主角暴击伤害,merc.属性.暴击伤害=points,points
 crit_roll,draw_count=1,0
 if fn==native_hero then
  return run_at(fn,{actor,[9]={暴击几率=forced},[14]=stats,[16]=false,[18]=damage})
 end
 return run_at(fn,{actor,[14]=false,[15]=damage,[17]=ordinary,[20]=forced,[22]=stats})
end

for _,case in ipairs({{0,125},{1,126},{25,150},{150,275},{275,400},{300,425}}) do
 local points,want=unpack(case)
 for _,fn in ipairs({hero_script,merc_script}) do
  equal(script_test(fn,points,1,100),want,'scripted crit')
  equal(script_test(fn,points,100,100),100,'scripted normal hit')
 end
 for _,side in ipairs({{native_hero,hero},{native_event,merc}}) do
  equal(engine_test(side[1],side[2],points,100,100,100),want,'native crit')
  equal(draw_count,1,'no second crit roll')
  equal(engine_test(side[1],side[2],points,0,100,100),want,'skill-forced native crit')
  equal(draw_count,2,'normal then forced crit roll')
  equal(engine_test(side[1],side[2],points,0,0,100),100,'native normal hit')
 end
end

equal(engine_test(native_event,enemy,300,100,100,100),150,'enemy keeps its crit')
S.包裹物品组[2]={道具=old_ring}
equal(script_test(hero_script,266,1,100),308,'220-quality equipped cap plus unmodified 150 enchant points')
equal(script_test(merc_script,266,1,100),391,'mercenary uses its own gear')
S.包裹物品组[2]=nil
S.包裹物品组[399]={道具={子类='戒指',属性={暴击伤害=116},附加=old_ring.附加}}
equal(script_test(merc_script,266,1,100),308,'mercenary nested gear value')
S.包裹物品组[399]=nil

for i=1,200 do equal(script_test(hero_script,i,1,100),125+i,'repeat') end
assert(exits()==0)
print('CRIT_PASS',mode,'Laishi qualities 15-220, all tiers, enchant values, forge/transfer/tooltip, hero and mercenary')
