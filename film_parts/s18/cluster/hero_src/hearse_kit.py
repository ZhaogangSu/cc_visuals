"""render script"""
import bpy,bmesh,math,os,sys
import numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import hearse_spec as SP,hearse_surface as S
from hearse_paint import mat
from mathutils import Vector,Matrix
from mathutils.geometry import delaunay_2d_cdt
nz=lambda v:v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-12)
A=lambda *a:np.array(a,float)
class Cyl:
    """render script"""
    def __init__(c,xc,zc,tilt,R=.5,y=(-3.3,3.3)):
        c.xc,c.zc,c.tilt,c.R=xc,zc,tilt,R;c.s=np.linspace(*y,6001);c.sg=c.s+R*tilt(c.s)
    def squeeze(c,rate):
        """render script"""
        c.sg=np.r_[0,np.cumsum(np.diff(c.sg)*rate((c.sg[1:]+c.sg[:-1])/2))];return c
    def to2(c,p):
        p=np.asarray(p,float);X,Z=p[...,0]-c.xc,p[...,2]-c.zc;r=np.hypot(X,Z);lo=np.full(r.shape,c.s[0]);hi=np.full(r.shape,c.s[-1])
        for _ in range(44):
            m=(lo+hi)/2;g=m+r*c.tilt(m)<p[...,1];lo=np.where(g,m,lo);hi=np.where(g,hi,m)
        return np.stack([np.interp((lo+hi)/2,c.s,c.sg),np.arctan2(Z,X)*c.R],-1)
    def lift(c,q):
        q=np.asarray(q,float);s=np.interp(q[...,0],c.sg,c.s);th=q[...,1]/c.R;t=c.tilt(s);d=np.stack([np.cos(th),t,np.sin(th)],-1);o=np.stack([0*s+c.xc,s,0*s+c.zc],-1)

        L=np.sqrt(1+t*t);return S.ray(o+d*1.1,-d,float((1.1*L).max()),60)
class Flat:
    def __init__(c,ax):c.ax=ax;c.k={'x':(1,2),'z':(0,1),'y+':(0,2),'y-':(0,2)}[ax]
    def to2(c,p):return np.asarray(p,float)[...,list(c.k)]
    def lift(c,q):return S.lift(c.ax,q)
def snap(p):
    for _ in range(3):
        h=2e-4;x,y,z=p[...,0],p[...,1],p[...,2];g=np.stack([S.F(x+h,y,z)-S.F(x-h,y,z),S.F(x,y+h,z)-S.F(x,y-h,z),S.F(x,y,z+h)-S.F(x,y,z-h)],-1)/(2*h);p=p-g*(S.F(x,y,z)/np.maximum((g*g).sum(-1),.05))[...,None]
    return p,nz(g)
def inside(P,q):
    a=P;b=np.roll(P,-1,0);r=np.zeros(len(q),bool)
    for i in range(len(a)):
        m=(a[i,1]>q[:,1])!=(b[i,1]>q[:,1])
        if m.any():r^=m&(q[:,0]<(b[i,0]-a[i,0])*(q[:,1]-a[i,1])/((b[i,1]-a[i,1]) or 1e-12)+a[i,0])
    return r
def dist(q,B,ch=3000):
    """render script"""
    return np.concatenate([np.sqrt(((q[i:i+ch,None]-B[None])**2).sum(-1).min(1)) for i in range(0,len(q),ch)]) if len(q) else np.zeros(0)
def rs(P,step,closed=False):
    P=np.asarray(P,float);Q=np.vstack([P,P[:1]]) if closed else P;L=np.linalg.norm(np.diff(Q,axis=0),axis=1).sum();return S.resample(P,max(3,int(round(L/step))+(0 if closed else 1)),closed)
