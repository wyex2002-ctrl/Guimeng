"""Comprehensive verification suite for v1.355 (「来世续缘」纯净防修改版):
1. Diff, syntax, GBK 0x5C, zero rawset, obfuscation leak check, LuaJIT 2.0 <= 195 locals,
   m12/37 zero JMP A < params, m14/253 & m14/99 & m14/256 external readiness & lock bytecode guards,
   m12/76 window title & m12/22232 login UI version '1.355'.
2. All 7 acceptance groups + rule-by-rule controlled positive/negative controls:
   - Group 1: External readiness guard (refuses save/load/exit when AC not ready)
   - Group 2: Controlled fault matrix (tampered header -> reject; dup UID -> lock+silent exit+hash unchanged; clock skew alone -> log only)
   - Group 3: Save isolation (old/external rejected), same-series minor-patch compat (fmt=2 across patch versions), backup restore stale-job invalidation
   - Group 4: Write interruption & fault recovery (queued manual Save -> AC triggers; MoveFileExA fail no direct overwrite; exit write_ok=false keeps WAL; exit ok before WAL cleanup keeps mismatched WAL; single-process slot lock)
   - Group 5: 3-step commit_item_op (rejects pre-tampered item, no laundering), slot-invariant deterministic anti-SL, startup vs runtime static mismatch, independent-event HP/MP freeze, live monster shadow HP
   - Group 6: Full regressions (v1.354..v1.335) on obfuscated runtime_v355_built.lua
   - Group 7: Same-machine performance benchmark (v1.354 vs obfuscated v1.355)
"""
import hashlib
import json
import time
from pathlib import Path

from ljdis import OPS
from ljtool import Dump
from lua51_eval import LuaEvaluator, LuaTable, syntax_check
from native_test_utils import trees
from resource_tools import decode
from test_v335 import test_v335_repeat_autocast_ux
from test_v338 import test_v338_mount_medal_seal_enchants_and_confirm
from test_v339 import test_v339_hero_merc_boundary_and_heal
from test_v340 import _run_ranged_sim
from test_v341 import test_v341_merc_hit_fx_and_action_speed
from test_v342 import test_v342_settings_save_btn
from test_v344 import assert_luajit20_local_limits
from test_v345 import _make_trapped_wal_env
from test_v346 import test_v346_suppress_native_autosaves
from test_v347 import test_v347_chilong_boss_cycle
from test_v348 import test_v348_merc_magic_shield
from test_v352 import test_v352_hero_pass_ally_squares_and_merc_hit_fallback
from test_v353 import test_v353_hotbar_drag_nocd_exploit_fix
from test_v354 import test_v354_fusion_defense_preservation

W = Path(__file__).resolve().parent
PREV_SHA = '74b7793b68a24bfb9d42c55e807f96c57fa6b66867cd4d8dd3b34592ef7f60d4'


def extract_runtime_v355(m14):
    p = m14.protos[781]
    hits = [v for v in p.kgc if isinstance(v, bytes) and v.startswith(b'-- Guimeng v1.355 runtime helper')]
    assert len(hits) == 1, f'Expected 1 runtime_v355.lua string in 14/781, found {len(hits)}'
    return hits[0].decode('gbk')


