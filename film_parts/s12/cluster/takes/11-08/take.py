"""render script"""
import sys,os; H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(H,'..','..','lib')); import st139 as S, text3d as T, look, props139 as P139, hero11 as HR
import bpy,math,random
import numpy as np
from mathutils import Vector
N=600; FPS=30
cam=S.begin(N,exposure=.9)
HR.casket()
S.state(rear=-95,roses='ROSES_FULL',toyota='撞后',amber=False)
sc=bpy.context.scene;O=bpy.data.objects;C=bpy.data.collections;M=bpy.data.materials;CX=-3.35
for c in('ROSES_TILTED','PHOTO_FRAME','仪表台','方向盘','座椅','车门内板','外后视镜镜面','杂货店','灯_杂货店','铁销'):S.hide(c)
HR.roses('FULL')
car=HR.hearse();O['DOOR_REAR'].rotation_euler.z=math.radians(-100)
for k_,v_ in(('tail',.42),('salt',.6),('wet',.7),('frost',.5),('dust',.4)):car[k_]=v_
for c in('CASKET_TAG','CASKET_THROW','CASKET_CRANK','CASKET_MATTRESS'):S.hide(c)
for o in list(O):
    if o.type=='MESH' and o.name.startswith(('MATTRESS','PILLOW','VELVET','TACK_','PINE_BOARD','BOARD_','LINING','LID_HEAD_PUFF','LID_HEAD_TUFT','LID_FOOT_PUFF','LID_FOOT_TUFT')):o.hide_render=o.hide_viewport=True
rng=np.random.default_rng(1108)

import json
SG=json.load(open(os.path.join(H,'song.json')));F0=SG['first_frame'];STOPF=289;T0=F0/FPS;TSTOP=STOPF/FPS
def band(k,f):
    i=f-F0;a=SG[k];j=math.floor(i);u=i-j
    g=lambda q:a[q] if 0<=q<len(a) and q+F0<STOPF else 0.
    return g(j)*(1-u)+g(j+1)*u
ON=[F0]+[f for f in SG['onsets'] if f<STOPF]
def strength(f):
    m=lambda k:max(band(k,f+j) for j in range(4));return min(1.,.18+.75*m('low')+.22*m('high'))
FINAL=ON[-1]/FPS
beats=[(f/FPS,strength(f)) for f in ON[:-1]]
def level(t):
    return 0. if t<T0 or t>TSTOP+.02 else min(1.,.35+(t-T0)*.12)
def pulse(t):
    f=t*FPS;return level(t)*min(1.,.85*band('low',f)+.3*band('mid',f)+.15*band('high',f)) if T0<=t<TSTOP else 0.

SEAM=.8442

hidden=[]
for c in('HERO_roses','HERO_petals','飘雪'):
    if c in C:C[c].hide_viewport=True;hidden.append(c)
bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
def drop_on(x,y,z):
    h=sc.ray_cast(dg,Vector((x,y,z)),Vector((0,0,-1)));return (h[1],h[2] if h[2].z>0 else -h[2]) if h[0] and abs(h[2].z)>.25 else None
P0=[];NR=[];RAD=[];AMP=[];TGT=[];part=[]
def region(n,x0,x1,y0,y1,zt,r0,r1,amp,zmin=0,zmax=9,ring=None,gap=.9):
    m=0;tr=0;cell={}
    while m<n and tr<n*14:
        tr+=1;x=rng.uniform(x0,x1);y=rng.uniform(y0,y1);r=r0+(r1-r0)*rng.random()**2.6
        k=(int(x/.012),int(y/.012));bad=False
        for a in(-1,0,1):
            for b in(-1,0,1):
                for q in cell.get((k[0]+a,k[1]+b),()):
                    if (q[0]-x)**2+(q[1]-y)**2<((q[2]+r)*gap)**2:bad=True
        if bad:continue
        h=drop_on(x,y,zt)
        if not h or not zmin<h[0].z<zmax:continue
        g=h
        if ring:
            cx,cy,lam=ring;d=math.hypot(x-cx,y-cy)+1e-6;q=(max(1,round(d/lam-.5))+.5)*lam+rng.normal(0,.0011);u=q/d
            g=drop_on(cx+(x-cx)*u,cy+(y-cy)*u,zt) or h
        cell.setdefault(k,[]).append((x,y,r));P0.append(h[0]);TGT.append(g[0]);NR.append(h[1]);RAD.append(r);AMP.append(amp*rng.uniform(.45,1.15)*(1.25-.5*(r-r0)/(r1-r0+1e-9)));part.append(rng.random());m+=1
RING=(-3.425,3.575,.0135)
region(1700,-3.62,-3.14,3.40,3.655,1.45,.0007,.0040,.010,ring=RING)
region(300,-3.62,-3.20,3.655,3.699,1.40,.0008,.0030,.013,zmin=1.2)
region(420,-3.52,-3.20,3.66,3.712,1.10,.0009,.0032,.019,zmin=.985,zmax=1.095)
region(1500,-3.64,-3.27,3.640,3.694,.955,.0006,.0034,.030,zmin=.866,zmax=.935)
P0=np.array(P0);TGT=np.array(TGT);NR=np.array(NR);RAD=np.array(RAD);AMP=np.array(AMP);part=np.array(part);n=len(P0)
G=7.2
def hop(tau,h):
    ta=2*np.sqrt(2*h/G);v=G*ta/2;a=np.where((tau>=0)&(tau<ta),v*tau-G*tau*tau/2,0.)
    t2=tau-ta;h2=h*.09;tb=2*np.sqrt(2*h2/G);v2=G*tb/2
    return np.maximum(a+np.where((t2>=0)&(t2<tb),v2*t2-G*t2*t2/2,0.),0)
