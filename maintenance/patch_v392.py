"""Build the Laishi element system from the installed v1.391 baseline."""

import argparse
from hashlib import sha256
from pathlib import Path

from ljdis import OPS
from ljtool import Proto, rc4
from patch_v139 import abc, ad, gcid
from patch_v201 import set_string
from patch_v289 import splice
from patch_v372 import ARCHIVE_CIPHER, bump_versions, module_packet, update_database_tag
from resource_tools import decode

HERE = Path(__file__).resolve().parent
BASE = HERE / 'game_v391.res'
OUTPUT = HERE / 'game_v392.res'
BASE_SHA = 'a845bf989d309b478a982597c54fef4f9e338112a0adf1d2d4275d79116a4e25'
OLD, NEW = b'1.391', b'1.392'
AFFIX = '__gm_affix_v392'
ELEMENT = '__gm_element_v392'
POISON = '__gm_poison_v392'
ATTACK = '__gm_all_attack_v392'
STRONG = '__gm_all_strong_v392'
TIER = '__gm_affix_tier_v392'


def edit_source(source, old, new):
    old, new = old.encode('gbk'), new.encode('gbk')
    assert source.count(old) == 1, old[:100]
    return source.replace(old, new)


def lua_file(name):
    return (HERE / name).read_text(encoding='utf-8-sig').encode('gbk')


class Hooks:
    """Pin insertion points and preserve native control flow on the other story."""

    def __init__(self, proto, extra=12):
        self.proto = proto
        self.scratch = max(proto.frame, max((word >> 8 & 255 for word in proto.bc), default=0) + 1)
        # Some native constructors reserve CALL arguments above their header
        # frame size. Scratch slots must also clear those outgoing arguments.
        self.scratch = max(self.scratch, proto.frame + 4)
        proto.frame = self.scratch + extra
        self.edits = {}
        self.branches = []

    def call(self, pc, key, action, args, *, results=1, fallback=True):
        p, r = self.proto, self.scratch
        code = [ad('GGET', r, gcid(p, key)), ad('ISF', 0, r), 0,
                ad('KSTR', r + 1, gcid(p, action))]
        for i, arg in enumerate(args, r + 2):
            if isinstance(arg, str):
                code.append(ad('KSTR', i, gcid(p, arg)))
            elif arg is None:
                code.append(ad('KPRI', i, 0))
            else:
                code.append(ad('MOV', i, arg))
        code.append(abc('CALL', r, 1 + results, 2 + len(args)))
        if fallback:
            code += [ad('ISEQP', r, 0), 0]
        return code

    def add(self, pc, code, *, normal=True, jumps=(), no_result_fallback=True):
        fallback = len(code)
        self.edits[pc] = code + ([self.proto.bc[pc]] if normal else [])
        self.branches.append((pc, 2, (pc, fallback), self.scratch))
        for j, target, live in jumps:
            self.branches.append((pc, j, target, live))
        if no_result_fallback:
            self.branches.append((pc, fallback - 2 if not jumps else -1, (pc, fallback), self.scratch))

    def finish(self):
        return splice(self.proto, self.edits, self.branches)


def simple_call(hooks, pc, key, action, args, result=None, jump_to=None):
    """Fall through unchanged when the scoped runtime does not handle the action."""
    r = hooks.scratch
    code = hooks.call(pc, key, action, args, fallback=result is not None or jump_to is not None)
    missing = len(code) - 1
    if result is not None:
        code.append(ad('MOV', result, r))
    jumps = []
    if result is not None or jump_to is not None:
        jumps.append((missing, (pc, len(code) + (1 if jump_to is not None else 0)), r))
    if jump_to is not None:
        jumps.append((len(code), jump_to, r))
        code.append(0)
    hooks.add(pc, code, jumps=jumps, no_result_fallback=False)


