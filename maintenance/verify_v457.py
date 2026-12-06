"""Prove legacy hero XP notices overstate the actual amount, then check the fix."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v139 import ad, jump
from patch_v457 import BASE, BASE_SHA, HERE, NEW, OLD, OUTPUT, edit_runtime
from register_gaps_v406 import Flow, captures
from resource_tools import decode
from test_v375 import embedded
from verify_v433 import runtime_and_core


def verify(resource, runtime, report):
    before, old_outer, old, prior_source=embedded(BASE,OLD.decode())
    data, outer, new, source=embedded(resource,NEW.decode())
    assert sha256(before).hexdigest()==BASE_SHA and data[-10:]==before[-10:]
    assert runtime_and_core(source)==runtime_and_core(edit_runtime(prior_source))
    assert [i for i in range(outer.protos[0].nkgc)
            if outer.protos[0].gc(i)!=old_outer.protos[0].gc(i)]==[12,14,26]
    for payload, modules in ((before,old),(data,new)):
        modules.update(decode(payload,(22,26))[1])
    for mid,indices in ((12,[20,6492]),(14,[]),(22,[]),(26,[59])):
        assert [a.idx for a,b in zip(new[mid].protos,old[mid].protos,strict=True) if a.bc!=b.bc]==indices
        if indices:
            ownership=captures(new[mid])
            for i in indices:
                flow=Flow(new[mid].protos[i],ownership[i])
                assert not list(flow.gaps(flow.missing())) and not list(flow.gaps(flow.missing(recorder=False)))
                assert not flow.live_jump_repairs(flow.live(),[])
    assert b'local WAL_INTERVAL_MS=3000' in source
    files={'old.res':before,'old.lua':prior_source,'new.res':data,'new.lua':source}
    for version,mods,end in (('old',old,635),('new',new,640)):
        ts={m:trees(d) for m,d in mods.items()}
        for name,mid,i in (('xp',12,261),('hero_callback',12,6492),('merc_callback',12,18041),
                           ('public',14,460),('hero_xp',26,59),('merc_xp',22,43),('bar',12,20)):
            edits={0:jump(0,616,1),end:ad('RET0',0,1)} if name=='bar' else None
            files[f'{version}_{name}.ljbc']=standalone(mods[mid],ts[mid],i,edits)
    boot=(HERE/'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')",1)[0]
    boot=boot.replace('function() return exits end\nend','function() return exits end,E\nend')
    setup=(HERE/'autobattle_hud_regression_v456.lua').read_text(encoding='utf-8-sig').split('local function kill(',1)[0]
    setup=setup.replace("boot('new','fallback')","boot(version,'fallback')").replace("loadfile(name..'.ljbc')","loadfile(version..'_'..name..'.ljbc')")
    checks=(HERE/'hero_xp_receipt_regression_v457.lua').read_text(encoding='utf-8-sig')
    script=boot+'\nlocal function check(version)\n'+setup+checks+"\nend\ncheck('old')\ncheck('new')\n"
    results={}
    with TemporaryDirectory(prefix='guimeng-hero-xp-v457-') as folder:
        work=Path(folder)
        for name,body in files.items():
            (work/name).write_bytes(body)
        for mode,prefix in (('normal',''),('hot',"require('jit.opt').start('hotloop=1','hotexit=1')\n")):
            (work/'verify.lua').write_bytes((prefix+script).encode('gbk'))
            process=run([str(runtime),'verify.lua'],cwd=work,capture_output=True,timeout=40)
            output=(process.stdout+process.stderr).decode('gbk','replace').replace('\r','').strip()
            print(output,flush=True)
            assert process.returncode==0 and output.count('PASS ')==2,mode
            results[mode]=output
    report.write_text(json.dumps({'version':'v1.457','base':'v1.456','bytes':len(data),'sha256':sha256(data).hexdigest(),
                                  'base_sha256':BASE_SHA,'all_passed':True,'windows_x86_luajit_2_0':results},
                                 ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--runtime',type=Path,required=True)
    parser.add_argument('--resource',type=Path,default=OUTPUT)
    parser.add_argument('--report',type=Path,default=HERE.parent/'docs/reports/validation_v457.json')
    args=parser.parse_args()
    verify(args.resource,args.runtime.resolve(),args.report)
