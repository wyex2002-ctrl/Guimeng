"""v1.358 patch (「来世续缘」烧心版·单文件内嵌校验头，零 .ac2 外部侧车文件):
1. 将原本独立生成的 .dat.ac2 侧车校验头直接内嵌到 .dat 文件头部（格式：GMDAT2|2|1.358|...|sig16\\n<原版.dat字节>）：
   - m14/253 (Gly独.存档) PC 589: 在 核心.写到文件(R0, R36) 之前调用 S.__gm_dat_wrap_v358(R0, R36)
     将带签名头部直接拼入 R36，单次写盘落盘，不再生成任何 .ac2 文件。
   - m14/256 (Gly独.读档) PC 20: 在读入 R3 后、原版解析之前调用 R3, R32 = S.__gm_dat_unwrap_v358(R0, R3, R2)
     校验内嵌头部与 24 位 base_md5 并剥离头部还原 R3；校验失败或旧档/外部档直接返回 false 拒载并保留原文件。
   - 兼容迁移：若玩家已有 v1.355～v1.357 产生的旧 .dat + .ac2 组合，读档可平滑兼容，下次正常退出写盘自动升级为单文件内嵌 .dat 并清理旧 .ac2。
   - 游戏内置的「备份存档」/「恢复存档」与手动复制单文件 .dat 现可开箱即用，无需再额外管理侧车文件。
2. 保留 v1.357 全部特性（烧心版 1.358、3 秒自动快存与断电恢复、1 倍物品与金币掉率、全技能耗蓝减半至少 1 点、8 大防线与静默秒退）。
"""
import hashlib
import json
import struct
import zlib

from ac_build_secret import load_build_secret
from ljdis import OPS
from ljtool import Dump, Proto, rc4
from patch_v139 import W, abc, ad, gcid, rebuild_proto
from patch_v201 import set_string
from patch_v289 import splice
from patch_v355 import extract_build_fingerprints, obfuscate_ac_module
from resource_tools import decode

BASE_SHA = 'e3e401062f8fc3fb6e6952de33cb2aafe3c73f4dad199c9fd7f519f1296cbc05'
MODULES = (12, 14, 30)


def patch_m14_253_dat_wrap(m14):
    """Hook m14/253 PC 589 (right before 核心.写到文件) to wrap R36 via S.__gm_dat_wrap_v358(R0, R36)."""
    p = Proto(m14.protos[253].raw, 253)
    assert p.params == 3 and p.frame == 43
    assert OPS[p.bc[589] & 255] == 'GGET' and p.gc((p.bc[589] >> 16) & 65535) == '核心'.encode('gbk')
    assert OPS[p.bc[590] & 255] == 'TGETS' and p.gc((p.bc[590] >> 16) & 255) == '写到文件'.encode('gbk')

    k_wrap = gcid(p, '__gm_dat_wrap_v358')
    assert k_wrap < 256, k_wrap

    hook = [
        ad('UGET', 38, 0),               # 0: R38 = S
        abc('TGETS', 38, 38, k_wrap),    # 1: R38 = S.__gm_dat_wrap_v358
        ad('ISF', 0, 38),                # 2: if falsy -> orig PC 589 (10)
        0,                               # 3: JMP A=38 -> (589, 10)
        ad('MOV', 39, 0),                # 4: arg1 = path (R0)
        ad('MOV', 40, 36),               # 5: arg2 = raw_dat (R36)
        abc('CALL', 38, 2, 3),           # 6: R38 = fn(path, raw_dat)
        ad('ISF', 0, 38),                # 7: if falsy -> orig PC 589 (10)
        0,                               # 8: JMP A=38 -> (589, 10)
        ad('MOV', 36, 38),               # 9: R36 = wrapped_dat
        p.bc[589],                       # 10: orig PC 589 (GGET 38, '核心')
    ]

    patched = splice(
        p,
        {589: hook},
        (
            (589, 3, (589, 10), 38),
            (589, 8, (589, 10), 38),
        ),
    )
    m14.protos[253] = patched
    return k_wrap


def patch_m14_256_dat_unwrap(m14):
    """Hook m14/256 PC 20 (right after R3 ~= nil check) to verify & strip embedded GMDAT2 header."""
    p = Proto(m14.protos[256].raw, 256)
    assert p.params == 3 and p.frame == 37
    assert OPS[p.bc[16] & 255] == 'ISNEP'
    assert OPS[p.bc[20] & 255] == 'KPRI'

    k_unwrap = gcid(p, '__gm_dat_unwrap_v358')
    assert k_unwrap < 256, k_unwrap

    hook = [
        ad('UGET', 32, 0),               # 0: R32 = S
        abc('TGETS', 32, 32, k_unwrap),  # 1: R32 = S.__gm_dat_unwrap_v358
        ad('ISF', 0, 32),                # 2: if falsy -> orig PC 20 (15)
        0,                               # 3: JMP A=32 -> (20, 15)
        ad('MOV', 33, 0),                # 4: arg1 = path (R0)
        ad('MOV', 34, 3),                # 5: arg2 = raw_dat (R3)
        ad('MOV', 35, 2),                # 6: arg3 = is_raw (R2)
        abc('CALL', 32, 3, 4),           # 7: R32, R33 = fn(path, raw_dat, is_raw)
        ad('ISF', 0, 33),                # 8: if reject_flag falsy -> check R32 (12)
        0,                               # 9: JMP A=33 -> (20, 12)
        ad('KPRI', 32, 1),               # 10: R32 = false
        ad('RET1', 32, 2),               # 11: abort load immediately!
        ad('ISF', 0, 32),                # 12: if R32 falsy -> orig PC 20 (15)
        0,                               # 13: JMP A=32 -> (20, 15)
        ad('MOV', 3, 32),                # 14: R3 = unwrapped vanilla dat
        p.bc[20],                        # 15: orig PC 20 (KPRI 4, 0)
    ]

    patched = splice(
        p,
        {20: hook},
        (
            (20, 3, (20, 15), 32),
            (20, 9, (20, 12), 33),
            (20, 13, (20, 15), 32),
        ),
    )
    m14.protos[256] = patched
    return k_unwrap


