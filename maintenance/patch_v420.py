"""Settle Laishi ground sales and backpack sales before removing items."""

from argparse import ArgumentParser
from pathlib import Path

from patch_v201 import set_string
from patch_v392 import HERE, edit_source
from patch_v397_test import build
from patch_v419 import OUTPUT as BASE


BASE_SHA = 'ef4ad5eae875540b38f05fc1d1dea7c5bfefcac8b88c7f1ac59553d775a83d6c'
OLD, NEW = b'1.419', b'1.420'
OUTPUT = HERE / 'game_v420.res'


def edit_system(system):
    p = system.protos[428]
    fallback = edit_source(p.gc(222), 'local saleCount, saleGold = 0, 0\n',
        """local laishi=ARG_U and ARG_U['版本选择']=='来世续缘'
local radius=laishi and 11 or 5
local saleCount, saleGold = 0, 0
""")
    fallback = edit_source(fallback, 'for dy=-5,5 do for dx=-5,5 do',
                          'for dy=-radius,radius do for dx=-radius,radius do')
    fallback = edit_source(fallback, 'local sale_ok=safe_sell(it)', 'local sale_ok=not laishi and safe_sell(it)')
    set_string(p, 222, fallback)

    manual = edit_source(p.gc(230), "it['子类']=='饰品' or (type(name)=='string' and name:find('印记',1,true))",
        "it['子类']=='饰品' or name=='血花落照' or (type(name)=='string' and name:find('印记',1,true))")
    manual = edit_source(manual, " local function sell()\n",
        """ local laishi=U['版本选择']=='来世续缘'
 local function sell()
""")
    manual = edit_source(manual,
        """    local ok=pcall(box['重置道具'],nil)
    if ok and model['道具']==nil then
     pay(value,nil,'__gm_alt_sale_v283')
     amount=amount+value
""",
        """    local settled
    if laishi then
     local settle=_G['__gm_settle_sale_v420']
     if type(settle)=='function' then
      settled=settle(U,pay,value,function()
       if model['道具']~=it then return false end
       pcall(box['重置道具'],nil)
       return model['道具']==nil
      end,box)
     end
    else
     local ok=pcall(box['重置道具'],nil)
     if ok and model['道具']==nil then
      pay(value,nil,'__gm_alt_sale_v283')
      settled=true
     end
    end
    if settled then
     amount=amount+value
""")
    set_string(p, 230, manual)


