"""Fix slider/rate hover tooltip coordinates and coerce nil auto-potion checkbox states to false."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v392 import HERE, edit_source
from patch_v397_test import build
from patch_v427 import OUTPUT as BASE


BASE_SHA = 'd63ea108034292688a72f0ec30e5a095a2df2a290ffd5a78ee12a94cb7fa2651'
OLD, NEW = b'1.427', b'1.428'
OUTPUT = HERE / 'game_v428.res'


NEW_HOVER_BLOCK = """  local function hover()
   local tip=S.气泡提示
   if type(tip)~='function' then return end
   local screen=G_ROOT.Ae冻集
   local x=screen and screen.鼠标_屏幕坐标
   if not x then return end
   local sw=(type(screen)=='table' and tonumber(screen.屏幕宽度)) or 800
   local sh=(type(screen)=='table' and tonumber(screen.屏幕高度)) or 600
   local tx=x.x+10
   if tx+280>sw then tx=math.max(8,x.x-280) end
   local ty=x.y+16
   if ty+100>sh then ty=math.max(8,x.y-100) end
   tip('【测试倍率】掉落×30，极品×20（概率最高100%）。\\n击杀经验×50，击杀声望×10。\\n常规掉落和极品在怪物生成时抽取。切换后等怪物刷新或切图。',
       0,270,tx,ty,true,0,0,0,nil,-1)
  end"""

NEW_TIP_AND_HOOK_BLOCK = """       local tip_w,tip_h=245,215
       local tx=mx+16
       if tx+tip_w>sw then tx=math.max(8,mx-tip_w-8) end
       local ty=my+16
       if ty+tip_h>sh then ty=math.max(8,my-tip_h-8) end
       if ty<8 then ty=8 end
       tip(tick_cache.tip,0,235,tx,ty,true,0,0,0,nil,-1)"""

NEW_CHECKS_AND_HOOK_WIN = """ local CHECKS_SYS={['加红选择框']=true,['加蓝选择框']=true}
 local CHECKS_MERC={['佣兵加红选择框']=true,['佣兵加蓝选择框']=true}
 local function hook_check(ctrl)
  local obj=type(ctrl)=='table' and ctrl.对象 or nil
  if type(obj)~='table' then return end
  if not wrapped_objs[obj] then
   wrapped_objs[obj]=true
   local orig_set=obj.置状态
   if type(orig_set)=='function' then
    obj.置状态=function(v,...)
     if v==nil then v=false end
     return orig_set(v,...)
    end
   end
  end
  if type(obj.取状态)=='function' and obj.取状态()==nil and type(obj.置状态)=='function' then
   obj.置状态(false)
  end
 end
 local function hook_win(win_id,win_name,specs,checks)
  local win=nil
  if type(S.取窗口对象)=='function' then
   local ok,res=pcall(S.取窗口对象,win_id)
   if ok and type(res)=='table' then win=res end
  end
  if type(win)~='table' or type(win.控件组)~='table' then
   win=get_wh_win(win_name)
  end
  if type(win)~='table' or type(win.控件组)~='table' then return false end
  for i=1,#win.控件组 do
   local c=win.控件组[i]
   local cname=type(c)=='table' and c.名称 or nil
   local spec=cname and specs[cname] or nil
   if spec then hook_slider(c,cname,spec) end
   if cname and checks and checks[cname] then hook_check(c) end
  end
  return true
 end
 local function sync_sliders()
  local ok1=hook_win(561,'系统窗口',SPECS_SYS,CHECKS_SYS)
  local ok2=hook_win(569,'佣兵设置',SPECS_MERC,CHECKS_MERC)
  return ok1 or ok2
 end"""


def edit_runtime(source):
    old_hover = (
        "  local function hover()\n"
        "   local tip=S.气泡提示\n"
        "   if type(tip)~='function' then return end\n"
        "   local screen=G_ROOT.Ae冻集\n"
        "   local x=screen and screen.鼠标_屏幕坐标\n"
        "   if not x then return end\n"
        "   tip('【测试倍率】掉落×30，极品×20（概率最高100%）。\\n击杀经验×50，击杀声望×10。\\n常规掉落和极品在怪物生成时抽取。切换后等怪物刷新或切图。',\n"
        "       0,270,x.x+10,x.y+16,false,0,0,0,nil,-1)\n"
        "  end"
    )
    source = edit_source(source, old_hover, NEW_HOVER_BLOCK)

    old_tip = (
        "       local tx=mx+12\n"
        "       if tx+240>sw then tx=math.max(4,mx-242) end\n"
        "       local ty=my+16\n"
        "       if ty+190>sh then ty=math.max(4,sh-192) end\n"
        "       tip(tick_cache.tip,0,235,tx,ty,false,0,0,0,nil,-1)"
    )
    source = edit_source(source, old_tip, NEW_TIP_AND_HOOK_BLOCK)

    old_hook_win = (
        " local function hook_win(win_id,win_name,specs)\n"
        "  local win=nil\n"
        "  if type(S.取窗口对象)=='function' then\n"
        "   local ok,res=pcall(S.取窗口对象,win_id)\n"
        "   if ok and type(res)=='table' then win=res end\n"
        "  end\n"
        "  if type(win)~='table' or type(win.控件组)~='table' then\n"
        "   win=get_wh_win(win_name)\n"
        "  end\n"
        "  if type(win)~='table' or type(win.控件组)~='table' then return false end\n"
        "  for i=1,#win.控件组 do\n"
        "   local c=win.控件组[i]\n"
        "   local spec=type(c)=='table' and specs[c.名称] or nil\n"
        "   if spec then hook_slider(c,c.名称,spec) end\n"
        "  end\n"
        "  return true\n"
        " end\n"
        " local function sync_sliders()\n"
        "  local ok1=hook_win(561,'系统窗口',SPECS_SYS)\n"
        "  local ok2=hook_win(569,'佣兵设置',SPECS_MERC)\n"
        "  return ok1 or ok2\n"
        " end"
    )
    source = edit_source(source, old_hook_win, NEW_CHECKS_AND_HOOK_WIN)

    for marker in ('boot', 'save_ready'):
        source = edit_source(source, f'[{marker}] v=1.427', f'[{marker}] v=1.428')
    return edit_source(source, '-- Guimeng v1.427 runtime helper', '-- Guimeng v1.428 runtime helper')


if __name__ == '__main__':
    for block in (NEW_HOVER_BLOCK, NEW_TIP_AND_HOOK_BLOCK, NEW_CHECKS_AND_HOOK_WIN):
        for ch in block:
            b = ch.encode('gbk')
            assert not (len(b) == 2 and b[1] == 0x5C), f'GBK 0x5C hazard: {ch!r}'
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build(parser.parse_args().out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW, edit=edit_runtime)
