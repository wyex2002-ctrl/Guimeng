 do
 local key='__gm_equipment_locked_v421'
 local pixel

 local function notice(message)
  local U=get_U()
  local display=U and U.托管显示
  local colors=get_env_val('L常量')
  local show=display and display.屏幕提示
  if type(show)=='function' then pcall(show,message,colors and colors.颜色_红,true) end
 end

 local function locked(item,operation)
  if not is_laishi() or type(item)~='table' or item.分类~='装备' then return false end
  local extra=item.附加
  if type(extra)~='table' or extra[key]~=true then return false end
  if operation=='sell' then notice('装备已锁定，无法出售')
  elseif operation=='drop' then notice('装备已锁定，无法丢弃') end
  return true
 end

 local function hovered_equipment(slot,mx,my)
  if not slot.焦点 or not slot.可用 or slot.拿起 or slot.禁止存档 or not is_laishi() or
     S.__gm_loading_save_v299 or not S.__gm_ac_ready_v355 or S.__gm_ac_locked_v355 then return end
  local pos,w,h=slot.坐标,slot.宽度,slot.高度
  if not pos or w<18 or h<18 then return end
  local left,top=pos.x+(slot.偏移X or 0),pos.y+(slot.偏移Y or 0)
  if mx<left or mx>=left+w or my<top or my>=top+h then return end
  local mouse=G_ROOT.Q_鼠标
  local screen=G_ROOT.Ae冻集
  local dialog=G_ROOT.Q_提示框
  if not screen or not screen.屏幕焦点 or (mouse and mouse.被占用) or (dialog and dialog.可视) then return end
  local bag=slot.格子组
  local cells=S.Hero and S.Hero.背包格子
  if not cells or not bag or unproxy(bag)~=unproxy(S.包裹物品组) then return end
  local id=slot.标识
  local cell=bag[id]
  local item=cell and cell.道具
  if not item or item.分类~='装备' then return end
  for _,row in ipairs(cells) do
   if row[1]==id then
    if row[3] then return item,left+w-16,top+1 end
    return
   end
  end
 end

 local function draw(slot,mx,my)
  local item,x,y=hovered_equipment(slot,mx,my)
  if not item then return end
  if not pixel then pixel=G_ROOT.Q__.创建精灵(0,0,0,1,1) end
  local is_locked=locked(item)
  local function rect(dx,dy,w,h) pixel.显示_高级(x+dx,y+dy,0,w,h) end
  pixel.置颜色(-14540254)
  rect(0,0,15,15)
  pixel.置颜色(is_locked and -313497 or -1776412)
  rect(4,2,6,2)
  rect(3,4,2,is_locked and 3 or 2)
  rect(9,4,2,4)
  rect(2,7,11,6)
  pixel.置颜色(-14540254)
  rect(7,9,1,2)
 end

 local function click(slot,mx,my)
  local item,x,y=hovered_equipment(slot,mx,my)
  if not item or mx<x or mx>=x+15 or my<y or my>=y+15 then return false end
  local api=S.__gm_ac_api_v355
  if not api or not api.verify_item(item) then
   notice('装备数据暂不可用，无法切换锁定')
   return true
  end
  local extra=item.附加
  local before,sig=extra[key],extra.__gm_isig
  local next_lock
  if before~=true then next_lock=true end
  local ok,updated=pcall(function()
   extra[key]=next_lock
   return extra[key]==next_lock and api.sign_item(item) and api.verify_item(item)
  end)
  if not ok or not updated then
   local restored=pcall(function()
    local raw=unproxy(extra)
    raw[key],raw.__gm_isig=before,sig
    assert(extra[key]==before and extra.__gm_isig==sig)
   end)
   if not restored then api.trigger_exit(api.transaction_rollback_error,'equipment_lock') end
   notice('装备锁定状态未能更新')
  end
  return true
 end

 S.__gm_equipment_lock_guard_v421=locked
 G_ROOT.__gm_equipment_lock_guard_v421=locked
 G_ROOT.__gm_equipment_lock_draw_v421=draw
 G_ROOT.__gm_equipment_lock_click_v421=click
 end
