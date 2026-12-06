"""Swap Laishi's top affix colors and correct automatic-sale protection."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v139 import abc, ad, gcid
from patch_v392 import HERE, edit_source
from patch_v397_test import build
from patch_v417 import checked_splice
from patch_v418 import OUTPUT as BASE, affix_call


BASE_SHA = '46e41cf75d312299f402bf571d0947c41d0c3edc5298b8584786f7dc4677bc4b'
OLD, NEW = b'1.418', b'1.419'
OUTPUT = HERE / 'game_v419.res'


def edit_database(database):
    p = database.protos[196]
    pc = 987
    assert p.bc[pc] == ad('ISEQP', 3, 0)
    # Write the shared palette's color after the original price calculation.
    code = [*affix_call(p, 8, 'title_color', 0),
            abc('TSETS', 8, 0, gcid(p, '颜色值')), p.bc[pc]]
    checked_splice(database, 196, {pc: code}, [(pc, 2, (pc, 9), 8), (pc, 7, (pc, 9), 9)])


def edit_runtime(source):
    source = edit_source(source, "   if action~='title_color' then b=a.附加 end\n",
                         "   if action~='title_color' or b==nil then b=a.附加 end\n")
    source = edit_source(source,
        "   local stored=tonumber(a.颜色值)\n"
        "   -- The saved palette also identifies new equipment when a view omits its marker.\n"
        "   if color and (extra[tier]==1 or (stored and stored%4294967296==color)) then\n",
        """   local display=color
   if count==5 then display=affix_name_colors_v411[6]
   elseif count==6 then display=affix_name_colors_v411[5] end
   local stored=tonumber(a.颜色值)
   stored=stored and stored%4294967296
   -- Older items may still store the previous palette. The new sixth color
   -- also appears on unmarked legacy gear, so use it only for display.
   if color and (extra[tier]==1 or stored==color or (action=='title_color' and stored==display)) then
""")
    source = edit_source(source, "    return color-4294967296\n", "    return display-4294967296\n")

    source = edit_source(source, ' local function check_plain_white_equip_v333(it,G,U)\n',
        """ local function protected_equip(it)
  local name=it['名称']
  return PROTECT_EQUIP_SUBTYPES_V333[it['子类']] or
   (is_laishi() and (it['子类']=='饰品' or name=='血花落照' or
    (type(name)=='string' and name:find('印记',1,true))))
 end

 local function check_plain_white_equip_v333(it,G,U)
""")
    source = edit_source(source,
        "  if PROTECT_EQUIP_SUBTYPES_V333[it['子类']] then return false,'特殊装备保护:'..tostring(it['子类']) end\n",
        "  if protected_equip(it) then return false,'特殊装备保护' end\n")
    source = edit_source(source,
        "   if is_laishi() and (it['子类']=='饰品' or (type(name)=='string' and name:find('印记',1,true))) then return false,'印记保留' end\n"
        "   if PROTECT_EQUIP_SUBTYPES_V333[it['子类']] then return false,'特殊装备保护' end\n",
        "   if protected_equip(it) then return false,'特殊装备保护' end\n")
    source = edit_source(source,
        "   local affixes=type(extra)=='table' and tonumber(extra['条数']) or 0\n"
        "   if affixes and affixes>=(is_laishi() and 4 or 5) then return false,'高词条装备保留' end\n",
        """   local count=type(extra)=='table' and extra['条数']
   local affixes=tonumber(count)
   if is_laishi() then
    if type(extra)~='table' or (count~=nil and
       (not finite(affixes) or affixes<0 or affixes%1~=0)) then return false,'词条数异常' end
    if (affixes or 0)==0 and not is_white_color_v333(it['颜色值']) then
     return false,'非白板装备缺少有效词条数'
    end
    if affixes and affixes>=4 then return false,'高词条装备保留' end
   elseif affixes and affixes>=5 then return false,'高词条装备保留' end
""")

    source = edit_source(source,
        """  local function credit_sales()
   if not batch_credit or character~=G_ROOT.FXru胃啪 then return end
   local before=character.金币
   local ok=pcall(batch_credit,batch_gold,nil,'__gm_alt_sale_v283')
   if character.金币==before+batch_gold and (ok or batch_gold>0) then
""",
        """  local function credit_money(credit,pay)
   if not character or character~=G_ROOT.FXru胃啪 then return false end
   local before=finite(character.金币)
   if not before then return false end
   local ok=pcall(credit,pay,nil,'__gm_alt_sale_v283')
   return character.金币==before+pay and (ok or pay>0)
  end
  local function credit_sales()
   if not batch_credit then return end
   if credit_money(batch_credit,batch_gold) then
""")
    source = edit_source(source,
        """    U['窗口相关']['界面切换'](pay,nil,'__gm_alt_sale_v283')
    sold_item(o,pay,kind)
""",
        """    local credit=U['窗口相关']['界面切换']
    if is_laishi() then
     if not credit_money(credit,pay) then return false,'金币未到账' end
    else
     credit(pay,nil,'__gm_alt_sale_v283')
    end
    sold_item(o,pay,kind)
""")
    for stage in ('boot', 'save_ready'):
        source = edit_source(source, f'[{stage}] v=1.418', f'[{stage}] v=1.419')
    return edit_source(source, '-- Guimeng v1.418 runtime helper', '-- Guimeng v1.419 runtime helper')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build(parser.parse_args().out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW,
          edit=edit_runtime, edit_database=edit_database)
