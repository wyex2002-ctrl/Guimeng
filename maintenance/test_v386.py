"""Focused v1.386 checks using the game's LuaJIT 2.0 runtime."""
import json
import subprocess
from pathlib import Path

from native_test_utils import standalone, trees
from patch_v386 import BASE, HERE, LESSONS, OUTPUT, material_names
from resource_tools import decode
from test_v305 import run_bulk_sale_scenario

WORK = HERE / "native_work" / "v386-materials"
RUNNER = HERE / "native_work" / "v372-client" / "lua20_runner.exe"


def main():
    WORK.mkdir(exist_ok=True)
    old_outer, old = decode(BASE.read_bytes(), (12, 14))
    outer, mods = decode(OUTPUT.read_bytes(), (12, 14, 34))
    assert {i for i in range(outer.protos[0].nkgc)
            if outer.protos[0].gc(i) != old_outer.protos[0].gc(i)} == {12, 14, 34}
    for label, path, module in (("old", BASE, old[14]), ("new", OUTPUT, mods[14])):
        runtime, = (s for s in module.protos[781].kgc
                    if isinstance(s, bytes) and b"corpse_drop_v301" in s)
        (WORK / f"{label}.lua").write_bytes(runtime)
        (WORK / f"{label}.res").write_bytes(path.read_bytes())
    for mid, indices in ((12, (*LESSONS, 33, 34, 37, 179, 9223)), (14, (223, 441, 456, 460)), (34, (11,))):
        module = mods[mid]
        subtrees = trees(module)
        (WORK / f"m{mid}.ljbc").write_bytes(module.rebuild())
        for i in indices:
            (WORK / f"m{mid}_{i}.ljbc").write_bytes(standalone(module, subtrees, i))
    (WORK / "old_lesson.ljbc").write_bytes(standalone(old[12], trees(old[12]), 9408))
    materials = material_names(mods[12])
    (WORK / "names.lua").write_bytes(("return {" + ",".join(json.dumps(n, ensure_ascii=False)
                                                          for n in materials) + "}").encode("gbk"))
    # Keep the existing real persistence/bootstrap fixture. All writes remain in memory.
    fixture = (HERE / "wal_regression_v375.lua").read_text(encoding="utf-8")
    fixture = fixture[:fixture.index("local old=boot")]
    fixture = fixture.replace("金币=250}", "金币=250,技能={},任务={}}")
    fixture = fixture.replace("function() return exits end\nend", "function() return exits end,E\nend")
    tests = (HERE / "material_stack_regression_v386.lua").read_text(encoding="utf-8-sig")
    (WORK / "checks.lua").write_bytes((fixture + tests).encode("gbk"))
    subprocess.run([str(RUNNER), "checks.lua"], cwd=WORK, check=True)
    bulk, = (v.decode("gbk") for v in mods[14].protos[428].kgc
             if isinstance(v, bytes) and v.startswith(b"local BOOKS={"))
    remaining, payments, _, _ = run_bulk_sale_scenario(bulk, "来世续缘", [
        {"名称": "食人花树叶", "分类": "道具", "价格": 101, "数量": 7},
        {"名称": "食人花果实", "分类": "道具", "价格": 13, "数量": 3},
        {"名称": "沃玛号角", "分类": "道具", "价格": 100, "数量": 1},
    ])
    assert remaining == ["沃玛号角"] and payments == [7 * 51, 3 * 7], (remaining, payments)
    print("BULK_SALE_QUANTITY_PASS")


if __name__ == "__main__":
    main()
