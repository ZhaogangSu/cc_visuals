"""render script"""
import sys,os,numpy as np,cv2
IN,OUT=sys.argv[1:3];os.makedirs(OUT,exist_ok=True)
def nz(w,h,cell,seed,octv=3,ax=1.):
    r=np.random.default_rng(seed);o=np.zeros((h,w),'f4');a=1.;t=0
    for i in range(octv):
        c=max(1.2,cell/2**i);g=r.random((int(h/c*ax)+3,int(w/c/ax)+3)).astype('f4');o+=a*cv2.resize(g,(w,h),interpolation=cv2.INTER_CUBIC);t+=a;a*=.55
    o/=t;return np.clip((o-o.mean())/(o.std()*4)+.5,0,1)
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def warp(a,dx,dy):
    h,w=a.shape[:2];X,Y=np.meshgrid(np.arange(w,dtype='f4'),np.arange(h,dtype='f4'));return cv2.remap(a,X+dx.astype('f4'),Y+dy.astype('f4'),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
def do(n,mm,seed,wax,over,torn=()):
    a=cv2.imread(f'{IN}/pp_{n}.jpg').astype('f4')/255;h,w=a.shape[:2];k=w/mm;B,G,R=a[...,0],a[...,1],a[...,2]
    ink=ss(.16,.34,R-np.maximum(G,B));ink=cv2.GaussianBlur(ink,(0,0),.05*k)
    keep=1-cv2.dilate((ink>.04).astype('f4'),np.ones((3,3)),iterations=max(2,int(.12*k)))
    s=1.1*k;d=cv2.GaussianBlur(keep,(0,0),s)+1e-4;un=cv2.GaussianBlur(a*keep[...,None],(0,0),s)/d[...,None]
    un=np.clip(un*(1+.10*(nz(w,h,.35*k,seed,2)-.5))[...,None],0,1)

    j=.42*k;dx,dy=j*(nz(w,h,7*k,seed+1)-.5)*2+.16*k*(nz(w,h,.6*k,seed+2)-.5)*2,j*(nz(w,h,7*k,seed+3)-.5)*2+.16*k*(nz(w,h,.6*k,seed+4)-.5)*2
    m=warp(ink,dx,dy);dist=cv2.distanceTransform((m>.5).astype('u1'),cv2.DIST_L2,5)/k
    grain=nz(w,h,.30*k,seed+5,3);fib=nz(w,h,.55*k,seed+6,2,2.2);pres=nz(w,h,16*k,seed+7,3);skip=nz(w,h,3.2*k,seed+8,3,.45)
    if wax:cov=ss(.30,.62,grain*.62+fib*.38+(pres-.5)*.55+.21)*(1-.8*ss(.70,.84,skip));cov=np.maximum(cov,.22)
    else:cov=ss(.22,.50,grain*.5+fib*.3+pres*.40+.06)*(1-.9*ss(.68,.78,skip))
    cov*=m*(.62+.38*ss(0,.35,dist));dark=np.clip(pres*1.2-.2,0,1)
    al=cov*.93

    if over:
        q=warp(ink,over*k*(.75+1.1*(nz(w,h,19*k,seed+11)-.5)*2),-over*k*(.5+1.2*(nz(w,h,19*k,seed+12)-.5)*2));dq=cv2.distanceTransform((q>.5).astype('u1'),cv2.DIST_L2,5)/k
        core=ss(.10,.30,dq)*ss(.36,.52,nz(w,h,24*k,seed+13,2))*ss(.20,.50,nz(w,h,.35*k,seed+14,2)*.55+nz(w,h,2.5*k,seed+15,2)*.45);al=1-(1-al)*(1-.72*core)
    col=np.stack([.115+.05*(1-dark),.075+.05*(1-dark),.60+.16*(1-dark)],-1);lum=un.mean(-1,keepdims=True)
    c=un*(1-al[...,None])+al[...,None]*col*(.92+.14*np.clip(lum,0,1))
    o=a*(1-ss(0,.02,cv2.dilate(ink,np.ones((3,3)),iterations=max(2,int(.12*k))))[...,None])+0;mk=ss(0,.02,cv2.dilate(np.maximum(ink,m),np.ones((3,3)),iterations=max(2,int(.12*k))));mk=cv2.GaussianBlur(mk,(0,0),.06*k)
    o=a*(1-mk[...,None])+c*mk[...,None];o=o*(1-al[...,None]*(1-mk[...,None]))+al[...,None]*(1-mk[...,None])*col*.9
    X,Y=np.meshgrid(np.arange(w,dtype='f4')/k,np.arange(h,dtype='f4')/k);H_=h/k;tm=np.zeros((h,w),'f4')
    for i,(sd,dp) in enumerate(torn):
        e=dict(l=X,r=mm-X,t=Y,b=H_-Y)[sd];u=Y if sd in'lr' else X;r=np.random.default_rng(seed+50+i);L=H_ if sd in'lr' else mm
        x=np.linspace(0,L,400);p=.10+np.interp(x,np.linspace(0,L,9),r.random(9)**2.4)*.95+np.interp(x,np.linspace(0,L,40),r.random(40)**2)*.45;b=np.interp(u.ravel(),x,p).reshape(u.shape)*dp
        b=b+(nz(w,h,1.6*k,seed+60+i,4)-.5)*1.5+(nz(w,h,.35*k,seed+70+i,2)-.5)*.7;tm=np.maximum(tm,ss(.12,-.12,e-b))
    if len(torn):
        fb=.84+.13*(nz(w,h,.13*k,seed+80,2,1.6)-.5)+.09*(nz(w,h,2.4*k,seed+81,3)-.5);lip=np.clip(cv2.GaussianBlur(tm,(0,0),.25*k)-tm,0,1);o=o*(1-.45*lip[...,None])*(1-tm[...,None])+tm[...,None]*np.stack([fb*.90,fb*.965,fb],-1)
    cv2.imwrite(f'{OUT}/{n}.jpg',(np.clip(o,0,1)*255).astype('u1'),[1,87,3,1])
    d=cv2.imread(f'{IN}/pp_{n}_d.jpg').astype('f4')/255;z=(d.shape[1],d.shape[0]);S=lambda x:cv2.resize(x.astype('f4'),z,interpolation=cv2.INTER_AREA)
    press=cv2.GaussianBlur(ss(.05,.5,dist)*m,(0,0),.12*k);d[...,2]=np.clip(d[...,2]-.20*S(press)+.10*S(cv2.GaussianBlur(m,(0,0),.5*k)-m).clip(0)+.10*S(al*grain)*wax+.22*S(tm*(nz(w,h,.3*k,seed+90,2)-.3)),0,1);d[...,1]=np.clip(d[...,1]*(1-S(al)*.35)+S(al)*.35*.42+.12*S(tm),0,1)
    cv2.imwrite(f'{OUT}/{n}_d.jpg',(d*255).astype('u1'),[1,88]);print(n,[os.path.getsize(f'{OUT}/{n}{x}.jpg')//1000 for x in('','_d')])
do('magazine',202,300,1,.8,(('l',7.),('b',5.5)))
do('homework',215.9,400,0,.45)
do('rent',165.1,500,0,.6,(('t',2.6),))
