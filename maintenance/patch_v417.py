"""Align legacy Laishi consumers with current slots and affix tiers."""

from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path

from ljtool import rc4
from patch_v139 import abc, ad, gcid
from patch_v201 import set_string
from patch_v289 import splice
from patch_v372 import ARCHIVE_CIPHER, bump_versions, module_packet, update_database_tag
from patch_v392 import AFFIX, HERE, edit_source
from patch_v416 import OUTPUT as BASE
from register_gaps_v406 import Flow, captures
from resource_tools import decode


BASE_SHA = 'b3decc5af3703cad050ced45ba205758d5c2b6879a722e175ebe271b6257eb2f'
OLD, NEW = b'1.416', b'1.417'
OUTPUT = HERE / 'game_v417.res'
GROUND_TITLE = '__gm_ground_title_v417'


def checked_splice(module, index, edits, branches=()):
    proto = module.protos[index]
    captured = captures(module)[index]
    old = Flow(proto, captured)
    patched = splice(proto, edits, branches)
    new = Flow(patched, captured)
    before = len(list(old.gaps(old.missing())))
    after = len(list(new.gaps(new.missing())))
    assert after <= before, (index, list(new.gaps(new.missing())))
    module.protos[index] = patched


def index_character_slots(database):
    p = database.protos[182]
    pc = 567
    assert p.bc[572] == abc('TGETS', 10, 10, gcid(p, '主角格子'))
    ux = ad('GGET', 9, gcid(p, 'Ux雌'))
    code = [ux, abc('TGETS', 9, 9, gcid(p, '版本选择')),
            ad('ISNES', 9, gcid(p, '来世续缘')), 0,
            ux, abc('TGETS', 9, 9, gcid(p, '胚子考虑')), abc('CALL', 9, 2, 1),
            abc('TGETS', 9, 9, gcid(p, '主角格子')), ad('MOV', 10, 0),
            ad('ISNEP', 10, 0), 0, ad('TNEW', 10, 0),
            abc('TSETV', 10, 9, 8), 0, p.bc[pc]]
    # Missing controls leave an empty entry at their real slot number.
    checked_splice(database, 182, {pc: code}, [(pc, 3, (pc, 14), 9),
                   (pc, 10, (pc, 12), 11), (pc, 13, 575, 9)])


def cap_generation_rank(database):
    p = database.protos[196]
    pc = 688
    assert p.bc[pc] == ad('KSHORT', 5, 1)
    code = [ad('GGET', 5, gcid(p, AFFIX)), ad('ISF', 0, 5), 0,
            ad('KSTR', 6, gcid(p, 'generation_rank')), ad('MOV', 7, 2),
            abc('CALL', 5, 2, 3), ad('ISEQP', 5, 0), 0, ad('MOV', 2, 5), p.bc[pc]]
    checked_splice(database, 196, {pc: code}, [(pc, 2, (pc, 9), 5),
                   (pc, 7, (pc, 9), 6)])


def align_forge_tiers(database):
    for index, groups, source in (
        (37, (((2087, 2094), 7), ((2567,), 6), ((2711,), 8)), 5),
        (275, (((165, 171, 177, 183), 10),), 1),
        (321, (((835, 841, 847, 853), 8),), 0),
    ):
        p = database.protos[index]
        edits, branches = {}, []
        for points, count in groups:
            temp = count + 1
            item = (abc('TGETS', temp + 2, source, gcid(p, '道具')) if index == 37
                    else ad('MOV', temp + 2, source))
            for pc in points:
                assert p.bc[pc - 1] == abc('TGETS', count, count, gcid(p, '条数'))
                code = [ad('GGET', temp, gcid(p, AFFIX)), ad('ISF', 0, temp), 0,
                        ad('KSTR', temp + 1, gcid(p, 'forge_tier')), item,
                        abc('CALL', temp, 2, 3), ad('ISEQP', temp, 0), 0,
                        ad('MOV', count, temp), p.bc[pc]]
                edits[pc] = code
                branches.extend(((pc, 2, (pc, 9), temp), (pc, 7, (pc, 9), temp + 1)))
        checked_splice(database, index, edits, branches)


