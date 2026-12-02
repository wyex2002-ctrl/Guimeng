"""Build the standalone v1.394 loot and XP test resource from v1.393."""

from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path

from ljtool import rc4
from patch_v139 import abc, ad, gcid
from patch_v201 import set_string
from patch_v289 import splice
from patch_v372 import ARCHIVE_CIPHER, bump_versions, module_packet, update_database_tag
from patch_v392 import HERE, Hooks, edit_source, simple_call
from patch_v393 import OUTPUT as BASE
from resource_tools import decode


OUTPUT=HERE/'game_v394_test.res'
BASE_SHA='4ff3acb99e3b5af68b12cb80569514f10854b4a3214445ffa06fb6f91b0936c9'
OLD, NEW=b'1.393', b'1.394'
API='__gm_test_rates_v394'


def edit_runtime(source):
    source=edit_source(source,"   win=get_wh_win('系统窗口')\n  end\n  if type(win)~='table' or type(win.控件组)~='table' then return false end\n  local btn_name='手动存档按钮_v342'",
                       "   win=get_wh_win('系统窗口')\n  end\n  if type(win)~='table' or type(win.控件组)~='table' then return false end\n"
                       "  S.__gm_install_test_rates_v394(win)\n  local btn_name='手动存档按钮_v342'")
    marker=b' S.__gm_sync_save_btn_v342=sync_save_btn_v342\n'
    assert source.count(marker)==1
    lua=(HERE/'test_rates_v394.lua').read_text(encoding='utf-8').encode('gbk')
    source=source.replace(marker,marker+b'\n'+lua)
    source=edit_source(source,'     local prob=calc_gather_drop_prob(denom,gather_lv)\n',
                       '     local prob=calc_gather_drop_prob(denom,gather_lv)\n'
                       '     prob=S.__gm_test_rates_v394(\'gather\',prob) or prob\n')
    return source.replace(OLD,NEW)


def patch_rolls(database,event):
    p=database.protos[196]
    assert p.bc[1192]==ad('KSHORT',6,500)
    h=Hooks(p)
    simple_call(h,1192,API,'quality',(2,),2)
    database.protos[196]=h.finish()

    p=event.protos[97]
    h=Hooks(p)
    for pc in (87,109):
        assert p.bc[pc]==ad('ISNEN',4,1)
        # The comparison and its following jump must stay adjacent.
        simple_call(h,pc,API,'drop',(4,),4)
    event.protos[97]=h.finish()

    p=event.protos[56]
    assert p.bc[335:338]==[abc('MULVV',17,17,18),ad('KSHORT',18,1),abc('CALL',15,1,4)]
    h=Hooks(p)
    simple_call(h,336,API,'exp',(17,),17)
    event.protos[56]=h.finish()

    scripted=[p for p in database.protos if p.nbc==771 and '静验'.encode('gbk') in p.strings()
              and '经验获得'.encode('gbk') in p.strings()]
    assert len(scripted)==247
    for p in scripted:
        assert p.bc[465:468]==[ad('MOV',11,4),ad('MOV',12,6),abc('CALL',9,1,4)]
        h=Hooks(p)
        simple_call(h,466,API,'exp',(11,),11)
        database.protos[p.idx]=h.finish()


def build(output):
    base=BASE.read_bytes()
    assert sha256(base).hexdigest()==BASE_SHA
    outer,modules=decode(base,(12,14,22))
    database,system,event=(modules[mid] for mid in (12,14,22))
    patch_rolls(database,event)
    p=system.protos[421]
    assert p.bc[589]==ad('GGET',11,gcid(p,'pairs'))
    export=gcid(p,API)
    assert export<256
    system.protos[421]=splice(p,{589:[abc('TGETS',13,11,export),abc('TSETS',13,12,export),p.bc[589]]})
    original=outer.protos[0].gc(12)
    bump_versions(database,system,OLD,NEW)
    title=database.protos[76]
    word='烧心版 1.394'.encode('gbk')
    slot,=(i for i in range(title.nkgc) if title.gc(i)==word)
    set_string(title,slot,word+' 测试'.encode('gbk'))
    packet=module_packet(database)
    set_string(outer.protos[0],12,packet)
    offset=update_database_tag(system,outer,base,original,packet,old_version=OLD,edit_runtime=edit_runtime,
                               edit_core=lambda core:edit_source(core,"local GAME_PATCH_VER='1.393'","local GAME_PATCH_VER='1.394'"))
    for mid in (14,22):
        set_string(outer.protos[0],mid,module_packet(modules[mid]).hex().upper().encode('ascii'))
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
