"""render script"""
import bpy,numpy as np,math,sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import hearse_surface as S
from hearse_spec import *
from hearse_paint import mat
from mathutils.geometry import delaunay_2d_cdt
from mathutils import Vector

_w=S.outline('windshield',600); WS_Y0=float(_w[:,1].max()); _yt=float(_w[np.abs(_w[:,0])<.05][:,1].min()); _yb=float(_w[np.abs(_w[:,0])<.05][:,1].max())
_ty=np.linspace(_yb+.10,_yt-.10,400); _tz=S.ws_z(0*_ty,_ty); _ts=np.r_[0,np.cumsum(np.hypot(np.diff(_ty),np.diff(_tz)))]; _ts-=np.interp(-WS_Y0,-_ty,_ts)
def ws_s(y): return np.interp(-np.asarray(y,float),-_ty,_ts)
def ws_y(q): return np.interp(q,_ts,_ty)
WS_LEN=float(ws_s(_yt)); WS_K=WS_LEN/(_yb-_yt); WS_HW=float(_w[:,0].max())
def wiped(x,y):
    """render script"""
    best=np.full(len(x),-9.); rr=np.zeros(len(x))
    for w in S.WIPERS.values():
        dx=-np.sign(w['x'])*(x-w['x']); dy=(S.WS_B(w['x']/.782)+.030-y)/.872; r=np.hypot(dx,dy); a=np.degrees(np.arctan2(dy,dx)); a0=w['park']; r0,r1=w['r']
        s=np.min([r1-r,r-r0,np.radians(a-a0)*r+.01,np.radians(a0+w['sweep']-a)*r],0); rr=np.where(s>best,r,rr); best=np.maximum(best,s)
    return best,rr

def link(col,name,V,F,m,parent=None,smooth=True):
    old=bpy.data.objects.get(name)
    if old: bpy.data.objects.remove(old)
    me=bpy.data.meshes.new(name); me.from_pydata(np.asarray(V,float).tolist(),[],[tuple(map(int,f)) for f in F]); me.materials.append(mat(m))
    if smooth: me.shade_smooth()
    o=bpy.data.objects.new(name,me); col.objects.link(o)
    if parent: hang(o,parent,col)
    return o
def pivot(name,col):
    o=bpy.data.objects.get(name)
    if o: return o
    at={ROOT:(0,0,0),BODY:(0,AXR,.5),'DOOR_FL':(-S.side(DOOR_F[0],.65)[0]+.03,DOOR_F[0],.65),'DOOR_FR':(S.side(DOOR_F[0],.65)[0]-.03,DOOR_F[0],.65),'DOOR_RL':(-S.side(DOOR_R[0],.65)[0]+.03,DOOR_R[0],.65),'DOOR_RR':(S.side(DOOR_R[0],.65)[0]-.03,DOOR_R[0],.65),'DOOR_REAR':(*REAR_DOOR['hinge'],1.1)}[name]
    o=bpy.data.objects.new(name,None); o.empty_display_size=.1; col.objects.link(o); o.location=at
    if name!=ROOT:
        p=pivot(ROOT if name==BODY else BODY,col); bpy.context.view_layer.update(); o.parent=p; o.matrix_parent_inverse=p.matrix_world.inverted()
    bpy.context.view_layer.update(); return o
def hang(o,parent,col):
    p=pivot(parent,col); bpy.context.view_layer.update(); o.parent=p; o.matrix_parent_inverse=p.matrix_world.inverted()
