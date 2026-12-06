"""Verify v1.430 green auto-pickup selling ordinary monster materials, tooltip, notices, and regressions."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import re
from subprocess import run
from tempfile import TemporaryDirectory

import lua51_eval
from lua51_eval import LuaTable, syntax_check
from patch_v430 import BASE, BASE_SHA, HERE, NEW, OLD, OUTPUT
from register_gaps_v406 import Flow, captures
from test_v300 import make_env
from test_v375 import embedded


def run_eval_only(runtime_src, base_bytes, data, report):
    # 1. Full-chunk syntax, LuaJIT local-limit, and GBK 0x5C checks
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

    # 2. Extract tooltip + auto-pickup/sale runtime blocks and syntax-check
    p1_start = runtime_src.index(' local PICKUP_DELAY_MS=2000')
    p1_end = runtime_src.index(' S.__gm_autopickup_tip_v300=show_autopickup_tip') + len(' S.__gm_autopickup_tip_v300=show_autopickup_tip')
    p2_start = runtime_src.index(' -- Constant tables hoisted once (zero per-call allocation)')
    p2_end = runtime_src.index(' S.__gm_run_range_pickup_v299=run_range_pickup') + len(' S.__gm_run_range_pickup_v299=run_range_pickup')

    snippet = (
        "local S = ...\n"
        "local G_ROOT = _G\n"
        "local function get_U() return _G.Ux雌 end\n"
        "local function is_laishi() local u=get_U() return type(u)=='table' and u.版本选择=='来世续缘' end\n"
        "local function get_env_val(k) return _G[k] end\n"
        "local function unproxy(v) return v end\n"
        "local function finite(v) return type(v)=='number' and v==v and v~=math.huge and v~=-math.huge and v or nil end\n"
        "local run_range_pickup\n"
        + runtime_src[p1_start:p1_end]
        + "\n"
        + runtime_src[p2_start:p2_end].replace("name:find('印记',1,true)", "string.find(name,'印记',1,true)")
        + "\nend\n"
    )
    syntax_check(snippet)

    env = make_env(story='来世续缘')
    ev, S, U, G = env['ev'], env['S'], env['U'], env['ev'].G.rawget('Gly独')
    hero = env['hero']
    fx = LuaTable({'金币': 500})
    ev.G.rawset('FXru胃啪', fx)

    role = LuaTable({
        '胶布香港': LuaTable({1: 500, 2: 501, 3: 0, 4: 1}),
        '__gm_ac_v355': LuaTable({'ledger': LuaTable({'gold_in': 0})}),
    })
    U.rawset('啾啾啵啵', lambda: role)
    S.rawset('__gm_ac_locked_v355', False)
    S.rawset('__gm_ac_ready_v355', True)
    S.rawset('__gm_ac_api_v355', LuaTable({
        'transaction_rollback_error': 'tx_rb',
        'trigger_exit': lambda *a: (_ for _ in ()).throw(RuntimeError(f'unexpected trigger_exit: {a}')),
    }))

    epoch_ms = [0]
    ev.G.rawset('引擎', LuaTable({'取运行时间': lambda self=None: epoch_ms[0] / 1000.0}))
    ev.G.rawset('Ae冻集', LuaTable({
        '屏幕焦点': True,
        '屏幕宽度': 800,
        '屏幕高度': 600,
        '鼠标_屏幕坐标': LuaTable({'x': 400, 'y': 300}),
    }))

    tip_calls = []
    S.rawset('气泡提示', lambda text, a, w, x, y, fixed, ox, oy, *rest: tip_calls.append((text, w, x, y, fixed)))

    notices = []
    U.rawset('托管显示', LuaTable({'屏幕提示': lambda msg, col=None, *rest: notices.append((msg, col))}))
    U.rawset('游戏音效', LuaTable({'金币音效': LuaTable({'播放': lambda self=None: None})}))

    credit_calls = []
    fail_credit = [False]

    def credit_fn(pay, unused=None, tag=None):
        credit_calls.append((pay, tag))
        if fail_credit[0]:
            return False
        fx.rawset('金币', fx.rawget('金币') + pay)
        wallet = role.rawget('胶布香港')
        wallet.rawset(1, wallet.rawget(1) + pay)
        wallet.rawset(2, wallet.rawget(2) + pay)
        ledger = role.rawget('__gm_ac_v355').rawget('ledger')
        ledger.rawset('gold_in', ledger.rawget('gold_in') + pay)
        return True

    U.rawset('窗口相关', LuaTable({'界面切换': credit_fn}))

    map_tbl = LuaTable({
        '地图格子列数': 30,
        '地图格子行数': 30,
        '地面物品组': LuaTable(),
        '到逻辑格子': lambda x, y: x + y * 30,
    })
    ev.G.rawset('Q_地图', LuaTable({'__gm_range_state': map_tbl}))
    hero.rawset('地图格子', LuaTable({'x': 12, 'y': 12}))
    ev.G.rawset('控制对象', hero)

    models = LuaTable()
    getters = {'hero': hero, 'item_arr': models, 'item_box': LuaTable(), '控制对象': hero}
    ev.G.rawset('Sys', LuaTable({
        'get': lambda k: getters.get(k),
        'run': lambda action, cb, args: (True, False),
    }))
    G.rawset('取包裹空位', lambda kind: 10 if kind == '不限制' else 0)
    G.rawset('取道具信息_名称', lambda name: LuaTable({'附加': LuaTable(), '颜色值': -1, '最大破坏': 3}))
    U.rawset('独角兽下', lambda: LuaTable({'极品数值': LuaTable()}))

    # Install compiled snippet ONCE
    ev.G.get('loadstring')(snippet)(S)

    landed_fn = ev.G.rawget('__gm_ground_landed_v410')
    run_pickup = S.rawget('__gm_run_range_pickup_v299')
    set_mode = S.rawget('__gm_set_auto_pickup_mode_v300')
    show_tip = S.rawget('__gm_autopickup_tip_v300')

    def reset_world(gold=500):
        map_tbl.rawset('地面物品组', LuaTable())
        fx.rawset('金币', gold)
        wallet = role.rawget('胶布香港')
        wallet.rawset(1, gold)
        wallet.rawset(2, gold + 1)
        role.rawget('__gm_ac_v355').rawget('ledger').rawset('gold_in', 0)
        notices.clear()
        credit_calls.clear()
        fail_credit[0] = False

    def place_item(item_dict, qty=1, x=12, y=12):
        it = LuaTable(item_dict)
        if '附加' not in item_dict:
            it.rawset('附加', LuaTable())
        o = LuaTable({
            '物品': it,
            '格子': LuaTable({'x': x, 'y': y}),
            '数量': qty,
            'Hero': LuaTable({'回调脚本': LuaTable({'拾取': 1})}),
            '落地': True,
        })
        def pickup_self(self, *args):
            self.rawset('已入包', True)
            self.rawset('已经消失', True)
            return True
        o.rawset('拾取', pickup_self)
        key = x + y * 30
        grid = map_tbl.rawget('地面物品组')
        bucket = grid.rawget(key)
        if bucket is None:
            bucket = LuaTable()
            grid.rawset(key, bucket)
        bucket.rawset(bucket.length() + 1, o)
        landed_fn(o)
        return o

    def gear(name, affixes=0, price=101, extra_extra=None):
        ex = LuaTable({'条数': affixes} if affixes else {})
        if extra_extra:
            for k, v in extra_extra.items():
                ex.rawset(k, v)
        return {
            '名称': name, '显示名': name, '分类': '装备', '子类': '鞋子',
            '价格': price, '数量': 1, '叠加': 0, '颜色值': -1,
            '附加': ex, '属性': LuaTable({'最大破坏': 3}),
        }

    def mat(name, price=15, **extra_fields):
        d = {
            '名称': name, '显示名': name, '分类': '道具', '子类': '材料',
            '价格': price, '叠加': 1, '附加': LuaTable({'叠加上限': 999}),
        }
        d.update(extra_fields)
        return d

    # 3. Tooltip check
    show_tip()
    assert len(tip_calls) == 1
    tip_text = tip_calls[0][0]
    assert '【拾取】出售白装和普通怪物材料' in tip_text, tip_text
    assert '只出售白装' not in tip_text, tip_text
    assert '【拾取】不出售物品' in tip_text
    assert '【拾取】出售白装、1～3 词条装备、普通技能书和普通怪物材料，保留重要稀有物品' in tip_text

    # 4. Green mode: white equip + stacked ordinary monster material -> batched single credit
    set_mode(1, True)
    reset_world(500)
    epoch_ms[0] = 0
    w1 = place_item(gear('草鞋', 0, 101))                # ceil(101/2)=51
    m1 = place_item(mat('食人花树叶', 15), qty=5)        # ceil(15/2)*5 = 8*5 = 40
    o_aff1 = place_item(gear('草鞋', 1, 101))            # kept
    o_aff3 = place_item(gear('草鞋', 3, 101))            # kept
    o_book = place_item({'名称': '火球术', '显示名': '火球术', '分类': '道具', '子类': '消耗品', '价格': 21, '叠加': 0, '附加': LuaTable({'商店': '书店'})})
    o_boss = place_item(mat('沃玛号角', 15))             # kept
    o_bone = place_item(gear('精灵骸骨', 0, 101))        # PROTECT_ITEMS -> kept
    o_blood = place_item(gear('血花落照', 0, 101))       # protected_equip -> kept
    o_seal = place_item(gear('火之印记', 0, 101))        # protected_equip -> kept
    m_nosell = place_item(mat('鸡肉', 10, 禁止出售=True), qty=2)
    m_nodrop = place_item(mat('鹿肉', 10, 禁止丢弃=True), qty=2)
    m_quest = place_item(mat('羊角', 10, 任务关联=True), qty=1)
    m_story = place_item(mat('羊毛', 10, 剧情关联=True), qty=1)
    m_badp = place_item(mat('狼肉', -5), qty=1)

    epoch_ms[0] = 2000
    assert run_pickup(U, G, True, 1, 2000) is True
    assert w1.rawget('已经消失') is True and w1.rawget('已入包') is None
    assert m1.rawget('已经消失') is True and m1.rawget('已入包') is None
    for kept in (o_aff1, o_aff3, o_book, o_boss, o_bone, o_blood, o_seal, m_nosell, m_nodrop, m_quest, m_story, m_badp):
        assert kept.rawget('已入包') is True, kept.rawget('物品').rawget('名称')
    assert len(credit_calls) == 1 and credit_calls[0][0] == 91, credit_calls
    assert fx.rawget('金币') == 591
    assert notices[-1][0] == '自动出售了白色装备、普通怪材料，获得金币【91】', notices

    # 4b. Material-only sale in green mode
    reset_world(100)
    epoch_ms[0] = 3000
    m_only = place_item(mat('鸡肉', 10), qty=2)  # ceil(10/2)*2 = 10
    epoch_ms[0] = 5000
    assert run_pickup(U, G, True, 1, 5000) is True
    assert m_only.rawget('已经消失') is True and m_only.rawget('已入包') is None
    assert fx.rawget('金币') == 110
    assert notices[-1][0] == '自动出售了普通怪材料，获得金币【10】', notices

    # 4c. White-equip-only sale in green mode
    reset_world(100)
    epoch_ms[0] = 6000
    w_only = place_item(gear('草鞋', 0, 101))
    epoch_ms[0] = 8000
    assert run_pickup(U, G, True, 1, 8000) is True
    assert w_only.rawget('已经消失') is True and w_only.rawget('已入包') is None
    assert fx.rawget('金币') == 151
    assert notices[-1][0] == '自动出售了白色装备，获得金币【51】', notices

    # 4d. Payment failure leaves ordinary monster material on ground
    reset_world(100)
    fail_credit[0] = True
    epoch_ms[0] = 9000
    m_fail = place_item(mat('食人花树叶', 15), qty=3)
    epoch_ms[0] = 11000
    assert run_pickup(U, G, True, 1, 11000) is True
    assert not m_fail.rawget('已经消失') and not m_fail.rawget('已入包')
    assert fx.rawget('金币') == 100

    # 5. White mode (mode 3) & Laishi Alt manual: picks up both white equip and ordinary material
    reset_world(100)
    epoch_ms[0] = 12000
    w3 = place_item(gear('草鞋', 0, 101))
    m3 = place_item(mat('食人花树叶', 15), qty=2)
    epoch_ms[0] = 14000
    assert run_pickup(U, G, True, 3, 14000) is True
    assert w3.rawget('已入包') is True and m3.rawget('已入包') is True
    assert fx.rawget('金币') == 100

    reset_world(100)
    w_alt = place_item(gear('草鞋', 0, 101))
    m_alt = place_item(mat('食人花树叶', 15), qty=2)
    assert run_pickup(U, G, False, 1, 14000) is True
    assert w_alt.rawget('已入包') is True and m_alt.rawget('已入包') is True
    assert fx.rawget('金币') == 100

    # 6. Blue mode (mode 2) regression
    reset_world(100)
    epoch_ms[0] = 15000
    b_w = place_item(gear('草鞋', 0, 101))
    b_2 = place_item(gear('草鞋', 2, 101))
    b_4 = place_item(gear('草鞋', 4, 101))
    b_mat = place_item(mat('食人花树叶', 15), qty=2)
    b_boss = place_item(mat('沃玛号角', 15))
    epoch_ms[0] = 17000
    assert run_pickup(U, G, True, 2, 17000) is True
    assert b_w.rawget('已经消失') is True and b_2.rawget('已经消失') is True and b_mat.rawget('已经消失') is True
    assert b_4.rawget('已入包') is True and b_boss.rawget('已入包') is True
    assert fx.rawget('金币') == 218

    # 7. 前尘忆梦 Alt manual: sells white equip ONLY, picks up ordinary material
    U.rawset('版本选择', '前尘忆梦')
    reset_world(100)
    q_w = place_item(gear('草鞋', 0, 101))
    q_m = place_item(mat('食人花树叶', 15), qty=2)
    assert run_pickup(U, G, False, 1, 18000) is True
    assert q_w.rawget('已经消失') is True and q_w.rawget('已入包') is None
    assert q_m.rawget('已入包') is True
    assert fx.rawget('金币') == 151
    U.rawset('版本选择', '来世续缘')

    # 8. 200x hoisted loop in green mode
    for i in range(200):
        reset_world(500)
        epoch_ms[0] = 20000 + i * 3000
        gw = place_item(gear('草鞋', 0, 101))
        gm = place_item(mat('食人花树叶', 15), qty=(i % 5) + 1)
        ga = place_item(gear('草鞋', 2, 101))
        gb = place_item(mat('沃玛号角', 15))
        t_due = epoch_ms[0] + 2000
        epoch_ms[0] = t_due
        assert run_pickup(U, G, True, 1, t_due) is True
        expected_gold = 51 + 8 * ((i % 5) + 1)
        assert gw.rawget('已经消失') is True and gm.rawget('已经消失') is True
        assert ga.rawget('已入包') is True and gb.rawget('已入包') is True
        assert fx.rawget('金币') == 500 + expected_gold

    summary = 'PASS lua51_eval: green auto-pickup sells white equip + ordinary materials, tooltip, notices, blue/white/legacy regression, 200x loop'
    print(summary)
    report.write_text(json.dumps({
        'version': 'v1.430',
        'base_sha256': BASE_SHA,
        'sha256': sha256(data).hexdigest(),
        'bytes': len(data),
        'scope': 'Green auto-pickup sells ordinary monster materials in addition to plain white equipment; update tooltip and notices',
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

    raise SystemExit('Run with --eval-only on this host (no native 32-bit luajit.exe)')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--runtime', type=Path, default=None)
    parser.add_argument('--eval-only', action='store_true')
    parser.add_argument('--report', type=Path, default=HERE.parent / 'docs' / 'reports' / 'validation_v430.json')
    args = parser.parse_args()
    verify(args.resource, args.runtime, args.report, eval_only=args.eval_only)
