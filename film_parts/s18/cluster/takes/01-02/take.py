"""render script"""
import bpy,sys,os,math,random
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','lib'));import fx01 as fx,text3d as T,look,dress_rooms as dr
from mathutils import Vector as V
D=bpy.data;O=fx.O;N=390;R=random.Random(12);pi=math.pi
S=fx.init(N,ev=1.5)
S.cycles.max_bounces=8

fx.hide('灯_尽头','灯_走廊吊灯','灯_卧室补','灯_楼梯口','床头柜上的东西')
O('灯_床头').data.energy=7.5;O('灯_床头').data.shadow_soft_size=.022
beam=fx.spot('门缝光',(.985,2.47,1.16),(.10,.25,0),620,(1,.62,.32),angle=75,blend=.25,radius=.010)
for n,loc,to,e,sz in(('冷_身后',(-.05,-1.9,2.34),(.0,.2,.2),3.6,.8),('冷_尽头',(-.1,2.2,2.36),(-.05,1.2,0),1.5,.7)):
    fx.area(n,loc,to,sz,e,(.30,.50,1))
for i,(x,y,z,e) in enumerate(((-1.25,-.55,-.25,60),(-1.05,-1.45,-.35,42))):
    l=D.lights.new(f'楼下{i}','POINT');l.color=(1,.60,.28);l.shadow_soft_size=.05;o=fx.link(D.objects.new(l.name,l))
    for f in range(0,N+3,3):
        t=f/30;o.location=(x+.16*fx.wob(t*.55,i+2),y+.30*fx.wob(t*.45,i+6),z+.05*fx.wob(t*.8,i));o.keyframe_insert('location',frame=f)
        dip=fx.smooth((fx.wob(t*.8+i*3,i+9)+.55)*1.6);l.energy=e*(.22+.78*dip);l.keyframe_insert('energy',frame=f)

door=O('卧室门');deg=[(0,4.2),(45,4.6),(95,7.5),(140,13.5),(175,17.0),(230,16.4),(285,17.4),(329,16.8),(343,10.8),(355,4.8),(364,1.4),(369,0),(N+2,0)]
for f in range(0,N+2):
    a=max(0,fx.hermite(deg,f)+(.22*fx.wob(f/30*.9,3) if f<326 else 0));a=0 if f>=369 else a
    door.rotation_euler.z=-math.radians(a);door.keyframe_insert('rotation_euler',index=2,frame=f)
fx.linear(door)

PROPS=os.path.join(fx.CL,'sets','props_0102.blend')
with D.libraries.load(PROPS,link=False) as (a_,b_):b_.objects=[n for n in a_.objects if n!='Cube'];b_.images=[n for n in a_.images if n.startswith('P_')]
SC=[o for o in b_.objects if o and o.type=='MESH'];IM={i.name.split('.')[0]:i for i in b_.images}
class G:
    """render script"""
    def __init__(g,name,m=None):
        g.m=m or D.materials.new(name);g.m.use_nodes=True;g.N=g.m.node_tree.nodes;g.L=g.m.node_tree.links;g.P=fx.bsdf(g.m).inputs
    def n(g,t,**k):
        q=g.N.new('ShaderNode'+t)
        for a,b in k.items():setattr(q,a,b)
        return q
    def put(g,v,i):
        if hasattr(v,'links'):g.L.new(v,i)
        else:i.default_value=v
    def M(g,op,*a,clamp=False):
        q=g.n('Math',operation=op,use_clamp=clamp)
        for i,v in enumerate(a):g.put(v,q.inputs[i])
        return q.outputs[0]
    def pos(g,world=False,sc=(1,1,1)):
        v=g.n('NewGeometry').outputs['Position'] if world else g.n('TexCoord').outputs['Object'];q=g.n('Mapping');q.inputs['Scale'].default_value=sc;g.L.new(v,q.inputs[0]);return q.outputs[0]
    def img(g,k,v,blend=.3):
        q=g.n('TexImage',projection='BOX',projection_blend=blend);q.image=IM[k];g.L.new(v,q.inputs[0]);return q.outputs[0]
    def noise(g,v,s,d=6,ro=.6,di=0):
        q=g.n('TexNoise');g.L.new(v,q.inputs['Vector']);q.inputs['Scale'].default_value=s;q.inputs['Detail'].default_value=d;q.inputs['Roughness'].default_value=ro;q.inputs['Distortion'].default_value=di;return q.outputs[0]
    def mr(g,x,a,b,c=0.,d=1.):
        q=g.n('MapRange',interpolation_type='SMOOTHSTEP');g.L.new(x,q.inputs[0])
        for i,v in enumerate((a,b,c,d)):q.inputs[i+1].default_value=v
        return q.outputs[0]
    def mix(g,f,a,b,mode='MIX'):
        q=g.n('Mix',data_type='RGBA',blend_type=mode);g.put(f,q.inputs[0])
        for v,i in((a,6),(b,7)):g.put(v if hasattr(v,'links') else (*v,1),q.inputs[i])
        return q.outputs[2]
    def bump(g,h,st,di,nm=None):
        q=g.n('Bump');q.inputs['Strength'].default_value=st;q.inputs['Distance'].default_value=di;g.L.new(h,q.inputs['Height'])
        if nm:g.L.new(nm,q.inputs['Normal'])
        return q.outputs[0]
    def nmap(g,c,st):q=g.n('NormalMap');q.inputs['Strength'].default_value=st;g.L.new(c,q.inputs['Color']);return q.outputs[0]
    def dist(g,v,p,sc=(1,1,1)):
        q=g.n('VectorMath',operation='SUBTRACT');g.L.new(v,q.inputs[0]);q.inputs[1].default_value=p;w=g.n('VectorMath',operation='MULTIPLY');g.L.new(q.outputs[0],w.inputs[0]);w.inputs[1].default_value=sc;l=g.n('VectorMath',operation='LENGTH');g.L.new(w.outputs[0],l.inputs[0]);return l.outputs['Value']
