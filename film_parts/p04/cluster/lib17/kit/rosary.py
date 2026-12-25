"""render script"""
import bpy,math,json,os,hashlib,numpy as np
from mathutils import Vector,Matrix,Quaternion
from mathutils.bvhtree import BVHTree
D=bpy.data
BEAD=.0063;BIG=.0074;WIRE=.00026
EYE=.00098
LINK=.0036
FPS=30
def _pin(d): return d+2*(.00025+2*EYE-WIRE*.6)

def _grid(a,b,cu=False,cv=True):
    F=[]
    for i in range(a if cu else a-1):
        for j in range(b if cv else b-1): F.append((i*b+j,((i+1)%a)*b+j,((i+1)%a)*b+(j+1)%b,i*b+(j+1)%b))
    return F
def _tube(P,r,seg=10,closed=False):
    P=np.array(P,float);n=len(P);T=np.roll(P,-1,0)-np.roll(P,1,0) if closed else np.gradient(P,axis=0);T/=np.linalg.norm(T,axis=1,keepdims=True);r=np.broadcast_to(r,(n,))
    u=np.cross(T[0],[.31,.87,.39]);V=[]
    for i in range(n):
        u=u-T[i]*u.dot(T[i]);u/=np.linalg.norm(u);w=np.cross(T[i],u);a=np.linspace(0,2*np.pi,seg,endpoint=False);V.append(P[i]+r[i]*(np.cos(a)[:,None]*u+np.sin(a)[:,None]*w))
    F=_grid(n,seg,closed)
    if not closed: F+=[tuple(range(seg-1,-1,-1)),tuple((n-1)*seg+k for k in range(seg))]
    return np.concatenate(V),F
def _join(parts):
    V,F,M=[],[],[];n=0
    for v,f,m in parts: V.append(v);F+=[tuple(i+n for i in q) for q in f];M+=[m]*len(f);n+=len(v)
    return np.concatenate(V),F,M
def _me(name,parts,mats,attr=None,sharp=None):
    V,F,M=_join(parts);me=D.meshes.new(name);me.from_pydata(V.tolist(),[],F)
    for m in mats: me.materials.append(m)
    me.polygons.foreach_set('material_index',M);me.shade_smooth()
    if sharp: me.set_sharp_from_angle(angle=math.radians(sharp))
    if attr is not None: me.attributes.new('kit_cav','FLOAT','POINT').data.foreach_set('value',np.asarray(attr,'f'))
    return me

class _T:
    def __init__(s,name):
        s.m=D.materials.new(name);s.t=s.m.node_tree;s.t.nodes.clear();s.p=s.n('ShaderNodeBsdfPrincipled');o=s.n('ShaderNodeOutputMaterial');s.t.links.new(s.p.outputs[0],o.inputs[0])
    def n(s,k,**kw):
        n=s.t.nodes.new(k)
        for a,v in kw.items(): setattr(n,a,v)
        return n
    def put(s,i,v):
        if hasattr(v,'node'): s.t.links.new(v,i)
        elif isinstance(v,(tuple,list)) and len(v)==3 and i.type=='RGBA': i.default_value=(*v,1)
        else: i.default_value=v
    def math(s,op,a,b=0.,c=0.,clamp=False):
        n=s.n('ShaderNodeMath',operation=op,use_clamp=clamp)
        for i,v in enumerate((a,b,c)): s.put(n.inputs[i],v)
        return n.outputs[0]
    def noise(s,vec,scale,det=3,rough=.5,dist=0):
        n=s.n('ShaderNodeTexNoise');s.put(n.inputs['Vector'],vec);n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=det;n.inputs['Roughness'].default_value=rough;n.inputs['Distortion'].default_value=dist;return n.outputs[0]
    def rng(s,v,a,b,c=0.,d=1.,smooth=True):
        n=s.n('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP' if smooth else 'LINEAR')
        for i,q in enumerate((v,a,b,c,d)): s.put(n.inputs[i],q)
        return n.outputs[0]
    def mix(s,f,a,b):
        n=s.n('ShaderNodeMix',data_type='RGBA');s.put(n.inputs[0],f);s.put(n.inputs[6],a);s.put(n.inputs[7],b);return n.outputs[2]
    def mapping(s,vec,scale=(1,1,1),loc=(0,0,0)):
        n=s.n('ShaderNodeMapping');s.put(n.inputs[0],vec);s.put(n.inputs['Scale'],scale);s.put(n.inputs['Location'],loc);return n.outputs[0]
    def bump(s,h,dist,strength=1.,normal=None):
        n=s.n('ShaderNodeBump');s.put(n.inputs['Height'],h);n.inputs['Distance'].default_value=dist;n.inputs['Strength'].default_value=strength
        if normal: s.put(n.inputs['Normal'],normal)
        return n.outputs[0]
