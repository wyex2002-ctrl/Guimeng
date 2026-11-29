  local function wal_schedule_auto(path,hero_data,key)
   if S.__gm_ac_locked_v355 or not S.__gm_ac_ready_v355 or active_transaction then return end
   local ac_st=S.__gm_ac_state_v355
   local session=type(ac_st)=='table' and ac_st.session
   if type(session)~='table' then return end
   local perf=wal_perf_new()
   local started=perf.clock()
   if not save_ready_for_story() or not audit_persist_state(S.__gm_ac_api_v355) then return end
   perf.check=perf.clock()-started
   perf.preflight_peak=perf.check
   perf.peak=perf.check
   perf.automatic=true
   local quests=S.游戏任务组
   wal_state_v343.job={
    path=path,role_id=session.role_id,slot=session.slot,token=session.token,
    base_commit=session.base_commit,perf=perf,hero=S.Hero,hero_data=hero_data,key=key,
    quests=quests,prepare=coroutine.create(function() return wal_collect_quest_keys(quests,perf) end),
   }
  end
