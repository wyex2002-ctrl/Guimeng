local function eq(actual,expected,label)
 assert(actual==expected,label..': '..tostring(actual)..' ~= '..tostring(expected))
end

local function fixture(version,disabled)
 local path='Log/guimeng_combat_latest.txt'
 os.remove(path)
 os.remove('Log/guimeng_combat.off')
 if disabled then assert(io.open('Log/guimeng_combat.off','wb')):close() end
 local S,_,_,clock,_,_,exits,E=boot(version,'fallback')
 E.io=io
 for _,key in ipairs({'__gm_affix_v392','__gm_element_v392','__gm_combat_log_v474'}) do
  eq(S.script_setting[key],S[key],'database callback visibility')
  eq(S.pl_setting[key],S[key],'player callback visibility')
  E[key]=S[key]
 end
 local function native(name)
  return setfenv(assert(loadfile(name..'.ljbc')),E)
 end
 local damage=native(version..'-damage')
 local receive=native('receive')
 local U,G,hero,public=E.Ux雌,E.Gly独,S.Hero,E.FXru胃啪
 local plain={显示名='普通攻击',施放位置='自身',伤害方式='破坏'}
 local far_skill={显示名='刺杀剑术',施放位置='自身',伤害方式='破防',加成比例=0.8}
 local skills={普通攻击=plain,刺杀剑术=far_skill}
 local shift=false
 E.L常量={键_SHIFT=16}
 E.引擎.取按键事件=function(_,key) eq(key,16,'native Shift key');return shift end
 hero.所属阵营='友方'
 U.主角MAXHP,U.主角准确几率,U.主角百分伤害=500,100,20
 U.主角最小伤害,U.主角最大伤害,U.主角击中回蓝=0,0,0
 U.主角真伤几率,U.主角暴击伤害=0,0
 U.啾啾啵啵=function() return {技能={刺杀剑术={0}}} end
 U.大堵塞就=function() return {刺杀剑术={far_skill}} end
 U.胚子考虑=function() return {行会选中={}} end
 U.窗口相关={加血加蓝=function(n,kind) if kind then public.HP=public.HP+n end end}
 E.物品格子12,E.物品格子15,E.物品格子18={},{},{道具={}}
 E.Ae冻集={}
 E.__gm_stat_v162=function(_,_,attrs,key) return attrs[key] end
 E.__gm_hit_factor_v260=function() return 1 end
 E.__gm_luck_pair_v244=function() return 83,0,83,false end
 public.属性={幸运=0}
 G.取出技能信息=function(name) return assert(skills[name],name) end
 hero.回调脚本={发生伤害=damage}
 hero.发生伤害=native('attack')
 hero.EXP增加=function() end
 E.Sys={get=function(key,name) if key=='skill' then return skills[name] end end,
        run=function(key,fn,args) eq(key,'fun','script bridge');return true,fn(unpack(args)) end}
 local targets={}
 local rng,miss,critical,casts,order
 G.事件对象=function(id) return targets[id] end
 G.取随机数=function(lo,hi)
  rng=rng+1
  if rng==1 then return miss and 100 or 1 end
  return critical and 1 or hi
 end
 local function target(id,name,distance,opts)
  local shield={取标识=function() return '魔法盾' end,取属性表=function() return {伤害减免=40} end,
                解除判断=function() end}
  local attrs={hp=opts.hp or 600,maxhp=600,经验值=23,经验倍数=1,最小防御=20,最大防御=20,最小魔防=9,最大魔防=9,
     伤害减免=opts.reduction or 0,抵抗真伤=90,抵抗暴击=20,抵抗几率=100,
     敏捷几率=opts.miss and 1000 or 0,防冰元素=opts.resist or 0}
  local t={id=id,名称=name,可视=true,控制托管=true,跳跃信息={},剩余掉血值=0,
     属性=attrs,BUFF组=opts.shield and {shield} or {},地图格子={x=10+distance,y=10},所属阵营='敌方'}
  t.HP=attrs.hp
  t.死亡=function() t.dead=true end
  t.事件回调=function() if opts.immune then return nil,true end end
  t.被击中=function(...)
   casts[id]=(casts[id] or 0)+1
   return receive(...)
  end
  targets[id]=t
  return t
 end
 local normal_attack=hero.发生伤害
 hero.发生伤害=function(self,t,skill,...)
  order[#order+1]=t.id
  rng,miss=0,t.属性.敏捷几率>0
  return normal_attack(self,t,skill,...)
 end
 local tick=S.__gm_combat_log_tick_v474
 tick()
 local function strike(name,opts)
  local near=target(50001,name..'近',1,opts.near or {})
  local far=target(50002,name..'远',2,opts.far or {})
  local hits={}
  if opts.far and not opts.moved then hits[#hits+1]={far,100} end
  if opts.near then hits[#hits+1]={near,100} end
  local info={对象={名称=opts.skill or '刺杀剑术',类型=0}}
  local instance={施法者=hero,技能信息=info}
  if trace and version=='new' then
   S.屏幕事件组={near,far}
   shift=opts.shift or false
   S.__gm_combat_log_v474('cast_hero',hero,info.对象.名称,info,0,0)
   instance=native('factory')(info,hero,opts.locked and far or nil)
   eq(instance.__gm_cisha_target_v139,opts.locked and far or nil,'native saved target')
   shift=not shift
  end
  instance.命中目标组,instance.伤害进度=hits,{1}
  if opts.moved then
   far.地图格子.x=10+opts.moved
   local retain=native('retain')
   assert(debug.setupvalue(retain,1,instance))
   retain(nil,'敌方')
   eq(#instance.命中目标组,(opts.near and 1 or 0)+(opts.locked and 1 or 0),name..' native target retention')
  end
  public.HP=400
  U.主角击中回血=opts.leech or 0
  critical=opts.crit
  U.主角暴击几率=critical and 100 or 0
  casts,order={},{}
  local swing=native(version..'-swing')
  assert(debug.setupvalue(swing,1,instance))
  swing()
  eq(instance.伤害产生_已结束,true,name..' completion')
  eq(casts[near.id],opts.near and 1 or nil,name..' near receiver calls')
  eq(casts[far.id],opts.far and (not opts.moved or opts.locked) and 1 or nil,name..' far receiver calls')
  if version=='new' and opts.near and opts.far then eq(order[1],near.id,name..' near priority') end
  return near.HP-math.max(0,near.属性.hp),far.HP-math.max(0,far.属性.hp),public.HP-400
 end
 return strike,function()
  clock(2);tick()
  eq(exits(),0,'runtime exits')
  if disabled then
   eq(io.open(path,'rb'),nil,'logging disabled')
  else
   return read_file(path)
  end
 end
end

local old=fixture('old',false)
local near_damage=old('基线',{near={reduction=70,shield=true,resist=10}})
assert(near_damage>0 and near_damage<83)
local function verify(disabled)
 local strike,flush=fixture('new',disabled)
 local function check(name,opts,near_want,far_want,heal_want)
  local near,far,heal=strike(name,opts)
  eq(near,near_want,name..' near HP')
  eq(far,far_want,name..' far HP')
  eq(heal,heal_want,name..' healed')
 end
 check('两格',{near={reduction=70,shield=true,resist=10},far={reduction=100,shield=true,resist=10},leech=8},near_damage+8,66,8)
 check('远格暴击',{far={reduction=100,shield=true,resist=-15},crit=true,leech=8},0,93,10)
 check('近格未中',{near={miss=true},far={resist=-15},leech=8},0,74,8)
 check('远格未中',{far={miss=true,reduction=100},leech=8},0,0,0)
 check('近格过杀',{near={hp=1},far={},leech=8},1,66,0)
 check('近格免疫',{near={immune=true},far={},leech=8},0,74,8)
 check('远格过杀',{far={hp=69},leech=8},0,69,3)
 if trace then
  check('锁定移出',{far={reduction=100,shield=true,resist=-15},locked=true,moved=4,shift=true,crit=true,leech=8},0,93,10)
  check('近格与移出',{near={reduction=70,shield=true,resist=10},far={reduction=100},locked=true,moved=3,leech=8},near_damage+8,66,8)
  check('未锁定移出',{far={},moved=4,leech=8},0,0,0)
 end
 local log=flush()
 if not log then return end
 local function row(name,kind)
  for line in log:gmatch('[^\n]+') do
   if line:find('  '..kind..'  ',1,true) and line:find('目标='..name..'#',1,true) then return line end
  end
 end
 local function has(text,fragment) assert(text and text:find(fragment,1,true),fragment..' missing from '..tostring(text)) end
 has(row('两格近','伤害'),'刺杀格位=1  伤害类型=普通结算')
 local far=row('两格远','伤害')
 has(far,'刺杀格位=2  伤害类型=真实伤害  真伤=66')
 has(far,'技能倍率=0.8')
 assert(not far:find('本次元素附伤',1,true) and not far:find('魔法盾减免百分比',1,true))
 has(row('两格近','吸血'),'刺杀格位=1')
 eq(row('两格远','吸血'),nil,'single leech row')
 has(row('远格暴击远','伤害'),'真伤=83')
 has(row('远格暴击远','吸血'),'吸血伤害=10  实际扣血=10  实际回血=10')
 has(row('远格未中远','伤害'),'结果=未命中  刺杀格位=2')
 if trace then
  has(far,'出手Shift=未按  出手格距=2  命中格距=2')
  has(row('两格近','伤害'),'出手格距=1  命中格距=1')
  has(row('锁定移出远','伤害'),'真伤=83  出手Shift=按住  出手格距=2  命中格距=4  锁定目标移出两格=是')
  has(row('锁定移出远','吸血'),'吸血伤害=10  实际扣血=10  实际回血=10')
  has(row('近格与移出远','伤害'),'真伤=66  出手Shift=未按  出手格距=2  命中格距=3  锁定目标移出两格=是')
  eq(row('近格与移出远','吸血'),nil,'near hit retains leech priority')
  assert(log:match('施法[^\n]+出手Shift=按住'))
 end
end

verify(false)
verify(true)
print(trace and 'CISHA_V491_PASS' or 'CISHA_V490_PASS',mode,
      trace and 'native release, Shift snapshot, cast and hit distances, retained target, near leech priority, logs off'
            or 'native two-cell order, true damage, misses, critical, immunity, capped leech, logs off')
