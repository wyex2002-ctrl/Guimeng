"""Package the validated current resource and player notes for local delivery."""

import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import zipfile

from package_v359 import OUTPUT, ROOT, W


def package():
    manifest = json.loads((W / 'manifest.json').read_text(encoding='utf-8'))
    version = manifest['current_version']
    report_path = ROOT / 'docs/reports' / f"validation_{version.replace('v1.', 'v')}.json"
    report = json.loads(report_path.read_text(encoding='utf-8'))
    resource = (ROOT / manifest['game_res']).read_bytes()
    digest = hashlib.sha256(resource).hexdigest()
    if not (report['all_passed'] and report['version'] == version
            and digest == report['sha256'] == manifest['latest_sha256']):
        raise ValueError('The resource does not match the current validation report.')

    note = ROOT / '使用说明_玩家版.txt'
    notes = note.read_bytes()
    canonical = ROOT / 'docs/玩家版说明_基础版.txt'
    if note.read_text(encoding='utf-8-sig') != canonical.read_text(encoding='utf-8-sig'):
        raise ValueError('The player notes are out of sync.')

    OUTPUT.mkdir(mode=0o700, exist_ok=True)
    player = OUTPUT / f'归梦v2.26_魔改补丁_{version}.zip'
    with TemporaryDirectory(dir=OUTPUT) as staging:
        staged = Path(staging) / player.name
        with zipfile.ZipFile(staged, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
            archive.writestr('Lib/game.res', resource)
            archive.writestr(note.name, notes)
        with zipfile.ZipFile(staged) as archive:
            if (archive.namelist() != ['Lib/game.res', note.name]
                    or archive.testzip() is not None
                    or hashlib.sha256(archive.read('Lib/game.res')).hexdigest() != digest
                    or archive.read(note.name) != notes):
                raise ValueError('The player ZIP failed verification.')
        staged.replace(player)
    return player


if __name__ == '__main__':
    print(package())
