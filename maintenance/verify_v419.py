"""Verify ground/tooltip colors and automatic-sale rules in both resources."""

from argparse import ArgumentParser
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from ljdis import OPS
from native_test_utils import standalone, trees
from patch_v139 import ad, jump
from patch_v419 import BASE, HERE, OUTPUT
from resource_tools import decode
from test_v375 import embedded
from verify_v410 import CASES as PICKUP_TIMING


CASES = r'''
local function read(name,env)
 return setfenv(assert(loadfile(name..'.ljbc')),env)
end
local function setup(label)
 local s,role,_,_,_,_,_,e=boot(label)
 local u,g=e.Ux雌,e.Gly独
 u.版本选择='来世续缘'
 u.胚子考虑=function() return {行会选中={}} end
 u.啾啾啵啵=function() return role end
 u.主角装备几率=0
 u.粑粑麻麻=function() return 0 end
 g.取随机数=function(_,hi) return hi end
 local cfg=assert(loadfile('config.ljbc'))()
 u.独角兽下=function() return cfg end
 local function item(name,kind,count)
  return {名称=name,显示名=name,分类='装备',子类=kind,职业要求='战士',
          颜色值=-1,价格=101,叠加=0,属性={最大破坏=3},附加={条数=count}}
 end
 g.取道具信息_名称=function(name)
  local tpl=item(name,'项链')
  tpl.最大破坏=3
  if name=='测试装备' then return setmetatable(tpl,{__index=function() return 0 end}) end
  return tpl
 end
 e.物品格子18={}
 e.是否为调试版=function() return false end
 e.文本加解密=function(x) return x end
 e.__gm_affix_v392=s.__gm_affix_v392
 e.table=setmetatable({copy=function(t)
  local dst={} for k,v in pairs(t) do dst[k]=v end return dst
 end},{__index=table})
 local make=read(label..'_generator',e)
 local ground=read('ground_title',e)
 local hover=read('tooltip_end',e)
 local bank=e.FXru胃啪
 bank.金币=0
 local hero=s.Hero
 s.控制对象=hero
 s.Game_State=1
 e.Ae冻集={屏幕焦点=true}
 local map={地图格子列数=30,地图格子行数=30,地面物品组={},到逻辑格子=function(x,y) return x+y*30 end}
 e.Q_地图={__gm_range_state=map}
 e.Sys={get=function(key)
  if key=='hero' or key=='控制对象' then return hero end
  if key=='item_arr' then return s.包裹物品组 end
  return {}
 end,run=function(action,id)
  assert(action=='fun')
  if id==2 then return true,true end
  return true,false
 end}
 local free=1
 g.取包裹空位=function(kind) return kind=='不限制' and free or 0 end
 local function on_ground(it,amount,cb)
  map.地面物品组[310]=map.地面物品组[310] or {}
  local o={物品=it,格子={x=10,y=10},数量=amount or 1,Hero={回调脚本={拾取=cb or 1}},落地=true}
  o.拾取=function(self) self.捡进包=true; self.已经消失=true; return true end
  table.insert(map.地面物品组[310],o)
  e.__gm_ground_landed_v410(o)
  return o
 end
 local payout=0
 u.窗口相关={界面切换=function(pay,_,tag)
  assert(tag=='__gm_alt_sale_v283')
  bank.金币=bank.金币+pay
  payout=payout+1
 end}
 hero.地图格子={x=10,y=10}
 local t=0
 e.引擎.取运行时间=function() return t/1000 end
 local function scan(mode,manual)
  t=t+2000
  return s.__gm_run_range_pickup_v299(u,g,not manual,mode,t)
 end
 return {s=s,u=u,g=g,item=item,bank=bank,on_ground=on_ground,scan=scan,make=make,
  ground=ground,hover=hover,payout=function() return payout end,
  full=function() free=0 end,clear=function() map.地面物品组[310]={} end}
end
local old,new=setup('old'),setup('new')
for i,p in ipairs({old,new}) do
 local blood=p.item('血花落照','项链')
 local emblem=p.item('火之印记','饰品')
 assert(p.s.__gm_can_bulk_sell_v300(blood,1,p.g,p.u)==(i==1))
 assert(p.s.__gm_check_plain_white_v333(emblem,p.g,p.u)==(i==1))
 local held=p.on_ground(blood)
 assert(p.scan(2) and held.已经消失)
 assert((held.捡进包==true)==(i==2))
 local rare=p.item('草鞋','鞋子')
 rare.颜色值=-21198
 assert(p.s.__gm_can_bulk_sell_v300(rare,1,p.g,p.u)==(i==1))
 rare.颜色值=-1
 rare.附加.条数=false
 assert(p.s.__gm_can_bulk_sell_v300(rare,1,p.g,p.u)==(i==1))
end

for count,saved in pairs({[5]=-1520520,[6]=-21198}) do
 local expected=count==5 and -21198 or -1520520
 local generated=new.make('测试装备',150,count+1)
 assert(generated.附加.条数==count and generated.颜色值==expected)
 assert(generated.价格==math.ceil(101*(count==5 and 2.5 or 5)))
 for _,with_marker in ipairs({false,true}) do
  local item=new.item('草鞋','鞋子',count)
  item.颜色值=saved
  item.附加.__gm_affix_tier_v392=with_marker and 1 or nil
  assert(new.ground(item)==expected and item.颜色值==saved)
  local text=new.hover('#md#f(宋_9_炭灰,#c(-1)草鞋)\n重量:1',item,{})
  assert(tonumber(text:match('#c%((%-?%d+)%)'))%4294967296==expected%4294967296)
 end
end

local function plain(c) return c.item('草鞋','鞋子') end
local function good(c) return c.item('草鞋','鞋子',3) end
local function keep(c) return c.item('草鞋','鞋子',4) end
local function material(name,shop)
 return {名称=name,分类='道具',子类='其他',价格=15,叠加=1,附加={商店=shop,叠加上限=999}}
end
for _,mode in ipairs({3,1,2}) do
 new.clear()
 local a,b,c=new.on_ground(plain(new)),new.on_ground(good(new)),new.on_ground(keep(new))
 local book=new.on_ground(material('火球术','书店'))
 local rare_book=new.on_ground(material('四级大火球','书店'))
 local loot=new.on_ground(material('食人花树叶','材料店'),4)
 local boss=new.on_ground(material('沃玛号角','材料店'))
 local seal=new.on_ground(new.item('火之印记','饰品'))
 local denied=new.on_ground(plain(new),1,2)
 local before,calls=new.bank.金币,new.payout()
 assert(new.scan(mode))
 assert(a.已经消失 and b.已经消失 and c.捡进包 and rare_book.捡进包 and boss.捡进包 and seal.捡进包)
 if mode==3 then
  assert(a.捡进包 and b.捡进包 and book.捡进包 and loot.捡进包 and new.bank.金币==before)
 elseif mode==1 then
  assert(not a.捡进包 and b.捡进包 and book.捡进包 and loot.捡进包 and new.bank.金币==before+51)
 else
  assert(not a.捡进包 and not b.捡进包 and not book.捡进包 and not loot.捡进包)
  assert(new.bank.金币==before+51+51+8+4*8 and new.payout()==calls+1)
 end
 if mode~=3 then assert(not denied.已经消失) end
end
new.clear()
local manual=new.on_ground(good(new))
assert(new.scan(2,true) and manual.捡进包)
new.clear()
new.full()
local full=new.on_ground(keep(new))
local sellable=new.on_ground(good(new))
assert(new.scan(2) and not full.已经消失 and sellable.已经消失)

for i,p in ipairs({old,new}) do
 p.clear()
 local special=good(p)
 special.价格=2000000
 local expensive=p.on_ground(special)
 p.u.窗口相关.界面切换=function() return end
 local before=p.bank.金币
 assert(p.scan(2) and p.bank.金币==before)
 assert((expensive.已经消失==true)==(i==1))
 if i==2 then
  p.u.窗口相关.界面切换=function(pay) p.bank.金币=p.bank.金币+pay; error('after credit') end
  assert(p.scan(2) and expensive.已经消失 and p.bank.金币==before+1000000)
  assert(p.scan(2) and p.bank.金币==before+1000000)
 end
end
print('PASS real palette paths, all three modes, protected gear, books and materials, Alt and settlement')
'''


