"""Fix the Laishi special skill and signed-stack paths."""
import hashlib

from ljtool import rc4
from patch_v139 import abc, ad, gcid
from patch_v201 import set_string
from patch_v289 import splice
from patch_v363 import TRANSACTION_EVENT, small_key, story_check, transaction_fragment
from patch_v372 import ARCHIVE_CIPHER, bump_versions, module_packet, update_database_tag
from patch_v374 import replace_once
from patch_v387 import HERE, OUTPUT as BASE
from resource_tools import decode

OUTPUT = HERE / "game_v388.res"
BASE_SHA = "19e243b433e4b56f5ce301ce8c7ef9fa53f5d6e0b35d7040c2fe29e0673393d8"
OLD, NEW = b"1.387", b"1.388"
CLASS_SCRIPTS = (1427, 1430, 1433, 1436, 1442, 1445, 1448, 1451, 1454,
                 1457, 1460, 1478, 1481, 1484, 1614, 2804, 3835, 3850, 3853)
FUSION_SCRIPTS = (3841, 3844, 3847)


def native_skill_call(p, pc, base, action, args, *, phase="learned_skill",
                      setup=(), old=(), success=None, reject_nil=False):
    """Run one protected database action and keep the original other-story path."""
    code = story_check(p, base, "ISNES", "来世续缘")
    start = len(code)
    code += [
        ad("GGET", base, gcid(p, TRANSACTION_EVENT)), ad("ISF", 0, base), 0,
        *setup,
        ad("KSTR", base + 1, gcid(p, phase)), ad("KSTR", base + 2, gcid(p, action)),
    ]
    for i, arg in enumerate(args, base + 3):
        if arg is None:
            continue
        code.append(ad("KSTR", i, gcid(p, arg)) if isinstance(arg, str) else ad("MOV", i, arg))
    code += [abc("CALL", base, 2, 3 + len(args)), ad("IST", 0, base), 0]
    accepted, denied = len(code) - 1, len(code)
    code += [ad("UCLO", 0, 32768)]
    if reject_nil:
        code += [ad("RET0", 0, 1)]
    else:
        code += [ad("KPRI", base, 1), ad("RET1", base, 2)]
    fallback = len(code)
    code += list(old)
    target = (pc, fallback) if success is None else success
    return code, [(pc, 2, (pc, fallback), base), (pc, 5, (pc, fallback), base),
                  (pc, start + 2, (pc, denied), base), (pc, accepted, target, base)]


def skip_for_laishi(p, pc, base, after):
    code = story_check(p, base, "ISNES", "来世续缘") + [0, p.bc[pc]]
    return code, [(pc, 2, (pc, 7), base), (pc, 5, (pc, 7), base), (pc, 6, after, base)]


def patch_special_skills(database):
    p = database.protos[7033]
    base = p.frame
    p.frame += 6
    assert p.bc[34] == abc("TSETS", 1, 0, small_key(p, "防御"))
    # Authorize the lesson before charging the original NPC fee.
    setup = [
        ad("GGET", base + 3, gcid(p, "Ux雌")),
        abc("TGETS", base + 3, base + 3, small_key(p, "啾啾啵啵")),
        abc("CALL", base + 3, 2, 1),
        abc("TGETS", base + 3, base + 3, small_key(p, "技能")),
        abc("TGETS", base + 4, base + 3, small_key(p, "防御")),
        ad("IST", 0, base + 4), 0,
        ad("TDUP", base + 5, p.bc[33] >> 16),
    ]
    code, jumps = native_skill_call(p, 24, base, "new", (None, "防御", None),
                                    setup=setup, old=[p.bc[24]], reject_nil=True)
    jumps.append((24, 9 + 6, jumps[2][2], base))
    jump, skip = skip_for_laishi(p, 29, base, 35)
    database.protos[7033] = splice(p, {24: code, 29: jump}, jumps + skip)

    for index in FUSION_SCRIPTS:
        p = database.protos[index]
        base = p.frame
        p.frame += 6
        assert p.bc[17] == abc("TSETS", 3, 2, small_key(p, "主灵融合"))
        setup = [abc("TGETS", base + 3, 1, small_key(p, "技能")),
                 ad("TDUP", base + 5, p.bc[16] >> 16)]
        code, jumps = native_skill_call(p, 11, base, "new", (None, "主灵融合", None),
                                        setup=setup, old=[p.bc[11]])
        skip, branches = skip_for_laishi(p, 15, base, 18)
        edits = {11: code, 15: skip}
        jumps += branches
        for pc in (52, 87):
            assert p.bc[pc] == abc("TSETB", 3, 2, 3)
            # Reusing a rank book must leave it in the bag if that rank is available.
            current = base + 3
            setup = [abc("TGETB", current, 2, 3), ad("ISNEP", current, 0), 0,
                     ad("KSHORT", current, 3), ad("ISGE", current, 3), 0]
            edits[pc], branches = native_skill_call(p, pc, base, "limit", (2, "主灵融合", 3),
                                                    setup=setup, old=[p.bc[pc]], success=pc + 1)
            branches += [(pc, 11, (pc, 13), base), (pc, 14, branches[2][2], base)]
            jumps += branches
        database.protos[index] = splice(p, edits, jumps)

    p = database.protos[322]
    display = p.frame
    p.frame += 1
    assert p.bc[40] == abc("TSETB", 5, 3, 3)
    # Rendering can supply the old default without changing a saved skill row.
    database.protos[322] = splice(p, {
        36: [abc("TGETB", display, 3, 3)], 37: [ad("ISNEP", display, 0)],
        39: [ad("KSHORT", display, 3)], 40: [],
        43: [ad("MOV", 7, display)], 54: [ad("MOV", 12, display)],
    })


