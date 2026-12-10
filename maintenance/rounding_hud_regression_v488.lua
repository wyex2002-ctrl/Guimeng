local old,new=fixture('old'),fixture('new')
local function native(f,name)
 return setfenv(assert(loadfile(name..'.ljbc')),f.E)
end
local function test_hit(f,version)
 local target=f.spawn('骷髅弓箭手')
 target.属性.伤害减免=0
 target.属性.最小魔防,target.属性.最大魔防=11,11
 local merc={id=17,HP=500,属性={hp=500,最大生命值=500,击中回血=0,击中回蓝=0,暴击几率=0,暴击伤害=0}}
 f.U.佣兵对象=merc
 local config={施放位置='目标',伤害方式='破坏'}
 local ctx=f.element('out','merc','攻雷元素',target,config,26)
 eq(ctx.factor,0.85,'integer resistance')
 local args={target.id,'刺客普通攻击',1,target,{行会选中={}},{佣兵={技能={}}},config,0,
             [15]=114,[18]=2,[20]=0,[21]=ctx}
 local log=f.S.__gm_combat_log_v474
 log('start',merc,target,'佣兵取整')
 local hit=native(f,'merc_attack')(unpack(args,1,170))
 log('apply_hit',native(f,'receive_event'),'佣兵取整',target,merc,hit[1],false,0,0)
 eq(600-target.属性.hp,hit[1],'native event HP after rounding')

 local hero=f.S.Hero
 f.E.FXru胃啪.属性.防冰元素=15
 f.E.FXru胃啪.属性.最小魔防,f.E.FXru胃啪.属性.最大魔防=11,11
 f.U.主角伤害减免=0
 local fn=native(f,version..'_incoming')
 local attack={附加={攻击元素='攻冰元素'},攻冰元素=26,百分伤害=0,
               真伤几率=0,暴击几率=0,暴击伤害=0,击中回血=0}
 local function take(base,element,def,want)
  hero.属性.hp,hero.属性.maxhp=500,500
  attack.攻冰元素=element
  f.E.FXru胃啪.属性.最小魔防,f.E.FXru胃啪.属性.最大魔防=def,def
  log('start',target,hero,'怪物取整')
  local result=fn(unpack({0,'怪物取整',1,{显示名='物理'},attack,0,[8]=base,[9]=1,[11]=20,[12]=40,
                         [14]=0,[15]=0,[17]=1,[18]=100,[21]={行会选中={}}},1,170))
  eq(result[1],want,'original monster damage entry')
  log('apply_hit',native(f,'receive_hero'),'怪物取整',hero,target,result[1],false,0,0)
  eq(500-hero.属性.hp,want,'native hero HP after rounding')
 end
 take(114,26,11,version=='new' and 108 or 107)
 take(104,20,7,98)
 return hit[1]
end

eq(test_hit(old,'old'),107,'v1.487 real log inputs')
eq(test_hit(new,'new'),108,'v1.488 real log inputs')
eq(new.element('round',107.99999999999999),108)
eq(new.element('round',107.9999999),107)
eq(new.element('round',98.4),98)
eq(new.element('round',0.9999999999999999),1)
eq(new.element('round',0.1),0)
eq(new.element('round',108),108)
eq(new.element('round',1e13-0.25),1e13-1)
local kept
new.element('periodic_skill',function() kept=new.element('round',107.99999999999999) end)
eq(kept,107,'status damage keeps its existing rounding')

local monster=new.spawn('骷髅武士')
local text=new.hud(monster)
assert(text:find('元素抗性:',1,true),text)
local previous_label=(text:gsub('元素抗性','防御元素'))
local function frame(f,version,value)
 local sprites,draws=0,{}
 f.E.D2D_精灵={创建=function(x,y,mode,w,h)
  eq(x,0);eq(y,0);eq(mode,0);eq(w,1);eq(h,1)
  sprites=sprites+1
  return {置颜色=function() end,显示_范围缩放=function(_,a,b,c,d) draws[#draws+1]={a,b,c,d} end}
 end}
 f.E.ARGB=function(...) return 1 end
 local object={聊天内容组={属性回调={内容=value}}}
 local show=native(f,version..'_frame')
 local args={object,[3]=100,[4]=15,[5]=400,[6]=18,[9]=255}
 show(unpack(args,1,90))
 if sprites>0 then
  eq(#draws,2,'inner and outer drawn')
  eq(table.concat(draws[1],','),'98,13,502,35','outer border geometry')
  eq(table.concat(draws[2],','),'100,15,500,33','inner fill geometry')
  show(unpack(args,1,90))
  eq(sprites,2,'reuses sprites')
  eq(#draws,4,'next frame still draws both')
 end
 return sprites
end
eq(frame(old,'old',text),0,'v1.487 reproduces the missing frame')
eq(frame(old,'old',previous_label),2,'old label works on v1.487')
eq(frame(new,'new',text),2,'new label works on v1.488')
eq(frame(new,'new',previous_label),2,'old label still gets its frame')
eq(frame(new,'new','#t(4,4,4,4) 攻击元素:#W 其他气泡'),0,'ordinary bubbles avoid this frame')

local function coordinator(f,version,value)
 local actor=f.spawn('骷髅武士')
 f.S.屏幕事件组={actor}
 f.S.屏幕气泡组={}
 f.S.控制对象={攻击目标=actor}
 f.E.Ae冻集.鼠标焦点事件对象=nil
 f.E.Sys.run=function(cmd,callback,args)
  eq(cmd,'fun')
  callback(unpack(args))
 end
 actor.回调脚本={__gm_monsterinfo_v137=function() end,动作监视=function()
  f.S.屏幕气泡组[1]={对象={聊天内容组={属性回调={内容=value}}}}
 end}
 local tick=setfenv(assert(loadfile(version..'_coordinator.lua')),f.E)()
 tick(f.S)
 local selected=f.S.屏幕气泡组[1]
 if selected then
  actor.属性.hp=541
  tick(f.S)
  eq(f.S.屏幕气泡组[1],selected,'locked target bubble reused')
  assert(selected.对象.聊天内容组.属性回调.内容:find('541/600',1,true))
 end
 return selected~=nil
end
eq(coordinator(old,'old',text),false,'v1.487 coordinator drops the new label')
eq(coordinator(new,'new',text),true,'v1.488 keeps the new label and refreshes HP')
eq(coordinator(new,'new',previous_label),true,'v1.488 keeps the legacy label')
eq(old.exits(),0)
eq(new.exits(),0)
print('ROUNDING_HUD_V488_PASS',mode,'107->108, 98.4->98, native HP, borders, locked tooltip and live HP')
