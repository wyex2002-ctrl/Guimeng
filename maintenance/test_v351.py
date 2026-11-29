"""Targeted verification suite for v1.351:
1. Outer resource diff strictly [12, 14, 30] + Dump.rebuild() + trees() + m12/76 window title
   & m12/22232 login UI version string checks ('1.351', '不烧心版 1.351', zero leftover '1.350')
2. Strict Lua 5.1 syntax parse, GBK 0x5C check, ZERO rawset in runtime_v351.lua, and LuaJIT 2.0
   200-active-local limit AST audit across every function/block (<= 195 active locals)
3. m12/37 zero JMP A < params + m14/253, m14/99, and m14/256 WAL bytecode hooks intact
4. Fixed HP-bar overhead buff squares verification (with rawset & Gly独.__newindex traps):
   - Compact 5x5 dark-bordered (3x3 themed fill, 1px gap, step 6px) squares 2px above HP bar
   - Correct 血条显示方式 enum: mode==2 ALWAYS shows without hover (Hero, Mercenary, Summons,
     分身术); mode==1 shows ONLY when 焦点==true; mode==0 never shows
   - 类_事件.显示血条(self, top_flag) draws ONLY on the pass matching Ae冻集['名称血条置顶']
   - 6-buff strict whitelist & enemy/NPC/system-buff exclusion + 200x hoisted zero-leak loop
5. Direct & recent regressions: v1.350 + v1.348 + v1.347 + v1.346 + v1.345 + v1.342 + v1.341
   + v1.340 + v1.339 + v1.338 + v1.335.
"""
import hashlib
import json
import math
from pathlib import Path

from ljdis import OPS
from ljtool import Dump
from lua51_eval import LuaTable, syntax_check
from native_test_utils import trees
from resource_tools import decode
from test_v335 import test_v335_repeat_autocast_ux
from test_v338 import test_v338_mount_medal_seal_enchants_and_confirm
from test_v339 import test_v339_hero_merc_boundary_and_heal
from test_v340 import _run_ranged_sim
from test_v341 import test_v341_merc_hit_fx_and_action_speed
from test_v342 import test_v342_settings_save_btn
from test_v344 import assert_luajit20_local_limits
from test_v345 import _make_trapped_wal_env, test_v345_zero_mutation_wal_and_3s_autosave
from test_v346 import test_v346_suppress_native_autosaves
from test_v347 import test_v347_chilong_boss_cycle
from test_v348 import test_v348_merc_magic_shield
from test_v350 import test_v350_merc_shield_hit_anim

W = Path(__file__).resolve().parent
PREV_SHA = 'a411f67ba0aeeebd2eb35eba50decb79d8af33f740b70104843036af6dd09861'


def extract_runtime_v351(m14):
    p = m14.protos[781]
    hits = [v for v in p.kgc if isinstance(v, bytes) and v.startswith(b'-- Guimeng v1.351 runtime helper')]
    assert len(hits) == 1, f'Expected 1 runtime_v351.lua string in 14/781, found {len(hits)}'
    return hits[0].decode('gbk')


