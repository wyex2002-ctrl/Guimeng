"""Repair first character creation in the v1.371 guarded save chain."""

import argparse
import hashlib
import hmac
import re
from pathlib import Path

from ljtool import Proto, rc4
from patch_v139 import W, abc, ad, gcid, jump, rebuild_proto
from patch_v201 import set_string
from patch_v289 import splice
from patch_v363 import ARCHIVE_CIPHER, READY_EVENT, VERSION_PROTOS, module_packet, small_key
from resource_tools import decode


VERSION = 'v1.372'
BASE_PATH = W / 'game_v371.res'
BASE_SHA = '10dbf74543b467efc510ccd93d5c2a2ba5b9334d0fe216aa2a35a8b14f1e4e53'
CANDIDATE = W / 'game_v372.res'
CREATE_SAVE = '__gm_create_role_v372'
DROP_TABLE = '__gm_drop_table_v366'


def export_sandbox_callbacks(system):
    """Publish the two existing callbacks through the native sandbox whitelist."""
    proto = Proto(system.protos[421].raw, 421)
    setting = small_key(proto, 'script_setting')
    assert proto.bc[570] == abc('TSETS', 12, 11, setting)
    pairs = gcid(proto, 'pairs')
    assert proto.bc[571] == ad('GGET', 11, pairs)
    entry = []
    for name in (READY_EVENT, DROP_TABLE):
        key = small_key(proto, name)
        entry.extend((abc('TGETS', 13, 11, key), abc('TSETS', 13, 12, key)))
    entry.append(proto.bc[571])
    system.protos[421] = splice(proto, {571: entry})


def patch_save_menu(database):
    """Return the real commit result for first saves, then publish the slot preview."""
    proto = Proto(database.protos[182].raw, 182)
    assert proto.bc[146] == ad('GGET', 5, gcid(proto, 'Ux雌'))
    assert proto.bc[160] == abc('TGETS', 5, 5, small_key(proto, '配置文件'))
    assert proto.bc[171] == abc('TGETS', 5, 5, small_key(proto, '技能切换'))
    assert proto.bc[176] == abc('TGETS', 5, 5, small_key(proto, '存档'))
    assert proto.bc[180] == abc('CALL', 5, 1, 4)

    # First creation is synchronous. Keep the slot invisible until Gly独.存档
    # confirms the protected writer finished, then run the original preview and
    # configuration updates. Other actions keep their original order and ABI.
    first_save = [ad('ISNES', 3, gcid(proto, CREATE_SAVE)), 0]
    first_save.extend(proto.bc[170:180])
    first_save.extend((abc('CALL', 5, 2, 4), ad('ISNEP', 5, 2), 0))
    failure_jump = len(first_save) - 1
    first_save.extend(proto.bc[146:163])
    first_save.extend((ad('KPRI', 5, 2), ad('RET1', 5, 2)))
    failure = len(first_save)
    first_save.extend((
        ad('GGET', 5, gcid(proto, 'Ux雌')),
        abc('TGETS', 5, 5, small_key(proto, '托管显示')),
        abc('TGETS', 5, 5, small_key(proto, '屏幕提示')),
        ad('KSTR', 6, gcid(proto, '角色创建失败，首次存档未提交')),
        ad('KSHORT', 7, 65535),
        abc('CALL', 5, 1, 3),
        ad('KPRI', 5, 1),
        ad('RET1', 5, 2),
    ))
    branches = [(146, 1, (146, len(first_save)), 5), (146, failure_jump, (146, failure), 5)]
    database.protos[182] = splice(proto, {146: first_save + [proto.bc[146]]}, branches)


