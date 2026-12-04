"""Exercise all native summon recall callbacks and the original practice writer."""

from argparse import ArgumentParser
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from ljdis import OPS
from native_test_utils import standalone, trees
from patch_v139 import ad, jump
from patch_v412 import BASE, HERE, OUTPUT, SUMMONERS
from test_v375 import embedded


def verify(resource, runtime):
    old, old_outer, old_modules, old_source = embedded(BASE, '1.411')
    new, new_outer, new_modules, new_source = embedded(resource, '1.412')
    old_db, new_db = old_modules[12], new_modules[12]
    assert [i for i in range(old_outer.protos[0].nkgc)
            if old_outer.protos[0].gc(i) != new_outer.protos[0].gc(i)] == [12, 14]
    assert {p.idx for p, q in zip(new_db.protos, old_db.protos, strict=True) if p.raw != q.raw} == set(SUMMONERS) | {76, 22232}
    for i in (99, 253, 428):
        assert old_modules[14].protos[i].raw == new_modules[14].protos[i].raw
    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('金币=250}', '金币=250,技能={}}')
    boot = boot.replace('local S={Hero=', 'local S={script_setting={},pl_setting={},Hero=')
    boot = boot.replace('function() return exits end', 'function() return exits end,E')
    cases = (HERE / 'summon_practice_regression_v412.lua').read_text(encoding='utf-8')
    prototypes = 'local summoners={' + ','.join(map(str, SUMMONERS)) + '}\n'
    with TemporaryDirectory(prefix='guimeng-v412-') as directory:
        work = Path(directory)
        for label, data, source, db, indices in (
            ('old', old, old_source, old_db, (4605,)), ('new', new, new_source, new_db, SUMMONERS),
        ):
            (work / f'{label}.res').write_bytes(data)
            (work / f'{label}.lua').write_bytes(source)
            tree = trees(db)
            for idx in indices:
                p = db.protos[idx]
                entry, = (pc - 2 for pc, w in enumerate(p.bc) if OPS[w & 255] == 'ISEQS' and
                          (w >> 8 & 255) == 7 and p.gc(w >> 16) == '召唤骷髅'.encode('gbk'))
                (work / f'{label}_{idx}.ljbc').write_bytes(standalone(db, tree, idx, {
                    0: ad('MOV', 6, 0), 1: jump(1, entry, 7),
                }))
        (work / 'practice.ljbc').write_bytes(standalone(new_db, tree, 204))
        for prefix in ('', "require('jit.opt').start('hotloop=1','hotexit=1')\n"):
            (work / 'verify.lua').write_bytes((prefix + boot + prototypes + cases).encode('gbk'))
            run([str(runtime.resolve()), 'verify.lua'], cwd=work, check=True, timeout=45)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--runtime', type=Path, required=True)
    args = parser.parse_args()
    verify(args.resource, args.runtime)
