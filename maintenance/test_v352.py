"""Targeted verification suite for v1.352:
1. Outer resource diff strictly [12, 14, 30] + Dump.rebuild() + trees() + m12/76 window title
   & m12/22232 login UI version string checks ('1.352', '不烧心版 1.352', zero leftover '1.351')
2. Strict Lua 5.1 syntax parse, GBK 0x5C check, ZERO rawset in runtime_v352.lua, and LuaJIT 2.0
   200-active-local limit AST audit across every function/block (<= 195 active locals)
3. m12/37 zero JMP A < params + m14/253, m14/99, and m14/256 WAL bytecode hooks intact
4. v1.352 root-cause fixes verification (with rawset & Gly独.__newindex traps):
   - Mercenary, Hero summon (宠物配置.主人 table or numeric ID, or 主人id=0), Merc summon,
     and 分身术 ALL draw compact 5x5 buff squares purely from S.Hero.显示血条 iterating
     S['屏幕事件组'] (even when 类_事件.显示血条 is never hooked or copied per-instance!)
   - Enemy monsters & unrelated NPCs in S['屏幕事件组'] are still excluded
   - Mercenary Magic Shield hit animation triggers BOTH via live merc['发生伤害'] AND via
     per-frame HP-drop fallback in pickup_frame (even if damage directly mutates merc.属性.hp!),
     debounces within 120ms, skips 0-damage/heal/lethal hits, and recovers back to 魔法盾_持续
     via frame callback OR 650ms failsafe; 200x hoisted loop passes with zero leaks
5. Direct & recent regressions: v1.348 + v1.347 + v1.346 + v1.345 + v1.342 + v1.341 + v1.340
   + v1.339 + v1.338 + v1.335.
"""
import hashlib
import json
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
PREV_SHA = '4ad1ad647869fc99b4cc1814bd64f74f8e5c6617a1781730032ab495f1353223'


def extract_runtime_v352(m14):
    p = m14.protos[781]
    hits = [v for v in p.kgc if isinstance(v, bytes) and v.startswith(b'-- Guimeng v1.352 runtime helper')]
    assert len(hits) == 1, f'Expected 1 runtime_v352.lua string in 14/781, found {len(hits)}'
    return hits[0].decode('gbk')


def test_diff_syntax_version_and_bytecode():
    base_bytes = (W / 'game_v351.res').read_bytes()
    out_bytes = (W / 'game_v352.res').read_bytes()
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
    assert '1.352' in m12_76_strs and '不烧心版 1.352' in m12_76_strs, f'm12/76 missing 1.352: {m12_76_strs}'
    m12_22232_strs = [v.decode('gbk', 'replace') for v in mods_o[12].protos[22232].kgc if isinstance(v, bytes)]
    assert '不烧心版 1.352' in m12_22232_strs, 'm12/22232 missing 不烧心版 1.352'

    for mid in (12, 14, 30):
        for p in mods_o[mid].protos:
            for v in p.kgc:
                if isinstance(v, bytes) and not v.startswith(b'-- Guimeng v1.352'):
                    assert b'v1.351' not in v, f'Leftover v1.351 in m{mid}/{p.idx}'
                    if mid == 12 and p.idx in (76, 22232):
                        assert b'1.351' not in v, f'Leftover 1.351 in m12/{p.idx}'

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

    rt_src = extract_runtime_v352(mods_o[14])
    assert rt_src == (W / 'runtime_v352.lua').read_text(encoding='utf-8')
    assert 'rawset' not in rt_src, 'runtime_v352.lua must not contain rawset'
    for ch in rt_src:
        b = ch.encode('gbk')
        assert not (len(b) == 2 and b[1] == 0x5C), f'GBK 0x5C hazard: {ch!r}'
    syntax_check(rt_src)
    max_locals, max_fn = assert_luajit20_local_limits(rt_src, max_limit=195)
    print(f'DIFF_SYNTAX_VERSION_BYTECODE_V352_PASS (runtime_v352 max_active_locals={max_locals})!')
    return mods_o, rt_src


