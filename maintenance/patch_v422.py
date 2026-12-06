"""Keep locked backpack badges visible and shrink both badges to nine pixels."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v392 import HERE, edit_source
from patch_v397_test import build
from patch_v421 import OUTPUT as BASE


BASE_SHA = '7eab6632a26b2d1530f55fad16582c1119d56e5833581fed525963cedbef12c4'
OLD, NEW = b'1.421', b'1.422'
OUTPUT = HERE / 'game_v422.res'


def edit_runtime(source):
    original = (HERE / 'equipment_lock_v421.lua').read_text(encoding='utf-8')
    start, end = original.index(' local function hovered_equipment('), original.index('  local api=S.__gm_ac_api_v355\n')
    source = edit_source(source, original[start:end], """ local size=9
 local slot_rows=setmetatable({},{__mode='k'})
 local function lock_target(slot,mx,my,clicking)
  if not slot.可用 or slot.拿起 or slot.禁止存档 or not is_laishi() or
     S.__gm_loading_save_v299 or not S.__gm_ac_ready_v355 or S.__gm_ac_locked_v355 then return end
  local bag=slot.格子组
  local id=slot.标识
  local cell=bag and bag[id]
  local item=cell and cell.道具
  if not item or item.分类~='装备' then return end
  local extra=item.附加
  local is_locked=type(extra)=='table' and extra[key]==true
  if (clicking or not is_locked) and not slot.焦点 then return end
  local pos,w,h=slot.坐标,slot.宽度,slot.高度
  if not pos or w<18 or h<18 then return end
  local left,top=pos.x+(slot.偏移X or 0),pos.y+(slot.偏移Y or 0)
  if clicking or not is_locked then
   if mx<left or mx>=left+w or my<top or my>=top+h then return end
   local mouse,screen,dialog=G_ROOT.Q_鼠标,G_ROOT.Ae冻集,G_ROOT.Q_提示框
   if not screen or not screen.屏幕焦点 or (mouse and mouse.被占用) or (dialog and dialog.可视) then return end
  end
  local cells=S.Hero and S.Hero.背包格子
  if not cells or unproxy(bag)~=unproxy(S.包裹物品组) then return end
  local index=slot_rows[slot]
  local row=index and cells[index]
  if not row or row[1]~=id then
   row=nil
   for i,entry in ipairs(cells) do
    if entry[1]==id then row=entry;slot_rows[slot]=i;break end
   end
  end
  if row and row[3] then return item,left+w-size-1,top+1,is_locked end
 end

 local function draw(slot,mx,my)
  local item,x,y,is_locked=lock_target(slot,mx,my,false)
  if not item then return end
  if not pixel then pixel=G_ROOT.Q__.创建精灵(0,0,0,1,1) end
  local function rect(dx,dy,w,h) pixel.显示_高级(x+dx,y+dy,0,w,h) end
  pixel.置颜色(-14540254)
  rect(0,0,size,size)
  pixel.置颜色(is_locked and -313497 or -1776412)
  rect(2,1,5,1)
  rect(2,2,1,is_locked and 2 or 1)
  rect(6,2,1,2)
  rect(1,4,7,4)
  pixel.置颜色(-14540254)
  rect(4,5,1,2)
 end

 local function click(slot,mx,my)
  local item,x,y=lock_target(slot,mx,my,true)
  if not item or mx<x or mx>=x+size or my<y or my>=y+size then return false end
""")
    for tag in ('boot', 'save_ready'):
        source = edit_source(source, f'[{tag}] v=1.421', f'[{tag}] v=1.422')
    return edit_source(source, '-- Guimeng v1.421 runtime helper', '-- Guimeng v1.422 runtime helper')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build(parser.parse_args().out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW, edit=edit_runtime)
