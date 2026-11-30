"""Reproduce and verify skill practice in the real LuaJIT 2.0 death path."""
import subprocess

from native_test_utils import standalone, trees
from patch_v387 import BASE, HERE, OUTPUT, PRACTICE
from resource_tools import decode
from test_v386 import RUNNER

WORK = HERE / "native_work" / "v387-practice"


def main():
    WORK.mkdir(exist_ok=True)
    archives = {}
    for label, path in (("old", BASE), ("new", OUTPUT)):
        data = path.read_bytes()
        outer, modules = decode(data, (12, 14))
        archives[label] = outer.protos[0]
        system = modules[14]
        runtime, = (s for s in system.protos[781].kgc
                    if isinstance(s, bytes) and b"corpse_drop_v301" in s)
        database = modules[12]
        (WORK / f"{label}.lua").write_bytes(runtime)
        (WORK / f"{label}.res").write_bytes(data)
        (WORK / f"{label}_practice.ljbc").write_bytes(standalone(database, trees(database), PRACTICE))
        (WORK / f"{label}_m12.ljbc").write_bytes(database.rebuild())
    old, new = archives["old"], archives["new"]
    assert {i for i in range(new.nkgc) if old.gc(i) != new.gc(i)} == {12, 14}

    fixture = (HERE / "wal_regression_v375.lua").read_text(encoding="utf-8")
    fixture = fixture[:fixture.index("local old=boot")]
    fixture = fixture.replace("金币=250}", "金币=250,技能={},任务={}}")
    fixture = fixture.replace("function() return exits end\nend", "function() return exits end,E\nend")
    tests = (HERE / "skill_practice_regression_v387.lua").read_text(encoding="utf-8-sig")
    (WORK / "checks.lua").write_bytes((fixture + tests).encode("gbk"))
    subprocess.run([str(RUNNER), "checks.lua"], cwd=WORK, check=True)


if __name__ == "__main__":
    main()
