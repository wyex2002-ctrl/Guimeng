"""Use a light-gray equipped heading and show occupied warehouse slots."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v139 import ad, jump
from patch_v201 import set_string
from patch_v392 import HERE, edit_source
from patch_v397_test import build
from patch_v414 import OUTPUT as BASE, WAREHOUSE
from resource_tools import argb


BASE_SHA = '9fb790eacfe67501c84b48354db7f3387d674ac6fe8c37531c0d086e865387ea'
OUTPUT = HERE / 'game_v415.res'
OLD, NEW = b'1.414', b'1.415'
EQUIPPED_COLOR = argb(0xD0D0D0)
TOOLTIP = 321
UI_ROOT = 22232


def edit_database(database):
    tooltip = database.protos[TOOLTIP]
    assert tooltip.bc[405] == ad('KSTR', 5, 120)
    assert tooltip.gc(120) == '#Y#md已装备\n'.encode('gbk')
    set_string(tooltip, 120, f'#c({EQUIPPED_COLOR})#md已装备\n'.encode('gbk'))

    warehouse = database.protos[WAREHOUSE]
    assert warehouse.bc[39] == jump(39, 46, 8) and warehouse.bc[43] == jump(43, 47, 8)
    # Count real items. Empty and missing controls do not add to the count.
    warehouse.bc[39] = jump(39, 47, 8)
    warehouse.bc[43] = jump(43, 46, 8)
    assert warehouse.gc(10) == '仓库空位:'.encode('gbk')
    set_string(warehouse, 10, '仓库位:'.encode('gbk'))

    root = database.protos[UI_ROOT]
    assert root.gc(2246) == '仓库空位:20/20'.encode('gbk')
    set_string(root, 2246, '仓库位:'.encode('gbk'))


def edit_runtime(source):
    return edit_source(source, '-- Guimeng v1.414 runtime helper', '-- Guimeng v1.415 runtime helper')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build(parser.parse_args().out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW,
          edit=edit_runtime, edit_database=edit_database)
