"""Exercise native poison, summon and elemental settlement in LuaJIT 2.0."""

from argparse import ArgumentParser
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from bytecode_relocate import BRANCHES
from ljdis import OPS
from native_test_utils import standalone, trees
from patch_v139 import abc, ad, jump
from patch_v404_test import BASE, HERE, OUTPUT, SUMMONERS
from resource_tools import decode
from test_v375 import embedded


def target(p, pc):
    return pc + 1 + (p.bc[pc] >> 16) - 32768


def exports(work, label, modules):
    db, sys, events, buffs = (modules[mid] for mid in (12, 14, 22, 40))
    db_tree = trees(db)

    def write(name, module, tree, index, edits=None):
        (work / f'{label}_{name}.ljbc').write_bytes(standalone(module, tree, index, edits))

    summon = db.protos[4605]
    entry, = (pc - 2 for pc, w in enumerate(summon.bc) if OPS[w & 255] == 'ISEQS'
              and (w >> 8 & 255) == 7 and summon.gc(w >> 16) == '召唤骷髅'.encode('gbk'))
    exit_at = next(pc + 1 for pc, w in enumerate(summon.bc) if pc > entry and OPS[w & 255] == 'TSETS'
                   and summon.gc(w >> 16 & 255) == '变身'.encode('gbk'))
    write('summon', db, db_tree, 4605, {0: ad('MOV', 6, 0), 1: jump(1, entry, 7), exit_at: ad('RET1', 7, 2)})
    write('poison', db, db_tree, 4605)
    write('transform', db, db_tree, 446)
    write('status', events, trees(events), 94)
    tree = trees(sys)
    write('stat', sys, tree, 377)
    write('property_proxy', sys, tree, 502)
    write('clock', buffs, trees(buffs), 5, {0: jump(0, 26, 1), 59: ad('RET0', 0, 1), 73: ad('RET0', 0, 1)})

    creature = db.protos[10334]
    starts = [pc for pc, w in enumerate(creature.bc) if OPS[w & 255] == 'GGET'
              and creature.gc(w >> 16) == b'__gm_stat_v162' and creature.bc[pc + 1] == ad('KSHORT', 32, 0)]
    attack, defense = starts[0] - 9, starts[1] - 7
    write('attack', db, db_tree, 10334, {0: ad('MOV', 7, 0), 1: jump(1, attack, 8),
                                        target(creature, attack + 5): ad('RET1', 7, 2)})
    write('defense', db, db_tree, 10334, {0: ad('MOV', 18, 0), 1: ad('MOV', 13, 1), 2: ad('MOV', 14, 2),
                                         3: jump(3, defense, 19), target(creature, defense + 3): ad('RET', 13, 3)})


def verify(resource, runtime):
    with TemporaryDirectory(prefix='guimeng-combat-v404-') as directory:
        work = Path(directory)
        for label, file, version in (('old', BASE, '1.403'), ('new', resource, '1.404')):
            raw, outer, modules, source = embedded(file, version)
            modules.update(decode(raw, (22, 40))[1])
            if label == 'old':
                original, before = outer.protos[0], modules[12]
            else:
                assert [i for i in range(original.nkgc) if original.gc(i) != outer.protos[0].gc(i)] == [12, 14]
                changed = {q.idx for p, q in zip(before.protos, modules[12].protos) if p.raw != q.raw}
                assert len(changed) == 247 + len(SUMMONERS) + 2 and set(SUMMONERS) | {76, 22232} <= changed
                for idx in changed:
                    p = modules[12].protos[idx]
                    assert all(0 <= target(p, pc) < p.nbc for pc, w in enumerate(p.bc) if OPS[w & 255] in BRANCHES)
            (work / f'{label}.res').write_bytes(raw)
            (work / f'{label}.lua').write_bytes(source)
            exports(work, label, modules)

        boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
        boot = boot.replace('function() return exits end', 'function() return exits end,E')
        regression = (HERE / 'combat_regression_v404.lua').read_text(encoding='utf-8')
        (work / 'verify.lua').write_bytes((boot + '\n' + regression).encode('gbk'))
        run([str(runtime.resolve()), 'verify.lua'], cwd=work, check=True, timeout=45)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--runtime', type=Path, required=True)
    args = parser.parse_args()
    verify(args.resource, args.runtime)
