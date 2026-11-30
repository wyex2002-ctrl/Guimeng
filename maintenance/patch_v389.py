"""Keep the Laishi template audit in sync with the native skill setter."""

import hashlib

from ljtool import rc4
from patch_v139 import abc, ad
from patch_v201 import set_string
from patch_v289 import splice
from patch_v363 import small_key
from patch_v372 import ARCHIVE_CIPHER, bump_versions, module_packet, update_database_tag
from patch_v374 import replace_once
from patch_v388 import HERE, OUTPUT as BASE
from resource_tools import decode


OUTPUT = HERE / "game_v389.res"
BASE_SHA = "b7c66d6badbd2807859c2e68325f1571d4c097a3a87435d8988dc35343665015"
OLD, NEW = b"1.388", b"1.389"


def patch_skill_setter(system):
    p = system.protos[221]
    assert p.bc[16] == ad("KPRI", 2, 1)
    assert p.bc[369] == abc("CALL", 3, 1, 2) and p.bc[370] == ad("UGET", 3, 0)
    call = p.frame
    p.frame += 3
    plan_key = small_key(p, "__gm_plan_skill_template_v389")
    finish_key = small_key(p, "__gm_finish_skill_template_v389")
    begin = [
        ad("UGET", call, 0), abc("TGETS", call, call, plan_key), ad("ISF", 0, call), 0,
        ad("MOV", call + 1, 0), ad("MOV", call + 2, 1), abc("CALL", call, 2, 3),
        ad("IST", 0, call), 0, ad("RET1", call, 2), p.bc[16],
    ]
    finish = [
        ad("UGET", call, 0), abc("TGETS", call, call, finish_key), ad("ISF", 0, call), 0,
        ad("MOV", call + 1, 0), abc("CALL", call, 2, 2),
        ad("IST", 0, call), 0, ad("RET1", call, 2), p.bc[370],
    ]
    system.protos[221] = splice(p, {16: begin, 370: finish}, [
        (16, 3, (16, 10), call), (16, 8, (16, 10), call),
        (370, 3, (370, 9), call), (370, 7, (370, 9), call),
    ])


def edit_core(core):
    source = (HERE / "skill_template_v389.lua").read_text(encoding="utf-8").encode("gbk")
    core = replace_once(core, b"local GAME_PATCH_VER='1.388'", b"local GAME_PATCH_VER='1.389'")
    core = replace_once(core, b" local function audit_live_templates()\n",
                        source + b"\n local function audit_live_templates()\n")
    return replace_once(core, b"""     if not observed then return trigger_silent_exit('E_RUNTIME_TEMPLATE','templates') end
     for i=1,#state.fields do
      if observed[i]~=expected[i] then return trigger_silent_exit('E_RUNTIME_TEMPLATE','templates') end
     end
""", b"""     if not check_template_row(state,name,expected,observed) then return false end
""")


def edit_runtime(runtime):
    # The planner and the existing writer must use the same mana conversion.
    original = """  local function halve_one(name)
   if not is_laishi() then return false end
   local grp=S.游戏技能组
   if type(grp)~='table' or name==nil then return false end
   local sk=grp[name]
   if type(sk)~='table' then return false end
   local cur=tonumber(sk.消耗魔法)
   if type(cur)~='number' or cur~=cur or cur==math.huge or cur==-math.huge or cur<=0 then
    return false
   end
   local rec=st.applied[name]
   if type(rec)=='table' and rec.halved==cur then
    return true
   end
   local nv=math.floor(cur/2)
   if nv<1 then nv=1 end
   sk.消耗魔法=nv
   st.applied[name]={raw=cur,halved=nv}
   return true
  end
"""
    updated = """  local function half_mana_value(name,value)
   local cur=tonumber(value)
   if not cur or cur~=cur or cur==math.huge or cur<=0 then return value,false end
   local rec=st.applied[name]
   if type(rec)=='table' and rec.halved==cur then return value,true end
   return math.max(1,math.floor(cur/2)),true,cur
  end
  S.__gm_half_mp_value_v389=half_mana_value
  local function halve_one(name)
   if not is_laishi() then return false end
   local grp=S.游戏技能组
   if type(grp)~='table' or name==nil then return false end
   local sk=grp[name]
   if type(sk)~='table' then return false end
   local nv,valid,raw=half_mana_value(name,sk.消耗魔法)
   if raw then
    sk.消耗魔法=nv
    st.applied[name]={raw=raw,halved=nv}
   end
   return valid
  end
"""
    return replace_once(runtime, original.encode("gbk"), updated.encode("gbk")).replace(OLD, NEW)


def build():
    base = BASE.read_bytes()
    assert hashlib.sha256(base).hexdigest() == BASE_SHA
    outer, modules = decode(base, (12, 14))
    database, system = modules[12], modules[14]
    original = outer.protos[0].gc(12)
    bump_versions(database, system, OLD, NEW)
    patch_skill_setter(system)
    packet = module_packet(database)
    set_string(outer.protos[0], 12, packet)
    offset_from_end = update_database_tag(
        system, outer, base, original, packet, old_version=OLD,
        edit_runtime=edit_runtime, edit_core=edit_core,
    )
    set_string(outer.protos[0], 14, module_packet(system).hex().upper().encode("ascii"))
    body = outer.rebuild()
    offset = len(body) + len(base[-10:]) - offset_from_end
    assert body[offset:offset + len(packet)] == packet
    resource = rc4(body, ARCHIVE_CIPHER) + base[-10:]
    OUTPUT.write_bytes(resource)
    print(OUTPUT, len(resource), hashlib.sha256(resource).hexdigest())


if __name__ == "__main__":
    build()
