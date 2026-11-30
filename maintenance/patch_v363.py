"""Build an internal v1.363 candidate on the verified v1.362 resource."""
import argparse
import hashlib
import hmac
from pathlib import Path
import struct
import subprocess
import zlib

from ac_build_secret import KEY_PATH_V361, SECRET_ENV_V361, load_hex_build_secret
from ljtool import Dump, Proto, rc4
from patch_v139 import W, abc, ad, gcid
from patch_v201 import set_string
from patch_v282 import small_key
from patch_v289 import splice
from patch_v355 import extract_build_fingerprints, obfuscate_ac_module
from patch_v362 import VERSION_PROTOS
from resource_tools import decode, numbers
from runtime import ensure_runtime
from test_v344 import assert_luajit20_local_limits
from test_v360 import get_runtime


VERSION = 'v1.363'
BASE_SHA = '042c2ce39c50f94ea557e0b8b1914774a6be956dae46dbd8141339a88e4f482f'
CANDIDATE = W / 'native_work/v363/game_v363.res'
ARCHIVE_CIPHER = b'_Npi_dest__cc_&%_23'
SAVE_MODULES = (12,14,22,26,34,40)
HEALTH_EVENT = '__gm_observe_health_v363'
LEDGER_EVENT = '__gm_ledger_event_v363'
READY_EVENT = '__gm_persistence_ready_v363'
TRANSACTION_EVENT = '__gm_inventory_transaction_v363'
MOB_EVENT = '__gm_mob_health_changed_v363'
DERIVED_EVENT = '__gm_derived_attributes_v363'
BUFF_EVENT = '__gm_observe_buff_v363'
SKILL_CHECK_EVENT = '__gm_check_skill_cast_v363'
SKILL_WRITES = {
    166: ((91,'new',2),(106,'new',2)),
    171: ((32,'limit',0),(121,'progress',0),(134,'level',0),(137,'progress',0)),
    203: ((159,'limit',2),(223,'limit',2),(268,'limit',2),(427,'new',2),(440,'new',2)),
    270: ((204,'limit',2),(268,'limit',2),(313,'limit',2),(472,'new',2),(485,'new',2)),
    271: ((44,'limit',0),(107,'progress',0),(120,'level',0),(123,'progress',0)),
}
SKILL_GATES = {166:30,171:22,203:21,270:66,271:34}
BUFF_HOOKS = {
    0: ((0,'verify'),), 2: ((0,'verify'),(21,'clock'),(47,'clock'),(70,'clock')),
    3: ((0,'verify'),(8,'clock')),
    5: ((0,'verify'),(20,'clock'),(29,'clock'),(41,'clock'),(54,'clock'),(246,'clock')),
    11: ((0,'verify'),(222,'update')), 13: ((0,'verify'),), 20: ((0,'template'),(893,'create')),
}
HEALTH_DEDUCTIONS = {
    22: ((56,258,'hp',16,2), (41,17,'mp',4,1)),
    26: ((20,208,'hp',13,2), (57,17,'mp',4,1)),
}
STACK_WRITES = {441:(55,69,115),456:(146,),487:(73,219)}
HEALTH_ASSIGNMENTS = {
    14: ((97,14,(261,)),(478,6,(51,))),
    22: ((2,0,(33,160)),(4,0,(980,1001)),(37,0,(65,118,272,359,880,896)),
         (39,0,(27,42,51)),(64,0,(21,)),(67,0,(83,))),
    26: ((38,0,(54,107,270,345,716,753,762,778)),(56,0,(27,42,51)),(66,0,(10,))),
}


def text(name):
    return (W / f'{name}.lua').read_text(encoding='utf-8')


def replace(source, old, new):
    if source.count(old) != 1:
        raise ValueError(f'Unexpected source anchor: {old.splitlines()[0][:80]}')
    return source.replace(old, new, 1)


def section(source, first, last, body):
    start = source.index(first)
    end = source.index(last, start + len(first))
    return source[:start] + body + source[end:]


def upgrade_core(database_fragment):
    source = text('ac_module_v358')
    source = replace(source, "local GAME_PATCH_VER='1.358'", "local GAME_PATCH_VER='1.363'")
    source = replace(source, ' if S.__gm_ac_test_no_exit_v355 then\n   return false\n  end\n', '')
    source = replace(source, '  elseif type(os)==\'table\' and type(os.exit)==\'function\' then\n'
                     '   pcall(os.exit,0)\n', '')
    source = replace(source, " if G_ROOT~=nil then\n  G_ROOT['是否为调试版']=function() return false end\n end",
                     " local debug_enabled=G_ROOT.是否为调试版\n"
                     " G_ROOT.是否为调试版=function(...)\n"
                     "  if is_laishi() then return false end\n"
                     "  if type(debug_enabled)=='function' then return debug_enabled(...) end\n"
                     "  return false\n"
                     " end")
    source = replace(source, ' local function is_finite_num(v)',
                     text('ac_hmac_v363') + '\n local function is_finite_num(v)')
    source = replace(source, ' local ac_last_tick_ms=0',
                     database_fragment + '\n' + text('ac_ledger_v363') + '\n'
                     + text('ac_live_v363') + '\n' + text('ac_mob_v363') + '\n'
                     + text('ac_wallet_v363') + '\n' + text('ac_gems_v363') + '\n'
                     + text('ac_skills_v363') + '\n' + text('ac_rules_v363') + '\n'
                     + text('ac_buffs_v363') + '\n'
                     + text('ac_storage_v363') + '\n'
                     + text('ac_roles_v363') + '\n local ac_last_tick_ms=0')
    source = replace(source, '  -- Lightweight throttled health check (runs every 500ms, zero heavy allocation)',
                     '  if not ensure_static_resource() or S.__gm_loading_save_v299 then return end\n'
                     '  seal_existing_rules()\n'
                     '  if not audit_live_templates() or not audit_enemy_health() or not audit_wallet()\n'
                     '   or not audit_socket_rows() or not audit_role_state() then return end\n'
                     '  gameplay_observation(t_ms)')
    source = replace(source, "local sig=ac_hash16(item_payload_str(item),'ITEM_V355')",
                     "local sig=sign_v363(item_payload_str(item),'ITEM_AUTH')")
    source = replace(source, 'local function item_payload_str(item)',
                     'local function item_payload_str(item,omit_count)')
    source = replace(source, "'ct='..canon_val(item['数量'],1),",
                     "omit_count and '' or 'ct='..canon_val(item['数量'],1),")
    source = replace(source, "   if item[k]~=nil then\n    parts[#parts+1]='t.'",
                     "   if item[k]~=nil and (not omit_count or k~='数量') then\n    parts[#parts+1]='t.'")
    source = replace(source, "ac_hash16(tostring(item['名称'])..'|'..tostring(ac.item_uid_seq),'UID')",
                     "sign_v363(tostring(item['名称'])..'|'..tostring(item)..'|'"
                     "..tostring(native_time and native_time() or 0)..'|'..tostring(ac.item_uid_seq),'UID')")
    source = replace(source, "    oil=ex['__gm_oil_batch_v263'],",
                     "    oil=ex['__gm_oil_batch_v263'],\n    old_oil_id=ex['__gm_oil_legacy_id'],")
    source = replace(source, "   ac.item_uid_seq=ac.item_uid_seq+1",
                     "   if ac.session.legacy_items and item.子类=='坐骑'"
                     " and item.附加.__gm_oil_legacy_id==nil then\n"
                     "    item.附加.__gm_oil_legacy_id=sign_v363(item_payload_str(item),'OIL_LEGACY_MOUNT')\n"
                     "   end\n   ac.item_uid_seq=ac.item_uid_seq+1")
    source = replace(source, "  if type(sig)~='string' or #sig~=16 then",
                     "  if type(sig)~='string' then")
    source = replace(source, "  local expect=ac_hash16(item_payload_str(item),'ITEM_V355')",
                     "  local expect=sign_v363(item_payload_str(item),'ITEM_AUTH')\n"
                     "  if ac.session.legacy_items and #sig==16 then\n"
                     "   expect=ac_hash16(item_payload_str(item),'ITEM_V355')\n"
                     "  end")
    source = replace(source, "type(ex_pre['__gm_isig'])=='string' and #ex_pre['__gm_isig']==16",
                     "ex_pre['__gm_isig']~=nil or (ex_pre~=nil and ex_pre['__gm_uid']~=nil)")
    source = replace(source, "     if not ok_i then\n      return false,err_i,sid\n     end",
                     "     if not ok_i then\n      return false,err_i,sid\n     end\n"
                     "     if seal_unsigned and #ex_pre.__gm_isig==16 then sign_item_v355(it) end")
    # Only signatures read successfully from an older save are eligible for migration.
    source = replace(source, 'local function bind_session_v355(role_id,slot,base_commit,save_seq)',
                     'local function bind_session_v355(role_id,slot,base_commit,save_seq,legacy)')
    source = replace(source, '  ac.session.role_id=role_id\n',
                     '  ac.session.legacy_items=legacy==true\n  ac.session.role_id=role_id\n')
    source = replace(source, 'local next_seq=(tonumber(meta.save_seq) or 0)+1',
                     'local next_seq=math.max(tonumber(meta.save_seq) or 0,ac.session.save_seq or 0)+1')
    source = replace(source, ' -- Expose clean internal API on S\n',
                     text('ac_format_v363') + '\n' + text('ac_health_v363')
                     + '\n' + text('ac_stack_v363') + '\n' + text('ac_oil_v363')
                     + '\n' + text('ac_equipment_v363')
                     + '\n -- Expose clean internal API on S\n')
    return replace(source, '  hash16=ac_hash16,', '  hash16=sign_v363,')


