"""Comprehensive verification suite for v1.358 (单文件内嵌校验头，零 .ac2 侧车文件):
1. Outer diff strictly [12, 14, 30], Dump.rebuild(), trees(), m12/37 zero JMP A < params,
   m12/76 & m12/22232 '烧心版 1.358', zero rawset, zero GBK 0x5C, zero plaintext AC leak,
   LuaJIT 2.0 <= 195 active locals, m14/253 (__gm_dat_wrap_v358) & m14/256 (__gm_dat_unwrap_v358).
2. Single-file embedded GMDAT2 .dat roundtrip (ZERO .ac2 sidecar files ever created):
   - Wrap -> write single .dat -> after_vanilla_save verifies embedded header & creates ZERO .ac2.
   - Unwrap -> verifies embedded header & strips prefix cleanly back to exact vanilla .dat bytes.
   - Tampered embedded header -> rejected (nil, true), original untouched.
   - Old/external vanilla .dat (no embedded header, no .ac2) -> rejected (nil, true), original untouched.
   - Legacy v1.355-v1.357 .dat + .ac2 migration -> loads cleanly & deletes obsolete .ac2 on next exit save.
   - End-to-end 3-second WAL auto-save + crash recovery with single-file embedded .dat (ZERO .ac2!).
3. Full v1.357/v1.356/v1.355/v1.354..v1.335 regressions.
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
PREV_SHA = 'e3e401062f8fc3fb6e6952de33cb2aafe3c73f4dad199c9fd7f519f1296cbc05'


def extract_runtime_v358(m14):
    p = m14.protos[781]
    hits = [v for v in p.kgc if isinstance(v, bytes) and v.startswith(b'-- Guimeng v1.358 runtime helper')]
    assert len(hits) == 1
    return hits[0].decode('gbk')


def test_diff_hooks_and_locals():
    base_bytes = (W / 'game_v357.res').read_bytes()
    out_bytes = (W / 'game_v358.res').read_bytes()
    assert hashlib.sha256(base_bytes).hexdigest() == PREV_SHA

    outer_b, mods_b = decode(base_bytes, (12, 14, 30))
    outer_o, mods_o = decode(out_bytes, (12, 14, 30))
    changed = [i for i in range(outer_b.protos[0].nkgc) if outer_b.protos[0].gc(i) != outer_o.protos[0].gc(i)]
    assert changed == [12, 14, 30]

    for mid in (12, 14, 30):
        raw = mods_o[mid].rebuild()
        assert Dump(raw).rebuild() == raw
        trees(mods_o[mid])

    p37 = mods_o[12].protos[37]
    for pc, ins in enumerate(p37.bc):
        if OPS[ins & 255] == 'JMP':
            assert ((ins >> 8) & 255) >= p37.params

    # Verify m14/253 wrap & m14/256 unwrap bytecode hooks
    p253 = mods_o[14].protos[253]
    assert any(OPS[ins & 255] == 'TGETS' and p253.gc((ins >> 16) & 255) == b'__gm_dat_wrap_v358' for ins in p253.bc)
    p256 = mods_o[14].protos[256]
    assert any(OPS[ins & 255] == 'TGETS' and p256.gc((ins >> 16) & 255) == b'__gm_dat_unwrap_v358' for ins in p256.bc)

    p76_strs = [v.decode('gbk', 'replace') for v in mods_o[12].protos[76].kgc if isinstance(v, bytes)]
    assert '烧心版 1.358' in p76_strs and not any('1.357' in s or '不烧心' in s for s in p76_strs)
    p22232_strs = [v.decode('gbk', 'replace') for v in mods_o[12].protos[22232].kgc if isinstance(v, bytes)]
    assert '烧心版 1.358' in p22232_strs and not any('1.357' in s or '不烧心' in s for s in p22232_strs)

    rt = extract_runtime_v358(mods_o[14])
    assert rt == (W / 'runtime_v358_built.lua').read_text(encoding='utf-8')
    assert 'rawset' not in rt
    for forbidden in ('E_HP_FREEZE', 'E_SPEEDHACK_CONFIRMED', 'GMDAT2', 'GMWAL2'):
        assert forbidden not in rt
    for ch in rt:
        b = ch.encode('gbk')
        assert not (len(b) == 2 and b[1] == 0x5C)
    syntax_check(rt)
    max_locals = assert_luajit20_local_limits(rt, max_limit=195)
    print(f'[PASS] Diff/m14-wrap-unwrap/brand(烧心版 1.358)/obfuscation/locals (max_locals={max_locals})')
    return mods_o, rt, len(out_bytes), hashlib.sha256(out_bytes).hexdigest(), max_locals


def test_single_file_embedded_dat_and_3s_wal(rt, patch_version='1.358', check_legacy_sidecar=True):
    env = _make_ac_env(rt, enable_ac=True)
    S, U, G_ROOT, vfs = env['S'], env['U'], env['G_ROOT'], env['vfs']
    ac = S['__gm_ac_api_v355']
    wal_st = S['__gm_wal_state_v343']
    clk = [1.0]
    G_ROOT.rawset('引擎', LuaTable({'取运行时间': lambda *a: clk[0]}))
    G_ROOT.rawset('核心', LuaTable({
        'MD5': env['md5'],
        '加解密_f': lambda s, *a: str(s or ''),
        '读入文件': lambda p, *a: vfs.get(str(p), ''),
        '写到文件': lambda p, c, *a: (vfs.__setitem__(str(p), str(c)), True)[1],
        '删除文件': lambda p, *a: (vfs.pop(str(p), None), True)[1],
    }))

    path = 'GameDate/归梦_1.dat'
    base_md5 = 'ABCDEF0123456789ABCDEF01'
    raw_vanilla = base_md5 + 'ENCRYPTED_BODY_SAMPLE_DATAa'

    # 1. Wrap -> write single .dat -> ZERO .ac2 file created!
    wrapped = S['__gm_dat_wrap_v358'](path, raw_vanilla)
    assert isinstance(wrapped, str) and wrapped.startswith(f'GMDAT2|2|{patch_version}|laishi|')
    vfs[path] = wrapped
    S['__gm_wal_after_vanilla_save_v345'](path, True)
    assert (path + '.ac2') not in vfs, 'MUST NOT create any .ac2 sidecar file!'

    # 2. Unwrap single-file .dat -> exact vanilla bytes restored!
    unwrapped, rej = S['__gm_dat_unwrap_v358'](path, vfs[path], False)
    assert rej is False and unwrapped == raw_vanilla

    # 3. Tampered embedded header -> rejected!
    tampered = wrapped.replace(patch_version, '1.999', 1)
    u_bad, rej_bad = S['__gm_dat_unwrap_v358'](path, tampered, False)
    assert u_bad is None and rej_bad is True

    # 4. Old/external vanilla .dat (no GMDAT2 header, no .ac2) -> rejected!
    u_old, rej_old = S['__gm_dat_unwrap_v358'](path, raw_vanilla, False)
    assert u_old is None and rej_old is True

    # 5. End-to-end 3-second WAL auto-save + crash recovery with single-file embedded .dat (ZERO .ac2!)
    hero_data = LuaTable({'名称': '单文件角色', '性别': 1, '职业': 1, '金币': 250})
    U.rawset('啾啾啵啵', lambda *a: hero_data)
    starter_sword = LuaTable({'名称': '木剑', '分类': '装备', '最大破坏': 5})
    S.rawset('包裹物品组', LuaTable({1: LuaTable({'道具': starter_sword})}))

    S['__gm_wal_frame_tick_v343']()
    clk[0] = 4.2
    S['__gm_wal_frame_tick_v343']()
    for _ in range(10):
        if wal_st.rawget('job') is None:
            break
        S['__gm_wal_frame_tick_v343']()

    assert (path + '.wal') in vfs and vfs[path + '.wal'].startswith('GMWAL2|2|')
    assert (path + '.ac2') not in vfs
    loaded = S['__gm_wal_try_load_v343'](path, base_md5, False)
    assert isinstance(loaded, tuple) and loaded[1] is False and isinstance(loaded[0], LuaTable)
    assert loaded[0].rawget(8).rawget('名称') == '单文件角色'

    if check_legacy_sidecar:
        # 6. Legacy v1.355-v1.357 .dat + .ac2 migration -> loads cleanly & deletes .ac2 on next exit save!
        path2 = 'GameDate/归梦_2.dat'
        md5_2 = '11223344556677889900AABB'
        raw_2 = md5_2 + 'LEGACY_V357_BODYa'
        vfs[path2] = raw_2
        vfs[path2 + '.ac2'] = ac['build_dat2_manifest']('role_old', 2, md5_2, 3)
        u_mig, rej_mig = S['__gm_dat_unwrap_v358'](path2, raw_2, False)
        assert rej_mig is False and u_mig == raw_2
        # Next normal exit save upgrades to embedded single-file .dat and removes obsolete .ac2!
        vfs[path2] = S['__gm_dat_wrap_v358'](path2, raw_2)
        S['__gm_wal_after_vanilla_save_v345'](path2, True)
        assert (path2 + '.ac2') not in vfs and vfs[path2].startswith('GMDAT2|2|')
        print('[PASS] Single-file embedded GMDAT2 .dat (zero .ac2), 3s WAL recovery, tamper/old reject, & v1.355-v1.357 migration')
    else:
        print('[PASS] Single-file .dat round trip and 3-second WAL recovery')
    return vfs, path, base_md5


def main():
    mods, rt, size, sha, max_locals = test_diff_hooks_and_locals()
    test_single_file_embedded_dat_and_3s_wal(rt)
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
        'version': 'v1.358',
        'status': 'PASS',
        'game_res_bytes': size,
        'game_res_sha256': sha,
        'runtime_max_active_locals': max_locals,
        'checks': [
            'outer_diff_12_14_30_dump_rebuild_trees',
            'm14_253_dat_wrap_and_m14_256_dat_unwrap_hooks',
            'single_file_embedded_dat_zero_ac2_sidecar',
            'e2e_3s_wal_autosave_with_single_file_dat',
            'legacy_v355_to_v357_ac2_migration_and_cleanup',
            'v356_v355_v354_to_v335_regressions',
        ],
    }
    (W.parent / 'docs' / 'reports' / 'validation_v358.json').write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8'
    )
    print(f'ALL v1.358 TESTS PASSED! sha256={sha} bytes={size} max_locals={max_locals}')


if __name__ == '__main__':
    main()
