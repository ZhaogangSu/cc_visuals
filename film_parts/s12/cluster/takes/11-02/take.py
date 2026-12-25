"""render script"""
import sys,os; H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(H,'..','..','lib')); import st139 as S, text3d as T, look, props139 as P139
import bpy,math,random,bmesh
import numpy as np
from mathutils import Vector,Matrix,Quaternion,noise
USE=dict(lamp_2c=True,table_2c=True,chairs_2c=True,coats_2c=True,wall_2c=False,door_2c=True)
O=bpy.data.objects;C=bpy.data.collections;N=480;R=random.Random(1102);sc_=bpy.context.scene
cam=S.begin(N,exposure=.6,lens=47);sc_.view_settings.look='AgX - Medium High Contrast'
S.state(place=11,snow=False,empty_room=True)
for n in('街面','楼_街坊','防火梯','街上杂物','停着的车','丰田','HEARSE','灵车_附','快餐店','杂货店','外婆家','飘雪','灯_快餐店','灯_杂货店','灯_外婆家','灯_楼门','灯_路灯','灯_育空','灯_2C','2C_米白','摆位_11','摆位_14'):S.hide(n)
for o in C['楼道'].objects:
    if o.name not in('楼道_2层','门_2C','框2C'):o.hide_render=True
for o in C['灯_楼道'].objects:o.hide_render=True
FZ=3.65;TZ=4.397;WX=-13.17

F_CHAIR=139;F_OVER=154;F_SPOON=217;F_GLOVE=298;F_COAT=330;F_LOCK=(409,424,439);F_DOOR=448
def emis(name,col,st):
    m=S.mat(name,(.01,.01,.01),emit=col,strength=st);return m,m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
def smooth(o,sub=0):
    o.data.polygons.foreach_set('use_smooth',[True]*len(o.data.polygons))
    if sub:q=o.modifiers.new('s','SUBSURF');q.levels=q.render_levels=sub
    return o
def lathe(name,prof,mat,n=24,loc=(0,0,0),parent=None):
    V=[(r*math.cos(2*math.pi*j/n),r*math.sin(2*math.pi*j/n),z) for r,z in prof for j in range(n)]
    F=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(len(prof)-1) for j in range(n)]
    o=S.mesh(name,V,F,mat,True,parent);o.location=loc;return o
def box(name,a,b,mat,bev=.004,parent=None):
    o=S.mesh(name,[],[],mat);bm=bmesh.new();bmesh.ops.create_cube(bm,size=1);bmesh.ops.scale(bm,vec=[abs(b[i]-a[i]) for i in range(3)],verts=bm.verts);bmesh.ops.translate(bm,vec=[(a[i]+b[i])/2 for i in range(3)],verts=bm.verts);bmesh.ops.bevel(bm,geom=bm.edges[:],offset=bev,segments=3,affect='EDGES');bm.to_mesh(o.data);bm.free();o.parent=parent;return smooth(o)
def grain(m,scale=60,amt=.35,stretch=(1,1,1),bump=.25,dist=.0006):
    """render script"""
    t=m.node_tree;b=t.nodes['Principled BSDF'];c=tuple(b.inputs['Base Color'].default_value);tc=t.nodes.new('ShaderNodeTexCoord');mp=t.nodes.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=stretch;n=t.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=8;t.links.new(tc.outputs['Object'],mp.inputs[0]);t.links.new(mp.outputs[0],n.inputs['Vector'])
    x=t.nodes.new('ShaderNodeMix');x.data_type='RGBA';t.links.new(n.outputs[0],x.inputs[0]);x.inputs[6].default_value=tuple(v*(1+amt) for v in c[:3])+(1,);x.inputs[7].default_value=tuple(v*(1-amt) for v in c[:3])+(1,);t.links.new(x.outputs[2],b.inputs['Base Color'])
    u=t.nodes.new('ShaderNodeBump');u.inputs['Strength'].default_value=bump;u.inputs['Distance'].default_value=dist;t.links.new(n.outputs[0],u.inputs['Height']);t.links.new(u.outputs[0],b.inputs['Normal']);return m
def bake(o,fn,f0=1,f1=N,step=1,paths=('location','rotation_euler')):
    """render script"""
    for f in sorted({1,*range(f0,f1+1,step),f1}):
        for p,v in zip(paths,fn(f)):setattr(o,p,v);o.keyframe_insert(p,frame=f)
    S.linear(o)

fo=O['2C_铝箔_4'];HY,HZ=3.98,5.27;bm=bmesh.new();bm.from_mesh(fo.data);bmesh.ops.delete(bm,geom=[f for f in bm.faces if math.hypot(f.calc_center_median().y-HY,f.calc_center_median().z-HZ)<.034],context='FACES');bm.to_mesh(fo.data);bm.free()
V=[];nr,na=46,220
for i in range(nr):
    for j in range(na):
        a=2*math.pi*j/na;c,s_=math.cos(a),math.sin(a);r0=.0125*(1+.16*noise.noise((c*1.3,s_*1.3,4.))+.10*noise.noise((c*5,s_*5,1.))+.05*noise.noise((c*17,s_*17,2.)));q=i/(nr-1);rr=r0+(.062-r0)*q**1.7
        y,z=rr*c,rr*s_;cr=.0028*abs(noise.noise((y*45,z*45,3.)))+.0012*abs(noise.noise((y*130,z*130,5.)));V.append((-8.888-cr*min(1,q*3+.3)-.007*math.exp(-q*16)*(1+.8*noise.noise((c*6,s_*6,8.))),HY+y,HZ+z))
S.mesh('洞沿',V,[(i*na+j,i*na+(j+1)%na,(i+1)*na+(j+1)%na,(i+1)*na+j) for i in range(nr-1) for j in range(na)],bpy.data.materials['铝箔'],True)
room=O['2C_屋子'];me=room.data;names=[m.name if m else '' for m in me.materials]
gone={names.index(k) for k in('手术灯片','灯盘白','黄电线','小纸包','蓝手套盒','外卖盒','相框印','白塑料','透明胶')}
bm=bmesh.new();bm.from_mesh(me);bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.material_index in gone],context='FACES');bm.to_mesh(me);bm.free()
for o in O:
    if o.name.startswith('2C_椅') or o.name=='2C_Bebo椅':
        if '_空' in o.name and abs(o.rotation_euler.x)>.5:o.rotation_euler.x=0;o.location.z=FZ
TB={};TO=Vector((-10.97,3.30,3.65))
if USE['table_2c']:
    bm=bmesh.new();bm.from_mesh(me);M_=room.matrix_world;dl=[]
    for f in bm.faces:
        c=M_@f.calc_center_median()
        if -11.45<c.x<-10.50 and 2.28<c.y<4.32 and 3.655<c.z<4.50:dl.append(f)
    bmesh.ops.delete(bm,geom=dl,context='FACES');bm.to_mesh(me);bm.free();TB=P139.take('table_2c',TO)
    TB['CUP_3'].location=(.35,-.97,TB['CUP_3'].location.z)
def at(n,x,y,rz,show=True):
    o=O[n];o.rotation_mode='XYZ';o.location=(x,y,FZ);o.rotation_euler=(0,0,rz);o.hide_render=not show;return o
CH=dict(near=at('2C_椅110_空',-9.86,3.36,2.7),far1=at('2C_椅1-10_空',-11.95,2.98,.5),far2=at('2C_椅1-11_空',-11.85,3.72,-.35),t0a=at('2C_椅0-12_空',-11.95,1.12,.45),t0b=at('2C_椅0-11_空',-12.1,.25,-.5),t0c=at('2C_椅011_空',-10.0,.7,2.9))
for n in('2C_椅111_空','2C_椅112_空','2C_椅010_空','2C_椅0-10_空'):O[n].hide_render=True
bc=O['2C_Bebo椅'];bc.rotation_mode='XYZ'
if USE['chairs_2c']:
    QC=P139.take('chairs_2c',(0,0,0))
    def nc(old,typ):
        k=QC[typ].copy();sc_.collection.objects.link(k);k.parent=None;k.rotation_mode='XYZ';k.location=old.location;k.rotation_euler=old.rotation_euler;old.hide_render=True;k.name='椅_'+old.name
        for c in QC[typ].children:q=c.copy();sc_.collection.objects.link(q);q.parent=k;q.matrix_parent_inverse=c.matrix_parent_inverse.copy()
        return k
    for k,t_ in dict(near='CHAIR_B',far1='CHAIR_B',far2='CHAIR_C',t0a='CHAIR_C',t0b='CHAIR_D',t0c='CHAIR_A').items():CH[k]=nc(CH[k],t_)
    bc=nc(bc,'CHAIR_A')
    for o in QC.values():o.hide_render=True