def upgrade_runtime(database, secret, database_fragment):
    runtime = text('runtime_v358')
    runtime = replace(runtime, 'v1.358 runtime helper', 'v1.363 runtime helper')
    runtime = replace(runtime, '  ffi_init_done=false,',
                      '  path_locks={},\n  kept_wal={},\n  ffi_init_done=false,')
    start = "   ffi.cdef('int MoveFileExA"
    runtime = section(runtime, start, "\n  end)\n  local ok_c",
                      "   ffi.cdef('int __stdcall MoveFileExA(const char *, const char *, unsigned long);'..\n"
                      "    'int __stdcall DeleteFileA(const char *);'..\n"
                      "    'void *__stdcall CreateFileA(const char *, unsigned long, unsigned long,'..\n"
                      "    ' void *, unsigned long, unsigned long, void *);')\n"
                      "   wal_state_v343.invalid_handle=ffi.cast('void *',-1)")
    runtime = replace(runtime, ' local function wal_atomic_write(wal_path,tmp_path,content,job)\n',
                      ' local function wal_atomic_write(wal_path,tmp_path,content,job)\n'
                      '  return S.__gm_atomic_save_v363(wal_path,tmp_path,content,job.path,job)\n'
                      ' end\n'
                      ' local function obsolete_wal_writer(wal_path,tmp_path,content,job)\n')
    runtime = section(runtime, ' local function obsolete_wal_writer(', ' local function wal_calc_md5_24(', '')
    runtime = replace(runtime, ' local function wal_read_base_md5(path)',
                      text('ac_disk_v363') + '\n S.__gm_atomic_save_v363=atomic_save\n'
                      ' local function wal_read_base_md5(path)')
    runtime = replace(runtime, '  if pos>len then return nil end',
                      '  if pos>len or len>64*1024*1024 then return nil end')
    runtime = replace(runtime, "   if b==123 then -- '{'",
                      "   if b==123 then -- '{'\n    if sp>=32 or has_k[sp]==false and sp>0 then return nil end")
    for expr in ('tbl','val'):
        assignment = f'stack[sp][kstack[sp]]={expr}'
        runtime = replace(runtime, assignment, 'if stack[sp][kstack[sp]]~=nil then return nil end\n'
                          + '     ' + assignment)
    runtime = replace(runtime, '     if val==nil then return nil end',
                      '     if finite(val)==nil then return nil end')
    runtime = replace(runtime, '  local r32,wal_ptime=wal_build_snapshot(hero_data)',
                      '  if not save_ready_for_story() or not audit_save_items_v363(ac_api) then return false end\n'
                      '  local r32,wal_ptime=wal_build_snapshot(hero_data)')
    runtime = replace(runtime, '   local ps_sig=ac_api.hash16(payload,\'WAL2_BODY_V355\')\n'
                      '   local ok_w,wmeta_or_err=ac_api.verify_wal2_header(hdr,exp_role,exp_commit,dat_seq,ps_sig)',
                      '   local ok_w,wmeta_or_err=ac_api.verify_wal2_header(hdr,exp_role,exp_commit,dat_seq,\n'
                      '    payload,dat_meta and dat_meta.slot,dat_meta and dat_meta.legacy)')
    runtime = runtime.replace('dat_meta.base_commit or base_md5,dat_meta.save_seq or 1)',
                              'dat_meta.base_commit or base_md5,dat_meta.save_seq or 1,dat_meta.legacy)')
    runtime = replace(runtime, 'wmeta_or_err.base_commit,wmeta_or_err.save_seq)',
                      'wmeta_or_err.base_commit,wmeta_or_err.save_seq,dat_meta and dat_meta.legacy)')
    runtime = replace(runtime, '  if not ok_r or type(raw)~=\'string\' or #raw<64 then',
                      '  if not ok_r or type(raw)~=\'string\' or #raw<64 or #raw>64*1024*1024 then\n'
                      '   if ok_r then mark_rejected_wal(path,raw) end')
    runtime = replace(runtime, "   if type(ac_api)=='table' and type(ac_api.write_diag_log)=='function' then\n"
                      "    pcall(ac_api.write_diag_log,'W_WAL_MISMATCH_KEPT','load')\n"
                      '   end',
                      '   mark_rejected_wal(path,raw)')
    runtime = replace(runtime, "    if type(ac_api.write_diag_log)=='function' then\n"
                      "     pcall(ac_api.write_diag_log,'W_WAL_MISMATCH_KEPT','load')\n"
                      '    end',
                      '    mark_rejected_wal(path,raw)')
    runtime = replace(runtime, '    or type(tbl[4].save_info)~=\'table\' or type(tbl[8])~=\'table\' then',
                      "    or type(tbl[4].save_info)~='table' or type(tbl[8])~='table' then\n"
                      '    mark_rejected_wal(path,raw)')
    runtime = replace(runtime, '   wal_state_v343.wal_loads=wal_state_v343.wal_loads+1',
                      '   wal_state_v343.kept_wal[path]=nil\n   wal_state_v343.wal_loads=wal_state_v343.wal_loads+1')
    runtime = replace(runtime, '  wal_state_v343.base_md5_cache[path]=base_md5\n  local core=G_ROOT.核心',
                      '  if dat_meta then\n'
                      '   ac_api.bind_session(dat_meta.role_id,dat_meta.slot,dat_meta.base_commit,dat_meta.save_seq,dat_meta.legacy)\n'
                      '  end\n'
                      '  wal_state_v343.base_md5_cache[path]=base_md5\n  local core=G_ROOT.核心')
    runtime = replace(runtime, '  local payload_md5=wal_calc_md5_24(payload)\n  if type(payload_md5)',
                      "  local payload_tag=type(ac_api)=='table' and ac_api.hash16(payload,'WAL2_BODY_V355')\n"
                      '  if type(payload_tag)')
    runtime = replace(runtime, "     local ps_sig=ac_api.hash16(payload,'WAL2_BODY_V355')\n     header=",
                      '     header=')
    runtime = replace(runtime, '},ps_sig)', '},payload_tag)')
    runtime = replace(runtime, '   local calc_md5=wal_calc_md5_24(payload)\n'
                      '   if calc_md5 then wal_state_v343.last_payload_md5[path]=calc_md5 end',
                      '   wal_state_v343.last_payload_md5[path]=wmeta_or_err.payload_tag')
    runtime = section(runtime, ' local function wal_calc_md5_24(', ' local function wal_is_eligible_path(', '')
    runtime = replace(runtime, "    if wal_atomic_write(job.wal_path,job.tmp_path,header..payload,job) then",
                      "    if type(header)=='string' and wal_atomic_write(job.wal_path,job.tmp_path,header..payload,job) then\n"
                      '     S.__gm_ac_state_v355.session.save_seq=job.save_seq')
    runtime = replace(runtime, "    if type(header)~='string' then\n"
                      "     header=WAL_MAGIC..'|'..job.base_md5..'|'..tostring(job.ptime)..'|'..payload_md5..'\\n'\n"
                      '    end\n', '')
    runtime = runtime.replace('last_payload_md5','last_payload_tag').replace('payload_md5','payload_tag')
    runtime = replace(runtime, '  if S.__gm_ac_locked_v355 or not S.__gm_ac_ready_v355 then\n'
                      "   if is_manual and type(ac_st)=='table' then ac_st.manual_save_status='rejected' end",
                      "  if not is_laishi() then return false end\n"
                      '  if not save_ready_for_story() or (protected_dat_path(path) and not audit_save_items_v363(S.__gm_ac_api_v355)) then\n'
                      "   if is_manual and type(ac_st)=='table' then ac_st.manual_save_status='rejected' end")
    dat_wrap = text('dat_wrap_v359').replace('wal_is_eligible_path(path)', 'protected_dat_path(path)')
    dat_wrap = dat_wrap.replace(' if S.__gm_ac_locked_v355 or not S.__gm_ac_ready_v355 then return nil end\n',
                                ' if not save_ready_for_story() then return nil end\n')
    dat_wrap = dat_wrap.replace("   pcall(ac_api.write_diag_log,'E_DAT_HEADER_WRITE_ABORT','save')",
                                "   pcall(ac_api.write_diag_log,ac_api.dat_write_error,'save')")
    runtime = section(runtime, ' S.__gm_dat_wrap_v358=function(', '\n S.__gm_dat_unwrap_v358=function(', dat_wrap)
    runtime = replace(runtime, '  if not is_laishi() or not wal_is_eligible_path(path) then return raw_dat,false end\n'
                      '  if not S.__gm_ac_ready_v355 then return nil,true end',
                      '  if not is_laishi() or not protected_dat_path(path) then return raw_dat,false end\n'
                      '  if not save_ready_for_story() then return nil,true end')
    runtime = replace(runtime, '  if write_ok==false then', '  if write_ok~=true then')
    clock_tick="  if type(S.__gm_ac_tick_v355)=='function' then pcall(S.__gm_ac_tick_v355,now_ms()) end\n"
    half_mp_tick=("  if is_laishi() and type(S.游戏技能组)=='table' and type(S.__gm_half_mp_state_v356)=='table'"
                  " and S.__gm_half_mp_state_v356.last_tbl~=S.游戏技能组 then pcall(S.__gm_half_mp_sync_all_v356,false) end\n")
    runtime = replace(runtime,clock_tick+half_mp_tick,half_mp_tick+clock_tick)
    runtime = replace(runtime, '  if type(r32)~=\'table\' then return false end',
                      "  if type(r32)~='table' then return false end\n"
                      '  if not S.__gm_check_transaction_snapshot_v363(r32) then return false end')
    runtime = replace(runtime, '  local is_manual=wal_state_v343.next_save_manual==true',
                      '  if not S.__gm_before_persist_v363() then return true end\n'
                      '  local is_manual=wal_state_v343.next_save_manual==true')
    runtime = replace(runtime, '  if not is_laishi() or not protected_dat_path(path) then return raw_dat end',
                      '  if not is_laishi() or not protected_dat_path(path) then return raw_dat end\n'
                      '  if not S.__gm_before_persist_v363() then return nil end')
    runtime = replace(runtime, ' local function wal_frame_tick_v343()\n',
                      text('ac_transactions_v363') + '\n local function wal_frame_tick_v343()\n'
                      '  S.__gm_abort_unfinished_v363()\n')
    runtime = replace(runtime, "    pcall(wal_delete_file,path..'.wal')",
                      "    if not wal_state_v343.kept_wal[path] then pcall(wal_delete_file,path..'.wal') end")
    runtime = replace(runtime, '  if (not wal_state_v343.force_vanilla) and is_laishi() and wal_is_eligible_path(path) then',
                      '  if protected_dat_path(path) then S.__gm_ac_api_v355.init_role_seed(hero_data) end\n'
                      '  if (not wal_state_v343.force_vanilla) and is_laishi() and wal_is_eligible_path(path) then')
    runtime = replace(runtime, '      st.start_ms=t\n      st.due_ms=t+CYCLE_MS',
                      '      st.start_ms=t\n      st.due_ms=t+CYCLE_MS\n'
                      "      if type(S.__gm_boss_interval_v363)=='function' then S.__gm_boss_interval_v363(true) end")
    runtime = replace(runtime, '   if t<st.due_ms then return end\n   st.due_ms=nil',
                      '   if t<st.due_ms then return end\n'
                      "   if type(S.__gm_boss_interval_v363)=='function' and not S.__gm_boss_interval_v363(false) then return end\n"
                      '   st.due_ms=nil')
    runtime = restore_manual_save(runtime)
    fingerprints, _ = extract_build_fingerprints(database, secret)
    source = replace(upgrade_core(database_fragment), '  hash16=sign_v363,',
                     "  hash16=sign_v363,\n  validate_decoded_save=validate_decoded_save,\n"
                     "  ensure_static_resource=ensure_static_resource,\n"
                     "  init_role_seed=get_or_init_role_seed,\n"
                     "  verify_oil_plan=verify_oil_plan,\n"
                     "  audit_wallet=audit_wallet,\n"
                     "  audit_socket_rows=audit_socket_rows,\n"
                     "  audit_role_state=audit_role_state,\n"
                     "  audit_storage_layout=audit_storage_layout,\n"
                     "  begin_equipment_change=begin_equipment_change,\n"
                     "  seal_equipment_change=seal_equipment_change,\n"
                     "  wal_kept_notice='W_WAL_MISMATCH_KEPT',\n"
                     "  transaction_rollback_error='E_TRANSACTION_ROLLBACK',\n"
                     "  transaction_commit_error='W_TRANSACTION_NOT_COMMITTED',\n"
                     "  dat_write_error='E_DAT_HEADER_WRITE_ABORT',\n  dat_atomic_error='E_DAT_ATOMIC_WRITE',")
    runtime = replace(runtime, ' -- __GM_AC_PAYLOAD_V355__',
                      obfuscate_ac_module(source, fingerprints, secret))
    assert all(word not in runtime for word in ('rawset', 'GMDAT2', 'GMWAL2', 'E_DAT_HEADER_WRITE_ABORT'))
    assert all(len(raw := char.encode('gbk')) != 2 or raw[1] != 0x5c for char in runtime)
    assert assert_luajit20_local_limits(runtime) == (183, '<main>')
    return runtime


