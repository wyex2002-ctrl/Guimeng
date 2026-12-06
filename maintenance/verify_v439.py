"""Verify Tab->V map toggle and Normal/Boss Auto-Battle on LuaJIT 2.0.4."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v439 import (BASE, BASE_SHA, HERE, KEY_HANDLER_PROTO, NEW,
                        NEW_AUTOBATTLE_BLOCK, OLD, OUTPUT, edit_runtime)
from register_gaps_v406 import Flow, captures, span
from test_v296 import COND_OPS
from test_v375 import embedded
from verify_v433 import runtime_and_core


CASES = r"""
if mode=='hot' then require('jit.opt').start('hotloop=1','hotexit=1') end

-- Part A: Real m12/p52 Tab -> V map toggle test
do
 local map_toggles=0
 local key_events={}
 local box={选中=true}
 local U_key={
  版本选择='来世续缘',
  胚子考虑=function() return {窗口开关={快捷=false}} end,
  窗口相关={窗口开关=function(name)
   key_events[#key_events+1]=name
   if name=='地图' then map_toggles=map_toggles+1 end
  end},
 }
 local E_key={
  Ux雌=U_key,
  Gly独={镜头缩放=1},
  底部窗口={可视=true},
  信息窗口={可视=false},
  物品格子18={},
  反击选择框=box,
  L常量={颜色_黄=0},
 }
 local fn52=setfenv(assert(loadfile('key52.ljbc')),E_key)
 fn52(9,2)   -- Tab
 assert(map_toggles==1 and box.选中==true,'Tab did not toggle map or touched box')
 fn52(86,2)  -- V
 assert(map_toggles==2 and box.选中==true,'V did not toggle map')
 fn52(1,2)   -- unrelated
 assert(map_toggles==2,'unrelated key toggled map')
end

-- Part B: Real m14/781 boot + S.__gm_autobattle_v439 state machine
local S,role,_,_,_,_,exits,E=boot('new','fallback')
local U=E.Ux雌
local ab=S.__gm_autobattle_v439
assert(type(ab)=='table')

local pc_tbl={自动拾取=1,反击目标='old_retal',反击对象={300,10,10}}
U.胚子考虑=function() return pc_tbl end
U.地图名称='测试地图'
U.游戏音效={按键音效1={播放=function() end}}
U.托管显示=U.托管显示 or {}
U.托管显示.屏幕提示=function() end

local sys_wins={}
local added_sys={}
E.Sys={
 get=function(k)
  if k=='控制对象' then return E.FXru胃啪 end
  return nil
 end,
 add=function(k,v1,v2) added_sys[k]=v1 end,
 run=function(act,id) if act=='取窗口对象' then return sys_wins[id] end end,
}
E.__Res=function(kind,arg)
 if kind==2 then return {解析=function(t) return t end,取宽度=function(t) return #t*6 end,取高度=function() return 14 end} end
 return {kind=kind,arg=arg}
end
E.Q__={创建精灵=function() return {置颜色=function() end,显示=function() end,销毁=function() end} end}
E.类_窗口_基础={
 创建=function(id,name,x,y,w,h)
  local wobj={
   id=id,名称=name,x=x,y=y,宽度=w,高度=h,可视=true,控件组={},
   增加控件=function(self,kind,cname,cx,cy,cz,cw,ch,cap,sp,cfg,cbs)
    local sc=cbs[1]()
    local ctrl={类型=kind,名称=cname,脚本=sc,对象={显示=function() end,销毁=function() end,是否有焦点=function() return false end}}
    self.控件组[#self.控件组+1]=ctrl
   end,
  }
  sys_wins[id]=wobj
  return wobj
 end
}
E.Ae冻集={屏幕宽度=1024,屏幕高度=768,鼠标_屏幕坐标={x=100,y=100},UI焦点=nil}
E.底部窗口={可视=true}

local obstacles={}
local ground_items={}
E.Q_地图={
 __gm_range_state={
  地面物品组=ground_items,
  到逻辑格子=function(x,y) return x..':'..y end,
 },
 取格子信息=function(x,y,kind)
  if kind=='障碍' then return obstacles[x..':'..y] or 0 end
  return 0
 end,
}

local input_calls=0
local hero_moves={}
local path_override=nil
local next_move_fail=false
local hero={
 地图格子={x=50,y=50},
 属性={hp=500,maxhp=500,攻击距离=1,移动速度=5},
 寻找路径=function(self,tx,ty)
  if path_override then return path_override(tx,ty) end
  local p={}
  local dx=tx-self.地图格子.x; local dy=ty-self.地图格子.y
  local n=math.max(math.abs(dx),math.abs(dy))
  for i=1,n do
   p[i]={x=self.地图格子.x+math.floor(dx*i/n+0.5),y=self.地图格子.y+math.floor(dy*i/n+0.5)}
  end
  return p
 end,
 移动_自动寻路=function(self,sx,sy,act,spd,fps,cb)
  hero_moves[#hero_moves+1]={sx,sy}
  if next_move_fail then
   next_move_fail=false
   if cb then cb(-1) end
   return false
  end
  self.自动寻路={{x=sx,y=sy}}
  return true
 end,
 停止=function(self) self.自动寻路=nil end,
}
E.FXru胃啪=hero
S.Hero={
 输入控制=function(self,act)
  input_calls=input_calls+1
  if act=='manual_click' then
   self.移动目标={x=55,y=55}
   self.自动寻路=nil
  end
 end
}

assert(ab.hook_hero_input()==true)
assert(ab.sync_hud()==true)
local st=ab.get_state()
assert(st.hud_win and st.hud_win.可视==true and #st.hud_win.控件组==2)
E.底部窗口.可视=false
assert(ab.sync_hud()==true and st.hud_win.可视==false)
E.底部窗口.可视=true
assert(ab.sync_hud()==true and st.hud_win.可视==true)

-- Button click toggle test
st.btn_normal.脚本.Main()
assert(st.mode==1,'button failed to start normal mode')
st.btn_boss.脚本.Main()
assert(st.mode==2,'button failed to switch to boss mode')
st.btn_boss.脚本.Main()
assert(st.mode==0,'button failed to turn off')

-- Helper to make monster/portal
local function make_mob(x,y,hp,is_boss,ox,oy)
 return {
  所属阵营='敌方',可视=true,是否有效=true,
  地图格子={x=x,y=y},
  原始格子=(ox and oy) and {x=ox,y=oy} or nil,
  属性={hp=hp or 100,名称=is_boss and '测试Boss' or '测试小怪',附加=is_boss and {BOSS=1} or {}},
 }
end
local function make_portal(x,y)
 return {标记='地图传送',地图格子={x=x,y=y}}
end

-- 1. Normal mode: viewport attack -> auto-pickup wait -> far segmented roam -> portal avoid -> stuck blacklist -> spawn patrol
local m_near=make_mob(52,50,100,false,52,50)
local m_far=make_mob(80,50,100,false,80,50)
local m_portal=make_mob(60,60,100,false,60,60)
local portal=make_portal(60,60)
S.屏幕事件组={m_near,m_far,m_portal,portal}

ab.set_mode(1,true)
assert(ab.tick(1000)==true)
assert(hero.攻击目标==m_near and hero.技能模式==0 and pc_tbl.反击目标==nil)

-- Kill near mob with pending pickup drop -> must wait before roaming
m_near.属性.hp=0
ground_items['51:50']={{id='装备'}}
assert(ab.tick(1200)==true)
assert(st.status=='【普通挂机】等待拾取','expected pickup wait, got '..st.status)
assert(#hero_moves==0,'roamed while drop pending!')

-- Pickup finishes -> segmented roam toward m_far (distance 30 > ROAM_SEG_STEP=16)
ground_items['51:50']=nil
assert(ab.tick(1500)==true)
assert(st.status=='【普通挂机】寻怪中' and #hero_moves==1)
assert(hero_moves[1][1]==66 and hero_moves[1][2]==50,'expected segment at x=66, got '..hero_moves[1][1])

-- Nearer monster enters viewport -> preempts roam immediately
local m_new=make_mob(55,50,100,false,55,50)
S.屏幕事件组['new']=m_new
assert(ab.tick(1700)==true)
assert(hero.攻击目标==m_new and st.status=='【普通挂机】战斗中')

-- Stuck / unreachable target -> blacklisted after 2.5s
m_new.地图格子={x=58,y=50}
assert(ab.tick(1900)==true)
assert(ab.tick(4500)==true) -- >= 2500ms without hero moving
assert(st.blacklist[m_new] and st.blacklist[m_new]>4500,'stuck mob not blacklisted')

-- Portal mob ignored; when all mobs dead, patrol spawn points avoiding portal
m_new.属性.hp=0; m_far.属性.hp=0
S.屏幕事件组={m_near,m_far,m_portal,portal}
assert(ab.tick(4700)==true)
assert(st.status=='【普通挂机】巡逻等刷')
assert(hero_moves[#hero_moves][1]~=60 or hero_moves[#hero_moves][2]~=60,'patrolled onto portal!')

-- 2. Boss mode: no boss -> normal roam -> boss spawns -> prioritize boss -> kill -> guard 8/12 (spawn fallback) -> respawn
ab.stop('reset',true)
hero.地图格子={x=50,y=50}
local s1=make_mob(53,50,100,false,53,50)
local s_guard=make_mob(104,100,100,false,104,100)
local s_far=make_mob(115,100,100,false,115,100) -- dist 15 from guard(100,100) > 12
S.屏幕事件组={s1,s_guard,s_far}

ab.set_mode(2,true)
assert(ab.tick(5000)==true)
assert(hero.攻击目标==s1,'boss mode should fight small mob while no boss')

-- Boss spawns at (100,100) with 原始格子=(100,100) -> immediately preempts s1!
local boss=make_mob(102,102,500,true,100,100)
S.屏幕事件组['boss']=boss
assert(ab.tick(5200)==true)
assert(hero.攻击目标==boss and st.guard_active==true and st.guard_x==100 and st.guard_y==100)

-- Move hero to boss & kill boss -> locks guard point, fights s_guard(104,100) inside R=8
boss.属性.hp=0
hero.地图格子={x=100,y=100}
assert(ab.tick(5400)==true)
assert(hero.攻击目标==s_guard and st.status=='【Boss挂机】守点清怪')

-- s_guard runs away to 113,100 (dist 13 > 12) -> abandoned, hero waits at guard point (ignores s_far at 115,100!)
s_guard.地图格子={x=113,y=100}
assert(ab.tick(5600)==true)
assert(hero.攻击目标~=s_guard and st.status=='【Boss挂机】守点待机','did not leash/wait at guard point: '..st.status)

-- Boss respawns -> immediately re-engages Boss
boss.属性.hp=500
assert(ab.tick(5800)==true)
assert(hero.攻击目标==boss and st.status=='【Boss挂机】击杀Boss')

-- Test guard point fallback to death coord when 原始格子 == nil
ab.stop('reset',true)
local boss2=make_mob(120,125,500,true,nil,nil)
hero.地图格子={x=120,y=124}
S.屏幕事件组={boss2}
ab.set_mode(2,true)
assert(ab.tick(6000)==true)
assert(st.guard_x==120 and st.guard_y==125,'fallback to death coord failed')

-- 3. Scheme A Manual Pause: pause >= 1s, resume after 2s idle, reset timer on 2nd click
ab.set_mode(1,true)
S.屏幕事件组={make_mob(52,50,100,false,52,50)}
hero.地图格子={x=50,y=50}
assert(ab.tick(10000)==true)
assert(ab.notify_manual_input(10100)==true and st.paused==true)
assert(ab.tick(10900)==true and st.paused==true,'resumed before 1s')
assert(ab.tick(11600)==true and st.paused==true,'resumed before 2s idle')
-- Second manual click at 11700 resets idle timer
S.Hero.输入控制(hero,'manual_click')
ab.notify_manual_input(11700)
assert(ab.tick(12900)==true and st.paused==true,'resumed too early after 2nd click')
assert(ab.tick(13800)==true and st.paused==false,'failed to resume after 2s idle')

-- 4. Safety auto-stops (blocking UI, map change, death, 0-enemy map)
E.对话窗口={可视=true}
assert(ab.tick(14000)==false and st.mode==0)
E.对话窗口.可视=false

ab.set_mode(1,true)
U.地图名称='新地图'
assert(ab.tick(14200)==false and st.mode==0)
U.地图名称='测试地图'

ab.set_mode(1,true)
hero.属性.hp=0
assert(ab.tick(14400)==false and st.mode==0)
hero.属性.hp=500

ab.set_mode(1,true)
S.屏幕事件组={}
assert(ab.tick(14600)==false and st.mode==0)

-- 5. Phase-2 skill hook
local hook_calls=0
assert(ab.register_attack_executor(function(h,t,ctx)
 hook_calls=hook_calls+1
 h.自定义技能释放目标=t
 return true
end)==true)
local m_hook=make_mob(52,50,100,false,52,50)
S.屏幕事件组={m_hook}
ab.set_mode(1,true)
assert(ab.tick(15000)==true and hook_calls==1 and hero.自定义技能释放目标==m_hook)
ab.register_attack_executor(nil)

-- 6. 200x repeated loop
for i=1,200 do
 assert(ab.tick(16000+i*120)==true)
end
ab.stop('done',true)
print('AUTOBATTLE_V439_PASS',mode,'Tab->V, HUD, Normal/Boss, guard 8/12, Scheme A, safety, skill-hook, 200x')
"""


def verify(resource, runtime, report):
    for ch in NEW_AUTOBATTLE_BLOCK:
        b = ch.encode('gbk')
        assert not (len(b) == 2 and b[1] == 0x5C), f'GBK 0x5C hazard: {ch!r}'

    original, before, old_modules, old_source = embedded(BASE, OLD.decode())
    data, after, new_modules, new_source = embedded(resource, NEW.decode())
    assert sha256(original).hexdigest() == BASE_SHA and data[-10:] == original[-10:]
    assert runtime_and_core(new_source) == runtime_and_core(edit_runtime(old_source))
    assert [i for i in range(before.protos[0].nkgc)
            if before.protos[0].gc(i) != after.protos[0].gc(i)] == [12, 14]

    old_db, new_db = old_modules[12], new_modules[12]
    assert [new.idx for old, new in zip(old_db.protos, new_db.protos, strict=True)
            if old.bc != new.bc] == [KEY_HANDLER_PROTO]
    if 48 in new_modules and 48 in old_modules:
        assert all(old.bc == new.bc for old, new in zip(old_modules[48].protos, new_modules[48].protos, strict=True))

    # Register & jump liveness scan on modified m12/p52
    captured = captures(new_db)
    old52, new52 = old_db.protos[KEY_HANDLER_PROTO], new_db.protos[KEY_HANDLER_PROTO]
    assert (old52.frame, old52.nbc, old52.uv) == (new52.frame, new52.nbc, new52.uv)
    flow = Flow(new52, captured[KEY_HANDLER_PROTO])
    live, opened = flow.live(), flow.open_captures()
    for pc, (ow, nw) in enumerate(zip(old52.bc, new52.bc, strict=True)):
        if ow != nw and flow.ops[pc] == 'JMP':
            owner = pc - 1 if pc and flow.ops[pc - 1] in COND_OPS else pc
            assert all(not (live[target] | (opened[owner] or 0)) & span(boundary, new52.frame) & ~writes
                       for target, writes, boundary in flow.edges[owner] if boundary is not None)
    for recorder in (False, True):
        baseline = Flow(old52, captured[KEY_HANDLER_PROTO])
        orig_gaps = dict(baseline.gaps(baseline.missing(recorder=recorder)))
        for pc, missing in flow.gaps(flow.missing(recorder=recorder)):
            assert not missing & ~orig_gaps.get(pc, 0), (pc, missing)

    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('function() return exits end\nend', 'function() return exits end,E\nend')
    outputs = {}
    with TemporaryDirectory(prefix='guimeng-autobattle-v439-') as directory:
        work = Path(directory)
        files = {'old.res': original, 'new.res': data, 'old.lua': old_source, 'new.lua': new_source}
        files['key52.ljbc'] = standalone(new_db, trees(new_db), KEY_HANDLER_PROTO)
        for name, contents in files.items():
            (work / name).write_bytes(contents)
        for mode in ('normal', 'hot'):
            script = f'local mode={mode!r}\n' + boot + '\n' + CASES
            (work / 'verify.lua').write_bytes(script.encode('gbk'))
            result = run([str(runtime), 'verify.lua'], cwd=work, capture_output=True, timeout=40)
            output = (result.stdout + result.stderr).decode('gbk', 'replace').strip()
            print(output)
            assert result.returncode == 0 and 'AUTOBATTLE_V439_PASS' in output, (mode, output)
            outputs[mode] = output

    report.write_text(json.dumps({
        'version': 'v1.439',
        'base': 'v1.438',
        'bytes': len(data),
        'sha256': sha256(data).hexdigest(),
        'changed_database_prototypes': [KEY_HANDLER_PROTO],
        'changed_runtime': ['m14/781'],
        'register_scan': 'passed',
        'isolated_windows_x86_luajit_2_0': outputs,
    }, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--runtime', type=Path, required=True)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--report', type=Path, default=HERE.parent / 'docs/reports/validation_v439.json')
    args = parser.parse_args()
    verify(args.resource, args.runtime.resolve(), args.report)
