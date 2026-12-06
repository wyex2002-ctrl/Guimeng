"""Check v1.455 receipts using the shipped Lua and native settlement methods."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v139 import ad
from patch_v455 import BASE, BASE_SHA, HERE, NEW, OUTPUT, edit_runtime
from register_gaps_v406 import Flow, captures
from resource_tools import decode
from test_v375 import embedded
from verify_v433 import runtime_and_core
from verify_v451 import CASES as DROP_CASES


def verify(resource, runtime, report):
    old, old_outer, old_modules, old_source = embedded(BASE, '1.454')
    data, outer, modules, source = embedded(resource, NEW.decode())
    assert sha256(old).hexdigest() == BASE_SHA and old[-10:] == data[-10:]
    assert runtime_and_core(source) == runtime_and_core(edit_runtime(old_source))
    assert [i for i in range(outer.protos[0].nkgc)
            if outer.protos[0].gc(i) != old_outer.protos[0].gc(i)] == [12, 14, 22, 26, 76]
    modules.update(decode(data, (22, 26, 76))[1])
    old_modules.update(decode(old, (22, 26, 76))[1])
    changed = {12: [261], 14: [421, 460], 22: [43], 26: [59], 76: [2]}
    for mid, indices in changed.items():
        m = modules[mid]
        assert [p.idx for p, q in zip(m.protos, old_modules[mid].protos, strict=True) if p.bc != q.bc] == indices
        owners = captures(m)
        for index in indices:
            flow = Flow(m.protos[index], owners[index])
            assert not list(flow.gaps(flow.missing())) and not list(flow.gaps(flow.missing(recorder=False)))
            assert not flow.live_jump_repairs(flow.live(), [])
    assert b'local WAL_INTERVAL_MS=3000' in source

    subtrees = {mid: trees(m) for mid, m in modules.items()}
    def native(mid, index, edits=None):
        return standalone(modules[mid], subtrees[mid], index, edits)

    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('function() return exits end\nend', 'function() return exits end,E\nend')
    sales = (HERE / 'sales_regression_v420.lua').read_text(encoding='utf-8').split('-- Run the native wallet', 1)[0]
    sales = sales.replace('args[1]==1', '(args[1]==1 or args[1]==2)')
    drop = DROP_CASES.split('local bot=', 1)[0]
    drop = drop.replace('spawn(at,rank)', 'spawn(at,rank,override)').replace(
        "local it=gear('匕首',rank,250)", "local it=override or gear('匕首',rank,250)\n if not override then")
    drop = drop.replace(' E.Ae冻集.掉落模式=0\n', ' end\n E.Ae冻集.掉落模式=0\n')
    cases = (HERE / 'autobattle_returns_regression_v455.lua').read_text(encoding='utf-8-sig')
    payload = {'old.res': old, 'new.res': data, 'old.lua': old_source, 'new.lua': source,
               'ctor.ljbc': native(76, 1), 'pick.ljbc': native(76, 2),
               'land.ljbc': native(76, 5, {134: ad('RET0', 0, 1)}), 'drop.ljbc': native(14, 446),
               'public.ljbc': native(14, 460), 'hero_pickup.ljbc': native(12, 6500), 'wallet.ljbc': native(12, 194),
               'accounting.ljbc': native(12, 290), 'xp.ljbc': native(12, 261),
               'hero_xp.ljbc': native(26, 59), 'merc_xp.ljbc': native(22, 43)}
    one_click = modules[14].protos[428].gc(230)
    assert one_click.count(b'\nreturn dispatch') == 1
    payload['manual.lua'] = one_click.replace(b'\nreturn dispatch',
        b'\nreturn function(U,G,w,hero) buttonRequest={window=w,hero=hero}; return tick(U,G,false) end')
    results = {}
    with TemporaryDirectory(prefix='guimeng-returns-v455-') as folder:
        work = Path(folder)
        for name, content in payload.items():
            (work / name).write_bytes(content)
        for mode, prelude in (('normal', ''), ('hot', "require('jit.opt').start('hotloop=1','hotexit=1')\n")):
            (work / 'verify.lua').write_bytes((prelude + boot + sales + drop + cases).encode('gbk'))
            result = run([str(runtime), 'verify.lua'], cwd=work, capture_output=True, timeout=45)
            output = (result.stdout + result.stderr).decode('gbk', 'replace').strip()
            print(output, flush=True)
            assert result.returncode == 0 and output.count('PASS ') == 4, mode
            results[mode] = output
    report.write_text(json.dumps({
        'version': 'v1.455', 'base': 'v1.454', 'bytes': len(data), 'sha256': sha256(data).hexdigest(),
        'all_passed': True, 'windows_x86_luajit_2_0': results, 'client_retest': False,
    }, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--runtime', type=Path, required=True)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--report', type=Path, default=HERE.parent / 'docs/reports/validation_v455.json')
    args = parser.parse_args()
    verify(args.resource, args.runtime.resolve(), args.report)
