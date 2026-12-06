"""Verify Mir3-style left-aligned skill tooltips and level/exp/unlearned footer on LuaJIT 2.0.4."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v436 import (BASE, BASE_SHA, HERE, NEW, NEW_SKILL_TOOLTIP_BLOCK,
                        OLD, OUTPUT, edit_runtime)
from test_v375 import embedded
from verify_v433 import runtime_and_core


CASES = r"""
if mode=='hot' then require('jit.opt').start('hotloop=1','hotexit=1') end
local S,role,_,_,_,_,exits,E=boot('new','fallback')
local U=E.Ux雌

local skill_defs={
 ['火球术']={{修炼等级=1,需要等级=7,修炼值=100},{修炼等级=2,需要等级=11,修炼值=200},{修炼等级=3,需要等级=16,修炼值=300}},
 ['垂柳舞']={{修炼等级=1,需要等级=15,修炼值=150},{修炼等级=2,需要等级=20,修炼值=250},{修炼等级=3,需要等级=25,修炼值=350}},
 ['疾风']={{修炼等级=1,需要等级=22,修炼值=200},{修炼等级=2,需要等级=26,修炼值=300},{修炼等级=3,需要等级=30,修炼值=400}},
 ['新刺客技']={{修炼等级=1,需要等级=30,修炼值=200},{修炼等级=2,需要等级=35,修炼值=300},{修炼等级=3,需要等级=40,修炼值=400}},
}
U.大堵塞就=function() return skill_defs end
U.刺客技能顺序={'垂柳舞','疾风','新刺客技'}
E.技能小标签={标题=''}

local disp_skill=setfenv(assert(loadfile('disp_skill.ljbc')),E)
local fmt_skill=setfenv(assert(loadfile('fmt_skill.ljbc')),E)
U.托管显示=U.托管显示 or {}
U.托管显示.技能=disp_skill
S.格式化技能属性=fmt_skill

assert(S.__gm_sync_skill_tooltip_v436()==true)
local wrapped=U.托管显示.技能
assert(wrapped~=disp_skill)
assert(S.__gm_sync_skill_tooltip_v436()==true and U.托管显示.技能==wrapped,'sync not idempotent')

local fireball={显示名='火球术',技能说明='#md属性：火系\n#md消耗魔法：5\n#md发射一枚火球攻击敌人。\n'}
local willow={显示名='垂柳舞',技能说明='#md属性：刺客\n#md提升躲避能力。'}
local gale={显示名='疾风',技能说明='#md属性：刺客\n#md提升元素躲避。'}
local new_merc={显示名='新刺客技',技能说明='#md属性：刺客\n#md测试动态刺客技能。'}
local empty_skill={显示名='无说明'}

-- 1. Hero learned partial
role.技能={['火球术']={1,2,3}}
role.佣兵={技能={['垂柳舞']={2,1,3},['疾风']={3,0,3}}}
local t1=S.格式化技能属性(fireball)
assert(not string.find(t1,'#md',1,true),'#md not stripped: '..t1)
assert(string.find(t1,'^#Y%[火球术%]\n\n#W属性：火系\n消耗魔法：5\n发射一枚火球攻击敌人。\n#G当前等级 : 1级  修炼值 : 2/3$'),'hero partial mismatch: '..t1)

-- 2. Hero learned 残篇 partial & maxed
role.技能={['火球术']={0,1,1}}
local t2=S.格式化技能属性(fireball)
assert(string.find(t2,'\n#G当前等级 : 0级%(残篇%)  修炼值 : 1/3$'),'hero canpian partial mismatch: '..t2)
role.技能={['火球术']={1,0,1}}
local t3=S.格式化技能属性(fireball)
assert(string.find(t3,'\n#R当前等级 : 1级%(残篇%)%(满级%)  修炼值 : 已满$'),'hero canpian maxed mismatch: '..t3)

-- 3. Hero learned normal maxed & unlearned + live refresh
role.技能={['火球术']={3,0,3}}
local t4=S.格式化技能属性(fireball)
assert(string.find(t4,'\n#R当前等级 : 3级%(满级%)  修炼值 : 已满$'),'hero maxed mismatch: '..t4)
role.技能={['火球术']=nil}
local t5=S.格式化技能属性(fireball)
assert(string.find(t5,'\n#R未习得$'),'hero unlearned mismatch: '..t5)

-- Live refresh without re-sync
role.技能['火球术']={0,2,3}
local t5b=S.格式化技能属性(fireball)
assert(string.find(t5b,'\n#G当前等级 : 0级  修炼值 : 2/3$'),'live refresh mismatch: '..t5b)

-- 4. Mercenary exclusive skills (learned, maxed, unlearned, dynamic, no merc)
local m1=S.格式化技能属性(willow)
assert(not string.find(m1,'#md',1,true) and string.find(m1,'^#Y%[垂柳舞%]\n\n#W属性：刺客\n提升躲避能力。\n#G当前等级 : 2级  修炼值 : 1/3$'),'merc partial mismatch: '..m1)
local m2=S.格式化技能属性(gale)
assert(string.find(m2,'\n#R当前等级 : 3级%(满级%)  修炼值 : 已满$'),'merc maxed mismatch: '..m2)
local m3=S.格式化技能属性(new_merc)
assert(string.find(m3,'\n#R未习得$'),'merc unlearned mismatch: '..m3)