if not USE['wall_2c']:
    wm=bpy.data.materials['2C墙'];t=wm.node_tree;b=t.nodes['Principled BSDF'];lk=b.inputs['Base Color'].links[0];src=next(o for o in lk.from_node.outputs if any(l==lk for l in o.links))
    ge=t.nodes.new('ShaderNodeNewGeometry')
    def nz(scale,vec,lo,hi,det=8,dist=.0):
        mp=t.nodes.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=vec;t.links.new(ge.outputs['Position'],mp.inputs[0]);n=t.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=det;n.inputs['Distortion'].default_value=dist;t.links.new(mp.outputs[0],n.inputs['Vector']);r=t.nodes.new('ShaderNodeMapRange');r.interpolation_type='SMOOTHSTEP';r.inputs[1].default_value=lo;r.inputs[2].default_value=hi;t.links.new(n.outputs[0],r.inputs[0]);return r.outputs[0]
    def mul(f,col,s):
        global src
        m=t.nodes.new('ShaderNodeMix');m.data_type='RGBA';m.blend_type='MULTIPLY';q=t.nodes.new('ShaderNodeMath');q.operation='MULTIPLY';q.inputs[1].default_value=s;t.links.new(f,q.inputs[0]);t.links.new(q.outputs[0],m.inputs[0]);t.links.new(src,m.inputs[6]);m.inputs[7].default_value=(*col,1);src=m.outputs[2]
    mul(nz(1.1,(1,1,.22),.46,.70,9,1.5),(.42,.33,.22),.85);mul(nz(5.,(1,1,.12),.54,.72,6,.6),(.45,.36,.26),.6);t.links.new(src,b.inputs['Base Color'])
    pm=S.mat('旧水管漆',(.42,.37,.28),.45);BKP=S.mat('胶木',(.30,.24,.15),.35)
    def pipe(name,pts,r,mt,n=20):
        V=[];F=[];p=[Vector(q) for q in pts]
        for i,q in enumerate(p):
            d=(p[min(i+1,len(p)-1)]-p[max(i-1,0)]).normalized();s_=d.cross(Vector((1,0,0)));s_=s_.normalized() if s_.length>.01 else Vector((0,1,0));u=s_.cross(d)
            for k in range(n):a=2*math.pi*k/n;V.append(q+(s_*math.cos(a)+u*math.sin(a))*r)
        F=[(i*n+k,i*n+(k+1)%n,(i+1)*n+(k+1)%n,(i+1)*n+k) for i in range(len(p)-1) for k in range(n)];return S.mesh(name,V,F,mt,True)
    pipe('立管',[(WX+.055,3.50+.004*math.sin(z*3),FZ+z*.1) for z in range(28)],.030,pm)
    for z in(4.32,5.62):pipe('管箍',[(WX+.055,3.50,z-.028),(WX+.055,3.50,z+.028)],.039,pm);box('管卡',(WX,3.44,z+.09),(WX+.09,3.56,z+.104),pm,.002)
    pipe('线管',[(WX+.012,2.06,z) for z in(5.05,5.4,6.33)],.009,pm,12);sw=O.new('开关',None);sc_.collection.objects.link(sw);sw.location=(WX,2.06,4.98);sw.rotation_euler=(.05,0,0)
    box('开关盒',(0,-.037,-.058),(.022,.037,.058),BKP,.004,sw);box('开关扳',(.022,-.006,-.012),(.042,.006,.004),S.mat('旧象牙',(.55,.48,.34),.35),.002,sw)
    for z in(-.042,.042):box('开关钉',(.0215,-.004,z-.004),(.0245,.004,z+.004),S.mat('钉铜',(.4,.28,.12),.35,1.),.001,sw)

HO=Vector((-8.93,3.98,5.27));W=3.42;HT=W*9/16;Y0=3.02-W/2;Z0=5.50-HT*230/270
pr=S.light('针孔投影','SPOT',HO,1.,(1,1,1),.012,look=(WX,3.98,5.27),blend=.0,angle=168);pr.visible_camera=False
pr.data.use_nodes=True;nt=pr.data.node_tree;n=nt.nodes;K=nt.links;n.clear()
def nd(t,**kw):
    q=n.new(t)
    for a,v in kw.items():setattr(q,a,v)
    return q
def ma(op,a,b=None,c=None):
    q=nd('ShaderNodeMath',operation=op)
    for i,v in enumerate((a,b,c)):
        if v is None:continue
        if isinstance(v,(int,float)):q.inputs[i].default_value=v
        else:K.new(v,q.inputs[i])
    return q.outputs[0]
def mr_(x,a,b):
    q=nd('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP');K.new(x,q.inputs[0]);q.inputs[1].default_value=a;q.inputs[2].default_value=b;return q.outputs[0]
g_=nd('ShaderNodeNewGeometry');sp=nd('ShaderNodeSeparateXYZ');K.new(g_.outputs['Incoming'],sp.inputs[0]);dx,dy,dz=sp.outputs
t_=ma('DIVIDE',HO.x-WX,ma('MAXIMUM',ma('MULTIPLY',dx,-1.),.02))
u=ma('DIVIDE',ma('SUBTRACT',ma('MULTIPLY_ADD',dy,t_,HO.y),Y0),W);v_=ma('DIVIDE',ma('SUBTRACT',ma('MULTIPLY_ADD',dz,t_,HO.z),Z0),HT)
img=bpy.data.images.load(os.path.join(H,'plate','p0001.jpg'));img.source='SEQUENCE';rgb=nd('ShaderNodeCombineColor')
for k,sc in enumerate((1.014,1.,.984)):
    cb=nd('ShaderNodeCombineXYZ');K.new(ma('ADD',ma('MULTIPLY',ma('SUBTRACT',u,.5),sc),.5),cb.inputs[0]);K.new(ma('ADD',ma('MULTIPLY',ma('SUBTRACT',v_,.5),-sc),.5),cb.inputs[1])
    im=nd('ShaderNodeTexImage',image=img,interpolation='Cubic',extension='EXTEND');iu=im.image_user;iu.frame_duration=120;iu.frame_start=1;iu.frame_offset=0;iu.use_cyclic=True;iu.use_auto_refresh=True
    K.new(cb.outputs[0],im.inputs[0]);se=nd('ShaderNodeSeparateColor');K.new(im.outputs[0],se.inputs[0]);K.new(se.outputs[k],rgb.inputs[k])
a_=ma('SUBTRACT',ma('MULTIPLY',u,2.),1.);b_=ma('SUBTRACT',ma('MULTIPLY',v_,2.),1.)
rad=ma('ADD',ma('POWER',ma('ABSOLUTE',a_),2.8),ma('POWER',ma('ABSOLUTE',b_),2.8))
vig=ma('SUBTRACT',1.,mr_(rad,.34,1.25))
ee=nd('ShaderNodeEmission');K.new(rgb.outputs[0],ee.inputs[0]);K.new(ma('MULTIPLY',ma('MULTIPLY',vig,ma('POWER',t_,3.)),.0135),ee.inputs[1]);K.new(ee.outputs[0],nd('ShaderNodeOutputLight').inputs[0])
S.key(pr.data,'energy',[(1,4200),(140,3900),(480,3200)])

