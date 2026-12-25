import sys;sys.path.insert(0,'/root/w/shell')
from nz import *
P='/root/w/ext/shell/ph/';g1=lambda I:I if I.ndim==2 else I[...,0]

a=load(P+'painted_brick/Diffuse_4k.jpg',2560,True);h=g1(load(P+'painted_brick/Displacement_2k.jpg',2560));L=a.mean(2);sat=(a[...,2]-a[...,0]);L=L/blur(L,300);dark=ss(L,.62,.28)
save('brick_d',np.dstack((np.clip(L*.5,0,1),np.clip(h,0,1),np.clip(g1(load(P+'painted_brick/Rough_2k.jpg',2560)),0,1))),86);save('brick_n',load(P+'painted_brick/nor_gl_4k.jpg',2560),86);print('砖高',np.percentile(h,(1,10,50,90,99)))

n=2048;q=lambda s,o,k,**w:fbm(n,n,s,o,.58,k,wrap=True,**w)
f1,_=flake(n,n,150,1,True);f2,id2=flake(n,n,46,2,True);dx,dy=q(40,4,3)*7,q(40,4,4)*7;f1,f2=(cv2.remap(np.pad(f,64,'wrap'),(np.mgrid[0:n,0:n][1]+64+dx).astype('f4'),(np.mgrid[0:n,0:n][0]+64+dy).astype('f4'),cv2.INTER_LINEAR) for f in(f1,f2))
F=.52+.115*q(330,5,5)+.055*q(60,4,6)+.05*(f1.clip(0,.6)-.3)+.045*(f2.clip(0,.6)-.3)+.018*q(9,3,7);cr=np.minimum(ss(f1,.0,.035),ss(f2+.25*(q(200,2,8)>.2),.0,.05))
save('flake',np.dstack((np.clip(F,0,1),cr,np.clip(.5+.17*q(14,4,9),0,1))),94)

a=load(P+'white_rough_plaster/Diffuse_4k.jpg',2048,True);save('plaster_c',srgb(np.clip(a,0,1)),86);save('plaster_n',load(P+'white_rough_plaster/nor_gl_4k.jpg',2048),86);save('plaster_h',np.dstack((g1(load(P+'white_rough_plaster/Displacement_2k.jpg')),g1(load(P+'white_rough_plaster/Rough_2k.jpg')),g1(load(P+'concrete_wall_007/Diffuse_2k.jpg',None,True)[...,1:2])*1.6)),84);save('board_n',load(P+'concrete_wall_007/nor_gl_2k.jpg',1536),82)

a=load(P+'rusty_metal_04/Diffuse_2k.jpg',None,True);me=g1(load(P+'rusty_metal_04/Metal_2k.jpg'));L=a.mean(2);redness=(a[...,0]-a[...,2])/np.maximum(a.sum(2),1e-3);paint=ss(redness,.16,.02);save('rust_c',srgb(np.clip(a,0,1)),86);save('rust_d',np.dstack((blur(paint.astype('f4'),1.),g1(load(P+'rusty_metal_04/Rough_2k.jpg')),g1(load(P+'rusty_metal_04/Displacement_2k.jpg')))),84);save('rust_n',load(P+'rusty_metal_04/nor_gl_2k.jpg',1536),84)

