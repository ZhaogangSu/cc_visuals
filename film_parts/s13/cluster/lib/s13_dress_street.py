"""render script"""
import bpy,math
import numpy as np
from mathutils import Vector
WHERE='street'
D=bpy.data
MH=(-4.95,-7.80)
GAP=-1.85
A0=-.150

def ss(x,a,b):
    t=np.clip((np.asarray(x,'f8')-a)/(b-a),0,1);return t*t*(3-2*t)
_L={}
def vn(x,y,sc,seed):
    """render script"""
    if seed not in _L:_L[seed]=np.random.default_rng(seed).normal(0,1,(256,256))
    r=_L[seed];x=np.asarray(x)/sc+101.3;y=np.asarray(y)/sc+103.7;i=np.floor(x).astype(int);j=np.floor(y).astype(int);u=x-i;v=y-j;u=u*u*(3-2*u);v=v*v*(3-2*v);i=i%255;j=j%255
    return (r[j,i]*(1-u)+r[j,i+1]*u)*(1-v)+(r[j+1,i]*(1-u)+r[j+1,i+1]*u)*v
def fb(x,y,sc,seed,n=4):
    o=0.;a=1.;t=0.
    for k in range(n):o=o+a*vn(x,y,sc/2**k,seed+k);t+=a*a;a*=.55
    return o/math.sqrt(t)
_I={}
def scan(x,y,tile,name='st_clump_h.jpg',ox=0,oy=0):
    """render script"""
    if name not in _I:
        i=D.images[name];w,h=i.size;p=np.empty(w*h*4,'f4');i.pixels.foreach_get(p);_I[name]=p.reshape(h,w,4)[...,0][::2,::2].copy()
    a=_I[name];h,w=a.shape;x=(np.asarray(x)+ox)/tile*w;y=(np.asarray(y)+oy)/tile*h;i=np.floor(x).astype(int);j=np.floor(y).astype(int);u=x-i;v=y-j;I0,J0,I1,J1=i%w,j%h,(i+1)%w,(j+1)%h
    return (a[J0,I0]*(1-u)+a[J0,I1]*u)*(1-v)+(a[J1,I0]*(1-u)+a[J1,I1]*u)*v
def fill(me,v,f,smooth=True,mats=None,mi=None,attrs=None,uv=None):
    """render script"""
    me.clear_geometry();F=f if isinstance(f,list) else[f];F=[np.asarray(q,'i4') for q in F if len(q)];v=np.asarray(v,'f4').reshape(-1,3)
    me.vertices.add(len(v));me.vertices.foreach_set('co',v.ravel());idx=np.concatenate([q.ravel() for q in F]);n=np.concatenate([np.full(len(q),q.shape[1],'i4') for q in F]);st=np.r_[0,np.cumsum(n)[:-1]].astype('i4')
    me.loops.add(len(idx));me.loops.foreach_set('vertex_index',idx);me.polygons.add(len(n));me.polygons.foreach_set('loop_start',st)
    if mats is not None:
        me.materials.clear()
        for m in mats:me.materials.append(m)
    if mi is not None:me.polygons.foreach_set('material_index',np.asarray(mi,'i4'))
    me.polygons.foreach_set('use_smooth',np.full(len(n),bool(smooth)) if np.isscalar(smooth) else np.asarray(smooth,bool))
    for k,a in(attrs or {}).items():
        t=me.attributes.new(k,'FLOAT','POINT');t.data.foreach_set('value',np.asarray(a,'f4').ravel())
    if uv is not None:
        u=me.uv_layers.new(name='UV');u.data.foreach_set('uv',np.asarray(uv,'f4')[idx].ravel())
    me.update(calc_edges=True);me.validate();return me
def quads(nx,ny,off=0):
    I=np.arange(nx*ny).reshape(ny,nx)+off;return np.stack([I[:-1,:-1],I[:-1,1:],I[1:,1:],I[1:,:-1]],-1).reshape(-1,4)
def new(name,v,f,**kw):
    o=D.objects.new(name,fill(D.meshes.new(name),v,f,**kw));COL().objects.link(o);return o
def COL():
    c=D.collections.get('ST_街景')
    if not c:c=D.collections.new('ST_街景');bpy.context.scene.collection.children.link(c)
    return c
class Geo:
    """render script"""
    def __init__(s):s.v=[];s.f={3:[],4:[]};s.m={3:[],4:[]};s.s={3:[],4:[]};s.n=0
    def add(s,v,f,m=0,smooth=False):
        k=len(f[0]);s.v.append(np.asarray(v,'f8').reshape(-1,3));s.f[k]+=[[i+s.n for i in q] for q in f];s.m[k]+=[m]*len(f);s.s[k]+=[smooth]*len(f);s.n+=len(s.v[-1])
    def box(s,a,b,m=0,ch=.0015):
        """render script"""
        a,b=np.array(a,float),np.array(b,float);a,b=np.minimum(a,b),np.maximum(a,b);c=np.minimum(ch,(b-a)*.3);v=[];
        for ax in range(3):
            for sg in(0,1):
                p,q=[i for i in range(3) if i!=ax]
                for i,j in((0,0),(1,0),(1,1),(0,1)):
                    w=np.empty(3);w[ax]=(a,b)[sg][ax];w[p]=(a[p]+c[p],b[p]-c[p])[i];w[q]=(a[q]+c[q],b[q]-c[q])[j];v.append(w)
        v=np.array(v);ce=(a+b)/2;F=[[k*4+i for i in range(4)] for k in range(6)]
        for ax in range(3):
            for s1 in(0,1):
                for s2 in(0,1):
                    p,q=[i for i in range(3) if i!=ax];e=[]
                    for face_ax,sg,oth,so in((p,s1,q,s2),(q,s2,p,s1)):
                        k=face_ax*2+sg;r=[i for i in range(k*4,k*4+4) if abs(v[i][oth]-((a,b)[so][oth]+(c[oth] if so==0 else -c[oth])))<1e-9];r.sort(key=lambda i:v[i][ax]);e.append(r)
                    F.append([e[0][0],e[0][1],e[1][1],e[1][0]])
        T=[];
        for sx in(0,1):
            for sy in(0,1):
                for sz in(0,1):
                    t=[]
                    for ax,sg in((0,sx),(1,sy),(2,sz)):
                        co=np.array([(a,b)[q][i] for i,q in enumerate((sx,sy,sz))]);t.append(min(range((ax*2+sg)*4,(ax*2+sg)*4+4),key=lambda i:np.abs(v[i]-co).sum()))
                    T.append(t)
        def fix(L):
            o=[]
            for f in L:
                n=np.cross(v[f[1]]-v[f[0]],v[f[2]]-v[f[0]]);o.append(f if n@(v[f].mean(0)-ce)>0 else f[::-1])
            return o
        n0=s.n;s.add(v,fix(F),m);s.f[3]+=[[i+n0 for i in q] for q in fix(T)];s.m[3]+=[m]*8;s.s[3]+=[False]*8
    def tube(s,pts,r,m=0,n=10,cap=True):
        P=np.asarray(pts,float);R=np.broadcast_to(np.asarray(r,float),(len(P),));t=np.gradient(P,axis=0) if len(P)>2 else np.repeat(P[1:]-P[:1],2,0);t/=np.linalg.norm(t,axis=1)[:,None]+1e-12;up=np.array([0,0,1.]) if abs(t[0][2])<.9 else np.array([0,1.,0]);v=[]
        for p,d,q in zip(P,t,R):
            a=np.cross(d,up);a/=np.linalg.norm(a)+1e-12;b=np.cross(d,a);w=np.arange(n)*2*math.pi/n;v.append(p+q*(np.cos(w)[:,None]*a+np.sin(w)[:,None]*b))
        s.add(np.concatenate(v),[[i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j] for i in range(len(P)-1) for j in range(n)],m,True)
        if cap:
            for i,rv in((0,-1),(len(P)-1,1)):
                k=s.n;s.add(np.r_[v[i],P[i:i+1]],[[j,(j+1)%n,n][::rv] for j in range(n)],m)
    def board(s,a,b,L,W,r,m=0,skew=0.,broke=0.):
        """render script"""
        a,b=np.array(a,float),np.array(b,float);T=3-L-W;n=max(4,int((b[L]-a[L])/.03));k=9;t=np.linspace(0,1,n);w=np.linspace(0,1,k);le=b[L]-a[L];jag=r.uniform(.25,1,k)*broke;end=le-jag;sd=r.uniform(0,90);V=[]
        for z in(0,1):
            for j,q in enumerate(w):
                p=np.empty((n,3));p[:,L]=a[L]+t*end[j];ed=.004*vn(p[:,L]*1.,0*t+sd,.22,650)*((j==0)-(j==k-1.));p[:,W]=a[W]+q*(b[W]-a[W])+ed;p[:,T]=(a,b)[z][T]+.0022*vn(p[:,L],0*t+q*.3+sd,.35,651)+.0012*vn(p[:,L],0*t+q*2+sd,.05,652);V.append(p)
        V=np.concatenate(V);c=V.mean(0);d=V-c;V[:,L]=c[L]+d[:,L]*math.cos(skew)-d[:,W]*math.sin(skew);V[:,W]=c[W]+d[:,L]*math.sin(skew)+d[:,W]*math.cos(skew);I=np.arange(2*k*n).reshape(2,k,n);F=[]
        def add(A):F.extend(np.stack([A[:-1,:-1],A[:-1,1:],A[1:,1:],A[1:,:-1]],-1).reshape(-1,4).tolist())
        add(I[0]);add(I[1][::-1]);add(np.stack([I[1][0],I[0][0]]));add(np.stack([I[0][-1],I[1][-1]]));add(np.stack([I[0][:,0],I[1][:,0]]));add(np.stack([I[1][:,-1],I[0][:,-1]]))
        f=np.array(F);nn=np.cross(V[f[:,1]]-V[f[:,0]],V[f[:,2]]-V[f[:,0]]);g0=f[:(n-1)*(k-1)];m0=np.cross(V[g0[:,1]]-V[g0[:,0]],V[g0[:,2]]-V[g0[:,0]]).sum(0)[T]
        if m0>0:f=f[:,::-1]
        s.add(V,f.tolist(),m);o=r.uniform(0,1,2);s.g=getattr(s,'g',{});s.g[len(s.v)-1]=(V[:,W]/1.15+V[:,T]/1.15+o[0],V[:,L]/1.15+o[1],r.random(),np.clip(np.maximum(1-np.abs(V[:,L]-V[:,L].min())/.025,1-np.abs(V[:,L]-V[:,L].max())/.02),0,1))
    def grain(s):
        o=dict(gu=[],gv=[],bid=[],end=[])
        for i,v in enumerate(s.v):
            q=getattr(s,'g',{}).get(i);z=np.zeros(len(v))
            for k,a in zip(o,q or(z,z,0,z)):o[k].append(z+a)
        return {k:np.concatenate(a) for k,a in o.items()}
    def into(s,me,mats,**kw):
        F=[np.array(s.f[k],'i4') for k in(4,3) if s.f[k]];mi=s.m[4]+s.m[3];sm=s.s[4]+s.s[3];return fill(me,np.concatenate(s.v),F,smooth=sm,mats=mats,mi=mi,**kw)
