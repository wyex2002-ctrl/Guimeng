"""Compare the auto-battle panel against native large-map coordinates."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v460 import BASE, BASE_SHA, HERE, NEW, OLD, OUTPUT, edit_runtime
from test_v375 import embedded
from verify_v433 import runtime_and_core


def verify(resource, runtime, report):
    old, old_outer, old_modules, old_source = embedded(BASE, OLD.decode())
    data, outer, modules, source = embedded(resource, NEW.decode())
    assert sha256(old).hexdigest() == BASE_SHA and data[-10:] == old[-10:]
    assert runtime_and_core(source) == runtime_and_core(edit_runtime(old_source))
    assert [i for i in range(outer.protos[0].nkgc)
            if old_outer.protos[0].gc(i) != outer.protos[0].gc(i)] == [12, 14]
    for mid in modules:
        assert all(a.bc == b.bc and a.frame == b.frame for a, b in
                   zip(old_modules[mid].protos, modules[mid].protos, strict=True))
    assert b'local WAL_INTERVAL_MS=3000' in source
    map_layout = standalone(modules[12], trees(modules[12]), 186)
    boot = (HERE/'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('function() return exits end\nend','function() return exits end,E\nend')
    cases = (HERE/'autobattle_map_regression_v460.lua').read_text(encoding='utf-8-sig')
    outputs = {}
    with TemporaryDirectory(prefix='guimeng-map-v460-') as folder:
        work = Path(folder)
        files = {'old.res':old,'new.res':data,'old.lua':old_source,'new.lua':source,'map_layout.ljbc':map_layout}
        for name, body in files.items():
            (work/name).write_bytes(body)
        for mode, prefix in (('normal',''),('hot',"require('jit.opt').start('hotloop=1','hotexit=1')\n")):
            (work/'verify.lua').write_bytes((prefix+boot+'\n'+cases).encode('gbk'))
            result = run([str(runtime),'verify.lua'],cwd=work,capture_output=True,timeout=40)
            output = (result.stdout+result.stderr).decode('gbk','replace').strip()
            print(output,flush=True)
            assert result.returncode == 0 and output.count('PASS ') == 3, (mode,output)
            outputs[mode] = output.splitlines()
    report.write_text(json.dumps({'version':'v1.460','base':'v1.459','base_sha256':BASE_SHA,
                                  'sha256':sha256(data).hexdigest(),'bytes':len(data),
                                  'windows_x86_luajit_2_0':outputs,'all_passed':True},
                                 ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--runtime',type=Path,required=True)
    parser.add_argument('--resource',type=Path,default=OUTPUT)
    parser.add_argument('--report',type=Path,default=HERE.parent/'docs/reports/validation_v460.json')
    args=parser.parse_args()
    verify(args.resource,args.runtime.resolve(),args.report)
