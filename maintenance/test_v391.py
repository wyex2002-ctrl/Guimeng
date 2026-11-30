"""Exercise the hovered tooltip text and the Alt key path using the game LuaJIT."""
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from patch_v391 import BASE, HERE, OUTPUT, TOOLTIPS
from test_v375 import embedded
from test_v386 import RUNNER


def main():
    _, before, old_modules, _ = embedded(BASE, '1.390')
    payload, after, modules, runtime = embedded(OUTPUT, '1.391')
    assert [i for i in range(before.protos[0].nkgc)
            if before.protos[0].gc(i) != after.protos[0].gc(i)] == [12, 14]
    for i in (99, 253, 256, 421, 428):
        assert old_modules[14].protos[i].raw == modules[14].protos[i].raw
    assert b'local WAL_INTERVAL_MS=3000' in runtime
    fixture = (HERE/'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
    fixture = fixture.replace('function() return exits end','function() return exits end,E')
    tests = (HERE/'pickup_regression_v384.lua').read_text(encoding='utf-8-sig')
    start = tests.index("assert(tip:find(")
    end = tests.index("for _,mode", start)
    expected = r'\n'.join(f'#c({color}){line}'
                          for color,line in zip((-1,-11739014,-8204545),TOOLTIPS,strict=True))
    tests = tests[:start]+f"assert(tip=='{expected}')\n"+tests[end:]
    tests = tests.replace('manual.已经消失 and sold==2','manual.已经消失 and sold==1 and picked==3')
    tests = tests.replace('rare.已经消失 and sold==3','rare.已经消失 and sold==2')
    tests = tests.replace('not other_outside.已经消失 and sold==4',
                          'not other_outside.已经消失 and sold==3')
    tests += """
U.版本选择='来世续缘'
env.L常量={键_ALT=18}
env.引擎.取按键按下=function(_,key) return key==18 end
local before=sold
for _,mode in ipairs({0,1,2,3}) do
 map.地面物品组={}
 game.__gm_set_auto_pickup_mode_v300(mode,true)
 local white,four,outside=place(10,10),place(17,17,4),place(18,10)
 space=0
 game.__gm_pickup_frame_v299(U,G)
 assert(not white.已经消失 and not four.已经消失 and sold==before)
 space=1
 game.__gm_pickup_frame_v299(U,G)
 assert(white.已经消失 and four.已经消失 and not outside.已经消失 and sold==before)
 assert(game.__gm_get_auto_pickup_mode_v300()==mode)
end
map.地面物品组={}
local four,five=place(10,10,4),place(10,10,5)
assert(game.__gm_run_range_pickup_v299(U,G,true,2))
assert(four.已经消失 and five.已经消失 and sold==before+1)
print('PASS physical Alt key dispatch, all modes, full bag and the blue sale boundary')
"""
    with TemporaryDirectory(prefix='guimeng-v391-pickup-') as folder:
        root = Path(folder)
        (root/'new.res').write_bytes(payload)
        (root/'new.lua').write_bytes(runtime)
        (root/'verify.lua').write_bytes((fixture+tests).encode('gbk'))
        subprocess.run([str(RUNNER),'verify.lua'],cwd=root,check=True)


if __name__ == '__main__':
    main()
