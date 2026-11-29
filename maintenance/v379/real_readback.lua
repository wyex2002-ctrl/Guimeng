local ok_dat,dat=pcall(read_file,'real.dat')
assert(ok_dat)
local a,b=path..'.wal.a',path..'.wal.b'
files[path]=dat
for _,suffix in ipairs({'.wal','.wal.a','.wal.a.commit','.wal.b','.wal.b.commit'}) do
 files[path..suffix]=read_file('real.dat'..suffix)
end
local function seq(raw)
 local parts={}
 for part in raw:match('^([^\n]+)'):gmatch('[^|]+') do parts[#parts+1]=part end
 return assert(tonumber(parts[6]))
end
local a_seq,b_seq=seq(files[a]),seq(files[b])
local latest=a_seq>b_seq and a or b
local previous_seq=math.min(a_seq,b_seq)
local function load_seq()
 local S=boot('new')
 local _,reject,meta=S.__gm_ac_api_v355.unwrap_dat_bytes(path,dat)
 assert(not reject and type(meta.base_commit)=='string')
 local restored,denied=S.__gm_wal_try_load_v343(path,meta.base_commit,false)
 assert(restored and not denied)
 return S.__gm_ac_state_v355.session.save_seq
end
assert(load_seq()==math.max(a_seq,b_seq),'latest real, signed generation is read')
local actual=files[latest]
local logical_length=tonumber(files[latest..'.commit']:match('^GMWAB2|[ab]|(%d+)|'))
if logical_length then
 assert(logical_length<#actual)
else
 assert(files[latest..'.commit']:match('^GMWAB1|[ab]|'))
 logical_length=#actual
end
files[latest]=actual:sub(1,math.floor(logical_length/2))
assert(load_seq()==previous_seq,'half-written real candidate is ignored')
files[latest]=actual
files[latest..'.commit']=files[latest..'.commit']:sub(1,21)
assert(load_seq()==previous_seq,'half-written real commit record is ignored')
print('PASS recovered both real client generations and fell back after truncating copies of their candidate/marker')
