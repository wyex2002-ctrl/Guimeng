"""Verify the accessory changes through the native equipment generator."""

from argparse import ArgumentParser
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from bytecode_relocate import BRANCHES
from ljdis import OPS
from native_test_utils import standalone, trees
from patch_v139 import ad, jump
from patch_v403_test import BASE, HERE, OUTPUT
from test_v375 import embedded


def verify(resource, runtime):
    with TemporaryDirectory(prefix='guimeng-affixes-v403-') as directory:
        work = Path(directory)
        for label, file, version in (('old', BASE, '1.402'), ('new', resource, '1.403')):
            raw, outer, modules, source = embedded(file, version)
            if label == 'old':
                original, before = outer.protos[0], modules[12]
            else:
                assert [i for i in range(original.nkgc) if original.gc(i) != outer.protos[0].gc(i)] == [12, 14]
                changed = [q.idx for p, q in zip(before.protos, modules[12].protos) if p.raw != q.raw]
                assert changed == [76, 196, 22232], changed
            (work / f'{label}.res').write_bytes(raw)
            (work / f'{label}.lua').write_bytes(source)
            db = modules[12]
            tree = trees(db)
            gen = db.protos[196]
            assert all(0 <= pc + 1 + (w >> 16) - 32768 < gen.nbc
                       for pc, w in enumerate(gen.bc) if OPS[w & 255] in BRANCHES)
            start, = (pc for pc in range(gen.nbc - 1)
                      if gen.bc[pc:pc+2] == [ad('KSHORT', 5, 1), ad('ISGT', 5, 2)])
            for name, idx, edits in (('generator', 196, {0: jump(0, start, 5)}),
                                     ('config', 143, {0: jump(0, 1238), 1251: ad('RET1', 2, 2)})):
                (work / f'{label}_{name}.ljbc').write_bytes(standalone(db, tree, idx, edits))
            if label == 'new':
                system = modules[14]
                (work / 'item_info.ljbc').write_bytes(standalone(system, trees(system), 223))

        boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
        boot = boot.replace('function() return exits end', 'function() return exits end,E')
        cases = (HERE / 'affix_regression_v403.lua').read_text(encoding='utf-8')
        (work / 'verify.lua').write_bytes((boot + '\n' + cases).encode('gbk'))
        run([str(runtime.resolve()), 'verify.lua'], cwd=work, check=True, timeout=45)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--runtime', type=Path, required=True)
    args = parser.parse_args()
    verify(args.resource, args.runtime)