def patch_module14_init_781(m14, runtime_src):
    """Replace embedded runtime_v357.lua string constant in 14/781 with runtime_v358.lua."""
    p = Proto(m14.protos[781].raw, 781)
    marker = b'-- Guimeng v1.357 runtime helper'
    hits = []
    for slot, val in enumerate(p.kgc):
        if isinstance(val, bytes) and val.startswith(marker):
            hits.append(p.nkgc - 1 - slot)
    assert len(hits) == 1, f'Expected exactly 1 runtime_v357.lua constant in 14/781, found {hits}'
    set_string(p, hits[0], runtime_src.encode('gbk'))
    m14.protos[781] = Proto(rebuild_proto(p), 781)
    return hits[0]


def build():
    secret = load_build_secret()
    base = (W / 'game_v357.res').read_bytes()
    assert hashlib.sha256(base).hexdigest() == BASE_SHA, 'game_v357.res SHA256 mismatch'

    outer, modules = decode(base, MODULES)

    k_wrap = patch_m14_253_dat_wrap(modules[14])
    k_unwrap = patch_m14_256_dat_unwrap(modules[14])

    fp, coverage = extract_build_fingerprints(modules[12], secret)
    ac_src = (W / 'ac_module_v358.lua').read_text(encoding='utf-8')
    assert "local GAME_PATCH_VER='1.358'" in ac_src
    ac_loader_lua = obfuscate_ac_module(ac_src, fp, secret)

    runtime_tpl = (W / 'runtime_v358.lua').read_text(encoding='utf-8')
    assert '-- __GM_AC_PAYLOAD_V355__' in runtime_tpl
    runtime_final = runtime_tpl.replace(' -- __GM_AC_PAYLOAD_V355__', ac_loader_lua, 1)
    assert 'rawset' not in runtime_final
    for forbidden in ('E_HP_FREEZE', 'E_SPEEDHACK_CONFIRMED', 'GMDAT2', 'GMWAL2'):
        assert forbidden not in runtime_final, f'Plaintext AC marker leaked: {forbidden}'

    runtime_gbk = runtime_final.encode('gbk')
    for ch in runtime_final:
        b = ch.encode('gbk')
        assert not (len(b) == 2 and b[1] == 0x5C), f'GBK 0x5C hazard: {ch!r}'

    (W / 'runtime_v358_built.lua').write_text(runtime_final, encoding='utf-8')
    runtime_gc_idx = patch_module14_init_781(modules[14], runtime_final)

    version_updates = 0
    window_title_updates = 0
    for mid, dump in modules.items():
        for p in dump.protos:
            for slot, value in enumerate(p.kgc):
                if not isinstance(value, bytes):
                    continue
                if mid == 14 and p.idx == 781 and (p.nkgc - 1 - slot) == runtime_gc_idx:
                    continue
                updated = value.replace(b'v1.357', b'v1.358')
                if mid == 12 and p.idx in (76, 22232):
                    updated = updated.replace(b'1.357', b'1.358')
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

    assert window_title_updates >= 2, f'Expected >=2 window title updates in m12/76, got {window_title_updates}'

    data = rc4(outer.rebuild(), b'_Npi_dest__cc_&%_23') + base[-10:]
    (W / 'game_v358.res').write_bytes(data)

    report = {
        'version': 'v1.358',
        'base_sha256': BASE_SHA,
        'bytes': len(data),
        'sha256': hashlib.sha256(data).hexdigest(),
        'scope': '来世续缘 only; embeds GMDAT2 verification header directly inside .dat (zero .ac2 sidecar files); migrates v1.355-v1.357 .ac2 saves seamlessly',
        'save_format_version': 2,
        'game_patch_version': '1.358',
        'runtime_v358_lua_gbk_bytes': len(runtime_gbk),
        'runtime_gc_index_14_781': runtime_gc_idx,
        'm14_253_dat_wrap_const': k_wrap,
        'm14_256_dat_unwrap_const': k_unwrap,
        'version_string_updates': version_updates,
        'window_title_updates_m12_76': window_title_updates,
        'static_fingerprint_coverage': coverage,
    }
    report_text = json.dumps(report, ensure_ascii=False, indent=2) + '\n'
    (W / 'build_v358.json').write_text(report_text, encoding='utf-8')
    (W.parent / 'docs' / 'reports' / 'build_v358.json').write_text(report_text, encoding='utf-8')
    print(report['sha256'], report['bytes'], 'k_wrap=', k_wrap, 'k_unwrap=', k_unwrap,
          'ver_updates=', version_updates, 'win_title=', window_title_updates)


if __name__ == '__main__':
    build()
