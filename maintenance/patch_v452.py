"""Use the active pickup policy on movement and wait for nearby respawns."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v139 import abc, ad, gcid
from patch_v289 import splice
from patch_v392 import HERE, edit_source
from patch_v397_test import build
from patch_v451 import OUTPUT as BASE


BASE_SHA = '2cf947dd446324e227815e75627b8edbcb7a3a34c837270ce7f420aaef5dfff1'
OLD, NEW = b'1.451', b'1.452'
OUTPUT = HERE / 'game_v452.res'
HERO_MOVE = 6491


def edit_database(database):
    proto = database.protos[HERO_MOVE]
    assert proto.params == 4 and proto.first == 152759
    assert proto.gc(8) == 'Gly独'.encode('gbk')
    assert proto.gc(9) == '拾取掉落物'.encode('gbk')
    assert proto.bc[28:33] == [
        ad('GGET', 4, 8), abc('TGETS', 4, 4, 9), ad('MOV', 5, 0),
        ad('MOV', 6, 1), abc('CALL', 4, 1, 3),
    ]
    active = gcid(proto, '__gm_auto_pickup_on_v299')
    # This arm is already specific to Laishi. Skip only the pickup call so
    # the original movement, dialogue and mount handling still execute.
    database.protos[HERO_MOVE] = splice(proto, {
        28: [ad('GGET', 4, active), ad('IST', 0, 4), 0, proto.bc[28]],
    }, ((28, 2, 33, 4),))


def edit_runtime(source):
    def change(old, new):
        nonlocal source
        source = edit_source(source, old, new)

    change(' local BOSS_HANDOFF_MS=5000\n',
           ' local BOSS_HANDOFF_MS=5000\n local NEAR_SPAWN_RADIUS=3\n local NEAR_SPAWN_WAIT_MS=1200\n')
    measure = """ local function melee_distance(x,y,a,b)
  local measure=G_ROOT.取两格子间距离
  return type(measure)=='function' and measure(x,y,a,b) or distance(x,y,a,b)
 end

"""
    change(measure, '')
    change(' local function collect(hero,t)\n', measure + ' local function collect(hero,t)\n')
    change('  local count=0\n  for _,obj in pairs(S.屏幕事件组 or {}) do\n',
        '  local count,birthing=0,nil\n'
        '  local pos,reach=hero.地图格子,tonumber(hero.属性.攻击距离) or 1\n'
        '  for _,obj in pairs(S.屏幕事件组 or {}) do\n')
    change("""     if blocked and t>=blocked then state.blacklist[obj]=nil;blocked=nil end
     if not blocked and attackable(obj) then
      enemies[#enemies+1]=obj
      if is_boss(obj) then bosses[#bosses+1]=obj end
     end
""", """     local at=obj.地图格子
     if blocked and (t>=blocked or obj.出生中 or (valid_position(at) and
        melee_distance(pos.x,pos.y,at.x,at.y)<=reach)) then
      state.blacklist[obj],blocked=nil,nil
     end
     if not blocked and attackable(obj) then
      enemies[#enemies+1]=obj
      if is_boss(obj) then bosses[#bosses+1]=obj end
     elseif obj.出生中 and alive(obj) and not (obj.del__ or obj.已经消失) and valid_position(at) and
            distance(pos.x,pos.y,at.x,at.y)<=NEAR_SPAWN_RADIUS then
      birthing=birthing or {}
      birthing[#birthing+1]=obj
     end
""")
    change('  return enemies,bosses,spawns,portals,count\n',
           '  return enemies,bosses,spawns,portals,count,birthing\n')
    change('  state.pickup_x,state.pickup_y,state.last_tick=nil,nil,nil\n',
        '  state.pickup_x,state.pickup_y,state.last_tick=nil,nil,nil\n'
        '  state.near_spawn,state.near_spawn_deadline=nil,nil\n')
    change('  local enemies,bosses,spawns,portals,count=collect(hero,t)\n',
           '  local enemies,bosses,spawns,portals,count,birthing=collect(hero,t)\n')
    change("""  local within_guard=not guard or distance(pos.x,pos.y,guard.x,guard.y)<=GUARD_LIMIT
  if target and within_guard then
""", """  local within_guard=not guard or distance(pos.x,pos.y,guard.x,guard.y)<=GUARD_LIMIT
  local close_spawn=birthing and within_guard and nearest(birthing,pos,portals,guard,guard and GUARD_CLEAR)
  if close_spawn~=state.near_spawn then
   state.near_spawn=close_spawn
   state.near_spawn_deadline=close_spawn and t+NEAR_SPAWN_WAIT_MS or nil
  end
  if close_spawn and t<state.near_spawn_deadline then
   local ready=target and target.地图格子
   local at=close_spawn.地图格子
   local reach=tonumber(hero.属性.攻击距离) or 1
   local ready_distance=ready and melee_distance(pos.x,pos.y,ready.x,ready.y)
   if not ready_distance or (ready_distance>reach and
      melee_distance(pos.x,pos.y,at.x,at.y)<ready_distance) then
    clear_attack(hero)
    clear_route(hero,true)
    state.target,state.progress=nil,t
    state.status=label..'等待附近怪物刷新'
    return true
   end
  end
  if target and within_guard then
""")
    for marker in ('boot', 'save_ready'):
        change(f'[{marker}] v={OLD.decode()}', f'[{marker}] v={NEW.decode()}')
    change("' v=1.451 mode=yellow source='", "' v=1.452 mode=yellow source='")
    return edit_source(source, '-- Guimeng v1.451 runtime helper', '-- Guimeng v1.452 runtime helper')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build(parser.parse_args().out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW,
          edit=edit_runtime, edit_database=edit_database)
