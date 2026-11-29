 S.__gm_dat_wrap_v358=function(path,raw_dat)
  if S.__gm_ac_locked_v355 or not S.__gm_ac_ready_v355 then return nil end
  if not is_laishi() or not wal_is_eligible_path(path) then return raw_dat end
  local ac_api=S.__gm_ac_api_v355
  if type(ac_api)=='table' and type(ac_api.wrap_dat_bytes)=='function' then
   local ok,wrapped=pcall(ac_api.wrap_dat_bytes,path,raw_dat)
   if ok and type(wrapped)=='string' and type(raw_dat)=='string' and #wrapped>#raw_dat and not S.__gm_ac_locked_v355 then
    return wrapped
   end
  end
  if type(ac_api)=='table' and type(ac_api.write_diag_log)=='function' then
   pcall(ac_api.write_diag_log,'E_DAT_HEADER_WRITE_ABORT','save')
  end
  pcall(show_save_toast,'存档校验信息生成失败，原存档已保留',false)
  return nil
 end
