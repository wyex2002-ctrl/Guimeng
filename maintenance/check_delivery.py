"""Check the current maintenance inputs or an existing pair of release ZIPs."""

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
from zipfile import BadZipFile, ZipFile


MANIFEST = 'maintenance/manifest.json'
PLAYER_NOTES = '使用说明_玩家版.txt'
BASE_NOTES = 'docs/玩家版说明_基础版.txt'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate_tree(read, *, complete=False):
    manifest = json.loads(read(MANIFEST))
    version = manifest['current_version']
    require(re.fullmatch(r'v1\.[0-9]+', version), 'Invalid patch version')
    build = manifest['testing_build']
    require(version == manifest['version'] == manifest['latest_version'] == build['version'],
            'Manifest version fields disagree')
    for key in ('game_res', 'patch_script', 'test_script', 'validation_report'):
        require(manifest[key] == build[key], f'Current build disagrees on {key}')

    resource = read(manifest['game_res'])
    digest = hashlib.sha256(resource).hexdigest()
    report = json.loads(read(manifest['validation_report']))
    require(report['all_passed'] is True and report['version'] == version,
            'Validation report did not pass for the current version')
    require(digest == manifest['latest_sha256'] == manifest['game_res_sha256']
            == report['sha256'] == build['sha256'], 'Current game.res hash disagrees')
    require(len(resource) == manifest['latest_bytes'] == manifest['game_res_bytes']
            == report['bytes'], 'Current game.res size disagrees')
    notes = read(PLAYER_NOTES)
    require(notes.decode('utf-8-sig').splitlines() == read(BASE_NOTES).decode('utf-8-sig').splitlines(),
            'Player notes differ from the canonical copy')

    required = [manifest['patch_script'], manifest['test_script'], manifest['package_script'],
                build['base_game_res'], *build['sources'],
                *(f'maintenance/{name}' for name in manifest['baseline_files'])]
    if complete:
        required += manifest['package_files'] + manifest['release_inputs']
    for name in dict.fromkeys(required):
        read(name)
    return version, digest, notes


def check_checkout(root):
    def read(name):
        path = (root / name).resolve()
        require(path.is_relative_to(root), f'Input is outside the checkout: {name}')
        return path.read_bytes()

    return validate_tree(read)[0]


def check_zip(archive):
    names = archive.namelist()
    require(len(names) == len(set(names)), 'ZIP contains duplicate members')
    for item in archive.infolist():
        path = PurePosixPath(item.filename)
        require(not item.flag_bits & 1, f'ZIP member is encrypted: {item.filename}')
        require(not path.is_absolute() and '..' not in path.parts and '\\' not in item.filename
                and ':' not in item.filename, f'Invalid ZIP member name: {item.filename}')
    require(archive.testzip() is None, 'ZIP failed its CRC check')


def check_archives(checksums):
    data = json.loads(checksums.read_bytes())
    version = data['version']
    require(re.fullmatch(r'v1\.[0-9]+', version), 'Invalid release version')
    player = f'归梦v2.26_魔改补丁_{version}.zip'
    kit = f'Guimeng_{version}_maintenance.zip'
    packages = data['packages']
    require(len(packages) == 2 and {item['name'] for item in packages} == {player, kit},
            'Checksum list must name the matching player and maintenance ZIPs')
    require(data['encryption'] == 'none', 'Checksum list must describe unencrypted ZIPs')
    for info in packages:
        path = checksums.parent / info['name']
        with path.open('rb') as handle:
            digest = hashlib.file_digest(handle, 'sha256').hexdigest()
        require(path.stat().st_size == info['bytes'] and digest == info['sha256'],
                f'ZIP hash or size disagrees: {path.name}')

    with ZipFile(checksums.parent / kit) as archive:
        check_zip(archive)
        kit_version, resource_hash, notes = validate_tree(archive.read, complete=True)
    require(kit_version == version and resource_hash == data['resource_sha256'],
            'Maintenance ZIP disagrees with release metadata')

    with ZipFile(checksums.parent / player) as archive:
        check_zip(archive)
        require(set(archive.namelist()) == {'Lib/game.res', PLAYER_NOTES},
                'Player ZIP must contain only game.res and the player notes')
        require(hashlib.sha256(archive.read('Lib/game.res')).hexdigest() == resource_hash,
                'Player ZIP has the wrong game.res')
        require(archive.read(PLAYER_NOTES) == notes, 'Player ZIP has the wrong player notes')
    return version


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archives', type=Path, metavar='CHECKSUMS_JSON',
                        help='Check the existing release pair listed in this file')
    args = parser.parse_args()
    try:
        version = (check_archives(args.archives) if args.archives else
                   check_checkout(Path(__file__).resolve().parent.parent))
    except (OSError, ValueError, KeyError, TypeError, BadZipFile) as error:
        parser.exit(1, f'Delivery check failed: {error}\n')
    print(f'Delivery checks passed for {version}')


if __name__ == '__main__':
    main()