def paint(name,hand,streak=1.):
    """render script"""
    g=G(name);v=g.pos();a=g.noise(v,1.3,5);c=g.mix(g.mr(a,.35,.7),(.66,.59,.46),(.50,.42,.29))
    vz=g.pos(sc=(1,1,.09));dr_=g.mr(g.noise(vz,26,3,.5,.4),.56,.70);br=g.noise(g.pos(sc=(1,1,.03)),240,3,.6)
    st=g.img('P_SurfaceImperfections003_Opacity',g.pos(sc=(1.4,1.4,1.4)));gr=g.img('P_SurfaceImperfections015_Opacity',g.pos(sc=(1.7,1.7,1.7)))
    c=g.mix(g.M('MULTIPLY',st,.55*streak),c,(.17,.12,.07));c=g.mix(g.mr(gr,.30,.85,0,.45),c,(.16,.115,.07))
    h=g.mr(g.dist(v,hand,(1,1,.42)),.02,.20,1,0);h=g.M('MULTIPLY',h,g.mr(g.noise(v,30,6,.7),.28,.62));c=g.mix(g.M('MULTIPLY',h,.78),c,(.085,.058,.034))
    ge=g.n('NewGeometry');bv=g.n('Bevel',samples=6);bv.inputs['Radius'].default_value=.007;dt=g.n('VectorMath',operation='DOT_PRODUCT');g.L.new(ge.outputs['Normal'],dt.inputs[0]);g.L.new(bv.outputs[0],dt.inputs[1])
    edge=g.mr(dt.outputs['Value'],.995,.90);n1=g.noise(v,34,8,.72,.3);n2=g.noise(v,5,3)
    ch=g.mr(g.M('ADD',g.M('ADD',n1,g.M('MULTIPLY',edge,.17)),g.M('MULTIPLY',n2,.16)),.755,.768);dp=g.mr(g.M('ADD',g.M('ADD',n1,g.M('MULTIPLY',edge,.17)),g.M('MULTIPLY',n2,.16)),.785,.795)
    wood=g.mix(g.noise(g.pos(sc=(1,1,.05)),90,4),(.16,.075,.032),(.30,.165,.08));c=g.mix(ch,c,(.20,.27,.22));c=g.mix(dp,c,wood);g.L.new(c,g.P['Base Color'])
    ro=g.M('ADD',g.M('MULTIPLY',g.img('P_Paint004_Roughness',g.pos(sc=(2.2,2.2,2.2))),.45),.16);ro=g.M('SUBTRACT',ro,g.M('MULTIPLY',h,.10));ro=g.M('ADD',ro,g.M('MULTIPLY',ch,.35),clamp=True);g.L.new(ro,g.P['Roughness'])
    nm=g.nmap(g.img('P_Paint004_NormalGL',g.pos(sc=(2.2,2.2,2.2))),.9);b=g.bump(br,.22,.0012,nm);b=g.bump(dr_,.55,.0022,b);b=g.bump(g.M('SUBTRACT',1,g.M('ADD',ch,g.M('MULTIPLY',dp,.7))),.9,.0011,b)
    be=g.n('Bevel',samples=4);be.inputs['Radius'].default_value=.0028;q=g.n('VectorMath',operation='ADD');w=g.n('VectorMath',operation='SUBTRACT');g.L.new(be.outputs[0],w.inputs[0]);g.L.new(ge.outputs['Normal'],w.inputs[1]);g.L.new(b,q.inputs[0]);g.L.new(w.outputs[0],q.inputs[1]);z=g.n('VectorMath',operation='NORMALIZE');g.L.new(q.outputs[0],z.inputs[0]);g.L.new(z.outputs[0],g.P['Normal'])
    g.P['Coat Weight'].default_value=.12;return g.m
KZ=.955
trim=paint('门框旧漆',(.60,1.71,1.0));leafm=paint('门扇旧漆',(0,.70,KZ))
for o,m in((O('门套和踢脚'),trim),(door,leafm)):
    for i,q in enumerate(o.data.materials):
        if q and q.name.startswith('旧白漆'):o.data.materials[i]=m

g=G('花墙纸',D.materials['花墙纸']);old=g.P['Base Color'].links[0].from_socket if g.P['Base Color'].is_linked else None
if old:
    v=g.pos(world=True);sx=g.n('SeparateXYZ');g.L.new(v,sx.inputs[0]);al=g.M('ADD',sx.outputs[0],sx.outputs[1]);fr=g.M('ABSOLUTE',g.M('SUBTRACT',g.M('FRACT',g.M('DIVIDE',g.M('ADD',al,g.M('MULTIPLY',g.noise(v,3,2),.004)),.53)),.5));seam=g.mr(fr,.0012,.0045,1,0);lift=g.mr(fr,.0,.018,1,0)
    gr=g.img('P_SurfaceImperfections015_Opacity',g.pos(True,(.7,.7,.7)));st=g.img('P_SurfaceImperfections003_Opacity',g.pos(True,(.55,.55,.40)))
    c=g.mix(g.mr(gr,.32,.9,0,.42),old,(.20,.13,.06));c=g.mix(g.M('MULTIPLY',st,.42),c,(.17,.11,.05));low=g.mr(sx.outputs[2],.75,.12,0,.30);c=g.mix(g.M('MULTIPLY',low,g.noise(v,6,6)),c,(.10,.07,.045));c=g.mix(g.M('MULTIPLY',seam,.75),c,(.07,.045,.025))
    g.L.new(c,g.P['Base Color']);g.P['Roughness'].default_value=.62
    b=g.nmap(g.img('P_Wallpaper001A_NormalGL',g.pos(True,(1.6,1.6,1.6))),1.0);b=g.bump(g.M('MULTIPLY',lift,g.mr(g.noise(v,4,3),.4,.6)),.7,.0025,b);b=g.bump(g.noise(v,2.2,3),.35,.02,b);g.L.new(b,g.P['Normal'])

for n_ in D.materials['ClassicNightstand_01'].node_tree.nodes:
    if n_.type=='TEX_IMAGE' and n_.image.name.endswith('_diff'):n_.image=IM['P_NS_Diffuse']
    if n_.type=='TEX_IMAGE' and n_.image.name.endswith('_nor_gl'):n_.image=IM['P_NS_Normal']
