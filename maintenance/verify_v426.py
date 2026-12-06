"""Verify v1.426 slider ratio displays, 3-slice rate button, and INI persistence."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import re
from subprocess import run
from tempfile import TemporaryDirectory

import lua51_eval
from lua51_eval import LuaTable, syntax_check
from patch_v426 import BASE, BASE_SHA, HERE, NEW, OLD, OUTPUT
from register_gaps_v406 import Flow, captures
from test_v300 import make_env
from test_v375 import embedded


LUA_CASES = r"""
local S,_,_,_,_,_,_,E=boot('new')
local U=E.Ux雌
local core=E['核心']
local ini_store={}
core['读配置项']=function(path,sec,key)
 local p=ini_store[path]
 local s=p and p[sec]
 return s and s[key] or ''
end
core['写配置项']=function(path,sec,key,val)
 ini_store[path]=ini_store[path] or {}
 ini_store[path][sec]=ini_store[path][sec] or {}
 ini_store[path][sec][key]=tostring(val)
 return true
end

local draw_calls={}
local sprite_events={}
local sound_plays=0
U['游戏音效']={['按键音效1']={['播放']=function() sound_plays=sound_plays+1 end}}
U['托管显示']={['屏幕提示']=function() end}
E['是否为调试版']=function() return false end
U['金轮法王']=function() return 0 end

local hover_state=false
local pressed_state=false
E['L常量']={['键_鼠标左']=1,['颜色_绿']=-16711936,['颜色_红']=-65536}
E['引擎']={
 ['取按键事件']=function(self,k) return pressed_state end,
 ['取当前时间']=function() return 1000 end,
}
E['SETA']=function(c,a) return c end
E['Q__']={
 ['创建精灵']=function(img,x,y,w,h)
  local sp={img=img,rx=x,ry=y,rw=w,rh=h,destroyed=false}
  sp['置颜色']=function(c) sp.color=c end
  sp['显示_高级']=function(dx,dy,ang,sx,sy)
   table.insert(sprite_events,{kind='draw',rx=x,ry=y,rw=w,rh=h,x=dx,y=dy,sx=sx,sy=sy})
  end
  sp['销毁']=function() sp.destroyed=true; table.insert(sprite_events,{kind='destroy',rx=x}) end
  return sp
 end
}
E['__Res']=function(kind,name)
 if kind==2 then
  return {
   ['解析']=function(text,w,h) return {text=text} end,
   ['取宽度']=function(text,w) return #text*7 end,
   ['取高度']=function(text,w) return 14 end,
   ['显示配置']=function(layout,x,y,col,ol)
    table.insert(draw_calls,{text=layout.text,x=x,y=y,col=col,ol=ol})
   end,
  }
 end
 return {img=name}
end

local function make_slider(name,x,y,val)
 local pos_val=val
 local obj={
  ['取刻度']=function() return pos_val end,
  ['置位置']=function(px,py) end,
  ['显示']=function() end,
 }
 return {['名称']=name,['x']=x,['y']=y,['对象']=obj,set_val=function(v) pos_val=v end}
end

local raw_btn_draws={}
local function make_win(id,name,ctrls)
 local win={['控件组']=ctrls,['坐标']={x=100,y=50}}
 win['增加控件']=function(self,t,cname,x,y,z,w,h,txt,skin,cfg,cbs)
  local cb=cbs[1]()
  local obj={
   ['显示']=function(dx,dy,sx,sy,ang,col,alpha)
    table.insert(raw_btn_draws,{dx=dx,dy=dy,col=col,alpha=alpha})
   end,
   ['是否有焦点']=function() return hover_state end,
   ['销毁']=function() end,
  }
  table.insert(self['控件组'],{['名称']=cname,['x']=x,['y']=y,['w']=w,['h']=h,['可视']=true,['对象']=obj,_cb=cb})
 end
 return win
end

local hp_s=make_slider('加红滑块条',19,168,35)
local mp_s=make_slider('加蓝滑块条',19,228,60)
local merc_exp=make_slider('佣兵经验滑块条',11,101,45)
local merc_hp=make_slider('佣兵加红滑块条',11,160,40)
local merc_mp=make_slider('佣兵加蓝滑块条',11,219,30)
local sys_win=make_win(561,'系统窗口',{hp_s,mp_s})
local merc_win=make_win(569,'佣兵设置',{merc_exp,merc_hp,merc_mp})
S['取窗口对象']=function(id)
 if id==561 then return sys_win end
 if id==569 then return merc_win end