def tube(P,r,closed=False,k=10,up=None,flat=1.):
    """render script"""
    P=np.asarray(P,float); T=np.roll(P,-1,0)-np.roll(P,1,0) if closed else np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True)
    U=np.broadcast_to(np.array([0,0,1.]) if up is None else up,P.shape); U=U-T*np.sum(U*T,1,keepdims=True); U/=np.linalg.norm(U,axis=1,keepdims=True); B=np.cross(T,U)
    a=np.linspace(0,2*np.pi,k,endpoint=False); r=np.broadcast_to(r,len(P))
    V=(P[:,None]+(B[:,None]*np.cos(a)[None,:,None]+U[:,None]*np.sin(a)[None,:,None]*flat)*r[:,None,None]).reshape(-1,3); n=len(P); F=[]
    for i in range(n if closed else n-1):
        for j in range(k): j2=(j+1)%k; i2=(i+1)%n; F.append((i*k+j,i*k+j2,i2*k+j2,i2*k+j))
    if not closed: F+=[tuple(range(k))[::-1],tuple((n-1)*k+j for j in range(k))]
    return V,F
def join(parts):
    V=[];F=[];n=0
    for v,f in parts: V.append(np.asarray(v,float)); F+=[tuple(i+n for i in q) for q in f]; n+=len(v)
    return np.vstack(V),F
def flipx(V,F): return np.asarray(V)*np.array([-1,1,1]),[tuple(q)[::-1] for q in F]

def pdist(Q,P):
    """render script"""
    A=P;B=np.roll(P,-1,0);D=B-A;L=np.maximum((D**2).sum(1),1e-14);d=np.full(len(Q),9.)
    for i in range(len(A)):
        t=np.clip(((Q-A[i])@D[i])/L[i],0,1);d=np.minimum(d,np.hypot(*(Q-A[i]-t[:,None]*D[i]).T))
    return d
def inside(Q,P):
    A=P;B=np.roll(P,-1,0);c=np.zeros(len(Q),bool)
    for a,b in zip(A,B):
        if a[1]!=b[1]: c^=((a[1]>Q[:,1])!=(b[1]>Q[:,1]))&(Q[:,0]<(b[0]-a[0])*(Q[:,1]-a[1])/(b[1]-a[1])+a[0])
    return c
