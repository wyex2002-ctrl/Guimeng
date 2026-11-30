local function noop() end
local function scenario(label,name,row)
 local S,role,_,_,_,_,exits,E=boot(label,'fallback')
 assert(loadfile(label..'_m12.ljbc'))
 local U=E.Ux雌
 role.技能[name]=row
 E.物品格子18={}
 E.物品格子4={}
 E.是否为调试版=function() return false end
 E.调试输出2=noop
 E.Gly独.取随机数=function(a,b) return b==20 and 2 or a end
 E.引擎.取随机小数=function() return 0.5 end
 E.L常量={颜色_黄=0}
 local function definitions()
  local def={}
  for i=1,7 do def[i]={修炼等级=1,自动升级=true} end
  return {[name]=def}
 end
 U.大堵塞就=definitions
 E.__gm_inventory_transaction_v363=S.__gm_inventory_transaction_v363
 local practice=setfenv(assert(loadfile(label..'_practice.ljbc')),E)
 assert(debug.setupvalue(practice,1,{刷新技能=noop}))
 local failure
 U.窗口相关={元素窗口=function(...) local ok,err=pcall(practice,...); if not ok then failure=err end end}
 S.游戏道具组={猪肉={名称='猪肉',分类='道具',子类='其他',叠加=0,
                   地面精灵=true,价格=100,附加={品质=0},属性={}}}
 U.岗位上的=function() return {猪={{'猪肉',1}}} end
 local function kill(monster,x)
  local drops={}
  S.__gm_corpse_drop_v301({属性={名称=monster,等级=2},地图格子={x=x or 10,y=10},所属阵营='敌方'},drops)
  assert(not failure,failure)
  if monster=='猪' then
   local drop=assert(drops[1]).物品道具
   assert(drop.名称=='猪肉' and drop.叠加==0 and drop.附加.品质>=1 and drop.附加.品质<=10)
  end
 end
 assert(S.__gm_check_skill_cast_v363())
 return S,role,exits,kill,practice
end

local old,oldrole,oldexits,oldkill=scenario('old','采集',{0,0,3})
oldkill('猪')
local old_valid=old.__gm_check_skill_cast_v363()
assert(oldrole.技能.采集[2]==1 and not old_valid and oldexits()==1, table.concat(oldrole.技能.采集,","))
print('OLD_PIG_PRACTICE_EXIT_REPRODUCED')

local S,role,exits,kill=scenario('new','采集',{0,0,3})
kill('猪',100)
assert(role.技能.采集[2]==0)
local animals={'猪','鸡','牛','羊','狼','猪'}
for i,monster in ipairs(animals) do
 kill(monster)
 assert(role.技能.采集[1]==math.floor(i/3) and role.技能.采集[2]==i%3)
 assert(S.__gm_check_skill_cast_v363() and exits()==0)
end
role.技能.采集[2]=999
assert(not S.__gm_check_skill_cast_v363() and exits()==1)
print('NEW_PIG_PRACTICE_AND_LEVEL_UP_PASS')

local unknown,unknownrole,unknownexits,unknownkill=scenario('new','采集')
unknownkill('猪')
assert(unknownrole.技能.采集==nil and unknown.__gm_check_skill_cast_v363() and unknownexits()==0)
local legacy,legacyrole,legacyexits,legacykill=scenario('new','采集',{0,0})
legacykill('猪')
assert(legacyrole.技能.采集[3]==0 and legacy.__gm_check_skill_cast_v363() and legacyexits()==0)
local maxed,maxrole,maxexits,maxkill=scenario('new','采集',{3,0,3})
maxkill('猪')
assert(maxrole.技能.采集[3]==4 and maxed.__gm_check_skill_cast_v363() and maxexits()==0)

local mining,mine_role,mine_exits,_,practice=scenario('new','挖矿',{0,0,3})
practice('挖矿')
assert(mine_role.技能.挖矿[2]==1 and mining.__gm_check_skill_cast_v363() and mine_exits()==0)
print('PRACTICE_BOUNDARIES_AND_MINING_PASS')
