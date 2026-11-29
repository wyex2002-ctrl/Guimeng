"""Comprehensive verification suite for v1.356:
1. Outer diff strictly [12, 14, 22, 30], Dump.rebuild(), trees(), m12/37 zero JMP A < params,
   m12/76 & m12/22232 version '1.356' (zero leftover '1.355'), zero rawset, zero GBK 0x5C,
   zero plaintext AC leak, LuaJIT 2.0 <= 195 active locals.
2. N-key Save button completely removed (never created; hides/disables if present).
3. 11x item drop restored to 1x across all 247 m12 monster drop callbacks; 3x gold drop restored
   to 1x in BOTH m12/14 (PC 223) and m22/96 (PC 121).
4. All Hero + Mercenary skill MP costs halved (floor(mp/2), min 1, 0 stays 0), m14/221 PC 364 hook
   verified, no double-halving, level-up re-halving works, 前尘忆梦 isolated.
5. Same-series save compatibility: v1.355 (fmt=2, patch=1.355) manifest verifies cleanly under v1.356.
6. Full v1.355 anti-tamper groups 1-5 + v1.354..v1.335 regressions.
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
from test_v344 import assert_luajit20_local_limits
from test_v347 import test_v347_chilong_boss_cycle
from test_v348 import test_v348_merc_magic_shield
from test_v352 import test_v352_hero_pass_ally_squares_and_merc_hit_fallback
from test_v353 import test_v353_hotbar_drag_nocd_exploit_fix
from test_v354 import test_v354_fusion_defense_preservation
from test_v355 import (
    _make_ac_env,
    test_group1_readiness_guard,
    test_group2_controlled_faults,
    test_group3_isolation_compat_and_stale_job,
    test_group4_write_interruption_and_fault_recovery,
    test_group5_economy_antisl_and_combat_guards,
)

W = Path(__file__).resolve().parent
PREV_SHA = 'e718786c77a28250ba28c2506ae055b04b0f86f6b2c8221204362749638e510b'


def extract_runtime_v356(m14):
    p = m14.protos[781]
    hits = [v for v in p.kgc if isinstance(v, bytes) and v.startswith(b'-- Guimeng v1.356 runtime helper')]
    assert len(hits) == 1, f'Expected 1 runtime_v356.lua string in 14/781, found {len(hits)}'
    return hits[0].decode('gbk')


def test_diff_bytecode_and_rates():
    base_bytes = (W / 'game_v355.res').read_bytes()
    out_bytes = (W / 'game_v356.res').read_bytes()
    assert hashlib.sha256(base_bytes).hexdigest() == PREV_SHA

    outer_b, mods_b = decode(base_bytes, (12, 14, 22, 30))
    outer_o, mods_o = decode(out_bytes, (12, 14, 22, 30))

    changed = [i for i in range(outer_b.protos[0].nkgc) if outer_b.protos[0].gc(i) != outer_o.protos[0].gc(i)]
    assert changed == [12, 14, 22, 30], f'Expected outer diff [12, 14, 22, 30], got {changed}'

    for mid in (12, 14, 22, 30):
        raw = mods_o[mid].rebuild()
        assert Dump(raw).rebuild() == raw
        trees(mods_o[mid])

    p37 = mods_o[12].protos[37]
    for pc, ins in enumerate(p37.bc):
        if OPS[ins & 255] == 'JMP':
            a = (ins >> 8) & 255
            assert a >= p37.params

    # 1. Verify ALL 247 monster drop callbacks restored to 1x (zero leftover KSHORT R14, 11 at PC 1174)
    cnt_1x = 0
    cnt_11x = 0
    for p in mods_o[12].protos:
        if len(p.bc) > 1174:
            ins = p.bc[1174]
            if OPS[ins & 255] == 'KSHORT' and ((ins >> 8) & 255) == 14:
                val = (ins >> 16) & 65535
                if val == 1:
                    cnt_1x += 1
                elif val == 11:
                    cnt_11x += 1
    assert cnt_1x >= 247 and cnt_11x == 0, (cnt_1x, cnt_11x)

    # 2. Verify BOTH gold x3 sites restored to 1x
    p14 = mods_o[12].protos[14]
    assert OPS[p14.bc[223] & 255] == 'KSHORT' and ((p14.bc[223] >> 8) & 255) == 6 and ((p14.bc[223] >> 16) & 65535) == 1
    p96 = mods_o[22].protos[96]
    assert OPS[p96.bc[121] & 255] == 'KSHORT' and ((p96.bc[121] >> 8) & 255) == 19 and ((p96.bc[121] >> 16) & 65535) == 1

    # 3. Verify m14/221 PC 364 half-MP bytecode hook
    p221 = mods_o[14].protos[221]
    assert OPS[p221.bc[365] & 255] == 'TGETS' and p221.gc((p221.bc[365] >> 16) & 255) == b'__gm_half_mp_sync_v356'

    # 4. Version strings
    p76_strs = [v.decode('gbk', 'replace') for v in mods_o[12].protos[76].kgc if isinstance(v, bytes)]
    assert any('不烧心版 1.356' in s for s in p76_strs) and not any('1.355' in s for s in p76_strs)
    p22232_strs = [v.decode('gbk', 'replace') for v in mods_o[12].protos[22232].kgc if isinstance(v, bytes)]
    assert any('1.356' in s for s in p22232_strs) and not any('1.355' in s for s in p22232_strs)

    rt = extract_runtime_v356(mods_o[14])
    assert rt == (W / 'runtime_v356_built.lua').read_text(encoding='utf-8')
    assert 'rawset' not in rt
    for forbidden in ('E_HP_FREEZE', 'E_SPEEDHACK_CONFIRMED', 'GMDAT2', 'GMWAL2'):
        assert forbidden not in rt
    for ch in rt:
        b = ch.encode('gbk')
        assert not (len(b) == 2 and b[1] == 0x5C), f'GBK 0x5C hazard: {ch!r}'
    syntax_check(rt)
    max_locals = assert_luajit20_local_limits(rt, max_limit=195)
    print(f'[PASS] Bytecode/diff/drop-rates-1x/half-MP-hook/locals (max_locals={max_locals}, item_1x={cnt_1x})')
    return mods_o, rt, len(out_bytes), hashlib.sha256(out_bytes).hexdigest(), max_locals


def test_save_btn_removed_and_half_mp_and_v355_compat(rt):
    env = _make_ac_env(rt, enable_ac=True)
    S, U = env['S'], env['U']

    # 1. N-key Save button removed: never created on 系统窗口, hides/disables if present
    added = []
    disabled = []
    existing_btn = LuaTable({
        '名称': '手动存档按钮_v342',
        '可视': True,
        '对象': LuaTable({'禁用按钮': lambda flag, *a: disabled.append(flag)}),
    })
    win = LuaTable({
        '控件组': LuaTable({1: existing_btn}),
        '增加控件': lambda *a: added.append(a),
    })
    S.rawset('取窗口对象', lambda wid, *a: win if wid == 561 else None)
    assert S['__gm_sync_save_btn_v342']() is True
    assert len(added) == 0, 'Save button must NEVER be added to 系统窗口'
    assert existing_btn.rawget('可视') is False and disabled == [True]
    assert S['__gm_save_btn_state_v342'].rawget('btn_installed') is False

    # 2. All Hero + Mercenary skill MP costs halved (floor, min 1, 0 stays 0)
    skills = LuaTable({
        '基本剑术': LuaTable({'消耗魔法': 0}),      # passive/0-MP -> 0
        '小火球': LuaTable({'消耗魔法': 1}),        # 1 -> max(1, 0) = 1
        '抗拒火环': LuaTable({'消耗魔法': 2}),      # 2 -> 1
        '雷电术': LuaTable({'消耗魔法': 3}),        # 3 -> 1
        '灵魂火符': LuaTable({'消耗魔法': 5}),      # 5 -> 2
        '冰咆哮': LuaTable({'消耗魔法': 10}),       # 10 -> 5
        '召唤神兽': LuaTable({'消耗魔法': 15}),     # 15 -> 7
        '佣兵_跳斩': LuaTable({'消耗魔法': 27}),    # 27 -> 13 (Mercenary skill!)
        '蝉舞': LuaTable({'消耗魔法': 11}),         # 11 -> 5 (Mercenary skill!)
    })
    S.rawset('游戏技能组', skills)
    changed = S['__gm_half_mp_sync_all_v356'](False)
    assert changed == 8
    expected = {
        '基本剑术': 0, '小火球': 1, '抗拒火环': 1, '雷电术': 1,
        '灵魂火符': 2, '冰咆哮': 5, '召唤神兽': 7, '佣兵_跳斩': 13, '蝉舞': 5,
    }
    for nm, exp in expected.items():
        assert skills.rawget(nm).rawget('消耗魔法') == exp, (nm, skills.rawget(nm).rawget('消耗魔法'), exp)

    # Re-running MUST NOT double-halve!
    assert S['__gm_half_mp_sync_all_v356'](False) == 0
    assert skills.rawget('冰咆哮').rawget('消耗魔法') == 5
    assert S['__gm_half_mp_sync_v356']('冰咆哮') is True
    assert skills.rawget('冰咆哮').rawget('消耗魔法') == 5

    # Level-up updates 冰咆哮 raw MP to 14 -> sync re-halves to 7!
    skills.rawget('冰咆哮').rawset('消耗魔法', 14)
    assert S['__gm_half_mp_sync_v356']('冰咆哮') is True
    assert skills.rawget('冰咆哮').rawget('消耗魔法') == 7

    # 前尘忆梦 isolation: does not halve when 版本选择 != '来世续缘'
    U.rawset('版本选择', '前尘忆梦')
    skills.rawget('雷电术').rawset('消耗魔法', 20)
    assert S['__gm_half_mp_sync_v356']('雷电术') is False
    assert skills.rawget('雷电术').rawget('消耗魔法') == 20
    U.rawset('版本选择', '来世续缘')

    # 3. Same-series save compatibility: v1.355 manifest (fmt=2, patch=1.355) verifies under v1.356!
    ac = S['__gm_ac_api_v355']
    base_md5 = '0123456789ABCDEF01234567'
    body_355 = f'GMDAT2|2|1.355|laishi|role_355|1|{base_md5}|7'
    sig_355 = ac['hash16'](body_355, 'DAT2_HDR')
    path = 'GameDate/归梦_1.dat'
    env['vfs'][path] = base_md5 + 'SAVE355a'
    env['vfs'][path + '.ac2'] = body_355 + '|' + sig_355 + '\n'
    ok_v, meta = ac['verify_dat_file'](path, base_md5)
    assert ok_v is True and meta['fmt'] == 2 and meta['patch'] == '1.355' and meta['save_seq'] == 7
    print('[PASS] Save button removed, Hero+Merc half-MP (floor, min 1, no double-halve), & v1.355->v1.356 save compat')


def main():
    mods, rt, size, sha, max_locals = test_diff_bytecode_and_rates()
    test_save_btn_removed_and_half_mp_and_v355_compat(rt)

    # v1.355 Anti-Tamper Groups 1-5 regressions
    test_group1_readiness_guard(rt)
    test_group2_controlled_faults(rt)
    test_group3_isolation_compat_and_stale_job(rt)
    test_group4_write_interruption_and_fault_recovery(rt)
    test_group5_economy_antisl_and_combat_guards(rt)

    # Full v1.354..v1.335 regressions
    test_v354_fusion_defense_preservation(rt)
    test_v353_hotbar_drag_nocd_exploit_fix(rt)
    test_v352_hero_pass_ally_squares_and_merc_hit_fallback(rt)
    test_v348_merc_magic_shield(rt)
    test_v347_chilong_boss_cycle(rt)
    test_v341_merc_hit_fx_and_action_speed(rt)
    for sk in ('刺客普通攻击', '蝉舞'):
        res340, _, _ = _run_ranged_sim(rt, skill=sk, dx_px=240.0, fps=66.0, reload_merc_mode=True)
        assert res340['dmg_count'] == 1 and res340['dmg_frame'] == res340['end_frame'] == res340['hit_fx_frame']
    test_v339_hero_merc_boundary_and_heal(mods[12], rt)
    test_v338_mount_medal_seal_enchants_and_confirm(mods[12], rt)
    test_v335_repeat_autocast_ux(rt)

    report = {
        'version': 'v1.356',
        'status': 'PASS',
        'game_res_bytes': size,
        'game_res_sha256': sha,
        'runtime_max_active_locals': max_locals,
        'checks': [
            'outer_diff_12_14_22_30_dump_rebuild_trees',
            'n_key_save_button_removed',
            'item_drop_11x_restored_to_1x_all_247_protos',
            'gold_drop_3x_restored_to_1x_m12_14_and_m22_96',
            'all_hero_merc_skills_half_mp_floor_min1_no_double_halve',
            'v355_to_v356_fmt2_save_compatibility',
            'v355_ac_groups_1_to_5_and_v354_to_v335_regressions',
        ],
    }
    (W.parent / 'docs' / 'reports' / 'validation_v356.json').write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8'
    )
    print(f'ALL v1.356 TESTS PASSED! sha256={sha} bytes={size} max_locals={max_locals}')


if __name__ == '__main__':
    main()
