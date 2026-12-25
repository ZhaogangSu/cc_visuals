"""render script"""
import bpy,math,os,random,bmesh
import numpy as np
from mathutils import Vector as V,Matrix,Euler,Quaternion,noise
D=bpy.data;pi=math.pi;HERE=os.path.dirname(os.path.abspath(__file__));G=9.81
class Bag(dict):
    __getattr__=dict.__getitem__;__setattr__=dict.__setitem__
def _col():
    c=D.collections.get('车内近景')
    if not c:c=D.collections.new('车内近景');bpy.context.scene.collection.children.link(c)
    return c
def _add(n,data,par=None,loc=(0,0,0)):
    o=D.objects.new(n,data);_col().objects.link(o);o.parent=par;o.location=loc;return o
def _nz(a,b=0.):return noise.noise(V((a,b*7.31+.37,b*3.1)))
def _pull(p,kick=()):
    """render script"""
    def g(f):
        v=p(f) if callable(p) else p;v=np.array(v if hasattr(v,'__len__') else (v,0,0),float)
        for t,dv in kick:
            if t<=f<t+1.5:v=v+np.array(dv,float)*20
        return v
    return g
def _bake(o,f0,**ch):
    """render script"""
    ad=o.animation_data or o.animation_data_create()
    if not ad.action:
        a=D.actions.new(o.name);s=a.slots.new(o.id_type,o.name);ad.action=a;ad.action_slot=s;a.layers.new('L').strips.new(type='KEYFRAME')
    cb=ad.action.layers[0].strips[0].channelbag(ad.action_slot,ensure=True)
    for p,A in ch.items():
        A=np.asarray(A,np.float32)
        p={'loc':'location','quat':'rotation_quaternion','rot':'rotation_euler','scl':'scale'}.get(p,p)
        if A.ndim==1:A=A[:,None]
        for i in range(A.shape[1]):
            old=cb.fcurves.find(p,index=i)
            if old:cb.fcurves.remove(old)
            fc=cb.fcurves.new(p,index=i);n=len(A);fc.keyframe_points.add(n);co=np.empty(n*2,np.float32);co[::2]=np.arange(n)+f0;co[1::2]=A[:,i];fc.keyframe_points.foreach_set('co',co)
            fc.keyframe_points.foreach_set('interpolation',np.ones(n,np.int32));fc.update()
def _fc(o):
    ad=o.animation_data;out={}
    if ad and ad.action:
        for l in ad.action.layers:
            for s in l.strips:
                b=s.channelbag(ad.action_slot)
                if b:
                    for c in b.fcurves:out[c.data_path,c.array_index]=c
    return out
def _basis(o,f,F):
    g=lambda p,i,d:F[p,i].evaluate(f) if (p,i) in F else d
    l=V([g('location',i,o.location[i]) for i in range(3)]);s=V([g('scale',i,o.scale[i]) for i in range(3)])
    if o.rotation_mode=='QUATERNION':q=Quaternion([g('rotation_quaternion',i,o.rotation_quaternion[i]) for i in range(4)])
    else:q=Euler([g('rotation_euler',i,o.rotation_euler[i]) for i in range(3)],o.rotation_mode if len(o.rotation_mode)==3 else 'XYZ')
    return Matrix.LocRotScale(l,q,s)
def world(o,f):
    """render script"""
    M=Matrix.Identity(4)
    while o:M=(o.matrix_parent_inverse if o.parent else Matrix.Identity(4))@_basis(o,f,_fc(o))@M;o=o.parent
    return M
def felt(H,N,smooth=2.,limit=12.):
    """render script"""
    M=[world(H,f) for f in range(-1,N+3)];P=np.array([m.translation for m in M]);k=np.exp(-.5*(np.arange(-6,7)/smooth)**2);k/=k.sum()
    Q=np.stack([np.convolve(np.pad(P[:,i],6,mode='reflect',reflect_type='odd'),k,'valid') for i in range(3)],1);A=np.gradient(np.gradient(Q,axis=0),axis=0)*900
    out=np.clip(np.array([-(m.to_quaternion().inverted()@V(a)) for m,a in zip(M,A)]),-limit,limit)
    def g(f):
        u=max(0,min(len(out)-1.001,f+1));i=int(u);return out[i]*(1-u+i)+out[i+1]*(u-i)
    return g

class X:
    t=None
    def __init__(s,k):s.k=k
    def _(s,op,b=None,c=None):
        n=X.t.nodes.new('ShaderNodeMath');n.operation=op;n.hide=True
        for i,v in enumerate((s,b,c)):
            if v is None:continue
            if isinstance(v,X):X.t.links.new(v.k,n.inputs[i])
            else:n.inputs[i].default_value=v
        return X(n.outputs[0])
    def __add__(s,o):return s._('ADD',o)
    def __sub__(s,o):return s._('SUBTRACT',o)
    def __mul__(s,o):return s._('MULTIPLY',o)
    __radd__=__add__;__rmul__=__mul__
    def __rsub__(s,o):return s*-1+o
    def abs(s):return s._('ABSOLUTE')
    def sat(s):return s._('MAXIMUM',0)._('MINIMUM',1)
    def step(s,a,b):q=((s-a)*(1/(b-a))).sat();return q*q*(q*-2+3)
def _new(n,kind,**kw):
    k=n.nodes.new(kind)
    for a,b in kw.items():
        if a in k.inputs:k.inputs[a].default_value=b
        else:setattr(k,a,b)
    return k
def _mat(n):
    n='CX_'+n+'_LOOK';m=D.materials.get(n)
    if m:return m,None,None
    m=D.materials.new(n);t=m.node_tree;X.t=t;return m,t,next(q for q in t.nodes if q.type=='BSDF_PRINCIPLED')
def _set(t,b,**kw):
    for k,v in kw.items():
        k=k.replace('_',' ')
        if isinstance(v,X):t.links.new(v.k,b.inputs[k])
        elif hasattr(v,'node'):t.links.new(v,b.inputs[k])
        else:b.inputs[k].default_value=(*v,1) if hasattr(v,'__len__') and len(v)==3 and b.inputs[k].type=='RGBA' else v
def _coord(t,scale=(1,1,1),rand=True):
    tc=t.nodes.new('ShaderNodeTexCoord').outputs['Object'];oi=t.nodes.new('ShaderNodeObjectInfo').outputs['Random'];a=t.nodes.new('ShaderNodeVectorMath');a.operation='MULTIPLY_ADD';t.links.new(oi,a.inputs[0]);a.inputs[1].default_value=(3.7,1.9,5.3) if rand else (0,0,0);t.links.new(tc,a.inputs[2])
    m=t.nodes.new('ShaderNodeVectorMath');m.operation='MULTIPLY';t.links.new(a.outputs[0],m.inputs[0]);m.inputs[1].default_value=scale;s=t.nodes.new('ShaderNodeSeparateXYZ');t.links.new(tc,s.inputs[0]);return m.outputs[0],[X(s.outputs[i]) for i in range(3)],X(oi)
def _noise(t,v,sc,det=4,rough=.6,dist=0.):n=_new(t,'ShaderNodeTexNoise',Scale=sc,Detail=det,Roughness=rough,Distortion=dist);t.links.new(v,n.inputs['Vector']);return X(n.outputs[0])
def _mix(t,f,a,b):
    n=t.nodes.new('ShaderNodeMix');n.data_type='RGBA'
    for v,i in((f,0),(a,6),(b,7)):
        if isinstance(v,X):t.links.new(v.k,n.inputs[i])
        elif hasattr(v,'node'):t.links.new(v,n.inputs[i])
        else:n.inputs[i].default_value=(*v,1) if hasattr(v,'__len__') else v
    return n.outputs[2]