LASTF=int(TSTOP*FPS)+14
base=P0.copy();frames=[]
RND=[(rng.random(n),rng.uniform(0,.028,n),rng.uniform(.45,1.1,n),rng.normal(0,.16,(n,2))) for _ in beats]
nb=len(beats);SUB=2
for s in range(0,LASTF*SUB+1):
    t=(s/SUB)/FPS;p=base*0;z=np.zeros(n);xy=np.zeros((n,3));prog=0.
    lv=level(t)
    for i,(b,a) in enumerate(beats):
        q,dl,hh,sw=RND[i]
        if t<b:break
        go=q<(.35+.65*a)*min(1,.35+level(b));h=np.where(go,AMP*hh*(a**1.3)*max(.12,level(b)),1e-6);tau=t-b-dl
        z=np.maximum(z,hop(tau,h));ta=2*np.sqrt(2*h/G);u=np.clip(tau/ta,0,1);xy[:,:2]+=(sw*h[:,None])*(np.sin(np.pi*u)[:,None])

    done=sum(np.clip((t-b)/.10,0,1) for b,a in beats[1:9])/8. if t>T0 else 0.
    done=done*done*(3-2*done);pos=P0+(TGT-P0)*done+xy

    sh=0. if t<T0 or t>TSTOP else (.25+.75*pulse(t))*lv
    wob=np.sin(2*np.pi*(9.3*t+part*3.1))*sh
    if t>=FINAL:
        tau=t-FINAL;ta=TSTOP-FINAL;hmax=np.clip(AMP*.8,.004,.018);z=np.maximum(z*0,np.where(tau<ta,4*hmax*(tau/ta)*(1-tau/ta),0));wob=np.where(tau<ta,wob*0,np.sin((tau-ta)*70)*math.exp(-max(0,tau-ta)*16)*1.4) if tau>=ta else wob*0
    zz=np.where(z>2e-4,z,wob*.0002)
    pos[:,2]+=zz;frames.append(pos)
me=bpy.data.meshes.new('drops');me.from_pydata([tuple(v) for v in frames[0]],[],[]);do=O.new('会跳的水珠',me);sc.collection.objects.link(do)
def attr(name,ty,data):
    a=me.attributes.new(name,ty,'POINT');a.data.foreach_set('vector' if ty=='FLOAT_VECTOR' else 'value',np.asarray(data,'f4').ravel())
final=P0+(TGT-P0);attr('home','FLOAT_VECTOR',final);attr('home0','FLOAT_VECTOR',P0);attr('nrm','FLOAT_VECTOR',NR);attr('rad','FLOAT',RAD)

do.shape_key_add(name='Basis',from_mix=False)
for s in range(1,len(frames)):
    kb=do.shape_key_add(name=f's{s}',from_mix=False);kb.points.foreach_set('co',frames[s].astype('f4').ravel())
SK=me.shape_keys;SK.use_relative=False
ts=[kb.frame for kb in SK.key_blocks]
SK.eval_time=ts[0];SK.keyframe_insert('eval_time',frame=0);SK.eval_time=ts[-1];SK.keyframe_insert('eval_time',frame=(len(frames)-1)/SUB);S.linear(SK)
for kb in SK.key_blocks:kb.interpolation='KEY_LINEAR'

wm=S.mat('水珠水',(1,1,1),.0,Transmission_Weight=1.,IOR=1.333);import bmesh
bm=bpy.data.meshes.new('drop_air');b=bmesh.new();bmesh.ops.create_icosphere(b,subdivisions=3,radius=1);b.to_mesh(bm);b.free();bm.polygons.foreach_set('use_smooth',[True]*len(bm.polygons));bm.materials.append(wm)
UC=C.new('水珠形');sc.collection.children.link(UC);UC.hide_render=True
def seated(i):
    """render script"""
    r=random.Random(80+i);A=[(k,r.uniform(.02,.12)/k**1.1,r.uniform(0,6.3)) for k in(2,3,4)];ca=math.radians(r.uniform(62,84));two=i%6==5;ns=40;nr=11;V=[];F=[]
    for j in range(nr):
        u=j/nr;a=ca*(1-u);rr=math.sin(a)/math.sin(ca);z=(math.cos(a)-math.cos(ca))/math.sin(ca)
        for k in range(ns):
            t=2*math.pi*k/ns;w=1+sum(q*math.cos(n_*t+p) for n_,q,p in A)*(1-.55*u)
            if two:w*=1.0+.42*abs(math.cos(t))**1.6
            V.append((rr*w*math.cos(t),rr*w*math.sin(t),z*.92-.02))
    V.append((0,0,(1-math.cos(ca))/math.sin(ca)*.92-.02));top=len(V)-1;V.append((0,0,-.02))
    for j in range(nr-1):
        for k in range(ns):F.append((j*ns+k,j*ns+(k+1)%ns,(j+1)*ns+(k+1)%ns,(j+1)*ns+k))
    for k in range(ns):F.append(((nr-1)*ns+k,(nr-1)*ns+(k+1)%ns,top));F.append(((k+1)%ns,k,top+1))
    me=bpy.data.meshes.new(f'drop_{i}');me.from_pydata(V,[],F);me.materials.append(wm);me.polygons.foreach_set('use_smooth',[len(f)==4 or f[2]==top for f in F]);return me
