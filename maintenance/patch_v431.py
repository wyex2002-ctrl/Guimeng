"""Fix item-signature false exits in 更新道具属性, ensure_mount_batch, and enchant scroll paths."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v392 import HERE, edit_source
from patch_v397_test import build
from patch_v430 import OUTPUT as BASE


BASE_SHA = '56f999fffd5d675f97abd7c19fe0b8c00d316553bdc20a652b6b5032e2d054ee'
OLD, NEW = b'1.430', b'1.431'
OUTPUT = HERE / 'game_v431.res'


OLD_CORE_STACK = """ local function set_stack_count(item,count)
  if not is_laishi() then item.数量=count return true end
  if ac.locked or not ac.ready then return false end
  if not is_finite_num(count) or count<0 or count%1~=0 or count>999999 then
   return trigger_silent_exit('E_ITEM_COUNT_INVALID','stack')
  end
  local extra=item.附加
  if observed_items[unproxy(item)] or type(extra)=='table' and (extra.__gm_isig~=nil or extra.__gm_uid~=nil) then
   local ok,reason=verify_item_v355(item)
   if not ok then return trigger_silent_exit(reason,'stack') end
  end
  local unchanged=item_payload_str(item,true)
  item.数量=count
  if item.数量~=count or item_payload_str(item,true)~=unchanged then
   return trigger_silent_exit('E_ITEM_DELTA_INVALID','stack')
  end
  sign_item_v355(item)
  return true
 end

 S.__gm_stack_count_v363=set_stack_count"""

NEW_CORE_STACK = """ local active_slot_update_depth=0
 local active_slot_update_slot=nil
 local function set_stack_count(item,count)
  if not is_laishi() then item.数量=count return true end
  if ac.locked or not ac.ready then return false end
  if not is_finite_num(count) or count<0 or count%1~=0 or count>999999 then
   return trigger_silent_exit('E_ITEM_COUNT_INVALID','stack')
  end
  local updating=false
  if active_slot_update_depth>0 and active_slot_update_slot~=nil then
   local bag=S.包裹物品组
   local cell=type(bag)=='table' and bag[active_slot_update_slot] or nil
   if type(cell)=='table' and type(cell.道具)=='table' and unproxy(cell.道具)==unproxy(item) then
    updating=true
   end
  end
  if not updating then
   local extra=item.附加
   if observed_items[unproxy(item)] or type(extra)=='table' and (extra.__gm_isig~=nil or extra.__gm_uid~=nil) then
    local ok,reason=verify_item_v355(item)
    if not ok then return trigger_silent_exit(reason,'stack') end
   end
  end
  local unchanged=item_payload_str(item,true)
  item.数量=count
  if item.数量~=count or item_payload_str(item,true)~=unchanged then
   return trigger_silent_exit('E_ITEM_DELTA_INVALID','stack')
  end
  if not updating then sign_item_v355(item) end
  return true
 end

 local function run_slot_item_update(slot_id,orig_fn,...)
  if not is_laishi() or not ac.ready or ac.locked or S.__gm_loading_save_v299 then
   return orig_fn(slot_id,...)
  end
  local bag=S.包裹物品组
  local cell=type(bag)=='table' and slot_id~=nil and bag[slot_id] or nil
  local before=type(cell)=='table' and type(cell.道具)=='table' and cell.道具 or nil
  if before~=nil then
   local bex=before.附加
   if observed_items[unproxy(before)] or (type(bex)=='table' and (bex.__gm_isig~=nil or bex.__gm_uid~=nil)) then
    local ok_pre,why_pre=verify_item_v355(before)
    if not ok_pre then return trigger_silent_exit(why_pre,'update_item') end
   end
  end
  local prev_depth,prev_slot=active_slot_update_depth,active_slot_update_slot
  active_slot_update_depth=prev_depth+1
  active_slot_update_slot=slot_id
  local ok_call,r1,r2,r3=pcall(orig_fn,slot_id,...)
  active_slot_update_depth,active_slot_update_slot=prev_depth,prev_slot
  if not ok_call then error(r1,0) end
  if active_slot_update_depth==0 and not ac.locked and is_laishi() and not S.__gm_loading_save_v299 then
   local after_bag=S.包裹物品组
   local after_cell=type(after_bag)=='table' and slot_id~=nil and after_bag[slot_id] or nil
   local after=type(after_cell)=='table' and type(after_cell.道具)=='table' and after_cell.道具 or nil
   if type(after)=='table' then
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
   end
  end
  return r1,r2,r3
 end

 S.__gm_stack_count_v363=set_stack_count"""


NEW_MOUNT_SIGN = """  local api=S.__gm_ac_api_v355
  local was_signed=(type(extra)=='table' and (extra.__gm_isig~=nil or extra.__gm_uid~=nil))
  if was_signed and S.__gm_ac_ready_v355 and not S.__gm_ac_locked_v355 and type(api)=='table' and type(api.verify_item)=='function' then
   if not api.verify_item(item) then
    record_anomaly(source or 'unknown','verify_failed',item)
    return 'anomaly_preserved'
   end
  end
  local next_extra=type(extra)=='table' and deep_copy(extra) or {}
  next_extra[BATCH_KEY]=batch
  item.附加=protect_table(next_extra)
  if S.__gm_ac_ready_v355 and not S.__gm_ac_locked_v355 and type(api)=='table' and type(api.sign_item)=='function' then
   api.sign_item(item)
  end
  return 'initialized'"""


OLD_ENCHANT_OVERWRITE = """            cur_tex.套装属性=record.snap_new
            local tip_tm=cur_tm.风格提示
            if type(tip_tm)=='table' then
             tip_tm.原始内容=nil
             tip_tm.托管标识=0
            end
            local ui_ti=ok_ct and type(ctcell)=='table' and ctcell.道具 or nil
            if type(ui_ti)=='table' and unproxy(ui_ti)~=unproxy(cur_tm) then
             if type(ui_ti.附加)=='table' then ui_ti.附加.套装属性=record.snap_new end
             if type(ui_ti.风格提示)=='table' then
              ui_ti.风格提示.原始内容=nil
              ui_ti.风格提示.托管标识=0
             end
            end"""

NEW_ENCHANT_OVERWRITE = """            local api=S.__gm_ac_api_v355
            if S.__gm_ac_ready_v355 and not S.__gm_ac_locked_v355 and type(api)=='table' and type(api.verify_item)=='function'
             and (cur_tex.__gm_isig~=nil or cur_tex.__gm_uid~=nil) then
             if not api.verify_item(cur_tm) then
              show_red_msg_v337('装备数据异常，无法附魔')
              return
             end
            end
            cur_tex.套装属性=record.snap_new
            local tip_tm=cur_tm.风格提示
            if type(tip_tm)=='table' then
             tip_tm.原始内容=nil
             tip_tm.托管标识=0
            end
            local ui_ti=ok_ct and type(ctcell)=='table' and ctcell.道具 or nil
            if type(ui_ti)=='table' and unproxy(ui_ti)~=unproxy(cur_tm) then
             if type(ui_ti.附加)=='table' then ui_ti.附加.套装属性=record.snap_new end
             if type(ui_ti.风格提示)=='table' then
              ui_ti.风格提示.原始内容=nil
              ui_ti.风格提示.托管标识=0
             end
            end
            if S.__gm_ac_ready_v355 and not S.__gm_ac_locked_v355 and type(api)=='table' and type(api.sign_item)=='function' then
             api.sign_item(cur_tm)
             if type(ui_ti)=='table' and unproxy(ui_ti)~=unproxy(cur_tm) and type(ui_ti.附加)=='table' then
              ui_ti.附加.__gm_uid=cur_tm.附加.__gm_uid
              ui_ti.附加.__gm_isig=cur_tm.附加.__gm_isig
             end
            end"""


OLD_ENCHANT_FIRST = """          local r1=orig_box(a1,a2,a3,a4,a5)
          if sid then"""

NEW_ENCHANT_FIRST = """          local api_first=S.__gm_ac_api_v355
          if S.__gm_ac_ready_v355 and not S.__gm_ac_locked_v355 and type(api_first)=='table'
           and type(api_first.verify_item)=='function' and type(tex)=='table'
           and (tex.__gm_isig~=nil or tex.__gm_uid~=nil) then
           if not api_first.verify_item(tmodel) then return true end
          end
          local r1=orig_box(a1,a2,a3,a4,a5)
          local after_t=(bag_arr and sid and type(bag_arr[sid])=='table' and type(bag_arr[sid].道具)=='table') and bag_arr[sid].道具 or tmodel
          if type(after_t)=='table' and type(after_t.附加)=='table' and after_t.附加.套装属性~=nil
           and S.__gm_ac_ready_v355 and not S.__gm_ac_locked_v355 and type(api_first)=='table'
           and type(api_first.sign_item)=='function' then
           api_first.sign_item(after_t)
           if type(titem)=='table' and unproxy(titem)~=unproxy(after_t) and type(titem.附加)=='table' then
            titem.附加.__gm_uid=after_t.附加.__gm_uid
            titem.附加.__gm_isig=after_t.附加.__gm_isig
           end
          end
          if sid then"""


OLD_BOOT_WRAP = """ do
  local _orig_ls=S.__gm_load_state_v299"""

NEW_BOOT_WRAP = """ do
  local _orig_upd=S.更新道具属性
  if type(_orig_upd)=='function' and not S.__gm_update_item_wrapped_v431 then
   S.__gm_update_item_wrapped_v431=true
   S.更新道具属性=function(slot_id,...)
    local api=S.__gm_ac_api_v355
    if type(api)=='table' and type(api.run_slot_item_update)=='function' then
     return api.run_slot_item_update(slot_id,_orig_upd,...)
    end
    return _orig_upd(slot_id,...)
   end
  end
  local _orig_ls=S.__gm_load_state_v299"""


def edit_core(core):
    core = edit_source(core, OLD_CORE_STACK, NEW_CORE_STACK)
    return edit_source(
        core,
        "  sign_item=sign_item_v355,\n",
        "  sign_item=sign_item_v355,\n  run_slot_item_update=run_slot_item_update,\n",
    )


def edit_runtime(source):
    source = edit_source(
        source,
        "  local next_extra=type(extra)=='table' and deep_copy(extra) or {}\n"
        "  next_extra[BATCH_KEY]=batch\n"
        "  item.附加=protect_table(next_extra)\n"
        "  return 'initialized'",
        NEW_MOUNT_SIGN,
    )
    source = edit_source(source, OLD_ENCHANT_OVERWRITE, NEW_ENCHANT_OVERWRITE)
    source = edit_source(source, OLD_ENCHANT_FIRST, NEW_ENCHANT_FIRST)
    source = edit_source(source, OLD_BOOT_WRAP, NEW_BOOT_WRAP)
    for marker in ('boot', 'save_ready'):
        source = edit_source(source, f'[{marker}] v=1.430', f'[{marker}] v=1.431')
    return edit_source(source, '-- Guimeng v1.430 runtime helper', '-- Guimeng v1.431 runtime helper')


if __name__ == '__main__':
    for block in (NEW_CORE_STACK, NEW_MOUNT_SIGN, NEW_ENCHANT_OVERWRITE, NEW_ENCHANT_FIRST, NEW_BOOT_WRAP):
        for ch in block:
            b = ch.encode('gbk')
            assert not (len(b) == 2 and b[1] == 0x5C), f'GBK 0x5C hazard: {ch!r}'
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build(parser.parse_args().out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW,
          edit=edit_runtime, edit_core=edit_core)
