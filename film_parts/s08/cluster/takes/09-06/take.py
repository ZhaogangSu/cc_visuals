import sys,os;R=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))));sys.path.insert(0,R+'/lib');from s09 import *
from s09 import _curves
import s09,bmesh,mad_detail as MD

N=255;begin(N);LX=-1.75;Y0=12.;hr=O['灵车_根'];RND=random.Random(906)
BR0,BR1=103,137
BLINK=[(172,183),(194,205),(216,227)]
def key(db,attr,fn,start=0):
    for f in range(start,N+2):setattr(db,attr,fn(f));db.keyframe_insert(attr,frame=f)
def integ(K,y0):
    """render script"""
    P=[y0]
    for f in range(1,N+4):P.append(P[-1]+spline(K,f-.5)/FPS)
    return lambda f:P[max(0,min(len(P)-1,int(f)))]+(f-int(f))*(P[min(len(P)-1,int(f)+1)]-P[min(len(P)-1,int(f))])
VC=[(0,5.2),(60,6.1),(101,6.3),(106,5.95),(134,2.5),(140,2.0),(147,2.0),(160,3.1),(185,6.0),(210,10.0),(235,14.),(256,16.5)]
tail=integ(VC,Y0)
VM=[(0,5.5),(55,6.4),(102,6.5),(112,6.45),(124,5.0),(134,2.7),(145,1.25),(160,.95),(185,.75),(212,.42),(256,.26)]
cy=integ(VM,Y0-8.35)

MD.no_people()
for a,b in(('停车_295','停车_293'),('停车_297','停车_296')):
    if a in O and b in O:O[a].data=O[b].data
MD.real_night(8,70,banks=False,mist=(16.,170.));MD.windows(6,72,dim=.16);MD.curb(6,72)

for o in list(O):
    if o.name.startswith('信号灯_') and '东南_' in o.name:o.hide_render=True
for n in('信号_XR','信号_XG','信号_MR','信号_MG'):
    t=D.materials[n].node_tree;t.animation_data_clear();t.nodes['Emission'].inputs[1].default_value=.02
for k in range(69,85):
    g=0 if k<=77 else 186+(k-78)*11
    for o in [o for o in O if o.name.startswith(f'信号灯_{k}_西北_')]:
        red='_R' in o.name or '亮R' in o.name;on=(lambda f,red=red,g=g:float((f<g)==red))
        if o.type=='LIGHT':
            o.data=o.data.copy();o.data.animation_data_clear();o.data.energy=36*on(g if g else 1);b=[(0,on(0)*36),(max(1,g),on(g)*36)]
            for f,v in b:o.data.energy=v;o.data.keyframe_insert('energy',frame=f)
            for fc in _curves(o.data.animation_data.action):
                for q in fc.keyframe_points:q.interpolation='CONSTANT'
        elif '亮' in o.name:
            o.animation_data_clear();c=(260,14,7) if red else (14,200,80);m=1. if o.name.endswith('0.62') else .011
            for f in(0,max(1,g)):v=on(f)*m;o.color=(c[0]*v,c[1]*v,c[2]*v,1);o.keyframe_insert('color',frame=f)
            for fc in _curves(o.animation_data.action):
                for q in fc.keyframe_points:q.interpolation='CONSTANT'

slip=lambda f:math.exp(-max(0,f-BR0-4)/13)*math.sin(max(0,f-BR0-4)*.235)*sm(f,BR0+4,BR0+9)
lane=lambda f:LX+.05*noise.noise(V((f*.02,1.5,0)))
hr.rotation_mode='XYZ';z0=hr.location.z;rz=hr.rotation_euler.z
def ride():
    """render script"""
    P=[];a=v=0.;w=math.tau*1.35;zt=.26;h=1/FPS/8;K=math.radians(1.05)/3.6
    for f in range(0,N+4):
        P.append(a);ac=(spline(VC,f+.5)-spline(VC,f-.5))*FPS
        for _ in range(8):v+=(-2*zt*w*v-w*w*(a+K*ac))*h;a+=v*h
    return P
PIT=ride();squat=lambda f:PIT[max(0,min(len(PIT)-1,int(f)))]
def pose(f):
    y=tail(f)+3.74;s=.20*slip(f);w=math.radians(3.6)*slip(f)
    return (lane(f)+s,y,z0+.006*noise.noise(V((f*.22,7,0)))),(0.,0.,rz-w)
