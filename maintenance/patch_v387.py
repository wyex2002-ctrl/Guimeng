"""Route Laishi skill practice through the existing skill protection."""
import hashlib

from ljtool import rc4
from patch_v139 import abc, ad, gcid
from patch_v201 import set_string
from patch_v289 import splice
from patch_v363 import TRANSACTION_EVENT
from patch_v372 import ARCHIVE_CIPHER, bump_versions, module_packet, update_database_tag
from patch_v374 import replace_once
from patch_v386 import HERE, OUTPUT as BASE
from resource_tools import decode

OUTPUT = HERE / "game_v387.res"
BASE_SHA = "613d40508b2669c72105116caa51794f3e0f1091f26579855dd76bbf7844bae2"
OLD, NEW = b"1.386", b"1.387"
PRACTICE = 204
WRITES = {43: ("limit", 3), 77: ("limit", 3), 123: ("progress", 2),
          136: ("level", 1), 139: ("progress", 2)}


def patch_practice(database):
    proto = database.protos[PRACTICE]
    register = proto.frame
    proto.frame += 6
    edits, branches = {}, []
    bridge = gcid(proto, TRANSACTION_EVENT)
    phase = gcid(proto, "learned_skill")
    for pc, (action, field) in WRITES.items():
        assert proto.bc[pc] == abc("TSETB", 7, 6, field)
        # m12/314 installs this callback only for Laishi. The bridge performs
        # the actual write and advances the shadow record together.
        edits[pc] = [
            ad("GGET", register, bridge), ad("ISF", 0, register), 0,
            ad("KSTR", register + 1, phase),
            ad("KSTR", register + 2, gcid(proto, action)),
            ad("MOV", register + 3, 6), ad("MOV", register + 4, 0),
            ad("MOV", register + 5, 7), abc("CALL", register, 2, 6),
            ad("IST", 0, register), 0, ad("RET0", 0, 1),
        ]
        branches.extend(((pc, 2, (pc, 11), register), (pc, 10, pc + 1, register)))
    database.protos[PRACTICE] = splice(proto, edits, branches)


def build():
    base = BASE.read_bytes()
    assert hashlib.sha256(base).hexdigest() == BASE_SHA
    outer, modules = decode(base, (12, 14))
    database, system = modules[12], modules[14]
    original = outer.protos[0].gc(12)
    bump_versions(database, system, OLD, NEW)
    patch_practice(database)
    packet = module_packet(database)
    set_string(outer.protos[0], 12, packet)
    offset_from_end = update_database_tag(
        system, outer, base, original, packet, old_version=OLD,
        edit_runtime=lambda runtime: runtime.replace(OLD, NEW),
        edit_core=lambda core: replace_once(core, "local GAME_PATCH_VER='1.386'",
                                           "local GAME_PATCH_VER='1.387'"),
    )
    set_string(outer.protos[0], 14, module_packet(system).hex().upper().encode())
    body = outer.rebuild()
    offset = len(body) + len(base[-10:]) - offset_from_end
    assert body[offset:offset + len(packet)] == packet
    resource = rc4(body, ARCHIVE_CIPHER) + base[-10:]
    OUTPUT.write_bytes(resource)
    print(OUTPUT, len(resource), hashlib.sha256(resource).hexdigest())


if __name__ == "__main__":
    build()
