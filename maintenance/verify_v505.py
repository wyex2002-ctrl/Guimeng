"""Verify the removed rate control and replay normal integrity operations."""

import json
import re
from hashlib import sha256
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v139 import ad, jump
from patch_v372 import transform_core
from patch_v505 import BASE, BASE_SHA, HERE, OUTPUT
from resource_tools import decode
from test_v375 import embedded
from test_v389 import export_case


UI_CASES = r'''
local S,_,_,_,_,_,exits,E=boot('new')
local windows={控件组={}}
S.取窗口对象=function(id) if id==561 then return windows end end
local added,reads=0,0
windows.增加控件=function() added=added+1 end
E.核心.读配置项=function(_,section,key)
 if section=='Guimeng' and key=='TestRates' then reads=reads+1; return '1' end
end
assert(S.__gm_sync_save_btn_v342())
assert(added==0 and reads==0 and #windows.控件组==0 and exits()==0)
assert(S.__gm_test_rates_v394==nil and E.__gm_test_rates_v394==nil)
assert(S.__gm_install_test_rates_v394==nil and S.__gm_sync_test_rates_v426==nil)
print('V505_UI_PASS no button, no persisted toggle or rate callback')
'''


HEALTH_CASES = r'''
local S,_,_,_,_,_,exits,E=boot('new')
local hero=S.Hero
local merc={id=17,所属阵营='友方',属性={hp=500,mp=200,maxhp=500,maxmp=200}}
hero.属性.hp,hero.属性.mp,hero.属性.maxhp,hero.属性.maxmp=500,200,500,200
E.Ux雌.佣兵对象=merc
local hits=0
local get=setfenv(assert(loadfile('getter.ljbc')),E)
assert(debug.setupvalue(get,1,S))
E.Sys={get=function(key)
 local value=get(key)
 if key=='__gm_observe_health_v363' then
  assert(type(value)=='function')
  return function(actor,stat,expected,cost)
   assert(type(actor)=='table' and actor.属性[stat]==expected and cost==11)
   hits=hits+1
   return value(actor,stat,expected,cost)
  end
 end
 return value
end}
for _,case in ipairs({{'hero_hp',hero,'hp',12,13},{'hero_mp',hero,'mp',3,4},
                      {'merc_hp',merc,'hp',15,16},{'merc_mp',merc,'mp',3,4}}) do
 local name,actor,stat,table_slot,value_slot=unpack(case)
 local original=actor.属性[stat]
 local fn=setfenv(assert(loadfile(name..'.ljbc')),E)
 for _=1,4 do
  local value=actor.属性[stat]-11
  local args={actor,stat=='mp' and -11 or nil,stat=='hp' and 11 or nil}
  args[table_slot+1],args[value_slot+1]=actor.属性,value
  fn(unpack(args,1,value_slot+1))
  assert(actor.属性[stat]==value)
 end
 assert(actor.属性[stat]==original-44)
end
assert(hits==16 and exits()==0)
print('V505_HEALTH_PASS normal hero and mercenary HP and MP writes through native observer')
'''


def normalized_guard(source):
    block, = re.findall(rb"(?m)^  local _p=table\.concat\(\{\n"
                        rb"((?:   \[\[[0-9A-F]+\]\],\n)+)  \}\)\n", source)
    chunks = b''.join(re.findall(rb'\[\[([0-9A-F]+)\]\]', block))
    core = transform_core(bytes.fromhex(chunks.decode('ascii')))
    return re.sub(rb'(?m)^ local (GAME_PATCH_VER|database_from_end|database_length|database_tag)=.*$', b'', core)


def check(runner, work, name, source):
    (work / name).write_bytes(source.encode('gbk'))
    result = run([str(runner), name], cwd=work, capture_output=True, timeout=30)
    output = (result.stdout.decode('gbk', 'replace') + result.stderr.decode('utf-8', 'replace')).strip()
    print(output, flush=True)
    assert result.returncode == 0 and 'V505_' in output, output
    return output


