local S,_,_,_,_,_,_,E=boot('new')
local O,_,_,_,_,_,_,old_env=boot('old')
local U=E.Ux雌
local keys={'火','冰','雷','风','神','暗','幻'}
local function fixture(game,env)
 local attributes,merc_attributes={},{}
 local u=env.Ux雌
 env.FXru胃啪={id=0,属性=attributes}
 u.佣兵对象={id=42,属性=merc_attributes}
 for _,key in ipairs(keys) do
  local name='攻'..key..'元素'
  attributes[name],merc_attributes[name]=0,0
  env[name],env['佣兵'..name]={选中=true},{选中=true}
 end
 attributes.攻幻元素=2
 attributes.攻雷元素=11
 merc_attributes.攻风元素=3
 local function item(kind,attr,extra)
  return {道具={分类='装备',子类=kind,属性=attr,附加=extra or {}}}
 end
 game.包裹物品组={
  [1]=item('武器',{攻幻元素=2,攻雷元素=11}),
  [7]=item('戒指',{}, {__gm_all_attack_v392=2}),
  [397]=item('武器',{攻风元素=3}),
  [403]=item('戒指',{}, {__gm_all_attack_v392=5}),
 }
 local tip
 env.Gly独.鼠标气泡=function(text,_,width) assert(width==230);tip=text end
 return function(name)
  tip=nil
  setfenv(assert(loadfile(name..'.ljbc')),env)()
  return tip
 end
end
local tooltip=fixture(S,E)
local old_tooltip=fixture(O,old_env)
eq(old_tooltip('old_hero'),'#c(-5385052)+2幻(幻影)伤害')
eq(tooltip('hero_7'),'#c(-5385052)+4幻(幻影)伤害\n全属性攻击:+2')
eq(tooltip('hero_3'),'#c(-5385052)+13雷(雷电)伤害\n全属性攻击:+2')
eq(tooltip('merc_4'),'#c(-5385052)+8风(飓风)伤害\n全属性攻击:+5')
for i=1,7 do
 assert(tooltip('hero_'..i):find('全属性攻击:+2',1,true))
 assert(tooltip('merc_'..i):find('全属性攻击:+5',1,true))
end
E.攻火元素.选中=false
assert(tooltip('hero_1'):find('本系未加成',1,true))

local function damage(game,env)
 local el=game.__gm_element_v392
 local native=setfenv(assert(loadfile('native_damage.ljbc')),env)
 local context=el('out','hero','攻幻元素',{id=10,属性={}},{伤害方式='魔法'})
 return native(context,100,0)
end
eq(damage(O,old_env),104,'v395 damage already includes the gear bonus')
eq(damage(S,E),104,'v396 panel matches the actual damage')
S.包裹物品组[7]=nil
eq(damage(S,E),102,'remove the full-attack item')
eq(tooltip('hero_7'),'#c(-5385052)+2幻(幻影)伤害')
S.包裹物品组[7]={道具={分类='装备',子类='戒指',属性={},附加={__gm_all_attack_v392=2}}}
S.包裹物品组[1].道具.属性={}
eq(damage(S,E),102,'no bonus to a type absent from the weapon')
assert(tooltip('hero_7'):find('全属性攻击:+2（本系未加成）',1,true))
U.版本选择='前尘忆梦'
eq(tooltip('hero_7'),'#c(-5385052)+2幻(幻影)伤害')
U.版本选择='来世续缘'
local ring=S.包裹物品组[7].道具
ring.名称='黑水晶戒指'
local format=S.__gm_format_equip_tooltip_v311
local text=format('黑水晶戒指\n攻击元素：全属性+2\n需要等级:25',ring)
local _,count=text:gsub('攻击元素:全属性%+2','')
assert(count==1 and not text:find('攻击元素：全属性',1,true))
print('PANEL_DAMAGE_PASS old panel +2, actual +4; new panel +4; half-width colon')

local win={控件组={}}
local toggle
S.取窗口对象=function() return win end
local font={解析=function(s)return s end,取宽度=function()return 35 end,取高度=function()return 16 end}
E.__Res=function(kind) return kind==2 and font or {} end
function win:增加控件(_,name,x,y,z,w,h,label,image,style,callbacks)
 toggle=callbacks[1]().Main
 self.控件组[1]={名称=name,对象={}}
end
assert(S.__gm_sync_save_btn_v342() and toggle)
local rate=S.__gm_test_rates_v394
eq(rate('rep',1),nil)
toggle()
eq(rate('drop',30),1)
eq(rate('drop',31),nil)
eq(rate('gather',0.01),0.3)
eq(rate('gather',0.1),1)
eq(rate('quality',10000),500)
eq(rate('quality',10001),501)
eq(rate('exp',50),2500)
eq(rate('rep',0),nil)

local rep=make()
rep.U.版本选择='来世续缘'
rep.env.__gm_test_rates_v394=rate
rep.env.引擎.取随机整数=function(_,lo,hi) eq(lo,1);eq(hi,10000);return rep.chance end
rep.chance=70
local corpse=rep.kill(10,0)
eq(rep.hero.胶布香港[3],10)
rep.death(corpse,0)
eq(rep.hero.胶布香港[3],10)
rep.chance=71
rep.hero.__gm_rep_pending_v170=7
rep.kill(10,0)
eq(rep.hero.胶布香港[3],17,'existing pending reputation is paid unchanged')
rep.kill(31,0,true)
eq(rep.hero.胶布香港[3],37,'boss reward')
toggle()
rep.chance=70
rep.kill(10,0)
eq(rep.hero.胶布香港[3],38,'one point when switched off')
print('RATES_PASS drop x30; quality x20; XP x50; regular and boss reputation x10')
