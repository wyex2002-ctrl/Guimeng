"""Exercise the yellow pickup button and ground sales through the native wallet."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v449 import BASE, BASE_SHA, HERE, NEW, OLD, OUTPUT, edit_runtime
from test_v375 import embedded
from verify_v433 import runtime_and_core


CASES = r"""
local button,tip
local tints={}
local win={控件组={}}
function win:增加控件(_,name,_,_,_,_,_,_,_,_,spec)
 local node={名称=name,对象={}}
 self.控件组[#self.控件组+1]=node
 button=spec[1]()
end
E.__Res=function(kind)
 if kind==1 then return 1 end
 return {取宽度=function() return 40 end,取高度=function() return 12 end,
         解析=function(text) return text end,显示配置=function() end}
end
E.Q__={创建精灵=function()
 return {显示_高级=function() end,置显示区域=function() end,销毁=function() end,
         置颜色=function(color) tints[#tints+1]=color end}
end}
game.取窗口对象=function(id) assert(id==539);return win end
game.气泡提示=function(text) tip=text end
assert(game.__gm_install_autopickup_btn_v299())
button.鼠标焦点()
assert(tip:find('1～3 词条装备',1,true) and tip:find('#c(-732322)【拾取】出售白装、1～4 词条装备',1,true))
assert(select(2,tip:gsub('\n',''))==3)
game.__gm_set_auto_pickup_mode_v300(0,true)
for _,mode in ipairs({3,1,2,4,0}) do
 button.Main()
 assert(game.__gm_get_auto_pickup_mode_v300()==mode)
 tints={}
 win.控件组[1].对象.显示(0,0,1,1,0,-1,1)
 if mode==2 then assert(tints[1]==-11365633) end
 if mode==4 then
  assert(tints[1]==-2049467 and tints[#tints]==-732322)
  assert(notices[#notices]:find('黄色档',1,true))
 end
end

local function check_set(mode)
 game.__gm_set_auto_pickup_mode_v300(mode,true)
 map.地面物品组={}
 local three,four,five=place(gear('草鞋',3),1),place(gear('草鞋',4),1),place(gear('草鞋',5),1)
 local basic,advanced=place(book('火球术'),1),place(book('四级大火球',4),1)
 local material=place({名称='食人花树叶',分类='道具',价格=15,叠加=0,附加={}},1)
 local rare=place(gear('血花落照',4),1)
 local forbidden=gear('草鞋',4)
 forbidden.禁止出售=true
 local restricted=place(forbidden,1)
 local unknown=gear('草鞋')
 unknown.颜色值=-256
 local missing=place(unknown,1)
 local start=epoch
 local before_calls=calls
 frame(start+1999)
 assert(not three.已经消失 and not four.已经消失 and calls==before_calls)
 frame(start+2000)
 assert(three.已经消失 and not three.已入包)
 assert(four.已经消失 and (not not four.已入包)==(mode==2))
 assert(five.已入包 and rare.已入包 and restricted.已入包 and missing.已入包)
 assert(basic.已经消失 and not basic.已入包 and advanced.已入包)
 assert(material.已经消失 and not material.已入包)
 assert(calls-before_calls==(mode==4 and 4 or 3))
end
check_set(2)
bank(570,70)
check_set(4)
bank(691,191)

map.地面物品组={}
local retry,denied=place(gear('草鞋',4),1),place(gear('竹剑',4),2)
local start=epoch
local before_calls=calls
U.窗口相关.界面切换=function() return false end
frame(start+2000)
assert(not retry.已经消失 and not denied.已经消失 and calls-before_calls==2)
bank(691,191)
U.窗口相关.界面切换=native
frame(start+3499)
assert(not retry.已经消失)
frame(start+3500)
assert(retry.已经消失 and not retry.已入包 and not denied.已经消失 and calls-before_calls==2)
bank(742,242)

map.地面物品组={}
local alt=place(gear('草鞋',4),1)
scan(epoch,4,true)
assert(alt.已入包 and not game.__gm_ac_locked_v355 and exit_count()==0)
bank(742,242)
print('YELLOW_PICKUP_V449_PASS',mode,'cycle, colors, 2s landing, blue/yellow 4-affix boundary, protected items, batch credit, retry and Alt')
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
    assert old_modules[14].protos[428].raw == new_modules[14].protos[428].raw
    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('function() return exits end\nend', 'function() return exits end,E\nend')
    fixture = (HERE / 'sales_regression_v420.lua').read_text(encoding='utf-8').split('-- Run the native wallet', 1)[0]
    db = new_modules[12]
    db_trees = trees(db)
    outputs = {}
    with TemporaryDirectory(prefix='guimeng-yellow-pickup-v449-') as directory:
        work = Path(directory)
        for name, contents in {
            'new.res': data, 'new.lua': new_source,
            'wallet.ljbc': standalone(db, db_trees, 194),
            'accounting.ljbc': standalone(db, db_trees, 290),
        }.items():
            (work / name).write_bytes(contents)
        for mode in ('normal', 'hot'):
            init = f'local mode={mode!r}\n'
            if mode == 'hot':
                init += "require('jit.opt').start('hotloop=1','hotexit=1')\n"
            (work / 'verify.lua').write_bytes((init + boot + fixture + CASES).encode('gbk'))
            result = run([str(runtime), 'verify.lua'], cwd=work, capture_output=True, timeout=40)
            output = (result.stdout + result.stderr).decode('gbk', 'replace').strip()
            print(output)
            assert result.returncode == 0 and 'YELLOW_PICKUP_V449_PASS' in output, (mode, output)
            outputs[mode] = output
    report.write_text(json.dumps({'version': 'v1.449', 'base': 'v1.448', 'bytes': len(data),
                                  'sha256': sha256(data).hexdigest(), 'database_bytecode_changed': False,
                                  'isolated_windows_x86_luajit_2_0': outputs, 'all_passed': True},
                                 ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--runtime', type=Path, required=True)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--report', type=Path, default=HERE.parent / 'docs/reports/validation_v449.json')
    args = parser.parse_args()
    verify(args.resource, args.runtime.resolve(), args.report)
