"""Regress the Laishi affix title against the shipped generator and tooltip."""

from argparse import ArgumentParser
from pathlib import Path
import re
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v139 import ad, jump
from patch_v411 import BASE, HERE, OUTPUT, edit_runtime
from resource_tools import decode
from test_v375 import embedded


CASES = r'''
local sky,blue,yellow,gold,orange=0xFF87CEEB,0xFF4C8DFF,0xFFFFFF00,0xFFE8CC78,0xFFFFAD32
local palette={sky,sky,blue,yellow,gold,orange}
local legacy={sky,blue,yellow,gold,orange}
local function copy(t)
 local out={} for k,v in pairs(t) do out[k]=v end return out
end
local function title_color(text)
 return assert(tonumber(text:match('#c%((%-?%d+)%)')))%4294967296
end
local function controls(label)
 local game,_,_,_,_,_,_,env=boot(label)
 env.__gm_merc_name_v253=function(_,name) return name end
 local title=setfenv(assert(loadfile('native_title.ljbc')),env)
 env.Ux雌.托管显示.道具=function(item,mode,slot)
  return title(item,mode,slot)..'\n#md#W需要等级:1\n#md#c(-5385052)+4暴击',120
 end
 assert(game.__gm_sync_tooltip_v311())
 local function hover(item)
  local text,width=env.Ux雌.托管显示.道具(item,1,32)
  assert(width==120 and text:find('需要等级:1',1,true))
  return title_color(text)
 end
 return game,env,hover,title
end
local before,oldenv,oldhover=controls('old')
local game,env,hover,native_title=controls('new')
local name='潜行衣服_男'
local function clothes(count,color,marker)
 return {名称=name,显示名='潜行衣服(男)',子类='衣服',分类='装备',职业要求='刺客',
         数量=1,属性={},附加={条数=count,__gm_affix_tier_v392=marker},颜色值=color,价格=5000}
end

for count,color in ipairs(palette) do
 for _,stored in ipairs({color,color-4294967296}) do
  local item=clothes(count,stored)
  assert(hover(item)==color and item.附加.__gm_affix_tier_v392==nil)
  item.附加.__gm_affix_tier_v392=1
  assert(hover(item)==color and oldhover(item)==color and item.颜色值==stored)
 end
end
for count=3,7 do
 local item=clothes(count,legacy[count-2])
 assert(hover(item)==legacy[count-2] and oldhover(item)==hover(item))
end
local missed=clothes(4,yellow-4294967296)
assert(title_color(native_title(missed,1,32))==yellow)
assert(oldhover(missed)==blue and hover(missed)==yellow)
local obscured=clothes(4,blue)
obscured.附加=setmetatable({条数=4},{__call=function() return {条数=4,__gm_affix_tier_v392=1} end})
assert(oldhover(obscured)==blue and hover(obscured)==yellow)
env.Ux雌.版本选择='前尘忆梦'
assert(hover(obscured)==blue)
env.Ux雌.版本选择='来世续缘'

local config=assert(loadfile('affix_config.ljbc'))()
local db=setmetatable({table={copy=copy,remove=table.remove},Ux雌={独角兽下=function() return config end},
 Gly独={取随机数=math.random},__gm_affix_v392=game.__gm_affix_v392},{__index=_G})
local generate=setfenv(assert(loadfile('affix_finish.ljbc')),db)
math.randomseed(411)
for count=2,6 do
 local item=setmetatable(clothes(nil,-1),{__index=function() return 0 end})
 assert(generate(item,25,count+1)==item and item.附加.条数==count)
 assert(item.附加.__gm_affix_tier_v392==1 and hover(item)==palette[count])
end

local item=clothes(4,yellow-4294967296,1)
game.游戏道具组={[name]={数据={名称=name,属性={},附加={},地面精灵=true}}}
local drop=assert(game.__gm_build_live_drop_item_v332(name,item))
assert(drop.附加.条数==4 and drop.附加.__gm_affix_tier_v392==1)
local pickup=setfenv(assert(loadfile('native_pickup.ljbc')),setmetatable({Sys={run=function(action,key,n)
 local data
 if action=='fun' then data=n[4] else assert(action=='增加物品' and key.名称==name and n==1); data=key end
 assert(data.附加.条数==4 and data.附加.__gm_affix_tier_v392==1 and data.颜色值==item.颜色值)
 return true
end}},{__index=_G}))
assert(pickup({物品=drop,数量=1,格子={x=10,y=10},Hero={回调脚本={}}},1))
local saved=game.__test_project_item(drop)
assert(saved.附加.条数==4 and saved.附加.__gm_affix_tier_v392==1 and hover(saved)==yellow)
local api=game.__gm_ac_api_v355
assert(api.sign_item(drop) and api.verify_item(drop))
assert(not game.__gm_can_bulk_sell_v300(item,1,env.Gly独,env.Ux雌))
item.附加.条数=3
assert(game.__gm_can_bulk_sell_v300(item,1,env.Gly独,env.Ux雌))
print('PASS v1.410 comparison, new/legacy/hidden tiers, story gate, generator, drop, native pickup, save projection, signature and blue sale boundary')
'''


def verify(candidate, runtime):
    old, old_outer, old_modules, old_source = embedded(BASE, '1.410')
    new, new_outer, modules, source = embedded(candidate, '1.411')
    packed_core = rb'(?m)^   \[\[[0-9A-F]+\]\],\n'
    assert re.sub(packed_core, b'', source) == re.sub(packed_core, b'', edit_runtime(old_source))
    assert [i for i in range(old_outer.protos[0].nkgc)
            if old_outer.protos[0].gc(i) != new_outer.protos[0].gc(i)] == [12, 14]
    for mid, indices in ((12, (196, 321)), (14, (99, 253, 428))):
        assert all(modules[mid].protos[i].raw == old_modules[mid].protos[i].raw for i in indices)
    database = modules[12]
    ground = decode(new, (76,))[1][76]
    gen = database.protos[196]
    start, = (pc for pc in range(gen.nbc-2) if gen.bc[pc:pc+2] == [ad('KSHORT', 5, 1), ad('ISGT', 5, 2)])
    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('function() return exits end', 'function() return exits end,E')
    anchor = b' local function wal_project_item('
    offset = source.index('\n -- Read control metadata'.encode('gbk'), source.index(anchor))
    source = source[:offset] + b'\n S.__test_project_item=wal_project_item\n' + source[offset:]
    with TemporaryDirectory(prefix='guimeng-v411-') as directory:
        work = Path(directory)
        tree = trees(database)
        slices = {
            'affix_finish': (database, tree, 196, {0: jump(0, start, 5)}),
            'affix_config': (database, tree, 143, {0: jump(0, 1238, 0), 1251: ad('RET1', 2, 2)}),
            'native_title': (database, tree, 321, {0: database.protos[321].bc[3], 1: jump(1, 539, 4),
                                                    553: ad('RET1', 3, 2)}),
            'native_pickup': (ground, trees(ground), 2, {}),
        }
        for file, payload in {'old.res': old, 'old.lua': old_source, 'new.res': new, 'new.lua': source}.items():
            (work / file).write_bytes(payload)
        for name, args in slices.items():
            (work / f'{name}.ljbc').write_bytes(standalone(*args))
        for prefix in ('', "require('jit.opt').start('hotloop=1','hotexit=1')\n"):
            (work / 'verify.lua').write_bytes((prefix + boot + CASES).encode('gbk'))
            run([str(runtime.resolve()), 'verify.lua'], cwd=work, check=True, timeout=40)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--runtime', type=Path, required=True)
    args = parser.parse_args()
    verify(args.resource, args.runtime)
