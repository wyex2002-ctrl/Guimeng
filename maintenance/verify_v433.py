"""Exercise the restored roll and the mercenary practice chain on LuaJIT 2.0."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import re
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v139 import ad, jump
from patch_v372 import transform_core
from patch_v424 import jump_changes
from patch_v433 import BASE, BASE_SHA, HERE, NEW, OLD, OUTPUT, edit_runtime
from register_gaps_v406 import Flow, captures
from resource_tools import decode
from test_v375 import embedded


CASES = r"""
if mode=='hot' then require('jit.opt').start('hotloop=1','hotexit=1') end
local function fixture(label)
 local S,role,_,_,_,_,exits,E=boot(label,'fallback')
 local U=E.Ux雌
 local function noop() end
 local function attributes(attrs) return setmetatable(attrs,{__index=function() return 0 end}) end
 local merc={id=17,等级=30,HP=100,可视=true,附加={},所属阵营='友方',
   属性=attributes({hp=100,maxhp=100,躲避=20,敏捷几率=20,成长='刺客'})}
 local attacker={id=77,HP=100,附加={},所属阵营='敌方',属性=attributes({准确几率=20,命中=20,
   最小破坏=80,最大破坏=80,攻火元素=20,附加={}})}
 local skill={显示名='物理',冷却时间=1}
 local practice={0,0,3}
 role.技能={}
 role.佣兵={技能={垂柳舞=practice}}
 U.佣兵对象=merc
 U.胚子考虑=function() return {行会选中={}} end
 U.大堵塞就=function() return {垂柳舞={{修炼等级=1},{修炼等级=1},{修炼等级=1}}} end
 U.托管显示.飘字=noop
 E.物品格子18={}
 E.物品格子400={}
 E.L常量={颜色_黄=0}
 E.是否为调试版=function() return false end
 E.__gm_inventory_transaction_v363=S.__gm_inventory_transaction_v363
 assert(S.__gm_check_skill_cast_v363())

 local trace={}
 local roll,gain=51,1
 E.Gly独.取出技能信息=function() return skill end
 E.Gly独.事件对象=function(id) if id==merc.id then return merc end end
 E.Gly独.取随机数=function(a,b)
  assert(a==1)
  if b==20 then return 2 end
  if b==2 then return gain end
  assert(b==100)
  trace[#trace+1]='roll'
  return roll
 end
 local function load(filename,env,upvalue)
  local f=setfenv(assert(loadfile(filename..'.ljbc')),env)
  if upvalue then assert(debug.setupvalue(f,1,upvalue)) end
  return f
 end
 load('hit_mode',E)(S,E)
 assert(E.__gm_hit_factor_v260(attacker,merc.id)==1)
 assert(E.__gm_hit_factor_v260(merc,attacker)==2.5)
 local api=setmetatable({Ux雌=U,Gly独=E.Gly独,L常量=E.L常量,物品格子18=E.物品格子18,
   物品格子400=E.物品格子400,是否为调试版=E.是否为调试版,math=math,table=table,
   __gm_inventory_transaction_v363=E.__gm_inventory_transaction_v363,
   __gm_luck_attack_v244=function(_,maximum) return maximum end,
   __gm_luck_defense_v244=function() return 0,0 end,
   __gm_hit_factor_v260=E.__gm_hit_factor_v260}, {__index=function() return nil end})
 api.__gm_element_v392=function(op,...)
  trace[#trace+1]=op
  return S.__gm_element_v392(op,...)
 end
 U.窗口相关={佣兵修炼=load('train',api,{佣兵刷新=noop})}
 local harmed=load('harmed',api,merc)
 local scripted=load(label..'_monster',api,{对象=attacker})
 E.Sys={get=function() return nil end}
 E.引擎.取随机整数=function(_,a,b) return E.Gly独.取随机数(a,b) end
 local native=load('damage',E)
 local struck=load('struck',E)
 merc.事件回调=function(_,event,params) assert(event=='受伤');harmed(unpack(params,1,6)) end
 local result
 merc.被击中=function(target,source,damage,crit,element,flag)
  result={damage,flag}
  if flag==-1 then struck(target,source,damage,crit,element,flag) end
 end
 attacker.事件回调=function(_,event,args)
  assert(event=='发生伤害')
  return true,scripted(args[1],args[2],args[3])
 end
 attacker.__gm_guard_ignore_v224=function() return false end
 local function attack(value,fire,award)
  roll,gain=value,award or 1
  attacker.属性.附加=fire and {攻击元素='攻火元素',防御元素='防火元素'} or {}
  trace={}
  native(attacker,merc,'怪物测试攻击',1,nil,false,false,false)
  assert(result and exits()==0)
  return result[1],result[2],table.concat(trace,',')
 end
 local function absolute()
  roll=100
  for _,case in ipairs({{'absolute_monster',11,22,24},{'absolute_hero',9,14,15}}) do
   local f=load(case[1],E)
   local regs={attacker,merc}
   regs[case[2]]={绝对命中=0}
   regs[case[3]]={命中=20}
   regs[case[4]]={躲避=20}
   trace={}
   assert(f(unpack(regs,1,55))[2]==-1 and #trace==1)
   regs[case[2]].绝对命中=1
   trace={}
   assert(f(unpack(regs,1,55))==attacker and #trace==0)
  end
 end
 return attack,practice,U,absolute
end

local old,old_practice,old_U=fixture('old')
local new,practice,U,absolute=fixture('new')
local damage,flag,trace=old(51,false)
assert(damage>0 and flag==0 and trace:match('^in,') and old_practice[2]==0)
damage,flag,trace=new(51,false)
assert(damage==-1 and flag==-1 and trace=='roll' and practice[1]==0 and practice[2]==1)
damage,flag,trace=new(50,true)
assert(damage==100 and flag==0 and trace:match('^roll,in,') and practice[2]==1)
assert(old(50,true)==damage)
assert(new(50,false)==80)
damage,flag,trace=new(51,true,2)
assert(damage==-1 and flag==-1 and trace=='roll' and practice[1]==1 and practice[2]==0)
for n=1,200 do
 local roll=n%100+1
 local missed=roll>50
 local actual,flag,steps=new(roll,n%2==0)
 assert((flag==-1)==missed and (actual==-1)==missed)
 assert(missed and steps=='roll' or not missed and steps:match('^roll,in,'))
end
assert(practice[1]==3 and practice[2]==0)

old_U.版本选择='前尘忆梦'
U.版本选择='前尘忆梦'
for _,number in ipairs({50,51}) do
 local a,b,old_trace=old(number,true)
 local c,d,new_trace=new(number,true)
 assert(a==c and b==d and (b==-1)==(number==51))
 assert(old_trace:match('^in,roll') and new_trace:match('^roll'))
end
absolute()
print('HIT_PASS',mode,'monster roll, element damage, both stories, absolute hit and Willow Dance practice')
"""


def runtime_and_core(runtime):
    block, = re.finditer(rb"(?m)^  local _p=table\.concat\(\{\n((?:   \[\[[0-9A-F]+\]\],\n)+)  \}\)\n", runtime)
    packed = bytes.fromhex(b''.join(re.findall(rb'\[\[([0-9A-F]+)\]\]', block[1])).decode('ascii'))
    core = re.sub(rb"(?m)^\s*local (?:GAME_PATCH_VER|database_from_end|database_length|database_tag)=.*$",
                  b'', transform_core(packed))
    return runtime[:block.start(1)] + runtime[block.end(1):], core


def verify(resource, runtime, report):
    original, before, old_modules, old_source = embedded(BASE, OLD.decode())
    data, after, new_modules, new_source = embedded(resource, NEW.decode())
    assert sha256(original).hexdigest() == BASE_SHA and data[-10:] == original[-10:]
    assert runtime_and_core(new_source) == runtime_and_core(edit_runtime(old_source))
    assert [i for i in range(before.protos[0].nkgc)
            if before.protos[0].gc(i) != after.protos[0].gc(i)] == [12, 14]
    candidate, original_db = new_modules[12], old_modules[12]
    masks = captures(candidate)
    updated = []
    for old, new in zip(original_db.protos, candidate.protos, strict=True):
        if old.bc == new.bc:
            continue
        assert all(key in old.kgc for key in (b'__gm_element_v392', b'in', b'__gm_hit_factor_v260'))
        assert (old.frame, old.uv, old.kgc, old.nbc) == (new.frame, new.uv, new.kgc, new.nbc)
        flow = Flow(new, masks[new.idx])
        assert not list(flow.gaps(flow.missing())) and not list(flow.gaps(flow.missing(recorder=False)))
        assert not any(jump_changes(flow))
        updated.append(new.idx)
    assert len(updated) == 247

    _, engine = decode(data, (22, 26))
    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('function() return exits end\nend', 'function() return exits end,E\nend')
    outputs = {}
    with TemporaryDirectory(prefix='guimeng-hit-v433-') as directory:
        work = Path(directory)
        files = {'old.res': original, 'new.res': data, 'old.lua': old_source, 'new.lua': new_source}
        for db, jobs in ((original_db, {'old_monster': 10334}),
                         (candidate, {'new_monster': 10334, 'train': 271, 'harmed': 18043}),
                         (new_modules[14], {'hit_mode': 420}),
                         (engine[22], {'damage': 44, 'struck': 56})):
            subtrees = trees(db)
            for name, index in jobs.items():
                files[name + '.ljbc'] = standalone(db, subtrees, index)
        for mid, idx, start, end, name in ((22, 44, 600, 636, 'absolute_monster'),
                                           (26, 29, 487, 524, 'absolute_hero')):
            db = engine[mid]
            proto = db.protos[idx]
            files[name + '.ljbc'] = standalone(db, trees(db), idx,
                {0: jump(0, start, proto.frame), end: ad('RET1', 0, 2)}, proto.frame)
        for name, contents in files.items():
            (work / name).write_bytes(contents)
        for mode in ('normal', 'hot'):
            script = f'local mode={mode!r}\n' + boot + '\n' + CASES
            (work / 'verify.lua').write_bytes(script.encode('gbk'))
            result = run([str(runtime), 'verify.lua'], cwd=work, capture_output=True, timeout=40)
            output = (result.stdout + result.stderr).decode('gbk', 'replace').strip()
            print(output)
            assert result.returncode == 0 and 'HIT_PASS' in output, (mode, output)
            outputs[mode] = output
    report.write_text(json.dumps({'version': 'v1.433', 'base': 'v1.432', 'bytes': len(data),
                                  'sha256': sha256(data).hexdigest(), 'updated_callbacks': updated,
                                  'affected_modules': [12, 14], 'register_scan': 'passed',
                                  'isolated_windows_x86_luajit_2_0': outputs},
                                 ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--runtime', type=Path, required=True)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--report', type=Path, default=HERE.parent / 'docs/reports/validation_v433.json')
    args = parser.parse_args()
    verify(args.resource, args.runtime.resolve(), args.report)
