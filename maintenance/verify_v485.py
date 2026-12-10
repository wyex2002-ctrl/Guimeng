"""Compare all monster resistance slots and their damage on the game LuaJIT."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v139 import ad, jump
from patch_v485 import BASE, BASE_SHA, HERE, OUTPUT, RESISTANCE, monster_rows
from resource_tools import decode
from test_v375 import embedded


def verify(candidate, runtime):
    base, old_outer, old, old_source = embedded(BASE, '1.484')
    data, outer, modules, source = embedded(candidate, '1.485')
    assert sha256(base).hexdigest() == BASE_SHA
    assert [i for i in range(outer.protos[0].nkgc)
            if outer.protos[0].gc(i) != old_outer.protos[0].gc(i)] == [12, 14]
    for mid, expected in ((12, set()), (14, {460})):
        assert {a.idx for a, b in zip(old[mid].protos, modules[mid].protos, strict=True)
                if a.bc != b.bc} == expected
    assert old[12].protos[6488].raw == modules[12].protos[6488].raw
    rows = monster_rows(old[12])
    module22 = decode(data, (22,))[1][22]
    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('function() return exits end\nend', 'function() return exits end,E\nend')
    boot = boot.replace('local S={Hero=', 'local S={script_setting={Ux雌=E.Ux雌},pl_setting={},Hero=')
    cases = (HERE / 'monster_resistance_regression_v485.lua').read_text(encoding='utf-8-sig')
    keys = ','.join(json.dumps(k, ensure_ascii=False) for k in RESISTANCE)
    table = ''.join(f' [{json.dumps(name, ensure_ascii=False)}]={{{",".join(map(str, values))}}},\n'
                    for name, values in rows.items())
    modes = {}
    with TemporaryDirectory(prefix='guimeng-monster-resist-v485-') as tmp:
        work = Path(tmp)
        (work / 'Log').mkdir()
        for name, payload, code in (('old', base, old_source), ('new', data, source)):
            (work / f'{name}.res').write_bytes(payload)
            (work / f'{name}.lua').write_bytes(code)
        (work / 'tables.lua').write_bytes((f'return {{{keys}}},{{\n{table}}}\n').encode('gbk'))

        def extract(name, db, tree, index, start=None, *, exits=None, registers=False):
            p = db.protos[index]
            edits = dict(exits or {})
            if start is not None:
                edits[0] = jump(0, start, p.frame)
            (work / f'{name}.ljbc').write_bytes(standalone(db, tree, index, edits, p.frame if registers else None))

        native12, native14 = modules[12], modules[14]
        old14, tree12, tree14, tree22 = old[14], trees(native12), trees(native14), trees(module22)
        extract('old_get', old14, trees(old14), 460)
        extract('new_get', native14, tree14, 460)
        extract('protect', native14, tree14, 502)
        extract('spawn_attributes', module22, tree22, 0, 894, exits={904: ad('RET0', 0, 1)}, registers=True)
        extract('target_hud', native12, tree12, 10339)
        frame = native12.protos[282].frame
        extract('hero_attack', native12, tree12, 282, 264, exits={295: jump(295, 598, frame)}, registers=True)
        extract('receive_event', module22, tree22, 56)
        for mode in ('normal', 'hot'):
            script = f'local mode={mode!r}\nlocal ok,err=xpcall(function()\n{boot}\n{cases}'
            script += '\nend,debug.traceback)\nif not ok then error(err,0) end\n'
            (work / 'verify.lua').write_bytes(script.encode('gbk'))
            result = run([str(runtime.resolve()), 'verify.lua'], cwd=work, capture_output=True, timeout=40)
            output = (result.stdout.decode('gbk', 'replace') + result.stderr.decode('utf-8', 'replace')).strip()
            print(output)
            assert not result.returncode and 'MONSTER_RESIST_V485_PASS' in output, (mode, output)
            modes[mode] = output
    return {'version': 'v1.485', 'base': 'v1.484', 'base_sha256': BASE_SHA, 'sha256': sha256(data).hexdigest(),
            'bytes': len(data), 'all_passed': True, 'templates': len(rows), 'element_slots': len(rows) * len(RESISTANCE),
            'protected_weak_slots': sum(-2 <= value < 0 for row in rows.values() for value in row),
            'runtime_modes': modes}


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--runtime', type=Path, required=True)
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    report = verify(args.resource, args.runtime)
    if args.report:
        args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