class Mesh:
    def __init__(m):m.V=[];m.N=[];m.F=[];m.M=[];m.n=0
    def add(m,V,N,F,k=0):
        V=np.asarray(V,float).reshape(-1,3);m.V.append(V);m.N.append(np.asarray(N,float).reshape(-1,3));F=np.asarray(F,int);m.F.append(F+m.n);m.M.append(np.full(len(F),k));m.n+=len(V);return m.n-len(V)
    def obj(m,name,col,mats,parent=None,mirror=False,both=False):
        V=np.vstack(m.V);N=nz(np.vstack(m.N))
        tri=[f for F in m.F for f in F.tolist()];mi=np.concatenate(m.M)
        if mirror or both:
            V2=V*A(-1,1,1);N2=N*A(-1,1,1);t2=[f[::-1] for f in tri]
            if both:k=len(V);V=np.vstack([V,V2]);N=np.vstack([N,N2]);tri=tri+[[i+k for i in f] for f in t2];mi=np.r_[mi,mi]
            else:V,N,tri=V2,N2,t2
        return emit(name,V,tri,col,mats,parent,N,mi)
def emit(name,V,F,col,mats,parent=None,N=None,mi=None,sharp=None):
    old=bpy.data.objects.get(name)
    if old:bpy.data.objects.remove(old)
    V=np.asarray(V,float)
    if not np.isfinite(V).all():raise RuntimeError(f'{name} 有坏点 {int((~np.isfinite(V)).any(1).sum())}')
    me=bpy.data.meshes.new(name);me.from_pydata(V.tolist(),[],F if isinstance(F,list) else np.asarray(F).tolist())
    for k in([mats] if isinstance(mats,str) else mats):me.materials.append(mat(k))
    if mi is not None and len(mi)==len(me.polygons):me.polygons.foreach_set('material_index',np.asarray(mi,'i'))
    me.shade_smooth()
    if N is not None:me.normals_split_custom_set_from_vertices(N.tolist())
    elif sharp:me.set_sharp_from_angle(angle=math.radians(sharp))
    o=bpy.data.objects.new(name,me);col.objects.link(o)
    if parent:hang(o,parent)
    return o
def hang(o,parent):
    p=bpy.data.objects[parent] if isinstance(parent,str) else parent;bpy.context.view_layer.update();o.parent=p;o.matrix_parent_inverse=p.matrix_world.inverted()
def roll(r,n=5):return [(r*math.sin(t),-r*(1-math.cos(t))) for t in np.linspace(0,math.pi/2,n)]
def prof(r,*pts):
    """render script"""
    return roll(r),list(pts)

PR={'hem':(.0030,(.0030,-.013),(-.012,-.0135)),'hem_thin':(.002,(.002,-.0062),(-.012,-.0070)),'hood':(.003,(.003,-.018),(-.022,-.020)),
 'jamb':(.0042,(.0042,-.074),(.006,-.086),(.024,-.088),(.024,-.092),(-.02,-.096)),'jamb_r':(.0042,(.0042,-.055),(.022,-.057),(.022,-.061),(-.02,-.064)),
 'door':(.0040,(-.0060,-.047),(-.0070,-.0480)),'win':(.0020,(.0020,-.0125),(.0150,-.0135),(.0150,-.028),(-.004,-.032)),
 'sill':(.010,(.008,-.030),(-.004,-.085)),'arch':(.004,(.004,-.010),(-.003,-.016),(-.004,-.030)),'lamp':(.0015,(.0015,-.09),(-.004,-.092)),'cut':(.001,(.001,-.020),(-.006,-.022))}
LOD=[False]
def fillet(q,r,k=3,closed=False):
    """render script"""
    q=[np.asarray(p,float) for p in q];n=len(q);o=[]
    for i in range(n):
        if not closed and i in(0,n-1):o.append(q[i]);continue
        a,b,c=q[i-1],q[i],q[(i+1)%n];u,v=a-b,c-b;lu,lv=np.linalg.norm(u),np.linalg.norm(v);u,v=u/lu,v/lv;th=math.acos(max(-1,min(1,float(u@v))))
        if th>math.pi-.12:o.append(b);continue
        t=min(r/math.tan(th/2),lu*.46,lv*.46);p0,p1=b+u*t,b+v*t
        for w in np.linspace(0,1,k+1):o.append(p0*(1-w)**2+b*2*w*(1-w)+p1*w*w)
    return np.array(o)