def edit_runtime(source):
    def replace(old, new):
        nonlocal source
        source = edit_source(source, old, new)

    replace(' local ground_sale_fields=', ' local run_range_pickup,auto_precheck_has_item\n do\n' +
        (HERE / 'sales_wallet_v420.lua').read_text(encoding='utf-8') + """
 local sale_attempts=setmetatable({},{__mode='k'})
 local function pickup_hook(o)
  local scripts=o.Hero and o.Hero.回调脚本
  return scripts and scripts.拾取
 end
 local function sale_attempt(o,control)
  local last=sale_attempts[o]
  if last and last.control==control and last.item==o.物品 and last.count==o.数量 and last.price==o.物品.价格
     and last.callback==pickup_hook(o) then return last end
 end
 local function sale_blocked(o,control,mode)
  if mode~=1 and mode~=2 then return false end
  local last=sale_attempt(o,control)
  return last and not last.allowed
 end
 local ground_sale_fields=""")
    replace(' local function run_range_pickup(ARG_U,ARG_G,is_auto,auto_mode,t)\n',
            ' run_range_pickup=function(ARG_U,ARG_G,is_auto,auto_mode,t)\n')
    replace('  local bulk_mode=(is_auto==true and auto_mode==2)\n',
        '  local laishi=is_laishi()\n  local bulk_mode=(is_auto==true and auto_mode==2)\n')
    replace('  local batch, batch_seen, batch_gold, batch_credit\n',
        '  local batch,batch_seen,batch_gold,batch_credit,batch_in_scope\n  local sale_failed=false\n')
    start = '  local function credit_money(credit,pay)\n'
    end = '  if is_auto then pickup_stats.full_runs=pickup_stats.full_runs+1\n'
    before = source[source.index(start.encode()):source.index(end.encode())].decode('gbk')
    replace(before, """  local function retry_payment(o)
   sale_failed=true
   if is_auto then
    pickup_due[o]=t+1500
    wake_pickup_at(pickup_due[o])
   end
  end
  local function credit_sales()
   if not batch_credit then return end
   local settled=false
   if laishi then
    local ok,valid=pcall(batch_in_scope)
    if ok and valid then settled=settle_sale(ARG_U,batch_credit,batch_gold) end
   elseif character==G_ROOT.FXru胃啪 then
    local before=finite(character.金币)
    if before then
     local ok=pcall(batch_credit,batch_gold,nil,'__gm_alt_sale_v283')
     settled=character.金币==before+batch_gold and (ok or batch_gold>0)
    end
   end
   for i=1,#batch do
    local row=batch[i]
    if settled then sold_item(row[1],row[2],row[3])
    elseif laishi then retry_payment(row[1]) end
    batch[i]=nil
   end
   batch_gold,batch_credit=0,nil
  end
""")
    replace('  local function safe_sell(it)\n', """  local function in_scope()
   return not hero.del__ and not hero.已经死亡 and SYS.get('hero')==hero and
    SYS.get('控制对象')==control and G_ROOT.Q_地图 and G_ROOT.Q_地图.__gm_range_state==map
  end
  batch_in_scope=function()
   if not in_scope() then return false end
   for _,row in ipairs(batch) do
    local o=row[1]
    if o.del__ or o.已经消失 or sale_attempt(o,control)~=row[4] then return false end
   end
   return true
  end
  local function safe_sell(it)
""")
    replace("""   local cb=o['Hero'] and o['Hero']['回调脚本']; cb=cb and cb['拾取']
   if not cb then return false,'缺少拾取回调' end
   if not o['格子'] then return false,'缺少地面格子' end
   if not U['窗口相关'] or type(U['窗口相关']['界面切换'])~='function' then return false,'缺少金币接口' end
   local m={};for _,k in ipairs(ground_sale_fields) do m[k]=it[k] end
   m['数量']=o['数量']; m['可叠加']=it['叠加']==1
   local a,b=SYS.run('fun',cb,{1,o['格子'].x,o['格子'].y,m})
   if a==false then return false,'拾取回调执行失败' end
   if a and b then return false,'拾取回调拒绝' end
   local pay=math.ceil(it['价格']/2)*(o['数量'] or 1)
""", """   local cb=pickup_hook(o)
   if not laishi and not cb then return false,'缺少拾取回调' end
   if not o.格子 then return false,'缺少地面格子' end
   local credit=U.窗口相关 and U.窗口相关.界面切换
   if type(credit)~='function' then
    if laishi then retry_payment(o) end
    return false,'缺少金币接口'
   end
   local pay=math.ceil(it.价格/2)*(o.数量 or 1)
   local previous=laishi and sale_attempt(o,control)
   if not previous then
    local m={};for _,k in ipairs(ground_sale_fields) do m[k]=it[k] end
    m.数量=o.数量; m.可叠加=it.叠加==1
    local row={control=control,item=it,count=o.数量,callback=cb,price=it.价格,pay=pay}
    -- Nil is legal in the native pickup callback dispatcher.
    local args={1,o.格子.x,o.格子.y,m}
    local ok,a,b
    if laishi then ok,a,b=pcall(SYS.run,'fun',cb,args)
    else ok=true; a,b=SYS.run('fun',cb,args) end
    row.allowed=ok and a~=false and (not b or (not laishi and not a))
    if laishi then sale_attempts[o]=row end
    if not row.allowed then return false,'拾取回调拒绝或执行失败' end
    previous=row
   end
   if laishi and (not previous.allowed or previous.pay~=pay or not in_scope() or
      o.del__ or o.已经消失 or sale_attempt(o,control)~=previous) then return false,'掉落已变化' end
""")
    replace("    batch_credit=U['窗口相关']['界面切换']\n", "    batch_credit=credit\n")
    replace('    batch[#batch+1]={o,pay,kind}\n', '    batch[#batch+1]={o,pay,kind,previous}\n')
    replace("""    local credit=U['窗口相关']['界面切换']
    if is_laishi() then
     if not credit_money(credit,pay) then return false,'金币未到账' end
""", """    if laishi then
     if not settle_sale(U,credit,pay) then retry_payment(o); return false,'金币未到账' end
""")
    replace('          (not is_auto or pickup_ready(o,t)) then\n',
        '          (not is_auto or (not (laishi and sale_blocked(o,control,auto_mode)) and pickup_ready(o,t))) then\n')
    replace('         if not sold then incomplete=true end\n',
        '         if not sold and (not laishi or not sale_failed) then incomplete=true end\n')
    replace("        if is_auto and not o['已经消失'] then wake_pickup_at(pickup_due[o]) end\n",
        "        if is_auto and not o.已经消失 and not (batch_seen and batch_seen[o]) and\n"
        "           not (laishi and sale_blocked(o,control,auto_mode)) then wake_pickup_at(pickup_due[o]) end\n")
    replace('  auto_state.active=false\n  if saleCount>0 then\n', """  auto_state.active=false
  if sale_failed and not auto_state.sale_notice then
   local d=ARG_U.托管显示
   if d and type(d.屏幕提示)=='function' then
    pcall(d.屏幕提示,'自动出售未到账，物品保留在地面',nil,true)
   end
  end
  if sale_failed or saleCount>0 then auto_state.sale_notice=sale_failed end
  if saleCount>0 then
""")
    replace(' local function auto_precheck_has_item(t)\n', ' auto_precheck_has_item=function(t,mode)\n')
    replace(' S.__gm_auto_precheck_v299=auto_precheck_has_item\n',
            ' S.__gm_auto_precheck_v299=auto_precheck_has_item\n end\n')
    replace('      if o and not o.del__ and not o.已经消失 and o.物品 and pickup_ready(o,t) then\n',
        '      if o and not o.del__ and not o.已经消失 and o.物品 and\n'
        '         not sale_blocked(o,control,mode) and pickup_ready(o,t) then\n')
    replace('  local hit,scanned=auto_precheck_has_item(t)\n', '  local hit,scanned=auto_precheck_has_item(t,mode)\n')
    for stage in ('boot', 'save_ready'):
        replace(f'[{stage}] v={OLD.decode()}', f'[{stage}] v={NEW.decode()}')
    replace(f'-- Guimeng v{OLD.decode()} runtime helper', f'-- Guimeng v{NEW.decode()} runtime helper')
    return source


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT)
    build(parser.parse_args().out, base_path=BASE, base_sha=BASE_SHA, old=OLD, new=NEW,
          edit=edit_runtime, edit_system=edit_system)