def test_diff_syntax_version_and_bytecode():
    base_bytes = (W / 'game_v350.res').read_bytes()
    out_bytes = (W / 'game_v351.res').read_bytes()
    assert hashlib.sha256(base_bytes).hexdigest() == PREV_SHA

    outer_b, mods_b = decode(base_bytes, (12, 14, 30))
    outer_o, mods_o = decode(out_bytes, (12, 14, 30))

    root_b, root_o = outer_b.protos[0], outer_o.protos[0]
    changed_slots = [i for i in range(root_b.nkgc) if root_b.gc(i) != root_o.gc(i)]
    assert changed_slots == [12, 14, 30], f'Expected only [12, 14, 30] changed, got {changed_slots}'
    for mid in (12, 14, 30):
        ro = mods_o[mid].rebuild()
        assert Dump(ro).rebuild() == ro
        trees(mods_o[mid])

    m12_76_strs = [v.decode('gbk', 'replace') for v in mods_o[12].protos[76].kgc if isinstance(v, bytes)]
    assert '1.351' in m12_76_strs and '不烧心版 1.351' in m12_76_strs, f'm12/76 missing 1.351: {m12_76_strs}'
    m12_22232_strs = [v.decode('gbk', 'replace') for v in mods_o[12].protos[22232].kgc if isinstance(v, bytes)]
    assert '不烧心版 1.351' in m12_22232_strs, 'm12/22232 missing 不烧心版 1.351'

    for mid in (12, 14, 30):
        for p in mods_o[mid].protos:
            for v in p.kgc:
                if isinstance(v, bytes) and not v.startswith(b'-- Guimeng v1.351'):
                    assert b'v1.350' not in v, f'Leftover v1.350 in m{mid}/{p.idx}'
                    if mid == 12 and p.idx in (76, 22232):
                        assert b'1.350' not in v, f'Leftover 1.350 in m12/{p.idx}'

    p37 = mods_o[12].protos[37]
    for pc, ins in enumerate(p37.bc):
        if OPS[ins & 255] == 'JMP':
            assert ((ins >> 8) & 255) >= p37.params, f'm12/37 JMP at PC {pc} has A < params'

    p253 = mods_o[14].protos[253]
    assert OPS[p253.bc[1] & 255] == 'TGETS' and p253.gc((p253.bc[1] >> 16) & 255) == b'__gm_wal_try_save_v345'
    assert OPS[p253.bc[-7] & 255] == 'TGETS' and p253.gc((p253.bc[-7] >> 16) & 255) == b'__gm_wal_after_vanilla_save_v345'
    p99 = mods_o[14].protos[99]
    assert OPS[p99.bc[10] & 255] == 'TGETS' and p99.gc((p99.bc[10] >> 16) & 255) == b'__gm_wal_on_exit_v345'
    p256 = mods_o[14].protos[256]
    assert OPS[p256.bc[1111] & 255] == 'TGETS' and p256.gc((p256.bc[1111] >> 16) & 255) == b'__gm_wal_try_load_v343'

    rt_src = extract_runtime_v351(mods_o[14])
    assert rt_src == (W / 'runtime_v351.lua').read_text(encoding='utf-8')
    assert 'rawset' not in rt_src, 'runtime_v351.lua must not contain rawset'
    for ch in rt_src:
        b = ch.encode('gbk')
        assert not (len(b) == 2 and b[1] == 0x5C), f'GBK 0x5C hazard: {ch!r}'
    syntax_check(rt_src)
    max_locals, max_fn = assert_luajit20_local_limits(rt_src, max_limit=195)
    print(f'DIFF_SYNTAX_VERSION_BYTECODE_V351_PASS (runtime_v351 max_active_locals={max_locals})!')
    return mods_o, rt_src