def restore_manual_save(runtime):
    begin, end = ' local function sync_save_btn_v342()', ' S.__gm_sync_save_btn_v342='
    previous = text('runtime_v355')
    button = previous[previous.index(begin):previous.index(end)]
    runtime = section(runtime, begin, end, button)
    return section(runtime, "  elseif ok then\n   if t==nil then t=now_ms() end\n",
                   '\n end\n S.__gm_save_btn_click_v342',
                   "  else\n   show_save_toast('存档未提交，原存档已保留',false)\n  end")


def story_check(proto, register, comparison='ISEQS', story='前尘忆梦'):
    return [
        ad('GGET',register,gcid(proto,'Ux雌')),
        ad('ISF',0,register), 0,
        abc('TGETS',register,register,small_key(proto,'版本选择')),
        ad(comparison,register,gcid(proto,story)), 0,
    ]


def init_failure_notice(proto, register):
    ux=gcid(proto,'Ux雌')
    ui=small_key(proto,'托管显示')
    msg=small_key(proto,'屏幕提示')
    message=gcid(proto,'防护初始化失败，存档未更改')
    return [
        ad('GGET',register,ux), ad('ISF',0,register),0,
        abc('TGETS',register,register,ui), ad('ISF',0,register),0,
        abc('TGETS',register,register,msg), ad('ISF',0,register),0,
        ad('KSTR',register+1,message),ad('KSHORT',register+2,65535),
        abc('CALL',register,1,3),
    ]


