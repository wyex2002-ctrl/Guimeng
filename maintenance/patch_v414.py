"""Count Laishi warehouse spaces by their real control names."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v139 import abc, ad, gcid
from patch_v289 import splice
from patch_v392 import HERE, edit_source
from patch_v397_test import build
from patch_v413 import OUTPUT as BASE
from register_gaps_v406 import Flow


BASE_SHA = '4803e2152f069a4406814b4b57d3c89ec173471f347985c96b5cca595a8a2ea8'
OUTPUT = HERE / 'game_v414.res'
OLD, NEW = b'1.413', b'1.414'
WAREHOUSE = 197
GUILD_SETUP = 249


def use_named_slot(proto, start, register, index):
    end = start + 4
    assert proto.bc[end] == abc('TGETV', 2, register, index)
    assert proto.gc((proto.bc[end - 1] >> 16) & 255) == '主角格子'.encode('gbk')
    # The login routine appends existing controls to 主角格子. A position in
    # that list can differ from the number in a control's 物品格子NNN name.
    name, number = register + 1, register + 2
    code = [ad('GGET', register, gcid(proto, 'Ux雌')),
            abc('TGETS', register, register, gcid(proto, '版本选择')),
            ad('ISNES', register, gcid(proto, '来世续缘')), 0,
            ad('GGET', register, gcid(proto, 'Gly独')),
            abc('TGETS', register, register, gcid(proto, '取控件对象')),
            ad('KSTR', name, gcid(proto, '物品格子')),
            ad('MOV', number, index), abc('CAT', name, name, number),
            abc('CALL', register, 2, 2), ad('MOV', 2, register), 0, proto.bc[start]]
    return {start: code}, [(start, 3, (start, 12), register), (start, 11, end + 1, register)]


def edit_database(database):
    proto = database.protos[WAREHOUSE]
    assert proto.nbc == 44 and proto.frame == 9
    proto.frame = 11
    patched = splice(proto, *use_named_slot(proto, 18, 8, 7))
    flow = Flow(patched, {})
    assert not list(flow.gaps(flow.missing()))
    database.protos[WAREHOUSE] = patched

    guild = database.protos[GUILD_SETUP]
    assert guild.nbc == 140 and guild.frame == 12
    edits, branches = use_named_slot(guild, 109, 7, 6)
    # Keep the unlock price progression if a control is unavailable.
    edits[119] = [ad('ISEQP', 2, 0), 0, guild.bc[119]]
    branches.append((119, 1, 128, 7))
    patched = splice(guild, edits, branches)
    flow = Flow(patched, {})
    assert not list(flow.gaps(flow.missing()))
    database.protos[GUILD_SETUP] = patched


def edit_runtime(source):
    return edit_source(source, '-- Guimeng v1.413 runtime helper', '-- Guimeng v1.414 runtime helper')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build(parser.parse_args().out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW,
          edit=edit_runtime, edit_database=edit_database)
