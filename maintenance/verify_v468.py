"""Check the only gameplay edit and run the original starter-gift block."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v139 import ad, jump
from patch_v468 import BASE, BASE_SHA, CREATE, HERE, NEW, OLD, OUTPUT
from test_v375 import embedded

CASES = """
local function gifts(version)
    local result = {}
    local slots = {}
    local function slot(name, quantity)
        assert(quantity == 1)
        result[#result + 1] = name
    end
    for i = 35, 38 do slots[i] = {重置道具 = slot} end
    local env = {Gly独 = {从ID取格子 = function(id) return slots[id] end}}
    for i = 35, 37 do env['物品格子' .. i] = slots[i] end
    local create = assert(loadfile(version .. '.ljbc'))
    setfenv(create, env)
    create()
    return table.concat(result, ',')
end

assert(gifts('old') == '聚灵符咒_灵,聚灵符咒_灵,随机传送石_灵,回城石_灵')
assert(gifts('new') == '聚灵符咒_灵,随机传送石_灵,回城石_灵')
print('PASS original starter-gift block grants one talisman and both travel gifts')
"""


def verify(resource, runtime, report):
    original, _, before, _ = embedded(BASE, OLD.decode())
    data, _, after, _ = embedded(resource, NEW.decode())
    assert sha256(original).hexdigest() == BASE_SHA
    old_db, new_db = before[12], after[12]
    assert [n for n, (a, b) in enumerate(zip(old_db.protos, new_db.protos, strict=True))
            if a.bc != b.bc] == [CREATE]
    old, new = old_db.protos[CREATE], new_db.protos[CREATE]
    assert old.bc[:698] == new.bc[:698] and old.bc[699:] == new.bc[699:]
    assert new.bc[698] == jump(698, 700, 18)
    with TemporaryDirectory(prefix='guimeng-v468-') as folder:
        work = Path(folder)
        for name, module in (('old', old_db), ('new', new_db)):
            # Execute the item grants in the native chunk without opening the save UI.
            fragment = standalone(module, trees(module), CREATE,
                                  {0: jump(0, 692, 0), 712: ad('RET0', 0, 1)})
            (work / f'{name}.ljbc').write_bytes(fragment)
        (work / 'verify.lua').write_bytes(CASES.encode('gbk'))
        result = run([str(runtime), 'verify.lua'], cwd=work, capture_output=True, timeout=30)
        output = (result.stdout + result.stderr).decode('gbk', 'replace').strip()
        print(output)
        assert result.returncode == 0 and output.startswith('PASS'), output
    report.write_text(json.dumps({
        'version': 'v1.468', 'base': 'v1.467', 'base_sha256': BASE_SHA,
        'sha256': sha256(data).hexdigest(), 'bytes': len(data),
        'windows_x86_luajit_2_0': output.splitlines(), 'all_passed': True,
    }, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--runtime', type=Path, required=True)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--report', type=Path, default=HERE.parent / 'docs/reports/validation_v468.json')
    args = parser.parse_args()
    verify(args.resource, args.runtime.resolve(), args.report)
