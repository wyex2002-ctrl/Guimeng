 -- An audit getter on any slot can affect the whole bag. Keep the original
 -- audit and discard a staged projection when such a slot is encountered.
 local function audit_uses_proxy(slot,it)
  if getmetatable(slot)~=nil or getmetatable(it)~=nil then return true end
  local attr,extra=it.属性,it.附加
  if type(attr)=='table' and getmetatable(attr)~=nil then return true end
  if type(extra)=='table' and getmetatable(extra)~=nil then return true end
  local name,kind,subtype=it.名称,it.分类,it.子类
  return (name~=nil and type(name)~='string' and getmetatable(name)~=nil)
   or (kind~=nil and type(kind)~='string' and getmetatable(kind)~=nil)
   or (subtype~=nil and type(subtype)~='string' and getmetatable(subtype)~=nil)
 end
