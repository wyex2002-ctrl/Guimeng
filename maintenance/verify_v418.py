"""Verify the new affix distribution and multipliers in the native generator."""

from argparse import ArgumentParser
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v139 import ad, gcid, jump
from patch_v418 import BASE, HERE, OUTPUT
from test_v375 import embedded


CASES = r'''
local roll, tier, force_attack, ordinary_rng=500,1,false,false
local function random(lo,hi)
 if hi==5000 then return roll end
 if hi==100 then return tier end
 if force_attack and hi==1000000 then return 1 end
 if ordinary_rng then return math.random(lo,hi) end
 return hi
end
local function make_item(name)
 return setmetatable({名称=name,子类='戒指',分类='装备',职业要求='战士',附加={},价格=100},
                     {__index=function() return 0 end})
end
local function copy(t) local out={} for k,v in pairs(t) do out[k]=v end return out end
local cfg=assert(loadfile('config.ljbc'))()
local function scenario(label)
 local game,_,_,_,_,_,_,env=boot(label)
 local U=env.Ux雌
 U.主角装备几率=0
 U.独角兽下=function() return cfg end
 U.粑粑麻麻=function() return 0 end
 U.胚子考虑=function() return {行会选中={}} end
 U.啾啾啵啵=function() return {} end
 local G={取随机数=random,取道具信息_名称=make_item}
 local context={物品格子18={},table={copy=copy,remove=table.remove},
                文本加解密=function(x) return x end,Ux雌=U,Gly独=G,
                __gm_affix_v392=game.__gm_affix_v392,math=math,是否为调试版=function() return false end}
 local function load(name) return setfenv(assert(loadfile(label..'_'..name..'.ljbc')),context) end
 return U,load('generator'),load('forge'),load('limit')
end
local old_story,old_gen,old_forge,old_limit=scenario('old')
local story,gen,forge,limit=scenario('new')
local multipliers={1.0,1.2,1.4,1.55,1.75}
local thresholds={50,80,92,98,100}
local prices={150,250,250,250,500}
local colors={-7876885,-11760129,-256,-1520520,-21198}
local function near(a,b) assert(math.abs(a-b)<1e-9,tostring(a)..' != '..tostring(b)) end
force_attack=true
for i=1,100 do
 tier=i
 local expected=1
 while i>thresholds[expected] do expected=expected+1 end
 local item=gen('测试装备',150)
 assert(item.附加.条数==expected+1)
 assert(item.价格==prices[expected] and item.颜色值==colors[expected])
 assert(item.附加.__gm_all_attack_v392==math.ceil(150*(cfg.极品数值.攻火元素*multipliers[expected])))
 near(forge(item,'最大破坏'),cfg.极品数值.最大破坏*multipliers[expected])
 near(limit(item),multipliers[expected])
end
roll=501
assert(not gen('测试装备',150).附加.条数)
local old_item=make_item('测试装备')
old_item.附加={条数=6}
near(forge(old_item,'最大破坏'),old_forge(old_item,'最大破坏'))
near(limit(old_item),old_limit(old_item))

story.版本选择='前尘忆梦'
old_story.版本选择=story.版本选择
roll=500
force_attack=false
ordinary_rng=true
for i=1,100 do
 tier=i
 math.randomseed(418+i)
 local a=old_gen('测试装备',150)
 math.randomseed(418+i)
 local b=gen('测试装备',150)
 assert(a.附加.条数==b.附加.条数 and a.价格==b.价格 and a.颜色值==b.颜色值)
 for k,v in pairs(cfg.极品数值) do assert(a[k]==b[k]) end
 near(forge(b,'最大破坏'),old_forge(a,'最大破坏'))
 near(limit(b),old_limit(a))
end
print('PASS all 100 tier rolls, actual affix values, forge and tooltip limits, legacy story')
'''


def verify(candidate, runtime):
    _, before, old, old_source = embedded(BASE, '1.417')
    data, after, current, source = embedded(candidate, '1.418')
    assert [i for i in range(after.protos[0].nkgc)
            if after.protos[0].gc(i) != before.protos[0].gc(i)] == [12, 14]
    assert {p.idx for p, q in zip(current[12].protos, old[12].protos, strict=True)
            if p.raw != q.raw} == {76, 196, 275, 321, 22232}
    assert all(old[14].protos[i].raw == current[14].protos[i].raw for i in (99, 253, 428))
    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('function() return exits end', 'function() return exits end,E')
    with TemporaryDirectory(prefix='guimeng-v418-') as folder:
        path = Path(folder)
        for label, resource, runtime_source, db in (
            ('old', BASE.read_bytes(), old_source, old[12]), ('new', data, source, current[12]),
        ):
            tree = trees(db)
            (path / (label+'.res')).write_bytes(resource)
            (path / (label+'.lua')).write_bytes(runtime_source)
            forge, tooltip = db.protos[275], db.protos[321]
            forge_end = next(i for i, w in enumerate(forge.bc) if w == ad('GGET', 10, gcid(forge, 'math')) and i > 164)
            limit_end = next(i for i, w in enumerate(tooltip.bc) if w == jump(i, i+24, 5) and 835 < i < 901)
            for name, idx, edits in (
                ('generator', 196, {}),
                ('forge', 275, {0: ad('MOV', 8, 1), 1: ad('MOV', 1, 0), 2: jump(2, 158, 10),
                                forge_end: ad('RET1', 9, 2)}),
                ('limit', 321, {0: ad('KNIL', 3, 6), 1: jump(1, 832, 7), limit_end: ad('RET1', 7, 2)}),
            ):
                (path / f'{label}_{name}.ljbc').write_bytes(standalone(db, tree, idx, edits))
        (path / 'config.ljbc').write_bytes(standalone(db, tree, 143, {0: jump(0, 1238), 1251: ad('RET1', 2, 2)}))
        for hot in ('', "require('jit.opt').start('hotloop=1','hotexit=1')\n"):
            (path / 'verify.lua').write_bytes((hot + boot + CASES).encode('gbk'))
            run([str(runtime.resolve()), 'verify.lua'], cwd=path, check=True, timeout=35)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--runtime', type=Path, required=True)
    args = parser.parse_args()
    verify(args.resource, args.runtime)
