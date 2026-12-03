"""Share Bloodflower's duration and capture elemental inheritance on summon."""

from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path

from ljdis import OPS
from ljtool import rc4
from patch_v139 import abc, ad, gcid
from patch_v201 import set_string
from patch_v289 import splice
from patch_v372 import ARCHIVE_CIPHER, bump_versions, module_packet, update_database_tag
from patch_v392 import ELEMENT, HERE, POISON, Hooks, edit_source, simple_call
from patch_v403_test import OUTPUT as BASE
from resource_tools import decode

OUTPUT = HERE / 'game_v404_test.res'
BASE_SHA = '64cab20ab97f35342d924c09b49f0279a33e333b6b15cf99c0872b39cd42ac10'
OLD, NEW = b'1.403', b'1.404'
PET_ELEMENTS = '__gm_summon_elements_v404'
SUMMONERS = (4519, 4532, 4560, 4573, 4586, 4605, 4618, 4631, 4649, 4662,
             4675, 4688, 4701, 4714, 4732, 4745, 4763, 5009, 5022)


def patch_status_and_summon(database):
    for index in SUMMONERS:
        p = database.protos[index]
        at, = (pc for pc, ins in enumerate(p.bc) if ins == abc('TSETS', 9, 8, gcid(p, '召唤技能')))
        assert p.bc[at - 4] == abc('TSETS', 9, 8, gcid(p, '继承幻影'))
        h = Hooks(p)
        simple_call(h, at, ELEMENT, 'summon_snapshot', (8,))
        if index == 4605:
            assert p.bc[42] == abc('CALL', 8, 2, 3) and p.bc[43] == abc('MULVN', 8, 8, 1)
            simple_call(h, 42, POISON, 'duration_roll', (4, 8, 9, 10), 8, 43)
        database.protos[index] = h.finish()


def patch_creature_callbacks(database):
    keys = {b'__gm_stat_v162', ELEMENT.encode('gbk'), '主角攻幻元素'.encode('gbk')}
    callbacks = [p for p in database.protos if keys.issubset(set(p.strings()))]
    assert len(callbacks) == 247
    for p in callbacks:
        extra = gcid(p, '附加')
        obj = gcid(p, '对象')
        stat = gcid(p, '__gm_stat_v162')
        assert extra < 256 and obj < 256 and p.frame >= 36
        calls = (101, 241, 256)
        assert all(p.bc[pc - 4:pc - 2] == [ad('GGET', 31, stat), ad('KSHORT', 32, 0)]
                   and p.bc[pc] == abc('CALL', 31, 2, 4) for pc in calls)
        read_extra = abc('TGETS', 35, 18, extra)
        edits = {pc: [read_extra, abc('CALL', 31, 2, 5)] for pc in calls[1:]}
        edits[calls[0]] = [ad('UGET', 35, 0), abc('TGETS', 35, 35, obj),
                           abc('TGETS', 35, 35, extra), abc('CALL', 31, 2, 5)]
        database.protos[p.idx] = splice(p, edits, [])
    return [p.idx for p in callbacks]


def patch_stat_helper(system):
    p = system.protos[377]
    assert p.bc[:3] == [ad('ISNEN', 0, 0), ad('JMP', 5, 32821), ad('UGET', 5, 0)]
    assert p.params == 5 and p.gc(0) == b'table'
    key = gcid(p, PET_ELEMENTS)
    assert key < 256
    code = [ad('UGET', 5, 0), ad('MOV', 6, 3), abc('CALL', 5, 2, 2),
            ad('ISNES', 5, 0), 0, abc('TGETS', 5, 3, key),
            ad('UGET', 6, 0), ad('MOV', 7, 5), abc('CALL', 6, 2, 2),
            ad('ISNES', 6, gcid(p, 'number')), 0, ad('RET1', 5, 2), p.bc[2]]
    system.protos[377] = splice(p, {2: code}, [(2, 4, (2, 12), 5), (2, 10, (2, 12), 5)])


def edit_runtime(source):
    source = edit_source(source, '-- Guimeng v1.403 runtime helper', '-- Guimeng v1.404 runtime helper')
    source = edit_source(source, "  if action=='sum' then return sum(a,b) end\n",
                         "  if action=='sum' then return sum(a,b) end\n"
                         "  if action=='summon_snapshot' then\n"
                         f"   a.{PET_ELEMENTS}=math.min(2147483647,sum('hero'))\n"
                         "  end\n")
    return edit_source(source, "  if mode=='blood' then return blood(target,name) end\n",
                       "  if mode=='blood' then return blood(target,name) end\n"
                       "  if mode=='duration_roll' then\n"
                       "   local ctx=active_blood\n"
                       "   if not ctx or (target~='__gm_poison_green_v282' and target~='__gm_poison_red_v282') then\n"
                       "    return nil\n"
                       "   end\n"
                       "   if ctx.duration_roll==nil then ctx.duration_roll=name(data,buff) end\n"
                       "   return ctx.duration_roll\n"
                       "  end\n")


def build(output):
    base = BASE.read_bytes()
    assert sha256(base).hexdigest() == BASE_SHA
    outer, modules = decode(base, (12, 14))
    database, system = modules[12], modules[14]
    original = outer.protos[0].gc(12)
    bump_versions(database, system, OLD, NEW)
    patch_status_and_summon(database)
    patch_creature_callbacks(database)
    patch_stat_helper(system)
    packet = module_packet(database)
    set_string(outer.protos[0], 12, packet)
    offset = update_database_tag(system, outer, base, original, packet, old_version=OLD,
                                 edit_runtime=edit_runtime,
                                 edit_core=lambda core: edit_source(core, "local GAME_PATCH_VER='1.403'",
                                                                    "local GAME_PATCH_VER='1.404'"))
    set_string(outer.protos[0], 14, module_packet(system).hex().upper().encode('ascii'))
    body = outer.rebuild()
    start = len(body) + len(base[-10:]) - offset
    assert body[start:start + len(packet)] == packet
    result = rc4(body, ARCHIVE_CIPHER) + base[-10:]
    output.write_bytes(result)
    print(output, len(result), sha256(result).hexdigest())


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build(parser.parse_args().out)
