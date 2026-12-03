"""Restore Laishi accuracy values and add rare accessory attack speed."""

from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path

from ljtool import rc4
from patch_v139 import abc, ad, gcid
from patch_v201 import set_string
from patch_v289 import splice
from patch_v372 import ARCHIVE_CIPHER, bump_versions, module_packet, update_database_tag
from patch_v392 import HERE, STRONG, edit_source
from patch_v402_test import OUTPUT as BASE
from resource_tools import decode

OUTPUT = HERE / 'game_v403_test.res'
BASE_SHA = '331d9da7d104ed824ec1a12b89f5edbdc8e8bb4a8832965f26560537dadfbc8d'
OLD, NEW = b'1.402', b'1.403'
ACCESSORY_SPEED = '__gm_accessory_attack_speed_v403'


def patch_generator(database):
    p = database.protos[196]
    accuracy, speed, scratch = 810, 1185, 22
    assert p.nbc == 1308 and p.bc[accuracy] == ad('ISNEN', 2, 15)
    assert p.bc[speed] == ad('ISEQS', 6, gcid(p, STRONG))
    assert p.bc[1165] == ad('KSHORT', 7, 1)
    modern = gcid(p, '__gm_element')
    assert modern < 256
    edits = {
        accuracy: [ad('ISNES', 6, gcid(p, '准确几率')), 0,
                   abc('TGETS', scratch, 5, modern), ad('ISF', 0, scratch), 0,
                   ad('KSHORT', 7, 1), p.bc[accuracy]],
        speed: [ad('ISNES', 6, gcid(p, ACCESSORY_SPEED)), 0,
                ad('KSTR', 6, gcid(p, '攻击速度')), 0, p.bc[speed]],
    }
    branches = [(accuracy, 1, (accuracy, 6), scratch), (accuracy, 4, (accuracy, 6), scratch),
                (speed, 1, (speed, 4), scratch), (speed, 3, 1165, scratch)]
    database.protos[196] = splice(p, edits, branches)


def edit_runtime(source):
    source = edit_source(source, '-- Guimeng v1.402 runtime helper', '-- Guimeng v1.403 runtime helper')
    source = edit_source(source, " local tier='__gm_affix_tier_v392'\n",
                         " local tier='__gm_affix_tier_v392'\n"
                         f" local accessory_speed='{ACCESSORY_SPEED}'\n")
    source = edit_source(source, '  local s=strong_slots[kind] and strong_chance(quality) or 0\n',
                         "  local speed_slot=kind=='项链' or kind=='戒指'\n"
                         '  local s=(strong_slots[kind] or speed_slot) and strong_chance(quality) or 0\n')
    source = edit_source(source, "  pool.__gm_element={left=slots,actual=0,weapon=kind=='武器',\n",
                         "  pool.__gm_element={left=slots,actual=0,weapon=kind=='武器',\n"
                         '   secondary=speed_slot and accessory_speed or strong,\n')
    return edit_source(source, '   pool[#pool+1]=strong\n', '   pool[#pool+1]=state.secondary\n')


def build(output):
    base = BASE.read_bytes()
    assert sha256(base).hexdigest() == BASE_SHA
    outer, modules = decode(base, (12, 14))
    database, system = modules[12], modules[14]
    original = outer.protos[0].gc(12)
    bump_versions(database, system, OLD, NEW)
    patch_generator(database)
    packet = module_packet(database)
    set_string(outer.protos[0], 12, packet)
    offset = update_database_tag(system, outer, base, original, packet, old_version=OLD,
                                 edit_runtime=edit_runtime,
                                 edit_core=lambda core: edit_source(core, "local GAME_PATCH_VER='1.402'",
                                                                    "local GAME_PATCH_VER='1.403'"))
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
