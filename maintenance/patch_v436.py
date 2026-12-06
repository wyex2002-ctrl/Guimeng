"""Left-align skill hover tooltips (Mir3 style) and show level/training exp or unlearned status."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v392 import HERE, edit_source
from patch_v397_test import build
from patch_v435 import OUTPUT as BASE


BASE_SHA = '5408e183c10c8609d12e9fe2cf39183c9ec136e9abf824ab9443550ccb661e0b'
OLD, NEW = b'1.435', b'1.436'
OUTPUT = HERE / 'game_v436.res'


NEW_SKILL_TOOLTIP_BLOCK = """
-- Left-align skill hover tooltips (Mir3 style) and append current level/training exp or unlearned status.
do
 local MERC_SKILLS={
  ['垂柳舞']=true,['蔓藤舞']=true,['盛开']=true,['磨炼']=true,['白莲']=true,
  ['满月饿狼']=true,['红莲']=true,['月桂']=true,['残月之乱']=true,['深渊']=true,
  ['罗刹降临']=true,['疾风']=true,['最后抵抗']=true,['蝉舞']=true,['专心']=true,
 }
 local orig_fn,wrapped_fn
 local function is_merc_skill(u,name)
  if MERC_SKILLS[name] then return true end
  local seq=type(u)=='table' and u.刺客技能顺序 or nil
  if type(seq)=='table' then
   for i=1,#seq do
    if seq[i]==name then MERC_SKILLS[name]=true; return true end
   end
  end
  return false
 end
 local function format_skill_tooltip(text,skill)
  if type(text)~='string' or text=='' or type(skill)~='table' then return text end
  text=string.gsub(text,'#md','')
  local nl=string.find(text,'\\n',1,true)
  if nl and string.sub(text,nl+1,nl+1)~='\\n' then
   text=string.sub(text,1,nl)..'\\n'..string.sub(text,nl+1)
  end
  if string.find(text,'当前等级 : ',1,true) or string.find(text,'\\n#R未习得',1,true) then
   return text
  end
  while string.sub(text,-1)=='\\n' do
   text=string.sub(text,1,-2)
  end
  local u=get_U()
  if type(u)=='table' and type(u.啾啾啵啵)=='function' then
   local ok,role=pcall(u.啾啾啵啵)
   if ok and type(role)=='table' then
    local name=skill.显示名 or skill.名称
    local learned=nil
    if type(name)=='string' then
     if is_merc_skill(u,name) then
      local merc=role.佣兵
      local mskills=type(merc)=='table' and merc.技能 or nil
      learned=type(mskills)=='table' and mskills[name] or nil
     else
      local hskills=role.技能
      learned=type(hskills)=='table' and hskills[name] or nil
     end
    end
    if type(learned)=='table' then
     local lvl=tonumber(learned[1]) or 0
     local exp=tonumber(learned[2]) or 0
     local cap=tonumber(learned[3]) or 3
     local tag=(cap<3) and '(残篇)' or ''
     if lvl>=cap then
      text=text..'\\n#R当前等级 : '..lvl..'级'..tag..'(满级)  修炼值 : 已满'
     else
      text=text..'\\n#G当前等级 : '..lvl..'级'..tag..'  修炼值 : '..exp..'/3'
     end
    else
     text=text..'\\n#R未习得'
    end
   end
  end
  return text
 end
 local function sync_skill_tooltip()
  local u=get_U()
  local disp=type(u)=='table' and u.托管显示 or nil
  if type(disp)~='table' then return false end
  local cur=disp.技能
  if type(cur)~='function' then return false end
  if cur==wrapped_fn then return true end
  orig_fn=cur
  wrapped_fn=function(skill,arg2,...)
   local text=orig_fn(skill,arg2,...)
   if type(text)=='string' then
    local ok,res=pcall(format_skill_tooltip,text,skill)
    if ok and type(res)=='string' then text=res end
   end
   return text
  end
  disp.技能=wrapped_fn
  return true
 end
 S.__gm_format_skill_tooltip_v436=format_skill_tooltip
 S.__gm_sync_skill_tooltip_v436=sync_skill_tooltip
end"""


def edit_runtime(source):
    anchor = " S.__gm_sync_slider_labels_v426=sync_sliders\nend"
    source = edit_source(source, anchor, anchor + NEW_SKILL_TOOLTIP_BLOCK)

    source = edit_source(
        source,
        "  if save_btn_state_v342.last_laishi~=cur_laishi or (cur_laishi and not save_btn_state_v342.btn_installed) then\n"
        "   pcall(sync_save_btn_v342)\n"
        "  end\n"
        "  if type(S.__gm_sync_slider_labels_v426)=='function' then pcall(S.__gm_sync_slider_labels_v426) end\n",
        "  if save_btn_state_v342.last_laishi~=cur_laishi or (cur_laishi and not save_btn_state_v342.btn_installed) then\n"
        "   pcall(sync_save_btn_v342)\n"
        "  end\n"
        "  if type(S.__gm_sync_slider_labels_v426)=='function' then pcall(S.__gm_sync_slider_labels_v426) end\n"
        "  if type(S.__gm_sync_skill_tooltip_v436)=='function' then pcall(S.__gm_sync_skill_tooltip_v436) end\n",
    )
    source = edit_source(
        source,
        " if type(S.__gm_sync_test_rates_v426)=='function' then pcall(S.__gm_sync_test_rates_v426) end\n"
        " if type(S.__gm_sync_slider_labels_v426)=='function' then pcall(S.__gm_sync_slider_labels_v426) end\n",
        " if type(S.__gm_sync_test_rates_v426)=='function' then pcall(S.__gm_sync_test_rates_v426) end\n"
        " if type(S.__gm_sync_slider_labels_v426)=='function' then pcall(S.__gm_sync_slider_labels_v426) end\n"
        " if type(S.__gm_sync_skill_tooltip_v436)=='function' then pcall(S.__gm_sync_skill_tooltip_v436) end\n",
    )

    for marker in ('boot', 'save_ready'):
        source = edit_source(source, f'[{marker}] v=1.435', f'[{marker}] v=1.436')
    return edit_source(source, '-- Guimeng v1.435 runtime helper', '-- Guimeng v1.436 runtime helper')


if __name__ == '__main__':
    for ch in NEW_SKILL_TOOLTIP_BLOCK:
        b = ch.encode('gbk')
        assert not (len(b) == 2 and b[1] == 0x5C), f'GBK 0x5C hazard: {ch!r}'
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    args = parser.parse_args()
    build(args.out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW, edit=edit_runtime)
