"""Verify mouse interactions through the current frame hook and real shortcut slots."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v139 import ad
from patch_v462 import BASE, BASE_SHA, HERE, NEW, OLD, OUTPUT, edit_runtime
from resource_tools import decode
from test_v375 import embedded
from verify_v433 import runtime_and_core
from verify_v461 import skill_fixture


def verify(resource,runtime,report):
    old,before,old_modules,prior=embedded(BASE,OLD.decode())
    data,after,modules,source=embedded(resource,NEW.decode())
    assert sha256(old).hexdigest()==BASE_SHA and old[-10:]==data[-10:]
    assert runtime_and_core(source)==runtime_and_core(edit_runtime(prior))
    assert [i for i in range(after.protos[0].nkgc) if after.protos[0].gc(i)!=before.protos[0].gc(i)]==[12,14]
    for mid in (12,14):
        assert all(a.bc==b.bc and a.frame==b.frame for a,b in zip(old_modules[mid].protos,modules[mid].protos,strict=True))
    native=decode(data,(26,36))[1]
    hero,slots=native[26],native[36]
    slot_class=standalone(slots,trees(slots),13)
    boot=(HERE/'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')",1)[0]
    boot=boot.replace('function() return exits end\nend','function() return exits end,E\nend')
    fixture=(HERE/'repeat_dual_regression_v461.lua').read_text(encoding='utf-8-sig').split("\nlocal old=fixture('old')",1)[0]
    checks=(HERE/'repeat_mouse_regression_v462.lua').read_text(encoding='utf-8-sig')
    files={'old.res':old,'old.lua':prior,'new.res':data,'new.lua':source,
           'skills.lua':skill_fixture(modules[12].protos[6486]),
           'slot_class_old.ljbc':slot_class,'slot_class_new.ljbc':slot_class,
           'repeat_head.ljbc':standalone(hero,trees(hero),3,{4:ad('RET0',0,1)}),
           'old_control.ljbc':standalone(hero,trees(hero),88),
           'get.ljbc':standalone(modules[14],trees(modules[14]),460)}
    results={}
    with TemporaryDirectory(prefix='guimeng-repeat-mouse-v462-') as folder:
        work=Path(folder)
        for name,body in files.items():
            (work/name).write_bytes(body)
        for mode,prefix in (('normal',''),('hot',"require('jit.opt').start('hotloop=1','hotexit=1')\n")):
            script='\n'.join((prefix,boot,fixture,checks))
            (work/'verify.lua').write_bytes(script.encode('gbk'))
            process=run([str(runtime),'verify.lua'],cwd=work,capture_output=True,timeout=40)
            output=(process.stdout+process.stderr).decode('gbk','replace').strip()
            print(output,flush=True)
            assert process.returncode==0 and output.startswith('PASS '),(mode,output)
            results[mode]=output
    report.write_text(json.dumps({'version':'v1.462','base':'v1.461','base_sha256':BASE_SHA,
                                  'sha256':sha256(data).hexdigest(),'bytes':len(data),
                                  'windows_x86_luajit_2_0':results,'all_passed':True},
                                 ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--runtime',type=Path,required=True)
    parser.add_argument('--resource',type=Path,default=OUTPUT)
    parser.add_argument('--report',type=Path,default=HERE.parent/'docs/reports/validation_v462.json')
    args=parser.parse_args()
    verify(args.resource,args.runtime.resolve(),args.report)