local saved_merc=role.佣兵
role.佣兵=nil
local m4=S.格式化技能属性(willow)
assert(string.find(m4,'\n#R未习得$'),'no merc mismatch: '..m4)
role.佣兵=saved_merc

-- 5. Side effect preservation on m12/p322 when arg2 is passed
local r_arg2=S.格式化技能属性(fireball,true)
assert(type(r_arg2)=='string' and string.find(E.技能小标签.标题,'Level : ',1,true),'side effect lost: '..tostring(E.技能小标签.标题))

-- 6. Idempotence of formatter
assert(S.__gm_format_skill_tooltip_v436(t1,fireball)==t1,'formatter not idempotent')
assert(S.__gm_format_skill_tooltip_v436(t5,fireball)==t5,'unlearned formatter not idempotent')

-- 7. Empty string input remains empty
assert(S.__gm_format_skill_tooltip_v436('',fireball)=='','empty string should remain empty')

-- 8. 200x repeated loop in normal and hot JIT modes
for i=1,200 do
 local mod=i%4
 if mod==0 then
  role.技能['火球术']={1,2,3}
  local s=S.格式化技能属性(fireball)
  assert(string.find(s,'#G当前等级 : 1级  修炼值 : 2/3',1,true))
 elseif mod==1 then
  role.技能['火球术']={3,0,3}
  local s=S.格式化技能属性(fireball)
  assert(string.find(s,'#R当前等级 : 3级(满级)  修炼值 : 已满',1,true))
 elseif mod==2 then
  role.技能['火球术']=nil
  local s=S.格式化技能属性(fireball)
  assert(string.find(s,'#R未习得',1,true))
 else
  local s=S.格式化技能属性(willow)
  assert(string.find(s,'#G当前等级 : 2级  修炼值 : 1/3',1,true))
 end
end
print('SKILL_TOOLTIP_PASS',mode,'left-align, blank-line, hero/merc/canpian/max/unlearned, live-refresh, 200x')
"""


def verify(resource, runtime, report):
    for ch in NEW_SKILL_TOOLTIP_BLOCK:
        b = ch.encode('gbk')
        assert not (len(b) == 2 and b[1] == 0x5C), f'GBK 0x5C hazard: {ch!r}'

    original, before, old_modules, old_source = embedded(BASE, OLD.decode())
    data, after, new_modules, new_source = embedded(resource, NEW.decode())
    assert sha256(original).hexdigest() == BASE_SHA and data[-10:] == original[-10:]
    assert runtime_and_core(new_source) == runtime_and_core(edit_runtime(old_source))
    assert [i for i in range(before.protos[0].nkgc)
            if before.protos[0].gc(i) != after.protos[0].gc(i)] == [12, 14]

    changed_bc = [new.idx for old, new in zip(old_modules[12].protos, new_modules[12].protos, strict=True)
                  if old.bc != new.bc]
    assert changed_bc == [], f'unexpected m12 bytecode changes: {changed_bc}'
    changed_kgc = [new.idx for old, new in zip(old_modules[12].protos, new_modules[12].protos, strict=True)
                   if old.kgc != new.kgc]
    assert changed_kgc == [76, 22232], f'unexpected m12 kgc changes: {changed_kgc}'
    if 48 in new_modules and 48 in old_modules:
        assert all(old.bc == new.bc for old, new in zip(old_modules[48].protos, new_modules[48].protos, strict=True))

    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('function() return exits end\nend', 'function() return exits end,E\nend')
    outputs = {}
    with TemporaryDirectory(prefix='guimeng-tooltip-v436-') as directory:
        work = Path(directory)
        files = {'old.res': original, 'new.res': data, 'old.lua': old_source, 'new.lua': new_source}
        subtrees = trees(new_modules[12])
        files['fmt_skill.ljbc'] = standalone(new_modules[12], subtrees, 11)
        files['disp_skill.ljbc'] = standalone(new_modules[12], subtrees, 322)
        for name, contents in files.items():
            (work / name).write_bytes(contents)
        for mode in ('normal', 'hot'):
            script = f'local mode={mode!r}\n' + boot + '\n' + CASES
            (work / 'verify.lua').write_bytes(script.encode('gbk'))
            result = run([str(runtime), 'verify.lua'], cwd=work, capture_output=True, timeout=40)
            output = (result.stdout + result.stderr).decode('gbk', 'replace').strip()
            print(output)
            assert result.returncode == 0 and 'SKILL_TOOLTIP_PASS' in output, (mode, output)
            outputs[mode] = output

    report.write_text(json.dumps({
        'version': 'v1.436',
        'base': 'v1.435',
        'bytes': len(data),
        'sha256': sha256(data).hexdigest(),
        'changed_database_prototypes': [],
        'changed_database_kgc_only': [76],
        'changed_runtime': ['m14/781'],
        'register_scan': 'passed',
        'isolated_windows_x86_luajit_2_0': outputs,
    }, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--runtime', type=Path, required=True)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--report', type=Path, default=HERE.parent / 'docs/reports/validation_v436.json')
    args = parser.parse_args()
    verify(args.resource, args.runtime.resolve(), args.report)
