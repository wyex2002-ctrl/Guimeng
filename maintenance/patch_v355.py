"""v1.355 patch: 「来世续缘」纯净防修改版（不兼容旧档 + 8 大防线 + 静默秒退 + 混淆封装）
1. 严格范围：仅针对「来世续缘」（「前尘忆梦」完全不纳入修改范围），纯 game.res 实现，
   零 .exe/DLL 修改、零商业加壳、零 rawset、零写入 Gly独。
2. m14 外置字节码守卫与写盘总锁：
   - m14/253 (Gly独.存档):
     * PC 0 外置就绪守卫 (S.__gm_ac_ready_v355) + 会话锁 (S.__gm_ac_locked_v355)：未就绪或
       已锁定时直接返回 false 拒绝落盘（即便 runtime 加载失败也能拦截）。
     * PC 571 (核心.写到文件 前): 二次检查 S.__gm_ac_locked_v355，锁定时中止退出档写入。
     * PC 581-582: 向 S.__gm_wal_after_vanilla_save_v345(path, write_ok) 透传 R38 写盘结果，
       仅在退出 .dat 确认写盘成功且校验通过后才清理旧 .wal。
   - m14/99 (Gly独.结束游戏):
     * PC 9 检查 S.__gm_ac_ready_v355 且非 S.__gm_ac_locked_v355，未就绪或已锁定时跳过退出写盘。
   - m14/256 (Gly独.读档):
     * PC 0 外置就绪守卫 (S.__gm_ac_ready_v355)：未就绪时直接返回 false，不读档不改原文件。
     * PC 1117: CALL 32, 3, 4 接收第 2 返回值 reject_flag (R33)，校验拒绝时直接返回 false，
       不回退原版 .dat 解码。
3. 构建时静态指纹生成 + 混淆封装：
   - 从 m12/6488 (264 条怪物 4BD5)、m12/6486 (268 条技能 4BD5)、m12/4111 (物品/商店常量)
     生成构建时预期指纹并输出覆盖清单到 build_v355.json。
   - 将 ac_module_v355.lua 注入构建指纹后经滚动 XOR + Hex 混淆封装为 S.__gm_ac_boot_v355
     嵌入 runtime_v355.lua（game_v355.res 内无明文防修改脚本与中文关键词）。
4. 保留 v1.354..v1.299 全部功能与修复，更新全部版本号至 1.355（含 m12/76 窗口标题栏与 m12/22232 登录界面）。
"""
import hashlib
import json
import struct
import zlib

from ac_build_secret import LUA_SECRET_PLACEHOLDER, load_build_secret
from ljdis import OPS
from ljtool import Dump, Proto, rc4
from patch_v139 import W, abc, ad, gcid, rebuild_proto
from patch_v201 import set_string
from patch_v289 import splice
from resource_tools import decode

BASE_SHA = '74b7793b68a24bfb9d42c55e807f96c57fa6b66867cd4d8dd3b34592ef7f60d4'
MODULES = (12, 14, 30)

# Exact same deterministic 64-bit keyed hash as ac_module_v355.lua (ac_hash16)
MOD32 = 4294967296


def _mix32(h: int, b: int, mul: int) -> int:
    h = (h * mul + b) % MOD32
    hi = h // 65536
    return ((h % 65536) * 65537 + hi) % MOD32


def py_ac_hash16(data_bytes: bytes, salt: str, secret: bytes) -> str:
    """Bit-exact mirror of ac_module_v355.lua ac_hash16(str, salt)."""
    s = salt.encode('utf-8') + b'|' + secret + b'|' + data_bytes
    h1 = 2166136261
    h2 = 3735928559
    n = len(s)
    for i, b in enumerate(s, 1):
        h1 = _mix32(h1, b + i, 16777619)
        h2 = _mix32(h2, b * 3 + i * 7, 2246822519)
    h1 = _mix32(h1, n, 16777619)
    h2 = _mix32(h2, n * 13, 2246822519)
    return f'{h1:08X}{h2:08X}'


