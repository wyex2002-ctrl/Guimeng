"""Verify skill requests through the real potion tick and native cast hooks."""

import json
from hashlib import sha256
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from ljdis import OPS
from native_test_utils import standalone, trees
from patch_v139 import abc, ad, gcid, jump
from patch_v504 import BASE, BASE_SHA, HERE, MANA, OUTPUT
from resource_tools import decode
from test_v375 import embedded
from verify_v503 import CASES


def fixture():
    # Reuse the real native inventory and cooldown test with the packaged helper.
    cases = CASES.replace("local function fixture(case)\n local now=10000",
                          "local S,_,_,_,_,_,_,E=boot('new')\nlocal function fixture(case)\n local now=10000")
    anchor = " setfenv(install,env)(windows)\n local tick=windows.__gm_potions_v293\n"
    cases = cases.replace(anchor, ''' E.Ux雌,E.FXru胃啪,E.Gly独=u,hero,g
 env.__gm_potion_mana_v504=S.__gm_potion_mana_v504
 setfenv(install,env)(windows)
 local tick=windows.__gm_potions_v293
 local request=env.__gm_potion_mana_v504
 local function demand(cost)
  if not request then return end
  request('hero',cost,u.主角MP,case.hp_cost)
  request('merc',cost,merc.属性.当前法力值)
 end
 if case.cost then demand(case.cost) end
 if case.expired then now=now+3500 end
''')
    cases = cases.replace(' if blue==1 then\n', ''' if case.cost and blue==1 then
  now=now+3000
  assert(tick('tick'))
  assert(bag[1].道具.数量==1 and merc_bag[1].道具.数量==1,'one manual request')
  if case.repeat_cost then
   demand(case.repeat_cost)
   assert(tick('tick'))
   assert(bag[1].道具.数量==0 and merc_bag[1].道具.数量==0,'normal retry requests another potion')
  end
 elseif blue==1 then
''')
    return cases + r'''
local may_drink=skill_requests and 1 or 0
for _,threshold in ipairs({0,20,30,60,95}) do
 fixture{blue=threshold,mp=290,cost=300,blue_used=may_drink}
end
fixture{blue=20,mp=70,cost=100,blue_used=may_drink}
fixture{blue=20,mp=70,cost=160,blue_used=may_drink,repeat_cost=160}
fixture{blue=20,mp=70,cost=100,disabled=true}
fixture{blue=20,mp=70,cost=100,expired=true}
fixture{blue=20,mp=70,cost=304}
fixture{blue=20,mp=100,cost=100}
print('REQUEST_PASS both actors, multiple slider thresholds, exact cost, expiry, cooldown, no forced cast')
'''


def export_cast_gates(work, database, hero_module):
    tree = trees(hero_module)
    cast = hero_module.protos[55]
    end_pc, = (pc for pc, word in enumerate(cast.bc) if OPS[word & 255] == 'KSTR'
               and cast.gc(word >> 16) == b'low_mana')
    # Enter at the real cost calculation, return through its accepted or rejected edge.
    fail_pc = end_pc + 2
    assert cast.bc[fail_pc] == ad('KPRI', 20, 1)
    (work / 'hero_cast.ljbc').write_bytes(standalone(hero_module, tree, 55, {
        0: jump(0, 186, 17), fail_pc + 1: ad('RET1', 20, 2),
        fail_pc + 2: ad('KPRI', 20, 2), fail_pc + 3: ad('RET1', 20, 2),
    }, params=16))
    tree = trees(database)
    merc = database.protos[18045]
    compare = next(pc for pc, word in enumerate(merc.bc) if pc>=66 and word == ad('ISGT', 13, 12))
    failure = compare + 2 + (merc.bc[compare + 1] >> 16) - 32768
    (work / 'merc_cast.ljbc').write_bytes(standalone(database, tree, 18045, {
        0: jump(0, 62, 14), compare + 2: ad('KPRI', 12, 2), compare + 3: ad('RET1', 12, 2),
        failure: ad('RET0', 0, 1),
    }, params=8))


