"""Exercise landing deadlines, native pickup hooks and batched blue-mode credits."""

from argparse import ArgumentParser
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v139 import ad, jump
from patch_v410 import BASE, HERE, OUTPUT
from resource_tools import decode
from test_v375 import embedded


CASES = r'''
local now,alt=0,false
env.Ae冻集={屏幕焦点=true}
env.L常量={键_ALT=18}
env.引擎.取运行时间=function() return now/1000 end
env.引擎.取按键按下=function(_,key) return alt and key==18 end
env.dt=0.017
local function frame(ms)
 now=ms
 game.__gm_pickup_frame_v299(U,G)
end
local function load_in(file) return setfenv(assert(loadfile(file..'.ljbc')),env) end
local land,instant=load_in('native_land'),load_in('native_instant')
local function item(x,y,affixes)
 local o=place(x,y,affixes)
 o.物理信息={当前位置={y=-2},y方向速度=0,x方向速度=1,重力加速度=0,旋转度=0,旋转值=0}
 o.物品落点={y=0}
 o.特效动画={播放=function() end}
 o.落地=false
 o.掉落时间=0
 return o
end
local function finish(o,ms)
 now=ms
 o.物理信息.当前位置.y=0
 land(o,0)
 assert(o.__gm_landing_seen_v410)
end
local function drop_instant(o,ms)
 now=ms
 o.弹出效果=false
 instant(o,nil,nil,nil,nil,nil)
 assert(o.__gm_landing_seen_v410 and o.物理信息.当前位置.y==o.物品落点.y)
end

hero.地图格子={x=12,y=12}
game.__gm_set_auto_pickup_mode_v300(3,true)
frame(0)
local scans=game.__gm_autopickup_stats_v299
local idle=scans.prechecks
for ms=16,1000,16 do frame(ms) end
assert(scans.prechecks==idle)

local a,b,outside=item(1,1),item(23,23),item(24,12)
land(a,0)
assert(not a.__gm_landing_seen_v410)
frame(1500)
assert(not a.已经消失 and not b.已经消失)
finish(a,1500)
drop_instant(b,1500)
drop_instant(outside,1500)
land(a,0)
frame(3499)
assert(not a.已经消失 and not b.已经消失)
frame(3500)
assert(a.已经消失 and b.已经消失 and not outside.已经消失)
assert(scans.full_runs==1)

local first,second=item(12,12),item(12,13)
finish(first,3510)
finish(second,3750)
frame(5510)
assert(first.已经消失 and not second.已经消失)
frame(5749)
assert(not second.已经消失)
frame(5750)
assert(second.已经消失 and scans.full_runs==3)

local manual=item(23,1)
alt=true
frame(5751)
alt=false
assert(manual.已经消失 and sold==0)
hero.地图格子.x=13
frame(5860)
assert(outside.已经消失)

space=0
local full=item(12,12)
finish(full,5900)
frame(7900)
assert(not full.已经消失)
space=1
frame(8400)
assert(full.已经消失)

local paused=item(12,12)
finish(paused,8410)
env.Ae冻集.游戏暂停=true
frame(10410)
assert(not paused.已经消失)
env.Ae冻集.游戏暂停=false
frame(10510)
assert(paused.已经消失)

game.__gm_set_auto_pickup_mode_v300(2,true)
frame(10520)
local pay_count,approved=0,0
env.FXru胃啪.金币=100
env.Sys.run=function(action,id) assert(action=='fun' and id==1); approved=approved+1; return true,false end
U.窗口相关.界面切换=function(pay,_,mark)
 assert(mark=='__gm_alt_sale_v283' and pay==10)
 pay_count=pay_count+1
 env.FXru胃啪.金币=env.FXru胃啪.金币+pay
end
local sale1,sale2,protected=item(12,12,3),item(12,13),item(12,14,4)
for _,o in ipairs({sale1,sale2,protected}) do finish(o,10530) end
frame(12529)
assert(pay_count==0 and not sale1.已经消失)
frame(12530)
assert(pay_count==1 and approved==2 and env.FXru胃啪.金币==110)
assert(sale1.已经消失 and sale2.已经消失 and protected.已经消失)

game.__gm_set_auto_pickup_mode_v300(1,true)
frame(12531)
local green=item(12,12)
finish(green,12540)
U.窗口相关.界面切换=function(pay) assert(pay==5); env.FXru胃啪.金币=env.FXru胃啪.金币+pay end
frame(14540)
assert(green.已经消失 and env.FXru胃啪.金币==115)

local stale=item(12,12)
finish(stale,14541)
local other_map={地图格子列数=25,地图格子行数=25,地面物品组={},到逻辑格子=map.到逻辑格子}
env.Q_地图={__gm_range_state=other_map}
frame(17000)
assert(not stale.已经消失)

U.版本选择='前尘忆梦'
env.Q_地图={__gm_range_state=map}
map.地面物品组={}
hero.地图格子={x=12,y=12}
local old_in,old_out=item(17,12,4),item(18,12,4)
alt=true
frame(17001)
assert(old_in.已经消失 and not old_out.已经消失)
print('PASS native instant/animated landing, two-second deadlines, idle gate, movement, pause, full bag, Alt and all three pickup modes')
'''


def verify(candidate, runtime):
    _, old_outer, _, _ = embedded(BASE, '1.409')
    data, outer, _, source = embedded(candidate, '1.410')
    assert [i for i in range(outer.protos[0].nkgc)
            if outer.protos[0].gc(i) != old_outer.protos[0].gc(i)] == [12, 14, 76]
    assert b'local WAL_INTERVAL_MS=3000' in source
    assert b'local CHECK_INTERVAL_MS=2700' not in source
    ground = decode(data, (76,))[1][76]
    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('function() return exits end', 'function() return exits end,E')
    fixture = (HERE / 'pickup_regression_v384.lua').read_text(encoding='utf-8-sig')
    fixture = "\nlocal game,_,_,_,_,_,_,env=boot('new')\nlocal U,G=env.Ux雌,env.Gly独\n" + fixture[
        fixture.index('local box='):fixture.index('hero.地图格子={x=10,y=10}')]
    with TemporaryDirectory(prefix='guimeng-v410-') as directory:
        path = Path(directory)
        (path / 'new.res').write_bytes(data)
        (path / 'new.lua').write_bytes(source)
        tree = trees(ground)
        (path / 'native_land.ljbc').write_bytes(standalone(ground, tree, 5, {134: ad('RET0', 0, 1)}))
        (path / 'native_instant.ljbc').write_bytes(standalone(ground, tree, 1, {
            0: jump(0, 363, 6), 376: ad('RET0', 0, 1),
        }))
        for hot in ('', "require('jit.opt').start('hotloop=1','hotexit=1')\n"):
            (path / 'verify.lua').write_bytes((hot + boot + fixture + CASES).encode('gbk'))
            run([str(runtime.resolve()), 'verify.lua'], cwd=path, check=True, timeout=40)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--runtime', type=Path, required=True)
    args = parser.parse_args()
    verify(args.resource, args.runtime)
