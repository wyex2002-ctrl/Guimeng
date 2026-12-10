"""Compare poison status payloads from both packaged versions in LuaJIT 2.0."""

import json
from hashlib import sha256
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v139 import ad
from patch_v498 import BASE, BASE_SHA, HERE, OUTPUT
from resource_tools import decode
from test_v375 import embedded


CASES = r'''
assert(jit.arch=='x86')
local S,role,_,_,_,_,exits,E=boot('new')
local U,G=E.Ux雌,E.Gly独
local el=S.__gm_element_v392
E.__gm_element_v392,E.__gm_poison_v392=el,S.__gm_poison_v392
U.窗口相关={元素窗口=function()end}
U.主角最小破坏,U.主角最大破坏=20,30
local row={位置=2,减少生命=6,削弱防御=14}
local skills={施毒术={},施毒大法={}}
for level=0,5 do
 skills.施毒术[level+1],skills.施毒大法[level+1]=row,row
end
U.大堵塞就=function() return skills end
local targets,ids,written={},{},{}
local add_status=setfenv(assert(loadfile('status.ljbc')),E)
E.类_BUFF图标类=function(config,target,zero_arg,visible,data)
 local get_info=function() return config.name end
 local buff={名字=config.name,来源对象=E.FXru胃啪,作用对象=target,状态={标识=config.name},属性=data,取信息=get_info,
             持续时间=data.持续时间,触发间隔=config.name=='灰色药粉' and 1.9 or 0,
             已经消失=function() return false end}
 written[#written+1]={name=config.name,data=data,id=target.id}
 S.__gm_combat_log_v474('status_applied',buff)
 return {名字=config.name,取信息=get_info,已经消失=buff.已经消失}
end
for i=1,10 do
 local id=50000+i
 ids[i]=id
 local target={id=id,HP=100,属性={hp=100},所属阵营='敌方',地图格子={x=10,y=10},BUFF组={}}
 target.增加状态=function(...) return add_status(target,...) end
 function target:清除状态(name)
  for _,buff in ipairs(self.BUFF组) do if buff.名字==name then buff.del__=true end end
 end
 targets[id]=target
end
G.事件对象=function(id) return targets[id] end
G.取事件列表=function(x,y,r,kind)
 assert(x==10 and y==10 and r==3 and kind==2)
 return ids
end
local roll,draws=20,0
G.取随机数=function(lo,hi)
 assert(lo==20 and hi==30)
 draws=draws+1
 return roll
end
local weapon={分类='装备',子类='武器',属性={},附加={}}
local ring={分类='装备',子类='戒指',附加={__gm_all_attack_v392=15}}
S.包裹物品组[1]={道具=weapon}
S.包裹物品组[3]={道具=ring}
local keys={'攻火元素','攻冰元素','攻雷元素','攻风元素','攻神元素','攻暗元素','攻幻元素'}
local raw={攻雷元素=12}
E.FXru胃啪=setmetatable({}, {__index=function(_,key)
 if key~='属性' then return end
 local out={}
 for _,k in ipairs(keys) do out[k]=raw[k] or 0 end
 el('effective',{id=0},out)
 return out
end})
local single=setfenv(assert(loadfile('4605.ljbc')),E)
local group=setfenv(assert(loadfile('4714.ljbc')),E)
assert(debug.setupvalue(single,1,{id='施毒术'}))
assert(debug.setupvalue(group,1,{id='施毒大法'}))
E.Sys={get=function(kind,name)
 if kind=='status' then return {name=name,不可叠加=true} end
 if kind=='skill' then return {脚本={技能命中=single}} end
end,run=function(_,fn,args) return fn(unpack(args)) end}
local function reset()
 written={}
 for _,target in pairs(targets) do
  for _,buff in ipairs(target.BUFF组) do buff.del__=true end
  target.BUFF组={}
 end
end
local function cast(fn,level,green,count,expected,forced)
 role.技能={施毒术={level},施毒大法={level}}
 row.位置=green and 2 or 1
 if forced then row.位置=3-row.位置 end
 reset()
 fn(0,{ids[1]},10,10,forced)
 assert(#written==count,'targets '..#written..' vs '..count)
 local seen={}
 for _,effect in ipairs(written) do
  local data=effect.data
  assert(not seen[effect.id])
  seen[effect.id]=true
  assert(data.持续时间==10+math.ceil(roll/2),'duration '..tostring(data.持续时间))
  if green then
   assert(data.生命值==-expected,'green '..tostring(data.生命值)..' vs '..expected)
  else
   assert(data.最大防御==-expected and data.最大魔防==-expected,
    'red '..tostring(data.最大防御)..'/'..tostring(data.最大魔防)..' vs '..expected)
  end
 end
end
local function gear_case(attack,element,reinforcement,expectations)
 raw,weapon.属性=attack,element
 S.包裹物品组[1].道具=element and weapon or nil
 ring.附加.__gm_all_attack_v392=reinforcement
 local green,red=unpack(expectations[version])
 for _,green_powder in ipairs({true,false}) do
  local value=green_powder and green or red
  for level=0,5 do
   roll=20+level
   cast(single,level,green_powder,1,value)
   cast(group,level,green_powder,3+level,value)
  end
  cast(single,5,green_powder,1,value,green_powder and '__gm_poison_green_v282' or '__gm_poison_red_v282')
 end
end
gear_case({攻雷元素=12},{},15,{{11,26},{12,27.5},{15,28}})
gear_case({攻雷元素=12},{攻雷元素=12},15,{{17,41},{12,27.5},{15,28}})
gear_case({攻雷元素=12,攻火元素=20},{攻雷元素=12,攻火元素=20},15,{{31,76},{19,45},{25,45}})
gear_case({攻雷元素=12},nil,15,{{11,26},{9,20},{10,20}})
gear_case({},{},0,{{6,14},{6,14},{6,14}})
gear_case({},{},1,{{6,14},{7,14.5},{7,15}})
gear_case({攻雷元素=10},{},0,{{10,24},{8,19},{9,19}})
gear_case({攻雷元素=99},{},0,{{46,113},{26,63.5},{36,64}})
do
 reset()
 raw,weapon.属性,ring.附加.__gm_all_attack_v392={攻雷元素=12},{},15
 S.包裹物品组[4]={道具={名称='血花落照',分类='装备',子类='项链',附加={}}}
 roll,draws=20,0
 assert(S.__gm_poison_v392('blood',targets[ids[1]],'hero'))
 assert(draws==1 and #written==2)
 assert(written[1].data.持续时间==20 and written[2].data.持续时间==20)
 assert(written[1].data.生命值==({-22,-24,-30})[version])
 local red=({-52,-55,-56})[version]
 assert(written[2].data.最大防御==red and written[2].data.最大魔防==red)
end
assert(exits()==0)
print('POISON_PASS both powders, both spells, ranks 0-5, bloodflower, duration, target limits and status bonuses')
'''


