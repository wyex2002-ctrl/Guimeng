"""Load integer Laishi monster templates with their exact prior resistance factors."""

from argparse import ArgumentParser
from decimal import Decimal, ROUND_HALF_UP
import json
from pathlib import Path

from ljdis import OPS
from patch_v139 import abc, ad
from patch_v201 import unpack_config
from patch_v392 import ELEMENT, Hooks, edit_source, lua_file
from patch_v397_test import build
from patch_v473 import finish_hook, route
from patch_v484 import HERE, OUTPUT as BASE
from resource_tools import decode


BASE_SHA = '3d797bef02868192f05e400064e89c9413a33d96997ccd3a1e82661751e817a3'
OLD, NEW = b'1.484', b'1.485'
OUTPUT = HERE / 'game_v485.res'
RESISTANCE = tuple(f'防{element}元素' for element in '火冰雷风神暗幻')


def monster_rows(db):
    prefix = '最大破坏,最小破坏,'.encode('gbk')
    keys, = [entry.decode('gbk').split(',')[:-1] for p in db.protos for entry in p.strings()
             if entry.startswith(prefix)]
    columns = [keys.index(key) for key in RESISTANCE]
    registry = db.protos[6488]
    rows = []
    for pc, word in enumerate(registry.bc[:-1]):
        if OPS[word & 255] != 'KSTR' or (word >> 8) & 255 != 1:
            continue
        following = registry.bc[pc + 1]
        assert OPS[following & 255] == 'KSTR' and (following >> 8) & 255 == 2
        name = registry.gc(word >> 16).decode('gbk')
        config = unpack_config(registry.gc(following >> 16)).decode('gbk')
        values = next(line.split('=', 1)[1].split(',')[:-1] for line in config.splitlines()
                      if line.startswith('自定义属性='))
        assert len(values) == len(keys)
        rows.append((name, tuple(int(values[i]) for i in columns)))
    assert len(rows) == 270 and {name for name, _ in rows[:9]} == {
        '梦想创造', '刺客', *(f'主角{i}' for i in range(1, 7))}
    monsters = dict(rows[9:])
    assert len(monsters) == 261
    return monsters


def displayed(raw):
    rounded = int((Decimal(raw) / 5).to_integral_value(rounding=ROUND_HALF_UP))
    return min(-1, rounded) if raw < 0 else rounded


def json_string(text):
    return json.dumps(text, ensure_ascii=False)


def encode_profiles(rows):
    values = sorted({raw for row in rows.values() for raw in row})
    assert sum(raw < 0 and abs(raw) < 3 for row in rows.values() for raw in row) == 5
    lines = [' local monster_resistance_keys={' + ','.join(map(json_string, RESISTANCE)) + '}\n',
             ' local monster_resistance_values={\n']
    for raw in values:
        units = raw / 5
        normal = max(0, 1 - units * 0.05)
        legacy = 1 - min(10, units) * 0.05
        lines.append(f'  [{raw}]={{{displayed(raw)},{units!r},{normal!r},{legacy!r}}},\n')
    lines.append(' }\n local monster_resistance_profiles={\n')
    for name, raw_values in rows.items():
        lines.append(f'  [{json_string(name)}]={{{",".join(map(str, raw_values))}}},\n')
    lines.append(' }\n')
    return ''.join(lines)


def patch_template_lookup(system):
    p = system.protos[460]
    assert p.bc[140:142] == [abc('TGETV', 3, 3, 1), ad('RET1', 3, 2)]
    hook = Hooks(p)
    route(hook, 141, ELEMENT, 'monster_resistance_template', (1, 3), 3)
    finish_hook(system, hook)


def edit_runtime(source, rows):
    source = edit_source(source, ' local function element_context(',
                         encode_profiles(rows) + lua_file('monster_resistance_v485.lua').decode('gbk') +
                         '\n local function element_context(')
    source = edit_source(source, '''  local original=number(dest[rkey])
  local raw=side_to and math.max(0,original) or original
''', '''  local shown=number(dest[rkey])
  local original,units,factor
''')
    source = edit_source(source, '''   extra=strong+(enchants and enchants[side_to] or 0)
  end
''', '''   extra=strong+(enchants and enchants[side_to] or 0)
   original,units=shown,shown/5
   factor=1-math.min(10,extra+math.max(0,units))*0.05
  else
   original,units,factor=monster_resistance(dest,rkey,shown)
  end
''')
    source = edit_source(source, '''  local units=original/5
  local factor=1-math.min(10,extra+raw/5)*0.05
''', '')
    source = edit_source(source, '   if not side_to then factor=math.max(0,1-units*0.05) end\n', '')
    source = edit_source(source, '  ctx.log_key,ctx.log_points,ctx.log_resist=key,points,original\n',
                         '  ctx.log_key,ctx.log_points,ctx.log_resist=key,points,shown\n'
                         '  ctx.log_original_resist=original\n')
    source = edit_source(source, "  if action=='normal_damage' then\n",
                         "  if action=='monster_resistance_template' then return monster_template(a,b) end\n"
                         "  if action=='normal_damage' then\n")
    source = edit_source(source, '   hit.resist_units,hit.element_scale=e.log_resist_units,e.log_element_scale\n',
                         '   hit.resist_units,hit.element_scale=e.log_resist_units,e.log_element_scale\n'
                         '   hit.original_resist=e.log_original_resist\n')
    source = edit_source(source, "'目标元素抗性',hit.element_resist,'目标元素抗性换算值',hit.resist_units,\n",
                         "'目标元素抗性',hit.element_resist,'目标原始元素抗性',hit.original_resist,\n"
                         "          '目标元素抗性换算值',hit.resist_units,\n")
    for marker in ('[boot] v=1.484', '[save_ready] v=1.484', "' v=1.484 mode='",
                   '-- Guimeng v1.484 runtime helper', '[归梦战斗日志] v1.484'):
        source = edit_source(source, marker, marker.replace('1.484', '1.485'))
    return source


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    args = parser.parse_args()
    rows = monster_rows(decode(BASE.read_bytes(), (12,))[1][12])
    build(args.out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW,
          edit=lambda source: edit_runtime(source, rows), edit_system=patch_template_lookup)
