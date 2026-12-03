"""Move the frame-entry timing calls next to the live argument."""

from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path

from ljtool import Proto, rc4
from patch_v139 import abc, ad, gcid, rebuild_proto
from patch_v201 import set_string
from patch_v372 import ARCHIVE_CIPHER, bump_versions, module_packet, update_database_tag
from patch_v392 import HERE, edit_source
from patch_v404_test import OUTPUT as BASE
from resource_tools import decode


BASE_SHA = 'f174b1813373ffd03f52a5de91090abf623cd18ab3c23b62292a13515cf54b15'
OUTPUT = HERE / 'game_v405_test.res'
OLD, NEW = b'1.404', b'1.405'
FRAME = 428


def entry(p, slot):
    return [ad('UGET', slot, 0), abc('TGETS', slot, slot, gcid(p, '__gm_perf_phase_v186')),
            ad('GGET', slot + 1, gcid(p, 'type')), ad('MOV', slot + 2, slot),
            abc('CALL', slot + 1, 2, 2), ad('ISNES', slot + 1, gcid(p, 'function')),
            ad('JMP', slot, 32770), ad('KSTR', slot + 1, gcid(p, 'prepare')),
            abc('CALL', slot, 1, 2)]


def repair_frame(p):
    assert p.params == 1 and p.bc[2:11] == entry(p, 27)
    assert p.bc[11] == ad('UGET', 1, 0)
    # R0 holds the incoming argument. The next native instruction starts at R1.
    p.bc[2:11] = entry(p, 1)
    return Proto(rebuild_proto(p), p.idx)


def build(base_path, output):
    base = base_path.read_bytes()
    if sha256(base).hexdigest() != BASE_SHA:
        raise ValueError('Expected the original v1.404 resource')
    outer, modules = decode(base, (12, 14))
    database, system = modules[12], modules[14]
    system.protos[FRAME] = repair_frame(system.protos[FRAME])
    original = outer.protos[0].gc(12)
    bump_versions(database, system, OLD, NEW)
    packet = module_packet(database)
    set_string(outer.protos[0], 12, packet)
    offset = update_database_tag(
        system, outer, base, original, packet, old_version=OLD,
        edit_runtime=lambda source: edit_source(source, '-- Guimeng v1.404 runtime helper',
                                                '-- Guimeng v1.405 runtime helper'),
        edit_core=lambda core: edit_source(core, "local GAME_PATCH_VER='1.404'",
                                           "local GAME_PATCH_VER='1.405'"),
    )
    set_string(outer.protos[0], 14, module_packet(system).hex().upper().encode('ascii'))
    body = outer.rebuild()
    start = len(body) + len(base[-10:]) - offset
    assert body[start:start + len(packet)] == packet
    result = rc4(body, ARCHIVE_CIPHER) + base[-10:]
    output.write_bytes(result)
    print(output, len(result), sha256(result).hexdigest())


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--base', type=Path, default=BASE)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    args = parser.parse_args()
    build(args.base, args.out)
