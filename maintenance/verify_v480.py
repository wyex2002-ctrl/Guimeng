"""Compare original damage and random draws while checking v1.480 trace fields."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from ljdis import OPS
from native_test_utils import standalone, trees
from patch_v139 import abc, gcid, jump
from patch_v480 import BASE, BASE_SHA, HERE, OUTPUT
from resource_tools import decode
from test_v375 import embedded


def verify(candidate, runtime):
    base, old_outer, old, old_source = embedded(BASE, '1.479')
    new, outer, new_modules, source = embedded(candidate, '1.480')
    assert sha256(base).hexdigest() == BASE_SHA
    assert [i for i in range(outer.protos[0].nkgc)
            if outer.protos[0].gc(i) != old_outer.protos[0].gc(i)] == [12, 14]
    for mid, changed in ((12, {282, 18046}), (14, {390})):
        assert {a.idx for a, b in zip(old[mid].protos, new_modules[mid].protos, strict=True)
                if a.bc != b.bc} == changed
    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('function() return exits end\nend', 'function() return exits end,E\nend')
    boot = boot.replace("local S={Hero=", "local S={script_setting={Ux雌=E.Ux雌},pl_setting={},Hero=")
    cases = (HERE / 'attack_trace_regression_v480.lua').read_text(encoding='utf-8-sig')
    modes = {}
    with TemporaryDirectory(prefix='guimeng-attack-trace-v480-') as tmp:
        work = Path(tmp)
        (work / 'Log').mkdir()
        for label, payload, runtime_code, modules, bridge in (
            ('old', base, old_source, old, (193, 445)),
            ('new', new, source, new_modules, (204, 456)),
        ):
            (work / f'{label}.lua').write_bytes(runtime_code)
            (work / f'{label}.res').write_bytes(payload)
            db = modules[12]
            tree = trees(db)
            for role, index, start in (('hero', 282, 295), ('merc', 18046, 184)):
                p = db.protos[index]
                edits = {0: jump(0, start, p.frame)}
                if role == 'merc':
                    # Start with the physical stats already read, then bypass
                    # unneeded weapon-charge setup in this controlled fixture.
                    pc, onward = bridge
                    assert OPS[p.bc[pc] & 255] == 'TGETS'
                    assert OPS[p.bc[onward] & 255] == 'KSHORT'
                    edits.update({
                        pc: abc('TGETS', 19, 3, gcid(p, '属性')),
                        pc + 1: abc('TGETS', 19, 19, gcid(p, '伤害减免')),
                        pc + 2: abc('TGETS', 20, 6, gcid(p, '元素')),
                        pc + 3: jump(pc + 3, onward, p.frame),
                    })
                (work / f'{label}-{role}.ljbc').write_bytes(standalone(db, tree, index, edits, p.frame))
            mod = modules[14]
            (work / f'{label}-luck.ljbc').write_bytes(standalone(mod, trees(mod), 400))

        mod = decode(new, (22,))[1][22]
        (work / 'receive.ljbc').write_bytes(standalone(mod, trees(mod), 56))
        for mode in ('normal', 'hot'):
            script = f'local mode={mode!r}\nlocal ok,err=xpcall(function()\n' + boot + '\n' + cases
            script += '\nend,debug.traceback)\nif not ok then error(err,0) end\n'
            (work / 'verify.lua').write_bytes(script.encode('gbk'))
            result = run([str(runtime.resolve()), 'verify.lua'], cwd=work, capture_output=True, timeout=45)
            output = (result.stdout + result.stderr).decode('gbk', 'replace').strip()
            print(output)
            assert not result.returncode and 'ATTACK_TRACE_PASS' in output, (mode, output)
            modes[mode] = output
    return {'version': 'v1.480', 'base': 'v1.479', 'base_sha256': BASE_SHA, 'sha256': sha256(new).hexdigest(),
            'bytes': len(new), 'all_passed': True, 'runtime_modes': modes}


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--runtime', type=Path, required=True)
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    report = verify(args.resource, args.runtime)
    if args.report:
        args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