def extract_build_fingerprints(m12, secret: bytes):
    """Generate build-time expected static fingerprints from confirmed m12 templates."""
    fp = {'monsters': {}, 'skills': {}, 'items': {}}

    # m12/6488: 264 4BD5 XOR monster configs
    p_mob = m12.protos[6488]
    mob_idx = 0
    for val in p_mob.kgc:
        if isinstance(val, bytes) and val.startswith(b'4BD5'):
            mob_idx += 1
            fp['monsters'][f'M{mob_idx:03d}'] = py_ac_hash16(val, 'STATIC_monsters', secret)

    # m12/6486: 268 4BD5 XOR skill configs
    p_sk = m12.protos[6486]
    sk_idx = 0
    for val in p_sk.kgc:
        if isinstance(val, bytes) and val.startswith(b'4BD5'):
            sk_idx += 1
            fp['skills'][f'S{sk_idx:03d}'] = py_ac_hash16(val, 'STATIC_skills', secret)

    # m12/4111: item/shop template digest buckets (all 2857 string constants + total nkgc)
    p_it = m12.protos[4111]
    it_str_count = 0
    bucket_bufs = [bytearray() for _ in range(16)]
    for i, val in enumerate(p_it.kgc):
        if isinstance(val, bytes):
            it_str_count += 1
            bucket_bufs[i & 15].extend(val)
            bucket_bufs[i & 15].append(0)
    for bi, buf in enumerate(bucket_bufs):
        fp['items'][f'B{bi:02d}'] = py_ac_hash16(bytes(buf), 'STATIC_items', secret)

    coverage = {
        'monsters_4bd5_covered': mob_idx,
        'skills_4bd5_covered': sk_idx,
        'items_nkgc_total': p_it.nkgc,
        'items_strings_covered': it_str_count,
        'items_digest_buckets': len(bucket_bufs),
    }
    return fp, coverage


def lua_serialize_fp_table(fp: dict) -> str:
    """Serialize build-time fingerprint dict into a compact Lua table literal."""
    parts = ['{']
    for dom, mapping in fp.items():
        inner = ','.join(f'{k}="{v}"' for k, v in mapping.items())
        parts.append(f'{dom}={{{inner}}},')
    parts.append('}')
    return ''.join(parts)


def obfuscate_ac_module(ac_src: str, fp: dict, secret: bytes) -> str:
    """Inject build-time fingerprints and wrap ac_module_v355.lua into a rolling-XOR hex payload."""
    fp_lua = lua_serialize_fp_table(fp)
    if ac_src.count(LUA_SECRET_PLACEHOLDER) != 1:
        raise ValueError('Expected one private save-signing key placeholder in the Lua module.')
    injected = ac_src.replace('__GM_BUILD_FP_V355__', fp_lua)
    injected = injected.replace(LUA_SECRET_PLACEHOLDER, secret.decode('ascii'), 1)
    assert '__GM_BUILD_FP_V355__' not in injected
    raw = injected.encode('gbk')

    # Rolling-XOR keystream (pure deterministic, fast to decode in LuaJIT)
    k0 = 0xA7
    k1 = 0x5D
    enc = bytearray(len(raw))
    st = k0
    for i, b in enumerate(raw):
        st = ((st * 33) + k1 + (i & 255)) & 255
        enc[i] = b ^ st
    hex_str = enc.hex().upper()

    # Split hex into 120-char chunks concatenated via table.concat so LuaJIT never hits long-line limits
    chunks = [hex_str[i:i + 120] for i in range(0, len(hex_str), 120)]
    chunk_lua = ','.join(f"'{c}'" for c in chunks)

    # Zero <main> locals added: self-contained IIFE assigned to S.__gm_ac_boot_v355
    loader = (
        " S.__gm_ac_boot_v355=(function()\n"
        "  if type(table)~='table' or type(table.concat)~='function' or type(string)~='table' or type(string.char)~='function' or type(loadstring)~='function' then return false end\n"
        f"  local _p=table.concat({{{chunk_lua}}})\n"
        "  local _out={}\n"
        "  local _st=167\n"
        "  local _idx=0\n"
        "  local _byte=string.byte\n"
        "  local _char=string.char\n"
        "  local _tonum=tonumber\n"
        "  local _sub=string.sub\n"
        "  if type(_char)~='function' or type(loadstring)~='function' then return false end\n"
        "  for i=1,#_p,2 do\n"
        "   _st=((_st*33)+93+(_idx%256))%256\n"
        "   local _v=_tonum(_sub(_p,i,i+1),16) or 0\n"
        "   local _r=0\n"
        "   local _bit=1\n"
        "   local _a=_v\n"
        "   local _b=_st\n"
        "   for _k=1,8 do\n"
        "    local _aa=_a%2\n"
        "    local _bb=_b%2\n"
        "    if _aa~=_bb then _r=_r+_bit end\n"
        "    _a=(_a-_aa)/2\n"
        "    _b=(_b-_bb)/2\n"
        "    _bit=_bit*2\n"
        "   end\n"
        "   _idx=_idx+1\n"
        "   _out[_idx]=_char(_r)\n"
        "  end\n"
        "  local _fn=loadstring(table.concat(_out))\n"
        "  if type(_fn)=='function' then\n"
        "   local _ok1,_init=pcall(_fn)\n"
        "   if _ok1 and type(_init)=='function' then\n"
        "    local _ok2=pcall(_init,S,G_ROOT,get_env_val,get_U,is_laishi,unproxy,now_ms)\n"
        "    return _ok2==true and S.__gm_ac_ready_v355==true\n"
        "   end\n"
        "  end\n"
        "  return false\n"
        " end)()\n"
    )
    return loader


