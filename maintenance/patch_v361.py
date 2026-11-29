"""Build v1.361 using the v1.360 rotation pipeline and the verified v1.359 base."""
import hashlib
import json

from ac_build_secret import KEY_PATH_V361, SECRET_ENV_V361, load_hex_build_secret
from patch_v360 import BASE_SHA, W, rotate_signing_key

VERSION = 'v1.361'
BASE_RESOURCE = W / 'game_v359.res'
RESOURCE = W / 'game_v361.res'
BUILD_REPORT = W.parent / 'docs/reports/build_v361.json'


def build():
    key = load_hex_build_secret(KEY_PATH_V361, SECRET_ENV_V361, VERSION)
    resource, _ = rotate_signing_key(BASE_RESOURCE.read_bytes(), key, VERSION[1:])
    RESOURCE.write_bytes(resource)
    report = {
        'version': VERSION,
        'source_baseline': 'v1.360',
        'base_sha256': BASE_SHA,
        'bytes': len(resource),
        'sha256': hashlib.sha256(resource).hexdigest(),
        'save_format_version': 2,
        'save_signing_key_rotated': True,
    }
    BUILD_REPORT.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f"{VERSION} built: {report['sha256']}")


if __name__ == '__main__':
    build()
