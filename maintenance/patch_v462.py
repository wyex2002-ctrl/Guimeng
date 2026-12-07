"""Keep ranged auto-repeat enabled during mouse and drag interactions."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v392 import HERE, edit_source
from patch_v397_test import build
from patch_v461 import OUTPUT as BASE

BASE_SHA = '036ceccb6d24714efcb7a32780b9450ff2d23a0621f562236a364a9975fffd6e'
OLD, NEW = b'1.461', b'1.462'
OUTPUT = HERE / 'game_v462.res'


def edit_runtime(source):
    for old in ('[boot] v=1.461', '[save_ready] v=1.461', "' v=1.461 mode='",
                '-- Guimeng v1.461 runtime helper'):
        source = edit_source(source, old, old.replace('1.461', '1.462'))
    source = edit_source(source, """   local focus=E.鼠标焦点事件对象
   local combat_focus=type(focus)=='table' and (focus.所属阵营=='敌方' or focus.所属阵营=='友方')
   local qmouse=G_ROOT.Q_鼠标
""", """   local qmouse=G_ROOT.Q_鼠标
   local mouse_busy=mouse or (qmouse and qmouse.被占用)
""")
    source = edit_source(source,
                         "   elseif mouse and (E.UI焦点 or (type(focus)=='table' and not combat_focus)) then reason='mouse_interaction'\n",
                         '')
    source = edit_source(source, "   elseif qmouse and qmouse.被占用 then reason='drag_item'\n", '')
    source = edit_source(source, '   if mouse or self.抵达目标点==false then clear_repeat_pending(self,state) end\n',
                         '   if mouse_busy or self.抵达目标点==false then clear_repeat_pending(self,state) end\n')
    return edit_source(source, 'or any or mouse or self.抵达目标点==false or state.elapsed<0.1',
                       'or any or mouse_busy or self.抵达目标点==false or state.elapsed<0.1')


def build_patch(output):
    build(output,base_path=BASE,base_sha=BASE_SHA,old=OLD,new=NEW,edit=edit_runtime)


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=OUTPUT)
    build_patch(parser.parse_args().out)
