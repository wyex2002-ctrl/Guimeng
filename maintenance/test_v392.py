"""Exercise the embedded v1.392 runtime and native affix/status entry points."""
import argparse
import json
from hashlib import sha256
from pathlib import Path
from subprocess import run

from bytecode_relocate import BRANCHES
from ljdis import OPS
from native_test_utils import standalone, trees
from patch_v139 import abc, ad, jump
from patch_v392 import BASE, HERE, OUTPUT
from resource_tools import decode


DEFAULT_RUNTIME = HERE/'native_work/v372-client/lua20_runner.exe'


def main(resource, runtime, version='1.392', changed=(12,14,22,26)):
    raw = resource.read_bytes()
    outer, mods = decode(raw, (12, 14, 22, 26))
    before, _ = decode(BASE.read_bytes(), (12,))
    assert tuple(i for i in range(outer.protos[0].nkgc) if outer.protos[0].gc(i)!=before.protos[0].gc(i)) == changed
    assert raw[-10:]==BASE.read_bytes()[-10:]
    work=HERE/f'native_work/v{version.split(".")[-1]}-validation'
    work.mkdir(parents=True,exist_ok=True)
    modules={mid:trees(dump) for mid,dump in mods.items()}
    for mid,dump in mods.items():
        assert dump.rebuild()==dump.raw
        for p in dump.protos:
            for pc,word in enumerate(p.bc):
                if OPS[word&255] in BRANCHES:
                    assert 0<=pc+1+(word>>16)-32768<p.nbc,(mid,p.idx,pc)
        (work/f'm{mid}.ljbc').write_bytes(dump.raw)
    token=f'-- Guimeng v{version} runtime helper'.encode('ascii')
    runtime_source, = (s for s in mods[14].protos[781].strings() if s.startswith(token))
    (work/'new.lua').write_bytes(runtime_source)
    (work/'new.res').write_bytes(raw)
    p=mods[12].protos[196]
    start, = tuple(pc for pc in range(p.nbc-2) if p.bc[pc:pc+2]==[ad('KSHORT',5,1),ad('ISGT',5,2)])
    actor=mods[14].protos[219]
    actor_start, = [pc for pc,ins in enumerate(actor.bc) if ins==ad('KPRI',3,0)
                    and pc+2<actor.nbc and OPS[actor.bc[pc+2]&255]=='GGET'
                    and actor.gc(actor.bc[pc+2]>>16)=='Ae冻集'.encode('gbk')]
    damage=mods[12].protos[282]
    call_at, = [pc for pc,ins in enumerate(damage.bc) if OPS[ins&255]=='KSTR'
                and damage.gc(ins>>16)==b'calculate']
    continue_at, = [pc for pc in range(call_at+1,call_at+30)
                    if damage.bc[pc]==abc('SUBVV',14,14,19)]
    # Exercise the real relocated native callback at the final defence step.
    damage_edits={0:ad('MOV',20,0),1:ad('MOV',14,1),2:ad('MOV',19,2),
                  3:ad('KSHORT',17,0),4:jump(4,call_at-3,21),
                  continue_at+1:ad('RET1',14,2)}
    for mid,index,name,edits in ((12,196,'affix',{0:jump(0,start,5)}),
                                 (12,143,'affix_config',{0:jump(0,1238,0),1251:ad('RET1',2,2)}),
                                 (22,94,'status',{}), (14,219,'attr_get',{0:ad('MOV',2,0),1:jump(1,actor_start,3)}),
                                 (12,282,'native_damage',damage_edits),
                                 (12,4605,'native_poison',{}), (12,4714,'area_poison',{})):
        (work/(name+'.ljbc')).write_bytes(standalone(mods[mid],modules[mid],index,edits))
    fixture = (HERE/'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')",1)[0]
    fixture = fixture.replace('function() return exits end','function() return exits end,E')
    disk = (HERE/'v379/regression_dual.lua').read_text(encoding='utf-8-sig').split('-- run cases --',1)[0]
    fixture = fixture.replace('local files={}\n','local files={}\n'+disk)
    fixture = fixture.replace('return {QueryPerformanceCounter=handle.QueryPerformanceCounter,\n'
                              '            QueryPerformanceFrequency=handle.QueryPerformanceFrequency}',
                              'return fake_kernel(handle)')
    checks=(HERE/'elements_regression_v392.lua').read_text(encoding='utf-8-sig')
    (work/'verify.lua').write_bytes((fixture+'\n'+checks).encode('gbk'))
    run([str(runtime.resolve()),'verify.lua'],cwd=work,check=True)
    report={'version':f'v{version}','sha256':sha256(raw).hexdigest(),'bytes':len(raw),
            'changed_modules':list(changed),'native_luajit_run':True,'full_windows_game_run':False,
            'scope':'native prototype loading, affix generator and status hooks with controlled engine inputs, element damage, inventory authentication, pickup and A/B persistence'}
    (work/f'validation_v{version.split(".")[-1]}.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--resource',type=Path,default=OUTPUT)
    parser.add_argument('--runtime',type=Path,default=DEFAULT_RUNTIME)
    args=parser.parse_args()
    main(args.resource,args.runtime)
