"""v1.357 patch (「来世续缘」烧心版·纯净防修改版，兼容 v1.355/v1.356 存档 fmt=2):
1. 将游戏窗口标题栏与登录界面中的「不烧心版」全部改为「烧心版」（m12/76 & m12/22232）。
2. 修复 v1.355/v1.356 实机每 3 秒自动快存未触发落盘的三处根因：
   - 根因 1：新建角色首次自动存档前 ac.session.role_id/base_commit 为 nil，导致 is_job_still_valid
     误判任务过期并取消 WAL 写盘；现于 prepare_save_snapshot 首次存档时自动绑定会话。
   - 根因 2：wal_step_job 调用 build_wal2_header 与 wal_try_load 调用 verify_wal2_header 时
     参数签名不匹配，导致 GMWAL2 头部构造失败；现已完全对齐 (hdr_table, payload_sig) 与
     (hdr, exp_role, exp_commit, dat_seq, payload_sig) 并补齐换行符。
   - 根因 3：原版新掉/新手/商店购买的未封签物品在首次 3 秒快存时被误判 E_ITEM_SIG_MISSING；
     现改为对未带签名的合法原版新物品先校验数值边界并首次封签，对已签名物品继续严格验签与 UID 去重。
3. 重新生成构建时静态指纹并混淆封装 ac_module_v357.lua，保持 SAVE_FMT_VER=2 与 v1.355/v1.356 存档兼容，
   更新全部版本号至 1.357。
"""
import hashlib
import json
import struct
import zlib

from ac_build_secret import load_build_secret
from ljtool import Dump, Proto, rc4
from patch_v139 import W, rebuild_proto
from patch_v201 import set_string
from patch_v355 import extract_build_fingerprints, obfuscate_ac_module
from resource_tools import decode

BASE_SHA = '3d1cfa4fbf2470a14d2b16b41c9e4493c76c335d4168f028edab5adf61936449'
MODULES = (12, 14, 30)


def patch_module14_init_781(m14, runtime_src):
    """Replace embedded runtime_v356.lua string constant in 14/781 with runtime_v357.lua."""
    p = Proto(m14.protos[781].raw, 781)
    marker = b'-- Guimeng v1.356 runtime helper'
    hits = []
    for slot, val in enumerate(p.kgc):
        if isinstance(val, bytes) and val.startswith(marker):
            hits.append(p.nkgc - 1 - slot)
    assert len(hits) == 1, f'Expected exactly 1 runtime_v356.lua constant in 14/781, found {hits}'
    set_string(p, hits[0], runtime_src.encode('gbk'))
    m14.protos[781] = Proto(rebuild_proto(p), 781)
    return hits[0]


def build():
    secret = load_build_secret()
    base = (W / 'game_v356.res').read_bytes()
    assert hashlib.sha256(base).hexdigest() == BASE_SHA, 'game_v356.res SHA256 mismatch'

    outer, modules = decode(base, MODULES)

    # 1. Re-extract build-time static fingerprints & obfuscate ac_module_v357.lua
    fp, coverage = extract_build_fingerprints(modules[12], secret)
    ac_src = (W / 'ac_module_v357.lua').read_text(encoding='utf-8')
    assert "local GAME_PATCH_VER='1.357'" in ac_src
    ac_loader_lua = obfuscate_ac_module(ac_src, fp, secret)

    runtime_tpl = (W / 'runtime_v357.lua').read_text(encoding='utf-8')
    assert '-- __GM_AC_PAYLOAD_V355__' in runtime_tpl
    runtime_final = runtime_tpl.replace(' -- __GM_AC_PAYLOAD_V355__', ac_loader_lua, 1)
    assert 'rawset' not in runtime_final
    for forbidden in ('E_HP_FREEZE', 'E_SPEEDHACK_CONFIRMED', 'GMDAT2', 'GMWAL2'):
        assert forbidden not in runtime_final, f'Plaintext AC marker leaked: {forbidden}'

    runtime_gbk = runtime_final.encode('gbk')
    for ch in runtime_final:
        b = ch.encode('gbk')
        assert not (len(b) == 2 and b[1] == 0x5C), f'GBK 0x5C hazard: {ch!r}'

    (W / 'runtime_v357_built.lua').write_text(runtime_final, encoding='utf-8')
    runtime_gc_idx = patch_module14_init_781(modules[14], runtime_final)

    # 2. Rename 不烧心版 -> 烧心版 and sync version strings (1.356 -> 1.357)
    old_brand = '不烧心版'.encode('gbk')
    new_brand = '烧心版'.encode('gbk')
    brand_updates = 0
    version_updates = 0
    window_title_updates = 0

    for mid, dump in modules.items():
        for p in dump.protos:
            for slot, value in enumerate(p.kgc):
                if not isinstance(value, bytes):
                    continue
                if mid == 14 and p.idx == 781 and (p.nkgc - 1 - slot) == runtime_gc_idx:
                    continue
                updated = value.replace(b'v1.356', b'v1.357')
                if mid == 12 and p.idx in (76, 22232):
                    updated = updated.replace(b'1.356', b'1.357')
                if old_brand in updated:
                    updated = updated.replace(old_brand, new_brand)
                    brand_updates += 1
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

    assert brand_updates == 3, f'Expected 3 不烧心版 -> 烧心版 updates, got {brand_updates}'
    assert window_title_updates >= 2, f'Expected >=2 window title updates in m12/76, got {window_title_updates}'

    data = rc4(outer.rebuild(), b'_Npi_dest__cc_&%_23') + base[-10:]
    (W / 'game_v357.res').write_bytes(data)

    report = {
        'version': 'v1.357',
        'base_sha256': BASE_SHA,
        'bytes': len(data),
        'sha256': hashlib.sha256(data).hexdigest(),
        'scope': '来世续缘 only; rename 不烧心版 -> 烧心版; fix 3-second WAL auto-save (session auto-bind, GMWAL2 header arg alignment, unsigned vanilla item first-seal)',
        'save_format_version': 2,
        'game_patch_version': '1.357',
        'runtime_v357_lua_gbk_bytes': len(runtime_gbk),
        'runtime_gc_index_14_781': runtime_gc_idx,
        'brand_updates_shaoxin': brand_updates,
        'version_string_updates': version_updates,
        'window_title_updates_m12_76': window_title_updates,
        'static_fingerprint_coverage': coverage,
    }
    report_text = json.dumps(report, ensure_ascii=False, indent=2) + '\n'
    (W / 'build_v357.json').write_text(report_text, encoding='utf-8')
    (W.parent / 'docs' / 'reports' / 'build_v357.json').write_text(report_text, encoding='utf-8')
    print(report['sha256'], report['bytes'], 'brand=', brand_updates,
          'ver_updates=', version_updates, 'win_title=', window_title_updates)


if __name__ == '__main__':
    build()
