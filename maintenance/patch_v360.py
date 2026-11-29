"""Build the v1.360 save-key rotation on the verified v1.359 resource."""
import hashlib
import json
import struct
import zlib

from ac_build_secret import load_rotated_build_secret
from ljtool import Dump, rc4
from patch_v139 import W
from patch_v201 import set_string
from patch_v359 import MODULES, build_protected_runtime
from resource_tools import decode

BASE_SHA = '8484f104c77c598a8d51a70d8c1becf871208de1b75a95bfbfb63f7c34bc28c4'


def rotate_signing_key(base: bytes, secret: bytes, version: str) -> tuple[bytes, str]:
    assert hashlib.sha256(base).hexdigest() == BASE_SHA
    outer, modules = decode(base, MODULES)
    runtime = build_protected_runtime(modules[12], secret, version)
    version_bytes = version.encode('ascii')

    native_init = modules[14].protos[781]
    slot, = (native_init.nkgc - 1 - i for i, value in enumerate(native_init.kgc)
             if isinstance(value, bytes) and value.startswith(b'-- Guimeng v1.359 runtime helper'))
    set_string(native_init, slot, runtime.encode('gbk'))

    for module_id, dump in modules.items():
        for proto in dump.protos:
            for index, value in enumerate(proto.kgc):
                if not isinstance(value, bytes):
                    continue
                updated = value.replace(b'v1.359', b'v' + version_bytes)
                if module_id == 12 and proto.idx in (76, 22232):
                    updated = updated.replace(b'1.359', version_bytes)
                if updated != value:
                    set_string(proto, proto.nkgc - 1 - index, updated)
        raw = dump.rebuild()
        assert Dump(raw).rebuild() == raw
        packet = bytes.fromhex('0d0f3e03') + struct.pack('<I', len(raw)) + zlib.compress(raw, 9)
        encrypted = rc4(packet, bytes.fromhex('2621215f5f6b6c5fb2e25f495f30'))
        set_string(outer.protos[0], module_id, encrypted if module_id == 12 else encrypted.hex().upper().encode())

    return rc4(outer.rebuild(), b'_Npi_dest__cc_&%_23') + base[-10:], runtime


def build():
    secret = load_rotated_build_secret()
    base = (W / 'game_v359.res').read_bytes()
    data, runtime = rotate_signing_key(base, secret, '1.360')
    (W / 'runtime_v360_built.lua').write_text(runtime, encoding='utf-8')
    (W / 'game_v360.res').write_bytes(data)
    report = {
        'version': 'v1.360', 'base_sha256': BASE_SHA, 'bytes': len(data),
        'sha256': hashlib.sha256(data).hexdigest(), 'save_signing_key_rotated': True,
        'old_key_accepted': False, 'save_format_version': 2, 'windows_in_game_tested': False,
    }
    (W.parent / 'docs/reports/build_v360.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(report['sha256'], report['bytes'])


if __name__ == '__main__':
    build()