M=.005;W,Hh=2600,484
def wall(k,L0,doors=(),pipes=(),stuff=(),warm=0):
    """render script"""
    r=np.random.default_rng(300+k);Y,X=np.mgrid[0:Hh,0:W].astype('f4');S=X*M;Z=2.42-(Y+.5)*M;N_=lambda s,o,j,ax=1.,rg=.58:fbm(Hh,W,s,o,rg,k*40+j,ax=ax);big,mid,fine=N_(260,5,1),N_(60,5,2),N_(12,4,3)
    tide=.52+.16*N_(300,3,4)[:1]+.05*N_(50,3,5)[:1]
    dm=ss(tide-Z+.05*mid,-.10,.14);line=np.exp(-((tide-Z+.03*mid)/.035)**2)
    peel=.20+.08*big+.34*dm*ss(mid,-1.3,.8)+.22*np.exp(-Z/.10)+.10*np.exp(-(2.42-Z)/.10);leak=np.zeros_like(S);gr=np.zeros_like(S)
    mold=dm*ss(N_(40,5,6)+.5*big,.1,1.7)*.8+.5*ss(N_(90,5,7)+1.6*np.exp(-(2.42-Z)/.16),1.4,2.8)
    for s,w,a,kind in pipes:
        src=np.zeros_like(S);row=2 if kind!='b' else int((2.42-1.7)/M);nse=grid(1,W,1,5,k*9+int(s*10))[0];src[row]=np.exp(-((S[0]-s)/w)**2)*np.clip(.55+.7*nse,0,1.3)*a
        q=runs(src,np.clip(.9945+.0045*grid(1,W,1,9,k+int(s*77))[0],.982,.9993).astype('f4'),k,1.);q=blur(q,.8);leak=np.maximum(leak,q);peel+=.30*blur(q,14)
    for s0,s1,z1 in doors:
        e=np.maximum(np.maximum(s0-S,S-s1),0);gr=np.maximum(gr,np.exp(-e/.10)*np.exp(-((Z-1.12)/.36)**2)*ss(mid+fine*.4,-1.5,1));peel+=.16*np.exp(-np.maximum(e,np.maximum(Z-z1,0))/.05)
    for s0,s1,z0,z1 in stuff:
        gr=np.maximum(gr,ss(S,s0-.05,s0+.1)*ss(S,s1+.05,s1-.1)*np.exp(-((Z-z1)/.07)**2)*ss(N_(14,3,8,8),-.4,1.2)*.9);peel+=.13*ss(S,s0-.05,s0+.1)*ss(S,s1+.05,s1-.1)*np.exp(-((Z-z1)/.09)**2)
    gr=np.maximum(gr,.75*np.exp(-Z/.085)*ss(mid,-1.6,.6));gr=np.maximum(gr,.32*ss(N_(120,5,9),.6,2))
    sc=np.zeros_like(S)
    for _ in range(170):
        x,z=r.uniform(0,L0),r.choice((r.uniform(.05,.5),r.uniform(.5,1.4)));l=r.lognormal(-1.8,.7);cv2.line(sc,(int(x/M),int((2.42-z)/M)),(int((x+l)/M),int((2.42-z+r.normal(0,.03))/M)),float(r.uniform(.3,1)),int(r.integers(1,4)),cv2.LINE_AA)
    gr=np.maximum(gr,blur(sc,.6)*.8)
    new=np.zeros_like(S)
    for _ in range(int(5+L0/2)):
        x,z,w,hh=r.uniform(0,L0),r.uniform(.4,1.9),r.uniform(.25,.9),r.uniform(.2,.6);t=ss(np.minimum(w/2-np.abs(S-x),hh/2-np.abs(Z-z))+.012*mid+.006*N_(20,3,int(r.integers(10,30)),.2),-.004,.006);new=np.maximum(new,t*r.uniform(.4,1))
    ghost=np.zeros_like(S)
    for _ in range(int(3+L0/2)):
        x,z,w,hh=r.uniform(.3,L0),r.uniform(1.1,1.8),r.choice((.21,.30,.42,.5)),r.choice((.30,.42,.55));ghost=np.maximum(ghost,((np.abs(S-x)<w/2)&(np.abs(Z-z)<hh/2))*r.uniform(.5,1.))
    tone=np.clip(.5+.11*big+.07*mid+.13*blur(ghost,.8)-.22*ss(Z,1.7,2.42)*ss(big,-1.5,1),0,1)
    return np.dstack((np.clip(peel,0,1),np.clip(np.maximum(dm*.45,mold),0,1),np.clip(leak,0,1))),np.dstack((np.clip(gr,0,1),np.clip(.5*new+.5*line*ss(mid,-1,.5)*(new<.1),0,1),tone))