def patch_m14_253_ac(m14):
    """Upgrade m14/253 (Gly独.存档) with external readiness guard, ac_locked checks, and write_ok arg."""
    p = Proto(m14.protos[253].raw, 253)
    assert p.params == 3 and p.frame == 43
    assert OPS[p.bc[0] & 255] == 'UGET'
    assert OPS[p.bc[1] & 255] == 'TGETS' and p.gc((p.bc[1] >> 16) & 255) == b'__gm_wal_try_save_v345'
    assert OPS[p.bc[571] & 255] == 'GGET' and p.gc((p.bc[571] >> 16) & 65535) == '核心'.encode('gbk')
    assert OPS[p.bc[578] & 255] == 'TGETS' and p.gc((p.bc[578] >> 16) & 255) == b'__gm_wal_after_vanilla_save_v345'
    assert OPS[p.bc[581] & 255] == 'MOV'
    assert OPS[p.bc[582] & 255] == 'CALL'

    k_ready = gcid(p, '__gm_ac_ready_v355')
    k_locked = gcid(p, '__gm_ac_locked_v355')
    assert max(k_ready, k_locked) < 256, (k_ready, k_locked)

    # 1. PC 0: external readiness guard + ac_locked check (runs even if runtime failed to load!)
    guard_pc0 = [
        ad('UGET', 3, 0),                # 0: R3 = S
        abc('TGETS', 3, 3, k_ready),     # 1: R3 = S.__gm_ac_ready_v355
        ad('IST', 0, 3),                 # 2: if ready -> jump to check_locked (6)
        0,                               # 3: JMP A=3 -> (0, 6)
        ad('KPRI', 3, 1),                # 4: R3 = false
        ad('RET1', 3, 2),                # 5: refuse save!
        ad('UGET', 3, 0),                # 6: R3 = S
        abc('TGETS', 3, 3, k_locked),    # 7: R3 = S.__gm_ac_locked_v355
        ad('ISF', 0, 3),                 # 8: if not locked -> jump to orig PC 0 (12)
        0,                               # 9: JMP A=3 -> (0, 12)
        ad('KPRI', 3, 1),                # 10: R3 = false
        ad('RET1', 3, 2),                # 11: locked -> refuse save!
        p.bc[0],                         # 12: orig PC 0 (UGET 3, 0)
    ]

    # 2. PC 571: re-check S.__gm_ac_locked_v355 right before 核心.写到文件(R0, R36)
    guard_pc571 = [
        ad('UGET', 38, 0),               # 0: R38 = S
        abc('TGETS', 38, 38, k_locked),  # 1: R38 = S.__gm_ac_locked_v355
        ad('ISF', 0, 38),                # 2: if not locked -> jump to orig PC 571 (6)
        0,                               # 3: JMP A=38 -> (571, 6)
        ad('KPRI', 38, 1),               # 4: R38 = false
        ad('RET1', 38, 2),               # 5: abort vanilla .dat write!
        p.bc[571],                       # 6: orig PC 571 (GGET 38, '核心')
    ]

    # 3. PC 581..582: pass (path, write_ok=R38) to S.__gm_wal_after_vanilla_save_v345
    post_call = [
        ad('MOV', 40, 0),                # arg1 = path
        ad('MOV', 41, 38),               # arg2 = write_ok (R38)
        abc('CALL', 39, 1, 3),           # fn(path, write_ok)
    ]

    patched = splice(
        p,
        {0: guard_pc0, 571: guard_pc571, 581: post_call, 582: []},
        (
            (0, 3, (0, 6), 3),
            (0, 9, (0, 12), 3),
            (571, 3, (571, 6), 38),
        ),
    )
    m14.protos[253] = patched
    return k_ready, k_locked


