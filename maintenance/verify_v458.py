"""Exercise the ranged lock using the native player's movement and attack."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import re
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v139 import ad, jump
from patch_v458 import BASE, BASE_SHA, HERE, OLD, NEW, OUTPUT, edit_runtime
from resource_tools import decode
from test_v375 import embedded
from verify_v433 import runtime_and_core
from verify_v444 import CASES
from verify_v446 import COMPARE
from verify_v452 import BOT


def verify(resource, runtime, report):
    before, old_outer, old, prior_source = embedded(BASE, OLD.decode())
    data, outer, new, source = embedded(resource, NEW.decode())
    assert sha256(before).hexdigest() == BASE_SHA and data[-10:] == before[-10:]
    assert runtime_and_core(source) == runtime_and_core(edit_runtime(prior_source))
    assert [i for i in range(outer.protos[0].nkgc)
            if outer.protos[0].gc(i) != old_outer.protos[0].gc(i)] == [12, 14]
    for mid in (12, 14):
        assert all(a.bc == b.bc and a.frame == b.frame for a, b in
                   zip(old[mid].protos, new[mid].protos, strict=True))
    assert b'local WAL_INTERVAL_MS=3000' in source
    skill_table = new[12].protos[6486]
    skill_data = {}
    for name in ('骷髅弓箭手攻击', '掷斧骷髅攻击', '雷电僵尸攻击', '骷髅武士攻击'):
        index = next(i for i in range(skill_table.nkgc) if skill_table.gc(i) == name.encode('gbk'))
        packet = skill_table.gc(index+1).split(b'*', 1)[0][:-32]
        skill = bytes(b ^ 0x10 for b in bytes.fromhex(packet.decode('ascii'))).decode('gbk')
        assert '目标类型=敌方' in skill
        skill_data[name] = int(re.search(r'施法距离=(\d+)', skill)[1])
    assert list(skill_data.values()) == [6, 6, 6, 1]

    player = decode(data, (26,))[1][26]
    ptrees = trees(player)
    system = new[14]
    files = {'old.res': before, 'old.lua': prior_source, 'new.res': data, 'new.lua': source,
             'sys_get.ljbc': standalone(system, trees(system), 460),
             'manual.ljbc': standalone(player, ptrees, 26, {0: jump(0, 319, 2), 331: ad('RET0', 0, 1)})}
    for name, index in {'stop': 71, 'find': 32, 'walk': 33, 'old_move': 34, 'attack': 28,
                        'movement': 25, 'move_to': 31, 'start_move': 36, 'arrive': 24}.items():
        files[name + '.ljbc'] = standalone(player, ptrees, index)
    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('function() return exits end\nend', 'function() return exits end,E\nend')
    fixture = CASES.split("\nlocal f=fixture('old')", 1)[0] + COMPARE.split('\nlocal function measure', 1)[0]
    fixture += BOT.split('\nlocal function respawning', 1)[0]
    fixture += '\nlocal skill_data={' + ','.join(f"[{name!r}]={{施法距离={reach}}}"
                                                for name, reach in skill_data.items()) + '}\n'
    checks = (HERE / 'autobattle_ranged_regression_v458.lua').read_text(encoding='utf-8-sig')
    results = {}
    with TemporaryDirectory(prefix='guimeng-ranged-lock-v458-') as directory:
        work = Path(directory)
        for name, body in files.items():
            (work / name).write_bytes(body)
        for mode in ('normal', 'hot'):
            (work / 'verify.lua').write_bytes((f'local mode={mode!r}\n' + boot + fixture + checks).encode('gbk'))
            process = run([str(runtime), 'verify.lua'], cwd=work, capture_output=True, timeout=40)
            output = (process.stdout + process.stderr).decode('gbk', 'replace').strip()
            print(output, flush=True)
            assert process.returncode == 0 and output.count('PASS ') == 6, mode
            results[mode] = output.splitlines()
    report.write_text(json.dumps({'version': 'v1.458', 'base': 'v1.457', 'bytes':len(data),
                                  'sha256':sha256(data).hexdigest(), 'base_sha256':BASE_SHA,
                                  'windows_x86_luajit_2_0':results, 'checked_skill_ranges':skill_data,
                                  'bytecode_changed':False, 'autosave_interval_ms':3000, 'all_passed':True},
                                 ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--runtime', type=Path, required=True)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--report', type=Path, default=HERE.parent / 'docs/reports/validation_v458.json')
    args = parser.parse_args()
    verify(args.resource, args.runtime.resolve(), args.report)
