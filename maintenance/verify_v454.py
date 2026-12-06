"""Exercise the real native pickup bridge with a restricted movement script."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v139 import OPS, ad
from patch_v454 import BASE, BASE_SHA, HERE, HERO_MOVE, NEW, OLD, OUTPUT, PICKUP_BRIDGE, edit_runtime
from register_gaps_v406 import Flow, captures
from resource_tools import decode
from test_v375 import embedded
from verify_v433 import runtime_and_core
from verify_v450 import CASES as BUTTON_CASES
from verify_v451 import CASES as DROP_CASES
from verify_v453 import UI


PICKUP = r"""
local factory=load_bc(version..'_api')
assert(debug.setupvalue(factory,2,game))
G.拾取掉落物=assert(factory().拾取掉落物)
local quest=setmetatable({}, {__index=function(_,key)
 if key~='Sys' and key~='__gm_auto_pickup_on_v299' then return E[key] end
end})
quest._G=quest
assert(quest.Sys==nil)
local move=setfenv(assert(loadfile(version..'_move.ljbc')),quest)
local map_pickup=load_bc('map_pickup')
debug.setupvalue(map_pickup,1,map)
E.Q_地图.拾取掉落物=map_pickup
U.窗口相关.地图坐标=noop
U.窗口相关.对话窗口=noop
fx.名称显示方式=1
local setmode=game.__gm_set_auto_pickup_mode_v300
local function walked(o)
 move(o.格子.x,o.格子.y,2)
end

setmode(5,true)
local gear_on_ground=spawn(10000,5)
if version=='old' then
 local ok,err=pcall(walked,gear_on_ground)
 assert(not ok and err:find("attempt to index global 'Sys'",1,true),tostring(err))
 print('PASS reproduced v1.453 client error with no Sys in movement callbacks')
 return
end
for i=1,15 do walked(gear_on_ground) end
assert(not gear_on_ground.已经消失 and bags==0)
frame(11999)
assert(not gear_on_ground.已经消失)
frame(12000)
assert(gear_on_ground.已经消失 and bags==0)
bank(625,125)

setmode(4,true)
local meat=spawn(15000,nil,{名称='狼肉',显示名='狼肉',分类='道具',子类='消耗品',
                           价格=380,数量=1,叠加=0,颜色值=-1,附加={品质=8}})
E.Ae冻集.屏幕焦点=false
walked(meat)
assert(not meat.已经消失)
frame(17000)
assert(meat.已经消失 and bags==0)
bank(815,315)
print('PASS captured native system state from the actual bridge factory; orange gear and yellow meat sold')