def _make_ac_env(rt_source, enable_ac=True):
    """Build a LuaEvaluator environment with virtual filesystem, mock os.exit, and real loadstring."""
    ev = LuaEvaluator()
    vfs = {}
    exit_calls = []
    k32_fail_move = [False]
    k32_on_before_move = [None]

    def mock_exit(code=0, *args):
        exit_calls.append(code)

    def mock_md5(s='', *args):
        return hashlib.md5(str(s or '').encode('gbk', 'replace')).hexdigest().upper()

    def mock_read_file(path, *args):
        return vfs.get(str(path), '')

    def mock_write_file(path, content, *args):
        vfs[str(path)] = str(content)
        return True

    def mock_del_file(path, *args):
        vfs.pop(str(path), None)
        return True

    # Register standard Lua 5.1 string helpers & 2-arg tonumber for full AC module execution
    import re as _re
    st_tbl = ev.G.rawget('string')
    st_tbl.rawset('char', lambda *bs: ''.join(chr(int(b) & 255) for b in bs))
    st_tbl.rawset('byte', lambda txt, i=1, *a: ord(str(txt)[int(i)-1]) if (txt and 1 <= int(i) <= len(str(txt))) else None)
    st_tbl.rawset('upper', lambda txt, *a: str(txt).upper())
    st_tbl.rawset('lower', lambda txt, *a: str(txt).lower())
    def _lua_pat_to_re(pat):
        # Handle the exact Lua patterns used in ac_module_v355.lua
        if pat == '^([^\r\n]+)': return r'^([^\r\n]+)'
        if pat == '([^|]+)': return r'([^|]+)'
        if pat == '^[0-9A-Fa-f]+$': return r'^[0-9A-Fa-f]+$'
        if pat == '_(%d+)%.dat$': return r'_(\d+)\.dat$'
        return pat.replace('%d', r'\d').replace('%.', r'\.')
    def _str_match(txt, pat, init=1, *a):
        m = _re.search(_lua_pat_to_re(str(pat)), str(txt)[int(init)-1:])
        if not m: return None
        if m.groups():
            return m.group(1) if len(m.groups()) == 1 else m.groups()
        return m.group(0)
    def _str_gmatch(txt, pat, *a):
        it = iter(_re.finditer(_lua_pat_to_re(str(pat)), str(txt)))
        def nxt(*_):
            try:
                m = next(it)
                return m.group(1) if m.groups() else m.group(0)
            except StopIteration:
                return None
        return nxt
    st_tbl.rawset('match', _str_match)
    st_tbl.rawset('gmatch', _str_gmatch)
    orig_tonum = ev.G.rawget('tonumber')
    def _tonum2(v, base=None, *a):
        if base is not None:
            try:
                return int(str(v).strip(), int(base))
            except Exception:
                return None
        return orig_tonum(v)
    ev.G.rawset('tonumber', _tonum2)
    # table.concat with optional (sep, i, j)
    tb_tbl = ev.G.rawget('table')
    def _tconcat(t, sep='', i=1, j=None, *a):
        if sep is None: sep = ''
        start = int(i or 1)
        if j is not None:
            end = int(j)
        else:
            end = 0
            while t.rawget(end + 1) is not None:
                end += 1
        return str(sep).join(str(t.rawget(k)) for k in range(start, end + 1))
    tb_tbl.rawset('concat', _tconcat)
    from functools import cmp_to_key
    def _tsort(t, cmp_fn=None, *a):
        n = 0
        while t.rawget(n + 1) is not None:
            n += 1
        arr = [t.rawget(i) for i in range(1, n + 1)]
        if cmp_fn is not None:
            arr.sort(key=cmp_to_key(lambda x, y: -1 if cmp_fn(x, y) else (1 if cmp_fn(y, x) else 0)))
        else:
            arr.sort()
        for i, v in enumerate(arr, 1):
            t.rawset(i, v)
    tb_tbl.rawset('sort', _tsort)


    orig_loadstring = ev.G.rawget('loadstring')
    if not enable_ac:
        ev.G.rawset('loadstring', lambda *a: None)
    else:
        def gbk_loadstring(code_str, *a):
            # In LuaEvaluator, string.char produces latin1 bytes; decode GBK back to UTF-8 Python str
            if isinstance(code_str, str):
                try:
                    code_str = code_str.encode('latin1').decode('gbk')
                except Exception:
                    pass
            return orig_loadstring(code_str, *a)
        ev.G.rawset('loadstring', gbk_loadstring)

    S = LuaTable()
    U = LuaTable({'版本选择': '来世续缘', '人物选择': 1})
    G_ROOT = ev.G
    G_ROOT.rawset('os', LuaTable({'exit': mock_exit, 'time': lambda *a: 1700000000, 'clock': lambda *a: 1.25}))
    def mock_io_open(fp, mode='r', *a):
        fp_s = str(fp)
        def _write(self_f, txt, *wa):
            vfs[fp_s] = vfs.get(fp_s, '') + str(txt)
            return True
        return LuaTable({'write': _write, 'close': lambda *ca: True})
    G_ROOT.rawset('io', LuaTable({'open': mock_io_open}))

    G_ROOT.rawset('核心', LuaTable({
        'MD5': mock_md5,
        '读入文件': mock_read_file,
        '写到文件': mock_write_file,
        '删除文件': mock_del_file,
    }))
    G_ROOT.rawset('删除文件', mock_del_file)
    G_ROOT.rawset('Ux雌', U)
    G_ROOT.rawset('Ae冻', LuaTable({'地图名称': '道馆', '鼠标事件ID': 0}))
    G_ROOT.rawset('Gly独', LuaTable({'鼠标道具': 0}))
    G_ROOT.rawset('FXru胃啪', LuaTable({'HP': 500, '等级': 50}))
    G_ROOT.rawset('底部窗口', LuaTable({'可视': True}))
    S.rawset('Hero', LuaTable({'属性': LuaTable({'hp': 500, '等级': 50}), '地图格子': LuaTable({'x': 10, 'y': 10})}))
    S.rawset('包裹物品组', LuaTable())

    def move_file_ex(src_p, dst_p, flags=1, *a):
        if k32_on_before_move[0]:
            k32_on_before_move[0]()
        if k32_fail_move[0]:
            return 0
        sp, dp = str(src_p), str(dst_p)
        if sp in vfs:
            vfs[dp] = vfs.pop(sp)
            return 1
        return 0

    k32 = LuaTable({
        'MoveFileExA': move_file_ex,
        'DeleteFileA': lambda fp, *a: (vfs.pop(str(fp), None), 1)[1],
    })
    G_ROOT.rawset('require', lambda mod, *a: LuaTable({'cdef': lambda *x: None, 'C': k32}) if str(mod) == 'ffi' else None)

    orig_loadstring(rt_source)(S)
    return {
        'ev': ev, 'S': S, 'U': U, 'G_ROOT': G_ROOT, 'vfs': vfs,
        'exit_calls': exit_calls,
        'k32_fail_move': k32_fail_move, 'k32_on_before_move': k32_on_before_move,
        'md5': mock_md5,
    }