LP=Vector((-11.33,1.50,TZ+.088));LAIM=Vector((-12.6,-.4,4.55))
if USE['lamp_2c']:
    q=P139.take('lamp_2c',LP,(0,0,math.radians(118)));L0=q['desk_lamp_arm_01'];bpy.context.view_layer.update()
    li=[i for i,m in enumerate(L0.data.materials) if 'light' in m.name][0];pts=[L0.matrix_world@L0.data.vertices[v].co for p in L0.data.polygons if p.material_index==li for v in p.vertices];BU=sum(pts,Vector())/len(pts);nn=sum((L0.matrix_world.to_3x3()@p.normal for p in L0.data.polygons if p.material_index==li),Vector())
    m=L0.data.materials[li].copy();L0.data.materials[li]=m;b=[x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED'][0];b.inputs['Emission Color'].default_value=(1,.50,.17,1);b.inputs['Emission Strength'].default_value=26;print('灯泡',BU,nn.normalized());L0.visible_shadow=False
else:BU=LP+Vector((0,0,.45))
kl=S.light('台灯泡','POINT',BU-Vector((0,0,.05)),32,(1,.53,.21),.028);kl.visible_camera=False
for f in range(1,N+1,2):kl.data.energy=32*(1+.05*noise.noise((f*.31,2,1))-(.35 if f in(143,147) else 0));kl.data.keyframe_insert('energy',frame=f)

cupm=grain(S.mat('纸杯',(.62,.60,.55),.6,Subsurface_Weight=.15),90,.10);sl=grain(S.mat('杯套',(.26,.165,.085),.88),220,.35,(1,1,.2))
cof=S.mat('咖啡',(.03,.012,.005),.06);_n=cof.node_tree;_w=_n.nodes.new('ShaderNodeTexWave');_w.wave_type='RINGS';_w.rings_direction='SPHERICAL';_w.inputs['Scale'].default_value=48;_c=_n.nodes.new('ShaderNodeTexCoord');_b=_n.nodes.new('ShaderNodeBump');_b.inputs['Distance'].default_value=.004
_m=_n.nodes.new('ShaderNodeVectorMath');_m.inputs[1].default_value=(0,0,-.081);_n.links.new(_c.outputs['Object'],_m.inputs[0]);_n.links.new(_m.outputs[0],_w.inputs['Vector']);_n.links.new(_w.outputs[1],_b.inputs['Height']);_n.links.new(_b.outputs[0],_n.nodes['Principled BSDF'].inputs['Normal'])
for f in range(1,N+1):
    t=(f-1)/30;a=sum(math.exp(-(t-q)*5) for q in(4.65,4.95,7.2,7.35,7.5,7.6,7.75,7.9,8.0,8.1,8.25,8.4,9.9) if t>=q)
    _b.inputs['Strength'].default_value=min(1,.6*a);_b.inputs['Strength'].keyframe_insert('default_value',frame=f);_w.inputs['Phase Offset'].default_value=-t*22;_w.inputs['Phase Offset'].keyframe_insert('default_value',frame=f)
stm=[]
def steam(loc,h,seed,w=.11):
    m=bpy.data.materials.new(f'热气{seed}');m.use_nodes=True;t=m.node_tree;A=t.nodes;Q=t.links;A.clear()
    def a_(x,**k):
        y=A.new(x)
        for i,v in k.items():setattr(y,i,v)
        return y
    def mm(op,p,q=None):
        y=a_('ShaderNodeMath',operation=op)
        for i,v in enumerate((p,q)):
            if v is None:continue
            if isinstance(v,(int,float)):y.inputs[i].default_value=v
            else:Q.new(v,y.inputs[i])
        return y.outputs[0]
    tc=a_('ShaderNodeTexCoord');sx=a_('ShaderNodeSeparateXYZ');Q.new(tc.outputs['UV'],sx.inputs[0]);mp=a_('ShaderNodeMapping');Q.new(tc.outputs['UV'],mp.inputs[0]);mp.inputs['Scale'].default_value=(22,7,1)
    for f in(1,N):mp.inputs['Location'].default_value=(seed,-f/30*1.05,0);mp.inputs['Location'].keyframe_insert('default_value',frame=f)
    S.linear(t)
    nz=a_('ShaderNodeTexNoise');Q.new(mp.outputs[0],nz.inputs[0]);nz.inputs['Scale'].default_value=1.;nz.inputs['Detail'].default_value=6;nz.inputs['Distortion'].default_value=1.2
    z=mm('DIVIDE',sx.outputs[1],h);x=mm('DIVIDE',sx.outputs[0],w)
    wob=mm('ADD',x,mm('MULTIPLY',mm('SUBTRACT',nz.outputs[0],.5),mm('ADD',mm('MULTIPLY',z,3.4),.35)))
    core=mm('MAXIMUM',mm('SUBTRACT',1.,mm('POWER',mm('ABSOLUTE',mm('DIVIDE',wob,mm('ADD',mm('MULTIPLY',z,.9),.42))),2.)),0.)
    al=mm('MULTIPLY',mm('MULTIPLY',core,mm('MAXIMUM',mm('SUBTRACT',nz.outputs[0],.34),0.)),mm('MULTIPLY',mm('MULTIPLY',mm('MINIMUM',mm('MULTIPLY',z,9.),1.),mm('MAXIMUM',mm('SUBTRACT',1.,z),0.)),1.25))
    al=mm('MINIMUM',al,.15)
    mx=a_('ShaderNodeMixShader');tr=a_('ShaderNodeBsdfTransparent');df=a_('ShaderNodeBsdfDiffuse');tl=a_('ShaderNodeBsdfTranslucent');ad=a_('ShaderNodeAddShader');ot=a_('ShaderNodeOutputMaterial')
    Q.new(df.outputs[0],ad.inputs[0]);Q.new(tl.outputs[0],ad.inputs[1]);Q.new(al,mx.inputs[0]);Q.new(tr.outputs[0],mx.inputs[1]);Q.new(ad.outputs[0],mx.inputs[2]);Q.new(mx.outputs[0],ot.inputs[0])
    V=[(x_,0,h*k/20) for k in range(21) for x_ in(-w*1.6,w*1.6)];o=S.mesh(f'热气片{seed}',V,[(2*k,2*k+1,2*k+3,2*k+2) for k in range(20)],m,True);uv=o.data.uv_layers.new(name='UV')
    for lp in o.data.loops:c=V[lp.vertex_index];uv.data[lp.index].uv=(c[0],c[2])
    o.location=loc;o.rotation_euler=(0,0,math.radians(75));o.visible_shadow=False
    a=Vector((HO.x-loc[0],HO.y-loc[1],0)).normalized();lx=a.x*math.cos(math.radians(75))+a.y*math.sin(math.radians(75));ly=-a.x*math.sin(math.radians(75))+a.y*math.cos(math.radians(75))
    o.shape_key_add(name='B');k_=o.shape_key_add(name='往洞口');
    for q,c in enumerate(V):u_=c[2]/h;k_.data[q].co=(c[0]*(1-.35*u_)+lx*.42*u_**1.6,ly*.42*u_**1.6,c[2]*(1-.12*u_))
    for f,v in((1,.12),(100,.2),(250,.15),(290,.55),(330,.85),(480,1.)):k_.value=v;k_.keyframe_insert('value',frame=f)
    return o
def cup(x,y,seed,hot=True):
    p=[(.0,.002),(.028,.002),(.030,0),(.0385,.094),(.041,.096),(.041,.100),(.038,.100),(.0365,.093),(.0355,.080)];c=lathe(f'纸杯{seed}',p,cupm,28,(x,y,TZ));lathe('套',[(.0335,.028),(.0375,.075)],sl,28,(0,0,0),c);lathe('面',[(.0005,.081),(.0357,.081)],cof,28,(0,0,0),c);c.rotation_euler.z=seed
    if hot:steam((x,y,TZ+.085),.34,seed,.062)
for i,(x,y) in enumerate(((-11.1,1.30),) if TB else ((-10.94,3.02),(-11.22,2.70),(-10.62,3.62),(-11.1,1.30))):cup(x,y,i+4 if TB else i+1)
if TB:
    HIT=[4.65,4.95,*[(F_SPOON+3.9*i)/30 for i in range(10)],F_GLOVE/30]
    for i,(n,l) in enumerate((('CUP_TREMBLE','LIQUID'),('CUP_3','CUP_3_COFFEE'),('CUP_5','CUP_5_COFFEE'))):
        c=TB[n];p=TO+c.location;steam((p.x,p.y,p.z+.075),.34,i+1,.062);kb=TB[l].data.shape_keys.key_blocks;c0=c.location.copy()
        for f in range(1,N+1):
            t=f/30;a=min(1.,sum((1. if h<5 else .55)*math.exp(-(t-h)*2.6) for h in HIT if t>=h))
            for k,v in(('RIPPLE_A',a*math.cos(2*math.pi*5*t)),('RIPPLE_B',a*math.sin(2*math.pi*5*t))):kb[k].slider_min=-1;kb[k].value=v;kb[k].keyframe_insert('value',frame=f)
            j=sum((.0012 if h<5 else .0004)*math.exp(-(t-h)*9)*math.sin((t-h)*70+i) for h in HIT if t>=h);c.location=c0+Vector((j,j*.4,abs(j)*.5));c.keyframe_insert('location',frame=f)

def coat(ch,col,seed,flip=1):
    r=random.Random(seed);nu,nv=22,46;V=[];F=[];mm=S.mat(f'大衣_{seed}',col,.72,Sheen_Weight=.25)
    path=[(-.12,.50),(-.17,.62),(-.205,.76),(-.225,.865),(-.262,.905),(-.300,.865),(-.315,.74),(-.325,.55),(-.335,.36),(-.33,.20)]
    for j in range(nv):
        q=j/(nv-1)*(len(path)-1);i=min(int(q),len(path)-2);w=q-i;x=path[i][0]*(1-w)+path[i+1][0]*w;z=path[i][1]*(1-w)+path[i+1][1]*w;s=j/(nv-1)
        hw=.245+.05*max(0,s-.45)+(.015*math.sin(s*9+seed))
        for k in range(nu):
            a=k/(nu-1)*2-1;f_=noise.noise((a*3.1+seed,s*2.,.3))*.035+math.sin(a*11+seed+s*2)*.012*min(1,abs(s-.4)*4)
            puff=.014*abs(math.sin(s*math.pi*9))**.6;sg=1 if s<.42 else -1
            V.append((x+sg*(puff+f_*.8)-.02*a*a*sg,a*hw+f_*.5,z-.035*a*a*(1 if .3<s<.55 else .4)+f_*.3))
    F=[(j*nu+k,j*nu+k+1,(j+1)*nu+k+1,(j+1)*nu+k) for j in range(nv-1) for k in range(nu-1)]
    o=S.mesh(f'大衣{seed}',V,F,mm,True,ch);q=o.modifiers.new('t','SOLIDIFY');q.thickness=.022;q=o.modifiers.new('s','SUBSURF');q.levels=q.render_levels=1
    for sd in(-1,1):
        P=[(-.262,sd*.20,.875),(-.27,sd*.275,.80),(-.275,sd*.30,.66),(-.268+.03*sd,sd*.295,.50),(-.25,sd*(.285+r.uniform(-.02,.02)),.36+r.uniform(-.03,.03))];V=[];n_=14;m_=25
        for i in range(m_):
            q=i/(m_-1)*4;a=min(int(q),3);w=q-a;c=Vector(P[a]).lerp(Vector(P[a+1]),w);rr=(.066-.012*q/4)*(1+.13*abs(math.sin(q*4.2)))
            for k in range(n_):t=2*math.pi*k/n_;b=1+.18*noise.noise((math.cos(t)*1.5+seed,math.sin(t)*1.5,q*1.6));V.append((c.x+rr*.75*b*math.cos(t),c.y+rr*b*math.sin(t),c.z))
        F=[(i*n_+k,i*n_+(k+1)%n_,(i+1)*n_+(k+1)%n_,(i+1)*n_+k) for i in range(m_-1) for k in range(n_)]
        s_=S.mesh(f'袖{seed}{sd}',V,F,mm,True,ch)
        for f,a in((1,0),(90,.02),(190,-.015),(280,.02),(360,0)):s_.rotation_euler.y=a*sd;s_.keyframe_insert('rotation_euler',frame=f)
    return o
if not USE['coats_2c']:
    for k,col,sd in(('near',(.030,.030,.036),11),('far1',(.05,.065,.045),8),('far2',(.055,.05,.045),14),('t0a',(.13,.04,.03),5)):coat(CH[k],col,sd)
def hs_(f):
    t=(f-F_COAT-4)/30
    if t<0:return ((0,0,.05),)
    return ((.62*math.exp(-t/1.9)*math.sin(2*math.pi*t/.98)+.02*math.sin(t*6.4),0,.05+.9*math.exp(-t/1.5)*math.sin(2*math.pi*t/1.7)),)
if USE['coats_2c']:
    CO=Vector((-13.17,1.39,3.65));TC_=P139.take('coats_2c',CO);HK=[.535];RZ=5.42
    for i in range(5,10):
        for o in(TC_[f'COAT_{i}'],*TC_[f'COAT_{i}'].children_recursive):o.hide_render=True
    TC_['PUDDLE'].hide_render=True
    c3=TC_['COAT_GONE'];hg=TC_['HANGER'];hg.name='衣架身';hr=hg.location.copy();er_=hg.rotation_euler.copy();cr=c3.location.copy();cq=c3.rotation_euler.copy();c3.rotation_mode=hg.rotation_mode='XYZ'
    def cg(f):
        d=Vector((0,-.10,.10))*min(1,max(0,(f-F_COAT)/4)) if f<F_COAT+4 else Vector((.10,-.10-.55*((f-F_COAT-4)/8)**1.3,.10-1.15*((f-F_COAT-4)/8)**1.6))
        a=(0,0,0) if f<F_COAT else (.5*min(1,(f-F_COAT)/9),0,.2*min(1,(f-F_COAT)/5));return cr+d,[p+q for p,q in zip(cq,a)]
    bake(c3,cg,F_COAT-1,F_COAT+12)
    for o in[c3,*c3.children_recursive]:
        if o!=hg:S.key(o,'hide_render',[(1,False),(F_COAT+11,False),(F_COAT+12,True)],'CONSTANT')
    bake(hg,lambda f:([p+q for p,q in zip(er_,(hs_(f)[0][0],0,hs_(f)[0][2]-.05))],),F_COAT,N,1,('rotation_euler',))
    S.key(hg,'hide_render',[(1,True),(F_COAT+3,True),(F_COAT+4,False)],'CONSTANT')
else:
    RY=.30;RZ=5.42
    wd=S.mat('旧木板',(.16,.09,.045),.6);hk=S.mat('铁钩',(.25,.23,.20),.4,1.);box('衣钩板',(WX,RY,RZ-.045),(WX+.022,RY+.92,RZ+.045),wd,.004)
    def wire(name,pts,r,mt,parent=None,n=8,closed=False):
        V=[];p=[Vector(q) for q in pts];m_=len(p)
        for i,q in enumerate(p):
            a=p[(i-1)%m_] if closed or i else q;c=p[(i+1)%m_] if closed or i<m_-1 else q;d=(c-a).normalized();s_=d.cross(Vector((1,.01,0))).normalized();u_=s_.cross(d)
            for k in range(n):e=2*math.pi*k/n;V.append(q+(s_*math.cos(e)+u_*math.sin(e))*r)
        return S.mesh(name,V,[(i*n+k,i*n+(k+1)%n,((i+1)%m_)*n+(k+1)%n,((i+1)%m_)*n+k) for i in range(m_ if closed else m_-1) for k in range(n)],mt,True,parent)
    HK=[RY+.16+.23*i for i in range(4)]
    for y in HK:wire('钩',[(WX+.02,y,RZ+.02),(WX+.05,y,RZ+.02),(WX+.075,y,RZ+.0),(WX+.08,y,RZ-.022),(WX+.092,y,RZ-.03),(WX+.105,y,RZ-.018),(WX+.108,y,RZ+.004)],.0042,hk)
    def hang(y,col,seed,ln=.86,wd_=.23):
        """render script"""
        e=O.new(f'挂衣{seed}',None);sc_.collection.objects.link(e);e.location=(WX+.085,y,RZ-.03);mt=S.mat(f'羽绒{seed}',col,.5,Sheen_Weight=.3);nu,nv=48,90;V=[]
        for j in range(nv):
            s_=j/(nv-1);w_=.05+wd_*min(1,s_*7)**.55*(1+.16*s_);d_=.045+.075*min(1,s_*5)**.7;pf=.78+.22*abs(math.sin(s_*math.pi*10))**.45
            for k in range(nu):a=2*math.pi*k/nu;nn_=noise.noise((math.cos(a)*1.8+seed,math.sin(a)*1.8,s_*5));V.append((d_*math.cos(a)*(pf+.25*nn_),w_*math.sin(a)*(pf*.35+.65+.12*nn_),-s_*ln+.02*noise.noise((a,s_*3,seed))))
        S.mesh(f'挂衣身{seed}',V,[(j*nu+k,j*nu+(k+1)%nu,(j+1)*nu+(k+1)%nu,(j+1)*nu+k) for j in range(nv-1) for k in range(nu)],mt,True,e)
        for sd in(-1,1):
            P_=[(.0,sd*wd_*.75,-.07),(.015,sd*(wd_+.045),-.20),(.03,sd*(wd_+.06),-.42),(.03,sd*(wd_+.045),-.62)];V=[];m_=40;n_=18
            for i in range(m_):
                q=i/(m_-1)*3;a=min(int(q),2);w_=q-a;c=Vector(P_[a]).lerp(Vector(P_[a+1]),w_);rr=(.068-.015*q/3)*(.80+.20*abs(math.sin(q*3.6))**.5)
                for k in range(n_):t=2*math.pi*k/n_;V.append((c.x+rr*math.cos(t)*.85,c.y+rr*math.sin(t),c.z))
            S.mesh(f'挂衣袖{seed}',V,[(i*n_+k,i*n_+(k+1)%n_,(i+1)*n_+(k+1)%n_,(i+1)*n_+k) for i in range(m_-1) for k in range(n_)],mt,True,e)
        return e
    c1=hang(HK[1]+.03,(.035,.045,.075),21);c2=hang(HK[2]+.05,(.06,.07,.045),22,.95,.25);c3=hang(HK[0],(.19,.025,.06),23,.74,.20)
    bake(c3,lambda f:(Vector((WX+.085,HK[0],RZ-.03))+(Vector((.0,-.10,.10))*min(1,max(0,(f-F_COAT)/4)) if f<F_COAT+4 else Vector((.10,-.10-.55*((f-F_COAT-4)/8)**1.3,.10-1.15*((f-F_COAT-4)/8)**1.6))),(0,0,0) if f<F_COAT else (.5*min(1,(f-F_COAT)/9),0,.2)),F_COAT-1,F_COAT+12)
    for o in[c3]+list(c3.children):S.key(o,'hide_render',[(1,False),(F_COAT+11,False),(F_COAT+12,True)],'CONSTANT')
    hg=O.new('空衣架',None);sc_.collection.objects.link(hg);hg.location=(WX+.092,HK[0],RZ-.020);hw=S.mat('铁丝',(.45,.43,.40),.3,1.)
    wire('衣架钩',[(0,.018*math.sin(a),-.0+.018-.018*math.cos(a)-.0) for a in[k*.26 for k in range(-2,11)]][::-1]+[(0,0,-.02),(0,0,-.055)],.0016,hw,hg)
    wire('衣架身',[(0,0,-.055),(0,.10,-.095),(0,.205,-.150),(0,.212,-.160),(0,.20,-.166),(0,0,-.166),(0,-.20,-.166),(0,-.212,-.160),(0,-.205,-.150),(0,-.10,-.095)],.0016,hw,hg,closed=True)
    def hs_(f):
        t=(f-F_COAT-4)/30
        if t<0:return ((0,0,.05),)
        return ((.62*math.exp(-t/1.9)*math.sin(2*math.pi*t/.98)+.02*math.sin(t*6.4),0,.05+.9*math.exp(-t/1.5)*math.sin(2*math.pi*t/1.7)),)
    bake(hg,hs_,F_COAT,N,1,('rotation_euler',))
    for o in list(hg.children):S.key(o,'hide_render',[(1,True),(F_COAT+3,True),(F_COAT+4,False)],'CONSTANT')

PU=Vector((-12.88,1.62,FZ));pum=grain(S.mat('净化器壳',(.30,.29,.26),.5),40,.25);box('净化器',PU+Vector((-.12,-.17,.03)),PU+Vector((.12,.17,.62)),pum,.035)
for k in range(13):box('净化器格',PU+Vector((.112,-.13,.10+.027*k)),PU+Vector((.128,.13,.114+.027*k)),pum,.003)
box('净化器绿灯',PU+Vector((.115,.095,.555)),PU+Vector((.124,.107,.567)),emis('绿灯珠',(.12,1.,.30),9.)[0],.002)
pg=S.light('净化器光','POINT',PU+Vector((.16,.10,.56)),.06,(.15,1.,.35),.01);pg.visible_camera=False

if not USE['table_2c']:
    gm=bpy.data.materials['桌玻璃'].node_tree.nodes['Principled BSDF'];gm.inputs['Base Color'].default_value=(.10,.14,.13,1);gm.inputs['Roughness'].default_value=.12;gm.inputs['Alpha'].default_value=.55
    pap=grain(S.mat('旧报纸',(.34,.31,.24),.92),260,.45,(1,.06,1))
    for x,y,a,s_ in((-11.15,3.35,.3,.19),(-11.22,3.72,1.2,.16),(-10.75,3.45,.8,.2),(-11.12,1.35,.4,.18)):
        q=26;V=[(s_*(i/(q-1)*2-1),s_*.72*(j/(q-1)*2-1),.002+.012*abs(noise.noise((i*.17+x*9,j*.17,y)))+.03*max(0,abs(j/(q-1)*2-1)-.75)*(1 if i%2 else .9)) for i in range(q) for j in range(q)];o=S.mesh('报纸',V,[(i*q+j,(i+1)*q+j,(i+1)*q+j+1,i*q+j+1) for i in range(q-1) for j in range(q-1)],pap,True);o.location=(x,y,TZ);o.rotation_euler=(0,0,a)
    tape=S.mat('胶带卷',(.50,.38,.18),.3)
    for x,y in((-11.28,3.18),(-10.68,2.62)):lathe('胶带',[(.026,0),(.044,0),(.045,.002),(.045,.022),(.044,.024),(.026,.024),(.026,0)],tape,48,(x,y,TZ+.004))

PB=Vector((-11.00,2.545,TZ+.0045))
def jolt(f):
    t=(f-F_CHAIR-3)/30;return 0. if t<=0 else math.exp(-t*7)*math.sin(t*46)
if TB:nb=TB['TISSUE_BOX'];nr=nb.location.copy();bake(nb,lambda f:(nr+Vector((.05*min(1,max(0,(f-F_CHAIR-3)/5)),0,.004*abs(jolt(f)))),(0,0,.10+.08*min(1,max(0,(f-F_CHAIR-3)/5)))),F_CHAIR,F_CHAIR+40)
else:nb=box('餐巾盒',(-.045,-.055,0),(.045,.055,.088),grain(S.mat('盒纸',(.30,.25,.18),.85),45,.4),.003);bake(nb,lambda f:(PB+Vector((-.058-.02*min(1,max(0,(f-F_CHAIR-3)/5)),0,.004*abs(jolt(f)))),(0,0,.12+.08*min(1,max(0,(f-F_CHAIR-3)/5)))),F_CHAIR,F_CHAIR+40)
if TB:ph=TB['PHONE']
else:ph=O.new('手机',None);sc_.collection.objects.link(ph)
ph.rotation_mode='QUATERNION';pr_,qr_=ph.location.copy(),ph.rotation_quaternion.copy()
if not TB:pb=box('手机壳',(-.081,-.0385,-.0045),(.081,.0385,.0040),grain(S.mat('手机黑',(.012,.012,.014),.30),30,.5,bump=.03),.0035,ph)
def phone(f):
    t=(f-F_CHAIR-3)/30;th=1.12;x=0;yw=.05
    if t>0:q=min(1,t/.42);q=1-(1-q)**2.2;x=.064*q;yw=.05+.13*q;th=1.12-.66*q+.06*jolt(f)
    else:x=.0006*math.sin(f*.9);th+=.003*math.sin(f*1.3)
    return PB+Vector((x,.0,.0385*math.sin(th)+.004)),(Matrix.Rotation(yw,3,'Z')@Matrix.Rotation(th,3,'Y')@Matrix.Rotation(math.pi/2,3,'Z')).to_quaternion()
if TB:
    p1_,q1_=phone(1);print('手机朝向差',math.degrees(q1_.rotation_difference(qr_).angle))
    def phone_(f):p,q=phone(f);return pr_+p-p1_,q@q1_.inverted()@qr_
    bake(ph,phone_,1,F_CHAIR+45,1,('location','rotation_quaternion'))
else:bake(ph,phone,1,F_CHAIR+45,1,('location','rotation_quaternion'))
sm,ss=emis('手机屏',(1,1,1),3.);t=sm.node_tree;tc=t.nodes.new('ShaderNodeTexCoord');ims=[]
for k in('game','over'):
    q=t.nodes.new('ShaderNodeTexImage');q.image=bpy.data.images.load(os.path.join(H,'plate',k+'.png'));ims.append(q)
mp=t.nodes.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(1,.125,1);t.links.new(tc.outputs['UV'],mp.inputs[0]);t.links.new(mp.outputs[0],ims[0].inputs[0]);t.links.new(tc.outputs['UV'],ims[1].inputs[0])
mxx=t.nodes.new('ShaderNodeMix');mxx.data_type='RGBA';t.links.new(ims[0].outputs[0],mxx.inputs[6]);t.links.new(ims[1].outputs[0],mxx.inputs[7]);

def ns(sc,lo,hi,vec=(1,1,1),dist=0.):
    a=t.nodes.new('ShaderNodeMapping');a.inputs['Scale'].default_value=vec;a.inputs['Rotation'].default_value=(0,0,.6);t.links.new(tc.outputs['UV'],a.inputs[0]);b=t.nodes.new('ShaderNodeTexNoise');b.inputs['Scale'].default_value=sc;b.inputs['Detail'].default_value=5;b.inputs['Distortion'].default_value=dist;t.links.new(a.outputs[0],b.inputs['Vector']);c=t.nodes.new('ShaderNodeMapRange');c.interpolation_type='SMOOTHSTEP';c.inputs[1].default_value=.38;c.inputs[2].default_value=.66;c.inputs[3].default_value=lo;c.inputs[4].default_value=hi;t.links.new(b.outputs[0],c.inputs[0]);return c.outputs[0]
fg=t.nodes.new('ShaderNodeMix');fg.data_type='RGBA';fg.blend_type='MULTIPLY';fg.inputs[0].default_value=1;t.links.new(mxx.outputs[2],fg.inputs[6]);t.links.new(ns(3.2,1.,.42,(2.2,.8,1),1.4),fg.inputs[7]);t.links.new(fg.outputs[2],t.nodes['Principled BSDF'].inputs['Emission Color']);t.links.new(ns(4.5,.07,.46,(2.4,.9,1),2.),t.nodes['Principled BSDF'].inputs['Roughness'])
if TB:sf=TB['PHONE_SCREEN'];sf.name='手机屏面';sf.data=sf.data.copy();sf.data.materials.clear();sf.data.materials.append(sm)
else:
  sf=S.mesh('手机屏面',[(-.077,-.0350,.0042),(.077,-.0350,.0042),(.077,.0350,.0042),(-.077,.0350,.0042)],[(0,1,2,3)],sm,parent=ph);uv=sf.data.uv_layers.new(name='UV')
  for j,c in enumerate(((0,0),(1,0),(1,1),(0,1))):uv.data[j].uv=c
pl=S.light('手机光','AREA',(0,0,0),1.,(.5,.8,1),.09);pl.parent=ph;pl.location=(0,0,.02);pl.rotation_euler=(math.pi,0,0);pl.visible_camera=False
def scr(f,e,col,ovr,cell=0):
    for own,path,v in((ss,'default_value',e*(2.6 if ovr else 3.)),(pl.data,'energy',.55*e),(pl.data,'color',col),(mxx.inputs[0],'default_value',float(ovr))):setattr(own,path,v);own.keyframe_insert(path,frame=f)
    mp.inputs['Location'].default_value=(0,cell/8,0);mp.inputs['Location'].keyframe_insert('default_value',frame=f)
f=1;k=0
while f<F_OVER-3:scr(f,R.choice([.85,1.,1.15]),R.choice([(.25,.7,1),(.3,.6,1),(.4,.9,.8)]),0,k%8);k+=1;f+=R.randint(4,8)
for f,e in((F_OVER-2,.03),(F_OVER,.55),(F_OVER+4,.07),(F_OVER+8,.55),(F_OVER+12,.07),(F_OVER+16,.40),(206,.32),(232,.12),(330,.06),(334,.0)):scr(f,e,(1,.03,.02),1)
S.linear(t,True);S.linear(pl.data,True)

A0=Vector((-11.92,1.99));A1=Vector((-12.50,2.07))
def chair_at(f):
    t=(f-F_CHAIR)/30
    if t<=0:return A0,0.,-.10+.010*math.sin(f*.11)
    u=1-(1-min(1,t/.42))**2.6;p=A0.lerp(A1,u)
    if t<.30:ti=.40*math.sin(t/.30*math.pi/2)
    elif t<.50:ti=.40+.012*math.sin((t-.30)/.20*math.pi)
    elif t<.86:ti=.41*(1-((t-.50)/.36)**2)
    else:ti=.07*abs(math.sin((t-.86)*13))*math.exp(-(t-.86)*4.2)
    return p,-ti,-.10-.20*u
def cb_(f):p,ti,yw=chair_at(f);return (p.x+.22*(math.cos(ti)-1),p.y,FZ+.22*math.sin(-ti)),(0,ti,yw)
bake(bc,cb_,1,F_CHAIR+75)
if not USE['chairs_2c']:coat(bc,(.10,.10,.11),17)

V=[];nu,nv=30,34
for sd in(-1,1):
    for j in range(nv):
        for i in range(nu):
            a=i/(nu-1)*2-1;b=j/(nv-1);th=.050*(1-abs(a)**2.4)*(1-.55*b)*min(1,b*7+.25);c=noise.noise((a*4+sd,b*5,2.))*.013+noise.noise((a*11+sd,b*13,7.))*.004
            V.append((sd*(th+.004)+c-.03*b*b,a*(.080+.01*b)+c*.4,b*.20+.012*math.sin(a*5)*b))
F=[(q*nu*nv+j*nu+i,q*nu*nv+j*nu+i+1,q*nu*nv+(j+1)*nu+i+1,q*nu*nv+(j+1)*nu+i) for q in(0,1) for j in range(nv-1) for i in range(nu-1)]
bg=S.mesh('玉米片袋',V,F,S.mat('袋子',(.45,.06,.015),.26,.3),True);bg.rotation_mode='XYZ';G0=Vector((-11.20,2.385,TZ+.003))
def bag_at(f):
    t=(f-F_CHAIR)/30-.10
    if t<=0:return G0,(0,.05,.25)
    tip=min(2.6,1.0*t+16*t*t);tf=max(0,t-.24);z=G0.z-4.9*tf*tf;return Vector((G0.x-.05*min(t,.8),G0.y-.10*min(1,t/.24)-.55*tf,max(FZ+.05,z))),(tip,.05,.25+.3*min(t,.6))
if TB:
    bg.hide_render=True;bg=TB['CHIPS_BAG'];br=bg.location.copy();b0,e0=bag_at(1);S.key(TB['CHIP_13'],'hide_render',[(1,False),(F_CHAIR+3,False),(F_CHAIR+4,True)],'CONSTANT')
    bake(bg,lambda f:(br+bag_at(f)[0]-b0,[a-b*(k!=2) for k,(a,b) in enumerate(zip(bag_at(f)[1],e0))]),F_CHAIR,F_CHAIR+30)
else:bake(bg,bag_at,F_CHAIR,F_CHAIR+30)
chp=grain(S.mat('玉米片',(.72,.34,.05),.75),120,.45)
for i in range(34):
    sz=R.uniform(.7,1.1);V=[(sz*x,sz*y,z+.006*math.sin(y*40)) for x,y,z in((0,.030,.004),(-.014,.006,.007),(-.027,-.018,0),(0,-.020,.006),(.027,-.018,.005),(.014,.006,.008),(0,-.002,.010))];o=S.mesh(f'玉米片{i}',V,[(0,1,6),(1,2,6),(2,3,6),(3,4,6),(4,5,6),(5,0,6)],chp,True);o.rotation_mode='XYZ'
    if TB:o.data=TB[f'CHIP_{i%17}'].data
    else:o.modifiers.new('s','SOLIDIFY').thickness=.0016
    t0=.17+.006*i;p0=G0+Vector((R.uniform(-.03,.03),R.uniform(-.13,-.03),R.uniform(.10,.19)));v0=Vector((R.uniform(-.55,.75),R.uniform(-.75,.45),R.uniform(.6,2.1)));w=[R.uniform(-11,11) for _ in range(3)];r0=[R.uniform(-1,1) for _ in range(3)]
    def lev(p):return TZ+.004 if (-11.42<p.x<-10.52 and p.y>2.3) else FZ+.004
    tl=0
    while True:
        tl+=1/120;q=p0+v0*tl-Vector((0,0,4.9*tl*tl))
        if (q.z<=lev(q) and v0.z-9.8*tl<0 and q.z>lev(q)-.05) or tl>2:break
    end=Vector((q.x,q.y,lev(q)))
    def cf(f):
        t=(f-F_CHAIR)/30-t0
        if t<0:return p0,r0
        if t<tl:return p0+v0*t-Vector((0,0,4.9*t*t)),[r0[k]+w[k]*t for k in range(3)]
        return end,(.05,.04,r0[2]+w[2]*tl)
    bake(o,cf,F_CHAIR-1,F_CHAIR+36);S.key(o,'hide_render',[(1,True),(F_CHAIR+int(t0*30),True),(F_CHAIR+int(t0*30)+1,False)],'CONSTANT')

st=S.mat('勺钢',(.62,.60,.57),.17,1.)
def spoonmesh():
    L=.135;P=[];n=34;m=11
    for i in range(n):
        s=i/(n-1);x=s*L
        if s<.27:w=.0125*math.sqrt(max(0,1-((s-.135)/.135)**2))+.0006;dep=.0055*(1-((s-.135)/.135)**2)
        else:q=(s-.27)/.73;w=.0024+.0032*q**1.6;dep=0
        zc=.0065*math.sin(max(0,s-.2)/.8*math.pi*.9)
        for k in range(m):a=k/(m-1)*2-1;P.append((x,a*w,.0062+zc-dep*(1-a*a)))
    F=[(i*m+k,(i+1)*m+k,(i+1)*m+k+1,i*m+k+1) for i in range(n-1) for k in range(m-1)];return P,F
P,F=spoonmesh();SP=[(-10.83,2.40),(-10.62,2.80),(-10.92,2.72),(-11.06,2.98),(-11.10,2.86),(-10.66,2.47),(-10.60,2.98),(-11.02,2.44),(-10.86,2.92),(-11.16,2.60)]
if TB:SP=[tuple((TO+TB[f'SPOON_{i:02d}'].location).xy) for i in range(10)]
for i,(x,y) in enumerate(SP):
    f0=F_SPOON+round(i*3.9+R.uniform(-1.2,1.2));e=O.new(f'勺根{i}',None);sc_.collection.objects.link(e);o=S.mesh(f'小勺{i}',P,F,st,True,e);o.modifiers.new('t','SOLIDIFY').thickness=.0011;q=o.modifiers.new('s','SUBSURF');q.levels=q.render_levels=1
    yaw=R.uniform(0,6.28);HH=.42
    if TB:q=TB[f'SPOON_{i:02d}'];o.name=f'替身勺{i}';o.hide_render=True;o=q;o.name=f'小勺{i}';lr,er=o.location.copy(),o.rotation_euler.copy()
    HH=.42;T0=1.3*math.sqrt(2*HH/9.8);p0_=R.uniform(.25,.7)*R.choice([-1,1]);r0_=R.uniform(-.8,.8);dv=Vector((R.uniform(-.05,.05),R.uniform(-.05,.05),0))
    def sf_(f):
        t=(f-f0)/30
        if t<0:
            s_=max(0,1+t/T0);z=HH*(1-s_*s_);k_=1-s_;return Vector((x,y,TZ+.004+z))-dv*k_*2,(r0_*(.3+.7*k_),p0_*(.45+.55*k_),yaw-.6*k_)
        bz=.050*abs(math.sin(t*17))*math.exp(-t*8);return Vector((x,y,TZ+.004+bz))+dv*(1-math.exp(-t*7)),(.60*math.exp(-t*3.1)*math.sin(t*25+i),-.13*abs(math.sin(t*17))*math.exp(-t*6),yaw+.35*(1-math.exp(-t*5))*(-1)**i)
    if TB:
        pe,ee_=sf_(N)
        bake(o,lambda f:(lr+sf_(f)[0]-pe,[a+b-c for a,b,c in zip(er,sf_(f)[1],ee_)]),f0-13,min(N,f0+75))
    else:bake(e,sf_,f0-13,min(N,f0+75))
    S.key(o,'hide_render',[(1,True),(f0-12,True),(f0-11,False)],'CONSTANT')

sc=sc_
def nodes(m):return m.node_tree.nodes,m.node_tree.links,m.node_tree.nodes['Principled BSDF']
def bumpy(m,scale=60,strength=.3,dist=.002,detail=6,rough=None,coord='Object',stretch=(1,1,1)):
    N,L,b=nodes(m);t=N.new('ShaderNodeTexCoord');mp=N.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=stretch;n=N.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=detail
    L.new(t.outputs[coord],mp.inputs[0]);L.new(mp.outputs[0],n.inputs['Vector']);u=N.new('ShaderNodeBump');u.inputs['Strength'].default_value=strength;u.inputs['Distance'].default_value=dist;L.new(n.outputs[0],u.inputs['Height']);L.new(u.outputs[0],b.inputs['Normal'])
    if rough:
        r=N.new('ShaderNodeMapRange');r.inputs[1].default_value=.35;r.inputs[2].default_value=.65;r.inputs[3].default_value,r.inputs[4].default_value=rough;L.new(n.outputs[0],r.inputs[0]);L.new(r.outputs[0],b.inputs['Roughness'])
    return m
def tint(m,c2,scale=8,lo=.4,hi=.65,amt=1.):
    N,L,b=nodes(m);c1=tuple(b.inputs['Base Color'].default_value);t=N.new('ShaderNodeTexCoord');n=N.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=8;L.new(t.outputs['Object'],n.inputs['Vector'])
    r=N.new('ShaderNodeMapRange');r.inputs[1].default_value=lo;r.inputs[2].default_value=hi;r.inputs[4].default_value=amt;L.new(n.outputs[0],r.inputs[0]);x=N.new('ShaderNodeMix');x.data_type='RGBA';L.new(r.outputs[0],x.inputs[0]);x.inputs[6].default_value=c1;x.inputs[7].default_value=(*c2,1);L.new(x.outputs[2],b.inputs['Base Color']);return m
def tube(name,pts,rad,mt,n=10,closed=False,parent=None,M=None):
    vs=[];fs=[];pts=[Vector(p) for p in pts];N=len(pts);up=Vector((0,0,1))
    for i,p in enumerate(pts):
        a=pts[(i-1)%N] if closed or i else p;c=pts[(i+1)%N] if closed or i<N-1 else p;d=(c-a).normalized();s=d.cross(up);s=s.normalized() if s.length>1e-4 else Vector((1,0,0));u=s.cross(d)
        for k in range(n):q=2*math.pi*k/n;vs.append(p+(s*math.cos(q)+u*math.sin(q))*rad)
    for i in range(N if closed else N-1):
        for k in range(n):j=(i+1)%N;fs.append((i*n+k,i*n+(k+1)%n,j*n+(k+1)%n,j*n+k))
    if not closed:fs+=[tuple(range(n))[::-1],tuple(range((N-1)*n,N*n))]
    o=S.mesh(name,vs,fs,mt,True)
    if parent:o.parent=parent
    if M is not None:o.matrix_world=M
    return o
def glove(name,M,seed,crumple,mirror=1):
    rr=random.Random(seed);vs=[];fs=[]
    def cap(p0,p1,r0,r1,flat=1.,wide=1.,n=16,m=14):
        p0,p1=Vector(p0),Vector(p1);d=(p1-p0);ln=d.length;d/=ln;s=Vector((d.y,-d.x,0));u=Vector((0,0,1));rings=[]
        for i in range(6):q=math.pi/2*(1-i/5);rings.append((p0-d*r0*math.sin(q),r0*math.cos(q)+1e-5))
        for i in range(1,m):rings.append((p0+d*ln*i/m,r0+(r1-r0)*i/m))
        for i in range(6):q=math.pi/2*i/5;rings.append((p1+d*r1*math.sin(q),r1*math.cos(q)+1e-5))
        b0=len(vs)
        for p,rd in rings:
            for k in range(n):q=2*math.pi*k/n;vs.append(p+s*rd*wide*math.cos(q)+u*rd*flat*math.sin(q))
        for i in range(len(rings)-1):
            for k in range(n):fs.append((b0+i*n+k,b0+i*n+(k+1)%n,b0+(i+1)*n+(k+1)%n,b0+(i+1)*n+k))
        fs.append(tuple(b0+k for k in range(n))[::-1]);fs.append(tuple(b0+(len(rings)-1)*n+k for k in range(n)))
    cap((0,-.135,0),(0,-.045,0),.0145,.013,1,3.0);cap((0,-.05,0),(0,.028,0),.013,.012,1,3.15)
    FG=[(-.0305,.030,.056,.0082,-.13),(-.0105,.036,.074,.0089,-.03),(.0100,.036,.070,.0088,.05),(.0295,.030,.058,.0084,.14)]
    for x,y,ln,rd,a in FG:cap((x,y-.012,0),(x+math.sin(a)*ln,y+math.cos(a)*ln,0),rd*1.12,rd*.86)
    cap((.026,-.035,0),(.062,.022,.004),.0125,.0092)
    me=bpy.data.meshes.new(name);me.from_pydata([tuple(v) for v in vs],[],fs);o=O.new(name,me);sc_.collection.objects.link(o)
    q=o.modifiers.new('r','REMESH');q.mode='VOXEL';q.voxel_size=.00135;q.use_smooth_shade=True;q=o.modifiers.new('s','SMOOTH');q.iterations=5;q.factor=.5
    bpy.context.view_layer.update();m2=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()));o.modifiers.clear();o.data=m2
    bm=bmesh.new();bm.from_mesh(m2);bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.co.y<-.128],context='VERTS');bm.to_mesh(m2);bm.free()
    sd=seed*3.7;P=[v.co.copy() for v in m2.vertices];base=[];curl=[]
    def nz(x,y,s,k=0):return noise.noise((x*s+sd,y*s-sd,k+sd))
    for p in P:
        x,y,z=p;t=z/.013
        k=.30+.55*max(0,nz(x,y,34)+.25)+max(0,(-.07-y)/.05)*.85*(1 if x<.01 else .35)
        wr=1-abs(nz(x,y*.55,95))*2.2;wr=max(0,wr)**3*.0024+max(0,1-abs(nz(x*.6,y,170,3))*2.6)**2*.0011
        zz=z*k+(wr*(1 if z>0 else .25))*(.35+max(0,t));zz+=.0052*crumple*(nz(x,y,26,7)+.45*nz(x,y,60,4))
        xx=x*(1+.10*nz(x,y,30,9))+.0018*nz(x,y,120,2);yy=y+.0035*crumple*nz(x,y,40,5)
        def bend(xx,yy,zz,kp,y0):
            s=yy-y0
            if s<=0:return (xx,yy,zz)
            a=kp*s;return (xx,y0+math.sin(a)/kp-zz*math.sin(a),(1-math.cos(a))/kp+zz*math.cos(a))
        fi=min(range(4),key=lambda i:abs(x-FG[i][0]-math.sin(FG[i][4])*(y-.03)));k0=(9,5,13,7)[fi]*(1+.4*crumple);k1=(27,33,30,24)[fi]
        thumb=x>.036 and y<.03
        A=bend(xx,yy,zz,k0,.030+.004*fi) if not thumb else (xx,yy,zz+max(0,x-.036)*.25);B_=bend(xx,yy,zz,k1,.022+.003*fi) if not thumb else (xx-max(0,x-.036)*.35,yy,zz+max(0,x-.036)*1.15)
        base.append(A);curl.append(B_)
    lo=np.percentile([a[2] for a in base],1);mz=lambda v:(v[0]*mirror,v[1],max(.0002+.0006*0,v[2]-lo))
    base=[mz(v) for v in base];curl=[mz(v) for v in curl]
    m2.vertices.foreach_set('co',np.array(base,'f').ravel());m2.polygons.foreach_set('use_smooth',[True]*len(m2.polygons));m2.materials.clear();m2.materials.append(GM)
    o.shape_key_add(name='B');sk=o.shape_key_add(name='curl');sk.data.foreach_set('co',np.array(curl,'f').ravel())

    bm=bmesh.new();bm.from_mesh(m2);be=[e for e in bm.edges if e.is_boundary];adj={}
    for e in be:
        a,c=e.verts;adj.setdefault(a.index,[]).append(c.index);adj.setdefault(c.index,[]).append(a.index)
    if adj:
        s0=next(iter(adj));loop=[s0];pr=None
        while True:
            nx=[i for i in adj[loop[-1]] if i!=pr]
            if not nx or nx[0]==s0:break
            pr=loop[-1];loop.append(nx[0])
            if len(loop)>4000:break
        pts=[Vector(base[i]) for i in loop];sm=[(pts[i-2]+pts[i-1]+pts[i]+pts[(i+1)%len(pts)]+pts[(i+2)%len(pts)])/5 for i in range(len(pts))][::2]
        for p in sm:p.z=max(p.z,.0011)
        rim=tube(name+'_卷边',sm,.0011,GM,8,True);rim.parent=o
    bm.free();o.matrix_world=M;return o,sk
