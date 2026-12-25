"""render script"""
import bpy,math,random,os,bmesh
import numpy as np
from mathutils import Vector as V,Matrix,Quaternion,Euler
from mathutils.bvhtree import BVHTree
D=bpy.data;pi=math.pi;G=9.81;DIA=.10;PLEN=.045
HERO=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','hero','roses.blend')
AX={'+X':(1,0,0),'-X':(-1,0,0),'+Y':(0,1,0),'-Y':(0,-1,0),'+Z':(0,0,1),'-Z':(0,0,-1)}
_SRC={'rose':[],'petal':[]};_C={}

def _co(me):a=np.empty(len(me.vertices)*3,'f');me.vertices.foreach_get('co',a);return a.reshape(-1,3).astype(float)
def _tris(me):me.calc_loop_triangles();t=np.empty(len(me.loop_triangles)*3,'i');me.loop_triangles.foreach_get('vertices',t);return t.reshape(-1,3)
def _bvh(P,T):return BVHTree.FromPolygons(P.tolist(),T.tolist())
def _put(me,P):me.vertices.foreach_set('co',np.asarray(P,'f').ravel());me.update()
def _norm_rose(me,bloom):
    """render script"""
    P=_co(me)
    if bloom=='auto':
        k=int(np.argmax(np.ptp(P,0)));h,e=np.histogram(P[:,k],40);c=(e[h.argmax()]+e[h.argmax()+1])/2;s=1 if abs(P[:,k].max()-c)<abs(P[:,k].min()-c) else -1;a=np.zeros(3);a[k]=s
    else:a=np.array(AX[bloom],float)
    q=V(a).rotation_difference(V((0,-1,0)));P=P@np.array(q.to_matrix()).T;top=P[:,1].min();head=P[P[:,1]<top+1.1*_width(P,top)]
    c=np.median(head,0);r=np.percentile(np.hypot(head[:,0]-c[0],head[:,2]-c[2]),96);P=P-(c[0],(top+head[:,1].max())/2,c[2]);m=me.copy();m.name='玫瑰源_'+me.name;_put(m,P);return m,r
def _width(P,top):
    """render script"""
    n=max(.004,np.ptp(P[:,1])/40);w=[np.ptp(P[(P[:,1]>=top+i*n)&(P[:,1]<top+(i+1)*n)][:,0]) if ((P[:,1]>=top+i*n)&(P[:,1]<top+(i+1)*n)).sum()>8 else 0 for i in range(8)];return max(max(w),.01)
def _norm_petal(me,ln):
    """render script"""
    P=_co(me);P=P-P.mean(0);_,_,E=np.linalg.svd(P,full_matrices=False);E=np.array([E[1],E[0],E[2]]);E[2]*=np.sign(np.linalg.det(E));P=P@E.T;r=np.hypot(P[:,0],P[:,1]);edge=r>np.percentile(r,75)
    if P[edge,2].mean()<P[~edge,2].mean():P=P*(-1,1,-1)
    m=me.copy();m.name='花瓣源_'+me.name;_put(m,P*(ln/np.ptp(P[:,1])));return m
def _own_petals():
    """render script"""
    ref=D.materials.get('S16_petal') or D.materials.get('KIT_PETAL')
    if not ref:ref=D.materials.new('占位花瓣');ref.use_nodes=True;ref.node_tree.nodes['Principled BSDF'].inputs[0].default_value=(.86,.83,.75,1)
    out=[]
    for i in range(6):
        R=random.Random(40+i);u=np.linspace(-1,1,15)[None,:];v=np.linspace(0,1,17)[:,None];w=.021*(.24+.76*np.sin(pi/2*np.clip(v/.7,0,1)))*(1-.13*v**4);x=u*w;y=v*.045*(1-.36*np.abs(u)**2.9);c=R.uniform(8,22);k=R.uniform(4,11)
        e=np.maximum(np.abs(u)**4,v**7);z=c*x*x+k*(y-.018)**2-R.uniform(.002,.007)*e*v+.0011*np.sin(u*R.uniform(3,6)+i)*v+.0009*np.sin(v*9+i*2+u*3);P=np.stack([x+0*z,y+0*z,z],-1).reshape(-1,3);g=np.arange(17*15).reshape(17,15)
        F=np.stack([g[:-1,:-1],g[:-1,1:],g[1:,1:],g[1:,:-1]],-1).reshape(-1,4);me=D.meshes.new(f'占位瓣{i}');me.from_pydata(P.tolist(),[],F.tolist());me.polygons.foreach_set('use_smooth',[True]*len(F));me.materials.append(ref);out.append(me)
    return out