def body(f):return (-squat(f),-.004*noise.noise(V((f*.17,3,0)))+.022*slip(f-3),0.)
bpy.context.view_layer.update()
bake(hr,N,pose,('location','rotation_euler'))
HB=O['HEARSE_BODY'];sn=O['灵车_顶雪'];mw=sn.matrix_world.copy();sn.parent=HB;sn.matrix_parent_inverse=HB.matrix_world.inverted();sn.matrix_basis=mw
HB.rotation_mode='XYZ';bake(HB,N,body,('rotation_euler',))
for n in('FL','FR','RL','RR'):
    w=O['WHEEL_'+n];w.rotation_mode='XYZ';w0=w.rotation_euler.copy();bake(w,N,lambda f:(w0.x-(tail(f)-Y0)/.3815,w0.y,w0.z),('rotation_euler',))
for m in D.materials:
    a=m.node_tree and m.node_tree.animation_data
    for d in(a.drivers if a else ()):
        if 'TRACK_Y' in d.data_path:d.driver.expression='v-2.33'

XS=[(tail(f)+1.41,pose(f)[0][0]-math.sin(pose(f)[1][2]-rz)*-2.33) for f in range(0,N+2,3)]
for m in D.materials:
    t=m.node_tree;n=t and t.nodes.get('TRACK_X')
    if not n:continue
    n.outputs[0].driver_remove('default_value');g=t.nodes.new('ShaderNodeNewGeometry');sp=t.nodes.new('ShaderNodeSeparateXYZ');t.links.new(g.outputs['Position'],sp.inputs[0]);y0,y1=XS[0][0],XS[-1][0]
    mr=t.nodes.new('ShaderNodeMapRange');t.links.new(sp.outputs[1],mr.inputs[0]);mr.inputs[1].default_value=y0;mr.inputs[2].default_value=y1;c=t.nodes.new('ShaderNodeFloatCurve');t.links.new(mr.outputs[0],c.inputs['Value']);cu=c.mapping.curves[0];pt=lambda x:max(0,min(1,.5+(x-LX)))
    cu.points[0].location=(0,pt(XS[0][1]));cu.points[-1].location=(1,pt(XS[-1][1]))
    for y,x in XS[1:-1]:cu.points.new((y-y0)/(y1-y0),pt(x))
    c.mapping.update();a=t.nodes.new('ShaderNodeMath');a.operation='ADD';t.links.new(c.outputs[0],a.inputs[0]);a.inputs[1].default_value=LX-.5
    for l in list(n.outputs[0].links):t.links.new(a.outputs[0],l.to_socket)
S.frame_set(1);MD.hearse_detail(frames=N,crust=0.,drops=0)
o=O.get('排气白气')
if o:
    for v in o.data.vertices:v.co+=V((.04,.08,.36))
    for k,q in(('op',.45),('r1',.72)):
        a=o.data.attributes[k].data;v=[0.]*len(a);a.foreach_get('value',v);a.foreach_set('value',[x*q for x in v])
