#!/usr/bin/env python3
"""render script"""
import os,sys,json,math,random
import numpy as np
from PIL import Image,ImageDraw,ImageFilter,ImageFont
H_=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H_)
import redmi_tex as RT
from redmi_tex import tx,ft,icon,handset,disc,OUT,W,H

HEAD,ROW,BOT=330,220,120; NR=27; CW=60; CH=110; TY,SY_=352,300
BG=(0,0,0); INK=(246,246,248); GREY=(142,142,150); RED=(255,66,58); LINE=(40,40,46)
def rows():
    """render script"""
    R=random.Random(1212); ab=[24*60+58,23*60+57,22*60+59,21*60+58]; m=ab[-1]; k=NR-len(ab); tgt=-58; st=(m-tgt)/k
    for j in range(1,k+1): ab.append(tgt if j==k else round(m-st*j+R.uniform(-1.4,1.4)))
    return [('%02d:%02d'%(a%1440//60,a%60),{29:'12月29日 星期二',30:'12月30日 星期三',31:'12月31日 星期四'}[30+a//1440]) for a in ab]
def status(im,c):
    """render script"""
    d=ImageDraw.Draw(im); x=1006; d.rounded_rectangle((x-56,46,x,76),9,outline=c,width=3); d.rectangle((x+3,55,x+7,67),fill=c); d.rounded_rectangle((x-51,51,x-51+27,71),4,fill=c); tx(d,x-70,61,'58',30,c,True,'rm')
    for i in range(4): h=8+i*7; d.rounded_rectangle((x-196+i*13,76-h,x-188+i*13,76),2,fill=c if i<2 else tuple(a//3 for a in c))
def arrow(d,x,y,c):
    d.line((x-13,y+13,x+12,y-12),fill=c,width=4); d.line([(x-7,y-13),(x+13,y-13),(x+13,y+7)],fill=c,width=4,joint='curve')
def listpage():
    im=Image.new('RGB',(W,1200),BG); status(im,(226,226,230)); d=ImageDraw.Draw(im)
    tx(d,60,176,'最近通话',78,INK,True,'lm'); d.ellipse((948,146,996,194),outline=(206,206,212),width=6); d.line((988,186,1010,208),fill=(206,206,212),width=7)
    tx(d,60,282,'全部',42,(255,112,148),True,'lm'); d.rounded_rectangle((60,318,146,325),3,fill=(255,112,148)); tx(d,208,282,'未接',42,GREY,False,'lm'); d.line((0,329,W,329),fill=LINE,width=1)
    y=340; disc(im,112,y+ROW//2,56,(168,84,104)); d=ImageDraw.Draw(im); tx(d,112,y+ROW//2-3,'表',58,(255,250,248),True)
    tx(d,206,y+78,'表哥',80,INK,True,'lm'); arrow(d,221,y+160,RED); tx(d,250,y+158,'未接通',46,RED,False,'lm'); tx(d,410,y+158,'国内',36,GREY,False,'lm'); d.line((206,y+ROW-1,540,y+ROW-1),fill=LINE,width=2)
    y=600; d.line((0,y,W,y),fill=LINE,width=2); d.rounded_rectangle((W/2-150,y+80,W/2+150,y+88),4,fill=(150,150,156)); return im
def rowsheet():
    im=Image.new('RGB',(1620,1980),BG); d=ImageDraw.Draw(im)
    for i,(a,b) in enumerate(rows()):
        x,y=i%3*540,i//3*ROW; tx(d,x+486,y+80,a,88,INK,False,'rm'); tx(d,x+486,y+160,b,36,GREY,False,'rm'); d.line((x,y+ROW-1,x+539,y+ROW-1),fill=LINE,width=2)
    return im
def callpage(num=False):
    im=Image.new('RGB',(W,H),(0,0,0)); status(im,(236,230,238)); d=ImageDraw.Draw(im)
    disc(im,W//2,640,150,(168,84,104) if not num else (84,84,92)); d=ImageDraw.Draw(im)
    if num:
        d.ellipse((W/2-46,556,W/2+46,648),fill=(236,228,238)); d.chord((W/2-92,664,W/2+92,848),180,360,fill=(236,228,238)); tx(d,W/2,950,'(917) 555-0142',118,b=True); tx(d,W/2,1090,'美国 纽约',50,(142,142,150))
    else: tx(d,W/2,634,'表',150,(255,250,248),True); tx(d,W/2,960,'表哥',230,b=True); tx(d,W/2,1140,'手机　中国 福建',50,(142,142,150))
    for i,k in enumerate(('静音','键盘','免提','录音')):
        x=168+i*248; on=k=='免提'; disc(im,x,1580,88,(238,232,240) if on else (40,39,44)); d=ImageDraw.Draw(im); icon(d,k,x,1580,(20,20,24) if on else (240,232,242)); tx(d,x,1716,k,42,(168,168,176))
    disc(im,W//2,2050,140,(216,44,42)); handset(im,W//2,2038,86,0,(255,255,255)); ImageDraw.Draw(im).rounded_rectangle((W/2-150,2360,W/2+150,2368),4,fill=(150,150,156)); return im
def sprites():
    """render script"""
    im=Image.new('L',(1080,512),0); d=ImageDraw.Draw(im); d.text((W/2-34,70),'正在拨号',font=ft(84),fill=255,anchor='mm')
    for i in range(3): x=694+i*26; d.ellipse((x-6,92,x+6,104),fill=255)
    d.text((W/2,210),'通话中',font=ft(56),fill=255,anchor='mm')
    for i,c in enumerate('0123456789:'): d.text((i*CW+CW/2,280+CH/2-(6 if c==':' else 0)),c,font=ft(92),fill=255,anchor='mm')
    return im
def lin(im): a=np.asarray(im.convert('RGB')).astype(float)/255; return np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4)
def compose(L,R_,C,S,st,scroll=0):
    if st=='list':
        o=Image.new('RGB',(W,H),BG)
        for r in range(NR):
            y=HEAD+r*ROW-round(scroll*ROW)
            if -ROW<y<H: o.paste(L.crop((0,340,540,340+ROW)),(0,y)); o.paste(R_.crop((r%3*540,r//3*ROW,r%3*540+540,r//3*ROW+ROW)),(540,y))
        o.paste(L.crop((0,0,W,HEAD)),(0,0)); o.paste(L.crop((0,600,W,600+BOT)),(0,H-BOT)); return o
    o=C.copy(); c=(190,190,198)
    if st=='dial': o.paste(c,(0,SY_-0),S.crop((0,0,W,140)))
    else:
        o.paste(c,(0,150),S.crop((0,140,W,280)))
        for i,g in enumerate((0,0,10,0,7)): o.paste((255,255,255),(W//2-CW*5//2+i*CW,TY),S.crop((g*CW,280,g*CW+CW,280+CH)))
    return o
def sticker():
    """render script"""
    k=3; n=512*k; im=Image.new('RGBA',(n,n),(0,0,0,0)); d=ImageDraw.Draw(im); E=lambda x0,y0,x1,y1,**q:d.ellipse([v*k for v in(x0,y0,x1,y1)],**q); o=(96,74,66,255)
    sh=Image.new('L',(n,n),0); s=ImageDraw.Draw(sh); [s.ellipse([v*k for v in b],fill=255) for b in((118,38,394,300),(70,196,442,486))]; sh=sh.filter(ImageFilter.GaussianBlur(9*k)).point(lambda v:255 if v>90 else 0); im.paste((246,240,228,255),(0,0),sh)
    E(96,224,416,462,fill=(246,206,96,255),outline=o,width=6*k); E(140,60,372,286,fill=(248,212,104,255),outline=o,width=6*k)
    for x in(208,304): E(x-13,146,x+13,178,fill=o); E(x-7,150,x+1,159,fill=(255,255,255,255))
    for x in(178,334): E(x-22,184,x+22,206,fill=(240,150,130,255))
    E(218,178,294,222,fill=(236,130,60,255),outline=o,width=5*k); d.line((224*k,200*k,288*k,200*k),fill=o,width=4*k)
    d.chord([v*k for v in(150,268,362,456)],0,180,fill=(120,170,196,255),outline=o,width=6*k); E(150,340,362,384,fill=(252,250,244,255),outline=o,width=6*k); E(88,300,176,372,fill=(246,206,96,255),outline=o,width=5*k); E(336,300,424,372,fill=(246,206,96,255),outline=o,width=5*k)
    im=im.resize((512,512),Image.LANCZOS); a=np.asarray(im).astype('f'); rs=np.random.default_rng(12); n1=RT.fbm(512,512,60,rs); n2=RT.fbm(512,512,7,rs,3); g=a[...,:3].mean(-1,keepdims=True)
    c=a[...,:3]*.52+g*.20+np.array([228,220,204])*.30; c=c*(.82+.3*n1[...,None]); al=a[...,3]/255; ed=np.asarray(Image.fromarray((al*255).astype('uint8')).filter(ImageFilter.GaussianBlur(14))).astype('f')/255; al*=1-np.clip((.93-ed)*3,0,1)*(n2>.50)
    al*=1-((np.abs(np.sin(np.arange(512)[:,None]*.021+np.arange(512)[None]*.034+n1*5))<.012)&(n2>.42))*.8
    return Image.fromarray(np.dstack([c.clip(0,255),al*255]).astype('uint8'))
if __name__=='__main__':
    L,R_,C,S=listpage(),rowsheet(),callpage(),sprites(); C2=callpage(True); C2.crop((0,0,W,1200)).save(OUT+'tong_号码上.jpg',quality=93,subsampling=0); j=dict(quality=93,subsampling=0)
    L.save(OUT+'tong_列表.jpg',**j); R_.save(OUT+'tong_时间.jpg',**j); C.crop((0,0,W,1200)).save(OUT+'tong_通话上.jpg',**j); C.crop((0,1200,W,2400)).save(OUT+'tong_通话下.jpg',**j); S.save(OUT+'tong_字.png'); sticker().save(OUT+'tong_贴纸.png')
    M=dict(HEAD=HEAD,ROW=ROW,BOT=BOT,NR=NR,CW=CW,CH=CH,TY=TY,SY=SY_,avg={k:[round(float(v),5) for v in lin(compose(L,R_,C,S,k)).mean((0,1))] for k in('list','dial','talk')}|{k+'num':[round(float(v),5) for v in lin(compose(L,R_,C2,S,k)).mean((0,1))] for k in('dial','talk')}); json.dump(M,open(OUT+'tong_ui.json','w'))
    see=[a[2:] for a in sys.argv if a.startswith('看=')]
    if see:
        o=Image.new('RGB',(W*4+90,H)); [o.paste(compose(L,R_,C if i<3 else C2,S,s,q),(i*(W+30),0)) for i,(s,q) in enumerate((('list',0),('list',18.5),('dial',0),('talk',0)))]; o.resize((o.width//3,H//3),Image.LANCZOS).save(see[0]+'/ui.png'); sticker().save(see[0]+'/sticker.png')
    if '快' in sys.argv: sys.exit()

    RT.film('tong_油',58,72.3,157.7,[],[],scr=130,dust=.55); im=Image.open(OUT+'tong_油.jpg'); im.load(); os.remove(OUT+'tong_油.jpg'); a=np.asarray(im).astype('f')/255; h,w=a.shape[:2]; px=h/157.7; rs=np.random.default_rng(58); g=np.zeros((h,w),'f'); Y,X=np.mgrid[0:h,0:w].astype('f'); X/=px; Y/=px
    for x0,y0,x1,y1,wd,am,bw in((53,126,46,64,10,.42,.0035),(45,120,40,82,7,.30,-.003),(16,80,48,87,8,.20,.004)):
        L_=math.hypot(x1-x0,y1-y0); ux,uy=(x1-x0)/L_,(y1-y0)/L_; t=(X-x0)*ux+(Y-y0)*uy; q=-(X-x0)*uy+(Y-y0)*ux+bw*(t-L_/2)**2; fib=np.interp(q,np.linspace(-20,20,1400),np.convolve(rs.random(1404),np.ones(5)/5,'valid'))
        m=np.clip(1.15-np.abs(q)/(wd/2),0,1)*np.clip(t/5,0,1)*np.clip((L_-t)/26,0,1); g=np.maximum(g,am*m*np.clip(fib*3.2-1.15,0,1))
    for x,y,an,s_,am,dr in((51,117,-.35,.78,.80,0),(57,101,-.5,.74,.50,0),(44,133,-.2,.80,.62,0),(24,47,.25,.72,.55,0),(14,108,.5,.70,.34,0),(58,62,-.4,.76,.42,.25),(33,19,.1,.70,.30,0)): RT.finger(g,x*px,y*px,an,s_,am,rs,px,dr)
    ed=np.minimum(np.minimum(X,72.3-X),np.minimum(Y,157.7-Y)); b=a[...,2]*np.clip(.18+ed/2.5,0,1)
    im=Image.fromarray((np.stack([g,g*0,b],-1).clip(0,1)*255).astype('uint8')); [im.crop((0,k*2048,w,k*2048+2048)).save(OUT+f'tong_油{n}.jpg',quality=88,subsampling=0) for k,n in enumerate('上下')]
    if see: im.resize((w//4,h//4),Image.LANCZOS).save(see[0]+'/oil.png')
