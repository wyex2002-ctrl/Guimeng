"""Verify the pickup mode across database and runtime environments."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v139 import ad
from patch_v453 import ACTIVE, BASE, BASE_SHA, HERE, HERO_MOVE, NEW, OLD, OUTPUT, edit_runtime
from register_gaps_v406 import Flow, captures
from resource_tools import decode
from test_v375 import embedded
from verify_v433 import runtime_and_core
from verify_v450 import CASES as BUTTON_CASES
from verify_v451 import CASES as DROP_CASES


PICKUP = r"""
local native_get=load_bc(version..'_get')
debug.setupvalue(native_get,1,game)
local quest=setmetatable({
 __gm_auto_pickup_on_v299=false,
 Sys={get=native_get},
},{__index=E})
quest._G=quest
local move=setfenv(assert(loadfile(version..'_move.ljbc')),quest)
local map_pickup=load_bc('map_pickup')
debug.setupvalue(map_pickup,1,map)
E.Q_地图.拾取掉落物=map_pickup
G.拾取掉落物=load_bc('pickup_bridge')
U.窗口相关.地图坐标=noop
U.窗口相关.对话窗口=noop
fx.名称显示方式=1
local setmode=game.__gm_set_auto_pickup_mode_v300
local function walked(o)
 move(o.格子.x,o.格子.y,2)
end
local function meat(at,name,price,quality)
 return spawn(at,nil,{名称=name,显示名=name,分类='道具',子类='消耗品',
                     价格=price,数量=1,叠加=0,颜色值=-1,附加={品质=quality}})
end

