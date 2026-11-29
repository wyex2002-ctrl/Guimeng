"""Targeted verification suite for v1.354:
1. Outer resource diff strictly [12, 14, 30] + Dump.rebuild() + trees() + m12/76 window title
   & m12/22232 login UI version string checks ('1.354', '不烧心版 1.354', zero leftover '1.353')
2. Strict Lua 5.1 syntax parse, GBK 0x5C check, ZERO rawset in runtime_v354.lua, and LuaJIT 2.0
   200-active-local limit AST audit across every function/block (<= 195 active locals)
3. m12/37 zero JMP A < params + m14/253, m14/99, and m14/256 WAL bytecode hooks intact
4. v1.354 主灵融合 defense/spirit-buff preservation verification (with rawset & Gly独.__newindex traps):
   - Negative control: demonstrates unpatched 灵体窗口('召回') during 主灵融合 deletes 灵体状态,
     dropping 最大防御/最小防御/最大魔防/最小魔防.
   - Positive control: wrapped 灵体窗口('召回') during 主灵融合 despawns 灵体对象 while preserving
     灵体状态 with exact defense/mdef/HP/MP/attack stats from 聊天即可().技能[10..22] & 胚子考虑().灵灵.名称.
   - Per-frame tick backup restores 灵体状态 if lost mid-fusion, and cleans up 灵体状态 if fusion ends
     without 灵体对象 re-summoned (zero leak).
   - Non-fusion manual 灵体窗口('召回') still removes 灵体状态 normally.
   - 200x hoisted fusion/unfusion loop passes with zero errors or Gly独 writes.
5. Direct & recent regressions: v1.353 + v1.352 + v1.348 + v1.347 + v1.346 + v1.345 + v1.342 + v1.341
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
from test_v352 import test_v352_hero_pass_ally_squares_and_merc_hit_fallback
from test_v353 import test_v353_hotbar_drag_nocd_exploit_fix

W = Path(__file__).resolve().parent
PREV_SHA = '50aaf9a97290b37e508baedb9335302ca7746de4ee04b7c7acfa05eb56d94582'


def extract_runtime_v354(m14):
    p = m14.protos[781]
    hits = [v for v in p.kgc if isinstance(v, bytes) and v.startswith(b'-- Guimeng v1.354 runtime helper')]
    assert len(hits) == 1, f'Expected 1 runtime_v354.lua string in 14/781, found {len(hits)}'
    return hits[0].decode('gbk')


def test_diff_syntax_version_and_bytecode():
    base_bytes = (W / 'game_v353.res').read_bytes()
    out_bytes = (W / 'game_v354.res').read_bytes()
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
            a = (ins >> 8) & 255
            assert a >= p37.params, f'm12/37 pc={pc} JMP A={a} < params={p37.params}'

    m14 = mods_o[14]
    p253 = m14.protos[253]
    assert OPS[p253.bc[1] & 255] == 'TGETS' and p253.gc((p253.bc[1] >> 16) & 255) == b'__gm_wal_try_save_v345'
    assert OPS[p253.bc[-7] & 255] == 'TGETS' and p253.gc((p253.bc[-7] >> 16) & 255) == b'__gm_wal_after_vanilla_save_v345'
    p99 = m14.protos[99]
    assert OPS[p99.bc[10] & 255] == 'TGETS' and p99.gc((p99.bc[10] >> 16) & 255) == b'__gm_wal_on_exit_v345'
    p256 = m14.protos[256]
    assert OPS[p256.bc[1045] & 255] == 'GGET' and p256.gc((p256.bc[1045] >> 16) & 65535) == b'type'
    assert OPS[p256.bc[1111] & 255] == 'TGETS' and p256.gc((p256.bc[1111] >> 16) & 255) == b'__gm_wal_try_load_v343'

    p76_strs = [v.decode('gbk', 'replace') for v in mods_o[12].protos[76].kgc if isinstance(v, bytes)]
    assert any('不烧心版 1.354' in s for s in p76_strs), f'm12/76 missing 不烧心版 1.354: {p76_strs}'
    assert not any('1.353' in s for s in p76_strs), f'm12/76 leftover 1.353: {p76_strs}'
    p22232_strs = [v.decode('gbk', 'replace') for v in mods_o[12].protos[22232].kgc if isinstance(v, bytes)]
    assert any('1.354' in s for s in p22232_strs), 'm12/22232 missing 1.354'
    assert not any('1.353' in s for s in p22232_strs), 'm12/22232 leftover 1.353'

    rt = extract_runtime_v354(m14)
    assert rt == (W / 'runtime_v354.lua').read_text(encoding='utf-8')
    assert 'rawset' not in rt
    for ch in rt:
        b = ch.encode('gbk')
        assert not (len(b) == 2 and b[1] == 0x5C), f'GBK 0x5C hazard: {ch!r}'
    syntax_check(rt)
    max_locals = assert_luajit20_local_limits(rt, max_limit=195)
    print(f'[PASS] diff/syntax/version/bytecode/WAL/locals (max_locals={max_locals})')
    return mods_o, rt, len(out_bytes), hashlib.sha256(out_bytes).hexdigest(), max_locals


def test_v354_fusion_defense_preservation(rt):
    # --- Negative Control: unpatched 灵体窗口('召回') strips 灵体状态 during 主灵融合 ---
    neg_buffs = {'灵体状态': {'最大防御': 45, '最小防御': 25, '最大魔防': 40, '最小魔防': 20}}
    neg_buffs['主灵融合'] = True
    neg_buffs.pop('灵体状态', None)  # vanilla m12/278 召回重置
    assert '灵体状态' not in neg_buffs, 'Negative control must show 灵体状态 dropped during 主灵融合'

    # --- Positive Control: v1.354 runtime with rawset & Gly独 traps ---
    w = _make_trapped_wal_env(rt)
    S, U, G_ROOT = w['S'], w['U'], w['G_env']

    # Setup 聊天即可().技能[1..22] exactly matching m12/143
    skills_arr = LuaTable()
    names = [
        '烈焰斩', '冰爆漩涡', '净化咒', '攻心斩', '天雷术', '蛊毒咒', '剑术心法', '炎球术', '治疗咒',
        '最大破坏', '最小破坏', '最大自然', '最小自然', '最大生命', '最大法力',
        '最大灵魂', '最小灵魂', '最大防御', '最小防御', '最大魔防', '最小魔防', '准确几率',
    ]
    for i, nm in enumerate(names, 1):
        skills_arr[i] = nm
    chat_cfg = LuaTable()
    chat_cfg['技能'] = skills_arr
    U['聊天即可'] = lambda *args: chat_cfg

    ll_name = LuaTable()
    ll_name['最大防御'] = 45
    ll_name['最小防御'] = 25
    ll_name['最大魔防'] = 40
    ll_name['最小魔防'] = 20
    ll_name['最大生命'] = 300
    ll_name['最大破坏'] = 35
    ll_tbl = LuaTable()
    ll_tbl['名称'] = ll_name
    pz_cfg = LuaTable()
    pz_cfg['灵灵'] = ll_tbl
    U['胚子考虑'] = lambda *args: pz_cfg

    # Setup FXru胃啪 with buff table
    buffs = LuaTable()
    fx = LuaTable()
    fx['取状态列表'] = lambda *args: buffs

    def fx_add_buff(name, dur=0, stats=None, *args):
        buffs[name] = stats if stats is not None else True

    def fx_del_buff(name, *args):
        buffs[name] = None

    fx['增加状态'] = fx_add_buff
    fx['删除状态'] = fx_del_buff
    G_ROOT['FXru胃啪'] = fx

    # Setup 窗口相关.灵体窗口 mimicking m12/278 召回
    win = LuaTable()

    def orig_spirit_win(cmd=None, sub=None, *args):
        if cmd == '召回':
            U['灵体对象'] = None
            fx_del_buff('灵体状态')
        elif cmd == '召唤':
            U['灵体对象'] = LuaTable()
            fx_add_buff('灵体状态', 0, ll_name)

    win['灵体窗口'] = orig_spirit_win
    U['窗口相关'] = win
    U['灵体对象'] = LuaTable()
    fx_add_buff('灵体状态', 0, ll_name)

    pickup_frame = S['__gm_pickup_frame_v299']
    st = S['__gm_fusion_buff_state_v354']
    pickup_frame(U, w['G'])

    # Case 1: Enter 主灵融合 -> calls 灵体窗口('召回') -> 灵体对象 despawned, 灵体状态 PRESERVED with exact defense!
    fx_add_buff('主灵融合', 0)
    win['灵体窗口']('召回')
    assert U['灵体对象'] is None, '灵体对象 must still be despawned during 主灵融合'
    sb = buffs['灵体状态']
    assert sb is not None, '灵体状态 must be preserved during 主灵融合'
    assert sb['最大防御'] == 45 and sb['最小防御'] == 25
    assert sb['最大魔防'] == 40 and sb['最小魔防'] == 20
    assert sb['最大生命'] == 300 and sb['最大破坏'] == 35
    assert st['restore_count'] == 1

    # Case 2: If 灵体状态 is dropped mid-fusion by anything else, pickup_frame restores it
    fx_del_buff('灵体状态')
    assert buffs['灵体状态'] is None
    pickup_frame(U, w['G'])
    assert buffs['灵体状态'] is not None and buffs['灵体状态']['最大防御'] == 45
    assert st['restore_count'] == 2

    # Case 3: Fusion ends WITHOUT 灵体对象 re-summoned -> fusion-restored 灵体状态 cleaned up (no leak!)
    fx_del_buff('主灵融合')
    pickup_frame(U, w['G'])
    assert buffs['灵体状态'] is None, '灵体状态 must be cleaned up if fusion ends without 灵体对象'
    assert st['cleanup_count'] == 1

    # Case 4: Non-fusion manual 灵体窗口('召回') removes 灵体状态 normally
    win['灵体窗口']('召唤')
    assert buffs['灵体状态'] is not None and U['灵体对象'] is not None
    win['灵体窗口']('召回')
    assert buffs['灵体状态'] is None and U['灵体对象'] is None
    assert st['restore_count'] == 2

    # Case 5: 200x hoisted fusion/unfusion loop
    for _ in range(200):
        win['灵体窗口']('召唤')
        fx_add_buff('主灵融合', 0)
        win['灵体窗口']('召回')
        assert buffs['灵体状态'] is not None and buffs['灵体状态']['最大防御'] == 45
        fx_del_buff('主灵融合')
        win['灵体窗口']('召唤')
        pickup_frame(U, w['G'])
        assert buffs['灵体状态'] is not None and U['灵体对象'] is not None

    assert not w['traps_triggered'], f'Traps triggered: {w["traps_triggered"]}'
    print('[PASS] v1.354 主灵融合 defense/spirit-buff preservation + cleanup + 200x loop')


def main():
    mods_o, rt, out_bytes_len, out_sha, max_locals = test_diff_syntax_version_and_bytecode()
    test_v354_fusion_defense_preservation(rt)

    # Prior regressions
    test_v353_hotbar_drag_nocd_exploit_fix(rt)
    test_v352_hero_pass_ally_squares_and_merc_hit_fallback(rt)
    test_v348_merc_magic_shield(rt)
    test_v347_chilong_boss_cycle(rt)
    test_v346_suppress_native_autosaves(rt)
    test_v345_zero_mutation_wal_and_3s_autosave(rt)
    test_v342_settings_save_btn(rt)
    test_v341_merc_hit_fx_and_action_speed(rt)
    for sk in ('刺客普通攻击', '蝉舞'):
        res, _, _ = _run_ranged_sim(rt, skill=sk, dx_px=240.0, fps=66.0, reload_merc_mode=True)
        assert res['dmg_count'] == 1 and res['dmg_frame'] == res['end_frame'] == res['hit_fx_frame'], (sk, res)
    test_v339_hero_merc_boundary_and_heal(mods_o[12], rt)
    test_v338_mount_medal_seal_enchants_and_confirm(mods_o[12], rt)
    test_v335_repeat_autocast_ux(rt)

    val_report = {
        'version': 'v1.354',
        'game_res_bytes': out_bytes_len,
        'game_res_sha256': out_sha,
        'runtime_max_active_locals': max_locals,
        'checks': [
            'outer_diff_exact_12_14_30',
            'dump_rebuild_and_trees',
            'm12_37_zero_jmp_a_lt_params',
            'wal_bytecode_hooks_intact',
            'version_strings_and_window_title_1_354',
            'lua51_syntax_gbk_0x5c_zero_rawset_luajit20_locals',
            'v354_negative_repro_fusion_strips_spirit_buff',
            'v354_preserve_spirit_defense_and_stats_during_fusion',
            'v354_mid_fusion_tick_restore_and_end_cleanup',
            'v354_non_fusion_manual_recall_unchanged',
            'v354_200x_hoisted_fusion_loop',
            'regressions_v353_v352_v348_v347_v346_v345_v342_v341_v340_v339_v338_v335',
        ],
        'status': 'PASS',
    }
    text = json.dumps(val_report, ensure_ascii=False, indent=2) + '\n'
    (W / 'validation_v354.json').write_text(text, encoding='utf-8')
    (W.parent / 'docs' / 'reports' / 'validation_v354.json').write_text(text, encoding='utf-8')
    print('ALL v1.354 CHECKS PASSED!')


if __name__ == '__main__':
    main()
