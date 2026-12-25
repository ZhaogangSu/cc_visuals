"""render script"""
import sys;sys.path.insert(0,'/root/w/shell')
from nz import *
P='/root/w/ext/shell/ph/'

Q='/home/user/vrcg/cluster/sets/tex13/concrete_floor_worn_001_';g_=lambda I:I if I.ndim==2 else I[...,0]
A=load(Q+'Diffuse.jpg');ra=cv2.resize(g_(load(Q+'Rough.jpg')),(2048,2048));dA=cv2.resize(g_(load(Q+'Displacement.jpg')),(2048,2048));print('底料',A.shape,lin(A).mean((0,1)),'粗糙',ra.mean(),ra.std(),'起伏',dA.std());save('floor_a_c',A,94);save('floor_a_h',np.dstack((dA,ra,ra)),95)

b=load(P+'damaged_concrete_floor/Diffuse_2k.jpg',None,True).mean(2);b/=blur(b,90);rb=load(P+'damaged_concrete_floor/Rough_2k.jpg');rb=rb if rb.ndim==2 else rb[...,0]
save('floor_b_d',np.dstack((np.clip(b*.5,0,1),np.clip(rb,0,1),cv2.resize(ra,(2048,2048)))),86);save('floor_b_n',load(P+'damaged_concrete_floor/nor_gl_2k.jpg'),88);import os;[os.path.exists('/root/w/shell/tx/'+f) and os.remove('/root/w/shell/tx/'+f) for f in('floor_a_n.webp',)]

M=.004;W,H=2100,4100;x0,y1=-4.2,13.2;Y,X=np.mgrid[0:H,0:W].astype('f4');U=x0+(X+.5)*M;V=y1-(Y+.5)*M
px=lambda x,y:np.array(((x-x0)/M,(y1-y)/M));r=np.random.default_rng(11)
big=fbm(H,W,500,6,.55,1);mid=fbm(H,W,120,6,.6,2);fine=fbm(H,W,20,4,.65,3)
room=(V>0)&(V<12.5)&(np.abs(U)<4);wall=np.where(V>0,np.minimum(np.minimum(4-np.abs(U),V),12.5-V),np.minimum(U-1.51,2.59-U)).clip(0,9)

def dist(poly):
    T=np.full((H,W),255,'u1')
    cv2.polylines(T,[np.round(np.array([px(*p) for p in poly])).astype(np.int32)],False,0,1);return cv2.distanceTransform(T,cv2.DIST_L2,5)*M
P1=[(2.05,-1.3),(2.05,.6),(1.98,1.6),(1.75,2.6),(1.05,3.6),(.70,4.6),(.62,6.2),(.50,7.6),(.1,8.8)];P2=[(.7,4.6),(1.35,5.4),(1.45,6.6),(1.2,7.8)];P3=[(.6,4.4),(-1.2,4.3),(-2.6,4.2),(-2.9,7.4)];P4=[(.3,8.4),(-1.0,9.4),(-1.2,11.0),(-.6,11.7)]
d=np.minimum(np.minimum(dist(P1),dist(P2)*1.35),np.minimum(dist(P3)*1.5,dist(P4)*1.4));d=d+.10*mid+.06*big;walk=ss(d,.92,.02)

low=.9*fbm(H,W,330,3,.45,21)+.45*fbm(H,W,120,3,.5,22);hgt=low-.8*walk
dip=np.zeros((H,W),'f4')
for x,y,rx,ry,a in((1.30,2.35,.34,.22,3.),(2.35,1.12,.20,.28,2.6),(.15,5.15,.42,.26,3.),(1.42,7.05,.25,.4,2.6),(-2.2,3.2,.5,.3,3),(-3.55,6.45,.34,.42,3.4),(2.25,-.62,.22,.30,2.4),(-1.55,8.9,.35,.3,2.5),(-.62,4.25,.3,.25,2.2)):dip+=a*np.exp(-(((U-x)/rx)**2+((V-y)/ry)**2)+.25*mid)
hgt-=dip

pid=np.zeros((H,W),'f4');pe=np.zeros((H,W),'f4');raise_=np.zeros((H,W),'f4')
def patch(pts,tone,up,jit,s):
    T=np.zeros((H,W),'u1');q=np.array([px(*p) for p in pts]);cv2.fillPoly(T,[np.round(q).astype(np.int32)],255);sd=(cv2.distanceTransform(T,cv2.DIST_L2,5)-cv2.distanceTransform(255-T,cv2.DIST_L2,5))*M+jit*fbm(H,W,60,5,.62,s);m=ss(sd,-.004,.004);pid[:]=pid*(1-m)+tone*m;pe[:]=np.maximum(pe,np.exp(-(sd/.010)**2));raise_[:]=np.maximum(raise_*(1-m),up*m)
