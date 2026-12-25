"""render script"""
import sys,math,numpy as np,cv2
from scipy import ndimage as ND
from spec import P,ORDER
PR,SC,OUT=sys.argv[1:4]
def tear(n,side,t):
    t=np.asarray(t,'f4');r=np.random.default_rng(sum(map(ord,n+side)));o=0
    for a,l in((1.5,46),(.75,15),(.38,5.2),(.20,2.1)):p=r.uniform(0,6.28,3);o=o+a*(np.sin(t/l*6.28+p[0])+.6*np.sin(t/l*6.28*1.73+p[1])+.4*np.sin(t/l*6.28*2.9+p[2]))/2
    return np.clip(o+1.7,.0,6)
TEAR=dict(magazine='lb',note='t',receipt='t',label='b')
scan=cv2.imread(SC+'/Paper005_2K-JPG_Displacement.jpg',0).astype('f4')/255
SEED=dict(homework=11,paper2=12,magazine=23,rent=31,note=41,receipt=51,label=61)
CR=dict(homework=.5,paper2=.2,magazine=.75,rent=.7,note=.6,receipt=.8,label=.8)
sm=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def bend(p,o,n,A,r):
    """render script"""
    n=np.array(n,float);n/=np.hypot(*n);s=(p[...,:2]-np.array(o))@n;t=np.clip(s/r,0,A);e=np.clip(s-r*A,0,None);m=s>0;ns=np.where(m,r*np.sin(t)+e*np.cos(t),s);q=p.copy();q[...,:2]+=(ns-s)[...,None]*n;q[...,2]+=np.where(m,r*(1-np.cos(t))+e*np.sin(t),0);return q
def shape(n,d):
    w,h=d['w'],d['h'];nx,ny=round(w/d['d'])+1,round(h/d['d'])+1;u,v=np.meshgrid(np.linspace(0,w,nx),np.linspace(0,h,ny));T=TEAR.get(n,'')
    f=lambda x:np.clip(1-x/9,0,1)
    if 'l' in T:u=u+tear(n,'l',v)*f(u)
    if 'r' in T:u=u-tear(n,'r',v)*f(w-u)
    if 't' in T:v=v+tear(n,'t',u)*f(v)
    if 'b' in T:v=v-tear(n,'b',u)*f(h-v)
    uv=np.stack([u/w,1-v/h],-1);z=np.zeros_like(u);k=512/max(w,h);sd=SEED[n]
    q=cv2.warpAffine(scan,cv2.getRotationMatrix2D((1024,1024),37*sd%360,1.),(2048,2048),borderMode=cv2.BORDER_WRAP);q=cv2.resize(q,(512,512),interpolation=cv2.INTER_AREA);q=cv2.GaussianBlur(q,(0,0),3.*k)-cv2.GaussianBlur(q,(0,0),40*k);q/=np.percentile(np.abs(q),97);z+=CR[n]*ND.map_coordinates(q,[np.clip(v*k,0,511),np.clip(u*k,0,511)],order=1)
    B=[]
    for(x0,y0),(x1,y1),st,an in d['cre']:
        l=math.hypot(x1-x0,y1-y0);N=np.array([(y1-y0)/l,-(x1-x0)/l]);D=(u-x0)*N[0]+(v-y0)*N[1]
        if an>.14:
            if (D>0).mean()>.5:N=-N
            B.append(((x0,y0),N,an*2.9,2.2))
        else:z+=an*32*(1-np.exp(-(np.sqrt(D*D+.5)-.7)/32))
    r=np.random.default_rng(sd);ph=r.uniform(0,6.28,4);z+=.5*np.sin(u/w*4+ph[0]+v/h*2)+.35*np.sin(v/h*5+ph[1])
    if n=='homework':z=z*sm(8,70,np.hypot(u-13,v-9))*.8;B+=[((216,20),(.55,-.83),.45,60),((30,262),(-.7,.71),.55,40)]
    if n=='paper2':z*=.4;B+=[((190,262),(.75,.66),.35,60)]
    if n=='magazine':B+=[((160,30),(.62,-.78),.5,45),((26,140),(-.6,.8),.22,30)]
    if n=='rent':B+=[((130,190),(.62,.78),.55,45),((20,24),(-.7,-.7),.35,40)]
    if n=='note':B+=[((70,108),(.5,.86),.75,22)]
    if n=='receipt':B+=[((36,122),(.05,1),1.25,27)]
    if n=='label':B+=[((86,20),(.8,-.6),.6,26)]
    p=np.stack([u,v,z*0],-1)
    for o,N,A,rr in B:p=bend(p,o,N,A,rr)
    p[...,2]+=z;p[...,2]-=p[...,2].min();q=np.empty_like(p);q[...,0]=(p[...,0]-w/2)/1000;q[...,1]=(h/2-p[...,1])/1000;q[...,2]=p[...,2]/1000;return q,uv
