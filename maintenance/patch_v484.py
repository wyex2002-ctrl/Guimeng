"""Apply shield, elements, defenses and other mitigation in that order."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v139 import abc
from patch_v392 import ELEMENT, Hooks, edit_source, lua_file
from patch_v397_test import build
from patch_v473 import route
from patch_v483 import HERE, OUTPUT as BASE
from register_gaps_v406 import Flow, captures, repair


BASE_SHA = '0c6f37b680874d1082962c6e3fa67f7fabab9708024abcd3a8293242e5bcf6c1'
OLD, NEW = b'1.483', b'1.484'
OUTPUT = HERE / 'game_v484.res'


def patch_monster_attacks(db):
    reference = db.protos[10334].bc
    callbacks = [p for p in db.protos if p.bc == reference]
    assert len(callbacks) == 247
    masks = captures(db)
    for proto in callbacks:
        # Guild pierce protection originally rounded a 10% reduction before defenses.
        # Defer it for normal hits. The original branch remains for the status path.
        assert proto.bc[557] == abc('MULVN', 22, 6, 16)
        hook = Hooks(proto)
        route(hook, 555, ELEMENT, 'pierce_guard', (9, 6), 6, 560)
        result, _, jumps, gaps = repair(hook.finish(), masks[proto.idx])
        flow = Flow(result, masks[proto.idx])
        assert not jumps and not gaps and not list(flow.gaps(flow.missing(recorder=False))), proto.idx
        db.protos[proto.idx] = result


def edit_runtime(source):
    source = edit_source(source, ' local function element_context(', ' local periodic_skill_depth=0\n local function element_context(')
    source = edit_source(source, '  ctx.log_side,ctx.log_target=side,id or target\n',
                         '  ctx.actor=target\n  ctx.log_side,ctx.log_target=side,id or target\n')
    source = edit_source(source, """  local weak=r<0 and 1+points*0.005 or 1
  local dodge=number(dest.元素躲避)
""", """  local weak=r<0 and 1+points*0.005 or 1
  local units=original/5
  local factor=1-math.min(10,extra+raw/5)*0.05
  local scale
  if periodic_skill_depth==0 then
   scale=r<0 and 2 or 1
   delta,weak=points*scale,1
   if not side_to then factor=math.max(0,1-units*0.05) end
  end
  local dodge=number(dest.元素躲避)
""")
    source = edit_source(source, '  ctx.log_key,ctx.log_points,ctx.log_resist=key,points,original\n',
                         '  ctx.log_key,ctx.log_points,ctx.log_resist=key,points,original\n'
                         '  ctx.log_resist_units,ctx.log_element_scale=units,scale\n')
    source = edit_source(source, '  ctx.delta,ctx.weak,ctx.factor=delta,weak,1-math.min(10,extra+raw/5)*0.05\n',
                         '  ctx.delta,ctx.weak,ctx.factor=delta,weak,factor\n')
    source = edit_source(source, ' local periodic_skill_depth=0\n local function periodic_skill(', ' local function periodic_skill(')
    start = b' local function damage_channels('
    stop = b'\n local function calculate('
    assert source.count(start) == source.count(stop) == 1
    i, j = source.index(start), source.index(stop)
    source = source[:i] + lua_file('damage_order_v484.lua') + source[j:]
    source = edit_source(source, """   local element_factor=ctx.weak*ctx.factor
   local result,main,added,main_ready,added_ready=damage_channels(base,ctx.delta,defense,m,remaining,element_factor)
   local log=S.__gm_combat_log_v474
   if log('has_hit',ctx.log_target) then
    local trace=trace_damage(ctx.log_target,base,ctx.delta,defense,m,remaining,element_factor,result,main,added,main_ready,added_ready)
    if ctx.log_key then trace.element_net=result-damage_channels(base,0,defense,nil,remaining,1) end
