local old,new=fixture('old'),fixture('new')
local count,changes,untuned=0,0,0
local skill={伤害方式='破坏'}
for name,row in pairs(rows) do
 local a,b=old.spawn(name),new.spawn(name)
 local template=new.get('char',name)
 for i,k in ipairs(keys) do
  local raw=row[i]
  local former=a.属性[k]
  local shown=0
  if former>0 then
   shown=math.min(10,former+2)
  elseif former<0 then
   shown=math.max(-10,former-2)
  end
  local label=name..' '..k
  eq(template[k],shown,label..' template')
  eq(template.属性集[k],shown,label..' stats')
  eq(b.属性[k],shown,label..' spawned')
  local attack='攻'..types[i]..'元素'
  local ctx=new.element('out','hero',attack,b,skill,20)
  eq(ctx.log_resist,shown,label..' log panel')
  eq(ctx.log_original_resist,raw,label..' log raw')
  eq(ctx.log_resist_units,shown,label..' combat uses the panel value')
  eq(ctx.delta,former<0 and 40 or 20,label..' attachment')
  local factor=1-shown*0.05
  eq(ctx.factor,factor,label..' integer resistance factor')
  local expected=(math.max(0,100*factor-6)+math.max(0,ctx.delta*factor-4))*0.9
  assert(math.abs(new.element('normal_damage',ctx,100,6,nil,0)-expected)<0.000001,label)
  local old_tick,new_tick
  old.element('periodic_skill',function()
   local c=old.element('out','hero',attack,a,skill,20)
   old_tick=old.element('normal_damage',c,100,6,nil,0)
  end)
  new.element('periodic_skill',function()
   local c=new.element('out','hero',attack,b,skill,20)
   new_tick=new.element('normal_damage',c,100,6,nil,0)
  end)
  eq(old_tick,new_tick,label..' legacy periodic damage')
  count=count+1
  if shown~=former then changes=changes+1 end
  if not (former~=0) and raw~=0 then untuned=untuned+1 end
 end
end
eq(count,1827)
eq(untuned,31,'fractional entries rounded to zero use neutral combat')
assert(changes>0)

local function check_hud(fixture,name,label,element_value)
 local text=fixture.hud(fixture.spawn(name))
 assert(text:find(label,1,true) and text:find(element_value,1,true),text)
 return text
end
check_hud(old,'骷髅弓箭手','防御元素:','防火元素)+3')
local archer=check_hud(new,'骷髅弓箭手','元素抗性:','防火元素)+5')
assert(archer:find('防神元素)-4',1,true))
check_hud(new,'骷髅士兵','元素抗性:','防冰元素)+3')
check_hud(new,'尸王','元素抗性:','防火元素)-3')
check_hud(new,'赤龙女王','元素抗性:','防冰元素)-10')
local laishi=new.U.版本选择
new.U.版本选择=nil
check_hud(new,'骷髅弓箭手','防御元素:','防火元素)+15')
new.U.版本选择=laishi

os.remove('Log/guimeng_combat_latest.txt')
new.E.io=io
for _,sample in ipairs({{'骷髅弓箭手','攻火元素',82,72},{'尸王','攻火元素',119,135},
                        {'魔神怪','攻风元素',151,161},{'赤龙女王','攻冰元素',180,180}}) do
 local a,ha=old.hit(old.spawn(sample[1]),sample[2])
 local b,hb=new.hit(new.spawn(sample[1]),sample[2])
 eq(a,sample[3],sample[1]..' v1.485 hit')
 eq(b,sample[4],sample[1]..' v1.486 hit')
 eq(ha,a,sample[1]..' v1.485 actual HP loss')
 eq(hb,b,sample[1]..' v1.486 actual HP loss')
 print(sample[1],sample[2],a,b)
end
new.flush()
local text=read_file('Log/guimeng_combat_latest.txt')
assert(text:find('目标元素抗性=5  目标原始元素抗性=15  目标元素抗性换算值=5',1,true))
assert(text:find('目标元素抗性=-3  目标原始元素抗性=-2  目标元素抗性换算值=-3',1,true))
eq(old.exits(),0)
eq(new.exits(),0)
print('MONSTER_RESIST_V486_PASS',mode,count,changes,'values changed; bounds, native label, actual HP and periodic')
