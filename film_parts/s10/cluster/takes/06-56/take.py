"""render script"""
import sys,os,bpy,math,random
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[HERE,os.path.join(HERE,'..','_06b'),os.path.join(HERE,'..','..','lib')]
import util as U, incar56 as I, text3d as T, look
import numpy as np
from mathutils import Vector,Matrix
from sum_timing import *
frames,_=U.setup(HERE); D=bpy.data.objects; SC=U.S(); SC.cycles.max_bounces=8; SC.cycles.diffuse_bounces=1; SC.cycles.glossy_bounces=3; SC.cycles.transmission_bounces=8; SC.cycles.transparent_max_bounces=32
U.hide('压车机','报废车','办公室','灯_办公室','大门','灯_大门','大道','灯_大道','散件')
K=np.load(os.path.join(HERE,'glass_ink.npz')); RX0,RX1,RS0,RS1=[float(q) for q in K['rect']]; ZT,ST=K['ZT'],K['ST']
z2s=lambda z: np.interp(z,ZT,ST); s2z=lambda s: np.interp(s,ST,ZT); IN=.005
def place(x,s,lift=0.):
    """render script"""
    x=np.atleast_1d(np.asarray(x,float)); z=s2z(np.atleast_1d(np.asarray(s,float))); gy=I._fit()['y']; e=1e-3; y=gy(x,z); yx=(gy(x+e,z)-gy(x-e,z))/2/e; yz=(gy(x,z+e)-gy(x,z-e))/2/e
    n=np.stack([yx,-np.ones_like(x),yz],-1); n/=np.linalg.norm(n,axis=1)[:,None]; up=np.stack([0*x,yz,np.ones_like(x)],-1); up/=np.linalg.norm(up,axis=1)[:,None]; up=up-n*(up*n).sum(1)[:,None]; up/=np.linalg.norm(up,axis=1)[:,None]
    return np.stack([x,y,z],-1)+n*(IN+lift),up,n

def image(name,a):
    """render script"""
    h,w=a.shape[:2]; im=bpy.data.images.new(name,w,h,alpha=False,float_buffer=True,is_data=True); b=np.ones((h,w,4),np.float32); b[...,:3]=a; im.pixels.foreach_set(b.ravel()); im.update(); im.pack(); return im
f8=lambda k: K[k].astype(np.float32)/255; f16=lambda k: K[k].astype(np.float32)/65535
def soft(a):
    b=a.copy(); b[1:-1,1:-1]=(4*a[1:-1,1:-1]+2*(a[:-2,1:-1]+a[2:,1:-1]+a[1:-1,:-2]+a[1:-1,2:])+a[:-2,:-2]+a[2:,2:]+a[:-2,2:]+a[2:,:-2])/16; return b
INK=image('算式',np.stack([soft(f8('V')),f16('ON'),f8('AC')],-1)); RUN=image('水路',np.stack([soft(f8('DV')),f16('DON'),0*f8('DV')],-1)); m_=f8('mist'); MIST=image('雾珠',np.stack([m_]*3,-1))
sh=I.sheet('风挡哈气',-IN); me=sh.data; co=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',co); co=co.reshape(-1,3)
at_=me.attributes.new('page','FLOAT_VECTOR','POINT'); at_.data.foreach_set('vector',np.stack([co[:,0],z2s(co[:,2]),0*co[:,0]],-1).astype(np.float32).ravel())
s=I.Sh('起雾的玻璃'); N,Lk=s.N,s.nt.links; t=s.clock(0,DUR)
an=N.new('ShaderNodeAttribute'); an.attribute_name='page'; PG=an.outputs['Vector']; sp=N.new('ShaderNodeSeparateXYZ'); Lk.new(PG,sp.inputs[0]); x,sl=sp.outputs[0],sp.outputs[1]
def vec(a,b,c=0.):
    n=N.new('ShaderNodeCombineXYZ'); s.set(n.inputs[0],a); s.set(n.inputs[1],b); s.set(n.inputs[2],c); return n.outputs[0]
