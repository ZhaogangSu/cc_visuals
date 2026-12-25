#!/usr/bin/env python3
"""render script"""
import os,sys,math,random,numpy as np
from PIL import Image,ImageDraw,ImageFilter
from scipy import ndimage as ND
H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H); from mk_debts import nz,F,MA,XING,SONG,BOLD
def door():
    w,h=2400,3012; S=1200.; Y,X=np.mgrid[0:h,0:w].astype(np.float32); x=X/S-1; z=(h-Y)/S; rng=np.random.default_rng(5); r=random.Random(5)
    g=np.clip(nz(w,h,700,1,6)*1.5-.55,0,1)*.45

    st=np.zeros((h,w),np.float32); src=[(1.96,1.),(1.0,.8),(.90,.7),(.09,.5),(2.45,.7)]
    for z0,a in src:
        c=np.clip(ND.gaussian_filter1d(rng.random(w)**5,2.2)*2.6-.28,0,1)*a; ln=.10+.55*ND.gaussian_filter1d(rng.random(w),5); d=z0-z; st=np.maximum(st,np.where(d>0,c[None]*np.exp(-d/ln[None]),0))
    jag=ND.gaussian_filter1d(rng.normal(0,1,h),30)*14; st=ND.map_coordinates(st,[Y,X+jag[:,None]],order=1,mode='nearest'); g+=st*.75
    for z0 in(1.96,1.01,.075,1.89): d=z-z0; g+=np.where((d>-.002)&(d<.05),np.exp(-np.abs(d)/.011)*(.3+.9*nz(w,h,60,8,3)),0)
    g+=np.clip(.30-z,0,1)*2.2*nz(w,h,240,3,5)
    for _ in range(420): a,b=r.uniform(-1,1),r.random()**2*.6; q=r.uniform(1.5,6); y0,x0=int(h-b*S),int((a+1)*S/1); ys=slice(max(0,y0-12),y0+12); xs=slice(max(0,x0-12),x0+12); g[ys,xs]+=.6*np.exp(-(((Y[ys,xs]-y0)/1.3)**2+(X[ys,xs]-x0)**2)/q**2)

    t=np.zeros((h,w),np.float32)
    for a,b,sx,sz,p in((-.08,.92,.10,.14,1.),(.07,1.15,.08,.20,.9),(0,.72,.16,.07,.8),(-.055,1.42,.05,.06,.6),(-.05,1.65,.05,.3,.4)): t+=p*np.exp(-((x-a)/sx)**2-((z-b)/sz)**2)
    t=np.clip(t*(.35+1.0*nz(w,h,110,11,4)),0,1); im=Image.fromarray((t*200).astype(np.uint8)); d=ImageDraw.Draw(im)
    fp=np.zeros((h,w),np.float32)
    for _ in range(70):
        a,b,_x=r.choice(((-.08,.95,0),(.06,1.1,0),(.0,.75,0),(.1,1.6,0),(-.4,.9,0))); cx,cy=int((r.gauss(a,.07)+1)*S),int(h-r.gauss(b,.12)*S); an=r.uniform(-.8,.8); n=16; yy,xx=np.mgrid[-n:n,-n:n].astype(np.float32); u=xx*math.cos(an)+yy*math.sin(an); v=-xx*math.sin(an)+yy*math.cos(an); m=((u/8)**2+(v/12.5)**2<1)*(.55+.45*np.sin(np.sqrt(u*u*1.6+(v+5)**2)*2.5))*r.uniform(.3,.9)
        if n<cy<h-n and n<cx<w-n: fp[cy-n:cy+n,cx-n:cx+n]=np.maximum(fp[cy-n:cy+n,cx-n:cx+n],m)
    d=ImageDraw.Draw(im)
    for _ in range(1500):
        a,b=r.uniform(0,w),r.uniform(0,h); L=r.expovariate(1/60.); an=r.choice((r.gauss(0,.12),r.gauss(1.57,.12),r.uniform(0,3.1))); d.line([a,b,a+L*math.cos(an),b+L*math.sin(an)],fill=r.randint(70,230),width=1)
    t=np.maximum(np.asarray(im,np.float32)/255,fp)

    ru=np.zeros((h,w),np.float32); pts=[(sx*q,b) for sx in(-1,1) for q in(.955,) for b in(.35,1.2,2.05)]+[(sx*q,b) for sx in(-1,1) for q in(.055,.865) for b in(.05,.95,1.845)]+[(sx*(1-.09)-0*sx,b) for sx in(-1,1) for b in(.25,1.65)]+[(-.12,.72),(.12,.72),(.05,.03),(-.05,.03)]
    for a,b in pts:
        q=r.uniform(.010,.026); d2=np.hypot(x-a,z-b)/q; ru+=np.exp(-d2**1.4)*r.uniform(.7,1.2); dz=b-z; wd=.004+.003*r.random(); ru+=np.where(dz>0,np.exp(-((x-a-.003*np.sin(dz*40+a))/wd)**2)*np.exp(-dz/r.uniform(.05,.22))*.8,0)
    ru+=np.exp(-np.clip(z-.01,0,9)/.022)*1.1*(np.abs(x)<.93); spots=nz(w,h,26,31,3); ru+=np.clip((spots-.76)*9,0,1)*np.clip(nz(w,h,500,33,3)*2-.75,0,1)*.9; ru*=(.25+1.35*nz(w,h,34,35,4))
    A=np.stack([g,t,ru],-1); Image.fromarray((np.clip(A,0,1)*255).astype(np.uint8)).save(os.path.join(H,'cldoor_map.jpg'),quality=91,subsampling=0)