for i in range(12):UC.objects.link(O.new(f'dropA{i:02d}',seated(i)))
UC.objects.link(O.new('dropZ',bm))
def node_drops(ob):
    g=bpy.data.node_groups.new('drops','GeometryNodeTree');g.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');g.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    nn=lambda ty,**k:[(x,[setattr(x,a,b) for a,b in k.items()])[0] for x in[g.nodes.new(ty)]][0];L=g.links.new
    gi=nn('NodeGroupInput');go=nn('NodeGroupOutput');pos=nn('GeometryNodeInputPosition')
    def A(nm,ty):
        x=nn('GeometryNodeInputNamedAttribute',data_type=ty);x.inputs['Name'].default_value=nm;return x.outputs['Attribute']
    def ma(op,a,b=None,c=None,clamp=False):
        x=nn('ShaderNodeMath',operation=op,use_clamp=clamp)
        for i,v in enumerate((a,b,c)):
            if v is None:continue
            if isinstance(v,(int,float)):x.inputs[i].default_value=v
            else:L(v,x.inputs[i])
        return x.outputs[0]
    sx=lambda v:(lambda x:(L(v,x.inputs[0]),x.outputs)[1])(nn('ShaderNodeSeparateXYZ'))
    pz=sx(pos.outputs[0])[2];h1=ma('SUBTRACT',pz,sx(A('home','FLOAT_VECTOR'))[2]);h0=ma('SUBTRACT',pz,sx(A('home0','FLOAT_VECTOR'))[2])
    h=ma('MINIMUM',ma('MAXIMUM',h1,-1.),ma('MAXIMUM',h0,-1.))
    air=ma('MULTIPLY',h,260.,clamp=True);wob=ma('MULTIPLY',ma('MINIMUM',ma('MAXIMUM',h,-.0004),.0004),900.)
    fly=ma('GREATER_THAN',air,.12)
    zz=ma('ADD',ma('MULTIPLY_ADD',fly,-.12,1.),ma('MULTIPLY',wob,1.25));xx=ma('SUBTRACT',ma('MULTIPLY_ADD',fly,-.14,1.),ma('MULTIPLY',wob,.45))
    cb=nn('ShaderNodeCombineXYZ');L(xx,cb.inputs[0]);L(xx,cb.inputs[1]);L(zz,cb.inputs[2])
    vs=nn('ShaderNodeVectorMath',operation='SCALE');L(cb.outputs[0],vs.inputs[0]);L(A('rad','FLOAT'),vs.inputs['Scale'])
    al=nn('FunctionNodeAlignRotationToVector');al.axis='Z';L(A('nrm','FLOAT_VECTOR'),al.inputs['Vector'])
    idx=nn('GeometryNodeInputIndex');rv=nn('FunctionNodeRandomValue',data_type='FLOAT');ei=[q for q in rv.inputs if q.enabled and q.name in('Min','Max')];ei[0].default_value=0;ei[1].default_value=6.283;L(idx.outputs[0],rv.inputs['ID'])
    ax=nn('FunctionNodeAxisAngleToRotation');ax.inputs[0].default_value=(0,0,1);L([q for q in rv.outputs if q.enabled][0],ax.inputs[1]);ro=nn('FunctionNodeRotateRotation',rotation_space='LOCAL');L(al.outputs[0],ro.inputs[0]);L(ax.outputs[0],ro.inputs[1])
    ci=nn('GeometryNodeCollectionInfo');ci.inputs['Collection'].default_value=UC;ci.inputs['Separate Children'].default_value=True;ci.inputs['Reset Children'].default_value=True
    md=ma('MODULO',idx.outputs[0],12.);pick=ma('ADD',ma('MULTIPLY',md,ma('SUBTRACT',1.,fly)),ma('MULTIPLY',fly,12.));fi=nn('FunctionNodeFloatToInt');L(pick,fi.inputs[0])
    ip=nn('GeometryNodeInstanceOnPoints');m2p=nn('GeometryNodeMeshToPoints');L(gi.outputs[0],m2p.inputs[0]);L(m2p.outputs[0],ip.inputs['Points']);L(ci.outputs[0],ip.inputs['Instance']);ip.inputs['Pick Instance'].default_value=True;L(fi.outputs[0],ip.inputs['Instance Index']);L(ro.outputs[0],ip.inputs['Rotation']);L(vs.outputs[0],ip.inputs['Scale']);L(ip.outputs[0],go.inputs[0])
    m=ob.modifiers.new('drops','NODES');m.node_group=g
node_drops(do)

vs_=[];nr_=[];rd_=[]
def cling(n,z0,z1,r0,r1,x0=-3.64,x1=-3.14):
    m=0
    while m<n:
        x=rng.uniform(x0,x1);z=rng.uniform(z0,z1);h=sc.ray_cast(dg,Vector((x,3.95,z)),Vector((0,-1,0)));m+=1
        if h[0] and h[1].y>3.6:vs_.append(tuple(h[1]));nr_.append(tuple(h[2]));rd_.append(r0+(r1-r0)*rng.random()**3)
cling(2600,.783,1.27,.0003,.0012);cling(420,.79,1.25,.0010,.0026);cling(900,.795,.872,.0004,.0018);cling(150,.795,.872,.0014,.0030)
m0=bpy.data.meshes.new('cling');m0.from_pydata(vs_,[],[]);oc=O.new('挂着的水珠',m0);sc.collection.objects.link(oc);me=m0
attr('home','FLOAT_VECTOR',vs_);attr('home0','FLOAT_VECTOR',vs_);attr('nrm','FLOAT_VECTOR',nr_);attr('rad','FLOAT',rd_);oc.modifiers.new('drops','NODES').node_group=do.modifiers[0].node_group
def face(x,z):
    h=sc.ray_cast(dg,Vector((x,3.95,z)),Vector((0,-1,0)));return (h[1],h[2]) if h[0] and h[1].y>3.5 else None
