"""Replay original and fixed monster equipment drops through game LuaJIT."""

from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from subprocess import run

from bytecode_relocate import BRANCHES
from ljdis import OPS
from native_test_utils import standalone, trees
from patch_v139 import ad, jump
from patch_v395_test import API, BASE, HERE, KEYS, OUTPUT
from resource_tools import decode
from verify_v394_test import action_at


def verify(resource,runtime):
    work = HERE/'native_work/v395-test'
    work.mkdir(parents=True,exist_ok=True)
    data = resource.read_bytes()
    after, mods = decode(data,(12,14))
    before, old = decode(BASE.read_bytes(),(12,14))
    root = before.protos[0]
    assert [i for i in range(root.nkgc) if root.gc(i)!=after.protos[0].gc(i)] == [12,14]
    assert mods[14].protos[421].raw == old[14].protos[421].raw
    scripts = [p for p in mods[12].protos if KEYS.issubset(p.strings())]
    assert len(scripts)==247 and all(len(action_at(p,b'drop'))==1 for p in scripts)
    for module in mods.values():
        assert module.rebuild()==module.raw
        for p in module.protos:
            for pc,word in enumerate(p.bc):
                if OPS[word&255] in BRANCHES:
                    assert 0<=pc+1+(word>>16)-32768<p.nbc,(p.idx,pc)
    for label, database in (('old',old[12]),('new',mods[12])):
        p=database.protos[10323]
        assert p.bc[733:737] == [ad('KSHORT',9,1),ad('LEN',10,8),ad('KSHORT',11,1),p.bc[736]]
        assert OPS[p.bc[1017]&255]=='FORL' and OPS[p.bc[1018]&255]=='UGET'
        # Sandbox the map/UI setup but run the real roll and equipment branch.
        edits={0:ad('MOV',8,0),1:ad('TNEW',4,0),2:jump(2,733,9),1018:ad('RET0',0,1)}
        (work/f'drop_{label}.ljbc').write_bytes(standalone(database,trees(database),p.idx,edits))
    source, = (s for s in mods[14].protos[781].strings() if s.startswith(b'-- Guimeng v1.395 runtime helper'))
    (work/'new.lua').write_bytes(source)
    (work/'new.res').write_bytes(data)
    fixture=(HERE/'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')",1)[0]
    fixture=fixture.replace('function() return exits end','function() return exits end,E')
    cases=(HERE/'scripted_drop_regression_v395.lua').read_text(encoding='utf-8')
    (work/'verify.lua').write_bytes((fixture+'\n'+cases).encode('gbk'))
    run([str(runtime.resolve()),'verify.lua'],cwd=work,check=True)
    print('Passed',len(scripts),'scripted drop hooks. SHA-256',sha256(data).hexdigest())


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--resource',type=Path,default=OUTPUT)
    parser.add_argument('--runtime',type=Path,required=True)
    args=parser.parse_args()
    verify(args.resource,args.runtime)
