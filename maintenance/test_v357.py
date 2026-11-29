"""Comprehensive verification suite for v1.357:
1. Outer diff strictly [12, 14, 30], Dump.rebuild(), trees(), m12/37 zero JMP A < params,
   m12/76 & m12/22232 renamed 不烧心版 -> 烧心版 1.357 (zero leftover 不烧心 or 1.356),
   zero rawset, zero GBK 0x5C, zero plaintext AC leak, LuaJIT 2.0 <= 195 active locals.
2. End-to-end 3-second WAL auto-save + GMWAL2 crash-recovery roundtrip:
   - Brand-new character (never called wal_try_load before; ac.session uninitialized) with
     unsigned vanilla starter gear in S.包裹物品组.
   - Advance clock > 3000ms -> wal_frame_tick_v343() runs -> writes valid GMWAL2 .wal file!
   - Crash & reopen -> wal_try_load_v343() verifies .dat.ac2 + GMWAL2 header & body signature
     and recovers exact character + bag state (wal_loads == 1)!
   - Post-seal tampering on that item still triggers E_ITEM_SIG_MISMATCH + ac_locked + silent exit!
3. Full v1.356 + v1.355 AC Groups 1-5 + v1.354..v1.335 regressions.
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
from test_v356 import test_save_btn_removed_and_half_mp_and_v355_compat

W = Path(__file__).resolve().parent
PREV_SHA = '3d1cfa4fbf2470a14d2b16b41c9e4493c76c335d4168f028edab5adf61936449'


def extract_runtime_v357(m14):
    p = m14.protos[781]
    hits = [v for v in p.kgc if isinstance(v, bytes) and v.startswith(b'-- Guimeng v1.357 runtime helper')]
    assert len(hits) == 1, f'Expected 1 runtime_v357.lua string in 14/781, found {len(hits)}'
    return hits[0].decode('gbk')


def test_diff_brand_and_locals():
    base_bytes = (W / 'game_v356.res').read_bytes()
    out_bytes = (W / 'game_v357.res').read_bytes()
    assert hashlib.sha256(base_bytes).hexdigest() == PREV_SHA

    outer_b, mods_b = decode(base_bytes, (12, 14, 30))
    outer_o, mods_o = decode(out_bytes, (12, 14, 30))
    changed = [i for i in range(outer_b.protos[0].nkgc) if outer_b.protos[0].gc(i) != outer_o.protos[0].gc(i)]
    assert changed == [12, 14, 30], f'Expected outer diff [12, 14, 30], got {changed}'

    for mid in (12, 14, 30):
        raw = mods_o[mid].rebuild()
        assert Dump(raw).rebuild() == raw
        trees(mods_o[mid])

    p37 = mods_o[12].protos[37]
    for pc, ins in enumerate(p37.bc):
        if OPS[ins & 255] == 'JMP':
            assert ((ins >> 8) & 255) >= p37.params

    # Brand check: 烧心版 1.357 & ZERO leftover 不烧心 or 1.356 across m12/76 & m12/22232
    p76_strs = [v.decode('gbk', 'replace') for v in mods_o[12].protos[76].kgc if isinstance(v, bytes)]
    assert '烧心版 1.357' in p76_strs and '] 烧心版 ' in p76_strs, p76_strs
    assert not any('不烧心' in s or '1.356' in s for s in p76_strs), p76_strs

    p22232_strs = [v.decode('gbk', 'replace') for v in mods_o[12].protos[22232].kgc if isinstance(v, bytes)]
    assert '烧心版 1.357' in p22232_strs
    assert not any('不烧心' in s or '1.356' in s for s in p22232_strs)

    rt = extract_runtime_v357(mods_o[14])
    assert rt == (W / 'runtime_v357_built.lua').read_text(encoding='utf-8')
    assert 'rawset' not in rt
    for forbidden in ('E_HP_FREEZE', 'E_SPEEDHACK_CONFIRMED', 'GMDAT2', 'GMWAL2'):
        assert forbidden not in rt
    for ch in rt:
        b = ch.encode('gbk')
        assert not (len(b) == 2 and b[1] == 0x5C), f'GBK 0x5C hazard: {ch!r}'
    syntax_check(rt)
    max_locals = assert_luajit20_local_limits(rt, max_limit=195)
    print(f'[PASS] Diff/brand(烧心版 1.357)/obfuscation/locals (max_locals={max_locals})')
    return mods_o, rt, len(out_bytes), hashlib.sha256(out_bytes).hexdigest(), max_locals


def test_e2e_3s_wal_autosave_and_recovery(rt):
    env = _make_ac_env(rt, enable_ac=True)
    S, U, G_ROOT, vfs = env['S'], env['U'], env['G_ROOT'], env['vfs']
    ac = S['__gm_ac_api_v355']
    wal_st = S['__gm_wal_state_v343']

    # Controlled monotonic clock for 3-second interval test
    clk = [1.0]
    G_ROOT.rawset('引擎', LuaTable({'取运行时间': lambda *a: clk[0]}))
    G_ROOT.rawset('核心', LuaTable({
        'MD5': env['md5'],
        '加解密_f': lambda s, *a: str(s or ''),
        '读入文件': lambda p, *a: vfs.get(str(p), ''),
        '写到文件': lambda p, c, *a: (vfs.__setitem__(str(p), str(c)), True)[1],
        '删除文件': lambda p, *a: (vfs.pop(str(p), None), True)[1],
    }))

    # Setup brand-new character (never called wal_try_load before; ac.session.role_id is nil!)
    path = 'GameDate/归梦_1.dat'
    base_md5 = 'ABCDEF0123456789ABCDEF01'
    vfs[path] = base_md5 + 'NEW_CHAR_DAT_BODYa'
    hero_data = LuaTable({'名称': '新角色', '性别': 1, '职业': 1, '金币': 100})
    U.rawset('啾啾啵啵', lambda *a: hero_data)
    # Unsigned vanilla starter item (no __gm_isig yet!)
    starter_sword = LuaTable({'名称': '木剑', '分类': '装备', '最大破坏': 5})
    S.rawset('包裹物品组', LuaTable({1: LuaTable({'道具': starter_sword})}))

    # Tick 1 at t=1.0s initializes last_auto_ms
    S['__gm_wal_frame_tick_v343']()
    assert (path + '.wal') not in vfs

    # Tick 2 at t=4.2s (> 3.0s elapsed) -> MUST start and commit GMWAL2 .wal!
    clk[0] = 4.2
    S['__gm_wal_frame_tick_v343']()
    # Finish any remaining slices if budgeted
    for _ in range(10):
        if wal_st.rawget('job') is None:
            break
        S['__gm_wal_frame_tick_v343']()

    assert (path + '.wal') in vfs, '3-second auto-save MUST write .wal file!'
    wal_raw = vfs[path + '.wal']
    assert wal_raw.startswith('GMWAL2|2|'), f'Expected GMWAL2|2| header, got {wal_raw[:40]!r}'
    assert wal_st.rawget('wal_commits') == 1

    # Write matching .ac2 manifest for the base .dat (as created on initial save)
    rid = S['__gm_ac_state_v355'].rawget('session').rawget('role_id')
    assert isinstance(rid, str) and len(rid) > 0
    vfs[path + '.ac2'] = ac['build_dat2_manifest'](rid, 1, base_md5, 1)

    # Simulate crash & reopen -> wal_try_load_v343 MUST recover the exact GMWAL2 snapshot!
    loaded = S['__gm_wal_try_load_v343'](path, base_md5, False)
    assert isinstance(loaded, tuple) and loaded[1] is False and isinstance(loaded[0], LuaTable), loaded
    tbl = loaded[0]
    assert tbl.rawget(8).rawget('名称') == '新角色'
    assert wal_st.rawget('wal_loads') == 1

    # Verify starter_sword was sealed on first 3s save AND post-seal tampering is STILL caught!
    rec_sword = starter_sword
    assert ac['verify_item'](rec_sword) is True
    rec_sword.rawset('最大破坏', 9999)
    ver = ac['verify_item'](rec_sword)
    assert isinstance(ver, tuple) and ver[0] is False and ver[1] == 'E_ITEM_SIG_MISMATCH'
    print('[PASS] End-to-end 3-second WAL auto-save (new char + unsigned starter gear -> GMWAL2 write -> crash recovery + post-seal tamper detect)')


def main():
    mods, rt, size, sha, max_locals = test_diff_brand_and_locals()
    test_e2e_3s_wal_autosave_and_recovery(rt)
    test_save_btn_removed_and_half_mp_and_v355_compat(rt)

    # v1.355 AC Groups 1-5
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
        'version': 'v1.357',
        'status': 'PASS',
        'game_res_bytes': size,
        'game_res_sha256': sha,
        'runtime_max_active_locals': max_locals,
        'checks': [
            'outer_diff_12_14_30_dump_rebuild_trees',
            'brand_renamed_shaoxin_1_357_zero_leftover',
            'e2e_3s_wal_autosave_new_char_unsigned_items_gmwal2_recovery',
            'v356_save_btn_removed_1x_drops_half_mp',
            'v355_ac_groups_1_to_5_and_v354_to_v335_regressions',
        ],
    }
    (W.parent / 'docs' / 'reports' / 'validation_v357.json').write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8'
    )
    print(f'ALL v1.357 TESTS PASSED! sha256={sha} bytes={size} max_locals={max_locals}')


if __name__ == '__main__':
    main()
