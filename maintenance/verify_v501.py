"""Verify the compact combat and diagnostic log sinks against v1.500."""

import json
from hashlib import sha256

from patch_v501 import BASE, BASE_SHA, HERE, OUTPUT
from test_v375 import embedded
from verify_v498 import exercise
from verify_v500 import LOG_CASES


COMPACT_CASES = r'''
local function has(text,part)
 assert(text:find(part,1,true),part..' is missing:\n'..text)
end
local function absent(text,part)
 assert(not text:find(part,1,true),part..' was not removed')
end
local hero=E.FXru胃啪
local target=targets[ids[1]]
local log=S.__gm_combat_log_v474
local function status(name,config)
 log('status_applied',{状态={标识=name},来源对象=hero,作用对象=target,持续时间=10,触发间隔=0,
                      配置表=config,属性={生命值=0,法力值=0}})
end
status('增加命中',{})
status('主角攻击中',{})
status('灰色药粉图标',{})
status('魔法盾',{伤害减免=40,抵抗真伤=25})
status('阴阳法环',{最大魔防=18})
status('增加命中',{最大防御=6})
local function damage(dst,_,amount)
  local left=dst.属性.hp-amount
  if left<0 then log('health_loss',dst,left) end
  dst.属性.hp=math.max(0,left)
end
log('start',hero,target,'测试元素和暴击')
log('attack_panel','hero',target,{伤害方式='破坏'},30,80)
log('attack_range','hero',target,30,80)
log('attack_draw','hero',target,60,0,60,false)
log('attack_scale','hero',target,2,1)
log('attack_bonus','hero',target,0)
log('pierce_roll','hero',target,17,40,30)
log('element','hero',target,120,0,6,106,{delta=20,factor=0.85,log_key='攻冰元素',log_points=20,
    log_resist=3,log_original_resist=4,log_resist_units=3,log_element_scale=1,log_dodge=0,log_dodged=0,physical=true},2,
    {main=96,added=16,main_ready=81.6,added_ready=13.6,after_defense=89.2,final=80.28,
     shield_pct=20,shield=28,other_pct=10,other_loss=8.92,element_net=-22.8})
log('script_crit','hero',target,80.28,125,101)
target.属性.hp=90
log('apply_hit',damage,'测试元素和暴击',target,hero,101,true)
assert(target.属性.hp==0)
target.属性.hp=30
local buff={来源对象=hero,作用对象=target,状态={标识='灰色药粉'},绑定技能='施毒术'}
log('periodic_damage',damage,buff,target,hero,9,false)
assert(target.属性.hp==21)
log('periodic_hp',function(dst,amount) dst.属性.hp=dst.属性.hp+amount end,buff,target,7,0)
assert(target.属性.hp==28)
local _,text=log_rows()
has(text,'状态=魔法盾'); has(text,'伤害减免百分比=40'); has(text,'破防抵抗=25')
has(text,'状态=阴阳法环'); has(text,'效果=最大魔防=18'); has(text,'效果=最大防御=6')
has(text,'破防掷点=17  破防判定阈值=40  目标破防抵抗=30  掷点判定=触发')
has(text,'目标原始元素抗性=4'); has(text,'目标元素抗性=3'); has(text,'元素整体倍率=0.85')
has(text,'护盾吸收=28  送入结算=101  实际扣血=90'); has(text,'过杀=11')
has(text,'持续伤害'); has(text,'实际扣血=9'); has(text,'持续治疗'); has(text,'即时到账=7')
if compact then
 for _,part in ipairs({'状态=主角攻击中','状态=灰色药粉图标','抽值下限=','实际采用值=',
    '暴击伤害=','技能固定伤害=0','目标元素抗性换算值=','即时未到账=0','效果=伤害减免=40'}) do
  absent(text,part)
 end
else
 has(text,'状态=主角攻击中'); has(text,'暴击伤害=101'); has(text,'抽值下限=30')
end

local time_prefix='2026-12-11 01:04:'
local first=time_prefix..'01 '
local last=time_prefix..'02 '
local trace='stack traceback:\r\n\t[C]: in function \'pcall\'\r\n\t[C]: in function \'pcall\'\r\n'
local repeated=first..'skill.hero.distance 1 state=1 script=13\r\n'
               ..last..'skill.hero.distance 1 state=1 script=13\r\n'
               ..last..'skill.hero.distance 2 state=1 script=13\r\n'
local files_written={}
E.核心.写到文件=function(path,data) files_written[path]=data; return true,nil,7 end
local function write_run(path,content)
 local fn=setfenv(assert(loadfile('670.ljbc')),E)
 assert(debug.setupvalue(fn,1,path)); assert(debug.setupvalue(fn,2,content))
 local ok,middle,last_result=fn()
 assert(ok and middle==nil and last_result==7 and files_written[path])
 return files_written[path]
end
local function write_detail(name,content)
 local fn=setfenv(assert(loadfile('692.ljbc')),E)
 assert(debug.setupvalue(fn,1,E.核心)); assert(debug.setupvalue(fn,2,name))
 assert(debug.setupvalue(fn,3,content)); fn()
 return assert(files_written['Log/'..name])
end
local error_content='=== TEST ===\r\n'..trace..'--- recent stages ---\r\n'..repeated
local run_log=write_run('Log/guimeng_run_latest.txt',repeated)
local error_log=write_run('Log/guimeng_error_latest.txt',error_content)
local perf=first..'#1 perf.frame update_max_ms=20 state=1 script=13\r\n'
local critical_log=write_detail('guimeng_critical_latest.txt',perf..first..'#4 script.run.error TEST\r\n'..trace)
local detail_log=write_detail('guimeng_detail_latest.txt',perf..first..'#2 script.run.enter call=1000\r\n'
                  ..last..'#3 script.run.return call=1000 results=1\r\n')
assert(write_run('GameDate/临时测试.dat',repeated)==repeated)
has(error_log,trace); has(run_log,'skill.hero.distance 2'); has(critical_log,'script.run.error TEST'); has(critical_log,trace)
has(detail_log,'perf.frame update_max_ms=20')
if compact then
 has(run_log,'[重复 2 次'); has(error_log,'[重复 2 次')
 has(critical_log,'details=guimeng_detail_latest.txt'); absent(critical_log,'perf.frame update_max_ms=20')
 has(detail_log,'script.run.samples enter=1 return=1')
 local format=assert(E.__gm_diagnostic_compact_v501)
 local part='frame=1 phase=hero_update sid=71 target.change actor=0 field='
 local tail=' old_hp=20 new_hp=11\r\n'
 local native=trace..'@1 '..part..'攻击目标'..tail..'@2 '..part..'远程目标'..tail
 local compact_native=format('format','Log/guimeng_native_watch_latest.txt',native)
 has(compact_native,'field=攻击目标,远程目标'); has(compact_native,'[同一变化 @2]'); has(compact_native,trace)
 local steps='#1 frame=1 stage=enter id=0 hp=20\r\n#2 frame=1 stage=target id=0 hp=20\r\n#3 frame=1 stage=end id=0 hp=11\r\n'
 local compact_steps=format('format','Log/guimeng_skill_steps_latest.txt',steps)
 has(compact_steps,'stage=target [角色状态同上]'); has(compact_steps,'stage=end id=0 hp=11')
else
 assert(run_log==repeated and error_log==error_content)
 has(critical_log,'perf.frame update_max_ms=20')
end
assert(exits()==0)
print('COMPACT_LOG_PASS poison row merge, hit and periodic reconciliation, native diagnostic sinks and intact error stacks')
'''


if __name__ == '__main__':
    previous = embedded(BASE, '1.500')
    candidate = embedded(OUTPUT, '1.501')
    assert sha256(previous[0]).hexdigest() == BASE_SHA
    old_root, new_root = previous[1].protos[0], candidate[1].protos[0]
    assert [i for i in range(old_root.nkgc) if old_root.gc(i) != new_root.gc(i)] == [12, 14]
    for module, expected in ((12, set()), (14, {670, 692, 740, 764})):
        assert {after.idx for before, after in zip(previous[2][module].protos, candidate[2][module].protos, strict=True)
                if before.bc != after.bc} == expected
    results = exercise([('v1.500', 3, previous), ('v1.501', 3, candidate)], LOG_CASES + COMPACT_CASES, (670, 692))
    assert all('COMPACT_LOG_PASS' in result for result in results.values())
    report = {'version': 'v1.501', 'base_sha256': BASE_SHA, 'sha256': sha256(candidate[0]).hexdigest(),
              'runtime_modes': results, 'all_passed': True}
    destination = HERE.parent / 'docs/reports/validation_v501.json'
    destination.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