g=G('Material_57',D.materials['Material_57']);v=g.pos();old=g.P['Base Color'].links[0].from_socket
c=g.mix(1.,old,(1,.93,.78),'MULTIPLY');c=g.mix(g.mr(g.noise(v,70,6,.7),.5,.72,0,.55),c,(.12,.085,.05));c=g.mix(g.mr(g.noise(v,620,3),.62,.70,0,.5),c,(.05,.04,.03));g.L.new(c,g.P['Base Color'])
fp=g.img('P_Fingerprints004_Opacity',g.pos(sc=(8,8,8)),.2);g.L.new(g.M('ADD',.24,g.M('ADD',g.M('MULTIPLY',fp,.25),g.mr(g.noise(v,60,5),.35,.7,0,.22))),g.P['Roughness']);g.L.new(g.bump(g.noise(v,1400,2),.12,.0003,g.P['Normal'].links[0].from_socket if g.P['Normal'].is_linked else None),g.P['Normal'])

def brass(name,rub=1.):
    g=G(name);v=g.pos();ao=g.n('AmbientOcclusion',samples=8);ao.inputs['Distance'].default_value=.02;n=g.noise(v,55,8,.7,.4);n2=g.noise(v,14,5,.6)
    t=g.M('ADD',g.mr(ao.outputs['AO'],.95,.55),g.mr(g.M('ADD',g.M('MULTIPLY',n,.6),g.M('MULTIPLY',n2,.4)),.47,.62,0,.85),clamp=True);c=g.mix(t,(.62,.40,.16),(.070,.043,.020));c=g.mix(g.mr(n,.64,.72,0,.5),c,(.10,.13,.085));g.L.new(c,g.P['Base Color']);g.P['Metallic'].default_value=1
    fp=g.img('P_Fingerprints004_Opacity',g.pos(sc=(9,9,9)),.15);sc=g.noise(g.pos(sc=(1,14,1)),160,2)
    ro=g.M('ADD',g.M('ADD',.22,g.M('MULTIPLY',t,.36)),g.M('ADD',g.M('MULTIPLY',fp,.22),g.mr(sc,.6,.7,0,.08)));g.L.new(ro,g.P['Roughness']);g.L.new(g.bump(g.M('ADD',g.M('MULTIPLY',n,.7),g.M('MULTIPLY',sc,.3)),.25,.0006),g.P['Normal']);return g.m
old_brass=brass('旧铜')
import bmesh
def lathe(name,pr,m,seg=72,sm=True):
    vs=[(r_*math.cos(2*pi*i/seg),r_*math.sin(2*pi*i/seg),z) for r_,z in pr for i in range(seg)];fs=[(j*seg+i,j*seg+(i+1)%seg,(j+1)*seg+(i+1)%seg,(j+1)*seg+i) for j in range(len(pr)-1) for i in range(seg)]
    me=D.meshes.new(name);me.from_pydata(vs,[],fs);me.materials.append(m);o=fx.link(D.objects.new(name,me))
    for p in me.polygons:p.use_smooth=sm
    return o
bi=[i for i,m in enumerate(door.data.materials) if m and m.name.startswith('黄铜')];bm=bmesh.new();bm.from_mesh(door.data);fs=[f for f in bm.faces if f.material_index in bi];kb0=[v.co.copy() for f in fs for v in f.verts];print('把手原位',[(round(min(p[a] for p in kb0),3),round(max(p[a] for p in kb0),3)) for a in range(3)] if kb0 else 0)
bmesh.ops.delete(bm,geom=fs,context='FACES');xs=[v.co.x for f in bm.faces for v in f.verts];bm.to_mesh(door.data);bm.free();x0,x1=min(xs),max(xs)
for sg,xf in((-1,x0),(1,x1)):
    kn=[(.0001,.0),(.031,.0),(.0325,.0012),(.0318,.0035),(.028,.0052),(.020,.0065),(.0125,.009),(.0098,.014),(.0092,.026),(.0105,.031),(.0165,.0335),(.0235,.0375),(.0272,.0435),(.0278,.0495),(.0262,.0555),(.0215,.0605),(.0150,.0632),(.0145,.0626),(.0080,.0634),(.0001,.0636)]
    P=[(i,V(p)) for i,p in enumerate((a,b,0) for a,b in kn)];pr=[fx.hermite(P,i/6)[:2] for i in range(6*(len(P)-1)+1)];k=lathe('把手',[(max(.0001,a),b) for a,b in pr],old_brass);k.parent=door;k.location=(xf,.690,KZ);k.rotation_euler=(.03,sg*pi/2,0)
    kh=lathe('锁孔片',[(.0001,.0),(.0135,.0),(.0145,.0008),(.0135,.0022),(.006,.0028),(.0042,.0026),(.0040,.0002)],old_brass);kh.parent=door;kh.location=(xf,.690,KZ-.095);kh.rotation_euler=(0,sg*pi/2,0);kh.scale=(1.55,1,1)
    dk=lathe('锁孔',[(.0001,.0003),(.0040,.0003)],fx.mat('洞',(.004,.003,.002),1));dk.parent=door;dk.location=(xf+sg*.0004,.690,KZ-.095);dk.rotation_euler=(0,sg*pi/2,0);dk.scale=(1.6,.8,1)
for o in(door,O('门套和踢脚')):
    if not any(m.type=='BEVEL' for m in o.modifiers):b=o.modifiers.new('圆边','BEVEL');b.width=.0022;b.segments=2;b.limit_method='ANGLE';b.harden_normals=False
def box(name,lo,hi,m,parent=None):
    x0,y0,z0=lo;x1,y1,z1=hi;me=D.meshes.new(name);me.from_pydata([(x,y,z) for x in(x0,x1) for y in(y0,y1) for z in(z0,z1)],[],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)])
    me.materials.append(m);o=fx.link(D.objects.new(name,me));b=o.modifiers.new('b','BEVEL');b.width=min(.003,.3*min(x1-x0,y1-y0,z1-z0));b.segments=2;return o
box('门槛',(.575,.92,0),(.70,1.70,.0135),D.materials['胡桃木'])

import inspect
exec(inspect.getsource(dr.carpet).replace("'Seed':5}).outputs[1]","'Seed':5}).outputs[0]"),dr.__dict__)
dr.carpet(area=(-.332,.332,-1.89,2.49),height=.0110,z0=.0095,color=(.150,.016,.026),tread=1.,worn=1.,litter=120,seed=12)
bd=fx.mat('毯边',(.045,.022,.018),.9)
for x in(-.336,.336):
    cu=D.curves.new('毯边','CURVE');cu.dimensions='3D';cu.bevel_depth=.0062;cu.bevel_resolution=3;q=cu.splines.new('POLY');q.points.add(140)
    for k in range(141):q.points[k].co=(x+.0022*math.sin(k*.61)+.0014*math.sin(k*1.7),-1.9+k*4.4/140,.0085+.0008*math.sin(k*2.3),1)
    cu.materials.append(bd);fx.link(D.objects.new('毯边',cu))

