"""Exercise the shipped LuaJIT entry points with old and current item data."""

from argparse import ArgumentParser
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from ljdis import OPS
from native_test_utils import standalone, trees
from patch_v139 import ad, gcid, jump
from patch_v417 import BASE, GROUND_TITLE, HERE, OUTPUT
from resource_tools import decode
from test_v375 import embedded


CASES = r'''
local game,role,_,_,_,_,_,env=boot('new')
local U,G=env.Ux雌,env.Gly独
local affix=game.__gm_affix_v392
local player={主角格子={}}
local controls={}
for i=1,450 do
 if i<14 or i>17 then controls['物品格子'..i]={} end
end
U.胚子考虑=function() return player end
G.取控件对象=function(name) return controls[name] end
local function native(name,context)
 return setfenv(assert(loadfile(name..'.ljbc')),context or env)
end
local slots=native('slots')
for _,story in ipairs({'前尘忆梦','来世续缘'}) do
 U.版本选择=story
 player.主角格子={}
 slots(nil,nil,nil,nil)
 local modern=story=='来世续缘'
 assert(#player.主角格子==(modern and 450 or 446))
 assert(player.主角格子[123]==controls[modern and '物品格子123' or '物品格子127'])
end
assert(type(player.主角格子[14])=='table' and player.主角格子[14].道具==nil)
local bag,warehouse=controls.物品格子31,controls.物品格子127
local used={}
bag.道具={名称='精炼原石',极品倍率=11}
warehouse.道具={名称='精炼原石',极品倍率=19}
bag.重置道具=function() used.bag=true end
warehouse.重置道具=function() used.warehouse=true end
G.取物品数量=function() return 1 end
role.行会={佳能={}}
env.是否为调试版=function() return false end
assert(native('guild')('洗脸')==11 and used.bag and not used.warehouse)
bag.道具=nil
assert(native('guild')('洗脸')=='失败' and not used.warehouse)

local label=native('ground')
local finish=native('ground_helper')
local colors={-7876885,-7876885,-11760129,-256,-1520520,-21198}
for n=1,6 do
 local item={名称='草鞋',分类='装备',附加={条数=n,__gm_affix_tier_v392=1},颜色值=colors[n]}
 assert(finish(item,label(item),{})==colors[n])
 item.附加.__gm_affix_tier_v392=nil
 assert(label(item)==colors[n])
 if n>=3 then
  U.版本选择='前尘忆梦'
  assert(label(item)~=colors[n])
  U.版本选择='来世续缘'
 end
end
local legacy={名称='草鞋',分类='装备',附加={条数=7},颜色值=colors[6]}
assert(label(legacy)==colors[6])
assert(finish({名称='金币',分类='特殊'},-256,{})==-1)

local cfg=assert(loadfile('config.ljbc'))()
local first,tier=500,1
local function random(lo,hi)
 if hi==5000 then return first end
 if hi==100 then return tier end
 return hi
end
local function fresh(name)
 return setmetatable({名称=name,子类='戒指',分类='装备',职业要求='战士',附加={},价格=100},
        {__index=function() return 0 end})
end
local function copy(t) local o={} for k,v in pairs(t) do o[k]=v end return o end
local rng={取随机数=random,取道具信息_名称=fresh}
local helper={版本选择='来世续缘',主角装备几率=0,独角兽下=function() return cfg end,
              粑粑麻麻=function() return 0 end,胚子考虑=function() return {行会选中={}} end,
              啾啾啵啵=function() return {} end}
local context={物品格子18={},table={copy=copy,remove=table.remove},文本加解密=function(x) return x end,
 Ux雌=helper,Gly独=rng,__gm_affix_v392=affix,math=math,是否为调试版=function() return false end}
local gen=native('generator',context)
local count={}
local prices={150,150,250,250,250,500}
for i=1,100 do
 tier=i
 local item=gen('测试装备',5)
 local n=item.附加.条数
 assert(item.附加.等级==15 and item.价格==prices[n] and item.颜色值==colors[n])
 count[n]=(count[n] or 0)+1
end
for n,c in pairs({[2]=42,[3]=26,[4]=18,[5]=10,[6]=4}) do assert(count[n]==c) end
first=501
assert(not gen('测试装备',150).附加.条数)
for _,requested in ipairs({7,8,9,99}) do
 local item=gen('测试装备',150,requested)
 assert(item.附加.条数==6 and item.价格==500 and item.颜色值==colors[6])
end

local forge=native('forge',context)
local modern=fresh('测试装备')
modern.附加={条数=6,__gm_affix_tier_v392=1}
local old_six=fresh('测试装备')
old_six.附加={条数=6}
local function near(a,b) assert(math.abs(a-b)<1e-8,tostring(a)..' vs '..tostring(b)) end
near(forge(modern,'最大破坏'),cfg.极品数值.最大破坏*1.5)
near(forge(old_six,'最大破坏'),cfg.极品数值.最大破坏*1.3)
assert(modern.附加.条数==6)
U.版本选择='前尘忆梦'
assert(forge(modern,'最大破坏')==forge(old_six,'最大破坏'))
U.版本选择='来世续缘'

local function quote(file)
 return setfenv(assert(loadfile(file..'.lua')),env)()
end
local old_quote,new_quote=quote('old_quote'),quote('new_quote')
local emblem={名称='血花落照',分类='装备',子类='饰品',价格=100}
local quest={名称='任务装备',分类='装备',任务关联=true,价格=100}
local reinforced={名称='草鞋',分类='装备',子类='鞋子',价格=100,附加={条数=6,强化装备=1}}
assert(old_quote(emblem,U)==50 and not new_quote(emblem,U))
assert(old_quote(quest,U)==50 and not new_quote(quest,U))
assert(new_quote(reinforced,U)==50)
assert(not game.__gm_can_bulk_sell_v300(emblem,nil,G,U))
assert(not game.__gm_can_bulk_sell_v300(reinforced,nil,G,U))
local ordinary={名称='草鞋',分类='装备',子类='鞋子',价格=100,附加={条数=3}}
assert(game.__gm_can_bulk_sell_v300(ordinary,nil,G,U))
ordinary.附加.条数=4
assert(not game.__gm_can_bulk_sell_v300(ordinary,nil,G,U))
U.版本选择='前尘忆梦'
assert(new_quote(emblem,U)==old_quote(emblem,U))
print('PASS named slots and guild refinement, ground palette, generator, forge and sale rules')
'''