def strip(m,P,N,B,key,k=0,closed=False):
    """render script"""
    q=2 if LOD[0] else 4;r,*pts=PR[key];n=len(P);R=[];rl=roll(r,q)
    if LOD[0]:pts=pts[:1]
    R.append([(b,d,math.sin(t),math.cos(t)) for (b,d),t in zip(rl,np.linspace(0,math.pi/2,q))]);q=[rl[-1],*pts]
    if LOD[0]:
        for a,b in zip(q[:-1],q[1:]):
            db,dn=b[0]-a[0],b[1]-a[1];l=math.hypot(db,dn);nb,nn=-dn/l,db/l;R.append([(*a,nb,nn),(*b,nb,nn)])
    else:
        f=fillet(q,.0022,1);d=np.diff(f,axis=0);l=np.linalg.norm(d,axis=1);d=d[l>1e-7]/l[l>1e-7][:,None];f=f[np.r_[True,l>1e-7]];nn=np.stack([-d[:,1],d[:,0]],1);vn=nz(np.vstack([nn[:1],nn[1:]+nn[:-1],nn[-1:]]));vn[0]=(1,0)
        L=np.linalg.norm(np.diff(f,axis=0),axis=1);w=np.r_[0,L,0]
        for i in range(1,len(f)-1):vn[i]=nz(nn[i-1]*w[i]+nn[i]*w[i+1])
        R.append([(*a,*b) for a,b in zip(f.tolist(),vn.tolist())])
    for ring in R:
        V=np.concatenate([P+B*b+N*d for b,d,_,_ in ring]);W=np.concatenate([B*x+N*y for _,_,x,y in ring]);F=[]
        i=np.arange(n if closed else n-1);j=(i+1)%n
        for q in range(len(ring)-1):F.append(np.stack([i+q*n,j+q*n,j+(q+1)*n,i+(q+1)*n],1))
        F=np.concatenate(F);c=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,3]]-V[F[:,0]]);fl=(c*W[F[:,0]]).sum(1).sum()<0;m.add(V,W,F[:,::-1] if fl else F,k)
def frames(P,N,pj,poly,hole):
    """render script"""
    T=nz(np.roll(P,-1,0)-np.roll(P,1,0));B=nz(np.cross(T,N));i=np.linspace(0,len(P)-1,41).astype(int);q=pj.to2(P[i]+B[i]*.003);out=~inside(poly,q)
    if (out.mean()<.5)!=hole:B=-B
    return B
