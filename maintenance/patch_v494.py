"""Display critical damage as a percentage in the rare-affix tooltip section."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v392 import edit_source
from patch_v397_test import build
from patch_v493 import HERE, OUTPUT as BASE


BASE_SHA = '8a041ba0430f6d91e68015ddac620f0961ccc82ed4ea1697c6a4153d1a54f3f7'
OUTPUT = HERE / 'game_v494.res'


def edit_runtime(source):
    source = edit_source(source, '     local formatted,is_elem=format_equip_affix_text_v329(body)\n',
                         """     local formatted,is_elem=format_equip_affix_text_v329(body)
     if is_laishi() then
      local crit=(formatted or body):match('^暴击伤害::?([+-]%d+%.?%d*)%%?$')
      if crit then formatted='暴击伤害:'..crit..'%' end
     end
""")
    for marker in ('[boot] v=1.493', '[save_ready] v=1.493', "' v=1.493 mode='",
                   '-- Guimeng v1.493 runtime helper', '[归梦战斗日志] v1.493'):
        source = edit_source(source, marker, marker.replace('1.493', '1.494'))
    return source


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build(parser.parse_args().out, base_path=BASE, base_sha=BASE_SHA, old=b'1.493', new=b'1.494',
          edit=edit_runtime)
