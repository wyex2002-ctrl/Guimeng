"""Keep Laishi equipment tooltip colors aligned with the generated affix tier."""

from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path

from ljtool import rc4
from patch_v201 import set_string
from patch_v372 import ARCHIVE_CIPHER, bump_versions, module_packet, update_database_tag
from patch_v392 import HERE, edit_source
from patch_v410 import OUTPUT as BASE
from resource_tools import decode


BASE_SHA = '95aa149cc57f1a613b7c13ea47efaac866dee02e0abbd3b3461f2242275f0491'
OUTPUT = HERE / 'game_v411.res'
OLD, NEW = b'1.410', b'1.411'


def edit_runtime(source):
    source = edit_source(source, '  local both=slots>1 and chances*s or 0\n',
                         '  if slots>0 then item.附加[tier]=1 end\n'
                         '  local both=slots>1 and chances*s or 0\n')
    source = edit_source(source, ' local function apply_mir3_layout_v311(text,item,tmpl)\n',
                         ' local affix_name_colors_v411={0xFF87CEEB,0xFF87CEEB,0xFF4C8DFF,0xFFFFFF00,0xFFE8CC78,0xFFFFAD32}\n'
                         ' local function apply_mir3_layout_v311(text,item,tmpl)\n')
    source = edit_source(source, "   local tier=type(extra)=='table' and tonumber(extra.条数) or nil\n"
                         "   local title_col=nil\n"
                         "   if tier and tier>0 and extra.__gm_affix_tier_v392==1 then\n"
                         "    tier=math.min(7,math.max(3,tier+1))\n"
                         "   end\n"
                         "   if tier==7 then",
                         "   local affixes=unproxy(extra)\n"
                         "   local tier=type(affixes)=='table' and tonumber(affixes.条数) or nil\n"
                         "   local modern_color=affix_name_colors_v411[tier]\n"
                         "   local title_col=nil\n"
                         "   local stored_color=tonumber(item.颜色值)\n"
                         "   -- The generator stores the new palette even if a tooltip view omits its marker.\n"
                         "   if modern_color and is_laishi() and (affixes.__gm_affix_tier_v392==1 or\n"
                         "       (stored_color and stored_color%4294967296==modern_color)) then\n"
                         "    title_col=modern_color\n"
                         "   elseif tier==7 then")
    return edit_source(source, '-- Guimeng v1.410 runtime helper', '-- Guimeng v1.411 runtime helper')


def build(out):
    base = BASE.read_bytes()
    assert sha256(base).hexdigest() == BASE_SHA
    outer, modules = decode(base, (12, 14))
    database, system = modules[12], modules[14]
    original = outer.protos[0].gc(12)
    bump_versions(database, system, OLD, NEW)
    packet = module_packet(database)
    set_string(outer.protos[0], 12, packet)
    offset = update_database_tag(system, outer, base, original, packet, old_version=OLD,
                                 edit_runtime=edit_runtime, edit_core=lambda core: edit_source(core,
                                     "local GAME_PATCH_VER='1.410'", "local GAME_PATCH_VER='1.411'"))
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
