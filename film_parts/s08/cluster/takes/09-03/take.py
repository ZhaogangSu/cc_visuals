"""render script"""
import math as _m,sys,os;R=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))));sys.path.insert(0,R+'/lib');from s09 import *
N=360;begin(N);S.render.film_transparent=False;rnd=random.Random(903)
def nz(t,k=0.):return noise.noise(V((t,k*17.3+.5,k*3.7+.2)))
def mk(name,vs,fs,m=None):
    me=D.meshes.new(name);me.from_pydata(vs,[],fs);me.update();o=O.new(name,me);S.collection.objects.link(o)
    if m:me.materials.append(m)
    return o
def node_mat(name):
    m=D.materials.new(name);m.use_nodes=True;t=m.node_tree;t.nodes.clear();return m,t,t.nodes,t.links
def math(t,op,a,b=None,clamp=False):
    n=t.nodes.new('ShaderNodeMath');n.operation=op;n.use_clamp=clamp
    for i,x in enumerate((a,b)):
        if x is None:continue
        if isinstance(x,(int,float)):n.inputs[i].default_value=x
        else:t.links.new(x,n.inputs[i])
    return n.outputs[0]
def rng(t,x,a,b,c,d,smooth=False):
    n=t.nodes.new('ShaderNodeMapRange');n.interpolation_type='SMOOTHSTEP' if smooth else 'LINEAR';t.links.new(x,n.inputs[0])
    for i,v in enumerate((a,b,c,d)):n.inputs[i+1].default_value=v
    return n.outputs[0]
def emis(name,c,e,cam_only=False):
    m,t,n,l=node_mat(name);o=n.new('ShaderNodeOutputMaterial');x=n.new('ShaderNodeEmission');x.inputs[0].default_value=(*c,1);x.inputs[1].default_value=e;l.new(x.outputs[0],o.inputs[0]);m.cycles.emission_sampling='NONE';return m

def part(n):return next((o for o in O if o.name==n),None) or next(o for o in O if o.name.split('.')[0]==n)
def kids(n):return [o for o in part(n).children_recursive if o.type=='MESH']
PR=dict(coffin=kids('HERO_CASKET'),rose=[o for o in kids('ROSES_ROOT') if o.name.startswith('ROSE_')])
def span(L):
    P=[o.matrix_world@V(c) for o in L for c in o.bound_box];return [V([f(q[i] for q in P) for i in range(3)]) for f in(min,max)]
bpy.context.view_layer.update()
_h,_f=span([part('LID_HEAD_SHELL')]),span([part('LID_FOOT_SHELL')]);CO=dict(seam_y=(_h[1].y+_f[0].y)/2,rim_z=_f[0].z,rim_x=_f[1].x,top=_f[1].z)
from mathutils.bvhtree import BVHTree
def _bvh():
    bpy.context.view_layer.update();dep=bpy.context.evaluated_depsgraph_get();vs=[];fs=[]
    for o in PR['coffin']:
        e=o.evaluated_get(dep);me=e.to_mesh();b=len(vs);vs+=[o.matrix_world@v.co for v in me.vertices];fs+=[[b+i for i in q.vertices] for q in me.polygons];e.to_mesh_clear()
    return BVHTree.FromPolygons(vs,fs)
BV=_bvh()
def cast(p,d):
    """render script"""
    h=BV.ray_cast(V(p),V(d).normalized());return (False,None,None) if h[0] is None else (True,h[0],h[1] if h[1].dot(V(d))<0 else -h[1])

for q in kids('HERO_CASKET'):
    if q.name.startswith(('LID_HEAD_PUFF','LID_HEAD_TUFT','LID_HEAD_BUTTONS','LID_FOOT_PUFF','LID_FOOT_TUFT','LID_FOOT_BUTTONS','LINING_','THROW','MATTRESS','PILLOW','PINE_','BOARD_','VELVET_SHEET','TACK_','CRANK','CASKET_UNDER','CASKET_INNER')):q.hide_render=True
PR['coffin']=[q for q in PR['coffin'] if not q.hide_render];BV=_bvh()

RING=[(3.6,5.6,.60),(6.6,8.6,.85),(9.6,11.6,1.15)]
def ring(f):
    t=(f-1)/FPS;v=0.
    for a,b,k in RING:
        if a<=t<=b+.2:
            q=t-a;v=k*sm(t,a,a+.12)*(1-sm(t,b,b+(.03 if b>11 else .22)))*(.86+.14*_m.cos(2*_m.pi*q/1.0)**2)*(.93+.07*nz(t*11,4))
            if b>11:v*=.80+.20*sm(t,10.,11.3)
    return v