def pane(col,edge,name,parent,m,thick,band,hand=None,left=False,lod=False,n=220):
    ax=S.EDGES[edge][0]; ws=ax=='z'; k=WS_K if ws else 1.
    if lod: n=36
    O=S.outline(edge,n,-.0036); mid=S.outline(edge,n,-.0030)
    flat=lambda q:np.stack([q[:,0],ws_s(q[:,1])],1) if ws else np.asarray(q)
    pts=[O]; h=.14 if lod else .016 if ws else .022; T=np.roll(O,-1,0)-np.roll(O,1,0); T/=np.linalg.norm(T,axis=1,keepdims=True); A=np.sum(O[:,0]*np.roll(O[:,1],-1)-O[:,1]*np.roll(O[:,0],-1)); N2=np.stack([-T[:,1],T[:,0]],1)*np.sign(A)
    for d,st in (() if lod else ((.004,1),(.010,1),(.019,2),(.031,3))):
        q=O[::st]+N2[::st]*d; pts.append(q[pdist(q,O)>d*.97])
    lo,hi=O.min(0),O.max(0); g=np.stack(np.meshgrid(np.arange(lo[0],hi[0],h),np.arange(lo[1],hi[1],h/k)),-1).reshape(-1,2); g[:,0]+=(np.round((g[:,1]-lo[1])/(h/k))%2)*h/2
    g=g[inside(g,O)]; pts.append(g[pdist(g,O)>(.05 if lod else .040)])
    Q=np.vstack(pts); r=delaunay_2d_cdt([Vector(q) for q in Q],[(i,(i+1)%n) for i in range(n)],[],1,1e-7); Q=np.array([tuple(v) for v in r[0]]); tri=np.array([f for f in r[2]])
    P,N=S.lift(ax,Q); bad=np.isnan(P).any(1)
    assert not bad.any(),(name,'有点落在车身外',Q[bad][:5])
    c=np.cross(P[tri[:,1]]-P[tri[:,0]],P[tri[:,2]]-P[tri[:,0]]); fl=np.sum(c*N[tri[:,0]],1)<0; tri[fl]=tri[fl][:,::-1]
    out=P-N*.003; inn=out-N*thick; b=np.argmin(((Q[:,None]-O[None])**2).sum(-1),0) if len(Q)<9000 else np.arange(n); nv=len(Q)
    Pm,Nm=S.lift(ax,mid); Pm=Pm-Nm*(.003+thick/2); V=np.vstack([out,inn,Pm]); F=[tuple(t) for t in tri]+[(t[0]+nv,t[2]+nv,t[1]+nv) for t in tri]

    e0=out[b]; od=Pm-(e0+inn[b])/2; od/=np.linalg.norm(od,axis=1,keepdims=True); rim=[]
    for i in range(n):
        j=(i+1)%n; q=(b[i],b[j],2*nv+j,2*nv+i); nn=np.cross(V[q[1]]-V[q[0]],V[q[3]]-V[q[0]]); s=nn@od[i]>0
        q2=(2*nv+i,2*nv+j,b[j]+nv,b[i]+nv); rim+=[q if s else q[::-1],q2 if s else q2[::-1]]
    LN={}
    for i in range(n): LN[b[i]]=od[i]+N[b[i]]*.9; LN[b[i]+nv]=od[i]-N[b[i]]*.9; LN[2*nv+i]=od[i]
    VN=np.vstack([N,-N]); nf=len(F); F+=rim
    ln=[VN[v] for f in F[:nf] for v in f]+[LN[v]/np.linalg.norm(LN[v]) for f in rim for v in f]
    if left: V=V*np.array([-1,1,1]); ln=[x for f0,f1 in [(0,0)] for x in ln]
    if left:
        L=[];i=0
        for f in F: L+=ln[i:i+len(f)][::-1]; i+=len(f)
        ln=np.array(L)*np.array([-1,1,1]); F=[f[::-1] for f in F]
    o=link(col,name,V,F,m,parent); me=o.data; ln=np.array(ln); me.normals_split_custom_set(ln.tolist())

    fq=flat(Q); fO=flat(O); e=pdist(fq,fO); w=np.full(nv,band[0]); lo,hi=fO.min(0),fO.max(0); v01=(fq[:,1]-lo[1])/(hi[1]-lo[1]); w=w+(band[1]-band[0])*np.clip((.13-v01)/.10,0,1)+(band[2]-band[0])*np.clip((v01-.90)/.08,0,1)
    if ws:
        top=hi[1]; d=np.maximum(np.abs(fq[:,0])-(.075+.32*(fq[:,1]-top+.13).clip(-.05,.2)),(top-.135)-fq[:,1]); e=np.minimum(e,w+d)
    cr=[]
    for sx in(0,1):
        for sy in(0,1): t=np.array([(lo,hi)[sx][0],(lo,hi)[sy][1]]); cr.append((fO[np.argmin(((fO-t)**2).sum(1))],1. if sy==0 else 1.55))
    dc=np.array([np.hypot(*(fq-c).T)*f for c,f in cr]); ci=dc.argmin(0); cn=dc.min(0); fr=np.c_[fq-np.array([c for c,_ in cr])[ci],np.array([f for _,f in cr])[ci]]
    full=lambda a,rim:np.concatenate([a,a,np.full(n,rim)]).astype('f')
    def put(nm,a,ty='FLOAT'):
        t=me.attributes.new(nm,ty,'POINT'); t.data.foreach_set('value' if ty=='FLOAT' else 'vector',np.asarray(a,'f').ravel())
    put('g_has',np.ones(len(V))); put('g_edge',full(e,0)); put('g_band',full(w,.01)); put('g_in',np.r_[np.zeros(nv),np.ones(nv),np.zeros(n)]);
    z3=lambda a,rim=0.:np.vstack([np.c_[a,np.zeros(nv)],np.c_[a,np.zeros(nv)],np.full((n,3),rim)])
    put('g_uv',z3(fq),'FLOAT_VECTOR')
    put('g_fr',np.vstack([fr,fr,np.tile([[1.,1.,1.]],(n,1))]),'FLOAT_VECTOR')
    if hand: c,ang,sz=np.array(hand[0]),math.radians(hand[1]),hand[2]; d=(fq-c)/sz; hu=np.stack([d[:,0]*math.cos(ang)+d[:,1]*math.sin(ang),-d[:,0]*math.sin(ang)+d[:,1]*math.cos(ang)],1)+.5
    else: hu=np.full((nv,2),-9.)
    put('g_hand',z3(hu,-9.),'FLOAT_VECTOR')
    if ws:
        best,rr=wiped(Q[:,0],Q[:,1])
        put('g_wipe',full(best,-1)); put('g_wr',full(rr,0))

    if lod: return o
    E=S.outline(edge,n,-.0012); PE,NE=S.lift(ax,E); sv,sf=tube(PE-NE*.0030,.0036,True,8,NE,.95)
    if left: sv,sf=flipx(sv,sf)
    so=link(col,name.replace('GLASS','SEAL'),sv,sf,'H_rubber',parent); fixn(so); return o
