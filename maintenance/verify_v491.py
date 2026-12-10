"""Verify thrust input and distance traces plus the native retained-target path."""

from argparse import ArgumentParser
import json
from pathlib import Path

from patch_v491 import BASE, BASE_SHA, HERE, OUTPUT
from verify_v490 import verify_versions


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--runtime', type=Path, default=HERE / 'native_work/v372-client/lua20_runner.exe')
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    report = verify_versions(BASE, BASE_SHA, '1.490', args.resource, '1.491', args.runtime, trace=True)
    if args.report:
        args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
