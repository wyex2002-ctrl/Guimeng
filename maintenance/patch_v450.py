"""Share the four-affix equipment yellow with the yellow pickup mode."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v392 import HERE, edit_source
from patch_v397_test import build
from patch_v449 import OUTPUT as BASE


BASE_SHA = '8b407de2ebebb7e9ded66c8ee94e52efa35b349ee98f57d2e7852785a2a86682'
OLD, NEW = b'1.449', b'1.450'
OUTPUT = HERE / 'game_v450.res'


def edit_runtime(source):
    intro = '-- Installed by the existing Laishi runtime. The native generator keeps its'
    source = edit_source(source, intro, ' local FOUR_AFFIX_YELLOW=-256 -- 0xFFFFFF00\n\n' + intro)
    source = edit_source(source,
        'local affix_name_colors_v411={0xFF87CEEB,0xFF87CEEB,0xFF4C8DFF,0xFFFFFF00,0xFFE8CC78,0xFFFFAD32}',
        'local affix_name_colors_v411={0xFF87CEEB,0xFF87CEEB,0xFF4C8DFF,FOUR_AFFIX_YELLOW+4294967296,0xFFE8CC78,0xFFFFAD32}')
    source = edit_source(source, ' local COL_MODE4_TEXT=-732322     -- 0xFFF4D35E bright yellow\n\n', '')
    source = edit_source(source,
        '    shade=(hovered and not pressed) and -10134 or -2049467\n'
        '    dot_col=COL_MODE4_TEXT\n'
        '    text_col=color or -1',
        '    shade,dot_col,text_col=FOUR_AFFIX_YELLOW,FOUR_AFFIX_YELLOW,FOUR_AFFIX_YELLOW')
    assert source.count(b'COL_MODE4_TEXT') == 2
    source = source.replace(b'COL_MODE4_TEXT', b'FOUR_AFFIX_YELLOW')
    for marker in ('boot', 'save_ready'):
        source = edit_source(source, f'[{marker}] v={OLD.decode()}', f'[{marker}] v={NEW.decode()}')
    return edit_source(source, '-- Guimeng v1.449 runtime helper', '-- Guimeng v1.450 runtime helper')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    args = parser.parse_args()
    build(args.out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW, edit=edit_runtime)
