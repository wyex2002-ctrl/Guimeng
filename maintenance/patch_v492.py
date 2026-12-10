"""Keep failed saves retryable and bind Laishi integrity checks to the role session."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v139 import abc, ad
from patch_v289 import splice
from patch_v363 import story_check
from patch_v392 import edit_source
from patch_v397_test import build
from patch_v491 import HERE, OUTPUT as BASE


BASE_SHA = '8429d66bdb94d88c70dc2589344c59bad9ee158cfab0b2e9e41a938dd918eed2'
OLD, NEW = b'1.491', b'1.492'
OUTPUT = HERE / 'game_v492.res'


def section(source, begin, end, replacement):
    start = source.index(begin.encode('gbk'))
    stop = source.index(end.encode('gbk'), start)
    return edit_source(source, source[start:stop].decode('gbk'), replacement)


def snippets(name):
    source = (HERE / name).read_text(encoding='utf-8')
    return dict(part.split('\n', 1) for part in source.split('-- section: ')[1:])


def edit_core(source):
    code = snippets('integrity_v492.lua')
    source = edit_source(source, " local function item_payload_str(item,omit_count)\n", code['item fields'])
    source = edit_source(source, '   for i=1,#ITEM_ATTR_KEYS do\n    local k=ITEM_ATTR_KEYS[i]\n',
                         '   for i=1,#keys do\n    local k=keys[i]\n')
    source = edit_source(source, '  for i=1,#ITEM_ATTR_KEYS do\n   local k=ITEM_ATTR_KEYS[i]\n',
                         '  for i=1,#keys do\n   local k=keys[i]\n')
    source = edit_source(source, "sign_v363(item_payload_str(item),'OIL_LEGACY_MOUNT')",
                         "sign_v363(item_payload_str(item,false,true),'OIL_LEGACY_MOUNT')")
    source = edit_source(source, "  local sig=sign_v363(item_payload_str(item),'ITEM_AUTH')\n",
                         "  local sig='2:'..sign_v363(item_payload_str(item),'ITEM_AUTH_V2')\n")
    source = section(source, ' local function verify_item_v355(item)\n', ' -- Three-step', code['item verification'])
    source = edit_source(source, "     if seal_unsigned and #ex_pre.__gm_isig==16 then\n"
                         "      if stage then stage.fallback=true end\n      sign_item_v355(it)\n     end\n", '')
    source = edit_source(source, '  verify_item=verify_item_v355,\n',
                         '  verify_item=verify_item_v355,\n  migrate_loaded_items=migrate_loaded_items,\n')
    source = edit_source(source,
        '  return body,false,{fmt=2,patch=patch,story=story,role_id=rid,slot=slot_number,base_commit=base,save_seq=sequence}\n',
        '  local meta={fmt=2,patch=patch,story=story,role_id=rid,slot=slot_number,base_commit=base,save_seq=sequence}\n'
        '  authenticated_dat_meta[meta]=patch\n  return body,false,meta\n')
    source = edit_source(source, ' local function run_slot_item_update(slot_id,orig_fn,...)\n', code['slot update'])
    source = edit_source(source, '  local prev_depth,prev_slot=active_slot_update_depth,active_slot_update_slot\n',
                         '  local verify_delta=before_uid and item_update_check(before,changes)\n'
                         '  local prev_depth,prev_slot=active_slot_update_depth,active_slot_update_slot\n')
    source = edit_source(source, 'local ok_call,r1,r2,r3=pcall(orig_fn,slot_id,...)',
                         'local ok_call,r1,r2,r3=pcall(orig_fn,slot_id,changes,...)')
    source = edit_source(source, '   return orig_fn(slot_id,...)\n', '   return orig_fn(slot_id,changes,...)\n')
    source = edit_source(source, '     if before_uid and rawequal(before_item,after_item) then\n',
                         "     if before_uid and rawequal(before_item,after_item) then\n"
                         "      if verify_delta and not verify_delta(after) then\n"
                         "       return trigger_silent_exit('E_ITEM_UNEXPECTED_UPDATE','update_item')\n"
                         "      end\n")
    source = edit_source(source, ' local function write_diag_log(code,stage)\n',
                         ' local function write_diag_log(code,stage,detail)\n')
    source = edit_source(source, "..tostring(stage)..'\\n'\n", "..tostring(stage)\n"
                         "  if detail then line=line..' detail='..detail end\n  line=line..'\\n'\n")
    source = edit_source(source, "   local ok_w=pcall(core.写到文件,'Log/gm_ac.log',prev..line)\n"
                         '   if ok_w then return true end\n',
                         "   local ok_w,written=pcall(core.写到文件,'Log/gm_ac.log',prev..line)\n"
                         '   if ok_w and written~=false then return true end\n')
    return section(source, ' local ac_last_tick_ms=0\n', ' local legacy_unwrap=', code['periodic checks'])


def edit_runtime(source):
    code = snippets('persistence_v492.lua')
    for marker in ('[boot] v=1.491', '[save_ready] v=1.491', "' v=1.491 mode='",
                   '-- Guimeng v1.491 runtime helper', '[归梦战斗日志] v1.491'):
        source = edit_source(source, marker, marker.replace('1.491', '1.492'))
    source = edit_source(source, "' void *, unsigned long, unsigned long, void *);')\n",
                         "' void *, unsigned long, unsigned long, void *);'..\n"
                         "    'int __stdcall CloseHandle(void *);unsigned long __stdcall GetLastError(void);')\n")
    source = section(source, ' local function acquire_disk_lock(path)\n', ' local function archive_rejected_wal', code['disk locks'])
    source = edit_source(source, 'S.__gm_wal_try_load_v343=wal_try_load_v343', code['recover wal'].strip())
    source = edit_source(source, '  if not save_ready_for_story() then return false end\n'
                         '  local api=S.__gm_ac_api_v355\n  local function unpack_native_field',
                         '  if not save_ready_for_story() then abort_slot_load(); return false end\n'
                         '  local api=S.__gm_ac_api_v355\n  local function unpack_native_field')
    source = edit_source(source, '  local ok,reason=api.validate_decoded_save(data)\n', code['validate load'])
    source = edit_source(source, '   if type(S.__gm_load_state_v299)==\'function\' then pcall(S.__gm_load_state_v299,false,true) end\n',
                         '   abort_slot_load()\n')
    source = section(source, ' local function wal_flush_vanilla_on_exit()\n', ' S.__gm_wal_try_save_v345=', code['save on exit'])
    source = edit_source(source, '  if not save_ready_for_story() then return nil,true end\n',
                         '  if not save_ready_for_story() then abort_slot_load(); return nil,true end\n')
    source = edit_source(source, "    return nil,true\n   end\n   return body,false\n",
                         "    abort_slot_load()\n    return nil,true\n   end\n"
                         "   local load=wal_state_v343.slot_load\n"
                         "   if load and load.source==path then load.meta=meta_or_err end\n   return body,false\n")
    source = edit_source(source, '  if not atomic_save(path,path..\'.tmp\',content,path,nil) then\n',
                         "  local written=atomic_save(path,path..'.tmp',content,path,nil)\n"
                         "  if not wal_is_eligible_path(path) then release_disk_lock(path) end\n"
                         '  if not written then\n')
    source = edit_source(source, "  if wal_is_eligible_path(path) then\n   api.bind_session(meta.role_id,meta.slot,meta.base_commit,meta.save_seq)\n  end\n",
                         "  if wal_is_eligible_path(path) then\n"
                         '   wal_state_v343.last_written_path=slot_lock_key(path)\n'
                         '   wal_state_v343.exit_written=wal_state_v343.flushing_exit and slot_lock_key(path) or nil\n'
                         '   api.bind_session(meta.role_id,meta.slot,meta.base_commit,meta.save_seq)\n  end\n')
    source = section(source, ' S.__gm_wal_on_exit_v345=function(flag)\n', ' local function install_suppress_native_autosave', code['exit decision'])
    source = edit_source(source, '   return orig_fn(mode,slot,backup,extra,...)\n',
                         "   if mode=='读档' and is_laishi() then\n"
                         '    local function finish_read(ok,...)\n'
                         '     abort_slot_load()\n'
                         '     if not ok then error((...),0) end\n'
                         '     return ...\n    end\n'
                         '    return finish_read(pcall(orig_fn,mode,slot,backup,extra,...))\n'
                         '   end\n   return orig_fn(mode,slot,backup,extra,...)\n')
    source = edit_source(source, '  return {choose=choose,step=step,reap=reap}\n',
                         '  return {choose=choose,step=step,reap=reap,retire=retire_handles,pending_path=function()\n'
                         '   return pending and slot_lock_key(pending.job.path)\n  end}\n')
    source = edit_source(source, '  wal_dual.reap()\n  local U_chk=get_U()\n', code['release idle'])
    source = edit_source(source, '  if type(S.__gm_ac_tick_v355)==\'function\' then pcall(S.__gm_ac_tick_v355,now_ms()) end\n',
                         "  if type(S.__gm_ac_tick_v355)=='function' then\n"
                         "   local ok,err=pcall(S.__gm_ac_tick_v355,now_ms())\n"
                         "   if not ok and S.__gm_ac_tick_error_v492 then pcall(S.__gm_ac_tick_error_v492,'frame',err) end\n  end\n")
    return section(source, '   S.__gm_load_state_v299=function(loading,ok,...)\n', '  local _orig_pf=pickup_frame', code['native load wrapper'])


def edit_system(system):
    # 14/99 must honor an explicit veto before the native exit flag or os.exit.
    exit_callback = system.protos[99]
    assert exit_callback.bc[29] == abc('CALL', 3, 1, 2)
    system.protos[99] = splice(exit_callback, {18: [0], 29: [
        abc('CALL', 3, 2, 2), ad('ISNEP', 3, 1), 0, ad('RET1', 3, 2),
    ]}, [(18, 0, 23, 3), (29, 2, 30, 4)])

    # 14/256 supplies the actual path and raw flag before reading or restoring it.
    load = system.protos[256]
    assert load.bc[1216] == abc('CALL', 3, 1, 3)
    system.protos[256] = splice(load, {1216: [
        ad('MOV', 6, 0), ad('MOV', 7, 2), abc('CALL', 3, 2, 5),
        ad('ISNEP', 3, 1), 0, ad('RET1', 3, 2),
    ]}, [(1216, 4, 1217, 4)])


def edit_database(database):
    # The confirmation already calls 14/99. Give that entry sole ownership of the save in Laishi.
    confirm = database.protos[191]
    assert confirm.bc[0] == ad('UGET', 0, 0) and confirm.bc[7] == abc('CALL', 0, 1, 5)
    entry = story_check(confirm, 0, 'ISEQS', '来世续缘')
    database.protos[191] = splice(confirm, {0: [*entry, confirm.bc[0]]},
                                 [(0, 2, (0, len(entry)), 1), (0, 5, 8, 0)])


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build(parser.parse_args().out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW,
          edit=edit_runtime, edit_core=edit_core, edit_system=edit_system, edit_database=edit_database)
