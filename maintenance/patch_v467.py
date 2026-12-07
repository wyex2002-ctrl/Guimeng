"""Lock the difficulty on Hard and omit quantities from ground coin labels."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v139 import abc, ad, gcid, jump
from patch_v201 import set_string
from patch_v397_test import build
from patch_v417 import checked_splice
from patch_v466 import HERE, OUTPUT as BASE

BASE_SHA = 'a86320d8eb1e439b83af0a6221f82432038c654c2c3b417774a0f025630915be'
OLD, NEW = b'1.466', b'1.467'
OUTPUT = HERE / 'game_v467.res'
DIFFICULTY_LABEL = '游戏难度\n\n    困难'


def lock_difficulty(database):
    menu = database.protos[76]
    assert menu.bc[13] == ad('ISNES', 2, gcid(menu, '难度恢复'))
    assert menu.bc[36] == ad('ISNES', 1, gcid(menu, '简单'))
    assert menu.bc[235] == ad('GGET', 3, gcid(menu, 'tonumber'))
    # Restoring and selecting share the existing Hard state and title path.
    menu.bc[15] = jump(15, 253, 3)
    menu.bc[36] = ad('KSTR', 1, gcid(menu, '困难'))
    menu.bc[37] = jump(37, 90, 3)
    menu.bc[98] = jump(98, 104, 3)
    menu.bc[235] = jump(235, 252, 3)

    # Both stories read their game settings through these getters.
    for index in (130, 135):
        settings = database.protos[index]
        assert settings.bc[3] == abc('TGETS', 1, 1, gcid(settings, '__gm_difficulty_v175'))
        settings.bc[2] = ad('KSHORT', 1, 2)
        settings.bc[3] = jump(3, 13, 2)

    screen = database.protos[22232]
    label = gcid(screen, '游戏难度\n    简单\n    普通\n    困难')
    assert screen.bc[42678] == ad('KSTR', 91, label)
    set_string(screen, label, DIFFICULTY_LABEL.encode('gbk'))
    # Keep the checked Hard control and move it up by one 16-pixel row.
    for pc, name in ((42734, '选择框4'), (42804, '选择框5'), (42874, '选择框6')):
        assert screen.bc[pc + 3] == ad('KSTR', 85, gcid(screen, name))
    screen.bc[42734] = jump(42734, 42874, 96)
    assert screen.bc[42879] == ad('KSHORT', 87, 583)
    screen.bc[42879] = ad('KSHORT', 87, 567)


def hide_coin_quantity(ground):
    proto = ground.protos[1]
    counted, plain = 397, 413
    assert proto.bc[counted] == ad('GGET', 6, gcid(proto, 'string'))
    assert proto.bc[plain] == proto.bc[counted]
    # Match the native coin family and use the existing name-only formatter.
    code = [
        abc('TGETS', 6, 0, gcid(proto, '物品')),
        abc('TGETS', 7, 6, gcid(proto, '分类')),
        ad('ISNES', 7, gcid(proto, '特殊')), 0,
        abc('TGETS', 7, 6, gcid(proto, '名称')),
        ad('ISEQS', 7, gcid(proto, '金币')), 0,
        ad('GGET', 6, gcid(proto, 'string')),
        abc('TGETS', 6, 6, gcid(proto, 'sub')),
        ad('KSHORT', 8, 1),
        ad('KSHORT', 9, len('金币_'.encode('gbk'))),
        abc('CALL', 6, 2, 4),
        ad('ISEQS', 6, gcid(proto, '金币_')), 0,
        proto.bc[counted],
    ]
    checked_splice(ground, 1, {counted: code}, [
        (counted, 3, (counted, 14), 6),
        (counted, 6, plain, 6),
        (counted, 13, plain, 6),
    ])


def edit_runtime(source):
    for marker in (b'[boot] v=1.466', b'[save_ready] v=1.466', b"' v=1.466 mode='",
                   b'-- Guimeng v1.466 runtime helper'):
        assert source.count(marker) == 1
        source = source.replace(marker, marker.replace(OLD, NEW))
    return source


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build(parser.parse_args().out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW,
          edit=edit_runtime, edit_database=lock_difficulty, edit_native={76: hide_coin_quantity})