def noise(v,scale,det=3.,rough=.55,dist=0.):
    n=N.new('ShaderNodeTexNoise'); Lk.new(v,n.inputs['Vector']); n.inputs['Scale'].default_value=scale; n.inputs['Detail'].default_value=det; n.inputs['Roughness'].default_value=rough; n.inputs['Distortion'].default_value=dist; return n.outputs[0]
def tex(im,v,ext='CLIP'):
    n=N.new('ShaderNodeTexImage'); n.image=im; n.extension=ext; n.interpolation='Linear' if ext=='CLIP' else 'Cubic'; Lk.new(v,n.inputs[0]); q=N.new('ShaderNodeSeparateColor'); Lk.new(n.outputs[0],q.inputs[0]); return q.outputs
def bump(h,dist,nrm=None):
    n=N.new('ShaderNodeBump'); n.inputs['Distance'].default_value=dist; n.inputs['Strength'].default_value=1.; s.set(n.inputs['Height'],h)
    if nrm is not None: Lk.new(nrm,n.inputs['Normal'])
    return n.outputs[0]
def mix(f,a,b):
    n=N.new('ShaderNodeMixShader'); s.set(n.inputs[0],f); Lk.new(a,n.inputs[1]); Lk.new(b,n.inputs[2]); return n.outputs[0]
EYE_N=N.new('ShaderNodeNewGeometry').outputs['Incoming']
def lens(rough,col,ior,nrm):
    n=N.new('ShaderNodeBsdfRefraction'); n.inputs['IOR'].default_value=ior; n.inputs['Roughness'].default_value=rough; n.inputs['Color'].default_value=(*col,1); Lk.new(nrm,n.inputs['Normal']); return n.outputs[0]
page=vec(s.mul(s.sub(x,RX0),1/(RX1-RX0)),s.mul(s.sub(sl,RS0),1/(RS1-RS0)))
near,on,across=tex(INK,page)[:3]; rnear,ron=tex(RUN,page)[:2]; on=s.mul(on,40.); ron=s.mul(ron,40.); across=s.sub(s.mul(across,2.),1.)

md=tex(MIST,vec(s.mul(x,1/.040),s.mul(sl,1/.040)),'REPEAT')[0]; mv=N.new('ShaderNodeVectorRotate'); mv.rotation_type='Z_AXIS'; mv.inputs['Angle'].default_value=.71; Lk.new(vec(s.mul(x,1/.067),s.mul(sl,1/.067)),mv.inputs['Vector']); mc=tex(MIST,mv.outputs[0],'REPEAT')[0]
coarse=s.ss(noise(PG,14.,3.),.42,.62); drops=s.add(s.mul(md,s.sub(1.,s.mul(coarse,.55))),s.mul(mc,s.mul(coarse,.95)))

edge=s.add(s.mul(noise(PG,5.,5.,.6,.6),.32),s.mul(noise(PG,38.,3.),.07))
def puff(cx,cs,keys):
    r=s.f('SQRT',s.add(s.f('POWER',s.sub(x,cx),2.),s.f('POWER',s.mul(s.sub(sl,cs),.80),2.))); k=s.val(keys,'BEZIER'); return s.ss(s.sub(s.add(r,edge),.19),s.sub(k,.16),k,1.,0.)
F=s.max(puff(.30,.42,[(0,.24),(.5,.25),(2.7,.40),(3.6,.52),(7,.85),(DUR,1.1)]),puff(-.38,.34,[(0,.22),(3.2,.25),(4.7,.40),(8,.8),(DUR,1.1)])); F=s.max(F,s.mul(s.ss(s.add(sl,s.mul(edge,.4)),.05,.30,1.,0.),.8))
arc=s.f('SQRT',s.add(s.f('POWER',s.sub(x,.62),2.),s.f('POWER',s.add(sl,.18),2.))); sweep=noise(vec(s.mul(arc,46.),s.mul(noise(PG,2.,2.),1.6)),1.,4.,.7); old=s.mul(s.ss(sweep,.52,.72),s.ss(noise(PG,3.1,3.),.40,.62))
dens=s.mul(F,s.mul(s.val([(0,.62),(2.8,.80),(4.2,.93),(DUR,.97)]),s.sub(s.ss(noise(PG,8.,5.),.22,.72,.86,1.03),s.mul(old,.26))))

