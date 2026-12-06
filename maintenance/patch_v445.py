"""Restore the native running speed for Laishi auto-battle paths."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v392 import HERE, edit_source
from patch_v397_test import build
from patch_v444 import OUTPUT as BASE


BASE_SHA = '961220ec9d024e893ce33093fb4f2c06193c0530ed836bb64a37d2f8bb5d3f75'
OLD, NEW = b'1.444', b'1.445'
OUTPUT = HERE / 'game_v445.res'


def edit_runtime(source):
    source = edit_source(
        source,
        '  hero.键盘移动速度=(tonumber(hero.属性.移动速度) or 5)*4',
        '  -- Native m12/201 supplies speed * 200; m26/34 stores it divided by 10.\n'
        '  hero.键盘移动速度=(tonumber(hero.属性.移动速度) or 5)*20',
    )
    for marker in ('boot', 'save_ready'):
        source = edit_source(source, f'[{marker}] v={OLD.decode()}', f'[{marker}] v={NEW.decode()}')
    return edit_source(source, '-- Guimeng v1.444 runtime helper', '-- Guimeng v1.445 runtime helper')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    args = parser.parse_args()
    build(args.out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW, edit=edit_runtime)
