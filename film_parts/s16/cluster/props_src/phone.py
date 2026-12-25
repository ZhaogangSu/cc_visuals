"""render script"""
import math, os, random, sys
import numpy as np
MM=.001
try:
    import bpy
    from mathutils import Vector, Matrix
    D=bpy.data
except ImportError: bpy=None
HERE=os.path.dirname(os.path.abspath(__file__)) if '__file__' in globals() else os.getcwd()

def _len(*a): return np.sqrt(sum(x*x for x in a))
def smin(a,b,k):
    h=np.maximum(k-np.abs(a-b),0)/k; return np.minimum(a,b)-h*h*k*.25
def smax(a,b,k): return -smin(-a,-b,k)
def rmax(a,b,r):
    return np.minimum(np.maximum(a+r,b+r),0)+_len(np.maximum(a+r,0),np.maximum(b+r,0))-r
def rrect(x,y,hx,hy,r):
    qx=np.abs(x)-hx+r; qy=np.abs(y)-hy+r; return np.minimum(np.maximum(qx,qy),0)+_len(np.maximum(qx,0),np.maximum(qy,0))-r
def srrect(x,y,hx,hy,r,p=2.5):
    qx=np.abs(x)-hx+r; qy=np.abs(y)-hy+r; return np.minimum(np.maximum(qx,qy),0)+(np.maximum(qx,0)**p+np.maximum(qy,0)**p+1e-12)**(1/p)-r
def wob(x,y,z,s,ph):
    return (np.sin(x/s+ph)*np.sin(y/(s*1.27)+ph*1.7)+np.sin(z/(s*.9)+x/(s*1.9)+ph*2.3)*np.sin(y/(s*.71)+ph*.6))*.5
def grad(f,P,e=.02):
    G=np.empty_like(P)
    for i in range(3):
        a=P.copy(); b=P.copy(); a[:,i]+=e; b[:,i]-=e; G[:,i]=(f(a)-f(b))/(2*e)
    return G
def unit(v): return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-12)
def project(f,P,n=4):
    for _ in range(n):
        g=grad(f,P); d=f(P); P=P-g*(d/np.maximum((g*g).sum(1),.05))[:,None].clip(-.8,.8)
    return P
def nets(f,lo,hi,h,relax=5):
    """render script"""
    n=[int(math.ceil((b-a)/h))+1 for a,b in zip(lo,hi)]; ax=[lo[i]+h*np.arange(n[i]) for i in range(3)]
    V=np.empty(n,np.float32); Y,Z=np.meshgrid(ax[1],ax[2],indexing='ij'); yz=np.stack([Y.ravel(),Z.ravel()],1)
    for i in range(0,n[0],8):
        xs=ax[0][i:i+8]; P=np.concatenate([np.column_stack([np.full(len(yz),x),yz]) for x in xs]); V[i:i+8]=f(P).reshape(len(xs),n[1],n[2])
    I=V<0; c=np.zeros([k-1 for k in n],np.int8)
    for a in(0,1):
        for b in(0,1):
            for d in(0,1): c+=I[a:n[0]-1+a,b:n[1]-1+b,d:n[2]-1+d]
    act=(c>0)&(c<8); idx=np.full(act.shape,-1,np.int64); cells=np.argwhere(act); idx[act]=np.arange(len(cells))
    P=(cells+.5)*h+np.array(lo); F=[]
    for a in range(3):
        b,d=(a+1)%3,(a+2)%3; s0=[slice(None)]*3; s1=[slice(None)]*3; s0[a]=slice(0,-1); s1[a]=slice(1,None); A=I[tuple(s0)]; B=I[tuple(s1)]
        E=np.argwhere(A!=B); E=E[(E[:,b]>0)&(E[:,d]>0)&(E[:,b]<n[b]-1)&(E[:,d]<n[d]-1)]; fl=A[tuple(E.T)]
        q=[]
        for db,dd in((-1,-1),(0,-1),(0,0),(-1,0)):
            t=E.copy(); t[:,b]+=db; t[:,d]+=dd; q.append(idx[tuple(t.T)])
        q=np.stack(q,1); q[~fl]=q[~fl][:,::-1]; F.append(q)
    F=np.concatenate(F); P=project(f,P,3); e=np.concatenate([F[:,[i,(i+1)%4]] for i in range(4)])
    cnt=np.bincount(e[:,0],minlength=len(P)).astype(float)
    for _ in range(relax):
        S=np.stack([np.bincount(e[:,0],P[e[:,1],i],len(P)) for i in range(3)],1)/cnt[:,None]; P=project(f,P+(S-P)*.55,2)
    return P,F

def mesh(name,P,F,mats=(),col=None):
    me=D.meshes.new(name); me.from_pydata((np.asarray(P,float)*MM).tolist(),[],[list(map(int,f)) for f in F]); me.update()
    for m in mats: me.materials.append(m)
    o=D.objects.new(name,me); (col or bpy.context.scene.collection).objects.link(o); return o
def rr_loop(hx,hy,r,seg=6):
    r=min(r,hx-1e-4,hy-1e-4); out=[]
    for k,(cx,cy) in enumerate(((hx-r,hy-r),(-hx+r,hy-r),(-hx+r,-hy+r),(hx-r,-hy+r))):
        for i in range(seg+1): a=(k+i/seg)*math.pi/2; out.append((cx+r*math.cos(a),cy+r*math.sin(a)))
    return out
def loft(loops,cap0=True,cap1=True):
    n=len(loops[0]); P=[p for l in loops for p in l]; F=[]
    for k in range(len(loops)-1):
        for i in range(n): j=(i+1)%n; F.append((k*n+i,k*n+j,(k+1)*n+j,(k+1)*n+i))
    if cap0: F.append(tuple(range(n))[::-1])
    if cap1: F.append(tuple((len(loops)-1)*n+i for i in range(n)))
    return P,F
def join(parts):
    P=[];F=[];M=[]
    for q in parts:
        b=len(P); P+=[tuple(p) for p in q[0]]; F+=[tuple(b+i for i in f) for f in q[1]]; M+=[q[2] if len(q)>2 else 0]*len(q[1])
    return P,F,M
def xf(part,M):
    A=np.array(M); P=np.asarray(part[0],float); return ((P@A[:3,:3].T+A[:3,3]),part[1])+tuple(part[2:])
def frame(c,n,x=(1,0,0)):
    n=unit(np.array(n,float)); x=np.array(x,float); x=unit(x-n*(x@n)); y=np.cross(n,x); M=np.eye(4); M[:3,0]=x; M[:3,1]=y; M[:3,2]=n; M[:3,3]=c; return M
def hole(hx,hy,r,depth,f=.35,seg=6,over=1.5,taper=0):
    L=[(0,-depth,-taper)]+[(f-f*math.cos(t),-f+f*math.sin(t),0) for t in np.linspace(0,math.pi/2,5)]+[(f,over,0)]
    return loft([[(x,y,z) for x,y in rr_loop(hx+o+tp,hy+o+tp,r+o+tp,seg)] for o,z,tp in L])
def boolean(o,part,op='DIFFERENCE'):
    c=mesh('cut',part[0],part[1],list(o.data.materials)[:1]); m=o.modifiers.new('b','BOOLEAN'); m.operation=op; m.solver='MANIFOLD'; m.object=c
    n0=len(o.data.polygons); dg=bpy.context.evaluated_depsgraph_get(); dg.update(); me=D.meshes.new_from_object(o.evaluated_get(dg)); old=o.data; o.modifiers.clear(); o.data=me; D.meshes.remove(old); cm=c.data; D.objects.remove(c); D.meshes.remove(cm)
    print('bool',o.name,n0,'->',len(me.polygons)); return o
def sweep_loop(P,N,B,w,d):
    n=len(P); prof=((-w/2,-d),(w/2,-d),(w/2,.8),(-w/2,.8)); V=[P+B*a+N*b for a,b in prof]; F=[]
    for k in range(4):
        for i in range(n): j=(i+1)%n; F.append((k*n+i,k*n+j,((k+1)%4)*n+j,((k+1)%4)*n+i))
    V=np.concatenate(V); v=V[np.array(F)]; vol=np.einsum('ij,ij->',v[:,0],np.cross(v[:,1],v[:,2])+np.cross(v[:,2],v[:,3])); return V,(F if vol>0 else [f[::-1] for f in F])
def normals(o,f=None,ang=32):
    """render script"""
    me=o.data; me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(ang)); nl=len(me.loops); N=np.empty(nl*3,np.float32); me.corner_normals.foreach_get('vector',N); N=N.reshape(-1,3).astype(float)
    if f:
        co=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',co); co=co.reshape(-1,3).astype(float)/MM; d=np.abs(f(co)); g=unit(grad(f,co))
        lv=np.empty(nl,np.int32); me.loops.foreach_get('vertex_index',lv); lt=np.empty(len(me.polygons),np.int32); me.polygons.foreach_get('loop_total',lt); fn=np.empty(len(me.polygons)*3,np.float32); me.polygons.foreach_get('normal',fn); fn=np.repeat(fn.reshape(-1,3),lt,0)
        ok=(d[lv]<.012)&((fn*g[lv]).sum(1)>.86); N[ok]=g[lv][ok]
    me.normals_split_custom_set(unit(N).tolist())
def attr(o,name,v):
    a=o.data.attributes.get(name) or o.data.attributes.new(name,'FLOAT','POINT'); a.data.foreach_set('value',np.asarray(v,np.float32))
def coords(o):
    c=np.empty(len(o.data.vertices)*3,np.float32); o.data.vertices.foreach_get('co',c); return c.reshape(-1,3).astype(float)/MM
