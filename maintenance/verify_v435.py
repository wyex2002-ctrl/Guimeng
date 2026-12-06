"""Verify startup controls, retained settings and the Laishi login path."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v139 import ad, jump
from patch_v435 import (BASE, BASE_SHA, HERE, LOGIN_TRANSITION, NEW, OLD, OUTPUT,
                        STARTUP_CONTROLS, STORY_PAGE, edit_runtime)
from register_gaps_v406 import Flow, captures, span
from test_v296 import COND_OPS
from test_v375 import embedded
from verify_v433 import runtime_and_core


CASES = r"""
if mode=='hot' then require('jit.opt').start('hotloop=1','hotexit=1') end
local function load(name,env)
 return setfenv(assert(loadfile(name..'.ljbc')),env)
end
local function fixture(label,preference,difficulty)
 local widgets,events,writes={},{},{}
 local function mark(event) events[#events+1]=event end
 local version
 local U={粑粑麻麻=function(value) version=value end,
   游戏音效={窗口音效={播放=function() mark('window_sound') end},
     按键音效2={播放=function() mark('click') end},开门音效={播放=function() mark('door_sound') end}},
   窗口相关={信息窗口=function() mark('story_dialog') end}}
 local window={增加控件=function(_,kind,name,x,y,z,width,height,caption,sprite,config,callbacks)
  assert(not widgets[name])
  widgets[name]={类型=kind,名称=name,标题=caption,脚本=callbacks[1](),可视=true}
 end}
 local E={Ux雌=U,Gly独={鼠标指针动画=function() end,转场特效=function() mark('transition') end},
   核心={读配置项_内存=function() return '-1' end,RGB2ARGB=function(value) return value end},
   Sys={run=function(action,id) assert(action=='取窗口对象' and id==504);return window end},
   __Res=function() return {} end,tonumber=tonumber,string=string,
   读配置项=function(path,section,key)
    assert(path=='Dat/Options.ini' and section=='Main')
    if key=='Ver' then assert(label=='old','removed story preference was read');return preference end
    assert(key=='GuimengDifficulty');return tostring(difficulty)
   end,
   写配置项=function(_,_,key,value) assert(key=='GuimengDifficulty');writes[#writes+1]=value end,
   启动图片={},动画框4={播放=function() mark('animation') end},
   版本号标签={},选择框4={},选择框5={},选择框6={},
   启动界面={关闭=function() mark('close_login') end},人物窗口={打开=function() mark('character_select') end}}
 local regs={[95]={}}
 load(label..'_controls',E)(unpack(regs,1,96))
 for name,widget in pairs(widgets) do E[name]=widget end
 local story=load(label..'_story',E)
 U.建行卡包=story
 U.窗口相关.登录按钮=load('login',E)
 story()
 return E,U,widgets,events,writes,version
end

local _,old,old_widgets=fixture('old','前尘忆梦',0)
assert(old.版本选择=='前尘忆梦' and old_widgets.前尘忆梦.选中)
assert(old_widgets.标签19.标题=='前尘忆梦')
for _,saved in ipairs({'前尘忆梦','来世续缘','未知剧本',false}) do
 for difficulty=0,2 do
  local E,U,widgets,events,writes,version=fixture('new',saved or nil,difficulty)
  assert(not widgets.前尘忆梦 and not widgets.标签19)
  assert(widgets.来世续缘.选中 and widgets.标签18.标题=='来世续缘')
  assert(U.版本选择=='来世续缘' and version==226)
  assert(E.启动图片.图片=='游戏图片/来世续缘')
  assert(widgets.登录按钮.可视 and not widgets.登录按钮2.可视)
  assert(E.版本号标签.标题:find('1.435',1,true))
  assert(U.__gm_difficulty_v175==difficulty and writes[1]==difficulty)
  assert(E['选择框'..({5,4,6})[1+difficulty]].选中)
  assert(U.建行卡包('前尘忆梦',true)==true)
  assert(widgets.来世续缘.脚本.Main(true)==true)
  assert(widgets.来世续缘.脚本.Main(false)==true)
  assert(U.版本选择=='来世续缘' and #writes==1)
  U.建行卡包('来世续缘','困难','难度选择')
  assert(U.__gm_difficulty_v175==2 and writes[2]==2)
  widgets.登录按钮.脚本.Main()
  assert(table.concat(events,','):find('close_login,transition,character_select,click',1,true))
  assert(not table.concat(events,','):find('story_dialog',1,true))
  load('transition',E)()
  assert(not widgets.来世续缘.可视 and not widgets.登录按钮2.可视)
 end
end
print('LAISHI_LOGIN_PASS',mode,'registrations, old preferences, difficulty, character selection and transition')
"""


def verify(resource, runtime, report):
    original, before, old_modules, old_source = embedded(BASE, OLD.decode())
    data, after, new_modules, new_source = embedded(resource, NEW.decode())
    assert sha256(original).hexdigest() == BASE_SHA and data[-10:] == original[-10:]
    assert runtime_and_core(new_source) == runtime_and_core(edit_runtime(old_source))
    assert [i for i in range(before.protos[0].nkgc)
            if before.protos[0].gc(i) != after.protos[0].gc(i)] == [12, 14]
    old_db, new_db = old_modules[12], new_modules[12]
    expected = [STORY_PAGE, LOGIN_TRANSITION, STARTUP_CONTROLS]
    assert [new.idx for old, new in zip(old_db.protos, new_db.protos, strict=True)
            if old.bc != new.bc] == expected
    captured = captures(new_db)
    for idx in expected:
        old, new = old_db.protos[idx], new_db.protos[idx]
        assert (old.frame, old.nbc, old.uv) == (new.frame, new.nbc, new.uv)
        flow = Flow(new, captured[idx])
        live, opened = flow.live(), flow.open_captures()
        for pc, (old_word, new_word) in enumerate(zip(old.bc, new.bc, strict=True)):
            if old_word == new_word or flow.ops[pc] != 'JMP':
                continue
            owner = pc - 1 if pc and flow.ops[pc - 1] in COND_OPS else pc
            assert all(not (live[target] | (opened[owner] or 0)) & span(boundary, new.frame) & ~writes
                       for target, writes, boundary in flow.edges[owner] if boundary is not None), (idx, pc)
        for recorder in (False, True):
            baseline = Flow(old, captured[idx])
            original_gaps = dict(baseline.gaps(baseline.missing(recorder=recorder)))
            for pc, missing in flow.gaps(flow.missing(recorder=recorder)):
                assert not missing & ~original_gaps.get(pc, 0), (idx, pc, missing)

    outputs = {}
    with TemporaryDirectory(prefix='guimeng-startup-v435-') as directory:
        work = Path(directory)
        for label, db in (('old', old_db), ('new', new_db)):
            subtrees = trees(db)
            controls = db.protos[STARTUP_CONTROLS]
            # Execute the real contiguous startup registration block. R94
            # receives the callback table produced by the earlier UI setup.
            fragment = standalone(db, subtrees, STARTUP_CONTROLS,
                {0: jump(0, 30000, 96), 30000: jump(30000, 50759, 96),
                 51369: ad('RET0', 0, 1)}, params=96)
            assert controls.frame >= 96
            (work / f'{label}_controls.ljbc').write_bytes(fragment)
            (work / f'{label}_story.ljbc').write_bytes(standalone(db, subtrees, STORY_PAGE))
        for name, idx in (('login', 174), ('transition', LOGIN_TRANSITION)):
            (work / f'{name}.ljbc').write_bytes(standalone(new_db, subtrees, idx))
        for mode in ('normal', 'hot'):
            (work / 'verify.lua').write_bytes((f'local mode={mode!r}\n' + CASES).encode('gbk'))
            result = run([str(runtime), 'verify.lua'], cwd=work, capture_output=True, timeout=40)
            output = (result.stdout + result.stderr).decode('gbk', 'replace').strip()
            print(output)
            assert result.returncode == 0 and 'LAISHI_LOGIN_PASS' in output, (mode, output)
            outputs[mode] = output
    report.write_text(json.dumps({'version': 'v1.435', 'base': 'v1.434', 'bytes': len(data),
                                  'sha256': sha256(data).hexdigest(), 'changed_database_prototypes': expected,
                                  'register_scan': 'passed', 'isolated_windows_x86_luajit_2_0': outputs},
                                 ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--runtime', type=Path, required=True)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--report', type=Path, default=HERE.parent / 'docs/reports/validation_v435.json')
    args = parser.parse_args()
    verify(args.resource, args.runtime.resolve(), args.report)
