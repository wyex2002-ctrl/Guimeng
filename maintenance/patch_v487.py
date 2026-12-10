"""Keep nonzero monster resistance signs and use stored integers in combat."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v392 import edit_source, lua_file
from patch_v397_test import build
from patch_v485 import displayed, monster_rows
from patch_v486 import HERE, OUTPUT as BASE
from resource_tools import decode


BASE_SHA = '6c964b268792777ae18d0e070bd28549fe97b900aafc0e4338e7ed6e602bb06f'
OLD, NEW = b'1.486', b'1.487'
OUTPUT = HERE / 'game_v487.res'


def integer_resistance(raw):
    shown = displayed(raw)
    if raw > 0:
        return min(10, max(1, shown) + 2)
    if raw < 0:
        return max(-10, shown - 2)
    return 0


def edit_runtime(source, rows):
    begin = b' local monster_resistance_values={\n'
    end = b' local monster_resistance_profiles={\n'
    assert source.count(begin) == source.count(end) == 1
    values = sorted({raw for row in rows.values() for raw in row})
    encoded = ''.join(f'  [{raw}]={integer_resistance(raw)},\n' for raw in values).encode('ascii')
    source = source[:source.index(begin)] + begin + encoded + b' }\n' + source[source.index(end):]
    source = edit_source(source, '   local shown=monster_resistance_values[profile[index]][1]\n',
                         '   local shown=monster_resistance_values[profile[index]]\n')
    begin = b' local function monster_resistance('
    end = b' local function element_context('
    assert source.count(begin) == source.count(end) == 1
    source = (source[:source.index(begin)] + lua_file('monster_resistance_v487.lua') +
              source[source.index(end):])
    for marker in ('[boot] v=1.486', '[save_ready] v=1.486', "' v=1.486 mode='",
                   '-- Guimeng v1.486 runtime helper', '[归梦战斗日志] v1.486'):
        source = edit_source(source, marker, marker.replace('1.486', '1.487'))
    return source


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    args = parser.parse_args()
    rows = monster_rows(decode(BASE.read_bytes(), (12,))[1][12])
    build(args.out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW,
          edit=lambda source: edit_runtime(source, rows))