age=s.sub(t,on); live=s.ss(age,0.,.035); ragged=s.add(near,s.add(s.mul(s.sub(drops,.35),.085),s.mul(s.sub(noise(PG,420.,2.),.5),.07))); wrote=s.mul(s.ss(ragged,.465,.535),live)
grain=noise(vec(s.mul(across,2.7),s.mul(on,2.6)),1.,4.,.62); streak=s.ss(grain,.50,.70); heel=s.mul(s.ss(s.f('ABSOLUTE',across),.62,.98),.30)
TAPX,TAPS=.4750,.3986; print_=s.f('SQRT',s.add(s.f('POWER',s.sub(x,TAPX),2.),s.f('POWER',s.sub(sl,TAPS),2.)))
thin=s.add(s.mul(s.ss(noise(PG,62.,3.),.40,.66),.24),s.mul(s.mul(s.ss(print_,.0085,.0105,1.,0.),s.ss(noise(PG,900.,2.),.36,.62)),.55))
left=s.add(s.add(s.add(.07,thin),s.mul(streak,.22)),s.add(s.mul(heel,s.ss(grain,.35,.6)),s.mul(s.ss(age,2.5,11.),.13)))
rage=s.sub(t,ron); ran=s.mul(s.ss(s.add(rnear,s.mul(s.sub(noise(PG,600.,1.),.5),.10)),.46,.54),s.ss(rage,-.01,.02)); rleft=s.mul(s.ss(rage,.8,7.),.34)
clear=s.max(s.mul(wrote,s.inv(left)),s.mul(ran,s.inv(rleft)))
rim=s.mul(s.mul(s.ss(ragged,.33,.45),s.ss(ragged,.46,.52,1.,0.)),live)
cover=s.f('MULTIPLY',s.f('MINIMUM',1.,s.add(dens,s.mul(rim,.34))),s.inv(clear),clamp=True)

W1,W2=(.90,.95,1.),(.86,.93,1.); ml=N.new('ShaderNodeBsdfTranslucent'); ml.inputs[0].default_value=(.78,.86,.93,1); df=N.new('ShaderNodeBsdfDiffuse'); df.inputs[0].default_value=(.78,.86,.93,1); sn=bump(drops,.00035)
for q in (ml,df): Lk.new(sn,q.inputs['Normal'])
glow=mix(.42,lens(.34,W1,1.33,EYE_N),lens(.80,W2,1.33,EYE_N)); fog_=mix(.13,mix(s.mul(s.ss(drops,.10,.55),.55),glow,lens(.10,W1,1.33,bump(drops,.00050,EYE_N))),mix(.22,ml.outputs[0],df.outputs[0]))

hwave=s.add(s.mul(s.mul(grain,wrote),.10),s.mul(s.ss(rnear,.42,1.),ran)); wet=lens(.012,(.96,.98,1.),1.33,bump(hwave,.00022,EYE_N))
gl=N.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value=.09; Lk.new(bump(s.add(hwave,s.mul(rim,.5)),.0004),gl.inputs['Normal']); fr=N.new('ShaderNodeFresnel'); fr.inputs['IOR'].default_value=1.33
tr=N.new('ShaderNodeBsdfTransparent'); clean=mix(s.max(wrote,ran),tr.outputs[0],mix(s.mul(fr.outputs[0],.8),wet,gl.outputs[0]))
Lk.new(mix(cover,clean,fog_),s.out.inputs[0]); s.m.use_backface_culling=False; me.materials.append(s.m)

