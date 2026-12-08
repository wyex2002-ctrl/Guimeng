"""Set additive Laishi critical damage and scale its equipment rolls by quality."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v139 import OPS, abc, ad, gcid
from patch_v289 import splice
from patch_v392 import AFFIX, ELEMENT, Hooks, edit_source
from patch_v397_test import build
from patch_v472 import HERE, OUTPUT as BASE
from register_gaps_v406 import Flow, captures, repair


BASE_SHA = '8bfe30d7618712f0c7d4bace26d476104f4c640a0a23dcbafdb2f2037e3e3e49'
OLD, NEW = b'1.472', b'1.473'
OUTPUT = HERE / 'game_v473.res'
CRIT = '暴击伤害'


def finish_hook(module, hook):
    proto = hook.proto
    captured = captures(module)[proto.idx]
    updated = splice(proto, hook.edits, hook.branches)
    updated, _, jumps, gaps = repair(updated, captured)
    flow = Flow(updated, captured)
    assert not jumps and not gaps and not list(flow.gaps(flow.missing(recorder=False))), proto.idx
    module.protos[proto.idx] = updated


def route(hook, pc, key, action, args, result, target=None):
    code = hook.call(pc, key, action, args)
    missing = len(code) - 1
    code += [ad('MOV', result, hook.scratch)]
    jumps = []
    if target is not None:
        jumps.append((len(code), target, hook.scratch))
        code.append(0)
    jumps.append((missing, (pc, len(code)), hook.scratch))
    hook.add(pc, code, jumps=jumps, no_result_fallback=False)


def patch_database(db):
    generator = db.protos[196]
    assert generator.bc[856] == ad('GGET', 12, gcid(generator, 'Gly独'))
    assert generator.bc[894] == ad('GGET', 22, gcid(generator, AFFIX))
    h = Hooks(generator)
    r = h.scratch
    code = h.call(856, AFFIX, 'crit_range', (0, 6, 1, 2), results=2)
    missing = len(code) - 1
    code += [ad('GGET', r + 2, gcid(generator, 'Gly独')),
             abc('TGETS', r + 2, r + 2, gcid(generator, '取随机数')),
             ad('MOV', r + 3, r), ad('MOV', r + 4, r + 1),
             abc('CALL', r + 2, 2, 3), ad('MOV', 7, r + 2), 0]
    h.add(856, code, jumps=((missing, (856, len(code)), r),
                            (len(code) - 1, 894, r)), no_result_fallback=False)
    finish_hook(db, h)

    forge = db.protos[275]
    assert forge.bc[196] == ad('GGET', 10, gcid(forge, 'math'))
    assert OPS[forge.bc[202] & 255] == 'JMP'
    h = Hooks(forge)
    route(h, 196, AFFIX, 'crit_limit', (1, 8), 10, 202)
    finish_hook(db, h)

    replace = db.protos[276]
    assert replace.bc[247] == abc('ADDVV', 9, 9, 10)
    assert replace.bc[276] == abc('TSETV', 9, 1, 7)
    h = Hooks(replace)
    route(h, 248, AFFIX, 'crit_value', (1, 7, 9), 9)
    finish_hook(db, h)

    tooltip = db.protos[321]
    assert tooltip.bc[1516] == ad('KSTR', 11, gcid(tooltip, CRIT))
    assert tooltip.bc[1520] == abc('TGETS', 13, 6, gcid(tooltip, CRIT))
    h = Hooks(tooltip)
    route(h, 1516, AFFIX, 'crit_value', (0, CRIT, 10), 10)
    r = h.scratch
    code = h.call(1520, AFFIX, 'crit_limit', (0, CRIT))
    missing = len(code) - 1
    code += [ad('MOV', 13, r), ad('MOV', 12, 10), 0]
    h.add(1520, code, jumps=((missing, (1520, len(code)), r),
                             (len(code) - 1, 1525, r)), no_result_fallback=False)
    finish_hook(db, h)

    for index, entry, finish, stat_start, stat_end, register, side in (
        (282, 684, 691, 688, 690, 23, 'hero'),
        (18046, 935, 944, 939, 943, 22, 'merc'),
    ):
        p = db.protos[index]
        expected = '主角暴击伤害' if side == 'hero' else CRIT
        assert p.bc[stat_end - 1] == abc('TGETS', register, register, gcid(p, expected))
        h = Hooks(p)
        # Load the original attribute for the new formula without changing the fallback.
        code = h.call(entry, AFFIX, 'crit_damage', (side, 14, register))
        code[4:4] = p.bc[stat_start:stat_end]
        missing = len(code) - 1
        code += [ad('MOV', 14, h.scratch), 0]
        h.add(entry, code, jumps=((missing, (entry, len(code)), h.scratch),
                                 (len(code) - 1, finish, h.scratch)), no_result_fallback=False)
        finish_hook(db, h)


def native_crit(module, index, factor, *sites):
    p = module.protos[index]
    h = Hooks(p)
    for pc in sites:
        assert p.bc[pc - 1] == abc('TGETS', factor, 0, gcid(p, '属性'))
        assert p.bc[pc] == abc('TGETS', factor, factor, gcid(p, 'crit'))
        # The original factor is already read when the story/actor declines the hook.
        route(h, pc + 1, ELEMENT, 'crit_native', (0,), factor)
    finish_hook(module, h)


def patch_events(module):
    native_crit(module, 44, 22, 669, 690)


def patch_hero(module):
    native_crit(module, 29, 19, 551, 574)


def edit_runtime(source):
    source = edit_source(source, ' local rank_cache={}\n',
                         (HERE / 'critical_v473.lua').read_text(encoding='utf-8-sig') + ' local rank_cache={}\n')
    source = edit_source(source, "  elseif action=='generation_rank' then\n",
        """  elseif action=='crit_range' and b==crit_stat then
   return critical_range(a,c,d)
  elseif action=='crit_limit' and b==crit_stat then
   return critical_limit(a)
  elseif action=='crit_value' and b==crit_stat then
   local limit=critical_limit(a)
   if limit then return math.min(c,limit) end
  elseif action=='crit_factor' then
   return critical_percent(a,b)/100
  elseif action=='crit_damage' then
   return math.ceil(b*critical_percent(a,c)/100)
  elseif action=='generation_rank' then
""")
    source = edit_source(source, "  if action=='sum' then return sum(a,b) end\n",
        """  if action=='crit_native' then
   local side=actor_side(a and a.id)
   if side=='hero' then
    local u=get_U()
    return S.__gm_affix_v392('crit_factor',side,u and u.主角暴击伤害)
   end
   if side=='merc' then
    local merc=actor('merc')
    local attr=merc and merc.属性
    return S.__gm_affix_v392('crit_factor',side,attr and attr.暴击伤害)
   end
  end
  if action=='sum' then return sum(a,b) end
""")
    for marker in ('[boot] v=1.472', '[save_ready] v=1.472', "' v=1.472 mode='",
                   '-- Guimeng v1.472 runtime helper'):
        source = edit_source(source, marker, marker.replace('1.472', '1.473'))
    return source


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build(parser.parse_args().out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW,
          edit=edit_runtime, edit_database=patch_database, edit_native={22: patch_events, 26: patch_hero})
