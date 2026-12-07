"""Validate current scroll stats and descriptions through native LuaJIT."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v139 import ad, jump
from patch_v471 import BASE, BASE_SHA, HERE, OUTPUT, REMOVED_LINES, REMOVED_STATS
from patch_v471 import SET_CONFIG, SET_START, SET_END, scroll_names, set_entries
from resource_tools import decode

CHECKS = r'''
local old=assert(loadfile('old.ljbc'))()
local new=assert(loadfile('new.ljbc'))()
local removed={生命值=true,法力值=true,装备几率=true,蓝恢复量=true,自动回蓝=true}
local changed=0
for name,config in pairs(old) do
 local current=assert(new[name])
 local affected=false
 for key,value in pairs(config[1]) do
  if removed[key] then
   assert(current[1][key]==nil,name)
   affected=true
  else
   assert(current[1][key]==value,name)
  end
 end
 for key in pairs(current[1]) do
  assert(config[1][key]~=nil,name)
 end
 assert(config[2]==current[2],name)
 assert((config[3]~=current[3])==affected,name)
 if affected then changed=changed+1 end
end
assert(new['魔血之魂晶'][1].准确几率==10)
assert(new['冥影魔王的羽翼'][1].击杀回蓝==38)
assert(new['赤龙的法器'][1].防火元素==40)
assert(new['阎昆魔素'][1].装备几率==nil)
assert(new['虎战领主之爪'][1].暴击伤害==50)
print('PASS original LuaJIT enchant table and descriptions: '..changed..' affected')
'''


def verify(resource, runtime):
    base, data = BASE.read_bytes(), resource.read_bytes()
    assert sha256(base).hexdigest() == BASE_SHA
    old_outer, old = decode(base, (12,))
    outer, new = decode(data, (12,))
    assert [i for i in range(outer.protos[0].nkgc)
            if old_outer.protos[0].gc(i) != outer.protos[0].gc(i)] == [12, 14]
    before, after = old[12], new[12]
    scrolls = scroll_names(before)
    assert scroll_names(after) == scrolls
    a, b = before.protos[SET_CONFIG], after.protos[SET_CONFIG]
    assert a.bc == b.bc
    entries = list(set_entries(before))
    assert entries == list(set_entries(after))
    count = 0
    for name, tip, stats in entries:
        if name not in scrolls:
            assert a.gc(tip) == b.gc(tip) and a.gc(stats) == b.gc(stats)
            continue
        orig, current = dict(a.gc(stats)[2]), dict(b.gc(stats)[2])
        assert current == {k: v for k, v in orig.items() if k not in REMOVED_STATS}
        old_lines = a.gc(tip)[1][3].decode('gbk').split('\n')
        new_lines = b.gc(tip)[1][3].decode('gbk').split('\n')
        assert new_lines == [line for line in old_lines if not REMOVED_LINES.fullmatch(line)]
        count += orig != current
    with TemporaryDirectory(prefix='guimeng-v471-') as folder:
        work = Path(folder)
        for name, db in (('old', before), ('new', after)):
            edits = {0: ad('TNEW', 2, 0), 1: jump(1, SET_START, 3), SET_END: ad('RET1', 2, 2)}
            (work / (name + '.ljbc')).write_bytes(standalone(db, trees(db), SET_CONFIG, edits))
        (work / 'verify.lua').write_bytes(CHECKS.encode('gbk'))
        run([str(runtime.resolve()), 'verify.lua'], cwd=work, check=True, timeout=15)
    return {'version': 'v1.471', 'base': 'v1.470', 'base_sha256': BASE_SHA,
            'sha256': sha256(data).hexdigest(), 'bytes': len(data), 'all_passed': True,
            'scrolls_checked': len(scrolls), 'scrolls_changed': count,
            'scope': 'Current scroll attributes and native tooltip data via 32-bit LuaJIT 2.0; original equipment-only set entries unchanged'}


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--runtime', type=Path, default=HERE / 'native_work/v372-client/lua20_runner.exe')
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    report = verify(args.resource, args.runtime)
    if args.report:
        args.report.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