def rot(r):
    cx,sx,cy,sy,cz,sz=[f(a) for a in r for f in(math.cos,math.sin)];return np.array([[cz,-sz,0],[sz,cz,0],[0,0,1]])@np.array([[cy,0,sy],[0,1,0],[-sy,0,cy]])@np.array([[1,0,0],[0,cx,-sx],[0,sx,cx]])
def normals(p):
    a=np.gradient(p,axis=1);b=np.gradient(p,axis=0);n=np.cross(b,a);n/=np.linalg.norm(n,axis=-1,keepdims=True);return n*np.sign(n[...,2:3].mean())

X0,Y0,NX,NY=.60,.14,840,500;top=np.zeros((NY,NX),'f4');pb=np.load(PR);xs,ys,H=pb['xs'],pb['ys'],pb['H']
def grid(H):
    gx,gy=np.meshgrid(X0+np.arange(NX)*.001,Y0+np.arange(NY)*.001);r=ND.map_coordinates(H,[(gy-ys[0])/(ys[1]-ys[0]),(gx-xs[0])/(xs[1]-xs[0])],order=0,mode='nearest');r[(gy<ys[0])|(gy>ys[-1])]=0;return r,gx,gy
R,gx,gy=grid(H);books=np.where((gx>.915)&(gx<1.145)&(gy>.435)&(R<.05),R,0);box=np.where((gx>1.15)&(gx<1.30)&(gy>.44)&(R<.03),R,0);small=np.where(R<.0125,R,0);SUP={n:small for n in ORDER};SUP['magazine']=np.maximum(books,small);SUP['rent']=np.maximum.reduce([box,small,np.where(gx<1.15,books,0)])
def samp(G,p):return ND.map_coordinates(G,[(p[...,1]-Y0)/.001,(p[...,0]-X0)/.001],order=1,mode='nearest')
def raster(p,t):
    q=p[:-1,:-1];s=[]
    for a in np.linspace(0,1,5):
        for b in np.linspace(0,1,5):s.append(p[:-1,:-1]*(1-a)*(1-b)+p[1:,:-1]*a*(1-b)+p[:-1,1:]*(1-a)*b+p[1:,1:]*a*b)
    s=np.concatenate([x.reshape(-1,3) for x in s]);G=np.zeros((NY,NX),'f4');i=np.clip(np.rint((s[:,1]-Y0)/.001).astype(int),0,NY-1);j=np.clip(np.rint((s[:,0]-X0)/.001).astype(int),0,NX-1);np.maximum.at(G,(i,j),s[:,2]+t);return G
disc=lambda r:np.hypot(*np.mgrid[-r:r+1,-r:r+1])<=r+.3
out={};world={}
def env(G,r=11):
    """render script"""
    a=cv2.dilate(G.astype('f4'),disc(r).astype('u1'));k=disc(r).astype('f4')*np.exp(-np.hypot(*np.mgrid[-r:r+1,-r:r+1])**2/(2*(r*.5)**2));return cv2.filter2D(a,-1,k/k.sum(),borderType=cv2.BORDER_REPLICATE)
