"""render script"""
import sys,os; sys.dont_write_bytecode=True; HERE=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,os.path.abspath(os.path.join(HERE,'../../lib')))
from s02 import *; from s02 import _spline; import look, footprints as FP
from mathutils import Quaternion; from mathutils.bvhtree import BVHTree
import bmesh, numpy as np, s02_handle as HD, hero
S,N=begin('02-02',1.4); S.view_settings.look='AgX - Medium High Contrast'
sec=lambda f:(f-1)/30
def nz(t,k,s=1.0): return noise.noise((t*s,k*7.3,2.2))
def smooth(a,b,x): x=max(0,min(1,(x-a)/(b-a))); return x*x*(3-2*x)
def light(name,kind,energy,color,size,loc,parent=None,aim=None):
    l=D.lights.new(name,kind); l.energy=energy; l.color=color; o=link(D.objects.new(name,l)); o.location=loc; o.visible_camera=False
    if kind=='AREA': l.size=size
    else: l.shadow_soft_size=size
    if aim: o.rotation_euler=(Vector(aim)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    if parent: hang(o,parent)
    return o
def hang(o,parent): o.parent=parent; o.matrix_parent_inverse=parent.matrix_world.inverted(); return o
def tree(m): return m.node_tree,next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
def nd(t,kind,links=(),**inp):
    n=t.nodes.new('ShaderNode'+kind)
    for k,v in inp.items(): n.inputs[k.replace('_',' ')].default_value=v
    for a,b in links: t.links.new(a,n.inputs[b])
    return n
def mrange(t,x,a,b,c,d): n=nd(t,'MapRange',[(x,0)]); [setattr(n.inputs[i+1],'default_value',v) for i,v in enumerate((a,b,c,d))]; n.interpolation_type='SMOOTHSTEP'; return n.outputs[0]
def mth(t,op,a,b,clamp=False):
    n=t.nodes.new('ShaderNodeMath'); n.operation=op; n.use_clamp=clamp
    for i,v in enumerate((a,b)):
        if isinstance(v,(int,float)): n.inputs[i].default_value=v
        else: t.links.new(v,n.inputs[i])
    return n.outputs[0]
def mixc(t,f,a,b):
    n=t.nodes.new('ShaderNodeMix'); n.data_type='RGBA'; t.links.new(f,n.inputs[0])
    for i,v in((6,a),(7,b)):
        if isinstance(v,tuple): n.inputs[i].default_value=(*v,1)
        else: t.links.new(v,n.inputs[i])
    return n.outputs[2]
dg0=bpy.context.evaluated_depsgraph_get()

def meshobj(name,V_,F_,m,parent=None,smooth_=True):
    me=D.meshes.new(name); me.from_pydata([tuple(v) for v in V_],[],F_); me.materials.append(m);
    if smooth_: me.shade_smooth()
    o=link(D.objects.new(name,me)); return hang(o,parent) if parent else o

CARS=[('benz',  (1.80,),      1.0, 30),
      ('esc2',  (5.50,5.93),  1.7, 30),
      ('esc',   (9.00,),      1.2, 32),
      ('hearse',(12.15,),      .6, 28)]
old=D.objects['HEARSE_ROOT']
for o in [*old.children_recursive,old]: D.objects.remove(o)
HB=link(D.objects.new('HEARSE_SEAT',None)); HP=hero.add('hearse',at=(0,.70,0),rotz=180,parent=HB); HP['HEARSE_ROOT']['salt']=.35; HP['HEARSE_ROOT']['wet']=.7; HP['HEARSE_ROOT']['dust']=.10
bpy.context.view_layer.update()
H=[(HD.place(c[0]) if c[0]!='hearse' else HD.place('hearse',root=HB,door=HP['DOOR_FL'],at=(.930,.2055,.985))).eye.copy() for c in CARS]
for m in D.materials:
    if m.name.startswith('HD_paint'):
        t,b=tree(m); l=b.inputs['Base Color'].links
        if l: t.links.new(mixc(t,mth(t,'ADD',0.62,0.0),l[0].from_socket,(0,0,0)),b.inputs['Base Color'])
for i,(nm,pulls,rock,w) in enumerate(CARS):
    HD.pull(nm,0,[int(round(q*30))+1 for q in pulls],deg=14,rock=rock,open=(i==3),angle=13,lamp=1.7); hp=H[i]
    sd=1 if i<3 else -1
    light(f'KEY{i}','AREA',w,(1,.72,.45),.18,(hp.x+.52,hp.y+2.05*sd,hp.z+.70),None,(hp.x,hp.y,hp.z-.04))
    if i<3: light(f'KEYLOW{i}','AREA',34,(1,.72,.45),.18,(3.6,hp.y-6.0,1.15),None,(1.7,hp.y-3.0,0))
    if i in(1,2): light(f'KEYNOSE{i}','AREA',9,(1,.72,.45),.25,(2.7,hp.y-3.6,1.2),None,(.95,hp.y-1.6,.60))
sky=light('KEYSKY','AREA',95,(.42,.62,1),5,(6.5,9,6.5),None,(1,9,.5)); sky.data.shape='RECTANGLE'; sky.data.size=3; sky.data.size_y=34; sky.rotation_euler=(0,math.radians(42),0)

Rb=random.Random(77); sets=[[],[],[],[]]
for row in range(9):
    x=12.2+.5*Rb.random(); base=.25+row*.42; y=-9.0
    while y<27: y+=Rb.uniform(.22,.42); sets[Rb.choice((0,0,0,1,2,3))].append((x+Rb.uniform(-.1,.1),y,base-.22*math.sin(math.pi*((y*.31+row*.4)%1))+Rb.uniform(-.03,.03)))
for c,pts in zip(((1,.55,.20),(1,.06,.03),(.05,.55,.12),(.06,.16,1)),sets):
    bm=bmesh.new()
    for p in pts: bmesh.ops.create_icosphere(bm,subdivisions=1,radius=.026,matrix=Matrix.Translation(p))
    me=D.meshes.new('BULBS'); bm.to_mesh(me); bm.free(); m=mat('S02_bulb',(0,0,0),.5,emit=c,power=42); me.materials.append(m); o=link(D.objects.new('BULBS',me)); o.visible_camera=o.visible_diffuse=o.visible_shadow=False
for y,z,w,h in((22.5,1.6,.9,1.3),(11.8,1.5,.8,1.2),(5.2,1.7,1.0,1.3),(-3.0,1.4,.8,1.2)):
    o=meshobj('WINDOW',[(13.2,y,z),(13.2,y+w,z),(13.2,y+w,z+h),(13.2,y,z+h)],[(0,1,2,3)],mat('S02_window',(0,0,0),.5,emit=(1,.50,.20),power=3.2),None,False); o.visible_camera=o.visible_diffuse=False

road=D.objects['road']; dg=bpy.context.evaluated_depsgraph_get(); bvh=BVHTree.FromObject(road,dg); inv=road.matrix_world.inverted()
GX,GY=np.arange(.5,4.01,.25),np.arange(-6,30.01,.5); RZ=np.array([[(lambda h:(road.matrix_world@h[0]).z if h[0] else 0.0)(bvh.ray_cast(inv@Vector((x,y,3)),Vector((0,0,-1)))) for x in GX] for y in GY])
def rz(x,y):
    u=np.clip((x-GX[0])/.25,0,len(GX)-1.001); v=np.clip((y-GY[0])/.5,0,len(GY)-1.001); i=u.astype(int); j=v.astype(int); a=u-i; b=v-j
    return (RZ[j,i]*(1-a)+RZ[j,i+1]*a)*(1-b)+(RZ[j+1,i]*(1-a)+RZ[j+1,i+1]*a)*b
_G=[np.random.default_rng(702+k).random((257,257)) for k in range(6)]
def vn(x,y,s,k=0):
    u=x*s+37.3*k+500; v=y*s+11.7*k+500; i=np.floor(u).astype(int); j=np.floor(v).astype(int); a=u-i; b=v-j; a=a*a*(3-2*a); b=b*b*(3-2*b); g=_G[k%6]; i=i%256; j=j%256
    return 2*((g[i,j]*(1-a)+g[i+1,j]*a)*(1-b)+(g[i,j+1]*(1-a)+g[i+1,j+1]*a)*b)-1
def fbm(x,y,s,k=0,o=4):
    z=0;a=1
    for n in range(o): z=z+a*vn(x,y,s,k+n); x,y=.8*x-.6*y,.6*x+.8*y; s*=2.07; a*=.55
    return z
def sst(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
FOOT=[]
def thick(x,y):
    """render script"""
    c=1.62+.20*vn(x*0,y,.23,1)+.10*vn(x*0,y,.9,2); w=.24+.20*vn(x*0,y,.37,3)+.10*vn(x*0,y,1.6,4); e=(np.abs(x-c)-w)/.16+.95*fbm(x,y,2.6,0,4)
    ridge=1-np.abs(vn(x+.05*vn(x,y,9,2),y*.55,7,5)); T=.017*sst(1.05,-1.1,e)*(1+.55*fbm(x,y,1.3,2,3))+.013*sst(.62,1,ridge)*sst(.5,-.6,e)
    near=np.zeros_like(x)
    for fx,fy,*_ in FOOT: near=np.maximum(near,1-sst(.16,.42,np.hypot(x-fx,(y-fy)*.62)+.07*vn(x,y,7,3)))
    T=T*(1-near); sc=np.clip(T/.012,0,1)
    return T+sc*(.0050*fbm(x,y,16,1,4)+.0022*np.maximum(0,vn(x,y,95,4))*1.6)-.0035
sm=mat('S02_slush',(.3,.3,.32),.5); t,b=tree(sm); tc=nd(t,'TexCoord').outputs['Object']; b.inputs['Subsurface Weight'].default_value=.2; b.inputs['Subsurface Radius'].default_value=(.006,.008,.010)
th=nd(t,'Attribute'); th.attribute_name='thick'; pr=nd(t,'Attribute'); pr.attribute_name='press'
n1=nd(t,'TexNoise',[(tc,0)],Scale=6,Detail=9,Roughness=.65).outputs[0]; n2=nd(t,'TexNoise',[(tc,0)],Scale=90,Detail=7,Roughness=.72).outputs[0]; gv=nd(t,'TexVoronoi',[(tc,0)],Scale=230).outputs
body=mth(t,'ADD',th.outputs['Fac'],mth(t,'MULTIPLY',mth(t,'SUBTRACT',n2,.5),.55)); wh=mrange(t,body,.25,1.05,0,1)
c=mixc(t,wh,(.030,.030,.032),(.31,.325,.35)); c=mixc(t,mth(t,'MULTIPLY',mrange(t,n1,.48,.70,0,.75),wh),c,(.095,.085,.075))
c=mixc(t,mth(t,'MULTIPLY',mrange(t,nd(t,'SeparateColor',[(gv['Color'],0)]).outputs[0],.80,.84,0,.8),mrange(t,gv['Distance'],.30,.18,0,1)),c,(.018,.015,.012)); c=mixc(t,pr.outputs['Fac'],c,(.012,.012,.013)); t.links.new(c,b.inputs['Base Color'])
t.links.new(mth(t,'SUBTRACT',mrange(t,mth(t,'ADD',mth(t,'MULTIPLY',wh,.6),mth(t,'MULTIPLY',n2,.4)),.25,.75,.12,.58),mth(t,'MULTIPLY',pr.outputs['Fac'],.30),True),b.inputs['Roughness'])
t.links.new(nd(t,'Bump',[(mth(t,'ADD',n2,mth(t,'MULTIPLY',gv['Distance'],.30)),'Height')],Strength=.9,Distance=.006).outputs[0],b.inputs['Normal'])
def sheet(name,X,Y,Z,T,P,hole=None):
    ny,nx=X.shape; idx=np.arange(nx*ny).reshape(ny,nx); q=np.stack([idx[:-1,:-1],idx[:-1,1:],idx[1:,1:],idx[1:,:-1]],-1).reshape(-1,4); top_=T.ravel()[q].max(1)>-.0012
    if hole is not None: top_&=~hole
    q=q[top_]; me=D.meshes.new(name); me.vertices.add(nx*ny); me.vertices.foreach_set('co',np.stack([X,Y,Z],-1).astype('f').ravel()); me.loops.add(q.size); me.loops.foreach_set('vertex_index',q.ravel().astype('i')); me.polygons.add(len(q)); me.polygons.foreach_set('loop_start',np.arange(0,q.size,4,dtype='i')); me.update(calc_edges=True); me.polygons.foreach_set('use_smooth',np.ones(len(q),bool))
    for n_,v in(('thick',np.clip(T/.016,0,1.4)),('press',P)): a=me.attributes.new(n_,'FLOAT','POINT'); a.data.foreach_set('value',v.astype('f').ravel())
    me.materials.append(sm); return link(D.objects.new(name,me))
def lay():
    """render script"""
    st=.0125; X,Y=np.meshgrid(np.arange(.75,2.86,st),np.arange(-3.5,26.5,st)); T=thick(X,Y); sheet('SLUSH',X,Y,rz(X,Y)+T,T,np.zeros_like(T))
    zf=lambda x,y:float(rz(np.array([x]),np.array([y]))[0])
    for k,(a,b_) in enumerate(SEG):
        st_=[(x,y,math.degrees(an)+90,1 if sd=='right' else -1) for x,y,an,sd,_ in FOOT[a:b_]]; fr_=[q[4] for q in FOOT[a:b_]]
        FP.trail(ground=zf,steps=st_,shoe='sneaker',depth=.030,snow=.031,slush=.85,margin=.24,near=.0036,seed=11+k,tint=(.36,.385,.42),drag=.3,uneven=.55,crumbs=1.3,appear=fr_ if k else None)

STAND=[(hp.x+.58,hp.y+.18) for hp in H]
GO=[(2.25,5.15),(6.35,8.70),(9.45,11.80)]; FEET=[]
def put(side,x,y,to,t,**k):
    f=fr(t) if t and t>0 else None; FEET.append((t or 0,x,y)); FOOT.append((x,y,math.atan2(-to[0],to[1]),side,f))
side=0
def trail(A,B,t0,t1,step,bow):
    global side
    A,B=Vector(A),Vector(B); n=round((B-A).length/step); d0=(B-A).normalized(); R=random.Random(f'{A}{t0}')
    for i in range(1,n):
        u=i/n; c=A.lerp(B,u); c.x+=bow*math.sin(math.pi*u); d=Vector((d0.x+bow*math.pi*math.cos(math.pi*u)/(B-A).length,d0.y)).normalized()
        s=-1 if side%2==0 else 1; r=Vector((d.y,-d.x)); c+=r*s*.085+Vector((R.uniform(-.015,.015),R.uniform(-.04,.04))); a=math.radians(-s*8+R.uniform(-4,4))
        put(('left','right')[side%2],c.x,c.y,(d.x*math.cos(a)-d.y*math.sin(a),d.x*math.sin(a)+d.y*math.cos(a)),None if t1<=0 else t0+(t1-t0)*u); side+=1
def stand(P,t):
    global side
    for k in(0,1):
        s=-1 if side%2==0 else 1; to=Vector((-.80,-.60)); r=Vector((to.y,-to.x)); q=Vector(P)+r*s*.12
        put(('left','right')[side%2],q.x,q.y,(to.x+.1*s,to.y),t+.17*k); side+=1
SEG=[]; trail((1.75,27.2),STAND[0],0,0,.78,.12); stand(STAND[0],.35); SEG.append((0,len(FOOT)))
for i,(a,b_) in enumerate(GO): n0=len(FOOT); trail(STAND[i],STAND[i+1],a,b_-.12,.80,.20); stand(STAND[i+1],b_-.05); SEG.append((n0,len(FOOT)))
FEET.sort()
lay()

ground=D.collections.new('GROUND_LIT'); [ground.objects.link(o) for o in D.objects if o.name.startswith(('SLUSH','road','footprints'))]
for i in range(3): D.objects[f'KEYLOW{i}'].light_linking.receiver_collection=ground
look.lowkey(key=['KEY','HD_'],fill=.02)

ARR=[-1,5.15,8.72,11.72]; LEAVE=[2.42,6.42,9.52,99]; POI=[]; WANT=[]
CAMK=[(1,(8.2,14.9,1.50)),(75,(8.2,14.5,1.46)),(155,(8.3,11.4,1.42)),(194,(8.3,11.0,1.44)),(262,(8.2,8.0,1.40)),(288,(8.2,7.6,1.42)),(352,(8.0,5.3,1.42)),(420,(7.8,4.7,1.46))]
CAMK=[(f,Vector(p)) for f,p in CAMK]; PATH=[_spline(CAMK,f) for f in range(1,N+1)]; G_=[math.exp(-(k/7)**2) for k in range(-20,21)]
UP=[max(0,min(1,sum(smooth(LEAVE[i]-.1,LEAVE[i]+.3,sec(f))*(1-smooth(ARR[i+1]-.45,ARR[i+1]-.05,sec(f))) for i in range(3)))) for f in range(1,N+1)]
PATH=[p+Vector((-1.0,0,.95))*u for p,u in zip(PATH,UP)]
PATH=[sum((PATH[max(0,min(N-1,f+k-20))]*g for k,g in enumerate(G_)),Vector((0,0,0)))/sum(G_) for f in range(N)]
def spot(t):
    """render script"""
    for i,(a,b_) in enumerate(GO):
        if t<b_+.6 or i==2: A,B=Vector(STAND[i]),Vector(STAND[i+1]); c=A.lerp(B,lerp(.34,.58,max(0,min(1.2,(t-a)/(b_-a))))); return Vector((c.x+.14,c.y,.03))
for f in range(1,N+1):
    t=sec(f)
    at=0
    for i in range(4): at=max(at,smooth(ARR[i]-.40,ARR[i]-.06,t)*(1-smooth(LEAVE[i],LEAVE[i]+.34,t)))
    i=min(range(4),key=lambda i:0 if ARR[i]-1<=t<=LEAVE[i]+.85 else 9+abs(ARR[i]-t)); fin_=smooth(12.65,13.9,t); p=PATH[f-1]; foot=spot(t)
    r=(H[i]-p).normalized().cross(Vector((0,0,1))).normalized(); d=(H[i]-p).length; zl=36/.70*d
    B_=H[i]+r*(.035 if i<3 else .02)+Vector((0,0,-.025)); A=foot+Vector((0,0,.0)); df=(foot-p).length
    POI.append(foot.lerp(H[i],at)); w=A.lerp(B_,at)
    zz=math.exp(lerp(math.log(max(200,36/1.05*df)),math.log(zl),at))
    if i==3: w=w.lerp(H[3]+Vector((-.03,.16,-.03)),fin_); zz=math.exp(lerp(math.log(zz),math.log(36/.86*d),fin_))
    WANT.append((p,w,min(500,zz)))

cd=D.cameras.new('TAKE'); cam=link(D.objects.new('TAKE',cd)); cam.rotation_mode='QUATERNION'; S.camera=cam
cd.sensor_width=36; cd.clip_start=.02; cd.clip_end=300; cd.dof.use_dof=True; cd.dof.aperture_blades=0; cd.dof.aperture_ratio=1.2
lag=WANT[0][1].copy(); vel=Vector((0,0,0)); zl=math.log(WANT[0][2]); CAMS=[]; last=None; fl=(POI[0]-WANT[0][0]).length; fv=0
for f in range(1,N+1):
    t=sec(f); p,w,z=WANT[f-1]
    for _ in range(2): a=(w-lag)*230-vel*27; vel+=a/60; lag=lag+vel/60
    zl+=(math.log(z)-zl)*.24; z=math.exp(zl); p=p+Vector((.010*nz(t,4,.6),.012*nz(t,5,.5),.008*nz(t,6,.7)))
    dist=(lag-p).length; fw=36/z*dist; right=(lag-p).normalized().cross(Vector((0,0,1))).normalized(); k=fw*.016
    aim=lag+right*k*(nz(t,1,.7)+.30*nz(t,11,3.4))+Vector((0,0,1))*k*(nz(t,2,.8)+.26*nz(t,12,3.9))
    s=math.exp(-max(0,t-12.36)*7)*(t>=12.36); aim.z+=fw*.007*s*math.sin((t-12.36)*40)
    q=(aim-p).to_track_quat('-Z','Y')@Euler((0,0,math.radians(.4*nz(t,3,.5)))).to_quaternion()
    if last and q.dot(last)<0: q.negate()
    last=q; dk=(POI[f-1]-p).dot(q@Vector((0,0,-1)))
    for _ in range(2): fa=(dk-fl)*170-fv*17; fv+=fa/60; fl+=fv/60
    fo=lerp(3.2,fl,smooth(.1,1.05,t))+.45*math.sin(math.pi*smooth(.85,1.45,t))+.012*nz(t,9,1.1)
    at=smooth(math.log(230),math.log(440),math.log(z)); fs=lerp(2.2,4.0,at); z*=1+.010*(fl-dk)
    CAMS.append((p,q,z,fo,dk)); cam.location=p; cam.rotation_quaternion=q; cd.lens=z; cd.dof.focus_distance=fo; cd.dof.aperture_fstop=fs
    cam.keyframe_insert('location',frame=f); cam.keyframe_insert('rotation_quaternion',frame=f); cd.keyframe_insert('lens',frame=f); cd.dof.keyframe_insert('focus_distance',frame=f); cd.dof.keyframe_insert('aperture_fstop',frame=f)
def project(P,f):
    p,q,z,_,_=CAMS[f-1]; c=q.inverted()@(Vector(P)-p); return c.x/-c.z*z/36, c.y/-c.z*z/36

me=D.meshes.new('FINDER'); a=.3; me.from_pydata([(-a,-a,0),(a,-a,0),(a,a,0),(-a,a,0)],[],[(0,1,2,3)]); HZ=.035
card=link(D.objects.new('FINDER',me)); card.parent=cam; card.location=(0,0,-HZ)
for n in('diffuse','glossy','transmission','volume_scatter','shadow'): setattr(card,'visible_'+n,False)
m=D.materials.new('LOOK_FINDER'); m.use_nodes=True; me.materials.append(m); t=m.node_tree; t.nodes.clear()
def value(vals):
    n=t.nodes.new('ShaderNodeValue'); s=n.outputs[0]
    for i,v in enumerate(vals): s.default_value=v; s.keyframe_insert('default_value',frame=i+1)
    return s
geo=nd(t,'NewGeometry'); vt=nd(t,'VectorTransform',[(geo.outputs['Incoming'],0)]); vt.vector_type='VECTOR'; vt.convert_from='WORLD'; vt.convert_to='OBJECT'
sp=nd(t,'SeparateXYZ',[(nd(t,'TexCoord').outputs['Object'],0)]); si=nd(t,'SeparateXYZ',[(vt.outputs[0],0)]); FO=value([c[3] for c in CAMS]); ZO=value([c[2]/36 for c in CAMS])
run=mth(t,'DIVIDE',mth(t,'SUBTRACT',FO,HZ),si.outputs[2]); sc=mth(t,'DIVIDE',ZO,FO)
u,v=[mth(t,'MULTIPLY',mth(t,'SUBTRACT',sp.outputs[i],mth(t,'MULTIPLY',si.outputs[i],run)),sc) for i in(0,1)]
cx=nd(t,'CombineXYZ',[(mth(t,'ADD',u,.5),0),(mth(t,'ADD',mth(t,'MULTIPLY',v,16/9),.5),1)]); im=nd(t,'TexImage',[(cx.outputs[0],0)]); im.extension='CLIP'; im.image=D.images.load(os.path.join(HERE,'finder.png')); im.image.colorspace_settings.name='Non-Color'; im.image.pack()
em=nd(t,'Emission',Strength=.55); em.inputs[0].default_value=(.93,.97,1,1); mx=nd(t,'MixShader',[(mth(t,'MULTIPLY',im.outputs[0],.55),0)]); t.links.new(nd(t,'BsdfTransparent').outputs[0],mx.inputs[1]); t.links.new(em.outputs[0],mx.inputs[2]); nd(t,'OutputMaterial',[(mx.outputs[0],0)])

snow((4.6,9),(8.4,36,3.4),N,density=11,speed=.85,wind=(.30,-.12),flake=.0030,seed=22)
look.wear(.15,skip=('S02_','HD_','footprints','snowflake'))
end('02-02')
