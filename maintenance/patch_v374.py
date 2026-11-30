"""Extend the v1.373 Laishi native role, Boss and combat observers."""
import argparse
import hashlib
from pathlib import Path

from bytecode_relocate import BRANCHES
from ljdis import OPS
from ljtool import rc4
from patch_v139 import W, abc, ad, gcid
from patch_v201 import set_string
from patch_v289 import splice
from patch_v363 import public_observer, small_key
from patch_v372 import ARCHIVE_CIPHER, bump_versions, module_packet, update_database_tag
from resource_tools import decode


BASE_PATH = W / 'game_v373.res'
BASE_SHA = '8403430634669f8ac5918320894eec9c094c08b5cdfd9eb858951462b6b786c4'
CANDIDATE = W / 'game_v374.res'
MODULES = (12, 14, 22, 26)
ROLE = '__gm_role_native_v374'
MERC = '__gm_merc_native_v374'
BOSS = '__gm_boss_native_v374'
COMBAT = '__gm_combat_native_v374'


def export_callbacks(system):
    proto = system.protos[421]
    assert proto.bc[581] == ad('GGET', 11, gcid(proto, 'pairs'))
    key = small_key(proto, ROLE)
    system.protos[421] = splice(proto, {581: [
        abc('TGETS', 13, 11, key), abc('TSETS', 13, 12, key), proto.bc[581],
    ]})

    proto = system.protos[460]
    assert OPS[proto.bc[0] & 255] == 'ISNES'
    code, branches = [], []
    for event in (MERC, BOSS, COMBAT):
        key = small_key(proto, event)
        branches.append((0, len(code) + 1, (0, len(code) + 5), 3))
        code.extend((ad('ISNES', 0, key), 0, ad('UGET', 3, 0),
                     abc('TGETS', 3, 3, key), ad('RET1', 3, 2)))
    system.protos[460] = splice(proto, {0: code + [proto.bc[0]]}, branches)


def guard_sites(module, index, event, sites, *, database=False):
    """Call a private observer with arguments from the original live registers."""
    proto = module.protos[index]
    start = proto.frame
    proto.frame += max(len(args) for args in sites.values()) + 1
    edits, branches = {}, []
    for pc, args in sites.items():
        moves = []
        for register, arg in enumerate(args, start + 1):
            if isinstance(arg, str):
                moves.append(ad('KSTR', register, gcid(proto, arg)))
            elif isinstance(arg, tuple):
                moves.append(ad('UGET', register, arg[0]))
            elif arg is None:
                moves.append(ad('KPRI', register, 0))
            else:
                assert arg < start, (index, pc, arg, start)
                moves.append(ad('MOV', register, arg))
        if database:
            code = [ad('GGET', start, gcid(proto, event)), ad('ISF', 0, start), 0,
                    *moves, abc('CALL', start, 2, 1 + len(moves))]
            skips = (2,)
        else:
            code = public_observer(proto, start, event, moves)
            code[-1] = abc('CALL', start, 2, 1 + len(moves))
            skips = (2, 5, 9)
        skips = (*skips, len(code) + 1)
        code.extend((ad('IST', 0, start), 0, ad('KPRI', start, 1), 0,
                     ad('RET1', start, 2), proto.bc[pc]))
        continuation = len(code) - 1
        branches.extend((pc, offset, (pc, continuation), start) for offset in skips)
        branches.append((pc, continuation - 2, (pc, continuation - 1), 0))
        edits[pc] = code
        original = proto.bc[pc]
        if OPS[original & 255] in BRANCHES:
            branches.append((pc, continuation, pc + 1 + (original >> 16) - 32768,
                             (original >> 8) & 255))
    built = splice(proto, edits, branches)
    # splice encodes an inserted branch as JMP. Close any original captures
    # before returning from a native closure early.
    for pc in sites:
        position = pc + sum(len(edits[p]) - 1 for p in edits if p < pc)
        uclo = position + len(edits[pc]) - 3
        built.bc[uclo] = (built.bc[uclo] & ~255) | OPS.index('UCLO')
        original = proto.bc[pc]
        if OPS[original & 255] in BRANCHES:
            original_pc = position + len(edits[pc]) - 1
            built.bc[original_pc] = (built.bc[original_pc] & ~255) | (original & 255)
    module.protos[index] = built


def writes(proto, mapping):
    sites = {}
    for pc, kind in mapping.items():
        instruction = proto.bc[pc]
        op = OPS[instruction & 255]
        assert op in ('TSETV', 'TSETS'), (proto.idx, pc, op)
        key = instruction >> 16 & 255
        if op == 'TSETS':
            key = proto.gc(key).decode('gbk')
        sites[pc] = (kind, instruction >> 24, key, instruction >> 8 & 255)
    return sites


def patch_roles(database, actor):
    sites = writes(database.protos[265], dict.fromkeys((476, 482, 488, 494), 'merc_sync'))
    sites.update({571: ('merc_read', 3), 647: ('merc_deploy',)})
    guard_sites(database, 265, ROLE, sites, database=True)

    for index in (7913, 8244, 9200, 10189, 10570, 11218, 18246):
        sites = writes(database.protos[index], {55: 'merc_revive'})
        assert sites[55][2] == '生命值'
        guard_sites(database, index, ROLE, sites, database=True)
    guard_sites(database, 7206, ROLE, {62: ('merc_hire', 1, '佣兵', 2)}, database=True)
    sites = writes(database.protos[278], {
        687: 'source', 703: 'source', 728: 'names_reset', 772: 'source', 786: 'source',
        816: 'names', 833: 'timers', 844: 'names', 863: 'timers', 1411: 'timers', 2068: 'source_init',
    })
    sites.update({pc: ('passive_read',) for pc in (909, 1061, 1451)})
    guard_sites(database, 278, ROLE, sites, database=True)
    guard_sites(database, 20, ROLE, {
        1102: ('passive_read',),
        **writes(database.protos[20], {1119: 'timers'}),
    }, database=True)

    live_fields = {s.encode('gbk') for s in ('hp', 'mp', '等级', '当前经验值')}
    counts = {}
    for proto in actor.protos:
        if proto.idx == 0:
            continue
        protected = {
            pc: 'write' for pc, word in enumerate(proto.bc)
            if OPS[word & 255] == 'TSETS' and proto.gc((word >> 16) & 255) in live_fields
        }
        if protected:
            counts[proto.idx] = len(protected)
            guard_sites(actor, proto.idx, MERC, writes(proto, protected))
    assert counts == {2: 2, 4: 2, 37: 12, 39: 3, 41: 3, 42: 2, 43: 4, 44: 2,
                      56: 2, 64: 1, 67: 1}, counts