def buzz(f):
    t=(f-1)/FPS
    return max([0]+[sm(t,a,a+.05)*(1-sm(t,b,b+.05)) for a,b,_ in RING])
def tail(f):return 1-sm((f-1)/FPS,11.55,11.62)

for o in list(O):
    if o.type=='LIGHT':o.hide_render=True
def curve_e(o,fn):
    for f in range(0,N+2,1):o.data.energy=fn(f);o.data.keyframe_insert('energy',frame=f)
    lin(o.data)
def on(n,e,c=None):
    o=O[n];o.hide_render=False;o.data.energy=e
    if c:o.data.color=c
    return o
for n,e in(('屏漏光_中控',.12),('屏漏光_仪表',.25),('屏漏光_空调',.06),('屏漏光_脚窝左',.10),('屏漏光_脚窝右',.06),('手机漏光',.25)):on(n,e)
on('雪地反光前',9,(.62,.72,1.));on('雪地反光左',12,(1,.70,.45));on('雪地反光右',1.5,(.72,.8,1.))
for n in('雪地反光前','雪地反光左','雪地反光右'):curve_e(O[n],lambda f,e=O[n].data.energy:e*tail(f)*(1-.8*sm((f-1)/FPS,1.2,2.2)))
curve_e(on('后厢垫光',1,(.55,.68,1.)),lambda f:.035*tail(f))

from props09 import phone
for q in D.materials:
    if q.name.startswith('N_') and ('中控' in q.name or '屏' in q.name) and '手机' not in q.name and q.node_tree:
        for nd in q.node_tree.nodes:
            if nd.type=='EMISSION' and not nd.inputs[1].is_linked:nd.inputs[1].default_value*=.25
_e=O.new('手机插着',None);S.collection.objects.link(_e)
_e.matrix_world=Matrix.Translation(part('MOUNT_phone').matrix_world.translation+V((.0005,0,-.001)))@Matrix(((-.9903,.0337,-.135),(-.1392,-.2396,.9609),(0,.9703,.2419))).to_4x4()
PH=phone.build('his',like=_e,power=.4);part('面板_灰').hide_render=True
phone.animate(PH,N,talk=[(.8,3.8,.8),(5.2,7.7,.9),(8.4,11.5,.9)],t0='06:14')

V_CAR=9.0
GAP=13.5
def lamp_y(f,k):return -30+V_CAR*(f-1)/FPS-k*GAP

for k,x in((0,-3.2),(1,3.4)):
    o=on(f'路灯_{k:02d}',1);o.data.color=(1,.56,.22);o.parent=None
    def y(f,k=k):return ((V_CAR*(f-1)/FPS+k*GAP+9)%(2*GAP))-GAP
    for f in range(0,N+2):
        yy=y(f);o.location=(x,yy,5.6);o.rotation_euler=(V((0,0,1.1))-o.location).to_track_quat('-Z','Y').to_euler();o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_euler',frame=f)
        o.data.energy=420*sm(GAP-abs(yy),0,5)*tail(f)*(1-.85*sm((f-1)/FPS,1.0,2.0));o.data.keyframe_insert('energy',frame=f)
    lin(o);lin(o.data)

for k in(0,1):
    o=on(f'棺盖流光_{k}',1);o.data.color=(1,.60,.27) if k==0 else (1,.66,.36);o.data.size=.42;o.data.size_y=.045;o.visible_camera=False;q=o.rotation_euler.copy()
    for f in range(0,N+2):
        u=(((f-1)/FPS+.55+k*1.5)%3.0)/1.9;yy=.3+u*3.4;o.location=(-.24 if k==0 else .22,yy,1.765);o.rotation_euler=(0,-.32 if k==0 else .32,0);o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_euler',frame=f)
        o.data.energy=.55*sm(u,.0,.22)*(1-sm(u,.80,1.))*tail(f) if u<1 else 0;o.data.keyframe_insert('energy',frame=f)
    lin(o);lin(o.data)

