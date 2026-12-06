"""Record how low-affix equipment reaches the bag while yellow pickup is active."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v392 import HERE, edit_source
from patch_v397_test import build
from patch_v450 import OUTPUT as BASE


BASE_SHA = 'fea24dbd7ddc471fbe1774d8d1a65d924914430756725ce5f11b38105be6bd75'
OLD, NEW = b'1.450', b'1.451'
OUTPUT = HERE / 'game_v451.res'

TRACE = r"""
 do
 local written=0
 S.__gm_log_yellow_pickup_v451=function(item)
  if written>=24 or get_auto_mode()~=4 or type(item)~='table' or item.分类~='装备' then return end
  local extra=item.附加
  local count=type(extra)=='table' and tonumber(extra.条数)
  local color=tonumber(item.颜色值)
  if not ((count and count>=1 and count<=4) or
          (color and (color%4294967296==0xFF87CEEB or color%4294967296==0xFF4C8DFF))) then return end
  local screen=G_ROOT.Ae冻集
  local bot=S.__gm_autobattle_v439
  local bot_state=bot and bot.get_state()
  local frames={}
  if debug and type(debug.getinfo)=='function' then
   for i=3,10 do
    local info=debug.getinfo(i,'Sl')
    if not info then break end
    local src=info.source or ''
    local name=src:sub(1,1)=='@' and src:match('[^/\\]+$') or info.what
    frames[#frames+1]=(name or '?')..':'..tostring(info.currentline)
   end
  end
  local file=io.open('Log/guimeng_pickup_latest.txt',written==0 and 'w' or 'a')
  if not file then return end
  written=written+1
  file:write(os.date('%Y-%m-%d %H:%M:%S'),
   ' v=1.451 mode=yellow source=',auto_state.trace_source or 'native_or_grant',
   ' reason=',tostring(auto_state.trace_reason or '-'),
   ' bot=',tostring(bot_state and bot_state.mode or 0),
   ' focus=',tostring(screen and screen.屏幕焦点),
   ' name=',(tostring(item.名称):gsub('[%c]', '?')),
   ' affixes=',tostring(count),' color=',tostring(color),
   ' stack=',table.concat(frames,'>'),'\n')
  file:close()
 end
 end
"""


def edit_runtime(source):
    source = edit_source(source, "  return S.__gm_ensure_mount_batch_v299(cell.道具,source)\n",
        "  if source=='add_item' and S.__gm_log_yellow_pickup_v451 then\n"
        "   pcall(S.__gm_log_yellow_pickup_v451,cell.道具)\n"
        "  end\n"
        "  return S.__gm_ensure_mount_batch_v299(cell.道具,source)\n")
    entry = " S.__gm_run_range_pickup_v299=run_range_pickup\n"
    source = edit_source(source, entry, entry + TRACE)
    source = edit_source(source,
        "           local ok,res=pcall(o['拾取'],o,1)\n"
        "           G_ROOT['__gm_range_pickup_guard']=nil\n",
        "           auto_state.trace_source=is_auto and 'auto' or 'alt'\n"
        "           auto_state.trace_reason=sale_kind\n"
        "           local ok,res=pcall(o['拾取'],o,1)\n"
        "           auto_state.trace_source,auto_state.trace_reason=nil,nil\n"
        "           G_ROOT['__gm_range_pickup_guard']=nil\n")
    for marker in ('boot', 'save_ready'):
        source = edit_source(source, f'[{marker}] v={OLD.decode()}', f'[{marker}] v={NEW.decode()}')
    return edit_source(source, '-- Guimeng v1.450 runtime helper', '-- Guimeng v1.451 runtime helper')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build(parser.parse_args().out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW, edit=edit_runtime)
