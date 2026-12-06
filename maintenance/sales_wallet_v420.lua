 -- Both sale buttons and ground sales settle through the original wallet.
 local sale_active=false
 local function settle_sale(U,credit,pay,remove,control)
  if sale_active or not is_laishi() or S.__gm_ac_locked_v355 or not S.__gm_ac_ready_v355 or
     S.__gm_loading_save_v299 or type(credit)~='function' or not finite(pay) or
     pay<0 or pay%1~=0 or pay>9007199254740991 then return false end
  if control and not S.__gm_verify_transfer_v363(control,'sale') then return false end
  local ok,role=pcall(U.啾啾啵啵)
  local fx=get_env_val('FXru胃啪')
  if not ok or type(role)~='table' or type(fx)~='table' then return false end
  local gold=fx.金币
  local wallet,account=role.胶布香港,role.会计师
  local index=finite(U.人物选择)
  if not finite(gold) or (wallet==nil and not index) or
     (wallet~=nil and type(wallet)~='table') or (account~=nil and type(account)~='table') then return false end
  local purse,mirror=gold,wallet and wallet[2] or (index and gold+index)
  local accounted=account and account[1]
  if not finite(mirror) or (wallet and wallet[1]~=purse) or (account and not finite(accounted)) or
     mirror+pay>9007199254740991 or gold+pay>9007199254740991 then return false end
  local meta=role.__gm_ac_v355
  local ledger
  if type(meta)=='table' then ledger=meta.ledger end
  local earned=type(ledger)=='table' and ledger.gold_in or 0
  local renown,renown_mirror
  if wallet then renown,renown_mirror=wallet[3],wallet[4] end
  if not finite(earned) or earned<0 or earned+pay>9007199254740991 then return false end
  local label=get_env_val('金币标签')
  local title=label and label.标题
  local function restore(t,k,v)
   if t[k]~=v then unproxy(t)[k]=v end
   return t[k]==v
  end
  sale_active=true
  if pay>0 then pcall(credit,pay,nil,'__gm_alt_sale_v283') end
  local checked,committed=pcall(function()
   if S.__gm_ac_locked_v355 or (pay>0 and U.啾啾啵啵()~=role) then return false end
   if pay>0 then
    local next_wallet,next_meta=role.胶布香港,role.__gm_ac_v355
    local next_ledger=type(next_meta)=='table' and next_meta.ledger
    if fx.金币~=gold+pay or type(next_wallet)~='table' or (wallet and (next_wallet~=wallet or
       wallet[3]~=renown or wallet[4]~=renown_mirror)) or next_wallet[1]~=purse+pay or
       next_wallet[2]~=mirror+pay or type(next_ledger)~='table' or next_ledger.gold_in~=earned+pay or
       role.会计师~=account or (account and account[1]~=accounted and account[1]~=accounted+pay) then
     return false
    end
   end
   return not remove or remove()==true
  end)
  if checked and committed then sale_active=false; return true end
  local restored,valid=pcall(function()
   local valid=true
   if wallet then
    valid=restore(wallet,1,purse) and valid
    valid=restore(wallet,2,mirror) and valid
    valid=restore(wallet,3,renown) and valid
    valid=restore(wallet,4,renown_mirror) and valid
   end
   if account then valid=restore(account,1,accounted) and valid end
   if type(ledger)=='table' then valid=restore(ledger,'gold_in',earned) and valid end
   if type(meta)=='table' then valid=restore(meta,'ledger',ledger) and valid end
   valid=restore(role,'胶布香港',wallet) and valid
   valid=restore(role,'会计师',account) and valid
   valid=restore(role,'__gm_ac_v355',meta) and valid
   valid=restore(fx,'金币',gold) and valid
   if label then valid=restore(label,'标题',title) and valid end
   return valid
  end)
  sale_active=false
  if not restored or not valid then
   local api=S.__gm_ac_api_v355
   api.trigger_exit(api.transaction_rollback_error,'sale_wallet')
  end
  return false
 end
 G_ROOT.__gm_settle_sale_v420=settle_sale
