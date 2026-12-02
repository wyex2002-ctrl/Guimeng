"""Exercise the test button, both kill XP paths and native loot on game LuaJIT."""

from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from subprocess import run

from bytecode_relocate import BRANCHES
from ljdis import OPS
from native_test_utils import standalone, trees
from patch_v139 import abc, ad, jump
from patch_v394_test import API, BASE, HERE, OUTPUT
from resource_tools import decode
from test_v392 import main as verify_existing


def action_at(proto,kind):
    return [pc for pc,word in enumerate(proto.bc) if OPS[word&255]=='KSTR' and proto.gc(word>>16)==kind]


def verify(resource,runtime):
    work=HERE/'native_work/v394-test'
    work.mkdir(parents=True,exist_ok=True)
    data=resource.read_bytes()
    after,modules=decode(data,(12,14,22))
    before,_=decode(BASE.read_bytes(),())
    assert [i for i in range(before.protos[0].nkgc) if before.protos[0].gc(i)!=after.protos[0].gc(i)]==[12,14,22]
    assert data[-10:]==BASE.read_bytes()[-10:]
    structure={mid:trees(module) for mid,module in modules.items()}
    for mid,module in modules.items():
        assert module.rebuild()==module.raw
        for p in module.protos:
            for pc,word in enumerate(p.bc):
                if OPS[word&255] in BRANCHES:
                    assert 0<=pc+1+(word>>16)-32768<p.nbc,(mid,p.idx,pc)
        (work/f'module_{mid}.ljbc').write_bytes(module.raw)
    (source,)=tuple(s for s in modules[14].protos[781].strings() if s.startswith(b'-- Guimeng v1.394 runtime helper'))
    assert API.encode() in modules[14].protos[421].strings()
    assert '烧心版 1.394 测试'.encode('gbk') in modules[12].protos[76].strings()
    (work/'new.lua').write_bytes(source)
    (work/'new.res').write_bytes(data)

    def save(mid,index,label,edits):
        (work/(label+'.ljbc')).write_bytes(standalone(modules[mid],structure[mid],index,edits))

    p=modules[22].protos[97]
    assert len(action_at(p,b'drop'))==2
    corpse,= (pc for pc,word in enumerate(p.bc) if OPS[word&255]=='GGET'
              and p.gc(word>>16)==b'__gm_corpse_drop_v301')
    assert OPS[p.bc[corpse-3]&255]=='FNEW'
    save(22,97,'drop',{corpse-3:ad('RET1',2,2)})

    p=modules[12].protos[196]
    start,=action_at(p,b'quality')
    compare,=(pc for pc in range(start,start+20) if p.bc[pc]==ad('ISGT',2,6))
    fail=compare+2+(p.bc[compare+1]>>16)-32768
    save(12,196,'quality',{0:ad('MOV',2,0),1:jump(1,start-3,3),
                          compare+2:ad('RET1',2,2),fail:ad('RET0',0,1)})

    for mid,index,label,register,next_native in ((22,56,'native_exp',17,ad('KSHORT',18,1)),
                                                   (12,10330,'script_exp',11,ad('MOV',12,6))):
        p=modules[mid].protos[index]
        start,=action_at(p,b'exp')
        tail,=(pc for pc in range(start,start+13) if p.bc[pc]==next_native)
        save(mid,index,label,{0:ad('MOV',register,0),1:jump(1,start-3,register+1),tail:ad('RET1',register,2)})
    assert sum(bool(action_at(p,b'exp')) for p in modules[12].protos)==247

    setup=(HERE/'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')",1)[0]
    setup=setup.replace('function() return exits end','function() return exits end,E')
    regression=(HERE/'test_rates_regression_v394.lua').read_text(encoding='utf-8')
    (work/'rates.lua').write_bytes((setup+'\n'+regression).encode('gbk'))
    run([str(runtime.resolve()),'rates.lua'],cwd=work,check=True)
    verify_existing(resource,runtime,'1.394',(12,14,22,26,76))
    print('Test resource SHA-256',sha256(data).hexdigest())


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--resource',type=Path,default=OUTPUT)
    parser.add_argument('--runtime',type=Path,required=True)
    args=parser.parse_args()
    verify(args.resource,args.runtime)
