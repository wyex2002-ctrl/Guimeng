"""Compare the packaged auto-potion tick with v1.502 using temporary inventories."""

import json
from hashlib import sha256
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v503 import BASE, BASE_SHA, HERE, OUTPUT
from test_v375 import embedded


CASES = r'''
local install=assert(loadfile('potions.ljbc'))
local function fixture(case)
 local now=10000
 local hero={HP=case.hp or 100}
 local merc={HP=hero.HP,属性={当前法力值=case.mp,最大法力值=case.maximum or 303,红恢复量=0,蓝恢复量=0,
             当前生命值=hero.HP,最大生命值=303}}
 local function supplies()
  return {{道具={名称='魔法药_小',子类='消耗品',附加={加蓝=40},数量=2}},
          {道具={名称='金创药_小',子类='消耗品',附加={加血=30},数量=2}}}
 end
 local bag,merc_bag=supplies(),supplies()
 local u={版本选择='来世续缘',主角MP=case.mp,主角MAXMP=merc.属性.最大法力值,主角HP=hero.HP,主角MAXHP=303,
          主角蓝恢复量=0,主角红恢复量=0,佣兵对象=merc,佣兵背包=merc_bag,
          啾啾啵啵=function() return {法治观念=0,技能={}} end}
 local windows={辅助窗口=function()end}
 windows.佣兵窗口=function(action,slot,name)
  if action=='补丁扣除药品' then
   local item=merc_bag[slot].道具
   assert(item.名称==name)
   item.数量=item.数量-1
   return true
  elseif action=='恢复' then
   local field=slot==1 and '当前法力值' or '当前生命值'
   merc.属性[field]=merc.属性[field]+name
  end
 end
 local g={__gm_potion_ms_v294=function() return now end,取控件对象=function(name)
  local slot=tonumber(name:match('%d+$'))
  return bag[slot-30]
 end}
 function g.使用物品(name,args)
  local item=bag[args.__gm_autopotion_slot_v142-30].道具
  assert(name==item.名称)
  item.数量=item.数量-1
  u.主角MP=u.主角MP+(item.附加.加蓝 or 0)
  u.主角HP=u.主角HP+(item.附加.加血 or 0)
  windows.__gm_potions_v293('used',item)
 end
 local env=setmetatable({Ux雌=u,FXru胃啪=hero,Gly独=g,物品格子18={},
                        分割文本=function(name) return {name:match('^(.-)_(.*)$')} end},{__index=_G})
 for _,prefix in ipairs({'','佣兵'}) do
  env[prefix..'加蓝选择框']={选中=case.disabled==true}
  env[prefix..'加蓝滑块条']={位置=case.blue}
  env[prefix..'加红选择框']={选中=false}
  env[prefix..'加红滑块条']={位置=case.red or 0}
 end
 setfenv(install,env)(windows)
 local tick=windows.__gm_potions_v293
 assert(tick('tick'))
 local blue,red=case.blue_used or 0,case.red_used or 0
 for _,inventory in ipairs({bag,merc_bag}) do
  assert(inventory[1].道具.数量==2-blue,'blue '..case.blue..'% at '..case.mp)
  assert(inventory[2].道具.数量==2-red,'red threshold changed')
 end
 assert(u.主角MP==case.mp+40*blue and merc.属性.当前法力值==u.主角MP)
 assert(u.主角HP==hero.HP+30*red and merc.属性.当前生命值==u.主角HP)
 if blue==1 then
  u.主角MP,merc.属性.当前法力值=0,0
  now=now+1100
  assert(tick('tick'))
  assert(bag[1].道具.数量==1 and merc_bag[1].道具.数量==1)
  now=now+1900
  assert(tick('tick'))
  assert(bag[1].道具.数量==0 and merc_bag[1].道具.数量==0)
 end
end
for _=1,40 do
 for _,case in ipairs({{blue=0,mp=0,blue_used=updated and 1 or 0},{blue=0,mp=1},
      {blue=0,mp=0,disabled=true},{blue=0,mp=0,maximum=0},{blue=0,mp=0,hp=0},
      {blue=-1,mp=0},{blue=1,mp=0,blue_used=1},{blue=1,mp=3,blue_used=1},{blue=1,mp=4},
      {blue=70,mp=212,blue_used=1},{blue=70,mp=213},{blue=50,mp=150,hp=5,red=10,blue_used=1,red_used=1},
      {blue=0,mp=100,hp=5,red=0}}) do fixture(case) end
end
print('V503_PASS real potion tick, both inventories, zero MP, other thresholds, red and cooldown')
'''


if __name__ == '__main__':
    previous = embedded(BASE, '1.502')
    candidate = embedded(OUTPUT, '1.503')
    assert sha256(previous[0]).hexdigest() == BASE_SHA
    assert {b.idx for a, b in zip(previous[2][12].protos, candidate[2][12].protos, strict=True)
            if a.bc != b.bc} == {306, 307}
    runtime = HERE / 'native_work/v372-client/lua20_runner.exe'
    results = {}
    with TemporaryDirectory(prefix='guimeng-v503-') as folder:
        work = Path(folder)
        for version, db, updated in [('v1.502', previous[2][12], 'false'), ('v1.503', candidate[2][12], 'true')]:
            (work / 'potions.ljbc').write_bytes(standalone(db, trees(db), 312))
            for mode, init in [('interpreted', 'jit.off()'), ('hot', "require('jit.opt').start('hotloop=3')")]:
                (work / 'verify.lua').write_bytes((f'{init}\nlocal updated={updated}\n' + CASES).encode('gbk'))
                result = run([str(runtime), 'verify.lua'], cwd=work, capture_output=True, timeout=30)
                output = (result.stdout.decode('gbk', 'replace') + result.stderr.decode('utf-8', 'replace')).strip()
                print(version, mode, output, flush=True)
                assert result.returncode == 0 and 'V503_PASS' in output, output
                results[f'{version} {mode}'] = output
    report = {'version': 'v1.503', 'base_sha256': BASE_SHA, 'sha256': sha256(candidate[0]).hexdigest(),
              'runtime_modes': results, 'all_passed': True}
    (HERE.parent / 'docs/reports/validation_v503.json').write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
