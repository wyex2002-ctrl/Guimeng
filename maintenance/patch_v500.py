"""Record the inputs and results of successfully applied Laishi poisons."""

from ljdis import OPS
from patch_v139 import abc, ad
from patch_v289 import splice
from patch_v392 import edit_source
from patch_v397_test import build
from patch_v497 import finish
from patch_v499 import HERE, OUTPUT as BASE
from register_gaps_v406 import Flow, captures


BASE_SHA = '0ea25d8464cc6cb80e79b555d72a58c5a4ad4fdb8651fd80b86cc6395f20d120'
OUTPUT = HERE / 'game_v500.res'


def edit_database(database):
    captured = captures(database)
    for index in (4605, 4714):
        proto = database.protos[index]
        flow = Flow(proto, captured[index])
        # R5 is an unused parameter and stays below every poison call frame.
        assert not any(flow.read_mask(pc, op) & (1 << 5) for pc, op in enumerate(flow.ops))
        assert all(a > 5 for pc, (a, _, _, _) in enumerate(flow.fields) if flow.ops[pc] == 'CALL')
        assert proto.bc[16:18] == [abc('TGETB', 7, 7, 1), abc('ADDVN', 7, 7, 0)]
        edits = {17: [ad('MOV', 5, 7), proto.bc[17]]}
        calls = [pc for pc, word in enumerate(proto.bc) if OPS[word & 255] == 'KSTR'
                 and proto.gc(word >> 16) in (b'poison_green_bonus', b'poison_red_bonus')]
        assert len(calls) == 6 and proto.gc(2) == b'id'
        for branch, pc in enumerate(calls):
            call = pc + 2
            scratch = (proto.bc[pc] >> 8 & 255) - 1
            data, base = (19, 20) if branch < 3 else (12, 13)
            assert proto.bc[call] == abc('CALL', scratch, 2, 2) and scratch + 6 < proto.frame
            edits[call] = [ad('MOV', scratch + 2, data), ad('MOV', scratch + 3, 5),
                           ad('MOV', scratch + 4, base), ad('UGET', scratch + 5, 0),
                           abc('TGETS', scratch + 5, scratch + 5, 2),
                           ad('KSHORT', scratch + 6, branch % 3 + 1), abc('CALL', scratch, 2, 7)]
        database.protos[index] = finish(splice(proto, edits), captured[index])


