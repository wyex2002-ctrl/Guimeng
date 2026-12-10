"""Verify both poison formulas and compare the previous resource."""

import json
from hashlib import sha256

from patch_v499 import BASE, BASE_SHA, HERE, OUTPUT
from test_v375 import embedded
from verify_v498 import exercise


if __name__ == '__main__':
    previous = embedded(BASE, '1.498')
    candidate = embedded(OUTPUT, '1.499')
    assert sha256(previous[0]).hexdigest() == BASE_SHA
    old_root, new_root = previous[1].protos[0], candidate[1].protos[0]
    assert [i for i in range(old_root.nkgc) if old_root.gc(i) != new_root.gc(i)] == [12, 14]
    assert all(before.bc == after.bc for before, after in zip(previous[2][12].protos, candidate[2][12].protos, strict=True))
    results = exercise([('v1.498', 2, previous), ('v1.499', 3, candidate)])
    report = {'version': 'v1.499', 'base_sha256': BASE_SHA, 'sha256': sha256(candidate[0]).hexdigest(),
              'runtime_modes': results, 'all_passed': True}
    destination = HERE.parent / 'docs/reports/validation_v499.json'
    destination.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
