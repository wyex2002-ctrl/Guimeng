assert(jit.arch=='x86')
if mode=='hot' then require('jit.opt').start('hotloop=1','hotexit=1') end
local function eq(a,b,label) assert(a==b, (label or '')..' expected '..tostring(b)..', got '..tostring(a)) end
local S,role,_,clock,_,_,exits,E=boot('new','fallback')
local U=E.Ux雌
E.io=io
for _,key in ipairs({'__gm_affix_v392','__gm_element_v392','__gm_combat_log_v474'}) do
 eq(S.script_setting[key],S[key],'database callback visibility')
 E[key]=S.script_setting[key]
end
local function native(name)
 return setfenv(assert(loadfile(name..'.ljbc')),E)
end
local hero=S.Hero
hero.id=0
local merc={id=17,属性={hp=700,maxhp=700}}
S.屏幕事件组={merc}
U.佣兵对象=merc
U.游戏动画={}
U.大堵塞就=native('rules')
U.胚子考虑=function() return {行会选中={}} end
U.主角最小破坏,U.主角最大破坏=0,0
U.主角最小自然,U.主角最大自然=0,0
U.主角最小灵魂,U.主角最大灵魂=0,0
role.技能={魔法盾={0}}
E.Gly独.取随机数=function(lo) return lo end
E.Gly独.取出技能信息=function(name) return {显示名=name} end
E.Gly独.创建动画=function() return {播放_绑定=function() end} end
E.Gly独.事件对象=function(id) if id==0 then return hero elseif id==17 then return merc end end

local shield='魔法盾'
local function add(actor,name,source,attr)
 eq(name,shield)
 eq(source,0)
 assert(not actor.BUFF组[1],'recasting replaces the previous shield')
 actor.BUFF组[1]={取标识=function() return name end,取属性表=function() return attr end,
                 状态={标识=name},配置表=attr,作用对象=actor,来源对象=hero}
 return true
end
local function clear(actor,name)
 eq(name,shield)
 actor.BUFF组[1]=nil
end
for _,actor in ipairs({hero,merc}) do
 actor.BUFF组={}
 actor.增加状态=add
 actor.清除状态=clear
end
local proxy=E.FXru胃啪
proxy.属性=hero.属性
proxy.增加状态=function(...) return hero:增加状态(...) end
proxy.删除状态=function(...) return hero:清除状态(...) end
setmetatable(proxy,{__index=function(_,key) error('unexpected FX public field '..key) end})
S.__gm_install_merc_shield_v348()

local reduction={15,15,20,25,30,40}
local old_pierce={10,15,20,25,28,30}
local rules=U.大堵塞就()[shield]
local function apply(dispatch,level)
 role.技能[shield][1]=level
 dispatch(nil,{0},nil,nil,nil,nil)
 for _,target in ipairs({hero,merc}) do
  local t=target.BUFF组[1].取属性表()
  eq(t.伤害减免,reduction[level+1])
  eq(t.抵抗真伤,old_pierce[level+1])
  eq(t.持续时间,0)
 end
end
for _,idx in ipairs(ids) do
 local dispatch=native('shield'..idx)
 assert(debug.setupvalue(dispatch,1,{id=shield}))
 for level=0,5 do
  eq(rules[level+1].消耗魔法,20+30*level)
  apply(dispatch,level)
 end
 apply(dispatch,0)
 apply(dispatch,0)
 apply(dispatch,5)
end

local multiplier,incoming,receive=native('multiplier'),native('incoming'),native('receive')
local log,tick=S.__gm_combat_log_v474,S.__gm_combat_log_tick_v474
tick()
local monster={id=50120,名称='测试怪',属性={hp=600,maxhp=600}}
local atk={附加={攻击元素='攻冰元素'},攻冰元素=24}
local attr=hero.属性
attr.最小防御,attr.最大防御=26,26
attr.最小魔防,attr.最大魔防=4,4
local function hit(label,kind,defense,ice,bypass,shield_amount,expected)
 attr.hp=500
 attr.防冰元素=ice
 U.主角伤害减免=10+shield_amount
 attr.伤害减免=U.主角伤害减免
 local factor=multiplier(unpack({[17]=1},1,88))
 log('start',monster,hero,label)
 local ctx=S.__gm_element_v392('in',0,atk,{显示名=kind})
 local amount=incoming(unpack({0,[6]=bypass,[7]=110,[10]=ctx,[16]=defense,[17]=factor},1,88))
 eq(amount,expected,label)
 log('apply_hit',receive,label,hero,monster,amount,false)
 eq(attr.hp,500-expected,'native HP write')
end

hit('物理加元素','物理',30,0,0,40,50)
hit('元素抗性','物理',30,10,0,40,45)
hit('魔法加元素','魔法',30,0,0,40,52)
hit('破防仍减伤','物理',0,0,2,40,65)
hero:清除状态(shield)
hit('只有装备减免','物理',30,0,0,0,90)
clock(2); tick()
local text=read_file('Log/guimeng_combat_latest.txt')
local function find(tag,fragment)
 for line in text:gmatch('[^\n]+') do
  if line:find('技能='..tag..'  结果=',1,true) then
   assert(line:find(fragment,1,true),line); return
  end
 end
 error(tag)
end
find('物理加元素','防御元素结算后=100')
find('物理加元素','魔法盾减免百分比=40  护盾吸收=40  送入结算=50  实际扣血=50')
find('元素抗性','元素减伤系数=0.9')
find('破防仍减伤','防御扣减参数=0')
eq(exits(),0)
print('MAGIC_SHIELD_V481_PASS',mode,#ids,'all six tiers, replacement, merc sync, original pierce resistance/MP, defense/element, mitigation and actual HP')