def fixn(o):
    import bmesh; b=bmesh.new(); b.from_mesh(o.data); bmesh.ops.recalc_face_normals(b,faces=b.faces); b.to_mesh(o.data); b.free()

_o=S.outline('win_side',400); _a,_b=_o.min(0),_o.max(0); CUR_Y=(float(_b[0])-.025,float(_a[0])+.025); CUR_Z=(float(_b[1])+.032,float(_a[1])-.035)
def cur_x(y,z): return S.side(y,np.clip(z,_a[1]+.005,_b[1]+.02))[0]-.062
def drape(y0,y1,seed,lod=False,np_=15):
    """render script"""
    R=np.random.default_rng(seed); np_=7 if lod else np_; ns=np_*(4 if lod else 12)+1; nt=7 if lod else 50; s=np.linspace(0,1,ns); t=np.linspace(0,1,nt); sg=np.sign(y1-y0); W=abs(y1-y0)
    tie=.60; ph=np.cumsum(R.uniform(.72,1.28,np_+1)); ph=np.r_[0,ph]; ph=ph/ph[-1]; am=R.uniform(.72,1.18,np_+2); lean=R.uniform(-.25,.25,np_+2); L0=W*1.75/np_
    wid=np.interp(t,[0,.10,.22,.36,.48,tie-.03,tie+.03,.72,.85,1.],[1,.985,.93,.80,.60,.300,.292,.375,.445,.475]); K=np.array([1,2,1.])/4
    if not lod: wid=np.convolve(np.pad(wid,1,'edge'),K,'valid')
    V=np.zeros((nt,ns,3)); u=np.interp(s,np.linspace(0,1,len(ph)),ph); f=s*np_; A=np.interp(f,np.arange(np_+2),am); Ln=np.interp(f,np.arange(np_+2),lean); phase=2*np.pi*f
    for i,tt in enumerate(t):
        w=W*wid[i]; p=w/np_; dep=min(.5*math.sqrt(max(L0*L0-p*p,0))*.80,.046); head=np.clip(tt/.07,0,1); dep*=(.42+.58*head)*(1+.12*math.sin(tt*5+seed)); pin=np.exp(-((tt-tie)/.055)**2); dep*=1-.30*pin
        a=dep*A; wv=np.sin(phase+Ln*tt*2.2+.25*np.sin(phase*.5+seed)); wv=np.sign(wv)*np.abs(wv)**.82
        y=u*w-np.sin(2*phase+.4)*p*.17*head*(1-.4*pin)

        sag=.050*np.sin(np.pi*np.clip(tt/tie,0,1))*(s**1.5)*(1-wid[i])*1.2; rise=.070*s**1.6*np.clip((tt-tie)/(1-tie),0,1)
        z=CUR_Z[0]+.012+(CUR_Z[1]-CUR_Z[0]-.012)*tt-sag+rise+.004*np.sin(phase+1.)*np.clip((tt-.9)/.1,0,1)
        yy=y0+sg*(y+.006*tt*np.sin(3*tt+seed)); x=cur_x(yy,z)-.010-a*wv-.028*pin*np.sin(np.pi*s)*0; V[i]=np.stack([x,yy,z],1)
    D1=np.gradient(V,axis=0);D2=np.gradient(V,axis=1);N=np.cross(D1,D2);N/=np.maximum(np.linalg.norm(N,axis=-1,keepdims=True),1e-9); th=.0011; q=nt*ns
    VV=np.vstack([(V+N*th).reshape(-1,3),(V-N*th).reshape(-1,3)]); id_=lambda i,j:i*ns+j; F=[]
    for i in range(nt-1):
        for j in range(ns-1): F+=[(id_(i,j),id_(i,j+1),id_(i+1,j+1),id_(i+1,j)),(q+id_(i,j),q+id_(i+1,j),q+id_(i+1,j+1),q+id_(i,j+1))]
    B=[id_(0,j) for j in range(ns)]+[id_(i,ns-1) for i in range(1,nt)]+[id_(nt-1,j) for j in range(ns-2,-1,-1)]+[id_(i,0) for i in range(nt-2,0,-1)]
    F+=[(B[k],B[k]+q,B[(k+1)%len(B)]+q,B[(k+1)%len(B)]) for k in range(len(B))]
    i=int(round(tie*(nt-1))); band=V[i]; c=(band.min(0)+band.max(0))/2; hw=(band.max(0)-band.min(0))/2; return (VV,F),c,hw,V
