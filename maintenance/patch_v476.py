"""Join scripted critical calculations to the native hit using the target ID."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v139 import OPS, ad
from patch_v392 import Hooks, edit_source
from patch_v397_test import build
from patch_v473 import finish_hook
from patch_v474 import observe
from patch_v475 import HERE, OUTPUT as BASE
from register_gaps_v406 import Flow, captures, repair


BASE_SHA = 'e38aaa5efea5532f878716c020d0a8298e78c6234a480a6a81fed6812507210f'
OLD, NEW = b'1.475', b'1.476'
OUTPUT = HERE / 'game_v476.res'


def patch_database(module):
    # R0 is the target ID passed to both scripted callbacks. R3 is its public proxy.
    for index, side, roll, threshold, resistance, operands in (
        (282, 'hero', 375, 22, 24, ((629, 85), (687, 85), (714, 71))),
        (18046, 'merc', 579, 21, 23, ((849, 86), (911, 86), (967, 72))),
    ):
        p = module.protos[index]
        hook = Hooks(p)
        for pc, destination in operands:
            assert p.bc[pc] == ad('MOV', destination, 3), (index, pc)
            hook.edits[pc] = [ad('MOV', destination, 0)]
        assert p.bc[roll] == ad('ISGE', 11, threshold)
        observe(hook, roll, 'pierce_roll', side, 0, 11, threshold, resistance)
        finish_hook(module, hook)

    reference = module.protos[10334]
    monsters = [p for p in module.protos if p.bc == reference.bc]
    assert len(monsters) == 247
    captured = captures(module)
    for p in monsters:
        assert p.bc[534] == ad('ISGE', 21, 22)
        assert OPS[p.bc[533] & 255] == 'MULVN'
        hook = Hooks(p)
        observe(hook, 534, 'pierce_roll', None, 0, 21, 22, 11)
        result, _, jumps, gaps = repair(hook.finish(), captured[p.idx])
        flow = Flow(result, captured[p.idx])
        assert not jumps and not gaps and not list(flow.gaps(flow.missing(recorder=False))), p.idx
        module.protos[p.idx] = result


def edit_runtime(source):
    source = edit_source(source, '  ctx.log_side,ctx.log_target=side,target\n',
                         '  ctx.log_side,ctx.log_target=side,id or target\n')
    source = edit_source(source,
                         '  if delta>0 and dodge>0 and g and g.取随机数(1,100)<dodge then delta,weak=0,1 end\n',
                         '  local dodged=delta>0 and dodge>0 and g and g.取随机数(1,100)<dodge\n'
                         '  ctx.log_key,ctx.log_points,ctx.log_resist=key,points,original\n'
                         '  ctx.log_dodge,ctx.log_dodged=dodge,dodged and 1 or 0\n'
                         '  if dodged then delta,weak=0,1 end\n')
    for magic in ('m', 'nil'):
        old=f"S.__gm_combat_log_v474('element',ctx.log_side,ctx.log_target,base,defense,{magic},ctx.delta,ctx.weak,ctx.factor,result)"
        new=f"S.__gm_combat_log_v474('element',ctx.log_side,ctx.log_target,base,defense,{magic},result,ctx,bypass)"
        source = edit_source(source, old, new)
    source = edit_source(source, '   pending[actor_key(target)]={source=actor_key(source),skill=skill}\n',
                         '   pending[actor_key(target)]={source=actor_key(source),role=side(source),target=target,skill=skill}\n')
    source = edit_source(source,
                         "  if source=='hero' or source=='merc' then source=actor(source) end\n"
                         "  if action=='incoming_reduce' then\n",
                         "  if action=='incoming_reduce' then\n")
    source = edit_source(source,
                         '  if not hit or (source~=nil and hit.source~=actor_key(source)) then return end\n',
                         "  if not hit then return end\n"
                         "  if source=='hero' or source=='merc' then\n"
                         "   if hit.role~=source then return end\n"
                         "  elseif source~=nil and hit.source~=actor_key(source) then return end\n"
                         '  target=hit.target\n')
    source = edit_source(source,
                         "  elseif action=='element' then\n"
                         '   hit.roll,hit.defense,hit.magic_defense,hit.element,hit.weak,hit.resist,hit.after_defense=a,b,c,d,e,f,g\n',
                         "  elseif action=='pierce_roll' then\n"
                         '   hit.pierce_roll,hit.pierce_threshold,hit.pierce_resist=a,b,c\n'
                         "  elseif action=='element' then\n"
                         '   hit.roll,hit.defense,hit.magic_defense,hit.after_defense=a,b,c,d\n'
                         '   hit.element,hit.weak,hit.resist=e.delta,e.weak,e.factor\n'
                         '   hit.element_key,hit.element_points,hit.element_resist=e.log_key,e.log_points,e.log_resist\n'
                         '   hit.element_dodge,hit.element_dodged=e.log_dodge,e.log_dodged\n'
                         '   if e.log_key then hit.element_net=d-math.max(0,a-b) end\n'
                         "   hit.defense_kind=e.physical and '物防' or '魔防'\n"
                         "   hit.pierce=e.ignore and '技能无视防御' or f==2 and '已触发' or '未触发'\n")
    source = edit_source(source, "          '状态',hit.status,'药水或道具',hit.item,'结果',outcome,\n",
                         "          '状态',hit.status,'药水或道具',hit.item,'结果',outcome,\n"
                         "          '暴击伤害',outcome=='暴击' and amount or nil,\n"
                         "          '暴击前',hit.before_crit,'暴击倍率百分比',hit.crit_percent,'暴击后',hit.after_crit,\n")
    source = edit_source(source,
                         "          '暴击前',hit.before_crit,'暴击倍率百分比',hit.crit_percent,'暴击后',hit.after_crit,\n"
                         "          '目标减伤属性'",
                         "          '目标减伤属性'")
    source = edit_source(source,
                         "          '防御前',hit.roll,'防御扣减参数',hit.defense,'魔防扣减参数',hit.magic_defense,\n"
                         "          '元素伤害差值',hit.element,'弱元素系数',hit.weak,'元素减伤系数',hit.resist,'防御元素结算后',hit.after_defense,\n",
                         "          '防御前',hit.roll,'防御类型',hit.defense_kind,'防御扣减参数',hit.defense,'魔防扣减参数',hit.magic_defense,\n"
                         "          '破防',hit.pierce,'破防掷点',hit.pierce_roll,'破防判定阈值',hit.pierce_threshold,'目标破防抵抗',hit.pierce_resist,\n"
                         "          '元素类型',hit.element_key,'攻击元素点数',hit.element_points,'目标元素抗性',hit.element_resist,\n"
                         "          '目标元素躲避',hit.element_dodge,'元素已被躲避',hit.element_dodged,\n"
                         "          '元素伤害差值',hit.element,'弱元素系数',hit.weak,'元素减伤系数',hit.resist,\n"
                         "          '元素对伤害净影响',hit.element_net,'防御元素结算后',hit.after_defense,\n")
    for marker in ('[boot] v=1.475', '[save_ready] v=1.475', "' v=1.475 mode='",
                   '-- Guimeng v1.475 runtime helper', '[归梦战斗日志] v1.475'):
        source = edit_source(source, marker, marker.replace('1.475', '1.476'))
    return source


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build(parser.parse_args().out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW,
          edit=edit_runtime, edit_database=patch_database)
