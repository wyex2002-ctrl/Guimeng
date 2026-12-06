"""Check auto-battle displacement against the native frame mover and start routine."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v139 import ad, jump
from patch_v445 import BASE, BASE_SHA, HERE, NEW, OLD, OUTPUT, edit_runtime
from resource_tools import decode, numbers
from test_v375 import embedded
from verify_v433 import runtime_and_core
from verify_v444 import CASES


MOVEMENT = r"""
local function check(version, stock)
 local f=fixture(version)
 local h,E=f.h,f.E
 local update=setfenv(assert(loadfile('movement.ljbc')),E)
 E.dt=1/60
 E.核心.取两点间距离=function(x,y,a,b) return math.abs(x-a)+math.abs(y-b) end
 E.Q_地图.坐标到逻辑格子=function(x,y) return x/10,y/10 end
 E.Q_地图.置格子信息=function() end
 E.Q_地图.取位置触发事件=function() end
 E.Sys.run=function() end
 E.Ae冻集.屏幕焦点=true
 h.回调脚本={}
 h.属性.移动速度,h.键盘速度比例=1.5,1
 h.地图坐标,h.幻影dt,h.幻影组={x=100,y=100},0,{}
 h.移动到=function(self,_,x,y)
  self.目标坐标={x=x*10,y=y*10}
  self.移动步幅={x=x>self.地图格子.x and 1 or 0,y=0}
  self.当前状态,self.抵达目标点=1,false
 end
 f.S.屏幕事件组={mob(25,10)}
 if stock then
  assert(h:移动_自动寻路(24,10,'跑动',h.属性.移动速度/10*2000,10,nil,false))
 else
  assert(f.ab.set_mode(1,true)==1 and f.ab.tick(1000))
 end
 local speed=h.键盘移动速度
 for frame=1,120 do
  if not stock then f.ab.tick(1000+frame*1000/60) end
  update(h)
 end
 assert(#f.paths==1 and h.自动寻路 and f.exits()==0)
 return speed,h.地图坐标.x-100,h.地图格子.x-10
end

local slow,slow_px,slow_tiles=check('old')
local fixed,fixed_px,fixed_tiles=check('new')
local stock,stock_px,stock_tiles=check('new',true)
assert(slow==6 and fixed==30 and fixed==stock)
assert(slow_tiles==1 and fixed_tiles>=5 and fixed_tiles==stock_tiles)
assert(fixed_px>slow_px*4 and fixed_px==stock_px,table.concat({slow_px,fixed_px,stock_px},','))
print('MOVEMENT_V445_PASS',mode,slow,fixed,stock,slow_tiles,fixed_tiles,stock_tiles,slow_px,fixed_px,stock_px)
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
    caller = new_modules[12].protos[201]
    assert numbers(caller)[0][3:5] == [10, 2000] and numbers(player.protos[34])[0] == [10]
    subtrees = trees(player)
    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('function() return exits end\nend', 'function() return exits end,E\nend')
    fixture = CASES.split("\nlocal f=fixture('old')", 1)[0]
    outputs = {}
    with TemporaryDirectory(prefix='guimeng-movement-v445-') as directory:
        work = Path(directory)
        payload = {'old.res': original, 'new.res': data, 'old.lua': old_source, 'new.lua': new_source}
        for name, idx in (('stop', 71), ('find', 32), ('walk', 33), ('old_move', 34), ('attack', 28), ('movement', 25)):
            payload[name + '.ljbc'] = standalone(player, subtrees, idx)
        payload['manual.ljbc'] = standalone(player, subtrees, 26, {0: jump(0, 319, 2), 331: ad('RET0', 0, 1)})
        system = new_modules[14]
        payload['sys_get.ljbc'] = standalone(system, trees(system), 460)
        for name, contents in payload.items():
            (work / name).write_bytes(contents)
        for mode in ('normal', 'hot'):
            (work / 'verify.lua').write_bytes((f'local mode={mode!r}\n' + boot + fixture + MOVEMENT).encode('gbk'))
            result = run([str(runtime), 'verify.lua'], cwd=work, capture_output=True, timeout=40)
            output = (result.stdout + result.stderr).decode('gbk', 'replace').strip()
            print(output)
            assert result.returncode == 0 and 'MOVEMENT_V445_PASS' in output, (mode, output)
            outputs[mode] = output
    report.write_text(json.dumps({'version': 'v1.445', 'base': 'v1.444', 'bytes': len(data),
                                  'sha256': sha256(data).hexdigest(), 'database_bytecode_changed': False,
                                  'isolated_windows_x86_luajit_2_0': outputs, 'all_passed': True},
                                 ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--runtime', type=Path, required=True)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--report', type=Path, default=HERE.parent / 'docs/reports/validation_v445.json')
    args = parser.parse_args()
    verify(args.resource, args.runtime.resolve(), args.report)