wm=bpy.data.materials.new('哈气水珠'); wm.use_nodes=True; wn=wm.node_tree; wn.nodes.clear(); wo=wn.nodes.new('ShaderNodeOutputMaterial'); wg=wn.nodes.new('ShaderNodeBsdfGlass'); wg.inputs['IOR'].default_value=1.33; wg.inputs['Roughness'].default_value=0.; wg.inputs['Color'].default_value=(.97,.985,1,1); wn.links.new(wg.outputs[0],wo.inputs[0])
def drop_mesh(name,h,seed,wob,tail=0.,na=22,nb=8):
    """render script"""
    r=random.Random(seed); ph=[r.uniform(0,6.28) for _ in range(4)]; am=[wob*r.uniform(.4,1)/(k+1) for k in range(4)]; RR=(1+h*h)/(2*h); a1=math.asin(min(1,1/RR)); vs=[(0,0,h)]; fs=[]
    for j in range(1,nb+1):
        th=a1*j/nb; rad=RR*math.sin(th); z=RR*math.cos(th)-(RR-h); q=j/nb
        for i in range(na):
            a=6.28319*i/na; k=1+q*sum(m*math.cos((n+2)*a+p) for n,(m,p) in enumerate(zip(am,ph))); X,Y=rad*k*math.cos(a),rad*k*math.sin(a); u=max(0,Y); vs.append((X*(1-.52*tail*u*u/(1+u)),Y*(1+tail*1.5*u)-.10*tail,z*(1-.55*tail*min(1,u))))
    fs+=[(0,1+i,1+(i+1)%na) for i in range(na)]
    for j in range(nb-1): fs+=[(1+j*na+i,1+(j+1)*na+i,1+(j+1)*na+(i+1)%na,1+j*na+(i+1)%na) for i in range(na)]
    fs.append(tuple(1+(nb-1)*na+i for i in reversed(range(na)))); m=bpy.data.meshes.new(name); m.from_pydata(vs,[],fs); m.polygons.foreach_set('use_smooth',[True]*(len(fs)-1)+[False]); m.materials.append(wm); return m
kinds=bpy.data.collections.new('水珠样子')
for i in range(8): kinds.objects.link(D.new('水珠_%d'%i,drop_mesh('水珠_%d'%i,(.92,.80,.74,.86,.68,.78,.95,.64)[i],i,(.05,.10,.16,.08,.22,.14,.06,.28)[i],na=16 if i%2 else 20,nb=6)))
for i in range(3): kinds.objects.link(D.new('水珠_%d'%(8+i),drop_mesh('水珠_%d'%(8+i),(.80,.88,.74)[i],60+i,.10,(.35,.5,.65)[i])))
def euler(up,n,spin):
    out=np.empty((len(up),3),np.float32); X=np.cross(up,n)
    for i in range(len(up)): out[i]=(Matrix(np.stack([X[i],up[i],n[i]],1).tolist())@Matrix.Rotation(float(spin[i]),3,'Z')).to_euler()
    return out
B=K['beads']; B=B[(B[:,0]>RX0)&(B[:,1]<RS1-.002)]; P,up,nn=place(B[:,0],B[:,1],-.00004); rg=np.random.default_rng(5)
pm=bpy.data.meshes.new('水珠点'); pm.from_pydata(P.tolist(),[],[])
def att(n,ty,a,f='value'): pm.attributes.new(n,ty,'POINT').data.foreach_set(f,np.ascontiguousarray(a).ravel())
for n_,c_ in (('r',2),('t0',3),('t1',4)): att(n_,'FLOAT',B[:,c_].astype(np.float32))
att('rot','FLOAT_VECTOR',euler(up,nn,np.where(B[:,2]>.0007,rg.uniform(-.12,.12,len(B)),rg.uniform(0,6.28,len(B)))),'vector'); att('kind','INT',np.where(B[:,2]>.0007,rg.integers(8,11,len(B)),rg.integers(0,8,len(B))).astype(np.int32))
def sprout(pm,kinds,name):
    po=D.new(name,pm); SC.collection.objects.link(po); ng=bpy.data.node_groups.new(name,'GeometryNodeTree')
    for w_ in ('INPUT','OUTPUT'): ng.interface.new_socket('Geometry',in_out=w_,socket_type='NodeSocketGeometry')
    g=ng.nodes; gk=ng.links; gi,go=g.new('NodeGroupInput'),g.new('NodeGroupOutput'); tm=g.new('GeometryNodeInputSceneTime')
    def ga(n,ty='FLOAT'): q=g.new('GeometryNodeInputNamedAttribute'); q.data_type=ty; q.inputs['Name'].default_value=n; return q.outputs[0]
    def gm(op,a,b):
        q=g.new('ShaderNodeMath'); q.operation=op
        for i,v in enumerate((a,b)):
            if isinstance(v,bpy.types.NodeSocket): gk.new(v,q.inputs[i])
            else: q.inputs[i].default_value=v
        return q.outputs[0]
    now=gm('SUBTRACT',tm.outputs['Seconds'],1/30); ag=gm('SUBTRACT',now,ga('t0')); up_=g.new('ShaderNodeMapRange'); up_.interpolation_type='SMOOTHSTEP'; gk.new(ag,up_.inputs[0])
    for i,v in enumerate((0.,.6,.40,1.)): up_.inputs[i+1].default_value=v
    alive=gm('MULTIPLY',gm('GREATER_THAN',ag,0.),gm('LESS_THAN',now,ga('t1'))); ci=g.new('GeometryNodeCollectionInfo'); ci.inputs['Collection'].default_value=kinds; ci.inputs['Separate Children'].default_value=True; ci.inputs['Reset Children'].default_value=True
    ip=g.new('GeometryNodeInstanceOnPoints'); m2p=g.new('GeometryNodeMeshToPoints'); gk.new(gi.outputs[0],m2p.inputs['Mesh']); ip.inputs['Pick Instance'].default_value=True
    for a_,b_ in ((m2p.outputs[0],'Points'),(alive,'Selection'),(ci.outputs[0],'Instance'),(ga('kind','INT'),'Instance Index'),(ga('rot','FLOAT_VECTOR'),'Rotation'),(gm('MULTIPLY',ga('r'),up_.outputs[0]),'Scale')): gk.new(a_,ip.inputs[b_])
    gk.new(ip.outputs[0],go.inputs[0]); po.modifiers.new('水珠','NODES').node_group=ng; I.adopt(po,I.body())