local direct=spawn(18000,3)
assert(G.拾取掉落物(direct.格子.x,direct.格子.y,1) and direct.已经消失 and bags==1)
setmode(0,true)
local disabled=spawn(19000,3)
walked(disabled)
assert(disabled.已经消失 and bags==2)
U.版本选择='前尘忆梦'
setmode(5,true)
local other=spawn(20000,3)
walked(other)
assert(not other.已经消失 and bags==2 and exit_count()==0)
print('PASS ordinary bridge callers, disabled mode and the other story')
"""


def verify(resource, runtime, report):
    before, old_outer, old_modules, old_source = embedded(BASE, OLD.decode())
    data, outer, modules, source = embedded(resource, NEW.decode())
    assert sha256(before).hexdigest() == BASE_SHA and before[-10:] == data[-10:]
    assert runtime_and_core(source) == runtime_and_core(edit_runtime(old_source))
    assert [i for i in range(outer.protos[0].nkgc) if outer.protos[0].gc(i) != old_outer.protos[0].gc(i)] == [12, 14]
    for mid, changed in ((12, [HERO_MOVE]), (14, [PICKUP_BRIDGE, 460])):
        old, new = old_modules[mid], modules[mid]
        assert [a.idx for a, b in zip(old.protos, new.protos, strict=True) if a.bc != b.bc] == changed
        owners = captures(new)
        for i in changed:
            p = new.protos[i]
            flow = Flow(p, owners[i])
            assert not list(flow.gaps(flow.missing())) and not list(flow.gaps(flow.missing(recorder=False)))
            assert not flow.live_jump_repairs(flow.live(), [])
            assert all(0 <= t < len(p.bc) for edges in flow.edges for t, _, _ in edges)
    move = modules[12].protos[HERO_MOVE]
    assert all(move.gc(w >> 16) != b'Sys' for w in move.bc if OPS[w & 255] == 'GGET')
    assert b'local WAL_INTERVAL_MS=3000' in source

    db, sys = modules[12], modules[14]
    db_trees, sys_trees = trees(db), trees(sys)
    other = decode(data, (24, 76))[1]
    ground, mapdb = other[76], other[24]
    ground_trees = trees(ground)
    payload = {
        'old.res': before, 'new.res': data, 'old.lua': old_source, 'new.lua': source,
        'old_move.ljbc': standalone(old_modules[12], trees(old_modules[12]), HERO_MOVE),
        'new_move.ljbc': standalone(db, db_trees, HERO_MOVE),
        'old_api.ljbc': standalone(old_modules[14], trees(old_modules[14]), 302),
        'new_api.ljbc': standalone(sys, sys_trees, 302),
        'map_pickup.ljbc': standalone(mapdb, trees(mapdb), 29),
        'drop.ljbc': standalone(sys, sys_trees, 446),
        'ctor.ljbc': standalone(ground, ground_trees, 1),
        'land.ljbc': standalone(ground, ground_trees, 5, {134: ad('RET0', 0, 1)}),
        'pick.ljbc': standalone(ground, ground_trees, 2),
        'wallet.ljbc': standalone(db, db_trees, 194),
        'accounting.ljbc': standalone(db, db_trees, 290),
    }
    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('function() return exits end\nend', 'function() return exits end,E\nend')
    sales = (HERE / 'sales_regression_v420.lua').read_text(encoding='utf-8').split('-- Run the native wallet', 1)[0]
    sales = sales.replace("boot('new')", 'boot(version)').replace('args[1]==1', '(args[1]==1 or args[1]==2)')
    drop = DROP_CASES.split('local bot=', 1)[0]
    drop = drop.replace('spawn(at,rank)', 'spawn(at,rank,override)').replace("local it=gear('匕首',rank,250)",
        "local it=override or gear('匕首',rank,250)\n if not override then")
    drop = drop.replace(' E.Ae冻集.掉落模式=0\n', ' end\n E.Ae冻集.掉落模式=0\n')
    button = 'local color,label,tip,notice,button' + BUTTON_CASES.split('local color,label,tip,notice,button', 1)[1]
    button = button.split('game.__gm_set_auto_pickup_mode_v300(2,true)\nbutton.Main()', 1)[0]
    script = boot + '\nlocal function check(version)\n' + sales + drop + PICKUP + '\nend\n'
    script += "check('old')\ncheck('new')\ndo\nlocal version='new'\n" + sales + button + UI + '\nend\n'
    results = {}
    with TemporaryDirectory(prefix='guimeng-pickup-v454-') as folder:
        work = Path(folder)
        for name, content in payload.items():
            (work / name).write_bytes(content)
        for mode, init in (('normal', ''), ('hot', "require('jit.opt').start('hotloop=1','hotexit=1')\n")):
            (work / 'verify.lua').write_bytes((init + script).encode('gbk'))
            result = run([str(runtime), 'verify.lua'], cwd=work, capture_output=True, timeout=40)
            output = (result.stdout + result.stderr).decode('gbk', 'replace').strip()
            print(output)
            assert result.returncode == 0 and output.count('PASS ') == 4, (mode, output)
            results[mode] = output
    report.write_text(json.dumps({
        'version': 'v1.454', 'base': 'v1.453', 'bytes': len(data), 'sha256': sha256(data).hexdigest(),
        'all_passed': True, 'windows_x86_luajit_2_0': results, 'client_retest': False,
    }, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--runtime', type=Path, required=True)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--report', type=Path, default=HERE.parent / 'docs/reports/validation_v454.json')
    args = parser.parse_args()
    verify(args.resource, args.runtime.resolve(), args.report)
