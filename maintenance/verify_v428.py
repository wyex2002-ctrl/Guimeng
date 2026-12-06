"""Verify v1.428 tooltip coordinates, nil-to-false checkbox fix with potions_v298.lua, and regressions."""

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
from patch_v428 import BASE, BASE_SHA, HERE, NEW, OLD, OUTPUT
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

local tip_calls={}
U['游戏音效']={['按键音效1']={['播放']=function() end}}
U['托管显示']={['屏幕提示']=function() end}
E['是否为调试版']=function() return false end
U['金轮法王']=function() return 0 end
E['L常量']={['键_鼠标左']=1,['颜色_绿']=-16711936,['颜色_红']=-65536}
E['引擎']={['取按键事件']=function() return false end,['取当前时间']=function() return 1000 end}
E['SETA']=function(c,a) return c end
E['Ae冻集']={['屏幕宽度']=800,['屏幕高度']=600,['鼠标_屏幕坐标']={x=250,y=240}}
S['气泡提示']=function(text,a,w,x,y,fixed,ox,oy,...)
 table.insert(tip_calls,{text=text,w=w,x=x,y=y,fixed=fixed,ox=ox,oy=oy})
end
E['Q__']={['创建精灵']=function(img,x,y,w,h)
 return {['置颜色']=function() end,['显示_高级']=function() end,['销毁']=function() end}
end}
E['__Res']=function(kind,name)
 if kind==2 then
  return {
   ['解析']=function(t) return {text=t} end,
   ['取宽度']=function(t) return #t*7 end,
   ['取高度']=function() return 14 end,
   ['显示配置']=function() end,
  }
 end
 return {img=name}
end

local slider_focus={}
local function make_slider(name,x,y,w,val)
 local obj={
  ['取刻度']=function() return val end,
  ['置位置']=function() end,
  ['更新']=function() end,
  ['是否有焦点']=function() return slider_focus[name]==true end,
  ['显示']=function() end,
 }
 return {['名称']=name,['x']=x,['y']=y,['宽']=w,['对象']=obj}
end

local function make_check(name,init_val)
 local st=init_val
 local obj={
  ['取状态']=function() return st end,
  ['置状态']=function(v) st=v end,
 }
 return setmetatable({['名称']=name,['对象']=obj},{
  __index=function(t,k) if k=='选中' then return obj['取状态']() end end,
  __newindex=function(t,k,v) if k=='选中' then obj['置状态'](v) else rawset(t,k,v) end end,
 })
end

local function make_win(id,name,ctrls)
 local win={['控件组']=ctrls,['坐标']={x=100,y=50}}
 win['增加控件']=function(self,t,cname,x,y,z,w,h,txt,skin,cfg,cbs)
  local cb=cbs[1]()
  local obj={['显示']=function() end,['是否有焦点']=function() return false end,['销毁']=function() end}
  table.insert(self['控件组'],{['名称']=cname,['x']=x,['y']=y,['w']=w,['h']=h,['可视']=true,['对象']=obj,_cb=cb})
 end
 return win
end

local hp_s=make_slider('加红滑块条',19,168,182,35)
local mp_s=make_slider('加蓝滑块条',19,228,182,60)
local c_hp=make_check('加红选择框',false)
local c_mp=make_check('加蓝选择框',false)
local mc_hp=make_check('佣兵加红选择框',true)
local mc_mp=make_check('佣兵加蓝选择框',nil)
local m_exp=make_slider('佣兵经验滑块条',11,101,138,45)
local m_hp=make_slider('佣兵加红滑块条',11,160,138,40)
local m_mp=make_slider('佣兵加蓝滑块条',11,219,138,30)
local sys_win=make_win(561,'系统窗口',{hp_s,mp_s,c_hp,c_mp})
local merc_win=make_win(569,'佣兵设置',{m_exp,m_hp,m_mp,mc_hp,mc_mp})
S['取窗口对象']=function(id)
 if id==561 then return sys_win end
 if id==569 then return merc_win end