RU=random.Random(5)
def runner(x,z0,z1,f0,f1,r):
    """render script"""
    Q=[];k=70
    for i in range(k):
        z=z0+(z1-z0)*i/(k-1);h=face(x+.0022*math.sin(z*95+x*40)+.0009*math.sin(z*310),z)
        if h:Q.append((h[0]+h[1]*.0002,h[1]))
    cu=bpy.data.curves.new('水痕','CURVE');cu.dimensions='3D';cu.bevel_depth=r*.42;cu.bevel_resolution=2;sp=cu.splines.new('POLY');sp.points.add(len(Q)-1)
    for i,(q,(p,n_)) in enumerate(zip(sp.points,Q)):q.co=(*p,1);q.radius=.55+.45*abs(math.sin(i*.9+x*300))
    cu.materials.append(wm);to=O.new('水痕',cu);sc.collection.objects.link(to)
    o=O.new('淌下的水珠',bm);sc.collection.objects.link(o);o.rotation_mode='QUATERNION'
    St=[0.]
    for i in range(24):St.append(St[-1]+RU.choice((.15,.25,.6,1.6,2.4)))
    for i,v in enumerate(St):
        u=v/St[-1];w=u*(len(Q)-1);j=min(len(Q)-2,int(w));p=Q[j][0].lerp(Q[j+1][0],w-j);n_=Q[j][1];f=f0+(f1-f0)*i/24
        o.location=p;o.scale=(r,r*1.25,r*.75);t_=(Q[j+1][0]-Q[j][0]).normalized();y_=(-t_).normalized();xa=y_.cross(n_).normalized()
        from mathutils import Matrix
        o.rotation_quaternion=Matrix((xa,y_,n_)).transposed().to_quaternion()
        for pth in('location','scale','rotation_quaternion'):o.keyframe_insert(pth,frame=f)
        cu.bevel_factor_end=max(.001,u);cu.keyframe_insert('bevel_factor_end',frame=f)
    S.linear(o);S.linear(cu)
for a in((-3.418,1.325,1.262,-30,70,.0026),(-3.478,1.330,1.258,20,150,.0030),(-3.395,1.318,1.262,60,170,.0022),(-3.525,1.160,.95,90,260,.0026),(-3.492,1.150,.93,150,330,.0022),(-3.548,1.165,.93,300,620,.0025),(-3.440,.930,.835,190,300,.0024),(-3.515,.930,.83,230,420,.0022),(-3.610,1.165,.94,380,610,.0026),(-3.470,1.155,.94,-60,90,.0020)):runner(*a)
for c in hidden:C[c].hide_viewport=False

LAND=336;DROP_X=-3.462
def nodes(m):return m.node_tree.nodes,m.node_tree.links.new

def wet_rings(mname,centre,lam,amp,axis):
    m=M[mname];NN,LL=nodes(m);bs=[x for x in NN if x.type=='BSDF_PRINCIPLED'][0];ge=NN.new('ShaderNodeNewGeometry');sub=NN.new('ShaderNodeVectorMath');sub.operation='DISTANCE';LL(ge.outputs['Position'],sub.inputs[0]);sub.inputs[1].default_value=centre
    mu=NN.new('ShaderNodeMath');mu.operation='MULTIPLY';mu.inputs[1].default_value=2*math.pi/lam;LL(sub.outputs['Value'],mu.inputs[0]);si=NN.new('ShaderNodeMath');si.operation='SINE';LL(mu.outputs[0],si.inputs[0])
    va=NN.new('ShaderNodeValue');va.name='歌';h=NN.new('ShaderNodeMath');h.operation='MULTIPLY';LL(si.outputs[0],h.inputs[0]);LL(va.outputs[0],h.inputs[1])
    bp=NN.new('ShaderNodeBump');bp.inputs['Strength'].default_value=1;bp.inputs['Distance'].default_value=amp;LL(h.outputs[0],bp.inputs['Height'])
    ni=bs.inputs['Normal']
    if ni.links:LL(ni.links[0].from_socket,bp.inputs['Normal'])
    LL(bp.outputs[0],ni)
    for f in range(0,LASTF+1):
        t=f/FPS;va.outputs[0].default_value=0. if t>TSTOP+.1 else pulse(t)*math.cos(2*math.pi*7.6*t);va.outputs[0].keyframe_insert('default_value',frame=f)
    S.linear(m.node_tree)
wet_rings('S16_bronze_lid',(RING[0],RING[1],1.330),.0135,.00016,2)
wet_rings('S16_bronze',(-3.462,3.66,SEAM),.017,.00016,1)

r0=O['CASKET_ROOT'];bz=r0.location.copy()
for f in range(0,LASTF+1):
    t=f/FPS;a=pulse(t)*.00035;r0.location=bz+Vector((a*.5*math.sin(t*61),a*.4*math.cos(t*47),a*math.sin(t*83)));r0.keyframe_insert('location',frame=f);oc.location=r0.location-bz;oc.keyframe_insert('location',frame=f)
S.linear(r0);S.linear(oc)

