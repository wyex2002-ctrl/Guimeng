"""Use the requested three-line instruction in the auto-battle tooltip."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v392 import HERE, edit_source
from patch_v397_test import build
from patch_v464 import OUTPUT as BASE

BASE_SHA = '583a37e27f6a7c64262c0ecf90d9805f2cc08a4e7f1ae6ffea4d67c10886c8b7'
OLD, NEW = b'1.464', b'1.465'
OUTPUT = HERE/'game_v465.res'
INSTRUCTIONS = ('要使用魔法技能挂机，', '请先长按快捷键激活自动施法。', '可以同时激活2个技能。')


def edit_runtime(source):
    for marker in ('[boot] v=1.464', '[save_ready] v=1.464', "' v=1.464 mode='",
                   '-- Guimeng v1.464 runtime helper'):
        source = edit_source(source, marker, marker.replace('1.464', '1.465'))
    source = edit_source(source, '长按远程单体键半秒，亮绿框即启用\\n', '\\n'.join(INSTRUCTIONS)+'\\n')
    return edit_source(source, '   if ty+96>sh then ty=math.max(8,mp.y-96) end\n',
                       '   if ty+128>sh then ty=math.max(8,mp.y-128) end\n')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build(parser.parse_args().out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW, edit=edit_runtime)
