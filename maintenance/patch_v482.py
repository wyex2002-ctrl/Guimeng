"""Apply normal-hit mitigation before elemental factors and flat defense."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v139 import abc, ad, gcid
from patch_v392 import ELEMENT, Hooks, edit_source, lua_file
from patch_v397_test import build
from patch_v473 import finish_hook, route
from patch_v474 import observe
from patch_v481 import HERE, OUTPUT as BASE
from register_gaps_v406 import Flow, captures, repair
from resource_tools import numbers


BASE_SHA = '36a0b5327555c1db73724647f256088c6aec1f181323133ddf0325d8888ba79e'
OLD, NEW = b'1.481', b'1.482'
OUTPUT = HERE / 'game_v482.res'


def script_damage(db):
    # The registered native templates share the same physical/magic formula.
    ref = db.protos[4120]
    assert sum(p.bc == ref.bc and p.kgc == ref.kgc for p in db.protos) == 302

    for index, name, pc, reg, next_step in (
        (282, 'hero', 601, 50, 698),
        (18046, 'merc', 813, 51, 918),
    ):
        p = db.protos[index]
        assert p.bc[pc] == ad('KSTR', reg+1, gcid(p, 'calculate')), name
        assert p.bc[pc+7] == abc('CALL', reg, 2, 7)
        h = Hooks(p)
        h.edits[pc] = [ad('KSTR', reg+1, gcid(p, 'normal_damage'))]
        h.edits[pc+7] = [abc('CALL', reg, 3, 7)]
        # The existing early exit precedes mitigation. Preserve eligibility for
        # on-hit effects when a previously eligible hit is now reduced to zero.
        h.edits[pc+11] = [ad('IST', 0, reg+1), 0, p.bc[pc+11]]
        h.branches += [(pc+11, 1, next_step, reg+2), (pc+11, 2, pc+13, reg)]
        finish_hook(db, h)

    reference = db.protos[10334].bc
    actors = [p for p in db.protos if p.bc == reference]
    assert len(actors) == 247
    assert numbers(db.protos[10334])[0][4] == 1.5
    masks = captures(db)
    for p in actors:
        assert p.bc[563] == ad('KSTR', 45, gcid(p, 'calculate'))
        assert p.bc[570] == abc('CALL', 44, 2, 7)
        assert p.bc[588] == abc('MULVV', 22, 6, 16)
        assert p.bc[686] == abc('MULVN', 22, 6, 4)
        assert p.bc[689] == abc('ADDVV', 6, 21, 22)
        h = Hooks(p)
        h.edits[563] = [ad('KSTR', 45, gcid(p, 'normal_damage'))]
        h.edits[570] = [ad('MOV', 51, 16), abc('CALL', 44, 3, 8)]
        # Skip the old mitigation observer and multiplication only when the
        # normal-hit helper handled this calculation. Retain native flooring.
        h.edits[574] = [ad('ISEQP', 45, 0), 0, ad('KSHORT', 16, 1), 0]
        h.branches += [(574, 1, 576, 45), (574, 3, 586, 45)]
        observe(h, 671, 'script_pre', None, 0, 6)
        observe(h, 689, 'monster_crit', None, 0, 21, 22)
        result, _, jumps, gaps = repair(h.finish(), masks[p.idx])
        flow = Flow(result, masks[p.idx])
        assert not jumps and not gaps and not list(flow.gaps(flow.missing(recorder=False))), p.idx
        db.protos[p.idx] = result


def native_events(module):
    p = module.protos[44]
    assert p.bc[423:426] == [abc('SUBVV', 8, 21, 25), abc('SUBVV', 9, 22, 26), abc('ADDVV', 14, 8, 9)]
    assert p.bc[728] == abc('MULVV', 22, 14, 3)
    h = Hooks(p, extra=16)
    route(h, 423, ELEMENT, 'native_channels', (0, 1, 21, 22, 25, 26, 3), 14, 731)
    route(h, 726, ELEMENT, 'native_stats', (0, 1, 21, 23, 3), 14, 731)
    finish_hook(module, h)


def native_hero(module):
    p = module.protos[29]
    assert p.bc[573] == abc('TGETS', 17, 8, gcid(p, '伤害计算'))
    assert p.bc[594] == abc('MULVV', 19, 17, 3)
    h = Hooks(p, extra=16)
    route(h, 573, ELEMENT, 'native_stats', (0, 1, 13, 14, 3), 17, 597)
    finish_hook(module, h)


def periodic_attacks(module):
    p = module.protos[5]
    assert p.bc[318] == abc('TGETS', 8, 8, gcid(p, '发生伤害'))
    assert p.bc[330] == abc('CALL', 8, 1, 9)
    h = Hooks(p, extra=16)
    # A bound status can re-enter the normal attack callbacks. Preserve that
    # original periodic resolution as well as direct HP-loss ticks.
    code = h.call(330, ELEMENT, 'periodic_skill', tuple(range(8, 17)), results=0, fallback=False)
    h.add(330, code + [0], jumps=((len(code), 331, h.scratch),), no_result_fallback=False)
    finish_hook(module, h)


def edit_runtime(source):
    source = edit_source(source, " local function calculate(ctx,base,defense,magic,bypass)\n",
        lua_file('damage_order_v482.lua').decode('gbk') +
        "\n local function calculate(ctx,base,defense,magic,bypass,remaining)\n")
    source = edit_source(source, "  if ctx.physical and ctx.delta>0 then\n   local m=number(magic)\n",
        """  local m
  if ctx.physical and ctx.delta>0 then
   m=number(magic)
