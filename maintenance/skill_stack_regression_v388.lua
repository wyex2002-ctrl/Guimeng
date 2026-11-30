local function noop() end
local function copy(t,deep)
 if type(t)~='table' then return t end
 local out={}
 for k,v in pairs(t) do out[k]=deep and copy(v,true) or v end
 return out
end
local function fixture(label)
 local S,role,_,_,_,_,exits,E=boot(label,'fallback')
 local function native(mid,index,upvalue)
  local f=setfenv(assert(loadfile(label..'_'..mid..'_'..index..'.ljbc')),E)
  if upvalue then assert(debug.setupvalue(f,1,upvalue)) end
  return f
 end
 for _,mid in ipairs({12,14,34}) do assert(loadfile(label..'_'..mid..'.ljbc')) end
 local U=E.Ux雌
 U.游戏音效={按键音效1={播放=noop}}
 E.对话窗口={对话=noop,关闭=noop}
 E.L常量={颜色_黄=0,颜色_红=-1}
 E.物品格子18={}
 E.物品格子400={}
 E.物品格子4={}
 E.技能小标签={}
 E.是否为调试版=function() return false end
 E.调试输出2=noop
 E.Gly独.取随机数=function(a,b) return b==20 and 2 or a end
 E.FXru胃啪.等级=30
 E.FXru胃啪.金币=1500000
 E.FXru胃啪.增加技能=noop
 E.FXru胃啪.取技能列表=function() return {'采集','挖矿','防御','火球术'} end
 E.FXru胃啪.删除技能=noop
 E.FXru胃啪.删除状态=noop
 E.table=setmetatable({copy=copy},{__index=table})
 U.窗口相关={界面切换=function(delta) E.FXru胃啪.金币=E.FXru胃啪.金币+delta end,
         大善大师=noop,宝宝操作=noop,转生相关=noop}
 U.佣兵对象={等级=30}
 local def={{修炼等级=1},{修炼等级=1},{修炼等级=1},{修炼等级=1}}
 U.大堵塞就=function() return {采集=def,挖矿=def,防御=def,主灵融合=def,火球术=def} end
 E.__gm_inventory_transaction_v363=S.__gm_inventory_transaction_v363
 E.Sys={get=native(14,460,S),run=noop}
 return S,role,E,native,exits
end

local old,oldrole,olde,oldnative,oldexits=fixture('old')
assert(old.__gm_check_skill_cast_v363())
oldnative(12,7033,{})()
assert(oldrole.技能.防御 and not old.__gm_check_skill_cast_v363() and oldexits()==1)
local S,role,E,native,exits=fixture('new')
assert(S.__gm_check_skill_cast_v363())
local defend=native(12,7033,{})
defend()
assert(role.技能.防御[3]==3 and E.FXru胃啪.金币==500000 and S.__gm_check_skill_cast_v363() and exits()==0)
E.FXru胃啪.金币=1500000
defend()
assert(E.FXru胃啪.金币==1500000 and exits()==0)
for i,index in ipairs({3841,3844,3847}) do
 if i>1 then assert(S.__gm_learned_skill_write_v363('level',role.技能.主灵融合,'主灵融合',i-1)) end
 local teach=native(12,index,{id='主灵融合'..i})
 assert(teach(1),'fusion tier '..i)
 assert(not teach(1),'repeated fusion book tier '..i)
 assert(role.技能.主灵融合[3]==i and S.__gm_check_skill_cast_v363() and exits()==0)
end
print('SPECIAL_LESSONS_PASS')