def export_callbacks(system):
    p = system.protos[421]
    assert p.bc[583] == ad('GGET', 11, gcid(p, 'pairs'))
    code = []
    for name in (AFFIX, ELEMENT, POISON):
        key = gcid(p, name)
        assert key < 256
        code += [abc('TGETS', 13, 11, key), abc('TSETS', 13, 12, key)]
    system.protos[421] = splice(p, {583: code + [p.bc[583]]})


def patch_affixes(database):
    p = database.protos[196]
    assert p.nbc == 1216
    h = Hooks(p)
    r = h.scratch
    simple_call(h, 92, AFFIX, 'base', (0,))
    simple_call(h, 1194, AFFIX, 'prepare', (0, 5, 2, 1), jump_to=1201)

    count = h.call(732, AFFIX, 'count', (5,))
    # Zero is the Laishi mount/talisman result. Keep the native base roll and
    # bypass the affix loop, title colouring, and price increase.
    missing = len(count) - 1
    count += [ad('ISEQN', r, 1), 0, ad('MOV', 9, r), 0]
    h.add(732, count, jumps=((missing, (732, len(count)), r),
                             (len(count)-3, 926, r), (len(count)-1, 733, r)),
          no_result_fallback=False)

    pick = h.call(1203, AFFIX, 'pick', (5, None))
    # The native inclusive integer RNG is passed as a function, not recreated.
    pick[5:6] = [ad('GGET', r+3, gcid(p, 'Gly独')),
                 abc('TGETS', r+3, r+3, gcid(p, '取随机数'))]
    missing = len(pick) - 1
    pick += [ad('KSHORT', r+1, -1), ad('ISEQV', r, r+1), 0, ad('MOV', 7, r), 0]
    h.add(1203, pick, jumps=((missing, (1203, len(pick)), r),
                             (len(pick)-3, 849, r), (len(pick)-1, 776, r)),
          no_result_fallback=False)

    # Resolve the new all-attack coefficient using the old single-fire key.
    # Both strongest and speed affixes bypass the ordinary coefficient.
    h.edits[786] = [ad('ISNES', 6, gcid(p, ATTACK)), 0,
                    ad('KSTR', r, gcid(p, '攻火元素')), abc('TGETV', 7, 12, r),
                    0, p.bc[786]]
    h.branches += [(786, 1, (786, 5), r), (786, 4, 787, r)]
    h.edits[1133] = [ad('ISEQS', 6, gcid(p, STRONG)), 0,
                     ad('ISEQS', 6, gcid(p, '移动速度')), 0, p.bc[1135]]
    h.branches += [(1133, 1, 845, r), (1133, 3, 1100, r), (1133, 4, 1098, r)]
    simple_call(h, 845, AFFIX, 'store', (0, 6, 7), jump_to=848)
    # Keep the legacy tier while rolling numbers, then store the actual number
    # and route the existing colour and price calculation through its old tier.
    done = h.call(850, AFFIX, 'done', (5,))
    missing = len(done)-1
    done += [abc('TSETS', r, 8, gcid(p, '条数')),
             ad('ISEQN', r, 1), 0,
             ad('KSHORT', r+1, 2), ad('ISGE', r, r+1), 0,
             ad('KSHORT', 2, 3), 0, abc('ADDVN', 2, r, 2), 0]
    h.add(850, done, jumps=((missing, (850,len(done)), r), (missing+3,926,r),
                            (missing+6,(850,missing+9),r), (missing+8,851,r),
                            (missing+10,851,r)), no_result_fallback=False)
    database.protos[196] = h.finish()



def control_jump(hooks, pc, name, mode, args, target, assignments=(), results=1):
    r = hooks.scratch
    code = hooks.call(pc, name, mode, args, results=results)
    missing = len(code) - 1
    code += list(assignments) + [0]
    hooks.add(pc, code, jumps=((missing, (pc, len(code)), r), (len(code)-1, target, r)),
              no_result_fallback=False)