def _bump(t,h,dist,strength=.6):n=_new(t,'ShaderNodeBump',Strength=strength,Distance=dist);t.links.new(h.k,n.inputs['Height']);return n.outputs[0]
def _point(t):return X(t.nodes.new('ShaderNodeNewGeometry').outputs['Pointiness'])
def m_wood():
    m,t,b=_mat('木珠')
    if t:
        v,(x,y,z),r=_coord(t);v2,_,_=_coord(t,(1,1,.12));g=_noise(t,v2,2600,5,.65,.8);bl=_noise(t,v,340,3);po=_noise(t,v2,9000,2,.5)
        hole=z.abs().step(.0024,.0037);c=_mix(t,g.step(.36,.66),(.020,.0075,.0035),(.115,.042,.016));c=_mix(t,(r-.5).step(-.1,.5)*.45,c,(.055,.020,.010));c=_mix(t,(hole*.75+bl.step(.55,.8)*.25).sat(),c,(.010,.006,.004))
        _set(t,b,Base_Color=c,Roughness=(.30+bl.step(.4,.7)*.20+hole*.30),Specular_IOR_Level=.45,Coat_Weight=(1-hole)*.35,Coat_Roughness=bl.step(.3,.75)*.22+.10,Normal=_bump(t,g*.6+po*.4,.00006,.7))
    return m
def m_cord():
    m,t,b=_mat('蜡绳')
    if t:v,_,_=_coord(t);n=_noise(t,v,3000,3);_set(t,b,Base_Color=_mix(t,n.step(.3,.7),(.020,.012,.008),(.075,.048,.030)),Roughness=.72,Sheen_Weight=.25,Normal=_bump(t,n,.0001,.6))
    return m
def m_silver():
    m,t,b=_mat('旧银')
    if t:
        v,_,_=_coord(t);n=_noise(t,v,420,6,.65);f=_noise(t,v,2600,3);w=_point(t).step(.49,.545);ao=_new(t,'ShaderNodeAmbientOcclusion',Distance=.0016,samples=8);dk=(1-X(ao.outputs['AO'])).step(.10,.55)
        wear=(w*.8+n.step(.45,.62)*.45-dk*.9).sat();_set(t,b,Base_Color=_mix(t,wear,(.062,.053,.045),(.56,.53,.48)),Metallic=1.,Roughness=.58-wear*.30+f*.10,Normal=_bump(t,n*.6+f*.4,.00009,.5))
    return m
def m_steel(n='旧钢',col=(.42,.42,.43),axis=(1,1,.05)):
    m,t,b=_mat(n)
    if t:
        v,_,_=_coord(t,axis);v1,_,_=_coord(t);br=_noise(t,v,1900,3,.6);g=_noise(t,v1,55,6,.7,.6);w=_point(t).step(.5,.56);ao=_new(t,'ShaderNodeAmbientOcclusion',Distance=.006,samples=6);dk=(1-X(ao.outputs['AO'])).step(.08,.6)
        dirt=(g.step(.50,.72)*.7+dk*.9-w*.7).sat();_set(t,b,Base_Color=_mix(t,dirt,col,(.060,.048,.038)),Metallic=1-dirt*.6,Roughness=.24+br*.16+dirt*.40,Anisotropic=.4,Normal=_bump(t,br,.00005,.5))
    return m
def m_rubber():
    m,t,b=_mat('旧胶')
    if t:
        v,_,_=_coord(t);v2,_,_=_coord(t,(1,1,7));n=_noise(t,v,90,6,.7);s=_noise(t,v2,500,4,.7);w=_point(t).step(.5,.57)
        _set(t,b,Base_Color=_mix(t,(n.step(.45,.75)*.6+w*.5+s.step(.62,.72)*.5).sat(),(.011,.011,.011),(.095,.086,.075)),Roughness=.62+n*.25,Normal=_bump(t,n*.6+s*.4,.0004,.5))
    return m

def _mesh(n,bm,m,smooth=True):
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    for f in bm.faces:f.smooth=smooth
    me=D.meshes.new(n);bm.to_mesh(me);bm.free();me.materials.append(m);return me
def _lathe(bm,prof,seg=32,M=None):
    """render script"""
    R=[]
    for r,z in prof:R.append([bm.verts.new((0,0,z))] if r<1e-7 else [bm.verts.new((r*math.cos(2*pi*i/seg),r*math.sin(2*pi*i/seg),z)) for i in range(seg)])
    for a,b in zip(R,R[1:]):
        for i in range(seg):
            j=(i+1)%seg;u=[]
            for w in(a[i%len(a)],a[j%len(a)],b[j%len(b)],b[i%len(b)]):
                if w not in u:u.append(w)
            if len(u)>2:bm.faces.new(u)
    vs=[v for r in R for v in r]
    if M:bmesh.ops.transform(bm,matrix=M,verts=vs)
    return vs
def _tube(bm,P,r,seg=7,closed=False):
    P=[V(p) for p in P];n=len(P);R=[];u=None
    for i,p in enumerate(P):
        d=((P[(i+1)%n]-P[i-1]) if closed else P[min(n-1,i+1)]-P[max(0,i-1)]).normalized();u=(u-d*u.dot(d)) if u else d.orthogonal();u.normalize();w=d.cross(u);q=r(i/(n-1)) if callable(r) else r
        R.append([bm.verts.new(p+(u*math.cos(2*pi*k/seg)+w*math.sin(2*pi*k/seg))*q) for k in range(seg)])
    for i in range(n if closed else n-1):
        a,b=R[i],R[(i+1)%n]
        for k in range(seg):bm.faces.new((a[k],a[(k+1)%seg],b[(k+1)%seg],b[k]))
    if not closed:bm.faces.new(R[0][::-1]);bm.faces.new(R[-1])
def bead_mesh(d,l):
    n=f'CX_珠{d*1e4:.0f}';m=D.meshes.get(n)
    if m:return m
    bm=bmesh.new();r=d/2;h=l/2;p=[(.0006,-h*.62),(.0009,-h*.92)]
    for i in range(17):a=-pi/2+pi*(i+.5)/17;p.append((max(.0011,r*math.cos(a)**.86),h*math.sin(a)/math.sin(pi/2*16/17)))
    p+=[(.0009,h*.92),(.0006,h*.62)];_lathe(bm,p,28);return _mesh(n,bm,m_wood())
def cord_mesh(L,ra,rb):
    """render script"""
    n=f'CX_绳{L*1e5:.0f}_{ra*1e4:.0f}_{rb*1e4:.0f}';m=D.meshes.get(n)
    if m:return m
    bm=bmesh.new();k=max(8,int(L/.00045))
    for s in range(3):_tube(bm,[(.00034*math.cos(q*L*2300+s*2.094),.00034*math.sin(q*L*2300+s*2.094),(q-.5)*L) for q in[i/k for i in range(k+1)]],.00036,6)
    gap=L-ra-rb;zs=[-L/2+ra+.0009,L/2-rb-.0009] if gap>.0045 else [(ra-rb)/2]
    for z in zs:_tube(bm,[(.00033*(math.sin(q)+2*math.sin(2*q)),.00033*(math.cos(q)-2*math.cos(2*q)),z-.00062*math.sin(3*q)) for q in[2*pi*i/36 for i in range(36)]],.00043,6,True)
    return _mesh(n,bm,m_cord())
def _plate(bm,pts,h,bev,z0=0.,sink=0.,ins=0.):
    """render script"""
    n=len(pts);lay=[(0,-bev,bev),(0,0,0),(1,0,0),(1,-bev,bev)];P=[V(p) for p in pts]
    if sum(P[i].x*P[(i+1)%n].y-P[(i+1)%n].x*P[i].y for i in range(n))<0:P=P[::-1]
    nr=[]
    for i in range(n):d=(P[(i+1)%n]-P[i-1]).normalized();nr.append(V((d.y,-d.x)))
    ring=lambda off,z:[bm.verts.new((*(p+q*off),z)) for p,q in zip(P,nr)]
    R=[ring(-bev,z0),ring(-bev*.3,z0+bev*.3),ring(0,z0+bev),ring(0,z0+h-bev),ring(-bev*.3,z0+h-bev*.3),ring(-bev,z0+h)]
    if ins:R+=[ring(-ins,z0+h),ring(-ins*1.3,z0+h-sink)]
    for a,b in zip(R,R[1:]):
        for i in range(n):bm.faces.new((a[i],a[(i+1)%n],b[(i+1)%n],b[i]))
    bm.faces.new(R[0][::-1]);bm.faces.new(R[-1])
