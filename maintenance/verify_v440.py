"""Verify auto-battle HUD registration, live draw visibility, and top-right map-following placement on LuaJIT 2.0.4."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from patch_v440 import (BASE, BASE_SHA, HERE, NEW, NEW_SYNC_HUD, OLD, OUTPUT,
                        edit_runtime)
from test_v375 import embedded
from verify_v433 import runtime_and_core


CASES = r"""
if mode=='hot' then require('jit.opt').start('hotloop=1','hotexit=1') end
local S,role,_,_,_,_,exits,E=boot('new','fallback')
local U=E.Ux雌
local ab=S.__gm_autobattle_v439
assert(type(ab)=='table' and type(ab.compute_hud_pos)=='function')

U.胚子考虑=function() return {自动拾取=1} end
U.地图名称='测试地图'
U.游戏音效={按键音效1={播放=function() end}}
U.托管显示=U.托管显示 or {}
U.托管显示.屏幕提示=function() end

S.界面_窗口_数组={}
S.tbl_controls={}
local sys_wins={}
local sys_add_calls=0
-- Deliberately test E.Sys only (bare Sys is nil in m14/781!)
E.Sys={
 get=function(k) if k=='控制对象' then return E.FXru胃啪 end end,
 add=function(k,v1,v2)
  sys_add_calls=sys_add_calls+1
  if k=='界面窗口' then S.界面_窗口_数组[#S.界面_窗口_数组+1]=v1 end
  if k=='tbl_controls' then S.tbl_controls[v1]=v2 end
 end,
 run=function(act,id) if act=='取窗口对象' then return sys_wins[id] end end,
}

local draw_text_calls=0
local draw_sp_calls=0
E.__Res=function(kind,arg)
 if kind==2 then
  return {
   解析=function(t) return t end,
   取宽度=function(t) return #t*6 end,
   取高度=function() return 14 end,
   显示_高级=function() draw_text_calls=draw_text_calls+1 end,
  }
 end
 return {kind=kind,arg=arg}
end
E.Q__={
 创建精灵=function()
  return {
   置颜色=function() end,
   显示=function() draw_sp_calls=draw_sp_calls+1 end,
   销毁=function() end,
  }
 end
}

local open_calls=0
local close_calls=0
local pos_calls={}
E.类_窗口_基础={
 创建=function(id,name,x,y,w,h)
  local wobj={
   id=id,名称=name,坐标={x=x,y=y},窗口宽度=w,窗口高度=h,可视=false,ready=false,焦点=false,最后激活时间=1,控件组={},
   增加控件=function(self,kind,cname,cx,cy,cz,cw,ch,cap,sp,cfg,cbs)
    local sc=cbs[1]()
    local ctrl={
     类型=kind,名称=cname,x=cx,y=cy,宽度=cw,高度=ch,脚本=sc,
     对象={显示=function() end,销毁=function() end,是否有焦点=function() return false end},
    }
    self.控件组[#self.控件组+1]=ctrl
   end,
   打开=function(self) open_calls=open_calls+1; self.可视=true; self.ready=true end,
   关闭=function(self) close_calls=close_calls+1; self.可视=false end,
   置位置=function(self,nx,ny)
    self.坐标.x=nx; self.坐标.y=ny
    pos_calls[#pos_calls+1]={nx,ny}
   end,
  }
  sys_wins[id]=wobj
  return wobj
 end
}

E.Gly独={屏幕宽度=1024,屏幕高度=768}
E.Ae冻集={屏幕宽度=1024,屏幕高度=768,鼠标_屏幕坐标={x=900,y=170},UI焦点=nil}
E.底部窗口={坐标={x=0,y=712},可视=false}
E.小图窗口={坐标={x=868,y=0},窗口宽度=156,窗口高度=156,可视=true}
E.大图窗口={坐标={x=524,y=-40},窗口宽度=500,窗口高度=380,可视=false,最后激活时间=100}
E.无图窗口={坐标={x=891,y=0},窗口宽度=133,窗口高度=46,可视=false}
E.坐标标签1={坐标={x=250,y=300}}
sys_wins[512]=E.底部窗口
sys_wins[546]=E.小图窗口
sys_wins[548]=E.大图窗口
sys_wins[550]=E.无图窗口

local hero={地图格子={x=50,y=50},属性={hp=500,maxhp=500,攻击距离=1,移动速度=5},寻找路径=function() return {{x=51,y=50}} end,移动_自动寻路=function() return true end,停止=function() end}
E.FXru胃啪=hero

-- 1. Boot-hidden -> gameplay-visible transition (must NOT capture stale show_hud=false!)
assert(ab.sync_hud()==true)
local st=ab.get_state()
local win=st.hud_win
assert(win and st.hud_visible==false and win.可视==false)
assert(type(win.脚本)=='table' and type(win.脚本.Main)=='function','win.脚本.Main missing')
assert(S.界面_窗口_数组[1]==win and S.tbl_controls['挂机控制栏_v439']==win,'not registered in render list')
assert(sys_add_calls>=2)

-- Draw while hidden -> 0 draw calls
st.btn_normal.对象.显示(win.坐标.x,win.坐标.y)
st.btn_boss.对象.显示(win.坐标.x+80,win.坐标.y)
assert(draw_text_calls==0 and draw_sp_calls==0,'drew while hidden!')

-- Enter gameplay (底部窗口.可视 = true) -> 打开 called, live draw renders both buttons!
E.底部窗口.可视=true
assert(ab.sync_hud()==true)
assert(open_calls==1 and st.hud_visible==true and win.可视==true and win.ready==true)
st.btn_normal.对象.显示(win.坐标.x,win.坐标.y)
st.btn_boss.对象.显示(win.坐标.x+80,win.坐标.y)
assert(draw_text_calls==2 and draw_sp_calls==6,'did not render both buttons after becoming visible: '..draw_text_calls..'/'..draw_sp_calls)

-- 2. Verify all 5 top-right map positions
-- State 1: Small minimap visible -> (868, 160)
assert(win.坐标.x==868 and win.坐标.y==160,'small minimap pos mismatch: '..win.坐标.x..','..win.坐标.y)

-- State 2: Enlarged map visible (by=-40, 坐标标签1.y=300 -> map_bottom=278 -> ny=282)
E.小图窗口.可视=false
E.大图窗口.可视=true
assert(ab.sync_hud()==true)
assert(win.坐标.x==866 and win.坐标.y==282,'enlarged map pos mismatch: '..win.坐标.x..','..win.坐标.y)
assert(win.最后激活时间>E.大图窗口.最后激活时间,'z-order below enlarged map!')

-- State 3: Huge enlarged map overflowing toward bottom bar (by=0, 坐标标签1.y=690, bottom_y=712) -> slides left of 大图窗口 (364, 6)
E.大图窗口.坐标={x=524,y=0}
E.坐标标签1.坐标.y=690
assert(ab.sync_hud()==true)
assert(win.坐标.x==364 and win.坐标.y==6,'overflow enlarged map pos mismatch: '..win.坐标.x..','..win.坐标.y)

-- State 4: No-map window visible -> (866, 50)
E.大图窗口.可视=false
E.无图窗口.可视=true
assert(ab.sync_hud()==true)
assert(win.坐标.x==866 and win.坐标.y==50,'nomap pos mismatch: '..win.坐标.x..','..win.坐标.y)

-- State 5: All map windows hidden -> (866, 6)
E.无图窗口.可视=false
assert(ab.sync_hud()==true)
assert(win.坐标.x==866 and win.坐标.y==6,'hidden map pos mismatch: '..win.坐标.x..','..win.坐标.y)

-- Restore small minimap & test click + status text draw + 200x loop
E.小图窗口.可视=true
assert(ab.sync_hud()==true and win.坐标.x==868 and win.坐标.y==160)
S.屏幕事件组={{所属阵营='敌方',可视=true,是否有效=true,地图格子={x=52,y=50},原始格子={x=52,y=50},属性={hp=100,名称='怪',附加={}}}}
st.btn_normal.脚本.Main()
assert(st.mode==1)
draw_text_calls=0
st.btn_normal.对象.显示(win.坐标.x,win.坐标.y)
assert(draw_text_calls==2,'expected button label + status text draw: '..draw_text_calls)
for i=1,200 do
 assert(ab.sync_hud()==true)
 assert(ab.tick(1000+i*120)==true)
end
st.btn_normal.脚本.Main()
assert(st.mode==0)
print('HUD_V440_PASS',mode,'Sys.add, live-draw, 5 map states, z-order, click, 200x')
"""


def verify(resource, runtime, report):
    for ch in NEW_SYNC_HUD:
        b = ch.encode('gbk')
        assert not (len(b) == 2 and b[1] == 0x5C), f'GBK 0x5C hazard: {ch!r}'

    original, before, old_modules, old_source = embedded(BASE, OLD.decode())
    data, after, new_modules, new_source = embedded(resource, NEW.decode())
    assert sha256(original).hexdigest() == BASE_SHA and data[-10:] == original[-10:]
    assert runtime_and_core(new_source) == runtime_and_core(edit_runtime(old_source))
    assert [i for i in range(before.protos[0].nkgc)
            if before.protos[0].gc(i) != after.protos[0].gc(i)] == [12, 14]
    assert [new.idx for old, new in zip(old_modules[12].protos, new_modules[12].protos, strict=True)
            if old.bc != new.bc] == []
    assert [new.idx for old, new in zip(old_modules[12].protos, new_modules[12].protos, strict=True)
            if old.kgc != new.kgc] == [76, 22232]

    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('function() return exits end\nend', 'function() return exits end,E\nend')
    outputs = {}
    with TemporaryDirectory(prefix='guimeng-hud-v440-') as directory:
        work = Path(directory)
        for name, contents in {'old.res': original, 'new.res': data, 'old.lua': old_source, 'new.lua': new_source}.items():
            (work / name).write_bytes(contents)
        for mode in ('normal', 'hot'):
            script = f'local mode={mode!r}\n' + boot + '\n' + CASES
            (work / 'verify.lua').write_bytes(script.encode('gbk'))
            result = run([str(runtime), 'verify.lua'], cwd=work, capture_output=True, timeout=40)
            output = (result.stdout + result.stderr).decode('gbk', 'replace').strip()
            print(output)
            assert result.returncode == 0 and 'HUD_V440_PASS' in output, (mode, output)
            outputs[mode] = output

    report.write_text(json.dumps({
        'version': 'v1.440',
        'base': 'v1.439',
        'bytes': len(data),
        'sha256': sha256(data).hexdigest(),
        'changed_database_prototypes': [],
        'changed_database_kgc_only': [76, 22232],
        'changed_runtime': ['m14/781'],
        'register_scan': 'passed',
        'isolated_windows_x86_luajit_2_0': outputs,
    }, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--runtime', type=Path, required=True)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--report', type=Path, default=HERE.parent / 'docs/reports/validation_v440.json')
    args = parser.parse_args()
    verify(args.resource, args.runtime.resolve(), args.report)
