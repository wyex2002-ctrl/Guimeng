"""Exercise the real sandbox exports, pierce comparison and shared spell tracing."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v139 import OPS, ad, jump
from patch_v477 import BASE, BASE_SHA, HERE, OUTPUT
from register_gaps_v406 import Flow, captures
from resource_tools import decode
from test_v375 import embedded
from verify_v476 import tag


def verify(resource, runtime):
    old, old_outer, previous, old_source = embedded(BASE,'1.476')
    new, outer, modules, source = embedded(resource,'1.477')
    assert sha256(old).hexdigest()==BASE_SHA
    assert [i for i in range(outer.protos[0].nkgc)
            if outer.protos[0].gc(i)!=old_outer.protos[0].gc(i)]==[12,14,22,26,40]
    assert all(before.bc==after.bc for before,after in zip(previous[12].protos,modules[12].protos,strict=True))
    _,native=decode(new,(22,26,40))
    _,old_native=decode(old,(22,26,40))
    for mid, touched in ((22,{44,53}),(26,{29,55}),(40,{20})):
        db=native[mid]
        assert {p.idx for p,q in zip(db.protos,old_native[mid].protos,strict=True) if p.bc!=q.bc}==touched
        mask=captures(db)
        for i in touched:
            flow=Flow(db.protos[i],mask[i])
            assert not list(flow.gaps(flow.missing())) and not list(flow.gaps(flow.missing(recorder=False)))
    boot=(HERE/'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')",1)[0]
    boot=boot.replace('function() return exits end\nend','function() return exits end,E\nend')
    cases=(HERE/'combat_magic_regression_v477.lua').read_text(encoding='utf-8-sig')
    outputs={}
    with TemporaryDirectory(prefix='guimeng-combat-v477-') as tmp:
        work=Path(tmp)
        for label,res,code,system,end in (('old',old,old_source,previous[14],598),
                                          ('new',new,source,modules[14],600)):
            (work/f'{label}.res').write_bytes(res)
            (work/f'{label}.lua').write_bytes(code)
            p=system.protos[421]
            edits={0:jump(0,586,p.frame),end:ad('RET1',12,2)}
            (work/f'{label}_sandbox.ljbc').write_bytes(standalone(system,trees(system),421,edits,p.frame))
        db=modules[12]
        tree=trees(db)
        for name,index,reg,threshold in (('hero',282,11,22),('merc',18046,11,21),('monster',10334,21,22)):
            p=db.protos[index]
            at=tag(p,b'pierce_roll')
            cmp=next(i for i in range(at,at+13) if p.bc[i]==ad('ISGE',reg,threshold))
            branch=cmp+1
            stop=branch+1+(p.bc[branch]>>16)-32768
            edits={0:jump(0,at-3,p.frame),stop:ad('RET1',5 if name=='monster' else 17,2)}
            (work/f'pierce_{name}.ljbc').write_bytes(standalone(db,tree,index,edits,p.frame))
        for name,mid,index,begin,end,ret in (
            ('hero_cast',26,55,620,639,ad('RET0',0,1)),
            ('event_cast',22,53,451,461,ad('RET1',23,2)),
            ('status',40,20,935,943,ad('RET1',7,2)),
            ('inputs',22,44,690,700,ad('RET0',0,1)),
        ):
            p=native[mid].protos[index]
            edits={0:jump(0,begin,p.frame),end:ret}
            (work/f'{name}.ljbc').write_bytes(standalone(native[mid],trees(native[mid]),index,edits,p.frame))
        (work/'Log').mkdir()
        for mode in ('normal','hot'):
            (work/'Log'/'guimeng_combat_latest.txt').unlink(missing_ok=True)
            script=f'local mode={mode!r}\nlocal ok,msg=xpcall(function()\n'+boot+'\n'+cases
            script+='\nend,debug.traceback)\nif not ok then error(msg,0) end\n'
            (work/'verify.lua').write_bytes(script.encode('gbk'))
            result=run([str(runtime.resolve()),'verify.lua'],cwd=work,capture_output=True,timeout=45)
            output=(result.stdout+result.stderr).decode('utf-8','replace').strip()
            print(output)
            assert not result.returncode and 'COMBAT_V477_PASS' in output, (mode,output)
            outputs[mode]=output
    return {'version':'v1.477','base':'v1.476','base_sha256':BASE_SHA,'sha256':sha256(new).hexdigest(),
            'bytes':len(new),'all_passed':True,'runtime_modes':outputs}


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--resource',type=Path,default=OUTPUT)
    parser.add_argument('--runtime',type=Path,required=True)
    parser.add_argument('--report',type=Path)
    args=parser.parse_args()
    result=verify(args.resource,args.runtime)
    if args.report:
        args.report.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