def cross_mesh():
    """render script"""
    m=D.meshes.get('CX_十字架')
    if m:return m
    bm=bmesh.new();w=.0021;q=[]
    for dx,dy,L in((0,1,.0128),(-1,0,.0128),(0,-1,.0282),(1,0,.0128)):
        a=V((dx,dy));s=V((dy,-dx));l=[(w,w),(L*.45,w*.92),(L-.0030,w*1.02)]
        for c0,cu,r,t0,t1 in((.0021,L-.0016,.0013,190,75),(0,L+.0004,.0016,60,-60),(-.0021,L-.0016,.0013,-75,-190)):l+=[(cu+r*math.cos(math.radians(t0+(t1-t0)*i/6)),c0+r*math.sin(math.radians(t0+(t1-t0)*i/6))) for i in range(7)]
        l+=[(L-.0030,-w*1.02),(L*.45,-w*.92)]
        for u,v in l:
            p=a*u+s*v
            if not q or (p-q[-1]).length>1e-5:q.append(p)
    _plate(bm,q,.0021,.0003,-.00105,.0003,.0006)
    _lathe(bm,[(.0034,.0006),(.0034,.0011),(.0029,.0014),(.0022,.0012),(.0014,.0012),(.0010,.0017),(0,.0019)],28)
    for i in range(12):a=2*pi*i/12+.26;_tube(bm,[(.0032*math.cos(a),.0032*math.sin(a),.0009),(.0058*math.cos(a),.0058*math.sin(a),.0004)],lambda u:.00026*(1-.7*u),5)
    bmesh.ops.transform(bm,matrix=Matrix.Translation((0,0,-.0173))@Matrix(((0,0,1,0),(1,0,0,0),(0,1,0,0),(0,0,0,1))),verts=bm.verts)
    _tube(bm,[(.0017*math.sin(a),0,-.0006+.0017*math.cos(a)) for a in[2*pi*i/24 for i in range(24)]],.00042,8,True);return _mesh('CX_十字架',bm,m_silver())
def medal_mesh():
    """render script"""
    m=D.meshes.get('CX_圣牌')
    if m:return m
    bm=bmesh.new();c=-.0072;S=Matrix.Translation((0,0,c))@Matrix.Diagonal((1,.0058,.0072,1))@Matrix.Rotation(pi/2,4,'Y')
    for sg in(1,-1):_lathe(bm,[(1.0,0),(1.0,sg*.0008),(.95,sg*.00115),(.86,sg*.00115),(.82,sg*.0007),(.5,sg*.00085),(0,sg*.00095)],48,S)
    for i in range(36):a=2*pi*i/36;bmesh.ops.create_icosphere(bm,subdivisions=1,radius=.0003,matrix=Matrix.Translation((.0010,.00525*math.cos(a),c+.0066*math.sin(a))))
    _tube(bm,[(.0009,0,c+.0040),(.0011,0,c),(.0009,0,c-.0042)],.0006,8);_tube(bm,[(.0009,-.0026,c+.0014),(.0011,0,c+.0014),(.0009,.0026,c+.0014)],.0006,8)
    for y,z in((-.0048,-.0014),(.0048,-.0014),(0,-.0152)):_tube(bm,[(0,y+.0012*math.cos(a),z+.0012*math.sin(a)) for a in[2*pi*i/18 for i in range(18)]],.00036,7,True)
    return _mesh('CX_圣牌',bm,m_silver())