def use(src=None,roses='ROSE',petals='PETAL',bloom='auto',dia=DIA,petal_len=PLEN):
    """render script"""
    src=src or (HERO if os.path.exists(HERO) else None);pool=None
    if src and isinstance(roses,str):
        with D.libraries.load(src,link=False) as (a,b):b.objects=[n for n in a.objects if n.upper().startswith((roses.upper(),petals.upper()))]
        pool=[o for o in b.objects if o and o.type=='MESH']
    def pick(w):
        if not isinstance(w,str):return [getattr(o,'data',o) for o in w]
        q=pool if pool is not None else [o for o in D.objects if o.type=='MESH'];out=[]
        for o in sorted(q,key=lambda o:o.name):
            if o.name.upper().startswith(w.upper()) and len(o.data.polygons)>20 and o.data not in out:out.append(o.data)
        return out
    r=pick(roses);p=pick(petals)
    if pool is None and isinstance(roses,str) and 'ROSE_0' in D.objects:r=[D.objects[f'ROSE_{i}'].data for i in range(4) if f'ROSE_{i}' in D.objects];bloom='-Y'
    if pool is None and isinstance(petals,str):p=_own_petals()
    if not r:raise RuntimeError('没找到玫瑰网格：roses=%r src=%r'%(roses,src))
    _C.clear();L=[_norm_rose(m,bloom) for m in r[:16]];k=dia/2/max(q for _,q in L);[_put(m,_co(m)*k) for m,_ in L];_SRC['rose']=[m for m,_ in L];_SRC['petal']=[_norm_petal(m,petal_len) for m in (p or _own_petals())[:16]];return len(_SRC['rose']),len(_SRC['petal'])
def _get(kind,i):
    if not _SRC[kind]:use()
    return _SRC[kind][i%len(_SRC[kind])]
def rose_mesh(i=0,stem=None):
    """render script"""
    me=_get('rose',i)
    if stem is None:return me
    k=(me.name,round(stem,3))
    if k not in _C:
        bm=bmesh.new();bm.from_mesh(me);bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.co.y>stem],context='VERTS');m=me.copy();bm.to_mesh(m);bm.free();_C[k]=m
    return _C[k]
def _obj(name,me,parent=None):
    o=D.objects.new(name,me);bpy.context.scene.collection.objects.link(o)
    if parent:o.parent=parent
    return o
def rose(i=0,name='rose',stem=None,parent=None):return _obj(name,rose_mesh(i,stem),parent)
def petal(i=0,name='petal',parent=None):return _obj(name,_get('petal',i),parent)
def _fc(o):
    ad=o.animation_data
    return [f for l in ad.action.layers for s in l.strips for b in s.channelbags for f in b.fcurves] if ad and ad.action else []
def _interp(o):
    for f in _fc(o):
        for k in f.keyframe_points:k.interpolation='CONSTANT' if 'hide' in f.data_path else 'LINEAR'
def _show(o,on,off=None):
    for f,h in [(min(0,on-1),True),(on,False)]+([(off,True)] if off else []):
        for p in('hide_render','hide_viewport'):setattr(o,p,h);o.keyframe_insert(p,frame=f)
def _key(o,f,p,q):
    o.location=p;o.rotation_quaternion=q;o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_quaternion',frame=f)
def petals(n,frames,fn,seed=1,name='petal',parent=None,step=1):
    """render script"""
    out=[]
    for i in range(n):
        o=petal(i*7+seed,name,parent)
        for f in range(0,frames+2,step):
            l,r,s=fn(i,f,random.Random(seed*1000+i));o.location=l;o.rotation_euler=r;o.scale=(s,)*3
            for p in('location','rotation_euler','scale'):o.keyframe_insert(p,frame=f)
        _interp(o);out.append(o)
    return out

