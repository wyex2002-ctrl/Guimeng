-- Optional session-only testing rates. The regular persistence hooks stay in place.
do
 local enabled=false
 local group_ref,button
 local name='测试倍率按钮_v394'
 local function install(win)
  local group=win.控件组
  if group==group_ref and button then
   button.可视=is_laishi()
   return
  end
  if not is_laishi() or type(win.增加控件)~='function' or type(G_ROOT.__Res)~='function' then return end
  local font=G_ROOT.__Res(2,'400132927.img')
  local skin=G_ROOT.__Res(1,'-1480207602.img',0)
  if not (font and skin) then return end
  local labels={'倍率：关','倍率：开'}
  local layouts={font.解析(labels[1],0,0),font.解析(labels[2],0,0)}
  local widths={font.取宽度(labels[1],0),font.取宽度(labels[2],0)}
  local height=font.取高度(labels[1],0)
  local self={id=name}
  local function click()
   if not is_laishi() then return end
   enabled=not enabled
   local u=get_U()
   local display=u and u.托管显示
   if display and type(display.屏幕提示)=='function' then
    local text=enabled and '测试倍率已开启：掉落和极品×10，击杀经验×20。' or '测试倍率已关闭。'
    display.屏幕提示(text,-1)
   end
  end
  local function hover()
   local tip=S.气泡提示
   if type(tip)~='function' then return end
   local screen=G_ROOT.Ae冻集
   local x=screen and screen.鼠标_屏幕坐标
   if not x then return end
   tip('【测试倍率】掉落及极品率×10（最多100%），击杀经验×20。\n点击切换。本次启动有效。',
       0,270,x.x+10,x.y+16,false,0,0,0,nil,-1)
  end
  win:增加控件(10,name,166,348,0,68,25,'',skin,
   '[控件]\n按下效果=0\n按钮类型=1\n像素检测=假\n透明色=0\n',{function()
    return {getself=function() return self end,Main=click,鼠标焦点=hover}
   end})
  local ctrl=group[#group]
  local object=ctrl and ctrl.对象
  if type(object)~='table' then return end
  group_ref,button=group,ctrl
  local draw=object.显示
  object.显示=function(x,y,sx,sy,angle,color,alpha)
   if not is_laishi() then return end
   if draw then draw(x,y,sx,sy,angle,color,alpha) end
   local index=enabled and 2 or 1
   font.显示配置(layouts[index],x+(68-widths[index])*(sx or 1)/2,
                 y+(25-height)*(sy or 1)/2,enabled and -16711936 or -1,-15724528)
  end
 end
 local function scale(kind,value)
  if not enabled or not is_laishi() or type(value)~='number' then return nil end
  if kind=='drop' and value<=10 then return 1 end
  if kind=='gather' then return math.min(1,value*10) end
  if kind=='quality' then return math.ceil(value/10) end
  if kind=='exp' and value>0 then return math.max(value,math.min(2147483647,value*20)) end
 end
 S.__gm_install_test_rates_v394=install
 S.__gm_test_rates_v394=scale
 G_ROOT.__gm_test_rates_v394=scale
 if type(S.script_setting)=='table' then S.script_setting.__gm_test_rates_v394=scale end
 if type(S.pl_setting)=='table' then S.pl_setting.__gm_test_rates_v394=scale end
end
