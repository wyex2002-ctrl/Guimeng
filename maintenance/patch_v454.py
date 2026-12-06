"""Keep movement pickup checks inside the native bridge used by the game."""

from argparse import ArgumentParser
from pathlib import Path
from struct import pack

from bytecode_relocate import BRANCHES, numeric_and_debug
from ljtool import Proto, uleb
from patch_v139 import OPS, abc, ad, gcid
from patch_v289 import splice
from patch_v392 import HERE, edit_source
from patch_v397_test import build
from patch_v453 import ACTIVE, HERO_MOVE, OUTPUT as BASE


BASE_SHA = 'a5b4af1d13493279cf2c6cb1cd6ed24bf0563a02fff980a8228f21c3f0e77f02'
OLD, NEW = b'1.453', b'1.454'
OUTPUT = HERE / 'game_v454.res'
PICKUP_BRIDGE = 112


def without_span(proto, start, end):
    for pc, word in enumerate(proto.bc):
        if not start <= pc < end and OPS[word & 255] in BRANCHES:
            target = pc + 1 + (word >> 16) - 32768
            assert not start < target < end, (proto.idx, pc, target)
    return dict.fromkeys(range(start, end), ())


def edit_database(database):
    p = database.protos[HERO_MOVE]
    assert p.frame == 8 and p.params == 4
    assert p.bc[28] == ad('GGET', 4, gcid(p, 'Sys'))
    assert p.bc[34] == ad('GGET', 4, gcid(p, 'Gly独'))
    assert p.bc[38] == abc('CALL', 4, 1, 3)
    edits = without_span(p, 28, 34)
    p.frame = 10
    # Send the original optional arguments as nil, plus a movement-only
    # marker. Ordinary calls to the same public bridge still use four args.
    edits[38] = [ad('KNIL', 7, 8), ad('KPRI', 9, 2), abc('CALL', 4, 1, 6)]
    database.protos[HERO_MOVE] = splice(p, edits)


def capture_system(p):
    assert p.nuv == 0 and p.params == 4 and p.ndbg and p.lines < 256
    numeric, debug = numeric_and_debug(p)
    debug = debug[:p.nbc] + b'S\0' + debug[p.nbc:]
    header = bytes([p.flags, 5, p.frame, 1])
    header += b''.join(uleb(n) for n in (p.nkgc, p.nkn, p.nbc, len(debug), p.first, p.lines))
    body = pack('<' + 'I' * p.nbc, *p.bc)
    return Proto(header + body + b'\x01\x00' + b''.join(p.kraw) + numeric + debug, p.idx)


def edit_system(system):
    # Bridge 112 and its siblings are defined in factory 302. Its upvalue 1
    # is the native system table and is already captured by sibling 113.
    assert system.protos[302].uv[2:4] == b'\x00\xc0'
    assert system.protos[113].uv == b'\x01\x00'
    p = capture_system(system.protos[PICKUP_BRIDGE])
    assert p.bc[0] == ad('GGET', 4, gcid(p, 'Q_地图'))
    key = gcid(p, ACTIVE)
    system.protos[PICKUP_BRIDGE] = splice(p, {0: [
        ad('ISNEP', 4, 2), 0, ad('UGET', 4, 0), abc('TGETS', 4, 4, key),
        ad('ISF', 0, 4), 0, ad('RET0', 0, 1), p.bc[0],
    ]}, ((0, 1, (0, 7), 4), (0, 5, (0, 7), 4)))

    p = system.protos[460]
    assert p.bc[0] == ad('ISNES', 0, gcid(p, ACTIVE)) and p.bc[4] == ad('RET1', 3, 2)
    system.protos[460] = splice(p, without_span(p, 0, 5))


def edit_runtime(source):
    for marker in ('boot', 'save_ready'):
        source = edit_source(source, f'[{marker}] v={OLD.decode()}', f'[{marker}] v={NEW.decode()}')
    source = edit_source(source, "' v=1.453 mode='", "' v=1.454 mode='")
    return edit_source(source, '-- Guimeng v1.453 runtime helper', '-- Guimeng v1.454 runtime helper')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    args = parser.parse_args()
    build(args.out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW,
          edit=edit_runtime, edit_database=edit_database, edit_system=edit_system)
