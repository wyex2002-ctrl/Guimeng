"""Exclude Magic Blood Soul Crystals from the native monster drop filter."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v139 import ad, gcid
from patch_v397_test import build
from patch_v417 import checked_splice
from patch_v471 import HERE, OUTPUT as BASE

BASE_SHA = '7f50cb404d8ee76958430d3d207145596e95f64f12212d9580006e73597aa46b'
OLD, NEW = b'1.471', b'1.472'
OUTPUT = HERE / 'game_v472.res'
FILTER = 96
BLOCKED_ITEM = '魔血之魂晶'


def filter_soul_crystal(events):
    proto = events.protos[FILTER]
    pc, remove = 12, 28
    assert proto.bc[pc] == ad('ISEQS', 5, gcid(proto, '回城卷'))
    assert proto.bc[remove] == ad('GGET', 6, gcid(proto, 'table'))
    code = [ad('ISEQS', 5, gcid(proto, BLOCKED_ITEM)), 0, proto.bc[pc]]
    checked_splice(events, FILTER, {pc: code}, [(pc, 1, remove, 6)])


def edit_runtime(source):
    for marker in (b'[boot] v=1.471', b'[save_ready] v=1.471', b"' v=1.471 mode='",
                   b'-- Guimeng v1.471 runtime helper'):
        assert source.count(marker) == 1
        source = source.replace(marker, marker.replace(OLD, NEW))
    return source


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build(parser.parse_args().out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW,
          edit=edit_runtime, edit_native={22: filter_soul_crystal})
