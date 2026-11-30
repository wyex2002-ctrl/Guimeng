"""Run the existing pickup fixture against the new tooltip and sale boundary."""
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from patch_v390 import BASE, HERE, OUTPUT, TOOLTIPS
from test_v375 import embedded
from test_v386 import RUNNER


def main():
    _, before, old_modules, _ = embedded(BASE, '1.389')
    payload, after, modules, runtime = embedded(OUTPUT, '1.390')
    assert [i for i in range(before.protos[0].nkgc)
            if before.protos[0].gc(i) != after.protos[0].gc(i)] == [12, 14]
    for i in (99, 253, 256, 421):
        assert old_modules[14].protos[i].raw == modules[14].protos[i].raw
    for _, tip in TOOLTIPS:
        assert tip.encode('gbk') in runtime
    assert b'local WAL_INTERVAL_MS=3000' in runtime
    fixture = (HERE/'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
    fixture = fixture.replace('function() return exits end','function() return exits end,E')
    tests = (HERE/'pickup_regression_v384.lua').read_text(encoding='utf-8-sig')
    for old, new in (
        ('【只拾取，不出售】', '【拾取｜不出售】'), ('【普通自动拾取】', '【拾取｜只卖白装】'),
        ('【自动拾取+自动出售】', '【拾取｜按规则出售】'),
    ):
        tests = tests.replace(old,new)
    tests += """
U.版本选择='来世续缘'
map.地面物品组={}
space=0
local white,four,five,six,seven,protected=place(10,10),place(10,10,4),place(10,10,5),
 place(10,10,6),place(10,10,7),place(10,10,4)
protected.物品.禁止出售=true
local book,material=place(10,10),place(10,10)
book.物品.分类,book.物品.名称='道具','火球术'
material.物品.分类,material.物品.名称='道具','食人花树叶'
local advanced=place(10,10)
advanced.物品.分类,advanced.物品.名称,advanced.物品.附加='道具','四级火球术',{商店='书店',强化书=4}
local before=sold
assert(game.__gm_run_range_pickup_v299(U,G,true,2))
assert(white.已经消失 and four.已经消失 and book.已经消失 and material.已经消失 and sold==before+4)
for _,o in ipairs({five,six,seven,protected,advanced}) do assert(not o.已经消失) end
space=1
assert(game.__gm_run_range_pickup_v299(U,G,true,2))
for _,o in ipairs({five,six,seven,protected,advanced}) do assert(o.已经消失) end
assert(sold==before+4)
print('PASS blue sale boundary, rare-item protections and full-bag fallback')
"""
    with TemporaryDirectory(prefix='guimeng-v390-pickup-') as folder:
        root = Path(folder)
        (root/'new.res').write_bytes(payload)
        (root/'new.lua').write_bytes(runtime)
        (root/'verify.lua').write_bytes((fixture+tests).encode('gbk'))
        subprocess.run([str(RUNNER),'verify.lua'],cwd=root,check=True)


if __name__ == '__main__':
    main()