def rosary(H,N,pull,kick=(),at=(-.56,-.022,1.5535),slope=.20,glass=(-.817,1.137,.331),seed=5,sub=26):
    """render script"""
    p=_pull(pull,kick);HM,OF=.0080,.0098;kind=(([0]*10+[1])*5)[:-1];nl=len(kind);rad=lambda k:(OF if k else HM)/2
    step=lambda a,b:.0106 if not(a or b) else .0186

    rx,rz=.0131,.0158;T=np.linspace(0,5*pi,1600);yy=(T/(2*pi)-1.25)*.0100;hx=np.stack([-rx*np.cos(T),yy,rz*np.sin(T)+yy*slope],1)+np.array(at);sl=np.r_[0,np.cumsum(np.linalg.norm(np.diff(hx,axis=0),axis=1))]
    s=[.0125]
    for a,b in zip(kind,kind[1:]):s.append(s[-1]+step(a,b))
    s0=(s[-1]+.0125-sl[-1])/2;s1=s0+sl[-1];P=[];W=[];rr=[];E=[];kn=[]
    def add(x,w,r,k=None):P.append(np.array(x,float));W.append(w);rr.append(r);kn.append(k);return len(P)-1
    low=np.array(at)+(0,0,-.205);L0,L1=hx[0],hx[-1]
    def hang(q):
        if s0<=q<=s1:return np.array([np.interp(q-s0,sl,hx[:,i]) for i in range(3)])
        a,u=(L0,(s0-q)/s0) if q<s0 else (L1,(q-s1)/s0);return a+(low-a)*u
    idx=[add(hang(q),0 if s0<=q<=s1 else 1/(1.9 if k else 1.),rad(k),k) for q,k in zip(s,kind)];e1,e2=add(L0,0,.001),add(L1,0,.001);links=[]
    for a in range(nl-1):
        b=a+1;L=step(kind[a],kind[b]);i,j=idx[a],idx[b];links.append((i,j,L));wa,wb=W[i],W[j]
        if wa and wb:E.append((i,j,L*.90,L))
        elif wa or wb:E.append((j,e2,0,s[b]-s1) if wb else (i,e1,0,s0-s[a]))
    m1,m2,m3=add(low+(0,-.0048,-.002),1/3.,.004),add(low+(0,.0048,-.002),1/3.,.004),add(low+(0,0,-.0158),1/3.,.004)
    E+=[(m1,m2,.0096,.0096),(m1,m3,.01461,.01461),(m2,m3,.01461,.01461),(m1,idx[0],.0112,.0125),(m2,idx[-1],.0112,.0125)];links+=[(m1,idx[0],.0125),(m2,idx[-1],.0125)]
    prev=m3;pk=None;z=low+(0,0,-.0158)
    for k in(1,0,0,0,1):L=.0125 if pk is None else step(pk,k);z=z-(0,0,L);i=add(z,1/(1.9 if k else 1.),rad(k),k);links.append((prev,i,L));E.append((prev,i,L*.9,L));prev,pk=i,k
    z=z-(0,0,.0110);c0=add(z,1/3.,.002);links.append((prev,c0,.0110));E.append((prev,c0,.0100,.0110));c1,c2,c3=add(z-(0,0,.0455),1/4.,.002),add(z+(0,-.013,-.0173),1/2.5,.002),add(z+(0,.013,-.0173),1/2.5,.002);cr=(c0,c1,c2,c3)
    for a in range(4):
        for b in range(a+1,4):d=float(np.linalg.norm(P[cr[a]]-P[cr[b]]));E.append((cr[a],cr[b],d,d))
    x=np.array(P);w=np.array(W);r=np.array(rr);n=len(x);v=np.zeros_like(x);dyn=w>0;grp=[];rest=list(E)
    while rest:
        used,g,nx=set(),[],[]
        for e in rest:
            if e[0] in used or e[1] in used:nx.append(e)
            else:g.append(e);used|={e[0],e[1]}
        a=np.array([e[0] for e in g]);b=np.array([e[1] for e in g]);grp.append((a,b,np.array([e[2] for e in g]),np.array([e[3] for e in g]),(w[a]/(w[a]+w[b]))[:,None],(w[b]/(w[a]+w[b]))[:,None]));rest=nx
    ne=np.zeros((n,n),bool);nb={}
    for a,b,*_ in links+E:ne[a,b]=ne[b,a]=1
    for a,b,*_ in links:nb.setdefault(a,[]).append(b);nb.setdefault(b,[]).append(a)
    I,J=np.nonzero(np.triu(~ne,1)&(dyn[:,None]|dyn[None]));rs=r[I]+r[J];wi,wj=w[I],w[J];ws=wi+wj;has=np.array([i for i in range(n) if dyn[i] and len(nb.get(i,[]))==2]);nA=np.array([nb[i][0] for i in has]);nB=np.array([nb[i][1] for i in has])
    dt=1/30/sub;out=np.empty((N+2,n,3));hits=[];last=-99;gn=None
    if glass:gn=np.array([1,0,-glass[2]]);gn/=np.linalg.norm(gn);g0=np.array([glass[0],0,glass[1]])
    ax=np.array([0,1,slope]);ax/=np.linalg.norm(ax);bar=np.array(at)
    for f in range(-30,N+2):
        if f>=0:out[f]=x
        for h in range(sub):
            u=f+h/sub;a=p(max(0,u))+(0,0,-G)+np.array((_nz(u*.41,seed),_nz(u*.37,seed+3),_nz(u*.8,seed+6)))*1.6
            v[has]+=(v[nA]*.5+v[nB]*.5-v[has])*.05;v+=a*dt*dyn[:,None];v*=1-.75*dt;x0=x.copy();x+=v*dt*dyn[:,None]
            for it in range(3):
                for a_,b_,lo,hi,wa,wb in grp:
                    d=x[b_]-x[a_];l=np.sqrt((d*d).sum(1))+1e-12;c=np.where(l>hi,l-hi,np.where(l<lo,l-lo,0.))/l;d*=c[:,None];x[a_]+=d*wa;x[b_]-=d*wb
            d=x[J]-x[I];l2=(d*d).sum(1)
            for q in np.nonzero(l2<rs*rs)[0]:
                l=math.sqrt(l2[q])+1e-9;c=d[q]*((rs[q]-l)/l/ws[q]);x[I[q]]-=c*wi[q];x[J[q]]+=c*wj[q]
            q=x-bar;q=q-np.outer(q@ax,ax);l=np.sqrt((q*q).sum(1));k=np.nonzero(dyn&(l<.0095+r)&(np.abs(x[:,1]-bar[1])<.08))[0]
            if len(k):x[k]+=q[k]/l[k,None]*(.0095+r[k]-l[k])[:,None]
            v=(x-x0)/dt
            if gn is not None:
                g=(x-g0)@gn-r;k=np.nonzero(g<0)[0]
                if len(k):
                    x[k]-=np.outer(g[k],gn);vn=v[k]@gn
                    if f>=0 and vn.min()<-.12 and f-last>2:hits.append((round(u,2),round(float(-vn.min()),2)));last=f
                    v[k]-=np.outer(np.where(vn<0,1.35,0)*vn,gn);v[k]*=.94
    def quat(a,b,c=None):
        """render script"""
        Q=np.empty((N+2,4));q0=None
        for f in range(N+2):
            z=V(b[f]-a[f]).normalized()
            if c is not None:y=V(c[f]);y=(y-z*y.dot(z)).normalized();q=Matrix((y.cross(z),y,z)).transposed().to_quaternion()
            elif q0 is None:q=z.to_track_quat('Z','X')
            else:q=(q0@V((0,0,1))).rotation_difference(z)@q0
            if q0 and q.dot(q0)<0:q.negate()
            q0=q.copy();Q[f]=q
        return Q
    root=_add('念珠',None,H);objs=[]
    def put(name,me,loc,q,still=False):
        o=_add(name,me,root);o.rotation_mode='QUATERNION';o.location=loc[0];o.rotation_quaternion=q[0]
        if not still:_bake(o,0,loc=loc,quat=q)
        objs.append(o);return o
    for i in range(n):
        if kn[i] is None:continue
        a=nb[i];put('念珠_珠',bead_mesh(OF,.0092) if kn[i] else bead_mesh(HM,.0076),out[:,i],quat(out[:,a[0]],out[:,a[1]]),not dyn[i] and not any(dyn[j] for j in a)).scale=(random.Random(i).uniform(.96,1.03),)*3
    for a,b,L in links:
        A,B=out[:,a],out[:,b];ra,rb=[r[i] if kn[i] is not None else .001 for i in(a,b)]
        if a<nl and b<nl and dyn[a]!=dyn[b]:
            M=out[:,e1 if dyn[a] else e2]
            for q0,q1 in((A,M),(M,B)):
                l=float(np.linalg.norm(q1-q0,axis=1).max())
                if l>.0015:put('念珠_绳',cord_mesh(round(l+.0004,4),.001,.001),(q0+q1)/2,quat(q0,q1))
        else:put('念珠_绳',cord_mesh(L,ra,rb),(A+B)/2,quat(A,B),not dyn[a] and not dyn[b])
    top=(out[:,m1]+out[:,m2])/2;put('念珠_圣牌',medal_mesh(),top+(top-out[:,m3])*(.0014/.0138),quat(out[:,m3],top,out[:,m2]-out[:,m1]));put('念珠_十字架',cross_mesh(),out[:,c0],quat(out[:,c1],out[:,c0],out[:,c3]-out[:,c2]))
    print(f'# 念珠：{sum(k is not None for k in kn)} 颗，垂 {at[2]-out[0,c1,2]:.3f} 米，最大摆开 {np.abs(out[:,c1,0]-at[0]).max():.3f} 米，打在玻璃上 {len(hits)} 下 {hits[:12]}')
    return Bag(root=root,objects=objs,path=out,cross=cr,links=links,hits=hits)

def pin_mesh():
    """render script"""
    if D.meshes.get('CX_销座'):return D.meshes['CX_销座'],D.meshes['CX_销杆'],D.meshes['CX_销套']
    st=m_steel();bm=bmesh.new();a,b,c=.037,.043,.007;_plate(bm,[(x*(a-c)+c*math.cos(t),y*(b-c)+c*math.sin(t)) for x,y,t0 in((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)) for t in[math.radians(t0+q*15) for q in range(7)]],.006,.0012)
    for x in(-1,1):
        for y in(-1,1):_lathe(bm,[(.0062,.0058),(.0062,.0094),(.0057,.0100),(.0034,.0100),(.0032,.0070),(0,.0068)],24,Matrix.Translation((x*.0265,y*.0325,0)))
    _lathe(bm,[(.0215,.0055),(.0205,.0075),(.0185,.0095),(.0172,.0190),(.0165,.0205),(.0130,.0210),(.0126,.0180)],40);S=_mesh('CX_销座',bm,st)
    bm=bmesh.new();r=.0118;pt=.0030;Z0,Z1=.016,.098;seg=36;tn=8;R=[]
    for i in range(int((Z1-Z0)/pt*tn)+1):
        z=Z0+i*pt/tn;q=[]
        for k in range(seg):d=r-.0013*min(1,max(0,(abs((i/tn-k/seg)%1.-.5)-.16)/.18))*min(1,(Z1-z)/.004);q.append(bm.verts.new((d*math.cos(2*pi*k/seg),d*math.sin(2*pi*k/seg),z)))
        R.append(q)
    for p,q in zip(R,R[1:]):
        for k in range(seg):bm.faces.new((p[k],p[(k+1)%seg],q[(k+1)%seg],q[k]))
    _lathe(bm,[(r,Z1),(.0125,.0995),(.0125,.187),(.0118,.1885),(.0095,.1895),(0,.190)],40);hexr=lambda t:.0162/math.cos(math.radians((t+30)%60-30))
    _plate(bm,[(hexr(t)*math.cos(math.radians(t)),hexr(t)*math.sin(math.radians(t))) for t in range(0,360,10)],.0115,.0011,.0285);_lathe(bm,[(.0118,.0262),(.0185,.0262),(.0185,.0284),(.0118,.0284)],36);P=_mesh('CX_销杆',bm,st)
    bm=bmesh.new();q=[(.0126,.118),(.0148,.1172),(.0156,.1185)]
    for i in range(9):z=.1215+i*.0056;q+=[(.0156,z),(.0150,z+.0008),(.0150,z+.0018),(.0156,z+.0026)]
    _lathe(bm,q+[(.0156,.1745),(.0148,.1760),(.0126,.1752)],44);return S,P,_mesh('CX_销套',bm,m_rubber())
