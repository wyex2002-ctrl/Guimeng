"""Keep the verified identity of equipment across a native slot update."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v392 import HERE, edit_source
from patch_v397_test import build


BASE = HERE / 'game_v431.res'
BASE_SHA = 'cc249d8fbf71531be7ef757715da65c82d56ed0225e6dc5c2a26c7895b168f51'
OLD, NEW = b'1.431', b'1.432'
OUTPUT = HERE / 'game_v432.res'


def edit_core(core):
    core = edit_source(core,
        """  local before=type(cell)=='table' and type(cell.道具)=='table' and cell.道具 or nil
  if before~=nil then
   local bex=before.附加
   if observed_items[unproxy(before)] or (type(bex)=='table' and (bex.__gm_isig~=nil or bex.__gm_uid~=nil)) then
    local ok_pre,why_pre=verify_item_v355(before)
    if not ok_pre then return trigger_silent_exit(why_pre,'update_item') end
   end
  end""",
        """  local before=type(cell)=='table' and type(cell.道具)=='table' and cell.道具 or nil
  local before_item,before_uid
  if before~=nil then
   before_item=unproxy(before)
   local bex=before.附加
   local uid=type(bex)=='table' and bex.__gm_uid
   if observed_items[before_item] or (type(bex)=='table' and (bex.__gm_isig~=nil or uid~=nil)) then
    local ok_pre,why_pre=verify_item_v355(before)
    if not ok_pre then return trigger_silent_exit(why_pre,'update_item') end
    if before.分类=='装备' and type(uid)=='string' and #uid>0 then before_uid=uid end
   end
  end""")
    return edit_source(core,
        """   if type(after)=='table' then
    if type(after.附加)=='table' and type(after.附加.__gm_uid)=='string' and #after.附加.__gm_uid>0 then
     for sid,sc in pairs(after_bag) do
      if sid~=slot_id and type(sc)=='table' and type(sc.道具)=='table' and unproxy(sc.道具)~=unproxy(after)
       and type(sc.道具.附加)=='table' and sc.道具.附加.__gm_uid==after.附加.__gm_uid then
       after.附加.__gm_uid=nil
       break
      end
     end
    end
    sign_item_v355(after)
   end""",
        """   if type(after)=='table' then
    if after.分类=='装备' then
     local after_item=unproxy(after)
     if before_uid and rawequal(before_item,after_item) then
      -- The native updater may replace the whole extra table.
      if type(after.附加)~='table' then after.附加={} end
      after.附加.__gm_uid=before_uid
     end
     local extra=after.附加
     local uid=type(extra)=='table' and extra.__gm_uid or nil
     local duplicate
     while type(uid)=='string' and #uid>0 do
      duplicate=false
      for sid,sc in pairs(after_bag) do
       local peer=type(sid)=='number' and sid~=slot_id and type(sc)=='table' and sc.道具 or nil
       if type(peer)=='table' and peer.分类=='装备' and not rawequal(unproxy(peer),after_item)
        and type(peer.附加)=='table' and peer.附加.__gm_uid==uid then
        local peer_ok,reason=verify_item_v355(peer)
        if not peer_ok then return trigger_silent_exit(reason,'update_item') end
        duplicate=true
        break
       end
      end
      if not duplicate then break end
      extra.__gm_uid=nil
      uid=ensure_item_uid(after)
     end
    end
    sign_item_v355(after)
   end""")


def edit_runtime(source):
    for marker in ('boot', 'save_ready'):
        source = edit_source(source, f'[{marker}] v={OLD.decode()}', f'[{marker}] v={NEW.decode()}')
    return edit_source(source, '-- Guimeng v1.431 runtime helper', '-- Guimeng v1.432 runtime helper')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    args = parser.parse_args()
    build(args.out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW, edit=edit_runtime, edit_core=edit_core)
