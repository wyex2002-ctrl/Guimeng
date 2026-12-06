"""Reproduce both button clicks through the stock event death handler."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from ljdis import OPS
from native_test_utils import standalone, trees
from patch_v139 import ad, jump
from patch_v448 import BASE, BASE_SHA, HERE, NEW, OLD, OUTPUT, edit_runtime
from resource_tools import decode
from test_v375 import embedded
from verify_v433 import runtime_and_core
from verify_v444 import CASES
from verify_v446 import COMPARE
from verify_v447 import CHECKS


BOSS_CASES = r"""
local function encounter(version)
 local f=scene(version)
 local S,E,h=f.S,f.E,f.h
 h.id,h.所属阵营=0,'友方'
 local death=setfenv(assert(loadfile('death.ljbc')),E)
 E.__gm_oil_drop_v242=function() end
 E.Ae冻集.死亡掉宝延迟,E.Ae冻集.死亡消失间隔=1,2
 E.类_事件={死亡=death}
 assert(S.__gm_install_boss_cycle_v347() and E.类_事件.死亡~=death)
 S.get=setfenv(assert(loadfile('sys_get.ljbc')),E)
 assert(debug.setupvalue(S.get,1,S))
 local function create(x,y,boss,spawn)
  local obj=mob(x,y,boss)
  obj.原始格子=spawn
  obj.主人id,obj.宠物配置,obj.BUFF组=-1,{},{}
  obj.刷新间隔=45
  obj.事件回调=function(_,event)
   assert(event=='死亡')
   obj.已经消失=true
  end
  obj.播放音效=function() end
  obj.改变动作_=function(self,action) self.当前状态=action end
  obj.场景剔除=function() end
  return obj
 end
 local target=create(11,11,true,{x=11,y=10})
 local far=create(32,32,false)
 S.屏幕事件组={target,far,{id=42,所属阵营='友方'}}
 local function kill(obj,id,drop_attributes)
  E.类_事件.死亡(obj,id,false,false)
  assert(obj.属性.hp==0 and obj.已经消失)
  if drop_attributes then obj.属性,obj.地图格子,obj.原始格子=nil,nil,nil end
  S.屏幕事件组={far}
  h.当前状态=0
 end
 return f,target,far,kill,create
end

local f,boss,far,kill=encounter('old')
assert(f.ab.cycle_mode()==1 and f.ab.tick(1000) and f.hits()==1)
f.time(1050);kill(boss,0,true)
f.time(1100);assert(f.ab.cycle_mode()==2 and f.ab.tick(1100))
assert(not f.st.guard and f.st.target==far,'v1.447 rounds the map after a kill between the two clicks')

f,boss,far,kill=encounter('old')
boss.属性.附加.BOSS=0
assert(f.ab.cycle_mode()==1 and f.ab.cycle_mode()==2 and f.ab.tick(1000))
assert(not f.st.boss_target,'v1.447 misclassifies the native zero marker')
f.time(1050);kill(boss,0,false)
assert(f.ab.tick(1100) and not f.st.guard and f.st.target==far)

