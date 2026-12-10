"""Exit Laishi when the native writer confirms the current slot was committed."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v392 import edit_source
from patch_v397_test import build
from patch_v494 import HERE, OUTPUT as BASE


BASE_SHA = 'd41a0c1913200003e877c3ad3dca3277c7f9d8d50eede1364d46e5ae6401853a'
OUTPUT = HERE / 'game_v495.res'


def edit_runtime(source):
    source = edit_source(source, '   wal_state_v343.exit_written=wal_state_v343.flushing_exit and slot_lock_key(path) or nil\n',
                         '   if wal_state_v343.flushing_exit then\n'
                         '    wal_state_v343.exit_written={path=slot_lock_key(path),slot=meta.slot}\n'
                         '   end\n')
    source = edit_source(source, "  local path,slot=wal_resolve_current_path(U,get_env_val('Gly独'))\n"
                         '  if not path then return false end\n',
                         '  local slot=type(U)==\'table\' and tonumber(U.人物选择)\n'
                         '  if not slot then return false end\n'
                         '  local active_path=wal_state_v343.role_path or wal_state_v343.last_written_path\n')
    source = edit_source(source, "  local ok,saved=pcall(save_fn,'存档',slot,nil,0)\n",
                         "  local ok=pcall(save_fn,'存档',slot,nil,0)\n")
    source = edit_source(source, '  local committed=wal_state_v343.exit_written==slot_lock_key(path)\n',
                         '  local written=wal_state_v343.exit_written\n'
                         '  local committed=written and written.slot==slot and (not active_path or written.path==active_path)\n')
    source = edit_source(source, '  return ok and saved==true and committed\n',
                         """  -- The native UI discards the writer result. The atomic writer records the commit.
  if not committed then
   local api=S.__gm_ac_api_v355
   if type(api)=='table' and type(api.write_diag_log)=='function' then
    pcall(api.write_diag_log,ok and 'E_EXIT_SAVE_NO_COMMIT' or 'E_EXIT_SAVE_CALLBACK','exit_save')
   end
  end
  return committed==true
""")
    for marker in ('[boot] v=1.494', '[save_ready] v=1.494', "' v=1.494 mode='",
                   '-- Guimeng v1.494 runtime helper', '[归梦战斗日志] v1.494'):
        source = edit_source(source, marker, marker.replace('1.494', '1.495'))
    return source


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build(parser.parse_args().out, base_path=BASE, base_sha=BASE_SHA, old=b'1.494', new=b'1.495',
          edit=edit_runtime)
