"""Check the shared equipment yellow and the reported three-affix dagger."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v450 import BASE, BASE_SHA, HERE, NEW, OLD, OUTPUT, edit_runtime
from test_v375 import embedded
from verify_v433 import runtime_and_core
from verify_v449 import CASES as PICKUP_CASES


CASES = r"""
local dagger=gear('匕首',3,250)
dagger.颜色值=-11760129
dagger.子类='武器'
dagger.附加.__gm_affix_tier_v392=1
dagger.属性={最小破坏=6,最大破坏=12,攻冰元素=2,攻击速度=1,幸运=0}
assert(game.__gm_affix_v392('title_color',dagger)==dagger.颜色值)
local four=gear('金项链',4)
four.附加.__gm_affix_tier_v392=1
local yellow=assert(game.__gm_affix_v392('title_color',four))
assert(yellow==0xFFFFFF00-4294967296)

local color,label,tip,notice,button
local win={控件组={}}
function win:增加控件(_,name,_,_,_,_,_,_,_,_,spec)
 self.控件组[1]={名称=name,对象={是否有焦点=function() return true end}}
 button=spec[1]()
end
E.__Res=function(kind)
 if kind==1 then return 1 end
 return {取宽度=function() return 40 end,取高度=function() return 12 end,
         解析=function(text) return text end,显示配置=function(_,_,_,c) label=c end}
end
local palette={}
E.Q__={创建精灵=function()
 return {显示_高级=function() end,置显示区域=function() end,销毁=function() end,
         置颜色=function(c) palette[#palette+1]=c end}
end}
E.引擎.取按键事件=function() return false end
E.L常量={键_鼠标左=1}
game.取窗口对象=function(id) assert(id==539);return win end
game.气泡提示=function(text) tip=text end
U.托管显示.屏幕提示=function(text,c) notice=text;color=c end
assert(game.__gm_install_autopickup_btn_v299())
game.__gm_set_auto_pickup_mode_v300(2,true)
button.Main()
assert(game.__gm_get_auto_pickup_mode_v300()==4 and color==yellow and notice:find('黄色档',1,true))
button.鼠标焦点()
assert(tip:find('#c('..yellow..')【拾取】出售白装、1～4 词条装备',1,true))
win.控件组[1].对象.显示(0,0,1,1,0,-1,1)
assert(label==yellow and palette[1]==yellow and palette[#palette]==yellow)

for _,mode in ipairs({2,4}) do
 game.__gm_set_auto_pickup_mode_v300(mode,true)
 assert(game.__gm_can_bulk_sell_v300(dagger,1,G,U,mode))
 local drop=place(dagger,1)
 frame(epoch+1999)
 assert(not drop.已经消失)
 frame(epoch+1)
 assert(drop.已经消失 and not drop.已入包)
end
bank(750,250)
assert(exit_count()==0)
print('PICKUP_V450_PASS',mode,'equipment yellow, hover, button and notice, native wallet sells the three-affix dagger in blue and yellow')
"""


def verify(resource, runtime, report):
    original, previous_outer, previous, before = embedded(BASE, OLD.decode())
    data, outer, current, source = embedded(resource, NEW.decode())
    assert sha256(original).hexdigest() == BASE_SHA and data[-10:] == original[-10:]
    assert runtime_and_core(source) == runtime_and_core(edit_runtime(before))
    assert [i for i in range(outer.protos[0].nkgc)
            if outer.protos[0].gc(i) != previous_outer.protos[0].gc(i)] == [12, 14]
    assert current[14].protos[428].raw == previous[14].protos[428].raw
    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('function() return exits end\nend', 'function() return exits end,E\nend')
    fixture = (HERE / 'sales_regression_v420.lua').read_text(encoding='utf-8').split('-- Run the native wallet', 1)[0]
    db = current[12]
    subtrees = trees(db)
    per_mode = PICKUP_CASES.split('local function check_set', 1)[1].split('print(', 1)[0]
    per_mode = 'local function check_set' + per_mode
    outputs = {}
    with TemporaryDirectory(prefix='guimeng-pickup-v450-') as directory:
        work = Path(directory)
        for name, contents in {'new.res': data, 'new.lua': source,
                               'wallet.ljbc': standalone(db, subtrees, 194),
                               'accounting.ljbc': standalone(db, subtrees, 290)}.items():
            (work / name).write_bytes(contents)
        for mode in ('normal', 'hot'):
            init = f'local mode={mode!r}\n'
            if mode == 'hot':
                init += "require('jit.opt').start('hotloop=1','hotexit=1')\n"
            (work / 'verify.lua').write_bytes((init + boot + fixture + 'do\n' + per_mode + 'end\n'
                                              + fixture + CASES).encode('gbk'))
            result = run([str(runtime), 'verify.lua'], cwd=work, capture_output=True, timeout=40)
            output = (result.stdout + result.stderr).decode('gbk', 'replace').strip()
            print(output)
            assert result.returncode == 0 and 'PICKUP_V450_PASS' in output, (mode, output)
            outputs[mode] = output
    report.write_text(json.dumps({'version': 'v1.450', 'base': 'v1.449', 'bytes': len(data),
                                  'sha256': sha256(data).hexdigest(), 'all_passed': True,
                                  'isolated_windows_x86_luajit_2_0': outputs,
                                  'save_dagger_observation': {'affixes': 3, 'equipped_lock': False,
                                      'sale_prohibited': False, 'acquisition_mode_known': False}},
                                 ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--runtime', type=Path, required=True)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--report', type=Path, default=HERE.parent / 'docs/reports/validation_v450.json')
    args = parser.parse_args()
    verify(args.resource, args.runtime.resolve(), args.report)