def patch_m14_99_ac(m14):
    """Upgrade m14/99 (Gly独.结束游戏) to skip exit-save when not ready or ac_locked."""
    p = Proto(m14.protos[99].raw, 99)
    assert p.params == 1 and p.frame == 5
    assert OPS[p.bc[9] & 255] == 'UGET'
    assert OPS[p.bc[10] & 255] == 'TGETS' and p.gc((p.bc[10] >> 16) & 255) == b'__gm_wal_on_exit_v345'
    assert OPS[p.bc[15] & 255] == 'UGET'
    assert OPS[p.bc[16] & 255] == 'TGETS' and p.gc((p.bc[16] >> 16) & 255) == b'__gm_diag_exit_v164'

    k_ready = gcid(p, '__gm_ac_ready_v355')
    k_locked = gcid(p, '__gm_ac_locked_v355')
    assert max(k_ready, k_locked) < 256, (k_ready, k_locked)

    guard_pc9 = [
        ad('UGET', 3, 0),                # 0: R3 = S
        abc('TGETS', 3, 3, k_ready),     # 1: R3 = S.__gm_ac_ready_v355
        ad('ISF', 0, 3),                 # 2: if not ready -> skip exit save (orig PC 15)
        0,                               # 3: JMP A=3 -> (15, 0)
        ad('UGET', 3, 0),                # 4: R3 = S
        abc('TGETS', 3, 3, k_locked),    # 5: R3 = S.__gm_ac_locked_v355
        ad('IST', 0, 3),                 # 6: if locked -> skip exit save (orig PC 15)
        0,                               # 7: JMP A=3 -> (15, 0)
        p.bc[9],                         # 8: orig PC 9 (UGET 3, 0)
    ]

    patched = splice(
        p,
        {9: guard_pc9},
        (
            (9, 3, (15, 0), 3),
            (9, 7, (15, 0), 3),
        ),
    )
    m14.protos[99] = patched
    return k_ready, k_locked


def patch_m14_256_ac(m14):
    """Upgrade m14/256 (Gly独.读档) with external readiness guard at PC 0 & reject_flag abort at PC 1117."""
    p = Proto(m14.protos[256].raw, 256)
    assert p.params == 3 and p.frame == 37
    assert OPS[p.bc[0] & 255] == 'JMP'
    assert OPS[p.bc[1111] & 255] == 'TGETS' and p.gc((p.bc[1111] >> 16) & 255) == b'__gm_wal_try_load_v343'
    assert OPS[p.bc[1117] & 255] == 'CALL'
    assert OPS[p.bc[1118] & 255] == 'ISF'

    k_ready = gcid(p, '__gm_ac_ready_v355')
    assert k_ready < 256, k_ready

    # 1. PC 0: external readiness guard (runs even when runtime failed to load!)
    guard_pc0 = [
        ad('UGET', 32, 0),               # 0: R32 = S
        abc('TGETS', 32, 32, k_ready),   # 1: R32 = S.__gm_ac_ready_v355
        ad('IST', 0, 32),                # 2: if ready -> jump to orig PC 0 (6)
        0,                               # 3: JMP A=32 -> (0, 6)
        ad('KPRI', 32, 1),               # 4: R32 = false
        ad('RET1', 32, 2),               # 5: refuse load without touching files!
        p.bc[0],                         # 6: orig PC 0 (JMP => 1091)
    ]

    # 2. PC 1117: CALL 32, 3, 4 (2 returns: R32=tbl, R33=reject_flag); abort if R33 truthy!
    call_1117 = [
        abc('CALL', 32, 3, 4),           # 0: R32, R33 = __gm_wal_try_load_v343(R0, R5, R2)
        ad('ISF', 0, 33),                # 1: if reject_flag falsy -> jump to orig PC 1118 (5)
        0,                               # 2: JMP A=33 -> (1118, 0)
        ad('KPRI', 32, 1),               # 3: R32 = false
        ad('RET1', 32, 2),               # 4: abort load immediately (no vanilla fallback!)
    ]

    patched = splice(
        p,
        {0: guard_pc0, 1117: call_1117},
        (
            (0, 3, (0, 6), 32),
            (1117, 2, (1118, 0), 33),
        ),
    )
    m14.protos[256] = patched
    return k_ready


