"""Build the Laishi kill-reputation adjustment on the verified v1.361 resource."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import zlib

from ljtool import Dump, Proto, rc4
from patch_v139 import W, abc, ad
from patch_v201 import set_string
from resource_tools import decode, numbers
from runtime import ensure_runtime

VERSION = 'v1.362'
BASE = W / 'game_v361.res'
BASE_SHA = '5f841ba6dd0e74a4b15a939e72a37187fbe89ec2065cbe1f0b828f31cd9f499d'
RESOURCE = W / 'game_v362.res'
REPORT = W.parent / 'docs/reports/build_v362.json'
MODULES = (12, 22)
VERSION_PROTOS = (76, 22232)
REPUTATION_WORKER = 62


def build_worker(events, runtime):
    worker = events.protos[REPUTATION_WORKER]
    original = Dump((W / 'kill_reputation_v179.ljbc').read_bytes()).protos[2]
    expected = original.bc.copy()
    expected[466] = abc('DIVVN', 20, 4, 6)
    expected[654] = ad('KSHORT', 23, 3)
    expected[694] = ad('KSHORT', 28, 3)
    assert worker.bc == expected and worker.kgc == original.kgc and worker.uv == original.uv
    assert numbers(worker)[0] == numbers(original)[0] + [5]

    source = (W / 'kill_reputation_v179.lua').read_text(encoding='utf-8')
    reward = (W / 'reputation_reward_v362.lua').read_text(encoding='utf-8')
    assert source.count('roll <= 10') == 2
    original_branch = '    if boss then\n      amount = math.ceil(level / 3)'
    assert source.count(original_branch) == 1
    source = source.replace(original_branch, reward + '    elseif boss then\n      amount = math.ceil(level / 5)')
    source = source.replace('roll <= 10', 'roll <= 3')

    compiler = (
        "assert(jit.version:match('^LuaJIT 2%.0%.')); "
        "local chunk = assert(loadstring(io.read('*a'), '@kill_reputation_v362.lua')); "
        'io.write(string.dump(chunk()))'
    )
    compiled = subprocess.run([str(runtime), '-e', compiler], input=source.encode('gbk'),
                              stdout=subprocess.PIPE, check=True).stdout
    prototypes = Dump(compiled).protos
    assert len(prototypes) == 4
    for i in (0, 1, 3):
        before, after = events.protos[60 + i], prototypes[i]
        assert (before.bc, before.uv, before.kgc) == (after.bc, after.uv, after.kgc)
        assert numbers(before)[0] == numbers(after)[0]
    replacement = prototypes[2]
    assert replacement.uv == worker.uv and replacement.params == worker.params
    assert replacement.kgc.count(('child',)) == worker.kgc.count(('child',))
    return Proto(replacement.raw, REPUTATION_WORKER)


def build(runtime):
    base = BASE.read_bytes()
    assert hashlib.sha256(base).hexdigest() == BASE_SHA
    outer, modules = decode(base, MODULES)
    for index in VERSION_PROTOS:
        proto = modules[12].protos[index]
        marker = '烧心版 1.361'.encode('gbk')
        assert marker in proto.strings()
        for slot, value in enumerate(reversed(proto.kgc)):
            if isinstance(value, bytes) and b'1.361' in value:
                set_string(proto, slot, value.replace(b'1.361', b'1.362'))

    events = modules[22]
    events.protos[REPUTATION_WORKER] = build_worker(events, runtime)
    for module_id, module in modules.items():
        raw = module.rebuild()
        assert Dump(raw).rebuild() == raw
        packet = bytes.fromhex('0d0f3e03') + struct.pack('<I', len(raw)) + zlib.compress(raw, 9)
        encrypted = rc4(packet, bytes.fromhex('2621215f5f6b6c5fb2e25f495f30'))
        set_string(outer.protos[0], module_id, encrypted if module_id == 12 else encrypted.hex().upper().encode())

    data = rc4(outer.rebuild(), b'_Npi_dest__cc_&%_23') + base[-10:]
    RESOURCE.write_bytes(data)
    report = {
        'version': VERSION,
        'base_version': 'v1.361',
        'base_sha256': BASE_SHA,
        'bytes': len(data),
        'sha256': hashlib.sha256(data).hexdigest(),
        'changed_prototypes': {'12': list(VERSION_PROTOS), '22': [REPUTATION_WORKER]},
        'ordinary_chance_per_10000': 'min(250, 50 + 2 * monster_level)',
        'ordinary_reward': 1,
        'boss_divisor': 30,
    }
    REPORT.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f"{VERSION} built: {report['sha256']}")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runtime', type=Path)
    args = parser.parse_args()
    build(args.runtime.resolve() if args.runtime else ensure_runtime())