def test_v351_hp_buff_bar_fixed(rt_src):
    w = _make_trapped_wal_env(rt_src)
    S, U, G_env, G_obj = w['S'], w['U'], w['G_env'], w['G']

    def mock_argb(a, r, g, b):
        return (int(a) << 24) | (int(r) << 16) | (int(g) << 8) | int(b)

    G_env.rawset('ARGB', mock_argb)
    ae = G_env.rawget('Ae冻集')
    if not isinstance(ae, LuaTable):
        ae = LuaTable()
        G_env.rawset('Ae冻集', ae)
    ae.rawset('名称血条置顶', True)

    created_tex = []
    drawn_calls = []

    def mock_win_tex(tw, th, _a=None, _b=None, _c=None, col=None):
        created_tex.append((tw, th, col))
        tex = LuaTable()
        tex.rawset('置标题', lambda *args: None)
        tex.rawset('显示', lambda cx, cy: drawn_calls.append((tw, th, col, cx, cy)))
        return tex

    sys_g = G_env.rawget('Sys')
    if not isinstance(sys_g, LuaTable):
        sys_g = LuaTable()
        G_env.rawset('Sys', sys_g)
    orig_sys_get = sys_g.rawget('get')
    sys_g.rawset('get', lambda k, *rest: mock_win_tex if k == 'win_tex' else (orig_sys_get(k, *rest) if callable(orig_sys_get) else None))

    def make_buffs(names):
        t = LuaTable()
        for idx, n in enumerate(names, 1):
            t.rawset(idx, LuaTable({'取标识': lambda n=n: n, '已销毁': lambda: False, '已经消失': lambda: False}))
        return t

    def make_actor(actor_id, x, y, *, hp=500, mode=2, focus=False, faction='己方', owner=None, buffs=()):
        actor = LuaTable({
            'id': actor_id,
            '可视': True,
            '出生中': False,
            '所属阵营': faction,
            '血条显示方式': mode,
            '焦点': focus,
            '血条偏移': -50,
            '屏幕坐标': LuaTable({'x': x, 'y': y}),
            '属性': LuaTable({'hp': hp, '模型大小': 1, '可视': True}),
            '血条_遮罩精灵': LuaTable({'宽度': 48, '高度': 6}),
            '血条_显示精灵': LuaTable({'宽度': 48, '高度': 6}),
            'BUFF组': make_buffs(buffs),
            '显示血条': lambda self_a, *args: None,
        })
        if owner is not None:
            actor.rawset('宠物配置', LuaTable({'主人': owner}))
        return actor

    ev_cls = LuaTable({'显示血条': lambda self_a, *args: None})
    G_env.rawset('类_事件', ev_cls)

    # Hero with mode=2 (always show) and focus=False -> MUST display all 6 compact 5x5 squares!
    hero = make_actor(0, 200, 300, mode=2, focus=False, buffs=(
        '凝血离魂', '破血狂杀', '铁布衫', '幽灵盾', '神圣战甲术', '魔法盾',
        '双倍经验', '玛法名俊', '烈火剑法',
    ))
    S.rawset('Hero', hero)
    merc = make_actor(777, 260, 300, mode=2, focus=False, buffs=('魔法盾', '双倍经验'))
    U.rawset('佣兵对象', LuaTable({'id': 777}))
    hero_pet = make_actor(901, 100, 100, mode=2, focus=False, owner=hero, buffs=('神圣战甲术', '幽灵盾'))
    clone_actor = make_actor(888, 320, 300, mode=2, focus=False, buffs=('魔法盾',))
    U.rawset('胚子考虑', lambda: LuaTable({'分身术': clone_actor}))

    pf = G_env.rawget('__gm_pickup_frame_v299')
    pf(U, G_obj)

    # 1. Hero mode=2, focus=False -> draws 6 compact 5x5 (3x3 fill, 1px gap, step 6px) squares
    drawn_calls.clear()
    hero.rawget('显示血条')(hero)
    assert len(drawn_calls) == 12
    bar_left = 200 - math.ceil(48 / 2)
    bar_top = (300 - 50) - math.ceil(6 / 2)
    expected_cy = bar_top - 2 - 2.5
    expected_colors = [
        (255, 72, 196, 255),
        (255, 255, 212, 64),
        (255, 178, 118, 255),
        (255, 255, 146, 56),
        (255, 244, 67, 74),
        (255, 255, 92, 198),
    ]
    for k, exp_col in enumerate(expected_colors):
        exp_cx = bar_left + k * 6 + 2.5
        assert drawn_calls[2 * k] == (5, 5, mock_argb(255, 16, 16, 16), exp_cx, expected_cy)
        assert drawn_calls[2 * k + 1] == (3, 3, mock_argb(*exp_col), exp_cx, expected_cy)

    # 2. Mercenary & Summons & Clone with mode=2, focus=False:
    #    - top_flag=False (mismatching 名称血条置顶=True) -> skipped (no double-draw / occlusion)
    #    - top_flag=True  (matching 名称血条置顶=True)    -> draws cleanly!
    for ally, exp_cnt in ((merc, 2), (hero_pet, 4), (clone_actor, 2)):
        drawn_calls.clear()
        ev_cls.rawget('显示血条')(ally, False)
        assert drawn_calls == [], 'Wrong layer pass must skip'
        ev_cls.rawget('显示血条')(ally, True)
        assert len(drawn_calls) == exp_cnt, (ally.rawget('id'), len(drawn_calls), exp_cnt)

    # 3. mode=1 (focus-only) & mode=0 (hidden)
    hero.rawset('血条显示方式', 1)
    hero.rawset('焦点', False)
    drawn_calls.clear()
    hero.rawget('显示血条')(hero)
    assert drawn_calls == [], 'mode=1 without focus must hide'
    hero.rawset('焦点', True)
    hero.rawget('显示血条')(hero)
    assert len(drawn_calls) == 12, 'mode=1 with focus must show'
    hero.rawset('血条显示方式', 0)
    drawn_calls.clear()
    hero.rawget('显示血条')(hero)
    assert drawn_calls == [], 'mode=0 must always hide'

    # 4. Enemy & unrelated NPC still excluded
    enemy = make_actor(501, 400, 300, mode=2, faction='敌方', buffs=('魔法盾',))
    npc = make_actor(502, 420, 300, mode=2, faction='友方', buffs=('魔法盾',))
    for other in (enemy, npc):
        drawn_calls.clear()
        ev_cls.rawget('显示血条')(other, True)
        assert drawn_calls == []

    # 5. 200x hoisted render loop -> cached texture count stays 7
    hero.rawset('血条显示方式', 2)
    hero.rawset('焦点', False)
    assert len(created_tex) == 7
    for _ in range(200):
        drawn_calls.clear()
        hero.rawget('显示血条')(hero)
        ev_cls.rawget('显示血条')(merc, True)
        ev_cls.rawget('显示血条')(hero_pet, True)
        assert len(drawn_calls) == 18
    assert len(created_tex) == 7
    assert not w['traps_triggered'], f'Traps triggered: {w["traps_triggered"]}'
    print('HP_BUFF_BAR_V351_PASS (200x hoisted, mode=2 always/mode=1 focus, top-layer pass, compact 5x5)!')