def _wood(name='KIT_rosary_wood',bead=True):
    m=D.materials.get(name)
    if m: return m
    s=_T(name);tc=s.n('ShaderNodeTexCoord').outputs['Object'];oi=s.n('ShaderNodeObjectInfo').outputs['Random'];sx=s.n('ShaderNodeSeparateXYZ');s.put(sx.inputs[0],tc);x,y,z=sx.outputs
    off=s.n('ShaderNodeCombineXYZ');s.put(off.inputs[0],s.math('MULTIPLY',oi,.37));s.put(off.inputs[1],s.math('MULTIPLY',oi,.71));s.put(off.inputs[2],s.math('MULTIPLY',oi,.13))
    va=s.n('ShaderNodeVectorMath',operation='ADD');s.put(va.inputs[0],tc);s.put(va.inputs[1],off.outputs[0]);v=va.outputs[0]
    grain=s.noise(s.mapping(v,(1,7,7)),420,5,.62,.35)
    pores=s.rng(s.noise(s.mapping(v,(1,11,11)),900,2,.5),.60,.70)
    rub=s.noise(v,260,3,.6)
    if bead:
        end=s.rng(s.math('ABSOLUTE',x),.0020,.0029);turn=s.noise(s.mapping(v,(1,.02,.02)),5200,2,.6)
    else: end=s.rng(s.noise(v,90,2),.55,.75);turn=s.noise(s.mapping(v,(.02,1,1)),2600,2,.6)
    worn=s.math('MULTIPLY',s.rng(rub,.50,.66),s.math('ADD',.25,s.math('MULTIPLY',oi,.6)))
    c=s.mix(s.rng(grain,.36,.66),(.0055,.0045,.0040),(.022,.0135,.009));c=s.mix(worn,c,(.050,.024,.012));c=s.mix(pores,c,(.003,.0025,.0025))
    grey=s.math('MULTIPLY',s.math('MULTIPLY',end,s.rng(s.noise(v,700,3),.42,.68)),.40);c=s.mix(grey,c,(.10,.088,.07))
    s.put(s.p.inputs['Base Color'],c)
    r=s.rng(s.noise(v,520,4,.65),.30,.72,.20,.40);r=s.math('ADD',r,s.math('MULTIPLY',end,.22));r=s.math('ADD',r,s.math('MULTIPLY',pores,.2));s.put(s.p.inputs['Roughness'],r)
    s.p.inputs['IOR'].default_value=1.52;s.p.inputs['Specular IOR Level'].default_value=.5
    n1=s.bump(turn,.000010,.8);n2=s.bump(s.math('SUBTRACT',grain,s.math('MULTIPLY',pores,.7)),.000022,.8,n1);nick=s.rng(s.noise(v,330,1),.70,.76,0,-1);n3=s.bump(nick,.00008,.7,n2);s.put(s.p.inputs['Normal'],n3);return s.m
def _silver(name='KIT_rosary_silver',cav=False):
    m=D.materials.get(name)
    if m: return m
    s=_T(name);g=s.n('ShaderNodeTexCoord').outputs['Object'];oi=s.n('ShaderNodeObjectInfo').outputs['Random'];mp=s.n('ShaderNodeVectorMath',operation='ADD');s.put(mp.inputs[0],g);cb=s.n('ShaderNodeCombineXYZ');s.put(cb.inputs[0],oi);s.put(mp.inputs[1],cb.outputs[0]);v=mp.outputs[0]
    ox=s.rng(s.noise(v,650,4,.65),.40,.70)
    if cav: a=s.n('ShaderNodeAttribute',attribute_name='kit_cav').outputs['Fac'];ox=s.math('ADD',s.math('MULTIPLY',ox,.35),s.rng(s.math('ADD',a,s.math('MULTIPLY',s.math('SUBTRACT',s.noise(v,1500,2),.5),.25)),.35,.95,0,.70),clamp=True)
    c=s.mix(ox,(.66,.62,.55),(.150,.130,.108));warm=s.rng(s.noise(v,210,2),.5,.7,0,.35);c=s.mix(warm,c,(.36,.26,.15));s.put(s.p.inputs['Base Color'],c);s.p.inputs['Metallic'].default_value=1
    s.put(s.p.inputs['Roughness'],s.math('ADD',s.rng(s.noise(v,900,4,.7),.3,.7,.20,.36),s.math('MULTIPLY',ox,.24)))
    scr=s.noise(s.mapping(v,(1,16,3)),900,3,.7);s.put(s.p.inputs['Normal'],s.bump(scr,.000012,.7,s.bump(s.noise(v,420,2),.00005,.5)));return s.m

def _eye(x0,sg,roll):
    """render script"""
    c=x0+sg*(.00025+EYE);a=np.linspace(-math.pi*.80,math.pi*.96,26);P=[(x0-sg*.0009,0,0),(x0-sg*.0002,0,0)]+[(c+sg*EYE*math.cos(q),EYE*math.sin(q),.00016*(q/math.pi)) for q in a]
    v,f=_tube(P,WIRE);cr,sr=math.cos(roll),math.sin(roll);v=v@np.array([[1,0,0],[0,cr,sr],[0,-sr,cr]]);return v,f
