"""Load the save-signing key without putting it in the source tree or logs."""
import argparse
import os
from pathlib import Path
import re
import zipfile

PRIVATE_KEY_PATH = Path(__file__).resolve().parent / '.local' / 'ac_secret.txt'
SECRET_ENV = 'GUIMENG_AC_SECRET'
ROTATED_KEY_PATH = PRIVATE_KEY_PATH.with_name('ac_secret_v360.txt')
ROTATED_SECRET_ENV = 'GUIMENG_AC_SECRET_V360'
KEY_PATH_V361 = PRIVATE_KEY_PATH.with_name('ac_secret_v361.txt')
SECRET_ENV_V361 = 'GUIMENG_AC_SECRET_V361'
LUA_SECRET_PLACEHOLDER = '__GM_PRIVATE_AC_SECRET__'
LEGACY_SOURCE = 'maintenance/ac_module_v358.lua'


def validate_secret(value: bytes) -> bytes:
    # The current key is ASCII and can be inserted in a single-quoted Lua string.
    if not re.fullmatch(rb'[^\x00-\x1f\x7f-\xff\x27\\]+', value):
        raise ValueError('Invalid save-signing key in private build configuration.')
    return value


def load_build_secret() -> bytes:
    value = os.environ.get(SECRET_ENV)
    if value is not None:
        return validate_secret(value.encode('utf-8'))
    try:
        return validate_secret(PRIVATE_KEY_PATH.read_bytes().rstrip(b'\r\n'))
    except FileNotFoundError:
        raise SystemExit(
            'Missing private save-signing key. Run maintenance/ac_build_secret.py '
            'with the original private maintenance ZIP, or configure GUIMENG_AC_SECRET.'
        ) from None


def load_rotated_build_secret() -> bytes:
    return load_hex_build_secret(ROTATED_KEY_PATH, ROTATED_SECRET_ENV, 'v1.360')


def load_hex_build_secret(path: Path, env_name: str, version: str) -> bytes:
    value = os.environ.get(env_name)
    if value is None:
        try:
            secret = path.read_bytes().rstrip(b'\r\n')
        except FileNotFoundError:
            raise SystemExit(
                f'Missing {version} private build key. Restore your private build configuration '
                f'or supply {env_name}.'
            ) from None
    else:
        secret = value.encode('utf-8')
    if not re.fullmatch(rb'[a-f0-9]{64}', secret):
        raise ValueError(f'Invalid {version} private build key format.')
    return secret


def install_from_private_maintenance(archive_path: Path) -> None:
    with zipfile.ZipFile(archive_path) as archive:
        source = archive.read(LEGACY_SOURCE)
    matches = re.findall(rb"(?m)^[ \t]*local AC_SECRET[ \t]*=[ \t]*'([^'\r\n]+)'[ \t]*\r?$", source)
    if len(matches) != 1 or matches[0] == LUA_SECRET_PLACEHOLDER.encode('ascii'):
        raise ValueError('The selected ZIP does not contain the original private build input.')
    secret = validate_secret(matches[0])
    PRIVATE_KEY_PATH.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    try:
        fd = os.open(PRIVATE_KEY_PATH, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        if PRIVATE_KEY_PATH.read_bytes().rstrip(b'\r\n') != secret:
            raise ValueError('Existing private configuration differs. It was left in place.') from None
    else:
        with os.fdopen(fd, 'wb') as file:
            file.write(secret + b'\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Initialize the local signing key from your private maintenance ZIP.')
    parser.add_argument('private_maintenance_zip', type=Path)
    args = parser.parse_args()
    try:
        install_from_private_maintenance(args.private_maintenance_zip)
    except (OSError, KeyError, ValueError, zipfile.BadZipFile) as error:
        parser.exit(1, f'{error}\n')
    print('Private build configuration ready.')