def patch_writer(dump):
    proto=Proto(dump.protos[253].raw,253)
    assert proto.bc[601] == ad('GGET',38,65)
    assert proto.bc[602] == abc('TGETS',38,38,110)
    hook=small_key(proto,'__gm_write_dat_v363')
    entry=story_check(proto,3)
    out_of_scope=story_check(proto,38,'ISNES')
    notice=init_failure_notice(proto,3)
    sections={
        0:entry+[proto.bc[0]],
        4:notice+[proto.bc[4]],
        583:out_of_scope+proto.bc[601:603]+[0,proto.bc[583]],
        601:[ad('UGET',38,0)],602:[abc('TGETS',38,38,hook)],
    }
    branches=[(0,2,(0,len(entry)),3),(0,5,12,3),
              (583,2,(583,9),38),(583,5,(583,9),38),(583,8,603,38)]
    branches.extend((4,pc,(4,len(notice)),3) for pc in (2,5,8))
    dump.protos[253]=splice(proto,sections,branches)


def patch_reader(dump):
    proto=Proto(dump.protos[256].raw,256)
    assert proto.bc[1149] == ad('UGET',32,0)
    hook=small_key(proto,'__gm_validate_dat_v363')
    locked=small_key(proto,'__gm_ac_locked_v355')
    entry=story_check(proto,32)
    notice=init_failure_notice(proto,32)
    # Both the original DAT decoder and WAL restoration join here with R4
    # populated, before either applies any tables to the player.
    check = [
        ad('UGET',32,0), abc('TGETS',32,32,hook),
        ad('ISF',0,32), 0,
        ad('MOV',33,0), ad('MOV',34,4), ad('MOV',35,2),
        abc('CALL',32,2,4), ad('IST',0,32), 0,
        ad('KPRI',32,1), ad('RET1',32,2),
        proto.bc[1149],
    ]
    lock_check=[ad('UGET',32,0),abc('TGETS',32,32,locked),ad('ISF',0,32),0,
                ad('KPRI',32,1),ad('RET1',32,2),proto.bc[6]]
    sections={0:entry+[proto.bc[0]],4:notice+[proto.bc[4]],6:lock_check,1149:entry+check}
    offset=len(entry)
    branches=[(0,2,(0,offset),32),(0,5,1112,32),
              (6,3,(6,6),32),(6,6,1112,32),
              (1149,2,(1149,offset),32),(1149,5,(1149,offset+12),32),
              (1149,offset+3,(1149,offset+10),32),(1149,offset+9,(1149,offset+12),32)]
    branches.extend((4,pc,(4,len(notice)),32) for pc in (2,5,8))
    dump.protos[256]=splice(proto,sections,branches)


def patch_exit(dump):
    proto=Proto(dump.protos[99].raw,99)
    assert proto.bc[9] == ad('UGET',3,0)
    entry=story_check(proto,3)
    dump.protos[99]=splice(proto,{9:entry+[proto.bc[9]]},
                           ((9,2,(9,len(entry)),3),(9,5,23,3)))


