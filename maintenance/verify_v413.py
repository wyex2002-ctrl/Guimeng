"""Follow the native tooltip through its final color and markup pass."""

from argparse import ArgumentParser
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v139 import ad, jump
from patch_v413 import BASE, FINALIZER, HERE, OUTPUT
from test_v375 import embedded


CASES = r'''
local white,sky,blue,yellow,gold,orange=0xFFFFFFFF,0xFF87CEEB,0xFF4C8DFF,0xFFFFFF00,0xFFE8CC78,0xFFFFAD32
local modern={sky,sky,blue,yellow,gold,orange}
local old_palette={sky,blue,yellow,gold,orange}
local function color(text)
 local encoded=assert(tonumber(text:match('#c%((%-?%d+)%)')),text)
 return encoded%4294967296
end
local function fixture(label)
 local S,_,_,_,_,_,_,E=boot(label)
 local sandbox=setmetatable({__gm_affix_v392=S.script_setting.__gm_affix_v392,
  __gm_merc_name_v253=function(_,name) return name end},{__index=_G})
 local native=setfenv(assert(loadfile(label..'_native.ljbc')),sandbox)
 local tail=setfenv(assert(loadfile(label..'_tail.ljbc')),sandbox)
 E.Ux雌.托管显示.道具=native
 assert(S.__gm_sync_tooltip_v311())
 return S,E,tail
end
local old,oldenv,old_tail=fixture('old')
local new,newenv,new_tail=fixture('new')
local function shoes(tier,stored,marker)
 return {名称='草鞋',显示名='草鞋',分类='装备',子类='鞋子',价格=2500,
         数量=1,颜色值=stored-4294967296,属性={移动速度=1,红恢复量=8,生命值=13,法力值=19},
         附加={条数=tier,__gm_affix_tier_v392=marker}}
end
local item=shoes(4,yellow,1)
local function hover(env,row)
 local text=env.Ux雌.托管显示.道具(row,1,63)
 assert(not text:find('#md',1,true) and not text:find('#rt',1,true))
 return color(text)
end
assert(hover(oldenv,item)==blue and hover(newenv,item)==yellow)
assert(item.颜色值==-256 and item.附加.条数==4 and item.附加.__gm_affix_tier_v392==1)
assert(not new.__gm_can_bulk_sell_v300(item,1,newenv.Gly独,newenv.Ux雌))

for _,row in ipairs({shoes(4,yellow),shoes(4,blue,1)}) do assert(hover(newenv,row)==yellow) end
local unsigned=shoes(4,yellow)
unsigned.颜色值=yellow
assert(hover(newenv,unsigned)==yellow)
local obscured=shoes(4,blue)
obscured.附加=setmetatable({条数=4},{__call=function() return {条数=4,__gm_affix_tier_v392=1} end})
assert(hover(newenv,obscured)==yellow)
for tier,expected in ipairs(modern) do
 assert(hover(newenv,shoes(tier,expected,1))==expected)
end
for tier=3,7 do
 local row=shoes(tier,old_palette[tier-2])
 assert(hover(oldenv,row)==old_palette[tier-2] and hover(newenv,row)==old_palette[tier-2])
end
assert(hover(newenv,shoes(nil,white,1))==white)

local text='#md#f(宋_9_炭灰,#c(-256)草鞋)\n#md#W重量:1\n#md#c(-8323200)移动速度:+1 (+1)\n'
 ..'#md#W需要等级:1\n#md#c(-5385052)生命药水恢复量:+8\n#md#c(-5385052)生命值:+13\n#md#c(-5385052)魔法值:+19'
local before,after=old_tail(text,item,{}),new_tail(text,item,{})
assert(color(before)==blue and color(after)==yellow)
assert(before:match('\n.*')==after:match('\n.*'),'only the title color may change')
oldenv.Ux雌.版本选择='前尘忆梦'
newenv.Ux雌.版本选择='前尘忆梦'
assert(old_tail(text,item,{})==new_tail(text,item,{}))
print('PASS native finalizer reproduces the live blue four-affix shoes on v1.412 and renders yellow on v1.413')
'''


def verify(resource, runtime):
    old, old_outer, old_modules, old_source = embedded(BASE, '1.412')
    new, new_outer, new_modules, new_source = embedded(resource, '1.413')
    assert [i for i in range(old_outer.protos[0].nkgc)
            if old_outer.protos[0].gc(i) != new_outer.protos[0].gc(i)] == [12, 14]
    assert {p.idx for p, q in zip(new_modules[12].protos, old_modules[12].protos, strict=True)
            if p.raw != q.raw} == {76, FINALIZER, 22232}
    for i in (99, 253, 428):
        assert old_modules[14].protos[i].raw == new_modules[14].protos[i].raw
    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('local S={Hero=', 'local S={script_setting={},Hero=')
    boot = boot.replace('function() return exits end', 'function() return exits end,E')
    with TemporaryDirectory(prefix='guimeng-v413-') as directory:
        work = Path(directory)
        for label, data, modules, source in (
            ('old', old, old_modules, old_source), ('new', new, new_modules, new_source),
        ):
            db = modules[12]
            tree = trees(db)
            tip = db.protos[321]
            (work / f'{label}.res').write_bytes(data)
            (work / f'{label}.lua').write_bytes(source)
            (work / f'{label}_tail.ljbc').write_bytes(standalone(db, tree, FINALIZER))
            assert tip.nbc == 3320
            # Run the original title block and its real finalizer call with a known equipment row.
            (work / f'{label}_native.ljbc').write_bytes(standalone(db, tree, 321, {
                0: tip.bc[3], 1: ad('MOV', 4, 0), 2: jump(2, 539, 5),
                553: ad('KNIL', 5, 19), 554: jump(554, 3274, 20),
            }))
        for prefix in ('', "require('jit.opt').start('hotloop=1','hotexit=1')\n"):
            (work / 'verify.lua').write_bytes((prefix + boot + CASES).encode('gbk'))
            run([str(runtime.resolve()), 'verify.lua'], cwd=work, check=True, timeout=30)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--runtime', type=Path, required=True)
    args = parser.parse_args()
    verify(args.resource, args.runtime)