def patch_timing(actor, hero):
    # First adjust the old respawn budget call. Role patches then relocate it
    # along with the rest of the actor update function.
    proto = actor.protos[4]
    assert proto.bc[1690] == abc('CALL', 24, 2, 1)
    actor.protos[4] = splice(proto, {1690: [ad('MOV', 25, 0), abc('CALL', 24, 2, 2)]})

    guard_sites(actor, 0, BOSS, {1742: ('init', 0)})
    # Before native death processing can clear the pet owner or reduce the timer.
    guard_sites(actor, 64, BOSS, {0: ('death', 0)})
    guard_sites(actor, 67, BOSS, {243: ('spawn', 0)})

    guard_sites(hero, 28, COMBAT, {165: ('arm', 0)})
    guard_sites(hero, 29, COMBAT, {34: ('swing', 0, 2)})
    guard_sites(actor, 35, COMBAT, {760: ('merc_swing', 0)})
    guard_sites(hero, 55, COMBAT, {866: ('hero_cast', 0, 13, 1)})
    guard_sites(hero, 54, COMBAT, {9: ('hero_instance', 1, 0, 7)})
    guard_sites(actor, 48, COMBAT, {215: ('merc_cast', 0, 1), 259: ('merc_cast', 0, 1)})
    guard_sites(actor, 53, COMBAT, {19: ('merc_instance', 2, 1, 8)})
    guard_sites(hero, 51, COMBAT, {6: ('settle', (0,), 2)})
    guard_sites(actor, 50, COMBAT, {21: ('settle', (0,), 2)})


def replace_once(source, old, new):
    encode = lambda value: value.encode('gbk') if isinstance(value, str) else value
    old, new = encode(old), encode(new)
    assert source.count(old) == 1, old
    return source.replace(old, new, 1)


def insert(source, anchor, file):
    content = (W / file).read_text(encoding='utf-8-sig').encode('gbk') + b'\n'
    return replace_once(source, anchor, content + anchor.encode('gbk'))


def edit_core(core):
    core = replace_once(core, "local GAME_PATCH_VER='1.373'", "local GAME_PATCH_VER='1.374'")
    core = insert(core, ' local function audit_role_state()', 'ac_roles_v374.lua')
    core = replace_once(core, '  local spirit=ok and type(role)',
                        '  if ok and not S.__gm_audit_roles_v374(role) then return false end\n'
                        '  local spirit=ok and type(role)')
    core = insert(core, ' S.__gm_boss_interval_v363=function(arming)', 'ac_timing_v374.lua')
    core = replace_once(core, 'observe_speed_sample_v355(dt,mono,wall,map,sample.conflict)',
                        'observe_speed_sample_v355(dt,mono,wall,map,\n'
                        "   type(sample.conflict)=='number' and mono-sample.conflict<=5)")
    core = replace_once(core, '\n  sample.conflict=false\n end', '\n end')
    core = replace_once(core, '   sample.conflict=true\n', '   sample.conflict=mono\n')
    return core


def edit_runtime(runtime):
    runtime = replace_once(runtime, ' local function respawn_can_run()\n',
                           ' local function respawn_can_run(actor)\n'
                           '  local guard=S.__gm_boss_native_v374\n'
                           "  if guard and not guard('ready',actor) then return false end\n")
    return runtime.replace(b'1.373', b'1.374')


def build(output, base_path=BASE_PATH):
    base = base_path.read_bytes()
    if hashlib.sha256(base).hexdigest() != BASE_SHA:
        raise ValueError('Expected the verified v1.373 resource.')
    outer, modules = decode(base, MODULES)
    database, system, actor, hero = (modules[i] for i in MODULES)
    previous_packet = outer.protos[0].gc(12)

    export_callbacks(system)
    patch_timing(actor, hero)
    patch_roles(database, actor)
    bump_versions(database, system, b'1.373', b'1.374')
    packet = module_packet(database)
    set_string(outer.protos[0], 12, packet)
    from_end = update_database_tag(system, outer, base, previous_packet, packet,
                                   old_version=b'1.373', edit_runtime=edit_runtime, edit_core=edit_core)
    for index in (14, 22, 26):
        set_string(outer.protos[0], index, module_packet(modules[index]).hex().upper().encode())
    body = outer.rebuild()
    offset = len(body) + len(base[-10:]) - from_end
    assert body[offset:offset + len(packet)] == packet
    result = rc4(body, ARCHIVE_CIPHER) + base[-10:]
    _, rebuilt = decode(result, MODULES)
    assert all(rebuilt[index].raw == modules[index].rebuild() for index in rebuilt)
    output.write_bytes(result)
    print(f'v1.374 {len(result)} bytes SHA-256 {hashlib.sha256(result).hexdigest()}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=CANDIDATE)
    build(parser.parse_args().output)
