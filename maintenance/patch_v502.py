"""Clarify the full-refill tooltip for potion sliders."""

from patch_v392 import edit_source
from patch_v397_test import build
from patch_v501 import HERE, OUTPUT as BASE


BASE_SHA = '2ba2538f9c7a7b4baff25d8ff928504a2dc4647fe1347ba266efc7a623723a8a'
OUTPUT = HERE / 'game_v502.res'


def edit_runtime(source):
    source = edit_source(source, "entry=p.label..': 0%(满)'", "entry=p.label..': 任意位置都可补满'")
    for marker in ('[boot] v=1.501', '[save_ready] v=1.501', "' v=1.501 mode='",
                   '-- Guimeng v1.501 runtime helper', '[归梦战斗日志] v1.501'):
        source = edit_source(source, marker, marker.replace('1.501', '1.502'))
    return source


if __name__ == '__main__':
    build(OUTPUT, base_path=BASE, base_sha=BASE_SHA, old=b'1.501', new=b'1.502', edit=edit_runtime)
