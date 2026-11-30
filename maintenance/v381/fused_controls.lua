 -- Read control metadata without invoking engine getters before the bag audit.
 local function wal_control_field(t,key,stage)
  local v=rawget(t,key)
  if v==nil then
   local mt=getmetatable(t)
   if mt~=nil and (type(mt)~='table' or rawget(mt,'__index')~=nil) then
    stage.fallback=true
   end
  end
  return v
 end

 local function wal_index_controls(bag)
  if type(bag)~='table' or getmetatable(bag)~=nil then return nil end
  local stage={heads={},links={},names={},items={},bindings={},writers={},
   count=0,seen=0,detached={copies={},count=0,pure_copy=true}}
  local wins=S.界面_窗口_数组
  if type(wins)~='table' then return stage end
  for i=1,#wins do
   local win=wal_control_field(wins,i,stage)
   local ctrls=type(win)=='table' and wal_control_field(win,'控件组',stage)
   if type(ctrls)=='table' then
    for j=1,#ctrls do
     local ctrl=wal_control_field(ctrls,j,stage)
     if type(ctrl)=='table' then
      local kind=wal_control_field(ctrl,'类型',stage)
      if kind==6 or kind==7 then
       local obj=wal_control_field(ctrl,'对象',stage)
       if type(obj)=='table' then
        local name=wal_control_field(ctrl,'名称',stage)
        if kind==6 then
         if not wal_control_field(obj,'禁止存档',stage) then
          local id=wal_control_field(obj,'标识',stage)
          if id~=nil and type(id)~='number' then return nil end
          if id~=nil and name~=nil then
           local order=stage.count+1
           stage.count=order
           stage.names[order]=name
           stage.links[order]=stage.heads[id]
           stage.heads[id]=order
          end
         end
        elseif name~=nil then
         stage.bindings[name]={wal_control_field(obj,'绑定技能',stage),
          wal_control_field(obj,'原始绑定',stage)}
        end
       end
      end
     end
     if stage.fallback then return nil end
    end
   end
   if stage.fallback then return nil end
  end
  return stage
 end

 local function wal_capture_audited_slot(stage,sid,item)
  local order=stage.heads[sid]
  if order==nil or (tonumber(item.数量) or 0)<=0 then return end
  local snapshot
  repeat
   local name=stage.names[order]
   if (stage.writers[name] or 0)<order then
    if snapshot==nil then
     snapshot=wal_project_item(item,stage.detached)
     if stage.detached.unsafe then
      stage.fallback=true
      return
     end
     stage.seen=stage.seen+1
    end
    stage.writers[name]=order
    stage.items[name]=snapshot
   end
   order=stage.links[order]
  until order==nil
 end