def slide(C,H,N,pull,kick=(),y=2.05,z=.751,pins=(1.30,2.80),px=.4745,deck=.692,half=.347,ends=(.945,3.15),mu=.36,start=-.10,stiff=1.1e6,mass=290.,hide=True):
    """render script"""
    p=_pull(pull,kick);L=2.09;ky=mass/12*(L*L+.69**2);sub=80;dt=1/30/sub;xs=start;vx=a=va=ys=vy=th=vt=0.;side=1;h=.146
    fr=[-.95+i*.27 for i in range(8)];setp={(s,j):0. for s in(-1,1) for j in(0,1)};bend={k:np.zeros(N+2) for k in setp};on=dict.fromkeys(setp,False);T=np.zeros((N+2,4));hits=[];gap=px-.0156-half;ye=L/2+.017
    for f in range(N+2):
        T[f]=(xs,ys,a,th*side);pk=dict.fromkeys(setp,0.)
        for i in range(sub):
            g=p(f+i/sub);n=max(2.,G-g[2]);Fx=mass*g[0];Fy=mass*g[1];M=0.;lim=mu*mass*n/8;imp=0
            for q in fr:t=-lim*max(-1,min(1,(vx-va*q)/.004));Fx+=t;M-=t*q
            Fy-=.035*mass*n*max(-1,min(1,vy/.004))
            for s,j in setp:
                q=pins[j]-y-ys;d=s*(xs-a*q)-gap-setp[s,j]*h;v=s*(vx-va*q)
                if d>0:
                    if not on[s,j]:
                        on[s,j]=True
                        if v>.05:hits.append((round(f+i/sub,2),'左' if s>0 else '右','前' if j==0 else '后',round(v,2)));imp=max(imp,v)
                        if v>.12:side=s
                    k=max(0,stiff*d+5200*v);Fx-=s*k;M+=s*k*q;pk[s,j]=max(pk[s,j],d-.0018)
                    if d>.0085:setp[s,j]+=(d-.0085)*.030/h
                elif d<-.004:on[s,j]=False
            for e,s in((ends[0]+.050,-1),(ends[1]-.050,1)):
                d=s*(y+ys)+ye-s*e
                if d>0:Fy-=s*max(0,8e5*d+5000*s*vy)
            vx+=Fx/mass*dt;va+=M/ky*dt;vy+=Fy/mass*dt;xs+=vx*dt;a+=va*dt;ys+=vy*dt
            if imp>.12:vt=max(vt,imp*.62)
            if th>0 or vt>0:
                vt-=n*1.15*dt;th+=vt*dt
                if th<=0:th=0.;vt=-vt*.28 if vt<-.10 else 0.
        for k in setp:bend[k][f]=setp[k]+max(0,pk[k])/h
    Lc=np.empty((N+2,3));Rt=np.empty((N+2,3))
    for f in range(N+2):
        xs,ys,a,t=T[f];pv=V(((1 if t>0 else -1)*.345,0,0)) if t else V();R=Euler((.0006*_nz(f*.33,16),t,a+.0004*_nz(f*.7,17)));Lc[f]=V((xs,y+ys,z+.0004*abs(_nz(f*.9,14))))+pv-R.to_matrix()@pv;Rt[f]=R
    C.parent=H;C.matrix_parent_inverse=Matrix.Identity(4);C.rotation_mode='XYZ';_bake(C,0,loc=Lc,rot=Rt);S,P,U=pin_mesh();O=[]
    for (s,j),B in bend.items():
        b=_add('铁销x_座',S,H,(s*px,pins[j],deck));t=_add('铁销x_弯',None,b);t.rotation_mode='XYZ';rod=_add('铁销x_杆',P,t);sl=_add('铁销x_套',U,t);rod.rotation_euler.z=s*j*1.9+j;sl.rotation_euler.z=j+s
        g=np.array([.0035*_nz(f*.8,30+s*2+j) for f in range(N+2)]);_bake(t,0,rot=np.stack([g*.6,s*B+g*(B<.004),0*g],1));O.append(Bag(side=s,row=j,base=b,bend=t,angle=B))
    if hide:
        for o in D.objects:
            if o.name.startswith('PIN'):o.hide_render=True
    bang=[]
    for q in sorted(hits):
        if q[3]>.25 and (not bang or q[0]-bang[-1]>6):bang.append(int(q[0]))
    print('# 棺材撞销子',[q for q in hits if q[3]>.1],'重的',bang,'留下的弯(度)',{('左' if k[0]>0 else '右')+'前后'[k[1]]:round(math.degrees(v),2) for k,v in setp.items()},'弯得最多(度)',round(math.degrees(max(B.max() for B in bend.values())),2),'抬起最多(度)',round(math.degrees(np.abs(T[:,3]).max()),2),'横向最远',round(float(np.abs(T[:,0]).max()),4))
    return Bag(hits=sorted(hits),bang=bang,pins=O,path=T,pose=lambda f:Matrix.LocRotScale(V(Lc[max(0,min(N+1,int(f)))]),Euler(Rt[max(0,min(N+1,int(f)))]),None))

def _osc(N,drive,hz,damp,lo=-9,hi=9,sub=12,bounce=.25):
    a=v=0.;out=np.empty(N+2);w=2*pi*hz;dt=1/30/sub
    for f in range(-20,N+2):
        if f>=0:out[f]=a
        for i in range(sub):
            v+=(drive(max(0,f+i/sub))-w*w*a-2*damp*w*v)*dt;a+=v*dt
            if a<lo:a=lo;v=abs(v)*bounce
            elif a>hi:a=hi;v=-abs(v)*bounce
    return out
