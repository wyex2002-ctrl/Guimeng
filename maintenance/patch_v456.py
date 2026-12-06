"""Keep the auto-battle totals and place the reset control below the panel."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v392 import HERE, edit_source
from patch_v397_test import build
from patch_v455 import OUTPUT as BASE

BASE_SHA = '1c5639a5977466d82dc7473221d3e6e6bf55d594236dda1b9b8afd464a36fe88'
OLD, NEW = b'1.455', b'1.456'
OUTPUT = HERE / 'game_v456.res'


def edit_runtime(source):
    def edit(old, new):
        nonlocal source
        source = edit_source(source, old, new)

    for marker in ('boot', 'save_ready'):
        edit(f'[{marker}] v={OLD.decode()}', f'[{marker}] v={NEW.decode()}')
    edit("' v=1.455 mode='", "' v=1.456 mode='")
    edit('-- Guimeng v1.455 runtime helper', '-- Guimeng v1.456 runtime helper')
    edit(' local function reset_returns()\n'
         '  local previous=state.returns\n'
         '  if previous or state.mode~=0 then\n'
         '   state.returns={hero=state.hero or previous.hero,ms=0,gold=0,hero_xp=0,merc_xp=0,gear=0}\n'
         '  end\n end\n',
         ' local function reset_returns()\n'
         '  local previous=state.returns\n'
         '  local hero=state.hero or (previous and previous.hero)\n'
         '  state.returns={hero=hero,ms=0,gold=0,hero_xp=0,merc_xp=0,gear=0,\n'
         '                 hide_at=previous and previous.hide_at}\n'
         ' end\n')
    edit('  if state.returns then state.returns.last=nil end\n  state.mode=0\n',
         '  if active and state.returns then\n'
         '   state.returns.last=nil\n'
         '   state.returns.hide_at=(now_ms() or 0)+10000\n'
         '  end\n  state.mode=0\n')
    edit('  if previous==0 then reset_returns() end\n',
         '  if not state.returns or state.returns.hero~=hero then reset_returns() end\n'
         '  state.returns.hide_at=nil\n')
    edit(' local RETURNS_H=150\n',
         ' local RETURNS_W=168\n local RETURNS_INSET=8\n local RESET_Y=149\n'
         ' local RESET_W=76\n local RETURNS_H=RESET_Y+HUD_H\n')
    edit('  if r and r.hero==get_hero() then return r end\n',
         '  if r and r.hero==get_hero() and\n'
         '     (state.mode~=0 or (r.hide_at and (now_ms() or r.hide_at)<r.hide_at)) then return r end\n')
    edit("  win:增加控件(10,BTN_RESET_NAME,0,0,0,HUD_W,HUD_H,'',skin,",
         "  win:增加控件(10,BTN_RESET_NAME,RETURNS_INSET,RESET_Y,0,RESET_W,HUD_H,'',skin,")
    edit("  local text=font.解析('重置',0,0)\n"
         "  local dx=(HUD_W-font.取宽度('重置',0))/2\n"
         "  local dy=(HUD_H-font.取高度('重置',0))/2\n",
         "  local text=font.解析('重置统计',0,0)\n"
         "  local dx=(RESET_W-font.取宽度('重置统计',0))/2\n"
         "  local dy=(HUD_H-font.取高度('重置统计',0))/2\n")
    edit('    center.显示_高级(x+16*sx,y,angle or 0,(HUD_W-36)*sx/18,sy_fit)\n'
         '    right.显示_高级(x+(HUD_W-20)*sx,y,angle or 0,sx,sy_fit)\n',
         '    center.显示_高级(x+16*sx,y,angle or 0,(RESET_W-36)*sx/18,sy_fit)\n'
         '    right.显示_高级(x+(RESET_W-20)*sx,y,angle or 0,sx,sy_fit)\n')
    edit('  local layouts={}\n'
         '  local previous,second,gold,hero,merc,gear\n'
         '  return function(x,y,sx,sy)\n'
         '   local r=visible_returns()\n'
         '   if not r then return end\n'
         '   local s=math.floor(r.ms/1000)\n'
         '   if r~=previous or s~=second or r.gold~=gold or r.hero_xp~=hero or\n'
         '      r.merc_xp~=merc or r.gear~=gear then\n'
         '    previous,second,gold,hero,merc,gear=r,s,r.gold,r.hero_xp,r.merc_xp,r.gear\n'
         "    local hourly_gold,hourly_xp='统计中','统计中'\n"
         '    if s>=60 then\n'
         '     local factor=3600000/r.ms\n'
         '     hourly_gold=group_digits(gold*factor)\n'
         '     hourly_xp=group_digits((hero+merc)*factor/2)\n'
         '    end\n'
         "    local lines={'金币 '..group_digits(gold),'主角经验 '..group_digits(hero),\n"
         "                 '佣兵经验 '..group_digits(merc),'暗金装备 '..group_digits(gear)..' 件',\n"
         "                 '每小时金币 '..hourly_gold,'每小时经验 '..hourly_xp}\n"
         '    for i,line in ipairs(lines) do\n'
         '     layouts[i]={font.解析(line,0,0),font.取宽度(line,0)}\n'
         '    end\n'
         '   end\n'
         '   for i,row in ipairs(layouts) do\n'
         '    font.显示配置(row[1],math.max(6,x+(HUD_W-4)*sx-row[2]),y+(30+17*i)*sy,-1,-15724528)\n'
         '   end\n',
         (HERE / 'autobattle_hud_v456.lua').read_text(encoding='utf-8-sig'))
    edit("    local ok_c,nw=pcall(win_cls.创建,HUD_WIN_ID,HUD_WIN_NAME,math.max(0,nx-HUD_W),ny,2*HUD_W,HUD_H,0,1,0,0,G_ROOT.__Res(1,{'0',0,0,0}),'[配置]\\n鼠标穿透=0\\n九宫模式=0')",
         "    local ok_c,nw=pcall(win_cls.创建,HUD_WIN_ID,HUD_WIN_NAME,math.max(0,nx+HUD_W-RETURNS_W),ny,RETURNS_W,RETURNS_H,0,1,0,0,G_ROOT.__Res(1,{'0',0,0,0}),'[配置]\\n鼠标穿透=1\\n九宫模式=0')")
    edit('  nx=math.max(0,nx-HUD_W)\n','  nx=math.max(0,nx+HUD_W-RETURNS_W)\n')
    edit('  win:增加控件(10,BTN_MAIN_NAME,HUD_W,0,0,HUD_W,HUD_H,',
         '  win:增加控件(10,BTN_MAIN_NAME,RETURNS_W-HUD_W,0,0,HUD_W,HUD_H,')
    return source


def build_patch(output):
    build(output, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW, edit=edit_runtime)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build_patch(parser.parse_args().out)