A=[wall(0,12.9,pipes=((6.55,.10,1.2,'r'),(2.80,.10,.9,'g'),(9.6,.5,.7,'d'),(4.2,.25,.6,'d')),stuff=((4.6,6.2,0,.95),(.8,3.0,0,1.0),(10,12,0,.6))),
   wall(1,12.9,pipes=((6.35,.12,1.1,"r"),(4.6,.4,.8,"d"),(1.4,.2,.8,"r"),(7.5,.07,1.,"r"),(10.35,.1,.8,"g")),stuff=((7.6,9.4,0,.95),(4.2,5.8,0,1.),(10.8,12.2,0,.8))),
   wall(2,8.4,pipes=((5.55,.10,1.1,'r'),(3.15,.05,1.,'r'),(7.2,.05,.9,'g'),(1.2,.4,.8,'d')),stuff=((1.3,2.2,0,.5),(5.3,7.6,0,.6))),
   wall(3,8.4,doors=((1.65,2.65,2.08),),pipes=((5.25,.05,1.1,'r'),(1.52,.06,.9,'r'),(2.80,.07,.8,'d'),(3.9,.35,.9,'d'),(6.8,.5,.8,'d')),stuff=((.25,1.45,0,.85),(5.4,7.6,0,.8)))]
for j in(0,1):save(f'wall_m{j+1}',np.vstack([w[j] for w in A]),90)
v=np.hstack((np.vstack([w[0] for w in A]),np.vstack([w[1] for w in A])));cv2.imwrite('wall_prev.jpg',cv2.resize((v*255).astype('u1')[:,:,::-1],None,fx=.36,fy=.36,interpolation=cv2.INTER_AREA))

W,H=1080,850;Y,X=np.mgrid[0:H,0:W].astype('f4');Q=[]
for k in(0,1):
    r=np.random.default_rng(70+k);y=-5.5+X*M;z=4.2-Y*M;N_=lambda s,o,j,ax=1.:fbm(H,W,s,o,.58,700+k*40+j,ax=ax);big,mid,fine=N_(300,5,1),N_(60,5,2),N_(12,4,3)
    st=np.clip((-y-1.345)*.1967/.255+.195,0,9);hh=z-st;ph=((-y-1.345)/.255)%1;tr=np.where(y<-1.345,np.floor((-y-1.345)/.255+1)*.1967,0);foot=z-tr
    along=lambda c,w:np.exp(-((hh-c)/w)**2)
    gr=along(.95 if k==0 else .80,.10)*ss(N_(16,4,4,5)+.5*mid,-.6,1.3)+.55*along(.62,.16)*ss(N_(20,4,5,4),.0,1.6)
    gr=np.maximum(gr,.95*np.exp(-np.maximum(foot,0)/.045)*ss(mid,-1.8,.4)+.35*np.exp(-np.maximum(foot,0)/.16)*ss(mid,-.6,1.4));gr=np.maximum(gr,.9*np.exp(-(-.1-y)/.10)*np.exp(-((z-1.1)/.5)**2)*ss(mid,-1.5,.7))
    sc=np.zeros((H,W),'f4')
    for _ in range(260):
        yy=r.uniform(-5.4,-.15);s0=max(0,(-yy-1.345)*.77+.195);zz=s0+r.choice((r.uniform(.05,.4),r.normal(.75,.18)));l=r.lognormal(-1.7,.7);sl=-.77 if yy<-1.3 else 0;cv2.line(sc,(int((yy+5.5)/M),int((4.2-zz)/M)),(int((yy+l+5.5)/M),int((4.2-zz-sl*l+r.normal(0,.03))/M)),float(r.uniform(.3,1)),int(r.integers(1,4)),cv2.LINE_AA)
    gr=np.maximum(gr,blur(sc,.6)*.85);dado=ss(hh+.004*mid,1.225,1.215)
    peel=.16+.10*big+.22*np.exp(-np.maximum(foot,0)/.14)+.16*np.exp(-(-.1-y)/.05)+.16*ss(gr,.4,1)*ss(fine,-.5,1)+.25*ss(big+.6*mid,1.1,2.4)
    src=np.zeros((H,W),'f4')
    for s,w,a in(((-.9,.18,1.),(-3.1,.3,.8),(-2.0,.08,1.1)) if k==0 else ((-1.25,.14,1.1),(-4.2,.3,.8),(-.35,.06,1.),(-2.55,.05,.9))):src[int((4.2-2.4)/M) if s>-1.3 else 3]+=np.exp(-((y[0]-s)/w)**2)*np.clip(.5+.8*grid(1,W,1,5,int(-s*70)+k)[0],0,1.3)*a
    lk=blur(runs(src,np.clip(.995+.004*grid(1,W,1,9,33+k)[0],.984,.9995).astype('f4'),k,1.),.8);dmp=np.maximum(ss(.42-z+.12*mid+.08*big,-.08,.2)*(y>-1.6),.7*ss(N_(120,5,9),1.0,2.2));peel+=.22*blur(lk,12)+.28*dmp
    Q.append((np.dstack((np.clip(peel,0,1),np.clip(gr,0,1),np.clip(dado,0,1))),np.dstack((np.clip(lk,0,1),np.clip(dmp,0,1),np.clip(.5+.12*big+.08*mid,0,1)))))
