import bpy,os,sys,math,random
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.join(HERE,'..','..','lib'))
import s03,look,text3d as T
from mathutils import Vector,noise
D=bpy.data;O=D.objects;pi=math.pi;N=600;S=s03.scene(N);F=lambda t:1+30*t
nz=lambda a,b=0:noise.noise((a,b,.5))
S.view_settings.view_transform='AgX';S.view_settings.look='AgX - Medium High Contrast';S.view_settings.exposure=2.1
c=S.cycles;c.max_bounces=8;c.diffuse_bounces=3;c.glossy_bounces=4;c.transmission_bounces=8;c.transparent_max_bounces=32;c.volume_bounces=0;c.caustics_reflective=c.caustics_refractive=False;c.sample_clamp_indirect=4

P=[(1,(-.150,-.120,.105)),(60,(-.020,-.120,.118)),(100,(.165,-.110,.150)),(130,(.290,-.085,.215)),(150,(.380,-.075,.258)),(200,(.505,-.070,.288)),(255,(.680,-.060,.262)),(310,(.900,-.050,.285)),(345,(.960,-.065,.318)),(400,(.985,-.055,.322)),(440,(1.150,.005,.262)),(462,(1.180,.006,.262)),(486,(1.250,-.012,.262)),(512,(1.282,-.022,.254)),(535,(1.300,-.040,.225)),(566,(1.318,-.040,.198)),(582,(1.350,.015,.205)),(600,(1.420,.125,.222))]
L=[(1,(.090,.34,.020)),(60,(.200,.315,.004)),(100,(.320,.328,.006)),(130,(.470,.345,.045)),(150,(.545,.365,.070)),(200,(.590,.375,.065)),(255,(.800,.385,.000)),(310,(.985,.400,.018)),(345,(1.002,.400,.040)),(400,(1.013,.400,.040)),(440,(1.200,.398,.006)),(462,(1.226,.396,.004)),(486,(1.306,.376,.010)),(512,(1.398,.430,.068)),(535,(1.435,.450,.088)),(566,(1.492,.485,.108)),(582,(1.600,.600,.170)),(600,(1.760,.780,.235))]
Z=[(1,55),(110,55),(150,55),(255,60),(310,62),(345,62),(400,64),(440,60),(462,60),(486,58),(512,52),(566,49),(600,47)]
fd=lambda f,p:(Vector(p)-Vector(s03.spline(P,f))).length
FC=[(1,(.235,.300,.008)),(70,(.250,.290,.008)),(108,(.280,.215,.012)),(126,(.538,.395,.095)),(205,(.543,.395,.095)),(222,(.80,.45,.01)),(270,(.82,.46,.01)),(310,(1.00,.41,.022)),(400,(1.01,.41,.022)),(432,(1.215,.42,.012)),(458,(1.222,.42,.012)),(470,(1.325,.352,.012)),(490,(1.330,.352,.012)),(506,(1.43,.43,.12)),(518,(1.44,.407,.07)),(548,(1.44,.407,.07)),(566,(1.43,.41,.125)),(582,(1.75,.80,.20)),(600,(1.82,.84,.25))]
DP=[(1,.055),(110,.06),(124,.15),(210,.17),(222,.13),(255,.13),(310,.13),(400,.12),(478,.13),(505,.07),(548,.085),(566,.07),(600,.07)]
foc=[];fst=[]
for f in range(1,N+1,5):
    z=(Vector(s03.spline(FC,f))-Vector(s03.spline(P,f))).length;foc.append((f,z));fst.append((f,max(1.8,s03.spline(DP,f)*s03.spline(Z,f)**2/(50*z))))
cam=s03.camera('CAM_03_01',N,P,L,Z,foc,fst,roll=[(1,-1.2),(95,.6),(250,-.8),(395,.5),(505,-.5),(600,1.5)],hand=.26,seed=7);cam.data.dof.aperture_ratio=1.33

T.name_card('Wilson',int(F(1.0)),int(F(4.0)))
T.narr('偷一辆凯迪拉克凯雷德，能挣1500美元，够付他和外婆一个月的房租。',int(F(12.0)),int(F(17.8)))

with D.libraries.load(os.path.join(HERE,'..','..','sets','wilson_cap.blend'),link=False) as(f_,t_):t_.objects=['cap_crown','cap_brim']
cap=D.objects.new('棒球帽',None);S.collection.objects.link(cap);cap.location=(.225,.565,.0085);cap.rotation_euler=(0,0,.42)
for o in t_.objects:S.collection.objects.link(o);o.parent=cap

