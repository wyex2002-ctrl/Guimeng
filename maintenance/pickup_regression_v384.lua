
local game,_,_,_,_,_,_,env=boot('new')
local U,G=env.Ux雌,env.Gly独
local win={控件组={}}
local button,events,tip,rendered
local messages={}
local colors={}
U.托管显示.屏幕提示=function(text,color) messages[#messages+1]={text,color} end
local font={取宽度=function() return 40 end,取高度=function() return 15 end,
  解析=function() return {} end,显示配置=function(_,_,_,color) rendered=color end}
env.__Res=function(kind) if kind==2 then return font end return {} end
env.Q__={创建精灵=function()
 local index=#colors+1
 colors[index]=0
 return {置颜色=function(color) colors[index]=color end,置显示区域=function() end,
         显示_高级=function() end,销毁=function() end}
end}
env.Ae冻集={屏幕焦点=true,鼠标_屏幕坐标={x=300,y=30},屏幕高度=600}
game.气泡提示=function(text) tip=text end
game.取窗口对象=function(number) assert(number==539) return win end
function win:增加控件(_,name,x,y,z,w,h,label,image,style,factories)
 events=factories[1]()
 button={是否有焦点=function() return false end}
 self.控件组[#self.控件组+1]={名称=name,对象=button}
end
assert(game.__gm_install_autopickup_btn_v299())
assert(#win.控件组==1 and game.__gm_get_auto_pickup_mode_v300()==0)
events.Main()
assert(game.__gm_get_auto_pickup_mode_v300()==3)
assert(messages[#messages][1]=='自动拾取已开启（只拾取，不出售）')
button.显示(0,0,1,1,0,-2,1)
assert(colors[1]==-1 and colors[2]==-1 and colors[3]==-1 and colors[5]==-1 and rendered==-1)
events.鼠标焦点()
assert(tip:find('#c(-1)【只拾取，不出售】',1,true)==1)
assert(tip:find('【普通自动拾取】',1,true) and tip:find('【自动拾取+自动出售】',1,true))
for _,mode in ipairs({1,2,0}) do
 events.Main()
 assert(game.__gm_get_auto_pickup_mode_v300()==mode)
end
print('PASS first click enables the white mode, tooltip and order')

local box=game.包裹物品组
local hero=game.Hero
local map={地图格子列数=25,地图格子行数=25,地面物品组={},
 到逻辑格子=function(x,y) return x+y*25 end}
env.Q_地图={__gm_range_state=map}
game.控制对象=hero
game.Game_State=1
local space,sold,picked=1,0,0
G.取包裹空位=function(kind) if kind=='不限制' then return space end return 0 end
local extra={}
G.取道具信息_名称=function() return {附加=extra,颜色值=-1,物理伤害=3} end
U.独角兽下=function() return {极品数值={物理伤害=1}} end
U.窗口相关={界面切换=function(pay,_,kind)
 assert(kind=='__gm_alt_sale_v283' and pay==5)
 sold=sold+1
end}
local getters={hero=hero,item_arr=box,['控制对象']=hero,item_box={}}
env.Sys={get=function(key) return getters[key] end,run=function() return false end}
local function place(x,y,affixes)
 local it={名称='试验装备',显示名='试验装备',分类='装备',子类='武器',价格=10,数量=1,
           颜色值=-1,叠加=0,附加=affixes and {条数=affixes} or extra,属性={物理伤害=3}}
 local object={物品=it,格子={x=x,y=y},数量=1,Hero={回调脚本={拾取=1}}}
 object.拾取=function(self)
  picked=picked+1
  self.已经消失=true
  return true
 end
 local id=map.到逻辑格子(x,y)
 map.地面物品组[id]=map.地面物品组[id] or {}
 table.insert(map.地面物品组[id],object)
 return object
end
hero.地图格子={x=10,y=10}
local corner1,corner2,outside=place(17,17),place(3,3,2),place(18,10)
assert(game.__gm_check_plain_white_v333(corner1.物品,G,U))
assert(game.__gm_can_bulk_sell_v300(corner2.物品,1,G,U))
assert(game.__gm_auto_precheck_v299())
assert(game.__gm_run_range_pickup_v299(U,G,true,3))
assert(corner1.已经消失 and corner2.已经消失 and not outside.已经消失)
assert(sold==0 and picked==2 and not game.__gm_auto_precheck_v299())

space=0
local full=place(10,10)
assert(game.__gm_run_range_pickup_v299(U,G,true,3))
assert(not full.已经消失 and sold==0 and picked==2)
space=1
assert(game.__gm_run_range_pickup_v299(U,G,true,1))
assert(full.已经消失 and sold==1 and picked==2)

game.__gm_set_auto_pickup_mode_v300(3,true)
local manual=place(3,17)
assert(game.__gm_run_range_pickup_v299(U,G,false,0))
assert(manual.已经消失 and sold==2)
local rare=place(17,3,2)
assert(game.__gm_run_range_pickup_v299(U,G,true,2))
assert(rare.已经消失 and sold==3 and not outside.已经消失)

U.版本选择='前尘忆梦'
assert(not game.__gm_install_autopickup_btn_v299())
local other_inside,other_outside=place(15,10),place(16,10)
assert(game.__gm_run_range_pickup_v299(U,G,false,0))
assert(other_inside.已经消失 and not other_outside.已经消失 and sold==4)
print('PASS both Laishi ranges, no-sale/full-bag behavior, original sales, and old story bounds')
