"""render script"""
import sys,os
HERE=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[os.path.dirname(HERE),os.path.join(HERE,'..','..','lib')]
import bpy,math,random
from mathutils import Vector,Matrix
import s15kit as K,text3d as T,s15_roses as RO,s15_props as P_,s15_gap as GAP_,s15_yukonx as YX,s15_hearsex as HXM
D=bpy.data;N=690;S=K.start(N);rad=math.radians;V=Vector
lerp=lambda a,b,t:a+(b-a)*t
def ez(f,a,b):return K.ease((f-a)/(b-a))
SLOW,BACK=20,672

def _rate(f):
    if f<SLOW:return ((SLOW-f)/SLOW)**2
    if f>BACK:return min(1,((f-BACK)/11)**1.6)
    return 0
_T=[0.0]
for _i in range(0,(N+3)*4):_T.append(_T[-1]+(_rate(_i/4)+_rate((_i+1)/4))/2/120)
def real(f):
    x=max(0,f*4);i=int(x);return _T[i]+(_T[min(i+1,len(_T)-1)]-_T[i])*(x-i)-_T[SLOW*4]
FR=list(range(0,SLOW+1))+list(range(SLOW+12,BACK-6,12))+list(range(BACK-3,N+2))
def fk(o,chan,frames,rows,interp=1):
    """render script"""
    if not o.animation_data:o.animation_data_create()
    ad=o.animation_data
    if not ad.action:
        ad.action=D.actions.new('A_'+o.name);ad.action_slot=ad.action.slots.new(o.id_type,o.name)
    a=ad.action;st=(a.layers[0] if a.layers else a.layers.new('L'));sp=st.strips[0] if st.strips else st.strips.new(type='KEYFRAME')
    b=sp.channelbag(ad.action_slot,ensure=True);vec=hasattr(rows[0],'__len__')
    for i in range(len(rows[0]) if vec else 1):
        c=b.fcurves.find(chan,index=i)
        if c:b.fcurves.remove(c)
        c=b.fcurves.new(chan,index=i);c.keyframe_points.add(len(frames));co=[]
        for f,r in zip(frames,rows):co+=[f,r[i] if vec else r]
        c.keyframe_points.foreach_set('co',co);c.keyframe_points.foreach_set('interpolation',[interp]*len(frames));c.update()
def empty(n,parent=None,loc=(0,0,0)):
    o=D.objects.new(n,None);S.collection.objects.link(o);o.parent=parent;o.location=loc;return o

H=K.hearse();HX=HXM.swap(H,salt=.35,wet=.7);OFF=HXM.OY;Y=K.yukon();GAPY=12.7;YK=YX.apply(Y,dirt=.7);D.objects['育空_车身'].scale[0]*=1.02
def hy(f):
    a=-34-3.0*max(0,min(1,(f-SLOW)/(BACK-SLOW)))
    if f<SLOW:a+=1.5*((SLOW-f)/SLOW)**3
    if f>BACK:t=(f-BACK)/30;a-=.15*t+.5*18*t*t
    return a
yy=lambda f:hy(min(f,BACK))+GAPY-(0 if f<=BACK else .5*17*((f-BACK)/30)**2)
yx=lambda f:-.50*(1-ez(f,420,560))
ALL=list(range(0,N+2))
fk(H,'location',ALL,[(0.0,hy(f),0.0) for f in ALL]);fk(Y,'location',ALL,[(yx(f),yy(f),0.0) for f in ALL])

fk(H,'rotation_euler',ALL,[(rad(.25*math.sin(f*.021)+(-.9*ez(f,BACK,BACK+10) if f>BACK else 0)),rad(.35*math.sin(f*.017+1)),0.0) for f in ALL])
K.wheels(H,N,lambda f:(hy(0)-hy(f))+(9*real(f) if f>BACK else 0),.385)
K.wheels(Y,N,lambda f:yy(0)-yy(f),.41)
dr=K.obj('DOOR_REAR');b0=dr.rotation_euler.z
fk(dr,'rotation_euler',ALL,[(0.0,0.0,b0-rad(13+2.5*math.sin(f*.013)+6*math.sin(real(f)*20))) for f in ALL])
for _o in list(D.collections['火花'].objects):
    if _o:_o.hide_render=True
gr=K.obj('冷藏车_右');gr.location.y=-60.0

CK=[(0,(1.46,-27.35,1.40),(.70,-34.5,1.30),58),
    (24,(1.50,-27.60,1.37),(.71,-35,1.27),58),
    (46,(1.56,-27.95,1.33),(.74,-35.6,1.20),57),
    (80,(2.12,-29.70,.92),(.82,-34.6,.80),54),
    (104,(2.36,-30.22,.70),(.88,-32.5,.56),55),
    (132,(2.52,-30.72,.66),(.86,-33.1,.58),53),
    (162,(2.70,-34.0,.90),(.95,-35.0,.92),47),
    (188,(2.42,-36.7,1.18),(.95,-35.75,1.10),44),
    (208,(2.14,-37.35,1.27),(.50,-35.55,1.17),43),
    (262,(1.98,-37.5,1.28),(.46,-35.75,1.18),44),
    (292,(2.55,-34.6,1.22),(.9,-28,1.2),46),
    (324,(2.15,-30.8,1.25),(.9,-24.5,1.25),46),
    (346,(-.3,-28.7,1.36),(-.2,-24.4,1.34),44),
    (376,(-2.62,-26.1,1.50),(-1.0,-24.1,1.40),43),
    (424,(-2.68,-25.85,1.51),(-.98,-24.05,1.40),44),
    (454,(-2.5,-30.6,1.6),(-.6,-24,1.5),46),
    (482,(-2.3,-41.5,1.66),(-.5,-30,1.6),46),
    (516,(-.7,-52.0,1.72),(-.1,-40,1.7),47),
    (548,(0,-57.3,1.74),(0,-45,1.78),48),
    (574,(.02,-57.75,1.74),(0,-45,1.82),49),
    (604,(.46,-55.95,1.86),(.84,-53.95,1.90),50),
    (634,(.44,-55.85,1.86),(.82,-53.95,1.90),51),
    (656,(.08,-58.6,1.5),(0,-45,1.55),49),
    (672,(0,-60.2,1.30),(0,-45,1.36),48),
    (691,(0,-60.8,1.05),(0,-45,1.12),46)]