def main():
    mods_o, rt_src = test_diff_syntax_version_and_bytecode()
    test_v351_hp_buff_bar_fixed(rt_src)
    test_v350_merc_shield_hit_anim(rt_src)
    test_v348_merc_magic_shield(rt_src)
    test_v347_chilong_boss_cycle(rt_src)
    test_v346_suppress_native_autosaves(rt_src)
    test_v345_zero_mutation_wal_and_3s_autosave(rt_src)
    test_v342_settings_save_btn(rt_src)
    test_v341_merc_hit_fx_and_action_speed(rt_src)
    for sk in ('刺客普通攻击', '蝉舞'):
        res, _, _ = _run_ranged_sim(rt_src, skill=sk, dx_px=240.0, fps=66.0, reload_merc_mode=True)
        assert res['dmg_count'] == 1 and res['dmg_frame'] == res['end_frame'] == res['hit_fx_frame'], (sk, res)
    test_v339_hero_merc_boundary_and_heal(mods_o[12], rt_src)
    test_v338_mount_medal_seal_enchants_and_confirm(mods_o[12], rt_src)
    test_v335_repeat_autocast_ux(rt_src)

    out_bytes = (W / 'game_v351.res').read_bytes()
    out_sha = hashlib.sha256(out_bytes).hexdigest()
    report = {
        'version': 'v1.351',
        'status': 'PASS',
        'all_passed': True,
        'sha256': out_sha,
        'tested_files': {
            'game_v351.res': out_sha,
            'runtime_v351.lua': hashlib.sha256((W / 'runtime_v351.lua').read_bytes()).hexdigest(),
            'patch_v351.py': hashlib.sha256((W / 'patch_v351.py').read_bytes()).hexdigest(),
        },
        'scope': 'fix HP-bar buff square visibility enum, top-layer alignment, and compact 5x5 size',
        'checks': [
            'outer_diff_restricted_to_12_14_30_and_trees_valid',
            'm12_76_window_title_and_m12_22232_version_1_351_verified',
            'm12_37_zero_jmp_below_params_preserved',
            'm14_253_m14_99_m14_256_wal_bytecode_hooks_verified',
            'strict_lua51_syntax_zero_gbk_0x5c_zero_rawset_and_luajit20_200_local_audit_pass',
            'v351_hp_buff_bar_mode2_always_mode1_focus_top_pass_5x5_200x_pass',
            'v350_merc_shield_hit_anim_200x_pass',
            'v348_merc_magic_shield_sync_anim_hero_isolation_200x_pass',
            'v347_chilong_demon_to_queen_45s_loop_200x_pass',
            'v346_native_autosave_suppression_200x_pass',
            'v345_zero_gly_mutation_wal_and_3s_autosave_200x_pass',
            'v342_settings_save_btn_pass',
            'v341_merc_skill_resp_and_v340_sanity_pass',
            'v339_v338_v335_regressions_pass',
        ],
    }
    text = json.dumps(report, ensure_ascii=False, indent=2) + '\n'
    (W / 'validation_v351.json').write_text(text, encoding='utf-8')
    (W.parent / 'docs' / 'reports' / 'validation_v351.json').write_text(text, encoding='utf-8')
    print('ALL v1.351 TESTS PASSED!')


if __name__ == '__main__':
    main()
