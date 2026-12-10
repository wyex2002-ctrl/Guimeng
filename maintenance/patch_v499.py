"""Update both Laishi poison bonuses through their shared runtime actions."""

from patch_v392 import edit_source
from patch_v397_test import build
from patch_v498 import HERE, OUTPUT as BASE


BASE_SHA = '6e80fe7a0ee1e0db26cd4a8004f44ec7cf7ba9821e7b73019684234a0d9e7dd0'
OUTPUT = HERE / 'game_v499.res'


def edit_runtime(source):
    source = edit_source(source, "math.ceil(sum('hero',nil,true)/5)", "math.ceil(sum('hero',nil,true)*3/10)")
    source = edit_source(source, "return sum('hero',nil,true)/2", "return math.ceil(sum('hero',nil,true)/2)")
    for marker in ('[boot] v=1.498', '[save_ready] v=1.498', "' v=1.498 mode='",
                   '-- Guimeng v1.498 runtime helper', '[归梦战斗日志] v1.498'):
        source = edit_source(source, marker, marker.replace('1.498', '1.499'))
    return source


if __name__ == '__main__':
    build(OUTPUT, base_path=BASE, base_sha=BASE_SHA, old=b'1.498', new=b'1.499', edit=edit_runtime)