def red(name,w,h,seed,draw,keep):
    """render script"""
    r=np.random.default_rng(seed); Y,X=np.mgrid[0:h,0:w].astype(np.float32); u,v=X/w,Y/h; n1=nz(w,h,min(w,h)*.55,seed,6)-.5; n2=nz(w,h,28,seed+1,4)-.5; k=keep(u,v)+n1*1.15+n2*.16; top=k>0; und=(k+.10+.35*(nz(w,h,150,seed+2,4)-.5))>0
    im=Image.new('L',(w,h),0); draw(ImageDraw.Draw(im)); ink=np.asarray(im,np.float32)/255; ink=ink*np.clip(nz(w,h,45,seed+3,4)*2.3-.45,0,1)
    fade=.35+.65*nz(w,h,480,seed+4,4); rd=np.array([150,34,30])*(1-fade[...,None]*.0)+np.array([58,62,52])*(fade[...,None]**1.6); fl=nz(w,h,9,seed+5,2)[...,None]; rd=rd*(.90+.2*fl); st=np.clip(nz(w,h,260,seed+6,5)-.55,0,1)[...,None]*2.2; rd=rd*(1-st*np.array([.35,.25,.2])); C=rd*(1-ink[...,None])+np.array([176,134,60])*(.7+.3*fl)*ink[...,None]
    pal=np.array([176,164,146])*(.82+.3*fl)*(1-.5*st); cr=np.exp(-((v-.5+.01*np.sin(u*9))*h/3.)**2)+np.exp(-((u-.5)*w/3.)**2); C=C*(1-.3*cr[...,None])+pal*.3*cr[...,None]; rim=ND.gaussian_filter((~top).astype(np.float32),2.2)*top; C=C*(1-np.clip(rim*1.9,0,1)[...,None])+pal*np.clip(rim*1.9,0,1)[...,None]
    C=np.where(top[...,None],C,pal); al=ND.gaussian_filter((top|und).astype(np.float32),.7); al=np.where(top,1,al*np.clip(.55+1.2*n2+.5,0,1)); Image.fromarray(np.dstack([np.clip(C,0,255),al*255]).astype(np.uint8)).save(os.path.join(H,f'cldoor_red_{name}.png'),optimize=True); print(name,round(float(top.mean()),2))
def edge(u,v,a=.10): return np.minimum(np.minimum(u,1-u),np.minimum(v,1-v))/a
if __name__=='__main__':
    door(); T=lambda d,x,y,t,s,f=MA: d.text((x,y),t,font=F(f,s),fill=255,anchor='mm')
    red('fu',1200,1200,71,lambda d:(T(d,600,600,'福',900),d.rectangle([40,40,1160,1160],outline=200,width=10)),lambda u,v:.62-1.5*np.clip(u+(1-v)*.9-1.02,0,1)*1.6)
    red('l',420,2000,72,lambda d:[T(d,210,170+i*276,c,300) for i,c in enumerate('平安二字值千金')],lambda u,v:.42-1.3*np.clip(v-.52,0,1)*2-.9*np.exp(-((v-.23)/.05)**2))
    red('r',420,2000,73,lambda d:[T(d,210,170+i*276,c,300) for i,c in enumerate('和顺一门有百福')],lambda u,v:.40-1.5*np.clip(.36-v,0,1)*2.2-1.2*np.clip(v-.86,0,1)*4)
    red('h',1600,400,74,lambda d:[T(d,230+i*380,200,c,330) for i,c in enumerate('出入平安')],lambda u,v:.34-1.8*np.clip(u-.60,0,1)*2)
