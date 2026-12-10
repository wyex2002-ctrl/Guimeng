"""Stabilize the existing damage floor and restore the monster tooltip frame."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v139 import abc, ad, gcid, jump
from patch_v201 import set_string
from patch_v392 import ELEMENT, Hooks, edit_source
from patch_v397_test import build
from patch_v473 import finish_hook, route
from patch_v487 import HERE, OUTPUT as BASE
from register_gaps_v406 import Flow, captures, repair


BASE_SHA = 'cb61ff788fb774df45465f48e9b068acb974bae21933720805f149a67339fd19'
OLD, NEW = b'1.487', b'1.488'
OUTPUT = HERE / 'game_v488.res'
COORDINATOR = b'-- Monster tooltip coordinator.'


def patch_incoming_dmg(db):
    reference = db.protos[10334].bc
    callbacks = [p for p in db.protos if p.bc == reference]
    assert len(callbacks) == 247
    masks = captures(db)
    for p in callbacks:
        hook = Hooks(p)
        for pc in (605, 621):
            assert p.bc[pc - 2] == abc('TGETS', 21, 21, gcid(p, 'floor'))
            assert p.bc[pc] == abc('CALL', 21, 2, 2)
            route(hook, pc, ELEMENT, 'floor_incoming', (22, 9), 21, pc + 1)
        result, _, jumps, gaps = repair(hook.finish(), masks[p.idx])
        flow = Flow(result, masks[p.idx])
        assert not jumps and not gaps and not list(flow.gaps(flow.missing(recorder=False))), p.idx
        db.protos[p.idx] = result


def patch_coordinator(system):
    p = system.protos[428]
    index, = (i for i in range(p.nkgc) if isinstance(p.gc(i), bytes) and p.gc(i).startswith(COORDINATOR))
    source = edit_source(p.gc(index), "and string.find(text,'防御元素',1,true) then",
                         "and (string.find(text,'防御元素',1,true) or string.find(text,'元素抗性',1,true)) then")
    set_string(p, index, source)


def patch_frame(module):
    p = module.protos[7]
    assert p.bc[875] == ad('GGET', 19, gcid(p, 'string'))
    assert p.bc[878] == ad('KSTR', 21, gcid(p, '防御元素'))
    assert p.bc[883:885] == [ad('ISEQP', 19, 0), jump(884, 972, 40)]
    hook = Hooks(p)
    route(hook, 875, ELEMENT, 'resistance_frame_label', (18,), 19, 883)
    finish_hook(module, hook)


def edit_runtime(source):
    source = edit_source(source, ' local function split_reduction(', ''' local function floor_normal_damage(value)
  local integral=math.floor(value)
  -- Correct only rounding noise within a few double-precision steps of an integer.
  local tolerance=math.min(1e-8,math.abs(value)*8.881784197001252e-16)
  if value>integral and integral+1-value<=tolerance then return integral+1 end
  return integral
 end
 local function split_reduction(''')
    source = edit_source(source, 'result,main,added,main_ready,added_ready,after_defense,math.floor)\n',
                         'result,main,added,main_ready,added_ready,after_defense,floor_normal_damage)\n')
    source = edit_source(source, "  if action=='round' then return math.floor(math.max(0,a)) end\n", """  if action=='round' then
   local amount=math.max(0,a)
   if periodic_skill_depth>0 then return math.floor(amount) end
   return floor_normal_damage(amount)
  end
  if action=='floor_incoming' and periodic_skill_depth==0 and type(b)=='table' then
   return floor_normal_damage(a)
  end
  if action=='resistance_frame_label' then
   return string.find(a,'元素抗性',1,true)
  end
""")
    for marker in ('[boot] v=1.487', '[save_ready] v=1.487', "' v=1.487 mode='",
                   '-- Guimeng v1.487 runtime helper', '[归梦战斗日志] v1.487'):
        source = edit_source(source, marker, marker.replace('1.487', '1.488'))
    return source


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build(parser.parse_args().out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW,
          edit=edit_runtime, edit_database=patch_incoming_dmg, edit_system=patch_coordinator,
          edit_native={78: patch_frame})