W=O.new('窗外',None);S.collection.objects.link(W);bake(W,N,lambda f:V((0,V_CAR*(f-1)/FPS,0)))
TR=V_CAR*N/FPS
mL=emis('街灯芯',(1,.47,.13),38);mW1=emis('橱窗暖',(1,.45,.14),.42);mW2=emis('橱窗冷',(.42,.66,1),.45);mW3=emis('橱窗红',(1,.10,.06),.6);mF=emis('楼上的窗',(1,.62,.3),.55)
for m in(mW1,mW2,mW3):
    t=m.node_tree;x=t.nodes['Emission'];g=t.nodes.new('ShaderNodeNewGeometry');tc=t.nodes.new('ShaderNodeTexCoord');a=t.nodes.new('ShaderNodeTexNoise');a.inputs['Scale'].default_value=1.5;a.inputs['Detail'].default_value=1;t.links.new(tc.outputs['Object'],a.inputs['Vector'])
    z=t.nodes.new('ShaderNodeSeparateXYZ');t.links.new(tc.outputs['Object'],z.inputs[0]);e=x.inputs[1].default_value
    t.links.new(math(t,'MULTIPLY',math(t,'MULTIPLY',rng(t,a.outputs[0],.30,.72,.35,1.5),rng(t,z.outputs[2],.7,3.4,1.5,.35)),e),x.inputs[1])
def kid(o):o.parent=W;o.visible_shadow=False;o.visible_diffuse=False;return o
import bmesh
bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=2,radius=.17);me=D.meshes.new('街灯芯');bm.to_mesh(me);bm.free();me.materials.append(mL)
for i in range(18):
    for x in(-6.5,7.2):
        o=O.new('街灯芯',me);S.collection.objects.link(o);o.location=(x,-i*GAP-(4 if x>0 else 0)+4,6.6);kid(o)
vs,fs,mi,ed=[],[],[],[]
def quad(x,y0,y1,z0,z1,m):
    b=len(vs);k=6
    for a in range(k+1):
        for c in range(k+1):vs.append((x,y0+(y1-y0)*a/k,z0+(z1-z0)*c/k));ed.append((_m.sin(_m.pi*a/k)*_m.sin(_m.pi*c/k))**.8)
    for a in range(k):
        for c in range(k):q=b+a*(k+1)+c;fs.append((q,q+1,q+k+2,q+k+1));mi.append(m)
for sd in(-1,1):
    y=4.
    while y>-TR-60:
        w=rnd.uniform(2.6,5)
        if rnd.random()<.42:quad(sd*rnd.uniform(10.5,11.2),y-w,y,.5,rnd.uniform(2.7,3.4),0)
        if rnd.random()<.16:quad(sd*11.4,y-w*.6,y-w*.25,rnd.choice((6,9.4,12.8)),14.4,3)
        y-=w+rnd.uniform(2,8)
o=mk('橱窗',vs,fs)
for m in(mW1,mW2,mW3,mF):
    o.data.materials.append(m);t=m.node_tree;x=t.nodes['Emission'];va=t.nodes.new('ShaderNodeVertexColor');va.layer_name='h';so=x.inputs[1].links[0].from_socket if x.inputs[1].is_linked else x.inputs[1].default_value;t.links.new(math(t,'MULTIPLY',va.outputs[0],so),x.inputs[1])
o.data.polygons.foreach_set('material_index',mi);at=o.data.color_attributes.new('h','FLOAT_COLOR','POINT')
for i,h in enumerate(ed):at.data[i].color=(h,h,h,1)
kid(o)

mK=[emis('点_暖',(1,.52,.2),9),emis('点_红',(1,.05,.02),5),emis('点_冷',(.6,.8,1),5)]
for k in range(3):
    bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=1,radius=.055);me=D.meshes.new('光点');bm.to_mesh(me);bm.free();me.materials.append(mK[k])
    for i in range((46,12,8)[k]):
        o=O.new('光点',me);S.collection.objects.link(o);o.location=(rnd.choice((-1,1))*rnd.uniform(3.2,10.4),rnd.uniform(-TR-50,0),rnd.uniform(.7,4.5));kid(o)

mB=D.materials.new('楼影');mB.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.03,.025,.03,1)
o=mk('楼',[(s*12,y,z) for s in(-1,1) for y,z in((20,0),(20,60),(-TR-80,60),(-TR-80,0))],[(0,1,2,3),(4,5,6,7)],mB);kid(o)
mS=D.materials.new('雪地');b=mS.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(.75,.78,.85,1);b.inputs['Roughness'].default_value=.9;b.inputs['Emission Color'].default_value=(.8,.55,.36,1);b.inputs['Emission Strength'].default_value=.05
o=mk('雪地',[(-12,20,.01),(12,20,.01),(12,-TR-80,.01),(-12,-TR-80,.01)],[(0,1,2,3)],mS);o.parent=W