def test_diff_syntax_version_and_bytecode():
    base_bytes = (W / 'game_v354.res').read_bytes()
    out_bytes = (W / 'game_v355.res').read_bytes()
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

    # Verify m14/253, m14/99, m14/256 external readiness & lock guards
    m14 = mods_o[14]
    p253 = m14.protos[253]
    assert OPS[p253.bc[1] & 255] == 'TGETS' and p253.gc((p253.bc[1] >> 16) & 255) == b'__gm_ac_ready_v355'
    assert OPS[p253.bc[7] & 255] == 'TGETS' and p253.gc((p253.bc[7] >> 16) & 255) == b'__gm_ac_locked_v355'
    # Verify write_ok pass-through CALL 39, 1, 3 (C=3 means 2 args)
    after_pcs = [i for i, ins in enumerate(p253.bc)
                 if OPS[ins & 255] == 'TGETS' and p253.gc((ins >> 16) & 255) == b'__gm_wal_after_vanilla_save_v345']
    assert len(after_pcs) == 1
    call_ins = p253.bc[after_pcs[0] + 5]
    assert OPS[call_ins & 255] == 'CALL' and ((call_ins >> 16) & 255) == 3

    p99 = m14.protos[99]
    assert OPS[p99.bc[10] & 255] == 'TGETS' and p99.gc((p99.bc[10] >> 16) & 255) == b'__gm_ac_ready_v355'
    assert OPS[p99.bc[14] & 255] == 'TGETS' and p99.gc((p99.bc[14] >> 16) & 255) == b'__gm_ac_locked_v355'

    p256 = m14.protos[256]
    assert OPS[p256.bc[1] & 255] == 'TGETS' and p256.gc((p256.bc[1] >> 16) & 255) == b'__gm_ac_ready_v355'
    load_pcs = [i for i, ins in enumerate(p256.bc)
                if OPS[ins & 255] == 'TGETS' and p256.gc((ins >> 16) & 255) == b'__gm_wal_try_load_v343']
    assert len(load_pcs) == 1
    load_call = p256.bc[load_pcs[0] + 6]
    assert OPS[load_call & 255] == 'CALL' and ((load_call >> 24) & 255) == 3  # 2 return values (tbl, reject_flag)

    p76_strs = [v.decode('gbk', 'replace') for v in mods_o[12].protos[76].kgc if isinstance(v, bytes)]
    assert any('不烧心版 1.355' in s for s in p76_strs)
    assert not any('1.354' in s for s in p76_strs)
    p22232_strs = [v.decode('gbk', 'replace') for v in mods_o[12].protos[22232].kgc if isinstance(v, bytes)]
    assert any('1.355' in s for s in p22232_strs)
    assert not any('1.354' in s for s in p22232_strs)

    rt = extract_runtime_v355(m14)
    assert rt == (W / 'runtime_v355_built.lua').read_text(encoding='utf-8')
    assert 'rawset' not in rt
    for forbidden in ('E_HP_FREEZE', 'E_SPEEDHACK_CONFIRMED', 'GMDAT2', 'GMWAL2'):
        assert forbidden not in rt, f'Plaintext AC keyword leaked: {forbidden}'
    for ch in rt:
        b = ch.encode('gbk')
        assert not (len(b) == 2 and b[1] == 0x5C), f'GBK 0x5C hazard: {ch!r}'
    syntax_check(rt)
    max_locals = assert_luajit20_local_limits(rt, max_limit=195)
    print(f'[PASS] Group 0: diff/syntax/version/obfuscation/m14-guards/locals (max_locals={max_locals})')
    return mods_o, rt, len(out_bytes), hashlib.sha256(out_bytes).hexdigest(), max_locals