def curtains(col,lod):
    for sd,sx in (('R',1),('L',-1)):
        cl=[];ties=[];rod=[]; mid=(CUR_Y[0]+CUR_Y[1])/2
        for k,(a,b) in enumerate(((CUR_Y[0],mid+.012),(CUR_Y[1],mid-.012))):
            m,c,hw,V=drape(a,b,3+k*5+(sx<0)*11,lod); cl.append(m)
            an=np.linspace(0,2*np.pi,8 if lod else 36,endpoint=False); y=c[1]+(hw[1]+.004)*np.sign(np.cos(an))*np.abs(np.cos(an))**.7; x=c[0]+(hw[0]+.003)*np.sign(np.sin(an))*np.abs(np.sin(an))**.7
            z=c[2]+.018*np.cos(an)*(1 if k else -1)+.003*np.sin(3*an); loop=np.stack([x,y,z],1); n=len(loop)
            sec=np.array([[.0016,-.017],[.0034,-.0145],[.0036,0],[.0034,.0145],[.0016,.017],[-.0008,.015],[-.0008,-.015]]); od=np.roll(loop,-1,0)-np.roll(loop,1,0); od=np.stack([od[:,1],-od[:,0],0*od[:,0]],1); od/=np.linalg.norm(od,axis=1,keepdims=True); od*=np.sign(np.sum(od*(loop-c),1).mean())
            v=(loop[:,None]+od[:,None]*sec[None,:,:1]+np.array([0,0,1.])*sec[None,:,1:]).reshape(-1,3); ties.append((v,[(i*7+j,i*7+(j+1)%7,((i+1)%n)*7+(j+1)%7,((i+1)%n)*7+j) for i in range(n) for j in range(7)]))
        ys=np.linspace(CUR_Y[0]+.018,CUR_Y[1]-.018,30);
        for zz,r in ((CUR_Z[0],.0055),):
            P=np.stack([cur_x(ys,np.full(30,zz))-.010,ys,np.full(30,zz)],1); rod.append(tube(P,r,False,4 if lod else 12))
            for e in (0,29): p=P[e]; rod.append(tube([p+[0.,0,0],p+[.022,0,0],p+[.034,0,.004]],[.0075,.0075,.012],False,4 if lod else 12));
        for nm,ps,mt in (('CURTAIN_'+sd,cl+ties,'H_curtain'),('CURTAIN_ROD_'+sd,rod,'H_chrome')):
            v,f=join(ps)
            if sx<0: v,f=flipx(v,f)
            fixn(link(col,nm,v,f,mt,BODY))

