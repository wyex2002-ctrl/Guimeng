"""Check the revised wording and grey color through the native panel callbacks."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v398_test import BASE, OUTPUT
from verify_v397_test import verify


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--runtime', type=Path, required=True)
    args = parser.parse_args()
    verify(args.resource, args.runtime, base=BASE, old='1.397', new='1.398',
           bonus_format='元素攻击:全属性+{bonus}', inactive_note='（武器无元素属性，未生效）')
