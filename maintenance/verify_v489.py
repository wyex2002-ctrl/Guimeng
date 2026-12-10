"""Verify the native ground constructor and both live pickup redraw paths."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v489 import BASE, BASE_SHA, COIN_LABEL, HERE, OUTPUT
from resource_tools import decode
from test_v192 import lua
from test_v375 import embedded


CASES = """
local templates=assert(loadfile('templates.lua'))()
local old,oldEnv=boot('old')
local new,newEnv=boot('new')
local oldGround,newGround=groundEnv(oldEnv),groundEnv(newEnv)
local slot='__gm_ground_coin_label_v489'
assert(not oldEnv[slot] and type(newEnv[slot])=='function')
local function copy(item)
 local clone={}
 for k,v in pairs(item) do clone[k]=v end
 return clone
end
local function makeGround(construct,version,item,quantity,outline)
 local object,title,last=construct(version,item,quantity,outline)
 assert(object.物品==item and object.数量==quantity)
 assert(object.显示内容==title[1])
 return object,title,last
end
for _,item in pairs(templates) do
 for _,quantity in ipairs({1,257}) do
  for _,outline in ipairs({false,true}) do
   local _,baseline=makeGround(oldGround,'previous',item,quantity,outline)
   local _,label=makeGround(newGround,'new',item,quantity,outline)
   assert(label[1]=='金币')
   for k=1,7 do assert(label[k]==baseline[k],k) end
   local decorated=copy(item)
   decorated.显示名='金币('..quantity..')'
   local _,oldLabel=makeGround(oldGround,'previous',decorated,quantity,outline)
   local _,newLabel=makeGround(newGround,'new',decorated,quantity,outline)
   assert(oldLabel[1]==decorated.显示名)
   for k=1,7 do assert(newLabel[k]==label[k],k) end
  end
 end
end

local function pickup(S,E,version,item,mode,expected,remaining)
 local quantity=257
 local ground=groundEnv(E)
 local object,_,last=makeGround(ground,version,item,quantity,true)
 local hero=S.Hero
 hero.背包格子={}
 local U=E.Ux雌
 local collected=0
 local G={取包裹空位=function(key) return key=='不限制' and collected==0 and 1 or 0 end}
 local function key(x,y) return x+y*100 end
 local map={地图格子列数=30,地图格子行数=30,到逻辑格子=key,地面物品组={[key(10,10)]={object}}}
 E.Ae冻集={屏幕焦点=true,逻辑暂停=0}
 E.Gly独=G
 E.Q_地图={__gm_range_state=map}
 E.table=setmetatable({copy=copy},{__index=table})
 E.Sys={get=function(k)
  if k=='hero' or k=='控制对象' then return hero end
  if k=='item_arr' or k=='item_box' then return {} end
 end}
 object.拾取=function(self)
  collected=collected+self.数量
  self.已经消失=true
  return true
 end
 if mode=='runtime' then
  S.__gm_run_range_pickup_v299(U,G,false,0)
 else
  local alt=assert(loadfile((version=='new' and 'new' or 'old')..'_alt.lua'))
  setfenv(alt,E)(U,G)
 end
 assert(collected==quantity-remaining,mode..' '..version..' '..item.名称..': '..collected)
 if remaining>0 then
  assert(object.数量==remaining and object.物品==item and object.已经消失==false)
  assert(last()[1]==expected and object.显示内容==expected, mode..': '..tostring(last()[1]))
 else
  assert(object.已经消失)
 end
end
local coin=templates['金币_小']
local stack=copy(coin)
stack.分类,stack.叠加,stack.附加='道具',1,{叠加上限=17}
local scroll=copy(stack)
scroll.名称,scroll.显示名='金币卷','金币卷'
for _,mode in ipairs({'runtime','fallback'}) do
 pickup(old,oldEnv,'previous',stack,mode,'金币(240)',240)
 pickup(new,newEnv,'new',stack,mode,'金币',240)
 pickup(new,newEnv,'new',scroll,mode,'金币卷(240)',240)
 pickup(new,newEnv,'new',coin,mode,nil,0)
