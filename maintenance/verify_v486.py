"""Verify balanced resistance data, live target labels, and legacy periodic damage."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v139 import ad, jump
from patch_v485 import RESISTANCE, monster_rows
from patch_v486 import BASE, BASE_SHA, HERE, OUTPUT, panel_callbacks
from resource_tools import decode
from test_v375 import embedded


def verify(candidate, runtime, *, baseline=BASE, baseline_sha=BASE_SHA, old_version='1.485',
           version='1.486', regression='monster_resistance_regression_v486.lua', changed_panel=True):
    base, old_outer, old, old_source = embedded(baseline, old_version)
    data, outer, modules, source = embedded(candidate, version)
    assert sha256(base).hexdigest() == baseline_sha
    assert [i for i in range(outer.protos[0].nkgc)
            if outer.protos[0].gc(i) != old_outer.protos[0].gc(i)] == [12, 14]
    callbacks = {proto.idx for proto in panel_callbacks(old[12])}
    assert len(callbacks) == 247
    for mid, expected in ((12, callbacks if changed_panel else set()), (14, set())):
        assert {a.idx for a, b in zip(old[mid].protos, modules[mid].protos, strict=True)
                if a.bc != b.bc} == expected
    assert old[12].protos[6488].raw == modules[12].protos[6488].raw
    rows = monster_rows(old[12])
    event = decode(data, (22,))[1][22]
    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('function() return exits end\nend', 'function() return exits end,E\nend')
    boot = boot.replace('local S={Hero=', 'local S={script_setting={Ux雌=E.Ux雌},pl_setting={},Hero=')
    fixture = (HERE / 'monster_resistance_regression_v485.lua').read_text(encoding='utf-8-sig')
    fixture = fixture.split("\nlocal old,new=fixture('old'),fixture('new')", 1)[0]
    fixture = fixture.replace("native('target_hud',", "native(version..'_hud',")
    cases = (HERE / regression).read_text(encoding='utf-8-sig')
    keys = ','.join(json.dumps(k, ensure_ascii=False) for k in RESISTANCE)
    table = ''.join(f' [{json.dumps(n, ensure_ascii=False)}]={{{",".join(map(str, v))}}},\n'
                    for n, v in rows.items())
    modes = {}
    with TemporaryDirectory(prefix=f'guimeng-monster-resist-{version}-') as tmp:
        work = Path(tmp)
        (work / 'Log').mkdir()
        for name, payload, code in (('old', base, old_source), ('new', data, source)):
            (work / f'{name}.res').write_bytes(payload)
            (work / f'{name}.lua').write_bytes(code)
        (work / 'tables.lua').write_bytes((f'return {{{keys}}},{{\n{table}}}\n').encode('gbk'))

        def extract(name, db, tree, index, edits=None, registers=False):
            p = db.protos[index]
            (work / f'{name}.ljbc').write_bytes(standalone(db, tree, index, edits, p.frame if registers else None))

        for name, parts in (('old', old), ('new', modules)):
            extract(f'{name}_hud', parts[12], trees(parts[12]), 10339)
            extract(f'{name}_get', parts[14], trees(parts[14]), 460)
        native12, native14 = modules[12], modules[14]
        tree22 = trees(event)
        extract('protect', native14, trees(native14), 502)
        extract('spawn_attributes', event, tree22, 0,
                {0: jump(0, 894, event.protos[0].frame), 904: ad('RET0', 0, 1)}, True)
        frame = native12.protos[282].frame
        extract('hero_attack', native12, trees(native12), 282,
                {0: jump(0, 264, frame), 295: jump(295, 598, frame)}, True)
        extract('receive_event', event, tree22, 56)
        for mode in ('normal', 'hot'):
            script = f'local mode={mode!r}\nlocal ok,err=xpcall(function()\n{boot}\n{fixture}\n{cases}'
            script += '\nend,debug.traceback)\nif not ok then error(err,0) end\n'
            (work / 'verify.lua').write_bytes(script.encode('gbk'))
            result = run([str(runtime.resolve()), 'verify.lua'], cwd=work, capture_output=True, timeout=40)
            output = (result.stdout.decode('gbk', 'replace') + result.stderr.decode('utf-8', 'replace')).strip()
            print(output)
            assert not result.returncode and f'MONSTER_RESIST_V{version.split(".")[1]}_PASS' in output, (mode, output)
            modes[mode] = output
    return {'version': f'v{version}', 'base': f'v{old_version}', 'base_sha256': baseline_sha, 'sha256': sha256(data).hexdigest(),
            'bytes': len(data), 'all_passed': True, 'templates': len(rows), 'element_slots': len(rows) * len(RESISTANCE),
            'panel_callbacks': len(callbacks), 'runtime_modes': modes}


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--runtime', type=Path, required=True)
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    report = verify(args.resource, args.runtime)
    if args.report:
        args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
