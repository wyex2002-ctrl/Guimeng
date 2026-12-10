"""Remove redundant combat log records and unchanged intermediate values."""

from patch_v139 import abc, ad
from patch_v392 import Hooks, edit_source, lua_file, simple_call
from patch_v397_test import build
from patch_v497 import finish
from patch_v500 import HERE, OUTPUT as BASE
from register_gaps_v406 import captures


BASE_SHA = '25bc4d7c9d610de48ef52b7f311f91e90b1f4e230817c58fca4afdafde38cf08'
OUTPUT = HERE / 'game_v501.res'


def edit_system(system):
    captured = captures(system)
    sinks = ((670, 4, 0), (692, 6, 0), (740, 398, 5), (764, 66, 2))
    for index, pc, register in sinks:
        proto = system.protos[index]
        expected = ad('CALLT', register, 3) if index == 670 else abc('CALL', register, 1, 3)
        assert proto.bc[pc] == expected
        hook = Hooks(proto)
        simple_call(hook, pc, '__gm_diagnostic_compact_v501', 'format',
                    (register + 1, register + 2), result=register + 2)
        system.protos[index] = finish(hook.finish(), captured[index])


def edit_runtime(source):
    def replace(old, new):
        nonlocal source
        source = edit_source(source, old, new)

    anchor = "local poison_details=setmetatable({},{__mode='k'})\n"
    replace(anchor, lua_file('diagnostic_compaction_v501.lua').decode('gbk') + '\n' + anchor)
    replace(" local path='Log/guimeng_combat_latest.txt'\n",
            " local path='Log/guimeng_combat_latest.txt'\n"
            " local poison_status_rows=setmetatable({},{__mode='k'})\n")
    replace(' local function enqueue(kind,...)\n  if #lines>=512 then\n',
            ' local function nonzero(value)\n  if value~=0 then return value end\n end\n'
            ' local function changed(value,previous)\n  if value~=previous then return value end\n end\n'
            ' local function write_row(index,kind,...)\n  if not index and #lines>=512 then\n')
    replace("  lines[#lines+1]=table.concat(row,'  ')\n end\n",
            "  index=index or #lines+1\n  lines[index]=table.concat(row,'  ')\n  return index\n end\n"
            " local function enqueue(kind,...) return write_row(nil,kind,...) end\n")
    replace("          '真伤',is_true and amount>=0 and amount or nil,\n", '')
    replace("          '暴击伤害',outcome=='暴击' and amount or nil,\n", '')
    replace("          '抽值下限',hit.range_min,'抽值上限',hit.range_max,\n"
            "          '本次抽值',hit.attack_draw,'幸运',hit.attack_lucky,'实际采用值',hit.attack_used,\n"
            "          '技能倍率',hit.attack_scale,'命中伤害系数',hit.attack_hit_scale,\n"
            "          '倍率后基值',attack_base,'技能固定伤害',hit.attack_flat,\n"
            "          '百分增伤量',hit.attack_percent_bonus,'额外增伤合计',attack_bonus,\n"
            "          '减伤前基础',hit.damage_order and hit.roll,'魔法盾减免百分比',ordered.shield_pct or hit.shield_pct,\n"
            "          '魔法盾减伤后基础',ordered.main,'魔法盾减伤后附伤',ordered.added,\n"
            "          '元素乘区后基础',ordered.main_ready,'元素乘区后附伤',ordered.added_ready,\n",
            '''          '抽值下限',changed(hit.range_min,hit.panel_min),'抽值上限',changed(hit.range_max,hit.panel_max),
          '本次抽值',hit.attack_draw,'幸运',hit.attack_lucky,'实际采用值',changed(hit.attack_used,hit.attack_draw),
          '技能倍率',hit.attack_scale,'命中伤害系数',changed(hit.attack_hit_scale,1),
          '倍率后基值',changed(attack_base,hit.damage_order and hit.roll or nil),'技能固定伤害',nonzero(hit.attack_flat),
          '百分增伤量',nonzero(hit.attack_percent_bonus),'额外增伤合计',nonzero(attack_bonus),
          '减伤前基础',hit.damage_order and hit.roll,'魔法盾减免百分比',nonzero(ordered.shield_pct or hit.shield_pct),
          '魔法盾减伤后基础',changed(ordered.main,hit.roll),'魔法盾减伤后附伤',changed(ordered.added,hit.element),
          '元素乘区后基础',changed(ordered.main_ready,ordered.main),'元素乘区后附伤',changed(ordered.added_ready,ordered.added),
''')
    replace("          '目标元素抗性换算值',hit.resist_units,\n"
            "          '目标元素躲避',hit.element_dodge,'元素已被躲避',hit.element_dodged,\n"
            "          '本次元素附伤',hit.element,'附伤元素倍率',hit.element_scale,\n",
            '''          '目标元素抗性换算值',changed(hit.resist_units,hit.element_resist),
          '目标元素躲避',nonzero(hit.element_dodge),'元素已被躲避',nonzero(hit.element_dodged),
          '本次元素附伤',nonzero(hit.element),'附伤元素倍率',changed(hit.element_scale,1),
''')
    replace("          '其他减伤百分比',ordered.other_pct,'其他减伤扣除',ordered.other_loss,'其他减伤后',ordered.final,\n",
            "          '其他减伤百分比',nonzero(ordered.other_pct),'其他减伤扣除',nonzero(ordered.other_loss),\n"
            "          '其他减伤后',changed(ordered.final,ordered.after_defense),\n")
    replace("          '目标减伤属性',hit.mitigation,'目标防护状态',hit.defensive_states,\n"
            "          '护盾吸收',ordered.shield or hit.shield,'送入结算',amount and math.max(0,amount),'实际扣血',lost,\n"
            "          '过杀',hit.overkill or (after and after>0 and 0 or nil),\n"
            "          '其余未扣血差额',remaining and math.max(0,remaining-(hit.overkill or 0)),\n",
            '''          '目标减伤属性',nonzero(hit.mitigation),'目标防护状态',hit.defensive_states,
          '护盾吸收',nonzero(ordered.shield or hit.shield),'送入结算',amount and math.max(0,amount),'实际扣血',lost,
          '过杀',nonzero(hit.overkill),
          '其余未扣血差额',remaining and nonzero(math.max(0,remaining-(hit.overkill or 0))),
''')
    replace("'即时未到账',got and math.max(0,requested-got)",
            "'即时未到账',got and nonzero(math.max(0,requested-got))")
    replace(' local function status_applied(buff)\n',
            ''' local auxiliary_status={增加命中=true,主角攻击中=true,灰色药粉图标=true,黄色药粉图标=true}
 local function status_applied(buff)
''')
    replace('  local effects={}\n  for _,key in ipairs(keys) do\n'
            "   local amount=finite(read(config,key)) or finite(read(attrs,key))\n"
            "   if amount and amount~=0 then effects[#effects+1]=key..'='..field(amount) end\n  end\n",
            '''  local primary={伤害减免=nonzero(read(config,'伤害减免')),抵抗真伤=nonzero(read(config,'抵抗真伤')),
                 生命值=nonzero(read(attrs,'生命值')),法力值=nonzero(read(attrs,'法力值'))}
  local effects={}
  for _,key in ipairs(keys) do
   local amount=finite(read(config,key)) or finite(read(attrs,key))
   if amount and amount~=primary[key] and amount~=0 then effects[#effects+1]=key..'='..field(amount) end
  end
''')
    replace("  enqueue('状态生效','来源',actor_name(source),'目标',actor_name(target),'技能',skill,'状态',name,\n"
            "          '持续时间',read(buff,'持续时间'),'触发间隔',read(buff,'触发间隔'),\n"
            "          '伤害减免百分比',read(config,'伤害减免'),'破防抵抗',read(config,'抵抗真伤'),\n"
            "          '生命每跳',read(attrs,'生命值'),'法力每跳',read(attrs,'法力值'),\n"
            "          '效果',#effects>0 and table.concat(effects,',') or nil)\n",
            '''  local interval=nonzero(read(buff,'触发间隔'))
  if auxiliary_status[name] and #effects==0 and not interval and not next(primary) then return end
  local duration=read(buff,'持续时间')
  local index=enqueue('状态生效','来源',actor_name(source),'目标',actor_name(target),'技能',skill,'状态',name,
          '持续时间',nonzero(duration),'触发间隔',interval,
          '伤害减免百分比',primary.伤害减免,'破防抵抗',primary.抵抗真伤,
          '生命每跳',primary.生命值,'法力每跳',primary.法力值,
          '效果',#effects>0 and table.concat(effects,',') or nil)
  if name=='灰色药粉' or name=='黄色药粉' then
   -- The private state and returned public BUFF share this native closure.
   local key=read(buff,'取信息') or buff
   poison_status_rows[key]={index=index,source=source,duration=duration,interval=interval}
  end
''')
    replace("  enqueue('施毒结算','来源',actor_name(read(buff,'来源对象')),'目标',actor_name(target),\n"
            "          '技能',effect.skill,'技能等级',effect.level,'状态',name,\n",
            '''  local key=read(buff,'取信息') or buff
  local status=poison_status_rows[key] or {}
  poison_status_rows[key]=nil
  write_row(status.index,'施毒结算','来源',actor_name(status.source or read(buff,'来源对象')),'目标',actor_name(target),
          '技能',effect.skill,'技能等级',effect.level,'状态',name,
          '持续时间',status.duration or read(buff,'持续时间') or data.持续时间,
          '触发间隔',status.interval or nonzero(read(buff,'触发间隔')),
''')
    replace("          '魔防基础值',magic and magic.base,'魔防元素加成取整前',magic and magic.raw,\n"
            "          '魔防元素加成取整后',magic and magic.rounded,\n",
            '''          '魔防基础值',magic and changed(magic.base,effect.base),
          '魔防元素加成取整前',magic and changed(magic.raw,effect.raw),
          '魔防元素加成取整后',magic and changed(magic.rounded,effect.rounded),
''')
    replace('  lines,dropped={},0\n', '  lines,dropped={},0\n  poison_status_rows=setmetatable({},{__mode=\'k\'})\n')
    replace(' S.__gm_combat_log_tick_v474=tick\n',
            ' if jit and jit.off then\n'
            '  jit.off(hit_record,true)\n  jit.off(status_applied,true)\n  jit.off(poison_applied,true)\n'
            '  jit.off(write_row,true)\n end\n S.__gm_combat_log_tick_v474=tick\n')
    for marker in ('[boot] v=1.500', '[save_ready] v=1.500', "' v=1.500 mode='",
                   '-- Guimeng v1.500 runtime helper', '[归梦战斗日志] v1.500'):
        replace(marker, marker.replace('1.500', '1.501'))
    replace("os.date('%Y-%m-%d %H:%M:%S'),'\\n') end\n  local wrote=out:write(text)",
            "os.date('%Y-%m-%d %H:%M:%S'),"
            "' [同值阶段沿用前值，零值减免与额外加成省略，红毒双防共用基础值和元素加成，差异单列]\\n') end\n"
            '  local wrote=out:write(text)')
    replace(" local written=0\n S.__gm_log_yellow_pickup_v451=function(item)\n",
            " local written,last_stack=0,nil\n S.__gm_log_yellow_pickup_v451=function(item)\n")
    replace("  file:write(os.date('%Y-%m-%d %H:%M:%S'),\n   ' v=1.501 mode=',",
            "  local stack=table.concat(frames,'>')\n"
            "  file:write(os.date('%Y-%m-%d %H:%M:%S'),\n   ' v=1.501 mode=',")
    replace("   ' stack=',table.concat(frames,'>'),'\\n')\n  file:close()\n",
            "   ' stack=',stack==last_stack and 'same' or stack,'\\n')\n  last_stack=stack\n  file:close()\n")
    replace("   f:write(string.format('%s status=%s bytes=%d snapshot_ms=",
            "   local line=string.format('%s status=%s bytes=%d snapshot_ms=")
    replace('          row.bag_controls or 0,row.fused_slots or 0,tostring(row.control_fallback==true)))\n   f:close()\n',
            '''          row.bag_controls or 0,row.fused_slots or 0,tostring(row.control_fallback==true))
   if not wal_perf_trace_all then
    line=line:gsub(' [a-z_]+_ms=0%.000%f[%s]',''):gsub(' interval_ms=-1%.000%f[%s]','')
   end
   f:write(line)
   f:close()
''')
    return source


if __name__ == '__main__':
    build(OUTPUT, base_path=BASE, base_sha=BASE_SHA, old=b'1.500', new=b'1.501',
          edit=edit_runtime, edit_system=edit_system)