LANDAU=dict(c=(float(_a[0])-.155,float(_a[1]+_b[1])/2+.010),h=.50,tilt=-9.)
def landau_spine(n=400):
    s=np.linspace(-1,1,n); th=np.radians(90)+np.radians(248)*np.abs(s)**2.7; d=np.stack([np.cos(th),np.sin(th)],1); p=np.cumsum((d+np.roll(d,1,0))/2,0); p-=p[0]; p=p-(p[0]+p[-1])/2
    a=np.radians(LANDAU['tilt']);
    p=p@np.array([[math.cos(a),math.sin(a)],[-math.sin(a),math.cos(a)]]); p*=LANDAU['h']/np.ptp(p[:,1]); return s,p-(p.max(0)+p.min(0))/2
def landau(col,lod):
    s,q=landau_spine(26 if lod else 220); y=LANDAU['c'][0]+q[:,0]; z=LANDAU['c'][1]+q[:,1]; x,N=S.side(y,z); P=np.stack([x,y,z],1)+N*.0105
    T=np.gradient(P,axis=0);T/=np.linalg.norm(T,axis=1,keepdims=True);B=np.cross(N,T);B/=np.linalg.norm(B,axis=1,keepdims=True)
    hw=.0052+.0098*(1-np.abs(s)**1.6)**.8; ht=.0055+.0060*(1-np.abs(s)**1.8)

    a=np.linspace(0,np.pi,4 if lod else 17); su=np.cos(a); sv=np.sin(a)**.62*(.80+.20*np.exp(-(su/.30)**2)); su=np.r_[su,-.90,.90]; sv=np.r_[sv,-.10,-.10]; k=len(su); n=len(s)
    V=(P[:,None]+B[:,None]*(su[None,:]*hw[:,None])[...,None]+N[:,None]*(sv[None,:]*ht[:,None])[...,None]).reshape(-1,3)
    F=[(i*k+j,i*k+(j+1)%k,(i+1)*k+(j+1)%k,(i+1)*k+j) for i in range(n-1) for j in range(k)]+[tuple(range(k)),tuple((n-1)*k+j for j in range(k))]
    parts=[(V,F)]
    def lathe(c,nn,prof,m):
        t=np.cross(nn,[0,0,1.]);t/=np.linalg.norm(t);b=np.cross(nn,t);w=np.linspace(0,2*np.pi,m,endpoint=False);v=[c+nn*h+(t*math.cos(q)+b*math.sin(q))*r for r,h in prof for q in w];L=len(prof)
        return np.array(v),[(i*m+j,i*m+(j+1)%m,(i+1)*m+(j+1)%m,(i+1)*m+j) for i in range(L-1) for j in range(m)]+[tuple(range(m)),tuple((L-1)*m+j for j in range(m))]
    m=6 if lod else 32; ball=[(.0100*math.sin(a),.0052-.0100*math.cos(a)) for a in np.linspace(.35,np.pi-.05,3 if lod else 12)]
    for i in (0,-1): parts.append(lathe(P[i],N[i],ball,m))
    i=n//2; h0=ht[i]; med=[(.0215,-.002),(.0225,.002),(.0225,h0-.001),(.0212,h0+.0014),(.0190,h0+.0022),(.0178,h0+.0012),(.0165,h0+.0012),(.0150,h0+.0036),(.0105,h0+.0062),(.0055,h0+.0074),(.0006,h0+.0077)]
    parts.append(lathe(P[i],N[i],med,m))
    feet=[]; rub=[]
    for f in (.085,.5,.915):
        i=int(f*(n-1)); c=P[i]-N[i]*.0105; r=.0072 if f!=.5 else .0125; feet.append(lathe(c,N[i],[(r+.0016,.0010),(r+.0016,.0024),(r,.0040),(r,.0130)],m)); rub.append(lathe(c,N[i],[(r+.0030,-.0012),(r+.0030,.0010),(r+.0022,.0016),(r+.0004,.0016)],m))
    for sd,sx in (('R',1),('L',-1)):
        for nm,ps,mt in (('LANDAU_'+sd,parts+([] if lod else feet),'H_chrome'),('LANDAU_PAD_'+sd,rub,'H_rubber'))[:1 if lod else 2]:
            v,f=join(ps)
            if sx<0: v,f=flipx(v,f)
            fixn(link(col,nm,v,f,mt,BODY))

