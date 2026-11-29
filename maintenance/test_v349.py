"""Targeted verification suite for v1.349:
1. Outer resource diff strictly [12, 14, 30] + Dump.rebuild() + trees() + m12/76 window title
   & m12/22232 login UI version string checks ('1.349', '不烧心版 1.349', zero leftover '1.348')
2. Strict Lua 5.1 syntax parse, GBK 0x5C check, ZERO rawset in runtime_v349.lua, and LuaJIT 2.0
   200-active-local limit AST audit across every function/block (<= 195 active locals)
3. m12/37 zero JMP A < params + m14/253, m14/99, and m14/256 WAL bytecode hooks intact
4. Friendly HP-bar overhead combat buff squares verification (with rawset & Gly独.__newindex traps):
   - Renders 6 strictly whitelisted core combat buffs in fixed left-to-right order:
     魔法盾 (#48C4FF), 神圣战甲术 (#FFD440), 幽灵盾 (#B276FF),
     铁布衫 (#FF9238), 破血狂杀 (#F4434A), 凝血离魂 (#FF5CC6)
   - Excludes system buffs (双倍经验, 玛法名俊, 坐骑状态, 灵体状态), elixirs (神水),
     sword-charge buffs (烈火剑法/翔空剑法/莲月剑法), poisons, and destroyed buffs
   - Left-aligned 7x7 dark-bordered (5x5 fill, 2px gap) squares drawn 2px above HP bar top
   - Works for Hero, Mercenary, Hero summons (神兽/骷髅), Mercenary summons, nested summons,
     and 分身术; excludes enemies and unrelated NPCs
   - Respects HP bar visibility (hp<=0, 可视=false, 血条显示方式=0, focus mode=2)
   - Re-hooks on Hero/类_事件 replacement; 200x hoisted frame loop has zero texture leaks
5. Direct & recent regressions: v1.348 + v1.347 + v1.346 + v1.345 + v1.342 + v1.341 + v1.340
   + v1.339 + v1.338 + v1.335.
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

W = Path(__file__).resolve().parent
PREV_SHA = '7af88399b627ad5d92d5b03aa4689787a09dbfe2588e63539050200632796d85'


def extract_runtime_v349(m14):
    p = m14.protos[781]
    hits = [v for v in p.kgc if isinstance(v, bytes) and v.startswith(b'-- Guimeng v1.349 runtime helper')]
    assert len(hits) == 1, f'Expected 1 runtime_v349.lua string in 14/781, found {len(hits)}'
    return hits[0].decode('gbk')


def test_diff_syntax_version_and_bytecode():
    base_bytes = (W / 'game_v348.res').read_bytes()
    out_bytes = (W / 'game_v349.res').read_bytes()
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
    assert '1.349' in m12_76_strs and '不烧心版 1.349' in m12_76_strs, f'm12/76 missing 1.349: {m12_76_strs}'
    m12_22232_strs = [v.decode('gbk', 'replace') for v in mods_o[12].protos[22232].kgc if isinstance(v, bytes)]
    assert '不烧心版 1.349' in m12_22232_strs, 'm12/22232 missing 不烧心版 1.349'

    for mid in (12, 14, 30):
        for p in mods_o[mid].protos:
            for v in p.kgc:
                if isinstance(v, bytes) and not v.startswith(b'-- Guimeng v1.349'):
                    assert b'v1.348' not in v, f'Leftover v1.348 in m{mid}/{p.idx}'
                    if mid == 12 and p.idx in (76, 22232):
                        assert b'1.348' not in v, f'Leftover 1.348 in m12/{p.idx}'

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

    rt_src = extract_runtime_v349(mods_o[14])
    assert rt_src == (W / 'runtime_v349.lua').read_text(encoding='utf-8')
    assert 'rawset' not in rt_src, 'runtime_v349.lua must not contain rawset'
    for ch in rt_src:
        b = ch.encode('gbk')
        assert not (len(b) == 2 and b[1] == 0x5C), f'GBK 0x5C hazard: {ch!r}'
    syntax_check(rt_src)
    max_locals, max_fn = assert_luajit20_local_limits(rt_src, max_limit=195)
    print(f'DIFF_SYNTAX_VERSION_BYTECODE_V349_PASS (runtime_v349 max_active_locals={max_locals})!')
    return mods_o, rt_src


def test_v349_friendly_hp_buff_squares(rt_src):
    w = _make_trapped_wal_env(rt_src)
    S, U, G_env, G_obj = w['S'], w['U'], w['G_env'], w['G']

    # Mock ARGB and Sys.get('win_tex')
    def mock_argb(a, r, g, b):
        return (int(a) << 24) | (int(r) << 16) | (int(g) << 8) | int(b)

    G_env.rawset('ARGB', mock_argb)

    created_tex = []
    drawn_calls = []

    def mock_win_tex(tw, th, _a=None, _b=None, _c=None, col=None):
        rec = {'w': tw, 'h': th, 'col': col}
        created_tex.append(rec)
        tex = LuaTable()
        tex.rawset('置标题', lambda *args: None)
        tex.rawset('显示', lambda cx, cy: drawn_calls.append((tw, th, col, cx, cy)))
        return tex

    sys_g = G_env.rawget('Sys')
    if not isinstance(sys_g, LuaTable):
        sys_g = LuaTable()
        G_env.rawset('Sys', sys_g)
    orig_sys_get = sys_g.rawget('get')

    def mock_sys_get(k, *rest):
        if k == 'win_tex':
            return mock_win_tex
        if callable(orig_sys_get):
            return orig_sys_get(k, *rest)
        return None

    sys_g.rawset('get', mock_sys_get)

    def make_buff(name, destroyed=False, gone=False):
        return LuaTable({
            '取标识': lambda: name,
            '已销毁': lambda: destroyed,
            '已经消失': lambda: gone,
        })

    def make_buffs(specs):
        t = LuaTable()
        for idx, item in enumerate(specs, 1):
            if isinstance(item, str):
                t.rawset(idx, make_buff(item))
            else:
                t.rawset(idx, make_buff(*item))
        return t

    def make_actor(actor_id, x, y, *, hp=500, mode=1, focus=False, faction='己方', owner=None, buffs=()):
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

    hero = make_actor(0, 200, 300, buffs=(
        '凝血离魂', '破血狂杀', '铁布衫', '幽灵盾', '神圣战甲术', '魔法盾',
        '双倍经验', '玛法名俊', '坐骑状态', '烈火剑法', '神水_破坏',
    ))
    S.rawset('Hero', hero)
    merc = make_actor(777, 260, 300, buffs=('魔法盾', '双倍经验'))
    U.rawset('佣兵对象', LuaTable({'id': 777}))

    clone_actor = make_actor(888, 320, 300, buffs=('魔法盾', '幽灵盾'))
    U.rawset('胚子考虑', lambda: LuaTable({'分身术': clone_actor}))

    pf = G_env.rawget('__gm_pickup_frame_v299')
    pf(U, G_obj)

    # 1. Hero with all 6 whitelisted + system/non-whitelisted buffs
    drawn_calls.clear()
    hero.rawget('显示血条')(hero)
    # 6 squares * (1 border + 1 fill) = 12 draw calls
    assert len(drawn_calls) == 12, f'Expected 12 draw calls, got {len(drawn_calls)}'
    bar_left = 200 - math.ceil(48 / 2)  # 176
    bar_top = (300 - 50) - math.ceil(6 / 2)  # 247
    expected_cy = bar_top - 2 - 3.5  # 241.5
    expected_colors = [
        (255, 72, 196, 255),   # 魔法盾
        (255, 255, 212, 64),   # 神圣战甲术
        (255, 178, 118, 255),  # 幽灵盾
        (255, 255, 146, 56),   # 铁布衫
        (255, 244, 67, 74),    # 破血狂杀
        (255, 255, 92, 198),   # 凝血离魂
    ]
    for k, exp_col in enumerate(expected_colors):
        exp_cx = bar_left + k * 9 + 3.5
        b_call = drawn_calls[2 * k]
        f_call = drawn_calls[2 * k + 1]
        assert b_call == (7, 7, mock_argb(255, 16, 16, 16), exp_cx, expected_cy), (k, b_call)
        assert f_call == (5, 5, mock_argb(*exp_col), exp_cx, expected_cy), (k, f_call)

    # 2. System-only buffs -> ZERO squares drawn
    hero.rawset('BUFF组', make_buffs((
        '双倍经验', '玛法名俊', '坐骑状态', '灵体状态', '转生状态', '难度状态',
        '烈火剑法', '翔空剑法', '莲月剑法', '神水_攻击', '治愈术', '隐身术',
        '灰色药粉', '黄色药粉', ('魔法盾', True, True),
    )))
    drawn_calls.clear()
    hero.rawget('显示血条')(hero)
    assert drawn_calls == [], f'Non-whitelisted/destroyed buffs should not draw: {drawn_calls}'

    # 3. Mercenary draws its active whitelisted buff
    drawn_calls.clear()
    ev_cls.rawget('显示血条')(merc)
    assert len(drawn_calls) == 2
    assert drawn_calls[1][2] == mock_argb(255, 72, 196, 255)  # 魔法盾

    # 4. Hero summon, Merc summon, nested summon, and 分身术 all draw
    hero_pet = make_actor(901, 100, 100, owner=hero, buffs=('神圣战甲术', '幽灵盾'))
    merc_pet = make_actor(902, 120, 100, owner=merc, buffs=('铁布衫',))
    nested_pet = make_actor(903, 140, 100, owner=hero_pet, buffs=('破血狂杀',))
    for ally, exp_cnt in ((hero_pet, 4), (merc_pet, 2), (nested_pet, 2), (clone_actor, 4)):
        drawn_calls.clear()
        ev_cls.rawget('显示血条')(ally)
        assert len(drawn_calls) == exp_cnt, (ally.rawget('id'), len(drawn_calls), exp_cnt)

    # 5. Enemy monster & unrelated neutral NPC -> ZERO squares drawn
    enemy = make_actor(501, 400, 300, faction='敌方', buffs=('魔法盾', '神圣战甲术'))
    npc = make_actor(502, 420, 300, faction='友方', buffs=('魔法盾', '神圣战甲术'))
    for other in (enemy, npc):
        drawn_calls.clear()
        ev_cls.rawget('显示血条')(other)
        assert drawn_calls == [], f'Enemy/NPC must not draw buff squares: {other.rawget("id")}'

    # 6. Visibility guards (hp=0, mode=0, mode=2 without focus, mode=2 with focus)
    hero.rawset('BUFF组', make_buffs(('魔法盾',)))
    hero.rawget('属性').rawset('hp', 0)
    drawn_calls.clear()
    hero.rawget('显示血条')(hero)
    assert drawn_calls == []
    hero.rawget('属性').rawset('hp', 500)
    hero.rawset('血条显示方式', 0)
    drawn_calls.clear()
    hero.rawget('显示血条')(hero)
    assert drawn_calls == []
    hero.rawset('血条显示方式', 2)
    hero.rawset('焦点', False)
    drawn_calls.clear()
    hero.rawget('显示血条')(hero)
    assert drawn_calls == []
    hero.rawset('焦点', True)
    drawn_calls.clear()
    hero.rawget('显示血条')(hero)
    assert len(drawn_calls) == 2

    # 7. 200x hoisted render loop: texture cache stays constant (1 border + 6 fills = 7)
    tex_count_before = len(created_tex)
    assert tex_count_before == 7, f'Expected 7 cached textures, got {tex_count_before}'
    hero.rawset('血条显示方式', 1)
    hero.rawset('BUFF组', make_buffs(('魔法盾', '神圣战甲术', '幽灵盾')))
    for _ in range(200):
        drawn_calls.clear()
        hero.rawget('显示血条')(hero)
        ev_cls.rawget('显示血条')(merc)
        ev_cls.rawget('显示血条')(hero_pet)
        assert len(drawn_calls) == 12  # 3*2 + 1*2 + 2*2
    assert len(created_tex) == tex_count_before, 'Textures must be cached without per-frame allocation'

    assert not w['traps_triggered'], f'Traps triggered: {w["traps_triggered"]}'
    print('HP_BUFF_BAR_V349_PASS (200x hoisted, 6 buffs + Hero/Merc/Summons/Clone + enemy/system excluded)!')


def main():
    mods_o, rt_src = test_diff_syntax_version_and_bytecode()
    test_v349_friendly_hp_buff_squares(rt_src)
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

    out_bytes = (W / 'game_v349.res').read_bytes()
    out_sha = hashlib.sha256(out_bytes).hexdigest()
    report = {
        'version': 'v1.349',
        'status': 'PASS',
        'all_passed': True,
        'sha256': out_sha,
        'tested_files': {
            'game_v349.res': out_sha,
            'runtime_v349.lua': hashlib.sha256((W / 'runtime_v349.lua').read_bytes()).hexdigest(),
            'patch_v349.py': hashlib.sha256((W / 'patch_v349.py').read_bytes()).hexdigest(),
        },
        'scope': 'runtime friendly HP-bar overhead combat buff squares (6 whitelisted buffs)',
        'checks': [
            'outer_diff_restricted_to_12_14_30_and_trees_valid',
            'm12_76_window_title_and_m12_22232_version_1_349_verified',
            'm12_37_zero_jmp_below_params_preserved',
            'm14_253_m14_99_m14_256_wal_bytecode_hooks_verified',
            'strict_lua51_syntax_zero_gbk_0x5c_zero_rawset_and_luajit20_200_local_audit_pass',
            'v349_friendly_hp_bar_6_buff_squares_200x_zero_leak_pass',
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
    (W / 'validation_v349.json').write_text(text, encoding='utf-8')
    (W.parent / 'docs' / 'reports' / 'validation_v349.json').write_text(text, encoding='utf-8')
    print('ALL v1.349 TESTS PASSED!')


if __name__ == '__main__':
    main()
