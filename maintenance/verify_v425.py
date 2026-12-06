"""Exercise the blue shared-weapon note through the live tooltip wrapper."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from patch_v425 import BASE, BASE_SHA, HERE, NEW, OLD, OUTPUT
from test_v375 import embedded


CASES = r"""
local S,_,_,_,_,_,_,E=boot('new')
local U=E.Ux雌
local old='#c(-7543041)主角/佣兵（远程）通用#W'
local new='#c(-7543041)主角（近战）/佣兵（远程）#W'
local shift='#YShift+左键放入备用背包#W'
U.托管显示.道具=function(item) return item.test_text,180 end
assert(S.__gm_sync_tooltip_v311())
local display=U.托管显示.道具
for _,name in ipairs({'纯净的白灵之刃','威武的狂战之刃','不朽的法老之刃',
                      '恐怖的亡灵之刃','锋利的灵魂之刃','精灵骸骨','拍拍手'}) do
 local item={名称=name,分类='装备',子类='武器',职业要求='不限',
             附加={装备通用=0,绑定技能='刺客普通攻击'}}
 local base='#f(宋_9_炭灰,#c(-1)'..name..')\n重量:1\n破坏:8-30\n需要等级:1'
 item.test_text=base
 local actual,width=display(item,0,35)
 assert(actual==base..'\n'..new and width==180,actual)
 item.test_text=base..'\n'..old..'\n'..shift
 assert(display(item,0,397)==base..'\n'..new..'\n'..shift)
 item.test_text=base..'\n'..shift
 assert(display(item,0,397)==base..'\n'..new..'\n'..shift)
 item.test_text=base..'\n'..new
 assert(display(item,0,35)==item.test_text)
 item.test_text=base
 U.版本选择='前尘忆梦'
 assert(display(item,0,35)==base)
 U.版本选择='来世续缘'
 item.职业要求='刺客'
 assert(display(item,0,397)==base)
 item.职业要求='不限'
 item.附加={}
 assert(display(item,0,35)==base)
end
print('PASS seven shared weapons, blue note, cached line, no duplicate, other weapons and story')
"""


def verify(resource, runtime, report):
    old_data, before, original, _ = embedded(BASE, OLD.decode())
    data, after, modules, source = embedded(resource, NEW.decode())
    assert sha256(old_data).hexdigest() == BASE_SHA
    assert data[-10:] == old_data[-10:]
    assert [i for i in range(before.protos[0].nkgc)
            if before.protos[0].gc(i) != after.protos[0].gc(i)] == [12, 14]
    for mid in (12, 14):
        for old, new in zip(original[mid].protos, modules[mid].protos, strict=True):
            assert (old.bc, old.frame, old.uv) == (new.bc, new.frame, new.uv)
    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('function() return exits end\nend', 'function() return exits end,E\nend')
    with TemporaryDirectory(prefix='guimeng-v425-') as folder:
        work = Path(folder)
        (work / 'new.res').write_bytes(data)
        (work / 'new.lua').write_bytes(source)
        (work / 'verify.lua').write_bytes((boot + '\n' + CASES).encode('gbk'))
        result = run([str(runtime.resolve()), 'verify.lua'], cwd=work, check=True, timeout=35, capture_output=True)
        output = result.stdout.decode('gbk').strip()
        assert output.startswith('PASS seven shared weapons'), output
        print(output)
    report.write_text(json.dumps({
        'version': 'v1.425', 'base_sha256': BASE_SHA, 'sha256': sha256(data).hexdigest(),
        'bytes': len(data), 'scope': 'Laishi shared ranged weapon tooltip',
        'lua_jit_x86': output, 'live_gameplay_test': False,
    }, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--runtime', type=Path, required=True)
    parser.add_argument('--report', type=Path, default=HERE / 'validation_v425.json')
    args = parser.parse_args()
    verify(args.resource, args.runtime, args.report)
