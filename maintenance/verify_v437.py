"""Verify max-level skill tooltip colors (blue vs orange) and 74-skill lv5 map on LuaJIT 2.0.4."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import re
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v437 import (BASE, BASE_SHA, CAN_LV5_SKILLS, COL_SKILL_BLUE,
                        COL_SKILL_ORANGE, HERE, NEW, OLD, OUTPUT,
                        _can_lv5_lua_table, edit_runtime)
from test_v375 import embedded
from verify_v433 import runtime_and_core


CASES = r"""
if mode=='hot' then require('jit.opt').start('hotloop=1','hotexit=1') end
local S,role,_,_,_,_,exits,E=boot('new','fallback')
local U=E.Ux雌

local skill_defs={
 ['火球术']={{修炼等级=1,需要等级=7,修炼值=100},{修炼等级=2,需要等级=11,修炼值=200},{修炼等级=3,需要等级=16,修炼值=300}},
 ['大火球']={{修炼等级=1,需要等级=19,修炼值=150},{修炼等级=2,需要等级=23,修炼值=250},{修炼等级=3,需要等级=27,修炼值=350},{修炼等级=4,需要等级=35,修炼值=450},{修炼等级=5,需要等级=40,修炼值=550}},
 ['莲月剑法']={{修炼等级=1,需要等级=30,修炼值=150},{修炼等级=2,需要等级=34,修炼值=250},{修炼等级=3,需要等级=38,修炼值=350},{修炼等级=4,需要等级=42,修炼值=450},{修炼等级=5,需要等级=46,修炼值=550}},
 ['治愈术']={{修炼等级=1,需要等级=7,修炼值=100},{修炼等级=2,需要等级=11,修炼值=200},{修炼等级=3,需要等级=16,修炼值=300}},
 ['召唤神兽']={{修炼等级=1,需要等级=35,修炼值=150},{修炼等级=2,需要等级=38,修炼值=250},{修炼等级=3,需要等级=41,修炼值=350}},
 ['吸星大法']={{修炼等级=1,需要等级=10,修炼值=100},{修炼等级=2,需要等级=15,修炼值=200},{修炼等级=3,需要等级=20,修炼值=300}},
 ['采集']={{修炼等级=1,需要等级=1,修炼值=100},{修炼等级=2,需要等级=10,修炼值=200},{修炼等级=3,需要等级=20,修炼值=300}},
 ['主灵融合']={{修炼等级=1,需要等级=25,修炼值=100},{修炼等级=2,需要等级=30,修炼值=200},{修炼等级=3,需要等级=35,修炼值=300}},
 ['垂柳舞']={{修炼等级=1,需要等级=15,修炼值=150},{修炼等级=2,需要等级=20,修炼值=250},{修炼等级=3,需要等级=25,修炼值=350},{修炼等级=4,需要等级=30,修炼值=450},{修炼等级=5,需要等级=35,修炼值=550}},
 ['疾风']={{修炼等级=1,需要等级=22,修炼值=200},{修炼等级=2,需要等级=26,修炼值=300},{修炼等级=3,需要等级=30,修炼值=400},{修炼等级=4,需要等级=35,修炼值=500},{修炼等级=5,需要等级=40,修炼值=600}},
}
U.大堵塞就=function() return skill_defs end
E.技能小标签={标题=''}

local disp_skill=setfenv(assert(loadfile('disp_skill.ljbc')),E)
local fmt_skill=setfenv(assert(loadfile('fmt_skill.ljbc')),E)
U.托管显示=U.托管显示 or {}
U.托管显示.技能=disp_skill
S.格式化技能属性=fmt_skill

assert(S.__gm_sync_skill_tooltip_v436()==true)
assert(type(S.__gm_can_lv5_skill_v437)=='function')
assert(S.__gm_can_lv5_skill_v437('大火球')==true and S.__gm_can_lv5_skill_v437('垂柳舞')==true)
assert(S.__gm_can_lv5_skill_v437('火球术')==false and S.__gm_can_lv5_skill_v437('召唤神兽')==false)

