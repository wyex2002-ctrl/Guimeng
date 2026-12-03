"""Schedule Laishi pickup from the native ground item's landing event."""

from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path

from ljtool import rc4
from patch_v139 import abc, ad, gcid
from patch_v201 import set_string
from patch_v289 import splice
from patch_v372 import ARCHIVE_CIPHER, bump_versions, module_packet, update_database_tag
from patch_v392 import HERE, edit_source
from patch_v409 import OUTPUT as BASE
from register_gaps_v406 import Flow, captures
from resource_tools import decode


BASE_SHA = '07d3d81ac56147617a62d672d953cc5f7b31c6faf0a3c98a59f4695db1e5b2fd'
OUTPUT = HERE / 'game_v410.res'


def edit_runtime(source):
    def change(old, new):
        nonlocal source
        source = edit_source(source, old, new)

    change('-- Check interval: 2.7s (2700ms)', '-- Automatic pickup waits 2 seconds from landing.')
    change(' local CHECK_INTERVAL_MS=2700\n local PICKUP_RADIUS=9\n',
           ' local PICKUP_DELAY_MS=2000\n local PICKUP_RETRY_MS=500\n local PICKUP_MOVE_SCAN_MS=100\n local PICKUP_RADIUS=11\n')
    change('  last_ms=nil,\n', '')
    change('  auto_state.last_ms=nil\n', '  auto_state.scan_map=nil\n  auto_state.wake=nil\n')
    change(' local ground_sale_fields=',
           (HERE / 'pickup_landing_v410.lua').read_text(encoding='utf-8') + '\n\n local ground_sale_fields=')
    change(' local function run_range_pickup(ARG_U,ARG_G,is_auto,auto_mode)\n',
           ' local function run_range_pickup(ARG_U,ARG_G,is_auto,auto_mode,t)\n'
           '  if is_auto then\n'
           '   t=t or now_ms()\n'
           '   if not t then return false end\n'
           '  end\n')
    change("       if not o['del__'] and not o['已经消失'] and it and not (batch_seen and batch_seen[o]) then\n"
           '        local sale_ok,sale_kind\n',
           "       if not o['del__'] and not o['已经消失'] and it and not (batch_seen and batch_seen[o]) and\n"
           '          (not is_auto or pickup_ready(o,t)) then\n'
           '        if is_auto then pickup_due[o]=t+PICKUP_RETRY_MS end\n'
           '        local sale_ok,sale_kind\n')
    change("         else incomplete=true end\n        end\n       end\n      end\n     end\n    end\n   end\n  end\n  if incomplete then\n",
           "         else incomplete=true end\n        end\n"
           "        if is_auto and not o['已经消失'] then wake_pickup_at(pickup_due[o]) end\n"
           '       end\n      end\n     end\n    end\n   end\n  end\n  if incomplete then\n')
    change(' local function auto_precheck_has_item()\n',
           ' local function auto_precheck_has_item(t)\n'
           '  t=t or now_ms()\n'
           '  if not t then return false end\n')
    change('  -- Lightweight 19x19 scan:', '  -- Lightweight 23x23 scan:')
    change('      if o and not o.del__ and not o.已经消失 and o.物品 then\n'
           '       pickup_stats.precheck_hits=pickup_stats.precheck_hits+1\n'
           '       return true\n',
           '      if o and not o.del__ and not o.已经消失 and o.物品 and pickup_ready(o,t) then\n'
           '       pickup_stats.precheck_hits=pickup_stats.precheck_hits+1\n'
           '       return true,true\n')
    change('  pickup_stats.precheck_empty=pickup_stats.precheck_empty+1\n  auto_state.full_notified=false\n  return false\n',
           '  pickup_stats.precheck_empty=pickup_stats.precheck_empty+1\n  auto_state.full_notified=false\n  return false,true\n')
    change('  if manual then\n   local t=now_ms()\n   if t~=nil then auto_state.last_ms=t end\n',
           '  if manual then\n')
    change('  if auto_state.last_ms~=nil then\n'
           '   if t<auto_state.last_ms then\n    auto_state.last_ms=t\n    return\n   end\n'
           '   if t-auto_state.last_ms<CHECK_INTERVAL_MS then return end\n  end\n'
           '  auto_state.last_ms=t\n  if auto_precheck_has_item() then\n'
           '   run_range_pickup(ARG_U,ARG_G,true,mode)\n  end\n',
           '  local map=G_ROOT.Q_地图\n'
           '  map=map and map.__gm_range_state\n'
           '  local control=S.控制对象 or S.Hero\n'
           '  local at=control and control.地图格子\n'
           '  if not map or not at then auto_state.scan_map=nil; return end\n'
           '  local changed=map~=auto_state.scan_map or control~=auto_state.scan_control or\n'
           '                (auto_state.clock and t<auto_state.clock)\n'
           '  auto_state.clock=t\n'
           '  local moved=at.x~=auto_state.scan_x or at.y~=auto_state.scan_y\n'
           '  if not changed and not (auto_state.wake and t>=auto_state.wake) and\n'
           '     not (moved and t>=auto_state.move_scan) then return end\n'
           '  auto_state.scan_map,auto_state.scan_control=map,control\n'
           '  auto_state.scan_x,auto_state.scan_y=at.x,at.y\n'
           '  auto_state.move_scan,auto_state.wake=t+PICKUP_MOVE_SCAN_MS,nil\n'
           '  local hit,scanned=auto_precheck_has_item(t)\n'
           '  if hit then run_range_pickup(ARG_U,ARG_G,true,mode,t)\n'
           '  elseif not scanned then wake_pickup_at(t+PICKUP_MOVE_SCAN_MS) end\n')
    return edit_source(source, '-- Guimeng v1.409 runtime helper', '-- Guimeng v1.410 runtime helper')