def _bead(k,d):
    rs=np.random.RandomState(70+k);seg=44;R=d/2;L=R*(.96+.02*k);b=.00062
    t=np.linspace(math.asin(b/R)+.05,math.pi-math.asin(b/R)-.05,25);prof=[(-L*.80,b*.9),(-L*.92,b*.95)]+[(-L*math.cos(q)*(1-.012*math.sin(q*3+k)),R*(math.sin(q)**(.94+.03*k))) for q in t]+[(L*.92,b*.95),(L*.80,b*.9)]
    prof.insert(2,(prof[2][0]-.00001,prof[2][1]-.00012));prof.insert(-2,(prof[-3][0]+.00001,prof[-3][1]-.00012))
    a=np.linspace(0,2*np.pi,seg,endpoint=False);ov=rs.uniform(-.012,.012);e=rs.uniform(-.00006,.00006,2);V=[]
    for x,r in prof: V.append(np.stack([np.full(seg,x),r*np.cos(a)*(1+ov)+e[0],r*np.sin(a)*(1-ov)+e[1]],1))
    v=np.concatenate(V);f=_grid(len(prof),seg);h=d/2;r=rs.uniform(-.5,.5)
    return [(v,[q[::-1] for q in f],0),(*_eye(h,1,r),1),(*_eye(-h,-1,r+rs.uniform(-.35,.35)),1)]
def _link(k):
    rs=np.random.RandomState(k+5);n=30;a=np.linspace(0,2*np.pi,n,endpoint=False)+.05;hx=LINK/2+WIRE*.6;hy=.00112
    P=np.stack([hx*np.sign(np.cos(a))*abs(np.cos(a))**.9,hy*np.sin(a),.00010*np.sin(a*.5+k)],1);P[0,2]+=.0002;v,f=_tube(P,WIRE,9)
    return [(v,f,0)]
def _medal():
    n,m=96,34;a=np.linspace(0,2*np.pi,n,endpoint=False);A,B=.0069,.0084;V=[];cav=[]
    def h(r,q):
        y,z=r*math.cos(q)*A,r*math.sin(q)*B;rim=math.exp(-((r-.93)/.045)**2);bead=.5+.5*math.cos(q*46);e=.00055*rim+.00016*bead*math.exp(-((r-.83)/.028)**2)
        ray=(.5+.5*math.cos(q*16))**2*min(1,max(0,(r-.30)/.12))*min(1,max(0,(.76-r)/.08));e+=.00026*ray
        c=max(math.exp(-(y/.00095)**2)*min(1,max(0,1.0-(abs(z+.0002)/.0042)**6)),math.exp(-((z-.0010)/.00095)**2)*min(1,max(0,1.0-(abs(y)/.0027)**6)))*(1 if r<.8 else 0);e+=.00062*c*(.82+.18*math.sin(z*900))
        e+=.00045*(1-r*r);return e,1-min(1,(e-.00045*(1-r*r))/.00055)
    rr=np.r_[np.linspace(.02,.975,m-3),1.0,1.0,.97]
    for side in(1,-1):
        for i,r in enumerate(rr):
            for q in a:
                if i<m-3: e,c=h(r,q);x=.00055+(e if side>0 else e*.35)
                else: x=(.00050,.0002,0)[i-m+3];c=.35
                V.append((side*x,r*A*math.cos(q),r*B*math.sin(q)));cav.append(c)
    f1=_grid(m,n);F=[q for q in f1]+[tuple(i+m*n for i in q[::-1]) for q in f1];F+=[tuple(range(n-1,-1,-1)),tuple(m*n+k for k in range(n))];V=np.array(V);parts=[(V,F,0)]
    HK=[(0,.0049,.0083),(0,-.0049,.0083),(0,0,-.0101)]
    for hx,hy,hz in HK:
        c=np.array([hx,hy,hz]);c0=c;d=c/np.linalg.norm(c);c=c-d*(EYE-WIRE*.4);q=np.linspace(0,2*np.pi,20,endpoint=False);w=np.cross(d,[1,0,0]);P=c+EYE*1.05*(np.cos(q)[:,None]*d+np.sin(q)[:,None]*w);v,f=_tube(P,WIRE*1.15,9,True);parts.append((v,f,0));cav+=[.45]*len(v)
    return parts,np.array(HK),cav
def _outline(o,L1=.0140,L2=.0280,W=.0125,w=.0030,n=5):
    """render script"""
    rc,ri=max(.0009-o,.00012),.0005+o;w=w-o;P=[]
    def arc(cy,cz,r,a0,a1):
        for q in np.linspace(a0,a1,n): P.append((cy+r*math.cos(q),cz+r*math.sin(q)))
    H=math.pi/2;T,B,S=L1-o,-(L2-o),W-o
    arc(w-rc,T-rc,rc,H,0);arc(w+ri,w+ri,ri,2*H,3*H);arc(S-rc,w-rc,rc,H,0);arc(S-rc,-w+rc,rc,0,-H);arc(w+ri,-w-ri,ri,H,2*H);arc(w-rc,B+rc,rc,0,-H);arc(-w+rc,B+rc,rc,-H,-2*H);arc(-w-ri,-w-ri,ri,0,H);arc(-S+rc,-w+rc,rc,-H,-2*H);arc(-S+rc,w-rc,rc,2*H,H);arc(-w-ri,w+ri,ri,3*H,4*H);arc(-w+rc,T-rc,rc,2*H,H)
    return np.array(P)