patch([(-4.1,6.12),(-.95,6.05),(-.98,6.62),(-4.1,6.66)],.75,1.3,.010,31);patch([(-1.0,6.08),(-.55,6.1),(-.5,12.6),(-.98,12.6)],.70,1.,.012,32)
patch([(1.15,1.10),(1.88,1.02),(1.96,1.62),(1.52,1.80),(1.10,1.66)],-.8,1.6,.016,33);patch([(2.52,1.9),(3.2,1.84),(3.18,2.55),(2.6,2.62)],.55,1.2,.02,34);patch([(-.98,3.5),(-.12,3.55),(-.1,4.4),(-.95,4.42)],.9,1.8,.018,35);patch([(.75,3.02),(1.22,2.95),(1.33,3.36),(.9,3.5)],.6,1.4,.02,36);patch([(-2.6,1.6),(-1.7,1.5),(-1.6,2.3),(-2.5,2.45)],-.55,1.2,.02,37)

CR=np.zeros((H,W),'u1')
def crack(p,ang,L,wig,w=1,br=.0,s=0,depth=0):
    q=np.random.default_rng(s);p=np.array(p,float);step=.018;pts=[p.copy()];a=ang;n=int(L/step)
    for i in range(n):
        a+=q.normal(0,wig)-.05*(a-ang)+(q.normal(0,.7) if q.random()<.07 else 0);p=p+step*np.array((np.cos(a),np.sin(a)));pts.append(p.copy())
        if br and q.random()<br and depth<2:crack(p,a+q.choice((-1,1))*q.uniform(.5,1.2),L*q.uniform(.15,.5)*(1-i/n)+.08,wig*1.1,1,br*.7,int(q.integers(1e9)),depth+1)
    cv2.polylines(CR,[np.round(np.array([px(*t) for t in pts])*16).astype(np.int32)],False,255,w,cv2.LINE_8,4)
crack((2.50,.03),1.95,3.1,0.115,1,0.0165,41);crack((-.55,4.05),.25,3.2,0.085,1,0.0181,42);crack((-.55,3.85),-1.9,3.4,0.100,1,0.0165,43);crack((-.55,8.3),2.5,3.0,0.115,1,0.0165,44);crack((3.0,8.3),-2.6,3.6,0.085,1,0.0165,45);crack((1.55,.02),2.6,1.5,0.100,1,0.0165,46);crack((-4,2.2),.15,2.3,0.115,1,0.0198,47);crack((.6,12.5),-1.4,2.2,0.085,1,0.0165,48);crack((1.6,-.4),-1.2,1.2,0.100,1,0.0165,49);crack((1.34,1.75),.9,1.5,0.115,1,0.0297,50);crack((1.0,3.3),-.35,1.3,0.085,1,0.0264,51)
cd=cv2.distanceTransform(255-CR,cv2.DIST_L2,5)*M
J=np.abs(V-4.62-.0035*fbm(1,W,60,3,.6,53)[0][None,:]);J=np.where((np.abs(U)<4),J,9);J2=np.where((V>4.62)&(V<12.5),np.abs(U-1.78-.0035*fbm(H,1,60,3,.6,54)),9);joint=np.minimum(J,J2);cd=np.minimum(cd*np.exp(.35*mid),joint*.62);cd=np.where(pid>.2,np.maximum(cd,.02*ss(pid,.2,.5)+cd),cd)

wet=ss(dip+.35*low*-1+.22*mid,1.55,1.75);damp=ss(dip+.45*mid+.12*fine,.75,1.5)
drip=np.zeros((H,W),'f4')
for i in range(90):cv2.circle(drip,tuple(np.round(px(-3.4+r.normal(0,.25),6.35+r.normal(0,.12))).astype(int).tolist()) if i<30 else tuple(np.round(px(-1.05+r.normal(0,.03),r.uniform(.3,12))).astype(int).tolist()),int(r.integers(2,6)),float(r.uniform(.5,1)),-1)
damp=np.maximum(damp,blur(drip,1.2)*.9);water=wet

green=np.zeros((H,W),'f4')
for x,y,s,k in((1.30,.72,.16,1.),(2.45,2.12,.20,.9),(1.52,3.35,.24,1.),(2.78,2.72,.22,.9),(1.05,2.42,.13,1.),(-2.55,7.6,.34,1.),(-2.6,8.6,.28,.9),(-2.35,6.9,.2,1),(3.0,3.2,.2,.9),(-1.9,.95,.28,.8),(2.2,3.05,.15,1.)):
    q=np.hypot(U-x,V-y)/s+.42*mid+.16*fine;f=ss(q,1.05,.85);green=np.maximum(green,k*(f*.55+.45*np.exp(-((q-.92)/.10)**2)))
    for _ in range(26):cv2.circle(green,tuple(np.round(px(x+r.normal(0,s*1.3),y+r.normal(0,s*1.3))).astype(int).tolist()),int(r.lognormal(.6,.6))+1,float(k*r.uniform(.4,.9)),-1,cv2.LINE_AA)

