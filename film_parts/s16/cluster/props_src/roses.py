"""render script"""
import sys,os,math,random
import numpy as np
SEED=16

LID=dict(half_w=.3265,half_l=1.0265,rise=.1235,pw=2.5,pl=8.0,lip_w=.348,lip_drop=.1416,wall=.30,
    x=(0,.05,.1,.15,.2,.225,.25,.265,.28,.29,.3,.305,.31,.315,.32,.325,.33,.335,.34,.343,.345,.347,.348),
    drop=(0,.0012,.0064,.0177,.0363,.0487,.0634,.0733,.0841,.0918,.1018,.1083,.1142,.1188,.1218,.1232,.1281,.1299,.1305,.1315,.1331,.1365,.1416))
def lid_z(x,y):
    """render script"""
    x,y=np.abs(np.asarray(x,float)),np.abs(np.asarray(y,float));L=LID;d=np.interp(x,L['x'],L['drop']);g=d/L['rise']
    z=-L['rise']*(1-(1-np.clip(g,0,1))*(1-np.clip(y/L['half_l'],0,1)**L['pl']))-np.clip(d-L['rise'],0,None)
    return np.where(x>L['lip_w'],np.maximum(-L['lip_drop']-(x-L['lip_w'])*200,-L['wall']),z)
def _lid0(x,y):
    x,y=np.abs(np.asarray(x,float)),np.abs(np.asarray(y,float));L=LID;return -L['rise']*(1-(1-np.clip(x/L['half_w'],0,1)**L['pw'])*(1-np.clip(y/L['half_l'],0,1)**L['pl']))
def lid_n(x,y):
    e=1e-3;gx=(_lid0(x+e,y)-_lid0(x-e,y))/(2*e);gy=(_lid0(x,y+e)-_lid0(x,y-e))/(2*e);n=np.array([-float(gx),-float(gy),1.]);return n/np.linalg.norm(n)
FOOT_L,FOOT_S,SQ=.700,.368,2.5
_xs=np.linspace(0,LID['half_w'],400);_ar=np.concatenate([[0],np.cumsum(np.hypot(np.diff(_xs),np.diff(_lid0(_xs,0))))])
def arc_x(s):
    a=abs(s);return math.copysign(float(np.interp(a,_ar,_xs))+max(0,a-_ar[-1])*.35,s)

DW,DL,DH=.322,.672,.232
def _hw(y):return DW*(1-np.clip(np.abs(y)/(DL+.02),0,1)**3)**(1/3)
def _hl(y):return (1-np.clip(np.abs(y)/(DL+.04),0,1)**2.8)**.8
def _h0(u):u=np.clip(np.abs(u),0,1);return np.clip(-.118+(DH+.118)*(1-u**2.2)**.65-lid_z(DW*u,0.),0,None)
def dome_h(x,y):x,y=np.asarray(x,float),np.asarray(y,float);return np.where(np.abs(x)<_hw(y),_hl(y)*_h0(x/np.maximum(_hw(y),1e-6)),0.)
def dome_z(x,y):return lid_z(x,y)+dome_h(x,y)
_du=1-np.linspace(1,0,1500)**2;_da=np.concatenate([[0],np.cumsum(np.hypot(np.diff(_du*DW),np.diff(_h0(_du)+lid_z(DW*_du,0.))))]);DARC=_da[-1];_da=_da/DARC
def dome_p(a,b):
    a,b=np.asarray(a,float),np.asarray(b,float);u=np.interp(np.abs(a),_da,_du);x=np.sign(a)*u*_hw(b);return np.stack([x,b+0*x,lid_z(x,b)+_hl(b)*_h0(u)],-1)
def dome_n(a,b,e=.012):
    a=np.clip(a,-1+e,1-e);b=np.clip(b,-DL+.01,DL-.01);n=np.cross(dome_p(a+e,b)-dome_p(a-e,b),dome_p(a,b+e)-dome_p(a,b-e));return n/np.linalg.norm(n,axis=-1,keepdims=True)
def dome_nx(x,y):
    u=min(1,abs(x)/max(float(_hw(y)),1e-6));return dome_n(math.copysign(float(np.interp(u,_du,_da)),x),y)

