"""Build v1.382 with the native client target set to 60 FPS."""
import argparse
import hashlib
from pathlib import Path

from ljtool import rc4
from patch_v139 import abc, ad
from patch_v201 import set_string
from patch_v372 import ARCHIVE_CIPHER, bump_versions, module_packet, update_database_tag
from patch_v374 import replace_once
from resource_tools import decode

HERE = Path(__file__).resolve().parent
BASE = HERE / 'native_work/v381-wal-proto/game_v381_prototype.res'
OUTPUT = HERE / 'game_v382.res'
BASE_SHA = 'edb7f14f769c30b02c7ff0a1e24968e9af00cb8ee040e2971f63d7e2a12d31b2'


def set_frame_target(database):
    init = database.protos[0]
    if (init.bc[9:12] != [ad('GGET', 0, 0), ad('KSHORT', 1, 65), abc('TSETS', 1, 0, 5)]
            or init.gc(0) != 'Ae冻集'.encode('gbk')
            or init.gc(5) != '屏幕帧率'.encode('gbk')):
        raise ValueError('Unexpected v1.381 screen initialization')
    init.bc[10] = ad('KSHORT', 1, 60)


def build(base_path, output):
    base = base_path.read_bytes()
    if hashlib.sha256(base).hexdigest() != BASE_SHA:
        raise ValueError('Expected the isolated v1.381 resource')
    outer, modules = decode(base, (12, 14))
    database, system = modules[12], modules[14]
    original = outer.protos[0].gc(12)
    set_frame_target(database)
    bump_versions(database, system, b'1.381', b'1.382')
    packet = module_packet(database)
    set_string(outer.protos[0], 12, packet)
    offset_from_end = update_database_tag(
        system, outer, base, original, packet, old_version=b'1.381',
        edit_runtime=lambda runtime: runtime.replace(b'1.381', b'1.382'),
        edit_core=lambda core: replace_once(core, "local GAME_PATCH_VER='1.381'", "local GAME_PATCH_VER='1.382'"),
    )
    set_string(outer.protos[0], 14, module_packet(system).hex().upper().encode())
    body = outer.rebuild()
    offset = len(body) + len(base[-10:]) - offset_from_end
    assert body[offset:offset+len(packet)] == packet
    resource = rc4(body, ARCHIVE_CIPHER) + base[-10:]
    output.write_bytes(resource)
    print(output, len(resource), hashlib.sha256(resource).hexdigest())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', type=Path, default=BASE)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    args = parser.parse_args()
    build(args.base, args.out)
