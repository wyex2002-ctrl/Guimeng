assert(jit.arch=='x86')
if mode=='hot' then require('jit.opt').start('hotloop=1','hotexit=1') end
local function eq(a,b,label)
 assert(a==b,(label or '')..' expected '..tostring(b)..', got '..tostring(a))
end
local function fixture(disabled)
 local path='Log/guimeng_combat_latest.txt'
 os.remove(path)
 os.remove('Log/guimeng_combat.off')
 if disabled then assert(io.open('Log/guimeng_combat.off','wb')):close() end
 local S,_,_,clock,_,_,exits,E=boot('new','fallback')
 E.io=io
 for _,key in ipairs({'__gm_affix_v392','__gm_element_v392','__gm_combat_log_v474'}) do
  eq(S.script_setting[key],S[key],'database callback visibility')
  eq(S.pl_setting[key],S[key],'player callback visibility')
  E[key]=S.script_setting[key]
 end
 local function native(name)
  return setfenv(assert(loadfile(name..'.ljbc')),E)
 end
 local function at(name,registers)
  return native(name)(unpack(registers,1,149))
 end
 local U=E.Ux雌
 local hero=S.Hero
 local public=E.FXru胃啪
 hero.id,hero.属性.hp,hero.属性.maxhp=0,500,500
 public.HP=480
 setmetatable(public,{__index=function(_,key) error('invalid public hero field '..key) end})
 hero.BUFF组={}
 local function actor(id,name)
  return {id=id,名称=name,HP=500,可视=true,跳跃信息={},控制托管=true,BUFF组={},剩余掉血值=0,
          事件回调=function() end,
          属性={hp=500,maxhp=500,最小防御=26,最大防御=26,最小魔防=4,最大魔防=4,
                伤害减免=50,抵抗暴击=20,抵抗几率=100,击中回蓝=0,击中回血=8,暴击几率=10,暴击伤害=0}}
 end
 local merc=actor(17,'佣兵')
 merc.属性.当前生命值,merc.属性.最大生命值=480,500
 merc.HP=480
 U.佣兵对象=merc
 local mob=actor(50120,'蝎子')
 local target_mob=actor(50121,'骷髅')
 for k,v in pairs(merc.属性) do hero.属性[k]=v end
 hero.BUFF组[1]={取标识=function() return '魔法盾' end,取属性表=function() return {伤害减免=40} end}
 E.Ae冻集={}
 E.math=setmetatable({round=function(x) return math.floor(x+0.5) end},{__index=math})
 U.胚子考虑=function() return {行会选中={}} end
 U.主角MAXHP,U.主角击中回血,U.主角击中回蓝=500,8,0
 U.主角暴击几率,U.主角暴击伤害=10,0
 U.窗口相关={
  加血加蓝=function(n,kind) if kind then public.HP=math.min(500,public.HP+n) end end,
  佣兵窗口=function(action,kind,n) if action=='恢复' and kind==0 then merc.HP=math.min(500,merc.HP+n) end end,
  佣兵修炼=function() end,
 }
 local by_id={[0]=hero,[17]=merc,[50120]=mob,[50121]=target_mob}
 E.Gly独.事件对象=function(id) return by_id[id] end
 local rolled,rng_calls=100,0
 E.Gly独.取随机数=function() rng_calls=rng_calls+1; return rolled end
 local log,tick=S.__gm_combat_log_v474,S.__gm_combat_log_tick_v474
 tick()
 local receive_hero,receive_event=native('receive_hero'),native('receive_event')
 local function apply(skill,target,source,amount,crit)
  target.属性.hp=500
  local receive=target==hero and receive_hero or receive_event
  log('apply_hit',receive,skill,target,source,amount,crit,0,0)
  return 500-target.属性.hp
 end
 local function context(side,target,kind,delta,boost)
  local c=S.__gm_element_v392('out',side,nil,target,{伤害方式=kind})
  c.delta,c.log_key,c.log_points=delta,'攻冰元素',delta
  c.factor=boost or 1
  return c
 end
 local function monster_attack(skill,target,expected,pierce,crit,factor)
  log('start',mob,target,skill)
  local attr={真伤几率=30,暴击几率=crit and 60 or 0,暴击伤害=0,击中回血=0}
  local ctx=context(nil,target,'破坏',24)
  rolled=crit and 1 or 100
  local result=at('monster_script',{target.id,skill,1,{显示名='物理'},
      attr,0,110,[10]=ctx,[11]=40,[12]=20,[16]=30,[17]=factor or 0.5,[18]=100,
      [21]={行会选中={}},[22]=pierce and 1 or 100})
  eq(result[1],expected,skill)
  eq(result[2],crit and 1 or pierce and 2 or 0,skill..' hit flag')
  eq(apply(skill,target,mob,result[1],crit),expected,skill..' HP')
 end
 monster_attack('怪打主角',hero,33)
 monster_attack('怪物破防',hero,63,true)
 monster_attack('怪物暴击',hero,50,false,true)
 monster_attack('怪物破防暴击',hero,95,true,true)
 monster_attack('怪打佣兵',merc,33)
 monster_attack('怪物互打',target_mob,33)
 monster_attack('完全减免',hero,0,false,false,0)

 local function player_attack(side,skill,target,base,delta,defense,want,crit,legacy,kind)
  local source=side=='hero' and hero or merc
  log('start',source,target,skill)
  local default_kind=kind or '破坏'
  local config={施放位置='目标',伤害方式=default_kind}
  local ctx=context(side,target,default_kind,delta)
  rolled=crit and 1 or 100
  local regs={target.id,skill,1,target,{行会选中={}},
              {佣兵={技能={}}},config,0,[15]=base,[18]=0,[20]=defense,[21]=ctx}
  local function execute()
   local result=at(side..'_script',regs)
   eq(result[1],want,skill)
   return apply(skill,target,source,result[1],crit)
  end
  if legacy then
   local result
   at('periodic_skill',{[9]=function() result=execute() end})
   return result
  end
  return execute()
 end
 mob.属性.伤害减免=50
 eq(player_attack('hero','主角普通',mob,110,24,30,33),41,'ordinary +8 true damage')
 eq(public.HP,488,'actual lifesteal heal')
 eq(player_attack('merc','佣兵暴击',mob,110,24,30,42,true),52,'critical +10 true damage')
 eq(merc.HP,490,'actual merc lifesteal heal')
 eq(player_attack('hero','主伤害压为零',mob,42,0,30,0),8,'preserve on-hit even when reordered damage is zero')
 eq(public.HP,496,'zero main damage still leeches')
 eq(player_attack('hero','魔法一路',mob,110,24,30,37,false,false,'自然'),45,'single magic channel')
 eq(player_attack('hero','绑定状态伤害',mob,110,24,30,50,false,true),58,'existing bound status damage')
 eq(player_attack('hero','退出状态后普通',mob,110,24,30,33),41,'periodic marker cleared')

 local attack_stats={物理伤害=110,魔法伤害=24}
 local defense_stats={物理防御=30,魔法防御=4,伤害减免=50}
 local function native_hit(name,source,target,scale,pick,expect)
  log('start',source,target,name)
  local result=at(pick,{source,target,name,scale,[14]=attack_stats,[15]=defense_stats,
      [22]=pick=='native_normal' and 110 or attack_stats,[23]=24,[24]=defense_stats,[26]=30,[27]=4})
  eq(result,expect,name)
  eq(apply(name,target,source,result,false),expect,name..' HP')
 end
 native_hit('原生英雄',hero,mob,1,'native_hero',33)
 native_hit('原生范围',mob,hero,0.8,'native_event',20)
 merc.属性.属性集={伤害减免=10}
 merc.属性.附加_伤害减免=40
 merc.属性.伤害减免=0
 native_hit('无技能原生',mob,merc,1,'native_normal',33)
 local periodic=native('periodic_hp_loss')
 assert(debug.setupvalue(periodic,1,{状态={标识='中毒'},作用对象=hero,来源对象=mob}))
 hero.属性.hp=500
 periodic(receive_hero,hero,mob,24,false,0,0,'状态')
 eq(hero.属性.hp,476,'direct periodic unchanged')
 clock(2); tick()
 eq(exits(),0)
 if disabled then
  eq(io.open(path,'rb'),nil,'combat log opt-out leaves mechanics active')
  return
 end
 local text=read_file(path)
 local function find(tag,fragment)
  for l in text:gmatch('[^\n]+') do
   if l:find('技能='..tag..'  结果=',1,true) then
    assert(l:find(fragment,1,true),fragment..' missing from '..l)
    return
   end
  end
  error(tag)
 end
 find('怪打主角','减伤前基础=110  百分比减伤率=50  基础减伤后=55  附伤减伤后=12')
 find('怪打主角','防御扣减参数=30  魔防扣减参数=4')
 find('怪物互打','送入结算=33  实际扣血=33')
 find('怪打主角','魔法盾减免百分比=40  护盾吸收=53  送入结算=33  实际扣血=33')
 find('怪物破防','防御扣减参数=0  魔防扣减参数=4  破防=已触发')
 find('怪物暴击','暴击前=33  暴击倍率百分比=150  暴击固定加伤=0  暴击后=50')
 find('怪物暴击','送入结算=50  实际扣血=50')
 find('佣兵暴击','暴击倍率百分比=125')
 find('原生英雄','百分比减伤率=50')
 find('绑定状态伤害','护盾吸收')
end

fixture(false)
fixture(true)
print('DAMAGE_ORDER_PASS',mode,'hero, merc, monsters, pierce, original crits, native, poison, status skills, lifesteal, two channels and log opt-out')
