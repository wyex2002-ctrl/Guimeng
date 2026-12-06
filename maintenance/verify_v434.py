"""Verify Gale and Willow Dance practice through the native dodge chain."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v424 import jump_changes
from patch_v434 import BASE, BASE_SHA, HARMED, HERE, NEW, OLD, OUTPUT, edit_runtime
from register_gaps_v406 import Flow, captures
from resource_tools import decode
from test_v375 import embedded
from verify_v433 import CASES as HIT_CASES, runtime_and_core


CASES = r"""
local attack,willow,gale,U,harmed,merc=fixture('new',true,true)
local function check(row,level,xp)
 assert(row[1]==level and row[2]==xp, row[1]..'/'..row[2])
end
assert(attack(51,false)==-1)
check(willow,0,1)
check(gale,0,1)
assert(attack(50,false)==80)
harmed(6,94,100,0,77,'事件')
harmed(6,94,100,1,77,'事件')
check(willow,0,1)
check(gale,0,1)
merc.属性.元素躲避=20
assert(attack(1,true)==80)
check(gale,0,1)
assert(attack(51,true,2)==-1)
check(willow,1,0)
check(gale,1,0)

local dodge_only,_,gale_only=fixture('new',false,true)
assert(dodge_only(51,false)==-1)
check(gale_only,0,1)
local willow_only,only,missing=fixture('new',true,false)
assert(not missing and willow_only(51,false)==-1)
check(only,0,1)
local unlearned,w,g=fixture('new',false,false)
assert(not w and not g and unlearned(51,false)==-1)
local dodge_with_capped_willow,capped_willow,gale_under_cap=fixture('new',true,true,3,0)
assert(dodge_with_capped_willow(51,false)==-1)
check(capped_willow,3,0)
check(gale_under_cap,0,1)

local old,old_willow,old_gale=fixture('old',true,true)
assert(old(51,false)==-1)
check(old_willow,0,1)
check(old_gale,0,0)
U.版本选择='前尘忆梦'
assert(attack(51,false)==-1)
check(willow,1,1)
check(gale,1,0)
assert(attack(1,true)==80)
check(gale,1,1)

for i=1,200 do assert(dodge_only(51,false)==-1) end
check(gale_only,3,0)
print('GALE_PASS',mode,'miss, hit, elemental dodge, skill combinations, caps and both stories')
"""


def replace_once(source, old, new):
    assert source.count(old) == 1, old
    return source.replace(old, new)


def fixture_source():
    fixture = HIT_CASES.split('\nlocal old,old_practice', 1)[0]
    for old, new in (
        ('fixture(label)', 'fixture(label,willow,gale,willow_level,gale_level)'),
        ('local practice={0,0,3}', 'local practice=willow and {willow_level or 0,0,3} or nil\n'
                                 ' local gale_row=gale and {gale_level or 0,0,3} or nil'),
        ('role.佣兵={技能={垂柳舞=practice}}', 'role.佣兵={技能={垂柳舞=practice,疾风=gale_row}}'),
        ('return {垂柳舞={{修炼等级=1},{修炼等级=1},{修炼等级=1}}}',
         'local ranks={{修炼等级=1},{修炼等级=1},{修炼等级=1}}; return {垂柳舞=ranks,疾风=ranks}'),
        ("load('harmed',api,merc)", "load(label..'_harmed',api,merc)"),
        ('return attack,practice,U,absolute', 'return attack,practice,gale_row,U,harmed,merc'),
    ):
        fixture = replace_once(fixture, old, new)
    return fixture


def verify(resource, runtime, report):
    original, before, old_modules, old_source = embedded(BASE, OLD.decode())
    data, after, new_modules, new_source = embedded(resource, NEW.decode())
    assert sha256(original).hexdigest() == BASE_SHA and data[-10:] == original[-10:]
    assert runtime_and_core(new_source) == runtime_and_core(edit_runtime(old_source))
    assert [i for i in range(before.protos[0].nkgc)
            if before.protos[0].gc(i) != after.protos[0].gc(i)] == [12, 14]
    old_db, new_db = old_modules[12], new_modules[12]
    assert [new.idx for old, new in zip(old_db.protos, new_db.protos, strict=True)
            if old.bc != new.bc] == [HARMED]
    flow = Flow(new_db.protos[HARMED], captures(new_db)[HARMED])
    assert not list(flow.gaps(flow.missing())) and not list(flow.gaps(flow.missing(recorder=False)))
    assert not any(jump_changes(flow))

    _, engine = decode(data, (22,))
    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
    boot = replace_once(boot, 'function() return exits end\nend', 'function() return exits end,E\nend')
    outputs = {}
    with TemporaryDirectory(prefix='guimeng-gale-v434-') as directory:
        work = Path(directory)
        files = {'old.res': original, 'new.res': data, 'old.lua': old_source, 'new.lua': new_source}
        for db, jobs in ((old_db, {'old_harmed': HARMED, 'old_monster': 10334}),
                         (new_db, {'new_harmed': HARMED, 'new_monster': 10334, 'train': 271}),
                         (new_modules[14], {'hit_mode': 420}),
                         (engine[22], {'damage': 44, 'struck': 56})):
            subtrees = trees(db)
            for name, index in jobs.items():
                files[name + '.ljbc'] = standalone(db, subtrees, index)
        for name, contents in files.items():
            (work / name).write_bytes(contents)
        fixture = fixture_source()
        for mode in ('normal', 'hot'):
            script = f'local mode={mode!r}\n' + boot + fixture + CASES
            (work / 'verify.lua').write_bytes(script.encode('gbk'))
            result = run([str(runtime), 'verify.lua'], cwd=work, capture_output=True, timeout=40)
            output = (result.stdout + result.stderr).decode('gbk', 'replace').strip()
            print(output)
            assert result.returncode == 0 and 'GALE_PASS' in output, (mode, output)
            outputs[mode] = output
    report.write_text(json.dumps({'version': 'v1.434', 'base': 'v1.433', 'bytes': len(data),
                                  'sha256': sha256(data).hexdigest(), 'updated_callback': 'm12/18043',
                                  'affected_modules': [12, 14], 'register_scan': 'passed',
                                  'isolated_windows_x86_luajit_2_0': outputs},
                                 ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--runtime', type=Path, required=True)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--report', type=Path, default=HERE.parent / 'docs/reports/validation_v434.json')
    args = parser.parse_args()
    verify(args.resource, args.runtime.resolve(), args.report)