def _cross():
    lv=[(.0,.00035),(.00012,.0),(.0022,.0),(.0025,.00014),(.00258,.00036),(.0025,.00058),(.00215,.00068)];n=len(_outline(0));V=[];cav=[]
    for i,(x,o) in enumerate(lv): p=_outline(o);V.append(np.column_stack([np.full(n,x-.0012),p]));cav+=[(.5,.2,.15,0,0,.3,1.0)[i]]*n
    F=[q[::-1] for q in _grid(len(lv),n)];parts=[(np.concatenate(V),F,0)]

    def fill(x,o,crown,flip,mi,nx=1):
        p=_outline(o);c=[];T,B,S,w=.0140-o,-(.0280-o),.0125-o,.0030-o
        Y=np.unique(np.r_[np.linspace(-S,-w,9),np.linspace(-w,w,9),np.linspace(w,S,9)]);Z=np.unique(np.r_[np.linspace(B,-w,18),np.linspace(-w,w,9),np.linspace(w,T,9)]);id_={};vv=[];ff=[]
        def vid(i,j):
            if (i,j) not in id_:
                y,z=Y[i],Z[j];dy=1-(min(abs(y),w)/w)**4 if abs(z)>w-1e-9 else 1;dz=1-(min(abs(z),w)/w)**4 if abs(y)>w-1e-9 else 1;h=min(dy,dz) if (abs(z)>w-1e-9 or abs(y)>w-1e-9) else max(1-(abs(y)/w)**4*(1-0),1-(abs(z)/w)**4)
                h*=min(1,((T-z)/.0005)+.2,((z-B)/.0005)+.2) if abs(y)<=w+1e-9 else min(1,(S-abs(y))/.0005+.2);id_[i,j]=len(vv);vv.append((x+crown*max(0,h),y,z))
            return id_[i,j]
        for i in range(len(Y)-1):
            for j in range(len(Z)-1):
                y=(Y[i]+Y[i+1])/2;z=(Z[j]+Z[j+1])/2
                if abs(y)<w or abs(z)<w: q=(vid(i,j),vid(i+1,j),vid(i+1,j+1),vid(i,j+1));ff.append(q[::-1] if flip else q)
        return np.array(vv),ff,mi
    b=fill(-.0012,.00035,-.00006,True,0);parts.append(b);cav+=[.35]*len(b[0]);k=fill(.0009,.00060,.00028,False,1);parts.append(k);cav+=[0]*len(k[0])
    for y,z in((0,.0119),(0,-.0258),(.0104,0),(-.0104,0)):
        q=np.linspace(0,2*np.pi,12,endpoint=False);v=np.concatenate([np.column_stack([np.full(12,x),y+r*np.cos(q),z+r*np.sin(q)]) for x,r in((.0010,.00048),(.00125,.00046),(.00136,.0003),(.0014,.00008))]);f=_grid(4,12)+[tuple(36+i for i in range(12))];parts.append((v,f,0));cav+=[.2]*len(v)
    c=np.array([0,0,.0140+.0009]);q=np.linspace(0,2*np.pi,20,endpoint=False);v,f=_tube(c+np.column_stack([.0012*np.cos(q),0*q,.0012*np.sin(q)]),WIRE*1.2,9,True);parts.append((v,f,0));cav+=[.45]*len(v)
    return parts,np.array([[0,0,.0158],[0,-.0123,0],[0,.0123,0],[0,0,-.0277]]),cav

def _chain():
    """render script"""
    lk=('link',LINK,.0009,.00008);b=('bead',_pin(BEAD),BEAD/2,.00026);B=('big',_pin(BIG),BIG/2,.00038);loop=[lk,lk]
    for dec in range(5):
        for i in range(10): loop+=[b,lk]
        if dec<4: loop+=[lk,B,lk,lk]
    loop+=[lk];tail=[lk,lk,B,lk,lk,b,lk,b,lk,b,lk,lk,B,lk,lk];return loop,tail
def _polyline(P,L,mask_up,surf,closed_ends):
    """render script"""
    P=np.array(P,float);d=[]
    for i in range(len(P)-1):
        a,b,c,e=P[max(i-1,0)],P[i],P[i+1],P[min(i+2,len(P)-1)]
        for k in range(24): t=k/24;d.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-e)*t*t+(3*b-a-3*c+e)*t**3))
    d=np.array(d+[P[-1]]);T=np.gradient(d,axis=0);T/=np.linalg.norm(T,axis=1,keepdims=True)+1e-12;s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(d,axis=0),axis=1))];flat=np.clip((.75-abs(T[:,2]))/.35,0,1)
    fl=np.convolve(np.pad(flat,9,'edge'),np.ones(19)/19,'valid')**2;side=np.cross(T,[0,0,1]);side/=np.linalg.norm(side,axis=1,keepdims=True)+1e-12;w=np.sin(s*2*np.pi/.062+1.1*np.sin(s*37)+.6)*(.75+.45*np.sin(s*23+1))
    if not surf: fl=fl*0+1
    f=lambda a:d+side*(a*fl*w)[:,None];ln=lambda q:np.linalg.norm(np.diff(q,axis=0),axis=1).sum();lo,hi=0,.05
    if ln(d)>L: q=d; print('#rosary: course %.3f m is longer than the chain %.3f m, it will be pulled in'%(ln(d),L))
    else:
        for _ in range(40):
            mi=(lo+hi)/2
            if ln(f(mi))<L: lo=mi
            else: hi=mi
        q=f(lo)
    return q
