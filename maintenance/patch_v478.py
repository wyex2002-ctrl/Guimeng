"""Explain non-finite pierce thresholds in the combat log without changing hits."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v392 import edit_source
from patch_v397_test import build
from patch_v477 import HERE, OUTPUT as BASE


BASE_SHA = '53bc750ad5058d579022f66daa0764cc1ef73bc8b7262619db8fbafb874303af'
OLD, NEW = b'1.477', b'1.478'
OUTPUT = HERE / 'game_v478.res'


def edit_runtime(source):
    source = edit_source(source,
        "   hit.pierce_roll,hit.pierce_threshold,hit.pierce_resist=a,string.format('%.17g',b),c\n"
        "   hit.pierce_comparison=a>=b and '未触发' or '触发'\n",
        "   hit.pierce_roll,hit.pierce_resist=a,c\n"
        "   hit.pierce_threshold=b~=b and 'NaN' or string.format('%.17g',b)\n"
        "   hit.pierce_note=nil\n"
        "   if finite(b) then\n"
        "    hit.pierce_comparison=a>=b and '未触发' or '触发'\n"
        "   else\n"
        "    hit.pierce_comparison='阈值无效'\n"
        "    hit.pierce_note=b~=b and c==0 and '破防公式出现0÷0，实际结果见破防字段'\n"
        "     or '破防公式得到非有限阈值，实际结果见破防字段'\n"
        "   end\n")
    source = edit_source(source, "'掷点判定',hit.pierce_comparison,\n",
                         "'掷点判定',hit.pierce_comparison,'判定说明',hit.pierce_note,\n")
    for marker in ('[boot] v=1.477', '[save_ready] v=1.477', "' v=1.477 mode='",
                   '-- Guimeng v1.477 runtime helper', '[归梦战斗日志] v1.477'):
        source = edit_source(source, marker, marker.replace('1.477', '1.478'))
    return source


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build(parser.parse_args().out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW, edit=edit_runtime)
