"""Apply the current Laishi palette in the native tooltip finalizer."""

from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path

from ljtool import rc4
from patch_v139 import abc, ad, gcid
from patch_v201 import set_string
from patch_v289 import splice
from patch_v372 import ARCHIVE_CIPHER, bump_versions, module_packet, update_database_tag
from patch_v392 import AFFIX, HERE, edit_source
from patch_v412 import OUTPUT as BASE
from register_gaps_v406 import Flow, captures
from resource_tools import decode


BASE_SHA = '47cb2822b7f77dab557cfbfd529094a43a02dc912b6bd318d0a6614d6101881a'
OUTPUT = HERE / 'game_v413.res'
OLD, NEW = b'1.412', b'1.413'
FINALIZER = 320


def patch_tooltip(database):
    proto = database.protos[FINALIZER]
    pc = 74
    assert proto.bc[pc] == ad('ISF', 0, 7) and proto.nbc == 449
    code = [ad('GGET', 8, gcid(proto, AFFIX)), ad('ISF', 0, 8), 0,
            ad('KSTR', 9, gcid(proto, 'title_color')), ad('MOV', 10, 1), ad('MOV', 11, 3),
            abc('CALL', 8, 2, 4), ad('ISF', 0, 8), 0, ad('MOV', 7, 8), proto.bc[pc]]
    patched = splice(proto, {pc: code}, [(pc, 2, (pc, 10), 8), (pc, 8, (pc, 10), 8)])
    flow = Flow(patched, captures(database)[FINALIZER])
    assert not list(flow.gaps(flow.missing()))
    database.protos[FINALIZER] = patched


def edit_runtime(source):
    palette = ' local affix_name_colors_v411={0xFF87CEEB,0xFF87CEEB,0xFF4C8DFF,0xFFFFFF00,0xFFE8CC78,0xFFFFAD32}\n'
    begin = " local tier='__gm_affix_tier_v392'\n"
    source = edit_source(source, palette, '')
    source = edit_source(source, begin, begin + palette)
    source = edit_source(source, "  if action=='base' then\n", """  if action=='title_color' then
   local extra=unproxy(b)
   local count=type(extra)=='table' and tonumber(extra.条数) or nil
   local color=affix_name_colors_v411[count]
   local stored=tonumber(a.颜色值)
   -- The saved palette also identifies new equipment when a view omits its marker.
   if color and (extra[tier]==1 or (stored and stored%4294967296==color)) then
    return color-4294967296
   end
  elseif action=='base' then
""")
    source = edit_source(source, "   local modern_color=affix_name_colors_v411[tier]\n"
                         "   local title_col=nil\n"
                         "   local stored_color=tonumber(item.颜色值)\n"
                         "   -- The generator stores the new palette even if a tooltip view omits its marker.\n"
                         "   if modern_color and is_laishi() and (affixes.__gm_affix_tier_v392==1 or\n"
                         "       (stored_color and stored_color%4294967296==modern_color)) then\n"
                         "    title_col=modern_color\n"
                         "   elseif tier==7 then",
                         "   local title_col=S.__gm_affix_v392('title_color',item,affixes)\n"
                         "   if not title_col and tier==7 then")
    source = edit_source(source, "   elseif tier and tier>=3 and tier<=6 then\n",
                         "   elseif not title_col and tier and tier>=3 and tier<=6 then\n")
    return edit_source(source, '-- Guimeng v1.412 runtime helper', '-- Guimeng v1.413 runtime helper')


def build(out):
    base = BASE.read_bytes()
    assert sha256(base).hexdigest() == BASE_SHA
    outer, modules = decode(base, (12, 14))
    database, system = modules[12], modules[14]
    original = outer.protos[0].gc(12)
    bump_versions(database, system, OLD, NEW)
    patch_tooltip(database)
    packet = module_packet(database)
    set_string(outer.protos[0], 12, packet)
    offset = update_database_tag(system, outer, base, original, packet, old_version=OLD,
                                 edit_runtime=edit_runtime, edit_core=lambda core: edit_source(core,
                                     "local GAME_PATCH_VER='1.412'", "local GAME_PATCH_VER='1.413'"))
    set_string(outer.protos[0], 14, module_packet(system).hex().upper().encode('ascii'))
    body = outer.rebuild()
    start = len(body) + len(base[-10:]) - offset
    assert body[start:start + len(packet)] == packet
    data = rc4(body, ARCHIVE_CIPHER) + base[-10:]
    out.write_bytes(data)
    print(out, len(data), sha256(data).hexdigest())


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build(parser.parse_args().out)