def merge(name,objs):
    c=bpy.context;
    for o in c.view_layer.objects: o.select_set(o in objs)
    c.view_layer.objects.active=objs[0]; bpy.ops.object.join(); objs[0].name=objs[0].data.name=name; return objs[0]

ARC=5.0
PODS=dict(ear=(84.0,20.5,22.6,-7.5),mouth=(-83.0,22.5,22.9,8.0))
FACE=-25.0
SEAM=lambda y: 1.2+ARC*(1-np.clip(y/88,-1.15,1.15)**2)*.92
def pod_local(P,k):
    yc,hy,hx,t=PODS[k]; a=math.radians(t); y=P[:,1]-yc; z=P[:,2]+8; return P[:,0],y*math.cos(a)+z*math.sin(a),-y*math.sin(a)+z*math.cos(a)-8
def pod(P,k):
    yc,hy,hx,t=PODS[k]; x,y,z=pod_local(P,k); z=z+x*x/260+(y*y/300)*(z>-8)
    s=srrect(x,y,hx+.045*z,hy+.035*z,15.0); top=z-8.2; bot=FACE-z
    d=rmax(s,top,6.5); d=rmax(d,bot,2.6)
    rad=_len(x,y*hx/hy); dish=1.5 if k=='ear' else .9; R=(16.5**2+dish**2)/(2*dish); sph=_len(rad,z-(FACE+dish-R))-R
    return smax(d,-sph,.8)
def handset(P):
    x,y,z=P[:,0],P[:,1],P[:,2]; u=np.clip(y/88,-1.15,1.15); zc=ARC*(1-u*u)-.6*u; hx=17.6+3.6*u*u+.25*u; zz=z-zc+x*x/150*(z>zc)+x*x/420*(z<=zc)
    g=rmax(srrect(x,zz,hx,11.2+.6*u*u,8.2),np.abs(y)-92,9)
    d=smin(g,smin(pod(P,'ear'),pod(P,'mouth'),1.0),15.0)
    return d-.05*(z<SEAM(y))+.045*wob(x,y,z,13,.7)+.02*wob(x,y,z,5.2,2.1)
CRADLE=np.eye(4); CRADLE[:3,3]=(-67,-5.5,57.4); _a=math.radians(9.4); CRADLE[1:3,1:3]=((math.cos(_a),-math.sin(_a)),(math.sin(_a),math.cos(_a)))

SL=math.tan(math.radians(9.4)); _C=np.linalg.inv(CRADLE)
ztop=lambda x,y: 43.6+SL*y-(y*y)/2600-(x*x)/5200
def body0(P):
    x,y,z=P[:,0],P[:,1],P[:,2]; yb=y+.05*(z-20)*(y<0)
    s=srrect(x,yb,100-.045*z,108.2-.03*z,17.0,2.7); t=(z-ztop(x,y))/math.sqrt(1+SL*SL)
    return rmax(rmax(s,t,5.2),9.0-z,.9)
def body(P):
    x,y,z=P[:,0],P[:,1],P[:,2]; d=body0(P); q=P@_C[:3,:3].T+_C[:3,3]; near=(x<-30)
    w=np.full(len(P),50.0)
    if near.any():
        Q=q[near]; w[near]=smin(smin(pod(Q,'ear'),pod(Q,'mouth'),.5)-1.25,_len(rrect(Q[:,0],Q[:,1],15.5-4,48-4,9)*1.0,np.maximum(np.abs(Q[:,2]+24)-6,0))-4.5,5.0)
    return smax(d,-w,2.2)+.05*wob(x,y,z,17,1.9)+.018*wob(x,y,z,6.3,.4)
def seat(x,y):
    P=np.array([[x,y,90.0]])
    for _ in range(60): P[0,2]-=body0(P)[0]*.98
    P=np.array([[x,y,P[0,2]]]); return P[0],unit(grad(body0,P))[0]

class G:
    def __init__(s,name):
        m=D.materials.get(name);
        if m: D.materials.remove(m)
        s.mat=m=D.materials.new(name); m.use_nodes=True; s.nt=m.node_tree; s.N=s.nt.nodes; s.L=s.nt.links; s.b=s.N['Principled BSDF']; s.obj=s.n('TexCoord').outputs['Object']
    def n(s,t,**k):
        x=s.N.new('ShaderNode'+t)
        for a,b in k.items(): setattr(x,a,b)
        return x
    def put(s,sock,v):
        if hasattr(v,'links'): s.L.new(v,sock)
        else: sock.default_value=v
    def m(s,op,a,b=0.,c=None,clamp=False):
        x=s.n('Math',operation=op,use_clamp=clamp); s.put(x.inputs[0],a); s.put(x.inputs[1],b)
        if c is not None: s.put(x.inputs[2],c)
        return x.outputs[0]
    def mul(s,*a):
        r=a[0]
        for b in a[1:]: r=s.m('MULTIPLY',r,b)
        return r
    def add(s,*a):
        r=a[0]
        for b in a[1:]: r=s.m('ADD',r,b)
        return r
    def ramp(s,v,a,b,lo=0.,hi=1.):
        x=s.n('MapRange',interpolation_type='SMOOTHSTEP'); s.put(x.inputs[0],v)
        for i,q in enumerate((a,b,lo,hi)): s.put(x.inputs[i+1],q)
        return x.outputs[0]
    def mix(s,f,a,b):
        x=s.n('Mix',data_type='RGBA'); s.put(x.inputs[0],f); s.put(x.inputs[6],(*a,1) if isinstance(a,tuple) else a); s.put(x.inputs[7],(*b,1) if isinstance(b,tuple) else b); return x.outputs[2]
    def noise(s,scale,det=3,off=(0,0,0),st=(1,1,1),rot=(0,0,0),dist=0.,rough=.55,vec=None):
        mp=s.n('Mapping'); s.put(mp.inputs[0],vec or s.obj); mp.inputs['Location'].default_value=off; mp.inputs['Scale'].default_value=st; mp.inputs['Rotation'].default_value=rot
        x=s.n('TexNoise'); s.L.new(mp.outputs[0],x.inputs['Vector']); x.inputs['Scale'].default_value=scale; x.inputs['Detail'].default_value=det; x.inputs['Distortion'].default_value=dist; x.inputs['Roughness'].default_value=rough; return x.outputs[0]
    def attr(s,n): return s.n('Attribute',attribute_name=n).outputs['Fac']
    def ao(s,dist,samples=4):
        a=s.n('AmbientOcclusion'); a.samples=samples; a.inputs['Distance'].default_value=dist; return a.outputs['AO']
    def scr(s,seed,rot,den,ln,lo): return s.ramp(s.noise(1,1,(seed,seed*.37,seed*.7),(den,ln,den*.8),rot),lo,lo+.025)
    def bump(s,h,dist,nrm=None,strength=1.):
        b=s.n('Bump'); b.inputs['Strength'].default_value=strength; b.inputs['Distance'].default_value=dist; s.put(b.inputs['Height'],h)
        if nrm: s.L.new(nrm,b.inputs['Normal'])
        return b.outputs[0]
    def up(s):
        x=s.n('SeparateXYZ'); s.L.new(s.n('NewGeometry').outputs['Normal'],x.inputs[0]); return x.outputs[2]
IVORY=(.690,.600,.445); YELLOW=(.570,.440,.255); PALE=(.720,.660,.540); GRIME=(.060,.043,.026); DUST=(.36,.325,.27)
def plastic(name,base=IVORY,grain=1.,polish=0.,legend=None,dirt=1.,bevel=.00022):
    """render script"""
    g=G(name); b=g.b; I=b.inputs
    big=g.noise(16,4,(3,1,7)); mid=g.noise(70,4,(1,8,2),dist=.15); touch=g.m('ADD',g.attr('touch'),polish,clamp=True)
    shine=g.m('MULTIPLY',touch,g.ramp(mid,.30,.62,.55,1.),clamp=True)
    col=g.mix(g.mul(g.ramp(big,.30,.72),.50),base,YELLOW); col=g.mix(g.mul(g.attr('pale'),.8),col,PALE)
    col=g.mix(g.mul(shine,g.ramp(mid,.40,.70),.30),col,(.40,.285,.15))
    if legend: col=legend(g,col)
    cr=g.m('MULTIPLY',g.ramp(g.ao(.0011,6),.80,.30),g.ramp(mid,.28,.60,.45,1.)); wide=g.m('MULTIPLY',g.ramp(g.ao(.006),.78,.25),g.ramp(big,.35,.65,.15,.55))
    grime=g.m('MULTIPLY',g.m('ADD',g.mul(cr,.86),g.mul(wide,.35),clamp=True),dirt,clamp=True); col=g.mix(grime,col,GRIME)
    v=g.n('TexVoronoi'); v.inputs['Scale'].default_value=420; g.L.new(g.obj,v.inputs['Vector']); sp=g.mul(g.ramp(v.outputs['Distance'],.085,.05),g.ramp(g.noise(95,1,(5,5,1)),.60,.66)); col=g.mix(g.mul(sp,.75),col,(.10,.065,.035))
    du=g.mul(g.ramp(g.up(),.45,.97),g.ramp(g.noise(1500,2,(2,2,2)),.44,.66),g.ramp(big,.34,.70,.25,1.),g.m('SUBTRACT',1.,g.mul(touch,.85))); col=g.mix(g.mul(du,.42),col,DUST)
    g.put(I['Base Color'],col)
    sc=g.m('MAXIMUM',g.scr(1.3,(.2,.1,.5),820,16,.72),g.m('MAXIMUM',g.scr(4.1,(.3,.0,-.7),640,12,.735),g.scr(7.7,(0,.4,1.9),980,20,.73)))
    smear=g.noise(62,4,(9,2,4),dist=.25,rough=.6)
    r=g.add(g.m('MULTIPLY_ADD',shine,-.21,.47),g.m('MULTIPLY',g.m('SUBTRACT',smear,.5),.24),g.mul(sc,.05),g.mul(du,.30),g.mul(grime,.25)); g.put(I['Roughness'],g.m('MAXIMUM',g.m('MINIMUM',r,.95),.16))
    gr=g.add(g.mul(g.noise(3300,2,rough=.7),1.),g.mul(g.noise(1250,1,(4,1,1)),.55)); gr=g.mul(gr,g.m('MULTIPLY_ADD',shine,-.80,1.))
    bv=g.n('Bevel'); bv.samples=4; bv.inputs['Radius'].default_value=bevel
    n=g.bump(gr,.000030*grain,bv.outputs[0]); n=g.bump(g.m('MULTIPLY',sc,-1.),.000010,n); n=g.bump(g.mul(g.m('ADD',du,grime),g.noise(2600,2)),.00005,n); g.L.new(n,I['Normal'])
    I['IOR'].default_value=1.53; I['Subsurface Weight'].default_value=.10; I['Subsurface Radius'].default_value=(1,.62,.34); I['Subsurface Scale'].default_value=.0012; return g.mat
