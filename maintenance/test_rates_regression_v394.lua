for _,mid in ipairs({12,14,22}) do assert(loadfile('module_'..mid..'.ljbc')) end
local S,_,_,_,_,_,_,E=boot('new')
local U=E.Ux雌
local win={控件组={}}
local event,text,notice,tip
S.取窗口对象=function(id) assert(id==561);return win end
local font={解析=function(value)return value end,取宽度=function()return 42 end,
 取高度=function() return 16 end,显示配置=function(value)text=value end}
E.__Res=function(kind) if kind==2 then return font end return {} end
E.Ae冻集={鼠标_屏幕坐标={x=20,y=30}}
S.气泡提示=function(s)tip=s end
U.托管显示.屏幕提示=function(s)notice=s end
function win:增加控件(kind,name,x,y,z,w,h,label,image,style,callbacks)
 assert(kind==10 and x==166 and y==348 and w==68 and h==25)
 event=callbacks[1]()
 self.控件组[#self.控件组+1]={名称=name,对象={}}
end
assert(S.__gm_sync_save_btn_v342() and S.__gm_sync_save_btn_v342())
assert(#win.控件组==1)
local button=win.控件组[1]
local function label()
 button.对象.显示(0,0,1,1,0,-1,1)
 return text
end
assert(label()=='倍率：关')
event.鼠标焦点()
assert(tip:find('击杀经验×20',1,true))

local function get_case(name)
 return setfenv(assert(loadfile(name..'.ljbc')),E)
end
local one,two=get_case('native_exp'),get_case('script_exp')
local quality=get_case('quality')
local loot=get_case('drop')
local roll=10
E.引擎.置随机数种子=function() end
E.引擎.取随机整数=function(_,lo,hi) return math.min(hi,roll) end
E.引擎.取随机小数=function() return 0.1 end
local items={单件={叠加=0},叠加={叠加=1}}
local sys={get=function(kind,name) assert(kind=='item');return items[name] end}
E.Sys=setmetatable({},{__index=sys,__newindex=function() error('read-only Sys') end})
local monster={宠物配置={},属性={掉宝倍数=1,掉宝数据表={
 {道具标识='单件',最小几率=100,掉落数量=2},
 {道具标识='叠加',最小几率=100,掉落数量=4},
}}}
S.游戏道具组={测试材料={数据={名称='测试材料',分类='道具',地面精灵=true}}}
U.岗位上的=function() return {测试怪={{'测试材料',20}}} end
local former_dig={属性={名称='测试怪'},附加={}}
local function off()
 assert(one(50)==50 and two(50)==50)
 assert(quality(500)==500 and quality(501)==nil)
 assert(#loot(monster)==0)
 assert(S.__gm_corpse_drop_v301(former_dig,{})==0)
end
off()
event.Main()
assert(label()=='倍率：开' and notice:find('开启',1,true))
assert(one(50)==1000 and two(50)==1000 and one(0)==0 and two(-1)==-1)
assert(one(214748364)==2147483647)
assert(quality(5000)==500 and quality(5001)==nil)
local drops=loot(monster)
assert(#drops==3 and drops[1].掉落数量==1 and drops[3].掉落数量==4)
roll=11
assert(#loot(monster)==0)
roll=10
local dug={}
assert(S.__gm_corpse_drop_v301(former_dig,dug)==1 and dug[1].物品道具.名称=='测试材料')
event.Main()
assert(label()=='倍率：关')
off()

event.Main()
U.版本选择='前尘忆梦'
assert(S.__gm_sync_save_btn_v342())
assert(button.可视==false)
off()
local reset=boot('new')
assert(reset.__gm_test_rates_v394('exp',50)==nil)
print('RATES_PASS button, both native drops and XP paths, 10x quality cutoff, direct digging drops, off and restart')
