"""Verify the v1.484 combat order through original client callbacks."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v139 import ad, jump
from patch_v484 import BASE, BASE_SHA, HERE, OUTPUT
from resource_tools import decode
from test_v375 import embedded


def verify(candidate, runtime):
    before, old_outer, old, _ = embedded(BASE, '1.483')
    data, outer, modules, source = embedded(candidate, '1.484')
    assert sha256(before).hexdigest() == BASE_SHA
    assert [i for i in range(outer.protos[0].nkgc)
            if outer.protos[0].gc(i) != old_outer.protos[0].gc(i)] == [12, 14]
    monsters = {p.idx for p in old[12].protos if p.bc == old[12].protos[10334].bc}
    assert len(monsters) == 247
    assert {a.idx for a, b in zip(old[12].protos, modules[12].protos, strict=True) if a.bc != b.bc} == monsters
    assert all(a.bc == b.bc for a, b in zip(old[14].protos, modules[14].protos, strict=True))
    assert old[12].protos[6488].raw == modules[12].protos[6488].raw
    modules.update(decode(data, (22, 26, 40))[1])

    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('function() return exits end\nend', 'function() return exits end,E\nend')
    boot = boot.replace('local S={Hero=', 'local S={script_setting={Ux雌=E.Ux雌},pl_setting={},Hero=')
    cases = (HERE / 'damage_order_regression_v484.lua').read_text(encoding='utf-8-sig')
    modes = {}
    with TemporaryDirectory(prefix='guimeng-damage-order-v484-') as tmp:
        work = Path(tmp)
        (work / 'Log').mkdir()
        (work / 'new.lua').write_bytes(source)
        (work / 'new.res').write_bytes(data)
        subtrees = {mid: trees(mod) for mid, mod in modules.items()}

        def extract(name, mid, index, start=None, *, branch=None, stop=None, registers=True):
            mod = modules[mid]
            frame = mod.protos[index].frame
            edits = {} if start is None else {0: jump(0, start, frame)}
            if branch:
                pc, target = branch
                edits[pc] = jump(pc, target, frame)
            if stop:
                pc, reg = stop
                edits[pc] = ad('RET0', 0, 1) if reg is None else ad('RET1', reg, 2)
            (work / f'{name}.ljbc').write_bytes(standalone(mod, subtrees[mid], index, edits, frame if registers else None))

        extract('hero_attack', 12, 282, 264, branch=(295, 598))
        extract('merc_attack', 12, 18046, 425, branch=(456, 810))
        extract('incoming', 12, 10334, 304, branch=(308, 451))
        extract('public_index', 14, 340, registers=False)
        extract('event_object', 14, 236, registers=False)
        extract('shield', 12, 4136, registers=False)
        (work / 'shield_rules.ljbc').write_bytes(standalone(modules[12], subtrees[12], 143,
            {0: ad('TNEW', 1, 0), 1: jump(1, 2429, 2), 2444: ad('RET1', 1, 2)}))
        extract('receive_hero', 26, 20, 204, stop=(247, None), registers=False)
        extract('receive_event', 22, 56, registers=False)
        extract('native_hurt', 22, 44, 423, stop=(763, 14))
        extract('periodic_skill', 40, 5, 330, stop=(347, None))
        extract('periodic_hp_loss', 40, 5, 191, stop=(208, None), registers=False)
        for mode in ('normal', 'hot'):
            script = f'local mode={mode!r}\nlocal ok,err=xpcall(function()\n{boot}\n{cases}'
            script += '\nend,debug.traceback)\nif not ok then error(err,0) end\n'
            (work / 'verify.lua').write_bytes(script.encode('gbk'))
            result = run([str(runtime.resolve()), 'verify.lua'], cwd=work, capture_output=True, timeout=40)
            output = (result.stdout.decode('gbk', 'replace') + result.stderr.decode('utf-8', 'replace')).strip()
            print(output)
            assert not result.returncode and 'DAMAGE_ORDER_V484_PASS' in output, (mode, output)
            modes[mode] = output
    return {'version': 'v1.484', 'base': 'v1.483', 'base_sha256': BASE_SHA, 'sha256': sha256(data).hexdigest(),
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
