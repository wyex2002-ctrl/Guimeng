"""Check the live tooltip callback and both native MP threshold branches."""

import json
from hashlib import sha256
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v139 import ad, jump
from patch_v502 import BASE, BASE_SHA, HERE, OUTPUT
from test_v375 import embedded


CASES = r'''
local S,_,_,_,_,_,exits,E=boot('new')
local U=E.Ux雌
U.主角MAXMP,U.主角蓝恢复量=303,2
local control={名称='加蓝滑块条',宽=182,位置=0,对象={更新=function() end,是否有焦点=function() return true end}}
S.取窗口对象=function(id) if id==561 then return {控件组={control}} end end
local tip
S.气泡提示=function(text) tip=text end
assert(S.__gm_sync_slider_labels_v426())
control.对象.更新()
assert(tip:find('魔法药(小): 86%',1,true))
assert(tip:find('魔法药(特大): 任意位置都可补满',1,true))
assert(not tip:find('0%(满)',1,true))
U.主角MAXMP=1000
control.对象.更新()
assert(tip:find('魔法药(特大): 69%',1,true))

local hero_gate=setfenv(assert(loadfile('hero.ljbc')),E)
local merc_gate=setfenv(assert(loadfile('merc.ljbc')),E)
local merc={属性={最大法力值=303}}
U.主角MAXMP,U.佣兵对象=303,merc
E.加蓝选择框={选中=false}
E.佣兵加蓝选择框={选中=false}
E.加蓝滑块条={位置=0}
E.佣兵加蓝滑块条={位置=0}
for _,f in ipairs({hero_gate,merc_gate}) do
 for _,case in ipairs({{0,0,false},{0,1,false},{1,0,true},{1,3,true},{1,4,false},{70,212,true},{70,213,false}}) do
  local threshold,mp,expected=unpack(case)
  U.主角MP,merc.属性.当前法力值=mp,mp
  E.加蓝滑块条.位置,E.佣兵加蓝滑块条.位置=threshold,threshold
  assert((f(nil,1,0)=='加蓝')==expected,threshold..'% with '..mp..' MP')
 end
end
assert(exits()==0)
print('V502_PASS real tooltip callbacks and unchanged hero/merc 0% and 1% MP thresholds')
'''


if __name__ == '__main__':
    previous = embedded(BASE, '1.501')
    candidate = embedded(OUTPUT, '1.502')
    assert sha256(previous[0]).hexdigest() == BASE_SHA
    db = candidate[2][12]
    assert all(a.bc == b.bc for a, b in zip(previous[2][12].protos, db.protos, strict=True))
    assert all(previous[2][12].protos[i].raw == db.protos[i].raw for i in (265, 287))
    tree = trees(db)
    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('function() return exits end\nend', 'function() return exits end,E\nend')
    runner = HERE / 'native_work/v372-client/lua20_runner.exe'
    with TemporaryDirectory(prefix='guimeng-v502-') as folder:
        work = Path(folder)
        (work / 'new.res').write_bytes(candidate[0])
        (work / 'new.lua').write_bytes(candidate[3])
        (work / 'hero.ljbc').write_bytes(standalone(db, tree, 287, {
            0: jump(0, 106, 3), 152: ad('RET1', 2, 2),
        }))
        (work / 'merc.ljbc').write_bytes(standalone(db, tree, 265, {
            0: jump(0, 162, 3), 216: ad('RET1', 2, 2),
        }))
        (work / 'verify.lua').write_bytes(('jit.off()\n' + boot + '\n' + CASES).encode('gbk'))
        completed = run([str(runner), 'verify.lua'], cwd=work, capture_output=True, timeout=30)
        output = (completed.stdout.decode('gbk', 'replace') + completed.stderr.decode('utf-8', 'replace')).strip()
        print(output)
        assert completed.returncode == 0 and 'V502_PASS' in output, output
    report = {'version': 'v1.502', 'base_sha256': BASE_SHA, 'sha256': sha256(candidate[0]).hexdigest(),
              'result': output, 'all_passed': True}
    (HERE.parent / 'docs/reports/validation_v502.json').write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
