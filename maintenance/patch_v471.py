"""Remove five stats from the enchant scrolls and their descriptions."""

from argparse import ArgumentParser
from pathlib import Path
import re

from ljdis import OPS
from patch_v181 import save_table
from patch_v397_test import build
from patch_v470 import HERE, OUTPUT as BASE

BASE_SHA = 'fd71fb59f35c4ee6f4f2d12a591f81be3969795d85626d80ada5e1a1e7a9e6ef'
OLD, NEW = b'1.470', b'1.471'
OUTPUT = HERE / 'game_v471.res'
SET_CONFIG = 143
SET_START, SET_END = 982, 1182
REMOVED_STATS = {s.encode('gbk') for s in ('生命值', '法力值', '装备几率', '蓝恢复量', '自动回蓝')}
REMOVED_LINES = re.compile(
    r'(?:#md)?(?:[+-]\d+(?:生命值上限|魔法值上限|更佳的机会取得魔法装备)'
    r'|(?:魔法药水恢复量|每10秒恢复法力)[+-]\d+)'
)


def set_entries(database):
    proto = database.protos[SET_CONFIG]
    assert proto.gc(proto.bc[980] >> 16) == '套装属性'.encode('gbk')
    for pc in range(SET_START, SET_END, 5):
        instructions = proto.bc[pc:pc + 5]
        assert [OPS[word & 255] for word in instructions] == ['TDUP', 'TDUP', 'TSETB', 'KSTR', 'TSETV']
        tip, stats, _, name, _ = (word >> 16 for word in instructions)
        yield proto.gc(name), tip, stats


def scroll_names(database):
    proto = database.protos[4111]
    field = '套装属性ぅ'.encode('gbk')
    names = set()
    for row in proto.strings():
        if field in row:
            name = row.split(field, 1)[1].split('ぃ'.encode('gbk'), 1)[0]
            names.add(name)
    # Eight set definitions only occur on their original equipment.
    legacy = {n.encode('gbk') for n in ('驰夜', '超月', '纯白', '碧夜', '赤月', '洁白', '玄武神殿的祝福', '护佑')}
    assert legacy <= names and len(names - legacy) == 32
    return names - legacy


def edit_database(database):
    proto = database.protos[SET_CONFIG]
    scrolls = scroll_names(database)
    for name, tip, stats in set_entries(database):
        if name not in scrolls:
            continue
        kind, array, fields = proto.gc(stats)
        remaining = [(key, value) for key, value in fields if key not in REMOVED_STATS]

        tip_kind, tip_array, tip_fields = proto.gc(tip)
        raw = tip_array[3].decode('gbk')
        lines = raw.split('\n')
        keep = [line for line in lines if not REMOVED_LINES.fullmatch(line)]
        removed = len(fields) - len(remaining)
        assert len(lines) - len(keep) == removed, name
        if removed:
            save_table(proto, stats, (kind, array, remaining))
            save_table(proto, tip, (tip_kind, [*tip_array[:3], '\n'.join(keep).encode('gbk'), *tip_array[4:]], tip_fields))


def edit_runtime(source):
    for marker in (b'[boot] v=1.470', b'[save_ready] v=1.470', b"' v=1.470 mode='",
                   b'-- Guimeng v1.470 runtime helper'):
        assert source.count(marker) == 1
        source = source.replace(marker, marker.replace(OLD, NEW))
    return source


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build(parser.parse_args().out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW,
          edit=edit_runtime, edit_database=edit_database)
