"""render script"""
import bpy,os,sys,math,random
ROOT=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../..'));sys.path.insert(0,ROOT+'/cluster/lib')
import s22 as K,text3d as T,s22_light as G
from mathutils import Vector as V,Matrix,Euler,Quaternion
FR=K.init(570);D=bpy.data.objects;SC=bpy.context.scene;up=bpy.context.view_layer.update;RN=random.Random(2206)
CUT=(1,150,290,420,FR+1)
get=D.get
def lerp(a,b,t): return a+(b-a)*t
def sat(t): return max(0.,min(1.,t))
def seg(f): return next(i for i in range(4) if f<CUT[i+1])
def key(o,path,fn,a,b,idx=-1):
    """render script"""
    for f in range(a,b+1): setattr(o,path,fn(f));o.keyframe_insert(path,frame=f)
def cutkeys(o,paths=None):
    for fc in T._fc(o):
        if paths and fc.data_path not in paths: continue
        for k in fc.keyframe_points: k.interpolation='CONSTANT' if round(k.co.x)+1 in CUT else 'LINEAR'
def only(o,s,a=None,b=None):
    """render script"""
    a=a or CUT[s];b=b or CUT[s+1]-1
    for q in K.parts(o):
        for f,h in((0,True),(a-1,True),(a,False),(b,False),(b+1,True)):
            if f>=0 and not (f==0 and a==1): q.hide_render=h;q.keyframe_insert('hide_render',frame=f)
def absent(o,s):
    """render script"""
    for q in K.parts(o):
        if q.hide_render: continue
        K.hide(q,CUT[s],CUT[s+1]-1) if False else [(setattr(q,'hide_render',h),q.keyframe_insert('hide_render',frame=f)) for f,h in((0,False),(CUT[s]-1,False),(CUT[s],True),(CUT[s+1]-1,True),(CUT[s+1],False))]

K.shoes('after')
for n in('羊绒毯',):
    if get(n): K.off(n)

KIT=K.kit('table','bucket') or {};up()
for o in list(D):
    if o.name.startswith('pr_ice') and 'bucket' not in o.name and any(c.name.startswith('KIT_') for c in o.users_collection): o.hide_render=True
TILT=68;LEAN=-.184;TOP=.75;BK=V((-2.95,-1.08,TOP));NA=math.radians(45)
SB=BK+Matrix.Rotation(NA,3,'Z')@V((0,LEAN,0))+V((0,0,.0008))
TX=ROOT+'/cluster/textures/22-06_tablet_'
TB=K.tablet(SB+Matrix.Rotation(NA,3,'Z')@V((0,.108,0)),math.degrees(NA),image=TX+'live.png',tilt=TILT,replace=('pr_ipad',));up()
for o in K.parts(TB):
    if 'case' in o.name: o.hide_render=True
SCR=D['tablet_screen'];up();MD=SCR.matrix_world.copy();SX,SY,SN=((MD.to_3x3()@V(a)).normalized() for a in((1,0,0),(0,1,0),(0,0,1)))
UV_DOT=(.50,.58);DOT=MD@V(((UV_DOT[0]-.5)*.2235,(UV_DOT[1]-.5)*.167625,.001))

IPT=SCR.data.materials[0].node_tree;IPN=IPT.nodes;LK=IPT.links;IMG=IPN['SCREEN'];OUTS=[l.to_socket for l in IMG.outputs['Color'].links]
def nn(t,**k):
    x=IPN.new(t)
    for a,b in k.items(): setattr(x,a,b)
    return x
def mth(op,a,b,clamp=False):
    x=nn('ShaderNodeMath',operation=op,use_clamp=clamp)
    for i_,q in enumerate((a,b)):
        if hasattr(q,'is_output'): LK.new(q,x.inputs[i_])
        else: x.inputs[i_].default_value=q
    return x.outputs[0]
