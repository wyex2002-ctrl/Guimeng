"""Arm ranged repeat after half a second and wait for native recovery."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v392 import HERE, edit_source
from patch_v397_test import build
from patch_v462 import OUTPUT as BASE

BASE_SHA = '86a291e1517b4d9e99d5083a18c2b324566e1fd86296eec059555dc75f205bd2'
OLD, NEW = b'1.462', b'1.463'
OUTPUT = HERE / 'game_v463.res'


def edit_runtime(source):
    def edit(old,new):
        nonlocal source
        source = edit_source(source, old, new)

    for marker in ('[boot] v=1.462', '[save_ready] v=1.462', "' v=1.462 mode='",
                   '-- Guimeng v1.462 runtime helper'):
        edit(marker, marker.replace('1.462', '1.463'))
    edit("entry=v461 hero=", "entry=v463 hero=")
    edit('if hold.elapsed+1e-9>=1 then', 'if hold.elapsed+1e-9>=0.5 then')

    old = (HERE/'repeat_dual_v461.lua').read_text(encoding='utf-8-sig')
    edit(old.split('  local function repeat_control_v335', 1)[0], '')
    edit('   if state.pending and (self.下次技能~=state.pending or self.__gm_queued_skill_v155~=state.pending_queue\n'
         '       or self.__gm_queued_target_v155~=state.pending_target) then clear_repeat_pending(self,state) end\n', '')
    edit('    clear_repeat_pending(self,state)\n', '')
    edit('     if state.pending_key==key then clear_repeat_pending(self,state) end\n', '')
    edit('   if mouse_busy or self.抵达目标点==false then clear_repeat_pending(self,state) end\n', '')
    edit('   if (self.硬直 or 0)>0 or any or mouse_busy or self.抵达目标点==false or state.elapsed<0.1 then return end\n',
         '   -- A ranged cast queued during recovery may survive after the hero\n'
         '   -- returns to idle. Start only when the native actor is ready.\n'
         '   if self.当前状态~=0 or (self.硬直 or 0)>0 or any or mouse_busy\n'
         '       or self.抵达目标点==false or state.elapsed<0.1 then return end\n')
    edit('   local next_slot,previous_slot\n', '   local next_slot,previous_slot\n   local now=state.probe_age\n')
    edit('    if info and not info.开始CD效果 and info.可触发~=false then\n',
         '    if info and not info.开始CD效果 and info.可触发~=false\n'
         '        and (not slot.retry_at or now>=slot.retry_at) then\n')
    edit('   slot.event(2)\n'
         '   if self.下次技能==slot.name then\n'
         '    state.pending,state.pending_key=slot.name,slot.key\n'
         '    state.pending_queue,state.pending_target=self.__gm_queued_skill_v155,self.__gm_queued_target_v155\n'
         '   end\n',
         '   slot.event(2)\n'
         '   -- The queue was empty before our call. A refused repeat cast\n'
         '   -- waits in the scheduler, where it cannot block the other slot.\n'
         '   if self.下次技能==slot.name then\n'
         '    self.下次技能=nil\n'
         '    if self.__gm_queued_skill_v155==slot.name then\n'
         '     self.__gm_queued_skill_v155,self.__gm_queued_target_v155=nil,nil\n'
         '    end\n'
         '   end\n'
         '   -- Missing targets or other failed casts should not rescan the\n'
         '   -- screen at the normal polling rate. Keep the other slot ready.\n'
         '   if self.当前状态==0 then slot.retry_at=now+0.4 end\n')
    return source


def build_patch(output):
    build(output,base_path=BASE,base_sha=BASE_SHA,old=OLD,new=NEW,edit=edit_runtime)


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=OUTPUT)
    build_patch(parser.parse_args().out)
