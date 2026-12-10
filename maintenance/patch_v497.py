"""Use one elemental reinforcement contribution with an elementless hero weapon."""

from argparse import ArgumentParser
from pathlib import Path

from ljdis import OPS
from patch_v139 import abc, ad
from patch_v289 import splice
from patch_v392 import ELEMENT, Hooks, edit_source, simple_call
from patch_v397_test import build
from patch_v404_test import SUMMONERS
from patch_v496 import HERE, OUTPUT as BASE
from register_gaps_v406 import Flow, captures, repair


BASE_SHA = 'da63d7087a704b2bdae812725798e14cc999801b98206c18616ea19a37f9f1a1'
OUTPUT = HERE / 'game_v497.res'


def finish(proto, captured):
    updated, _, jumps, gaps = repair(proto, captured)
    assert not jumps and not gaps and not list(Flow(updated, captured).gaps(
        Flow(updated, captured).missing(recorder=False))), proto.idx
    return updated


def public_element_reads(proto):
    element_keys = [f'攻{element}元素'.encode('gbk') for element in '火冰雷风神暗幻']
    for pc in range(proto.nbc - 15):
        first, second = proto.bc[pc:pc + 2]
        if OPS[first & 255] != 'GGET' or proto.gc(first >> 16) != 'FXru胃啪'.encode('gbk'):
            continue
        if OPS[second & 255] != 'TGETS' or proto.gc(second >> 16 & 255) != '属性'.encode('gbk'):
            continue
        reads = [proto.bc[pc + offset] for offset in (2, 3, 5, 7, 9, 11, 13)]
        if all(OPS[word & 255] == 'TGETS' for word in reads) and [
            proto.gc(word >> 16 & 255) for word in reads
        ] == element_keys:
            yield pc, reads[0] >> 8 & 255


def edit_database(database):
    captured = captures(database)
    hero = database.protos[282]
    # The native attack name distinguishes the basic attack from elementless skills.
    assert hero.bc[203:205] == [ad('KNIL', 21, 49), abc('CALL', 50, 3, 4)]
    assert hero.bc[283:285] == [ad('KNIL', 22, 49), abc('CALL', 50, 2, 6)]
    database.protos[282] = finish(splice(hero, {
        203: [ad('MOV', 54, 1), hero.bc[203]],
        204: [abc('CALL', 50, 3, 5)],
        283: [ad('KPRI', 56, 0), ad('MOV', 57, 1), hero.bc[283]],
        284: [abc('CALL', 50, 2, 8)],
    }), captured[282])

    for index in SUMMONERS:
        proto = database.protos[index]
        reads = list(public_element_reads(proto))
        # 4605 also contains six poison reads before the five support reads.
        assert len(reads) == (11 if index == 4605 else 5), index
        support = reads[-5:]
        assert [result for _, result in support] == [12, 12, 8, 9, 9], index
        assert [OPS[proto.bc[pc + 15] & 255] for pc, _ in support] == [
            'KSHORT', 'KSHORT', 'ADDVV', 'MULVN', 'CALL',
        ], index
        hook = Hooks(proto)
        for pc, result in support:
            simple_call(hook, pc, ELEMENT, 'support_sum', (), result, pc + 15)
        database.protos[index] = finish(hook.finish(), captured[index])


def edit_runtime(source):
    source = edit_source(source,
        '  return {values=values,selected=armed and selected or nil,strong=strong,blood=blood},weapon,attack\n',
        """  local elementless=side=='hero' and weapon~=nil and not armed
  local fallback
  if elementless then
   local best=0
   for _,key in ipairs(elements) do
    if values[key]>best then fallback,best=key,values[key] end
   end
  end
  return {values=values,selected=armed and selected or nil,strong=strong,blood=blood,
          fallback=fallback,elementless_bonus=elementless and attack or 0},weapon,attack
""")
    source = edit_source(source, ' local function sum(side,attributes)\n  local now=current(side,attributes)\n'
                         '  local value=0\n',
                         ' local function sum(side,attributes,for_support)\n  local now=current(side,attributes)\n'
                         '  local value=for_support and now.elementless_bonus or 0\n')
    source = edit_source(source, "  if action=='sum' then return sum(a,b) end\n",
                         "  if action=='sum' then return sum(a,b) end\n"
                         "  if action=='support_sum' then return sum('hero',nil,true) end\n")
    source = edit_source(source, "a.__gm_summon_elements_v404=math.min(2147483647,sum('hero'))",
                         "a.__gm_summon_elements_v404=math.min(2147483647,sum('hero',nil,true))")
    source = edit_source(source, "   return true,(type(b)=='table' and b.元素) or shot.selected\n  end\n"
                         "  if action=='out' then return element_context(a,b,c,d and d.伤害方式,e) end\n",
        """   local fixed=type(b)=='table' and b.元素
   return true,fixed or shot.selected or (c=='普通攻击' and shot.fallback or nil)
  end
  if action=='out' then
   local name=...
   local fixed=type(d)=='table' and d.元素==b
   if a=='hero' and resistance[b] and e==nil and periodic_skill_depth==0 and (fixed or name=='普通攻击') then
    local shot=activated and activated.side==a and activated or current(a)
    if fixed or b==shot.fallback then e=shot.values[b]+shot.elementless_bonus end
   end
   return element_context(a,b,c,d and d.伤害方式,e)
  end
""")
    for marker in ('[boot] v=1.496', '[save_ready] v=1.496', "' v=1.496 mode='",
                   '-- Guimeng v1.496 runtime helper', '[归梦战斗日志] v1.496'):
        source = edit_source(source, marker, marker.replace('1.496', '1.497'))
    return source


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build(parser.parse_args().out, base_path=BASE, base_sha=BASE_SHA, old=b'1.496', new=b'1.497',
          edit=edit_runtime, edit_database=edit_database)