def _resample(q,lens):
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))];t=np.r_[0,np.cumsum(lens)];t=t*s[-1]/t[-1];return np.stack([np.interp(t,s,q[:,k]) for k in range(3)],1)
def _bvh(objs):
    dg=bpy.context.evaluated_depsgraph_get();V,F=[],[];n=0
    for o in objs:
        e=o.evaluated_get(dg);me=e.to_mesh();M=np.array(o.matrix_world);c=np.empty(len(me.vertices)*3,'f');me.vertices.foreach_get('co',c);c=c.reshape(-1,3)@M[:3,:3].T+M[:3,3];V.append(c);F+=[tuple(i+n for i in p.vertices) for p in me.polygons];n+=len(c);e.to_mesh_clear()
    return BVHTree.FromPolygons(np.concatenate(V).tolist(),F) if V else None
def _solve(loop,tail,PL,PT,HK,HC,surf,floor,sink,secs,mu=.85):
    nl,nt=len(loop),len(tail);X=[];rods=[];inf=[]
    A=_resample(PL,[i[1] for i in loop]);B=_resample(PT,[i[1] for i in tail]);tip=PT[-1]-PT[-4];tip/=np.linalg.norm(tip)
    X=np.concatenate([A,B]);hs=nl+1;n=len(X)
    rods=[(i,i+1,loop[i][1]) for i in range(nl)]+[(hs+i,hs+i+1,tail[i][1]) for i in range(nt)]
    dm=lambda a,b:float(np.linalg.norm(a-b));rods+=[(0,nl,dm(HK[0],HK[1])),(0,hs,dm(HK[0],HK[2])),(nl,hs,dm(HK[1],HK[2]))]
    e=hs+nt;R=np.array(HC);sd=np.cross(tip,[0,0,1]);sd=sd/np.linalg.norm(sd) if np.linalg.norm(sd)>.3 else np.cross(tip,[1,0,0]);X=np.concatenate([X,[X[e]+tip*.0158+sd*.0123,X[e]+tip*.0158-sd*.0123,X[e]+tip*.0435]]);cr=[e,n,n+1,n+2]
    for i in range(4):
        for j in range(i): rods.append((cr[j],cr[i],dm(R[i],R[j])))
    N=len(X);M=np.zeros(N)
    for i,it in enumerate(loop): M[i]+=it[3]/2;M[i+1]+=it[3]/2
    for i,it in enumerate(tail): M[hs+i]+=it[3]/2;M[hs+i+1]+=it[3]/2
    for i in(0,nl,hs): M[i]+=.0024/3
    for i in cr: M[i]+=.0046/4
    I=np.array([r[0] for r in rods]);J=np.array([r[1] for r in rods]);L=np.array([r[2] for r in rods])
    col=[];used=[set() for _ in range(N)]
    for a,b in zip(I,J):
        c=0
        while c in used[a] or c in used[b]: c+=1
        used[a].add(c);used[b].add(c);col.append(c)
    col=np.array(col);G=[np.nonzero(col==c)[0] for c in range(col.max()+1)];W=1/np.clip(M,.00012,.0008)
    items=loop+tail;ia=np.r_[np.arange(nl),hs+np.arange(nt),[0,nl,hs],cr];ib=np.r_[np.arange(nl)+1,hs+np.arange(nt)+1,[0,nl,hs],cr];rad=np.array([i[2] for i in items]+[.0009]*3+[.0013]*4);bd=np.array([k for k,i in enumerate(items) if i[0]!='link']);br=rad[bd]
    sk=np.array([sink if i[0]!='link' else sink*.4 for i in items]+[sink*.6]*7);dt=1/900.;Pv=X.copy();V=np.zeros_like(X);iu=np.triu_indices(len(bd),1);touch=np.zeros(len(ia),bool);wall=np.zeros((len(ia),3))
    def rodsolve():
        for g in G:
            a,b=I[g],J[g];d=X[b]-X[a];l=np.linalg.norm(d,axis=1);q=(l-L[g])/(l*(W[a]+W[b])+1e-12);X[a]+=(d.T*(q*W[a])).T;X[b]-=(d.T*(q*W[b])).T
    side={};steps=int(secs/dt);tree=_bvh(surf) if surf else None
    def contact(fr):
        c=(X[ia]+X[ib])/2;c0=(Pv[ia]+Pv[ib])/2;touch[:]=False
        for k in range(len(ia)):
            p=c[k];nn=None
            if tree:
                h=tree.find_nearest(Vector(p),.012)
                if h[0] is not None:
                    q=np.array(h[0]);nn=np.array(h[1]);s0=(c0[k]-q)@nn
                    if h[2] not in side and abs(s0)>1e-4: side[h[2]]=1 if s0>0 else -1
                    nn=nn*side.get(h[2],1)
                    pen=rad[k]-sk[k]-(p-q)@nn
                    if (p-q)@nn<-.008: nn=None
            if nn is None and floor is not None: nn=np.array([0,0,1.]);pen=rad[k]+floor-p[2]
            if nn is None: continue
            if pen>-.0004: touch[k]=True;wall[k]=nn
            if pen>0:
                t=p+nn*pen-c0[k];t=t-nn*(t@nn);tl=np.linalg.norm(t)+1e-12;dv=nn*pen-(t*min(1,mu*pen/tl) if fr else 0);X[ia[k]]+=dv
                if ib[k]!=ia[k]: X[ib[k]]+=dv
    for s in range(steps):
        damp=.990 if s<steps*.7 else .97;V=(X-Pv)/dt*damp;sp=np.linalg.norm(V,axis=1,keepdims=True);V*=np.minimum(1,1.2/(sp+1e-9));Pv=X.copy();V[:,2]-=9.81*dt;X=X+V*dt
        for _ in range(4): rodsolve()
        if s%2==0:
            c=(X[ia[bd]]+X[ib[bd]])/2;d=c[iu[0]]-c[iu[1]];l=np.linalg.norm(d,axis=1);ov=np.nonzero(l<br[iu[0]]+br[iu[1]])[0]
            for o in ov:
                a,b=bd[iu[0][o]],bd[iu[1][o]];v=d[o]/(l[o]+1e-9)*(br[iu[0][o]]+br[iu[1][o]]-l[o])*.5
                X[ia[a]]+=v;X[ib[a]]+=v;X[ia[b]]-=v;X[ib[b]]-=v
        contact(True)
    for _ in range(80): rodsolve();Pv=X.copy()
    contact(False)
    for _ in range(30): rodsolve()
    err=abs(np.linalg.norm(X[I]-X[J],axis=1)-L).max();sp=np.linalg.norm(V,axis=1).max()
    node=np.zeros(N,bool);nrm=np.zeros((N,3))
    for k in np.nonzero(touch)[0]:
        for q in(ia[k],ib[k]): node[q]=True;nrm[q]=wall[k]
    return dict(X=X,I=I,J=J,L=L,M=M,touch=node,nrm=nrm,nl=nl,nt=nt,hs=hs,cr=cr,err=float(err),speed=float(sp),G=[g.tolist() for g in G])