sprout(pm,kinds,'水珠')

flat=bpy.data.collections.new('外面的水珠样子')
for i in range(8): flat.objects.link(D.new('外珠_%d'%i,drop_mesh('外珠_%d'%i,(.20,.26,.18,.30,.22,.16,.24,.20)[i],20+i,(.10,.18,.08,.24,.14,.20,.12,.28)[i],na=24,nb=8)))
n_=110; P,up,nn=place(rg.uniform(-.55,.66,n_),rg.uniform(.06,RS1-.05,n_)); P=P-nn*(IN+.0002); pm=bpy.data.meshes.new('外珠点'); pm.from_pydata(P.tolist(),[],[])
for a_,v_ in (('r',np.clip(rg.lognormal(math.log(.0006),.5,n_),.0003,.0019)),('t0',np.full(n_,-9.)),('t1',np.full(n_,99.))): att(a_,'FLOAT',v_.astype(np.float32))
att('rot','FLOAT_VECTOR',euler(up,-nn,rg.uniform(0,6.28,n_)),'vector'); att('kind','INT',rg.integers(0,8,n_).astype(np.int32)); sprout(pm,flat,'外珠')

RN=K['runs']; HEAD=[drop_mesh('水头_%d'%i,.82,40+i,.07,.75+.15*i) for i in range(3)]; bpy.context.view_layer.update(); BM=I.body().matrix_world.inverted()
for i in np.unique(RN[:,0]).astype(int):
    k=RN[RN[:,0]==i]; n=len(k)
    if n<3: continue
    o=D.new('水头',HEAD[i%3]); SC.collection.objects.link(o); P,up,nn=place(k[:,2],k[:,3],-.00004); o.parent=I.body(); o.matrix_parent_inverse=BM; o.rotation_euler=euler(up[:1],nn[:1],[0.])[0]
    f=1+k[:,1]*30; st=1+np.clip(k[:,5]/.09,0,1)*.55
    for path,arr in (('location',P),('scale',np.stack([k[:,4]*1.12,k[:,4]*st*1.12,k[:,4]*1.12],-1))):
        o.keyframe_insert(path,frame=float(f[0]))
        for c in U.curves(o,path):
            c.keyframe_points.add(n-1); q=np.empty(2*n,np.float32); q[0::2]=f; q[1::2]=arr[:,c.array_index]; c.keyframe_points.foreach_set('co',q); c.keyframe_points.foreach_set('interpolation',[1]*n); c.update()
    U.key(o,'hide_render',[(0,True),(float(k[0,1]),False)]+([(float(k[0,6])+.02,True)] if k[0,6]<50 else []),'CONSTANT')