def fogged(mname):
    m=M[mname];NN,LL=nodes(m);out=[x for x in NN if x.type=='OUTPUT_MATERIAL'][0];src=out.inputs[0].links[0].from_socket
    p=NN.new('ShaderNodeBsdfPrincipled');p.inputs['Base Color'].default_value=(.36,.28,.20,1);p.inputs['Roughness'].default_value=.62;p.inputs['Metallic'].default_value=0
    ge=NN.new('ShaderNodeNewGeometry');sp=NN.new('ShaderNodeSeparateXYZ');LL(ge.outputs['Position'],sp.inputs[0])
    nz=NN.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=9;nz.inputs['Detail'].default_value=5;LL(ge.outputs['Position'],nz.inputs['Vector'])
    st=NN.new('ShaderNodeTexNoise');mp=NN.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(60,60,60);LL(ge.outputs['Position'],mp.inputs[0]);LL(mp.outputs[0],st.inputs['Vector']);st.inputs['Detail'].default_value=2
    def rng_(s,a,b,c,d):
        x=NN.new('ShaderNodeMapRange');x.inputs[1].default_value=a;x.inputs[2].default_value=b;x.inputs[3].default_value=c;x.inputs[4].default_value=d;LL(s,x.inputs[0]);return x.outputs[0]
    def mul(a,b_):
        x=NN.new('ShaderNodeMath');x.operation='MULTIPLY';LL(a,x.inputs[0]);LL(b_,x.inputs[1]);return x.outputs[0]
    v=NN.new('ShaderNodeValue')
    for f,q in((296,0),(350,.35),(470,1)):v.outputs[0].default_value=q;v.outputs[0].keyframe_insert('default_value',frame=f)
    k=mul(mul(rng_(sp.outputs[1],3.56,3.63,0,1),rng_(nz.outputs[0],.3,.65,.55,.95)),rng_(st.outputs[0],.60,.70,1,.72));k=mul(k,v.outputs[0]);vd=NN.new('ShaderNodeVectorMath');vd.operation='DISTANCE';LL(ge.outputs['Position'],vd.inputs[0]);vd.inputs[1].default_value=(-3.545,3.64,1.0);k=mul(k,rng_(vd.outputs['Value'],.10,.24,.92,.10))
    mx=NN.new('ShaderNodeMixShader');LL(k,mx.inputs[0]);LL(src,mx.inputs[1]);LL(p.outputs[0],mx.inputs[2]);LL(mx.outputs[0],out.inputs[0])
fogged('S16_bronze')

ld=O.new('最后一滴',bm);sc.collection.objects.link(ld)
bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();path=[]
for z in np.linspace(.8745,.795,50):
    h=sc.ray_cast(dg,Vector((DROP_X+.0012*math.sin(z*420),3.735,float(z))),Vector((0,-1,0)));path.append(Vector((DROP_X+.0012*math.sin(z*420),h[1].y if h[0] else 3.6935,float(z))))
R=.0031;ST_=[(0,0),(286,0),(296,.03),(303,.16),(309,.30),(313,.372),(319,.385),(324,.47),(330,.70),(336,1.),(341,1.6)]
for f in range(0,342):
    k=max(i for i in range(len(ST_)-1) if ST_[i][0]<=f);a,b_=ST_[k],ST_[k+1];q=(f-a[0])/(b_[0]-a[0]);u=a[1]+(b_[1]-a[1])*q;v_=(b_[1]-a[1])/(b_[0]-a[0]);w=min(u,1.)*49;i=min(48,int(w));p=path[i].lerp(path[i+1],w-i)
    if u>1:p.z-=(u-1)*.08
    st=1+min(.5,v_*14);ld.location=p+Vector((0,.0008,0));ld.scale=(R/st**.5,R*.72/st**.5,R*1.08*st);ld.keyframe_insert('location',frame=f);ld.keyframe_insert('scale',frame=f)
S.linear(ld);ld.scale=(0,0,0);ld.keyframe_insert('scale',frame=343)

P_=540/25
def haz(f):
    if f<48:return 0.
    u=(f-48)%P_;return min(1,(u+1)/3) if u<12 else max(.0,1-(u-12)/3.5)
def coll(name,obs):
    c=C.new(name)
    for o in obs:c.objects.link(o)
    return c
XC=-3.565;ZL=.70
cas=[o for c in('CASKET','后厢','滚轮') for o in C[c].all_objects if o.type=='MESH']+[do,oc,ld]
twin=[]
for i,off in enumerate((.079,-.031)):
    dl=1.20;xl=XC-off*dl/.067;twin.append(S.light('双影灯%d'%i,'POINT',(xl,3.705+dl,ZL),1,(1,.40,.05),.007));twin[-1].visible_glossy=False;twin[-1]['g']=(math.dist((xl,3.705+dl,ZL),(XC,3.64,1.))/1.27)**3
rc=coll('照棺材',cas);nc=coll('不照棺材',cas)
for co in nc.collection_objects:co.light_linking.link_state='EXCLUDE'
for l in twin:l.light_linking.receiver_collection=rc
for l in C['丰田_黄灯'].objects:
    if l.type=='LIGHT' and l.matrix_world.translation.y<7:l.light_linking.receiver_collection=nc
S.light('侧光','AREA',(-2.95,4.02,1.42),3.2,(1,.60,.27),.16,look=(-3.50,3.70,.98)).visible_camera=False
O['灯_后厢'].data.energy=5.
TOY=[l for l in C['丰田_黄灯'].objects if l.type=='LIGHT']
gl=[S.light('黄灯反光%d'%i,'POINT',(x,5.80,.70),1,(1,.40,.05),.06) for i,x in enumerate((-4.30,-2.60))]
for l in gl:l.visible_diffuse=False;l.light_linking.receiver_collection=rc;l.light_linking.blocker_collection=coll('反光不挡%d'%len(C),[ld])
S.light('街雪映光','AREA',(-3.55,5.65,.42),2.4,(1,.58,.25),1.5,look=(-3.45,3.7,.98)).visible_diffuse=False
O['街雪映光'].data.shape='RECTANGLE';O['街雪映光'].data.size_y=.55
for f in range(1,N+1):
    v=haz(f);S.amber_level(v,f)
    for l in TOY:l.data.energy=170*v;l.data.keyframe_insert('energy',frame=f)
    for i_,l in enumerate(twin):l.data.energy=34*l['g']*(v if i_==0 else haz(f-5));l.data.keyframe_insert('energy',frame=f)
    for l in gl:l.data.energy=22*v*(1-.95*max(0,min(1,(f-395)/85)));l.data.keyframe_insert('energy',frame=f)

