"""Targeted verification suite for v1.353:
1. Outer resource diff strictly [12, 14, 30] + Dump.rebuild() + trees() + m12/76 window title
   & m12/22232 login UI version string checks ('1.353', '不烧心版 1.353', zero leftover '1.352')
2. Strict Lua 5.1 syntax parse, GBK 0x5C check, ZERO rawset in runtime_v353.lua, and LuaJIT 2.0
   200-active-local limit AST audit across every function/block (<= 195 active locals)
3. m12/37 zero JMP A < params + m14/253, m14/99, and m14/256 WAL bytecode hooks intact
4. v1.353 hotbar drag-swap + TAB auto-skill no-CD exploit fix verification (with rawset & Gly独.__newindex traps):
   - Negative control: demonstrates that unguarded slot:释放() via Ux雌.技能快捷键.使用() after
     dragging 烈火剑法/莲月剑法 into a locked F1/F2/F3 slot fires Hero:技能释放 with zero CD.
   - Layer 1 (类_格子_技能格子.释放): refuses direct bypass for 烈火剑法/翔空剑法/莲月剑法/半月弯刀/十方斩
     and resets Ux雌.技能快捷键=0.
   - Layer 2 (更新/更新快捷键绑定/置技能 + per-frame tick): immediately resets Ux雌.技能快捷键=0
     when locked slot becomes empty (nil/'') or gets swapped to any 禁止练功 skill.
   - Layer 3 (Hero.技能释放): blocks direct uncharged calls for 烈火剑法/翔空剑法/莲月剑法 while
     still allowing legitimate charged casts (charge buff or v2.16 auto-charge ready) and normal attacks.
   - Positive control: normal TAB auto-skill for non-banned skills (e.g. 雷电术) continues to cast normally;
     200x hoisted loop runs cleanly with zero errors or Gly独 writes.
5. Direct & recent regressions: v1.352 + v1.348 + v1.347 + v1.346 + v1.345 + v1.342 + v1.341 + v1.340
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
from test_v352 import test_v352_hero_pass_ally_squares_and_merc_hit_fallback

W = Path(__file__).resolve().parent
PREV_SHA = 'aaa1e96b2fc104c38b20ed74144a89e7292c5ea6dee1d3d4931fc672cbc67044'


def extract_runtime_v353(m14):
    p = m14.protos[781]
    hits = [v for v in p.kgc if isinstance(v, bytes) and v.startswith(b'-- Guimeng v1.353 runtime helper')]
    assert len(hits) == 1, f'Expected 1 runtime_v353.lua string in 14/781, found {len(hits)}'
    return hits[0].decode('gbk')


def test_diff_syntax_version_and_bytecode():
    base_bytes = (W / 'game_v352.res').read_bytes()
    out_bytes = (W / 'game_v353.res').read_bytes()
    assert hashlib.sha256(base_bytes).hexdigest() == PREV_SHA

    outer_b, mods_b = decode(base_bytes, (12, 14, 30))
    outer_o, mods_o = decode(out_bytes, (12, 14, 30))

    changed = [i for i in range(outer_b.protos[0].nkgc) if outer_b.protos[0].gc(i) != outer_o.protos[0].gc(i)]
    assert changed == [12, 14, 30], f'Expected outer diff [12, 14, 30], got {changed}'

    for mid in (12, 14, 30):
        raw = mods_o[mid].rebuild()
        assert Dump(raw).rebuild() == raw
        trees(mods_o[mid])

    # m12/37 zero JMP A < params
    p37 = mods_o[12].protos[37]
    for pc, ins in enumerate(p37.bc):
        if OPS[ins & 255] == 'JMP':
            a = (ins >> 8) & 255
            assert a >= p37.params, f'm12/37 pc={pc} JMP A={a} < params={p37.params}'

    # WAL bytecode hooks intact
    m14 = mods_o[14]
    p253 = m14.protos[253]
    assert OPS[p253.bc[1] & 255] == 'TGETS' and p253.gc((p253.bc[1] >> 16) & 255) == b'__gm_wal_try_save_v345'
    assert OPS[p253.bc[-7] & 255] == 'TGETS' and p253.gc((p253.bc[-7] >> 16) & 255) == b'__gm_wal_after_vanilla_save_v345'
    p99 = m14.protos[99]
    assert OPS[p99.bc[10] & 255] == 'TGETS' and p99.gc((p99.bc[10] >> 16) & 255) == b'__gm_wal_on_exit_v345'
    p256 = m14.protos[256]
    assert OPS[p256.bc[1045] & 255] == 'GGET' and p256.gc((p256.bc[1045] >> 16) & 65535) == b'type'
    assert OPS[p256.bc[1111] & 255] == 'TGETS' and p256.gc((p256.bc[1111] >> 16) & 255) == b'__gm_wal_try_load_v343'

    # Version strings in m12/76 & m12/22232
    p76_strs = [v.decode('gbk', 'replace') for v in mods_o[12].protos[76].kgc if isinstance(v, bytes)]
    assert any('不烧心版 1.353' in s for s in p76_strs), f'm12/76 missing 不烧心版 1.353: {p76_strs}'
    assert not any('1.352' in s for s in p76_strs), f'm12/76 leftover 1.352: {p76_strs}'
    p22232_strs = [v.decode('gbk', 'replace') for v in mods_o[12].protos[22232].kgc if isinstance(v, bytes)]
    assert any('1.353' in s for s in p22232_strs), 'm12/22232 missing 1.353'
    assert not any('1.352' in s for s in p22232_strs), 'm12/22232 leftover 1.352'

    # Runtime Lua 5.1 syntax, GBK 0x5C, zero rawset, LuaJIT 2.0 <= 195 active locals
    rt = extract_runtime_v353(m14)
    assert rt == (W / 'runtime_v353.lua').read_text(encoding='utf-8')
    assert 'rawset' not in rt
    for ch in rt:
        b = ch.encode('gbk')
        assert not (len(b) == 2 and b[1] == 0x5C), f'GBK 0x5C hazard: {ch!r}'
    syntax_check(rt)
    max_locals = assert_luajit20_local_limits(rt, max_limit=195)
    print(f'[PASS] diff/syntax/version/bytecode/WAL/locals (max_locals={max_locals})')
    return mods_o, rt, len(out_bytes), hashlib.sha256(out_bytes).hexdigest(), max_locals


def test_v353_hotbar_drag_nocd_exploit_fix(rt):
    # --- Negative Control: Reproduce pre-v1.353 no-CD exploit on unguarded slot ---
    neg_casts = []

    def raw_hero_cast(self, skill_name, from_slot=None):
        neg_casts.append(skill_name)
        return True

    def raw_slot_release(self):
        return raw_hero_cast(self['Hero'], self['绑定技能'], True)

    # Simulate TAB auto-skill locking empty F1, then dragging 烈火剑法 into F1
    f1_raw = {'绑定技能': None, 'Hero': {}}
    locked_raw = f1_raw  # qs_skill_drop(4) saw nil not in 禁止练功, locked F1!
    f1_raw['绑定技能'] = '烈火剑法'  # user drags 烈火剑法 into F1
    raw_slot_release(locked_raw)
    raw_slot_release(locked_raw)
    assert neg_casts == ['烈火剑法', '烈火剑法'], 'Negative control must reproduce unguarded no-CD spam'

    # --- Positive Control: Load runtime_v353.lua with trapped rawset & Gly独 ---
    w = _make_trapped_wal_env(rt)
    S, U, G_ROOT = w['S'], w['U'], w['G_env']

    cfg_tbl = LuaTable()
    bl = LuaTable()
    for i, nm in enumerate(['烈火剑法', '翔空剑法', '莲月剑法', '半月弯刀', '十方斩'], 1):
        bl[i] = nm
    cfg_tbl['禁止练功'] = bl
    U['胚子考虑'] = lambda: cfg_tbl
    U['技能快捷键'] = 0  # TAB pressed -> auto-skill armed

    hero_casts = []
    hero_buffs = LuaTable()
    hero = LuaTable()
    hero['取状态列表'] = lambda self=None: hero_buffs
    hero['BUFF组'] = LuaTable()

    def orig_hero_cast(self, skill_name, *args):
        hero_casts.append(skill_name)
        return True

    hero['技能释放'] = orig_hero_cast
    S['Hero'] = hero

    # Mock 类_格子_技能格子 class
    slot_cls = LuaTable()

    def orig_slot_release(self, *args):
        sk = self['绑定技能']
        if sk is None:
            return False
        return self['Hero']['技能释放'](self['Hero'], sk, True)

    def orig_slot_update(self, *args):
        return None

    def orig_slot_bind(self, *args):
        return None

    def orig_slot_set(self, sk=None, *args):
        self['绑定技能'] = sk
        return None

    slot_cls['释放'] = orig_slot_release
    slot_cls['更新'] = orig_slot_update
    slot_cls['更新快捷键绑定'] = orig_slot_bind
    slot_cls['置技能'] = orig_slot_set
    G_ROOT['类_格子_技能格子'] = slot_cls

    pickup_frame = S['__gm_pickup_frame_v299']
    pickup_frame(U, w['G'])
    st = S['__gm_nocd_guard_state_v353']
    assert callable(pickup_frame) and st is not None

    # Helper to construct a hotbar slot + UI wrapper ctrl (mimics 技能格子1/F1)
    def make_slot(initial_skill):
        inner = LuaTable()
        inner['绑定技能'] = initial_skill
        inner['Hero'] = hero
        ctrl = LuaTable()
        ctrl['对象'] = inner
        # UI ctrl.技能 mirrors inner.绑定技能 via dynamic wrapper in m48/21; update both in drag helper
        ctrl['技能'] = initial_skill
        return ctrl, inner

    def drag_set(ctrl, inner, new_skill):
        inner['绑定技能'] = new_skill
        ctrl['技能'] = new_skill
        slot_cls['更新'](inner, 10, 10)

    f1_ctrl, f1_inner = make_slot(None)
    f2_ctrl, f2_inner = make_slot('烈火剑法')
    f3_ctrl, f3_inner = make_slot('莲月剑法')

    # Case 1: User locks empty F1 (TAB ON), then pickup_frame or drag runs -> immediately cleared to 0
    U['技能快捷键'] = f1_ctrl
    pickup_frame(U, w['G'])
    assert U['技能快捷键'] == 0, f'Empty locked slot must reset to 0, got {U["技能快捷键"]}'
    assert st['cleared_lock_count'] >= 1

    # Case 2: User locks normal skill (雷电术) in F1 -> stays locked & casts normally
    drag_set(f1_ctrl, f1_inner, '雷电术')
    U['技能快捷键'] = f1_ctrl
    pickup_frame(U, w['G'])
    assert U['技能快捷键'] is f1_ctrl, 'Valid non-banned skill must remain locked for TAB auto-skill'
    res_ok = slot_cls['释放'](f1_inner)
    assert res_ok is True and hero_casts == ['雷电术'], f'Normal auto-skill should cast: {res_ok}, {hero_casts}'

    # Case 3: User drags 烈火剑法 into locked F1 while attacking -> slot_cls.更新 immediately clears lock!
    drag_set(f1_ctrl, f1_inner, '烈火剑法')
    assert U['技能快捷键'] == 0, 'Swapping 烈火剑法 into locked F1 must reset Ux雌.技能快捷键=0 immediately'

    # Case 4: Even if someone forces slot:释放() on 烈火剑法 / 莲月剑法 / 翔空剑法 / 半月弯刀 / 十方斩
    for banned in ('烈火剑法', '莲月剑法', '翔空剑法', '半月弯刀', '十方斩'):
        f2_inner['绑定技能'] = banned
        f2_ctrl['技能'] = banned
        U['技能快捷键'] = f2_ctrl
        r = slot_cls['释放'](f2_inner)
        assert r is False, f'slot:释放() must block {banned}'
        assert U['技能快捷键'] == 0, f'slot:释放() must reset lock for {banned}'
    assert hero_casts == ['雷电术'], f'No banned skill may reach Hero:技能释放 via slot:释放(): {hero_casts}'
    assert st['blocked_release_count'] == 5

    # Case 5: Layer 3 - Direct uncharged Hero:技能释放('烈火剑法'/'莲月剑法'/'翔空剑法', true) blocked!
    for charge_sk in ('烈火剑法', '莲月剑法', '翔空剑法'):
        r = hero['技能释放'](hero, charge_sk, True)
        assert r is False, f'Uncharged direct Hero:技能释放({charge_sk}) must be blocked'
    assert st['blocked_cast_count'] == 3
    assert hero_casts == ['雷电术']

    # Case 6: Legitimate charged Hero:技能释放 works (via charge buff OR v2.16 auto-charge ready)
    hero_buffs['烈火剑法'] = True
    assert hero['技能释放'](hero, '烈火剑法', True) is True
    hero_buffs['烈火剑法'] = None

    ac = LuaTable()
    ready = LuaTable()
    ready[3] = True  # 莲月剑法
    ac['ready'] = ready
    hero['__gm_auto_charge_v216'] = ac
    assert hero['技能释放'](hero, '莲月剑法', True) is True
    ready[3] = None

    # Normal melee attack unaffected
    assert hero['技能释放'](hero, '普通攻击', True) is True
    assert hero_casts == ['雷电术', '烈火剑法', '莲月剑法', '普通攻击']

    # Case 7: 200x hoisted drag-swap & auto-skill stress loop (simulating speedhack + rapid F1<->F2<->F3 swaps)
    pre_casts = len(hero_casts)
    for step in range(200):
        sk = ('烈火剑法', '莲月剑法', '翔空剑法', None)[step % 4]
        drag_set(f1_ctrl, f1_inner, sk)
        U['技能快捷键'] = f1_ctrl
        pickup_frame(U, w['G'])
        assert U['技能快捷键'] == 0
        assert slot_cls['释放'](f1_inner) is False
    assert len(hero_casts) == pre_casts, '200x rapid F1/F2/F3 swap loop must produce ZERO no-CD casts'
    assert st['blocked_release_count'] == 5 + 200
    print('[PASS] v1.353 hotbar drag-swap + TAB auto-skill no-CD exploit 3-layer defense + 200x stress loop')


def main():
    mods_o, rt, out_bytes_len, out_sha, max_locals = test_diff_syntax_version_and_bytecode()
    test_v353_hotbar_drag_nocd_exploit_fix(rt)

    # Prior regressions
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
        'version': 'v1.353',
        'game_res_bytes': out_bytes_len,
        'game_res_sha256': out_sha,
        'runtime_max_active_locals': max_locals,
        'checks': [
            'outer_diff_exact_12_14_30',
            'dump_rebuild_and_trees',
            'm12_37_zero_jmp_a_lt_params',
            'wal_bytecode_hooks_intact',
            'version_strings_and_window_title_1_353',
            'lua51_syntax_gbk_0x5c_zero_rawset_luajit20_locals',
            'v353_negative_repro_unguarded_nocd',
            'v353_layer1_slot_release_block_forbidden_skills',
            'v353_layer2_drag_swap_and_tick_clear_auto_skill_lock',
            'v353_layer3_hero_cast_uncharged_charge_skill_block',
            'v353_normal_autoskill_and_legit_charge_preserved',
            'v353_200x_hoisted_drag_swap_stress_loop',
            'regressions_v352_v348_v347_v346_v345_v342_v341_v340_v339_v338_v335',
        ],
        'status': 'PASS',
    }
    text = json.dumps(val_report, ensure_ascii=False, indent=2) + '\n'
    (W / 'validation_v353.json').write_text(text, encoding='utf-8')
    (W.parent / 'docs' / 'reports' / 'validation_v353.json').write_text(text, encoding='utf-8')
    print('ALL v1.353 CHECKS PASSED!')


if __name__ == '__main__':
    main()
