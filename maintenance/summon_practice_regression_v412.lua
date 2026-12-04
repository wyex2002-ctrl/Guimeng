local skeleton,beast='召唤骷髅','召唤神兽'
local function noop() end

local function scenario(label,story,enhanced, index)
 local S,role,_,_,_,_,exits,E=boot(label)
 local U,G=E.Ux雌,E.Gly独
 U.版本选择=story
 if label=='new' then
  assert(S.script_setting.__gm_summon_practice_v412==S.__gm_summon_practice_v412)
  assert(S.pl_setting.__gm_summon_practice_v412==S.__gm_summon_practice_v412)
 end
 E.物品格子18={}
 E.物品格子4={}
 E.是否为调试版=function() return false end
 E.调试输出2=noop
 E.FXru胃啪={id=0,HP=100,等级=100,属性={附加={}},取状态列表=function() return {} end}
 E.引擎.取随机小数=function() return 0.5 end
 E.L常量={颜色_黄=0}
 E.__gm_inventory_transaction_v363=S.__gm_inventory_transaction_v363
 E.__gm_element_v392=S.script_setting.__gm_element_v392
 E.__gm_summon_practice_v412=S.script_setting.__gm_summon_practice_v412
 local skills={}
 local def={修炼等级=1,自动升级=true,初始等级=1,限制等级=7,继承幻影=0}
 for _,name in ipairs({skeleton,beast,'超强'..skeleton,'超强'..beast}) do
  skills[name]={def,def,def,def,def,def,def}
  if enhanced or not name:find('超强',1,true) then role.技能[name]={0,0,3} end
 end
 U.大堵塞就=function() return skills end
 local registry={宝宝={},宝宝数量=0,宝宝操作=0,宝宝颜色={[0]=-1,-1,-1,-1,-1,-1}}
 U.胚子考虑=function() return registry end
 local practice=setfenv(assert(loadfile('practice.ljbc')),E)
 assert(debug.setupvalue(practice,1,{刷新技能=noop}))
 local events,recalls,spawned={},0,0
 local world,casts,fail={}, {},false
 local next_id=50
 G.取随机数=function(a,b) return b==20 and 2 or a end
 G.事件对象=function(id) return world[id] end
 G.取出技能信息=function(name) return {显示名=name} end
 G.主仆绑定=function(template)
  if fail then return -1 end
  next_id=next_id+1
  spawned=spawned+1
  local extra={}
  local pet={id=next_id,template=template,HP=100,附加=extra,属性={名称='宝宝',附加=extra},
             等级=1,增加状态=noop,播放动作=noop,动画包更新=noop,更新血条样式=noop,更新显示名称=noop}
  world[next_id]=pet
  return next_id
 end
 U.窗口相关={宝宝属性=noop,随机传送=noop,
  元素窗口=function(name) events[#events+1]=name; return practice(name) end,
  宝宝操作=function(mode,name) assert(mode==2 and (name==skeleton or name==beast)); recalls=recalls+1 end}
 U.游戏音效={神兽变身音效={播放=noop}}
 local function cast(name)
  if not casts[name] then
   local f=setfenv(assert(loadfile(label..'_'..index..'.ljbc')),E)
   assert(debug.setupvalue(f,1,{id=name}))
   casts[name]=f
  end
  casts[name](def)
  assert(S.__gm_check_skill_cast_v363() and exits()==0)
 end
 local function stats() return spawned,recalls,#events end
 local function set_failure(v) fail=v end
 return {cast=cast,role=role,world=world,registry=registry,events=events,stats=stats,fail=set_failure}
end

local representative=4605
local old=scenario('old','来世续缘',true,representative)
old.cast(skeleton)
assert(old.role.技能[skeleton][2]==1 and old.role.技能['超强'..skeleton][2]==1)
old.cast(skeleton)
assert(old.role.技能[skeleton][2]==1 and old.role.技能['超强'..skeleton][2]==1)

for _,story in ipairs({'来世续缘','前尘忆梦'}) do
 for _,boost in ipairs({false,true}) do
  local s=scenario('new',story,boost,representative)
  for _,name in ipairs({skeleton,beast}) do
   local upgraded='超强'..name
   s.cast(name)
   local spawn_before,recall_before,events_before=s.stats()
   local initial=s.role.技能[name][2]
   if story=='来世续缘' then assert(initial==1 and (not boost or s.role.技能[upgraded][2]==1)) end
   s.cast(name)
   local spawned,recalls,n=s.stats()
   local expected=story=='来世续缘' and 2 or initial
   assert(spawned==spawn_before and recalls==recall_before+1 and s.role.技能[name][2]==expected)
   assert((s.role.技能[upgraded] and s.role.技能[upgraded][2])==(boost and expected or nil))
   local expected_calls=story=='来世续缘' and (boost and 2 or 1) or 0
   assert(n-events_before==expected_calls)
   if expected_calls==2 then assert(s.events[n-1]==upgraded and s.events[n]==name) end
  end
  assert(s.registry.宝宝数量==2)
 end
end

for _,idx in ipairs(summoners) do
 local s=scenario('new','来世续缘',true,idx)
 s.cast(beast)
 s.cast(beast)
 assert(s.role.技能[beast][2]==2 and s.role.技能['超强'..beast][2]==2)
end

local s=scenario('new','来世续缘',true,representative)
s.cast(beast)
s.cast(skeleton)
for i=1,200 do s.cast(i%2==0 and beast or skeleton) end
assert(s.registry.宝宝数量==2)
for _,name in ipairs({skeleton,beast,'超强'..skeleton,'超强'..beast}) do
 local row=s.role.技能[name]
 assert(row[1]==5 and row[2]==0 and row[3]==5)
end

local failed=scenario('new','来世续缘',true,representative)
failed.fail(true)
failed.cast(skeleton)
assert(#failed.events==0 and failed.registry.宝宝数量==0)
failed.fail(false)
failed.cast(skeleton)
for _,pet in pairs(failed.world) do pet.HP=0 end
failed.cast(skeleton)
local spawned,recalls=failed.stats()
assert(spawned==2 and recalls==0)
assert(failed.role.技能[skeleton][2]==2 and failed.role.技能['超强'..skeleton][2]==2)
print('PASS native summon creation, recall, four practice skills, cap, death/replacement, failed summon, legacy story and skill protection')
