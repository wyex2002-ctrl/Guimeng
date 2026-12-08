assert(jit.arch=='x86')
if mode=='hot' then require('jit.opt').start('hotloop=1','hotexit=1') end

local function eq(a,b,label)
 assert(a==b,(label or '')..' expected '..tostring(b)..', got '..tostring(a))
end

local function fixture(label,disabled)
 local S,_,_,clock,_,_,exits,E=boot(label,'fallback')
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
 local log,tick=S.__gm_combat_log_v474,S.__gm_combat_log_tick_v474
 tick()
 local function native(name)
  return setfenv(assert(loadfile(name..'.ljbc')),E)
 end
 native(label..'-luck')(S,E)
 local U=E.Ux雌
 local hero=S.Hero
 hero.id=0
 local merc={id=23,HP=500,属性={
  hp=500,maxhp=500,最小伤害=0,最大伤害=0,百分伤害=0,幸运=0,击中回血=0,
  击中回蓝=0,真伤几率=0,暴击几率=0,暴击伤害=0}}
 U.佣兵对象=merc
 U.胚子考虑=function() return {} end
 U.主角百分伤害=0
 U.主角最小伤害,U.主角最大伤害=0,0
 U.主角击中回血,U.主角击中回蓝=0,0
 U.主角暴击几率,U.主角暴击伤害=0,0
 U.主角真伤几率=0
 U.窗口相关={加血加蓝=function() end,佣兵修炼=function() end}
 E.物品格子15={}
 E.Ae冻集={}
 local hero_proxy=E.FXru胃啪
 hero_proxy.属性={幸运=0}
 setmetatable(hero_proxy,{__index=function(_,key) error('unexpected hero proxy field '..key) end})
 local scripts={hero=native(label..'-hero'),merc=native(label..'-merc')}
 local receive=native('receive')
 local target={id=50019,名称='蝎子',可视=true,控制托管=true,跳跃信息={},BUFF组={},剩余掉血值=0,
               属性={hp=600,maxhp=600,伤害减免=0,抵抗真伤=58,抵抗暴击=20,抵抗几率=100}}
 target.事件回调=function() end
 local draws={}
 local attack_roll,luck_roll,config
 E.Gly独.取出技能信息=function() return config end
 E.Gly独.取随机数=function(lo,hi)
  draws[#draws+1]=lo..':'..hi
  if #draws==1 then return attack_roll end
  return hi
 end
 E.引擎.取随机小数=function(_,lo,hi)
  draws[#draws+1]='luck='..lo..':'..hi
  return luck_roll
 end
 local results={}
 local function attack(case)
  local side,tag=case.side,case.name
  local actor=side=='hero' and hero or merc
  U.主角百分伤害,merc.属性.百分伤害=case.percent or 0,case.percent or 0
  U.主角最小伤害,U.主角最大伤害=case.offset or 0,case.offset or 0
  merc.属性.最小伤害,merc.属性.最大伤害=U.主角最小伤害,U.主角最大伤害
  target.属性.hp=600
  draws={}
  attack_roll,luck_roll=case.roll,case.luck and 0 or 0.99
  config={施放位置='目标',伤害方式=case.kind or '破坏',加成比例=case.scale,
          幸运属性=10,最小伤害=case.flat,最大伤害=case.flat}
  log('start',actor,target,tag)
  local ctx=S.__gm_element_v392('out',side,nil,target,config,target.id)
  ctx.delta,ctx.log_key,ctx.log_points=19,'攻冰元素',19
  config.元素=ctx
  local out=scripts[side](unpack({target.id,tag,case.factor or 1,target,
        {行会选中=case.guild or {}},{佣兵={技能={}}},config,0,20,119,[19]=0,[20]=0,[21]=ctx},1,125))
  assert(type(out)=='table',tag)
  eq(out[1],case.damage,tag)
  log('apply_hit',receive,tag,target,actor,out[1],false,0,0)
  eq(target.属性.hp,600-case.damage,tag..' actual HP')
  results[#results+1]=table.concat(draws,',')..'='..out[1]
 end
 attack{side='hero',name='烈火剑法',scale=2.6,roll=55,luck=true,damage=328}
 attack{side='hero',name='上限未触发',scale=2.6,roll=119,damage=328}
 attack{side='hero',name='装备与百分伤害',scale=2,roll=90,offset=10,flat=5,percent=10,damage=223}
 attack{side='hero',name='行会增伤',scale=2,roll=80,flat=1,guild={醉意长存=1},damage=189}
 attack{side='hero',name='自然伤害',kind='自然',scale=2,roll=65,flat=10,factor=0.5,damage=94}
 attack{side='merc',name='盛开',scale=1.5,roll=80,flat=6,percent=10,damage=158}
 attack{side='merc',name='佣兵幸运',scale=2,roll=20,luck=true,damage=257}
 clock(2); tick()
 eq(exits(),0)
 if disabled then
  eq(io.open(path,'rb'),nil,'logging opt-out')
  return table.concat(results,';')
 end
 return table.concat(results,';'),read_file(path)
end

local old,old_log=fixture('old',false)
local new,new_log=fixture('new',false)
eq(old,new,'same damage and random calls')
eq(fixture('new',true),new,'log opt-out keeps damage and random calls')
local function line(text,tag)
 for l in text:gmatch('[^\n]+') do
  if l:find('技能='..tag..'  结果=',1,true) then return l end
 end
 error('missing damage row: '..tag)
end
local function has(text,fragment)
 assert(text:find(fragment,1,true),fragment..' missing from '..text)
end
assert(not old_log:find('本次抽值',1,true))
local fire=line(new_log,'烈火剑法')
has(fire,'攻击属性=破坏  面板下限=20  面板上限=119  抽值下限=20  抽值上限=119')
has(fire,'本次抽值=55  幸运=触发  实际采用值=119')
has(fire,'技能倍率=2.6  命中伤害系数=1  倍率后基值=309.4  技能固定伤害=0  百分增伤量=0  额外增伤合计=0  防御前=309.4')
has(fire,'送入结算=328  实际扣血=328')
has(line(new_log,'上限未触发'),'本次抽值=119  幸运=未触发  实际采用值=119')
local equipment=line(new_log,'装备与百分伤害')
has(equipment,'面板下限=20  面板上限=119  抽值下限=30  抽值上限=129')
has(equipment,'倍率后基值=180  技能固定伤害=5  百分增伤量=19  额外增伤合计=24  防御前=204')
has(line(new_log,'行会增伤'),'倍率后基值=160  技能固定伤害=1  百分增伤量=0  额外增伤合计=10  防御前=170')
has(line(new_log,'自然伤害'),'攻击属性=自然')
has(line(new_log,'自然伤害'),'技能倍率=2  命中伤害系数=0.5  倍率后基值=65')
has(line(new_log,'盛开'),'倍率后基值=120  技能固定伤害=6  百分增伤量=13  额外增伤合计=19  防御前=139')
has(line(new_log,'佣兵幸运'),'本次抽值=20  幸运=触发  实际采用值=119')
print('ATTACK_TRACE_PASS',mode,'hero/merc real rolls, luck branch, bonus breakdown, natural damage, HP and RNG parity, logging off')