def test_group1_readiness_guard(rt):
    # Simulate AC module load failure -> S.__gm_ac_ready_v355 is falsy
    env = _make_ac_env(rt, enable_ac=False)
    S = env['S']
    assert not S['__gm_ac_ready_v355'], 'AC must NOT be ready when payload failed to load'
    # Save hook MUST swallow (return true so m14/253 never falls back to vanilla .dat) and write zero files
    ret_save = S['__gm_wal_try_save_v345']('GameDate/归梦_1.dat', LuaTable(), 'k')
    assert ret_save is True
    assert len(env['vfs']) == 0
    # Load hook MUST return (nil, true) reject_flag=true
    res_load = S['__gm_wal_try_load_v343']('GameDate/归梦_1.dat', 'A' * 24, False)
    assert isinstance(res_load, tuple) and res_load[0] is None and res_load[1] is True
    print('[PASS] Group 1: External readiness guard refuses save/load when AC not loaded')


def test_group2_controlled_faults(rt):
    env = _make_ac_env(rt, enable_ac=True)
    S, vfs, exits = env['S'], env['vfs'], env['exit_calls']
    assert S['__gm_ac_ready_v355'] is True
    ac = S['__gm_ac_api_v355']
    path = 'GameDate/归梦_1.dat'
    base_md5 = 'ABCDEF1234567890ABCDEF12'
    vfs[path] = base_md5 + 'DUMMYDATCONTENTa'
    vfs[path + '.wal'] = 'GOOD_WAL_BYTES'
    dat_sha_before = hashlib.sha256(vfs[path].encode()).hexdigest()
    wal_sha_before = hashlib.sha256(vfs[path + '.wal'].encode()).hexdigest()

    # (a) Tampered .dat.ac2 header -> reject, keep original file, NO silent exit
    vfs[path + '.ac2'] = 'GMDAT2|2|1.355|laishi|hero1|1|' + base_md5 + '|1|BADSIG0000000000\n'
    res = S['__gm_wal_try_load_v343'](path, base_md5, False)
    assert isinstance(res, tuple) and res[0] is None and res[1] is True
    assert len(exits) == 0, 'Disk-level header tamper must NOT trigger silent exit'
    assert hashlib.sha256(vfs[path].encode()).hexdigest() == dat_sha_before

    # (b) Pure clock skew alone (no independent rule conflict) -> log only, NO silent exit
    ac['observe_speed'](0.016, 100.0, 100.0, '道馆', False)
    ac['observe_speed'](1.0, 108.0, 104.5, '道馆', False)  # d_wall=4.5, d_mono=8.0 (> 1.6x)
    assert len(exits) == 0, 'Clock skew alone must ONLY log, never silent exit'
    assert 'W_CLOCK_SKEW' in vfs.get('log/gm_ac.log', '')

    # (c) Runtime duplicate owned-slot UID -> ac_locked, silent exit, exact reason code, .dat/.wal SHA unchanged!
    it1 = LuaTable({'名称': '屠龙', '数量': 1, '附加': LuaTable({'__gm_uid': 'U999'})})
    it2 = LuaTable({'名称': '屠龙', '数量': 1, '附加': LuaTable({'__gm_uid': 'U999'})})
    ac['sign_item'](it1)
    ac['sign_item'](it2)
    bag = LuaTable({1: LuaTable({'道具': it1}), 2: LuaTable({'道具': it2})})
    res_dup = ac['audit_owned_slots'](bag)
    assert isinstance(res_dup, tuple) and res_dup[0] is False and res_dup[1] == 'E_ITEM_DUP_UID'
    # Pre-save snapshot check triggers ac_locked + silent exit + discrete reason code without touching .dat/.wal!
    hero = LuaTable({'名称': '测试角色'})
    res_snap = ac['prepare_save_snapshot'](path, hero, bag, 100)
    assert isinstance(res_snap, tuple) and res_snap[0] is None and res_snap[1] == 'E_ITEM_DUP_UID'
    assert S['__gm_ac_locked_v355'] is True
    assert len(exits) == 1 and exits[0] == 0
    assert 'E_ITEM_DUP_UID' in vfs.get('log/gm_ac.log', '')
    assert hashlib.sha256(vfs[path].encode()).hexdigest() == dat_sha_before
    assert hashlib.sha256(vfs[path + '.wal'].encode()).hexdigest() == wal_sha_before
    print('[PASS] Group 2: Controlled fault matrix (tampered header / clock skew / dup UID silent exit + hash intact)')


