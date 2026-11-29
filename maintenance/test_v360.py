"""Verify new saves and confirm the retired key is rejected."""
import hashlib
import json

from lua51_eval import LuaTable, syntax_check
from native_test_utils import trees
from patch_v139 import W
from patch_v359 import MODULES
from patch_v360 import BASE_SHA
from resource_tools import decode
from test_v344 import assert_luajit20_local_limits
from test_v355 import _make_ac_env
from test_v358 import test_single_file_embedded_dat_and_3s_wal


def get_runtime(module, version):
    marker = f'-- Guimeng v{version} runtime helper'.encode('ascii')
    value, = (raw for raw in module.protos[781].strings() if raw.startswith(marker))
    return value.decode('gbk')


def check_old_key(older, current):
    old_files, path, base = test_single_file_embedded_dat_and_3s_wal(
        older, patch_version='1.359', check_legacy_sidecar=False)
    older_env = _make_ac_env(older, enable_ac=True)
    current_env = _make_ac_env(current, enable_ac=True)
    old_api = older_env['S']['__gm_ac_api_v355']
    new_state, files = current_env['S'], current_env['vfs']
    new_api = new_state['__gm_ac_api_v355']
    old_dat = old_files[path]
    assert new_state['__gm_dat_unwrap_v358'](path, old_dat, False) == (None, True)

    legacy_path = 'GameDate/归梦_2.dat'
    legacy_dat = base + 'LEGACY_SAVE_FIXTUREa'
    files[legacy_path] = legacy_dat
    files[legacy_path + '.ac2'] = old_api['build_dat2_manifest']('legacy_role', 2, base, 1)
    assert new_state['__gm_dat_unwrap_v358'](legacy_path, legacy_dat, False) == (None, True)

    old_header, _ = old_files[path + '.wal'].split('\n', 1)
    assert new_api['verify_wal2_header'](old_header, None, None, None, None) == (False, 'E_WAL_HDR_SIG')
    files[path] = new_state['__gm_dat_wrap_v358'](path, base + 'CURRENT_SAVE_FIXTUREa')
    files[path + '.wal'] = old_files[path + '.wal']
    assert new_state['__gm_wal_try_load_v343'](path, base, False) == (None, False)
    assert files[path + '.wal'] == old_files[path + '.wal']

    item = LuaTable({'名称': '木剑', '分类': '装备', '最大破坏': 5})
    old_api['sign_item'](item)
    assert old_api['verify_item'](item) is True
    assert new_api['verify_item'](item) == (False, 'E_ITEM_SIG_MISMATCH')
    fresh_item = LuaTable({'名称': '木剑', '分类': '装备', '最大破坏': 5})
    new_api['sign_item'](fresh_item)
    assert new_api['verify_item'](fresh_item) is True
    print('[PASS] Retired key rejected for .dat, .ac2, WAL and equipment')


def main():
    before = (W / 'game_v359.res').read_bytes()
    after = (W / 'game_v360.res').read_bytes()
    assert hashlib.sha256(before).hexdigest() == BASE_SHA
    old_outer, old = decode(before, MODULES)
    new_outer, new = decode(after, MODULES)
    assert all(old_outer.protos[0].gc(i) == new_outer.protos[0].gc(i)
               for i in range(old_outer.protos[0].nkgc) if i not in MODULES)
    for key in MODULES:
        assert new[key].rebuild() == new[key].raw
        trees(new[key])
        assert len(old[key].protos) == len(new[key].protos)
    for index in (99, 253, 256):
        assert old[14].protos[index].raw == new[14].protos[index].raw
    for index in (76, 22232):
        assert '烧心版 1.360'.encode('gbk') in new[12].protos[index].strings()
    runtime = get_runtime(new[14], '1.360')
    assert runtime == (W / 'runtime_v360_built.lua').read_text(encoding='utf-8')
    syntax_check(runtime)
    assert_luajit20_local_limits(runtime)
    check_old_key(get_runtime(old[14], '1.359'), runtime)
    test_single_file_embedded_dat_and_3s_wal(runtime, patch_version='1.360', check_legacy_sidecar=False)
    report = {
        'version': 'v1.360', 'all_passed': True, 'sha256': hashlib.sha256(after).hexdigest(),
        'checks': ['save_and_exit_bytecode_unchanged', 'old_dat_and_ac2_rejected',
                   'old_wal_rejected', 'old_item_rejected', 'new_item_verified',
                   'new_save_roundtrip_and_3s_wal_recovery', 'window_version'],
        'windows_in_game_tested': False,
    }
    (W.parent / 'docs/reports/validation_v360.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print('PASS v1.360', report['sha256'])


if __name__ == '__main__':
    main()
