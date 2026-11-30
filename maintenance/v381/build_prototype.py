"""Build the isolated v1.381 WAL slot-collection prototype."""
from pathlib import Path
import hashlib
import sys
import textwrap

HERE=Path(__file__).resolve().parent
MAINT=HERE.parent
BASE=MAINT/'game_v380.res'
BASE_SHA='14740c1629a495ae23fd5a7225ecf78a2e736e9950acde6a920aebce44795cb9'
OUTPUT=MAINT/'game_v381.res'
sys.path.insert(0,str(MAINT))
from ljtool import rc4
from patch_v201 import set_string
from patch_v372 import ARCHIVE_CIPHER,bump_versions,module_packet,update_database_tag
from patch_v374 import replace_once
from resource_tools import decode


def snippet(name):
    return (HERE/name).read_text(encoding='utf-8-sig').rstrip()+'\n\n'


def edit_core(core):
    original="local GAME_PATCH_VER='1.380'"
    core=replace_once(core,original,"local GAME_PATCH_VER='1.381'")
    anchor=' local function audit_owned_slots_v355(bag_tbl,seal_unsigned)'
    core=replace_once(core,anchor,snippet('audit_guard.lua')+
        ' local function audit_owned_slots_v355(bag_tbl,seal_unsigned,stage,collect_slot)')
    first=core.index(b' local function audit_owned_slots_v355(')
    last=core.index(b'-- Module 8:',first)
    audit=core[first:last]
    audit=replace_once(audit,"   if type(sid)=='number' and type(slot)=='table' and type(slot['道具'])=='table' then\n    local it=slot['道具']",
'''   local physical=type(sid)=='number' and type(slot)=='table'
   if stage and not stage.fallback and physical and getmetatable(slot)~=nil then stage.fallback=true end
   if physical and type(slot['道具'])=='table' then
    local it=slot['道具']
    if stage and not stage.fallback and audit_uses_proxy(slot,it) then stage.fallback=true end''')
    audit=replace_once(audit,'     seen_uid[uid]=sid\n    end\n   end',
'''     seen_uid[uid]=sid
    end
    if stage and not stage.fallback then collect_slot(stage,sid,it) end
   end''')
    audit=replace_once(audit,
        "    if (not has_sig) and seal_unsigned==true then",
        "    if (not has_sig) and seal_unsigned==true then\n     if stage then stage.fallback=true end")
    audit=replace_once(audit,
        "     if seal_unsigned and #ex_pre.__gm_isig==16 then sign_item_v355(it) end",
        "     if seal_unsigned and #ex_pre.__gm_isig==16 then\n"
        "      if stage then stage.fallback=true end\n      sign_item_v355(it)\n     end")
    return core[:first]+audit+core[last:]


def edit_runtime(runtime):
    def edit(old,new):
        nonlocal runtime
        runtime=replace_once(runtime,old,new)
    edit(' local function wal_fast_copy(t,depth,detached)\n  local raw=unproxy(t)',
''' local function wal_fast_copy(t,depth,detached)
  local raw
  if detached and detached.pure_copy and type(t)=='table' then
   local source=rawget(t,'__数据')
   raw=type(source)=='table' and source or t
   if getmetatable(raw)~=nil then
    detached.unsafe=true
    return nil
   end
  else
   raw=unproxy(t)
  end''')
    start=runtime.index(b'           r3[cname]={')
    end=runtime.index(b'\n           }',start)+len(b'\n           }')
    previous=runtime[start:end].decode('gbk')
    fields=previous[previous.index('{')+1:previous.rindex('}')].strip('\n')
    fields=textwrap.indent(textwrap.dedent(fields).rstrip(),'   ')
    helper=' local function wal_project_item(item,detached)\n  return {\n'+fields+'\n  }\n end\n\n'
    edit(previous,'           r3[cname]=wal_project_item(item,detached)')
    edit(' local function wal_copy_controls(r3,r4,bag_slots,detached)',
         helper+snippet('fused_controls.lua')+' local function wal_copy_controls(r3,r4,bag_slots,detached)')
    edit(' local function audit_save_bag(api,bag)\n  local ok,reason=api.audit_owned_slots(bag,true)',
''' local function audit_save_bag(api,bag,stage,collect_slot)
  local ok,reason=api.audit_owned_slots(bag,true,stage,collect_slot)''')
    edit('''   -- Native buff and snapshot callbacks have returned. Check the complete live bag,
   -- including excluded slots and UID collisions, before copying any item.
   audited_bag=S.包裹物品组
   if active_transaction or not audit_save_bag(ac_api,audited_bag) then return false end
   phase_end=perf.clock()
   perf.bag_audit=phase_end-measured
   perf.check=perf.check+perf.bag_audit
   measured=phase_end
   wal_copy_controls(r32[1],r32[2],audited_bag,detached)
   phase_end=perf.clock()
   perf.control_copy=phase_end-measured''',
'''   -- Snapshot callbacks have returned. Audit every physical slot in this frame.
   -- Staged items become visible only after the complete audit succeeds.
   audited_bag=S.包裹物品组
   if active_transaction then return false end
   local staged=wal_index_controls(audited_bag)
   local audit_started=perf.clock()
   if not audit_save_bag(ac_api,audited_bag,staged,wal_capture_audited_slot) then return false end
   local audit_ended=perf.clock()
   perf.bag_audit=audit_ended-audit_started
   perf.check=perf.check+perf.bag_audit
   if staged and not staged.fallback then
    r32[1],r32[2]=staged.items,staged.bindings
    for t in pairs(staged.detached.copies) do detached.copies[t]=t end
    detached.count=detached.count+staged.detached.count
    perf.fused_slots=staged.seen
   else
    wal_copy_controls(r32[1],r32[2],audited_bag,detached)
    perf.control_fallback=true
   end
   phase_end=perf.clock()
   perf.control_copy=(audit_started-measured)+(phase_end-audit_ended)
   perf.bag_controls=phase_end-measured''')
    edit(r'freeze_ms=%.3f reused_trees=%d\n',
         r'freeze_ms=%.3f reused_trees=%d bag_controls_ms=%.3f fused_slots=%d control_fallback=%s\n')
    edit('row.snapshot_freeze or 0,row.reused_trees or 0))',
         'row.snapshot_freeze or 0,row.reused_trees or 0,\n          row.bag_controls or 0,row.fused_slots or 0,tostring(row.control_fallback==true)))')
    return runtime.replace(b'1.380',b'1.381')


def build():
    base=BASE.read_bytes()
    assert hashlib.sha256(base).hexdigest()==BASE_SHA
    outer,mods=decode(base,(12,14))
    database,system=mods[12],mods[14]
    original=outer.protos[0].gc(12)
    bump_versions(database,system,b'1.380',b'1.381')
    packet=module_packet(database)
    set_string(outer.protos[0],12,packet)
    offset=update_database_tag(system,outer,base,original,packet,old_version=b'1.380',
        edit_runtime=edit_runtime,edit_core=edit_core)
    set_string(outer.protos[0],14,module_packet(system).hex().upper().encode())
    body=outer.rebuild()
    start=len(body)+len(base[-10:])-offset
    assert body[start:start+len(packet)]==packet
    result=rc4(body,ARCHIVE_CIPHER)+base[-10:]
    OUTPUT.write_bytes(result)
    print(OUTPUT,len(result),hashlib.sha256(result).hexdigest())


if __name__=='__main__':
    build()
