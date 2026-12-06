"""Verify v1.427 slider potion tier tick marks, hover tooltips, and v1.426 regressions."""

from argparse import ArgumentParser
from hashlib import sha256
import json
import math
from pathlib import Path
import re
from subprocess import run
from tempfile import TemporaryDirectory

import lua51_eval
from lua51_eval import LuaTable, syntax_check
from patch_v427 import BASE, BASE_SHA, HERE, NEW, OLD, OUTPUT
from register_gaps_v406 import Flow, captures
from test_v300 import make_env
from test_v375 import embedded


POTIONS_HP = [
    ('金创药(小)', 30, 0.2, False),
    ('金创药(中)', 70, 0.5, False),
    ('金创药(大)', 110, 1, False),
    ('金创药(特)', 170, 1.5, False),
    ('金创药(特大)', 200, 2, False),
    ('太阳水', 70, 1, True),
    ('强效太阳水', 110, 1, True),
    ('万年雪霜', 170, 1, True),
]
POTIONS_MP = [
    ('魔法药(小)', 40, 0.2, False),
    ('魔法药(中)', 110, 0.5, False),
    ('魔法药(大)', 180, 1, False),
    ('魔法药(特)', 250, 1.5, False),
    ('魔法药(特大)', 300, 2, False),
    ('太阳水', 110, 1, True),
    ('强效太阳水', 180, 1, True),
    ('万年雪霜', 250, 1, True),
]

COL_SHADOW = 1879048192
COL_HP = -385914776
COL_MP = -395784961
COL_COMP = -251668736


def py_effective_heal(base, factor, qi_lvl, eq_bonus):
    val = base
    if qi_lvl is not None:
        val += math.ceil(base * ((qi_lvl + 2) / 10))
    return val + math.ceil(eq_bonus * factor)


def py_expected_ticks(potions, mv, cw, qi_lvl, eq_bonus, sx_pos):
    travel = max(1, cw - 8)
    norm_offs, comp_offs = [], []
    norm_seen, comp_seen = set(), set()
    for _, base, factor, comp in potions:
        heal = py_effective_heal(base, factor, qi_lvl, eq_bonus)
        if 0 < heal < mv:
            pct_exact = (mv - heal) * 100 / mv
            off_x = 4 + math.floor(travel * pct_exact / 100 + 0.5)
            off_x = max(4, min(cw - 5, off_x))
            if comp:
                if off_x not in comp_seen:
                    comp_seen.add(off_x)
                    comp_offs.append(off_x)
            else:
                if off_x not in norm_seen:
                    norm_seen.add(off_x)
                    norm_offs.append(off_x)
    return [sx_pos + o for o in norm_offs], [sx_pos + o for o in comp_offs]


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
local tip_calls={}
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
E['Ae冻集']={['屏幕宽度']=800,['屏幕高度']=600,['鼠标_屏幕坐标']={x=250,y=240}}
S['气泡提示']=function(text,a,w,x,y,...)
 table.insert(tip_calls,{text=text,w=w,x=x,y=y})