VS=V((0,V_CAR,-1.5));vs=[];fs=[]
for i in range(26000):
    x=rnd.uniform(-7,7);y=rnd.uniform(-TR-28,2);z=rnd.uniform(0,34)

    t0=(-3.2-y)/V_CAR;t1=(4.4-y)/V_CAR;za=z-1.5*max(0,t0);zb=z-1.5*max(0,t1)
    if abs(x)<1.25 and min(za,zb)<2.3:continue
    if za>9 or za<-1:continue
    r=rnd.uniform(.006,.013);b=len(vs);vs+=[(x+r,y,z),(x-r,y,z),(x,y+r,z),(x,y-r,z),(x,y,z+r),(x,y,z-r)];fs+=[(b+a,b+c,b+d) for a in(0,1) for c in(2,3) for d in(4,5)]
mN=D.materials.new('雪片');b=mN.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(.9,.9,.95,1);b.inputs['Emission Color'].default_value=(1,.72,.45,1);b.inputs['Emission Strength'].default_value=.35;mN.cycles.emission_sampling='NONE'
o=mk('雪片',vs,fs,mN);bake(o,N,lambda f:VS*((f-1)/FPS));o.visible_shadow=False

def wiper(f):
    t=((f-1)/FPS-.25)%1.9;return sm(t,0,.62)*(1-sm(t,.66,1.3))
for n in('WIPER_L','WIPER_R'):
    K=part(n).data.shape_keys;e=K.key_blocks[-1].frame;K.use_relative=False
    for f in range(0,N+2):K.eval_time=e*.5*wiper(f);K.keyframe_insert('eval_time',frame=f)
    lin(K)

p=part('WHEEL_TURN');p.rotation_mode='XYZ';w0=p.rotation_euler.copy();mw=p.matrix_basis.copy()
for f in range(0,N+2,2):
    t=(f-1)/FPS;a=.050*nz(t*.55,1)*2+.10*sm(t,.5,1.1)*(1-sm(t,1.25,2.2));p.rotation_euler=(w0.x,w0.y,w0.z+a);p.keyframe_insert('rotation_euler',frame=f)
for n,k,s,am in(('卡_摆',5,1.3,.10),('指针_时速',6,.8,.05),('指针_转速',7,1.6,.08)):
    p=part(n);p.rotation_mode='XYZ';w=p.rotation_euler.copy()
    for f in range(0,N+2,3):
        t=(f-1)/FPS;c_=n=='卡_摆';p.rotation_euler=(w.x+c_*1.6*am*nz(t*s,k),w.y+c_*am*nz(t*s,k+9),w.z+(not c_)*am*nz(t*s,k));p.keyframe_insert('rotation_euler',frame=f)
for n,q,sd in(('CURTAIN_FRONT_L',0,1),('CURTAIN_FRONT_R',1,-1)):
    K=part(n).data.shape_keys.key_blocks
    for f in range(0,N+2,3):
        t=(f-1)/FPS;pas=sm(t,.55,1.0)*(1-sm(t,1.2,3.2))
        for kn,v in(('前荡',max(0,nz(t*.6,20+q))*.7),('后荡',max(0,-nz(t*.6,20+q))*.7+pas*.6),('左荡' if sd>0 else '右荡',pas*.55),('抖',.35+.3*nz(t*2,24+q))):
            if kn not in K:continue
            K[kn].value=v;K[kn].keyframe_insert('value',frame=f)

RZ=CO['rim_z'];RX=CO['rim_x'];_a,_b=span([part('CASKET_SLIT_GLOW')]);SZ=(_a.z+_b.z)/2;SX=_b.x
def seat(f):
    """render script"""
    t=(f-1)/FPS;return 1.82,.20+.16*sm(t,3.6,4.7)+.10*sm(t,6.6,7.1)+.12*sm(t,9.6,10.1)
