"""Stack former ordinary corpse-dig materials and guard gathering lessons."""
import hashlib

from ljdis import OPS
from ljtool import Proto, rc4, uleb
from patch_v139 import abc, ad, gcid
from patch_v181 import save_table
from patch_v201 import set_string
from patch_v289 import splice
from patch_v305 import ORDINARY_MOB_MATERIALS
from patch_v363 import TRANSACTION_EVENT, small_key, story_check, transaction_fragment
from patch_v372 import ARCHIVE_CIPHER, bump_versions, module_packet, update_database_tag
from patch_v374 import replace_once
from patch_v385 import HERE, OUTPUT as BASE
from resource_tools import decode

OUTPUT = HERE / "game_v386.res"
BASE_SHA = "e273d7a1a3b06239ab99a9f95cd19788f54af0230a6a9277cb20f330f46a8a6e"
OLD, NEW = b"1.385", b"1.386"
LESSONS = {9405: (82, "采集"), 9406: (17, "采集"), 9408: (26, "采集"),
           9935: (94, "挖矿"), 9936: (17, "挖矿"), 9938: (26, "挖矿")}


def material_names(database):
    factory = database.protos[4111]
    candidates = {n.encode("gbk"): n for n in ORDINARY_MOB_MATERIALS}
    metadata = {}
    for pc, word in enumerate(factory.bc):
        if word & 255 != OPS.index("TDUP"):
            continue
        fields = dict(factory.gc(word >> 16)[2])
        name = fields.get("名称".encode("gbk"))
        if name not in candidates:
            continue
        attrs = factory.bc[pc - 58]
        assert attrs & 65535 == ad("KSTR", 4, 0)
        metadata[candidates[name]] = (fields["叠加".encode("gbk")][1],
                                       factory.gc(attrs >> 16).decode("gbk"))
    assert metadata.keys() == set(candidates.values())
    materials = sorted(n for n, (stack, attrs) in metadata.items()
                       if stack == 0 and "品质ぅ" not in attrs)
    assert len(materials) == 25
    assert all(metadata[n] == (0, "商店ぅ材料店ぃ缴交ぅ0ぃ") for n in materials)
    return materials


def patch_lessons(database):
    for index, (pc, name) in LESSONS.items():
        p = database.protos[index]
        register = p.frame
        p.frame += 6
        write = p.bc[pc]
        assert write == abc("TSETS", 1, 0, small_key(p, name))
        # Use the same protected export as the native skill-book callbacks.
        code = story_check(p, register, "ISNES", "来世续缘") + [
            ad("GGET", register, gcid(p, TRANSACTION_EVENT)),
            ad("ISF", 0, register), 0,
            ad("KSTR", register + 1, gcid(p, "learned_skill")),
            ad("KSTR", register + 2, gcid(p, "new")),
            ad("MOV", register + 3, 0),
            ad("KSTR", register + 4, gcid(p, name)),
            ad("MOV", register + 5, 1),
            abc("CALL", register, 2, 6),
            ad("IST", 0, register), 0,
            ad("UCLO", 0, 32768), ad("RET0", 0, 1), write,
        ]
        branches = [(pc, j, (pc, 19), register) for j in (2, 5)]
        branches += [(pc, 8, (pc, 17), register), (pc, 16, pc + 1, register)]
        database.protos[index] = splice(p, {pc: code}, branches)


def patch_stack_queries(database, names):
    # These are the three native bounded quantity checks used by slot callbacks.
    for index in (33, 34, 179):
        p = database.protos[index]
        table = p.gc(4)
        assert ("回城卷".encode("gbk"), True) in table[2]
        save_table(p, 4, ("table", table[1], table[2] + [(n.encode("gbk"), True) for n in names]))
        database.protos[index] = Proto(p.rebuild(), index)


