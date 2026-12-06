"""Sell ordinary monster materials in green auto-pickup mode and update tooltip/notices."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v392 import HERE, edit_source
from patch_v397_test import build
from patch_v429 import OUTPUT as BASE


BASE_SHA = 'f00351a8e0835a4f93b7c9c4c7b6a5e5b72b472ec109c97411b126ac966c276c'
OLD, NEW = b'1.429', b'1.430'
OUTPUT = HERE / 'game_v430.res'


NEW_TIP_LINE = "  '#c('..tostring(COL_MODE1_TEXT)..')【拾取】出售白装和普通怪物材料\\n'.."

NEW_MODE_FLAGS = (
    "  local bulk_mode=(is_auto==true and auto_mode==2)\n"
    "  local green_mode=(is_auto==true and auto_mode==1)\n"
    "  local white_sale=green_mode or (not is_auto and not is_laishi())"
)

NEW_BATCH_COND = "  if (bulk_mode or green_mode) and character and type(character.金币)=='number' then"

NEW_SAFE_SELL = """  local function safe_sell(it,qty)
   if type(it)~='table' then return false,'非道具表' end
   local name=it['名称']
   if PROTECT_ITEMS[name] then return false,'保护名单' end
   if green_mode and type(name)=='string' and ORDINARY_MOB_MATERIALS[name] then
    if PROTECT_ITEMS_ALWAYS[name] then return false,'保护名单' end
    if it['禁止出售'] then return false,'禁止出售' end
    if it['禁止丢弃'] then return false,'禁止丢弃' end
    if it['任务关联'] then return false,'任务关联' end
    if it['剧情关联'] then return false,'剧情关联' end
    local price=finite(it['价格'])
    local n=finite(qty or it['数量'] or 1)
    if not price or price<0 or not n or n<1 or n~=math.floor(n) then return false,'价格或数量异常' end
    local value=math.ceil(price/2)*n
    if not finite(value) then return false,'售价溢出' end
    return true,'材料'
   end
   return check_plain_white_equip_v333(it,G,U)
  end"""

NEW_NOTICE_BLOCK = """    if not bulk_mode then
     if saleEquipCount>0 and saleMatCount>0 then
      message='自动出售了白色装备、普通怪材料，获得金币【'..tostring(saleGold)..'】'
     elseif saleMatCount>0 then
      message='自动出售了普通怪材料，获得金币【'..tostring(saleGold)..'】'
     else
      message='自动出售了白色装备，获得金币【'..tostring(saleGold)..'】'
     end
    elseif saleMatCount>0 then"""


def edit_runtime(source):
    source = edit_source(
        source,
        "  '#c('..tostring(COL_MODE1_TEXT)..')【拾取】只出售白装\\n'..",
        NEW_TIP_LINE,
    )
    source = edit_source(
        source,
        "  local bulk_mode=(is_auto==true and auto_mode==2)\n"
        "  local white_sale=(is_auto==true and auto_mode==1) or (not is_auto and not is_laishi())",
        NEW_MODE_FLAGS,
    )
    source = edit_source(
        source,
        "  if bulk_mode and character and type(character.金币)=='number' then",
        NEW_BATCH_COND,
    )
    source = edit_source(
        source,
        "  local function safe_sell(it)\n"
        "   if type(it)~='table' then return false,'非道具表' end\n"
        "   if PROTECT_ITEMS[it['名称']] then return false,'保护名单' end\n"
        "   return check_plain_white_equip_v333(it,G,U)\n"
        "  end",
        NEW_SAFE_SELL,
    )
    source = edit_source(
        source,
        "         sale_ok,sale_kind=safe_sell(it)",
        "         sale_ok,sale_kind=safe_sell(it,n)",
    )
    source = edit_source(
        source,
        "    if not bulk_mode then\n"
        "     message='自动出售了白色装备，获得金币【'..tostring(saleGold)..'】'\n"
        "    elseif saleMatCount>0 then",
        NEW_NOTICE_BLOCK,
    )
    for marker in ('boot', 'save_ready'):
        source = edit_source(source, f'[{marker}] v=1.429', f'[{marker}] v=1.430')
    return edit_source(source, '-- Guimeng v1.429 runtime helper', '-- Guimeng v1.430 runtime helper')


if __name__ == '__main__':
    for block in (NEW_TIP_LINE, NEW_MODE_FLAGS, NEW_BATCH_COND, NEW_SAFE_SELL, NEW_NOTICE_BLOCK):
        for ch in block:
            b = ch.encode('gbk')
            assert not (len(b) == 2 and b[1] == 0x5C), f'GBK 0x5C hazard: {ch!r}'
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build(parser.parse_args().out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW, edit=edit_runtime)
