"""Verify the smaller always-visible locked backpack badge."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v422 import BASE, NEW, OLD, OUTPUT
from verify_v421 import verify


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--runtime', type=Path, required=True)
    args = parser.parse_args()
    verify(args.resource, args.runtime, base_path=BASE, old_version=OLD.decode(),
           version=NEW.decode(), icon_size=9)