class Surface:
    """render script"""
    def __init__(s,objs,parent=None):
        objs=[objs] if isinstance(objs,bpy.types.Object) else list(objs);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();inv=parent.matrix_world.inverted() if parent else Matrix();s.t=[];s.lo=np.full(3,9e9);s.hi=-s.lo
        for o in objs:
            if o.type!='MESH':continue
            e=o.evaluated_get(dg);me=e.to_mesh();M=np.array(inv@o.matrix_world);P=_co(me)@M[:3,:3].T+M[:3,3];T=_tris(me)
            if len(T):s.t.append(_bvh(P,T));s.lo=np.minimum(s.lo,P.min(0));s.hi=np.maximum(s.hi,P.max(0))
            e.to_mesh_clear()
    def ray(s,o,d,far=9.):
        b=None;d=V(d).normalized()
        for t in s.t:
            h=t.ray_cast(o,d,far)
            if h[0] is not None:b=h;far=h[3]
        if b is None:return None
        n=b[1].normalized();return b[0],(n if n.dot(d)<0 else -n)
def surface(t,parent=None):return t if isinstance(t,Surface) else Surface(t,parent)
def _smoothn(sf,p,n,r=.03):
    a=n.orthogonal().normalized();b=n.cross(a);N=n.copy()
    for i in range(6):
        h=sf.ray(p+n*.12+(a*math.cos(i*pi/3)+b*math.sin(i*pi/3))*r,-n,.24)
        if h and h[1].dot(n)>.6:N+=h[1]
    return N.normalized()
def _frame(n,up=(0,0,1),spin=0.):
    y=V(up)-n*n.dot(V(up));y=(y if y.length>1e-3 else n.orthogonal()).normalized();x=y.cross(n);c,s=math.cos(spin),math.sin(spin);return Matrix((x*c+y*s,y*c-x*s,n)).transposed()
def _hmap(sf,o,M,ext,n,others=(),reach=.16):
    """render script"""
    H=np.full((n,n),-9.);g=np.linspace(-ext,ext,n);d=-M.col[2]
    for i,a in enumerate(g):
        for j,b in enumerate(g):
            p=o+M@V((a,b,reach));h=sf.ray(p,d,reach*2)
            if h:H[i,j]=reach-(h[0]-p).length
            for t in others:
                q=t.ray_cast(p,d,reach*2)
                if q[0] is not None:H[i,j]=max(H[i,j],reach-q[3])
    return H
def _look(H,ext,x,y,top=False):
    n=len(H);a=np.clip((x+ext)/(2*ext)*(n-1),0,n-1.001);b=np.clip((y+ext)/(2*ext)*(n-1),0,n-1.001);i,j=a.astype(int),b.astype(int);f,g=a-i,b-j;q=(H[i,j],H[i+1,j],H[i,j+1],H[i+1,j+1])
    return np.maximum.reduce(q) if top else q[0]*(1-f)*(1-g)+q[1]*f*(1-g)+q[2]*(1-f)*g+q[3]*f*g
def _fill(H):
    H=H.copy()
    for _ in range(len(H)):
        bad=H<-1
        if not bad.any() or bad.all():break
        B=np.pad(H,1,mode='edge');S=np.stack([B[:-2,1:-1],B[2:,1:-1],B[1:-1,:-2],B[1:-1,2:]]);w=S>-1;c=w.sum(0);H=np.where(bad&(c>0),(S*w).sum(0)/np.maximum(c,1),H)
    return np.where(H<-1,0,H)
_H={}
def _pts(me,n=420):
    """render script"""
    k=(me.name,len(me.vertices))
    if k not in _H:
        a=_co(me);rng=np.random.default_rng(5);d=rng.normal(size=(300,3));ex=np.unique((a@(d/np.linalg.norm(d,axis=1)[:,None]).T).argmax(0));_H[k]=np.r_[a[ex],a[rng.choice(len(a),min(n,len(a)),False)]]
    return _H[k]
def _drop(H,ext,Q,q):
    A=np.array(q.to_matrix());p=Q@A.T;return float((_look(H,ext,p[:,0],p[:,1],True)-p[:,2]).max()),A
