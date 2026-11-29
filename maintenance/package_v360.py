"""Make the player patch and an owner-only maintenance kit for v1.360."""
import hashlib
import json
import zipfile

from ac_build_secret import ROTATED_KEY_PATH, load_rotated_build_secret
from package_v359 import OUTPUT, ROOT, W, describe


def package():
    build = json.loads((ROOT / 'docs/reports/build_v360.json').read_text(encoding='utf-8'))
    validation = json.loads((ROOT / 'docs/reports/validation_v360.json').read_text(encoding='utf-8'))
    manifest = json.loads((W / 'manifest.json').read_text(encoding='utf-8'))
    resource = W / 'game_v360.res'
    base = W / 'game_v359.res'
    note = ROOT / '使用说明_玩家版.txt'
    digest = describe(resource)['sha256']
    assert build['sha256'] == validation['sha256'] == manifest['latest_sha256'] == digest
    assert validation['all_passed'] and describe(base)['sha256'] == build['base_sha256']
    assert note.read_text(encoding='utf-8-sig') == (ROOT / 'docs/玩家版说明_基础版.txt').read_text(encoding='utf-8')
    key = load_rotated_build_secret()
    assert ROTATED_KEY_PATH.read_bytes().rstrip(b'\r\n') == key

    OUTPUT.mkdir(exist_ok=True)
    player = OUTPUT / 'Guimeng_v1.360_patch.zip'
    kit = OUTPUT / 'Guimeng_v1.360_private_maintenance.zip'
    with zipfile.ZipFile(player, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        archive.write(resource, 'Lib/game.res')
        archive.writestr('log/', '')
        archive.write(note, note.name)
    required = manifest['package_files'] + manifest['release_inputs']
    assert all((ROOT / name).is_file() for name in required)
    names = dict.fromkeys(required + manifest['generated_reports'])
    config = ROTATED_KEY_PATH.relative_to(ROOT).as_posix()
    with zipfile.ZipFile(kit, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name in names:
            if (ROOT / name).is_file():
                archive.write(ROOT / name, name)
        archive.write(ROTATED_KEY_PATH, config)
    with zipfile.ZipFile(player) as archive:
        assert archive.testzip() is None
        assert hashlib.sha256(archive.read('Lib/game.res')).hexdigest() == digest
    with zipfile.ZipFile(kit) as archive:
        assert archive.testzip() is None
        assert archive.read(config).rstrip(b'\r\n') == key
        assert hashlib.sha256(archive.read('maintenance/game_v359.res')).hexdigest() == build['base_sha256']
    print(json.dumps({'resource_sha256': digest, 'packages': [describe(player), describe(kit)]}, indent=2))


if __name__ == '__main__':
    package()
