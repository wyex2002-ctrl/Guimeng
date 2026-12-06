"""Check equipment identity through the native slot updater on Windows x86 LuaJIT."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from native_test_utils import standalone, trees
from patch_v432 import BASE, BASE_SHA, HERE, NEW, OLD, OUTPUT
from test_v375 import embedded


SLOT_FIXTURE = r"""
 local native=setfenv(assert(loadfile('slot_update.ljbc')),E)
 assert(debug.setupvalue(native,1,S))
 S.更新道具属性=native
 S.数据保护=function(t) return t end
 S.格式化道具属性=function() return 'test' end
 E.丰富文本_解析=function() return {},1,1 end
 E.Ae冻集={道具提示宽度=200}
 table.copy=function(t)
  local copy={}
  for key,value in pairs(t) do copy[key]=value end
  return copy
 end
"""

CASES = r"""
local old=boot('old')
local S,_,_,_,_,_,exits,E=boot('new')
local previous=assert(old.__gm_ac_api_v355)
local api=assert(S.__gm_ac_api_v355)
local bag=S.包裹物品组
local function equipment()
 return {名称='黑铁头盔',分类='装备',子类='头盔',叠加=0,数量=1,属性={},附加={},风格提示={}}
end
local function update(slot,extra,damage)
 return S.更新道具属性(slot,{数量=1,附加=extra,属性={最大破坏=damage}},false)
end

local item=equipment()
bag[5]={道具=item}
previous.sign_item(item)
assert(api.verify_item(item),'v1.431 signature must remain readable')
local uid=assert(item.附加.__gm_uid)
local signature=item.附加.__gm_isig
for i=1,200 do
 assert(update(5,{条数=2},i))
 assert(rawequal(bag[5].道具,item) and item.附加.__gm_uid==uid and api.verify_item(item))
end
assert(item.属性.最大破坏==200 and item.属性.物品重量==1 and item.附加.__gm_isig~=signature)

bag[6]={道具=item}
assert(update(5,{条数=3},22))
assert(item.附加.__gm_uid==uid,'another reference to the same object must not allocate an ID')
bag[6]=nil

local peer=equipment()
peer.附加.__gm_uid=uid
api.sign_item(peer)
bag[6]={道具=peer}
assert(update(5,{条数=4},23))
local reassigned=assert(item.附加.__gm_uid)
assert(reassigned~=uid and peer.附加.__gm_uid==uid)
assert(api.verify_item(item) and api.verify_item(peer) and api.audit_owned_slots(bag,true))
assert(update(5,{条数=5},24) and item.附加.__gm_uid==reassigned)

local new_item=equipment()
bag[7]={道具=new_item}
assert(update(7,{条数=2},10))
assert(new_item.附加.__gm_uid and api.verify_item(new_item) and api.audit_owned_slots(bag,true))
local first_uid=new_item.附加.__gm_uid
local template=equipment()
template.名称='青铜头盔'
S.游戏道具组={青铜头盔=template}
assert(S.更新道具属性(7,{名称='青铜头盔',数量=1,属性={},附加={}},false))
local replacement=bag[7].道具
assert(replacement.名称=='青铜头盔' and not rawequal(replacement,new_item))
assert(replacement.附加.__gm_uid~=first_uid and api.verify_item(replacement))
assert(exits()==0)

-- The established protection must reject corrupt state before the callback.
item.属性.最大破坏=25
assert(update(5,{条数=5},26)==false)
assert(exits()==1 and item.属性.最大破坏==25 and item.附加.__gm_uid==reassigned)
print('UID_PASS pre-existing signature, same item, alias, separate duplicate, new item and precheck')
"""


def verify(resource, runtime, report):
    baseline, before, original, old_source = embedded(BASE, OLD.decode())
    data, after, modules, source = embedded(resource, NEW.decode())
    assert sha256(baseline).hexdigest() == BASE_SHA and data[-10:] == baseline[-10:]
    assert [i for i in range(before.protos[0].nkgc)
            if before.protos[0].gc(i) != after.protos[0].gc(i)] == [12, 14]
    for mid in (12, 14):
        for old, new in zip(original[mid].protos, modules[mid].protos, strict=True):
            assert (old.bc, old.frame, old.uv) == (new.bc, new.frame, new.uv)
    assert b'local WAL_INTERVAL_MS=3000' in old_source and b'local WAL_INTERVAL_MS=3000' in source
    boot = (HERE / 'wal_regression_v375.lua').read_text(encoding='utf-8-sig').split("\nlocal old=boot('old')", 1)[0]
    load_runtime = " setfenv(assert(loadfile(source..'.lua')),E)(S)"
    assert boot.count(load_runtime) == 1
    boot = boot.replace(load_runtime, SLOT_FIXTURE + '\n' + load_runtime)
    native_module = modules[14]
    output = {}
    with TemporaryDirectory(prefix='guimeng-v432-') as directory:
        work = Path(directory)
        payloads = {'old.res': baseline, 'new.res': data, 'old.lua': old_source, 'new.lua': source,
                    'slot_update.ljbc': standalone(native_module, trees(native_module), 487)}
        for name, contents in payloads.items():
            (work / name).write_bytes(contents)
        for mode, options in (('normal', ''), ('hot', "require('jit.opt').start('hotloop=1','hotexit=1')\n")):
            (work / 'verify.lua').write_bytes((options + boot + CASES).encode('gbk'))
            result = run([str(runtime.resolve()), 'verify.lua'], cwd=work, capture_output=True, timeout=45)
            output[mode] = result.stdout.decode('gbk', errors='replace').strip()
            if result.stderr:
                print(result.stderr.decode('gbk', errors='replace'))
            result.check_returncode()
            assert 'UID_PASS' in output[mode], output[mode]
            print(mode, output[mode])
    report.write_text(json.dumps({
        'version': 'v' + NEW.decode(), 'base_sha256': BASE_SHA, 'sha256': sha256(data).hexdigest(),
        'bytes': len(data), 'scope': 'Laishi equipment UID during native item updates',
        'native_luajit_x86': output, 'v431_item_signature_accepted': True,
        'native_module_bytecode_unchanged': True, 'live_gameplay_test': False, 'all_passed': True,
    }, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--runtime', type=Path, required=True)
    parser.add_argument('--report', type=Path, default=HERE / 'validation_v432.json')
    args = parser.parse_args()
    verify(args.resource, args.runtime, args.report)