PHC=(.24,.52,1.)
def ring(f):
    t=f/FPS
    if f<F0:return 0.
    if f<STOPF:return .30+.95*pulse(t)
    v=.42;return v if f<345 else v*max(0.,1-(f-345)/45)**1.6
ph=S.light('手机漏光','AREA',(DROP_X,3.722,SEAM),.1,PHC,.15,look=(DROP_X,3.60,SEAM-.004));ph.data.shape='RECTANGLE';ph.data.size=.15;ph.data.size_y=.004;ph.visible_camera=False;ph.visible_glossy=False
for f in range(0,394):
    q=ring(f);ph.data.energy=.05*q;ph.data.keyframe_insert('energy',frame=f);HR.C.slit_glow(f,.9*q,(DROP_X,3.69,SEAM) if f==0 else None,.085 if f==0 else None,(.30,.58,1.) if f==0 else None)
S.linear(ph.data);S.linear(M['S16_slit_glow'].node_tree)
for f,v in((1,1.),(395,1.),(500,.20)):
    for n_,e_ in(('侧光',3.2),('街雪映光',1.8),('灯_路灯0',9000.)):O[n_].data.energy=e_*(v if n_!='灯_路灯0' or v==1 else .10);O[n_].data.keyframe_insert('energy',frame=f)

pr=S.light('经文余光','AREA',(-3.42,3.30,1.58),2.2,(1,.45,.12),.30,look=(-3.44,3.58,1.32))
for f,v in((1,2.2),(40,1.5),(95,.35),(150,.0)):pr.data.energy=v;pr.data.keyframe_insert('energy',frame=f)

RP={o.name:o.data for o in P139._load('rosary').all_objects};RM=[RP[k] for k in sorted(RP) if k.startswith('BEAD_')];cord=M['ROSARY_CORD'];RB=.0046;_bi=[0]
def tube(Q,name,rad,m_,cyc=False,par=None):
    cu=bpy.data.curves.new(name,'CURVE');cu.dimensions='3D';cu.bevel_depth=rad;cu.bevel_resolution=1;sp=cu.splines.new('POLY');sp.points.add(len(Q)-1);sp.use_cyclic_u=cyc
    for q,p in zip(sp.points,Q):q.co=(*p,1)
    cu.materials.append(m_);o=O.new(name,cu);sc.collection.objects.link(o);o.parent=par;return o
def at_bead(p,par=None,big=1.,t=(0,0,1)):
    _bi[0]+=1;o=O.new('念珠',RM[(_bi[0]*5)%len(RM)]);sc.collection.objects.link(o);o.location=p;o.scale=(big,)*3;o.parent=par;o.rotation_mode='QUATERNION';o.rotation_quaternion=Vector(t).to_track_quat('Z','Y')@__import__('mathutils').Quaternion((0,0,1),_bi[0]*2.4);return o
le=O['LID_FOOT_SHELL'].evaluated_get(dg);LM=le.matrix_world;LI=LM.inverted()
def lid(x,y):
    h=le.ray_cast(LI@Vector((x,y,2.5)),LI.to_3x3()@Vector((0,0,-1)));return (LM@h[1],(LM.to_3x3()@h[2]).normalized()) if h[0] else (Vector((x,y,1.255)),Vector((0,0,1)))

from mathutils import Matrix,Euler
EDGE=Vector((XC,3.7045,1.247));RB_=random.Random(77)
def plies(Q,name,r_=.00042,pitch=.003):
    """render script"""
    L=[0.]
    for a,b in zip(Q,Q[1:]):L.append(L[-1]+(b-a).length)
    n=int(L[-1]/.0003);fr_=[];k=0
    for i in range(n+1):
        d=L[-1]*i/n
        while k<len(L)-2 and L[k+1]<d:k+=1
        u=(d-L[k])/max(1e-9,L[k+1]-L[k]);t=(Q[k+1]-Q[k]).normalized();sd=t.cross(Vector((0,0,1))).normalized();fr_.append((Q[k].lerp(Q[k+1],u),sd,sd.cross(t),d,t))
    for k in range(3):tube([p+a*r_*1.08*math.cos(2*math.pi*(d/pitch+k/3))+b*r_*1.08*math.sin(2*math.pi*(d/pitch+k/3)) for p,a,b,d,t in fr_],name,r_,cord)
    cu=bpy.data.curves.new(name+'毛','CURVE');cu.dimensions='3D';cu.bevel_depth=.00002;cu.bevel_resolution=0;q_=random.Random(len(Q)+n)
    for _ in range(int(L[-1]/.0011)):
        p,a,b,d,t=q_.choice(fr_);v=(a*q_.gauss(0,1)+b*abs(q_.gauss(0,1))+t*q_.gauss(0,.8)).normalized();ln=q_.uniform(.0006,.0026);c=(a*q_.gauss(0,1)+t*q_.gauss(0,1))*.4;sp=cu.splines.new('POLY');sp.points.add(3)
        for i in range(4):u=i/3;sp.points[i].co=(*(p+v*(.0005+ln*u)+c*ln*u*u),1)
    cu.materials.append(M['ROSARY_FIBRE']);o=O.new(name+'毛',cu);sc.collection.objects.link(o)
CA=((-3.578,3.668),(-3.603,3.615),(-3.592,3.555),(-3.545,3.505),(-3.503,3.452),(-3.512,3.390),(-3.560,3.330),(-3.556,3.255),(-3.500,3.160),(-3.440,3.050))
CB=((-3.548,3.655),(-3.512,3.600),(-3.450,3.560),(-3.372,3.545),(-3.300,3.490),(-3.262,3.405),(-3.290,3.310),(-3.270,3.200),(-3.330,3.090),(-3.440,3.050))
def strand(c):
    c=[(XC,3.7045)]+list(c);N=len(c);Q=[EDGE.copy()]
    for i in range(N-1):
        P4=[Vector(c[max(0,min(N-1,i+k))]) for k in(-1,0,1,2)];a,b,e,d=P4
        for k in range(24):
            t=k/24;q=.5*((2*b)+(e-a)*t+(2*a-5*b+4*e-d)*t*t+(3*b-a-3*e+d)*t**3)
            if q.y<3.697:p,n=lid(q.x,q.y);Q.append(p+n*RB)
    L=[0.]
    for a,b in zip(Q,Q[1:]):L.append(L[-1]+(b-a).length)
    return Q,L
