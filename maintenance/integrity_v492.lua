-- section: item fields
 local item_keys_v2={
  '暴击伤害','抵抗暴击','真伤几率','击中回血','击中回蓝','击杀回血','击杀回蓝',
  '红恢复量','蓝恢复量','生命值','法力值','自动回血','自动回蓝','金币掉落','装备几率','击杀经验',
 }
 for i=1,#ITEM_ATTR_KEYS do item_keys_v2[#item_keys_v2+1]=ITEM_ATTR_KEYS[i] end

 local function item_payload_str(item,omit_count,legacy)
  local keys=type(item)=='table' and item.分类=='装备' and not legacy and item_keys_v2 or ITEM_ATTR_KEYS
-- section: item verification
 local function verify_item_schema(item,allow_upgrade)
  if type(item)~='table' then return true end
  local cnt=item['数量']
  if cnt~=nil and (not is_finite_num(cnt) or cnt<0 or math.floor(cnt)~=cnt or cnt>999999) then
   return false,'E_ITEM_COUNT_INVALID'
  end
  local ex=type(item['附加'])=='table' and item['附加'] or nil
  local sig=ex and ex['__gm_isig'] or nil
  if type(sig)~='string' then return false,'E_ITEM_SIG_MISSING' end
  local expect
  if sig:sub(1,2)=='2:' then
   expect='2:'..sign_v363(item_payload_str(item),'ITEM_AUTH_V2')
  elseif allow_upgrade then
   local previous=item_payload_str(item,false,true)
   if ac.session.legacy_items and #sig==16 then
    expect=ac_hash16(previous,'ITEM_V355')
   else
    expect=sign_v363(previous,'ITEM_AUTH')
   end
  end
  if sig~=expect then return false,'E_ITEM_SIG_MISMATCH' end
  observed_items[unproxy(item)]=true
  return true
 end

 local function verify_item_v355(item)
  return verify_item_schema(item,false)
 end

 local authenticated_dat_meta=setmetatable({},{__mode='k'})
 local function migrate_loaded_items(bag,meta)
  local patch=authenticated_dat_meta[meta]
  if not patch then return false,'E_ITEM_UPGRADE_SOURCE' end
  authenticated_dat_meta[meta]=nil
  if type(bag)~='table' then return true end
  local major,revision=tostring(patch):match('^(%d+)%.(%d+)$')
  if tonumber(major)~=1 or not revision or tonumber(revision)>=492 then return true end
  local upgrade={}
  for sid,slot in pairs(bag) do
   local item=type(sid)=='number' and type(slot)=='table' and slot.道具 or nil
   local ex=type(item)=='table' and type(item.附加)=='table' and item.附加 or nil
   local sig=ex and ex.__gm_isig
   if sig~=nil or (ex and ex.__gm_uid~=nil) then
    local ok,reason=verify_item_schema(item,true)
    if not ok then return false,reason end
    if sig:sub(1,2)~='2:' then upgrade[#upgrade+1]=item end
   end
  end
  for _,item in ipairs(upgrade) do sign_item_v355(item) end
  return true
 end

-- section: slot update
 local function item_update_check(item,changes)
  if type(changes)~='table' then return end
  local before_top,before_attr={},{}
  local attrs=type(item.属性)=='table' and item.属性 or {}
  local replacement=type(changes.属性)=='table' and changes.属性 or nil
  local declared={}
  for _,key in ipairs(item_keys_v2) do
   if key~='数量' then
    before_top[key]=item[key]
    if replacement then before_attr[key]=replacement[key] else before_attr[key]=attrs[key] end
    declared[key]=changes[key]~=nil
   end
  end
  return function(after)
   local after_attrs=type(after.属性)=='table' and after.属性 or {}
   for _,key in ipairs(item_keys_v2) do
    if key~='数量' and not declared[key] and
     (after[key]~=before_top[key] or after_attrs[key]~=before_attr[key]) then return false end
   end
   return true
  end
 end

 local function run_slot_item_update(slot_id,orig_fn,changes,...)
-- section: periodic checks
 local function log_check_error(stage,err)
  local detail=type(err)=='string' and err or type(err)
  detail=detail:gsub('^.-:(%d+):%s*','line %1 '):gsub('%c',' '):sub(1,160)
  pcall(write_diag_log,'E_AC_CHECK_ERROR',stage,detail)
 end
 S.__gm_ac_tick_error_v492=log_check_error

 local function run_periodic_check(stage,fn,...)
  if ac.locked or S.__gm_ac_locked_v355 then return false end
  local ok,result=pcall(fn,...)
  if not ok then log_check_error(stage,result) end
  return (not ok or result~=false) and not ac.locked and not S.__gm_ac_locked_v355
 end

 local ac_last_tick_ms=0
 local function ac_tick_v355(t_ms)
  if not is_laishi() or S.__gm_ac_locked_v355 or not S.__gm_ac_ready_v355 then return end
  if type(t_ms)=='number' then
   if ac_last_tick_ms>0 and t_ms>=ac_last_tick_ms and (t_ms-ac_last_tick_ms)<500 then return end
   ac_last_tick_ms=t_ms
  end
  if S.__gm_loading_save_v299 then return end
  if not run_periodic_check('resource',ensure_static_resource)
   or not run_periodic_check('rules',seal_existing_rules)
   or not run_periodic_check('templates',audit_live_templates)
   or not run_periodic_check('enemy_health',audit_enemy_health)
   or not run_periodic_check('wallet',audit_wallet)
   or not run_periodic_check('sockets',audit_socket_rows)
   or not run_periodic_check('role',audit_role_state)
   or not run_periodic_check('timing',gameplay_observation,t_ms) then return end
  ac.tick_count=(ac.tick_count or 0)+1
 end
 S.__gm_ac_tick_v355=ac_tick_v355

