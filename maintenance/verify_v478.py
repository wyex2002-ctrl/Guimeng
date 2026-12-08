"""Replay non-finite pierce thresholds from the original monster bytecode."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v139 import ad, jump
from patch_v201 import unpack_config
from patch_v478 import BASE, BASE_SHA, HERE, OUTPUT
from test_v375 import embedded


CASES = r'''
assert(jit.arch=='x86')
if mode=='hot' then require('jit.opt').start('hotloop=1','hotexit=1') end
local path_log='Log/guimeng_combat_latest.txt'
local function eq(a,b) assert(a==b,tostring(a)..' ~= '..tostring(b)) end
local function fixture(label)
 local S,_,_,clock,_,_,exits,E=boot(label,'fallback')
 E.io=io
 local log,tick=S.__gm_combat_log_v474,S.__gm_combat_log_tick_v474
 local monster={id=50039,名称='掷斧骷髅',属性={hp=252}}
 local merc={id=50001,名称='女_刺客',属性={hp=851}}
 E.Ux雌.佣兵对象=merc
 local formula=setfenv(assert(loadfile('pierce.ljbc')),E)
 local function lose_hp(target,source,amount)
  eq(source,monster)
  target.属性.hp=target.属性.hp-amount
 end
 tick()
 local outcomes={}
 for i,v in ipairs({{92,0,0,16},{7,0,0,0},{35,0,0,4},{28,49,58,20},
                    {50,25,25,16},{59,49,55,29},{1,50,-50,10}}) do
  local roll,chance,resist,damage=unpack(v)
  log('start',monster,merc,'掷斧骷髅攻击')
  local flag=formula(unpack({merc.id,[5]={真伤几率=chance},[6]=0,[12]=resist,[22]=roll},1,88))
  local ctx=S.__gm_element_v392('out','hero',nil,merc,{伤害方式='物理'})
  S.__gm_element_v392('calculate',ctx,20,flag==2 and 0 or 5,nil,flag)
  log('apply_hit',lose_hp,'掷斧骷髅攻击',merc,monster,damage,false)
  outcomes[i]=tostring(flag)..':'..tostring(merc.属性.hp)
 end
 clock(2); tick()
 eq(exits(),0)
 return read_file(path_log),table.concat(outcomes,',')
end
local old_text,old_outcomes=fixture('old')
local new_text,new_outcomes=fixture('new')
eq(old_outcomes,new_outcomes)
local function has(text,phrase) assert(text:find(phrase,1,true),phrase..'\n'..text) end
has(old_text,'破防判定阈值=nan  目标破防抵抗=0  掷点判定=触发')
local _,invalid=new_text:gsub('破防判定阈值=NaN  目标破防抵抗=0  掷点判定=阈值无效','')
eq(invalid,3)
has(new_text,'判定说明=破防公式出现0÷0，实际结果见破防字段')
has(new_text,'破防判定阈值=45.794392523364486  目标破防抵抗=58  掷点判定=触发')
has(new_text,'破防判定阈值=50  目标破防抵抗=25  掷点判定=未触发')
has(new_text,'破防判定阈值=47.115384615384613  目标破防抵抗=55  掷点判定=未触发')
has(new_text,'判定说明=破防公式得到非有限阈值，实际结果见破防字段')
print('COMBAT_V478_PASS',mode,'native division, three NaN cases, finite comparisons and unchanged combat results')
'''


def verify(resource, runtime):
    old, old_outer, old_modules, old_code = embedded(BASE, '1.477')
    new, outer, modules, code = embedded(resource, '1.478')
    assert sha256(old).hexdigest() == BASE_SHA
    assert [i for i in range(outer.protos[0].nkgc)
            if outer.protos[0].gc(i) != old_outer.protos[0].gc(i)] == [12, 14]
    for module in (12, 14):
        assert all(a.bc == b.bc for a, b in zip(old_modules[module].protos, modules[module].protos, strict=True))
    database = modules[12]
    names = [k for p in database.protos for k in p.kgc
             if isinstance(k, bytes) and k.startswith('最大破坏,最小破坏,'.encode('gbk'))
             and '真伤几率'.encode('gbk') in k.split(b',')]
    assert len(names) == 1
    slot = names[0].split(b',').index('真伤几率'.encode('gbk'))
    monster = database.protos[6488]
    assert monster.gc(73) == '掷斧骷髅'.encode('gbk')
    values = next(line.split(b'=', 1)[1].split(b',') for line in unpack_config(monster.gc(74)).splitlines()
                  if line.startswith('自定义属性='.encode('gbk')))
    assert values[slot] == b'0'
    battle = database.protos[10334]
    assert battle.bc[545] == ad('ISGE', 21, 22)
    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('function() return exits end\nend', 'function() return exits end,E\nend')
    modes = {}
    with TemporaryDirectory(prefix='guimeng-pierce-v478-') as tmp:
        work = Path(tmp)
        for label, res, runtime_code in (('old', old, old_code), ('new', new, code)):
            (work / f'{label}.res').write_bytes(res)
            (work / f'{label}.lua').write_bytes(runtime_code)
        edits = {0: jump(0, 529, battle.frame), 549: ad('RET1', 5, 2), 560: ad('RET1', 5, 2)}
        (work / 'pierce.ljbc').write_bytes(standalone(database, trees(database), 10334, edits, battle.frame))
        (work / 'Log').mkdir()
        for mode in ('normal', 'hot'):
            suite = f'local mode={mode!r}\nlocal ok,err=xpcall(function()\n' + boot + '\n' + CASES
            suite += '\nend,debug.traceback)\nif not ok then error(err,0) end\n'
            (work / 'verify.lua').write_bytes(suite.encode('gbk'))
            result = run([str(runtime.resolve()), 'verify.lua'], cwd=work, capture_output=True, timeout=30)
            output = (result.stdout + result.stderr).decode('utf-8', 'replace').strip()
            print(output)
            assert not result.returncode and 'COMBAT_V478_PASS' in output, (mode, output)
            modes[mode] = output
    return {'version': 'v1.478', 'base': 'v1.477', 'base_sha256': BASE_SHA, 'sha256': sha256(new).hexdigest(),
            'bytes': len(new), 'all_passed': True, 'runtime_modes': modes}


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--runtime', type=Path, required=True)
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    result = verify(args.resource, args.runtime)
    if args.report:
        args.report.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
