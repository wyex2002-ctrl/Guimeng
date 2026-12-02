"""Connect the test drop switch to the database's monster spawn rolls."""

from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path

from ljtool import rc4
from patch_v139 import ad
from patch_v201 import set_string
from patch_v372 import ARCHIVE_CIPHER, bump_versions, module_packet, update_database_tag
from patch_v392 import HERE, Hooks, edit_source, simple_call
from patch_v394_test import API, OUTPUT as BASE
from resource_tools import decode

OUTPUT = HERE / 'game_v395_test.res'
BASE_SHA = 'ecf96d19b837b11d44c1f35de18d84fbe8bdc6aef5451ec83d9e5c0eaa2a107a'
OLD, NEW = b'1.394', b'1.395'
KEYS = {name.encode('gbk') for name in ('掉宝倍数', '几率', '全图窗口', '挖取', '掉落')}


def patch_scripted_drops(database):
    scripts = [p for p in database.protos if KEYS.issubset(p.strings())]
    assert len(scripts) == 247
    for p in scripts:
        assert p.nbc == 1172 and p.bc[1168:1170] == [ad('KSHORT',14,1),ad('ISGT',13,14)]
        # Keep the existing RNG, item generation, and per-monster drop table.
        h = Hooks(p)
        simple_call(h,1168,API,'drop',(13,),13)
        database.protos[p.idx] = h.finish()


def edit_runtime(source):
    source = edit_source(source,
                         '测试倍率已开启：掉落和极品×10，击杀经验×20。',
                         '测试倍率已开启。新刷怪物的常规掉落和极品×10，击杀经验×20。')
    source = edit_source(source,
                         '点击切换。本次启动有效。',
                         '常规掉落和极品在怪物生成时抽取。切换后等怪物刷新或切图。')
    source = edit_source(source, '   enabled=not enabled\n   local u=get_U()',
                         "   enabled=not enabled\n"
                         "   local checkpoint=S.__gm_diag_checkpoint_v159\n"
                         "   if type(checkpoint)=='function' then pcall(checkpoint,'test_rates.toggle',enabled and 'on' or 'off') end\n"
                         "   local u=get_U()")
    return source.replace(OLD,NEW)


def build(output):
    base = BASE.read_bytes()
    assert sha256(base).hexdigest() == BASE_SHA
    outer, modules = decode(base,(12,14))
    database, system = modules[12], modules[14]
    patch_scripted_drops(database)
    original = outer.protos[0].gc(12)
    bump_versions(database,system,OLD,NEW)
    packet = module_packet(database)
    set_string(outer.protos[0],12,packet)
    offset = update_database_tag(system,outer,base,original,packet,old_version=OLD,edit_runtime=edit_runtime,
                                 edit_core=lambda core:edit_source(core,"local GAME_PATCH_VER='1.394'","local GAME_PATCH_VER='1.395'"))
    set_string(outer.protos[0],14,module_packet(system).hex().upper().encode('ascii'))
    body = outer.rebuild()
    start = len(body)+len(base[-10:])-offset
    assert body[start:start+len(packet)] == packet
    result = rc4(body,ARCHIVE_CIPHER)+base[-10:]
    output.write_bytes(result)
    print(output,len(result),sha256(result).hexdigest())


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=OUTPUT)
    build(parser.parse_args().out)