GM=S.mat('蓝乳胶',(.012,.095,.44),.34,0,Subsurface_Weight=.22,Subsurface_Scale=.004,Transmission_Weight=.10,Specular_IOR_Level=.45);nodes(GM)[2].inputs['Subsurface Radius'].default_value=(.25,.6,1.);bumpy(GM,420,.18,.0004,5,(.26,.5));tint(GM,(.05,.20,.60),45,.45,.7,.7)
if TB:g2=TB['GLOVE_DROP'];g2.name='手套';k2=g2.data.shape_keys.key_blocks['curl']
else:g2,k2=glove('手套',Matrix.Identity(4),12,1.5,-1)
g2.rotation_mode='XYZ';k2.slider_min=-.5;GP=Vector((-10.78,2.70,TZ+(.012 if TB else .006)))
def gf(f):
    t=(f-F_GLOVE)/30;TT=.33
    if t<0:k_=min(1.2,-t/TT);return GP+Vector((.05*k_,.09*k_,.50*(1-(1-min(1,k_))**1.7) if k_<1 else .50)),(.9*k_,-.7*k_,2.5+1.1*k_)
    return GP+Vector((-.03*(1-math.exp(-t*9)),-.02*(1-math.exp(-t*9)),.010*abs(math.sin(t*16))*math.exp(-t*9))),(.10*math.exp(-t*8)*math.sin(t*22),0,2.5-.12*(1-math.exp(-t*8)))
