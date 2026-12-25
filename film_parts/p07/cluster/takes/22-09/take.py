"""render script"""
import bpy,os,sys,math,random; ROOT=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../..')); sys.path.insert(0,ROOT+'/cluster/lib'); import numpy as np, look, s22 as K, text3d as T, s22_light as G
from mathutils import Vector as V,Matrix,Euler
FR=K.init(210);S=bpy.context.scene;D=bpy.data.objects;U=bpy.context.view_layer.update
HIT=95

def seg(cam,a,b,keys,hand=.35,seed=1,fs=4):
    """render script"""
    Fk=[k[0] for k in keys];pq=None;FS=[a-.5]+list(range(a,b+1))+[b+.4]
    for f in FS:
        t=f/30;p,q_,z=(K._spl([V(k[i]) for k in keys],Fk,f) for i in(1,2,4));L=K._spl([V((k[3],0,0)) for k in keys],Fk,f).x
        p=p+V((K.noise(seed,t*.5),K.noise(seed+1,t*.55),K.noise(seed+2,t*.6)))*.004*hand
        q=(q_-p).to_track_quat('-Z','Y')@Euler((.0022*hand*K.noise(seed+3,t*.8),.0022*hand*K.noise(seed+4,t*.7),.003*hand*K.noise(seed+5,t*.5))).to_quaternion()
        if pq and pq.dot(q)<0: q=-q
        pq=q.copy();cam.location=p;cam.rotation_quaternion=q;c=cam.data;c.lens=L;d=c.dof;m=q.to_matrix();fd=max(.05,(z-p).dot(m@V((0,0,-1))));d.focus_distance=fd;d.aperture_fstop=fs;d.aperture_ratio=1.33
        for o,n in((cam,'location'),(cam,'rotation_quaternion'),(c,'lens'),(d,'focus_distance'),(d,'aperture_fstop')): o.keyframe_insert(n,frame=f)
def cuts(cam):
    for q in(cam,cam.data):
        for fc in T._fc(q):
            for k in fc.keyframe_points: k.interpolation='CONSTANT' if abs(k.co.x%1-.4)<.05 else 'LINEAR'
def strands(name,P,Nm,length,rad,m,curl=.5,seed=1,pts=6,jit=.35):
    """render script"""
    r=np.random.default_rng(seed);n=len(P);L=length*(1+jit*r.standard_normal(n)).clip(.35,2);d=r.standard_normal((n,3));d-=(d*Nm).sum(1)[:,None]*Nm;d/=np.linalg.norm(d,axis=1)[:,None]+1e-9
    h=bpy.data.hair_curves.new(name);h.add_curves([pts]*n);o=D.new(name,h);S.collection.objects.link(o);A=np.zeros((n,pts,3))
    e=np.cross(Nm,d)
    for i in range(pts):
        t=i/(pts-1);A[:,i]=P+Nm*(L*(t-.35*curl*t*t))[:,None]+d*(L*curl*.8*t*t)[:,None]+e*(L*.18*np.sin(t*5+r.uniform(0,6,n)))[:,None]
    h.position_data.foreach_set('vector',A.astype('f4').ravel());a=h.attributes.get('radius') or h.attributes.new('radius','FLOAT','POINT');a.data.foreach_set('value',np.tile(np.linspace(rad,rad*.45,pts),n).astype('f4'));h.materials.append(m);return o
def surf(objs,count,seed=1,keep=None):
    """render script"""
    U();dg=bpy.context.evaluated_depsgraph_get();Ps=[];Ns=[];As=[]
    for o in objs:
        e=o.evaluated_get(dg);me=e.to_mesh();me.calc_loop_triangles();v=np.empty(len(me.vertices)*3,'f4');me.vertices.foreach_get('co',v);v=v.reshape(-1,3);M=np.array(o.matrix_world);v=v@M[:3,:3].T+M[:3,3]
        t=np.empty(len(me.loop_triangles)*3,'i4');me.loop_triangles.foreach_get('vertices',t);v=v[t.reshape(-1,3)];e.to_mesh_clear();Ps.append(v)
    v=np.concatenate(Ps);n=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]);ar=np.linalg.norm(n,axis=1);n=n/(ar[:,None]+1e-12)
    if keep is not None: ar=ar*keep(v.mean(1),n)
    r=np.random.default_rng(seed);i=r.choice(len(v),count,p=ar/ar.sum());a,b=r.random((2,count));s=a+b>1;a[s],b[s]=1-a[s],1-b[s]
    return v[i,0]+(v[i,1]-v[i,0])*a[:,None]+(v[i,2]-v[i,0])*b[:,None],n[i]