yaws=[];q=None
for f,p,g,mm in CK:
    a=math.atan2(g[1]-p[1],g[0]-p[0])
    if q is None:
        while a>0:a-=2*math.pi
    else:
        a-=2*math.pi*round((a-q)/(2*math.pi))
    yaws.append((f,a));q=a
pits=[(f,math.atan2(g[2]-p[2],math.hypot(g[0]-p[0],g[1]-p[1]))) for f,p,g,mm in CK]
CP=lambda f:K.smooth([(k[0],k[1]) for k in CK],f)
CY=lambda f:K.smooth(yaws,f)
CM=lambda f:K.smooth([(k[0],k[3]) for k in CK],f)
def CT(f):
    a=CY(f);e=K.smooth(pits,f);return CP(f)+V((math.cos(a)*math.cos(e),math.sin(a)*math.cos(e),math.sin(e)))*7
def look_at(f,u,v,d):
    p=CP(f);z=(CT(f)-p).normalized();x=z.cross(V((0,0,1))).normalized();y=x.cross(z);h_=d*18/CM(f);return p+z*d+x*(u*h_)+y*(v*h_*9/16)
def depth(p,f):q=CP(f);return (V(p)-q).dot((CT(f)-q).normalized())
PH=lambda f:hy(f)+OFF-1.55
PY=lambda f:yy(f)-1.08
H1=look_at(22,-.16,.02,.80);H2=look_at(118,-.20,.08,.86)
h1=lambda f:H1+V((.004,-.010,-.012))*((f-22)/30);h2=lambda f:H2+V((.003,.006,-.010))*((f-118)/30)
def foc(f):

    tail=lambda f:depth((.80,hy(f)+3.75,1.1),f);wheel=lambda f:max(1.2,depth((.95,hy(f)+2.84,.45),f));nose=lambda f:depth((.6,hy(f)-2.2,.9),f);yk=lambda f:depth((yx(f)+.6,yy(f)-2.6,1.0),f);mo=lambda f:max(1.2,depth((.5,-53.94,1.98),f));door=lambda f:depth((.95,hy(f)+.35,.93),f);j1=lambda f:max(1.6,depth((.95,PH(f),1.25),f));j2=lambda f:max(1.6,depth((yx(f)-1.03,PY(f),1.45),f))
    S_=[(0,lambda f:depth(h1(f),f)),(34,lambda f:depth(h1(f),f)),(54,tail),(78,tail),(92,lambda f:depth(h2(f),f)),(126,lambda f:depth(h2(f),f)),(142,wheel),(152,wheel),(172,door),(192,j1),(262,j1),(296,yk),(346,yk),(364,j2),(436,j2),(470,yk),(504,nose),(540,mo),(640,mo),(664,nose),(691,nose)]
    k=max(0,max(i for i,q in enumerate(S_) if q[0]<=f));a=S_[k];b=S_[min(k+1,len(S_)-1)]
    A,B=max(.4,a[1](f)),max(.4,b[1](f));t=ez(f,a[0],b[0]) if b[0]>a[0] else 0
    return 1/lerp(1/A,1/B,t)
FS=lambda f:lerp(lerp(5.6,3.2,ez(f,34,54)),lerp(5.6,2.8,ez(f,128,165)),ez(f,78,92))+1.4*(ez(f,178,194)*(1-ez(f,262,290))+ez(f,362,380)*(1-ez(f,438,458))+ez(f,530,550)*(1-ez(f,640,660)))
cam=K.camera(N,CP,CT,mm=CM,shake=lambda f:.0035+.02*ez(f,BACK,BACK+6),shake_hz=.6,dof=foc,fstop=2.8,seed=5)
fk(cam.data,'dof.aperture_fstop',ALL,[FS(f) for f in ALL])
face=lambda f:CY(f)+math.pi*1.5

o=D.objects['雪_亨茨角点'];t=o.modifiers[0].node_group;n=t.nodes;L=t.links
def nd(k,**kw):
    x=n.new(k)
    for a,b in kw.items():setattr(x,a,b)
    return x
tau=nd('ShaderNodeValue');L.new(tau.outputs[0],n['Vector Math.001'].inputs['Scale'])
fk(t,f'nodes["{tau.name}"].outputs[0].default_value',ALL,[.055*f/30+1.6*real(f)+4*max(0,real(f)) for f in ALL])
n['Points'].inputs['Count'].default_value=90000;K.snow_near(.30)
sm=D.materials.new('慢雪');sm.use_nodes=True;_n=sm.node_tree;_p=next(x for x in _n.nodes if x.type=='BSDF_PRINCIPLED');_p.inputs['Base Color'].default_value=(.86,.90,.95,1);_p.inputs['Roughness'].default_value=.6
_tl=_n.nodes.new('ShaderNodeBsdfTranslucent');_tl.inputs[0].default_value=(.88,.92,.97,1);_mx=_n.nodes.new('ShaderNodeMixShader');_mx.inputs[0].default_value=.6;_o=next(x for x in _n.nodes if x.type=='OUTPUT_MATERIAL')
_n.links.new(_p.outputs[0],_mx.inputs[1]);_n.links.new(_tl.outputs[0],_mx.inputs[2]);_n.links.new(_mx.outputs[0],_o.inputs[0]);n['Set Material'].inputs['Material'].default_value=sm
fm=D.meshes.new('慢雪片');vs=[];fs=[];R=random.Random(77)
for k in range(22):
    c=V([R.gauss(0,.36) for _ in range(3)]);a=V([R.gauss(0,1) for _ in range(3)]).normalized();b=a.cross(V([R.gauss(0,1) for _ in range(3)])).normalized();l_=R.uniform(.25,.6);w_=R.uniform(.05,.13);i=len(vs)
    vs+=[c-a*l_,c+b*w_,c+a*l_,c-b*w_];fs.append((i,i+1,i+2,i+3))