def test_v352_hero_pass_ally_squares_and_merc_hit_fallback(rt_src):
    w = _make_trapped_wal_env(rt_src)
    S, U, G_env, G_obj = w['S'], w['U'], w['G_env'], w['G']

    def mock_argb(a, r, g, b):
        return (int(a) << 24) | (int(r) << 16) | (int(g) << 8) | int(b)

    G_env.rawset('ARGB', mock_argb)
    drawn_calls = []
    created_tex = []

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

    hero_anim = LuaTable({'可视': True})
    U.rawset('游戏动画', LuaTable({'魔法盾': hero_anim}))
    shelp = LuaTable()
    S.rawset('shelp', shelp)
    shield_script = LuaTable({'状态消失': lambda tid=None, ex=None: hero_anim.rawset('可视', False)})
    S.rawset('游戏状态组', LuaTable({'魔法盾': LuaTable({'标识': '魔法盾', '不可叠加': True, '脚本': shield_script})}))

    plays = []

    def create_anim(pack_name):
        anim = LuaTable({'可视': False})
        anim.rawset('播放_绑定', lambda act, ox, oy, cnt, follow, spd, cb, tid: plays.append((act, ox, oy, cnt, follow, spd, cb, tid)))
        anim.rawset('销毁', lambda: anim.rawset('可视', False))
        return anim

    G_obj.rawset('创建动画', create_anim)
    S.rawget('script_setting').rawget('Gly独').rawset('创建动画', create_anim)

    def make_buffs(names):
        t = LuaTable()
        for idx, n in enumerate(names, 1):
            t.rawset(idx, LuaTable({'取标识': lambda n=n: n, '已销毁': lambda: False, '已经消失': lambda: False}))
        return t

    def make_actor(actor_id, x, y, *, hp=800, mode=2, faction='己方', owner=None, owner_id=None, buffs=()):
        actor = LuaTable({
            'id': actor_id,
            '可视': True,
            '出生中': False,
            '已经消失': False,
            '彻底消失': False,
            '所属阵营': faction,
            '血条显示方式': mode,
            '焦点': False,
            '血条偏移': -50,
            '屏幕坐标': LuaTable({'x': x, 'y': y}),
            '属性': LuaTable({'hp': hp, 'maxhp': hp, '模型大小': 1, '可视': True}),
            '血条_遮罩精灵': LuaTable({'宽度': 48, '高度': 6}),
            '血条_显示精灵': LuaTable({'宽度': 48, '高度': 6}),
            'BUFF组': make_buffs(buffs),
            '显示血条': lambda self_a, *args: None,
            '清除状态': lambda self_a, name: self_a.rawset('BUFF组', LuaTable()) or True,
            '增加状态': lambda self_a, name, src=None, cfg=None, *ex: (self_a.rawset('BUFF组', make_buffs((name,))), True)[1],
        })
        if owner is not None:
            actor.rawset('宠物配置', LuaTable({'主人': owner}))
        if owner_id is not None:
            actor.rawset('主人id', owner_id)
        return actor

    # Intentionally DO NOT even call 类_事件.显示血条 or 类_事件.发生伤害 to prove independence!
    hero = make_actor(0, 200, 300, buffs=('魔法盾', '神圣战甲术'))
    merc = make_actor(777, 260, 300, hp=800, buffs=('魔法盾',))
    pet_tbl = make_actor(901, 100, 100, owner=hero, buffs=('幽灵盾',))
    pet_num_owner = make_actor(902, 120, 100, owner=0, buffs=('铁布衫',))
    pet_owner_id = make_actor(903, 140, 100, owner_id=0, buffs=('破血狂杀',))
    clone_actor = make_actor(888, 320, 300, buffs=('凝血离魂',))
    enemy = make_actor(501, 400, 300, faction='敌方', buffs=('魔法盾',))
    npc = make_actor(502, 420, 300, faction='友方', buffs=('魔法盾',))

    S.rawset('Hero', hero)
    S.rawset('屏幕事件组', LuaTable({
        1: merc, 2: pet_tbl, 3: pet_num_owner, 4: pet_owner_id, 5: clone_actor, 6: enemy, 7: npc
    }))
    U.rawset('佣兵对象', LuaTable({'id': 777}))
    U.rawset('胚子考虑', lambda: LuaTable({'分身术': clone_actor}))

    pf = G_env.rawget('__gm_pickup_frame_v299')
    pf(U, G_obj)

    # 1. Single S.Hero.显示血条(hero) call draws squares for Hero (2) + Merc (1) + 3 pets (3) + Clone (1) = 7 squares (14 calls)
    #    and ZERO for enemy/npc!
    drawn_calls.clear()
    hero.rawget('显示血条')(hero)
    assert len(drawn_calls) == 14, f'Expected 14 draw calls (7 squares across Hero+Merc+3 pets+Clone), got {len(drawn_calls)}'
    assert len(created_tex) == 7

    # 2. Mercenary Magic Shield hit animation via direct HP mutation (no 类_事件.发生伤害 call at all!)
    plays.clear()
    hero.rawget('增加状态')(hero, '魔法盾', hero, LuaTable({'持续时间': 0, '伤害减免': 60, '抵抗真伤': 30}))
    assert len(plays) == 1 and plays[0][0] == '魔法盾_持续'
    pf(U, G_obj)  # baselines last_merc_hp = 800

    # Direct HP drop (800 -> 720) -> pickup_frame detects it and plays 魔法盾_受伤!
    plays.clear()
    w['clock_ms'][0] += 500.0
    merc.rawget('属性').rawset('hp', 720)
    pf(U, G_obj)
    assert len(plays) == 1 and plays[0][0] == '魔法盾_受伤' and plays[0][7] == 777

    # 650ms failsafe recovery (even if engine never fires 帧函数!) -> automatically returns to 魔法盾_持续!
    plays.clear()
    w['clock_ms'][0] += 650.0
    pf(U, G_obj)
    assert len(plays) == 1 and plays[0][0] == '魔法盾_持续' and plays[0][7] == 777

    # Heal (720 -> 780) -> NO 魔法盾_受伤
    plays.clear()
    w['clock_ms'][0] += 500.0
    merc.rawget('属性').rawset('hp', 780)
    pf(U, G_obj)
    assert plays == []

    # 200x hoisted HP-drop + failsafe recovery loop + Hero.显示血条 render loop
    merc.rawget('属性').rawset('hp', 50000)
    pf(U, G_obj)
    for i in range(200):
        drawn_calls.clear()
        hero.rawget('显示血条')(hero)
        assert len(drawn_calls) == 12
        plays.clear()
        w['clock_ms'][0] += 300.0
        merc.rawget('属性').rawset('hp', 50000 - (i + 1) * 10)
        pf(U, G_obj)
        assert len(plays) == 1 and plays[0][0] == '魔法盾_受伤'
        plays.clear()
        w['clock_ms'][0] += 700.0
        pf(U, G_obj)
        assert len(plays) == 1 and plays[0][0] == '魔法盾_持续'

    assert len(created_tex) == 7
    assert not w['traps_triggered'], f'Traps triggered: {w["traps_triggered"]}'
    print('V352_HERO_PASS_ALLY_SQUARES_AND_MERC_HP_DROP_HIT_ANIM_PASS (200x hoisted)!')