g_=next(m for m in D.materials if m.name.startswith('S16_slit_glow')).node_tree.nodes['SLIT_GLOW'];_mi=part('CASKET_ROOT').matrix_world.inverted();g_.inputs['Everywhere'].default_value=0
for f in range(0,N+2):
    c,q=seat(f)
    for k,v in(('Position',_mi@V((SX,c,SZ))),('Radius',q),('Strength',1.25*ring(f))):g_.inputs[k].default_value=v;g_.inputs[k].keyframe_insert('default_value',frame=f)
lin(g_.id_data)

def leak(y,loc,to,w,h,k,spread):
    d=D.lights.new('底缝漏光','AREA');d.shape='RECTANGLE';d.size=w;d.size_y=h;d.color=(.24,.55,1.);d.spread=spread;o=O.new('底缝漏光',d);S.collection.objects.link(o);o.location=loc;q=(V(to)-V(loc)).normalized()
    x=V((0,1,0));yy=(-q).cross(x).normalized();o.rotation_euler=Matrix((x,yy,-q)).transposed().to_euler();o.visible_camera=False
    def e(f):c,r_=seat(f);return k*ring(f)*_m.exp(-2*((y-c)/r_)**2)
    curve_e(o,e);return o
M_=22;Y1=1.15;Y0=2.95
for i in range(M_):
    y=Y1+(Y0-Y1)*(i+.5)/M_;w=(Y0-Y1)/M_*1.5;g=.62+.55*sm(nz(y*9,60)+.5*nz(y*31,61),-.25,.35)
    leak(y,(RX-.0005,y,SZ-.001),(RX+.055,y,.70),w,.002,.035*g,2.3)
    leak(y,(RX-.0005,y,SZ+.001),(RX+.004,y,.96),w,.002,.045*g,2.2)
    if i%2:leak(y,(RX-.0005,y,SZ),(RX+.2,y+.06*nz(i,94),SZ+.05*nz(i,93)),w*1.5,.002,.012*g,2.4)

mM,t,q_,ll=node_mat('光里的灰');out=q_.new('ShaderNodeOutputMaterial');df=q_.new('ShaderNodeBsdfDiffuse');df.inputs[0].default_value=(.8,.8,.8,1);ll.new(df.outputs[0],out.inputs[0])
for layer in range(3):
    vs=[];fs=[]
    for i in range(130):
        c=V((rnd.uniform(.37,.56),1.95+rnd.gauss(0,.22),rnd.uniform(.72,1.02)));a=rnd.uniform(.00022,.00055);b=len(vs);vs+=[c+V(v)*a for v in((1.6,0,0),(-1.6,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1))];fs+=[(b+x,b+y,b+z) for x in(0,1) for y in(2,3) for z in(4,5)]
    o=mk('光里的灰',vs,fs,mM);o.visible_shadow=False;bake(o,N,lambda f,k=layer:V((.02*nz(f*.009,100+k),.012*f/FPS*(1-k*.7)+.04*nz(f*.011,103+k),.03*nz(f*.013,106+k))))

mD=D.materials.new('水珠');b=mD.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(1,1,1,1);b.inputs['Transmission Weight'].default_value=1;b.inputs['Roughness'].default_value=.0;b.inputs['IOR'].default_value=1.33
bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=2,radius=1);tv=[v.co.copy() for v in bm.verts];tf=[[v.index for v in fc.verts] for fc in bm.faces];bm.free()
vs=[];fs=[];k=0
for _ in range(20000):
    if k>=700:break
    y=rnd.uniform(1.25,2.65);z=rnd.uniform(.84,1.13)
    if nz(z*8,110+_m.floor(y*2))+nz(y*6.5,111)+.35*nz(z*31+y*27,112)<.02:continue
    ok,p_,nn=cast((.60,y,z),(-1,0,0))
    if not ok or p_.x<.27 or nn.x<.75:continue
    k+=1;a=.0006+.0022*rnd.random()**3;run=1 if rnd.random()>.07 else rnd.uniform(3,9);dn=(V((0,0,-1))-nn*V((0,0,-1)).dot(nn)).normalized();sd=nn.cross(dn);b=len(vs);wv=rnd.uniform(.85,1.2)
    vs+=[p_+(sd*v.x*wv+dn*v.y*run)*a+nn*max(-.1,v.z)*a*.5 for v in tv];fs+=[[b+j for j in fc] for fc in tf]
o=mk('棺身水珠',vs,fs,mD);o.data.polygons.foreach_set('use_smooth',[True]*len(fs))

