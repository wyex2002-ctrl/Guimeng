local function copy(t)
 local result={}; for k,v in pairs(t) do result[k]=v end; return result
end
local function gear(kind)
 return setmetatable({名称='测试装备',子类=kind,分类='装备',职业要求='战士',附加={},价格=100},
                     {__index=function() return 0 end})
end
local function generator(label,story,random)
 local game,_,_,_,_,_,_,env=boot(label)
 env.Ux雌.版本选择=story
 local config=assert(loadfile(label..'_config.ljbc'))()
 local db={table={copy=copy,remove=table.remove},Ux雌={独角兽下=function() return config end},
           Gly独={取随机数=random or math.random},__gm_affix_v392=game.__gm_affix_v392,math=math}
 return setfenv(assert(loadfile(label..'_generator.ljbc')),db),game
end

local old=generator('old','来世续缘')
local new,game=generator('new','来世续缘')
local legacy=generator('new','前尘忆梦')
local multipliers={1,1.1,1.2,1.3,1.5}
for _,kind in ipairs({'项链','手镯'}) do
 for tier=3,7 do
  local picked=0
  local value=150*multipliers[tier-2]
  math.randomseed(403+tier)
  for i=1,200 do
   local a,b,c=old(gear(kind),150,tier),new(gear(kind),150,tier),legacy(gear(kind),150,tier)
   assert(a.准确几率<=math.ceil(value*0.15) and c.准确几率<=math.ceil(value*0.15))
   assert(b.附加.条数==tier-1 and b.准确几率<=math.ceil(value))
   if b.准确几率>0 then
    assert(b.准确几率>=math.ceil(value/3))
    picked=picked+1
   end
  end
  assert(picked>0)
 end
end

local affix=game.__gm_affix_v392
for _,kind in ipairs({'项链','戒指','衣服','手镯','武器'}) do
 for _,case in ipairs({{15,1},{29,1},{30,2},{50,4},{80,6},{120,9},{150,12}}) do
  local pool={'最大破坏','最大自然','最大灵魂','准确几率','攻火元素'}
  assert(affix('prepare',gear(kind),pool,7,case[1]))
  local weights=pool.__gm_element.weights
  local expected=kind=='武器' and 0 or case[2]/150
  assert(math.abs(weights[3]+weights[4]-expected)<1e-12)
 end
end

local function both(item)
 local rolls=0
 local gen=generator('new','来世续缘',function(lo,hi)
  if hi==1000000 then
   rolls=rolls+1
   if rolls<=2 then return 1 end
  end
  return math.random(lo,hi)
 end)
 return gen(item,150,7)
end
local info=setfenv(assert(loadfile('item_info.ljbc')),
                  {table={copy=copy},pairs=pairs,__gm_merc_name_v253=function(_,name) return name end})
debug.setupvalue(info,1,game)
for _,kind in ipairs({'项链','戒指'}) do
 local name='测试装备'
 local template={名称=name,显示名=name,分类='装备',子类=kind,价格=100,职业要求='战士',
                 叠加=0,附加={},地面精灵=true}
 template.属性=setmetatable({攻击速度=0,准确几率=0},{__call=function(t) return t end})
 game.游戏道具组={[name]=template}
 local item=both(setmetatable(assert(info(name)),getmetatable(gear(kind))))
 assert(item.攻击速度==1 and item.附加.条数==6 and item.附加.__gm_all_attack_v392)
 assert(not item.附加.__gm_all_strong_v392)
 local dropped=assert(game.__gm_build_live_drop_item_v332(item.名称,item))
 assert(dropped.属性.攻击速度==1 and dropped.属性.准确几率==item.准确几率)
 local api=game.__gm_ac_api_v355
 assert(api.sign_item(dropped) and api.verify_item(dropped))
end
for _,kind in ipairs({'项链','戒指','头盔','衣服','鞋子','手镯','勋章','饰品','武器'}) do
 local seen=false
 for i=1,200 do
  local a,b,c=old(gear(kind),150,7),new(gear(kind),150,7),legacy(gear(kind),150,7)
  if kind=='项链' or kind=='戒指' then
   assert(a.攻击速度==0 and c.攻击速度==0 and b.攻击速度<=1)
   seen=seen or b.攻击速度==1
  elseif kind~='武器' then
   assert(b.攻击速度==0)
  else
   seen=seen or b.攻击速度>1
  end
 end
 if kind=='项链' or kind=='戒指' or kind=='武器' then assert(seen) end
end
print('ACCURACY_SPEED_STORY_DROP_AND_SIGNATURE_PASS')
