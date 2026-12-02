"""Check all seven element colors and both bonus states on the native panels."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v399_test import BASE, OUTPUT
from verify_v397_test import verify

COLORS = dict(zip('火冰雷风神暗幻', (-19301, -5248513, -6534, -5442124, -2856, -2573825, -18200), strict=True))


def format_tip(key, name, value, bonus, applies, *, colors=COLORS):
    shown_key = '圣' if key == '神' else key
    shown_name = '电击' if key == '雷' else name
    tip = f'#c({colors[key]})攻击元素:({shown_key}){shown_name}+{value}'
    if not bonus:
        return tip
    if not applies:
        return tip + '\\n#c(-5592406)攻击元素:  武器无对应元素，未生效'
    return tip + f'\\n#c(-8323328)攻击元素:全属性+{bonus}'


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--runtime', type=Path, required=True)
    args = parser.parse_args()
    verify(args.resource, args.runtime, base=BASE, old='1.398', new='1.399', format_tip=format_tip)
