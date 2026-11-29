"""Cancel protected .dat writes when the embedded save header cannot be built."""
import hashlib
import json
import struct
import zlib

from ac_build_secret import load_build_secret
from ljdis import OPS
from ljtool import Dump, Proto, rc4
from patch_v139 import W, abc, ad
from patch_v201 import set_string
from patch_v289 import splice
from patch_v355 import extract_build_fingerprints, obfuscate_ac_module
from resource_tools import decode

BASE_SHA = '91d69f4413cf4439d9d7473fad6c3d887243c48d338e1cbab6330ec3df0fd6eb'
MODULES = (12, 14, 30)
WRAP_START = 589
WRITE_START = 599


def guard_dat_write(dump):
    save = Proto(dump.protos[253].raw, 253)
    assert save.params == 3 and save.frame == 43
    assert save.bc[590] == abc('TGETS', 38, 38, 115)
    assert save.gc(115) == b'__gm_dat_wrap_v358'
    assert save.bc[595] == abc('CALL', 38, 2, 3)
    assert save.bc[596] == ad('ISF', 0, 38)
    assert save.bc[598] == ad('MOV', 36, 38)
    assert save.gc((save.bc[600] >> 16) & 255) == '写到文件'.encode('gbk')
    assert save.gc(109) == '存档成功！'.encode('gbk')
    set_string(save, 109, '已生成存档数据'.encode('gbk'))

    # Both a missing wrapper and an unsuccessful wrap return false before the
    # writer and its cleanup callback. A successful wrap continues unchanged.
    return splice(
        save,
        {592: [0], 596: [ad('IST', 0, 38)], 597: [0],
         598: [ad('KPRI', 38, 1), ad('RET1', 38, 2), save.bc[598]]},
        ((592, 0, 598, 38), (597, 0, (598, 2), 38)),
    )


def build_protected_runtime(database, secret: bytes, version: str) -> str:
    runtime = (W / 'runtime_v358.lua').read_text(encoding='utf-8')
    start = runtime.index(' S.__gm_dat_wrap_v358=function(')
    stop = runtime.index('\n S.__gm_dat_unwrap_v358=function(', start)
    runtime = runtime[:start] + (W / 'dat_wrap_v359.lua').read_text(encoding='utf-8') + runtime[stop:]
    runtime = runtime.replace('v1.358 runtime helper', f'v{version} runtime helper', 1)

    ac_source = (W / 'ac_module_v358.lua').read_text(encoding='utf-8')
    assert ac_source.count("local GAME_PATCH_VER='1.358'") == 1
    ac_source = ac_source.replace("local GAME_PATCH_VER='1.358'", f"local GAME_PATCH_VER='{version}'")
    fingerprints, _ = extract_build_fingerprints(database, secret)
    assert runtime.count(' -- __GM_AC_PAYLOAD_V355__') == 1
    runtime = runtime.replace(' -- __GM_AC_PAYLOAD_V355__', obfuscate_ac_module(ac_source, fingerprints, secret))
    assert all(word not in runtime for word in ('rawset', 'GMDAT2', 'GMWAL2'))
    assert all(not (len(raw := char.encode('gbk')) == 2 and raw[1] == 0x5c) for char in runtime)
    return runtime


def build():
    secret = load_build_secret()
    base = (W / 'game_v358.res').read_bytes()
    assert hashlib.sha256(base).hexdigest() == BASE_SHA
    outer, modules = decode(base, MODULES)
    modules[14].protos[253] = guard_dat_write(modules[14])

    runtime = build_protected_runtime(modules[12], secret, '1.359')
    (W / 'runtime_v359_built.lua').write_text(runtime, encoding='utf-8')

    native_init = modules[14].protos[781]
    slot, = (native_init.nkgc - 1 - i for i, value in enumerate(native_init.kgc)
             if isinstance(value, bytes) and value.startswith(b'-- Guimeng v1.358 runtime helper'))
    set_string(native_init, slot, runtime.encode('gbk'))

    for module_id, dump in modules.items():
        for proto in dump.protos:
            for index, value in enumerate(proto.kgc):
                if not isinstance(value, bytes) or (module_id, proto.idx, proto.nkgc - 1 - index) == (14, 781, slot):
                    continue
                updated = value.replace(b'v1.358', b'v1.359')
                if module_id == 12 and proto.idx in (76, 22232):
                    updated = updated.replace(b'1.358', b'1.359')
                if updated != value:
                    set_string(proto, proto.nkgc - 1 - index, updated)
        raw = dump.rebuild()
        assert Dump(raw).rebuild() == raw
        packet = bytes.fromhex('0d0f3e03') + struct.pack('<I', len(raw)) + zlib.compress(raw, 9)
        encrypted = rc4(packet, bytes.fromhex('2621215f5f6b6c5fb2e25f495f30'))
        set_string(outer.protos[0], module_id, encrypted if module_id == 12 else encrypted.hex().upper().encode())

    data = rc4(outer.rebuild(), b'_Npi_dest__cc_&%_23') + base[-10:]
    (W / 'game_v359.res').write_bytes(data)
    report = {
        'version': 'v1.359', 'base_sha256': BASE_SHA, 'bytes': len(data),
        'sha256': hashlib.sha256(data).hexdigest(), 'changed_modules': list(MODULES),
        'save_format_version': 2, 'windows_in_game_tested': False,
    }
    (W.parent / 'docs/reports/build_v359.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(report['sha256'], report['bytes'])


if __name__ == '__main__':
    build()
