"""Use native running strides and choose the nearest eligible Laishi enemy."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v392 import HERE, edit_source
from patch_v397_test import build
from patch_v446 import OUTPUT as BASE


BASE_SHA = '6140f25c7a471b7499015c41584051e67d8b5af902d155eaef6049cdb18a5eaf'
OLD, NEW = b'1.446', b'1.447'
OUTPUT = HERE / 'game_v447.res'
START = b'\n-- Normal and Boss auto-battle.'
END = b' local function get_hud_win(id,gname)\n'


def edit_runtime(source):
    assert source.count(START) == source.count(END) == 1
    start = source.index(START)
    end = source.index(END, start)
    controller = (HERE / 'autobattle_v447.lua').read_text(encoding='utf-8')
    for char in controller:
        encoded = char.encode('gbk')
        assert not (len(encoded) == 2 and encoded[1] == 0x5c), char
    source = source[:start] + b'\n' + controller.encode('gbk') + b'\n' + source[end:]
    for marker in ('boot', 'save_ready'):
        source = edit_source(source, f'[{marker}] v={OLD.decode()}', f'[{marker}] v={NEW.decode()}')
    return edit_source(source, '-- Guimeng v1.446 runtime helper', '-- Guimeng v1.447 runtime helper')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    args = parser.parse_args()
    build(args.out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW, edit=edit_runtime)
