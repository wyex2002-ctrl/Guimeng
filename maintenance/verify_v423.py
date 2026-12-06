"""Check that panel rows stay separate while damage uses the effective value."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v423 import BASE, NEW, OLD, OUTPUT
from verify_v397_test import verify
from verify_v407 import tooltip as format_tooltip


def tooltip(key, name, total, bonus, applies):
    return format_tooltip(key, name, total - bonus if applies else total, bonus, applies)


def check_example(*_):
    return r'''
local hero=E.FXru胃啪
local bag=S.包裹物品组
local element=S.__gm_element_v392
bag[1].道具.属性={攻雷元素=3}
bag[7]={道具={分类='装备',子类='戒指',属性={},附加={__gm_all_attack_v392=15}}}
hero.属性={攻雷元素=3}
local expected='#c(-6637313)攻击元素:(雷)电击+3\n#c(-8323328)攻击元素强化:+15'
eq(tooltip('hero_3'),expected)
eq(element('value','hero',hero.属性,'攻雷元素'),18)
eq(element('sum','hero',hero.属性),18)
element('effective',hero,hero.属性)
eq(hero.属性.攻雷元素,18)
eq(tooltip('hero_3'),expected)
print('PANEL_SPLIT_PASS base +3 and enhancement +15 with combat total 18')
'''


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--runtime', type=Path, required=True)
    args = parser.parse_args()
    verify(args.resource, args.runtime, base=BASE, old=OLD.decode(), new=NEW.decode(),
           format_tip=tooltip, extra_checks=check_example)
