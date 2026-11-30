"""Measure and shorten the non-sliced stages of Laishi's three-second WAL."""
import argparse
import hashlib
from pathlib import Path

from ljtool import rc4
from patch_v139 import W
from patch_v201 import set_string
from patch_v372 import ARCHIVE_CIPHER, bump_versions, module_packet, update_database_tag
from patch_v374 import CANDIDATE as BASE_PATH, replace_once
from resource_tools import decode


BASE_SHA = '6e10028cd373acd7cd5884c3dc69df1fa852dd5b4757e806023f20be788b917c'
CANDIDATE = W / 'game_v375.res'


def time_core(core):
    core = replace_once(core, 'ptime_val,base_md5_opt)\n  if not ac.ready',
                         'ptime_val,base_md5_opt,perf)\n  if not ac.ready')
    core = replace_once(core, '  local ok_bag,err_bag=audit_owned_slots_v355(bag_tbl,true)\n',
                         "  local start=perf and perf.clock()\n"
                         "  local ok_bag,err_bag=audit_owned_slots_v355(bag_tbl,true)\n"
                         "  if perf then perf.check=perf.check+perf.clock()-start end\n"
                         "  start=perf and perf.clock()\n")
    return replace_once(core, '  meta.body_sig=hdr.body_sig\n  meta.hdr_sig=hdr.hdr_sig\n  return hdr,nil',
                         "  meta.body_sig=hdr.body_sig\n  meta.hdr_sig=hdr.hdr_sig\n"
                         "  if perf then perf.sign=perf.sign+perf.clock()-start end\n"
                         "  return hdr,nil")


def time_runtime(runtime, trace):
    helper = (W / 'wal_perf_v375.lua').read_text(encoding='utf-8-sig')
    if trace:
        helper = helper.replace(' local wal_perf_trace_all=false\n', ' local wal_perf_trace_all=true\n')
    runtime = replace_once(runtime, ' local function wal_step_job(budget_ms)\n',
                            helper + '\n local function wal_step_job(budget_ms)\n')
    runtime = replace_once(runtime,
        '  local t0=now_ms()\n  local steps=0',
        ('  local t0=now_ms()\n  local perf=job.perf\n  local frame_started=perf.clock()\n'
         '  local earlier=perf.initial_frame or 0\n  perf.initial_frame=nil\n  local steps=0'))
    runtime = replace_once(runtime,
        '      if dt>job.max_slice_ms then job.max_slice_ms=dt end\n      return false',
        '      if dt>job.max_slice_ms then job.max_slice_ms=dt end\n'
        '      local elapsed=perf.clock()-frame_started\n'
        '      perf.encode=perf.encode+elapsed\n'
        '      perf.peak=math.max(perf.peak,elapsed+earlier)\n'
        '      return false')
    runtime = replace_once(runtime,
        "  local payload=table.concat(out)\n"
        "  local payload_tag=type(ac_api)=='table' and ac_api.hash16(payload,'WAL2_BODY_V355')",
        "  local payload=table.concat(out)\n"
        "  local measured=perf.clock()\n"
        "  perf.encode=perf.encode+measured-frame_started\n"
        "  local payload_tag=type(ac_api)=='table' and ac_api.hash16(payload,'WAL2_BODY_V355')\n"
        "  perf.sign=perf.sign+perf.clock()-measured\n"
        "  local outcome='rejected'")
    runtime = replace_once(runtime, '    wal_state_v343.wal_skipped_same=wal_state_v343.wal_skipped_same+1\n',
                            "    outcome='unchanged'\n    wal_state_v343.wal_skipped_same=wal_state_v343.wal_skipped_same+1\n")
    runtime = replace_once(runtime,
        '    local header=nil\n    if type(ac_api)',
        '    measured=perf.clock()\n    local header=nil\n    if type(ac_api)')
    runtime = replace_once(runtime,
        """    if type(header)=='string' and wal_atomic_write(job.wal_path,job.tmp_path,header..payload,job) then
     S.__gm_ac_state_v355.session.save_seq=job.save_seq""",
        """    perf.sign=perf.sign+perf.clock()-measured
    measured=perf.clock()
    local written=type(header)=='string' and wal_atomic_write(job.wal_path,job.tmp_path,header..payload,job)
    perf.write=perf.clock()-measured
    outcome=written and 'committed' or 'failed'
    if written then
     S.__gm_ac_state_v355.session.save_seq=job.save_seq""")
    runtime = replace_once(runtime,
        '  wal_state_v343.last_max_slice_ms=job.max_slice_ms\n  wal_state_v343.job=nil',
        '  wal_state_v343.last_max_slice_ms=job.max_slice_ms\n'
        '  perf.peak=math.max(perf.peak,perf.clock()-frame_started+earlier)\n'
        '  perf.outcome=outcome\n  perf.bytes=#payload\n'
        '  wal_state_v343.job=nil\n  wal_perf_record(perf)')
    runtime = replace_once(runtime,
        '  local t0=now_ms()\n  if not save_ready_for_story() or not audit_save_items_v363(ac_api) then return false end',
        '  local t0=now_ms()\n  local perf=wal_perf_new()\n  local started=perf.clock()\n'
        '  if not save_ready_for_story() or not audit_save_items_v363(ac_api) then return false end\n'
        '  perf.check=perf.clock()-started\n'
        '  local measured=perf.clock()')
    runtime = replace_once(runtime,
        '  if not S.__gm_check_transaction_snapshot_v363(r32) then return false end\n  local job_meta=nil',
        '  perf.snapshot=perf.clock()-measured\n'
        '  measured=perf.clock()\n'
        '  if not S.__gm_check_transaction_snapshot_v363(r32) then return false end\n'
        '  perf.check=perf.check+perf.clock()-measured\n  local job_meta=nil')
    runtime = replace_once(runtime,
        'r32[8],S.包裹物品组,wal_ptime,base_md5)',
        'r32[8],S.包裹物品组,wal_ptime,base_md5,perf)')
    runtime = replace_once(runtime, '   started_ms=t0,\n   slices=0,',
                            '   started_ms=t0,\n   perf=perf,\n   slices=0,')
    runtime = replace_once(runtime, '  -- Run one budgeted slice immediately if frame budget remains\n',
        '  perf.peak=perf.clock()-started\n'
        '  -- Run one budgeted slice immediately if frame budget remains\n')

    runtime = replace_once(runtime,
        '  if spent<WAL_SLICE_BUDGET_MS then\n   wal_step_job(',
        '  if spent<WAL_SLICE_BUDGET_MS then\n   perf.initial_frame=perf.peak\n   wal_step_job(')
    runtime = replace_once(runtime, '  local ok_write,write_result=pcall(core.写到文件,tmp_path,content)',
        '  local perf=job and job.perf\n'
        '  local disk_start=perf and perf.clock()\n'
        '  local ok_write,write_result=pcall(core.写到文件,tmp_path,content)\n'
        '  if perf then perf.temp_write=perf.clock()-disk_start end')
    runtime = replace_once(runtime, '   local ok_read,written=pcall(core.读入文件,tmp_path)',
        '   disk_start=perf and perf.clock()\n'
        '   local ok_read,written=pcall(core.读入文件,tmp_path)\n'
        '   if perf then perf.readback=perf.clock()-disk_start end')
    runtime = replace_once(runtime, '    local ok_replace,replaced=pcall(function()\n',
        '    disk_start=perf and perf.clock()\n'
        '    local ok_replace,replaced=pcall(function()\n')
    return replace_once(runtime, '    if ok_replace and replaced~=0 then return true end',
        '    if perf then perf.replace=perf.clock()-disk_start end\n'
        '    if ok_replace and replaced~=0 then return true end')


