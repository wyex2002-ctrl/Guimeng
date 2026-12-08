"""Compare v1.474 combat and recovery slices with the v1.473 baseline."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v139 import ad, jump
from patch_v474 import BASE, BASE_SHA, HERE, OUTPUT
from register_gaps_v406 import Flow, captures
from resource_tools import decode
from test_v375 import embedded


def slices(resource, work, label):
    _, modules = decode(resource, (12, 22, 26))
    current = label == 'new'
    groups = {
        12: [('hero_recover', 227, None, None), ('merc_recover', 265, 553, None),
             ('hero_script', 282, 682 if current else 672, (727 if current else 707, 14)),
             ('merc_script', 18046, 906 if current else 896, (1010 if current else 990, 14))],
        22: [('event', 44, 695 if current else 642, (869 if current else 741, 14))],
        26: [('hero', 29, 567 if current else 529, (736 if current else 623, 17)),
             ('hero_miss', 29, 537 if current else 514, None)],
    }
    for mid, entries in groups.items():
        db = modules[mid]
        tree = trees(db)
        for name, index, entry, endpoint in entries:
            p = db.protos[index]
            edits = {} if entry is None else {0: jump(0, entry, p.frame)}
            if endpoint:
                pc, result = endpoint
                edits[pc] = ad('RET1', result, 2)
            (work / f'{label}_{name}.ljbc').write_bytes(standalone(db, tree, index, edits, p.frame))
    return modules


def verify(resource, runtime):
    old, old_outer, _, old_code = embedded(BASE, '1.473')
    new, outer, _, code = embedded(resource, '1.474')
    assert sha256(old).hexdigest() == BASE_SHA
    assert [i for i in range(outer.protos[0].nkgc)
            if outer.protos[0].gc(i) != old_outer.protos[0].gc(i)] == [12, 14, 22, 26]
    assert b'pcall(S.__gm_combat_log_tick_v474)' in code
    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('function() return exits end\nend', 'function() return exits end,E\nend')
    cases = (HERE / 'combat_log_regression_v474.lua').read_text(encoding='utf-8-sig')
    modes = {}
    with TemporaryDirectory(prefix='guimeng-combat-v474-') as tmp:
        work = Path(tmp)
        for label, res, script in (('old', old, old_code), ('new', new, code)):
            (work / f'{label}.res').write_bytes(res)
            (work / f'{label}.lua').write_bytes(script)
        previous, updated = slices(old, work, 'old'), slices(new, work, 'new')
        for mid, touched in ((12, {227, 265, 282, 18046}), (22, {44}), (26, {29})):
            db = updated[mid]
            masks = captures(db)
            assert {b.idx for a, b in zip(previous[mid].protos, db.protos, strict=True)
                    if a.bc != b.bc} == touched
            for index in touched:
                flow = Flow(db.protos[index], masks[index])
                assert not list(flow.gaps(flow.missing()))
                assert not list(flow.gaps(flow.missing(recorder=False)))
        (work / 'Log').mkdir()
        for mode in ('normal', 'hot'):
            path = work / 'Log' / 'guimeng_combat_latest.txt'
            path.unlink(missing_ok=True)
            suite = f'local mode={mode!r}\nlocal ok,err=xpcall(function()\n' + boot + '\n' + cases
            (work / 'verify.lua').write_bytes((suite + '\nend,debug.traceback)\nif not ok then error(err,0) end\n').encode('gbk'))
            result = run([str(runtime.resolve()), 'verify.lua'], cwd=work, timeout=40, capture_output=True)
            output = (result.stdout + result.stderr).decode('utf-8', 'replace').strip()
            print(output)
            assert result.returncode == 0 and 'COMBAT_LOG_PASS' in output, (mode, output)
            modes[mode] = output
    return {'version': 'v1.474', 'base': 'v1.473', 'base_sha256': BASE_SHA,
            'sha256': sha256(new).hexdigest(), 'bytes': len(new), 'all_passed': True,
            'scope': 'Laishi, 32-bit LuaJIT 2.0, real combat and recovery bytecode slices with controlled game objects, on/off, bounded log and write failure',
            'runtime_modes': modes}


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--runtime', type=Path, required=True)
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    result = verify(args.resource, args.runtime)
    if args.report:
        args.report.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