fm.from_pydata([v*.0044 for v in vs],[],fs);fo=D.objects.new('慢雪片',fm);S.collection.objects.link(fo);fo.hide_render=True;fo.location=(0,0,-20)
oi=nd('GeometryNodeObjectInfo');oi.inputs['Object'].default_value=fo;L.new(oi.outputs['Geometry'],n['Set Material'].inputs['Geometry'])
r0=nd('FunctionNodeRandomValue',data_type='FLOAT_VECTOR');r1=nd('FunctionNodeRandomValue',data_type='FLOAT_VECTOR')
r0.inputs[0].default_value=(-3.1,)*3;r0.inputs[1].default_value=(3.1,)*3;r1.inputs[0].default_value=(-.7,)*3;r1.inputs[1].default_value=(.7,)*3
r0.inputs['Seed'].default_value=31;r1.inputs['Seed'].default_value=32
sec=nd('ShaderNodeValue');fk(t,f'nodes["{sec.name}"].outputs[0].default_value',ALL,[f/30+14*real(f) for f in ALL])
vo=lambda node:next(x for x in node.outputs if x.enabled)
sc=nd('ShaderNodeVectorMath',operation='SCALE');L.new(vo(r1),sc.inputs[0]);L.new(sec.outputs[0],sc.inputs['Scale'])
ad=nd('ShaderNodeVectorMath',operation='ADD');L.new(vo(r0),ad.inputs[0]);L.new(sc.outputs[0],ad.inputs[1])
fast=nd('ShaderNodeValue');fk(t,f'nodes["{fast.name}"].outputs[0].default_value',ALL,[1-ez(f,2,16) if f<SLOW else ez(f,BACK+1,BACK+5) for f in ALL])
mx=nd('ShaderNodeMix',data_type='VECTOR');mi=[x for x in mx.inputs if x.enabled];L.new(fast.outputs[0],mi[0]);L.new(ad.outputs[0],mi[1]);L.new(n['Align Euler to Vector'].outputs[0],mi[2])
L.new(vo(mx),n['Instance on Points'].inputs['Rotation'])

rs=n['Random Value.002'];rs.inputs['Max'].default_value=2.1
m1=nd('ShaderNodeMath',operation='MULTIPLY_ADD');L.new(fast.outputs[0],m1.inputs[0]);m1.inputs[1].default_value=9;m1.inputs[2].default_value=1
m2=nd('ShaderNodeMath',operation='MULTIPLY');L.new(vo(rs),m2.inputs[0]);L.new(m1.outputs[0],m2.inputs[1]);L.new(m2.outputs[0],n['Combine XYZ'].inputs['Z'])

def blocked(p,m):
    if abs(p.x)<1.25+m and -40.2<p.y<-29.5 and p.z<2.05+m:return True
    if abs(p.x)<1.3+m and -27<p.y<-14 and p.z<2.05+m:return True
    if p.y<-52 and abs(p.x)>.9:return True
    return min((p-CP(f)).length for f in range(0,N,6))<.42+m
def floating(objf,count,where,seed,big,spin,drift,burst):
    R=random.Random(seed);k=0;tr=0
    while k<count and tr<count*60:
        tr+=1;p=V(where(R))
        if p.z<.06 or blocked(p,big):continue
        o=objf(k,R);k+=1
        d=V((R.gauss(0,1),R.gauss(0,1)-.5,R.gauss(-.55,.6)))*drift;w=V([R.choice((-1,1))*R.uniform(.35,1)*spin for _ in range(3)])
        r=V([R.uniform(-3.1,3.1) for _ in range(3)]);b=V(burst(R,p));wb=V([R.gauss(0,9) for _ in range(3)]);mid=V(p)
        rows=[]
        for f in FR:
            u=real(f);q=mid+d*((f-350)/30)+b*u+V((0,0,-1.6*u*u if u>0 else 0))
            if q.z<.05:q.z=.05
            rows.append(q[:])
        fk(o,'location',FR,rows);fk(o,'rotation_euler',FR,[(r+w*(f/30)+wb*real(f))[:] for f in FR])
def zone(R):
    u=R.random()
    if u<.42:y=R.uniform(-31.5,-24.5);w=.75+(y+32)*.22;return R.gauss(0,w),y,R.uniform(.5,2.7)
    if u<.80:a=R.choice((-1,1));return a*R.uniform(1.25,3.6),R.uniform(-43,-29),R.uniform(.35,2.6)
    return R.gauss(0,1.9),R.uniform(-50,-38.5),R.uniform(.4,3.0)
wake=lambda R,p:(R.gauss(0,1.6),R.uniform(-13,-4),R.uniform(-.3,1.8))
def mkrose(k,R):
    o=RO.rose(k%6,'慢玫瑰',stem=(.10,.16,.24,.30,.13,.20)[k%6]);s=R.uniform(.8,1.0);o.scale=(s,)*3;return o
def near(R):

    f=R.uniform(0,672);a=CY(f)+R.uniform(-.42,.42);d=.55+3.6*R.random()**1.5;p=CP(f);return p.x+math.cos(a)*d,p.y+math.sin(a)*d,max(.2,p.z+R.uniform(-.5,.45)*d*.5)
