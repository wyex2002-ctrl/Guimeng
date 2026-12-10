do
 local diagnostic_paths={guimeng_run_latest=true,guimeng_error_latest=true,guimeng_detail_latest=true,
                         guimeng_critical_latest=true,guimeng_native_watch_latest=true,
                         guimeng_skill_steps_latest=true,guimeng_exit_latest=true}
 local function compact_diagnostics(_,path,text)
  if type(path)~='string' or type(text)~='string' or not is_laishi() then return end
  local kind=path:match('([^/\\]+)%.txt$')
  if not diagnostic_paths[kind] then return end
  local error_file=kind=='guimeng_error_latest'
  local detail=kind=='guimeng_detail_latest'
  local critical=kind=='guimeng_critical_latest'
  local native=kind=='guimeng_native_watch_latest'
  local skill_steps=kind=='guimeng_skill_steps_latest'
  local run=kind=='guimeng_run_latest'
  local rows,seen={},{}
  local recent=false
  local samples={enter=0,returns=0}
  local perf_count,last_target,last_context=0,nil,nil
  for line in (text..'\n'):gmatch('(.-)\n') do
   line=line:gsub('\r$','')
   if error_file then
    if line:find('^=== ') then recent=false; seen={} end
    if line=='--- recent stages ---' then recent=true; seen={} end
   end
   local stage,stamp=line:match('^(%d%d%d%d%-%d%d%-%d%d %d%d:%d%d:%d%d) (.*)$')
   local message=stamp and stamp:gsub('^#%d+ ','')
   if detail and message and message:find('^script%.run%.enter ') then
    samples.enter=samples.enter+1
    samples.last_enter=line
   elseif detail and message and message:find('^script%.run%.return ') then
    samples.returns=samples.returns+1
    samples.last_return=line
   elseif critical and message and message:find('^perf%.frame ') then
    perf_count=perf_count+1
   else
    local routine=message and ((run or recent) and
        (message:find('^skill%.hero%.') or message:find('^script%.dispatch '))
        or message:find('^repeat%.pulse '))
    if routine and not message:find('error',1,true) and not message:find('failure',1,true)
      and not message:find('[重复 ',1,true) then
     local found=seen[message]
     if found then
      found.count=found.count+1
      rows[found.index]=found.line..' [重复 '..found.count..' 次，末次 '..stage..']'
     else
      rows[#rows+1]=line
      seen[message]={index=#rows,count=1,line=line}
     end
    elseif native then
     local seq,event=line:match('^@(%d+) (frame=.* target%.change .*)$')
     local name=event and event:match(' field=([^ ]+)')
     local key=name and event:gsub(' field=[^ ]+',' field=')
     if key and last_target and key==last_target.key and name~=last_target.name then
      rows[#rows]=rows[#rows]:gsub(' field=([^ ]+)',function(field) return ' field='..field..','..name end,1)
                  ..' [同一变化 @'..seq..']'
      last_target=nil
     else
      rows[#rows+1]=line
      last_target=key and {key=key,name=name}
     end
    elseif skill_steps then
     local prefix,context=line:match('^(#%d+ .-)( id=.*)$')
     rows[#rows+1]=context and context==last_context and (prefix..' [角色状态同上]') or line
     last_context=context
    else
     rows[#rows+1]=line
    end
   end
  end
  if text:sub(-1)=='\n' and rows[#rows]=='' then rows[#rows]=nil end
  if samples.enter+samples.returns>0 then
   rows[#rows+1]=('script.run.samples enter=%d return=%d'):format(samples.enter,samples.returns)
   if samples.last_enter then rows[#rows+1]=samples.last_enter end
   if samples.last_return then rows[#rows+1]=samples.last_return end
  end
  if perf_count>0 then
   rows[#rows+1]='perf.frame samples='..perf_count..' details=guimeng_detail_latest.txt'
  end
  local separator=text:find('\r\n',1,true) and '\r\n' or '\n'
  return table.concat(rows,separator)..(text:sub(-1)=='\n' and separator or '')
 end
 -- Keep diagnostic formatting out of hot traces on the game's x86 LuaJIT.
 if jit and jit.off then jit.off(compact_diagnostics,true) end
 G_ROOT.__gm_diagnostic_compact_v501=compact_diagnostics
end
