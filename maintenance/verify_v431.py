"""Verify v1.431 item-signature false-exit fixes (更新道具属性, ensure_mount_batch, enchant) and anti-tamper invariants."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import re

import lua51_eval
from lua51_eval import LuaTable, syntax_check
from patch_v372 import transform_core
from patch_v431 import BASE, BASE_SHA, HERE, NEW, OLD, OUTPUT
from register_gaps_v406 import Flow, captures
from test_v300 import make_env
from test_v375 import embedded


def unpack_core_src(runtime_bytes):
    block, = re.finditer(rb'(?m)^  local _p=table\.concat\(\{\n((?:   \[\[[0-9A-F]+\]\],\n)+)  \}\)\n', runtime_bytes)
    packed = bytes.fromhex(b''.join(re.findall(rb'\[\[([0-9A-F]+)\]\]', block[1])).decode('ascii'))
    return transform_core(packed).decode('gbk')


def check_lua_source(src, label):
    norm = re.sub(r'\[\[(.*?)\]\]', lambda m: repr(m.group(1)), src, flags=re.S)
    orig_parse_stmt = lua51_eval.Parser.parse_stmt

    def patched_parse_stmt(self):
        t, v, _ = self.cur()
        if t == 'KW' and v == 'repeat':
            self.pos += 1
            body = self.parse_block({'until'})
            self.expect('KW', 'until')
            cond = self.parse_exp()
            return ('repeat', cond, body)
        return orig_parse_stmt(self)

    lua51_eval.Parser.parse_stmt = patched_parse_stmt
    try:
        res = syntax_check(norm)
    finally:
        lua51_eval.Parser.parse_stmt = orig_parse_stmt
    assert res['ast_ok'] is True and res['max_locals'] <= 198, (label, res)
    for ch in src:
        b = ch.encode('gbk')
        assert not (len(b) == 2 and b[1] == 0x5C), f'GBK 0x5C hazard in {label}: {ch!r}'


def run_eval_only(runtime_src, core_src, data, report):
    check_lua_source(runtime_src, 'runtime_v431')
    check_lua_source(core_src, 'ac_core_v431')
    assert "local GAME_PATCH_VER='1.431'" in core_src

    # Extract real ac_core item-signing/stack/update/audit functions
    c_item_start = core_src.index(' local ITEM_ATTR_KEYS={')
    c_item_end = core_src.index(' -- -----------------------------------------------------------------------\n -- Module 8:')
    c_stack_start = core_src.index(' local active_slot_update_depth=0')
    c_stack_end = core_src.index(' local function copy_stack_row(row)')

    core_snippet = (
        "local S, G_ROOT, get_U, is_laishi, unproxy = ...\n"
        "local ac = {ready=true, locked=false, item_uid_seq=0, session={role_id='R1', legacy_items=false}}\n"
        "local exit_log = {}\n"
        "local function trigger_silent_exit(code, stage)\n"
        " ac.locked = true\n"
        " table.insert(exit_log, {code=code, stage=stage})\n"
        " return false, code\n"
        "end\n"
        "local function is_finite_num(v) return type(v)=='number' and v==v and v~=math.huge and v~=-math.huge end\n"
        "local function canon_val(v, d)\n"
        " if type(v)~='table' then return tostring(v) end\n"
        " local ks={}; for k in pairs(unproxy(v)) do ks[#ks+1]=tostring(k) end; table.sort(ks)\n"
        " local p={}; for i=1,#ks do local k=ks[i]; p[i]=k..'='..canon_val(v[k], (d or 0)+1) end\n"
        " return '{'..table.concat(p,',')..'}'\n"
        "end\n"
        "local function sign_v363(msg, tag) return 'SIG_'..tag..'_'..tostring(#msg)..'_'..string.sub(msg,1,24) end\n"
        "local function ac_hash16(msg, tag) return 'H16_'..tostring(#msg) end\n"
        "local function native_time() return 1000 end\n"
        + core_src[c_item_start:c_item_end]
        + "\n"
        + core_src[c_stack_start:c_stack_end]
        + "\n"
        "S.__gm_ac_api_v355 = {\n"
        " sign_item=sign_item_v355,\n"
        " verify_item=verify_item_v355,\n"
        " run_slot_item_update=run_slot_item_update,\n"
        " audit_owned_slots=audit_owned_slots_v355,\n"
        "}\n"
        "S.__gm_ac_ready_v355 = true\n"
        "S.__gm_ac_locked_v355 = false\n"
        "return ac, exit_log, verify_item_v355, audit_owned_slots_v355\n"
    )
    syntax_check(core_snippet)

    # Extract real ensure_mount_batch from runtime_src
    m_start = runtime_src.index(" local BATCH_KEY='__gm_oil_batch_v263'")
    m_end = runtime_src.index(" S.__gm_on_slot_item_v299=function(")
    mount_snippet = (
        "local S, G_ROOT, get_U, is_laishi, unproxy, finite = ...\n"
        "local function deep_copy(t)\n"
        " if type(t)~='table' then return t end\n"
        " local o={}; for k,v in pairs(unproxy(t)) do o[k]=deep_copy(v) end; return o\n"
        "end\n"
        "local function protect_table(t) return t end\n"
        + runtime_src[m_start:m_end]
        + "\n"
    )
    syntax_check(mount_snippet)

    # Extract real boot wrapper for S.更新道具属性
    w_start = runtime_src.index('  local _orig_upd=S.更新道具属性')
    w_end = runtime_src.index('  local _orig_ls=S.__gm_load_state_v299')
    wrap_snippet = "local S = ...\n" + runtime_src[w_start:w_end] + "\n"
    syntax_check(wrap_snippet)

    # Extract real enchant overwrite and first-time snippets
    ov_start = runtime_src.index("            local api=S.__gm_ac_api_v355\n            if S.__gm_ac_ready_v355")
    ov_end = runtime_src.index("            local consumed=false")
    ov_snippet = (
        "local S, unproxy, cur_tm, cur_tex, record, ok_ct, ctcell, show_red_msg_v337 = ...\n"
        + runtime_src[ov_start:ov_end]
        + "\nreturn true\n"
    )
    syntax_check(ov_snippet)

    ft_start = runtime_src.index("          local api_first=S.__gm_ac_api_v355")
    ft_end = runtime_src.index("          if sid then")
    ft_snippet = (
        "local S, unproxy, orig_box, a1, a2, a3, a4, a5, bag_arr, sid, tmodel, titem, tex = ...\n"
        + runtime_src[ft_start:ft_end]
        + "\nreturn r1\n"
    )
    syntax_check(ft_snippet)

    env = make_env(story='来世续缘')
    ev, S, U, G = env['ev'], env['S'], env['U'], env['ev'].G.rawget('Gly独')
    tbl = ev.G.get('table')
    if tbl.rawget('concat') is None:
        tbl.rawset('concat', lambda t, sep='': sep.join(str(t.rawget(i)) for i in range(1, t.length() + 1)))
    if tbl.rawget('sort') is None:
        from functools import cmp_to_key
        def tbl_sort(t, cmp_fn=None):
            items = [t.rawget(i) for i in range(1, t.length() + 1)]
            if cmp_fn is not None:
                items.sort(key=cmp_to_key(lambda a, b: -1 if cmp_fn(a, b) else 1))
            else:
                items.sort()
            for idx, val in enumerate(items, 1):
                t.rawset(idx, val)
        tbl.rawset('sort', tbl_sort)
    ev.G.rawset('引擎', LuaTable({
        '取随机小数': lambda self=None, a=0, b=1: 0.25,
        '取随机整数': lambda self=None, a=1, b=50: 5,
    }))
    S.rawset('包裹物品组', LuaTable())
    S.rawset('游戏道具组', LuaTable())

    # Simulate m14/p487 (更新道具属性) exact bytecode sequence:
    # bc 80: __gm_stack_count_v363(item, count) -> bc 157..187: overwrite 属性 & 附加 -> bc 238: __gm_stack_count_v363(item, 1) when 叠加==0
    lua_helpers = ev.G.get('loadstring')(r"""
    local S, G_ROOT = ...
    local function clone_tbl(t)
     if type(t)~='table' then return t end
     local o={}
     for k,v in pairs(t) do o[k]=clone_tbl(v) end
     return o
    end
    S.更新道具属性 = function(slot_id, data)
     local cell = S.包裹物品组[slot_id]
     if type(cell)~='table' or type(cell.道具)~='table' then return true end
     local item = cell.道具
     if type(data)=='table' then
      if type(data.数量)=='number' and data.数量 > 0 then
       S.__gm_stack_count_v363(item, data.数量)
      end
      for k,v in pairs(data) do
       if k=='属性' or k=='附加' then
        item[k] = clone_tbl(v)
       elseif k~='数量' and k~='资源' then
        item[k] = v
       end
      end
     end
     if item.叠加 == 0 then
      S.__gm_stack_count_v363(item, 1)
     end
     if item.分类 == '装备' then
      item.需要等级 = 1
      if type(item.属性)=='table' then item.属性.物品重量 = 1 end
      if type(item.附加)=='table' then item.附加.重量 = 1 end
     end
     return true
    end
    """)
    lua_helpers(S, ev.G)

    def unproxy_py(v):
        return v

    def is_laishi_py():
        return U.rawget('版本选择') == '来世续缘'

    def finite_py(v):
        return v if isinstance(v, (int, float)) else None

    ac, exit_log, verify_item, audit_slots = ev.G.get('loadstring')(core_snippet)(
        S, ev.G, lambda: U, is_laishi_py, unproxy_py
    )
    ev.G.get('loadstring')(mount_snippet)(
        S, ev.G, lambda: U, is_laishi_py, unproxy_py, finite_py
    )
    ev.G.get('loadstring')(wrap_snippet)(S)

    ov_fn = ev.G.get('loadstring')(ov_snippet)
    ft_fn = ev.G.get('loadstring')(ft_snippet)

    def reset_bag():
        S.rawset('包裹物品组', LuaTable())
        ac.rawset('locked', False)
        S.rawset('__gm_ac_locked_v355', False)
        while exit_log.length() > 0:
            exit_log.rawset(exit_log.length(), None)

    def put_new_item(slot_id, item_dict, data_dict):
        bag = S.rawget('包裹物品组')
        it = LuaTable(item_dict)
        bag.rawset(slot_id, LuaTable({'道具': it}))
        S.rawget('更新道具属性')(slot_id, LuaTable(data_dict))
        return bag.rawget(slot_id).rawget('道具')

    # Test 1: Exact 16:09:28 crash repro (non-stackable 叠加==0 with 数量=1 and unsigned 附加)
    reset_bag()
    it1 = put_new_item(
        5,
        {'名称': '黑铁头盔', '分类': '装备', '子类': '头盔', '价格': 1000, '叠加': 0, '数量': 1},
        {'数量': 1, '附加': LuaTable({'条数': 2}), '属性': LuaTable({'最大破坏': 10})},
    )
    assert exit_log.length() == 0, exit_log
    assert isinstance(it1.rawget('附加').rawget('__gm_isig'), str)
    assert verify_item(it1) is True
    assert audit_slots(S.rawget('包裹物品组'), True) is True

    # Test 2: Existing signed item mutated via S.更新道具属性
    S.rawget('更新道具属性')(5, LuaTable({
        '数量': 1,
        '持久': 12,
        '属性': LuaTable({'最大破坏': 15}),
        '附加': LuaTable({'条数': 3, '强化装备': 1}),
    }))
    assert exit_log.length() == 0, exit_log
    assert verify_item(it1) is True
    assert audit_slots(S.rawget('包裹物品组'), True) is True

    # Test 3: Duplicate __gm_uid deduplication across slots
    uid_a = it1.rawget('附加').rawget('__gm_uid')
    sig_a = it1.rawget('附加').rawget('__gm_isig')
    assert isinstance(uid_a, str) and len(uid_a) > 0
    it2 = put_new_item(
        6,
        {'名称': '黑铁头盔', '分类': '装备', '子类': '头盔', '价格': 1000, '叠加': 0, '数量': 1},
        {'数量': 1, '附加': LuaTable({'__gm_uid': uid_a, '__gm_isig': sig_a, '条数': 2}), '属性': LuaTable({'最大破坏': 10})},
    )
    assert exit_log.length() == 0, exit_log
    assert it2.rawget('附加').rawget('__gm_uid') != uid_a
    assert verify_item(it2) is True
    assert audit_slots(S.rawget('包裹物品组'), True) is True

    # Test 4: Mount ensure_mount_batch re-signs signed mount
    mnt = put_new_item(
        7,
        {'名称': '赤兔马', '分类': '装备', '子类': '坐骑', '价格': 5000, '叠加': 0, '数量': 1},
        {'数量': 1, '附加': LuaTable(), '属性': LuaTable()},
    )
    res_m = S.rawget('__gm_ensure_mount_batch_v299')(mnt, 'add_item')
    assert res_m == 'initialized', res_m
    assert mnt.get('附加').get('__gm_oil_batch_v263') is not None
    assert verify_item(mnt) is True
    assert audit_slots(S.rawget('包裹物品组'), True) is True

    # Test 5: First-time enchant and overwrite enchant re-signing (with distinct UI mirror)
    ui_mnt = LuaTable({'名称': '赤兔马', '分类': '装备', '子类': '坐骑', '附加': LuaTable()})
    def orig_box(a1, a2, a3, a4, a5):
        mnt.rawget('附加').rawset('套装属性', '赤龙套装')
        return True
    assert ft_fn(S, unproxy_py, orig_box, 1, 7, 3, 4, 5, S.rawget('包裹物品组'), 7, mnt, ui_mnt, mnt.rawget('附加')) is True
    assert mnt.get('附加').get('套装属性') == '赤龙套装'
    assert ui_mnt.get('附加').get('__gm_isig') == mnt.get('附加').get('__gm_isig')
    assert verify_item(mnt) is True
    assert audit_slots(S.rawget('包裹物品组'), True) is True

    ov_msgs = []
    rec = LuaTable({'snap_new': '火影套装'})
    ctcell = LuaTable({'道具': ui_mnt})
    assert ov_fn(S, unproxy_py, mnt, mnt.get('附加'), rec, True, ctcell, lambda m: ov_msgs.append(m)) is True
    assert ov_msgs == []
    assert mnt.get('附加').get('套装属性') == '火影套装'
    assert ui_mnt.get('附加').get('__gm_isig') == mnt.get('附加').get('__gm_isig')
    assert verify_item(mnt) is True
    assert audit_slots(S.rawget('包裹物品组'), True) is True

    # Test 6: Anti-tamper negative tests MUST still catch tampering
    # 6a. Tamper 最大破坏 in memory -> S.更新道具属性 must trigger E_ITEM_SIG_MISMATCH
    it1.rawget('属性').rawset('最大破坏', 9999)
    S.rawget('更新道具属性')(5, LuaTable({'数量': 1}))
    assert exit_log.length() == 1 and exit_log.rawget(1).rawget('code') == 'E_ITEM_SIG_MISMATCH', exit_log
    assert exit_log.rawget(1).rawget('stage') == 'update_item'

    # 6b. Strip __gm_isig from observed item -> direct __gm_stack_count_v363 must trigger E_ITEM_SIG_MISSING
    reset_bag()
    mat = put_new_item(
        8,
        {'名称': '食人花树叶', '分类': '道具', '子类': '材料', '价格': 15, '叠加': 1, '数量': 5},
        {'数量': 5, '附加': LuaTable({'叠加上限': 999}), '属性': LuaTable()},
    )
    assert exit_log.length() == 0
    mat.rawget('附加').rawset('__gm_isig', None)
    S.rawget('__gm_stack_count_v363')(mat, 6)
    assert exit_log.length() == 1 and exit_log.rawget(1).rawget('code') == 'E_ITEM_SIG_MISSING', exit_log
    assert exit_log.rawget(1).rawget('stage') == 'stack'

    # Test 7: 200x hoisted loop
    for i in range(200):
        reset_bag()
        eq = put_new_item(
            10,
            {'名称': '黑铁头盔', '分类': '装备', '子类': '头盔', '价格': 1000 + i, '叠加': 0, '数量': 1},
            {'数量': 1, '附加': LuaTable({'条数': (i % 6) + 1}), '属性': LuaTable({'最大破坏': 10 + (i % 5)})},
        )
        mt = put_new_item(
            11,
            {'名称': '食人花树叶', '分类': '道具', '子类': '材料', '价格': 15, '叠加': 1, '数量': 1},
            {'数量': (i % 10) + 1, '附加': LuaTable({'叠加上限': 999}), '属性': LuaTable()},
        )
        mn = put_new_item(
            12,
            {'名称': '赤兔马', '分类': '装备', '子类': '坐骑', '价格': 5000, '叠加': 0, '数量': 1},
            {'数量': 1, '附加': LuaTable(), '属性': LuaTable()},
        )
        assert S.rawget('__gm_ensure_mount_batch_v299')(mn, 'loop') == 'initialized'
        assert exit_log.length() == 0
        assert verify_item(eq) is True and verify_item(mt) is True and verify_item(mn) is True
        assert audit_slots(S.rawget('包裹物品组'), True) is True

    summary = 'PASS lua51_eval: 更新道具属性 atomic sign/verify, UID dedup, mount batch, enchant first+overwrite, negative tamper, 200x loop'
    print(summary)
    report.write_text(json.dumps({
        'version': 'v1.431',
        'base_sha256': BASE_SHA,
        'sha256': sha256(data).hexdigest(),
        'bytes': len(data),
        'scope': 'Fix item-signature false exits in 更新道具属性, ensure_mount_batch, and enchant scroll paths',
        'verification_mode': 'python_lua51_eval_windows',
        'native_luajit_x86': False,
        'live_gameplay_test': False,
        'bytecode_unchanged': True,
        'register_gaps_v406': 0,
        'lua51_eval': summary,
    }, indent=2) + '\n', encoding='utf-8')


def verify(resource, runtime, report, eval_only=False):
    old_data, before, original, _ = embedded(BASE, OLD.decode())
    data, after, modules, source = embedded(resource, NEW.decode())
    assert sha256(old_data).hexdigest() == BASE_SHA
    assert data[-10:] == old_data[-10:]
    assert [i for i in range(before.protos[0].nkgc)
            if before.protos[0].gc(i) != after.protos[0].gc(i)] == [12, 14]
    for mid in (12, 14):
        for old, new in zip(original[mid].protos, modules[mid].protos, strict=True):
            assert (old.bc, old.frame, old.uv) == (new.bc, new.frame, new.uv)
        caps = captures(modules[mid])
        for p, cap in zip(modules[mid].protos, caps, strict=True):
            assert list(Flow(p, cap).gaps(Flow(p, cap).missing())) == [], (mid, p.idx)

    runtime_src = source.decode('gbk')
    core_src = unpack_core_src(source)
    if eval_only or runtime is None:
        return run_eval_only(runtime_src, core_src, data, report)

    raise SystemExit('Run with --eval-only on this host (no native 32-bit luajit.exe)')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--resource', type=Path, default=OUTPUT)
    parser.add_argument('--runtime', type=Path, default=None)
    parser.add_argument('--eval-only', action='store_true')
    parser.add_argument('--report', type=Path, default=HERE.parent / 'docs' / 'reports' / 'validation_v431.json')
    args = parser.parse_args()
    verify(args.resource, args.runtime, args.report, eval_only=args.eval_only)
