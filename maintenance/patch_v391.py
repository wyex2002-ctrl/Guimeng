"""Make Laishi's Alt pickup sale-free and unify its pickup tooltip labels."""
from hashlib import sha256

from patch_v384 import (
    ARCHIVE_CIPHER, HERE, bump_versions, decode, module_packet, rc4, replace_once,
    set_string, update_database_tag,
)
from patch_v390 import OUTPUT as BASE, TOOLTIPS as PRIOR_TOOLTIPS


OUTPUT = HERE / 'game_v391.res'
BASE_SHA = '38c1ed828bb323daa7a1968a9c18a5abaf67c43e36b6e73281eb6232c50793f0'
OLD, NEW = b'1.390', b'1.391'
TOOLTIPS = (
    '【拾取】不出售物品',
    '【拾取】只出售白装',
    '【拾取】出售白装、1～4 词条装备、普通技能书和普通怪物材料，保留重要稀有物品',
)


def edit_runtime(runtime):
    for (_, old), new in zip(PRIOR_TOOLTIPS, TOOLTIPS, strict=True):
        runtime = replace_once(runtime, old, new)
    runtime = replace_once(
        runtime, '  local bulk_mode=(is_auto==true and auto_mode==2)\n',
        '  local bulk_mode=(is_auto==true and auto_mode==2)\n'
        '  local white_sale=(is_auto==true and auto_mode==1) or (not is_auto and not is_laishi())\n',
    )
    runtime = replace_once(runtime, '        elseif not is_auto or auto_mode~=3 then',
                            '        elseif white_sale then')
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
        edit_core=lambda core: replace_once(core, "local GAME_PATCH_VER='1.390'", "local GAME_PATCH_VER='1.391'"),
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