def patch_module14_init_781(m14, runtime_src):
    """Replace embedded runtime_v354.lua string constant in 14/781 with runtime_v355.lua."""
    p = Proto(m14.protos[781].raw, 781)
    marker = b'-- Guimeng v1.354 runtime helper'
    hits = []
    for slot, val in enumerate(p.kgc):
        if isinstance(val, bytes) and val.startswith(marker):
            hits.append(p.nkgc - 1 - slot)
    assert len(hits) == 1, f'Expected exactly 1 runtime_v354.lua constant in 14/781, found {hits}'
    set_string(p, hits[0], runtime_src.encode('gbk'))
    m14.protos[781] = Proto(rebuild_proto(p), 781)
    return hits[0]


def build():
    secret = load_build_secret()
    base = (W / 'game_v354.res').read_bytes()
    assert hashlib.sha256(base).hexdigest() == BASE_SHA, 'game_v354.res SHA256 mismatch'

    outer, modules = decode(base, MODULES)

    # 1. Extract build-time static fingerprints from m12
    fp, coverage = extract_build_fingerprints(modules[12], secret)

    # 2. Inject build-time fingerprints into ac_module_v355.lua, obfuscate, and embed in runtime_v355.lua
    ac_src = (W / 'ac_module_v355.lua').read_text(encoding='utf-8')
    assert 'rawset' not in ac_src, 'ac_module_v355.lua must not contain rawset'
    ac_loader_lua = obfuscate_ac_module(ac_src, fp, secret)

    runtime_tpl = (W / 'runtime_v355.lua').read_text(encoding='utf-8')
    assert '-- __GM_AC_PAYLOAD_V355__' in runtime_tpl
    runtime_final = runtime_tpl.replace(' -- __GM_AC_PAYLOAD_V355__', ac_loader_lua, 1)
    assert 'rawset' not in runtime_final, 'runtime_v355.lua must not contain rawset'
    # Verify zero plaintext anti-cheat keywords leaked into embedded runtime
    for forbidden in ('E_HP_FREEZE', 'E_SPEEDHACK_CONFIRMED', 'GMDAT2', 'GMWAL2'):
        assert forbidden not in runtime_final, f'Plaintext AC marker leaked: {forbidden}'

    runtime_gbk = runtime_final.encode('gbk')
    for ch in runtime_final:
        b = ch.encode('gbk')
        assert not (len(b) == 2 and b[1] == 0x5C), f'GBK 0x5C hazard: {ch!r}'

    # Save final obfuscated runtime for automated testing inspection
    (W / 'runtime_v355_built.lua').write_text(runtime_final, encoding='utf-8')

    # 3. Upgrade m14/253, m14/99, m14/256 bytecode hooks & embed runtime in m14/781
    k253 = patch_m14_253_ac(modules[14])
    k99 = patch_m14_99_ac(modules[14])
    k256 = patch_m14_256_ac(modules[14])
    runtime_gc_idx = patch_module14_init_781(modules[14], runtime_final)

    # 4. Sync version strings across modules 12/14/30
    version_updates = 0
    window_title_updates = 0
    for mid, dump in modules.items():
        for p in dump.protos:
            for slot, value in enumerate(p.kgc):
                if not isinstance(value, bytes):
                    continue
                if mid == 14 and p.idx == 781 and (p.nkgc - 1 - slot) == runtime_gc_idx:
                    continue
                updated = value.replace(b'v1.354', b'v1.355')
                if mid == 12 and p.idx in (76, 22232):
                    updated = updated.replace(b'1.354', b'1.355')
                if updated != value:
                    set_string(p, p.nkgc - 1 - slot, updated)
                    version_updates += 1
                    if mid == 12 and p.idx == 76:
                        window_title_updates += 1
        raw = dump.rebuild()
        assert Dump(raw).rebuild() == raw
        packet = bytes.fromhex('0d0f3e03') + struct.pack('<I', len(raw)) + zlib.compress(raw, 9)
        encrypted = rc4(packet, bytes.fromhex('2621215f5f6b6c5fb2e25f495f30'))
        set_string(outer.protos[0], mid, encrypted if mid == 12 else encrypted.hex().upper().encode())

    assert window_title_updates >= 2, f'Expected >=2 window title version updates in m12/76, got {window_title_updates}'

    data = rc4(outer.rebuild(), b'_Npi_dest__cc_&%_23') + base[-10:]
    (W / 'game_v355.res').write_bytes(data)

    report = {
        'version': 'v1.355',
        'base_sha256': BASE_SHA,
        'bytes': len(data),
        'sha256': hashlib.sha256(data).hexdigest(),
        'scope': '来世续缘 only (前尘忆梦 untouched); pure game.res anti-tamper edition',
        'save_format_version': 2,
        'game_patch_version': '1.355',
        'runtime_v355_lua_gbk_bytes': len(runtime_gbk),
        'runtime_gc_index_14_781': runtime_gc_idx,
        'm14_253_ac_consts': list(k253),
        'm14_99_ac_consts': list(k99),
        'm14_256_ac_const': k256,
        'static_fingerprint_coverage': coverage,
        'version_string_updates': version_updates,
        'window_title_updates_m12_76': window_title_updates,
        'changes_v355': {
            'external_readiness_guards': 'm14/253 (save), m14/256 (load), and m14/99 (exit) enforce S.__gm_ac_ready_v355 and S.__gm_ac_locked_v355 at bytecode level before any read/write, even if runtime fails to load',
            'new_save_format_v2_and_wal2': 'Separates save_format_version (2) from game_patch_version (1.355); .dat.ac2 independent manifest + GMWAL2 signed header; rejects old/external/tampered saves cleanly without modifying original files; keeps mismatched WAL for inspection',
            'atomic_recovery_and_stale_job_invalidation': 'Removes MoveFileExA failure fallback to direct .wal overwrite; passes write_ok to post-vanilla-save callback so old WAL is deleted only after verified .dat commit; binds WAL jobs to (role_id, slot, base_commit, token) and checks ac_locked before replace',
            'manual_save_real_status': 'Manual Save button shows success toast only when write is actually committed, never when queued/rejected/failed',
            'eight_anti_tamper_defenses': 'Build-time static fingerprints (264 monsters + 268 skills + item/shop digests), 3-step item op verification + owned-slot UID dedup, affine shadow values, independent-event HP/MP freeze detection, multi-clock + independent rule-conflict speedhack detection, live monster shadow HP guard, slot-invariant deterministic anti-SL PRNG, single-process slot lock',
            'silent_native_exit_and_diag_log': 'Locks session writes, cancels queued tasks, writes 1 rate-limited discrete reason-code line to log/gm_ac.log, and calls boot-cached native os.exit(0) silently',
            'obfuscated_embedding': 'Anti-tamper Lua module encrypted via rolling-XOR + hex payload inside runtime_v355.lua with zero plaintext anti-cheat logic in game_v355.res',
        },
    }
    report_text = json.dumps(report, ensure_ascii=False, indent=2) + '\n'
    (W / 'build_v355.json').write_text(report_text, encoding='utf-8')
    (W.parent / 'docs' / 'reports' / 'build_v355.json').write_text(report_text, encoding='utf-8')
    print(report['sha256'], report['bytes'], 'gc_idx=', runtime_gc_idx,
          'ver_updates=', version_updates, 'win_title=', window_title_updates,
          'coverage=', coverage)


if __name__ == '__main__':
    build()
