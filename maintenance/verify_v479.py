"""Replay both real on-hit callbacks and the native damage/death path for v1.479."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v139 import ad, jump
from patch_v471 import SET_CONFIG, SET_END, SET_START
from patch_v479 import BASE, BASE_SHA, HERE, OUTPUT
from resource_tools import decode
from test_v375 import embedded


def verify(candidate, runtime):
    base, old_outer, old, _ = embedded(BASE, '1.478')
    new, outer, modules, source = embedded(candidate, '1.479')
    assert sha256(base).hexdigest() == BASE_SHA
    assert [i for i in range(outer.protos[0].nkgc)
            if outer.protos[0].gc(i) != old_outer.protos[0].gc(i)] == [12, 14, 22]
    expected = {196, 275, 278, 282, 321, 18046}
    assert {a.idx for a, b in zip(old[12].protos, modules[12].protos, strict=True) if a.bc != b.bc} == expected
    assert old[12].protos[SET_CONFIG].raw == modules[12].protos[SET_CONFIG].raw
    assert old[12].protos[18046].bc[1201:1219] == modules[12].protos[18046].bc[1213:1231]
    assert old[14].protos[421].raw == modules[14].protos[421].raw
    modules.update(decode(new, (22, 26))[1])
    old.update(decode(base, (22,))[1])
    assert {a.idx for a, b in zip(old[22].protos, modules[22].protos, strict=True) if a.bc != b.bc} == {56}
    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('function() return exits end\nend', 'function() return exits end,E\nend')
    boot = boot.replace("local S={Hero=", "local S={script_setting={Ux雌=E.Ux雌},pl_setting={},Hero=")
    cases = (HERE / 'lifesteal_regression_v479.lua').read_text(encoding='utf-8-sig')
    modes = {}
    with TemporaryDirectory(prefix='guimeng-lifesteal-v479-') as tmp:
        work = Path(tmp)
        (work / 'new.lua').write_bytes(source)
        (work / 'new.res').write_bytes(new)
        (work / 'Log').mkdir()
        jobs = {
            12: [('hero_script', 282, 652, None, 0), ('merc_script', 18046, 872, None, 0),
                 ('hero_heal', 227, None, None, 0), ('merc_heal', 265, 581, None, 0),
                 ('generator', 196, None, None, 0), ('forge', 275, 158, 224, 10),
                 ('tooltip', 321, 1437, 1480, 3), ('upgrade', 278, 874, 895, 8)],
            22: [('receive', 56, None, None, 0), ('merc_attack', 44, 34, 114, None)],
            26: [('hero_attack', 29, 55, 137, None)],
        }
        for mid, specs in jobs.items():
            mod = modules[mid]
            tree = trees(mod)
            for name, index, start, stop, result in specs:
                p = mod.protos[index]
                edits = {} if start is None else {0: jump(0, start, p.frame)}
                if stop is not None:
                    edits[stop] = ad('RET0', 0, 1) if result is None else ad('RET1', result, 2)
                params = p.frame if name in ('hero_script', 'merc_script', 'forge', 'tooltip', 'upgrade') else None
                (work / f'{name}.ljbc').write_bytes(standalone(mod, tree, index, edits, params))
        mod = modules[12]
        tree = trees(mod)
        for name, index, edits in (
            ('config', 143, {0: jump(0, 1238), 1251: ad('RET1', 2, 2)}),
            ('enchants', SET_CONFIG, {0: ad('TNEW', 2, 0), 1: jump(1, SET_START, 3),
                                     SET_END: ad('RET1', 2, 2)}),
        ):
            (work / f'{name}.ljbc').write_bytes(standalone(mod, tree, index, edits))
        for mode in ('normal', 'hot'):
            script = f'local mode={mode!r}\nlocal ok,err=xpcall(function()\n' + boot + '\n' + cases
            script += '\nend,debug.traceback)\nif not ok then error(err,0) end\n'
            (work / 'verify.lua').write_bytes(script.encode('gbk'))
            result = run([str(runtime.resolve()), 'verify.lua'], cwd=work, capture_output=True, timeout=40)
            output = (result.stdout + result.stderr).decode('gbk', 'replace').strip()
            print(output)
            assert not result.returncode and 'LIFESTEAL_PASS' in output, (mode, output)
            modes[mode] = output
    return {'version': 'v1.479', 'base': 'v1.478', 'base_sha256': BASE_SHA, 'sha256': sha256(new).hexdigest(),
            'bytes': len(new), 'all_passed': True, 'runtime_modes': modes}


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--runtime', type=Path, required=True)
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    result = verify(args.resource, args.runtime)
    if args.report:
        args.report.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