E.Ae冻集.屏幕焦点=false
setmode(4,true)
local blue=spawn(10000,3)
walked(blue)
if version=='old' then
 assert(blue.已经消失 and bags==1 and #lines==1)
 assert(lines[1]:find('source=native_or_grant',1,true))
 bank(500,0)
 print('PASS v1.452 movement bypass reproduced with a separate script environment')
 return
end
assert(native_get('__gm_auto_pickup_on_v299')==true and not quest.__gm_auto_pickup_on_v299)
assert(not blue.已经消失 and bags==0)
local wolf=meat(10000,'狼肉',380,8)
walked(wolf)
frame(11999)
assert(not blue.已经消失 and not wolf.已经消失)
frame(12000)
assert(blue.已经消失 and wolf.已经消失 and bags==0 and #lines==0)
bank(815,315)
print('PASS native movement uses live yellow mode and waits two seconds for blue gear and quality meat')

setmode(5,true)
local small,large=spawn(15000,5),spawn(15000,6)
local bull=meat(15000,'牛肉',270,2)
local protected=spawn(15000,5)
protected.物品.禁止出售=true
local normal_book=place(book('火球术'),1,14,12)
local rare_book=place(book('六级技能',5,'五级火球术'),1,14,13)
walked(small)
assert(not small.已经消失)
frame(17000)
assert(small.已经消失 and large.已经消失 and bull.已经消失 and protected.已经消失)
assert(normal_book.已经消失 and not normal_book.已入包 and rare_book.已入包)
assert(bags==2 and #lines==1 and lines[1]:find('mode=orange source=auto reason=禁止出售',1,true))
bank(1086,586)

setmode(4,true)
local already=spawn(19000,5)
walked(already)
frame(21000)
assert(already.已经消失 and bags==3)
bank(1086,586)
print('PASS orange sells through five affixes, ordinary books and meat; keeps six and existing protections')

local bot=game.__gm_autobattle_v439
local enemy={属性={hp=10,附加={}},地图格子={x=13,y=12},是否有效=true,所属阵营='敌方'}
game.屏幕事件组={enemy}
hero.当前状态=0
hero.属性.攻击距离=1
hero.抵达目标点=true
hero.开始物理攻击动作=noop
assert(bot.set_mode(1,true)==1)
E.Ae冻集.屏幕焦点=true
setmode(5,true)
local ox=meat(22000,'牛肉',270,2)
local dagger=spawn(22000,3)
alt=true
frame(22001)
assert(not ox.已经消失 and not dagger.已经消失 and bags==3)
alt=false
E.Ae冻集.屏幕焦点=false
frame(24000)
assert(ox.已经消失 and dagger.已经消失 and bags==3)
bank(1346,846)

bot.stop(nil,true)
E.Ae冻集.屏幕焦点=true
local manual=spawn(26000,3)
alt=true
frame(26001)
alt=false
assert(manual.已经消失 and bags==4)
assert(lines[#lines]:find('mode=orange source=alt',1,true))
print('PASS Alt cannot override an active bot pickup mode; manual Alt still works outside it')

local retry=spawn(30000,5)
U.窗口相关.界面切换=function() return false end
frame(32000)
assert(not retry.已经消失 and bags==4)
walked(retry)
assert(not retry.已经消失)
bank(1346,846)
U.窗口相关.界面切换=native
frame(33500)
assert(retry.已经消失 and bags==4)
bank(1471,971)
setmode(0,true)
local off=spawn(35000,3)
assert(native_get('__gm_auto_pickup_on_v299')==false)
walked(off)
assert(off.已经消失 and bags==5)
U.版本选择='前尘忆梦'
setmode(5,true)
local other=spawn(40000,3)
walked(other)
assert(not other.已经消失 and exit_count()==0)
print('PASS orange retries failed credit, disabled mode and other story retain native behavior')
"""


UI = r"""
local five=gear('金项链',5)
five.附加.__gm_affix_tier_v392=1
local five_color=game.__gm_affix_v392('title_color',five)
assert(five_color==0xFFFFAD32-4294967296)
game.__gm_set_auto_pickup_mode_v300(0,true)
for _,target in ipairs({3,1,2,4,5,0}) do
 button.Main()
 assert(game.__gm_get_auto_pickup_mode_v300()==target)
 if target==5 then
  assert(color==five_color and notice:find('橙色档',1,true))
  button.鼠标焦点()
  assert(select(2,tip:gsub('\n',''))==4)
  assert(tip:find('#c('..five_color..')【拾取】出售白装、1～5 词条装备',1,true))
  win.控件组[1].对象.显示(0,0,1,1,0,-1,1)
  assert(label==five_color and palette[1]==five_color and palette[#palette]==five_color)
 end
end
print('PASS orange button, dot, notice and tooltip use the five-affix equipment color')
"""


def verify(resource, runtime, report):
    before, old_outer, old_modules, old_source = embedded(BASE, OLD.decode())
    data, outer, modules, source = embedded(resource, NEW.decode())
    assert sha256(before).hexdigest() == BASE_SHA and before[-10:] == data[-10:]
    assert runtime_and_core(source) == runtime_and_core(edit_runtime(old_source))
    assert [index for index in range(outer.protos[0].nkgc)
            if outer.protos[0].gc(index) != old_outer.protos[0].gc(index)] == [12, 14]
    for mid, changed in ((12, HERO_MOVE), (14, 460)):
        old, new = old_modules[mid], modules[mid]
        assert [a.idx for a, b in zip(old.protos, new.protos, strict=True) if a.bc != b.bc] == [changed]
        p = new.protos[changed]
        flow = Flow(p, captures(new)[changed])
        assert not list(flow.gaps(flow.missing())) and not list(flow.gaps(flow.missing(recorder=False)))
        assert not flow.live_jump_repairs(flow.live(), [])
        assert all(0 <= t < len(p.bc) for edges in flow.edges for t, _, _ in edges)
    assert b'local WAL_INTERVAL_MS=3000' in source
    assert (b"S." + ACTIVE.encode()) in source

    db, sys = modules[12], modules[14]
    db_trees, sys_trees = trees(db), trees(sys)
    other = decode(data, (24, 76))[1]
    ground, mapdb = other[76], other[24]
    ground_trees = trees(ground)
    payload = {
        'old.res': before, 'new.res': data, 'old.lua': old_source, 'new.lua': source,
        'old_move.ljbc': standalone(old_modules[12], trees(old_modules[12]), HERO_MOVE),
        'new_move.ljbc': standalone(db, db_trees, HERO_MOVE),
        'old_get.ljbc': standalone(old_modules[14], trees(old_modules[14]), 460),
        'new_get.ljbc': standalone(sys, sys_trees, 460),
        'map_pickup.ljbc': standalone(mapdb, trees(mapdb), 29),
        'pickup_bridge.ljbc': standalone(sys, sys_trees, 112),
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
    drop = DROP_CASES.split('local bot=', 1)[0].replace('map.地面物品组[map.到逻辑格子(x,y)]={obj}',
        'local k=map.到逻辑格子(x,y);local b=map.地面物品组[k] or {};map.地面物品组[k]=b;b[#b+1]=obj')
    drop = drop.replace('spawn(at,rank)', 'spawn(at,rank,override)').replace("local it=gear('匕首',rank,250)",
        "local it=override or gear('匕首',rank,250)\n if not override then")
    drop = drop.replace(' E.Ae冻集.掉落模式=0\n', ' end\n E.Ae冻集.掉落模式=0\n')
    button = 'local color,label,tip,notice,button' + BUTTON_CASES.split('local color,label,tip,notice,button', 1)[1]
    button = button.split('game.__gm_set_auto_pickup_mode_v300(2,true)\nbutton.Main()', 1)[0]
    script = boot + '\nlocal function check(version)\n' + sales + drop + PICKUP + '\nend\n'
    script += "check('old')\ncheck('new')\ndo\nlocal version='new'\n" + sales + button + UI + '\nend\n'
    results = {}
    with TemporaryDirectory(prefix='guimeng-pickup-v453-') as folder:
        work = Path(folder)
        for name, content in payload.items():
            (work / name).write_bytes(content)
        for mode, init in (('normal', ''), ('hot', "require('jit.opt').start('hotloop=1','hotexit=1')\n")):
            (work / 'verify.lua').write_bytes((init + script).encode('gbk'))
            result = run([str(runtime), 'verify.lua'], cwd=work, capture_output=True, timeout=40)
            output = (result.stdout + result.stderr).decode('gbk', 'replace').strip()
            print(output)
            assert result.returncode == 0 and output.count('PASS ') == 6, (mode, output)
            results[mode] = output
    report.write_text(json.dumps({
        'version': 'v1.453', 'base': 'v1.452', 'bytes': len(data), 'sha256': sha256(data).hexdigest(),
        'all_passed': True, 'windows_x86_luajit_2_0': results, 'client_retest': False,
    }, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--runtime', type=Path, required=True)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--report', type=Path, default=HERE.parent / 'docs/reports/validation_v453.json')
    args = parser.parse_args()
    verify(args.resource, args.runtime.resolve(), args.report)