bake(g2,(lambda f:(gf(f)[0]-TO,gf(f)[1])) if TB else gf,F_GLOVE-12,F_GLOVE+30)
for f,v in((1,.8),(F_GLOVE-2,.85),(F_GLOVE+1,-.10),(F_GLOVE+4,.45),(F_GLOVE+8,.16),(F_GLOVE+14,.30),(F_GLOVE+50,.24),(N,.21)):k2.value=v;k2.keyframe_insert('value',frame=f)
for o in[g2]+list(g2.children):S.key(o,'hide_render',[(1,True),(F_GLOVE-11,True),(F_GLOVE-10,False)],'CONSTANT')
kg=S.light('桌面冷光','AREA',(-11.75,3.25,5.35),1.6,(.62,.80,1.),.25,look=GP);kg.visible_camera=False;S.key(kg.data,'energy',[(1,.5),(250,.5),(F_GLOVE,2.2),(N,1.2)])

DA=[(1,0),(F_DOOR-2,0),(F_DOOR+3,2.2),(F_DOOR+16,8.5),(N,15)]
if USE['door_2c']:
    O['门_2C'].hide_render=O['框2C'].hide_render=True;q=P139.take('door_2c',(-13.17,-.2,3.65));D=q['DOOR'];D.rotation_mode='XYZ'
    def turn(o,ix,ks,path='rotation_euler'):
        b=getattr(o,path)[ix];o.rotation_mode='XYZ'
        for f,v in ks:getattr(o,path)[ix]=b+v;o.keyframe_insert(path,index=ix,frame=f)
    a,b_,c=F_LOCK
    turn(q['LOCK1_TURN'],0,[(1,0),(a-7,0),(a-5,.12),(a,math.pi/2),(a+2,1.50),(a+4,math.pi/2)]);turn(q['LOCK2_TURN'],0,[(1,0),(b_-8,0),(b_-5,-.2),(b_,-1.6),(b_+2,-1.52),(b_+4,-1.6)]);turn(q['LOCK3_SLIDE'],1,[(1,0),(c-6,0),(c-4,-.003),(c,-.018),(c+2,-.016),(c+4,-.018)],'location')
    turn(q['CHAIN'],0,[(f,.02*math.sin(f*.24)+sum(.13*math.exp(-(f-g)/30/1.4)*math.sin((f-g)/30*2*math.pi/.8) for g in(*F_LOCK,F_DOOR) if f>=g)) for f in range(1,N+1,2)])
    BT=[(0,0,-.5581),(2,-.0011,-.5389),(4,-.0030,-.5194),(6,-.0057,-.4995),(8,-.0094,-.4792),(10,-.0139,-.4587),(12,-.0193,-.4378),(15,-.0291,-.4062),(20,-.0500,-.3526)];BA=q['BAR'];BA.rotation_mode='XYZ'
    def deg(f):
        for (f0,a0),(f1,a1) in zip(DA,DA[1:]):
            if f0<=f<=f1:u=(f-f0)/(f1-f0);u=u*u*(3-2*u) if f0<F_DOOR else 1-(1-u)**1.6;return a0+(a1-a0)*u
        return DA[-1][1]
    for f in[1,*range(F_DOOR-3,N+1)]:
        d=deg(f);D.rotation_euler.z=math.radians(d);D.keyframe_insert('rotation_euler',index=2,frame=f);k=max(i for i in range(len(BT)-1) if BT[i][0]<=d);(d0,x0,y0),(d1,x1,y1)=BT[k],BT[k+1];w=(d-d0)/(d1-d0);BA.rotation_euler.x=x0+(x1-x0)*w;BA.rotation_euler.y=y0+(y1-y0)*w
        for i in(0,1):BA.keyframe_insert('rotation_euler',index=i,frame=f)
    S.linear(D);S.linear(BA)
