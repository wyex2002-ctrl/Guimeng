"""Exercise warehouse counting with the compacted slot list seen in game."""

from argparse import ArgumentParser
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v139 import abc, ad
from patch_v414 import BASE, GUILD_SETUP, OUTPUT, WAREHOUSE
from resource_tools import decode


NPC_OPENERS = (7914, 8245, 9201, 10190, 10571, 11219, 18247)
CASES = r'''
local role={长裤孔伟=0}
local cells,names={},{}
local item={道具={名称='草鞋'}}
local lock={道具={名称='背包格子'}}
for i=1,326 do
 if i~=14 and i~=15 and i~=16 and i~=17 then
  local slot=i<127 and item or (i>=147 and lock or {})
  cells[#cells+1]=slot
  names['物品格子'..i]=slot
 end
end
local U={版本选择='来世续缘',啾啾啵啵=function() return role end,
         胚子考虑=function() return {主角格子=cells} end}
local E={Ux雌=U,仓库空位标签={},Gly独={取控件对象=function(name) return names[name] end}}
local old=setfenv(assert(loadfile('before.ljbc')),E)
local new=setfenv(assert(loadfile('after.ljbc')),E)
local function expect(count,text)
 count()
 assert(E.仓库空位标签.标题==('仓库空位:'..text),E.仓库空位标签.标题)
end
expect(old,'16/20')
for _=1,200 do expect(new,'20/20') end
names.物品格子127.道具=item.道具
expect(old,'16/20')
expect(new,'19/20')
names.物品格子146.道具=item.道具
expect(new,'18/20')
names.物品格子127.道具=nil
names.物品格子146.道具=nil
expect(new,'20/20')
for i=127,146 do names['物品格子'..i].道具=item.道具 end
expect(new,'0/20')
role.长裤孔伟=2
names.物品格子147={}
names.物品格子148=item
expect(new,'1/22')
names.物品格子147=nil
expect(new,'0/22')
for i=127,226 do names['物品格子'..i]={} end
role.长裤孔伟=80
expect(new,'100/100')
role.长裤孔伟=100
expect(new,'100/100')
U.版本选择='前尘忆梦'
role.长裤孔伟=0
old()
local old_story_title=E.仓库空位标签.标题
new()
assert(E.仓库空位标签.标题==old_story_title)
print('WAREHOUSE_PASS compacted list, actual first/last slots, deposit and withdrawal, expansion, missing control and other story')

local function exercise_guild(path)
 U.版本选择='来世续缘'
 U.窗口相关={界面切换=function() end}
 U.托管显示={屏幕提示=function() end}
 E.FXru胃啪={金币=1000000}
 E.购买输入框={内容='TestGuild'}
 E.删首尾空=function(value) return value end
 E.正则检测=function() return true end
 E.行会名称标签={}
 E.L常量={颜色_黄=1}
 E.Gly独.取物品数量=function() return 1 end
 E.Gly独.减少物品=function() end
 local marked={}
 for i=227,330 do
  local slot={重置道具=function(name) assert(name=='背包格子'); marked[i]=true end}
  names['物品格子'..i],cells[i-4]=slot,slot
 end
 local setup=setfenv(assert(loadfile(path)),E)
 assert(debug.setupvalue(setup,1,{行会管理=function() end}))
 setup()
 return marked
end
local marked=exercise_guild('guild_before.ljbc')
assert(not marked[247] and marked[251] and marked[330])
marked=exercise_guild('guild_after.ljbc')
for i=227,330 do assert((not not marked[i])==(i>=247 and i<=326),i) end
print('GUILD_PASS guild creation initializes exactly the 80 named guild cells')
'''


def verify(resource, runtime):
    old_outer, old_modules = decode(BASE.read_bytes(), (12, 14))
    new_outer, new_modules = decode(resource.read_bytes(), (12, 14))
    old, new = old_modules[12], new_modules[12]
    assert [i for i in range(old_outer.protos[0].nkgc)
            if old_outer.protos[0].gc(i) != new_outer.protos[0].gc(i)] == [12, 14]
    assert {p.idx for p, q in zip(new.protos, old.protos, strict=True)
            if p.raw != q.raw} == {76, WAREHOUSE, GUILD_SETUP, 22232}
    label = '仓库空位标签'.encode('gbk')
    assert [p.idx for p in new.protos if label in p.strings()] == [WAREHOUSE, 22232]
    for index in NPC_OPENERS:
        p = new.protos[index]
        assert p.gc(4).decode('gbk') == '仓库窗口' and p.gc(5).decode('gbk') == '打开'
        assert p.bc[5:8] == [ad('GGET', 0, 4), abc('TGETS', 0, 0, 5), abc('CALL', 0, 1, 1)]
    with TemporaryDirectory(prefix='guimeng-v414-') as directory:
        work = Path(directory)
        for name, module in (('before', old), ('after', new)):
            tree = trees(module)
            (work / f'{name}.ljbc').write_bytes(standalone(module, tree, WAREHOUSE))
            (work / f'guild_{name}.ljbc').write_bytes(standalone(module, tree, GUILD_SETUP))
        for prefix in ('', "require('jit.opt').start('hotloop=1','hotexit=1')\n"):
            (work / 'verify.lua').write_bytes((prefix + CASES).encode('gbk'))
            run([str(runtime.resolve()), 'verify.lua'], cwd=work, check=True, timeout=30)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--runtime', type=Path, required=True)
    args = parser.parse_args()
    verify(args.resource, args.runtime)
