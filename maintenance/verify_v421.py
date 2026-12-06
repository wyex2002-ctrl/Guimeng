"""Check Laishi equipment locks through the native slots, handlers and saves."""

from argparse import ArgumentParser
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from ljdis import OPS
from native_test_utils import standalone, trees
from patch_v139 import abc, ad, gcid, jump
from patch_v421 import BASE, GUARD, HERE, OUTPUT
from resource_tools import decode
from test_v375 import embedded


def entry_points(p, name):
    return [pc for pc, w in enumerate(p.bc)
            if OPS[w & 255] == 'GGET' and p.gc(w >> 16) == name.encode()]


def verify(candidate, runtime, *, base_path=BASE, old_version='1.420', version='1.421', icon_size=15):
    baseline, old_outer, old, old_runtime = embedded(base_path, old_version)
    data, outer, modules, source = embedded(candidate, version)
    outer_changes = [12, 14, 34] if version == '1.421' else [12, 14]
    assert [i for i in range(outer.protos[0].nkgc)
            if outer.protos[0].gc(i) != old_outer.protos[0].gc(i)] == outer_changes
    for mid, unchanged in ((12, (194, 290)), (14, (99, 116, 253, 460, 502, 616))):
        assert all(modules[mid].protos[i].raw == old[mid].protos[i].raw for i in unchanged)
    assert b'local WAL_INTERVAL_MS=3000' in source and b'local WAL_INTERVAL_MS=3000' in old_runtime
    controls = decode(data, (34,))[1][34]
    old_controls = decode(baseline, (34,))[1][34]
    assert {p.idx for p, q in zip(controls.protos, old_controls.protos, strict=True) if p.raw != q.raw} == (
        {2, 27} if 34 in outer_changes else set())

    db, system = modules[12], modules[14]
    npc = db.protos[37]
    drop = system.protos[451]
    draw, = entry_points(controls.protos[27], '__gm_equipment_lock_draw_v421')
    ground, = entry_points(drop, GUARD)
    assert len(entry_points(npc, GUARD)) == 2
    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('function() return exits end', 'function() return exits end,E')
    disk = (HERE / 'v379/regression_dual.lua').read_text(encoding='utf-8-sig').split('-- run cases --', 1)[0]
    boot = boot.replace('local files={}\n', 'local files={}\n' + disk)
    boot = boot.replace('return {QueryPerformanceCounter=handle.QueryPerformanceCounter,\n'
                        '            QueryPerformanceFrequency=handle.QueryPerformanceFrequency}',
                        'return fake_kernel(handle)')
    fixture = (HERE / 'inventory_regression_v402.lua').read_text(encoding='utf-8').split('\ndo\n local old=fixture', 1)[0]
    fixture = fixture.replace('native=native,system=system}', 'native=native,system=system,E=E}')
    cases = f'local icon_size={icon_size}\n' + (HERE / 'equipment_lock_regression_v421.lua').read_text(encoding='utf-8')
    manual = system.protos[428].gc(230).replace(b'\nreturn dispatch', b'\nreturn function(U,G,w,hero) '
                    b'buttonRequest={window=w,hero=hero}; return tick(U,G,false) end')
    with TemporaryDirectory(prefix='guimeng-v421-') as folder:
        path = Path(folder)
        for name, payload in {'old.res': baseline, 'old.lua': old_runtime, 'new.res': data, 'new.lua': source,
                              'manual.lua': manual}.items():
            (path / name).write_bytes(payload)
        for mid, module, indexes in ((12, db, (226, 194)),
                                     (14, system, (87, 116, 456, 460, 481, 502, 616)),
                                     (34, controls, (2, 12, 17, 19))):
            subtree = trees(module)
            for index in indexes:
                (path / f'new_{mid}_{index}.ljbc').write_bytes(standalone(module, subtree, index))
        (path / 'draw.ljbc').write_bytes(standalone(controls, trees(controls), 27, {0: jump(0, draw, 5)}))
        db_tree, system_tree = trees(db), trees(system)
        for side, pc in enumerate(entry_points(npc, GUARD), 1):
            handled = pc + 8 + (npc.bc[pc + 7] >> 16) - 32768
            edits = {0: ad('MOV', 5, 0), 1: jump(1, pc, 6), pc + 8: ad('KPRI', 6, 1),
                     pc + 9: ad('RET1', 6, 2), handled + 1: ad('RET1', 6, 2)}
            (path / f'npc{side}.ljbc').write_bytes(standalone(db, db_tree, 37, edits))
        handled = ground + 8 + (drop.bc[ground + 7] >> 16) - 32768
        edits = {0: ad('GGET', 0, gcid(drop, 'Q_鼠标')), 1: abc('TGETS', 0, 0, gcid(drop, '物品来源')),
                 2: ad('KSHORT', 1, 1), 3: jump(3, ground, 2), ground + 8: ad('KPRI', 0, 1),
                 ground + 9: ad('RET1', 0, 2), handled: ad('KPRI', 0, 2), handled + 1: ad('RET1', 0, 2)}
        (path / 'drop.ljbc').write_bytes(standalone(system, system_tree, 451, edits))
        for hot in ('', "require('jit.opt').start('hotloop=1','hotexit=1')\n"):
            (path / 'verify.lua').write_bytes((hot + boot + fixture + '\n' + cases).encode('gbk'))
            run([str(runtime.resolve()), 'verify.lua'], cwd=path, check=True, timeout=45)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--runtime', type=Path, required=True)
    args = parser.parse_args()
    verify(args.resource, args.runtime)
