"""Align attack-element tooltip labels and dim bonuses that do not apply."""

from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path

from ljtool import rc4
from patch_v201 import set_string
from patch_v372 import ARCHIVE_CIPHER, bump_versions, module_packet, update_database_tag
from patch_v392 import HERE, edit_source
from patch_v396_test import OUTPUT as BASE
from resource_tools import decode

OUTPUT = HERE / 'game_v397_test.res'
BASE_SHA = '8e73dddc5dfbd8aa9208a071264151f4b94d1a59b8291eb958fa32bf5f63fbec'
OLD, NEW = b'1.396', b'1.397'


def edit_runtime(source):
    source = edit_source(source,
        "   local note=item_attr(weapon,b)>0 and '' or '（本系未加成）'\n"
        "   return '#c(-5385052)+'..now.values[b]..c..'\\n全属性攻击:+'..bonus..note\n",
        "   local bonus_text='全属性攻击:+'..bonus\n"
        "   if item_attr(weapon,b)<=0 then\n"
        "    bonus_text='#c(-5592406)'..bonus_text..'（武器无该元素）'\n"
        "   end\n"
        "   return '#c(-5385052)'..c..':+'..now.values[b]..'\\n'..bonus_text\n")
    return edit_source(source, '-- Guimeng v1.396 runtime helper', '-- Guimeng v1.397 runtime helper')


def build(output, *, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW, edit=edit_runtime,
          edit_system=None, edit_core=None, edit_database=None, edit_native=None):
    base = base_path.read_bytes()
    assert sha256(base).hexdigest() == base_sha
    outer, modules = decode(base, (12, 14, *(edit_native or ())))
    database, system = modules[12], modules[14]
    original = outer.protos[0].gc(12)
    bump_versions(database, system, old, new)
    if edit_database is not None:
        edit_database(database)
    if edit_system is not None:
        edit_system(system)
    packet = module_packet(database)
    set_string(outer.protos[0], 12, packet)

    def update_core(core):
        core = edit_source(core, f"local GAME_PATCH_VER='{old.decode()}'",
                           f"local GAME_PATCH_VER='{new.decode()}'")
        return core if edit_core is None else edit_core(core)

    offset = update_database_tag(system, outer, base, original, packet, old_version=old,
                                 edit_runtime=edit, edit_core=update_core)
    set_string(outer.protos[0], 14, module_packet(system).hex().upper().encode('ascii'))
    for mid, mutate in (edit_native or {}).items():
        mutate(modules[mid])
        set_string(outer.protos[0], mid, module_packet(modules[mid]).hex().upper().encode('ascii'))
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