def _settle(H,ext,Q,q,cen,limit=9.):
    """render script"""
    d,A=_drop(H,ext,Q,q);best=d+(A@cen)[2];st=.45;used=0
    while st>.012 and used<limit:
        r=None
        for a in range(8):
            c=Quaternion((math.cos(a*pi/4),math.sin(a*pi/4),0),st)@q;e,A=_drop(H,ext,Q,c);z=e+(A@cen)[2]
            if z<best-1e-6:best,r,d=z,c,e
        if r:q=r;used+=st
        else:st*=.5
    return q,d

def scatter_on_surface(targets,n,seed=1,parent=None,region=None,what='rose',spacing=.07,keepout=(),up=(0,0,1),ray=(0,0,-1),zmin=None,min_nz=.25,smashed=0.,stem=.28,face=0.,scale=(.92,1.08),name=None,pile=True):
    """render script"""
    R=random.Random(seed);sf=surface(targets,parent);region=region or (sf.lo[0],sf.hi[0],sf.lo[1],sf.hi[1]);d=V(ray).normalized();out=[];done=[];tr=0
    while len(out)<n and tr<n*30:
        tr+=1;h=sf.ray(V((R.uniform(*region[:2]),R.uniform(*region[2:]),sf.hi[2]+.5)),d)
        if not h or (zmin is not None and h[0].z<zmin) or h[1].z<min_nz:continue
        big=what=='rose' or (what=='mix' and R.random()<.3);rad=spacing if big else .012;P=h[0]
        if any((P-V(c)).length<r for c,r in keepout) or any((P-c).length<min(rad,r2) for c,r2,*_ in done):continue
        nn=_smoothn(sf,P,h[1])
        if big and R.random()<smashed:o=smashed_on_glass(sf,P,nn,R.choice(('open','open','face','side')),kind=R.randrange(99),seed=seed*1000+tr,up=up,parent=parent,name=name or '贴花',squash=R.uniform(.5,.75))
        else:
            me=rose_mesh(R.randrange(99),stem) if big else _get('petal',R.randrange(99));sc=R.uniform(*scale);Q=_pts(me)*sc;ext=min(.46,float(np.linalg.norm(Q[:,:],axis=1).max())+.006);M=_frame(nn,up);H=_hmap(sf,P,M,ext,(49 if ext<.25 else 67) if big else 13,[t for c,_,t,e in done if t and pile and (c-P).length<ext+e],.40 if big else .16)
            if (H<-1).mean()>.55:continue
            H=np.where(H<-1,-.15,H);out_=big and R.random()<face
            if out_:q=V((R.gauss(0,.25),R.gauss(0,.25),1)).to_track_quat('-Y','Z')@Quaternion((0,1,0),R.uniform(0,6.28))
            elif big:a=R.gauss(0,.8);q=V((math.sin(a),-math.cos(a),R.uniform(.05,.6))).to_track_quat('-Y','Z')@Quaternion((0,1,0),R.uniform(0,6.28))
            else:q=Euler((R.gauss(0,.4)+(pi if R.random()<.5 else 0),R.gauss(0,.4),R.uniform(0,6.28))).to_quaternion()
            q,dz=_settle(H,ext,Q,q,np.array((0,.012,0)) if big else Q.mean(0),.35 if out_ else 9);o=_obj(name or ('撒花' if big else '撒瓣'),me,parent);o.rotation_mode='QUATERNION';o.rotation_quaternion=M.to_quaternion()@q;o.location=P+nn*(dz+.0003);o.scale=(sc,)*3
        o['法线']=tuple(nn);t=None;e=.06
        if big:X=np.array(Matrix.LocRotScale(o.location,o.rotation_quaternion,o.scale));W=_co(o.data)@X[:3,:3].T+X[:3,3];t=_bvh(W,_tris(o.data));e=float(np.linalg.norm(W-np.array(P),axis=1).max())
        out.append(o);done.append((P.copy(),rad,t,e))
    if len(out)<n:print(f'# 撒花：要 {n}，放下 {len(out)}')
    return out

