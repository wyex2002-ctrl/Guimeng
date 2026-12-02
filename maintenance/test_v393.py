"""Reproduce the inherited pickup bug and time the audited snapshot code."""

from argparse import ArgumentParser
from pathlib import Path
from subprocess import run

from audit_game_resources import resource_modules
from ljtool import Dump
from native_test_utils import standalone, trees
from patch_v393 import BASE, HERE, OUTPUT
from test_v375 import embedded
from test_v392 import main as elements_regression


def test(resource, stock, runtime):
    work = HERE/'native_work/v393-regression'
    work.mkdir(parents=True,exist_ok=True)
    resource_modules(stock,work,'stock')
    prior, old, _, prior_source = embedded(BASE,'1.392')
    final, new, _, final_source = embedded(resource,'1.393')
    assert [i for i in range(old.protos[0].nkgc) if old.protos[0].gc(i)!=new.protos[0].gc(i)] == [12,14,76]
    for label,data,source in (('old',prior,prior_source),('new',final,final_source)):
        (work/f'{label}.res').write_bytes(data)
        anchor=b' -- Quest templates are static.'
        assert source.count(anchor)==1
        source=source.replace(anchor,b' S.__test_project=wal_project_item\n S.__test_freeze=wal_freeze_snapshot\n'+anchor)
        (work/f'{label}.lua').write_bytes(source)
    from resource_tools import decode
    _, old_modules=decode(prior,(14,76))
    _, new_modules=decode(final,(76,))
    stock_ground=Dump((work/'stock_76.ljbc').read_bytes())
    stock_system=Dump((work/'stock_14.ljbc').read_bytes())
    for name,module,index in (('pickup_stock',stock_ground,1),('pickup_old',old_modules[76],2),
                              ('pickup_new',new_modules[76],2),('dispatch',old_modules[14],424)):
        (work/f'{name}.ljbc').write_bytes(standalone(module,trees(module),index))
    assert stock_system.protos[378].raw==old_modules[14].protos[424].raw
    assert [i for i,(a,b) in enumerate(zip(old_modules[76].protos,new_modules[76].protos,strict=True)) if a.raw!=b.raw]==[2]
    fixture=(HERE/'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')",1)[0]
    fixture=fixture.replace('function() return exits end','function() return exits end,E')
    checks=(HERE/'audit_regression_v393.lua').read_text(encoding='utf-8')
    (work/'checks.lua').write_bytes((fixture+'\n'+checks).encode('gbk'))
    run([str(runtime.resolve()),'checks.lua'],cwd=work,check=True)
    elements_regression(resource,runtime,'1.393',(12,14,22,26,76))


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--resource',type=Path,default=OUTPUT)
    parser.add_argument('--stock',type=Path,required=True)
    parser.add_argument('--runtime',type=Path,required=True)
    args=parser.parse_args()
    test(args.resource,args.stock,args.runtime)
