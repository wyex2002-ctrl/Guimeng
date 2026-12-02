"""Exercise the actual panel, damage and kill-reputation entry points."""

from argparse import ArgumentParser
from pathlib import Path
from subprocess import run

from bytecode_relocate import BRANCHES
from ljdis import OPS
from native_test_utils import standalone, trees
from patch_v139 import abc, ad, jump
from patch_v396_test import BASE, HERE, OUTPUT
from resource_tools import decode
from test_v375 import embedded


def verify(resource,runtime):
    work=HERE/'native_work/v396-test'
    work.mkdir(parents=True,exist_ok=True)
    old, before, old_modules, old_source=embedded(BASE,'1.395')
    new, after, modules, source=embedded(resource,'1.396')
    assert [i for i in range(before.protos[0].nkgc) if before.protos[0].gc(i)!=after.protos[0].gc(i)]==[12,14,22]
    _, event_pair=decode(new,(22,))
    _, old_event_pair=decode(old,(22,))
    modules[22]=event_pair[22]
    for mid,indices in ((12,(196,282,10323,10330)),(14,(219,421)),(22,(56,97))):
        prior = old_event_pair[22] if mid==22 else old_modules[mid]
        assert all(modules[mid].protos[i].raw==prior.protos[i].raw for i in indices)
    root={mid:trees(module) for mid,module in modules.items()}
    for module in modules.values():
        assert module.rebuild()==module.raw
        for p in module.protos:
            for pc,word in enumerate(p.bc):
                if OPS[word&255] in BRANCHES:
                    assert 0<=pc+1+(word>>16)-32768<p.nbc,(p.idx,pc)
    for label,data,runtime_lua in (('old',old,old_source),('new',new,source)):
        (work/f'{label}.res').write_bytes(data)
        (work/f'{label}.lua').write_bytes(runtime_lua)
    def emit(mid,idx,name,edits=None):
        (work/f'{name}.ljbc').write_bytes(standalone(modules[mid],root[mid],idx,edits))
    for side,first in (('hero',21349),('merc',20858)):
        for i in range(7):
            emit(12,first+12*i,f'{side}_{i+1}')
    (work/'old_hero.ljbc').write_bytes(standalone(old_modules[12],trees(old_modules[12]),21421))
    p=modules[12].protos[282]
    call,=[pc for pc,ins in enumerate(p.bc) if OPS[ins&255]=='KSTR' and p.gc(ins>>16)==b'calculate']
    settle,=[pc for pc in range(call+1,call+30) if p.bc[pc]==abc('SUBVV',14,14,19)]
    emit(12,282,'native_damage',{0:ad('MOV',20,0),1:ad('MOV',14,1),2:ad('MOV',19,2),3:ad('KSHORT',17,0),
                                 4:jump(4,call-3,21),settle+1:ad('RET1',14,2)})
    for mid,idx,name in ((22,64,'death_new'),(22,3,'spawn'),(12,194,'currency_new'),(14,339,'fx_getter'),
                         (14,13,'public_sys'),(14,460,'public_get')):
        emit(mid,idx,name)
    (work/'death_old.ljbc').write_bytes(standalone(old_event_pair[22],trees(old_event_pair[22]),64))

    fixture=(HERE/'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')",1)[0]
    fixture=fixture.replace('function() return exits end','function() return exits end,E')
    reputation=(HERE/'reputation_regression_v288.lua').read_text(encoding='utf-8').split('-- Exactly 200 ordinary draws',1)[0]
    reputation="local work,mode='.', 'hot'\n"+reputation.split('\n',1)[1]
    checks=(HERE/'test_elements_rates_v396.lua').read_text(encoding='utf-8')
    (work/'checks.lua').write_bytes((fixture+'\n'+reputation+'\n'+checks).encode('gbk'))
    run([str(runtime.resolve()),'checks.lua'],cwd=work,check=True)


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--resource',type=Path,default=OUTPUT)
    parser.add_argument('--runtime',type=Path,required=True)
    args=parser.parse_args()
    verify(args.resource,args.runtime)
