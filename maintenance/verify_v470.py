"""Check changed pools and generate their new affixes with the native generator."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v139 import ad, jump
from patch_v470 import BASE, BASE_SHA, HERE, OUTPUT
from test_v375 import embedded


LUA = r'''
assert(jit.arch=='x86' and jit.version:find('2.0'))
local S={}
local story='来世续缘'
local function is_laishi() return story=='来世续缘' end
local function unproxy(x) return x end
local FOUR_AFFIX_YELLOW,FIVE_AFFIX_ORANGE=-256,-21198
%s
local cfg=assert(loadfile('config.ljbc'))()
local kind,target,pool,rolled,selecting,strong_first
local function random(lo,hi)
 if hi==5000 then return lo end
 if strong_first and hi==1000000 then strong_first=false; return lo end
 return hi
end
local function force_ordinary(lo,hi)
 if hi==1000000 then return hi end
 for i,key in ipairs(selecting) do if key==target then return i end end
 return hi
end
local function item(name)
 return setmetatable({名称=name,子类=kind,分类='装备',职业要求='战士',附加={},价格=100},
                     {__index=function() return 0 end})
end
local function copy(t) local o={} for k,v in pairs(t) do o[k]=v end return o end
local U={主角装备几率=0,独角兽下=function() return cfg end,
 粑粑麻麻=function() return 0 end,胚子考虑=function() return {行会选中={}} end,
 啾啾啵啵=function() return {} end}
local function hook(action,a,b,c,d)
 if action=='pick' and target and not rolled then
  for _,key in ipairs(a) do
   if key==target then
    selecting=a
    local index=S.__gm_affix_v392(action,a,force_ordinary)
    selecting=nil
    assert(a[index]==target)
    rolled=true
    return index
   end
  end
 end
 local value=S.__gm_affix_v392(action,a,b,c,d)
 if action=='prepare' and value then
  pool={}
  for _,key in ipairs(b) do
   assert(not pool[key],key)
   pool[key]=true
  end
  if b.__gm_element.left==0 then pool={} end
 end
 return value
end
local env={物品格子18={},table={copy=copy,remove=table.remove},文本加解密=function(x) return x end,
 Ux雌=U,Gly独={取随机数=random,取道具信息_名称=item},
 __gm_affix_v392=hook,math=math,是否为调试版=function() return false end}
local generate=setfenv(assert(loadfile('generator.ljbc')),env)
local target_affixes={'红恢复量','蓝恢复量','生命值','法力值','暴击伤害','击中回血'}
local function capture(item_kind, affix)
 kind,target,pool,rolled=item_kind,affix,nil,false
 U.版本选择=story
 local out=generate('测试装备',150)
 return out,pool
end
local before=S.__gm_affix_v392
%s
local after=S.__gm_affix_v392
for _,k in ipairs({'武器','衣服','头盔','鞋子','项链','戒指','手镯','勋章','饰品','坐骑','符咒'}) do
 S.__gm_affix_v392=before
 local _,old=capture(k)
 S.__gm_affix_v392=after
 local _,new=capture(k)
 local expected=copy(old)
 if k=='鞋子' then expected.蓝恢复量=nil; expected.生命值=nil; expected.法力值=nil end
 if k=='武器' then expected.击中回血=true end
 if k=='武器' or k=='项链' or k=='戒指' then expected.暴击伤害=true end
 if k=='衣服' or k=='头盔' or k=='戒指' or k=='手镯' or k=='勋章' or k=='饰品' then expected.红恢复量=true end
 for key in pairs(expected) do assert(new[key],k..' missing '..key) end
 for key in pairs(new) do assert(expected[key],k..' unexpected '..key) end
 for _,key in ipairs(target_affixes) do
  if new[key] then
   local result=capture(k,key)
   assert(rolled and type(result[key])=='number' and result[key]>0,k..' failed to generate '..key)
  end
 end
 story='前尘忆梦'
 local legacy,prepared=capture(k)
 assert(not prepared and type(legacy)=='table',k..' changed alternate story')
 story='来世续缘'
end
local shoes=capture('鞋子')
assert(shoes.附加.条数==5 and not shoes.附加.__gm_all_strong_v392)
strong_first=true
shoes=capture('鞋子')
assert(shoes.附加.条数==6 and shoes.附加.__gm_all_strong_v392==1)
print('PASS all 11 equipment subtypes, exact pool differences, positive native affix values, shoe limit with and without strong element, alternate story bypass')
'''


def extract_affix(source):
    source = source.decode('gbk')
    start = source.index('do\n local attack=', source.index('-- Installed by the existing Laishi runtime.'))
    end = source.index(' S.__gm_affix_v392=affix_action', start)
    return source[start:end] + ' S.__gm_affix_v392=affix_action\nend\n'


def verify(resource, runtime):
    old_data, old_outer, old, old_source = embedded(BASE, '1.469')
    data, outer, modules, source = embedded(resource, '1.470')
    assert sha256(old_data).hexdigest() == BASE_SHA
    assert [i for i in range(outer.protos[0].nkgc)
            if old_outer.protos[0].gc(i) != outer.protos[0].gc(i)] == [12, 14]
    database = modules[12]
    assert all(database.protos[i].raw == old[12].protos[i].raw for i in (143, 196))
    tree = trees(database)
    with TemporaryDirectory(prefix='guimeng-v470-') as work:
        path = Path(work)
        (path / 'config.ljbc').write_bytes(standalone(database, tree, 143, {0: jump(0,1238), 1251: ad('RET1',2,2)}))
        (path / 'generator.ljbc').write_bytes(standalone(database, tree, 196))
        (path / 'verify.lua').write_bytes((LUA % (extract_affix(old_source), extract_affix(source))).encode('gbk'))
        run([str(runtime.resolve()), 'verify.lua'], cwd=path, check=True)
    return {'version': 'v1.470', 'base': 'v1.469', 'base_sha256': BASE_SHA,
            'sha256': sha256(data).hexdigest(), 'bytes': len(data), 'all_passed': True,
            'scope': '32-bit LuaJIT 2.0 native equipment generator, all 11 equipment subtypes, exact pool diffs, generated numeric values, shoe limit with and without strong element, alternate story bypass'}


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--runtime', type=Path, default=HERE / 'native_work/v372-client/lua20_runner.exe')
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    result = verify(args.resource, args.runtime)
    if args.report:
        args.report.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