def at(st,d):
    Q,L=st;i=max(0,min(len(Q)-2,next((k for k in range(len(L)-1) if L[k+1]>=d),len(Q)-2)));u=(d-L[i])/(L[i+1]-L[i]);return Q[i].lerp(Q[i+1],u),(Q[i+1]-Q[i]).normalized()
def rest(me,st,d):
    p,t=at(st,d);q_=RB_;o=O.new('念珠',q_.choice(RM));sc.collection.objects.link(o);o.rotation_mode='QUATERNION';o.scale=(me*q_.uniform(.965,1.03),)*2+(me*q_.uniform(.95,1.02),);o.location=p;o.rotation_quaternion=t.to_track_quat('Z','Y')@Euler((0,0,q_.uniform(0,6.28))).to_quaternion()
SA,SB=strand(CA),strand(CB);plies(SA[0],'念珠绳');plies(SB[0],'念珠绳');step=.0126;GAP=.034;d=.013;pos=[]
for i in range(12):
    big=(i==7);d+=.012 if big else 0;pos.append((d+RB_.uniform(-.0011,.0011),big));d+=step+(.012 if big else 0)
for d0,big in pos:rest(1.28 if big else 1.,SA,d0+GAP-.0006)
def fill(st,d,k,skip=None):
    while d<st[1][-1]-.01:
        big=(k%11==10);d+=.012 if big else 0
        if not(skip and abs(d-skip)<.0085):rest(1.28 if big else 1.,st,d+RB_.uniform(-.0014,.0014))
        d+=step+(.012 if big else 0);k+=1
fill(SA,pos[-1][0]+step+GAP,8);KN=.118;fill(SB,.016,4,KN)
kp,kt=at(SB,KN);kn=lid(kp.x,kp.y)[1];kq=Matrix((kt,kn.cross(kt),kn)).transposed().to_quaternion()
def loc(v):return kp+kq@Vector(v)
tube([loc((.0021*math.sin(a),.0024*math.sin(2*a),-.0012+.0015*math.cos(3*a))) for a in[2*math.pi*i/48 for i in range(48)]],'绳结',.0008,cord,True)
tube([loc((.0006*math.sin(a*3),.0018*math.cos(a),-.001+.0017*math.sin(a))) for a in[2*math.pi*i/40 for i in range(40)]],'绳结',.00075,cord,True)
for sd in(1,-1):plies([loc((.0012*sd+.0032*sd*t,sd*(.002+.0095*t),-.0008+.0035*math.sin(t*2.6)-.0025*t*t)) for t in[i/12 for i in range(13)]],'线头',.0003,.002)
piv=O.new('念珠摆',None);sc.collection.objects.link(piv);piv.location=EDGE;piv.rotation_mode='XYZ'
ZB=-.232
hang=[tube([(0,0,0),(0,0,ZB)],'坠绳',.0009,cord,False,piv)]
md=O.new('MEDAL_08',RP['MEDAL']);sc.collection.objects.link(md);md.location=EDGE+Vector((0,.0015,.001));md.rotation_euler=(math.radians(-62),0,math.pi)
for z,b_ in((-.060,1.3),(-.094,1),(-.1032,1),(-.1124,1),(-.150,1.3),(-.196,1),(-.2052,1),(-.2144,1)):hang.append(at_bead((0,0,z),piv,b_))
cr=O.new('十字架',RP['CRUCIFIX']);sc.collection.objects.link(cr);cr.parent=piv;cr.rotation_euler=(math.pi/2,0,math.pi);cr.location=(0,.001,ZB-.002)
rg=O.new('十字架环',RP['CRUCIFIX_RING']);sc.collection.objects.link(rg);rg.parent=cr;rg.location=(0,.0016,0);hang+=[cr,rg]
for f in range(0,N+2):
    t=f/FPS;a=level(t)*.028 if t<TSTOP else 0.
    sw=a*math.sin(2*math.pi*.93*t)+pulse(t)*.012*math.sin(t*57)
    if t>=TSTOP:sw=.105*math.exp(-(t-TSTOP)/4.4)*math.sin(2*math.pi*.93*t)+.006*math.sin(2*math.pi*.93*t)
    tw=.10*math.exp(-max(0,t-TSTOP)/5)*math.sin(2*math.pi*.31*t+.6)
    piv.rotation_euler=(.004*math.sin(t*4.1),sw,tw);piv.keyframe_insert('rotation_euler',frame=f)
S.linear(piv)
rb=coll('投影子的十字架',hang)
for o_ in hang:
    nc.objects.link(o_)
