"""Load each rebuilt module and exercise the repaired native call paths."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from bytecode_relocate import BRANCHES
from ljdis import OPS
from native_test_utils import standalone, trees
from patch_v139 import ad, jump
from patch_v404_test import BASE as POISON_CONTROL
from patch_v406 import BASE, HERE, OUTPUT, BASE_SHA
from register_gaps_v406 import Flow, captures, initialisers
from resource_tools import decode
from test_v375 import embedded
from verify_v404_test import exports, target
from verify_v405_test import PROBE


def locations(build, mid, p):
    row = build['sites'][str(mid)].get(str(p.idx), {})
    pad = row.get('initialised', {})
    offsets, shift = [], 0
    for pc in range(p.nbc):
        offsets.append((pc + shift, pc + shift))
        if str(pc) in pad:
            shift += len(initialisers(sum(1 << reg for reg in pad[str(pc)])))
            offsets[-1] = (offsets[-1][0], pc + shift)
    return offsets


def native_cases(work, build, old, new):
    control, _, modules, source = embedded(POISON_CONTROL, '1.403')
    modules.update(decode(control, (22, 40))[1])
    (work / 'old.res').write_bytes(control)
    (work / 'old.lua').write_bytes(source)
    exports(work, 'old', modules)
    for name, mid, idx in [('poison', 12, 4605), ('transform', 12, 446),
                           ('status', 22, 94), ('stat', 14, 377), ('property_proxy', 14, 502)]:
        (work / f'new_{name}.ljbc').write_bytes(standalone(new[mid], trees(new[mid]), idx))

    def sliced(name, mid, idx, setup, finish):
        old_proto = old[mid].protos[idx]
        at = locations(build, mid, old_proto)
        edits = {at[pc][1]: instruction for pc, instruction in finish.items()}
        for pc, instruction in enumerate(setup):
            if isinstance(instruction, tuple):
                destination, active = instruction
                instruction = jump(at[pc][1], at[destination][0], active)
            edits[at[pc][1]] = instruction
        (work / name).write_bytes(standalone(new[mid], trees(new[mid]), idx, edits))

    p = old[12].protos[4605]
    entry, = (pc - 2 for pc, word in enumerate(p.bc) if OPS[word & 255] == 'ISEQS'
              and (word >> 8 & 255) == 7 and p.gc(word >> 16) == '召唤骷髅'.encode('gbk'))
    end = next(pc + 1 for pc, word in enumerate(p.bc) if pc > entry and OPS[word & 255] == 'TSETS'
               and p.gc(word >> 16 & 255) == '变身'.encode('gbk'))
    sliced('new_summon.ljbc', 12, 4605, [ad('MOV', 6, 0), (entry, 7)], {end: ad('RET1', 7, 2)})
    sliced('new_clock.ljbc', 40, 5, [(26, 1)], {pc: ad('RET0', 0, 1) for pc in (59, 73)})

    p = old[12].protos[10334]
    starts = [pc for pc, word in enumerate(p.bc) if OPS[word & 255] == 'GGET'
              and p.gc(word >> 16) == b'__gm_stat_v162' and p.bc[pc + 1] == ad('KSHORT', 32, 0)]
    attack, defense = starts[0] - 9, starts[1] - 7
    sliced('new_attack.ljbc', 12, 10334, [ad('MOV', 7, 0), (attack, 8)],
           {target(p, attack + 5): ad('RET1', 7, 2)})
    sliced('new_defense.ljbc', 12, 10334,
           [ad('MOV', 18, 0), ad('MOV', 13, 1), ad('MOV', 14, 2), (defense, 19)],
           {target(p, defense + 3): ad('RET', 13, 3)})

    setup = [ad('MOV', 8, 0), ad('TNEW', 4, 0)]
    sliced('drop_new.ljbc', 12, 10323, setup + [(733, 9)], {1018: ad('RET0', 0, 1)})
    p = old[12].protos[10323]
    (work / 'drop_old.ljbc').write_bytes(standalone(old[12], trees(old[12]), p.idx, {
        0: setup[0], 1: setup[1], 2: jump(2, 733, 9), 1018: ad('RET0', 0, 1),
    }))
    p = old[14].protos[428]
    sliced('frame.ljbc', 14, p.idx, [], {pc: ad('RET1', 0, 2) for pc in (11, target(p, 1))})


def verify(resource, runtime, build_path, report):
    build = json.loads(build_path.read_text(encoding='utf-8'))
    mids = range(2, 86, 2)
    baseline, _old_outer, _, _old_source = embedded(BASE, '1.405')
    data, _outer, _, source = embedded(resource, '1.406')
    assert sha256(baseline).hexdigest() == BASE_SHA == build['base_sha256']
    assert sha256(data).hexdigest() == build['sha256'] and data[-10:] == baseline[-10:]
    old_outer, old = decode(baseline, mids)
    outer, new = decode(data, mids)
    assert outer.protos[0].bc == old_outer.protos[0].bc
    initial_gaps, final_gaps = 0, 0
    for previous, current in ((True, old), (False, new)):
        count = 0
        for mid, mod in current.items():
            assert len(mod.protos) == len(old[mid].protos)
            assert mod.rebuild() == mod.raw
            for p, captured in zip(mod.protos, captures(mod), strict=True):
                flow = Flow(p, captured)
                count += sum(1 for _ in flow.gaps(flow.missing()))
                assert all(0 <= target(p, pc) < p.nbc for pc, op in enumerate(flow.ops) if op in BRANCHES)
        if previous:
            initial_gaps = count
        else:
            final_gaps = count
    assert initial_gaps > 0 and not final_gaps
    assert [i for i in range(outer.protos[0].nkgc) if outer.protos[0].gc(i) != old_outer.protos[0].gc(i)] == [
        mid for mid in mids if mid in (12, 14) or build['modules'][str(mid)].get('repaired_protos')
    ]

    outputs = {}
    with TemporaryDirectory(prefix='guimeng-v406-') as directory:
        work = Path(directory)
        (work / 'new.res').write_bytes(data)
        (work / 'new.lua').write_bytes(source)
        loads = []
        for mid, mod in new.items():
            file = f'module_{mid}.ljbc'
            (work / file).write_bytes(mod.raw)
            loads.append(f"assert(loadfile('{file}'))")
        native_cases(work, build, old, new)
        setup = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
        setup = setup.replace('function() return exits end', 'function() return exits end,E')
        poison = (HERE / 'combat_regression_v404.lua').read_text(encoding='utf-8')
        drop = (HERE / 'scripted_drop_regression_v395.lua').read_text(encoding='utf-8')
        drop = drop.replace("wins(prior,200)==1 and wins(fixed,200)==10", "wins(prior,200)==30 and wins(fixed,200)==30")
        drop = drop.replace('old ON 1/200, new OFF 1/200, new ON 10/200', 'OFF 1/200, both ON 30/200')
        cases = {'frame': '\n'.join(loads) + '\n' + PROBE,
                 'normal': setup + '\n' + poison + '\n' + drop,
                 'hot': "require('jit.opt').start('hotloop=1','hotexit=1')\n" + setup + '\n' + poison + '\n' + drop}
        for name, script in cases.items():
            (work / 'verify.lua').write_bytes(script.encode('gbk'))
            result = run([str(runtime.resolve()), 'verify.lua'], cwd=work, timeout=45, capture_output=True)
            outputs[name] = result.stdout.decode('gbk', errors='replace').splitlines()
            print(name, *outputs[name], sep='\n', flush=True)
            if result.stderr:
                print(result.stderr.decode('gbk', errors='replace'))
            result.check_returncode()
    assert all(any(marker in line for line in outputs[mode]) for mode in ('normal', 'hot')
               for marker in ('BLOODFLOWER_', 'SUMMON_FOUR_', 'SCRIPT_DROP_PASS'))
    report.write_text(json.dumps({
        'baseline_sha256': BASE_SHA, 'sha256': build['sha256'], 'bytes': len(data),
        'modules': len(new), 'prototypes': sum(len(mod.protos) for mod in new.values()),
        'calls_flagged_before': initial_gaps, 'calls_flagged_after': final_gaps,
        'build_modules': build['modules'], 'native_cases': outputs,
    }, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--runtime', type=Path, required=True)
    parser.add_argument('--build-report', type=Path, default=HERE / 'build_v406.json')
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    verify(args.resource, args.runtime, args.build_report, args.report)