def patch_combat(database, system):
    for index, side, select, talisman, context, advance, settle, old_poison, after_poison, result in (
        (282, 'hero', 182, 201, 248, 264, 504, 510, 557, 637),
        (18046, 'merc', 245, 266, 387, 390, 692, 698, 753, 1092),
    ):
        p = database.protos[index]
        h = Hooks(p)
        r = h.scratch
        control_jump(h, select, ELEMENT, 'select', (side,6), talisman,
                     (ad('MOV', 20, r+1),), results=2)
        if side == 'merc':
            simple_call(h, 352, ELEMENT, 'value', (side, None, 20), 18, 353)
            simple_call(h, 390, ELEMENT, 'unstamped', (20, 3, 6), 20)
        args = (side, 20, 3, 6, 18) if side == 'merc' else (side, 20, 3, 6)
        control_jump(h, context, ELEMENT, 'out', args, advance,
                     (ad('MOV', 20, r), ad('KSHORT', 18, 0)))
        simple_call(h, settle, ELEMENT, 'calculate', (20, 14, 19, None, 17), 14, settle+1)
        simple_call(h, old_poison, ELEMENT, 'active', (), jump_to=after_poison)
        assert OPS[p.bc[result]&255]=='TSETB'
        simple_call(h, result, ELEMENT, 'round', (14,), 14)
        database.protos[index] = h.finish()

    p = system.protos[219]
    assert p.bc[606] == ad('RET1', 2, 2)
    h = Hooks(p)
    r = h.scratch
    obj = r-1
    code = h.call(606, ELEMENT, 'effective', (obj, 2), results=0, fallback=False)
    code[4:4] = [ad('UGET', obj, 0), abc('TGETS', obj, obj, gcid(p, '对象'))]
    h.add(606, code, no_result_fallback=False)
    system.protos[219] = h.finish()

    callbacks = [p for p in database.protos if p.nbc==647
                 and '主角攻幻元素'.encode('gbk') in p.kgc and b'__gm_stat_v162' in p.kgc]
    assert len(callbacks) == 247, len(callbacks)
    for p in callbacks:
        assert OPS[p.bc[513]&255]=='SUBVV' and OPS[p.bc[480]&255]=='ADDVV'
        h = Hooks(p)
        r = h.scratch
        code = h.call(416, ELEMENT, 'in', (0, 4, 3))
        missing = len(code)-1
        code += [ad('MOV', 9, r), 0]
        h.add(416, code, jumps=((missing, (416,len(code)),r), (len(code)-1,467,r)),
              no_result_fallback=False)
        simple_call(h, 480, ELEMENT, 'base_only', (9, 21), 6, 481)
        simple_call(h, 513, ELEMENT, 'calculate', (9, 6, 15, None, 5), 6, 514)
        database.protos[p.idx] = h.finish()

    # The old upper bound jumps to twice the fixed success threshold when
    # elements bring it below that threshold. Retain a single failure result.
    p = database.protos[4788]
    h = Hooks(p)
    code = h.call(969, ELEMENT, 'active', ())
    r = h.scratch
    missing = len(code)-1
    first = len(code)
    code += [p.bc[969], abc('ADDVN', 8, 9, 0), 0]
    h.add(969, code, jumps=((missing,(969,len(code)),r),(first+2,971,r)),no_result_fallback=False)
    database.protos[4788] = h.finish()

    # 施毒大法 has a separate, still single-element, copy of these branches.
    p = database.protos[4714]
    h = Hooks(p)
    r = h.scratch
    for pc,dest,last in ((112,21,117),(129,21,134),(139,21,144),
                         (164,14,169),(181,14,186),(191,14,196)):
        assert p.gc((p.bc[pc+1]>>16)&255) == 'floor'.encode('gbk')
        code = h.call(pc,ELEMENT,'sum',('hero',))
        missing=len(code)-1
        # The caller adds R21/R14 to the corresponding base effect.
        added = [ad('MOV',dest,r)]
        if pc in (112,164):
            added = [ad('GGET',r+1,gcid(p,'math')),
                     abc('TGETS',r+1,r+1,gcid(p,'ceil')),
                     abc('MULVN',r+2,r,4),ad('KSHORT',r+3,5),
                     abc('DIVVV',r+2,r+2,r+3),abc('CALL',r+1,2,2),ad('MOV',dest,r+1)]
        code += added+[0]
        h.add(pc,code,jumps=((missing,(pc,len(code)),r),(len(code)-1,last+1,r)),no_result_fallback=False)
    database.protos[4714]=h.finish()



