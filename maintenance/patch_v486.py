"""Adjust Laishi monster resistance strengths and label the target panel."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v139 import ad, gcid
from patch_v392 import ELEMENT, Hooks, edit_source, lua_file
from patch_v397_test import build
from patch_v473 import route
from patch_v485 import HERE, OUTPUT as BASE, displayed, monster_rows
from register_gaps_v406 import Flow, captures, repair
from resource_tools import decode


BASE_SHA = '0171e2357ccba3f64561e013cfb9222a5b2e1dbd60e1c625ba0926396b1358e3'
OLD, NEW = b'1.485', b'1.486'
OUTPUT = HERE / 'game_v486.res'
OLD_PANEL_LABEL = ' 防御元素:#W'
NEW_PANEL_LABEL = ' 元素抗性:#W'


def balance_resistance(raw):
    old_display = displayed(raw)
    if old_display > 0:
        return min(10, old_display + 2)
    if old_display < 0:
        return max(-10, old_display - 2)
    return 0


def encode_values(rows):
    lines = [' local monster_resistance_values={\n']
    for raw in sorted({raw for row in rows.values() for raw in row}):
        panel = balance_resistance(raw)
        old_units = raw / 5
        legacy = 1 - min(10, old_units) * 0.05
        lines.append(f'  [{raw}]={{{panel},{old_units!r},{legacy!r}}},\n')
    return ''.join(lines) + ' }\n'


def panel_callbacks(db):
    marker = OLD_PANEL_LABEL.encode('gbk')
    return [proto for proto in db.protos if marker in proto.strings()]


def patch_panel(db):
    callbacks = panel_callbacks(db)
    assert len(callbacks) == 247
    masks = captures(db)
    for proto in callbacks:
        assert proto.bc[135] == ad('KSTR', 11, gcid(proto, OLD_PANEL_LABEL))
        hook = Hooks(proto)
        route(hook, 135, ELEMENT, 'monster_resistance_label', (), 11, 136)
        result, _, jumps, gaps = repair(hook.finish(), masks[proto.idx])
        flow = Flow(result, masks[proto.idx])
        assert not jumps and not gaps and not list(flow.gaps(flow.missing(recorder=False))), proto.idx
        db.protos[proto.idx] = result


def edit_runtime(source, rows):
    begin = b' local monster_resistance_values={\n'
    end = b' local monster_resistance_profiles={\n'
    assert source.count(begin) == source.count(end) == 1
    start, stop = source.index(begin), source.index(end)
    source = source[:start] + encode_values(rows).encode('gbk') + source[stop:]
    begin = b' local function monster_resistance('
    end = b' local function element_context('
    assert source.count(begin) == source.count(end) == 1
    start, stop = source.index(begin), source.index(end)
    source = source[:start] + lua_file('monster_resistance_v486.lua') + source[stop:]
    source = edit_source(source, '  local r=side_to and 0 or original\n', '  local r=side_to and 0 or units\n')
    source = edit_source(source, "  if action=='monster_resistance_template' then return monster_template(a,b) end\n",
                         "  if action=='monster_resistance_template' then return monster_template(a,b) end\n"
                         f"  if action=='monster_resistance_label' then return '{NEW_PANEL_LABEL}' end\n")
    for marker in ('[boot] v=1.485', '[save_ready] v=1.485', "' v=1.485 mode='",
                   '-- Guimeng v1.485 runtime helper', '[归梦战斗日志] v1.485'):
        source = edit_source(source, marker, marker.replace('1.485', '1.486'))
    return source


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    args = parser.parse_args()
    rows = monster_rows(decode(BASE.read_bytes(), (12,))[1][12])
    build(args.out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW,
          edit=lambda source: edit_runtime(source, rows), edit_database=patch_panel)