f,boss,far,kill=encounter('new')
boss.属性.附加.BOSS=0
assert(f.ab.cycle_mode()==1 and f.ab.tick(1000) and f.hits()==1)
f.time(1050);kill(boss,0,true)
f.time(1100);assert(f.ab.cycle_mode()==2 and f.ab.tick(1100))
assert(f.st.guard.x==11 and f.st.guard.y==10 and not f.st.target and #f.paths==0)
assert(f.ab.tick(1200) and f.st.mode==2 and not f.h.自动寻路)

f,boss,far,kill=encounter('new')
boss.属性.附加.BOSS=0
assert(f.ab.cycle_mode()==1 and f.ab.cycle_mode()==2)
f.time(1050);kill(boss,42,true) -- Mercenary kill before the first Boss-mode tick.
assert(f.ab.tick(1100) and f.st.guard.x==11 and f.st.guard.y==10 and not f.st.target)

f,boss,far,kill=encounter('new')
assert(f.ab.cycle_mode()==1 and f.ab.tick(1000) and f.ab.cycle_mode()==2 and f.ab.tick(1100))
assert(f.st.boss_target==boss and not f.st.guard)
boss.原始格子.x=30
f.time(1150);kill(boss,0,true)
assert(f.ab.tick(1200) and f.st.guard.x==11 and #f.paths==0)
local replacement=mob(14,13,true)
f.S.屏幕事件组={far,replacement,mob(40,40,true)}
assert(f.ab.tick(1300) and f.st.target==replacement and f.st.guard.x==11)

f,boss,far,kill=encounter('new')
boss.原始格子=nil
assert(f.ab.cycle_mode()==1 and f.ab.cycle_mode()==2)
f.time(1050);kill(boss,0,true)
assert(f.ab.tick(1100) and f.st.guard.x==11 and f.st.guard.y==11)

f,boss,far,kill=encounter('new')
assert(f.ab.cycle_mode()==1)
f.time(1300);kill(boss,0,false)
f.time(6400);assert(f.ab.cycle_mode()==2 and f.ab.tick(6400) and not f.st.guard)

f,boss,far,kill=encounter('new')
assert(f.ab.cycle_mode()==1)
f.time(1200);kill(boss,0,false)
f.E.Q_地图.__gm_range_state={}
f.time(1300);assert(f.ab.cycle_mode()==2 and f.ab.tick(1300) and not f.st.guard)

f,boss,far,kill=encounter('new')
assert(f.ab.cycle_mode()==1 and f.ab.cycle_mode()==2)
f.time(1050);kill(boss,-1,false)
assert(f.ab.tick(1100) and not f.st.guard and f.st.target==far)
assert(f.ab.cycle_mode()==0 and not f.st.guard)

f,boss,far,kill=encounter('new')
boss.属性.名称='赤龙魔王'
f.U.地图名称='赤龙城'
assert(f.ab.cycle_mode()==1 and f.ab.cycle_mode()==2)
f.time(1100);kill(boss,0,false)
assert(f.ab.tick(1200) and f.st.guard.x==11)
assert(f.S.__gm_boss_cycle_state_v347.triggers==1 and f.S.__gm_boss_cycle_state_v347.due_ms==46100)
print('AUTOBATTLE_V448_PASS',mode,'normal-to-Boss handoff, native death, allied kill, spawn fallback, map and time limits, Red Dragon timer')
"""


def template_boss_markers(proto):
    registers = {}
    markers = {}
    for word in proto.bc:
        op, slot, value = OPS[word & 255], (word >> 8) & 255, word >> 16
        if op == 'KSTR':
            registers[slot] = proto.gc(value).decode('gbk')
        elif op == 'CALL':
            name, encoded = registers.get(1), registers.get(2, '')
            if name and encoded.startswith('4BD5'):
                encoded = encoded[:-33] if encoded.endswith('*') else encoded
                config = bytes(c ^ 0x10 for c in bytes.fromhex(encoded)).decode('gbk')
                extra = next((line for line in config.splitlines() if line.startswith('附加=')), '')
                for field in extra.removeprefix('附加=').split('ぃ'):
                    if field.startswith('BOSSぅ'):
                        markers[name] = field.split('ぅ', 1)[1]
    return markers


def verify(resource, runtime, report):
    original, before, old_modules, old_source = embedded(BASE, OLD.decode())
    data, after, new_modules, new_source = embedded(resource, NEW.decode())
    assert sha256(original).hexdigest() == BASE_SHA and data[-10:] == original[-10:]
    assert runtime_and_core(new_source) == runtime_and_core(edit_runtime(old_source))
    assert [i for i in range(before.protos[0].nkgc)
            if before.protos[0].gc(i) != after.protos[0].gc(i)] == [12, 14]
    for mid in (12, 14):
        assert all(i.bc == j.bc and i.frame == j.frame for i, j in
                   zip(old_modules[mid].protos, new_modules[mid].protos, strict=True))
    markers = template_boss_markers(new_modules[12].protos[6488])
    assert len(markers)>=50 and set(markers.values())=={'0'}
    assert {'半兽勇士', '白野猪', '赤龙魔王'} <= markers.keys() and '鸡' not in markers
    _, modules = decode(data, (22, 26))
    player, event = modules[26], modules[22]
    subtrees = trees(player)
    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('function() return exits end\nend', 'function() return exits end,E\nend')
    fixture = CASES.split("\nlocal f=fixture('old')", 1)[0]
    movement = COMPARE.split('\nlocal function measure', 1)[0]
    scene = CHECKS.split("\nlocal f,update=scene('old')", 1)[0]
    outputs = {}
    with TemporaryDirectory(prefix='guimeng-autobattle-v448-') as directory:
        work = Path(directory)
        payload = {'old.res': original, 'new.res': data, 'old.lua': old_source, 'new.lua': new_source}
        prototypes = {'stop': 71, 'find': 32, 'walk': 33, 'old_move': 34, 'attack': 28, 'movement': 25,
                      'move_to': 31, 'start_move': 36, 'arrive': 24}
        for name, idx in prototypes.items():
            payload[name + '.ljbc'] = standalone(player, subtrees, idx)
        payload['manual.ljbc'] = standalone(player, subtrees, 26, {0: jump(0, 319, 2), 331: ad('RET0', 0, 1)})
        payload['death.ljbc'] = standalone(event, trees(event), 64)
        system = new_modules[14]
        payload['sys_get.ljbc'] = standalone(system, trees(system), 460)
        for name, contents in payload.items():
            (work / name).write_bytes(contents)
        for mode in ('normal', 'hot'):
            script = f'local mode={mode!r}\n' + boot + fixture + movement + scene + BOSS_CASES
            (work / 'verify.lua').write_bytes(script.encode('gbk'))
            result = run([str(runtime), 'verify.lua'], cwd=work, capture_output=True, timeout=40)
            output = (result.stdout + result.stderr).decode('gbk', 'replace').strip()
            print(output)
            assert result.returncode == 0 and 'AUTOBATTLE_V448_PASS' in output, (mode, output)
            outputs[mode] = output
    report.write_text(json.dumps({'version': 'v1.448', 'base': 'v1.447', 'bytes': len(data),
                                  'sha256': sha256(data).hexdigest(), 'database_bytecode_changed': False,
                                  'isolated_windows_x86_luajit_2_0': outputs, 'all_passed': True,
                                  'native_boss_templates_with_zero_marker': len(markers)},
                                 ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--runtime', type=Path, required=True)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--report', type=Path, default=HERE.parent / 'docs/reports/validation_v448.json')
    args = parser.parse_args()
    verify(args.resource, args.runtime.resolve(), args.report)
