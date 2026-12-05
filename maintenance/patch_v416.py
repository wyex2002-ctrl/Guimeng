"""Use the original skill practice writer on successful Laishi summon recalls."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v139 import abc, ad, gcid
from patch_v289 import splice
from patch_v392 import HERE, edit_source
from patch_v397_test import build
from patch_v412 import PRACTICE, SUMMONERS
from patch_v415 import OUTPUT as BASE
from register_gaps_v406 import Flow, captures


BASE_SHA = 'b6f14511f38968e6f9a5a581b5161ada6438107668afc1de0c3756f283d6c9be'
OUTPUT = HERE / 'game_v416.res'
OLD, NEW = b'1.415', b'1.416'


def edit_database(database):
    captured = captures(database)
    for index in SUMMONERS:
        p = database.protos[index]
        # Recall already finished. R9 is the base skill and R8 is now free.
        pc = p.nbc - 6
        assert p.bc[pc - 1:pc + 2] == [abc('CALL', 20, 1, 3), ad('GGET', 20, gcid(p, PRACTICE)), ad('ISF', 0, 20)]
        assert p.bc[pc + 3:] == [ad('MOV', 21, 9), abc('CALL', 20, 1, 2), ad('RET0', 0, 1)]
        ux = ad('GGET', 20, gcid(p, 'Ux雌'))
        practice = [ux, abc('TGETS', 20, 20, gcid(p, '窗口相关')),
                    abc('TGETS', 20, 20, gcid(p, '元素窗口'))]
        code = [ux, abc('TGETS', 20, 20, gcid(p, '版本选择')),
                ad('ISNES', 20, gcid(p, '来世续缘')), 0,
                ad('ISEQS', 9, gcid(p, '召唤骷髅')), 0,
                ad('KSTR', 8, gcid(p, '超强召唤神兽')), 0,
                ad('KSTR', 8, gcid(p, '超强召唤骷髅')),
                ux, abc('TGETS', 20, 20, gcid(p, '啾啾啵啵')), abc('CALL', 20, 2, 1),
                abc('TGETS', 20, 20, gcid(p, '技能')), abc('TGETV', 20, 20, 8),
                ad('ISEQP', 20, 0), 0,
                *practice, ad('MOV', 21, 8), abc('CALL', 20, 1, 2)]
        base = len(code)
        code.extend([*practice, ad('MOV', 21, 9), abc('CALL', 20, 1, 2)])
        edits = {pc: code, **{pc + offset: [] for offset in range(1, 5)}}
        patched = splice(p, edits, [(pc, 3, pc + 5, 20), (pc, 5, (pc, 8), 20),
                                    (pc, 7, (pc, 9), 20), (pc, 15, (pc, base), 20)])
        flow = Flow(patched, captured[index])
        assert not list(flow.gaps(flow.missing())), index
        database.protos[index] = patched


def edit_runtime(source):
    # Practice now stays inside the native skill dispatcher, as on creation.
    start = " local enhanced_summon={召唤骷髅='超强召唤骷髅',召唤神兽='超强召唤神兽'}\n".encode('gbk')
    i = source.index(start)
    j = source.index(b' local callbacks=', i)
    source = source[:i] + source[j:]
    source = edit_source(source, f",'{PRACTICE}'", '')
    return edit_source(source, '-- Guimeng v1.415 runtime helper', '-- Guimeng v1.416 runtime helper')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build(parser.parse_args().out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW,
          edit=edit_runtime, edit_database=edit_database)