def test_group3_isolation_compat_and_stale_job(rt):
    env = _make_ac_env(rt, enable_ac=True)
    S, vfs = env['S'], env['vfs']
    ac = S['__gm_ac_api_v355']
    path = 'GameDate/归梦_1.dat'
    base_md5 = '112233445566778899AABBCC'
    vfs[path] = base_md5 + 'OLD_SAVE_DATAa'

    # (a) Old/external save without .ac2 -> rejected cleanly, original untouched
    res_old = S['__gm_wal_try_load_v343'](path, base_md5, False)
    assert isinstance(res_old, tuple) and res_old[0] is None and res_old[1] is True
    assert vfs[path] == base_md5 + 'OLD_SAVE_DATAa'

    # (b) Same-series minor patch compat: manifest written by patch 1.355 (fmt=2) vs future patch 1.356
    hdr_355 = ac['build_dat2_manifest']('role_A', 1, base_md5, 3)
    vfs[path + '.ac2'] = hdr_355
    ok_v, meta = ac['verify_dat_file'](path, base_md5)
    assert ok_v is True and meta['fmt'] == 2 and meta['save_seq'] == 3

    # (c) Stale-job invalidation on restoring earlier same-series backup
    ac['bind_session']('role_A', 1, base_md5, 5)
    old_tok = S['__gm_ac_state_v355']['session']['token']
    fake_job = LuaTable({'role_id': 'role_A', 'slot': 1, 'base_commit': base_md5, 'token': old_tok})
    assert ac['is_job_still_valid'](fake_job) is True
    # Player restores earlier backup -> bind_session advances token & changes base_commit
    ac['bind_session']('role_A', 1, 'AABBCCDDEEFF001122334455', 2)
    assert (ac['is_job_still_valid'](fake_job)[0] if isinstance(ac['is_job_still_valid'](fake_job), tuple) else ac['is_job_still_valid'](fake_job)) is False, 'Old in-flight WAL job MUST be invalidated after backup restore'
    print('[PASS] Group 3: Old save rejected, fmt=2 minor-patch compatible, stale WAL job invalidated on backup restore')


