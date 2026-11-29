"""v1.348 patch:
1. 主角施放魔法盾同步给已出战存活佣兵（含独立护盾动画）:
   - Adds S.__gm_merc_shield_boot_v348 IIFE in runtime_v348.lua:
     * Wraps S.Hero.增加状态 (re-verified in pickup_frame): when Hero casts 魔法盾
       (not during save load), if the current mercenary is summoned, present in
       S.屏幕事件组, and alive (hp > 0), clears any previous merc 魔法盾, binds an
       independent 魔法盾_持续 animation to merc.id via Gly独.创建动画('法师技能')
       + 播放_绑定('魔法盾_持续', 0, 0, 0, true, 1, nil, merc.id), and calls
       merc:增加状态('魔法盾', src_obj, merc_attr) with identical 伤害减免 / 抵抗真伤
       and 持续时间=0 (infinite duration, recast replaces without stacking).
     * If the mercenary is absent or dead when Hero casts 魔法盾, skips without
       auto-reapplying upon later summon/revive (waits for next Hero cast).
     * Wraps 魔法盾 状态消失 callback (and registers it in S.shelp): id==0/nil
       runs original callback for Hero's Ux雌.游戏动画.魔法盾; non-zero id cleans
       up only the mercenary's shield animation without hiding Hero's shield.
     * Lightweight tick in pickup_frame cleans up the mercenary shield animation
       if the mercenary dies, leaves screen/map, is dismissed, or loses 魔法盾.
2. Retains all v1.347..v1.299 features and zero-mutation WAL bytecode hooks (m14/253, 99, 256),
   plus <main> active locals <= 200 and zero rawset.
3. Updates all version strings (modules 12/14/30, m12/76 OS window title bar, and m12/22232
   login UI) from 1.347 to 1.348.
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

BASE_SHA = '851140719965aa1bfc4b2fb7a3ef510659c9fe24ad86ab91927b22ad752ca832'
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
    """Replace embedded runtime_v347.lua string constant in 14/781 with runtime_v348.lua."""
    p = Proto(m14.protos[781].raw, 781)
    marker = b'-- Guimeng v1.347 runtime helper'
    hits = []
    for slot, val in enumerate(p.kgc):
        if isinstance(val, bytes) and val.startswith(marker):
            hits.append(p.nkgc - 1 - slot)
    assert len(hits) == 1, f'Expected exactly 1 runtime_v347.lua constant in 14/781, found {hits}'
    set_string(p, hits[0], runtime_src.encode('gbk'))
    m14.protos[781] = Proto(rebuild_proto(p), 781)
    return hits[0]


def build():
    base = (W / 'game_v347.res').read_bytes()
    assert hashlib.sha256(base).hexdigest() == BASE_SHA, 'game_v347.res SHA256 mismatch'

    runtime_src = (W / 'runtime_v348.lua').read_text(encoding='utf-8')
    assert 'rawset' not in runtime_src, 'runtime_v348.lua must not contain rawset'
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
                updated = value.replace(b'v1.347', b'v1.348')
                if mid == 12 and p.idx in (76, 22232):
                    updated = updated.replace(b'1.347', b'1.348')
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
    (W / 'game_v348.res').write_bytes(data)

    report = {
        'version': 'v1.348',
        'base_sha256': BASE_SHA,
        'bytes': len(data),
        'sha256': hashlib.sha256(data).hexdigest(),
        'scope': 'runtime merc Magic Shield sync + independent shield animation',
        'runtime_v348_lua_gbk_bytes': len(runtime_gbk),
        'runtime_gc_index_14_781': runtime_gc_idx,
        'version_string_updates': version_updates,
        'window_title_updates_m12_76': window_title_updates,
        'changes_v348': {
            'merc_magic_shield_sync': 'Adds S.__gm_merc_shield_boot_v348 IIFE in runtime_v348.lua wrapping S.Hero.增加状态 so casting 魔法盾 also applies an infinite-duration (持续时间=0) 魔法盾 with identical 伤害减免 and 抵抗真伤 to the currently summoned alive mercenary, replacing any previous merc shield on recast; skips when merc is absent or dead',
            'merc_magic_shield_anim_and_isolation': 'Binds an independent 魔法盾_持续 animation to merc.id via Gly独.创建动画("法师技能") + 播放_绑定("魔法盾_持续",0,0,0,true,1,nil,merc.id); wraps 魔法盾 状态消失 callback (registered in S.shelp) so non-zero entity IDs only clean up the merc shield animation without hiding Hero Ux雌.游戏动画.魔法盾; frame tick cleans up anim on merc death/dismiss/map change/buff loss',
            'retains_v347_and_wal': 'Retains all v1.347 boss respawn rules, v1.346 native autosave suppression, v1.345 zero-mutation WAL hooks, N-key [Save], and LuaJIT 2.0 <= 200 active locals',
            'version_window_title_sync': 'Updates all version strings including OS game window title bar (m12/76) and login UI (m12/22232) to 1.348',
        },
    }
    report_text = json.dumps(report, ensure_ascii=False, indent=2) + '\n'
    (W / 'build_v348.json').write_text(report_text, encoding='utf-8')
    (W.parent / 'docs' / 'reports' / 'build_v348.json').write_text(report_text, encoding='utf-8')
    print(report['sha256'], report['bytes'], 'gc_idx=', runtime_gc_idx,
          'ver_updates=', version_updates, 'win_title=', window_title_updates)


if __name__ == '__main__':
    build()