def patch_observer_dispatch(dump):
    proto=Proto(dump.protos[460].raw,460)
    entry=[]
    branches=[]
    for name in (HEALTH_EVENT,LEDGER_EVENT,READY_EVENT,TRANSACTION_EVENT,MOB_EVENT,
                 DERIVED_EVENT,BUFF_EVENT,SKILL_CHECK_EVENT):
        hook=small_key(proto,name)
        start=len(entry)
        entry.extend((ad('ISNES',0,hook),0,ad('UGET',3,0),abc('TGETS',3,3,hook),ad('RET1',3,2)))
        branches.append((0,start+1,(0,start+5),3))
    dump.protos[460]=splice(proto,{0:entry+[proto.bc[0]]},branches)


def patch_dat_menu(dump):
    for index in (178,182):
        proto=Proto(dump.protos[index].raw,index)
        fn=proto.params
        story=story_check(proto,fn,'ISNES','来世续缘')
        guard=[
            ad('GGET',fn,gcid(proto,'Sys')),ad('ISF',0,fn),0,
            abc('TGETS',fn,fn,small_key(proto,'get')),ad('ISF',0,fn),0,
            ad('KSTR',fn+1,gcid(proto,READY_EVENT)),abc('CALL',fn,2,2),
            ad('ISF',0,fn),0,abc('CALL',fn,2,1),ad('IST',0,fn),0,
        ]
        notice=init_failure_notice(proto,fn)
        failed=len(story)+len(guard)
        tail=failed+len(notice)
        branches=[(0,pc,(0,tail+2),fn) for pc in (2,5,len(story)+12)]
        branches.extend((0,len(story)+pc,(0,failed),fn) for pc in (2,5,9))
        branches.extend((0,failed+pc,(0,tail),fn) for pc in (2,5,8))
        entry=story+guard+notice+[ad('KPRI',fn,1),ad('RET1',fn,2),proto.bc[0]]
        dump.protos[index]=splice(proto,{0:entry},branches)


def patch_quest_reward(dump):
    proto=Proto(dump.protos[119].raw,119)
    register=proto.frame
    proto.frame+=6
    replacements={}
    branches=[]
    for pc,phase,args in ((0,'template',(0,)),(138,'begin',(0,2,3,4)),(152,'items',(0,)),(231,'finish',(0,))):
        name='__gm_verify_quest_rule_v363' if phase=='template' else '__gm_quest_reward_v363'
        setup=[] if phase=='template' else [ad('KSTR',register+1,gcid(proto,phase))]
        fragment=[ad('UGET',register,0),abc('TGETS',register,register,small_key(proto,name)),
                  ad('ISF',0,register),0,*setup,
                  *(ad('MOV',register+1+len(setup)+i,source) for i,source in enumerate(args)),
                  abc('CALL',register,2,1+len(setup)+len(args)),ad('IST',0,register),0,
                  ad('KPRI',register,1),ad('RET1',register,2)]
        branches.extend((pc,pos,(pc,len(fragment)),register) for pos in (3,len(fragment)-3))
        replacements[pc]=[*fragment,proto.bc[pc]]
    dump.protos[119]=splice(proto,replacements,branches)


def patch_rule_registration(dump):
    proto=Proto(dump.protos[488].raw,488)
    register=proto.frame
    proto.frame+=3
    key=small_key(proto,'__gm_register_rule_v363')
    replacements={}
    branches=[]
    for pc in (151,161):
        fragment=[proto.bc[pc],ad('UGET',register,0),abc('TGETS',register,register,key),
                  ad('ISF',0,register),0,ad('MOV',register+1,0),ad('MOV',register+2,1),
                  abc('CALL',register,1,3)]
        branches.append((pc,4,pc+1,register))
        replacements[pc]=fragment
    dump.protos[488]=splice(proto,replacements,branches)


def transaction_fragment(proto, pc, register, phase, kind, args=(), prefix=(), rejected=1, skip_original=False):
    story=story_check(proto,register,'ISNES','来世续缘')
    rendezvous=[
        ad('GGET',register,gcid(proto,'Sys')),ad('ISF',0,register),0,
        ad('KSTR',register+1,gcid(proto,'get')),abc('TGETV',register,register,register+1),
        ad('ISF',0,register),0,
        ad('KSTR',register+1,gcid(proto,TRANSACTION_EVENT)),abc('CALL',register,2,2),
        ad('ISF',0,register),0,
        ad('KSTR',register+1,gcid(proto,phase)),ad('KSTR',register+2,gcid(proto,kind)),
        *(ad('KPRI',register+3+offset,0) if source is None else ad('MOV',register+3+offset,source)
          for offset,source in enumerate(args)),
        abc('CALL',register,2,3+len(args)),
    ]
    offset=len(prefix)+len(story)
    branch=[]
    check=[]
    if phase!='abort':
        check=[ad('IST',0,register),0,ad('KPRI',register,rejected),ad('UCLO',0,32768),ad('RET1',register,2)]
        done=pc+1 if skip_original else (pc,offset+len(rendezvous)+len(check))
        branch.append((pc,offset+len(rendezvous)+1,done,register))
    failure=offset+len(rendezvous)+(2 if check else 0)
    tail=offset+len(rendezvous)+len(check)
    branch.extend((pc,offset+location,(pc,failure),register) for location in (2,6,10))
    branch.extend((pc,len(prefix)+location,(pc,tail),register) for location in (2,5))
    return [*prefix,*story,*rendezvous,*check],branch


def patch_inventory_transactions(dump):
    for index in (150,181,217,220):
        proto=Proto(dump.protos[index].raw,index)
        register=proto.frame
        welcome=index in (150,181)
        kind='welcome' if welcome else 'purchase'
        proto.frame+=7
        edits,branches={},[]
        plan=[(38,'begin',(),False),(46,'finish',(),True),(53,'abort',(),False)] if welcome else [
            (142,'begin',(3,1,9,2),False),(162,'finish',(),False),(145,'abort',(),False)]
        for pc,phase,args,after in plan:
            instruction=proto.bc[pc]
            fragment,jumps=transaction_fragment(
                proto,pc,register,phase,kind,args,prefix=[instruction] if after else (),
                rejected=1 if welcome else 2)
            # For the welcome marker, continue at the following original
            # instruction after the finish call. Never assign the marker twice.
            edits[pc]=fragment+([instruction] if not after else [ad('MOV',register,register)])
            branches.extend(jumps)
        dump.protos[index]=splice(proto,edits,branches)


EQUIPMENT_TRANSACTIONS = {
    275: ('enhance', (
        (214,'begin',(1,3,2,8,None,7),True),
        (217,'expect',(10,8),False),
        (249,'seal',(),False),
        (276,'finish',(),False),
    )),
    276: ('affix', (
        (178,'begin',(1,3,2,6,7,5),True),
        (180,'expect',(9,6),False),
        (186,'expect',(9,7),False),
        (210,'seal',(),False),
        (229,'finish',(),False),
    )),
}