gold=fx.mat('彩带金',(.95,.62,.20),.16,1);red=fx.mat('彩带红',(.75,.03,.03),.18,1);wire=fx.mat('彩带线',(.02,.05,.02),.6)
bulbs=[fx.mat(f'小灯{i}',c,.3,emit=c,strength=9) for i,c in enumerate(((1,.42,.10),(1,.10,.04),(.12,.75,.22)))]
for i,m in enumerate(bulbs):
    k=fx.bsdf(m).inputs['Emission Strength']
    for f in range(0,N+4,4):k.default_value=11*(.55+.45*math.sin(f/30*1.5+i*2.1));k.keyframe_insert('default_value',frame=f)
def tinsel(name,pts,origin=None,r=.030,n_m=1500,bulb=.17):
    P=[(i,V(p)) for i,p in enumerate(pts)];fine=[fx.hermite(P,i/24) for i in range(24*(len(P)-1)+1)];org=V(origin or fine[0]);vs=[];fs=[];mi=[];s=0;acc=0;bl=bulb/2;bpts=[]
    for a,b in zip(fine,fine[1:]):
        L=(b-a).length;acc+=L*n_m;tg=(b-a).normalized() if L>1e-6 else V((0,1,0));u=tg.orthogonal().normalized();w=tg.cross(u)
        while acc>=1:
            acc-=1;p=a.lerp(b,R.random());an=R.uniform(0,2*pi);d=(u*math.cos(an)+w*math.sin(an)+tg*R.uniform(-.5,.5)).normalized();q=r*R.uniform(.55,1.1);sd=d.cross(V((R.gauss(0,1),R.gauss(0,1),R.gauss(0,1)))).normalized()*.0009
            m1=p+d*q*.55+V((0,0,-.0015));e=p+d*q+V((0,0,-.006))
            if min(p.z,e.z)>.006 or p.z>.05:pass
            e.z=max(e.z,.021 if abs(e.x)<.34 else .004);m1.z=max(m1.z,.021 if abs(m1.x)<.34 else .004)
            i=len(vs);vs+=[tuple(x-org) for x in(p-sd,p+sd,m1+sd,m1-sd,e+sd*.6,e-sd*.6)];fs+=[(i,i+1,i+2,i+3),(i+3,i+2,i+4,i+5)];c=int((s%.34)>.24);mi+=[c,c]
        s+=L;bl-=L
        if bl<0:bl=bulb;bpts.append(b+u*.012)
    me=D.meshes.new(name);me.from_pydata(vs,[],fs);me.materials.append(gold);me.materials.append(red);me.polygons.foreach_set('material_index',mi);o=fx.link(D.objects.new(name,me));o.location=org
    cu=D.curves.new(name+'_线','CURVE');cu.dimensions='3D';cu.bevel_depth=.0014;sp=cu.splines.new('POLY');sp.points.add(len(fine)-1)
    for k,p in enumerate(fine):sp.points[k].co=(*(p-org),1)
    cu.materials.append(wire);c=fx.link(D.objects.new(cu.name,cu));c.parent=o
    for i,p in enumerate(bpts):
        bm=D.meshes.get(f'小灯{i%3}')
        if not bm:
            import bmesh;q=bmesh.new();bmesh.ops.create_icosphere(q,subdivisions=2,radius=.0048);bm=D.meshes.new(f'小灯{i%3}');q.to_mesh(bm);bm.materials.append(bulbs[i%3])
        b=fx.link(D.objects.new('小灯',bm));b.parent=o;b.location=p-org;b.scale=(1,1,1.7)
    return o
swag=[]
for i in range(13):swag.append((-.515,.16+i*.2,1.06-.11*math.sin(pi*(i%4)/4)))
a=tinsel('彩带_左墙',swag,origin=(-.515,1.3,1.06))
b=tinsel('彩带_门框',[(.49,1.80,2.14),(.485,1.55,2.07),(.485,1.25,2.10),(.485,1.0,2.08),(.482,.845,2.10),(.480,.835,1.7),(.482,.84,1.2),(.480,.83,.6),(.478,.82,.12)],origin=(.485,.84,2.1))
c=tinsel('彩带_地上',[(.478,.82,.12),(.462,.80,.035),(.38,.70,.032),(.27,.665,.042),(.14,.60,.042),(.02,.475,.042),(-.09,.47,.042),(-.17,.56,.042)],r=.026)
for o,amp in((a,.010),(b,.0035)):
    for f in range(0,N+4,3):
        g=1+3*math.exp(-abs(f-369)/8)*(f>352);o.rotation_euler=(amp*.6*fx.wob(f/30*.8,5)*g,amp*fx.wob(f/30*.9,8)*g,0);o.keyframe_insert('rotation_euler',frame=f)
for i in range(16):
    x,y=R.uniform(-.28,.30),R.uniform(-1.35,.4);an=R.uniform(0,pi);d=V((math.cos(an),math.sin(an),0))*R.uniform(.012,.026);s=V((-d.y,d.x,0)).normalized()*.0009;me=D.meshes.new('一丝')
    me.from_pydata([tuple(V((x,y,.0225))+k) for k in(-d-s,-d+s,s+V((0,0,.004)),-s+V((0,0,.004)),d+s,d-s)],[],[(0,1,2,3),(3,2,4,5)]);me.materials.append(gold if i%3 else red);fx.link(D.objects.new('一丝',me))

