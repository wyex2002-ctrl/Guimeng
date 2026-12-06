"""Exercise the v1.444 controller with the game's native player routines."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v139 import ad, jump
from patch_v444 import BASE, BASE_SHA, HERE, NEW, OLD, OUTPUT, edit_runtime
from resource_tools import decode
from test_v375 import embedded
from verify_v433 import runtime_and_core


CASES = r"""
if mode=='hot' then require('jit.opt').start('hotloop=1','hotexit=1') end
local function fixture(version)
 local S,_,_,clock,_,_,exits,E=boot(version,'fallback')
 local ab=assert(S.__gm_autobattle_v439)
 local st=ab.get_state()
 local U=E.Ux雌
 U.胚子考虑=function() return {} end
 U.地图名称='测试地图'
 local function native(name,upval)
  local fn=setfenv(assert(loadfile(name..'.ljbc')),E)
  if upval then assert(debug.setupvalue(fn,1,upval)) end
  return fn
 end
 local native_get=native('sys_get',S)
 E.Sys={get=function(k,name)
  if k=='skill' then assert(name=='普通攻击');return {目标类型='敌方'} end
  return native_get(k,name)
 end}
 E.取两格子间距离=function(x,y,a,b) return math.max(math.abs(x-a),math.abs(y-b)) end
 -- Entering the map can leave the trigger set on an inactive screen mask.
 E.Ae冻集={UI焦点=false,鼠标_地图格子={x=12,y=11},遮罩信息={启动=false,触发=true}}
 E.L常量={键_鼠标左=1,键_鼠标右=2}
 local input
 E.引擎.取按键按下=function(_,key) return input==key end
 E.核心.取两点间方向=function() return 1 end
 local paths,walks,hits={},0,0
 local ground={}
 E.Q_地图={取格子信息=function() return 0 end,
  __gm_range_state={地面物品组=ground,到逻辑格子=function(x,y)return y*120+x end,
     地图格子行数=120,地图格子列数=120},
  取回路径=function(x,y,tx,ty)
   paths[#paths+1]={tx,ty}
   local out={}
   while x~=tx or y~=ty do
    x=x+(x==tx and 0 or (x<tx and 1 or -1))
    y=y+(y==ty and 0 or (y<ty and 1 or -1))
    out[#out+1]={x=x,y=y}
   end
   return out
  end}
 local h={地图格子={x=10,y=10},地图坐标={x=10,y=10},锚点x=0,锚点y=0,
  当前状态=0,抵达目标点=true,移动步幅={x=0,y=0},施法速度=1,攻击速度_计次=500,
  主角配置={绑定技能='普通攻击',右键技能='无'},
  属性={hp=100,攻击距离=1,右键攻击距离=1,移动速度=5,攻击速度=1,攻击速度倍数=1},
  __gm_melee_timing_v208=function(_,op) return op=='gate' end,取状态列表=function() return {} end}
 h.改变动作=function(self,action) self.当前状态=action end
 h.移动到=function(self,_,x,y) walks=walks+1; self.目标格子={x=x,y=y};self.当前状态=1;return true end
 h.设置读条=function() end
 h.技能释放=function(self,skill,manual,target)
  if skill=='无' then return false end
  assert(skill=='普通攻击' and target and self.攻击目标==target)
  hits=hits+1;self.当前状态=3
  return true
 end
 h.停止=native('stop')
 h.寻找路径=native('find')
 h.移动_寻路=native('walk')
 h.移动_自动寻路=native('old_move')
 h.开始物理攻击动作=native('attack')
 h.输入控制=function(self) if input then native('manual')(self) end end
 E.FXru胃啪=h
 S.Hero,S.控制对象=h,h
 return {S=S,h=h,E=E,ab=ab,st=st,U=U,paths=paths,ground=ground,
         time=function(ms) clock(ms/1000) end,key=function(key) input=key end,
         hits=function() return hits end,walks=function() return walks end,exits=exits}
end

local function mob(x,y,boss)
 return {所属阵营='敌方',敌方=true,可视=true,是否有效=true,
  地图格子={x=x,y=y},地图坐标={x=x,y=y},原始格子={x=x,y=y},锚点x=0,锚点y=0,
  属性={hp=100,附加=boss and {BOSS=1} or {},名称=boss and '首领' or '小怪'}}
end
local f=fixture('old')
f.S.屏幕事件组={mob(11,10)}
assert(f.ab.set_mode(1,true)==1 and f.ab.tick(1000) and f.h.攻击目标 and f.hits()==0)
assert(f.h.技能模式==0)
f.h:开始物理攻击动作(nil,true)
assert(f.hits()==0,'v1.443 repro: the unbound right-click attack never dispatches a normal attack')
f.ab.stop('关闭',true)
assert(f.h.攻击目标,'v1.443 repro: the native attack target survives stop')

f=fixture('new')
local boss=mob(46,10,true)
f.S.屏幕事件组={boss}
assert(f.ab.set_mode(1,true)==1 and f.ab.tick(1000))
assert(#f.paths==1 and f.walks()==1 and #f.h.自动寻路==16 and not f.h.攻击目标)
assert(f.ab.tick(1100) and f.ab.tick(1200) and #f.paths==1 and f.walks()==1)
f.h.自动寻路=nil;f.h.地图格子={x=26,y=10};f.h.当前状态=0
assert(f.ab.tick(1300) and #f.paths==2)
f.h.地图格子={x=45,y=10}
assert(f.ab.tick(1400) and f.h.攻击目标==boss and not f.h.自动寻路 and f.hits()==1)
assert(f.ab.tick(1500) and f.hits()==1)
f.h.当前状态=0;f.h.攻击速度_计次=500
assert(f.ab.tick(1600) and f.hits()==2)
f.ab.stop('关闭',true)
assert(not f.h.攻击目标 and not f.h.自动寻路 and f.hits()==2)

f=fixture('new')
f.S.屏幕事件组={mob(20,10)}
assert(f.ab.set_mode(1,true)==1 and f.ab.tick(1000) and f.h.自动寻路)
assert(f.ab.hook_hero_input())
f.time(1100);f.key(1);f.h:输入控制();f.key(nil)
assert(f.st.paused and not f.h.自动寻路 and f.h.移动目标.格子.x==12)
assert(f.ab.tick(2600) and f.st.paused and #f.paths==1)
f.time(2700);f.key(1);f.h:输入控制();f.key(nil)
assert(f.ab.tick(4600) and f.st.paused)
assert(f.ab.tick(4800) and not f.st.paused)
f.E.仓库窗口2={可视=true}
assert(f.ab.tick(5000)==false and f.st.mode==0 and not f.h.自动寻路)

f=fixture('new')
boss=mob(11,10,true)
local distant=mob(90,10,true)
f.S.屏幕事件组={boss}
assert(f.ab.set_mode(2,true)==2 and f.ab.tick(1000) and f.hits()==1 and not f.st.guard)
boss.属性.hp=0;f.h.当前状态=0
f.S.屏幕事件组={distant}
assert(f.ab.tick(1100) and f.st.guard.x==11 and not f.h.攻击目标 and #f.paths==0)
f.S.屏幕事件组={}
assert(f.ab.tick(1200) and f.st.mode==2 and f.st.guard.x==11)
local guard_mob=mob(18,10)
f.S.屏幕事件组={guard_mob,distant}
assert(f.ab.tick(1300) and f.st.target==guard_mob)
f.h.自动寻路=nil;f.h.当前状态=0
guard_mob.地图格子.x=21
assert(f.ab.tick(1400) and f.st.target==guard_mob and f.st.guard.x==11)
guard_mob.地图格子.x=24
assert(f.ab.tick(1500) and not f.st.target and f.st.guard.x==11)
boss.属性.hp=100
f.S.屏幕事件组={boss,distant}
f.h.攻击速度_计次=500
assert(f.ab.tick(1600) and f.st.target==boss and f.hits()==2 and f.st.guard.x==11)

f=fixture('new')
boss=mob(46,10,true)
f.S.屏幕事件组={boss}
assert(f.ab.set_mode(2,true)==2 and f.ab.tick(1000))
assert(f.ab.tick(3600) and f.st.blacklist[boss] and not f.st.guard and not f.h.攻击目标)

f=fixture('new')
f.S.__gm_set_auto_pickup_mode_v300(3,true)
f.ground[1211]={{物品={名称='草鞋'}}}
f.S.屏幕事件组={mob(46,10)}
assert(f.ab.set_mode(1,true)==1 and f.ab.tick(1000) and #f.paths==0)
assert(f.ab.tick(2900) and #f.paths==0)
f.ground[1211]=nil
assert(f.ab.tick(3100) and #f.paths==1)
f.ab.stop(nil,true);f.h.当前状态=0
f.ground[1211]={{物品={名称='草鞋'}}}
assert(f.ab.set_mode(1,true)==1 and f.ab.tick(4000) and #f.paths==1)
assert(f.ab.tick(6800) and #f.paths==2,'full bag or failed pickup must not hold roaming forever')

f=fixture('new')
local portal={标记='地图传送',地图格子={x=17,y=10}}
local other=mob(46,10)
f.S.屏幕事件组={portal,other}
assert(f.ab.set_mode(1,true)==1 and f.ab.tick(1000) and not f.h.自动寻路 and f.st.blacklist[other])
f.S.屏幕事件组={mob(11,10)}
for i=1,200 do
 assert(f.ab.tick(1100+i*100))
 f.h.当前状态=0;f.h.攻击速度_计次=500
end
assert(f.hits()==200 and f.exits()==0)
f.E.Q_地图.__gm_range_state={}
assert(f.ab.tick(22000)==false and not f.h.攻击目标)
print('AUTOBATTLE_V444_PASS',mode,'native melee handoff, stop, path, manual, boss anchor, pickup and map exit')
"""


def verify(resource, runtime, report):
    original, before, old_modules, old_source = embedded(BASE, OLD.decode())
    data, after, new_modules, new_source = embedded(resource, NEW.decode())
    assert sha256(original).hexdigest() == BASE_SHA and data[-10:] == original[-10:]
    assert runtime_and_core(new_source) == runtime_and_core(edit_runtime(old_source))
    assert [i for i in range(before.protos[0].nkgc)
            if before.protos[0].gc(i) != after.protos[0].gc(i)] == [12, 14]
    for mid in (12, 14):
        assert all(i.bc == j.bc and i.frame == j.frame for i, j in
                   zip(old_modules[mid].protos, new_modules[mid].protos, strict=True))
    _, native = decode(data, (26,))
    player = native[26]
    subtrees = trees(player)
    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('function() return exits end\nend', 'function() return exits end,E\nend')
    outputs = {}
    with TemporaryDirectory(prefix='guimeng-autobattle-v444-') as directory:
        work = Path(directory)
        payload = {'old.res': original, 'new.res': data, 'old.lua': old_source, 'new.lua': new_source}
        for name, idx in (('stop',71),('find',32),('walk',33),('old_move',34),('attack',28)):
            payload[name + '.ljbc'] = standalone(player, subtrees, idx)
        payload['manual.ljbc'] = standalone(player, subtrees, 26, {0:jump(0,319,2),331:ad('RET0',0,1)})
        system = new_modules[14]
        payload['sys_get.ljbc'] = standalone(system, trees(system), 460)
        for name, contents in payload.items():
            (work / name).write_bytes(contents)
        for mode in ('normal', 'hot'):
            (work / 'verify.lua').write_bytes((f'local mode={mode!r}\n' + boot + CASES).encode('gbk'))
            result = run([str(runtime), 'verify.lua'], cwd=work, capture_output=True, timeout=40)
            output = (result.stdout + result.stderr).decode('gbk', 'replace').strip()
            print(output)
            assert result.returncode == 0 and 'AUTOBATTLE_V444_PASS' in output, (mode, output)
            outputs[mode] = output
    report.write_text(json.dumps({'version': 'v1.444', 'base': 'v1.443', 'bytes': len(data),
                                  'sha256': sha256(data).hexdigest(), 'database_bytecode_changed': False,
                                  'isolated_windows_x86_luajit_2_0': outputs,
                                  'all_passed': True},
                                 ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--runtime', type=Path, required=True)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--report', type=Path, default=HERE.parent / 'docs/reports/validation_v444.json')
    args = parser.parse_args()
    verify(args.resource, args.runtime.resolve(), args.report)