def skin(pj,segs,holes=(),g=.012,step=.007,gap=.0026,liner=None,depth=None,k=0,lk=0,G=None):
    """render script"""
    m=Mesh();loops=[];tags=[]
    L=[];tg=[]
    for P,key in segs:
        P=rs(P,step);L.append(P[:-1]);tg+=[key]*(len(P)-1)
    loops.append(np.vstack(L));tags.append(tg)
    for P,key in holes:P=rs(P,step,True);loops.append(P);tags.append([key]*len(P))
    done=[]
    for li,(P,tg) in enumerate(zip(loops,tags)):
        P,N=snap(P);poly=pj.to2(P);B=frames(P,N,pj,poly,False)
        if li:B=-B
        INS=lambda t:0. if t is None else ((gap if t not in('win','lamp','arch','sill','cut') else 0)+PR[t][0])
        for _ in range(3):
            ins=np.array([INS(t) for t in tg]);ins=np.maximum(ins,np.roll(ins,1)*(np.array([t or '' for t in tg])!=np.array([tg[i-1] or '' for i in range(len(tg))])))
            T0=nz(P-np.roll(P,1,0));T1=nz(np.roll(P,-1,0)-P);tr=np.arccos(np.clip((T0*T1).sum(1),-1,1));cx=((T1-T0)*B).sum(1)<0;kill=np.zeros(len(P),bool);n=len(P)
            for i in np.nonzero((tr>.45)&cx)[0]:
                r=ins[i]*math.tan(min(tr[i],2.5)/2)*1.25+3e-4
                for s in(1,-1):
                    for q in range(1,30):
                        j=(i+s*q)%n
                        if np.linalg.norm(P[j]-P[i])<r and not(tr[j]>.45 and cx[j]):kill[j]=True
                        else:break
            if not kill.any():break

            kp=~kill;P,N=P[kp],N[kp];tg=[t for t,q in zip(tg,kp) if q];poly=pj.to2(P);B=frames(P,N,pj,poly,False)
            if li:B=-B
        T0=nz(P-np.roll(P,1,0));T1=nz(np.roll(P,-1,0)-P);tr=np.arccos(np.clip((T0*T1).sum(1),-1,1));cx=((T1-T0)*B).sum(1)<0
        ins=np.where((tr>.45)&cx,ins/np.maximum(np.cos(tr/2),.35),ins);tags[li]=tg;n=len(P)

        P2,N2=snap(P-B*ins[:,None]);T=np.array([t or '' for t in tg]);done.append((P2,N2,poly));
        i=0
        ch=[j for j in range(n) if T[j]!=T[j-1]] or [None]
        if ch[0] is None:
            if T[0]:strip(m,P2,N2,B,T[0],k,True)
        else:
            for a,b in zip(ch,ch[1:]+[ch[0]+n]):
                if T[a]:ix=np.arange(a,b+1)%n;strip(m,P2[ix],N2[ix],B[ix],T[a],k)
    U=[pj.to2(d[0]) for d in done];O=U[0];lo,hi=O.min(0),O.max(0);gx=np.arange(lo[0]+g/2,hi[0],g);gy=np.arange(lo[1]+g/2,hi[1],g);q=np.stack(np.meshgrid(gx,gy),-1);q[1::2,:,0]+=g/2;q=q.reshape(-1,2)
    q=q[inside(O,q)]
    for h in U[1:]:q=q[~inside(h,q)]
    BB=np.vstack(U);Z=np.vstack([rs(u,g*.35,True) for u in U]);q=q[dist(q,Z)>g*.55]
    V2=np.vstack([BB,q]);E=[];c=0
    for u in U:n=len(u);E+=[(c+i,c+(i+1)%n) for i in range(n)];c+=n
    r=delaunay_2d_cdt([Vector(v) for v in V2.tolist()],E,[],0,1e-8)
    if len(r[0])!=len(V2):
        for li,u in enumerate(U):
            a=u;b=np.roll(u,-1,0);cr=lambda p,q,r_:(q[...,0]-p[...,0])*(r_[...,1]-p[...,1])-(q[...,1]-p[...,1])*(r_[...,0]-p[...,0])
            for i in range(len(u)):
                j=np.array([j for j in range(i+2,len(u)) if (j+1)%len(u)!=i],int)
                if len(j):
                    h=(cr(a[i],b[i],a[j])*cr(a[i],b[i],b[j])<0)&(cr(a[j],b[j],a[i][None])*cr(a[j],b[j],b[i][None])<0)
                    for q in j[h]:print('自交',li,i,q,'在',done[li][0][i].round(3),done[li][0][q].round(3),tags[li][i],tags[li][q])
    if len(r[0])!=len(V2):raise RuntimeError(f'轮廓自交：{len(V2)}→{len(r[0])}')
    T=np.array(r[2]);ce=V2[T].mean(1);kp=inside(O,ce)
    for h in U[1:]:kp&=~inside(h,ce)
    T=T[kp];Pq,Nq=pj.lift(q)
    bad=~np.isfinite(Pq).all(1)
    if bad.any():raise RuntimeError(f'{bad.sum()} 点打空 {q[bad][:4]}')
    P=np.vstack([d[0] for d in done]+[Pq]);N=np.vstack([d[1] for d in done]+[Nq]);c=np.cross(P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]]);T=np.where(((c*N[T].sum(1)).sum(1)<0)[:,None],T[:,::-1],T)
    m.add(P,N,T,k);m.info=(P,N,T,BB,V2)
    if liner or depth:
        d=dist(V2,Z) if depth else None;D=depth(P,d) if depth else np.full(len(P),liner);Pi=P-N*D[:,None]
        c=np.cross(Pi[T[:,1]]-Pi[T[:,0]],Pi[T[:,2]]-Pi[T[:,0]]);W=np.zeros_like(Pi)
        for j in range(3):np.add.at(W,T[:,j],-c)
        m.add(Pi,W,T[:,::-1],lk);m.inner=(Pi,nz(W),d)
    return m
