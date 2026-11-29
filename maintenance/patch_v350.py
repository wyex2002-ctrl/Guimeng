"""v1.350 patch:
1. 修复佣兵魔法盾受击（确实掉血且存活时）播放与主角一致的魔法盾受击动画:
   - Extends S.__gm_merc_shield_boot_v348 in runtime_v350.lua to wrap 类_事件.发生伤害
     (re-verified in pickup_frame): when the current mercenary has an active 魔法盾 and
     actually takes damage while remaining alive (0 < hp_after < hp_before), plays
     播放_绑定('魔法盾_受伤', 0, 0, 1, true, 1, merc_shield_hit_done_v350, merc.id).
   - Registers single reusable frame callback merc_shield_hit_done_v350 in S.shelp: on
     cur_frame == max_frame, if the mercenary is still alive and holds 魔法盾, switches
     smoothly back to 播放_绑定('魔法盾_持续', 0, 0, 0, true, 1, nil, merc.id).
   - Skips on miss/dodge/0-damage/heal/lethal hits, and never touches Hero's
     Ux雌.游戏动画.魔法盾.
2. Retains all v1.349..v1.299 features and zero-mutation WAL bytecode hooks (m14/253, 99, 256),
   plus <main> active locals <= 200 and zero rawset.
3. Updates all version strings (modules 12/14/30, m12/76 OS window title bar, and m12/22232
   login UI) from 1.349 to 1.350.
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

BASE_SHA = '9c3838092d8c7222b3392bb8457e946ac9a912cc42dba7c80d3d683b9e34b7ec'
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
    """Replace embedded runtime_v349.lua string constant in 14/781 with runtime_v350.lua."""
    p = Proto(m14.protos[781].raw, 781)
    marker = b'-- Guimeng v1.349 runtime helper'
    hits = []
    for slot, val in enumerate(p.kgc):
        if isinstance(val, bytes) and val.startswith(marker):
            hits.append(p.nkgc - 1 - slot)
    assert len(hits) == 1, f'Expected exactly 1 runtime_v349.lua constant in 14/781, found {hits}'
    set_string(p, hits[0], runtime_src.encode('gbk'))
    m14.protos[781] = Proto(rebuild_proto(p), 781)
    return hits[0]


def build():
    base = (W / 'game_v349.res').read_bytes()
    assert hashlib.sha256(base).hexdigest() == BASE_SHA, 'game_v349.res SHA256 mismatch'

    runtime_src = (W / 'runtime_v350.lua').read_text(encoding='utf-8')
    assert 'rawset' not in runtime_src, 'runtime_v350.lua must not contain rawset'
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
                updated = value.replace(b'v1.349', b'v1.350')
                if mid == 12 and p.idx in (76, 22232):
                    updated = updated.replace(b'1.349', b'1.350')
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
    (W / 'game_v350.res').write_bytes(data)

    report = {
        'version': 'v1.350',
        'base_sha256': BASE_SHA,
        'bytes': len(data),
        'sha256': hashlib.sha256(data).hexdigest(),
        'scope': 'runtime merc Magic Shield hit animation (魔法盾_受伤 -> 魔法盾_持续)',
        'runtime_v350_lua_gbk_bytes': len(runtime_gbk),
        'runtime_gc_index_14_781': runtime_gc_idx,
        'version_string_updates': version_updates,
        'window_title_updates_m12_76': window_title_updates,
        'changes_v350': {
            'merc_magic_shield_hit_anim': 'Wraps 类_事件.发生伤害 in runtime_v350.lua so when the summoned mercenary holds 魔法盾 and takes actual HP damage while surviving (0 < hp_after < hp_before), plays 魔法盾_受伤 bound to merc.id via 播放_绑定("魔法盾_受伤",0,0,1,true,1,cb,merc.id) and returns to 魔法盾_持续 on cur_frame==max_frame via a single S.shelp-registered callback',
            'retains_v349_and_wal': 'Retains v1.349 friendly HP-bar 6-buff squares, v1.348 merc Magic Shield sync/animation, v1.347 boss respawn rules, v1.346 native autosave suppression, v1.345 zero-mutation WAL hooks, N-key [Save], and LuaJIT 2.0 <= 200 active locals',
            'version_window_title_sync': 'Updates all version strings including OS game window title bar (m12/76) and login UI (m12/22232) to 1.350',
        },
    }
    report_text = json.dumps(report, ensure_ascii=False, indent=2) + '\n'
    (W / 'build_v350.json').write_text(report_text, encoding='utf-8')
    (W.parent / 'docs' / 'reports' / 'build_v350.json').write_text(report_text, encoding='utf-8')
    print(report['sha256'], report['bytes'], 'gc_idx=', runtime_gc_idx,
          'ver_updates=', version_updates, 'win_title=', window_title_updates)


if __name__ == '__main__':
    build()