def soft(name,loc,to,w,sx,sy,col,glossy=True,cam_=False,diffuse=True):
    d=bpy.data.lights.new(name,'AREA');d.shape='RECTANGLE';d.size=sx;d.size_y=sy;d.energy=w;d.color=col;o=D.new(name,d);S.collection.objects.link(o);o.location=loc;o.rotation_euler=(V(to)-V(loc)).to_track_quat('-Z','Y').to_euler();o.visible_camera=cam_;o.visible_glossy=glossy;o.visible_diffuse=diffuse;return o
COLD=(.62,.80,1);AMB=(1,.56,.22)
def fiber(name,rgb):
    m=bpy.data.materials.new(name);m.use_nodes=True;nt=m.node_tree;nt.nodes.clear();o=nt.nodes.new('ShaderNodeOutputMaterial');mx=nt.nodes.new('ShaderNodeMixShader');mx.inputs[0].default_value=.45
    a=nt.nodes.new('ShaderNodeBsdfDiffuse');b=nt.nodes.new('ShaderNodeBsdfTranslucent');a.inputs[0].default_value=b.inputs[0].default_value=(*rgb,1);nt.links.new(a.outputs[0],mx.inputs[1]);nt.links.new(b.outputs[0],mx.inputs[2]);nt.links.new(mx.outputs[0],o.inputs[0]);return m

door=D['卧室门'];R0=door.rotation_euler.copy();door.location.z=.007;door.scale.z=.996
D['门后挡光'].hide_render=True;K.off('扶手椅B',*[n for n in('TISSUE_3',) if n in D])
def mesh(n,vs,fs,m):
    me=bpy.data.meshes.new(n);me.from_pydata(vs,[],fs);me.materials.append(m);o=D.new(n,me);S.collection.objects.link(o);return o
tile=K.mat('bath_tile',(.80,.76,.68),.18,coat=.5);nt=tile.node_tree;p=nt.nodes['Principled BSDF']
tc=nt.nodes.new('ShaderNodeTexCoord');mp=nt.nodes.new('ShaderNodeMapping');br=nt.nodes.new('ShaderNodeTexBrick');br.offset=.5;br.inputs['Color1'].default_value=(.82,.78,.70,1);br.inputs['Color2'].default_value=(.74,.70,.62,1);br.inputs['Mortar'].default_value=(.30,.27,.23,1);br.inputs['Scale'].default_value=1;br.inputs['Mortar Size'].default_value=.003;br.inputs['Brick Width'].default_value=.15;br.inputs['Row Height'].default_value=.075
cx=nt.nodes.new('ShaderNodeSeparateXYZ');cb=nt.nodes.new('ShaderNodeCombineXYZ');ad=nt.nodes.new('ShaderNodeMath');nt.links.new(tc.outputs['Object'],cx.inputs[0]);nt.links.new(cx.outputs[0],ad.inputs[0]);nt.links.new(cx.outputs[1],ad.inputs[1]);nt.links.new(ad.outputs[0],cb.inputs[0]);nt.links.new(cx.outputs[2],cb.inputs[1]);nt.links.new(cb.outputs[0],br.inputs[0]);nt.links.new(br.outputs[0],p.inputs['Base Color'])
flo=K.mat('bath_floor',(.55,.50,.43),.12,coat=.6);enam=K.mat('bath_enamel',(.86,.84,.80),.12,coat=1);rug=K.mat('bath_rug',(.62,.58,.50),.95)
x0,x1,y0,y1,z1=4.705,6.5,1.82,3.45,2.7
mesh('b_floor',[(4.56,y0,.004),(x1,y0,.004),(x1,y1,.004),(4.56,y1,.004)],[(0,1,2,3)],flo)
for n,vs in(('b_back',[(x1,y0,0),(x1,y1,0),(x1,y1,z1),(x1,y0,z1)]),('b_s',[(x0,y0,0),(x1,y0,0),(x1,y0,z1),(x0,y0,z1)]),('b_n',[(x0,y1,0),(x1,y1,0),(x1,y1,z1),(x0,y1,z1)]),('b_top',[(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]),('b_w',[(x0,2.76,0),(x0,y1,0),(x0,y1,z1),(x0,2.76,z1)])): mesh(n,vs,[(0,1,2,3)],tile)
def box(n,a,b,m,bev):
    v=[(x,y,z) for x in(a[0],b[0]) for y in(a[1],b[1]) for z in(a[2],b[2])];o=mesh(n,v,[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)],m);q=o.modifiers.new('b','BEVEL');q.width=bev;q.segments=6;o.data.shade_smooth();return o
