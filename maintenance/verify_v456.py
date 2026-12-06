"""Verify the two experience receipts and the auto-battle panel lifecycle."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v456 import BASE, BASE_SHA, HERE, NEW, OLD, OUTPUT, edit_runtime
from resource_tools import decode
from test_v375 import embedded
from verify_v433 import runtime_and_core
from verify_v442 import CASES as HUD_CASES


def verify(resource, runtime, report):
    base, old_outer, old_modules, old_source = embedded(BASE, OLD.decode())
    data, outer, modules, source = embedded(resource, NEW.decode())
    assert sha256(base).hexdigest() == BASE_SHA and data[-10:] == base[-10:]
    assert runtime_and_core(source) == runtime_and_core(edit_runtime(old_source))
    assert [i for i in range(outer.protos[0].nkgc)
            if outer.protos[0].gc(i) != old_outer.protos[0].gc(i)] == [12, 14]
    assert b'local WAL_INTERVAL_MS=3000' in source
    for mid in (12, 14):
        assert all(p.bc == q.bc for p, q in zip(modules[mid].protos, old_modules[mid].protos, strict=True))
    for i in (261, 6492, 18041):
        assert modules[12].protos[i].raw == old_modules[12].protos[i].raw

    modules.update(decode(data, (22, 26))[1])
    subtrees = {mid: trees(d) for mid, d in modules.items()}
    payload = {'new.res': data, 'new.lua': source}
    for name, mid, index in (('xp',12,261), ('hero_callback',12,6492), ('merc_callback',12,18041),
                             ('public',14,460), ('hero_xp',26,59), ('merc_xp',22,43)):
        payload[name+'.ljbc'] = standalone(modules[mid], subtrees[mid], index)
    boot = (HERE/'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')",1)[0]
    boot = boot.replace('function() return exits end\nend', 'function() return exits end,E\nend')
    hud = HUD_CASES.split('-- 1. Single compact button', 1)[0]
    hud = hud.replace("if mode=='hot' then require('jit.opt').start('hotloop=1','hotexit=1') end\n", '')
    hud = hud.replace("local S,role,_,_,_,_,exits,E=boot('new','fallback')",
                      "local S,role,_,clock,_,_,exits,E=boot('new','fallback')")
    hud = hud.replace('local drawn_cols={}', 'local drawn_cols={}\nlocal drawn_x,drawn_y={},{}')
    hud = hud.replace('drawn_cols[#drawn_cols+1]=col', 'drawn_x[#drawn_x+1]=x; drawn_y[#drawn_y+1]=y')
    checks = (HERE/'autobattle_hud_regression_v456.lua').read_text(encoding='utf-8-sig').split('-- HUD cases\n')
    script = boot+'\ndo\n'+checks[0]+'\nend\ndo\n'+hud+checks[1]+'\nend\n'
    results = {}
    with TemporaryDirectory(prefix='guimeng-returns-v456-') as folder:
        work = Path(folder)
        for name, content in payload.items():
            (work/name).write_bytes(content)
        for mode, prelude in (('normal',''), ('hot',"require('jit.opt').start('hotloop=1','hotexit=1')\n")):
            (work/'verify.lua').write_bytes((prelude+script).encode('gbk'))
            result = run([str(runtime),'verify.lua'],cwd=work,capture_output=True,timeout=45)
            output = (result.stdout+result.stderr).decode('gbk','replace').replace('\r','').strip()
            print(output,flush=True)
            assert result.returncode==0 and output.count('PASS ')==3,mode
            results[mode]=output
    report.write_text(json.dumps({
        'version':'v1.456','base':'v1.455','bytes':len(data),'sha256':sha256(data).hexdigest(),
        'all_passed':True,'windows_x86_luajit_2_0':results,'client_retest':False,
    },ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--runtime',type=Path,required=True)
    parser.add_argument('--resource',type=Path,default=OUTPUT)
    parser.add_argument('--report',type=Path,default=HERE.parent/'docs/reports/validation_v456.json')
    args=parser.parse_args()
    verify(args.resource,args.runtime.resolve(),args.report)