def patch_status_and_shots(events, hero):
    p=events.protos[94]
    assert p.bc[15]&255==OPS.index('TGETS') and p.bc[71]==ad('KPRI',7,2)
    h=Hooks(p)
    r=h.scratch
    check=h.call(15,POISON,'allow',(0,1,3),fallback=False)
    check += [ad('ISNEP',r,1),0,ad('KPRI',r,1),ad('RET1',r,2)]
    h.add(15,check,jumps=((len(check)-3,(15,len(check)),r),),no_result_fallback=False)
    simple_call(h,71,POISON,'record',(0,1,3,6))
    events.protos[94]=h.finish()

    p=hero.protos[94]
    h=Hooks(p)
    r=h.scratch
    code=h.call(0,POISON,'blood',(1,'hero'),fallback=False)
    code += [ad('ISF',0,r),0,ad('RET0',0,1)]
    h.add(0,code,jumps=((len(code)-2,(0,len(code)),r),),no_result_fallback=False)
    hero.protos[94]=h.finish()
    for module,index,pc,args in ((hero,54,8,(7,'hero')),(events,53,423,(8,2))):
        p=module.protos[index]
        h=Hooks(p)
        if index==54:
            # The replaced instruction already jumps to the native continuation.
            code=h.call(pc,ELEMENT,'capture',args,fallback=False)
            code += [0]
            native_to=pc+1+(p.bc[pc]>>16)-32768
            h.edits[pc]=code
            h.branches += [(pc,2,native_to,8),(pc,len(code)-1,native_to,8)]
        else:
            simple_call(h,pc,ELEMENT,'capture',args)
        module.protos[index]=h.finish()

    for module,index,calls in ((hero,51,((66,69,True),(68,69,False))),
                               (events,50,((74,75,False),))):
        p=module.protos[index]
        h=Hooks(p,extra=15)
        r=h.scratch
        for pc,target,token in calls:
            assert OPS[p.bc[pc]&255]=='CALL'
            instance=r-1
            args=(instance,5,6,7,8,9,10,11,12) if token else (instance,5,6,7,8,9,10)
            code=h.call(pc,ELEMENT,'hit',args,fallback=False)
            code[4:4]=[ad('UGET',instance,0)]
            code += [ad('MOV',5,r),0]
            h.add(pc,code,jumps=((len(code)-1,target,6),),no_result_fallback=False)
        module.protos[index]=h.finish()


def edit_core(core):
    core = edit_source(core, "local GAME_PATCH_VER='1.391'", "local GAME_PATCH_VER='1.392'")
    return edit_source(core, "    orb_exp=ex['聚灵经验'],\n",
                       "    orb_exp=ex['聚灵经验'],\n"
                       f"    all_attack=ex['{ATTACK}'],\n"
                       f"    all_strong=ex['{STRONG}'],\n"
                       f"    affix_tier=ex['{TIER}'],\n")