def verify():
    old, old_outer, old_modules, old_source = embedded(BASE, '1.504')
    data, outer, modules, source = embedded(OUTPUT, '1.505')
    assert sha256(old).hexdigest() == BASE_SHA
    assert {i for i in range(outer.protos[0].nkgc)
            if outer.protos[0].gc(i) != old_outer.protos[0].gc(i)} == {12, 14}
    assert normalized_guard(old_source) == normalized_guard(source)
    assert all(a.bc == b.bc for a, b in zip(old_modules[12].protos, modules[12].protos, strict=True))
    assert all(a.bc == b.bc for a, b in zip(old_modules[14].protos, modules[14].protos, strict=True))
    assert all(token.encode('gbk') not in source for token in
               ('测试倍率按钮_v394', 'TestRates', '__gm_test_rates_v394', '测试倍率已开启'))
    runner = HERE / 'native_work/v372-client/lua20_runner.exe'
    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('function() return exits end\nend', 'function() return exits end,E\nend')
    native = (HERE / 'native_regression_v374.lua').read_text(encoding='utf-8-sig')
    # Replay the existing normal-operation cases with the current package.
    normal_role = native[:native.index('merc.属性.等级=45')]
    normal_boss = native[native.index('local set_mono\n'):native.index('a.刷新间隔=1')]
    normal_clock = native[native.index('local function speed_fixture('):native.index("for _,kind in ipairs({'swing'")]
    normal = (normal_role + normal_boss + normal_clock +
              "print('V505_NATIVE_PASS normal role updates, Boss respawn and isolated clock drift')\n")
    _, extra = decode(data, (22, 26, 34))
    system, actors = modules[14], extra[22]
    with TemporaryDirectory(prefix='guimeng-v505-') as directory:
        work = Path(directory)
        for name in ('new.res', 'candidate.res'):
            (work / name).write_bytes(data)
        for name in ('new.lua', 'runtime.lua'):
            (work / name).write_bytes(source)
        for mid, module in (modules | extra).items():
            (work / f'm{mid}.ljbc').write_bytes(module.raw)
        sys_tree = trees(system)
        (work / 'exports.ljbc').write_bytes(standalone(system, sys_tree, 421, {
            0: ad('MOV', 11, 0), 1: ad('MOV', 12, 1), 2: jump(2, 584, 13), 602: ad('RET0', 0, 1),
        }, params=2))
        (work / 'getter.ljbc').write_bytes(standalone(system, sys_tree, 460))
        (work / 'actor_level.ljbc').write_bytes(standalone(actors, trees(actors), 42))
        for name, mid, index, entry, stop in (
                ('hero_hp', 26, 20, 216, 234), ('hero_mp', 26, 57, 17, 33),
                ('merc_hp', 22, 56, 292, 310), ('merc_mp', 22, 41, 39, 55)):
            module = extra[mid]
            proto = module.protos[index]
            (work / f'{name}.ljbc').write_bytes(standalone(module, trees(module), index, {
                0: jump(0, entry, proto.frame), stop: ad('RET0', 0, 1),
            }, params=proto.frame))
        export_case(work, 'new', OUTPUT)
        skill = (HERE / 'protection_regression_v389.lua').read_text(encoding='utf-8-sig')
        skill = (skill[:skill.index("files={}\nlocal old,")]
                 + skill[skill.index('-- Candidate cases.'):skill.index('row.冷却时间=0\nassert(not update')]
                 + "print('V505_SKILL_PASS learn, practice, refresh and read book with checks active')\n")
        skill_boot = boot.replace('金币=250}', '金币=250,技能={},任务={}}')
        inventory = (HERE / 'inventory_regression_v402.lua').read_text(encoding='utf-8-sig')
        inventory = (inventory[:inventory.index("\ndo\n local old=fixture('old')")]
                     + inventory[inventory.index("for _,label in ipairs({'old','new'})"):
                                 inventory.index(" local bad=fixture('new')")]
                     + " assert(f.exits()==0)\nend\nprint('V505_INVENTORY_PASS packs, split, merge and storage')\n")
        inventory = inventory.replace("ipairs({'old','new'})", "ipairs({'new'})")
        for mid, indices in ((12, (25, 985, 1020, 2423)), (14, (87, 441, 456, 460, 481, 502, 616)),
                             (34, (11, 12, 17, 19))):
            module = (modules | extra)[mid]
            tree = trees(module)
            for index in indices:
                (work / f'new_{mid}_{index}.ljbc').write_bytes(standalone(module, tree, index))
        modes = [('interpreted', 'jit.off()'), ('hot', "require('jit.opt').start('hotloop=3')")]
        results = {mode: [check(runner, work, 'ui.lua', init + '\n' + boot + UI_CASES),
                          check(runner, work, 'native.lua', init + '\n' + normal),
                          check(runner, work, 'health.lua', init + '\n' + boot + HEALTH_CASES),
                          check(runner, work, 'skill.lua', init + '\n' + skill_boot + skill),
                          check(runner, work, 'inventory.lua', init + '\n' + boot + inventory)] for mode, init in modes}
    return {'version': 'v1.505', 'sha256': sha256(data).hexdigest(), 'base_sha256': BASE_SHA,
            'guard_implementation_unchanged': True, 'bytes': len(data), 'runtime_modes': results,
            'all_passed': True}


if __name__ == '__main__':
    result = verify()
    (HERE.parent / 'docs/reports/validation_v505.json').write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
