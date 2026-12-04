"""Credit ordinary and learned enhanced summon practice on Laishi recalls."""

from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path

from ljtool import rc4
from patch_v139 import abc, ad, gcid
from patch_v201 import set_string
from patch_v289 import splice
from patch_v372 import ARCHIVE_CIPHER, bump_versions, module_packet, update_database_tag
from patch_v392 import HERE, edit_source
from patch_v404_test import SUMMONERS
from patch_v411 import OUTPUT as BASE
from register_gaps_v406 import Flow, captures
from resource_tools import decode


BASE_SHA = 'f5047f8bde9afb862a0cd9bdc5995613a591c1f4094f16055c97baed4f79fc41'
OUTPUT = HERE / 'game_v412.res'
OLD, NEW = b'1.411', b'1.412'
PRACTICE = '__gm_summon_practice_v412'


def recall_return(proto):
    operation = abc('TGETS', 20, 20, gcid(proto, '宝宝操作'))
    return next(pc + 5 for pc, word in enumerate(proto.bc) if word == operation and
                proto.bc[pc + 1:pc + 6] == [ad('KSHORT', 21, 2), ad('MOV', 22, 9),
                                            ad('KNIL', 15, 19), abc('CALL', 20, 1, 3), ad('RET0', 0, 1)])


def patch_recalls(database):
    captured = captures(database)
    for index in SUMMONERS:
        proto = database.protos[index]
        pc = recall_return(proto)
        code = [ad('GGET', 20, gcid(proto, PRACTICE)), ad('ISF', 0, 20), 0,
                ad('MOV', 21, 9), abc('CALL', 20, 1, 2), proto.bc[pc]]
        patched = splice(proto, {pc: code}, [(pc, 2, (pc, 5), 20)])
        flow = Flow(patched, captured[index])
        assert not list(flow.gaps(flow.missing())), index
        database.protos[index] = patched


def edit_runtime(source):
    registry = "do\n local callbacks={'__gm_affix_v392','__gm_element_v392','__gm_poison_v392'}\n"
    source = edit_source(source, registry, f'''do
 local enhanced_summon={{召唤骷髅='超强召唤骷髅',召唤神兽='超强召唤神兽'}}
 S.{PRACTICE}=function(name)
  local enhanced=enhanced_summon[name]
  if not enhanced or not is_laishi() then return end
  local U=get_U()
  local role=U.啾啾啵啵()
  local skills=type(role)=='table' and role.技能
  local practice=U.窗口相关 and U.窗口相关.元素窗口
  if type(skills)~='table' or type(skills[name])~='table' or
     (type(practice)~='function' and type(practice)~='table') then return end
  -- Match fresh summons: the learned enhancement is practised before its base skill.
  if type(skills[enhanced])=='table' then practice(enhanced) end
  practice(name)
 end
 local callbacks={{'__gm_affix_v392','__gm_element_v392','__gm_poison_v392','{PRACTICE}'}}
''')
    return edit_source(source, '-- Guimeng v1.411 runtime helper', '-- Guimeng v1.412 runtime helper')


def build(out):
    base = BASE.read_bytes()
    assert sha256(base).hexdigest() == BASE_SHA
    outer, modules = decode(base, (12, 14))
    database, system = modules[12], modules[14]
    original = outer.protos[0].gc(12)
    bump_versions(database, system, OLD, NEW)
    patch_recalls(database)
    packet = module_packet(database)
    set_string(outer.protos[0], 12, packet)
    offset = update_database_tag(system, outer, base, original, packet, old_version=OLD,
                                 edit_runtime=edit_runtime, edit_core=lambda core: edit_source(core,
                                     "local GAME_PATCH_VER='1.411'", "local GAME_PATCH_VER='1.412'"))
    set_string(outer.protos[0], 14, module_packet(system).hex().upper().encode('ascii'))
    body = outer.rebuild()
    start = len(body) + len(base[-10:]) - offset
    assert body[start:start + len(packet)] == packet
    data = rc4(body, ARCHIVE_CIPHER) + base[-10:]
    out.write_bytes(data)
    print(out, len(data), sha256(data).hexdigest())


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build(parser.parse_args().out)
