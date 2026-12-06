"""Verify compact single-button '挂机' HUD, mode cycling colors, tooltip text/colors, and positioning on LuaJIT 2.0.4."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from patch_v442 import BASE, BASE_SHA, HERE, NEW, OLD, OUTPUT, edit_runtime
from test_v375 import embedded
from verify_v433 import runtime_and_core


CASES = r"""
if mode=='hot' then require('jit.opt').start('hotloop=1','hotexit=1') end
local S,role,_,_,_,_,exits,E=boot('new','fallback')
local U=E.Ux雌
local ab=S.__gm_autobattle_v439
assert(type(ab)=='table' and type(ab.cycle_mode)=='function')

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
local drawn_texts={}
local drawn_cols={}
local draw_sp_adv_calls=0
local sp_scales={}
local parse_calls=0
local tip_calls={}
S.气泡提示=function(txt,a,w,tx,ty,b,c,d,e,f,col)
 tip_calls[#tip_calls+1]={txt=txt,w=w,tx=tx,ty=ty}
end
E.__Res=function(kind,arg)
 if kind==2 then
  -- Strict engine font mock: ONLY 解析, 取宽度, 取高度, 显示配置
  return {
   解析=function(t) parse_calls=parse_calls+1; return {text=t} end,
   取宽度=function(t) return #t*6 end,
   取高度=function() return 14 end,
   显示配置=function(layout,x,y,col,outline)
    assert(type(layout)=='table' and type(x)=='number' and type(y)=='number' and type(col)=='number' and type(outline)=='number')
    draw_cfg_calls=draw_cfg_calls+1
    drawn_texts[#drawn_texts+1]=layout.text
    drawn_cols[#drawn_cols+1]=col
   end,
  }
 end
 return {kind=kind,arg=arg}
end
E.Q__={
 创建精灵=function(skin,x,y,w,h)
  assert(h==25,'expected 25-px slice height, got '..tostring(h))
  -- Strict engine sprite mock: ONLY 置颜色, 显示_高级, 销毁
  return {
   置颜色=function() end,
   显示_高级=function(sx,sy,ang,scx,scy)
    assert(type(sx)=='number' and type(sy)=='number' and type(ang)=='number' and type(scx)=='number' and type(scy)=='number')
    draw_sp_adv_calls=draw_sp_adv_calls+1
    sp_scales[#sp_scales+1]={w=w,scx=scx}
   end,
   销毁=function() end,
  }
 end
}
E.引擎=E.引擎 or {}
E.引擎.取按键事件=function() return false end
E.L常量={键_鼠标左=1}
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
E.Ae冻集={屏幕宽度=1024,屏幕高度=768,鼠标_屏幕坐标={x=995,y=170},UI焦点=nil}
E.底部窗口={坐标={x=0,y=712},可视=true}
E.小图窗口={坐标={x=868,y=0},窗口宽度=156,窗口高度=156,可视=true}
sys_wins[512]=E.底部窗口
sys_wins[546]=E.小图窗口
E.FXru胃啪={地图格子={x=50,y=50},属性={hp=500,maxhp=500,攻击距离=1,移动速度=5},寻找路径=function() return {{x=51,y=50}} end,移动_自动寻路=function() return true end,停止=function() end}

-- 1. Single compact button right-aligned below minimap
assert(ab.sync_hud()==true)
local st=ab.get_state()
local win=st.hud_win
assert(#win.控件组==1 and win.窗口宽度==54 and win.窗口高度==24)
assert(st.btn_main~=nil and st.btn_normal==nil and st.btn_boss==nil)
assert(st.btn_main.宽度==54 and st.btn_main.高度==24)
assert(win.坐标.x==970 and win.坐标.y==160,'expected right-aligned 970,160 got '..win.坐标.x..','..win.坐标.y)

-- 2. Enlarged map shift below & left-avoidance when too tall
E.大图窗口={坐标={x=600,y=0},窗口宽度=424,窗口高度=500,可视=true,最后激活时间=10}
sys_wins[548]=E.大图窗口
assert(ab.sync_hud()==true)
assert(win.坐标.x==966 and win.坐标.y==504)
E.大图窗口.窗口高度=700
assert(ab.sync_hud()==true)
assert(win.坐标.x==542 and win.坐标.y==6)
E.大图窗口.可视=false
assert(ab.sync_hud()==true)
assert(win.坐标.x==970 and win.坐标.y==160)

-- 3. Idle draw + slice widths + hover tooltip exact wording & colors
draw_cfg_calls,drawn_texts,drawn_cols,draw_sp_adv_calls,sp_scales=0,{},{},0,{}
st.btn_main.对象.显示(win.坐标.x,win.坐标.y,1,1,0,0,1)
assert(draw_cfg_calls==1 and drawn_texts[1]=='挂机' and drawn_cols[1]==-4210753)
assert(draw_sp_adv_calls==3)
local total_w=sp_scales[1].w*sp_scales[1].scx + sp_scales[2].w*sp_scales[2].scx + sp_scales[3].w*sp_scales[3].scx
assert(math.abs(total_w-54)<0.001)

st.btn_main.脚本.鼠标焦点()
assert(#tip_calls==1)
local tip=tip_calls[1]
assert(tip.tx>=8 and tip.tx+225<=1024 and tip.ty>=8 and tip.ty+80<=768)
assert(tip.txt:find('#c(-4210753)',1,true)~=nil)
assert(tip.txt:find('#c(-11739014)普通模式：攻击所有敌人',1,true)~=nil)
assert(tip.txt:find('#c(-21198)boss模式：优先击杀boss，并守重生点#W',1,true)~=nil)

-- 4. 200x cycle click test (0 -> 1 -> 2 -> 0) + color distinctness + cached status + core combat/boss check
local mob={所属阵营='敌方',可视=true,是否有效=true,地图格子={x=52,y=50},原始格子={x=52,y=50},属性={hp=100,名称='小怪',附加={}}}
local boss={所属阵营='敌方',可视=true,是否有效=true,地图格子={x=55,y=50},原始格子={x=60,y=60},属性={hp=5000,名称='魔王',附加={BOSS=1}}}
S.屏幕事件组={mob,boss}

local seen_cols={}
for i=1,200 do
 local exp_m=i%3
 st.btn_main.脚本.Main()
 assert(st.mode==exp_m)
 if exp_m~=0 then
  assert(ab.tick(1000+i*120)==true)
 end
 drawn_texts,drawn_cols,parse_calls={},{},0
 st.btn_main.对象.显示(win.坐标.x,win.坐标.y,1,1,0,0,1)
 assert(drawn_texts[1]=='挂机')
 seen_cols[exp_m]=drawn_cols[1]
 if exp_m==0 then
  assert(#drawn_texts==1 and drawn_cols[1]==-4210753)
 elseif exp_m==1 then
  assert(#drawn_texts==2 and drawn_cols[1]==-11739014 and drawn_cols[2]==-11739014)
 else
  assert(#drawn_texts==2 and drawn_cols[1]==-21198 and drawn_cols[2]==-21198)
  assert(E.FXru胃啪.攻击目标==boss)
 end
 local pc_before=parse_calls
 st.btn_main.对象.显示(win.坐标.x,win.坐标.y,1,1,0,0,1)
 assert(parse_calls==pc_before,'status text should be cached when unchanged')
end
assert(seen_cols[0]~=seen_cols[1] and seen_cols[1]~=seen_cols[2] and seen_cols[0]~=seen_cols[2])

-- 5. 前尘忆梦 must stay hidden
U.版本选择='前尘忆梦'
assert(ab.sync_hud()==false and win.可视==false)

print('HUD_SINGLE_BTN_V442_PASS',mode,'3-state cycle, colors, tooltip, 200x')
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
    with TemporaryDirectory(prefix='guimeng-hud-v442-') as directory:
        work = Path(directory)
        for name, contents in {'old.res': original, 'new.res': data, 'old.lua': old_source, 'new.lua': new_source}.items():
            (work / name).write_bytes(contents)
        for mode in ('normal', 'hot'):
            script = f'local mode={mode!r}\n' + boot + '\n' + CASES
            (work / 'verify.lua').write_bytes(script.encode('gbk'))
            result = run([str(runtime), 'verify.lua'], cwd=work, capture_output=True, timeout=40)
            output = (result.stdout + result.stderr).decode('gbk', 'replace').strip()
            print(output)
            assert result.returncode == 0 and 'HUD_SINGLE_BTN_V442_PASS' in output, (mode, output)
            outputs[mode] = output

    report.write_text(json.dumps({
        'version': 'v1.442',
        'base': 'v1.441',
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
    parser.add_argument('--report', type=Path, default=HERE.parent / 'docs/reports/validation_v442.json')
    args = parser.parse_args()
    verify(args.resource, args.runtime.resolve(), args.report)
