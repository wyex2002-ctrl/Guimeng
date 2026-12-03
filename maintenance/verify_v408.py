"""Check the pickup frame callback at the new distance and time boundaries."""

from argparse import ArgumentParser
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from patch_v408 import BASE, HERE, OUTPUT
from test_v375 import embedded


CASES = """
hero.地图格子={x=10,y=10}
local clock=0
local alt=false
env.Ae冻集={屏幕焦点=true}
env.L常量={键_ALT=18}
env.引擎.取运行时间=function() return clock end
env.引擎.取按键按下=function(_,key) return alt and key==18 end
env.Sys.run=function(action,callback) assert(action=='fun' and callback==1); return true,false end
local function frame(ms)
 clock=ms/1000
 game.__gm_pickup_frame_v299(U,G)
end
game.__gm_set_auto_pickup_mode_v300(3,true)
local outside=place(20,10)
frame(0)
assert(not outside.已经消失 and picked==0)
local corner1,corner2=place(19,19),place(1,1,4)
frame(2699)
assert(not corner1.已经消失 and not corner2.已经消失)
frame(2700)
assert(corner1.已经消失 and corner2.已经消失 and not outside.已经消失)
local next_item=place(10,19)
frame(5399)
assert(not next_item.已经消失)
frame(5400)
assert(next_item.已经消失 and picked==3 and sold==0)

local manual=place(19,1)
alt=true
frame(5401)
alt=false
assert(manual.已经消失 and sold==0)
local after_alt=place(1,19)
frame(8100)
assert(not after_alt.已经消失)
frame(8101)
assert(after_alt.已经消失 and not outside.已经消失)

space=0
local full=place(10,10)
frame(10801)
assert(not full.已经消失 and sold==0)
space=1
game.__gm_set_auto_pickup_mode_v300(1,true)
frame(10802)
assert(full.已经消失 and sold==1)
game.__gm_set_auto_pickup_mode_v300(2,true)
local three,four=place(10,10,3),place(10,10,4)
frame(10803)
assert(three.已经消失 and four.已经消失 and sold==2)

map.地面物品组={}
hero.地图格子={x=0,y=0}
game.__gm_set_auto_pickup_mode_v300(3,true)
local edge,beyond=place(9,9),place(10,0)
frame(10804)
assert(edge.已经消失 and not beyond.已经消失)
hero.地图格子={x=10,y=10}
U.版本选择='前尘忆梦'
map.地面物品组={}
local old_in,old_out=place(15,10),place(16,10)
alt=true
frame(10805)
assert(old_in.已经消失 and not old_out.已经消失)
print('PICKUP_PASS 19x19, 2699/2700 ms, immediate Alt, three modes, full bag and the other story')
"""


def verify(resource, runtime):
    _, before, old, _ = embedded(BASE, '1.407')
    payload, after, modules, source = embedded(resource, '1.408')
    assert [i for i in range(before.protos[0].nkgc)
            if before.protos[0].gc(i) != after.protos[0].gc(i)] == [12, 14]
    for mid, expected in ((12, [76, 22232]), (14, [712, 728, 740, 764, 777, 781])):
        assert [p.idx for p, prior in zip(modules[mid].protos, old[mid].protos, strict=True)
                if p.raw != prior.raw] == expected
    assert b'local WAL_INTERVAL_MS=3000' in source

    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('function() return exits end', 'function() return exits end,E')
    fixture = (HERE / 'pickup_regression_v384.lua').read_text(encoding='utf-8-sig')
    fixture = "\nlocal game,_,_,_,_,_,_,env=boot('new')\nlocal U,G=env.Ux雌,env.Gly独\n" + fixture[
        fixture.index('local box='):fixture.index('hero.地图格子={x=10,y=10}')]
    with TemporaryDirectory(prefix='guimeng-v408-') as directory:
        path = Path(directory)
        (path / 'new.res').write_bytes(payload)
        (path / 'new.lua').write_bytes(source)
        (path / 'verify.lua').write_bytes((boot + fixture + CASES).encode('gbk'))
        run([str(runtime.resolve()), 'verify.lua'], cwd=path, check=True, timeout=30)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--runtime', type=Path, required=True)
    args = parser.parse_args()
    verify(args.resource, args.runtime)
