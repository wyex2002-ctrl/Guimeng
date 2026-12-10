"""Enable automatic mana potions at an empty 0% threshold in Laishi."""

from patch_v139 import ad
from patch_v289 import splice
from patch_v392 import edit_source
from patch_v397_test import build
from patch_v497 import finish
from patch_v502 import HERE, OUTPUT as BASE
from register_gaps_v406 import captures


BASE_SHA = 'd0b52d7b297e00867223a8688f05e352252a054e0a5476fd867f7fc05d978609'
OUTPUT = HERE / 'game_v503.res'


def edit_database(database):
    captured = captures(database)
    needs, threshold = database.protos[306:308]
    assert needs.params == 4 and needs.bc[9] == ad('ISLT', 5, 4)
    needs.params = 5
    database.protos[306] = finish(splice(needs, {
        0: [ad('MOV', 7, 4), needs.bc[0]],
        9: [ad('ISF', 0, 7), 0, ad('ISLE', 5, 4), 0, 0, needs.bc[9]],
    }, ((9, 1, (9, 5), 5), (9, 3, 13, 5), (9, 4, 11, 5))), captured[306])

    # Only the two mana branches pass the extra flag. Red keeps the old test.
    assert threshold.frame == 8
    threshold.frame = 9
    edits = {}
    for pc, register, key in ((17, 3, '佣兵加蓝滑块条'), (36, 2, '加蓝滑块条')):
        assert threshold.gc(threshold.bc[pc - (3 if pc == 17 else 5)] >> 16) == key.encode('gbk')
        assert threshold.bc[pc] == ad('CALLT', register, 5)
        edits[pc] = [ad('KPRI', register + 5, 2), ad('CALLT', register, 6)]
    database.protos[307] = finish(splice(threshold, edits), captured[307])


def edit_runtime(source):
    for marker in ('[boot] v=1.502', '[save_ready] v=1.502', "' v=1.502 mode='",
                   '-- Guimeng v1.502 runtime helper', '[归梦战斗日志] v1.502'):
        source = edit_source(source, marker, marker.replace('1.502', '1.503'))
    return source


if __name__ == '__main__':
    build(OUTPUT, base_path=BASE, base_sha=BASE_SHA, old=b'1.502', new=b'1.503',
          edit=edit_runtime, edit_database=edit_database)
