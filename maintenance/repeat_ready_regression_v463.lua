local function noop() end

local function configure_cast(f)
 local h,E,S=f.h,f.E,f.S
 local function native(name) return setfenv(assert(loadfile(name..'.ljbc')),E) end
 local function split(s,sep)
  local out={}
  if not s or s=='' then return out end
  local at=1
  while true do
   local a,b=s:find(sep,at,true)
   out[#out+1]=s:sub(at,a and a-1 or nil)
   if not a then return out end
   at=b+1
  end
 end
 E.分割文本=split
 E.math=setmetatable({round=function(x) return math.floor(x+.5) end},{__index=math})
 E.核心.读配置项_内存=function(s,_,key,default)
  for line in s:gmatch('[^\r\n]+') do
   local a,b=line:match('^(.-)=(.*)$')
   if a==key then return b end
  end
  return default
 end
 E.核心.按方向矩阵转换=native('rotate')
 E.核心.取两点间方向=function() return 1 end
 E.Ae冻集.游戏素材组={}
 E.Ae冻集.自定义属性表={}
 E.Ae冻集.鼠标_地图坐标={x=13,y=10}
 E.Ae冻集.鼠标_地图格子={x=13,y=10}
 E.Ae冻集.遮罩信息={触发=false}
 E.Ae冻集.屏幕帧率=60
 E.Ae冻集.画面偏移,E.Ae冻集.屏幕宽度,E.Ae冻集.屏幕高度={x=0,y=0},800,600
 E.L常量.混合_默认=0
 E.D2D_精灵={创建=function() return {置中心点=noop} end}
 E.Sys.add=function(kind,class)
  if kind=='hero' then E.hero_class=class end
 end
 local old_get=E.Sys.get
 local requests=f.requests
 local can_target=true
 E.Sys.run=function(kind,args)
  if kind=='qs_skill_drop' and args[1]==4 then
   requests[#requests+1]=args[4]
   return true,false -- Native slot falls back to its own target search in this client.
  elseif kind=='qs_skill_drop' then return true,nil
  elseif kind=='fun' and type(args)=='function' then return true,args() end
  return true,nil
 end
 native('hero_class')()
 setmetatable(h,{__index=assert(E.hero_class)})
 h.技能信息={}
 local factory=native('skill_factory')
 for name,raw in pairs(assert(loadfile('config_raw.lua'))()) do
  local skill=factory(0,0,nil,nil,name,'魔法','',raw)
  skill.脚本={Main=noop}
  skill.起手动画,skill.目标动画={},{}
  skill.起手音效,skill.击中音效=nil,nil
  S.游戏技能组[name]=skill
  h:技能配置(name)
 end
 h.属性.mp,h.属性.maxmp,h.属性.maxhp=1000,1000,500
 h.属性.攻击速度,h.属性.攻击速度倍数=.8,10
 h.属性.模型大小,h.属性.中心Y偏移=1,0
 h.硬直,h.施法速度,h.攻击速度_计次=0,1,123
 h.所属阵营,h.方向,h.地图坐标,h.锚点x,h.锚点y='友方',1,{x=10,y=10},0,0
 h.当前状态,h.上次状态,h.本次移动速度倍数,h.动作=0,0,10,'停止'
 h.主角配置={攻击动作='物理攻击',绑定技能='普通攻击',左键动作='移动',右键动作='移动',右键步距=0}
 h.释放技能组,h.BUFF组,h.剧情表,h.击退信息,h.动作转移,h.回调脚本={},{},{},{},{},{}
 h.移动音效间隔,h.动画暂停,h.可视=0,false,false
 h.MP改变=function(_,delta) h.属性.mp=h.属性.mp+delta end
 h.HP改变=noop
 h.播放音效=noop
 local anim={停止=false,时间累积=0,全局计次=0,动画帧=0,首动作='停止',总帧数=4,可视=false,
  更新=native('animation'),反向更新=native('reverse'),重置=native('reset'),置中心点=noop,
  置翻转=noop,置混合模式=noop,动画资源={PAK信息组={},图层信息组={}}}
 for i=1,4 do anim.动画资源.PAK信息组[i]={图片=1,精灵={},帧宽=1,帧高=1} end
 local motions={}
 for _,name in ipairs({'停止','战斗准备','物理攻击'}) do
  motions[name]={帧数组={{1,2,3,4}},帧率=10,混合组={},翻转组={},锚点x=0,锚点y=0}
 end
 h.动画组={{动画=anim,动作组=motions,动画翻转=false}}
 local enemy={id=50200,所属阵营='敌方',敌方=true,是否有效=true,可视=true,屏幕可视=true,属性={hp=300,可视=true,透明度=255},
              地图格子={x=13,y=10},地图坐标={x=13,y=10},锚点x=0,锚点y=0,资源动画={}}
 S.屏幕事件组={enemy}
 h.攻击目标=enemy
 E.取两格子间距离=function(x,y,tx,ty) return math.max(math.abs(x-tx),math.abs(y-ty)) end
 E.判断是否在攻击范围=function(p,t,r)
  local d=E.取两格子间距离(p.x,p.y,t.x,t.y)
  return d<=r and d or -1
 end
 E.Sys.get=function(key,...)
  if key=='__gm_screen_objects_v154' then return can_target and S.屏幕事件组 or {} end
  if key=='__gm_visible_target_v156' then return can_target end
  return old_get(key,...)
 end
 E.Q_地图={取格子信息=function() return {} end}
 f.pump()
 f.pump()
 return function(enabled)
  can_target=enabled
  h.攻击目标=enabled and enemy or nil
  h.远程目标=nil
 end
end

local function hold_pair(f,seconds)
 f.held[112],f.held[113]=true,true
 f.pump()
 local s=f.pump(seconds)
 f.held[112],f.held[113]=nil,nil
 return s
end

do
 local old=fixture('old')
 assert(hold_pair(old,0.5).count==0)
 for _,fps in ipairs({15,30,60,100}) do
  local f=fixture('new')
  f.held[112],f.held[113]=true,true
  f.pump()
  local enough=math.ceil(fps*.5)
  local state
  for _=1,enough-1 do state=f.pump(1/fps) end
  assert(state.count==0)
  assert(f.pump(1/fps).count==2 and #f.requests==0)
 end
end
print('PASS half-second threshold for both keys, at 15/30/60/100 FPS')

do
 local before=fixture('old')
 configure_cast(before)
 assert(hold_pair(before,1).count==2)
 before.h.当前状态=3
 before.pump(.11)
 assert(before.h.下次技能=='月魂断玉' or before.h.下次技能=='大火球','native busy cast queues the spell')
 local attempts=#before.requests
 before.h.当前状态=0
 for _=1,15 do before.pump(.11) end
 assert(#before.requests==attempts and before.h.下次技能,'stale native queue blocks both repeats')
end
print('PASS old v1.462 native busy branch reproduces the skill queue blockage')

do
 local f=fixture('new')
 configure_cast(f)
 local state=hold_pair(f,.5)
 assert(state.count==2)
 for _,busy in ipairs({1,2,3,4,99}) do
  f.h.当前状态=busy
  f.pump(.11)
  assert(#f.requests==0 and not f.h.下次技能 and state.count==2)
 end
 f.h.当前状态=0
 f.h.下次技能='冰咆哮'
 f.pump(.11)
 assert(#f.requests==0 and f.h.下次技能=='冰咆哮')
 f.h.下次技能=nil
 local timing=f.h.__gm_melee_timing_v208
 local reject=true
 f.h.__gm_melee_timing_v208=function(self,mode,...)
  if reject and mode=='direct_gate' then return false end
  return timing(self,mode,...)
 end
 f.pump(.11)
 assert(#f.requests==1 and f.h.当前状态==0 and not f.h.下次技能 and not f.h.__gm_queued_skill_v155)
 reject=false
 f.pump(.11)
 local first=assert(f.h.当前技能).对象.名称
 assert(f.h.当前状态==3 and not f.h.下次技能 and f.h.技能信息[first].开始CD效果)
 -- The rest of the combat frame is outside the controlled hotkey window.
 f.pump(.4)
 assert(f.h.当前状态==3 and #f.requests==2)
 f.h.当前状态,f.h.释放技能组=0,{}
 f.pump(.11)
 local second=assert(f.h.当前技能).对象.名称
 assert(second~=first and f.h.当前状态==3 and f.h.技能信息[second].开始CD效果 and not f.h.下次技能)
end
print('PASS real 月魂断玉 / 大火球 casts start in turn and set CD; busy frames and manual queues are respected')

do
 local old=fixture('old')
 configure_cast(old)(false)
 assert(hold_pair(old,1).count==2)
 for _=1,99 do old.pump(.01) end
 local old_count=#old.requests
 assert(old_count>=9 and old_count<=10,old_count)
 local f=fixture('new')
 local set_target=configure_cast(f)
 set_target(false)
 local state=hold_pair(f,.5)
 for _=1,99 do f.pump(.01) end
 assert(state.count==2 and #f.requests>=4 and #f.requests<=6,#f.requests)
 assert(not f.h.下次技能 and f.border(f.a)>0 and f.border(f.b)>0)
 local n=#f.requests
 f.E.Q_鼠标={被占用=true,占用类型='技能'}
 for _=1,50 do f.pump(.01) end
 assert(#f.requests==n and state.count==2)
 f.E.Q_鼠标.被占用=false
 set_target(true)
 f.pump(.11)
 assert(#f.requests==n+1 and f.h.当前状态==3)
 assert(f.exits()==0)
 print('PASS targetless attempts per simulated second '..old_count..' -> '..n..'; dragging preserves both slots and casting resumes')
end