for i,index in ipairs({1427,1430,1433}) do
 local core,r,env,callback,end_count=fixture('new')
 r.技能={采集={1,2,3},挖矿={0,2,3},防御={3,0,3},火球术={2,1,3}}
 local starting=r.技能
 r.佣兵={技能={挖矿={0,0,3}}}
 local merc=r.佣兵.技能
 assert(core.__gm_check_skill_cast_v363())
 env.Gly独.取控件对象=function() return {} end
 env.Gly独.取道具信息_格子=function() return {附加={职业转换=i}} end
 local event=callback(12,index,{id=({'转职证明_战士','转职证明_法师','转职证明_道士'})[i]})
 event(32)
 assert(r.职业==i and r.技能~=starting and r.佣兵.技能==merc and r.技能.火球术==nil)
 for _,key in ipairs({'采集','挖矿','防御'}) do assert(r.技能[key]==starting[key]) end
 assert(core.__gm_check_skill_cast_v363() and end_count()==0)
 r.技能={防御=r.技能.防御}
 assert(not core.__gm_check_skill_cast_v363() and end_count()==1)
end
print('CLASS_CHANGE_AND_TAMPER_PASS')

local legacy,lrole,lenv,lnative,lexits=fixture('new')
lrole.技能.采集={1,0}
lrole.佣兵={技能={挖矿={1,0}}}
assert(legacy.__gm_check_skill_cast_v363())
lnative(12,322)({显示名='采集',技能说明='查看'},nil)
assert(lrole.技能.采集[3]==nil and legacy.__gm_check_skill_cast_v363())
lnative(12,204,{刷新技能=noop})('采集')
lnative(12,271,{佣兵刷新=noop})('挖矿')
assert(lrole.技能.采集[2]==1 and lrole.技能.采集[3]==3)
assert(lrole.佣兵.技能.挖矿[2]==1 and lrole.佣兵.技能.挖矿[3]==3)
assert(legacy.__gm_check_skill_cast_v363() and lexits()==0)
lrole.技能.采集[3]=nil
assert(not legacy.__gm_check_skill_cast_v363() and lexits()==1)
print('LEGACY_SKILL_RECORD_PASS')

local function inv(label,story,fail_second_add)
 local sys,r,e,nb,denied=fixture(label)
 e.Ux雌.版本选择=story or '来世续缘'
 local boxes={[32]={__p=noop},[33]={__p=noop},[34]={__p=noop}}
 sys.包裹物品组=boxes
 sys.Hero.背包格子={{32,{},true},{33,{},true},{34,{},true}}
 sys.Hero.回调脚本={}
 sys.数据保护=function(t) return t end
 sys.qs_item_box=noop
 sys.脚本关联处理=noop
 sys.屏幕提示=noop
 sys.格式化道具属性=noop
 sys.更新道具属性=noop
 sys.取包裹剩余空位=function(cat)
  if cat~='不限制' then return 0 end
  local count=0
  for _,box in pairs(boxes) do if not box.道具 then count=count+1 end end
  return count
 end
 sys.取包裹指定物品个数=function(n)
  local count=0
  for _,box in pairs(boxes) do if box.道具 and box.道具.名称==n then count=count+box.道具.数量 end end
  return count
 end
 e.intable=function(t,v) for _,x in pairs(t) do if x==v then return true end end end
 local trace={}
 local add=nb(14,456,sys)
 if fail_second_add then
  local calls=0
  sys.增加物品=function(...)
   calls=calls+1
   if calls==2 then
    trace.before_failure=boxes[32].道具.数量
    return false
   end
   return add(...)
  end
 else
  sys.增加物品=add
 end
 nb(14,616)(sys)
 local function seed(i,n,count,attrs)
  local item={名称=n,显示名=n,数量=count,叠加=1,分类='道具',子类='消耗品',
              价格=21,属性=attrs or {},附加={叠加上限=999}}
  boxes[i].道具=item
  if story~='前尘忆梦' then assert(sys.__gm_stack_count_v363(item,count)) end
  return item
 end
 return sys,e,nb,denied,boxes,seed,trace
end

local legacy_inv,_,_,_,oldboxes,oldseed=inv('old')
local left=oldseed(32,'金创药_小',10)
oldseed(33,'金创药_小',10)
legacy_inv.__gm_potion_sort_v158({{id=32,数量=10},{id=33,数量=10}},oldboxes,{32,33})
assert(left.数量==20 and not legacy_inv.__gm_ac_api_v355.verify_item(left))
print('OLD_SIGNED_SORT_MISMATCH_REPRODUCED')

