"""Allow two independently toggled ranged auto-repeat hotkeys."""

from argparse import ArgumentParser
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from ljtool import Dump, Proto
from patch_v392 import HERE, edit_source
from patch_v397_test import build
from patch_v460 import OUTPUT as BASE

BASE_SHA = 'cde7ee59a5bc1094ca4d7b86af866cc8e396eee5e7c3bc11ba45cbf9726e277b'
OLD, NEW = b'1.460', b'1.461'
OUTPUT = HERE / 'game_v461.res'
BORDER = 12


def edit_runtime(source):
    for old in ('[boot] v=1.460', '[save_ready] v=1.460', "' v=1.460 mode='",
                '-- Guimeng v1.460 runtime helper'):
        source = edit_source(source, old, old.replace('1.460', '1.461'))
    begin = b'  local function repeat_control_v335(self,mode,tag,message)\n'
    end = b'  repeat_state_v335.wrapped_fn=repeat_control_v335\n'
    assert source.count(begin) == source.count(end) == 1
    left, right = source.index(begin), source.index(end)
    assert left < right
    fragment = (HERE/'repeat_dual_v461.lua').read_text(encoding='utf-8-sig').encode('gbk')
    return source[:left]+fragment+source[right:]


def compile_border(runtime):
    original = (HERE/'repeat_border_v231.lua').read_text(encoding='utf-8-sig').encode('gbk')
    anchor = "    if not state or not state.active then return end\n"
    source = edit_source(original, anchor,
                         "    if state and state.slots then state = state.slots[self.快捷键] end\n" + anchor)
    with TemporaryDirectory(prefix='guimeng-repeat-border-v461-') as folder:
        work = Path(folder)
        (work/'border.lua').write_bytes(source)
        (work/'compile.lua').write_text(
            """local helper=assert(loadfile('border.lua'))()
local file=assert(io.open('border.ljbc','wb'))
file:write(string.dump(helper))
file:close()
""", encoding='ascii')
        run([str(runtime),'compile.lua'],cwd=work,check=True)
        compiled=Dump((work/'border.ljbc').read_bytes())
    assert len(compiled.protos)==1 and compiled.protos[0].nuv==0 and compiled.protos[0].params==2
    return compiled.protos[0]


def build_patch(output,runtime):
    helper=compile_border(runtime)

    def edit_slots(module):
        old=Dump((HERE/'repeat_border_v231.ljbc').read_bytes())
        assert len(old.protos)==1 and module.protos[BORDER].raw==old.protos[0].raw
        module.protos[BORDER]=Proto(helper.raw,BORDER)

    build(output,base_path=BASE,base_sha=BASE_SHA,old=OLD,new=NEW,edit=edit_runtime,
          edit_native={36:edit_slots})


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--runtime',type=Path,required=True)
    parser.add_argument('--out',type=Path,default=OUTPUT)
    args=parser.parse_args()
    build_patch(args.out,args.runtime.resolve())