_ico=None
def rocks(P,S,seed,cuts=7,sub=1,flat=.75):
    """render script"""
    import bmesh
    b=bmesh.new();bmesh.ops.create_icosphere(b,subdivisions=sub,radius=1);b.verts.ensure_lookup_table();V=np.array([q.co[:] for q in b.verts]);F=np.array([[q.index for q in f.verts] for f in b.faces]);b.free()
    r=np.random.default_rng(seed);n=len(P);v=np.repeat(V[None],n,0)
    for k in range(cuts):
        d=r.normal(0,1,(n,3));d/=np.linalg.norm(d,axis=1)[:,None];h=r.uniform(.45,.92,n);e=np.einsum('nij,nj->ni',v,d)-h[:,None];v-=np.maximum(e,0)[...,None]*d[:,None]
    v*=1+r.normal(0,.05,(n,len(V),1));v*=r.uniform(.65,1.25,(n,1,3))*np.array([1,1,flat]);a=r.uniform(0,6.28,n);c,s=np.cos(a),np.sin(a);x=v[...,0]*c[:,None]-v[...,1]*s[:,None];y=v[...,0]*s[:,None]+v[...,1]*c[:,None];v=np.stack([x,y,v[...,2]],-1)*np.asarray(S)[:,None,None]+np.asarray(P)[:,None]
    return v.reshape(-1,3),(F[None]+np.arange(n)[:,None,None]*len(V)).reshape(-1,3),np.repeat(np.arange(n),len(V))

LANES=[(-9.35,1),(-12.95,5)]
def ruts(x,y):
    """render script"""
    f=np.zeros_like(x);b=np.zeros_like(x);n0=np.zeros_like(x)
    for yc,sd in LANES:
        for k,(off,dep) in enumerate(((.0,1.),(.21,.85),(-.17,.7))):
            for q in(-.80,.80):
                c=yc+off+q+.13*vn(x,n0,6.5,sd*10+k)+.035*vn(x,n0,1.7,sd*10+k+5);s=np.abs(y-c)/.122;g=(1-ss(s+.16*vn(x,y,.10,71+k),.72,1.22))*dep*ss(vn(x,n0,3.1,sd*7+k),-1.7,-.7);f=np.maximum(f,g);b=np.maximum(b,np.exp(-((s-1.55)/.38)**2)*dep)
    return f,b*(1-f)
def pile(x,y,yc,hw,H,gap,sd):
    c=yc+.13*vn(x,0*x,1.9,sd);t=np.abs(y-c)/hw;g=.16+.84*ss(np.abs(x-gap)+.25*vn(x,0*x,.8,sd+1),.85,2.1);pr=1-ss(t+.16*fb(x,y,.34,sd+2,3),.10,1.05)
    return pr,(H+.42*H*vn(x,0*x,1.25,sd+4)+.26*H*vn(x,0*x,.42,sd+5))*g
def road(x,y):
    """render script"""
    c,c2=scan(x,y,1.9),scan(x,y,.83,ox=.3,oy=.5);n=fb(x,y,1.3,30);m=fb(x,y,.42,36)
    z=A0+.044+.013*n+.036*(c-.45)+.014*(c2-.5)+.006*m
    inlane=np.maximum(1-ss(np.abs(y+9.35),1.1,1.9),1-ss(np.abs(y+12.95),1.1,1.9));dirt=.16+.10*n+.30*inlane;f,b=ruts(x,y)
    fl=A0+.007+.011*c2+.005*m-.016*ss(fb(x,y,.9,44,3),.55,1.3);z=z*(1-f)+fl*f+b*(.016+.034*(c2-.3));dirt=np.maximum(dirt,np.maximum(f*(.88+.22*m),b*.66));ice=f*ss(fb(x,y,.55,48,3),-.9,.6);tr=f*1.
    for yc,hw,H,gap,sd in((-5.16,.50,.25,GAP,52),(-17.02,.42,.15,-1.55,62)):
        p,h=pile(x,y,yc,hw,H,gap,sd);e=p*(.16+h)+p*ss(h,.02,.12)*(.105*(c2-.42)+.05*(c-.45)+.022*m);k=ss(p,.02,.25);z=z*(1-k)+np.maximum(z,A0+e)*k;dirt=dirt*(1-k)+k*np.clip(.56+.24*fb(x,y,.6,sd+7,3)-.16*ss(z,.02,.20),.1,1)
    r=np.hypot(x-MH[0],y-MH[1])*(1+.11*vn(x,y,.33,80)+.05*vn(x,y,.11,81));k=1-ss(r,.56,.80);z=z*(1-k)+(A0-.03)*k;w=np.exp(-((r-.82)/.13)**2);dirt=np.maximum(dirt,.72*w);ice=np.maximum(ice,.9*w)
    k=ss(y,-4.74,-4.60);z=z*(1-k)-.03*k;return z,np.clip(dirt,0,1.1),np.clip(ice,0,1),tr