else:
    D=O['门_2C'];D.rotation_mode='XYZ';D.rotation_euler=(0,0,0)
    BRS=S.mat('旧铜',(.55,.36,.14),.34,1.);NIK=S.mat('旧镍',(.50,.48,.44),.3,1.);BKM=S.mat('锁漆黑',(.035,.033,.03),.42,.3);X=.0225;ye=-.852
    for i,(z,mt,f) in enumerate(((1.285,BRS,F_LOCK[0]),(1.120,NIK,F_LOCK[1]),(.955,BKM,F_LOCK[2]))):
        y0=ye+.022;box(f'锁盒{i}',(X,y0,z-.040),(X+.030,y0+.105,z+.040),mt,.005,D)
        for a in(.010,.095):
            for c in(-.030,.030):q=lathe('螺丝',[(.0005,.0035),(.003,.0032),(.0042,.0015),(.0044,0)],NIK,16,(X+.0298,y0+a,z+c),D);q.rotation_euler=(0,math.pi/2,0)
        q=lathe('旋钮座',[(.0005,.007),(.015,.007),(.019,.005),(.021,0)],mt,36,(X+.029,y0+.060,z),D);q.rotation_euler=(0,math.pi/2,0)
        kn=O.new(f'旋钮{i}',None);sc_.collection.objects.link(kn);kn.parent=D;kn.location=(X+.034,y0+.060,z);kn.rotation_mode='XYZ';box('旋钮片',(.0,-.0055,-.027),(.022,.0055,.027),mt,.004,kn)
        a0=(math.pi/2,-math.pi/2,math.pi/2)[i];S.key(kn,'rotation_euler',[(1,(a0,0,0)),(f-6,(a0,0,0)),(f-4,(a0*.92,0,0)),(f,(0,0,0)),(f+2,(a0*.06,0,0)),(f+4,(0,0,0))])
        box('锁扣',(D.location.x+X,-9,0),(D.location.x+X+.03,-8.99,.01),mt,.001).hide_render=True
    gb_=lathe('把手',[(.0005,.066),(.018,.064),(.026,.052),(.025,.040),(.012,.030),(.011,.008),(.030,.006),(.031,0)],BRS,36,(X,ye+.075,.80),D);gb_.rotation_euler=(0,math.pi/2,0)
    S.key(D,'rotation_euler',[(f,(0,0,math.radians(d))) for f,d in DA])
