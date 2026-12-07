local function check(version)
 local S,_,_,clock,_,_,exits,E=boot(version,'fallback')
 local ab=assert(S.__gm_autobattle_v439)
 local drawn={}
 E.__Res=function(kind)
  if kind~=2 then return {} end
  return {
   解析=function(t) return t end,取宽度=function(t) return #t*4 end,
   取高度=function() return 14 end,
   显示配置=function(t,x,y) drawn[t]={x=x,y=y} end,
  }
 end
 E.Q__={创建精灵=function()
  return {置颜色=function() end,显示_高级=function() end,销毁=function() end}
 end}
 E.类_窗口_基础={创建=function(_,_,x,y,w,h)
  return {坐标={x=x,y=y},窗口宽度=w,窗口高度=h,控件组={},
   置位置=function(self,wx,wy) self.坐标.x,self.坐标.y=wx,wy end,
   增加控件=function(self,_,name,cx,cy,_,width,height,_,_,_,callbacks)
    local control={名称=name,x=cx,y=cy,宽度=width,高度=height,脚本=callbacks[1](),对象={}}
    self.控件组[#self.控件组+1]=control
   end,
  }
 end}
 E.Gly独={屏幕宽度=1024,屏幕高度=768}
 E.底部窗口={坐标={x=0,y=712},可视=true}
 E.小图窗口={坐标={x=868,y=0},窗口宽度=156,窗口高度=156,可视=true}
 local big={坐标={x=0,y=0},窗口宽度=500,窗口高度=380,可视=false,最后激活时间=10}
 E.大图窗口=big
 -- The database writes its public x/y properties, while the host window
 -- stores its coordinates in 坐标.  The label is registered in script scope.
 local label={x=77,y=141}
 assert(E.坐标标签1==nil)
 S.script_setting=S.script_setting or {}
 S.script_setting.坐标标签1=label
 local proxy=setmetatable({宽度=big.窗口宽度},{__newindex=function(_,k,v) big.坐标[k]=v end})
 local image_height=220
 local map_env={引擎={取出图片=function(_,name)
   assert(name=='测试地图_大')
   return {宽度=424,高度=image_height}
  end},Ux雌={地图名称='测试地图',大地图={设置地图图片=function() end}},
  大图窗口=proxy,大地图外形框={宽度=500,高度=380},地图标签1={},坐标标签1=label,
  Gly独=E.Gly独,math=math}
 local update_map=setfenv(assert(loadfile('map_layout.ljbc')),map_env)
 assert(ab.sync_hud())
 local st=ab.get_state()
 local win,main,reset=st.hud_win,st.btn_main,st.btn_reset
 local function draw()
  drawn={}
  main.对象.显示(win.坐标.x+main.x,win.坐标.y+main.y,1,1,0,-1,1)
  reset.对象.显示(win.坐标.x+reset.x,win.坐标.y+reset.y,1,1,0,-1,1)
 end
 assert(win.坐标.y==156 and main.x==114 and not reset.可视)
 assert(ab.set_mode(1,true)==1 and ab.sync_hud() and reset.可视)
 local totals=st.returns
 totals.gold,totals.hero_xp=200,123
 draw()
 local button_small,gold_small,reset_small=drawn['挂机'].y,drawn['金币 200'].y,drawn['重置统计'].y
 big.可视,E.小图窗口.可视=true,false
 update_map()
 assert(big.坐标.y==-81 and label.y==286)
 assert(ab.sync_hud())
 if version=='old' then
  assert(win.坐标.y==299 and win.坐标.y-image_height==79)
  print('PASS v1.459 reproduces 79-pixel gap on a 220-pixel map')
  return
 end
 assert(win.坐标.y==224 and win.最后激活时间>big.最后激活时间)
 draw()
 assert(drawn['挂机'].y-button_small==68 and drawn['金币 200'].y-gold_small==68 and
        drawn['重置统计'].y-reset_small==68)
 assert(drawn['金币 200'].x==drawn['主角经验 123'].x)
 assert(st.returns==totals and totals.gold==200 and totals.hero_xp==123)
 print('PASS large map, button, statistics and reset move together with a four-pixel inset')

 S.script_setting.坐标标签1=nil
 assert(ab.sync_hud() and win.坐标.y>=224 and win.坐标.y<=225)
 S.script_setting=S.script_setting or {}
 S.script_setting.坐标标签1=label
 image_height=300
 update_map()
 assert(ab.sync_hud() and win.坐标.y==304)
 E.底部窗口.坐标.y=450
 assert(ab.sync_hud() and win.坐标.y==2 and win.坐标.x+win.窗口宽度<big.坐标.x)
 big.可视,E.小图窗口.可视=false,true
 assert(ab.sync_hud() and win.坐标.y==156)
 reset.脚本.Main()
 draw()
 assert(drawn['金币 0'] and drawn['重置统计'] and st.returns.gold==0 and exits()==0)
 print('PASS native height change, missing-label fallback, short-screen avoidance, and closing map')
end

check('old')
check('new')
