"""Repair pickup failures and reduce repeated work found in the v1.392 audit."""

from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path

from patch_v139 import ad, jump
from patch_v201 import set_string
from patch_v372 import ARCHIVE_CIPHER, bump_versions, module_packet, update_database_tag
from patch_v392 import HERE, OUTPUT as BASE, edit_source
from resource_tools import decode
from ljtool import rc4


OUTPUT = HERE/'game_v393.res'
BASE_SHA = 'a562c681fa67160443ca8af3bc9d1d6e730c023cde69fd175ffc4064bf6f3b41'
OLD, NEW = b'1.392', b'1.393'


def edit_runtime(source):
    # The tier flag is a display/version marker. The same check still rejects
    # actual random affixes, enchantments and bonus attributes.
    source = edit_source(source, "['商店目标']=true,['装备通用']=true}\n local KNOWN_ATTR_KEYS=",
                         "['商店目标']=true,['装备通用']=true,['__gm_affix_tier_v392']=true}\n local KNOWN_ATTR_KEYS=")
    source = edit_source(source, "   if a and b then return false,'拾取回调拒绝' end",
                         "   if a==false then return false,'拾取回调执行失败' end\n"
                         "   if a and b then return false,'拾取回调拒绝' end")
    # This schema is identical for all items and is read-only during a sale.
    old_fields, = (line for line in source.splitlines() if line.startswith(b"   local fields={'")
                   and "'生命值_百分比'".encode('gbk') in line)
    start = b' local function run_range_pickup('
    assert source.count(start) == source.count(old_fields + b'\n') == 1
    schema = old_fields.strip().replace(b'local fields=', b' local ground_sale_fields=', 1)
    source = source.replace(start, schema + b'\n' + start).replace(old_fields + b'\n', b'')
    source = edit_source(source, "local m={};for _,k in ipairs(fields) do m[k]=it[k] end",
                         "local m={};for _,k in ipairs(ground_sale_fields) do m[k]=it[k] end")
    source = edit_source(source, "  local obj=attributes and nil or actor(side)\n  local source=attributes or (obj and obj.属性) or {}",
                         "  local source=attributes\n  if not source then\n"
                         "   local obj=actor(side)\n   source=obj and obj.属性 or {}\n  end")
    source = edit_source(source, " local function wal_project_item(item,detached)\n  return {",
                         " local function wal_project_item(item,detached)\n  local projected={")
    source = edit_source(source, "   禁止丢弃=item.禁止丢弃,\n  }\n end\n\n -- Read control metadata",
                         "   禁止丢弃=item.禁止丢弃,\n  }\n"
                         "  if detached then\n"
                         "   -- Reuse the entire row only if the final freeze would preserve every value.\n"
                         "   for _,value in next,projected do\n"
                         "    local kind=type(value)\n"
                         "    if kind=='table' then\n"
                         "     if detached.copies[value]~=value then return projected end\n"
                         "    elseif kind~='string' and kind~='number' and kind~='boolean' then\n"
                         "     return projected\n"
                         "    end\n"
                         "   end\n"
                         "   detached.copies[projected]=projected\n"
                         "  end\n  return projected\n end\n\n -- Read control metadata")
    return source.replace(OLD, NEW)


def build(output):
    base = BASE.read_bytes()
    if sha256(base).hexdigest() != BASE_SHA:
        raise ValueError('Unexpected v1.392 audit baseline')
    outer, modules = decode(base, (12,14,76))
    database, system, ground = (modules[i] for i in (12,14,76))
    # Inherited original pickup accepts nil when no optional script exists.
    # Explicit false comes from a failed protected call and must stop pickup.
    pickup = ground.protos[2]
    assert pickup.bc[124:126] == [ad('ISF',0,2),jump(125,130,4)]
    pickup.bc[124:126] = [ad('ISEQP',2,1),jump(125,128,4)]
    original = outer.protos[0].gc(12)
    bump_versions(database,system,OLD,NEW)
    packet = module_packet(database)
    set_string(outer.protos[0],12,packet)
    offset = update_database_tag(system,outer,base,original,packet,old_version=OLD,
                                 edit_runtime=edit_runtime,
                                 edit_core=lambda core: edit_source(core,"local GAME_PATCH_VER='1.392'",
                                                                     "local GAME_PATCH_VER='1.393'"))
    for mid, module in ((14,system),(76,ground)):
        set_string(outer.protos[0],mid,module_packet(module).hex().upper().encode('ascii'))
    body=outer.rebuild()
    start=len(body)+len(base[-10:])-offset
    assert body[start:start+len(packet)]==packet
    data=rc4(body,ARCHIVE_CIPHER)+base[-10:]
    output.write_bytes(data)
    print(output,len(data),sha256(data).hexdigest())


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=OUTPUT)
    build(parser.parse_args().out)
