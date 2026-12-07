"""Compare the actual native hero cast-recovery animation with v1.458."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v201 import unpack_config
from patch_v459 import BASE, BASE_SHA, HERE, HELPER, NEW, OLD, OUTPUT, edit_runtime
from register_gaps_v406 import Flow, captures
from resource_tools import decode
from test_v375 import embedded
from verify_v433 import runtime_and_core


def verify(resource, runtime, report):
    before, outer_old, mods_old, prior = embedded(BASE, OLD.decode())
    data, outer_new, mods, source = embedded(resource, NEW.decode())
    assert sha256(before).hexdigest() == BASE_SHA and data[-10:] == before[-10:]
    assert runtime_and_core(source) == runtime_and_core(edit_runtime(prior))
    assert [i for i in range(outer_old.protos[0].nkgc)
            if outer_old.protos[0].gc(i) != outer_new.protos[0].gc(i)] == [12, 14, 26]
    for mid in (12, 14):
        assert all(a.bc == b.bc and a.frame == b.frame for a, b in
                   zip(mods_old[mid].protos, mods[mid].protos, strict=True))
    old_hero = decode(before, (26,))[1][26]
    native = decode(data, (20, 26))[1]
    hero = native[26]
    assert [a.idx for a, b in zip(old_hero.protos, hero.protos, strict=True)
            if a.raw != b.raw] == [HELPER]
    flow = Flow(hero.protos[HELPER], captures(hero)[HELPER])
    assert not list(flow.gaps(flow.missing())) and not list(flow.gaps(flow.missing(recorder=False)))
    assert not flow.live_jump_repairs(flow.live(), [])
    assert all(0 <= target < len(hero.protos[HELPER].bc) for edges in flow.edges for target, _, _ in edges)
    assert b'local WAL_INTERVAL_MS=3000' in source

    template = mods[12].protos[6486]
    definitions = []
    names = ('火球术', '雷电术', '冰咆哮', '灵魂火符', '治愈术', '普通攻击')
    for name in names:
        key = next(i for i in range(template.nkgc) if template.gc(i) == name.encode('gbk'))
        raw = template.gc(key+2).split(b'*',1)[0]+b'*'
        config = dict(line.split('=', 1) for line in unpack_config(raw).decode('gbk').splitlines() if '=' in line)
        assert config['施法动作'] == '战斗准备' and int(config['起手延迟']) > 0
        fields = ','.join(f'{field}={config[field]!r}' for field in ('施法动作','目标类型'))
        definitions.append(f'[{name!r}]={{{fields},名称={name!r},位移距离={int(config['位移距离'])},连招几率={int(config['连招几率'])},起手延迟={int(config["起手延迟"])},僵直效果={int(config["僵直效果"])}}}')
    fixture = ('return {' + ','.join(definitions) + '}').encode('gbk')
    cases = (HERE/'spell_idle_regression_v459.lua').read_text(encoding='utf-8-sig').encode('gbk')

    results = {}
    with TemporaryDirectory(prefix='guimeng-spell-idle-v459-') as folder:
        work = Path(folder)
        ptrees = trees(hero)
        atrees = trees(native[20])
        methods = {'change': 80, 'motion': 81, 'pak_reset': 83, 'finished': 23, 'state': 25,
                   'helper_new': HELPER, 'combo': 5}
        for name, index in methods.items():
            (work/(name+'.ljbc')).write_bytes(standalone(hero, ptrees, index))
        for name, index in {'anim': 8, 'reverse': 6, 'reset': 21}.items():
            (work/(name+'.ljbc')).write_bytes(standalone(native[20],atrees,index))
        (work/'helper_old.ljbc').write_bytes(standalone(old_hero,trees(old_hero),HELPER))
        (work/'config.lua').write_bytes(fixture)
        for mode in ('normal','hot'):
            (work/'verify.lua').write_bytes((f'local mode={mode!r}\n').encode('ascii')+cases)
            process = run([str(runtime),'verify.lua'],cwd=work,capture_output=True,timeout=40)
            output=(process.stdout+process.stderr).decode('gbk','replace').strip()
            print(output,flush=True)
            assert process.returncode==0 and output.count('PASS ')==3,(mode,process.returncode,output)
            results[mode]=output.splitlines()
    report.write_text(json.dumps({'version':'v1.459','base':'v1.458','bytes':len(data),
                                  'sha256':sha256(data).hexdigest(),'base_sha256':BASE_SHA,
                                  'windows_x86_luajit_2_0':results, 'skills':names[:4],
                                  'changed_hero_prototype':HELPER,'register_gaps':0,
                                  'autosave_interval_ms':3000,'all_passed':True},
                                 ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--runtime',type=Path,required=True)
    parser.add_argument('--resource',type=Path,default=OUTPUT)
    parser.add_argument('--report',type=Path,default=HERE.parent/'docs/reports/validation_v459.json')
    args=parser.parse_args()
    verify(args.resource,args.runtime.resolve(),args.report)
