-- section: disk locks
 local function slot_lock_key(path)
  return path:gsub('\\','/'):lower()
 end

 local function acquire_disk_lock(path)
  local locks=wal_state_v343.path_locks
  local key=slot_lock_key(path)
  if locks[key]~=nil then return true end
  local k32=wal_init_ffi()
  if k32==nil then return false end
  local ok,handle,reason=pcall(function()
   local h=k32.CreateFileA(path..'.lock',0x40010000,0,nil,4,0x04000100,nil)
   if h==nil or h==wal_state_v343.invalid_handle then return nil,tonumber(k32.GetLastError()) end
   return h
  end)
  if not ok or not handle then return false,reason end
  locks[key]=handle
  return true
 end

 local function release_disk_lock(path)
  local key=slot_lock_key(path)
  local locks=wal_state_v343.path_locks
  if locks[key]~=nil then
   local ok,closed=pcall(function() return wal_state_v343.k32.CloseHandle(locks[key]) end)
   if ok and closed~=0 then locks[key]=nil end
  end
 end

 local function abort_slot_load()
  if wal_state_v343.slot_load then S.__gm_load_state_v299(false,false) end
 end

-- section: recover wal
S.__gm_wal_try_load_v343=function(...)
  local data,rejected=wal_try_load_v343(...)
  if rejected then abort_slot_load() end
  return data,rejected
 end
-- section: validate load
  local ok,reason=api.validate_decoded_save(data)
  local load=wal_state_v343.slot_load
  if ok and load and load.source==path then load.validated=load.meta~=nil end
-- section: save on exit
 local function wal_flush_vanilla_on_exit()
  if wal_state_v343.flushing_exit or not is_laishi() then return false end
  local U=get_U()
  local path,slot=wal_resolve_current_path(U,get_env_val('Gly独'))
  if not path then return false end
  local wr=type(U)=='table' and U.窗口相关 or nil
  local save_fn=type(wr)=='table' and wr.存档读档 or nil
  if type(save_fn)~='function' and type(save_fn)~='table' then return false end
  local previous_force=wal_state_v343.force_vanilla
  wal_state_v343.job=nil
  wal_state_v343.pending_resave=nil
  wal_state_v343.flushing_exit=true
  wal_state_v343.force_vanilla=true
  wal_state_v343.exit_written=nil
  local ok,saved=pcall(save_fn,'存档',slot,nil,0)
  local committed=wal_state_v343.exit_written==slot_lock_key(path)
  wal_state_v343.exit_written=nil
  wal_state_v343.force_vanilla=previous_force
  wal_state_v343.flushing_exit=false
  return ok and saved==true and committed
 end
 S.__gm_wal_flush_vanilla_v343=wal_flush_vanilla_on_exit

-- section: exit decision
 local function at_role_menu()
  if wal_is_ingame_v346() then return false end
  local first,second=get_env_val('人物窗口'),get_env_val('人物窗口2')
  return (type(first)=='table' and first.可视==true) or (type(second)=='table' and second.可视==true)
 end

 S.__gm_wal_on_exit_v345=function()
  if not is_laishi() or S.__gm_ac_locked_v355 then return true end
  if wal_is_ingame_v346() or (wal_state_v343.role_path and not at_role_menu()) then
   local ok,committed=pcall(wal_flush_vanilla_on_exit)
   if not ok or not committed then
    show_save_toast('退出前没有保存成功，请重试退出',false)
    return false
   end
  end
  wal_state_v343.job=nil
  wal_state_v343.pending_resave=nil
  wal_state_v343.role_path=nil
  wal_state_v343.last_written_path=nil
  wal_dual.retire()
  wal_dual.reap()
  local writing=wal_dual.pending_path()
  for path in pairs(wal_state_v343.path_locks) do
   if path~=writing then release_disk_lock(path) end
  end
  return true
 end

 S.__gm_role_load_v492=function(loading,ok,path,raw)
  if loading then
   if not is_laishi() or raw or not protected_dat_path(path) then return true,ok end
   local primary=wal_is_eligible_path(path) and path or wal_resolve_current_path(get_U(),get_env_val('Gly独'))
   local acquired,reason
   if primary then acquired,reason=acquire_disk_lock(primary) end
   if not acquired then
    local busy=reason==32 or reason==33
    show_save_toast(busy and '这个角色已在另一个窗口打开' or '无法锁定该角色的存档，请重试',false)
    return false,ok
   end
   wal_state_v343.slot_load={path=slot_lock_key(primary),source=path}
   return true,ok
  end
  local load=wal_state_v343.slot_load
  wal_state_v343.slot_load=nil
  if load then
   if ok and load.validated then
    local api=S.__gm_ac_api_v355
    local migrated,reason=api.migrate_loaded_items(S.包裹物品组,load.meta)
    if migrated then
     wal_state_v343.role_path=load.path
    else
     ok=false
     api.trigger_exit(reason,'item_upgrade')
    end
   end
   if load.path~=wal_state_v343.role_path and load.path~=wal_dual.pending_path() then
    release_disk_lock(load.path)
   end
  end
  return true,ok
 end

-- section: release idle
  if wal_state_v343.role_path and (not is_laishi() or at_role_menu()) and not wal_state_v343.slot_load then
   wal_state_v343.job=nil
   wal_state_v343.pending_resave=nil
   wal_state_v343.role_path=nil
   wal_dual.retire()
  end
  wal_dual.reap()
  local load,job=wal_state_v343.slot_load,wal_state_v343.job
  local writing=wal_dual.pending_path()
  local last_written=wal_state_v343.last_written_path
  wal_state_v343.last_written_path=nil
  if last_written and not load and is_laishi() and wal_is_ingame_v346() then
   wal_state_v343.role_path=last_written
  end
  for path in pairs(wal_state_v343.path_locks) do
   if path~=wal_state_v343.role_path and path~=writing and (not load or load.path~=path)
    and (not job or slot_lock_key(job.path)~=path) then release_disk_lock(path) end
  end
  local U_chk=get_U()
-- section: native load wrapper
   S.__gm_load_state_v299=function(loading,ok,path,raw,...)
    local allowed
    allowed,ok=S.__gm_role_load_v492(loading,ok,path,raw)
    if not allowed then return false end
    if loading then
     if type(S.__gm_drop_cache_clear_v366)=='function' then pcall(S.__gm_drop_cache_clear_v366) end
     if type(S.__gm_precheck_static_resource_v365)=='function' then pcall(S.__gm_precheck_static_resource_v365) end
    end
    return _orig_ls(loading,ok,path,raw,...)
   end
  end