for _,name in ipairs({'金创药_小','魔法药_小','回城卷'}) do
 local sys,env,nb,denied,boxes,seed=inv('new')
 local api=sys.__gm_ac_api_v355
 local a=seed(32,name,990)
 local b=seed(33,name,20)
 local rows={{id=32,数量=990},{id=33,数量=20}}
 sys.__gm_potion_sort_v158(rows,boxes,{32,33})
 assert(a.数量==999 and b.数量==11 and rows[1].数量==999 and rows[2].数量==11)
 assert(api.verify_item(a) and api.verify_item(b) and denied()==0)
 local drag=nb(34,11)
 env.Q_鼠标={被占用=true,占用类型='道具',格子标识=33,物品来源=boxes[33]}
 local ctrl={格子组=boxes,标识=32,能否放下=function()return true end}
 assert(drag(ctrl) and a.数量==999 and b.数量==11 and env.Q_鼠标.被占用)
 local remove=nb(14,441,sys)
 remove(name,15)
 assert(drag(ctrl))
 assert(a.数量==995 and not boxes[33].道具 and not env.Q_鼠标.被占用 and api.verify_item(a))
 local drop=copy(a,true)
 drop.数量=nil
 drop.附加.__gm_isig=nil
 assert(sys.增加物品(drop,1))
 assert(a.数量==996 and api.verify_item(a) and denied()==0)
 local c=seed(33,name,2,{攻击=10})
 sys.__gm_potion_sort_v158({{id=32,数量=996},{id=33,数量=2}},boxes,{32,33})
 assert(a.数量==996 and c.数量==2 and api.verify_item(c))
end
print('SIGNED_SORT_DRAG_PICKUP_PASS')

local sys,_,_,denied,boxes,seed=inv('new')
local source=seed(33,'回城卷',20)
local target=seed(32,'回城卷',990)
source.数量=21
sys.__gm_potion_sort_v158({{id=32,数量=990},{id=33,数量=21}},boxes,{32,33})
assert(denied()==1 and target.数量==990)
local other,_,_,_,otherboxes,otherseed=inv('new','前尘忆梦')
local unchanged=otherseed(32,'回城卷',10)
otherseed(33,'回城卷',20)
other.__gm_potion_sort_v158({{id=32,数量=10},{id=33,数量=20}},otherboxes,{32,33})
assert(unchanged.数量==30)
print('STACK_TAMPER_AND_OTHER_STORY_PASS')

local rollback,_,_,rollback_exits,rb_boxes,rb_seed,trace=inv('new',nil,true)
local half=rb_seed(32,'金创药_小',990)
local dose=copy(half,true)
dose.数量,dose.附加.__gm_isig=nil,nil
assert(not rollback.增加物品(dose,20))
assert(trace.before_failure==999 and half.数量==990 and not rb_boxes[33].道具 and not rb_boxes[34].道具)
assert(rollback.__gm_ac_api_v355.verify_item(half) and rollback_exits()==0)
print('STACK_FAILURE_ROLLBACK_PASS')


local prior=fixture('old')
local current=fixture('new')
local raw=assert(prior.__gm_ac_api_v355.wrap_dat_bytes(path,data))
assert(current.__gm_ac_api_v355.unwrap_dat_bytes(path,raw)==data)
local fresh=assert(current.__gm_ac_api_v355.wrap_dat_bytes(path,data))
assert(prior.__gm_ac_api_v355.unwrap_dat_bytes(path,fresh)==data)
assert(select(2,current.__gm_ac_api_v355.unwrap_dat_bytes(path,fresh:gsub('CONTROLLED','ALTERED'))))
print('DAT_SIGNED_FORMAT_ROUNDTRIP_PASS')
