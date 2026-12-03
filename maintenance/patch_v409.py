"""Reuse the native loot spiral and settle approved blue-mode sales together."""

from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path

from ljdis import OPS
from ljtool import rc4
from patch_v139 import abc, ad, gcid
from patch_v201 import set_string
from patch_v289 import splice
from patch_v372 import ARCHIVE_CIPHER, bump_versions, module_packet, update_database_tag
from patch_v392 import HERE, edit_source
from patch_v408 import OUTPUT as BASE
from register_gaps_v406 import Flow, captures
from resource_tools import decode


BASE_SHA = '94a0f28be309b9a97cd38cf8dd2de22573670aea3f72f675b684bc4a4a131e89'
OUTPUT = HERE / 'game_v409.res'
ENTRY = 162
DROP_POSITIONS = """
 local spiral, spiral_fn
 G_ROOT.__gm_drop_positions_v409=function(actor,radius,count)
  if not is_laishi() or radius~=6 then return nil end
  if count==0 then return {} end
  local index=G_ROOT.lookupHelixNumber
  local map,at=G_ROOT.Q_地图,actor.地图格子
  local terrain=map and map.取格子信息
  if type(index)~='function' or not terrain or not at then return nil end
  if not spiral or spiral_fn~=index then
   local offsets={}
   for dy=-6,6 do
    for dx=-6,6 do
     local key=index(dx,dy)
     if type(key)~='number' or key<1 or key>169 or key%1~=0 or offsets[key] then return nil end
     offsets[key]={dx,dy}
    end
   end
   spiral,spiral_fn=offsets,index
  end
  local x,y=at.x,at.y
  local positions={}
  for i=1,#spiral do
   local offset=spiral[i]
   local tx,ty=x+offset[1],y+offset[2]
   if terrain(tx,ty,'原始障碍')~=1 then
    positions[#positions+1]={i,tx,ty}
    if #positions==count then break end
   end
  end
  return positions
 end

"""


def edit_runtime(source):
    source = edit_source(source, ' local ground_sale_fields=', DROP_POSITIONS + ' local ground_sale_fields=')
    source = edit_source(source,
        '  local picked=0\n  if is_auto then pickup_stats.full_runs',
        '  local picked=0\n'
        '  local batch, batch_seen, batch_gold, batch_credit\n'
        '  local character=G_ROOT.FXru胃啪\n'
        "  if bulk_mode and character and type(character.金币)=='number' then\n"
        '   local role_reader=ARG_U and ARG_U.啾啾啵啵\n'
        '   local ok,role=pcall(role_reader)\n'
        "   if ok and type(role)=='table' and role.会计师==nil then\n"
        '    batch,batch_seen,batch_gold={},{},0\n'
        '   end\n'
        '  end\n'
        '  local function sold_item(o,pay,kind)\n'
        "   o['已经消失']=true\n"
        '   saleCount,saleGold=saleCount+1,saleGold+pay\n'
        "   if kind=='技能书' then saleBookCount=saleBookCount+1\n"
        "   elseif kind=='材料' then saleMatCount=saleMatCount+1\n"
        '   else saleEquipCount=saleEquipCount+1 end\n'
        '  end\n'
        '  local function credit_sales()\n'
        '   if not batch_credit or character~=G_ROOT.FXru胃啪 then return end\n'
        '   local before=character.金币\n'
        "   local ok=pcall(batch_credit,batch_gold,nil,'__gm_alt_sale_v283')\n"
        '   if character.金币==before+batch_gold and (ok or batch_gold>0) then\n'
        '    for i=1,#batch do\n'
        '     local row=batch[i]\n'
        '     sold_item(row[1],row[2],row[3])\n'
        '    end\n'
        '   end\n'
        '   for i=#batch,1,-1 do batch[i]=nil end\n'
        '   batch_gold,batch_credit=0,nil\n'
        '  end\n'
        '  if is_auto then pickup_stats.full_runs')
    source = edit_source(source,
        "   U['窗口相关']['界面切换'](pay,nil,'__gm_alt_sale_v283')\n"
        "   o['已经消失']=true\n"
        '   saleCount,saleGold=saleCount+1,saleGold+pay\n'
        "   if kind=='技能书' then saleBookCount=saleBookCount+1\n"
        "   elseif kind=='材料' then saleMatCount=saleMatCount+1\n"
        '   else saleEquipCount=saleEquipCount+1 end\n',
        '   if batch and pay<1000000 then\n'
        '    if batch_gold+pay>=1000000 then credit_sales() end\n'
        "    batch_credit=U['窗口相关']['界面切换']\n"
        '    batch[#batch+1]={o,pay,kind}\n'
        '    batch_seen[o]=true\n'
        '    batch_gold=batch_gold+pay\n'
        '   else\n'
        '    if batch then credit_sales() end\n'
        "    U['窗口相关']['界面切换'](pay,nil,'__gm_alt_sale_v283')\n"
        '    sold_item(o,pay,kind)\n'
        '   end\n')
    source = edit_source(source, "       if not o['del__'] and not o['已经消失'] and it then\n",
        "       if not o['del__'] and not o['已经消失'] and it and not (batch_seen and batch_seen[o]) then\n")
    source = edit_source(source,
        '  G_ROOT[\'__gm_range_pickup_guard\']=nil\n  auto_state.active=false\n  if saleCount>0 then\n',
        "  G_ROOT['__gm_range_pickup_guard']=nil\n"
        '  credit_sales()\n'
        '  auto_state.active=false\n  if saleCount>0 then\n')
    return edit_source(source, '-- Guimeng v1.408 runtime helper', '-- Guimeng v1.409 runtime helper')


