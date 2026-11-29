-- Guimeng v1.355 runtime helper (compiled once via loadstring at module 14 init).
-- Scope: All v1.299..v1.347 features apply ONLY to 「来世续缘」.
-- 「前尘忆梦」 keeps original manual Alt pickup, warehouse button, blueprint drop rates, set rules, tooltips, corpse digging, merc mode, job restrictions, and untouched mount/shop/UI logic.
local S=...
local G_ROOT=_G
if type(S)~='table' then return end
if S.__gm_runtime_v347_installed then return end
S.__gm_runtime_v347_installed=true
S.__gm_runtime_v346_installed=true
S.__gm_runtime_v345_installed=true
S.__gm_runtime_v344_installed=true
S.__gm_runtime_v343_installed=true
S.__gm_runtime_v342_installed=true
S.__gm_runtime_v341_installed=true
S.__gm_runtime_v340_installed=true
S.__gm_runtime_v339_installed=true
S.__gm_runtime_v338_installed=true
S.__gm_runtime_v337_installed=true
S.__gm_runtime_v336_installed=true
S.__gm_runtime_v335_installed=true
S.__gm_runtime_v334_installed=true
S.__gm_runtime_v333_installed=true
S.__gm_runtime_v332_installed=true
S.__gm_runtime_v331_installed=true
S.__gm_runtime_v330_installed=true
S.__gm_runtime_v329_installed=true
S.__gm_runtime_v328_installed=true
S.__gm_runtime_v327_installed=true
S.__gm_runtime_v326_installed=true
S.__gm_runtime_v325_installed=true
S.__gm_runtime_v324_installed=true
S.__gm_runtime_v323_installed=true
S.__gm_runtime_v322_installed=true
S.__gm_runtime_v321_installed=true
S.__gm_runtime_v320_installed=true
S.__gm_runtime_v319_installed=true
S.__gm_runtime_v318_installed=true
S.__gm_runtime_v317_installed=true
S.__gm_runtime_v316_installed=true
S.__gm_runtime_v315_installed=true
S.__gm_runtime_v314_installed=true
S.__gm_runtime_v313_installed=true
S.__gm_runtime_v312_installed=true
S.__gm_runtime_v311_installed=true
S.__gm_runtime_v310_installed=true
S.__gm_runtime_v309_installed=true
S.__gm_runtime_v308_installed=true
S.__gm_runtime_v307_installed=true
S.__gm_runtime_v306_installed=true
S.__gm_runtime_v304_installed=true
S.__gm_runtime_v303_installed=true
S.__gm_runtime_v302_installed=true
S.__gm_runtime_v301_installed=true
S.__gm_runtime_v300_installed=true
S.__gm_runtime_v299_installed=true

 local BATCH_KEY='__gm_oil_batch_v263'
 local BATCH_MAX=50
 local MAX_ROLL=1-2^-53

 local function get_env_val(k)
  local ss=S.script_setting
  if type(ss)=='table' and ss[k]~=nil then return ss[k] end
  return G_ROOT[k]
 end

 local function get_U()
  local ss=S.script_setting
  if type(ss)=='table' and type(ss.Ux雌)=='table' then return ss.Ux雌 end
  if type(G_ROOT.Ux雌)=='table' then return G_ROOT.Ux雌 end
  return nil
 end

 local function is_laishi()
  local U=get_U()
  return type(U)=='table' and U.版本选择=='来世续缘'
 end

 local function finite(v)
  local n=tonumber(v)
  if type(n)~='number' or n~=n or n==math.huge or n==-math.huge then return nil end
  return n
 end

 local function unproxy(t)
  if type(t)~='table' then return t end
  local inner=rawget(t,'__数据')
  if type(inner)=='table' then return inner end
  local mt=getmetatable(t)
  if mt~=nil then
   local ok_u,u=pcall(t)
   if ok_u and type(u)=='table' then return u end
  end
  return t
 end

 local function deep_copy(t)
  if type(table)=='table' and type(table.copy)=='function' then
   return table.copy(t,true)
  end
  local function rec(v,depth)
   local u=unproxy(v)
   if type(u)~='table' or depth>8 then return u end
   local out={}
   for k,val in pairs(u) do out[k]=rec(val,depth+1) end
   return out
  end
  return rec(t,0)
 end

 local function protect_table(t)
  if type(S.数据保护)=='function' then
   return S.数据保护(t,true)
  end
  return t
 end

 local function random_unit()
  local eng=G_ROOT.引擎
  local v=eng and eng:取随机小数(0,1)
  local n=finite(v) or 0
  if n<0 then n=0 elseif n>MAX_ROLL then n=MAX_ROLL end
  return n
 end

 local function new_oil_batch()
  local eng=G_ROOT.引擎
  local raw_n=eng and eng:取随机整数(1,BATCH_MAX)
  local n=finite(raw_n)
  if not n or n%1~=0 or n<1 or n>BATCH_MAX then
   error('invalid oil batch length')
  end
  local values={}
  for i=1,n do
   values[i]=string.format('%.17g',random_unit())
  end
  return {version=1,length=n,next=1,values=values}
 end

 local function validate_oil_batch(batch)
  if type(batch)~='table' then return false,'not_table' end
  local raw=unproxy(batch)
  if type(raw)~='table' then return false,'unproxy_fail' end
  if rawget(raw,'version')~=1 then return false,'bad_version' end
  local n=finite(rawget(raw,'length'))
  local nxt=finite(rawget(raw,'next'))
  if not n or n%1~=0 or n<1 or n>BATCH_MAX then return false,'bad_length' end
  -- Exhausted batch (next == length + 1) is valid and must be preserved as-is.
  if not nxt or nxt%1~=0 or nxt<1 or nxt>n+1 then return false,'bad_next' end
  local vals=unproxy(rawget(raw,'values'))
  if type(vals)~='table' then return false,'values_not_table' end
  for j=1,n do
   local v=finite(rawget(vals,j))
   if not v or v<0 or v>=1 then return false,'bad_value_'..tostring(j) end
  end
  return true,nil
 end

 local function record_anomaly(reason,detail,item)
  local log=S.__gm_mount_batch_anomalies_v299
  if type(log)~='table' then log={}; S.__gm_mount_batch_anomalies_v299=log end
  local name=type(item)=='table' and item.名称 or ''
  local entry={reason=reason,detail=detail,name=name}
  if #log<100 then log[#log+1]=entry end
  if type(S.__gm_diag_checkpoint_v159)=='function' then
   pcall(S.__gm_diag_checkpoint_v159,'mount.batch.anomaly',tostring(reason)..':'..tostring(detail)..':'..tostring(name))
  end
 end

 local function is_shared_template(item)
  local templates=S.游戏道具组
  if type(templates)~='table' then return false end
  local name=item.名称
  if name==nil then return false end
  local tmpl=templates[name]
  if type(tmpl)~='table' then return false end
  if item==tmpl then return true end
  local ri,rt=unproxy(item),unproxy(tmpl)
  return type(ri)=='table' and ri==rt
 end

 local function ensure_mount_batch(item,source)
  if not is_laishi() then return 'skip_story' end
  if type(item)~='table' then return 'skip_type' end
  if item.子类~='坐骑' then return 'skip_not_mount' end
  if is_shared_template(item) then return 'skip_template' end
  local extra=item.附加
  if extra~=nil and type(extra)~='table' then
   record_anomaly(source or 'unknown','extra_not_table',item)
   return 'anomaly_extra'
  end
  local raw_extra=type(extra)=='table' and unproxy(extra) or nil
  local existing=type(raw_extra)=='table' and rawget(raw_extra,BATCH_KEY) or nil
  if existing~=nil then
   local ok,why=validate_oil_batch(existing)
   if ok then return 'keep_valid' end
   record_anomaly(source or 'unknown',why or 'invalid_batch',item)
   return 'anomaly_preserved'
  end
  local ok_gen,batch=pcall(new_oil_batch)
  if not ok_gen or type(batch)~='table' then
   record_anomaly(source or 'unknown','rng_failed',item)
   return 'rng_error'
  end
  local next_extra=type(extra)=='table' and deep_copy(extra) or {}
  next_extra[BATCH_KEY]=batch
  item.附加=protect_table(next_extra)
  return 'initialized'
 end

 S.__gm_ensure_mount_batch_v299=function(item,source)
  local ok,res=pcall(ensure_mount_batch,item,source)
  if ok then return res end
  record_anomaly(source or 'unknown','exception:'..tostring(res),item)
  return 'error'
 end

 S.__gm_on_slot_item_v299=function(slot_id,source)
  if S.__gm_loading_save_v299 then return 'deferred_load' end
  if not is_laishi() then return 'skip_story' end
  local bag=S.包裹物品组
  if type(bag)~='table' or slot_id==nil then return 'skip_slot' end
  local cell=bag[slot_id]
  if type(cell)~='table' then return 'skip_cell' end
  return S.__gm_ensure_mount_batch_v299(cell.道具,source)
 end

 local function migrate_mounts_once()
  if not is_laishi() then return {skipped=true} end
  local seen={}
  local stats={scanned=0,initialized=0,kept=0,anomalies=0,errors=0}
  local function visit_item(it,src)
   if type(it)~='table' then return end
   local key=unproxy(it)
   if type(key)~='table' or seen[key] then return end
   seen[key]=true
   if it.子类~='坐骑' then return end
   stats.scanned=stats.scanned+1
   local res=S.__gm_ensure_mount_batch_v299(it,src)
   if res=='initialized' then stats.initialized=stats.initialized+1
   elseif res=='keep_valid' then stats.kept=stats.kept+1
   elseif res=='anomaly_preserved' or res=='anomaly_extra' then stats.anomalies=stats.anomalies+1
   elseif res=='error' or res=='rng_error' then stats.errors=stats.errors+1 end
  end
  local bag=S.包裹物品组
  if type(bag)=='table' then
   for _,cell in pairs(bag) do
    if type(cell)=='table' and type(cell.道具)=='table' then
     visit_item(cell.道具,'load_bag')
    end
   end
  end
  local wins=S.界面_窗口_数组
  if type(wins)=='table' then
   for i=1,#wins do
    local w=wins[i]
    local ctrls=type(w)=='table' and w.控件组
    if type(ctrls)=='table' then
     for j=1,#ctrls do
      local c=ctrls[j]
      local obj=type(c)=='table' and c.对象
      if type(obj)=='table' and type(obj.道具)=='table' then
       visit_item(obj.道具,'load_window')
      end
     end
    end
   end
  end
  local U=get_U()
  if type(U)=='table' then
   if type(U.佣兵背包)=='table' then
    for _,cell in pairs(U.佣兵背包) do
     if type(cell)=='table' and type(cell.道具)=='table' then
      visit_item(cell.道具,'load_merc_bag')
     end
    end
   end
   if type(U.胚子考虑)=='function' then
    local ok_p,cfg=pcall(U.胚子考虑)
    if ok_p and type(cfg)=='table' and type(cfg.主角格子)=='table' then
     for _,cell in pairs(cfg.主角格子) do
      if type(cell)=='table' and type(cell.道具)=='table' then
       visit_item(cell.道具,'load_hero_slots')
      end
     end
    end
   end
  end
  local hero=S.Hero
  if type(hero)=='table' and type(hero.装备)=='table' then
   for _,it in pairs(hero.装备) do
    if type(it)=='table' then visit_item(it,'load_hero_equip') end
   end
  end
  local mouse=G_ROOT.Q_鼠标
  if type(mouse)=='table' and type(mouse.道具)=='table' then
   visit_item(mouse.道具,'load_mouse')
  end
  S.__gm_mount_migrate_last_v299=stats
  return stats
 end

 S.__gm_migrate_mounts_v299=migrate_mounts_once

 -- ========================================================================
 -- v1.309/v1.310 Boss set blueprint drop rate tuning (「来世续缘」 only)
 --   - All 32 Boss set blueprint items (from m12/4111 套装属性 materials)
 --   - On Boss templates (附加.BOSS ~= nil) in S.游戏属性组, rewrite their
 --     drop_item denominator from 20/30/50 to 100 so that under the active
 --     11x regular drop rule (roll <= 11 in all 247 monster spawn callbacks),
 --     the baseline (M=1) drop rate is exactly 11/100 = 11.00%.
 --   - Normal trash-mob blueprint entries (10000/50000/100000, BOSS == nil)
 --     are left untouched.
 --   - Clears Ux雌.伯伯扣扣() cached drop tables on transition so new Boss
 --     spawns immediately pick up the updated denominator.
 --   - Automatically restores original drop_item strings if switched back
 --     to 「前尘忆梦」.
 -- ========================================================================
 local BOSS_BLUEPRINT_TARGET_DENOM=200
 local BOSS_BLUEPRINT_ITEMS={
  ['沃玛教主的利爪']=true,['触龙神的毒囊']=true,['骷髅教主的火种']=true,['魔血之魂晶']=true,
  ['赤月恶魔的尖刺']=true,['祖玛教主的怒火']=true,['金刚不朽光环']=true,['罪孽教主的长舌']=true,
  ['罪孽证据的钥匙']=true,['牛魔王的尖角']=true,['震天魔神的权杖']=true,['霸王教主的巨刃']=true,
  ['诺玛族之物']=true,['地灭天王的荆棘']=true,['火影的光辉']=true,['冥影魔王的羽翼']=true,
  ['骷髅魔王的火种']=true,['杀魔']=true,['师玉']=true,['九梦']=true,
  ['玄武天王核心']=true,['青龙天王核心']=true,['朱雀天王核心']=true,['白虎天王核心']=true,
  ['魔灵神主核心']=true,['阎昆魔素']=true,['赤龙的法器']=true,['赤龙的心脏']=true,
  ['卧龙的逆鳞']=true,['虎战领主之爪']=true,['皇陵鲲吾剑']=true,['毁灭之爪']=true,
 }
 local bp_drop_state={
  last_laishi=nil,
  applied_count=0,
  originals={},
 }
 S.__gm_bp_drop_state_v309=bp_drop_state

 local function split_plain_v309(s,sep)
  local out={}
  local pos=1
  local len=#s
  while pos<=len do
   local idx=string.find(s,sep,pos,true)
   if idx then
    out[#out+1]=string.sub(s,pos,idx-1)
    pos=idx+#sep
   else
    out[#out+1]=string.sub(s,pos)
    break
   end
  end
  return out
 end

 local function rewrite_boss_drop_str_v309(s,target_denom)
  if type(s)~='string' or #s==0 then return s,false end
  local entries=split_plain_v309(s,'|')
  local changed=false
  local ds=tostring(target_denom)
  for i=1,#entries do
   local e=entries[i]
   if #e>0 then
    local parts=split_plain_v309(e,',')
    local nm=parts[1]
    if nm and BOSS_BLUEPRINT_ITEMS[nm] and #parts>=3 then
     parts[3]=ds
     if #parts>=4 then parts[4]=ds end
     local rebuilt=parts[1]
     for j=2,#parts do rebuilt=rebuilt..','..parts[j] end
     if rebuilt~=e then
      entries[i]=rebuilt
      changed=true
     end
    end
   end
  end
  if not changed then return s,false end
  local res=entries[1] or ''
  for i=2,#entries do res=res..'|'..entries[i] end
  return res,true
 end
 S.__gm_rewrite_boss_drop_v309=rewrite_boss_drop_str_v309

 local function clear_drop_cache_for_v309(names)
  local U=get_U()
  if type(U)~='table' or (type(U.伯伯扣扣)~='function' and type(U.伯伯扣扣)~='table') then return end
  local ok,cache=pcall(U.伯伯扣扣)
  if not ok or type(cache)~='table' then return end
  for nm in pairs(names) do
   cache[nm]=nil
  end
 end

 local function sync_boss_blueprint_drops_v309()
  local cur_laishi=is_laishi()
  local chars=S.游戏属性组
  if type(chars)~='table' then
   bp_drop_state.last_laishi=cur_laishi
   return 0
  end
  local touched={}
  local any_touched=false
  local count=0
  if cur_laishi then
   for mname,cfg in pairs(chars) do
    if type(cfg)=='table' then
     local raw=unproxy(cfg)
     if type(raw)=='table' and type(raw.drop_item)=='string' then
      local extra=raw.附加
      local raw_extra=type(extra)=='table' and unproxy(extra) or nil
      local is_boss=(type(raw_extra)=='table' and raw_extra.BOSS~=nil) or (type(extra)=='table' and extra.BOSS~=nil)
      if is_boss then
       local orig=bp_drop_state.originals[mname] or raw.drop_item
       local rewritten,changed=rewrite_boss_drop_str_v309(orig,BOSS_BLUEPRINT_TARGET_DENOM)
       if changed then
        if bp_drop_state.originals[mname]==nil then
         bp_drop_state.originals[mname]=orig
        end
        if raw.drop_item~=rewritten then
         raw.drop_item=rewritten
         touched[mname]=true
         any_touched=true
        end
        count=count+1
       end
      end
     end
    end
   end
   bp_drop_state.applied_count=count
  else
   for mname,orig in pairs(bp_drop_state.originals) do
    local cfg=chars[mname]
    if type(cfg)=='table' then
     local raw=unproxy(cfg)
     if type(raw)=='table' and raw.drop_item~=orig then
      raw.drop_item=orig
      touched[mname]=true
      any_touched=true
     end
    end
   end
   bp_drop_state.applied_count=0
  end
  if any_touched then
   clear_drop_cache_for_v309(touched)
  end
  bp_drop_state.last_laishi=cur_laishi
  return count
 end
 S.__gm_sync_boss_bp_drops_v309=sync_boss_blueprint_drops_v309

 -- ========================================================================
 -- v1.311 Equipment tooltip Mir3 layout & socketed gem formatting (「来世续缘」 only)
 --   Root cause fixed:
 --   - In m12/321 (【数据库/道具显示托管】), register R4 holds the item template table.
 --     When guild is active (行会 / 佣兵行会 ~= nil) on equipped slots (1..13 / 397..409),
 --     or when an item has 套装属性, m12/321 overwrites R4 with an integer (0/1/count).
 --     Then m12/320(text, item, R4) sees type(R4)~='table' and bails out, reverting the
 --     tooltip to the raw centered (#md) non-Mir3 layout with (MAX) and split 强元素.
 --   Fix:
 --   - Wrap Ux雌.托管显示.道具 in 「来世续缘」 only (「前尘忆梦」 m12/317 untouched).
 --   - Whenever m12/320 was skipped (output still has #md / #rt / (MAX)), apply the exact
 --     traditional Mir3 layout using the real item template, while preserving 套装信息
 --     elemental bonus lines.
 --   - Reformat every socketed gem line under 镶嵌信息 (one line per gem) into traditional
 --     Mir3 format matching bag tooltips (e.g. +1最大破坏 -> 破坏:0-1 (+1)).
 -- ========================================================================
 local MIR3_ATK_ELEMS={
  {'攻火元素','火','火焰','火(火焰)伤害'},
  {'攻冰元素','冰','寒冰','冰(寒冰)伤害'},
  {'攻雷元素','雷','电击','雷(雷电)伤害'},
  {'攻风元素','风','飓风','风(飓风)伤害'},
  {'攻神元素','圣','神圣','神(神圣)伤害'},
  {'攻暗元素','暗','暗黑','暗(暗黑)伤害'},
  {'攻幻元素','幻','幻影','幻(幻影)伤害'},
 }
 local GEM_STAT_FMT_V311={
  ['最大破坏']={'破坏','max'},
  ['最小破坏']={'破坏','min'},
  ['最大自然']={'自然系魔法','max'},
  ['最小自然']={'自然系魔法','min'},
  ['最大灵魂']={'灵魂系魔法','max'},
  ['最小灵魂']={'灵魂系魔法','min'},
  ['最大防御力']={'防御','max'},
  ['最小防御力']={'防御','min'},
  ['最大魔法防御']={'魔防','max'},
  ['最小魔法防御']={'魔防','min'},
  ['准确']={'准确','plus'},
  ['生命值上限']={'生命值','plus'},
  ['魔法值上限']={'魔法值','plus'},
 }
 local NUM_CHARS_V311={
  ['0']=true,['1']=true,['2']=true,['3']=true,['4']=true,
  ['5']=true,['6']=true,['7']=true,['8']=true,['9']=true,
  ['.']=true,['-']=true,
 }
 local UPPER_CHARS_V311={
  A=true,B=true,C=true,D=true,E=true,F=true,G=true,H=true,I=true,J=true,K=true,L=true,M=true,
  N=true,O=true,P=true,Q=true,R=true,S=true,T=true,U=true,V=true,W=true,X=true,Y=true,Z=true,
 }
 local tooltip_state_v311={
  wrapped_fn=nil,
  orig_fn=nil,
 }
 S.__gm_tooltip_state_v311=tooltip_state_v311

 local function split_lines_v311(s)
  local out={}
  local pos=1
  local len=#s
  while true do
   local idx=string.find(s,'\n',pos,true)
   if idx then
    out[#out+1]=string.sub(s,pos,idx-1)
    pos=idx+1
   else
    out[#out+1]=string.sub(s,pos,len)
    break
   end
  end
  return out
 end

 local function replace_plain_v311(s,pat,rep)
  if type(s)~='string' or #pat==0 then return s end
  local out=''
  local pos=1
  local plen=#pat
  while true do
   local idx=string.find(s,pat,pos,true)
   if not idx then
    if pos==1 then return s end
    return out..string.sub(s,pos)
   end
   out=out..string.sub(s,pos,idx-1)..rep
   pos=idx+plen
  end
 end

 local function strip_tags_v311(ln)
  local s=ln
  local out=''
  local pos=1
  local len=#s
  while pos<=len do
   local idx=string.find(s,'#',pos,true)
   if not idx then
    out=out..string.sub(s,pos,len)
    break
   end
   if idx>pos then
    out=out..string.sub(s,pos,idx-1)
   end
   local nxt=string.sub(s,idx+1,idx+2)
   if nxt=='c(' then
    local close=string.find(s,')',idx+3,true)
    if close then
     pos=close+1
    else
     out=out..'#'
     pos=idx+1
    end
   elseif nxt=='md' or nxt=='rt' then
    pos=idx+3
   elseif UPPER_CHARS_V311[string.sub(s,idx+1,idx+1)] then
    pos=idx+2
   else
    out=out..'#'
    pos=idx+1
   end
  end
  return out
 end

 local function parse_plus_num_tail_v311(s)
  if string.sub(s,1,1)~='+' then return nil,nil end
  local i=2
  local len=#s
  while i<=len and NUM_CHARS_V311[string.sub(s,i,i)] do
   i=i+1
  end
  if i==2 then return nil,nil end
  return string.sub(s,2,i-1),string.sub(s,i)
 end

 local function rtrim_spaces_v311(s)
  local len=#s
  while len>0 do
   local ch=string.sub(s,len,len)
   if ch==' ' or ch=='\t' or ch=='\r' then
    len=len-1
   else
    break
   end
  end
  return string.sub(s,1,len)
 end

 local function replace_title_color_v311(text,title_col)
  local pfx='#md#f(宋_9_炭灰,#c('
  local idx=string.find(text,pfx,1,true)
  if not idx then return text end
  local num_start=idx+#pfx
  local close=string.find(text,')',num_start,true)
  if not close or close<=num_start then return text end
  local old_num=string.sub(text,num_start,close-1)
  if tonumber(old_num)==nil then return text end
  return string.sub(text,1,num_start-1)..tostring(title_col)..string.sub(text,close)
 end

 local function lookup_item_template_v311(item)
  if type(item)~='table' or item.名称==nil then return nil end
  local gly=get_env_val('Gly独')
  if type(gly)=='table' and (type(gly.取道具信息_名称)=='function' or type(gly.取道具信息_名称)=='table') then
   local ok,got=pcall(gly.取道具信息_名称,item.名称)
   if ok and type(got)=='table' then return got end
  end
  local db=S.游戏道具组
  if type(db)=='table' and type(db[item.名称])=='table' then
   return db[item.名称]
  end
  return nil
 end

 local function apply_mir3_layout_v311(text,item,tmpl)
  if type(text)~='string' or type(item)~='table' then return text end
  if type(tmpl)~='table' then tmpl={} end
  local extra=item.附加
  if item.分类=='装备' then
   local tier=type(extra)=='table' and tonumber(extra.条数) or nil
   local title_col=nil
   if tier==7 then
    title_col=4294946098
   elseif tier and tier>=3 and tier<=6 then
    title_col=4294967040
    if tier==3 then title_col=4287090411
    elseif tier==4 then title_col=4283207167
    elseif tier==6 then title_col=4293446776 end
   end
   if title_col then
    text=replace_title_color_v311(text,title_col)
   end

   local identified=(type(extra)=='table' and extra.鉴定==nil)
   local src=identified and item or tmpl
   local atk_pfx='攻击元素:'
   local atk_block=''
   for i=1,#MIR3_ATK_ELEMS do
    local e=MIR3_ATK_ELEMS[i]
    local v=tonumber(src[e[1]])
    if v==nil then v=tonumber(tmpl[e[1]]) or 0 end
    if v~=0 then
     atk_block=atk_block..'#md#c(-8323328)'..atk_pfx..e[2]..'('..e[3]..')'..(v>0 and '+' or '')..v..'\n'
    end
   end

   local raw_lines=split_lines_v311(text)
   local lines={}
   local ins=nil
   local in_tail=false
   for li=1,#raw_lines do
    local ln=raw_lines[li]
    local clean=strip_tags_v311(ln)
    if not in_tail and (string.find(clean,'镶嵌信息',1,true) or string.find(clean,'套装信息',1,true) or string.find(clean,'镶嵌属性',1,true) or string.find(clean,'附魔属性',1,true)) then
     in_tail=true
     if not ins then ins=#lines+1 end
    end
    local drop=false
    if not in_tail then
     if string.sub(clean,1,#atk_pfx)==atk_pfx then
      drop=true
     elseif string.sub(clean,1,1)=='+' then
      local _,tail=parse_plus_num_tail_v311(clean)
      if tail then
       for i=1,#MIR3_ATK_ELEMS do
        local tag=MIR3_ATK_ELEMS[i][4]
        if string.sub(tail,1,#tag)==tag then
         drop=true
         break
        end
       end
      end
     end
     if not ins and (string.find(clean,'需要等级:',1,true)
      or string.find(clean,'无级别限制',1,true)
      or string.sub(clean,1,1)=='+') then
      ins=#lines+1
     end
    end
    if not drop then
     lines[#lines+1]=ln
    end
   end
   if not ins then ins=#lines+1 end
   local rebuilt=''
   for i=1,#lines+1 do
    if i==ins then rebuilt=rebuilt..atk_block end
    if i<=#lines then rebuilt=rebuilt..lines[i]..'\n' end
   end
   text=string.sub(rebuilt,1,-2)

   local strong_pfx='强元素:'
   local s_raw=split_lines_v311(text)
   local s_lines={}
   local first_strong_pos=nil
   local strong_buf=''
   local strong_cnt=0
   local last_atk_pos=nil
   local req_lv_pos=nil
   for li=1,#s_raw do
    local ln=s_raw[li]
    local clean=strip_tags_v311(ln)
    if string.sub(clean,1,#strong_pfx)==strong_pfx then
     strong_cnt=strong_cnt+1
     local p=string.find(ln,strong_pfx,1,true)
     if first_strong_pos==nil then
      first_strong_pos=#s_lines+1
      strong_buf=ln
     elseif (strong_cnt-1)%2==0 then
      strong_buf=strong_buf..'\n　　　 '..string.sub(ln,1,p-1)..string.sub(ln,p+#strong_pfx)
     else
      strong_buf=strong_buf..' '..string.sub(ln,1,p-1)..string.sub(ln,p+#strong_pfx)
     end
    else
     s_lines[#s_lines+1]=ln
     if string.sub(clean,1,#atk_pfx)==atk_pfx then
      last_atk_pos=#s_lines
     end
     if req_lv_pos==nil and (string.find(clean,'需要等级:',1,true) or string.find(clean,'无级别限制',1,true)) then
      req_lv_pos=#s_lines
     end
    end
   end
   if first_strong_pos then
    local pos=(last_atk_pos and (last_atk_pos+1)) or req_lv_pos or first_strong_pos
    local out=''
    for i=1,#s_lines+1 do
     if i==pos then out=out..strong_buf..'\n' end
     if i<=#s_lines then out=out..s_lines[i]..'\n' end
    end
    text=string.sub(out,1,-2)
   end

   text=replace_plain_v311(text,'#md','')
   text=replace_plain_v311(text,'#rt','')
  end
  text=replace_plain_v311(text,'(MAX)','')
  return text
 end

 local GEM_PARTS_V312={'武器','防具','首饰'}

 local function format_gem_stat_value_v312(stat,num,sep)
  local spec=stat and GEM_STAT_FMT_V311[stat] or nil
  if not spec or num==nil then return nil end
  local label,kind=spec[1],spec[2]
  local n=tostring(num)
  local nv=tonumber(n)
  local sign=(nv and nv<0) and '' or '+'
  if kind=='max' then
   return label..sep..sign..'0-'..n
  elseif kind=='min' then
   return label..sep..sign..n..'-0'
  else
   return label..sep..sign..n
  end
 end

 local function reformat_gem_section_v311(text)
  if type(text)~='string' or not string.find(text,'镶嵌信息',1,true) then return text end
  local raw_lines=split_lines_v311(text)
  local out={}
  local in_gem=false
  local gem_pfx='#c(-5385052)'
  local gem_pfx_len=#gem_pfx
  for li=1,#raw_lines do
   local ln=raw_lines[li]
   if string.find(ln,'镶嵌信息',1,true) then
    in_gem=true
    out[#out+1]='#f(宋_9_炭灰,#c(-22312)镶嵌属性#W)'
   elseif in_gem then
    local matched=false
    if string.sub(ln,1,gem_pfx_len)==gem_pfx then
     local num,rest=parse_plus_num_tail_v311(string.sub(ln,gem_pfx_len+1))
     local stat=rest and rtrim_spaces_v311(rest) or nil
     local desc=format_gem_stat_value_v312(stat,num,':')
     if desc then
      out[#out+1]='#c(-8323200)'..desc..'#W'
      matched=true
     end
    end
    if not matched then
     in_gem=false
     out[#out+1]=ln
    end
   else
    out[#out+1]=ln
   end
  end
  local res=out[1] or ''
  for i=2,#out do res=res..'\n'..out[i] end
  return res
 end

 local function append_gem_item_effects_v312(text,item)
  if type(text)~='string' or type(item)~='table' then return text end
  if item.子类~='宝石' or type(item.名称)~='string' then return text end
  local already=(string.find(text,'武器: ',1,true) and string.find(text,'防具: ',1,true) and string.find(text,'首饰: ',1,true))
  if already then
   text=replace_plain_v311(text,'#md','')
   text=replace_plain_v311(text,'#rt','')
   return text
  end
  local U=get_U()
  if type(U)~='table' or (type(U.暴食模块)~='function' and type(U.暴食模块)~='table') then return text end
  local ok,mod=pcall(U.暴食模块)
  if not ok or type(mod)~='table' then return text end
  local extra_lines={}
  for i=1,#GEM_PARTS_V312 do
   local part=GEM_PARTS_V312[i]
   local ptbl=mod[part]
   local entry=type(ptbl)=='table' and ptbl[item.名称] or nil
   if type(entry)=='table' then
    local stat_desc=format_gem_stat_value_v312(entry[2],entry[3],':')
    if stat_desc then
     extra_lines[#extra_lines+1]='#c(-8323200)'..part..': '..stat_desc..'#W'
    end
   end
  end
  if #extra_lines==0 then return text end
  text=replace_plain_v311(text,'#md','')
  text=replace_plain_v311(text,'#rt','')
  local raw_lines=split_lines_v311(text)
  local ins_after=nil
  local ins_before=nil
  for li=1,#raw_lines do
   local ln=raw_lines[li]
   if ins_after==nil and string.find(ln,'可镶嵌于镶孔中',1,true) then
    ins_after=li
   end
   if ins_before==nil and string.find(ln,'Shift+左键放入备用背包',1,true) then
    ins_before=li
   end
  end
  local insert_idx
  if ins_after~=nil then
   insert_idx=ins_after+1
  elseif ins_before~=nil then
   insert_idx=ins_before
  else
   insert_idx=#raw_lines+1
  end
  local out={}
  for i=1,#raw_lines+1 do
   if i==insert_idx then
    for j=1,#extra_lines do out[#out+1]=extra_lines[j] end
   end
   if i<=#raw_lines then out[#out+1]=raw_lines[i] end
  end
  local res=out[1] or ''
  for i=2,#out do res=res..'\n'..out[i] end
  return res
 end

 local SET_STAT_FMT_V314={
  ['最大破坏']={'破坏','max'},
  ['最小破坏']={'破坏','min'},
  ['最大自然']={'自然系魔法','max'},
  ['最大自然系魔法']={'自然系魔法','max'},
  ['最小自然']={'自然系魔法','min'},
  ['最小自然系魔法']={'自然系魔法','min'},
  ['最大灵魂']={'灵魂系魔法','max'},
  ['最大灵魂系魔法']={'灵魂系魔法','max'},
  ['最小灵魂']={'灵魂系魔法','min'},
  ['最小灵魂系魔法']={'灵魂系魔法','min'},
  ['最大防御力']={'防御','max'},
  ['最小防御力']={'防御','min'},
  ['最大魔法防御']={'魔防','max'},
  ['最小魔法防御']={'魔防','min'},
  ['最大伤害值']={'伤害','max'},
  ['最小伤害值']={'伤害','min'},
  ['准确']={'准确','val'},
  ['敏捷']={'敏捷','val'},
  ['生命值上限']={'生命值','val'},
  ['魔法值上限']={'魔法值','val'},
  ['暴击']={'暴击','val'},
  ['暴击伤害']={'暴击伤害','val'},
  ['抵抗暴击']={'抵抗暴击','val'},
  ['抵抗破防']={'抵抗破防','val'},
  ['抵抗真伤']={'抵抗破防','val'},
  ['抵抗后仰']={'抵抗后仰','val'},
  ['破防几率']={'破防几率','val'},
  ['真伤几率']={'破防几率','val'},
  ['提升攻击速度']={'攻击速度','val'},
  ['更佳的机会取得魔法装备']={'更佳的机会取得魔法装备','val'},
  ['火(火焰)伤害']={'攻击元素:火(火焰)','atk_elem'},
  ['冰(寒冰)伤害']={'攻击元素:冰(寒冰)','atk_elem'},
  ['雷(雷电)伤害']={'攻击元素:雷(电击)','atk_elem'},
  ['风(飓风)伤害']={'攻击元素:风(飓风)','atk_elem'},
  ['神(神圣)伤害']={'攻击元素:圣(神圣)','atk_elem'},
  ['暗(暗黑)伤害']={'攻击元素:暗(暗黑)','atk_elem'},
  ['幻(幻影)伤害']={'攻击元素:幻(幻影)','atk_elem'},
  ['火(火焰)抗性']={'强元素:火(火焰)','str_elem'},
  ['冰(寒冰)抗性']={'强元素:冰(寒冰)','str_elem'},
  ['雷(雷电)抗性']={'强元素:雷(电击)','str_elem'},
  ['风(飓风)抗性']={'强元素:风(飓风)','str_elem'},
  ['神(神圣)抗性']={'强元素:神(神圣)','str_elem'},
  ['暗(暗黑)抗性']={'强元素:暗(暗黑)','str_elem'},
  ['幻(幻影)抗性']={'强元素:幻(幻影)','str_elem'},
 }

 local function parse_signed_num_tail_v314(s)
  local first=string.sub(s,1,1)
  if first~='+' and first~='-' then return nil,nil end
  local i=2
  local len=#s
  while i<=len and NUM_CHARS_V311[string.sub(s,i,i)] do
   i=i+1
  end
  if i==2 then return nil,nil end
  local raw_num=string.sub(s,2,i-1)
  if first=='-' then raw_num='-'..raw_num end
  return raw_num,string.sub(s,i)
 end

 local function format_set_stat_text_v314(clean)
  local s=rtrim_spaces_v311(clean)
  if #s==0 then return nil,false end
  local num,rest=parse_signed_num_tail_v314(s)
  if num and rest then
   local spec=SET_STAT_FMT_V314[rest]
   if spec then
    local label,kind=spec[1],spec[2]
    local nv=tonumber(num)
    local sign=(nv and nv<0) and '' or '+'
    if kind=='max' then
     return label..':'..sign..'0-'..num,false
    elseif kind=='min' then
     return label..':'..sign..num..'-0',false
    elseif kind=='atk_elem' then
     return label..sign..num,true
    elseif kind=='str_elem' then
     return label..'x'..num,true
    else
     return label..':'..sign..num,false
    end
   end
  end
  -- Suffix-plus stats such as 击中生命恢复+8, 击杀生命恢复+50, 击杀魔法恢复+38, 每10秒恢复法力+10, 魔法药水恢复量+50
  local plus_pos=string.find(s,'+',1,true)
  if plus_pos and plus_pos>1 and plus_pos<#s then
   local tail_num=string.sub(s,plus_pos+1)
   local num_part=tail_num
   if string.sub(num_part,-1)=='%' then num_part=string.sub(num_part,1,-2) end
   if #num_part>0 and tonumber(num_part)~=nil then
    local head=string.sub(s,1,plus_pos-1)
    if head~='Shift' then
     return head..':+'..tail_num,false
    end
   end
  end
  return nil,false
 end

 local function format_set_blueprint_tooltip_v314(text)
  if type(text)~='string' then return text end
  text=replace_plain_v311(text,'#md','')
  text=replace_plain_v311(text,'#rt','')
  local raw_lines=split_lines_v311(text)
  local out={}
  local in_stats=false
  local pfx='#c(-5385052)'
  local pfx_len=#pfx
  for li=1,#raw_lines do
   local ln=raw_lines[li]
   if not in_stats and string.sub(ln,1,pfx_len)==pfx then
    local body=string.sub(ln,pfx_len+1)
    local formatted,is_elem=format_set_stat_text_v314(body)
    if formatted then
     in_stats=true
     local col=is_elem and '#c(-8323328)' or '#c(-8323200)'
     out[#out+1]=col..formatted..'#W'
    else
     out[#out+1]=ln
    end
   elseif in_stats then
    if string.sub(ln,1,1)=='#' then
     in_stats=false
     out[#out+1]=ln
    else
     local formatted,is_elem=format_set_stat_text_v314(ln)
     if formatted then
      local col=is_elem and '#c(-8323328)' or '#c(-8323200)'
      out[#out+1]=col..formatted..'#W'
     else
      in_stats=false
      out[#out+1]=ln
     end
    end
   else
    out[#out+1]=ln
   end
  end
  if type(out[1])=='string' and string.find(out[1],'图纸',1,true) then
   out[1]=replace_plain_v311(out[1],'图纸','附魔卷')
  end
  local res=out[1] or ''
  for i=2,#out do res=res..'\n'..out[i] end
  res=replace_plain_v311(res,'#c(-45824)拖到装备使用','#Y拖到坐骑/勋章/印记使用#W')
  if not string.find(res,'同名附魔不重复叠加',1,true) then
   if string.find(res,'#Y拖到坐骑/勋章/印记使用#W',1,true) then
    res=replace_plain_v311(res,'#Y拖到坐骑/勋章/印记使用#W','#Y拖到坐骑/勋章/印记使用#W\n#Y同名附魔不重复叠加#W')
   elseif string.find(res,'Shift+左键放入备用背包',1,true) then
    res=replace_plain_v311(res,'#WShift+左键放入备用背包','#Y同名附魔不重复叠加#W\n#WShift+左键放入备用背包')
    if not string.find(res,'同名附魔不重复叠加',1,true) then
     res=res..'\n#Y同名附魔不重复叠加#W'
    end
   else
    res=res..'\n#Y同名附魔不重复叠加#W'
   end
  end
  return res
 end

 local function reformat_equip_set_section_v314(text,force_active,force_inactive,sname,inactive_note)
  if type(text)~='string' or not string.find(text,'套装信息',1,true) then return text end
  local note_line=(type(inactive_note)=='string' and #inactive_note>0) and inactive_note or '#R附魔仅在坐骑/勋章/印记生效#W'
  local raw_lines=split_lines_v311(text)
  local moved_name_line=nil
  local skip_idx=nil
  if type(sname)=='string' and #sname>0 then
   for li=1,#raw_lines do
    local ln=raw_lines[li]
    if string.find(ln,'套装信息',1,true) then break end
    if strip_tags_v311(ln)==sname then
     moved_name_line=ln
     skip_idx=li
     break
    end
   end
  end
  local out={}
  local in_set=false
  local inactive=false
  local note_appended=false
  local pfx='#c(-5385052)'
  local pfx_len=#pfx
  for li=1,#raw_lines do
   if li~=skip_idx then
    local ln=raw_lines[li]
    if string.find(ln,'套装信息',1,true) then
     in_set=true
     inactive=(force_inactive==true)
     out[#out+1]='#f(宋_9_炭灰,#c(-7350017)附魔属性#W)'
     if moved_name_line~=nil then
      if force_inactive then
       local clean_nm=strip_tags_v311(moved_name_line)
       if #clean_nm==0 and type(sname)=='string' then clean_nm=sname end
       out[#out+1]='#f(宋_9_炭灰,#c(-5592406)'..clean_nm..'#W)'
      elseif string.sub(moved_name_line,1,3)=='#f(' then
       out[#out+1]=moved_name_line
      elseif string.sub(moved_name_line,1,2)=='#G' then
       local nm_body=string.sub(moved_name_line,3)
       if string.sub(nm_body,-2)=='#W' then nm_body=string.sub(nm_body,1,-3) end
       out[#out+1]='#f(宋_9_炭灰,#c(-16711936)'..nm_body..'#W)'
      else
       local nm_body=moved_name_line
       if string.sub(nm_body,-2)=='#W' then nm_body=string.sub(nm_body,1,-3) end
       out[#out+1]='#f(宋_9_炭灰,'..nm_body..'#W)'
      end
     end
    elseif in_set then
     local body=ln
     if string.sub(ln,1,pfx_len)==pfx then
      body=string.sub(ln,pfx_len+1)
      if not force_inactive then inactive=false end
     elseif string.sub(ln,1,2)=='#H' then
      body=string.sub(ln,3)
      if not force_active then inactive=true end
     elseif string.sub(ln,1,1)=='#' then
      in_set=false
      if force_inactive and not note_appended then
       out[#out+1]=note_line
       note_appended=true
      end
      out[#out+1]=ln
      body=nil
     end
     if body~=nil then
      local formatted,is_elem=format_set_stat_text_v314(body)
      if formatted then
       if force_inactive or inactive then
        out[#out+1]='#H'..formatted..'#W'
       else
        local col=is_elem and '#c(-8323328)' or '#c(-8323200)'
        out[#out+1]=col..formatted..'#W'
       end
      else
       in_set=false
       if force_inactive and not note_appended then
        out[#out+1]=note_line
        note_appended=true
       end
       out[#out+1]=ln
      end
     end
    else
     out[#out+1]=ln
    end
   end
  end
  if force_inactive and in_set and not note_appended then
   out[#out+1]=note_line
   note_appended=true
  end
  local res=out[1] or ''
  for i=2,#out do res=res..'\n'..out[i] end
  return res
 end

 local function normalize_equip_elements_v316(text)
  if type(text)~='string' then return text end
  if string.find(text,'攻击元素: ',1,true) then
   local raw_lines=split_lines_v311(text)
   for i=1,#raw_lines do
    local ln=raw_lines[i]
    if string.find(ln,'攻击元素:',1,true) then
     ln=replace_plain_v311(ln,'攻击元素: ','攻击元素:')
     ln=replace_plain_v311(ln,') +',')+')
     ln=replace_plain_v311(ln,') -',')-')
     raw_lines[i]=ln
    end
   end
   local res=raw_lines[1] or ''
   for i=2,#raw_lines do res=res..'\n'..raw_lines[i] end
   text=res
  end
  if string.find(text,')×',1,true) then
   text=replace_plain_v311(text,')×',')x')
  end
  if string.find(text,' (',1,true) then
   text=replace_plain_v311(text,'#c(-8323200) (+','#c(-8323200)(+')
   text=replace_plain_v311(text,'#c(-45824) (','#c(-45824)(')
   text=replace_plain_v311(text,'#c(-8323328) (+','#c(-8323328)(+')
  end
  return text
 end

 local function format_equip_affix_text_v329(clean)
  local s=rtrim_spaces_v311(clean)
  if #s==0 then return nil,false end
  local formatted,is_elem=format_set_stat_text_v314(s)
  if formatted then return formatted,is_elem end
  local num,rest=parse_signed_num_tail_v314(s)
  if num and rest and #rest>0 then
   local nv=tonumber(num)
   local sign=(nv and nv<0) and '' or '+'
   if string.sub(rest,1,1)=='%' and #rest>1 then
    return string.sub(rest,2)..':'..sign..num..'%',false
   end
   return rest..':'..sign..num,false
  end
  local lv_pfx='等级需求降低'
  if string.sub(s,1,#lv_pfx)==lv_pfx then
   local tail=string.sub(s,#lv_pfx+1)
   if #tail>0 and tonumber(tail)~=nil then
    return lv_pfx..':'..tail,false
   end
  end
  return nil,false
 end

 local function reformat_equip_affix_section_v329(text)
  if type(text)~='string' or not string.find(text,'#c(-5385052)',1,true) then return text end
  local raw_lines=split_lines_v311(text)
  local out={}
  local stop_affix=false
  local pfx='#c(-5385052)'
  local pfx_len=#pfx
  for li=1,#raw_lines do
   local ln=raw_lines[li]
   if not stop_affix then
    if string.find(ln,'镶嵌信息',1,true) or string.find(ln,'镶嵌属性',1,true)
     or string.find(ln,'套装信息',1,true) or string.find(ln,'附魔属性',1,true) then
     stop_affix=true
     out[#out+1]=ln
    elseif string.sub(ln,1,pfx_len)==pfx then
     local body=string.sub(ln,pfx_len+1)
     if string.sub(body,-2)=='#W' then body=string.sub(body,1,-3) end
     local formatted,is_elem=format_equip_affix_text_v329(body)
     if formatted then
      local col=is_elem and '#c(-8323328)' or '#c(-7558)'
      out[#out+1]=col..formatted..'#W'
     else
      out[#out+1]='#c(-7558)'..body..'#W'
     end
    else
     out[#out+1]=ln
    end
   else
    out[#out+1]=ln
   end
  end
  local res=out[1] or ''
  for i=2,#out do res=res..'\n'..out[i] end
  return res
 end

 local GEM_SPLIT_SLOT_KEY_V330={
  [5]='左手镯',
  [6]='右手镯',
  [7]='左戒指',
  [8]='右戒指',
  [401]='左手镯',
  [402]='右手镯',
  [403]='左戒指',
  [404]='右戒指',
 }
 local GEM_PART_CAT_V330={
  ['武器']='武器',
  ['头盔']='防具',
  ['衣服']='防具',
  ['鞋子']='防具',
  ['项链']='首饰',
  ['勋章']='首饰',
  ['饰品']='首饰',
  ['手镯']='首饰',
  ['戒指']='首饰',
  ['左手镯']='首饰',
  ['右手镯']='首饰',
  ['左戒指']='首饰',
  ['右戒指']='首饰',
 }
 local GEM_SPLIT_PAIRS_V330={
  {'手镯','左手镯','右手镯'},
  {'戒指','左戒指','右戒指'},
 }
 local gem_split_state_v330={
  orig_hero_gem=nil,
  wrapped_hero_gem=nil,
  orig_merc_gem=nil,
  wrapped_merc_gem=nil,
  migrated_guild_ref=nil,
  migrated_merc_ref=nil,
  need_tip_refresh=false,
 }

 local function migrate_gem_table_v330(gtbl)
  if type(gtbl)~='table' then return false end
  local changed=false
  for pi=1,#GEM_SPLIT_PAIRS_V330 do
   local pair=GEM_SPLIT_PAIRS_V330[pi]
   local old_k,left_k,right_k=pair[1],pair[2],pair[3]
   local old_t=gtbl[old_k]
   if type(gtbl[left_k])~='table' then
    local nt={0,0,0,0,0}
    if type(old_t)=='table' then
     for i=1,5 do
      local v=old_t[i]
      if v~=nil then nt[i]=v end
     end
    end
    gtbl[left_k]=nt
    changed=true
   end
   if type(gtbl[right_k])~='table' then
    gtbl[right_k]={0,0,0,0,0}
    changed=true
   end
   if old_t~=nil then
    gtbl[old_k]=nil
    changed=true
   end
  end
  return changed
 end

 local function ensure_gem_split_v330(data)
  if not is_laishi() then return false end
  if type(data)~='table' then
   local U=get_U()
   local jfn=type(U)=='table' and U.啾啾啵啵 or nil
   if type(jfn)=='function' or type(jfn)=='table' then
    local ok,got=pcall(jfn)
    if ok and type(got)=='table' then data=got end
   end
  end
  if type(data)~='table' then return false end
  local changed=false
  if type(data.行会)=='table' then
   if migrate_gem_table_v330(data.行会) then changed=true end
   gem_split_state_v330.migrated_guild_ref=data.行会
  end
  if type(data.佣兵行会)=='table' then
   if migrate_gem_table_v330(data.佣兵行会) then changed=true end
   gem_split_state_v330.migrated_merc_ref=data.佣兵行会
  end
  if changed then gem_split_state_v330.need_tip_refresh=true end
  return changed
 end

 local function get_ctrl_v330(name)
  local w=get_env_val(name)
  if w~=nil then return w end
  local ctrls=S.tbl_controls
  local entry=type(ctrls)=='table' and ctrls[name] or nil
  if type(entry)=='table' then
   if entry.tbl~=nil then return entry.tbl end
   return entry
  end
  return nil
 end

 local function recalc_gem_stats_v330(is_merc)
  if not is_laishi() then return false end
  local U=get_U()
  if type(U)~='table' then return false end
  local jfn=U.啾啾啵啵
  if type(jfn)~='function' and type(jfn)~='table' then return false end
  local ok_d,data=pcall(jfn)
  if not ok_d or type(data)~='table' or type(data.行会)~='table' then return false end
  ensure_gem_split_v330(data)
  local gtbl=is_merc and data.佣兵行会 or data.行会
  if type(gtbl)~='table' then return false end
  local rgtbl=unproxy(gtbl)
  if type(rgtbl)~='table' then return false end
  local bfn=U.暴食模块
  if type(bfn)~='function' and type(bfn)~='table' then return false end
  local ok_b,bs=pcall(bfn)
  if not ok_b or type(bs)~='table' then return false end
  local mult=1
  local zs=is_merc and data.佣兵专升 or data.专升
  if type(zs)=='table' and type(zs[1])=='number' then
   mult=mult+(zs[1]/6)
  end
  local stats={}
  for part_k,slots in pairs(rgtbl) do
   local cat=GEM_PART_CAT_V330[part_k]
   if cat and type(slots)=='table' then
    local cat_tbl=bs[cat]
    if type(cat_tbl)=='table' then
     for i=1,5 do
      local g=slots[i]
      if type(g)=='string' and g~='背包格子' then
       local entry=cat_tbl[g]
       if type(entry)=='table' and entry[1]~=nil and type(entry[3])=='number' then
        local sk=entry[1]
        stats[sk]=(stats[sk] or 0)+entry[3]*mult
       end
      end
     end
    end
   end
  end
  local hidden_name=is_merc and '物品格子416' or '物品格子332'
  local hidden=get_ctrl_v330(hidden_name)
  if hidden~=nil then
   pcall(function()
    local rfn=hidden.重置道具
    if type(rfn)=='function' or type(rfn)=='table' then
     rfn('背包格子',1,false,stats)
    end
   end)
  end
  return true
 end
 S.__gm_recalc_gem_stats_v330=recalc_gem_stats_v330

 local function open_split_gem_window_v330(sid,split_key)
  local U=get_U()
  if type(U)~='table' then return false,nil end
  local jfn=U.啾啾啵啵
  if type(jfn)~='function' and type(jfn)~='table' then return false,nil end
  local ok_d,data=pcall(jfn)
  if not ok_d or type(data)~='table' then return false,nil end
  local is_merc=(sid>=397 and sid<=409)
  if type(data.行会)~='table' then
   if is_merc then return true,true end
   return true,nil
  end
  ensure_gem_split_v330(data)
  local gtbl=is_merc and data.佣兵行会 or data.行会
  if type(gtbl)~='table' then
   if is_merc then return true,true end
   return true,nil
  end
  local gly=get_env_val('Gly独')
  local get_cell=type(gly)=='table' and gly.从ID取格子 or nil
  if type(get_cell)~='function' and type(get_cell)~='table' then return false,nil end
  local ok_c,cell=pcall(get_cell,sid)
  local item=ok_c and type(cell)=='table' and cell.道具 or nil
  if type(item)~='table' then
   if is_merc then return true,true end
   return true,nil
  end
  local slots=gtbl[split_key]
  if type(slots)~='table' then
   slots={0,0,0,0,0}
   gtbl[split_key]=slots
  end
  if is_merc then
   local wr=U.窗口相关
   if type(wr)=='table' and (type(wr.佣兵窗口)=='function' or type(wr.佣兵窗口)=='table') then
    pcall(wr.佣兵窗口,'宝石',true)
   end
   local lbl=get_ctrl_v330('佣兵宝石标签')
   if lbl~=nil then pcall(function() lbl.标题=split_key..'宝石镶嵌' end) end
  else
   local win=get_ctrl_v330('宝石窗口')
   if win~=nil then
    pcall(function()
     local ofn=win.打开
     if type(ofn)=='function' or type(ofn)=='table' then ofn() end
    end)
   end
   local lbl=get_ctrl_v330('宝石标签')
   if lbl~=nil then pcall(function() lbl.标题=split_key..'宝石镶嵌' end) end
  end
  local base_id=is_merc and 410 or 326
  for i=1,5 do
   local ok_g,gcell=pcall(get_cell,base_id+i)
   if ok_g and gcell~=nil then
    local val=slots[i]
    pcall(function()
     if val==nil or val==0 then
      gcell.禁止拖放=true
      local rfn=gcell.重置道具
      if type(rfn)=='function' or type(rfn)=='table' then
       rfn('背包格子',1,false,{显示名='宝石格子'})
      end
     elseif val==1 then
      gcell.禁止拖放=false
      local rfn=gcell.重置道具
      if type(rfn)=='function' or type(rfn)=='table' then
       rfn(nil)
      end
     else
      gcell.禁止拖放=false
      local rfn=gcell.重置道具
      if type(rfn)=='function' or type(rfn)=='table' then
       rfn(val,1,false)
      end
     end
    end)
   end
  end
  if is_merc then return true,true end
  return true,nil
 end

 local function inject_split_gem_section_v330(text,item,slot_id)
  if type(text)~='string' or type(item)~='table' then return text end
  local sid=tonumber(slot_id)
  local split_key=sid and GEM_SPLIT_SLOT_KEY_V330[sid] or nil
  if not split_key then return text end
  local U=get_U()
  if type(U)~='table' then return text end
  local jfn=U.啾啾啵啵
  if type(jfn)~='function' and type(jfn)~='table' then return text end
  local ok_d,data=pcall(jfn)
  if not ok_d or type(data)~='table' or type(data.行会)~='table' then return text end
  ensure_gem_split_v330(data)
  local is_merc=(sid>=397 and sid<=409)
  local gtbl=is_merc and data.佣兵行会 or data.行会
  local slots=type(gtbl)=='table' and gtbl[split_key] or nil
  local raw_lines=split_lines_v311(text)
  local clean_lines={}
  local skip_gem=false
  for li=1,#raw_lines do
   local ln=raw_lines[li]
   if string.find(ln,'镶嵌信息',1,true) or string.find(ln,'镶嵌属性',1,true) then
    skip_gem=true
   elseif skip_gem then
    if string.sub(ln,1,12)=='#c(-5385052)' or string.sub(ln,1,12)=='#c(-8323200)' then
     -- drop legacy shared gem stat line
    else
     skip_gem=false
     clean_lines[#clean_lines+1]=ln
    end
   else
    clean_lines[#clean_lines+1]=ln
   end
  end
  local gem_lines={}
  if type(slots)=='table' then
   local bfn=U.暴食模块
   if type(bfn)=='function' or type(bfn)=='table' then
    local ok_b,bs=pcall(bfn)
    local acc=ok_b and type(bs)=='table' and bs.首饰 or nil
    if type(acc)=='table' then
     for i=1,5 do
      local g=slots[i]
      if type(g)=='string' and g~='背包格子' then
       local entry=acc[g]
       if type(entry)=='table' then
        local desc=format_gem_stat_value_v312(entry[2],entry[3],':')
        if desc then
         gem_lines[#gem_lines+1]='#c(-8323200)'..desc..'#W'
        end
       end
      end
     end
    end
   end
  end
  if #gem_lines==0 then
   local res=clean_lines[1] or ''
   for i=2,#clean_lines do res=res..'\n'..clean_lines[i] end
   return res
  end
  local insert_idx=#clean_lines+1
  for li=1,#clean_lines do
   local ln=clean_lines[li]
   if string.find(ln,'套装信息',1,true) or string.find(ln,'附魔属性',1,true)
    or string.find(ln,'Shift+左键放入备用背包',1,true)
    or string.find(ln,'不可保存',1,true)
    or string.find(ln,'未解读',1,true) or string.find(ln,'未鉴定',1,true)
    or string.find(ln,'坐骑[R]键',1,true) then
    insert_idx=li
    break
   end
  end
  local out={}
  for i=1,#clean_lines+1 do
   if i==insert_idx then
    out[#out+1]='#f(宋_9_炭灰,#c(-22312)镶嵌属性#W)'
    for j=1,#gem_lines do out[#out+1]=gem_lines[j] end
   end
   if i<=#clean_lines then out[#out+1]=clean_lines[i] end
  end
  local res=out[1] or ''
  for i=2,#out do res=res..'\n'..out[i] end
  return res
 end

 local function sync_gem_split_v330(force_recalc)
  if not is_laishi() then return false end
  local U=get_U()
  if type(U)~='table' then return false end
  local wr=U.窗口相关
  if type(wr)=='table' then
   if type(wr.宝石属性)=='function' and wr.宝石属性~=gem_split_state_v330.wrapped_hero_gem then
    local orig_hg=wr.宝石属性
    local function wrapped_hg()
     if not is_laishi() then return orig_hg() end
     return recalc_gem_stats_v330(false)
    end
    gem_split_state_v330.orig_hero_gem=orig_hg
    gem_split_state_v330.wrapped_hero_gem=wrapped_hg
    wr.宝石属性=wrapped_hg
   end
   if type(wr.佣兵宝石)=='function' and wr.佣兵宝石~=gem_split_state_v330.wrapped_merc_gem then
    local orig_mg=wr.佣兵宝石
    local function wrapped_mg()
     if not is_laishi() then return orig_mg() end
     return recalc_gem_stats_v330(true)
    end
    gem_split_state_v330.orig_merc_gem=orig_mg
    gem_split_state_v330.wrapped_merc_gem=wrapped_mg
    wr.佣兵宝石=wrapped_mg
   end
  end
  local jfn=U.啾啾啵啵
  if type(jfn)=='function' or type(jfn)=='table' then
   local ok_d,data=pcall(jfn)
   if ok_d and type(data)=='table' then
    local need_mig=(type(data.行会)=='table' and data.行会~=gem_split_state_v330.migrated_guild_ref)
     or (type(data.佣兵行会)=='table' and data.佣兵行会~=gem_split_state_v330.migrated_merc_ref)
    if need_mig or force_recalc then
     ensure_gem_split_v330(data)
     if type(data.行会)=='table' then pcall(recalc_gem_stats_v330,false) end
     if type(data.佣兵行会)=='table' then pcall(recalc_gem_stats_v330,true) end
    end
   end
  end
  return true
 end
 S.__gm_sync_gem_split_v330=sync_gem_split_v330

 -- ========================================================================
 -- v1.339 Hero 3-Class Equipment Freedom + Hero/Merc Boundary Preserved (「来世续缘」 only)
 --   - Preserves original Hero <-> Mercenary (刺客) equipment boundary completely.
 --   - Defensively normalizes any 战士/法师/道士 equipment 职业要求 -> '不限'
 --     (all 560 non-刺客 templates in m12/4111 are already '不限').
 --   - Self-heals any save items touched by v1.338 in S.包裹物品组 back to match
 --     their clean template in S.游戏道具组 (restoring 刺客 职业要求 and clearing
 --     non-template 装备通用=0).
 -- ========================================================================
 local job_heal_state_v339={
  bag_ref=nil,
  healed=false,
 }
 S.__gm_job_heal_state_v339=job_heal_state_v339

 job_heal_state_v339.sync=function(force)
  if not is_laishi() then return false end
  local bag=S.包裹物品组
  if type(bag)~='table' then return false end
  if not force and job_heal_state_v339.healed and job_heal_state_v339.bag_ref==bag then
   return true
  end
  local items=S.游戏道具组
  local raw_items=type(items)=='table' and unproxy(items) or nil
  local raw_bag=unproxy(bag)
  for _,slot in pairs(raw_bag) do
   if type(slot)=='table' and type(slot.道具)=='table' then
    local raw=unproxy(slot.道具)
    if type(raw)=='table' and raw.分类=='装备' then
     local j=raw.职业要求
     if j=='战士' or j=='法师' or j=='道士' then
      raw.职业要求='不限'
     end
     if raw_items and type(raw.名称)=='string' then
      local entry=raw_items[raw.名称]
      if type(entry)=='table' then
       local tpl=rawget(entry,'数据')
       if type(tpl)~='table' then tpl=entry end
       tpl=unproxy(tpl)
       if type(tpl)=='table' then
        if tpl.职业要求=='刺客' and raw.职业要求~='刺客' then
         raw.职业要求='刺客'
        end
        local sub=raw.子类
        if sub=='武器' or sub=='衣服' or sub=='头盔' then
         local tex=type(tpl.附加)=='table' and unproxy(tpl.附加) or nil
         local rex=type(raw.附加)=='table' and unproxy(raw.附加) or nil
         if (type(tex)~='table' or tex.装备通用==nil) and type(rex)=='table' and rex.装备通用==0 then
          rex.装备通用=nil
         end
        end
       end
      end
     end
    end
   end
  end
  job_heal_state_v339.healed=true
  job_heal_state_v339.bag_ref=bag
  return true
 end
 S.__gm_sync_job_heal_v339=job_heal_state_v339.sync

 local SHARED_RANGED_NOTE_TEXT_V333='主角/佣兵（远程）通用'
 local SHARED_RANGED_NOTE_LINE_V333='#c(-7543041)主角/佣兵（远程）通用#W'

 local function is_hero_merc_shared_ranged_v333(item)
  if type(item)~='table' or item.分类~='装备' or item.子类~='武器' then return false end
  local job=item.职业要求
  if job==nil and type(item.名称)=='string' and type(S.游戏道具组)=='table' then
   local entry=S.游戏道具组[item.名称]
   if type(entry)=='table' then
    local d=type(entry.数据)=='table' and entry.数据 or entry
    d=type(d.__数据)=='table' and d.__数据 or d
    job=d.职业要求
   end
  end
  if job=='刺客' then return false end
  local ex=type(item.附加)=='table' and item.附加 or nil
  if type(ex)~='table' or ex.装备通用==nil then return false end
  local bind=ex.绑定技能
  return bind==nil or bind=='刺客普通攻击'
 end

 local function append_shared_weapon_note_v333(text,item)
  if type(text)~='string' or not is_hero_merc_shared_ranged_v333(item) then return text end
  if string.find(text,SHARED_RANGED_NOTE_TEXT_V333,1,true) then return text end
  local raw_lines=split_lines_v311(text)
  local insert_idx=#raw_lines+1
  for li=1,#raw_lines do
   local ln=raw_lines[li]
   if string.find(ln,'Shift+左键放入备用背包',1,true) or string.find(ln,'不可保存',1,true) then
    insert_idx=li
    break
   end
  end
  local out={}
  for i=1,#raw_lines+1 do
   if i==insert_idx then
    out[#out+1]=SHARED_RANGED_NOTE_LINE_V333
   end
   if i<=#raw_lines then out[#out+1]=raw_lines[i] end
  end
  local res=out[1] or ''
  for i=2,#out do res=res..'\n'..out[i] end
  return res
 end

 local ENCHANT_SLOT_PRIORITY_V337={
  ['坐骑']=1,
  ['勋章']=2,
  ['饰品']=3,
 }
 local dup_skip_slot_v337=nil

 local function is_duplicate_equipped_enchant_v337(slot_id,sub,sname)
  local sid=tonumber(slot_id)
  if not sid then return false end
  local my_prio=ENCHANT_SLOT_PRIORITY_V337[sub]
  if not my_prio or my_prio<=1 then return false end
  if type(sname)~='string' or #sname==0 then return false end
  local start_id,end_id
  if sid>=1 and sid<=13 then
   start_id,end_id=1,13
  elseif sid>=397 and sid<=409 then
   start_id,end_id=397,409
  else
   return false
  end
  local bag=type(S.包裹物品组)=='table' and S.包裹物品组 or nil
  local get_cell=nil
  if not bag then
   local gly=get_env_val('Gly独')
   local gc=type(gly)=='table' and gly.从ID取格子 or nil
   if type(gc)=='function' or type(gc)=='table' then get_cell=gc end
   if not get_cell then return false end
  end
  local qm=G_ROOT.Q_鼠标
  local held_id=(type(qm)=='table' and qm.被占用) and tonumber(qm.格子标识) or nil
  local skip_id=dup_skip_slot_v337
  for other_id=start_id,end_id do
   if other_id~=sid and other_id~=skip_id and other_id~=held_id then
    local oitem=nil
    if bag then
     local bslot=bag[other_id]
     if type(bslot)=='table' then oitem=bslot.道具 end
    else
     local ok_c,cell=pcall(get_cell,other_id)
     oitem=ok_c and type(cell)=='table' and cell.道具 or nil
    end
    if type(oitem)=='table' then
     local oprio=ENCHANT_SLOT_PRIORITY_V337[oitem.子类]
     if oprio~=nil and oprio<my_prio then
      local oex=oitem.附加
      if type(oex)=='table' and oex.套装属性==sname then
       return true
      end
     end
    end
   end
  end
  return false
 end

 local function format_equip_tooltip_v311(text,item,mode,slot_id)
  if type(text)~='string' or type(item)~='table' then return text end
  if string.find(text,'#md',1,true) or string.find(text,'#rt',1,true) or string.find(text,'(MAX)',1,true) then
   local tmpl=lookup_item_template_v311(item)
   text=apply_mir3_layout_v311(text,item,tmpl)
  end
  if item.分类=='装备' then
   text=normalize_equip_elements_v316(text)
   text=reformat_equip_affix_section_v329(text)
   text=inject_split_gem_section_v330(text,item,slot_id)
   if string.find(text,'镶嵌信息',1,true) then
    text=reformat_gem_section_v311(text)
   end
   if string.find(text,'套装信息',1,true) then
    local sid=tonumber(slot_id)
    local is_equipped=(sid~=nil and ((sid>=1 and sid<=13) or (sid>=397 and sid<=409)))
    local ex=item.附加
    local sname=type(ex)=='table' and ex.套装属性 or nil
    local sub=item.子类
    local allowed_slot=(sub=='坐骑' or sub=='勋章' or sub=='饰品')
    local invalid_slot=(type(sub)=='string' and #sub>0 and not allowed_slot)
    local dup_inactive=(not invalid_slot) and is_equipped and is_duplicate_equipped_enchant_v337(sid,sub,sname)
    local force_inactive=invalid_slot or dup_inactive
    local inactive_note=dup_inactive and '#R同名附魔不重复叠加#W' or '#R附魔仅在坐骑/勋章/印记生效#W'
    local force_active=(not force_inactive)
    text=reformat_equip_set_section_v314(text,force_active,force_inactive,sname,inactive_note)
   end
   text=append_shared_weapon_note_v333(text,item)
  elseif item.子类=='宝石' then
   text=append_gem_item_effects_v312(text,item)
  else
   local ex=item.附加
   if type(ex)=='table' and ex.套装属性~=nil then
    text=format_set_blueprint_tooltip_v314(text)
   end
  end
  return text
 end
 S.__gm_format_equip_tooltip_v311=format_equip_tooltip_v311

 local function sync_tooltip_v311()
  if not is_laishi() then return false end
  local U=get_U()
  local disp=type(U)=='table' and U.托管显示 or nil
  if type(disp)~='table' then return false end
  local cur=disp.道具
  if type(cur)~='function' then return false end
  if cur==tooltip_state_v311.wrapped_fn then return true end
  local orig=cur
  local function wrapped(item,mode,slot_id)
   local text,width=orig(item,mode,slot_id)
   if not is_laishi() then return text,width end
   if type(text)=='string' then
    local ok,res=pcall(format_equip_tooltip_v311,text,item,mode,slot_id)
    if ok and type(res)=='string' then text=res end
   end
   return text,width
  end
  tooltip_state_v311.orig_fn=orig
  tooltip_state_v311.wrapped_fn=wrapped
  disp.道具=wrapped
  return true
 end
 S.__gm_sync_tooltip_v311=sync_tooltip_v311

 -- ========================================================================
 -- v1.319 Set Blueprint Rules Overhaul (「来世续缘」 only)
 --   1. Blueprints can ONLY be dragged onto 武器 / 衣服 / 头盔 / 坐骑.
 --      Dragging onto other equipment slots shows a red prompt and is blocked.
 --   2. Every set in Ux雌.天竺葵家() requires only 1 piece to activate
 --      (original 2..6 counts are saved and restored if switched to 「前尘忆梦」).
 --   3. Whole-body limit: at most 1 set blueprint bonus can be active at a time
 --      (independently for Hero slots 1..13 -> 物品格子14 and Merc slots 397..409 -> 物品格子410).
 --      Priority: allowed slots (武器/衣服/头盔/坐骑) first, then legacy old-save
 --      slots (手镯/戒指/项链/鞋子/勋章/饰品) fallback -> at most 1 active total.
 --   4. Boss blueprint drop rate tuned to 5.50% baseline (11/200 under 11x rule).
 -- ========================================================================
 local BLUEPRINT_ALLOWED_SLOTS_V319={
  ['坐骑']=true,
  ['勋章']=true,
  ['饰品']=true,
 }
 local set_state_v319={
  orig_req={},
  req_applied=false,
  req_fn=nil,
  req_tbl=nil,
  wrapped_box=nil,
  wrapped_box_key=nil,
  orig_box=nil,
  wrapped_hero_set=nil,
  orig_hero_set=nil,
  wrapped_merc_set=nil,
  orig_merc_set=nil,
  initial_recalc_done=false,
  names_applied=false,
  names_bag_migrated=false,
  orig_tpl_names={},
  slot_ctrl_cache={},
  pending_enchant=nil,
  need_dup_tip_refresh=false,
 }
 S.__gm_set_state_v319=set_state_v319

 local function find_slot_ctrl_v322(slot_id)
  local sid=tonumber(slot_id)
  if not sid then return nil end
  local cached=set_state_v319.slot_ctrl_cache[sid]
  if type(cached)=='table' and type(cached.对象)=='table' and (cached.格子ID==nil or cached.格子ID==sid) then
   return cached
  end
  local ctrls=S.tbl_controls
  if type(ctrls)=='table' then
   local entry=ctrls['物品格子'..tostring(sid)]
   if type(entry)=='table' and type(entry.对象)=='table' and (entry.格子ID==nil or entry.格子ID==sid) then
    set_state_v319.slot_ctrl_cache[sid]=entry
    return entry
   end
  end
  local wins=S.界面_窗口_数组
  if type(wins)=='table' then
   for wi=1,#wins do
    local w=wins[wi]
    local cl=type(w)=='table' and w.控件组 or nil
    if type(cl)=='table' then
     for ci=1,#cl do
      local c=cl[ci]
      if type(c)=='table' and c.格子ID==sid and type(c.对象)=='table' then
       set_state_v319.slot_ctrl_cache[sid]=c
       return c
      end
     end
    end
   end
  end
  return nil
 end

 local function refresh_slot_tooltip_v322(slot_id,only_if_focused)
  local sid=tonumber(slot_id)
  if not sid then return false end
  local bag=type(S.包裹物品组)=='table' and S.包裹物品组 or nil
  if bag then
   local bslot=bag[sid]
   if type(bslot)~='table' or type(bslot.道具)~='table' then return false end
  end
  local ctrl=find_slot_ctrl_v322(sid)
  local obj=type(ctrl)=='table' and ctrl.对象 or nil
  if type(obj)~='table' or type(obj.更新道具属性)~='function' then return false end
  if only_if_focused and not obj.焦点 then return false end
  pcall(obj.更新道具属性,obj)
  return true
 end
 S.__gm_refresh_slot_tooltip_v322=refresh_slot_tooltip_v322

 local function sync_blueprint_names_v322(migrate_bag)
  local items=S.游戏道具组
  local cur_laishi=is_laishi()
  if type(items)=='table' then
   local raw_items=unproxy(items)
   if cur_laishi then
    for k,entry in pairs(raw_items) do
     if type(entry)=='table' then
      local dn=entry.显示名
      if type(dn)=='string' and string.find(dn,'图纸',1,true) then
       if set_state_v319.orig_tpl_names[k]==nil then
        set_state_v319.orig_tpl_names[k]=dn
       end
       entry.显示名=replace_plain_v311(dn,'图纸','附魔卷')
       local tip=entry.风格提示
       if type(tip)=='table' then
        tip.原始内容=nil
        tip.托管标识=0
       end
      end
      local sub=rawget(entry,'数据')
      if type(sub)=='table' then
       local sdn=sub.显示名
       if type(sdn)=='string' and string.find(sdn,'图纸',1,true) then
        if set_state_v319.orig_tpl_names[k]==nil then
         set_state_v319.orig_tpl_names[k]=sdn
        end
        sub.显示名=replace_plain_v311(sdn,'图纸','附魔卷')
       end
      end
     end
    end
    set_state_v319.names_applied=true
   elseif set_state_v319.names_applied then
    for k,orig_dn in pairs(set_state_v319.orig_tpl_names) do
     local entry=raw_items[k]
     if type(entry)=='table' then
      entry.显示名=orig_dn
      local tip=entry.风格提示
      if type(tip)=='table' then
       tip.原始内容=nil
       tip.托管标识=0
      end
      local sub=rawget(entry,'数据')
      if type(sub)=='table' then sub.显示名=orig_dn end
     end
    end
    set_state_v319.names_applied=false
    set_state_v319.names_bag_migrated=false
   end
  end
  if cur_laishi and (migrate_bag or not set_state_v319.names_bag_migrated) then
   local bag=S.包裹物品组
   if type(bag)=='table' then
    local raw_bag=unproxy(bag)
    for sid,slot in pairs(raw_bag) do
     if type(slot)=='table' then
      local it=slot.道具
      if type(it)=='table' then
       local dn=it.显示名
       if type(dn)=='string' and string.find(dn,'图纸',1,true) then
        it.显示名=replace_plain_v311(dn,'图纸','附魔卷')
        local tip=it.风格提示
        if type(tip)=='table' then
         tip.原始内容=nil
         tip.托管标识=0
        end
        refresh_slot_tooltip_v322(sid,false)
       end
      end
     end
    end
    set_state_v319.names_bag_migrated=true
   end
  end
  return true
 end
 S.__gm_sync_blueprint_names_v322=sync_blueprint_names_v322

 local function ensure_shelp_v321(wrapped_fn,orig_fn)
  if type(S.shelp)~='table' or type(wrapped_fn)~='function' then return end
  local wkey=set_state_v319.wrapped_box_key or tostring(wrapped_fn)
  if S.shelp[wkey]~=nil then return end
  local orig_sh=(type(orig_fn)=='function') and S.shelp[tostring(orig_fn)] or nil
  if type(orig_sh)=='table' then
   S.shelp[wkey]=orig_sh
  else
   S.shelp[wkey]={msg='【全局事件/物品格子】',fname='Main',sid=13}
  end
 end

 local function get_ctrl_v319(name)
  local w=get_env_val(name)
  if type(w)=='table' then return w end
  local ctrls=S.tbl_controls
  local entry=type(ctrls)=='table' and ctrls[name] or nil
  if type(entry)=='table' then
   if type(entry.tbl)=='table' then return entry.tbl end
   return entry
  end
  return nil
 end

 local function call_proxy1_v319(obj,method,a1)
  if type(obj)~='table' then return false end
  return pcall(function()
   local fn=obj[method]
   if type(fn)=='function' or type(fn)=='table' then
    return fn(a1)
   end
  end)
 end

 local function call_proxy3_v319(obj,method,a1,a2,a3)
  if type(obj)~='table' then return false end
  return pcall(function()
   local fn=obj[method]
   if type(fn)=='function' or type(fn)=='table' then
    return fn(a1,a2,a3)
   end
  end)
 end

 local function get_sets_table_v319()
  local U=get_U()
  if type(U)~='table' or (type(U.天竺葵家)~='function' and type(U.天竺葵家)~='table') then return nil end
  local ok,tbl=pcall(U.天竺葵家)
  if not ok or type(tbl)~='table' then return nil end
  return unproxy(tbl)
 end

 local function sync_set_requirements_v319()
  local U=get_U()
  local req_fn=type(U)=='table' and U.天竺葵家 or nil
  local tbl=get_sets_table_v319()
  if type(tbl)~='table' then return false end
  if is_laishi() then
   for name,cfg in pairs(tbl) do
    if type(cfg)=='table' then
     local rc=unproxy(cfg)
     if type(rc)=='table' and rc[2]~=nil then
      if set_state_v319.orig_req[name]==nil then
       set_state_v319.orig_req[name]=rc[2]
      end
      if rc[2]~=1 then rc[2]=1 end
     end
    end
   end
   set_state_v319.req_applied=true
   set_state_v319.req_fn=req_fn
   set_state_v319.req_tbl=tbl
  else
   if set_state_v319.req_applied then
    for name,orig in pairs(set_state_v319.orig_req) do
     local cfg=tbl[name]
     if type(cfg)=='table' then
      local rc=unproxy(cfg)
      if type(rc)=='table' then rc[2]=orig end
     end
    end
    set_state_v319.req_applied=false
    set_state_v319.req_fn=nil
    set_state_v319.req_tbl=nil
   end
  end
  return true
 end

 local function recalc_single_set_v319(is_merc,skip_slot,ev_type)
  local slot_name=is_merc and '物品格子410' or '物品格子14'
  local hidden=get_ctrl_v319(slot_name)
  if type(hidden)~='table' then return false end
  call_proxy3_v319(hidden,'重置道具','背包格子',1,false)
  local holder=hidden.道具
  if type(holder)~='table' then return true end
  local sets_tbl=get_sets_table_v319()
  if type(sets_tbl)~='table' then return true end
  local bag=type(S.包裹物品组)=='table' and S.包裹物品组 or nil
  local get_cell=nil
  if not bag then
   local gly=get_env_val('Gly独')
   local gc=type(gly)=='table' and gly.从ID取格子 or nil
   if type(gc)=='function' or type(gc)=='table' then get_cell=gc end
   if not get_cell then return true end
  end
  local start_id=is_merc and 397 or 1
  local end_id=is_merc and 409 or 13
  local hex=holder.附加
  local stats={}
  local triggered={}
  local function apply_set(sname,rcfg)
   if triggered[sname] then return false end
   triggered[sname]=true
   if type(hex)=='table' then
    hex[sname]=1
    hex[sname..'触发']=0
   end
   local src_stats=unproxy(rcfg[1])
   if type(src_stats)=='table' then
    for k,v in pairs(src_stats) do
     stats[k]=(stats[k] or 0)+v
    end
   end
   return true
  end
  -- v1.337: ONLY 武器 / 衣服 / 头盔 activate in strict priority order 武器 -> 衣服 -> 头盔
  -- (1 piece each, 1x per distinct scroll name; duplicates on lower-priority slots do not stack).
  -- Old-save enchants on all other slots (鞋子/坐骑/项链/手镯/戒指/勋章/饰品) do NOT take effect.
  local by_prio={{},{},{}}
  for id=start_id,end_id do
   if not (skip_slot==id and ev_type~=1) then
    local item=nil
    if bag then
     local bslot=bag[id]
     if type(bslot)=='table' then item=bslot.道具 end
    else
     local ok_c,cell=pcall(get_cell,id)
     item=ok_c and type(cell)=='table' and cell.道具 or nil
    end
    if type(item)=='table' then
     local prio=ENCHANT_SLOT_PRIORITY_V337[item.子类]
     if prio~=nil then
      local bucket=by_prio[prio]
      bucket[#bucket+1]=item
     end
    end
   end
  end
  for prio=1,3 do
   local bucket=by_prio[prio]
   for bi=1,#bucket do
    local item=bucket[bi]
    local ex=item.附加
    local sname=type(ex)=='table' and ex.套装属性 or nil
    if sname~=nil then
     local scfg=sets_tbl[sname]
     local rcfg=type(scfg)=='table' and unproxy(scfg) or nil
     if type(rcfg)=='table' and type(rcfg[1])=='table' then
      apply_set(sname,rcfg)
     end
    end
   end
  end
  -- Always call 更新道具属性 (even when stats is empty) so m48/22 triggers 绑定属性更新 -> Hero/Merc:属性更新()
  call_proxy1_v319(hidden,'更新道具属性',stats)
  return true
 end
 S.__gm_recalc_single_set_v319=recalc_single_set_v319

 set_state_v319.refresh_actor_enchant_slots=function(is_merc,exclude_slot,dup_skip)
  local start_id=is_merc and 397 or 1
  local end_id=is_merc and 409 or 13
  local bag=type(S.包裹物品组)=='table' and S.包裹物品组 or nil
  dup_skip_slot_v337=dup_skip
  pcall(function()
   for eq_id=start_id,end_id do
    if eq_id~=exclude_slot then
     local do_force=false
     if bag then
      local bslot=bag[eq_id]
      local it=type(bslot)=='table' and bslot.道具 or nil
      if type(it)=='table' and BLUEPRINT_ALLOWED_SLOTS_V319[it.子类]==true then
       local ex=it.附加
       if type(ex)=='table' and ex.套装属性~=nil then do_force=true end
      end
     end
     if do_force then
      refresh_slot_tooltip_v322(eq_id,false)
     else
      refresh_slot_tooltip_v322(eq_id,true)
     end
    end
   end
  end)
  dup_skip_slot_v337=nil
 end

 local function sync_set_system_v319(force_recalc)
  pcall(sync_set_requirements_v319)
  pcall(sync_blueprint_names_v322,force_recalc)
  local cur_laishi=is_laishi()
  local U=get_U()
  -- 1. Wrap Ux雌.窗口相关.套装属性 & 佣兵套装
  local wr=type(U)=='table' and U.窗口相关 or nil
  if type(wr)=='table' then
   if type(wr.套装属性)=='function' and wr.套装属性~=set_state_v319.wrapped_hero_set then
    local orig_h=wr.套装属性
    local function wrapped_h(skip_slot,ev_type)
     if not is_laishi() then return orig_h(skip_slot,ev_type) end
     return recalc_single_set_v319(false,skip_slot,ev_type)
    end
    set_state_v319.orig_hero_set=orig_h
    set_state_v319.wrapped_hero_set=wrapped_h
    wr.套装属性=wrapped_h
   end
   if type(wr.佣兵套装)=='function' and wr.佣兵套装~=set_state_v319.wrapped_merc_set then
    local orig_m=wr.佣兵套装
    local function wrapped_m(skip_slot,ev_type)
     if not is_laishi() then return orig_m(skip_slot,ev_type) end
     return recalc_single_set_v319(true,skip_slot,ev_type)
    end
    set_state_v319.orig_merc_set=orig_m
    set_state_v319.wrapped_merc_set=wrapped_m
    wr.佣兵套装=wrapped_m
   end
  end
  -- 2. Wrap S.tbl_qs.qs_item_box.Main to restrict blueprint dragging to 武器/衣服/头盔/坐骑
  --    CRITICAL (v1.321): MUST register wrapped_box in S.shelp[tostring(wrapped_box)] because
  --    m14/424 (S.fun) silently drops any callback missing from S.shelp!
  local qs=S.tbl_qs
  local box=type(qs)=='table' and qs.qs_item_box or nil
  if type(box)=='table' and type(box.Main)=='function' then
   if box.Main~=set_state_v319.wrapped_box then
    local orig_box=box.Main
    local function wrapped_box(a1,a2,a3,a4,a5)
     if is_laishi() and a1==3 then
      local sid=tonumber(a2)
      local split_key=sid and GEM_SPLIT_SLOT_KEY_V330[sid] or nil
      if split_key then
       local handled,ret_val=open_split_gem_window_v330(sid,split_key)
       if handled then return ret_val end
      end
     end
     if is_laishi() and a1==4 then
      local gly=get_env_val('Gly独')
      local mouse_id=type(gly)=='table' and tonumber(gly.鼠标道具) or nil
      local get_cell=type(gly)=='table' and gly.从ID取格子 or nil
      if mouse_id and mouse_id>0 and (type(get_cell)=='function' or type(get_cell)=='table') then
       local op_mode=0
       local cur_u=get_U()
       if type(cur_u)=='table' and (type(cur_u.胚子考虑)=='function' or type(cur_u.胚子考虑)=='table') then
        local ok_p,cfg=pcall(cur_u.胚子考虑)
        if ok_p and type(cfg)=='table' then op_mode=tonumber(cfg.装备操作) or 0 end
       end
       if op_mode<1 then
        local ok_t,tcell=pcall(get_cell,a2)
        local ok_s,scell=pcall(get_cell,mouse_id)
        local titem=ok_t and type(tcell)=='table' and tcell.道具 or nil
        local sitem=ok_s and type(scell)=='table' and scell.道具 or nil
        if type(titem)=='table' and titem.分类=='装备' and titem.子类~='符咒'
         and type(sitem)=='table' and sitem.分类~='装备' and sitem.名称~='精炼原石' then
         local sex=sitem.附加
         if type(sex)=='table' and sex.套装属性~=nil then
          if not BLUEPRINT_ALLOWED_SLOTS_V319[titem.子类] then
           if type(cur_u)=='table' and type(cur_u.托管显示)=='table'
            and (type(cur_u.托管显示.屏幕提示)=='function' or type(cur_u.托管显示.屏幕提示)=='table') then
            local L=get_env_val('L常量')
            local red=type(L)=='table' and L.颜色_红 or -65536
            pcall(cur_u.托管显示.屏幕提示,'附魔卷只能用于坐骑、勋章或印记',red)
           end
           return true
          end
          local sid=tonumber(a2)
          local bag_arr=type(S.包裹物品组)=='table' and S.包裹物品组 or nil
          local tmodel=(bag_arr and sid and type(bag_arr[sid])=='table' and type(bag_arr[sid].道具)=='table') and bag_arr[sid].道具 or titem
          local smodel=(bag_arr and type(bag_arr[mouse_id])=='table' and type(bag_arr[mouse_id].道具)=='table') and bag_arr[mouse_id].道具 or sitem
          local tex=tmodel.附加
          local old_enchant=type(tex)=='table' and tex.套装属性 or nil
          if type(old_enchant)=='string' and #old_enchant>0 then
           local qm=G_ROOT.Q_鼠标
           if type(qm)=='table' then
            if type(qm.物品来源)=='table' then qm.物品来源.拿起=false end
            qm.被占用=false
            qm.格子标识=0
           end
           local function show_red_msg_v337(msg)
            local u_now=get_U()
            if type(u_now)=='table' and type(u_now.托管显示)=='table'
             and (type(u_now.托管显示.屏幕提示)=='function' or type(u_now.托管显示.屏幕提示)=='table') then
             local L=get_env_val('L常量')
             local red=type(L)=='table' and L.颜色_红 or -65536
             pcall(u_now.托管显示.屏幕提示,msg,red)
            end
           end
           local dialog=G_ROOT.Q_提示框
           if type(dialog)=='table' and dialog.可视 then
            show_red_msg_v337('请先关闭当前提示窗口')
            return true
           end
           local show_ask=type(gly)=='table' and gly.询问 or nil
           local can_dialog=(type(show_ask)=='function') or (type(dialog)=='table' and type(dialog.提示)=='function')
           if not can_dialog then
            show_red_msg_v337('暂时无法打开覆盖确认窗口')
            return true
           end
           local cur_hero=(type(S.get)=='function') and S.get('hero') or S.hero
           local record={
            done=false,
            target_sid=sid,
            src_sid=mouse_id,
            snap_titem=unproxy(tmodel),
            snap_tname=tmodel.名称,
            snap_tsub=tmodel.子类,
            snap_old=old_enchant,
            snap_sitem=unproxy(smodel),
            snap_sname=smodel.名称,
            snap_new=sex.套装属性,
            snap_hero=cur_hero,
           }
           set_state_v319.pending_enchant=record
           local function confirm_overwrite_v337()
            if set_state_v319.pending_enchant~=record or record.done then return end
            record.done=true
            set_state_v319.pending_enchant=nil
            if not is_laishi() then return end
            local now_hero=(type(S.get)=='function') and S.get('hero') or S.hero
            if now_hero~=record.snap_hero then return end
            local now_gly=get_env_val('Gly独')
            local now_get_cell=type(now_gly)=='table' and now_gly.从ID取格子 or get_cell
            local ok_ct,ctcell=pcall(now_get_cell,record.target_sid)
            local ok_cs,cscell=pcall(now_get_cell,record.src_sid)
            local now_bag=type(S.包裹物品组)=='table' and S.包裹物品组 or nil
            local cur_tm=(now_bag and record.target_sid and type(now_bag[record.target_sid])=='table' and type(now_bag[record.target_sid].道具)=='table') and now_bag[record.target_sid].道具 or (ok_ct and type(ctcell)=='table' and ctcell.道具 or nil)
            local cur_sm=(now_bag and type(now_bag[record.src_sid])=='table' and type(now_bag[record.src_sid].道具)=='table') and now_bag[record.src_sid].道具 or (ok_cs and type(cscell)=='table' and cscell.道具 or nil)
            local cur_tex=type(cur_tm)=='table' and cur_tm.附加 or nil
            local cur_sex=type(cur_sm)=='table' and cur_sm.附加 or nil
            if type(cur_tm)~='table' or type(cur_sm)~='table'
             or unproxy(cur_tm)~=record.snap_titem or cur_tm.名称~=record.snap_tname or cur_tm.子类~=record.snap_tsub
             or type(cur_tex)~='table' or cur_tex.套装属性~=record.snap_old
             or unproxy(cur_sm)~=record.snap_sitem or cur_sm.名称~=record.snap_sname
             or type(cur_sex)~='table' or cur_sex.套装属性~=record.snap_new then
             show_red_msg_v337('装备或附魔卷位置已变化，请重新操作')
             return
            end
            cur_tex.套装属性=record.snap_new
            local tip_tm=cur_tm.风格提示
            if type(tip_tm)=='table' then
             tip_tm.原始内容=nil
             tip_tm.托管标识=0
            end
            local ui_ti=ok_ct and type(ctcell)=='table' and ctcell.道具 or nil
            if type(ui_ti)=='table' and unproxy(ui_ti)~=unproxy(cur_tm) then
             if type(ui_ti.附加)=='table' then ui_ti.附加.套装属性=record.snap_new end
             if type(ui_ti.风格提示)=='table' then
              ui_ti.风格提示.原始内容=nil
              ui_ti.风格提示.托管标识=0
             end
            end
            local consumed=false
            if ok_cs and type(cscell)=='table' then
             local reset_fn=cscell.重置道具
             if type(reset_fn)=='function' or type(reset_fn)=='table' then
              consumed=call_proxy1_v319(cscell,'重置道具',nil)
             else
              cscell.道具=nil
              consumed=true
             end
            end
            if not consumed and now_bag and type(now_bag[record.src_sid])=='table' then
             now_bag[record.src_sid].道具=nil
            end
            if record.target_sid then
             local now_u=get_U()
             local now_wr=type(now_u)=='table' and now_u.窗口相关 or nil
             if record.target_sid>=1 and record.target_sid<=13 then
              pcall(recalc_single_set_v319,false,nil,nil)
              if type(now_wr)=='table' and type(now_wr.元素图标)=='function' then
               pcall(now_wr.元素图标)
              end
              set_state_v319.refresh_actor_enchant_slots(false,record.target_sid,nil)
             elseif record.target_sid>=397 and record.target_sid<=409 then
              pcall(recalc_single_set_v319,true,nil,nil)
              if type(now_wr)=='table' and type(now_wr.佣兵窗口)=='function' then
               pcall(now_wr.佣兵窗口,'宝石',false)
              end
              set_state_v319.refresh_actor_enchant_slots(true,record.target_sid,nil)
             end
             refresh_slot_tooltip_v322(record.target_sid,false)
            end
           end
           local function cancel_overwrite_v337()
            if set_state_v319.pending_enchant==record then
             record.done=true
             set_state_v319.pending_enchant=nil
            end
           end
           local clean_old=strip_tags_v311(old_enchant)
           if #clean_old==0 then clean_old=old_enchant end
           local prompt_text='该装备已有【'..clean_old..'】的附魔。\n确认是否覆盖？'
           if type(show_ask)=='function' then
            pcall(show_ask,prompt_text,confirm_overwrite_v337,cancel_overwrite_v337)
           else
            pcall(dialog.提示,dialog,'确定取消',prompt_text,-1,confirm_overwrite_v337,cancel_overwrite_v337)
           end
           return true
          end
          local r1=orig_box(a1,a2,a3,a4,a5)
          if sid then
           local cur_wr=type(cur_u)=='table' and cur_u.窗口相关 or nil
           if sid>=1 and sid<=13 then
            pcall(recalc_single_set_v319,false,nil,nil)
            if type(cur_wr)=='table' and type(cur_wr.元素图标)=='function' then
             pcall(cur_wr.元素图标)
            end
            set_state_v319.refresh_actor_enchant_slots(false,sid,nil)
           elseif sid>=397 and sid<=409 then
            pcall(recalc_single_set_v319,true,nil,nil)
            if type(cur_wr)=='table' and type(cur_wr.佣兵窗口)=='function' then
             pcall(cur_wr.佣兵窗口,'宝石',false)
            end
            set_state_v319.refresh_actor_enchant_slots(true,sid,nil)
           end
           refresh_slot_tooltip_v322(sid,false)
          end
          return r1
         end
        end
       end
      end
     end
     if is_laishi() and (a1==1 or a1==2) then
      local r1=orig_box(a1,a2,a3,a4,a5)
      if not S.__gm_loading_save_v299 then
       local sid=tonumber(a2)
       if sid then
        if a1==1 then
         refresh_slot_tooltip_v322(sid,false)
        end
        if sid>=1 and sid<=13 then
         set_state_v319.refresh_actor_enchant_slots(false,sid,a1==2 and sid or nil)
        elseif sid>=397 and sid<=409 then
         set_state_v319.refresh_actor_enchant_slots(true,sid,a1==2 and sid or nil)
        elseif sid>=327 and sid<=331 then
         for eq_id=1,13 do
          refresh_slot_tooltip_v322(eq_id,false)
         end
        elseif sid>=411 and sid<=415 then
         for eq_id=397,409 do
          refresh_slot_tooltip_v322(eq_id,false)
         end
        end
       end
      end
      return r1
     end
     return orig_box(a1,a2,a3,a4,a5)
    end
    set_state_v319.orig_box=orig_box
    set_state_v319.wrapped_box=wrapped_box
    set_state_v319.wrapped_box_key=tostring(wrapped_box)
    ensure_shelp_v321(wrapped_box,orig_box)
    box.Main=wrapped_box
   else
    ensure_shelp_v321(set_state_v319.wrapped_box,set_state_v319.orig_box)
   end
  end
  -- 3. Recalculate active sets for old saves once hidden slots exist
  if cur_laishi and (force_recalc or not set_state_v319.initial_recalc_done) then
   if get_ctrl_v319('物品格子14')~=nil then
    pcall(recalc_single_set_v319,false,nil,nil)
    if get_ctrl_v319('物品格子410')~=nil then
     pcall(recalc_single_set_v319,true,nil,nil)
    end
    set_state_v319.initial_recalc_done=true
   end
  elseif not cur_laishi then
   set_state_v319.initial_recalc_done=false
  end
  return true
 end
 S.__gm_sync_set_system_v319=sync_set_system_v319

 S.__gm_load_state_v299=function(loading,run_migrate)
  S.__gm_loading_save_v299=loading==true
  if loading==true then
   set_state_v319.pending_enchant=nil
   set_state_v319.need_dup_tip_refresh=true
  end
  if type(S.__gm_wal_on_load_state_v343)=='function' then
   pcall(S.__gm_wal_on_load_state_v343,loading==true)
  end
  pcall(sync_boss_blueprint_drops_v309)
  pcall(job_heal_state_v339.sync,not loading)
  pcall(sync_tooltip_v311)
  pcall(sync_set_system_v319,not loading)
  if not loading and run_migrate then
   pcall(migrate_mounts_once)
  end
 end

 -- ========================================================================
 -- Auto-pickup 3-mode toggle button (Window 539, left of 【仓库】)
 -- Mode 0: OFF (stone grey)
 -- Mode 1: Normal auto-pickup (emerald green, white equip auto-sell only)
 -- Mode 2: Auto-pickup + smart bulk sell (royal blue, sells equip & skill
 --         books like 一键出售, keeping 7-affix rare equip, Lv4/5 skill
 --         books, and protected/quest/non-sellable items)
 -- Check interval: 0.5s (500ms)
 -- ========================================================================
 local CHECK_INTERVAL_MS=500
 local COL_OFF_TEXT=-4210753       -- 0xFFBFBFBF light grey
 local COL_MODE1_TEXT=-11739014    -- 0xFF4CE07A vivid emerald green
 local COL_MODE2_TEXT=-8204545     -- 0xFF82CEFF bright luminous blue
 local COL_SKIN_OFF=-5723992       -- 0xFFA8A8A8 neutral stone OFF
 local COL_SKIN_OFF_HOVER=-4671304 -- 0xFFB8B8B8
 local COL_DOT_OFF=-8355712        -- 0xFF808080 dim grey dot
 local COL_SKIN_M1=-9910150        -- 0xFF68C97A emerald green Mode 1
 local COL_SKIN_M1_HOVER=-8658802  -- 0xFF7BE08E
 local COL_DOT_M1=-13369549        -- 0xFF33FF33 bright green dot
 local COL_SKIN_M2=-11365633       -- 0xFF5292FF royal blue Mode 2
 local COL_SKIN_M2_HOVER=-9721601  -- 0xFF6BA8FF
 local COL_DOT_M2=-13392385        -- 0xFF33A6FF bright sapphire dot

 local TIP_TEXT=
  '#c('..tostring(COL_MODE1_TEXT)..')【普通自动拾取】\n'..
  '#c('..tostring(COL_MODE2_TEXT)..')【自动拾取+自动出售】可售装备、技能书与普通怪材料，保留重要稀有物品'

 G_ROOT.__gm_auto_pickup_mode_v300=0
 G_ROOT.__gm_auto_pickup_on_v299=false
 local auto_state={
  active=false,
  last_ms=nil,
  last_map=nil,
  full_notified=false,
  btn_installed=false,
 }
 local pickup_stats={
  prechecks=0,
  precheck_hits=0,
  precheck_empty=0,
  precheck_items_inspected=0,
  full_runs=0,
  manual_runs=0,
  suppressed_full_msgs=0,
 }
 S.__gm_autopickup_stats_v299=pickup_stats
 S.__gm_autopickup_state_v299=auto_state

 local function get_auto_mode()
  local m=G_ROOT.__gm_auto_pickup_mode_v300
  if m==1 or m==2 then return m end
  return 0
 end
 S.__gm_get_auto_pickup_mode_v300=get_auto_mode

 local function now_ms()
  local eng=G_ROOT.引擎
  if not (eng and type(eng.取运行时间)=='function') then return nil end
  local s=tonumber(eng:取运行时间())
  if type(s)~='number' or s~=s then return nil end
  return s*1000
 end

 local function set_auto_mode(mode,silent)
  local m=tonumber(mode) or 0
  if m~=1 and m~=2 then m=0 end
  G_ROOT.__gm_auto_pickup_mode_v300=m
  G_ROOT.__gm_auto_pickup_on_v299=(m>0)
  auto_state.full_notified=false
  auto_state.last_ms=nil
  if not silent then
   local U=get_U()
   if U and U.托管显示 and U.托管显示.屏幕提示 then
    local msg,col
    if m==1 then
     msg='自动拾取已开启（普通模式）'
     col=COL_MODE1_TEXT
    elseif m==2 then
     msg='自动拾取已开启（自动出售模式）'
     col=COL_MODE2_TEXT
    else
     msg='自动拾取已关闭'
     col=COL_OFF_TEXT
    end
    U.托管显示.屏幕提示(msg,col)
   end
  end
  return m
 end
 S.__gm_set_auto_pickup_mode_v300=set_auto_mode

 local function set_auto_pickup(enabled,silent)
  if type(enabled)=='number' then
   return set_auto_mode(enabled,silent)
  end
  return set_auto_mode(enabled==true and 1 or 0,silent)
 end
 S.__gm_set_auto_pickup_v299=set_auto_pickup

 local function show_autopickup_tip()
  if not is_laishi() then return end
  local ox,oy=-1.05,0.08
  local E=G_ROOT.Ae冻集
  local mp=type(E)=='table' and E.鼠标_屏幕坐标
  if type(mp)=='table' then
   local mx,my=tonumber(mp.x),tonumber(mp.y)
   local sh=tonumber(E.屏幕高度) or 600
   if mx and mx<280 then ox=16 end
   if my and my>(sh-120) then oy=-10 end
  end
  local fn=S.气泡提示
  if type(fn)=='function' then
   fn(TIP_TEXT,0,235,ox,oy,false,0,0,0,nil,-1)
   return
  end
  local gly=G_ROOT.Gly独
  if type(gly)=='table' and type(gly.鼠标气泡)=='function' then
   gly.鼠标气泡(TIP_TEXT,0,235,ox,oy,0,nil,-1)
  end
 end
 S.__gm_autopickup_tip_v300=show_autopickup_tip

 local function install_autopickup_btn()
  if not is_laishi() then return false end
  if type(S.取窗口对象)~='function' then return false end
  local win=S.取窗口对象(539)
  if type(win)~='table' or type(win.控件组)~='table' then return false end
  local name='自动拾取按钮_v299'
  for i=1,#win.控件组 do
   local c=win.控件组[i]
   if c and c.名称==name then
    auto_state.btn_installed=true
    return true
   end
  end
  if type(G_ROOT.__Res)~='function' or type(G_ROOT.Q__)~='table' then return false end
  local font=G_ROOT.__Res(2,'400132927.img')
  local image=G_ROOT.__Res(1,'-1657209002.img',0)
  if not (font and image) then return false end
  local text='自动拾取'
  local tw,th=font.取宽度(text,0),font.取高度(text,0)
  local height=math.floor(17*1.3+0.5) -- 22, identical to 【仓库】
  local wh_w=math.floor(math.floor(math.max(42,math.ceil(font.取宽度('仓库'))+16)*1.3+0.5)*0.8+0.5)
  local wh_x=235-5-wh_w-6 -- 180
  local gap=4
  local width=math.min(68,math.max(58,math.ceil(tw)+18))
  local bx=wh_x-gap-width
  if bx<108 then
   bx=108
   width=wh_x-gap-bx
  end
  local by=15+(26-height)/2+3 -- 20, aligned with 【仓库】
  local function on_toggle_click()
   if not is_laishi() then return end
   local U=get_U()
   if U and U.游戏音效 and U.游戏音效.按键音效1 and U.游戏音效.按键音效1.播放 then
    U.游戏音效.按键音效1.播放()
   end
   local next_mode=(get_auto_mode()+1)%3
   set_auto_mode(next_mode,false)
  end
  local function on_hover_tip()
   show_autopickup_tip()
  end
  local function factory()
   local self={id=name}
   return {
    getself=function() return self end,
    Main=function() return on_toggle_click() end,
    鼠标焦点=function() return on_hover_tip() end,
   }
  end
  win:增加控件(10,name,bx,by,0,width,height,'',image,
   '[控件]\n按下效果=0\n按钮类型=1\n像素检测=假\n透明色=0\n',{factory})
  local control=win.控件组[#win.控件组]
  local object=control and control.对象
  if type(object)~='table' then return false end
  local original=object.显示
  local destroy=object.销毁
  local left=G_ROOT.Q__.创建精灵(image,0,0,6,17)
  local middle=G_ROOT.Q__.创建精灵(image,6,0,1,17)
  local right=G_ROOT.Q__.创建精灵(image,28,0,6,17)
  local dot_bg=G_ROOT.Q__.创建精灵(0,0,0,1,1)
  local dot_fg=G_ROOT.Q__.创建精灵(0,0,0,1,1)
  local layout=font.解析(text,0,0)
  object.销毁=function()
   left.销毁(); middle.销毁(); right.销毁()
   dot_bg.销毁(); dot_fg.销毁()
   if type(destroy)=='function' then destroy() end
  end
  object.显示=function(x,y,sx,sy,angle,color,alpha)
   if not is_laishi() then return end
   if type(original)=='function' then original(x,y,sx,sy,angle,0,0) end
   sx=sx or 1; sy=sy or 1
   local mode=get_auto_mode()
   local hovered=type(object.是否有焦点)=='function' and object.是否有焦点()
   local eng=G_ROOT.引擎
   local L=G_ROOT.L常量
   local pressed=hovered and eng and L and eng:取按键事件(L.键_鼠标左)
   if pressed then y=y+sy end
   local shade,dot_col,text_col
   if mode==1 then
    shade=(hovered and not pressed) and COL_SKIN_M1_HOVER or COL_SKIN_M1
    dot_col=COL_DOT_M1
    text_col=color or -1
   elseif mode==2 then
    shade=(hovered and not pressed) and COL_SKIN_M2_HOVER or COL_SKIN_M2
    dot_col=COL_DOT_M2
    text_col=color or -1
   else
    shade=(hovered and not pressed) and COL_SKIN_OFF_HOVER or COL_SKIN_OFF
    dot_col=COL_DOT_OFF
    text_col=COL_OFF_TEXT
   end
   local a_byte=math.floor(255*(alpha or 1))
   local skin=type(G_ROOT.SETA)=='function' and G_ROOT.SETA(shade,a_byte) or shade
   left.置颜色(skin); middle.置颜色(skin); right.置颜色(skin)
   for row=1,3 do
    local sourceY,sourceH,dy,targetH=0,3,0,3
    if row==2 then sourceY=3; sourceH=11; dy=3; targetH=height-6 end
    if row==3 then sourceY=14; sourceH=3; dy=height-3; targetH=3 end
    left.置显示区域(0,sourceY,6,sourceH)
    middle.置显示区域(6,sourceY,1,sourceH)
    right.置显示区域(28,sourceY,6,sourceH)
    left.显示_高级(x,y+dy*sy,angle or 0,sx,sy*targetH/sourceH)
    middle.显示_高级(x+6*sx,y+dy*sy,angle or 0,(width-12)*sx,sy*targetH/sourceH)
    right.显示_高级(x+(width-6)*sx,y+dy*sy,angle or 0,sx,sy*targetH/sourceH)
   end
   -- Status indicator dot on the left inside the button
   local dot_x=x+5*sx
   local dot_y=y+(height-6)*sy/2
   dot_bg.置颜色(type(G_ROOT.SETA)=='function' and G_ROOT.SETA(-14671840,a_byte) or -14671840)
   dot_bg.显示_高级(dot_x,dot_y,angle or 0,6*sx,6*sy)
   dot_fg.置颜色(type(G_ROOT.SETA)=='function' and G_ROOT.SETA(dot_col,a_byte) or dot_col)
   dot_fg.显示_高级(dot_x+sx,dot_y+sy,angle or 0,4*sx,4*sy)
   local text_x=x+12*sx+(width-14-tw)*sx/2
   local text_y=y+(height-th)*sy/2-sy
   font.显示配置(layout,text_x,text_y,text_col,-15724528)
  end
  auto_state.btn_installed=true
  return true
 end
 S.__gm_install_autopickup_btn_v299=install_autopickup_btn

 -- ========================================================================
 -- v1.307 Remote 【仓库】 button upgrade (Window 539, 「来世续缘」 only)
 --   Click 1 (both closed): open 普通仓库 (仓库窗口) -> subtle warm amber tint
 --   Click 2 (普通仓库 open): close 普通仓库; if 行会仓库 activated (行会 ~= nil),
 --                            open 行会仓库 -> subtle cool teal-blue tint;
 --                            otherwise stay closed -> default neutral grey
 --   Click 3 (行会仓库 open): close 行会仓库 -> default neutral grey
 --   External close (X / ESC / NPC): immediately restores default neutral grey
 -- ========================================================================
 local COL_WH_OFF=-5723992          -- 0xFFA8A8A8 original default stone grey
 local COL_WH_OFF_HOVER=-4671304    -- 0xFFB8B8B8 original hover grey
 local COL_WH_NORM=-3886976         -- 0xFFC4B080 subtle warm amber (normal warehouse)
 local COL_WH_NORM_HOVER=-2834288   -- 0xFFD4C090 warm amber hover
 local COL_WH_GUILD=-8210232        -- 0xFF82B8C8 subtle cool teal-blue (guild warehouse)
 local COL_WH_GUILD_HOVER=-7026472  -- 0xFF94C8D8 cool teal-blue hover

 local wh_state={
  btn_installed=false,
  old_hidden=false,
  last_laishi=nil,
  opened_kind=nil, -- nil | 'normal' | 'guild'
  last_shade=COL_WH_OFF,
 }
 S.__gm_wh_state_v307=wh_state

 local function is_guild_warehouse_active(U)
  if type(U)~='table' or (type(U.啾啾啵啵)~='function' and type(U.啾啾啵啵)~='table') then return false end
  local ok,hero_data=pcall(U.啾啾啵啵)
  if not ok or type(hero_data)~='table' then return false end
  return type(hero_data.行会)=='table'
 end
 S.__gm_is_guild_wh_active_v307=is_guild_warehouse_active

 local function get_wh_win(name)
  local w=get_env_val(name)
  if type(w)=='table' then return w end
  local ctrls=S.tbl_controls
  local entry=type(ctrls)=='table' and ctrls[name] or nil
  if type(entry)=='table' then
   if type(entry.tbl)=='table' then return entry.tbl end
   return entry
  end
  return nil
 end

 local function call_proxy_method(obj,method)
  if type(obj)~='table' then return false end
  return pcall(function()
   local fn=obj[method]
   if type(fn)=='function' or type(fn)=='table' then
    return fn()
   end
  end)
 end

 local function get_wh_active_kind()
  local kind=wh_state.opened_kind
  if kind=='normal' then
   local nw=get_wh_win('仓库窗口')
   if type(nw)=='table' and nw.可视==true then return 'normal' end
   wh_state.opened_kind=nil
   return nil
  elseif kind=='guild' then
   local gw=get_wh_win('行会仓库')
   if type(gw)=='table' and gw.可视==true then return 'guild' end
   wh_state.opened_kind=nil
   return nil
  end
  return nil
 end
 S.__gm_get_wh_active_kind_v307=get_wh_active_kind

 local function on_wh_btn_click()
  if not is_laishi() then return end
  local U=get_U()
  if U and U.游戏音效 and U.游戏音效.按键音效1 then
   call_proxy_method(U.游戏音效.按键音效1,'播放')
  end
  local norm_win=get_wh_win('仓库窗口')
  local guild_win=get_wh_win('行会仓库')
  local norm_open=(type(norm_win)=='table' and norm_win.可视==true)
  local guild_open=(type(guild_win)=='table' and guild_win.可视==true)
  if guild_open then
   call_proxy_method(guild_win,'关闭')
   if norm_open then call_proxy_method(norm_win,'关闭') end
   wh_state.opened_kind=nil
  elseif norm_open then
   call_proxy_method(norm_win,'关闭')
   if is_guild_warehouse_active(U) and type(guild_win)=='table' then
    call_proxy_method(guild_win,'打开')
    if guild_win.可视==true then
     wh_state.opened_kind='guild'
    else
     wh_state.opened_kind=nil
    end
   else
    wh_state.opened_kind=nil
   end
  else
   if type(norm_win)=='table' then
    call_proxy_method(norm_win,'打开')
    if norm_win.可视==true then
     wh_state.opened_kind='normal'
    else
     wh_state.opened_kind=nil
    end
   end
  end
 end
 S.__gm_wh_btn_click_v307=on_wh_btn_click

 local function sync_warehouse_btn_v307()
  if type(S.取窗口对象)~='function' then return false end
  local win=S.取窗口对象(539)
  if type(win)~='table' or type(win.控件组)~='table' then return false end
  local cur_laishi=is_laishi()
  local old_ctrl,new_ctrl=nil,nil
  local new_name='远程仓库按钮_v307'
  for i=1,#win.控件组 do
   local c=win.控件组[i]
   if type(c)=='table' then
    if c.名称=='远程仓库按钮' then old_ctrl=c
    elseif c.名称==new_name then new_ctrl=c end
   end
  end
  if not cur_laishi then
   if old_ctrl then
    old_ctrl.可视=true
    if type(old_ctrl.对象)=='table' and type(old_ctrl.对象.禁用按钮)=='function' then
     pcall(old_ctrl.对象.禁用按钮,false)
    end
    wh_state.old_hidden=false
   end
   if new_ctrl then
    new_ctrl.可视=false
    if type(new_ctrl.对象)=='table' and type(new_ctrl.对象.禁用按钮)=='function' then
     pcall(new_ctrl.对象.禁用按钮,true)
    end
   end
   wh_state.opened_kind=nil
   wh_state.last_laishi=false
   return true
  end
  if not new_ctrl then
   if type(G_ROOT.__Res)~='function' or type(G_ROOT.Q__)~='table' then return false end
   local font=G_ROOT.__Res(2,'400132927.img')
   local image=G_ROOT.__Res(1,'-1657209002.img',0)
   if not (font and image) then return false end
   local text='仓库'
   local width=(old_ctrl and old_ctrl.w) or math.floor(math.floor(math.max(42,math.ceil(font.取宽度(text))+16)*1.3+0.5)*0.8+0.5)
   local height=(old_ctrl and old_ctrl.h) or math.floor(17*1.3+0.5)
   local bx=(old_ctrl and old_ctrl.x) or (235-5-width-6)
   local by=(old_ctrl and old_ctrl.y) or (15+(26-height)/2+3)
   local function factory()
    local self={id=new_name}
    return {
     getself=function() return self end,
     Main=function() return on_wh_btn_click() end,
     鼠标焦点=function() end,
    }
   end
   win:增加控件(10,new_name,bx,by,0,width,height,'',image,
    '[控件]\n按下效果=0\n按钮类型=1\n像素检测=假\n透明色=0\n',{factory})
   new_ctrl=win.控件组[#win.控件组]
   local object=new_ctrl and new_ctrl.对象
   if type(object)~='table' then return false end
   local original=object.显示
   local destroy=object.销毁
   local left=G_ROOT.Q__.创建精灵(image,0,0,6,17)
   local middle=G_ROOT.Q__.创建精灵(image,6,0,1,17)
   local right=G_ROOT.Q__.创建精灵(image,28,0,6,17)
   local tw,th=font.取宽度(text,0),font.取高度(text,0)
   local layout=font.解析(text,0,0)
   object.销毁=function()
    left.销毁(); middle.销毁(); right.销毁()
    if type(destroy)=='function' then destroy() end
   end
   object.显示=function(x,y,sx,sy,angle,color,alpha)
    if not is_laishi() then return end
    if type(original)=='function' then original(x,y,sx,sy,angle,0,0) end
    sx=sx or 1; sy=sy or 1
    local hovered=type(object.是否有焦点)=='function' and object.是否有焦点()
    local eng=G_ROOT.引擎
    local L=G_ROOT.L常量
    local pressed=hovered and eng and L and eng:取按键事件(L.键_鼠标左)
    if pressed then y=y+sy end
    local kind=get_wh_active_kind()
    local shade
    if kind=='normal' then
     shade=(hovered and not pressed) and COL_WH_NORM_HOVER or COL_WH_NORM
    elseif kind=='guild' then
     shade=(hovered and not pressed) and COL_WH_GUILD_HOVER or COL_WH_GUILD
    else
     shade=(hovered and not pressed) and COL_WH_OFF_HOVER or COL_WH_OFF
    end
    wh_state.last_shade=shade
    local a_byte=math.floor(255*(alpha or 1))
    local skin=type(G_ROOT.SETA)=='function' and G_ROOT.SETA(shade,a_byte) or shade
    left.置颜色(skin); middle.置颜色(skin); right.置颜色(skin)
    for row=1,3 do
     local sourceY,sourceH,dy,targetH=0,3,0,3
     if row==2 then sourceY=3; sourceH=11; dy=3; targetH=height-6 end
     if row==3 then sourceY=14; sourceH=3; dy=height-3; targetH=3 end
     left.置显示区域(0,sourceY,6,sourceH)
     middle.置显示区域(6,sourceY,1,sourceH)
     right.置显示区域(28,sourceY,6,sourceH)
     left.显示_高级(x,y+dy*sy,angle or 0,sx,sy*targetH/sourceH)
     middle.显示_高级(x+6*sx,y+dy*sy,angle or 0,(width-12)*sx,sy*targetH/sourceH)
     right.显示_高级(x+(width-6)*sx,y+dy*sy,angle or 0,sx,sy*targetH/sourceH)
    end
    font.显示配置(layout,x+(width-tw)*sx/2,y+(height-th)*sy/2-sy,color or -1,-15724528)
   end
  end
  if old_ctrl then
   old_ctrl.可视=false
   if type(old_ctrl.对象)=='table' and type(old_ctrl.对象.禁用按钮)=='function' then
    pcall(old_ctrl.对象.禁用按钮,true)
   end
   wh_state.old_hidden=true
  end
  if new_ctrl then
   new_ctrl.可视=true
   if type(new_ctrl.对象)=='table' and type(new_ctrl.对象.禁用按钮)=='function' then
    pcall(new_ctrl.对象.禁用按钮,false)
   end
   wh_state.btn_installed=true
  end
  wh_state.last_laishi=true
  return true
 end
 S.__gm_sync_wh_btn_v307=sync_warehouse_btn_v307

 -- ========================================================================
 -- v1.342 Manual [Save] button in N-key settings window (系统窗口 / 561)
 --   - 「来世续缘」 only (hidden & disabled in 「前尘忆梦」)
 --   - Visually aligned between Quit Game (单图按钮12, 62,348,97x25) and [X] (单图按钮10, 241,345,30x30)
 --   - 1:1 native 3-slice from -1480207602.img (80x25 stone + gold caps), fallback -1657209002.img
 --   - Calls native U.窗口相关.存档读档('存档', U.人物选择, nil, 0) with full safety guards
 -- ========================================================================
 local save_btn_state_v342={
  btn_installed=false,
  last_laishi=nil,
  last_save_ms=nil,
  flash_until_ms=0,
  save_count=0,
  ctrl_ref=nil,
 }
 S.__gm_save_btn_state_v342=save_btn_state_v342

 local function show_save_toast(msg,is_ok)
  local U=get_U()
  if type(U)=='table' and type(U.托管显示)=='table'
   and (type(U.托管显示.屏幕提示)=='function' or type(U.托管显示.屏幕提示)=='table') then
   local L=G_ROOT.L常量
   local col=is_ok and ((type(L)=='table' and L.颜色_绿) or -16711936) or ((type(L)=='table' and L.颜色_红) or -65536)
   pcall(U.托管显示.屏幕提示,msg,col)
  end
 end

 local function on_save_btn_click()
  if not is_laishi() then return end
  local U=get_U()
  if type(U)=='table' and type(U.游戏音效)=='table' and U.游戏音效.按键音效1 then
   call_proxy_method(U.游戏音效.按键音效1,'播放')
  end
  if S.__gm_loading_save_v299 then
   show_save_toast('正在读取存档，请稍候',false)
   return
  end
  local t=now_ms()
  if t~=nil and save_btn_state_v342.last_save_ms~=nil
   and t>=save_btn_state_v342.last_save_ms and (t-save_btn_state_v342.last_save_ms)<1000 then
   return
  end
  local G=get_env_val('Gly独')
  local mouse_item=type(G)=='table' and tonumber(G.鼠标道具) or 0
  if type(mouse_item)=='number' and mouse_item>0 then
   show_save_toast('请先放下鼠标上的物品后再存档',false)
   return
  end
  local hero_attr=get_env_val('FXru胃啪')
  local hp=type(hero_attr)=='table' and tonumber(hero_attr.HP) or nil
  if hp==nil and type(S.Hero)=='table' and type(S.Hero.属性)=='table' then
   hp=tonumber(S.Hero.属性.hp)
  end
  if type(hp)=='number' and hp<=0 then
   show_save_toast('角色阵亡状态下无法存档',false)
   return
  end
  local slot=type(U)=='table' and U.人物选择 or nil
  local wr=type(U)=='table' and U.窗口相关 or nil
  local save_fn=type(wr)=='table' and wr.存档读档 or nil
  if slot==nil or (type(save_fn)~='function' and type(save_fn)~='table') then
   show_save_toast('当前状态暂无法存档',false)
   return
  end
  if S.__gm_ac_locked_v355 or not S.__gm_ac_ready_v355 then
   show_save_toast('防护未就绪或已锁定，本次存档未写入',false)
   return
  end
  local wal_st=S.__gm_wal_state_v343
  local ac_st=S.__gm_ac_state_v355
  if type(ac_st)=='table' then ac_st.manual_save_status='pending' end
  if type(wal_st)=='table' then wal_st.next_save_manual=true end
  local ok,err=pcall(save_fn,'存档',slot,nil,0)
  if type(wal_st)=='table' then wal_st.next_save_manual=false end
  local st_res=type(ac_st)=='table' and ac_st.manual_save_status or nil
  if ok and st_res=='committed' then
   if t==nil then t=now_ms() end
   if t~=nil then
    save_btn_state_v342.last_save_ms=t
    save_btn_state_v342.flash_until_ms=t+900
   end
   save_btn_state_v342.save_count=(save_btn_state_v342.save_count or 0)+1
   show_save_toast('游戏存档成功！',true)
  elseif ok and st_res=='queued' then
   show_save_toast('正在写入存档，请稍候…',true)
  elseif ok and (st_res=='rejected' or st_res=='failed') then
   show_save_toast('存档未提交，原存档已保留',false)
  elseif ok then
   if t==nil then t=now_ms() end
   if t~=nil then
    save_btn_state_v342.last_save_ms=t
    save_btn_state_v342.flash_until_ms=t+900
   end
   save_btn_state_v342.save_count=(save_btn_state_v342.save_count or 0)+1
   show_save_toast('游戏存档成功！',true)
  else
   show_save_toast('存档失败：'..tostring(err),false)
  end
 end
 S.__gm_save_btn_click_v342=on_save_btn_click

 local function sync_save_btn_v342()
  local win=nil
  if type(S.取窗口对象)=='function' then
   local ok_w,res_w=pcall(S.取窗口对象,561)
   if ok_w and type(res_w)=='table' then win=res_w end
  end
  if type(win)~='table' or type(win.控件组)~='table' then
   win=get_wh_win('系统窗口')
  end
  if type(win)~='table' or type(win.控件组)~='table' then return false end
  local cur_laishi=is_laishi()
  local ctrl=nil
  local quit_ctrl=nil
  local close_ctrl=nil
  local btn_name='手动存档按钮_v342'
  for i=1,#win.控件组 do
   local c=win.控件组[i]
   if type(c)=='table' then
    if c.名称==btn_name then ctrl=c
    elseif c.名称=='单图按钮12' then quit_ctrl=c
    elseif c.名称=='单图按钮10' then close_ctrl=c end
   end
  end
  if not cur_laishi then
   if ctrl then
    ctrl.可视=false
    if type(ctrl.对象)=='table' and type(ctrl.对象.禁用按钮)=='function' then
     pcall(ctrl.对象.禁用按钮,true)
    end
   end
   save_btn_state_v342.ctrl_ref=ctrl
   save_btn_state_v342.btn_installed=(ctrl~=nil)
   save_btn_state_v342.last_laishi=false
   return true
  end
  if not ctrl then
   if type(win.增加控件)~='function' or type(G_ROOT.__Res)~='function' or type(G_ROOT.Q__)~='table' then
    return false
   end
   local font=G_ROOT.__Res(2,'400132927.img')
   local stone_img=G_ROOT.__Res(1,'-1480207602.img',0)
   local used_stone=(stone_img~=nil)
   local image=stone_img or G_ROOT.__Res(1,'-1657209002.img',0)
   if not (font and image) then return false end
   local text='Save'
   local tw,th=font.取宽度(text,0),font.取高度(text,0)
   local qx=(quit_ctrl and tonumber(quit_ctrl.x)) or 62
   local qy=(quit_ctrl and tonumber(quit_ctrl.y)) or 348
   local qw=(quit_ctrl and tonumber(quit_ctrl.w)) or 97
   local qh=(quit_ctrl and tonumber(quit_ctrl.h)) or 25
   local cx=(close_ctrl and tonumber(close_ctrl.x)) or 241
   local quit_r=qx+qw
   local gap_total=cx-quit_r
   local width=math.max(48,math.min(66,gap_total-12))
   local height=qh
   local bx=quit_r+math.floor((gap_total-width)/2)
   local by=qy
   local function factory()
    local self={id=btn_name}
    return {
     getself=function() return self end,
     Main=function() return on_save_btn_click() end,
     鼠标焦点=function() end,
    }
   end
   win:增加控件(10,btn_name,bx,by,0,width,height,'',image,
    '[控件]\n按下效果=0\n按钮类型=1\n像素检测=假\n透明色=0\n',{factory})
   ctrl=win.控件组[#win.控件组]
   local object=ctrl and ctrl.对象
   if type(object)~='table' then return false end
   local original=object.显示
   local destroy=object.销毁
   local left_sp,mid_sp,right_sp
   if used_stone then
    left_sp=G_ROOT.Q__.创建精灵(image,0,0,31,25)
    mid_sp=G_ROOT.Q__.创建精灵(image,14,0,10,25)
    right_sp=G_ROOT.Q__.创建精灵(image,55,0,25,25)
   else
    left_sp=G_ROOT.Q__.创建精灵(image,0,0,6,17)
    mid_sp=G_ROOT.Q__.创建精灵(image,6,0,1,17)
    right_sp=G_ROOT.Q__.创建精灵(image,28,0,6,17)
   end
   local layout=font.解析(text,0,0)
   object.销毁=function()
    if left_sp and left_sp.销毁 then left_sp.销毁() end
    if mid_sp and mid_sp.销毁 then mid_sp.销毁() end
    if right_sp and right_sp.销毁 then right_sp.销毁() end
    if type(destroy)=='function' then destroy() end
   end
   object.显示=function(x,y,sx,sy,angle,color,alpha)
    if not is_laishi() then return end
    if type(original)=='function' then original(x,y,sx,sy,angle,0,0) end
    sx=sx or 1; sy=sy or 1
    local hovered=type(object.是否有焦点)=='function' and object.是否有焦点()
    local eng=G_ROOT.引擎
    local L=G_ROOT.L常量
    local pressed=hovered and eng and L and eng:取按键事件(L.键_鼠标左)
    if pressed then y=y+sy end
    local t_now=now_ms()
    local flashing=(t_now~=nil and t_now<(save_btn_state_v342.flash_until_ms or 0))
    local shade,text_col
    if pressed then
     shade=-3355444; text_col=-2434342
    elseif flashing then
     shade=-2428209; text_col=-3932212
    elseif hovered then
     shade=-1; text_col=-1
    else
     shade=-1315861; text_col=-2434342
    end
    local a_byte=math.floor(255*(alpha or 1))
    local skin=type(G_ROOT.SETA)=='function' and G_ROOT.SETA(shade,a_byte) or shade
    left_sp.置颜色(skin); mid_sp.置颜色(skin); right_sp.置颜色(skin)
    if used_stone then
     local sy_fit=(height/25)*sy
     left_sp.显示_高级(x,y,angle or 0,sx,sy_fit)
     mid_sp.显示_高级(x+31*sx,y,angle or 0,((width-56)/10)*sx,sy_fit)
     right_sp.显示_高级(x+(width-25)*sx,y,angle or 0,sx,sy_fit)
    else
     for row=1,3 do
      local sourceY,sourceH,dy,targetH=0,3,0,3
      if row==2 then sourceY=3; sourceH=11; dy=3; targetH=height-6 end
      if row==3 then sourceY=14; sourceH=3; dy=height-3; targetH=3 end
      left_sp.置显示区域(0,sourceY,6,sourceH)
      mid_sp.置显示区域(6,sourceY,1,sourceH)
      right_sp.置显示区域(28,sourceY,6,sourceH)
      left_sp.显示_高级(x,y+dy*sy,angle or 0,sx,sy*targetH/sourceH)
      mid_sp.显示_高级(x+6*sx,y+dy*sy,angle or 0,(width-12)*sx,sy*targetH/sourceH)
      right_sp.显示_高级(x+(width-6)*sx,y+dy*sy,angle or 0,sx,sy*targetH/sourceH)
     end
    end
    local text_x=x+math.floor((width-tw)/2+0.5)*sx
    local text_y=y+math.floor((height-th)/2)*sy
    font.显示配置(layout,text_x,text_y,text_col,-16777216)
   end
  end
  if ctrl then
   ctrl.可视=true
   if type(ctrl.对象)=='table' and type(ctrl.对象.禁用按钮)=='function' then
    pcall(ctrl.对象.禁用按钮,false)
   end
   save_btn_state_v342.ctrl_ref=ctrl
   save_btn_state_v342.btn_installed=true
  end
  save_btn_state_v342.last_laishi=true
  return true
 end
 S.__gm_sync_save_btn_v342=sync_save_btn_v342

 -- Constant tables hoisted once (zero per-call allocation)
 local PROTECT_ITEMS_ALWAYS={['鹤嘴锄']=true}
 local BULK_WHITE_ONLY_ITEMS={['精灵骸骨']=true}
 local PROTECT_ITEMS={['青铜斧']=true,['魔法长袍_女']=true,['精灵骸骨']=true,['鹤嘴锄']=true}
 local PROTECT_EQUIP_SUBTYPES_V333={['坐骑']=true,['符咒']=true,['时装']=true,['宝石']=true,['灵石']=true}
 local SKIP_EXTRA={['条数']=true,['等级']=true,['卡里钱']=true,['咯扣盘']=true,['商店目标']=true,['装备通用']=true}
 local KNOWN_ATTR_KEYS={
  '最大破坏','最小破坏','最大自然','最小自然','最大灵魂','最小灵魂',
  '最大防御','最小防御','最大魔防','最小魔防',
  '攻火元素','攻冰元素','攻雷元素','攻风元素','攻神元素','攻暗元素','攻幻元素',
  '防火元素','防冰元素','防雷元素','防风元素','防神元素','防暗元素','防幻元素',
  '准确几率','敏捷几率','真伤几率','抵抗真伤','暴击几率','抵抗暴击','暴击伤害',
  '伤害减免','击杀经验','击中回血','击中回蓝','击杀回血','击杀回蓝',
  '红恢复量','蓝恢复量','自动回血','自动回蓝','金币掉落','装备几率','等级降低',
  '武器腕力','穿戴肩力','抵抗几率','物品重量','物品腕力','身体舒适',
  '最大伤害','最小伤害','死亡惩罚','百分伤害','普攻绿毒','元素躲避',
  '背包负重','魔法躲避','毒物躲避','中毒恢复','幸运','经验倍率','装备倍率','极品倍率'
 }
 -- Exact non-4/5-level skill book set from 「一键出售」 (14/428 gc 230).
 local SELLABLE_BOOKS={
  ['Q火球术']=true,['专心']=true,['主灵融合1']=true,['主灵融合2']=true,['主灵融合3']=true,
  ['乾坤大挪移']=true,['养生术']=true,['冰咆哮']=true,['冰月神掌']=true,['冰月震天']=true,
  ['冰沙掌']=true,['冲虚闪']=true,['凝血离魂']=true,['击风']=true,['分身术']=true,
  ['刺杀剑术']=true,['十方斩']=true,['半月弯刀']=true,['召唤神兽']=true,['召唤骷髅']=true,
  ['吸星大法']=true,['地狱火']=true,['地狱雷光']=true,['垂柳舞']=true,['基本剑术']=true,
  ['大火球']=true,['天打雷劈']=true,['妙影无踪']=true,['幽灵盾']=true,['异形换位']=true,
  ['强魔震法']=true,['快刀斩麻']=true,['怒神霹雳']=true,['攻杀剑术']=true,['斗转星移']=true,
  ['施毒大法']=true,['施毒术']=true,['旋风墙']=true,['最后抵抗']=true,['月桂']=true,
  ['月魂断玉']=true,['月魂灵波']=true,['横扫千军']=true,['残月之乱']=true,['治愈术']=true,
  ['泰山压顶']=true,['深渊']=true,['满月饿狼']=true,['火墙']=true,['火球术']=true,
  ['灭日龙轰']=true,['灭魂火符']=true,['灵魂火符']=true,['炎天火雨']=true,['烈火剑法']=true,
  ['爆裂火焰']=true,['猛虎强势']=true,['疾光电影']=true,['疾风']=true,['白莲']=true,
  ['盛开']=true,['瞬回术']=true,['破血狂杀']=true,['磨炼']=true,['神圣战甲术']=true,
  ['移花接木']=true,['移花接玉']=true,['空拳刀法']=true,['精神力战法']=true,['红莲']=true,
  ['罗刹降临']=true,['群体治愈术']=true,['翔空剑法']=true,['莲月剑法']=true,['蔓藤舞']=true,
  ['蝉舞']=true,['诱惑之光']=true,['赤焰星爆']=true,['超强召唤神兽']=true,['超强召唤骷髅']=true,
  ['运气术']=true,['迷魂大法']=true,['金刚之躯']=true,['铁布衫']=true,['闪电雷鸣']=true,
  ['阴阳法环']=true,['隐身术']=true,['雷电术']=true,['霹雳掌']=true,['风掌']=true,
  ['风震天']=true,['魄冰刺']=true,['魔法盾']=true,['龙卷风']=true,
 }
 -- All 36 ordinary-monster corpse-dig materials (identical to 「一键出售」 v1.305).
 -- Strictly excludes Boss / rare / quest / seal items (沃玛号角, 精灵骸骨, 飞龙剑碎片, 火影晶体, 震天魔印, 商会物资, *_印记).
 local ORDINARY_MOB_MATERIALS={
  ['僵尸骨头']=true,['兔肉']=true,['号角']=true,['夜明珠']=true,['宝玉']=true,['思念珍珠']=true,['指甲']=true,
  ['毒蛇胆汁']=true,['毒蜘蛛牙齿']=true,['潘夜之泪']=true,['牙齿']=true,['牛肉']=true,['狼肉']=true,
  ['猪肉']=true,['皮']=true,['神灵雕像']=true,['羊毛']=true,['羊肉']=true,['羊角']=true,['蚂蚁卵']=true,['蛆卵']=true,
  ['蜘蛛线']=true,['蝎子的尾巴']=true,['褐色栗子']=true,['跳蚤皮']=true,['遗物']=true,['金色栗子']=true,
  ['铜色栗子']=true,['银色栗子']=true,['食人花果实']=true,['食人花树叶']=true,['骷髅骨']=true,
  ['鸡肉']=true,['鸡血']=true,['鹿肉']=true,['鹿茸']=true,
 }

 local function is_rank45_book(name,extra)
  local rank=type(extra)=='table' and tonumber(extra['强化书'])
  if rank==4 or rank==5 then return true end
  if type(name)=='string' then
   local check=string.sub(name,1,1)=='Q' and string.sub(name,2) or name
   if string.find(check,'四级',1,true)==1 or string.find(check,'五级',1,true)==1 then return true end
  end
  return false
 end

 local function same_val(a,b,depth)
  a=unproxy(a); b=unproxy(b)
  if a==b then return true end
  if type(a)~='table' or type(b)~='table' or depth>4 then return false end
  for k,v in pairs(a) do if not same_val(v,b[k],depth+1) then return false end end
  for k,v in pairs(b) do if a[k]==nil then return false end end
  return true
 end

 local function short_val(v)
  local t=type(v)
  if v==nil then return '无' end
  if t=='boolean' then return v and '是' or '否' end
  if t=='number' then return tostring(v) end
  if t=='string' then return '文本' end
  return t
 end

 local function is_white_color_v333(c)
  if c==nil then return true end
  local n=tonumber(c)
  if n==nil then return false end
  return n==-1 or n==4294967295
 end

 local function check_plain_white_equip_v333(it,G,U)
  if type(it)~='table' then return false,'非道具表' end
  if it['分类']~='装备' then return false,'分类:'..tostring(it['分类'] or '无') end
  if PROTECT_EQUIP_SUBTYPES_V333[it['子类']] then return false,'特殊装备保护:'..tostring(it['子类']) end
  if it['禁止出售'] then return false,'禁止出售:'..short_val(it['禁止出售']) end
  if it['禁止丢弃'] then return false,'禁止丢弃:'..short_val(it['禁止丢弃']) end
  if it['任务关联'] then return false,'任务关联:'..short_val(it['任务关联']) end
  if it['剧情关联'] then return false,'剧情关联:'..short_val(it['剧情关联']) end
  if not is_white_color_v333(it['颜色值']) then return false,'非白板颜色:'..short_val(it['颜色值']) end
  local extra=it['附加']
  if type(extra)~='table' then return false,'附加数据:'..type(extra) end
  if extra['条数']~=nil and extra['条数']~=0 then return false,'词条数:'..short_val(extra['条数']) end
  if extra['鉴定']~=nil then return false,'鉴定:'..short_val(extra['鉴定']) end
  if extra['强化装备']~=nil then return false,'强化装备:'..short_val(extra['强化装备']) end
  if extra['套装属性']~=nil then return false,'附魔装备:'..short_val(extra['套装属性']) end
  if extra['幻化']~=nil then return false,'幻化装备:'..short_val(extra['幻化']) end
  if extra['不可保存']~=nil then return false,'不可保存:'..short_val(extra['不可保存']) end
  G=G or get_env_val('Gly独')
  U=U or get_U()
  local info_fn=type(G)=='table' and G['取道具信息_名称'] or nil
  if type(info_fn)~='function' and type(info_fn)~='table' then return false,'缺少道具信息接口' end
  local ok_ref,ref=pcall(info_fn,it['名称'])
  if not ok_ref or type(ref)~='table' then return false,'无装备基准' end
  if not is_white_color_v333(ref['颜色值']) then return false,'基准非白板颜色:'..short_val(ref['颜色值']) end
  if type(ref['附加'])~='table' then return false,'基准附加:'..type(ref['附加']) end
  local base=ref['附加']
  if extra['商店目标']~=nil and type(extra['商店目标'])~='string' then return false,'商店目标异常:'..type(extra['商店目标']) end
  for k,v in pairs(unproxy(extra)) do if not SKIP_EXTRA[k] and not same_val(v,base[k],0) then return false,'附加差异:'..tostring(k)..'('..short_val(v)..'/'..short_val(base[k])..')' end end
  for k,v in pairs(unproxy(base)) do if not SKIP_EXTRA[k] and not same_val(v,extra[k],0) then return false,'基准差异:'..tostring(k)..'('..short_val(extra[k])..'/'..short_val(v)..')' end end
  local u_fn=type(U)=='table' and U['独角兽下'] or nil
  if type(u_fn)~='function' and type(u_fn)~='table' then return false,'缺少极品表接口' end
  local ok_u,u_cfg=pcall(u_fn)
  local bonus=ok_u and type(u_cfg)=='table' and u_cfg['极品数值'] or nil
  if type(bonus)~='table' then return false,'极品表:'..type(bonus) end
  local attrs=it['属性']
  if type(attrs)~='table' then return false,'缺少装备属性数据' end
  local keys={}
  for i=1,#KNOWN_ATTR_KEYS do keys[KNOWN_ATTR_KEYS[i]]=true end
  for k in pairs(bonus) do keys[k]=true end
  for k in pairs(unproxy(attrs)) do keys[k]=true end
  local known=0
  for k in pairs(keys) do
   local value,baseline=attrs[k],ref[k]
   if value~=nil and baseline~=nil then known=known+1 end
   if not same_val(value,baseline,0) then return false,'属性差异:'..tostring(k)..'('..short_val(value)..'/'..short_val(baseline)..')' end
  end
  if known==0 then return false,'装备属性数据不完整' end
  if type(it['价格'])~='number' or it['价格']<0 then return false,'价格:'..short_val(it['价格']) end
  return true,'白板'
 end
 S.__gm_check_plain_white_v333=check_plain_white_equip_v333

 local function can_bulk_sell_ground(it,qty,G,U)
  if type(it)~='table' then return false,'非道具表' end
  local name=it['名称']
  if PROTECT_ITEMS_ALWAYS[name] then return false,'保护名单' end
  if it['禁止出售'] then return false,'禁止出售' end
  if it['禁止丢弃'] then return false,'禁止丢弃' end
  if it['任务关联'] then return false,'任务关联' end
  if it['剧情关联'] then return false,'剧情关联' end
  local price=finite(it['价格'])
  local n=finite(qty or it['数量'] or 1)
  if not price or price<0 or not n or n<1 or n~=math.floor(n) then return false,'价格或数量异常' end
  local value=math.ceil(price/2)*n
  if not finite(value) then return false,'售价溢出' end
  local cat=it['分类']
  local extra=it['附加']
  if cat=='装备' then
   if PROTECT_EQUIP_SUBTYPES_V333[it['子类']] then return false,'特殊装备保护' end
   if type(extra)=='table' then
    if extra['套装属性']~=nil then return false,'附魔装备保留' end
    if extra['幻化']~=nil then return false,'幻化装备保留' end
    if extra['强化装备']~=nil then return false,'强化装备保留' end
    if extra['不可保存']~=nil then return false,'不可保存保留' end
   end
   local attrs=it['属性']
   local luck=(type(attrs)=='table' and tonumber(attrs['幸运'])) or tonumber(it['幸运']) or 0
   if luck>0 then return false,'幸运装备保留' end
   if BULK_WHITE_ONLY_ITEMS[name] then
    local ok_w,why_w=check_plain_white_equip_v333(it,G,U)
    if ok_w then return true,'装备' end
    return false,'保护名单(非白板):'..tostring(why_w)
   end
   local affixes=type(extra)=='table' and tonumber(extra['条数']) or 0
   if affixes and affixes>=7 then return false,'7条极品保留' end
   return true,'装备'
  elseif BULK_WHITE_ONLY_ITEMS[name] then
   return false,'保护名单'
  elseif cat=='道具' then
   local is_book=(type(name)=='string' and SELLABLE_BOOKS[name]) or (type(extra)=='table' and extra['商店']=='书店')
   if is_book then
    if is_rank45_book(name,extra) then return false,'4/5级技能书保留' end
    return true,'技能书'
   end
  end
  if type(name)=='string' and ORDINARY_MOB_MATERIALS[name] then
   return true,'材料'
  end
  return false,'非可售分类'
 end
 S.__gm_can_bulk_sell_v300=can_bulk_sell_ground

 local function run_range_pickup(ARG_U,ARG_G,is_auto,auto_mode)
  if auto_state.active or G_ROOT['__gm_range_pickup_guard'] then return false end
  auto_state.active=true
  local bulk_mode=(is_auto==true and auto_mode==2)
  local saleCount,saleEquipCount,saleBookCount,saleMatCount,saleGold=0,0,0,0,0
  local picked=0
  if is_auto then pickup_stats.full_runs=pickup_stats.full_runs+1
  else pickup_stats.manual_runs=pickup_stats.manual_runs+1 end
  local gm_ok,gm_err=pcall(function()
  local SYS,G,U,E = G_ROOT['Sys'],ARG_G,ARG_U,G_ROOT['Ae冻集']
  if not (SYS and G and U and E and G_ROOT['Q_地图']) then
   if is_auto then return end
   error('游戏拾取接口未就绪')
  end
  local function stopped(reason)
   if is_auto then return end
   if U['托管显示'] and U['托管显示']['屏幕提示'] then
    local c=G_ROOT['L常量'];U['托管显示']['屏幕提示']('Alt拾取暂不可用：'..reason,c and c['颜色_红'])
   end
  end
  local mask=E['遮罩信息']
  local reason
  if not is_auto and not E['屏幕焦点'] then reason='游戏窗口没有焦点'
  elseif (E['逻辑暂停'] or 0)>0 or E['逻辑跳过'] or E['游戏暂停'] then reason='游戏正在暂停'
  elseif mask and mask['启动'] and mask['触发'] then reason='遮罩正在阻挡操作'
  elseif G_ROOT['Q_提示框'] and G_ROOT['Q_提示框']['可视'] then reason='提示框正在打开' end
  if reason then stopped(reason);return end
  local windows=SYS.get('item_box') or {}
  for _,w in ipairs(windows) do
   if w['可视'] and type(w['是否有输入框焦点'])=='function' and w['是否有输入框焦点'](w) then stopped('输入框正在输入');return end
  end
  local hero,bag,control = SYS.get('hero'),SYS.get('item_arr'),SYS.get('控制对象')
  local map=G_ROOT['Q_地图']['__gm_range_state'];local at=control and control['地图格子']
  if not(hero and bag and at and map and map['地面物品组'] and map['到逻辑格子']) then
   if is_auto then return end
   error('角色或地图数据不可用')
  end
  if is_auto and (hero['del__'] or hero['已经死亡'] or control['del__'] or control['已经死亡']) then return end
  local function safe_sell(it)
   if type(it)~='table' then return false,'非道具表' end
   if PROTECT_ITEMS[it['名称']] then return false,'保护名单' end
   return check_plain_white_equip_v333(it,G,U)
  end
  local function sell(o,it,kind)
   local f=o['拾取']; if type(f)~='function' then return false,'缺少拾取方法' end
   local cb=o['Hero'] and o['Hero']['回调脚本']; cb=cb and cb['拾取']
   if not cb then return false,'缺少拾取回调' end
   if not o['格子'] then return false,'缺少地面格子' end
   if not U['窗口相关'] or type(U['窗口相关']['界面切换'])~='function' then return false,'缺少金币接口' end
   local fields={'名称','显示名','生命值','生命值_百分比','法力值','法力值_百分比','物理伤害','魔法伤害','物理防御','魔法防御','攻击速度','躲避','命中','移动速度','暴击','分类','子类','价格','需要等级','性别要求','职业要求','道具说明','附加','颜色值','格子底图','格子动画','禁止出售','禁止丢弃'}
   local m={};for _,k in ipairs(fields) do m[k]=it[k] end
   m['数量']=o['数量']; m['可叠加']=it['叠加']==1
   local a,b=SYS.run('fun',cb,{1,o['格子'].x,o['格子'].y,m})
   if a and b then return false,'拾取回调拒绝' end
   local pay=math.ceil(it['价格']/2)*(o['数量'] or 1)
   U['窗口相关']['界面切换'](pay,nil,'__gm_alt_sale_v283')
   o['已经消失']=true
   saleCount,saleGold=saleCount+1,saleGold+pay
   if kind=='技能书' then saleBookCount=saleBookCount+1
   elseif kind=='材料' then saleMatCount=saleMatCount+1
   else saleEquipCount=saleEquipCount+1 end
   return true
  end
  local function free(it)
   return (G['取包裹空位']('不限制') or 0)+(G['取包裹空位'](it['子类']) or 0)
  end
  local function capacity(it,n)
   local empty=free(it)
   if it['分类']=='特殊' then return n end
   if it['叠加']==0 then return math.min(n,empty,1) end
   local max=it['附加'] and it['附加']['叠加上限']
   if type(max)~='number' or max<=0 then return 0 end
   local best=0
   for _,slot in ipairs(hero['背包格子'] or {}) do
    if slot[3] then local box=bag[slot[1]];local old=box and box['道具']
     if old and old['名称']==it['名称'] then best=math.max(best,math.max(0,max-(old['数量'] or 0))) end
    end
   end
   if empty>0 then best=math.max(best,max) end
   return math.min(n,best)
  end
  local incomplete=false
  local aborted=false
  for dy=-5,5 do
   if aborted then break end
   for dx=-5,5 do
    if hero['del__'] or hero['已经死亡'] or (G_ROOT['Q_地图'] and G_ROOT['Q_地图']['__gm_range_state'])~=map then
     aborted=true; break
    end
    local x,y=at.x+dx,at.y+dy
    if x>=0 and y>=0 and x<(map['地图格子列数'] or 0) and y<(map['地图格子行数'] or 0) then
     local bucket=map['地面物品组'][map['到逻辑格子'](x,y)]
     if bucket then
      local items={};for _,o in ipairs(bucket) do items[#items+1]=o end
      for _,o in ipairs(items) do
       if hero['del__'] or hero['已经死亡'] or (G_ROOT['Q_地图'] and G_ROOT['Q_地图']['__gm_range_state'])~=map then
        aborted=true; break
       end
       local it=o['物品'];local n=o['数量'] or 1
       if not o['del__'] and not o['已经消失'] and it then
        local sale_ok,sale_kind
        if bulk_mode then
         sale_ok,sale_kind=can_bulk_sell_ground(it,n,G,U)
        else
         sale_ok,sale_kind=safe_sell(it)
        end
        if sale_ok then
         local sold=sell(o,it,sale_kind)
         if not sold then incomplete=true end
        else
         local take=capacity(it,n)
         if take>0 then
          local partial=take<n;local orig=it
          if partial then
           if not table.copy then take=0 else
            local ok,clone=pcall(table.copy,it,true)
            if ok and clone and clone~=it then o['物品']=clone;o['数量']=take else take=0 end
           end
          end
          if take>0 then
           G_ROOT['__gm_range_pickup_guard']=true
           local ok,res=pcall(o['拾取'],o,1)
           G_ROOT['__gm_range_pickup_guard']=nil
           if partial then
            o['物品']=orig
            if ok and res then
             picked=picked+1
             o['数量']=n-take;o['已经消失']=false
             local label=o['名称标签'];local title=(o['数量']>1) and string.format('%s(%d)',orig['显示名'],o['数量']) or orig['显示名']
             o['显示内容']=title
             if label and label['置标题'] and title then
              local color=o['__gm_ground_label_color_v287'] or orig['颜色值']
              pcall(label['置标题'],title,1,color,E['地面道具描边'],-16777216,o['显示宽度'],o['显示高度'])
             end
             items[#items+1]=o
            else o['数量']=n;incomplete=true end
           elseif not ok or not res then incomplete=true else picked=picked+1 end
          else incomplete=true end
         else incomplete=true end
        end
       end
      end
     end
    end
   end
  end
  if incomplete then
   if not is_auto then
    if U['托管显示'] and U['托管显示']['屏幕提示'] then
     local c=G_ROOT['L常量'];U['托管显示']['屏幕提示']('背包空间不足或部分物品无法处理，剩余物品留在地面',c and c['颜色_红'])
    end
   else
    if picked>0 or saleCount>0 then auto_state.full_notified=false end
    if not auto_state.full_notified then
     if U['托管显示'] and U['托管显示']['屏幕提示'] then
      local c=G_ROOT['L常量'];U['托管显示']['屏幕提示']('背包空间不足或部分物品无法处理，剩余物品留在地面',c and c['颜色_红'])
     end
     auto_state.full_notified=true
    else
     pickup_stats.suppressed_full_msgs=pickup_stats.suppressed_full_msgs+1
    end
   end
  elseif is_auto then
   auto_state.full_notified=false
  end
  end)
  G_ROOT['__gm_range_pickup_guard']=nil
  auto_state.active=false
  if saleCount>0 then
   local display=ARG_U['托管显示']
   local show=display and display['屏幕提示']
   if type(show)=='function' then
    local colors=G_ROOT['L常量']
    local message
    if not bulk_mode then
     message='自动出售了白色装备，获得金币【'..tostring(saleGold)..'】'
    elseif saleMatCount>0 then
     local parts={}
     if saleEquipCount>0 then parts[#parts+1]='装备' end
     if saleBookCount>0 then parts[#parts+1]='技能书' end
     parts[#parts+1]='普通怪材料'
     local joined=parts[1]
     for i=2,#parts do joined=joined..'、'..parts[i] end
     message='自动出售了'..joined..'，获得金币【'..tostring(saleGold)..'】'
    elseif saleEquipCount>0 and saleBookCount>0 then
     message='自动出售了装备与技能书，获得金币【'..tostring(saleGold)..'】'
    elseif saleBookCount>0 then
     message='自动出售了技能书，获得金币【'..tostring(saleGold)..'】'
    else
     message='自动出售了装备，获得金币【'..tostring(saleGold)..'】'
    end
    pcall(show,message,colors and colors['颜色_黄'] or -1,true)
   end
  end
  if not gm_ok and not is_auto then
   local u=ARG_U; local c=G_ROOT['L常量']
   if u and u['托管显示'] and u['托管显示']['屏幕提示'] then pcall(u['托管显示']['屏幕提示'],'范围拾取失败：'..tostring(gm_err),c and c['颜色_红']) end
  end
  return gm_ok
 end
 S.__gm_run_range_pickup_v299=run_range_pickup

 local function auto_precheck_has_item()
  local E=G_ROOT.Ae冻集
  if not E then return false end
  if (E.逻辑暂停 or 0)>0 or E.逻辑跳过 or E.游戏暂停 then return false end
  local mask=E.遮罩信息
  if mask and mask.启动 and mask.触发 then return false end
  if G_ROOT.Q_提示框 and G_ROOT.Q_提示框.可视 then return false end
  if S.Game_State~=nil and S.Game_State~=1 then return false end
  local windows=S.界面_窗口_数组
  if type(windows)=='table' then
   for i=1,#windows do
    local w=windows[i]
    if w and w.可视 and type(w.是否有输入框焦点)=='function' and w.是否有输入框焦点(w) then
     return false
    end
   end
  end
  local hero=S.Hero
  local bag=S.包裹物品组
  local control=S.控制对象 or hero
  if not (hero and bag and control) then return false end
  if hero.del__ or hero.已经死亡 or control.del__ or control.已经死亡 then return false end
  local qmap=G_ROOT.Q_地图
  local map=qmap and qmap.__gm_range_state
  local ground=map and map.地面物品组
  local to_idx=map and map.到逻辑格子
  local at=control.地图格子
  if not (ground and to_idx and at) then return false end
  local gx,gy=at.x,at.y
  local cols,rows=map.地图格子列数 or 0,map.地图格子行数 or 0
  if type(gx)~='number' or type(gy)~='number' or cols<=0 or rows<=0 then return false end
  if map~=auto_state.last_map then
   auto_state.last_map=map
   auto_state.full_notified=false
  end
  -- Lightweight 11x11 scan: zero temp tables, zero bag/attr/price reads, early exit on 1st valid item.
  pickup_stats.prechecks=pickup_stats.prechecks+1
  local y0=gy-5; if y0<0 then y0=0 end
  local y1=gy+5; if y1>=rows then y1=rows-1 end
  local x0=gx-5; if x0<0 then x0=0 end
  local x1=gx+5; if x1>=cols then x1=cols-1 end
  for y=y0,y1 do
   for x=x0,x1 do
    local bucket=ground[to_idx(x,y)]
    if bucket then
     for i=1,#bucket do
      pickup_stats.precheck_items_inspected=pickup_stats.precheck_items_inspected+1
      local o=bucket[i]
      if o and not o.del__ and not o.已经消失 and o.物品 then
       pickup_stats.precheck_hits=pickup_stats.precheck_hits+1
       return true
      end
     end
    end
   end
  end
  pickup_stats.precheck_empty=pickup_stats.precheck_empty+1
  auto_state.full_notified=false
  return false
 end
 S.__gm_auto_precheck_v299=auto_precheck_has_item

 -- ============================================================================
 -- v1.301/v1.304/v1.306 Feature 1: Corpse-digging -> Direct monster death drop
 --   - Rolls U.岗位上的()[monster_name] fresh on death with 5x amplified 采集
 --     level scaling:
 --       denom <= 1: 100%
 --       gather_lv == 0: 1 / (3 * denom)
 --       gather_lv >= 1: min(1, (2.5 * gather_lv) / denom)
 --         (e.g. denom=100: Lv0=1/300, Lv1=2.5/100, Lv2=5/100, Lv3=7.5/100)
 --   - Killing 鸡/猪/牛/羊/狼 near hero grants 采集 skill XP via U.窗口相关.元素窗口('采集')
 --   - Clears ev_obj.附加.挖取 = {} to prevent double-loot by digging
 --   - Restores live engine sprite handles from S.游戏道具组[名称]
 -- ============================================================================
 local GATHER_XP_MONSTERS={鸡=true,猪=true,牛=true,羊=true,狼=true}

 local function get_pub_event_obj(actor)
  if type(actor)~='table' then return nil end
  local gly=get_env_val('Gly独')
  local aid=tonumber(actor.id)
  if type(gly)=='table' and type(gly.事件对象)=='function' and aid~=nil then
   local ok,ev_obj=pcall(gly.事件对象,aid)
   if ok and type(ev_obj)=='table' then return ev_obj end
  end
  return nil
 end

 local function get_monster_name(actor,ev_obj)
  local prop=type(actor)=='table' and actor.属性 or nil
  local nm=type(prop)=='table' and prop.名称 or nil
  if type(nm)=='string' and #nm>0 then return nm end
  local ep=type(ev_obj)=='table' and ev_obj.属性 or nil
  nm=type(ep)=='table' and ep.名称 or nil
  if type(nm)=='string' and #nm>0 then return nm end
  return nil
 end

 local function get_dig_table_entry(U,monster_name)
  if not monster_name or monster_name=='镖车' then return nil end
  if type(U)~='table' or type(U.岗位上的)~='function' then return nil end
  local ok,tbl=pcall(U.岗位上的)
  if not ok or type(tbl)~='table' then return nil end
  local list=tbl[monster_name]
  if type(list)=='table' and #list>0 then return list end
  return nil
 end

 local function get_gather_level(U)
  if type(U)~='table' or type(U.啾啾啵啵)~='function' then return 0 end
  local ok,hero_data=pcall(U.啾啾啵啵)
  local sk=ok and type(hero_data)=='table' and hero_data.技能 or nil
  local g=type(sk)=='table' and sk.采集 or nil
  if type(g)=='table' and type(g[1])=='number' and g[1]>0 then
   return math.floor(g[1])
  end
  return 0
 end

 local function calc_gather_drop_prob(denom,gather_lv)
  if type(denom)~='number' or denom<=1 then return 1 end
  if type(gather_lv)~='number' or gather_lv<=0 then
   return 1/(3*denom)
  end
  local p=(2.5*gather_lv)/denom
  if p>1 then p=1 end
  return p
 end
 S.__gm_calc_gather_prob_v306=calc_gather_drop_prob

 local function build_live_drop_item(item_name,custom_item)
  if type(item_name)~='string' or #item_name==0 then return nil end
  local entry=type(S.游戏道具组)=='table' and S.游戏道具组[item_name] or nil
  local tpl=type(entry)=='table' and (type(entry.数据)=='table' and entry.数据 or entry) or nil
  local raw_tpl=unproxy(tpl)
  local out={}
  if type(raw_tpl)=='table' then
   for k,v in pairs(raw_tpl) do
    out[k]=v
   end
  end
  local prop_out={}
  if type(out.属性)=='table' then
   local src_pr=unproxy(out.属性)
   for k,v in pairs(src_pr) do prop_out[k]=v end
  end
  out.属性=prop_out
  local extra_out={}
  if type(out.附加)=='table' then
   local src_ex=unproxy(out.附加)
   for k,v in pairs(src_ex) do extra_out[k]=deep_copy(v) end
  end
  out.附加=extra_out
  if type(custom_item)=='table' then
   local src_c=unproxy(custom_item)
   if type(src_c.附加)=='table' then
    local cex=unproxy(src_c.附加)
    for k,v in pairs(cex) do extra_out[k]=deep_copy(v) end
   end
   if type(src_c.属性)=='table' then
    local cpr=unproxy(src_c.属性)
    for k,v in pairs(cpr) do prop_out[k]=v end
   end
   for k,v in pairs(src_c) do
    if k~='属性' and k~='附加'
     and k~='精灵' and k~='地面精灵' and k~='发现音效' and k~='动画效果' and k~='格子底图' and k~='格子动画' then
     if prop_out[k]~=nil then
      prop_out[k]=v
     else
      out[k]=v
     end
    end
   end
  end
  if out.地面精灵==nil and out.精灵==nil then return nil end
  return out
 end
 S.__gm_build_live_drop_item_v332=build_live_drop_item

 local function award_gather_xp_if_eligible(U,actor,monster_name)
  if not GATHER_XP_MONSTERS[monster_name] then return false end
  if type(actor)=='table' and actor.所属阵营~=nil and actor.所属阵营~='敌方' then return false end
  -- Require monster to be within screen range (16 tiles) of hero so off-screen guard kills do not grant XP.
  local hero=S.控制对象 or S.Hero
  local hp=type(hero)=='table' and hero.地图格子 or nil
  local mp=type(actor)=='table' and actor.地图格子 or nil
  if hp and mp and type(hp.x)=='number' and type(hp.y)=='number' and type(mp.x)=='number' and type(mp.y)=='number' then
   if math.max(math.abs(hp.x-mp.x),math.abs(hp.y-mp.y))>16 then return false end
  end
  local wr=type(U)=='table' and U.窗口相关 or nil
  if type(wr)=='table' and type(wr.元素窗口)=='function' then
   pcall(wr.元素窗口,'采集')
   return true
  end
  return false
 end

 local function corpse_has_v301(actor)
  if not is_laishi() then return false end
  if type(actor)~='table' then return false end
  local U=get_U()
  local ev_obj=get_pub_event_obj(actor)
  local mname=get_monster_name(actor,ev_obj)
  if mname=='镖车' then return false end
  if GATHER_XP_MONSTERS[mname] then return true end
  if get_dig_table_entry(U,mname)~=nil then return true end
  local ex=type(ev_obj)=='table' and ev_obj.附加 or actor.附加
  return type(ex)=='table' and type(ex.挖取)=='table' and #ex.挖取>0
 end

 local function corpse_drop_v301(actor,drops)
  if not is_laishi() then return 0 end
  if type(actor)~='table' or type(drops)~='table' then return 0 end
  local U=get_U()
  local ev_obj=get_pub_event_obj(actor)
  local mname=get_monster_name(actor,ev_obj)
  if mname=='镖车' then return 0 end

  -- Clear pre-spawned 附加.挖取 immediately so dead bodies cannot be double-looted by digging.
  local saved_dig=nil
  local dig_holder=nil
  if type(ev_obj)=='table' and type(ev_obj.附加)=='table' and type(ev_obj.附加.挖取)=='table' and #ev_obj.附加.挖取>0 then
   saved_dig=ev_obj.附加.挖取
   dig_holder=ev_obj.附加
  elseif type(actor.附加)=='table' and type(actor.附加.挖取)=='table' and #actor.附加.挖取>0 then
   saved_dig=actor.附加.挖取
   dig_holder=actor.附加
  end
  if dig_holder then dig_holder.挖取={} end

  local added=0
  local list=get_dig_table_entry(U,mname)
  if list then
   local gather_lv=get_gather_level(U)
   local gly=get_env_val('Gly独')
   local wr=type(U)=='table' and U.窗口相关 or nil
   local mon_extra=(type(ev_obj)=='table' and type(ev_obj.属性)=='table' and type(ev_obj.属性.附加)=='table' and ev_obj.属性.附加)
    or (type(actor.属性)=='table' and type(actor.属性.附加)=='table' and actor.属性.附加)
    or nil
   local mlv=tonumber((type(mon_extra)=='table' and mon_extra.等级)
    or (type(actor.属性)=='table' and actor.属性.等级))
    or 15
   local fn_info=type(gly)=='table' and gly.取道具信息_名称 or nil
   local fn_roll=type(wr)=='table' and wr.全图窗口 or nil
   local jp_stats=S.__gm_corpse_jipin_stats_v336
   if type(jp_stats)~='table' then
    jp_stats={rolls=0,jipin=0,white=0,errors=0,last_err=nil}
    S.__gm_corpse_jipin_stats_v336=jp_stats
   end
   for i=1,#list do
    local row=list[i]
    local item_name=type(row)=='table' and row[1] or nil
    local denom=type(row)=='table' and tonumber(row[2]) or nil
    if type(item_name)=='string' and #item_name>0 and denom~=nil then
     local prob=calc_gather_drop_prob(denom,gather_lv)
     if prob>=1 or random_unit()<prob then
      local custom=nil
      if type(fn_info)=='function' or type(fn_info)=='table' then
       local ok_i,got=pcall(fn_info,item_name)
       if ok_i and type(got)=='table' then custom=got end
      end
      local item_cat=type(custom)=='table' and custom.分类 or nil
      if item_cat==nil and type(S.游戏道具组)=='table' then
       local raw_e=S.游戏道具组[item_name]
       if type(raw_e)=='table' then
        local raw_d=type(raw_e.数据)=='table' and raw_e.数据 or raw_e
        raw_d=type(raw_d.__数据)=='table' and raw_d.__数据 or raw_d
        item_cat=raw_d.分类
       end
      end
      if item_cat=='装备' and (type(fn_roll)=='function' or type(fn_roll)=='table') then
       jp_stats.rolls=jp_stats.rolls+1
       local ok_e,eq=pcall(fn_roll,item_name,mlv,nil,nil,mon_extra)
       if ok_e and type(eq)=='table' then
        custom=eq
        local aff_cnt=type(eq.附加)=='table' and tonumber(eq.附加.条数) or 0
        if aff_cnt and aff_cnt>0 then
         jp_stats.jipin=jp_stats.jipin+1
        else
         jp_stats.white=jp_stats.white+1
        end
       elseif not ok_e then
        jp_stats.errors=jp_stats.errors+1
        jp_stats.last_err=tostring(eq)
       end
      end
      local out=build_live_drop_item(item_name,custom)
      if out then
       if type(out.附加)=='table' and out.附加.品质~=nil then
        local q=math.floor(random_unit()*10)+1
        if q<1 then q=1 elseif q>10 then q=10 end
        out.附加.品质=q
        if type(out.价格)=='number' then
         out.价格=out.价格+q*10
        end
       end
       drops[#drops+1]={物品道具=out,掉落数量=1}
       added=added+1
      end
     end
    end
   end
  elseif saved_dig then
   -- Fallback if 岗位上的() table is unavailable
   local decrypt=get_env_val('文本加解密')
   local ss=S.script_setting
   local ss_tbl=type(ss)=='table' and ss.table or nil
   local g_tbl=G_ROOT.table
   local load_tbl=(type(ss_tbl)=='table' and ss_tbl.loadstring) or (type(g_tbl)=='table' and g_tbl.loadstring) or nil
   for i=1,#saved_dig do
    local raw=saved_dig[i]
    local item=nil
    if type(raw)=='table' then
     item=raw
    elseif type(raw)=='string' and #raw>0 and type(decrypt)=='function' and type(load_tbl)=='function' then
     local ok1,plain=pcall(decrypt,raw,'mir3zuobigou')
     if ok1 and type(plain)=='string' and #plain>0 then
      local ok2,parsed=pcall(load_tbl,plain)
      if ok2 and type(parsed)=='table' then item=parsed end
     end
    end
    if type(item)=='table' and item.名称~=nil then
     local out=build_live_drop_item(item.名称,item)
     if out then
      drops[#drops+1]={物品道具=out,掉落数量=1}
      added=added+1
     end
    end
   end
  end

  -- Award 采集 skill修炼经验 when killing 鸡/猪/牛/羊/狼
  award_gather_xp_if_eligible(U,actor,mname)
  return added
 end
 G_ROOT.__gm_corpse_has_v301=corpse_has_v301
 S.__gm_corpse_has_v301=corpse_has_v301
 G_ROOT.__gm_corpse_drop_v301=corpse_drop_v301
 S.__gm_corpse_drop_v301=corpse_drop_v301

 -- ============================================================================
 -- v1.301/v1.303/v1.340 Feature 2 & 3: Ranged assassin mercenary skill blink & projectile sync
 --   - Trigger: ANY adjacent alive enemy monster (Chebyshev dist <= 1)
 --   - Destination: behind the currently locked attack target (target.地图格子)
 --     at ring distance 2~4 (preferring walkable tile not adjacent to any enemy)
 --   - Ranged skills launch spinning weapon projectile, deferring both damage
 --     and skill hit effect animation (目标动画) to projectile arrival
 --   - v1.340 hit-timing fix (「来世续缘」 only):
 --     1. Impact triggers when spinning weapon reaches live target body edge
 --        (adaptive to target 模型大小/中心Y偏移 & weapon icon size, capped on
 --        close 1-cell throws so travel remains visible) instead of waiting for
 --        dist <= speed*dt at exact center pixel (~4..9 frames earlier).
 --     2. On projectile arrival, immediately flushes shot.raw() on the exact
 --        arrival frame (bypassing shot.skip and never waiting for shot.retired
 --        or merc hitstun 硬直), eliminating post-impact feedback lag while
 --        keeping original retire deadline & sustained DPS unchanged.
 --   - Re-wraps automatically if game_start (14/421 -> 14/420) resets prepare/step
 -- ============================================================================
 local MERC_BASIC='刺客普通攻击'
 local MERC_RETREAT_DIST={['蝉舞']=4,['盛开']=2,['白莲']=2,['红莲']=3,['月桂']=3}
 local MERC_HIT_FX_V341={['盛开_命中']=true,['白莲_命中']=true,['红莲_命中']=true,['月桂_命中']=true,['蝉舞_命中']=true}
 local merc_skill_resp_v341={action_orig=nil,action_wrap=nil,fx_orig=nil,fx_wrap=nil}
 local MERC_RING_SIDES={{-1,-1,1,0},{1,-1,0,1},{1,1,-1,0},{-1,1,0,-1}}
 local wrapped_prepare_v303=nil
 local orig_prepare_v303=nil
 local wrapped_step_v340=nil
 local orig_step_v340=nil

 local function merc_alive(a)
  return type(a)=='table' and not a.已经消失 and a.是否有效~=false and not a.del__
   and type(a.属性)=='table' and type(a.属性.hp)=='number' and a.属性.hp>0
 end

 local function merc_binding(item)
  if type(item)~='table' or item.分类~='装备' or item.子类~='武器' then return nil end
  local a=item.附加
  local b=type(a)=='table' and a.绑定技能 or nil
  if b==nil then return MERC_BASIC end
  return b
 end

 local function merc_weapon()
  local b=S.包裹物品组 and S.包裹物品组[397]
  return type(b)=='table' and b.拿起~=true and b.道具 or nil
 end

 local function merc_is_ranged(actor)
  local U=get_U()
  local m=U and U.佣兵对象
  local id=type(m)=='table' and m.id or nil
  if type(actor)~='table' or type(id)~='number' or id<=0 or actor.id~=id then return false end
  return merc_binding(merc_weapon())==MERC_BASIC and actor.绑定技能==MERC_BASIC
 end

 local function has_adjacent_enemy(actor,target)
  local p=actor.地图格子
  if not p then return false end
  if merc_alive(target) and target~=actor and target.所属阵营=='敌方' and not target.不可选中 and target.地图格子 then
   local q=target.地图格子
   if math.max(math.abs(p.x-q.x),math.abs(p.y-q.y))<=1 then
    return true
   end
  end
  local actors=S.屏幕事件组
  if type(actors)~='table' then return false end
  for _,e in pairs(actors) do
   if e~=actor and merc_alive(e) and e.所属阵营=='敌方' and not e.不可选中 and e.地图格子 then
    local q=e.地图格子
    if math.max(math.abs(p.x-q.x),math.abs(p.y-q.y))<=1 then
     return true
    end
   end
  end
  return false
 end

 local function is_retreat_tile_safe(x,y,actor)
  local actors=S.屏幕事件组
  if type(actors)~='table' then return true end
  for _,e in pairs(actors) do
   if e~=actor and merc_alive(e) and e.所属阵营=='敌方' and not e.不可选中 and e.地图格子 then
    local q=e.地图格子
    if math.max(math.abs(x-q.x),math.abs(y-q.y))<=1 then
     return false
    end
   end
  end
  return true
 end

 local function merc_live_dt()
  local d=tonumber(G_ROOT.dt)
  if type(d)=='number' and d==d and d>0 then return d end
  d=tonumber(get_env_val('dt'))
  if type(d)=='number' and d==d and d>0 then return d end
  return 0
 end

 local function install_merc_ranged_v301()
  local cur_p=G_ROOT.__gm_merc_visual_prepare_v255
  local cur_s=G_ROOT.__gm_merc_visual_step_v255
  if type(cur_p)=='function' and cur_p~=wrapped_prepare_v303 then
   orig_prepare_v303=cur_p
  end
  if type(cur_s)=='function' and cur_s~=wrapped_step_v340 then
   orig_step_v340=cur_s
  end
  if type(orig_prepare_v303)~='function' and type(orig_step_v340)~='function' then
   return false
  end
  if wrapped_prepare_v303==nil then
   wrapped_prepare_v303=function(state,public)
    if not is_laishi() then
     if type(orig_prepare_v303)=='function' then return orig_prepare_v303(state,public) end
     return
    end
    if type(state)~='table' or type(public)~='table' then return end
    local actor,target,cfg=state.施法者,state.目标,state.对象
    if type(cfg)~='table' or not merc_is_ranged(actor) or not merc_alive(target) or target==actor then
     return
    end
    if cfg.名称=='蝉舞' and actor.播放动作==true then
     actor.播放动作=false
    end
    local distance=MERC_RETREAT_DIST[cfg.名称]
    if distance and has_adjacent_enemy(actor,target) then
     local q=target.地图格子
     local p=actor.地图格子
     local dir_fn=get_env_val('取两点间方向')
     local qmap=get_env_val('Q_地图')
     if q and p and target.所属阵营=='敌方' and not target.不可选中
      and type(dir_fn)=='function' and type(qmap)=='table' and type(qmap.取格子信息)=='function' then
      local facing
      if target.方向~=nil then
       facing=(target.方向+3)%8+1
      else
       facing=dir_fn(p.x,p.y,q.x,q.y)
      end
      local first
      for i=0,7 do
       local side=MERC_RING_SIDES[math.floor(i/2)+1]
       local rx,ry=q.x+side[1]+side[3]*(i%2),q.y+side[2]+side[4]*(i%2)
       if dir_fn(q.x,q.y,rx,ry)==facing then first=i*distance; break end
      end
      if first~=nil then
       local pick_x,pick_y,fb_x,fb_y
       for i=0,8*distance-1 do
        local n=(first+i)%(8*distance)
        local side=MERC_RING_SIDES[math.floor(n/(2*distance))+1]
        local offset=n%(2*distance)
        local rx,ry=q.x+side[1]*distance+side[3]*offset,q.y+side[2]*distance+side[4]*offset
        if qmap.取格子信息(rx,ry,'障碍')==0 then
         if fb_x==nil then fb_x=rx; fb_y=ry end
         if is_retreat_tile_safe(rx,ry,actor) then
          pick_x=rx; pick_y=ry
          break
         end
        end
       end
       local bx,by=pick_x or fb_x,pick_y or fb_y
       local U=get_U()
       local merc=U and U.佣兵对象
       if bx~=nil and by~=nil and type(merc)=='table' and type(merc.瞬移)=='function' then
        merc.瞬移(bx,by)
        merc.方向=dir_fn(bx,by,q.x,q.y)
       end
      end
     end
    end
    -- Launch spinning weapon projectile & defer both damage and skill hit animation
    -- for basic ranged attack AND all 5 ranged assassin skills.
    if cfg.名称~=MERC_BASIC and not distance then return end
    local item=merc_weapon()
    if type(item)~='table' then return end
    local template=S.游戏道具组 and S.游戏道具组[item.名称]
    local image=item.地面图标 or (type(template)=='table' and template.地面图标)
    image=image or item.图标 or (type(template)=='table' and template.图标)
    if not image then return end
    local sys=get_env_val('Sys')
    local fireball=type(sys)=='table' and type(sys.get)=='function' and sys.get('skill','火球术') or nil
    local speed=type(fireball)=='table' and fireball.子弹速度
    if type(speed)~='number' or speed~=speed or speed<=0 or speed==math.huge then return end
    local original=state.伤害进度
    local offsets={}
    local first_dmg=type(original)=='table' and original[1] or nil
    if type(first_dmg)~='number' then return end
    local retire=math.max(first_dmg,state.命中动画延迟 or 0)
    for i,v in ipairs(original) do
     offsets[i]=v-first_dmg
     retire=math.max(retire,v)
     original[i]=math.huge
    end
    local shot={
     image=image,
     target=target,
     launch=math.max(0,state.起手动画延迟 or 0),
     speed=speed*1.2,
     retire=retire,
     offsets=offsets,
     raw=public.刷新,
     elapsed=0,
    }
    state.命中动画延迟=math.huge
    state.__gm_merc_visual_v255=shot
    public.刷新=function()
     shot.elapsed=shot.elapsed+merc_live_dt()
     local done
     if shot.flushed_this_frame then
      shot.flushed_this_frame=false
      done=(state.完成==true)
     else
      done=shot.raw()
     end
     if shot.cancelled or (done and not state.伤害产生_已结束) then
      shot.cancelled=true
      return true
     end
     if shot.elapsed>=shot.retire and state.起手动画_已播放 then
      if not done then shot.retired=true; shot.skip=true end
      return true
     end
     return false
    end
   end
  end
  if wrapped_step_v340==nil then
   wrapped_step_v340=function(state)
    if not is_laishi() then
     if type(orig_step_v340)=='function' then return orig_step_v340(state) end
     return
    end
    local shot=type(state)=='table' and state.__gm_merc_visual_v255 or nil
    if not shot then return end
    local actor,target=state.施法者,shot.target
    if shot.cancelled or not merc_alive(target) or not merc_alive(actor) then
     shot.cancelled=true
     state.完成=true
     return
    end
    if shot.arrived then
     if not shot.released then
      shot.released=true
      state.命中动画延迟=(state.延迟dt or 0)-1e-9
      for i,offset in ipairs(shot.offsets) do
       state.伤害进度[i]=(state.延迟dt or 0)+offset-1e-9
      end
     end
     return
    end
    if shot.sent or (state.延迟dt or 0)<shot.launch then return end
    local factory=G_ROOT.__gm_merc_visual_factory_v255
    if type(factory)~='function' then
     if type(orig_step_v340)=='function' then return orig_step_v340(state) end
     return
    end
    local ax_m=type(actor.地图坐标)=='table' and actor.地图坐标 or nil
    local tx_m=type(target.地图坐标)=='table' and target.地图坐标 or nil
    if not ax_m or not tx_m then
     shot.cancelled=true
     state.完成=true
     return
    end
    shot.sent=true
    local a_attr=type(actor.属性)=='table' and actor.属性 or nil
    local t_attr=type(target.属性)=='table' and target.属性 or nil
    local a_scale=(a_attr and tonumber(a_attr.模型大小)) or 1
    if a_scale<=0 or a_scale~=a_scale then a_scale=1 end
    local a_cy=(a_attr and tonumber(a_attr.中心Y偏移)) or 0
    if a_cy<0 or a_cy~=a_cy then a_cy=0 end
    local t_scale=(t_attr and tonumber(t_attr.模型大小)) or 1
    if t_scale<=0 or t_scale~=t_scale then t_scale=1 end
    local t_cy=(t_attr and tonumber(t_attr.中心Y偏移)) or 0
    if t_cy<0 or t_cy~=t_cy then t_cy=0 end
    local x=(ax_m.x or 0)+(actor.锚点x or 0)
    local y=(ax_m.y or 0)+(actor.锚点y or 0)-a_cy*a_scale
    local tx=(tx_m.x or 0)+(target.锚点x or 0)
    local ty=(tx_m.y or 0)+(target.锚点y or 0)-t_cy*t_scale
    local init_dx=tx-x
    local init_dy=ty-y
    local init_dist=math.sqrt(init_dx*init_dx+init_dy*init_dy)
    -- Adaptive body-edge + weapon-edge impact radius (capped at 45% of launch distance
    -- so close 1-cell throws still travel visibly across multiple frames).
    local img_w=(type(shot.image)=='table' and tonumber(shot.image.宽度)) or 24
    local img_h=(type(shot.image)=='table' and tonumber(shot.image.高度)) or 24
    if img_w<=0 or img_w~=img_w then img_w=24 end
    if img_h<=0 or img_h~=img_h then img_h=24 end
    local weapon_r=math.max(8,math.min(24,math.max(img_w,img_h)*0.4))
    local body_r=math.max(24,math.min(64,math.max(26*t_scale,t_cy*t_scale*0.65)))
    local eff_r=math.min(body_r+weapon_r,init_dist*0.45)
    shot.hit_radius=eff_r
    local elapsed=0
    local ticks=0
    local function visual_tick(_,__,info)
     if shot.cancelled or (state.完成 and not state.伤害产生_已结束) or not merc_alive(target) or not merc_alive(actor) then
      info.命中=true
      shot.cancelled=true
      state.完成=true
      return
     end
     local delta=merc_live_dt()
     if delta<=0 then return end
     elapsed=elapsed+delta
     ticks=ticks+1
     info.__gm_spin_v255=elapsed*math.pi*24
     if elapsed>10 then
      info.命中=true
      shot.cancelled=true
      state.完成=true
      return
     end
     local tm=type(target.地图坐标)=='table' and target.地图坐标 or nil
     if tm then
      local ta=type(target.属性)=='table' and target.属性 or nil
      local sc=(ta and tonumber(ta.模型大小)) or t_scale
      if sc<=0 or sc~=sc then sc=1 end
      local cy=(ta and tonumber(ta.中心Y偏移)) or t_cy
      if cy<0 or cy~=cy then cy=0 end
      local ltx=(tm.x or 0)+(target.锚点x or 0)
      local lty=(tm.y or 0)+(target.锚点y or 0)-cy*sc
      local bx=tonumber(info.坐标x) or x
      local by=tonumber(info.坐标y) or y
      local dx=ltx-bx
      local dy=lty-by
      local cur_dist=math.sqrt(dx*dx+dy*dy)
      local spd=tonumber(info.移动速度) or shot.speed
      local step_d=spd*delta
      if cur_dist<=step_d or (ticks>=2 and cur_dist<=eff_r+step_d) then
       info.命中=true
       return
      end
     end
    end
    local opts={技能名称=state.对象.名称,渐入=0,渐出=0,穿透模式=0,发射起点=0,子弹射程=800}
    local bullet=factory(x,y,tx,ty,shot.speed,actor,target,'图片',shot.image,false,visual_tick,{},nil,'敌方',0,opts)
    local update,ended,destroy=bullet.更新,bullet.已经消失,bullet.销毁
    bullet.更新=function()
     update()
     if ended() and not shot.cancelled then shot.arrived=true end
     if shot.arrived and not shot.cancelled and not state.完成 then
      shot.skip=false
      if not shot.retired then shot.flushed_this_frame=true end
      shot.raw()
     elseif shot.retired and not state.完成 then
      if shot.skip then shot.skip=false else shot.raw() end
     end
    end
    bullet.已经消失=function() return ended() and (state.完成 or shot.cancelled) end
    bullet.销毁=function() shot.cancelled=true; state.完成=true; destroy() end
    local sys=get_env_val('Sys')
    if type(sys)=='table' and type(sys.add)=='function' then
     sys.add('屏幕子弹',bullet)
    end
   end
  end
  if type(orig_prepare_v303)=='function' then
   G_ROOT.__gm_merc_visual_prepare_v255=wrapped_prepare_v303
   S.__gm_merc_visual_prepare_v301=wrapped_prepare_v303
  end
  if type(orig_step_v340)=='function' then
   G_ROOT.__gm_merc_visual_step_v255=wrapped_step_v340
   S.__gm_merc_visual_step_v340=wrapped_step_v340
  end
  return true
 end
 install_merc_ranged_v301()
 S.__gm_install_merc_ranged_v301=install_merc_ranged_v301

 -- ============================================================================
 -- v1.341: Mercenary ranged skill responsiveness fix (「来世续缘」 only)
 --   1. Magic_04.empak <技能>_命中 (盛开/白莲/红莲/月桂/蝉舞): strip leading
 --      invisible 4x4/placeholder blank frames into a fresh key copy, reset
 --      延迟时间=0, tighten 播放速度=0.65, and pre-prime frame 1 via 置当前帧.
 --   2. Ranged merc skill cast action (跳斩/跳刺): scale with 攻击速度 matching
 --      横切 (~24f at high attack speed instead of hardcoded 0.5 / ~41f),
 --      leaving melee two-handed assassin and 「前尘忆梦」 untouched.
 -- ============================================================================
 local function install_merc_skill_resp_v341()
  local ev_cls=G_ROOT.类_事件
  if type(ev_cls)=='table' and type(ev_cls.播放指定动作)=='function'
   and ev_cls.播放指定动作~=merc_skill_resp_v341.action_wrap then
   merc_skill_resp_v341.action_orig=ev_cls.播放指定动作
   if merc_skill_resp_v341.action_wrap==nil then
    merc_skill_resp_v341.action_wrap=function(self,action,mode,speed,cb)
     local orig=merc_skill_resp_v341.action_orig
     if is_laishi() and (action=='跳斩' or action=='跳刺')
      and type(speed)=='number' and speed==speed and speed>0
      and merc_is_ranged(self) then
      local attr=type(self.属性)=='table' and self.属性 or nil
      local atk_spd=(attr and tonumber(attr.攻击速度)) or 10
      if atk_spd~=atk_spd then atk_spd=10 end
      local bonus=atk_spd-10
      if bonus<0 then bonus=0 elseif bonus>4 then bonus=4 end
      local scaled=(0.8-bonus/10)*0.72
      if scaled<speed then speed=scaled end
     end
     if type(orig)=='function' then return orig(self,action,mode,speed,cb) end
    end
   end
   ev_cls.播放指定动作=merc_skill_resp_v341.action_wrap
  end
  local fx_cls=G_ROOT.特效类
  if type(fx_cls)=='table' and type(fx_cls.初始化)=='function'
   and fx_cls.初始化~=merc_skill_resp_v341.fx_wrap then
   merc_skill_resp_v341.fx_orig=fx_cls.初始化
   if merc_skill_resp_v341.fx_wrap==nil then
    merc_skill_resp_v341.fx_wrap=function(self,...)
     local orig=merc_skill_resp_v341.fx_orig
     local r1,r2,r3
     if type(orig)=='function' then r1,r2,r3=orig(self,...) end
     if is_laishi() and type(self)=='table'
      and MERC_HIT_FX_V341[self.动作标识]
      and type(self.特效文件)=='string'
      and string.find(self.特效文件,'Magic_04',1,true) then
      local anim=self.特效动画
      local cfg=self.动画配置
      if type(cfg)=='table' and type(cfg.key)=='table' and #cfg.key>0 then
       local orig_key=cfg.key
       local pak_info=nil
       if type(anim)=='table' then
        if type(anim.动画资源)=='table' and type(anim.动画资源.PAK信息组)=='table' then
         pak_info=anim.动画资源.PAK信息组
        elseif type(anim.PAK信息组)=='table' then
         pak_info=anim.PAK信息组
        end
       end
       if type(pak_info)=='table' then
        local start_idx=1
        while start_idx<#orig_key do
         local fi=pak_info[orig_key[start_idx]]
         local blank=false
         if type(fi)=='table' then
          local fw=tonumber(fi.帧宽) or 0
          local fh=tonumber(fi.帧高) or 0
          local sz=tonumber(fi.图片大小) or 0
          if (fw>0 and fw<=4 and fh>0 and fh<=4) or (sz>0 and sz<=256) then
           blank=true
          end
         end
         if blank then start_idx=start_idx+1 else break end
        end
        if start_idx>1 then
         local trimmed={}
         for i=start_idx,#orig_key do
          trimmed[#trimmed+1]=orig_key[i]
         end
         cfg.key=trimmed
         self.总帧数=#trimmed
        end
       end
       self.延迟时间=0
       if type(self.播放速度)~='number' or self.播放速度~=self.播放速度 or self.播放速度<=0 or self.播放速度>0.65 then
        self.播放速度=0.65
       end
       if type(anim)=='table' and type(anim.置当前帧)=='function' and cfg.key[1]~=nil then
        pcall(anim.置当前帧,anim,cfg.key[1])
       end
      end
     end
     return r1,r2,r3
    end
   end
   fx_cls.初始化=merc_skill_resp_v341.fx_wrap
  end
  return true
 end
 install_merc_skill_resp_v341()
 S.__gm_install_merc_skill_resp_v341=install_merc_skill_resp_v341
 S.__gm_merc_skill_resp_v341=merc_skill_resp_v341

 -- ============================================================================
 -- v1.332: Mercenary single-handed ranged weapon 「（远程）」 display tag fix
 --   - Pure Merc ranged weapons (职业要求=='刺客' and 绑定技能=='刺客普通攻击'):
 --     always show 「（远程）」 (all 15 pure Merc single-handed ranged weapons).
 --   - Pure Merc two-handed melee weapons (绑定技能=='刺客双手攻击'):
 --     never show 「（远程）」.
 --   - Hero / general weapons (职业要求~='刺客', incl. 7 装备通用=0 weapons such as
 --     精灵骸骨 / 拍拍手 / 纯净的白灵之刃 / ...): NEVER show 「（远程）」 on ground,
 --     in Hero bag, or in Hero equip slots; ONLY show 「（远程）」 when placed inside
 --     Mercenary slots (333..410). Strip stale 「（远程）」 when not wanted.
 --   - 「前尘忆梦」 untouched: delegates to original __gm_merc_name_v253.
 -- ============================================================================
 local RANGED_TAG_V332='（远程）'
 local wrapped_merc_name_v332=nil
 local orig_merc_name_v332=nil
 local merc_name_bag_synced_ref_v332=nil
 local merc_name_need_bag_refresh_v332=true

 local function strip_ranged_tag_v332(name)
  if type(name)~='string' then return name end
  local tlen=#RANGED_TAG_V332
  if #name>=tlen and string.sub(name,-tlen)==RANGED_TAG_V332 then
   return string.sub(name,1,#name-tlen)
  end
  return name
 end

 local function item_job_req_v332(item)
  if type(item)~='table' then return nil end
  local job=item.职业要求
  if job~=nil then return job end
  local nm=item.名称
  if type(nm)=='string' and type(S.游戏道具组)=='table' then
   local entry=S.游戏道具组[nm]
   if type(entry)=='table' then
    local d=type(entry.数据)=='table' and entry.数据 or entry
    d=type(d.__数据)=='table' and d.__数据 or d
    return d.职业要求
   end
  end
  return nil
 end

 local function install_merc_name_v332()
  local cur_g=G_ROOT.__gm_merc_name_v253
  local ss=S.script_setting
  local cur_s=type(ss)=='table' and ss.__gm_merc_name_v253 or nil
  if wrapped_merc_name_v332~=nil and cur_g==wrapped_merc_name_v332
   and (type(ss)~='table' or cur_s==wrapped_merc_name_v332) then
   return true
  end
  local orig=nil
  if type(cur_g)=='function' and cur_g~=wrapped_merc_name_v332 then
   orig=cur_g
  elseif type(cur_s)=='function' and cur_s~=wrapped_merc_name_v332 then
   orig=cur_s
  else
   orig=orig_merc_name_v332
  end
  if type(orig)~='function' then return false end
  orig_merc_name_v332=orig
  local function merc_name_v332(item,display_name,slot_id)
   if not is_laishi() then
    return orig(item,display_name,slot_id)
   end
   if type(display_name)~='string' then return display_name end
   if type(item)~='table' or item.分类~='装备' or item.子类~='武器' then
    return display_name
   end
   local bind=merc_binding(item)
   local job=item_job_req_v332(item)
   local ex=type(item.附加)=='table' and item.附加 or nil
   local is_pure_merc_ranged=(job=='刺客' and bind==MERC_BASIC)
   local in_merc_slot=(type(slot_id)=='number' and slot_id>=333 and slot_id<=410)
   local is_merc_usable_ranged=(bind==MERC_BASIC and (job=='刺客' or (type(ex)=='table' and ex.装备通用~=nil)))
   local want_tag=is_pure_merc_ranged or (in_merc_slot and is_merc_usable_ranged)
   if not want_tag then
    return strip_ranged_tag_v332(display_name)
   end
   local tlen=#RANGED_TAG_V332
   if #display_name>=tlen and string.sub(display_name,-tlen)==RANGED_TAG_V332 then
    return display_name
   end
   return display_name..RANGED_TAG_V332
  end
  wrapped_merc_name_v332=merc_name_v332
  G_ROOT.__gm_merc_name_v253=merc_name_v332
  if type(ss)=='table' then ss.__gm_merc_name_v253=merc_name_v332 end
  S.__gm_merc_name_v332=merc_name_v332
  return true
 end
 install_merc_name_v332()
 S.__gm_install_merc_name_v332=install_merc_name_v332

 local function refresh_non_merc_weapon_tooltips_v332()
  if not is_laishi() then return 0 end
  local bag=S.包裹物品组
  if type(bag)~='table' then return 0 end
  local count=0
  for slot_id,cell in pairs(bag) do
   if type(slot_id)=='number' and type(cell)=='table' and type(cell.道具)=='table' then
    local item=cell.道具
    if item.分类=='装备' and item.子类=='武器' then
     local in_merc=(slot_id>=333 and slot_id<=410)
     if not in_merc then
      local job=item_job_req_v332(item)
      if job~='刺客' then
       local changed=false
       if type(item.显示名)=='string' then
        local stripped=strip_ranged_tag_v332(item.显示名)
        if stripped~=item.显示名 then
         item.显示名=stripped
         changed=true
        end
       end
       local ex=type(item.附加)=='table' and item.附加 or nil
       if changed or (type(ex)=='table' and ex.绑定技能==MERC_BASIC) or is_hero_merc_shared_ranged_v333(item) then
        pcall(refresh_slot_tooltip_v322,slot_id,false)
        count=count+1
       end
      end
     elseif is_hero_merc_shared_ranged_v333(item) then
      pcall(refresh_slot_tooltip_v322,slot_id,false)
      count=count+1
     end
    end
   end
  end
  return count
 end
 S.__gm_refresh_non_merc_weapon_tooltips_v332=refresh_non_merc_weapon_tooltips_v332

 -- ============================================================================
 -- v1.335: Long-press ranged auto-cast UX optimization (「来世续缘」 only)
 --   Wraps Hero.__gm_repeat_control_v229 without modifying module 26:
 --   1. Clicking while hovering friendly units (Mercenary / Summons, 所属阵营=='友方')
 --      NO LONGER cancels auto-cast.
 --   2. Opening UI windows (背包/仓库/商店/交易/设置/存档/读档/对话/菜单 or input focus)
 --      NO LONGER cancels auto-cast.
 --   3. Non-hotbar keys (Tab/Shift/Ctrl/R/Space/B/F/C/M/etc.) NO LONGER cancel
 --      auto-cast — ONLY ESC (VK_ESCAPE = 27) cancels.
 --   4. 「前尘忆梦」 delegates 100% untouched to original m26/88.
 -- ============================================================================
 local repeat_state_v335={
  orig_fn=nil,
  wrapped_fn=nil,
 }
 S.__gm_repeat_state_v335=repeat_state_v335

 local function install_repeat_control_v335()
  local hero=S.Hero or S.控制对象
  if type(hero)~='table' then return false end
  local cur=hero.__gm_repeat_control_v229
  if type(cur)~='function' then return false end
  if cur==repeat_state_v335.wrapped_fn then return true end
  local orig=cur
  if repeat_state_v335.orig_fn==nil then
   repeat_state_v335.orig_fn=orig
  end
  local function repeat_control_v335(self,mode,tag,message)
   if not is_laishi() then
    return orig(self,mode,tag,message)
   end
   if mode=='probe' or mode=='log' then
    return orig(self,mode,tag,message)
   end
   local state=self.__gm_repeat_skill_v229
   if mode=='cancel' and not state then return end
   local E=G_ROOT.Ae冻集
   if type(E)~='table' then return end
   local L=G_ROOT.L常量 or {}
   local eng=G_ROOT.引擎
   local sys=get_env_val('Sys') or G_ROOT.Sys
   local delta=get_env_val('dt')
   if type(delta)~='number' then delta=0 end
   local focused=not not E.屏幕焦点
   local left,right=L.键_鼠标左,L.键_鼠标右
   local has_ev=(type(eng)=='table' and type(eng.取按键事件)=='function')
   local has_down=(type(eng)=='table' and type(eng.取按键按下)=='function')
   local mouse=focused and has_ev and ((left and eng:取按键事件(left)) or (right and eng:取按键事件(right)))
   local key_alt=L.键_ALT or 18
   local key_shift=L.键_SHIFT or 16
   local key_ctrl=L.键_CTRL or 17
   local key_esc=L.键_ESC or L.键_退出 or 27
   local alt=focused and has_ev and key_alt and eng:取按键事件(key_alt)
   if not state then
    local ok,logger=false,nil
    if type(sys)=='table' and type(sys.get)=='function' then
     ok,logger=pcall(sys.get,'__gm_diag_checkpoint_v159')
    end
    local ae=G_ROOT.Ae冻
    state={
     logger=ok and type(logger)=='function' and logger or nil,
     log_left=240,pulse=0,idle_reports=0,
     down={},blocked=true,phase=0,elapsed=0,
     map=G_ROOT.Q_地图,mapid=type(ae)=='table' and ae.地图id or nil,
    }
    self.__gm_repeat_skill_v229=state
    self:__gm_repeat_control_v229('log','ready','entry=v335 hero='..tostring(self.id)
     ..' camera='..tostring(E.镜头ID)..' dt='..tostring(delta)..' slots='..tostring(#(E.快捷事件组 or {})))
   end
   local focus_return=focused and state.focused==false
   state.focused=focused
   state.probe_age=(state.probe_age or 0)+(type(delta)=='number' and delta>=0 and math.min(delta,3) or 0)
   if state.probe_order and state.probe_age-(state.probe_snapshot_age or 0)>=5 then
    state.probe_snapshot_age=state.probe_age
    if type(state.logger)=='function' and #state.probe_order>0 then
     state.probe_snapshot_index=((state.probe_snapshot_index or 0)%#state.probe_order)+1
     pcall(state.logger,'repeat.skill_snapshot',state.probe_samples[state.probe_order[state.probe_snapshot_index]])
    end
   end
   local focus=E.鼠标焦点事件对象
   -- v1.335: Clicking friendly Mercenary / Summons (所属阵营=='友方') no longer cancels auto-cast
   local combat_focus=type(focus)=='table' and (focus.所属阵营=='敌方' or focus.所属阵营=='友方')
   local ae=G_ROOT.Ae冻
   local qmouse=G_ROOT.Q_鼠标
   local reason
   if mode=='cancel' then reason='map_cleanup'
   elseif mouse and (E.UI焦点 or (type(focus)=='table' and not combat_focus)) then reason='mouse_interaction'
   elseif E.游戏暂停 then reason='paused'
   elseif E.逻辑跳过 or (E.逻辑暂停 or 0)>0 then reason='logic_pause'
   elseif E.镜头ID~=self.id then reason='camera'
   elseif self.已经死亡 or not self.属性 or self.属性.hp<=0 then reason='dead'
   elseif self.属性.禁攻击 then reason='attack_disabled'
   elseif not self.剧情表 or #self.剧情表~=0 then reason='scripted'
   elseif qmouse and qmouse.被占用 then reason='drag_item'
   elseif state.map~=G_ROOT.Q_地图 or state.mapid~=(type(ae)=='table' and ae.地图id or nil) then reason='map_changed'
   elseif type(delta)~='number' or delta<0 or (focused and not focus_return and delta>3) then reason='frame_delta' end
   local recovering=(self.硬直 or 0)>0
   local safe=(reason==nil)
   local entries=E.快捷事件组 or {}
   local any,pressed,candidate,active_entry=false,false,nil,nil
   for i=1,#entries do
    local entry=entries[i]
    local key=entry.键值
    if type(key)=='number' and key>0 then
     local down=focused and has_ev and eng:取按键事件(key) and true or false
     local previous_down=state.down[key]
     local edge=down and not previous_down and not focus_return
     state.down[key]=down
     any=any or down
     local info=self.技能信息 and self.技能信息[entry.绑定技能]
     if edge and info and key~=9 and key~=key_alt and key~=key_shift and key~=key_ctrl
      and key~=81 and key~=87 and key~=69 and key~=82 and key~=86 then
      pressed=true
     end
     local skill=info and info.对象
     local eligible=(down or state.entry==entry) and skill and info.可用~=false and skill.施放位置=='目标'
      and skill.目标类型=='敌方' and type(skill.穿透模式)=='number' and skill.穿透模式<=0
      and type(skill.施法距离)=='number' and skill.施法距离>1
     if eligible then
      if type(skill.发射数量)~='number' or skill.发射数量>1
       or type(skill.作用范围)~='table' then eligible=false end
      if eligible then
       for direction=1,8 do
        local range=skill.作用范围[direction]
        if type(range)~='table' or #range>1 then eligible=false; break end
       end
      end
     end
     if down and info then state.probe_key=key; self:__gm_repeat_control_v229('probe',entry.绑定技能,reason) end
     if edge or (previous_down and not down) then
      self:__gm_repeat_control_v229('log','key','key='..key..' down='..tostring(down)
       ..' skill='..tostring(entry.绑定技能)..' eligible='..tostring(not not eligible)
       ..' usable='..tostring(info and info.可用)..' blocked='..tostring(state.blocked)
       ..' position='..tostring(skill and skill.施放位置)..' target='..tostring(skill and skill.目标类型)
       ..' distance='..tostring(skill and skill.施法距离)..' pierce='..tostring(skill and skill.穿透模式)
       ..' projectiles='..tostring(skill and skill.发射数量))
     end
     if eligible and type(entry.事件)=='function' then
      if down then
       if candidate and candidate~=entry then safe=false; reason='multiple_keys' end
       candidate=entry
      end
      if state.entry==entry and state.key==key and state.name==entry.绑定技能 then active_entry=entry end
     end
    end
   end
   -- v1.335: Opening UI windows (背包/仓库/商店/交易/设置/存档/读档/对话/菜单 or input focus)
   --         NO LONGER cancels auto-cast.
   -- v1.335: Non-hotbar keys (Tab/Shift/Ctrl/R/Space/etc.) NO LONGER cancel auto-cast; ONLY ESC cancels.
   if safe and focused and not focus_return then
    local esc_pressed=(has_down and eng:取按键按下(key_esc)) or (has_ev and eng:取按键事件(key_esc))
    if esc_pressed then
     safe=false
     reason='esc_key'
    end
   end
   if state.active and pressed then safe=false; reason='skill_key' end
   if state.active and not active_entry then safe=false; reason=reason or 'binding_or_skill' end
   state.pulse=state.pulse+(type(delta)=='number' and delta>=0 and math.min(delta,0.5) or 0)
   if state.pulse>=5 and (any or state.active or state.idle_reports<4) then
    state.pulse=0; state.idle_reports=state.idle_reports+1
    if type(state.logger)~='function' and type(sys)=='table' and type(sys.get)=='function' then
     local ok,logger=pcall(sys.get,'__gm_diag_checkpoint_v159')
     if ok and type(logger)=='function' then state.logger=logger end
    end
    self:__gm_repeat_control_v229('log','pulse','active='..tostring(state.active)..' held='..tostring(any)
     ..' blocked='..tostring(state.blocked)..' reason='..tostring(reason)..' dt='..tostring(delta)
     ..' camera='..tostring(E.镜头ID)..'/'..tostring(self.id)..' slots='..#entries
     ..' mouse_ui='..tostring(E.UI焦点)..' mouse_target='..tostring(type(focus)=='table' and focus.id)
     ..' mouse_faction='..tostring(type(focus)=='table' and focus.所属阵营)
     ..' stiffness='..tostring(self.硬直)..' forbidden='..tostring(self.属性 and self.属性.禁攻击))
   end
   if not safe then
    if state.active or (any and state.reason~=reason) then
     self:__gm_repeat_control_v229('log',state.active and 'stop' or 'blocked','reason='..tostring(reason)
      ..' key='..tostring(state.key)..' skill='..tostring(state.name)
      ..' mouse_ui='..tostring(E.UI焦点)..' mouse_target='..tostring(type(focus)=='table' and focus.id)
      ..' mouse_faction='..tostring(type(focus)=='table' and focus.所属阵营)
      ..' stiffness='..tostring(self.硬直)..' forbidden='..tostring(self.属性 and self.属性.禁攻击))
    end
    state.reason=reason
    if state.pending and self.下次技能==state.pending then
     self.下次技能=nil
     if self.__gm_queued_skill_v155==state.pending then
      self.__gm_queued_skill_v155=nil; self.__gm_queued_target_v155=nil
     end
    end
    state.pending=nil; state.active=false; state.entry=nil
    state.candidate=nil; state.started=nil; state.blocked=true
    state.map=G_ROOT.Q_地图; state.mapid=type(ae)=='table' and ae.地图id or nil
    return
   end
   state.reason=nil
   if state.blocked then
    if not any then state.blocked=false end
    return
   end
   if state.active then
    if mouse or self.抵达目标点==false then
     if state.pending and self.下次技能==state.pending then
      self.下次技能=nil
      if self.__gm_queued_skill_v155==state.pending then
       self.__gm_queued_skill_v155=nil; self.__gm_queued_target_v155=nil
      end
     end
     state.pending=nil
    end
    state.phase=(state.phase+delta*0.6)%1
    state.elapsed=state.elapsed+delta
    local info=self.技能信息 and self.技能信息[state.name]
    if not recovering and not any and not mouse and self.抵达目标点~=false and state.elapsed>=0.1 then
     state.elapsed=state.elapsed%0.1
     if info and not info.开始CD效果 and info.可触发~=false then
      local before=self.下次技能
      state.requests=state.requests+1
      if state.requests<=3 or state.requests%20==0 then
       self:__gm_repeat_control_v229('log','cast','request='..state.requests..' key='..state.key..' skill='..tostring(state.name))
      end
      active_entry.事件(2)
      if self.下次技能~=before and self.下次技能==state.name then state.pending=self.下次技能 end
     end
    end
   elseif candidate then
    if state.candidate~=candidate then
     state.candidate=candidate; state.started=0; state.hold_bucket=-1
     self:__gm_repeat_control_v229('log','hold','key='..candidate.键值..' skill='..tostring(candidate.绑定技能)..' seconds=0')
    else
     state.started=state.started+delta
     local bucket=math.floor(state.started*2)
     if bucket~=state.hold_bucket then
      state.hold_bucket=bucket
      self:__gm_repeat_control_v229('log','hold','key='..candidate.键值..' skill='..tostring(candidate.绑定技能)..' seconds='..tostring(state.started))
     end
     if state.started+1e-9>=1 then
      state.active=true; state.entry=candidate; state.key=candidate.键值
      state.name=candidate.绑定技能; state.phase=0; state.elapsed=0
      state.border_logged=false; state.border_probe=false; state.requests=0
      self:__gm_repeat_control_v229('log','start','key='..state.key..' skill='..tostring(state.name)..' seconds='..tostring(state.started))
     end
    end
   else
    state.candidate=nil; state.started=nil
   end
  end
  repeat_state_v335.wrapped_fn=repeat_control_v335
  hero.__gm_repeat_control_v229=repeat_control_v335
  return true
 end
 install_repeat_control_v335()
 S.__gm_install_repeat_control_v335=install_repeat_control_v335

 -- ============================================================================
 -- v1.336 Ground Drop Label Color for Ordinary Materials (「来世续缘」 only)
 --   - Wraps 地图物品类.初始化 (m76/1) so the 36 ORDINARY_MOB_MATERIALS render
 --     white (-1 / 0xFFFFFFFF) on ground drop, matching coins/potions/1-3级 books.
 --   - Restores item.颜色值 immediately after 地图物品类.初始化 so bag/tooltip/
 --     auto-sell colors remain 100% unchanged, and sets
 --     ground.__gm_ground_label_color_v287 = -1 so partial stack pickups preserve
 --     white as well.
 --   - Boss/rare/quest/enchant/gem materials, ores, and equipment keep original
 --     colors. 「前尘忆梦」 delegates 100% untouched.
 -- ============================================================================
 local ground_init_state_v336={orig_fn=nil,wrapped_fn=nil}

 local function is_ordinary_material_v336(item)
  if type(item)~='table' then return false end
  local nm=item.名称
  if type(nm)~='string' or #nm==0 then return false end
  if ORDINARY_MOB_MATERIALS[nm] then return true end
  if string.sub(nm,1,1)=='Q' and ORDINARY_MOB_MATERIALS[string.sub(nm,2)] then return true end
  return false
 end

 local function install_ground_color_v336()
  local cls=G_ROOT.地图物品类
  if type(cls)~='table' or type(cls.初始化)~='function' then return false end
  if cls.初始化==ground_init_state_v336.wrapped_fn then return true end
  local orig_init=cls.初始化
  ground_init_state_v336.orig_fn=orig_init
  local function wrapped_init(self,item,x,y,count,mode,...)
   if not is_laishi() or not is_ordinary_material_v336(item) then
    return orig_init(self,item,x,y,count,mode,...)
   end
   local raw_item=unproxy(item)
   local prev_color=type(raw_item)=='table' and raw_item.颜色值 or nil
   local patched=false
   if type(raw_item)=='table' then
    raw_item.颜色值=-1
    patched=true
   end
   local ok_i,r1,r2,r3=pcall(orig_init,self,item,x,y,count,mode,...)
   if patched then
    raw_item.颜色值=prev_color
    if type(self)=='table' and type(self.物品)=='table' then
     local raw_self_item=unproxy(self.物品)
     if type(raw_self_item)=='table' and raw_self_item~=raw_item then
      raw_self_item.颜色值=prev_color
     end
    end
   end
   if type(self)=='table' then
    self.__gm_ground_label_color_v287=-1
   end
   if not ok_i then error(r1,0) end
   return r1,r2,r3
  end
  ground_init_state_v336.wrapped_fn=wrapped_init
  cls.初始化=wrapped_init
  return true
 end
 install_ground_color_v336()
 S.__gm_install_ground_color_v336=install_ground_color_v336
 S.__gm_is_ordinary_material_v336=is_ordinary_material_v336


 -- ============================================================================
 -- v1.343 Dual-Layer WAL Fast-Save & 3-Second MMO Continuous Auto-Save
 -- Scope: 「来世续缘」 ONLY (「前尘忆梦」 completely untouched).
 --   - Eliminates 594-774ms save freeze by routing in-game GameDate/*.dat saves
 --     (manual [Save], native triggers, and 3s continuous auto-save) through a
 --     frame-sliced GMWAL1 tagged-stream serializer (<=3ms/frame budget, zero
 --     sort_table, zero blocking 核心.RC4, zero LuaJIT 65k loadstring limit).
 --   - Atomic snapshot of mutable items/skills/hero/buffs/CDs on frame 0;
 --     atomic .wal.tmp -> .wal replace; bound to underlying .dat 24-char MD5
 --     (base_md5) + full payload MD5 checksum.
 --   - Skips redundant disk writes while AFK (unchanged payload MD5).
 --   - m14/256 recovers validated .wal on crash/Alt+F4/power-loss and falls
 --     back seamlessly to vanilla .dat if missing/corrupt/mismatched.
 --   - Gly独.结束游戏 flushes ONE synchronous vanilla m14/253 save to .dat and
 --     removes .wal on normal Quit Game for 100% vanilla compatibility.
 -- ============================================================================
 S.__gm_wal_boot_v347=(function(S,G_ROOT,get_env_val,get_U,is_laishi,unproxy,now_ms)
 local WAL_INTERVAL_MS=3000
 local WAL_SLICE_BUDGET_MS=3
 local WAL_CHECK_STRIDE=64
 local WAL_MAGIC='GMWAL1'

 local wal_state_v343={
  orig_save_load=nil,
  wrapped_save_load=nil,
  native_autosaves_suppressed=0,
  force_vanilla=false,
  flushing_exit=false,
  next_save_manual=false,
  job=nil,
  pending_resave=nil,
  last_auto_ms=nil,
  session_t0=nil,
  base_md5_cache={},
  last_payload_md5={},
  last_meta_sig=nil,
  wal_commits=0,
  wal_skipped_same=0,
  wal_loads=0,
  wal_load_fallbacks=0,
  vanilla_flushes=0,
  slices_total=0,
  last_total_ms=0,
  last_max_slice_ms=0,
  last_payload_bytes=0,
  ffi_init_done=false,
  k32=nil,
 }
 S.__gm_wal_state_v343=wal_state_v343

 local function wal_get_run_sec()
  local eng=G_ROOT.引擎
  if type(eng)=='table' and type(eng.取运行时间)=='function' then
   local ok_r,v=pcall(eng.取运行时间,eng)
   if ok_r and type(v)=='number' and v==v then return v end
  end
  return 0
 end

 local function wal_init_ffi()
  if wal_state_v343.ffi_init_done then return wal_state_v343.k32 end
  wal_state_v343.ffi_init_done=true
  local ok_f,ffi=pcall(function()
   if G_ROOT.__FFI~=nil then return G_ROOT.__FFI end
   if type(require)=='function' then return require('ffi') end
   return nil
  end)
  if not ok_f or ffi==nil then return nil end
  pcall(function()
   ffi.cdef('int MoveFileExA(const char *lpExistingFileName, const char *lpNewFileName, unsigned long dwFlags); int DeleteFileA(const char *lpFileName);')
  end)
  local ok_c,c_lib=pcall(function() return ffi.C end)
  if ok_c and c_lib~=nil then
   wal_state_v343.k32=c_lib
  end
  return wal_state_v343.k32
 end

 local function wal_delete_file(path)
  if type(path)~='string' or #path==0 then return false end
  local del_g=G_ROOT.删除文件
  if type(del_g)=='function' then
   local ok_d=pcall(del_g,path)
   if ok_d then return true end
  end
  local core=G_ROOT.核心
  if type(core)=='table' and type(core.删除文件)=='function' then
   local ok_d=pcall(core.删除文件,path)
   if ok_d then return true end
  end
  local k32=wal_init_ffi()
  if k32~=nil then
   local ok_d,res_d=pcall(function() return k32.DeleteFileA(path) end)
   if ok_d and res_d~=0 then return true end
  end
  return false
 end

 local function wal_atomic_write(wal_path,tmp_path,content,job)
  if S.__gm_ac_locked_v355 or not S.__gm_ac_ready_v355 then return false end
  local ac_api=S.__gm_ac_api_v355
  if job~=nil and type(ac_api)=='table' and type(ac_api.is_job_still_valid)=='function' then
   if not ac_api.is_job_still_valid(job) then return false end
  end
  local core=G_ROOT.核心
  if type(core)~='table' or type(core.写到文件)~='function' then return false end
  local k32=wal_init_ffi()
  if k32~=nil then
   local ok_w=pcall(core.写到文件,tmp_path,content)
   if ok_w then
    if S.__gm_ac_locked_v355 then
     pcall(wal_delete_file,tmp_path)
     return false
    end
    if job~=nil and type(ac_api)=='table' and type(ac_api.is_job_still_valid)=='function' then
     if not ac_api.is_job_still_valid(job) then
      pcall(wal_delete_file,tmp_path)
      return false
     end
    end
    local ok_m,res_m=pcall(function() return k32.MoveFileExA(tmp_path,wal_path,1) end)
    if ok_m and res_m~=0 then
     return true
    end
   end
   pcall(wal_delete_file,tmp_path)
   return false
  end
  if S.__gm_ac_locked_v355 then return false end
  if job~=nil and type(ac_api)=='table' and type(ac_api.is_job_still_valid)=='function' then
   if not ac_api.is_job_still_valid(job) then return false end
  end
  local ok_fb=pcall(core.写到文件,wal_path,content)
  return ok_fb==true
 end

 local function wal_calc_md5_24(s)
  local core=G_ROOT.核心
  if type(core)~='table' or type(core.MD5)~='function' then return nil end
  local m1=core.MD5(s)
  if type(m1)~='string' then return nil end
  local m2=core.MD5(m1..'jkgame')
  if type(m2)~='string' or #m2<24 then return nil end
  return string.upper(string.sub(m2,-24))
 end

 local function wal_is_eligible_path(path)
  if type(path)~='string' or #path<14 then return false end
  local low=string.lower(path)
  local p9=string.sub(low,1,9)
  if p9~='gamedate/' and p9~='gamedate\\' then return false end
  if string.sub(low,-4)~='.dat' then return false end
  if string.find(path,'归梦_Q_',1,true) then return false end
  if string.find(path,'备份存档',1,true) then return false end
  return true
 end

 local function wal_read_base_md5(path)
  local cached=wal_state_v343.base_md5_cache[path]
  if type(cached)=='string' and #cached==24 then return cached end
  local core=G_ROOT.核心
  if type(core)~='table' or type(core.读入文件)~='function' then return nil end
  local ok_r,raw=pcall(core.读入文件,path)
  if not ok_r or type(raw)~='string' or #raw<30 then return nil end
  if string.sub(raw,-1)~='a' then return nil end
  local b24=string.sub(raw,1,24)
  if #b24~=24 or not string.match(b24,'^[0-9A-Fa-f]+$') then return nil end
  wal_state_v343.base_md5_cache[path]=b24
  return b24
 end

 local function wal_refresh_base_md5(path)
  wal_state_v343.base_md5_cache[path]=nil
  return wal_read_base_md5(path)
 end

 local function wal_fast_copy(t,depth)
  local raw=unproxy(t)
  if type(raw)~='table' then return raw end
  if (depth or 0)>12 then return {} end
  local out={}
  local d=(depth or 0)+1
  for k,v in pairs(raw) do
   local kt=type(k)
   if kt=='string' or kt=='number' or kt=='boolean' then
    local vt=type(v)
    if vt=='table' then
     out[k]=wal_fast_copy(v,d)
    elseif vt=='string' or vt=='number' or vt=='boolean' then
     out[k]=v
    end
   end
  end
  return out
 end

 local function wal_emit_scalar(out,n,v)
  local vt=type(v)
  if vt=='string' then
   out[n+1]='S'
   out[n+2]=tostring(#v)
   out[n+3]=':'
   out[n+4]=v
   return n+4
  elseif vt=='number' then
   if not (v>-math.huge and v<math.huge) then
    out[n+1]='N0;'
    return n+1
   elseif v%1==0 and v>=-2147483648 and v<=2147483647 then
    out[n+1]='N'
    out[n+2]=tostring(v)
    out[n+3]=';'
    return n+3
   else
    out[n+1]='N'
    out[n+2]=string.format('%.17g',v)
    out[n+3]=';'
    return n+3
   end
  elseif vt=='boolean' then
   out[n+1]=v and 'T' or 'F'
   return n+1
  end
  return n
 end

 local function wal_push_table(job,t)
  local raw=unproxy(t)
  if type(raw)~='table' then
   local n=job.n
   job.out[n+1]='{}'
   job.n=n+1
   return
  end
  if job.visiting[raw] then
   local n=job.n
   job.out[n+1]='{}'
   job.n=n+1
   return
  end
  local ks={}
  local vs={}
  local cnt=0
  for k,v in pairs(raw) do
   local kt=type(k)
   if kt=='string' or kt=='number' or kt=='boolean' then
    local vt=type(v)
    if vt=='table' or vt=='string' or vt=='number' or vt=='boolean' then
     cnt=cnt+1
     ks[cnt]=k
     vs[cnt]=v
    end
   end
  end
  local n=job.n
  if cnt==0 then
   job.out[n+1]='{}'
   job.n=n+1
   return
  end
  job.out[n+1]='{'
  job.n=n+1
  job.visiting[raw]=true
  local sp=job.sp+1
  job.sp=sp
  job.stack[sp]={raw=raw,ks=ks,vs=vs,idx=1,cnt=cnt}
 end

 local function wal_decode_stream(buf,start_pos)
  if type(buf)~='string' then return nil end
  local len=#buf
  local pos=start_pos or 1
  if pos>len then return nil end
  local stack={}
  local kstack={}
  local has_k={}
  local sp=0
  local root=nil
  local sbyte=string.byte
  local sfind=string.find
  local ssub=string.sub
  while pos<=len do
   local b=sbyte(buf,pos)
   if b==123 then -- '{'
    sp=sp+1
    stack[sp]={}
    kstack[sp]=nil
    has_k[sp]=false
    pos=pos+1
   elseif b==125 then -- '}'
    if sp<=0 or has_k[sp] then return nil end
    local tbl=stack[sp]
    stack[sp]=nil
    kstack[sp]=nil
    has_k[sp]=nil
    sp=sp-1
    pos=pos+1
    if sp==0 then
     root=tbl
     break
    else
     if not has_k[sp] then
      kstack[sp]=tbl
      has_k[sp]=true
     else
      stack[sp][kstack[sp]]=tbl
      kstack[sp]=nil
      has_k[sp]=false
     end
    end
   else
    local val
    if b==83 then -- 'S'
     local colon=sfind(buf,':',pos+1,true)
     if not colon then return nil end
     local slen=tonumber(ssub(buf,pos+1,colon-1))
     if slen==nil or slen<0 or slen%1~=0 or colon+slen>len then return nil end
     val=ssub(buf,colon+1,colon+slen)
     pos=colon+slen+1
    elseif b==78 then -- 'N'
     local semi=sfind(buf,';',pos+1,true)
     if not semi then return nil end
     val=tonumber(ssub(buf,pos+1,semi-1))
     if val==nil then return nil end
     pos=semi+1
    elseif b==84 then -- 'T'
     val=true
     pos=pos+1
    elseif b==70 then -- 'F'
     val=false
     pos=pos+1
    else
     return nil
    end
    if sp==0 then
     return nil
    elseif not has_k[sp] then
     kstack[sp]=val
     has_k[sp]=true
    else
     stack[sp][kstack[sp]]=val
     kstack[sp]=nil
     has_k[sp]=false
    end
   end
  end
  if sp~=0 or pos~=len+1 or type(root)~='table' then return nil end
  return root
 end
 S.__gm_wal_decode_stream_v343=wal_decode_stream

 local function wal_build_snapshot(hero_data)
  local hero=S.Hero
  local core=G_ROOT.核心
  local ae=G_ROOT.Ae冻
  if type(hero)~='table' or type(hero.属性)~='table' or type(hero.地图格子)~='table' then return nil end
  if type(core)~='table' or type(core.加解密_f)~='function' or type(core.MD5)~='function' then return nil end
  if type(ae)~='table' or type(ae.地图名称)~='string' then return nil end

  -- 1. Items (ctrl.类型 == 6) & Skill bindings (ctrl.类型 == 7)
  local r3={}
  local r4={}
  local wins=S.界面_窗口_数组
  local bag_slots=S.包裹物品组
  if type(wins)=='table' then
   for i=1,#wins do
    local win=wins[i]
    local ctrls=type(win)=='table' and win.控件组 or nil
    if type(ctrls)=='table' then
     for j=1,#ctrls do
      local c=ctrls[j]
      if type(c)=='table' then
       local ctype=c.类型
       if ctype==6 then
        local obj=c.对象
        if type(obj)=='table' and not obj.禁止存档 then
         local id=obj.标识
         local slot_obj=type(bag_slots)=='table' and id~=nil and bag_slots[id] or nil
         local item=type(slot_obj)=='table' and slot_obj.道具 or nil
         if type(item)=='table' and (tonumber(item.数量) or 0)>0 then
          local cname=c.名称
          if cname~=nil then
           r3[cname]={
            名称=item.名称,
            显示名=item.显示名,
            数量=item.数量,
            价格=item.价格,
            需要等级=item.需要等级,
            冷却时间=item.冷却时间 or 0,
            属性=wal_fast_copy(item.属性,0),
            附加=wal_fast_copy(item.附加,0),
            分类=item.分类,
            子类=item.子类,
            性别要求=item.性别要求,
            职业要求=item.职业要求,
            道具说明=item.道具说明,
            颜色值=item.颜色值,
            格子底图=item.格子底图,
            格子动画=item.格子动画,
            格子顶图=item.格子顶图,
            禁止出售=item.禁止出售,
            禁止丢弃=item.禁止丢弃,
           }
          end
         end
        end
       elseif ctype==7 then
        local obj=c.对象
        local cname=c.名称
        if type(obj)=='table' and cname~=nil then
         r4[cname]={obj.绑定技能,obj.原始绑定}
        end
       end
      end
     end
    end
   end
  end

  -- 2. Hero.技能信息
  local r15={}
  if type(hero.技能信息)=='table' then
   for sk,sv in pairs(hero.技能信息) do
    if type(sv)=='table' then
     r15[#r15+1]={sk,sv.可用,sv.持续开启,sv.开始CD效果,sv.技能延时,sv.技能延时计次,sv.当前帧,sv.可触发,sv.dt}
    end
   end
  end

  -- 3. Hero.BUFF组
  local r16={}
  if type(hero.BUFF组)=='table' then
   for i=1,#hero.BUFF组 do
    local b=hero.BUFF组[i]
    if type(b)=='table' and type(b.取标识)=='function' and type(b.取属性表)=='function' then
     local ok_id,bid=pcall(b.取标识)
     local ok_at,bat=pcall(b.取属性表)
     if ok_id and ok_at and bid~=nil and type(bat)=='table' then
      r16[bid]=wal_fast_copy(bat,0)
     end
    end
   end
  end

  -- 4. Hero info / save_info
  local uid_str=(type(S.user_info)=='table' and S.user_info.uuid) or '1234567'
  local si=type(S.save_info)=='table' and S.save_info or {}
  local si_uid=si.uid or ''
  local si_stime=si.stime or 0
  local run_sec=wal_get_run_sec()
  local t0=wal_state_v343.session_t0
  local elapsed=(t0~=nil) and math.max(0,run_sec-t0) or (tonumber(si.last_save_time) or 0)
  local delta=math.max(0,math.ceil(elapsed-(tonumber(si.last_save_time) or 0)))
  local wal_ptime=(tonumber(si.ptime) or 0)+delta

  local enc_name=core.加解密_f(tostring(hero.显示名称 or ''),'jkgame',true,false)
  local ha=hero.属性
  local hg=hero.地图格子
  local info_str=tostring(ha.hp)..','..tostring(ha.mp)..','..tostring(ha.等级)..','..tostring(ha.经验值)
   ..','..tostring(ha.金币)..','..tostring(hg.x)..','..tostring(hg.y)..','..tostring(hero.方向)
   ..','..tostring(enc_name)..','..tostring(si_uid)..','..tostring(uid_str)
  local map_name=ae.地图名称
  local cfg=type(hero.主角配置)=='table' and hero.主角配置 or {}
  local r5={
   地图=map_name,
   显示名称偏移x=hero.名称显示偏移x,
   显示名称偏移y=hero.名称显示偏移y,
   绑定属性=cfg.绑定属性,
   绑定技能=cfg.绑定技能,
   info=core.加解密_f(info_str,map_name,true,false),
   info_p=core.MD5(info_str..'10086'),
   save_info={last_save_time=0,uid=si_uid,stime=si_stime,ptime=0},
  }

  -- 5. Quest variables
  local r22={}
  if type(S.游戏任务组)=='table' then
   for _,q in pairs(S.游戏任务组) do
    if type(q)=='table' then
     local c1=q.接受条件
     if type(c1)=='table' then
      for i=1,#c1 do
       local ci=c1[i]
       if type(ci)=='table' and ci.类型=='变量' and ci.名称~=nil then
        r22[ci.名称]=ae[ci.名称]
       end
      end
     end
     local c2=q.完成条件
     if type(c2)=='table' then
      for i=1,#c2 do
       local ci=c2[i]
       if type(ci)=='table' and ci.类型=='变量' and ci.名称~=nil then
        r22[ci.名称]=ae[ci.名称]
       end
      end
     end
    end
   end
  end

  -- 6. Item CDs
  local r31={}
  if type(S.道具CD信息组)=='table' then
   for ck,cv in pairs(S.道具CD信息组) do
    if type(cv)=='table' then
     r31[#r31+1]={ck,cv.延时计次,cv.当前帧,cv.dt,cv.冷却时间}
    end
   end
  end

  -- Keep all 11 indices non-nil so #r32 == 11 in m14/256!
  local r32={
   r3,
   r4,
   r15,
   r5,
   r16,
   type(S.任务列表)=='table' and S.任务列表 or {},
   type(S.已完成任务表)=='table' and S.已完成任务表 or {},
   type(hero_data)=='table' and hero_data or {},
   1001,
   r22,
   r31,
  }
  return r32,wal_ptime
 end

 local function wal_step_job(budget_ms)
  local job=wal_state_v343.job
  if type(job)~='table' then return true end
  local ac_api=S.__gm_ac_api_v355
  if S.__gm_ac_locked_v355 or (type(ac_api)=='table' and type(ac_api.is_job_still_valid)=='function' and not ac_api.is_job_still_valid(job)) then
   wal_state_v343.job=nil
   wal_state_v343.pending_resave=nil
   if job.manual and type(S.__gm_ac_state_v355)=='table' then
    S.__gm_ac_state_v355.manual_save_status='rejected'
   end
   return true
  end
  local t0=now_ms()
  local steps=0
  local out=job.out
  local stack=job.stack
  local visiting=job.visiting
  local n=job.n
  local sp=job.sp
  local limit=(type(budget_ms)=='number' and budget_ms>0) and budget_ms or 0

  while sp>0 do
   if steps>=WAL_CHECK_STRIDE then
    steps=0
    if limit>0 and t0~=nil then
     local dt=(now_ms() or t0)-t0
     if dt>=limit then
      job.n=n
      job.sp=sp
      job.slices=job.slices+1
      wal_state_v343.slices_total=wal_state_v343.slices_total+1
      if dt>job.max_slice_ms then job.max_slice_ms=dt end
      return false
     end
    end
   end
   local f=stack[sp]
   local idx=f.idx
   if idx>f.cnt then
    n=n+1
    out[n]='}'
    visiting[f.raw]=nil
    stack[sp]=nil
    sp=sp-1
   else
    local k=f.ks[idx]
    local v=f.vs[idx]
    f.idx=idx+1
    n=wal_emit_scalar(out,n,k)
    if type(v)=='table' then
     job.n=n
     job.sp=sp
     wal_push_table(job,v)
     n=job.n
     sp=job.sp
    else
     n=wal_emit_scalar(out,n,v)
    end
    steps=steps+1
   end
  end

  job.n=n
  job.sp=0
  job.slices=job.slices+1
  wal_state_v343.slices_total=wal_state_v343.slices_total+1

  local payload=table.concat(out)
  local payload_md5=wal_calc_md5_24(payload)
  if type(payload_md5)=='string' then
   if S.__gm_ac_locked_v355 or (type(ac_api)=='table' and type(ac_api.is_job_still_valid)=='function' and not ac_api.is_job_still_valid(job)) then
    if job.manual and type(S.__gm_ac_state_v355)=='table' then
     S.__gm_ac_state_v355.manual_save_status='rejected'
    end
   elseif (not job.manual) and wal_state_v343.last_payload_md5[job.path]==payload_md5 then
    wal_state_v343.wal_skipped_same=wal_state_v343.wal_skipped_same+1
   else
    local header=nil
    if type(ac_api)=='table' and type(ac_api.build_wal2_header)=='function' then
     header=ac_api.build_wal2_header(job.role_id,job.slot,job.base_commit,job.save_seq,job.ptime,payload)
    end
    if type(header)~='string' then
     header=WAL_MAGIC..'|'..job.base_md5..'|'..tostring(job.ptime)..'|'..payload_md5..'\n'
    end
    if wal_atomic_write(job.wal_path,job.tmp_path,header..payload,job) then
     wal_state_v343.last_payload_md5[job.path]=payload_md5
     wal_state_v343.wal_commits=wal_state_v343.wal_commits+1
     wal_state_v343.last_payload_bytes=#payload
     if job.manual and type(S.__gm_ac_state_v355)=='table' then
      S.__gm_ac_state_v355.manual_save_status='committed'
      if type(show_save_toast)=='function' and job.slices>1 then
       pcall(show_save_toast,'游戏存档成功！',true)
      end
     end
    elseif job.manual and type(S.__gm_ac_state_v355)=='table' then
     S.__gm_ac_state_v355.manual_save_status='failed'
     if type(show_save_toast)=='function' and job.slices>1 then
      pcall(show_save_toast,'存档写入失败，原存档已保留',false)
     end
    end
   end
  end

  local t_end=now_ms()
  if t0~=nil and t_end~=nil then
   local dt=t_end-t0
   if dt>job.max_slice_ms then job.max_slice_ms=dt end
  end
  if job.started_ms~=nil and t_end~=nil then
   wal_state_v343.last_total_ms=t_end-job.started_ms
  end
  wal_state_v343.last_max_slice_ms=job.max_slice_ms
  wal_state_v343.job=nil
  return true
 end
 S.__gm_wal_step_job_v343=wal_step_job

 local function wal_start_save(path,hero_data,key,is_manual)
  if S.__gm_ac_locked_v355 or not S.__gm_ac_ready_v355 then return false end
  local ac_api=S.__gm_ac_api_v355
  local ac_st=S.__gm_ac_state_v355
  local base_md5=wal_read_base_md5(path)
  if type(base_md5)~='string' then return false end
  if wal_state_v343.job~=nil then
   wal_state_v343.pending_resave={
    path=path,
    hero_data=hero_data,
    key=key,
    manual=(is_manual==true) or (wal_state_v343.pending_resave and wal_state_v343.pending_resave.manual==true) or false,
   }
   if is_manual and type(ac_st)=='table' then ac_st.manual_save_status='queued' end
   return true
  end
  local t0=now_ms()
  local r32,wal_ptime=wal_build_snapshot(hero_data)
  if type(r32)~='table' then return false end
  local job_meta=nil
  if type(ac_api)=='table' and type(ac_api.prepare_save_snapshot)=='function' then
   local ok_p,meta_or_err=ac_api.prepare_save_snapshot(path,r32[1],r32[8],wal_ptime)
   if not ok_p then
    if is_manual and type(ac_st)=='table' then ac_st.manual_save_status='rejected' end
    return false
   end
   job_meta=ok_p
  end
  local job={
   path=path,
   wal_path=path..'.wal',
   tmp_path=path..'.wal.tmp',
   base_md5=base_md5,
   ptime=wal_ptime,
   manual=is_manual==true,
   role_id=type(job_meta)=='table' and job_meta.role_id or (type(ac_st)=='table' and ac_st.session.role_id or ''),
   slot=type(job_meta)=='table' and job_meta.slot or (type(ac_st)=='table' and ac_st.session.slot or 0),
   base_commit=base_md5,
   save_seq=type(job_meta)=='table' and job_meta.save_seq or 1,
   token=type(ac_st)=='table' and ac_st.session.token or 0,
   out={},
   n=0,
   stack={},
   sp=0,
   visiting={},
   started_ms=t0,
   slices=0,
   max_slice_ms=0,
  }
  if is_manual and type(ac_st)=='table' then ac_st.manual_save_status='queued' end
  wal_push_table(job,r32)
  wal_state_v343.job=job
  -- Run one budgeted slice immediately if frame budget remains
  local spent=(t0~=nil) and ((now_ms() or t0)-t0) or 0
  if spent<WAL_SLICE_BUDGET_MS then
   wal_step_job(WAL_SLICE_BUDGET_MS-spent)
  else
   job.slices=1
   job.max_slice_ms=spent
  end
  return true
 end

 local function wal_try_load_v343(path,base_md5,is_raw)
  if not S.__gm_ac_ready_v355 then
   return nil,true
  end
  if is_raw then return nil,false end
  if not is_laishi() then return nil,false end
  if not wal_is_eligible_path(path) then return nil,false end
  if type(base_md5)~='string' or #base_md5~=24 then return nil,true end
  wal_state_v343.job=nil
  wal_state_v343.pending_resave=nil
  local ac_api=S.__gm_ac_api_v355
  local dat_meta=nil
  if type(ac_api)=='table' and type(ac_api.verify_dat_file)=='function' then
   local ok_dat,meta_or_reason=ac_api.verify_dat_file(path,base_md5)
   if not ok_dat then
    if type(ac_api.write_diag_log)=='function' then
     pcall(ac_api.write_diag_log,tostring(meta_or_reason or 'E_DAT_REJECT'),'load')
    end
    if type(show_save_toast)=='function' then
     pcall(show_save_toast,'旧版或校验失败的存档不可读取，原文件已保留',false)
    end
    return nil,true
   end
   dat_meta=meta_or_reason
  end
  wal_state_v343.base_md5_cache[path]=base_md5
  local core=G_ROOT.核心
  if type(core)~='table' or type(core.读入文件)~='function' then return nil,false end
  local wal_path=path..'.wal'
  local ok_r,raw=pcall(core.读入文件,wal_path)
  if not ok_r or type(raw)~='string' or #raw<64 then
   if type(ac_api)=='table' and type(ac_api.bind_session)=='function' and type(dat_meta)=='table' then
    ac_api.bind_session(dat_meta.role_id,dat_meta.slot,dat_meta.base_commit or base_md5,dat_meta.save_seq or 1)
   end
   return nil,false
  end
  local nl=string.find(raw,'\n',1,true)
  if not nl or nl>256 then
   wal_state_v343.wal_load_fallbacks=wal_state_v343.wal_load_fallbacks+1
   if type(ac_api)=='table' and type(ac_api.write_diag_log)=='function' then
    pcall(ac_api.write_diag_log,'W_WAL_MISMATCH_KEPT','load')
   end
   return nil,false
  end
  local hdr=string.sub(raw,1,nl-1)
  local payload=string.sub(raw,nl+1)
  if type(ac_api)=='table' and type(ac_api.verify_wal2_header)=='function' then
   local exp_role=type(dat_meta)=='table' and dat_meta.role_id or nil
   local exp_commit=type(dat_meta)=='table' and (dat_meta.base_commit or base_md5) or base_md5
   local dat_seq=type(dat_meta)=='table' and dat_meta.save_seq or nil
   local ok_w,wmeta_or_err=ac_api.verify_wal2_header(hdr,payload,exp_role,exp_commit,dat_seq)
   if not ok_w then
    wal_state_v343.wal_load_fallbacks=wal_state_v343.wal_load_fallbacks+1
    if type(ac_api.write_diag_log)=='function' then
     pcall(ac_api.write_diag_log,'W_WAL_MISMATCH_KEPT','load')
    end
    if type(ac_api.bind_session)=='function' and type(dat_meta)=='table' then
     ac_api.bind_session(dat_meta.role_id,dat_meta.slot,dat_meta.base_commit or base_md5,dat_meta.save_seq or 1)
    end
    return nil,false
   end
   local tbl=wal_decode_stream(payload,1)
   if type(tbl)~='table' or type(tbl[1])~='table' or type(tbl[4])~='table'
    or type(tbl[4].save_info)~='table' or type(tbl[8])~='table' then
    wal_state_v343.wal_load_fallbacks=wal_state_v343.wal_load_fallbacks+1
    return nil,false
   end
   tbl[4].save_info.ptime=tonumber(wmeta_or_err.ptime) or 0
   local calc_md5=wal_calc_md5_24(payload)
   if calc_md5 then wal_state_v343.last_payload_md5[path]=calc_md5 end
   wal_state_v343.wal_loads=wal_state_v343.wal_loads+1
   if type(ac_api.bind_session)=='function' then
    ac_api.bind_session(wmeta_or_err.role_id,wmeta_or_err.slot,wmeta_or_err.base_commit,wmeta_or_err.save_seq)
   end
   if type(S.__gm_diag_checkpoint_v159)=='function' then
    pcall(S.__gm_diag_checkpoint_v159,'wal.load.ok',wal_path)
   end
   return tbl,false
  end
  return nil,false
 end
 S.__gm_wal_try_load_v343=wal_try_load_v343

 local function wal_resolve_slot_path(U,G,raw_slot)
  local slot=tonumber(raw_slot)
  if type(slot)~='number' then return nil,nil end
  local is_dbg=false
  if type(G_ROOT.是否为调试版)=='function' then
   local ok_d,vd=pcall(G_ROOT.是否为调试版)
   if ok_d and vd==true then is_dbg=true end
  end
  local jlf=0
  if is_dbg and type(U)=='table' and type(U.金轮法王)=='function' then
   local ok_j,vj=pcall(U.金轮法王)
   if ok_j and type(vj)=='number' then jlf=vj end
  end
  if is_dbg and jlf==0 and type(G)=='table' and type(G.账号信息)=='table' and type(G.账号信息.账号名称)=='string' and #G.账号信息.账号名称>0 then
   return 'GameDate/'..G.账号信息.账号名称..'_'..tostring(slot)..'.dat',slot
  end
  return 'GameDate/归梦_'..tostring(slot)..'.dat',slot
 end

 local function wal_resolve_current_path(U,G)
  return wal_resolve_slot_path(U,G,type(U)=='table' and U.人物选择 or nil)
 end

 local function wal_is_ingame_v346()
  local bot=get_env_val('底部窗口')
  return type(bot)=='table' and bot.可视==true
 end

 local function wal_can_autosave_now()
  if not is_laishi() then return false end
  if S.__gm_loading_save_v299 then return false end
  -- Respect N-key 游戏自动存档 toggle (镜头选择框.选中 == true means OFF, false means ON)
  local auto_cb=get_env_val('镜头选择框')
  if type(auto_cb)=='table' and auto_cb.选中==true then return false end
  local bot=get_env_val('底部窗口')
  if type(bot)=='table' and bot.可视==false then return false end
  local hero=S.Hero
  if type(hero)~='table' or hero.已经死亡 or type(hero.属性)~='table' or type(hero.地图格子)~='table' then return false end
  local fx=get_env_val('FXru胃啪')
  if type(fx)=='table' and (tonumber(fx.HP) or 0)<=0 then return false end
  if (tonumber(hero.属性.hp) or 0)<=0 then return false end
  local G=get_env_val('Gly独')
  if type(G)~='table' or (tonumber(G.鼠标道具) or 0)>0 then return false end
  local qm=G_ROOT.Q_鼠标
  if type(qm)=='table' and qm.被占用 then return false end
  local s18=get_env_val('物品格子18')
  if type(s18)=='table' and s18.道具~=nil then return false end
  local ae=G_ROOT.Ae冻
  if type(ae)~='table' or type(ae.地图名称)~='string' or #ae.地图名称==0 then return false end
  local U=get_U()
  if type(U)~='table' or type(tonumber(U.人物选择))~='number' then return false end
  if type(U.胚子考虑)=='function' then
   local ok_p,pz=pcall(U.胚子考虑)
   if ok_p and type(pz)=='table' and pz.蝶恋花~=nil then return false end
  end
  return true
 end

 local function wal_sync_char_meta_if_changed(U,slot,hero_data)
  if type(U)~='table' or type(hero_data)~='table' then return end
  local fx=get_env_val('FXru胃啪')
  local lv=(type(fx)=='table' and tonumber(fx.等级)) or (type(S.Hero)=='table' and type(S.Hero.属性)=='table' and tonumber(S.Hero.属性.等级)) or 0
  local sig=tostring(hero_data.名称 or '')..'|'..tostring(lv)..'|'..tostring(hero_data.性别 or '')..'|'..tostring(hero_data.职业 or '')
  if wal_state_v343.last_meta_sig==sig then return end
  wal_state_v343.last_meta_sig=sig
  if type(U.读取人物)=='table' then
   U.读取人物[slot]={hero_data.名称,lv,hero_data.性别,hero_data.职业}
  end
  local wr=type(U.窗口相关)=='table' and U.窗口相关 or nil
  if type(wr)=='table' and type(wr.配置文件)=='function' then
   pcall(wr.配置文件,'')
  end
 end

 local function wal_flush_vanilla_on_exit()
  if wal_state_v343.flushing_exit then return false end
  if not is_laishi() then return false end
  wal_state_v343.job=nil
  wal_state_v343.pending_resave=nil
  local U=get_U()
  if type(U)~='table' or type(tonumber(U.人物选择))~='number' then return false end
  local wr=type(U.窗口相关)=='table' and U.窗口相关 or nil
  local save_fn=type(wr)=='table' and wr.存档读档 or nil
  if type(save_fn)~='function' and type(save_fn)~='table' then return false end
  local prev_flushing=wal_state_v343.flushing_exit
  local prev_force=wal_state_v343.force_vanilla
  wal_state_v343.flushing_exit=true
  wal_state_v343.force_vanilla=true
  local ok_f=pcall(save_fn,'存档',tonumber(U.人物选择),nil,0)
  wal_state_v343.force_vanilla=prev_force
  wal_state_v343.flushing_exit=prev_flushing
  return ok_f==true
 end
 S.__gm_wal_flush_vanilla_v343=wal_flush_vanilla_on_exit

 S.__gm_wal_try_save_v345=function(path,hero_data,key)
  local is_manual=wal_state_v343.next_save_manual==true
  wal_state_v343.next_save_manual=false
  local ac_st=S.__gm_ac_state_v355
  if S.__gm_ac_locked_v355 or not S.__gm_ac_ready_v355 then
   if is_manual and type(ac_st)=='table' then ac_st.manual_save_status='rejected' end
   return true
  end
  if (not wal_state_v343.force_vanilla) and is_laishi() and wal_is_eligible_path(path) then
   if wal_read_base_md5(path)~=nil then
    if type(G_ROOT.Ae冻)=='table' then G_ROOT.Ae冻.鼠标事件ID=-1 end
    local ok_w,started=pcall(wal_start_save,path,hero_data,key,is_manual)
    if ok_w and started then
     local t_now=now_ms()
     if t_now~=nil then wal_state_v343.last_auto_ms=t_now end
     return true
    elseif S.__gm_ac_locked_v355 then
     if is_manual and type(ac_st)=='table' then ac_st.manual_save_status='rejected' end
     return true
    end
   end
  end
  return false
 end

 S.__gm_wal_after_vanilla_save_v345=function(path,write_ok)
  if S.__gm_ac_locked_v355 or not S.__gm_ac_ready_v355 then return end
  if write_ok==false then
   return
  end
  if is_laishi() and wal_is_eligible_path(path) then
   local new_md5=wal_refresh_base_md5(path)
   local ac_api=S.__gm_ac_api_v355
   local dat_ok=false
   if type(ac_api)=='table' and type(ac_api.stamp_dat_meta)=='function' then
    local ok_s,stamped=pcall(ac_api.stamp_dat_meta,path,new_md5)
    if ok_s and stamped and type(ac_api.verify_dat_file)=='function' then
     local ok_v,verified=pcall(ac_api.verify_dat_file,path,new_md5)
     dat_ok=(ok_v and verified==true)
    end
   else
    dat_ok=(type(new_md5)=='string' and #new_md5==24)
   end
   if dat_ok and not S.__gm_ac_locked_v355 then
    wal_state_v343.last_payload_md5[path]=nil
    pcall(wal_delete_file,path..'.wal')
    pcall(wal_delete_file,path..'.wal.tmp')
    wal_state_v343.vanilla_flushes=wal_state_v343.vanilla_flushes+1
    if type(S.__gm_ac_state_v355)=='table' then
     S.__gm_ac_state_v355.manual_save_status='committed'
    end
   end
  end
 end

 S.__gm_wal_on_exit_v345=function(flag)
  if S.__gm_ac_locked_v355 or not S.__gm_ac_ready_v355 then return end
  if is_laishi() then
   pcall(wal_flush_vanilla_on_exit)
  end
 end

 local function install_suppress_native_autosave_v346()
  local U=get_U()
  local wr=type(U)=='table' and U.窗口相关 or nil
  local fn=type(wr)=='table' and wr.存档读档 or nil
  if type(fn)~='function' then return false end
  if fn==wal_state_v343.wrapped_save_load then return true end
  local orig_fn=fn
  wal_state_v343.orig_save_load=orig_fn
  local function wrapped_save_load(mode,slot,backup,extra,...)
   if mode=='存档' and is_laishi() then
    local allow=(wal_state_v343.next_save_manual==true)
     or (wal_state_v343.force_vanilla==true)
     or (not wal_is_ingame_v346())
    if not allow then
     local p=wal_resolve_slot_path(get_U(),get_env_val('Gly独'),slot)
     if type(p)=='string' and wal_is_eligible_path(p) and wal_read_base_md5(p)==nil then
      allow=true
     end
    end
    if not allow then
     wal_state_v343.native_autosaves_suppressed=wal_state_v343.native_autosaves_suppressed+1
     return
    end
   end
   return orig_fn(mode,slot,backup,extra,...)
  end
  wal_state_v343.wrapped_save_load=wrapped_save_load
  wr.存档读档=wrapped_save_load
  return true
 end
 S.__gm_install_suppress_native_autosave_v346=install_suppress_native_autosave_v346

 S.__gm_wal_on_load_state_v343=function(loading)
  if loading then
   wal_state_v343.job=nil
   wal_state_v343.pending_resave=nil
  else
   wal_state_v343.session_t0=wal_get_run_sec()
   local t_now=now_ms()
   if t_now~=nil then wal_state_v343.last_auto_ms=t_now end
   wal_state_v343.last_meta_sig=nil
   pcall(install_suppress_native_autosave_v346)
  end
 end

 local function wal_frame_tick_v343()
  local U_chk=get_U()
  local wr_chk=type(U_chk)=='table' and U_chk.窗口相关 or nil
  if type(wr_chk)=='table' and type(wr_chk.存档读档)=='function' and wr_chk.存档读档~=wal_state_v343.wrapped_save_load then
   pcall(install_suppress_native_autosave_v346)
  end
  local G=get_env_val('Gly独')
  if not is_laishi() or S.__gm_loading_save_v299 then
   wal_state_v343.job=nil
   wal_state_v343.pending_resave=nil
   return
  end
  if wal_state_v343.job~=nil then
   local done=wal_step_job(WAL_SLICE_BUDGET_MS)
   if done and wal_state_v343.pending_resave~=nil then
    local req=wal_state_v343.pending_resave
    wal_state_v343.pending_resave=nil
    pcall(wal_start_save,req.path,req.hero_data,req.key,req.manual)
   end
   return
  end
  local t_now=now_ms()
  if t_now==nil then return end
  if wal_state_v343.last_auto_ms==nil then
   wal_state_v343.last_auto_ms=t_now
   return
  end
  if t_now<wal_state_v343.last_auto_ms then
   wal_state_v343.last_auto_ms=t_now
   return
  end
  if (t_now-wal_state_v343.last_auto_ms)<WAL_INTERVAL_MS then return end
  if not wal_can_autosave_now() then return end
  local U=get_U()
  local path,slot=wal_resolve_current_path(U,G)
  if type(path)~='string' or not wal_is_eligible_path(path) then return end
  if wal_read_base_md5(path)==nil then return end
  local hero_data=nil
  if type(U.啾啾啵啵)=='function' or type(U.啾啾啵啵)=='table' then
   local ok_hd,hd=pcall(U.啾啾啵啵)
   if ok_hd and type(hd)=='table' then hero_data=hd end
  end
  if type(hero_data)~='table' then return end
  wal_state_v343.last_auto_ms=t_now
  pcall(wal_sync_char_meta_if_changed,U,slot,hero_data)
  pcall(wal_start_save,path,hero_data,'归梦748zuobigou作弊狗siquanjia',false)
 end
 S.__gm_wal_frame_tick_v343=wal_frame_tick_v343
 pcall(install_suppress_native_autosave_v346)
 end)(S,G_ROOT,get_env_val,get_U,is_laishi,unproxy,now_ms)

 S.__gm_boss_cycle_boot_v347=(function(S,G_ROOT,get_env_val,get_U,is_laishi,now_ms)
  local CYCLE_MS=45000
  local st={
   orig_die=nil,
   wrapped_die=nil,
   due_ms=nil,
   start_ms=nil,
   spawns=0,
   triggers=0,
   cancels=0,
  }
  S.__gm_boss_cycle_state_v347=st

  local function is_in_chilong_city()
   local U=get_U()
   if type(U)=='table' and U.地图名称=='赤龙城' then return true end
   local ae=G_ROOT.Ae冻
   return type(ae)=='table' and ae.地图名称=='赤龙城'
  end

  local function get_actor_name(actor)
   if type(actor)~='table' then return nil end
   if type(actor.属性)=='table' and type(actor.属性.名称)=='string' then
    return actor.属性.名称
   end
   if type(actor.名称)=='string' then return actor.名称 end
   return nil
  end

  local function is_player_pet(actor)
   if type(actor)~='table' then return true end
   if actor.主人id~=nil and actor.主人id~=-1 then return true end
   if type(actor.宠物配置)=='table' and actor.宠物配置.主人~=nil then return true end
   return false
  end

  local function show_chilong_toast(msg)
   local U=get_U()
   local disp=type(U)=='table' and U.托管显示 or nil
   if type(disp)=='table' and type(disp.屏幕提示)=='function' then
    local L=G_ROOT.L常量
    local col=(type(L)=='table' and L.颜色_红) or -65536
    pcall(disp.屏幕提示,msg,col,0)
   end
  end

  local function install_boss_cycle_v347()
   local ev_cls=G_ROOT.类_事件
   if type(ev_cls)~='table' or type(ev_cls.死亡)~='function' then return false end
   if ev_cls.死亡==st.wrapped_die then return true end
   local orig_die=ev_cls.死亡
   st.orig_die=orig_die
   local function wrapped_die(self,killer_id,fx_flag,drop_flag,...)
    local should_arm=false
    if is_laishi() and (not S.__gm_loading_save_v299) and is_in_chilong_city()
     and type(self)=='table' and (not self.__gm_chilong_cycle_v347)
     and get_actor_name(self)=='赤龙魔王' and (not is_player_pet(self)) then
     self.__gm_chilong_cycle_v347=true
     should_arm=true
    end
    local r1,r2,r3=orig_die(self,killer_id,fx_flag,drop_flag,...)
    if should_arm then
     local t=now_ms()
     if t~=nil then
      st.start_ms=t
      st.due_ms=t+CYCLE_MS
      st.triggers=st.triggers+1
      local G=get_env_val('Gly独')
      if type(G)=='table' and type(G.屏幕震动)=='function' then
       pcall(G.屏幕震动,3000,2,true)
      end
      show_chilong_toast('随着剧烈的震动,赤龙女王会在45秒后苏醒')
     end
    end
    return r1,r2,r3
   end
   st.wrapped_die=wrapped_die
   ev_cls.死亡=wrapped_die
   return true
  end
  S.__gm_install_boss_cycle_v347=install_boss_cycle_v347

  local function boss_cycle_tick_v347()
   if st.due_ms==nil then return end
   if (not is_laishi()) or S.__gm_loading_save_v299 or (not is_in_chilong_city()) then
    st.due_ms=nil
    st.start_ms=nil
    st.cancels=st.cancels+1
    return
   end
   local t=now_ms()
   if t==nil then return end
   if st.start_ms==nil or t<st.start_ms then
    st.start_ms=t
    st.due_ms=t+CYCLE_MS
    return
   end
   if t<st.due_ms then return end
   st.due_ms=nil
   st.start_ms=nil
   local U=get_U()
   local wr=type(U)=='table' and U.窗口相关 or nil
   local sp_fn=type(wr)=='table' and wr.经验倍率 or nil
   if type(sp_fn)=='function' or type(sp_fn)=='table' then
    local ok_s=pcall(sp_fn,50,24,nil,nil,1477,'指定')
    if ok_s then st.spawns=st.spawns+1 end
   end
  end
  S.__gm_boss_cycle_tick_v347=boss_cycle_tick_v347
  pcall(install_boss_cycle_v347)
 end)(S,G_ROOT,get_env_val,get_U,is_laishi,now_ms)

 -- v1.348 Hero Magic Shield -> Summoned Alive Mercenary Sync (with independent shield animation)
 S.__gm_merc_shield_boot_v348=(function(S,G_ROOT,get_env_val,get_U,now_ms)
  local st=S.__gm_merc_shield_state_v348
  if type(st)~='table' then
   st={
    hero_ref=nil,
    orig_hero_add=nil,
    wrapped_hero_add=nil,
    status_script_ref=nil,
    orig_disappear=nil,
    wrapped_disappear=nil,
    merc=nil,
    merc_id=nil,
    anim=nil,
   }
   S.__gm_merc_shield_state_v348=st
  end

  local function register_shelp_v348(wrapped_fn,orig_fn)
   if type(S.shelp)~='table' or type(wrapped_fn)~='function' then return end
   local wkey=tostring(wrapped_fn)
   if S.shelp[wkey]~=nil then return end
   local orig_sh=(type(orig_fn)=='function') and S.shelp[tostring(orig_fn)] or nil
   if orig_sh~=nil then
    S.shelp[wkey]=orig_sh
   else
    S.shelp[wkey]={msg='magic_shield_disappear_v348',fname='状态消失',sid=0}
   end
  end

  local function get_shield_status_v348()
   local st_map=S.游戏状态组
   if type(st_map)=='table' and type(st_map['魔法盾'])=='table' then
    return st_map['魔法盾']
   end
   local sys_g=G_ROOT.Sys
   if type(sys_g)=='table' and type(sys_g.get)=='function' then
    local ok,res=pcall(sys_g.get,'status','魔法盾')
    if ok and type(res)=='table' then return res end
   end
   return nil
  end

  local function hide_merc_shield_anim_v348()
   local anim=st.anim
   st.anim=nil
   st.merc=nil
   st.merc_id=nil
   st.last_merc_hp=nil
   st.hit_active=false
   st.last_hit_ms=nil
   if type(anim)=='table' then
    pcall(function() anim['可视']=false end)
    if type(anim['销毁'])=='function' then
     pcall(anim['销毁'])
    elseif type(anim['对象'])=='table' then
     pcall(function() anim['对象']['可视']=false; anim['对象']['已经消失']=true end)
    end
   end
  end

  local function ensure_disappear_hook_v348()
   local shield_st=get_shield_status_v348()
   local sc=type(shield_st)=='table' and shield_st['脚本'] or nil
   if type(sc)~='table' then return end
   local cur=sc['状态消失']
   if type(cur)~='function' then return end
   if cur==st.wrapped_disappear then
    register_shelp_v348(st.wrapped_disappear,st.orig_disappear)
    return
   end
   local orig=cur
   local function wrapped_disappear(target_id,extra)
    if target_id==nil or target_id==0 then
     return orig(target_id,extra)
    end
    if st.merc_id==nil or target_id==st.merc_id then
     hide_merc_shield_anim_v348()
    end
   end
   st.status_script_ref=sc
   st.orig_disappear=orig
   st.wrapped_disappear=wrapped_disappear
   sc['状态消失']=wrapped_disappear
   register_shelp_v348(wrapped_disappear,orig)
  end

  local function find_live_merc_v348()
   local U=get_U()
   local proxy=type(U)=='table' and U['佣兵对象'] or nil
   local mid=type(proxy)=='table' and proxy.id or nil
   if type(mid)~='number' or mid<=0 then return nil end
   local actors=S['屏幕事件组']
   if type(actors)~='table' then return nil end
   for i=1,#actors do
    local e=actors[i]
    if type(e)=='table' and e.id==mid then
     if e['已经消失'] or e['彻底消失'] then return nil end
     local attr=e['属性']
     local hp=type(attr)=='table' and tonumber(attr.hp) or nil
     if hp==nil or hp<=0 then return nil end
     if type(e['增加状态'])~='function' then return nil end
     return e
    end
   end
   return nil
  end

  local function merc_has_shield_buff_v348(merc)
   local buffs=type(merc)=='table' and merc['BUFF组'] or nil
   if type(buffs)~='table' then return false end
   for i=1,#buffs do
    local b=buffs[i]
    if type(b)=='table' then
     local ok_id,bid=true,nil
     if type(b['取标识'])=='function' then
      ok_id,bid=pcall(b['取标识'])
     end
     if ok_id and bid=='魔法盾' then
      local dead=false
      if type(b['已销毁'])=='function' then
       local ok_d,dv=pcall(b['已销毁'])
       if ok_d and dv then dead=true end
      end
      if not dead and type(b['已经消失'])=='function' then
       local ok_g,gv=pcall(b['已经消失'])
       if ok_g and gv then dead=true end
      end
      if not dead then return true end
     end
    end
   end
   return false
  end

  local function play_merc_shield_anim_v348(merc)
   hide_merc_shield_anim_v348()
   local gly=get_env_val('Gly独')
   local create_fn=type(gly)=='table' and gly['创建动画'] or nil
   if type(create_fn)~='function' then return end
   local ok_c,anim=pcall(create_fn,'法师技能')
   if not ok_c or type(anim)~='table' then return end
   pcall(function() anim['可视']=true end)
   local play_fn=anim['播放_绑定']
   if type(play_fn)=='function' then
    local ok_p=pcall(play_fn,'魔法盾_持续',0,0,0,true,1,nil,merc.id)
    if ok_p then
     st.anim=anim
     st.merc=merc
     st.merc_id=merc.id
     return
    end
   end
   if type(anim['销毁'])=='function' then pcall(anim['销毁']) end
  end

  local function sync_merc_magic_shield_v348(src_obj,attr_tbl)
   if S.__gm_loading_save_v299 then return end
   if type(attr_tbl)~='table' then return end
   local merc=find_live_merc_v348()
   if not merc then return end
   ensure_disappear_hook_v348()
   local merc_attr={}
   for k,v in pairs(attr_tbl) do
    merc_attr[k]=v
   end
   merc_attr['持续时间']=0
   if type(merc['清除状态'])=='function' then
    pcall(merc['清除状态'],merc,'魔法盾')
   end
   play_merc_shield_anim_v348(merc)
   local ok_add,added=pcall(merc['增加状态'],merc,'魔法盾',src_obj,merc_attr)
   if not ok_add or not added then
    hide_merc_shield_anim_v348()
   end
  end

  local function merc_shield_hit_done_v350(cur_frame,max_frame)
   if cur_frame~=max_frame then return end
   st.hit_active=false
   local anim=st.anim
   local merc=st.merc
   if type(anim)~='table' or type(merc)~='table' then return end
   local live=find_live_merc_v348()
   if live==merc and merc_has_shield_buff_v348(merc) then
    pcall(function() anim['可视']=true end)
    local play_fn=anim['播放_绑定']
    if type(play_fn)=='function' then
     pcall(play_fn,'魔法盾_持续',0,0,0,true,1,nil,merc.id)
    end
   end
  end

  local function play_merc_shield_hit_v350(merc)
   if type(merc)~='table' or not merc_has_shield_buff_v348(merc) then return end
   local live=find_live_merc_v348()
   if live~=merc then return end
   local t=type(now_ms)=='function' and now_ms() or nil
   if t~=nil and st.last_hit_ms~=nil and (t-st.last_hit_ms)>=0 and (t-st.last_hit_ms)<120 then
    return
   end
   local anim=st.anim
   if type(anim)~='table' or st.merc~=merc then
    play_merc_shield_anim_v348(merc)
    anim=st.anim
   end
   if type(anim)~='table' then return end
   register_shelp_v348(merc_shield_hit_done_v350,nil)
   pcall(function() anim['可视']=true end)
   local play_fn=anim['播放_绑定']
   if type(play_fn)=='function' then
    st.last_hit_ms=t
    st.hit_active=true
    pcall(play_fn,'魔法盾_受伤',0,0,1,true,1,merc_shield_hit_done_v350,merc.id)
   end
  end

  local function install_merc_shield_v348()
   ensure_disappear_hook_v348()
   register_shelp_v348(merc_shield_hit_done_v350,nil)
   local hero=S.Hero
   if type(hero)=='table' and type(hero['增加状态'])=='function' then
    if hero~=st.hero_ref or hero['增加状态']~=st.wrapped_hero_add then
     local orig=hero['增加状态']
     local function wrapped_hero_add(self,name,src_obj,attr_tbl,a4,a5)
      local res=orig(self,name,src_obj,attr_tbl,a4,a5)
      if res and name=='魔法盾' and not S.__gm_loading_save_v299 and type(attr_tbl)=='table' then
       pcall(sync_merc_magic_shield_v348,src_obj,attr_tbl)
      end
      return res
     end
     st.hero_ref=hero
     st.orig_hero_add=orig
     st.wrapped_hero_add=wrapped_hero_add
     hero['增加状态']=wrapped_hero_add
    end
   end
   local ev_cls=G_ROOT['类_事件']
   if type(ev_cls)=='table' and type(ev_cls['发生伤害'])=='function' then
    if ev_cls~=st.ev_cls_dmg_ref or ev_cls['发生伤害']~=st.wrapped_ev_dmg then
     local orig_dmg=ev_cls['发生伤害']
     local function wrapped_ev_dmg(self,a1,a2,a3,a4,a5,a6,a7,a8)
      local is_merc=(type(self)=='table' and st.merc~=nil and self==st.merc)
      local hp_before=is_merc and type(self['属性'])=='table' and tonumber(self['属性'].hp) or nil
      local r1,r2=orig_dmg(self,a1,a2,a3,a4,a5,a6,a7,a8)
      if is_merc and hp_before~=nil then
       local hp_after=type(self['属性'])=='table' and tonumber(self['属性'].hp) or nil
       if hp_after~=nil and hp_after>0 and hp_after<hp_before then
        pcall(play_merc_shield_hit_v350,self)
       end
      end
      return r1,r2
     end
     st.ev_cls_dmg_ref=ev_cls
     st.orig_ev_dmg=orig_dmg
     st.wrapped_ev_dmg=wrapped_ev_dmg
     ev_cls['发生伤害']=wrapped_ev_dmg
    end
   end
  end

  local function tick_merc_shield_v348()
   ensure_disappear_hook_v348()
   if st.anim~=nil then
    local live=find_live_merc_v348()
    if live==nil or live~=st.merc or not merc_has_shield_buff_v348(live) then
     hide_merc_shield_anim_v348()
    else
     local attr=live['属性']
     local cur_hp=type(attr)=='table' and tonumber(attr.hp) or nil
     if cur_hp~=nil then
      if st.last_merc_hp~=nil and cur_hp>0 and cur_hp<st.last_merc_hp then
       pcall(play_merc_shield_hit_v350,live)
      end
      st.last_merc_hp=cur_hp
     end
     if st.hit_active then
      local t=type(now_ms)=='function' and now_ms() or nil
      local obj=type(st.anim)=='table' and st.anim['对象'] or nil
      local gone=(type(obj)=='table' and obj['已经消失']==true)
      if gone or (t~=nil and st.last_hit_ms~=nil and (t-st.last_hit_ms)>=650) then
       st.hit_active=false
       pcall(function() st.anim['可视']=true end)
       local play_fn=st.anim['播放_绑定']
       if type(play_fn)=='function' then
        pcall(play_fn,'魔法盾_持续',0,0,0,true,1,nil,live.id)
       end
      end
     end
    end
   end
  end

  S.__gm_install_merc_shield_v348=install_merc_shield_v348
  S.__gm_tick_merc_shield_v348=tick_merc_shield_v348
  S.__gm_hide_merc_shield_anim_v348=hide_merc_shield_anim_v348
  pcall(install_merc_shield_v348)
 end)(S,G_ROOT,get_env_val,get_U,now_ms)

 -- v1.349 Friendly HP-Bar Overhead Combat Buff Squares (Hero + Mercenary + Friendly Summons)
 S.__gm_hp_buff_bar_boot_v349=(function(S,G_ROOT,get_U)
  local st=S.__gm_hp_buff_bar_state_v349
  if type(st)~='table' then
   st={
    hero_ref=nil,
    orig_hero_hp=nil,
    wrapped_hero_hp=nil,
    ev_cls_ref=nil,
    orig_ev_hp=nil,
    wrapped_ev_hp=nil,
    border_tex=nil,
    fill_tex={},
   }
   S.__gm_hp_buff_bar_state_v349=st
  end

  local SQ_SIZE=5
  local SQ_INNER=3
  local SQ_GAP=1
  local SQ_OFFSET_Y=2

  local BUFF_SPECS={
   {name='魔法盾',r=72,g=196,b=255},
   {name='神圣战甲术',r=255,g=212,b=64},
   {name='幽灵盾',r=178,g=118,b=255},
   {name='铁布衫',r=255,g=146,b=56},
   {name='破血狂杀',r=244,g=67,b=74},
   {name='凝血离魂',r=255,g=92,b=198},
  }
  local BUFF_INDEX={}
  for i=1,#BUFF_SPECS do
   BUFF_INDEX[BUFF_SPECS[i].name]=i
  end

  local function make_flat_tex_v349(w,h,r,g,b)
   local sys_g=G_ROOT.Sys
   local create=type(sys_g)=='table' and type(sys_g.get)=='function' and sys_g.get('win_tex') or nil
   if type(create)~='function' then return nil end
   local argb=G_ROOT.ARGB
   if type(argb)~='function' then return nil end
   local col=argb(255,r,g,b)
   local ok,tex=pcall(create,w,h,nil,nil,nil,col)
   if not ok or type(tex)~='table' then return nil end
   if type(tex['置标题'])=='function' then
    pcall(tex['置标题'],'',1,col,false,argb(255,0,0,0),0,0)
   end
   return tex
  end

  local function ensure_textures_v349(idx)
   if st.border_tex==nil then
    st.border_tex=make_flat_tex_v349(SQ_SIZE,SQ_SIZE,16,16,16)
   end
   local fill=st.fill_tex[idx]
   if fill==nil then
    local sp=BUFF_SPECS[idx]
    if sp then
     fill=make_flat_tex_v349(SQ_INNER,SQ_INNER,sp.r,sp.g,sp.b)
     st.fill_tex[idx]=fill
    end
   end
   return st.border_tex,fill
  end

  local function is_friendly_event_v349(actor)
   if type(actor)~='table' then return false end
   if actor['所属阵营']=='敌方' then return false end
   local hero=S.Hero
   if actor==hero or actor.id==0 then return true end
   local U=get_U()
   local merc_proxy=type(U)=='table' and U['佣兵对象'] or nil
   local merc_id=type(merc_proxy)=='table' and merc_proxy.id or nil
   if type(merc_id)=='number' and merc_id>0 and actor.id==merc_id then
    return true
   end
   if type(U)=='table' and (type(U['胚子考虑'])=='function' or type(U['胚子考虑'])=='table') then
    local ok_p,pdata=pcall(U['胚子考虑'])
    if ok_p and type(pdata)=='table' and pdata['分身术']==actor then
     return true
    end
   end
   local oid=actor['主人id']
   if oid==0 or (type(merc_id)=='number' and merc_id>0 and oid==merc_id) then
    return true
   end
   local cur=actor
   for _=1,8 do
    local pcfg=type(cur)=='table' and cur['宠物配置'] or nil
    local owner=type(pcfg)=='table' and pcfg['主人'] or nil
    if owner==nil then break end
    if type(owner)=='number' then
     if owner==0 or (type(merc_id)=='number' and merc_id>0 and owner==merc_id) then return true end
     break
    end
    if type(owner)~='table' then break end
    if owner==hero or owner.id==0 then return true end
    if type(merc_id)=='number' and merc_id>0 and owner.id==merc_id then return true end
    if owner==cur then break end
    cur=owner
   end
   return false
  end

  local function hp_bar_visible_v349(actor,is_hero)
   if type(actor)~='table' then return false end
   if actor['可视']==false or actor['已经消失'] or actor['彻底消失'] then return false end
   local attr=actor['属性']
   if type(attr)~='table' then return false end
   if not is_hero then
    if actor['出生中'] then return false end
    if attr['可视']==false then return false end
   end
   local hp=tonumber(attr.hp)
   if hp==nil or hp<=0 then return false end
   local mode=actor['血条显示方式']
   if mode==0 then return false end
   if mode==1 and not actor['焦点'] then return false end
   local pos=actor['屏幕坐标']
   local px,py=nil,nil
   if type(pos)=='table' and type(pos.x)=='number' and type(pos.y)=='number' then
    px,py=pos.x,pos.y
   else
    local mp=actor['地图坐标']
    local E=G_ROOT['Ae冻集']
    local off=type(E)=='table' and E['画面偏移'] or nil
    if type(mp)=='table' and type(off)=='table' and type(mp.x)=='number' and type(mp.y)=='number' then
     px=math.floor(mp.x+(tonumber(off.x) or 0))+(tonumber(actor['锚点x']) or 0)
     py=math.floor(mp.y+(tonumber(off.y) or 0))+(tonumber(actor['锚点y']) or 0)
    end
   end
   if px==nil or py==nil then return false end
   local spr=actor['血条_遮罩精灵'] or actor['血条_显示精灵']
   if type(spr)~='table' then return false end
   local bw,bh=tonumber(spr['宽度']),tonumber(spr['高度'])
   if bw==nil or bh==nil or bw<=0 or bh<=0 then return false end
   return true,px,py+(tonumber(actor['血条偏移']) or 0)*(tonumber(attr['模型大小']) or 1),bw,bh
  end

  local function draw_hp_buff_squares_v349(actor,is_hero)
   if not is_hero and not is_friendly_event_v349(actor) then return end
   local vis,bar_cx,bar_cy,bw,bh=hp_bar_visible_v349(actor,is_hero)
   if not vis then return end
   local buffs=actor['BUFF组']
   if type(buffs)~='table' or #buffs==0 then return end
   local active={}
   local any_active=false
   for i=1,#buffs do
    local b=buffs[i]
    if type(b)=='table' then
     local ok_id,bid=true,nil
     if type(b['取标识'])=='function' then
      ok_id,bid=pcall(b['取标识'])
     end
     local idx=ok_id and bid~=nil and BUFF_INDEX[bid] or nil
     if idx~=nil then
      local dead=false
      if type(b['已销毁'])=='function' then
       local ok_d,dv=pcall(b['已销毁'])
       if ok_d and dv then dead=true end
      end
      if not dead and type(b['已经消失'])=='function' then
       local ok_g,gv=pcall(b['已经消失'])
       if ok_g and gv then dead=true end
      end
      if not dead then
       active[idx]=true
       any_active=true
      end
     end
    end
   end
   if not any_active then return end
   local bar_left=bar_cx-math.ceil(bw/2)
   local bar_top=bar_cy-math.ceil(bh/2)
   local cy=bar_top-SQ_OFFSET_Y-(SQ_SIZE/2)
   local col=0
   for idx=1,#BUFF_SPECS do
    if active[idx] then
     local btex,ftex=ensure_textures_v349(idx)
     if type(btex)=='table' and type(btex['显示'])=='function'
      and type(ftex)=='table' and type(ftex['显示'])=='function' then
      local cx=bar_left+col*(SQ_SIZE+SQ_GAP)+(SQ_SIZE/2)
      pcall(btex['显示'],cx,cy)
      pcall(ftex['显示'],cx,cy)
      col=col+1
     end
    end
   end
  end

  local function install_hp_buff_bar_v349()
   local hero=S.Hero
   if type(hero)=='table' and type(hero['显示血条'])=='function' then
    if hero~=st.hero_ref or hero['显示血条']~=st.wrapped_hero_hp then
     local orig_h=hero['显示血条']
     local function wrapped_h(self,a1,a2,a3)
      local r=orig_h(self,a1,a2,a3)
      pcall(draw_hp_buff_squares_v349,self,true)
      local actors=S['屏幕事件组']
      if type(actors)=='table' then
       for i=1,#actors do
        local e=actors[i]
        if type(e)=='table' and e~=self then
         pcall(draw_hp_buff_squares_v349,e,false)
        end
       end
      end
      return r
     end
     st.hero_ref=hero
     st.orig_hero_hp=orig_h
     st.wrapped_hero_hp=wrapped_h
     hero['显示血条']=wrapped_h
    end
   end
  end

  S.__gm_install_hp_buff_bar_v349=install_hp_buff_bar_v349
  pcall(install_hp_buff_bar_v349)
 end)(S,G_ROOT,get_U)

 S.__gm_nocd_guard_boot_v353=(function(S,G_ROOT,get_U)
  local CHARGE_IDX_V353={
   ['烈火剑法']=1,
   ['翔空剑法']=2,
   ['莲月剑法']=3,
  }
  local FORBIDDEN_DEFAULT_V353={
   ['烈火剑法']=true,
   ['翔空剑法']=true,
   ['莲月剑法']=true,
   ['半月弯刀']=true,
   ['十方斩']=true,
  }
  local st={
   slot_cls=nil,
   orig_release=nil,
   wrap_release=nil,
   orig_update=nil,
   wrap_update=nil,
   orig_bind=nil,
   wrap_bind=nil,
   orig_set=nil,
   wrap_set=nil,
   hero_ref=nil,
   orig_cast=nil,
   wrap_cast=nil,
   blocked_release_count=0,
   blocked_cast_count=0,
   cleared_lock_count=0,
  }
  S.__gm_nocd_guard_state_v353=st

  local function is_forbidden_auto_skill_v353(name)
   if type(name)~='string' or name=='' then return true end
   if FORBIDDEN_DEFAULT_V353[name] then return true end
   local U=get_U()
   if type(U)=='table' and type(U['胚子考虑'])=='function' then
    local ok,cfg=pcall(U['胚子考虑'])
    if ok and type(cfg)=='table' and type(cfg['禁止练功'])=='table' then
     local bl=cfg['禁止练功']
     for i=1,#bl do
      if bl[i]==name then return true end
     end
    end
   end
   return false
  end

  local function read_slot_skill_v353(ctrl)
   if type(ctrl)~='table' then return nil end
   local ok1,sk1=pcall(function() return ctrl['技能'] end)
   if ok1 and type(sk1)=='string' and sk1~='' then return sk1 end
   local ok2,sk2=pcall(function() return ctrl['绑定技能'] end)
   if ok2 and type(sk2)=='string' and sk2~='' then return sk2 end
   local ok3,inner=pcall(function() return ctrl['对象'] end)
   if ok3 and type(inner)=='table' then
    local ok4,sk3=pcall(function() return inner['绑定技能'] end)
    if ok4 and type(sk3)=='string' and sk3~='' then return sk3 end
   end
   return nil
  end

  local function sanitize_auto_skill_lock_v353()
   local U=get_U()
   if type(U)~='table' then return false end
   local locked=U['技能快捷键']
   if locked==nil or locked==0 then return false end
   local sk=read_slot_skill_v353(locked)
   if is_forbidden_auto_skill_v353(sk) then
    U['技能快捷键']=0
    st.cleared_lock_count=st.cleared_lock_count+1
    return true
   end
   return false
  end

  local function hero_has_charge_v353(hero,skill_name)
   if type(hero)~='table' then return false end
   local buffs=nil
   if type(hero['取状态列表'])=='function' then
    local ok,res=pcall(hero['取状态列表'],hero)
    if ok and type(res)=='table' then buffs=res end
   end
   if type(buffs)=='table' and buffs[skill_name]~=nil then
    return true
   end
   local raw_buffs=hero['BUFF组']
   if type(raw_buffs)=='table' then
    for i=1,#raw_buffs do
     local b=raw_buffs[i]
     if type(b)=='table' and b['名称']==skill_name then
      local dead=false
      if b['已经消失']==true then dead=true end
      if not dead then return true end
     end
    end
   end
   local ac=hero['__gm_auto_charge_v216']
   local cidx=CHARGE_IDX_V353[skill_name]
   if cidx and type(ac)=='table' and type(ac.ready)=='table' and ac.ready[cidx] then
    return true
   end
   return false
  end

  local function install_nocd_guard_v353()
   local cls=G_ROOT['类_格子_技能格子']
   if type(cls)=='table' then
    if type(cls['释放'])=='function' and (cls~=st.slot_cls or cls['释放']~=st.wrap_release) then
     local orig_rel=cls['释放']
     local function wrapped_rel(self,a1,a2,a3)
      pcall(sanitize_auto_skill_lock_v353)
      local sk=type(self)=='table' and self['绑定技能'] or nil
      if is_forbidden_auto_skill_v353(sk) then
       st.blocked_release_count=st.blocked_release_count+1
       return false
      end
      return orig_rel(self,a1,a2,a3)
     end
     st.slot_cls=cls
     st.orig_release=orig_rel
     st.wrap_release=wrapped_rel
     cls['释放']=wrapped_rel
    end
    if type(cls['更新'])=='function' and cls['更新']~=st.wrap_update then
     local orig_upd=cls['更新']
     local function wrapped_upd(self,a1,a2,a3)
      local r1,r2=orig_upd(self,a1,a2,a3)
      pcall(sanitize_auto_skill_lock_v353)
      return r1,r2
     end
     st.orig_update=orig_upd
     st.wrap_update=wrapped_upd
     cls['更新']=wrapped_upd
    end
    if type(cls['更新快捷键绑定'])=='function' and cls['更新快捷键绑定']~=st.wrap_bind then
     local orig_b=cls['更新快捷键绑定']
     local function wrapped_b(self,a1,a2)
      local r1,r2=orig_b(self,a1,a2)
      pcall(sanitize_auto_skill_lock_v353)
      return r1,r2
     end
     st.orig_bind=orig_b
     st.wrap_bind=wrapped_b
     cls['更新快捷键绑定']=wrapped_b
    end
    if type(cls['置技能'])=='function' and cls['置技能']~=st.wrap_set then
     local orig_s=cls['置技能']
     local function wrapped_s(self,a1,a2)
      local r1,r2=orig_s(self,a1,a2)
      pcall(sanitize_auto_skill_lock_v353)
      return r1,r2
     end
     st.orig_set=orig_s
     st.wrap_set=wrapped_s
     cls['置技能']=wrapped_s
    end
   end

   local hero=S.Hero or S['控制对象']
   if type(hero)=='table' and type(hero['技能释放'])=='function' then
    if hero~=st.hero_ref or hero['技能释放']~=st.wrap_cast then
     local orig_c=hero['技能释放']
     local function wrapped_c(self,skill_name,a2,a3,a4,a5,a6,a7,a8,a9,a10)
      if type(skill_name)=='string' and CHARGE_IDX_V353[skill_name] then
       pcall(sanitize_auto_skill_lock_v353)
       if not hero_has_charge_v353(self,skill_name) then
        st.blocked_cast_count=st.blocked_cast_count+1
        return false
       end
      end
      return orig_c(self,skill_name,a2,a3,a4,a5,a6,a7,a8,a9,a10)
     end
     st.hero_ref=hero
     st.orig_cast=orig_c
     st.wrap_cast=wrapped_c
     hero['技能释放']=wrapped_c
    end
   end
  end

  local function tick_nocd_guard_v353()
   pcall(install_nocd_guard_v353)
   pcall(sanitize_auto_skill_lock_v353)
  end

  S.__gm_install_nocd_guard_v353=install_nocd_guard_v353
  S.__gm_tick_nocd_guard_v353=tick_nocd_guard_v353
  S.__gm_sanitize_auto_skill_lock_v353=sanitize_auto_skill_lock_v353
  pcall(install_nocd_guard_v353)
  pcall(sanitize_auto_skill_lock_v353)
 end)(S,G_ROOT,get_U)

 S.__gm_fusion_buff_boot_v354=(function(S,G_ROOT,get_U)
  local st={
   win_tbl=nil,
   orig_spirit_win=nil,
   wrap_spirit_win=nil,
   restored_during_fusion=false,
   restore_count=0,
   cleanup_count=0,
  }
  S.__gm_fusion_buff_state_v354=st

  local function get_fx_hero_v354()
   local fx=G_ROOT['FXru胃啪']
   if type(fx)=='table' then return fx end
   local ss=S.script_setting
   if type(ss)=='table' and type(ss['FXru胃啪'])=='table' then
    return ss['FXru胃啪']
   end
   return nil
  end

  local function hero_has_buff_v354(buff_name)
   local fx=get_fx_hero_v354()
   if type(fx)=='table' and type(fx['取状态列表'])=='function' then
    local ok,list=pcall(fx['取状态列表'])
    if ok and type(list)=='table' and list[buff_name]~=nil then
     return true
    end
   end
   local hero=S.Hero or S['控制对象']
   if type(hero)=='table' then
    if type(hero['取状态列表'])=='function' then
     local ok,list=pcall(hero['取状态列表'],hero)
     if ok and type(list)=='table' and list[buff_name]~=nil then
      return true
     end
    end
    local raw=hero['BUFF组']
    if type(raw)=='table' then
     for i=1,#raw do
      local b=raw[i]
      if type(b)=='table' and b['名称']==buff_name and b['已经消失']~=true then
       return true
      end
     end
    end
   end
   return false
  end

  local function build_spirit_bonus_v354()
   local U=get_U()
   if type(U)~='table' then return nil,false end
   if type(U['聊天即可'])~='function' or type(U['胚子考虑'])~='function' then
    return nil,false
   end
   local ok1,chat_cfg=pcall(U['聊天即可'])
   local ok2,pz_cfg=pcall(U['胚子考虑'])
   if not (ok1 and type(chat_cfg)=='table' and type(chat_cfg['技能'])=='table') then
    return nil,false
   end
   if not (ok2 and type(pz_cfg)=='table' and type(pz_cfg['灵灵'])=='table' and type(pz_cfg['灵灵']['名称'])=='table') then
    return nil,false
   end
   local sk_list=chat_cfg['技能']
   local ll_map=pz_cfg['灵灵']['名称']
   local out={}
   local has_any=false
   for i=10,22 do
    local k=sk_list[i]
    if k~=nil and ll_map[k]~=nil then
     out[k]=ll_map[k]
     has_any=true
    end
   end
   return out,has_any
  end

  local function restore_spirit_buff_v354()
   local fx=get_fx_hero_v354()
   if type(fx)~='table' or type(fx['增加状态'])~='function' then return false end
   local bonus,has_any=build_spirit_bonus_v354()
   if not has_any then return false end
   local ok=pcall(fx['增加状态'],'灵体状态',0,bonus)
   if ok then
    st.restored_during_fusion=true
    st.restore_count=st.restore_count+1
    return true
   end
   return false
  end

  local function install_fusion_buff_v354()
   local U=get_U()
   if type(U)~='table' then return end
   local win=U['窗口相关']
   if type(win)=='table' and type(win['灵体窗口'])=='function' then
    if win~=st.win_tbl or win['灵体窗口']~=st.wrap_spirit_win then
     local orig_fn=win['灵体窗口']
     local function wrapped_fn(a1,a2,a3,a4)
      local fusing=(a1=='召回') and hero_has_buff_v354('主灵融合')
      local r1,r2=orig_fn(a1,a2,a3,a4)
      if fusing and hero_has_buff_v354('主灵融合') and not hero_has_buff_v354('灵体状态') then
       pcall(restore_spirit_buff_v354)
      end
      return r1,r2
     end
     st.win_tbl=win
     st.orig_spirit_win=orig_fn
     st.wrap_spirit_win=wrapped_fn
     win['灵体窗口']=wrapped_fn
    end
   end
  end

  local function tick_fusion_buff_v354()
   pcall(install_fusion_buff_v354)
   if hero_has_buff_v354('主灵融合') then
    if not hero_has_buff_v354('灵体状态') then
     pcall(restore_spirit_buff_v354)
    end
   elseif st.restored_during_fusion then
    st.restored_during_fusion=false
    local U=get_U()
    local has_spirit=(type(U)=='table' and U['灵体对象']~=nil)
    if not has_spirit and hero_has_buff_v354('灵体状态') then
     local fx=get_fx_hero_v354()
     if type(fx)=='table' and type(fx['删除状态'])=='function' then
      pcall(fx['删除状态'],'灵体状态')
      st.cleanup_count=st.cleanup_count+1
     end
    end
   end
  end

  S.__gm_install_fusion_buff_v354=install_fusion_buff_v354
  S.__gm_tick_fusion_buff_v354=tick_fusion_buff_v354
  pcall(install_fusion_buff_v354)
 end)(S,G_ROOT,get_U)

 local function pickup_frame(ARG_U,ARG_G)
  if type(S.__gm_ac_tick_v355)=='function' then pcall(S.__gm_ac_tick_v355,now_ms()) end
  -- Re-ensure merc ranged, name, repeat auto-cast & ground color hooks (immune to game_start / save reload)
  if type(G_ROOT.地图物品类)=='table' and G_ROOT.地图物品类.初始化~=ground_init_state_v336.wrapped_fn then
   pcall(install_ground_color_v336)
  end
  if G_ROOT.__gm_merc_visual_prepare_v255~=wrapped_prepare_v303
   or G_ROOT.__gm_merc_visual_step_v255~=wrapped_step_v340 then
   pcall(install_merc_ranged_v301)
  end
  if (type(G_ROOT.类_事件)=='table' and G_ROOT.类_事件.播放指定动作~=merc_skill_resp_v341.action_wrap)
   or (type(G_ROOT.特效类)=='table' and G_ROOT.特效类.初始化~=merc_skill_resp_v341.fx_wrap) then
   pcall(install_merc_skill_resp_v341)
  end
  if G_ROOT.__gm_merc_name_v253~=wrapped_merc_name_v332
   or (type(S.script_setting)=='table' and S.script_setting.__gm_merc_name_v253~=wrapped_merc_name_v332) then
   pcall(install_merc_name_v332)
  end
  local hero_r=S.Hero or S.控制对象
  if type(hero_r)=='table' and hero_r.__gm_repeat_control_v229~=repeat_state_v335.wrapped_fn then
   pcall(install_repeat_control_v335)
  end
  local cur_laishi=is_laishi()
  if not auto_state.btn_installed and cur_laishi then
   pcall(install_autopickup_btn)
  end
  if wh_state.last_laishi~=cur_laishi or (cur_laishi and (not wh_state.btn_installed or not wh_state.old_hidden)) then
   pcall(sync_warehouse_btn_v307)
  end
  if save_btn_state_v342.last_laishi~=cur_laishi or (cur_laishi and not save_btn_state_v342.btn_installed) then
   pcall(sync_save_btn_v342)
  end
  if type(S.__gm_wal_frame_tick_v343)=='function' then
   pcall(S.__gm_wal_frame_tick_v343)
  end
  if type(G_ROOT.类_事件)=='table' and type(S.__gm_boss_cycle_state_v347)=='table'
   and G_ROOT.类_事件.死亡~=S.__gm_boss_cycle_state_v347.wrapped_die then
   pcall(S.__gm_install_boss_cycle_v347)
  end
  if type(S.__gm_boss_cycle_tick_v347)=='function' then
   pcall(S.__gm_boss_cycle_tick_v347)
  end
  if type(S.__gm_merc_shield_state_v348)=='table' then
   local ms_st=S.__gm_merc_shield_state_v348
   if (type(S.Hero)=='table' and S.Hero['增加状态']~=ms_st.wrapped_hero_add)
    or (type(G_ROOT['类_事件'])=='table' and G_ROOT['类_事件']['发生伤害']~=ms_st.wrapped_ev_dmg) then
    pcall(S.__gm_install_merc_shield_v348)
   end
  end
  if type(S.__gm_tick_merc_shield_v348)=='function' then
   pcall(S.__gm_tick_merc_shield_v348)
  end
  if type(S.__gm_hp_buff_bar_state_v349)=='table' then
   local hb_st=S.__gm_hp_buff_bar_state_v349
   if type(S.Hero)=='table' and S.Hero['显示血条']~=hb_st.wrapped_hero_hp then
    pcall(S.__gm_install_hp_buff_bar_v349)
   end
  end
  if type(S.__gm_tick_nocd_guard_v353)=='function' then
   pcall(S.__gm_tick_nocd_guard_v353)
  end
  if type(S.__gm_tick_fusion_buff_v354)=='function' then
   pcall(S.__gm_tick_fusion_buff_v354)
  end
  if bp_drop_state.last_laishi~=cur_laishi or (cur_laishi and bp_drop_state.applied_count==0) then
   pcall(sync_boss_blueprint_drops_v309)
  end
  if cur_laishi then
   if (not job_heal_state_v339.healed) or (S.包裹物品组~=job_heal_state_v339.bag_ref) then
    pcall(job_heal_state_v339.sync,false)
   end
   local U_tip=get_U()
   local disp_tip=type(U_tip)=='table' and U_tip.托管显示 or nil
   if type(disp_tip)=='table' and disp_tip.道具~=tooltip_state_v311.wrapped_fn then
    pcall(sync_tooltip_v311)
   end
   local wr_set=type(U_tip)=='table' and U_tip.窗口相关 or nil
   local qs_set=S.tbl_qs
   local box_set=type(qs_set)=='table' and qs_set.qs_item_box or nil
   local shelp_miss=(type(S.shelp)=='table' and set_state_v319.wrapped_box_key~=nil and S.shelp[set_state_v319.wrapped_box_key]==nil)
   if (not set_state_v319.req_applied) or (not set_state_v319.initial_recalc_done)
    or (not set_state_v319.names_applied) or (not set_state_v319.names_bag_migrated)
    or (type(U_tip)=='table' and U_tip.天竺葵家~=nil and U_tip.天竺葵家~=set_state_v319.req_fn)
    or (type(wr_set)=='table' and (wr_set.套装属性~=set_state_v319.wrapped_hero_set or wr_set.佣兵套装~=set_state_v319.wrapped_merc_set))
    or (type(box_set)=='table' and box_set.Main~=set_state_v319.wrapped_box)
    or shelp_miss then
    pcall(sync_set_system_v319,false)
   end
   local need_gem_sync=(type(wr_set)=='table' and (wr_set.宝石属性~=gem_split_state_v330.wrapped_hero_gem or wr_set.佣兵宝石~=gem_split_state_v330.wrapped_merc_gem))
   if not need_gem_sync and type(U_tip)=='table' and (type(U_tip.啾啾啵啵)=='function' or type(U_tip.啾啾啵啵)=='table') then
    local ok_gd,gdata=pcall(U_tip.啾啾啵啵)
    if ok_gd and type(gdata)=='table' then
     if (type(gdata.行会)=='table' and gdata.行会~=gem_split_state_v330.migrated_guild_ref)
      or (type(gdata.佣兵行会)=='table' and gdata.佣兵行会~=gem_split_state_v330.migrated_merc_ref) then
      need_gem_sync=true
     end
    end
   end
   if need_gem_sync then
    pcall(sync_gem_split_v330,false)
   end
   if gem_split_state_v330.need_tip_refresh and not S.__gm_loading_save_v299 then
    gem_split_state_v330.need_tip_refresh=false
    for _,eq_id in ipairs({5,6,7,8,401,402,403,404}) do
     pcall(refresh_slot_tooltip_v322,eq_id,false)
    end
   end
   if S.__gm_loading_save_v299 then
    merc_name_need_bag_refresh_v332=true
    set_state_v319.need_dup_tip_refresh=true
   elseif (merc_name_need_bag_refresh_v332 or S.包裹物品组~=merc_name_bag_synced_ref_v332) and type(S.包裹物品组)=='table' then
    merc_name_need_bag_refresh_v332=false
    merc_name_bag_synced_ref_v332=S.包裹物品组
    pcall(refresh_non_merc_weapon_tooltips_v332)
   end
   if set_state_v319.need_dup_tip_refresh and not S.__gm_loading_save_v299 and type(S.包裹物品组)=='table' then
    set_state_v319.need_dup_tip_refresh=false
    pcall(set_state_v319.refresh_actor_enchant_slots,false,nil,nil)
    pcall(set_state_v319.refresh_actor_enchant_slots,true,nil,nil)
   end
  elseif set_state_v319.req_applied or set_state_v319.names_applied then
   pcall(sync_set_system_v319,false)
  end
  local eng=G_ROOT.引擎
  local L=G_ROOT.L常量
  local E=G_ROOT.Ae冻集
  local manual=E and E.屏幕焦点 and eng and L and type(eng.取按键按下)=='function' and eng:取按键按下(L.键_ALT)
  if manual then
   local t=now_ms()
   if t~=nil then auto_state.last_ms=t end
   run_range_pickup(ARG_U,ARG_G,false,0)
   return
  end
  local mode=get_auto_mode()
  if mode==0 then return end
  if not is_laishi() then return end
  if auto_state.active or G_ROOT.__gm_range_pickup_guard then return end
  local t=now_ms()
  if t==nil then return end
  if auto_state.last_ms~=nil then
   if t<auto_state.last_ms then
    auto_state.last_ms=t
    return
   end
   if t-auto_state.last_ms<CHECK_INTERVAL_MS then return end
  end
  auto_state.last_ms=t
  if auto_precheck_has_item() then
   run_range_pickup(ARG_U,ARG_G,true,mode)
  end
 end

 pcall(job_heal_state_v339.sync,false)
 pcall(sync_tooltip_v311)
 pcall(sync_set_system_v319,false)
 pcall(sync_gem_split_v330,false)
 pcall(sync_save_btn_v342)
 -- __GM_AC_PAYLOAD_V355__
 G_ROOT.__gm_pickup_frame_v299=pickup_frame
 S.__gm_pickup_frame_v299=pickup_frame
