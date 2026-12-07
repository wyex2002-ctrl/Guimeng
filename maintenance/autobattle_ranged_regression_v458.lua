local function ranged_scene(version, mode_number, data)
 local f,update=scene(version)
 local native_get=setfenv(assert(loadfile('sys_get.ljbc')),f.E)
 assert(debug.setupvalue(native_get,1,f.S))
 f.S.get=native_get
 f.S.游戏技能组=data
 local ranged,close=mob(11,10),mob(12,10)
 ranged.属性.攻击距离=1
 ranged.绑定技能='骷髅弓箭手攻击'
 f.S.屏幕事件组={ranged,close}
 assert(f.ab.set_mode(mode_number,true)==mode_number)
 return f,update,ranged,close
end

local f,update,ranged,close=ranged_scene('old',1,skill_data)
assert(f.ab.tick(1000) and f.st.target==ranged and f.hits()==1)
ranged.地图格子={x=14,y=14}
close.地图格子.x=11
f.h.当前状态=0
assert(f.ab.tick(1100) and f.st.target==close)
print('PASS v1.457 reproduces switching away from a living ranged enemy')

f,update,ranged,close=ranged_scene('new',1,skill_data)
assert(f.ab.tick(1000) and f.st.ranged_lock.target==ranged and f.hits()==1)
ranged.地图格子={x=14,y=14}
close.地图格子.x=11
f.h.当前状态=0
local next_tick=f.ab.tick(1100)
assert(next_tick and f.st.target==ranged and #f.paths==1,
       tostring(next_tick)..' locked='..tostring(f.st.ranged_lock~=nil)..
       ' target='..tostring(f.st.target==ranged)..' paths='..#f.paths..
       ' failed='..tostring(f.st.blacklist[ranged])..' state='..f.h.当前状态)
for i=1,5 do update(f.h) end
local x=f.h.地图坐标.x
ranged.地图格子={x=16,y=16}
assert(f.ab.tick(1200) and f.st.target==ranged and not f.h.自动寻路)
assert(f.h.地图坐标.x==x and f.h.抵达目标点==false and #f.paths==1)
for i=1,50 do update(f.h) end
assert(f.h.抵达目标点 and f.h.地图格子.x==12)
assert(f.ab.tick(1700) and #f.paths==2 and f.paths[2][1]==16 and f.paths[2][2]==16)
for i=1,50 do update(f.h) end
ranged.已经死亡=true
ranged.属性.hp=0
close.地图格子={x=f.h.地图格子.x+1,y=f.h.地图格子.y}
f.h.当前状态=0
assert(f.ab.tick(2400) and f.st.ranged_lock==nil and f.st.target==close)
print('PASS ranged target survives a nearer enemy, finishes stride, follows moved goal, and releases on death')

f,update,ranged,close=ranged_scene('new',1,skill_data)
ranged.临时绑定技能='骷髅武士攻击'
assert(f.ab.tick(1000) and f.st.target==ranged and f.hits()==1 and f.st.ranged_lock==nil)
ranged.地图格子={x=14,y=14}
close.地图格子.x=11
f.h.当前状态=0
assert(f.ab.tick(1100) and f.st.target==close)

f,update,ranged,close=ranged_scene('new',1,skill_data)
ranged.地图格子.x=13
close.地图格子.y=12
assert(f.ab.tick(1000) and f.st.target==close and not f.st.ranged_lock)
print('PASS melee skill override is honored and the nearest monster is selected before engagement')

for _,reason in ipairs({'despawn','unreachable','too_far','untargetable','portal','manual','map'}) do
 f,update,ranged,close=ranged_scene('new',1,skill_data)
 assert(f.ab.tick(1000) and f.st.ranged_lock.target==ranged)
 f.h.当前状态=0
 ranged.地图格子={x=14,y=14}
 close.地图格子.x=11
 if reason=='despawn' then f.S.屏幕事件组={close}
 elseif reason=='unreachable' then f.E.Q_地图.取回路径=function() return {} end
 elseif reason=='too_far' then ranged.地图格子.x=22
 elseif reason=='untargetable' then ranged.不可选中=true
 elseif reason=='portal' then
  f.S.屏幕事件组[3]={标记='地图传送',地图格子={x=14,y=14}}
 elseif reason=='manual' then
  assert(f.ab.hook_hero_input())
  f.time(1100)
  f.key(1)
  f.h:输入控制()
  f.key(nil)
 elseif reason=='map' then f.E.Q_地图.__gm_range_state={}
 end
 f.ab.tick(1100)
 if reason=='unreachable' then f.ab.tick(1200) end
 assert(not f.st.ranged_lock,reason)
 if reason=='manual' then assert(f.st.paused)
 elseif reason=='map' then assert(f.st.mode==0)
 elseif reason=='unreachable' then assert(f.st.blacklist[ranged])
 else assert(f.st.target==close,reason) end
end
print('PASS despawn, untargetable, no path, distance, portal, manual pause and map change release the lock')

f,update,ranged,close=ranged_scene('new',1,skill_data)
assert(f.ab.tick(1000) and f.st.ranged_lock.target==ranged)
assert(f.ab.register_attack_executor(function() return true end))
for t=1500,5500,500 do
 local x=10+(t-1000)/500
 f.h.地图格子.x=x
 close.地图格子.x=x+1
 ranged.地图格子.x=x+4
 assert(f.ab.tick(t))
 if t<5500 then assert(f.st.target==ranged) end
end
assert(not f.st.ranged_lock and f.st.target==close and f.st.blacklist[ranged])
print('PASS target that remains out of reach for four seconds is released even while running')

f,update,ranged,close=ranged_scene('new',2,skill_data)
assert(f.ab.tick(1000) and f.st.ranged_lock.target==ranged)
local boss=mob(13,13,true)
f.S.屏幕事件组[3]=boss
f.h.当前状态=0
assert(f.ab.tick(1100) and f.st.target==boss and not f.st.ranged_lock)
f,update,ranged,close=ranged_scene('new',2,skill_data)
f.st.guard={x=10,y=10}
assert(f.ab.tick(1000) and f.st.ranged_lock.target==ranged)
ranged.地图格子.x=23
close.地图格子.x=11
f.h.当前状态=0
assert(f.ab.tick(1100) and f.st.target==close and not f.st.ranged_lock and f.st.guard.x==10)
print('PASS Boss priority and the guard boundary take precedence over the ranged lock')
