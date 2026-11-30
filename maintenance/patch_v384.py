"""Build v1.384 with the new pickup mode and Laishi range."""
import argparse
import hashlib
from pathlib import Path

from ljtool import rc4
from patch_v201 import set_string
from patch_v372 import ARCHIVE_CIPHER, bump_versions, module_packet, update_database_tag
from patch_v374 import replace_once
from resource_tools import decode

HERE = Path(__file__).resolve().parent
BASE = HERE / 'game_v382.res'
OUTPUT = HERE / 'game_v384.res'
BASE_SHA = 'd6ca4a80e1bff81ed85b38c5f4ccd86dabd59e2057e322c59d56726695a2ea1a'


def edit_runtime(runtime):
    def change(old, new):
        nonlocal runtime
        runtime = replace_once(runtime, old, new)

    change('-- Auto-pickup 3-mode toggle button', '-- Auto-pickup four-state toggle button')
    change(' -- Check interval: 0.5s (500ms)', ' -- Mode 3: Pick up only (bright white)\n -- Check interval: 0.5s (500ms)')
    change(' local CHECK_INTERVAL_MS=500\n', ' local CHECK_INTERVAL_MS=500\n local PICKUP_RADIUS=7\n')
    change(" local TIP_TEXT=\n", " local TIP_TEXT=\n  '#c(-1)【只拾取，不出售】背包放不下的物品留在地面\\n'..\n")
    change('  if m==1 or m==2 then return m end', '  if m==1 or m==2 or m==3 then return m end')
    change('  if m~=1 and m~=2 then m=0 end', '  if m~=1 and m~=2 and m~=3 then m=0 end')
    change("     col=COL_MODE2_TEXT\n    else", "     col=COL_MODE2_TEXT\n    elseif m==3 then\n     msg='自动拾取已开启（只拾取，不出售）'\n     col=-1\n    else")
    change('   local next_mode=(get_auto_mode()+1)%3\n   set_auto_mode(next_mode,false)',
           '   local next_mode={[0]=3,[3]=1,[1]=2,[2]=0}\n   set_auto_mode(next_mode[get_auto_mode()],false)')
    change('    dot_col=COL_DOT_M2\n    text_col=color or -1\n   else',
           '    dot_col=COL_DOT_M2\n    text_col=color or -1\n   elseif mode==3 then\n    shade,dot_col,text_col=-1,-1,-1\n   else')
    change('  for dy=-5,5 do\n   if aborted then break end\n   for dx=-5,5 do',
           '  local radius=is_laishi() and PICKUP_RADIUS or 5\n  for dy=-radius,radius do\n   if aborted then break end\n   for dx=-radius,radius do')
    change('         sale_ok,sale_kind=can_bulk_sell_ground(it,n,G,U)\n        else\n         sale_ok,sale_kind=safe_sell(it)',
           '         sale_ok,sale_kind=can_bulk_sell_ground(it,n,G,U)\n        elseif not is_auto or auto_mode~=3 then\n         sale_ok,sale_kind=safe_sell(it)')
    change('Lightweight 11x11 scan', 'Lightweight 15x15 scan')
    change('local y0=gy-5; if y0<0 then y0=0 end','local y0=gy-PICKUP_RADIUS; if y0<0 then y0=0 end')
    change('local y1=gy+5; if y1>=rows then y1=rows-1 end','local y1=gy+PICKUP_RADIUS; if y1>=rows then y1=rows-1 end')
    change('local x0=gx-5; if x0<0 then x0=0 end','local x0=gx-PICKUP_RADIUS; if x0<0 then x0=0 end')
    change('local x1=gx+5; if x1>=cols then x1=cols-1 end','local x1=gx+PICKUP_RADIUS; if x1>=cols then x1=cols-1 end')
    return runtime.replace(b'1.382', b'1.384')


def build(base_path, output):
    base = base_path.read_bytes()
    if hashlib.sha256(base).hexdigest() != BASE_SHA:
        raise ValueError('Expected the v1.382 resource')
    outer, modules = decode(base, (12, 14))
    database, system = modules[12], modules[14]
    original = outer.protos[0].gc(12)
    bump_versions(database, system, b'1.382', b'1.384')
    packet = module_packet(database)
    set_string(outer.protos[0], 12, packet)
    offset_from_end = update_database_tag(
        system, outer, base, original, packet, old_version=b'1.382',
        edit_runtime=edit_runtime,
        edit_core=lambda core: replace_once(core, "local GAME_PATCH_VER='1.382'", "local GAME_PATCH_VER='1.384'"),
    )
    set_string(outer.protos[0], 14, module_packet(system).hex().upper().encode())
    body = outer.rebuild()
    offset = len(body) + len(base[-10:]) - offset_from_end
    assert body[offset:offset+len(packet)] == packet
    resource = rc4(body, ARCHIVE_CIPHER) + base[-10:]
    output.write_bytes(resource)
    print(output, len(resource), hashlib.sha256(resource).hexdigest())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', type=Path, default=BASE)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    args = parser.parse_args()
    build(args.base, args.out)
