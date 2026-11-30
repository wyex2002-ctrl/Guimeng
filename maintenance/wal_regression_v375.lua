assert(jit.version:match('^LuaJIT 2%.0'))
local ffi=require('ffi')
assert(ffi.os=='Windows')
local function read_file(name)
 local f=assert(io.open(name,'rb'))
 local bytes=f:read('*a')
 f:close()
 return bytes
end

local files={}
local path='GameDate/归梦_1.dat'
local base='ABCDEF0123456789ABCDEF01'
local data=base..'CONTROLLED_SAVE_BODYa'
local prevent_replace=false
local corrupt_after_write=false

local function boot(source,mode)
 local res=read_file(source..'.res')
 local now,exits,hashes,fail_hash=1,0,0,false
 local role={名称='检查角色',性别=1,职业=1,金币=250}
 local core={
  MD5=function(s) return string.format('%08X',#s)..string.rep('A',24) end,
  加解密_f=function(s) return s end,
  读入文件=function(p)
   if p=='Lib/game.res' then return res end
   return files[p] or ''
  end,
  写到文件=function(p,s)
   if p==path..'.wal.tmp' and corrupt_after_write then files[p]=s:sub(1,16)
   else files[p]=s end
   return true
  end,
  删除文件=function(p) files[p]=nil return true end,
 }
 local api_ffi=setmetatable({
  os=mode=='fallback' and 'Linux' or ffi.os,
  load=function(dll)
   local handle=ffi.load(dll)
   if dll=='kernel32' then
    return {QueryPerformanceCounter=handle.QueryPerformanceCounter,
            QueryPerformanceFrequency=handle.QueryPerformanceFrequency}
   end
   assert(dll=='bcrypt',dll)
   return setmetatable({BCryptHash=function(...)
    hashes=hashes+1
    if fail_hash then return -1 end
    return handle.BCryptHash(...)
   end},{__index=function(_,name) return handle[name] end})
  end,
  cast=function(name,value) return value end,
  C={
   CreateFileA=function() return {} end,
   MoveFileExA=function(from,to,flags)
    if prevent_replace or not files[from] then return 0 end
    files[to],files[from]=files[from],nil
    return 1
   end,
   DeleteFileA=core.删除文件,
   GetTickCount64=function() return now*1000 end,
  },
 },{__index=ffi})
 local E=setmetatable({
  Ux雌={版本选择='来世续缘',人物选择=1,啾啾啵啵=function() return role end,
         托管显示={屏幕提示=function() end}},
  核心=core,引擎={取运行时间=function() return now end},
  Ae冻={地图名称='测试图',鼠标事件ID=0},Gly独={鼠标道具=0},FXru胃啪={HP=500,等级=1},
  os=setmetatable({time=function() return 1700000000+math.floor(now) end,
                   exit=function() exits=exits+1 end},{__index=os}),
  io={open=function() return nil end},
  require=function(name) if name=='ffi' then return api_ffi end return require(name) end,
 },{__index=_G})
 E._G=E
 E.loadstring=function(s,name)
  local fn,err=loadstring(s,name)
  return fn and setfenv(fn,E),err
 end
 local item={名称='木剑',分类='装备',数量=1,附加={}}
 local S={Hero={属性={hp=500,等级=1},地图格子={x=10,y=10}},包裹物品组={{道具=item}}}
 setfenv(assert(loadfile(source..'.lua')),E)(S)
 assert(S.__gm_persistence_ready_v363())
 return S,role,item,function(t) now=t end,function() return hashes end,
        function() fail_hash=true end,function() return exits end
end

local old=boot('old')
local new,role,item,clock,hashes,fail_hash,exits=boot('new')
local fallback,_,_,_,fallback_hashes=boot('new','fallback')
local old_api,new_api,fallback_api=old.__gm_ac_api_v355,new.__gm_ac_api_v355,fallback.__gm_ac_api_v355
assert(hashes()>0 and fallback_hashes()==0)
for _,payload in ipairs({'','abc','\0\128\255',string.rep('A\0B\255',114108)}) do
 local tag=old_api.hash16(payload,'WAL2_BODY_V355')
 assert(new_api.hash16(payload,'WAL2_BODY_V355')==tag)
 assert(fallback_api.hash16(payload,'WAL2_BODY_V355')==tag)
end
local fresh=assert(old_api.wrap_dat_bytes(path,data))
files[path]=fresh
assert(new_api.unwrap_dat_bytes(path,fresh)==data)
local new_dat=assert(new_api.wrap_dat_bytes(path,data))
assert(old_api.unwrap_dat_bytes(path,new_dat)==data)
assert(select(2,new_api.unwrap_dat_bytes(path,fresh:gsub('CONTROLLED','ALTERED'))))
assert(select(2,new.__gm_wal_try_load_v343(path,base,false))==false)

local function tick(t)
 clock(t)
 for _=1,5 do new.__gm_wal_frame_tick_v343() end
end
tick(1)
tick(3.999)
assert(not files[path..'.wal'],'three-second gate')
tick(4)
local committed=assert(files[path..'.wal'])
local profile=new.__gm_wal_state_v343.last_profile
assert(profile.outcome=='committed')
for _,k in ipairs({'snapshot','check','sign','write','encode','peak','temp_write','readback','replace'}) do
 assert(type(profile[k])=='number' and profile[k]>=0,k)
end
local restored,denied=old.__gm_wal_try_load_v343(path,base,false)
assert(restored and not denied and restored[8].金币==250)
corrupt_after_write=true
tick(7.1)
assert(files[path..'.wal']==committed and not files[path..'.wal.tmp'])
assert(new.__gm_wal_state_v343.last_profile.outcome=='failed')
corrupt_after_write=false
prevent_replace=true
tick(10.2)
assert(files[path..'.wal']==committed and not files[path..'.wal.tmp'])
prevent_replace=false
tick(13.3)
assert(files[path..'.wal']~=committed and new.__gm_wal_state_v343.last_profile.outcome=='committed')

local tag=old_api.hash16('fallback payload','WAL2_BODY_V355')
fail_hash()
assert(new_api.hash16('fallback payload','WAL2_BODY_V355')==tag)
local hashes_after_failure=hashes()
assert(new_api.hash16('fallback payload','WAL2_BODY_V355')==tag and hashes()==hashes_after_failure)
local last_good=files[path..'.wal']
item.附加.__gm_isig=nil
tick(16.4)
assert(exits()==1 and new.__gm_ac_locked_v355 and files[path..'.wal']==last_good)
print('WAL interval, original HMAC compatibility, fallback, atomic write failure and tamper guard passed')