def alight(name,loc,to,sx,sy,c,fn):
    d=D.lights.new(name,'AREA');d.shape='RECTANGLE';d.size=sx;d.size_y=sy;d.color=c;o=O.new(name,d);S.collection.objects.link(o);o.location=loc;o.rotation_euler=(V(to)-V(loc)).to_track_quat('-Z','Y').to_euler();o.visible_camera=False;curve_e(o,fn);return o
def show(f):t=(f-1)/FPS;return sm(t,.9,1.8)*(1-.80*sm(t,3.7,5.0))*tail(f)

def pulse(f):return max(0,_m.cos(((f-1)/FPS-2.2)/1.5*_m.pi))**2.4
def key(f):t=(f-1)/FPS;return (.62+.58*pulse(f))*sm(t,.7,1.3)*(1-.74*sm(t,3.7,5.2))*tail(f)
k_=alight('主光_帘缝',(.50,.70,1.42),(.36,1.70,.90),.10,.30,(1,.56,.22),lambda f:3.2*key(f))
for f in range(0,N+2):k_.location.x=.47+.05*_m.sin(((f-1)/FPS-2.2)/1.5*_m.pi);k_.keyframe_insert('location',frame=f)
lin(k_)
alight('车尾雪光',(-.15,3.60,1.45),(.35,2.4,.95),.5,.10,(.45,.62,1),lambda f:.22*show(f))
alight('帘前光',(0,-.05,1.60),(0,.6,1.15),.5,.05,(1,.68,.42),lambda f:.45*(.5+.9*max(0,_m.cos((f-1)/FPS/1.5*2*_m.pi))**3)*(1-sm(f,22,42)))

PT=[o for o in O if o.name.startswith('PETAL_')]
def petal(sz,i):
    o=O.new('落瓣',PT[i%len(PT)].data);S.collection.objects.link(o);o.scale=(sz,)*3;o.rotation_mode='QUATERNION';return o
def onlid(x,y):
    ok,loc,nn=cast((x,y,1.7),(0,0,-1));return loc,nn
BF=BVHTree.FromPolygons(*(lambda L:([v for vs_,_ in L for v in vs_],[[i+sum(len(a) for a,_ in L[:k]) for i in p] for k,(_,ps) in enumerate(L) for p in ps]))([([o.matrix_world@v.co for v in o.data.vertices],[list(p.vertices) for p in o.data.polygons]) for n in('DECK','RAIL_0.40','ROLLER_07','ROLLER_09') for o in [part(n)]]))
def floor(x,y):h=BF.ray_cast(V((x,y,.79)),V((0,0,-1)));return V((x,y,max(.6945,h[0].z))),h[1] if h[1].z>0 else -h[1]
spots=[('地',.448,1.80,.4),('地',.485,1.66,2.1),('地',.352,1.86,4.0),('地',.425,1.47,5.2),('把',.349,1.90,1.2),('把',.346,1.66,3.0),('身',.905,2.05,.6),('身',.872,1.80,2.4)]
for i,(kd,u,py,a0) in enumerate(spots):
    if kd=='地':w,nn=floor(u,py)
    elif kd=='把':
        w,nn=onlid(u,py);h=cast((.60,py,1.02),(-1,0,0));h=BV.ray_cast(V((u,py,1.12)),V((0,0,-1)));w,nn=h[0],(h[1]+V((.5,0,0))).normalized()
    else:_,w,nn=cast((.60,py,u),(-1,0,0))
    o=petal(rnd.uniform(.60,.82),i);q0=nn.to_track_quat('Z','Y')@Quaternion((0,0,1),a0);st=(.35 if kd=='地' else 1.)
    bake(o,N,lambda f:(w+nn*(.0004+.0005*st*buzz(f)*abs(nz(f*1.7,i))),q0@Quaternion((0,0,1),.07*st*buzz(f)*nz(f*1.1,i+2))),('location','rotation_quaternion'))

