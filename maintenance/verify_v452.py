"""Reproduce the native movement pickup and retest nearby monster respawns."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v139 import ad, jump
from patch_v452 import BASE, BASE_SHA, HERE, HERO_MOVE, NEW, OLD, OUTPUT, edit_runtime
from register_gaps_v406 import Flow, captures
from resource_tools import decode
from test_v375 import embedded
from verify_v433 import runtime_and_core
from verify_v444 import CASES as BOT_CASES
from verify_v446 import COMPARE
from verify_v451 import CASES as DROP_CASES


PICKUP = r"""
local move=load_bc(version..'_hero_move')
local map_pickup=load_bc('map_pickup')
debug.setupvalue(map_pickup,1,map)
E.Q_地图.拾取掉落物=map_pickup
G.拾取掉落物=load_bc('pickup_bridge')
local coords,closed=0,0
U.窗口相关.地图坐标=function(x,y) assert(x==last.格子.x and y==last.格子.y);coords=coords+1 end
U.窗口相关.对话窗口=function(action) assert(action=='退出');closed=closed+1 end
fx.名称显示方式=1
U.胚子考虑=function() return {隐身术=0} end
G.取随机数=function(_,hi) return hi end
local setmode=game.__gm_set_auto_pickup_mode_v300
local function walked()
 move(last.格子.x,last.格子.y,2)
end

