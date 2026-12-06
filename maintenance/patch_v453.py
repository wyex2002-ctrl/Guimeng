"""Add orange pickup and share the live mode with native movement scripts."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v139 import abc, ad, gcid
from patch_v289 import splice
from patch_v363 import small_key
from patch_v392 import HERE, edit_source
from patch_v397_test import build
from patch_v452 import HERO_MOVE, OUTPUT as BASE


BASE_SHA = '766c383a8be4ffc6ca32fe7acdec7eea9cf7f54c35565814945bf9d7bc82477d'
OLD, NEW = b'1.452', b'1.453'
OUTPUT = HERE / 'game_v453.res'
ACTIVE = '__gm_auto_pickup_on_v299'
YELLOW_TIP = "  '#c('..tostring(FOUR_AFFIX_YELLOW)..')【拾取】出售白装、1～4 词条装备、普通技能书和普通怪物材料，保留重要稀有物品'"
ORANGE_TIP = YELLOW_TIP.replace('FOUR_AFFIX_YELLOW', 'FIVE_AFFIX_ORANGE').replace('1～4', '1～5')


def edit_database(database):
    p = database.protos[HERO_MOVE]
    assert p.bc[28] == ad('GGET', 4, gcid(p, ACTIVE)) and p.bc[29] == ad('IST', 0, 4)
    assert p.gc(8) == 'Gly独'.encode('gbk') and p.bc[31] == ad('GGET', 4, 8)
    assert p.gc(10) == b'FXru\xce\xb8\xc5\xbe' and p.bc[36] == ad('GGET', 4, 10)
    # Database callbacks have their own globals. Read the live value from the
    # same system table that owns the pickup button.
    database.protos[HERO_MOVE] = splice(p, {
        28: [ad('GGET', 4, gcid(p, 'Sys')), abc('TGETS', 4, 4, small_key(p, 'get')),
             ad('KSTR', 5, gcid(p, ACTIVE)), abc('CALL', 4, 2, 2)],
        30: [0],
    }, ((30, 0, 36, 4),))


def edit_system(system):
    p = system.protos[460]
    key = small_key(p, ACTIVE)
    system.protos[460] = splice(p, {0: [
        ad('ISNES', 0, key), 0, ad('UGET', 3, 0), abc('TGETS', 3, 3, key), ad('RET1', 3, 2),
        p.bc[0],
    ]}, ((0, 1, (0, 5), 3),))


def edit_runtime(source):
    def change(old, new):
        nonlocal source
        source = edit_source(source, old, new)

    change(' local FOUR_AFFIX_YELLOW=-256 -- 0xFFFFFF00\n',
           ' local FOUR_AFFIX_YELLOW=-256 -- 0xFFFFFF00\n'
           ' local FIVE_AFFIX_ORANGE=0xFFFFAD32-4294967296\n')
    change('0xFFE8CC78,0xFFFFAD32}', '0xFFE8CC78,FIVE_AFFIX_ORANGE+4294967296}')
    change(' local TIP_TEXT=\n', ' local SELL_AFFIX_LIMIT={[2]=3,[4]=4,[5]=5}\n local TIP_TEXT=\n')
    change(YELLOW_TIP, YELLOW_TIP[:-1] + "\\n'..\n" + ORANGE_TIP)
    change(' G_ROOT.__gm_auto_pickup_on_v299=false\n',
           ' G_ROOT.__gm_auto_pickup_on_v299=false\n S.__gm_auto_pickup_on_v299=false\n')
    change('if m==1 or m==2 or m==3 or m==4 then return m end',
           'if m==1 or m==3 or SELL_AFFIX_LIMIT[m] then return m end')
    change('if m~=1 and m~=2 and m~=3 and m~=4 then m=0 end',
           'if m~=1 and m~=3 and not SELL_AFFIX_LIMIT[m] then m=0 end')
    change('  G_ROOT.__gm_auto_pickup_on_v299=(m>0)\n',
           '  S.__gm_auto_pickup_on_v299=m>0\n'
           '  G_ROOT.__gm_auto_pickup_on_v299=S.__gm_auto_pickup_on_v299\n')
    change('     col=FOUR_AFFIX_YELLOW\n    elseif m==3 then',
           '     col=FOUR_AFFIX_YELLOW\n    elseif m==5 then\n'
           "     msg='自动拾取已开启（橙色档，出售至5词条）'\n"
           '     col=FIVE_AFFIX_ORANGE\n    elseif m==3 then')
    change('local next_mode={[0]=3,[3]=1,[1]=2,[2]=4,[4]=0}',
           'local next_mode={[0]=3,[3]=1,[1]=2,[2]=4,[4]=5,[5]=0}')
    change('    shade,dot_col,text_col=FOUR_AFFIX_YELLOW,FOUR_AFFIX_YELLOW,FOUR_AFFIX_YELLOW\n   elseif mode==3 then',
           '    shade,dot_col,text_col=FOUR_AFFIX_YELLOW,FOUR_AFFIX_YELLOW,FOUR_AFFIX_YELLOW\n'
           '   elseif mode==5 then\n'
           '    shade,dot_col,text_col=FIVE_AFFIX_ORANGE,FIVE_AFFIX_ORANGE,FIVE_AFFIX_ORANGE\n'
           '   elseif mode==3 then')
    change('(mode==4 and 4 or 3)', '(SELL_AFFIX_LIMIT[mode] or 3)')
    change('if mode~=1 and mode~=2 and mode~=4 then return false end',
           'if mode~=1 and not SELL_AFFIX_LIMIT[mode] then return false end')
    change('local bulk_mode=(is_auto==true and (auto_mode==2 or auto_mode==4))',
           'local bulk_mode=is_auto==true and SELL_AFFIX_LIMIT[auto_mode]~=nil')
    change("""  if manual then
   run_range_pickup(ARG_U,ARG_G,false,0)
   return
  end
  local mode=get_auto_mode()
