"""Assert the new log rows and compare all existing poison effects to v1.499."""

import json
from hashlib import sha256

from patch_v500 import BASE, BASE_SHA, HERE, OUTPUT
from test_v375 import embedded
from verify_v498 import exercise


LOG_CASES = r'''
local path='Log/guimeng_combat_latest.txt'
os.remove(path)
E.io.open=io.open
local time=1700000000
E.os.time=function() return time end
S.__gm_combat_log_tick_v474()
assert(io.open(path,'wb')):close()
local function log_rows()
 time=time+1
 S.__gm_combat_log_tick_v474()
 local text=read_file(path)
 assert(io.open(path,'wb')):close()
 local found={}
 for line in text:gmatch('[^\n]+') do
  if line:find('  施毒结算  ',1,true) then
   local fields={}
   for key,value in line:gmatch('  ([^ =]+)=([^ ]+)') do fields[key]=value end
   found[#found+1]=fields
  end
 end
 return found,text
end
local compact=resource_version=='v1.501'
local log_enabled=resource_version=='v1.500' or compact
local function check(fields,expected)
 for key,value in pairs(expected) do
  assert(fields[key]==tostring(value),key..': '..tostring(fields[key])..' vs '..tostring(value))
 end
end

S.包裹物品组[4]=nil
raw,weapon.属性,ring.附加.__gm_all_attack_v392={攻雷元素=12},{},15
row.减少生命=3
roll=23
cast(single,2,true,1,12)
local logs,contents=log_rows()
assert(#logs==(log_enabled and 1 or 0))
if log_enabled then
 check(logs[1],{来源=compact and '主角#0' or '-',目标='角色#50001',技能='施毒术',技能等级=2,状态='灰色药粉',
  七系有效攻元素总和=27,攻击元素强化实际计入=15,基础值=3,元素加成比例='30%',
  元素加成取整前=8.1,元素加成取整后=9,每跳掉血=12})
end
if compact then
 assert(not contents:find('  状态生效  ',1,true))
 check(logs[1],{持续时间=22,触发间隔=1.9})
end

raw,weapon.属性={攻火元素=12,攻雷元素=-3},{攻火元素=12,攻雷元素=1}
row.削弱防御=12
cast(group,4,false,7,32)
logs,contents=log_rows()
assert(#logs==(log_enabled and 7 or 0))
for _,fields in ipairs(logs) do
 check(fields,{技能='施毒大法',技能等级=4,状态='黄色药粉',七系有效攻元素总和=39,攻击元素强化实际计入=27,
  基础值=12,元素加成比例='50%',元素加成取整前=19.5,元素加成取整后=20,
  最大物防降低=32,最大魔防降低=32})
 if compact then
  assert(not fields.魔防基础值 and not fields.魔防元素加成取整前 and not fields.魔防元素加成取整后)
 else
  check(fields,{魔防基础值=12,魔防元素加成取整前=19.5,魔防元素加成取整后=20})
 end
end

raw,weapon.属性={攻雷元素=12},{}
S.包裹物品组[4]={道具={名称='血花落照',分类='装备',子类='项链',附加={}}}
reset()
assert(S.__gm_poison_v392('blood',targets[ids[1]],'hero'))
assert(not S.__gm_poison_v392('blood',targets[ids[1]],'hero'))
logs=log_rows()
assert(#logs==(log_enabled and 2 or 0))
if log_enabled then
 check(logs[1],{技能='施毒术',技能等级=4,元素加成取整后=9,血花落照倍率=2,每跳掉血=24})
 check(logs[2],{技能='施毒术',技能等级=4,元素加成取整后=14,血花落照倍率=2,最大物防降低=52,最大魔防降低=52})
end
assert(exits()==0)
print('POISON_LOG_PASS fired only on applied status, true spell rank and element contribution, raw and rounded bonuses and final effects')
'''


if __name__ == '__main__':
    previous = embedded(BASE, '1.499')
    candidate = embedded(OUTPUT, '1.500')
    assert sha256(previous[0]).hexdigest() == BASE_SHA
    old_root, new_root = previous[1].protos[0], candidate[1].protos[0]
    assert [i for i in range(old_root.nkgc) if old_root.gc(i) != new_root.gc(i)] == [12, 14]
    assert {after.idx for before, after in zip(previous[2][12].protos, candidate[2][12].protos, strict=True)
            if before.bc != after.bc} == {4605, 4714}
    results = exercise([('v1.499', 3, previous), ('v1.500', 3, candidate)], LOG_CASES)
    assert all('POISON_LOG_PASS' in result for result in results.values())
    report = {'version': 'v1.500', 'base_sha256': BASE_SHA, 'sha256': sha256(candidate[0]).hexdigest(),
              'runtime_modes': results, 'all_passed': True}
    destination = HERE.parent / 'docs/reports/validation_v500.json'
    destination.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