end
print('GROUND_COIN_V489_PASS',profile,'native label, redraw, pickup quantities')
"""


def verify(resource, runtime):
    before, old_outer, old, old_source = embedded(BASE, '1.488')
    data, new_outer, new, new_source = embedded(resource, '1.489')
    assert sha256(before).hexdigest() == BASE_SHA and before[-10:] == data[-10:]
    assert [i for i in range(old_outer.protos[0].nkgc)
            if old_outer.protos[0].gc(i) != new_outer.protos[0].gc(i)] == [12, 14, 76]
    for modules, payload in ((old, before), (new, data)):
        modules.update(decode(payload, (76,))[1])
    assert [a.idx for a, b in zip(old[76].protos, new[76].protos, strict=True) if a.raw != b.raw] == [1]
    assert all(a.bc == b.bc for a, b in zip(old[12].protos, new[12].protos, strict=True))

    registry = new[12].protos[4111]
    templates = {}
    for entry in registry.kgc:
        if isinstance(entry, tuple) and entry[0] == 'table':
            item = dict(entry[2])
            name = item.get('名称'.encode('gbk'), b'')
            if isinstance(name, bytes) and name.startswith('金币_'.encode('gbk')):
                templates[name] = item
    assert len(templates) == 5
    templates['金币'.encode('gbk')] = {**templates['金币_小'.encode('gbk')], '名称'.encode('gbk'): '金币'.encode('gbk')}

    read = lambda name: (HERE / name).read_text(encoding='utf-8-sig')
    boot = read('wal_regression_v375.lua').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('return S,role,item,function(t)', 'return S,E,role,item,function(t)')
    ground = read('combat_ui_ground_regression_v287.lua').split('local function groundEnv()', 1)[1]
    ground = ground.split('local ground = groundEnv()', 1)[0]
    ground = ('local noop = function() end\nlocal function groundEnv(env)' + ground).replace(
        "N.Sys = load('public_sys', N)({get = function(key)",
        f"N.{COIN_LABEL}=env.{COIN_LABEL}\n    N.Sys = {{get = function(key)").replace(
        '    end})\n    local old', '    end}\n    local old')
    ground = "local function load(name,env) return setfenv(assert(loadfile(name..'.ljbc')),env) end\n" + ground
    outputs = {}
    with TemporaryDirectory(prefix='guimeng-coins-v489-') as folder:
        work = Path(folder)
        for label, payload, code, modules, constructor in (
            ('old', before, old_source, old, 'previous'), ('new', data, new_source, new, 'new'),
        ):
            (work / f'{label}.res').write_bytes(payload)
            (work / f'{label}.lua').write_bytes(code)
            chunk, = (s for s in modules[14].protos[428].strings() if s.startswith(b'local ARG_U, ARG_G = ...\nlocal laishi='))
            (work / f'{label}_alt.lua').write_bytes(chunk)
            ground_module = modules[76]
            (work / f'ground_{constructor}.ljbc').write_bytes(standalone(ground_module, trees(ground_module), 1))
        (work / 'templates.lua').write_bytes(('return ' + lua(templates)).encode('gbk'))
        for profile, start in (('normal', 'jit.off()'), ('hot', "require('jit.opt').start('hotloop=1','hotexit=1')")):
            script = f'local profile={profile!r}\n{start}\n{boot}\n{ground}\n{CASES}'
            (work / 'verify.lua').write_bytes(script.encode('gbk'))
            result = run([str(runtime.resolve()), 'verify.lua'], cwd=work, capture_output=True, timeout=30)
            output = (result.stdout + result.stderr).decode('gbk', 'replace').strip()
            print(output)
            assert result.returncode == 0 and 'GROUND_COIN_V489_PASS' in output, output
            outputs[profile] = output
    return {'version': 'v1.489', 'base': 'v1.488', 'sha256': sha256(data).hexdigest(),
            'bytes': len(data), 'runtime_modes': outputs, 'all_passed': True}


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--runtime', type=Path, default=HERE / 'native_work/v372-client/lua20_runner.exe')
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    report = verify(args.resource, args.runtime)
    if args.report:
        args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