""", """   local element_factor=ctx.weak*ctx.factor
   local shield,other=split_reduction(ctx.actor,remaining)
   other=other*(ctx.pierce_guard or 1)
   local result,main,added,main_ready,added_ready,after_defense=damage_channels(base,ctx.delta,defense,m,shield,element_factor,other)
   local log=S.__gm_combat_log_v474
   if log('has_hit',ctx.log_target) then
    local trace=trace_damage(base,ctx.delta,defense,m,shield,element_factor,other,
                             result,main,added,main_ready,added_ready,after_defense,math.floor)
    if ctx.log_key then trace.element_net=result-damage_channels(base,0,defense,nil,shield,1,other) end
""")
    source = edit_source(source, "  if action=='normal_damage' then\n", """  if action=='pierce_guard' then
   if periodic_skill_depth>0 or type(a)~='table' then return nil end
   a.pierce_guard=0.9
   return b
  end
  if action=='normal_damage' then
""")
    source = edit_source(source, 'remaining=1-math.max(0,number(a.target.伤害减免))/100',
                         'remaining=1-number(a.target.伤害减免)/100')
    source = edit_source(source, "   if name and attributes and name()=='魔法盾' and not (removed and removed() or destroyed and destroyed()) then\n",
                         "   if type(name)=='function' and type(attributes)=='function' and name()=='魔法盾'\n"
                         "    and not (type(removed)=='function' and removed() or type(destroyed)=='function' and destroyed()) then\n")
    source = edit_source(source, """  if not logging then return end
  if action=='has_hit' or action=='shield_rate' then
   local key=...
   local hit=pending[actor_key(key)]
   if action=='has_hit' then return hit~=nil end
   if hit then
    local ok,pct=pcall(shield_percent,hit.target)
    if ok then return pct end
   end
   return
  end
""", """  if action=='shield_rate' and laishi then
   local ok,pct=pcall(shield_percent,...)
   if ok then return pct end
   return
  end
  if not logging then return end
  if action=='has_hit' then
   local key=...
   return pending[actor_key(key)]~=nil
  end
""")
    source = edit_source(source, '   hit.element_dodge,hit.element_dodged=e.log_dodge,e.log_dodged\n',
                         '   hit.element_dodge,hit.element_dodged=e.log_dodge,e.log_dodged\n'
                         '   hit.resist_units,hit.element_scale=e.log_resist_units,e.log_element_scale\n')
    source = edit_source(source, """          '减伤前基础',hit.damage_order and hit.roll,'百分比减伤率',ordered.rate,
          '基础减伤后',ordered.main,'附伤减伤后',ordered.added,
""", """          '减伤前基础',hit.damage_order and hit.roll,'魔法盾减免百分比',ordered.shield_pct or hit.shield_pct,
          '魔法盾减伤后基础',ordered.main,'魔法盾减伤后附伤',ordered.added,
""")
    source = edit_source(source, "'目标元素抗性',hit.element_resist,\n",
                         "'目标元素抗性',hit.element_resist,'目标元素抗性换算值',hit.resist_units,\n")
    source = edit_source(source, """          '元素伤害差值',hit.element,'弱元素系数',hit.weak,'元素减伤系数',hit.resist,
          '元素对伤害净影响',hit.element_net,'防御元素结算后',hit.after_defense,
""", """          '本次元素附伤',hit.element,'附伤元素倍率',hit.element_scale,
          '弱元素系数',not hit.damage_order and hit.weak or nil,'元素整体倍率',hit.resist,
          '元素对伤害净影响',hit.element_net,'防御元素结算后',ordered.after_defense or hit.after_defense,
          '其他减伤百分比',ordered.other_pct,'其他减伤扣除',ordered.other_loss,'其他减伤后',ordered.final,
""")
    source = edit_source(source, "          '魔法盾减免百分比',ordered.shield_pct or hit.shield_pct,'护盾吸收',",
                         "          '护盾吸收',")
    for marker in ('[boot] v=1.483', '[save_ready] v=1.483', "' v=1.483 mode='",
                   '-- Guimeng v1.483 runtime helper', '[归梦战斗日志] v1.483'):
        source = edit_source(source, marker, marker.replace('1.483', '1.484'))
    return source


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build(parser.parse_args().out, base_path=BASE, base_sha=BASE_SHA,
          old=OLD, new=NEW, edit=edit_runtime, edit_database=patch_monster_attacks)
