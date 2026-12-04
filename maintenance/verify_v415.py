"""Check the rendered comparison heading and the occupied-slot counter."""

from argparse import ArgumentParser
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v139 import ad, jump
from patch_v415 import BASE, EQUIPPED_COLOR, OUTPUT, TOOLTIP, UI_ROOT, WAREHOUSE
from resource_tools import decode


CASES = r'''
local named,cells,role={},{},{长裤孔伟=0}
local label={}
local env={仓库空位标签=label,
 Gly独={取控件对象=function(name) return named[name] end},
 Ux雌={版本选择='来世续缘',啾啾啵啵=function() return role end,
  胚子考虑=function() return {主角格子=cells} end}}
local count=setfenv(assert(loadfile('warehouse.ljbc')),env)
local function expect(value)
 count()
 assert(label.标题=='仓库位:'..value,label.标题)
end
for i=127,146 do named['物品格子'..i]={} end
local item={道具={名称='草鞋',数量=20}}
cells[127]=item
for _=1,50 do expect('0/20') end
named.物品格子127=item
expect('1/20')
named.物品格子146=item
expect('2/20')
named.物品格子127=nil
expect('1/20')
for i=127,146 do named['物品格子'..i]=item end
expect('20/20')
role.长裤孔伟=1
named.物品格子147={道具={名称='背包格子'}}
expect('20/21')
named.物品格子147={}
expect('20/21')
named.物品格子147=item
expect('21/21')

local before=assert(loadfile('old_tip.ljbc'))
local after=assert(loadfile('new_tip.ljbc'))
local row={分类='装备',附加={条数=4}}
local title='#md#f(宋_9_炭灰,#c(-256)草鞋)\n#md#W重量:1'
local old_heading,old_body=before(row,title,{}):match('^([^\n]*)\n(.*)$')
local new_heading,new_body=after(row,title,{}):match('^([^\n]*)\n(.*)$')
assert(old_heading=='#Y已装备',old_heading)
assert(new_heading=='#c(COLOR)已装备',new_heading)
assert(new_body==old_body and new_body:find('草鞋',1,true))
print('PASS warehouse occupancy: empty, partial, full, missing and locked controls, expanded capacity, stack as one slot')
print('PASS equipped heading stays light gray through the native finalizer; the item title and body are identical')
'''


def verify(resource, runtime):
    old_outer, old_modules = decode(BASE.read_bytes(), (12, 14))
    new_outer, new_modules = decode(resource.read_bytes(), (12, 14))
    old, new = old_modules[12], new_modules[12]
    assert [i for i in range(old_outer.protos[0].nkgc)
            if old_outer.protos[0].gc(i) != new_outer.protos[0].gc(i)] == [12, 14]
    assert {p.idx for p, q in zip(new.protos, old.protos, strict=True)
            if p.raw != q.raw} == {76, WAREHOUSE, TOOLTIP, UI_ROOT}
    new_tree = trees(new)
    with TemporaryDirectory(prefix='guimeng-v415-') as directory:
        work = Path(directory)
        (work / 'warehouse.ljbc').write_bytes(standalone(new, new_tree, WAREHOUSE))
        # Jump to the native comparison heading and then its unchanged finalizer.
        path = {0: ad('MOV', 3, 1), 1: ad('MOV', 4, 2), 2: jump(2, 405, 5),
                408: ad('KNIL', 5, 19), 409: jump(409, 3274, 20)}
        (work / 'old_tip.ljbc').write_bytes(standalone(old, trees(old), TOOLTIP, path))
        (work / 'new_tip.ljbc').write_bytes(standalone(new, new_tree, TOOLTIP, path))
        for mode in ('', "require('jit.opt').start('hotloop=1','hotexit=1')\n"):
            (work / 'verify.lua').write_bytes((mode + CASES.replace('COLOR', str(EQUIPPED_COLOR))).encode('gbk'))
            run([str(runtime.resolve()), 'verify.lua'], cwd=work, check=True, timeout=30)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--runtime', type=Path, required=True)
    args = parser.parse_args()
    verify(args.resource, args.runtime)