def patch_ground(ground):
    for idx, pc, base, parent_base in ((1, 367, 6, 6), (5, 42, 2, 2)):
        p = ground.protos[idx]
        assert p.bc[pc] == (abc('TSETS', 7, 6, 17) if idx == 1 else abc('TSETS', 3, 2, 6))
        seen = gcid(p, '__gm_landing_seen_v410')
        helper = gcid(p, '__gm_ground_landed_v410')
        assert seen < 256
        code = [p.bc[pc], abc('TGETS', base, 0, seen), ad('IST', 0, base), 0,
                ad('GGET', base, helper), ad('ISF', 0, base), 0,
                ad('MOV', base + 1, 0), abc('CALL', base, 1, 2)]
        ground.protos[idx] = splice(p, {pc: code}, (
            (pc, 3, pc + 1, parent_base), (pc, 6, pc + 1, parent_base),
        ))
    for idx, captured in enumerate(captures(ground)):
        if idx in (1, 5):
            flow = Flow(ground.protos[idx], captured)
            gaps = list(flow.gaps(flow.missing()))
            assert not gaps, (idx, gaps)


def build(out):
    base = BASE.read_bytes()
    assert sha256(base).hexdigest() == BASE_SHA
    outer, mods = decode(base, (12, 14, 76))
    database, system, ground = (mods[mid] for mid in (12, 14, 76))
    original = outer.protos[0].gc(12)
    bump_versions(database, system, b'1.409', b'1.410')
    patch_ground(ground)
    packet = module_packet(database)
    set_string(outer.protos[0], 12, packet)
    set_string(outer.protos[0], 76, module_packet(ground).hex().upper().encode('ascii'))
    offset = update_database_tag(system, outer, base, original, packet, old_version=b'1.409',
        edit_runtime=edit_runtime, edit_core=lambda core: edit_source(core,
            "local GAME_PATCH_VER='1.409'", "local GAME_PATCH_VER='1.410'"))
    set_string(outer.protos[0], 14, module_packet(system).hex().upper().encode('ascii'))
    body = outer.rebuild()
    start = len(body) + len(base[-10:]) - offset
    assert body[start:start + len(packet)] == packet
    data = rc4(body, ARCHIVE_CIPHER) + base[-10:]
    out.write_bytes(data)
    print(out, len(data), sha256(data).hexdigest())


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build(parser.parse_args().out)
