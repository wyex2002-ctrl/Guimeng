"""Exercise the native damage, support and summon inputs under LuaJIT 2.0."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v139 import ad, jump
from patch_v404_test import SUMMONERS
from patch_v497 import BASE, BASE_SHA, HERE, OUTPUT, public_element_reads
from test_v375 import embedded


CASES = r'''
assert(jit.arch=='x86')
local S,_,_,_,_,_,exits,E=boot('new')
local hero=E.FXru胃啪
local el=S.__gm_element_v392
local weapon={分类='装备',子类='武器',属性={},附加={}}
local ring={分类='装备',子类='戒指',附加={__gm_all_attack_v392=15}}
S.包裹物品组[1]={道具=weapon}
S.包裹物品组[3]={道具=ring}
E.__gm_element_v392=el
local function native(name)
 return setfenv(assert(loadfile(name..'.ljbc')),E)
end
local select_element,context,settle=native('select'),native('context'),native('settle')
local target={id=50001,属性={hp=1000,防火元素=0,防雷元素=0,伤害减免=0}}
local basic,intrinsic,another={伤害方式='破坏'},{伤害方式='自然',元素='攻雷元素'},{伤害方式='破坏'}
local function attack(name,config,w_key,w_points,w_damage)
 local key=select_element(unpack({[2]=name,[7]=config},1,attack_frame))
 local cell=context(unpack({[2]=name,[4]=target,[7]=config,[21]=key},1,attack_frame))
 local damage=settle(unpack({[15]=100,[18]=0,[20]=0,[21]=cell},1,attack_frame))
 assert(key==w_key and (cell.log_points or 0)==w_points and damage==w_damage,
  name..' actual '..tostring(key)..' '..tostring(cell.log_points)..' '..tostring(damage))
end

hero.属性={攻雷元素=12}
for i=1,80 do
 attack('普通攻击',basic,'攻雷元素',27,127)
 attack('固定雷系',intrinsic,'攻雷元素',27,127)
 attack('其他无指定元素技能',another,nil,0,100)
end
hero.属性={攻雷元素=12,攻火元素=16}
attack('普通攻击',basic,'攻火元素',31,131)
attack('固定雷系',intrinsic,'攻雷元素',27,127)
hero.属性={攻雷元素=12,攻火元素=12}
attack('普通攻击',basic,'攻火元素',27,127)
hero.属性={}
attack('普通攻击',basic,nil,0,100)
attack('固定雷系',intrinsic,'攻雷元素',15,115)
hero.属性={攻雷元素=12}
ring.附加.__gm_all_attack_v392=0
attack('普通攻击',basic,'攻雷元素',12,112)
ring.附加.__gm_all_attack_v392=15
S.包裹物品组[1].道具=nil
attack('普通攻击',basic,nil,0,100)
attack('固定雷系',intrinsic,'攻雷元素',12,112)
S.包裹物品组[1].道具=weapon
weapon.属性.攻火元素=20
hero.属性={攻火元素=20,攻雷元素=12}
attack('普通攻击',basic,'攻火元素',35,135)
attack('固定雷系',intrinsic,'攻雷元素',12,112)
weapon.属性.攻雷元素=12
attack('固定雷系',intrinsic,'攻雷元素',27,127)
assert(el('support_sum')==62,'two weapon elements keep the current effective total')

weapon.属性={}
hero.属性={攻雷元素=12}
local projected={攻雷元素=12}
el('effective',{id=0},projected)
assert(projected.攻雷元素==12 and el('sum','hero')==12,'public attack attributes and poison sum stay at 12')
local evaluations={}
for n=1,5 do evaluations[n]=native('support_'..n) end
for _,fn in ipairs(evaluations) do assert(fn()==27) end
assert(native('ward')(unpack({[7]={状态效果=6}},1,support_frame))==20)
assert(native('group_heal')(unpack({[7]=20},1,support_frame))==47)

local pet={附加={继承幻影=0.7}}
native('summon')(unpack({[9]=pet.附加},1,support_frame))
assert(pet.附加.__gm_summon_elements_v404==27)
local stat=native('stat')
assert(debug.setupvalue(stat,1,type))
assert(debug.setupvalue(stat,2,function(v) return tonumber(v) or 0 end))
assert(debug.setupvalue(stat,3,2147483647))
E.__gm_stat_v162=stat
local pet_attack=native('pet_attack')
assert(debug.setupvalue(pet_attack,1,{对象=pet}))
assert(pet_attack(0)==19)
local physical,magic=native('pet_defense')(pet,0,0)
assert(physical==10 and magic==10)
ring.附加.__gm_all_attack_v392=0
assert(pet_attack(0)==19 and el('support_sum')==12)
assert(exits()==0)
print('V497_PASS basic and fixed elemental hits, unarmed and dual-element weapons, five support reads, summon inheritance and unchanged poison inputs')
'''


def verify(candidate, runtime):
    old, old_outer, old_modules, _ = embedded(BASE, '1.496')
    data, outer, modules, source = embedded(candidate, '1.497')
    assert sha256(old).hexdigest() == BASE_SHA
    assert [i for i in range(outer.protos[0].nkgc)
            if outer.protos[0].gc(i) != old_outer.protos[0].gc(i)] == [12, 14]
    db, system = modules[12], modules[14]
    assert {after.idx for before, after in zip(old_modules[12].protos, db.protos, strict=True)
            if before.bc != after.bc} == {282, *SUMMONERS}
    tree, system_tree = trees(db), trees(system)
    attack, support = db.protos[282], db.protos[4714]
    assert [pc for pc, _ in public_element_reads(support)] == [1050, 1097, 1286, 1403, 1430]
    excerpts = {
        'select': (attack, 197, 229, 20),
        'context': (attack, 276, 309, 20),
        'settle': (attack, 646, 661, 14),
        'ward': (support, 1037, 1069, 9),
        'group_heal': (support, 1276, 1302, 6),
        'summon': (support, 949, 956, 8),
    }
    for n, (start, stop, reg) in enumerate([(1040, 1065, 12), (1087, 1112, 12), (1276, 1301, 8),
                                            (1393, 1418, 9), (1420, 1445, 9)], 1):
        excerpts[f'support_{n}'] = (support, start, stop, reg)
    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('function() return exits end\nend', 'function() return exits end,E\nend')
    results = {}
    with TemporaryDirectory(prefix='guimeng-v497-') as directory:
        work = Path(directory)
        (work / 'new.res').write_bytes(data)
        (work / 'new.lua').write_bytes(source)
        for name, (proto, start, stop, reg) in excerpts.items():
            (work / f'{name}.ljbc').write_bytes(standalone(db, tree, proto.idx, {
                0: jump(0, start, proto.frame), stop: ad('RET1', reg, 2),
            }, proto.frame))
        (work / 'stat.ljbc').write_bytes(standalone(system, system_tree, 377))
        (work / 'pet_attack.ljbc').write_bytes(standalone(db, tree, 10334, {
            0: ad('MOV', 7, 0), 1: jump(1, 88, 8), 114: ad('RET1', 7, 2),
        }))
        (work / 'pet_defense.ljbc').write_bytes(standalone(db, tree, 10334, {
            0: ad('MOV', 18, 0), 1: ad('MOV', 13, 1), 2: ad('MOV', 14, 2),
            3: jump(3, 236, 19), 274: ad('RET', 13, 3),
        }))
        for name, init in [('normal', 'jit.off()'), ('hot', "require('jit.opt').start('hotloop=1','hotexit=1')")]:
            script = f'{init}\nlocal attack_frame,support_frame={attack.frame},{support.frame}\n{boot}\n{CASES}'
            (work / 'verify.lua').write_bytes(script.encode('gbk'))
            result = run([str(runtime.resolve()), 'verify.lua'], cwd=work, capture_output=True, timeout=30)
            out = (result.stdout.decode('gbk', 'replace') + result.stderr.decode('utf-8', 'replace')).strip()
            print(name, out)
            assert result.returncode == 0 and 'V497_PASS' in out, out
            results[name] = out
    return {'version': 'v1.497', 'sha256': sha256(data).hexdigest(), 'base_sha256': BASE_SHA,
            'runtime_modes': results, 'all_passed': True}


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--runtime', type=Path, default=HERE / 'native_work/v372-client/lua20_runner.exe')
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    report = verify(args.resource, args.runtime)
    if args.report:
        args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