end
E['Q__']={
 ['创建精灵']=function(img,x,y,w,h)
  local sp={img=img,rx=x,ry=y,rw=w,rh=h,destroyed=false,color=nil}
  sp['置颜色']=function(c) sp.color=c end
  sp['显示_高级']=function(dx,dy,ang,sx,sy)
   table.insert(sprite_events,{kind='draw',img=img,rx=x,ry=y,rw=w,rh=h,x=dx,y=dy,sx=sx,sy=sy,color=sp.color})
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

local slider_orig_draws=0
local slider_focus={}
local function make_slider(name,x,y,w,val)
 local pos_val=val
 local obj={
  ['取刻度']=function() return pos_val end,
  ['置位置']=function(px,py) end,
  ['更新']=function() end,
  ['是否有焦点']=function() return slider_focus[name]==true end,
  ['显示']=function() slider_orig_draws=slider_orig_draws+1 end,
 }
 return {['名称']=name,['x']=x,['y']=y,['宽']=w,['对象']=obj,set_val=function(v) pos_val=v end}
end

local function make_win(id,name,ctrls)
 local win={['控件组']=ctrls,['坐标']={x=100,y=50}}
 win['增加控件']=function(self,t,cname,x,y,z,w,h,txt,skin,cfg,cbs)
  local cb=cbs[1]()
  local obj={
   ['显示']=function(dx,dy,sx,sy,ang,col,alpha) end,
   ['是否有焦点']=function() return hover_state end,
   ['销毁']=function() end,
  }
  table.insert(self['控件组'],{['名称']=cname,['x']=x,['y']=y,['w']=w,['h']=h,['可视']=true,['对象']=obj,_cb=cb})
 end
 return win
end

local hp_s=make_slider('加红滑块条',19,168,182,35)
local mp_s=make_slider('加蓝滑块条',19,228,182,60)
local merc_exp=make_slider('佣兵经验滑块条',11,101,138,45)
local merc_hp=make_slider('佣兵加红滑块条',11,160,138,40)
local merc_mp=make_slider('佣兵加蓝滑块条',11,219,138,30)
local sys_win=make_win(561,'系统窗口',{hp_s,mp_s})
local merc_win=make_win(569,'佣兵设置',{merc_exp,merc_hp,merc_mp})
S['取窗口对象']=function(id)
 if id==561 then return sys_win end
 if id==569 then return merc_win end
end

U['主角MAXHP']=1000
U['主角MAXMP']=1000
U['主角红恢复量']=40
U['主角蓝恢复量']=0
U['啾啾啵啵']=function() return {['技能']={['运气术']={[1]=3}}} end
U['佣兵对象']={['属性']={['最大生命值']=1000,['最大法力值']=500,['红恢复量']=40,['蓝恢复量']=20}}
assert(S.__gm_sync_save_btn_v342())
assert(S.__gm_sync_slider_labels_v426())

-- Verify Hero HP ticks drawn before orig_draw
sprite_events={}
slider_orig_draws=0
hp_s['对象']['置位置'](119,218)
hp_s['对象']['显示']()
assert(slider_orig_draws==1 and #sprite_events>0)
-- Verify hover tooltip
tip_calls={}
hp_s['对象']['更新']()
assert(#tip_calls==0)
slider_focus['加红滑块条']=true
hp_s['对象']['更新']()
assert(#tip_calls==1)
assert(string.find(tip_calls[1].text,'金创药%(大%): %+205 %-> 79%%'))
assert(string.find(tip_calls[1].text,'万年雪霜: %+295 %-> 70%%'))
assert(string.find(tip_calls[1].text,'运气术Lv3%(%+50%%%) 红恢复%+40'))
slider_focus['加红滑块条']=false
print('PASS_V427')
"""


def run_eval_only(runtime_src, base_bytes, data, report):
    # 1. Full-chunk syntax & LuaJIT local-limit check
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

    # 2. Extract the exact v1.427 runtime section and syntax-check it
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
        tbl = ev.G.get('table')
        if tbl.rawget('concat') is None:
            tbl.rawset('concat', lambda t, sep='': sep.join(str(t.rawget(i)) for i in range(1, t.length() + 1)))
        U.rawset('金轮法王', lambda: 0)
        U.rawset('主角MAXHP', 2400)
        U.rawset('主角MAXMP', 1000)
        U.rawset('主角红恢复量', 0)
        U.rawset('主角蓝恢复量', 0)
        hero_skill_state = {'qi': None}
        U.rawset('啾啾啵啵', lambda: LuaTable({
            '技能': LuaTable({'运气术': LuaTable({1: hero_skill_state['qi']}) if hero_skill_state['qi'] is not None else None})
        }))
        sound_plays = [0]
        U.rawset('游戏音效', LuaTable({'按键音效1': LuaTable({'播放': lambda self=None: sound_plays.__setitem__(0, sound_plays[0] + 1)})}))
        U.rawset('佣兵对象', LuaTable({'属性': LuaTable({'最大生命值': 1800, '最大法力值': 500, '红恢复量': 0, '蓝恢复量': 0})}))
        ev.G.rawset('FXru胃啪', LuaTable({'HP': 2400, '最大生命值': 2400, '最大法力值': 1000}))

        draw_calls = []
        sprite_events = []
        raw_btn_draws = []
        tip_calls = []

        ev.G.rawset('Ae冻集', LuaTable({
            '屏幕宽度': 800,
            '屏幕高度': 600,
            '鼠标_屏幕坐标': LuaTable({'x': 250, 'y': 240}),
        }))
        S.rawset('气泡提示', lambda text, a, w, x, y, *rest: tip_calls.append((text, w, x, y)))

        def make_sprite(img, x, y, w, h):
            sp = LuaTable({'img': img, 'rx': x, 'ry': y, 'rw': w, 'rh': h})
            sp.rawset('置颜色', lambda c: sp.rawset('color', c))
            sp.rawset('显示_高级', lambda dx, dy, ang, sx, sy: sprite_events.append(
                ('draw', img, x, y, w, h, dx, dy, sx, sy, sp.rawget('color'))))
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
        return env, ev, S, U, G, hero_skill_state, draw_calls, sprite_events, raw_btn_draws, tip_calls, sound_plays

    def make_slider(name, x, y, w, val, sprite_events):
        st = {'v': val, 'focus': False, 'orig_draws': 0}

        def orig_draw():
            st['orig_draws'] += 1
            sprite_events.append(('orig_draw', name))

        obj = LuaTable({
            '取刻度': lambda: st['v'],
            '置位置': lambda px, py: None,
            '更新': lambda: None,
            '是否有焦点': lambda: st['focus'],
            '显示': orig_draw,
        })
        return LuaTable({'名称': name, 'x': x, 'y': y, '宽': w, '对象': obj}), st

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

    env, ev, S, U, G, hero_skill_state, draw_calls, sprite_events, raw_btn_draws, tip_calls, sound_plays = new_env()
    hp_s, hp_st = make_slider('加红滑块条', 19, 168, 182, 35, sprite_events)
    mp_s, mp_st = make_slider('加蓝滑块条', 19, 228, 182, 60, sprite_events)
    m_exp, m_exp_st = make_slider('佣兵经验滑块条', 11, 101, 138, 45, sprite_events)
    m_hp, m_hp_st = make_slider('佣兵加红滑块条', 11, 160, 138, 40, sprite_events)
    m_mp, m_mp_st = make_slider('佣兵加蓝滑块条', 11, 219, 138, 30, sprite_events)

    sys_win = make_win([hp_s, mp_s], env, raw_btn_draws)
    merc_win = make_win([m_exp, m_hp, m_mp], env, raw_btn_draws)
    win539 = env['win539']
    S.rawset('取窗口对象', lambda wid: win539 if wid == 539 else (sys_win if wid == 561 else (merc_win if wid == 569 else None)))

    # Hoist loadstring once
    ev.G.get('loadstring')(snippet)(S)
    assert S.rawget('__gm_sync_save_btn_v342')() is True
    assert S.rawget('__gm_sync_slider_labels_v426')() is True

    hp_s.rawget('对象').rawget('置位置')(119, 218)
    mp_s.rawget('对象').rawget('置位置')(119, 278)
    m_exp.rawget('对象').rawget('置位置')(211, 151)
    m_hp.rawget('对象').rawget('置位置')(211, 210)
    m_mp.rawget('对象').rawget('置位置')(211, 269)

    # 3. Verify Hero HP & MP ticks across 运气术 (nil, 0, 3, 5) + 红/蓝恢复量 (0, 40, 100)
    for qi_lvl, eq_hp, eq_mp, max_hp, max_mp in [
        (None, 0, 0, 1000, 1000),
        (0, 40, 20, 1000, 800),
        (3, 40, 100, 1000, 1200),
        (5, 100, 100, 600, 600),
    ]:
        hero_skill_state['qi'] = qi_lvl
        U.rawset('主角MAXHP', max_hp)
        U.rawset('主角MAXMP', max_mp)
        U.rawset('主角红恢复量', eq_hp)
        U.rawset('主角蓝恢复量', eq_mp)

        sprite_events.clear()
        hp_s.rawget('对象').rawget('显示')()
        orig_idx = [i for i, e in enumerate(sprite_events) if e[0] == 'orig_draw'][0]
        norm_xs = [e[6] for e in sprite_events[:orig_idx] if e[10] == COL_HP]
        comp_xs = [e[6] for e in sprite_events[:orig_idx] if e[10] == COL_COMP]
        exp_norm, exp_comp = py_expected_ticks(POTIONS_HP, max_hp, 182, qi_lvl, eq_hp, 119)
        assert norm_xs == exp_norm, (qi_lvl, eq_hp, norm_xs, exp_norm)
        assert comp_xs == exp_comp, (qi_lvl, eq_hp, comp_xs, exp_comp)
        assert len(sprite_events) == orig_idx + 1, 'all ticks must draw strictly before orig_draw'

        sprite_events.clear()
        mp_s.rawget('对象').rawget('显示')()
        orig_idx = [i for i, e in enumerate(sprite_events) if e[0] == 'orig_draw'][0]
        norm_xs = [e[6] for e in sprite_events[:orig_idx] if e[10] == COL_MP]
        comp_xs = [e[6] for e in sprite_events[:orig_idx] if e[10] == COL_COMP]
        exp_norm, exp_comp = py_expected_ticks(POTIONS_MP, max_mp, 182, qi_lvl, eq_mp, 119)
        assert norm_xs == exp_norm, (qi_lvl, eq_mp, norm_xs, exp_norm)
        assert comp_xs == exp_comp, (qi_lvl, eq_mp, comp_xs, exp_comp)

    # 4. Verify Mercenary HP & MP ticks ignore Hero 运气术 & use merc.属性.红/蓝恢复量
    hero_skill_state['qi'] = 5
    U.rawset('主角红恢复量', 999)
    U.rawset('佣兵对象', LuaTable({'属性': LuaTable({'最大生命值': 1000, '最大法力值': 500, '红恢复量': 40, '蓝恢复量': 20})}))
    sprite_events.clear()
    m_hp.rawget('对象').rawget('显示')()
    orig_idx = [i for i, e in enumerate(sprite_events) if e[0] == 'orig_draw'][0]
    assert [e[6] for e in sprite_events[:orig_idx] if e[10] == COL_HP] == py_expected_ticks(POTIONS_HP, 1000, 138, None, 40, 211)[0]
    assert [e[6] for e in sprite_events[:orig_idx] if e[10] == COL_COMP] == py_expected_ticks(POTIONS_HP, 1000, 138, None, 40, 211)[1]

    sprite_events.clear()
    m_mp.rawget('对象').rawget('显示')()
    orig_idx = [i for i, e in enumerate(sprite_events) if e[0] == 'orig_draw'][0]
    assert [e[6] for e in sprite_events[:orig_idx] if e[10] == COL_MP] == py_expected_ticks(POTIONS_MP, 500, 138, None, 20, 211)[0]
    assert [e[6] for e in sprite_events[:orig_idx] if e[10] == COL_COMP] == py_expected_ticks(POTIONS_MP, 500, 138, None, 20, 211)[1]

    # 5. Hover tooltips: fire only when 是否有焦点() == true, never on 佣兵经验滑块条, edge clamping
    hero_skill_state['qi'] = 3
    U.rawset('主角MAXHP', 1000)
    U.rawset('主角红恢复量', 40)
    tip_calls.clear()
    hp_s.rawget('对象').rawget('更新')()
    m_exp.rawget('对象').rawget('更新')()
    assert len(tip_calls) == 0

    hp_st['focus'] = True
    hp_s.rawget('对象').rawget('更新')()
    assert len(tip_calls) == 1
    tip_text, tip_w, tip_x, tip_y = tip_calls[0]
    assert tip_w == 235 and tip_x == 262 and tip_y == 256, tip_calls[0]
    assert '运气术Lv3(+50%) 红恢复+40' in tip_text
    for pname, base, factor, _ in POTIONS_HP:
        heal = py_effective_heal(base, factor, 3, 40)
        assert f'{pname}: +{heal} -> ' in tip_text, (pname, heal, tip_text)
    assert '红线=金创药  黄短线=太阳水/雪霜' in tip_text
    hp_st['focus'] = False

    # Edge clamp check
    ev.G.rawget('Ae冻集').rawset('鼠标_屏幕坐标', LuaTable({'x': 700, 'y': 550}))
    m_mp_st['focus'] = True
    tip_calls.clear()
    m_mp.rawget('对象').rawget('更新')()
    assert len(tip_calls) == 1
    mtip, _, mtx, mty = tip_calls[0]
    assert mtx == 458 and mty == 408, tip_calls[0]
    assert '蓝恢复+20' in mtip and '运气术' not in mtip
    assert '魔法药(特大): +340 -> 32%' in mtip
    m_mp_st['focus'] = False

    # 6. v1.426 regression checks: right-side labels, absent merc fallback, 3-slice rate btn, INI persistence
    U.rawset('主角MAXHP', 2400)
    U.rawset('主角MAXMP', 1000)
    draw_calls.clear()
    hp_s.rawget('对象').rawget('显示')()
    mp_s.rawget('对象').rawget('显示')()
    assert draw_calls[0][0] == '35% 840' and draw_calls[1][0] == '60% 600', draw_calls

    U.rawset('佣兵对象', None)
    draw_calls.clear(); sprite_events.clear()
    m_hp.rawget('对象').rawget('显示')()
    assert draw_calls[0][0] == '40%'
    assert [e for e in sprite_events if e[0] == 'draw'] == []

    rate_ctrl = sys_win.rawget('控件组').rawget(3)
    rate_ctrl.rawget('_cb').rawget('Main')()
    assert ini_store['GameDate/归梦_0.dat']['Guimeng']['TestRates'] == '1'
    assert S.rawget('__gm_test_rates_v394')('drop', 10) == 1

    # 7. 200x hoisted repetition loop
    U.rawset('佣兵对象', LuaTable({'属性': LuaTable({'最大生命值': 1800, '最大法力值': 500, '红恢复量': 40, '蓝恢复量': 20})}))
    hp_st['focus'] = True
    for i in range(200):
        hp_st['v'] = i % 101
        U.rawset('主角MAXHP', 1000 + i * 10)
        draw_calls.clear(); sprite_events.clear(); tip_calls.clear()
        hp_s.rawget('对象').rawget('置位置')(119 + (i % 5), 218)
        hp_s.rawget('对象').rawget('更新')()
        hp_s.rawget('对象').rawget('显示')()
        expected_t = ((1000 + i * 10) * (i % 101)) // 100
        assert draw_calls[0][0] == f'{i % 101}% {expected_t}'
        assert len(tip_calls) == 1 and len(sprite_events) >= 2
    hp_st['focus'] = False

    summary = 'PASS lua51_eval: hero/merc potion ticks, qi+equip math, hover tooltips, v1.426 regressions, 200x loop'
    print(summary)
    report.write_text(json.dumps({
        'version': 'v1.427',
        'base_sha256': BASE_SHA,
        'sha256': sha256(data).hexdigest(),
        'bytes': len(data),
        'scope': 'Potion recovery tier tick marks + hover tooltips on Hero & Mercenary HP/MP sliders (plus compound-potion MP audit)',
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
    with TemporaryDirectory(prefix='guimeng-v427-') as folder:
        work = Path(folder)
        (work / 'new.res').write_bytes(data)
        (work / 'new.lua').write_bytes(source)
        (work / 'verify.lua').write_bytes((boot + '\n' + LUA_CASES).encode('gbk'))
        result = run([str(runtime.resolve()), 'verify.lua'], cwd=work, check=True, timeout=35, capture_output=True)
        output = result.stdout.decode('gbk').strip()
        assert output.startswith('PASS_V427'), output
        print(output)
    report.write_text(json.dumps({
        'version': 'v1.427', 'base_sha256': BASE_SHA, 'sha256': sha256(data).hexdigest(),
        'bytes': len(data), 'scope': 'Potion recovery tier tick marks + hover tooltips on Hero & Mercenary HP/MP sliders',
        'lua_jit_x86': output, 'live_gameplay_test': False,
    }, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--runtime', type=Path, default=None)
    parser.add_argument('--eval-only', action='store_true')
    parser.add_argument('--report', type=Path, default=HERE.parent / 'docs' / 'reports' / 'validation_v427.json')
    args = parser.parse_args()
    verify(args.resource, args.runtime, args.report, eval_only=args.eval_only)