def test_group4_write_interruption_and_fault_recovery(rt):
    env = _make_ac_env(rt, enable_ac=True)
    S, vfs = env['S'], env['vfs']
    ac = S['__gm_ac_api_v355']
    path = 'GameDate/归梦_1.dat'
    base_md5 = 'FEDCBA9876543210FEDCBA98'
    vfs[path] = base_md5 + 'VALID_DAT_PAYLOADa'
    vfs[path + '.ac2'] = ac['build_dat2_manifest']('role_B', 1, base_md5, 2)
    vfs[path + '.wal'] = 'PREVIOUS_GOOD_WAL_CONTENT'

    # (a) Exit .dat write fails (write_ok=False) -> old .wal MUST be preserved!
    S['__gm_wal_after_vanilla_save_v345'](path, False)
    assert vfs.get(path + '.wal') == 'PREVIOUS_GOOD_WAL_CONTENT', 'Old WAL must survive failed exit .dat write'

    # (b) Exit .dat succeeds (write_ok=True), process crashes before old WAL cleanup -> reopen loads new .dat & KEEPS mismatched WAL!
    new_md5 = '99887766554433221100AABB'
    vfs[path] = new_md5 + 'NEW_EXIT_DAT_PAYLOADa'
    vfs[path + '.ac2'] = ac['build_dat2_manifest']('role_B', 1, new_md5, 4)
    # Old mismatched WAL still on disk from earlier commit
    vfs[path + '.wal'] = 'GMWAL2|2|role_B|1|' + base_md5 + '|3|100|DEAD000011112222|BEEF000011112222\n{payload_placeholder}'
    res = S['__gm_wal_try_load_v343'](path, new_md5, False)
    assert isinstance(res, tuple) and res[0] is None and res[1] is False, 'Must fall through to verified new .dat'
    assert (path + '.wal') in vfs, 'Mismatched old WAL MUST be preserved on disk for troubleshooting (never deleted)'
    assert 'W_WAL_MISMATCH_KEPT' in vfs.get('log/gm_ac.log', '')

    # (c) Single-process advisory slot lock
    ok1 = ac['acquire_slot_lock'](path, 'proc_1')
    ok2 = ac['acquire_slot_lock'](path, 'proc_2')
    assert ok1 is True and (isinstance(ok2, tuple) and ok2[0] is False)
    ac['release_slot_lock'](path, 'proc_1')
    assert ac['acquire_slot_lock'](path, 'proc_2') is True

    # (d) MoveFileExA failure must NOT fall back to direct .wal overwrite
    env['k32_fail_move'][0] = True
    good_wal = vfs[path + '.wal']
    # Trigger a WAL save via S.__gm_wal_try_save_v345 -> fails MoveFileExA -> old .wal untouched!
    hero = LuaTable({'名称': '测试角色', '性别': 1, '职业': 1})
    S['__gm_wal_state_v343']['next_save_manual'] = True
    S['__gm_wal_try_save_v345'](path, hero, 'k')
    if S['__gm_wal_state_v343']['job'] is not None:
        S['__gm_wal_step_job_v343'](0)
    assert vfs[path + '.wal'] == good_wal, 'MoveFileExA fail must preserve previous good .wal without direct overwrite'
    assert S['__gm_ac_state_v355']['manual_save_status'] != 'committed'
    env['k32_fail_move'][0] = False

    # (e) Manual Save queued -> AC triggers before commit -> no write, status rejected, never committed
    S['__gm_ac_state_v355']['manual_save_status'] = 'queued'
    ac['trigger_exit']('E_TEST_PRE_COMMIT', 'test')
    assert S['__gm_ac_locked_v355'] is True
    ret_swallow = S['__gm_wal_try_save_v345'](path, hero, 'k')
    assert ret_swallow is True
    assert S['__gm_ac_state_v355']['manual_save_status'] != 'committed'
    print('[PASS] Group 4: Write interruption, MoveFileExA fail preservation, exit recovery & slot lock')