def cordmat(name):
    g=G(name); b=g.b; I=b.inputs; big=g.noise(22,3,(1,2,3)); mid=g.noise(130,4,(5,1,2)); inn=g.attr('cord_in')
    col=g.mix(g.mul(g.ramp(big,.32,.70),.60),(.650,.555,.405),(.52,.385,.21))
    gr=g.mul(g.ramp(inn,.05,.85),g.ramp(mid,.25,.62,.45,1.),.72); cr=g.mul(g.ramp(g.ao(.0010,5),.75,.25),.75); grime=g.m('MAXIMUM',gr,cr); col=g.mix(grime,col,(.105,.076,.046))
    blot=g.mul(g.ramp(g.noise(260,3,(8,8,1)),.60,.72),.45); col=g.mix(blot,col,(.20,.145,.085))
    du=g.mul(g.ramp(g.up(),.15,.95),g.ramp(g.noise(2100,2),.43,.62),g.ramp(big,.30,.65,.35,1.)); col=g.mix(g.mul(du,.50),col,(.40,.365,.31)); g.put(I['Base Color'],col)
    sm=g.noise(90,4,(3,3,3),dist=1.); g.put(I['Roughness'],g.m('MINIMUM',g.add(.30,g.mul(g.m('SUBTRACT',sm,.45),.40),g.mul(grime,.28),g.mul(du,.38)),.95))
    n=g.bump(g.noise(900,3,(1,1,5)),.000035); n=g.bump(g.mul(g.m('ADD',du,g.mul(grime,.7)),g.noise(3000,2)),.00007,n); g.L.new(n,I['Normal'])
    I['IOR'].default_value=1.52; I['Subsurface Weight'].default_value=.12; I['Subsurface Radius'].default_value=(1,.6,.3); I['Subsurface Scale'].default_value=.0010; return g.mat
def simple(name,col,rough=.6,metal=0.,ns=300,var=.35,dist=.00003,dust=.4):
    g=G(name); I=g.b.inputs; n=g.noise(ns,4); c=g.mix(g.ramp(n,.3,.7),tuple(x*(1-var) for x in col),tuple(min(1,x*(1+var)) for x in col)); du=g.mul(g.ramp(g.up(),.4,.95),g.ramp(g.noise(1700,2),.46,.66),dust); g.put(I['Base Color'],g.mix(du,c,DUST)); g.put(I['Roughness'],g.m('ADD',g.ramp(n,.3,.7,rough*.8,min(1,rough*1.2)),g.mul(du,.3),clamp=True)); I['Metallic'].default_value=metal; g.L.new(g.bump(n,dist),I['Normal']); return g.mat
def cloth(name):
    g=G(name); I=g.b.inputs; w=[]
    for ax in((1,0,0),(0,1,0)):
        x=g.n('TexWave',wave_type='BANDS',bands_direction='X' if ax[0] else 'Y'); g.L.new(g.obj,x.inputs['Vector']); x.inputs['Scale'].default_value=1000; x.inputs['Distortion'].default_value=.6; w.append(x.outputs['Fac'])
    h=g.m('MAXIMUM',*w); lint=g.ramp(g.noise(700,4),.56,.70); g.put(I['Base Color'],g.mix(g.mul(lint,.5),g.mix(h,(.006,.005,.005),(.034,.031,.028)),(.19,.17,.14))); I['Roughness'].default_value=.9; g.L.new(g.bump(h,.00012),I['Normal']); return g.mat
def clear(name,tint=(1,1,1),rough=.012,scr=.7):
    g=G(name); I=g.b.inputs; I['Base Color'].default_value=(*tint,1); I['Transmission Weight'].default_value=1; I['IOR'].default_value=1.49
    s=g.m('MAXIMUM',g.scr(2.2,(0,0,.4),900,18,.70),g.scr(5.2,(0,0,-1.),700,14,.71)); sm=g.ramp(g.noise(60,5,dist=1.),.45,.75); du=g.mul(g.ramp(g.up(),.5,.95),g.ramp(g.noise(1500,2),.60,.72))
    g.put(I['Roughness'],g.add(rough,g.mul(sm,.10*scr),g.mul(s,.25*scr),g.mul(du,.4*scr))); g.L.new(g.bump(s,-.000008),I['Normal'])
    lp=g.n('LightPath'); tr=g.n('BsdfTransparent'); tr.inputs[0].default_value=(*[.92*t for t in tint],1); mx=g.n('MixShader'); g.L.new(lp.outputs['Is Shadow Ray'],mx.inputs[0]); g.L.new(g.b.outputs[0],mx.inputs[1]); g.L.new(tr.outputs[0],mx.inputs[2]); g.L.new(mx.outputs[0],g.N['Material Output'].inputs[0]); return g.mat
def lampmat(name):
    g=G(name); I=g.b.inputs; v=g.n('Value'); v.name=v.label='LAMP'; v.outputs[0].default_value=0.
    g.put(I['Base Color'],g.mix(g.ramp(g.noise(120,3),.3,.7),(.34,.012,.010),(.25,.010,.008))); I['Transmission Weight'].default_value=.55; I['IOR'].default_value=1.49; I['Subsurface Weight'].default_value=.4; I['Subsurface Scale'].default_value=.003; I['Subsurface Radius'].default_value=(1,.1,.06)
    g.put(I['Roughness'],g.ramp(g.noise(80,5,dist=1.),.35,.75,.10,.34)); I['Emission Color'].default_value=(1,.045,.015,1); lw=g.n('LayerWeight'); g.put(I['Emission Strength'],g.mul(v.outputs[0],g.ramp(lw.outputs['Facing'],0.,.9,9.,3.))); return g.mat
def image(name,arr):
    old=D.images.get(name)
    if old: D.images.remove(old)
    i=D.images.new(name,arr.shape[1],arr.shape[0],alpha=False); a=np.ones((*arr.shape[:2],4),np.float32); a[...,:3]=(arr if arr.ndim==3 else arr[...,None])[::-1]/255.; i.pixels.foreach_set(a.ravel()); i.pack(); return i
def printed(img,ink=(.055,.050,.045)):
    def f(g,col):
        t=g.n('TexImage',image=img); g.L.new(g.n('TexCoord').outputs['UV'],t.inputs[0]); w=g.attr('worn'); k=g.noise(330,5,(3,6,1),rough=.72); a=g.n('NewGeometry')
        keep=g.ramp(g.m('SUBTRACT',k,g.m('MULTIPLY_ADD',w,.36,.13)),-.06,.10); thin=g.m('MULTIPLY_ADD',w,-.45,.95)
        return g.mix(g.mul(t.outputs[0],keep,thin),col,ink)
    return f
def paper(name,img,old=1.):
    g=G(name); I=g.b.inputs; t=g.n('TexImage',image=img); g.L.new(g.n('TexCoord').outputs['UV'],t.inputs[0]); f=g.noise(1400,4,(1,1,1),(1,3,1)); st=g.ramp(g.noise(55,5,(2,7,0)),.42,.78)
    c=g.n('Mix',data_type='RGBA',blend_type='MULTIPLY'); c.inputs[0].default_value=1; g.L.new(t.outputs[0],c.inputs[6]); g.put(c.inputs[7],g.mix(g.m('MULTIPLY',st,.6*old,clamp=True),(1,.985,.95),(.80,.68,.49) if old==1. else (.60,.46,.29)))
    rb=g.ramp(g.noise(520,5,(4,4,1),rough=.75),.60,.66,0.,.75*(old>1)); g.put(I['Base Color'],g.mix(rb,c.outputs[2],(.60,.54,.43))); I['Roughness'].default_value=.82; g.L.new(g.bump(f,.00003),I['Normal']); I['Specular IOR Level'].default_value=.3; return g.mat

def marks(img,rows,ink=(.13,.105,.08)):
    def f(g,col):
        s=g.n('SeparateXYZ'); g.L.new(g.obj,s.inputs[0]); wear=g.ramp(g.noise(420,5,rough=.7),.36,.52,.15,.85); a=0.
        for r,(x0,y) in enumerate(rows):
            v=g.m('DIVIDE',g.m('SUBTRACT',s.outputs[1],y*MM),.0075); inside=g.m('LESS_THAN',g.m('ABSOLUTE',v),.48); c=g.n('CombineXYZ'); g.put(c.inputs[0],g.m('DIVIDE',g.m('SUBTRACT',s.outputs[0],x0*MM),.030)); g.put(c.inputs[1],g.m('MULTIPLY_ADD',v,.5,.75-.5*r)); q=g.n('TexImage',image=img,extension='CLIP'); g.L.new(c.outputs[0],q.inputs[0]); a=g.add(g.mul(q.outputs[0],inside),a)
        return g.mix(g.mul(a,wear),col,ink)
    return f

