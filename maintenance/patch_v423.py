"""Show the pre-enhancement attack value in the Laishi element panel."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v392 import HERE, edit_source
from patch_v397_test import build
from patch_v422 import OUTPUT as BASE


BASE_SHA = '1dca9fbb5b21ccc737cb58e2f2146b111b072c9bee6a69d923eb7129a2de2f8f'
OLD, NEW = b'1.422', b'1.423'
OUTPUT = HERE / 'game_v423.res'


def edit_runtime(source):
    source = edit_source(source,
        "   local tip=prefix..now.values[b]\n"
        "   if bonus<=0 or item_attr(weapon,b)<=0 then return tip end\n"
        "   return tip..'\\n#c(-8323328)攻击元素强化:+'..bonus\n",
        "   local total=now.values[b]\n"
        "   if bonus<=0 or item_attr(weapon,b)<=0 then return prefix..total end\n"
        "   return prefix..math.max(0,total-bonus)..'\\n#c(-8323328)攻击元素强化:+'..bonus\n")
    for tag in ('boot', 'save_ready'):
        source = edit_source(source, f'[{tag}] v=1.422', f'[{tag}] v=1.423')
    return edit_source(source, '-- Guimeng v1.422 runtime helper', '-- Guimeng v1.423 runtime helper')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build(parser.parse_args().out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW, edit=edit_runtime)
