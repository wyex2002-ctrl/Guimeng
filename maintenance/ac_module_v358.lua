-- Guimeng v1.355 Anti-Tamper Core Module (Laishi Xuyuan ONLY)
-- Compiled & obfuscated into runtime_v355.lua by patch_v355.py
-- Build-time expected static fingerprints are injected into __GM_BUILD_FP_V355__.

return function(S,G_ROOT,get_env_val,get_U,is_laishi,unproxy,now_ms)
 local SAVE_FMT_VER=2
 local GAME_PATCH_VER='1.358'
 local STORY_TAG='来世续缘'
 local WAL2_MAGIC='GMWAL2'
 local AC_SECRET='__GM_PRIVATE_AC_SECRET__'

 -- Cache native functions at boot before any external script can hook them
 local native_os=type(os)=='table' and os or nil
 local native_exit=(native_os and type(native_os.exit)=='function') and native_os.exit or nil
 local native_time=(native_os and type(native_os.time)=='function') and native_os.time or nil
 local native_clock=(native_os and type(native_os.clock)=='function') and native_os.clock or nil
 local native_date=(native_os and type(native_os.date)=='function') and native_os.date or nil
 local native_io_open=(type(io)=='table' and type(io.open)=='function') and io.open or nil

 -- Build-time expected static fingerprints (injected by patch_v355.py)
 local BUILD_FP=__GM_BUILD_FP_V355__

 local ac={
  ready=false,
  startup_error=nil,
  locked=false,
  lock_reason=nil,
  lock_stage=nil,
  save_fmt_ver=SAVE_FMT_VER,
  patch_ver=GAME_PATCH_VER,
  session={
   role_id=nil,
   slot=nil,
   base_commit=nil,
   save_seq=0,
   token=0,
  },
  manual_save_status='idle', -- idle | queued | committed | rejected | failed
  log_last_ms={},
  log_entries={},
  exit_called=false,
  exit_count=0,
  mismatched_wals_kept={},
  item_uid_seq=0,
  shadows={},
  hp_freeze={hits=0,last_hit_id=0},
  mp_freeze={casts=0,last_cast_id=0},
  speed={
   win_start_mono=nil,
   win_start_wall=nil,
   logic_dt=0,
   skew_diag_count=0,
   rule_conflicts=0,
   last_map=nil,
  },
  boss_last_death={},
  live_mob_hp={},
  static_checked=false,
  static_poll_idx=1,
  last_poll_ms=0,
  prng_seeds={},
  slot_locks={},
 }
 S.__gm_ac_state_v355=ac
 S.__gm_ac_locked_v355=false
 S.__gm_ac_ready_v355=false

 -- Lock debug flag to false
 if G_ROOT~=nil then
  G_ROOT['是否为调试版']=function() return false end
 end

 -- Pure Lua deterministic 64-bit keyed hash (two independent 32-bit FNV/mixing lanes)
 -- Zero bitlib dependency -> 100% identical across LuaJIT 2.0 and lua51_eval.py
 local MOD32=4294967296
 local function mix32(h,b,mul)
  h=(h*mul+b)%MOD32
  local hi=math.floor(h/65536)
  h=((h%65536)*65537+hi)%MOD32
  return h
 end

 local function ac_hash16(str,salt)
  local s=tostring(salt or '')..'|'..AC_SECRET..'|'..tostring(str or '')
  local h1=2166136261
  local h2=3735928559
  local n=#s
  for i=1,n do
   local b=string.byte(s,i)
   h1=mix32(h1,b+i,16777619)
   h2=mix32(h2,b*3+i*7,2246822519)
  end
  h1=mix32(h1,n,16777619)
  h2=mix32(h2,n*13,2246822519)
  return string.format('%08X%08X',h1,h2)
 end

 local function is_finite_num(v)
  return type(v)=='number' and v==v and v~=math.huge and v~=-math.huge
 end

 local function canon_val(v,depth)
  if depth>24 then return '#D' end
  local tv=type(v)
  if tv=='nil' then return 'N' end
  if tv=='boolean' then return v and 'T' or 'F' end
  if tv=='number' then
   if not is_finite_num(v) then return '#NAN' end
   if v==0 then return '0' end
   return string.format('%.14g',v)
  end
  if tv=='string' then
   return 'S'..tostring(#v)..':'..v
  end
  if tv=='table' then
   local keys={}
   for k,_ in pairs(v) do
    local tk=type(k)
    if tk=='string' or tk=='number' then
     if k~='__gm_isig' and k~='__gm_ac_v355' then
      keys[#keys+1]=k
     end
    end
   end
   table.sort(keys,function(a,b)
    local ta,tb=type(a),type(b)
    if ta~=tb then return ta<tb end
    return a<b
   end)
   local parts={'{'}
   for i=1,#keys do
    local k=keys[i]
    parts[#parts+1]=tostring(k)..'='..canon_val(v[k],depth+1)..';'
   end
   parts[#parts+1]='}'
   return table.concat(parts)
  end
  return 'O'
 end

 -- Discrete rate-limited diagnostic log to log/gm_ac.log (no PII/paths/full save)
 local function write_diag_log(code,stage)
  local now_t=now_ms() or 0
  local key=tostring(code)..'|'..tostring(stage)
  local prev=ac.log_last_ms[key]
  if prev~=nil and now_t>=prev and (now_t-prev)<2000 then
   return false
  end
  ac.log_last_ms[key]=now_t
  local ts='0000-00-00 00:00:00'
  if native_date then
   local ok_d,ds=pcall(native_date,'%Y-%m-%d %H:%M:%S')
   if ok_d and type(ds)=='string' then ts=ds end
  elseif native_time then
   local ok_t,tv=pcall(native_time)
   if ok_t then ts=tostring(tv) end
  end
  local line='['..ts..'] v='..GAME_PATCH_VER..' story=LS code='..tostring(code)..' stage='..tostring(stage)..'\n'
  ac.log_entries[#ac.log_entries+1]=line
  if native_io_open then
   local ok_f,f=pcall(native_io_open,'log/gm_ac.log','a')
   if ok_f and f then
    pcall(function() f:write(line); f:close() end)
    return true
   end
  end
  return false
 end

 local function cancel_all_queued_saves()
  local wal_st=S.__gm_wal_state_v343
  if type(wal_st)=='table' then
   wal_st.job=nil
   wal_st.pending_resave=nil
   wal_st.next_save_manual=false
  end
 end

 local function trigger_silent_exit(code,stage)
  -- Fixed order:
  -- 1. Lock session writes
  ac.locked=true
  ac.lock_reason=tostring(code)
  ac.lock_stage=tostring(stage)
  S.__gm_ac_locked_v355=true
  ac.manual_save_status='rejected'
  -- 2. Cancel active & queued WAL/save tasks
  pcall(cancel_all_queued_saves)
  -- 3. Best-effort discrete reason code to log/ (failure never blocks exit)
  pcall(write_diag_log,code,stage)
  -- 4. Silent native process termination (cached os.exit)
  ac.exit_called=true
  ac.exit_count=ac.exit_count+1
  if S.__gm_ac_test_no_exit_v355 then
   return false
  end
  if type(native_exit)=='function' then
   pcall(native_exit,0)
  elseif type(os)=='table' and type(os.exit)=='function' then
   pcall(os.exit,0)
  end
  return false
 end
 S.__gm_ac_trigger_exit_v355=trigger_silent_exit

 -- -----------------------------------------------------------------------
 -- Module 2: Per-Item Integrity Signature & Atomic Op Verification
 -- -----------------------------------------------------------------------
 local ITEM_ATTR_KEYS={
  '最大破坏','最小破坏','最大自然','最小自然','最大灵魂','最小灵魂',
  '最大防御','最小防御','最大魔防','最小魔防','最大生命','最大法力',
  '攻击速度','移动速度','舒适','身体舒适','准确几率','敏捷几率',
  '暴击几率','伤害减免','抵抗真伤','幸运','价格','数量','持久','最大持久',
  '攻火元素','攻冰元素','攻雷元素','攻风元素','攻神元素','攻暗元素','攻幻元素',
  '防火元素','防冰元素','防雷元素','防风元素','防神元素','防暗元素','防幻元素',
 }

 local function item_payload_str(item)
  if type(item)~='table' then return '' end
  local parts={
   'nm='..tostring(item['名称'] or ''),
   'cl='..tostring(item['分类'] or ''),
   'sb='..tostring(item['子类'] or ''),
   'pr='..canon_val(item['价格'],1),
   'ct='..canon_val(item['数量'],1),
  }
  local attr=type(item['属性'])=='table' and item['属性'] or nil
  if attr then
   for i=1,#ITEM_ATTR_KEYS do
    local k=ITEM_ATTR_KEYS[i]
    if attr[k]~=nil then
     parts[#parts+1]='a.'..k..'='..canon_val(attr[k],1)
    end
   end
  end
  for i=1,#ITEM_ATTR_KEYS do
   local k=ITEM_ATTR_KEYS[i]
   if item[k]~=nil then
    parts[#parts+1]='t.'..k..'='..canon_val(item[k],1)
   end
  end
  local ex=type(item['附加'])=='table' and item['附加'] or nil
  if ex then
   parts[#parts+1]='ex='..canon_val({
    uid=ex['__gm_uid'],
    set=ex['套装属性'],
    enh=ex['强化装备'],
    luck=ex['幸运'],
    cnt=ex['条数'],
    gems=ex['宝石'],
    sockets=ex['打孔'],
    oil=ex['__gm_oil_batch_v263'],
    orb_exp=ex['聚灵经验'],
   },1)
  end
  return table.concat(parts,'|')
 end

 local function ensure_item_uid(item)
  if type(item)~='table' then return nil end
  if item['分类']~='装备' then return nil end
  if type(item['附加'])~='table' then item['附加']={} end
  if type(item['附加']['__gm_uid'])~='string' or #item['附加']['__gm_uid']==0 then
   ac.item_uid_seq=ac.item_uid_seq+1
   local rid=tostring(ac.session.role_id or 'R0')
   item['附加']['__gm_uid']=rid..'_'..tostring(ac.item_uid_seq)..'_'..ac_hash16(tostring(item['名称'])..'|'..tostring(ac.item_uid_seq),'UID')
  end
  return item['附加']['__gm_uid']
 end

 local function sign_item_v355(item)
  if type(item)~='table' then return nil end
  if type(item['附加'])~='table' then item['附加']={} end
  ensure_item_uid(item)
  local sig=ac_hash16(item_payload_str(item),'ITEM_V355')
  item['附加']['__gm_isig']=sig
  return sig
 end

 local function verify_item_v355(item)
  if type(item)~='table' then return true end
  -- Validate stack count is finite positive integer if present
  local cnt=item['数量']
  if cnt~=nil then
   if not is_finite_num(cnt) or cnt<0 or math.floor(cnt)~=cnt or cnt>999999 then
    return false,'E_ITEM_COUNT_INVALID'
   end
  end
  local ex=type(item['附加'])=='table' and item['附加'] or nil
  local sig=ex and ex['__gm_isig'] or nil
  if type(sig)~='string' or #sig~=16 then
   return false,'E_ITEM_SIG_MISSING'
  end
  local expect=ac_hash16(item_payload_str(item),'ITEM_V355')
  if sig~=expect then
   return false,'E_ITEM_SIG_MISMATCH'
  end
  return true
 end

 -- Three-step atomic item operation:
 -- 1) verify existing signature BEFORE op
 -- 2) execute mutator_fn
 -- 3) verify allowed field delta & linked state -> update signature only on pass
 local function commit_item_op_v355(item,op_type,mutator_fn,check_delta_fn)
  if ac.locked then return false,'E_AC_LOCKED' end
  local ok_pre,err_pre=verify_item_v355(item)
  if not ok_pre then
   trigger_silent_exit(err_pre or 'E_ITEM_PRE_VERIFY','item_op_'..tostring(op_type))
   return false,err_pre
  end
  local pre_snap=item_payload_str(item)
  local ok_m,r1,r2=pcall(mutator_fn,item)
  if not ok_m then
   return false,tostring(r1)
  end
  if r1==false then
   return false,r2
  end
  if type(check_delta_fn)=='function' then
   local ok_d,d_ok,d_err=pcall(check_delta_fn,item,pre_snap)
   if not ok_d or d_ok==false then
    trigger_silent_exit(d_err or 'E_ITEM_DELTA_INVALID','item_op_'..tostring(op_type))
    return false,d_err
   end
  end
  sign_item_v355(item)
  return true,r2
 end

 -- Slot-ownership UID deduplication across owned slots ONLY (ignores UI shortcut refs)
 local function audit_owned_slots_v355(bag_tbl,seal_unsigned)
  local bag=bag_tbl or (type(S.包裹物品组)=='table' and S.包裹物品组 or nil)
  if type(bag)~='table' then return true end
  local seen_uid={}
  for sid,slot in pairs(bag) do
   if type(sid)=='number' and type(slot)=='table' and type(slot['道具'])=='table' then
    local it=slot['道具']
    local ex_pre=type(it['附加'])=='table' and it['附加'] or nil
    local has_sig=(ex_pre~=nil and type(ex_pre['__gm_isig'])=='string' and #ex_pre['__gm_isig']==16)
    if (not has_sig) and seal_unsigned==true then
     -- Brand-new vanilla-created item (starter gear / drop / shop): check count bounds then seal once
     local cnt=it['数量']
     if cnt~=nil and (not is_finite_num(cnt) or cnt<0 or math.floor(cnt)~=cnt or cnt>999999) then
      return false,'E_ITEM_COUNT_INVALID',sid
     end
     sign_item_v355(it)
    else
     local ok_i,err_i=verify_item_v355(it)
     if not ok_i then
      return false,err_i,sid
     end
    end
    local ex=type(it['附加'])=='table' and it['附加'] or nil
    local uid=ex and ex['__gm_uid'] or nil
    if type(uid)=='string' and #uid>0 then
     local prev_sid=seen_uid[uid]
     if prev_sid~=nil and prev_sid~=sid then
      return false,'E_ITEM_DUP_UID',sid
     end
     seen_uid[uid]=sid
    end
   end
  end
  return true
 end

 -- -----------------------------------------------------------------------
 -- Module 8: Deterministic Anti-SL PRNG (First-Roll + Slot-Move Invariant)
 -- -----------------------------------------------------------------------
 local function get_or_init_role_seed(hero_data)
  if type(hero_data)~='table' then return 'SEED0' end
  if type(hero_data.__gm_ac_v355)~='table' then hero_data.__gm_ac_v355={} end
  local meta=hero_data.__gm_ac_v355
  if type(meta.rng_seed)~='string' or #meta.rng_seed<16 then
   local t=native_time and native_time() or 1
   local nm=tostring(hero_data['名称'] or 'HERO')
   meta.rng_seed=ac_hash16(nm..'|'..tostring(t)..'|'..tostring(ac.session.role_id or ''),'RNG_SEED_V355')
   meta.rng_seq={oil=0,enhance=0,gem=0}
  end
  if type(meta.rng_seq)~='table' then
   meta.rng_seq={oil=0,enhance=0,gem=0}
  end
  return meta.rng_seed,meta.rng_seq
 end

 -- Deterministic uniform [0, 1) keyed by (role_seed, domain, item_uid, op_seq)
 -- Independent of bag slot index -> moving item across slots never alters sample!
 local function deterministic_roll_v355(hero_data,domain,item,peek_only)
  local seed,seqs=get_or_init_role_seed(hero_data)
  local uid=(type(item)=='table' and type(item['附加'])=='table' and item['附加']['__gm_uid']) or 'GLOBAL'
  local cur_seq=(tonumber(seqs[domain]) or 0)+1
  local h=ac_hash16(seed..'|'..tostring(domain)..'|'..tostring(uid)..'|'..tostring(cur_seq),'ROLL_V355')
  local n=tonumber(string.sub(h,1,8),16) or 0
  local u=n/4294967296
  if not peek_only then
   seqs[domain]=cur_seq
  end
  return u,cur_seq
 end

 -- -----------------------------------------------------------------------
 -- Module 1: Save Structure Validation, Full-Header Signing & Recovery
 -- -----------------------------------------------------------------------
 local function check_table_depth_and_finite(tbl,depth,max_depth)
  if depth>max_depth then return false,'E_SAVE_DEPTH' end
  for k,v in pairs(tbl) do
   if type(v)=='number' and not is_finite_num(v) then
    return false,'E_SAVE_NONFINITE'
   elseif type(v)=='table' then
    local ok,err=check_table_depth_and_finite(v,depth+1,max_depth)
    if not ok then return false,err end
   end
  end
  return true
 end

 local function compute_save_header_sig(hdr,body_sig)
  local s=table.concat({
   tostring(hdr.fmt or ''),
   tostring(hdr.story or ''),
   tostring(hdr.role_id or ''),
   tostring(hdr.slot or ''),
   tostring(hdr.base_commit or ''),
   tostring(hdr.save_seq or 0),
   tostring(hdr.ptime or 0),
   tostring(body_sig or ''),
  },'|')
  return ac_hash16(s,'SAVE_HDR_V355')
 end

 local function compute_hero_body_sig(hero_data,bag_tbl)
  local core_fields={
   name=hero_data['名称'],
   lv=hero_data['等级'],
   exp=hero_data['经验'],
   gold=hero_data['金币'],
   rep=hero_data['声望'],
   rebirth=hero_data['专升'],
   skills=hero_data['技能'],
   merc=hero_data['佣兵'],
   spirit=hero_data['元素灵体'],
   guild=hero_data['行会'],
   tasks=hero_data['任务'],
   claims=hero_data['__gm_claims_v355'],
   oil_welcome=hero_data['__gm_oil_welcome_v259'],
   ledger=type(hero_data.__gm_ac_v355)=='table' and hero_data.__gm_ac_v355.ledger or nil,
   rng_seed=type(hero_data.__gm_ac_v355)=='table' and hero_data.__gm_ac_v355.rng_seed or nil,
   rng_seq=type(hero_data.__gm_ac_v355)=='table' and hero_data.__gm_ac_v355.rng_seq or nil,
  }
  local bag_sigs={}
  if type(bag_tbl)=='table' then
   local sids={}
   for sid,_ in pairs(bag_tbl) do
    if type(sid)=='number' then sids[#sids+1]=sid end
   end
   table.sort(sids)
   for i=1,#sids do
    local sid=sids[i]
    local sl=bag_tbl[sid]
    if type(sl)=='table' and type(sl['道具'])=='table' then
     local it=sl['道具']
     local ex=type(it['附加'])=='table' and it['附加'] or nil
     bag_sigs[#bag_sigs+1]=tostring(sid)..':'..tostring(ex and ex['__gm_isig'] or 'NOSIG')..':'..tostring(it['数量'] or 1)
    end
   end
  end
  return ac_hash16(canon_val(core_fields,1)..'|B:'..table.concat(bag_sigs,','),'SAVE_BODY_V355')
 end

 -- Prepare and sign snapshot BEFORE write (verifies existing gameplay state first; never re-signs items!)
 local function prepare_save_snapshot_v355(path,hero_data,bag_tbl,ptime_val,base_md5_opt)
  if not ac.ready then return nil,'E_AC_NOT_READY' end
  if ac.locked then return nil,'E_AC_LOCKED' end
  if type(hero_data)~='table' then return nil,'E_NO_HERO_DATA' end
  -- Pre-write gameplay state check (verify existing signed items, seal brand-new vanilla items, enforce UID dedup)
  local ok_bag,err_bag=audit_owned_slots_v355(bag_tbl,true)
  if not ok_bag then
   trigger_silent_exit(err_bag or 'E_SAVE_ITEM_TAMPER','pre_save')
   return nil,err_bag
  end
  get_or_init_role_seed(hero_data)
  local meta=hero_data.__gm_ac_v355
  if type(meta.role_id)~='string' or #meta.role_id==0 then
   meta.role_id=ac_hash16(tostring(hero_data['名称'] or 'HERO')..'|'..tostring(native_time and native_time() or 1),'ROLE_V355')
  end
  if type(meta.ledger)~='table' then
   meta.ledger={kills=0,boss_kills=0,online_sec=0,gold_in=0,rep_in=0}
  end
  local next_seq=(tonumber(meta.save_seq) or 0)+1
  local slot=ac.session.slot or tonumber(string.match(tostring(path or ''),'_(%d+)%.dat$')) or 0
  local base_commit=base_md5_opt or ac.session.base_commit or ac_hash16(tostring(path)..'|'..meta.role_id..'|0','COMMIT')
  -- Auto-bind session on first save (e.g. brand-new character that has not called wal_try_load yet)
  if ac.session.role_id==nil or ac.session.base_commit==nil then
   ac.session.role_id=meta.role_id
   ac.session.slot=slot
   ac.session.base_commit=base_commit
   ac.session.save_seq=next_seq
  else
   meta.role_id=ac.session.role_id
   slot=ac.session.slot or slot
   base_commit=ac.session.base_commit
  end
  local body_sig=compute_hero_body_sig(hero_data,bag_tbl)
  local hdr={
   fmt=SAVE_FMT_VER,
   patch=GAME_PATCH_VER,
   story=STORY_TAG,
   role_id=meta.role_id,
   slot=slot,
   base_commit=base_commit,
   save_seq=next_seq,
   ptime=tonumber(ptime_val) or 0,
   body_sig=body_sig,
  }
  hdr.hdr_sig=compute_save_header_sig(hdr,body_sig)
  meta.fmt=hdr.fmt
  meta.patch=hdr.patch
  meta.story=hdr.story
  meta.slot=hdr.slot
  meta.base_commit=hdr.base_commit
  meta.save_seq=hdr.save_seq
  meta.ptime=hdr.ptime
  meta.body_sig=hdr.body_sig
  meta.hdr_sig=hdr.hdr_sig
  return hdr,nil
 end

 -- Validate a decoded .dat save table BEFORE applying to character
 local function validate_loaded_dat_v355(hero_data,bag_tbl)
  if not ac.ready then
   return false,'E_AC_NOT_READY','防护模块未就绪，已拒绝读档以保护原档'
  end
  if type(hero_data)~='table' then
   return false,'E_SAVE_CORRUPT','存档结构损坏，无法读取'
  end
  local ok_d,err_d=check_table_depth_and_finite(hero_data,1,32)
  if not ok_d then
   return false,err_d,'存档数据包含非法结构或非有限数值'
  end
  local meta=hero_data.__gm_ac_v355
  if type(meta)~='table' or meta.fmt~=SAVE_FMT_VER then
   return false,'E_OLD_SAVE_REJECTED','当前纯净防改版不兼容旧版或外部存档，已拒绝加载并保留原文件'
  end
  if meta.story~=STORY_TAG then
   return false,'E_WRONG_STORY','存档剧情不匹配（仅支持来世续缘），已拒绝加载并保留原文件'
  end
  local body_sig=compute_hero_body_sig(hero_data,bag_tbl)
  if body_sig~=meta.body_sig then
   return false,'E_SAVE_BODY_TAMPERED','存档正文校验失败，文件可能已损坏或被外部修改'
  end
  local expect_hdr=compute_save_header_sig(meta,body_sig)
  if expect_hdr~=meta.hdr_sig then
   return false,'E_SAVE_HEADER_TAMPERED','存档头部校验失败，文件可能已损坏或被外部修改'
  end
  local ok_bag,err_bag=audit_owned_slots_v355(bag_tbl)
  if not ok_bag then
   return false,err_bag,'存档内物品校验失败，已拒绝加载'
  end
  return true,nil,nil
 end

 -- Bind session on successful load/backup restore (invalidates any stale queued WAL jobs!)
 local function bind_session_v355(role_id,slot,base_commit,save_seq)
  cancel_all_queued_saves()
  ac.session.role_id=role_id
  ac.session.slot=slot
  ac.session.base_commit=base_commit
  ac.session.save_seq=tonumber(save_seq) or 0
  ac.session.token=(ac.session.token or 0)+1
  -- Reset speedhack observation window on load/restore
  ac.speed.win_start_mono=nil
  ac.speed.win_start_wall=nil
  ac.speed.logic_dt=0
  return ac.session.token
 end

 -- Verify whether a queued WAL job still matches the current active session
 local function is_job_still_valid_v355(job_meta)
  if ac.locked then return false,'E_AC_LOCKED' end
  if type(job_meta)~='table' then return false,'E_JOB_META_MISSING' end
  if job_meta.token~=ac.session.token then return false,'E_JOB_STALE_TOKEN' end
  if job_meta.role_id~=ac.session.role_id then return false,'E_JOB_STALE_ROLE' end
  if job_meta.slot~=ac.session.slot then return false,'E_JOB_STALE_SLOT' end
  if job_meta.base_commit~=ac.session.base_commit then return false,'E_JOB_STALE_COMMIT' end
  return true
 end

 -- Build & verify WAL v2 header (covers fmt, role_id, slot, base_commit, save_seq, ptime, body_sig)
 local function build_wal2_header_v355(hdr,payload_sig)
  local fields=table.concat({
   WAL2_MAGIC,
   tostring(hdr.fmt),
   tostring(hdr.role_id),
   tostring(hdr.slot),
   tostring(hdr.base_commit),
   tostring(hdr.save_seq),
   tostring(hdr.ptime),
   tostring(payload_sig),
  },'|')
  local sig=ac_hash16(fields,'WAL2_HDR_V355')
  return fields..'|'..sig..'\n'
 end

 local function verify_wal2_header_v355(hdr_line,expected_role_id,expected_base_commit,dat_save_seq,payload_sig)
  local parts={}
  for part in string.gmatch(tostring(hdr_line or ''),'[^|]+') do
   parts[#parts+1]=part
  end
  if #parts~=9 or parts[1]~=WAL2_MAGIC then
   return false,'E_WAL_FMT'
  end
  if tonumber(parts[2])~=SAVE_FMT_VER then
   return false,'E_WAL_VER'
  end
  local fields=table.concat({parts[1],parts[2],parts[3],parts[4],parts[5],parts[6],parts[7],parts[8]},'|')
  if ac_hash16(fields,'WAL2_HDR_V355')~=parts[9] then
   return false,'E_WAL_HDR_SIG'
  end
  if parts[8]~=tostring(payload_sig) then
   return false,'E_WAL_BODY_SIG'
  end
  if expected_role_id~=nil and parts[3]~=tostring(expected_role_id) then
   return false,'E_WAL_ROLE_MISMATCH'
  end
  if expected_base_commit~=nil and parts[5]~=tostring(expected_base_commit) then
   return false,'E_WAL_COMMIT_MISMATCH'
  end
  local wal_seq=tonumber(parts[6]) or 0
  if dat_save_seq~=nil and wal_seq<dat_save_seq then
   return false,'E_WAL_OLDER_THAN_DAT'
  end
  return true,{
   fmt=tonumber(parts[2]),
   role_id=parts[3],
   slot=tonumber(parts[4]),
   base_commit=parts[5],
   save_seq=wal_seq,
   ptime=tonumber(parts[7]) or 0,
  }
 end

 -- -----------------------------------------------------------------------
 -- Module 6 & 3 & 2: Build-Time Expected Static Fingerprint Verification
 -- -----------------------------------------------------------------------
 local function verify_static_table_v355(domain,live_map,is_startup)
  local exp_tbl=type(BUILD_FP)=='table' and BUILD_FP[domain] or nil
  if type(exp_tbl)~='table' or type(live_map)~='table' then return true end
  for k,exp_hash in pairs(exp_tbl) do
   local live_val=live_map[k]
   if live_val~=nil then
    local live_hash=ac_hash16(canon_val(live_val,1),'STATIC_'..domain)
    if live_hash~=exp_hash then
     if is_startup then
      ac.startup_error='E_STARTUP_STATIC_'..domain
      ac.ready=false
      S.__gm_ac_ready_v355=false
      pcall(write_diag_log,ac.startup_error,'startup')
      return false,ac.startup_error
     else
      trigger_silent_exit('E_RUNTIME_STATIC_'..domain,'audit_'..domain)
      return false,'E_RUNTIME_STATIC_'..domain
     end
    end
   end
  end
  return true
 end

 -- -----------------------------------------------------------------------
 -- Module 4: Resource & Shadow Integrity (Dynamic Affine Mask)
 -- -----------------------------------------------------------------------
 local MASK_MUL=7
 local MASK_OFF=135791
 local function encode_shadow(v)
  return (tonumber(v) or 0)*MASK_MUL+MASK_OFF
 end
 local function decode_shadow(sv)
  return ((tonumber(sv) or MASK_OFF)-MASK_OFF)/MASK_MUL
 end

 local function set_shadow_val_v355(key,val)
  if not is_finite_num(val) then
   trigger_silent_exit('E_RES_NONFINITE','shadow_'..tostring(key))
   return false
  end
  ac.shadows[key]=encode_shadow(val)
  return true
 end

 local function check_shadow_val_v355(key,live_val)
  local sv=ac.shadows[key]
  if sv==nil then
   ac.shadows[key]=encode_shadow(live_val)
   return true
  end
  if not is_finite_num(live_val) then
   trigger_silent_exit('E_RES_NONFINITE','check_'..tostring(key))
   return false
  end
  local exp=decode_shadow(sv)
  if math.abs(live_val-exp)>1e-6 then
   trigger_silent_exit('E_RES_TAMPER_'..tostring(key),'check_shadow')
   return false
  end
  return true
 end

 -- -----------------------------------------------------------------------
 -- Module 5: Independent-Event HP/MP Freeze Detection
 -- -----------------------------------------------------------------------
 local function check_hp_hit_event_v355(hit_id,old_hp,net_dmg,new_hp,had_legal_heal)
  if hit_id==ac.hp_freeze.last_hit_id then return true end -- same hit across multiple frames = 1 evidence
  ac.hp_freeze.last_hit_id=hit_id
  if (tonumber(net_dmg) or 0)<=0 or had_legal_heal or (tonumber(old_hp) or 0)<=0 then
   return true
  end
  if (tonumber(new_hp) or 0)>=old_hp then
   ac.hp_freeze.hits=ac.hp_freeze.hits+1
   pcall(write_diag_log,'W_HP_NO_DROP','combat')
   if ac.hp_freeze.hits>=3 then
    trigger_silent_exit('E_HP_FREEZE','combat')
    return false
   end
  else
   ac.hp_freeze.hits=0
  end
  return true
 end

 local function check_mp_cast_event_v355(cast_id,old_mp,mp_cost,new_mp,had_legal_regen)
  if cast_id==ac.mp_freeze.last_cast_id then return true end
  ac.mp_freeze.last_cast_id=cast_id
  if (tonumber(mp_cost) or 0)<=0 or had_legal_regen or (tonumber(old_mp) or 0)<=0 then
   return true
  end
  if (tonumber(new_mp) or 0)>=old_mp then
   ac.mp_freeze.casts=ac.mp_freeze.casts+1
   pcall(write_diag_log,'W_MP_NO_DROP','combat')
   if ac.mp_freeze.casts>=3 then
    trigger_silent_exit('E_MP_FREEZE','combat')
    return false
   end
  else
   ac.mp_freeze.casts=0
  end
  return true
 end

 -- -----------------------------------------------------------------------
 -- Module 7: Multi-Clock + Independent Rule-Conflict Speedhack Detection
 -- -----------------------------------------------------------------------
 local function reset_speed_window_v355()
  ac.speed.win_start_mono=nil
  ac.speed.win_start_wall=nil
  ac.speed.logic_dt=0
 end

 local function observe_speed_sample_v355(dt_sec,mono_sec,wall_sec,map_name,independent_rule_conflict)
  -- Reset window on map change, alt-tab/sleep jump, or first sample
  if map_name~=nil and map_name~=ac.speed.last_map then
   ac.speed.last_map=map_name
   reset_speed_window_v355()
  end
  if (tonumber(dt_sec) or 0)>1.5 or (tonumber(dt_sec) or 0)<0 then
   reset_speed_window_v355()
   return true,'reset'
  end
  if ac.speed.win_start_mono==nil or ac.speed.win_start_wall==nil then
   ac.speed.win_start_mono=mono_sec
   ac.speed.win_start_wall=wall_sec
   ac.speed.logic_dt=0
   return true,'init'
  end
  ac.speed.logic_dt=ac.speed.logic_dt+(tonumber(dt_sec) or 0)
  local d_wall=(tonumber(wall_sec) or 0)-ac.speed.win_start_wall
  local d_mono=(tonumber(mono_sec) or 0)-ac.speed.win_start_mono
  if d_wall<0 or d_mono<0 then
   reset_speed_window_v355()
   return true,'clock_back'
  end
  if d_wall>=4.0 then
   local skew=(ac.speed.logic_dt>d_wall*1.6) or (d_mono>d_wall*1.6)
   if skew then
    -- Multiple metrics derived from the same clock skew count as ONE diagnostic evidence only
    ac.speed.skew_diag_count=ac.speed.skew_diag_count+1
    pcall(write_diag_log,'W_CLOCK_SKEW','speed')
    if independent_rule_conflict==true then
     ac.speed.rule_conflicts=ac.speed.rule_conflicts+1
     trigger_silent_exit('E_SPEEDHACK_CONFIRMED','speed')
     return false,'exit'
    end
   end
   ac.speed.win_start_mono=mono_sec
   ac.speed.win_start_wall=wall_sec
   ac.speed.logic_dt=0
  end
  return true,'ok'
 end

 -- -----------------------------------------------------------------------
 -- Module 6: Live Monster Shadow HP Guard
 -- -----------------------------------------------------------------------
 local function register_live_mob_v355(mob_id,max_hp)
  if mob_id==nil then return end
  ac.live_mob_hp[mob_id]=encode_shadow(max_hp)
 end

 local function record_live_mob_damage_v355(mob_id,new_hp)
  if mob_id==nil then return end
  ac.live_mob_hp[mob_id]=encode_shadow(math.max(0,tonumber(new_hp) or 0))
 end

 local function audit_live_mob_hp_v355(mob_id,live_hp)
  local sv=ac.live_mob_hp[mob_id]
  if sv==nil then return true end
  local exp=decode_shadow(sv)
  -- Allow legitimate heal (live_hp > exp); flag unexplained massive HP drop (>5% & >100 HP without damage event)
  if (tonumber(live_hp) or 0)<exp-math.max(100,exp*0.05) then
   trigger_silent_exit('E_LIVE_MOB_HP_TAMPER','combat')
   return false
  end
  return true
 end

 -- -----------------------------------------------------------------------
 -- Single-Process Advisory Slot Lock
 -- -----------------------------------------------------------------------
 local function acquire_slot_lock_v355(path,owner_id)
  local cur=ac.slot_locks[path]
  if cur~=nil and cur~=owner_id then
   return false,'E_SLOT_LOCKED_BY_OTHER'
  end
  ac.slot_locks[path]=owner_id
  return true
 end

 local function release_slot_lock_v355(path,owner_id)
  if ac.slot_locks[path]==owner_id then
   ac.slot_locks[path]=nil
  end
 end


 -- -----------------------------------------------------------------------
 -- .dat Format v2 Embedded Header (stored directly inside .dat; zero .ac2 sidecar!)
 -- -----------------------------------------------------------------------
 local DAT_MAGIC='GMDAT2'
 local function build_dat2_manifest_v355(role_id,slot,base_md5,save_seq)
  local body=DAT_MAGIC..'|'..tostring(SAVE_FMT_VER)..'|'..tostring(GAME_PATCH_VER)..'|laishi|'
   ..tostring(role_id or '')..'|'..tostring(slot or 0)..'|'..tostring(base_md5 or '')..'|'..tostring(save_seq or 1)
  local sig=ac_hash16(body,'DAT2_HDR')
  return body..'|'..sig..'\n'
 end

 local function parse_and_verify_dat2_line(line,base_md5)
  if type(line)~='string' or #line<32 then return false,'E_DAT_HEADER_CORRUPT' end
  local parts={}
  for tok in string.gmatch(line,'([^|]+)') do parts[#parts+1]=tok end
  if #parts~=9 or parts[1]~=DAT_MAGIC then return false,'E_DAT_HEADER_CORRUPT' end
  local fmt=tonumber(parts[2])
  if fmt~=SAVE_FMT_VER then return false,'E_DAT_FMT_UNSUPPORTED' end
  if parts[4]~='laishi' then return false,'E_DAT_STORY_MISMATCH' end
  local body=table.concat(parts,'|',1,8)
  local exp_sig=ac_hash16(body,'DAT2_HDR')
  if parts[9]~=exp_sig then return false,'E_DAT_HEADER_TAMPER' end
  if base_md5~=nil and string.upper(parts[7])~=string.upper(base_md5) then
   return false,'E_DAT_BASE_MISMATCH'
  end
  return true,{
   fmt=fmt,
   patch=parts[3],
   story=parts[4],
   role_id=parts[5],
   slot=tonumber(parts[6]) or 0,
   base_commit=parts[7],
   save_seq=tonumber(parts[8]) or 1,
  }
 end

 local function strip_dat_header_v358(raw)
  if type(raw)~='string' then return nil end
  if string.sub(raw,1,7)=='GMDAT2|' then
   local nl=string.find(raw,'\n',1,true)
   if not nl or nl>256 then return nil end
   return string.sub(raw,nl+1)
  end
  return raw
 end

 local function wrap_dat_bytes_v358(path,raw_dat)
  if S.__gm_ac_locked_v355 or not S.__gm_ac_ready_v355 then return nil end
  if type(raw_dat)~='string' or #raw_dat<30 then return nil end
  if string.sub(raw_dat,1,7)=='GMDAT2|' then return raw_dat end
  if string.sub(raw_dat,-1)~='a' then return nil end
  local b24=string.sub(raw_dat,1,24)
  if #b24~=24 or not string.match(b24,'^[0-9A-Fa-f]+$') then return nil end
  local rid=ac.session.role_id
  if type(rid)~='string' or #rid==0 then
   rid=ac_hash16(tostring(path or '')..'|'..b24..'|'..tostring(native_time and native_time() or 1),'ROLE_V355')
   ac.session.role_id=rid
  end
  local sl=ac.session.slot or tonumber(string.match(tostring(path or ''),'_(%d+)%.dat$')) or 0
  ac.session.slot=sl
  local sq=(ac.session.save_seq or 0)+1
  ac.session.save_seq=sq
  ac.session.base_commit=b24
  local hdr=build_dat2_manifest_v355(rid,sl,b24,sq)
  return hdr..raw_dat
 end

 local function unwrap_dat_bytes_v358(path,raw_dat)
  if not S.__gm_ac_ready_v355 then return nil,true,'E_AC_NOT_READY' end
  if type(raw_dat)~='string' or #raw_dat<30 then return nil,true,'E_DAT_CORRUPT' end
  if string.sub(raw_dat,1,7)=='GMDAT2|' then
   local nl=string.find(raw_dat,'\n',1,true)
   if not nl or nl>256 then return nil,true,'E_DAT_HEADER_CORRUPT' end
   local line=string.sub(raw_dat,1,nl-1)
   if string.sub(line,-1)=='\r' then line=string.sub(line,1,-2) end
   local body=string.sub(raw_dat,nl+1)
   if #body<30 or string.sub(body,-1)~='a' then return nil,true,'E_DAT_BODY_CORRUPT' end
   local b24=string.sub(body,1,24)
   local ok_h,meta_or_err=parse_and_verify_dat2_line(line,b24)
   if not ok_h then return nil,true,meta_or_err end
   return body,false,meta_or_err
  end
  -- Seamless migration fallback for v1.355-v1.357 saves that had a paired .ac2 sidecar
  if type(path)=='string' and string.sub(raw_dat,-1)=='a' and #raw_dat>=30 then
   local b24=string.sub(raw_dat,1,24)
   local core=G_ROOT.核心
   if type(core)=='table' and type(core.读入文件)=='function' then
    local ok_r,ac2_raw=pcall(core.读入文件,path..'.ac2')
    if ok_r and type(ac2_raw)=='string' and #ac2_raw>=32 then
     local line=string.match(ac2_raw,'^([^\r\n]+)')
     local ok_h,meta_or_err=parse_and_verify_dat2_line(line,b24)
     if ok_h then
      return raw_dat,false,meta_or_err
     else
      return nil,true,meta_or_err
     end
    end
   end
  end
  return nil,true,'E_DAT_OLD_OR_EXTERNAL'
 end

 local function verify_dat_file_v355(path,base_md5)
  if not S.__gm_ac_ready_v355 then return false,'E_AC_NOT_READY' end
  if type(path)~='string' or type(base_md5)~='string' or #base_md5~=24 then
   return false,'E_DAT_INVALID_ARGS'
  end
  local core=G_ROOT.核心
  if type(core)~='table' or type(core.读入文件)~='function' then return false,'E_CORE_IO_MISSING' end
  local ok_r,raw=pcall(core.读入文件,path)
  if ok_r and type(raw)=='string' and string.sub(raw,1,7)=='GMDAT2|' then
   local nl=string.find(raw,'\n',1,true)
   if not nl or nl>256 then return false,'E_DAT_HEADER_CORRUPT' end
   local line=string.sub(raw,1,nl-1)
   if string.sub(line,-1)=='\r' then line=string.sub(line,1,-2) end
   local body=string.sub(raw,nl+1)
   if #body<30 or string.sub(body,-1)~='a' then return false,'E_DAT_BODY_CORRUPT' end
   local b24=string.sub(body,1,24)
   if string.upper(b24)~=string.upper(base_md5) then return false,'E_DAT_BASE_MISMATCH' end
   return parse_and_verify_dat2_line(line,base_md5)
  end
  -- Migration fallback: accept legacy v1.355-v1.357 paired .ac2 if present and valid
  local ok_a,ac2_raw=pcall(core.读入文件,path..'.ac2')
  if ok_a and type(ac2_raw)=='string' and #ac2_raw>=32 then
   local line=string.match(ac2_raw,'^([^\r\n]+)')
   return parse_and_verify_dat2_line(line,base_md5)
  end
  return false,'E_DAT_OLD_OR_EXTERNAL'
 end

 local ac_last_tick_ms=0
 local function ac_tick_v355(t_ms)
  if S.__gm_ac_locked_v355 or not S.__gm_ac_ready_v355 then return end
  if type(t_ms)=='number' then
   if ac_last_tick_ms>0 and t_ms>=ac_last_tick_ms and (t_ms-ac_last_tick_ms)<500 then
    return
   end
   ac_last_tick_ms=t_ms
  end
  -- Lightweight throttled health check (runs every 500ms, zero heavy allocation)
  ac.tick_count=(ac.tick_count or 0)+1
 end
 S.__gm_ac_tick_v355=ac_tick_v355

 -- Expose clean internal API on S
 S.__gm_ac_api_v355={
  hash16=ac_hash16,
  sign_item=sign_item_v355,
  verify_item=verify_item_v355,
  commit_item_op=commit_item_op_v355,
  audit_owned_slots=audit_owned_slots_v355,
  prepare_save_snapshot=prepare_save_snapshot_v355,
  validate_loaded_dat=validate_loaded_dat_v355,
  wrap_dat_bytes=wrap_dat_bytes_v358,
  unwrap_dat_bytes=unwrap_dat_bytes_v358,
  strip_dat_header=strip_dat_header_v358,
  verify_dat_file=verify_dat_file_v355,
  build_dat2_manifest=build_dat2_manifest_v355,
  bind_session=bind_session_v355,
  is_job_still_valid=is_job_still_valid_v355,
  build_wal2_header=build_wal2_header_v355,
  verify_wal2_header=verify_wal2_header_v355,
  verify_static_table=verify_static_table_v355,
  set_shadow=set_shadow_val_v355,
  check_shadow=check_shadow_val_v355,
  check_hp_hit=check_hp_hit_event_v355,
  check_mp_cast=check_mp_cast_event_v355,
  reset_speed_window=reset_speed_window_v355,
  observe_speed=observe_speed_sample_v355,
  register_live_mob=register_live_mob_v355,
  record_live_mob_damage=record_live_mob_damage_v355,
  audit_live_mob_hp=audit_live_mob_hp_v355,
  deterministic_roll=deterministic_roll_v355,
  acquire_slot_lock=acquire_slot_lock_v355,
  release_slot_lock=release_slot_lock_v355,
  write_diag_log=write_diag_log,
  trigger_exit=trigger_silent_exit,
  cancel_queued=cancel_all_queued_saves,
 }

 -- Mark anti-cheat module fully initialized & ready!
 ac.ready=true
 S.__gm_ac_ready_v355=true
 return ac
end
