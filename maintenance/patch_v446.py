"""Use the player's manual run speed for Laishi auto-battle routes."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v392 import HERE, edit_source
from patch_v397_test import build
from patch_v445 import OUTPUT as BASE


BASE_SHA = '95c77b8c633f44956ba9fcc68663731296ff1ff0c1d5972ca290e4c1ec15cd39'
OLD, NEW = b'1.445', b'1.446'
OUTPUT = HERE / 'game_v446.res'


def edit_runtime(source):
    source = edit_source(source,
        ' local function start_route(hero,point,ctx,reach)\n'
        '  local route=state.route\n'
        '  if route and hero.自动寻路==route.path and route.goal==ctx.goal then return true end',
        ' local function start_route(hero,point,ctx,reach)\n'
        '  -- Match manual right-click movement in m26/25 and m26/36.\n'
        '  local speed=hero.右键速度*hero.本次移动速度倍数/10\n'
        '  local route=state.route\n'
        '  if route and hero.自动寻路==route.path and route.goal==ctx.goal then\n'
        '   hero.键盘移动速度=speed\n'
        '   return true\n'
        '  end')
    source = edit_source(source,
        "  hero.键盘动作,hero.键盘移动帧率='跑动',10\n"
        '  -- Native m12/201 supplies speed * 200; m26/34 stores it divided by 10.\n'
        '  hero.键盘移动速度=(tonumber(hero.属性.移动速度) or 5)*20',
        "  hero.键盘动作,hero.键盘移动帧率=hero.主角配置.右键动作,10\n"
        '  hero.键盘移动速度=speed')
    for marker in ('boot', 'save_ready'):
        source = edit_source(source, f'[{marker}] v={OLD.decode()}', f'[{marker}] v={NEW.decode()}')
    return edit_source(source, '-- Guimeng v1.445 runtime helper', '-- Guimeng v1.446 runtime helper')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    args = parser.parse_args()
    build(args.out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW, edit=edit_runtime)
