"""Package v1.353 player patch ZIP."""
import hashlib
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
M = Path(__file__).resolve().parent
ZIP_NAME = '归梦v2.26_魔改补丁_v1.353.zip'


def build_player_zip(out_path: Path):
    game_bytes = (M / 'game_v353.res').read_bytes()
    readme_bytes = (ROOT / '使用说明_玩家版.txt').read_bytes()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_path, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        zf.writestr('Lib/game.res', game_bytes)
        zf.writestr('log/', b'')
        zi = zipfile.ZipInfo('使用说明_玩家版.txt')
        zi.compress_type = zipfile.ZIP_DEFLATED
        zi.flag_bits |= 0x800
        zf.writestr(zi, readme_bytes)
    with zipfile.ZipFile(out_path, 'r') as zf:
        names = zf.namelist()
        assert names == ['Lib/game.res', 'log/', '使用说明_玩家版.txt'], names
        assert hashlib.sha256(zf.read('Lib/game.res')).hexdigest() == hashlib.sha256(game_bytes).hexdigest()
        info = zf.getinfo('使用说明_玩家版.txt')
        assert info.flag_bits & 0x800
    print('PACKAGED:', out_path, out_path.stat().st_size, 'sha256=', hashlib.sha256(out_path.read_bytes()).hexdigest())


if __name__ == '__main__':
    build_player_zip(ROOT / ZIP_NAME)