both=lambda R:near(R) if R.random()<.55 else zone(R)
floating(mkrose,46,both,11,.12,.42,.035,wake)
pq=D.materials.new('慢花瓣');pq.use_nodes=True;_n=pq.node_tree;_a=_n.nodes.new;_p=next(x for x in _n.nodes if x.type=='BSDF_PRINCIPLED');_uv=_a('ShaderNodeTexCoord');_nz=_a('ShaderNodeTexNoise');_nz.inputs['Scale'].default_value=7;_nz.inputs['Detail'].default_value=6
_oi=_a('ShaderNodeObjectInfo');_nz.noise_dimensions='4D';_n.links.new(_oi.outputs['Random'],_nz.inputs['W']);_n.links.new(_uv.outputs['UV'],_nz.inputs['Vector']);_sp=_a('ShaderNodeSeparateXYZ');_n.links.new(_uv.outputs['UV'],_sp.inputs[0])
_ad=_a('ShaderNodeMath');_ad.operation='MULTIPLY_ADD';_n.links.new(_nz.outputs[0],_ad.inputs[0]);_ad.inputs[1].default_value=.55;_n.links.new(_sp.outputs[1],_ad.inputs[2])
_rp=_a('ShaderNodeValToRGB');_n.links.new(_ad.outputs[0],_rp.inputs[0]);_e=_rp.color_ramp.elements;_e[0].position=.05;_e[0].color=(.62,.66,.40,1);_e[1].position=.32;_e[1].color=(.88,.85,.77,1);_q=_e.new(1.12 if False else .97);_q.color=(.86,.82,.72,1);_q=_e.new(1.0);_q.color=(.52,.36,.19,1)
_wv=_a('ShaderNodeTexWave');_wv.inputs['Scale'].default_value=9;_wv.inputs['Distortion'].default_value=2.5;_n.links.new(_uv.outputs['UV'],_wv.inputs['Vector']);_bp=_a('ShaderNodeBump');_bp.inputs['Strength'].default_value=.12;_bp.inputs['Distance'].default_value=.002;_n.links.new(_wv.outputs[0],_bp.inputs['Height'])
_n.links.new(_rp.outputs[0],_p.inputs['Base Color']);_n.links.new(_bp.outputs[0],_p.inputs['Normal']);_p.inputs['Roughness'].default_value=.5
_tl=_a('ShaderNodeBsdfTranslucent');_n.links.new(_rp.outputs[0],_tl.inputs[0]);_mx=_a('ShaderNodeMixShader');_mx.inputs[0].default_value=.45;_o=next(x for x in _n.nodes if x.type=='OUTPUT_MATERIAL');_n.links.new(_p.outputs[0],_mx.inputs[1]);_n.links.new(_tl.outputs[0],_mx.inputs[2]);_n.links.new(_mx.outputs[0],_o.inputs[0])
def pmesh(i):

    R=random.Random(500+i);U,W_=13,15;vs=[];uv=[];cup=R.uniform(.25,.6);curl=R.uniform(.004,.011);tw=R.uniform(-.5,.5);ph=[R.uniform(0,6.3) for _ in range(4)];L_=R.uniform(.036,.047);wd=R.uniform(.018,.024)
    for b in range(W_):
        v=b/(W_-1);w=wd*(math.sin(math.pi*min(.93,v*.72+.10))**.75)
        for a in range(U):
            u=a/(U-1)*2-1;e=max(abs(u)**3,v**6);x=u*w*(1+.05*math.sin(v*7+ph[0]));y=(v-.5)*L_-(u*u)*v**4*.010
            z=cup*w*u*u+cup*.030*(v-.35)**2-curl*e*(1 if v>.45 else .2)+.0016*math.sin(u*5+ph[1])*v+.0012*math.sin(v*11+ph[2]+u*3);t_=tw*v
            vs.append((x*math.cos(t_)-z*math.sin(t_),y,x*math.sin(t_)+z*math.cos(t_)));uv.append((a/(U-1),v))
    fs=[(b*U+a,b*U+a+1,(b+1)*U+a+1,(b+1)*U+a) for b in range(W_-1) for a in range(U-1)];m=D.meshes.new(f'慢花瓣{i}');m.from_pydata(vs,[],fs);ul=m.uv_layers.new(name='UVMap')
    for l in m.loops:ul.data[l.index].uv=uv[l.vertex_index]
    m.polygons.foreach_set('use_smooth',[True]*len(m.polygons));m.materials.append(pq);return m
PM=[pmesh(i) for i in range(8)]
def mkpetal(k,R):
    if os.path.exists(RO.HERO):o=RO.petal(k,'慢花瓣')
    else:o=D.objects.new('慢花瓣',PM[k%8]);S.collection.objects.link(o)
    o.scale=(R.uniform(.85,1.3),)*3;return o
floating(mkpetal,560,both,12,.03,.75,.055,wake)
ice=K.mat('冰碴',(.86,.93,1),.08,**{'Transmission Weight':.75,'IOR':1.31});slush=K.mat('雪泥',(.72,.76,.82),.55)
def shard(i):
    R=random.Random(900+i);n_=5;vs=[];h=R.uniform(.5,1.1)
    for z,s in((0,.32),(h*.55,.5),(h,.13)):
        for j in range(n_):a=j*2*math.pi/n_+R.uniform(-.3,.3);vs.append((s*math.cos(a)*R.uniform(.6,1.1),s*math.sin(a)*.6,z-h/2+R.uniform(-.06,.06)))
    fs=[tuple(range(n_))[::-1],tuple(range(2*n_,3*n_))]
    for r_ in(0,1):fs+=[(r_*n_+j,r_*n_+(j+1)%n_,(r_+1)*n_+(j+1)%n_,(r_+1)*n_+j) for j in range(n_)]
    m=D.meshes.new(f'冰碴{i}');m.from_pydata(vs,[],fs);m.materials.append(ice if i%3 else slush);return m
SH=[shard(i) for i in range(9)]
def splash(R):

    side=R.choice((-1,1));w=R.choice((-37.2,-33.0,-33.0,-23.9));t=R.random()**.8
    return side*(.98+1.5*t*R.uniform(.2,1)),w+.3+2.4*t*R.uniform(.3,1.1),.1+1.25*t*(1.35-t)*R.uniform(.3,1.5)
