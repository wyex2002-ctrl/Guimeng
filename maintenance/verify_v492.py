"""Verify the released entry points with temporary save slots and real Win32 lock handles."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v139 import ad, jump
from patch_v492 import BASE, BASE_SHA, HERE, OUTPUT
from test_v375 import embedded


WAL_ROLE_CLOSE_CASE = """
local leaving,next_role,next_clock,_,_,client=reopen()
local state=leaving.__gm_wal_state_v343
state.role_path=path:lower()
disk.holds=true
update(leaving,next_role,next_clock,1000,4)
local before_close=disk.data_closes or 0
client.底部窗口={可视=false}
client.人物窗口={可视=true}
frame(leaving)
assert(state.role_path==nil and state.path_locks[path:lower()] and not state.job)
disk.holds=false
frame(leaving)
assert(state.path_locks[path:lower()]==nil and disk.data_closes==before_close+1)
print('PASS returning to role selection cancels pending I/O before releasing both handles')
"""


def verify(candidate, runtime, version='1.492', restore_order=False, native_save=False,
           expected_modules=(12, 14)):
    old, previous, _, old_runtime = embedded(BASE, '1.491')
    data, outer, modules, source = embedded(candidate, version)
    assert sha256(old).hexdigest() == BASE_SHA
    assert tuple(i for i in range(outer.protos[0].nkgc)
                 if outer.protos[0].gc(i) != previous.protos[0].gc(i)) == expected_modules
    system, database = modules[14], modules[12]
    sys_tree, db_tree = trees(system), trees(database)
    writer, loader = system.protos[253], system.protos[256]
    assert len(loader.bc) == 1366
    fixtures = {
        'old.res': old, 'old.lua': old_runtime, 'new.res': data, 'new.lua': source,
        'database.ljbc': database.raw, 'system.ljbc': system.raw,
        'confirm.ljbc': standalone(database, db_tree, 191),
        'save_dispatch.ljbc': standalone(database, db_tree, 182),
        'exit.ljbc': standalone(system, sys_tree, 99),
        'writer.ljbc': standalone(system, sys_tree, 253, {0: jump(0, 616, writer.frame)}, writer.frame),
        'load_begin.ljbc': standalone(system, sys_tree, 256, {
            0: jump(0, 1210, loader.frame), 1222: ad('KPRI', 3, 2), 1223: ad('RET1', 3, 2),
        }),
        'load_finish.ljbc': standalone(system, sys_tree, 256, {
            0: jump(0, 1350, loader.frame), 1358: ad('RET0', 0, 1),
        }),
        'restore_stack.ljbc': standalone(system, sys_tree, 487, {86: ad('KPRI', 5, 2), 87: ad('RET1', 5, 2)}),
    }
    base_boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
    base_boot = base_boot.replace('function() return exits end\nend', 'function() return exits end,E\nend')
    disk, wal_cases = (HERE / 'v379/regression_dual.lua').read_text(encoding='utf-8-sig').split('-- run cases --', 1)
    disk = disk.replace('CloseHandle=function(h) handles[id(h)]=nil return 1 end,',
                        "CloseHandle=function(h)\n"
                        "   local f=handles[id(h)]\n"
                        "   if f and f.path and f.path:match('%.wal%.[ab]$') then\n"
                        "    disk.data_closes=(disk.data_closes or 0)+1\n   end\n"
                        "   handles[id(h)]=nil return 1\n  end,")
    wal_boot = base_boot.replace('local files={}\n', 'local files={}\n' + disk)
    wal_boot = wal_boot.replace('return {QueryPerformanceCounter=handle.QueryPerformanceCounter,\n'
                                '            QueryPerformanceFrequency=handle.QueryPerformanceFrequency}',
                                'return fake_kernel(handle)')
    wal_boot = wal_boot.replace('   CreateFileA=function() return {} end,',
                                '   CreateFileA=function() return {} end,\n   CloseHandle=function() return 1 end,')
    boot = base_boot.replace('GameDate/归梦_1.dat', 'GameDate/player_1.dat')
    boot = boot.replace(' local api_ffi=setmetatable({', " local win=ffi.load('kernel32')\n local api_ffi=setmetatable({")
    boot = boot.replace('   CreateFileA=function() return {} end,',
                        '   CreateFileA=function(...) return win.CreateFileA(...) end,\n'
                        '   CloseHandle=function(...) return win.CloseHandle(...) end,\n'
                        '   GetLastError=function() return win.GetLastError() end,')
    boot = boot.replace('  cast=function(name,value) return value end,', '  cast=ffi.cast,')
    boot = boot.replace(' local S={Hero=', ' local S={Game_State=1,Hero=')
    cases = (HERE / 'persistence_regression_v492.lua').read_text(encoding='utf-8-sig')
    result = {'version': f'v{version}', 'sha256': sha256(data).hexdigest(), 'base_sha256': BASE_SHA,
              'runtime_modes': {}}
    for mode, jit in [('normal', 'jit.off()'), ('hot', 'require("jit.opt").start("hotloop=1","hotexit=1")')]:
        with TemporaryDirectory(prefix='guimeng-v492-') as directory:
            work = Path(directory)
            (work / 'GameDate').mkdir()
            for name, payload in fixtures.items():
                (work / name).write_bytes(payload)
            init = "assert(loadfile('database.ljbc')); assert(loadfile('system.ljbc'))\n"
            init += f'local check_restore_order={str(restore_order).lower()}\n'
            init += f'local check_native_save={str(native_save).lower()}\n'
            (work / 'verify.lua').write_bytes((jit + '\n' + init + boot + '\n' + cases).encode('gbk'))
            checked = run([str(runtime.resolve()), 'verify.lua'], cwd=work, capture_output=True, timeout=45)
            details = (checked.stdout + checked.stderr).decode('gbk', 'replace').strip()
            print(mode, details)
            assert checked.returncode == 0 and 'GUIMENG_V492_PASS' in details, details
            (work / 'verify_wal.lua').write_bytes((jit + '\n' + wal_boot + '\n' + wal_cases + WAL_ROLE_CLOSE_CASE).encode('gbk'))
            checked = run([str(runtime.resolve()), 'verify_wal.lua'], cwd=work, capture_output=True, timeout=45)
            wal_details = (checked.stdout + checked.stderr).decode('gbk', 'replace').strip()
            print(mode, wal_details)
            assert checked.returncode == 0 and 'releasing both handles' in wal_details, wal_details
            result['runtime_modes'][mode] = [*details.splitlines(), *wal_details.splitlines()]
    result['all_passed'] = True
    return result


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--runtime', type=Path, default=HERE / 'native_work/v372-client/lua20_runner.exe')
    parser.add_argument('--report', type=Path)
    parser.add_argument('--version', default='1.492')
    parser.add_argument('--restore-order', action='store_true')
    parser.add_argument('--native-save', action='store_true')
    args = parser.parse_args()
    version = tuple(map(int, args.version.split('.')))
    report = verify(args.resource, args.runtime, args.version, args.restore_order or version >= (1, 493),
                    args.native_save or version >= (1, 495))
    if args.report:
        args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
