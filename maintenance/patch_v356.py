"""v1.356 patch (「来世续缘」纯净防修改版，完全兼容 v1.355 存档 fmt=2):
1. 删除按 N 键打开的系统设置界面中的手动 Save 按钮（保留 3 秒无感快存与正常退出存盘）。
2. 将 11 倍物品掉率还原为原版正常掉率（m12 全部 247 个怪物掉落回调 PC 1174: KSHORT R14, 11 -> 1）。
3. 将 3 倍金币掉率（掉落量）还原为原版正常掉率（m12/14 PC 223: KSHORT R6, 3 -> 1 及
   m22/96 来世续缘 5000 金币合堆逻辑 PC 121: KSHORT R19, 3 -> 1）。
4. 所有技能（含主角与佣兵全技能）消耗魔法值减半、向下取整、至少消耗 1 点魔法（原 0 耗蓝被动/普攻不变）：
   - m14/221 (Gly独.修改技能信息) PC 364 字节码钩子调用 S.__gm_half_mp_sync_v356(name)，
     在刷新风格提示之前完成减半同步，确保实际扣蓝与技能提示面板完全一致。
   - runtime_v356.lua 启动/读档/帧守卫同步 S.游戏技能组全量技能并防二次减半。
5. 重新生成构建时静态指纹，保持 SAVE_FMT_VER=2 与 v1.355 存档无缝兼容，更新全部版本号至 1.356。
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

BASE_SHA = 'e718786c77a28250ba28c2506ae055b04b0f86f6b2c8221204362749638e510b'
MODULES = (12, 14, 22, 30)


def patch_restore_drop_rates_m12_and_m22(m12, m22):
    """Restore 11x item drop rate -> 1x (247 m12 protos) and 3x gold drop -> 1x (m12/14 & m22/96)."""
    # 1. 247 monster drop callbacks: PC 1174 KSHORT R14, 11 -> KSHORT R14, 1
    item_patched = 0
    for p in m12.protos:
        if len(p.bc) > 1174:
            ins = p.bc[1174]
            if OPS[ins & 255] == 'KSHORT' and ((ins >> 8) & 255) == 14 and ((ins >> 16) & 65535) == 11:
                p_edit = Proto(p.raw, p.idx)
                p_edit.bc[1174] = ad('KSHORT', 14, 1)
                m12.protos[p.idx] = Proto(rebuild_proto(p_edit), p.idx)
                item_patched += 1
    assert item_patched == 247, f'Expected 247 monster drop callbacks, patched {item_patched}'

    # 2. m12/14 PC 223: KSHORT R6, 3 -> KSHORT R6, 1
    p14 = Proto(m12.protos[14].raw, 14)
    ins14 = p14.bc[223]
    assert OPS[ins14 & 255] == 'KSHORT' and ((ins14 >> 8) & 255) == 6 and ((ins14 >> 16) & 65535) == 3
    p14.bc[223] = ad('KSHORT', 6, 1)
    m12.protos[14] = Proto(rebuild_proto(p14), 14)

    # 3. m22/96 (monster_drop_filter_v297) PC 121: KSHORT R19, 3 -> KSHORT R19, 1
    p96 = Proto(m22.protos[96].raw, 96)
    ins96 = p96.bc[121]
    assert OPS[ins96 & 255] == 'KSHORT' and ((ins96 >> 8) & 255) == 19 and ((ins96 >> 16) & 65535) == 3
    p96.bc[121] = ad('KSHORT', 19, 1)
    m22.protos[96] = Proto(rebuild_proto(p96), 96)

    return item_patched


def patch_m14_221_half_mp(m14):
    """Hook m14/221 (Gly独.修改技能信息) at PC 364 to call S.__gm_half_mp_sync_v356(R0) before tooltip format."""
    p = Proto(m14.protos[221].raw, 221)
    assert p.params == 2 and p.frame == 10
    assert OPS[p.bc[364] & 255] == 'UGET'
    assert OPS[p.bc[365] & 255] == 'TGETS' and p.gc((p.bc[365] >> 16) & 255) == '游戏技能组'.encode('gbk')

    k_sync = gcid(p, '__gm_half_mp_sync_v356')
    assert k_sync < 256, k_sync

    hook = [
        ad('UGET', 3, 0),                # 0: R3 = S
        abc('TGETS', 3, 3, k_sync),      # 1: R3 = S.__gm_half_mp_sync_v356
        ad('ISF', 0, 3),                 # 2: if falsy -> orig PC 364 (6)
        0,                               # 3: JMP A=3 -> (364, 6)
        ad('MOV', 4, 0),                 # 4: arg1 = skill_name (R0)
        abc('CALL', 3, 1, 2),            # 5: fn(skill_name)
        p.bc[364],                       # 6: orig PC 364 (UGET 3, 0)
    ]

    patched = splice(
        p,
        {364: hook},
        (
            (364, 3, (364, 6), 3),
        ),
    )
    m14.protos[221] = patched
    return k_sync


def patch_module14_init_781(m14, runtime_src):
    """Replace embedded runtime_v355.lua string constant in 14/781 with runtime_v356.lua."""
    p = Proto(m14.protos[781].raw, 781)
    marker = b'-- Guimeng v1.355 runtime helper'
    hits = []
    for slot, val in enumerate(p.kgc):
        if isinstance(val, bytes) and val.startswith(marker):
            hits.append(p.nkgc - 1 - slot)
    assert len(hits) == 1, f'Expected exactly 1 runtime_v355.lua constant in 14/781, found {hits}'
    set_string(p, hits[0], runtime_src.encode('gbk'))
    m14.protos[781] = Proto(rebuild_proto(p), 781)
    return hits[0]


def build():
    secret = load_build_secret()
    base = (W / 'game_v355.res').read_bytes()
    assert hashlib.sha256(base).hexdigest() == BASE_SHA, 'game_v355.res SHA256 mismatch'

    outer, modules = decode(base, MODULES)

    # 1. Restore 11x item drop & 3x gold drop to 1x normal
    item_patched = patch_restore_drop_rates_m12_and_m22(modules[12], modules[22])

    # 2. Hook m14/221 for half-MP sync on skill updates
    k_half_mp = patch_m14_221_half_mp(modules[14])

    # 3. Re-extract build-time static fingerprints & re-obfuscate AC module with patch='1.356', fmt=2
    fp, coverage = extract_build_fingerprints(modules[12], secret)
    ac_src = (W / 'ac_module_v355.lua').read_text(encoding='utf-8')
    assert "local GAME_PATCH_VER='1.355'" in ac_src
    ac_src_356 = ac_src.replace("local GAME_PATCH_VER='1.355'", "local GAME_PATCH_VER='1.356'", 1)
    ac_loader_lua = obfuscate_ac_module(ac_src_356, fp, secret)

    runtime_tpl = (W / 'runtime_v356.lua').read_text(encoding='utf-8')
    assert '-- __GM_AC_PAYLOAD_V355__' in runtime_tpl
    runtime_final = runtime_tpl.replace(' -- __GM_AC_PAYLOAD_V355__', ac_loader_lua, 1)
    assert 'rawset' not in runtime_final
    for forbidden in ('E_HP_FREEZE', 'E_SPEEDHACK_CONFIRMED', 'GMDAT2', 'GMWAL2'):
        assert forbidden not in runtime_final, f'Plaintext AC marker leaked: {forbidden}'

    runtime_gbk = runtime_final.encode('gbk')
    for ch in runtime_final:
        b = ch.encode('gbk')
        assert not (len(b) == 2 and b[1] == 0x5C), f'GBK 0x5C hazard: {ch!r}'

    (W / 'runtime_v356_built.lua').write_text(runtime_final, encoding='utf-8')
    runtime_gc_idx = patch_module14_init_781(modules[14], runtime_final)

    # 4. Sync version strings (1.355 -> 1.356) across modules (12, 14, 22, 30)
    version_updates = 0
    window_title_updates = 0
    for mid, dump in modules.items():
        for p in dump.protos:
            for slot, value in enumerate(p.kgc):
                if not isinstance(value, bytes):
                    continue
                if mid == 14 and p.idx == 781 and (p.nkgc - 1 - slot) == runtime_gc_idx:
                    continue
                updated = value.replace(b'v1.355', b'v1.356')
                if mid == 12 and p.idx in (76, 22232):
                    updated = updated.replace(b'1.355', b'1.356')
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
    (W / 'game_v356.res').write_bytes(data)

    report = {
        'version': 'v1.356',
        'base_sha256': BASE_SHA,
        'bytes': len(data),
        'sha256': hashlib.sha256(data).hexdigest(),
        'scope': '来世续缘 only; removes N-key Save button, restores 1x item & gold drops, halves all Hero+Merc skill MP costs (floor, min 1), keeps fmt=2 save compat with v1.355',
        'save_format_version': 2,
        'game_patch_version': '1.356',
        'runtime_v356_lua_gbk_bytes': len(runtime_gbk),
        'runtime_gc_index_14_781': runtime_gc_idx,
        'item_drop_protos_restored_to_1x': item_patched,
        'gold_drop_sites_restored_to_1x': ['m12/14:PC223', 'm22/96:PC121'],
        'm14_221_half_mp_const': k_half_mp,
        'static_fingerprint_coverage': coverage,
        'version_string_updates': version_updates,
        'window_title_updates_m12_76': window_title_updates,
    }
    report_text = json.dumps(report, ensure_ascii=False, indent=2) + '\n'
    (W / 'build_v356.json').write_text(report_text, encoding='utf-8')
    (W.parent / 'docs' / 'reports' / 'build_v356.json').write_text(report_text, encoding='utf-8')
    print(report['sha256'], report['bytes'], 'item_1x=', item_patched,
          'k_half_mp=', k_half_mp, 'ver_updates=', version_updates, 'win_title=', window_title_updates)


if __name__ == '__main__':
    build()
