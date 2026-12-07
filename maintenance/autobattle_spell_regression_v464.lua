local function scene()
 local f=fixture('new')
 configure_cast(f)
 local h,E,S=f.h,f.E,f.S
 f.ab=assert(S.__gm_autobattle_v439)
 f.st=f.ab.get_state()
 f.enemy=S.屏幕事件组[1]
 f.enemy.原始格子={x=13,y=10}
 h.属性.攻击距离=1
 h.移动步幅={x=0,y=0}
 h.动态帧组,h.移动音效计次={},0
 S.控制对象=h
 E.Ux雌.地图名称='测试地图'
 E.Ux雌.胚子考虑=function() return {} end
 E.Ae冻集.遮罩信息.启动=false
 E.Q_提示框={可视=false}
 E.Q_地图.取格子信息=function() return 0 end
 return f
end

local function arm(f)
 assert(hold_pair(f,.5).count==2)
 f.pump()
 assert(f.border(f.a)>0 and f.border(f.b)>0 and #f.requests==0)
end

local function ready(f)
 f.h.当前状态,f.h.释放技能组=0,{}
end

local function cast_name(f,enemy)
 assert(f.h.当前状态==3 and not f.h.下次技能 and f.h.远程目标==enemy)
 local name=assert(f.h.当前技能).对象.名称
 assert(f.h.技能信息[name].开始CD效果)
 return name
end

do
 local f=scene()
 local h,ab=f.h,f.ab
 assert(ab.set_mode(1,true)==1)
 arm(f)
 assert(ab.tick(1000))
 local first=cast_name(f,f.enemy)
 h.释放技能组={} -- The simulated world has already received the projectile.
 local second
 for i=1,180 do
  if h.当前状态==99 then h.攻击速度_计次=h.攻击速度_计次+1/60 end
  f.pump(1/60)
  h:动作更新()
  h:状态更新()
  ab.tick(1000+i*17)
  if h.当前状态==3 and h.当前技能.对象.名称~=first then
   second=cast_name(f,f.enemy)
   break
  end
 end
 assert(second and not h.自动寻路)
 ready(f)
 for t=4200,7500,100 do
  f.pump(.1)
  assert(ab.tick(t) and f.st.target==f.enemy and not f.st.blacklist[f.enemy])
  assert(h.当前状态==0 and not h.自动寻路 and #f.requests==0)
 end
 h.技能信息[first].开始CD效果=false
 f.pump(.11)
 assert(ab.tick(7600) and cast_name(f,f.enemy)==first)
end
print('PASS normal auto-battle alternates both real spells and waits in range when both cool down')

do
 local f=scene()
 local h,E,ab=f.h,f.E,f.ab
 h.宠物挪位置=noop
 h.左键速度,h.右键速度,h.本次移动速度倍数=100,200,13
 h.属性.移动速度=1
 h.主角配置.左键步距,h.主角配置.右键步距=1,2
 h.主角配置.左键动作,h.主角配置.右键动作='移动','跑动'
 h.目标格子,h.地图坐标,h.目标坐标={},{x=1000,y=1000},{}
 h.幻影dt,h.幻影组=0,{}
 E.Q_方向={右下=1}
 E.核心.取两点间角度=function() return 0 end
 E.核心.取移动步幅=function() return 1,1 end
 E.核心.取两点间距离=function(x,y,a,b) return math.abs(x-a)+math.abs(y-b) end
 E.Q_地图.八方向是否可移动检测=function() return true end
 E.Q_地图.逻辑格子到坐标=function(x,y) return x*100,y*100 end
 E.Q_地图.坐标到逻辑格子=function(x,y) return x/100,y/100 end
 E.Q_地图.置格子信息,E.Q_地图.取位置触发事件=noop,noop
 local paths=0
 function E.Q_地图.取回路径(x,y,tx,ty)
  paths=paths+1
  local result={}
  for offset=1,tx-x do result[#result+1]={x=x+offset,y=y+offset} end
  assert(y+(tx-x)==ty)
  return result
 end
 local move=setfenv(assert(loadfile('movement.ljbc')),E)
 local skills=h.技能信息
 local reach=math.max(skills['月魂断玉'].对象.施法距离,skills['大火球'].对象.施法距离)
 local end_tile=14
 f.enemy.地图格子={x=end_tile+reach,y=end_tile+reach}
 f.enemy.地图坐标={x=(end_tile+reach)*100,y=(end_tile+reach)*100}
 assert(ab.set_mode(1,true)==1)
 arm(f)
 f.pump(1/60)
 assert(ab.tick(1000) and h.自动寻路 and paths==1 and h.键盘动作=='跑动')
 for i=1,180 do
  f.pump(1/60)
  if h.当前状态==1 or h.当前状态==2 then move(h) end
  ab.tick(1000+i*17)
  if h.当前状态==3 then break end
 end
 cast_name(f,f.enemy)
 assert(h.地图格子.x==end_tile and h.地图格子.y==end_tile and h.抵达目标点 and not h.自动寻路)
end
print('PASS native running finishes at the first spell-range tile and native casting stops the route')

local function enemy_like(f,x,y,boss)
 local obj={}
 for k,v in pairs(f.enemy) do obj[k]=v end
 obj.id=x*100+y
 obj.地图格子,obj.地图坐标,obj.原始格子={x=x,y=y},{x=x,y=y},{x=x,y=y}
 obj.属性={hp=300,可视=true,透明度=255,附加=boss and {BOSS=1} or {}}
 return obj
end

do
 local f=scene()
 local h,ab=f.h,f.ab
 local close,boss,far=enemy_like(f,12,10),enemy_like(f,13,10,true),enemy_like(f,38,10)
 f.S.屏幕事件组={close,boss,far}
 assert(ab.set_mode(1,true)==1)
 arm(f)
 assert(ab.set_mode(2,true)==2 and f.pump().count==2)
 assert(ab.tick(1000) and f.st.target==boss)
 local first=cast_name(f,boss)
 boss.属性.hp=0
 h.地图格子.x,h.地图坐标.x=11,11
 ready(f)
 f.pump(.11)
 assert(ab.tick(1110) and f.st.guard.x==13 and f.st.target==close and cast_name(f,close)~=first)
 close.属性.hp=0
 ready(f)
 f.pump(.11)
 assert(ab.tick(1220) and f.st.guard.x==13 and f.st.target~=far and not h.远程目标)
 assert(ab.set_mode(0,true)==0)
 assert(f.pump().count==0 and not h.远程目标 and not h.攻击目标 and not h.自动寻路)
 assert(f.border(f.a)==0 and f.border(f.b)==0)
 for _=1,10 do f.pump(.11) end
 assert(#f.requests==0 and not ab.tick(4000) and f.exits()==0)
end
print('PASS Boss gets priority, the guard boundary holds after death, and disabling auto-battle clears both marks')

do
 local f=scene()
 local h,ab=f.h,f.ab
 f.enemy.地图格子={x=11,y=10}
 h.主角配置.右键技能='无'
 h.属性.右键攻击距离=1
 f.S.游戏技能组['普通攻击']={目标类型='敌方'}
 local melee=0
 local cast=h.技能释放
 h.技能释放=function(self,name,...)
  if name~='普通攻击' then return cast(self,name,...) end
  melee=melee+1
  return true
 end
 assert(ab.set_mode(1,true)==1 and ab.tick(1000) and melee==1)
 ready(f)
 arm(f)
 h.技能信息['月魂断玉'].对象.消耗魔法=100
 h.技能信息['大火球'].对象.消耗魔法=100
 h.属性.mp=0
 h.攻击速度_计次=500
 assert(ab.tick(1110) and melee==2)
 h.属性.mp=1000
 ready(f)
 h.下次技能='冰咆哮'
 f.pump(.11)
 assert(ab.tick(1220) and h.下次技能=='冰咆哮' and h.当前状态==0 and melee==2 and #f.requests==0)
 h.下次技能=nil
 f.pump(.11)
 assert(ab.tick(1330) and cast_name(f,f.enemy) and melee==2)
 assert(ab.set_mode(0,true)==0 and not h.远程目标 and not h.下次技能 and f.pump().count==0)
 ready(f)
 for _=1,10 do f.pump(.11) end
 assert(h.当前状态==0 and #f.requests==0)
end
print('PASS melee without marks or mana, and manual queued skill retains priority without duplicate requests')
