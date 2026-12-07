"""Verify the installed monster-drop path excludes only the selected item."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v472 import BASE, BASE_SHA, FILTER, HERE, OUTPUT
from resource_tools import decode


CHECKS = r'''
local function entry(name,count,attributes)
 return {物品道具={名称=name,附加=attributes or {}},掉落数量=count or 1}
end
local function input()
 return {entry('魔血之魂晶',2),entry('八脚首领的其他掉落'),entry('魔血之魂晶'),
         entry('金创药_小'),entry('回城卷'),entry('魔血之魂晶碎片'),
         entry('金币_大',1,{小金币=1,大金币=1,金币=6500})}
end
local function checksum(drops,ignore)
 local out={}
 for _,drop in ipairs(drops) do
  local item=drop.物品道具
  if not ignore or item.名称~='魔血之魂晶' then
   out[#out+1]=item.名称..':'..drop.掉落数量..':'..(item.附加.金币 or 0)
  end
 end
 return table.concat(out,'|')
end
table.copy=function(item)
 local copy={}
 for k,v in pairs(item) do copy[k]=v end
 copy.附加={}
 for k,v in pairs(item.附加) do copy.附加[k]=v end
 return copy
end
Sys={get=function(_,name)return {名称=name,附加={}}end}
for _,story in ipairs({'来世续缘','前尘忆梦'}) do
 Ae冻={版本选择=story}
 local old,new=assert(loadfile('old.ljbc')),assert(loadfile('new.ljbc'))
 local before,after=input(),input()
 old(before)
 new(after)
 assert(#before==#after+2)
 assert(checksum(before,true)==checksum(after,false),story)
 local only={entry('魔血之魂晶')}
 new(only)
 assert(#only==0,story)
end
print('PASS both stories, repeated target entries, other loot and gold')
'''


def verify(resource, runtime):
    base, data = BASE.read_bytes(), resource.read_bytes()
    assert sha256(base).hexdigest() == BASE_SHA
    old_outer, old = decode(base, (22,))
    outer, current = decode(data, (22,))
    assert [i for i in range(outer.protos[0].nkgc)
            if old_outer.protos[0].gc(i) != outer.protos[0].gc(i)] == [12, 14, 22]
    before, after = old[22], current[22]
    assert [p.idx for p, q in zip(before.protos, after.protos, strict=True) if p.raw != q.raw] == [FILTER]
    assert FILTER in trees(after)[97]
    with TemporaryDirectory(prefix='guimeng-v472-') as folder:
        work = Path(folder)
        for name, database in (('old', before), ('new', after)):
            (work / (name + '.ljbc')).write_bytes(standalone(database, trees(database), FILTER))
        (work / 'verify.lua').write_bytes(CHECKS.encode('gbk'))
        run([str(runtime.resolve()), 'verify.lua'], cwd=work, check=True, timeout=15)
    return {'version': 'v1.472', 'base': 'v1.471', 'base_sha256': BASE_SHA,
            'sha256': sha256(data).hexdigest(), 'bytes': len(data), 'all_passed': True,
            'scope': '32-bit LuaJIT 2.0 native pre-ground monster drop filter, both stories, other loot and gold'}


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--runtime', type=Path, default=HERE / 'native_work/v372-client/lua20_runner.exe')
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    report = verify(args.resource, args.runtime)
    if args.report:
        args.report.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
