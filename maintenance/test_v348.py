"""Targeted verification suite for v1.348:
1. Outer resource diff strictly [12, 14, 30] + Dump.rebuild() + trees() + m12/76 window title
   & m12/22232 login UI version string checks ('1.348', '不烧心版 1.348', zero leftover '1.347')
2. Strict Lua 5.1 syntax parse, GBK 0x5C check, ZERO rawset in runtime_v348.lua, and LuaJIT 2.0
   200-active-local limit AST audit across every function/block (<= 195 active locals)
3. m12/37 zero JMP A < params + m14/253, m14/99, and m14/256 WAL bytecode hooks intact
4. Mercenary Magic Shield sync & animation verification (with rawset & Gly独.__newindex traps):
   - Casting 魔法盾 (levels 0..5: 伤害减免 20..60, 抵抗真伤 10..30) applies infinite-duration
     (持续时间=0) 魔法盾 with identical 伤害减免 and 抵抗真伤 to summoned alive mercenary
   - Independent animation created via Gly独.创建动画('法师技能') and bound via
     播放_绑定('魔法盾_持续', 0, 0, 0, true, 1, nil, merc.id)
   - Recasting (upgrade/same/downgrade) replaces merc 魔法盾 without stacking and rebinds anim
   - 魔法盾 状态消失 wrapper registered in S.shelp: non-zero id cleans up only merc anim
     without hiding Hero Ux雌.游戏动画.魔法盾; id==0 hides Hero anim without touching merc anim
   - Merc absent/dead during cast is skipped; summoning/reviving later does NOT auto-apply
     until Hero recasts
   - Frame tick cleans up merc anim on merc death, map change/dismiss, or buff removal
   - Save load guard (S.__gm_loading_save_v299=true) skips merc sync; Hero replacement re-hooks
   - 200x hoisted recast loop passes with zero leaks & zero trap triggers
5. Direct & recent regressions: v1.347 boss cycle + v1.346 + v1.345 + v1.342 + v1.341 + v1.340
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

W = Path(__file__).resolve().parent
PREV_SHA = '851140719965aa1bfc4b2fb7a3ef510659c9fe24ad86ab91927b22ad752ca832'


def extract_runtime_v348(m14):
    p = m14.protos[781]
    hits = [v for v in p.kgc if isinstance(v, bytes) and v.startswith(b'-- Guimeng v1.348 runtime helper')]
    assert len(hits) == 1, f'Expected 1 runtime_v348.lua string in 14/781, found {len(hits)}'
    return hits[0].decode('gbk')


def test_diff_syntax_version_and_bytecode():
    base_bytes = (W / 'game_v347.res').read_bytes()
    out_bytes = (W / 'game_v348.res').read_bytes()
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
    assert '1.348' in m12_76_strs and '不烧心版 1.348' in m12_76_strs, f'm12/76 missing 1.348: {m12_76_strs}'
    m12_22232_strs = [v.decode('gbk', 'replace') for v in mods_o[12].protos[22232].kgc if isinstance(v, bytes)]
    assert '不烧心版 1.348' in m12_22232_strs, 'm12/22232 missing 不烧心版 1.348'

    for mid in (12, 14, 30):
        for p in mods_o[mid].protos:
            for v in p.kgc:
                if isinstance(v, bytes) and not v.startswith(b'-- Guimeng v1.348'):
                    assert b'v1.347' not in v, f'Leftover v1.347 in m{mid}/{p.idx}'
                    if mid == 12 and p.idx in (76, 22232):
                        assert b'1.347' not in v, f'Leftover 1.347 in m12/{p.idx}'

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

    rt_src = extract_runtime_v348(mods_o[14])
    assert rt_src == (W / 'runtime_v348.lua').read_text(encoding='utf-8')
    assert 'rawset' not in rt_src, 'runtime_v348.lua must not contain rawset'
    for ch in rt_src:
        b = ch.encode('gbk')
        assert not (len(b) == 2 and b[1] == 0x5C), f'GBK 0x5C hazard: {ch!r}'
    syntax_check(rt_src)
    max_locals, max_fn = assert_luajit20_local_limits(rt_src, max_limit=195)
    print(f'DIFF_SYNTAX_VERSION_BYTECODE_V348_PASS (runtime_v348 max_active_locals={max_locals})!')
    return mods_o, rt_src


def test_v348_merc_magic_shield(rt_src):
    w = _make_trapped_wal_env(rt_src)
    S = w['S']
    G_env = w['G_env']
    U = w['U']
    G_obj = w['G']

    # Setup Hero Magic Shield animation (Ux雌.游戏动画.魔法盾)
    hero_anim = LuaTable({'可视': True})
    U.rawset('游戏动画', LuaTable({'魔法盾': hero_anim}))

    # Setup S.shelp + Sys.run('fun', fn, args) enforcing S.shelp registration
    shelp = LuaTable()
    S.rawset('shelp', shelp)
    disappear_calls = []

    def orig_disappear(target_id=None, extra=None):
        disappear_calls.append(target_id)
        hero_anim.rawset('可视', False)

    shelp.rawset(str(orig_disappear), LuaTable({'msg': '【状态/魔法盾】', 'fname': '状态消失', 'sid': 99}))
    shield_script = LuaTable({'状态消失': orig_disappear})
    shield_status = LuaTable({'标识': '魔法盾', '不可叠加': True, '脚本': shield_script})
    S.rawset('游戏状态组', LuaTable({'魔法盾': shield_status}))

    def sys_run(kind, fn, args):
        assert kind == 'fun'
        # Real m14/424 S.fun silently drops callbacks missing from S.shelp!
        if shelp.rawget(str(fn)) is None:
            return False, None
        a1 = args.rawget(1) if isinstance(args, LuaTable) else None
        a2 = args.rawget(2) if isinstance(args, LuaTable) else None
        return True, fn(a1, a2)

    def make_actor(actor_id, hp=500):
        attr = LuaTable({'hp': hp, '附加_伤害减免': 0, '附加_抵抗真伤': 0})
        buffs = LuaTable()
        actor = LuaTable({
            'id': actor_id,
            '属性': attr,
            'BUFF组': buffs,
            '已经消失': False,
            '彻底消失': False,
        })

        def clear_status(self_a, name):
            blist = self_a.rawget('BUFF组')
            removed = False
            kept = []
            for idx in range(1, blist.length() + 1):
                b = blist.rawget(idx)
                if b is not None and b.rawget('取标识')() == name:
                    if not b.rawget('已销毁')():
                        b.rawget('销毁')()
                    removed = True
                elif b is not None:
                    kept.append(b)
            new_list = LuaTable()
            for j, item in enumerate(kept, 1):
                new_list.rawset(j, item)
            self_a.rawset('BUFF组', new_list)
            return removed

        def add_status(self_a, name, src_obj=None, cfg=None, *extra):
            if name == '魔法盾':
                clear_status(self_a, name)
            dmg_red = (cfg.rawget('伤害减免') or 0) if isinstance(cfg, LuaTable) else 0
            true_res = (cfg.rawget('抵抗真伤') or 0) if isinstance(cfg, LuaTable) else 0
            dur = (cfg.rawget('持续时间') if isinstance(cfg, LuaTable) else 0)
            a_tbl = self_a.rawget('属性')
            a_tbl.rawset('附加_伤害减免', (a_tbl.rawget('附加_伤害减免') or 0) + dmg_red)
            a_tbl.rawset('附加_抵抗真伤', (a_tbl.rawget('附加_抵抗真伤') or 0) + true_res)
            state_box = {'destroyed': False, 'gone': False}

            def destroy_buff():
                if state_box['destroyed']:
                    return
                state_box['destroyed'] = True
                state_box['gone'] = True
                a_tbl.rawset('附加_伤害减免', (a_tbl.rawget('附加_伤害减免') or 0) - dmg_red)
                a_tbl.rawset('附加_抵抗真伤', (a_tbl.rawget('附加_抵抗真伤') or 0) - true_res)
                fn = shield_script.rawget('状态消失')
                if fn is not None and name == '魔法盾':
                    sys_run('fun', fn, LuaTable({1: self_a.rawget('id'), 2: cfg}))

            buff = LuaTable({
                '取标识': lambda: name,
                '已销毁': lambda: state_box['destroyed'],
                '已经消失': lambda: state_box['gone'],
                '销毁': destroy_buff,
                '持续时间': dur,
                '伤害减免': dmg_red,
                '抵抗真伤': true_res,
            })
            bl = self_a.rawget('BUFF组')
            bl.rawset(bl.length() + 1, buff)
            return True

        actor.rawset('清除状态', clear_status)
        actor.rawset('增加状态', add_status)
        return actor

    # Track created mercenary shield animations via Gly独.创建动画 (read-only on Gly独!)
    created_anims = []

    def create_anim(pack_name):
        assert pack_name == '法师技能', pack_name
        rec = {'pack': pack_name, 'visible': False, 'destroyed': False, 'plays': []}
        anim = LuaTable({'可视': False})

        def play_bind(act, ox, oy, cnt, follow, spd, cb, tid):
            rec['plays'].append((act, ox, oy, cnt, follow, spd, cb, tid))
            rec['visible'] = True

        def destroy_anim():
            rec['destroyed'] = True
            rec['visible'] = False
            anim.rawset('可视', False)

        anim.rawset('播放_绑定', play_bind)
        anim.rawset('销毁', destroy_anim)
        rec['tbl'] = anim
        created_anims.append(rec)
        return anim

    # Attach 创建动画 to underlying Gly独 table (before trap or via raw underlying)
    # _make_trapped_wal_env's G_obj has a __newindex trap; use underlying backing dict via rawset
    G_obj.rawset('创建动画', create_anim)
    S.rawget('script_setting').rawget('Gly独').rawset('创建动画', create_anim)

    hero = make_actor(0, hp=1000)
    merc = make_actor(777, hp=800)
    S.rawset('Hero', hero)
    S.rawset('屏幕事件组', LuaTable({1: merc}))
    U.rawset('佣兵对象', LuaTable({'id': 777}))

    pf = G_env.rawget('__gm_pickup_frame_v299')
    assert callable(pf)
    # Run one frame to ensure hook installation
    pf(U, G_obj)

    def cast_hero_shield(level):
        reductions = [20, 30, 40, 50, 55, 60]
        red = reductions[level]
        res = (red + 1) // 2
        hero.rawget('清除状态')(hero, '魔法盾')
        hero_anim.rawset('可视', True)
        ok = hero.rawget('增加状态')(hero, '魔法盾', hero, LuaTable({
            '持续时间': 0,
            '伤害减免': red,
            '抵抗真伤': res,
        }))
        assert ok is True
        return red, res

    # 1. Normal cast levels 0..5 -> merc gets exact same attributes + infinite duration + bound anim
    for lv in range(6):
        red, res = cast_hero_shield(lv)
        assert hero.rawget('属性').rawget('附加_伤害减免') == red
        assert hero.rawget('属性').rawget('附加_抵抗真伤') == res
        assert merc.rawget('属性').rawget('附加_伤害减免') == red, (lv, merc.rawget('属性').rawget('附加_伤害减免'))
        assert merc.rawget('属性').rawget('附加_抵抗真伤') == res
        mb = merc.rawget('BUFF组')
        assert mb.length() == 1
        assert mb.rawget(1).rawget('持续时间') == 0
        assert hero_anim.rawget('可视') is True, 'Hero shield anim must stay visible after merc recast'
        last_anim = created_anims[-1]
        assert not last_anim['destroyed'] and last_anim['tbl'].rawget('可视') is True
        assert last_anim['plays'] == [('魔法盾_持续', 0, 0, 0, True, 1, None, 777)]
        if lv > 0:
            assert created_anims[-2]['destroyed'] is True

    # 2. Downgrade recast (lv 5 -> lv 1) replaces cleanly without stacking
    red, res = cast_hero_shield(1)
    assert merc.rawget('属性').rawget('附加_伤害减免') == 30
    assert merc.rawget('属性').rawget('附加_抵抗真伤') == 15
    assert merc.rawget('BUFF组').length() == 1

    # 3. Merc loses 魔法盾 (e.g. death) -> only merc anim is cleaned up; Hero anim remains visible!
    active_merc_anim = created_anims[-1]
    disappear_calls.clear()
    merc.rawget('清除状态')(merc, '魔法盾')
    assert active_merc_anim['destroyed'] is True
    assert hero_anim.rawget('可视') is True, 'Merc shield disappearance must NOT hide Hero shield!'
    assert disappear_calls == [], 'Original Hero disappear callback must not run for merc id'

    # 4. Hero loses 魔法盾 (id=0) -> Hero anim hidden, merc shield anim unaffected
    cast_hero_shield(5)
    disappear_calls.clear()
    merc_anim_keep = created_anims[-1]
    hero.rawget('清除状态')(hero, '魔法盾')
    assert hero_anim.rawget('可视') is False
    assert disappear_calls == [0]
    assert not merc_anim_keep['destroyed'] and merc_anim_keep['tbl'].rawget('可视') is True

    # 5. Frame tick cleans up merc anim when merc dies (hp=0) or leaves screen
    merc.rawget('属性').rawset('hp', 0)
    pf(U, G_obj)
    assert merc_anim_keep['destroyed'] is True

    # 6. Merc dead during cast -> skipped; reviving later does NOT auto-apply until Hero recasts
    anim_count_before = len(created_anims)
    merc.rawget('清除状态')(merc, '魔法盾')
    cast_hero_shield(4)
    assert merc.rawget('BUFF组').length() == 0
    assert len(created_anims) == anim_count_before
    # Revive merc and tick several frames -> still NO auto-apply
    merc.rawget('属性').rawset('hp', 800)
    pf(U, G_obj)
    pf(U, G_obj)
    assert merc.rawget('BUFF组').length() == 0
    assert len(created_anims) == anim_count_before
    # Hero recasts -> now merc receives it
    cast_hero_shield(4)
    assert merc.rawget('BUFF组').length() == 1
    assert merc.rawget('属性').rawget('附加_伤害减免') == 55
    assert merc.rawget('属性').rawget('附加_抵抗真伤') == 28

    # 7. Map change / merc removed from 屏幕事件组 -> frame tick cleans up anim
    anim_before_map = created_anims[-1]
    S.rawset('屏幕事件组', LuaTable())
    pf(U, G_obj)
    assert anim_before_map['destroyed'] is True
    # Restore merc on screen
    S.rawset('屏幕事件组', LuaTable({1: merc}))

    # 8. Save load guard: S.__gm_loading_save_v299=true skips merc sync
    merc.rawget('清除状态')(merc, '魔法盾')
    anim_before_load = len(created_anims)
    S.rawset('__gm_loading_save_v299', True)
    cast_hero_shield(5)
    S.rawset('__gm_loading_save_v299', False)
    assert merc.rawget('BUFF组').length() == 0
    assert len(created_anims) == anim_before_load

    # 9. Hero object replacement -> pickup_frame re-installs hook
    hero2 = make_actor(0, hp=1200)
    S.rawset('Hero', hero2)
    hero = hero2
    pf(U, G_obj)
    cast_hero_shield(3)
    assert merc.rawget('属性').rawget('附加_伤害减免') == 50
    assert merc.rawget('属性').rawget('附加_抵抗真伤') == 25

    # 10. 200x hoisted recast loop across levels 0..5
    for i in range(200):
        red, res = cast_hero_shield(i % 6)
        assert merc.rawget('BUFF组').length() == 1
        assert merc.rawget('属性').rawget('附加_伤害减免') == red
        assert merc.rawget('属性').rawget('附加_抵抗真伤') == res
        assert hero_anim.rawget('可视') is True
        assert not created_anims[-1]['destroyed']
        assert created_anims[-2]['destroyed'] is True

    assert not w['traps_triggered'], f'Traps triggered: {w["traps_triggered"]}'
    print('MERC_MAGIC_SHIELD_V348_PASS (200x hoisted, sync + anim + Hero isolation + absent/dead/load guards)!')


def main():
    mods_o, rt_src = test_diff_syntax_version_and_bytecode()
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

    out_bytes = (W / 'game_v348.res').read_bytes()
    out_sha = hashlib.sha256(out_bytes).hexdigest()
    report = {
        'version': 'v1.348',
        'status': 'PASS',
        'all_passed': True,
        'sha256': out_sha,
        'tested_files': {
            'game_v348.res': out_sha,
            'runtime_v348.lua': hashlib.sha256((W / 'runtime_v348.lua').read_bytes()).hexdigest(),
            'patch_v348.py': hashlib.sha256((W / 'patch_v348.py').read_bytes()).hexdigest(),
        },
        'scope': 'runtime merc Magic Shield sync + independent shield animation',
        'checks': [
            'outer_diff_restricted_to_12_14_30_and_trees_valid',
            'm12_76_window_title_and_m12_22232_version_1_348_verified',
            'm12_37_zero_jmp_below_params_preserved',
            'm14_253_m14_99_m14_256_wal_bytecode_hooks_verified',
            'strict_lua51_syntax_zero_gbk_0x5c_zero_rawset_and_luajit20_200_local_audit_pass',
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
    (W / 'validation_v348.json').write_text(text, encoding='utf-8')
    (W.parent / 'docs' / 'reports' / 'validation_v348.json').write_text(text, encoding='utf-8')
    print('ALL v1.348 TESTS PASSED!')


if __name__ == '__main__':
    main()