def patch_add_cap(system):
    p = system.protos[456]
    register = p.frame
    p.frame += 3
    hook = small_key(p, "__gm_material_stack_v386")
    item = small_key(p, "道具")
    # Check the material pair before entering the native per-item cap check.
    code = [
        ad("UGET", register, 0), abc("TGETS", register, register, hook),
        ad("ISF", 0, register), 0,
        ad("MOV", register + 1, 4), abc("TGETS", register + 2, 11, item),
        abc("CALL", register, 3, 3),
        ad("ISF", 0, register), 0,
        ad("ISF", 0, register + 1), 0,
        0, p.bc[517],
    ]
    assert p.bc[517] == ad("UGET", 16, 0)
    # Without a matching stack or an empty slot the original fallback can
    # return success with slot 0. Return failure before emitting a pickup event.
    no_slot = [
        ad("KSHORT", register, 0), ad("ISNEV", 9, register), 0,
        ad("UGET", register, 0), abc("TGETS", register, register, hook),
        ad("ISF", 0, register), 0, ad("MOV", register + 1, 4),
        abc("CALL", register, 2, 2), ad("ISF", 0, register), 0,
        ad("KPRI", register, 1), ad("RET1", register, 2), p.bc[273],
    ]
    amount_hook = small_key(p, "__gm_material_amount_v386")
    amount = [
        ad("KSHORT", register, 1), ad("ISEQV", 1, register), 0,
        ad("UGET", register, 0), abc("TGETS", register, register, amount_hook),
        ad("ISF", 0, register), 0, ad("MOV", register + 1, 4),
        ad("MOV", register + 2, 1), abc("CALL", register, 2, 3),
        ad("IST", 0, register), 0, ad("KPRI", register, 1), ad("RET1", register, 2),
        p.bc[38],
    ]
    system.protos[456] = splice(p, {38: amount, 273: no_slot, 517: code}, [
        *((38, j, (38, 14), register) for j in (2, 6, 11)),
        *((273, j, (273, 13), register) for j in (2, 6, 10)),
        (517, 3, (517, 12), register), (517, 8, (517, 12), register),
        (517, 10, 165, register), (517, 11, 503, register),
    ])


def patch_drag(controls, names):
    p = controls.protos[11]
    base = p.frame
    p.frame += 8
    pc = 43
    assert p.bc[pc] == ad("TDUP", 11, 9)
    logical = p.nkgc
    p.nkgc += 1
    p.kgc.insert(0, ("table", [], []))
    p.kraw.insert(0, uleb(1) + b"\0\0")
    save_table(p, logical, ("table", [], [(n.encode("gbk"), True) for n in names]))
    prefix = [*story_check(p, base, "ISNES", "来世续缘"),
              ad("TDUP", base, logical), abc("TGETV", base, base, 9),
              ad("ISF", 0, base), 0]
    fragment, branches = transaction_fragment(
        p, pc, base, "material_stack", "drag", (0, 5, 6, 1),
        prefix=prefix, rejected=2,
    )
    result = [ad("KPRI", base, 2), ad("UCLO", 0, 32768), ad("RET1", base, 2)]
    branches.extend((pc, j, (pc, len(fragment) + len(result)), base) for j in (2, 5, 9))
    controls.protos[11] = splice(p, {pc: fragment + result + [p.bc[pc]]}, branches)


def edit_runtime(runtime, names):
    source = (HERE / "material_stack_v386.lua").read_text(encoding="utf-8-sig")
    source = source.replace("-- @MATERIALS@", "\n".join(f"  ['{name}']=true," for name in names))
    runtime = replace_once(runtime, "  if phase=='socket' then",
                           "  if phase=='material_stack' then return S.__gm_drag_material_stack_v386(name,quantity,amount,currency) end\n"
                           "  if phase=='socket' then")
    return replace_once(runtime, " local function sync_set_system_v319(force_recalc)",
                        source + "\n local function sync_set_system_v319(force_recalc)\n"
                        "  S.__gm_sync_material_stack_v386()").replace(OLD, NEW)


def build():
    base = BASE.read_bytes()
    assert hashlib.sha256(base).hexdigest() == BASE_SHA
    outer, mods = decode(base, (12, 14, 34))
    database, system, controls = (mods[i] for i in (12, 14, 34))
    materials = material_names(database)
    original = outer.protos[0].gc(12)
    bump_versions(database, system, OLD, NEW)
    patch_lessons(database)
    patch_stack_queries(database, materials)
    patch_add_cap(system)
    patch_drag(controls, materials)
    packet = module_packet(database)
    set_string(outer.protos[0], 34, module_packet(controls).hex().upper().encode())
    set_string(outer.protos[0], 12, packet)
    offset_from_end = update_database_tag(
        system, outer, base, original, packet, old_version=OLD,
        edit_runtime=lambda data: edit_runtime(data, materials),
        edit_core=lambda core: replace_once(core, "local GAME_PATCH_VER='1.385'",
                                           "local GAME_PATCH_VER='1.386'"),
    )
    set_string(outer.protos[0], 14, module_packet(system).hex().upper().encode())
    body = outer.rebuild()
    offset = len(body) + len(base[-10:]) - offset_from_end
    assert body[offset:offset + len(packet)] == packet
    resource = rc4(body, ARCHIVE_CIPHER) + base[-10:]
    OUTPUT.write_bytes(resource)
    print(OUTPUT, len(resource), hashlib.sha256(resource).hexdigest())


if __name__ == "__main__":
    build()
