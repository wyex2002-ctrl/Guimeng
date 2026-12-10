"""Allow authenticated legacy item seals throughout the native restore phase."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v392 import edit_source
from patch_v397_test import build
from patch_v492 import HERE, OUTPUT as BASE


BASE_SHA = '1a52108555adc98449afb9ca615bf8bdbf473f01294e9ed155256d2cebc025fe'
OLD, NEW = b'1.492', b'1.493'
OUTPUT = HERE / 'game_v493.res'


def edit_core(source):
    source = edit_source(source, ' local authenticated_dat_meta=setmetatable({},{__mode=\'k\'})\n', '')
    source = edit_source(source, ' local function sign_item_v355(item)\n', """ local authenticated_dat_meta=setmetatable({},{__mode='k'})
 local restore_item_meta
 local function old_item_schema(patch)
  local major,revision=tostring(patch):match('^(%d+)%.(%d+)$')
  return tonumber(major)==1 and tonumber(revision)<492
 end

 local function set_item_restore_context(meta)
  restore_item_meta=nil
  if meta~=nil and not authenticated_dat_meta[meta] then return false end
  restore_item_meta=meta
  return true
 end

 local function restoring_old_items()
  return S.__gm_loading_save_v299 and restore_item_meta~=nil
   and old_item_schema(authenticated_dat_meta[restore_item_meta])
 end

 local function sign_item_v355(item)
""")
    source = edit_source(source, "  local sig='2:'..sign_v363(item_payload_str(item),'ITEM_AUTH_V2')\n",
                         "  local sig\n"
                         "  if restoring_old_items() then\n"
                         "   sig=sign_v363(item_payload_str(item,false,true),'ITEM_AUTH')\n"
                         "  else\n"
                         "   sig='2:'..sign_v363(item_payload_str(item),'ITEM_AUTH_V2')\n  end\n")
    source = edit_source(source, '  return verify_item_schema(item,false)\n',
                         '  return verify_item_schema(item,restoring_old_items())\n')
    source = edit_source(source, "  local major,revision=tostring(patch):match('^(%d+)%.(%d+)$')\n"
                         '  if tonumber(major)~=1 or not revision or tonumber(revision)>=492 then return true end\n',
                         '  if not old_item_schema(patch) then return true end\n')
    return edit_source(source, '  migrate_loaded_items=migrate_loaded_items,\n',
                       '  migrate_loaded_items=migrate_loaded_items,\n'
                       '  set_item_restore_context=set_item_restore_context,\n')


def edit_runtime(source):
    for marker in ('[boot] v=1.492', '[save_ready] v=1.492', "' v=1.492 mode='",
                   '-- Guimeng v1.492 runtime helper', '[归梦战斗日志] v1.492'):
        source = edit_source(source, marker, marker.replace('1.492', '1.493'))
    source = edit_source(source, '  if ok and load and load.source==path then load.validated=load.meta~=nil end\n',
                         '  if ok and load and load.source==path then\n'
                         '   load.validated=load.meta~=nil and api.set_item_restore_context(load.meta)\n'
                         "   if not load.validated then ok,reason=false,'E_ITEM_UPGRADE_SOURCE' end\n  end\n")
    return edit_source(source, '  if load then\n   if ok and load.validated then\n'
                       '    local api=S.__gm_ac_api_v355\n',
                       '  if load then\n   local api=S.__gm_ac_api_v355\n'
                       '   api.set_item_restore_context(nil)\n   if ok and load.validated then\n')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build(parser.parse_args().out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW,
          edit=edit_runtime, edit_core=edit_core)
