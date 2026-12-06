"""Fix the Laishi auto-battle controller and preserve its existing HUD."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v392 import HERE, edit_source
from patch_v397_test import build
from patch_v443 import OUTPUT as BASE


BASE_SHA = 'f6206cb1b504b8c686f46c2e6d47727fdda889fffd2a0a23975b79c412c0a13a'
OLD, NEW = b'1.443', b'1.444'
OUTPUT = HERE / 'game_v444.res'
START = b'\n-- Auto-battle system (Normal & Boss modes,'
END = b' local function get_hud_win(id,gname)\n'


def edit_runtime(source):
    assert source.count(START) == source.count(END) == 1
    start = source.index(START)
    end = source.index(END, start)
    controller = (HERE / 'autobattle_v444.lua').read_text(encoding='utf-8')
    for char in controller:
        encoded = char.encode('gbk')
        assert not (len(encoded) == 2 and encoded[1] == 0x5c), char
    source = source[:start] + b'\n' + controller.encode('gbk') + b'\n\n' + source[end:]
    for marker in ('boot', 'save_ready'):
        source = edit_source(source, f'[{marker}] v={OLD.decode()}', f'[{marker}] v={NEW.decode()}')
    return edit_source(source, '-- Guimeng v1.443 runtime helper', '-- Guimeng v1.444 runtime helper')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    args = parser.parse_args()
    build(args.out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW, edit=edit_runtime)