def patch_creation(database):
    proto = Proto(database.protos[177].raw, 177)
    assert proto.bc[364] == abc('CALL', 9, 1, 3)
    call = [
        ad('GGET', 12, gcid(proto, 'Ux雌')),
        abc('TGETS', 12, 12, small_key(proto, '版本选择')),
        ad('ISNES', 12, gcid(proto, '来世续缘')),
        0,
        ad('KPRI', 12, 0),
        ad('KSTR', 13, gcid(proto, CREATE_SAVE)),
        abc('CALL', 9, 2, 5),
        ad('ISEQP', 9, 2),
        0,
        ad('RET0', 0, 1),
        proto.bc[364],
    ]
    branches = [(364, 3, (364, 10), 12), (364, 8, 365, 9)]
    database.protos[177] = splice(proto, {364: call}, branches)


def patch_drop_table_calls(database):
    """Preserve the v1.371 cache and its arguments in the database sandbox."""
    count = 0
    for original in database.protos:
        if original.nbc != 1172 or DROP_TABLE.encode('ascii') not in original.kgc:
            continue
        proto = Proto(original.raw, original.idx)
        key = gcid(proto, DROP_TABLE)
        assert proto.bc[664:668] == [
            ad('GGET', 9, gcid(proto, 'Sys')),
            abc('TGETS', 9, 9, small_key(proto, 'get')),
            ad('KSTR', 10, key),
            abc('CALL', 9, 2, 2),
        ]
        proto.bc[664:668] = [
            ad('GGET', 9, key), ad('IST', 0, 9), jump(666, 668, 12), ad('RET0', 0, 1),
        ]
        database.protos[proto.idx] = Proto(rebuild_proto(proto), proto.idx)
        count += 1
    assert count == 247


def replace_line(source, prefix, value):
    pattern = rb'(?m)^' + re.escape(prefix) + rb'(.*)$'
    matches = re.findall(pattern, source)
    if len(matches) != 1:
        raise ValueError('Unexpected database guard layout in v1.371.')
    return re.sub(pattern, lambda _: prefix + value, source)


def transform_core(data):
    """Apply the v1.371 loader's symmetric payload transform."""
    state = 167
    result = bytearray(len(data))
    for index, value in enumerate(data):
        state = (state * 33 + 93 + index) & 255
        result[index] = value ^ state
    return bytes(result)


def normalize_native_save(runtime):
    # The native reader decodes these DAT sections after the validation hook.
    # Move that decoding ahead of validation. WAL sections are already tables.
    validate = b'  local ok,reason=api.validate_decoded_save(data)'
    unpack_fields = """  local function unpack_native_field(index,key,item_encoding)
   local packed=data[index]
   if type(packed)~='string' then return end
   local unpacked_ok,unpacked=pcall(function()
    local plain=G_ROOT.核心.加解密_f(packed,key,false,item_encoding)
    if type(plain)=='string' then return table.loadstring(plain) end
   end)
   if unpacked_ok and type(unpacked)=='table' then data[index]=unpacked end
  end
  if type(data)=='table' then
   unpack_native_field(1,'dm_game_key',true)
   local saved_info=type(data[4])=='table' and data[4].save_info
   if type(saved_info)=='table' then
    unpack_native_field(8,saved_info.uid,false)
   end
  end
""".encode('gbk')
    assert runtime.count(validate) == 1
    return runtime.replace(validate, unpack_fields + validate)


