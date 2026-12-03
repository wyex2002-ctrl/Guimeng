"""Verify the new strings through all native attack-element panel callbacks."""

from argparse import ArgumentParser
from pathlib import Path
from subprocess import run

from native_test_utils import standalone, trees
from patch_v396_test import ELEMENTS
from patch_v397_test import BASE, HERE, OUTPUT
from test_v375 import embedded


def verify(resource, runtime, *, base=BASE, old='1.396', new='1.397',
           bonus_format='全属性攻击:+{bonus}', inactive_note='（武器无该元素）', format_tip=None,
           database_changes=(76, 22232), extra_checks=None):
    _, before, old_modules, _ = embedded(base, old)
    payload, after, modules, source = embedded(resource, new)
    assert [i for i in range(before.protos[0].nkgc)
            if before.protos[0].gc(i) != after.protos[0].gc(i)] == [12, 14]
    database = modules[12]
    assert tuple(p.idx for p, previous in zip(database.protos, old_modules[12].protos, strict=True)
                 if p.raw != previous.raw) == database_changes
    tree = trees(database)
    work = HERE / f'native_work/v{new.split(".")[-1]}-test'
    work.mkdir(parents=True, exist_ok=True)
    (work / 'new.res').write_bytes(payload)
    (work / 'new.lua').write_bytes(source)

    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
    boot = boot.replace('function() return exits end', 'function() return exits end,E')
    fixture = (HERE / 'test_elements_rates_v396.lua').read_text(encoding='utf-8')
    fixture = fixture[fixture.index('local S,'):fixture.index('local tooltip=')]
    fixture = '\n'.join(line for line in fixture.splitlines() if not line.startswith('local O,'))
    checks = [
        "local function eq(actual,expected) assert(actual==expected,tostring(actual)..' ~= '..expected) end",
        'local tooltip=fixture(S,E)',
    ]
    if format_tip is None:
        def format_tip(key, name, value, bonus, applies):
            label = f'{key}({name})伤害'
            if not bonus:
                return f'#c(-5385052)+{value}{label}'
            extra = bonus_format.format(bonus=bonus)
            if not applies:
                extra = f'#c(-5592406){extra}{inactive_note}'
            return f'#c(-5385052){label}:+{value}\\n{extra}'
    for side, first, bonus, active in (('hero', 21349, 2, {'雷': 13, '幻': 4}), ('merc', 20858, 5, {'风': 8})):
        for i, (key, name) in enumerate(ELEMENTS):
            stem = f'{side}_{i+1}'
            (work / f'{stem}.ljbc').write_bytes(standalone(database, tree, first + 12*i))
            expected = format_tip(key, name, active.get(key, 0), bonus, key in active)
            checks.append(f"eq(tooltip('{stem}'),'{expected}')")
    checks.extend((
        "U.版本选择='前尘忆梦'",
        "eq(tooltip('hero_7'),'#c(-5385052)+2幻(幻影)伤害')",
        "U.版本选择='来世续缘'",
        "S.包裹物品组[7]=nil",
        f"eq(tooltip('hero_7'),'{format_tip('幻', '幻影', 2, 0, False)}')",
        "print('PANEL_TOOLTIPS_PASS hero/merc 14 callbacks, active/inactive colors, original fallback')",
    ))
    if extra_checks:
        checks.append(extra_checks(work, old_modules, modules))
    (work / 'checks.lua').write_bytes('\n'.join([boot, fixture, *checks]).encode('gbk'))
    run([str(runtime.resolve()), 'checks.lua'], cwd=work, check=True)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--runtime', type=Path, required=True)
    args = parser.parse_args()
    verify(args.resource, args.runtime)