for n,dx in(('床头柜',.12),('床头灯',.10),('制氧机',.18),('氧气管',.18),('床架',.25),('枕头1',.25),('枕头2',.25),('毛毯',.25),('座机',.27)):O(n).location.x+=dx
O('灯_床头').location.x+=.10
for n in('制氧机','氧气管'):O(n).scale.z*=1.12
ph=O('座机')
def split_handset():
    """render script"""
    import bmesh
    bm=bmesh.new();bm.from_mesh(ph.data);bm.verts.ensure_lookup_table();seen=set();best=None
    for v in bm.verts:
        if v.index in seen:continue
        st=[v];seen.add(v.index);c=[]
        while st:
            x=st.pop();c.append(x)
            for e in x.link_edges:
                y=e.other_vert(x)
                if y.index not in seen:seen.add(y.index);st.append(y)
        if len(c)==386:best=set(x.index for x in c)
    me=ph.data.copy();b2=bmesh.new();b2.from_mesh(me);bmesh.ops.delete(b2,geom=[v for v in b2.verts if v.index not in best],context='VERTS')
    M=ph.matrix_basis.copy();M.translation.x=ph.location.x;piv=V((1.166+.27,2.70,.770));b2.transform(M);bmesh.ops.translate(b2,vec=-piv,verts=b2.verts);b2.to_mesh(me);b2.free()
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.index in best],context='VERTS');bm.to_mesh(ph.data);bm.free()
    o=fx.link(D.objects.new('听筒',me));o.location=piv;return o,piv
hs,hp=split_handset()

ha=(.235,.10,-.62);hd=V((.052,-.078,.0045))
for f,(d,a,k) in((311,((.27,-.10,.12),(-.25,.35,-.2),0)),(317,((.17,-.06,.075),(-.10,.25,-.35),0)),(322,((.03,-.005,.040),(.05,.12,-.45),1)),(326,((.0,.0,.004),(.02,.02,0),1)),(329,((.004,-.006,.006),(-.05,.03,-.03),1)),(332,((.0,.0,.001),(.018,0,.012),1)),(335,((0,0,.0008),(-.008,0,0),1)),(340,((0,0,0),(0,0,0),1))):
    hs.location=hp+V(d)+hd;hs.rotation_euler=V(a)+(V(ha) if k else V((0,0,0)));hs.keyframe_insert('location',frame=f);hs.keyframe_insert('rotation_euler',frame=f)
for h,f in((True,0),(False,311)):hs.hide_render=h;hs.keyframe_insert('hide_render',frame=f)

from mathutils import noise as MN
g=G('药袋纸');v=g.pos();nt=g.m.node_tree;c=g.mix(.62,g.img('P_Paper005_Color',g.pos(sc=(3,3,3))),(.80,.74,.62));sp_=g.noise(v,900,2);c=g.mix(g.mr(sp_,.60,.70,0,.25),c,(.40,.30,.19));gr=g.img('P_SurfaceImperfections015_Opacity',g.pos(sc=(3,3,3)));c=g.mix(g.mr(gr,.4,.95,0,.35),c,(.42,.31,.18))
nm=g.bump(g.noise(v,420,3),.18,.0004,g.nmap(g.img('P_Paper005_NormalGL',g.pos(sc=(4.2,4.2,4.2)),.05),1.7))
df=g.n('BsdfDiffuse');tl=g.n('BsdfTranslucent');gls=g.n('BsdfGlossy');gls.inputs['Roughness'].default_value=.48;m1=g.n('MixShader');m2=g.n('MixShader');m1.inputs[0].default_value=.42;m2.inputs[0].default_value=.045
g.L.new(c,df.inputs[0]);g.L.new(g.mix(1.,c,(1,.80,.55),'MULTIPLY'),tl.inputs[0])
for q in(df,tl,gls):g.L.new(nm,q.inputs['Normal'])
g.L.new(df.outputs[0],m1.inputs[1]);g.L.new(tl.outputs[0],m1.inputs[2]);g.L.new(m1.outputs[0],m2.inputs[1]);g.L.new(gls.outputs[0],m2.inputs[2]);g.L.new(m2.outputs[0],next(x for x in g.N if x.type=='OUTPUT_MATERIAL').inputs[0]);paper=g.m
bag=fx.link(D.objects.new('药袋',None));bag.location=(1.035,2.42,.737);bag.rotation_euler=(math.radians(-6),math.radians(1.6),math.radians(-22))
bw,bh,bd=.196,.226,.062
def ridge(p,s):return 1-abs(MN.noise(p*s))*2.2
def front(x,z):
    """render script"""
    u=max(0,min(1,x/bw+.5));v=max(0,min(1,z/bh));foot=min(1,z/.004)
    th=bd*((1-v)**.62)*(.80+.34*math.sin(pi*min(1,v*1.25)))*(min(1,u/.10)*min(1,(1-u)/.10))**.5*(.92+.08*foot)
    p=V((x,z*1.1,3.1));hi=v**1.4;cr=(.0020+.0042*hi)*max(0,ridge(V((x*1.5,z*.75,1.)),21)-.42)+.0018*max(0,ridge(p+V((5,2,0)),41)-.42)+.0050*MN.noise(p*8)*(1-.4*v)
    fold=0
    for xf,k,w in((-.052,-1,.0020),(.047,1,.0016),(.004,-.6,.0024)):fold+=k*.0017*math.exp(-((x-xf-.0035*math.sin(z*23+xf*40))/w)**2)
    bot=.0024*math.exp(-((z-.030-.0014*math.sin(x*37))/.0019)**2)+.0016*math.exp(-((z-.118+.004*MN.noise(p*12))/.0021)**2)
    dent=.0085*math.exp(-(((x-.055)/.030)**2+((z-.168)/.026)**2))
    return -.5*th-cr+fold+bot+dent
def sheet(name,x0,x1,z0,z1,fn,nx,nz,m,edge=0):
    vs=[];fs=[]
    for j in range(nz+1):
        for i in range(nx+1):
            x=x0+(x1-x0)*i/nx;z=z0+(z1-z0)*j/nz
            if edge and j==(0 if edge<0 else nz):z+=.0011*(1 if i%2 else -1)
            y=fn(x,z);vs.append((x,y,z))
    fs=[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i) for j in range(nz) for i in range(nx)];me=D.meshes.new(name);me.from_pydata(vs,[],fs);me.materials.append(m)
    for p in me.polygons:p.use_smooth=True
    o=fx.link(D.objects.new(name,me));o.parent=bag;return o
