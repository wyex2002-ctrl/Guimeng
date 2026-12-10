local old,new=fixture('old'),fixture('new')
local count,positive,negative,zeros=0,0,0,0
local skill={伤害方式='破坏'}
for name,row in pairs(rows) do
 local target=new.spawn(name)
 local template=new.get('char',name)
 for i,key in ipairs(keys) do
  local raw=row[i]
  local units=0
  if raw>0 then units=math.min(10,math.max(1,math.floor(raw/5+0.5))+2) end
  if raw<0 then units=math.max(-10,math.min(-1,math.ceil(raw/5-0.5))-2) end
  eq(template[key],units,name..' template')
  eq(template.属性集[key],units,name..' base attributes')
  eq(target.属性[key],units,name..' spawned attributes')
  local attack='攻'..types[i]..'元素'
  local ctx=new.element('out','hero',attack,target,skill,20)
  eq(ctx.log_resist,units,name..' panel')
  eq(ctx.log_original_resist,raw,name..' original value')
  eq(ctx.log_resist_units,units,name..' uses the integer')
  eq(ctx.delta,raw<0 and 40 or 20,name..' elemental attachment')
  local factor=1-units*0.05
  eq(ctx.factor,factor,name..' normal multiplier')
  local expected=(math.max(0,100*factor-6)+math.max(0,ctx.delta*factor-4))*0.9
  assert(math.abs(new.element('normal_damage',ctx,100,6,nil,0)-expected)<0.000001,name)
  new.element('periodic_skill',function()
   local periodic=new.element('out','hero',attack,target,skill,20)
   eq(periodic.factor,factor,name..' periodic resistance also uses integers')
  end)
  count=count+1
  if raw>0 and raw<3 then
   eq(units,3,name..' small positive resisted hit')
   positive=positive+1
  elseif raw<0 and raw>-3 then
   eq(units,-3,name..' small negative weakness')
   negative=negative+1
  elseif raw==0 then
   eq(units,0,name..' neutral')
   zeros=zeros+1
  end
 end
end
eq(count,1827)
eq(positive,31)
eq(negative,5)
assert(zeros>0)

local function check_hud(name,value)
 local text=new.hud(new.spawn(name))
 assert(text:find('元素抗性:',1,true) and text:find(value,1,true),text)
end
check_hud('腐烂僵尸','防冰元素)+3')
check_hud('尸王','防火元素)-3')
check_hud('骷髅士兵','防冰元素)+3')
check_hud('赤龙女王','防冰元素)-10')

os.remove('Log/guimeng_combat_latest.txt')
new.E.io=io
for _,sample in ipairs({{'腐烂僵尸','攻冰元素',99,82},{'骷髅弓箭手','攻火元素',72,72},
                        {'尸王','攻火元素',135,135},{'赤龙女王','攻冰元素',180,180}}) do
 local a,ha=old.hit(old.spawn(sample[1]),sample[2])
 local b,hb=new.hit(new.spawn(sample[1]),sample[2])
 eq(a,sample[3],sample[1]..' v1.486 hit')
 eq(b,sample[4],sample[1]..' v1.487 hit')
 eq(ha,a,sample[1]..' old actual HP loss')
 eq(hb,b,sample[1]..' actual HP loss')
 print(sample[1],sample[2],a,b)
end
new.flush()
local text=read_file('Log/guimeng_combat_latest.txt')
assert(text:find('目标元素抗性=3  目标原始元素抗性=2  目标元素抗性换算值=3',1,true))
assert(text:find('目标元素抗性=-3  目标原始元素抗性=-2  目标元素抗性换算值=-3',1,true))
eq(old.exits(),0)
eq(new.exits(),0)
print('MONSTER_RESIST_V487_PASS',mode,count,positive,negative,zeros,'integer combat, sign, HUD and actual HP')