_steps=None
def side(x,y):
    """render script"""
    global _steps
    n=fb(x,y,1.5,90);z=.072+.013*n+.006*vn(x,y,.33,95)+.0025*vn(x,y,.09,96)+.040*np.exp(-np.clip(-.02-y,0,9)/.17)*ss(np.abs(x+1.95),1.25,1.7);dirt=.02+.05*ss(n,.4,1.8);ice=np.zeros_like(x)
    if _steps is None:
        r=np.random.default_rng(97);L=[]
        for a,b,ny in((-7.6,-3.5,(-2.9,-1.0)),(-.1,6.4,(-2.9,-1.7))):
            for t in range(9):
                yy=r.uniform(*ny);xx=a+r.uniform(0,.7);sd=1 if r.random()<.5 else -1;k=0
                while xx<b:L.append((xx,yy+sd*(.09 if k%2 else -.09)+r.normal(0,.03),r.normal(0,.13),r.uniform(.014,.040)));xx+=r.normal(.70,.05);k+=1
        _steps=L
    for a,b,t,d in _steps:
        k=np.where((np.abs(x-a)<.3)&(np.abs(y-b)<.25))
        if not len(k[0]):continue
        u,v=x[k]-a,y[k]-b;c,s=math.cos(t),math.sin(t);u,v=u*c+v*s,-u*s+v*c;q=np.hypot(u/.155,v/.060)+.10*vn(x[k],y[k],.05,99);i=1-ss(q,.62,1.18);fade=1-(1-ss(abs(a-GAP),1.7,2.5))*.8
        z[k]+=fade*(-d*i+.30*d*np.exp(-((q-1.35)/.22)**2));dirt[k]=np.maximum(dirt[k],.30*i*fade)
    e=np.minimum(np.minimum(x-.34,3.12-x),y+1.55)+.07*vn(x,y,.24,101)+.025*vn(x,y,.08,102);k=ss(e,-.035,.045);w=np.exp(-((e+.09)/.07)**2);wet=fb(x,y,.5,104,3);z=z*(1-k)+(-.006+.013*ss(wet,-.2,1.1)+.007*(scan(x,y,.7)-.4))*k+w*.045*(.6+scan(x,y,.6,oy=.2));dirt=np.maximum(dirt,np.maximum(k*.62,w*.34));ice=np.maximum(ice,k*ss(-wet,-.7,.3)*.8)
    g=ss(y,-.62,-.05)*ss(1.42-np.abs(x+1.95),.0,.25);z-=g*.018;dirt=np.maximum(dirt,.17*g);ice=np.maximum(ice,.30*g*ss(vn(x,y,.21,107),-.2,1.2))
    k=1-ss(y,-4.79,-4.55+.0);z=z*(1-k)-.10*k;return z,np.clip(dirt,0,1),np.clip(ice,0,1),np.zeros_like(x)
def lines(a,b,fine,step=.026,far=.16):
    """render script"""
    o=[fine[0]];s=step
    while o[-1]>a:s=min(far,s*1.06);o.append(o[-1]-s)
    o=o[::-1];o+=list(np.arange(fine[0]+step,fine[1],step));s=step
    while o[-1]<b:s=min(far,s*1.06);o.append(o[-1]+s)
    o=np.array(o);o[0],o[-1]=a,b;return o
class Fresh:
    """render script"""
    def __init__(s,o):
        s.o=o;n=len(o.data.vertices);c=np.empty(n*3,'f4');(o.data.shape_keys.key_blocks[0].data if o.data.shape_keys else o.data.vertices).foreach_get('co',c);c=c.reshape(-1,3)
        s.nx=int(np.argmax(np.abs(np.diff(c[:,1]))>1e-6))+1;s.ny=n//s.nx;s.c=c.astype('f8');s.x=s.c[:s.nx,0];s.y=s.c[::s.nx,1];s.z=s.c[:,2].reshape(s.ny,s.nx)
        s.dent=np.zeros(n,'f4');a=o.data.attributes.get('dent')
        if a:a.data.foreach_get('value',s.dent)
        s.dent=s.dent.reshape(s.ny,s.nx)
    def inside(s,x,y,m=0):return(x>s.x[0]+m)&(x<s.x[-1]-m)&(y>s.y[0]+m)&(y<s.y[-1]-m)
    def at(s,a,x,y):
        i=np.clip(np.searchsorted(s.x,x)-1,0,s.nx-2);j=np.clip(np.searchsorted(s.y,y)-1,0,s.ny-2);u=np.clip((x-s.x[i])/(s.x[i+1]-s.x[i]),0,1);v=np.clip((y-s.y[j])/(s.y[j+1]-s.y[j]),0,1);return(a[j,i]*(1-u)+a[j,i+1]*u)*(1-v)+(a[j+1,i]*(1-u)+a[j+1,i+1]*u)*v
def old_grid(o):
    c=np.empty(len(o.data.vertices)*3,'f4');o.data.vertices.foreach_get('co',c);return c.reshape(-1,3)
def surf(x,y,fr=None):
    """render script"""
    x,y=np.asarray(x,float),np.asarray(y,float);z=np.where(y>-4.70,side(x,y)[0],np.maximum(road(x,y)[0],A0))
    if fr:k=fr.inside(x,y,.1);z=np.where(k,fr.at(fr.z,x,y),z)
    return z

def snow_mats():
    """render script"""
    G_=D.node_groups['ST_SNOW']
    def wire(m,dirt=0.,keep=False):
        t=m.node_tree;p=t.nodes['Principled BSDF'];L=t.links.new;g=t.nodes.get('雪组') or t.nodes.new('ShaderNodeGroup');g.node_tree=G_;g.name='雪组';g.inputs['Dirt'].default_value=dirt;m['done']=1;o=g.outputs
        mixer=p.inputs['Base Color'].links[0].from_node if keep and p.inputs['Base Color'].is_linked else None
        if mixer:L(o['Color'],mixer.inputs[6])
        else:L(o['Color'],p.inputs['Base Color'])
        for a,b in(('Roughness','Roughness'),('Normal','Normal'),('Subsurface','Subsurface Weight'),('Sparkle','Coat Weight'),('SparkleNormal','Coat Normal')):L(o[a],p.inputs[b])
        p.inputs['Coat Roughness'].default_value=.16;p.inputs['IOR'].default_value=1.31;p.inputs['Coat IOR'].default_value=1.31;p.inputs['Subsurface Scale'].default_value=.012;p.inputs['Subsurface Radius'].default_value=(1,1.12,1.3)
        if 'Geometry' not in t.nodes:t.nodes.new('ShaderNodeNewGeometry').name='Geometry'
    for n,d in(('雪',0.),('雪_净',0.),('马路脏雪',0.)):
        if n in D.materials:wire(D.materials[n],d)
    m=D.materials.get('新雪')
    if m and '帧' in m.node_tree.nodes:wire(m,0.,True)

