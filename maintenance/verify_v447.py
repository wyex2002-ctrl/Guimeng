"""Exercise native running, attack handoff, target changes and inventory UI."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v139 import ad, jump
from patch_v447 import BASE, BASE_SHA, HERE, NEW, OLD, OUTPUT, edit_runtime
from resource_tools import decode
from test_v375 import embedded
from verify_v433 import runtime_and_core
from verify_v444 import CASES
from verify_v446 import COMPARE


CHECKS = r"""
local function scene(version)
 local f,update=setup(version,200,13)
 local h,E=f.h,f.E
 E.Q_地图.坐标到逻辑格子=function(x,y) return x/100,y/100 end
 E.Q_地图.置格子信息=function() end
 E.Q_地图.取位置触发事件=function() end
 E.Q_提示框={可视=false}
 E.Ae冻集.逻辑暂停=0
 E.Ae冻集.遮罩信息={启动=false,触发=false}
 E.引擎.取按键事件=function() return false end
 h.剧情表={}
 h.立即到目标=setfenv(assert(loadfile('arrive.ljbc')),E)
 return f,update
end

local f,update=scene('old')
local enemy=mob(18,18)
f.S.屏幕事件组={enemy}
assert(f.ab.set_mode(1,true)==1 and f.ab.tick(1000))
for i=1,5 do update(f.h) end
local x=f.h.地图坐标.x
enemy.地图格子={x=11,y=11}
assert(f.ab.tick(1100))
assert(f.h.地图坐标.x-x>70 and f.hits()==1,'v1.446 repro should snap onto the next tile')

f,update=scene('new')
enemy=mob(18,18)
f.S.屏幕事件组={enemy}
assert(f.ab.set_mode(1,true)==1 and f.ab.tick(1000))
assert(f.h.当前状态==2 and f.h.目标格子.x==12 and f.h.自动寻路[1].x==12)
for i=1,5 do update(f.h) end
x=f.h.地图坐标.x
enemy.地图格子={x=13,y=13}
local new_close=mob(11,11)
f.S.屏幕事件组={enemy,new_close}
assert(f.ab.tick(1100) and f.st.target==new_close and f.hits()==0)
assert(f.h.地图坐标.x==x and not f.h.抵达目标点 and not f.h.自动寻路)
local steps=0
while not f.h.抵达目标点 and steps<90 do
 local before=f.h.地图坐标.x
 update(f.h)
 assert(f.h.地图坐标.x-before<=260/60+0.0001 and f.h.地图坐标.x>=before)
 steps=steps+1
end
assert(steps>35 and f.h.地图坐标.x==1200 and f.h.当前状态==0)
assert(f.ab.tick(2500) and f.h.攻击目标 and f.hits()==1)

