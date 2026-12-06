"""Add save-backed equipment locks to the Laishi item backpack."""

from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path

from ljtool import rc4
from patch_v139 import abc, ad, gcid
from patch_v201 import set_string
from patch_v372 import ARCHIVE_CIPHER, bump_versions, module_packet, update_database_tag
from patch_v392 import HERE, edit_source
from patch_v417 import checked_splice
from patch_v420 import OUTPUT as BASE
from resource_tools import decode


BASE_SHA = '43f9806b5115a2ddafec1e2480f6028e686911621b3a9257f72beae2f8e6a862'
OLD, NEW = b'1.420', b'1.421'
OUTPUT = HERE / 'game_v421.res'
GUARD = '__gm_equipment_lock_guard_v421'


def edit_item_controls(module):
    p = module.protos[2]
    pc = 59
    assert p.bc[pc] == ad('MOV', 4, 0) and p.bc[65] == ad('RET0', 0, 1)
    code = [ad('GGET', 3, gcid(p, '__gm_equipment_lock_click_v421')), ad('ISF', 0, 3), 0,
            ad('MOV', 4, 0), ad('MOV', 5, 1), ad('MOV', 6, 2), abc('CALL', 3, 2, 4),
            ad('IST', 0, 3), 0, p.bc[pc]]
    checked_splice(module, 2, {pc: code}, ((pc, 2, (pc, 9), 3), (pc, 8, 65, 3)))

    p = module.protos[27]
    pc = 551
    assert p.bc[pc] == ad('RET0', 0, 1)
    code = [ad('GGET', 5, gcid(p, '__gm_equipment_lock_draw_v421')), ad('ISF', 0, 5), 0,
            ad('MOV', 6, 0), ad('MOV', 7, 1), ad('MOV', 8, 2), abc('CALL', 5, 1, 4), p.bc[pc]]
    checked_splice(module, 27, {pc: code}, ((pc, 2, (pc, 7), 5),))


def edit_database(module):
    p = module.protos[37]
    edits, branches = {}, []
    for pc, handled in ((248, 271), (1444, 1455)):
        assert p.bc[pc] == abc('TGETS', 6, 5, gcid(p, '道具'))
        assert p.bc[handled] == ad('KPRI', 6, 2)
        edits[pc] = [ad('GGET', 6, gcid(p, GUARD)), ad('ISF', 0, 6), 0,
                     abc('TGETS', 7, 5, gcid(p, '道具')), ad('KSTR', 8, gcid(p, 'sell')),
                     abc('CALL', 6, 2, 3), ad('IST', 0, 6), 0, p.bc[pc]]
        branches.extend(((pc, 2, (pc, 8), 6), (pc, 7, handled, 6)))
    checked_splice(module, 37, edits, branches)


def edit_system(module):
    p = module.protos[428]
    manual = edit_source(p.gc(230), "  local name=it['名称']\n  if it['禁止丢弃']",
        "  if (type(it['附加'])=='table' and it['附加'].__gm_equipment_locked_v421==true) then return end\n"
        "  local name=it['名称']\n  if it['禁止丢弃']")
    # The public slot proxy exposes 重置道具, but reading its internal 格子组
    # is a fatal client error. The confirmation already has the live item.
    manual = edit_source(manual, '      end,box)\n', '      end,it)\n')
    set_string(p, 230, manual)

    p = module.protos[421]
    pc = 592
    assert p.bc[pc - 1] == abc('TSETS', 13, 12, gcid(p, '__gm_poison_v392'))
    key = gcid(p, GUARD)
    assert key < 256
    checked_splice(module, 421, {pc: [abc('TGETS', 13, 11, key), abc('TSETS', 13, 12, key), p.bc[pc]]})

    p = module.protos[451]
    pc = 106
    assert p.bc[pc] == abc('TGETS', 2, 0, gcid(p, '禁止丢弃'))
    code = [ad('GGET', 2, gcid(p, GUARD)), ad('ISF', 0, 2), 0, ad('MOV', 3, 0),
            ad('KSTR', 4, gcid(p, 'drop')), abc('CALL', 2, 2, 3), ad('IST', 0, 2), 0, p.bc[pc]]
    assert p.bc[241] == ad('UGET', 0, 0)
    checked_splice(module, 451, {pc: code}, ((pc, 2, (pc, 8), 2), (pc, 7, 241, 2)))


def edit_runtime(source):
    new = (HERE / 'equipment_lock_v421.lua').read_text(encoding='utf-8')
    anchor = ' -- Both sale buttons and ground sales settle through the original wallet.\n'
    source = edit_source(source, anchor, new + '\n' + anchor)
    source = edit_source(source, ' local function settle_sale(U,credit,pay,remove,control)\n',
                         ' local function settle_sale(U,credit,pay,remove,item)\n')
    source = edit_source(source,
        "  if control and not S.__gm_verify_transfer_v363(control,'sale') then return false end\n",
        """  if item then
   if S.__gm_equipment_lock_guard_v421(item) then return false end
   local extra=item.附加
   if type(extra)=='table' and (extra.__gm_isig~=nil or extra.__gm_uid~=nil) then
    local api=S.__gm_ac_api_v355
    local valid,reason=api.verify_item(item)
    if not valid then return api.trigger_exit(reason,'one_click_sale') end
   end
  end
""")
    source = edit_source(source,
        "    local item=type(control)=='table' and control.道具\n    local price=type(item)=='table' and finite(item.价格)\n",
        "    local item=type(control)=='table' and control.道具\n"
        "    if S.__gm_equipment_lock_guard_v421(item,'sell') then return false end\n"
        "    local price=type(item)=='table' and finite(item.价格)\n")
    for tag in ('boot', 'save_ready'):
        source = edit_source(source, f'[{tag}] v=1.420', f'[{tag}] v=1.421')
    return edit_source(source, '-- Guimeng v1.420 runtime helper', '-- Guimeng v1.421 runtime helper')


def edit_core(core):
    core = edit_source(core, "local GAME_PATCH_VER='1.420'", "local GAME_PATCH_VER='1.421'")
    return edit_source(core, "    uid=ex['__gm_uid'],\n",
                       "    uid=ex['__gm_uid'],\n    baglock=ex['__gm_equipment_locked_v421'],\n")


def build(output):
    base = BASE.read_bytes()
    assert sha256(base).hexdigest() == BASE_SHA
    outer, modules = decode(base, (12, 14, 34))
    db, system, controls = (modules[mid] for mid in (12, 14, 34))
    original = outer.protos[0].gc(12)
    bump_versions(db, system, OLD, NEW)
    edit_database(db)
    edit_system(system)
    edit_item_controls(controls)
    packet = module_packet(db)
    set_string(outer.protos[0], 12, packet)
    set_string(outer.protos[0], 34, module_packet(controls).hex().upper().encode('ascii'))
    offset = update_database_tag(system, outer, base, original, packet, old_version=OLD,
                                 edit_runtime=edit_runtime, edit_core=edit_core)
    set_string(outer.protos[0], 14, module_packet(system).hex().upper().encode('ascii'))
    body = outer.rebuild()
    start = len(body) + len(base[-10:]) - offset
    assert body[start:start + len(packet)] == packet
    data = rc4(body, ARCHIVE_CIPHER) + base[-10:]
    output.write_bytes(data)
    print(output, len(data), sha256(data).hexdigest())


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build(parser.parse_args().out)
