"""Exercise two repeat hotkeys through the actual frame hook and native slot registration."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v139 import ad
from patch_v201 import unpack_config
from patch_v461 import BASE, BASE_SHA, BORDER, HERE, NEW, OLD, OUTPUT, edit_runtime
from register_gaps_v406 import Flow, captures
from resource_tools import decode
from test_v375 import embedded
from verify_v433 import runtime_and_core


def skill_fixture(template, names=('火球术','雷电术','灵魂火符','冰咆哮')):
    definitions=[]
    for name in names:
        index=next(i for i in range(template.nkgc) if template.gc(i)==name.encode('gbk'))
        body=unpack_config(template.gc(index+2).split(b'*',1)[0]+b'*').decode('gbk')
        cfg=dict(line.split('=',1) for line in body.splitlines() if '=' in line)
        numeric=('施法距离','穿透模式','发射数量')
        text=('目标类型','施放位置')
        fields=[f'{key}={int(cfg[key])}' for key in numeric]+[f'{key}={cfg[key]!r}' for key in text]
        area=cfg['作用范围']
        rows=['{'+','.join('{}' for _ in direction.split('|') if _)+'}'
              for direction in area.split('&')] if area else ['{}']*8
        assert len(rows)==8
        fields.append('作用范围={'+','.join(rows)+'}')
        definitions.append(f'[{name!r}]={{'+','.join(fields)+'}')
    return ('return {'+','.join(definitions)+'}').encode('gbk')


def verify(resource,runtime,report):
    before,bouter,bmods,bsource=embedded(BASE,OLD.decode())
    data,outer,mods,source=embedded(resource,NEW.decode())
    assert sha256(before).hexdigest()==BASE_SHA and data[-10:]==before[-10:]
    assert runtime_and_core(source)==runtime_and_core(edit_runtime(bsource))
    assert [i for i in range(outer.protos[0].nkgc) if outer.protos[0].gc(i)!=bouter.protos[0].gc(i)]==[12,14,36]
    for mid in (12,14):
        assert all(a.bc==b.bc and a.frame==b.frame for a,b in zip(bmods[mid].protos,mods[mid].protos,strict=True))
    new=decode(data,(26,36))[1]
    old_slots=decode(before,(36,))[1][36]
    new_slots=new[36]
    assert [a.idx for a,b in zip(old_slots.protos,new_slots.protos,strict=True) if a.raw!=b.raw]==[BORDER]
    flow=Flow(new_slots.protos[BORDER],captures(new_slots)[BORDER])
    assert not list(flow.gaps(flow.missing())) and not list(flow.gaps(flow.missing(recorder=False)))
    assert not flow.live_jump_repairs(flow.live(),[])
    assert b'local WAL_INTERVAL_MS=3000' in source

    fixture=skill_fixture(mods[12].protos[6486])
    hero=new[26]
    boot=(HERE/'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')",1)[0]
    boot=boot.replace('function() return exits end\nend','function() return exits end,E\nend')
    case=(HERE/'repeat_dual_regression_v461.lua').read_text(encoding='utf-8-sig')
    payload={'old.res':before,'new.res':data,'old.lua':bsource,'new.lua':source,'skills.lua':fixture}
    for name,d,index,edits in (
        ('slot_class_old',old_slots,13,None),('slot_class_new',new_slots,13,None),
        ('repeat_head',hero,3,{4:ad('RET0',0,1)}),('old_control',hero,88,None),
        ('get',mods[14],460,None),
    ):
        payload[name+'.ljbc']=standalone(d,trees(d),index,edits)
    results={}
    with TemporaryDirectory(prefix='guimeng-repeat-v461-') as folder:
        work=Path(folder)
        for name,content in payload.items():
            (work/name).write_bytes(content)
        for mode,prefix in (('normal',''),('hot',"require('jit.opt').start('hotloop=1','hotexit=1')\n")):
            (work/'verify.lua').write_bytes((prefix+boot+'\n'+case).encode('gbk'))
            p=run([str(runtime),'verify.lua'],cwd=work,capture_output=True,timeout=40)
            output=(p.stdout+p.stderr).decode('gbk','replace').strip()
            print(output,flush=True)
            assert p.returncode==0 and output.count('PASS ')==5,(mode,output)
            results[mode]=output.splitlines()
    report.write_text(json.dumps({'version':'v1.461','base':'v1.460','base_sha256':BASE_SHA,
                                  'sha256':sha256(data).hexdigest(),'bytes':len(data),
                                  'windows_x86_luajit_2_0':results,'border_register_gaps':0,
                                  'repeat_slots':2,'hold_seconds':1,'all_passed':True},
                                 ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--runtime',type=Path,required=True)
    parser.add_argument('--resource',type=Path,default=OUTPUT)
    parser.add_argument('--report',type=Path,default=HERE.parent/'docs/reports/validation_v461.json')
    args=parser.parse_args()
    verify(args.resource,args.runtime.resolve(),args.report)