def ground(O,fr):
    fx=(-7.2,3.4);xs=lines(-26,26,fx,.026,.17);ys=np.r_[np.arange(-17.4,-4.72,.026),-4.70,-4.58];X,Y=np.meshgrid(xs,ys);Z,di,ic,tr=road(X,Y)
    oldc=old_grid(O['雪_马路']);ox=np.unique(oldc[:,0].round(4));oy=np.unique(oldc[:,1].round(4));sc=old_grid(O['雪_人行道近'])
    def under(X,Y,Z):
        if not fr:return Z
        d=np.minimum(np.minimum(X-fr.x[0],fr.x[-1]-X),np.minimum(Y-fr.y[0],fr.y[-1]-Y+.3));return Z-.16*ss(d,.22,.50)
    if fr:
        FX,FY=np.meshgrid(fr.x,fr.y);kr=FY<-4.70;H=np.where(kr,road(FX,FY)[0],side(FX,FY)[0]);dx=np.minimum(FX-fr.x[0],fr.x[-1]-FX);b=1-ss(dx+.10*vn(FX,FY,.3,110),.10,.95)
        far=1-ss(FY,fr.y[0],fr.y[0]+.45);b=np.maximum(b,far);f,bm=ruts(FX,FY);ff,D_,I_,T_=road(FX,FY);_,Ds,Is,_=side(FX,FY)
        rut=(1-ss(FY,-5.9,-5.5))*(1-b)

        w=ss(FY,-10.95,-10.35)*(1-ss(FY,-5.95,-5.2));T=A0+.078+.010*fb(FX,FY,1.2,130,3)+.006*vn(FX,FY,.16,3)+.0025*vn(FX,FY,.05,4);d0=np.where(fr.z>T+.03,(T-fr.z)*w,0) if (fr.z[(fr.y>-9.5)&(fr.y<-7)]>-.02).mean()>.5 else 0*FX
        fr.z=fr.z+d0
        dz=(H+.004-fr.z)*b-rut*(.017*f-.010*bm)*(1-.6*fr.dent)+rut*.010*(scan(FX,FY,1.3)-.45)
        lo=np.where(kr,A0+.004,-9);dz=np.maximum(fr.z+dz,np.minimum(lo,fr.z))-fr.z
        dz=np.where((fr.dent>.02)&(b<.4),np.minimum(dz,.002),dz)
        me=fr.o.data;kbs=me.shape_keys.key_blocks if me.shape_keys else []
        for tgt in[me.vertices,*[k.data for k in kbs]]:c=np.empty(len(me.vertices)*3,'f4');tgt.foreach_get('co',c);c[2::3]+=(dz+d0).ravel().astype('f4');c[2::3]=np.where(kr.ravel(),np.maximum(c[2::3],A0+.003),c[2::3]);tgt.foreach_set('co',c)
        me.update();fr.z=fr.z+dz
        w=np.maximum(b,rut*0);dirt=np.where(kr,D_,Ds)*b+(1-b)*np.where(kr,np.clip(.01+.32*f+.14*bm+.07*fb(FX,FY,1.1,120,3),0,.6),Ds);dirt*=1-.5*fr.dent;ice=np.where(kr,I_*(b+.25*(1-b)),Is)*(1-fr.dent);tread=T_*(b+.30*(1-b))*(1-fr.dent)
        for n,a in(('dirt',dirt),('ice',ice),('tread',tread)):
            t=me.attributes.get(n) or me.attributes.new(n,'FLOAT','POINT');t.data.foreach_set('value',a.astype('f4').ravel())
    mr,ms=D.materials['马路脏雪'],D.materials['雪'];fill(O['雪_马路'].data,np.stack([X,Y,under(X,Y,Z)],-1),quads(len(xs),len(ys)),mats=[mr],attrs=dict(dirt=di,ice=ic,tread=tr))
    xs=lines(-7,6.5,(-4.6,3.4),.024,.07);ys=np.r_[np.arange(-4.79,-.07,.024),-.045,-.02];X,Y=np.meshgrid(xs,ys);Z,di,ic,_=side(X,Y);fill(O['雪_人行道近'].data,np.stack([X,Y,under(X,Y,Z)],-1),quads(len(xs),len(ys)),mats=[ms],attrs=dict(dirt=di,ice=ic))

def bits(O,fr,M):
    """render script"""
    r=np.random.default_rng(200)
    seen={}
    for o in O:
        if o.name.startswith('碎雪块') and o.type=='MESH':seen.setdefault(o.data.name,[]).append(o)
    for k,(n,L) in enumerate(sorted(seen.items())):
        v,f,_=rocks([(0,0,0)],[1.],210+k,cuts=11,sub=3,flat=.9);v=v*(1+.05*vn(v[:,0:1]+k,v[:,1:2]+v[:,2:3],.23,215));fill(D.meshes[n],v,f,smooth=False,mats=[D.materials['雪']],attrs=dict(dirt=np.full(len(v),(.30,.52,.68,.42,.80)[k%5]),ice=np.full(len(v),(.0,.1,.35,.0,.2)[k%5])))
        P=np.array([o.location[:] for o in L]);z=surf(P[:,0],P[:,1],fr)
        for o,q in zip(L,z):
            if o.location.y>-17.4 and o.location.x<26:o.location.z=float(q)+.25*o.scale.z
    n=9000;x=r.uniform(-9,5.5,n);y=r.uniform(-17.2,-4.6,n);f,b=ruts(x,y);p1,_=pile(x,y,-5.16,.62,.25,GAP,52);p2,_=pile(x,y,-17.02,.55,.15,-1.55,62);w=.10+.95*b+.75*p1+.6*p2+.12*f;k=r.random(n)<w;x,y=x[k],y[k]
    q=np.clip(r.lognormal(-4.75,.55,len(x)),.0035,.034)*(1+.7*(np.abs(y+5.2)<.6))
    if fr:k=~(fr.inside(x,y,.55)&((fr.at(fr.dent,x,y)>.01)|(r.random(len(x))<.85)));x,y,q=x[k],y[k],q[k]
    k=np.hypot(x-MH[0],y-MH[1])>.62;x,y,q=x[k],y[k],q[k]
    z=surf(x,y,fr)+q*.25;d=np.clip(r.normal(.55,.22,len(x)),.05,1)
    if fr:d=np.where(fr.inside(x,y,.5),d*.22,d)
    for i,(k,sub) in enumerate(((q>=.013,2),(q<.013,1))):
        v,fa,w=rocks(np.stack([x,y,z],-1)[k],q[k],230+i,cuts=6,sub=sub);new(f'ST_冰碴{i}',v,fa,smooth=False,mats=[D.materials['雪']],attrs=dict(dirt=d[k][w],ice=(r.random(k.sum())<.25)[w]*.5))
    n=5200;c=np.array([(-2.6,-.5),(-1.4,-.75),(-2.0,-1.3),(.9,-.8),(1.7,-.6),(2.6,-.9),(1.3,-1.3)]);i=r.integers(0,len(c),n);x=c[i,0]+r.normal(0,.42,n);y=c[i,1]+r.normal(0,.27,n);k=(y<-.05)&(y>-2.2)&(x<3.4);x,y=x[k],y[k]
    if fr:k=~(fr.inside(x,y)&(fr.at(fr.dent,x,y)>.05));x,y=x[k],y[k]
    q=r.uniform(.0011,.0030,len(x));v,fa,_=rocks(np.stack([x,y,surf(x,y,fr)+q*.35],-1),q,240,cuts=5,sub=1,flat=1.);new('ST_盐粒',v,fa,smooth=False,mats=[M['盐']])

    cx,cy=MH;g=Geo();R=.405
    def ring(rs,zs,mm,N_=72):
        w=np.arange(N_)*2*math.pi/N_;v=np.concatenate([np.stack([cx+a*np.cos(w),cy+a*np.sin(w),np.full(N_,h)],-1) for a,h in zip(rs,zs)]);g.add(v,[[i*N_+j,i*N_+(j+1)%N_,(i+1)*N_+(j+1)%N_,(i+1)*N_+j][::-1] for i in range(len(rs)-1) for j in range(N_)],mm,False)
    t=A0+.004;ring([R+.085,R+.080,R+.012,R+.008,R+.006],[t-.012,t+.003,t+.004,t+.001,t-.03],0);ring([R,R-.004,R-.03,R-.033,.001],[t-.03,t+.002,t+.002,t-.004,t-.004],0)
    for i in range(-9,10):
        for j in range(-9,10):
            a,b=i*.040,j*.040
            if math.hypot(a,b)<R-.055 and not(abs(abs(a)-.28)<.03 and abs(b)<.03):g.box((cx+a-.0135,cy+b-.0135,t-.006),(cx+a+.0135,cy+b+.0135,t+.002),0,.0025)
    for s in(-1,1):g.box((cx+s*.28-.022,cy-.010,t-.0055),(cx+s*.28+.022,cy+.010,t-.0035),1,.001)
    g.into(D.meshes.new('ST_井盖'),[M['铸铁'],M['橡胶']]);o=D.objects.new('ST_井盖',D.meshes['ST_井盖']);COL().objects.link(o)
    N_=96;w=np.arange(N_)*2*math.pi/N_;rs=np.linspace(R+.07,1.15,14);v=np.concatenate([np.stack([cx+a*np.cos(w),cy+a*np.sin(w),A0+.0012+0*w],-1) for a in rs]);new('ST_井边柏油',v,np.array([[i*N_+j,(i+1)*N_+j,(i+1)*N_+(j+1)%N_,i*N_+(j+1)%N_] for i in range(13) for j in range(N_)]),mats=[M['湿柏油']])

