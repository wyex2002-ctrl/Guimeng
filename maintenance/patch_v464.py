"""Use the two marked shortcut slots in both Laishi auto-battle modes."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v392 import HERE, edit_source
from patch_v397_test import build
from patch_v463 import OUTPUT as BASE

BASE_SHA = '531db45a9d24ebc93fb297ded295a4cd9e95bc422688adcfd86396bb8eb7bca8'
OLD, NEW = b'1.463', b'1.464'
OUTPUT = HERE / 'game_v464.res'


def edit_runtime(source):
    def edit(old,new):
        nonlocal source
        source=edit_source(source,old,new)

    for marker in ('[boot] v=1.463','[save_ready] v=1.463',"' v=1.463 mode='",
                   '-- Guimeng v1.463 runtime helper'):
        edit(marker,marker.replace('1.463','1.464'))

    plan=(HERE/'autobattle_spell_plan_v464.lua').read_text(encoding='utf-8-sig')
    attack=(HERE/'autobattle_spell_attack_v464.lua').read_text(encoding='utf-8-sig')
    edit(' local function pursued_ranged_enemy(hero,guard,t)\n',
         plan+'\n local function pursued_ranged_enemy(hero,guard,t)\n')
    edit('  if d<=reach then\n   lock.best,lock.progress=nil,t\n',
         '  local spell_reach=select_bot_spell(hero,target,t)\n'
         '  if in_attack_range(pos,at,spell_reach or reach,spell_reach~=nil) or\n'
         '     (spell_reach and ranged_input_busy(hero)) then\n'
         '   lock.best,lock.progress=nil,t\n')
    edit(' local function stop_bot(reason,silent)\n  local active=state.mode~=0\n',
         ' local function stop_bot(reason,silent,keep_spells)\n'
         '  local active=state.mode~=0\n'
         '  local hero=state.hero\n'
         '  if active and not keep_spells and hero and type(hero.__gm_repeat_control_v229)==\'function\' then\n'
         "   hero:__gm_repeat_control_v229('cancel','autobattle_stop')\n"
         '  end\n')
    edit('  state.hero,state.target,state.boss_target,state.guard=nil,nil,nil,nil\n',
         '  state.hero,state.target,state.boss_target,state.guard=nil,nil,nil,nil\n  state.spell_key=nil\n')
    edit('  stop_bot(nil,true)\n  if not is_laishi() or not alive(hero) or blocking_ui_open() then return 0 end\n',
         '  local can_start=is_laishi() and alive(hero) and not blocking_ui_open()\n'
         '  stop_bot(nil,true,can_start and hero==state.hero and map==state.map)\n'
         '  if not can_start then return 0 end\n')
    edit('     melee_distance(pos.x,pos.y,at.x,at.y)<=route.reach) then\n',
         '     in_attack_range(pos,at,route.reach,route.ranged)) then\n')
    edit('  local reach_at_first=target and melee_distance(first.x,first.y,at.x,at.y)<=route.reach\n',
         '  local reach_at_first=target and in_attack_range(first,at,route.reach,route.ranged)\n')
    edit(' local function start_route(hero,point,ctx,reach)\n',
         ' local function start_route(hero,point,ctx,reach,ranged)\n')
    edit('  local follow=reach and state.ranged_lock and state.ranged_lock.target==ctx.goal\n'
         '  if route and hero.自动寻路==route.path and route.goal==ctx.goal and\n',
         '  local follow=reach and (ranged or (state.ranged_lock and state.ranged_lock.target==ctx.goal))\n'
         '  if route and hero.自动寻路==route.path and route.goal==ctx.goal and\n'
         '     route.reach==reach and route.ranged==ranged and\n')
    edit('   if reach and melee_distance(tile.x,tile.y,point.x,point.y)<=reach then break end\n',
         '   if reach and in_attack_range(tile,point,reach,ranged) then break end\n')
    edit('         target=reach and ctx.goal,native_drive=hero.移动_寻路,follow=follow,goal_x=point.x,goal_y=point.y}\n',
         '         target=reach and ctx.goal,native_drive=hero.移动_寻路,ranged=ranged,\n'
         '         follow=follow,goal_x=point.x,goal_y=point.y}\n')
    edit(' local function execute_attack(hero,target,ctx)\n'
         '  return (state.custom_executor or default_attack_executor)(hero,target,ctx)\n end\n',
         attack+'\n local function execute_attack(hero,target,ctx)\n'
         '  if state.custom_executor then return state.custom_executor(hero,target,ctx) end\n'
         '  if ctx.spell_reach then return ranged_attack_executor(hero,target,ctx,ctx.spell_reach,ctx.spell) end\n'
         '  return default_attack_executor(hero,target,ctx)\n end\n')
    edit('  local reach=tonumber(hero.属性.攻击距离) or 1\n'
         '  if active or melee_distance(pos.x,pos.y,goal.x,goal.y)<=reach then\n'
         '   state.pickup_until,state.pickup_x,state.pickup_y=nil,nil,nil\n'
         '  end\n'
         '  if state.failed_goal==target or\n'
         '     (melee_distance(pos.x,pos.y,goal.x,goal.y)>reach and t-state.progress>=STUCK_MS) or\n'
         '     not execute_attack(hero,target,{mode=state.mode,goal=target,portals=portals,guard=guard}) then\n',
         '  local ranged,spell\n'
         '  if not state.custom_executor then ranged,spell=select_bot_spell(hero,target,t) end\n'
         '  local reach=ranged or tonumber(hero.属性.攻击距离) or 1\n'
         '  local within=in_attack_range(pos,goal,reach,ranged~=nil)\n'
         '  if active or within then state.pickup_until,state.pickup_x,state.pickup_y=nil,nil,nil end\n'
         '  if within or (ranged and ranged_input_busy(hero)) then state.progress=t end\n'
         '  if state.failed_goal==target or (not within and t-state.progress>=STUCK_MS) or\n'
         '     not execute_attack(hero,target,{mode=state.mode,goal=target,portals=portals,guard=guard,\n'
         '                                     time=t,spell_reach=ranged,spell=spell}) then\n')
    edit('   if not ready_distance or (ready_distance>reach and\n',
         '   local ranged=target and select_bot_spell(hero,target,t)\n'
         '   if not ready_distance or (not in_attack_range(pos,ready,ranged or reach,ranged~=nil) and\n')
    edit("  '#c('..tostring(COL_AUTO_OFF)..')点击切换\\n'..\n",
         "  '#c('..tostring(COL_AUTO_OFF)..')点击切换\\n长按远程单体键半秒，亮绿框即启用\\n'..\n")
    edit('   if ty+80>sh then ty=math.max(8,mp.y-80) end\n'
         '   tip(AUTO_TIP_TEXT,0,220,tx,ty,true,0,0,0,nil,-1)\n',
         '   if ty+96>sh then ty=math.max(8,mp.y-96) end\n'
         '   tip(AUTO_TIP_TEXT,0,220,tx,ty,true,0,0,0,nil,-1)\n')
    edit("if mode=='cancel' then reason='map_cleanup'\n",
         "if mode=='cancel' then reason=tag or 'map_cleanup'\n")
    edit('   state.count,state.active=count,count>0\n',
         '   state.count,state.active=count,count>0\n   state.keys_held,state.mouse_busy=any,mouse_busy\n')
    edit('   state.elapsed=state.elapsed+delta\n   -- A ranged cast queued during recovery',
         '   local bot=S.__gm_autobattle_v439.get_state()\n'
         '   if bot.mode~=0 and bot.hero==self then state.elapsed=0;return end\n'
         '   state.elapsed=state.elapsed+delta\n   -- A ranged cast queued during recovery')
    return source


def build_patch(output):
    build(output,base_path=BASE,base_sha=BASE_SHA,old=OLD,new=NEW,edit=edit_runtime)


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=OUTPUT)
    build_patch(parser.parse_args().out)