def main():
    mods_o, rt_src = test_diff_syntax_version_and_bytecode()
    test_v352_hero_pass_ally_squares_and_merc_hit_fallback(rt_src)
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

    out_bytes = (W / 'game_v352.res').read_bytes()
    out_sha = hashlib.sha256(out_bytes).hexdigest()
    report = {
        'version': 'v1.352',
        'status': 'PASS',
        'all_passed': True,
        'sha256': out_sha,
        'tested_files': {
            'game_v352.res': out_sha,
            'runtime_v352.lua': hashlib.sha256((W / 'runtime_v352.lua').read_bytes()).hexdigest(),
            'patch_v352.py': hashlib.sha256((W / 'patch_v352.py').read_bytes()).hexdigest(),
        },
        'scope': 'Hero.显示血条 pass ally buff squares + per-frame HP-drop merc shield hit anim & recovery',
        'checks': [
            'outer_diff_restricted_to_12_14_30_and_trees_valid',
            'm12_76_window_title_and_m12_22232_version_1_352_verified',
            'm12_37_zero_jmp_below_params_preserved',
            'm14_253_m14_99_m14_256_wal_bytecode_hooks_verified',
            'strict_lua51_syntax_zero_gbk_0x5c_zero_rawset_and_luajit20_200_local_audit_pass',
            'v352_hero_pass_ally_squares_and_merc_hp_drop_hit_anim_200x_pass',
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
    (W / 'validation_v352.json').write_text(text, encoding='utf-8')
    (W.parent / 'docs' / 'reports' / 'validation_v352.json').write_text(text, encoding='utf-8')
    print('ALL v1.352 TESTS PASSED!')


if __name__ == '__main__':
    main()