KEY=42.; COLD,SOD=(.74,.90,1.),(1.,.40,.09); PT=[(0,0)]; P4=[(-1.1,0),(-.35,.15),(.4,.12),(1.15,0)]

rl=random.Random(7); BOOM=[(-19+2.62*i+rl.uniform(-.5,.5),15.5+1.08*i+rl.uniform(-.35,.35),92,COLD,20.*rl.choice((.35,.7,1.,1.3)),.34,PT) for i in range(16) if i not in (4,7,8,11)]
WARM=(1.,.45,.12); LAMPS=BOOM+[(3.6,21.2,70,WARM,85.,.33,[(-2.1,.4),(-.8,-.3),(.6,.5),(2.,-.1),(.1,-1.5)]),(-27,15,80,SOD,45.,.34,P4),(-52,20,70,SOD,60.,.30,P4),(27,14,100,SOD,40.,.36,P4),(8.6,29.6,88,(1.,.035,.015),70.,.30,PT),(-9.6,31.,104,(1.,.035,.015),45.,.30,PT)]

rf=random.Random(56); LAMPS+=[(rf.uniform(-24,26),rf.uniform(14,37),rf.uniform(110,170),rf.choice((SOD,COLD,COLD,COLD)),rf.uniform(1.5,5.),.42,PT) for _ in range(115)]
for n_ in ('L_刚落的雪粒','L_水珠'):
    if n_ in D: D[n_].hide_render=True

def haze():
    m=bpy.data.meshes.new('港口天光'); m.from_pydata([(-260,190,-20),(260,190,-20),(260,190,220),(-260,190,220)],[],[(0,1,2,3)]); q=bpy.data.materials.new('港口天光'); q.use_nodes=True; nt=q.node_tree; nt.nodes.clear(); A=nt.nodes.new; o_=A('ShaderNodeOutputMaterial'); e=A('ShaderNodeEmission'); tc=A('ShaderNodeTexCoord'); se=A('ShaderNodeSeparateXYZ'); ra=A('ShaderNodeValToRGB'); mr=A('ShaderNodeMapRange'); nz=A('ShaderNodeTexNoise'); ad=A('ShaderNodeMath'); ad.operation='MULTIPLY_ADD'; ad.inputs[1].default_value=60.; nz.inputs['Scale'].default_value=.012; nz.inputs['Detail'].default_value=4.
    L=nt.links.new; L(tc.outputs['Object'],se.inputs[0]); L(tc.outputs['Object'],nz.inputs['Vector']); L(nz.outputs[0],ad.inputs[0]); L(se.outputs[2],ad.inputs[2]); L(ad.outputs[0],mr.inputs[0]); mr.inputs[1].default_value=20.; mr.inputs[2].default_value=190.; L(mr.outputs[0],ra.inputs[0]); c=ra.color_ramp; c.elements[0].color=(.050,.052,.060,1); c.elements[1].color=(.003,.007,.014,1); k=c.elements.new(.38); k.color=(.013,.019,.029,1); L(ra.outputs[0],e.inputs[0]); e.inputs[1].default_value=SKY; L(e.outputs[0],o_.inputs[0]); m.materials.append(q); o=D.new('港口天光',m); SC.collection.objects.link(o)
SKY=1.5; haze()
look.lowkey(key=(),fill=.03)
def lamp(p,cl,col,strength,r):
    v=[]; f_=[]
    for (dx,dz) in cl: f_.append(tuple(range(len(v),len(v)+12))); v+=[(dx+r*math.cos(.5236*i),0,dz+r*math.sin(.5236*i)) for i in range(12)]
    m=bpy.data.meshes.new('远灯'); m.from_pydata(v,[],f_); q=bpy.data.materials.new('远灯'); q.use_nodes=True; nt=q.node_tree; nt.nodes.clear(); a=nt.nodes.new('ShaderNodeOutputMaterial'); b=nt.nodes.new('ShaderNodeEmission'); b.inputs[0].default_value=(*col,1); b.inputs[1].default_value=strength; nt.links.new(b.outputs[0],a.inputs[0]); m.materials.append(q); o=D.new('远灯',m); SC.collection.objects.link(o); o.location=p