def val(n): x=nn('ShaderNodeValue');x.name=x.label=n;return x.outputs[0]
AL,PU,RA=val('alive'),val('pulse'),val('ring')
dead=nn('ShaderNodeTexImage');dead.image=bpy.data.images.load(TX+'dead.png',check_existing=True);dead.extension=IMG.extension;UVO=IMG.inputs['Vector'].links[0].from_socket;LK.new(UVO,dead.inputs['Vector'])
mx=nn('ShaderNodeMix',data_type='RGBA');LK.new(AL,mx.inputs[0]);LK.new(dead.outputs['Color'],mx.inputs[6]);LK.new(IMG.outputs['Color'],mx.inputs[7])
sep=nn('ShaderNodeSeparateXYZ');LK.new(UVO,sep.inputs[0]);dx=mth('MULTIPLY',mth('SUBTRACT',sep.outputs[0],UV_DOT[0]),4/3);dy=mth('SUBTRACT',sep.outputs[1],UV_DOT[1]);r_=mth('SQRT',mth('ADD',mth('MULTIPLY',dx,dx),mth('MULTIPLY',dy,dy)),0)
ring=mth('SUBTRACT',1,mth('DIVIDE',mth('ABSOLUTE',mth('SUBTRACT',r_,RA),0),.013),True)
halo=mth('MULTIPLY',mth('SUBTRACT',1,mth('DIVIDE',r_,.17),True),.35);core=mth('MULTIPLY',mth('LESS_THAN',r_,.029),1.6)
amt=mth('MULTIPLY',mth('ADD',mth('ADD',mth('MULTIPLY',ring,2.2),halo),core),PU)
blu=nn('ShaderNodeVectorMath',operation='SCALE');blu.inputs[0].default_value=(.03,.20,1);LK.new(amt,blu.inputs['Scale'])
adv=nn('ShaderNodeVectorMath',operation='ADD');LK.new(mx.outputs[2],adv.inputs[0]);LK.new(blu.outputs[0],adv.inputs[1])
for q in OUTS: LK.new(adv.outputs[0],q)
STOP=66
def pulse(f):
    if f>=STOP+3: return 0.
    t=(f-4)%21/21 if f>=4 else (f+17)/21;v=(1-math.exp(-t*14))*math.exp(-t*2.6)*1.35
    if f>=STOP: v*=1-(f-STOP)/3
    return max(0,v)
def alive(f): return 1. if f<STOP else (.25,.85,.1,.5,.05)[f-STOP] if f<STOP+5 else 0.
def power(f): return (.30 if f<STOP+5 else .24)*lerp(1,.42,K.smooth((f-118)/9))
def ringr(f): t=(f-4)%21/21 if f>=4 else (f+17)/21;return .045+.12*t**.7
for s_,fn in((AL,alive),(PU,pulse),(RA,ringr)): key(s_,'default_value',fn,1,149)
for f in range(1,150): SCR['screen_power']=power(f);SCR.keyframe_insert('["screen_power"]',frame=f)

bl=bpy.data.lights.new('蓝点','AREA');bl.shape='DISK';bl.size=.030;bl.color=(.05,.30,1);blo=D.new('蓝点',bl);SC.collection.objects.link(blo);blo.location=DOT+SN*.004;blo.rotation_euler=SN.to_track_quat('-Z','Y').to_euler();blo.visible_camera=False
key(bl,'energy',lambda f:(.09*alive(f)*(.45+1.1*pulse(f)) if f<150 else 0),1,150);cutkeys(bl)

def take_out(n,loc,rz,tilt=(0,0)):
    """render script"""
    o=get(n)
    if not o: print('没有',n);return None
    o.parent=None;o.matrix_parent_inverse=Matrix();o.rotation_mode='XYZ';o.scale=(1,1,1);o.location=loc;o.rotation_euler=(math.radians(tilt[0]),math.radians(tilt[1]),math.radians(rz));return o
fl=lambda a,b:V((SB.x+math.cos(NA-math.pi/2)*a+math.cos(NA)*b,SB.y+math.sin(NA-math.pi/2)*a+math.sin(NA)*b,TOP+.0005))
CUP=take_out('pr_coffee.004',fl(.125,-.045),200)
take_out('pr_coffee.006',fl(.02,.27),70);take_out('pr_napkin',fl(.30,-.16),35);take_out('pr_flute',fl(-.10,-.33),0)

if os.path.exists(ROOT+'/cluster/props/stool22.blend'): K.prop('stool22',(-1.75,.05,.022),0,replace=('STOOL',))
SE=get('STOOL_SEAT') or next(o for o in D if 'seat' in o.name.lower() and o.type=='EMPTY')
sx,sy=SE.rotation_euler[0],SE.rotation_euler[1];sz=SE.location.z
TAU=44.;W0=7.4
def turn(f):
    t=max(0,f-150);a=W0*TAU*(1-math.exp(-t/TAU));g=sat((t-62)/50);return -(a+g*1.7*math.sin(a*.32))
