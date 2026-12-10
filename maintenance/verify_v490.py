"""Replay the native skill dispatch, damage callback and health settlement."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v139 import ad, jump
from patch_v490 import BASE, BASE_SHA, HERE, OUTPUT
from resource_tools import decode
from test_v375 import embedded


def verify(resource, runtime):
    return verify_versions(BASE, BASE_SHA, '1.489', resource, '1.490', runtime)


def verify_versions(baseline, baseline_sha, base_version, resource, version, runtime, trace=False):
    base, old_outer, old, old_code = embedded(baseline, base_version)
    data, new_outer, new, new_code = embedded(resource, version)
    assert sha256(base).hexdigest() == baseline_sha and base[-10:] == data[-10:]
    assert [i for i in range(old_outer.protos[0].nkgc)
            if old_outer.protos[0].gc(i) != new_outer.protos[0].gc(i)] == ([12, 14] if trace else [12, 14, 26])
    old.update(decode(base, (26,))[1])
    new.update(decode(data, (22, 26))[1])
    for mid, changed in ((12, {282}), (14, set()), (26, {51})):
        actual = {a.idx for a, b in zip(old[mid].protos, new[mid].protos, strict=True) if a.bc != b.bc}
        assert actual == (set() if trace else changed), (mid, actual)

    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('function() return exits end\nend', 'function() return exits end,E\nend')
    boot = boot.replace('local S={Hero=', 'local S={script_setting={Ux雌=E.Ux雌},pl_setting={},Hero=')
    cases = (HERE / 'cisha_regression_v490.lua').read_text(encoding='utf-8-sig')
    outputs = {}
    with TemporaryDirectory(prefix='guimeng-cisha-v490-') as folder:
        work = Path(folder)
        (work / 'Log').mkdir()

        def write_native(name, module, index, edits=None, params=None):
            (work / f'{name}.ljbc').write_bytes(standalone(module, trees(module), index, edits, params))

        for tag, payload, code, modules in (('old', base, old_code, old), ('new', data, new_code, new)):
            (work / f'{tag}.res').write_bytes(payload)
            (work / f'{tag}.lua').write_bytes(code)
            p = modules[12].protos[282]
            write_native(f'{tag}-damage', modules[12], 282, {0: jump(0, 6, p.frame)})
            write_native(f'{tag}-swing', modules[26], 51)
        write_native('attack', new[26], 29, {137: ad('RET1', 12, 2)})
        write_native('receive', new[22], 56)
        if trace:
            write_native('factory', new[26], 54, {18: ad('RET1', 7, 2)})
            write_native('retain', new[26], 53, {0: jump(0, 2478, 3), 2566: ad('RET0', 0, 1)}, 2)
        token = 'CISHA_V491_PASS' if trace else 'CISHA_V490_PASS'
        for mode, setup in (('normal', 'jit.off()'), ('hot', "require('jit.opt').start('hotloop=1','hotexit=1')")):
            script = f'local mode={mode!r}\nlocal trace={str(trace).lower()}\n{setup}\n'
            script += f'local ok,err=xpcall(function()\n{boot}\n{cases}'
            script += '\nend,debug.traceback)\nif not ok then error(err,0) end\n'
            (work / 'verify.lua').write_bytes(script.encode('gbk'))
            result = run([str(runtime.resolve()), 'verify.lua'], cwd=work, capture_output=True, timeout=35)
            output = (result.stdout + result.stderr).decode('gbk', 'replace').strip()
            print(output)
            assert result.returncode == 0 and token in output, output
            outputs[mode] = output
    return {'version': f'v{version}', 'base': f'v{base_version}', 'sha256': sha256(data).hexdigest(), 'bytes': len(data),
            'runtime_modes': outputs, 'all_passed': True}


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--runtime', type=Path, default=HERE / 'native_work/v372-client/lua20_runner.exe')
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    report = verify(args.resource, args.runtime)
    if args.report:
        args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