def plate_snow():
    """render script"""
    I=hr.matrix_world.inverted();P=[I@(o.matrix_world@o.data.vertices[v].co) for o in hr.children_recursive if o.type=='MESH' for p in o.data.polygons if o.data.materials and o.data.materials[p.material_index] and 'plate_bg' in o.data.materials[p.material_index].name for v in p.vertices];P=[p for p in P if p.y>2]
    if not P:return print('没找到牌照')
    x0,x1,z0,z1=min(p.x for p in P),max(p.x for p in P),min(p.z for p in P),max(p.z for p in P);y=max(p.y for p in P);n=60;vs=[];T=[]
    for j in range(n//2):
        for i in range(n):
            u=i/(n-1);v=j/(n//2-1);h=.62+.30*math.sin(u*2.6+.4)+.22*noise.noise(V((u*3,v*2,5)))+.10*noise.noise(V((u*11,v*7,1)))-v*1.05+.25*u*(1-v);k=max(0,min(1,h*2.4));k*=min(1,min(u,1-u,v+.02)*16);T.append(k);vs.append((x1+.012-(x1-x0+.024)*u,y+.001+.016*k**.7*(1+.5*noise.noise(V((u*9,v*6,3)))),z0-.012+(z1-z0+.02)*v))
    fs=[(j*n+i,j*n+i+1,(j+1)*n+i+1,(j+1)*n+i) for j in range(n//2-1) for i in range(n-1) if max(T[j*n+i],T[j*n+i+1],T[(j+1)*n+i+1],T[(j+1)*n+i])>.06]
    me=D.meshes.new('牌照糊雪');me.from_pydata(vs,[],fs);me.materials.append(MD.snowm());me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));o=O.new('牌照糊雪',me);S.collection.objects.link(o);d=O['DOOR_REAR'];o.parent=d;o.matrix_parent_inverse=d.matrix_world.inverted()@hr.matrix_world
plate_snow()
MD.snow_dust(frames=N,amount=.8,wheels=((-.81,2.33),(.81,2.33)))

brake=lambda f:sm(f,BR0-1,BR0+1)*(1-sm(f,BR1-1,BR1+3))
blink=lambda f:max(sm(f,a-1,a+1)*(1-sm(f,b-1,b+2)) for a,b in BLINK)
dist=lambda f:max(1.,tail(f)-cy(f))
gone=lambda f:1-sm(f,243,253)
FR=range(0,N+2)
O['HEARSE_ROOT'].id_properties_ui('tail').update(max=5.,soft_max=5.)
s09.lamps(tail=[(f,(1+4*sm(dist(f),12,40))*gone(f)) for f in FR],brake=[(f,.62*brake(f)) for f in FR],turn_r=[(f,.8*blink(f)) for f in FR],
    head=[(0,1.),(226,1.),(252,0.)],plate=[(0,.25),(226,.25),(248,0.)],drl=.2,salt=.85,wet=.6,dust=.3,frost=.35,tint=.2)

CX=[(0,.35),(50,-.15),(100,-1.35),(125,-2.0),(150,-2.15),(200,-1.9),(256,-1.75)];CZ=[(0,.78),(60,.68),(103,.62),(122,.60),(150,.68),(200,.92),(256,1.38)]
pos=[(f,(spline(CX,f),cy(f),spline(CZ,f))) for f in range(0,N+3,2)]
jolt=lambda f:math.exp(-max(0,f-BR0-4)/7)*math.sin(max(0,f-BR0-4)*.55)*(f>BR0+4)
def aim(f,p):
    d=max(6.,tail(f)-p[1]);w=1-sm(f,172,212);z=(.93*w+spline([(0,1.),(200,1.),(256,1.75)],f)*(1-w));h=min(d,14.);return (lane(f)-(p[0]-LX)*.10*w,p[1]+h,z-.05*jolt(f))
look=[(f,aim(f,p)) for f,p in pos]
focus=[(f,(p[0],p[1]+min(24,max(1.2,tail(f)-p[1]-.05)),p[2])) for f,p in pos]
cam=camera(N,pos,look,lens=[(0,48),(103,50),(170,52),(256,58)],fstop=[(0,1.2),(180,1.2),(256,1.8)],focus=focus,shake=1.0,seed=6)

def gn(name,build):
    g=D.node_groups.new(name,'GeometryNodeTree');g.interface.new_socket('G',in_out='OUTPUT',socket_type='NodeSocketGeometry');n=g.nodes;L=g.links.new
    class B:
        def nd(s,t,**k):
            x=n.new(t);[setattr(x,a,v) for a,v in k.items()];return x
        def put(s,v,i):
            if isinstance(v,(int,float,tuple)):i.default_value=v
            else:L(v,i)
        def rv(s,a,b,seed,ty='FLOAT_VECTOR'):
            r=s.nd('FunctionNodeRandomValue',data_type=ty);i=[k for k in r.inputs if k.enabled];i[0].default_value=a;i[1].default_value=b;r.inputs['Seed'].default_value=seed;return [k for k in r.outputs if k.enabled][0]
        def vm(s,op,*a):
            x=s.nd('ShaderNodeVectorMath',operation=op)
            for i,v in enumerate(a):s.put(v,x.inputs['Scale'] if op=='SCALE' and i==1 else x.inputs[i])
            return x.outputs[0]
        def m(s,op,*a):
            x=s.nd('ShaderNodeMath',operation=op);[s.put(v,x.inputs[i]) for i,v in enumerate(a)];return x.outputs[0]
        def sep(s,v):
            x=s.nd('ShaderNodeSeparateXYZ');L(v,x.inputs[0]);return x.outputs
        def com(s,*a):
            x=s.nd('ShaderNodeCombineXYZ');[s.put(v,x.inputs[i]) for i,v in enumerate(a)];return x.outputs[0]
    b=B();cnt,p,r=build(b);ml=b.nd('GeometryNodeMeshLine');ml.inputs['Count'].default_value=cnt;sp=b.nd('GeometryNodeMeshToPoints');L(ml.outputs[0],sp.inputs[0]);L(p,sp.inputs['Position']);L(r,sp.inputs['Radius'])
    io=b.nd('GeometryNodeSetMaterial');L(sp.outputs[0],io.inputs[0]);io.inputs['Material'].default_value=D.materials['雪花'];L(io.outputs[0],b.nd('NodeGroupOutput').inputs[0])
    o=O.new(name,D.meshes.new(name));S.collection.objects.link(o);o.modifiers.new('GN','NODES').node_group=g;o.visible_shadow=False;o.visible_diffuse=False;o.visible_glossy=False;return o
def flakes(name,lo,hi,cnt,r0,r1,seed,v0=(.25,-1.1,-1.5),v1=(1.0,-.3,-.9)):
    def f(b):
        t=b.nd('GeometryNodeInputSceneTime').outputs['Seconds'];p=b.vm('ADD',b.rv(lo,hi,seed),b.vm('SCALE',b.rv(v0,v1,seed+1),t));ph=b.rv((0,0,0),(6.28,6.28,6.28),seed+2);tv=b.vm('SCALE',(2.6,2.1,0.),t)
        p=b.vm('WRAP',b.vm('ADD',p,b.vm('MULTIPLY',b.vm('SINE',b.vm('ADD',tv,ph)),(.10,.10,0.))),hi,lo);x=b.sep(p);r=b.rv(r0,r1,seed+3,'FLOAT')
        for i in range(3):
            r=b.m('MULTIPLY',r,b.m('GREATER_THAN',x[i],lo[i]+.1));r=b.m('MULTIPLY',r,b.m('LESS_THAN',x[i],hi[i]-.1))
        return cnt,p,r
    return gn(name,f)

ye=cy(N)
MD.near_snow(box=((-1.6,.8,-1.),(1.6,9.,1.8)),n=2600,follow=cam,r=(.0022,.006))
flakes('中雪',(-9.,Y0-9,0.),(6.,ye+50,9.),24000,.007,.014,70)
def puff(name,c,half,f0,cnt,seed,up=1.1,out=.9,vy=0.,r=(.0015,.0055)):
    """render script"""
    def f(b):
        t=b.m('MAXIMUM',b.m('SUBTRACT',b.nd('GeometryNodeInputSceneTime').outputs['Seconds'],f0/FPS),0.);e=b.m('MULTIPLY',b.m('SUBTRACT',1.,b.m('EXPONENT',b.m('MULTIPLY',t,-3.4))),.30)
        p=b.vm('ADD',b.rv(tuple(c[i]-half[i] for i in range(3)),tuple(c[i]+half[i] for i in range(3)),seed),b.vm('SCALE',b.rv((-out,vy-out,.1),(out,vy+out,up*2.4),seed+1),e));p=b.vm('ADD',p,b.com(b.m('MULTIPLY',t,.15),b.m('MULTIPLY',t,-.2),b.m('MULTIPLY',b.m('MULTIPLY',t,t),-.42)))
        k=b.m('MULTIPLY',b.m('GREATER_THAN',t,.001),b.m('MAXIMUM',b.m('SUBTRACT',1.,b.m('MULTIPLY',t,.62)),0.));return cnt,p,b.m('MULTIPLY',b.rv(*r,seed+2,'FLOAT'),k)
    return gn(name,f)
for i,f in enumerate(range(BR0+2,BR0+20,3)):
    for s in(-1,1):puff(f'刹车雪_{i}{s}',(LX+s*.85+.20*slip(f),tail(f)+1.3,.14),(.14,.25,.03),f,620,200+i*10+s,up=1.5*(1-i/8),out=1.5,vy=2.2*(1-i/7))
def slab():
    """render script"""
    m=D.materials['雪'];r=random.Random(17)
    for i in range(22):
        bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=2,radius=1);k=r.uniform(.018,.062)
        for v in bm.verts:v.co*=1+.35*noise.noise(v.co*1.3+V((i*3.1,0,0)))
        me=D.meshes.new('雪块');bm.to_mesh(me);bm.free();me.materials.append(m);me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));o=O.new('雪块',me);S.collection.objects.link(o);o.scale=(k*1.5,k,k*.75)
        f0=BR0+13+r.uniform(0,10)+(i%3)*2;x=r.uniform(-.62,.62);p0=V((LX+x,tail(f0)-.02,1.86+r.uniform(-.02,.04)));v=V((r.uniform(-.15,.15),spline(VC,f0)*.75-r.uniform(.15,.7),r.uniform(0,.35)));R0=V([r.uniform(-4,4) for _ in range(3)])
        T=(v.z+math.sqrt(v.z*v.z+2*9.8*(p0.z-.13)))/9.8
        def g(f):
            t=max(0,min(T,(f-f0)/FPS));return p0+v*t+V((0,0,-4.9*t*t)),R0*t
        o.rotation_mode='XYZ';bake(o,N,g,('location','rotation_euler'));step(o,'hide_render',0,True);step(o,'hide_render',int(f0),False)
        if i%2==0:e=p0+v*T;puff(f'块落_{i}',(e.x,e.y,.13),(.05,.05,.01),f0+T*FPS,170,500+i*4,up=.7,out=.7)
