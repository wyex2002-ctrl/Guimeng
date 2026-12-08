"""Run the actual v1.473 generation, equipment and hit code under 32-bit LuaJIT."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v139 import OPS, ad, jump
from patch_v471 import SET_CONFIG, SET_END, SET_START
from patch_v473 import BASE, BASE_SHA, HERE, OUTPUT, edit_runtime
from register_gaps_v406 import Flow, captures
from resource_tools import decode
from test_v375 import embedded
from verify_v433 import runtime_and_core


def native_paths(modules, work):
    slices = {
        12: (('forge', 275, 196, 214, 10, 'crit_limit', 199),
             ('replace', 276, 248, 260, 9, 'crit_value', 251),
             ('tooltip_value', 321, 1516, 1528, 10, 'crit_value', 1519),
             ('tooltip_limit', 321, 1532, 1550, 13, 'crit_limit', 1535),
             ('hero_script', 282, 672, 707, 14, 'crit_damage', 687),
             ('merc_script', 18046, 890, 990, 14, 'crit_damage', 938)),
        22: (('native_event', 44, 657, 714, 14, 'crit_native', 673),),
        26: (('native_hero', 29, 538, 598, 17, 'crit_native', 555),),
    }
    for module, jobs in slices.items():
        db = modules[module]
        tree = trees(db)
        for name, index, begin, end, result, action, tag in jobs:
            proto = db.protos[index]
            assert OPS[proto.bc[tag] & 255] == 'KSTR'
            assert proto.gc(proto.bc[tag] >> 16) == action.encode()
            edits = {0: jump(0, begin, proto.frame), end: ad('RET1', result, 2)}
            (work / f'{name}.ljbc').write_bytes(standalone(db, tree, index, edits, proto.frame))
    db = modules[12]
    tree = trees(db)
    for name, index, edits in (
        ('config', 143, {0: jump(0, 1238), 1251: ad('RET1', 2, 2)}),
        ('generator', 196, {}),
        ('enchants', SET_CONFIG, {0: ad('TNEW', 2, 0), 1: jump(1, SET_START, 3),
                                  SET_END: ad('RET1', 2, 2)}),
    ):
        (work / f'{name}.ljbc').write_bytes(standalone(db, tree, index, edits))


def verify(resource, runtime):
    base, old_outer, old_modules, old_runtime = embedded(BASE, '1.472')
    new, outer, modules, source = embedded(resource, '1.473')
    assert sha256(base).hexdigest() == BASE_SHA
    assert runtime_and_core(source) == runtime_and_core(edit_runtime(old_runtime))
    assert [i for i in range(outer.protos[0].nkgc)
            if outer.protos[0].gc(i) != old_outer.protos[0].gc(i)] == [12, 14, 22, 26]
    _, old_native = decode(base, (22, 26))
    _, new_native = decode(new, (22, 26))
    old_modules.update(old_native)
    modules.update(new_native)
    expected = {12: {196, 275, 276, 282, 321, 18046}, 14: set(), 22: {44}, 26: {29}}
    for module, changed in expected.items():
        db = modules[module]
        masks = captures(db)
        assert {after.idx for before, after in zip(old_modules[module].protos, db.protos, strict=True)
                if before.bc != after.bc} == changed
        for index in changed:
            flow = Flow(db.protos[index], masks[index])
            assert not list(flow.gaps(flow.missing()))
            assert not list(flow.gaps(flow.missing(recorder=False)))
    assert old_modules[12].protos[SET_CONFIG].raw == modules[12].protos[SET_CONFIG].raw
    assert old_modules[14].protos[421].raw == modules[14].protos[421].raw

    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('function() return exits end\nend', 'function() return exits end,E\nend')
    cases = (HERE / 'critical_regression_v473.lua').read_text(encoding='utf-8-sig')
    outputs = {}
    with TemporaryDirectory(prefix='guimeng-crit-v473-') as tmp:
        work = Path(tmp)
        (work / 'old.res').write_bytes(base)
        (work / 'new.res').write_bytes(new)
        (work / 'old.lua').write_bytes(old_runtime)
        (work / 'new.lua').write_bytes(source)
        native_paths(modules, work)
        for mode in ('normal', 'hot'):
            suite = f'local mode={mode!r}\nlocal ok,err=xpcall(function()\n' + boot + '\n' + cases
            suite += '\nend,debug.traceback)\nif not ok then error(err,0) end\n'
            (work / 'verify.lua').write_bytes(suite.encode('gbk'))
            result = run([str(runtime.resolve()), 'verify.lua'], cwd=work, capture_output=True, timeout=40)
            output = (result.stdout + result.stderr).decode('utf-8', 'replace').strip()
            print(output)
            assert result.returncode == 0 and 'CRIT_PASS' in output, (mode, output)
            outputs[mode] = output
    return {'version': 'v1.473', 'base': 'v1.472', 'base_sha256': BASE_SHA,
            'sha256': sha256(new).hexdigest(), 'bytes': len(new), 'all_passed': True,
            'scope': 'Laishi, 32-bit LuaJIT 2.0, generation at 16 qualities from 15 to 220, forging/transfer/tooltip slices, scripted and native critical branches, unchanged enchant data',
            'runtime_modes': outputs}


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--runtime', type=Path, required=True)
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    result = verify(args.resource, args.runtime)
    if args.report:
        args.report.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