def _cat(P,step):
    P=[np.array(p,float) for p in P]; Q=[2*P[0]-P[1]]+P+[2*P[-1]-P[-2]]; out=[]
    for i in range(1,len(Q)-2):
        p=Q[i-1:i+3]; t=[0]
        for a,b in zip(p,p[1:]): t.append(t[-1]+max(np.linalg.norm(b-a),1e-6)**.5)
        n=max(8,int(np.linalg.norm(p[2]-p[1])/step)); u=np.linspace(t[1],t[2],n,endpoint=False)[:,None]
        L=lambda a,b,ta,tb: a*((tb-u)/(tb-ta))+b*((u-ta)/(tb-ta))
        A1,A2,A3=L(p[0],p[1],t[0],t[1]),L(p[1],p[2],t[1],t[2]),L(p[2],p[3],t[2],t[3]); B1,B2=L(A1,A2,t[0],t[2]),L(A2,A3,t[1],t[3]); out.append(L(B1,B2,t[1],t[2]))
    out=np.concatenate(out+[P[-1][None]]); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(out,axis=0),axis=1))]; n=max(16,int(s[-1]/step)); q=np.linspace(0,s[-1],n+1); return np.stack([np.interp(q,s,out[:,i]) for i in range(3)],1),q
def cord_geometry(points,turns=82,coil=.0112,wire=.0029,tails=(.016,.020),flip=(.63,),stretch=1.,seed=7,ground=None,per_turn=40,sides=14):
    """render script"""
    rng=np.random.default_rng(seed); C,S=_cat(points,.0004); L=S[-1]; rm=(coil-wire)/2
    t0,t1=tails; Lc=L-t0-t1; pmin=wire*1.055; N=turns
    if N*pmin>Lc*.97: N=max(3,Lc*.97/pmin); print(f'make_cord: path {L:.3f} m is shorter than the closed coil, using {N:.1f} turns')
    M=int(round(N*per_turn)); u=np.linspace(0,1,M+1); tn=u*N
    def rn(freq,k):
        x=np.linspace(0,1,freq+3); y=rng.normal(0,1,freq+3); a=np.zeros_like(u); xi=u*freq+1; i=np.floor(xi).astype(int).clip(1,freq); f=xi-i; f=f*f*(3-2*f); return (y[i]*(1-f)+y[i+1]*f)*k
    w=np.exp((rn(max(3,int(N/9)),.75)+rn(max(4,int(N/3)),.35))*stretch)+.02; w*=1+1.6*np.exp(-(u/.05)**2)+1.2*np.exp(-((1-u)/.04)**2)
    extra=Lc-N*pmin; p=pmin+extra*w/np.trapezoid(w,tn)
    s=t0+np.r_[0,np.cumsum((p[1:]+p[:-1])/2*np.diff(tn))]; s=t0+(s-t0)*Lc/(s[-1]-t0)
    lt=2*math.pi*rm; r=np.sqrt(np.maximum(lt*lt-np.minimum(p,lt*.985)**2,0))/(2*math.pi)*(1+rn(max(4,int(N/2)),.018)); r=np.maximum(r,rm*.16)
    sg=np.ones_like(u); fl=[]
    for f in flip or ():
        sg*=np.tanh((tn-f*N)/.28); r*=1+.12*np.exp(-((tn-f*N)/1.1)**2); fl.append(f)
    th=np.r_[0,np.cumsum((sg[1:]+sg[:-1])/2*np.diff(tn))]*2*math.pi+rng.uniform(0,6.28)
    r*=np.clip(tn/.8,0,1)**.8*np.clip((N-tn)/.8,0,1)**.8
    nt=24; a0=np.linspace(0,t0,nt,endpoint=False); a1=np.linspace(L-t1,L,nt+1)[1:]; s=np.r_[a0,s,a1]; r=np.r_[np.zeros(nt),r,np.zeros(nt)]; th=np.r_[np.full(nt,th[0]),th,np.full(nt,th[-1])]; tnn=np.r_[np.zeros(nt),tn,np.full(nt,N)]

    T=unit(np.gradient(C,axis=0)); up0=np.array([0,0,1.]); X=np.empty_like(C); x=np.cross(T[0],up0); x=x if np.linalg.norm(x)>.05 else np.cross(T[0],[1.,0,0]); x=unit(x)
    for i in range(len(C)): x=x-T[i]*(x@T[i]); x=x/np.linalg.norm(x); X[i]=x
    Y=np.cross(T,X); fade=np.clip(S/.03,0,1)*np.clip((L-S)/.03,0,1); q=S/L
    C=C+X*(fade*(.0011*np.sin(q*L/.021+1.3)*np.sin(q*L/.047)+.0006*np.sin(q*L/.0083)))[:,None]
    for f in fl:
        sf=np.interp(f*N,tn,s[nt:nt+M+1]); C+=X*(fade*.0032*np.exp(-((S-sf)/.006)**2))[:,None]
    if ground is not None:
        rr=np.interp(S,s,r); need=ground+rr+wire/2+.00005; k=101; dz=np.maximum(need-C[:,2],0)
        if dz.max()>0:
            e=np.pad(dz,k//2,mode='edge'); mx=np.lib.stride_tricks.sliding_window_view(e,k).max(1); e=np.pad(mx,k//2,mode='edge'); C[:,2]+=np.convolve(e,np.hanning(k+2)[1:-1]/np.hanning(k+2).sum(),'valid')*fade**.3
    at=lambda A: np.stack([np.interp(s,S,A[:,i]) for i in range(3)],1)
    c,xx,yy,tt=at(C),unit(at(X)),unit(at(Y)),unit(at(T)); lean=.16*np.sin(tnn*.37+1)+.10*np.sin(tnn*1.13)
    rad=xx*np.cos(th)[:,None]+yy*np.sin(th)[:,None]; W=c+rad*r[:,None]+tt*(r*np.sin(th+tnn*.05)*lean*np.clip((r/rm-.5)*2,0,1)*.6)[:,None]
    if ground is not None: W[:,2]=np.maximum(W[:,2],ground+wire*.53)
    tw=unit(np.gradient(W,axis=0)); n1=unit(rad-tw*(rad*tw).sum(1)[:,None]); n2=np.cross(tw,n1); K=len(W); a=np.arange(sides)*2*math.pi/sides; ca,sa=np.cos(a),np.sin(a)
    hw=wire/2*(1+.025*np.sin(np.arange(K)*.05)); V=W[:,None]+(n1[:,None]*(ca*.96)[None,:,None]+n2[:,None]*(sa*1.03)[None,:,None])*hw[:,None,None]
    i=np.arange(K-1)[:,None]*sides; j=np.arange(sides)[None]; j2=(j+1)%sides; F=np.stack([i+j,i+j2,i+sides+j2,i+sides+j],-1).reshape(-1,4); arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(W,axis=0),axis=1))]
    inn=np.clip(-ca[None]*np.clip(r/rm,0,1)[:,None],0,1)
    return dict(center=W,axis=c,s=s,r=r,verts=V.reshape(-1,3),faces=F,cord_in=inn.ravel(),arc=arc,sides=sides,length=L,wire_length=arc[-1],T0=unit(C[4]-C[0]),T1=unit(C[-1]-C[-5]),turns=N,pitch=p)
def _boot(flip_=False):
    prof=[(3.1,3.0,-1.),(3.25,3.15,.0),(3.3,3.2,.5)]; z=.5
    for k in range(5): f=1-k*.105; prof+=[(3.3*f,3.2*f,z+1.25),(3.1*f,3.*f,z+1.45),(2.62*f,2.52*f,z+1.6),(2.62*f,2.52*f,z+2.05),(3.08*f*.97,3.*f*.97,z+2.2)]; z+=2.25
    prof+=[(1.95,1.9,z+.9),(1.72,1.70,z+1.5),(1.50,1.50,z+1.7),(1.40,1.40,z+1.2)]
    b=loft([[(x,y,zz) for x,y in rr_loop(hx,hy,min(hx,hy)*(.55 if zz<2 else .85),5)] for hx,hy,zz in prof]); pl=loft([[(x,y,zz) for x,y in rr_loop(hx,hy,.35,2)] for hx,hy,zz in((3.6,3.0,-10.5),(3.75,3.15,-10.2),(3.75,3.15,-.4),(3.6,3.,-.1))])
    P=[(b[0],b[1],1),(pl[0],pl[1],2)]
    for k in range(4): q=loft([[(x+(k-1.5)*1.25,y+2.2,zz) for x,y in rr_loop(.2,.7,.1,1)] for zz in(-10.3,-7.)]); P.append((q[0],q[1],3))
    q=loft([[(x,y-3.1-(zz+10)*.13,zz) for x,y in rr_loop(1.6,.35,.2,2)] for zz in(-10.,-7,-4,-1.4)]); P.append((q[0],q[1],2)); return P