slab()
def squall():
    """render script"""
    r=random.Random(31);B=[];ye=cy(256)
    for i in range(46):
        f=r.uniform(196,250);B.append(((f-1)/30,r.uniform(2.4,3.6),V((r.uniform(-9,5),ye+r.uniform(15,30),r.uniform(.2,1.6))),V((r.uniform(1.6,3.2),r.uniform(-1.4,-.4),r.uniform(-.1,.4))),r.uniform(.7,1.3),r.uniform(2.0,3.4),r.random(),(.30+.6*sm(f,205,240))*r.uniform(.7,1.1)))
    MD._puffs('横风雪幕',B,.35,.10)
    fl=flakes('横风雪片',(-11.,ye+9,0.),(8.,ye+34,6.),30000,.006,.013,90,v0=(2.2,-1.8,-1.5),v1=(4.2,-.6,-.7));g=fl.modifiers[0].node_group;mp=next(n for n in g.nodes if n.type=='MESH_TO_POINTS');q=mp.inputs['Radius'].links[0].from_socket;v=g.nodes.new('ShaderNodeValue');m=g.nodes.new('ShaderNodeMath');m.operation='MULTIPLY';g.links.new(q,m.inputs[0]);g.links.new(v.outputs[0],m.inputs[1]);g.links.new(m.outputs[0],mp.inputs['Radius'])
    key(v.outputs[0],'default_value',lambda f:sm(f,205,244));lin(g)
