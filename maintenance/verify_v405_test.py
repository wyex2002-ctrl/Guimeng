"""Verify the frame ABI and list possible register gaps across game.res."""

from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from ljdis import OPS
from ljtool import Proto
from native_test_utils import standalone, trees
from patch_v139 import ad, rebuild_proto
from patch_v405_test import BASE, BASE_SHA, FRAME, OUTPUT, entry
from resource_tools import decode
from test_v296 import check_uninit_and_maxslot
from test_v375 import embedded


PROBE = """
assert(jit.version:match('^LuaJIT 2%.0') and jit.arch=='x86' and jit.status())
local raw=assert(loadfile('frame.ljbc'))
local state,calls={},0
debug.setupvalue(raw,1,state)
local function hook(phase)
 assert(phase=='prepare')
 calls=calls+1
 return true,false
end
local function check()
 local prior=calls
 assert(raw(nil)==nil and calls==prior+1)
 assert(raw(17)==17 and calls==prior+1)
end
for _,mode in ipairs({'normal','hot'}) do
 if mode=='hot' then require('jit.opt').start('hotloop=1','hotexit=1') end
 state.__gm_perf_phase_v186=hook
 for _=1,200 do check() end
 state.__gm_perf_phase_v186=nil
 local saved=calls
 assert(raw(nil)==nil and calls==saved)
 state.__gm_perf_phase_v186=true
 assert(raw(nil)==nil and calls==saved)
 assert(jit.status())
 print('FRAME_ABI_PASS',mode,jit.version)
end
"""


def scan(modules):
    summary, findings = {}, {}
    for mid, module in modules.items():
        counts = Counter()
        detail = {}
        for p in module.protos:
            gaps = check_uninit_and_maxslot(p)
            zero_jumps = [pc for pc, word in enumerate(p.bc)
                          if OPS[word & 255] == 'JMP' and (word >> 8 & 255) == 0]
            counts['call_sites'] += len(gaps)
            counts['jmp_a0_sites'] += len(zero_jumps)
            counts['protos_with_call_sites'] += bool(gaps)
            if gaps or zero_jumps:
                detail[p.idx] = {'call_sites': gaps, 'jmp_a0_pcs': zero_jumps}
        summary[mid] = {'protos': len(module.protos), **counts}
        findings[mid] = detail
    return summary, findings


def verify(base, resource, runtime, report, details):
    old_bytes, new_bytes = base.read_bytes(), resource.read_bytes()
    assert sha256(old_bytes).hexdigest() == BASE_SHA
    assert old_bytes[-10:] == new_bytes[-10:]
    before, old = decode(old_bytes, range(2, 86, 2))
    after, new = decode(new_bytes, range(2, 86, 2))
    assert before.protos[0].bc == after.protos[0].bc
    assert [i for i in range(before.protos[0].nkgc)
            if before.protos[0].gc(i) != after.protos[0].gc(i)] == [12, 14]
    for mid in new:
        assert len(old[mid].protos) == len(new[mid].protos)
        for p, q in zip(old[mid].protos, new[mid].protos, strict=True):
            if (mid, p.idx) == (14, FRAME):
                continue
            assert p.bc == q.bc, (mid, p.idx)
            if mid not in (12, 14):
                assert p.raw == q.raw, (mid, p.idx)
    old_frame, frame = old[14].protos[FRAME], new[14].protos[FRAME]
    assert frame.bc[2:11] == entry(frame, 1)
    reverse = Proto(frame.raw, frame.idx)
    reverse.bc[2:11] = entry(reverse, 27)
    assert rebuild_proto(reverse) == old_frame.raw
    assert check_uninit_and_maxslot(old_frame)[:2] == [(6, 'CALL', 28, list(range(1, 27))),
                                                    (10, 'CALL', 27, list(range(1, 27)))]
    assert all(pc not in (6, 10) for pc, *_ in check_uninit_and_maxslot(frame))

    embedded(resource, '1.405')  # Check the embedded signed database against the rebuilt bytes.
    with TemporaryDirectory(prefix='guimeng-frame-v405-') as directory:
        path = Path(directory)
        # Keep the original entry dispatch and replace the rest with parameter returns.
        branch = 2 + (frame.bc[1] >> 16) - 32768
        (path / 'frame.ljbc').write_bytes(standalone(new[14], trees(new[14]), FRAME,
                                                   {11: ad('RET1', 0, 2), branch: ad('RET1', 0, 2)}))
        (path / 'verify.lua').write_text(PROBE, encoding='ascii')
        probe = run([str(runtime.resolve()), 'verify.lua'], cwd=path, check=True,
                    capture_output=True, text=True, timeout=30).stdout.splitlines()
        assert len(probe) == 2 and all('FRAME_ABI_PASS' in line for line in probe)
        print(*probe, sep='\n', flush=True)

    summary, findings = scan(new)
    if details:
        details.write_text(json.dumps(findings, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    report.write_text(json.dumps({
        'baseline': BASE_SHA, 'candidate': sha256(new_bytes).hexdigest(),
        'frame_prefix_probes': probe, 'modules': summary, 'fixed_call_sites': ['14/428:6', '14/428:10'],
        'scan_scope': 'Possible statically uninitialized slots below CALL and raw JMP A=0. '
                      'Candidates require local liveness review and are not runtime crash proof.',
    }, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('Scanned', len(summary), 'modules,', sum(row['protos'] for row in summary.values()), 'prototypes')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--base', type=Path, default=BASE)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--runtime', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--details', type=Path)
    args = parser.parse_args()
    verify(args.base, args.resource, args.runtime, args.report, args.details)