def make_cord(points,name='PHONE_cord',collection=None,replace=True,lint=40,up_b=(0,0,1.),**kw):
    """render script"""
    g=cord_geometry(points,**kw); V=[g['verts']]; F=[tuple(f) for f in g['faces']]; mi=[0]*len(F); inn=[g['cord_in']]; n=len(g['verts']); C=g['center']; sd=g['sides']; K=len(C)
    F+=[tuple(range(sd))[::-1],tuple(range(n-sd,n))]; mi+=[0,0]
    for c,t,upv in((C[0],g['T0'],(0,0,1.)),(C[-1],-g['T1'],up_b)):
        x=np.cross(np.array(upv,float),t); x=x if np.linalg.norm(x)>.1 else np.array([1.,0,0]); M=frame(c*1000,t,x)
        for part in _boot():
            q=xf(part,M); V.append(np.asarray(q[0])*MM); F+=[tuple(n+i for i in f) for f in q[1]]; mi+=[part[2]]*len(q[1]); n+=len(q[0]); inn.append(np.zeros(len(q[0])))
    rnd=random.Random(kw.get('seed',7)*13+5)
    for _ in range(lint):
        i=rnd.randrange(K//20,K-K//20); a=V[0][i*sd+rnd.randrange(sd)]; v,f=fibre(a,unit(a-C[i]),rnd,rnd.uniform(.0008,.0045),.000011)
        if kw.get('ground') is not None: v[:,2]=np.maximum(v[:,2],kw['ground']+.00002)
        V.append(v); F+=[tuple(n+j for j in q) for q in f]; mi+=[4]*len(f); n+=len(v); inn.append(np.zeros(len(v)))
    old=D.objects.get(name) if replace else None; me=D.meshes.new(name); me.from_pydata(np.concatenate(V).tolist(),[],F)
    names=('phone_cord_LOOK','phone_boot_LOOK','phone_plug_LOOK','phone_brass_LOOK','phone_lint_LOOK'); mk=(cordmat,lambda k:plastic(k,(.62,.525,.375),.5,.4),lambda k:clear(k,(.93,.90,.80),.08),lambda k:simple(k,(.70,.48,.18),.3,1.),lintmat)
    for k,f in zip(names,mk): me.materials.append(D.materials.get(k) or f(k))
    me.polygons.foreach_set('material_index',mi); me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(40)); at=me.attributes.new('cord_in','FLOAT','POINT'); at.data.foreach_set('value',np.concatenate(inn).astype(np.float32)); me.update()
    if old:
        om=old.data; old.data=me; old.matrix_world=Matrix();
        if om.users==0: D.meshes.remove(om)
        me.name=name; o=old
    else: o=D.objects.new(name,me); (collection or bpy.context.scene.collection).objects.link(o)
    o['length']=g['length']; o['turns']=g['turns']; return o
def fibre(a,nrm,rnd,length,rad):
    d=unit(np.array([rnd.gauss(0,1) for _ in range(3)])+nrm*.7); k=np.array([rnd.gauss(0,1) for _ in range(3)]); P=[np.array(a)+nrm*rad]; n=7
    for i in range(n): d=unit(d+k*.22-nrm*.10*i/n); P.append(P[-1]+d*length/n)
    V=[];F=[]
    for i,p in enumerate(P):
        t=unit(P[min(i+1,n)]-P[max(i-1,0)]); x=unit(np.cross(t,[.3,.5,.81])); y=np.cross(t,x)
        for j in range(3): c=j*2.0944; V.append(p+(x*math.cos(c)+y*math.sin(c))*rad*(1 if 0<i<n else .4))
    for i in range(n):
        for j in range(3): F.append((i*3+j,i*3+(j+1)%3,i*3+3+(j+1)%3,i*3+3+j))
    return np.array(V),F
def lintmat(name):
    g=G(name); g.put(g.b.inputs['Base Color'],g.mix(g.ramp(g.noise(140,1),.4,.6),(.45,.42,.37),(.16,.14,.12))); g.b.inputs['Roughness'].default_value=.9; return g.mat

def _hit(f,p,d):
    P=np.array([p],float); d=np.array(d,float)
    for _ in range(80): P=P+d*f(P)[0]*.9
    return tuple(P[0])
BODY_JACK=(_hit(body0,(-140,-66,15.8),(1,0,0)),(-1,0,0)); HAND_JACK=(_hit(handset,(0,-140,-7.5),(0,1,0)),(0,-1,0)); LINE_JACK=(_hit(body0,(30,150,20),(0,-1,0)),(0,1,0))
def _jack(o,j): M=o.matrix_world; return M@(Vector(j[0])*MM),(M.to_3x3()@Vector(j[1])).normalized()
def jack_body(o=None): return _jack(o or D.objects['PHONE_body'],BODY_JACK)
def jack_handset(o=None): return _jack(o or D.objects['PHONE_handset'],HAND_JACK)
def connect(mid,body=None,hand=None,lead=.018,**kw):
    """render script"""
    bpy.context.view_layer.update(); h=hand or D.objects['PHONE_handset']; a,da=jack_body(body); b,db=jack_handset(h); up=h.matrix_world.to_3x3()@Vector((0,0,1))
    return make_cord([a,a+da*lead*.5,a+da*lead]+[Vector(p) for p in mid]+[b+db*lead,b+db*lead*.5,b],up_b=up,**kw)
def offhook(up=True,name='PHONE_hook'): D.objects[name].location=D.objects[name]['seat']; D.objects[name].location.z+=0. if not up else .0046
def rest_handset(o,x,y,z,yaw=0.,roll=-90.,pitch=0.,sink=.00005):
    """render script"""
    vs=np.empty(len(o.data.vertices)*3,np.float32); o.data.vertices.foreach_get('co',vs); vs=vs.reshape(-1,3); vs=vs[::3] if len(vs)>60000 else vs
    best=None; side=abs(abs(roll)-90)<1
    for rs,ps in((np.arange(-7,7.01,.5) if side else (0.,),np.arange(-3,3.01,.25)),(.05*np.arange(-10,11) if side else (0.,),.02*np.arange(-13,14))):
        r0,p0=best[2:] if best else (0,0); best=None
        for r in rs:
            for p in ps:
                R=np.array((Matrix.Rotation(math.radians(pitch+p+p0),3,'X')@Matrix.Rotation(math.radians(roll+r+r0),3,'Y'))); w=vs@R[2]; hgt=-w.min(); com=hgt-.004*R[2,2]
                if best is None or com<best[0]-1e-8: best=(com,hgt,r+r0,p+p0)
    _,h,r,p=best; o.rotation_mode='XYZ'; o.matrix_world=Matrix.Translation((x,y,z+h-sink))@Matrix.Rotation(yaw,4,'Z')@Matrix.Rotation(math.radians(pitch+p),4,'X')@Matrix.Rotation(math.radians(roll+r),4,'Y'); return o