def cap_mesh(x0,x1,y0,y1,z0,h,seed,front=-1,droop=.35,gaps=()):
    """render script"""
    L=x1-x0;nx=max(8,min(420,int(L/.022)));xs=np.linspace(x0,x1,nx);W=y1-y0;yb,yf=(y1,y0) if front<0 else(y0,y1);s=-1 if front<0 else 1
    e=np.minimum(xs-x0,x1-xs)/max(.02,h*.7);en=np.sqrt(np.clip(1-(1-np.clip(e,0,1))**2,0,1));H=h*(1.+.30*vn(xs,0*xs+seed,.62,seed)+.14*vn(xs,0*xs,.17,seed+1))*(.12+.88*en);ov=.30*h*(1+.8*vn(xs,0*xs,.21,seed+2));dr=droop*h*np.clip(.55+.7*vn(xs,0*xs,.27,seed+3),0,1.7)
    for a,b in gaps:k=ss(xs+.03*vn(xs,0*xs,.05,seed+5),a-.03,a+.03)*ss(-xs+.03*vn(xs,0*xs,.06,seed+6),-b-.03,-b+.03);H*=1-.86*k;ov*=1-k;dr*=1-k;ov-=k*W*.35
    T=[(0,0,0,0),(.02,.62,0,0),(.12,.90,0,0),(.30,1.,0,0),(.52,1.02,0,0),(.72,.97,.1,0),(.88,.84,.45,.05),(.97,.62,.85,.2),(1.,.36,1.,.55),(1.,.12,.9,.95),(.985,.0,.55,1.),(.95,.0,.15,.55),(.90,.0,.0,.0)]
    v=[]
    for k,(a,b,c,d) in enumerate(T):v.append(np.stack([xs+.006*vn(xs,0*xs+k,.05,seed+8),yb+s*(W*a+ov*c),z0+H*b-dr*d+(.05*h*vn(xs,0*xs+k*.6,.09,seed+9) if 1<k<9 else 0)],-1))
    f=quads(nx,len(T));f=f if s<0 else f[:,::-1];n=nx;E=[]
    for side_,rv in((0,1),(nx-1,-1)):E+=[[side_+k*n,side_+(k+1)*n,side_][::rv] for k in range(1,len(T)-1)]
    return np.concatenate(v),[f[:,::-1],np.array(E)]
def icicles(P,Ls,seed,M,name):
    """render script"""
    r=np.random.default_rng(seed);V=[];F=[];C=[];n=0;na=9;nz=18
    for p,L in zip(P,Ls):
        t=np.linspace(0,1,nz);R=.0085*(L/.16)**.45;ph=r.uniform(0,6,3);q=R*(1-t)**.72*(1+.10*np.sin(t*L*2*math.pi/.011+ph[0])+.12*np.sin(t*7+ph[1]))+.0014;q[0]*=1.9;q[1]*=1.25;q[-2]=.0021;q[-1]=.0004;bx,by=r.normal(0,.012,2)*L*4;w=np.arange(na)*2*math.pi/na
        el=1+.16*np.cos(2*w+ph[2]);v=np.stack([p[0]+bx*t[:,None]**2+q[:,None]*np.cos(w)*el,p[1]+by*t[:,None]**2+q[:,None]*np.sin(w)*el,p[2]+.004-L*t[:,None]+0*w],-1);V.append(v.reshape(-1,3));I=np.arange(nz*na).reshape(nz,na)+n
        F.append(np.stack([I[:-1],np.roll(I[:-1],-1,1),np.roll(I[1:],-1,1),I[1:]],-1).reshape(-1,4)[:,::-1]);C.append(np.repeat(np.clip(.95-t*1.1,0,1)*r.uniform(.3,1),na));n+=nz*na
    return new(name,np.concatenate(V),np.concatenate(F),mats=[M['冰']],attrs=dict(core=np.concatenate(C)))
