"""Apply the effective support element total to both Laishi poison skills."""

from argparse import ArgumentParser
from pathlib import Path

from ljdis import OPS
from patch_v139 import abc
from patch_v392 import ELEMENT, Hooks, edit_source, simple_call
from patch_v397_test import build
from patch_v497 import HERE, OUTPUT as BASE, finish, public_element_reads
from register_gaps_v406 import captures


BASE_SHA = '31078417bc38c0793e0c202ed9d65aa492f248494de45ee199da9f9d516041bb'
OUTPUT = HERE / 'game_v498.res'


def edit_database(database):
    captured = captures(database)
    for index, offsets in ((4605, (21, 16, 16, 21, 16, 16)), (4714, (24, 17, 17, 24, 17, 17))):
        proto = database.protos[index]
        if index == 4605:
            entries = [start for start, _ in list(public_element_reads(proto))[:6]]
            assert entries == [133, 165, 185, 224, 256, 276]
            expected_targets = [154, 181, 201, 245, 272, 292]
        else:
            entries = [i - 3 for i, ins in enumerate(proto.bc)
                       if OPS[ins & 255] == 'KSTR' and proto.gc(ins >> 16) == b'sum']
            assert entries == [112, 147, 168, 204, 239, 260]
            expected_targets = [136, 164, 185, 228, 256, 277]
        hook = Hooks(proto)
        for number, (start, offset, target) in enumerate(zip(entries, offsets, expected_targets, strict=True)):
            base, result = (20, 21) if number < 3 else (13, 14)
            assert start + offset == target and proto.bc[target] == abc('ADDVV', base, base, result)
            action = 'poison_green_bonus' if number in (0, 3) else 'poison_red_bonus'
            simple_call(hook, start, ELEMENT, action, (), result, target)
        database.protos[index] = finish(hook.finish(), captured[index])


def edit_runtime(source):
    source = edit_source(source, "  if action=='support_sum' then return sum('hero',nil,true) end\n",
                         "  if action=='support_sum' then return sum('hero',nil,true) end\n"
                         "  if action=='poison_green_bonus' then return math.ceil(sum('hero',nil,true)/5) end\n"
                         "  if action=='poison_red_bonus' then return sum('hero',nil,true)/2 end\n")
    for marker in ('[boot] v=1.497', '[save_ready] v=1.497', "' v=1.497 mode='",
                   '-- Guimeng v1.497 runtime helper', '[归梦战斗日志] v1.497'):
        source = edit_source(source, marker, marker.replace('1.497', '1.498'))
    return source


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build(parser.parse_args().out, base_path=BASE, base_sha=BASE_SHA, old=b'1.497', new=b'1.498',
          edit=edit_runtime, edit_database=edit_database)
