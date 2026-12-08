"""Verify v1.482 through the actual attack and periodic bytecode entry points."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v139 import ad, jump
from patch_v482 import BASE, BASE_SHA, HERE, OUTPUT
from resource_tools import decode
from test_v375 import embedded


def verify(candidate, runtime):
    old_bytes, old_outer, old, _ = embedded(BASE, '1.481')
    data, outer, modules, source = embedded(candidate, '1.482')
    assert sha256(old_bytes).hexdigest() == BASE_SHA
    assert [i for i in range(outer.protos[0].nkgc)
            if outer.protos[0].gc(i) != old_outer.protos[0].gc(i)] == [12, 14, 22, 26, 40]
    old.update(decode(old_bytes, (22, 26, 40))[1])
    modules.update(decode(data, (22, 26, 40))[1])
    monsters = {p.idx for p in old[12].protos if p.bc == old[12].protos[10334].bc}
    assert len(monsters) == 247
    for mid, changed in ((12, monsters | {282, 18046}), (14, set()), (22, {44}), (26, {29}), (40, {5})):
        assert {a.idx for a, b in zip(old[mid].protos, modules[mid].protos, strict=True) if a.bc != b.bc} == changed

    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('function() return exits end\nend', 'function() return exits end,E\nend')
    boot = boot.replace("local S={Hero=", "local S={script_setting={Ux雌=E.Ux雌},pl_setting={},Hero=")
    cases = (HERE / 'damage_order_regression_v482.lua').read_text(encoding='utf-8-sig')
    modes = {}
    specs = {
        12: [('hero_script', 282, 598, None, 0), ('merc_script', 18046, 810, None, 0),
             ('monster_script', 10334, 529, None, 0)],
        22: [('receive_event', 56, None, None, None), ('native_normal', 44, 423, 763, 14),
             ('native_event', 44, 743, 763, 14)],
        26: [('receive_hero', 20, 204, 247, None), ('native_hero', 29, 573, 612, 17)],
        40: [('periodic_skill', 5, 330, 347, None), ('periodic_hp_loss', 5, 191, 208, None)],
    }
    with TemporaryDirectory(prefix='guimeng-damage-order-v482-') as tmp:
        work = Path(tmp)
        (work / 'Log').mkdir()
        (work / 'new.lua').write_bytes(source)
        (work / 'new.res').write_bytes(data)
        for mid, paths in specs.items():
            mod = modules[mid]
            subtrees = trees(mod)
            for name, index, start, stop, value in paths:
                p = mod.protos[index]
                edits = {} if start is None else {0: jump(0, start, p.frame)}
                if stop is not None:
                    edits[stop] = ad('RET1', value, 2) if value is not None else ad('RET0', 0, 1)
                params = None if name.startswith('receive_') else p.frame
                (work / f'{name}.ljbc').write_bytes(standalone(mod, subtrees, index, edits, params))
        for mode in ('normal', 'hot'):
            script = f'local mode={mode!r}\nlocal ok,err=xpcall(function()\n' + boot + '\n' + cases
            script += '\nend,debug.traceback)\nif not ok then error(err,0) end\n'
            (work / 'verify.lua').write_bytes(script.encode('gbk'))
            result = run([str(runtime.resolve()), 'verify.lua'], cwd=work, capture_output=True, timeout=40)
            output = (result.stdout + result.stderr).decode('gbk', 'replace').strip()
            print(output)
            assert not result.returncode and 'DAMAGE_ORDER_PASS' in output, (mode, output)
            modes[mode] = output
    return {'version': 'v1.482', 'base': 'v1.481', 'base_sha256': BASE_SHA, 'sha256': sha256(data).hexdigest(),
            'bytes': len(data), 'all_passed': True, 'monster_callbacks': len(monsters), 'runtime_modes': modes}


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--runtime', type=Path, required=True)
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    report = verify(args.resource, args.runtime)
    if args.report:
        args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
