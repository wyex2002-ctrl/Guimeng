"""Turn the existing Laishi on-hit recovery stat into post-mitigation lifesteal."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v139 import abc, ad, gcid
from patch_v392 import AFFIX, Hooks, edit_source, lua_file
from patch_v397_test import build
from patch_v473 import finish_hook, route
from patch_v474 import LOGGER
from patch_v478 import HERE, OUTPUT as BASE


BASE_SHA = 'fa8efba2be2aeacfe97fc56ef36e922a0826360e137a4785103baa8b7610d141'
OLD, NEW = b'1.478', b'1.479'
OUTPUT = HERE / 'game_v479.res'
STAT = '击中回血'


def patch_database(db):
    for index, pc, role, base, points, nargs in (
        (282, 663, 'hero', 22, 23, 3),
        (18046, 893, 'merc', 21, 24, 4),
    ):
        p = db.protos[index]
        assert p.bc[pc] == abc('CALL', base, 1, nargs)
        hook = Hooks(p)
        code = hook.call(pc, LOGGER, 'queue_lifesteal', (role, 0, points))
        r = hook.scratch
        # Keep all the original eligibility gates and the following mana recovery.
        hook.add(pc, code + [0], jumps=((len(code) - 1, (pc, len(code) + 1), r),
                                        (len(code), pc + 1, r)), no_result_fallback=False)
        finish_hook(db, hook)

    for index, pc, lookup, key, dest in (
        (196, 822, 821, 6, 7),  # Drop generation, before applying the tier.
        (275, 163, 162, 8, 9),  # Forge maximum.
        (278, 882, 881, 10, 9),  # Quality upgrade.
        (321, 1450, 1449, STAT, 12),  # Tooltip maximum.
    ):
        p = db.protos[index]
        if isinstance(key, str):
            assert p.bc[lookup] == abc('TGETS', dest, 6, gcid(p, STAT))
        else:
            table = {196: 12, 275: 10, 278: 9}[index]
            assert p.bc[lookup] == abc('TGETV', dest, table, key)
        hook = Hooks(p)
        route(hook, pc, AFFIX, 'lifesteal_coefficient', (key,), dest)
        if index == 321:
            label = '\n#md#c(-5385052)击中生命恢复+'
            assert p.bc[1442] == ad('KSTR', 9, gcid(p, label))
            route(hook, 1442, AFFIX, 'lifesteal_label', (), 9, 1443)
        finish_hook(db, hook)


def patch_events(module):
    p = module.protos[56]
    assert p.bc[263] == ad('MOV', 59, 16)
    assert p.bc[265] == abc('CALL', 56, 1, 4)
    assert p.bc[288] == abc('TSETS', 16, 15, gcid(p, 'hp'))
    hook = Hooks(p)
    # Use the original hit's HP write and death path, after all defender callbacks.
    hook.edits[263] = [p.bc[263], ad('MOV', 60, 1)]
    hook.edits[265] = [abc('CALL', 56, 2, 5), ad('ISEQP', 56, 0), 0, ad('MOV', 16, 56)]
    hook.branches.append((265, 2, 266, 56))
    finish_hook(module, hook)


def edit_runtime(source):
    source = edit_source(source, "  elseif action=='generation_rank' then\n",
        """  elseif action=='lifesteal_coefficient' and a=='击中回血' then
   return 0.125
  elseif action=='lifesteal_label' then
   return '\\n#md#c(-5385052)吸血+'
  elseif action=='generation_rank' then
""")
    source = edit_source(source, ' local function hit_snapshot(source,target)\n',
                         ' local function hit_snapshot(source,target,periodic)\n')
    source = edit_source(source, '  local context=pending[key]\n',
                         '  local context=not periodic and pending[key]\n')
    source = edit_source(source, """  local outcome=amount==-1""",
        """  if hit.leech_loss then
   if lost then lost=math.max(0,lost-hit.leech_loss) end
   if after then after=after+hit.leech_loss end
  end
  local outcome=amount==-1""")
    original = (HERE / 'combat_log_v475.lua').read_text(encoding='utf-8-sig')
    recovery_value = original[original.index(' local function recover_value'):original.index(' local function recovery_start')]
    source = edit_source(source, recovery_value, '')
    source = edit_source(source, " local function apply_hit(original,skill,target,source,amount,crit,periodic,status,item,...)\n",
        recovery_value + lua_file('lifesteal_v479.lua').decode('gbk') + """
 local function apply_hit(original,skill,target,source,amount,crit,periodic,status,item,logging,...)
