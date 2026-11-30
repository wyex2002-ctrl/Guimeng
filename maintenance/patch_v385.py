"""Build v1.385 with the green pickup tooltip clarification."""
import hashlib

from patch_v384 import (
    ARCHIVE_CIPHER, HERE, bump_versions, decode, module_packet, rc4, replace_once,
    set_string, update_database_tag,
)

BASE = HERE/'game_v384.res'
OUTPUT = HERE/'game_v385.res'
BASE_SHA = 'e390814c4a2e20c32c0b8e13e08c1968bd816f915d3ff8e96b051db1da2395e4'


def edit_runtime(runtime):
    runtime = replace_once(runtime, '【普通自动拾取】\\n', '【普通自动拾取】自动出售白色装备\\n')
    return runtime.replace(b'1.384', b'1.385')


def build():
    base = BASE.read_bytes()
    assert hashlib.sha256(base).hexdigest() == BASE_SHA
    outer, modules = decode(base, (12, 14))
    database, system = modules[12], modules[14]
    original = outer.protos[0].gc(12)
    bump_versions(database, system, b'1.384', b'1.385')
    packet = module_packet(database)
    set_string(outer.protos[0], 12, packet)
    offset_from_end = update_database_tag(
        system, outer, base, original, packet, old_version=b'1.384', edit_runtime=edit_runtime,
        edit_core=lambda core: replace_once(core, "local GAME_PATCH_VER='1.384'", "local GAME_PATCH_VER='1.385'"),
    )
    set_string(outer.protos[0], 14, module_packet(system).hex().upper().encode())
    body = outer.rebuild()
    offset = len(body) + len(base[-10:]) - offset_from_end
    assert body[offset:offset+len(packet)] == packet
    resource = rc4(body, ARCHIVE_CIPHER) + base[-10:]
    OUTPUT.write_bytes(resource)
    print(OUTPUT, len(resource), hashlib.sha256(resource).hexdigest())


if __name__ == '__main__':
    build()
