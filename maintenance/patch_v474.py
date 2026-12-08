"""Record actual damage settlement and hero/mercenary recovery in Laishi."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v139 import abc, ad
from patch_v392 import Hooks, edit_source, lua_file
from patch_v397_test import build
from patch_v473 import HERE, OUTPUT as BASE, finish_hook


BASE_SHA = 'b0aeaf835d6d84e6403e846a340bf07586eddf7712a8af6c1f86a96c9048fdd1'
OLD, NEW = b'1.473', b'1.474'
OUTPUT = HERE / 'game_v474.res'
LOGGER = '__gm_combat_log_v474'


def observe(hook, pc, action, *args):
    code = hook.call(pc, LOGGER, action, args, results=0, fallback=False)
    hook.add(pc, code, no_result_fallback=False)


def observe_hit(hook, pc, reg, nargs):
    assert hook.proto.bc[pc] == abc('CALL', reg, 1, nargs + 1)
    args = (reg, 2, *range(reg + 1, reg + 1 + nargs))
    code = hook.call(pc, LOGGER, 'apply_hit', args, results=0, fallback=False)
    target = (pc, len(code) + 2)
    hook.add(pc, code + [0], jumps=((len(code), target, hook.scratch),), no_result_fallback=False)


def patch_combat(module, index, *, entry, raw, damage, pre, factor, crit, hits):
    p = module.protos[index]
    hook = Hooks(p, extra=18)
    observe(hook, entry, 'start', 0, 1)
    observe(hook, raw, 'native_base', 0, 1, damage, 3)
    observe(hook, pre, 'native_pre', 0, 1, damage)
    for pc in crit:
        assert p.bc[pc] == abc('MULVV', factor, damage, factor)
        observe(hook, pc, 'native_crit', 0, 1, damage, factor)
    for pc, reg, nargs in hits:
        observe_hit(hook, pc, reg, nargs)
    finish_hook(module, hook)


def patch_events(module):
    patch_combat(module, 44, entry=34, raw=642, damage=14, pre=657, factor=22, crit=(680, 711),
                 hits=((89, 17, 6), (381, 28, 6), (633, 26, 6), (729, 22, 9), (740, 22, 9)))


def patch_hero(module):
    patch_combat(module, 29, entry=55, raw=529, damage=17, pre=538, factor=19, crit=(562, 595),
                 hits=((112, 17, 6), (521, 17, 6), (611, 19, 9), (622, 19, 9)))


def patch_database(module):
    for index, side, reduction, reduced, pre, critical, reg in (
        (282, 'hero', 624, 22, 672, 695, 66),
        (18046, 'merc', 844, 21, 896, 948, 67),
    ):
        p = module.protos[index]
        assert p.bc[reduction] == abc('SUBVV', 14, 14, reduced)
        assert p.bc[critical] == abc('CALL', reg, 2, 5)
        hook = Hooks(p)
        observe(hook, reduction, 'reduction', side, 3, 14, reduced)
        observe(hook, pre, 'script_pre', side, 3, 14)
        hook.edits[critical] = [ad('MOV', reg + 5, 3), abc('CALL', reg, 2, 6)]
        finish_hook(module, hook)

    for index, side, entry, kind, amount, exits in (
        (227, 'hero', 0, 1, 0, (2, 7, 40)),
        (265, 'merc', 555, 1, 2, (611,)),
    ):
        p = module.protos[index]
        hook = Hooks(p)
        observe(hook, entry, 'recover_start', side, kind, amount)
        for pc in exits:
            assert p.bc[pc] == ad('RET0', 0, 1)
            observe(hook, pc, 'recover_end', side)
        finish_hook(module, hook)


def edit_runtime(source):
    marker = "do\n local callbacks={'__gm_affix_v392','__gm_element_v392','__gm_poison_v392'}\n"
    source = edit_source(source, marker,
                         (lua_file('combat_log_v474.lua') + b'\n' +
                          marker.replace("'__gm_poison_v392'", "'__gm_poison_v392','" + LOGGER + "'").encode('gbk')).decode('gbk'))
    source = edit_source(source,
                         '   return math.ceil(b*critical_percent(a,c)/100)\n',
                         '   local percent=critical_percent(a,c)\n'
                         '   local result=math.ceil(b*percent/100)\n'
                         f"   if d then S.{LOGGER}('script_crit',a,d,b,percent,result) end\n"
                         '   return result\n')
    source = edit_source(source, '  if not rkey then return ctx end\n',
                         '  ctx.log_side,ctx.log_target=side,target\n'
                         '  if not rkey then return ctx end\n')
    source = edit_source(source,
                         '   return (math.max(0,base-defense)+math.max(0,ctx.delta-m))*ctx.weak*ctx.factor\n'
                         '  end\n'
                         '  return math.max(0,base+ctx.delta-defense)*ctx.weak*ctx.factor\n',
                         '   local result=(math.max(0,base-defense)+math.max(0,ctx.delta-m))*ctx.weak*ctx.factor\n'
                         f"   S.{LOGGER}('element',ctx.log_side,ctx.log_target,base,defense,m,ctx.delta,ctx.weak,ctx.factor,result)\n"
                         '   return result\n'
                         '  end\n'
                         '  local result=math.max(0,base+ctx.delta-defense)*ctx.weak*ctx.factor\n'
                         f"  S.{LOGGER}('element',ctx.log_side,ctx.log_target,base,defense,nil,ctx.delta,ctx.weak,ctx.factor,result)\n"
                         '  return result\n')
    tick_anchor = '  if not auto_state.btn_installed and cur_laishi then\n'
    source = edit_source(source, '  local cur_laishi=is_laishi()\n' + tick_anchor,
                         '  local cur_laishi=is_laishi()\n'
                         '  if cur_laishi then pcall(S.__gm_combat_log_tick_v474) end\n' + tick_anchor)
    for marker in ('[boot] v=1.473', '[save_ready] v=1.473', "' v=1.473 mode='",
                   '-- Guimeng v1.473 runtime helper'):
        source = edit_source(source, marker, marker.replace('1.473', '1.474'))
    return source


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build(parser.parse_args().out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW,
          edit=edit_runtime, edit_database=patch_database, edit_native={22: patch_events, 26: patch_hero})