def mkice(k,R):
    o=D.objects.new('冰碴',SH[k%9]);S.collection.objects.link(o);s=.006+.030*R.random()**2.6;o.scale=(s,)*3;return o
def bl(p,m,_b=blocked):
    if abs(p.x)<.97:return True
    return min((p-CP(f)).length for f in range(0,N,6))<.4
blocked,_old=bl,blocked
floating(mkice,520,splash,13,.02,.9,.03,lambda R,p:(math.copysign(R.uniform(.5,3),p.x),R.uniform(-2,5),R.uniform(.5,3.5)))
blocked=_old

HR_,HC_=1.1,.5
W0=lambda u:look_at(22,u,0,1)
hero=empty('第一枝');tc=(CP(22)-H1).normalized();rt=(W0(1)-W0(-1)).normalized()
if os.path.exists(RO.HERO):
    with D.libraries.load(RO.HERO) as(a,b):b.objects=['ROSE_SINGLE_FULL_HEAD','ROSE_SINGLE_FULL_STEM']
    off0=V((-.008,.44,.042))
    for o in b.objects:S.collection.objects.link(o);o.parent=hero;o.matrix_parent_inverse=Matrix();o.location=(-off0 if 'STEM' in o.name else V((0,0,0)));o.rotation_euler=(0,0,0) if 'STEM' in o.name else o.rotation_euler
else:
    o=RO.rose(0,'第一枝花',stem=.24);o.parent=hero;o.rotation_euler=(0,0,math.pi)
hq=(tc*.55+V((0,0,-.60))+rt*.42).to_track_quat('Y','Z')
fk(hero,'location',FR,[tuple(h1(f)) for f in FR]);hero.rotation_mode='QUATERNION'
from mathutils import Quaternion
fk(hero,'rotation_quaternion',FR,[tuple(Quaternion((0,0,1),rad(-8+f*.24))@hq) for f in FR])

for n_,o_,e_,c_,z_ in(('花后红',-tc*.24+rt*.17+V((0,0,-.03)),HR_,(1,.05,.02),.12),('花边冷',-tc*.20-rt*.20+V((0,0,.12)),HC_,(.72,.86,1),.05)):
    l=K.light(n_,'AREA',(0,0,0),0,c_,(z_,z_));l.rotation_euler=(-o_).to_track_quat('-Z','Y').to_euler();l.visible_glossy=True;l.visible_camera=False
    fk(l,'location',FR,[tuple(h1(f)+o_) for f in FR]);fk(l.data,'energy',ALL,[e_*(1-ez(f,46,66)) for f in ALL])

R=random.Random(62)
def around(o,c,off,sp):
    r_=V([R.uniform(-3,3) for _ in range(3)]);w_=V([R.uniform(-1,1)*sp for _ in range(3)]);dv=V([R.gauss(0,1) for _ in range(3)])*.006;out=(off.normalized() if off.length>0 else V((0,0,1)))*V((1.5,3,2)).length
    fk(o,'location',FR,[tuple(c(f)+off+dv*((f-118)/30)+out*real(f)) for f in FR]);fk(o,'rotation_euler',FR,[tuple(r_+w_*(f/30)) for f in FR])