end

U['主角MAXHP']=1000
U['主角MAXMP']=1000
U['佣兵对象']={['属性']={['最大生命值']=1000,['最大法力值']=500,['红恢复量']=0,['蓝恢复量']=0}}
assert(S.__gm_sync_save_btn_v342())
assert(S.__gm_sync_slider_labels_v426())

assert(mc_mp['选中']==false)
assert(mc_hp['选中']==true)
mc_mp['选中']=nil
assert(mc_mp['选中']==false)

slider_focus['加红滑块条']=true
hp_s['对象']['更新']()
assert(#tip_calls==1 and tip_calls[1].fixed==true and tip_calls[1].x==266 and tip_calls[1].y==256)
print('PASS_V428')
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

    # 2. Extract the exact v1.428 runtime section and syntax-check it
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

    potions_src = (HERE / 'potions_v298.lua').read_text(encoding='utf-8')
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
        tbl = ev.G.get('table')
        if tbl.rawget('concat') is None:
            tbl.rawset('concat', lambda t, sep='': sep.join(str(t.rawget(i)) for i in range(1, t.length() + 1)))
        if tbl.rawget('sort') is None:
            from functools import cmp_to_key
            def tbl_sort(t, cmp_fn=None):
                items = [t.rawget(i) for i in range(1, t.length() + 1)]
                if cmp_fn is not None:
                    items.sort(key=cmp_to_key(lambda a, b: -1 if cmp_fn(a, b) else 1))
                else:
                    items.sort()
                for idx, val in enumerate(items, 1):
                    t.rawset(idx, val)
            tbl.rawset('sort', tbl_sort)
        ev.G.rawset('是否为调试版', lambda: False)
        U.rawset('金轮法王', lambda: 0)
        U.rawset('主角MAXHP', 2400)
        U.rawset('主角MAXMP', 1000)
        U.rawset('主角HP', 2400)
        U.rawset('主角MP', 1000)
        U.rawset('主角红恢复量', 0)
        U.rawset('主角蓝恢复量', 0)
        hero_skill_state = {'qi': None}
        U.rawset('啾啾啵啵', lambda: LuaTable({
            '法治观念': 1,
            '技能': LuaTable({'运气术': LuaTable({1: hero_skill_state['qi']}) if hero_skill_state['qi'] is not None else None})
        }))
        sound_plays = [0]
        U.rawset('游戏音效', LuaTable({'按键音效1': LuaTable({'播放': lambda self=None: sound_plays.__setitem__(0, sound_plays[0] + 1)})}))
        merc_attr = LuaTable({'当前生命值': 623, '最大生命值': 623, '当前法力值': 10, '最大法力值': 200, '红恢复量': 0, '蓝恢复量': 0})
        merc_obj = LuaTable({'HP': 623, '属性': merc_attr})
        U.rawset('佣兵对象', merc_obj)
        U.rawset('佣兵背包', LuaTable())
        ev.G.rawset('FXru胃啪', LuaTable({'HP': 2400, '最大生命值': 2400, '最大法力值': 1000}))
        ev.G.rawset('分割文本', lambda s, sep: LuaTable({i + 1: part for i, part in enumerate(str(s).split(str(sep)))}))
        ev.G.rawset('物品格子18', LuaTable())

        clock_ms = [10000]
        G.rawset('__gm_potion_ms_v294', lambda: clock_ms[0])
        G.rawset('取控件对象', lambda name: None)

        draw_calls = []
        sprite_events = []
        raw_btn_draws = []
        tip_calls = []

        ev.G.rawset('Ae冻集', LuaTable({
            '屏幕宽度': 800,
            '屏幕高度': 600,
            '鼠标_屏幕坐标': LuaTable({'x': 250, 'y': 240}),
        }))
        S.rawset('气泡提示', lambda text, a, w, x, y, fixed, ox, oy, *rest: tip_calls.append((text, w, x, y, fixed, ox, oy)))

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
        return env, ev, S, U, G, hero_skill_state, clock_ms, merc_obj, merc_attr, draw_calls, sprite_events, raw_btn_draws, tip_calls, sound_plays

    def make_slider(name, x, y, w, val, sprite_events, global_tbl):
        st = {'v': val, 'focus': False}

        def orig_draw():
            sprite_events.append(('orig_draw', name))

        obj = LuaTable({
            '取刻度': lambda: st['v'],
            '置位置': lambda px, py: None,
            '更新': lambda: None,
            '是否有焦点': lambda: st['focus'],
            '显示': orig_draw,
        })
        ctrl = LuaTable({'名称': name, 'x': x, 'y': y, '宽': w, '位置': val, '对象': obj})
        global_tbl.rawset(name, ctrl)
        return ctrl, st

    def make_check(name, init_val, global_tbl):
        st = {'v': init_val}
        obj = LuaTable({
            '取状态': lambda: st['v'],
            '置状态': lambda v: st.__setitem__('v', v),
        })
        # In m48/p21 & p20, ctrl['选中'] reads/writes obj.取状态() / obj.置状态(v).
        ctrl = LuaTable({'名称': name, '对象': obj})

        # Simulate m48 proxy behavior on ctrl.选中 via metatable in Lua
        return ctrl, st, obj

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

    (env, ev, S, U, G, hero_skill_state, clock_ms, merc_obj, merc_attr,
     draw_calls, sprite_events, raw_btn_draws, tip_calls, sound_plays) = new_env()

    hp_s, hp_st = make_slider('加红滑块条', 19, 168, 182, 35, sprite_events, ev.G)
    mp_s, mp_st = make_slider('加蓝滑块条', 19, 228, 182, 60, sprite_events, ev.G)
    m_exp, m_exp_st = make_slider('佣兵经验滑块条', 11, 101, 138, 45, sprite_events, ev.G)
    m_hp, m_hp_st = make_slider('佣兵加红滑块条', 11, 160, 138, 80, sprite_events, ev.G)
    m_mp, m_mp_st = make_slider('佣兵加蓝滑块条', 11, 219, 138, 80, sprite_events, ev.G)

    c_hp, c_hp_st, c_hp_obj = make_check('加红选择框', False, ev.G)
    c_mp, c_mp_st, c_mp_obj = make_check('加蓝选择框', False, ev.G)
    mc_hp, mc_hp_st, mc_hp_obj = make_check('佣兵加红选择框', True, ev.G)
    mc_mp, mc_mp_st, mc_mp_obj = make_check('佣兵加蓝选择框', None, ev.G)  # missing config -> nil!

    ev.G.rawset('加红选择框', c_hp)
    ev.G.rawset('加蓝选择框', c_mp)
    ev.G.rawset('佣兵加红选择框', mc_hp)
    ev.G.rawset('佣兵加蓝选择框', mc_mp)

    # Wire m48 proxy behavior on checkboxes so ctrl.选中 delegates to obj.取状态() / obj.置状态(v)
    ev.G.get('loadstring')(r"""
    for _, name in ipairs({'加红选择框','加蓝选择框','佣兵加红选择框','佣兵加蓝选择框'}) do
     local c = _G[name]
     setmetatable(c, {
      __index = function(t, k) if k == '选中' then return t['对象']['取状态']() end end,
      __newindex = function(t, k, v) if k == '选中' then t['对象']['置状态'](v) else rawset(t, k, v) end end,
     })
    end
    """)(S)

    sys_win = make_win([hp_s, mp_s, c_hp, c_mp], env, raw_btn_draws)
    merc_win = make_win([m_exp, m_hp, m_mp, mc_hp, mc_mp], env, raw_btn_draws)
    win539 = env['win539']
    S.rawset('取窗口对象', lambda wid: win539 if wid == 539 else (sys_win if wid == 561 else (merc_win if wid == 569 else None)))

    # 3. Install real potions_v298.lua BEFORE syncing UI to verify the exact pre-fix bug vs post-fix behavior
    merc_drink_log = []
    windows_proxy = LuaTable({
        '辅助窗口': lambda *a: False,
    })

    def merc_win_fn(cmd, a1=None, a2=None):
        if cmd == '补丁扣除药品':
            bag = U.rawget('佣兵背包')
            slot_tbl = bag.rawget(a1)
            item = slot_tbl and slot_tbl.rawget('道具')
            if item and item.rawget('名称') == a2 and (item.rawget('数量') or 0) >= 1:
                item.rawset('数量', item.rawget('数量') - 1)
                merc_drink_log.append(('deduct', a1, a2, item.rawget('数量')))
                return True
            return False
        if cmd == '恢复':
            if a1 == 1:
                merc_attr.rawset('当前法力值', min(merc_attr.rawget('最大法力值'), merc_attr.rawget('当前法力值') + a2))
            elif a1 == 0:
                merc_attr.rawset('当前生命值', min(merc_attr.rawget('最大生命值'), merc_attr.rawget('当前生命值') + a2))
            merc_drink_log.append(('restore', a1, a2))
            return True
        if cmd == '背包检测':
            return 0
        return False

    windows_proxy.rawset('佣兵窗口', merc_win_fn)
    ev.G.get('loadstring')(potions_src)()(windows_proxy)
    potions_fn = windows_proxy.rawget('__gm_potions_v293')

    # Put 163 太阳水 in 佣兵背包[1] while mc_mp.选中 is nil (looks ON, actually nil!)
    sun_item = LuaTable({
        '名称': '太阳水',
        '子类': '消耗品',
        '数量': 163,
        '附加': LuaTable({'加血': 70, '加蓝': 110}),
    })
    U.rawget('佣兵背包').rawset(1, LuaTable({'道具': sun_item}))

    potions_fn('tick')
    assert merc_drink_log == [], f'Expected nil checkbox to fail before fix, got {merc_drink_log}'

    # 4. Now install v1.428 runtime and test moving 太阳水 into an initially empty bag!
    U.rawget('佣兵背包').rawset(1, LuaTable({'道具': None}))  # empty bag first!
    ev.G.get('loadstring')(snippet)(S)
    assert S.rawget('__gm_sync_save_btn_v342')() is True
    assert S.rawget('__gm_sync_slider_labels_v426')() is True

    # Checkbox nil -> false normalized; explicit true preserved; future nil writes coerced
    assert mc_mp_st['v'] is False and mc_mp_obj.rawget('取状态')() is False
    assert ev.G.get('loadstring')("return _G['佣兵加蓝选择框']['选中']")() is False
    assert mc_hp_st['v'] is True and mc_hp_obj.rawget('取状态')() is True
    mc_mp_obj.rawget('置状态')(None)
    assert mc_mp_st['v'] is False

    # Tick while bag is empty (no compound potion yet)
    for _ in range(5):
        clock_ms[0] += 100
        potions_fn('tick')
    assert merc_drink_log == []

    # Move 163 太阳水 into 佣兵背包[1] WITHOUT re-toggling the checkbox
    sun_item.rawset('数量', 163)
    U.rawget('佣兵背包').rawset(1, LuaTable({'道具': sun_item}))
    clock_ms[0] += 100
    potions_fn('tick')
    assert merc_drink_log == [('deduct', 1, '太阳水', 162), ('restore', 0, 70), ('restore', 1, 110)], merc_drink_log
    assert merc_attr.rawget('当前法力值') == 120

    # 5. Tooltip fixed=true coordinate checks (slider + rate button + edge clamping)
    tip_calls.clear()
    hp_st['focus'] = True
    hp_s.rawget('对象').rawget('置位置')(119, 218)
    hp_s.rawget('对象').rawget('更新')()
    assert len(tip_calls) == 1
    _, tw, tx, ty, fixed, ox, oy = tip_calls[0]
    assert fixed is True and ox == 0 and oy == 0 and tx == 266 and ty == 256, tip_calls[0]

    # Rate button hover also uses fixed=true
    rate_ctrl = sys_win.rawget('控件组').rawget(5)
    assert rate_ctrl.rawget('名称') == '测试倍率按钮_v394'
    tip_calls.clear()
    rate_ctrl.rawget('_cb').rawget('鼠标焦点')()
    assert len(tip_calls) == 1
    _, _, rtx, rty, rfixed, rox, roy = tip_calls[0]
    assert rfixed is True and rox == 0 and roy == 0 and rtx == 260 and rty == 256, tip_calls[0]

    # Edge clamp near bottom-right (700, 550) in 800x600
    ev.G.rawget('Ae冻集').rawset('鼠标_屏幕坐标', LuaTable({'x': 700, 'y': 550}))
    tip_calls.clear()
    hp_s.rawget('对象').rawget('更新')()
    assert len(tip_calls) == 1
    _, _, ctx, cty, cfixed, _, _ = tip_calls[0]
    assert cfixed is True and ctx == 447 and cty == 327, tip_calls[0]
    hp_st['focus'] = False

    # 6. v1.427 tick-mark math & v1.426 regressions + 200x hoisted loop
    U.rawset('主角MAXHP', 1000)
    U.rawset('主角红恢复量', 40)
    hero_skill_state['qi'] = 3
    sprite_events.clear()
    hp_s.rawget('对象').rawget('显示')()
    orig_idx = [i for i, e in enumerate(sprite_events) if e[0] == 'orig_draw'][0]
    exp_norm, exp_comp = py_expected_ticks(POTIONS_HP, 1000, 182, 3, 40, 119)
    assert [e[6] for e in sprite_events[:orig_idx] if e[10] == COL_HP] == exp_norm
    assert [e[6] for e in sprite_events[:orig_idx] if e[10] == COL_COMP] == exp_comp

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
        assert len(tip_calls) == 1 and tip_calls[0][4] is True
    hp_st['focus'] = False

    summary = 'PASS lua51_eval: fixed=true tooltip coords, nil->false checkbox + potions_v298 merc drink, ticks, 200x loop'
    print(summary)
    report.write_text(json.dumps({
        'version': 'v1.428',
        'base_sha256': BASE_SHA,
        'sha256': sha256(data).hexdigest(),
        'bytes': len(data),
        'scope': 'Fix slider/rate tooltip fixed-screen flag and coerce nil auto-potion checkbox states to false',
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
    with TemporaryDirectory(prefix='guimeng-v428-') as folder:
        work = Path(folder)
        (work / 'new.res').write_bytes(data)
        (work / 'new.lua').write_bytes(source)
        (work / 'verify.lua').write_bytes((boot + '\n' + LUA_CASES).encode('gbk'))
        result = run([str(runtime.resolve()), 'verify.lua'], cwd=work, check=True, timeout=35, capture_output=True)
        output = result.stdout.decode('gbk').strip()
        assert output.startswith('PASS_V428'), output
        print(output)
    report.write_text(json.dumps({
        'version': 'v1.428', 'base_sha256': BASE_SHA, 'sha256': sha256(data).hexdigest(),
        'bytes': len(data), 'scope': 'Fix slider/rate tooltip fixed-screen flag and coerce nil auto-potion checkbox states to false',
        'lua_jit_x86': output, 'live_gameplay_test': False,
    }, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--runtime', type=Path, default=None)
    parser.add_argument('--eval-only', action='store_true')
    parser.add_argument('--report', type=Path, default=HERE.parent / 'docs' / 'reports' / 'validation_v428.json')
    args = parser.parse_args()
    verify(args.resource, args.runtime, args.report, eval_only=args.eval_only)
