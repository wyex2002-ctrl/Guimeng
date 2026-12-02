"""Show effective attack elements and expand the Laishi test multipliers."""

from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path

from ljtool import rc4
from patch_v139 import abc, ad, gcid
from patch_v201 import set_string
from patch_v372 import ARCHIVE_CIPHER, bump_versions, module_packet, update_database_tag
from patch_v392 import ELEMENT, HERE, Hooks, edit_source, simple_call
from patch_v394_test import API as TEST_RATES
from patch_v395_test import OUTPUT as BASE
from resource_tools import decode

OUTPUT = HERE/'game_v396_test.res'
BASE_SHA = '43b1cbc73e496bf9dc7b88c21fe800b3f323e298f40f508bac4c24386d6c9333'
OLD, NEW = b'1.395', b'1.396'
ELEMENTS = tuple(zip('火冰雷风神暗幻', ('火焰','寒冰','雷电','飓风','神圣','暗黑','幻影'), strict=True))


def patch_panel(database):
    for side, first, continuation in (('hero',21349,12),('merc',20858,17)):
        for offset, (key, name) in enumerate(ELEMENTS):
            p = database.protos[first+12*offset]
            attack, label = f'攻{key}元素', f'{key}({name})伤害'
            assert all(s.encode('gbk') in p.strings() for s in (attack,label,'鼠标气泡','选中'))
            assert p.bc[continuation] == ad('KSHORT',2,0)
            hooks = Hooks(p)
            r = hooks.scratch
            code = hooks.call(0,ELEMENT,'panel',(side,attack,label))
            fallback = len(code)-1
            code += [ad('MOV',1,r),ad('GGET',0,gcid(p,'Gly独')),
                     abc('TGETS',0,0,gcid(p,'鼠标气泡')),0]
            hooks.add(0,code,jumps=((fallback,(0,len(code)),r),(len(code)-1,continuation,2)),
                      no_result_fallback=False)
            database.protos[p.idx] = hooks.finish()


def patch_reputation(events):
    p = events.protos[62]
    assert p.bc[811] == abc('ADDVV',19,15,16)
    hooks = Hooks(p)
    # Scale the new reward before merging any pending balance from an earlier kill.
    simple_call(hooks,811,TEST_RATES,'rep',(16,),16)
    events.protos[62] = hooks.finish()


def edit_runtime(source):
    source = source.replace('攻击元素：全属性'.encode('gbk'),'攻击元素:全属性'.encode('gbk'))
    source = edit_source(source,
        " local function format_equip_tooltip_v311(text,item,mode,slot_id)\n  if type(text)~='string' or type(item)~='table' then return text end\n",
        " local function format_equip_tooltip_v311(text,item,mode,slot_id)\n  if type(text)~='string' or type(item)~='table' then return text end\n"
        "  if string.find(text,'攻击元素：全属性',1,true) then\n"
        "   text=replace_plain_v311(text,'攻击元素：全属性','攻击元素:全属性')\n"
        "  end\n")
    source = edit_source(source,
        '  return {values=values,selected=armed and selected or nil,strong=strong,blood=blood}\n',
        '  return {values=values,selected=armed and selected or nil,strong=strong,blood=blood},weapon,attack\n')
    source = edit_source(source,
        "  if action=='sum' then return sum(a,b) end\n",
        "  if action=='panel' then\n"
        "   local object=actor(a)\n"
        "   if not object then return nil end\n"
        "   local now,weapon,bonus=current(a,object.属性)\n"
        "   if bonus<=0 then return nil end\n"
        "   local note=item_attr(weapon,b)>0 and '' or '（本系未加成）'\n"
        "   return '#c(-5385052)+'..now.values[b]..c..'\\n全属性攻击:+'..bonus..note\n"
        "  end\n"
        "  if action=='sum' then return sum(a,b) end\n")
    for old,new in (
        ("kind=='drop' and value<=10", "kind=='drop' and value<=30"),
        ("math.min(1,value*10) end", "math.min(1,value*30) end"),
        ("math.ceil(value/10) end", "math.ceil(value/20) end"),
        ("if kind=='exp' and value>0 then return math.max(value,math.min(2147483647,value*20)) end",
         "if kind=='exp' and value>0 then return math.max(value,math.min(2147483647,value*50)) end\n"
         "  if kind=='rep' and value>0 then return value*10 end"),
        ("新刷怪物的常规掉落和极品×10，击杀经验×20。", "掉落×30，极品×20，击杀经验×50，击杀声望×10。"),
        ("掉落及极品率×10（最多100%），击杀经验×20。",
         "掉落×30，极品×20（概率最高100%）。\\n击杀经验×50，击杀声望×10。"),
    ):
        source = edit_source(source,old,new)
    return source.replace(OLD,NEW)


def build(output):
    base = BASE.read_bytes()
    assert sha256(base).hexdigest() == BASE_SHA
    outer, modules = decode(base,(12,14,22))
    database, system, events = (modules[mid] for mid in (12,14,22))
    patch_panel(database)
    patch_reputation(events)
    original = outer.protos[0].gc(12)
    bump_versions(database,system,OLD,NEW)
    packet = module_packet(database)
    set_string(outer.protos[0],12,packet)
    offset = update_database_tag(system,outer,base,original,packet,old_version=OLD,edit_runtime=edit_runtime,
                                 edit_core=lambda core:edit_source(core,"local GAME_PATCH_VER='1.395'","local GAME_PATCH_VER='1.396'"))
    for mid in (14,22):
        set_string(outer.protos[0],mid,module_packet(modules[mid]).hex().upper().encode('ascii'))
    body = outer.rebuild()
    start = len(body)+len(base[-10:])-offset
    assert body[start:start+len(packet)] == packet
    result = rc4(body,ARCHIVE_CIPHER)+base[-10:]
    output.write_bytes(result)
    print(output,len(result),sha256(result).hexdigest())


if __name__ == '__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=OUTPUT)
    build(parser.parse_args().out)