def edit_runtime(source):
    source = edit_source(source, '出售白装、1～4 词条装备', '出售白装、1～3 词条装备')
    source = edit_source(source, "if affixes and affixes>=5 then return false,'5条及以上词条装备保留' end",
                        "if affixes and affixes>=(is_laishi() and 4 or 5) then return false,'高词条装备保留' end")
    marker = b' local function apply_mir3_layout_v311('
    assert source.count(marker) == 1
    scope = b'''do
 local callbacks={'__gm_affix_v392','__gm_element_v392','__gm_poison_v392'}
 for _,key in ipairs(callbacks) do
  if type(S.script_setting)=='table' then S.script_setting[key]=S[key] end
  if type(S.pl_setting)=='table' then S.pl_setting[key]=S[key] end
 end
end
'''
    helpers = [lua_file(name) for name in ('affixes_v392.lua','combat_elements_v392.lua','bloodflower_v392.lua')]
    source = source.replace(marker, b'\n'.join([*helpers, scope, marker]))
    source = edit_source(source, '   local title_col=nil\n   if tier==7 then',
                         f'   local title_col=nil\n   if tier and tier>0 and extra.{TIER}==1 then\n'
                         '    tier=math.min(7,math.max(3,tier+1))\n   end\n   if tier==7 then')
    source = edit_source(source, "    local v=tonumber(src[e[1]])\n",
                         "    local v=type(src.属性)=='table' and tonumber(src.属性[e[1]]) or tonumber(src[e[1]])\n")
    source = edit_source(source, "   local atk_block=''\n", "   local atk_block=''\n"
                         f"   local all_attack=identified and tonumber(extra.{ATTACK}) or 0\n"
                         "   if all_attack and all_attack>0 then\n"
                         "    atk_block='#md#c(-8323328)攻击元素：全属性+'..all_attack..'\\n'\n"
                         "   end\n")
    source = edit_source(source, "   local strong_buf=''\n   local strong_cnt=0\n",
                         f"   local all_strong=type(extra)=='table' and tonumber(extra.{STRONG}) or 0\n"
                         "   local strong_buf=all_strong and all_strong>0 and ('#c(-8323328)强元素：全属性x'..all_strong..'#W') or ''\n"
                         "   local strong_cnt=0\n")
    source = edit_source(source, '     if first_strong_pos==nil then\n      first_strong_pos=#s_lines+1\n      strong_buf=ln',
                         "     if first_strong_pos==nil then\n      first_strong_pos=#s_lines+1\n      strong_buf=strong_buf~='' and (strong_buf..'\\n'..ln) or ln")

    source = edit_source(source, '   if first_strong_pos then\n    local pos=',
                         "   if first_strong_pos or strong_buf~='' then\n    first_strong_pos=first_strong_pos or 1\n    local pos=")
    source = edit_source(source, " local function recalc_single_set_v319(is_merc,skip_slot,ev_type)\n",
                         " local function recalc_single_set_v319(is_merc,skip_slot,ev_type)\n"
                         "  local actor_side=is_merc and 'merc' or 'hero'\n"
                         "  S.__gm_enchant_strength_v392[actor_side]=0\n")
    source = edit_source(source, '   local src_stats=unproxy(rcfg[1])\n',
                         "   local convert=is_laishi() and S.__gm_resist_enchant_v392[sname]\n"
                         "   if convert then\n"
                         "    local counts=S.__gm_enchant_strength_v392\n"
                         "    counts[actor_side]=math.min(3,counts[actor_side]+1)\n"
                         "   end\n"
                         '   local src_stats=unproxy(rcfg[1])\n')
    source = edit_source(source, '    for k,v in pairs(src_stats) do\n     stats[k]=(stats[k] or 0)+v\n',
                         '    for k,v in pairs(src_stats) do\n'
                         '     if not convert or not S.__gm_defense_key_v392[k] then stats[k]=(stats[k] or 0)+v end\n')
    source = edit_source(source, "     out[#out+1]='#f(宋_9_炭灰,#c(-7350017)附魔属性#W)'\n",
                         "     out[#out+1]='#f(宋_9_炭灰,#c(-7350017)附魔属性#W)'\n"
                         "     if is_laishi() and sname and S.__gm_resist_enchant_v392[sname] then\n"
                         "      out[#out+1]=(force_inactive and '#H' or '#c(-8323328)')..'强元素：全属性x1#W'\n"
                         "     end\n")
    source = edit_source(source, '      if formatted then\n       if force_inactive or inactive then\n',
                         '      if formatted and is_laishi() and sname and S.__gm_resist_enchant_v392[sname]\n'
                         "         and string.find(formatted,'强元素:',1,true)==1 then\n"
                         '       -- Replaced by the single all-element affix line above.\n'
                         '      elseif formatted then\n       if force_inactive or inactive then\n')
    source = edit_source(source, "   local strong_pfx='强元素:'\n",
                         "   if is_laishi() and item.名称=='血花落照' and not string.find(text,'双倍红绿毒',1,true) then\n"
                         "    text=text..'\\n#c(-8323328)血花落照：学会施毒术后，符合条件的命中施加双倍红绿毒。#W'\n"
                         "   end\n   local strong_pfx='强元素:'\n")
    source = edit_source(source,
                         "  if string.find(text,'#md',1,true) or string.find(text,'#rt',1,true) or string.find(text,'(MAX)',1,true) then\n"
                         "   local tmpl=lookup_item_template_v311(item)\n",
                         "  local ext=item.附加\n"
                         "  local show_new=is_laishi() and item.分类=='装备' and (\n"
                         "   (item.名称=='血花落照' and not string.find(text,'双倍红绿毒',1,true)) or\n"
                         f"   (type(ext)=='table' and ((ext.{ATTACK} and not string.find(text,'攻击元素：全属性',1,true)) or\n"
                         f"    (ext.{STRONG} and not string.find(text,'强元素：全属性',1,true)))))\n"
                         "  if show_new or string.find(text,'#md',1,true) or string.find(text,'#rt',1,true) or string.find(text,'(MAX)',1,true) then\n"
                         "   local tmpl=lookup_item_template_v311(item)\n")
    source = edit_source(source, 'local function format_set_blueprint_tooltip_v314(text)',
                         'local function format_set_blueprint_tooltip_v314(text,sname)')
    source = edit_source(source, '    text=format_set_blueprint_tooltip_v314(text)',
                         '    text=format_set_blueprint_tooltip_v314(text,ex.套装属性)')
    source = edit_source(source, "  res=replace_plain_v311(res,'#c(-45824)拖到装备使用'",
                         "  if is_laishi() and sname and S.__gm_resist_enchant_v392[sname] then\n"
                         "   local kept,strong={},false\n"
                         "   for _,line in ipairs(out) do\n"
                         "    if string.sub(strip_tags_v311(line),1,#'强元素:')=='强元素:' then\n"
                         "     if not strong then kept[#kept+1]='#c(-8323328)强元素：全属性x1#W'; strong=true end\n"
                         "    else kept[#kept+1]=line end\n"
                         "   end\n"
                         "   res=table.concat(kept,'\\n')\n"
                         "  end\n"
                         "  res=replace_plain_v311(res,'#c(-45824)拖到装备使用'")
    return source.replace(OLD, NEW)


