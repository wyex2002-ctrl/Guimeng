local function get_dispatcher()
 local script=assert(loadfile('dispatch.ljbc'))
 local state={shelp={},script_setting={Gly独={错误=function() end}}}
 assert(debug.setupvalue(script,1,state))
 local fail=function() error('controlled callback failure') end
 local reject=function() return true end
 local approve=function() return false end
 for _,fn in ipairs({fail,reject,approve}) do state.shelp[tostring(fn)]={sid=1,msg='test'} end
 assert(script(fail,{})==false)
 assert(script(nil,{})==nil)
 local ok,stopped=script(reject,{})
 assert(ok and stopped)
 ok,stopped=script(approve,{})
 assert(ok and stopped==false)
 return script,fail,reject,approve
end

local dispatch,fail,reject,approve=get_dispatcher()
local modes={'来世续缘','前尘忆梦'}
local function protected_sys(entries)
 return setmetatable({}, {__index=entries,__newindex=function() error('read-only Sys') end})
end
local function object(callback,item)
 return {物品=item or {名称='普通刀',数量=1,分类='装备',叠加=0},格子={x=10,y=10},数量=1,
         Hero={回调脚本={拾取=callback}}}
end

for _,label in ipairs({'stock','old','new'}) do
 local added=0
 local vars={Sys=protected_sys({run=function(mode,fn,args)
  if mode=='fun' then return dispatch(fn,args) end
  assert(mode=='增加物品'); added=added+1; return true
 end})}
 local pickup=setfenv(assert(loadfile('pickup_'..label..'.ljbc')),setmetatable(vars,{__index=_G}))
 local broken=object(fail)
 local expected=label~='new'
 assert(pickup(broken,1)==expected and (broken.已经消失==true)==expected)
 local denied=object(reject)
 assert(not pickup(denied,1) and not denied.已经消失)
 assert(pickup(object(),1) and pickup(object(approve),1))
 assert(added==(expected and 3 or 2))
end
print('NATIVE_PICKUP_PASS')

local function range_case(label,story)
 local S,_,_,_,_,_,_,env=boot(label)
 local U,G=env.Ux雌,env.Gly独
 U.版本选择=story
 env.Ae冻集={屏幕焦点=true}
 S.控制对象=S.Hero
 local map={地图格子列数=25,地图格子行数=25,地面物品组={},到逻辑格子=function(x,y) return x+y*25 end}
 env.Q_地图={__gm_range_state=map}
 local totals={gold=0,bag=0}
 local template={颜色值=-1,物理伤害=3,附加={}}
 G.取道具信息_名称=function() return template end
 G.取包裹空位=function() return 1 end
 U.独角兽下=function() return {极品数值={物理伤害=1}} end
 U.窗口相关={界面切换=function(amount) totals.gold=totals.gold+amount end}
 local getters={hero=S.Hero,item_arr=S.包裹物品组,控制对象=S.Hero,item_box={}}
 env.Sys=protected_sys({get=function(key) return getters[key] end,run=function(mode,fn,args)
  assert(mode=='fun'); return dispatch(fn,args)
 end})
 local function place(callback,extra)
  local row=object(callback,{名称='普通刀',显示名='普通刀',分类='装备',子类='武器',数量=1,价格=10,
                       颜色值=-1,附加=extra or {},属性={物理伤害=3},叠加=0})
  row.拾取=function(self) totals.bag=totals.bag+1;self.已经消失=true;return true end
  map.地面物品组[map.到逻辑格子(10,10)]={row}
  return row
 end
 local row=place(fail)
 assert(S.__gm_run_range_pickup_v299(U,G,true,2))
 assert((row.已经消失==true)==(label=='old'))
 assert(totals.gold==(label=='old' and 5 or 0))
 local start=totals.gold
 row=place(reject)
 assert(S.__gm_run_range_pickup_v299(U,G,true,2))
 assert(not row.已经消失 and totals.gold==start)
 row=place(approve,{__gm_affix_tier_v392=1})
 assert(S.__gm_run_range_pickup_v299(U,G,true,1))
 assert(row.已经消失 and totals.gold==(label=='old' and start or start+5))
 if label=='new' then
  row=place(approve,{__gm_affix_tier_v392=1,__gm_all_attack_v392=1,条数=1})
  assert(S.__gm_run_range_pickup_v299(U,G,true,1))
  assert(row.已经消失 and totals.gold==start+5)
 end
end
for _,story in ipairs(modes) do
 range_case('old',story)
 range_case('new',story)
end
print('RANGE_PICKUP_PASS')

local old,new=boot('old'),boot('new')
local items={}
for i=1,240 do
 items[i]={名称='装备'..i,显示名='装备'..i,数量=1,价格=i,需要等级=20,冷却时间=0,
  属性={最大攻击=2,元素=4},附加={条数=2,额外={1,2}},分类='装备',子类='武器',
  道具说明='test',颜色值=-1,格子底图=1,格子动画=2,格子顶图=3,禁止出售=false,禁止丢弃=false}
end
local function snapshot(S)
 local detached={copies={},count=0}
 local rows={}
 for i,item in ipairs(items) do rows[i]=S.__test_project(item,detached) end
 return S.__test_freeze(rows,detached.copies,1),rows
end
local function same(a,b)
 if type(a)~='table' or type(b)~='table' then return a==b end
 for k,v in pairs(a) do if not same(v,b[k]) then return false end end
 for k in pairs(b) do if a[k]==nil then return false end end
 return true
end
local before=snapshot(old)
local after,staged=snapshot(new)
assert(after[1]==staged[1] and same(before,after))
items[1].附加.额外[1]=77
assert(after[1].附加.额外[1]==1)
items[1].颜色值=function() end
items[1].道具说明={__数据={text='proxied'}}
before=snapshot(old)
after,staged=snapshot(new)
assert(after[1]~=staged[1] and after[1].颜色值==nil and after[1].道具说明.text=='proxied' and same(before,after))
items[1].颜色值=-1
items[1].道具说明='test'
local function measure(S)
 collectgarbage('collect')
 collectgarbage('stop')
 local memory=collectgarbage('count')
 local start=os.clock()
 for _=1,60 do snapshot(S) end
 local elapsed=(os.clock()-start)*1000/60
 local delta=(collectgarbage('count')-memory)/60
 collectgarbage('restart')
 return elapsed,delta
end
local timing_a,timing_b,allocated_a,allocated_b={},{},{},{}
for i=1,7 do
 if i%2==1 then
  timing_a[i],allocated_a[i]=measure(old)
  timing_b[i],allocated_b[i]=measure(new)
 else
  timing_b[i],allocated_b[i]=measure(new)
  timing_a[i],allocated_a[i]=measure(old)
 end
end
local function median(a) table.sort(a);return a[4] end
print(string.format('SNAPSHOT_PASS old_ms=%.3f new_ms=%.3f old_kib=%.1f new_kib=%.1f',
 median(timing_a),median(timing_b),median(allocated_a),median(allocated_b)))