def patch_equipment_transactions(dump):
    for index,(kind,plan) in EQUIPMENT_TRANSACTIONS.items():
        proto=Proto(dump.protos[index].raw,index)
        register=proto.frame
        proto.frame+=9
        edits,branches={},[]
        for pc,phase,args,skip in plan:
            fragment,jumps=transaction_fragment(proto,pc,register,phase,kind,args,rejected=0,skip_original=skip)
            edits[pc]=fragment+[proto.bc[pc]]
            branches.extend(jumps)
        dump.protos[index]=splice(proto,edits,branches)


def patch_sales(dump):
    for index,positions in ((37,((306,314),(1407,1415))),(24,((0,9),)),(28,((0,9),))):
        proto=Proto(dump.protos[index].raw,index)
        register=proto.frame
        proto.frame+=7
        edits,branches={},[]
        for start,stop in positions:
            if index==37:
                prefix,args=(),(5,6)
            else:
                assert proto.nuv in (2,3)
                prefix=[ad('UGET',register+5,1),ad('UGET',register+6,0)]
                args=(register+5,register+6)
            for pc,phase,args_,prefix_ in ((start,'begin',args,prefix),(stop,'finish',(),())):
                fragment,jumps=transaction_fragment(proto,pc,register,phase,'sale',args_,prefix_,rejected=0)
                edits[pc]=fragment+[proto.bc[pc]]
                branches.extend(jumps)
            if index==37 and stop==314:
                assert proto.bc[314]==ad('JMP',7,32781)
                branches.append((314,len(edits[314])-1,328,7))
        if index==37:
            for pc,value in ((1058,2),(1063,9),(4251,2),(4257,9)):
                assert proto.bc[pc]==abc('TSETV',value,8,7)
                fragment,jumps=transaction_fragment(proto,pc,register,'socket','gem',(8,7,value),
                                                    rejected=0,skip_original=True)
                edits[pc]=fragment+[proto.bc[pc]]
                branches.extend(jumps)
        dump.protos[index]=splice(proto,edits,branches)


TRANSFER_CONTROLS = {12:'swap',17:'take',19:'place'}


def patch_transfer_controls(dump):
    for index,kind in TRANSFER_CONTROLS.items():
        proto=Proto(dump.protos[index].raw,index)
        register=proto.frame
        proto.frame+=5
        fragment,branches=transaction_fragment(proto,0,register,'transfer',kind,(0,),rejected=0)
        edits={0:fragment+[proto.bc[0]]}
        if index==12:
            assert proto.bc[0]==ad('JMP',16,33018)
            branches.append((0,len(fragment),251,16))
            for pc in (66,77):
                word=proto.bc[pc]
                assert proto.gc((word>>16)&255)=='数量'.encode('gbk')
                fragment,jumps=transaction_fragment(proto,pc,register,'transfer_count',kind,
                                                    (word>>24,(word>>8)&255),rejected=0,skip_original=True)
                edits[pc]=fragment+[word]
                branches.extend(jumps)
        dump.protos[index]=splice(proto,edits,branches)


SPIRIT_ENERGY_STORES=(18,28,123,137,217,231,822,1366)


def patch_spirit_energy(dump):
    proto=Proto(dump.protos[278].raw,278)
    register=proto.frame
    proto.frame+=5
    edits,branches={},[]
    for pc in SPIRIT_ENERGY_STORES:
        word=proto.bc[pc]
        assert word==abc('TSETB',(word>>8)&255,word>>24,2)
        fragment,jumps=transaction_fragment(proto,pc,register,'spirit','energy',
                                            (word>>24,(word>>8)&255),rejected=0,skip_original=True)
        edits[pc]=fragment+[word]
        branches.extend(jumps)
    dump.protos[278]=splice(proto,edits,branches)


def public_observer(proto, register, event, args):
    # Native event code may only ask for this observer through the public Sys
    # interface. The callback doesn't return the private state or signing API.
    return [
        ad('GGET',register,gcid(proto,'Sys')),ad('ISF',0,register),0,
        abc('TGETS',register,register,small_key(proto,'get')),ad('ISF',0,register),0,
        ad('KSTR',register+1,gcid(proto,event)),abc('CALL',register,2,2),
        ad('ISF',0,register),0,*args,abc('CALL',register,1,1+len(args)),
    ]


def patch_learned_skills(dump):
    for index,sites in SKILL_WRITES.items():
        proto=Proto(dump.protos[index].raw,index)
        register=proto.frame
        proto.frame+=6
        entry=SKILL_GATES[index]
        fragment,branches=transaction_fragment(proto,entry,register,'check_skill','ready')
        replacements={entry:[*fragment,proto.bc[entry]]}
        for pc,operation,key in sites:
            write=proto.bc[pc]
            assert write&255==abc('TSETV' if operation=='new' else 'TSETB',0,0,0)&255
            if operation=='new':
                assert write>>16&255==key
            fragment,jumps=transaction_fragment(proto,pc,register,'learned_skill',operation,
                                                (write>>24,key,write>>8&255),skip_original=True)
            replacements[pc]=[*fragment,write]
            branches.extend(jumps)
        dump.protos[index]=splice(proto,replacements,branches)


def patch_daily_reward(dump):
    proto=Proto(dump.protos[109].raw,109)
    register=proto.frame
    proto.frame+=8
    pc=75
    fragment,branches=transaction_fragment(proto,pc,register,'daily','double_time',(2,4,3,6,9))
    dump.protos[109]=splice(proto,{pc:[*fragment,proto.bc[pc]]},branches)


def patch_escort_reward(dump):
    index=286
    proto=Proto(dump.protos[index].raw,index)
    register=proto.frame
    proto.frame+=5
    replacements={}
    branches=[]
    assert numbers(proto)[0][2]==20000 and numbers(proto)[0][0]==1
    for pc,phase,args in ((151,'begin',(2,3)),(171,'finish',())):
        fragment,jumps=transaction_fragment(proto,pc,register,phase,'escort_refund',args,rejected=0)
        replacements[pc]=[*fragment,proto.bc[pc]]
        branches.extend(jumps)
    for pc,phase in ((285,'lottery'),(296,'escort_items'),(362,'finish')):
        fragment,jumps=transaction_fragment(proto,pc,register,phase,'escort',(5,),rejected=0)
        if pc==362:
            # The cart despawn and success message follow the durable commit.
            delayed=proto.bc[306:335]
            assert len(delayed)==29
            tail=(pc,len(fragment)+len(delayed))
            jumps=[(source,location,tail if location in (2,5) else target,slot)
                   for source,location,target,slot in jumps]
            fragment.extend(delayed)
            replacements[179]=[0]
            branches.append((179,0,tail,6))
        replacements[pc]=[*fragment,proto.bc[pc]]
        branches.extend(jumps)
    skip=story_check(proto,register,'ISNES','来世续缘')
    replacements[306]=[*skip,0,proto.bc[306]]
    branches.extend((306,pos,(306,7),register) for pos in (2,5))
    branches.append((306,6,335,register))
    dump.protos[index]=splice(proto,replacements,branches)