def curtains(N,pull,wind=(),names=('侧帘_左','侧帘_右','帘_束起_左','帘_束起_右'),amount=1.,sheen=True):
    """render script"""
    p=_pull(pull);w=lambda f:max([k*min(1,(f-t)/6)*(.65+.35*math.exp(-(f-t)/60)) for t,k in wind if f>=t] or [0]);out=[]
    for ci,n in enumerate(names):
        o=D.objects.get(n)
        if not o:print('# 没有',n);continue
        me=o.data
        if me.users>1:me=o.data=me.copy()
        nv=len(me.vertices);co=np.empty(nv*3,np.float32);me.vertices.foreach_get('co',co);co=co.reshape(-1,3);z1,z0=co[:,2].max(),co[:,2].min();u=(z1-co[:,2])/(z1-z0);tied='束起' in n;s=1 if n.endswith('左') else -1
        if tied:knot=(z1-1.03)/(z1-z0);A=np.where(u<knot,np.sin(np.clip(u/knot,0,1)*pi)*.25,(np.clip(u-knot,0,1)/(1-knot))**1.3)
        else:A=np.clip(np.sin(np.clip(u,0,1)*pi),0,1)**.8*(.35+.65*u)
        al=co[:,0] if tied else co[:,1];ph=np.array([noise.noise(V((q*9.,ci*3.3,1.7))) for q in al])*2.2;mod=.72+.28*np.cos(ph)
        def key(nm,dx,dy,dz=0):
            if not me.shape_keys:o.shape_key_add(name='Basis',from_mix=False)
            kb=o.shape_key_add(name=nm,from_mix=False);c=co.copy();c[:,0]+=dx;c[:,1]+=dy;c[:,2]+=dz;kb.data.foreach_set('co',c.ravel());kb.slider_min=-10;kb.slider_max=10;kb.value=0;return kb
        ks=[key('横摆',.01*A*mod,0),key('纵摆',0,.01*A*mod)]
        for q,(wl,am) in enumerate(((1.6,.0045),(1.6,.0045),(3.7,.0020),(3.7,.0020))):
            d=am*A*np.sin(wl*u*2*pi+al*(26 if tied else 11)+ph*1.6+(pi/2 if q%2 else 0));ks.append(key(f'波{q}',d*(.35 if tied else 1),d*(1 if tied else .35)))
        lim=2.5 if tied else 1.0
        lx=_osc(N,lambda f:p(f)[0]*(26 if tied else 20)*amount+60*w(f)*_nz(f*.16,ci+40),1.25 if tied else 1.7,.16,*((-9,lim) if s>0 else (-lim,9)))
        ly=_osc(N,lambda f:(p(f)[1]*20+18*_nz(f*.2,ci+50))*amount-120*w(f)*(1+.8*_nz(f*.13,ci+60)),1.1 if tied else 1.9,.18,-7,7)
        e=np.abs(np.gradient(lx))+np.abs(np.gradient(ly));g=np.convolve(e,np.exp(-np.arange(40)/11.),'full')[:N+2];g=(np.clip(g*.22,0,1.6)+.16+np.array([1.3*w(f) for f in range(N+2)]))*amount;P1=np.cumsum(.32+.10*g);P2=np.cumsum(.75+.2*g)
        for kb,a in zip(ks,(lx,ly,g*np.cos(P1),g*np.sin(P1),g*.8*np.cos(P2),g*.8*np.sin(P2))):_bake(me.shape_keys,0,**{f'key_blocks["{kb.name}"].value':a})
        out.append(Bag(obj=o,x=lx,y=ly,ripple=g))
    m=D.materials.get('N_黑绒')
    if sheen and m and not m.get('cx'):
        m['cx']=1;t=m.node_tree;X.t=t;b=next(q for q in t.nodes if q.type=='BSDF_PRINCIPLED');v,_,_=_coord(t,(1,1,.35),False);crush=_noise(t,v,16,5,.6,1.2).step(.38,.66)
        _set(t,b,Sheen_Weight=.35+crush*.55,Sheen_Roughness=.34,Sheen_Tint=(.62,.58,.60),Specular_IOR_Level=.15)
    print('# 帘子',[(q.obj.name,f'横 {q.x.min():.1f}..{q.x.max():.1f} 纵 {q.y.min():.1f}..{q.y.max():.1f} 厘米') for q in out]);return out

def dust(H,N,pull,cam=None,wind=(),n=520,box=((-.60,-.55,.72),(.60,3.3,1.72)),size=(.00013,.00042),bright=1.,seed=9):
    """render script"""
    m,t,_=_mat('浮尘')
    if t:
        t.nodes.clear();a=t.nodes.new('ShaderNodeAddShader');c=(3.2*bright,3.0*bright,2.7*bright,1)
        for i,k in enumerate(('ShaderNodeBsdfDiffuse','ShaderNodeBsdfTranslucent')):s=t.nodes.new(k);s.inputs['Color'].default_value=c;t.links.new(s.outputs[0],a.inputs[i])
        t.links.new(a.outputs[0],t.nodes.new('ShaderNodeOutputMaterial').inputs['Surface'])
    R=random.Random(seed);p=_pull(pull);w=lambda f:max([k*math.exp(-(f-t)/45)*min(1,(f-t)/4) for t,k in wind if f>=t] or [0]);per=8;K=n//per;lo,hi=np.array(box[0]),np.array(box[1]);sp=hi-lo;out=[]
    d=np.zeros((N+2,3));vel=np.zeros(3);pos=np.zeros(3)
    for f in range(N+2):vel+=(p(f)*.010-vel*3.2)/30;vel[1]+=w(f)*.09;pos+=vel/30;d[f]=pos
    P=[world(H,f).inverted()@world(cam,f).translation for f in range(N+2)] if cam else None
    for k in range(K):
        bm=bmesh.new()
        for i in range(per):
            c=V([R.uniform(-.16,.16) for _ in range(3)]);r=R.random()**2.2*(size[1]-size[0])+size[0]
            if R.random()<.1:
                q=[c]
                for _ in range(4):q.append(q[-1]+V([R.uniform(-1,1)*.0006 for _ in range(3)]))
                _tube(bm,q,.00005,4)
            else:
                for v in bmesh.ops.create_icosphere(bm,subdivisions=1,radius=r,matrix=Matrix.Translation(c))['verts']:v.co=c+(v.co-c)*R.uniform(.7,1.35)
        o=_add('浮尘',_mesh('CX_浮尘',bm,m,False),H);b=np.array([R.random() for _ in range(3)])*sp;e=[R.uniform(0,6.28) for _ in range(3)];vr=[R.uniform(-.28,.28) for _ in range(3)];q=R.uniform(0,90);vd=np.array((R.uniform(-.012,.012),R.uniform(-.008,.03),R.uniform(-.006,.003)));x=np.empty((N+2,3));s=np.ones(N+2)
        for f in range(N+2):
            t_=f/30;y=np.mod(b+vd*t_+d[f]*(.7+.6*(k%7)/6)+np.array((_nz(t_*.22,q),_nz(t_*.19,q+1),_nz(t_*.16,q+2)))*.07,sp);s[f]=min(1,max(.001,np.minimum(y,sp-y).min()/.05));x[f]=lo+y
            if P:s[f]*=min(1,max(.001,((P[f]-V(x[f])).length-.30)/.10))
        _bake(o,0,loc=x,rot=np.array([[e[i]+vr[i]*f/30 for i in range(3)] for f in range(N+2)]),scl=np.stack([s]*3,1));o.visible_shadow=False;o.visible_glossy=False;out.append(o)
    print('# 浮尘',K*per,'粒');return out