def sign(O,M):
    M['招牌'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=.80
    t=M['招牌'].node_tree;e=t.nodes['Principled BSDF'].inputs['Emission Color']
    if e.is_linked and '深绿' not in t.nodes:h=t.nodes.new('ShaderNodeHueSaturation');h.name='深绿';h.inputs['Saturation'].default_value=1.22;h.inputs['Value'].default_value=.86;l=e.links[0].from_socket;t.links.new(l,h.inputs['Color']);t.links.new(h.outputs[0],e)
    """福旺灯箱：三块亚克力微微鼓着，铝压条，侧面，顶上的雪，冰凌"""
    o=O['福旺招牌'];xs=[];ys=np.linspace(-.64,.64,17);nx=97;x=np.linspace(-3.39,3.39,nx);X,Y=np.meshgrid(x,ys);pw=6.78/3;u=((X+3.39)/pw)%1;u=np.where(X>3.38,1,u);b=.0075*(1-(2*u-1)**4)*(1-(Y/.64)**4)+.0016*vn(X,Y,.6,300);uv=np.stack([(X+3.39)/6.78,(Y+.64)/1.28],-1).reshape(-1,2)
    fill(o.data,np.stack([X,Y,b],-1),quads(nx,17),mats=[M['招牌']],uv=uv);o.modifiers.clear()
    s=O['侧招牌']
    for q in s.material_slots:q.material=M['招牌']
    o=O['招牌箱.015'];o.modifiers.clear();g=Geo();a,b=(-3.45,-.10,-.65),(3.45,.11,.65);g.box(a,b,0,.004)
    for z0,z1 in((-.65,-.612),(.612,.65)):g.box((-3.45,-.137,z0),(3.45,-.095,z1),0,.003)
    for x0,x1 in((-3.45,-3.412),(3.412,3.45)):g.box((x0,-.1365,-.612),(x1,-.095,.612),0,.003)
    for x0 in(-1.13,1.13):g.box((x0-.011,-.1265,-.612),(x0+.011,-.10,.612),0,.002)
    for i in range(17):
        for z in(-.631,.631):xx=-3.36+i*.42;g.tube([(xx,-.1365,z),(xx,-.1405,z)],[.0062,.0048],1,8)
    for i in(-1,1):
        g.tube([(i*2.9,.02,.64),(i*2.9,.02,.80),(i*2.9,.10,.86),(i*2.9,.17,.86)],.011,1,8)
    g.into(o.data,[M['铝框'],M['旧铁']])
    o=O['招牌雪'];o.modifiers.clear();v,f=cap_mesh(-3.47,3.47,-.143,.125,-.062,.135,310,gaps=((1.62,2.36),));fill(o.data,v,f,mats=[D.materials['雪']],attrs=dict(dirt=.06+.10*np.clip(vn(v[:,0],v[:,2],.4,318),0,2)))
    r=np.random.default_rng(320);c=np.r_[r.normal(-3.0,.22,13),r.normal(-1.25,.30,17),r.normal(.35,.16,9),r.normal(2.0,.33,19),r.uniform(-3.4,3.4,26)];c=np.clip(c,-3.43,3.43);L=np.clip(r.lognormal(-2.45,.62,len(c)),.022,.36);L[55:]*=.45;c.sort();icicles([(x,-.283+r.normal(0,.004),2.212) for x in c],L,321,M,'ST_冰凌_招牌下')
    c=np.r_[r.uniform(-3.4,1.6,34),r.uniform(2.4,3.4,8)];icicles([(x,-.335+r.normal(0,.008),3.505) for x in c],np.clip(r.lognormal(-3.05,.45,len(c)),.02,.13),322,M,'ST_冰凌_招牌上')

def slats(x0,x1,z0,z1,seed,pitch=.0762,y=0.,dx=.024,dents=7,uvx=(-3.3,6.5),flip=False):
    """render script"""
    r=np.random.default_rng(seed);n=max(1,round((z1-z0)/pitch));pitch=(z1-z0)/n;nx=max(8,int((x1-x0)/dx)+1);xs=np.linspace(x0,x1,nx)
    T=[(.0,1.,1.),(.06,.98,1.),(.10,.55,.35),(.20,.20,.0),(.36,.03,0),(.52,.0,0),(.68,.05,0),(.82,.24,0),(.92,.62,.15),(.965,.90,.7)];Z=[];Y=[];S=[]
    for k in range(n):
        sag=.0016*vn(xs,0*xs+k*3.1,.9,seed+1)+.0011*r.normal();tw=.0022*vn(xs,0*xs+k*1.7,1.4,seed+2)
        for t,d,s in T:Z.append(z0+(k+t)*pitch+sag*(0<t<.96));Y.append(y+.0185*d+tw*(1-d));S.append(np.full(nx,s))
    Z.append(np.full(nx,z1));Y.append(np.full(nx,y+.0185));S.append(np.ones(nx));Z=np.array(Z);Y=np.array(Y);X=np.broadcast_to(xs,Z.shape);S=np.array(S)
    for i in range(dents):
        a,c=r.uniform(x0+.15,x1-.15),z0+(z1-z0)*r.beta(1.2,2.6);q=np.hypot((X-a)/r.uniform(.07,.24),(Z-c)/r.uniform(.05,.13));h=r.uniform(.006,.020);Y=Y+h*np.exp(-q**2)-.22*h*np.exp(-((q-1.6)/.5)**2)
    Y=Y+.0035*vn(X,Z,.75,seed+3)*ss(np.minimum(X-x0,x1-X),0,.12)
    U=(X-uvx[0])/uvx[1];U=1-U if flip else U;U=U%1.0;V=1-(2.24-Z)/2.24
    return np.stack([X,Y,Z],-1).reshape(-1,3),quads(nx,len(Z)),np.stack([U,V],-1).reshape(-1,2),S.ravel()
def bar(me,w,M,seed):
    """render script"""
    g=Geo();h=w/2;g.box((-h,-.020,-.036),(h,-.012,.046),0,.0015);g.box((-h,-.032,-.040),(h,.028,-.034),0,.0015);r=np.random.default_rng(seed);n=int(w/.03);xs=np.linspace(-h,h,n)
    P=[(-.024,-.040),(-.023,-.052),(-.014,-.064),(0,-.068),(.014,-.064),(.023,-.052),(.024,-.040)];v=np.concatenate([np.stack([xs,a+.0022*vn(xs,0*xs,.22,seed+1),c+(.0045*np.clip(vn(xs,0*xs+k,.31,seed+2),-1.2,.7) if c<-.045 else 0*xs)],-1) for k,(a,c) in enumerate(P)]);g.add(v,quads(n,len(P)).tolist(),1,True)
    for s in(-1,1):
        x=s*(h-.17);g.tube([(x-s*.11,-.031,.010),(x+s*.15,-.031,.010)],.0065,0,10)
        for q in(-.07,.03):g.box((x+s*q-.014,-.041,-.004),(x+s*q+.014,-.019,.024),0,.002)
        g.tube([(x-s*.02,-.031,.010),(x-s*.02,-.054,.004)],.0045,0,8)
        hx=s*w*.20;g.tube([(hx-.062,-.018,.012),(hx-.060,-.042,.012),(hx-.05,-.052,.012),(hx+.05,-.052,.012),(hx+.060,-.042,.012),(hx+.062,-.018,.012)],.0058,0,10)
        for q in(-.062,.062):g.box((hx+q-.012,-.0225,-.006),(hx+q+.012,-.019,.030),0,.001)
    g.box((-.050,-.024,-.024),(.050,-.019,.038),0,.002);g.tube([(0,-.022,.008),(0,-.0315,.008),(0,-.033,.008)],[.0165,.0165,.0145],2,24);g.box((-.0012,-.0337,.001),(.0012,-.0325,.015),1,.0002);g.tube([(0,-.0325,.0125),(0,-.0336,.0125)],.0024,1,10)
    for x in np.arange(-h+.08,h,.31):g.tube([(x,-.020,.036),(x,-.0232,.036)],[.0058,.0040],0,8)
    g.into(me,[M['旧铁'],M['橡胶'],M['黄铜']])
def gates(O,M):
    for n,x0,x1,z0,sd in(('福旺卷帘门_离地半人高',-3.3,-.6,.88,400),('福旺卷帘门_关',-.5,3.2,0.,410)):
        v,f,uv,s=slats(x0,x1,z0,2.22,sd,dx=.020,dents=9 if z0==0 else 6);fill(O[n].data,v,f,mats=[M['卷帘门']],uv=uv,attrs=dict(seam=s))
    bar(O['底杠.030'].data,2.70,M,420);O['底杠.030'].modifiers.clear();bar(O['底杠.029'].data,3.70,M,430);O['底杠.029'].modifiers.clear();g=Geo()
    for x,s in((-3.300,1),(-.600,-1),(-.500,1),(3.200,-1)):
        z=2.21;g.box((x-s*.030,-.040,.0),(x-s*.022,.060,z),0);g.box((x-s*.022,-.040,.0),(x+s*.030,-.034,z),0);g.box((x-s*.022,.040,.0),(x+s*.030,.046,z),0)
        for k in range(6):g.tube([(x-s*.004,-.040,.18+k*.38),(x-s*.004,-.046,.18+k*.38)],[.0085,.0070],0,6)
    g.into(D.meshes.new('ST_导轨'),[M['旧铁']]);COL().objects.link(D.objects.new('ST_导轨',D.meshes['ST_导轨']))
    T=['卷帘门','卷帘门灰','卷帘门褐','卷帘门绿'];k=0
    for o in O:
        if not(o.type=='MESH' and (o.name.startswith('卷帘门') or o.name.startswith('面包店卷帘门_关'))) or not o.data.vertices:continue
        a,b=Vector(o.bound_box[0]),Vector(o.bound_box[6]);k+=1;near=o.name in('卷帘门','卷帘门.001','卷帘门.002','卷帘门.003');back=b.y<-15
        v,f,uv,s=slats(a.x,b.x,a.z,b.z,440+k*7,y=0,dx=.03 if near else .12,dents=8 if near else 3,uvx=(a.x-r_(k)*2.1,6.5),flip=k%2==1);v[:,1]=(b.y-v[:,1]) if back else(a.y+v[:,1])
        fill(o.data,v,f[:,::-1] if back else f,mats=[M[T[(k*7)%4]]],uv=uv,attrs=dict(seam=s))
def r_(k):return(k*.618034)%1
def front(O,M):
    """render script"""
    for n in('门垛','门垛.001','门垛.002'):
        o=O[n]
        for q in o.material_slots:q.material=M['砖']
    i=0
    for o in O:
        if o.type!='MESH' or not o.material_slots:continue
        m=o.material_slots[0].material
        if m and m.name=='雪' and len(o.data.vertices)==8 and (o.name=='雪' or o.name.startswith('雪.')):
            a,b=Vector(o.bound_box[0]),Vector(o.bound_box[6]);i+=1;lx,ly=b.x-a.x,b.y-a.y
            if lx<ly*.8:continue
            w=o.matrix_world@((a+b)/2);v,f=cap_mesh(a.x-.02,b.x+.02,a.y,b.y,a.z,max(.05,min(.13,(b.z-a.z)*1.35)),500+i%40,front=1 if w.y<-15 else -1);o.modifiers.clear();fill(o.data,v,f,mats=[m])
    r=np.random.default_rng(560);P=[];L=[]
    for x0,x1,z in((-2.89,-1.78,4.0),(-.56,.56,4.0),(1.78,2.89,4.0),(-5.05,-3.94,4.0),(-7.05,-5.95,4.0),(-9.06,-7.95,4.0)):
        for x in r.uniform(x0+.05,x1-.05,int(r.integers(5,12))):P.append((x,-.120,z+.002));L.append(float(np.clip(r.lognormal(-2.5,.6),.03,.40)))
    c=r.uniform(-9.35,-3.65,44)
    for x in c:P.append((x,-.165,2.282));L.append(float(np.clip(r.lognormal(-2.7,.6),.02,.28)))
    icicles(P,L,561,M,'ST_冰凌_两旁')
    v=[];f=[];n=0
    for k,x in enumerate((-2.2,0.,2.2)):
        w=np.arange(20)*2*math.pi/20
        for a,h in((.103,3.716),(.108,3.728),(.092,3.752),(.055,3.768),(.004,3.772)):v.append(np.stack([x+a*np.cos(w)*(1+.05*np.sin(3*w+k)),-.96+a*np.sin(w),h+.004*np.sin(2*w+k)],-1))
        for i in range(4):f+=[[n+i*20+j,n+i*20+(j+1)%20,n+(i+1)*20+(j+1)%20,n+(i+1)*20+j] for j in range(20)]
        n+=100
    new('ST_灯罩雪',np.concatenate(v),np.array(f),mats=[D.materials['雪']])
def crates(O,M):
    """render script"""
    r=np.random.default_rng(640);W3=[M['木板'],M['旧铁'],M['橡胶']]
    for name,out in(('台',1),('台.001',-1)):
        o=O.get(name)
        if not o:continue
        a,b=Vector(o.bound_box[0]),Vector(o.bound_box[6]);g=Geo();g.box((a.x+.035,a.y+.035,a.z),(b.x-.035,b.y-.035,b.z-.01),2,.002);nr=5;H=b.z-a.z;h=H/nr;xf=b.x if out>0 else a.x;s=1 if out>0 else -1
        for i in range(nr):
            z0,z1=a.z+i*h+r.uniform(.003,.008),a.z+(i+1)*h-r.uniform(.003,.009);bk=.17 if i==3 else(.05 if i==1 else 0);x0,x1=a.x+.002,b.x-.002
            g.board((x0,a.y,z0),(x1,a.y+.017,z1),0,2,r,0,r.normal(0,.0045)+(.012 if i==3 else 0),bk)
            for q in(.05,.47,.90):
                xx=x0+(x1-x0)*q
                if bk and q>.8:continue
                g.tube([(xx,a.y+.002,z0+h*.3),(xx,a.y-.0015,z0+h*.3)],[.0042,.0036],1,7);g.tube([(xx+.01,a.y+.002,z0+h*.68),(xx+.01,a.y-.0015,z0+h*.68)],[.0042,.0036],1,7)
            y=a.y+.018
            while y<b.y-.05:
                L=r.uniform(1.2,2.3);y1=min(b.y,y+L);y1=b.y if b.y-y1<.4 else y1;g.board((min(xf,xf-s*.017),y,z0),(max(xf,xf-s*.017),y1-.004,z1),1,2,r,0,r.normal(0,.0016),.12 if r.random()<.16 else 0);y=y1
        for xx in(a.x+.012,b.x-.058):g.board((xx,a.y+.018,a.z-.03),(xx+.046,a.y+.050,b.z-.012),2,0,r)
        o.modifiers.clear();g.into(o.data,W3,attrs=g.grain())
    for o in O:
        if o.type=='MESH' and (o.name=='隔板' or o.name.startswith('隔板.')) and len(o.data.vertices)==8 and o.material_slots and o.material_slots[0].material and o.material_slots[0].material.name=='菜架木':
            a,b=Vector(o.bound_box[0]),Vector(o.bound_box[6]);g=Geo();n=max(2,round((b.z-a.z)/.11));h=(b.z-a.z)/n
            for i in range(n):g.board((a.x+r.uniform(0,.015),a.y-.002,a.z+i*h+.004),(b.x-r.uniform(0,.015),b.y,a.z+(i+1)*h-r.uniform(.003,.008)),0,2,r,0,r.normal(0,.006),.10 if i==n-1 and r.random()<.5 else 0)
            for q in(.10,.88):g.board((a.x+(b.x-a.x)*q-.022,b.y,a.z),(a.x+(b.x-a.x)*q+.022,b.y+.016,b.z-.01),2,0,r)
            o.modifiers.clear();g.into(o.data,W3,attrs=g.grain())
    o=O.get('栈板')
    if o and len(o.data.vertices)==8:
        a,b=Vector(o.bound_box[0]),Vector(o.bound_box[6]);g=Geo();n=8;w=(b.x-a.x)/n
        for i in range(n):g.board((a.x+i*w+.012,a.y,b.z-.018),(a.x+(i+1)*w-.012,b.y,b.z),1,0,r,0,r.normal(0,.004),.08 if i==1 else 0)
        for y in(a.y+.01,(a.y+b.y)/2-.02,b.y-.05):g.board((a.x,y,a.z+.018),(b.x,y+.04,b.z-.019),0,2,r)
        for y in(a.y,b.y-.09):g.board((a.x,y,a.z),(b.x,y+.09,a.z+.016),0,1,r)
        o.modifiers.clear();g.into(o.data,W3,attrs=g.grain())
    v=[];uv=[];f=[];o=O.get('台')
    if not o:return
    for x0,y0,z0,w,u0,u1,t0,t1,ax,rot in((-3.13,1.1955,.30,.34,0,820/1536,12/512,1,'x',.02),(-2.62,1.1955,.115,.17,880/1536,1360/1536,112/512,492/512,'x',-.07),(-2.3755,1.62,.27,.34,0,820/1536,12/512,1,'y',-.03),(-2.3755,3.3,.20,.17,880/1536,1360/1536,112/512,492/512,'y',.05)):
        h=w*((t1-t0)*512)/((u1-u0)*1536);n=len(v)
        for a,b_ in((0,0),(1,0),(1,1),(0,1)):
            p,q=a*w,b_*h;p,q=p*math.cos(rot)-q*math.sin(rot),p*math.sin(rot)+q*math.cos(rot);v.append((x0+p,y0,z0+q) if ax=='x' else(x0,y0+p,z0+q));uv.append((u0+(u1-u0)*a,t0+(t1-t0)*b_))
        f.append((n,n+1,n+2,n+3))
    new('ST_旧标签',v,np.array(f),mats=[M['标签']],smooth=False,uv=uv)
def leaves(O,fr,M):
    """render script"""
    r=np.random.default_rng(600);L=sorted([o for o in O if o.type=='MESH' and o.name.startswith('烂菜叶')],key=lambda o:o.name);C=np.array([sum((Vector(b) for b in o.bound_box),Vector())/8 for o in L]);zs=surf(C[:,0],C[:,1],fr);n=19
    for o,c,z in zip(L,C,zs):
        s=np.clip(max(o.dimensions[:2])*.40,.045,.085)*r.uniform(.8,1.2);u,v=np.meshgrid(np.linspace(-1,1,n),np.linspace(-1,1,n));w=np.sqrt(np.clip(1-(v*.98)**2,0,1))*(1+.25*v);q=u*w;e=np.maximum(np.abs(u),np.abs(v));sd=int(r.integers(0,999));a=r.uniform(0,6.28)
        rib=np.exp(-(u/.07)**2)*(1-.5*(v+1)/2)
        for k in range(-3,4):rib=np.maximum(rib,.55*np.exp(-((v-k*.27-.45*np.abs(u))/.030)**2)*(1-np.abs(u)*.7))
        ru=np.sin(np.arctan2(v,u)*9+sd)*.06*e**4+.06*vn(q+sd,v,.45,610)*e**2;cu=r.uniform(-.08,.16);h=.045+ru+cu*(u**2)*w+.08*r.uniform(-.3,1)*v**2;h=np.maximum(h,.012+.02*e);x=q*.72*s*(1+.05*vn(q,v+sd,.3,612));y=v*s
        X=c[0]+x*math.cos(a)-y*math.sin(a);Y=c[1]+x*math.sin(a)+y*math.cos(a);Mi=np.array(o.matrix_world.inverted());P=np.stack([X,Y,z-.004+h*s,0*X+1],-1).reshape(-1,4)@Mi.T;fill(o.data,P[:,:3],quads(n,n),mats=[M['菜叶']],attrs=dict(vein=rib,edge=e**3));o.modifiers.clear()
def boxes():
    """render script"""
    for m in D.materials:
        if not m.name.startswith('纸箱_') or m.get('done') or not m.node_tree:continue
        t=m.node_tree;p=t.nodes['Principled BSDF'];L=t.links.new;i=p.inputs['Base Color'];m['done']=1;N=t.nodes.new
        P=N('ShaderNodeNewGeometry').outputs['Position'];n=N('ShaderNodeTexNoise');n.inputs['Scale'].default_value=5;n.inputs['Detail'].default_value=6;n.inputs['Roughness'].default_value=.65;L(P,n.inputs['Vector']);z=N('ShaderNodeSeparateXYZ');L(P,z.inputs[0])
        a=N('ShaderNodeMath');a.operation='MULTIPLY_ADD';L(n.outputs[0],a.inputs[0]);a.inputs[1].default_value=-.55;L(z.outputs[2],a.inputs[2]);w=N('ShaderNodeMapRange');w.interpolation_type='SMOOTHSTEP';L(a.outputs[0],w.inputs[0])
        for k,q in enumerate((-.22,.10,1.,0.)):w.inputs[k+1].default_value=q
        x=N('ShaderNodeMix');x.data_type='RGBA';x.blend_type='MULTIPLY';L(w.outputs[0],x.inputs[0]);x.inputs[7].default_value=(.36,.30,.25,1)
        if i.is_linked:L(i.links[0].from_socket,x.inputs[6])
        else:x.inputs[6].default_value=i.default_value
        y=N('ShaderNodeMix');y.data_type='RGBA';y.blend_type='MULTIPLY';y.inputs[0].default_value=1;L(x.outputs[2],y.inputs[6]);y.inputs[7].default_value=(.62,.60,.57,1);L(y.outputs[2],i)
        tc=N('ShaderNodeTexCoord');wv=N('ShaderNodeTexWave');wv.inputs['Scale'].default_value=42;wv.inputs['Distortion'].default_value=.6;L(tc.outputs['UV'],wv.inputs['Vector']);ad=N('ShaderNodeMath');ad.operation='MULTIPLY_ADD';L(wv.outputs[0],ad.inputs[0]);ad.inputs[1].default_value=.0006;q=N('ShaderNodeMath');q.operation='MULTIPLY';L(n.outputs[0],q.inputs[0]);q.inputs[1].default_value=.006;L(q.outputs[0],ad.inputs[2]);bp=N('ShaderNodeBump');bp.inputs['Distance'].default_value=1;L(ad.outputs[0],bp.inputs['Height']);L(bp.outputs[0],p.inputs['Normal'])
def flakes(O,M):
    """render script"""
    r=np.random.default_rng(700);n=52000;k=int(n*.72);P=np.concatenate([np.stack([r.uniform(-7.5,4.5,k),r.uniform(-17.8,-.6,k),r.uniform(0,11.5,k)],-1),np.stack([r.uniform(-20,14,n-k),r.uniform(-20,-.6,n-k),r.uniform(0,18,n-k)],-1)]);s=np.clip(r.lognormal(-5.85,.42,n),.0011,.0062);s[k:]*=1.35
    w=np.arange(6)*math.pi/3;d=r.uniform(.45,1.25,(n,6));a=r.uniform(0,6.28,n);c=np.stack([np.cos(w+a[:,None])*d,np.sin(w+a[:,None])*d,r.uniform(-.3,.3,(n,6))],-1);c=np.concatenate([c,np.zeros((n,1,3))],1)
    q=r.normal(0,1,(n,4));q/=np.linalg.norm(q,axis=1)[:,None];x,y,z,t=q.T;R=np.stack([1-2*(y*y+z*z),2*(x*y-z*t),2*(x*z+y*t),2*(x*y+z*t),1-2*(x*x+z*z),2*(y*z-x*t),2*(x*z-y*t),2*(y*z+x*t),1-2*(x*x+y*y)],-1).reshape(-1,3,3);v=np.einsum('nij,nkj->nki',R,c)*s[:,None,None]+P[:,None]
    f=np.array([[i,(i+1)%6,6] for i in range(6)]);m=D.materials['雪片'];p=m.node_tree.nodes['Principled BSDF'];t=m.node_tree
    if not t.nodes.get('透光'):
        tr=t.nodes.new('ShaderNodeBsdfTranslucent');tr.name='透光';tr.inputs[0].default_value=(.95,.96,1,1);mx=t.nodes.new('ShaderNodeMixShader');mx.inputs[0].default_value=.6;t.links.new(p.outputs[0],mx.inputs[1]);t.links.new(tr.outputs[0],mx.inputs[2]);t.links.new(mx.outputs[0],t.nodes['Material Output'].inputs['Surface'])
    p.inputs['Base Color'].default_value=(.94,.95,.98,1);p.inputs['Emission Strength'].default_value=.02;m['done']=1;fill(O['飘雪'].data,v.reshape(-1,3),(f[None]+np.arange(n)[:,None,None]*7).reshape(-1,3),smooth=False,mats=[m])
def vans():
    """render script"""
    m=D.materials.get('凌特_白漆')
    if not m or m.get('done'):return
    t=m.node_tree;n=t.nodes;n['Map Range'].inputs[1].default_value=.15;n['Map Range'].inputs[2].default_value=1.95;n['Mix'].inputs[6].default_value=(.56,.56,.54,1);n['Mix'].inputs[7].default_value=(.155,.145,.128,1);n['Math.002'].inputs[1].default_value=.92;m['done']=1
def lights(O):
    """render script"""
    def rm(n):o=O.get(n);return o
    def add(n,kind,loc,to,e,c,**kw):
        l=D.lights.new(n,kind);l.energy=e;l.color=c
        for k,v in kw.items():setattr(l,k,v)
        o=D.objects.new(n,l);COL().objects.link(o);o.location=loc;o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler();o.visible_camera=False;return o
    SOD=(1.,.70,.42)
    for n,e in(('街灯光',90.),('街灯光.001',70.),('街灯光.002',0.),('街灯光.003',0.),('街灯光.004',30.),('远街灯',110.),('远街灯.001',110.),('横街灯',110.),('横街灯.001',70.),('横街灯.002',50.),('对街霓虹',0.),('招牌射灯',0.),('招牌射灯.001',0.),('招牌射灯.002',0.),('面包店地上的光',0.),('面包店漏光',0.),('面包店黄光',0.)):
        o=rm(n)
        if o:o.data.energy=e;o.data.color=SOD
    k=O.get('侧逆钠灯') or O.get('ST_钠灯')
    if k:k.data.energy=6400.;k.data.color=SOD;k.location=(5.9,-4.1,5.2);k.rotation_euler=(Vector((-2.0,-11.2,0))-k.location).to_track_quat('-Z','Y').to_euler();k.data.spot_size=math.radians(100);k.data.shadow_soft_size=.09
    else:add('ST_钠灯','SPOT',(5.9,-4.1,5.2),(-2.0,-11.2,0),5200.,SOD,spot_size=math.radians(100),spot_blend=.6,shadow_soft_size=.09)
    o=O.get('斜钠灯')
    if o:o.data.energy=0.
    add('ST_门缝冷光','AREA',(-1.95,.10,.40),(-1.95,-1.6,-.05),9.,(.70,.90,1.),shape='RECTANGLE',size=2.5,size_y=.55)
    add('ST_招牌绿','AREA',(-.2,-.34,2.80),(-.2,-3.2,0),16.,(.30,1.,.50),shape='RECTANGLE',size=5.6,size_y=.9)
    m=D.materials.get('街灯LED')
    if m:p=m.node_tree.nodes['Principled BSDF'].inputs;p['Emission Color'].default_value=(*SOD,1);p['Base Color'].default_value=(*SOD,1);p['Emission Strength'].default_value=26;m['done']=1
    w=bpy.context.scene.world.node_tree.nodes['Background'];w.inputs[0].default_value=(.020,.040,.090,1);w.inputs[1].default_value=.42
def steam():
    import s12kit as K
    n=bpy.context.scene.frame_end;o=K.steam('ST_井盖汽',(MH[0],MH[1],A0+.02),h=1.7,r=.36,density=.85,speed=.42,frames=n,seed=71);o.rotation_euler.y=.10

def apply():
    import s12kit as K
    if D.collections.get('ST_街景'):return
    names=['湿柏油','铸铁','盐','冰','招牌','铝框','卷帘门','卷帘门灰','卷帘门褐','卷帘门绿','旧铁','橡胶','黄铜','砖','菜叶','木板','标签'];Q=K.bring('s13_a_street.blend',materials=['ST雪_'+n for n in[*names,'底']]);M={n:Q['ST雪_'+n] for n in names};O=D.objects;_I.clear()
    fr=Fresh(O['新雪']) if '新雪' in O else None
    snow_mats();ground(O,fr);bits(O,fr,M);sign(O,M);gates(O,M);front(O,M);leaves(O,fr,M);crates(O,M);boxes();flakes(O,M);vans();lights(O);steam();bpy.context.view_layer.update()