gl=S.light('楼道灯','AREA',(-14.3,-1.05,5.5),150,(.55,1.,.66),.4,look=(-12.8,-.3,4.6));gl.visible_camera=False
S.flicker(['楼道灯'],[],N,5,.05,.35)

dm=S.mat('灰尘',(.9,.85,.75),.9)
for i in range(80):
    p=HO.lerp(Vector((WX,Y0+R.uniform(.05,.95)*W,Z0+R.uniform(.1,.95)*HT)),R.uniform(.15,.8));bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=1,radius=R.uniform(.0004,.0009));me_=bpy.data.meshes.new('d');bm.to_mesh(me_);bm.free();me_.materials.append(dm);o=O.new(f'灰{i}',me_);sc_.collection.objects.link(o);o.visible_shadow=False;q=R.uniform(0,6.28)
    for f in range(1,N+31,30):o.location=p.lerp(HO,.25*max(0,(f-250)/230)**1.3)+Vector((.05*math.sin(f*.017+q),.06*math.sin(f*.013+q*2),.05*math.sin(f*.021+q*3)-.0003*f));o.keyframe_insert('location',frame=f)

T.name_card('Bebo',start=150,end=214,title='Bebo　2C室守门的')
T.speak('Bebo','谁叫了灵车？',en='Yo, who called a hearse?',start=150,dur=60,end=212)
T.speak('Yesenia','我要回家了。',en="I'm going home.",start=306,dur=54,end=360)

