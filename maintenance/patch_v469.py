"""Restore the original multiplier for ordinary XP awards."""
from argparse import ArgumentParser
from pathlib import Path

from patch_v139 import abc, ad, jump
from patch_v397_test import build
from patch_v468 import HERE, OUTPUT as BASE

BASE_SHA = 'ddf4e18cc8e0f1671cf8bf3b66fb0a27caab39ebe9694018b9d8a7ff83bb3398'
OLD, NEW = b'1.468', b'1.469'
OUTPUT = HERE / 'game_v469.res'
EXP = 261


def restore_experience(database):
    proto = database.protos[EXP]
    assert proto.bc[264:267] == [abc('MULVV', 9, 1, 4), abc('CALL', 8, 2, 2), jump(266, 475, 20)]
    assert proto.bc[475] == ad('MOV', 1, 8)
    assert proto.bc[479:481] == [abc('ADDVV', 1, 1, 1), jump(480, 267, 20)]
    # The rounded award already includes the engine's normal modifiers.
    proto.bc[479] = ad('MOV', 1, 1)


def edit_runtime(source):
    for marker in (b'[boot] v=1.468', b'[save_ready] v=1.468', b"' v=1.468 mode='",
                   b'-- Guimeng v1.468 runtime helper'):
        assert source.count(marker) == 1
        source = source.replace(marker, marker.replace(OLD, NEW))
    return source


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build(parser.parse_args().out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW,
          edit=edit_runtime, edit_database=restore_experience)
