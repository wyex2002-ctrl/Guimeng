"""Resolve the main character through the public API for incoming attacks."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v392 import edit_source
from patch_v397_test import build
from patch_v482 import HERE, OUTPUT as BASE


BASE_SHA = '54c3d965f2e833367ef0a50269e16f8d68dddfa7e0fc8588d74346bf022bcb1f'
OLD, NEW = b'1.482', b'1.483'
OUTPUT = HERE / 'game_v483.res'


def edit_runtime(source):
    source = edit_source(source, """ local function element_context(side,key,target,skill,source_a)
  local rkey=resistance[key]
  local id=target and target.id
""", """ local function element_context(side,key,target,skill,source_a,target_id)
  local rkey=resistance[key]
  local id=target_id
  if id==nil then id=target and target.id end
""")
    source = edit_source(source, """   local target=g and g.事件对象(a)
   local key=b and b.附加 and b.附加.攻击元素
   return element_context(nil,key,target,c and c.显示名,key and number(b[key]))
""", """   local target,target_id
   if a==0 and periodic_skill_depth==0 then
    -- The public main character is outside the event table and has no id field.
    target,target_id=actor('hero'),0
   else
    target=g and g.事件对象(a)
   end
   local key=b and b.附加 and b.附加.攻击元素
   return element_context(nil,key,target,c and c.显示名,key and number(b[key]),target_id)
""")
    for marker in ('[boot] v=1.482', '[save_ready] v=1.482', "' v=1.482 mode='",
                   '-- Guimeng v1.482 runtime helper', '[归梦战斗日志] v1.482'):
        source = edit_source(source, marker, marker.replace('1.482', '1.483'))
    return source


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build(parser.parse_args().out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW, edit=edit_runtime)
