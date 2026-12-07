"""Verify the HUD's hover callback and audit the current item name styles."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v139 import ad, jump
from patch_v465 import BASE, BASE_SHA, HERE, NEW, OLD, OUTPUT, edit_runtime
from resource_tools import argb, decode, numbers
from test_v375 import embedded
from verify_v433 import runtime_and_core


CASES = r'''
local S,_,_,_,_,_,_,E=boot('new','fallback')
local function noop() end
E.__Res=function(kind)
 if kind~=2 then return {} end
 return {解析=function(t) return t end,取宽度=function(t) return #t*4 end,
  取高度=function() return 14 end,显示配置=noop}
end
E.类_窗口_基础={创建=function(_,_,x,y,w,h)
 return {坐标={x=x,y=y},窗口宽度=w,窗口高度=h,控件组={},
  置位置=function(self,wx,wy) self.坐标.x,self.坐标.y=wx,wy end,
  增加控件=function(self,_,name,cx,cy,_,width,height,_,_,_,callbacks)
   self.控件组[#self.控件组+1]={名称=name,x=cx,y=cy,宽度=width,高度=height,脚本=callbacks[1](),对象={}}
  end}
end}
E.Gly独={屏幕宽度=1024,屏幕高度=768}
E.底部窗口={坐标={x=0,y=712},可视=true}
E.小图窗口={坐标={x=868,y=0},窗口宽度=156,窗口高度=156,可视=true}
E.Ae冻集={屏幕宽度=1024,屏幕高度=768,鼠标_屏幕坐标={x=1010,y=750}}
local tip
S.气泡提示=function(...) tip={...} end
local ab=assert(S.__gm_autobattle_v439)
assert(ab.sync_hud())
local main=assert(ab.get_state().btn_main)
main.脚本.鼠标焦点()
local expected='#c(-4210753)点击切换\n要使用魔法技能挂机，\n请先长按快捷键激活自动施法。\n可以同时激活2个技能。\n'
assert(tip[1]:sub(1,#expected)==expected)
assert(tip[1]:find('普通模式：攻击所有敌人\n',1,true) and tip[1]:find('boss模式：优先击杀boss，并守重生点',1,true))
assert(tip[3]==220 and tip[4]==785 and tip[5]==622)
print('PASS actual hover callback sends the three gray lines, original mode summaries and screen-safe position')

local view=setmetatable({__gm_affix_v392=assert(S.script_setting.__gm_affix_v392),
 __gm_merc_name_v253=function(_,name) return name end},{__index=_G})
local native=setfenv(assert(loadfile('tooltip.ljbc')),view)
E.Ux雌.托管显示.道具=native
assert(S.__gm_sync_tooltip_v311())
local colors={-7876885,-7876885,-11760129,-256,-21198,-1520520}
local function check_name(tier,stored,marker,wanted,alias,changed)
 local item={名称='草鞋',显示名='草鞋',分类='装备',子类='鞋子',颜色值=stored,
   附加={条数=tier,__gm_affix_tier_v392=marker,幻化=changed,位置=2}}
 local text=E.Ux雌.托管显示.道具(item,1,63)
 local selected,encoded=text:match('^#f%(([^,]+),#c%((%-?%d+)%)')
 assert(selected==alias and tonumber(encoded)%4294967296==wanted%4294967296,text)
 assert(item.颜色值==stored)
 if changed then assert(text:find('(NO.2)',1,true)) end
end
for i=1,6 do check_name(i,colors[i],1,colors[i],'宋_9_炭灰') end
check_name(4,colors[3],1,colors[4],'宋_9_炭灰',true)
check_name(4,colors[4],nil,colors[4],'宋_9_炭灰')
check_name(4,colors[3],nil,colors[3],'宋_9_炭灰')
check_name(7,colors[5],nil,colors[5],'宋_9_炭灰')
local edge
local get_font=setfenv(assert(loadfile('font_selector.ljbc')),setmetatable({Q_文字={显示=function(_,_,_,_,_,stroke)
 edge=stroke%4294967296
end}},{__index=_G}))
for _,row in ipairs({{'宋_9_炭灰',0xFF292C28},{'宋_9_鎏金',0xFF4A2C12}}) do
 get_font(row[1]).显示(10,20,'草鞋',-256,true,0,1,0)
 assert(edge==row[2])
end
print('PASS normal, transformed and legacy equipment titles use their expected colors and charcoal outline')
'''


def verify(resource, runtime, report):
    old, before, old_modules, previous = embedded(BASE, OLD.decode())
    data, outer, modules, source = embedded(resource, NEW.decode())
    assert sha256(old).hexdigest() == BASE_SHA and old[-10:] == data[-10:]
    assert runtime_and_core(source) == runtime_and_core(edit_runtime(previous))
    assert [i for i in range(outer.protos[0].nkgc) if outer.protos[0].gc(i) != before.protos[0].gc(i)] == [12, 14]
    for mid in (12, 14):
        assert all(a.bc == b.bc and a.frame == b.frame for a, b in
                   zip(old_modules[mid].protos, modules[mid].protos, strict=True))
    assert b'local WAL_INTERVAL_MS=3000' in source
    native = decode(data,(52,76))[1]
    fonts, ground = native[52], native[76]
    ground_proto = ground.protos[1]
    assert ground_proto.bc[471] == ad('KNUM',11,12)
    assert numbers(ground_proto)[0][12] == argb(0x292C28)
    assert b"E['"+'地面道具描边'.encode('gbk')+b"'],-16777216" in source

    db = modules[12]
    tip = db.protos[321]
    assert tip.nbc == 3330
    tip_entry = {0: tip.bc[3], 1: ad('MOV',4,0), 2: jump(2,516,5),
                 553: ad('KNIL',5,19), 554: jump(554,3276,20)}
    boot = (HERE/'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')",1)[0]
    boot = boot.replace('local S={Hero=', 'local S={script_setting={},Hero=')
    boot = boot.replace('function() return exits end\nend','function() return exits end,E\nend')
    results = {}
    with TemporaryDirectory(prefix='guimeng-tooltip-v465-') as folder:
        path = Path(folder)
        for name, body in {'new.res':data,'new.lua':source,'tooltip.ljbc':standalone(db,trees(db),321,tip_entry),
                           'font_selector.ljbc':standalone(fonts,trees(fonts),4)}.items():
            (path/name).write_bytes(body)
        for mode, jit in (('normal',''),('hot',"require('jit.opt').start('hotloop=1','hotexit=1')\n")):
            (path/'verify.lua').write_bytes((jit+boot+CASES).encode('gbk'))
            process = run([str(runtime),'verify.lua'],cwd=path,capture_output=True,timeout=40)
            output = (process.stdout+process.stderr).decode('gbk','backslashreplace')
            print(output.strip(),flush=True)
            assert process.returncode == 0 and output.count('PASS ') == 2,(mode,output)
            results[mode] = [line for line in output.splitlines() if line]
    report.write_text(json.dumps({'version':'v1.465','base':'v1.464','base_sha256':BASE_SHA,
                                  'sha256':sha256(data).hexdigest(),'bytes':len(data),
                                  'windows_x86_luajit_2_0':results,'all_passed':True,
                                  'ground_normal_outline':'#292C28','ground_partial_pickup_outline':'#000000',
                                  'equipment_style_changed':False},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--runtime',type=Path,required=True)
    parser.add_argument('--resource',type=Path,default=OUTPUT)
    parser.add_argument('--report',type=Path,default=HERE.parent/'docs/reports/validation_v465.json')
    args = parser.parse_args()
    verify(args.resource,args.runtime.resolve(),args.report)
