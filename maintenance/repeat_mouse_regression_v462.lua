for _,kind in ipairs({'interface','neutral','item','skill'}) do
 local function interact(f)
  if kind=='interface' then
   f.E.Ae冻集.UI焦点=true
   f.held[1]=true
  elseif kind=='neutral' then
   f.E.Ae冻集.鼠标焦点事件对象={所属阵营='中立'}
   f.held[2]=true
  else
   f.E.Q_鼠标={被占用=true,占用类型=kind=='item' and '道具' or '技能'}
  end
 end

 local old=fixture('old')
 local previous=old.arm(112)
 old.arm(113)
 assert(previous.count==2)
 interact(old)
 assert(old.pump(.11).count==0,kind)

 local f=fixture('new')
 local state=f.arm(112)
 f.arm(113)
 assert(state.count==2)
 f.queue(true)
 f.pump(.11)
 assert(f.h.下次技能 and state.pending)
 local requests=#f.requests
 interact(f)
 for _=1,8 do f.pump(.11) end
 assert(state.count==2 and state.reason==nil and f.border(f.a)>0 and f.border(f.b)>0,kind)
 assert(#f.requests==requests and f.h.下次技能==nil and f.h.__gm_queued_target_v155==nil,kind)
 f.held[1],f.held[2]=nil,nil
 if f.E.Q_鼠标 then f.E.Q_鼠标.被占用=false end
 f.queue(false)
 f.pump(.11)
 f.pump(.11)
 assert(#f.requests==requests+2 and f.requests[requests+1]~=f.requests[requests+2],kind)
 -- A genuine global stop still takes priority, even during a drag.
 f.E.Q_鼠标={被占用=true,占用类型='技能'}
 f.held[27]=true
 f.pump()
 assert(state.count==0 and state.reason=='esc_key' and f.border(f.a)==0)
 assert(f.exits()==0)
end
print('PASS old release and new pause/resume for UI, neutral objects, items and skills; Escape still cancels both')