sheet('药袋_正',-bw/2,bw/2,0,bh,front,150,170,paper)
sheet('药袋_背',-bw/2,bw/2,0,bh,lambda x,z:-front(-x,z)*.9+.0002,70,80,paper)
for sg in(-1,1):
    vs=[];fs=[];nz_=60
    for k in range(nz_+1):
        z=bh*k/nz_;y0,y1=front(sg*bw/2*.999,z),-front(-sg*bw/2*.999,z)*.9;ym=(y0+y1)/2;dp=.020*(1-k/nz_)**.7+.002*math.sin(k*.7)
        vs+=[(sg*bw/2,y0-.012*(1-k/nz_)**.6,z),(sg*(bw/2-dp),ym,z),(sg*bw/2,y1+.012*(1-k/nz_)**.6,z)]
    fs=[(k*3+a,k*3+a+1,k*3+a+4,k*3+a+3) for k in range(nz_) for a in(0,1)];me=D.meshes.new('药袋_褶');me.from_pydata(vs,[],fs);me.materials.append(paper);fx.link(D.objects.new('药袋_褶',me)).parent=bag
FH=.034;flap=lambda x,z:front(x,min(bh,z))-.0014-.0070*min(1,(bh-z)/FH)**2*(.45+.55*math.sin(x*27+1.2)**2)-.0007
sheet('药袋_折口',-bw/2-.0006,bw/2+.0006,bh-FH,bh+.0010,flap,150,26,paper,edge=0)
q=D.objects['药袋_折口'].data
for k in range(151):
    for a in range(4):v_=q.vertices[a*151+k];v_.co.z+=(1-a/4)*(.0022*MN.noise(V((k*.05,1,2)))+.0009*MN.noise(V((k*.31,5,2))))
stl=fx.mat('订书钉',(.62,.62,.63),.25,1)
for x,a in((.012,.13),):
    cu=D.curves.new('钉','CURVE');cu.dimensions='3D';cu.bevel_depth=.00038;cu.bevel_resolution=2;q=cu.splines.new('POLY');q.points.add(3);z=bh-.016;y=flap(x,z)-.0005
    for k,(dx,dy) in enumerate(((-.0066,.0016),(-.0062,-.0003),(.0062,-.0003),(.0066,.0016))):q.points[k].co=(x+dx*math.cos(a),y+dy,z+dx*math.sin(a),1)
    cu.materials.append(stl);fx.link(D.objects.new('钉',cu)).parent=bag
g=G('标签纸');v=g.pos();c=g.mix(g.mr(g.noise(v,60,5),.45,.75,0,.35),(.80,.79,.74),(.58,.51,.40));g.L.new(c,g.P['Base Color']);g.P['Roughness'].default_value=.42;g.L.new(g.bump(g.noise(v,260,3),.12,.0004),g.P['Normal']);g.P['Transmission Weight'].default_value=0;lbm=g.m
tl=g.n('BsdfTranslucent');g.L.new(g.mix(1.,c,(1,.82,.58),'MULTIPLY'),tl.inputs[0]);mx=g.n('MixShader');mx.inputs[0].default_value=.30;g.L.new(fx.bsdf(lbm).outputs[0],mx.inputs[1]);g.L.new(tl.outputs[0],mx.inputs[2]);g.L.new(mx.outputs[0],next(x for x in g.N if x.type=='OUTPUT_MATERIAL').inputs[0])
LZ=.062;SK=.045
def lab(x,z):return front(x,z)*.80+front(x*.6,LZ+.04)*.20-.0016-.0150*max(0,(x-.050)/.0245)**2.2*max(0,(z-LZ-.056)/.030)**1.5-.0020*max(0,(-x-.060)/.014)**2
lbo=sheet('标签',-.0745,.0745,0,.086,lambda x,z:0,96,56,lbm)
for q in lbo.data.vertices:X=q.co.x;Z=LZ+q.co.z+SK*X;q.co=(X,lab(X,Z),Z)
def ink_mat(name,col,wornness):
    g=G(name);n=g.noise(g.pos(),520,4,.7);g.L.new(g.mix(g.mr(n,.60,.70,0,wornness),col,(.42,.38,.32)),g.P['Base Color']);g.P['Roughness'].default_value=.38;return g.m
ink=ink_mat('印墨',(.018,.017,.024),.7);teal=ink_mat('印绿',(.03,.20,.17),.8)
def printed(t,x,z,h,m,fn='NotoSansSC-Bold.otf',wide=1.):
    cu=D.curves.new('印',"FONT");cu.body=t;cu.font=T.font(fn);cu.size=h;cu.resolution_u=5;tmp=D.objects.new('_t',cu);S.collection.objects.link(tmp);bpy.context.view_layer.update();me=D.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()));D.objects.remove(tmp)
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.triangulate(bm,faces=bm.faces)
    for _ in range(2):
        L=[e for e in bm.edges if e.calc_length()>.0035]
        if L:bmesh.ops.subdivide_edges(bm,edges=L,cuts=1)
        bmesh.ops.triangulate(bm,faces=bm.faces)
    for q in bm.verts:X=x+q.co.x*wide;Z=LZ+z+q.co.y+SK*X;q.co=(X,lab(X,Z)-.00035,Z)
    bm.to_mesh(me);bm.free();me.materials.clear();me.materials.append(m);o=fx.link(D.objects.new('印_'+t,me));o.parent=bag;o.visible_shadow=False;return o
RG='NotoSansSC-Regular.otf';BD='NotoSansSC-Bold.otf';NR=.74
printed('Rx',-.069,.0725,.0110,teal,'NotoSerifSC-Bold.otf');printed('No. 4471-0926',-.054,.0735,.0072,ink,RG,NR);printed('12/26/2026',.022,.0735,.0072,ink,RG,NR)
printed('Carmelo Bonfiglio, 91',-.069,.0530,.0195,ink,BD,.735)
printed('CARDOLANE  40 MG  TABLET',-.069,.0420,.0088,ink,BD,NR);printed('TAKE ONE TABLET BY MOUTH AT BEDTIME',-.069,.0325,.0074,ink,RG,NR);printed('QTY 30',-.069,.0235,.0074,ink,RG,NR);printed('REFILLS: 0',-.040,.0235,.0078,ink,BD,NR)
bx=-.069
while bx<-.004:
    w_=R.choice((.00035,.00035,.0007,.0011));vs=[(bx+a,z) for a in(0,w_) for z in [LZ+.0045+k*.0014 for k in range(11)]];me=D.meshes.new('码');me.from_pydata([(x,lab(x,z+SK*x)-.00035,z+SK*x) for x,z in vs],[],[(k,k+1,k+12,k+11) for k in range(10)]);me.materials.append(ink);o=fx.link(D.objects.new('印码',me));o.parent=bag;o.visible_shadow=False;bx+=w_+R.choice((.0005,.0008,.0013))