for co in nc.collection_objects:co.light_linking.link_state='EXCLUDE'
for l in twin:l.light_linking.blocker_collection=rb
def near_snow(n_,f0):
    g=np.random.default_rng(3);v=g.uniform(.75,1.25,n_);X0=g.uniform(-4.55,-3.35,n_);Y0=g.uniform(3.98,5.35,n_);Z0=g.uniform(.3,1.9,n_)+v*g.uniform(-.2,(N-f0)/30+.2,n_);ph_=g.uniform(0,6.3,(n_,2));fr_=list(range(f0,N+6,5))
    me=bpy.data.meshes.new('近雪');me.from_pydata([(0,0,0)]*n_,[],[]);o=O.new('近雪',me);sc.collection.objects.link(o);a=me.attributes.new('rad','FLOAT','POINT');a.data.foreach_set('value',(g.uniform(.0008,.0026,n_)).astype('f4'))
    for i,f in enumerate(fr_):
        t=(f-f0)/30;w=np.stack([X0+.16*t+.035*np.sin(t*2.1+ph_[:,0]),Y0+.05*t+.03*np.sin(t*1.7+ph_[:,1]),Z0-v*t],1);kb=o.shape_key_add(name=f'n{i}',from_mix=False);kb.points.foreach_set('co',w.astype('f4').ravel());kb.interpolation='KEY_LINEAR'
    K_=me.shape_keys;K_.use_relative=False;e=[k.frame for k in K_.key_blocks];K_.eval_time=e[0];K_.keyframe_insert('eval_time',frame=f0);K_.eval_time=e[-1];K_.keyframe_insert('eval_time',frame=fr_[-1]);S.linear(K_)
    r=random.Random(9);b=bmesh.new()
    for i in range(7):
        q=bmesh.ops.create_icosphere(b,subdivisions=1,radius=r.uniform(.25,.55))['verts'];c_=Vector([r.uniform(-.6,.6) for _ in range(3)])
        for x_ in q:x_.co=Vector((x_.co.x*r.uniform(.6,1.3),x_.co.y,x_.co.z*r.uniform(.5,1.1)))+c_
    fm_=bpy.data.meshes.new('雪花团');b.to_mesh(fm_);b.free();fm_.materials.append(S.mat('近雪',(.86,.89,.94),.7,Subsurface_Weight=.4,Subsurface_Scale=.002));fo=O.new('雪花团',fm_);UC.objects.link(fo)
    G_=bpy.data.node_groups.new('nearsnow','GeometryNodeTree');G_.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');G_.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry');Q=G_.nodes;W=G_.links.new
    gi=Q.new('NodeGroupInput');go=Q.new('NodeGroupOutput');mp=Q.new('GeometryNodeMeshToPoints');ip=Q.new('GeometryNodeInstanceOnPoints');oi=Q.new('GeometryNodeObjectInfo');oi.inputs['Object'].default_value=fo;na=Q.new('GeometryNodeInputNamedAttribute');na.data_type='FLOAT';na.inputs['Name'].default_value='rad';rv=Q.new('FunctionNodeRandomValue');rv.data_type='FLOAT_VECTOR';[q for q in rv.inputs if q.enabled and q.name=='Max'][0].default_value=(6.3,6.3,6.3)
    W(gi.outputs[0],mp.inputs[0]);W(mp.outputs[0],ip.inputs['Points']);W(oi.outputs['Geometry'],ip.inputs['Instance']);W(na.outputs['Attribute'],ip.inputs['Scale']);W([q for q in rv.outputs if q.enabled][0],ip.inputs['Rotation']);W(ip.outputs[0],go.inputs[0]);o.modifiers.new('n','NODES').node_group=G_
    for f,h in((1,True),(f0+1,False)):o.hide_render=h;o.keyframe_insert('hide_render',frame=f)
    S.linear(o,True)
near_snow(2600,395)
T.speak('外婆','Wilson，这里面是两个人。',en='Wilson, aquí hay dos.',start=511,dur=81)

S.camera_path(cam,[dict(f=f,pos=p,look=l,lens=n_,roll=r) for f,p,l,n_,r in(
 (1,(-3.365,3.985,1.505),(-3.402,3.585,1.326),100,-1.5),
 (55,(-3.385,3.990,1.490),(-3.422,3.592,1.320),100,-1),
 (105,(-3.405,4.010,1.440),(-3.447,3.630,1.296),100,0),
 (155,(-3.425,4.070,1.320),(-3.475,3.692,1.220),100,1.2),
 (208,(-3.480,4.140,1.100),(-3.526,3.700,1.000),100,1.8),
 (252,(-3.450,4.115,.955),(-3.480,3.685,.895),100,1.4),
 (284,(-3.442,4.080,.905),(-3.466,3.694,.857),100,.8),
 (340,(-3.448,4.045,.895),(-3.464,3.694,.8535),100,.4),
 (392,(-3.462,4.070,.900),(-3.468,3.694,.857),100,.2),
 (440,(-3.590,4.300,.985),(-3.528,3.690,.930),94,0),
 (492,(-3.790,4.540,1.090),(-3.576,3.660,.987),85,0),
 (532,(-3.835,4.605,1.105),(-3.580,3.658,.992),85,0),
 (600,(-4.150,5.440,1.210),(-3.612,3.660,1.092),72,0))],hand=.55,seed=8)
for f,v in((1,.5),(110,.7),(160,.95),(392,.95),(470,.8),(600,.8)):sc.view_settings.exposure=v;sc.view_settings.keyframe_insert('exposure',frame=f)
look.wear(1.0,skip=('ROSARY','ROSE'))
look.haze(.006,box=((-5.2,3.2,.74),(-2.6,6.2,2.2)))
look.lowkey(key=['侧光','双影灯','黄灯反光','街雪映光','丰田黄','手机漏光','经文余光','灯_后厢'],fill=.22)
look.camera(cam,focus=[(1,(-3.402,3.585,1.324)),(55,(-3.422,3.592,1.320)),(105,(-3.447,3.640,1.293)),(155,(-3.475,3.694,1.225)),(208,(-3.512,3.704,1.020)),(252,(-3.480,3.685,.885)),(284,(-3.466,3.694,SEAM)),(395,(-3.466,3.694,SEAM)),(455,(-3.560,3.690,.985)),(600,(-3.565,3.680,.985))],depth=.085,frames=(1,N))
T.finish(cam)
