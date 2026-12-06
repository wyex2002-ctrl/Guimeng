"""Audit the final resource and exercise real bytecode with the x86 LuaJIT runner."""

from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from bytecode_relocate import BRANCHES
from native_test_utils import standalone, trees
from patch_v424 import BASE, BASE_SHA, HERE, MODULES, NEW, OLD, OUTPUT, jump_changes, prepare_proto
from register_gaps_v406 import Flow, captures, initialisers, registers
from resource_tools import decode
from test_v375 import embedded


def target(pc, instruction):
    return pc + 1 + (instruction >> 16) - 32768


def check_code(old, new, flow, jumps, padding):
    offsets, prefix = [], []
    position = 0
    for pc in range(old.nbc):
        offsets.append(position)
        words = initialisers(padding.get(pc, 0))
        prefix.append(len(words))
        assert new.bc[position:position + len(words)] == words
        position += len(words) + 1
    assert position == new.nbc
    assert (old.flags, old.params, old.frame, old.uv) == (new.flags, new.params, new.frame, new.uv)
    for pc, instruction in enumerate(old.bc):
        at = offsets[pc] + prefix[pc]
        changed = new.bc[at]
        if flow.ops[pc] in BRANCHES:
            assert changed & 65535 == ((instruction & 0xff) | jumps[pc] << 8
                                        if pc in jumps else instruction & 65535)
            assert target(at, changed) == offsets[target(pc, instruction)]
        else:
            assert changed == instruction


MERC_CASE = r"""
local merc={等级=70}
_G['佣兵头像']={可视=true}
_G['Ux雌']={佣兵对象=merc,啾啾啵啵=function() return {} end}
_G['是否为调试版']=function() return false end
local bonus={主角额外经验=0,佣兵额外经验=0}
local item={附加=bonus}
local box={道具=item}
_G['物品格子15']=box
for _,name in ipairs({'old_merc.ljbc','new_merc.ljbc'}) do
 require('jit').flush()
 local merc_experience=assert(loadfile(name))
 bonus.佣兵额外经验=0
 for i=1,200 do
  box.道具=item
  if i%4==0 then box.道具=nil end
  assert(merc_experience(7,147)==0)
  assert(merc_experience(7,146)==0)
 end
 print('MERC_EXP',name,bonus.佣兵额外经验)
 if name=='new_merc.ljbc' then assert(bonus.佣兵额外经验==1050) end
end
print('MERC_PASS cap, empty slot, rejected source, and accumulated experience')
"""

DRAW_CASE = r"""
local normal,advanced=0,0
_G['L常量']={混合_灯光=1,混合_默认=0}
local sprite={
  置颜色=function() end, 置混合模式=function() end,
  显示=function(_,x,y,...) assert(x==7 and y==9 and select('#',...)==0); normal=normal+1 end,
  显示_高级=function(_,x,y,z,w,h)
   assert(x==7 and y==9 and z==1 and w==2 and h==3); advanced=advanced+1
  end,
}
local slot={道具={名称='祝福油',精灵=sprite}}
local draw=assert(loadfile('draw.ljbc'))
assert(draw(slot,false,7,9,nil,nil,nil))
assert(draw(slot,true,7,9,1,2,3))
assert(normal==2 and advanced==2)
print('DRAW_PASS ordinary icon needs only x/y, advanced icon retains three additional values')
"""


def native_cases(runtime, old, new, baseline, payload, old_runtime, new_runtime):
    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('function() return exits end', 'function() return exits end,E')
    fake_disk, wal = (HERE / 'v379/regression_dual.lua').read_text(encoding='utf-8-sig').split('-- run cases --', 1)
    boot = boot.replace('local files={}\n', 'local files={}\n' + fake_disk)
    boot = boot.replace('return {QueryPerformanceCounter=handle.QueryPerformanceCounter,\n'
                        '            QueryPerformanceFrequency=handle.QueryPerformanceFrequency}',
                        'return fake_kernel(handle)')
    outputs = {}
    with TemporaryDirectory(prefix='guimeng-v424-') as directory:
        folder = Path(directory)
        for name, data in {'old.res': baseline, 'new.res': payload,
                           'old.lua': old_runtime, 'new.lua': new_runtime}.items():
            (folder / name).write_bytes(data)
        for name, module in (('old', old[12]), ('new', new[12])):
            (folder / f'{name}_merc.ljbc').write_bytes(standalone(module, trees(module), 18041))
        controls = new[34]
        (folder / 'draw.ljbc').write_bytes(standalone(controls, trees(controls), 26))
        loads = []
        for mid, module in new.items():
            name = f'm{mid}.ljbc'
            (folder / name).write_bytes(module.raw)
            loads.append(f"assert(loadfile('{name}'))")
        for name, options in (('normal', ''), ('hot', "require('jit.opt').start('hotloop=1','hotexit=1')\n")):
            script = options + '\n'.join(loads) + '\ndo\n' + MERC_CASE + DRAW_CASE + '\nend\n' + boot + '\n' + wal
            (folder / 'verify.lua').write_bytes(script.encode('gbk'))
            result = run([str(runtime.resolve()), 'verify.lua'], cwd=folder, timeout=90, capture_output=True)
            outputs[name] = result.stdout.decode('gbk', errors='replace').splitlines()
            print(name, *outputs[name], sep='\n', flush=True)
            if result.stderr:
                print(result.stderr.decode('gbk', errors='replace'), flush=True)
            result.check_returncode()
            assert any('MERC_PASS' in line for line in outputs[name])
            assert any('DRAW_PASS' in line for line in outputs[name])
            assert any('incomplete write and marker' in line for line in outputs[name])
    return outputs


