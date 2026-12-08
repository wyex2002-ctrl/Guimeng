"""Check combat explanations across distinct public and native target objects."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v139 import OPS, ad, jump
from patch_v476 import BASE, BASE_SHA, HERE, OUTPUT
from register_gaps_v406 import Flow, captures
from resource_tools import decode
from test_v375 import embedded


def tag(p, label):
    return next(i for i, w in enumerate(p.bc) if OPS[w & 255] == 'KSTR' and p.gc(w >> 16) == label)


def verify(resource, runtime):
    old, old_outer, previous, old_source = embedded(BASE, '1.475')
    new, outer, modules, current = embedded(resource, '1.476')
    assert sha256(old).hexdigest() == BASE_SHA
    assert [i for i in range(outer.protos[0].nkgc)
            if outer.protos[0].gc(i) != old_outer.protos[0].gc(i)] == [12, 14]
    db = modules[12]
    masks = captures(db)
    changed = [p.idx for p, before in zip(db.protos, previous[12].protos, strict=True) if p.bc != before.bc]
    monsters = {p.idx for p in previous[12].protos if p.bc == previous[12].protos[10334].bc}
    assert set(changed) == {282, 18046, *monsters} and len(monsters) == 247
    for index in changed:
        flow = Flow(db.protos[index], masks[index])
        assert not list(flow.gaps(flow.missing()))
        assert not list(flow.gaps(flow.missing(recorder=False)))
    _, native = decode(new, (22, 26))
    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('function() return exits end\nend', 'function() return exits end,E\nend')
    cases = (HERE / 'combat_log_regression_v476.lua').read_text(encoding='utf-8-sig')
    outputs = {}
    with TemporaryDirectory(prefix='guimeng-combat-v476-') as tmp:
        work = Path(tmp)
        for label, res, source, data in (('old', old, old_source, previous[12]), ('new', new, current, db)):
            (work / f'{label}.res').write_bytes(res)
            (work / f'{label}.lua').write_bytes(source)
            tree = trees(data)
            for side, index, anchor, stop in (('hero', 282, 685, 727), ('merc', 18046, 909, 1010)):
                p = data.protos[index]
                start = tag(p, b'script_pre')
                edits = {0: jump(0, start - 3, p.frame), stop + start - anchor: ad('RET1', 14, 2)}
                (work / f'{label}_{side}.ljbc').write_bytes(standalone(data, tree, index, edits, p.frame))
        for side, mid, index, start, stop in (('hero', 26, 29, 82, 137), ('merc', 22, 44, 59, 114)):
            data = native[mid]
            p = data.protos[index]
            edits = {0: jump(0, start, p.frame), stop: ad('RET1', 14, 2)}
            (work / f'hit_{side}.ljbc').write_bytes(standalone(data, trees(data), index, edits, p.frame))
        tree = trees(db)
        for side, index, threshold in (('hero', 282, 22), ('merc', 18046, 21)):
            p = db.protos[index]
            start = tag(p, b'pierce_roll')
            branch = next(i for i in range(start + 1, start + 15) if p.bc[i] == ad('ISGE', 11, threshold)) + 1
            stop = branch + 1 + (p.bc[branch] >> 16) - 32768
            edits = {0: jump(0, start - 3, p.frame), stop: ad('RET1', 17, 2)}
            (work / f'pierce_{side}.ljbc').write_bytes(standalone(db, tree, index, edits, p.frame))
        (work / 'Log').mkdir()
        for mode in ('normal', 'hot'):
            (work / 'Log' / 'guimeng_combat_latest.txt').unlink(missing_ok=True)
            script = f'local mode={mode!r}\nlocal ok,msg=xpcall(function()\n' + boot + '\n' + cases
            script += '\nend,debug.traceback)\nif not ok then error(msg,0) end\n'
            (work / 'verify.lua').write_bytes(script.encode('gbk'))
            result = run([str(runtime.resolve()), 'verify.lua'], cwd=work, capture_output=True, timeout=40)
            output = (result.stdout + result.stderr).decode('utf-8', 'replace').strip()
            print(output)
            assert not result.returncode and 'COMBAT_V476_PASS' in output, (mode, output)
            outputs[mode] = output
    return {'version': 'v1.476', 'base': 'v1.475', 'base_sha256': BASE_SHA, 'sha256': sha256(new).hexdigest(),
            'bytes': len(new), 'all_passed': True, 'runtime_modes': outputs}


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--runtime', type=Path, required=True)
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    result = verify(args.resource, args.runtime)
    if args.report:
        args.report.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