CAST_CASES = r'''
if skill_requests then
 local sandbox=assert(loadfile('sandbox.ljbc'))
 local exported=sandbox(unpack({[12]=S,[13]={}},1,13))
 assert(exported.__gm_potion_mana_v504==S.__gm_potion_mana_v504)
 local requests={}
 local u=E.Ux雌
 local hero=setfenv(assert(loadfile('hero_cast.ljbc')),E)
 local merc=setfenv(assert(loadfile('merc_cast.ljbc')),E)
 local caster={属性={mp=70,maxmp=303},__gm_melee_timing_v208=function() end}
 u.佣兵对象={MP=70}
 E.__gm_potion_mana_v504=function(kind,cost,mp) requests[#requests+1]={kind,cost,mp} end
 local function cast(cost,percent)
  return hero(unpack({caster,[14]={对象={消耗魔法=cost,消耗魔法_百分比=percent,消耗生命=0}},[16]=0,[17]=0},1,16))
 end
 assert(cast(100,false)==false)
 assert(requests[1][1]=='hero' and requests[1][2]==100 and requests[1][3]==70)
 assert(cast(30,true)==false)
 assert(requests[2][2]==91)
 caster.属性.mp=100
 assert(cast(100,false)==true and #requests==2)
 assert(merc(unpack({[8]={消耗魔法=100}},1,8))==nil)
 assert(requests[3][1]=='merc' and requests[3][2]==100 and requests[3][3]==70)
 local sent={}
 local select_spell=assert(loadfile('bot.lj'))({__gm_potion_mana_v504=function(_,cost) sent[#sent+1]=cost end},
  {判断是否在攻击范围=function() end})
 local event={}
 local entry={绑定技能='试验技能',键值=1,事件=event}
 local slot={name='试验技能',entry=entry,event=event}
 local data={消耗魔法=100,施法距离=5,施放位置='目标',目标类型='敌方'}
 local info={对象=data}
 local bot={属性={hp=100,mp=70,maxmp=303},技能信息={试验技能=info},技能释放=function()end,
            __gm_repeat_skill_v229={active=true,slots={[1]=slot}}}
 local target={}
 select_spell(bot,target,100)
 assert(#sent==0,'range probe does not request')
 info.开始CD效果=true
 select_spell(bot,target,100,true)
 assert(#sent==0,'skill is cooling down')
 info.开始CD效果=false
 select_spell(bot,target,100,true)
 assert(#sent==1 and sent[1]==100)
 bot.属性.mp=100
 local range,selected=select_spell(bot,target,100,true)
 assert(range==5 and selected==slot and #sent==1)
end
print('NATIVE_GATE_PASS native manual and mercenary gates, real flat and percentage costs, and bot retry selection')
'''


if __name__ == '__main__':
    previous = embedded(BASE, '1.503')
    candidate = embedded(OUTPUT, '1.504')
    assert sha256(previous[0]).hexdigest() == BASE_SHA
    assert {b.idx for a, b in zip(previous[2][12].protos, candidate[2][12].protos, strict=True)
            if a.bc != b.bc} == {46, 308, 18045, 18047}
    hero_module = decode(candidate[0], (26,))[1][26]
    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('function() return exits end\nend', 'function() return exits end,E\nend')
    runner = HERE / 'native_work/v372-client/lua20_runner.exe'
    results = {}
    with TemporaryDirectory(prefix='guimeng-v504-') as folder:
        work = Path(folder)
        export_cast_gates(work, candidate[2][12], hero_module)
        system = candidate[2][14]
        assert system.protos[421].bc[600] == abc('TGETS', 13, 11, gcid(system.protos[421], MANA))
        (work / 'sandbox.ljbc').write_bytes(standalone(system, trees(system), 421, {
            0: jump(0, 600, 14), 602: ad('RET1', 12, 2),
        }, params=13))
        source = candidate[3].decode('gbk')
        start = source.index(' local function spell_cost(')
        end = source.index(' local function pursued_ranged_enemy(', start)
        (work / 'bot.lj').write_bytes(('local S,G_ROOT=...\nlocal state={}\n'
            'local function finite(v) return type(v)=="number" and v or nil end\n'
            'local function in_attack_range() return true end\n'
            + source[start:end] + '\nreturn select_bot_spell\n').encode('gbk'))
        for version, (data, _, modules, source) in [('v1.503', previous), ('v1.504', candidate)]:
            db = modules[12]
            (work / 'new.res').write_bytes(data)
            (work / 'new.lua').write_bytes(source)
            (work / 'potions.ljbc').write_bytes(standalone(db, trees(db), 312))
            requested = 'true' if version == 'v1.504' else 'false'
            for mode, init in [('interpreted', 'jit.off()'), ('hot', "require('jit.opt').start('hotloop=3')")]:
                script = f'{init}\nlocal updated=true\nlocal skill_requests={requested}\n{boot}\n{fixture()}\n{CAST_CASES}'
                (work / 'verify.lua').write_bytes(script.encode('gbk'))
                completed = run([str(runner), 'verify.lua'], cwd=work, capture_output=True, timeout=30)
                output = (completed.stdout.decode('gbk', 'replace') + completed.stderr.decode('utf-8', 'replace')).strip()
                print(version, mode, output, flush=True)
                assert completed.returncode == 0 and 'NATIVE_GATE_PASS' in output, output
                results[f'{version} {mode}'] = output
    report = {'version': 'v1.504', 'base_sha256': BASE_SHA, 'sha256': sha256(candidate[0]).hexdigest(),
              'runtime_modes': results, 'all_passed': True}
    (HERE.parent / 'docs/reports/validation_v504.json').write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
