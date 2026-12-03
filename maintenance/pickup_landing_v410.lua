 local pickup_due=setmetatable({},{__mode='k'})

 local function wake_pickup_at(t)
  if t and (not auto_state.wake or t<auto_state.wake) then auto_state.wake=t end
 end

 G_ROOT.__gm_ground_landed_v410=function(o)
  o.__gm_landing_seen_v410=true
  if not is_laishi() then return end
  local t=now_ms()
  if not t then return end
  local due=t+PICKUP_DELAY_MS
  pickup_due[o]=due
  local map=G_ROOT.Q_地图
  local control=S.控制对象 or S.Hero
  local at,cell=control and control.地图格子,o.格子
  if map and map.__gm_range_state==auto_state.scan_map and at and cell and
     type(at.x)=='number' and type(at.y)=='number' and
     type(cell.x)=='number' and type(cell.y)=='number' and
     math.abs(at.x-cell.x)<=PICKUP_RADIUS and math.abs(at.y-cell.y)<=PICKUP_RADIUS then
   wake_pickup_at(due)
  end
 end

 local function pickup_ready(o,t)
  local due=pickup_due[o]
  if not due then
   -- A previously settled object can already be present when the scanner starts.
   if not o.落地 and o.弹出效果~=false then return false end
   due=t+PICKUP_DELAY_MS
   pickup_due[o]=due
  elseif due-t>PICKUP_DELAY_MS+1 then
   -- Rebase if the engine clock was reset while this ground object survived.
   due=t+PICKUP_DELAY_MS
   pickup_due[o]=due
  end
  if due<=t then return true end
  wake_pickup_at(due)
  return false
 end
