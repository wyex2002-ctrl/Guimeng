"""Package and verify the v1.361 player patch and private maintenance kit."""
import argparse
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import zipfile

from ac_build_secret import KEY_PATH_V361, SECRET_ENV_V361, load_hex_build_secret
from package_v359 import OUTPUT, ROOT, W, describe
from patch_v361 import BASE_RESOURCE, BUILD_REPORT, RESOURCE, VERSION
from test_v361 import verify_archive


def package(runtime_path=None):
    build = json.loads(BUILD_REPORT.read_text(encoding='utf-8'))
    manifest = json.loads((W / 'manifest.json').read_text(encoding='utf-8'))
    note = ROOT / '使用说明_玩家版.txt'
    digest = describe(RESOURCE)['sha256']
    assert build['sha256'] == manifest['latest_sha256'] == digest
    assert describe(BASE_RESOURCE)['sha256'] == build['base_sha256']
    assert note.read_text(encoding='utf-8-sig') == (ROOT / 'docs/玩家版说明_基础版.txt').read_text(encoding='utf-8')
    key = load_hex_build_secret(KEY_PATH_V361, SECRET_ENV_V361, VERSION)

    OUTPUT.mkdir(mode=0o700, exist_ok=True)
    player = OUTPUT / 'Guimeng_v1.361_patch.zip'
    kit = OUTPUT / 'Guimeng_v1.361_private_maintenance.zip'
    with TemporaryDirectory(dir=OUTPUT) as staging:
        staged_player = Path(staging) / player.name
        staged_kit = Path(staging) / kit.name
        with zipfile.ZipFile(staged_player, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
            archive.write(RESOURCE, 'Lib/game.res')
            archive.writestr('log/', '')
            archive.write(note, note.name)
        verify_archive(staged_player, runtime_path, key=key)

        required = manifest['package_files'] + manifest['release_inputs']
        missing = [name for name in required if not (ROOT / name).is_file()]
        assert not missing, missing
        names = dict.fromkeys(required + manifest['generated_reports'])
        config = KEY_PATH_V361.relative_to(ROOT).as_posix()
        with zipfile.ZipFile(staged_kit, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
            for name in names:
                if (ROOT / name).is_file():
                    archive.write(ROOT / name, name)
            info = zipfile.ZipInfo(config)
            info.create_system = 3
            info.external_attr = 0o100600 << 16
            archive.writestr(info, key + b'\n')
        with zipfile.ZipFile(staged_kit) as archive:
            assert archive.testzip() is None
            assert archive.read(config).rstrip(b'\r\n') == key
            assert hashlib.sha256(archive.read('maintenance/game_v359.res')).hexdigest() == build['base_sha256']
        staged_kit.chmod(0o600)
        staged_kit.replace(kit)
        staged_player.replace(player)
    print(json.dumps({'resource_sha256': digest, 'packages': [describe(player), describe(kit)]}, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runtime', type=Path)
    args = parser.parse_args()
    package(args.runtime)