def _swing(S,sw,frames):
    X=S['X'];N=len(X);T=S['touch'];Z=S['nrm'];I,J,L,M=S['I'],S['J'],S['L'],S['M'];nb=[[] for _ in range(N)]
    for a,b in zip(I,J): nb[a].append(b);nb[b].append(a)
    lying=T&(Z[:,2]>.55);free=set();st=[S['hs']]
    if lying[S['hs']]: print('#rosary: nothing hangs, no swing');return None
    while st:
        a=st.pop()
        if a in free or lying[a]: continue
        free.add(a);st+=nb[a]
    fr=np.array(sorted(free));k=len(fr);loc={n:i for i,n in enumerate(fr)}
    if k<4: return None

    rr=[r for r in range(len(I)) if I[r] in loc or J[r] in loc];A=np.zeros((3*k,len(rr)));g=np.zeros(3*k)
    for c,r in enumerate(rr):
        d=X[J[r]]-X[I[r]];d=d/np.linalg.norm(d)
        if I[r] in loc: A[3*loc[I[r]]:3*loc[I[r]]+3,c]+=d
        if J[r] in loc: A[3*loc[J[r]]:3*loc[J[r]]+3,c]-=d
    for n,i in loc.items(): g[3*i+2]=9.81*M[n]
    extra=[(i,Z[n]) for n,i in loc.items() if T[n]];Ae=np.zeros((3*k,len(extra)))
    for c,(i,z) in enumerate(extra): Ae[3*i:3*i+3,c]=z
    sol=np.linalg.lstsq(np.hstack([A,Ae]),g,rcond=1e-6);ten=sol[0][:len(rr)];ten=np.clip(ten,1e-5,None)
    K=np.zeros((3*k,3*k));ks=4000.
    for c,r in enumerate(rr):
        d=X[J[r]]-X[I[r]];l=np.linalg.norm(d);d/=l;B=ks*np.outer(d,d)+ten[c]/l*(np.eye(3)-np.outer(d,d));a,b=loc.get(I[r]),loc.get(J[r])
        for p,q,s in((a,a,1),(b,b,1),(a,b,-1),(b,a,-1)):
            if p is not None and q is not None: K[3*p:3*p+3,3*q:3*q+3]+=s*B
    for i,z in extra: K[3*i:3*i+3,3*i:3*i+3]+=ks*np.outer(z,z)
    m=np.repeat(M[fr],3);sm=1/np.sqrt(m);w2,U=np.linalg.eigh(K*sm[:,None]*sm[None]);w=np.sqrt(np.clip(w2,1e-6,None));U=U*sm[:,None]
    dr=np.array(sw.get('dir') or S['along'],float);dr/=np.linalg.norm(dr)

    F=np.zeros(3*k);F[3*loc[S['hs']]:3*loc[S['hs']]+3]=dr;tip=loc.get(S['cr'][3]);
    if tip is not None: F[3*tip:3*tip+3]=dr*.18
    u0=np.linalg.solve(K,F);u0*=sw.get('amp',.01)/(abs(u0[3*loc[S['hs']]:3*loc[S['hs']]+3]@dr)+1e-9);q0=U.T@(m*u0);use=w<2*math.pi*7;q0=np.where(use,q0,0);tau=sw.get('tau',2.6);main=int(np.argmax(abs(q0)));period=2*math.pi/w[main]
    top=sorted(np.nonzero(use)[0],key=lambda i:-abs(q0[i]))[:4];print('#rosary hangs: %d nodes, medal %.0f mm below the edge, periods'%(k,1000*(X[fr][:,2].max()-X[S['hs']][2])),[round(float(2*math.pi/w[i]),3) for i in top],'s, shares',[round(float(abs(q0[i])/abs(q0).sum()),2) for i in top])
    out=[];t0=sw.get('t',0);rs=[(int(I[r]),int(J[r]),L[r],1/M[I[r]] if I[r] in loc else 0,1/M[J[r]] if J[r] in loc else 0) for r in rr]
    for f in frames:
        t=(f-1)/FPS-t0;Y=X.copy()
        if t<=0: amp=np.zeros_like(q0) if t<-.25 else None;u=u0*0 if t<-.25 else u0*(.5-.5*math.cos(math.pi*(t+.25)/.25))
        else: u=U@(q0*np.exp(-t*np.minimum(1/tau*(w/w[main])**1.3,40))*np.cos(w*t))
        if abs(u).max()<4e-6: out.append(None);continue
        Y[fr]+=u.reshape(-1,3)
        for _ in range(10):
            for a,b,l,wa,wb in rs:
                d=Y[b]-Y[a];n=math.sqrt(d@d);q=(n-l)/(n*(wa+wb)) if wa+wb else 0;Y[a]+=d*q*wa;Y[b]-=d*q*wb
        for i,z in extra:
            n=fr[i];p=(Y[n]-X[n])@z
            if p<0: Y[n]-=z*p
        out.append(Y)
    return out,period,fr

