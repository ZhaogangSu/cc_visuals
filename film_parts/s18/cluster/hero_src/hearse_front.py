"""render script"""
import bpy,bmesh,math,os,sys
import numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import hearse_spec as SP,hearse_surface as S
from mathutils import Vector,Matrix,Euler
from mathutils.geometry import delaunay_2d_cdt
from mathutils.kdtree import KDTree
TAU=math.tau;W_BEAM=20000.;W_IN=180.;LENS_R=.019;K=LENS_R/.023

CY=1.90
def _ray(ph,z):
    ph,z=np.broadcast_arrays(np.asarray(ph,float),np.asarray(z,float));d=np.stack([np.sin(ph),np.cos(ph),0*ph],-1);o=np.stack([0*ph,0*ph+CY,z],-1)+d*1.45
    return S.ray(o,-d,1.2,48)
_ph=np.linspace(-1.35,1.35,901);_p,_=_ray(_ph,.6);_s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(_p,axis=0),axis=1))];_s-=_s[450]
def sz3(s,z,off=0.):
    p,n=_ray(np.interp(s,_s,_ph),z);return p+n*off,n
def to_sz(p):
    p=np.asarray(p);return np.stack([np.interp(np.arctan2(p[...,0],p[...,1]-CY),_ph,_s),p[...,2]],-1)
def xz(pts,r=None):
    """render script"""
    P,_=S.lift('y+',np.asarray(pts,float));return to_sz(P)
def rs(P,step,closed=True):
    P=np.asarray(P,float);Q=np.vstack([P,P[:1]]) if closed else P;L=np.linalg.norm(np.diff(Q,axis=0),axis=1).sum();return S.resample(P,max(6,int(L/step)),closed)
def area(P):return .5*np.sum(P[:,0]*np.roll(P[:,1],-1)-P[:,1]*np.roll(P[:,0],-1))
def grow(P,d):
    """render script"""
    T=np.roll(P,-1,0)-np.roll(P,1,0);T/=np.maximum(np.linalg.norm(T,axis=1,keepdims=True),1e-9);N=np.stack([T[:,1],-T[:,0]],1);return P+N*(d if area(P)>0 else -d)
def inside(P,q):
    a=P;b=np.roll(P,-1,0);r=np.zeros(len(q),bool)
    for i in range(len(a)):
        m=(a[i,1]>q[:,1])!=(b[i,1]>q[:,1])
        if m.any():r^=m&(q[:,0]<(b[i,0]-a[i,0])*(q[:,1]-a[i,1])/((b[i,1]-a[i,1]) or 1e-12)+a[i,0])
    return r
def flip(P):return np.asarray(P)[::-1]*np.array([-1,1])
def fill2(outer,holes=(),g=.009):
    """render script"""
    loops=[outer,*holes];B=np.vstack(loops);lo,hi=outer.min(0),outer.max(0);gx=np.arange(lo[0]+g*.5,hi[0],g);gz=np.arange(lo[1]+g*.5,hi[1],g*.87)
    q=np.array([(x+(g*.5 if j%2 else 0),z) for j,z in enumerate(gz) for x in gx]);q=q[inside(outer,q)] if len(q) else q.reshape(0,2)
    for h in holes:q=q[~inside(h,q)]
    kd=KDTree(len(B));[kd.insert((*b,0),i) for i,b in enumerate(B)];kd.balance();q=np.array([p for p in q if kd.find((*p,0))[2]>g*.55]).reshape(-1,2)
    V=np.vstack([B,q]);E=[];idx=[];k=0
    for l in loops:n=len(l);idx.append(np.arange(k,k+n));E+=[(k+i,k+(i+1)%n) for i in range(n)];k+=n
    r=delaunay_2d_cdt([Vector(v) for v in V],E,[],0,1e-7);v2=np.array([tuple(v) for v in r[0]]);T=np.array(r[2])
    if len(v2)!=len(V):raise RuntimeError(f'轮廓自交或重点：{len(V)}→{len(v2)}')

    wall={(min(e),max(e)) for e in E};em={};lab=np.full(len(T),-1);nb=[[] for _ in T]
    for i,t in enumerate(T.tolist()):
        for a in range(3):
            e=(min(t[a],t[a-1]),max(t[a],t[a-1]))
            if e in wall:continue
            if e in em:nb[i].append(em[e]);nb[em[e]].append(i)
            else:em[e]=i
    tv=v2[T];ar=np.abs((tv[:,1,0]-tv[:,0,0])*(tv[:,2,1]-tv[:,0,1])-(tv[:,2,0]-tv[:,0,0])*(tv[:,1,1]-tv[:,0,1]));c=tv.mean(1);k=np.zeros(len(T),bool)
    for i in range(len(T)):
        if lab[i]>=0:continue
        lab[i]=i;st=[i];co=[i]
        while st:
            for j in nb[st.pop()]:
                if lab[j]<0:lab[j]=i;st.append(j);co.append(j)
        q=c[[co[int(np.argmax(ar[co]))]]];k[co]=inside(outer,q)[0] and not any(inside(h,q)[0] for h in holes) and ar[co].max()>1e-9
    back=np.zeros(len(V),int)
    if np.abs(v2-V).max()>1e-5:raise RuntimeError('剖分改了点序')
    return V,T[k],idx

COL=None;ROOT=None;BODY=None;OBJ=[];SFX='';LOD=False
LOD_SKIP=('HF_condenser','HF_hose','HF_ac_','HF_washer','HF_crash','HF_sensor','HF_hood_seal','HF_plate_screws','HF_plate_rim','HF_plate_bracket','HF_fog_bulb','HF_fog_glass','HF_lamp_ribs','HF_lamp_leds','HF_lamp_rings','HF_lamp_barrels','HF_grille_ribs','HF_grille_duct','HF_drl_tray','HF_drl_box','HF_drl_back','HF_drl_cover','HF_side_reflex')
LOD_TRI={'HF_bumper':1650,'HF_grille_mesh':1300,'HF_grille_frame':220,'HF_lower_grille':380,'HF_lip':260,'HF_undertray':50,'HF_lamp_cover':150,'HF_lamp_bezel':220,'HF_lamp_wall':110,'HF_lamp_bowls':150,'HF_drl':90,'HF_turn':60,'HF_plate_text':200,'HF_plate':12,'HF_fog_pocket':140,'HF_fog_reflector':90}
def obj(name,me,mats,smooth=None):
    for m in(mats if isinstance(mats,(list,tuple)) else [mats]):me.materials.append(m)
    if LOD and name.startswith(LOD_SKIP):return bpy.data.objects.new(name+'_弃',me)
    o=bpy.data.objects.new(name+SFX,me);COL.objects.link(o);o.parent=BODY;o.matrix_parent_inverse=BODY.matrix_world.inverted();OBJ.append(o)
    if smooth is not None:
        me.shade_smooth();me.set_sharp_from_angle(angle=math.radians(smooth))
    return o
def mk(name,V,F,mats,N=None,smooth=32,mi=None):
    """render script"""
    V=np.asarray(V,float);F=[list(map(int,f)) for f in F]
    if N is not None:
        N=np.asarray(N,float)
        for f in F:
            a=V[f[0]];n=np.cross(V[f[1]]-a,V[f[2]]-a)
            if len(f)>3:n=n+np.cross(V[f[2]]-a,V[f[3]]-a)
            if n@N[f].sum(0)<0:f.reverse()
    me=bpy.data.meshes.new(name);me.from_pydata(V.tolist(),[],F);me.update()
    if mi is not None:me.polygons.foreach_set('material_index',np.asarray(mi,np.int32))
    if N is None:
        b=bmesh.new();b.from_mesh(me);bmesh.ops.recalc_face_normals(b,faces=b.faces);b.to_mesh(me);b.free()
    o=obj(name,me,mats,None if N is not None else smooth)
    if N is not None:me.shade_smooth();me.normals_split_custom_set_from_vertices(N.tolist())
    return o
def join(parts):
    V=[];F=[];N=[];M=[];k=0
    for p in parts:
        V.append(p[0]);F+=[[i+k for i in f] for f in p[1]];N.append(p[2]);M+=[p[3] if len(p)>3 else 0]*len(p[1]);k+=len(p[0])
    return np.vstack(V),F,np.vstack(N),M
def frame3(P,N,into,A):
    """render script"""
    T=np.roll(P,-1,0)-np.roll(P,1,0);B=np.cross(T,N);B/=np.maximum(np.linalg.norm(B,axis=1,keepdims=True),1e-9);return B*np.sign(A)*(1 if into else -1)