box('b_tub',(5.62,1.9,.10),(6.42,3.44,.58),enam,.05);box('b_mat',(4.95,2.35,.004),(5.45,3.2,.026),rug,.01)
WARM=(1,.70,.38)
soft_=K.area((2.7,3.2,.9),(4.4,2.6,.05),.45,.7,(.62,.80,1),'B_COOL')
hi=K.area((5.75,2.95,2.0),(4.6,2.72,.1),150,.28,WARM,'B_HI');bk=K.area((5.5,2.6,2.6),(5.6,2.7,0),60,.8,WARM,'B_TOP')
pt=K.mat('door_paint',(.62,.59,.53),.36,coat=.25);nt=pt.node_tree;p=nt.nodes['Principled BSDF']
tc=nt.nodes.new('ShaderNodeTexCoord');n1=nt.nodes.new('ShaderNodeTexNoise');n1.inputs['Scale'].default_value=38;n1.inputs['Detail'].default_value=4;bp=nt.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.12;bp.inputs['Distance'].default_value=.003;nt.links.new(tc.outputs['Object'],n1.inputs[0]);nt.links.new(n1.outputs[0],bp.inputs['Height']);nt.links.new(bp.outputs[0],p.inputs['Normal'])
gp=nt.nodes.new('ShaderNodeNewGeometry');sx=nt.nodes.new('ShaderNodeSeparateXYZ');nt.links.new(gp.outputs['Position'],sx.inputs[0]);zr=nt.nodes.new('ShaderNodeMapRange');zr.inputs[1].default_value=.02;zr.inputs[2].default_value=.17;zr.inputs[3].default_value=.62;zr.inputs[4].default_value=0;nt.links.new(sx.outputs[2],zr.inputs[0])
n2=nt.nodes.new('ShaderNodeTexNoise');n2.inputs['Scale'].default_value=21;n2.inputs['Detail'].default_value=7;n2.inputs['Roughness'].default_value=.7;nt.links.new(gp.outputs['Position'],n2.inputs[0]);nr=nt.nodes.new('ShaderNodeMapRange');nr.inputs[1].default_value=.50;nr.inputs[2].default_value=.64;nt.links.new(n2.outputs[0],nr.inputs[0]);mu=nt.nodes.new('ShaderNodeMath');mu.operation='MULTIPLY';nt.links.new(zr.outputs[0],mu.inputs[0]);nt.links.new(nr.outputs[0],mu.inputs[1])
mc=nt.nodes.new('ShaderNodeMix');mc.data_type='RGBA';mc.inputs[6].default_value=(.62,.59,.53,1);mc.inputs[7].default_value=(.16,.13,.10,1);nt.links.new(mu.outputs[0],mc.inputs[0]);nt.links.new(mc.outputs[2],p.inputs['Base Color'])
for o in K.parts('卧室门'):
    if o.type=='MESH':
        for q in o.material_slots:
            if q.material and '黄铜' not in q.material.name: q.link='OBJECT';q.material=pt
for m_ in bpy.data.materials:
    if '木地板' in m_.name and m_.use_nodes:
        for q in m_.node_tree.nodes:
            if q.type=='BSDF_PRINCIPLED': q.inputs['Coat Weight'].default_value=.55;q.inputs['Coat Roughness'].default_value=.09

cam=K.camera(lens=75,fstop=2.8);G.day(cam,take='22-09')

EDGE=V((4.50,2.68,.05))
seg(cam,1,FR,[(1,(3.16,1.50,.27),(4.50,2.50,.13),58,EDGE),(60,(3.30,1.57,.23),(4.50,2.55,.095),60,EDGE),(HIT,(3.43,1.66,.205),(4.50,2.60,.070),63,EDGE),(135,(3.47,1.69,.20),(4.50,2.605,.066),64,EDGE),(FR+1,(3.56,1.77,.20),(4.50,2.62,.075),64,EDGE)],hand=.7,seed=9,fs=5.6);cuts(cam)
def kick(f): x=f-HIT;return 0 if x<0 else math.exp(-x*.30)*math.sin(x*1.5)
K.bake(cam,1,FR,lambda f:dict(delta_location=(0,0,.004*kick(f))))

def ang(f):
    if f<HIT: return .40+(.088-.40)*(1-(1-f/HIT)**1.55)
    x=(f-HIT)/30;return .112+(.088-.112)*math.exp(-x*7)*math.cos(x*19)+.018*math.exp(-x*3.2)*math.sin(x*13)+.0025*K.noise(4,f/30*1.1)
