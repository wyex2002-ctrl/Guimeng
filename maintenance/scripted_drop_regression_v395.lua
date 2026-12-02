local S,_,_,_,_,_,_,E=boot('new')
local U=E.Ux雌
local win={控件组={}}
local toggle,trace
S.__gm_diag_checkpoint_v159=function(label,state) assert(label=='test_rates.toggle');trace=state end
S.取窗口对象=function(id) assert(id==561);return win end
local font={解析=function(s)return s end,取宽度=function()return 35 end,取高度=function()return 16 end}
E.__Res=function(kind) return kind==2 and font or {} end
function win:增加控件(_,name,x,y,z,w,h,label,image,style,callbacks)
 local events=callbacks[1]()
 toggle=events.Main
 self.控件组[1]={名称=name,对象={}}
end
assert(S.__gm_sync_save_btn_v342() and toggle)

local roll=1
local picked_name,quality
local sandbox={
 math={ceil=math.ceil},
 Gly独={取随机数=function(lo,hi) assert(lo==1);return math.min(roll,hi) end,
        取道具信息_名称=function(name) return {名称=name,分类='装备'} end},
 Ux雌={窗口相关={全图窗口=function(name,lvl)
  picked_name,quality=name,lvl;return {名称=name,附加={条数=3}}
 end}},
 table={insert=table.insert,tostring=function(item) return item.名称 end},
 文本加解密=function(text) return text end,
 __gm_test_rates_v394=S.__gm_test_rates_v394,
}
local monster={掉宝倍数=1,属性={附加={等级=13}},附加={掉落={}}}
local function load_roll(from)
 local fn=setfenv(assert(loadfile('drop_'..from..'.ljbc')),sandbox)
 assert(debug.setupvalue(fn,1,{对象=monster}))
 return fn
end
local prior,fixed=load_roll('old'),load_roll('new')
local function generated(fn,denominator)
 monster.附加.掉落={}
 picked_name,quality=nil,nil
 fn({{名称='测试装备',几率=denominator,数量=1}})
 local n=#monster.附加.掉落
 if n==1 then
  assert(picked_name=='测试装备' and quality==13 and monster.附加.掉落[1]==picked_name)
 else assert(n==0 and picked_name==nil) end
 return n
end
local function wins(fn,denominator)
 local count=0
 for i=1,denominator do roll=i;count=count+generated(fn,denominator) end
 return count
end

assert(trace==nil and wins(fixed,200)==1)
toggle()
assert(trace=='on' and wins(prior,200)==1 and wins(fixed,200)==10)
assert(wins(fixed,5)==5)
U.版本选择='前尘忆梦'
assert(wins(fixed,200)==1)
U.版本选择='来世续缘'
toggle()
assert(trace=='off' and wins(fixed,200)==1)
print('SCRIPT_DROP_PASS old ON 1/200, new OFF 1/200, new ON 10/200, capped and scoped')
