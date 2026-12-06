"""Exercise yellow pickup with the native drop path, bot and focus transitions."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v139 import ad
from patch_v451 import BASE, BASE_SHA, HERE, NEW, OLD, OUTPUT, edit_runtime
from resource_tools import decode
from test_v375 import embedded
from verify_v433 import runtime_and_core

CASES = r"""
local noop=function() end
E.dt=0.017
E.L常量={键_ALT=18,键_鼠标左=1,键_鼠标右=2}
local alt=false
E.引擎.取按键按下=function(_,k) return alt and k==18 end
E.引擎.取随机整数=function(_,lo,hi) return lo end
E.引擎.取随机小数=function(_,lo,hi) return lo end
E.Ae冻集.默认文字_间距=0
E.Ae冻集.默认文字_行距=0
E.Ae冻集.地面道具描边=0
E.Q__={创建动画=function() return {置中心点=noop,播放=noop} end}
E.Q_公用图片库={地面物品闪烁序列图={}}
E.Q_文字={取宽度=function(t) return #t*6 end,取高度=function() return 12 end}
E.ARGB=function() return 0 end
E.__gm_merc_name_v253=function(name) return name end
E.Q_地图.逻辑格子到坐标=function(x,y) return x*100,y*100 end
E.Q_地图.坐标到逻辑格子=function(x,y) return math.floor(x/100+0.5),math.floor(y/100+0.5) end
E.Q_地图.取地图信息_总=function() return {宽度=3000,高度=3000} end
E.Q_地图.置格子信息=function(x,y,tag,obj) map.地面物品组[map.到逻辑格子(x,y)]={obj} end
local get=E.Sys.get
E.Sys.get=function(key) if key=='win_tex' then return function() return {置标题=noop} end end; return get(key) end
E.Q_地图.八方向是否可移动检测=function() return true end
game.取最近的可掉落格子=function(x,y) return x,y end
game.递归查找最近=game.取最近的可掉落格子
local function load_bc(name) return setfenv(assert(loadfile(name..'.ljbc')),E) end
local ctor,land,pick,drop=load_bc('ctor'),load_bc('land'),load_bc('pick'),load_bc('drop')
debug.setupvalue(drop,1,game)
local last
E.地图物品类={初始化=ctor,拾取=pick,创建=function(item,x,y,count,mode)
 last={拾取=pick}
 E.地图物品类.初始化(last,item,x,y,count,mode)
end}
assert(game.__gm_install_ground_color_v336())
hero.回调脚本={拾取=1}
local lines,writes={},0
E.io.open=function(name,mode)
 assert(name=='Log/guimeng_pickup_latest.txt')
 writes=writes+1
 assert(mode==(writes==1 and 'w' or 'a'))
 return {write=function(_,...) lines[#lines+1]=table.concat({...}) end,close=noop}
end
local bags=0
local prev=E.Sys.run
E.Sys.run=function(kind,...)
 if kind=='增加物品' then
  bags=bags+1
  local item=(...)
  models[37]={道具=item}
  game.__gm_on_slot_item_v299(37,'add_item')
  return true,37
 end
 return prev(kind,...)
end
local function spawn(at,rank)
 epoch=at
 local it=gear('匕首',rank,250)
 it.颜色值=rank==3 and -11760129 or -256
 it.子类='武器'
 it.附加.__gm_affix_tier_v392=1
 it.属性={最小破坏=6,最大破坏=12,攻冰元素=2,攻击速度=1,幸运=0}
 E.Ae冻集.掉落模式=0
 assert(drop(true,it,1,12,12,12,12))
 assert(last.物品==it and not last.落地)
 last.物理信息.y方向速度=0
 last.物理信息.当前位置.y=last.物品落点.y
 land(last,0)
 assert(last.__gm_landing_seen_v410 and last.落地)
 return last
end
local bot=game.__gm_autobattle_v439
local enemy={属性={hp=10,附加={BOSS=0}},地图格子={x=13,y=12},是否有效=true,所属阵营='敌方'}
game.屏幕事件组={enemy}
hero.当前状态=0
hero.属性.攻击距离=1
hero.抵达目标点=true
hero.开始物理攻击动作=noop
game.__gm_set_auto_pickup_mode_v300(4,true)
local function trial(at,bot_mode,background)
 E.Ae冻集.屏幕焦点=not background
 assert(bot.set_mode(bot_mode,true)==bot_mode)
 local d=spawn(at,3)
 frame(at+1000)
 assert(not d.已经消失 and hero.攻击目标==enemy, 'bot attack at '..at)
 frame(at+2000)
 assert(d.已经消失 and bags==0)
 assert(hero.攻击目标==enemy)
 return d
end
trial(10000,1,false)
bank(625,125)
print('PASS native drop and landing, normal bot, foreground')
trial(15000,2,true)
bank(750,250)
print('PASS native drop and landing, Boss bot, window unfocused, no key pressed')
local d=spawn(20000,4)
E.Ae冻集.游戏暂停=true
frame(22000)
assert(not d.已经消失)
E.Ae冻集.游戏暂停=false
frame(22100)
assert(d.已经消失 and bags==0)
bank(875,375)
print('PASS paused in background, still sells after resume')
local e=spawn(26000,3)
E.Ae冻集.屏幕焦点=true
alt=true
frame(26001)
assert(e.已经消失 and bags==1)
bank(875,375)
print('PASS reported alternative path, explicit Alt puts it in bag')
assert(#lines==1 and lines[1]:find('source=alt',1,true))
assert(lines[1]:find('affixes=3',1,true) and lines[1]:find('focus=true',1,true))
assert(lines[1]:find('bot=2',1,true) and lines[1]:find('匕首',1,true))
alt=false
local f=spawn(30000,3)
f.物品.禁止出售=true
E.Ae冻集.屏幕焦点=false
frame(32000)
assert(f.已经消失 and bags==2 and #lines==2)
assert(lines[2]:find('source=auto reason=禁止出售',1,true) and lines[2]:find('focus=false',1,true))
local g=spawn(35000,3)
assert(pick(g,1) and g.已经消失 and bags==3 and #lines==3)
assert(lines[3]:find('source=native_or_grant',1,true) and lines[3]:find('stack=',1,true))
for i=1,30 do game.__gm_on_slot_item_v299(37,'add_item') end
assert(writes==24 and #lines==24)
bank(875,375)
assert(exit_count()==0)
print('PASS traces separate Alt, automatic keep reason and native pickup; bounded at 24')
"""


def verify(resource, runtime, report):
    before, old_outer, old_modules, old_source = embedded(BASE, OLD.decode())
    data, outer, modules, source = embedded(resource, NEW.decode())
    assert sha256(before).hexdigest() == BASE_SHA and before[-10:] == data[-10:]
    assert runtime_and_core(source) == runtime_and_core(edit_runtime(old_source))
    assert [index for index in range(outer.protos[0].nkgc)
            if outer.protos[0].gc(index) != old_outer.protos[0].gc(index)] == [12, 14]
    for mid in (12, 14):
        assert all(a.bc == b.bc for a, b in zip(old_modules[mid].protos, modules[mid].protos, strict=True))
    assert b'local WAL_INTERVAL_MS=3000' in source
    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('function() return exits end\nend', 'function() return exits end,E\nend')
    fixture = (HERE / 'sales_regression_v420.lua').read_text(encoding='utf-8').split('-- Run the native wallet', 1)[0]
    db, sys, ground = modules[12], modules[14], decode(data, (76,))[1][76]
    db_trees, ground_trees = trees(db), trees(ground)
    outputs = {}
    with TemporaryDirectory(prefix='guimeng-yellow-pickup-v451-') as folder:
        work = Path(folder)
        for name, raw in {
            'new.res': data, 'new.lua': source,
            'ctor.ljbc': standalone(ground, ground_trees, 1),
            'land.ljbc': standalone(ground, ground_trees, 5, {134: ad('RET0', 0, 1)}),
            'pick.ljbc': standalone(ground, ground_trees, 2),
            'drop.ljbc': standalone(sys, trees(sys), 446),
            'wallet.ljbc': standalone(db, db_trees, 194),
            'accounting.ljbc': standalone(db, db_trees, 290),
        }.items():
            (work / name).write_bytes(raw)
        for mode, init in (('normal', ''), ('hot', "require('jit.opt').start('hotloop=1','hotexit=1')\n")):
            (work / 'verify.lua').write_bytes((init + boot + fixture + CASES).encode('gbk'))
            result = run([str(runtime), 'verify.lua'], cwd=work, capture_output=True, timeout=40)
            output = (result.stdout + result.stderr).decode('gbk', 'replace').strip()
            print(output)
            assert result.returncode == 0 and result.stdout.count(b'PASS ') == 5, (mode, output)
            outputs[mode] = output
    report.write_text(json.dumps({
        'version': 'v1.451', 'base': 'v1.450', 'bytes': len(data), 'sha256': sha256(data).hexdigest(),
        'all_passed': True, 'client_reproduction': False, 'pickup_workflow_changed': False,
        'isolated_windows_x86_luajit_2_0': outputs,
    }, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--runtime', type=Path, required=True)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--report', type=Path, default=HERE.parent / 'docs/reports/validation_v451.json')
    args = parser.parse_args()
    verify(args.resource, args.runtime.resolve(), args.report)
