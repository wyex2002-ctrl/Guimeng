local function noop() end

local function skill_fixture(label, story)
 local S,role,_,_,_,_,exits,E=boot(label)
 E.Ux雌.版本选择=story or '来世续缘'
 local function native(mid,index,upvalue)
  local path=label..'_'..mid..'_'..index..'.ljbc'
  local env=E
  if mid==12 then
   env=setmetatable({},{__index=function(_,name)
    if name~='_G' and name~='pcall' and name~='xpcall' then return E[name] end
   end})
  end
  local f=setfenv(assert(loadfile(path)),env)
  if upvalue then assert(debug.setupvalue(f,1,upvalue)) end
  return f
 end
 local definitions=assert(loadfile(label..'_fireball.ljbc'))()
 definitions.技能数量={}
 E.Ux雌.大堵塞就=function() return definitions end
 E.Ux雌.呦西鸽子=function() return {[32]={道具={名称='火球术'}}} end
 E.Ux雌.邮箱掉线=function() return 0 end
 E.物品格子4={}
 E.物品格子18={}
 E.L常量={颜色_黄=0,颜色_绿=0,颜色_红=0}
 E.__gm_inventory_transaction_v363=S.__gm_inventory_transaction_v363
 E.Sys={get=native(14,460,S)}
 E.Gly独.取随机数=function(low,high) return high end
 E.Gly独.修改技能信息=native(14,221,S)
 E.FXru胃啪.增加技能=function(name)
  return native(14,222,S)(name)
 end
 S.Hero.技能信息={}
 S.Hero.主角配置={}
 S.格式化技能属性=function() return '' end
 E.Q_文字={}
 E.Ae冻集={技能提示宽度=300}
 E.丰富文本_解析=function() return {},0,0 end
 local row={名称='火球术',冷却时间=60,子弹射程=800,消耗魔法=0,消耗魔法_百分比=false,
            消耗生命=0,风格提示={}}
 S.游戏技能组={火球术=row}
 S.游戏属性组={钉耙猫={原始_maxhp=70,原始_maxmp=1,经验值=10,攻击距离=1}}
 S.游戏道具组={火球术={价格=200,冷却时间=0}}
 local refresh=native(12,story=='前尘忆梦' and 167 or 205)
 local book=native(12,166,{技能页面=noop,刷新技能=refresh,元素窗口=noop})
 local practice=native(12,204,{刷新技能=refresh})
 S.__gm_ac_tick_v355(1000)
 return S,role,row,book,practice,refresh,exits,E,native
end

files={}
local old,old_role,old_row,old_book,_,_,old_exits=skill_fixture('old')
assert(old_book(32) and old_role.技能.火球术[1]==0 and old_row.消耗魔法==2)
old.__gm_ac_tick_v355(2000)
assert(old_exits()==1 and old.__gm_ac_locked_v355)
assert(files['Log/gm_ac.log']:find('E_RUNTIME_TEMPLATE',1,true))
print('V388_FIREBALL_LESSON_FALSE_EXIT_REPRODUCED')

-- Candidate cases.
files={}
local S,role,row,book,practice,refresh,exits,E,native=skill_fixture('new')
assert(book(32) and role.技能.火球术[1]==0 and row.消耗魔法==2)
S.__gm_ac_tick_v355(2000)
assert(exits()==0,files['Log/gm_ac.log'])
local learned=role.技能.火球术
assert(book(32) and role.技能.火球术==learned and exits()==0)
for t=1,10 do
 practice('火球术')
 S.__gm_ac_tick_v355(2000+t*600)
end
assert(learned[1]>0 and exits()==0,files['Log/gm_ac.log'])
local rank_mana=E.Ux雌.大堵塞就().火球术[learned[1]+1].消耗魔法
refresh()
S.__gm_ac_tick_v355(9000)
assert(exits()==0 and row.消耗魔法==math.floor(rank_mana/2)
       and row.冷却时间==60 and row.子弹射程==800)
local update=E.Gly独.修改技能信息
assert(update('火球术',{消耗魔法_百分比=20,冷却时间=72,子弹射程=900,消耗魔法P=1}))
assert(row.消耗魔法==10 and row.消耗魔法_百分比==true)
S.__gm_ac_tick_v355(10000)
assert(exits()==0 and row.冷却时间==72 and row.子弹射程==900)
assert(update('火球术',{消耗魔法=6}) and row.消耗魔法==3 and row.消耗魔法_百分比==false)
S.__gm_ac_tick_v355(11000)
assert(exits()==0)
print('NATIVE_BOOK_PRACTICE_REFRESH_AND_MANA_PASS')

local reader,reader_role,reader_row,_,_,refresh_reader,reader_exits,reader_env,reader_native=skill_fixture('new')
local book_slot={道具={名称='火球术',附加={}}}
reader_env.Gly独.从ID取格子=function() return book_slot end
local read_book=reader_native(12,203,{刷新技能=refresh_reader,命中状态=noop})
assert(read_book(32) and reader_role.技能.火球术[1]==0 and reader_row.消耗魔法==2)
reader.__gm_ac_tick_v355(2000)
assert(reader_exits()==0)
print('NATIVE_ORDINARY_SKILL_BOOK_PASS')

row.冷却时间=0
assert(not update('火球术',{消耗魔法=4}))
assert(exits()==1 and row.消耗魔法==3)
print('SKILL_REFRESH_REJECTS_INVALID_PREVIOUS_STATE')

for _,test in ipairs({
 {'游戏属性组','钉耙猫','经验值'}, {'游戏道具组','火球术','价格'},
 {'游戏技能组','火球术','子弹射程'}, {'游戏技能组','火球术','消耗魔法'},
}) do
 files={}
 local game,_,_,learn,_,_,exit_count=skill_fixture('new')
 assert(learn(32))
 game[test[1]][test[2]][test[3]]=1
 game.__gm_ac_tick_v355(2000)
 assert(exit_count()==1 and game.__gm_ac_locked_v355,table.concat(test,'/'))
 local log=files['Log/gm_ac.log']
 assert(log:find('E_RUNTIME_TEMPLATE',1,true) and log:find(test[3],1,true))
end
print('UNAUTHORISED_TEMPLATE_CHANGES_AND_DIAGNOSTICS_PASS')

local front,front_role,front_row,front_book,_,_,front_exits=skill_fixture('new','前尘忆梦')
assert(front_book(32) and front_role.技能.火球术[1]==0 and front_row.消耗魔法==4)
front.__gm_ac_tick_v355(2000)
assert(front_exits()==0)
print('FRONT_STORY_BOOK_UNCHANGED')