def skin(outer,holes=(),off=0.,r=.0018,dep=.018,g=.009,mi=0,skip=()):
    """render script"""
    V2,T,idx=fill2(outer,holes,g);P,N=sz3(V2[:,0],V2[:,1],off);V=[P];Nn=[N];F=T.tolist();k=len(P)
    for li,ix in enumerate(idx):
        if li in skip:continue
        p,n=P[ix],N[ix];B=frame3(p,n,li>0,area(V2[ix]));m=len(ix);prev=ix
        for a,d in[(math.pi/8*j,0) for j in range(1,5)]+[(math.pi/2,dep*.4),(math.pi/2,dep)]:
            q=p+B*r*math.sin(a)-n*(r*(1-math.cos(a))+d);nn=n*math.cos(a)+B*math.sin(a);V.append(q);Nn.append(nn);cur=np.arange(k,k+m);k+=m
            F+=[[prev[i],prev[(i+1)%m],cur[(i+1)%m],cur[i]] for i in range(m)];prev=cur
    return np.vstack(V),F,np.vstack(Nn),mi
def plate(outer,holes=(),off=0.,t=.003,g=.007,r=.0008):
    """render script"""
    V2,T,idx=fill2(outer,holes,g);P,N=sz3(V2[:,0],V2[:,1],off);n0=len(P);V=[P,P-N*t];Nn=[N,-N];F=T.tolist()+(T[:,::-1]+n0).tolist();M=[0]*len(T)+[1]*len(T);k=2*n0
    for li,ix in enumerate(idx):
        p,n=P[ix],N[ix];B=frame3(p,n,li>0,area(V2[ix]));m=len(ix);prev=ix
        for a,h in((.5,0),(1.,0),(1.,1),(.5,1)):
            sg=1-2*h;q=p+B*r*math.sin(a*math.pi/2)-n*(h*t+sg*r*(1-math.cos(a*math.pi/2)));V.append(q);Nn.append(n*sg*math.cos(a*math.pi/2)+B*math.sin(a*math.pi/2));cur=np.arange(k,k+m);k+=m
            F+=[[prev[i],prev[(i+1)%m],cur[(i+1)%m],cur[i]] for i in range(m)];M+=[0]*m;prev=cur
        cur=ix+n0;F+=[[prev[i],prev[(i+1)%m],cur[(i+1)%m],cur[i]] for i in range(m)];M+=[0]*m
    return np.vstack(V),F,np.vstack(Nn),M
def sweep(P,A,B,prof,closed=True):
    """render script"""
    P,A,B=map(np.asarray,(P,A,B));m=len(P);c=len(prof);V=(P[:,None]+A[:,None]*np.array([q[0] for q in prof])[None,:,None]+B[:,None]*np.array([q[1] for q in prof])[None,:,None]).reshape(-1,3);F=[]
    for i in range(m if closed else m-1):
        j=(i+1)%m;F+=[[i*c+k,i*c+(k+1)%c,j*c+(k+1)%c,j*c+k] for k in range(c)]
    if not closed:F+=[list(range(c)),list(range((m-1)*c,m*c))]
    return V,F
def rrect(w,h,r,n=4,cx=0,cy=0):
    return [(cx+sx*(w/2-r)+r*math.cos(a0+math.pi/2*i/n),cy+sy*(h/2-r)+r*math.sin(a0+math.pi/2*i/n)) for sx,sy,a0 in((1,1,0),(-1,1,math.pi/2),(-1,-1,math.pi),(1,-1,1.5*math.pi)) for i in range(n+1)]
def merge(L):
    V=[];F=[];k=0
    for v,f in L:V.append(np.asarray(v));F+=[[i+k for i in q] for q in f];k+=len(v)
    return np.vstack(V),F