def verify(candidate, runtime):
    old_data, before, old, old_source = embedded(BASE, '1.418')
    data, after, current, source = embedded(candidate, '1.419')
    assert [i for i in range(after.protos[0].nkgc)
            if after.protos[0].gc(i) != before.protos[0].gc(i)] == [12, 14]
    assert {p.idx for p, q in zip(current[12].protos, old[12].protos, strict=True)
            if p.raw != q.raw} == {76, 196, 22232}
    assert all(old[14].protos[i].raw == current[14].protos[i].raw for i in (99, 253, 428))
    assert b'local WAL_INTERVAL_MS=3000' in source
    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('function() return exits end', 'function() return exits end,E')
    case = (HERE / 'pickup_regression_v384.lua').read_text(encoding='utf-8-sig')
    button = case[:case.index('local box=')].replace('#c(-1)【只拾取，不出售】', '#c(-1)【拾取】不出售物品')
    button = button.replace(
        "assert(tip:find('【普通自动拾取】',1,true) and tip:find('【自动拾取+自动出售】',1,true))",
        "assert(tip:find('【拾取】只出售白装',1,true) and tip:find('1～3 词条装备',1,true))")
    timing = "\ndo\nlocal game,_,_,_,_,_,_,env=boot('new')\nlocal U,G=env.Ux雌,env.Gly独\n" + case[
        case.index('local box='):case.index('hero.地图格子={x=10,y=10}')] + PICKUP_TIMING + "\nend\n"
    db = current[12]
    ground = decode(data, (76,))[1][76]
    dt, gt = trees(db), trees(ground)
    label = ground.protos[1]
    start = next(i for i, w in enumerate(label.bc) if w == ad('MOV', 14, 9))
    end = next(i for i, w in enumerate(label.bc[start:], start) if OPS[w&255]=='FNEW')
    with TemporaryDirectory(prefix='guimeng-v419-') as folder:
        path = Path(folder)
        for side, res, script, scripts in (('old', old_data, old_source, old[12]),
                                           ('new', data, source, db)):
            (path / (side+'.res')).write_bytes(res)
            (path / (side+'.lua')).write_bytes(script)
            (path / (side+'_generator.ljbc')).write_bytes(standalone(scripts, trees(scripts), 196))
        for name, module, tree, idx, edits in (
            ('config', db, dt, 143, {0: jump(0, 1238), 1251: ad('RET1', 2, 2)}),
            ('tooltip_end', db, dt, 320, {}),
            ('ground_title', ground, gt, 1, {0: ad('MOV', 9, 0), 1: jump(1, start, 17), end: ad('RET1', 9, 2)}),
            ('native_land', ground, gt, 5, {134: ad('RET0', 0, 1)}),
            ('native_instant', ground, gt, 1, {0: jump(0, 363, 6), 376: ad('RET0', 0, 1)}),
        ):
            (path / (name+'.ljbc')).write_bytes(standalone(module, tree, idx, edits))
        for hot in ('', "require('jit.opt').start('hotloop=1','hotexit=1')\n"):
            (path / 'verify.lua').write_bytes((hot + boot + '\ndo\n' + button + '\nend\n' + CASES + timing).encode('gbk'))
            run([str(runtime.resolve()), 'verify.lua'], cwd=path, check=True, timeout=35)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--runtime', type=Path, required=True)
    args = parser.parse_args()
    verify(args.resource, args.runtime)
