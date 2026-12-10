"""Verify the integer resistance rules against the immediately prior resource."""

from argparse import ArgumentParser
import json
from pathlib import Path

from patch_v487 import BASE, BASE_SHA, OUTPUT
from verify_v486 import verify


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--runtime', type=Path, required=True)
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    result = verify(args.resource, args.runtime, baseline=BASE, baseline_sha=BASE_SHA, old_version='1.486',
                    version='1.487', regression='monster_resistance_regression_v487.lua', changed_panel=False)
    if args.report:
        args.report.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