_,PP=s03.prop('papers')
TX=os.path.join(HERE,'..','..','tex','papers_0301');DIM={}
for m in {q.material for o in PP.values() if o.type=='MESH' for q in o.material_slots if q.material}:
    for x in m.node_tree.nodes:
        if x.type=='TEX_IMAGE' and x.image and os.path.exists(os.path.join(TX,x.image.name)) and m.name.endswith('_正'):cs=x.image.colorspace_settings.name;x.image=D.images.load(os.path.join(TX,x.image.name),check_existing=True);x.image.colorspace_settings.name=cs
    if m.name in('homework_正','rent_正','paper2_正'):
        nt=m.node_tree;t=next(x for x in nt.nodes if x.type=='TEX_IMAGE' and '_d' not in x.image.name);to=[l.to_socket for l in t.outputs[0].links];g=nt.nodes.new('ShaderNodeVectorMath');g.operation='SCALE';nt.links.new(t.outputs[0],g.inputs[0])
        for q in to:nt.links.new(g.outputs[0],q)
        for f,v in(((1,.55),(175,.55),(228,1.),(285,1.),(345,.52),(600,.52)) if m.name!='rent_正' else ((1,.55),(395,.55),(436,1.),(490,1.),(600,1.))):g.inputs['Scale'].default_value=v;g.inputs['Scale'].keyframe_insert('default_value',frame=f)

def fibers(o,sides,n,seed):
    R=random.Random(seed);me=o.data;uv=me.uv_layers[0].data;K=me.shape_keys.key_blocks;E={}
    for p in me.polygons:
        if not me.materials[p.material_index].name.endswith('_正'):continue
        for li in p.loop_indices:E[me.loops[li].vertex_index]=uv[li].uv.copy()
    B=K[0].data;sel=[]
    cnt={}
    for p in me.polygons:
        if me.materials[p.material_index].name.endswith('_正'):
            for e in p.edge_keys:cnt[e]=cnt.get(e,0)+1
    bd=[e for e,c_ in cnt.items() if c_==1]
    for a,b in bd:
        u=(E[a]+E[b])/2;d=dict(l=u.x,r=1-u.x,b=u.y,t=1-u.y);s_=min(d,key=d.get)
        if s_ in sides:sel.append((a,b,s_))
    V=[];F=[];src=[];ct=sum((v.co for v in B),Vector())/len(B);nm=Vector((0,0,1));out={'l':Vector((-1,0,0)),'r':Vector((1,0,0)),'b':Vector((0,-1,0)),'t':Vector((0,1,0))}
    for _ in range(n):
        a,b,s_=R.choice(sel);t=R.random();p=B[a].co.lerp(B[b].co,t);e=(B[b].co-B[a].co).normalized();d=out[s_];d=(d-d.dot(nm)*nm);d=(d+e*R.gauss(0,.7)+nm*R.uniform(-.1,.35)).normalized();L_=.00035*math.exp(R.gauss(.55,.6));w=R.uniform(.00002,.000045);x=d.cross(nm).normalized();bend=x*R.gauss(0,.35)+nm*R.uniform(-.25,.2);i=len(V)
        for q in range(4):
            z=q/3;c_=p-d*.0003+d*L_*z+bend*L_*z*z;h=w*(1-.75*z);V+=[c_-x*h,c_+x*h];src+=[a,a]
        F+=[(i+2*q,i+2*q+1,i+2*q+3,i+2*q+2) for q in range(3)]
    m2=D.meshes.new(o.name+'_毛边');m2.from_pydata(V,[],F);h=D.objects.new(o.name+'_毛边',m2);S.collection.objects.link(h);h.parent=o;mt=D.materials.get('纸毛') or D.materials.new('纸毛');mt.use_nodes=True;P=mt.node_tree.nodes['Principled BSDF'].inputs;P['Base Color'].default_value=(.74,.71,.64,1);P['Roughness'].default_value=.9;m2.materials.append(mt)
    for k in K:
        q=h.shape_key_add(name=k.name,from_mix=False);q.slider_min=-1
        for i,v in enumerate(V):q.data[i].co=v+k.data[src[i]].co-B[src[i]].co
        q.value=k.value
    return h
HB={'paper_magazine':fibers(PP['paper_magazine'],'lb',900,5),'paper_rent':fibers(PP['paper_rent'],'t',260,6)}
CARD=(1.336,.338,.07)