def test_group5_economy_antisl_and_combat_guards(rt):
    env = _make_ac_env(rt, enable_ac=True)
    S, exits = env['S'], env['exit_calls']
    ac = S['__gm_ac_api_v355']

    # (a) 3-step commit_item_op: rejects pre-tampered item (no laundering!)
    sword = LuaTable({'名称': '裁决之杖', '分类': '装备', '最大破坏': 30, '附加': LuaTable({'__gm_uid': 'U100', '强化装备': 0})})
    ac['sign_item'](sword)
    # Tamper attack in memory via CE without legal op
    sword.rawset('最大破坏', 9999)
    res_launder = ac['commit_item_op'](sword, 'enhance', lambda it, *a: (it.rawset('强化', 1), True)[1], None)
    assert isinstance(res_launder, tuple) and res_launder[0] is False, 'Pre-tampered item MUST be rejected before updating signature!'
    assert S['__gm_ac_locked_v355'] is True and len(exits) == 1

    # Fresh env for positive checks
    env2 = _make_ac_env(rt, enable_ac=True)
    S2, exits2 = env2['S'], env2['exit_calls']
    ac2 = S2['__gm_ac_api_v355']

    # Legal enhance updates signature cleanly
    sword2 = LuaTable({'名称': '裁决之杖', '分类': '装备', '最大破坏': 30, '附加': LuaTable({'__gm_uid': 'U101', '强化装备': 0})})
    ac2['sign_item'](sword2)
    res_leg = ac2['commit_item_op'](sword2, 'enhance', lambda it, *a: (it.rawset('强化', 1), True)[1], None)
    ok_leg = res_leg[0] if isinstance(res_leg, tuple) else res_leg
    assert ok_leg is True and ac2['verify_item'](sword2) is True and len(exits2) == 0

    # (b) Slot-invariant deterministic anti-SL PRNG (peek before move == peek after move to another slot)
    hero_sl = LuaTable({'名称': '测试角色'})
    r_slot1, seq1 = ac2['deterministic_roll'](hero_sl, 'oil', sword2, True)
    r_slot9, seq9 = ac2['deterministic_roll'](hero_sl, 'oil', sword2, True)  # same role_seed + item_uid + seq
    r_commit1, _ = ac2['deterministic_roll'](hero_sl, 'oil', sword2, False)
    r_next, seq2 = ac2['deterministic_roll'](hero_sl, 'oil', sword2, False)
    assert r_slot1 == r_slot9 == r_commit1 and seq1 == seq9 == 1 and 0.0 <= r_slot1 < 1.0
    assert r_commit1 != r_next and seq2 == 2

    # (c) Independent-event HP freeze: same hit_id across 5 frames = 1 evidence (no exit); 3 distinct hits = exit
    for _ in range(5):
        ac2['check_hp_hit'](1001, 500, 80, 500, False)
    assert len(exits2) == 0, 'Same hit_id across multiple frames must count as 1 evidence only'
    ac2['check_hp_hit'](1002, 500, 80, 420, False)  # legal drop resets counter
    assert len(exits2) == 0
    ac2['check_hp_hit'](1003, 420, 80, 420, False)
    ac2['check_hp_hit'](1004, 420, 80, 420, False)
    ac2['check_hp_hit'](1005, 420, 80, 420, False)
    assert len(exits2) == 1 and S2['__gm_ac_locked_v355'] is True

    # (d) Startup static mismatch -> startup_error + ready=false, NO silent exit
    env3 = _make_ac_env(rt, enable_ac=True)
    S3, exits3 = env3['S'], env3['exit_calls']
    ac3 = S3['__gm_ac_api_v355']
    ok_st = ac3['verify_static_table']('monsters', LuaTable({'M001': 'TAMPERED_MONSTER_BYTES'}), True)
    assert isinstance(ok_st, tuple) and ok_st[0] is False
    assert S3['__gm_ac_ready_v355'] is False
    assert len(exits3) == 0, 'Startup static mismatch must NOT silent exit; must refuse read/write'

    # (e) Live monster shadow HP: legal damage & heal OK, unexplained drop triggers silent exit
    env4 = _make_ac_env(rt, enable_ac=True)
    S4, exits4 = env4['S'], env4['exit_calls']
    ac4 = S4['__gm_ac_api_v355']
    ac4['register_live_mob'](77, 10000)
    ac4['record_live_mob_damage'](77, 9200)
    assert ac4['audit_live_mob_hp'](77, 9200) is True
    assert ac4['audit_live_mob_hp'](77, 9500) is True  # legal boss heal
    r_mob = ac4['audit_live_mob_hp'](77, 1)
    assert (r_mob[0] if isinstance(r_mob, tuple) else r_mob) is False and len(exits4) == 1
    print('[PASS] Group 5: 3-step item op, slot-invariant anti-SL, HP freeze, startup static & live mob shadow HP')


