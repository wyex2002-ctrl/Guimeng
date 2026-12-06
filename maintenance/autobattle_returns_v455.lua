 local coin_items={
  金币=true,金币_极小=true,金币_小=true,金币_中=true,金币_大=true,金币_极大=true,
 }
 local function reset_returns()
  local previous=state.returns
  if previous or state.mode~=0 then
   state.returns={hero=state.hero or previous.hero,ms=0,gold=0,hero_xp=0,merc_xp=0,gear=0}
  end
 end

 local function advance_returns(t)
  local r=state.returns
  local last=r.last
  if last and t>=last and t-last<=1000 then r.ms=r.ms+t-last end
  r.last=t
 end

 local function active_returns()
  if state.mode~=0 and is_laishi() and state.hero==S.Hero and not S.__gm_loading_save_v299 then
   return state.returns
  end
 end

 -- Called only around the two ordinary combat writes in the database.
 -- Talisman storage/claims have their own native branch and no receipt.
 local xp_scope
 S.__gm_bot_combat_xp_v455=function(role,proxy,value)
  local r=active_returns()
  if not r or state.paused then return false end
  local prior=xp_scope
  xp_scope={returns=r,role=role}
  local ok,err=pcall(function() proxy.经验=value end)
  xp_scope=prior
  if not ok then error(err,0) end
  return true
 end

 S.__gm_bot_receipt_v455=function(event,a,b)
  local r=active_returns()
  if not r then return end
  if event=='sale' then
   r.gold=r.gold+a
   return
  end
  if state.paused then return end
  if event=='xp' then
   local scope=xp_scope
   if not scope or scope.returns~=r or not finite(b) then return end
   if scope.role=='hero' and a==r.hero then
    r.hero_xp=r.hero_xp+b
   elseif scope.role=='merc' then
    local u=get_U()
    local merc=u and u.佣兵对象
    if type(merc)=='table' and merc.id==a.id then r.merc_xp=r.merc_xp+b end
   end
   return
  end
  if event=='coin_after' then
   if type(a)~='number' then return end
   local fx=get_env_val('FXru胃啪')
   local amount=fx and finite(fx.金币)
   if amount and amount>a then r.gold=r.gold+amount-a end
   return
  end
  local item=a.物品
  if type(item)~='table' then return end
  if event=='coin_before' then
   if not coin_items[item.名称] then return end
   local fx=get_env_val('FXru胃啪')
   return fx and finite(fx.金币)
  end
  if event=='pickup' and item.分类=='装备' then
   local extra=item.附加
   if type(extra)=='table' and tonumber(extra.条数)==6 then r.gear=r.gear+1 end
  end
 end

-- HUD rendering
 local RETURNS_H=150
 local BTN_RESET_NAME='挂机重置_v455'

 local function visible_returns()
  local r=state.returns
  if r and r.hero==get_hero() then return r end
 end

 local function group_digits(value)
  local n=math.floor(math.max(0,value)+0.5)
  return (string.format('%.0f',n):reverse():gsub('(%d%d%d)','%1,'):gsub(',$',''):reverse())
 end

 local function install_returns_button(win,font,skin)
  local btn_self={id=BTN_RESET_NAME}
  win:增加控件(10,BTN_RESET_NAME,0,0,0,HUD_W,HUD_H,'',skin,
   '[控件]\n按下效果=0\n按钮类型=1\n像素检测=假\n透明色=0\n',{function()
    return {getself=function() return btn_self end,
            Main=function() if visible_returns() then reset_returns() end end}
   end})
  local ctrl=win.控件组[#win.控件组]
  local obj=ctrl and ctrl.对象
  if type(obj)~='table' then return end
  local draw=obj.显示
  local left,center,right
  if type(G_ROOT.Q__)=='table' and type(G_ROOT.Q__.创建精灵)=='function' then
   left=G_ROOT.Q__.创建精灵(skin,0,0,16,25)
   center=G_ROOT.Q__.创建精灵(skin,8,0,18,25)
   right=G_ROOT.Q__.创建精灵(skin,60,0,20,25)
  end
  local destroy=obj.销毁
  obj.销毁=function()
   if left and left.销毁 then left.销毁() end
   if center and center.销毁 then center.销毁() end
   if right and right.销毁 then right.销毁() end
   if type(destroy)=='function' then destroy() end
  end
  local text=font.解析('重置',0,0)
  local dx=(HUD_W-font.取宽度('重置',0))/2
  local dy=(HUD_H-font.取高度('重置',0))/2
  obj.显示=function(x,y,sx,sy,angle,color,alpha)
   if not state.hud_visible or not visible_returns() then return end
   sx,sy=sx or 1,sy or 1
   if left and center and right then
    if draw then draw(x,y,sx,sy,angle,0,0) end
    local sy_fit=HUD_H*sy/25
    left.显示_高级(x,y,angle or 0,sx,sy_fit)
    center.显示_高级(x+16*sx,y,angle or 0,(HUD_W-36)*sx/18,sy_fit)
    right.显示_高级(x+(HUD_W-20)*sx,y,angle or 0,sx,sy_fit)
   elseif draw then
    draw(x,y,sx,sy,angle,color,alpha)
   end
   font.显示配置(text,x+dx*(sx or 1),y+dy*(sy or 1),-1,-15724528)
  end
  state.btn_reset=ctrl
  ctrl.可视=visible_returns()~=nil

  local layouts={}
  local previous,second,gold,hero,merc,gear
  return function(x,y,sx,sy)
   local r=visible_returns()
   if not r then return end
   local s=math.floor(r.ms/1000)
   if r~=previous or s~=second or r.gold~=gold or r.hero_xp~=hero or
      r.merc_xp~=merc or r.gear~=gear then
    previous,second,gold,hero,merc,gear=r,s,r.gold,r.hero_xp,r.merc_xp,r.gear
    local hourly_gold,hourly_xp='统计中','统计中'
    if s>=60 then
     local factor=3600000/r.ms
     hourly_gold=group_digits(gold*factor)
     hourly_xp=group_digits((hero+merc)*factor/2)
    end
    local lines={'金币 '..group_digits(gold),'主角经验 '..group_digits(hero),
                 '佣兵经验 '..group_digits(merc),'暗金装备 '..group_digits(gear)..' 件',
                 '每小时金币 '..hourly_gold,'每小时经验 '..hourly_xp}
    for i,line in ipairs(lines) do
     layouts[i]={font.解析(line,0,0),font.取宽度(line,0)}
    end
   end
   for i,row in ipairs(layouts) do
    font.显示配置(row[1],math.max(6,x+(HUD_W-4)*sx-row[2]),y+(30+17*i)*sy,-1,-15724528)
   end
  end
 end
