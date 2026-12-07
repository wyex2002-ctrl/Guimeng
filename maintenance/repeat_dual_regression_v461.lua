local function fixture(version)
 local S,_,_,_,_,_,exits,E=boot(version,'fallback')
 local hero=S.Hero
 local config=assert(loadfile('skills.lua'))()
 local held,requests,slot_names={},{},{}
 local draw_count=0
 local function noop() end
 local function native(name) return setfenv(assert(loadfile(name..'.ljbc')),E) end
 hero.id=1
 hero.抵达目标点=true
 hero.剧情表={}
 hero.技能信息={}
 S.游戏技能组=config
 for name,skill in pairs(config) do
  hero.技能信息[name]={对象=skill,可用=true,可触发=true}
 end
 E.Ae冻集={镜头ID=hero.id,屏幕焦点=true,逻辑暂停=0,快捷事件组={}}
 E.Ae冻.地图id=10
 E.L常量={键_鼠标左=1,键_鼠标右=2,键_ESC=27,混合_默认=0}
 E.引擎.取按键事件=function(_,key) return held[key] end
 E.引擎.取按键按下=E.引擎.取按键事件
 local get=native('get')
 assert(debug.setupvalue(get,1,S))
 local queue_mode=false
 local target={id=10}
 E.Sys={get=get,run=function(kind,args)
  if kind~='qs_skill_drop' or args[1]~=4 then return false end
  assert(args[2]==0 and type(args[4])=='string')
  local name=assert(slot_names[args[4]].绑定技能)
  requests[#requests+1]=name
  if queue_mode then
   hero.下次技能=name
   hero.__gm_queued_skill_v155=name
   hero.__gm_queued_target_v155=target
  end
  return true,true
 end}
 E.D2D_包围盒={创建=function() return {} end}
 E.Q_公用图片库={CD图片=1}
 E.Q__={创建动画=function() return {置中心点=noop,播放=noop} end,创建精灵=function()
  return {置颜色=function(color) assert(color==-16711936) end,置混合模式=noop,
   显示_高级=function() draw_count=draw_count+1 end,销毁=noop}
 end}
 E.class=function()
  local methods={}
  return setmetatable(methods,{__call=function() return setmetatable({},{__index=methods}) end})
 end
 native('slot_class_'..version)()
 local function bind(name,key)
  local slot=E.类_格子_技能格子()
  local id='slot-'..key
  slot:初始化((key-112)*48,20,48,48,name,key,false,id)
  slot_names[id]=slot
  return slot
 end
 local a=bind('火球术',112)
 local b=bind('雷电术',113)
 local c=bind('灵魂火符',114)
 local d=bind('冰咆哮',115)
 hero.__gm_repeat_control_v229=native('old_control')
 assert(S.__gm_install_repeat_control_v335())
 local head=native('repeat_head')
 local function pump(delta)
  E.dt=delta or 0
  head(hero)
  return hero.__gm_repeat_skill_v229
 end
 local function arm(key)
  held[key]=true
  pump()
  pump(1)
  held[key]=nil
  return pump()
 end
 local function border(slot)
  local before=draw_count
  slot:__gm_repeat_draw_v229()
  return draw_count-before
 end
 pump()
 return {h=hero,E=E,held=held,a=a,b=b,c=c,d=d,pump=pump,arm=arm,border=border,requests=requests,
         target=target,exits=exits,queue=function(value) queue_mode=value end}
end

local old=fixture('old')
assert(old.arm(112).active)
old.held[113]=true
assert(not old.pump().active)
print('PASS v1.460 reproduces losing the first repeat hotkey when pressing the second')

local f=fixture('new')
local slots=f.pump().slots
f.held[112],f.held[113]=true,true
f.pump()
for _=1,59 do f.pump(1/60) end
assert(not slots[112] and not slots[113])
local st=f.pump(1/60)
assert(slots[112] and slots[113] and st.count==2 and #f.requests==0)
f.held[112]=nil
f.pump(.1)
assert(st.count==2 and #f.requests==0)
f.held[113]=nil
for _=1,4 do f.pump(.11) end
assert(#f.requests==4 and f.requests[1]~=f.requests[2] and
       f.requests[1]==f.requests[3] and f.requests[2]==f.requests[4])
assert(f.border(f.a)>0 and f.border(f.b)>0 and f.border(f.c)==0 and f.border(f.d)==0)
f.arm(114)
assert(st.count==2 and not slots[114] and slots[112] and slots[113])
f.arm(112)
assert(st.count==1 and not slots[112] and slots[113] and f.border(f.a)==0 and f.border(f.b)>0)
f.arm(114)
assert(st.count==2 and slots[113] and slots[114])
print('PASS both one-second holds, slot highlights, alternating attempts, third-key limit and per-key toggling')

f=fixture('new')
f.arm(112)
f.arm(113)
st=f.pump()
slots=st.slots
f.h.技能信息.火球术.开始CD效果=true
f.pump(.11)
assert(f.requests[#f.requests]=='雷电术')
f.h.技能信息.雷电术.可触发=false
local n=#f.requests
f.pump(.11)
assert(#f.requests==n)
f.h.技能信息.火球术.开始CD效果=false
f.h.技能信息.雷电术.可触发=true
f.h.下次技能='冰咆哮'
f.pump(.11)
assert(f.h.下次技能=='冰咆哮' and #f.requests==n)
f.h.下次技能=nil
f.queue(true)
f.pump(.11)
assert(st.pending and f.h.下次技能==st.pending)
local queued,queued_key=st.pending,st.pending_key
n=#f.requests
f.pump(.11)
assert(#f.requests==n and f.h.下次技能==queued)
f.held[queued_key]=true
f.pump()
assert(not slots[queued_key] and st.count==1 and not f.h.下次技能 and not f.h.__gm_queued_target_v155)
f.held[queued_key]=nil
f.pump(.11)
local manual={}
f.h.__gm_queued_target_v155=manual
assert(st.pending_key)
f.held[st.pending_key]=true
f.pump()
assert(st.count==0 and f.h.__gm_queued_target_v155==manual and f.h.下次技能~=nil)
print('PASS cooldown skips, manual priority, one in-flight request and pending-target ownership')

f=fixture('new')
st=f.arm(112)
f.arm(113)
slots=st.slots
f.a.绑定技能='灵魂火符'
f.a:更新快捷键绑定(false)
f.pump()
assert(st.count==1 and not slots[112] and slots[113] and f.border(f.a)==0)
f.arm(115)
assert(st.count==1 and not slots[115])
f.held[114]=true
f.pump()
f.pump(.999)
f.held[114]=nil
f.pump()
f.held[114]=true
f.pump()
f.pump(.9)
assert(not slots[114])
f.held[114]=nil
f.pump()
f.arm(112)
assert(st.count==2 and slots[112].name=='灵魂火符')
f.h.硬直=1
n=#f.requests
f.pump(.11)
assert(#f.requests==n and st.count==2)
f.h.硬直=0
f.h.抵达目标点=false
f.pump(.11)
assert(#f.requests==n and st.count==2)
f.h.抵达目标点=true
f.pump(.11)
assert(#f.requests==n+1)
f.E.Ae冻.地图id=12
f.pump()
assert(st.count==0 and st.reason=='map_changed')
f.arm(112)
assert(not st.active,'fresh press must follow the release after a global stop')
f.arm(112)
f.arm(113)
assert(st.count==2)
f.held[27]=true
f.pump()
assert(st.count==0 and st.reason=='esc_key')
assert(f.exits()==0)
print('PASS rebind invalidation, single-target filter, split short holds, movement, stiffness, map and Escape')

f=fixture('new')
for _=1,200 do
 assert(f.arm(112).count==1)
 assert(f.arm(113).count==2)
 f.pump(.11)
 assert(f.arm(112).count==1)
 assert(f.arm(113).count==0)
end
print('PASS repeated native input, hold and dispatch cycles')
