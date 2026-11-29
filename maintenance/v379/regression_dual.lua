local disk={data_opens=0,holds=false,partial_marker=false,flush_fail=false,opens=0}
local function fake_kernel(native)
 local next_handle,error_code=10,0
 local handles={}
 local function id(h) return tonumber(ffi.cast('uintptr_t',h)) end
 local function create(path_name)
  next_handle=next_handle+1
  handles[next_handle]={path=path_name}
  return ffi.cast('void *',next_handle)
 end
 return {
  QueryPerformanceCounter=native.QueryPerformanceCounter,
  QueryPerformanceFrequency=native.QueryPerformanceFrequency,
  CreateFileA=function(name,access,share,security,disposition,flags)
   if disposition~=2 and disposition~=4 then return ffi.cast('void *',-1) end
   disk.opens=disk.opens+1
   if disposition==4 then
    disk.data_opens=disk.data_opens+1
    files[name]=files[name] or ''
   else
    files[name]=''
   end
   return create(name)
  end,
  GetFileSizeEx=function(h,size)
   size[0]=#files[assert(handles[id(h)]).path]
   return 1
  end,
  CreateEventA=function() return create(false) end,
  WriteFile=function(h,buffer,length,count,ov)
   local handle=assert(handles[id(h)])
   local bytes=type(buffer)=='string' and buffer or ffi.string(buffer,length)
   if ov then
    handle.bytes=bytes
    local prefix=math.floor(length/2)
    files[handle.path]=bytes:sub(1,prefix)..files[handle.path]:sub(prefix+1)
    error_code=997
    return 0
   end
   local n=disk.partial_marker and math.floor(length/2) or length
   files[handle.path]=bytes:sub(1,n)
   count[0]=n
   return 1
  end,
  ReadFile=function(h,buffer,length,count,ov)
   local handle=assert(handles[id(h)])
   handle.read_length=length
   local bytes=files[handle.path]:sub(1,length)
   ffi.copy(buffer,bytes,#bytes)
   error_code=997
   return 0
  end,
  GetOverlappedResult=function(h,ov,count,should_wait)
   assert(should_wait==0)
   local handle=assert(handles[id(h)])
   if disk.holds then error_code=996 return 0 end
   if handle.read_length then
    count[0]=handle.read_length
    handle.read_length=nil
   else
    local len=#handle.bytes
    files[handle.path]=handle.bytes..files[handle.path]:sub(len+1)
    count[0]=len
   end
   return 1
  end,
  FlushFileBuffers=function() return disk.flush_fail and 0 or 1 end,
  CloseHandle=function(h) handles[id(h)]=nil return 1 end,
  CancelIoEx=function() return 0 end, -- the I/O can still finish
  GetLastError=function() return error_code end,
 }
end

-- run cases --
local old=boot('old')
files[path]=assert(old.__gm_ac_api_v355.wrap_dat_bytes(path,data))
assert(select(2,old.__gm_wal_try_load_v343(path,base,false))==false)
local old_state=old.__gm_wal_state_v343
old_state.next_save_manual=true
local role_old={名称='检查角色',性别=1,职业=1,金币=250}
assert(old.__gm_wal_try_save_v345(path,role_old,nil))
if old_state.job then assert(old.__gm_wal_step_job_v343(0)) end
local legacy=assert(files[path..'.wal'])
local dat=files[path]
local a,b=path..'.wal.a',path..'.wal.b'

local function reopen()
 local S,role,_,clock,_,_,exits,env=boot('new')
 local recovered,denied=S.__gm_wal_try_load_v343(path,base,false)
 assert(recovered and not denied)
 S.__gm_wal_frame_tick_v343()
 return S,role,clock,exits,recovered[8].金币,env
end
local function frame(S)
 S.__gm_wal_frame_tick_v343()
 return S.__gm_wal_state_v343.job
end
local function update(S,role,clock,coins,seconds,after_capture)
 role.金币=coins
 clock(seconds)
 assert(frame(S).prepare)
 local job=frame(S)
 while job and job.prepare and not job.quest_keys do job=frame(S) end
 assert(job.quest_keys)
 assert(frame(S).auto_stage=='encode')
 if after_capture then after_capture() end
 -- Stop after issuing the async write, with its commit record still pending.
 for i=1,500 do
  job=assert(S.__gm_wal_state_v343.job)
  if job.content then frame(S) return end
  frame(S)
 end
 error('save did not finish encoding')
end
local function finish(S)
 for i=1,500 do
  if not frame(S) then return end
 end
 error('save did not finish committing')
end

local S,role,clock,exits,value=reopen()
assert(value==250)
update(S,role,clock,350,4,function() role.金币=351 end)
assert(files[a] and not files[a..'.commit'])
finish(S)
local marker_a=assert(files[a..'.commit'])
local body_a=assert(files[a])
assert(#marker_a==52 and #body_a==1024*1024 and S.__gm_wal_state_v343.last_profile.dual, string.format("first mark=%d body=%d",#marker_a,#body_a))
assert(files[path]==dat and files[path..'.wal']==legacy)
S,role,clock,exits,value=reopen()
assert(value==350,'complete A is recovered')

disk.holds=true
update(S,role,clock,450,4)
local truncated=assert(files[b])
assert(#truncated < #body_a and not files[b..'.commit'])
local _,_,_,_,recovered=reopen()
assert(recovered==350,'interrupted candidate preserves A')

local opens_before_seal=disk.opens
S.__gm_ac_api_v355.trigger_exit('TEST_LOCK','test')
S.__gm_wal_frame_tick_v343()
disk.holds=false
S.__gm_wal_frame_tick_v343() -- the pending request completes despite cancellation
assert(exits()==1 and disk.opens==opens_before_seal)
assert(files[path]==dat and files[path..'.wal']==legacy and files[a]==body_a
 and files[a..'.commit']==marker_a and not files[b..'.commit'])
S,role,clock,exits,value=reopen()
assert(value==350,'sealed data candidate is ignored even after write completes')

update(S,role,clock,550,4)
finish(S)
local marker_b=assert(files[b..'.commit'])
local body_b=assert(files[b])
S,role,clock,exits,value=reopen()
assert(value==550,'complete B is recovered')
files[b..'.commit']=marker_b:sub(1,20)
local _,_,_,_,partial=reopen()
assert(partial==350,'interrupted marker preserves previous good generation')
files[b..'.commit']=marker_b
files[b]=body_b:sub(1,80)
local _,_,_,_,bad_body=reopen()
assert(bad_body==350,'signed marker cannot publish a truncated candidate')
files[b]=body_b

files[b]=body_b:sub(1,-2)..'X'
local _,_,_,_,padding_ok=reopen()
assert(padding_ok==550,'unused preallocation bytes do not affect authenticated content')
files[b]=body_b

S,role,clock,exits,value=reopen()
update(S,role,clock,650,4)
disk.flush_fail=true
finish(S)
disk.flush_fail=false
assert(S.__gm_wal_state_v343.last_profile.outcome=='failed')
local _,_,_,_,failed_flush=reopen()
assert(failed_flush==550 and files[b]==body_b and files[b..'.commit']==marker_b)
assert(files[path]==dat and files[path..'.wal']==legacy)

S,role,clock,exits,value=reopen()
role.金币=750
S.__gm_wal_state_v343.next_save_manual=true
assert(S.__gm_wal_try_save_v345(path,role,nil))
if S.__gm_wal_state_v343.job then assert(S.__gm_wal_step_job_v343(0)) end
local _,_,_,_,manual=reopen()
assert(manual==750,'newer signed synchronous WAL takes precedence')
S,role,clock,exits,value=reopen()
local opens_before=disk.data_opens
for i=1,4 do
 update(S,role,clock,800+i,1+3*i)
 finish(S)
 local perf=S.__gm_wal_state_v343.last_profile
 assert(perf.outcome=='committed' and (perf.dual_reused==true)==(i>2))
 assert(perf.dual_growth==nil)
end
assert(disk.data_opens==opens_before+2,'only two candidate opens across four commits')
local _,_,_,_,last=reopen()
assert(last==804)
assert(#files[a]==1024*1024 and #files[b]==1024*1024)
S,role,clock,exits,value=reopen()
role.测试扩容=string.rep('x',1100000)
update(S,role,clock,900,4)
local _,_,_,_,during_growth=reopen()
assert(during_growth==804,'expanding the inactive slot preserves the old generation')
finish(S)
assert(S.__gm_wal_state_v343.last_profile.dual_growth==2*1024*1024)
local _,_,_,_,grown=reopen()
assert(grown==900)
print('PASS two cached handles, sealed generations, incomplete write and marker, and synchronous WAL precedence')

S,role,clock,exits,value=reopen()
clock(4)
assert(frame(S).prepare)
local data_before,wal_before,a_before,b_before=files[path],files[path..'.wal'],files[a..'.commit'],files[b..'.commit']
S.__gm_ac_api_v355.trigger_exit('TEST_LOCK','prepare')
frame(S)
assert(exits()==1 and not S.__gm_wal_state_v343.job)
assert(files[path]==data_before and files[path..'.wal']==wal_before)
assert(files[a..'.commit']==a_before and files[b..'.commit']==b_before)
print('PASS cancellation during preparation and detached captured role')

S,role,clock,exits,value=reopen()
-- Give the serializer many entries in a single table, which must span frames
-- even though this fixture does not advance engine time between slices.
local large={}
for i=1,25000 do large[i]=i end
role.large=large
clock(4)
assert(frame(S).prepare)
assert(frame(S).quest_keys)
assert(frame(S).auto_stage=='encode')
local first=assert(frame(S))
assert(first.auto_stage=='encode' and first.n>1)
local snapshot_hash=files[path..'.wal']
local join_frames=0
for i=1,500 do
 local j=assert(frame(S))
 if j.auto_stage=='join' then join_frames=join_frames+1 end
 if not j.auto_stage then break end
end
assert(join_frames>=2 and join_frames<500)
S.__gm_ac_api_v355.trigger_exit('TEST_LOCK','joined')
frame(S)
assert(exits()==1 and files[path]==dat and files[path..'.wal']==snapshot_hash)
assert(files[a..'.commit']==a_before and files[b..'.commit']==b_before)
print('PASS large table and join are sliced, with no publication after seal')

S,role,clock,exits,value=reopen()
local item=S.包裹物品组[1].道具
assert(S.__gm_ac_api_v355.audit_owned_slots(S.包裹物品组,true))
assert(item.附加.__gm_isig)
clock(4)
assert(frame(S).prepare)
assert(frame(S).quest_keys)
item.附加.__gm_isig=nil
frame(S)
assert(exits()==1 and not S.__gm_wal_state_v343.job)
assert(files[path]==dat and files[path..'.wal']==snapshot_hash)
assert(files[a..'.commit']==a_before and files[b..'.commit']==b_before)
print('PASS capture rejects a removed item signature after preflight')
