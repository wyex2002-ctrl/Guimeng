"""Compare the native XP awards before and after removing the extra multiplier."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v139 import ad
from patch_v469 import BASE, BASE_SHA, EXP, HERE, NEW, OLD, OUTPUT
from resource_tools import decode
from test_v375 import embedded

CASES = """
local scale=version=='old' and 2 or 1
local function check_award(kind, amount, hero_expected, merc_expected)
 local before_h,before_m=hero.属性.经验值,merc.属性.当前经验值
 local sum_h,sum_m=totals.hero_xp,totals.merc_xp
 notices={}
 award(3,amount,kind)
 eq(hero.属性.经验值-before_h,hero_expected)
 eq(merc.属性.当前经验值-before_m,merc_expected)
 eq(totals.hero_xp-sum_h,hero_expected)
 eq(totals.merc_xp-sum_m,merc_expected)
 eq(notices[1],'佣兵获得经验值 '..merc_expected)
 eq(notices[2],'获得经验值 '..hero_expected)
end
check_award(2,300,150*scale,15*scale)
check_award(1,150,math.ceil(7.5*scale),75*scale)
U.主角死亡惩罚=-0.5
check_award(2,300,75*scale,math.ceil(7.5*scale))
U.主角死亡惩罚=0
local before_h,before_m=hero.属性.经验值,merc.属性.当前经验值
local sum_h,sum_m=totals.hero_xp,totals.merc_xp
award(3,500,1,'聚灵符咒_灵领取')
local claim_h,claim_m=hero.属性.经验值-before_h,merc.属性.当前经验值-before_m
assert(claim_h+claim_m>0)
eq(totals.hero_xp,sum_h)
eq(totals.merc_xp,sum_m)
eq(exit_count(),0)
print('PASS '..version..' native XP, mercenary split, death penalty, receipts and talisman claim')
return claim_h,claim_m
"""


def verify(resource, runtime, report):
    original, old_outer, old, old_source = embedded(BASE, OLD.decode())
    data, outer, new, new_source = embedded(resource, NEW.decode())
    assert sha256(original).hexdigest() == BASE_SHA and data[-10:] == original[-10:]
    assert [i for i in range(outer.protos[0].nkgc)
            if outer.protos[0].gc(i) != old_outer.protos[0].gc(i)] == [12, 14]
    assert [a.idx for a, b in zip(new[12].protos, old[12].protos, strict=True)
            if a.bc != b.bc] == [EXP]
    current, prior = new[12].protos[EXP].bc, old[12].protos[EXP].bc
    assert current == prior[:479] + [ad('MOV', 1, 1)] + prior[480:]

    files = {'old.res': original, 'new.res': data, 'old.lua': old_source, 'new.lua': new_source}
    for tag, payload, modules in (('old', original, old), ('new', data, new)):
        modules.update(decode(payload, (22, 26))[1])
        subtrees = {mid: trees(module) for mid, module in modules.items()}
        for name, mid, index in (('xp', 12, EXP), ('hero_callback', 12, 6492),
                                 ('merc_callback', 12, 18041), ('public', 14, 460),
                                 ('hero_xp', 26, 59), ('merc_xp', 22, 43)):
            files[f'{tag}_{name}.ljbc'] = standalone(modules[mid], subtrees[mid], index)
    boot = (HERE/'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('function() return exits end\nend', 'function() return exits end,E\nend')
    setup = (HERE/'autobattle_hud_regression_v456.lua').read_text(encoding='utf-8-sig').split('local function kill(', 1)[0]
    setup = setup.replace("boot('new','fallback')", "boot(version,'fallback')").replace(
        "loadfile(name..'.ljbc')", "loadfile(version..'_'..name..'.ljbc')")
    script = (boot + '\nlocal function check(version)\n' + setup + CASES +
              "\nend\nlocal old_h,old_m=check('old')\nlocal new_h,new_m=check('new')\n"
              "assert(old_h==new_h and old_m==new_m, 'Spirit talisman receipt changed')\n")
    with TemporaryDirectory(prefix='guimeng-v469-') as folder:
        work = Path(folder)
        for name, body in files.items():
            (work/name).write_bytes(body)
        (work/'verify.lua').write_bytes(script.encode('gbk'))
        process = run([str(runtime), 'verify.lua'], cwd=work, capture_output=True, timeout=30)
        output = (process.stdout + process.stderr).decode('gbk', 'replace').strip()
        print(output)
        assert process.returncode == 0 and output.count('PASS ') == 2, output
    report.write_text(json.dumps({
        'version': 'v1.469', 'base': 'v1.468', 'base_sha256': BASE_SHA,
        'sha256': sha256(data).hexdigest(), 'bytes': len(data),
        'windows_x86_luajit_2_0': output.splitlines(), 'all_passed': True,
    }, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--runtime', type=Path, required=True)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--report', type=Path, default=HERE.parent/'docs/reports/validation_v469.json')
    args = parser.parse_args()
    verify(args.resource, args.runtime.resolve(), args.report)
