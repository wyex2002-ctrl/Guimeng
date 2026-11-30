"""Verify the profiled WAL round trip and native HMAC compatibility on LuaJIT 2.0."""
import argparse
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from patch_v375 import BASE_PATH, CANDIDATE
from resource_tools import decode


def embedded(resource, version):
    payload = resource.read_bytes()
    outer, modules = decode(payload, (12, 14))
    token = f'-- Guimeng v{version} runtime helper'.encode()
    runtime, = (entry for entry in modules[14].protos[781].kgc
                if isinstance(entry, bytes) and entry.startswith(token))
    return payload, outer, modules, runtime


def run(resource, runtime):
    old, old_outer, old_modules, old_runtime = embedded(BASE_PATH, '1.374')
    new, new_outer, new_modules, new_runtime = embedded(resource, '1.375')
    assert [i for i in range(old_outer.protos[0].nkgc)
            if old_outer.protos[0].gc(i) != new_outer.protos[0].gc(i)] == [12, 14]
    for module, unchanged in ((12, (20, 177, 178, 182, 211, 222, 265, 278)),
                              (14, (99, 253, 256, 421, 460))):
        assert all(old_modules[module].protos[i].raw == new_modules[module].protos[i].raw
                   for i in unchanged)
    regression = Path(__file__).with_name('wal_regression_v375.lua')
    with TemporaryDirectory(prefix='guimeng-wal-v375-') as directory:
        work = Path(directory)
        for name, data in {'old.res': old, 'new.res': new, 'old.lua': old_runtime,
                           'new.lua': new_runtime,
                           'verify.lua': regression.read_text(encoding='utf-8-sig').encode('gbk')}.items():
            (work / name).write_bytes(data)
        subprocess.run([str(runtime), 'verify.lua'], cwd=work, check=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runtime', type=Path, required=True)
    parser.add_argument('--resource', type=Path, default=CANDIDATE)
    args = parser.parse_args()
    run(args.resource, args.runtime.resolve())