printed('KEEP OUT OF REACH OF CHILDREN',.004,.0050,.0060,ink,RG,NR)

def put(src,loc,rz,sc=1.,rx=0,pick=None):
    P=[o for o in SC if o.get('src')==src and (pick is None or pick in o.name)];e=fx.link(D.objects.new(src,None));bpy.context.view_layer.update();q=[o.matrix_world@V(c) for o in P for c in o.bound_box];cx,cy=((min(p[i] for p in q)+max(p[i] for p in q))/2 for i in(0,1));z=min(p.z for p in q)
    for o in P:
        m=o.matrix_world.copy();fx.link(o) if not o.users_collection else None;o.parent=None;o.matrix_world=m;o.parent=e;o.matrix_parent_inverse.identity();o.matrix_basis=m;o.location-=V((cx,cy,z))
    e.location=loc;e.rotation_euler=(rx,0,rz);e.scale=(sc,)*3;print('摆',src,[round(max(p[i] for p in q)-min(p[i] for p in q),3) for i in range(3)]);return e
put('round_spectacles',(1.232,2.555,.7362),math.radians(38))

pg=G('药瓶橙塑');pg.P['Base Color'].default_value=(.80,.17,.015,1);pg.P['Transmission Weight'].default_value=.75;pg.P['Roughness'].default_value=.16;pg.P['IOR'].default_value=1.35;cap=fx.mat('瓶盖白',(.74,.73,.68),.42);wl=fx.mat('瓶签',(.72,.70,.64),.5);pil=fx.mat('药片',(.80,.77,.70),.7)
for x,y,h,tilt in((1.196,2.700,.066,0),(1.262,2.728,.082,0)):
    e=fx.link(D.objects.new('药瓶',None));e.location=(x,y,.7364);e.rotation_euler=(0,0,R.uniform(0,6))
    for o in(lathe('瓶身',[(.0001,.0),(.0145,.0),(.0158,.0014),(.0158,h),(.0146,h),(.0144,.0022),(.0001,.002)],pg.m),lathe('瓶盖',[(.0150,h-.002),(.0178,h-.002)]+[(.0178+.0004*(i%2),h+.0135*i/8) for i in range(9)]+[(.0168,h+.0150),(.0120,h+.0146),(.0001,h+.0144)],cap),lathe('瓶签',[(.01592,.010),(.01592,h-.010)],wl)):o.parent=e
    for i in range(26):
        q=lathe('片',[(.0001,-.0016),(.0034,-.0015),(.0040,-.0007),(.0040,.0007),(.0034,.0015),(.0001,.0016)],pil,16);q.parent=e;an=R.uniform(0,6.28);rr=R.uniform(0,.0095);q.location=(rr*math.cos(an),rr*math.sin(an),.005+i*.0011);q.rotation_euler=(R.uniform(-1,1),R.uniform(-1,1),0)

def cord_states(turns=70,rad=.0062):
    n=turns*9;port=(1.345,2.532,.757)
    st={'Basis':[port,(1.52,2.462,.796),(1.76,2.366,.858),(2.05,2.25,.95)],
        '松':[port,(1.44,2.46,.744),(1.58,2.36,.735),(1.86,2.28,.80)],
        '回':[port,(1.352,2.44,.744),(1.405,2.385,.744),(1.485,2.375,.744),(1.548,2.452,.752)]}
    st['紧']=[V(p)+V((0,0,z)) for p,z in zip(st['Basis'],(0,.010,.012,.0))];st['垂']=[V(p)+V((0,0,-z)) for p,z in zip(st['Basis'],(0,.034,.040,.0))];st['颤']=[V(p)+V(q) for p,q in zip(st['Basis'],((0,0,0),(.004,-.004,.012),(-.004,.003,-.010),(0,0,0)))]
    out={}
    for k,P in st.items():
        H=[(i/(len(P)-1),V(p)) for i,p in enumerate(P)];c=[fx.hermite(H,i/n) for i in range(n+1)];r=[];up=V((0,0,1))
        for i in range(n+1):
            tg=(c[min(n,i+1)]-c[max(0,i-1)]).normalized();u=tg.cross(up).normalized();w=u.cross(tg);q=2*pi*i/9;e=min(1,i/40,(n-i)/40);r.append(c[i]+(u*math.cos(q)+w*math.sin(q))*rad*e)
        out[k]=r
    return out
cs=cord_states();cu=D.curves.new('卷线','CURVE');cu.dimensions='3D';cu.bevel_depth=.0017;cu.bevel_resolution=1;sp=cu.splines.new('POLY');sp.points.add(len(cs['Basis'])-1)
for i,p in enumerate(cs['Basis']):sp.points[i].co=(*p,1)
g=G('卷线');v=g.pos();c=g.mix(g.mr(g.noise(v,24,6,.7),.40,.66),(.60,.52,.39),(.21,.145,.085));c=g.mix(g.mr(g.noise(v,300,3),.62,.72,0,.6),c,(.07,.05,.03));g.L.new(c,g.P['Base Color']);g.L.new(g.mr(g.noise(v,46,4),.35,.65,.20,.46),g.P['Roughness']);g.P['Coat Weight'].default_value=.25
cu.bevel_resolution=3;cu.materials.append(g.m);cord=fx.link(D.objects.new('卷线',cu));cord.shape_key_add(name='Basis')
for nm in('松','回','紧','垂','颤'):
    k=cord.shape_key_add(name=nm);k.slider_min=-3;k.slider_max=3
    for i,p in enumerate(cs[nm]):k.data[i].co=p
breath=lambda t:math.sin(2*pi*t/2.9+.35*math.sin(t*.9))
def shiver(k,fn):
    for f in range(0,N+2):k.value=fn(f/30);k.keyframe_insert('value',frame=f)