def smashed_on_glass(targets,at,normal=None,pose='open',kind=0,seed=1,squash=.62,spin=None,up=(0,0,1),parent=None,extra=7,hole=None,name='压扁的玫瑰'):
    """render script"""
    R=random.Random(seed*7919+3);sf=surface(targets,parent);at=V(at)
    if normal is None:h=sf.ray(at+V((0,-.25,.35)),(0,.25,-.35),1.);normal=h[1] if h else (0,0,1)
    n=V(normal).normalized();h=sf.ray(at+n*.12,-n,.3);at=h[0] if h else at;n=_smoothn(sf,at,n);sp=(R.uniform(-.7,.7) if pose=='side' else R.uniform(0,6.28)) if spin is None else spin
    src=rose_mesh(kind,{'open':.045,'face':.075,'side':.17}[pose]);P=_co(src);a=R.uniform(0,6.28)
    if pose=='open':P=np.stack([P[:,0],P[:,2],-P[:,1]],-1)
    elif pose=='face':P=np.stack([P[:,0],-P[:,2],P[:,1]],-1)
    else:P=np.stack([P[:,0]*math.cos(a)-P[:,2]*math.sin(a),P[:,1],-(P[:,0]*math.sin(a)+P[:,2]*math.cos(a))],-1)
    head=np.hypot(P[:,0],P[:,1])<DIA*.62;lo,hi=np.percentile(P[head,2],[1,99]);h=P[:,2]-lo;H=hi-lo;lim=max(.008,H*(1-squash))
    push=.28*H if pose!='open' else .10*H;w=(h-push)/.003;soft=.003*np.logaddexp(0,w);z=lim*(1-np.exp(-soft/lim))*1.15+.03*np.maximum(h,-.01)+.0008
    k=1+.30*squash*np.exp(-np.maximum(h,0)/.018);X=P[:,0]*k;Y=P[:,1]*k
    for i in range(5):f=R.uniform(35,120);u=R.uniform(0,6.28);ph=R.uniform(0,6.28);am=.055/f*squash*3;s=np.sin((X*math.cos(u)+Y*math.sin(u))*f+ph);X=X+am*s*math.sin(u);Y=Y-am*s*math.cos(u);z=z*(1+.10*s)
    if pose=='face':stalk=np.clip((P[:,2]-hi*.4)/.05,0,1);z=np.where(P[:,2]>hi*.4,z+stalk*.02,z);Y=Y+stalk**2*.03
    parts=[(src,np.stack([X,Y,z],-1))];g=np.zeros((60,60));ph=R.uniform(0,6.28);ij=lambda x,y:(np.clip(((x+.12)/.004).astype(int),1,58),np.clip(((y+.12)/.004).astype(int),1,58))
    for i in range(extra):
        ph+=2.4+R.gauss(0,.3);me=_get('petal',R.randrange(99));p=_co(me);t=ph+R.gauss(0,.4);of=R.uniform(.022,.042);x=p[:,0]*math.cos(t)+p[:,1]*math.sin(t)+of*math.sin(ph);y=-p[:,0]*math.sin(t)+p[:,1]*math.cos(t)+of*math.cos(ph)
        q=.0009+.10*(p[:,2]-p[:,2].min())+.0008*np.maximum(0,np.sin(p[:,0]*260+i*2)*np.sin(p[:,1]*140+i));ix,iy=ij(x,y);b=np.maximum.reduce([g[ix+c,iy+e] for c in(-1,0,1) for e in(-1,0,1)]);q=q+b+.0003;np.maximum.at(g,(ix,iy),q);parts.append((me,np.stack([x,y,q],-1)))
    B=np.pad(g,1,mode='edge');gm=np.maximum.reduce([B[1+c:61+c,1+e:61+e] for c in(-1,0,1) for e in(-1,0,1)]);ix,iy=ij(parts[0][1][:,0],parts[0][1][:,1]);parts[0][1][:,2]+=gm[ix,iy]
    M=_frame(n,up,sp);ext=max(float(np.abs(p[:,:2]).max()) for _,p in parts)+.004;HM=_fill(_hmap(sf,at,M,ext,41));bm=bmesh.new();mats=[];c=M.transposed()@(V(hole)-at) if hole is not None else None
    for me,p in parts:
        top=_look(HM,ext,p[:,0],p[:,1],True);p[:,2]=np.maximum(p[:,2]+_look(HM,ext,p[:,0],p[:,1]),top+.0002)
        if c is not None:p[:,2]-=.016*np.exp(-(np.hypot(p[:,0]-c.x,p[:,1]-c.y)/.010)**2)
        m=me.copy();_put(m,p);off=[]
        for x in me.materials:
            if x not in mats:mats.append(x)
            off.append(mats.index(x))
        mi=np.empty(len(m.polygons),'i');m.polygons.foreach_get('material_index',mi);m.polygons.foreach_set('material_index',np.array(off or [0],'i')[np.clip(mi,0,max(0,len(off)-1))]);bm.from_mesh(m);D.meshes.remove(m)
    me=D.meshes.new(f'{name}_{seed}');bm.to_mesh(me);bm.free()
    for x in mats:me.materials.append(x)
    o=_obj(name,me,parent);o.location=at;o.rotation_mode='QUATERNION';o.rotation_quaternion=M.to_quaternion();o['法线']=tuple(n);return o

