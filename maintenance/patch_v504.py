"""Request a mana potion when a hero or mercenary skill is blocked by mana."""

from ljdis import OPS
from patch_v139 import abc, ad, gcid
from patch_v289 import splice
from patch_v392 import Hooks, edit_source, lua_file, simple_call
from patch_v397_test import build
from patch_v497 import finish
from patch_v503 import HERE, OUTPUT as BASE
from register_gaps_v406 import captures


BASE_SHA = 'efe361510b24ade3b8de1786a6985ce379d7e698a5b45203840f5ee19826dfc4'
OUTPUT = HERE / 'game_v504.res'
MANA = '__gm_potion_mana_v504'


def edit_database(database):
    captured = captures(database)
    sites = {
        308: [(25, 'low', (0, 10, 11, 9, 3), 11), (70, 'used', (0, 9), None),
              (88, 'used', (0, 'compound'), None)],
        46: [(pc, 'hero', args, None) for pc, args in
             [(142, (9, 8)), (201, (9, 8)), (260, (9, 8)), (778, (8, 7)),
              (808, (8, 7)), (838, (8, 7)), (936, (8, 7)), (954, (8, 7))]],
        18045: [(66, 'merc', (13, 12), None)],
        18047: [(45, 'merc', (4, 3, None, 0), None)],
    }
    assert database.protos[308].bc[24] == abc('CALL', 10, 3, 3)
    assert database.protos[18045].bc[66] == ad('ISGT', 13, 12)
    assert database.protos[18047].bc[45] == ad('ISGT', 4, 3)
    for index, entries in sites.items():
        proto = database.protos[index]
        hook = Hooks(proto)
        for pc, action, args, result in entries:
            if index == 46:
                assert OPS[proto.bc[pc - 2] & 255] == 'ISGE'
            simple_call(hook, pc, MANA, action, args, result)
        database.protos[index] = finish(hook.finish(), captured[index])


def edit_hero(module):
    captured = captures(module)
    cast = module.protos[55]
    assert cast.bc[235] == ad('ISGE', 17, 16)
    hook = Hooks(cast)
    simple_call(hook, 237, MANA, 'hero', (16, 17, 15))
    module.protos[55] = finish(hook.finish(), captured[55])

    repeat = module.protos[87]
    assert repeat.bc[385] == ad('MOV', 11, 16) and OPS[repeat.bc[705] & 255] == 'TSETS'
    hook = Hooks(repeat)
    simple_call(hook, 385, MANA, 'hero', (23,))
    simple_call(hook, 705, MANA, 'hero', (19,))
    module.protos[87] = finish(hook.finish(), captured[87])


def export_to_script_sandbox(system):
    proto = system.protos[421]
    assert proto.bc[600] == ad('GGET', 11, gcid(proto, 'pairs'))
    key = gcid(proto, MANA)
    assert key < 256
    system.protos[421] = splice(proto, {
        600: [abc('TGETS', 13, 11, key), abc('TSETS', 13, 12, key), proto.bc[600]],
    })


def edit_runtime(source):
    for marker in ('[boot] v=1.503', '[save_ready] v=1.503', "' v=1.503 mode='",
                   '-- Guimeng v1.503 runtime helper', '[归梦战斗日志] v1.503'):
        source = edit_source(source, marker, marker.replace('1.503', '1.504'))
    helper = lua_file('potion_mana_v504.lua').decode('gbk')
    anchor = "local poison_details=setmetatable({},{__mode='k'})\n"
    source = edit_source(source, anchor, helper + '\n' + anchor)
    source = edit_source(source,
        "local callbacks={'__gm_affix_v392','__gm_element_v392','__gm_poison_v392','__gm_combat_log_v474'}",
        "local callbacks={'__gm_affix_v392','__gm_element_v392','__gm_poison_v392','__gm_combat_log_v474','__gm_potion_mana_v504'}")
    source = edit_source(source, ' local function can_pay_for_spell(attr,skill)\n',
                         ' local function spell_cost(attr,skill)\n')
    source = edit_source(source, '  return (finite(attr.mp) or 0)>=mp and attr.hp>=hp\n', '  return mp,hp\n')
    source = edit_source(source, ' local function select_bot_spell(hero,target,t)\n',
                         ' local function select_bot_spell(hero,target,t,request_mana)\n')
    source = edit_source(source,
                         '  local max_reach,ready_reach,first,first_range,second,second_range\n',
                         '  local max_reach,ready_reach,first,first_range,second,second_range,blocked_cost\n')
    source = edit_source(source,
        "      slot.entry.键值==key and slot.entry.事件==slot.event and can_pay_for_spell(hero.属性,skill) then\n"
        '    max_reach=math.max(max_reach or 0,reach)\n'
        '    if not info.开始CD效果 and info.可触发~=false and\n'
        '       (not slot.bot_retry_until or t>=slot.bot_retry_until) then\n'
        '     ready_reach=math.max(ready_reach or 0,reach)\n'
        '     if in_attack_range(pos,goal,reach,true) then\n'
        '      if key~=state.spell_key then first,first_range=slot,reach\n'
        '      else second,second_range=slot,reach end\n'
        '     end\n'
        '    end\n',
        '''      slot.entry.键值==key and slot.entry.事件==slot.event then
    local attr=hero.属性
    local mp,hp=spell_cost(attr,skill)
    local ready=not info.开始CD效果 and info.可触发~=false and (not slot.bot_retry_until or t>=slot.bot_retry_until)
    if attr.hp>=hp then
     if (finite(attr.mp) or 0)>=mp then
      max_reach=math.max(max_reach or 0,reach)
      if ready then
       ready_reach=math.max(ready_reach or 0,reach)
       if in_attack_range(pos,goal,reach,true) then
        if key~=state.spell_key then first,first_range=slot,reach
        else second,second_range=slot,reach end
       end
      end
     elseif request_mana and ready and mp<=(finite(attr.maxmp) or 0)
         and in_attack_range(pos,goal,reach,true) then
      blocked_cost=math.min(blocked_cost or mp,mp)
     end
    end
''')
    source = edit_source(source, '  if second then return second_range,second end\n  return ready_reach or max_reach\n',
                         '  if second then return second_range,second end\n'
                         "  if blocked_cost then S.__gm_potion_mana_v504('hero',blocked_cost,hero.属性.mp) end\n"
                         '  return ready_reach or max_reach\n')
    source = edit_source(source, 'if not state.custom_executor then ranged,spell=select_bot_spell(hero,target,t) end',
                         'if not state.custom_executor then ranged,spell=select_bot_spell(hero,target,t,true) end')
    return source


if __name__ == '__main__':
    build(OUTPUT, base_path=BASE, base_sha=BASE_SHA, old=b'1.503', new=b'1.504',
          edit=edit_runtime, edit_database=edit_database, edit_system=export_to_script_sandbox,
          edit_native={26: edit_hero})