def build(output, *, baseline=False, trace=False):
    base = BASE_PATH.read_bytes()
    if hashlib.sha256(base).hexdigest() != BASE_SHA:
        raise ValueError('Expected the verified v1.374 resource.')
    outer, modules = decode(base, (12, 14))
    database, system = modules[12], modules[14]
    db_original = outer.protos[0].gc(12)
    if not baseline:
        bump_versions(database, system, b'1.374', b'1.375')
    packet = db_original if baseline else module_packet(database)
    set_string(outer.protos[0], 12, packet)

    def edit_core(core):
        core = time_core(core)
        if baseline:
            return core
        core = replace_once(core, "local GAME_PATCH_VER='1.374'", "local GAME_PATCH_VER='1.375'")
        helper = (W / 'ac_hmac_native_v375.lua').read_text(encoding='utf-8-sig')
        return replace_once(core, ' local sign_v363=make_hmac(AC_SECRET)\n',
                             ' local sign_v363\n do\n' + helper + '\n end\n')

    def edit_runtime(runtime):
        runtime = time_runtime(runtime, trace)
        return runtime if baseline else runtime.replace(b'1.374', b'1.375')

    offset_from_end = update_database_tag(
        system, outer, base, db_original, packet, old_version=b'1.374',
        edit_core=edit_core, edit_runtime=edit_runtime,
    )
    set_string(outer.protos[0], 14, module_packet(system).hex().upper().encode())
    body = outer.rebuild()
    offset = len(body) + len(base[-10:]) - offset_from_end
    assert body[offset:offset + len(packet)] == packet
    output.write_bytes(rc4(body, ARCHIVE_CIPHER) + base[-10:])
    print(output.name, output.stat().st_size, hashlib.sha256(output.read_bytes()).hexdigest())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', action='store_true')
    parser.add_argument('--trace', action='store_true')
    parser.add_argument('--output', type=Path, default=CANDIDATE)
    args = parser.parse_args()
    build(args.output, baseline=args.baseline, trace=args.trace)