def sale_quote(system):
    script = next(value for value in system.protos[428].kgc
                  if isinstance(value, bytes) and b'local function quote(it,U)' in value)
    assert script.count(b'return dispatch') == 1
    return script.replace(b'return dispatch', b'return quote')


def verify(candidate, runtime):
    _, before, old, _ = embedded(BASE, '1.416')
    data, after, current, source = embedded(candidate, '1.417')
    assert [i for i in range(after.protos[0].nkgc)
            if after.protos[0].gc(i) != before.protos[0].gc(i)] == [12, 14, 76]
    assert b'local WAL_INTERVAL_MS=3000' in source
    assert {p.idx for p, q in zip(current[12].protos, old[12].protos, strict=True)
            if p.raw != q.raw} == {37, 76, 182, 196, 275, 321, 22232}
    assert all(old[14].protos[i].raw == current[14].protos[i].raw for i in (99, 253))
    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('function() return exits end', 'function() return exits end,E')
    database = current[12]
    ground = decode(data, (76,))[1][76]
    dt, gt = trees(database), trees(ground)
    # Feed only the incoming parameters and isolate the side-effect-free output.
    label = ground.protos[1]
    label_start = next(i for i, w in enumerate(label.bc) if w == ad('MOV', 14, 9))
    label_end = next(i for i, w in enumerate(label.bc[label_start:], label_start) if OPS[w&255]=='FNEW')
    assert label.bc[label_start + 2] == ad('GGET', 15, gcid(label, GROUND_TITLE))
    slots = database.protos[182]
    slots_end = next(i for i, w in enumerate(slots.bc) if w == ad('GGET', 5, gcid(slots, '底部窗口')) and i > 534)
    forge = database.protos[275]
    forge_end = next(i for i, w in enumerate(forge.bc) if w == ad('GGET', 10, gcid(forge, 'math')) and i > 164)
    with TemporaryDirectory(prefix='guimeng-v417-') as directory:
        path = Path(directory)
        (path / 'new.res').write_bytes(data)
        (path / 'new.lua').write_bytes(source)
        for name, module, tree, p, changes in (
            ('slots', database, dt, 182, {0: jump(0, 534, 4), slots_end: ad('RET0', 0, 1)}),
            ('guild', database, dt, 294, {}),
            ('generator', database, dt, 196, {}),
            ('config', database, dt, 143, {0: jump(0, 1238), 1251: ad('RET1', 2, 2)}),
            ('forge', database, dt, 275, {0: ad('MOV', 8, 1), 1: ad('MOV', 1, 0), 2: jump(2, 158, 10),
                                         forge_end: ad('RET1', 9, 2)}),
            ('ground', ground, gt, 1, {0: ad('MOV', 9, 0), 1: jump(1, label_start, 17),
                                      label_end: ad('RET1', 9, 2)}),
            ('ground_helper', ground, gt, 0, {}),
        ):
            (path / f'{name}.ljbc').write_bytes(standalone(module, tree, p, changes))
        for side, system in (('old', old[14]), ('new', current[14])):
            (path / f'{side}_quote.lua').write_bytes(sale_quote(system))
        for hot in ('', "require('jit.opt').start('hotloop=1','hotexit=1')\n"):
            (path / 'verify.lua').write_bytes((hot + boot + CASES).encode('gbk'))
            run([str(runtime.resolve()), 'verify.lua'], cwd=path, check=True, timeout=45)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--runtime', type=Path, required=True)
    args = parser.parse_args()
    verify(args.resource, args.runtime)