def update_database_tag(system, outer, base, original_packet, packet, *,
                        old_version=b'1.371', edit_runtime=None, edit_core=None):
    proto = system.protos[781]
    slot, = (i for i in range(proto.nkgc) if isinstance(proto.gc(i), bytes)
             and proto.gc(i).startswith(b'-- Guimeng v' + old_version + b' runtime helper'))
    runtime = proto.gc(slot)
    block, = re.finditer(rb"(?m)^  local _p=table\.concat\(\{\n"
                        rb"((?:   \[\[[0-9A-F]+\]\],\n)+)  \}\)\n", runtime)
    packed = bytes.fromhex(b''.join(re.findall(rb'\[\[([0-9A-F]+)\]\]', block[1])).decode('ascii'))
    core = transform_core(packed)
    key, = re.findall(rb"(?m)^\s*local AC_SECRET='([a-f0-9]{64})'$", core)

    def database_tag(data):
        return hmac.new(key, b'DATABASE_RESOURCE\0' + data, hashlib.sha256).hexdigest()[:32].upper().encode()

    original_tag = b"'" + database_tag(original_packet) + b"'"
    if b' local database_tag=' + original_tag + b'\n' not in core:
        raise ValueError('The base resource did not match its embedded database signature.')
    if edit_core is not None:
        core = edit_core(core)

    body = outer.rebuild()
    assert body.count(packet) == 1
    from_end = len(body) + len(base[-10:]) - body.index(packet)
    core = replace_line(core, b' local database_from_end=', str(from_end).encode())
    core = replace_line(core, b' local database_length=', str(len(packet)).encode())
    core = replace_line(core, b' local database_tag=', b"'" + database_tag(packet) + b"'")
    packed_hex = transform_core(core).hex().upper().encode('ascii')
    chunks = b''.join(b'   [[' + packed_hex[i:i + 4096] + b']],\n'
                      for i in range(0, len(packed_hex), 4096))
    runtime = runtime[:block.start(1)] + chunks + runtime[block.end(1):]

    if edit_runtime is None:
        # The native sandbox now exports the predicate. Retire the v1.371 attempt
        # to expose it through the root global table.
        root_export = b'\n G_ROOT.__gm_persistence_ready_v363=save_ready_for_story'
        root_diagnostic = b"..' g_persist='..type(G_ROOT.__gm_persistence_ready_v363)"
        assert runtime.count(root_export) == runtime.count(root_diagnostic) == 1
        runtime = runtime.replace(root_export, b'').replace(root_diagnostic, b'')
        runtime = normalize_native_save(runtime).replace(b'1.371', b'1.372')
    else:
        runtime = edit_runtime(runtime)
    set_string(proto, slot, runtime)
    return from_end


def bump_versions(database, system, old=b'1.371', new=b'1.372'):
    updates = set()
    for index in VERSION_PROTOS:
        proto = database.protos[index]
        for slot in range(proto.nkgc):
            value = proto.gc(slot)
            if isinstance(value, bytes) and old in value:
                set_string(proto, slot, value.replace(old, new))
                updates.add(index)
    assert {76, 22232} <= updates

    for proto in system.protos:
        if proto.idx == 781:
            continue
        for slot in range(proto.nkgc):
            value = proto.gc(slot)
            if isinstance(value, bytes) and (b'Guimeng v' + old in value or b'Guimeng patch v' + old in value):
                set_string(proto, slot, value.replace(old, new))


def build(output):
    base = BASE_PATH.read_bytes()
    if hashlib.sha256(base).hexdigest() != BASE_SHA:
        raise ValueError('Expected the v1.371 resource from the imported maintenance kit.')
    outer, modules = decode(base, (12, 14))
    database, system = modules[12], modules[14]
    original_packet = outer.protos[0].gc(12)
    export_sandbox_callbacks(system)
    patch_save_menu(database)
    patch_creation(database)
    patch_drop_table_calls(database)
    bump_versions(database, system)
    packet = module_packet(database)
    set_string(outer.protos[0], 12, packet)
    from_end = update_database_tag(system, outer, base, original_packet, packet)
    set_string(outer.protos[0], 14, module_packet(system).hex().upper().encode())
    body = outer.rebuild()
    offset = len(body) + len(base[-10:]) - from_end
    assert body[offset:offset + len(packet)] == packet
    result = rc4(body, ARCHIVE_CIPHER) + base[-10:]
    _, result_modules = decode(result, (12, 14))
    assert result_modules[12].raw == database.rebuild()
    assert result_modules[14].raw == system.rebuild()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(result)
    print(f'{VERSION} {len(result)} bytes SHA-256 {hashlib.sha256(result).hexdigest()}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=CANDIDATE)
    build(parser.parse_args().output)
