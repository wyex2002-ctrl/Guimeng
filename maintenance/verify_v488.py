"""Verify floor boundaries and both native layers of the target tooltip."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v139 import ad, jump
from patch_v485 import RESISTANCE, monster_rows
from patch_v488 import BASE, BASE_SHA, COORDINATOR, HERE, OUTPUT
from resource_tools import decode
from test_v375 import embedded


def verify(candidate, runtime):
    before, old_outer, old, old_source = embedded(BASE, '1.487')
    data, outer, modules, source = embedded(candidate, '1.488')
    assert sha256(before).hexdigest() == BASE_SHA
    assert [i for i in range(outer.protos[0].nkgc)
            if outer.protos[0].gc(i) != old_outer.protos[0].gc(i)] == [12, 14, 78]
    old.update(decode(before, (78,))[1])
    modules.update(decode(data, (22, 26, 78))[1])
    callbacks = {p.idx for p in old[12].protos if p.bc == old[12].protos[10334].bc}
    assert len(callbacks) == 247
    for mid, expected in ((12, callbacks), (14, set()), (78, {7})):
        assert {a.idx for a, b in zip(old[mid].protos, modules[mid].protos, strict=True)
                if a.bc != b.bc} == expected

    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('function() return exits end\nend', 'function() return exits end,E\nend')
    boot = boot.replace("local S={Hero=", "local S={script_setting={Ux雌=E.Ux雌},pl_setting={},Hero=")
    fixture = (HERE / 'monster_resistance_regression_v485.lua').read_text(encoding='utf-8-sig')
    fixture = fixture.split("\nlocal old,new=fixture('old'),fixture('new')", 1)[0]
    cases = (HERE / 'rounding_hud_regression_v488.lua').read_text(encoding='utf-8-sig')
    keys = ','.join(json.dumps(k, ensure_ascii=False) for k in RESISTANCE)
    rows = monster_rows(old[12])
    table = ''.join(f' [{json.dumps(n, ensure_ascii=False)}]={{{",".join(map(str, v))}}},\n'
                    for n, v in rows.items())
    modes = {}
    with TemporaryDirectory(prefix='guimeng-rounding-hud-v488-') as tmp:
        work = Path(tmp)
        (work / 'Log').mkdir()
        for name, payload, code in (('old', before, old_source), ('new', data, source)):
            (work / f'{name}.res').write_bytes(payload)
            (work / f'{name}.lua').write_bytes(code)
        (work / 'tables.lua').write_bytes((f'return {{{keys}}},{{\n{table}}}\n').encode('gbk'))

        def extract(name, db, tree, index, edits=None, registers=False):
            p = db.protos[index]
            (work / f'{name}.ljbc').write_bytes(standalone(db, tree, index, edits, p.frame if registers else None))

        db, sys, event, player = (modules[mid] for mid in (12, 14, 22, 26))
        tdb, tsys, tev, tpl = (trees(module) for module in (db, sys, event, player))
        for name, native in (('old', old), ('new', modules)):
            extract(f'{name}_get', sys, tsys, 460)
            chunk, = (b for b in native[14].protos[428].strings() if b.startswith(COORDINATOR))
            (work / f'{name}_coordinator.lua').write_bytes(chunk)
            drawer = native[78].protos[7]
            assert drawer.bc[-2] == ad('MOV', 10, 0)
            extract(f'{name}_frame', native[78], trees(native[78]), 7,
                    {0: jump(0, 846, drawer.frame), drawer.nbc - 2: ad('RET0', 0, 1)}, True)
            attack = native[12].protos[10334]
            extract(f'{name}_incoming', native[12], tdb if name == 'new' else trees(old[12]), 10334,
                    {0: jump(0, 304, attack.frame), 308: jump(308, 451, attack.frame)}, True)
        extract('target_hud', db, tdb, 10339)
        extract('protect', sys, tsys, 502)
        extract('spawn_attributes', event, tev, 0,
                {0: jump(0, 894, event.protos[0].frame), 904: ad('RET0', 0, 1)}, True)
        frame = db.protos[282].frame
        extract('hero_attack', db, tdb, 282, {0: jump(0, 264, frame), 295: jump(295, 598, frame)}, True)
        extract('merc_attack', db, tdb, 18046, {0: jump(0, 810, db.protos[18046].frame)}, True)
        extract('receive_event', event, tev, 56)
        extract('receive_hero', player, tpl, 20,
                {0: jump(0, 204, player.protos[20].frame), 247: ad('RET0', 0, 1)})
        for mode in ('normal', 'hot'):
            script = f'local mode={mode!r}\nlocal ok,err=xpcall(function()\n{boot}\n{fixture}\n{cases}'
            script += '\nend,debug.traceback)\nif not ok then error(err,0) end\n'
            (work / 'verify.lua').write_bytes(script.encode('gbk'))
            result = run([str(runtime.resolve()), 'verify.lua'], cwd=work, capture_output=True, timeout=40)
            output = (result.stdout.decode('gbk', 'replace') + result.stderr.decode('utf-8', 'replace')).strip()
            print(output)
            assert not result.returncode and 'ROUNDING_HUD_V488_PASS' in output, (mode, output)
            modes[mode] = output
    return {'version': 'v1.488', 'base': 'v1.487', 'base_sha256': BASE_SHA,
            'sha256': sha256(data).hexdigest(), 'bytes': len(data), 'all_passed': True,
            'monster_callbacks': len(callbacks), 'runtime_modes': modes}


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--runtime', type=Path, required=True)
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    report = verify(args.resource, args.runtime)
    if args.report:
        args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
