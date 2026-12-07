"""Resume the hero's idle animation after an offensive spell has settled."""

from argparse import ArgumentParser
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from bytecode_relocate import numeric_and_debug
from ljtool import Dump, Proto
from patch_v392 import HERE, edit_source
from patch_v397_test import build
from patch_v458 import OUTPUT as BASE

BASE_SHA = 'c88a90fb84c265c7cdf5183fc32d4cccfe51a963bf952da3022854289401ded4'
OLD, NEW = b'1.458', b'1.459'
OUTPUT = HERE / 'game_v459.res'
HELPER = 87


def edit_runtime(source):
    for old in ('[boot] v=1.458', '[save_ready] v=1.458', "' v=1.458 mode='",
                '-- Guimeng v1.458 runtime helper'):
        source = edit_source(source, old, old.replace('1.458', '1.459'))
    return source


def edit_helper(source):
    def edit(old, new):
        nonlocal source
        source = edit_source(source, old, new)

    edit("    if not state then return (mode == 'gate' or mode == 'direct_gate') and true or a end\n",
         "    if not state and (mode ~= 'advance' or self.当前状态 ~= 99 or not self.动画暂停) then\n"
         "        return (mode == 'gate' or mode == 'direct_gate') and true or a\n"
         "    end\n")
    edit('        -- Change only this hero\'s post-melee waiting presentation. Keep state\n',
         '        -- Resume the idle presentation without leaving recovery state. Keep state\n')
    edit('        if self.当前状态 == 99 and self.动画暂停 and not self.播放动作\n',
         '        local skill = not state and self.当前状态 == 99 and self.动画暂停 and self.当前技能\n'
         '        local spell = skill and skill.对象\n'
         '        if (state or (spell and spell.目标类型 == \'敌方\' and self.动作 == self.本次攻击动作))\n'
         '            and self.当前状态 == 99 and self.动画暂停 and not self.播放动作\n')
    edit('        if self.当前状态 ~= 3 and state.shadow and not state.ready and state.last ~= state.sequence then\n',
         '        if state and self.当前状态 ~= 3 and state.shadow and not state.ready and state.last ~= state.sequence then\n')
    return source


def compile_helpers(runtime):
    original = (HERE / 'melee_timing_v287.lua').read_text(encoding='utf-8-sig').encode('gbk')
    with TemporaryDirectory(prefix='guimeng-cast-pose-v459-') as folder:
        work = Path(folder)
        (work / 'original.lua').write_bytes(original)
        (work / 'fixed.lua').write_bytes(edit_helper(original))
        (work / 'compile.lua').write_text(
            """for _,name in ipairs({'original','fixed'}) do
 local helper=assert(loadfile(name..'.lua'))()
 local file=assert(io.open(name..'.ljbc','wb'))
 file:write(string.dump(helper))
 file:close()
end
""", encoding='ascii')
        run([str(runtime), 'compile.lua'], cwd=work, check=True)
        dumps = [Dump((work / (name + '.ljbc')).read_bytes()) for name in ('original', 'fixed')]
    assert all(len(d.protos) == 1 for d in dumps)
    return [d.protos[0] for d in dumps]


def build_patch(output, runtime):
    compiled_original, compiled_fixed = compile_helpers(runtime)

    def edit_hero(module):
        installed = module.protos[HELPER]
        # Compare the compiler output to the actual base before replacing a
        # shared helper. Debug source filenames are irrelevant to behavior.
        def constants(proto):
            for value in proto.kgc:
                if isinstance(value, tuple) and value[0] == 'table':
                    yield value[1], {key: item for key, item in value[2] if item is not None}
                else:
                    yield value

        for field in ('bc', 'uv', 'params', 'frame'):
            assert getattr(installed, field) == getattr(compiled_original, field), field
        assert list(constants(installed)) == list(constants(compiled_original))
        assert numeric_and_debug(installed)[0] == numeric_and_debug(compiled_original)[0]
        assert compiled_fixed.params == installed.params and compiled_fixed.uv == installed.uv
        module.protos[HELPER] = Proto(compiled_fixed.raw, HELPER)

    build(output, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW, edit=edit_runtime,
          edit_native={26: edit_hero})


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--runtime', type=Path, required=True)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    args = parser.parse_args()
    build_patch(args.out, args.runtime.resolve())