def _fogmap(w=1536,h=640,seed=3):
    """render script"""
    i=D.images.get('CX_雾')
    if i:return i
    rs=np.random.RandomState(seed);u,v=np.meshgrid(np.linspace(0,1,w),np.linspace(0,1,h));asp=1.53;hh=.70;X_,Y_=u*asp,v*hh
    def fbm(sx,sy,o=5):
        a=np.zeros((h,w));k=1.
        for q in range(o):
            nx,ny=int(sx*2**q),int(sy*2**q);g=rs.rand(ny+3,nx+3);x=u*nx;y=v*ny;xi,yi=x.astype(int),y.astype(int);fx,fy=x-xi,y-yi;fx,fy=fx*fx*(3-2*fx),fy*fy*(3-2*fy)
            a+=k*((g[yi,xi]*(1-fx)+g[yi,xi+1]*fx)*(1-fy)+(g[yi+1,xi]*(1-fx)+g[yi+1,xi+1]*fx)*fy);k*=.5
        return a/(2-2**(1-o))
    def st(x,a,b):q=np.clip((x-a)/(b-a),0,1);return q*q*(3-2*q)
    edge=np.minimum(np.minimum(X_,asp-X_)*1.2,np.minimum(Y_*1.6,(hh-Y_)*1.1));den=.40+.60*st(edge,.26,.0)+(fbm(5,3)-.5)*.75
    for c in(.36,1.13):den-=.62*np.exp(-(((X_-c)/.27)**2+((Y_-.03)/(.17+.05*fbm(9,2,3)))**2)**1.5)
    den=np.clip(den,0,1)*(.86+.14*rs.rand(h,w))*(.8+.4*fbm(160,70,3));wipe=np.zeros((h,w));rim=np.zeros((h,w));arc=((1.02,-.10,.44,64,118,.050),(1.06,-.13,.545,60,112,.047),(.99,-.05,.335,58,122,.045),(1.17,.02,.33,72,128,.040))
    for cx,cy,R,a0,a1,hw in arc:
        r=np.hypot(X_-cx,Y_-cy);a=np.degrees(np.arctan2(Y_-cy,X_-cx));d=(r-R)/hw+(fbm(4,4,3)-.5)*.35;n1=np.interp(d,np.linspace(-1.3,1.3,150),np.convolve(rs.rand(152),(.25,.5,.25),'valid'))
        en=st(a,a0-3+4*n1,a0+3+6*n1)*(1-st(a,a1-9-7*n1,a1+4-6*n1));body=st(1.05-abs(d),0,.16)*en;k=body*(.70+.30*st(n1,.25,.6))*(1-.40*(np.cos(d*pi*4)<-.86)*(n1>.4));wipe=np.maximum(wipe*(1-.35*body),k);rim=np.maximum(rim*(1-body),np.exp(-((abs(d)-1.06)/.07)**2)*en*st(fbm(60,30,2),.35,.6))
    dr=np.zeros((h,w))
    for q in range(26):
        cx,cy,R,*_=arc[(0,2,3)[rs.randint(3)]];R-=.05;a=math.radians(rs.uniform(66,114));x0,y0=cx+R*math.cos(a),cy+R*math.sin(a);l=rs.uniform(.03,.20);wv=lambda y:x0+.004*np.sin(y*90+q)+.003*np.sin(y*210+q*2);y=(y0-Y_)/l
        dr=np.maximum(dr,((y>0)&(y<1))*np.exp(-((X_-wv(Y_))/(.0011+.001*np.clip(y,0,1)**6))**2)*(.5+.5*rs.rand()));dr=np.maximum(dr,np.exp(-(((X_-wv(y0-l))/.0024)**2+((Y_-y0+l)/.0036)**2)**2))
    for q in range(2500):
        x0,y0=rs.uniform(0,asp),rs.uniform(0,hh);iy,ix=int(y0/hh*(h-1)),int(x0/asp*(w-1))
        if rs.rand()<.9*rim[iy,ix]+.30*wipe[iy,ix]+.03:r=.0009+.0016*rs.rand()**3;s=int(r*3*w/asp)+2;b=(slice(max(0,iy-s),iy+s),slice(max(0,ix-s),ix+s));dr[b]=np.maximum(dr[b],np.exp(-(((X_[b]-x0)**2+(Y_[b]-y0)**2)/r**2)**2))
    A=np.ones((h,w,4),np.float32);A[...,0]=np.clip(den+.35*rim,0,1);A[...,1]=np.clip(wipe,0,1);A[...,2]=np.clip(dr,0,1);i=D.images.new('CX_雾',w,h,is_data=True);i.pixels.foreach_set(A.ravel());i.update();i.pack();return i
def fog(H,N=1,amount=.9,regrow=.18,src=None,key='风挡玻璃'):
    """render script"""
    o=src or D.objects['BODY'];me=o.data;slot=[i for i,s in enumerate(me.materials) if s and key in s.name];F=[q for q in me.polygons if q.material_index in slot]
    if not F:print('# 找不到风挡');return None
    M=world(H,1).inverted()@world(o,1);nm=M.to_3x3().inverted().transposed();ids=sorted({i for q in F for i in q.vertices});mp={k:i for i,k in enumerate(ids)};co=[M@me.vertices[k].co for k in ids];acc=[V() for _ in ids]
    for q in F:
        n=(nm@q.normal).normalized();n=-n if n.z<0 else n
        for i in q.vertices:acc[mp[i]]+=n
    m2=D.meshes.new('CX_雾');m2.from_pydata([c-a.normalized()*.002 for c,a in zip(co,acc)],[],[[mp[i] for i in q.vertices] for q in F]);x0,x1=min(c.x for c in co),max(c.x for c in co);z0,z1=min(c.z for c in co),max(c.z for c in co);uv=m2.uv_layers.new(name='UVMap')
    for l in m2.loops:c=co[l.vertex_index];uv.data[l.index].uv=((c.x-x0)/(x1-x0),(c.z-z0)/(z1-z0))
    for q in m2.polygons:q.use_smooth=True
    m,t,b=_mat('雾气')
    if t:
        t.nodes.remove(b);im=t.nodes.new('ShaderNodeTexImage');im.image=_fogmap();im.extension='EXTEND';s=t.nodes.new('ShaderNodeSeparateColor');t.links.new(im.outputs[0],s.inputs[0]);d,wp,dr=[X(s.outputs[i]) for i in range(3)];va=[]
        for n,v in(('雾浓',amount),('回雾',regrow)):
            q=t.nodes.new('ShaderNodeValue');q.name=n;va.append(X(q.outputs[0]));ks=hasattr(v,'__len__')
            for f,k in(v if ks else [(1,v)]):
                q.outputs[0].default_value=k
                if ks:q.outputs[0].keyframe_insert('default_value',frame=f)
        k=(d*va[0]*(1-wp*(1-va[1]))*.62*(1-dr*.8)).sat();tr=t.nodes.new('ShaderNodeBsdfTransparent');tl=_new(t,'ShaderNodeBsdfTranslucent',Color=(.86,.90,.94,1));df=_new(t,'ShaderNodeBsdfDiffuse',Color=(.62,.66,.70,1));g=_new(t,'ShaderNodeBsdfGlossy',Roughness=.06);t.links.new(_bump(t,dr,.0012,.9),g.inputs['Normal'])
        def mx(f,a,b):
            q=t.nodes.new('ShaderNodeMixShader');t.links.new(a.outputs[0],q.inputs[1]);t.links.new(b.outputs[0],q.inputs[2])
            if isinstance(f,X):t.links.new(f.k,q.inputs[0])
            else:q.inputs[0].default_value=f
            return q
        t.links.new(mx(k,mx(dr*.16,tr,g),mx(.22,tl,df)).outputs[0],next(q for q in t.nodes if q.type=='OUTPUT_MATERIAL').inputs['Surface'])
    m2.materials.append(m);f=_add('风挡雾气',m2,H);f.visible_shadow=False;print('# 雾气',len(F),'面，宽',round(x1-x0,2),'高',round(z0,2),round(z1,2));return f

def _hero(file,col):
    """render script"""
    p=os.path.join(os.environ.get('CX_HERO') or os.path.join(HERE,'..','hero'),file+'.blend')
    if not os.path.exists(p):print('# 还没有',p,'，用现有模型');return None
    with D.libraries.load(p,link=False) as (a,b):
        if col not in a.collections:print('#',p,'里没有集合',col,'，只有',a.collections[:12]);return None
        b.collections=[col]
    c=b.collections[0];bpy.context.scene.collection.children.link(c);O=list(c.all_objects);bpy.context.view_layer.update();return Bag(col=c,objs=O,roots=[o for o in O if o.parent not in O])
def _bb(O,M=None):
    P=[(M or Matrix.Identity(4))@o.matrix_world@V(c) for o in O if o.type in('MESH','CURVE','FONT') and not o.hide_render for c in o.bound_box]
    return (V([min(p[i] for p in P) for i in range(3)]),V([max(p[i] for p in P) for i in range(3)])) if P else (V(),V())
def _hold(h,name,par,M):
    e=_add(name,None,par);W=[r.matrix_world.copy() for r in h.roots]
    for r,w in zip(h.roots,W):r.parent=e;r.matrix_parent_inverse=Matrix.Identity(4);r.matrix_basis=w
    e.matrix_basis=M;bpy.context.view_layer.update();h.holder=e;return e
def _hide(O):
    for o in O:
        o.hide_render=True;ad=o.animation_data
        if ad and ad.action:
            for l in ad.action.layers:
                for s in l.strips:
                    b=s.channelbag(ad.action_slot)
                    for c in[c for c in (b.fcurves if b else []) if c.data_path=='hide_render']:b.fcurves.remove(c)
