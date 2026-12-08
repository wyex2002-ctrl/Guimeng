"""Export combat tracing to the native script sandbox and log spell/status settlement."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v139 import abc, ad, gcid
from patch_v289 import splice
from patch_v392 import Hooks, edit_source, lua_file
from patch_v397_test import build
from patch_v473 import finish_hook
from patch_v474 import LOGGER, observe
from patch_v476 import HERE, OUTPUT as BASE


BASE_SHA = '3a2d93b866e041b3e2ed32b705f36043263c0778de8a852e9488eed8eea91be7'
OLD, NEW = b'1.476', b'1.477'
OUTPUT = HERE / 'game_v477.res'


def export_logger(system):
    p = system.protos[421]
    assert p.bc[598] == ad('GGET', 11, gcid(p, 'pairs'))
    assert p.bc[597] == abc('TSETS', 13, 12, gcid(p, '__gm_bot_combat_xp_v455'))
    key = gcid(p, LOGGER)
    assert key < 256
    system.protos[421] = splice(p, {598: [abc('TGETS', 13, 11, key), abc('TSETS', 13, 12, key), p.bc[598]]})


def native_damage(module, index, pc, source_stats, target_stats):
    p = module.protos[index]
    assert p.bc[pc] == abc('TGETS', 26 if index == 44 else 17, 10 if index == 44 else 8, gcid(p, '伤害计算'))
    hook = Hooks(p)
    observe(hook, pc, 'native_inputs', 0, 1, source_stats, target_stats)
    finish_hook(module, hook)


def patch_hero(module):
    native_damage(module, 29, 563, 13, 14)
    p = module.protos[55]
    assert p.bc[627] == abc('CALL', 19, 1, 3)
    assert p.bc[628] == abc('TGETS', 19, 13, gcid(p, '对象'))
    hook = Hooks(p)
    observe(hook, 628, 'cast_hero', 0, 1, 13, 15, 16)
    finish_hook(module, hook)


def patch_events(module):
    native_damage(module, 44, 690, 21, 23)
    p = module.protos[53]
    assert p.bc[451] == ad('UCLO', 0, 32768)
    assert p.bc[452] == ad('RET1', 23, 2)
    hook = Hooks(p)
    observe(hook, 451, 'cast_event', 2, 1, 23)
    finish_hook(module, hook)


def patch_status(module):
    p = module.protos[20]
    assert p.bc[935] == ad('RET1', 7, 2)
    hook = Hooks(p)
    observe(hook, 935, 'status_applied', 5)
    finish_hook(module, hook)


def edit_runtime(source):
    anchor = ' local function periodic_restore(key,original,buff,target,amount,limit)\n'
    source = edit_source(source, anchor, lua_file('combat_magic_v477.lua').decode('gbk') + '\n' + anchor)
    source = edit_source(source, "  if action=='start' then pcall(start,...)\n",
                         "  if action=='start' then pcall(start,...)\n"
                         "  elseif action=='cast_hero' then pcall(cast_hero,...)\n"
                         "  elseif action=='cast_event' then pcall(cast_event,...)\n"
                         "  elseif action=='status_applied' then pcall(status_applied,...)\n")
    source = edit_source(source, "  elseif action=='pierce_roll' then\n   hit.pierce_roll,hit.pierce_threshold,hit.pierce_resist=a,b,c\n",
                         "  elseif action=='pierce_roll' then\n"
                         "   hit.pierce_roll,hit.pierce_threshold,hit.pierce_resist=a,string.format('%.17g',b),c\n"
                         "   hit.pierce_comparison=a>=b and '未触发' or '触发'\n"
                         "  elseif action=='native_inputs' then\n"
                         "   hit.native_phys,hit.native_magic=read(a,'物理伤害'),read(a,'魔法伤害')\n"
                         "   hit.native_def,hit.native_mdef=read(b,'物理防御'),read(b,'魔法防御')\n")
    source = edit_source(source,
                         "'破防判定阈值',hit.pierce_threshold,'目标破防抵抗',hit.pierce_resist,\n",
                         "'破防判定阈值',hit.pierce_threshold,'目标破防抵抗',hit.pierce_resist,'掷点判定',hit.pierce_comparison,\n")
    source = edit_source(source, "          '技能结算基值',hit.base,'技能系数',hit.skill_scale,",
                         "          '技能物伤参数',hit.native_phys,'技能魔伤参数',hit.native_magic,\n"
                         "          '目标物防参数',hit.native_def,'目标魔防参数',hit.native_mdef,\n"
                         "          '技能结算基值',hit.base,'技能系数',hit.skill_scale,")
    source = edit_source(source, "'目标减伤属性',hit.mitigation,'护盾吸收',hit.shield,",
                         "'目标减伤属性',hit.mitigation,'目标防护状态',hit.defensive_states,\n"
                         "          '魔法盾减免百分比',hit.shield_pct,'护盾吸收',hit.shield,")
    source = edit_source(source, ' local function hit_snapshot(source,target)\n',
                         lua_file('combat_defenses_v477.lua').decode('gbk') + '\n'
                         ' local function hit_snapshot(source,target)\n')
    source = edit_source(source, "  context.mitigation=value(target,'伤害减免')\n",
                         "  context.mitigation=value(target,'伤害减免')\n"
                         '  context.defensive_states=defensive_states(target)\n')
    source = edit_source(source, '   local shield=math.min(total,shield_percent(target))\n',
                         '   local shield=math.min(total,shield_percent(target))\n   if shield>0 then hit.shield_pct=shield end\n')
    source = edit_source(source, '   local shield=shield_percent(target)\n',
                         '   local shield=shield_percent(target)\n   if shield>0 then hit.shield_pct=shield end\n')
    for marker in ('[boot] v=1.476', '[save_ready] v=1.476', "' v=1.476 mode='",
                   '-- Guimeng v1.476 runtime helper', '[归梦战斗日志] v1.476'):
        source = edit_source(source, marker, marker.replace('1.476', '1.477'))
    return source


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build(parser.parse_args().out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW,
          edit=edit_runtime, edit_system=export_logger, edit_native={22:patch_events,26:patch_hero,40:patch_status})
