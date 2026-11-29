"""v1.353 patch:
1. 修复快捷栏拖拽换位卡出技能无 CD（烈火/莲月/翔空等）漏洞:
   - 根因: 按 TAB 开启自动技能锁定（Ux雌.技能快捷键=0）后，对空快捷栏或普通技能槽触发
     qs_skill_drop(4) 时因未命中 禁止练功 列表，Ux雌.技能快捷键 会绑定到该格子控件对象；
     随后鼠标左键拖拽将 烈火剑法/莲月剑法/翔空剑法 换位至该格子后，m12/20 定时调用
     Ux雌.技能快捷键.使用() → 类_格子_技能格子:释放() → Hero:技能释放(技能名, true)，
     直接绕过 qs_skill_drop(4) 的蓄气与 <技能>CD 状态校验，导致无限无 CD 释放。
   - 三层纵深修复 (S.__gm_nocd_guard_boot_v353):
     (a) 快捷栏格子与每帧校验 sanitize_auto_skill_lock：若 Ux雌.技能快捷键 指向空槽
         或命中 禁止练功（含 烈火剑法/翔空剑法/莲月剑法/半月弯刀/十方斩），立即重置
         Ux雌.技能快捷键=0，防止拖拽换位将锁定槽替换为蓄气/开关技能。
     (b) 拦截 类_格子_技能格子.释放：拒绝直接经由 slot:释放() 释放禁止练功技能（正常
         按键与右键均先走 qs_skill_drop(4) 返回 true 拦截），并即时清理异常自动锁定。
     (c) 兜底校验 Hero:技能释放：禁止在未持有对应蓄气状态（且非 v2.16 自动蓄气就绪）
         时直接以 烈火剑法/翔空剑法/莲月剑法 名称硬调 Hero:技能释放，彻底封堵无 CD 绕过。
2. Retains all v1.352..v1.299 features and zero-mutation WAL bytecode hooks (m14/253, 99, 256),
   plus <main> active locals <= 200 and zero rawset.
3. Updates all version strings (modules 12/14/30, m12/76 OS window title bar, and m12/22232
   login UI) from 1.352 to 1.353.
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

BASE_SHA = 'aaa1e96b2fc104c38b20ed74144a89e7292c5ea6dee1d3d4931fc672cbc67044'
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
    """Replace embedded runtime_v352.lua string constant in 14/781 with runtime_v353.lua."""
    p = Proto(m14.protos[781].raw, 781)
    marker = b'-- Guimeng v1.352 runtime helper'
    hits = []
    for slot, val in enumerate(p.kgc):
        if isinstance(val, bytes) and val.startswith(marker):
            hits.append(p.nkgc - 1 - slot)
    assert len(hits) == 1, f'Expected exactly 1 runtime_v352.lua constant in 14/781, found {hits}'
    set_string(p, hits[0], runtime_src.encode('gbk'))
    m14.protos[781] = Proto(rebuild_proto(p), 781)
    return hits[0]


def build():
    base = (W / 'game_v352.res').read_bytes()
    assert hashlib.sha256(base).hexdigest() == BASE_SHA, 'game_v352.res SHA256 mismatch'

    runtime_src = (W / 'runtime_v353.lua').read_text(encoding='utf-8')
    assert 'rawset' not in runtime_src, 'runtime_v353.lua must not contain rawset'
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
                updated = value.replace(b'v1.352', b'v1.353')
                if mid == 12 and p.idx in (76, 22232):
                    updated = updated.replace(b'1.352', b'1.353')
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
    (W / 'game_v353.res').write_bytes(data)

    report = {
        'version': 'v1.353',
        'base_sha256': BASE_SHA,
        'bytes': len(data),
        'sha256': hashlib.sha256(data).hexdigest(),
        'scope': 'fix hotbar drag-swap + TAB auto-skill no-CD exploit for 烈火剑法/莲月剑法/翔空剑法 and 禁止练功 skills',
        'runtime_v353_lua_gbk_bytes': len(runtime_gbk),
        'runtime_gc_index_14_781': runtime_gc_idx,
        'version_string_updates': version_updates,
        'window_title_updates_m12_76': window_title_updates,
        'changes_v353': {
            'sanitize_auto_skill_lock': 'Resets Ux雌.技能快捷键=0 whenever the locked hotbar slot becomes empty or holds any 禁止练功 skill (烈火剑法/翔空剑法/莲月剑法/半月弯刀/十方斩), triggered on slot drag/update/rebind and every frame',
            'block_slot_release_bypass': 'Wraps 类_格子_技能格子.释放 to refuse direct slot-bypass casting of 禁止练功 skills (normal hotkeys and right-clicks always go through qs_skill_drop(4) charge/CD checks first)',
            'guard_direct_charge_skill_cast': 'Wraps Hero.技能释放 to reject direct uncharged calls for 烈火剑法/翔空剑法/莲月剑法 when neither the charge buff nor v2.16 auto-charge ready state is present',
            'retains_v352_and_wal': 'Retains all v1.352..v1.299 features, WAL bytecode hooks, and LuaJIT 2.0 <= 200 active locals',
            'version_window_title_sync': 'Updates all version strings including OS game window title bar (m12/76) and login UI (m12/22232) to 1.353',
        },
    }
    report_text = json.dumps(report, ensure_ascii=False, indent=2) + '\n'
    (W / 'build_v353.json').write_text(report_text, encoding='utf-8')
    (W.parent / 'docs' / 'reports' / 'build_v353.json').write_text(report_text, encoding='utf-8')
    print(report['sha256'], report['bytes'], 'gc_idx=', runtime_gc_idx,
          'ver_updates=', version_updates, 'win_title=', window_title_updates)


if __name__ == '__main__':
    build()
