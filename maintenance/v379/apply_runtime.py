"""Apply the v1.379 autosave changes to the v1.378 runtime during a private build."""

import re
from pathlib import Path

HERE = Path(__file__).resolve().parent


def replace_once(source, old, new):
    old, new = old.encode('gbk'), new.encode('gbk')
    if source.count(old) != 1:
        raise ValueError('Unexpected v1.378 autosave runtime layout')
    return source.replace(old, new, 1)


def edit_runtime(runtime):
    def snippet(name):
        return (HERE / name).read_text(encoding='utf-8-sig').rstrip()

    def edit(old, new):
        nonlocal runtime
        old = '\n'.join(line[1:] if line.startswith(' ') else line for line in old.split('\n'))
        new = '\n'.join(line[1:] if line.startswith(' ') else line for line in new.split('\n'))
        if '\r\n' in runtime.decode('gbk'):
            old, new = old.replace('\n', '\r\n'), new.replace('\n', '\r\n')
        runtime = replace_once(runtime, old, new)

    edit('  local function wal_build_snapshot(hero_data,defer_controls)',
         snippet('snapshot_slices.lua') + '\n\n  local function wal_build_snapshot(hero_data,defer_controls,quest_keys)')
    edit("   local r22={}\n   if type(S.游戏任务组)=='table' then",
         "   local r22={}\n   if quest_keys then\n    for name in pairs(quest_keys) do r22[name]=ae[name] end\n   elseif type(S.游戏任务组)=='table' then")
    edit('  local function wal_step_job(budget_ms)', snippet('encode_slices.lua') + '\n  local function wal_step_job(budget_ms)')
    edit('   local t0=now_ms()\n   local perf=job.perf',
         snippet('prepare_step.lua') + '\n   local t0=now_ms()\n   local perf=job.perf')
    edit('   if job.content then return wal_commit_job(job,t0,frame_started,earlier) end',
         '   if job.content then return wal_commit_job(job,t0,frame_started,earlier) end\n'
         '   if job.auto_stage then return wal_auto_slice(job,frame_started) end')
    edit('   perf.concat=measured-concat_started','   perf.concat=(perf.concat or 0)+measured-concat_started')
    edit('  local function wal_start_save(path,hero_data,key,is_manual,automatic)',
         '  wal_start_save=function(path,hero_data,key,is_manual,automatic,queued_perf,quest_keys)')
    edit('   local perf=wal_perf_new()\n   automatic=', '   local perf=queued_perf or wal_perf_new()\n   automatic=')
    edit('   perf.check=perf.clock()-started\n   local measured=perf.clock()\n   local r32,wal_ptime=wal_build_snapshot(hero_data,automatic)',
         '   perf.check=perf.check+perf.clock()-started\n   local measured=perf.clock()\n   local r32,wal_ptime=wal_build_snapshot(hero_data,automatic,quest_keys)')
    edit('   perf.snapshot=perf.clock()-measured','   perf.snapshot=(perf.snapshot or 0)+perf.clock()-measured')
    edit('   if is_manual and type(ac_st)==\'table\' then ac_st.manual_save_status=\'queued\' end\n   wal_push_table(job,r32)',
         """   if automatic then
    measured=perf.clock()
    wal_auto_push(job,wal_freeze_snapshot(r32,{},1))
    perf.snapshot=perf.snapshot+perf.clock()-measured
    perf.capture_peak=perf.clock()-started
    perf.peak=math.max(perf.peak or 0,perf.capture_peak)
    job.auto_stage='encode'
    wal_state_v343.job=job
    return true
   end
   if is_manual and type(ac_st)=='table' then ac_st.manual_save_status='queued' end
   wal_push_table(job,r32)""")
    edit('  local function wal_frame_tick_v343()', snippet('schedule_slices.lua') + '\n\n  local function wal_frame_tick_v343()')
    schedule = rb"pcall\(wal_start_save,path,hero_data,('[^'\n]*'),false,true\)"
    runtime, count = re.subn(schedule, rb"pcall(wal_schedule_auto,path,hero_data,\1)", runtime)
    assert count == 1
    edit(r'reused=%s grow_bytes=%d\n',
         r'reused=%s grow_bytes=%d preflight_ms=%.3f quest_peak_ms=%.3f capture_ms=%.3f encode_peak_ms=%.3f join_peak_ms=%.3f\n')
    edit('row.dual_growth or 0))',
         """row.dual_growth or 0,
          row.preflight_peak or 0,row.quest_peak or 0,row.capture_peak or 0,row.encode_peak or 0,row.join_peak or 0))""")
    return runtime.replace(b'1.378', b'1.379')