def verify(resource, runtime, report):
    baseline, before, _, old_runtime = embedded(BASE, OLD.decode())
    payload, after, _, new_runtime = embedded(resource, NEW.decode())
    assert sha256(baseline).hexdigest() == BASE_SHA and baseline[-10:] == payload[-10:]
    assert b'local WAL_INTERVAL_MS=3000' in new_runtime
    _, old = decode(baseline, MODULES)
    _, new = decode(payload, MODULES)
    assert before.protos[0].bc == after.protos[0].bc
    totals = Counter()
    edited_modules, uncertain, sites = {}, [], {}
    for mid, module in old.items():
        counts = Counter()
        for p, q, captured in zip(module.protos, new[mid].protos, captures(module), strict=True):
            prepared = prepare_proto(mid, p)
            source, patched = Flow(prepared, captured), Flow(q, captured)
            jumps, padding, _ = jump_changes(source)
            if jumps:
                counts['prototypes'] += 1
                counts['jump_boundaries'] += len(jumps)
                counts['zero_boundaries'] += sum(source.fields[pc][0] == 0 for pc in jumps)
                counts['added_initialisers'] += sum(len(initialisers(mask)) for mask in padding.values())
                sites[f'{mid}/{p.idx}'] = {
                    'boundaries': {pc: [source.fields[pc][0], new_a] for pc, new_a in jumps.items()},
                    'padding': {pc: list(registers(mask)) for pc, mask in padding.items()},
                }
            check_code(prepared, q, source, jumps, padding)
            if p is not prepared:
                assert (mid, p.idx) == (34, 27)
                counts['unused_draw_arguments_cleared'] += 3
            if mid not in (12, 14):
                assert p.kraw == q.kraw
            prior = Flow(p, captured)
            assert not list(prior.gaps(prior.missing(recorder=False)))
            assert not list(prior.gaps(prior.missing()))
            assert not list(patched.gaps(patched.missing(recorder=False)))
            assert not list(patched.gaps(patched.missing()))
            remaining, unused, unproven = jump_changes(patched)
            assert not remaining and not unused, (mid, p.idx, remaining)
            uncertain.extend([mid, p.idx, pc, dest, list(registers(mask))] for pc, dest, mask in unproven)
        if counts:
            edited_modules[mid] = dict(counts)
            totals.update(counts)
    assert sites['12/275']['boundaries'][431] == [0, 12]
    assert sites['12/18041']['boundaries'][140] == [1, 5]
    assert [i for i in range(before.protos[0].nkgc) if before.protos[0].gc(i) != after.protos[0].gc(i)] == sorted(
        {12, 14, *edited_modules})
    print(dict(totals), f'{len(uncertain)} unproven edges', flush=True)
    outputs = native_cases(runtime, old, new, baseline, payload, old_runtime, new_runtime)
    data = {
        'version': NEW.decode(), 'base_sha256': BASE_SHA, 'sha256': sha256(payload).hexdigest(), 'bytes': len(payload),
        'modules': len(new), 'prototypes': sum(len(mod.protos) for mod in new.values()),
        'call_gaps_before': 0, 'call_gaps_after': 0, 'proven_jump_cuts_after': 0,
        'totals': dict(totals), 'edited_modules': edited_modules,
        'unproven_edges_after': uncertain, 'native_cases': outputs, 'jump_sites': sites,
    }
    report.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--runtime', type=Path, required=True)
    parser.add_argument('--report', type=Path, default=HERE / 'validation_v424.json')
    args = parser.parse_args()
    verify(args.resource, args.runtime, args.report)
