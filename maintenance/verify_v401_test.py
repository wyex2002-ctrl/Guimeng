"""Exercise the actual bag button and the next quicksave's inventory audit."""

from argparse import ArgumentParser
from pathlib import Path
from subprocess import run

from native_test_utils import standalone, trees
from patch_v392 import HERE
from patch_v400_test import OUTPUT as BASE
from test_v375 import embedded

OUTPUT = HERE / 'game_v401_test.res'


def verify(resource, runtime, baseline_only):
    work = HERE / 'native_work/v401-sort'
    work.mkdir(parents=True, exist_ok=True)
    versions = [('old', BASE, '1.400')]
    if not baseline_only:
        versions.append(('new', resource, '1.401'))
    for label, path, version in versions:
        payload, outer, modules, source = embedded(path, version)
        if label == 'old':
            original = outer.protos[0]
        else:
            assert [i for i in range(original.nkgc) if original.gc(i) != outer.protos[0].gc(i)] == [12, 14]
        (work / f'{label}.res').write_bytes(payload)
        (work / f'{label}.lua').write_bytes(source)
        for mid, indexes in ((12, (226,)), (14, (116, 460, 616))):
            module = modules[mid]
            subtrees = trees(module)
            for index in indexes:
                (work / f'{label}_{index}.ljbc').write_bytes(standalone(module, subtrees, index))

    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('function() return exits end','function() return exits end,E')
    tests = (HERE / 'sort_regression_v401.lua').read_text(encoding='utf-8')
    if baseline_only:
        tests = tests.split('-- Fixed build checks.', 1)[0]
    (work / 'checks.lua').write_bytes((boot + '\n' + tests).encode('gbk'))
    run([str(runtime.resolve()), 'checks.lua'], cwd=work, check=True)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--runtime', type=Path, required=True)
    parser.add_argument('--baseline-only', action='store_true')
    args = parser.parse_args()
    verify(args.resource, args.runtime, args.baseline_only)