def at(edge,u,v):
    """render script"""
    o=S.outline(edge,300); a,b=o.min(0),o.max(0); return (a[0]+(b[0]-a[0])*u,a[1]+(b[1]-a[1])*v)
def cabin(col):
    """render script"""
    root=pivot(ROOT,col); y=float(_a[0]+_b[0])/2; z=float(_b[1])-.008; xs=float(S.side(y,z)[0])-.014
    if not root.get('cabin') and 'h_knobs' not in root: root['cabin']=.15
    if 'cabin' not in root: root['cabin']=0.
    for n,p,to,sx,w in (('CABIN_GLOW_R',(.30,y,1.735),(.05,y,.7),.05,18.),('CABIN_GLOW_L',(-.30,y,1.735),(-.05,y,.7),.05,18.),('CABIN_DRAPE_R',(xs,y,z),(xs-.035,y,z-.5),.010,15.),('CABIN_DRAPE_L',(-xs,y,z),(-xs+.035,y,z-.5),.010,15.)):
        o=bpy.data.objects.get(n)
        if o: bpy.data.objects.remove(o)
        l=bpy.data.lights.new(n,'AREA'); l.shape='RECTANGLE'; l.size=1.55; l.size_y=sx; l.color=(1.,.66,.36); o=bpy.data.objects.new(n,l); col.objects.link(o); o.location=p
        dn=(Vector(to)-Vector(p)).normalized(); ax=Vector((0,1,0)); from mathutils import Matrix; o.rotation_euler=Matrix((ax,(-dn).cross(ax),-dn)).transposed().to_euler(); hang(o,BODY,col)
        o.visible_camera=False; o.visible_glossy=False; o.visible_transmission=False
        f=l.driver_add('energy'); d=f.driver; d.type='AVERAGE'; v=d.variables.new(); v.type='SINGLE_PROP'; v.targets[0].id=root; v.targets[0].data_path='["cabin"]'
        for m in list(f.modifiers): f.modifiers.remove(m)
        m=f.modifiers.new('GENERATOR'); m.poly_order=1; m.coefficients=(0.,w)
def build(col,lod=False):
    b=(.016,.024,.018)
    pane(col,'windshield','GLASS_WS',BODY,'H_glass_wind',.005,(.030,.052,.034),None,False,lod)
    for sd,l in (('R',False),('L',True)):
        pane(col,'win_f','GLASS_F'+sd,'DOOR_F'+sd,'H_glass_clear',.004,(.0,.0,.0),(at('win_f',.26,.50),-24,.23) if l else None,l,lod)
        pane(col,'win_r','GLASS_R'+sd,'DOOR_R'+sd,'H_glass_dark',.004,(.0,.0,.0),(at('win_r',.30,.36),14,.23) if not l else None,l,lod)
        pane(col,'win_side','GLASS_SIDE_'+sd,BODY,'H_glass_dark',.004,b,(at('win_side',.27,.42),-12,.23) if not l else (at('win_side',.75,.46),20,.23),l,lod)
    pane(col,'rear_glass','GLASS_REAR','DOOR_REAR','H_glass_dark',.004,b,(at('rear_glass',.77,.43),18,.23),False,lod)
    curtains(col,lod); landau(col,lod)
    if not lod: cabin(col)
    return col
