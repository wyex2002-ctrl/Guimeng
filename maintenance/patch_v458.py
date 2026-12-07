"""Keep an engaged ranged monster selected while auto-battle can pursue it."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v392 import HERE, edit_source
from patch_v397_test import build
from patch_v457 import OUTPUT as BASE

BASE_SHA = '8350bcd7e70f3271a1b3e134dfe7e0c6b29444cbf05e9eb4412a371cb8c05fbc'
OLD, NEW = b'1.457', b'1.458'
OUTPUT = HERE / 'game_v458.res'


def edit_runtime(source):
    def edit(old, new):
        nonlocal source
        source = edit_source(source, old, new)

    for field in ('boot', 'save_ready'):
        edit(f'[{field}] v={OLD.decode()}', f'[{field}] v={NEW.decode()}')
    edit("' v=1.457 mode='", "' v=1.458 mode='")
    edit('-- Guimeng v1.457 runtime helper', '-- Guimeng v1.458 runtime helper')
    helpers = (HERE/'autobattle_ranged_lock_v458.lua').read_text(encoding='utf-8-sig')
    edit(' local function collect(hero,t)\n', helpers + '\n local function collect(hero,t,locked)\n')
    edit('  local count,birthing=0,nil\n', '  local count,birthing,retained=0,nil,nil\n')
    edit('      enemies[#enemies+1]=obj\n',
         '      enemies[#enemies+1]=obj\n      if obj==locked then retained=obj end\n')
    edit('  return enemies,bosses,spawns,portals,count,birthing\n',
         '  return enemies,bosses,spawns,portals,count,birthing,retained\n')
    edit('  state.hero,state.target,state.boss_target,state.guard=nil,nil,nil,nil\n',
         '  state.hero,state.target,state.boss_target,state.guard=nil,nil,nil,nil\n  state.ranged_lock=nil\n')
    edit('  state.target,state.roam,state.pickup_until=nil,nil,nil\n',
         '  state.target,state.roam,state.pickup_until=nil,nil,nil\n  state.ranged_lock=nil\n')
    edit('  local first,second=path[1],path[2]\n',
         '  if route.follow and (at.x~=route.goal_x or at.y~=route.goal_y) then\n'
         '   clear_route(hero,false)\n   return true\n  end\n'
         '  local first,second=path[1],path[2]\n')
    edit('  if route and hero.自动寻路==route.path and route.goal==ctx.goal then\n',
         '  local follow=reach and state.ranged_lock and state.ranged_lock.target==ctx.goal\n'
         '  if route and hero.自动寻路==route.path and route.goal==ctx.goal and\n'
         '     (not follow or (route.goal_x==point.x and route.goal_y==point.y)) then\n')
    edit('  clear_route(hero,true)\n  if hero.抵达目标点==false then return true end\n  local origin=hero.地图格子\n',
         '  clear_route(hero,not follow)\n  if hero.抵达目标点==false then return true end\n  local origin=hero.地图格子\n')
    edit('         target=reach and ctx.goal,native_drive=hero.移动_寻路}\n',
         '         target=reach and ctx.goal,native_drive=hero.移动_寻路,follow=follow,goal_x=point.x,goal_y=point.y}\n')
    edit("    hero:开始物理攻击动作(nil,true)\n",
         "    hero:开始物理攻击动作(nil,true)\n"
         "    if not state.ranged_lock and is_ranged_enemy(target) then\n"
         "     state.ranged_lock={target=target}\n"
         "    end\n")
    edit('  if target~=state.target then\n   clear_attack(hero)\n',
         '  if target~=state.target then\n   state.ranged_lock=nil\n   clear_attack(hero)\n')
    edit('   state.target,state.failed_goal=nil,nil\n   clear_attack(hero)\n',
         '   state.target,state.failed_goal,state.ranged_lock=nil,nil,nil\n   clear_attack(hero)\n')
    edit('   if state.returns then state.returns.last=nil end\n   clear_attack(hero)\n',
         '   if state.returns then state.returns.last=nil end\n   state.ranged_lock=nil\n   clear_attack(hero)\n')
    edit('  local enemies,bosses,spawns,portals,count,birthing=collect(hero,t)\n',
         '  local follow=pursued_ranged_enemy(hero,guard,t)\n'
         '  local enemies,bosses,spawns,portals,count,birthing,locked=collect(hero,t,follow)\n'
         '  if not locked or near_portal(locked.地图格子,portals,1) then\n'
         '   locked,state.ranged_lock=nil,nil\n'
         '  end\n')
    edit('  local boss=mode==2 and nearest(bosses,pos,portals,guard,guard and GUARD_LIMIT,state.target)\n',
         '  local boss=mode==2 and ((locked and is_boss(locked) and locked) or\n'
         '                          nearest(bosses,pos,portals,guard,guard and GUARD_LIMIT,state.target))\n')
    edit('  local target=nearest(enemies,pos,portals,guard or pos,guard and GUARD_CLEAR or VIEW_RADIUS,\n',
         "  if locked then\n"
         "   state.status=label..(guard and '守点清怪' or '战斗中')\n"
         "   fight(hero,locked,portals,guard,t,true)\n"
         "   return true\n"
         "  end\n"
         "  local target=nearest(enemies,pos,portals,guard or pos,guard and GUARD_CLEAR or VIEW_RADIUS,\n")
    return source


def build_patch(output):
    build(output, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW, edit=edit_runtime)


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=OUTPUT)
    build_patch(parser.parse_args().out)
