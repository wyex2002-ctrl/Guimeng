"""Log inputs and bonuses used by the original scripted damage calculation."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v139 import abc, ad, gcid
from patch_v392 import Hooks, edit_source
from patch_v397_test import build
from patch_v473 import finish_hook
from patch_v474 import observe
from patch_v479 import HERE, OUTPUT as BASE


BASE_SHA = 'dcb4e64a37140339238cc41e8e2be6e07e23c1e77c5a4a7914b792ce3d3213a8'
OLD, NEW = b'1.479', b'1.480'
OUTPUT = HERE / 'game_v480.res'


def patch_luck(module):
    p = module.protos[390]
    assert p.bc[36] == abc('CALL', 10, 2, 5)
    assert p.bc[48] == abc('CALL', 11, 0, 3)
    assert p.bc[49] == ad('RETM', 10, 1)
    assert p.bc[52] == ad('RET', 10, 3)
    hook = Hooks(p)
    # Keep the same draws and the first two return values. Also return the raw
    # attack draw and the outcome of the existing luck branch.
    hook.edits[48] = [abc('CALL', 11, 2, 3)]
    for pc, lucky in ((49, 2), (52, 1)):
        hook.edits[pc] = [ad('MOV', 12, 7), ad('KPRI', 13, lucky), ad('RET', 10, 5)]
    finish_hook(module, hook)


def patch_damage(module):
    for index, side, panel, pair, base, scale, bonus, percent in (
        (282, 'hero', 309, 343, 22, 390, 441, 22),
        (18046, 'merc', 184, 496, 21, 595, 635, 21),
    ):
        p = module.protos[index]
        assert p.bc[pair] == abc('CALL', base, 3, 8)
        assert p.bc[scale] == abc('MULVV', 22, 15, 10)
        assert p.bc[bonus] == abc('ADDVV', 14, 14, percent)
        if side == 'hero':
            assert p.bc[panel] == ad('GGET', 22, gcid(p, '物品格子15'))
        else:
            assert p.bc[panel] == ad('KSHORT', 10, 1)
        hook = Hooks(p, extra=16)
        observe(hook, panel, 'attack_panel', side, 0, 6, 8, 9)
        observe(hook, pair, 'attack_range', side, 0, base + 1, base + 2)
        hook.edits[pair][-1] = abc('CALL', base, 5, 8)
        observe(hook, pair + 1, 'attack_draw', side, 0, base, base + 1, base + 2, base + 3)
        observe(hook, scale, 'attack_scale', side, 0, 10, 2)
        observe(hook, bonus, 'attack_bonus', side, 0, percent)
        finish_hook(module, hook)


def edit_runtime(source):
    source = edit_source(source, "  if action=='native_base' then hit.base,hit.skill_scale=a,b\n",
        """  if action=='attack_panel' then
   local kind=source=='hero' and read(a,'伤害方式')
   hit.attack_kind=(kind=='自然' or kind=='灵魂') and kind or '破坏'
   hit.panel_min,hit.panel_max=b,c
  elseif action=='attack_range' then
   hit.range_min,hit.range_max=a,b
  elseif action=='attack_draw' then
   hit.attack_used,hit.attack_flat,hit.attack_draw=a,b,c
   if d~=nil then hit.attack_lucky=d and '触发' or '未触发' end
  elseif action=='attack_scale' then
   hit.attack_scale,hit.attack_hit_scale=a,b
  elseif action=='attack_bonus' then
   hit.attack_percent_bonus=a
  elseif action=='native_base' then hit.base,hit.skill_scale=a,b
""")
    source = edit_source(source, "  local outcome=amount==-1 and '未命中' or (crit and '暴击' or '普通')\n",
        """  local attack_base,attack_bonus
  if hit.roll and hit.attack_used and hit.attack_scale and hit.attack_hit_scale then
   attack_base=hit.attack_used*hit.attack_scale*hit.attack_hit_scale
   attack_bonus=hit.roll-attack_base
  end
  local outcome=amount==-1 and '未命中' or (crit and '暴击' or '普通')
""")
    source = edit_source(source, "          '防御前',hit.roll,'防御类型',hit.defense_kind,",
        """          '攻击属性',hit.attack_kind,
          '面板下限',hit.panel_min,'面板上限',hit.panel_max,
          '抽值下限',hit.range_min,'抽值上限',hit.range_max,
          '本次抽值',hit.attack_draw,'幸运',hit.attack_lucky,'实际采用值',hit.attack_used,
          '技能倍率',hit.attack_scale,'命中伤害系数',hit.attack_hit_scale,
          '倍率后基值',attack_base,'技能固定伤害',hit.attack_flat,
          '百分增伤量',hit.attack_percent_bonus,'额外增伤合计',attack_bonus,
          '防御前',hit.roll,'防御类型',hit.defense_kind,""")
    for marker in ('[boot] v=1.479', '[save_ready] v=1.479', "' v=1.479 mode='",
                   '-- Guimeng v1.479 runtime helper', '[归梦战斗日志] v1.479'):
        source = edit_source(source, marker, marker.replace('1.479', '1.480'))
    return source


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build(parser.parse_args().out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW,
          edit=edit_runtime, edit_database=patch_damage, edit_system=patch_luck)
