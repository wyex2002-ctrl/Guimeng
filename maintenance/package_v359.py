"""Build the player ZIP and the reproducible v1.359 maintenance kit."""
import hashlib
import json
from pathlib import Path
import zipfile

W = Path(__file__).resolve().parent
ROOT = W.parent
OUTPUT = W / 'deliverables'


def describe(path):
    data = path.read_bytes()
    return {'name': path.name, 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}


def package():
    resource = W / 'game_v359.res'
    resource_hash = describe(resource)['sha256']
    reports = ROOT / 'docs/reports'
    build = json.loads((reports / 'build_v359.json').read_text(encoding='utf-8'))
    validation = json.loads((reports / 'validation_v359.json').read_text(encoding='utf-8'))
    assert validation['all_passed'] and build['version'] == validation['version'] == 'v1.359'
    assert resource_hash == build['sha256'] == validation['sha256']
    manifest = json.loads((W / 'manifest.json').read_text(encoding='utf-8'))
    assert manifest['latest_sha256'] == resource_hash
    source = W / 'game_v358.res'
    assert describe(source)['sha256'] == build['base_sha256']
    note = ROOT / '使用说明_玩家版.txt'
    assert note.read_text(encoding='utf-8-sig') == (ROOT / 'docs/玩家版说明_基础版.txt').read_text(encoding='utf-8')

    OUTPUT.mkdir(exist_ok=True)
    player = OUTPUT / 'Guimeng_v1.359_patch.zip'
    kit = OUTPUT / 'Guimeng_v1.359_maintenance.zip'
    with zipfile.ZipFile(player, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        archive.write(resource, 'Lib/game.res')
        archive.writestr('log/', '')
        archive.write(note, note.name)
    with zipfile.ZipFile(kit, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        # Some older reports are generated locally and only their archived copy
        # is tracked. Include every available item and the required build base.
        names = dict.fromkeys(manifest['package_files'] + manifest['generated_reports'] + manifest['release_inputs'])
        missing = [name for name in manifest['package_files'] + manifest['release_inputs'] if not (ROOT / name).is_file()]
        assert not missing, missing
        for name in names:
            if (ROOT / name).is_file():
                archive.write(ROOT / name, name)
    with zipfile.ZipFile(player) as archive:
        assert archive.testzip() is None
        assert hashlib.sha256(archive.read('Lib/game.res')).hexdigest() == resource_hash
    with zipfile.ZipFile(kit) as archive:
        assert archive.testzip() is None
        assert hashlib.sha256(archive.read('maintenance/game_v358.res')).hexdigest() == build['base_sha256']
    checksums = {'resource_sha256': resource_hash, 'packages': [describe(player), describe(kit)]}
    (OUTPUT / 'checksums_v359.json').write_text(json.dumps(checksums, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(checksums, indent=2))


if __name__ == '__main__':
    package()
