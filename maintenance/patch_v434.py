"""Train Gale on the mercenary's existing dodge event in Laishi."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v139 import abc, ad, gcid, jump
from patch_v289 import splice
from patch_v392 import HERE, edit_source
from patch_v397_test import build
from patch_v433 import OUTPUT as BASE
from resource_tools import numbers


BASE_SHA = 'a7ef84f773dec7ad36a564f356ccff93657b20cbceea189c3eec8c5ce3bdb4f9'
OLD, NEW = b'1.433', b'1.434'
OUTPUT = HERE / 'game_v434.res'
HARMED = 18043


def patch_gale_practice(database):
    proto = database.protos[HARMED]
    entry = 23
    ux, merc, skills, window, train, swift = (gcid(proto, key) for key in
        ('Ux雌', '佣兵', '技能', '窗口相关', '佣兵修炼', '垂柳舞'))
    assert numbers(proto)[0][0] == -1 and proto.bc[11] == ad('ISNEN', 3, 0)
    assert proto.bc[12] == jump(12, 34, 8) and proto.bc[17] == jump(17, entry, 8)
    assert proto.bc[21:23] == [ad('KSTR', 9, swift), abc('CALL', 8, 1, 2)]
    story, laishi, gale = (gcid(proto, key) for key in ('版本选择', '来世续缘', '疾风'))
    assert story < 256 and gale < 256

    # This join runs on a miss even when Willow Dance is unlearned. R8/R9
    # are the same contiguous call slots used by the preceding practice call.
    code = [ad('GGET', 8, ux), abc('TGETS', 8, 8, story),
            ad('ISNES', 8, laishi), 0,
            abc('TGETS', 8, 6, merc), abc('TGETS', 8, 8, skills),
            abc('TGETS', 8, 8, gale), ad('ISEQP', 8, 0), 0,
            ad('GGET', 8, ux), abc('TGETS', 8, 8, window), abc('TGETS', 8, 8, train),
            ad('KSTR', 9, gale), abc('CALL', 8, 1, 2)]
    destination = (entry, len(code))
    database.protos[HARMED] = splice(proto, {entry: code + [proto.bc[entry]]},
                                    [(entry, pc, destination, 8) for pc in (3, 8)])


def edit_runtime(source):
    for marker in ('boot', 'save_ready'):
        source = edit_source(source, f'[{marker}] v={OLD.decode()}', f'[{marker}] v={NEW.decode()}')
    return edit_source(source, '-- Guimeng v1.433 runtime helper', '-- Guimeng v1.434 runtime helper')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    args = parser.parse_args()
    build(args.out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW,
          edit=edit_runtime, edit_database=patch_gale_practice)
