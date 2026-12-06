"""Keep the Laishi Boss guard point through mode changes and death callbacks."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v392 import HERE, edit_source
from patch_v397_test import build
from patch_v447 import END, OUTPUT as BASE, START


BASE_SHA = 'ffa6650621c07e2f7fa5e5be98fed0dd0c1404684ff0ce92845b2cac02fd63e0'
OLD, NEW = b'1.447', b'1.448'
OUTPUT = HERE / 'game_v448.res'


def edit_runtime(source):
    assert source.count(START) == source.count(END) == 1
    start, end = source.index(START), source.index(END)
    controller = (HERE / 'autobattle_v448.lua').read_text(encoding='utf-8')
    for char in controller:
        encoded = char.encode('gbk')
        assert not (len(encoded) == 2 and encoded[1] == 0x5c), char
    source = source[:start] + b'\n' + controller.encode('gbk') + b'\n' + source[end:]
    source = edit_source(source, ' S.__gm_autobattle_v439={\n',
                         ' S.__gm_autobattle_v439={\n  watch_boss_death=watch_boss_death,\n')
    death = '    local r1,r2,r3=orig_die(self,killer_id,fx_flag,drop_flag,...)\n    if should_arm then'
    source = edit_source(source, death,
        '    local bot=S.__gm_autobattle_v439\n'
        '    local ok,on_death=pcall(bot.watch_boss_death,self,killer_id)\n'
        '    local r1,r2,r3=orig_die(self,killer_id,fx_flag,drop_flag,...)\n'
        '    if ok and on_death then pcall(on_death) end\n'
        '    if should_arm then')
    for marker in ('boot', 'save_ready'):
        source = edit_source(source, f'[{marker}] v={OLD.decode()}', f'[{marker}] v={NEW.decode()}')
    return edit_source(source, '-- Guimeng v1.447 runtime helper', '-- Guimeng v1.448 runtime helper')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    args = parser.parse_args()
    build(args.out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW, edit=edit_runtime)
