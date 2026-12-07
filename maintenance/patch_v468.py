"""Give one Spirit XP talisman to newly created characters."""
from argparse import ArgumentParser
from pathlib import Path

from patch_v139 import ad, gcid, jump
from patch_v397_test import build
from patch_v467 import HERE, OUTPUT as BASE

BASE_SHA = 'a870b766d9ab350482d3ef4b36a44e8aa733aa502fc3adc1d5a5f80865929e7c'
OLD, NEW = b'1.467', b'1.468'
OUTPUT = HERE / 'game_v468.res'
CREATE = 177


def patch_starter_gift(database):
    proto = database.protos[CREATE]
    assert proto.bc[694:696] == [ad('KSTR', 10, gcid(proto, '聚灵符咒_灵')), ad('KSHORT', 11, 1)]
    assert proto.bc[702] == ad('KSTR', 10, gcid(proto, '随机传送石_灵'))
    assert proto.bc[698] == jump(698, 714, 18)
    # Slot 35 already gets one talisman. Continue directly to the travel gifts.
    proto.bc[698] = jump(698, 700, 18)


def edit_runtime(source):
    for marker in (b'[boot] v=1.467', b'[save_ready] v=1.467', b"' v=1.467 mode='",
                   b'-- Guimeng v1.467 runtime helper'):
        assert source.count(marker) == 1
        source = source.replace(marker, marker.replace(OLD, NEW))
    return source


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build(parser.parse_args().out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW,
          edit=edit_runtime, edit_database=patch_starter_gift)
