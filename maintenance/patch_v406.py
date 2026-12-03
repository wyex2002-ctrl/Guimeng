"""Build v1.406 with dead call-frame registers explicitly initialised."""

from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from ljtool import rc4
from patch_v201 import set_string
from patch_v372 import ARCHIVE_CIPHER, bump_versions, module_packet, update_database_tag
from patch_v392 import HERE, edit_source
from patch_v405_test import OUTPUT as BASE
from register_gaps_v406 import Flow, captures, compact_render_hook, repair
from resource_tools import decode


BASE_SHA = '34bdee1531403d120a77b6afbf58e5ef3d90ed52d1ee65ba83e9f88b2dd404bd'
OUTPUT = HERE / 'game_v406.res'
OLD, NEW = b'1.405', b'1.406'


def build(base_path, output, report):
    base = base_path.read_bytes()
    if sha256(base).hexdigest() != BASE_SHA:
        raise ValueError('Expected the isolated v1.405 resource')
    outer, modules = decode(base, range(2, 86, 2))
    original = outer.protos[0].gc(12)
    counts, details = {}, {}
    for mid, module in modules.items():
        tally = Counter(protos=len(module.protos))
        detail = {}
        for p, captured in zip(module.protos, captures(module), strict=True):
            reviewed, compact = {}, []
            original_proto = p
            if (mid, p.idx) == (12, 18047):
                # The ranged chant jumps over coordinate lookup. Its second
                # mode check skips teleport in this branch, so the unused
                # second coordinate can start as nil before either path.
                flow = Flow(p, captured)
                assert flow.ops[57:60] == ['GGET', 'MOV', 'CALL']
                assert p.gc(flow.fields[57][3]) == b'__gm_merc_chant_v253'
                assert flow.missing(recorder=False)[57] & (1 << 6)
                reviewed[57] = 1 << 6
            if (mid, p.idx) == (34, 27):
                p = compact_render_hook(p, captured)
                compact = list(range(552, 556))
            new, padded, jumps, remaining = repair(p, captured, reviewed)
            if padded or jumps or compact or remaining:
                detail[p.idx] = {'initialised': padded, 'jump_boundaries': jumps,
                                 'compacted': compact, 'remaining': remaining}
            if padded or jumps or compact:
                module.protos[p.idx] = new
                tally['repaired_protos'] += 1
                tally['padded_calls'] += len(padded)
                tally['jump_boundaries'] += len(jumps)
                tally['compacted_calls'] += bool(compact)
                tally['inserted_instructions'] += new.nbc - original_proto.nbc
            tally['remaining_calls'] += len(remaining)
        counts[mid], details[mid] = dict(tally), detail
    database, system = modules[12], modules[14]
    bump_versions(database, system, OLD, NEW)
    packet = module_packet(database)
    set_string(outer.protos[0], 12, packet)
    for mid, module in modules.items():
        if mid not in (12, 14) and counts[mid].get('repaired_protos'):
            set_string(outer.protos[0], mid, module_packet(module).hex().upper().encode('ascii'))
    offset = update_database_tag(
        system, outer, base, original, packet, old_version=OLD,
        edit_runtime=lambda source: edit_source(source, '-- Guimeng v1.405 runtime helper',
                                                '-- Guimeng v1.406 runtime helper'),
        edit_core=lambda core: edit_source(core, "local GAME_PATCH_VER='1.405'",
                                           "local GAME_PATCH_VER='1.406'"),
    )
    set_string(outer.protos[0], 14, module_packet(system).hex().upper().encode('ascii'))
    body = outer.rebuild()
    start = len(body) + len(base[-10:]) - offset
    assert body[start:start + len(packet)] == packet
    result = rc4(body, ARCHIVE_CIPHER) + base[-10:]
    output.write_bytes(result)
    record = {'version': NEW.decode(), 'base_sha256': BASE_SHA, 'sha256': sha256(result).hexdigest(),
              'modules': counts, 'sites': details}
    report.write_text(json.dumps(record, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')
    print(output, len(result), record['sha256'])
    print('Patched', sum(row.get('padded_calls', 0) for row in counts.values()),
          'calls. Remaining candidates:', sum(row['remaining_calls'] for row in counts.values()))


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--base', type=Path, default=BASE)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    parser.add_argument('--report', type=Path, default=HERE / 'build_v406.json')
    args = parser.parse_args()
    build(args.base, args.out, args.report)