def patch_drop_loop(events):
    p = events.protos[97]
    assert p.bc[ENTRY] == ad('UNM', 10, 3)
    assert OPS[p.bc[205] & 255] == 'UCLO'
    assert p.bc[212] == ad('KSHORT', 11, 0)
    helper = gcid(p, '__gm_drop_positions_v409')
    # R0..R9 remain live from drop preparation. The existing native search
    # and sort remain reachable when the helper cannot handle a map.
    prologue = [
        ad('GGET', 10, helper), ad('ISF', 0, 10), 0,
        ad('MOV', 11, 0), ad('MOV', 12, 3), ad('MOV', 13, 6), abc('CALL', 10, 2, 4),
        ad('ISF', 0, 10), 0, ad('MOV', 7, 10), ad('LEN', 10, 7),
        ad('ISNEN', 10, 0), 0, 0, p.bc[ENTRY],
    ]
    events.protos[97] = splice(p, {ENTRY: prologue}, (
        (ENTRY, 2, (ENTRY, 14), 11), (ENTRY, 8, (ENTRY, 14), 11),
        (ENTRY, 12, 212, 11), (ENTRY, 13, 205, 11),
    ))
    prototype = events.protos[97]
    flow = Flow(prototype, captures(events)[97])
    gaps = list(flow.gaps(flow.missing()))
    assert not gaps, gaps


def build(out):
    base = BASE.read_bytes()
    assert sha256(base).hexdigest() == BASE_SHA
    outer, mods = decode(base, (12, 14, 22))
    database, system, events = (mods[mid] for mid in (12, 14, 22))
    original = outer.protos[0].gc(12)
    bump_versions(database, system, b'1.408', b'1.409')
    patch_drop_loop(events)
    packet = module_packet(database)
    set_string(outer.protos[0], 12, packet)
    set_string(outer.protos[0], 22, module_packet(events).hex().upper().encode('ascii'))
    offset = update_database_tag(system, outer, base, original, packet, old_version=b'1.408',
        edit_runtime=edit_runtime, edit_core=lambda core: edit_source(core,
            "local GAME_PATCH_VER='1.408'", "local GAME_PATCH_VER='1.409'"))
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
