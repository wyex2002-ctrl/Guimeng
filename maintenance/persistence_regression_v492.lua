local function native(name,s,env)
 local fn=setfenv(assert(loadfile(name..'.ljbc')),env)
 assert(debug.setupvalue(fn,1,s))
 return fn
end

local function character(source)
 local s,role,item,clock,_,_,exits,env=boot(source)
 local ui=env.Ux雌
 local notices={}
 ui.托管显示.屏幕提示=function(message) notices[#notices+1]=message end
 env.是否为调试版=function() return true end
 ui.金轮法王=function() return 0 end
 env.Gly独.账号信息={账号名称='player',唯一标识='fixture'}
 env.Ae冻集={逻辑结束=false}
 env.底部窗口={可视=false}
 env.人物窗口={可视=true}
 local writer=native('writer',s,env)
 local body=data..'NEXTa'
 local calls,write_mode,last_file=0,'native',nil
 local function write_save(file)
  calls=calls+1
  last_file=file
  if write_mode=='pretend' then return true end
  if write_mode=='error' then error('temporary disk callback') end
  return writer(file,unpack({[36]=body},1,36))
 end
 ui.窗口相关={技能切换=function() end,配置文件=function() end}
 if check_native_save then
  env.是否为调试版=function() return false end
  env.__gm_persistence_ready_v363=s.__gm_persistence_ready_v363
  env.物品格子18={}
  env.Gly独.存档=write_save
  ui.胚子考虑=function() return {} end
  ui.读取人物={}
  ui.窗口相关.存档读档=native('save_dispatch',ui.窗口相关,env)
 else
  ui.窗口相关.存档读档=function(mode,slot)
   assert(mode=='存档' and slot==ui.人物选择)
   return write_save('GameDate/player_'..slot..'.dat')
  end
 end
 env.Gly独.结束游戏=native('exit',s,env)
 return {
  state=s,api=s.__gm_ac_api_v355,role=role,item=item,env=env,clock=clock,exits=exits,notices=notices,
  confirm=native('confirm',ui.窗口相关,env),begin=native('load_begin',s,env),finish=native('load_finish',s,env),
  call_count=function() return calls end,write_mode=function(mode) write_mode=mode end,
  last_file=function() return last_file end,
 }
end

local function accept(c,file,during_restore)
 assert(c.begin(file,nil,false)==true,'native lock gate')
 local body,rejected=c.state.__gm_dat_unwrap_v358(file,files[file],false)
 assert(not rejected and body,'validated envelope')
 local decoded={ [1]={},[8]={} }
 assert(c.state.__gm_validate_dat_v363(file,decoded,false),'validated payload')
 if during_restore then during_restore() end
 c.finish()
 c.env.底部窗口.可视=true
 c.env.人物窗口.可视=false
end

local function select_role(c)
 c.env.底部窗口.可视=false
 c.env.人物窗口.可视=true
 c.state.__gm_wal_frame_tick_v343()
end

local previous=character('old')
local old_item={名称='木剑',分类='装备',数量=1,属性={暴击伤害=15,击中回血=8,红恢复量=7,真伤几率=3},附加={}}
assert(previous.api.sign_item(old_item))
local old_seal=old_item.附加.__gm_isig
local one,two=path,'GameDate/player_2.dat'
files[one]=assert(previous.api.wrap_dat_bytes(one,data))
files[two]=assert(previous.api.wrap_dat_bytes(two,data))
local original=files[one]

local a,b=character('new'),character('new')
assert(not a.api.verify_item(old_item),'old seal stays invalid outside authenticated load')
assert(not a.api.migrate_loaded_items({{道具=old_item}},{patch='1.491'}),'unverified metadata denied')
local bad_old={名称='木剑',分类='装备',数量=1,属性={最大破坏=10},附加={}}
assert(previous.api.sign_item(bad_old))
bad_old.属性.最大破坏=11
local _,_,meta=a.api.unwrap_dat_bytes(one,original)
assert(not a.api.migrate_loaded_items({{道具=old_item},{道具=bad_old}},meta))
assert(old_item.附加.__gm_isig==old_seal,'failed migration must not partially upgrade the inventory')
a.state.包裹物品组[2]={道具=old_item}
local function restore_stack()
 local stack={名称='回城卷',分类='消耗品',数量=2,附加={}}
 assert(previous.api.sign_item(stack))
 a.state.包裹物品组[3]={道具=stack}
 assert(a.state.__gm_loading_save_v299,'native restore remains active')
 local restore=native('restore_stack',a.state,a.env)
 local restored=restore(3,{数量=3})
 assert(restored and a.exits()==0 and stack.数量==3,
  'native stack update must succeed before load.finish: '..table.concat(a.state.__gm_ac_state_v355.log_entries))
 assert(stack.附加.__gm_isig:sub(1,2)~='2:','keep the old seal until native item restore finishes')
 old_item.属性.暴击伤害=14
 assert(restore(2,{数量=1}) and a.exits()==0)
 old_item.属性.暴击伤害=15
end
accept(a,one,check_restore_order and restore_stack or nil)
if check_restore_order then
 local stack=a.state.包裹物品组[3].道具
 assert(a.api.verify_item(stack) and stack.附加.__gm_isig:sub(1,2)=='2:' and a.exits()==0)
 print('PASS legacy signature checks during native stack restore, then upgrades at load completion')
end
assert(old_item.附加.__gm_isig~=old_seal and a.api.verify_item(old_item))
assert(old_item.属性.暴击伤害==15 and old_item.属性.击中回血==8 and old_item.属性.红恢复量==7 and old_item.属性.真伤几率==3)
for _,field in ipairs({'暴击伤害','击中回血','红恢复量','真伤几率'}) do
 local value=old_item.属性[field]
 old_item.属性[field]=value+1
 assert(not a.api.verify_item(old_item),'seal must reject a different '..field)
 old_item.属性[field]=value
end
local function update(slot,changes)
 local attrs=a.state.包裹物品组[slot].道具.属性
 for key,value in pairs(changes) do attrs[key]=value end
 return true
end
assert(a.api.run_slot_item_update(2,update,{暴击伤害=26}))
assert(old_item.属性.暴击伤害==26 and a.api.verify_item(old_item))

assert(b.begin(one,nil,false)==false and #b.notices==1 and b.notices[1]:find('另一个窗口',1,true))
accept(b,two)
select_role(b)
assert(not b.state.__gm_wal_state_v343.path_locks[two:lower()])

local invalid=character('new')
assert(invalid.begin(two,nil,false)==true)
local _,rejected=invalid.state.__gm_dat_unwrap_v358(two,'malformed temporary save',false)
assert(rejected and not invalid.state.__gm_loading_save_v299,'clear failed load state')
assert(not invalid.state.__gm_wal_state_v343.path_locks[two:lower()],'release rejected load')
accept(b,two)
print('PASS authenticated old equipment migration, all four fields, normal update and real Win32 role locks')

prevent_replace=true
a.confirm()
assert(a.call_count()==1 and a.exits()==0 and not a.env.Ae冻集.逻辑结束,'failed save must leave the game open')
assert(files[one]==original and files[one..'.tmp']==nil and a.notices[#a.notices]:find('重试',1,true))
assert(b.begin(one,nil,false)==false,'failed exit must keep the active slot locked')
prevent_replace=false
a.write_mode('pretend')
a.confirm()
assert(a.exits()==0 and files[one]==original,'bare true without a committed save must veto exit')
a.write_mode('error')
a.confirm()
assert(a.exits()==0 and files[one]==original,'a thrown saver must veto exit')
a.write_mode('native')
a.confirm()
assert(files[one]~=original and a.api.unwrap_dat_bytes(one,files[one])==data..'NEXTa',
 'expected committed DAT, calls='..a.call_count()..' last_file='..tostring(a.last_file())..
 ' log='..table.concat(a.state.__gm_ac_state_v355.log_entries))
assert(a.exits()==1 and a.env.Ae冻集.逻辑结束 and a.call_count()==4,
 'the committed slot must exit even if the native save dispatcher returns no result')
select_role(b)
accept(b,one)
select_role(b)
local menu=character('new')
menu.confirm()
assert(menu.exits()==1 and menu.call_count()==0,'title/role menu should close without a save')
print('PASS native exit confirmation vetoes disk failure, bare true and exceptions, then retries and exits')

local equipment=character('new')
local sword={名称='木剑',分类='装备',数量=1,属性={真伤几率=4},附加={}}
equipment.state.包裹物品组[2]={道具=sword}
assert(equipment.api.sign_item(sword))
local signature=sword.附加.__gm_isig
local function invalid_update() sword.属性.真伤几率=5 end
assert(not equipment.api.run_slot_item_update(2,invalid_update,{持久=5}))
assert(sword.附加.__gm_isig==signature and equipment.state.__gm_ac_locked_v355)
print('PASS generic equipment update cannot reseal an undeclared stat change')

local diag=character('new')
local tick=diag.state.__gm_ac_tick_v355
local function replace_upvalue(fn,name,value)
 for i=1,100 do
  local found=debug.getupvalue(fn,i)
  if found==name then return assert(debug.setupvalue(fn,i,value)) end
  if not found then break end
 end
 error('missing upvalue '..name)
end
local checks=0
replace_upvalue(tick,'audit_live_templates',function() error('temporary check failure') end)
replace_upvalue(tick,'audit_enemy_health',function() checks=checks+1; return true end)
tick(1000)
diag.clock(1.6)
tick(1600)
local log=assert(files['Log/gm_ac.log'])
local _,logged=log:gsub('E_AC_CHECK_ERROR stage=templates','')
assert(checks==2 and logged==1 and log:find('temporary check failure',1,true) and diag.exits()==0)
replace_upvalue(tick,'audit_live_templates',function() return false end)
tick(2300)
assert(checks==2,'a confirmed check failure must still stop the round')
print('PASS periodic exceptions are logged once per window and unrelated checks continue')
print('GUIMENG_V492_PASS')