end

-- 1. Slider displays on Hero Assist & Mercenary Settings
U['主角MAXHP']=2400
U['主角MAXMP']=1000
U['佣兵对象']={['属性']={['最大生命值']=1800,['最大法力值']=500}}
assert(S.__gm_sync_save_btn_v342())
assert(S.__gm_sync_slider_labels_v426())

draw_calls={}
hp_s['对象']['置位置'](119,218)
hp_s['对象']['显示']()
mp_s['对象']['置位置'](119,278)
mp_s['对象']['显示']()
assert(draw_calls[1].text=='35% 840' and draw_calls[1].x>=307 and draw_calls[1].y>218, draw_calls[1].text)
assert(draw_calls[2].text=='60% 600' and draw_calls[2].x>=307 and draw_calls[2].y>278, draw_calls[2].text)

-- Overflow -> 2 lines when text width > 67 (10+ chars * 7 = 70 > 67)
U['主角MAXHP']=1234567
hp_s.set_val(50)
draw_calls={}
hp_s['对象']['显示']()
assert(#draw_calls==2 and draw_calls[1].text=='50%' and draw_calls[2].text=='617283')
assert(draw_calls[1].y==217 and draw_calls[2].y==228)

-- Mercenary sliders (active + absent fallback)
draw_calls={}
merc_exp['对象']['置位置'](211,151)
merc_exp['对象']['显示']()
merc_hp['对象']['置位置'](211,210)
merc_hp['对象']['显示']()
merc_mp['对象']['置位置'](211,269)
merc_mp['对象']['显示']()
assert(draw_calls[1].text=='45%' and draw_calls[1].x>=355)
assert(draw_calls[2].text=='40% 720')
assert(draw_calls[3].text=='30% 150')

U['佣兵对象']=nil
draw_calls={}
merc_hp['对象']['显示']()
merc_mp['对象']['显示']()
assert(draw_calls[1].text=='40%' and draw_calls[2].text=='30%')

-- 2. Rate button 3-slice appearance & toggle + INI persistence
local rate_ctrl=sys_win['控件组'][3]
assert(rate_ctrl['名称']=='测试倍率按钮_v394')
assert(rate_ctrl.x==165 and rate_ctrl.y==348 and rate_ctrl.w==70 and rate_ctrl.h==25)

draw_calls={}
sprite_events={}
raw_btn_draws={}
rate_ctrl['对象']['显示'](265,398,1,1,0,-1,1)
assert(#raw_btn_draws==1 and raw_btn_draws[1].alpha==0 and raw_btn_draws[1].col==0)
assert(#sprite_events==3)
assert(sprite_events[1].rx==0 and sprite_events[1].rw==16 and sprite_events[1].x==265)
assert(sprite_events[2].rx==8 and sprite_events[2].rw==18 and sprite_events[2].x==281)
assert(sprite_events[3].rx==60 and sprite_events[3].rw==20 and sprite_events[3].x==315)
assert(draw_calls[1].text=='倍率：关' and draw_calls[1].col==-1)

hover_state=true; pressed_state=true
sprite_events={}
rate_ctrl['对象']['显示'](265,398,1,1,0,-1,1)
assert(sprite_events[1].y==399)
hover_state=false; pressed_state=false

-- Toggle ON -> persists '1' to GameDate/归梦_0.dat
assert(S.__gm_test_rates_v394('drop',10)==nil)
rate_ctrl._cb.Main()
assert(sound_plays==1)
assert(ini_store['GameDate/归梦_0.dat']['Guimeng']['TestRates']=='1')
assert(S.__gm_test_rates_v394('drop',10)==1)
assert(S.__gm_test_rates_v394('exp',100)==5000)

-- Story isolation
U['版本选择']='前尘忆梦'
assert(S.__gm_test_rates_v394('drop',10)==nil)
assert(S.__gm_sync_save_btn_v342())
assert(rate_ctrl['可视']==false)
U['版本选择']='来世续缘'

-- Destroy cleanup
sprite_events={}
rate_ctrl['对象']['销毁']()
assert(#sprite_events==3 and sprite_events[1].kind=='destroy')

-- Toggle OFF -> persists '0'
rate_ctrl._cb.Main()
assert(ini_store['GameDate/归梦_0.dat']['Guimeng']['TestRates']=='0')
assert(S.__gm_test_rates_v394('drop',10)==nil)
print('PASS_V426')
"""


def run_eval_only(runtime_src, base_bytes, data, report):
    # 1. Full-chunk syntax & LuaJIT local-limit check (handling legacy repeat..until & [[...]] cleanly in-memory)
    rt_norm = re.sub(r'\[\[(.*?)\]\]', lambda m: repr(m.group(1)), runtime_src, flags=re.S)
    orig_parse_stmt = lua51_eval.Parser.parse_stmt

    def patched_parse_stmt(self):
        t, v, _ = self.cur()
        if t == 'KW' and v == 'repeat':
            self.pos += 1
            body = self.parse_block({'until'})
            self.expect('KW', 'until')
            cond = self.parse_exp()
            return ('repeat', cond, body)
        return orig_parse_stmt(self)

    lua51_eval.Parser.parse_stmt = patched_parse_stmt
    try:
        full_check = syntax_check(rt_norm)
    finally:
        lua51_eval.Parser.parse_stmt = orig_parse_stmt
    assert full_check['ast_ok'] is True and full_check['max_locals'] <= 198, full_check

    for ch in runtime_src:
        b = ch.encode('gbk')
        assert not (len(b) == 2 and b[1] == 0x5C), f'GBK 0x5C hazard: {ch!r}'

    # 2. Verify hook wiring in pickup_frame and boot init
    assert (
        "  if save_btn_state_v342.last_laishi~=cur_laishi or (cur_laishi and not save_btn_state_v342.btn_installed) then\n"
        "   pcall(sync_save_btn_v342)\n"
        "  end\n"
        "  if type(S.__gm_sync_slider_labels_v426)=='function' then pcall(S.__gm_sync_slider_labels_v426) end\n"
    ) in runtime_src
    assert (
        " pcall(sync_gem_split_v330,false)\n"
        " pcall(sync_save_btn_v342)\n"
        " if type(S.__gm_sync_test_rates_v426)=='function' then pcall(S.__gm_sync_test_rates_v426) end\n"
        " if type(S.__gm_sync_slider_labels_v426)=='function' then pcall(S.__gm_sync_slider_labels_v426) end\n"
    ) in runtime_src

    # 3. Extract the exact v1.426 runtime section and syntax-check it with unmodified lua51_eval
    start = runtime_src.index(' local function sync_save_btn_v342()')
    end = runtime_src.index(' -- Constant tables hoisted once (zero per-call allocation)')
    snippet = (
        "local S = ...\n"
        "local G_ROOT = _G\n"
        "local function get_U() return _G.Ux雌 end\n"
        "local function is_laishi() local u=get_U() return type(u)=='table' and u.版本选择=='来世续缘' end\n"
        "local function get_env_val(k) return _G[k] end\n"
        "local function get_wh_win(name)\n"
        " if type(S.取窗口对象)=='function' then\n"
        "  if name=='系统窗口' then return S.取窗口对象(561) end\n"
        "  if name=='佣兵设置' then return S.取窗口对象(569) end\n"
        " end\n"
        " return nil\n"
        "end\n"
        "local function call_proxy_method(obj,m,...)\n"
        " if type(obj)=='table' and type(obj[m])=='function' then return obj[m](obj,...) end\n"
        "end\n"
        "local save_btn_state_v342 = {}\n"
        + runtime_src[start:end]
        + "\npcall(sync_save_btn_v342)\n"
        "if type(S.__gm_sync_test_rates_v426)=='function' then pcall(S.__gm_sync_test_rates_v426) end\n"
        "if type(S.__gm_sync_slider_labels_v426)=='function' then pcall(S.__gm_sync_slider_labels_v426) end\n"
    )
    syntax_check(snippet)

    ini_store = {}

    def new_env():
        env = make_env(story='来世续缘')
        ev, S, U, G = env['ev'], env['S'], env['U'], env['ev'].G.rawget('Gly独')
        core = ev.G.rawget('核心')
        if core is None:
            core = LuaTable()
            ev.G.rawset('核心', core)
        core.rawset('读配置项', lambda path, sec, key: ini_store.get(path, {}).get(sec, {}).get(key, ''))
        core.rawset('写配置项', lambda path, sec, key, val: ini_store.setdefault(path, {}).setdefault(sec, {}).__setitem__(key, str(val)) or True)
        ev.G.rawset('是否为调试版', lambda: False)
        U.rawset('金轮法王', lambda: 0)
        U.rawset('主角MAXHP', 2400)
        U.rawset('主角MAXMP', 1000)
        sound_plays = [0]
        U.rawset('游戏音效', LuaTable({'按键音效1': LuaTable({'播放': lambda self=None: sound_plays.__setitem__(0, sound_plays[0] + 1)})}))
        U.rawset('佣兵对象', LuaTable({'属性': LuaTable({'最大生命值': 1800, '最大法力值': 500})}))
        ev.G.rawset('FXru胃啪', LuaTable({'HP': 2400, '最大生命值': 2400, '最大法力值': 1000}))

        draw_calls = []
        sprite_events = []
        raw_btn_draws = []

        def make_sprite(img, x, y, w, h):
            sp = LuaTable({'img': img, 'rx': x, 'ry': y, 'rw': w, 'rh': h})
            sp.rawset('置颜色', lambda c: sp.rawset('color', c))
            sp.rawset('显示_高级', lambda dx, dy, ang, sx, sy: sprite_events.append(
                ('draw', x, y, w, h, dx, dy, sx, sy)))
            sp.rawset('销毁', lambda: sprite_events.append(('destroy', x)))
            return sp

        ev.G.rawset('Q__', LuaTable({'创建精灵': make_sprite}))

        def res_fn(kind, name, *args):
            if kind == 2:
                return LuaTable({
                    '解析': lambda text, w, h: LuaTable({'text': text}),
                    '取宽度': lambda text, w: len(text) * 7,
                    '取高度': lambda text, w: 14,
                    '显示配置': lambda layout, x, y, col, ol: draw_calls.append(
                        (layout.rawget('text'), x, y, col, ol)),
                })
            return LuaTable({'img': name})

        ev.G.rawset('__Res', res_fn)
        return env, ev, S, U, G, draw_calls, sprite_events, raw_btn_draws, sound_plays

    def make_slider(name, x, y, val):
        st = {'v': val}
        obj = LuaTable({
            '取刻度': lambda: st['v'],
            '置位置': lambda px, py: None,
            '显示': lambda: None,
        })
        return LuaTable({'名称': name, 'x': x, 'y': y, '对象': obj}), st

    def make_win(ctrls, env_ref, raw_btn_draws):
        win = LuaTable({'控件组': LuaTable(ctrls), '坐标': LuaTable({'x': 100, 'y': 50})})

        def add_ctrl(self, t, cname, x, y, z, w, h, txt, skin, cfg, cbs):
            cb = cbs.rawget(1)()
            obj = LuaTable({
                '显示': lambda dx, dy, sx, sy, ang, col, alpha: raw_btn_draws.append((dx, dy, col, alpha)),
                '是否有焦点': lambda: env_ref['hovered'][0],
                '销毁': lambda: None,
            })
            grp = self.rawget('控件组')
            grp.rawset(grp.length() + 1, LuaTable({
                '名称': cname, 'x': x, 'y': y, 'w': w, 'h': h, '可视': True, '对象': obj, '_cb': cb,
            }))

        win.rawset('增加控件', add_ctrl)
        return win

    # Boot 1: verify sliders, 3-slice button, INI write ('1'), and 200x hoisted loop
    env, ev, S, U, G, draw_calls, sprite_events, raw_btn_draws, sound_plays = new_env()
    hp_s, hp_st = make_slider('加红滑块条', 19, 168, 35)
    mp_s, mp_st = make_slider('加蓝滑块条', 19, 228, 60)
    m_exp, m_exp_st = make_slider('佣兵经验滑块条', 11, 101, 45)
    m_hp, m_hp_st = make_slider('佣兵加红滑块条', 11, 160, 40)
    m_mp, m_mp_st = make_slider('佣兵加蓝滑块条', 11, 219, 30)

    sys_win = make_win([hp_s, mp_s], env, raw_btn_draws)
    merc_win = make_win([m_exp, m_hp, m_mp], env, raw_btn_draws)
    win539 = env['win539']
    S.rawset('取窗口对象', lambda wid: win539 if wid == 539 else (sys_win if wid == 561 else (merc_win if wid == 569 else None)))

    # Hoist loadstring once for Boot 1
    ev.G.get('loadstring')(snippet)(S)

    assert S.rawget('__gm_sync_save_btn_v342')() is True
    assert S.rawget('__gm_sync_slider_labels_v426')() is True

    draw_calls.clear()
    hp_s.rawget('对象').rawget('置位置')(119, 218)
    hp_s.rawget('对象').rawget('显示')()
    mp_s.rawget('对象').rawget('置位置')(119, 278)
    mp_s.rawget('对象').rawget('显示')()
    assert draw_calls[0][0] == '35% 840' and draw_calls[0][1] >= 307 and draw_calls[0][2] > 218, draw_calls[0]
    assert draw_calls[1][0] == '60% 600' and draw_calls[1][1] >= 307 and draw_calls[1][2] > 278, draw_calls[1]

    # Overflow -> 2 lines
    U.rawset('主角MAXHP', 1234567)
    hp_st['v'] = 50
    draw_calls.clear()
    hp_s.rawget('对象').rawget('显示')()
    assert len(draw_calls) == 2 and draw_calls[0][0] == '50%' and draw_calls[1][0] == '617283', draw_calls
    assert draw_calls[0][2] == 217 and draw_calls[1][2] == 228, draw_calls

    # Mercenary sliders + absent mercenary fallback
    draw_calls.clear()
    m_exp.rawget('对象').rawget('置位置')(211, 151)
    m_exp.rawget('对象').rawget('显示')()
    m_hp.rawget('对象').rawget('置位置')(211, 210)
    m_hp.rawget('对象').rawget('显示')()
    m_mp.rawget('对象').rawget('置位置')(211, 269)
    m_mp.rawget('对象').rawget('显示')()
    assert draw_calls[0][0] == '45%' and draw_calls[0][1] >= 355, draw_calls[0]
    assert draw_calls[1][0] == '40% 720', draw_calls[1]
    assert draw_calls[2][0] == '30% 150', draw_calls[2]

    U.rawset('佣兵对象', None)
    draw_calls.clear()
    m_hp.rawget('对象').rawget('显示')()
    m_mp.rawget('对象').rawget('显示')()
    assert draw_calls[0][0] == '40%' and draw_calls[1][0] == '30%', draw_calls

    # 3-slice rate button geometry & draw
    rate_ctrl = sys_win.rawget('控件组').rawget(3)
    assert rate_ctrl.rawget('名称') == '测试倍率按钮_v394'
    assert (rate_ctrl.rawget('x'), rate_ctrl.rawget('y'), rate_ctrl.rawget('w'), rate_ctrl.rawget('h')) == (165, 348, 70, 25)
    draw_calls.clear(); sprite_events.clear(); raw_btn_draws.clear()
    rate_ctrl.rawget('对象').rawget('显示')(265, 398, 1, 1, 0, -1, 1)
    assert raw_btn_draws == [(265, 398, 0, 0)], raw_btn_draws
    assert [(e[0], e[1], e[3], e[5]) for e in sprite_events] == [
        ('draw', 0, 16, 265), ('draw', 8, 18, 281), ('draw', 60, 20, 315)
    ], sprite_events
    assert draw_calls[0][0] == '倍率：关' and draw_calls[0][3] == -1, draw_calls[0]

    # Hover + pressed 1px offset
    env['hovered'][0] = True
    env['mouse_left'][0] = True
    sprite_events.clear()
    rate_ctrl.rawget('对象').rawget('显示')(265, 398, 1, 1, 0, -1, 1)
    assert sprite_events[0][6] == 399, sprite_events[0]
    env['hovered'][0] = False
    env['mouse_left'][0] = False

    # Toggle ON -> writes '1' to INI
    assert S.rawget('__gm_test_rates_v394')('drop', 10) is None
    rate_ctrl.rawget('_cb').rawget('Main')()
    assert sound_plays[0] == 1
    assert ini_store['GameDate/归梦_0.dat']['Guimeng']['TestRates'] == '1'
    assert S.rawget('__gm_test_rates_v394')('drop', 10) == 1
    assert S.rawget('__gm_test_rates_v394')('exp', 100) == 5000

    # Boot 2 (fresh runtime without opening settings window!) -> loads '1' automatically
    env2, ev2, S2, U2, *_ = new_env()
    ev2.G.get('loadstring')(snippet)(S2)
    assert S2.rawget('__gm_test_rates_v394')('drop', 10) == 1
    assert S2.rawget('__gm_test_rates_v394')('exp', 100) == 5000

    # Story isolation + destroy + toggle OFF -> writes '0'
    U.rawset('版本选择', '前尘忆梦')
    assert S.rawget('__gm_test_rates_v394')('drop', 10) is None
    assert S.rawget('__gm_sync_save_btn_v342')() is True
    assert rate_ctrl.rawget('可视') is False
    U.rawset('版本选择', '来世续缘')

    sprite_events.clear()
    rate_ctrl.rawget('对象').rawget('销毁')()
    assert sprite_events == [('destroy', 0), ('destroy', 8), ('destroy', 60)], sprite_events

    rate_ctrl.rawget('_cb').rawget('Main')()
    assert ini_store['GameDate/归梦_0.dat']['Guimeng']['TestRates'] == '0'
    assert S.rawget('__gm_test_rates_v394')('drop', 10) is None

    # Boot 3 -> loads '0' cleanly
    env3, ev3, S3, U3, *_ = new_env()
    ev3.G.get('loadstring')(snippet)(S3)
    assert S3.rawget('__gm_test_rates_v394')('drop', 10) is None

    # Account-specific config path check when non-debug & 金轮法王() ~= 0
    U.rawset('金轮法王', lambda: 1)
    G.rawset('账号信息', LuaTable({'账号名称': 'heroA'}))
    rate_ctrl.rawget('_cb').rawget('Main')()
    assert ini_store['GameDate/heroA_0.dat']['Guimeng']['TestRates'] == '1'
    U.rawset('金轮法王', lambda: 0)

    # 200x hoisted repetition loop (reusing already-compiled runtime in env)
    for i in range(200):
        hp_st['v'] = i % 101
        U.rawset('主角MAXHP', 1000 + i * 10)
        draw_calls.clear()
        hp_s.rawget('对象').rawget('置位置')(119 + (i % 5), 218)
        hp_s.rawget('对象').rawget('显示')()
        expected_t = ((1000 + i * 10) * (i % 101)) // 100
        assert draw_calls[0][0] == f"{i % 101}% {expected_t}"

    summary = 'PASS lua51_eval: 5 sliders, 2-line wrap, 3-slice rate button, INI persistence, 200x loop'
    print(summary)
    report.write_text(json.dumps({
        'version': 'v1.426',
        'base_sha256': BASE_SHA,
        'sha256': sha256(data).hexdigest(),
        'bytes': len(data),
        'scope': 'Hero/Mercenary slider ratio & max display, 3-slice rate button fix, TestRates INI persistence',
        'verification_mode': 'python_lua51_eval_windows',
        'native_luajit_x86': False,
        'live_gameplay_test': False,
        'bytecode_unchanged': True,
        'register_gaps_v406': 0,
        'lua51_eval': summary,
    }, indent=2) + '\n', encoding='utf-8')


def verify(resource, runtime, report, eval_only=False):
    old_data, before, original, _ = embedded(BASE, OLD.decode())
    data, after, modules, source = embedded(resource, NEW.decode())
    assert sha256(old_data).hexdigest() == BASE_SHA
    assert data[-10:] == old_data[-10:]
    assert [i for i in range(before.protos[0].nkgc)
            if before.protos[0].gc(i) != after.protos[0].gc(i)] == [12, 14]
    for mid in (12, 14):
        for old, new in zip(original[mid].protos, modules[mid].protos, strict=True):
            assert (old.bc, old.frame, old.uv) == (new.bc, new.frame, new.uv)
        caps = captures(modules[mid])
        for p, cap in zip(modules[mid].protos, caps, strict=True):
            assert list(Flow(p, cap).gaps(Flow(p, cap).missing())) == [], (mid, p.idx)

    runtime_src = source.decode('gbk')
    if eval_only or runtime is None:
        return run_eval_only(runtime_src, old_data, data, report)

    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('function() return exits end\nend', 'function() return exits end,E\nend')
    with TemporaryDirectory(prefix='guimeng-v426-') as folder:
        work = Path(folder)
        (work / 'new.res').write_bytes(data)
        (work / 'new.lua').write_bytes(source)
        (work / 'verify.lua').write_bytes((boot + '\n' + LUA_CASES).encode('gbk'))
        result = run([str(runtime.resolve()), 'verify.lua'], cwd=work, check=True, timeout=35, capture_output=True)
        output = result.stdout.decode('gbk').strip()
        assert output.startswith('PASS_V426'), output
        print(output)
    report.write_text(json.dumps({
        'version': 'v1.426', 'base_sha256': BASE_SHA, 'sha256': sha256(data).hexdigest(),
        'bytes': len(data), 'scope': 'Hero/Mercenary slider ratio & max display, 3-slice rate button fix, TestRates INI persistence',
        'lua_jit_x86': output, 'live_gameplay_test': False,
    }, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--runtime', type=Path, default=None)
    parser.add_argument('--eval-only', action='store_true')
    parser.add_argument('--report', type=Path, default=HERE.parent / 'docs' / 'reports' / 'validation_v426.json')
    args = parser.parse_args()
    verify(args.resource, args.runtime, args.report, eval_only=args.eval_only)