def door_f(f): return dict(rotation_euler=(R0.x+.0015*kick(f),R0.y,R0.z-ang(f)))
K.bake(door,1,FR,door_f)
K.prop('slippers')
grp=next((n for n in('SLIPPERS_X','SLIPPERS_V','拖鞋') if n in D))
K.off(*[n for n in('SLIPPERS_V','SLIPPERS_M','SLIPPERS_X','HIS_SHOES') if n in D and n!=grp])
S.frame_set(1);U();ms=[o for o in K.parts(grp) if o.type=='MESH' and not o.hide_render]
root=D[grp];Mi=root.matrix_world.inverted();new=[];pts=[]
for o in ms:
    Ml=Mi@o.matrix_world;b=[Ml@V(q) for q in o.bound_box]
    if grp!='拖鞋' and sum(q.x for q in b)/8>0: continue
    n=o.copy();n.animation_data_clear();n.name='ONE_'+o.name;S.collection.objects.link(n);n['Ml']=[x for r_ in Ml for x in r_];new.append((n,Ml));pts+=b
K.off(grp)
if grp!='拖鞋' and not new: raise RuntimeError('拖鞋分不开')
lo_,hi_=(np.array([f_(q[i] for q in pts) for i in range(3)]) for f_ in(min,max));mid=V(((lo_[0]+hi_[0])/2,(lo_[1]+hi_[1])/2,lo_[2]))
SL_=D.new('ONE',None);S.collection.objects.link(SL_);U();ms=[]
for n,Ml in new: n.parent=SL_;n.matrix_parent_inverse=Matrix.Identity(4);n.matrix_basis=Matrix.Translation(-mid)@Ml;n.hide_render=False;ms.append(n)
U()
print('拖鞋',grp,(hi_-lo_).round(3))
lt=bpy.data.lattices.new('SQ');lt.points_u,lt.points_v,lt.points_w=3,6,3;lo_ob=D.new('SQ',lt);S.collection.objects.link(lo_ob);lo_ob.parent=SL_
dm=hi_-lo_;lo_ob.location=(0,0,dm[2]/2);lo_ob.scale=[float(x)*1.04 for x in dm];lo_ob.shape_key_add(name='Basis');SQ=lo_ob.shape_key_add(name='sq')
for k,q in enumerate(SQ.data):
    u,v,w=q.co;t=max(0,min(1,(v+.05)/.5));q.co=(u*(1+.10*t)+.10*t*t,v-.20*t*t+.05*math.sin(t*6)*(w>0),w-(.34*t*t if w>.2 else 0)+(.10*(-v) if v<0 else 0))
for o in ms: q=o.modifiers.new('SQ','LATTICE');q.object=lo_ob;o.modifiers.move(len(o.modifiers)-1,0)
for f in range(1,FR+1):
    x=(f-HIT)/30;SQ.value=0 if x<0 else max(0,min(1,.80-.80*math.exp(-x*16)*math.cos(x*17)));SQ.keyframe_insert('value',frame=f)
TOE=-math.pi/2
def slide(f):
    x=(f-(HIT-13))/13;s=0 if x<0 else 1-(1-min(1,x))**1.6;b=math.exp(-(f-HIT)*.25) if f>HIT else 0
    p=V((3.30,3.18,.004)).lerp(V((4.503,2.672,.004)),s)+V((-.020*b*math.sin((f-HIT)*.8),.006*b*math.sin((f-HIT)*.9),.006*abs(math.sin(x*8))*(1-s)))
    return dict(location=p,rotation_euler=(0,0,TOE+.12+(1-s)*1.15+.10*b*math.sin((f-HIT)*.9)))
K.bake(SL_,1,FR,slide)
K.hide(SL_,1,HIT-14)

for f in range(1,FR+1):
    j=1+.10*K.noise(11,f/30*1.9)+.06*K.noise(12,f/30*5)
    for o,e0 in((hi,34),(bk,9)): o.data.energy=e0*j*K.ev(f,[(165,1),(FR,1.6)]);o.data.keyframe_insert('energy',frame=f)
lw=soft('B_LOW',(4.72,2.30,.0125),(4.4,2.30,.011),8,.80,.017,WARM)
for f in range(1,FR+1): lw.data.energy=8*(1+.12*K.noise(15,f/30*2.1))*K.ev(f,[(165,1),(FR,1.35)]);lw.data.keyframe_insert('energy',frame=f)