def exercise(resources, extra_cases='', system_exports=()):
    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('function() return exits end\nend', 'function() return exits end,E\nend')
    runtime = HERE / 'native_work/v372-client/lua20_runner.exe'
    modes = [('interpreted', 'jit.off()'), ('hot', "require('jit.opt').start('hotloop=1','hotexit=1')")]
    _, status_modules = decode(resources[-1][2][0], (22,))
    events = status_modules[22]
    results = {}
    with TemporaryDirectory(prefix='guimeng-v498-') as directory:
        work = Path(directory)
        (work / 'Log').mkdir()
        (work / 'status.ljbc').write_bytes(standalone(events, trees(events), 94))
        for version, expectation_index, (data, _, modules, source) in resources:
            (work / 'new.res').write_bytes(data)
            (work / 'new.lua').write_bytes(source)
            db = modules[12]
            tree = trees(db)
            for index in (4605, 4714):
                assert db.protos[index].gc(0) == 'Ux雌'.encode('gbk')
                (work / f'{index}.ljbc').write_bytes(standalone(db, tree, index, {0: ad('GGET', 6, 0)}))
            if system_exports:
                system = modules[14]
                system_tree = trees(system)
                for index in system_exports:
                    (work / f'{index}.ljbc').write_bytes(standalone(system, system_tree, index))
            for mode, init in modes:
                script = (f'{init}\nlocal version={expectation_index}\nlocal resource_version={version!r}\n'
                          f'{boot}\n{CASES}\n{extra_cases}')
                (work / 'verify.lua').write_bytes(script.encode('gbk'))
                completed = run([str(runtime), 'verify.lua'], cwd=work, capture_output=True, timeout=30)
                out = (completed.stdout.decode('gbk', 'replace') + completed.stderr.decode('utf-8', 'replace')).strip()
                print(version, mode, out, flush=True)
                assert completed.returncode == 0 and 'POISON_PASS' in out, out
                results[f'{version} {mode}'] = out
    return results


def verify():
    previous = embedded(BASE, '1.497')
    candidate = embedded(OUTPUT, '1.498')
    assert sha256(previous[0]).hexdigest() == BASE_SHA
    old_root, new_root = previous[1].protos[0], candidate[1].protos[0]
    assert [i for i in range(old_root.nkgc) if old_root.gc(i) != new_root.gc(i)] == [12, 14]
    assert {after.idx for before, after in zip(previous[2][12].protos, candidate[2][12].protos, strict=True)
            if before.bc != after.bc} == {4605, 4714}
    results = exercise([('v1.497', 1, previous), ('v1.498', 2, candidate)])
    return {'version': 'v1.498', 'base_sha256': BASE_SHA, 'sha256': sha256(candidate[0]).hexdigest(),
            'runtime_modes': results, 'all_passed': True}


if __name__ == '__main__':
    report = verify()
    destination = HERE.parent / 'docs/reports/validation_v498.json'
    destination.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
