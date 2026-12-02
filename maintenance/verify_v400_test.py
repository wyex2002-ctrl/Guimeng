"""Check the new palette on the character and mercenary tooltips."""

from argparse import ArgumentParser
from functools import partial
from pathlib import Path

from patch_v400_test import BASE, COLORS, OUTPUT
from verify_v397_test import verify
from verify_v399_test import format_tip


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--runtime', type=Path, required=True)
    args = parser.parse_args()
    verify(args.resource, args.runtime, base=BASE, old='1.399', new='1.400',
           format_tip=partial(format_tip, colors=COLORS))