f,update=scene('new')
local near,far=mob(13,13),mob(18,18)
f.S.屏幕事件组={far}
assert(f.ab.set_mode(1,true)==1 and f.ab.tick(1000))
local orig=f.h.移动_寻路
assert(f.ab.tick(1100) and #f.paths==1 and f.h.移动_寻路==orig)
for i=1,48 do update(f.h) end
assert(f.h.地图格子.x==12 and f.h.目标格子.x==14 and #f.paths==1)
f.S.屏幕事件组={far,near}
assert(f.ab.tick(1800) and f.st.target==near)
assert(f.hits()==0 and f.h.目标格子.x==14)
for i=1,48 do update(f.h) end
assert(f.h.地图格子.x==14 and f.ab.tick(2600) and f.h.攻击目标==near and f.hits()==1)

f,update=scene('new')
f.S.屏幕事件组={mob(18,18)}
assert(f.ab.set_mode(1,true)==1 and f.ab.tick(1000))
for i=1,5 do update(f.h) end
x=f.h.地图坐标.x
f.ab.stop('关闭',true)
assert(not f.h.自动寻路 and not f.h.攻击目标 and f.h.地图坐标.x==x)
for i=1,50 do update(f.h) end
assert(f.h.地图格子.x==12 and f.h.当前状态==0 and f.hits()==0)

f=scene('new')
enemy=mob(18,18)
f.S.屏幕事件组={enemy}
assert(f.ab.set_mode(1,true)==1 and f.ab.tick(1000) and f.ab.hook_hero_input())
local path=f.h.自动寻路
f.E.Ae冻集.UI焦点=true
f.time(1100);f.key(1);f.h:输入控制();f.key(nil)
assert(f.st.mode==1 and not f.st.paused and f.h.自动寻路==path)
f.E.Ae冻集.UI焦点=false
f.E.Q_提示框.可视=true
f.time(1200);f.key(1);f.h:输入控制();f.key(nil)
assert(f.ab.tick(1200) and f.st.mode==1 and not f.st.paused and f.h.自动寻路==path)
f.E.Q_提示框.可视=false
f.E.仓库窗口2={可视=true}
assert(f.ab.tick(1300) and f.st.mode==1)
f.time(1400);f.key(1);f.h:输入控制();f.key(nil)
assert(f.st.paused and not f.h.自动寻路)
f.E.商店窗口={可视=true}
assert(not f.ab.tick(1500) and f.st.mode==0)

f=scene('new')
local boss=mob(12,12,true)
enemy=mob(11,11)
f.S.屏幕事件组={enemy,boss}
assert(f.ab.set_mode(2,true)==2 and f.ab.tick(1000) and f.st.target==boss)
boss.属性.hp=0
local far_boss=mob(40,40,true)
f.h.抵达目标点=true
f.h.当前状态=0
f.S.屏幕事件组={enemy,far_boss}
assert(f.ab.tick(1100) and f.st.guard.x==12 and f.st.target==enemy)

f=scene('new')
local portal={标记='地图传送',地图格子={x=16,y=16}}
enemy=mob(18,18)
f.S.屏幕事件组={portal,enemy}
assert(f.ab.set_mode(1,true)==1 and f.ab.tick(1000) and not f.h.自动寻路 and f.st.blacklist[enemy])
print('AUTOBATTLE_V447_PASS',mode,'native two-tile running, smooth handoff, nearest target, inventory and prompt, Boss and portal')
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
    sale = new_modules[14].protos[428].gc(230).decode('gbk')
    assert "local dialog=_G['Q_提示框']" in sale and '确定_回调方法' in sale
    _, modules = decode(data, (26,))
    player = modules[26]
    subtrees = trees(player)
    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('function() return exits end\nend', 'function() return exits end,E\nend')
    fixture = CASES.split("\nlocal f=fixture('old')", 1)[0]
    movement = COMPARE.split('\nlocal function measure', 1)[0]
    outputs = {}
    with TemporaryDirectory(prefix='guimeng-autobattle-v447-') as directory:
        work = Path(directory)
        payload = {'old.res': original, 'new.res': data, 'old.lua': old_source, 'new.lua': new_source}
        prototypes = {'stop': 71, 'find': 32, 'walk': 33, 'old_move': 34, 'attack': 28, 'movement': 25,
                      'move_to': 31, 'start_move': 36, 'arrive': 24}
        for name, idx in prototypes.items():
            payload[name + '.ljbc'] = standalone(player, subtrees, idx)
        payload['manual.ljbc'] = standalone(player, subtrees, 26, {0: jump(0, 319, 2), 331: ad('RET0', 0, 1)})
        system = new_modules[14]
        payload['sys_get.ljbc'] = standalone(system, trees(system), 460)
        for name, contents in payload.items():
            (work / name).write_bytes(contents)
        for mode in ('normal', 'hot'):
            (work / 'verify.lua').write_bytes((f'local mode={mode!r}\n' + boot + fixture + movement + CHECKS).encode('gbk'))
            result = run([str(runtime), 'verify.lua'], cwd=work, capture_output=True, timeout=40)
            output = (result.stdout + result.stderr).decode('gbk', 'replace').strip()
            print(output)
            assert result.returncode == 0 and 'AUTOBATTLE_V447_PASS' in output, (mode, output)
            outputs[mode] = output
    report.write_text(json.dumps({'version': 'v1.447', 'base': 'v1.446', 'bytes': len(data),
                                  'sha256': sha256(data).hexdigest(), 'database_bytecode_changed': False,
                                  'isolated_windows_x86_luajit_2_0': outputs, 'all_passed': True},
                                 ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--runtime', type=Path, required=True)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--report', type=Path, default=HERE.parent / 'docs/reports/validation_v447.json')
    args = parser.parse_args()
    verify(args.resource, args.runtime.resolve(), args.report)