key(SE,'rotation_euler',lambda f:(sx,sy,math.radians(turn(f))),149,290)
key(SE,'location',lambda f:(SE.location.x,SE.location.y,sz+.012*abs(turn(f))/360),149,290)

DM=K.mat('浮灰',(.85,.84,.80),.9);dme=bpy.data.meshes.new('浮灰');import bmesh;bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=1,radius=1);bm.to_mesh(dme);bm.free();dme.materials.append(DM)
def motes(s,c,ext,n,r0=.00022,r1=.00060):
    for i in range(n):
        o=D.new('浮灰',dme);SC.collection.objects.link(o);r=RN.uniform(r0,r1);o.scale=(r,r*RN.uniform(.5,1),r*RN.uniform(.3,1));p=V(c)+V([RN.uniform(-e,e) for e in ext]);v=V((RN.gauss(0,.0006),RN.gauss(0,.0006),RN.uniform(-.0007,.0002)));k=RN.random()*99
        for f in range(CUT[s],CUT[s+1]+7,8): t=f-CUT[s];o.location=p+v*t+V((K.noise(k,t*.012),K.noise(k+1,t*.012),K.noise(k+2,t*.012)))*.022;o.keyframe_insert('location',frame=f)
        only(o,s)
motes(1,(-1.55,.02,.60),(.42,.30,.26),110)

if os.path.exists(ROOT+'/cluster/props/tissues.blend'):
    WH={n:(get(n).matrix_world.translation.copy(),get(n).matrix_world.to_euler().z) for n in('TISSUE_1','TISSUE_2','TISSUE_3','TISSUE_BOX') if get(n)}
    K.prop('tissues',replace=tuple(WH));up()
    for n,(p,a) in WH.items():
        o=get(n)
        if o: o.parent=None;o.matrix_parent_inverse=Matrix();o.scale=(1,1,1);o.rotation_mode='XYZ';o.rotation_euler=(0,0,a);o.location=p

if get('写字椅'): absent(get('写字椅'),2)

DR=get('卧室门');DR.rotation_mode='XYZ';OPEN=-16;DR.rotation_euler.z+=math.radians(OPEN)
T3=get('TISSUE_3');T3P=V((4.440,2.640,T3.location.z));T3.location=T3P
if get('门后挡光'): K.off('门后挡光')
def box(n,a,b,m):
    me=bpy.data.meshes.new(n);P=[(x,y,z) for x in(a[0],b[0]) for y in(a[1],b[1]) for z in(a[2],b[2])];me.from_pydata(P,[],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]);me.materials.append(m);o=D.new(n,me);SC.collection.objects.link(o);return o
MB=bpy.data.materials.get('rm_白大理石') or K.mat('浴室地',(.7,.7,.7),.25);WT=K.mat('浴室墙',(.62,.66,.68),.35)
only(box('浴室地',(4.62,1.72,-.03),(6.2,3.45,-.001),MB),3);only(box('浴室墙',(5.9,1.70,0),(5.95,3.45,2.5),WT),3);only(box('浴室墙北',(4.74,3.40,0),(5.95,3.45,2.5),WT),3);only(box('浴室墙南',(4.74,1.66,0),(5.95,1.70,2.5),WT),3);only(box('浴室顶',(4.74,1.66,2.5),(5.95,3.45,2.55),WT),3)

cam=K.camera(75,2.8)
SEG=[
 [(1,DOT+V((.940,.075,.125)),DOT+V((0,-.030,-.026)),75,DOT),(60,DOT+V((.860,.015,.112)),DOT+V((0,-.028,-.024)),75,DOT),(104,DOT+V((.740,-.060,.095)),DOT+V((0,-.022,-.020)),75,DOT),(149,DOT+V((.630,-.115,.080)),DOT+V((0,-.016,-.018)),75,DOT)],
 [(150,(-1.085,-.215,.735),(-1.71,.045,.590),85,(-1.60,-.02,.605)),(196,(-1.050,-.095,.680),(-1.73,.050,.565),85,(-1.585,.01,.585)),(238,(-1.030,.060,.560),(-1.75,.050,.470),85,(-1.735,.05,.455)),(262,(-1.020,.130,.500),(-1.74,.050,.380),80,(-1.735,.05,.440)),(289,(-1.010,.190,.470),(-1.66,.055,.120),75,(-1.52,.06,.025))],
 [(290,(1.980,2.730,.985),(1.515,3.150,.870),80,(1.52,3.12,.89)),(332,(1.800,2.640,.950),(1.340,3.125,.812),80,(1.405,3.115,.815)),(362,(1.690,2.610,.935),(1.282,3.130,.800),80,(1.39,3.115,.815)),(384,(1.690,2.590,.938),(1.292,3.110,.803),80,(1.39,3.115,.815)),(419,(1.840,2.520,.965),(1.560,2.985,.850),78,(1.52,3.10,.85))],
 [(420,(3.800,1.600,.150),(4.560,2.120,.115),75,(4.50,2.30,.05)),(446,(3.855,1.715,.135),(4.535,2.520,.090),75,(4.45,2.62,.03)),(462,(3.875,1.750,.128),(4.470,2.615,.040),75,T3P+V((0,0,.02))),(520,(3.990,1.900,.112),(4.455,2.638,.026),80,T3P+V((0,0,.02))),(570,(4.070,2.020,.104),(4.448,2.642,.022),82,T3P+V((0,0,.02)))]]