HERE=os.path.dirname(os.path.abspath(__file__));CACHE=os.environ.get('ROSES_CACHE','/tmp/claude-0/s/699048791991/scratchpad/ph/roses')
def tex_petal(p,N=2048):
    """render script"""
    from PIL import Image,ImageDraw,ImageFilter
    out=np.zeros((2*N,2*N,3),np.uint8)
    def noise(R,k,oct=4,ax=1.):
        a=np.zeros((N,N),np.float32);w=1;t=0
        for o in range(oct):
            m=Image.fromarray(R.random((max(2,int(k*2**o)),max(2,int(k*ax*2**o)))).astype(np.float32)).resize((N,N),Image.BICUBIC);a+=np.asarray(m)*w;t+=w;w*=.55
        return a/t
    yy,xx=np.mgrid[0:N,0:N].astype(np.float32);X=xx/N*2-1;Y=1-yy/N*2;rho=np.hypot(X,Y)
    px=lambda P:[((x+1)/2*N,(1-y)/2*N) for x,y in P]
    for c in range(4):
        R=np.random.default_rng(900+c);V=Image.new('L',(N,N),0);D=ImageDraw.Draw(V);t=np.linspace(0,1,40)
        def vein(a,t0,a0,w0,dep):
            wob=R.normal(0,.012,4);s=t0+(1-t0)*t;al=a0+(a-a0)*((s-t0)/(1-t0))**1.3
            r=2.0*s;P=[]
            for si,ai in zip(s,al):
                e=np.array([math.sin(ai),math.cos(ai)]);b=np.array([0,-1.]);k=si**1.05;q=b*(1-k)+e*k*.985;q+=np.array([math.cos(ai)*.18*math.sin(math.pi*si)*np.sign(ai)*min(1,abs(ai)),0]);q[0]+=wob[0]*math.sin(si*9+wob[1]*300)+wob[2]*math.sin(si*21);P.append(q)
            Q=px(P)
            for i in range(len(Q)-1):D.line([Q[i],Q[i+1]],fill=int(235-110*s[i]-28*dep),width=max(1,round((w0*(1-.72*s[i])))))
            if dep<4:
                for _ in range(2 if dep<2 else 1):
                    if R.random()<.92:
                        u=R.uniform(.22,.62) if dep==0 else R.uniform(.35,.85);tb=t0+(1-t0)*u;ab=float(np.interp(tb,s,al));vein(ab+R.choice([-1,1])*R.uniform(.10,.24),tb,ab,w0*.72,dep+1)
        for a in np.linspace(-2.05,2.05,13):vein(a+R.normal(0,.05),0,a*.55,10 if abs(a)<.2 else 8,0)
        for _ in range(420):
            a=R.uniform(-2,2);k=R.uniform(.35,.97);q=np.array([math.sin(a)*k,-(1-k)+math.cos(a)*k]);d=R.uniform(-.045,.045);D.line(px([q,q+[.04,d]]),fill=70,width=2)
        v=np.asarray(V.filter(ImageFilter.GaussianBlur(1.6)),np.float32)/255*.75+np.asarray(V.filter(ImageFilter.GaussianBlur(6)),np.float32)/255*.55

        amt=(.25,.5,.9,1.5)[c];nz=noise(R,14);n2=noise(R,60,3);b=np.clip((rho-(.972-.05*amt*(nz-.35)))/.02,0,1)*np.clip((nz-.44)*6,0,1)*min(1,amt)
        for _ in range((2,6,14,20)[c]):
            a=R.uniform(-1.9,1.9);k=R.uniform(.4,1)**.5;q=(math.sin(a)*k,math.cos(a)*k);rr=R.uniform(.004,.018)*(1.6 if c>1 else 1);d=np.hypot((X-q[0])*R.uniform(.7,1.4),Y-q[1])/rr;b=np.maximum(b,np.clip(1.4-d-(n2-.5)*2,0,1)*R.uniform(.25,.85))
        for _ in range((0,1,3,4)[c]):
            a=R.uniform(-1.6,1.6);k=R.uniform(.45,.95);q=(math.sin(a)*k,math.cos(a)*k);rr=R.uniform(.08,.2);d=np.hypot((X-q[0])*R.uniform(.6,1.6),(Y-q[1])*R.uniform(.6,1.6))/rr;b=np.maximum(b,np.clip((1.15-d-(nz-.5)*2.4)*2.5,0,1)*R.uniform(.16,.34)*(.6+.8*n2))

        K=Image.new('L',(N,N),128);D2=ImageDraw.Draw(K)
        for _ in range((5,9,14,18)[c]):
            a=R.uniform(-2,2);k=R.uniform(.3,1);p0=np.array([math.sin(a)*k,math.cos(a)*k]);an=R.uniform(0,6.28);ln=R.uniform(.08,.45);P=[p0+np.array([math.cos(an+u*R.normal(0,.3)),math.sin(an+u*.5)])*ln*u for u in np.linspace(0,1,14)];D2.line(px(P),fill=int(R.choice([70,86,170,186])),width=int(R.integers(3,8)))
        kr=np.asarray(K.filter(ImageFilter.GaussianBlur(4)),np.float32)/255+(noise(R,26,4,1)-.5)*.34+(noise(R,8,3,6)-.5)*.30
        i,j=(c//2)*N,(c%2)*N;out[i:i+N,j:j+N]=(np.clip(np.stack([v,b,kr],-1),0,1)*255).astype(np.uint8)
    Image.fromarray(out).save(p,quality=93,subsampling=0)
def fetch(a):
    import zipfile,urllib.request
    z=f'{CACHE}/{a}_2K-JPG.zip'
    if not os.path.exists(z):
        r=urllib.request.Request(f'https://ambientcg.com/get?file={a}_2K-JPG.zip',headers={'User-Agent':'generic-client'});open(z,'wb').write(urllib.request.urlopen(r).read())
    Z=zipfile.ZipFile(z);import io;from PIL import Image
    g=lambda k:Image.open(io.BytesIO(Z.read([n for n in Z.namelist() if n.endswith(f'_{k}.jpg')][0])))
    return g('Color').convert('RGB'),g('Opacity').convert('L'),g('Displacement').convert('L')
def tex_leaf(p):
    """render script"""
    from PIL import Image
    from collections import deque
    A=np.zeros((2048,2048,4),np.uint8);edges=[];k=0
    for name in('LeafSet024','LeafSet022'):
        C,O,H=fetch(name);m=np.asarray(O.resize(C.size))>128;C,H=np.asarray(C),np.asarray(H.resize(C.size));s=8;lo=m[::s,::s];lab=np.zeros(lo.shape,int);n=0;box=[]
        for i,j in zip(*np.nonzero(lo)):
            if lab[i,j]:continue
            n+=1;q=deque([(i,j)]);lab[i,j]=n;pts=[]
            while q:
                a,b=q.popleft();pts.append((a,b))
                for da,db in((1,0),(-1,0),(0,1),(0,-1)):
                    u,w=a+da,b+db
                    if 0<=u<lo.shape[0] and 0<=w<lo.shape[1] and lo[u,w] and not lab[u,w]:lab[u,w]=n;q.append((u,w))
            P=np.array(pts)
            if len(P)>400:box.append((P.min(0)*s,P.max(0)*s+s,n))
        pick=[0,1,2,4] if name=='LeafSet024' else [1,2,4,0];box.sort(key=lambda b:(round(b[0][0]/300),b[0][1]))
        for t in pick:
            (i0,j0),(i1,j1),n=box[t%len(box)];mm=m[i0:i1,j0:j1]
            c=Image.fromarray(np.dstack([C[i0:i1,j0:j1],H[i0:i1,j0:j1]])).resize((480,1000),Image.LANCZOS);mk=np.asarray(Image.fromarray((mm*255).astype(np.uint8)).resize((480,1000)))>128
            c=np.asarray(c).copy();E=[]
            for r in range(1000):
                w=np.nonzero(mk[r])[0]
                if len(w):E.append((w[0],w[-1]));c[r,:w[0]+2]=c[r,min(479,w[0]+3)];c[r,w[-1]-1:]=c[r,max(0,w[-1]-3)]
                else:E.append((240,240))
            x,y=(k%4)*512+16,(k//4)*1024+12;A[y:y+1000,x:x+480]=c;edges.append((np.array(E,float),(i1-i0)/(j1-j0)));k+=1
    Image.fromarray(A[...,:3]).save(p,quality=93,subsampling=0);Image.fromarray(A[...,3]).save(p.replace('.jpg','_h.jpg'),quality=92);np.savez(p.replace('.jpg','.npz'),e=np.stack([e[0] for e in edges]),a=[e[1] for e in edges])

def grid_faces(nv,nu,off=0,wrap=False):
    i,j=np.meshgrid(np.arange(nv-1),np.arange(nu if wrap else nu-1),indexing='ij');a=i*nu+j;b=i*nu+(j+1)%nu;return np.stack([a,b,b+nu,a+nu],-1).reshape(-1,4)+off
class Acc:
    def __init__(s):s.V=[];s.F=[];s.M=[];s.D=[];s.n=0
    def add(s,V,F,m=0,D=None):
        V=np.asarray(V,float).reshape(-1,3);F=np.asarray(F).reshape(-1,4);s.V.append(V);s.F.append(F+s.n);s.M.append(np.full(len(F),m));D=np.zeros((len(V),4)) if D is None else np.broadcast_to(np.asarray(D,float),(len(V),4));s.D.append(D);s.n+=len(V)
    def xf(s,A,M,m=None):
        V=np.concatenate(A.V)@M[:3,:3].T+M[:3,3];s.V.append(V);s.F.append(np.concatenate(A.F)+s.n);s.M.append(np.concatenate(A.M));s.D.append(np.concatenate(A.D));s.n+=len(V)
    def verts(s):return np.concatenate(s.V)
    def mesh(s,name,mats):
        import bpy
        V=np.round(np.concatenate(s.V)*2**18)/2**18;F=np.concatenate(s.F).astype(np.int32);me=bpy.data.meshes.new(name);me.vertices.add(len(V));me.vertices.foreach_set('co',V.astype(np.float32).ravel())
        me.loops.add(F.size);me.loops.foreach_set('vertex_index',F.ravel());me.polygons.add(len(F));me.polygons.foreach_set('loop_start',np.arange(0,F.size,4,dtype=np.int32));me.polygons.foreach_set('material_index',np.concatenate(s.M).astype(np.int32))
        at=me.attributes.new('pd','FLOAT_COLOR','POINT');at.data.foreach_set('color',(np.round(np.concatenate(s.D)*4096)/4096).astype(np.float32).ravel())
        for m in mats:me.materials.append(m)
        me.update(calc_edges=True);me.shade_smooth();return me
def T(loc=(0,0,0),R=None,s=1.):M=np.eye(4);M[:3,:3]=(np.eye(3) if R is None else R)*np.asarray(s,float);M[:3,3]=loc;return M
def rot(ax,a):
    c,s=math.cos(a),math.sin(a);return np.array({'x':[[1,0,0],[0,c,-s],[0,s,c]],'y':[[c,0,s],[0,1,0],[-s,0,c]],'z':[[c,-s,0],[s,c,0],[0,0,1]]}[ax],float)
def frame(d,up=(0,0,1),ax='z'):
    d=np.asarray(d,float);d=d/np.linalg.norm(d);u=np.asarray(up,float);x=np.cross(u,d)
    if np.linalg.norm(x)<1e-4:x=np.cross([0,1,0],d)
    x/=np.linalg.norm(x);y=np.cross(d,x);return np.column_stack([x,y,d]) if ax=='z' else np.column_stack([x,d,np.cross(x,d)])
def cat(P,k=6):
    P=np.asarray(P,float);Q=np.vstack([2*P[0]-P[1],P,2*P[-1]-P[-2]]);o=[]
    for i in range(1,len(Q)-2):
        for t in np.linspace(0,1,k,endpoint=False):a,b,c,d=Q[i-1:i+3];o.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return np.array(o+[P[-1]])
def tube(P,r,k=8,sq=None):
    P=np.asarray(P,float);n=len(P);r=np.broadcast_to(np.asarray(r,float),(n,));t=np.gradient(P,axis=0);t/=np.linalg.norm(t,axis=1)[:,None]+1e-12;u=np.cross(t[0],[.31,.2,.93]);V=[];a=np.arange(k)/k*2*math.pi
    for i in range(n):u=u-t[i]*(u@t[i]);u/=np.linalg.norm(u);w=np.cross(t[i],u);V.append(P[i]+r[i]*(np.cos(a)[:,None]*u+np.sin(a)[:,None]*w))
    return np.concatenate(V),grid_faces(n,k,0,True)
def blur(a,wrap0=False):
    p=np.pad(a,1,mode='edge')
    if wrap0:p[0]=np.concatenate([a[-1:1:-1][:0],p[-2]]) if False else p[-2];p[-1]=p[1]
    return (p[:-2,1:-1]+p[2:,1:-1]+p[1:-1,:-2]+p[1:-1,2:]+2*a)/6

def disc(nu,nv):
    u=np.linspace(-1,1,nu);v=np.linspace(-1,1,nv);u=np.sign(u)*np.abs(u)**.92;v=np.where(v>0,np.abs(v)**.85,v);U,V=np.meshgrid(u,v);return U*np.sqrt(1-V*V/2),V*np.sqrt(1-U*U/2)
def flat(X,Y,L,W,tip,shoulder):
    k=np.clip((Y+1)/2,0,1.2);return W/2*X*(1-.42*np.clip(1-k,0,1)**1.4)*(1+shoulder*np.exp(-((k-.72)/.2)**2)),L*(k+tip*np.exp(-(X/.17)**2)*np.clip(k,0,1)**8)
class Petal: pass
def petal_flat(q,R,nu,nv):
    """render script"""
    X,Y=disc(nu,nv);rho=np.hypot(X,Y);al=np.arctan2(X,Y);rr=np.maximum(rho,1e-6);sh=q.get('sh',0.)

    ed=1+(.035+.075*q['wave'])*(np.sin(al*3+R.uniform(0,6))*.5+np.sin(al*7+R.uniform(0,6))*.3+np.sin(al*13+R.uniform(0,6))*.16)
    for _ in range(q['nick']):
        a0=R.uniform(-1.5,1.5);ed-=R.uniform(.03,.10)*np.clip(1-np.abs(al-a0)/R.uniform(.05,.09),0,1)
    k=1+(ed-1)*rho**4;x,y=flat(X*k,Y*k,q['L'],q['W'],q['tip'],sh);bx,by=flat(X/rr*ed,Y/rr*ed,q['L'],q['W'],q['tip'],sh)
    A=np.radians(q['A'][0])*np.exp(-((al+.85+q['ph'][0])/.55)**2)+np.radians(q['A'][1])*np.exp(-(al/.38)**2)+np.radians(q['A'][2])*np.exp(-((al-.85+q['ph'][1])/.55)**2)
    d=np.hypot(bx-x,by-y);dx,dy=bx,by-q['L']/2;dn=np.hypot(dx,dy)+1e-9;dx,dy=dx/dn,dy/dn;D=np.minimum(q['D']*(1+.3*np.sin(al*2.3+q['ph'][0]*9)),.80*np.hypot(bx,by-q['L']/2));s=np.clip(D-d,0,None);h=np.zeros_like(x);c=np.zeros_like(x)
    for i in range(18):a=A*(((i+.5)/18*s)/D)**1.7;c+=np.cos(a)*s/18;h+=np.sin(a)*s/18
    x=x+dx*(c-s);y=y+dy*(c-s)
    e=np.clip((rho-.35)/.65,0,1)
    for f,a in((2.1,.0020),(4.3,.0013),(8.7,.0004)):h+=q['wave']*a*np.sin(al*f*(1+.2*R.random())+R.uniform(0,6.28))*e**2.2
    for _ in range(q['dent']):
        a0,k0=R.uniform(-2,2),R.uniform(.2,.9);w=R.uniform(.10,.28);ox,oy=math.sin(a0)*k0,math.cos(a0)*k0;an=R.uniform(0,3.14);u=(X-ox)*math.cos(an)+(Y-oy)*math.sin(an);v=-(X-ox)*math.sin(an)+(Y-oy)*math.cos(an);h+=R.choice([-1,1])*R.uniform(.0003,.0010)*np.exp(-(u/w)**2-(v/w/2.6)**2)
    h+=.00035*np.cos(x/q['W']*2*3.1)*np.clip(1-Y,0,1.4)
    return X,Y,x,y,h
def petal_cup(x,y,h,L,prof,r0,z0,Rk,rcmax,tw=0.):
    """render script"""
    t=np.linspace(0,1.12,60);ph=prof(np.clip(t,0,1.12));ds=t[1]*L;r=r0+np.concatenate([[0],np.cumsum(np.sin((ph[1:]+ph[:-1])/2)*ds)]);z=z0+np.concatenate([[0],np.cumsum(np.cos((ph[1:]+ph[:-1])/2)*ds)])
    yt=y/L;pr=np.interp(yt,t,ph);pr_=np.interp(yt,t,r);pz=np.interp(yt,t,z);rc=np.clip(np.maximum(pr_,.0022)/np.clip(np.cos(pr),.2,1)*Rk,.0022,rcmax);th=np.clip(x/rc,-3.0,3.0);lat=rc*np.sin(th)*np.where(np.abs(x/rc)>3,1,1);ins=rc*(1-np.cos(th))
    nr,nz=np.cos(pr),-np.sin(pr);hx=h*np.cos(th);lat=lat+h*np.sin(th);rad=np.maximum(pr_,.0005)+nr*(hx-ins)+tw*th;zz=pz+nz*(hx-ins)
    return np.stack([rad,lat,zz],-1)
def rim(P,nu,nv,D):
    """render script"""
    du=np.gradient(P,axis=1);dv=np.gradient(P,axis=0);N=np.cross(dv,du);N/=np.linalg.norm(N,axis=-1)[...,None]+1e-12;k0=int(nv*.30)
    ij=[(j,0) for j in range(k0,nv)]+[(nv-1,i) for i in range(1,nu)]+[(j,nu-1) for j in range(nv-2,k0-1,-1)];inn=[(j,1) for j in range(k0,nv-1)]+[(nv-2,1)]+[(nv-2,i) for i in range(1,nu-1)]+[(nv-2,nu-2)]+[(j,nu-2) for j in range(nv-2,k0-1,-1)]
    a=np.array(ij);b=np.array(inn);M=P[a[:,0],a[:,1]];I=P[b[:,0],b[:,1]]-M;I/=np.linalg.norm(I,axis=1)[:,None]+1e-9;n=N[a[:,0],a[:,1]];n=-n if True else n
    idx=a[:,0]*nu+a[:,1];rg=[M+I*.00004+n*.00010,M+I*.00016+n*.00018,M+I*.0009+n*.00007];return idx,rg,D[a[:,0],a[:,1]]
def add_petal(A,P,X,Y,f,cell,lip=True,mat=0):
    nv,nu,_=P.shape;D=np.stack([(X+1)/2,(Y+1)/2,np.full_like(X,f),np.full_like(X,cell)],-1);V=P.reshape(-1,3);F=[grid_faces(nv,nu)[:,::-1]];Vs=[V];Ds=[D.reshape(-1,4)]
    if lip:
        idx,rg,dd=rim(P,nu,nv,D);m=len(idx);prev=idx;n=len(V)
        for g in rg:cur=np.arange(n,n+m);F.append(np.stack([prev[:-1],prev[1:],cur[1:],cur[:-1]],-1));Vs.append(g);Ds.append(dd);prev=cur;n+=m
    A.add(np.concatenate(Vs),np.concatenate(F),mat,np.concatenate(Ds))
def rotz(P,a):c,s=math.cos(a),math.sin(a);return np.stack([P[...,0]*c-P[...,1]*s,P[...,0]*s+P[...,1]*c,P[...,2]],-1)
TT_=np.linspace(0,1.06,54)

class Occ:
    NT,NP=132,60
    def __init__(s,zc):s.a=np.zeros((s.NT,s.NP));s.c=np.array([0,0,zc])
    def ix(s,P):Q=P-s.c;R=np.linalg.norm(Q,axis=-1)+1e-9;return R,(np.arctan2(Q[...,1],Q[...,0])/(2*math.pi)%1*s.NT).astype(int)%s.NT,np.clip((np.arccos(np.clip(Q[...,2]/R,-1,1))/math.pi*s.NP).astype(int),0,s.NP-1),Q/R[...,None]
    def look(s,P):
        R,i,j,d=s.ix(P);a=s.a;o=np.maximum.reduce([a[i,j],a[(i+1)%s.NT,j]*.995,a[(i-1)%s.NT,j]*.995,a[i,np.minimum(j+1,s.NP-1)]*.995,a[i,np.maximum(j-1,0)]*.995]);return R,o,d
    def put(s,P):
        for w in(0,.5):
            Q=P if w==0 else (P[:-1,:-1]+P[1:,1:]+P[:-1,1:]+P[1:,:-1])/4
            R,i,j,_=s.ix(Q);np.maximum.at(s.a,(i.ravel(),j.ravel()),R.ravel())
        for Q in((P[1:]+P[:-1])/2,(P[:,1:]+P[:,:-1])/2):R,i,j,_=s.ix(Q);np.maximum.at(s.a,(i.ravel(),j.ravel()),R.ravel())
def _dew(A,R,n):
    """render script"""
    V=np.concatenate(A.V);F=np.concatenate(A.F);F=F[np.concatenate(A.M)==0];C=V[F].mean(1);N=np.cross(V[F[:,2]]-V[F[:,0]],V[F[:,3]]-V[F[:,1]]);l=np.linalg.norm(N,axis=1)+1e-12;N/=l[:,None];N*=np.where(N[:,2:]<0,-1,1)
    g=np.floor((C[:,:2]+.06)/.0012).astype(int);key=g[:,0]*1000+g[:,1];o=np.lexsort((C[:,2],key));last=np.r_[key[o][1:]!=key[o][:-1],True];top=o[last];top=top[(N[top][:,2]>.45)&(l[top]>1e-6)]
    if len(top)<n:return
    a=np.arange(10)/10*2*math.pi;el=np.radians([-25,8,38,66,88])
    for t in R.choice(top,n,replace=False):
        r=R.choice([.00035,.0005,.0008,.0012],p=[.42,.33,.18,.07])*R.uniform(.8,1.2);M=frame(N[t]);f=R.uniform(.5,.72);ov=R.uniform(1,1.25);P=np.array([[r*math.cos(e)*math.cos(q)*ov,r*math.cos(e)*math.sin(q),r*math.sin(e)*f] for e in el for q in a]);A.add(P@M.T+C[t]+N[t]*r*.14,grid_faces(5,10,0,True),2,(0,0,0,0))
def rose(seed,o,n=42,size=1.,wilt=0.,age=0.,nu=29,nv=31,lip=True,drop=0,lean=0.,stub=.012,sepal=1.,dew=0,press=0.):
    """render script"""
    R=np.random.default_rng(seed);A=Acc();ang=R.uniform(0,6.28);zc=.012+.008*(1-o);O=Occ(zc);nc=5;core=R.uniform(.85,1.15);hand=1 if R.random()<.5 else -1
    q0=(.55+.35*o)
    for i in range(n):
        f=i/(n-1);ang+=hand*math.radians(137.508+R.normal(0,8));g=f**(1.15-.35*o)
        if i>=n-drop:continue
        L=(.0335+.0125*f**.75+(1-o)**1.5*.0085*(1-f)+R.normal(0,.0008))*(1-(.05+.12*max(0,o-.45))*o*np.clip(1-f/.25,0,1)*1.5);W=.0215+.0320*f**.58+R.normal(0,.0014)
        if i<nc:
            a0,a1,a2=20,-6+3*o,(-30,-26,-24,-22,-20)[i]+6*o;pr=[a0,a0*.4,a1,(a1+a2)/2,a2];A3=(0,R.uniform(0,30),R.uniform(10,60)*o)
        else:
            m=-7+(18+50*o)*g*(.4+.6*o)+R.normal(0,3);e=-31+12*o+(22+88*o)*g**.95+R.normal(0,5);a0=66+22*f
            if o<.22:e-=16*(1-o/.22)*(.4+.6*g)*(i<n-3);m-=4*(1-o/.22)
            e+=wilt*g*R.uniform(20,75);m+=wilt*g*R.uniform(5,30)
            pr=[a0,a0*.42+m*.58,m,(m*.66+e*.34),e]
            rl=((g**1.0)*(80+85*o)+8*o)*(1-(.62-.5*o)*min(1,(n-1-i)/7));A3=(rl*R.uniform(.45,1.25),rl*R.uniform(-.05,.45),rl*R.uniform(.45,1.25))
            if R.random()<.10*f:A3=(A3[0]*.15,A3[1],A3[2])
            if wilt and R.random()<.5:A3=tuple(-.6*a for a in A3)
        pr=np.radians(np.clip(pr,-32,150));prof=lambda t,pr=pr:np.interp(t,[0,.2,.45,.72,1.0],pr) if False else np.interp(np.clip(t,0,1.06),TT_,np.convolve(np.pad(np.interp(TT_,[0,.2,.45,.72,1.0],pr),6,mode='edge'),np.ones(13)/13,'valid'))
        q=dict(L=L,W=W,tip=R.uniform(-.015,.026)*(.4+f),A=A3,D=(.0070+.0105*f)*R.uniform(.8,1.25),ph=R.normal(0,.16,2),wave=(.18+.34*g)*(1+1.5*wilt)*R.uniform(.5,1.4),dent=int(2+4*f+5*wilt),nick=int(R.random()<.10+.25*age)+int(R.random()<.3*age),sh=R.uniform(-.03,.08))
        X,Y,x,y,h=petal_flat(q,R,nu,nv)
        if i<nc:
            P=petal_cup(x,y,h*.5,L,prof,.0011*core+.0005*i,.0066-.0004*i,1.0,.02,tw=.00042*hand)
        else:
            P=petal_cup(x,y,h,L,prof,.0016+.0052*f,.0062*(1-f)**1.4,1.02+.25*o*g+R.uniform(-.04,.10),.012+.030*f+.02*o)
        P=rotz(P,ang);k=np.clip(((Y+1)/2-.03)/.13,0,1)
        if i>0:
            Rr,oc,d=O.look(P);gap=.00045+.0009*o*g*R.uniform(.3,1.6);need=(oc+gap-Rr)*k*(oc>0);cap=.004+.010*g;p=np.clip(need,0,cap)
            tight=np.clip(1.15-1.3*o*g**.6-.25*f,0,1)*.9;pull=np.where((oc>0)&(need<0),np.maximum(need,-.010),0)*tight*np.clip(1.25-(Y+1)/2*(.55+.5*f),0,1)
            p=p+pull
            for _ in range(5):p=blur(p);p=np.maximum(p,np.clip(need,-1,cap)*.85) if _<4 else p
            for _ in range(26):
                b=np.pad(p,1,mode='edge');p=np.minimum(p,np.minimum.reduce([b[:-2,1:-1],b[2:,1:-1],b[1:-1,:-2],b[1:-1,2:]])+.0007)
            P=P+d*blur(p)[...,None]
        if lean:P=P+np.stack([P[...,2]**2*lean/.05,0*P[...,0],-np.abs(P[...,2])*lean*.1],-1)
        O.put(P);u=R.random();cell=min(.6,age*.75*(f>.45)*R.uniform(.5,1.2) if age>.3 else 0)+(0 if u<.80-.45*age else 1 if u<.965-.40*age else 2 if u<.997-.30*age else 3) if f>.25 else 0;add_petal(A,P,X,Y,f,cell,lip)

    pf=[(-stub-.0005,.0004),(-stub,.0021),(-.0135,.0022),(-.0118,.0027),(-.0102,.0044),(-.0072,.0060),(-.0038,.0064),(-.0012,.0061),(.0008,.0052),(.0022,.0030)] if stub>.0136 else [(-.0125,.0004),(-.0122,.0024),(-.0112,.0030),(-.0098,.0046),(-.0072,.0060),(-.0038,.0064),(-.0012,.0061),(.0008,.0052),(.0022,.0030)]
    pf=cat([(a,b,0) for a,b in pf],3);a=np.arange(12)/12*2*math.pi;V=np.array([[r*(1+.05*math.sin(3*t+seed))*math.cos(t),r*math.sin(t),z] for z,r,_ in pf for t in a]);A.add(V,grid_faces(len(pf),12,0,True),1,(0,0,.5,0))
    for s in range(5):
        L=R.uniform(.021,.031)*sepal;nn,mm=15,7;t=np.linspace(0,1,nn);u=np.linspace(-1,1,mm);w=.0043*np.clip(np.sin(np.clip(t*1.2+.32,0,1.0)*math.pi)**.8,0,1)*(1-t)**.55+.0006*(1-t);w[t>.55]+=.0010*np.abs(np.sin(t[t>.55]*26+s))*(1-t[t>.55]);dn=R.uniform(55,120)*(.35+.65*o) if R.random()<.8 else R.uniform(10,40)
        U,TT=np.meshgrid(u,t);x=U*w[:,None];h=-.0011*U**2*(1-TT);ph=np.radians(np.array([40,40+dn*.55,42+dn*.9,40+dn+R.uniform(-25,30)]));P=petal_cup(x,TT*L,h,L,lambda v,ph=ph:np.interp(v,[0,.3,.65,1],ph),.0054,-.0012,1.,.02);P=rotz(P,s*1.2566+R.normal(0,.12));V=P.reshape(-1,3);A.add(V,grid_faces(nn,mm)[:,::-1],1,np.stack([U*.5+.5,TT,U*0+.2,U*0],-1).reshape(-1,4))

    p0,e2,e3,ln,lp=R.uniform(0,6.28),R.uniform(.02,.075),R.uniform(.01,.035),R.uniform(.02,.13),R.uniform(0,6.28)
    for i,V in enumerate(A.V):
        z=np.clip(V[:,2],0,None);a=np.arctan2(V[:,1],V[:,0]);k=1+np.clip(z/.02,0,1)*(e2*np.sin(2*a+p0)+e3*np.sin(3*a+p0*2));A.V[i]=np.stack([V[:,0]*k+z*z/.05*ln*math.cos(lp),V[:,1]*k+z*z/.05*ln*math.sin(lp),V[:,2]*(1+.03*np.sin(a+p0)*np.clip(z/.03,0,1))],-1)
    if press:
        V=np.concatenate(A.V);b=R.uniform(0,6.28);u=np.array([math.cos(b),math.sin(b),-.15]);h=np.quantile((V@u)[V[:,2]>.01],.985)*(1-press)
        for i,V in enumerate(A.V):t=np.clip(V@u-h,0,None);A.V[i]=V-np.outer(t*.72,u)
    if dew:_dew(A,R,dew)
    B=Acc();B.xf(A,T(s=size));return B

_LF=None
def leafgeo(A,M,cell,L,W=None,seed=0,fold=.35,bend=.5,cup=0.,nv=23,nu=7,mat=0,wavy=1.):
    """render script"""
    global _LF
    if _LF is None:z=np.load(f'{CACHE}/leaf.npz');_LF=(z['e'],z['a'])
    E,asp=_LF[0][cell],_LF[1][cell];W=W or L/asp;R=np.random.default_rng(seed);v=np.linspace(0,1,nv);row=np.clip(((1-v)*999).astype(int),0,999);l,r=E[row,0],E[row,1];mid=np.convolve((E[:,0]+E[:,1])/2,np.ones(121)/121,'same')[row];mid[:]=np.where((v<.06)|(v>.94),(l+r)/2,mid)
    u=np.linspace(-1,1,nu);X=np.where(u[None]<0,mid[:,None]+u[None]*(mid-l)[:,None],mid[:,None]+u[None]*(r-mid)[:,None]);x=(X-240)/480*W;p=R.uniform(0,6.28,4);b=bend*v;y=L*np.sin(b)/bend if abs(bend)>1e-3 else L*v;z=-L*(1-np.cos(b))/bend if abs(bend)>1e-3 else 0*v
    ax=np.abs(x);Z=z[:,None]+ax*fold-cup*(x/W)**2*W+wavy*(.0011*np.sin(v[:,None]*11+p[0]+np.sign(x)*1.3)*(ax/W*2)**1.5+.0007*np.sin(v[:,None]*23+p[1]+x*300)*(ax/W*2)**2);x=x+.05*L*np.sin(v*2+p[2])[:,None]*v[:,None]
    V=np.stack([x,np.broadcast_to(y[:,None],x.shape),Z],-1).reshape(-1,3)@M[:3,:3].T+M[:3,3];c,rw=cell%4,cell//4
    D=np.stack([(c*512+16+X)/2048,1-np.broadcast_to((rw*1024+12+row[:,None]),X.shape)/2048,np.full(X.shape,R.random()),np.broadcast_to(v[:,None],X.shape)],-1).reshape(-1,4);A.add(V,grid_faces(nv,nu),mat,D)

def rose_leaf(seed,big=1.,A=None,M=None,nleaf=5):
    R=np.random.default_rng(seed);B=Acc();L=.085*big;pt=cat([(0,0,0),(.002*R.normal(),L*.5,.006),(0,L,.002)],6);V,F=tube(pt,np.linspace(.0011,.0006,len(pt)),6);B.add(V,F,1,(0,0,.3,0));S=[(L,0,.056)]+[(L*.66,s,.044) for s in(-1,1)]+[(L*.30,s,.034) for s in(-1,1)]
    for k,(y,s,l) in enumerate(S[:nleaf]):
        a=-s*math.radians(R.uniform(52,72)) if s else R.normal(0,.12);leafgeo(B,T((0,y,.003),rot('z',a)@rot('x',R.uniform(-.35,.1))@rot('y',R.normal(0,.22))),int(R.integers(0,4)),l*big*R.uniform(.88,1.1),seed=seed*31+k,fold=R.uniform(.15,.5),bend=R.uniform(.2,.9),nv=31,nu=7)
    if A is None:return B
    A.xf(B,M)
def euc_dollar(seed,L=.26,droop=.6):
    R=np.random.default_rng(seed);A=Acc();n=40;t=np.linspace(0,1,n);b=droop*t;y=L*np.sin(b)/max(droop,1e-3);z=-L*(1-np.cos(b))/max(droop,1e-3);x=.012*np.sin(t*3+R.uniform(0,6))*t;P=np.stack([x,y,z],-1);V,F=tube(P,np.linspace(.0017,.0007,n),7);A.add(V,F,1,(0,0,.9,0));k=int(R.integers(8,11))
    for i in range(k):
        s=.10+.88*i/(k-1);j=int(s*(n-1));d=P[min(j+1,n-1)]-P[j-1];Fm=frame(d,ax='y');tw=i*1.5708+R.normal(0,.25);D=.036*(1-.62*s**1.6)*R.uniform(.85,1.12)
        for q in(0,1):
            if R.random()<.05:continue
            Rm=Fm@rot('y',tw+q*math.pi+R.normal(0,.15))@rot('z',-math.radians(R.uniform(50,78)*(1-.5*s)))@rot('x',R.uniform(-.2,.35))@rot('y',R.normal(0,.3));nu_,nv_=11,11;X,Y=disc(nu_,nv_);X,Y=X*1.0,Y;r=np.hypot(X,Y);al=np.arctan2(X,Y);sx=D/2*(1+.05*math.sin(seed+i));xx,yy=X*sx,(Y+1)*D/2*.94+.0015;zz=-.10*D*r**2+.0010*np.sin(al*2+R.uniform(0,6))*r**2+.0005*np.sin(al*5+R.uniform(0,6))*r**3+.004*(yy/D)*R.normal(0,1);yy=yy-.0022*np.exp(-(al/.2)**2)*r**6*R.uniform(-1,1)
            V=np.stack([xx,yy,zz],-1).reshape(-1,3)@Rm.T+P[j];A.add(V,grid_faces(nv_,nu_),2,np.stack([X*.5+.5,Y*.5+.5,np.full(X.shape,R.random()),r],-1).reshape(-1,4))
    return A
def euc_willow(seed,L=.28,droop=.9):
    R=np.random.default_rng(seed);A=Acc();n=30;t=np.linspace(0,1,n);b=droop*t;P=np.stack([.015*np.sin(t*4+R.uniform(0,6))*t,L*np.sin(b)/droop,-L*(1-np.cos(b))/droop],-1);V,F=tube(P,np.linspace(.0016,.0005,n),6);A.add(V,F,1,(0,0,.8,0));k=int(R.integers(12,16))
    for i in range(k):
        s=.08+.92*i/(k-1);j=min(n-2,int(s*(n-1)));Fm=frame(P[j+1]-P[max(j-1,0)],ax='y');sd=1 if i%2 else -1;ln=R.uniform(.062,.098)*(1-.35*s);leafgeo(A,T(P[j],Fm@rot('y',R.normal(0,.5))@rot('z',-sd*math.radians(R.uniform(22,55)*(1-.6*s)))@rot('x',R.uniform(-.5,.05))),4+int(R.integers(0,3)),ln,ln*R.uniform(.17,.23),seed*77+i,.18,R.uniform(.3,1.1),nv=17,nu=5,mat=3)
    return A
def fern(seed,L=.25,droop=.5):
    R=np.random.default_rng(seed);A=Acc();n=30;t=np.linspace(0,1,n);b=droop*t;P=np.stack([.010*np.sin(t*2.5+R.uniform(0,6))*t,L*np.sin(b)/droop,-L*(1-np.cos(b))/droop],-1);V,F=tube(P,np.linspace(.0013,.0004,n),6);A.add(V,F,1,(0,0,.45,0));k=15
    nn,mm=6,5;tt=np.linspace(0,1,nn);uu=np.linspace(-1,1,mm);U,TT=np.meshgrid(uu,tt);wd=np.array([.30,.82,.92,.66,.52,.10]);FF=grid_faces(nn,mm)
    for i in range(k):
        s=.22+.78*(i/(k-1))**.92;j=min(n-2,int(s*(n-1)));Fm=frame(P[j+1]-P[max(j-1,0)],ax='y');pl=.105*(1-s)**.80*(L/.25)+.008
        for sd in(-1,1):
            if R.random()<.02:continue
            Rm=Fm@rot('z',-sd*math.radians(R.uniform(52,64)-22*s))@rot('y',R.normal(0,.13))@rot('x',R.uniform(-.28,.12));m=max(3,int(pl/.0068));dr=R.uniform(.2,.8);ps=np.arange(m)/(m-.4);py=pl*np.sin(dr*ps)/dr;pz=-pl*(1-np.cos(dr*ps))/dr;px=-sd*.10*pl*ps**2;Q=np.stack([px,py,pz],-1);W_=Q@Rm.T+P[j]
            if m>2:V,F=tube(W_,np.linspace(.0006,.0002,m),4);A.add(V,F,1,(0,0,.45,0))
            for a in range(m):
                for s2 in(-1,1):
                    l=(.0145*(1-ps[a])**.65+.0042)*R.uniform(.85,1.12)*min(1,pl/.05+.35);w=l*.36;an=-s2*math.radians(58-24*ps[a]+R.normal(0,5));x=U*w*wd[:,None]*(1+.10*np.sign(U)*s2);y=TT*l+np.abs(U)*l*.10*np.sin(TT*3.1);z=-.22*np.abs(U)*w-.12*l*TT**2+R.normal(0,.0004)
                    V=np.stack([x,y,z],-1).reshape(-1,3)@(Rm@rot('z',an)@rot('x',R.normal(-.12,.12))).T+W_[a];A.add(V,FF,4,np.stack([U*.5+.5,TT,np.full(U.shape,R.random()),U*0+s],-1).reshape(-1,4))
    return A
LEAFMATS=('ROSE_leaf','ROSE_stem','ROSE_euc_silver','ROSE_euc_willow','ROSE_fern')

def materials():
    import bpy
    G={};pt=bpy.data.images.load(f'{CACHE}/petal.jpg');pt.name='ROSE_petal_vein_bruise_crease';pt.colorspace_settings.name='Non-Color';lt=bpy.data.images.load(f'{CACHE}/leaf.jpg');lt.name='ROSE_leaf_color';lh=bpy.data.images.load(f'{CACHE}/leaf_h.jpg');lh.name='ROSE_leaf_height';lh.colorspace_settings.name='Non-Color'
    class M:
        def __init__(s,name):
            s.m=bpy.data.materials.new(name)
            if s.m.node_tree is None or not s.m.node_tree.nodes:s.m.use_nodes=True
            s.t=s.m.node_tree;s.b=[n for n in s.t.nodes if n.type=='BSDF_PRINCIPLED'][0];s.o=[n for n in s.t.nodes if n.type=='OUTPUT_MATERIAL'][0];G[name]=s.m;s.x=0
        def n(s,ty,**k):
            d=s.t.nodes.new('ShaderNode'+ty);s.x-=1;d.location=(s.x*60,-(s.x%9)*160)
            for a,b in k.items():setattr(d,a,b)
            return d
        def put(s,v,i):
            if isinstance(v,bpy.types.NodeSocket):s.t.links.new(v,i)
            else:i.default_value=(*v,1) if isinstance(v,tuple) and len(v)==3 and i.type=='RGBA' else v
        def ma(s,op,a,b=0.,c=0.,cl=False):
            d=s.n('Math',operation=op,use_clamp=cl)
            for k,v in enumerate((a,b,c)):s.put(v,d.inputs[k])
            return d.outputs[0]
        def rng(s,v,a,b,c=0.,d=1.,ty='SMOOTHSTEP'):
            r=s.n('MapRange',interpolation_type=ty);[s.put(q,r.inputs[k]) for k,q in enumerate((v,a,b,c,d))];return r.outputs[0]
        def mix(s,f,a,b,bl='MIX'):
            d=s.n('Mix',data_type='RGBA',blend_type=bl);s.put(f,d.inputs[0]);s.put(a,d.inputs[6]);s.put(b,d.inputs[7]);return d.outputs[2]
        def noise(s,sc,det=2.,vec=None,off=None):
            if vec is None:vec=s.n('TexCoord').outputs['Object']
            d=s.n('TexNoise');d.inputs['Scale'].default_value=sc;d.inputs['Detail'].default_value=det;s.t.links.new(vec,d.inputs['Vector']);return d.outputs[0]
        def bump(s,h,dist,st=1.,nrm=None):
            d=s.n('Bump');d.inputs['Strength'].default_value=st;d.inputs['Distance'].default_value=dist;s.put(h,d.inputs['Height'])
            if nrm is not None:s.t.links.new(nrm,d.inputs['Normal'])
            return d.outputs[0]
        def pd(s):
            a=s.n('Attribute',attribute_name='pd');c=s.n('SeparateColor');s.t.links.new(a.outputs['Color'],c.inputs[0]);return c.outputs[0],c.outputs[1],c.outputs[2],a.outputs['Alpha']
        def thin(s,col,fac,nrm=None):
            t=s.n('BsdfTranslucent');s.put(col,t.inputs[0]);nrm is not None and s.t.links.new(nrm,t.inputs[1]);x=s.n('MixShader');s.put(fac,x.inputs[0]);s.t.links.new(s.b.outputs[0],x.inputs[1]);s.t.links.new(t.outputs[0],x.inputs[2]);s.t.links.new(x.outputs[0],s.o.inputs[0])
        def set(s,**k):
            for a,v in k.items():s.put(v,s.b.inputs[a.replace('_',' ')])

    for lod in(0,1):
        m=M('ROSE_petal' if not lod else 'ROSE_petal_LOD');u,v,f,cell=m.pd();oi=m.n('ObjectInfo').outputs['Random'];isl=m.n('NewGeometry').outputs['Random Per Island']
        X=m.ma('MULTIPLY_ADD',u,2.,-1.);Y=m.ma('MULTIPLY_ADD',v,2.,-1.);rho=m.ma('SQRT',m.ma('ADD',m.ma('MULTIPLY',X,X),m.ma('MULTIPLY',Y,Y)))
        white=m.mix(oi,(.890,.890,.866),(.886,.880,.844));white=m.mix(m.ma('MULTIPLY',m.rng(isl,.0,1.),.45),white,(.884,.872,.830))
        c=m.mix(m.rng(f,.0,.34,.80,.0),white,(.865,.880,.700))
        c=m.mix(m.rng(v,.02,.46,.86,.0),c,(.700,.760,.430))
        c=m.mix(m.ma('MULTIPLY',m.rng(f,.90,.985),m.rng(m.noise(42.,3.),.40,.72,.0,.55)),c,(.690,.745,.500))
        fac=.56;nrm=None
        if not lod:
            uv=m.n('CombineXYZ');row=m.ma('FLOOR',m.ma('MULTIPLY',m.ma('ADD',cell,.25),.5));col=m.ma('SUBTRACT',m.ma('FLOOR',m.ma('ADD',cell,.25)),m.ma('MULTIPLY',row,2.));m.put(m.ma('MULTIPLY',m.ma('ADD',m.ma('MULTIPLY_ADD',u,.97,.015),col),.5),uv.inputs[0]);m.put(m.ma('SUBTRACT',1.,m.ma('MULTIPLY',m.ma('ADD',m.ma('MULTIPLY_ADD',m.ma('SUBTRACT',1.,v),.97,.015),row),.5)),uv.inputs[1])
            im=m.n('TexImage',image=pt,interpolation='Cubic');m.t.links.new(uv.outputs[0],im.inputs[0]);sp=m.n('SeparateColor');m.t.links.new(im.outputs[0],sp.inputs[0]);ve,br,cr=sp.outputs
            c=m.mix(m.ma('MULTIPLY',ve,.10),c,(.720,.730,.540))
            ed=m.ma('MULTIPLY',m.rng(rho,.90,1.),m.ma('MULTIPLY_ADD',m.rng(isl,.90,.93),m.rng(m.noise(160.,3.),.30,.75,.10,.55),.03));ag=m.ma('FRACT',m.ma('ADD',cell,.0005));ed=m.ma('MAXIMUM',ed,m.ma('MULTIPLY',m.rng(m.ma('ADD',rho,m.ma('MULTIPLY',m.noise(90.,3.),.16)),.90,1.12),m.ma('MULTIPLY',ag,1.5),cl=True));c=m.mix(ed,c,(.780,.610,.290))
            c=m.mix(m.rng(br,.03,.95,.0,.92,'LINEAR'),c,m.mix(m.rng(br,.35,.9),(.560,.430,.235),(.235,.130,.055)))
            c=m.mix(m.rng(m.noise(1400.,2.),.66,.80,.0,.04),c,(.60,.52,.36))
            n1=m.bump(ve,.00010,.55);n2=m.bump(cr,.00036,.60,n1);nrm=m.bump(m.noise(5200.,2.),.00003,.55,n2);m.set(Normal=nrm);fac=m.ma('SUBTRACT',.60,m.ma('ADD',m.ma('MULTIPLY',ve,.12),m.ma('MULTIPLY',br,.18)))
            m.set(Roughness=m.rng(cr,.3,.7,.42,.55),Specular_IOR_Level=.36,Sheen_Weight=.10,Sheen_Roughness=.45)
        else:m.set(Roughness=.6,Specular_IOR_Level=.2)
        m.set(Base_Color=c);m.thin(m.mix(1.,c,(1.08,1.02,.88),'MULTIPLY'),fac,nrm)
    m=M('ROSE_dew');m.set(Base_Color=(1.,1.,1.),Roughness=.0,IOR=1.333,Transmission_Weight=1.);lp=m.n('LightPath');tb=m.n('BsdfTransparent');x=m.n('MixShader');m.t.links.new(lp.outputs['Is Shadow Ray'],x.inputs[0]);m.t.links.new(m.b.outputs[0],x.inputs[1]);m.t.links.new(tb.outputs[0],x.inputs[2]);m.t.links.new(x.outputs[0],m.o.inputs[0])

    m=M('ROSE_stem');u,v,f,_=m.pd();n=m.noise(60.,4.);c=m.mix(n,(.045,.098,.024),(.105,.170,.050));c=m.mix(m.rng(f,.55,.95),c,(.150,.062,.040));c=m.mix(m.rng(m.noise(330.,3.),.60,.74,.0,.55),c,(.135,.080,.038));m.set(Base_Color=c,Roughness=m.rng(n,.3,.7,.42,.62),Specular_IOR_Level=.35,Normal=m.bump(m.noise(1500.,3.),.00012,.5))

    for nm,tint,ro,tr in(('ROSE_leaf',(.38,.50,.40),(.30,.46),(.16,.27,.04)),('ROSE_euc_willow',(.62,.72,.70),(.40,.56),(.14,.20,.06))):
        m=M(nm);u,v,f,s=m.pd();uv=m.n('CombineXYZ');m.put(u,uv.inputs[0]);m.put(v,uv.inputs[1]);im=m.n('TexImage',image=lt);m.t.links.new(uv.outputs[0],im.inputs[0]);h=m.n('TexImage',image=lh,interpolation='Cubic');m.t.links.new(uv.outputs[0],h.inputs[0])
        c=m.mix(1.,im.outputs[0],tint,'MULTIPLY');c=m.mix(m.rng(f,0.,1.,.0,.40),c,m.mix(1.,c,(.62,.72,.60),'MULTIPLY'))
        if nm=='ROSE_euc_willow':c=m.mix(m.rng(m.noise(70.,4.),.35,.7,.22,.55),c,(.20,.27,.215))
        back=m.n('NewGeometry').outputs['Backfacing'];c=m.mix(m.ma('MULTIPLY',back,.55),c,(.20,.27,.17));c=m.mix(m.rng(m.noise(500.,2.),.68,.76,.0,.5),c,(.17,.12,.05))
        nr=m.bump(m.noise(1300.,2.),.00006,.5,m.bump(h.outputs[0],.0012,.55));m.set(Base_Color=c,Roughness=m.rng(m.noise(110.,4.),.3,.7,*ro),Specular_IOR_Level=.45,Normal=nr);m.thin(tuple(tr),.22,nr)

    m=M('ROSE_euc_silver');u,v,f,r=m.pd();n=m.noise(85.,5.);c=m.mix(f,(.150,.215,.190),(.205,.270,.225));wax=m.rng(n,.38,.62,.12,.62);c=m.mix(wax,c,(.400,.460,.430))
    X=m.ma('ABSOLUTE',m.ma('SUBTRACT',u,.5));mid=m.rng(X,.0,.018,.45,.0);c=m.mix(mid,c,(.36,.37,.24));sv=m.ma('ABSOLUTE',m.ma('SUBTRACT',m.ma('FRACT',m.ma('ADD',m.ma('SUBTRACT',m.ma('MULTIPLY',v,6.),m.ma('MULTIPLY',X,3.2)),m.ma('MULTIPLY',m.noise(120.,2.),.7))),.5));ven=m.rng(sv,.0,.05,.20,.0);c=m.mix(ven,c,(.33,.37,.27));c=m.mix(m.rng(r,.955,1.,.0,.60),c,(.24,.105,.075));c=m.mix(m.rng(m.noise(420.,2.),.67,.73,.0,.7),c,(.16,.085,.045))
    nr=m.bump(m.noise(900.,3.),.00010,.5,m.bump(m.ma('ADD',mid,ven),.0002,.5));m.set(Base_Color=c,Roughness=m.rng(wax,.1,.6,.42,.70),Specular_IOR_Level=.35,Normal=nr);m.thin((.22,.27,.10),.16,nr)

    m=M('ROSE_fern');u,v,f,r=m.pd();n=m.noise(45.,4.);c=m.mix(n,(.020,.062,.014),(.050,.120,.026));c=m.mix(m.rng(f,.6,1.,.0,.35),c,(.085,.150,.035));X=m.ma('ABSOLUTE',m.ma('SUBTRACT',u,.5));c=m.mix(m.rng(X,.0,.05,.45,.0),c,(.12,.18,.06));back=m.n('NewGeometry').outputs['Backfacing'];c=m.mix(m.ma('MULTIPLY',back,.5),c,(.11,.17,.07));c=m.mix(m.rng(m.noise(260.,2.),.68,.75,.0,.7),c,(.13,.075,.025));nr=m.bump(m.noise(1100.,2.),.0001,.45);m.set(Base_Color=c,Roughness=m.rng(n,.3,.7,.26,.42),Specular_IOR_Level=.5,Normal=nr);m.thin((.10,.22,.02),.20,nr)

    m=M('ROSE_foam');c=m.mix(m.noise(260.,3.),(.012,.040,.018),(.030,.070,.030));c=m.mix(m.rng(m.noise(38.,3.),.45,.65,.0,.6),c,(.008,.022,.011));m.set(Base_Color=c,Roughness=.94,Specular_IOR_Level=.15,Normal=m.bump(m.noise(900.,3.),.0009,.9,m.bump(m.noise(90.,3.),.003,.6)))
    m=M('ROSE_cage');m.set(Base_Color=(.010,.034,.014),Roughness=.38,Normal=m.bump(m.noise(300.,3.),.0003,.4))
    m=M('ROSE_wire');n=m.noise(210.,4.);m.set(Base_Color=m.mix(m.rng(n,.5,.68),(.33,.34,.33),(.17,.085,.045)),Metallic=m.rng(n,.5,.68,1.,.25),Roughness=m.rng(n,.3,.7,.30,.60))
    m=M('ROSE_wire_green');m.set(Base_Color=(.018,.055,.022),Roughness=.42)
    return G

def lod_pts(a,k=9):V=a.verts();return V[::k]
def layout(kinds,nold=20,NT=330):
    """render script"""
    R=np.random.default_rng(SEED);N=218;P=[]
    qf=lambda s,y:(abs(s/FOOT_S)**SQ+abs(y/FOOT_L)**SQ)**(1/SQ)
    pool=list(range(nold));w=np.array([k[2] for k in kinds[:nold]]);w=w/w.sum()
    s=np.empty(N);y=np.empty(N)
    for i in range(N):
        while 1:
            a,b=R.uniform(-FOOT_S,FOOT_S),R.uniform(-FOOT_L,FOOT_L);q=qf(a,b)
            if q<1 and R.random()<1.05-.45*q**3:break
        s[i],y[i]=a,b
    k=R.choice(pool,N,p=w);sc=R.uniform(.94,1.18,N);r=np.array([kinds[j][0] for j in k])*sc
    for i in range(N):
        if qf(s[i],y[i])>.86 and R.random()<.4:k[i]=R.choice([j for j in pool if kinds[j][0]<.031]);r[i]=kinds[k[i]][0]*sc[i]
    PK=[(-.10,-.44),(.12,-.24),(-.13,-.04),(.07,.13),(-.05,.33),(.15,.42),(.02,-.60)]
    hj=np.clip(R.normal(0,.55,N),-1.2,1.1);hj[R.random(N)<.09]+=1.1
    lo=R.normal(1,.10,N)
    for it in range(700):
        g=1.11*lo if it<450 else np.ones(N)
        ds=s[:,None]-s[None];dy=y[:,None]-y[None];d=np.hypot(ds,dy)+1e-6;rg=r*g;m=(rg[:,None]+rg[None])*(.95-.10*np.clip(np.abs(hj[:,None]-hj[None]),0,1.5));ov=np.clip(m-d,0,None);np.fill_diagonal(ov,0);s+=(ov*ds/d).sum(1)*.22;y+=(ov*dy/d).sum(1)*.22
        for a,b in PK:
            e=np.hypot(s-a,y-b)+1e-6;t=np.clip(r*.85+.026-e,0,None)*.35;s+=t*(s-a)/e;y+=t*(y-b)/e
        for i in range(N):
            q=qf(s[i],y[i])
            if q>1:s[i]/=q**.7;y[i]/=q**.7

    a=np.clip(s/FOOT_S,-1,1);b=np.clip(y/FOOT_L,-1,1)*DL;R=np.random.default_rng(SEED+1);M=NT-N;allp=list(range(len(kinds)));wn=np.array([max(q[2],3.) for q in kinds],float);wn[nold:]=9;wn/=wn.sum()
    ca=R.uniform(-1,1,6000);cb=R.uniform(-DL,DL,6000);wt=np.linalg.norm(np.cross(dome_p(np.clip(ca+.01,-1,1),cb)-dome_p(np.clip(ca-.01,-1,1),cb),dome_p(ca,cb+.01)-dome_p(ca,cb-.01)),axis=1);keep=R.random(6000)<wt/wt.max();ca,cb=ca[keep],cb[keep];C=dome_p(ca,cb);D=np.linalg.norm(C[:,None]-dome_p(a,b)[None],axis=2).min(1)
    for _ in range(M):i=int(np.argmax(D));a=np.append(a,ca[i]);b=np.append(b,cb[i]);D=np.minimum(D,np.linalg.norm(C-C[i],axis=1))
    k=np.append(k,R.choice(allp,M,p=wn));sc=np.append(sc,R.uniform(.84,1.24,M));hj=np.append(hj,np.clip(R.normal(0,.6,M),-1.2,1.3));sc[:N]*=R.uniform(.92,1.10,N);N=NT;lo=np.append(lo,R.normal(1,.13,M));amax=R.uniform(.90,1.0,N);bmax=DL*R.uniform(.93,1.0,N)
    sw=R.random(N)<.07;k=np.where(sw,R.integers(nold,len(kinds),N),k)
    r=np.array([kinds[j][0] for j in k])*sc;PK=[(q[0]/FOOT_S,q[1]*DL/FOOT_L) for q in PK]
    for it in range(600):
        g=1.13*lo if it<380 else np.ones(N);P=dome_p(a,b);V=P[:,None]-P[None];d=np.linalg.norm(V,axis=2)+1e-6;rg=r*g;m=(rg[:,None]+rg[None])*(.93-.12*np.clip(np.abs(hj[:,None]-hj[None]),0,1.5));ov=np.clip(m-d,0,None);np.fill_diagonal(ov,0);F=(V*(ov/d)[...,None]).sum(1)*.22
        for u,v in PK:e=P-dome_p(u,v);l=np.linalg.norm(e,axis=1)+1e-6;F+=e*(np.clip(r*.85+.028-l,0,None)*.35/l)[:,None]
        e=.004;Ta=(dome_p(np.clip(a+e,-1,1),b)-dome_p(np.clip(a-e,-1,1),b))/(2*e);Tb=(dome_p(a,b+e)-dome_p(a,b-e))/(2*e);a=a+np.clip((F*Ta).sum(1)/np.maximum((Ta**2).sum(1),.02),-.03,.03);b=b+np.clip((F*Tb).sum(1)/np.maximum((Tb**2).sum(1),.3),-.02,.02);a=np.clip(a,-amax,amax);b=np.clip(b,-bmax,bmax)
    P=dome_p(a,b);print('花头挤压：剩余重叠中位 %.1f mm'%(1000*np.median(ov.max(1))),'拱面半弧长',round(DARC,3),flush=True)
    DD=np.linalg.norm(P[:,None]-P[None],axis=2)+9*np.eye(N);rk=np.array([q[0] for q in kinds])
    for _ in range(6):
        for i in range(N):
            bad=lambda j:float(np.sum(np.clip(.17-DD[i][k==j],0,None)))
            if bad(k[i])>0:
                c=[j for j in allp if abs(rk[j]-rk[k[i]])<.0055];z=min(c,key=lambda j:bad(j)+.15*abs(rk[j]-rk[k[i]])/.0055*.05+.0004*np.sum(k==j));sc[i]*=(rk[k[i]]/rk[z])**.6;k[i]=z
    out=[];Nn=dome_n(a,b)
    for i in range(N):
        q=float((abs(a[i])**SQ+abs(b[i]/DL)**SQ)**(1/SQ));n=Nn[i];h=.004+.017*hj[i]*(1-.5*min(1,q))+.010*max(0,q-.8)/.2
        d=n*.95+np.array([0,0,.16*(1-q**3)])+R.normal(0,.13+.20*R.random(),3);t=n*0+R.normal(0,1,3);t-=n*(t@n);t/=np.linalg.norm(t)
        if R.random()<.27:d=d+t*R.uniform(.55,1.25)
        if q>.93 and R.random()<.30:d=d+np.array([n[0]*.5,n[1]*.5,-.75]);h+=.012;P[i][2]-=.012
        d/=np.linalg.norm(d);out.append([int(k[i]),P[i]+n*h,d,R.uniform(0,6.283),sc[i]*R.uniform(.965,1.035,3)*np.array([1,1,R.uniform(.95,1.06)]),hj[i],q,a[i],b[i]])
    return out
def lift(V,p,clear=.0008,frac=.004):
    """render script"""
    pen=lid_z(V[:,0],V[:,1])+clear-V[:,2];pen=np.where(np.abs(V[:,0])>LID['lip_w'],0,pen);e=np.quantile(pen,1-frac);return max(0,float(e))

def build(out):
    import bpy
    from mathutils import Matrix
    os.makedirs(CACHE,exist_ok=True)
    if not all(os.path.exists(f'{CACHE}/{k}') for k in('petal.jpg','leaf.npz','leaf.jpg')):import subprocess;subprocess.check_call(['python3',os.path.abspath(__file__),'--tex'])
    bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;sc.unit_settings.system='METRIC';G=materials();PM=[G['ROSE_petal'],G['ROSE_stem'],G['ROSE_dew']];LM=[G[k] for k in LEAFMATS]
    def col(n,p=None):c=bpy.data.collections.new(n);(p or sc.collection).children.link(c);return c
    def obj(n,me,c,M=None,par=None):
        o=bpy.data.objects.new(n,me);c.objects.link(o)
        if par:o.parent=par
        if M is not None:o.matrix_basis=Matrix(np.asarray(M).tolist())
        if me is None:o.empty_display_size=.05
        return o

    SPEC=[(0.0,27,0.95,0,0,0,13),(0.08,32,1.0,0,0,0,13),(0.2,36,1.04,0,0.05,0,11),(0.28,38,1.06,0,0,0,12),(0.36,40,1.06,0,0.05,0,12),(0.44,42,1.05,0,0,0,11),(0.5,40,1.07,0,0.1,0,11),(0.56,46,1.05,0,0.05,0,10),(0.62,42,1.06,0,0.1,1,10),(0.68,48,1.04,0,0.05,0,9),(0.75,44,1.03,0,0.1,0,8),(0.82,50,1.02,0,0.05,0,6),(0.88,46,1.03,0.08,0.1,1,4),(0.94,48,1.02,0.15,0.45,0,3),(0.98,44,1.0,0.32,0.7,2,3),(0.55,38,1.0,0.35,0.7,0,1),(0.33,37,1.0,0.05,0.1,1,9),(0.13,30,0.98,0,0.1,0,9),(0.66,45,1.02,0,0,0,9),(0.47,41,1.08,0.06,0.1,0,10),(.92,46,1.12,.55,.85,1,3),(.70,44,1.10,.22,.6,0,3),(.86,52,1.15,.10,.35,0,4),(.05,24,.84,.05,.15,0,4),(.40,36,.92,.45,.75,0,3)]
    DEW=(0,6,0,14,9,0,18,0,12,22,0,16,0,10,0,0,12,0,8,15,0,8,14,0,0);PRESS={20:.22,21:.30,24:.25,3:.20,6:.26,9:.18,12:.24,16:.22,19:.28}
    ACC=[rose(100+i,o,n,s,w,a,drop=d,dew=DEW[i],press=PRESS.get(i,0.)) for i,(o,n,s,w,a,d,_) in enumerate(SPEC)];LOW=[rose(100+i,o,int(n*.6),s,w,a,nu=7,nv=8,lip=False) for i,(o,n,s,w,a,d,_) in enumerate(SPEC)]
    ME=[a.mesh(f'ROSE_MESH_{i:02d}',PM) for i,a in enumerate(ACC)];ML=[a.mesh(f'ROSE_LOD_MESH_{i:02d}',[G['ROSE_petal_LOD'],G['ROSE_stem']]) for i,a in enumerate(LOW)]
    kinds=[]
    for a,s in zip(ACC,SPEC):V=a.verts();V=V[V[:,2]>.004];kinds.append((float(np.quantile(np.hypot(V[:,0],V[:,1]),.93)),s[0],s[-1]))
    print('KINDS',[(round(k[0]*2000),) for k in kinds],flush=True)
    H=col('HERO_roses');HL=col('HERO_roses_LOD');root=obj('ROSES_ROOT',None,H);rl=obj('ROSES_LOD_ROOT',None,HL);cR,cS,cF,cB=col('ROSES_HEADS',H),col('ROSES_STEMS',H),col('ROSES_FOLIAGE',H),col('ROSES_BASE',H)

    def ss(a,b,off):P=dome_p(a,b)+dome_n(a,b)*np.asarray(off)[...,None];P[...,2]=np.maximum(P[...,2],lid_z(P[...,0],P[...,1])+.0015);return P
    A=Acc();rf=random.Random(3);aa,bb=np.meshgrid(np.linspace(-.90,.90,73),np.linspace(-.62,.62,81));cr_=np.exp(-((np.abs(bb)-.205)/.006)**2)*.006
    A.add(ss(aa,bb,-.054-cr_+.0014*np.sin(aa*60)*np.cos(bb*70)),grid_faces(81,73),0)
    XX,YY=np.meshgrid(np.linspace(-1,1,41),np.linspace(-.645,.645,61));XX=XX*_hw(YY)*.90;A.add(np.stack([XX,YY,lid_z(XX,YY)+.0012],-1),grid_faces(61,41),1)
    for a in(-.86,-.6,-.3,0,.3,.6,.86):bv=np.linspace(-.61,.61,50);V,F=tube(ss(bv*0+a,bv,bv*0-.0515),.0016,6);A.add(V,F,1)
    for b in np.linspace(-.61,.61,12):av=np.linspace(-.9,.9,50);V,F=tube(ss(av,av*0+b,av*0-.0515),.0015,6);A.add(V,F,1)
    obj('BASE_FOAM_CAGE',A.mesh('BASE_FOAM_CAGE',[G['ROSE_foam'],G['ROSE_cage']]),cB,par=root)
    A=Acc();aa,bb=np.meshgrid(np.linspace(-.93,.93,25),np.linspace(-.64,.64,29));A.add(ss(aa,bb,aa*0-.030),grid_faces(29,25),0);obj('BASE_LOD',A.mesh('BASE_LOD',[G['ROSE_foam']]),HL,par=rl)
    A=Acc();c_=.0165*1.5
    for i in range(-20,21):
        av=[];bv=[]
        for j in range(int(1.24/c_)):bv.append(-.61+j*c_);av.append((i*c_+(.0066 if (j//2+i)%2 else -.0066))/DARC)
        av=np.array(av)
        if np.abs(av).max()<.92:V,F=tube(cat(list(ss(av,np.array(bv),av*0-.0500)),2),.00042,4);A.add(V,F,0)
    for b in np.linspace(-.58,.58,9):
        av=np.linspace(-.88,.88,60);V,F=tube(ss(av,b+.006*np.sin(av*24),av*0-.049),.0005,5);A.add(V,F,0);a0=rf.choice([-1,1])*rf.uniform(.35,.7);c0,n0=ss(a0,b,-.05),dome_n(a0,b);Rq=frame(n0)
        for ph in(0,math.pi):V,F=tube([c0+Rq@np.array([.0009*math.cos(t+ph)+.004*u,.0009*math.sin(t+ph),.022*u]) for u,t in((q/40,q*.62) for q in range(41))],.00045,5);A.add(V,F,0)
    obj('BASE_WIRE',A.mesh('BASE_WIRE',[G['ROSE_wire']]),cB,par=root)

    LY=layout(kinds);head=[];R=np.random.default_rng(41)
    for i,(k,p,d,ro,s,hj,q,pa,pb) in enumerate(LY):
        Rm=frame(d)@rot('z',ro);V=ACC[k].verts()[::7]*s@Rm.T
        for _ in range(3):p=p+np.array([0,0,1.])*lift(V+p,p,frac=.0001)
        M=T(p,Rm,s);M[:3,:3]=Rm*s;LY[i][1]=p;o=obj(f'ROSE_{i:03d}',ME[k],cR,M,root);o['open']=SPEC[k][0];o['edge']=float(q);obj(f'ROSE_LOD_{i:03d}',ML[k],HL,M,rl)
        e=p-d*.0118*s[2];b=ss(np.clip(pa*.94+R.normal(0,.025),-.88,.88),np.clip(pb*.95+R.normal(0,.012),-.60,.60),-.060);mid=(e+b)/2-d*.005;pts=cat([e+d*.004,e-d*.008,mid,b],5);pts[:,2]=np.maximum(pts[:,2],lid_z(pts[:,0],pts[:,1])+.0035)
        A=Acc();V,F=tube(pts,np.linspace(.0022,.0026,len(pts)),7);A.add(V,F,0,(0,0,.3,0))
        if i%5==0:
            c=pts[2:9];t=np.linspace(0,1,60);C=np.stack([np.interp(t*(len(c)-1),range(len(c)),c[:,j]) for j in range(3)],-1);C+=.0029*(np.cos(t*38)[:,None]*np.array(Rm[:,0])+np.sin(t*38)[:,None]*np.array(Rm[:,1]));V,F=tube(C,.00035,4);A.add(V,F,1)
        obj(f'STEM_{i:03d}',A.mesh(f'STEM_{i:03d}',[G['ROSE_stem'],G['ROSE_wire_green']]),cS,None,root)

    LIB=dict(FERN=[fern(10+i,L,d) for i,(L,d) in enumerate(((.20,.25),(.25,.55),(.27,.95),(.23,1.35),(.17,.5)))],SILVER=[euc_dollar(30+i,L,d) for i,(L,d) in enumerate(((.20,.3),(.25,.7),(.28,1.15),(.17,.45),(.23,1.5)))],WILLOW=[euc_willow(50+i,L,d) for i,(L,d) in enumerate(((.20,.5),(.26,1.0),(.29,1.4),(.18,.8)))],LEAF=[rose_leaf(70+i,b,nleaf=n) for i,(b,n) in enumerate(((1.,5),(.9,5),(1.1,5),(.95,3),(.85,5),(1.05,3)))])
    LMSH={k:[a.mesh(f'{k}_MESH_{i}',LM) for i,a in enumerate(v)] for k,v in LIB.items()};R=np.random.default_rng(7);cnt={k:0 for k in LIB}
    HP=np.array([l[1]+l[2]*.028 for l in LY]);HR=np.array([kinds[l[0]][0]*l[4][0] for l in LY])
    def place(kind,v,b,d,roll,s,up=None):
        a=LIB[kind][v];n=up if up is not None else np.array([0,0,1.]);Rm=frame(d,n,'y')
        if Rm[:,2]@n<0:Rm=Rm@rot('y',math.pi)
        Rm=Rm@rot('y',roll);V=a.verts()[::3]*s@Rm.T;p=np.array(b,float)
        for _ in range(3):p=p+np.array([0,0,1.])*lift(V+p,p,frac=.0015)
        W_=V+p;top=float(np.quantile(W_[:,2],.985));top=max(top-.312,top-float(dome_z(np.clip(p[0],-.33,.33),np.clip(p[1],-.70,.70)))-.095);low=float(np.quantile(W_[:,2],.02));wide=float(np.quantile(np.abs(W_[:,0]),.98));lng=float(np.quantile(np.abs(W_[:,1]),.98))
        if top>0 or low<-.205 or wide>.430 or lng>.80:return False
        i=cnt[kind];cnt[kind]+=1;M=T(p,Rm*s);obj(f'{kind}_{i:03d}',LMSH[kind][v],cF,M,root)
        if kind!='FERN' or i%2==0:obj(f'{kind}_LOD_{i:03d}',LMSH[kind][v],HL,M,rl) if i%3==0 else None
        return True
    def ring(n,kind,q0,out,seed,sR=(.85,1.15)):
        for i in range(n):
            a=(i+R.uniform(-.35,.35))/n*2*math.pi;ca,sa=math.cos(a),math.sin(a);sc_=(abs(ca)**SQ+abs(sa)**SQ)**(-1/SQ);qq=q0*R.uniform(.88,1.06);pa,pb=float(np.clip(ca*sc_*qq,-1,1)),float(np.clip(sa*sc_*qq,-1,1))*DL;nn=dome_n(pa,pb);b=dome_p(pa,pb)-nn*.016;od=np.array([ca*sc_/FOOT_S*.45,sa*sc_/FOOT_L*.8+R.normal(0,.35),-.25]);od/=np.linalg.norm(od);tg=od-nn*(od@nn);tg/=np.linalg.norm(tg);d=tg+nn*R.uniform(.05,out+.12);L=LIB[kind]
            for _ in range(12):
                if place(kind,int(R.integers(0,len(L))),b,d+nn*R.uniform(-.1,.15),R.normal(0,.3),R.uniform(*sR)*(1 if _<6 else .75),nn):break
    ring(24,'FERN',.80,.06,1,(.62,.95));ring(32,'SILVER',.86,.22,3,(.7,1.1));ring(26,'WILLOW',.84,.20,4,(.75,1.1));ring(50,'LEAF',.95,.22,5,(.8,1.15));ring(16,'LEAF',.74,.3,6,(.7,1.));ring(12,'SILVER',.62,.35,8,(.6,.9))

    def flatd(nn,lo,hi):a=R.normal(0,1,3);a-=nn*(a@nn);return a/np.linalg.norm(a)+nn*R.uniform(lo,hi)
    for i in range(300):
        a,b=R.uniform(-.95,.95),R.uniform(-.93,.93)*DL;nn=dome_n(a,b);d=flatd(nn,0,.35);kind=('LEAF','LEAF','LEAF','SILVER','LEAF','FERN')[i%6];place(kind,int(R.integers(0,len(LIB[kind]))),dome_p(a,b)-nn*R.uniform(.004,.026)-d*.05,d,R.normal(0,.3),R.uniform(.7,1.),nn)

    gi=0
    for i in range(300):
        a,b=R.uniform(-.93,.93),R.uniform(-.97,.97)*.62;nn=dome_n(a,b);d=flatd(nn,.02,.16);kind=('FERN','LEAF','FERN','LEAF','LEAF')[i%5];v=int(R.integers(0,2 if kind=='FERN' else len(LIB[kind])));Rm=frame(d,nn,'y');Rm=Rm@rot('y',math.pi) if Rm[:,2]@nn<0 else Rm;s_=R.uniform(.42,.62) if kind=='FERN' else R.uniform(.62,.9);p=dome_p(a,b)-nn*R.uniform(.036,.046)-d*.06;V=LIB[kind][v].verts()[::3]*s_@Rm.T+p
        p=p+np.array([0,0,1.])*lift(V,p,frac=.0015)
        if np.abs(V[:,0]).max()<.36 and np.abs(V[:,1]).max()<.70:M=T(p,Rm*s_);obj(f'GREEN_{gi:03d}',LMSH[kind][v],cB,M,root);gi%3 or obj(f'GREEN_LOD_{gi:03d}',LMSH[kind][v],HL,M,rl);gi+=1

    gaps=[]
    for _ in range(12000):
        a,b=R.uniform(-.97,.97),R.uniform(-.97,.97)*DL;nn=dome_n(a,b);p=dome_p(a,b)+nn*.020;g=(np.linalg.norm(HP-p,axis=1)-HR).min();gaps.append((g,a,b,nn))
    gaps.sort(key=lambda t:-t[0]);used=[]
    for a,b in ((-.10,-.44),(.12,-.24),(-.13,-.04),(.07,.13),(-.05,.33),(.15,.42),(.02,-.60)):
        a=a/FOOT_S;b=b*DL/FOOT_L;nn=dome_n(a,b);t0=R.uniform(0,6.28);c0=dome_p(a,b);Q=frame(nn)
        for j in range(5):
            t=t0+j*1.35;kind=('SILVER','LEAF','WILLOW','LEAF','SILVER')[j];e=Q@np.array([math.cos(t),math.sin(t),0])
            for _ in range(10):
                if place(kind,int(R.integers(0,len(LIB[kind]))),c0+e*.012+nn*R.uniform(-.045,-.005),nn+e*R.uniform(.45,1.0),R.normal(0,.4),R.uniform(.62,.9),nn):break
    for g,a,b,nn in gaps:
        if len(used)>=105:break
        c0=dome_p(a,b)
        if any(np.linalg.norm(c0-u)<.055 for u in used):continue
        kind=('SILVER','LEAF','LEAF','WILLOW','LEAF','LEAF','LEAF','SILVER','LEAF')[len(used)%9];d=nn+R.normal(0,.38,3);dp={'SILVER':.095,'LEAF':.030,'WILLOW':.12}[kind];place(kind,int(R.integers(0,len(LIB[kind]))),c0+nn*(max(.0,.050-dp)-.018),d,R.uniform(-.6,.6),R.uniform(.62,.92),nn) and used.append(c0)
    for kind,need in(('FERN',61),('SILVER',98),('WILLOW',41),('LEAF',247)):
        for _ in range(400):
            if cnt[kind]>=need:break
            a,b=R.uniform(-.8,.8),R.uniform(-.8,.8)*DL;nn=dome_n(a,b);d=flatd(nn,0,.2);place(kind,int(R.integers(0,len(LIB[kind]))),dome_p(a,b)-nn*.028-d*.05,d,R.normal(0,.3),R.uniform(.5,.75),nn)

    HS=col('HERO_rose_single')
    for j,(sp,L,nl) in enumerate((((.04,30,.95,0,.1,0),.50,3),((.30,38,1.0,0,.1,0),.46,3),((.56,44,1.03,0,.1,0),.48,3),((.88,48,1.06,.05,.25,0),.44,2),((.92,42,1.0,.9,1.,3),.42,2),((.62,46,1.02,0,.2,1),.13,1))):
        nm=('BUD','HALF','OPENING','FULL','WILTED','SHORT')[j];r=obj(f'ROSE_SINGLE_{nm}',None,HS,T((-.45+.18*j,0,0)));a=rose(300+j,*sp[:5],nu=31,nv=33,drop=sp[5],dew=(0,10,16,24,0,14)[j]);R=np.random.default_rng(500+j);bend=.10 if nm!='WILTED' else .9
        Vh=a.verts();rad=float(np.quantile(np.hypot(Vh[:,0],Vh[:,1]),.97));tl=math.radians(84 if nm!='WILTED' else 112)-.10*(j%2);Rh=rot('x',-tl)@rot('z',R.uniform(0,6.28));VV=Vh@Rh.T;zz=-VV[:,2].min();hp=np.array([.004*R.normal(),L,zz]);dv=Rh[:,2]
        obj(f'ROSE_SINGLE_{nm}_HEAD',a.mesh(f'ROSE_SINGLE_{nm}_HEAD',PM),HS,T(hp,Rh),r);e=hp-dv*.0118;P=cat([(R.normal(0,.006),0,.0035),(R.normal(0,.018)*L,L*(.33 if L>.2 else .2),.0040+.004*R.random()),(R.normal(0,.014)*L,L*(.66 if L>.2 else .42),.006+zz*.18),e-dv*.035+(0,0,.0),e+dv*.003],9);rr=np.linspace(.0032,.0023,len(P))*(1+.10*np.exp(-((np.linspace(0,1,len(P))*3.3%1-.5)/.07)**2));A=Acc();V,F=tube(P,rr,12);A.add(V,F,1,(0,0,.32,0));A.add(np.concatenate([V[:12],V[:12]*0+P[0]+(0,.0008,0)]),np.array([[t,(t+1)%12,12+(t+1)%12,12+t] for t in range(12)]),1,(0,0,.8,0))
        ln=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]);at=lambda u:np.array([np.interp(u*ln[-1],ln,P[:,c]) for c in range(3)])
        for t in range(int(L*34)):
            u=R.uniform(.05,.86);c=at(u);tg=at(min(1,u+.01))-c;tg/=np.linalg.norm(tg);b=R.uniform(0,6.28);x=np.cross(tg,[0,0,1.]);x/=np.linalg.norm(x);n=x*math.cos(b)+np.cross(x,tg)*math.sin(b);h=R.uniform(.0030,.0062);w=np.cross(tg,n);B=[];rs=[(0,.0042,.0012),(.30,.0020,.0008),(.65,.0009,.0005),(1.,.0001,.0001)]
            for (k,ly,lw) in rs:B.append([c+n*(.0020+h*k)-tg*(h*.55*k**1.7)+tg*ly*.6*math.cos(q)+w*lw*math.sin(q) for q in np.arange(8)/8*6.2832])
            A.add(np.array(B),grid_faces(4,8,0,True),1,(0,0,.72+.2*R.random(),0))
        for t in range(nl):
            u=.30+.5*t/max(1,nl-1) if nl>1 else .35;c=at(u);sd=1 if t%2 else -1;Rm=rot('z',-sd*R.uniform(.55,1.0))@rot('x',R.uniform(.02,.22))@rot('y',R.normal(0,.2));Bf=rose_leaf(600+j*9+t,R.uniform(.95,1.2));Vv=Bf.verts()@Rm.T+c;up=max(0,.0006-float(np.quantile(Vv[:,2],.03)));A.xf(Bf,T(c+np.array([0,0,min(up,.004)]),Rm))
        A.V=[np.column_stack([v[:,0],v[:,1],np.where(v[:,2]<.0008,.0008-(v[:,2]-.0008)*.05,v[:,2])]) for v in A.V];obj(f'ROSE_SINGLE_{nm}_STEM',A.mesh(f'ROSE_SINGLE_{nm}_STEM',LM),HS,None,r)

    HP_=col('HERO_petals')
    for i in range(18):
        R=np.random.default_rng(800+i);A=Acc();f=R.uniform(.45,1);ol=i in(4,11,16);c1,c2=R.uniform(8,38),R.uniform(4,42);W=R.uniform(.034,.050);L=R.uniform(.036,.047);rl_=R.uniform(15,120)*(1 if R.random()<.6 else .3)
        q=dict(L=L,W=W,tip=R.uniform(-.02,.05),A=(rl_*R.uniform(.05,1.2),rl_*R.uniform(-.2,.5),rl_*R.uniform(.05,1.2)),D=R.uniform(.007,.015),ph=R.normal(0,.2,2),wave=R.uniform(.25,.75)+.7*ol,dent=7,nick=int(R.random()<.4)+int(R.random()<.3),sh=.04);X,Y,x,y,h=petal_flat(q,R,33,33)
        pr=np.radians([0,c1*.55,c1,c1+c2*.35,c1+c2]);P=petal_cup(x,y,h,L,lambda t:np.polyval(np.polyfit([0,.2,.45,.72,1],pr,3),np.clip(t,0,1.06)),.034,0,R.uniform(.7,1.7),R.uniform(.03,.08));P-=P.mean((0,1))
        S=np.linalg.svd(P.reshape(-1,3),full_matrices=False)[2];S=S if np.linalg.det(S)>0 else S*np.array([[1],[1],[-1]]);P=P@S.T;P=P if R.random()<.62 else P*np.array([1,-1,-1])

        for _ in range(12):
            Q=P.reshape(-1,3);lo=Q[Q[:,2]<Q[:,2].min()+.0006];cg=lo[:,:2].mean(0)
            if np.hypot(*cg)<.003:break
            ax=np.array([-cg[1],cg[0]]);ax/=np.linalg.norm(ax);t=.06;K=np.array([[0,0,ax[1]],[0,0,-ax[0]],[-ax[1],ax[0],0]]);P=P@(np.eye(3)+math.sin(-t)*K+(1-math.cos(t))*K@K).T
        P[...,2]-=P[...,2].min()-.0004;add_petal(A,P,X,Y,f,int(R.choice([0,1,1,2,2,3])));obj(f'PETAL_{i:02d}',A.mesh(f'PETAL_{i:02d}',PM),HP_,T((-.20+.08*(i%6),-.09+.09*(i//6),0),rot('z',R.uniform(0,6.28))))

    dg=bpy.context.evaluated_depsgraph_get();lo,hi=np.full(3,9.),np.full(3,-9.);worst=0
    for o in H.all_objects:
        if o.type!='MESH':continue
        V=np.empty(len(o.data.vertices)*3,np.float32);o.data.vertices.foreach_get('co',V);M=np.array(o.matrix_basis);V=V.reshape(-1,3)@M[:3,:3].T+M[:3,3];lo=np.minimum(lo,V.min(0));hi=np.maximum(hi,V.max(0));I=np.abs(V[:,0])<.32
        if o.name.startswith('ROSE_'):worst=max(worst,float((lid_z(V[I][:,0],V[I][:,1])-V[I][:,2]).max(initial=0)))
    for c in(H,HL,HS,HP_):
        ms={o.data for o in c.all_objects if o.type=='MESH'};print(c.name,'物体',len(c.all_objects),'独有网格面',sum(len(m.polygons) for m in ms),'展开后面',sum(len(o.data.polygons) for o in c.all_objects if o.type=='MESH'),flush=True)
    print('花毯范围',lo.round(3),hi.round(3),'花瓣扎进盖子最深 %.1f mm'%(worst*1000),{k:v for k,v in cnt.items()},flush=True)
    bpy.ops.file.pack_all();os.makedirs(os.path.dirname(os.path.abspath(out)),exist_ok=True);tmp=out+'.tmp.blend';bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(tmp),compress=True);os.replace(tmp,out);print('存',out,round(os.path.getsize(out)/1e6,1),'MB',flush=True)

def _kids(root,pre):return sorted((o for o in root.children if o.name.startswith(pre)),key=lambda o:o.name)
def _heads(root):return [o for o in _kids(root,'ROSE_') if 'open' in o or 'LOD' in o.name]
def _fc(o,path):
    from bpy_extras import anim_utils
    ad=o.animation_data;return [f for f in anim_utils.action_get_channelbag_for_slot(ad.action,ad.action_slot).fcurves if f.data_path==path]
def _hide(o,h):o.hide_render=o.hide_viewport=bool(h)
def _stem(root,o):
    k=o.name.split('_')[1];return next((x for x in _kids(root,'STEM_') if x.name.split('_')[1].split('.')[0]==k.split('.')[0]),None)
def _M(v):
    from mathutils import Matrix
    return Matrix([v[i*4:i*4+4] for i in range(4)])
def _rest(root):
    for o in root.children:
        if 'rest' not in o:o['rest']=[v for r in o.matrix_basis for v in r]
LEAN=.75
def _slid(M,slide,yaw):
    """render script"""
    from mathutils import Matrix,Vector
    Rz=Matrix.Rotation(math.radians(yaw),4,'Z');p=M.translation;c=lambda v:max(-.347,min(.347,v));p2=Rz@p+Vector((*slide,0));m=max(.335,abs(p.x));p2.x=max(-m,min(m,p2.x));p2.z=p.z+float(lid_z(c(p2.x),p2.y))-float(lid_z(c(p.x),p.y));cl=lambda q:Vector(lid_n(max(-.31,min(.31,q.x)),q.y));n0=Rz.to_3x3()@cl(p);n1=cl(p2);out=(n0.rotation_difference(n1).to_matrix().to_4x4())@Rz@M;hh=max(0.,p.z-float(lid_z(c(p.x),p.y)));tl=math.radians(yaw*LEAN);p2.x+=math.tan(tl)*hh;p2.z-=.5*tl*tl*hh;out=Matrix.Rotation(tl,4,'Y')@out;out.translation=p2;return out
def _base_key(o,slide,yaw):
    import bpy
    if 'mesh0' not in o:o['mesh0']=o.data.name;o.data=o.data.copy()
    o.shape_key_clear() if o.data.shape_keys else None
    o.shape_key_add(name='Basis');k=o.shape_key_add(name='slide',from_mix=False);n=len(o.data.vertices);V=np.empty(n*3,np.float32);o.data.vertices.foreach_get('co',V);V=V.reshape(-1,3);c,s_=math.cos(math.radians(yaw)),math.sin(math.radians(yaw));x=V[:,0]*c-V[:,1]*s_+slide[0];y=V[:,0]*s_+V[:,1]*c+slide[1];z=V[:,2]+lid_z(np.clip(x,-.345,.345),y)-lid_z(np.clip(V[:,0],-.345,.345),V[:,1]);x=x+math.tan(math.radians(yaw*LEAN))*np.clip(V[:,2]-lid_z(np.clip(V[:,0],-.345,.345),V[:,1]),0,None);k.data.foreach_set('co',np.stack([x,y,z],-1).astype(np.float32).ravel());return k
def _tilted(root,q,slide,yaw,droop):
    """render script"""
    from mathutils import Matrix
    D={};VC={}
    for o in _heads(root):
        M0=_M(o['rest']);M=_slid(M0,slide,yaw);M=M if q.random()>=0 else M;st=_stem(root,o)
        if st:D[st]=M@M0.inverted()@_M(st['rest'])
        if q.random()<droop:
            p=M.translation.copy();e=math.hypot(p.x/.33,p.y/.7);ax=p.cross((0,0,1)).normalized() if p.length>1e-3 else (1,0,0);M=Matrix.Rotation(-math.radians(q.uniform(25,60)*(.5+.5*min(1,e))),4,ax)@M;p.z=max(p.z-.006,float(lid_z(max(-.345,min(.345,p.x)),p.y))+.026);M.translation=p
        if o.data not in VC:n=len(o.data.vertices);v=np.empty(n*3,np.float32);o.data.vertices.foreach_get('co',v);VC[o.data]=v.reshape(-1,3)[::5]
        m=np.array(M);M.translation.z+=lift(VC[o.data]@m[:3,:3].T+m[:3,3],None,frac=.002)
        D[o]=M
    for o in root.children:
        if o not in D and not o.name.startswith(('BASE','STEM')):D[o]=_slid(_M(o['rest']),slide,yaw)
    return D
def roses_state(root,state='FULL',seed=5,slide=(0.,.09),yaw=9.):
    """render script"""
    q=random.Random(seed);_rest(root);H=_heads(root);B=_kids(root,'BASE')
    for o in root.children:o.animation_data_clear();o.matrix_basis=_M(o['rest']);_hide(o,False)
    for o in B:
        if o.data.shape_keys:o.data.shape_keys.key_blocks['slide'].value=0
    if state=='FULL':return
    k=dict(TILTED=1.,HALF=.7,BARE=.6)[state];sl=(slide[0]*k,slide[1]*k)
    for o,M in _tilted(root,q,sl,yaw*k,dict(TILTED=.12,HALF=.2,BARE=.5)[state]).items():o.matrix_basis=M
    for o in B:_base_key(o,sl,yaw*k).value=1
    drop=dict(TILTED=.01,HALF=.46,BARE=.955)[state];lp=dict(TILTED=0.,HALF=.18,BARE=.78)[state]
    for o in H:
        if q.random()<drop:_hide(o,True)
    for o in root.children:
        if o.name.startswith(('FERN','SILVER','WILLOW','LEAF')) and q.random()<lp:_hide(o,True)
def roses_slide(root,f0,f1,slide=(0.,.09),yaw=9.,seed=5):
    """render script"""
    q=random.Random(seed);roses_state(root,'FULL');a=_tilted(root,random.Random(seed),slide,yaw,.12);over=_tilted(root,random.Random(seed),(slide[0]*1.18,slide[1]*1.18),yaw*1.2,.12);fm=f0+(f1-f0)*.55
    for o,M in a.items():
        d=q.uniform(0,2.5) if not o.name.startswith('STEM') else 1.2;o.rotation_mode='QUATERNION'
        for f,X in((f0+d,_M(o['rest'])),(fm+d,over[o]),(f1+d,M)):
            o.matrix_basis=X;[o.keyframe_insert(c,frame=f) for c in('location','rotation_quaternion')]
    for o in _kids(root,'BASE'):
        k=_base_key(o,slide,yaw)
        for f,v in((f0,0),(fm,1.),(f1,1.)):k.value=v;k.keyframe_insert('value',frame=f)
def roses_shake(root,f0,f1,amp=1.,hz=7.,fps=30,seed=3):
    """render script"""
    q=random.Random(seed)
    def nz(o,path,i,st,sc):
        o.keyframe_insert(path,index=i,frame=f0)
        f=[c for c in _fc(o,path) if c.array_index==i][0];m=f.modifiers.new('NOISE');m.strength=st;m.scale=sc;m.phase=q.uniform(0,900);m.depth=1;m.use_restricted_range=True;m.frame_start=f0;m.frame_end=f1;m.blend_in=m.blend_out=min(10,(f1-f0)/3)
    s=fps/hz
    for i,a in((0,.0004),(2,.0009)):nz(root,'delta_location',i,a*amp*2,s*1.2)
    for o in root.children:
        if o.name.startswith('BASE'):continue
        a=.028 if o.name.startswith('ROSE_') else .05 if o.name.startswith(('SILVER','WILLOW')) else .035 if o.name.startswith(('LEAF','FERN')) else 0
        if a and not o.hide_render:
            for i in(0,1):nz(o,'delta_rotation_euler',i,a*amp*q.uniform(.6,1.4),s*q.uniform(.8,1.7))
def rose_drop(root,o,frame,floor_z,fps=30,with_stem=True,push=(0.,0.),secs=2.2,seed=1):
    """render script"""
    from mathutils import Matrix,Vector,Quaternion
    import bpy
    bpy.context.view_layer.update();q=random.Random(seed);M0=o.matrix_world.copy();R0=root.matrix_world.copy();Ri=R0.inverted();p=Ri@M0.translation;S=M0.to_scale();rot_=M0.to_quaternion();dt=1/fps/4;sx=1 if (p.x+push[0])>=0 else -1;v=Vector((sx*.22+push[0],push[1]+q.uniform(-.05,.05),.12));fl=(Ri@Vector((M0.translation.x,M0.translation.y,floor_z))).z+.030;st=_stem(root,o) if with_stem else None
    if st:W=st.matrix_world.copy();st.parent=o;st.matrix_parent_inverse=Matrix.Identity(4);st.matrix_basis=M0.inverted()@W
    o.parent=None;o.matrix_parent_inverse=Matrix.Identity(4);o.rotation_mode='QUATERNION';w=Vector((q.uniform(-1,1),sx*3.,q.uniform(-1.5,1.5)));last=frame+int(secs*fps);off=min(.03,p.z-float(dome_z(p.x,p.y)))
    for f in range(frame,last+1):
        o.matrix_world=Matrix.LocRotScale(R0@p,rot_,S)
        for c in('location','rotation_quaternion'):o.keyframe_insert(c,frame=f)
        for _ in range(4):
            v.z-=9.81*dt;p=p+v*dt
            if abs(p.x)<LID['lip_w']+.012 and p.z>-.2:
                off=min(.03,off+.0012);g=float(dome_z(p.x,p.y))+off
                if p.z<g:n=Vector(dome_nx(p.x,p.y).tolist()) if float(dome_h(p.x,p.y))>.004 else Vector(lid_n(min(abs(p.x),.32)*sx,p.y));p.z=min(g,p.z+.006);v-=n*min(0,v.dot(n))*1.12;v*=1-.9*dt;w=Vector((-v.y,v.x,w.z*.98))/.03
            if p.z<fl:p.z=fl;v.z=abs(v.z)*.22 if abs(v.z)>.35 else 0;v.x*=.80;v.y*=.80;w=Vector((-v.y,v.x,w.z*.5))/.032
            if w.length>1e-4:rot_=Quaternion(R0.to_3x3()@w.normalized(),w.length*dt)@rot_
    return last
def rose_take(root,o,col=None,with_stem=True,hide=True):
    """render script"""
    import bpy
    bpy.context.view_layer.update();c=col or bpy.context.scene.collection;n=o.copy();n.parent=None;n.matrix_world=o.matrix_world.copy();c.objects.link(n);st=_stem(root,o)
    if st and with_stem:t=st.copy();t.parent=n;t.matrix_parent_inverse=n.matrix_world.inverted();t.matrix_basis=st.matrix_world.copy();c.objects.link(t)
    if hide:_hide(o,True);st and with_stem and _hide(st,True)
    return n
def petals_fall(petals,start,frame,floor_z,fps=30,wind=(0.,0.),every=5,seed=2):
    """render script"""
    from mathutils import Euler
    q=random.Random(seed)
    for k,o in enumerate(petals):
        o.parent=None;f=frame+k*every+q.randrange(every);x,y,z=(start[i]+q.uniform(-.06,.06) for i in range(3));v=0.;ph=q.uniform(0,6.28);sw=q.uniform(5,8);am=q.uniform(.012,.04);yaw=q.uniform(0,6.28);sp=q.uniform(-2,2);t=0;o.rotation_mode='XYZ'
        while z>floor_z and t<900:
            h=min(1,(z-floor_z)/.12);a=ph+t/fps*sw;o.location=(x+am*math.sin(a)*min(1,t/8),y+am*.7*math.cos(a*.83)*min(1,t/8),z);o.rotation_euler=Euler((.75*math.cos(a)*h,.6*math.sin(a*.83)*h,yaw+sp*t/fps));[o.keyframe_insert(c,frame=f+t) for c in('location','rotation_euler')]
            v+=(9.81*(1-(v/.9)**2)-0)/fps*.5;v=min(v,.9);z-=v*(1+.35*math.sin(a*2))/fps;x+=wind[0]/fps;y+=wind[1]/fps;t+=1
        o.location=(o.location.x,o.location.y,floor_z);o.rotation_euler=(0,0,yaw+sp*t/fps);[o.keyframe_insert(c,frame=f+t) for c in('location','rotation_euler')]
if __name__=='__main__' and '--tex' in sys.argv:os.makedirs(CACHE,exist_ok=True);tex_petal(f'{CACHE}/petal.jpg');tex_leaf(f'{CACHE}/leaf.jpg')
elif __name__=='__main__':
    a=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [];build(a[0] if a else os.path.join(HERE,'..','hero','roses.blend'))