o=petal(.80,7);FP=o;_c=lambda q:(span([q])[0]+span([q])[1])/2;R0=min((q for q in PR['rose'] if _c(q).x>.22),key=lambda q:abs(_c(q).y-1.98)-.3*_c(q).x);c_=_c(R0);me=R0.data;B0=BVHTree.FromPolygons([R0.matrix_world@v.co for v in me.vertices],[p.vertices for p in me.polygons]);n0=V((.80,.15,.55)).normalized()
h_=B0.ray_cast(c_+n0*.2,-n0);w0=(h_[0] if h_[0] else c_+n0*.02)+n0*.001;E_=V((.405,1.98,1.17));F_,Fn=floor(.442,1.96);F_=F_+V((0,0,.001))
def fall(f):
    t=(f-1)/FPS;sp_=sm(t,6.9,7.35);u=max(0,min(1,(t-7.35)/1.15));j=V((nz(f*1.3,41),nz(f*1.4,42),nz(f*1.5,43)))*.0010*buzz(f)
    if t<7.35:p=w0.lerp(E_,sp_)+V((.03,0,.03))*_m.sin(_m.pi*sp_)+j*(1-sp_);nn=n0.lerp(V((.7,.2,.7)),sp_)
    else:
        k=_m.sin(_m.pi*u);p=E_.lerp(F_,u);p.z=E_.z+(F_.z-E_.z)*(u**1.25);p+=V((.016*_m.sin(8*u),.030*_m.sin(6.5*u),0))*k;nn=V((.9*_m.sin(7*u)*k+.7*(1-u)**2,.6*_m.cos(5*u)*k,1)) if u<1 else Fn
        if u>=1:p=F_+V((0,0,.0004*buzz(f)*abs(nz(f*1.7,9))))
    return p,V(nn).normalized().to_track_quat('Z','Y')@Quaternion((0,0,1),1+1.2*sp_+3.2*u)
bake(o,N,fall,('location','rotation_quaternion'))

SH=O.new('嗡',None);S.collection.objects.link(SH)
bake(SH,N,lambda f:V((nz(f*1.9,51)*.0007,nz(f*2.1,52)*.0004,nz(f*2.3,53)*.0008))*buzz(f)*1.6)
for o in [part('HERO_CASKET'),part('ROSES_ROOT')]+[O['棺身水珠']]+[o for o in O if o.name.startswith('底缝漏光')]:o.parent=SH

bpy.context.view_layer.update();_a,_b=span([PH['screen']]);PC=tuple((_a+_b)/2);PN=tuple(V(PC)+(PH['screen'].matrix_world.to_3x3()@V((0,1,0))).normalized()*.047)
P=[(0,(-.085,.20,.92)),(9,(-.076,.235,.94)),(20,(-.035,.42,1.03)),(31,(0,.655,1.07)),(44,(.16,.82,1.05)),(58,(.37,.905,.985)),(74,(.47,1.09,.925)),(95,(.485,1.42,.880)),(125,(.487,1.84,.850)),(160,(.485,2.11,.842)),(200,(.480,2.29,.839)),(250,(.474,2.42,.836)),(300,(.468,2.51,.834)),(348,(.462,2.565,.833)),(361,(.461,2.575,.833))]
L=[(0,(PC[0]+.008,PC[1],PC[2]-.006)),(9,(PC[0]+.012,PC[1]-.02,PC[2]+.015)),(22,(0,-.28,.82)),(33,(.0,-.30,.98)),(46,(.10,-.10,.98)),(60,(.20,.32,.93)),(76,(.30,.66,.89)),(95,(.330,1.02,.865)),(125,(.330,1.36,.835)),(160,(.330,1.58,.822)),(200,(.333,1.76,.812)),(250,(.336,1.92,.806)),(300,(.338,2.03,.802)),(348,(.339,2.10,.800)),(361,(.339,2.11,.800))]
cam=camera(N,P,L,lens=[(0,42),(9,40),(20,33),(33,28),(58,26),(95,28),(125,30),(160,31),(200,32),(250,32),(300,33),(361,34)],fstop=[(0,3.2),(9,3.2),(20,2.4),(40,2.8),(76,4),(125,4.5),(200,4.5),(300,4.),(361,4.)],
       focus=[(0,PN),(10,PN),(22,(.30,-.43,.98)),(40,(.25,-.40,1.0)),(60,(.30,.95,1.0)),(95,(.345,1.10,.86)),(125,(.345,1.50,.83)),(160,(.345,1.74,.82)),(200,(.345,1.92,.818)),(250,(.345,1.96,.817)),(300,(.345,2.00,.817)),(361,(.345,2.03,.817))],shake=1.2,seed=3)
import look
look.wear(.8,skip=('橱窗','底缝','slit','楼','光','手机','ROSE','点_','雪','街灯'))
look.haze(.012,box=((-.56,.66,.71),(.56,3.56,1.78)))
subs('09-03',cam)
