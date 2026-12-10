"""Remove the test-rates control and use standard Laishi rates for all players."""

from patch_v392 import edit_source
from patch_v397_test import build
from patch_v492 import section
from patch_v504 import HERE, OUTPUT as BASE


BASE_SHA = '4afd6bcad7cbdb3e9ec3a1f01501276be40a124d9f653adb52b44ad89ccbb885'
OUTPUT = HERE / 'game_v505.res'


def edit_runtime(source):
    source = section(source, '-- Persisted testing rates toggle with clean 3-slice stone button.\n',
                     '-- Display percentage, max-based threshold, and simplified potion tier tooltips on sliders.\n', '')
    for line in ('  S.__gm_install_test_rates_v394(win)\n',
                 "     prob=S.__gm_test_rates_v394('gather',prob) or prob\n",
                 " if type(S.__gm_sync_test_rates_v426)=='function' then pcall(S.__gm_sync_test_rates_v426) end\n"):
        source = edit_source(source, line, '')
    for marker in ('[boot] v=1.504', '[save_ready] v=1.504', "' v=1.504 mode='",
                   '-- Guimeng v1.504 runtime helper', '[归梦战斗日志] v1.504'):
        source = edit_source(source, marker, marker.replace('1.504', '1.505'))
    return source


if __name__ == '__main__':
    build(OUTPUT, base_path=BASE, base_sha=BASE_SHA, old=b'1.504', new=b'1.505', edit=edit_runtime)
