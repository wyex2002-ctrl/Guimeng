   if job.prepare then
    local frame_started=job.perf.clock()
    if active_transaction or job.hero~=S.Hero or job.quests~=S.游戏任务组 then
     wal_state_v343.job=nil
     return true
    end
    if not job.quest_keys then
     local ok,keys=coroutine.resume(job.prepare)
     local elapsed=job.perf.clock()-frame_started
     job.perf.snapshot=(job.perf.snapshot or 0)+elapsed
     job.perf.quest_peak=math.max(job.perf.quest_peak or 0,elapsed)
     job.perf.peak=math.max(job.perf.peak,elapsed)
     if not ok then
      wal_state_v343.job=nil
      return true
     end
     if coroutine.status(job.prepare)=='dead' then job.quest_keys=keys end
     return false
    end
    wal_state_v343.job=nil
    local ok,started=pcall(wal_start_save,job.path,job.hero_data,job.key,false,true,job.perf,job.quest_keys)
    return not (ok and started)
   end