""")
    source = edit_source(source,
        "   local result=(math.max(0,base-defense)+math.max(0,ctx.delta-m))*ctx.weak*ctx.factor\n",
        """  end
  if remaining~=nil then
   if bypass==2 or ctx.ignore then defense=0 end
   local element_factor=ctx.weak*ctx.factor
   local result,main,added,main_ready,added_ready=damage_channels(base,ctx.delta,defense,m,remaining,element_factor)
   local log=S.__gm_combat_log_v474
   if log('has_hit',ctx.log_target) then
    local trace=trace_damage(ctx.log_target,base,ctx.delta,defense,m,remaining,element_factor,result,main,added,main_ready,added_ready)
    if ctx.log_key then trace.element_net=result-damage_channels(base,0,defense,nil,remaining,1) end
    log('element',ctx.log_side,ctx.log_target,base,defense,m,result,ctx,bypass,trace)
   end
   local previous=math.max(0,base+ctx.delta-defense)
   if m~=nil then previous=math.max(0,base-defense)+math.max(0,ctx.delta-m) end
   return result, result>0 or previous*element_factor>0
  end
  if m~=nil then
   local result=(math.max(0,base-defense)+math.max(0,ctx.delta-m))*ctx.weak*ctx.factor
""")
    source = edit_source(source, "  if action=='hit' then return hit(a,b,c,d,e,...) end\n",
        "  if action=='hit' then return hit(a,b,c,d,e,...) end\n"
        "  if action=='periodic_skill' then return periodic_skill(a,b,c,d,e,...) end\n")
    source = edit_source(source, "  if action=='calculate' then return calculate(a,b,c,d,e) end\n",
        """  if action=='normal_damage' then
   if type(a)~='table' then return nil end
   if periodic_skill_depth>0 then return calculate(a,b,c,d,e) end
   local remaining=...
   local incoming=remaining~=nil
   if not incoming then remaining=1-math.max(0,number(a.target.伤害减免))/100 end
   local damage,eligible=calculate(a,b,c,d,e,remaining)
   return damage,incoming or eligible
  end
  if action=='native_channels' then return native_damage(a,b,c,d,e,...) end
  if action=='native_stats' then
   if type(c)~='table' or type(d)~='table' then return nil end
   return native_damage(a,b,c.物理伤害,c.魔法伤害,d.物理防御,d.魔法防御,e,d.伤害减免)
  end
  if action=='calculate' then return calculate(a,b,c,d,e) end
