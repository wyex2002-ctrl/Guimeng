"""Verify unchanged native drop placement and batched sale settlement."""

from argparse import ArgumentParser
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v409 import BASE, HERE, OUTPUT
from resource_tools import decode
from test_v375 import embedded


def verify(candidate, runtime):
    old_bytes, before, _, _ = embedded(BASE, '1.408')
    new_bytes, after, modules, source = embedded(candidate, '1.409')
    assert [i for i in range(before.protos[0].nkgc)
            if before.protos[0].gc(i) != after.protos[0].gc(i)] == [12, 14, 22]
    assert b'local PICKUP_RADIUS=9' in source and b'local CHECK_INTERVAL_MS=2700' in source
    assert b'local WAL_INTERVAL_MS=3000' in source
    _, old = decode(old_bytes, (22, 30))
    _, new = decode(new_bytes, (22,))
    assert [p.idx for p, previous in zip(new[22].protos, old[22].protos, strict=True)
            if p.raw != previous.raw] == [97]
    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('function() return exits end', 'function() return exits end,E')
    tests = (HERE / 'drop_sales_v409.lua').read_text(encoding='utf-8')
    with TemporaryDirectory(prefix='guimeng-v409-') as directory:
        path = Path(directory)
        (path / 'new.res').write_bytes(new_bytes)
        (path / 'new.lua').write_bytes(source)
        for name, module, index in (('old_drop', old[22], 97), ('new_drop', new[22], 97),
                                    ('helix', old[30], 97), ('credit', modules[12], 194)):
            (path / f'{name}.ljbc').write_bytes(standalone(module, trees(module), index))
        for opts in ('', "require('jit.opt').start('hotloop=1','hotexit=1')\n"):
            (path / 'verify.lua').write_bytes((opts + boot + '\n' + tests).encode('gbk'))
            run([str(runtime.resolve()), 'verify.lua'], cwd=path, check=True, timeout=40)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--runtime', type=Path, required=True)
    args = parser.parse_args()
    verify(args.resource, args.runtime)