def patch_ground_label(ground):
    p = ground.protos[1]
    pc = 478
    assert p.bc[pc] == abc('TGETS', 15, 14, gcid(p, '分类'))
    code = [ad('GGET', 15, gcid(p, GROUND_TITLE)), ad('ISF', 0, 15), 0,
            ad('MOV', 16, 14), ad('KNIL', 10, 13), abc('CALL', 15, 2, 2),
            ad('ISF', 0, 15), 0, ad('MOV', 9, 15), 0, p.bc[pc]]
    checked_splice(ground, 1, {pc: code}, [(pc, 2, (pc, 10), 17),
                   (pc, 7, (pc, 10), 17), (pc, 9, 511, 17)])


def patch_inventory_sale(system):
    p = system.protos[428]
    slot = next(p.nkgc - 1 - i for i, value in enumerate(p.kgc)
                if isinstance(value, bytes) and b'local function quote(it,U)' in value)
    source = edit_source(p.gc(slot),
        "local function quote(it,U)\n if not it or it['禁止出售'] then return end\n",
        """local function quote(it,U)
 if not it or it['禁止出售'] then return end
 if U and U['版本选择']=='来世续缘' then
  local name=it['名称']
  if it['禁止丢弃'] or it['任务关联'] or it['剧情关联'] or
     it['子类']=='饰品' or (type(name)=='string' and name:find('印记',1,true)) then return end
 end
""")
    set_string(p, slot, source)


def edit_runtime(source):
    source = edit_source(source, "  if action=='title_color' then\n",
        "  if action=='generation_rank' then\n"
        "   return math.min(a,7)\n"
        "  elseif action=='title_color' or action=='forge_tier' then\n"
        "   if action=='forge_tier' then b=a.附加 end\n")
    source = edit_source(source, '    return color-4294967296\n',
                         "    if action=='forge_tier' then return math.max(3,count+1) end\n"
                         "    return color-4294967296\n")
    source = edit_source(source, ' S.__gm_affix_v392=affix_action\n',
        f""" S.__gm_affix_v392=affix_action
 G_ROOT.{GROUND_TITLE}=function(item)
  return affix_action('title_color',item,item.附加)
 end
""")
    source = edit_source(source,
        "  if cat=='装备' then\n   if PROTECT_EQUIP_SUBTYPES_V333[it['子类']]",
        "  if cat=='装备' then\n"
        "   if is_laishi() and (it['子类']=='饰品' or"
        " (type(name)=='string' and name:find('印记',1,true))) then return false,'印记保留' end\n"
        "   if PROTECT_EQUIP_SUBTYPES_V333[it['子类']]")
    for stage in ('boot', 'save_ready'):
        source = edit_source(source, f'[{stage}] v=1.396', f'[{stage}] v={NEW.decode()}')
    return edit_source(source, '-- Guimeng v1.416 runtime helper', '-- Guimeng v1.417 runtime helper')


def build(output):
    base = BASE.read_bytes()
    assert sha256(base).hexdigest() == BASE_SHA
    outer, modules = decode(base, (12, 14, 76))
    database, system, ground = (modules[index] for index in (12, 14, 76))
    original = outer.protos[0].gc(12)
    bump_versions(database, system, OLD, NEW)
    index_character_slots(database)
    cap_generation_rank(database)
    align_forge_tiers(database)
    patch_ground_label(ground)
    patch_inventory_sale(system)
    packet = module_packet(database)
    set_string(outer.protos[0], 12, packet)
    set_string(outer.protos[0], 76, module_packet(ground).hex().upper().encode('ascii'))
    offset = update_database_tag(system, outer, base, original, packet, old_version=OLD,
                                 edit_runtime=edit_runtime, edit_core=lambda core: edit_source(
                                     core, "local GAME_PATCH_VER='1.416'", "local GAME_PATCH_VER='1.417'"))
    set_string(outer.protos[0], 14, module_packet(system).hex().upper().encode('ascii'))
    body = outer.rebuild()
    start = len(body) + len(base[-10:]) - offset
    assert body[start:start + len(packet)] == packet
    result = rc4(body, ARCHIVE_CIPHER) + base[-10:]
    output.write_bytes(result)
    print(output, len(result), sha256(result).hexdigest())


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build(parser.parse_args().out)