def edit_runtime(source):
    def replace(old, new):
        nonlocal source
        source = edit_source(source, old, new)

    replace('-- Shared element calculations for the original hit callbacks and skill readers.\n',
            "local poison_details=setmetatable({},{__mode='k'})\n"
            '-- Shared element calculations for the original hit callbacks and skill readers.\n')
    replace(' local function current(side,attributes)\n',
            " local reinforcement_by_projection=setmetatable({},{__mode='k'})\n"
            ' local function current(side,attributes,trace_reinforcement)\n')
    replace('  local values,selected,high,armed={},nil,-1,false\n'
            '  for _,key in ipairs(elements) do\n'
            '   local own=item_attr(weapon,key)>0\n'
            '   local value=math.max(0,number(source[key])+(own and not source.__gm_augmented_v392 and attack or 0))\n',
            '''  local values,selected,high,armed={},nil,-1,false
  local reinforcement=trace_reinforcement and (reinforcement_by_projection[source] or 0) or nil
  for _,key in ipairs(elements) do
   local own=item_attr(weapon,key)>0
   local base=number(source[key])
   local applied=own and not source.__gm_augmented_v392 and attack or 0
   local value=math.max(0,base+applied)
   if reinforcement and applied>0 then reinforcement=reinforcement+(value-math.max(0,base)) end
''')
    replace('  return {values=values,selected=armed and selected or nil,strong=strong,blood=blood,\n'
            '          fallback=fallback,elementless_bonus=elementless and attack or 0},weapon,attack\n'
            ' end\n local function sum(side,attributes,for_support)\n'
            '  local now=current(side,attributes)\n'
            '  local value=for_support and now.elementless_bonus or 0\n'
            '  for _,key in ipairs(elements) do value=value+now.values[key] end\n'
            '  return value\n end\n',
            '''  return {values=values,selected=armed and selected or nil,strong=strong,blood=blood,
          fallback=fallback,elementless_bonus=elementless and attack or 0,reinforcement=reinforcement},weapon,attack
 end
 local function sum(side,attributes,for_support,trace_reinforcement)
  local now=current(side,attributes,trace_reinforcement)
  local bonus=for_support and now.elementless_bonus or 0
  local value=bonus
  for _,key in ipairs(elements) do value=value+now.values[key] end
  if trace_reinforcement then return value,now.reinforcement+bonus end
  return value
 end
''')
    replace('    local values=current(side,b).values\n    for key,value in pairs(values) do b[key]=value end\n',
            '''    local now=current(side,b,side=='hero')
    for key,value in pairs(now.values) do b[key]=value end
    if side=='hero' then reinforcement_by_projection[b]=now.reinforcement end
''')
    replace("  if action=='poison_green_bonus' then return math.ceil(sum('hero',nil,true)*3/10) end\n"
            "  if action=='poison_red_bonus' then return math.ceil(sum('hero',nil,true)/2) end\n",
            '''  if action=='poison_green_bonus' or action=='poison_red_bonus' then
   local total,reinforcement=sum('hero',nil,true,true)
   local green=action=='poison_green_bonus'
   local raw=green and total*3/10 or total/2
   local rounded=math.ceil(raw)
   if type(a)=='table' then
    local detail=poison_details[a] or {}
    poison_details[a]=detail
    detail[e]={level=b,base=c,skill=d,total=total,reinforcement=reinforcement,raw=raw,rounded=rounded}
   end
   return rounded
  end
''')
    replace('   if row[name].blood then ctx.applied=true end\n',
            '''   if row[name].blood then ctx.applied=true end
   local detail=poison_details[data]
   if detail then
    poison_details[data]=nil
    S.__gm_combat_log_v474('poison_applied',buff,target,name,data,detail)
   end
''')
    replace(' local function periodic_restore(key,original,buff,target,amount,limit)\n',
            ''' local function poison_applied(buff,target,name,data,detail)
  local effect=detail[1] or detail[2]
  local magic=detail[3]
  enqueue('施毒结算','来源',actor_name(read(buff,'来源对象')),'目标',actor_name(target),
          '技能',effect.skill,'技能等级',effect.level,'状态',name,
          '七系有效攻元素总和',effect.total,'攻击元素强化实际计入',effect.reinforcement,
          '基础值',effect.base,'元素加成比例',detail[1] and '30%' or '50%',
          '元素加成取整前',effect.raw,'元素加成取整后',effect.rounded,
          '魔防基础值',magic and magic.base,'魔防元素加成取整前',magic and magic.raw,
          '魔防元素加成取整后',magic and magic.rounded,
          '血花落照倍率',data.__gm_blood_v392 and 2 or nil,
          '每跳掉血',detail[1] and -(data.生命值 or 0) or nil,
          '最大物防降低',detail[2] and -(data.最大防御 or 0) or nil,
          '最大魔防降低',magic and -(data.最大魔防 or 0) or nil)
 end

 local function periodic_restore(key,original,buff,target,amount,limit)
''')
    replace("  elseif action=='status_applied' then pcall(status_applied,...)\n",
            "  elseif action=='status_applied' then pcall(status_applied,...)\n"
            "  elseif action=='poison_applied' then pcall(poison_applied,...)\n")
    for marker in ('[boot] v=1.499', '[save_ready] v=1.499', "' v=1.499 mode='",
                   '-- Guimeng v1.499 runtime helper', '[归梦战斗日志] v1.499'):
        replace(marker, marker.replace('1.499', '1.500'))
    return source


if __name__ == '__main__':
    build(OUTPUT, base_path=BASE, base_sha=BASE_SHA, old=b'1.499', new=b'1.500',
          edit=edit_runtime, edit_database=edit_database)