def card(cx,cy,rot):
    from mathutils.bvhtree import BVHTree
    bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();w,h=.0889,.0508;nx,ny=72,42;c_,s_=math.cos(rot),math.sin(rot);G=[]
    XY=lambda u,v:(cx+(u-.5)*w*c_-(v-.5)*h*s_,cy+(u-.5)*w*s_+(v-.5)*h*c_)
    H=[]
    for i in range(25):
        for j in range(15):
            H.append([i/24-.5,j/14-.5,-1])
    rk=PP['paper_rent'].data.shape_keys.key_blocks['风']
    for q in(-1,1,0):
        rk.value=q;bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
        for e_ in H:x,y=XY(e_[0]+.5,e_[1]+.5);hit=S.ray_cast(dg,Vector((x,y,.030)),Vector((0,0,-1)));e_[2]=max(e_[2],hit[1].z if hit[0] else 0)
    a=b=0.;best=None
    for ia in range(-30,31):
        for ib in range(-30,31):
            A,B=ia*.0004,ib*.0004;c0=max(z-A*u-B*v for u,v,z in H)
            if best is None or c0<best[0]:best=(c0,A,B)
    c0,A,B=best;V=[];UV=[];n_=noise
    for i in range(nx+1):
        for j in range(ny+1):
            u,v=i/nx,j/ny;x,y=XY(u,v);z=c0+A*(u-.5)+B*(v-.5)+.0004
            q=(u*88.9+.05*(1-v)*50.8-45.6);z+=.0016*(1-math.exp(-abs(q)/22))
            for k_,(d,R_,cut) in enumerate((((1-u)*88.9+v*50.8*.9,7.,15.),(u*88.9*.9+(1-v)*50.8,9.,10.),((1-u)*88.9+(1-v)*50.8,10.,8.))):
                if d<cut:z+=.001*R_*(1-math.cos((cut-d)/R_*.8))
            z+=.00025*n_.noise((u*5,v*4,2.2));V.append((x,y,z));UV.append((u,v))
    F_=[(i*(ny+1)+j,(i+1)*(ny+1)+j,(i+1)*(ny+1)+j+1,i*(ny+1)+j+1) for i in range(nx) for j in range(ny)]
    me=D.meshes.new('名片');me.from_pydata(V,[],F_);uv=me.uv_layers.new(name='UVMap')
    for l in me.loops:uv.data[l.index].uv=UV[l.vertex_index]
    me.shade_smooth();o=D.objects.new('名片_Yadira',me);S.collection.objects.link(o);so=o.modifiers.new('厚','SOLIDIFY');so.thickness=.00042;so.offset=-1;so.material_offset_rim=1;so.material_offset=1
    m=D.materials.new('名片正');m.use_nodes=True;nt=m.node_tree;P=nt.nodes['Principled BSDF'].inputs;l=nt.links.new
    def tx(f,nc):
        t=nt.nodes.new('ShaderNodeTexImage');t.image=D.images.load(os.path.join(TX,f),check_existing=True);t.extension='EXTEND'
        if nc:t.image.colorspace_settings.name='Non-Color'
        return t
    a_=tx('card.jpg',False);d_=tx('card_d.jpg',True);sc=nt.nodes.new('ShaderNodeSeparateColor');l(d_.outputs[0],sc.inputs[0]);l(a_.outputs[0],P['Base Color']);l(sc.outputs[1],P['Roughness']);b_=nt.nodes.new('ShaderNodeBump');b_.inputs['Strength'].default_value=.8;b_.inputs['Distance'].default_value=.0009;l(sc.outputs[0],b_.inputs['Height']);l(b_.outputs[0],P['Normal'])
    e=D.materials.new('名片边');e.use_nodes=True;q=e.node_tree.nodes['Principled BSDF'].inputs;q['Base Color'].default_value=(.62,.42,.42,1);q['Roughness'].default_value=.85
    me.materials.append(m);me.materials.append(e);print('名片 平面',[round(x,4) for x in best]);return o
card(*CARD)

for i in range(0,N+4,2):
    t=i/30
    for n in('左','右'):
        k=O['窗帘_'+n].data.shape_keys;ph=0 if n=='左' else 1.7
        for j in(0,1):b=k.key_blocks[f'风{j}'];b.slider_min=-2;b.slider_max=2;b.value=math.sin(t*(1.15+.55*j)+ph+j)*.6+.5*nz(t*.5,j+ph);b.keyframe_insert('value',frame=i)
    for q,n in enumerate(PP):
        if n=='paper_note':continue
        k=PP[n].data.shape_keys if PP[n].type=='MESH' else None
        if k and '风' in k.key_blocks:b=k.key_blocks['风'];b.value=max(-1,min(1,1.1*(nz(t*.9,3+q)+.5*nz(t*2.3,8+q))));b.keyframe_insert('value',frame=i)
        if k and n in HB:b2=HB[n].data.shape_keys.key_blocks['风'];b2.value=b.value;b2.keyframe_insert('value',frame=i)
    l=O['烛光'].data;q=1+.30*nz(t*2.2,1);l.energy=.05*q;l.keyframe_insert('energy',frame=i);f=O['烛火'];f.scale=(1,1,.75+.30*q);f.rotation_euler=(.12*nz(t*3,4),.12*nz(t*3,9),0);f.keyframe_insert('scale',frame=i);f.keyframe_insert('rotation_euler',frame=i)
