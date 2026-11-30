"""Build a profiled v1.379 control and a v1.380 copy optimization from the verified base."""
from pathlib import Path
import argparse
import hashlib
import sys

HERE = Path(__file__).resolve().parent
MAINT = HERE.parent
BASE = MAINT / 'game_v379.res'
BASE_SHA = 'e949b515fbc57b8360613b3545ac8c4b53c466a4896f8a745e323c6a2c2ad917'
sys.path.insert(0, str(MAINT))
from ljtool import rc4
from patch_v201 import set_string
from patch_v372 import ARCHIVE_CIPHER, bump_versions, module_packet, update_database_tag
from patch_v374 import replace_once
from resource_tools import decode

def edit_runtime(runtime, optimize):
    def edit(old, new):
        nonlocal runtime
        runtime = replace_once(runtime, old, new)

    edit('  perf.check=perf.check+perf.clock()-started\n  local measured=perf.clock()\n  local r32,wal_ptime=wal_build_snapshot(hero_data,automatic,quest_keys)',
'''  local measured=perf.clock()
  perf.capture_check=measured-started
  perf.check=perf.check+perf.capture_check
  local r32,wal_ptime=wal_build_snapshot(hero_data,automatic,quest_keys)''')
    edit('  perf.snapshot=(perf.snapshot or 0)+perf.clock()-measured\n  measured=perf.clock()',
'''  local phase_end=perf.clock()
  perf.snapshot_build=phase_end-measured
  perf.snapshot=(perf.snapshot or 0)+perf.snapshot_build
  measured=phase_end''')
    edit('   perf.check=perf.check+perf.clock()-measured\n   measured=perf.clock()\n   wal_copy_controls(r32[1],r32[2],audited_bag)\n   perf.snapshot=perf.snapshot+perf.clock()-measured\n   measured=perf.clock()',
'''   phase_end=perf.clock()
   perf.bag_audit=phase_end-measured
   perf.check=perf.check+perf.bag_audit
   measured=phase_end
   wal_copy_controls(r32[1],r32[2],audited_bag)
   phase_end=perf.clock()
   perf.control_copy=phase_end-measured
   perf.snapshot=perf.snapshot+perf.control_copy
   measured=phase_end''')
    edit('   if not ok_p then\n    if is_manual',
         '   perf.role_prepare=perf.clock()-measured\n   if not ok_p then\n    if is_manual')
    edit('   measured=perf.clock()\n   wal_auto_push(job,wal_freeze_snapshot(r32,{},1))\n   perf.snapshot=perf.snapshot+perf.clock()-measured',
'''   measured=perf.clock()
   local frozen=wal_freeze_snapshot(r32,{},1)
   perf.snapshot_freeze=perf.clock()-measured
   wal_auto_push(job,frozen)
   perf.snapshot=perf.snapshot+perf.snapshot_freeze''')
    edit(r'join_peak_ms=%.3f\n',r'join_peak_ms=%.3f capture_check_ms=%.3f snapshot_build_ms=%.3f bag_audit_ms=%.3f control_copy_ms=%.3f role_prepare_ms=%.3f freeze_ms=%.3f reused_trees=%d\n')
    edit('row.join_peak or 0))',
'''row.join_peak or 0,
          row.capture_check or 0,row.snapshot_build or 0,row.bag_audit or 0,row.control_copy or 0,
          row.role_prepare or 0,row.snapshot_freeze or 0,row.reused_trees or 0))''')
    if not optimize:
        return runtime

    edit(' local function wal_fast_copy(t,depth)', ' local function wal_fast_copy(t,depth,detached)')
    edit("     out[k]=wal_fast_copy(v,d)",'''     if detached and k=='__数据' then detached.has_wrapper=true end
     out[k]=wal_fast_copy(v,d,detached)''')
    edit(' local function wal_emit_scalar(out,n,v)',
''' -- Reuse only output trees that the freeze pass would not unwrap further.
 -- A copied table with a nested __数据 wrapper still follows the original path.
 local function wal_copy_detached(value,detached)
  if not detached then return wal_fast_copy(value,0) end
  detached.has_wrapper=false
  local copy=wal_fast_copy(value,0,detached)
  if type(copy)=='table' and not detached.has_wrapper then
   detached.copies[copy]=copy
   detached.count=detached.count+1
  end
  return copy
 end

 local function wal_emit_scalar(out,n,v)''')
    edit(' local function wal_copy_controls(r3,r4,bag_slots)', ' local function wal_copy_controls(r3,r4,bag_slots,detached)')
    edit('属性=wal_fast_copy(item.属性,0)', '属性=wal_copy_detached(item.属性,detached)')
    edit('附加=wal_fast_copy(item.附加,0)', '附加=wal_copy_detached(item.附加,detached)')
    edit('r16[bid]=wal_fast_copy(bat,0)', 'r16[bid]=wal_copy_detached(bat,detached)')
    edit(' local function wal_build_snapshot(hero_data,defer_controls,quest_keys)',
         ' local function wal_build_snapshot(hero_data,defer_controls,quest_keys,detached)')
    edit('  local r32,wal_ptime=wal_build_snapshot(hero_data,automatic,quest_keys)',
'''  local detached=automatic and {copies={},count=0} or nil
  local r32,wal_ptime=wal_build_snapshot(hero_data,automatic,quest_keys,detached)''')
    edit('   wal_copy_controls(r32[1],r32[2],audited_bag)', '   wal_copy_controls(r32[1],r32[2],audited_bag,detached)')
    edit('   local frozen=wal_freeze_snapshot(r32,{},1)',
'''   local frozen=wal_freeze_snapshot(r32,detached.copies,1)
   perf.reused_trees=detached.count''')
    return runtime.replace(b'1.379', b'1.380')


def build(optimize):
    base=BASE.read_bytes()
    assert hashlib.sha256(base).hexdigest()==BASE_SHA
    outer, mods=decode(base,(12,14))
    database, system=mods[12],mods[14]
    original=outer.protos[0].gc(12)
    if optimize:
        bump_versions(database,system,b'1.379',b'1.380')
    packet=module_packet(database) if optimize else original
    set_string(outer.protos[0],12,packet)
    edit_core=lambda core: replace_once(core,"local GAME_PATCH_VER='1.379'","local GAME_PATCH_VER='1.380'")
    offset_from_end=update_database_tag(system,outer,base,original,packet,old_version=b'1.379',
        edit_runtime=lambda runtime: edit_runtime(runtime,optimize),edit_core=edit_core if optimize else None)
    set_string(outer.protos[0],14,module_packet(system).hex().upper().encode())
    body=outer.rebuild()
    offset=len(body)+len(base[-10:])-offset_from_end
    assert body[offset:offset+len(packet)]==packet
    output=MAINT / ('game_v380.res' if optimize else 'game_v379_profiled.res')
    resource=rc4(body,ARCHIVE_CIPHER)+base[-10:]
    output.write_bytes(resource)
    print(output,len(resource),hashlib.sha256(resource).hexdigest())

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('variant',choices=('baseline','optimized'))
    build(parser.parse_args().variant=='optimized')
