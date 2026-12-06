"""Show the hero's real XP after the engine applies the award and its cap."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v139 import abc, ad, gcid
from patch_v289 import splice
from patch_v363 import small_key
from patch_v392 import HERE, edit_source
from patch_v397_test import build
from patch_v455 import append_receipt
from patch_v456 import OUTPUT as BASE

BASE_SHA = '88cf104dc4d98567a1b66c9807eefb7a4c6eb189d2ef40bbd4a7522b8177e5f9'
OLD, NEW = b'1.456', b'1.457'
OUTPUT = HERE / 'game_v457.res'


def edit_database(database):
    # The native receipt replaces this pre-credit Laishi message. The original
    # growth gate, reserved-experience path and return values stay in place.
    p = database.protos[6492]
    assert p.bc[129] == ad('GGET', 4, gcid(p, 'Ux雌'))
    assert p.bc[130] == abc('TGETS', 4, 4, small_key(p, '主角经验倍率'))
    assert p.bc[164] == ad('GGET', 2, gcid(p, '物品格子18'))
    database.protos[6492] = splice(p, {129: [0]}, [(129, 0, 164, 4)])

    # This old setting also scales both numbers in the experience bar without
    # changing the character's actual EXP. Let Laishi use the normal bar.
    p = database.protos[20]
    assert p.bc[616] == ad('GGET', 1, gcid(p, 'Ux雌'))
    assert p.bc[617] == abc('TGETS', 1, 1, small_key(p, '主角经验倍率'))
    assert p.bc[635] == p.bc[616]
    database.protos[20] = splice(p, {616: [
        p.bc[616], ad('KSTR', 2, gcid(p, '版本选择')), abc('TGETV', 1, 1, 2),
        ad('ISEQS', 1, gcid(p, '来世续缘')), 0, p.bc[616],
    ]}, [(616, 4, 635, 1)])


def edit_hero(module):
    p = module.protos[59]
    assert p.bc[76] == abc('SUBVV', 7, 6, 7)
    assert p.bc[77] == abc('TSETS', 6, 5, small_key(p, '经验值'))
    assert p.bc[121] == ad('RET0', 0, 1)
    notice, jumps = append_receipt(p, 121, 5, 'hero_notice', (0, 1), [])
    # R1 is the award after the original callback. Add the signed amount
    # discarded by the final level cap. Level-up costs are still earned XP.
    module.protos[59] = splice(p, {
        77: [abc('ADDVV', 1, 1, 7), p.bc[77]],
        121: notice + [p.bc[121]],
    }, jumps)


def edit_runtime(source):
    def edit(old, new):
        nonlocal source
        source = edit_source(source, old, new)
    for marker in ('boot', 'save_ready'):
        edit(f'[{marker}] v={OLD.decode()}', f'[{marker}] v={NEW.decode()}')
    edit("' v=1.456 mode='", "' v=1.457 mode='")
    edit('-- Guimeng v1.456 runtime helper', '-- Guimeng v1.457 runtime helper')
    anchor = ' S.__gm_bot_receipt_v455=function(event,a,b)\n'
    edit(anchor, anchor +
         "  if event=='hero_notice' then\n"
         "   if a~=S.Hero or not is_laishi() or S.__gm_loading_save_v299\n"
         "      or not finite(b) or b<=0 then return end\n"
         "   local u=get_U()\n"
         "   local display=u and u.托管显示\n"
         "   local format=get_env_val('格式化数值')\n"
         "   local color=G_ROOT.L常量\n"
         "   if type(display)=='table' and type(display.屏幕提示)=='function' then\n"
         "    local ok,value=pcall(format,b)\n"
         "    value=ok and type(value)=='string' and value or tostring(b)\n"
         "    pcall(display.屏幕提示,'获得经验值 '..value,color and color.颜色_绿 or -1,0)\n"
         "   end\n"
         "   return\n"
         "  end\n")
    return source


def build_patch(output):
    build(output, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW, edit=edit_runtime,
          edit_database=edit_database, edit_native={26:edit_hero})


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=OUTPUT)
    build_patch(parser.parse_args().out)