def spline(pts,n=60):
    P=np.array(pts,float);P=np.vstack([2*P[0]-P[1],P,2*P[-1]-P[-2]]);o=[]
    for i in range(1,len(P)-2):
        for t in np.linspace(0,1,max(3,n//(len(P)-3)),endpoint=False):
            a,b,c,d=P[i-1:i+3];o.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return np.array(o+[P[-2]])
def tube(path,r,n=20):
    P=np.asarray(path,float);r=np.broadcast_to(np.asarray(r,float),(len(P),));T=np.gradient(P,axis=0);T/=np.linalg.norm(T,axis=1,keepdims=True);u=np.cross(T[0],[0,0,1.]);u=u if np.linalg.norm(u)>.1 else np.cross(T[0],[1.,0,0]);V=[]
    for i in range(len(P)):
        u=u-T[i]*(u@T[i]);u/=np.linalg.norm(u);w=np.cross(T[i],u);V+=[P[i]+r[i]*(math.cos(TAU*k/n)*u+math.sin(TAU*k/n)*w) for k in range(n)]
    F=[[i*n+k,i*n+(k+1)%n,(i+1)*n+(k+1)%n,(i+1)*n+k] for i in range(len(P)-1) for k in range(n)]+[list(range(n)),list(range((len(P)-1)*n,len(P)*n))]
    return np.array(V),F
def lathe(c,prof,n=64,ends=True):
    """render script"""
    V=[];F=[];R=[]
    for r,y in prof:
        if r<1e-6:R.append([len(V)]);V.append((c[0],c[1]+y,c[2]))
        else:R.append(list(range(len(V),len(V)+n)));V+=[(c[0]+r*math.cos(TAU*k/n),c[1]+y,c[2]+r*math.sin(TAU*k/n)) for k in range(n)]
    for a,b in zip(R,R[1:]):
        for k in range(n):
            q=[a[k%len(a)],a[(k+1)%len(a)],b[(k+1)%len(b)],b[k%len(b)]];q=list(dict.fromkeys(q))
            if len(q)>2:F.append(q)
    return np.array(V),F
def boxm(x0,x1,y0,y1,z0,z1):
    return np.array([(x,y,z) for x in(x0,x1) for y in(y0,y1) for z in(z0,z1)]),[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
def bev(o,w,seg=2):
    b=bmesh.new();b.from_mesh(o.data);bmesh.ops.bevel(b,geom=[e for e in b.edges if e.is_manifold and e.calc_face_angle(0)>.6],offset=w,segments=seg,affect='EDGES');b.to_mesh(o.data);b.free();o.data.shade_smooth();o.data.set_sharp_from_angle(angle=.6);return o

def paint(name):
    """render script"""
    try:
        import hearse_paint
        m=hearse_paint.mat(name)
        if m:return m
    except Exception as e:print('hearse_paint 还不能用，先占位',name,e)
    m=bpy.data.materials.get(name)
    if m:return m
    m=bpy.data.materials.new(name);p=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    c,ro,me={'H_paint':((.004,.004,.005),.12,0),'H_chrome':((.62,.63,.64),.05,1),'H_rubber':((.012,.012,.012),.65,0),'H_plastic':((.014,.014,.015),.45,0),'H_alloy':((.5,.5,.5),.3,1)}.get(name,((.1,.1,.1),.4,0))
    p.inputs['Base Color'].default_value=(*c,1);p.inputs['Roughness'].default_value=ro;p.inputs['Metallic'].default_value=me
    if name=='H_paint':p.inputs['Coat Weight'].default_value=1;p.inputs['Coat Roughness'].default_value=.02
    return m
class NT:
    """render script"""
    def __init__(s,t):s.t=t;s.N=t.nodes;s.L=t.links
    def n(s,ty,**k):
        x=s.N.new('ShaderNode'+ty)
        for a,b in k.items():setattr(x,a,b)
        return x
    def put(s,sock,v):
        if hasattr(v,'is_output'):s.L.new(v,sock)
        elif v is not None:sock.default_value=v
    def m(s,op,a,b=None,c=None,clamp=False):
        x=s.n('Math',operation=op,use_clamp=clamp)
        for i,v in enumerate((a,b,c)):s.put(x.inputs[i],v)
        return x.outputs[0]
    def ramp(s,x,a,b,c=0.,d=1.):
        r=s.n('MapRange',interpolation_type='SMOOTHSTEP')
        for i,v in enumerate((x,a,b,c,d)):s.put(r.inputs[i],v)
        return r.outputs[0]
    def noise(s,v,sc,det=5,ro=.6,dist=0.,scale=None):
        if scale:mp=s.n('Mapping');mp.inputs['Scale'].default_value=scale;s.L.new(v,mp.inputs[0]);v=mp.outputs[0]
        x=s.n('TexNoise');s.put(x.inputs['Vector'],v)
        for k,q in(('Scale',sc),('Detail',det),('Roughness',ro),('Distortion',dist)):x.inputs[k].default_value=q
        return x.outputs[0]
    def mixsh(s,f,a,b):
        x=s.n('MixShader');s.put(x.inputs[0],f);s.L.new(a,x.inputs[1]);s.L.new(b,x.inputs[2]);return x.outputs[0]
    def mixc(s,f,a,b):
        x=s.n('Mix',data_type='RGBA');s.put(x.inputs[0],f);s.put(x.inputs[6],a);s.put(x.inputs[7],b);return x.outputs[2]
    def rgb(s,r,g,b):
        x=s.n('CombineColor');[s.put(x.inputs[i],v) for i,v in enumerate((r,g,b))];return x.outputs[0]
    def out(s,sh):s.L.new(sh,s.n('OutputMaterial').inputs[0])
def new(name):
    m=bpy.data.materials.get(name)
    if m:return m,None
    m=bpy.data.materials.new(name);m.use_nodes=True if hasattr(m,'use_nodes') else None;m.node_tree.nodes.clear();return m,NT(m.node_tree)
def chips(t,co,dens=1.):
    """render script"""
    d=None
    for sc,rad,keep in((95,.10,.12*dens),(230,.16,.10*dens)):
        v=t.n('TexVoronoi',feature='F1');t.L.new(co,v.inputs['Vector']);v.inputs['Scale'].default_value=sc;c=t.n('SeparateColor');t.L.new(v.outputs['Color'],c.inputs[0])
        on=t.m('LESS_THAN',c.outputs[0],keep);R=t.m('MULTIPLY',t.m('ADD',c.outputs[1],.45),rad);x=t.m('MULTIPLY',t.ramp(v.outputs['Distance'],R,0),on);d=x if d is None else t.m('MAXIMUM',d,x)
    return d
def m_glass(name,ior=1.49,fog=0.,pit=0.,film=0.,tint=(1,1,1),rough=0.):
    """render script"""
    m,t=new(name)
    if not t:return m
    co=t.n('TexCoord').outputs['Object'];g=t.n('BsdfGlass');g.inputs['IOR'].default_value=ior;g.inputs['Color'].default_value=(*tint,1);g.inputs['Roughness'].default_value=rough;sh=g.outputs[0];f=None;xyz=t.n('SeparateXYZ');t.L.new(co,xyz.inputs[0])
    if pit:
        d=chips(t,co,pit);b=t.n('Bump');b.invert=True;b.inputs['Strength'].default_value=.6;b.inputs['Distance'].default_value=.0006;t.L.new(d,b.inputs['Height']);t.L.new(b.outputs[0],g.inputs['Normal']);f=t.m('MULTIPLY',d,.5)
        hair=t.m('MULTIPLY',t.ramp(t.noise(co,60,2,.5,0,(1,1,30)),.68,.78),.02);f=t.m('ADD',f,hair)
    if film:
        run=t.noise(co,34,4,.6,.6,(1,1,.16));big=t.noise(co,9,3,.6,.4);low=t.ramp(xyz.outputs[2],.86,.72,.35,1.);v=t.n('TexVoronoi',feature='F1');t.L.new(co,v.inputs[0]);v.inputs['Scale'].default_value=150;ring=t.m('MULTIPLY',t.ramp(t.m('ABSOLUTE',t.m('SUBTRACT',v.outputs['Distance'],.30)),.05,0),t.ramp(big,.52,.66))
        w=t.m('ADD',t.m('MULTIPLY',t.ramp(run,.50,.74),.75),t.m('MULTIPLY',ring,.5));w=t.m('MULTIPLY',t.m('MULTIPLY',w,low),film);f=w if f is None else t.m('ADD',f,w)
    if fog:
        a=t.noise(co,14,5,.65,.8);h=t.m('ADD',t.ramp(xyz.outputs[2],.79,.875),t.ramp(t.m('ABSOLUTE',xyz.outputs[0]),.78,.875,0,.8));w=t.m('MULTIPLY',t.ramp(t.m('ADD',a,t.m('MULTIPLY',h,.32)),.62,.86),fog);w=t.m('ADD',w,t.m('MULTIPLY',t.noise(co,190,3,.7),.012));f=w if f is None else t.m('ADD',f,w)
    if f is not None:
        f=t.m('MINIMUM',f,.75);di=t.n('BsdfDiffuse');di.inputs[0].default_value=(.62,.63,.64,1);tr=t.n('BsdfTranslucent');tr.inputs[0].default_value=(.62,.63,.64,1);sh=t.mixsh(f,sh,t.mixsh(.55,di.outputs[0],tr.outputs[0]))
    lp=t.n('LightPath');tp=t.n('BsdfTransparent');k=.97 if f is None else t.m('SUBTRACT',.97,f)
    if f is None:tp.inputs[0].default_value=(*[c*.97 for c in tint],1)
    else:t.L.new(t.rgb(k,k,k),tp.inputs[0])
    t.out(t.mixsh(lp.outputs['Is Shadow Ray'],sh,tp.outputs[0]));return m
def salted(base,name,amt=1.):
    """render script"""
    m=bpy.data.materials.get(name)
    if m:return m
    m=paint(base).copy();m.name=name;t=NT(m.node_tree);o=next(n for n in t.N if n.type=='OUTPUT_MATERIAL' and n.is_active_output);src=o.inputs[0].links[0].from_socket;co=t.n('TexCoord').outputs['Object'];xyz=t.n('SeparateXYZ');t.L.new(co,xyz.inputs[0]);low=t.ramp(xyz.outputs[2],.92,.30,.30,1.);big=t.noise(co,7,4,.6,.5)
    v=t.n('TexVoronoi',feature='F1');t.L.new(co,v.inputs[0]);v.inputs['Scale'].default_value=120;c=t.n('SeparateColor');t.L.new(v.outputs['Color'],c.inputs[0]);R=t.m('ADD',.10,t.m('MULTIPLY',c.outputs[1],.30));on=t.m('LESS_THAN',c.outputs[0],t.ramp(big,.35,.70,.12,.75))
    ring=t.m('MULTIPLY',on,t.m('ADD',t.m('MULTIPLY',t.ramp(v.outputs['Distance'],R,t.m('MULTIPLY',R,.8)),.28),t.m('MULTIPLY',t.ramp(t.m('ABSOLUTE',t.m('SUBTRACT',v.outputs['Distance'],R)),.035,0),.7)))
    run=t.m('MULTIPLY',t.ramp(t.noise(co,42,4,.62,.5,(1,1,.10)),.52,.76),.6);dust=t.m('MULTIPLY',t.ramp(t.noise(co,260,3,.7),.50,.75),t.ramp(big,.40,.70,.10,.55))
    f=t.m('MULTIPLY',t.m('MULTIPLY',t.m('ADD',t.m('ADD',ring,run),dust),low),amt*.62);f=t.m('MINIMUM',f,.85);d=t.n('BsdfDiffuse');d.inputs[1].default_value=.6;t.L.new(t.mixc(t.noise(co,55,3),(.30,.30,.29,1),(.58,.59,.60,1)),d.inputs[0])
    b=t.n('Bump');b.inputs['Strength'].default_value=.35;b.inputs['Distance'].default_value=.0004;t.L.new(f,b.inputs['Height']);t.L.new(b.outputs[0],d.inputs['Normal']);t.L.new(t.mixsh(f,src,d.outputs[0]),o.inputs[0]);return m
def m_plain(name,col,rough,metal=0.,bump=0.,sc=900.,dirt=.4):
    m,t=new(name)
    if not t:return m
    p=t.n('BsdfPrincipled');co=t.n('TexCoord').outputs['Object'];n=t.noise(co,11,5,.65,.5);g=t.noise(co,170,3,.7);w=t.m('MULTIPLY',t.ramp(t.m('ADD',t.m('MULTIPLY',n,.7),t.m('MULTIPLY',g,.3)),.46,.72),dirt)
    t.L.new(t.mixc(w,(*col,1),(.16,.155,.145,1)),p.inputs['Base Color']);t.L.new(t.m('ADD',rough,t.m('MULTIPLY',w,.35)),p.inputs['Roughness']);p.inputs['Metallic'].default_value=metal
    if bump:b=t.n('Bump');b.inputs['Strength'].default_value=bump;b.inputs['Distance'].default_value=.0003;t.L.new(t.noise(co,sc,2,.5),b.inputs['Height']);t.L.new(b.outputs[0],p.inputs['Normal'])
    t.out(p.outputs[0]);return m
def drive(idb,path,prop,gain,i=-1):
    """render script"""
    fc=idb.driver_add(path,i) if i>=0 else idb.driver_add(path);d=fc.driver;d.type='AVERAGE';[d.variables.remove(v) for v in list(d.variables)];v=d.variables.new();v.name='v';v.type='SINGLE_PROP';v.targets[0].id=ROOT;v.targets[0].data_path=f'["{prop}"]'
    for q in list(fc.modifiers):fc.modifiers.remove(q)
    g=fc.modifiers.new('GENERATOR');g.mode='POLYNOMIAL';g.poly_order=1;g.coefficients=(0.,gain)
def beam_group():
    """render script"""
    g=bpy.data.node_groups.get('HF_lowbeam')
    if g:return g
    g=bpy.data.node_groups.new('HF_lowbeam','ShaderNodeTree');[g.interface.new_socket(n,in_out='INPUT',socket_type='NodeSocketFloat') for n in 'hv'];g.interface.new_socket('Color',in_out='OUTPUT',socket_type='NodeSocketColor')
    t=NT(g);i=g.nodes.new('NodeGroupInput');o=g.nodes.new('NodeGroupOutput');h,v=i.outputs[0],i.outputs[1]
    def ga(h0,sh,v0,sv,k):
        a=t.m('POWER',t.m('ABSOLUTE',t.m('DIVIDE',t.m('SUBTRACT',h,h0),sh)),2.);b=t.m('POWER',t.m('ABSOLUTE',t.m('DIVIDE',t.m('SUBTRACT',v,v0),sv)),2.);return t.m('MULTIPLY',t.m('EXPONENT',t.m('MULTIPLY',t.m('ADD',a,b),-1.)),k)
    cut=t.m('ADD',-.95,t.m('MULTIPLY',t.m('DIVIDE',t.m('SUBTRACT',h,-.4),2.4,clamp=True),.60))
    lum=t.m('ADD',t.m('ADD',ga(1.4,6.,-1.7,1.5,.78),ga(0,17,-3.4,3.2,.26)),t.m('ADD',ga(0,34,-7.,7.5,.075),ga(0,40,-16.,12.,.02)));glare=t.m('ADD',ga(0,24,0.,6.,.006),.0008)
    ch=[]
    for dv,k in((-.05,1.),(0.,1.),(.06,1.)):
        e=t.ramp(v,t.m('ADD',cut,.17+dv),t.m('ADD',cut,-.17+dv));ch.append(t.m('ADD',t.m('MULTIPLY',lum,e),glare))
    bb=t.n('Blackbody');bb.inputs[0].default_value=5500;vm=t.n('VectorMath',operation='MULTIPLY');t.L.new(t.rgb(*ch),vm.inputs[0]);t.L.new(bb.outputs[0],vm.inputs[1]);t.L.new(vm.outputs[0],o.inputs[0]);return g
def m_image():
    """render script"""
    m,t=new('HF_beam_image'+SFX)
    if not t:return m
    uv=t.n('UVMap');uv.uv_map='ang';x=t.n('SeparateXYZ');t.L.new(uv.outputs[0],x.inputs[0]);g=t.N.new('ShaderNodeGroup');g.node_tree=beam_group();t.L.new(x.outputs[0],g.inputs[0]);t.L.new(x.outputs[1],g.inputs[1]);e=t.n('Emission');e.name='发光';t.L.new(g.outputs[0],e.inputs[0]);drive(t.t,'nodes["发光"].inputs[1].default_value','head',W_IN/(4*math.pi*math.pi*LENS_R**2)*.25)
    a=t.n('AddShader');t.L.new(e.outputs[0],a.inputs[0]);t.L.new(t.n('BsdfTransparent').outputs[0],a.inputs[1]);t.out(a.outputs[0])
    if hasattr(m.cycles,'emission_sampling'):m.cycles.emission_sampling='NONE'
    return m
def m_guide(name,col,prop,gain,body=(.75,.76,.78)):
    return _guide(name+SFX,col,prop,gain,body)
def _guide(name,col,prop,gain,body):
    """render script"""
    m,t=new(name)
    if not t:return m
    p=t.n('BsdfPrincipled');p.inputs['Base Color'].default_value=(*body,1);p.inputs['Roughness'].default_value=.18;p.inputs['Transmission Weight'].default_value=.35;p.inputs['IOR'].default_value=1.49;e=t.n('Emission');e.name='发光';lw=t.n('LayerWeight');lw.inputs[0].default_value=.35;t.L.new(t.mixc(t.m('MULTIPLY',lw.outputs[1],.7),(*col,1),(*[c*.18 for c in col],1)),e.inputs[0]);drive(t.t,'nodes["发光"].inputs[1].default_value',prop,gain);a=t.n('AddShader');t.L.new(p.outputs[0],a.inputs[0]);t.L.new(e.outputs[0],a.inputs[1]);t.out(a.outputs[0]);return m
def m_core():
    """render script"""
    m,t=new('HF_core')
    if not t:return m
    co=t.n('TexCoord').outputs['Object'];x=t.n('SeparateXYZ');t.L.new(co,x.inputs[0]);w=t.m('ADD',x.outputs[0],t.m('MULTIPLY',t.noise(co,40,2),.0016));s=t.m('ABSOLUTE',t.m('SUBTRACT',t.m('FRACT',t.m('MULTIPLY',w,714.)),.5));k=t.ramp(s,.10,.30);n=t.noise(co,16,5,.7,.6);p=t.n('BsdfPrincipled');t.L.new(t.mixc(k,(.012,.012,.012,1),t.mixc(t.ramp(n,.45,.70),(.16,.165,.17,1),(.10,.088,.07,1))),p.inputs['Base Color']);p.inputs['Metallic'].default_value=.55;p.inputs['Roughness'].default_value=.5;t.out(p.outputs[0]);return m

def lamp_loop(g=0.):return rs(to_sz(S.edge('head_lamp',1000,g)[0]),.0045)
def grille_loop(g=0.):return rs(to_sz(S.edge('grille',400,g)[0]),.005)
def fender_seam():
    """render script"""
    a=to_sz(S.edge('head_lamp',1000)[0]);a=a[a[:,1]>.775];a=a[np.argmax(a[:,0]-.35*a[:,1])];y=SP.AXF+math.sqrt(S.ARCH_R**2-(.70-S.TYRE_R)**2);x,_=S.side(y,.70);b=to_sz(np.array([float(x),y,.70]));t=np.linspace(0,1,40)[:,None]
    q=a*(1-t)+b*t;q[:,1]+=.010*np.sin(np.pi*t[:,0]);return sz3(q[:,0],q[:,1])[0]
def corner_seam(d=0.):
    """render script"""
    a,_=S.lift('z',np.array(hood_front(1.)));L=S.edge('head_lamp',600)[0];x=HOOD_X+d;L=L[L[:,2]>.80];zb=L[np.abs(L[:,0]-x).argmin()][2];z=np.linspace(a[2]-.002+d,zb,40);y,_=S.front(np.full(40,x),z);return np.stack([np.full(40,x),y,z],1)
Z_LIP=.292
def hood_front(t):
    """render script"""
    H=np.asarray(S.EDGES['hood'][1])
    mid=.5*(H[:,1].min()+H[:,1].max());f=H[H[:,1]>mid];f=f[np.argsort(f[:,0])];X=f[-1,0]*np.asarray(t,float);return X,np.interp(X,f[:,0],f[:,1])
HOOD_X=float(hood_front(1.)[0])
def fascia_outline():
    """render script"""
    G=.002;hx,hy=hood_front(np.linspace(0,1,90));top,_=S.lift('z',np.stack([hx,hy+G],1));top=to_sz(top);La=lamp_loop(0);x3=sz3(La[:,0],La[:,1])[0][:,0]
    up=La[:,1]>.80;i0=np.where(up,np.abs(x3-(HOOD_X-G)),9).argmin();se=to_sz(fender_seam());i1=np.linalg.norm(La-se[0],axis=1).argmin()
    La=np.roll(La,-i0,0);i1=(i1-i0)%len(La)
    if La[:i1+1,0].min()>La[:,0].min()+1e-3:La=np.r_[La[:1],La[:0:-1]];i1=len(La)-i1
    if La[:i1+1,0].min()>La[:,0].min()+1e-4:raise RuntimeError('大灯轮廓走反了')
    q=corner_seam(-G);top=np.vstack([top[top[:,1]>q[0,2]-.03],to_sz(q)[1:-1]]);se=se[1:]-np.array([0,G]);z=np.linspace(.70-G,Z_LIP,80);y=SP.AXF+np.sqrt((S.ARCH_R+.000)**2-(z-S.TYRE_R)**2);x,_=S.side(y,z);ar=to_sz(np.stack([x,y,z],1));bt=np.stack([np.linspace(ar[-1,0],0,150)[1:],np.full(149,Z_LIP)],1)
    R=np.vstack([top,La[:i1+1],se,ar[1:],bt]);R=rs(R,.005,False);R[0,0]=R[-1,0]=0;return np.vstack([R,(R[1:-1]*[-1,1])[::-1]])
def rp(pts,step=.004):return rs(xz(S.rpoly(pts,8)),step)
def lower_loop():
    """render script"""
    return rp([(.190,.322,.012),(.580,.322,.018),(.545,.468,.022),(.385,.478,.03),(.190,.366,.014)])
def fog_loop():return rp([(.635,.318,.016),(.785,.330,.02),(.775,.415,.016),(.610,.418,.016)],.003)
def circ(x,z,r,n=40):
    c=xz([(x,z)])[0];return np.array([(c[0]+r*math.cos(TAU*i/n),z+r*math.sin(TAU*i/n)) for i in range(n)])
SENS=((.300,.538),(.700,.470))

def bumper():
    fo=fascia_outline();ho=[grille_loop()]
    for f in(lower_loop(),fog_loop(),*[circ(x,z,.0098) for x,z in SENS]):ho+=[f,flip(f)]
    V,F,N,_=skin(fo,ho,g=.05 if LOD else .0155);mk('HF_bumper',V,F,paint('H_paint'),N)
    bk=m_plain('HF_black_tex',(.012,.012,.013),.55,0,.5,1400,.55)

    a=fo[np.argmin(np.abs(fo[:,1]-Z_LIP)+(fo[:,0]<0)*9-fo[:,0]*.001)][0];s=np.linspace(-a,a,60 if LOD else 300);prof=[(-.004,-.020),(-.003,.002),(-.004,.006),(-.030,.009),(-.050,.006),(-.056,.001),(-.058,-.006),(-.057,-.045)];P,Nn=sz3(s,np.full(len(s),Z_LIP));Nh=Nn*[1,1,0];Nh/=np.linalg.norm(Nh,axis=1,keepdims=True);up=np.tile([0,0,1.],(len(s),1));mk('HF_lip',*sweep(P,up,Nh,prof+[(-.052,-.047),(-.010,-.024)],False),bk,smooth=40)
    q=P-Nh*.04;V=[];F=[]
    for i,p in enumerate(q):yb=2.45+.20*float(S.ss((abs(p[0])-.42)/.07));V+=[(p[0],p[1],.2352),(p[0],min(yb,p[1]-.001),.2352+.012*(p[1]>yb))]
    F=[[2*i,2*i+1,2*i+3,2*i+2] for i in range(len(q)-1)];o=mk('HF_undertray',V,F,bk,smooth=40)

    h,n=S.lift('z',np.stack(hood_front(np.linspace(-1,1,160)),1));p=h-n*.013;T=np.gradient(p,axis=0);T/=np.linalg.norm(T,axis=1,keepdims=True);mk('HF_hood_seal',*sweep(p,n,np.cross(T,n),rrect(.008,.014,.003),False),paint('H_rubber'),smooth=50)

    L=[];R=[]
    for sx in(1,-1):
        for x,z in SENS:
            c=xz([(x,z)])[0];p,n=sz3(c[0]*sx,z);u=np.cross([0,0,1.],n);u/=np.linalg.norm(u);w=np.cross(n,u)
            for tgt,pr in((L,[(0,-.0002),(.004,-.0002),(.0072,-.0006),(.0079,-.0016),(.0079,-.012)]),(R,[(.0084,-.010),(.0084,-.0022),(.0088,-.0016),(.0100,-.0018),(.0112,-.004),(.0112,-.010)])):
                v,f=lathe((0,0,0),pr,40);tgt.append((np.array([p+u*a[0]+n*a[1]+w*a[2] for a in v]),f))
    mk('HF_sensors',*merge(L),paint('H_paint'));mk('HF_sensor_rings',*merge(R),paint('H_rubber'))
def in_rows(loop,z):
    a,b=loop,np.roll(loop,-1,0);m=(a[:,1]>z)!=(b[:,1]>z);x=a[m,0]+(z-a[m,1])*(b[m,0]-a[m,0])/(b[m,1]-a[m,1]);return x.min(),x.max()
def grille():
    ch=salted('H_chrome','HF_chrome_salt',.65);bk=m_plain('HF_black_tex',(.012,.012,.013),.55);lp=grille_loop();P,N=sz3(lp[:,0],lp[:,1]);B=frame3(P,N,True,area(lp))

    mk('HF_grille_frame',*sweep(P,B,N,[(.0022,-.020),(.0022,-.001),(.0032,.0018),(.0055,.0032),(.0085,.0030),(.0112,.0012),(.0128,-.0025),(.0150,-.018),(.0158,-.034),(.0135,-.034)]),ch,smooth=38)

    inn=grow(lp,-.012);L=[];ph=.040 if LOD else .012;kk=.40;x1=inn[:,0].max();q=rrect(.010,.0024,.0009,1) if not LOD else [(.005,-.0025),(.005,.0025),(-.005,.0025),(-.005,-.0025)]
    for sg in(1,-1):
        for c in np.arange(inn[:,1].min()-kk*x1,inn[:,1].max()+kk*x1,ph):
            s=np.linspace(-x1,x1,700);z=c+sg*kk*s;k=np.flatnonzero(inside(inn,np.stack([s,z],1)))
            if len(k)<12:continue
            a,b=s[k[0]]-.004,s[k[-1]]+.004;n0=3 if LOD else max(4,int((b-a)/.036)+1);s=np.linspace(a,b,n0);p,n=sz3(s,c+sg*kk*s);nh=n*[1,1,0];nh/=np.linalg.norm(nh,axis=1,keepdims=True);T=np.gradient(p,axis=0);T/=np.linalg.norm(T,axis=1,keepdims=True);w=np.cross(T,nh);w/=np.linalg.norm(w,axis=1,keepdims=True);L.append(sweep(p-nh*(.0135+.0004*sg),nh,w,q,False))
    mk('HF_grille_mesh',*merge(L),ch,smooth=40)
    v,f=sweep(P,B,N,[(.002,-.018),(.004,-.018),(.010,-.085),(.006,-.085)]);mk('HF_grille_duct',v,f,bk,smooth=40)

    L=[]
    for lp in(lower_loop(),flip(lower_loop())):
        P,N=sz3(lp[:,0],lp[:,1]);B=frame3(P,N,True,area(lp));L.append(sweep(P,B,N,[(.0022,-.016),(.0022,-.004),(.004,-.0025),(.0068,-.004),(.008,-.03),(.006,-.03)]));inn=grow(lp,-.004)
        for z in np.arange(.346,.47,.0245):
            a,b=in_rows(inn,z);nb=4 if LOD else 24;s=np.linspace(a,b,nb);p,n=sz3(s,np.full(nb,z));nh=n*[1,1,0];nh/=np.linalg.norm(nh,axis=1,keepdims=True);L.append(sweep(p-nh*.018,nh,np.tile([0,0,1.],(nb,1)),rrect(.020,.0036,.0014,1 if LOD else 2),False))
        for s in np.linspace(inn[:,0].min(),inn[:,0].max(),9)[1:-1]:
            z=np.linspace(.32,.48,30);k=np.flatnonzero(inside(inn,np.stack([np.full(30,s),z],1)))
            if len(k)<3:continue
            z=np.linspace(z[k[0]]-.004,z[k[-1]]+.004,3 if LOD else 7);p,n=sz3(np.full(len(z),s),z);nh=n*[1,1,0];nh/=np.linalg.norm(nh,axis=1,keepdims=True);L.append(sweep(p-nh*.021,nh,np.cross([0,0,1.],nh),rrect(.020,.0040,.0014,1 if LOD else 2),False))
    mk('HF_lower_grille',*merge(L),bk,smooth=45)
def cooling():
    al=m_plain('HF_alu_raw',(.42,.43,.44),.42,1.,.2,500,.6);rub=paint('H_rubber');bk=m_plain('HF_black_tex',(.012,.012,.013),.55)
    Y=2.80;L=[]
    for z in np.arange(.285,.855,.0092):v,f=boxm(-.40,.40,Y-.010,Y+.0012,z-.0009,z+.0009);L.append((v,f))
    mk('HF_condenser_tubes',*merge(L),al,smooth=30);mk('HF_condenser_core',[(-.40,Y,.28),(.40,Y,.28),(.40,Y,.86),(-.40,Y,.86)],[(0,1,2,3)],m_core())
    L=[tube([(sx*.411,Y-.004,z) for z in np.linspace(.27,.87,8)],.0125,24) for sx in(1,-1)];mk('HF_condenser_tanks',*merge(L),al,smooth=40)
    sh=[boxm(-.47,-.425,2.60,2.86,.25,.90),boxm(.425,.47,2.60,2.86,.25,.90),boxm(-.47,.47,2.60,2.86,.88,.90),boxm(-.47,.47,2.60,2.86,.247,.262),boxm(-.62,.62,2.585,2.60,.24,.90)];mk('HF_shroud',*merge(sh),bk,smooth=30)

    x=np.linspace(-.60,.60,50);mk('HF_crash_beam',*sweep(np.stack([x,2.885-.10*(x/.6)**2,0*x+.465],1),np.tile([0,1.,0],(50,1)),np.tile([0,0,1.],(50,1)),rrect(.040,.075,.006),False),al,smooth=35)

    h=spline([(.60,2.66,.335),(.535,2.80,.330),(.44,2.862,.352),(.32,2.872,.372),(.235,2.850,.372),(.215,2.79,.372)],80);r=np.full(len(h),.019);r+=.0004*np.sin(np.arange(len(h))*2.1);mk('HF_hose_rad',*tube(h,r,28),rub,smooth=60)
    L=[]
    for i in(26,58):
        T=h[i+1]-h[i-1];T/=np.linalg.norm(T);q=np.array([h[i]+T*d for d in(-.0052,-.0044,.0044,.0052)]);L.append(tube(q,[.0198,.0207,.0207,.0198],36));w=np.cross(T,[0,0,1.]);w/=np.linalg.norm(w);c=h[i]+np.array([0,0,1.])*.0245;v,f=tube([c-w*.011,c-w*.004,c-w*.0039,c+w*.009],[.0032,.0032,.0045,.0045],16);L.append((v,f))
    mk('HF_hose_clamps',*merge(L),al,smooth=35)
    L=[tube(spline([(-.60,2.68,.40),(-.52,2.83,.392),(-.40,2.862,.383),(-.29,2.858,.383),(-.262,2.80,.383)],60),.0065,18),tube(spline([(-.60,2.66,.36),(-.50,2.85,.352),(-.34,2.880,.346),(-.17,2.866,.340),(-.14,2.80,.340)],60),.0095,20)];mk('HF_ac_lines',*merge(L),al,smooth=60)
    L=[boxm(-.300,-.262,2.838,2.876,.366,.400),boxm(-.178,-.142,2.846,2.884,.322,.358)];bev(mk('HF_ac_blocks',*merge(L),al,smooth=30),.002)
    mk('HF_washer_hose',*tube(spline([(-.62,2.70,.31),(-.42,2.86,.300),(-.10,2.872,.306),(.22,2.868,.298),(.62,2.70,.312)],80),.0042,12),rub,smooth=60)
def fog():
    bk=m_plain('HF_black_tex',(.012,.012,.013),.55);ch=salted('H_chrome','HF_chrome_salt',.65);gl=m_glass('HF_fog_glass',1.49,0,.8,.45);V1=[];V2=[];V3=[];V4=[]
    for sx in(1,-1):
        lp=fog_loop();lp=lp if sx>0 else flip(lp);P,N=sz3(lp[:,0],lp[:,1]);B=frame3(P,N,True,area(lp));c=P.mean(0);yb=P[:,1].min()-.022;V1.append(sweep(P,B,N,[(.002,-.014),(.002,-.003),(.0035,-.0015),(.0060,-.003),(.0060,-.014)]))
        Q=P+B*.006-N*.010;m=len(Q);cx=c[0]-sx*.010;cz=c[2];rr=[]
        ang=np.arctan2(Q[:,2]-cz,Q[:,0]-cx);C=np.stack([cx+.034*np.cos(ang),np.full(m,yb),cz+.034*np.sin(ang)],1);V=[];F=[]
        for k,t in enumerate((0,.25,.5,.75,.95,1.)):e=t*t*(3-2*t);V.append(Q*(1-e)+C*e)
        for k in range(5):F+=[[k*m+i,k*m+(i+1)%m,(k+1)*m+(i+1)%m,(k+1)*m+i] for i in range(m)]
        V1.append((np.vstack(V),F));o=(cx,yb,cz);V2.append(lathe(o,[(.034,-.002),(.0345,.002),(.0325,.0036),(.0300,.0030),(.0296,-.002),(.026,-.014),(.018,-.024),(.007,-.029),(0,-.029)],56))
        V3.append(lathe(o,[(0,.0045),(.012,.0040),(.022,.0026),(.0295,.0004),(.0295,-.0020),(.022,.0000),(.012,.0014),(0,.0019)],56));V4.append(lathe(o,[(0,-.012),(.0045,-.013),(.0065,-.016),(.0065,-.028),(0,-.028)],24))
    mk('HF_fog_pocket',*merge(V1),bk,smooth=40);mk('HF_fog_reflector',*merge(V2),ch,smooth=40);mk('HF_fog_glass',*merge(V3),gl,smooth=40);mk('HF_fog_bulb',*merge(V4),paint('H_alloy'),smooth=40)
def plate_front():
    bk=m_plain('HF_black_tex',(.012,.012,.013),.55);zc=.398;p,_=S.front(np.array([0.,.15]),np.array([zc,zc]));y=float(p.max())+.0105
    def rb(w,h,r,y0,y1,holes=0):
        q=np.array(rrect(w,h,r,6));m=len(q);V=np.vstack([np.c_[q[:,0],np.full(m,yy),q[:,1]+zc] for yy in(y0,y1)]);return V,[[i,(i+1)%m,m+(i+1)%m,m+i] for i in range(m)]+[list(range(m)),list(range(m,2*m))]
    v,f=rb(.318,.166,.010,y-.012,y);bev(mk('HF_plate_bracket',v,f,bk,smooth=30),.0015)
    w=m_plain('HF_plate_white',(.62,.62,.59),.38,0,.15,900,.45);ink=m_plain('HF_plate_ink',(.012,.02,.055),.42,0,0,900,.2)
    v,f=rb(.3048,.1524,.010,y+.0004,y+.0014);bev(mk('HF_plate',v,f,w,smooth=30),.0004)

    q=np.array(rrect(.2968,.1444,.008,8));c=np.c_[q[:,0],np.full(len(q),y+.0013),q[:,1]+zc];T=np.roll(c,-1,0)-np.roll(c,1,0);T/=np.linalg.norm(T,axis=1,keepdims=True);a=np.cross(T,[0,1.,0]);mk('HF_plate_rim',*sweep(c,a,np.tile([0,1.,0],(len(q),1)),[(.0016*math.cos(k),.0010*math.sin(k)) for k in np.linspace(0,TAU,10,endpoint=False)]),w,smooth=60)
    cu=bpy.data.curves.new('HF_t','FONT');cu.body=SP.PLATE_TEXT;ft=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../fonts/NotoSansSC-Bold.otf')
    if os.path.exists(ft):cu.font=bpy.data.fonts.load(ft,check_existing=True)
    cu.size=.1;cu.extrude=.0007;cu.bevel_depth=.0004;cu.bevel_resolution=1;cu.resolution_u=5;cu.space_character=1.08;o=bpy.data.objects.new('HF_t',cu);bpy.context.scene.collection.objects.link(o);bpy.context.view_layer.update();me=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()));bpy.data.objects.remove(o);bpy.data.curves.remove(cu)
    c=np.array([v.co[:] for v in me.vertices]);lo,hi=c.min(0),c.max(0);sx,sz=.252/(hi[0]-lo[0]),.068/(hi[1]-lo[1]);me.materials.clear()
    me.vertices.foreach_set('co',np.c_[-(c[:,0]-(lo[0]+hi[0])/2)*sx,y+.0016+c[:,2],(c[:,1]-(lo[1]+hi[1])/2)*sz+zc].ravel());me.update();obj('HF_plate_text',me,ink)
    b=bmesh.new();b.from_mesh(me);bmesh.ops.recalc_face_normals(b,faces=b.faces);b.to_mesh(me);b.free();me.shade_smooth();me.set_sharp_from_angle(angle=.5)
    L=[lathe((x,y+.0014,zc+z),[(0,.0024),(.0012,.0023),(.0016,.0032),(.0042,.0026),(.0056,.0010),(.0058,0)],24) for x in(-.0889,.0889) for z in(-.0615,.0615)];mk('HF_plate_screws',*merge(L),paint('H_alloy'),smooth=45)
CELLS=((.588,'far'),(.670,'low'),(.752,'low'))
LENSES=[]
def lens_prof(R=.0215,k=-.45,r=LENS_R,edge=.0028,n=22):
    sag=lambda q:q*q/R/(1+math.sqrt(1-(1+k)*q*q/R/R));s=sag(r);return [(0,0.)]+[(q,-sag(q)) for q in np.linspace(0,r,n)[1:]]+[(r+.0008,-s-.0006),(r+.0008,-s-edge),(r-.0002,-s-edge-.0004),(r*.5,-s-edge-.0004),(0,-s-edge-.0004)],s+edge+.0004
def headlamp(sx):
    k='R' if sx>0 else 'L';fl=(lambda q:q) if sx>0 else flip;sat=m_plain('HF_lamp_black',(.010,.010,.011),.30,0,.12,1100,.22);tub=m_plain('HF_lamp_tub',(.018,.018,.020),.42,0,.35,1200,.35);refl,t=new('HF_reflector')
    if t:
        p=t.n('BsdfPrincipled');p.inputs['Base Color'].default_value=(.80,.81,.82,1);p.inputs['Metallic'].default_value=1;co=t.n('TexCoord').outputs['Object'];t.L.new(t.m('ADD',.045,t.m('MULTIPLY',t.ramp(t.noise(co,60,4,.7),.45,.8),.16)),p.inputs['Roughness']);t.out(p.outputs[0])
    cov=[paint_clear(),m_glass('HF_lens_inner',1.586,.34,0,0)];lp=fl(lamp_loop(-.003));V,F,N,M=plate(lp,(),0.,.0028,g=.03 if LOD else .008);o=mk(f'HF_lamp_cover_{k}',V,F,cov,N,mi=M)
    DEP=.040;lo=fl(lamp_loop(-.0045));P,N=sz3(lo[:,0],lo[:,1]);B=frame3(P,N,True,area(lo));D=(P-N*DEP);inn=P+B*.0035-N*DEP

    v,f=sweep(P,B,N,[(-.0012,-.0034),(.0034,-.0034),(.0036,-.0075),(.0030,-.0085),(.0035,-DEP-.004),(-.0012,-DEP-.004)]);mk(f'HF_lamp_wall_{k}',v,f,tub,smooth=38)

    face=fl(lamp_loop(-.0065));cl=[]
    for x,kind in CELLS:
        o2=S.outline('head_lamp',1200);h=.035
        def zz(v):
            q=o2[(np.abs(o2[:,0]-v)<.002)][:,1];return q.min()+.0175,q.max()-.0070
        (a,b),(c_,d)=zz(x-h),zz(x+h);c=xz(S.rpoly([(x-h,a,.010),(x+h,c_,.010),(x+h,d,.010),(x-h,b,.010)],7));cl.append((kind,rs(fl(c),.0025)))
    V,F,N1,M=plate(face,[c for _,c in cl],-DEP,.0025,g=.03 if LOD else .009);mk(f'HF_lamp_bezel_{k}',V,F,sat,N1)
    bowl=[];ring=[];lens=[];barr=[];led=[];pr,th=lens_prof();F0=.0215/.49;bfl=F0-th/1.49
    for ci,(kind,c) in enumerate(cl):
        P,N=sz3(c[:,0],c[:,1],-DEP);m=len(P);cx,cz=P[:,0].mean(),P[:,2].mean();yr=P[:,1].min()-.013;an=np.arctan2(P[:,2]-cz,P[:,0]-cx);C=np.stack([cx+.0268*K*np.cos(an),np.full(m,yr),cz+.0268*K*np.sin(an)],1);V=[];Fa=[]
        T=(0,.08,.2,.35,.5,.65,.8,.92,1.)
        for t in T:e=1-(1-t)**2.0;V.append(np.c_[P[:,0]*(1-e)+C[:,0]*e,P[:,1]*(1-t)+C[:,1]*t,P[:,2]*(1-e)+C[:,2]*e])
        for j in range(len(T)-1):Fa+=[[j*m+i,j*m+(i+1)%m,(j+1)*m+(i+1)%m,(j+1)*m+i] for i in range(m)]
        bowl.append((np.vstack(V),Fa));o=(cx,yr,cz);ring.append(lathe(o,[(r_*K,y_) for r_,y_ in[(.0275,-.004),(.0275,.0008),(.0268,.0018),(.0254,.0016),(.0244,.0002),(.0241,-.004),(.0241,-.010),(.0275,-.010)]],56))
        ya=yr+.0035;o=(cx,ya,cz);lens.append(lathe(o,pr[:22:7]+pr[-4:-3]+pr[-1:] if LOD else pr[:22:2]+pr[21:],16 if LOD else 72));yb=ya-th;barr.append(lathe((cx,yb,cz),[(r_*K,y_) for r_,y_ in[(.0239,.004),(.0243,-.001),(.0300,-bfl*.7),(.0310,-bfl-.004),(.0318,-bfl-.004),(.0310,-bfl*.7),(.0252,.004)]],48))
        yf=yb-bfl;fo=(cx,yf,cz)
        bowl.append(lathe(fo,[(r_*K,y_) for r_,y_ in[(.0308,-.002),(.0290,-.014),(.0235,-.026),(.0150,-.034),(.006,-.038),(0,-.0385)]],48));led.append(boxm(cx-.0058,cx-.0012,yf-.0372,yf-.0362,cz-.002,cz+.002));led.append(boxm(cx+.0012,cx+.0058,yf-.0372,yf-.0362,cz-.002,cz+.002))
        me=bpy.data.meshes.new('HF_img');n=3 if LOD else 16;xs=np.linspace(-.029*K,.029*K,n+1);zs=np.linspace(-.0145*K,.0145*K,n+1);me.from_pydata([(cx+a,yf,cz+b) for b in zs for a in xs],[],[[j*(n+1)+i,j*(n+1)+i+1,(j+1)*(n+1)+i+1,(j+1)*(n+1)+i] for j in range(n) for i in range(n)]);uv=me.uv_layers.new(name='ang')
        for l in me.loops:i=l.vertex_index;a,b=xs[i%(n+1)],zs[i//(n+1)];uv.data[l.index].uv=(-math.degrees(math.atan(a/F0)),-math.degrees(math.atan(b/F0)))
        if kind=='low':
            i=obj(f'HF_beam_image_{k}{ci}',me,m_image());i.visible_shadow=False;i.visible_diffuse=False
            for nm,W_ in((f'HF_beam_{k}{ci}{SFX}',W_BEAM),(f'HF_glow_{k}{ci}{SFX}',W_IN)):
                l=bpy.data.lights.new(nm,'SPOT');l.energy=0;l.spot_size=math.radians(150);l.spot_blend=.35;l.shadow_soft_size=.018;l.use_nodes=True;t=NT(l.node_tree);t.N.clear();tc=t.n('VectorTransform',vector_type='VECTOR',convert_from='WORLD',convert_to='OBJECT');t.L.new(t.n('NewGeometry').outputs['Incoming'],tc.inputs[0]);x=t.n('SeparateXYZ');t.L.new(tc.outputs[0],x.inputs[0]);mz=t.m('MULTIPLY',x.outputs[2],-1.)
                hh=t.m('DEGREES',t.m('ARCTANGENT',t.m('DIVIDE',x.outputs[0],mz)));vv=t.m('DEGREES',t.m('ARCTANGENT',t.m('DIVIDE',x.outputs[1],mz)));g=t.N.new('ShaderNodeGroup');g.node_tree=beam_group();t.L.new(hh,g.inputs[0]);t.L.new(vv,g.inputs[1]);e=t.n('Emission');t.L.new(g.outputs[0],e.inputs[0]);e.inputs[1].default_value=1;t.L.new(e.outputs[0],t.n('OutputLight').inputs[0])
                lo_=bpy.data.objects.new(l.name,l);COL.objects.link(lo_);lo_.parent=BODY;lo_.matrix_parent_inverse=BODY.matrix_world.inverted();lo_.location=(cx,ya-.004,cz);lo_.rotation_euler=(math.pi/2,0,0);lo_.visible_camera=False;lo_.visible_transmission=False;OBJ.append(lo_);drive(l,'energy','head',W_)
            LENSES.append((sx,cx,ya,cz))
        else:
            v,f=[tuple(x.co) for x in me.vertices],[tuple(q.vertices) for q in me.polygons];bpy.data.meshes.remove(me)
        s=boxm(cx-.031*K,cx+.031*K,yf-.0016,yf-.0004,cz+.0005,cz+.0255*K) if kind=='low' else None
        if s:barr.append(s)
    mk(f'HF_lamp_bowls_{k}',*merge(bowl),refl,smooth=40);mk(f'HF_lamp_rings_{k}',*merge(ring),paint('H_chrome'),smooth=40);mk(f'HF_lamp_lenses_{k}',*merge(lens),m_glass('HF_projector_glass',1.49),smooth=40);mk(f'HF_lamp_barrels_{k}',*merge(barr),sat,smooth=35);mk(f'HF_lamp_leds_{k}',*merge(led),m_plain('HF_phosphor',(.75,.60,.10),.6,0,0,900,0),smooth=30)

    a=lamp_loop(0);zz=np.linspace(.389,.874,120);r=np.array([in_rows(a,z) for z in zz]);r2=np.where(zz<.72,r.mean(1),r[:,1]-.0165);w=np.exp(-np.linspace(-2,2,21)**2);w/=w.sum();r2=np.convolve(np.pad(r2,10,mode='reflect',reflect_type='odd'),w,'valid')
    gd=m_guide('HF_drl',(1.,.93,.88),'drl',30.);D=[(.0052*math.cos(u),.0060*math.sin(u)) for u in np.linspace(0,TAU,16,endpoint=False)]
    p,n=sz3(r2*sx,zz);B=np.cross(np.gradient(p,axis=0),n);B/=np.linalg.norm(B,axis=1,keepdims=True);mk(f'HF_drl_{k}',*sweep(p-n*.020,B,n,D,False),gd,smooth=60);mk(f'HF_drl_tray_{k}',*sweep(p-n*.029,B,n,[(-.0074,.004),(-.0064,.004),(-.0054,-.002),(.0054,-.002),(.0064,.004),(.0074,.004),(.0074,-.005),(-.0074,-.005)],False),paint('H_chrome'),smooth=40);p2,n2=p,n

    s=np.linspace(.560,.830,170);x0=lamp_loop(-.012);b=np.array([[v,x0[np.abs(x0[:,0]-v).argsort()[:6],1].min()+.0050] for v in s]);b[:,1]=np.polyval(np.polyfit(b[:,0],b[:,1],4),b[:,0]);p,n=sz3(b[:,0]*sx,b[:,1]);T=np.gradient(p,axis=0);T/=np.linalg.norm(T,axis=1,keepdims=True);B=np.cross(T,n);B*=np.sign(B[:,2:3]);rp_=(.0008*np.abs(np.sin(np.arange(170)*math.pi/4)))[:,None];mk(f'HF_turn_{k}',*sweep(p-n*(.026-rp_),n,B,rrect(.008,.0075,.0022,2),False),m_guide('HF_turn_'+k,(1.,.22,.004),'turn_'+k.lower(),11.,(.17,.165,.16)),smooth=60)

    q=np.array([(in_rows(a,z)[1]-.0062,z) for z in np.linspace(.806,.868,16)]);p,n=sz3(q[:,0]*sx,q[:,1]);B=np.cross(np.gradient(p,axis=0),n);B/=np.linalg.norm(B,axis=1,keepdims=True);mk(f'HF_side_reflex_{k}',*sweep(p-n*.012,B,n,rrect(.0055,.003,.001),False),m_plain('HF_amber',(.55,.16,.012),.2,0,.6,500,0),smooth=40)

    for nm,prop,col,W_,c,nn,(lx,ly) in(('HF_drl_light_'+k,'drl',(1.,.93,.88),2.2,p2[45],n2[45],(.012,.42)),('HF_turn_light_'+k,'turn_'+k.lower(),(1.,.30,.015),5.,*[v[85] for v in sz3(b[:,0]*sx,b[:,1])],(.20,.010))):
        l=bpy.data.lights.new(nm+SFX,'AREA');l.shape='RECTANGLE';l.size,l.size_y=lx,ly;l.color=col;l.energy=0;o=bpy.data.objects.new(nm+SFX,l);COL.objects.link(o);o.parent=BODY;o.matrix_parent_inverse=BODY.matrix_world.inverted();o.location=c+nn*.004;o.rotation_euler=Vector(nn).to_track_quat('-Z','Y').to_euler();o.visible_camera=o.visible_glossy=o.visible_transmission=False;OBJ.append(o);drive(l,'energy',prop,W_)
def paint_clear():return m_glass('HF_lamp_glass',1.586,0,1.,.26)
def link_lights():
    """render script"""
    inn=[o for o in OBJ if o.type=='MESH' and o.name.startswith(('HF_lamp_','HF_drl','HF_turn','HF_side_reflex','HF_beam_image'))];own=inn+[o for o in OBJ if o.type=='MESH' and o.name.startswith(('HF_bumper','HF_lip'))]
    for n,L,st in(('HF_LL_beam',own,'EXCLUDE'),('HF_LL_glow',inn,'INCLUDE')):
        c=bpy.data.collections.new(n+SFX)
        for o in L:c.objects.link(o)
        for q in c.collection_objects:q.light_linking.link_state=st
        for o in OBJ:
            if o.type=='LIGHT' and o.name.startswith(n.replace('LL_','')+'_'):o.light_linking.receiver_collection=c
def empties(col):
    global ROOT,BODY
    def e(n,p,loc):
        o=bpy.data.objects.get(n)
        if not o:
            o=bpy.data.objects.new(n,None);o.empty_display_size=.3;col.objects.link(o);o.parent=p;o.location=loc if not p else Vector(loc)-p.matrix_world.translation
        return o
    ROOT=e(SP.ROOT+SFX,None,(0,0,0));bpy.context.view_layer.update();BODY=e(SP.BODY+SFX,ROOT,(0,SP.AXR,.5));bpy.context.view_layer.update()
    for p in SP.LIGHT_PROPS:
        if p not in ROOT:ROOT[p]=0.;ROOT.id_properties_ui(p).update(min=0.,max=1.,soft_min=0.,soft_max=1.)
def gain(k):
    """render script"""
    for l in bpy.data.lights:
        if l.name.startswith('HF_beam_') and l.animation_data:
            for f in l.animation_data.drivers:f.modifiers[0].coefficients=(0.,W_BEAM*k)
def build(col,suffix='',lod=False):
    """render script"""
    global COL,SFX,LOD
    COL=col;SFX=suffix;LOD=lod;OBJ.clear();LENSES.clear();empties(col)
    bumper();grille()
    if not lod:cooling()
    fog();plate_front();headlamp(1);headlamp(-1);link_lights()
    if lod:
        mk('HF_back',*merge([boxm(-.60,.60,2.60,2.80,.25,.90)]),m_plain('HF_black_tex',(.012,.012,.013),.55),smooth=30)
        for o in [o for o in bpy.data.objects if '_弃' in o.name]:m=o.data;bpy.data.objects.remove(o);bpy.data.meshes.remove(m)
        for o in OBJ:
            if o.type!='MESH':continue
            T=next((LOD_TRI[k] for k in sorted(LOD_TRI,key=len,reverse=True) if o.name.startswith(k)),None);c=sum(len(p.vertices)-2 for p in o.data.polygons)
            if not T or c<=T:continue
            q=o.modifiers.new('d','DECIMATE');q.ratio=T/c;n=o.data;o.data=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()));o.modifiers.clear();o.data.name=o.name;bpy.data.meshes.remove(n)
            if o.data.has_custom_normals:o.data.normals_split_custom_set([(0,0,0)]*len(o.data.loops))
            o.data.shade_smooth();o.data.set_sharp_from_angle(angle=.7)
    bpy.context.view_layer.update();r=list(OBJ);SFX='';LOD=False;return r
