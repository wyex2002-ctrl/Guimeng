"""Exercise equipment and warehouse display through the game's LuaJIT."""

from argparse import ArgumentParser
from pathlib import Path

from native_test_utils import standalone, trees
from patch_v400_test import COLORS
from patch_v407 import BASE, LABEL, OUTPUT, WAREHOUSE
from register_gaps_v406 import Flow
from verify_v397_test import verify


def tooltip(key, name, value, bonus, applies):
    shown_key = '圣' if key == '神' else key
    shown_name = '电击' if key == '雷' else name
    tip = f'#c({COLORS[key]})攻击元素:({shown_key}){shown_name}+{value}'
    return tip + f'\\n#c(-8323328){LABEL}+{bonus}' if bonus and applies else tip


def extra_checks(work, before, after):
    for label, modules in (('before', before), ('after', after)):
        module = modules[12]
        (work / f'warehouse_{label}.ljbc').write_bytes(standalone(module, trees(module), WAREHOUSE))
    proto = after[12].protos[WAREHOUSE]
    flow = Flow(proto, {})
    assert not list(flow.gaps(flow.missing()))
    return r'''
local format=S.__gm_format_equip_tooltip_v311
local item={名称='珍珠戒指',分类='装备',子类='戒指',属性={},附加={__gm_all_attack_v392=2}}
for _,prefix in ipairs({'', '攻击元素:全属性+2\n', '攻击元素：全属性+2\n', '#md攻击元素强化:+2\n'}) do
 local text=format('珍珠戒指\n'..prefix..'需要等级:1',item)
 local _,count=text:gsub('攻击元素强化:%+2','')
 assert(count==1 and not text:find('全属性',1,true),text)
 assert(format(text,item)==text)
end
local boosted={名称='测试头盔',分类='装备',子类='头盔',属性={攻火元素=2},
               附加={__gm_all_attack_v392=3,__gm_all_strong_v392=1}}
local text=format('测试头盔\n需要等级:1',boosted)
assert(text:find('攻击元素强化:+3',1,true)<text:find('强元素：全属性x1',1,true))
assert(text:find('攻击元素:火',1,true))
print('EQUIPMENT_LABEL_PASS new and prior text, repeated rendering and same-item elemental stats')

local old_count=setfenv(assert(loadfile('warehouse_before.ljbc')),E)
local new_count=setfenv(assert(loadfile('warehouse_after.ljbc')),E)
local role={长裤孔伟=0}
local cells={}
local item_in_slot={道具={名称='木剑'}}
local locked={道具={名称='背包格子'}}
for i=31,126 do cells[i]=item_in_slot end
for i=127,146 do cells[i]={} end
for i=147,226 do cells[i]=locked end
for i=227,250 do cells[i]=item_in_slot end
U.啾啾啵啵=function() return role end
U.胚子考虑=function() return {主角格子=cells} end
E.仓库空位标签={}
old_count()
eq(E.仓库空位标签.标题,'仓库空位:0/20')
E.仓库窗口={可视=false,打开=function() E.仓库窗口.可视=true; new_count() end}
S.__gm_wh_btn_click_v307()
assert(E.仓库窗口.可视 and S.__gm_get_wh_active_kind_v307()=='normal')
eq(E.仓库空位标签.标题,'仓库空位:20/20')
for i=127,130 do cells[i]=item_in_slot end
new_count()
eq(E.仓库空位标签.标题,'仓库空位:16/20')
for i=131,146 do cells[i]=item_in_slot end
new_count()
eq(E.仓库空位标签.标题,'仓库空位:0/20')
cells[132]={}
new_count()
eq(E.仓库空位标签.标题,'仓库空位:1/20')
role.长裤孔伟=2
cells[147]={}
cells[148]=item_in_slot
new_count()
eq(E.仓库空位标签.标题,'仓库空位:2/22')
cells[147]=nil
new_count()
eq(E.仓库空位标签.标题,'仓库空位:1/22')
role.长裤孔伟=80
for i=127,226 do cells[i]={} end
new_count()
eq(E.仓库空位标签.标题,'仓库空位:100/100')
print('WAREHOUSE_PASS remote open, empty, partial, full, item removed, expanded, missing control and bag/guild isolation')
'''


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--runtime', type=Path, required=True)
    args = parser.parse_args()
    verify(args.resource, args.runtime, base=BASE, old='1.406', new='1.407', format_tip=tooltip,
           database_changes=(76, WAREHOUSE, 22232), extra_checks=extra_checks)
