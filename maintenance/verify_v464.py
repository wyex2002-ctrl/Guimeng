"""Verify both auto-battle modes with the native movement and casting methods."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v139 import ad
from patch_v201 import unpack_config
from patch_v464 import BASE, BASE_SHA, HERE, NEW, OLD, OUTPUT, edit_runtime
from resource_tools import decode
from test_v192 import lua
from test_v375 import embedded
from verify_v433 import runtime_and_core
from verify_v461 import skill_fixture


def prefix(name, cut):
    return (HERE / name).read_text(encoding='utf-8-sig').split(cut, 1)[0]


def verify(resource, runtime, report):
    old, before, old_modules, prior = embedded(BASE, OLD.decode())
    data, after, modules, source = embedded(resource, NEW.decode())
    assert sha256(old).hexdigest() == BASE_SHA and old[-10:] == data[-10:]
    assert runtime_and_core(source) == runtime_and_core(edit_runtime(prior))
    assert [i for i in range(after.protos[0].nkgc) if after.protos[0].gc(i) != before.protos[0].gc(i)] == [12, 14]
    for mid in (12, 14):
        assert all(a.bc == b.bc and a.frame == b.frame for a, b in
                   zip(old_modules[mid].protos, modules[mid].protos, strict=True))
    assert b'local WAL_INTERVAL_MS=3000' in source
    assert '点击切换\\n长按远程单体键半秒，亮绿框即启用\\n'.encode('gbk') in source

    native = decode(data, (20, 26, 30, 36))[1]
    player = native[26]
    slots = native[36]
    boot = prefix('wal_regression_v375.lua', "\nlocal old=boot('old')")
    boot = boot.replace('function() return exits end\nend', 'function() return exits end,E\nend')
    fixture = prefix('repeat_dual_regression_v461.lua', "\nlocal old=fixture('old')")
    fixture = fixture.replace('hero.id=1', 'hero.id=1\n hero.当前状态=0').replace('h=hero,E=E,', 'h=hero,E=E,S=S,')
    fixture = fixture.replace("'火球术'", "'月魂断玉'").replace("'雷电术'", "'大火球'")
    cast = prefix('repeat_ready_regression_v463.lua', "\ndo\n local old=fixture('old')")
    checks = (HERE / 'autobattle_spell_regression_v464.lua').read_text(encoding='utf-8-sig')

    template = modules[12].protos[6486]
    names = ('月魂断玉', '大火球', '灵魂火符', '冰咆哮')
    configs = {}
    for name in names:
        key = name.encode('gbk')
        i = next(i for i in range(template.nkgc) if template.gc(i) == key)
        configs[key] = unpack_config(template.gc(i+2).split(b'*', 1)[0]+b'*')
    files = {'new.res': data, 'new.lua': source, 'skills.lua': skill_fixture(template, names),
             'config_raw.lua': ('return '+lua(configs)).encode('gbk'),
             'slot_class_new.ljbc': standalone(slots, trees(slots), 13)}
    for key, mod, index, edits in [
        ('repeat_head', player, 3, {4: ad('RET0', 0, 1)}), ('old_control', player, 88, None),
        ('hero_class', player, 108, None), ('get', modules[14], 460, None),
        ('skill_factory', modules[12], 4112, None), ('rotate', native[30], 43, None),
        ('animation', native[20], 8, None), ('reverse', native[20], 6, None), ('reset', native[20], 21, None),
        ('movement', player, 25, None),
    ]:
        files[key+'.ljbc'] = standalone(mod, trees(mod), index, edits)

    results = {}
    with TemporaryDirectory(prefix='guimeng-autobattle-v464-') as folder:
        work = Path(folder)
        for name, body in files.items():
            (work / name).write_bytes(body)
        for mode, jit in (('normal', ''), ('hot', "require('jit.opt').start('hotloop=1','hotexit=1')\n")):
            (work / 'verify.lua').write_bytes('\n'.join((jit, boot, fixture, cast, checks)).encode('gbk'))
            process = run([str(runtime), 'verify.lua'], cwd=work, capture_output=True, timeout=40)
            output = '\n'.join(line.strip() for line in
                               process.stdout.decode('gbk', 'backslashreplace').splitlines() if line.strip())
            if process.stderr:
                output += '\n' + process.stderr.decode('utf-8', 'backslashreplace').strip()
            print(output, flush=True)
            assert process.returncode == 0 and output.count('PASS ') == 4, (mode, output)
            results[mode] = output.splitlines()
    report.write_text(json.dumps({'version': 'v1.464', 'base': 'v1.463', 'base_sha256': BASE_SHA,
                                  'sha256': sha256(data).hexdigest(), 'bytes': len(data),
                                  'windows_x86_luajit_2_0': results, 'all_passed': True},
                                 ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--runtime', type=Path, required=True)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--report', type=Path, default=HERE.parent/'docs/reports/validation_v464.json')
    args = parser.parse_args()
    verify(args.resource, args.runtime.resolve(), args.report)
