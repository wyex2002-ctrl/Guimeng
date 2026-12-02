"""Use the color palette approved for the attack-element tooltip."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v392 import HERE, edit_source
from patch_v397_test import build
from patch_v399_test import OUTPUT as BASE

OUTPUT = HERE / 'game_v400_test.res'
BASE_SHA = 'fbf21bf439679c26f0e98ae502aa82af38bba3f08b7483daebac103f596fc572'
RGB = (0xFF887A, 0x79DAFF, 0x9AB8FF, 0xFFD05E, 0xAEE367, 0xECB079, 0xD4A4FF)
COLORS = dict(zip('火冰雷风神暗幻', (rgb - 0x1000000 for rgb in RGB), strict=True))


def edit_runtime(source):
    values = ','.join(str(color) for color in COLORS.values())
    source = edit_source(source, '  local colors={-19301,-5248513,-6534,-5442124,-2856,-2573825,-18200}',
                         '  local colors={' + values + '}')
    return edit_source(source, '-- Guimeng v1.399 runtime helper', '-- Guimeng v1.400 runtime helper')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build(parser.parse_args().out, base_path=BASE, base_sha=BASE_SHA, old=b'1.399', new=b'1.400', edit=edit_runtime)
