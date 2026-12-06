"""Compare auto-battle directly with the player's native left and right movement."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v139 import ad, jump
from patch_v446 import BASE, BASE_SHA, HERE, NEW, OLD, OUTPUT, edit_runtime
from resource_tools import decode
from test_v375 import embedded
from verify_v433 import runtime_and_core
from verify_v444 import CASES


COMPARE = r"""
local function setup(version, running, multiplier)
 local f=fixture(version)
 local h,E=f.h,f.E
 local function native(name) return setfenv(assert(loadfile(name..'.ljbc')),E) end
 h.移动到,h.开始移动=native('move_to'),native('start_move')
 h.宠物挪位置=function() end
 h.左键速度,h.右键速度,h.本次移动速度倍数=running/2,running,multiplier
 h.属性.移动速度=1
 h.主角配置.左键步距,h.主角配置.右键步距=1,2
 h.主角配置.左键动作,h.主角配置.右键动作='移动','跑动'
 h.目标格子,h.地图坐标,h.目标坐标={},{x=1000,y=1000},{}
 h.幻影dt,h.幻影组,h.回调脚本,h.BUFF组=0,{},{},{}
 E.dt=1/60
 E.Ae冻集.屏幕焦点=true
 E.Q_方向={右下=1}
 E.核心.取两点间角度=function() return 0 end
 E.核心.取移动步幅=function() return 1,1 end
 E.核心.取两点间距离=function(x,y,a,b) return math.abs(x-a)+math.abs(y-b) end
 E.Q_地图.八方向是否可移动检测=function() return true end
 E.Q_地图.逻辑格子到坐标=function(x,y) return x*100,y*100 end
 E.Sys.run=function() end
 f.S.屏幕事件组={mob(30,30)}
 return f,native('movement')
end

local function measure(version,running,multiplier,mouse)
 local f,movement=setup(version,running,multiplier)
 local h=f.h
 if mouse then
  assert(h:移动到(mouse,20,20))
  assert(h.目标格子.x==10+mouse)
 else
  assert(f.ab.set_mode(1,true)==1 and f.ab.tick(1000) and h.自动寻路)
  assert(h.目标格子.x==11 and h.键盘动作=='跑动')
 end
 for _=1,6 do movement(h) end
 local velocity=(h.地图坐标.x-1000)*10
 if not mouse and version=='new' then
  local route=h.自动寻路
  h.本次移动速度倍数=multiplier/2
  assert(f.ab.tick(1100) and h.自动寻路==route and #f.paths==1)
  assert(h.键盘移动速度==running*multiplier/20)
  local x=h.地图坐标.x
  for _=1,6 do movement(h) end
  assert(math.abs((h.地图坐标.x-x)*10-velocity/2)<0.0001)
 end
 return velocity
end

local function near(a,b) return math.abs(a-b)<0.0001 end
local left=measure('new',200,13,1)
local right=measure('new',200,13,2)
local old=measure('old',200,13)
local fixed=measure('new',200,13)
assert(near(old,20) and near(left,130) and near(right,260) and near(fixed,right))
assert(near(measure('new',157,1.5),measure('new',157,1.5,2)))
print('MOTION_V446_PASS',mode,old,left,right,fixed)
"""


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
    _, native = decode(data, (26,))
    player = native[26]
    subtrees = trees(player)
    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('function() return exits end\nend', 'function() return exits end,E\nend')
    fixture = CASES.split("\nlocal f=fixture('old')", 1)[0]
    outputs = {}
    with TemporaryDirectory(prefix='guimeng-movement-v446-') as directory:
        work = Path(directory)
        payload = {'old.res': original, 'new.res': data, 'old.lua': old_source, 'new.lua': new_source}
        prototypes = {'stop': 71, 'find': 32, 'walk': 33, 'old_move': 34, 'attack': 28, 'movement': 25,
                      'move_to': 31, 'start_move': 36}
        for name, idx in prototypes.items():
            payload[name + '.ljbc'] = standalone(player, subtrees, idx)
        payload['manual.ljbc'] = standalone(player, subtrees, 26, {0: jump(0, 319, 2), 331: ad('RET0', 0, 1)})
        system = new_modules[14]
        payload['sys_get.ljbc'] = standalone(system, trees(system), 460)
        for name, contents in payload.items():
            (work / name).write_bytes(contents)
        for mode in ('normal', 'hot'):
            (work / 'verify.lua').write_bytes((f'local mode={mode!r}\n' + boot + fixture + COMPARE).encode('gbk'))
            result = run([str(runtime), 'verify.lua'], cwd=work, capture_output=True, timeout=40)
            output = (result.stdout + result.stderr).decode('gbk', 'replace').strip()
            print(output)
            assert result.returncode == 0 and 'MOTION_V446_PASS' in output, (mode, output)
            outputs[mode] = output
    report.write_text(json.dumps({'version': 'v1.446', 'base': 'v1.445', 'bytes': len(data),
                                  'sha256': sha256(data).hexdigest(), 'database_bytecode_changed': False,
                                  'isolated_windows_x86_luajit_2_0': outputs, 'all_passed': True},
                                 ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--runtime', type=Path, required=True)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--report', type=Path, default=HERE.parent / 'docs/reports/validation_v446.json')
    args = parser.parse_args()
    verify(args.resource, args.runtime.resolve(), args.report)
