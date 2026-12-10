"""Keep the native near thrust and route the second cell into true damage."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v139 import abc, ad, gcid
from patch_v392 import ELEMENT, Hooks, edit_source, lua_file
from patch_v397_test import build
from patch_v473 import finish_hook, route
from patch_v489 import HERE, OUTPUT as BASE


BASE_SHA = '548345fef4c3ec2facb8ef9548f51ec87412692e13dee0ed98dcc293c592be2a'
OLD, NEW = b'1.489', b'1.490'
OUTPUT = HERE / 'game_v490.res'


def patch_hero(module):
    p = module.protos[51]
    assert p.bc[0] == ad('TNEW', 0, 0)
    assert p.bc[52] == ad('UGET', 8, 0)
    hook = Hooks(p)
    code = hook.call(0, ELEMENT, 'cisha_prepare', (None,), results=0, fallback=False)
    code[4] = ad('UGET', hook.scratch + 2, 0)
    hook.add(0, code, no_result_fallback=False)
    finish_hook(module, hook)


def patch_database(db):
    p = db.protos[282]
    assert p.bc[186] == ad('GGET', 50, gcid(p, ELEMENT))
    assert p.bc[295] == ad('KSHORT', 11, 0)
    assert p.bc[433:435] == [abc('MULVV', 22, 15, 10), abc('MULVV', 15, 22, 2)]
    assert p.bc[759] == ad('GGET', 82, gcid(p, '__gm_combat_log_v474'))
    hook = Hooks(p)
    route(hook, 186, ELEMENT, 'cisha_far', (0,), 20, 295)
    # Keep the original hit roll, skill-scaled attack and critical path.
    # The second cell skips the ordinary damage and mitigation block entirely.
    pc = 435
    r = hook.scratch
    code = hook.call(pc, ELEMENT, 'cisha_damage', (0, 15))
    missing = len(code) - 1
    code += [ad('MOV', 14, r), ad('KSHORT', 17, 0), 0]
    hook.add(pc, code, jumps=((missing, (pc, len(code)), r), (len(code) - 1, 759, r)),
             no_result_fallback=False)
    finish_hook(db, hook)


def edit_runtime(source):
    hit_start = ' local function hit(instance,fn,source,target,skill,ratio,extra,token,original)\n'
    source = edit_source(source, hit_start, lua_file('cisha_v490.lua').decode('gbk') + hit_start)
    source = edit_source(source, '  local old=activated\n  local shot=snapshots[instance]\n',
                         '  local old,previous_cisha=activated,cisha_hit\n'
                         '  local cast=cisha_casts[instance]\n'
                         '  cisha_hit=cast and cast[target]\n'
                         "  if cisha_hit then skill=cisha_hit.grid==1 and '普通攻击' or '刺杀剑术' end\n"
                         '  local shot=snapshots[instance]\n')
    source = edit_source(source, '  activated=old\n  if not ok then error(result,0) end\n',
                         '  activated,cisha_hit=old,previous_cisha\n  if not ok then error(result,0) end\n')
    source = edit_source(source, "  if action=='monster_resistance_template' then return monster_template(a,b) end\n",
                         """  if action=='cisha_prepare' then return prepare_cisha(a) end
  if action=='cisha_context' and cisha_hit and cisha_hit.target==a then return cisha_hit end
  if (action=='cisha_far' or action=='cisha_damage') and cisha_hit and cisha_hit.grid==2 and cisha_hit.target.id==a then
   if action=='cisha_far' then return true end
   S.__gm_combat_log_v474('cisha_true','hero',a,b)
   return b
  end
  if action=='monster_resistance_template' then return monster_template(a,b) end
""")
    source = edit_source(source, '   pending[target_id]={source=source_id,role=role,target=target,skill=skill}\n',
                         "   pending[target_id]={source=source_id,role=role,target=target,skill=skill,\n"
                         "                       cisha=role=='hero' and S.__gm_element_v392('cisha_context',target) or nil}\n")
    source = edit_source(source, "  elseif action=='native_base' then hit.base,hit.skill_scale=a,b\n",
                         "  elseif action=='cisha_true' then\n"
                         "   hit.roll,hit.pierce,hit.pierce_roll,hit.pierce_threshold,hit.pierce_resist=a,nil,nil,nil,nil\n"
                         "   hit.pierce_comparison,hit.pierce_note=nil,nil\n"
                         "  elseif action=='native_base' then hit.base,hit.skill_scale=a,b\n")
    source = edit_source(source, '  local ordered=hit.damage_order or {}\n',
                         '  local ordered=hit.damage_order or {}\n'
                         '  local grid=hit.cisha and hit.cisha.grid\n'
                         '  local is_true=grid==2\n')
    source = edit_source(source, "          '状态',hit.status,'药水或道具',hit.item,'结果',outcome,\n",
                         "          '状态',hit.status,'药水或道具',hit.item,'结果',outcome,\n"
                         "          '刺杀格位',grid,'伤害类型',grid and (is_true and '真实伤害' or '普通结算'),\n"
                         "          '真伤',is_true and amount>=0 and amount or nil,\n")
    source = edit_source(source, "          '吸血点数',hit.leech_points,'暴击倍率百分比',hit.leech_percent,\n",
                         "          '刺杀格位',hit.cisha and hit.cisha.grid,'吸血点数',hit.leech_points,\n"
                         "          '暴击倍率百分比',hit.leech_percent,\n")
    source = edit_source(source, '  hit.periodic,hit.status,hit.item=periodic,status,item\n',
                         """  hit.periodic,hit.status,hit.item=periodic,status,item
  if hit.cisha then
   skill='刺杀剑术'
   local U=get_U()
   hit.leech_points=not hit.cisha.cast.leeched and U and finite(U.主角击中回血) or nil
  end
""")
    source = edit_source(source, '  if source then return settle_lifesteal(hit,source,level) end\n',
                         """  if source then
   if hit.cisha and hit.source==actor_key(source) then hit.cisha.cast.leeched=true end
   return settle_lifesteal(hit,source,level)
  end
""")
    for marker in ('[boot] v=1.489', '[save_ready] v=1.489', "' v=1.489 mode='",
                   '-- Guimeng v1.489 runtime helper', '[归梦战斗日志] v1.489'):
        source = edit_source(source, marker, marker.replace('1.489', '1.490'))
    return source


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    args = parser.parse_args()
    build(args.out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW,
          edit=edit_runtime, edit_database=patch_database, edit_native={26: patch_hero})