VX0,VX1=2.6,4.55
bm=bpy.data.meshes.new('STEAM');vs=[(x,y,z) for x in(VX0,VX1) for y in(1.3,3.45) for z in(.003,1.9)];bm.from_pydata(vs,[],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]);st=D.new('STEAM',bm);S.collection.objects.link(st);st.visible_shadow=True
m=bpy.data.materials.new('STEAM');m.use_nodes=True;nt=m.node_tree;Nn=nt.nodes;Nn.clear();lk=nt.links.new
def nd(t,**k):
    n=Nn.new(t)
    for a,b in k.items(): setattr(n,a,b)
    return n
def ma(op,a,b=None,c=None):
    n=nd('ShaderNodeMath',operation=op)
    for i,x in enumerate((a,b,c)):
        if x is None: continue
        if isinstance(x,(int,float)): n.inputs[i].default_value=x
        else: lk(x,n.inputs[i])
    return n.outputs[0]
def val(name,fn):
    n=nd('ShaderNodeValue');n.name=name
    for f in range(1,FR+1): n.outputs[0].default_value=fn(f);n.outputs[0].keyframe_insert('default_value',frame=f)
    return n.outputs[0]
tc=nd('ShaderNodeTexCoord');sp=nd('ShaderNodeSeparateXYZ');lk(tc.outputs['Object'],sp.inputs[0]);X,Y,Z=sp.outputs
flood=lambda f:K.ev(f,[(158,0),(FR+4,1)])
puff=lambda f:.9*math.exp(-max(0,f-HIT)/14)*(f>=HIT)+.35*K.ev(f,[(1,1),(HIT,0)])
Lx=val('Lx',lambda f:.16+.10*puff(f)+1.15*flood(f));Hz=val('Hz',lambda f:.055+.05*puff(f)+.085*flood(f));Am=val('Am',lambda f:4+4*puff(f)-.8*flood(f))
fl_=val('flow',lambda f:f/30*.16+.35*flood(f));Wt=val('W',lambda f:f/30*.35)
dx=ma('SUBTRACT',4.53,X)
cx=nd('ShaderNodeCombineXYZ');lk(ma('ADD',X,fl_),cx.inputs[0]);lk(Y,cx.inputs[1]);lk(ma('SUBTRACT',Z,ma('MULTIPLY',fl_,.8)),cx.inputs[2])
nz=nd('ShaderNodeTexNoise',noise_dimensions='4D');nz.inputs['Scale'].default_value=4.2;nz.inputs['Detail'].default_value=4;nz.inputs['Roughness'].default_value=.55;nz.inputs['Distortion'].default_value=.6;lk(cx.outputs[0],nz.inputs['Vector']);lk(Wt,nz.inputs['W'])
mr=nd('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP');mr.inputs[1].default_value=.45;mr.inputs[2].default_value=.66;lk(nz.outputs[0],mr.inputs[0])
ey=ma('SUBTRACT',ma('ABSOLUTE',ma('SUBTRACT',Y,2.60)),.16)
sidey=ma('EXPONENT',ma('MULTIPLY',ma('MAXIMUM',ey,0),ma('DIVIDE',-.9,Lx)))
gz=ma('EXPONENT',ma('DIVIDE',ma('MULTIPLY',ma('MULTIPLY',Z,Z),-1),ma('MULTIPLY',Hz,Hz)))
low_=ma('MULTIPLY',ma('MULTIPLY',ma('EXPONENT',ma('DIVIDE',ma('MULTIPLY',dx,-1),Lx)),gz),sidey)
edge=ma('MULTIPLY',ma('EXPONENT',ma('MULTIPLY',dx,-14)),ma('EXPONENT',ma('MULTIPLY',ma('MULTIPLY',ey,ey),-900)))
den=ma('MULTIPLY',ma('MULTIPLY',ma('ADD',low_,ma('MULTIPLY',edge,.55)),mr.outputs[0]),Am)
pv=nd('ShaderNodeVolumePrincipled');pv.inputs['Color'].default_value=(.97,.96,.94,1);pv.inputs['Anisotropy'].default_value=.25;lk(den,pv.inputs['Density'])
pv.inputs['Emission Color'].default_value=(1,.90,.78,1);lk(ma('MULTIPLY',den,.035),pv.inputs['Emission Strength'])
out=nd('ShaderNodeOutputMaterial');lk(pv.outputs[0],out.inputs['Volume']);bm.materials.append(m)

look.wear(.6,skip=('木地板','door_paint','STEAM','TERRY','bath'))
S.frame_set(1)
K.sub('玛姬','还想吃什么？',at=12);K.sub('他','够了。',at=60,frames=40);K.sub('玛姬','你说了不算。',at=104)
T.finish(cam)
