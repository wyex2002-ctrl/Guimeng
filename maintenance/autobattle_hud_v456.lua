  local layouts={}
  local previous,bucket,gold,hero,merc,gear
  return function(x,y,sx,sy)
   local r=visible_returns()
   if not r then return end
   local changed=r~=previous
   if changed or r.gold~=gold or r.hero_xp~=hero or r.merc_xp~=merc or r.gear~=gear then
    gold,hero,merc,gear=r.gold,r.hero_xp,r.merc_xp,r.gear
    layouts[1]=font.解析('金币 '..group_digits(gold),0,0)
    layouts[2]=font.解析('主角经验 '..group_digits(hero),0,0)
    layouts[3]=font.解析('佣兵经验 '..group_digits(merc),0,0)
    layouts[4]=font.解析('暗金装备 '..group_digits(gear)..' 件',0,0)
   end
   local step=math.floor(r.ms/10000)
   if changed or step~=bucket then
    previous,bucket=r,step
    local hourly_gold,hourly_xp='统计中','统计中'
    if step>=6 then
     local factor=3600000/r.ms
     hourly_gold=group_digits(gold*factor)
     hourly_xp=group_digits((hero+merc)*factor/2)
    end
    layouts[5]=font.解析('每小时金币 '..hourly_gold,0,0)
    layouts[6]=font.解析('每小时经验 '..hourly_xp,0,0)
   end
   local left=math.max(6,x+(HUD_W-RETURNS_W+RETURNS_INSET)*sx)
   for i,row in ipairs(layouts) do
    font.显示配置(row,left,y+(30+17*i)*sy,-1,-15724528)
   end
