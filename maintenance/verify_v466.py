"""Run the existing auto-battle hover fixture with the new heading color."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from patch_v466 import BASE, BASE_SHA, HERE, NEW, OLD, OUTPUT, edit_runtime
from test_v375 import embedded
from verify_v433 import runtime_and_core
from verify_v465 import CASES


def verify(resource, runtime, report):
    old, before, old_modules, previous = embedded(BASE, OLD.decode())
    data, outer, modules, source = embedded(resource, NEW.decode())
    assert sha256(old).hexdigest() == BASE_SHA and old[-10:] == data[-10:]
    assert runtime_and_core(source) == runtime_and_core(edit_runtime(previous))
    assert [i for i in range(before.protos[0].nkgc) if before.protos[0].gc(i) != outer.protos[0].gc(i)] == [12, 14]
    for mid in (12, 14):
        assert all(a.bc == b.bc and a.frame == b.frame for a, b in
                   zip(old_modules[mid].protos, modules[mid].protos, strict=True))
    boot = (HERE/'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')",1)[0]
    boot = boot.replace('function() return exits end\nend','function() return exits end,E\nend')
    hover = CASES.split('\nlocal view=',1)[0]
    hover = hover.replace('#c(-4210753)点击切换\\n要使用', '#c(-7876885)点击切换\\n#c(-4210753)要使用')
    hover = hover.replace('the three gray lines', 'the sky blue heading, three gray lines')
    with TemporaryDirectory(prefix='guimeng-tooltip-v466-') as folder:
        path = Path(folder)
        (path/'new.res').write_bytes(data)
        (path/'new.lua').write_bytes(source)
        (path/'verify.lua').write_bytes((boot+hover).encode('gbk'))
        result = run([str(runtime),'verify.lua'],cwd=path,capture_output=True,timeout=30)
        output = (result.stdout+result.stderr).decode('gbk','backslashreplace').strip()
        print(output,flush=True)
        assert result.returncode == 0 and 'PASS actual hover callback' in output,output
    report.write_text(json.dumps({'version':'v1.466','base':'v1.465','base_sha256':BASE_SHA,
                                  'sha256':sha256(data).hexdigest(),'bytes':len(data),
                                  'heading_color':'#87CEEB','instruction_color':'#BFBFBF',
                                  'windows_x86_luajit_2_0':output.splitlines(),'all_passed':True},
                                 ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--runtime',type=Path,required=True)
    parser.add_argument('--resource',type=Path,default=OUTPUT)
    parser.add_argument('--report',type=Path,default=HERE.parent/'docs/reports/validation_v466.json')
    args = parser.parse_args()
    verify(args.resource,args.runtime.resolve(),args.report)