def _h(n):n=(n*374761393+668265263)&0xffffffff;n=((n^(n>>13))*1274126177)&0xffffffff;return ((n^(n>>16))&0xffff)/32767.5-1
def _nz(t,s):
    """render script"""
    i=math.floor(t);f=t-i;f=f*f*(3-2*f);return _h(i+s*7919)*(1-f)+_h(i+1+s*7919)*f
def _air(v,q,W,vt,dt,rose_):
    """render script"""
    rel=W-v;sp=rel.length;z=q@V((0,0,1));fn=abs(rel.dot(z))/sp if sp>1e-5 else 0;kd=G/vt**2*(1 if rose_ else .45+fn);v=v+rel*(1-math.exp(-kd*sp*dt))
    if not rose_ and sp>1e-5:l=(z if z.dot(rel)>0 else -z);l=(l-rel*(l.dot(rel)/sp**2));a=l*(sp*sp*G/vt**2*.45*fn);v=v+a*min(dt,.5*sp/max(a.length,1e-6))
    v.z-=G*dt;return v,sp
def flying(frames,n=40,origin=((-.4,.4),(3.4,3.8),(.9,1.6)),vel=(0,3,.5),spread=.9,wind=(0,20,0),seed=1,what='petal',parent=None,targets=None,floor=None,speed=None,birth=None,gust=1.2,stem=.12,name=None,hold=True,step=1,fps=30,stick=.9):
    """render script"""
    f0,f1=frames;sf=surface(targets,parent) if targets else None;big=what=='rose';birth=(f1-f0)/3 if birth is None else birth;out=[];SUB=4
    for i in range(n):
        R=random.Random(seed*100003+i*17);p=V(origin(R)) if callable(origin) else V([R.uniform(*a) for a in origin]);v=V(vel)+V([R.gauss(0,spread) for _ in range(3)]);b=int(f0+birth*(i+R.random())/n);k=R.randrange(99);o=rose(k,name or '飞花',stem,parent) if big else petal(k,name or '飞瓣',parent);sc=R.uniform(.88,1.1);o.scale=(sc,)*3;o.rotation_mode='QUATERNION'
        q=Euler([R.uniform(-pi,pi) for _ in range(3)]).to_quaternion();om=V([R.gauss(0,1) for _ in range(3)]).normalized()*R.uniform(3,9)*(.5 if big else 1);sd=R.randrange(9999);T=0.;prev=None;vt=(9. if big else 1.25)*R.uniform(.8,1.25);half=.045*sc if big else .012;end=None;skip=0
        for f in range(b,f1+2):
            if prev and prev.dot(q)<0:q.negate()
            prev=q.copy()
            if (f-b)%step==0 or f==f1+1 or end:_key(o,f,p,q)
            if end:break
            dt=(speed(f) if speed else 1.)/fps/SUB
            for _ in range(SUB):
                T+=dt;W=V(wind(p,T) if callable(wind) else wind)+V([_nz(T*2.3,sd+a) for a in range(3)])*gust;v,sp=_air(v,q,W,vt,dt,big)
                z=q@V((0,0,1));tq=z.cross(W-v)*(1.2 if big else 9.)+V([_nz(T*6,sd+9+a) for a in range(3)])*(2+sp*(.6 if big else 3.));om=om*math.exp(-(1.2 if big else 3.5)*dt)+tq*dt
                if om.length>38:om*=38/om.length
                if om.length>1e-6:q=(Quaternion(om.normalized(),om.length*dt)@q).normalized()
                np_=p+v*dt;dd=np_-p;h=None;skip-=1
                if sf and skip<0 and dd.length>1e-7:h=sf.ray(p,dd,dd.length+half)
                if h is None and floor is not None and np_.z<floor+.004:h=(V((np_.x,np_.y,floor)),V((0,0,1)))
                if h and h[1].z<.95 and R.random()>stick:v=v-h[1]*(v.dot(h[1])*1.35);om*=1.4;np_=p+v*dt;skip=3;h=None
                if h:
                    nn=h[1];z=q@V((0,0,1));q=(z if z.dot(nn)>0 else -z).rotation_difference(nn)@q if not big else q;A=_pts(o.data)*sc;M=_frame(nn);ext=float(np.linalg.norm(A,axis=1).max())+.004;HM=_hmap(sf,h[0],M,ext,11 if not big else 27) if sf and h[0].z!=floor else np.zeros((3,3))
                    if (HM<-1).mean()>.3 or (sf and h[0].z!=floor and sf.ray(h[0]+nn*.002,nn,.03)):v=v-h[1]*(v.dot(h[1])*1.35);p=p+v*dt;skip=3;continue
                    HM=np.where(HM<-1,-.05,HM);Mi=M.to_quaternion()
                    q,dz=_settle(HM,ext,A,Mi.inverted()@q,np.zeros(3),9 if big else .5);q=Mi@q;p=h[0]+nn*(dz+.0003);o['法线']=tuple(nn);end=f+1;break
                p=np_
        _show(o,b,end+1 if end and not hold else None);_interp(o);o['出生帧']=b;o['贴住帧']=end or -1;out.append(o)
    return out

