"""Verify v1.420 sales against the embedded Lua and the original wallet."""

from argparse import ArgumentParser
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v420 import BASE, HERE, OUTPUT
from test_v375 import embedded


def verify(candidate, runtime):
    _, prior_outer, prior, old_source = embedded(BASE, '1.419')
    data, outer, current, source = embedded(candidate, '1.420')
    assert [i for i in range(outer.protos[0].nkgc)
            if outer.protos[0].gc(i) != prior_outer.protos[0].gc(i)] == [12, 14]
    changed = {p.idx for p, q in zip(current[12].protos, prior[12].protos, strict=True) if p.raw != q.raw}
    assert not changed.intersection({194, 290})
    system, old_system = current[14].protos[428], prior[14].protos[428]
    assert system.bc == old_system.bc
    assert [i for i in range(system.nkgc) if system.gc(i) != old_system.gc(i)] == [222, 230]
    assert all(current[14].protos[i].raw == prior[14].protos[i].raw for i in (99, 253, 256, 421, 460))
    for source_fragment in (b'local WAL_INTERVAL_MS=3000', b'local PICKUP_DELAY_MS=2000',
                            b'local PICKUP_RADIUS=11', b'wal_start_save=function('):
        assert source_fragment in source and source_fragment in old_source

    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('function() return exits end', 'function() return exits end,E')
    disk = (HERE / 'v379/regression_dual.lua').read_text(encoding='utf-8-sig').split('-- run cases --', 1)[0]
    boot = boot.replace('local files={}\n', 'local files={}\n' + disk)
    boot = boot.replace('return {QueryPerformanceCounter=handle.QueryPerformanceCounter,\n'
                        '            QueryPerformanceFrequency=handle.QueryPerformanceFrequency}',
                        'return fake_kernel(handle)')
    cases = (HERE / 'sales_regression_v420.lua').read_text(encoding='utf-8')
    manual = system.gc(230)
    assert manual.count(b'\nreturn dispatch') == 1
    manual = manual.replace(b'\nreturn dispatch', b'\nreturn function(U,G,w,hero) '
                            b'buttonRequest={window=w,hero=hero}; return tick(U,G,false) end')
    db = current[12]
    db_trees = trees(db)
    with TemporaryDirectory(prefix='guimeng-v420-') as folder:
        path = Path(folder)
        for name, payload in {'new.res': data, 'new.lua': source, 'manual.lua': manual,
                              'fallback.lua': system.gc(222),
                              'wallet.ljbc': standalone(db, db_trees, 194),
                              'accounting.ljbc': standalone(db, db_trees, 290)}.items():
            (path / name).write_bytes(payload)
        for hot in ('', "require('jit.opt').start('hotloop=1','hotexit=1')\n"):
            (path / 'verify.lua').write_bytes((hot + boot + cases).encode('gbk'))
            run([str(runtime.resolve()), 'verify.lua'], cwd=path, check=True, timeout=40)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--runtime', type=Path, required=True)
    args = parser.parse_args()
    verify(args.resource, args.runtime)
