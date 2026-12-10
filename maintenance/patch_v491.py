"""Trace thrust input and distance, and use far damage for retained out-of-range targets."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v392 import edit_source, lua_file
from patch_v397_test import build
from patch_v490 import HERE, OUTPUT as BASE


BASE_SHA = '7290936e9020ff4bc247d5be8480589cd50f0d53484ad57281b6b4553cf557ad'
OLD, NEW = b'1.490', b'1.491'
OUTPUT = HERE / 'game_v491.res'


def edit_runtime(source):
    source = edit_source(source, lua_file('cisha_v490.lua').decode('gbk'), lua_file('cisha_v491.lua').decode('gbk'))
    source = edit_source(source, "  if action=='cisha_prepare' then return prepare_cisha(a) end\n",
                         "  if action=='cisha_prepare' then return prepare_cisha(a) end\n"
                         "  if action=='cisha_shift' then return cisha_shift() end\n")
    source = edit_source(source, "    snapshots[a]=shot\n", "    snapshots[a]=shot\n"
                         "    if side=='hero' then capture_cisha(a) end\n")
    source = edit_source(source, "          '真伤',is_true and amount>=0 and amount or nil,\n",
                         """          '真伤',is_true and amount>=0 and amount or nil,
          '出手Shift',grid and hit.cisha.cast.shift,
          '出手格距',grid and (hit.cisha.launch or '未记录'),
          '命中格距',grid and hit.cisha.distance,
          '锁定目标移出两格',grid and hit.cisha.moved and '是' or nil,
""")
    source = edit_source(source, "          '目标类型',read(config,'目标类型'),'技能类型',read(config,'类型'),'耗血',hp,'耗蓝',mp)\n",
                         """          '目标类型',read(config,'目标类型'),'技能类型',read(config,'类型'),'耗血',hp,'耗蓝',mp,
          '出手Shift',name=='刺杀剑术' and S.__gm_element_v392('cisha_shift') or nil)
""")
    for marker in ('[boot] v=1.490', '[save_ready] v=1.490', "' v=1.490 mode='",
                   '-- Guimeng v1.490 runtime helper', '[归梦战斗日志] v1.490'):
        source = edit_source(source, marker, marker.replace('1.490', '1.491'))
    return source


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    args = parser.parse_args()
    build(args.out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW, edit=edit_runtime)