for j in(0,1):save(f'stair_m{j+1}',np.hstack((Q[0][j],Q[1][j])),90)
cv2.imwrite('stair_prev.jpg',(np.vstack((np.hstack((Q[0][0],Q[1][0])),np.hstack((Q[0][1],Q[1][1]))))*255).astype('u1')[::2,::2,::-1])

M=.006;W,H=1400,2150;Y,X=np.mgrid[0:H,0:W].astype('f4');x=-4.2+X*M;y=12.7-Y*M;N_=lambda s,o,j,ax=1.:fbm(H,W,s,o,.58,900+j,ax=ax);big,mid,fine=N_(330,5,1),N_(70,5,2),N_(12,4,3);r=np.random.default_rng(5)
ring=np.zeros((H,W),'f4');fill=ring.copy()
for cx,cy,s in((2.0,.75,.42),(-1.1,3.2,.35),(-3.5,6.4,.6),(1.4,7.9,.38),(.9,4.4,.5),(-2.4,9.9,.7),(.3,11.6,.42),(3.2,5.4,.5),(2.7,2.4,.3),(-2.6,1.2,.45)):
    n1=N_(130,5,int(20+cx*3+cy));
    for q,a in((1.,1.),(.80,.7),(1.22,.45),(.55,.5)):
        d=np.hypot(x-cx,(y-cy)*r.uniform(.8,1.2))/(s*q)+.17*n1+.05*fine;ring=np.maximum(ring,a*(np.exp(-((d-1)/.035)**2)+.35*ss(d,1.,.8)));fill=np.maximum(fill,ss(d,1.05,.6)*.6)
soot=np.zeros((H,W),'f4')
for cx in(-1.9,1.9):
    for cy in(1.45,4.75,7.45,10.55):soot=np.maximum(soot,np.exp(-(np.maximum(np.abs(x-cx)-.6,0)/.16)**2-((y-cy)/.17)**2)*ss(mid,-2,.6))
wallk=np.minimum(4-np.abs(x),np.minimum(y,12.5-y)).clip(0);mold=np.maximum(ss(N_(50,5,8)+2.*np.exp(-wallk/.18),1.3,2.8),.7*fill*ss(N_(26,4,9),.3,1.6))
peel=.22+.09*big+.40*fill*ss(mid,-1,1)+.12*np.exp(-wallk/.08)
save('ceil_m',np.dstack((np.clip(peel,0,1),np.clip(ring,0,1),np.clip(np.maximum(soot*.8,mold),0,1))),90);cv2.imwrite('ceil_prev.jpg',(np.dstack((np.clip(mold+soot,0,1),np.clip(ring,0,1),np.clip(peel,0,1)))*255).astype('u1')[::3,::3])