def drop(births,origin,vel=(0,0,0),targets=None,floor=0.,frames_end=None,seed=1,what='rose',parent=None,stem=None,spin=5.,bounce=.22,mu=.55,air=(0,0,0),sink=0.,fps=30,name='掉落的花',spread=.25):
    """render script"""
    end=frames_end or bpy.context.scene.frame_end;sf=surface(targets,parent) if targets else None;out=[];SUB=4;dt=1/fps/SUB;up=V((0,0,1));big=what=='rose'
    def ground(p):
        h=sf.ray(V((p.x,p.y,p.z+.4)),(0,0,-1),3.) if sf else None;return h if h else (V((p.x,p.y,floor)),up.copy())
    for i,b in enumerate(births):
        R=random.Random(seed*9176+i*31);val=lambda a:V(a(b) if callable(a) else a);p=val(origin);v=val(vel)+V([R.gauss(0,spread) for _ in range(3)]);o=rose(R.randrange(99),name,stem,parent) if big else petal(R.randrange(99),name,parent);o.rotation_mode='QUATERNION';Q=_pts(o.data);q=Euler([R.uniform(-pi,pi) for _ in range(3)]).to_quaternion();om=V([R.gauss(0,1) for _ in range(3)]).normalized()*spin*R.uniform(.5,1.4);cen=np.array((0,.012 if big else 0,0));vt=9. if big else 1.25;prev=None;hit=0;rest=None;rad=DIA/2
        for f in range(b,end+2):
            if prev and prev.dot(q)<0:q.negate()
            prev=q.copy();_key(o,f,p,q)
            if rest:break
            for _ in range(SUB):
                v,_s=_air(v,q,V(air),vt,dt,big)
                if om.length>1e-6:q=(Quaternion(om.normalized(),om.length*dt)@q).normalized()
                p=p+v*dt;g,nn=ground(p);A=Q@np.array(q.to_matrix()).T;d=float(-(A@np.array(nn)).min());gap=(p-g).dot(nn)-d+sink*(hit>0)
                if gap<0:
                    if not hit:hit=f;o['落地帧']=f
                    p=p-nn*gap;vn=v.dot(nn);vt_=v-nn*vn;j=max(0,-vn);s=vt_.length;v=vt_*max(0,1-(mu*(1+bounce)*j+mu*G*dt)/max(s,1e-6))+nn*(bounce*j if j>.35 else 0)
                    s_=q@V((0,1,0));lie=(s_-nn*s_.dot(nn));fall=s_.cross(lie.normalized())*9. if lie.length>.05 else V()
                    roll=s_*(nn.cross(v)/rad).dot(s_) if big else V();yaw=nn*om.dot(nn)*.8;om=om+(roll+fall+yaw-om)*min(1,.30+.3*(j>.35))
                    if om.length>30:om*=30/om.length
                    if v.length<.18 and j<.35:
                        M=_frame(nn);Mi=M.to_quaternion();ext=float(np.linalg.norm(Q,axis=1).max())+.005;H=_hmap(sf,g,M,ext,33) if sf else np.zeros((3,3));H=np.where(H<-1,-.05,H);q1,dz=_settle(H,ext,Q,Mi.inverted()@q,cen);q1=Mi@q1;rest=(g+nn*(dz+.0002-sink),q1);break
            if rest:
                p1,q1=rest;q0,p0=q.copy(),p.copy()
                if q0.dot(q1)<0:q1.negate()
                a=q0.rotation_difference(q1).angle;m=max(4,int(a*5))
                for k in range(1,m+1):
                    if f+k>end+1:break
                    u=(k/m)**2;w=q0.slerp(q1,u);x=p0.lerp(p1,u);g,nn=ground(x);dd=float(-((Q@np.array(w.to_matrix()).T)@np.array(nn)).min());x=x+nn*((dd-sink if k<m else (p1-g).dot(nn))-(x-g).dot(nn));_key(o,f+k,x if k<m else p1,w)
                o['停稳帧']=min(f+m,end+1);break
        _show(o,b);_interp(o);out.append(o)
    return out