def patch_class_scripts(database):
    for index in CLASS_SCRIPTS:
        p = database.protos[index]
        base = p.frame
        p.frame += 4
        assert p.bc[315] == abc("TSETS", 4, 1, small_key(p, "技能"))
        gate, jumps = native_skill_call(p, 255, base, "ready", (),
                                        phase="check_skill", old=[p.bc[255]], reject_nil=True)
        replace, branches = native_skill_call(p, 314, base, "reset", (1,), phase="class_skills",
                                              old=[p.bc[314]], success=316, reject_nil=True)
        skip, more = skip_for_laishi(p, 325, base, 343)
        database.protos[index] = splice(p, {255: gate, 314: replace, 325: skip},
                                       jumps + branches + more)


def patch_stack_compare(module, index):
    p = module.protos[index]
    # The stock comparison already knows which table is the extra data.
    # Ignore the seal in that table and keep the existing gameplay comparisons.
    signature = gcid(p, "__gm_isig")
    edits, branches = {}, []
    for pc, fallthrough in ((33, 59), (67, 84)):
        assert p.bc[pc] == ad("ISEQS", 7, gcid(p, "商店目标"))
        edits[pc] = [ad("ISEQS", 7, signature), 0, p.bc[pc]]
        branches.append((pc, 1, fallthrough, p.frame))
    module.protos[index] = splice(p, edits, branches)


def patch_stack_merge(module, index, pc, args, after, rejected):
    p = module.protos[index]
    base = p.frame
    p.frame += 6
    assert p.gc(p.bc[pc] >> 16 & 255) == "数量".encode("gbk")
    fragment, branches = transaction_fragment(
        p, pc, base, "merge_stacks", "count", args, rejected=rejected, skip_original=True)
    branches = [(source, offset, after if destination == pc + 1 else destination, reg)
                for source, offset, destination, reg in branches]
    module.protos[index] = splice(p, {pc: fragment + [p.bc[pc]]}, branches)


def patch_rollback(system):
    p = system.protos[612]
    base = p.frame
    p.frame += 3
    key = small_key(p, "__gm_stack_count_v363")
    edits, branches = {}, []
    for pc, item, count in ((135, 22, 23), (357, 21, 22)):
        assert p.bc[pc] == abc("TSETS", count, item, small_key(p, "数量"))
        edits[pc] = [
            ad("UGET", base, 0), abc("TGETS", base, base, key), ad("ISF", 0, base), 0,
            ad("MOV", base + 1, item), ad("MOV", base + 2, count), abc("CALL", base, 2, 3),
            ad("IST", 0, base), 0, ad("KPRI", base, 1), ad("RET1", base, 2), p.bc[pc],
        ]
        branches += [(pc, 3, (pc, 11), base), (pc, 8, pc + 1, base)]
    system.protos[612] = splice(p, edits, branches)


def edit_core(core):
    core = replace_once(core, "local GAME_PATCH_VER='1.387'", "local GAME_PATCH_VER='1.388'")
    core = replace_once(core, "    changed[field]=value\n",
        "    local legacy_limit=field==3 and entry.values[3]==nil and value==0\n"
        "    if legacy_limit then value=math.max(3,entry.values[1]) end\n"
        "    changed[field]=value\n")
    core = replace_once(core, "(field==3 and value~=(entry.values[3] or -1)+1",
                        "(field==3 and not legacy_limit and value~=(entry.values[3] or -1)+1")
    source = (HERE / "skill_stack_v388.lua").read_text(encoding="utf-8-sig")
    return replace_once(core, " S.__gm_stack_count_v363=set_stack_count\n",
                        " S.__gm_stack_count_v363=set_stack_count\n" + source + "\n")


def edit_runtime(runtime):
    return replace_once(runtime, "  if phase=='check_skill' then",
        "  if phase=='class_skills' then return S.__gm_replace_class_skills_v388(name) end\n"
        "  if phase=='merge_stacks' then return S.__gm_merge_stacks_v388(name,quantity,amount) end\n"
        "  if phase=='check_skill' then").replace(OLD, NEW)


def build():
    base = BASE.read_bytes()
    assert hashlib.sha256(base).hexdigest() == BASE_SHA
    outer, modules = decode(base, (12, 14, 34))
    database, system, controls = (modules[i] for i in (12, 14, 34))
    original = outer.protos[0].gc(12)
    bump_versions(database, system, OLD, NEW)
    patch_special_skills(database)
    patch_class_scripts(database)
    patch_stack_compare(system, 606)
    patch_stack_compare(controls, 10)
    patch_stack_merge(system, 615, 72, (14, 8, 15), 76, 0)
    patch_stack_merge(controls, 11, 174, (8, 7, 16), 177, 2)
    patch_rollback(system)
    packet = module_packet(database)
    set_string(outer.protos[0], 12, packet)
    set_string(outer.protos[0], 34, module_packet(controls).hex().upper().encode())
    offset_from_end = update_database_tag(
        system, outer, base, original, packet, old_version=OLD,
        edit_runtime=edit_runtime, edit_core=edit_core,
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