for n,v,sw in(('近',.95,.10),('中',.90,.12),('远',.85,.16)):
    o=O['雪_'+n]
    for i in range(0,N+10,6):t=i/30;o.location=(sw*math.sin(t*.8)+.10*t*.3,sw*.4*math.cos(t*.6),-v*t+0*t);o.keyframe_insert('location',frame=i)
    s03.interp(o)
def val(mat,node,keys):
    s=D.materials[mat].node_tree.nodes[node].outputs[0]
    for f,v in keys:s.default_value=v;s.keyframe_insert('default_value',frame=f)
    s03.interp(D.materials[mat].node_tree)
val('汽_茶','走',[(0,0),(N+1,24.*.55)])
wv=D.materials['杯里的咖啡'].node_tree;ph=wv.nodes['波'].inputs['Phase Offset']
for f,v in((0,0),(N+1,60)):ph.default_value=v;ph.keyframe_insert('default_value',frame=f)
s03.interp(wv)

nd=next(o for o in O if o.name.startswith('万用表_retro_multimeter_needle'));nd.rotation_mode='QUATERNION';q0=nd.rotation_quaternion.copy();B=[Vector(v) for v in nd.bound_box];ax=min(range(3),key=lambda i:max(b[i] for b in B)-min(b[i] for b in B));V=Vector([float(i==ax) for i in range(3)])
from mathutils import Quaternion
for i in range(60,330,2):
    t=i/30;g=.42*min(1,max(0,(t-3.4)/.5))*(1+.30*math.exp(-max(0,t-3.9)*3)*math.cos((t-3.9)*16))+.05*nz(t*2.2,6)+.02*nz(t*9,7);nd.rotation_quaternion=q0@Quaternion(V,-g);nd.keyframe_insert('rotation_quaternion',frame=i)

import moka_fx
MK,_=moka_fx.swap();m=O['摩卡壶盖']
for i in range(0,N+2):
    t=i/30;a=(.012+.05*max(0,min(1,(t-15)/3)))*abs(nz(t*11,2))*2;m.rotation_euler=(0,-a,0);m.keyframe_insert('rotation_euler',frame=i)

import can_fx
root,CO=can_fx.swap();can_fx.close(root,508,565)

o=CO['cc_胶带_罐'];me=o.data;u_={}
for l in me.loops:u_[l.vertex_index]=me.uv_layers[0].data[l.index].uv
v0=min(u.y for u in u_.values());v1=max(u.y for u in u_.values());W_,H_=.074,.0225
for v in me.vertices:
    u=u_[v.index];x=u.x*W_;y=(u.y-v0)/(v1-v0)*H_;c=v.co;r=math.hypot(c.x,c.y);th=math.atan2(c.y,c.x);lf=0;dx=dz=0
    for x0,sl,hh,wd in((.0135,.35,.00050,.0008),(.0290,-.22,.00038,.0007),(.0475,.50,.00055,.0009),(.0560,.15,.00030,.0006)):
        q=x-x0-sl*y;lf+=hh*math.exp(-(q/wd)**2)*(.45+.55*math.sin(y/H_*3.1+x0*200)**2)
    for sx,sy,R_,cut in((1,0,.0052,.0125),(0,1,.0070,.0050)):
        a=(W_-x) if sx else x;b=(H_-y) if sy else y;q=cut-(a*.62+b*.78+.0006*math.sin(a*900))
        if q>0:
            g=min(q/R_,2.0);lf+=R_*(1-math.cos(g));k=R_*math.sin(g)-q;dx+=(k*.62)*(1 if sx else -1);dz+=(k*.78)*(1 if sy else -1)
    r2=r+lf;th+=dx/r;c.x,c.y,c.z=r2*math.cos(th),r2*math.sin(th),c.z+dz
for m_ in o.modifiers:
    if m_.type=='SOLIDIFY':m_.thickness=.00030
me.update()

import steam_fx as SF
moka_fx.steam(MK,[(1,.55),(480,.7),(545,1.2),(600,1.5)],(1,N),cam,key=O['台灯光'])
SF.veil(cam,'in',N,ev=S.view_settings.exposure)

look.wear(.8,only=[m.name for m in D.materials if m.name in('白瓶盖','粉塑料','窗框漆','羽绒服尼龙')])
look.haze(.05,box=((-1.5,-1.5,-.7),(2.38,1.54,1.8)))
T.finish(cam)
