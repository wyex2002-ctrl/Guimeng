"""v1.354 patch:
1. 修复元灵合体技能（主灵融合）期间防御及灵体被动属性异常降低的问题:
   - 根因: 元素灵体出战时通过 灵体窗口('加成')（m12/278 PC 1239-1283）给主角挂载
     '灵体状态'（包含 最大防御/最小防御/最大魔防/最小魔防/最大生命/最大法力/破坏/
     自然/灵魂/准确 等全部灵体被动加成）。发动 主灵融合（m12/689）时，游戏仅给主角
     挂载了含 百分伤害 的 '融合状态'，随后调用 灵体窗口('召回') 收回灵体模型，而
     灵体窗口('召回') 内部无条件执行 FXru胃啪.删除状态('灵体状态')（m12/278 PC 1524-1527），
     导致融合期间主角丢失全部灵体防御与被动属性。
   - 修复 (S.__gm_fusion_buff_boot_v354):
     (a) 包裹 Ux雌.窗口相关['灵体窗口']：若在 主灵融合 状态下触发 '召回'，在原逻辑
         收回灵体模型后，立即按 m12/278 同源公式从 Ux雌.聊天即可().技能[10..22] 与
         Ux雌.胚子考虑().灵灵.名称 重建并补回 '灵体状态'。
     (b) pickup_frame 每帧兜底 tick_fusion_buff_v354：融合期间若缺失 '灵体状态' 自动
         补回；融合结束且灵体对象未重新出战时自动清理此前补回的 '灵体状态'，防止脱战泄漏；
         非融合状态下手动召回灵体仍按原版正常移除 '灵体状态'。
2. Retains all v1.353..v1.299 features and zero-mutation WAL bytecode hooks (m14/253, 99, 256),
   plus <main> active locals <= 200 and zero rawset.
3. Updates all version strings (modules 12/14/30, m12/76 OS window title bar, and m12/22232
   login UI) from 1.353 to 1.354.
"""
import hashlib
import json
import struct
import zlib

from ljdis import OPS
from ljtool import Dump, Proto, rc4
from patch_v139 import W, rebuild_proto
from patch_v201 import set_string
from resource_tools import decode

BASE_SHA = '50aaf9a97290b37e508baedb9335302ca7746de4ee04b7c7acfa05eb56d94582'
MODULES = (12, 14, 30)


def verify_wal_bytecode_hooks(m14):
    """Verify m14/253, m14/99, and m14/256 retain v1.345 zero-mutation WAL bytecode hooks intact."""
    p253 = m14.protos[253]
    assert OPS[p253.bc[1] & 255] == 'TGETS' and p253.gc((p253.bc[1] >> 16) & 255) == b'__gm_wal_try_save_v345'
    assert OPS[p253.bc[-7] & 255] == 'TGETS' and p253.gc((p253.bc[-7] >> 16) & 255) == b'__gm_wal_after_vanilla_save_v345'

    p99 = m14.protos[99]
    assert OPS[p99.bc[10] & 255] == 'TGETS' and p99.gc((p99.bc[10] >> 16) & 255) == b'__gm_wal_on_exit_v345'

    p256 = m14.protos[256]
    assert OPS[p256.bc[1045] & 255] == 'GGET' and p256.gc((p256.bc[1045] >> 16) & 65535) == b'type'
    assert OPS[p256.bc[1111] & 255] == 'TGETS' and p256.gc((p256.bc[1111] >> 16) & 255) == b'__gm_wal_try_load_v343'


def patch_module14_init_781(m14, runtime_src):
    """Replace embedded runtime_v353.lua string constant in 14/781 with runtime_v354.lua."""
    p = Proto(m14.protos[781].raw, 781)
    marker = b'-- Guimeng v1.353 runtime helper'
    hits = []
    for slot, val in enumerate(p.kgc):
        if isinstance(val, bytes) and val.startswith(marker):
            hits.append(p.nkgc - 1 - slot)
    assert len(hits) == 1, f'Expected exactly 1 runtime_v353.lua constant in 14/781, found {hits}'
    set_string(p, hits[0], runtime_src.encode('gbk'))
    m14.protos[781] = Proto(rebuild_proto(p), 781)
    return hits[0]


def build():
    base = (W / 'game_v353.res').read_bytes()
    assert hashlib.sha256(base).hexdigest() == BASE_SHA, 'game_v353.res SHA256 mismatch'

    runtime_src = (W / 'runtime_v354.lua').read_text(encoding='utf-8')
    assert 'rawset' not in runtime_src, 'runtime_v354.lua must not contain rawset'
    runtime_gbk = runtime_src.encode('gbk')
    for ch in runtime_src:
        b = ch.encode('gbk')
        assert not (len(b) == 2 and b[1] == 0x5C), f'GBK 0x5C hazard: {ch!r}'

    outer, modules = decode(base, MODULES)

    verify_wal_bytecode_hooks(modules[14])
    runtime_gc_idx = patch_module14_init_781(modules[14], runtime_src)

    version_updates = 0
    window_title_updates = 0
    for mid, dump in modules.items():
        for p in dump.protos:
            for slot, value in enumerate(p.kgc):
                if not isinstance(value, bytes):
                    continue
                if mid == 14 and p.idx == 781 and (p.nkgc - 1 - slot) == runtime_gc_idx:
                    continue
                updated = value.replace(b'v1.353', b'v1.354')
                if mid == 12 and p.idx in (76, 22232):
                    updated = updated.replace(b'1.353', b'1.354')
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
    (W / 'game_v354.res').write_bytes(data)

    report = {
        'version': 'v1.354',
        'base_sha256': BASE_SHA,
        'bytes': len(data),
        'sha256': hashlib.sha256(data).hexdigest(),
        'scope': 'preserve Elemental Spirit passive stat buff (灵体状态: defense/mdef/HP/MP/attack) during 主灵融合 fusion',
        'runtime_v354_lua_gbk_bytes': len(runtime_gbk),
        'runtime_gc_index_14_781': runtime_gc_idx,
        'version_string_updates': version_updates,
        'window_title_updates_m12_76': window_title_updates,
        'changes_v354': {
            'preserve_spirit_buff_during_fusion': 'Wraps Ux雌.窗口相关["灵体窗口"] and adds per-frame tick_fusion_buff_v354 so 主灵融合 despawning 灵体对象 via 灵体窗口("召回") no longer strips 灵体状态 (最大防御/最小防御/最大魔防/最小魔防/最大生命/最大法力/破坏/自然/灵魂/准确) during fusion',
            'clean_fusion_end_cleanup': 'Cleans up fusion-restored 灵体状态 if 主灵融合 ends without re-summoning 灵体对象, while leaving manual non-fusion 召回 behavior unchanged',
            'retains_v353_and_wal': 'Retains all v1.353..v1.299 features, WAL bytecode hooks, and LuaJIT 2.0 <= 200 active locals',
            'version_window_title_sync': 'Updates all version strings including OS game window title bar (m12/76) and login UI (m12/22232) to 1.354',
        },
    }
    report_text = json.dumps(report, ensure_ascii=False, indent=2) + '\n'
    (W / 'build_v354.json').write_text(report_text, encoding='utf-8')
    (W.parent / 'docs' / 'reports' / 'build_v354.json').write_text(report_text, encoding='utf-8')
    print(report['sha256'], report['bytes'], 'gc_idx=', runtime_gc_idx,
          'ver_updates=', version_updates, 'win_title=', window_title_updates)


if __name__ == '__main__':
    build()
