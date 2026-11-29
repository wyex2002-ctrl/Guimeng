"""Regress a failed header, existing saves and forced-termination recovery."""
import hashlib
import json
import subprocess

from lua51_eval import LuaTable, syntax_check
from native_test_utils import standalone, trees
from patch_v139 import ad, jump
from patch_v359 import BASE_SHA, MODULES, W, WRAP_START
from resource_tools import decode
from runtime import ensure_runtime
from test_v344 import assert_luajit20_local_limits
from test_v355 import _make_ac_env
from test_v358 import extract_runtime_v358, test_single_file_embedded_dat_and_3s_wal

SAVE_PATH = 'GameDate/归梦_1.dat'
OLD_BYTES = 'ABCDEF0123456789ABCDEF01TEST_PREVIOUS_VALID_BODYa'
NEW_BYTES = '11223344556677889900AABBTEST_NEW_VALID_BODYa'


def test_runtime(previous_runtime, updated_runtime):
    old = _make_ac_env(previous_runtime, enable_ac=True)
    signed_v358 = old['S']['__gm_dat_wrap_v358'](SAVE_PATH, OLD_BYTES)
    env = _make_ac_env(updated_runtime, enable_ac=True)
    server, disk = env['S'], env['vfs']
    disk[SAVE_PATH] = signed_v358
    disk[SAVE_PATH + '.wal'] = 'previous journal'
    assert server['__gm_dat_unwrap_v358'](SAVE_PATH, signed_v358, False) == (OLD_BYTES, False)
    assert server['__gm_dat_unwrap_v358'](SAVE_PATH, OLD_BYTES, False) == (None, True)
    assert server['__gm_dat_wrap_v358'](SAVE_PATH, NEW_BYTES).startswith('GMDAT2|2|1.359|')

    toast = []
    env['U'].rawset('托管显示', LuaTable({'屏幕提示': lambda message, *_: toast.append(message)}))
    ac = server['__gm_ac_api_v355']
    for bad in [None, False, '', NEW_BYTES]:
        ac.rawset('wrap_dat_bytes', lambda *_: bad)
        assert not server['__gm_dat_wrap_v358'](SAVE_PATH, NEW_BYTES), repr(bad)
    # A signing error caught by pcall must take the same branch as a nil result.
    def signing_failed(*_):
        raise RuntimeError('test: header generation failed')
    ac.rawset('wrap_dat_bytes', signing_failed)
    assert not server['__gm_dat_wrap_v358'](SAVE_PATH, NEW_BYTES)
    ac.rawset('wrap_dat_bytes', None)
    assert not server['__gm_dat_wrap_v358'](SAVE_PATH, NEW_BYTES)
    assert len(toast) == 6 and all('原存档已保留' in msg for msg in toast)
    assert 'E_DAT_HEADER_WRITE_ABORT' in disk['log/gm_ac.log']
    assert disk[SAVE_PATH] == signed_v358 and disk[SAVE_PATH + '.wal'] == 'previous journal'
    assert server['__gm_dat_wrap_v358']('GameDate/归梦_Q_1.dat', NEW_BYTES) == NEW_BYTES
    env['U'].rawset('版本选择', '前尘忆梦')
    assert server['__gm_dat_wrap_v358'](SAVE_PATH, NEW_BYTES) == NEW_BYTES


def test_native_writer(before, after):
    work = W / 'native_work' / 'v359'
    work.mkdir(parents=True, exist_ok=True)
    for label, dump in (('before', before), ('after', after)):
        # Enter the actual save tail with the serialized data already in R36.
        segment = standalone(dump, trees(dump), 253,
                             {0: ad('MOV', 36, 1), 1: jump(1, WRAP_START, 38)})
        (work / (label + '.ljbc')).write_bytes(segment)
    lua = """
local target = 'GameDate/归梦_1.dat'
local disk, calls, cleanup
local S = {__gm_wal_after_vanilla_save_v345 = function() cleanup = cleanup + 1 end}
local env = {核心 = {写到文件 = function(path, data)
    calls = calls + 1
    disk[path] = data
    return true
end}}
local function load(which)
    local fn = assert(loadfile(which .. '.ljbc'))
    assert(debug.setupvalue(fn, 1, S))
    return setfenv(fn, env)
end
local function reset()
    disk, calls, cleanup = {[target] = 'good dat', [target .. '.wal'] = 'good wal'}, 0, 0
end
local before, after = load('before'), load('after')
reset()
S.__gm_dat_wrap_v358 = function() return nil end
assert(before(target, 'bare data'))
assert(calls == 1 and disk[target] == 'bare data')
for _, wrapper in ipairs({
    function() return nil end,
    function() return false end,
    false,
}) do
    reset()
    S.__gm_dat_wrap_v358 = wrapper
    assert(after(target, 'bare data') == false)
    assert(calls == 0 and cleanup == 0)
    assert(disk[target] == 'good dat' and disk[target .. '.wal'] == 'good wal')
end
reset()
S.__gm_dat_wrap_v358 = function(path, raw)
    assert(path == target and raw == 'bare data')
    return 'signed data'
end
assert(after(target, 'bare data'))
assert(calls == 1 and cleanup == 1 and disk[target] == 'signed data')
print('LuaJIT 2.0 native write and failure gates passed')
"""
    (work / 'writer.lua').write_bytes(lua.encode('gbk'))
    subprocess.run([str(ensure_runtime()), 'writer.lua'], cwd=work, check=True)


def main():
    base = (W / 'game_v358.res').read_bytes()
    binary = (W / 'game_v359.res').read_bytes()
    assert hashlib.sha256(base).hexdigest() == BASE_SHA
    out_hash = hashlib.sha256(binary).hexdigest()
    old_outer, old = decode(base, MODULES)
    new_outer, new = decode(binary, MODULES)
    assert [i for i in range(old_outer.protos[0].nkgc)
            if old_outer.protos[0].gc(i) != new_outer.protos[0].gc(i)] == list(MODULES)
    for module in new.values():
        assert module.rebuild() == module.raw
        trees(module)
    for number in (76, 22232):
        assert '烧心版 1.359'.encode('gbk') in new[12].protos[number].strings()
    runtime, = (value.decode('gbk') for value in new[14].protos[781].strings()
                if value.startswith(b'-- Guimeng v1.359 runtime helper'))
    assert runtime == (W / 'runtime_v359_built.lua').read_text(encoding='utf-8')
    syntax_check(runtime)
    assert_luajit20_local_limits(runtime)
    test_native_writer(old[14], new[14])
    test_runtime(extract_runtime_v358(old[14]), runtime)
    test_single_file_embedded_dat_and_3s_wal(runtime, patch_version='1.359')
    report = {
        'version': 'v1.359', 'all_passed': True, 'sha256': out_hash,
        'checks': ['native_write_gate_and_cleanup', 'header_failure_and_retry_compatibility',
                   'v358_dat_read_and_old_save_rejection', 'v355_v357_import_and_3s_wal_recovery',
                   'branch_isolation_and_window_version'],
        'windows_in_game_tested': False,
    }
    (W.parent / 'docs/reports/validation_v359.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print('PASS v1.359', out_hash)


if __name__ == '__main__':
    main()
