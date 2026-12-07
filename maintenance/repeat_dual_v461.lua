  local function clear_repeat_pending(self,state)
   local name=state.pending
   if not name then return end
   if self.下次技能==name and self.__gm_queued_skill_v155==state.pending_queue
       and self.__gm_queued_target_v155==state.pending_target then
    self.下次技能=nil
    if self.__gm_queued_skill_v155==name then
     self.__gm_queued_skill_v155,self.__gm_queued_target_v155=nil,nil
    end
   end
   state.pending,state.pending_key,state.pending_queue,state.pending_target=nil,nil,nil,nil
  end

  local function repeat_control_v335(self,mode,tag,message)
   if not is_laishi() or mode=='probe' or mode=='log' then
    return orig(self,mode,tag,message)
   end
   local state=self.__gm_repeat_skill_v229
   if mode=='cancel' and not state then return end
   local E=G_ROOT.Ae冻集
   if type(E)~='table' then return end
   local L=G_ROOT.L常量 or {}
   local eng=G_ROOT.引擎
   local sys=get_env_val('Sys') or G_ROOT.Sys
   local delta=get_env_val('dt')
   if type(delta)~='number' then delta=0 end
   local focused=not not E.屏幕焦点
   local has_ev=type(eng)=='table' and type(eng.取按键事件)=='function'
   local has_down=type(eng)=='table' and type(eng.取按键按下)=='function'
   local left,right=L.键_鼠标左,L.键_鼠标右
   local mouse=focused and has_ev and ((left and eng:取按键事件(left)) or (right and eng:取按键事件(right)))
   local ae=G_ROOT.Ae冻
   local mapid=type(ae)=='table' and ae.地图id or nil
   if not state or not state.slots then
    local ok,logger=false,nil
    if type(sys)=='table' and type(sys.get)=='function' then
     ok,logger=pcall(sys.get,'__gm_diag_checkpoint_v159')
    end
    state={logger=ok and type(logger)=='function' and logger or nil,log_left=240,pulse=0,idle_reports=0,
     down={},slots={},holds={},count=0,frame=0,blocked=true,elapsed=0,map=G_ROOT.Q_地图,mapid=mapid}
    self.__gm_repeat_skill_v229=state
    self:__gm_repeat_control_v229('log','ready','entry=v461 hero='..tostring(self.id))
   end
   local focus_return=focused and state.focused==false
   state.focused=focused
   state.probe_age=(state.probe_age or 0)+math.max(0,math.min(delta,3))
   if state.probe_order and state.probe_age-(state.probe_snapshot_age or 0)>=5 then
    state.probe_snapshot_age=state.probe_age
    if type(state.logger)=='function' and #state.probe_order>0 then
     state.probe_snapshot_index=((state.probe_snapshot_index or 0)%#state.probe_order)+1
     pcall(state.logger,'repeat.skill_snapshot',state.probe_samples[state.probe_order[state.probe_snapshot_index]])
    end
   end

   local focus=E.鼠标焦点事件对象
   local combat_focus=type(focus)=='table' and (focus.所属阵营=='敌方' or focus.所属阵营=='友方')
   local qmouse=G_ROOT.Q_鼠标
   local key_esc=L.键_ESC or L.键_退出 or 27
   local reason
   if mode=='cancel' then reason='map_cleanup'
   elseif mouse and (E.UI焦点 or (type(focus)=='table' and not combat_focus)) then reason='mouse_interaction'
   elseif E.游戏暂停 then reason='paused'
   elseif E.逻辑跳过 or (E.逻辑暂停 or 0)>0 then reason='logic_pause'
   elseif E.镜头ID~=self.id then reason='camera'
   elseif self.已经死亡 or not self.属性 or self.属性.hp<=0 then reason='dead'
   elseif self.属性.禁攻击 then reason='attack_disabled'
   elseif not self.剧情表 or #self.剧情表~=0 then reason='scripted'
   elseif qmouse and qmouse.被占用 then reason='drag_item'
   elseif state.map~=G_ROOT.Q_地图 or state.mapid~=mapid then reason='map_changed'
   elseif delta<0 or (focused and not focus_return and delta>3) then reason='frame_delta'
   elseif focused and not focus_return and
       ((has_down and eng:取按键按下(key_esc)) or (has_ev and eng:取按键事件(key_esc))) then reason='esc_key' end

   local frame=state.frame+1
   state.frame=frame
   local slots,holds=state.slots,state.holds
   local entries=E.快捷事件组 or {}
   local any,first_ready,second_ready=false,nil,nil
   for i=1,#entries do
    local entry=entries[i]
    local key=entry.键值
    if type(key)=='number' and key>0 then
     local down=focused and has_ev and eng:取按键事件(key) and true or false
     local previous=state.down[key]
     local edge=down and previous~=frame-1 and previous~=frame and not focus_return
     state.down[key]=down and frame or nil
     any=any or down
     local slot=slots[key]
     local name,event=entry.绑定技能,entry.事件
     local info=self.技能信息 and self.技能信息[name]
     local skill=info and info.对象
     local eligible=(down or slot) and skill and info.可用~=false and type(event)=='function'
      and skill.施放位置=='目标' and skill.目标类型=='敌方' and type(skill.穿透模式)=='number'
      and skill.穿透模式<=0 and type(skill.施法距离)=='number' and skill.施法距离>1
      and type(skill.发射数量)=='number' and skill.发射数量<=1 and type(skill.作用范围)=='table'
     if eligible then
      for direction=1,8 do
       local range=skill.作用范围[direction]
       if type(range)~='table' or #range>1 then eligible=false;break end
      end
     end
     if down and info then
      state.probe_key=key
      self:__gm_repeat_control_v229('probe',name,reason)
     end
     if eligible and slot and slot.entry==entry and slot.name==name and slot.event==event and not edge then
      slot.seen=frame
     elseif eligible and down and not slot and not state.blocked and not reason then
      local hold=holds[key]
      if edge and state.count<2 then
       holds[key]={key=key,name=name,entry=entry,event=event,elapsed=0,seen=frame}
       self:__gm_repeat_control_v229('log','hold','key='..key..' skill='..name..' seconds=0')
      elseif hold and hold.entry==entry and hold.name==name and hold.event==event then
       hold.seen,hold.elapsed=frame,hold.elapsed+delta
       if hold.elapsed+1e-9>=1 then
        holds[key]=nil
        if not first_ready then first_ready=hold elseif not second_ready then second_ready=hold end
       end
      end
     end
    end
   end

   if state.pending and (self.下次技能~=state.pending or self.__gm_queued_skill_v155~=state.pending_queue
       or self.__gm_queued_target_v155~=state.pending_target) then clear_repeat_pending(self,state) end
   if reason then
    if state.active or (any and state.reason~=reason) then
     self:__gm_repeat_control_v229('log',state.active and 'stop' or 'blocked','reason='..reason)
    end
    clear_repeat_pending(self,state)
    for key in pairs(slots) do slots[key]=nil end
    for key in pairs(holds) do holds[key]=nil end
    state.reason,state.blocked,state.active,state.count,state.elapsed=reason,true,false,0,0
    state.last_key,state.map,state.mapid=nil,G_ROOT.Q_地图,mapid
    return
   end
   state.reason=nil
   if state.blocked then
    if not any then state.blocked=false end
    return
   end
   local count=0
   for key,slot in pairs(slots) do
    if slot.seen==frame then
     count=count+1
     slot.phase=(slot.phase+delta*0.6)%1
    else
     if state.pending_key==key then clear_repeat_pending(self,state) end
     slots[key]=nil
     self:__gm_repeat_control_v229('log','stop','key='..key..' skill='..slot.name)
    end
   end
   for key,hold in pairs(holds) do
    if hold.seen~=frame then holds[key]=nil end
   end
   for i=1,2 do
    local slot=i==1 and first_ready or second_ready
    if not slot or count>=2 then break end
    slots[slot.key]=slot
    slot.active,slot.phase,slot.requests=true,0,0
    count=count+1
    self:__gm_repeat_control_v229('log','start','key='..slot.key..' skill='..slot.name..' seconds='..slot.elapsed)
   end
   state.count,state.active=count,count>0
   state.pulse=state.pulse+math.min(delta,0.5)
   if state.pulse>=5 and (any or state.active or state.idle_reports<4) then
    state.pulse=0;state.idle_reports=state.idle_reports+1
    if type(state.logger)~='function' and type(sys)=='table' and type(sys.get)=='function' then
     local ok,logger=pcall(sys.get,'__gm_diag_checkpoint_v159')
     if ok and type(logger)=='function' then state.logger=logger end
    end
    self:__gm_repeat_control_v229('log','pulse','active_slots='..count..' held='..tostring(any)
     ..' stiffness='..tostring(self.硬直)..' camera='..tostring(E.镜头ID)..'/'..tostring(self.id))
   end
   if not state.active then
    state.elapsed,state.last_key=0,nil
    return
   end
   if mouse or self.抵达目标点==false then clear_repeat_pending(self,state) end
   state.elapsed=state.elapsed+delta
   if (self.硬直 or 0)>0 or any or mouse or self.抵达目标点==false or state.elapsed<0.1 then return end
   state.elapsed=state.elapsed%0.1
   -- One original queue for manual and repeat casts, even with two active keys.
   if self.下次技能~=nil then return end
   local next_slot,previous_slot
   for key,slot in pairs(slots) do
    local info=self.技能信息 and self.技能信息[slot.name]
    if info and not info.开始CD效果 and info.可触发~=false then
     if key~=state.last_key then next_slot=slot;break end
     previous_slot=slot
    end
   end
   local slot=next_slot or previous_slot
   if not slot then return end
   state.last_key=slot.key
   slot.requests=slot.requests+1
   if slot.requests<=3 or slot.requests%20==0 then
    self:__gm_repeat_control_v229('log','cast','request='..slot.requests..' key='..slot.key..' skill='..slot.name)
   end
   slot.event(2)
   if self.下次技能==slot.name then
    state.pending,state.pending_key=slot.name,slot.key
    state.pending_queue,state.pending_target=self.__gm_queued_skill_v155,self.__gm_queued_target_v155
   end
  end