for n in ORDER:
    for part in(['paper2','homework'] if n=='homework' else [n]):
        d=P[n] if part!='paper2' else dict(P[n],cre=P[n]['cre'][:1],d=3.4);b,uv=shape(part,d);M=rot(d['rot']);L=np.array(d['loc'],float)
        if part=='paper2':
            a=.013;c=np.array([13-d['w']/2,d['h']/2-9.5])/1000;q=b[...,:2]-c;b[...,0]=c[0]+q[...,0]*math.cos(a)-q[...,1]*math.sin(a);b[...,1]=c[1]+q[...,0]*math.sin(a)+q[...,1]*math.cos(a)
        flat=b.copy()
        if part=='homework':
            f2=out['paper2_flat'];G=raster(f2+[1.,.38,0],d['t']/1000);flat[...,2]+=samp(env(G+.0001*(G>0)),b+[1.,.38,0])
        S_=np.maximum(top,SUP.get(n,0));S_=np.where(S_>0,S_,0);wp=b@M.T+L;z0=wp[...,2].copy()
        E=env(S_)+.00012;low=np.minimum(samp(cv2.erode(E,disc(1).astype('u1')),wp),99);df=np.zeros((NY,NX),'f4');
        need=np.clip(np.maximum(E,0)[None][0],0,None);nd=np.clip(samp(E,wp)-z0,0,None)
        g=raster(np.dstack([wp[...,:2],nd]),0);lift=samp(env(g,14),wp)
        if n in('magazine','rent'):lift=np.maximum(lift,nd)
        else:lift=samp(E,wp)-L[2]
        b2=b.copy();b2[...,2]+=np.maximum(lift,nd)/M[2,2];wp=b2@M.T+L

        for _ in range(4):nd=np.clip(samp(cv2.dilate(S_.astype('f4'),disc(2).astype('u1')),wp)+.00008-wp[...,2],0,None);b2[...,2]+=nd/M[2,2];wp=b2@M.T+L
        out[part]=b2;out[part+'_uv']=uv;out[part+'_flat']=flat;world[part]=(M,L);top=np.maximum(top,raster(wp+normals(wp)*d['t']/1000,0));print(part,b2.shape,'世界z',(wp[...,2].min()*1000).round(2),(wp[...,2].max()*1000).round(1),'范围',wp.reshape(-1,3).min(0).round(3),wp.reshape(-1,3).max(0).round(3))

for i,n in enumerate(ORDER):
    parts=['homework'] if n=='homework' else [n]
    for q in parts:
        d=P[n];M,L=world[q];b=out[q];wp=b@M.T+L;dn=np.maximum(0,SUP.get(n,0))*np.ones((NY,NX));up=np.full((NY,NX),9.)
        for m in ORDER:
            for r in(['paper2','homework'] if m=='homework' else [m]):
                if r==q:continue
                w2=out[r]@world[r][0].T+world[r][1];G=raster(w2,0)
                if ORDER.index(m)<i or r=='paper2':dn=np.maximum(dn,raster(w2+normals(w2)*P[m]['t']/1000,0))
                else:up=np.where(G>0,np.minimum(up,G),up)
        u,v=out[q+'_uv'][...,0],1-out[q+'_uv'][...,1];co=np.maximum.reduce([sm(.62,1,u)*sm(.55,1,v),sm(.45,0,u)*sm(.6,1,v)*.7,sm(.6,1,u)*sm(.4,0,v)*.8]);a=.0045*co
        cd=wp[...,2]-samp(cv2.dilate(dn.astype('f4'),disc(3).astype('u1')),wp);cu=samp(cv2.erode(up.astype('f4'),disc(3).astype('u1')),wp)-wp[...,2]-d['t']/1000
        a=np.minimum(a,.7*np.clip(np.minimum(cd,cu),0,None));cl=.7*np.clip(np.minimum(cd,cu),0,None);a=np.minimum(ND.gaussian_filter(a,3),cl);w=b.copy();w[...,2]+=a;out[q+'_wind']=w;print(n,'风最大',(a.max()*1000).round(2),'mm')
np.savez_compressed(OUT,**{k:v.astype('f4') for k,v in out.items()})