def patch_skill_cast(dump,index):
    proto=Proto(dump.protos[index].raw,index)
    register=proto.frame
    proto.frame+=2
    fragment=public_observer(proto,register,SKILL_CHECK_EVENT,[ad('MOV',register+1,0)])
    fragment[-1:]=[abc('CALL',register,2,2),ad('IST',0,register),0,
                   ad('KPRI',register,1),ad('RET1',register,2)]
    branches=[(0,pc,(0,len(fragment)),register) for pc in (2,5,9,len(fragment)-3)]
    dump.protos[index]=splice(proto,{0:[*fragment,proto.bc[0]]},branches)


def patch_buff_instances(dump):
    for index,sites in BUFF_HOOKS.items():
        proto=Proto(dump.protos[index].raw,index)
        register=proto.frame
        proto.frame+=4
        replacements={}
        branches=[]
        for pc,phase in sites:
            args=[ad('MOV' if phase in ('create','template') else 'UGET',register+1,5 if phase=='create' else 0),
                  ad('KSTR',register+2,gcid(proto,phase))]
            if phase in ('create','template'):
                args.append(ad('MOV',register+3,7 if phase=='create' else 1))
            fragment=public_observer(proto,register,BUFF_EVENT,args)
            fragment[-1]=abc('CALL',register,2,1+len(args))
            if phase=='clock':
                write=proto.bc[pc]
                assert write&255==abc('TSETS',0,0,0)&255
                replacements[pc]=[write,*fragment]
                branches.extend((pc,pos,pc+1,register) for pos in (3,6,10))
                continue
            if phase in ('verify','template'):
                fragment.extend((ad('IST',0,register),0,ad('RET0',0,1)))
                branches.append((pc,len(fragment)-2,(pc,len(fragment)),register))
            branches.extend((pc,pos,(pc,len(fragment)),register) for pos in (2,5,9))
            replacements[pc]=[*fragment,proto.bc[pc]]
        dump.protos[index]=splice(proto,replacements,branches)


def patch_health_deductions(dump, plans):
    for index,pc,stat,result,cost in plans:
        proto=Proto(dump.protos[index].raw,index)
        store=proto.bc[pc]
        assert (store >> 8) & 255 == result
        assert proto.gc((store >> 16) & 255) == stat.encode()
        fn=proto.frame
        proto.frame+=5
        stat_key=gcid(proto,stat)
        args=[
            ad('MOV',fn+1,0),ad('KSTR',fn+2,stat_key),ad('MOV',fn+3,result),
            ad('UNM' if stat=='mp' else 'MOV',fn+4,cost),
        ]
        fragment=[store,*public_observer(proto,fn,HEALTH_EVENT,args)]
        branches=[(pc,branch,pc+1,fn) for branch in (3,6,10)]
        dump.protos[index]=splice(proto,{pc:fragment},branches)


def patch_mob_health(dump, plans):
    for index,actor,positions in plans:
        proto=Proto(dump.protos[index].raw,index)
        register=proto.frame
        proto.frame+=2
        updates={}
        branches=[]
        for pc in positions:
            word=proto.bc[pc]
            assert proto.gc((word>>16)&255)==b'hp'
            arg=[ad('MOV',register+1,actor)]
            updates[pc]=[word,*public_observer(proto,register,MOB_EVENT,arg)]
            branches.extend((pc,k,pc+1,register) for k in (3,6,10))
        dump.protos[index]=splice(proto,updates,branches)


def patch_actor_attributes(dump,index):
    proto=Proto(dump.protos[index].raw,index)
    register=proto.frame
    proto.frame+=2
    pc=len(proto.bc)-1
    tail=public_observer(proto,register,DERIVED_EVENT,[ad('MOV',register+1,0)])
    branches=[(pc,relative,(pc,len(tail)),register) for relative in (2,5,9)]
    dump.protos[index]=splice(proto,{pc:tail+[proto.bc[pc]]},branches)


def patch_ledger(dump, index, events):
    proto=Proto(dump.protos[index].raw,index)
    fn=proto.frame
    proto.frame+=4
    edits={}
    branches=[]
    for pc,hero,kind,value in events:
        assert proto.bc[pc] & 255 in (abc('TSETB',0,0,0),abc('TSETS',0,0,0))
        args=[ad('MOV',fn+1,hero),ad('KSTR',fn+2,gcid(proto,kind)),ad('MOV',fn+3,value)]
        edits[pc]=[proto.bc[pc],*public_observer(proto,fn,LEDGER_EVENT,args)]
        branches.extend((pc,branch,pc+1,fn) for branch in (3,6,10))
    dump.protos[index]=splice(proto,edits,branches)


def patch_stack_writes(dump):
    for index,positions in STACK_WRITES.items():
        proto=Proto(dump.protos[index].raw,index)
        assert proto.uv[:2]==b'\x00\xc0'
        hook=small_key(proto,'__gm_stack_count_v363')
        fn=proto.frame
        proto.frame+=3
        edits={}
        branches=[]
        for pc in positions:
            word=proto.bc[pc]
            assert proto.gc((word >> 16) & 255)=='数量'.encode('gbk')
            count,item=(word >> 8) & 255,word >> 24
            edits[pc]=[
                ad('UGET',fn,0),abc('TGETS',fn,fn,hook),ad('ISF',0,fn),0,
                ad('MOV',fn+1,item),ad('MOV',fn+2,count),abc('CALL',fn,2,3),
                ad('IST',0,fn),0,ad('KPRI',fn,1),ad('RET1',fn,2),word,
            ]
            branches.extend(((pc,3,(pc,11),fn),(pc,8,pc+1,fn)))
        dump.protos[index]=splice(proto,edits,branches)


