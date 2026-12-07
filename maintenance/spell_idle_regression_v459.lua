if mode=='hot' then require('jit.opt').start('hotloop=1','hotexit=1') end
local skills=assert(loadfile('config.lua'))()
local function noop() end

local function scene(version, name)
 local env=setmetatable({dt=1/60, Ae冻集={游戏暂停=false}, Sys={run=noop}},{__index=_G})
 local function native(key) return setfenv(assert(loadfile(key..'.ljbc')),env) end
 local update,reverse,reset=native('anim'),native('reverse'),native('reset')
 local images={}
 for i=1,4 do images[i]={图片=1,精灵={},帧宽=1,帧高=1} end
 local function part()
  local anim={停止=false,时间累积=0,全局计次=0,动画帧=0,首动作='停止',总帧数=4,可视=true,
   更新=update,反向更新=reverse,重置=reset,置中心点=noop,置翻转=noop,置混合模式=noop,
   动画资源={PAK信息组=images,图层信息组={}}}
  local actions={}
  for _,pose in ipairs({'物理攻击','战斗准备','停止','受伤','移动','死亡'}) do
   actions[pose]={帧数组={{1,2,3,4}},帧率=10,混合组={},翻转组={},锚点x=0,锚点y=0}
  end
  return {动画=anim,动作组=actions,动画翻转=false}
 end
 local config=assert(skills[name])
 local hero={属性={hp=100,mp=99,攻击速度=.8,攻击速度倍数=10},当前技能={对象=config,开始CD效果=true},
  当前状态=0,上次状态=0,动作='停止',动画暂停=false,本次攻击动作=config.施法动作,
  本次动作反向=false,本次动作残影=false,本次移动速度倍数=10,施法速度=1,
  方向=1,抵达目标点=true,动作转移={},键盘移动=false,动态帧组={},动画组={part(),part()},
  可视=false,释放技能组={},击退信息={},攻击速度_计次=123,回调脚本={},
  移动音效间隔=0,移动音效计次=0,__gm_melee_timing_v208=native('helper_'..version),
  改变动作=native('change'),动作更新=native('motion'),PAK动画重置=native('pak_reset'),
  本次动作结束=native('finished'),状态更新=native('state'),连招判定=native('combo')}
 return hero,env
end

local function trigger(h,melee)
 h.攻击速度_计次=123
 if melee then
  h.本次攻击动作='物理攻击'
  h:__gm_melee_timing_v208('instance',{技能信息=h.当前技能,起手动画延迟=.2,
   命中动画延迟=.5,伤害发生延迟=.7,伤害进度={.7}})
 end
 h:改变动作(3)
 local n=0
 while not h:本次动作结束(h.僵直效果 and 0 or -1) do
  n=n+1
  assert(n<100)
  h:__gm_melee_timing_v208('tick',1/60)
  h:动作更新()
 end
 h:状态更新()
 assert(h.当前状态==99 and h.动画暂停 and h.攻击速度_计次==0,
        'the native completion handler preserves the recovery state: '..h.当前状态..' '..tostring(h.动画暂停)..' '..h.攻击速度_计次)
 return n
end

for _,name in ipairs({'火球术','雷电术','冰咆哮','灵魂火符'}) do
 local old,new=scene('old',name),scene('new',name)
 assert(trigger(old)==trigger(new),'cast animation timing before recovery did not change')
 local last=old.动画组[1].动画.动画帧
 local seen={}
 for _=1,30 do
  old:动作更新()
  new:动作更新()
  seen[new.动画组[1].动画.动画帧]=true
  assert(new.动画组[1].动画.动画帧==new.动画组[2].动画.动画帧)
 end
 local count=0
 for _ in pairs(seen) do count=count+1 end
 assert(old.动画暂停 and old.动画组[1].动画.动画帧==last)
 assert(not new.动画暂停 and count>2 and new.动作=='战斗准备')
 assert(old.当前状态==new.当前状态 and new.当前状态==99)
 assert(old.攻击速度_计次==new.攻击速度_计次 and old.属性.mp==new.属性.mp)
 assert(new.当前技能.开始CD效果 and new.__gm_melee_state_v208==nil)
 assert(new:__gm_melee_timing_v208('gate') and new:__gm_melee_timing_v208('direct_gate'))
 local recovery_steps=0
 while old.当前状态==99 do
  recovery_steps=recovery_steps+1
  assert(recovery_steps<70)
  old.攻击速度_计次=recovery_steps/60
  new.攻击速度_计次=recovery_steps/60
  old:状态更新()
  new:状态更新()
  assert(old.当前状态==new.当前状态)
  old:动作更新()
  new:动作更新()
 end
 assert(old.当前状态==0 and new.当前状态==0)
end
print('PASS old freeze reproduced; four offensive skills resume synchronized idle frames without changing recovery')

for _,case in ipairs({'released','pause','script','dead','knockback','missing','idle','unrelated','friendly','no_skill'}) do
 local h,e=scene('new',case=='friendly' and '治愈术' or '火球术')
 trigger(h)
 if case=='released' then h.释放技能组[1]={}
 elseif case=='pause' then e.Ae冻集.游戏暂停=true
 elseif case=='script' then h.播放动作=true
 elseif case=='dead' then h.属性.hp=0
 elseif case=='knockback' then h.击退信息.击退中=true
 elseif case=='missing' or case=='idle' then
  h.动画组[2].动作组.战斗准备.帧数组[1]={1}
  if case=='missing' then h.动画组[2].动作组.停止=nil end
 elseif case=='unrelated' then h.动作='受伤'
 elseif case=='no_skill' then h.当前技能=nil end
 h:动作更新()
 if case=='idle' then
  assert(not h.动画暂停 and h.动作=='停止')
 else
  assert(h.动画暂停,case)
 end
 if case=='released' then
  h.释放技能组[1]=nil
  h:动作更新()
  assert(not h.动画暂停 and h.当前状态==99)
 end
end
print('PASS pending spell, friendly cast, pause, script, death, knockback and incomplete animation guards')

do
 local old,new=scene('old','普通攻击'),scene('new','普通攻击')
 assert(trigger(old,true)==trigger(new,true))
 for i=1,30 do
  old:__gm_melee_timing_v208('tick',1/60)
  new:__gm_melee_timing_v208('tick',1/60)
  old:动作更新()
  new:动作更新()
  assert(old.动画暂停==new.动画暂停 and old.动作==new.动作)
  assert(old.动画组[1].动画.动画帧==new.动画组[1].动画.动画帧)
  assert(old:__gm_melee_timing_v208('direct_gate')==new:__gm_melee_timing_v208('direct_gate'))
 end
 assert(old.动作=='战斗准备' and not old.动画暂停)
end
local repeated=scene('new','火球术')
for _=1,200 do
 trigger(repeated)
 repeated:动作更新()
 assert(repeated.当前状态==99 and not repeated.动画暂停)
end
print('PASS existing melee animation and timing unchanged; 200 repeated spell recoveries')
