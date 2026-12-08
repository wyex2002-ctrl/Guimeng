"""Reproduce the strict hero proxy failure and exercise the new native log sites."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v139 import OPS, ad, jump
from patch_v475 import BASE, BASE_SHA, HERE, OUTPUT
from resource_tools import decode
from test_v375 import embedded


def verify(candidate, runtime):
    old, old_outer, _, old_source = embedded(BASE, '1.474')
    new, outer, _, new_source = embedded(candidate, '1.475')
    assert sha256(old).hexdigest() == BASE_SHA
    assert [i for i in range(outer.protos[0].nkgc)
            if outer.protos[0].gc(i) != old_outer.protos[0].gc(i)] == [12, 14, 22, 26, 34, 40]
    _, modules = decode(new, (12, 22, 26, 34, 40))
    data = {
        12: [('incoming', 10334, 565, 580, 6), ('hero_recover', 227, None, None, None),
             ('merc_recover', 265, 581, None, None), ('auto_hero', 20, 198, 227, None)],
        22: [('event', 44, 696, 870, 14), ('event_loss', 56, 257, 266, 16)],
        26: [('hero', 29, 568, 737, 17), ('hero_loss', 20, 207, 216, 13)],
        34: [('item', 4, 189, 203, 4)],
        40: [('buff_hp', 5, 153, 166, None), ('buff_damage', 5, 191, 208, None),
             ('buff_mp', 5, 380, 393, None), ('buff_item', 20, 911, None, None)],
    }
    # Verify the location of the passive HP/MP call pair and the buff constructor hook.
    for mid, index, label in ((12,20,b'recover_hint'),(40,20,b'item_buff')):
        p = modules[mid].protos[index]
        assert any(OPS[w&255]=='KSTR' and p.gc(w>>16)==label for w in p.bc)
    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')",1)[0]
    boot = boot.replace('function() return exits end\nend', 'function() return exits end,E\nend')
    cases = (HERE / 'combat_log_regression_v475.lua').read_text(encoding='utf-8-sig')
    modes = {}
    with TemporaryDirectory(prefix='guimeng-combat-v475-') as tmp:
        work = Path(tmp)
        for filename, resource, source in (('old',old,old_source),('new',new,new_source)):
            (work / f'{filename}.lua').write_bytes(source)
            (work / f'{filename}.res').write_bytes(resource)
        for mid, specs in data.items():
            mod = modules[mid]
            tree = trees(mod)
            for name, index, start, stop, value in specs:
                proto = mod.protos[index]
                if name == 'buff_item':
                    at = next(i for i,w in enumerate(proto.bc) if OPS[w&255]=='KSTR' and proto.gc(w>>16)==b'item_buff')
                    start, stop = at-3, at+4
                edits = {} if start is None else {0: jump(0,start,proto.frame)}
                if stop is not None:
                    edits[stop] = ad('RET0',0,1) if value is None else ad('RET1',value,2)
                (work / f'{name}.ljbc').write_bytes(standalone(mod,tree,index,edits,proto.frame))
        (work/'Log').mkdir()
        for mode in ('normal','hot'):
            (work/'Log'/'guimeng_combat_latest.txt').unlink(missing_ok=True)
            script = f'local mode={mode!r}\nlocal ok,msg=xpcall(function()\n' + boot + '\n' + cases
            script += '\nend,debug.traceback)\nif not ok then error(msg,0) end\n'
            (work/'verify.lua').write_bytes(script.encode('gbk'))
            result=run([str(runtime.resolve()),'verify.lua'],cwd=work,capture_output=True,timeout=50)
            output=(result.stdout+result.stderr).decode('utf-8','replace').strip()
            print(output)
            assert not result.returncode and 'COMBAT_V475_PASS' in output, (mode,output)
            modes[mode]=output
    return {'version':'v1.475','base':'v1.474','base_sha256':BASE_SHA,'sha256':sha256(new).hexdigest(),
            'bytes':len(new),'all_passed':True,'runtime_modes':modes}


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--resource',type=Path,default=OUTPUT)
    parser.add_argument('--runtime',type=Path,required=True)
    parser.add_argument('--report',type=Path)
    args=parser.parse_args()
    result=verify(args.resource,args.runtime)
    if args.report:
        args.report.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