class Rosary: pass
def _frame(d,up):
    d=Vector(d).normalized();up=Vector(up);y=up.cross(d)
    if y.length<.05: y=Vector((0,1,0)).cross(d) if abs(d.y)<.9 else Vector((1,0,0)).cross(d)
    y.normalize();z=d.cross(y);return Matrix((d,y,z)).transposed().to_quaternion()
def lay(points,surface=(),tail=None,swing=None,frames=None,cache=None,floor=None,sink=.0006,secs=1.6,coll='KIT_ROSARY',along=(0,1,0),seed=3):
    loop,tl=_chain();bpy.context.view_layer.update();sc=bpy.context.scene;frames=frames or(1,sc.frame_end)
    med_parts,HK,mc=_medal();cr_parts,HC,cc=_cross();P=[tuple(p) for p in points];tail=[tuple(p) for p in(tail or [P[0],(P[0][0],P[0][1],P[0][2]-.15)])]
    keyb=json.dumps([P,tail,[(o.name,[round(x,4) for r in o.matrix_world for x in r],len(o.data.vertices),[round(x,4) for c in o.bound_box for x in c],len(o.data.polygons) and [round(x,3) for x in o.data.polygons[len(o.data.polygons)*2//3].normal]) for o in surface],floor,sink,secs,HK.tolist(),HC.tolist(),LINK,EYE,4]).encode();hid=hashlib.md5(keyb).hexdigest();S=None
    if cache and os.path.exists(cache):
        j=json.load(open(cache))
        if j['id']==hid: S={k:(np.array(v) if isinstance(v,list) and k!='G' else v) for k,v in j['S'].items()};S['touch']=S['touch'].astype(bool)
    if S is None:
        LL=sum(i[1] for i in loop);q=_polyline(P,LL,None,surface or floor is not None,None);tr=_bvh(surface) if surface else None
        def up(q):
            q=q.copy();T=np.gradient(q,axis=0);T/=np.linalg.norm(T,axis=1,keepdims=True)+1e-12
            for i in range(len(q)):
                if abs(T[i,2])>.8: continue
                h=tr.ray_cast(Vector((q[i,0],q[i,1],q[i,2]+.12)),Vector((0,0,-1)),.16) if tr else(None,)
                if h[0] is not None and h[1].z>.3: q[i,2]=max(q[i,2],h[0].z+.0048)
                elif floor is not None: q[i,2]=max(q[i,2],floor+.0048)
            return q
        qt=_polyline(tail,max(sum(i[1] for i in tl),1e-3),None,False,None);qt=qt if np.linalg.norm(np.diff(qt,axis=0),axis=1).sum()>.02 else np.array(tail);S=_solve(loop,tl,up(q),up(qt) if floor is not None or surface else qt,HK,HC,list(surface),floor,sink,secs)
        S['X']=np.round(S['X'],6);print('#rosary settled: longest stretch %.3f mm, last speed %.4f m/s'%(S['err']*1000,S['speed']))
        if cache: json.dump(dict(id=hid,S={k:(v.tolist() if hasattr(v,'tolist') else v) for k,v in S.items()}),open(cache,'w'))
    S['along']=along
    c=D.collections.get(coll) or D.collections.new(coll)
    if c.name not in sc.collection.children: sc.collection.children.link(c)
    root=D.objects.new('ROSARY_KIT',None);root.empty_display_size=.01;c.objects.link(root);W=_wood();WC=_wood('KIT_rosary_wood_cross',False);SI=_silver();SC=_silver('KIT_rosary_silver_relief',True)
    MB=[_me(f'KIT_bead{k}',_bead(k,BEAD),[W,SI]) for k in range(4)];MG=[_me(f'KIT_bead_big{k}',_bead(k+1,BIG),[W,SI]) for k in range(2)];ML=[_me(f'KIT_link{k}',_link(k),[SI]) for k in range(3)];MM=_me('KIT_medal',med_parts,[SC],mc,50);MC=_me('KIT_cross',cr_parts,[SC,WC],cc,40)
    rs=np.random.RandomState(seed);X=S['X'];O=[];nl,hs=int(S['nl']),int(S['hs']);items=[(it,i,i+1) for i,it in enumerate(loop)]+[(it,hs+i,hs+i+1) for i,it in enumerate(tl)];rl=0
    def add(n,me): o=D.objects.new(n,me);c.objects.link(o);o.parent=root;o.rotation_mode='QUATERNION';return o
    for k,(it,a,b) in enumerate(items):
        o=add('KIT_'+it[0],(MB[rs.randint(4)] if it[0]=='bead' else MG[rs.randint(2)] if it[0]=='big' else ML[rs.randint(3)]));rl+=math.pi/2+rs.normal(0,.22);up=S['nrm'][a]+S['nrm'][b]+np.array([0,0,.3]);q=_frame(X[b]-X[a],up)@Quaternion((1,0,0),rl);O.append((o,a,b,q,(X[a]+X[b])/2,Vector(X[b]-X[a]).normalized()))
    def fit(R,Q):
        cr,cq=R.mean(0),Q.mean(0);U,_,Vt=np.linalg.svd((R-cr).T@(Q-cq));d=np.sign(np.linalg.det(Vt.T@U.T));A=Vt.T@np.diag([1,1,d])@U.T;return Matrix(A.tolist()).to_quaternion(),cq-A@cr
    om=add('KIT_medal',MM);oc=add('KIT_cross',MC);im=[0,nl,hs];ic=[int(i) for i in S['cr']]
    def poses(Y,only=None):
        for o,a,b,q,_,d0 in O:
            if only is not None and a not in only and b not in only: continue
            o.location=(Y[a]+Y[b])/2;o.rotation_quaternion=d0.rotation_difference(Vector(Y[b]-Y[a]).normalized())@q;yield o
        for o,ids,R in((om,im,HK),(oc,ic,HC)):
            if only is not None and not any(i in only for i in ids): continue
            q,l=fit(np.array(R),Y[ids])
            if o.get('q') is not None and Quaternion(o['q']).dot(q)<0: q.negate()
            o['q']=tuple(q);o.location=l;o.rotation_quaternion=q;yield o
    for _ in poses(X): pass
    R=Rosary();R.root=root;R.objs=[i[0] for i in O]+[om,oc];R.medal=om;R.cross=oc;R.nodes=X;R.period=None;R.move=[];R.S=S
    if swing:
        fs=list(range(frames[0],frames[1]+1,1));r=_swing(S,swing,fs)
        if r:
            Ys,R.period,fr=r;on=set(fr.tolist());last=None;tip=int(S['cr'][3])
            for f,Y in zip(fs,Ys):
                if Y is None:
                    if last is not None and not getattr(R,'_rest',0):
                        for o in poses(X,on): o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_quaternion',frame=f)
                        R._rest=1
                    continue
                for o in poses(Y,on): o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_quaternion',frame=f)
                if last is not None: R.move.append((f,round(float(np.linalg.norm(Y[tip]-last))*FPS,3)))
                last=Y[tip].copy()
    return R
def over_edge(edge,out=(1,0,0),surface=(),hang=.075,strands=.034,depth=.16,swing=None,cache=None,**kw):
    """render script"""
    e=np.array(edge,float);o=np.array(out,float);o[2]=0;o/=np.linalg.norm(o);s=np.array([-o[1],o[0],0]);p=lambda a,b,z=0:tuple(e+o*a+s*b+np.array([0,0,z]));h=strands/2;g=.007
    m=p(g+.002,0,-hang);pts=[p(g+.002,-.0052,-hang),p(g,-h*.55,-hang*.5),p(g*.8,-h,-.012),p(-.004,-h,.006),p(-.035,-h*1.3,.007),p(-depth*.55,-.052,.007),p(-depth*.95,-.030,.007),p(-depth,.022,.007),p(-depth*.6,.060,.007),p(-.036,h*1.4,.007),p(-.004,h,.006),p(g*.8,h,-.012),p(g,h*.55,-hang*.5),p(g+.002,.0052,-hang)]
    tl=[p(g+.002,0,-hang-.018),p(g+.002,0,-hang-.105)];return lay(pts,surface,tl,swing=swing,cache=cache,along=tuple(s),**kw)
def hide_old():
    for o in D.objects:
        if o.name.split('.')[0] in('ROSARY','rosary_thread','medal','cross','ring') and o.type in('MESH','CURVE'): o.hide_render=True;o.hide_viewport=True
