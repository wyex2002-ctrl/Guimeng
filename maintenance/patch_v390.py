"""Unify Laishi pickup hints and retain equipment with five or more affixes."""
from hashlib import sha256

from patch_v384 import (
    ARCHIVE_CIPHER, HERE, bump_versions, decode, module_packet, rc4, replace_once,
    set_string, update_database_tag,
)
from patch_v389 import OUTPUT as BASE


OUTPUT = HERE / 'game_v390.res'
BASE_SHA = 'f2491161fbb54f6cfbc8f2a33d885224bdc02a1d8d4441e06485e51591f0b608'
OLD, NEW = b'1.389', b'1.390'
TOOLTIPS = (
    ('【只拾取，不出售】背包放不下的物品留在地面',
     '【拾取｜不出售】背包放不下的物品留在地面'),
    ('【普通自动拾取】自动出售白色装备',
     '【拾取｜只卖白装】#c(-1)自动出售白色装备，其余物品正常拾取'),
    ('【自动拾取+自动出售】可售装备、技能书与普通怪材料，保留重要稀有物品',
     '【拾取｜按规则出售】#c(-1)卖白装、1～4 词条装备、普通技能书和普通怪物材料，保留重要稀有物品'),
)


def edit_runtime(runtime):
    for old, new in TOOLTIPS:
        runtime = replace_once(runtime, old, new)
    runtime = replace_once(runtime, "if affixes and affixes>=7 then return false,'7条极品保留' end",
                            "if affixes and affixes>=5 then return false,'5条及以上词条装备保留' end")
    return runtime.replace(OLD, NEW)


def build():
    base = BASE.read_bytes()
    assert sha256(base).hexdigest() == BASE_SHA
    outer, modules = decode(base, (12, 14))
    database, system = (modules[i] for i in (12, 14))
    original = outer.protos[0].gc(12)
    bump_versions(database, system, OLD, NEW)
    packet = module_packet(database)
    set_string(outer.protos[0], 12, packet)
    offset_from_end = update_database_tag(
        system, outer, base, original, packet, old_version=OLD, edit_runtime=edit_runtime,
        edit_core=lambda core: replace_once(core, "local GAME_PATCH_VER='1.389'", "local GAME_PATCH_VER='1.390'"),
    )
    set_string(outer.protos[0], 14, module_packet(system).hex().upper().encode('ascii'))
    body = outer.rebuild()
    offset = len(body) + len(base[-10:]) - offset_from_end
    assert body[offset:offset+len(packet)] == packet
    resource = rc4(body, ARCHIVE_CIPHER) + base[-10:]
    OUTPUT.write_bytes(resource)
    print(OUTPUT, len(resource), sha256(resource).hexdigest())


if __name__ == '__main__':
    build()
