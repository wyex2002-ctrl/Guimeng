"""Use sky blue for the auto-battle tooltip heading."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v392 import HERE, edit_source
from patch_v397_test import build
from patch_v465 import OUTPUT as BASE

BASE_SHA = 'a0dbc3f71f7c9cf4b2ddbda2d0b658014869b8f03ff932839c81600460996334'
OLD, NEW = b'1.465', b'1.466'
OUTPUT = HERE/'game_v466.res'


def edit_runtime(source):
    for marker in ('[boot] v=1.465', '[save_ready] v=1.465', "' v=1.465 mode='",
                   '-- Guimeng v1.465 runtime helper'):
        source = edit_source(source, marker, marker.replace('1.465', '1.466'))
    return edit_source(source, "  '#c('..tostring(COL_AUTO_OFF)..')点击切换\\n要使用",
                       "  '#c(-7876885)点击切换\\n#c('..tostring(COL_AUTO_OFF)..')要使用")


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build(parser.parse_args().out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW, edit=edit_runtime)