""", """  local mode=get_auto_mode()
  if manual then
   local bot=S.__gm_autobattle_v439
   local state=bot and bot.get_state()
   if mode==0 or not state or state.mode==0 or state.paused then
    run_range_pickup(ARG_U,ARG_G,false,0)
    return
   end
  end
""")
    change("""  if written>=24 or get_auto_mode()~=4 or type(item)~='table' or item.分类~='装备' then return end
  local extra=item.附加
  local count=type(extra)=='table' and tonumber(extra.条数)
  local color=tonumber(item.颜色值)
  if not ((count and count>=1 and count<=4) or
          (color and (color%4294967296==0xFF87CEEB or color%4294967296==0xFF4C8DFF))) then return end
""", """  local mode=get_auto_mode()
  if written>=24 or (mode~=4 and mode~=5) or type(item)~='table' then return end
  local extra=item.附加
  local count=type(extra)=='table' and tonumber(extra.条数)
  local color=tonumber(item.颜色值)
  local low_affix=(count and count>=1 and count<=SELL_AFFIX_LIMIT[mode]) or
          (color and (color%4294967296==0xFF87CEEB or color%4294967296==0xFF4C8DFF))
  if not (ORDINARY_MOB_MATERIALS[item.名称] or (item.分类=='装备' and low_affix)) then return end
""")
    change("   ' v=1.452 mode=yellow source=',auto_state.trace_source or 'native_or_grant',",
           "   ' v=1.453 mode=',mode==5 and 'orange' or 'yellow',"
           " ' source=',auto_state.trace_source or 'native_or_grant',")
    for marker in ('boot', 'save_ready'):
        change(f'[{marker}] v={OLD.decode()}', f'[{marker}] v={NEW.decode()}')
    return edit_source(source, '-- Guimeng v1.452 runtime helper', '-- Guimeng v1.453 runtime helper')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build(parser.parse_args().out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW,
          edit=edit_runtime, edit_database=edit_database, edit_system=edit_system)
