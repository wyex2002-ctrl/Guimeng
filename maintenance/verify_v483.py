"""Test the shield and main-character elemental hit with original client callbacks."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v139 import ad, jump
from patch_v483 import BASE, BASE_SHA, HERE, OUTPUT
from resource_tools import decode
from test_v375 import embedded


def verify(candidate, runtime):
    base, old_outer, old_modules, old_source = embedded(BASE, '1.482')
    data, outer, modules, source = embedded(candidate, '1.483')
    assert sha256(base).hexdigest() == BASE_SHA
    assert [i for i in range(outer.protos[0].nkgc)
            if outer.protos[0].gc(i) != old_outer.protos[0].gc(i)] == [12, 14]
    for mid in (12, 14):
        assert all(a.bc == b.bc for a, b in zip(old_modules[mid].protos, modules[mid].protos, strict=True))
    modules.update(decode(data, (26, 40))[1])

    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('function() return exits end\nend', 'function() return exits end,E\nend')
    boot = boot.replace('local S={Hero=', 'local S={script_setting={Ux雌=E.Ux雌},pl_setting={},Hero=')
    cases = (HERE / 'hero_incoming_regression_v483.lua').read_text(encoding='utf-8-sig')
    modes = {}
    with TemporaryDirectory(prefix='guimeng-hero-incoming-v483-') as tmp:
        work = Path(tmp)
        (work / 'Log').mkdir()
        for name, payload, runtime_source in (('old', base, old_source), ('new', data, source)):
            (work / f'{name}.res').write_bytes(payload)
            (work / f'{name}.lua').write_bytes(runtime_source)
        subtrees = {mid: trees(mod) for mid, mod in modules.items()}

        def extract(name, mid, index, edits=None, registers=False):
            mod = modules[mid]
            frame = mod.protos[index].frame if registers else None
            (work / f'{name}.ljbc').write_bytes(standalone(mod, subtrees[mid], index, edits, frame))

        attack_frame = modules[12].protos[10334].frame
        receive_frame = modules[26].protos[20].frame
        periodic_frame = modules[40].protos[5].frame
        extract('incoming', 12, 10334,
                {0: jump(0, 304, attack_frame), 308: jump(308, 451, attack_frame)}, registers=True)
        extract('shield', 12, 4136)
        extract('rules', 12, 143, {0: ad('TNEW', 1, 0), 1: jump(1, 2429, 2), 2444: ad('RET1', 1, 2)})
        extract('event_object', 14, 236)
        extract('hero_public_index', 14, 340)
        extract('receive', 26, 20, {0: jump(0, 204, receive_frame), 247: ad('RET0', 0, 1)})
        extract('periodic', 40, 5, {0: jump(0, 330, periodic_frame), 347: ad('RET0', 0, 1)}, registers=True)
        for mode in ('normal', 'hot'):
            script = f'local mode={mode!r}\nlocal ok,err=xpcall(function()\n' + boot + '\n' + cases
            script += '\nend,debug.traceback)\nif not ok then error(err,0) end\n'
            (work / 'verify.lua').write_bytes(script.encode('gbk'))
            result = run([str(runtime.resolve()), 'verify.lua'], cwd=work, capture_output=True, timeout=40)
            output = (result.stdout.decode('gbk', 'replace') + result.stderr.decode('utf-8', 'replace')).strip()
            print(output)
            assert not result.returncode and 'HERO_INCOMING_V483_PASS' in output, (mode, output)
            modes[mode] = output
    return {'version': 'v1.483', 'base': 'v1.482', 'base_sha256': BASE_SHA, 'sha256': sha256(data).hexdigest(),
            'bytes': len(data), 'all_passed': True, 'runtime_modes': modes}


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--runtime', type=Path, required=True)
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    report = verify(args.resource, args.runtime)
    if args.report:
        args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
