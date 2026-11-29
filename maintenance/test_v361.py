"""Verify the v1.361 resource extracted from the player ZIP."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import zipfile

from ac_build_secret import KEY_PATH_V361, SECRET_ENV_V361, load_hex_build_secret
from native_test_utils import trees
from patch_v359 import build_protected_runtime
from patch_v360 import BASE_SHA, MODULES
from patch_v361 import BASE_RESOURCE, BUILD_REPORT, VERSION
from resource_tools import decode
from runtime import ensure_runtime
from test_v355 import _make_ac_env
from test_v358 import test_single_file_embedded_dat_and_3s_wal
from test_v360 import check_old_key, get_runtime

VALIDATION_REPORT = BUILD_REPORT.with_name('validation_v361.json')


def check_new_character(runtime):
    disk, path, base_md5 = test_single_file_embedded_dat_and_3s_wal(
        runtime, patch_version=VERSION[1:], check_legacy_sidecar=False)
    recovered = _make_ac_env(runtime, enable_ac=True)
    server, reopened_disk = recovered['S'], recovered['vfs']
    reopened_disk[path] = disk[path]
    raw, rejected = server['__gm_dat_unwrap_v358'](path, reopened_disk[path], False)
    assert not rejected and raw == base_md5 + 'ENCRYPTED_BODY_SAMPLE_DATAa'
    assert server['__gm_wal_try_load_v343'](path, base_md5, False) == (None, False)

    # Reopen both files in a cold session, without the writer's in-memory state.
    recovered = _make_ac_env(runtime, enable_ac=True)
    recovered['vfs'].update({path: disk[path], path + '.wal': disk[path + '.wal']})
    server = recovered['S']
    assert server['__gm_dat_unwrap_v358'](path, disk[path], False) == (raw, False)
    snapshot, rejected = server['__gm_wal_try_load_v343'](path, base_md5, False)
    assert not rejected and snapshot.rawget(8).rawget('名称') == '单文件角色'
    assert snapshot.rawget(8).rawget('金币') == 250


def compile_runtime(source, runtime_path):
    executable = runtime_path.resolve() if runtime_path else ensure_runtime()
    # Suppress compiler output from the private embedded payload.
    result = subprocess.run(
        [str(executable), '-e',
         "assert(jit.version:match('^LuaJIT 2%.0%.')); assert(loadstring(io.read('*a'), '@game_runtime'))"],
        input=source.encode('gbk'), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    if result.returncode:
        raise RuntimeError('The packaged runtime failed compilation with official LuaJIT 2.0.')


def verify_archive(archive_path, runtime_path=None, *, key=None):
    if key is None:
        key = load_hex_build_secret(KEY_PATH_V361, SECRET_ENV_V361, VERSION)
    build = json.loads(BUILD_REPORT.read_text(encoding='utf-8'))
    with zipfile.ZipFile(archive_path) as archive:
        assert archive.testzip() is None
        assert set(archive.namelist()) == {'Lib/game.res', 'log/', '使用说明_玩家版.txt'}
        resource = archive.read('Lib/game.res')
    digest = hashlib.sha256(resource).hexdigest()
    base = BASE_RESOURCE.read_bytes()
    assert build['version'] == VERSION and digest == build['sha256']
    assert hashlib.sha256(base).hexdigest() == BASE_SHA

    old_outer, old = decode(base, MODULES)
    new_outer, new = decode(resource, MODULES)
    assert [i for i in range(old_outer.protos[0].nkgc)
            if old_outer.protos[0].gc(i) != new_outer.protos[0].gc(i)] == list(MODULES)
    for module_id, module in new.items():
        assert module.rebuild() == module.raw
        trees(module)
        assert len(module.protos) == len(old[module_id].protos)
        assert all(before.bc == after.bc for before, after in zip(old[module_id].protos, module.protos))
    assert all(old[14].protos[i].raw == new[14].protos[i].raw for i in (99, 253, 256))
    for i in (76, 22232):
        assert f'烧心版 {VERSION[1:]}'.encode('gbk') in new[12].protos[i].strings()

    runtime = get_runtime(new[14], VERSION[1:])
    if runtime != build_protected_runtime(old[12], key, VERSION[1:]):
        raise ValueError('The packaged resource and private build configuration differ.')
    compile_runtime(runtime, runtime_path)
    check_new_character(runtime)
    check_old_key(get_runtime(old[14], '1.359'), runtime)
    report = {
        'version': VERSION,
        'all_passed': True,
        'sha256': digest,
        'checks': [
            'player_zip_crc_and_resource_hash',
            'private_configuration_matches_packaged_runtime',
            'official_luajit_2_0_runtime_compile',
            'save_load_exit_bytecode_unchanged_and_window_version',
            'new_character_dat_save_and_cold_reload',
            'three_second_wal_recovery_in_fresh_session',
            'v359_dat_sidecar_wal_and_equipment_signatures_rejected',
        ],
        'save_test_environment': 'controlled game API and virtual filesystem',
        'windows_in_game_tested': False,
    }
    VALIDATION_REPORT.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'PASS {VERSION} packaged resource {digest}')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('--runtime', type=Path)
    args = parser.parse_args()
    verify_archive(args.archive, args.runtime)