if __name__=='__main__':
    a=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [];[bpy.data.objects.remove(o) for o in list(bpy.data.objects)];c=bpy.data.collections.new('HERO_hearse');bpy.context.scene.collection.children.link(c);build(c,*(('_LOD',True) if 'lod' in a else ()));n=0
    for o in OBJ:
        if o.type!='MESH':continue
        me=o.data;b=bmesh.new();b.from_mesh(me);bad=sum(1 for e in b.edges if len(e.link_faces)>2);bd=sum(1 for e in b.edges if e.is_boundary);nan=not np.isfinite(np.array([v.co[:] for v in b.verts])).all();sl=sum(1 for f in b.faces if f.calc_area()<1e-11);t=sum(len(p.vertices)-2 for p in me.polygons);n+=t;P=np.array([v.co[:] for v in b.verts]);b.free();print(f'{o.name:24s} 三角{t:7d} 开边{bd:5d} 多面边{bad} 零面{sl} {"NaN!" if nan else ""} x{P[:,0].min():.3f}~{P[:,0].max():.3f} y{P[:,1].min():.3f}~{P[:,1].max():.3f} z{P[:,2].min():.3f}~{P[:,2].max():.3f}')
    print('总三角',n,'透镜',LENSES)
    if a:bpy.data.orphans_purge(do_recursive=True);bpy.ops.wm.save_as_mainfile(filepath=a[0],compress=True)