KEYS=[('1',''),('2','ABC'),('3','DEF'),('4','GHI'),('5','JKL'),('6','MNO'),('7','PRS'),('8','TUV'),('9','WXY'),('*',''),('0','OPER'),('#',''),('HOLD',''),('FLASH',''),('REDIAL',''),('SPEAKER','')]
STRIPS=['Front Desk','Room Service','Housekeeping','Concierge','Bell Captain','Valet','Wake-Up Call']
def draw(out):
    from PIL import Image,ImageDraw,ImageFont,ImageFilter
    F='/usr/share/fonts/truetype/liberation/'; fs=lambda f,s: ImageFont.truetype(f,s); fonts=os.path.join(os.path.dirname(HERE),'fonts'); B=F+'LiberationSans-Bold.ttf'; Rg=F+'LiberationSans-Regular.ttf'; rnd=random.Random(3); np.random.seed(3)
    serif=next((p for p in ('/usr/share/fonts/opentype/ebgaramond/EBGaramond12-Regular.otf',F+'LiberationSerif-Regular.ttf') if os.path.exists(p)))
    def spaced(d,x,y,s,f,sp,fill,anchor='mm'):
        w=[d.textlength(c,font=f)+sp for c in s]; X=x-(sum(w)-sp)/2 if anchor[0]=='m' else x
        for c,k in zip(s,w): d.text((X,y),c,font=f,fill=fill,anchor='l'+anchor[1]); X+=k
    S=512; im=Image.new('L',(S*4,S*4),0); d=ImageDraw.Draw(im)
    for i,(a,b) in enumerate(KEYS):
        cx,cy=(i%4)*S+S/2,(i//4)*S+S/2
        if len(a)>1: spaced(d,cx,cy,a,fs(B,62 if a!='SPEAKER' else 66),5,255)
        elif a=='*':
            for k in range(3): c,s=math.cos(k*math.pi/3+math.pi/2)*62,math.sin(k*math.pi/3+math.pi/2)*62; d.line((cx-c,cy-s,cx+c,cy+s),fill=255,width=19)
        elif b: d.text((cx-(52 if b!='OPER' else 0)*0,cy-44),a,font=fs(Rg,190),fill=255,anchor='mm'); spaced(d,cx,cy+102,b,fs(B,58),9,255)
        else: d.text((cx,cy),a,font=fs(Rg,190),fill=255,anchor='mm')
    im=im.filter(ImageFilter.GaussianBlur(1.6)); n=np.asarray(im).astype(float)+np.random.normal(0,6,im.size[::-1]); Image.fromarray(n.clip(0,255).astype(np.uint8)).save(out+'/keys.png')
    im=Image.new('L',(1200,300),0); d=ImageDraw.Draw(im)
    spaced(d,20,75,'MESSAGE',fs(B,82),12,255,'lm'); spaced(d,20,225,'MODEL 2010-S',fs(Rg,70),10,255,'lm'); im.filter(ImageFilter.GaussianBlur(1.2)).save(out+'/marks.png')
    im=Image.new('RGB',(960,320),(226,216,190)); d=ImageDraw.Draw(im); d.rounded_rectangle((22,22,938,298),30,outline=(60,54,48),width=7); d.text((480,164),'2801',font=fs(B,200),fill=(48,44,42),anchor='mm')
    n=np.asarray(im).astype(float); n+=np.random.normal(0,3,n.shape[:2])[...,None]; Image.fromarray(n.clip(0,255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.)).save(out+'/tag.png')
    ink=(44,40,37); stock=[(238,231,212),(236,228,208),(239,233,217),(237,229,209),(238,231,213),(235,226,204),(246,244,238)]
    im=Image.new('RGB',(1520,380*7)); d=ImageDraw.Draw(im)
    for i,s in enumerate(STRIPS):
        y=i*380; d.rectangle((0,y,1520,y+380),fill=stock[i])
        if i==6:
            t=Image.new('RGB',(1520,380),stock[i]); q=ImageDraw.Draw(t); q.text((96,196),'WAKE-UP CALL',font=fs(Rg,150),fill=(30,30,34),anchor='lm'); im.paste(t.rotate(1.1,fillcolor=stock[i]),(0,y))
        else: d.text((104,y+190),s,font=fs(serif,190),fill=ink,anchor='lm')
    d.text((1330,380*1+192),'24h',font=fs(serif,96),fill=(120,96,70),anchor='mm')
    n=np.asarray(im).astype(float); n+=np.random.normal(0,2.2,n.shape[:2])[...,None]; Image.fromarray(n.clip(0,255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.7)).save(out+'/strips.png')
    W,H=2592,768; im=Image.new('RGB',(W,H),(238,231,213)); d=ImageDraw.Draw(im); d.rectangle((34,34,W-34,H-34),outline=(120,98,66),width=4)
    cg=serif; d.text((640,250),'The Carlyle',font=fs(cg,216),fill=ink,anchor='mm'); d.line((400,378,880,378),fill=(150,124,84),width=3); d.text((640,484),'Room 2801',font=fs(cg,128),fill=ink,anchor='mm'); d.text((640,632),'For assistance dial 0',font=fs(cg,88),fill=(80,68,56),anchor='mm'); d.line((1262,110,1262,H-110),fill=(150,124,84),width=3)
    for k,(a,b) in enumerate((('Room to room','7 + room number'),('Local calls','9 + number'),('Long distance','8 + 1 + area code'),('International','8 + 011 + country'),('Emergency','0'))): y=136+k*124; d.text((1320,y),a,font=fs(cg,72),fill=ink,anchor='lm'); d.text((1768,y),b,font=fs(cg,66),fill=(84,72,60),anchor='lm')
    n=np.asarray(im).astype(float); n+=np.random.normal(0,2.2,n.shape[:2])[...,None]; Image.fromarray(n.clip(0,255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.7)).save(out+'/card.png')

def contour(f,zf,loop,n):
    P=np.array([(x,y,0) for x,y in loop],float); P=np.concatenate([P,P[:1]])
    for _ in range(3):
        s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; q=np.linspace(0,s[-1],n+1); P=np.stack([np.interp(q,s,P[:,i]) for i in range(3)],1)
        for _ in range(14): P[:,2]=zf(P[:,1]); g=grad(f,P); g[:,2]=0; P=P-g*(f(P)/np.maximum((g*g).sum(1),.05))[:,None].clip(-3,3)
        P[-1]=P[0]
    P=P[:-1]; P[:,2]=zf(P[:,1]); g=grad(f,P); g[:,2]=0; return P,unit(g)
def cap(w,d,r,h,dish,skirt=4.,e=.9,seg=6):
    L=[(.32,-skirt),(.0,h-e)]+[(-(e-e*math.cos(t)),h-e+e*math.sin(t)) for t in np.linspace(.2,math.pi/2,6)]; loops=[[(x,y,z) for x,y in rr_loop(w/2+o,d/2+o,max(r+o,.3),seg)] for o,z in L]
    a,b=w/2-e,d/2-e; base=rr_loop(a,b,max(r-e,.3),seg)
    for k in np.linspace(.9,.06,11): loops.append([(x*k,y*k,h-dish*(1-(x*k/a)**2)*(1-(y*k/b)**2)) for x,y in base])
    return loft(loops)
def grains(f,pick,n,rnd,rmax_=.11):
    P=[];F=[]; t=(1+5**.5)/2; iv=unit(np.array([(-1,t,0),(1,t,0),(-1,-t,0),(1,-t,0),(0,-1,t),(0,1,t),(0,-1,-t),(0,1,-t),(t,0,-1),(t,0,1),(-t,0,-1),(-t,0,1)],float)); fi=[(0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),(1,5,9),(5,11,4),(11,10,2),(10,7,6),(7,1,8),(3,9,4),(3,4,2),(3,2,6),(3,6,8),(3,8,9),(4,9,5),(2,4,11),(6,2,10),(8,6,7),(9,8,1)]
    for i in range(n):
        c,nr=pick(rnd)
        if c is None: continue
        b=len(P)
        if i%19==0: v,q=fibre(np.array(c),nr,rnd,rnd.uniform(.9,4.2),.010); P+=[tuple(a) for a in v]; F+=[tuple(b+j for j in k) for k in q]; continue
        r=.022+rmax_*rnd.random()**4; s=np.array([rnd.uniform(.6,1.3) for _ in range(3)]); P+=[tuple(np.array(c)+nr*r*.4+v*s*r*rnd.uniform(.8,1.15)) for v in iv]; F+=[tuple(b+j for j in k) for k in fi]
    return P,F
def uvs(o,uv):
    l=o.data.uv_layers.new(name='UVMap'); vi=np.empty(len(o.data.loops),np.int32); o.data.loops.foreach_get('vertex_index',vi); l.data.foreach_set('uv',np.asarray(uv,np.float32)[vi].ravel())
def build(tmp):
    import subprocess
    sc=bpy.context.scene
    for o in list(D.objects): D.objects.remove(o)
    subprocess.run(['/usr/bin/env','python3',os.path.abspath(__file__),'--draw',tmp],check=True,env={k:v for k,v in os.environ.items() if not k.startswith('PYTHON')})
    def load(n): i=D.images.load(tmp+'/'+n+'.png'); i.name='phone_'+n; i.pack(); return i
    IK,IS,IC,IM,IT=load('keys'),load('strips'),load('card'),load('marks'),load('tag'); IK.colorspace_settings.name=IM.colorspace_settings.name='Non-Color'
    col=D.collections.new('PHONE'); sc.collection.children.link(col); rnd=random.Random(1990)
    ivory=plastic('phone_ivory_LOOK',legend=marks(IM,((57.4,64.6),(2.,-80.)))); hand=plastic('phone_handset_LOOK',(.670,.575,.415)); keym=plastic('phone_keys_LOOK',(.710,.635,.495),.55,.25,printed(IK),1.,.0001); dark=simple('phone_dark_LOOK',(.022,.020,.018),.55); clo=cloth('phone_cloth_LOOK'); rub=simple('phone_rubber_LOOK',(.045,.042,.040),.8)
    lens=clear('phone_acryl_LOOK',(.985,.975,.93)); lamp=lampmat('phone_lamp_LOOK'); steel=simple('phone_steel_LOOK',(.42,.40,.37),.38,1.); mic=simple('phone_mic_LOOK',(.50,.46,.38),.35,1.,900,.25); lint=lintmat('phone_lint_LOOK'); ps=paper('phone_strips_LOOK',IS); pc=paper('phone_card_LOOK',IC); led=lampmat('phone_led_LOOK')
    cordm=[cordmat('phone_cord_LOOK'),plastic('phone_boot_LOOK',(.62,.525,.375),.5,.4),clear('phone_plug_LOOK',(.93,.90,.80),.08),simple('phone_brass_LOOK',(.70,.48,.18),.3,1.)]
    root=D.objects.new('PHONE',None); root.empty_display_size=.05; col.objects.link(root)

    P,F=nets(handset,(-28,-112,-31),(28,112,22),.62); h=mesh('PHONE_handset',P,F,[hand,clo,mic,dark,lint],col); print('handset',len(P))
    tools=[];cav=[];inside=[]
    for k,dish in(('ear',1.5),('mouth',.9)):
        yc,hy,hx,tl=PODS[k]; a=math.radians(tl); M=np.eye(4); M[1:3,1:3]=((math.cos(a),-math.sin(a)),(math.sin(a),math.cos(a))); T=np.eye(4); T[:3,3]=(0,yc,-8); T2=np.eye(4); T2[2,3]=8; M=T@M@T2; R=15.2 if k=='ear' else 12.; z0=FACE+dish+1.75; z1=-10 if k=='ear' else -16.
        cir=lambda r,z,n=40: [(r*math.cos(i*2*math.pi/n),r*math.sin(i*2*math.pi/n),z) for i in range(n)]
        cav.append(xf(loft([cir(R,z0),cir(R,z1)]),M))

        rings=[[(r*math.cos(i*.1309),r*math.sin(i*.1309),z0+.55+.30*math.sin(r*.21+i*.26)+.12*math.sin(r*.7)) for i in range(48)] for r in(.3,3,6,9,12,R-.1)]; q=xf(loft(rings,True,False),M); inside.append((q[0],q[1],1)); q=xf(loft([cir(8.2,z0+1.7),cir(8.2,z0+4.2)]),M); inside.append((q[0],q[1],2))
        pts=[(0,0)]+[(4.0*math.cos(i*math.pi/3),4.0*math.sin(i*math.pi/3)) for i in range(6)]+([(8.0*math.cos(i*math.pi/6+.13),8.0*math.sin(i*math.pi/6+.13)) for i in range(12)] if k=='ear' else [])
        for j,(x,y) in enumerate(pts):
            p=(M@np.array((x,y,-45,1)))[:3]; c=np.array(_hit(handset,p,M[:3,2])); n=unit(grad(handset,c[None]))[0]; r=(1.0 if k=='ear' else .85)*rnd.uniform(.975,1.02); tools.append(xf(hole(r,r,r,2.9,.30,7),frame(c,n)))
    jc=np.array(HAND_JACK[0]); jack=xf(hole(4.05,3.55,.5,12.,.3,3),frame(jc,(0,-1,0)))
    plugs=[]; pt=[]
    for y,tilt in((47.,.012),(-45.,-.02)):
        c=np.array(_hit(handset,(0,y,-40),(0,0,1))); n=unit(grad(handset,c[None]))[0]; tools.append(xf(hole(3.6,3.6,3.6,1.5,.18,9),frame(c,n))); plugs.append(xf(cap(6.9,6.9,3.45,-.12,.10,1.3,.22,9),frame(c,n+np.array((tilt,tilt,0)))))
    for q in join(cav)[:2],: boolean(h,q)
    boolean(h,join(tools)[:2]); boolean(h,jack)
    c,N=contour(handset,SEAM,rr_loop(26,108,22,12),1100); boolean(h,sweep_loop(c,N,np.array([0,0,1.]),.30,.75)); normals(h,handset); v=coords(h); u=np.exp(-(v[:,1]/50)**4); attr(h,'touch',np.clip(.95*u+.38*(v[:,2]>2)+.15,0,1)); attr(h,'pale',np.zeros(len(v)))
    q=join(inside+[(a,b,0) for a,b in plugs]); g=mesh('in',q[0],q[1],[hand,clo,mic,dark,lint],col); g.data.polygons.foreach_set('material_index',q[2]); normals(g); attr(g,'touch',np.full(len(q[0]),.55)); attr(g,'pale',np.full(len(q[0]),.55))
    def pk(r):
        s=r.random(); a=np.array((r.uniform(-24,24),r.uniform(-108,108),45. if s<.55 else -45.));
        if s>.8: a[1]=(84 if r.random()<.5 else -83)+r.gauss(0,8); a[0]=r.gauss(0,8)
        d=np.array((0,0,-1. if a[2]>0 else 1.)); c=np.array(_hit(handset,a,d)); return (c,unit(grad(handset,c[None]))[0]) if abs(handset(c[None])[0])<.02 else (None,None)
    q=grains(handset,pk,330,rnd,.09); d=mesh('dust',q[0],q[1],[lint],col);
    P=[];UV=[]; nx,ny=25,9
    for thick in(.075,0.):
        for j in range(ny):
            for i in range(nx):
                u,w=i/(nx-1),j/(ny-1); r=math.hypot((1-u)*24,(1-w)*8); y=(u-.5)*24+1.5+(w-.5)*.35; x=(w-.5)*8+.6; e=min(u*24,(1-u)*24,w*8,(1-w)*8); rc=max(0,1.2-math.hypot(min(u*24,(1-u)*24,1.2)-1.2,min(w*8,(1-w)*8,1.2)-1.2))
                if min(u,1-u)*24<1.2 and min(w,1-w)*8<1.2 and math.hypot(1.2-min(u,1-u)*24,1.2-min(w,1-w)*8)>1.2: k=1.2/math.hypot(1.2-min(u,1-u)*24,1.2-min(w,1-w)*8); y+=(1 if u<.5 else -1)*(1.2-min(u,1-u)*24)*(1-k); x+=(1 if w<.5 else -1)*(1.2-min(w,1-w)*8)*(1-k)
                c=np.array(_hit(handset,(x,y,-40.),(0,0,1.))); P.append((c[0],c[1],c[2]-.012-thick-.75*max(0,1-r/3.6)**2-.05*rnd.random()*(e<.01))); UV.append((u,w) if thick else (.5,.02))
    m=nx*ny; q=lambda i,j: j*nx+i; F=[(q(i,j),q(i+1,j),q(i+1,j+1),q(i,j+1)) for j in range(ny-1) for i in range(nx-1)]; F+=[tuple(m+a for a in f[::-1]) for f in F]; rim=[q(i,0) for i in range(nx)]+[q(nx-1,j) for j in range(1,ny)]+[q(i,ny-1) for i in range(nx-2,-1,-1)]+[q(0,j) for j in range(ny-2,0,-1)]; F+=[(b_,a,m+a,m+b_) for a,b_ in zip(rim,rim[1:]+rim[:1])]
    tg=mesh('tag',P,F,[paper('phone_tag_LOOK',IT,1.6)],col); normals(tg); uvs(tg,UV); print('tag facing',[round(v,2) for v in tg.data.polygons[80].normal])
    h=merge('PHONE_handset',[h,g,d,tg]); h.parent=root; h.matrix_local=Matrix([list(r[:3])+[r[3]*MM if i<3 else r[3]] for i,r in enumerate(CRADLE.tolist())])

    P,F=nets(body,(-104,-113,5),(104,113,70),1.15); b=mesh('PHONE_body',P,F,[ivory,clo,dark,lint],col); print('body',len(P))
    fr=lambda x,y: frame(*seat(x,y)); S0=fr(4,76); boolean(b,xf(loft([[(x,y,z) for x,y in rr_loop(26.5,11.5,4)] for z in(-13,-2.0)]),S0))
    T=[]; KS=[]
    XS=(-20,-.5,19); YS=(8,-10,-28,-46)
    for i in range(12): KS.append((XS[i%3],YS[i//3],14.6,12.2,2.4,3.0,.55,i,(.35,.55,.4,.35,.55,.45,.6,.75,.65,.25,.95,.3)[i]))
    for i in range(3): KS.append((XS[i],-63.5,14.6,7.2,1.8,2.2,.25,12+i,(.3,.45,.7)[i]))
    KS.append((-19.8,-80.,15.,8.4,2.,2.4,.35,15,.9))
    SY=[10-14*i for i in range(7)]; KS+=[(44,y,10,8.4,2.,2.4,.45,-1,0) for y in SY]
    for x,y,w,d,r,*_ in KS: T.append(xf(hole(w/2+.42,d/2+.42,r+.4,4.6,.40),fr(x,y)))
    for y in SY: T.append(xf(hole(19.5,5.1,.9,1.95,.28,4),fr(71.6,y)))
    T.append(xf(hole(54.4,16.4,1.4,2.0,.32,4),fr(37,38))); T.append(xf(hole(15.2,7.2,5.6,5.,.45,8),fr(72,76))); T.append(xf(hole(1.5,1.5,1.5,3.,.2,6),fr(-4.6,-80)))
    for i in range(-9,10):
        for j in range(-4,5):
            x=(i+(j%2)*.5)*2.9; y=j*2.51
            if rrect(np.array(x),np.array(y),25.8,10.9,6.)>-.6: continue
            c,n=seat(4+x,76+y*math.cos(.164)); T.append(xf(hole(.86,.86,.86,2.6,.22,4),frame(c,n)))
    boolean(b,join(T)[:2])
    H=np.array(CRADLE); HK=[]
    for x in(-6.5,6.5):
        M=H@frame((x,68.6,FACE-.2),(0,0,1)); HK.append(M);
    boolean(b,join([xf(hole(2.7,3.4,1.,6.,.3,4),M@np.array([[1,0,0,0],[0,1,0,0],[0,0,1,-1.15],[0,0,0,1]])) for M in HK])[:2])
    boolean(b,join([xf(hole(4.05,3.55,.5,12,.3,3),frame(BODY_JACK[0],BODY_JACK[1],(0,1,0))),xf(hole(6.1,4.2,.5,13,.3,3),frame(LINE_JACK[0],LINE_JACK[1])),xf(hole(1.6,7.,.8,4.,.3,3),frame(_hit(body0,(140,30,24),(-1,0,0)),(1,0,0),(0,0,1)))])[:2])
    boolean(b,join([xf(hole(3.2,5.1,2.4,1.9,.25,5),fr(90.4,y)) for y in SY])[:2]) if False else None
    normals(b,body); v=coords(b); q=np.c_[v]@_C[:3,:3].T+_C[:3,3]; w=np.minimum(pod(q,'ear'),pod(q,'mouth')); attr(b,'pale',np.clip(1.1-(w-1.2)/2.2,0,1)*(v[:,0]<-30)); kd=rrect(v[:,0]+.5,v[:,1]+36,30,50,8); attr(b,'touch',np.clip(.55-np.maximum(kd,0)/45,.12,.55))
    parts=[]
    grid=[(x,y,-3.0-.5*math.exp(-(x*x+y*y)/160)+.15*math.sin(x*.4+y*.3)) for y in np.linspace(-11.4,11.4,12) for x in np.linspace(-26.4,26.4,24)]; fc=[(j*24+i,j*24+i+1,(j+1)*24+i+1,(j+1)*24+i) for j in range(11) for i in range(23)]; q=xf((grid,fc),S0); parts.append((q[0],q[1],1))
    for x,y,w,d,r,*_ in KS: q=xf(loft([[(a,c,z) for a,c in rr_loop(w/2+.3,d/2+.3,r)] for z in(-4.6,-4.45)]),fr(x,y)); parts.append((q[0],q[1],2))
    q=xf(cap(2.4,4.6,.6,1.1,.2,3.4,.4),frame(_hit(body0,(140,33.5,24),(-1,0,0)),(1,0,0),(0,0,1))); parts.append((q[0],q[1],2))
    q=join(parts); g=mesh('in',q[0],q[1],[ivory,clo,dark,lint],col); g.data.polygons.foreach_set('material_index',q[2]); normals(g)
    def pk(r):
        a=np.array((r.uniform(-94,94),r.uniform(-103,103),95.));
        if r.random()<.35: a[0]=-67+r.uniform(-24,24)
        c=np.array(_hit(body,a,(0,0,-1.))); return (c,unit(grad(body,c[None]))[0]) if abs(body(c[None])[0])<.03 and not (-30<a[0]<92 and -88<a[1]<55) else (None,None)
    q=grains(body,pk,620,rnd,.12); d=mesh('dust',q[0],q[1],[lint],col); b=merge('PHONE_body',[b,g,d]); b.parent=root

    def fb(P): return srrect(P[:,0],P[:,1]+.05*(P[:,2]-20)*(P[:,1]<0),97.7,105.9,15.,2.7)
    lp=[]
    for z,o in((2.6,-1.),(2.9,-.35),(3.5,0),(10.,0)): c,n=contour(lambda P,o=o: fb(P)-o,lambda y,z=z: np.full_like(y,z),rr_loop(97,105,16,10),220); lp.append(c.tolist())
    p=mesh('PHONE_base',*loft(lp),[ivory,rub,steel],col); boolean(p,join([xf(hole(4.2,4.2,4.2,5.,.3,8),frame((x,y,2.6),(0,0,-1))) for x in(-78,78) for y in(-66,66)])[:2]); normals(p); attr(p,'pale',np.full(len(p.data.vertices),.5)); parts=[]
    for x in(-80,80):
        for y in(-88,88): q=xf(loft([[(a,c,z) for a,c in rr_loop(o,o,o,9)] for z,o in((-.8,8.4),(1.9,8.2),(2.45,7.7),(2.6,6.9),(2.45,6.),(2.2,5.))]),frame((x+rnd.uniform(-1,1),y+rnd.uniform(-1,1),2.6),(0,0,-1))); parts.append((q[0],q[1],1))
        for y in(-66,66): q=xf(cap(6.4,6.4,3.2,-2.6,.05,2.,.5,8),frame((x*.975,y,2.6),(0,0,-1))); parts.append((q[0],q[1],2))
    q=join(parts); g=mesh('ft',q[0],q[1],[ivory,rub,steel],col); g.data.polygons.foreach_set('material_index',q[2]); normals(g); p=merge('PHONE_base',[p,g]); p.parent=root

    P=[];F=[];UV=[];W=[]
    for x,y,w,d,r,h_,ds,k,worn in KS:
        q=cap(w,d,r,h_,ds); a=np.array(q[0]); cx,cy=(k%4,k//4); uv=np.c_[(cx+.5+a[:,0]/16)/4,1-(cy+.5-a[:,1]/16)/4] if k>=0 else np.full((len(a),2),.01)
        t=np.array(Matrix.Rotation(rnd.gauss(0,.006),4,'Z')@Matrix.Rotation(rnd.gauss(0,.008),4,'X')@Matrix.Rotation(rnd.gauss(0,.008),4,'Y')); t[:3,3]=(rnd.gauss(0,.05),rnd.gauss(0,.05),rnd.gauss(0,.06)); q=xf(q,fr(x,y)@t); b0=len(P); P+=[tuple(e) for e in q[0]]; F+=[tuple(b0+i for i in f) for f in q[1]]; UV+=uv.tolist(); W+=[worn]*len(a)
    k=mesh('PHONE_keys',P,F,[keym],col); normals(k); uvs(k,UV); attr(k,'worn',W); attr(k,'touch',np.array(W)*.8+.1); attr(k,'pale',np.full(len(W),.35)); k.parent=root

    def sheet(w,d,nx,ny,z,seed): r=random.Random(seed); s=[r.uniform(-1,1) for _ in range(5)]; return [(a*w/2,c*d/2,z+.10*(s[0]*a*a+s[1]*c*c*.6+s[2]*a*c)+.05*math.sin(a*5+s[3]*3)) for c in np.linspace(-1,1,ny) for a in np.linspace(-1,1,nx)],[(j*nx+i,j*nx+i+1,(j+1)*nx+i+1,(j+1)*nx+i) for j in range(ny-1) for i in range(nx-1)],[((a+1)/2,(c+1)/2) for c in np.linspace(-1,1,ny) for a in np.linspace(-1,1,nx)]
    def slab(w,d,r,z0,z1,e=.22): return loft([[(x,y,z) for x,y in rr_loop(w/2+o,d/2+o,max(r+o,.1),4)] for o,z in((-e,z0),(0,z0+e),(0,z1-e),(-e*.3,z1-e*.3),(-e,z1))])
    P=[];F=[];UV=[];LP=[]
    for i,y in enumerate(SY):
        q=sheet(38.2,9.6,24,6,-1.72,i); M=fr(71.6,y)@frame((rnd.uniform(-.25,.25),rnd.uniform(-.12,.12),0),(0,0,1),(1,rnd.gauss(0,.007),0)); r=xf(q[:2],M); b0=len(P); P+=[tuple(e) for e in r[0]]; F+=[tuple(b0+j for j in f) for f in r[1]]; UV+=[(u,1-(i+1-v)/7) for u,v in q[2]]; LP.append(xf(slab(38.7,9.85,.8,-1.25,.12+rnd.uniform(-.05,.08)),fr(71.6,y)))
    s=mesh('PHONE_strips',P,F,[ps],col); s.data.shade_smooth(); uvs(s,UV); s.parent=root
    q=sheet(107.4,31.6,40,12,-1.75,77); s=mesh('PHONE_card',*xf(q[:2],fr(37,38)@frame((.2,-.15,0),(0,0,1),(1,.0022,0))),[pc],col); s.data.shade_smooth(); uvs(s,q[2]); s.parent=root; LP.append(xf(slab(108.2,32.2,1.2,-1.25,.15),fr(37,38)))
    q=join(LP); s=mesh('PHONE_lens',q[0],q[1],[lens],col); normals(s); s.parent=root

    L=[[(x,y,z) for x,y in rr_loop(14.8+o,6.8+o,max(5.2+o,.4),9)] for o,z in((0,-4.6),(0,1.6))]+[[(x,y,1.6+2.6*math.sin(t)) for x,y in rr_loop(14.8-3.*(1-math.cos(t)),6.8-3.*(1-math.cos(t)),5.2-3.*(1-math.cos(t)),9)] for t in np.linspace(.2,math.pi/2,8)]+[[(x*k,y*k,4.2+.35*(1-k*k)) for x,y in rr_loop(11.8,3.8,2.2,9)] for k in(.8,.55,.3,.08)]
    s=mesh('PHONE_msglamp',*xf(loft(L),fr(72,76)),[lamp],col); normals(s); s.parent=root
    s=mesh('PHONE_spkled',*xf(cap(2.7,2.7,1.35,.7,-.2,2.5,.5,8),fr(-4.6,-80)),[led],col); normals(s); s.parent=root
    q=join([xf(cap(4.9,6.3,.8,0.,.0,5.,.6),M) for M in HK]); s=mesh('PHONE_hook',q[0],q[1],[hand],col); normals(s); attr(s,'touch',np.full(len(q[0]),.7)); s['seat']=(0.,0.,0.); s.parent=root
    c=np.array(LINE_JACK[0]); A,_=_cat([c+(0,-9,0),c+(0,4,0),c+(-1,16,-3),c+(-8,32,-c[2]+2.6),c+(-30,60,-c[2]+1.6),c+(-72,88,-c[2]+1.6),c+(-108,128,-c[2]+1.6)],1.2); A[:,2]=np.maximum(A[:,2],1.25); t=unit(np.gradient(A,axis=0)); x=unit(np.cross(t,[0,0,1.])); y=np.cross(x,t); s=mesh('PHONE_line',*loft([[tuple(a+u*m+v*n) for m,n in rr_loop(2.4,1.15,1.1,4)] for a,u,v in zip(A,x,y)]),[cordm[0]],col)
    s.data.flip_normals(); s.data.update(); normals(s); s.parent=root
    ck=bpy.context.view_layer; ck.update()
    c=connect([(x*MM,y*MM,z*MM) for x,y,z in((-119,-44,9),(-117,-12,6),(-128,8,6),(-142,-8,6),(-147,-60,6),(-139,-112,6),(-108,-141,7),(-74,-138,16))],b,h,ground=0.,collection=col); c.parent=root
    for o in col.objects: o['prop']='phone'
def check(col):
    dg=bpy.context.evaluated_depsgraph_get(); tot=0
    for o in col.objects:
        if o.type!='MESH': continue
        me=o.data; tot+=len(me.polygons); bb=[o.matrix_world@Vector(x) for x in o.bound_box]; import bmesh; bm=bmesh.new(); bm.from_mesh(me); op=sum(1 for e in bm.edges if not e.is_manifold); vol=bm.calc_volume(signed=True)*1e6; bm.free()
        print('CHECK',o.name,'faces',len(me.polygons),'lo',[round(min(b[i] for b in bb)*1000,1) for i in range(3)],'hi',[round(max(b[i] for b in bb)*1000,1) for i in range(3)],'open edges',op,'vol cm3',round(vol,2))
    print('CHECK total',tot,'images',[(i.name,i.size[:],bool(i.packed_file)) for i in D.images if i.users])
if __name__=='__main__':
    if bpy is None: draw(sys.argv[sys.argv.index('--draw')+1])
    else:
        import tempfile,time; t0=time.time()
        with tempfile.TemporaryDirectory(dir=os.environ.get('PROP_TMP')) as tmp: build(tmp)
        check(D.collections['PHONE']); D.orphans_purge(do_recursive=True)
        out=os.environ.get('PROP_OUT') or os.path.join(os.path.dirname(HERE),'sets','props','phone_s16.blend'); bpy.context.preferences.filepaths.save_version=0; bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=out,compress=True); print('SAVED',out,round(os.path.getsize(out)/1e6,2),'MB',round(time.time()-t0),'s')
