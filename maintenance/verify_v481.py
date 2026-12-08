"""Run the original shield dispatch and incoming damage stages of the client."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v139 import ad, jump
from patch_v481 import BASE, BASE_SHA, HERE, OUTPUT, REDUCTION_KEY, REDUCTIONS, shield_dispatchers
from resource_tools import decode
from test_v375 import embedded


def verify(candidate, runtime):
    base, old_outer, old, _ = embedded(BASE, '1.480')
    new, outer, modules, source = embedded(candidate, '1.481')
    assert sha256(base).hexdigest() == BASE_SHA
    assert [i for i in range(outer.protos[0].nkgc)
            if outer.protos[0].gc(i) != old_outer.protos[0].gc(i)] == [12, 14]
    ids = [p.idx for p in shield_dispatchers(old[12])]
    assert {a.idx for a, b in zip(old[12].protos, modules[12].protos, strict=True) if a.bc != b.bc} == set(ids)
    assert all(a.bc == b.bc for a, b in zip(old[14].protos, modules[14].protos, strict=True))
    old_config, config = old[12].protos[143], modules[12].protos[143]
    assert old_config.bc == config.bc
    expected = {config.bc[pc] >> 16: reduction for pc, reduction in zip(range(2430, 2441, 2), REDUCTIONS)}
    for key in range(config.nkgc):
        if key in expected:
            old_type, before, old_fields = old_config.gc(key)
            new_type, after, new_fields = config.gc(key)
            assert old_type == new_type and before == after
            fields = dict(new_fields)
            assert fields.pop(REDUCTION_KEY) == ('int', expected[key])
            assert dict(old_fields) == fields
        else:
            assert old_config.gc(key) == config.gc(key), key

    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('function() return exits end\nend', 'function() return exits end,E\nend')
    boot = boot.replace("local S={Hero=", "local S={script_setting={Ux雌=E.Ux雌},pl_setting={},Hero=")
    cases = (HERE / 'magic_shield_regression_v481.lua').read_text(encoding='utf-8-sig')
    ids_lua = '{' + ','.join(map(str, ids)) + '}'
    modes = {}
    with TemporaryDirectory(prefix='guimeng-magic-shield-v481-') as tmp:
        work = Path(tmp)
        (work / 'Log').mkdir()
        (work / 'new.res').write_bytes(new)
        (work / 'new.lua').write_bytes(source)
        db = modules[12]
        tree = trees(db)
        for index in ids:
            (work / f'shield{index}.ljbc').write_bytes(standalone(db, tree, index))
        (work / 'rules.ljbc').write_bytes(standalone(db, tree, 143,
            {0: ad('TNEW', 1, 0), 1: jump(1, 2429, 2), 2444: ad('RET1', 1, 2)}))
        p = db.protos[10334]
        (work / 'multiplier.ljbc').write_bytes(standalone(db, tree, 10334,
            {0: jump(0, 304, p.frame), 308: ad('RET1', 16, 2)}, p.frame))
        (work / 'incoming.ljbc').write_bytes(standalone(db, tree, 10334,
            {0: jump(0, 560, p.frame), 591: ad('RET1', 6, 2)}, p.frame))
        mod26 = decode(new, (26,))[1][26]
        receive = mod26.protos[20]
        (work / 'receive.ljbc').write_bytes(standalone(mod26, trees(mod26), 20,
            {0: jump(0, 204, receive.frame), 247: ad('RET0', 0, 1)}))
        for mode in ('normal', 'hot'):
            script = f'local mode={mode!r}\nlocal ids={ids_lua}\nlocal ok,err=xpcall(function()\n' + boot + '\n' + cases
            script += '\nend,debug.traceback)\nif not ok then error(err,0) end\n'
            (work / 'verify.lua').write_bytes(script.encode('gbk'))
            result = run([str(runtime.resolve()), 'verify.lua'], cwd=work, capture_output=True, timeout=50)
            output = (result.stdout + result.stderr).decode('gbk', 'replace').strip()
            print(output)
            assert not result.returncode and 'MAGIC_SHIELD_V481_PASS' in output, (mode, output)
            modes[mode] = output
    return {'version': 'v1.481', 'base': 'v1.480', 'base_sha256': BASE_SHA, 'sha256': sha256(new).hexdigest(),
            'bytes': len(new), 'all_passed': True, 'cast_dispatchers': len(ids), 'runtime_modes': modes}


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--runtime', type=Path, required=True)
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    report = verify(args.resource, args.runtime)
    if args.report:
        args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