def _find(O,*keys,no=()):
    """render script"""
    for k in keys:
        L=sorted([o for o in O if k.lower() in o.name.lower() and not any(q in o.name.lower() for q in no)],key=lambda o:len(o.name))
        if L:return L[0]
def _follow(new,old,H,N):
    """render script"""
    F=_fc(old)
    if not any(p.startswith('rotation') for p,i in F):return False
    fr=[_basis(old,f,F).to_quaternion() for f in range(N+2)];inv=H.matrix_world.inverted();qp=lambda o:(inv@o.parent.matrix_world).to_quaternion() if o.parent else Quaternion();A,B,b0=qp(old),qp(new),new.matrix_basis.to_quaternion();Q=[];l=None
    for q in fr:
        r=B.inverted()@(A@q@fr[0].inverted()@A.inverted())@B@b0
        if l and r.dot(l)<0:r.negate()
        l=r.copy();Q.append(r[:])
    new.rotation_mode='QUATERNION';_bake(new,0,quat=np.array(Q));return True
KEEP=('帘','顶棚','把手','圣卡','顶灯','雪水','雪渣','iPhone','镜位','遮阳板')
def swap_cabin(H=None,N=None,file='hearse_cabin',col='HERO_cabin',y=.735,keep=KEEP,follow=None):
    """render script"""
    import s15kit as K
    H=H or K.hearse();S=bpy.context.scene;N=N or S.frame_end;f0=S.frame_current;S.frame_set(0);C=D.objects.get('CASKET_ROOT.001');own=set(_col().objects)|(set(C.children_recursive) if C else set());old=[o for o in H.children_recursive if o.type in('MESH','CURVE','FONT') and o not in own and not o.name.startswith(('BODY','DOOR_','WHEEL','GOBO','PETAL','PIN','BEAD','CORD','CROSS','MEDAL')) and not o.name.startswith('前门玻璃')];h=_hero(file,col)
    if not h:S.frame_set(f0);return None
    nm=[o.name for o in h.objs];e=_hold(h,'HERO_cabin_根',H,Matrix.Translation((0,y,0))@Matrix.Rotation(pi,4,'Z'));inv=H.matrix_world.inverted();W=D.objects.get('方向盘_转');w=_find(h.objs,'方向盘_转','方向盘','steering','wheel',no=('缝','键','徽','轴','灯'));gap=None
    mid=lambda o:sum(_bb([o,*o.children_recursive],inv),V())/2
    if W and w:
        gap=mid(W)-mid(w)
        if abs(gap.y)<.6:e.location.y+=gap.y;bpy.context.view_layer.update()
    kp=[k for k in keep if not any(k in n for n in nm)];hd=[o for o in old if not any(k in o.name for k in kp)];_hide(hd)
    if any('风挡' in n for n in nm):
        g=D.materials.new('CX_空玻璃_LOOK');t=g.node_tree;t.nodes.clear();t.links.new(t.nodes.new('ShaderNodeBsdfTransparent').outputs[0],t.nodes.new('ShaderNodeOutputMaterial').inputs['Surface'])
        for s in D.objects['BODY'].material_slots:
            if s.material and '风挡玻璃' in s.material.name:s.material=g
    mv=[];P=[(w,W)]+[(_find(h.objs,k),D.objects.get(k)) for k in('指针_时速','指针_转速')]+[(D.objects.get(a),D.objects.get(b)) for a,b in (follow or {}).items()]
    for a,b in P:
        if a and b and _follow(a,b,H,N):mv.append(f'{b.name}→{a.name}')
    bpy.context.view_layer.update();lo,hi=_bb(h.objs,inv);S.frame_set(f0);print('# 换车内：',len(h.objs),'件，藏掉旧的',len(hd),'件，留着',kp,'，搬动作',mv,'，方向盘原来差',gap and [round(v,3) for v in gap],'范围',[round(v,2) for v in(*lo,*hi)]);h.hidden=hd;h.moved=mv;return h
def swap_casket(C=None,file='casket',col='HERO_casket',roses=True):
    """render script"""
    from mathutils.bvhtree import BVHTree
    C=C or D.objects['CASKET_ROOT.001'];S=bpy.context.scene;f0=S.frame_current;S.frame_set(0);old=[o for o in D.objects['CASKET_ROOT'].children_recursive if o.type in('MESH','CURVE')];h=_hero(file,col)
    if not h:S.frame_set(f0);return None
    ref=C.matrix_world.inverted();hd=_find(old,'LID_HEAD_SHELL');flip=sum(_bb([hd],ref),V()).y<0 if hd else False;lo0,hi0=_bb(old,ref);e=_hold(h,'HERO_casket_根',C,Matrix.Rotation(pi if flip else 0,4,'Z'));lo,hi=_bb(h.objs,ref);e.location=(lo0+hi0-lo-hi)/2;e.location.z=lo0.z-lo.z;bpy.context.view_layer.update();lo,hi=_bb(h.objs,ref);dz=0
    def top(O):
        d={}
        for o in O:
            if o.type!='MESH' or o.hide_render or not len(o.data.polygons):continue
            M=ref@o.matrix_world;T=BVHTree.FromPolygons([M@v.co for v in o.data.vertices],[q.vertices for q in o.data.polygons])
            for k in[(x,yy) for x in(-.10,0,.10) for yy in(-.3,-.1,.2,.4)]:
                q=T.ray_cast(V((*k,2)),V((0,0,-1)))[0]
                if q:d[k]=max(d.get(k,-9),q.z)
        return d
    if roses:
        A,B=top(old),top(h.objs);q=sorted(B[k]-A[k] for k in A if k in B);r=D.objects.get('ROSES_FULL_ROOT')
        if q and r:dz=q[len(q)//2];r.location.z+=dz
    _hide(old);print('# 换棺材：宽长高',[round(v,3) for v in hi-lo],'原来',[round(v,3) for v in hi0-lo0],'花毯挪',round(dz,4),'；棺材头在','-Y' if flip else '+Y');S.frame_set(f0);h.hidden=old;return h
def swap_phone(P=None,file='cupphone',col='HERO_cupphone',screen=None,long=None,face=None):
    """render script"""
    P=P or D.objects['iPhone'];S=bpy.context.scene;f0=S.frame_current;S.frame_set(0);old=[o for o in P.children_recursive if not o.hide_render];h=_hero(file,col)
    if not h:S.frame_set(f0);return None
    lo,hi=_bb(h.objs);d=hi-lo;ax=max(range(3),key=lambda i:d[i]);thin=min(range(3),key=lambda i:d[i]);L=V(long or [float(i==ax) for i in range(3)])
    if face:n=V(face)
    else:
        n=V([float(i==thin) for i in range(3)]);s=_find([o for o in h.objs if o.type=='MESH' and not o.hide_render],'屏','screen','display',no=('框','漏','光'))
        if s:
            k=(sum(_bb([s]),V())/2-(lo+hi)/2).dot(n)
            if k<0:n=-n
    n=(n-L*n.dot(L)).normalized();B=Matrix((L.cross(n),L,n)).to_4x4();a,b=_bb(h.objs,B)
    _hold(h,'HERO_phone_根',P,Matrix.Translation(V((-(a.x+b.x)/2,-a.y,-b.z+.0004)))@B);_hide(old)
    if screen:
        im=D.images.get(screen) or D.images.load(screen);k=0
        for m in{s.material for o in h.objs for s in o.material_slots if s.material and any(q in (s.material.name+o.name).lower() for q in('屏','screen','display'))}:
            for t in m.node_tree.nodes:
                if t.type=='TEX_IMAGE':t.image=im;k+=1
        print('# 屏幕换图',k,'处')
    a,b=_bb(h.objs,P.matrix_world.inverted());S.frame_set(f0);print('# 换手机：机身',[round(v,4) for v in b-a],'，应该约 0.072×0.150×0.008；底边',round(a.y,4));h.hidden=old;return h