def build(base_path=BASE, output=OUTPUT):
    base = base_path.read_bytes()
    if sha256(base).hexdigest() != BASE_SHA:
        raise ValueError('Expected the v1.391 game.res')
    outer, modules = decode(base, (12, 14, 22, 26))
    database, system = (modules[i] for i in (12, 14))
    original = outer.protos[0].gc(12)
    patch_affixes(database)
    patch_combat(database, system)
    patch_status_and_shots(modules[22],modules[26])
    export_callbacks(system)
    bump_versions(database, system, OLD, NEW)
    packet = module_packet(database)
    set_string(outer.protos[0], 12, packet)
    from_end = update_database_tag(system, outer, base, original, packet, old_version=OLD,
                                   edit_runtime=edit_runtime, edit_core=edit_core)
    set_string(outer.protos[0], 14, module_packet(system).hex().upper().encode('ascii'))
    for mid in (22,26):
        set_string(outer.protos[0],mid,module_packet(modules[mid]).hex().upper().encode('ascii'))
    body = outer.rebuild()
    offset = len(body) + len(base[-10:]) - from_end
    assert body[offset:offset + len(packet)] == packet
    resource = rc4(body, ARCHIVE_CIPHER) + base[-10:]
    output.write_bytes(resource)
    print(output, len(resource), sha256(resource).hexdigest())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', type=Path, default=BASE)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    args = parser.parse_args()
    build(args.base, args.out)