HAND=(.35,.35,.30,.30)
for s,ks in enumerate(SEG):
    F=[k[0] for k in ks];P=[V(k[1]) for k in ks];A=[V(k[2]) for k in ks];L=[V((k[3],0,0)) for k in ks];Z=[V(k[4]) for k in ks];h=HAND[s];q0=None
    for f in range(CUT[s],CUT[s+1]+(1 if s==3 else 0)):
        t=f/30;p=K._spl(P,F,f)+V((K.noise(3+s*9,t*.5),K.noise(4+s*9,t*.55),K.noise(5+s*9,t*.6)))*.006*h;a=K._spl(A,F,f)
        q=(a-p).to_track_quat('-Z','Y')@Euler((.0022*h*K.noise(6+s*9,t*.8),.0022*h*K.noise(7+s*9,t*.7),.004*h*K.noise(8+s*9,t*.45))).to_quaternion()
        if q0 and q0.dot(q)<0: q=-q
        q0=q.copy();l=K._spl(L,F,f).x;z=max(.05,-(Matrix.LocRotScale(p,q,None).inverted()@K._spl(Z,F,f)).z)
        cam.location=p;cam.rotation_quaternion=q;cam.data.lens=l;cam.data.dof.focus_distance=z;cam.data.dof.aperture_fstop=max(1.8,min(16,(.16,.13,.18,.17)[s]*l*l/(2*.025*z*1000)))
        for ob,pa in((cam,'location'),(cam,'rotation_quaternion'),(cam.data,'lens'),(cam.data.dof,'focus_distance'),(cam.data.dof,'aperture_fstop')): ob.keyframe_insert(pa,frame=f)
cutkeys(cam);cutkeys(cam.data);cam.data.dof.aperture_ratio=1.33

G.day(cam,take='22-06',lamp='灯_台灯.004')
G.level(1,key=.35);G.level(150,key=1);G.aim(150,at=(-1.75,.05,.58));G.aim(290,at=(1.4,3.12,.85),win='N');G.level(290,key=0);G.level(420,key=0,warm=.1)
def lamp(n,loc,to,size,color,en,spread=180):
    """render script"""
    o=K.area(loc,to,0,size,color,n);o.data.spread=math.radians(spread);key(o.data,'energy',en,1,FR);cutkeys(o.data);return o
in_=lambda s,v:(lambda f:v if seg(min(f,FR))==s else 0)
SNOW=(.74,.87,1)
lamp('③台灯',(.95,3.14,1.16),(1.30,3.12,.79),.13,(1,.60,.27),in_(2,.62))
lamp('④门缝',(5.40,3.09,.80),tuple(T3P),.26,(.72,.87,1),in_(3,9.),38)
lamp('④心软',(3.35,2.50,.85),(4.44,2.64,.02),.30,(1,.66,.36),lambda f:.34*K.smooth((f-500)/60) if f>=420 else 0)

K.sub('小雨','电话断了！',at=20);K.sub('小雨','你知道我们那一个多小时是怎么过的吗？',at=72)
K.sub('玛姬','我一直坐在琴凳上转。',at=185)
K.sub('小雨','维多利亚哭了三次。',at=300);K.sub('维多利亚','两次。',at=358)
K.sub('小雨','三次。',at=440);K.sub('小雨','你在洗手间里那次也算。',at=482)
SC.frame_set(1)
T.finish(cam)