kb=cord.data.shape_keys.key_blocks;live=lambda t:1-fx.smooth((t*30-303)/7)
shiver(kb['垂'],lambda t:live(t)*max(0,.42+.55*breath(t)+.25*fx.wob(t*1.3,4)));shiver(kb['颤'],lambda t:live(t)*.45*fx.wob(t*2.6,7)+.5*math.exp(-max(0,t*30-326)/7)*(t*30>326)*math.sin((t*30-326)*1.1)*.4)
def pw(P):return lambda t:fx.hermite(P,t*30)
bk1=[(303,0),(309,.85),(312,1.05),(315,.95),(326,0),(327,0)];bk2=[(310,0),(311,0),(320,.45),(326,1),(328,1.02),(333,1),(334,1)]
shiver(kb['松'],pw(bk1));shiver(kb['回'],pw(bk2))

tb=O('氧气管');tb.shape_key_add(name='Basis');k=tb.shape_key_add(name='颤');k.slider_min=-3;k.slider_max=3
for i,v in enumerate(tb.data.vertices):
    s=max(0,min(1,(v.co.x+tb.location.x-1.54)/.42));k.data[i].co=v.co+V((0,.004*math.sin(2*pi*s),.013*math.sin(pi*s)))
shiver(k,lambda t:.7*breath(t)+.35*fx.wob(t*2.2,11))

gl=fx.mat('流量计管',(.9,1,.95),.05,trans=1,ior=1.2);bk=fx.mat('流量计底',(.85,.88,.84),.5,emit=(.6,1,.75),strength=.25);bal=fx.mat('浮子',(.75,.05,.02),.35,emit=(1,.12,.03),strength=.5);grn=fx.mat('绿灯亮',(.05,1,.25),.3,emit=(.05,1,.22),strength=26)
box('流量计底',(1.426,2.880,.860),(1.454,2.886,.995),bk)
import bmesh
def ball(n,p,r,m):
    q=bmesh.new();bmesh.ops.create_uvsphere(q,u_segments=20,v_segments=12,radius=r);me=D.meshes.new(n);q.to_mesh(me);me.materials.append(m)
    for x in me.polygons:x.use_smooth=True
    o=fx.link(D.objects.new(n,me));o.location=p;return o
fl=ball('浮子',(1.440,2.872,.93),.0078,bal)
for f in range(0,N+2):fl.location.z=.930+.017*breath(f/30+.25)+.0035*fx.wob(f/30*3,2);fl.keyframe_insert('location',index=2,frame=f)
for i in range(7):box('刻度',(1.427,2.8792,.872+i*.018),(1.434 if i%2 else 1.438,2.8799,.8735+i*.018),ink)
ld=ball('绿灯珠',(1.498,2.884,.897),.0062,grn);gp=D.lights.new('绿光','POINT');gp.color=(.1,1,.35);gp.energy=.30;gp.shadow_soft_size=.01;go=fx.link(D.objects.new('绿光',gp));go.location=(1.498,2.86,.905)

path=[(-20,(-.10,-1.80,.075)),(40,(-.09,-1.16,.066)),(90,(.02,-.34,.074)),(128,(.20,.46,.17)),(160,(.43,1.04,.60)),(188,(.535,1.25,.775)),(235,(.572,1.325,.805)),(285,(.594,1.355,.785)),(324,(.580,1.318,.785)),(341,(.50,1.12,.65)),(356,(.34,.77,.35)),(372,(.19,.43,.13)),(N+25,(.08,.17,.082))]
look_=[(-20,(.42,1.30,.17)),(40,(.45,1.45,.20)),(90,(.54,1.60,.26)),(128,(.70,1.85,.52)),(160,(.98,2.35,.77)),(188,(1.075,2.42,.838)),(228,(1.10,2.43,.832)),(262,(1.285,2.56,.812)),(300,(1.345,2.59,.80)),(326,(1.355,2.60,.79)),(341,(1.20,2.40,.68)),(356,(.80,1.85,.40)),(372,(.50,1.40,.20)),(N+25,(.42,1.20,.17))]
cam=fx.camera(N,path,look_,lens=[(-20,48),(90,50),(160,56),(188,64),(232,67),(262,66),(324,68),(356,50),(372,44),(N+25,44)],shake=1.0,seed=5)
ld_=bag.location+V((-.03,-.04,.10));foc=[(1,(-.0,-.75,.02)),(60,(.28,.50,.03)),(110,(.62,1.66,.4)),(150,ld_),(228,ld_),(258,(1.40,2.52,.80)),(330,(1.44,2.58,.79)),(352,(.55,1.55,.15)),(N,(.16,.62,.04))]
fx.snow((.25,.6,.75),(1.1,3.2,1.5),count=1500,fall=.035,wind=(.01,-.02),flake=.0011,seed=8,name='灰尘')

look.wear(.6,skip=('门框旧漆','门扇旧漆','旧铜','药袋','标签','印','订书','绒','毯边','卷线','彩带','小灯','绿灯','浮子','洞','薄荷','mint','锡纸','糖','Material_57','spectacles','clock'))
look.haze(.022,box=((-.54,-2.15,.0),(.545,2.55,2.38)),color=(.95,.96,1),aniso=.35)
look.camera(cam,focus=foc,depth=.13,frames=(1,N))

def only(light,names):
    c=D.collections.new('不照_'+light.name);light.light_linking.receiver_collection=c
    for o in S.objects:
        if any(o.name.startswith(n) for n in names):c.objects.link(o)
    for q in c.collection_objects:q.light_linking.link_state='EXCLUDE'
only(beam,('卧室门','门套和踢脚','把手','锁孔','药袋','标签','印_','钉','彩带_门框'))
only(O('灯_床头'),('卧室门','门套和踢脚'))

T.speak('Mel','你来一趟。',en='You come.',start=28,dur=46,light=False)
T.name_card('Mel',28,150,title='Mel Bonfiglio　黑手党家族的老教父，91岁')
T.speak('Mel','看着他们把我埋在 Concetta 旁边。',en='You see me into the ground next to Concetta.',start=78,dur=106,light=False)
T.speak('Mel','就我跟她两个人。',en='Just me and her.',start=188,dur=56,light=False)
T.speak('Mel','我的棺材里不能有别人。',en='Nobody else in the box.',start=248,dur=70,light=False)
S.frame_set(1)
T.finish(cam)
