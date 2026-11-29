"""v1.349 patch:
1. 己方（主角 / 佣兵 / 己方召唤兽含分身）血条上方战斗增益小方块显示:
   - Adds S.__gm_hp_buff_bar_boot_v349 IIFE in runtime_v349.lua wrapping S.Hero.显示血条
     and 类_事件.显示血条 (re-verified in pickup_frame).
   - Strictly whitelists 6 core combat buffs in fixed left-to-right order:
     1) 魔法盾 (#48C4FF), 2) 神圣战甲术 (#FFD440), 3) 幽灵盾 (#B276FF),
     4) 铁布衫 (#FF9238), 5) 破血狂杀 (#F4434A), 6) 凝血离魂 (#FF5CC6).
     System buffs (双倍经验, 玛法名俊, 坐骑状态, 灵体状态, etc.), elixirs (神水),
     and sword-charge buffs (烈火/翔空/莲月) are excluded.
   - Renders cached 7x7 dark-bordered (5x5 solid theme fill) squares with 2px gap,
     left-aligned to the HP bar's left edge and 2px above its top edge, only when the
     actor's HP bar is visible and the actor is Hero, summoned Mercenary, or a friendly
     summon (walking 宠物配置.主人 up to 8 hops plus 分身术).
2. Retains all v1.348..v1.299 features and zero-mutation WAL bytecode hooks (m14/253, 99, 256),
   plus <main> active locals <= 200 and zero rawset.
3. Updates all version strings (modules 12/14/30, m12/76 OS window title bar, and m12/22232
   login UI) from 1.348 to 1.349.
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

BASE_SHA = '7af88399b627ad5d92d5b03aa4689787a09dbfe2588e63539050200632796d85'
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
    """Replace embedded runtime_v348.lua string constant in 14/781 with runtime_v349.lua."""
    p = Proto(m14.protos[781].raw, 781)
    marker = b'-- Guimeng v1.348 runtime helper'
    hits = []
    for slot, val in enumerate(p.kgc):
        if isinstance(val, bytes) and val.startswith(marker):
            hits.append(p.nkgc - 1 - slot)
    assert len(hits) == 1, f'Expected exactly 1 runtime_v348.lua constant in 14/781, found {hits}'
    set_string(p, hits[0], runtime_src.encode('gbk'))
    m14.protos[781] = Proto(rebuild_proto(p), 781)
    return hits[0]


def build():
    base = (W / 'game_v348.res').read_bytes()
    assert hashlib.sha256(base).hexdigest() == BASE_SHA, 'game_v348.res SHA256 mismatch'

    runtime_src = (W / 'runtime_v349.lua').read_text(encoding='utf-8')
    assert 'rawset' not in runtime_src, 'runtime_v349.lua must not contain rawset'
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
                updated = value.replace(b'v1.348', b'v1.349')
                if mid == 12 and p.idx in (76, 22232):
                    updated = updated.replace(b'1.348', b'1.349')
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
    (W / 'game_v349.res').write_bytes(data)

    report = {
        'version': 'v1.349',
        'base_sha256': BASE_SHA,
        'bytes': len(data),
        'sha256': hashlib.sha256(data).hexdigest(),
        'scope': 'runtime friendly HP-bar overhead combat buff squares (6 whitelisted buffs)',
        'runtime_v349_lua_gbk_bytes': len(runtime_gbk),
        'runtime_gc_index_14_781': runtime_gc_idx,
        'version_string_updates': version_updates,
        'window_title_updates_m12_76': window_title_updates,
        'changes_v349': {
            'friendly_hp_bar_buff_squares': 'Adds S.__gm_hp_buff_bar_boot_v349 IIFE in runtime_v349.lua wrapping S.Hero.显示血条 and 类_事件.显示血条 to draw left-aligned 7x7 dark-bordered (5x5 themed fill, 2px gap) colored squares 2px above the HP bar for Hero, Mercenary, and friendly summons (including 分身术)',
            'six_buff_whitelist': 'Strictly whitelists 6 core combat buffs: 魔法盾 (#48C4FF), 神圣战甲术 (#FFD440), 幽灵盾 (#B276FF), 铁布衫 (#FF9238), 破血狂杀 (#F4434A), 凝血离魂 (#FF5CC6); excludes system buffs (双倍经验/玛法名俊/etc.), elixirs (神水), and sword-charge buffs',
            'retains_v348_and_wal': 'Retains v1.348 merc Magic Shield sync/animation, v1.347 boss respawn rules, v1.346 native autosave suppression, v1.345 zero-mutation WAL hooks, N-key [Save], and LuaJIT 2.0 <= 200 active locals',
            'version_window_title_sync': 'Updates all version strings including OS game window title bar (m12/76) and login UI (m12/22232) to 1.349',
        },
    }
    report_text = json.dumps(report, ensure_ascii=False, indent=2) + '\n'
    (W / 'build_v349.json').write_text(report_text, encoding='utf-8')
    (W.parent / 'docs' / 'reports' / 'build_v349.json').write_text(report_text, encoding='utf-8')
    print(report['sha256'], report['bytes'], 'gc_idx=', runtime_gc_idx,
          'ver_updates=', version_updates, 'win_title=', window_title_updates)


if __name__ == '__main__':
    build()
