"""Fix the combat logger's native proxy reads and trace shield, lethal and periodic effects."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v139 import OPS, abc, ad
from patch_v392 import Hooks, edit_source, lua_file
from patch_v397_test import build
from patch_v473 import finish_hook
from patch_v474 import HERE, LOGGER, OUTPUT as BASE, observe
from register_gaps_v406 import Flow, captures, repair
from resource_tools import numbers


BASE_SHA = '697c36fab4545dc7e869cb0172aad146a4295f5dfe26e89247e3a5d451235a09'
OLD, NEW = b'1.474', b'1.475'
OUTPUT = HERE / 'game_v475.res'


def patch_database(module):
    p = module.protos[20]
    hook = Hooks(p)
    for pc, side, n in ((204, 'hero', 3), (210, 'hero', 2), (343, 'merc', 4), (351, 'merc', 4)):
        assert p.bc[pc] == abc('CALL', 1, 1, n)
        observe(hook, pc, 'recover_hint', side, '自动恢复')
    finish_hook(module, hook)

    p = module.protos[303]
    hook = Hooks(p)
    for pc in (46, 56):
        assert p.bc[pc] == abc('CALL', 8, 1, 4)
        observe(hook, pc, 'merc_auto_potion', 7)
    finish_hook(module, hook)

    p = module.protos[265]
    hook = Hooks(p)
    for pc in (309, 329, 352, 375):
        assert p.bc[pc] == abc('CALL', 9, 1, 4)
        observe(hook, pc, 'merc_potion', 8)
    finish_hook(module, hook)

    ref = module.protos[10334]
    actors = [p for p in module.protos if p.bc == ref.bc]
    assert len(actors) == 247
    assert numbers(ref)[0][2] == 100
    masks = captures(module)
    for p in actors:
        assert p.bc[565] & 255 == OPS.index('GGET')
        assert p.bc[567] == abc('MULVV', 22, 6, 16)
        hook = Hooks(p)
        observe(hook, 565, 'incoming_reduce', None, 0, 6, 16)
        result, _, jumps, gaps = repair(hook.finish(), masks[p.idx])
        flow = Flow(result, masks[p.idx])
        assert not jumps and not gaps and not list(flow.gaps(flow.missing(recorder=False))), p.idx
        module.protos[p.idx] = result


def record_attack_source(module, index, at):
    p = module.protos[index]
    word = p.bc[at]
    assert OPS[word & 255] == 'KSTR' and p.gc(word >> 16) == b'start'
    base = (word >> 8 & 255) - 1
    pc = next(i for i in range(at, at+10) if p.bc[i] == abc('CALL', base, 1, 4))
    hook = Hooks(p)
    hook.edits[pc] = [ad('MOV', base+4, 2), abc('CALL', base, 1, 5)]
    finish_hook(module, hook)


def patch_events(module):
    record_attack_source(module, 44, 37)
    p = module.protos[56]
    assert p.bc[257] == abc('SUBVV', 16, 16, 2)
    hook = Hooks(p)
    observe(hook, 258, 'health_loss', 0, 16)
    finish_hook(module, hook)


def patch_hero(module):
    record_attack_source(module, 29, 58)
    p = module.protos[20]
    assert p.bc[207] == abc('SUBVV', 13, 13, 2)
    hook = Hooks(p)
    observe(hook, 208, 'health_loss', 0, 13)
    finish_hook(module, hook)


def patch_buff(module):
    p = module.protos[5]
    hook = Hooks(p, extra=16)
    for pc, action, count in ((153, 'periodic_hp', 3), (179, 'periodic_damage', 7), (352, 'periodic_mp', 3)):
        assert p.bc[pc] == abc('CALL', 0, 1, count+1)
        code = hook.call(pc, LOGGER, action, (0, None, *range(1,count+1)), results=0, fallback=False)
        code[5] = ad('UGET', hook.scratch+3, 0)
        end = (pc, len(code)+2)
        hook.add(pc, code+[0], jumps=((len(code),end,hook.scratch),), no_result_fallback=False)
    finish_hook(module, hook)
    p = module.protos[20]
    assert OPS[p.bc[911] & 255] == 'UCLO'
    hook = Hooks(p)
    observe(hook, 911, 'item_buff', 5)
    finish_hook(module, hook)


def patch_items(module):
    p = module.protos[4]
    assert p.bc[189] == abc('CALL', 4, 3, 4)
    hook = Hooks(p)
    observe(hook, 189, 'item_enter', 3)
    observe(hook, 190, 'item_leave')
    finish_hook(module, hook)


def edit_runtime(source):
    original=lua_file('combat_log_v474.lua')
    updated=lua_file('combat_log_v475.lua')
    assert source.count(original)==1
    source=source.replace(original,updated)
    for marker in ('[boot] v=1.474', '[save_ready] v=1.474', "' v=1.474 mode='",
                   '-- Guimeng v1.474 runtime helper'):
        source=edit_source(source,marker,marker.replace('1.474','1.475'))
    return source


if __name__ == '__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=OUTPUT)
    build(parser.parse_args().out,base_path=BASE,base_sha=BASE_SHA,old=OLD,new=NEW,edit=edit_runtime,
          edit_database=patch_database,edit_native={22:patch_events,26:patch_hero,34:patch_items,40:patch_buff})
