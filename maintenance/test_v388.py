"""Run the v1.388 paths using extracted bytecode and the game LuaJIT."""
import subprocess

from native_test_utils import standalone, trees
from patch_v388 import BASE, CLASS_SCRIPTS, FUSION_SCRIPTS, HERE, OUTPUT
from resource_tools import decode
from test_v386 import RUNNER

WORK = HERE / "native_work" / "v388-skills-stacks"
EXPORTS = {12: (204, 271, 322, 7033, 1427, 1430, 1433, *FUSION_SCRIPTS),
           14: (441, 456, 460, 616), 34: (11,)}


def main():
    WORK.mkdir(exist_ok=True)
    for label, path in (("old", BASE), ("new", OUTPUT)):
        packed = path.read_bytes()
        outer, modules = decode(packed, EXPORTS)
        if label == "old":
            baseline = outer.protos[0]
        else:
            assert {i for i in range(baseline.nkgc)
                    if baseline.gc(i) != outer.protos[0].gc(i)} == {12, 14, 34}
            for i in CLASS_SCRIPTS:
                assert b"class_skills" in modules[12].protos[i].kgc
        runtime, = (s for s in modules[14].protos[781].kgc
                    if isinstance(s, bytes) and b"corpse_drop_v301" in s)
        (WORK / f"{label}.lua").write_bytes(runtime)
        (WORK / f"{label}.res").write_bytes(packed)
        for mid, indices in EXPORTS.items():
            module = modules[mid]
            subtrees = trees(module)
            (WORK / f"{label}_{mid}.ljbc").write_bytes(module.rebuild())
            for index in indices:
                (WORK / f"{label}_{mid}_{index}.ljbc").write_bytes(
                    standalone(module, subtrees, index))
    fixture = (HERE / "wal_regression_v375.lua").read_text(encoding="utf-8")
    fixture = fixture[:fixture.index("local old=boot")]
    fixture = fixture.replace("金币=250}", "金币=250,技能={},任务={}}")
    fixture = fixture.replace("function() return exits end\nend", "function() return exits end,E\nend")
    tests = (HERE / "skill_stack_regression_v388.lua").read_text(encoding="utf-8-sig")
    (WORK / "checks.lua").write_bytes((fixture + tests).encode("gbk"))
    subprocess.run([str(RUNNER), "checks.lua"], cwd=WORK, check=True)


if __name__ == "__main__":
    main()