""")
    source = edit_source(source, """  local ok,hit=pcall(hit_snapshot,source,target)
  if not ok or not hit then return original(target,source,amount,crit,...) end
  hit.periodic,hit.status,hit.item=periodic,status,item
  local key=actor_key(target)
  local prior=active[key]
  active[key]=hit
  original(target,source,amount,crit,...)
  active[key]=prior
  pcall(hit_record,hit,skill,target,source,amount,crit)
 end
 local function health_loss(target,level)
  local hit=active[actor_key(target)]
  if hit then hit.overkill=math.max(0,-level) end
 end
""", """  local key=actor_key(target)
  local hit
  if logging then
   local ok,snapshot=pcall(hit_snapshot,source,target,periodic)
   if ok then hit=snapshot end
  elseif not periodic then
   hit=pending[key]
   if hit and hit.source==actor_key(source) then pending[key]=nil else hit=nil end
  end
  if not hit then return original(target,source,amount,crit,...) end
  hit.periodic,hit.status,hit.item=periodic,status,item
  if not periodic and amount>=0 and hit.leech_points and hit.leech_points>0 then
   hit.leech_percent=crit and hit.crit_percent or 100
   hit.leech_damage=math.ceil(hit.leech_points*hit.leech_percent/100)
  end
  local prior=active[key]
  active[key]=hit
  original(target,source,amount,crit,...)
  active[key]=prior
  if logging then pcall(hit_record,hit,skill,target,source,amount,crit) end
  if hit.leech_loss~=nil then
   local previous=hints[hit.role]
   hints[hit.role]='吸血'
   local healed=heal_lifesteal(hit)
   hints[hit.role]=previous
   if logging then pcall(record_lifesteal,hit,skill,target,source,healed) end
  end
 end
 local function health_loss(target,level,source)
  local hit=active[actor_key(target)]
  if not hit then return end
  hit.overkill=math.max(0,-level)
  if source then return settle_lifesteal(hit,source,level) end
 end
""")
    source = edit_source(source, """  if type(requested)~='number' or requested<=0 then return end
""", """  if hint=='吸血' or type(requested)~='number' or requested<=0 then return end
""")
    source = edit_source(source, """  if disabled then return end
  if next(pending) then pending={} end
""", """  if next(pending) then pending={} end
  if disabled then return end
""")
    source = edit_source(source, """  local logging=not disabled and is_laishi()
  if action=='apply_hit' then
   local original,skill,target,source,amount,crit=...
   if not logging then return original(target,source,amount,crit,select(7,...)) end
   return apply_hit(original,skill,target,source,amount,crit,false,nil,nil,select(7,...))
""", """  local laishi=is_laishi()
  local logging=not disabled and laishi
  if action=='apply_hit' then
   local original,skill,target,source,amount,crit=...
   if not laishi then return original(target,source,amount,crit,select(7,...)) end
   return apply_hit(original,skill,target,source,amount,crit,false,nil,nil,logging,select(7,...))
  elseif laishi then
   if action=='queue_lifesteal' then return queue_lifesteal(...) end
   if action=='start' then pcall(start,...); return end
   if action=='health_loss' then return health_loss(...) end
   if not logging and (action=='script_crit' or action=='native_crit') then pcall(stage,action,...); return end
""")
    # Keep other dispatch branches independent of story-gated lifesteal actions.
    source = edit_source(source, """  elseif action=='periodic_damage' then
   local original,buff,target,source,amount,crit=...
""", """  end
  if action=='periodic_damage' then
   local original,buff,target,source,amount,crit=...
""")
    source = edit_source(source, "true,status,item,select(7,...))", "true,status,item,logging,select(7,...))")
    source = edit_source(source, """  if action=='start' then pcall(start,...)
  elseif action=='cast_hero' then""", """  if action=='cast_hero' then""")
    source = edit_source(source, "  elseif action=='health_loss' then pcall(health_loss,...)\n", '')
    source = edit_source(source, "  text=replace_plain_v311(text,'攻击元素：全属性+','攻击元素强化:+')\n",
        "  text=replace_plain_v311(text,'攻击元素：全属性+','攻击元素强化:+')\n"
        "  if is_laishi() then text=replace_plain_v311(text,'击中生命恢复+','吸血+') end\n")
    for marker in ('[boot] v=1.478', '[save_ready] v=1.478', "' v=1.478 mode='",
                   '-- Guimeng v1.478 runtime helper', '[归梦战斗日志] v1.478'):
        source = edit_source(source, marker, marker.replace('1.478', '1.479'))
    return source


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build(parser.parse_args().out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW,
          edit=edit_runtime, edit_database=patch_database, edit_native={22: patch_events})
