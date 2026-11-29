"""Targeted verification suite for v1.350:
1. Outer resource diff strictly [12, 14, 30] + Dump.rebuild() + trees() + m12/76 window title
   & m12/22232 login UI version string checks ('1.350', '不烧心版 1.350', zero leftover '1.349')
2. Strict Lua 5.1 syntax parse, GBK 0x5C check, ZERO rawset in runtime_v350.lua, and LuaJIT 2.0
   200-active-local limit AST audit across every function/block (<= 195 active locals)
3. m12/37 zero JMP A < params + m14/253, m14/99, and m14/256 WAL bytecode hooks intact
4. Mercenary Magic Shield hit animation verification (with rawset & Gly独.__newindex traps):
   - When merc holds 魔法盾 and 类_事件.发生伤害 deals HP damage while merc survives
     (0 < hp_after < hp_before), plays 播放_绑定('魔法盾_受伤', 0, 0, 1, true, 1, cb, merc.id)
   - Callback cb is registered in S.shelp; intermediate frames (cur < max) do nothing;
     final frame (cur == max) switches back to 播放_绑定('魔法盾_持续', 0, 0, 0, true, 1, nil, merc.id)
   - Miss/dodge (0 damage), heal, lethal hit (hp_after <= 0), or hits on non-merc entities
     do NOT trigger 魔法盾_受伤
   - Hero Ux雌.游戏动画.魔法盾 stays isolated; 200x hoisted hit/recover loop passes with
     single reused callback (zero S.shelp growth) and zero trap triggers
5. Direct & recent regressions: v1.349 + v1.348 + v1.347 + v1.346 + v1.345 + v1.342 + v1.341
   + v1.340 + v1.339 + v1.338 + v1.335.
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
from test_v349 import test_v349_friendly_hp_buff_squares

W = Path(__file__).resolve().parent
PREV_SHA = '9c3838092d8c7222b3392bb8457e946ac9a912cc42dba7c80d3d683b9e34b7ec'


def extract_runtime_v350(m14):
    p = m14.protos[781]
    hits = [v for v in p.kgc if isinstance(v, bytes) and v.startswith(b'-- Guimeng v1.350 runtime helper')]
    assert len(hits) == 1, f'Expected 1 runtime_v350.lua string in 14/781, found {len(hits)}'
    return hits[0].decode('gbk')


def test_diff_syntax_version_and_bytecode():
    base_bytes = (W / 'game_v349.res').read_bytes()
    out_bytes = (W / 'game_v350.res').read_bytes()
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
    assert '1.350' in m12_76_strs and '不烧心版 1.350' in m12_76_strs, f'm12/76 missing 1.350: {m12_76_strs}'
    m12_22232_strs = [v.decode('gbk', 'replace') for v in mods_o[12].protos[22232].kgc if isinstance(v, bytes)]
    assert '不烧心版 1.350' in m12_22232_strs, 'm12/22232 missing 不烧心版 1.350'

    for mid in (12, 14, 30):
        for p in mods_o[mid].protos:
            for v in p.kgc:
                if isinstance(v, bytes) and not v.startswith(b'-- Guimeng v1.350'):
                    assert b'v1.349' not in v, f'Leftover v1.349 in m{mid}/{p.idx}'
                    if mid == 12 and p.idx in (76, 22232):
                        assert b'1.349' not in v, f'Leftover 1.349 in m12/{p.idx}'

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

    rt_src = extract_runtime_v350(mods_o[14])
    assert rt_src == (W / 'runtime_v350.lua').read_text(encoding='utf-8')
    assert 'rawset' not in rt_src, 'runtime_v350.lua must not contain rawset'
    for ch in rt_src:
        b = ch.encode('gbk')
        assert not (len(b) == 2 and b[1] == 0x5C), f'GBK 0x5C hazard: {ch!r}'
    syntax_check(rt_src)
    max_locals, max_fn = assert_luajit20_local_limits(rt_src, max_limit=195)
    print(f'DIFF_SYNTAX_VERSION_BYTECODE_V350_PASS (runtime_v350 max_active_locals={max_locals})!')
    return mods_o, rt_src


def test_v350_merc_shield_hit_anim(rt_src):
    w = _make_trapped_wal_env(rt_src)
    S, U, G_env, G_obj = w['S'], w['U'], w['G_env'], w['G']

    hero_anim = LuaTable({'可视': True})
    U.rawset('游戏动画', LuaTable({'魔法盾': hero_anim}))

    shelp = LuaTable()
    S.rawset('shelp', shelp)
    shield_script = LuaTable({'状态消失': lambda tid=None, ex=None: hero_anim.rawset('可视', False)})
    S.rawset('游戏状态组', LuaTable({'魔法盾': LuaTable({'标识': '魔法盾', '不可叠加': True, '脚本': shield_script})}))

    plays = []

    def create_anim(pack_name):
        assert pack_name == '法师技能'
        anim = LuaTable({'可视': False})
        anim.rawset('播放_绑定', lambda act, ox, oy, cnt, follow, spd, cb, tid: plays.append((act, ox, oy, cnt, follow, spd, cb, tid)))
        anim.rawset('销毁', lambda: anim.rawset('可视', False))
        return anim

    G_obj.rawset('创建动画', create_anim)
    S.rawget('script_setting').rawget('Gly独').rawset('创建动画', create_anim)

    def make_actor(actor_id, hp=800):
        buffs = LuaTable()
        actor = LuaTable({
            'id': actor_id,
            '属性': LuaTable({'hp': hp, 'maxhp': hp}),
            'BUFF组': buffs,
            '已经消失': False,
            '彻底消失': False,
        })

        def clear_status(self_a, name):
            self_a.rawset('BUFF组', LuaTable())
            return True

        def add_status(self_a, name, src_obj=None, cfg=None, *extra):
            b = LuaTable({'取标识': lambda: name, '已销毁': lambda: False, '已经消失': lambda: False})
            self_a.rawset('BUFF组', LuaTable({1: b}))
            return True

        actor.rawset('清除状态', clear_status)
        actor.rawset('增加状态', add_status)
        return actor

    def orig_ev_dmg(self_a, attacker=None, dmg=0, a3=None, a4=None, hit_type=1, *rest):
        if hit_type == 0 or dmg <= 0:
            return False
        attr = self_a.rawget('属性')
        cur = attr.rawget('hp')
        nxt = max(0, cur - dmg)
        attr.rawset('hp', nxt)
        return True

    ev_cls = LuaTable({'发生伤害': orig_ev_dmg})
    G_env.rawset('类_事件', ev_cls)

    hero = make_actor(0, hp=1000)
    merc = make_actor(777, hp=800)
    other = make_actor(999, hp=500)
    S.rawset('Hero', hero)
    S.rawset('屏幕事件组', LuaTable({1: merc, 2: other}))
    U.rawset('佣兵对象', LuaTable({'id': 777}))

    pf = G_env.rawget('__gm_pickup_frame_v299')
    pf(U, G_obj)

    # Cast Hero Magic Shield -> syncs to merc + plays 魔法盾_持续
    hero.rawget('增加状态')(hero, '魔法盾', hero, LuaTable({'持续时间': 0, '伤害减免': 60, '抵抗真伤': 30}))
    assert len(plays) == 1 and plays[-1][0] == '魔法盾_持续' and plays[-1][7] == 777

    # 1. Miss (hit_type=0) & 0-damage -> NO 魔法盾_受伤
    plays.clear()
    ev_cls.rawget('发生伤害')(merc, other, 50, None, None, 0)
    ev_cls.rawget('发生伤害')(merc, other, 0, None, None, 1)
    assert plays == [], f'Miss/0-damage must not trigger shield hit anim: {plays}'

    # 2. Hit on another entity -> NO 魔法盾_受伤
    ev_cls.rawget('发生伤害')(other, merc, 40, None, None, 1)
    assert plays == []

    # 3. Actual damage on merc while alive -> plays 魔法盾_受伤 with S.shelp-registered callback
    ev_cls.rawget('发生伤害')(merc, other, 50, None, None, 1)
    assert len(plays) == 1
    act, ox, oy, cnt, follow, spd, cb, tid = plays[0]
    assert (act, ox, oy, cnt, follow, spd, tid) == ('魔法盾_受伤', 0, 0, 1, True, 1, 777)
    assert callable(cb)
    assert shelp.rawget(str(cb)) is not None, 'Hit done callback must be registered in S.shelp'
    assert hero_anim.rawget('可视') is True

    # 4. Frame callback: intermediate frame does nothing; final frame returns to 魔法盾_持续
    plays.clear()
    cb(2, 6)
    assert plays == []
    cb(6, 6)
    assert len(plays) == 1
    assert plays[0] == ('魔法盾_持续', 0, 0, 0, True, 1, None, 777)

    # 5. Lethal hit (hp -> 0) -> NO 魔法盾_受伤; pickup_frame cleans up anim
    plays.clear()
    ev_cls.rawget('发生伤害')(merc, other, 9999, None, None, 1)
    assert merc.rawget('属性').rawget('hp') == 0
    assert plays == [], f'Lethal hit must not play 魔法盾_受伤: {plays}'
    pf(U, G_obj)
    assert S.rawget('__gm_merc_shield_state_v348').rawget('anim') is None

    # 6. Revive & recast -> 200x hoisted hit/recover cycle with reused callback (zero shelp growth)
    merc.rawget('属性').rawset('hp', 50000)
    hero.rawget('增加状态')(hero, '魔法盾', hero, LuaTable({'持续时间': 0, '伤害减免': 60, '抵抗真伤': 30}))
    shelp_keys_before = len(shelp._map) if hasattr(shelp, '_map') else None
    for _ in range(200):
        plays.clear()
        ev_cls.rawget('发生伤害')(merc, other, 10, None, None, 1)
        assert len(plays) == 1 and plays[0][0] == '魔法盾_受伤'
        hit_cb = plays[0][6]
        assert hit_cb is cb, 'Hit callback must be reused without per-hit closure allocation'
        plays.clear()
        hit_cb(6, 6)
        assert len(plays) == 1 and plays[0][0] == '魔法盾_持续'
    if shelp_keys_before is not None:
        assert len(shelp._map) == shelp_keys_before

    assert not w['traps_triggered'], f'Traps triggered: {w["traps_triggered"]}'
    print('MERC_SHIELD_HIT_ANIM_V350_PASS (200x hoisted, damage->魔法盾_受伤->魔法盾_持续, miss/lethal/other guards)!')


def main():
    mods_o, rt_src = test_diff_syntax_version_and_bytecode()
    test_v350_merc_shield_hit_anim(rt_src)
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

    out_bytes = (W / 'game_v350.res').read_bytes()
    out_sha = hashlib.sha256(out_bytes).hexdigest()
    report = {
        'version': 'v1.350',
        'status': 'PASS',
        'all_passed': True,
        'sha256': out_sha,
        'tested_files': {
            'game_v350.res': out_sha,
            'runtime_v350.lua': hashlib.sha256((W / 'runtime_v350.lua').read_bytes()).hexdigest(),
            'patch_v350.py': hashlib.sha256((W / 'patch_v350.py').read_bytes()).hexdigest(),
        },
        'scope': 'runtime merc Magic Shield hit animation (魔法盾_受伤 -> 魔法盾_持续)',
        'checks': [
            'outer_diff_restricted_to_12_14_30_and_trees_valid',
            'm12_76_window_title_and_m12_22232_version_1_350_verified',
            'm12_37_zero_jmp_below_params_preserved',
            'm14_253_m14_99_m14_256_wal_bytecode_hooks_verified',
            'strict_lua51_syntax_zero_gbk_0x5c_zero_rawset_and_luajit20_200_local_audit_pass',
            'v350_merc_shield_hit_anim_200x_pass',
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
    (W / 'validation_v350.json').write_text(text, encoding='utf-8')
    (W.parent / 'docs' / 'reports' / 'validation_v350.json').write_text(text, encoding='utf-8')
    print('ALL v1.350 TESTS PASSED!')


if __name__ == '__main__':
    main()