squall()
def crumbs(cnt=5200):
    """render script"""
    from mathutils.bvhtree import BVHTree
    o=O['真雪街'];bv=BVHTree.FromObject(o,bpy.context.evaluated_depsgraph_get());MI=o.matrix_world.inverted();r=random.Random(71);bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=2,radius=1);B0=[v.co.copy() for v in bm.verts];F0=[[v.index for v in f.verts] for f in bm.faces];bm.free()
    SH=[[p*(1+.55*noise.noise(p*1.4+V((k*5.3,0,0)))+.16*noise.noise(p*4.+V((k,2,0)))) for p in B0] for k in range(9)];vs=[];fs=[];mi=[]
    for _ in range(cnt):
        x=LX+r.choice((-1,1))*(.81+r.choice((-1,1))*abs(r.gauss(.24,.09))) if r.random()<.72 else r.uniform(-5.5,3.5);y=Y0-8+44*r.random();h=bv.ray_cast(MI@V((x,y,3)),V((0,0,-1)))[0]
        if not h:continue
        k=.006+.030*r.random()**3.2;R_=Matrix.Rotation(r.uniform(0,6.28),3,V((r.gauss(0,1),r.gauss(0,1),r.gauss(0,1))).normalized());sq=V((r.uniform(.8,1.5),1,r.uniform(.5,.9)));b=len(vs);vs+=[tuple(h+V((0,0,k*.25))+R_@V((p.x*sq.x,p.y,p.z*sq.z))*k) for p in SH[r.randrange(9)]];fs+=[[b+i for i in f] for f in F0];mi+=[r.choices((0,1,2),(5,3,2))[0]]*len(F0)
    me=D.meshes.new('冰碴');me.from_pydata(vs,[],fs);[me.materials.append(m) for m in(MD.snowm(),MD.dirtym(),MD.ice())];me.polygons.foreach_set('material_index',mi);c=O.new('冰碴',me);S.collection.objects.link(c);c.matrix_world=o.matrix_world
crumbs()
for o in[hr,*hr.children_recursive]:step(o,'hide_render',0,o.hide_render);step(o,'hide_render',253,True)
s09.subs('09-06',cam)