def sweep(P,U,W,sec,closed=False,cap=True):
    """render script"""
    P,U,W=[np.asarray(a,float) for a in(P,np.broadcast_to(U,np.shape(P)),np.broadcast_to(W,np.shape(P)))];sec=np.asarray(sec,float);k=len(sec);n=len(P);V=(P[:,None]+U[:,None]*sec[None,:,:1]+W[:,None]*sec[None,:,1:]).reshape(-1,3);F=[]
    for i in range(n if closed else n-1):
        j=(i+1)%n
        for a in range(k):b=(a+1)%k;F.append([i*k+a,i*k+b,j*k+b,j*k+a])
    if not closed and cap:F+=[list(range(k))[::-1],[(n-1)*k+a for a in range(k)]]
    c=V.reshape(n,k,3).mean(1);v=0.
    f=F[0];v=np.dot(np.cross(V[f[1]]-V[f[0]],V[f[3]]-V[f[0]]),V[f].mean(0)-c[0])
    s=0.
    for f in F[:k]:s+=np.dot(np.cross(V[f[1]]-V[f[0]],V[f[3]]-V[f[0]]),V[f].mean(0)-(c[0]+c[1])/2)
    if s<0:F=[f[::-1] for f in F]
    return V,F
def rrect(w,h,r,n=4):
    o=[]
    for cx,cy,a in((w/2-r,h/2-r,0),(-w/2+r,h/2-r,90),(-w/2+r,-h/2+r,180),(w/2-r,-h/2+r,270)):o+=[(cx+r*math.cos(math.radians(a+90*t/n)),cy+r*math.sin(math.radians(a+90*t/n))) for t in range(n+1)]
    return o
def circ(r,n=12):return [(r*math.cos(2*math.pi*i/n),r*math.sin(2*math.pi*i/n)) for i in range(n)]
def join(L):
    V=[];F=[];n=0
    for v,f in L:V.append(np.asarray(v,float));F+=[[int(i)+n for i in q] for q in f];n+=len(v)
    return np.vstack(V),F
def mir(vf):return np.asarray(vf[0])*A(-1,1,1),[list(f)[::-1] for f in vf[1]]
def tube(P,r,n=14,closed=False,cap=True):
    P=np.asarray(P,float);T=nz(np.roll(P,-1,0)-np.roll(P,1,0) if closed else np.gradient(P,axis=0));u=nz(np.cross(T[0],A(0,0,1) if abs(T[0][2])<.9 else A(1,0,0)));U=[]
    for t in T:u=nz(u-t*(u@t));U.append(u)
    U=np.array(U);return sweep(P,U,np.cross(T,U),circ(r,n),closed,cap)
def spl(pts,n=60):
    """render script"""
    p=np.asarray(pts,float);p=np.vstack([2*p[0]-p[1],p,2*p[-1]-p[-2]]);o=[]
    for i in range(1,len(p)-2):
        for t in np.linspace(0,1,max(2,n//(len(p)-3)),endpoint=False):o.append(.5*((2*p[i])+(-p[i-1]+p[i+1])*t+(2*p[i-1]-5*p[i]+4*p[i+1]-p[i+2])*t*t+(-p[i-1]+3*p[i]-3*p[i+1]+p[i+2])*t**3))
    return np.array(o+[p[-2]])
def box(x0,x1,y0,y1,z0,z1,r=.004,seg=2):
    b=bmesh.new();bmesh.ops.create_cube(b,size=1)
    for v in b.verts:v.co=Vector((x0+(x1-x0)*(v.co.x+.5),y0+(y1-y0)*(v.co.y+.5),z0+(z1-z0)*(v.co.z+.5)))
    if r and not LOD[0]:bmesh.ops.bevel(b,geom=b.edges[:],offset=r,segments=seg,profile=.5,affect='EDGES')
    b.verts.index_update();v=[tuple(q.co) for q in b.verts];f=[[q.index for q in p.verts] for p in b.faces];b.free();return np.array(v),f
def move(vf,R,t):return np.asarray(vf[0])@np.asarray(R,float).T+np.asarray(t,float),vf[1]
def grid(P):
    """render script"""
    P=np.asarray(P,float);b,a=P.shape[:2];F=[[j*a+i,j*a+i+1,(j+1)*a+i+1,(j+1)*a+i] for j in range(b-1) for i in range(a-1)];return P.reshape(-1,3),F
