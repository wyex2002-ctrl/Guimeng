"""Verify auto-battle HUD renders cleanly using native font.显示配置 and sprite.显示_高级 on LuaJIT 2.0.4."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from patch_v441 import BASE, BASE_SHA, HERE, NEW, OLD, OUTPUT, edit_runtime
from test_v375 import embedded
from verify_v433 import runtime_and_core


CASES = r"""
if mode=='hot' then require('jit.opt').start('hotloop=1','hotexit=1') end
local S,role,_,_,_,_,exits,E=boot('new','fallback')
local U=E.Ux雌
local ab=S.__gm_autobattle_v439
assert(type(ab)=='table')

U.胚子考虑=function() return {自动拾取=1} end
U.地图名称='测试地图'
U.游戏音效={按键音效1={播放=function() end}}
U.托管显示=U.托管显示 or {}
U.托管显示.屏幕提示=function() end

S.界面_窗口_数组={}
S.tbl_controls={}
local sys_wins={}
E.Sys={
 get=function(k) if k=='控制对象' then return E.FXru胃啪 end end,
 add=function(k,v1,v2)
  if k=='界面窗口' then S.界面_窗口_数组[#S.界面_窗口_数组+1]=v1 end
  if k=='tbl_controls' then S.tbl_controls[v1]=v2 end
 end,
 run=function(act,id) if act=='取窗口对象' then return sys_wins[id] end end,
}

local draw_cfg_calls=0
local draw_sp_adv_calls=0
local parse_calls=0
E.__Res=function(kind,arg)
 if kind==2 then
  -- Strict engine font mock: ONLY 解析, 取宽度, 取高度, 显示配置 (NO 显示_高级!)
  return {
   解析=function(t) parse_calls=parse_calls+1; return {text=t} end,
   取宽度=function(t) return #t*6 end,
   取高度=function() return 14 end,
   显示配置=function(layout,x,y,col,outline)
    assert(type(layout)=='table' and type(x)=='number' and type(y)=='number' and type(col)=='number' and type(outline)=='number')
    draw_cfg_calls=draw_cfg_calls+1
   end,
  }
 end
 return {kind=kind,arg=arg}
end
E.Q__={
 创建精灵=function(skin,x,y,w,h)
  assert(h==25,'expected 25-px slice height, got '..tostring(h))
  -- Strict engine sprite mock: ONLY 置颜色, 显示_高级, 销毁 (NO 显示!)
  return {
   置颜色=function() end,
   显示_高级=function(sx,sy,ang,scx,scy)
    assert(type(sx)=='number' and type(sy)=='number' and type(ang)=='number' and type(scx)=='number' and type(scy)=='number')
    draw_sp_adv_calls=draw_sp_adv_calls+1
   end,
   销毁=function() end,
  }
 end
}
E.类_窗口_基础={
 创建=function(id,name,x,y,w,h)
  local wobj={
   id=id,名称=name,坐标={x=x,y=y},窗口宽度=w,窗口高度=h,可视=false,ready=false,焦点=false,最后激活时间=1,控件组={},
   增加控件=function(self,kind,cname,cx,cy,cz,cw,ch,cap,sp,cfg,cbs)
    local sc=cbs[1]()
    self.控件组[#self.控件组+1]={
     类型=kind,名称=cname,x=cx,y=cy,宽度=cw,高度=ch,脚本=sc,
     对象={显示=function() end,销毁=function() end,是否有焦点=function() return false end},
    }
   end,
   打开=function(self) self.可视=true; self.ready=true end,
   关闭=function(self) self.可视=false end,
   置位置=function(self,nx,ny) self.坐标.x=nx; self.坐标.y=ny end,
  }
  sys_wins[id]=wobj
  return wobj
 end
}
E.Gly独={屏幕宽度=1024,屏幕高度=768}
E.Ae冻集={屏幕宽度=1024,屏幕高度=768,鼠标_屏幕坐标={x=900,y=170},UI焦点=nil}
E.底部窗口={坐标={x=0,y=712},可视=true}
E.小图窗口={坐标={x=868,y=0},窗口宽度=156,窗口高度=156,可视=true}
sys_wins[512]=E.底部窗口
sys_wins[546]=E.小图窗口
E.FXru胃啪={地图格子={x=50,y=50},属性={hp=500,maxhp=500,攻击距离=1,移动速度=5},寻找路径=function() return {{x=51,y=50}} end,移动_自动寻路=function() return true end,停止=function() end}

assert(ab.sync_hud()==true)
local st=ab.get_state()
local win=st.hud_win
assert(win.坐标.x==868 and win.坐标.y==160)

-- Idle render
draw_cfg_calls,draw_sp_adv_calls=0,0
st.btn_normal.对象.显示(win.坐标.x,win.坐标.y,1,1,0,0,1)
st.btn_boss.对象.显示(win.坐标.x+80,win.坐标.y,1,1,0,0,1)
assert(draw_cfg_calls==2 and draw_sp_adv_calls==6)

-- Active Normal mode render + cached status parse
S.屏幕事件组={{所属阵营='敌方',可视=true,是否有效=true,地图格子={x=52,y=50},原始格子={x=52,y=50},属性={hp=100,名称='怪',附加={}}}}
st.btn_normal.脚本.Main()
assert(st.mode==1 and ab.tick(1000)==true)
draw_cfg_calls,draw_sp_adv_calls,parse_calls=0,0,0
st.btn_normal.对象.显示(win.坐标.x,win.坐标.y,1,1,0,0,1)
st.btn_boss.对象.显示(win.坐标.x+80,win.坐标.y,1,1,0,0,1)
assert(draw_cfg_calls==3 and draw_sp_adv_calls==6 and parse_calls==1)

-- Re-draw with same status -> 0 extra parse calls!
st.btn_normal.对象.显示(win.坐标.x,win.坐标.y,1,1,0,0,1)
assert(parse_calls==1)

-- Active Boss mode + manual pause + 200x draw/sync/tick loop
st.btn_boss.脚本.Main()
assert(st.mode==2)
ab.notify_manual_input(1100)
for i=1,200 do
 assert(ab.sync_hud()==true)
 assert(ab.tick(1200+i*120)==true)
 st.btn_normal.对象.显示(win.坐标.x,win.坐标.y,1,1,0,0,1)
 st.btn_boss.对象.显示(win.坐标.x+80,win.坐标.y,1,1,0,0,1)
end
st.btn_boss.脚本.Main()
assert(st.mode==0)
print('HUD_DRAW_V441_PASS',mode,'font.显示配置, sp.显示_高级, cached status, 200x')
"""


def verify(resource, runtime, report):
    original, before, old_modules, old_source = embedded(BASE, OLD.decode())
    data, after, new_modules, new_source = embedded(resource, NEW.decode())
    assert sha256(original).hexdigest() == BASE_SHA and data[-10:] == original[-10:]
    assert runtime_and_core(new_source) == runtime_and_core(edit_runtime(old_source))
    assert b'font.\xcf\xd4\xca\xbe_\xb8\xdf\xbc\xb6' not in new_source
    assert [i for i in range(before.protos[0].nkgc)
            if before.protos[0].gc(i) != after.protos[0].gc(i)] == [12, 14]
    assert [new.idx for old, new in zip(old_modules[12].protos, new_modules[12].protos, strict=True)
            if old.bc != new.bc] == []
    assert [new.idx for old, new in zip(old_modules[12].protos, new_modules[12].protos, strict=True)
            if old.kgc != new.kgc] == [76, 22232]

    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('function() return exits end\nend', 'function() return exits end,E\nend')
    outputs = {}
    with TemporaryDirectory(prefix='guimeng-hud-v441-') as directory:
        work = Path(directory)
        for name, contents in {'old.res': original, 'new.res': data, 'old.lua': old_source, 'new.lua': new_source}.items():
            (work / name).write_bytes(contents)
        for mode in ('normal', 'hot'):
            script = f'local mode={mode!r}\n' + boot + '\n' + CASES
            (work / 'verify.lua').write_bytes(script.encode('gbk'))
            result = run([str(runtime), 'verify.lua'], cwd=work, capture_output=True, timeout=40)
            output = (result.stdout + result.stderr).decode('gbk', 'replace').strip()
            print(output)
            assert result.returncode == 0 and 'HUD_DRAW_V441_PASS' in output, (mode, output)
            outputs[mode] = output

    report.write_text(json.dumps({
        'version': 'v1.441',
        'base': 'v1.440',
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
    parser.add_argument('--report', type=Path, default=HERE.parent / 'docs/reports/validation_v441.json')
    args = parser.parse_args()
    verify(args.resource, args.runtime.resolve(), args.report)