local BLUE='#c(-8204545)'
local ORANGE='#c(-21198)'

local big_fire={显示名='大火球',技能说明='#md属性：火系\n#md消耗魔法：10'}
local lotus={显示名='莲月剑法',技能说明='#md属性：物理\n#md强力剑法。'}
local willow={显示名='垂柳舞',技能说明='#md属性：刺客\n#md提升躲避。'}
local gale={显示名='疾风',技能说明='#md属性：刺客\n#md提升元素躲避。'}

local small_fire={显示名='火球术',技能说明='#md属性：火系\n#md基础火球。'}
local heal={显示名='治愈术',技能说明='#md属性：神圣\n#md基础治疗。'}
local summon_dog={显示名='召唤神兽',技能说明='#md属性：灵魂\n#md基础召唤。'}
local absorb={显示名='吸星大法',技能说明='#md属性：灵魂\n#md吸收。'}
local gather={显示名='采集',技能说明='#md属性：生活\n#md采集材料。'}
local fuse={显示名='主灵融合',技能说明='#md属性：特殊\n#md融合灵体。'}

-- 1. Lv5-capable skills: partial=green, lv3/lv4/canpian maxed=blue, lv5 maxed=orange, nil=red
role.技能={
 ['大火球']={1,2,3},
 ['莲月剑法']={3,0,3},
 ['火球术']={3,0,3},
 ['治愈术']={1,2,3},
 ['召唤神兽']={3,0,3},
 ['吸星大法']={3,0,3},
 ['采集']={3,0,3},
 ['主灵融合']={3,0,3},
}
role.佣兵={技能={['垂柳舞']={3,0,3},['疾风']={5,0,5}}}

assert(string.find(S.格式化技能属性(big_fire),'\n#G当前等级 : 1级  修炼值 : 2/3$',1,false))
assert(string.find(S.格式化技能属性(lotus),'\n'..BLUE..'当前等级 : 3级(满级)  修炼值 : 已满#W',1,true))
assert(string.find(S.格式化技能属性(willow),'\n'..BLUE..'当前等级 : 3级(满级)  修炼值 : 已满#W',1,true))
assert(string.find(S.格式化技能属性(gale),'\n'..ORANGE..'当前等级 : 5级(满级)  修炼值 : 已满#W',1,true))

-- 2. Non-lv5 skills: lv3 maxed=orange, partial=green, unlearned=red
for _,sk in ipairs({small_fire,summon_dog,absorb,gather,fuse}) do
 local out=S.格式化技能属性(sk)
 assert(string.find(out,'\n'..ORANGE..'当前等级 : 3级(满级)  修炼值 : 已满#W',1,true),'expected orange: '..out)
end
assert(string.find(S.格式化技能属性(heal),'\n#G当前等级 : 1级  修炼值 : 2/3$',1,false))
role.技能['火球术']=nil
assert(string.find(S.格式化技能属性(small_fire),'\n#R未习得$',1,false))

-- 3. Live progression for 大火球: nil -> 3(blue) -> 4(blue) -> 5(orange), plus 残篇(blue)
role.技能['大火球']=nil
assert(string.find(S.格式化技能属性(big_fire),'\n#R未习得$',1,false))
role.技能['大火球']={1,0,1}
assert(string.find(S.格式化技能属性(big_fire),'\n'..BLUE..'当前等级 : 1级(残篇)(满级)  修炼值 : 已满#W',1,true))
role.技能['大火球']={3,0,3}
local out3=S.格式化技能属性(big_fire)
assert(string.find(out3,'\n'..BLUE..'当前等级 : 3级(满级)  修炼值 : 已满#W',1,true))
role.技能['大火球']={4,0,4}
assert(string.find(S.格式化技能属性(big_fire),'\n'..BLUE..'当前等级 : 4级(满级)  修炼值 : 已满#W',1,true))
role.技能['大火球']={5,0,5}
local out5=S.格式化技能属性(big_fire)
assert(string.find(out5,'\n'..ORANGE..'当前等级 : 5级(满级)  修炼值 : 已满#W',1,true))