""")
    source = edit_source(source,
        "   if e.log_key then hit.element_net=d-math.max(0,a-b) end\n",
        "   hit.damage_order=g\n"
        "   if e.log_key then hit.element_net=g and g.element_net or d-math.max(0,a-b) end\n")
    source = edit_source(source,
        "  elseif action=='reduction' then\n   hit.before_reduce,hit.reduce=a,b\n",
        """  elseif action=='native_order' then
   hit.roll,hit.native_magic,hit.defense,hit.magic_defense,hit.after_defense=a,b,c,d,e
   hit.damage_order,hit.skill_scale=f,g
   hit.defense_kind='物防与魔防'
  elseif action=='reduction' then
   hit.before_reduce,hit.reduce=a,b
""")
    source = edit_source(source, "  elseif action=='script_crit' then",
        "  elseif action=='monster_crit' then\n"
        "   hit.crit_percent,hit.crit_bonus,hit.after_crit=150,b,a+b\n"
        "  elseif action=='script_crit' then")
    source = edit_source(source, "'暴击倍率百分比',hit.crit_percent,'暴击后',hit.after_crit,",
                         "'暴击倍率百分比',hit.crit_percent,'暴击固定加伤',hit.crit_bonus,'暴击后',hit.after_crit,")
    source = edit_source(source, "  local outcome=amount==-1 and '未命中' or (crit and '暴击' or '普通')\n",
        "  local ordered=hit.damage_order or {}\n"
        "  local outcome=amount==-1 and '未命中' or (crit and '暴击' or '普通')\n")
    source = edit_source(source,
        "          '防御前',hit.roll,'防御类型',hit.defense_kind,",
        """          '减伤前基础',hit.damage_order and hit.roll,'百分比减伤率',ordered.rate,
          '基础减伤后',ordered.main,'附伤减伤后',ordered.added,
          '元素乘区后基础',ordered.main_ready,'元素乘区后附伤',ordered.added_ready,
          '防御前',ordered.main_ready and ordered.main_ready+(ordered.added_ready or 0) or hit.roll,
          '防御类型',hit.defense_kind,""")
    source = edit_source(source,
        "          '魔法盾减免百分比',hit.shield_pct,'护盾吸收',hit.shield,",
        "          '魔法盾减免百分比',ordered.shield_pct or hit.shield_pct,'护盾吸收',ordered.shield or hit.shield,")
    source = edit_source(source, """  if (side(source) or side(target)) and type(target)=='table' then
   pending[actor_key(target)]={source=actor_key(source),role=side(source),target=target,skill=skill}
  end
""", """  if type(target)~='table' then return end
  local source_id,target_id=actor_key(source),actor_key(target)
  local role=side(source)
  if role or side(target) or (type(source_id)=='number' and type(target_id)=='number') then
   pending[target_id]={source=source_id,role=role,target=target,skill=skill}
  end
""")
    source = edit_source(source, """  if not (side(source) or side(target)) then return end
  local key=actor_key(target)
  local context=not periodic and pending[key]
  if context and context.source==actor_key(source) then pending[key]=nil else context={} end
""", """  local key=actor_key(target)
  local context=not periodic and pending[key]
  if context and context.source==actor_key(source) then pending[key]=nil else context=nil end
  if not (side(source) or side(target) or (context and context.damage_order)) then return end
  context=context or {}
""")
    source = edit_source(source, "  if action=='cast_hero' then", """  if action=='has_hit' or action=='shield_rate' then
   local key=...
   local hit=pending[actor_key(key)]
   if action=='has_hit' then return hit~=nil end
   if hit then
    local ok,pct=pcall(shield_percent,hit.target)
    if ok then return pct end
   end
   return
  end
  if action=='cast_hero' then""")
    for marker in ('[boot] v=1.481', '[save_ready] v=1.481', "' v=1.481 mode='",
                   '-- Guimeng v1.481 runtime helper', '[归梦战斗日志] v1.481'):
        source = edit_source(source, marker, marker.replace('1.481', '1.482'))
    return source


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build(parser.parse_args().out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW,
          edit=edit_runtime, edit_database=script_damage,
          edit_native={22: native_events, 26: native_hero, 40: periodic_attacks})
