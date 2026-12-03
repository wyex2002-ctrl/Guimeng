local function noop() end
local function zero(t) return setmetatable(t or {},{__index=function() return 0 end}) end
local function load(label,name,environment,upvalue)
 local f=setfenv(assert(loadfile(label..'_'..name..'.ljbc')),environment)
 if upvalue then assert(debug.setupvalue(f,1,upvalue)) end
 return f
end

local function setup(label,story)
 local s,_,_,_,_,_,_,env=boot(label)
 local u=env.Ux雌
 u.版本选择=story
 local hero={id=0,HP=100,MP=0,属性=zero({攻火元素=30})}
 env.FXru胃啪=hero
 local rank={位置=2,减少生命=2,削弱防御=3,初始等级=1,限制等级=7,继承幻影=1}
 local role={技能={施毒术={0},施毒大法={0}},名称='主角'}
 local scene={宝宝={},宝宝数量=0,宝宝颜色={-1}}
 u.啾啾啵啵=function() return role end
 u.胚子考虑=function() return scene end
 u.大堵塞就=function()
  return {施毒术={rank},施毒大法={rank},超强召唤骷髅={rank},超强召唤神兽={rank}}
 end
 u.窗口相关={宝宝操作=noop,宝宝属性=noop,随机传送=noop,元素窗口=noop}
 u.游戏音效={神兽变身音效={播放=noop}}
 u.主角最小破坏,u.主角最大破坏=20,40
 s.包裹物品组={[4]={道具={名称='血花落照',分类='装备',子类='项链',附加={}}},
                 [400]={道具={名称='血花落照',分类='装备',子类='项链',附加={}}}}
 local math_env=setmetatable({round=function(x) return math.floor(x+0.5) end},{__index=math})
 local e={Ux雌=u,FXru胃啪=hero,math=math_env,type=type,tonumber=tonumber,pairs=pairs,table=table,
          __gm_poison_v392=s.__gm_poison_v392,__gm_element_v392=s.__gm_element_v392}
 local proxy_system={}
 local protect=load(label,'property_proxy',
                    {type=type,pairs=pairs,table=table,string=string,tostring=tostring,setmetatable=setmetatable},
                    proxy_system)
 proxy_system.数据保护=protect
 local target={id=1,所属阵营='敌方',HP=100,属性={hp=100},BUFF组={},
               地图格子={x=1,y=1},地图坐标={x=1,y=1}}
 local buffs,draws={},0
 local active_pet,next_id
 next_id=50
 e.Gly独={取随机数=function(lo,hi) draws=draws+1;return draws%2==1 and lo or hi end,
         事件对象=function(id) if id==1 then return target end return active_pet end,
         取出技能信息=function(n) return {显示名=n} end,
         主仆绑定=function(template)
          next_id=next_id+1
          local extra=protect({},false)
          active_pet={id=next_id,template=template,HP=100,附加=extra,
                      属性={名称='宝宝',附加=extra},增加状态=noop,播放动作=noop,
                      动画包更新=noop,更新血条样式=noop,更新显示名称=noop}
          return next_id
         end}
 e.类_BUFF图标类=function(config,obj,zero_arg,visible,data)
  local buff={名字=config.name,data=data}
  buff.已经消失=function() return buff.gone end
  buffs[#buffs+1]=buff
  return buff
 end
 function target:清除状态(name)
  for _,buff in ipairs(self.BUFF组) do if buff.名字==name then buff.gone=true end end
 end
 local poison=load(label,'poison',e,{id='施毒术'})
 local add=load(label,'status',e)
 target.增加状态=function(...) return add(target,...) end
 e.Sys={get=function(group,name)
  if group=='status' then return {不可叠加=true,name=name} end
  if group=='skill' then return {脚本={技能命中=poison}} end
 end,run=function(_,callback,args) return callback(unpack(args)) end}
 env.Sys=e.Sys
 math.round=math_env.round
 local stat=load(label,'stat',e,type)
 assert(debug.setupvalue(stat,2,function(value) return tonumber(value) or 0 end))
 assert(debug.setupvalue(stat,3,2147483647))
 e.__gm_stat_v162=stat
 return {hero=hero,role=role,buffs=buffs,target=target,rank=rank,scene=scene,poison=poison,
         blood=s.__gm_poison_v392,draws=function() return draws end,
         summon=function(name,boost)
          role.技能['超强'..name]=boost and {0} or nil
          scene.宝宝数量=0
          return load(label,'summon',e,{id=name})(rank)
         end,
         damage=function(pet) return load(label,'attack',e,{对象=pet})(0) end,
         defense=load(label,'defense',e),transform=load(label,'transform',e)}
end

local function poison_durations(label,side,expected_draws)
 local f=setup(label,'来世续缘')
 assert(f.blood('blood',f.target,side))
 assert(f.draws()==expected_draws and #f.buffs==2)
 local green,red=f.buffs[1],f.buffs[2]
 assert(green.data.持续时间==20 and red.data.持续时间==(label=='old' and 30 or 20))
 assert(green.data.生命值==-28 and red.data.最大防御==-66 and red.data.最大魔防==-66)
 local timing={dt=19999}
 local g={持续时间=green.data.持续时间*1000,时间计次=0}
 local r={持续时间=red.data.持续时间*1000,时间计次=0}
 local green_tick,red_tick=load(label,'clock',timing,g),load(label,'clock',timing,r)
 green_tick();red_tick()
 assert(not g.已经消失 and not r.已经消失)
 timing.dt=1;green_tick();red_tick()
 assert(g.已经消失 and (r.已经消失==true)==(label=='new'))
 green.gone=true
 assert(not f.blood('blood',f.target,side) and f.draws()==expected_draws)
 red.gone=true
 assert(f.blood('blood',f.target,side) and f.draws()==2*expected_draws)
 if label=='new' then assert(f.buffs[3].data.持续时间==30 and f.buffs[4].data.持续时间==30) end
end
poison_durations('old','hero',2)
poison_durations('new','hero',1)
poison_durations('new','merc',1)
for _,story in ipairs({'来世续缘','前尘忆梦'}) do
 local f=setup('new',story)
 f.poison(0,{1},0,0,'__gm_poison_green_v282')
 f.poison(0,{1},0,0,'__gm_poison_red_v282')
 assert(f.draws()==2 and #f.buffs==2 and f.buffs[1].data.持续时间==20 and f.buffs[2].data.持续时间==30)
end
print('BLOODFLOWER_ONE_ROLL_AND_NORMAL_POISON_PASS')

local cases={{'召唤骷髅',false,1042},{'召唤骷髅',true,1110},
             {'召唤神兽',false,1109},{'召唤神兽',true,1363}}
for _,spec in ipairs(cases) do
 local new=setup('new','来世续缘')
 local pet=assert(new.summon(spec[1],spec[2]))
 assert(pet.template==spec[3] and pet.附加.__gm_summon_elements_v404==30)
 local phys,magic=new.defense(pet,0,0)
 assert(new.damage(pet)==30 and phys>0 and magic>0)
 new.hero.属性=zero({攻风元素=10})
 local p2,m2=new.defense(pet,0,0)
 assert(new.damage(pet)==30 and p2==phys and m2==magic)
 if spec[1]=='召唤神兽' then
  pet.附加.变身=1
  new.transform(pet.id)
  assert(pet.附加.变身==0 and new.damage(pet)==30)
 end
 new.scene.宝宝={}
 local fresh=assert(new.summon(spec[1],spec[2]))
 local p3,m3=new.defense(fresh,0,0)
 assert(fresh.附加.__gm_summon_elements_v404==10 and new.damage(fresh)==10)
 assert(p3<phys and m3<magic and new.damage(pet)==30)
end
for _,spec in ipairs({{'old','来世续缘'},{'new','前尘忆梦'}}) do
 local f=setup(spec[1],spec[2])
 local pet=f.summon('召唤骷髅',false)
 assert(pet.附加.__gm_summon_elements_v404==nil and f.damage(pet)==30)
 f.hero.属性=zero({攻雷元素=0})
 assert(f.damage(pet)==0)
end
local f=setup('new','来世续缘')
f.hero.属性=zero()
local pet=f.summon('召唤骷髅',false)
f.hero.属性=zero({攻火元素=30})
assert(pet.附加.__gm_summon_elements_v404==0 and f.damage(pet)==0)
print('SUMMON_FOUR_VARIANTS_SNAPSHOT_ATTACK_DEFENSE_AND_STORY_PASS')