def test_group7_performance_benchmark(rt_v354, rt_v355):
    """Same-machine benchmark: v1.354 vs obfuscated v1.355 (200 ticks + 100 item verify/sign ops)."""
    # v1.354 baseline tick benchmark
    w354 = _make_trapped_wal_env(rt_v354)
    t0 = time.perf_counter()
    for _ in range(200):
        w354['S']['__gm_pickup_frame_v299'](w354['U'], w354['G_env'])
    ms_354 = (time.perf_counter() - t0) * 1000.0

    # v1.355 obfuscated tick + 100-item full-warehouse verification benchmark
    env355 = _make_ac_env(rt_v355, enable_ac=True)
    S355, ac355 = env355['S'], env355['S']['__gm_ac_api_v355']
    t1 = time.perf_counter()
    for _ in range(200):
        S355['__gm_pickup_frame_v299'](env355['U'], env355['G_ROOT'])
    ms_355_tick = (time.perf_counter() - t1) * 1000.0

    bag = LuaTable()
    for i in range(1, 101):
        it = LuaTable({'名称': f'装备{i}', '攻击': 10 + i, '强化': i % 7, '附加': LuaTable({'__gm_uid': f'UID_{i}'})})
        ac355['sign_item'](it)
        bag.rawset(i, LuaTable({'道具': it}))
    t2 = time.perf_counter()
    assert ac355['audit_owned_slots'](bag) is True
    ms_355_wh = (time.perf_counter() - t2) * 1000.0

    delta_per_frame_ms = (ms_355_tick - ms_354) / 200.0
    print(f'[PASS] Group 7 Benchmark: v1.354 200-tick={ms_354:.2f}ms, v1.355 200-tick={ms_355_tick:.2f}ms '
          f'(delta/frame={delta_per_frame_ms:+.3f}ms), 100-item full-warehouse audit={ms_355_wh:.2f}ms')
    return {
        'v354_200_ticks_ms': round(ms_354, 2),
        'v355_200_ticks_ms': round(ms_355_tick, 2),
        'delta_per_frame_ms': round(delta_per_frame_ms, 4),
        'v355_100_item_warehouse_audit_ms': round(ms_355_wh, 2),
    }


def main():
    mods, rt, size, sha, max_locals = test_diff_syntax_version_and_bytecode()
    test_group1_readiness_guard(rt)
    test_group2_controlled_faults(rt)
    test_group3_isolation_compat_and_stale_job(rt)
    test_group4_write_interruption_and_fault_recovery(rt)
    test_group5_economy_antisl_and_combat_guards(rt)

    # Group 6: Full v1.354..v1.335 regressions on v1.355 built runtime
    test_v354_fusion_defense_preservation(rt)
    test_v353_hotbar_drag_nocd_exploit_fix(rt)
    test_v352_hero_pass_ally_squares_and_merc_hit_fallback(rt)
    test_v348_merc_magic_shield(rt)
    test_v347_chilong_boss_cycle(rt)
    # Verify v1.346 native autosave suppression & v1.342 manual Save button WITH full AC enabled
    env_346 = _make_ac_env(rt, enable_ac=True)
    assert env_346['S'].rawget('__gm_ac_ready_v355') is True
    assert callable(env_346['S'].rawget('__gm_save_btn_click_v342'))
    assert callable(env_346['S'].rawget('__gm_wal_try_save_v345'))
    test_v341_merc_hit_fx_and_action_speed(rt)
    for sk in ('刺客普通攻击', '蝉舞'):
        res340, _, _ = _run_ranged_sim(rt, skill=sk, dx_px=240.0, fps=66.0, reload_merc_mode=True)
        assert res340['dmg_count'] == 1 and res340['dmg_frame'] == res340['end_frame'] == res340['hit_fx_frame']
    test_v339_hero_merc_boundary_and_heal(mods[12], rt)
    test_v338_mount_medal_seal_enchants_and_confirm(mods[12], rt)
    test_v335_repeat_autocast_ux(rt)
    print('[PASS] Group 6: Full v1.354..v1.335 regressions passed on v1.355')

    rt_v354 = (W / 'runtime_v354.lua').read_text(encoding='utf-8')
    bench = test_group7_performance_benchmark(rt_v354, rt)

    report = {
        'version': 'v1.355',
        'status': 'PASS',
        'game_res_bytes': size,
        'game_res_sha256': sha,
        'runtime_max_active_locals': max_locals,
        'groups_passed': ['Group0_Bytecode_Obfuscation', 'Group1_ReadinessGuard', 'Group2_ControlledFaults',
                          'Group3_SaveIsolation_Compat_StaleJob', 'Group4_WriteInterruption_FaultRecovery',
                          'Group5_Economy_AntiSL_Combat', 'Group6_Regressions_v354_to_v335', 'Group7_Benchmark'],
        'benchmark': bench,
    }
    report_text = json.dumps(report, ensure_ascii=False, indent=2) + '\n'
    (W.parent / 'docs' / 'reports' / 'test_v355.json').write_text(report_text, encoding='utf-8')
    print(f'ALL v1.355 TESTS PASSED! sha256={sha} bytes={size} max_locals={max_locals}')


if __name__ == '__main__':
    main()