S.camera_path(cam,[
 dict(f=1,pos=(-8.735,4.005,5.276),look=(-13.17,3.60,5.22),lens=38),
 dict(f=18,pos=(-8.83,3.985,5.271),look=(-13.17,3.55,5.18)),
 dict(f=29,pos=(-8.915,3.978,5.268),look=(-13.17,3.40,5.14),lens=39),
 dict(f=42,pos=(-9.01,3.90,5.235),look=(-13.17,3.20,5.10),lens=40),
 dict(f=74,pos=(-9.17,3.42,5.04),look=(-13.17,2.80,5.02),lens=39),
 dict(f=112,pos=(-9.27,2.96,4.76),look=(-13.17,2.66,4.86),lens=40),
 dict(f=142,pos=(-9.33,2.78,4.61),look=(-13.17,2.52,4.70),lens=43),
 dict(f=182,pos=(-9.42,2.76,4.575),look=(-13.17,2.46,4.61),lens=45),
 dict(f=214,pos=(-9.62,2.98,4.63),look=(-13.17,1.95,4.36),lens=48),
 dict(f=250,pos=(-9.78,3.20,4.62),look=(-13.17,1.35,4.20),lens=48),
 dict(f=296,pos=(-9.92,3.32,4.61),look=(-13.17,.88,4.10),lens=48),
 dict(f=318,pos=(-9.97,3.20,4.63),look=(-13.17,.66,4.26),lens=48),
 dict(f=345,pos=(-10.20,2.70,4.76),look=(-13.17,.45,5.05),lens=50),
 dict(f=380,pos=(-10.55,1.62,4.92),look=(-13.17,.02,5.00),lens=54),
 dict(f=415,pos=(-10.98,.45,4.97),look=(-13.17,-.42,4.90),lens=60),
 dict(f=448,pos=(-11.24,-.50,4.96),look=(-13.17,-.56,4.87),lens=65),
 dict(f=480,pos=(-11.36,-.95,4.95),look=(-13.17,-.62,4.87),lens=68)],hand=.8,seed=11)

WL=Vector((WX,2.75,5.1));PHN=PB+Vector((.05,0,.03))
soft=[m.name for m in bpy.data.materials if any(k in m.name for k in('大衣_','羽绒','2C墙'))]+[m.name for o in(TC_.values() if USE['coats_2c'] else()) if o.type=='MESH' for m in o.data.materials if m]+[m.name for o in list(CH.values())+[bc] for q in[o,*o.children_recursive] if q.type=='MESH' for m in q.data.materials if m]
look.wear(.4,only=soft);look.wear(1.0,skip=('灰尘','手机屏','热气'))
look.haze(.010,box=((-13.15,-1.63,FZ+.01),(-8.95,5.28,6.31)))
look.camera(cam,focus=[(1,Vector((-9.4,3.9,5.25))),(30,Vector((-9.6,3.7,5.2))),(66,WL),(134,WL),(150,PHN),(188,PHN),(212,Vector((-10.85,2.65,TZ))),(318,GP),(340,Vector((WX+.09,HK[0],5.2))),(378,Vector((WX+.09,HK[0],5.1))),(400,Vector((-13.13,-.56,4.86)))],depth=.28,frames=(1,N))
T.finish(cam)
