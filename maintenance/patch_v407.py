"""Rename attack-element enhancement and count empty slots in the warehouse."""

from argparse import ArgumentParser
from pathlib import Path

from bytecode_relocate import replace_instructions
from ljtool import Proto
from patch_v139 import abc, ad, jump, rebuild_proto
from patch_v201 import set_string
from patch_v392 import HERE, edit_source
from patch_v397_test import build
from patch_v406 import OUTPUT as BASE


BASE_SHA = '0327862c911abc39d3d5b353759eaed2f2af64d12bd42268db70ff0d0a73cd8d'
OUTPUT = HERE / 'game_v407.res'
OLD, NEW = b'1.406', b'1.407'
WAREHOUSE = 197
LABEL = '攻击元素强化:'
OLD_LABELS = ('攻击元素:全属性', '攻击元素：全属性')


def edit_runtime(source):
    source = edit_source(source,
        "   if bonus<=0 then return tip end\n"
        "   if item_attr(weapon,b)<=0 then\n"
        "    return tip..'\\n#c(-5592406)攻击元素:  武器无对应元素，未生效'\n"
        "   end\n"
        "   return tip..'\\n#c(-8323328)攻击元素:全属性+'..bonus\n",
        "   if bonus<=0 or item_attr(weapon,b)<=0 then return tip end\n"
        f"   return tip..'\\n#c(-8323328){LABEL}+'..bonus\n")
    source = edit_source(source, '#md#c(-8323328)攻击元素:全属性+', '#md#c(-8323328)' + LABEL + '+')
    source = edit_source(source, "   local atk_pfx='攻击元素:'\n",
                         "   local atk_pfx='攻击元素:'\n"
                         f"   local boost_pfx='{LABEL}'\n")
    attack_line = b'     if string.sub(clean,1,#atk_pfx)==atk_pfx then\n'
    assert source.count(attack_line) == 2
    source = source.replace(attack_line,
        b'     if string.sub(clean,1,#atk_pfx)==atk_pfx or string.sub(clean,1,#boost_pfx)==boost_pfx then\n')
    source = edit_source(source,
        "  if string.find(text,'攻击元素：全属性',1,true) then\n"
        "   text=replace_plain_v311(text,'攻击元素：全属性','攻击元素:全属性')\n"
        "  end\n",
        ''.join(f"  text=replace_plain_v311(text,'{old}+','{LABEL}+')\n" for old in OLD_LABELS))
    source = edit_source(source, "not string.find(text,'攻击元素:全属性',1,true)",
                         f"not string.find(text,'{LABEL}',1,true)")
    return edit_source(source, '-- Guimeng v1.406 runtime helper', '-- Guimeng v1.407 runtime helper')


def edit_database(database):
    p = database.protos[WAREHOUSE]
    assert p.bc[7:10] == [ad('KSHORT', 4, 127), ad('KSHORT', 5, 226), ad('KSHORT', 6, 1)]
    assert p.bc[29] == abc('SUBVV', 6, 1, 0)
    # Capacity is R1. Stop at the last unlocked warehouse slot or at 226,
    # whichever comes first. A missing control is not a usable empty slot.
    edits = {
        8: [ad('KSHORT', 5, 126), abc('ADDVV', 5, 5, 1), ad('KSHORT', 6, 226),
            ad('ISLE', 5, 6), jump(4, 6, 7), ad('MOV', 5, 6),
            ad('KSHORT', 6, 126), abc('SUBVV', 1, 5, 6)],
        16: [ad('ISEQP', 2, 0), 0, p.bc[16]],
        29: [ad('MOV', 6, 0)],
    }
    raw, at = replace_instructions(p, edits)
    q = Proto(raw, p.idx)
    q.bc[at[16] + 1] = jump(at[16] + 1, at[26], 8)
    database.protos[p.idx] = Proto(rebuild_proto(q), p.idx)
    root = database.protos[22232]
    old_label = '仓库空位:0/20'.encode('gbk')
    slot, = (i for i, text in enumerate(reversed(root.kgc)) if text == old_label)
    set_string(root, slot, '仓库空位:20/20'.encode('gbk'))


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build(parser.parse_args().out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW,
          edit=edit_runtime, edit_database=edit_database)
