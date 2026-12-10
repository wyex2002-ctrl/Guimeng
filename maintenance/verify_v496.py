"""Verify weapon affix probabilities through the native equipment generator."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v139 import ad, jump
from patch_v496 import BASE, BASE_SHA, HERE, OUTPUT
from test_v375 import embedded
from verify_v470 import extract_affix


LUA = r'''
assert(jit.arch=='x86')
local S={}
local function is_laishi() return true end
local function unproxy(x) return x end
local FOUR_AFFIX_YELLOW,FIVE_AFFIX_ORANGE=-256,-21198
-- OLD_AFFIX
local old=S.__gm_affix_v392
-- NEW_AFFIX
local new=S.__gm_affix_v392
local cfg=assert(loadfile('config.ljbc'))()
local kinds={'衣服','头盔','鞋子','项链','戒指','手镯','勋章','饰品','坐骑','符咒'}
local elements={'攻火元素','攻冰元素','攻雷元素','攻风元素','攻神元素','攻暗元素','攻幻元素'}
local is_element={}
for _,key in ipairs(elements) do is_element[key]=true end
local kind,natural,forced_rank,forced_element='武器',0,nil,nil
local affix,chosen,draws=new,nil,0
local seen,counts
local function copy(t) local o={} for k,v in pairs(t) do o[k]=v end return o end
local function item(name)
 local out={名称=name,子类=kind,分类='装备',职业要求='战士',附加={},价格=100}
 for i=1,natural do out[elements[i]]=10 end
 return setmetatable(out,{__index=function() return 0 end})
end
local function random(lo,hi)
 if lo==1 and hi==5000 then return 1 end
 return math.random(lo,hi)
end
local function hook(action,a,b,c,d)
 if action=='roll_rank' and forced_rank then return affix(action,forced_rank) end
 if action=='prepare' and kind=='武器' and affix==new then
  local result=affix(action,a,b,c,d)
  local candidates={}
  for _,key in ipairs(b) do candidates[key]=true end
  local ordinary={'攻击速度','真伤几率','暴击几率','最大破坏','最大自然','最大灵魂','暴击伤害','击中回血'}
  counts=natural>=2 and 8 or 9
  assert(#b==counts)
  for _,key in ipairs(ordinary) do assert(candidates[key],key) end
  return result
 end
 if action=='pick' and kind=='武器' and affix==new then
  assert(#a==counts-draws,'native generator must remove the previous choice')
  local calls=0
  local index=affix(action,a,function(lo,hi)
   calls=calls+1
   assert(lo==1 and hi==(calls==1 and #a or 7),'uniform draw ranges')
   if forced_element and not chosen then return calls==1 and hi or forced_element end
   return b(lo,hi)
  end)
  local key=a[index]
  assert(key and not seen[key],'no repeated affix')
  seen[key]=true
  if is_element[key] then
   assert(not chosen and calls==2 and natural<2)
   chosen=key
  else
   assert(calls==1)
  end
  draws=draws+1
  return index
 end
 return affix(action,a,b,c,d)
end
local U={版本选择='来世续缘',主角装备几率=0,独角兽下=function() return cfg end,
 粑粑麻麻=function() return 0 end,胚子考虑=function() return {行会选中={}} end,
 啾啾啵啵=function() return {} end}
local env={物品格子18={},table=setmetatable({copy=copy},{__index=table}),文本加解密=function(x) return x end,
 Ux雌=U,Gly独={取随机数=random,取道具信息_名称=item},__gm_affix_v392=hook,
 math=setmetatable({round=function(x) return math.floor(x+0.5) end},{__index=math}),是否为调试版=function() return false end}
local generate=setfenv(assert(loadfile('generator.ljbc')),env)
local generate_old=setfenv(assert(loadfile('generator_old.ljbc')),env)
local function sample(quality)
 chosen,draws,seen=nil,0,{}
 local out=assert((affix==new and generate or generate_old)('回归装备',quality))
 if kind=='武器' then
  assert(out.附加.条数==draws)
  for i,key in ipairs(elements) do
   local base=i<=natural and 10 or 0
   if key==chosen then assert(out[key]>base) else assert(out[key]==base) end
  end
 end
 return out
end

local rolls={1,51,81,93,99}
natural=1
for i,key in ipairs(elements) do
 forced_element=i
 forced_rank=99
 sample(150)
 assert(chosen==key)
end
forced_element=nil
math.randomseed(496)
local trials=16000
for base=0,3 do
 natural=base
 for tier,roll in ipairs(rolls) do
  forced_rank=roll
  local hits=0
  for i=1,trials do
   local out=sample(150)
   assert(out.附加.条数==tier+1)
   if chosen then hits=hits+1 end
  end
  local p=base<2 and (tier+1)/9 or 0
  if p==0 then assert(hits==0) else assert(math.abs(hits/trials-p)<0.013) end
  print(string.format('weapon base=%d affixes=%d sample=%d hits=%d expected=%.4f%%',base,tier+1,trials,hits,p*100))
 end
end
local ranks,weights={0,0,0,0,0},{.50,.30,.12,.06,.02}
local hits=0
natural,forced_rank=0,nil
for i=1,50000 do
 local count=sample(220).附加.条数
 ranks[count-1]=ranks[count-1]+1
 if chosen then hits=hits+1 end
end
for i,w in ipairs(weights) do assert(math.abs(ranks[i]/50000-w)<0.008) end
assert(math.abs(hits/50000-2.8/9)<0.009)
print(string.format('mixed sample=50000 hits=%d tiers=%s',hits,table.concat(ranks,',')))

local function equal_values(a,b)
 for k,v in pairs(a) do
  if type(v)=='table' then
   if type(b[k])~='table' or not equal_values(v,b[k]) then return false end
  elseif rawget(b,k)~=v then return false end
 end
 for k in pairs(b) do if rawget(a,k)==nil then return false end end
 return true
end
for _,slot in ipairs(kinds) do
 kind=slot
 for _,quality in ipairs({15,150,220}) do
  for _,roll in ipairs(rolls) do
   forced_rank=roll
   for i=1,24 do
    local seed=i+roll*100+quality
    affix=old; math.randomseed(seed)
    local before=sample(quality)
    affix=new; math.randomseed(seed)
    assert(equal_values(before,sample(quality)),slot)
   end
  end
 end
end
print('V496_PASS weapon counts, one random element, dual-element exclusion and unchanged nonweapon generation')
'''


def verify(resource, runtime):
    base, old_outer, old_modules, old_src = embedded(BASE, '1.495')
    data, outer, modules, new_src = embedded(resource, '1.496')
    assert sha256(base).hexdigest() == BASE_SHA
    assert [i for i in range(outer.protos[0].nkgc)
            if outer.protos[0].gc(i) != old_outer.protos[0].gc(i)] == [12, 14]
    db, previous = modules[12], old_modules[12]
    assert db.protos[143].raw == previous.protos[143].raw
    assert {i for i, (a, b) in enumerate(zip(db.protos[196].bc, previous.protos[196].bc, strict=True)) if a != b} == {
        898, 899, 920, 921, 922,
    }
    tree = trees(db)
    suite = LUA.replace('-- OLD_AFFIX', extract_affix(old_src)).replace('-- NEW_AFFIX', extract_affix(new_src))
    modes = {}
    with TemporaryDirectory(prefix='guimeng-affixes-v496-') as directory:
        work = Path(directory)
        (work / 'config.ljbc').write_bytes(standalone(db, tree, 143, {0: jump(0, 1238), 1251: ad('RET1', 2, 2)}))
        (work / 'generator.ljbc').write_bytes(standalone(db, tree, 196))
        (work / 'generator_old.ljbc').write_bytes(standalone(previous, trees(previous), 196))
        for mode, opts in [('normal', 'jit.off()'), ('hot', "require('jit.opt').start('hotloop=1','hotexit=1')")]:
            (work / 'verify.lua').write_bytes((opts + '\n' + suite).encode('gbk'))
            result = run([str(runtime.resolve()), 'verify.lua'], cwd=work, capture_output=True, timeout=45)
            out = (result.stdout.decode('gbk', 'replace') + result.stderr.decode('utf-8', 'replace')).strip()
            print(mode, out)
            assert result.returncode == 0 and 'V496_PASS' in out, out
            modes[mode] = out.splitlines()
    return {'version': 'v1.496', 'sha256': sha256(data).hexdigest(), 'base_sha256': BASE_SHA,
            'runtime_modes': modes, 'all_passed': True}


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--runtime', type=Path, default=HERE / 'native_work/v372-client/lua20_runner.exe')
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    report = verify(args.resource, args.runtime)
    if args.report:
        args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
