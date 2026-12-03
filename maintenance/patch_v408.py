"""Extend Laishi pickup by two tiles in each direction and check every 2.7 seconds."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v392 import HERE, edit_source
from patch_v397_test import build
from patch_v407 import OUTPUT as BASE


BASE_SHA = '4e4dbc62cab81d0f76dd0b3227526bb7a61df2940a11896cbe58ec8bbc00fd6b'
OUTPUT = HERE / 'game_v408.res'


def edit_runtime(source):
    source = edit_source(source, 'local CHECK_INTERVAL_MS=500', 'local CHECK_INTERVAL_MS=2700')
    source = edit_source(source, 'local PICKUP_RADIUS=7', 'local PICKUP_RADIUS=9')
    source = edit_source(source, 'Check interval: 0.5s (500ms)', 'Check interval: 2.7s (2700ms)')
    source = edit_source(source, 'Lightweight 15x15 scan', 'Lightweight 19x19 scan')
    return edit_source(source, '-- Guimeng v1.407 runtime helper', '-- Guimeng v1.408 runtime helper')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build(parser.parse_args().out, base_path=BASE, base_sha=BASE_SHA, old=b'1.407', new=b'1.408',
          edit=edit_runtime)