for az,el,dist,col,st,r,cl in LAMPS:
    a,e=math.radians(az),math.radians(el); lamp((.3+dist*math.sin(a)*math.cos(e),.9+dist*math.cos(a)*math.cos(e),1.1+dist*math.sin(e)),cl,col,st,r)
U.light((6.6,5.2,5.2),KEY,COLD,.30,'AREA',(.32,1.4,1.25),'主光'); U.light((-3.2,6.5,2.6),KEY*.08,(1.,.47,.16),.25,'AREA',(.0,1.4,1.2),'钠灯')

SINK=.020
def step(q,a,d,w): return 0. if q<=0 else a*(1-math.exp(-d*q)*(math.cos(w*q)+d/w*math.sin(w*q)))
heave=lambda q: step(q-LEAN,.004,2.6,7.)+step(q-SIT,-SINK,2.6,10.2)
pitch=lambda q: step(q-LEAN,.10,2.4,6.)+step(q-SIT,-.22,2.4,9.4)
I.control('车身起伏',[(f/30,heave(f/30)) for f in range(0,frames+1)],'LINEAR'); I.control('车身俯仰',[(f/30,pitch(f/30)) for f in range(0,frames+1)],'LINEAR')
I.cabin_lights([(0,0)],[(0,0)]); I.rosary([(LEAN,'x',2.),(SIT,'x',11),(SIT+.05,'y',5),(TAP,'x',1.2)],DUR); I.port(*I.PORT,[(0,I.LANDED),(DUR+1,I.LANDED)])

def sub(who,zh,en,a,b): T.speak(who,zh,en=en,start=round(U.fr(a)),dur=round((b-a)*30))
sub('他','那一款棺材，空着有多重？','How much does that model weigh, empty?',.35,3.05)
sub('Richie','300磅？','Three hundred pounds?',3.35,5.0)
sub('他','Bonfiglio 先生110磅。','Mr. Bonfiglio weighed a hundred and ten.',5.25,7.35)
sub('他','一共410磅，六个人抬。',"That's four hundred and ten pounds. Six men.",7.7,9.7)
sub('他','一个人才68磅，31公斤，不该抬不动。','Sixty-eight pounds a man. That should not be too heavy.',10.9,13.95)

def pgp(u,v):
    c,q=math.cos(math.radians(EL)),math.sin(math.radians(EL)); d=np.array((u,c-v*q,q+v*c)); lo,hi=.1,1.2
    for _ in range(30):
        k=(lo+hi)/2; p=np.array(EYE)+d*k
        if p[1]<I.glass_y(p[0],p[2]): lo=k
        else: hi=k
    return tuple(float(v_) for v_ in p)
cam=U.camera([
 (0,(-.56,.88,1.090),(-.42,1.50,1.175),50,(-.40,1.50,1.18)),
 (1.6,(-.35,.885,1.083),(-.19,1.46,1.205),50,(-.18,1.46,1.21)),
 (3.0,(-.02,.90,1.074),(.10,1.40,1.272),50,(.12,1.39,1.28)),
 (4.2,(.140,.910,1.066),pgp(-.135,.085),52,pgp(-.12,.10)),
 (5.4,(.170,.900,1.063),pgp(-.115,.070),52,pgp(-.10,.10)),
 (6.8,(.200,.905,1.060),pgp(-.115,.045),51,pgp(-.12,.03)),
 (8.6,(.236,.915,1.058),pgp(-.095,.022),50,pgp(-.12,-.05)),
 (10.2,(.265,.925,1.056),pgp(-.040,.014),49,pgp(-.02,-.05)),
 (11.6,(.300,.925,1.055),pgp(.000,.014),49,pgp(.10,-.055)),
 (12.4,(.310,.930,1.056),pgp(.012,.010),49.5,pgp(.16,-.05)),
 (14,(.335,.955,1.062),pgp(.050,-.012),53,pgp(.17,-.05))],frames,shake=.25,fstop=5.6,seed=16)
for f in range(1,frames+2): cam.delta_location=(0,0,.8*heave((f-1)/30-.05)); cam.keyframe_insert('delta_location',frame=f)
look.wear(.8,only=[m.name for m in bpy.data.materials if m.name.startswith('LI_')])
T.finish(cam)
