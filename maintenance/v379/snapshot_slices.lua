  -- Capture all mutable data before yielding. Preserve aliases (including cycles)
  -- so the encoder sees the same graph shape as the synchronous serializer.
  local function wal_freeze_snapshot(value, copies, depth)
   local raw=unproxy(value)
   if copies[raw] then return copies[raw] end
   if depth>32 then error('WAL snapshot depth exceeded') end
   local copy={}
   copies[raw]=copy
   for k,v in next,raw do
    local kt,vt=type(k),type(v)
    if kt=='string' or kt=='number' or kt=='boolean' then
     if vt=='table' then
      copy[k]=wal_freeze_snapshot(v,copies,depth+1)
     elseif vt=='string' or vt=='number' or vt=='boolean' then
      copy[k]=v
     end
    end
   end
   return copy
  end

  -- Quest templates are static. Only collect variable names across frames;
  -- the corresponding live variables will be copied in the capture frame.
  local function wal_collect_quest_keys(quests,perf)
   local keys={}
   if type(quests)~='table' then return keys end
   local deadline=perf.clock()+WAL_SLICE_BUDGET_MS
   local function checkpoint()
    if perf.clock()>=deadline then
     coroutine.yield()
     deadline=perf.clock()+WAL_SLICE_BUDGET_MS
    end
   end
   for _,q in pairs(quests) do
    if type(q)=='table' then
     for _,conditions in pairs({[1]=q.接受条件,[2]=q.完成条件}) do
      if type(conditions)=='table' then
       for i=1,#conditions do
        local c=conditions[i]
        if type(c)=='table' and c.类型=='变量' and c.名称~=nil then keys[c.名称]=true end
        checkpoint()
       end
      end
     end
    end
    checkpoint()
   end
   return keys
  end
