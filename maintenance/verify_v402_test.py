"""Exercise the native pack, split, and warehouse inventory operations."""

from argparse import ArgumentParser
from pathlib import Path
from subprocess import run

from native_test_utils import standalone, trees
from patch_v392 import HERE
from patch_v402_test import BASE, OUTPUT
from resource_tools import decode
from test_v375 import embedded


def verify(resource, runtime):
    work = HERE / 'native_work/v402-inventory'
    work.mkdir(parents=True, exist_ok=True)
    for label, path, version in (('old', BASE, '1.401'), ('new', resource, '1.402')):
        payload, outer, modules, source = embedded(path, version)
        if label == 'old':
            original = outer.protos[0]
        else:
            assert [i for i in range(original.nkgc) if original.gc(i) != outer.protos[0].gc(i)] == [12, 14, 34]
        _, more = decode(payload, (34,))
        modules.update(more)
        (work / f'{label}.res').write_bytes(payload)
        (work / f'{label}.lua').write_bytes(source)
        for mid, indexes in ((12, (25, 985, 1020, 2423)), (14, (87, 441, 456, 460, 481, 502, 616)),
                             (34, (11, 12, 17, 19))):
            module = modules[mid]
            subtree = trees(module)
            for index in indexes:
                (work / f'{label}_{mid}_{index}.ljbc').write_bytes(standalone(module, subtree, index))

    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('function() return exits end', 'function() return exits end,E')
    tests = (HERE / 'inventory_regression_v402.lua').read_text(encoding='utf-8')
    (work / 'checks.lua').write_bytes((boot + '\n' + tests).encode('gbk'))
    run([str(runtime.resolve()), 'checks.lua'], cwd=work, check=True, timeout=45)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--runtime', type=Path, required=True)
    args = parser.parse_args()
    verify(args.resource, args.runtime)
