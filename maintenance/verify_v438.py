"""Verify 84-skill lv5 map (74 books + 10 auto-upgrade) and purple no-'(满级)' 残篇 tooltip on LuaJIT 2.0.4."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import re
from subprocess import run
from tempfile import TemporaryDirectory

from ljdis import dis
from native_test_utils import standalone, trees
from patch_v438 import (AUTO_LV5_SKILLS, BASE, BASE_SHA, CAN_LV5_SKILLS,
                        COL_SKILL_BLUE, COL_SKILL_ORANGE, COL_SKILL_PURPLE,
                        HERE, NEW, OLD, OUTPUT, _auto_lv5_lua_rows,
                        edit_runtime)
from test_v375 import embedded
from verify_v433 import runtime_and_core


CASES = r"""
if mode=='hot' then require('jit.opt').start('hotloop=1','hotexit=1') end
local S,role,_,_,_,_,exits,E=boot('new','fallback')
local U=E.Ux雌

local skill_defs={
 ['火球术']={{修炼等级=1,需要等级=7,修炼值=100},{修炼等级=2,需要等级=11,修炼值=200},{修炼等级=3,需要等级=16,修炼值=300},{修炼等级=4,需要等级=20,修炼值=400},{修炼等级=5,需要等级=25,修炼值=500}},
 ['治愈术']={{修炼等级=1,需要等级=7,修炼值=100},{修炼等级=2,需要等级=11,修炼值=200},{修炼等级=3,需要等级=16,修炼值=300},{修炼等级=4,需要等级=20,修炼值=400},{修炼等级=5,需要等级=25,修炼值=500}},
 ['隐身术']={{修炼等级=1,需要等级=20,修炼值=100},{修炼等级=2,需要等级=25,修炼值=200},{修炼等级=3,需要等级=30,修炼值=300},{修炼等级=4,需要等级=35,修炼值=400},{修炼等级=5,需要等级=40,修炼值=500}},
 ['召唤骷髅']={{修炼等级=1,需要等级=19,修炼值=150},{修炼等级=2,需要等级=23,修炼值=250},{修炼等级=3,需要等级=26,修炼值=350},{修炼等级=4,需要等级=30,修炼值=450},{修炼等级=5,需要等级=35,修炼值=550}},
 ['召唤神兽']={{修炼等级=1,需要等级=35,修炼值=150},{修炼等级=2,需要等级=38,修炼值=250},{修炼等级=3,需要等级=41,修炼值=350},{修炼等级=4,需要等级=45,修炼值=450},{修炼等级=5,需要等级=50,修炼值=550}},
 ['大火球']={{修炼等级=1,需要等级=19,修炼值=150},{修炼等级=2,需要等级=23,修炼值=250},{修炼等级=3,需要等级=27,修炼值=350},{修炼等级=4,需要等级=35,修炼值=450},{修炼等级=5,需要等级=40,修炼值=550}},
 ['吸星大法']={{修炼等级=1,需要等级=10,修炼值=100},{修炼等级=2,需要等级=15,修炼值=200},{修炼等级=3,需要等级=20,修炼值=300}},
 ['采集']={{修炼等级=1,需要等级=1,修炼值=100},{修炼等级=2,需要等级=10,修炼值=200},{修炼等级=3,需要等级=20,修炼值=300}},
 ['防御']={{修炼等级=1,需要等级=10,修炼值=100},{修炼等级=2,需要等级=15,修炼值=200},{修炼等级=3,需要等级=20,修炼值=300}},
 ['灭日龙轰']={{修炼等级=1,需要等级=1,修炼值=100},{修炼等级=2,需要等级=1,修炼值=200},{修炼等级=3,需要等级=1,修炼值=300}},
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
for _,sk in ipairs({'火球术','冰月神掌','霹雳掌','风掌','治愈术','瞬回术','月魂断玉','隐身术','召唤骷髅','召唤神兽'}) do
 assert(S.__gm_can_lv5_skill_v437(sk)==true,'auto lv5 missing: '..sk)
end
for _,sk in ipairs({'吸星大法','云寂术','迷魂大法','泰山压顶','防御','采集','挖矿','灭日龙轰','赤焰星爆','冲虚闪','主灵融合'}) do
 assert(S.__gm_can_lv5_skill_v437(sk)==false,'true lv3 cap marked lv5: '..sk)
end

local BLUE='#c(-8204545)'
local ORANGE='#c(-21198)'
local PURPLE='#c(-3116801)'

local summon_dog={显示名='召唤神兽',技能说明='#md属性：灵魂系\n#md召唤神兽。'}
local summon_skel={显示名='召唤骷髅',技能说明='#md属性：灵魂系\n#md召唤骷髅。'}
local small_fire={显示名='火球术',技能说明='#md属性：火系\n#md基础火球。'}
local heal={显示名='治愈术',技能说明='#md属性：神圣\n#md基础治疗。'}
local stealth={显示名='隐身术',技能说明='#md属性：灵魂系\n#md隐身。'}
local big_fire={显示名='大火球',技能说明='#md属性：火系\n#md大火球。'}
local absorb={显示名='吸星大法',技能说明='#md属性：灵魂\n#md吸收。'}
local gather={显示名='采集',技能说明='#md属性：生活\n#md采集。'}
local defense={显示名='防御',技能说明='#md属性：基础\n#md防御。'}
local combo={显示名='灭日龙轰',技能说明='#md属性：合击\n#md合击。'}
local fuse={显示名='主灵融合',技能说明='#md属性：特殊\n#md融合。'}
local willow={显示名='垂柳舞',技能说明='#md属性：刺客\n#md躲避。'}
local gale={显示名='疾风',技能说明='#md属性：刺客\n#md元素躲避。'}

-- 1. Capped 残篇 (cap < 3, lvl >= cap): purple, NO '(满级)'
role.技能={
 ['召唤神兽']={1,0,1},
 ['大火球']={1,0,1},
 ['吸星大法']={1,0,1},
 ['召唤骷髅']={3,0,3},
 ['火球术']={4,0,4},
 ['治愈术']={5,0,5},
 ['隐身术']={3,0,3},
 ['采集']={3,0,3},
 ['防御']={3,0,3},
 ['灭日龙轰']={3,0,3},
 ['主灵融合']={3,0,3},
}
role.佣兵={技能={['垂柳舞']={3,0,3},['疾风']={5,0,5}}}

for _,sk in ipairs({summon_dog,big_fire,absorb}) do
 local out=S.格式化技能属性(sk)
 assert(string.find(out,'\n'..PURPLE..'当前等级 : 1级(残篇)  修炼值 : 已满#W',1,true),'expected purple no-(满级): '..out)
 assert(not string.find(out,'(满级)',1,true),'should NOT contain (满级): '..out)
 assert(S.__gm_format_skill_tooltip_v436(out,sk)==out,'purple 残篇 not idempotent')
end

-- 2. Uncapped 残篇 (lvl < cap): still green
role.技能['召唤神兽']={0,2,1}
local out_canpian_train=S.格式化技能属性(summon_dog)
assert(string.find(out_canpian_train,'\n#G当前等级 : 0级(残篇)  修炼值 : 2/3',1,true),out_canpian_train)

-- 3. Auto-lv5 skills: 3(blue) -> 4(blue) -> 5(orange)
assert(string.find(S.格式化技能属性(summon_skel),'\n'..BLUE..'当前等级 : 3级(满级)  修炼值 : 已满#W',1,true))
assert(string.find(S.格式化技能属性(small_fire),'\n'..BLUE..'当前等级 : 4级(满级)  修炼值 : 已满#W',1,true))
assert(string.find(S.格式化技能属性(heal),'\n'..ORANGE..'当前等级 : 5级(满级)  修炼值 : 已满#W',1,true))
assert(string.find(S.格式化技能属性(stealth),'\n'..BLUE..'当前等级 : 3级(满级)  修炼值 : 已满#W',1,true))

role.技能['召唤骷髅']={5,0,5}
assert(string.find(S.格式化技能属性(summon_skel),'\n'..ORANGE..'当前等级 : 5级(满级)  修炼值 : 已满#W',1,true))

-- 4. True 3-level-cap skills: orange at lv3
for _,sk in ipairs({gather,defense,combo,fuse}) do
 local out=S.格式化技能属性(sk)
 assert(string.find(out,'\n'..ORANGE..'当前等级 : 3级(满级)  修炼值 : 已满#W',1,true),'expected orange: '..out)
end

-- 5. Mercenary skills & unlearned
assert(string.find(S.格式化技能属性(willow),'\n'..BLUE..'当前等级 : 3级(满级)  修炼值 : 已满#W',1,true))
assert(string.find(S.格式化技能属性(gale),'\n'..ORANGE..'当前等级 : 5级(满级)  修炼值 : 已满#W',1,true))
role.技能['召唤神兽']=nil
assert(string.find(S.格式化技能属性(summon_dog),'\n#R未习得$',1,false))

-- 6. 200x loop
for i=1,200 do
 local m=i%4
 if m==0 then
  role.技能['召唤神兽']={1,0,1}
  local s=S.格式化技能属性(summon_dog)
  assert(string.find(s,PURPLE,1,true) and not string.find(s,'(满级)',1,true))
 elseif m==1 then
  role.技能['召唤骷髅']={3,0,3}
  assert(string.find(S.格式化技能属性(summon_skel),BLUE,1,true))
 elseif m==2 then
  role.技能['召唤骷髅']={5,0,5}
  assert(string.find(S.格式化技能属性(summon_skel),ORANGE,1,true))
 else
  assert(string.find(S.格式化技能属性(gather),ORANGE,1,true))
 end
end
print('SKILL_V438_PASS',mode,'84-skill lv5 map (74 books + 10 auto), purple 残篇 no-(满级), 200x')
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
    snippet = _auto_lv5_lua_rows() + COL_SKILL_BLUE + COL_SKILL_ORANGE + COL_SKILL_PURPLE
    for ch in snippet:
        b = ch.encode('gbk')
        assert not (len(b) == 2 and b[1] == 0x5C), f'GBK 0x5C hazard: {ch!r}'

    original, before, old_modules, old_source = embedded(BASE, OLD.decode())
    data, after, new_modules, new_source = embedded(resource, NEW.decode())
    assert sha256(original).hexdigest() == BASE_SHA and data[-10:] == original[-10:]
    assert runtime_and_core(new_source) == runtime_and_core(edit_runtime(old_source))
    assert [i for i in range(before.protos[0].nkgc)
            if before.protos[0].gc(i) != after.protos[0].gc(i)] == [12, 14]

    assert [new.idx for old, new in zip(old_modules[12].protos, new_modules[12].protos, strict=True)
            if old.bc != new.bc] == []
    assert [new.idx for old, new in zip(old_modules[12].protos, new_modules[12].protos, strict=True)
            if old.kgc != new.kgc] == [76, 22232]
    if 48 in new_modules and 48 in old_modules:
        assert all(old.bc == new.bc for old, new in zip(old_modules[48].protos, new_modules[48].protos, strict=True))

    # Cross-check 74 强化书 skills + 10 自动升级 skills == 84 CAN_LV5_SKILLS
    p4111_strs = []
    _walk_strings(new_modules[12].protos[4111].kgc, p4111_strs)
    lv4, lv5 = set(), set()
    for s in p4111_strs:
        m = re.search(r'强化书ぅ(\d+)ぃ目标ぅ([^ぃ]+)ぃ', s)
        if m:
            (lv4 if m.group(1) == '4' else lv5).add(m.group(2))
    assert lv4 == lv5 and len(lv4) == 74

    auto_set = set()
    in_laishi, has_auto, last_kstr3 = False, False, ''
    for ln in dis(new_modules[12].protos[143]).splitlines():
        if "'来世续缘'" in ln:
            in_laishi = True
        if not in_laishi:
            continue
        if re.search(r'\bTNEW\s+2\b', ln):
            has_auto = False
        if r'\xd7\xd4\xb6\xaf\xc9\xfd\xbc\xb6' in ln:  # '自动升级' in GBK
            has_auto = True
        m_tsets = re.search(r"\bTSETS\s+2\s+1\s+\d+\s+D=\s*\d+\s+'([^']+)'", ln)
        if m_tsets and has_auto:
            auto_set.add(m_tsets.group(1))
            has_auto = False
        m_kstr = re.search(r"\bKSTR\s+3\s+\d+\s+\d+\s+D=\s*\d+\s+'([^']+)'", ln)
        if m_kstr:
            last_kstr3 = m_kstr.group(1)
        if re.search(r'\bTSETV\s+2\s+1\s+3\b', ln) and has_auto:
            auto_set.add(last_kstr3)
            has_auto = False
    assert auto_set == set(AUTO_LV5_SKILLS) and len(auto_set) == 10
    assert lv4.isdisjoint(auto_set) and (lv4 | auto_set) == set(CAN_LV5_SKILLS)

    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('function() return exits end\nend', 'function() return exits end,E\nend')
    outputs = {}
    with TemporaryDirectory(prefix='guimeng-skillv438-') as directory:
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
            assert result.returncode == 0 and 'SKILL_V438_PASS' in output, (mode, output)
            outputs[mode] = output

    report.write_text(json.dumps({
        'version': 'v1.438',
        'base': 'v1.437',
        'bytes': len(data),
        'sha256': sha256(data).hexdigest(),
        'changed_database_prototypes': [],
        'changed_database_kgc_only': [76, 22232],
        'changed_runtime': ['m14/781'],
        'can_lv5_books_count': len(lv4),
        'can_lv5_auto_count': len(auto_set),
        'can_lv5_total_count': len(CAN_LV5_SKILLS),
        'register_scan': 'passed',
        'isolated_windows_x86_luajit_2_0': outputs,
    }, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--runtime', type=Path, required=True)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--report', type=Path, default=HERE.parent / 'docs/reports/validation_v438.json')
    args = parser.parse_args()
    verify(args.resource, args.runtime.resolve(), args.report)