E.Ae冻集.屏幕焦点=false
setmode(4,true)
local a=spawn(10000,3)
epoch=10500
walked()
if version=='old' then
 assert(a.已经消失 and bags==1 and #lines==1 and lines[1]:find('source=native_or_grant',1,true))
 assert(coords==1 and closed==1)
 bank(500,0)
 print('PASS reproduced v1.451 native movement pickup while yellow and unfocused')
 return
end
assert(not a.已经消失 and bags==0 and coords==1 and closed==1)
frame(11999)
assert(not a.已经消失)
frame(12000)
assert(a.已经消失 and bags==0)
bank(625,125)
walked()
bank(625,125)

local four=spawn(15000,4)
walked()
assert(not four.已经消失)
frame(17000)
assert(four.已经消失 and bags==0)
bank(750,250)
local five=spawn(18000,5)
walked()
assert(not five.已经消失)
frame(20000)
assert(five.已经消失 and bags==1)
bank(750,250)

for _,mode in ipairs({2,1,3}) do
 setmode(mode,true)
 local at=epoch+1000
 local d=spawn(at,3)
 local bags_before=bags
 walked()
 assert(not d.已经消失 and bags==bags_before)
 frame(at+2000)
 assert(d.已经消失 and bags==bags_before+(mode==2 and 0 or 1))
end
bank(875,375)
print('PASS movement defers to the active mode and original landing deadline')

setmode(4,true)
local protected=spawn(32000,3)
protected.物品.禁止出售=true
walked()
local before_protected=bags
frame(34000)
assert(protected.已经消失 and bags==before_protected+1)
local manual=spawn(36000,3)
E.Ae冻集.屏幕焦点=true
alt=true
frame(36001)
alt=false
assert(manual.已经消失 and bags==before_protected+2)
setmode(0,true)
local disabled=spawn(38000,3)
walked()
assert(disabled.已经消失 and bags==before_protected+3)
U.版本选择='前尘忆梦'
setmode(4,true)
local before_coords,before_closed=coords,closed
walked()
assert(coords==before_coords+1 and closed==before_closed)
assert(exit_count()==0)
bank(875,375)
print('PASS protected equipment, Alt, disabled mode and other story')
"""


BOT = r"""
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

local function respawning(x,y,boss)
 local target=mob(x,y,boss)
 target.出生中=true
 return target
end

local f=scene('old')
local far,near=mob(20,20),respawning(11,11)
f.S.屏幕事件组={far,near}
assert(f.ab.set_mode(1,true)==1 and f.ab.tick(1000) and f.st.target==far and #f.paths==1)
print('PASS reproduced v1.451 leaving a nearby respawning monster')

local update
f,update=scene('new')
far,near=mob(20,20),respawning(11,11)
f.S.屏幕事件组={far}
assert(f.ab.set_mode(1,true)==1 and f.ab.tick(1000) and f.st.target==far and #f.paths==1)
for i=1,5 do update(f.h) end
local x=f.h.地图坐标.x
f.S.屏幕事件组={far,near}
assert(f.ab.tick(1100) and not f.h.自动寻路 and f.st.near_spawn==near)
assert(f.h.地图坐标.x==x and f.hits()==0 and f.h.抵达目标点==false)
for i=1,50 do update(f.h) end
assert(f.h.抵达目标点 and f.h.地图格子.x==12)
near.出生中=false
assert(f.ab.tick(1600) and f.st.target==near and f.h.攻击目标==near and f.hits()==1)
assert(#f.paths==1)
print('PASS new close spawn stops distant route after the current stride and gets the next attack')

f=scene('new')
far,near=mob(20,20),respawning(11,11)
f.S.屏幕事件组={far,near}
assert(f.ab.set_mode(1,true)==1 and f.ab.tick(1000) and #f.paths==0)
assert(f.ab.tick(2100) and #f.paths==0)
assert(f.ab.tick(2200) and #f.paths==1 and f.st.target==far)
f.ab.stop(nil,true)
assert(f.st.near_spawn==nil)

f=scene('new')
far,near=mob(14,14,true),respawning(11,11)
f.S.屏幕事件组={far,near}
assert(f.ab.set_mode(2,true)==2 and f.ab.tick(1000) and f.st.target==far)

f=scene('new')
local enemy=mob(11,11)
near=respawning(10,10)
f.S.屏幕事件组={enemy,near}
assert(f.ab.set_mode(1,true)==1)
f.st.blacklist[enemy]=13000
assert(f.ab.tick(1000) and f.st.target==enemy and f.hits()==1)

f=scene('new')
local boss=mob(11,11,true)
f.S.屏幕事件组={boss}
assert(f.ab.set_mode(2,true)==2 and f.ab.tick(1000) and f.st.target==boss)
boss.属性.hp=0
f.h.地图格子={x=20,y=20}
f.h.地图坐标={x=2000,y=2000}
f.h.抵达目标点=false
near=respawning(22,22)
f.S.屏幕事件组={boss,near}
assert(f.ab.tick(1100) and f.st.guard.x==11 and not f.st.near_spawn)
print('PASS bounded wait, Boss priority and guard, and adjacent previously blocked enemy')
"""


def verify(resource, runtime, report):
    before, old_outer, old_modules, old_source = embedded(BASE, OLD.decode())
    data, outer, modules, source = embedded(resource, NEW.decode())
    assert sha256(before).hexdigest() == BASE_SHA and before[-10:] == data[-10:]
    assert runtime_and_core(source) == runtime_and_core(edit_runtime(old_source))
    assert [index for index in range(outer.protos[0].nkgc)
            if outer.protos[0].gc(index) != old_outer.protos[0].gc(index)] == [12, 14]
    old_db, db, sys = old_modules[12], modules[12], modules[14]
    assert [a.idx for a, b in zip(old_db.protos, db.protos, strict=True) if a.bc != b.bc] == [HERO_MOVE]
    assert all(a.bc == b.bc for a, b in zip(old_modules[14].protos, sys.protos, strict=True))
    patched_move = db.protos[HERO_MOVE]
    flow = Flow(patched_move, captures(db)[HERO_MOVE])
    assert not list(flow.gaps(flow.missing())) and not list(flow.gaps(flow.missing(recorder=False)))
    assert not flow.live_jump_repairs(flow.live(), [])
    assert all(0 <= target < len(patched_move.bc) for edges in flow.edges for target, _, _ in edges)
    assert b'local WAL_INTERVAL_MS=3000' in source

    extra = decode(data, (24, 26, 76))[1]
    ground, mapdb, player = extra[76], extra[24], extra[26]
    db_trees, sys_trees, ground_trees = trees(db), trees(sys), trees(ground)
    player_trees = trees(player)
    payload = {
        'old.res': before, 'new.res': data, 'old.lua': old_source, 'new.lua': source,
        'old_move.ljbc': standalone(player, player_trees, 34),
        'old_hero_move.ljbc': standalone(old_db, trees(old_db), HERO_MOVE),
        'new_hero_move.ljbc': standalone(db, db_trees, HERO_MOVE),
        'map_pickup.ljbc': standalone(mapdb, trees(mapdb), 29),
        'pickup_bridge.ljbc': standalone(sys, sys_trees, 112),
        'drop.ljbc': standalone(sys, sys_trees, 446),
        'ctor.ljbc': standalone(ground, ground_trees, 1),
        'land.ljbc': standalone(ground, ground_trees, 5, {134: ad('RET0', 0, 1)}),
        'pick.ljbc': standalone(ground, ground_trees, 2),
        'wallet.ljbc': standalone(db, db_trees, 194),
        'accounting.ljbc': standalone(db, db_trees, 290),
        'sys_get.ljbc': standalone(sys, sys_trees, 460),
        'manual.ljbc': standalone(player, player_trees, 26, {0: jump(0, 319, 2), 331: ad('RET0', 0, 1)}),
    }
    for name, idx in {'stop': 71, 'find': 32, 'walk': 33, 'attack': 28, 'movement': 25,
                      'move_to': 31, 'start_move': 36, 'arrive': 24}.items():
        payload[name + '.ljbc'] = standalone(player, player_trees, idx)
    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('function() return exits end\nend', 'function() return exits end,E\nend')
    sales = (HERE / 'sales_regression_v420.lua').read_text(encoding='utf-8').split('-- Run the native wallet', 1)[0]
    sales = sales.replace("boot('new')", 'boot(version)')
    sales = sales.replace('args[1]==1', '(args[1]==1 or args[1]==2)')
    pickup = '\nlocal function test_pickup(version)\n' + sales + DROP_CASES.split('local bot=', 1)[0]
    pickup += PICKUP + "\nend\ntest_pickup('old')\ntest_pickup('new')\n"
    bot = BOT_CASES.split("\nlocal f=fixture('old')", 1)[0] + COMPARE.split('\nlocal function measure', 1)[0] + BOT
    results = {}
    with TemporaryDirectory(prefix='guimeng-pickup-bot-v452-') as folder:
        work = Path(folder)
        for name, content in payload.items():
            (work / name).write_bytes(content)
        for mode in ('normal', 'hot'):
            source_text = f'local mode={mode!r}\n' + boot + pickup + bot
            if mode == 'hot':
                source_text = "require('jit.opt').start('hotloop=1','hotexit=1')\n" + source_text
            (work / 'verify.lua').write_bytes(source_text.encode('gbk'))
            result = run([str(runtime), 'verify.lua'], cwd=work, capture_output=True, timeout=40)
            output = (result.stdout + result.stderr).decode('gbk', 'replace').strip()
            print(output)
            assert result.returncode == 0 and output.count('PASS ') == 6, (mode, output)
            results[mode] = output
    report.write_text(json.dumps({
        'version': 'v1.452', 'base': 'v1.451', 'bytes': len(data), 'sha256': sha256(data).hexdigest(),
        'all_passed': True, 'client_reproduction': 'v1.451 diagnostic log, database.lua:152771',
        'windows_x86_luajit_2_0': results, 'client_retest': False,
    }, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--runtime', type=Path, required=True)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--report', type=Path, default=HERE.parent / 'docs/reports/validation_v452.json')
    args = parser.parse_args()
    verify(args.resource, args.runtime.resolve(), args.report)
