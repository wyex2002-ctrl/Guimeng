"""Add session-only Laishi auto-battle returns to the existing HUD."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v139 import abc, ad, gcid
from patch_v289 import splice
from patch_v363 import public_observer, small_key
from patch_v392 import HERE, edit_source
from patch_v397_test import build
from patch_v454 import OUTPUT as BASE


BASE_SHA = '22ea5043ed50c12af4b8c3730186b8088f5e8dc96412c2c6d87e935d7a5c609e'
OLD, NEW = b'1.454', b'1.455'
OUTPUT = HERE / 'game_v455.res'
NATIVE = '__gm_bot_receipt_v455'
ASSIGN = '__gm_bot_combat_xp_v455'


def edit_database(db):
    p = db.protos[261]
    assert p.params == 6 and p.bc[207] == ad('GGET', 8, gcid(p, 'Ux雌'))
    exp = gcid(p, '经验')
    assert p.bc[341] == p.bc[387] == abc('TSETS', 9, 8, exp)
    # Ordinary kills pass the monster's real level. The other ordinary callers
    # use synthetic levels 999 (timer reward) and 9999999 (escort reward).
    # The talisman branch uses R5 for its slot and never adds our true sentinel.
    edits = {
        0: [ad('KPRI', 5, 0), p.bc[0]],
        207: [ad('KSHORT', 8, 999), ad('ISGE', 0, 8), 0,
              ad('KSHORT', 8, 0), ad('ISLE', 0, 8), 0, ad('KPRI', 5, 2), p.bc[207]],
    }
    jumps = [(207, i, (207, 7), 8) for i in (2, 5)]
    for pc, role in ((341, 'merc'), (387, 'hero')):
        edits[pc] = [ad('ISNEP', 5, 2), 0,
                     ad('GGET', 10, gcid(p, ASSIGN)), ad('ISF', 0, 10), 0,
                     ad('KSTR', 11, gcid(p, role)), ad('MOV', 12, 8), ad('MOV', 13, 9),
                     abc('CALL', 10, 2, 4), ad('IST', 0, 10), 0, p.bc[pc]]
        jumps.extend((pc, i, (pc, 11), 10) for i in (1, 4))
        jumps.append((pc, 10, pc + 1, 8))
    db.protos[261] = splice(p, edits, jumps)


def edit_system(system):
    p = system.protos[421]
    assert p.bc[596] == ad('GGET', 11, gcid(p, 'pairs'))
    key = small_key(p, ASSIGN)
    system.protos[421] = splice(p, {596: [
        abc('TGETS', 13, 11, key), abc('TSETS', 13, 12, key), p.bc[596],
    ]})
    p = system.protos[460]
    key = small_key(p, NATIVE)
    system.protos[460] = splice(p, {0: [
        ad('ISNES', 0, key), 0, ad('UGET', 3, 0), abc('TGETS', 3, 3, key),
        ad('RET1', 3, 2), p.bc[0],
    ]}, [(0, 1, (0, 5), 3)])


def append_receipt(p, pc, start, action, args, prefix, result=None):
    moves = [ad('KSTR', start + 1, gcid(p, action))]
    moves.extend(ad('MOV', dest, arg) for dest, arg in enumerate(args, start + 2))
    observer = public_observer(p, start, NATIVE, moves)
    if result is not None:
        observer[-1] = abc('CALL', start, 2, 1 + len(moves))
        observer.append(ad('MOV', result, start))
    offset = len(prefix)
    code = prefix + observer
    jumps = [(pc, offset + i, (pc, len(code)), start) for i in (2, 5, 9)]
    return code, jumps


def xp_receipts(module, index, store, cap, field, attr, value, scratch):
    p = module.protos[index]
    key = gcid(p, field)
    assert p.bc[store] == p.bc[cap] == abc('TSETS', value, attr, key)
    # Count the amount applied by the actor, then subtract any excess the
    # original cap branch discards. Level-up deductions remain earned XP.
    p.frame = max(p.frame, scratch + 4)
    net, jumps = append_receipt(p, store, scratch - 1, 'xp', (0, 1), [p.bc[store]])
    capped, cap_jumps = append_receipt(p, cap, scratch, 'xp', (0, scratch - 1), [
        abc('TGETS', scratch - 1, attr, key),
        abc('SUBVV', scratch - 1, value, scratch - 1), p.bc[cap],
    ])
    module.protos[index] = splice(p, {store: net + [ad('MOV', value, value)],
                                     cap: capped + [ad('MOV', value, value)]}, jumps + cap_jumps)


def edit_hero(module):
    xp_receipts(module, 59, 33, 60, '经验值', 5, 6, 8)


def edit_merc(module):
    xp_receipts(module, 43, 93, 142, '当前经验值', 6, 7, 9)


def edit_ground(module):
    p = module.protos[2]
    assert p.bc[123] == abc('CALL', 2, 3, 4)
    assert p.bc[142] == abc('TSETS', 4, 0, gcid(p, '已经消失'))
    assert p.bc[158] == abc('TSETS', 6, 0, gcid(p, '已经消失'))
    p.frame = max(p.frame, 11)
    # The hero pickup callback credits ground gold before the stock item-use
    # method runs. R1 is free after the callback arguments are built.
    begin, jumps1 = append_receipt(p, 123, 8, 'coin_before', (0,), [ad('KPRI', 1, 0)], result=1)
    coins, jumps2 = append_receipt(p, 142, 5, 'coin_after', (1,), [p.bc[142]])
    gear, jumps3 = append_receipt(p, 158, 7, 'pickup', (0,), [p.bc[158]])
    module.protos[2] = splice(p, {123: begin + [p.bc[123]],
                                  142: coins + [ad('MOV', 4, 4)],
                                  158: gear + [ad('MOV', 6, 6)]}, jumps1+jumps2+jumps3)


def edit_runtime(source):
    stats, ui = (HERE / 'autobattle_returns_v455.lua').read_text(encoding='utf-8-sig').split('-- HUD rendering\n')
    def edit(old, new):
        nonlocal source
        source = edit_source(source, old, new)
    for marker in ('boot', 'save_ready'):
        edit(f'[{marker}] v=1.454', f'[{marker}] v=1.455')
    edit("' v=1.454 mode='", "' v=1.455 mode='")
    edit('-- Guimeng v1.454 runtime helper', '-- Guimeng v1.455 runtime helper')
    edit("-- Normal and Boss auto-battle. The HUD below shares this controller's state.\ndo\n",
         "-- Normal and Boss auto-battle. The HUD below shares this controller's state.\ndo\n local function install_autobattle_v455()\n")
    edit('  suppress_retaliation=suppress_retaliation,\n }\nend\n',
         '  suppress_retaliation=suppress_retaliation,\n }\n end\n install_autobattle_v455()\nend\n')
    anchor = " local state={mode=0,status='已关闭',blacklist={},roam_idx=1}\n"
    edit(anchor, anchor + stats)
    anchor = '  state.mode,state.hero,state.map=mode,hero,map\n'
    edit(anchor, anchor + '  if previous==0 then reset_returns() end\n')
    anchor = '  state.mode=0\n  clear_route(state.hero,true)\n'
    edit(anchor, '  if state.returns then state.returns.last=nil end\n' + anchor)
    anchor = '  state.paused,state.pause_until=true,t+MANUAL_IDLE_MS\n'
    edit(anchor, anchor + '  if state.returns then state.returns.last=nil end\n')
    edit('   clear_attack(hero)\n   clear_route(hero,true)\n   state.progress=t\n',
         '   if state.returns then state.returns.last=nil end\n'
         '   clear_attack(hero)\n   clear_route(hero,true)\n   state.progress=t\n')
    edit('  suppress_retaliation()\n  local pos=hero.地图格子\n',
         '  advance_returns(t)\n  suppress_retaliation()\n  local pos=hero.地图格子\n')
    edit(" local BTN_MAIN_NAME='挂机按钮_v442'\n", " local BTN_MAIN_NAME='挂机按钮_v442'\n" + ui)
    edit('if ny+HUD_H+20>bottom_y-4 then','if ny+RETURNS_H>bottom_y-4 then')
    edit('nx,ny,HUD_W,HUD_H,0,1,0,0,','math.max(0,nx-HUD_W),ny,2*HUD_W,HUD_H,0,1,0,0,')
    edit('  local nx,ny,big=compute_hud_pos()\n', '  local nx,ny,big=compute_hud_pos()\n  nx=math.max(0,nx-HUD_W)\n')
    edit('  win:增加控件(10,BTN_MAIN_NAME,0,0,0,HUD_W,HUD_H,', '  win:增加控件(10,BTN_MAIN_NAME,HUD_W,0,0,HUD_W,HUD_H,')
    edit('  if win.控件组==state.hud_group and state.btn_main then\n',
         '  if win.控件组==state.hud_group and state.btn_main then\n'
         '   if state.btn_reset then state.btn_reset.可视=visible_returns()~=nil end\n')
    anchor = '  local draw=obj.显示\n  local destroy=obj.销毁\n'
    edit(anchor, "  local render_returns=install_returns_button(win,font,skin)\n" + anchor)
    anchor = '   font.显示配置(lbl_layout,tx,ty,col,-15724528)\n'
    edit(anchor, anchor + '   if render_returns then render_returns(x,y,sx,sy) end\n')
    edit('  if checked and committed then sale_active=false; return true end\n',
         '  if checked and committed then\n'
         '   sale_active=false\n'
         "   S.__gm_bot_receipt_v455('sale',pay)\n"
         '   return true\n  end\n')
    return source


def build_patch(output):
    build(output, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW,
          edit=edit_runtime, edit_database=edit_database, edit_system=edit_system,
          edit_native={22: edit_merc, 26: edit_hero, 76: edit_ground})


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build_patch(parser.parse_args().out)