mop=np.zeros((H,W),'f4')
for i in range(150):
    x,y=r.uniform(-3.4,3.4),r.uniform(.2,11.8);R=r.uniform(.7,1.4);t0=r.uniform(-.9,-.5)+r.choice((0,3.14));t=np.linspace(t0,t0+r.uniform(.8,1.5),40)+1.57;q=np.array([px(x+R*np.cos(k),y+R*np.sin(k)) for k in t]);w=int(r.uniform(.14,.24)/M);T=np.zeros((H,W),'f4')
    a=tuple(np.floor(q.min(0)-w-4).astype(int).clip(0));e=np.ceil(q.max(0)+w+4).astype(int);xs,ys=slice(a[0],min(W,e[0])),slice(a[1],min(H,e[1]))
    if xs.stop-xs.start<9 or ys.stop-ys.start<9:continue
    t_=np.full((ys.stop-ys.start,xs.stop-xs.start),255,'u1');cv2.polylines(t_,[np.round(q-np.array(a)).astype(np.int32)],False,0,1);D=cv2.distanceTransform(t_,cv2.DIST_L2,5)/w*2;an=np.arctan2(V[ys,xs]-y,U[ys,xs]-x);rr=np.hypot(U[ys,xs]-x,V[ys,xs]-y)
    st=np.interp(rr.ravel(),np.linspace(R-.3,R+.3,160),r.normal(0,1,160)).reshape(rr.shape).astype('f4');k=(ss(D,1.05,.85)*(.35+.3*st)+.9*np.exp(-((D-.97)/.045)**2))*r.uniform(.4,1);mop[ys,xs]=np.where(np.abs(k)>np.abs(mop[ys,xs]),k,mop[ys,xs]*.85+k*.4)
mop*=ss(mid+big,-1.6,.6)

gum=np.zeros((H,W),'f4')
for _ in range(95):
    s=r.random();p=P1[1:7][r.integers(6)];c=px(p[0]+r.normal(0,.42),p[1]+r.normal(0,.5));cv2.ellipse(gum,(tuple(c.tolist()),(float(r.uniform(3,7)),float(r.uniform(3,7))),float(r.uniform(0,180))),float(r.uniform(.6,1)),-1,cv2.LINE_AA)
drag=np.zeros((H,W),'f4')
for _ in range(60):
    c=np.array((r.uniform(.6,3.1),r.uniform(.4,4.3))) if r.random()<.6 else np.array((r.uniform(-3,3),r.uniform(.4,11)));a=r.uniform(0,3.14);L_=r.uniform(.2,.9);u=np.array((np.cos(a),np.sin(a)));v=np.array((-u[1],u[0]))
    for o in np.r_[0,r.uniform(-.17,.17,r.integers(1,5))]:cv2.line(drag,tuple(np.round(px(*(c+v*o))).astype(int).tolist()),tuple(np.round(px(*(c+v*o+u*L_*r.uniform(.6,1)))).astype(int).tolist()),float(r.uniform(.3,1)),int(r.integers(1,4)),cv2.LINE_AA)
drag=blur(drag,.7)*ss(fine,-1.2,.6)

foot=np.exp(-wall/(.055+.03*np.clip(mid,-1,2)))*ss(big+mid,-2.2,.3);foot=np.maximum(foot,.6*np.exp(-wall/.20)*ss(mid,-.5,1.2))
grime=np.clip(walk*(.60+.17*mid+.07*fine+.10*big)+.5*foot+.35*ss(mid*.6+big,.4,1.8),0,1)
tone=np.clip(.5+.13*big+.09*mid+.20*pid,0,1)
print('水占',water[room].mean(),'潮',damp[room].mean())
save('floor_m1',np.dstack((grime,np.clip(cd/.03,0,1),np.maximum(damp*.5,.5*damp+.5*water))),90)
save('floor_m2',np.dstack((tone,np.clip(green,0,1),np.clip(.35+.4*mop,0,1))),88)
save('floor_m3',np.dstack((np.clip(np.maximum(gum,.0),0,1),np.clip(drag,0,1),np.clip(np.maximum(foot,pe*.6),0,1))),86)
crk=ss(cd,.012,.0)
h=hgt+raise_-1.2*crk*ss(big+mid,-1,.8);h=np.where(water>.5,np.minimum(h,-1.),h);h=h-np.percentile(h,99.5);h=np.clip(h,-7.5,0);save('floor_h',cv2.resize(blur(h,1.)/7.5+1,(1400,2734),interpolation=cv2.INTER_AREA),95);print('高低',h.min(),h.mean())
v=np.dstack((tone,grime,damp*.5+water*.5));k=np.dstack((np.clip(cd/.03,0,1),green,np.clip(.35+.4*mop,0,1)));k2=np.dstack((gum,drag,np.maximum(foot,pe)))
cv2.imwrite('/root/w/shell/floor_prev.jpg',cv2.resize(np.hstack([(np.clip(q,0,1)*255).astype('u1')[:,:,::-1] for q in(v,k,k2)]),None,fx=.36,fy=.36,interpolation=cv2.INTER_AREA))
