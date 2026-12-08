"""Set the six Laishi magic shield mitigation values independently of pierce resistance."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v139 import OPS, Proto, abc, gcid, rebuild_proto
from patch_v181 import save_table
from patch_v392 import AFFIX, Hooks, edit_source
from patch_v397_test import build
from patch_v473 import finish_hook, route
from patch_v480 import HERE, OUTPUT as BASE


BASE_SHA = 'd0a2e176d39fcb27aab2ca67baa50e190c42fd477fb1d9064b332ac40586120a'
OLD, NEW = b'1.480', b'1.481'
OUTPUT = HERE / 'game_v481.res'
REDUCTIONS = (15, 15, 20, 25, 30, 40)
ORIGINAL_EFFECTS = (20, 30, 40, 50, 55, 60)
REDUCTION_KEY = '伤害减免'.encode('gbk')


def shield_dispatchers(db):
    actors = [p for p in db.protos if p.nbc>869 and OPS[p.bc[808] & 255]=='ISNES'
              and p.gc(p.bc[808] >> 16)=='魔法盾'.encode('gbk')]
    assert len(actors) == 34
    return actors


def patch_database(db):
    config = db.protos[143]
    assert config.gc(config.bc[2442] >> 16) == '魔法盾'.encode('gbk')
    for pc, old, new in zip(range(2430, 2441, 2), ORIGINAL_EFFECTS, REDUCTIONS, strict=True):
        assert OPS[config.bc[pc] & 255] == 'TDUP'
        slot = config.bc[pc] >> 16
        table_type, array, fields = config.gc(slot)
        assert dict(fields)['状态效果'.encode('gbk')] == ('int', old)
        assert REDUCTION_KEY not in dict(fields)
        save_table(config, slot, (table_type, array, fields + [(REDUCTION_KEY, ('int', new))]))
    db.protos[143] = Proto(rebuild_proto(config), 143)

    for p in shield_dispatchers(db):
        assert p.gc(p.bc[808] >> 16) == '魔法盾'.encode('gbk')
        assert p.bc[861] == abc('TGETS', 13, 6, gcid(p, '状态效果'))
        assert p.bc[862] == abc('TSETS', 13, 12, gcid(p, '伤害减免'))
        assert p.bc[865] == abc('TGETS', 14, 6, gcid(p, '状态效果'))
        hook = Hooks(p)
        # The second read of 状态效果 still feeds the original pierce resistance.
        route(hook, 862, AFFIX, 'magic_shield_reduction', (6,), 13)
        finish_hook(db, hook)


def edit_runtime(source):
    source = edit_source(source, "  elseif action=='generation_rank' then\n",
        "  elseif action=='magic_shield_reduction' then\n"
        "   return a.伤害减免\n"
        "  elseif action=='generation_rank' then\n")
    for marker in ('[boot] v=1.480', '[save_ready] v=1.480', "' v=1.480 mode='",
                   '-- Guimeng v1.480 runtime helper', '[归梦战斗日志] v1.480'):
        source = edit_source(source, marker, marker.replace('1.480', '1.481'))
    return source


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build(parser.parse_args().out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW,
          edit=edit_runtime, edit_database=patch_database)