def tremble(objs,frames,wind=20.,seed=1,step=1):
    """render script"""
    for i,o in enumerate(objs):
        n=V(o.get('法线',(0,0,1))).normalized();q=o.rotation_quaternion.copy() if o.rotation_mode=='QUATERNION' else o.rotation_euler.to_quaternion();o.rotation_mode='QUATERNION';p=o.location.copy();s=o.scale.x;W=(_pts(o.data)*s)@np.array(q.to_matrix()).T;h=W@np.array(n);c=W[h<h.min()+.006*s+.001];b0=max(frames[0],int(o.get('贴住帧',-1)))
        if int(o.get('贴住帧',0))==-1:continue
        flat='压扁' in o.name or '贴花' in o.name;am=min(.30,.00045*wind**1.7)*(.10 if flat else 1.);hz=2.+wind*.22;w=V((0,0,1))-n*n.z;w=w.normalized() if w.length>.05 else n.orthogonal().normalized();e=c[(c@np.array(w)).argmax()];piv=V(e);ax=n.cross(w).normalized();far=V(W.mean(0))-piv
        if ax.cross(far).dot(n)<0:ax.negate()
        for f in range(b0,frames[1]+2,step):
            t=f/30*hz;a=am*max(0,.5+.5*_nz(t,seed*100+i)+.28*_nz(t*2.7,seed*100+i+50))*min(1,(f-b0)/6 if o.get('贴住帧') else 1);r=Quaternion(ax,a);dip=min(0.,float((((W-np.array(piv))@np.array(r.to_matrix()).T+np.array(piv))@np.array(n)).min())-float(h.min()));_key(o,f,p+piv-(r@piv)-n*dip,r@q)
        _interp(o)

def audit(objs,targets,parent=None,step=1):
    """render script"""
    sf=surface(targets,parent);out=[]
    for o in objs:
        X=Matrix.LocRotScale(o.location,o.rotation_quaternion if o.rotation_mode=='QUATERNION' else o.rotation_euler,o.scale);n=V(o.get('法线',(0,0,1))).normalized();lo=9.;bad=0;A=_pts(o.data)
        for a in A:
            p=X@V(a);h=sf.ray(p+n*.03,-n,.6)
            if h:d=(p-h[0]).dot(n);lo=min(lo,d);bad+=d<-.0008
        out.append((o.name,round(lo*1000,2),round(bad/len(A),3)))
    return out
