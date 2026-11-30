"""Replay native skill learning and refresh with the game's LuaJIT 2.0."""

import argparse
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v139 import ad, jump
from patch_v389 import BASE, HERE, OUTPUT
from resource_tools import decode
from test_v386 import RUNNER

def export_case(work, label, resource):
    packed = resource.read_bytes()
    outer, modules = decode(packed, (12, 14))
    database, system = modules[12], modules[14]
    runtime, = (s for s in system.protos[781].kgc
                if isinstance(s, bytes) and b"corpse_drop_v301" in s)
    (work / f"{label}.lua").write_bytes(runtime)
    (work / f"{label}.res").write_bytes(packed)
    for mid, indices in ((12, (166, 167, 203, 204, 205)), (14, (221, 222, 460))):
        module = modules[mid]
        subtrees = trees(module)
        for index in indices:
            (work / f"{label}_{mid}_{index}.ljbc").write_bytes(
                standalone(module, subtrees, index))
    # Execute the original Laishi Fireball rank table, without unrelated UI startup.
    fireball = database.protos[143]
    assert fireball.gc(fireball.bc[2142] >> 16) == "火球术".encode("gbk")
    fireball_table = {0: ad("TNEW", 1, 0), 1: jump(1, 2129, 2), 2144: ad("RET1", 1, 2)}
    (work / f"{label}_fireball.ljbc").write_bytes(
        standalone(database, trees(database), 143, fireball_table))
    return outer.protos[0]


def run(resource, baseline_only=False):
    work_root = HERE / "native_work"
    work_root.mkdir(exist_ok=True)
    with TemporaryDirectory(prefix="v389-", dir=work_root) as directory:
        work = Path(directory)
        baseline = export_case(work, "old", BASE)
        if not baseline_only:
            candidate = export_case(work, "new", resource)
            assert {i for i in range(baseline.nkgc)
                    if baseline.gc(i) != candidate.gc(i)} == {12, 14}
        fixture = (HERE / "wal_regression_v375.lua").read_text(encoding="utf-8")
        fixture = fixture[:fixture.index("local old=boot")]
        fixture = fixture.replace("金币=250}", "金币=250,技能={},任务={}}")
        fixture = fixture.replace("function() return exits end\nend",
                                  "function() return exits end,E\nend")
        tests = (HERE / "protection_regression_v389.lua").read_text(encoding="utf-8")
        if baseline_only:
            tests = tests[:tests.index("-- Candidate cases.")]
        (work / "checks.lua").write_bytes((fixture + tests).encode("gbk"))
        subprocess.run([str(RUNNER), "checks.lua"], cwd=work, check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--resource", type=Path, default=OUTPUT)
    parser.add_argument("--baseline-only", action="store_true")
    args = parser.parse_args()
    run(args.resource, args.baseline_only)
