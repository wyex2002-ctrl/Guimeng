  -- The asynchronous path visits one entry at a time. It can yield even in
  -- the middle of a large table, without building a per-table key/value array.
  local function wal_auto_push(job,raw)
   local n=job.n+1
   job.n=n
   if job.visiting[raw] then
    job.out[n]='{}'
    return
   end
   job.out[n]='{'
   job.visiting[raw]=true
   job.sp=job.sp+1
   job.stack[job.sp]={raw=raw}
  end

  local function wal_auto_slice(job,frame_started)
   local perf=job.perf
   local clock=perf.clock
   local deadline=frame_started+WAL_SLICE_BUDGET_MS
   if job.auto_stage=='encode' then
    local out,stack=job.out,job.stack
    local steps=0
    while job.sp>0 do
     if steps%32==0 and (clock()>=deadline or steps>=16384) then break end
     local f=stack[job.sp]
     local k,v=next(f.raw,f.cursor)
     if k==nil then
      job.n=job.n+1
      out[job.n]='}'
      job.visiting[f.raw]=nil
      stack[job.sp]=nil
      job.sp=job.sp-1
     else
      f.cursor=k
      job.n=wal_emit_scalar(out,job.n,k)
      if type(v)=='table' then
       wal_auto_push(job,v)
      else
       job.n=wal_emit_scalar(out,job.n,v)
      end
     end
     steps=steps+1
    end
    if job.sp==0 then
     job.auto_stage='join'
     job.join_parts={}
     job.join_pos=1
    end
    perf.encode_peak=math.max(perf.encode_peak or 0,clock()-frame_started)
   else
    local out,parts,pos=job.out,job.join_parts,job.join_pos
    local batches=0
    repeat
     local last=math.min(job.n,pos+255)
     parts[#parts+1]=table.concat(out,'',pos,last)
     pos=last+1
     batches=batches+1
    until pos>job.n or clock()>=deadline or batches>=128
    job.join_pos=pos
    local elapsed=clock()-frame_started
    perf.concat=(perf.concat or 0)+elapsed
    perf.join_peak=math.max(perf.join_peak or 0,elapsed)
    if pos>job.n then
     job.out,job.join_parts=parts,nil
     job.auto_stage=nil
    end
   end
   local elapsed=clock()-frame_started
   perf.encode=perf.encode+elapsed
   perf.peak=math.max(perf.peak,elapsed)
   job.slices=job.slices+1
   job.max_slice_ms=math.max(job.max_slice_ms,elapsed)
   wal_state_v343.slices_total=wal_state_v343.slices_total+1
   return false
  end

  local wal_start_save