-- 4. Idempotence & side effect preservation
assert(S.__gm_format_skill_tooltip_v436(out3,big_fire)==out3)
assert(S.__gm_format_skill_tooltip_v436(out5,big_fire)==out5)
local r_arg2=S.格式化技能属性(big_fire,true)
assert(type(r_arg2)=='string' and string.find(E.技能小标签.标题,'Level : ',1,true))

-- 5. 200x repeated loop
for i=1,200 do
 local m=i%4
 if m==0 then
  role.技能['大火球']={3,0,3}
  assert(string.find(S.格式化技能属性(big_fire),BLUE,1,true))
 elseif m==1 then
  role.技能['大火球']={5,0,5}
  assert(string.find(S.格式化技能属性(big_fire),ORANGE,1,true))
 elseif m==2 then
  role.技能['火球术']={3,0,3}
  assert(string.find(S.格式化技能属性(small_fire),ORANGE,1,true))
 else
  assert(string.find(S.格式化技能属性(willow),BLUE,1,true))
 end
end
print('SKILL_COLOR_PASS',mode,'blue(lv5-capable<5), orange(non-lv5 & lv5-maxed), 74-skill map, 200x')
"""


def _walk_strings(obj, out):
    if isinstance(obj, bytes):
        try:
            out.append(obj.decode('gbk'))
        except Exception:
            pass
    elif isinstance(obj, (tuple, list)):
        for item in obj:
            _walk_strings(item, out)


def verify(resource, runtime, report):
    snippet = _can_lv5_lua_table() + COL_SKILL_BLUE + COL_SKILL_ORANGE
    for ch in snippet:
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
    assert changed_bc == []
    changed_kgc = [new.idx for old, new in zip(old_modules[12].protos, new_modules[12].protos, strict=True)
                   if old.kgc != new.kgc]
    assert changed_kgc == [76, 22232]
    if 48 in new_modules and 48 in old_modules:
        assert all(old.bc == new.bc for old, new in zip(old_modules[48].protos, new_modules[48].protos, strict=True))

    # Cross-check CAN_LV5_SKILLS against m12/p4111 强化书ぅ4 & 强化书ぅ5
    p4111_strs = []
    _walk_strings(new_modules[12].protos[4111].kgc, p4111_strs)
    lv4, lv5 = set(), set()
    for s in p4111_strs:
        m = re.search(r'强化书ぅ(\d+)ぃ目标ぅ([^ぃ]+)ぃ', s)
        if m:
            if m.group(1) == '4':
                lv4.add(m.group(2))
            elif m.group(1) == '5':
                lv5.add(m.group(2))
    assert lv4 == lv5 == set(CAN_LV5_SKILLS) and len(lv4) == 74

    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('function() return exits end\nend', 'function() return exits end,E\nend')
    outputs = {}
    with TemporaryDirectory(prefix='guimeng-skillcolor-v437-') as directory:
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
            assert result.returncode == 0 and 'SKILL_COLOR_PASS' in output, (mode, output)
            outputs[mode] = output

    report.write_text(json.dumps({
        'version': 'v1.437',
        'base': 'v1.436',
        'bytes': len(data),
        'sha256': sha256(data).hexdigest(),
        'changed_database_prototypes': [],
        'changed_database_kgc_only': [76, 22232],
        'changed_runtime': ['m14/781'],
        'can_lv5_skills_verified_count': len(lv4),
        'register_scan': 'passed',
        'isolated_windows_x86_luajit_2_0': outputs,
    }, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--runtime', type=Path, required=True)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--report', type=Path, default=HERE.parent / 'docs/reports/validation_v437.json')
    args = parser.parse_args()
    verify(args.resource, args.runtime.resolve(), args.report)
