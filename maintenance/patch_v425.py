"""Clarify the tooltip for weapons shared by the hero and mercenary."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v392 import HERE, edit_source
from patch_v397_test import build
from patch_v424 import OUTPUT as BASE


BASE_SHA = '687c2bf7bcc2c1aa185bf98347cad0fd9fd8aa2ba18021690918a577afaed993'
OLD, NEW = b'1.424', b'1.425'
OUTPUT = HERE / 'game_v425.res'


def edit_runtime(source):
    old_note = '主角/佣兵（远程）通用'
    new_note = '主角（近战）/佣兵（远程）'
    source = edit_source(source,
        f"local SHARED_RANGED_NOTE_TEXT_V333='{old_note}'\n"
        f" local SHARED_RANGED_NOTE_LINE_V333='#c(-7543041){old_note}#W'",
        f"local SHARED_RANGED_NOTE_TEXT_V333='{new_note}'\n"
        f" local SHARED_RANGED_NOTE_LINE_V333='#c(-7543041){new_note}#W'")
    source = edit_source(source,
        '  if string.find(text,SHARED_RANGED_NOTE_TEXT_V333,1,true) then return text end\n',
        f"  text=replace_plain_v311(text,'{old_note}',SHARED_RANGED_NOTE_TEXT_V333)\n"
        '  if string.find(text,SHARED_RANGED_NOTE_TEXT_V333,1,true) then return text end\n')
    for marker in ('boot', 'save_ready'):
        source = edit_source(source, f'[{marker}] v=1.424', f'[{marker}] v=1.425')
    return edit_source(source, '-- Guimeng v1.424 runtime helper', '-- Guimeng v1.425 runtime helper')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build(parser.parse_args().out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW, edit=edit_runtime)
