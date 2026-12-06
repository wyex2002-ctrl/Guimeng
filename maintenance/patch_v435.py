"""Keep Laishi as the only story available from the startup screen."""

from argparse import ArgumentParser
from pathlib import Path

from ljtool import Proto
from patch_v139 import OPS, ad, gcid, jump
from patch_v392 import HERE, edit_source
from patch_v397_test import build
from patch_v434 import OUTPUT as BASE


BASE_SHA = 'd6ad4b5369c3f5cfaad78b609ca86f44199927af0dfab1b82b77205269a32383'
OLD, NEW = b'1.434', b'1.435'
OUTPUT = HERE / 'game_v435.res'
STORY_PAGE, LOGIN_TRANSITION, STARTUP_CONTROLS = 76, 146, 22232


def patch_startup(database):
    story = database.protos[STORY_PAGE]
    laishi = gcid(story, '来世续缘')
    assert story.bc[:2] == [ad('ISNEP', 0, 0), jump(1, 9, 3)]
    assert story.bc[118] == ad('ISNES', 0, laishi)
    assert story.bc[153] == ad('KSTR', 0, laishi)
    assert story.bc[206] == ad('GGET', 3, gcid(story, '前尘忆梦'))
    assert story.bc[256] == ad('RET1', 3, 2)
    # Startup ignores the obsolete preference and initializes Laishi. Other
    # callers can still change difficulty but can no longer switch stories.
    story.bc[:4] = [ad('ISEQP', 0, 0), jump(1, 153, 3), ad('KSTR', 0, laishi), jump(3, 9, 3)]
    story.bc[118:120] = [ad('KPRI', 3, 2), jump(119, 256, 4)]
    story.bc[206] = jump(206, 209, 3)

    transition = database.protos[LOGIN_TRANSITION]
    assert transition.bc[13] == ad('GGET', 2, gcid(transition, '前尘忆梦'))
    transition.bc[13] = jump(13, 16, 2)

    controls = database.protos[STARTUP_CONTROLS]
    qianchen = gcid(controls, '前尘忆梦')
    assert controls.bc[51102] == ad('KSTR', 85, qianchen)
    assert controls.bc[51237] == ad('KSTR', 85, gcid(controls, '标签19'))
    assert controls.bc[51243] == ad('KSTR', 91, qianchen)
    for start, end in ((51099, 51169), (51234, 51299)):
        assert all(OPS[controls.bc[pc] & 255] == 'KNUM' for pc in (start, end))
        controls.bc[start] = jump(start, end, 96)

    for proto in (story, transition, controls):
        database.protos[proto.idx] = Proto(proto.rebuild(), proto.idx)


def edit_runtime(source):
    for marker in ('boot', 'save_ready'):
        source = edit_source(source, f'[{marker}] v={OLD.decode()}', f'[{marker}] v={NEW.decode()}')
    return edit_source(source, '-- Guimeng v1.434 runtime helper', '-- Guimeng v1.435 runtime helper')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    args = parser.parse_args()
    build(args.out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW,
          edit=edit_runtime, edit_database=patch_startup)
