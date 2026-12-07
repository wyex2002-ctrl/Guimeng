"""Compare v1.462 and v1.463 using the two skills seen in the client log."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v139 import ad
from patch_v201 import unpack_config
from patch_v463 import BASE, BASE_SHA, HERE, NEW, OLD, OUTPUT, edit_runtime
from resource_tools import decode
from test_v192 import lua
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
    assert b'local WAL_INTERVAL_MS=3000' in source
    native=decode(data,(20,26,30,36))[1]
    slots=native[36]
    slot_class=standalone(slots,trees(slots),13)
    boot=(HERE/'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')",1)[0]
    boot=boot.replace('function() return exits end\nend','function() return exits end,E\nend')
    fixture=(HERE/'repeat_dual_regression_v461.lua').read_text(encoding='utf-8-sig').split("\nlocal old=fixture('old')",1)[0]
    fixture=fixture.replace('hero.id=1','hero.id=1\n hero.当前状态=0').replace('h=hero,E=E,','h=hero,E=E,S=S,')
    fixture=fixture.replace("'火球术'","'月魂断玉'").replace("'雷电术'","'大火球'")
    checks=(HERE/'repeat_ready_regression_v463.lua').read_text(encoding='utf-8-sig')
    template=modules[12].protos[6486]
    names=('月魂断玉','大火球','灵魂火符','冰咆哮')
    configs={}
    for name in names:
        key=name.encode('gbk')
        i=next(i for i in range(template.nkgc) if template.gc(i)==key)
        configs[key]=unpack_config(template.gc(i+2).split(b'*',1)[0]+b'*')
    files={'old.res':old,'old.lua':prior,'new.res':data,'new.lua':source,
           'skills.lua':skill_fixture(template,names),'config_raw.lua':('return '+lua(configs)).encode('gbk'),
           'slot_class_old.ljbc':slot_class,'slot_class_new.ljbc':slot_class}
    for key,mod,index,edits in [
        ('repeat_head',native[26],3,{4:ad('RET0',0,1)}),('old_control',native[26],88,None),
        ('hero_class',native[26],108,None),('get',modules[14],460,None),
        ('skill_factory',modules[12],4112,None),('rotate',native[30],43,None),
        ('animation',native[20],8,None),('reverse',native[20],6,None),('reset',native[20],21,None),
    ]:
        files[key+'.ljbc']=standalone(mod,trees(mod),index,edits)
    results={}
    with TemporaryDirectory(prefix='guimeng-repeat-ready-v463-') as folder:
        work=Path(folder)
        for name,body in files.items():
            (work/name).write_bytes(body)
        for mode,prefix in (('normal',''),('hot',"require('jit.opt').start('hotloop=1','hotexit=1')\n")):
            (work/'verify.lua').write_bytes('\n'.join((prefix,boot,fixture,checks)).encode('gbk'))
            process=run([str(runtime),'verify.lua'],cwd=work,capture_output=True,timeout=40)
            output=(process.stdout+process.stderr).decode('gbk','replace').strip()
            print(output,flush=True)
            assert process.returncode==0 and output.count('PASS ')==4,(mode,output)
            results[mode]=output.splitlines()
    report.write_text(json.dumps({'version':'v1.463','base':'v1.462','base_sha256':BASE_SHA,
                                  'sha256':sha256(data).hexdigest(),'bytes':len(data),'hold_seconds':0.5,
                                  'windows_x86_luajit_2_0':results,'all_passed':True},
                                 ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--runtime',type=Path,required=True)
    parser.add_argument('--resource',type=Path,default=OUTPUT)
    parser.add_argument('--report',type=Path,default=HERE.parent/'docs/reports/validation_v463.json')
    args=parser.parse_args()
    verify(args.resource,args.runtime.resolve(),args.report)