def patch_oil(luck, inventory, lua):
    original=Dump((W/'luck_system_v264.ljbc').read_bytes())
    source=replace(text('luck_system_v264'),'-- RULES_GENERATED',
                   'local Rules=(function()\n'+text('luck_rules_v249')+'\nend)()')
    source=section(source,'  oil.数量=quantity\n',"  if tx.result=='success'",
                   "  local paid\n"
                   "  if E.Ux雌 and E.Ux雌.版本选择=='来世续缘' then\n"
                   "   local pay=S.__gm_pay_oil_v363\n"
                   "   if type(pay)~='function' then return false end\n"
                   "   paid=pay(oil,quantity,source,tx)\n"
                   "   if not paid then return false end\n"
                   "   if not tx then return true end\n"
                   "  else\n"
                   "   oil.数量=quantity\n"
                   "   if not tx or tx.oil~=oil or tx.quantity-1~=quantity then return end\n"
                   "   tx.mount.属性=tx.attrs\n"
                   "   tx.mount.附加=tx.extra\n"
                   "   if tx.hero then tx.hero:属性更新() end\n"
                   "  end\n")
    source=replace(source,'  local extra=mount.附加\n',
                   "  if story=='来世续缘' then\n"
                   "   local prepare=S.__gm_prepare_oil_item_v363\n"
                   "   if type(prepare)~='function' or not prepare(mount) then return false end\n"
                   "  end\n"
                   "  local extra=mount.附加\n")
    a=source.index('   local n=引擎:取随机整数(1,50)')
    b=source.index('   extra.__gm_oil_batch_v263=batch',a)
    source=source[:a]+(
        "   if story=='来世续缘' then\n"
        "    local replacement=S.__gm_replacement_oil_batch_v363\n"
        "    batch=type(replacement)=='function' and replacement(mount,batch) or nil\n"
        "    if not batch then return false end\n"
        "   else\n"+''.join(' '+line+'\n' for line in source[a:b].splitlines())+
        "   end\n")+source[b:]
    compiler=("assert(jit.version:match('^LuaJIT 2%.0')); "
              "io.write(string.dump(assert(loadstring(io.read('*a'),'@luck_system_v264.lua'))()))")
    data=subprocess.run([str(lua),'-e',compiler],input=source.encode('gbk'),capture_output=True,check=True).stdout
    updated=Dump(data)
    assert len(updated.protos)==len(original.protos)
    for ref,new in zip(original.protos,updated.protos,strict=True):
        current=luck.protos[379+ref.idx]
        assert (current.bc,current.uv,current.kgc)==(ref.bc,ref.uv,ref.kgc)
        assert numbers(current)[0]==numbers(ref)[0]
        if ref.idx in (16,18):
            luck.protos[current.idx]=Proto(new.raw,current.idx)
        else:
            assert (new.bc,new.uv,new.kgc)==(ref.bc,ref.uv,ref.kgc)
            assert numbers(new)[0]==numbers(ref)[0]
    consume=Proto(inventory.protos[24].raw,24)
    assert consume.bc[55]==abc('CALL',8,1,4)
    consume_code=[abc('CALL',8,2,4),ad('ISNEP',8,1),0,ad('RET0',0,1)]
    inventory.protos[24]=splice(consume,{55:consume_code},((55,2,56,8),))


def module_packet(dump):
    raw=dump.rebuild()
    assert Dump(raw).rebuild()==raw
    header=bytes.fromhex('0d0f3e03')+struct.pack('<I',len(raw))
    return rc4(header+zlib.compress(raw,9),bytes.fromhex('2621215f5f6b6c5fb2e25f495f30'))


def compiled_database_guard(outer, packet, footer, secret):
    body=outer.rebuild()
    assert body.count(packet)==1
    from_end=len(body)+len(footer)-body.index(packet)
    tag=hmac.new(secret,b'DATABASE_RESOURCE\0'+packet,hashlib.sha256).hexdigest()[:32].upper()
    source=text('ac_resource_v363')
    for marker,value in (
        ('__GM_DATABASE_FROM_END__',str(from_end)),
        ('__GM_DATABASE_LENGTH__',str(len(packet))),
        ('__GM_DATABASE_TAG__',tag),
        ('__GM_ARCHIVE_CIPHER__',ARCHIVE_CIPHER.decode('ascii')),
    ):
        source=replace(source,marker,value)
    return source,from_end


def build(lua, output):
    base = (W / 'game_v362.res').read_bytes()
    assert hashlib.sha256(base).hexdigest() == BASE_SHA
    outer, modules = decode(base,SAVE_MODULES)
    secret = load_hex_build_secret(KEY_PATH_V361, SECRET_ENV_V361, 'v1.361')
    patch_dat_menu(modules[12])
    patch_inventory_transactions(modules[12])
    patch_equipment_transactions(modules[12])
    patch_learned_skills(modules[12])
    patch_daily_reward(modules[12])
    patch_escort_reward(modules[12])
    patch_sales(modules[12])
    patch_spirit_energy(modules[12])
    patch_ledger(modules[12],194,((103,3,'gold_in',0),(176,3,'rep_in',0)))
    patch_ledger(modules[22],62,((833,8,'kill',20),))
    for pi in VERSION_PROTOS:
        proto = modules[12].protos[pi]
        for i in range(proto.nkgc):
            value = proto.gc(i)
            if isinstance(value,bytes) and b'1.362' in value:
                set_string(proto,i,value.replace(b'1.362',b'1.363'))
    database_packet=module_packet(modules[12])
    set_string(outer.protos[0],12,database_packet)
    database_fragment,from_end=compiled_database_guard(outer,database_packet,base[-10:],secret)
    runtime = upgrade_runtime(modules[12], secret, database_fragment)
    compile_check = "assert(jit.version:match('^LuaJIT 2%.0')); assert(loadstring(io.read('*a'),'@runtime'))"
    subprocess.run([str(lua),'-e',compile_check],input=runtime.encode('gbk'),check=True)

    native = modules[14].protos[781]
    prior_runtime = get_runtime(modules[14],'1.361').encode('gbk')
    slot, = (i for i in range(native.nkgc) if native.gc(i) == prior_runtime)
    set_string(native,slot,runtime.encode('gbk'))
    patch_writer(modules[14])
    patch_reader(modules[14])
    patch_exit(modules[14])
    patch_quest_reward(modules[14])
    patch_rule_registration(modules[14])
    patch_observer_dispatch(modules[14])
    patch_stack_writes(modules[14])
    patch_oil(modules[14],modules[34],lua)
    patch_transfer_controls(modules[34])
    patch_buff_instances(modules[40])
    for index,plans in HEALTH_DEDUCTIONS.items():
        patch_health_deductions(modules[index],plans)
    for index,plans in HEALTH_ASSIGNMENTS.items():
        patch_mob_health(modules[index],plans)
    patch_actor_attributes(modules[22],37)
    patch_actor_attributes(modules[26],38)
    patch_skill_cast(modules[22],53)
    patch_skill_cast(modules[26],55)
    for index,dump in modules.items():
        if index!=12:
            set_string(outer.protos[0],index,module_packet(dump).hex().upper().encode())
    payload=outer.rebuild()
    first=len(payload)+10-from_end
    assert payload[first:first+len(database_packet)]==database_packet
    result = rc4(payload,ARCHIVE_CIPHER) + base[-10:]
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_bytes(result)
    print(f'{VERSION} internal candidate: {hashlib.sha256(result).hexdigest()}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runtime',type=Path)
    parser.add_argument('--output',type=Path,default=CANDIDATE)
    args = parser.parse_args()
    build(args.runtime.resolve() if args.runtime else ensure_runtime(),args.output)
