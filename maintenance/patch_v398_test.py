"""Use the revised wording for the full-attribute attack tooltip."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v392 import HERE, edit_source
from patch_v397_test import OUTPUT as BASE, build

OUTPUT = HERE / 'game_v398_test.res'
BASE_SHA = '497fda12e0c10dfa2019a795430adb367fb98d2ff1ba6272347e51c323908b2a'


def edit_runtime(source):
    source = edit_source(source, "local bonus_text='全属性攻击:+'..bonus", "local bonus_text='元素攻击:全属性+'..bonus")
    source = edit_source(source, "bonus_text..'（武器无该元素）'", "bonus_text..'（武器无元素属性，未生效）'")
    return edit_source(source, '-- Guimeng v1.397 runtime helper', '-- Guimeng v1.398 runtime helper')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build(parser.parse_args().out, base_path=BASE, base_sha=BASE_SHA, old=b'1.397', new=b'1.398', edit=edit_runtime)