for k in range(64):
    o=D.objects.new('冰簇',SH[k%9] if k%4 else SH[3*(k//4%3)+1]);S.collection.objects.link(o);q=(.022 if k<5 else .004+.010*R.random()**2);o.scale=(q,)*3;a=R.uniform(0,6.28);rr=.03+.17*R.random()**.8
    around(o,h2,V((R.gauss(0,.02),math.cos(a)*rr,math.sin(a)*rr*.7+.02)),.5)
for k in range(3):
    o=D.objects.new('冰簇瓣',PM[k]);S.collection.objects.link(o);around(o,h2,V(((-.03,.05,.02)[k],(.10,-.09,.02)[k],(.03,-.02,.10)[k])),.4)
for i in range(4):D.objects[f'ROSE_{i}'].hide_render=True

body=D.objects['育空_车身'];R=random.Random(4);dg=bpy.context.evaluated_depsgraph_get();be=body.evaluated_get(dg);inv=body.matrix_world.inverted();yi=Y.matrix_world.inverted();k=0
for i in range(200):
    if k>=46:break
    x=R.uniform(-.78,.78);y=R.uniform(-2.5,-.55) if R.random()<.35 else R.uniform(-1.6,-.6)
    a=Y.matrix_world@V((x,y,2.6));ok,loc,nor,_=be.ray_cast(inv@a,(inv.to_3x3()@V((0,0,-1))).normalized())
    if not ok:continue
    o=RO.rose(k%6,'糊窗花',stem=.12);o.parent=Y;p=yi@(body.matrix_world@loc);nn=(yi.to_3x3()@body.matrix_world.to_3x3()@nor).normalized();o.location=p+nn*.035
    tz=nn.cross(V((R.uniform(-1,1),R.uniform(-1,1),R.uniform(-1,1)))).normalized();M=Matrix((tz.cross(nn),(-tz*.75+nn*.35).normalized(),nn)).transposed();o.rotation_euler=M.to_euler();o.scale=(.95,)*3;k+=1

def glowmat(name,strength,halo=False):
    m=D.materials.new(name);m.use_nodes=True;nt=m.node_tree;nt.nodes.clear();a=nt.nodes.new
    out=a('ShaderNodeOutputMaterial');e=a('ShaderNodeEmission');g=a('ShaderNodeValue');g.name='gain';c=a('ShaderNodeRGB');c.name='col';mu=a('ShaderNodeMath');mu.operation='MULTIPLY';mu.inputs[1].default_value=strength
    nt.links.new(g.outputs[0],mu.inputs[0]);nt.links.new(c.outputs[0],e.inputs[0]);tr=a('ShaderNodeBsdfTransparent')
    if halo:
        uv=a('ShaderNodeTexCoord');sp=a('ShaderNodeSeparateXYZ');nt.links.new(uv.outputs['UV'],sp.inputs[0])
        def f1(o_):
            x=a('ShaderNodeMath');x.operation='PINGPONG';x.inputs[1].default_value=.5;nt.links.new(o_,x.inputs[0]);y=a('ShaderNodeMath');y.operation='MULTIPLY';y.inputs[1].default_value=2;nt.links.new(x.outputs[0],y.inputs[0]);return y.outputs[0]
        p=a('ShaderNodeMath');p.operation='POWER';p.inputs[1].default_value=3.2;nt.links.new(f1(sp.outputs[1]),p.inputs[0]);z=a('ShaderNodeMath');z.operation='MULTIPLY';nt.links.new(p.outputs[0],z.inputs[0]);nt.links.new(mu.outputs[0],z.inputs[1]);nt.links.new(z.outputs[0],e.inputs[1])
        ad=a('ShaderNodeAddShader');nt.links.new(e.outputs[0],ad.inputs[0]);nt.links.new(tr.outputs[0],ad.inputs[1]);nt.links.new(ad.outputs[0],out.inputs[0])
    else:
        nt.links.new(mu.outputs[0],e.inputs[1]);mx_=a('ShaderNodeMixShader');lt=a('ShaderNodeMath');lt.operation='GREATER_THAN';lt.inputs[1].default_value=.02
        nt.links.new(g.outputs[0],lt.inputs[0]);nt.links.new(lt.outputs[0],mx_.inputs[0]);nt.links.new(tr.outputs[0],mx_.inputs[1]);nt.links.new(e.outputs[0],mx_.inputs[2]);nt.links.new(mx_.outputs[0],out.inputs[0])
    return m
def quad(name,x0,x1,z0,z1,m,parent,y=0,swap=False):
    me=D.meshes.new(name);me.from_pydata([(x0,y,z0),(x1,y,z0),(x1,y,z1),(x0,y,z1)],[],[(0,1,2,3)]);uv=me.uv_layers.new(name='UVMap')
    for i,c in enumerate([(0,0),(1,0),(1,1),(0,1)]):uv.data[i].uv=c[::-1] if swap else c
    me.materials.append(m);o=D.objects.new(name,me);S.collection.objects.link(o);o.parent=parent;o.visible_shadow=False;o.visible_diffuse=False;return o
def bar(name,size,m,parent,loc):
    o=K.box(name,size,m,loc,0,parent);o.visible_shadow=False;return o
class Ruler:
    """render script"""
    def __init__(s,name,w):
        s.w=w;s.root=empty('尺_'+name);s.m=glowmat('光尺_'+name,3.4);s.h=glowmat('光尺晕_'+name,.035,True);s.leg=glowmat('光尺脚_'+name,1.3);s.lights=[];s.side=[];s.jaw=[];t_=.0022
        for sg in(-1,1):
            e=empty('爪',s.root,(sg*w/2,0,0));s.side.append(e);j=empty('爪身',e);s.jaw.append(j)
            bar('卡爪',(t_,.003,1),s.leg,j,(sg*t_/2,0,-.5));quad('晕',-.06,.06,-1.01,.01,s.h,j,.012,True);bar('爪头',(t_,.004,.07),s.m,e,(sg*t_/2,0,.035))
            me=D.meshes.new('箭头');me.from_pydata([(0,0,0),(-sg*.055,0,.008),(-sg*.055,0,-.008)],[],[(0,1,2)]);me.materials.append(s.m);a=D.objects.new('箭头',me);S.collection.objects.link(a);a.parent=e;a.visible_shadow=False
            l=K.light('尺光','AREA',(sg*.14,0,-.55),0,(.8,.92,1),(1.0,.08),(0,90*sg,0),j,spread=rad(150));s.lights.append((l,1))
        s.line=empty('线',s.root);bar('尺寸线',(1,.003,.003),s.m,s.line,(0,0,0));quad('晕',-.5,.5,-.05,.05,s.h,s.line,.012)
        nt=int(w/2/.05+1e-6)
        for i in range(-nt,nt+1):
            lng=.055 if i%10==0 else (.038 if i%5==0 else .022);bar('刻度',(.002,.003,lng),s.m,s.root,(i*.05,0,-lng/2))
        l=K.light('尺光线','AREA',(0,0,-.03),0,(.8,.92,1),(w,.06),(0,0,0),s.root);s.lights.append((l,.5))
    def key(s,loc,rz,drop,open_,gain,col,power=3.5,size=None):
        """render script"""
        F=ALL;s.loc=loc;s.rz=rz;fk(s.root,'location',F,[tuple(loc(f)) for f in F]);fk(s.root,'rotation_euler',F,[(0.0,0.0,rz(f)) for f in F]);s.size=size or (lambda f:1.0);fk(s.root,'scale',F,[(s.size(f),)*3 for f in F])
        op=[open_(f) for f in F]
        for sg,e,j in zip((-1,1),s.side,s.jaw):
            fk(e,'location',F,[(sg*(s.w/2+o_),0.0,0.0) for o_ in op]);fk(j,'scale',F,[(1.0,1.0,max(.001,drop(f))) for f in F])
        fk(s.line,'scale',F,[(s.w+2*o_,1.0,1.0) for o_ in op]);g=[gain(f) for f in F]
        for m in(s.m,s.h,s.leg):
            fk(m.node_tree,'nodes["gain"].outputs[0].default_value',F,g);fk(m.node_tree,'nodes["col"].outputs[0].default_value',F,[(*col(f),1.0) for f in F])
        for l,k_ in s.lights:
            fk(l.data,'energy',F,[(power(f) if callable(power) else power)*k_*x for f,x in zip(F,g)]);fk(l.data,'color',F,[tuple(col(f)) for f in F])
        on=next(f for f in F if g[f]>.01);off=next((f for f in F if f>on+50 and g[f]<.01),None)
        K.show([o for o in s.root.children_recursive if o.type=='MESH'],on,off)
ICE=(.42,.78,1.0);GRN=(.16,1.0,.36);RED=(1.0,.10,.04);mixc=lambda a,b,t:tuple(lerp(x,y,t) for x,y in zip(a,b))
def snap(t0,d=1.5):
    """render script"""
    return lambda f:d*min(1,max(0,(t0-f)/16))**1.8
pulse=lambda f,t0,a=.7,k=.14:a*math.exp(-(f-t0)*k) if f>=t0 else 0
def W(f,u,v,d):
    """render script"""
    p=CP(f);z=(CT(f)-p).normalized();x=z.cross(V((0,0,1))).normalized();y=x.cross(z);h_=d*18/CM(f);return p+z*d+x*(u*h_)+y*(v*h_*9/16)
MOUTH=-53.94;Z1,Z2,Z3=2.13,1.98,1.83
STK,THRU=546,(638,668)
def near_(p,k):
    """render script"""
    return lambda f:CP(f).lerp(V(p(f)),k(f))
def flyer(home,z,f0,up_):
    """render script"""
    k=lambda f:1.0;raw=lambda f:V(home(f)).lerp(V((0,MOUTH,z)),ez(f,f0,STK))+V((0,0,up_*math.sin(math.pi*ez(f,f0,STK))));return near_(raw,k),k,lambda f:ez(f,f0,STK)
T1,T2,T3=202,372,549
off=lambda f:1-ez(f,BACK,BACK+4)
up=lambda f,t:0 if f<t-16 else .6*ez(f,t-16,t-6)+.4*ez(f,t,t+3)+pulse(f,t)
none=lambda f:0.0

r1=Ruler('灵车',1.90);l1,k1,a1=flyer(lambda f:(0,PH(f),1.42),Z1,440,.75)
def l1b(f):
    b=ez(f,*THRU);return l1(f).lerp(CP(f)+V((0,.4,1.25)),b)
r1.key(l1b,none,lambda f:lerp(.66,.07,a1(f)),lambda f:snap(T1)(f),lambda f:up(f,T1)*off(f)*(1-ez(f,THRU[1]-6,THRU[1])),lambda f:mixc(ICE,GRN,ez(f,564,572)),power=lambda f:lerp(1.6,.10,a1(f)))

r2=Ruler('育空',2.06);l2,k2,a2=flyer(lambda f:(yx(f),PY(f),1.66),Z3,456,1.35)
r2.key(l2,none,lambda f:lerp(.84,.07,a2(f)),lambda f:snap(T2)(f),lambda f:(up(f,T2)+pulse(f,582,.6)+pulse(f,646,.6))*off(f),lambda f:mixc(ICE,RED,ez(f,582,588)),power=lambda f:lerp(1.6,.10,a2(f)))

WARM=(1.0,.70,.36);r3=Ruler('缝',2.00);k3=lambda f:1.0
r3.key(near_(lambda f:(0,MOUTH,Z2),k3),none,lambda f:.09,lambda f:-.98*min(1,max(0,(T3-f)/16))**1.6-.98*ez(f,BACK,BACK+4),lambda f:up(f,T3)*off(f),lambda f:WARM,power=.10)

sp_=K.mat('铁皮火星',(1,.5,.15),.5,0,60,(1,.42,.10));R=random.Random(91);SP=[];HIT=582
for sg in(-1,1):
    c=V((sg*.998,MOUTH-.01,Z3))
    for i in range(30):
        d=V((-sg*abs(R.gauss(.5,.5)),R.gauss(-.6,.6),R.gauss(.25,.7))).normalized();L_=.02+.15*R.random()**1.8;q=.0007+.0009*R.random()
        o=K.box('铁皮火星',(q,q,.004+.020*R.random()),sp_,(0,0,0),0);o.visible_shadow=False;o.rotation_mode='QUATERNION';o.rotation_quaternion=d.to_track_quat('Z','Y');SP.append(o)
        fk(o,'location',ALL,[tuple(c+d*(L_*(1-math.exp(-max(0,f-HIT)/4))+.0002*max(0,f-HIT))+V((0,0,-3*max(0,real(f))**2))) for f in ALL]);fk(o,'scale',ALL,[(max(.001,1-ez(f,HIT+25+40*(i/30),HIT+45+45*(i/30))),)*3 for f in ALL])
    l=K.light('扎进铁皮','POINT',tuple(c+V((-sg*.035,-.03,0))),0,(1,.40,.12),.012);fk(l.data,'energy',ALL,[(.25+2.2*math.exp(-(f-HIT)*.12)+1.2*pulse(f,646,1))*off(f) if f>=HIT else 0.0 for f in ALL])
K.show(SP,HIT,None)

class Live:
    """render script"""
    def __init__(s,fn):s.fn=fn
    def __len__(s):return 3
    def __getitem__(s,i):return tuple(s.fn(S.frame_current))[i]
def tag(txt,ru,f0,f1,dx,dz=0,left=False):
    """render script"""
    def pt(x,z):
        def g(f):
            a=ru.rz(f);v=V((math.cos(a),math.sin(a),0));sg=(1 if v.dot(W(f,1,0,5)-W(f,-1,0,5))>0 else -1)*(-1 if left else 1);return V(ru.loc(f))+v*sg*(ru.w/2+x)*ru.size(f)+V((0,0,z))*ru.size(f)
        return Live(g)
    T.note(txt,at=pt(dx,dz),to=pt(0,0),start=f0,end=f1,face=cam);T.CUES[-1].update(at=pt(dx,dz),to=pt(0,0))

tag('灵车 凯迪拉克 XT5\n1.90 米',r1,187,270,.30,.13);tag('追来的车 GMC 育空\n2.06 米',r2,377,455,.30,.13,left=True)
tag('缝\n2.00 米',r3,T3+2,626,.20,.0)
say=lambda who,zh,en,a,b:T.speak(who,zh,en=en,start=a,dur=b-a,face=cam)
say('维多利亚','Wilson，凯迪拉克 XT5 有多宽？','How wide is a Cadillac XT5?',42,140)
say('Wilson','75英寸。','Seventy-five inches.',142,185)
say('维多利亚','后面那辆呢？','And the car behind you?',272,318)
say('Wilson','育空是81英寸。',"A Yukon's eighty-one.",319,375)
say('维多利亚','那我想，你应该过得去。',"Then I should think you'll be all right.",630,687)

import s15_look as LOOK
P_.road('hunts',-23,-64,cam=cam,cars=[H,Y],budget=1.6e6)
P_.dirty_trucks()
if os.path.exists(GAP_.BLEND):GAP_.apply()
LOOK.apply('hunts',cam,cones=.2,halos=.5)
bg=S.world.node_tree;cold=lambda f:ez(f,4,26)*(1-ez(f,BACK,BACK+7))
fk(bg,'nodes["Background"].inputs[0].default_value',ALL,[(*mixc((.045,.030,.020),(.012,.014,.018),cold(f)),1.0) for f in ALL])
for l in [x for x in D.lights if x.name.startswith(('灯_灵车_近光','灯_育空_近光','灯_卸货口','灯_雨棚','灯_市场漫光','灯_路灯'))]:
    e0=l.energy
    if '育空' in l.name:g_=lambda f:lerp(.02,1.0,ez(f,100,180))*lerp(1,.35,ez(f,300,350)*(1-ez(f,440,500)))
    elif '灵车' in l.name:g_=lambda f:lerp(.45,.16,ez(f,150,200))*lerp(1,.5,ez(f,500,550))+.5*ez(f,BACK,BACK+6)
    elif '路灯' in l.name:g_=lambda f:lerp(1.6,1.0,cold(f))
    else:g_=lambda f:lerp(1.5,.22,ez(f,150,205))+.25*ez(f,480,540)
    fk(l,'energy',ALL,[e0*g_(f) for f in ALL])
def rimlight(name,off_,energy,col,size,fade):
    """render script"""
    l=K.light(name,'AREA',(0,0,0),1,col,size);l.rotation_mode='QUATERNION';loc=[];rot=[];en=[];q0=None
    for f in ALL:
        a=CY(f);d=V((math.cos(a),math.sin(a),0));x=V((math.sin(a),-math.cos(a),0));w=off_(f);z=min(6,foc(f));k=.45+.55*z/6;t=CP(f)+(CT(f)-CP(f)).normalized()*z;p=t+(d*w[1]+x*w[0]+V((0,0,w[2])))*k;q=(t-p).to_track_quat('-Z','Y')
        if q0 and q0.dot(q)<0:q.negate()
        q0=q;loc.append(tuple(p));rot.append(tuple(q));en.append(energy*k*k*fade(f))
    fk(l,'location',ALL,loc);fk(l,'rotation_quaternion',ALL,rot);fk(l.data,'energy',ALL,en);l.visible_glossy=False;return l
side=lambda f:lerp(-1,1,ez(f,170,196))-2*ez(f,338,372)
_fade=lambda f:lerp(1,.35,ez(f,268,296))+.65*ez(f,350,376)-.95*ez(f,440,466)
rimlight('钠灯逆光',lambda f:(1.7*side(f),3.2,2.1),105,LOOK.SODIUM,(.4,.4),_fade)
rimlight('冷逆光',lambda f:(-.7*side(f),3.0,1.6),22,LOOK.COLD,(.35,.35),_fade)

gl_=K.light('缝顶灯','AREA',(0,-55.4,4.7),0,(1,.74,.48),(.5,3.2),spread=rad(120));fk(gl_.data,'energy',ALL,[34*ez(f,455,515) for f in ALL])

def snowcap(name,parent,x0,x1,y0,y1,z,h,seed):
    R=random.Random(seed);from mathutils import noise as NZ
    U,W_=44,20;vs=[];fs=[];o_=V((R.uniform(0,99),R.uniform(0,99),0))
    for sgn in(1,-1):
        for a in range(U+1):
            for b in range(W_+1):
                u=a/U*2-1;v=b/W_*2-1;q=1-max(abs(u)**5,0)-abs(v)**3.5*(1-abs(u)**5);n_=NZ.noise(o_+V((u*3,v*1.4,0)))*.35+NZ.noise(o_+V((u*11,v*5,3)))*.16;e=1+.10*NZ.noise(o_+V((u*6,v*3,7)))
                vs.append(((x0+x1)/2+v*(x1-x0)/2*e,(y0+y1)/2+u*(y1-y0)/2*e,z+(h*max(0,q)**.5*(.75+n_) if sgn>0 else -.004*max(0,q)**.5)))
    k=(U+1)*(W_+1)
    for t in(0,1):
        for a in range(U):
            for b in range(W_):
                i=t*k+a*(W_+1)+b;f_=(i,i+W_+1,i+W_+2,i+1);fs.append(f_[::-1] if t==0 else f_)
    m=D.meshes.new(name);m.from_pydata(vs,[],fs);m.polygons.foreach_set('use_smooth',[True]*len(m.polygons));m.materials.append(sm);o=D.objects.new(name,m);S.collection.objects.link(o);o.parent=parent;return o
if HX:
    for sg in(-1,1):
        a,b=sorted((sg*.950,sg*.990));snowcap('把手雪',H,a,b,OFF-.535,OFF-.33,.955,.020,5+sg);a,b=sorted((sg*.95,sg*1.14));snowcap('镜上雪',H,a,b,OFF-1.40,OFF-1.31,1.275,.026,8+sg)
T.finish(cam)
