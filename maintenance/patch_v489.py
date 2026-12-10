"""Use the same name-only text for Laishi coins at creation and redraw."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v139 import abc, ad, gcid
from patch_v201 import set_string
from patch_v392 import edit_source
from patch_v397_test import build
from patch_v417 import checked_splice
from patch_v488 import HERE, OUTPUT as BASE


BASE_SHA = 'b2eb5b83a7fa1d7fe7768472d7f8be8f2fccf78fc9c6cfa3f752d13730b0e15b'
OLD, NEW = b'1.488', b'1.489'
OUTPUT = HERE / 'game_v489.res'
COIN_LABEL = '__gm_ground_coin_label_v489'
REDRAW = "local label=o['名称标签'];local title=(o['数量']>1) and string.format('%s(%d)',orig['显示名'],o['数量']) or orig['显示名']"


def patch_ground(ground):
    p = ground.protos[1]
    pc = 441
    assert p.bc[pc] == ad('GGET', 6, gcid(p, 'Q_文字'))
    text = gcid(p, '显示内容')
    assert p.bc[pc + 2] == abc('TGETS', 7, 0, text)
    # Final text is set before the original width, height and title calls.
    code = [ad('GGET', 6, gcid(p, COIN_LABEL)), ad('ISF', 0, 6), 0,
            abc('TGETS', 7, 0, gcid(p, '物品')), abc('CALL', 6, 2, 2),
            ad('ISEQP', 6, 0), 0, abc('TSETS', 6, 0, text), p.bc[pc]]
    checked_splice(ground, 1, {pc: code}, [(pc, 2, (pc, 8), 6), (pc, 6, (pc, 8), 6)])


def redraw_coin_name(source, env):
    line, = (line for line in source.splitlines() if REDRAW.encode('gbk') in line)
    indent = line[:len(line) - len(line.lstrip())].decode('ascii')
    return edit_source(source, REDRAW,
                       f"local coin_label={env}.{COIN_LABEL}\n{indent}local label=o['名称标签']\n"
                       f"{indent}local title=(coin_label and coin_label(orig)) or ((o['数量']>1) and "
                       "string.format('%s(%d)',orig['显示名'],o['数量']) or orig['显示名'])")


def patch_system(system):
    p = system.protos[428]
    slot, = (i for i in range(p.nkgc) if isinstance(p.gc(i), bytes) and REDRAW.encode('gbk') in p.gc(i))
    set_string(p, slot, redraw_coin_name(p.gc(slot), '_G'))


def edit_runtime(source):
    source = edit_source(source, ' local function reset_returns()\n',
                         f' G_ROOT.{COIN_LABEL}=function(item)\n'
                         "  if coin_items[item.名称] and is_laishi() then return '金币' end\n"
                         ' end\n local function reset_returns()\n')
    source = redraw_coin_name(source, 'G_ROOT')
    for marker in ('[boot] v=1.488', '[save_ready] v=1.488', "' v=1.488 mode='",
                   '-- Guimeng v1.488 runtime helper', '[归梦战斗日志] v1.488'):
        source = edit_source(source, marker, marker.replace('1.488', '1.489'))
    return source


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    args = parser.parse_args()
    build(args.out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW,
          edit=edit_runtime, edit_system=patch_system, edit_native={76: patch_ground})
