"""render script"""
import bpy,math,os,sys,random
import numpy as np
from mathutils import Vector,Matrix,Quaternion,Euler,noise
from mathutils.bvhtree import BVHTree
HERE=os.path.dirname(os.path.abspath(__file__))
sys.path[:0]=[os.path.join(HERE,'..','..','lib')]
import s03,look,text3d,cabin_fx as X,bridge_fx as B
import importlib.util as _iu
_sp=_iu.spec_from_file_location('snake',os.path.join(HERE,'..','03-05','path.py'));snake=_iu.module_from_spec(_sp);_sp.loader.exec_module(snake)
D=bpy.data;N=510;S=s03.scene(N);EXPO=-.1;GAIN=2.8
R=random.Random(304);F=list(range(0,N+2));COLL=S.collection
V=20.32/30;Y_END=snake.at(0).y;BANG=391;INH=468;CRY=492
def lerp(a,b,u):return a+(b-a)*max(0,min(1,u))
def ss(a,b,x):
    u=max(0,min(1,(x-a)/(b-a)));return u*u*(3-2*u)
def rate(f):return 1-.80*ss(BANG+3,BANG+20,f)+.80*ss(CRY-20,CRY+2,f)
T={0:-1.}
for f in F[1:]:T[f]=T[f-1]+(rate(f-1)+rate(f))/2
carY={f:Y_END+(T[N]-T[f])*V for f in F}
t0={f:(92.1173-carY[f])/V for f in F}
def bake(o,path,vals):
    setattr(o,path,vals[0]);o.keyframe_insert(path,frame=F[0])
    for c in s03.curves(o):
        if c.data_path==path:
            k=c.keyframe_points;k.add(len(F)-len(k));k.foreach_set('co',[x for t,v in zip(F,vals) for x in(t,v[c.array_index])]);k.foreach_set('interpolation',[1]*len(F));c.update()
def clear(o):o.animation_data_clear()

for o in list(D.objects):
    if o.type!='EMPTY' or not s03.curves(o) or o.name in('HEARSE_ROOT','SNOW'):continue
    k={c.array_index:[tuple(p.co) for p in c.keyframe_points] for c in s03.curves(o) if c.data_path=='location'}
    if len(k)<3:continue
    lin=lambda i,t:k[i][0][1]+(k[i][-1][1]-k[i][0][1])*(t-k[i][0][0])/(k[i][-1][0]-k[i][0][0])
    clear(o);bake(o,'location',[tuple(lin(i,t0[f]) for i in range(3)) for f in F])

H=D.objects['HEARSE_ROOT'];clear(H);

_c=s03.cargo;s03.cargo=lambda parent=None,**k:_c(parent=parent,flowers=False);C=s03.hang_cabin(spec='后厢垫光:1',file='cabin2.blend');s03.cargo=_c
with D.libraries.load(os.path.join(s03.ROOT,'sets','hearse_cabin.blend'),link=False) as(a_,b_):b_.collections=['ROSES_FULL']
fl=b_.collections[0];D.collections['CABIN'].children.link(fl);bpy.context.view_layer.update()
for o in list(fl.all_objects):
    if o.parent is None:m=o.matrix_world.copy();o.parent=H;o.matrix_parent_inverse.identity();o.matrix_basis=m
X.materials(wear=.7,dust=.6,prints=.8)
DY=.28
def dim(m,sock,col):
    """render script"""
    t=D.materials[m].node_tree;b=[x for x in t.nodes if x.type=='BSDF_PRINCIPLED'][0].inputs[sock];mx=t.nodes.new('ShaderNodeMix');mx.data_type='RGBA';mx.blend_type='MULTIPLY';mx.inputs[0].default_value=1;mx.inputs[7].default_value=(*col,1)
    if b.is_linked:t.links.new(b.links[0].from_socket,mx.inputs[6])
    else:v=b.default_value;mx.inputs[6].default_value=v if hasattr(v,'__len__') else (v,v,v,1)
    t.links.new(mx.outputs[2],b)
for o in s03.objs('CABIN'):
    if o.name.startswith('CASKET_PIN_') and o.type=='EMPTY':o.location.y+=DY
for n in('绳','圣母','老人','塑封','转','摆'):D.objects.remove(D.objects['圣卡_'+n])
s03.prop('saint_card',loc=(0,-.432,1.441),parent=H)
s03.hide('CASKET_WATERDROPS')
for n in {m.name for o in D.objects['圣卡_摆'].children_recursive if o.type=='MESH' for m in o.data.materials if m}:
    if any(x.type=='BSDF_PRINCIPLED' for x in D.materials[n].node_tree.nodes):dim(n,'Base Color',(.42,.37,.29))
O=D.objects;O['cupphone_screen']['screen_power']=0.

def tm(f):return float(np.interp(f,[1,38,94,128,172,208,246,268,313,388,510],[1,31,83,106,141,172,205,223,268,388,510]))
def shove(f,tau,w):
    d=f-BANG
    return 0 if d<0 else ss(0,5,d)*math.exp(-d/tau)*math.sin(w*d)
def kick(f,tau,w):
    d=f-BANG
    return 0 if d<0 else math.exp(-d/tau)*math.sin(w*d)
def nz(f,k,s):return noise.noise((T[f]/30*s,k*7.3+.4,3.1))
SIDE=-1
def jolt(f,tau,w):
    d=f-CRY
    return 0 if d<0 else math.exp(-d/tau)*math.sin(w*d)
sn={f:snake.at(f-N) for f in F};GO=lambda f:1-ss(CRY-26,CRY-1,f)
bake(H,'location',[(sn[f].x+GO(f)*(.10*nz(f,1,.35)-.34*ss(BANG-2,BANG+11,f)+.2*ss(BANG+30,CRY,f)),carY[f],.006*nz(f,2,2.4)+.008*kick(f,9,.7)+.004*jolt(f,5,1.3)) for f in F])
H.rotation_mode='XYZ'
bake(H,'rotation_euler',[(sn[f].pitch+math.radians(.10*nz(f,3,1.6)),sn[f].roll+math.radians(.45*GO(f)*nz(f,4,.7)+2.2*kick(f,10,.33)),sn[f].yaw+math.radians(GO(f)*.35*nz(f,5,.4)-1.3*kick(f,14,.2))) for f in F])
s03.hide(*[n for n in('帘_束起_左','帘_束起_右','帘_束起_左_绑带','帘_束起_右_绑带','iPhone_屏_来电','iPhone_字_来电_电量','iPhone_字_通话_电量','iPhone_字_通话_计时','CASKET_FALSE_BOTTOM','CASKET_MATTRESS')])

for c in('中控屏','空调面板','仪表'):
    for o in s03.objs(c):
        for m in(o.data.materials if o.data and hasattr(o.data,'materials') else []):
            if not m or m.get('dim'):continue
            m['dim']=1
            for n in m.node_tree.nodes:
                for q in n.inputs:
                    if q.name in('Strength','Emission Strength') and not q.is_linked:q.default_value*=.012
D.objects['iPhone'].rotation_euler[0]=math.radians(64)

bpy.context.view_layer.update();_g=O['cupphone_glass'];_m=H.matrix_world.inverted()@_g.matrix_world;_c0=sum((_m@Vector(v) for v in _g.bound_box),Vector())/8;O['iPhone'].location+=Vector((-.043,-.0625,.670))-_c0

def lampy(f):
    p=carY[f]+1.2;k=round(p/30.48);return k*30.48-carY[f],k
WARM=(1.,.80,.56)
def pas(k):return min(F,key=lambda f:abs(k*30.48-carY[f]-1.9))
def near(f):return (T[f]-T[NEARF(f)])
PK={k:pas(k) for k in range(3,12)};NEARF=lambda f:min(PK.values(),key=lambda p:abs(T[p]-T[f]))
for i in range(8):s03.hide(f'棺盖流光_{i}')
g=O['后厢垫光'];e0=g.data.energy
for f in F:
    g.data.energy=e0*(.0+.42*ss(BANG+4,BANG+26,f));g.data.keyframe_insert('energy',frame=f)
s03.interp(g.data)
def area(name,loc,to,size,e,col=WARM,parent=H):
    l=D.lights.new(name,'AREA');l.size=size;l.energy=1;l.color=col;o=D.objects.new(name,l);COLL.objects.link(o);o.parent=parent;o.location=loc;o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler();o.visible_camera=False
    for f in F:l.energy=max(1e-5,GAIN*e(f));l.keyframe_insert('energy',frame=f)
    s03.interp(l);return o
def pulse(f,c=-.4,w=1.5):
    yl,k=lampy(f);return math.exp(-((yl-c)/w)**2)
def hit(f,w=5.):return math.exp(-(near(f)/w)**2)
G=lambda f,c,w:math.exp(-((f-c)/w)**2)
def shine(name,kind,path,to,e,col,size,ang=50,only=None):
    """render script"""
    l=D.lights.new(name,kind);l.color=col;o=D.objects.new(name,l);COLL.objects.link(o);o.parent=H;o.visible_camera=False;o.rotation_mode='QUATERNION'
    if kind=='SPOT':l.shadow_soft_size=size;l.spot_size=math.radians(ang);l.spot_blend=.7
    else:l.size=size
    P=[Vector(path(f)) for f in F];Q=[(Vector(to(f))-p).to_track_quat('-Z','Y') for f,p in zip(F,P)]
    for i in range(1,len(Q)):
        if Q[i].dot(Q[i-1])<0:Q[i].negate()
    bake(o,'location',[tuple(x) for x in P]);bake(o,'rotation_quaternion',[tuple(x) for x in Q])
    for f in F:l.energy=max(1e-4,GAIN*float(e(f)));l.keyframe_insert('energy',frame=f)
    s03.interp(l)
    if only:o.light_linking.receiver_collection=only
    return o
rc=D.collections.new('只照盖子')
for o in O['HERO_CASKET'].children_recursive:
    if o.type=='MESH':rc.objects.link(o)
NA=(1,.60,.26);COOL=(.55,.75,1.)
A1=PK[7];A2=PK[6];A3=PK[4];print('两次扫光（秒）',A1/30,A2/30,'余光',A3/30)
def bell(f,c,a,b):return math.exp(-((f-c)/(a if f<c else b))**2)
Z=lambda f:near(f)/12 if f<A2 else .75*ss(A2-20,A3+20,f)-.75*ss(A2-20,A3+20,A2) if f<BANG-10 else lerp(-.55,.35,(T[f]-T[BANG-10])/(T[CRY]-T[BANG-10])) if f<CRY else lerp(-1.6,1.6,(f-CRY-3)/12)
zz_=lambda f:max(-1.4,min(1.4,Z(f)))
hush=lambda f:ss(BANG+3,BANG+26,f)*(1-ss(CRY-2,CRY+2,f));fly=lambda f:bell(f,CRY+7,4.5,5)
late=lambda f:.28*ss(CRY+5,CRY+11,f)
s1=lambda f:bell(f,A1,6,9);s3=lambda f:0.
hold=lambda f:ss(A2-4,A2+4,f)*(1-ss(A3-1,A3+14,f))
s2=lambda f:max(bell(f,A2,6,16),hold(f)*(.66+.22*bell(f,PK[5],10,16)+.16*bell(f,A3,9,9)))

shine('主光','SPOT',lambda f:(-.46,2.15+DY+.55*zz_(f),1.62),lambda f:(.10,1.80+DY+.25*zz_(f),1.42),lambda f:55*s2(f)+7*s1(f)+1.*s3(f)+9.*hush(f)+50*fly(f),NA,.05)
shine('主光_花面','SPOT',lambda f:(-.42,1.25+DY+.30*zz_(f),1.62),lambda f:(.10,1.85+DY,1.45),lambda f:9*s2(f)+.04*s1(f)+.2*s3(f)+1.6*hush(f)+9*fly(f),NA,.04)

ay=lambda f:1.52+DY+.42*zz_(f)
for nm,ex,ey,e0,x0 in(('芯',.16,.010,.13,1.),('身',.42,.011,.16,.7),('尾',.92,.014,.06,.2)):
    ar=shine('弧光_'+nm,'AREA',lambda f,x0=x0:((.03+.20*zz_(f))*x0,ay(f),1.70),lambda f:(0,1.4,1.),lambda f,e0=e0:1.8*e0*(1.*s1(f)+.7*s2(f)+.06*s3(f)+.27*hush(f)+.8*fly(f)+.35*late(f)),NA,.8,only=rc);ar.data.shape='ELLIPSE';ar.data.size=ex;ar.data.size_y=ey
    bake(ar,'rotation_quaternion',[(1,0,0,0) for f in F]);ar.light_linking.blocker_collection=rc
for i,(x,dy) in enumerate(((-.17,.10),(.21,-.05))):
    o=shine(f'硬点{i}','AREA',lambda f,x=x,dy=dy:(x+.12*zz_(f),ay(f)+dy,1.70),lambda f:(0,1.4,1.),lambda f:.035*(s1(f)+s2(f)+.25*hush(f)+fly(f)+.4*late(f)),(1,.78,.5),.014,only=rc);bake(o,'rotation_quaternion',[(1,0,0,0) for f in F]);o.light_linking.blocker_collection=rc

rm_=D.collections.new('只照线脚')
for o in rc.objects:
    if o.name.startswith(('LID_HEAD_FLANGE','CASKET_BEAD','HANDLE_HEAD')):rm_.objects.link(o)
o=shine('线脚','AREA',lambda f:(.05*zz_(f),.98,1.66),lambda f:(0,1.27,1.17),lambda f:.5*s1(f)+.25*s2(f)+.08*hush(f)+.3*fly(f)+.2*late(f),NA,.5,only=rm_);o.data.shape='ELLIPSE';o.data.size=.5;o.data.size_y=.03;o.light_linking.blocker_collection=rc
ed=shine('盖沿','AREA',lambda f:(.18,2.75+DY,1.70),lambda f:(0,1.5+DY,1.3),lambda f:.12*s1(f)+.18*s2(f)+.02*s3(f)+.06*hush(f)+.15*fly(f)+.07*late(f),NA,.5,only=rc);ed.data.shape='RECTANGLE';ed.data.size=.9;ed.data.size_y=.05;ed.light_linking.blocker_collection=rc
g.data.color=(1,.66,.34);g.light_linking.receiver_collection=rc;g.data.animation_data_clear()
for f in F:g.data.energy=GAIN*(.030*s1(f)+.030*s2(f)+.002*s3(f)+.014*hush(f)+.02*fly(f)+.012*late(f));g.data.keyframe_insert('energy',frame=f)
s03.interp(g.data)

cc=D.collections.new('只照帘子')
for o in D.objects:
    if o.type=='MESH' and o.name.startswith('帘_'):cc.objects.link(o)
shine('冷补','SPOT',lambda f:(.40,-.15,1.55),lambda f:(0,.6,1.35),lambda f:(1.6+11*max(s1(f+5),s2(f+5),.4*s3(f+5),.45*hush(f),fly(f)))*ss(tm(225),tm(262),f),COOL,.12,ang=60,only=cc).visible_glossy=False
shine('壳边','SPOT',lambda f:(-.30+.12*zz_(f),-.445,1.488),lambda f:(.02,-.39,1.452),lambda f:(.7+2.2*pulse(f,-.6,2.0)+2*fly(f))*ss(tm(170),tm(215),f),NA,.02,ang=60)

RED=(1,.03,.015);bk=lambda f:sn[f].brake/.7
re_=D.collections.new('只红盖沿帘边')
for c in(rc,cc):
    for o in c.objects:re_.objects.link(o)
o=area('刹车红',(0,3.42,1.60),(0,1.9,1.36),.5,lambda f:2.*bk(f),col=RED);o.light_linking.receiver_collection=re_;o.visible_glossy=False
o=shine('红沿','AREA',lambda f:(0,2.35,1.70),lambda f:(0,2.35,1.),lambda f:.05*bk(f),RED,.8,only=rc);o.data.shape='ELLIPSE';o.data.size=.9;o.data.size_y=.012;bake(o,'rotation_quaternion',[(1,0,0,0) for f in F]);o.light_linking.blocker_collection=rc
o=area('刹车红_帘',(0,1.0,1.10),(0,.6,1.45),.35,lambda f:.65*bk(f),col=RED);o.visible_glossy=False;o.light_linking.receiver_collection=re_

shine('花廓','SPOT',lambda f:(-.46,2.55,1.63),lambda f:(.10,2.12,1.45),lambda f:24*late(f),(1,.80,.58),.05)

fill=area('补光_卡',(.60,-.02,1.50),(0,-.42,1.26),.14,lambda f:(1.1+3.4*pulse(f,-.4,2.6))*(1-ss(tm(195),tm(232),f)*.93)*(.3+.7*ss(tm(56),tm(92),f)),col=NA);fill.visible_glossy=False
area('补光_卡冷',(-.35,.25,1.45),(0,-.42,1.26),.3,lambda f:.35*ss(tm(56),tm(92),f)*(1-ss(tm(195),tm(232),f)),col=COOL).visible_glossy=False
kc_=D.collections.new('只照圣卡')
for o in D.objects['圣卡_摆'].children_recursive:kc_.objects.link(o)
shine('圣卡冷边','SPOT',lambda f:(-.36,-.56,1.32),lambda f:(0,-.43,1.26),lambda f:.5*ss(tm(56),tm(92),f),COOL,.03,only=kc_).visible_glossy=False
area('补光_台面',(-.55,-.1,1.55),(0,-.35,.8),.12,lambda f:.7*pulse(f,.2,1.8)*(1-.7*ss(tm(200),tm(240),f)),col=NA).visible_glossy=False

mm=D.materials.new('桥灯影');mm.use_nodes=True;b=mm.node_tree.nodes;b.clear();e=b.new('ShaderNodeEmission');e.inputs[0].default_value=(1,.82,.6,1);e.inputs[1].default_value=10;q=b.new('ShaderNodeOutputMaterial');mm.node_tree.links.new(e.outputs[0],q.inputs[0])
ph=O['cupphone_glass'];bpy.context.view_layer.update();HV=H.matrix_world.inverted()@ph.matrix_world;pc=[HV@v.co for v in ph.data.vertices];PC=sum(pc,Vector())/len(pc)
bg=max(ph.data.polygons,key=lambda p:p.area);PN=(HV.to_3x3()@bg.normal).normalized();EYE=Vector((-.023,.242,.953))
if PN.dot(EYE-PC)<0:PN=-PN
RD=(PC-EYE).normalized();RD=RD-2*RD.dot(PN)*PN;AX=(PN.cross(RD)).normalized();AX=RD.cross(AX).normalized();print('手机',PC[:],PN[:],RD[:],AX[:])
for i,(dx,w,l) in enumerate([(0,.032,.30),(.5,.014,.42)]):
    me=D.meshes.new('桥灯影');me.from_pydata([(-l/2,-w,0),(l/2,-w*.7,0),(l/2,w*.7,0),(-l/2,w,0)],[],[(0,1,2,3)]);me.materials.append(mm);o=D.objects.new(f'桥灯影{i}',me);COLL.objects.link(o);o.parent=H;o.rotation_mode='QUATERNION';zz=-RD;xx=(Vector((1,0,0))+AX*.35);xx=(xx-zz*xx.dot(zz)).normalized();yy=zz.cross(xx);o.rotation_quaternion=Matrix((xx,yy,zz)).transposed().to_quaternion()
    for a in('visible_camera','visible_diffuse','visible_shadow','visible_transmission'):setattr(o,a,False)
    bake(o,'location',[tuple(PC+RD*.55+AX*(((lampy(f)[0]/30.48+.5+dx+.10)%1-.5)*.95)) for f in F])
    for f in F:o.hide_render=f>tm(75) or abs((lampy(f)[0]/30.48+.5+dx+.10)%1-.5)>.46;o.keyframe_insert('hide_render',frame=f)
    s03.interp(o,'CONSTANT')
area('机缘',(-.34,-.16,.92),(-.045,-.04,.70),.10,lambda f:(.5+1.2*pulse(f,-.6,2.2))*(1-ss(tm(95),tm(130),f)),col=(.75,.86,1.))

sw,tw=O['圣卡_摆'],O['圣卡_转'];FLIP=round(tm(104));sw.rotation_mode='XYZ'
def spin(f):
    a=7+5*nz(f,8,1.1)
    if f>=FLIP:d=(f-FLIP)/30;a+=(-26-7)*(1-math.exp(-3.4*d)*(math.cos(5.6*d)+.5*math.sin(5.6*d)))
    if f>=BANG:d=T[f]-T[BANG];d2=(f-BANG);a+=150*math.exp(-d2/60)*math.sin(.12*d+.055*d2)
    return a
def pend(f,ph,A):
    t=T[f]/30;x=A*math.sin(5.2*t+ph)*(1+.7*nz(f,9,.5))+2.5*nz(f,10+ph,.8)
    if FLIP-14<f:x+=13*math.exp(-max(0,f-FLIP)/22)*math.sin(.17*(f-FLIP+14))*ss(FLIP-14,FLIP,f)
    if f>=BANG:x+=30*math.exp(-(f-BANG)/75)*math.sin((T[f]-T[BANG])*.17+.05*(f-BANG))
    if f>=CRY:x=x*(1-ss(CRY,CRY+5,f))+SIDE*(66*ss(CRY,CRY+9,f)-22*ss(CRY+10,CRY+18,f))
    return x
bake(sw,'rotation_euler',[(math.radians(pend(f,1.3,1.6)*.6),math.radians(pend(f,0,2.6)),0) for f in F])
bake(tw,'rotation_euler',[(0,0,math.radians(spin(f))) for f in F])

M0=Vector((0,-.385,1.422));DR=2.35;RAY=Vector((.20,.80,-.02)).normalized();eye=lambda d:tuple(M0+RAY*d);up=lambda d,z:tuple(M0+RAY*d+Vector((0,0,z)));
TG=Vector((0,2.2,1.335));CV=Vector(eye(.86))

KT=lambda L:[(round(tm(a)),b) for a,b in L]
cam=s03.camera('CAM_03-04',N,
 pos=KT([(1,(-.020,.245,.950)),(20,(-.024,.241,.954)),(38,(-.028,.234,.961)),(53,(-.020,.190,1.020)),(68,(.004,.130,1.120)),(82,(.026,.078,1.198)),(94,(.040,.040,1.235)),(128,(.034,.030,1.262)),(172,(.030,.045,1.268)),(208,(.10,.22,1.350)),(246,up(.925,.036)),(268,up(.903,.040)),(290,up(.888,.022)),(313,eye(.875)),(388,eye(.83)),(464,eye(.80)),(492,eye(.85)),(510,eye(.87))]),
 look=KT([(1,(-.046,-.065,.703)),(20,(-.0455,-.065,.7055)),(38,(-.045,-.068,.711)),(53,(-.035,-.170,.800)),(68,(-.016,-.320,.985)),(82,(-.002,-.405,1.150)),(94,(0,-.421,1.236)),(128,(0,-.421,1.246)),(172,(0,-.421,1.252)),(208,(0,-.400,1.36)),(246,(-.012,-.385,1.424)),(313,(-.018,-.385,1.426)),(388,(-.016,-.385,1.425)),(464,(-.010,-.385,1.424)),(492,(-.004,-.387,1.410)),(510,(-.012,-.388,1.404))]),
 lens=KT([(1,62),(38,62),(68,50),(94,60),(128,62),(172,64),(208,62),(246,108),(268,117),(313,118),(388,118),(464,116),(474,113),(494,74),(510,68)]),
 focus=KT([(1,.405),(40,.392),(68,.50),(94,.455),(128,.452),(172,.467),(208,.60),(232,.86),(256,2.62),(278,2.64),(309,3.20),(313,3.22),(388,.83+DR),(464,.80+DR),(480,3.15),(498,3.18),(510,3.20)]),
 fstop=KT([(1,6.),(40,6.),(56,11.),(76,11.),(94,7.),(172,7.),(232,9.),(262,11.),(464,11.),(492,10.)]),hand=.16,seed=34,parent=H)
D.objects[cam.name].parent=None;rig=D.objects.new('机架',None);COLL.objects.link(rig);rig.parent=H;cam.parent=rig;rig.rotation_mode='XYZ'

P=Vector(eye(.83));rot=[];loc=[]
for f in F:
    r=Euler((math.radians(.7*shove(f,7,.8)),math.radians(3.0*shove(f,9,.42)),math.radians(.7*shove(f,8,.5))));c=1.2*ss(CRY,CRY+3,f)
    r=Euler((r.x+math.radians(c*.5*nz(f,31,3.2)),r.y+math.radians(c*1.1*nz(f,32,2.6)),r.z+math.radians(c*.5*nz(f,33,3.))))
    d=Vector((.020*shove(f,8,.45),0,.008*shove(f,7,.8)));loc.append(tuple(P-r.to_matrix()@P+d));rot.append(tuple(r))
bake(rig,'location',loc);bake(rig,'rotation_euler',rot)

mr=O['后视镜_转'];n=((CV-M0).normalized()+(TG-M0).normalized()).normalized();e=n.to_track_quat('Z','Y').to_euler();mr.rotation_mode='XYZ'
bake(mr,'rotation_euler',[(e.x+math.radians(.02*nz(f,20,3)+.5*kick(f,5,1.9)+1.3*jolt(f,5,1.8)),e.y+math.radians(.4*kick(f,6,1.4)),e.z+math.radians(.02*nz(f,21,3))) for f in F])
D.materials['N_镜面脏玻璃膜'].node_tree.nodes['脏'].outputs[0].default_value=1.7

def gap(f):return .010+.008*nz(f,40,.6)+.020*ss(BANG-1,BANG+7,f)*(1+.3*kick(f,16,.35))
def hem(z,sg):return min(.36,max(.07,.150+.80*(1.45-z)))+.007*math.sin(z*41+sg)+.005*math.sin(z*97+2*sg)
def pull(f):return .94*ss(tm(222),tm(258),f)+.05*nz(f,43,.5)*ss(tm(222),tm(258),f)+.22*ss(BANG-1,BANG+7,f)*(1+.35*kick(f,16,.35))
for s_,sg in(('左',1),('右',-1)):
    o=O[f'帘_留缝_{s_}']
    if not o.data.shape_keys:o.shape_key_add(name='Basis')
    k=o.shape_key_add(name='拢开');k.slider_max=1.5
    for i,v in enumerate(o.data.vertices):
        x,y,z=v.co;u=(.6-abs(x))/.51;h=hem(z,sg);k.data[i].co=(sg*(.6-u*(.6-h)),.59+(y-.59)*(1+1.3*(h-.09)/.3)+.016*u*u*math.sin(u*31+z*5+sg),z-.02*u*max(0,h-.15))
    for f in F:k.value=max(0,pull(f));k.keyframe_insert('value',frame=f)
    s03.interp(o.data.shape_keys)
for s,sg in(('左',1),('右',-1)):
    for suf in('','_环'):
        o=O[f'帘_留缝_{s}{suf}'];w=.51;sc=[1-gap(f)/w for f in F]
        bake(o,'scale',[(k,1,1) for k in sc]);bake(o,'location',[(sg*.6*(1-k)+(0 if suf else sg*0),0,0) for k in sc])
        if not suf:
            bake(o,'rotation_euler',[(math.radians(a),0,0) for a in[.5*nz(f,41+sg,.9)+2.6*kick(f,18,.24) for f in F]])
            for f,k,a in zip(F,sc,[.5*nz(f,41+sg,.9)+2.6*kick(f,18,.24) for f in F]):pass
            z=1.72;y=.59;A=[math.radians(.5*nz(f,41+sg,.9)+2.6*kick(f,18,.24)) for f in F]
            bake(o,'location',[(sg*.6*(1-k),y-(y*math.cos(a)-z*math.sin(a)),z-(y*math.sin(a)+z*math.cos(a))) for k,a in zip(sc,A)])

for nm,am in(('HERO_CASKET',1.),('ROSES_FULL_ROOT',1.5)):
    o=O.get(nm)
    if not o:print('没有',nm);continue
    b=o.location.copy()+Vector((0,DY if o.parent==H else 0,0));r=o.rotation_euler.copy();am=1. if o.parent==H else .4
    bake(o,'location',[(b.x-.022*am*ss(BANG-1,BANG+3,f)+.006*am*kick(f,6,1.),b.y,b.z+.016*am*abs(kick(f,4,.9))) for f in F])
    bake(o,'rotation_euler',[(r.x+math.radians(.3*kick(f,5,1.6)),r.y+math.radians(am*(.05*nz(f,50,2)+1.1*kick(f,6,.9))),r.z) for f in F])

pm=D.materials.new('落瓣');pm.use_nodes=True;q=pm.node_tree.nodes['Principled BSDF'];q.inputs['Base Color'].default_value=(.86,.82,.74,1);q.inputs['Roughness'].default_value=.55;q.inputs['Subsurface Weight'].default_value=.15;q.inputs['Subsurface Radius'].default_value=(.01,.008,.006)
vs=[];fs=[];nu,nv=9,9
for i in range(nu):
    for j in range(nv):
        u=i/(nu-1);v=j/(nv-1)*2-1;w=.021*math.sin(math.pi*min(1,u*.86+.10))**.7;vs.append((v*w,(u-.5)*.046,.010*v*v+.011*(u-.4)**2*4-.004*math.sin(3*v+u*4)))
for i in range(nu-1):
    for j in range(nv-1):a=i*nv+j;fs.append((a,a+1,a+nv+1,a+nv))
me=D.meshes.new('落瓣');me.from_pydata(vs,[],fs);me.materials.append(pm)
for p in me.polygons:p.use_smooth=True
S.frame_set(1);dg=bpy.context.evaluated_depsgraph_get();hw=H.matrix_world.copy();hi_=hw.inverted();lids=[o for o in rc.objects if 'LID_' in o.name and not o.hide_render]
def rest(x,y):
    """render script"""
    best=None
    for o in lids:
        mi=o.matrix_world.inverted();p=mi@(hw@Vector((x,y,1.70)));d=(mi.to_3x3()@(hw.to_3x3()@Vector((0,0,-1)))).normalized();h=o.ray_cast(p,d)
        if h[0]:
            q=hi_@(o.matrix_world@h[1]);n=(hi_.to_3x3()@(o.matrix_world.to_3x3()@h[2])).normalized()
            if best is None or q.z>best[0]:best=(q.z,n if n.z>0 else -n)
    return best or (1.34,Vector((0,0,1)))
for i,(x,y,z,dl) in enumerate([(-.045,1.60+DY,1.52,1),(.05,1.54+DY,1.49,5),(.005,1.50+DY,1.56,12)]):
    o=D.objects.new(f'落瓣{i}',me);COLL.objects.link(o);o.parent=H;o.rotation_mode='QUATERNION';L_=[];Q=[];ph=i*2.1
    gz=[(z-1.35)/.0046];pos=lambda w:(x+.030*math.sin(w*.21+ph)-.030*math.sin(ph),y-.0016*w)
    for _ in range(4):gz[0]=(z-rest(*pos(gz[0]))[0]-.006)/.0046
    rz,rn=rest(*pos(gz[0]));lie=rn.to_track_quat('Z','Y')@Euler((.10,-.06,ph+1.)).to_quaternion();print('花瓣落点',i,pos(gz[0]),rz)
    for f in F:
        d=max(0,T[f]-T[BANG+dl]) if f>BANG+dl else 0;w=min(d,gz[0]);u=ss(gz[0]*.72,gz[0],w)
        L_.append((*pos(w),z-.0046*w));q=Euler((.5*math.sin(w*.19+ph),.7*math.sin(w*.16+ph),ph+1.+w*.05)).to_quaternion();Q.append(tuple(q.slerp(lie,u)))
    for k in range(1,len(Q)):
        if sum(a*b for a,b in zip(Q[k],Q[k-1]))<0:Q[k]=tuple(-a for a in Q[k])
    bake(o,'location',L_);bake(o,'rotation_quaternion',Q);s03.tin(o,BANG+dl,N+1)

WP=X.wipers(N,clock=lambda f:T[max(0,min(N+1,int(f)))]-T[1],phase=14,wet=.6,salt=.22,slush=.35)

me=WP['drops'].data;c=np.zeros(len(me.vertices)*3);me.attributes['c'].data.foreach_get('vector',c);c=c.reshape(-1,3);k=np.zeros(len(c));me.attributes['k'].data.foreach_get('value',k);sn_=np.zeros(len(c));me.attributes['s'].data.foreach_get('value',sn_)
gf=X.glass_outer()[2];ins=np.zeros(len(c),bool)
for(px,py,L,a0,a1),cb in zip(X.BLADES,X._cosb(gf)):
    u=c[:,0]-px;v=(c[:,1]-py)/cb;rr=np.hypot(u,v);th=np.degrees(np.arctan2(v,u))%360;ins|=(rr>.09*L)&(rr<L)&(th>a1)&(th<a0)
k[ins]=1e6;k[~ins]=-1.;sn_*=.45;me.attributes['k'].data.foreach_set('value',k.astype(np.float32));me.attributes['s'].data.foreach_set('value',sn_.astype(np.float32));print('扇形里外的点',ins.sum(),(~ins).sum())
def clk(f):
    f=max(0,min(N+1,f));i=int(f);j=min(N+1,i+1);return (T[i]+(T[j]-T[i])*(f-i)-T[1])/30
B.all(cam,N,'car',clock=clk);S.view_settings.exposure=EXPO
B.haze(cam,N,'car',glare=.45);s03.hide('BFX_雪近')
for m in D.materials:
    q=m.node_tree and m.node_tree.nodes.get('BFX雾色')
    if q:q.inputs[0].default_value=(*[x*.2 for x in q.inputs[0].default_value[:3]],1)

t=D.materials['桥面雪泥'].node_tree;b=[x for x in t.nodes if x.type=='BSDF_PRINCIPLED'][0]
for k in('Base Color','Roughness','Normal','Metallic'):
    for l in list(b.inputs[k].links):t.links.remove(l)
b.inputs['Base Color'].default_value=(.0035,.0036,.004,1);b.inputs['Roughness'].default_value=.17;b.inputs['Metallic'].default_value=0;b.inputs['Specular IOR Level'].default_value=.4
for x in D.materials['FX_挡风水膜'].node_tree.nodes:
    if x.type in('BSDF_TRANSLUCENT','BSDF_DIFFUSE'):x.inputs[0].default_value=(*[c_*.25 for c_ in x.inputs[0].default_value[:3]],1)

for i,x in enumerate((-.62,.62)):
    me=D.meshes.new('挡片');me.from_pydata([(x-.17,3.44,.75),(x+.17,3.44,.75),(x+.17,3.44,1.30),(x-.17,3.44,1.30)],[],[(0,1,2,3)]);me.materials.append(D.materials['N_黑绒']);o=D.objects.new(f'尾灯挡片{i}',me);COLL.objects.link(o);o.parent=H;s03.tin(o,0,CRY+13)

import bmesh
bm=bmesh.new();bmesh.ops.create_cube(bm,size=1);bmesh.ops.scale(bm,vec=(.38,.017,.15),verts=bm.verts);bmesh.ops.translate(bm,vec=(0,0,-.075),verts=bm.verts);bmesh.ops.bevel(bm,geom=bm.edges[:],offset=.008,segments=4,profile=.5,affect='EDGES')
me=D.meshes.new('遮阳板_右');bm.to_mesh(me);bm.free();me.materials.append(D.materials['N_顶棚布'])
for q in me.polygons:q.use_smooth=True
o=D.objects.new('遮阳板_右',me);COLL.objects.link(o);o.parent=H;o.location=(-.30,-.31,1.560);o.rotation_euler=(math.radians(-48),math.radians(2),0)

def keyval(nt,node,ks):
    for f,v in ks:node.outputs[0].default_value=v;node.outputs[0].keyframe_insert('default_value',frame=f)

BK=[(1,0),(BANG+4,0),(BANG+45,.62),(INH-1,.78),(INH+5,.42),(INH+13,.10),(CRY-1,.06),(CRY+4,.20),(CRY+12,.24),(N+1,.26)]
class G_:
    def __init__(s,nt):s.t=nt
    def n(s,k,**v):
        x=s.t.nodes.new('ShaderNode'+k)
        for a,b in v.items():s.put(x.inputs[a],b)
        return x
    def put(s,i,v):
        if hasattr(v,'node'):s.t.links.new(v,i)
        else:i.default_value=v
    def m(s,op,*v):
        x=s.t.nodes.new('ShaderNodeMath');x.operation=op
        for i,a in enumerate(v):s.put(x.inputs[i],a)
        return x.outputs[0]
    def c(s,v):return s.m('MINIMUM',s.m('MAXIMUM',v,0.),1.)
def breath(g):
    v=g.t.nodes.new('ShaderNodeValue');v.label='口气'
    for f,x in BK:v.outputs[0].default_value=x;v.outputs[0].keyframe_insert('default_value',frame=f)
    return v.outputs[0]
g=G_(O['风挡_雾气和油膜'].data.materials[0].node_tree);mxs=[n for n in g.t.nodes if n.type=='MIX_SHADER' and any(l.to_node.type=='OUTPUT_MATERIAL' for l in n.outputs[0].links)][0]
src=mxs.inputs[0].links[0].from_socket if mxs.inputs[0].links else mxs.inputs[0].default_value;v=breath(g)
tc=g.t.nodes.new('ShaderNodeTexCoord');tc.object=H;xyz=g.n('SeparateXYZ',Vector=tc.outputs['Object']);nx=g.n('TexNoise',Vector=tc.outputs['Object'],Scale=7.,Detail=6.)
h=g.m('DIVIDE',g.m('SUBTRACT',xyz.outputs[2],.98),.34)
k=g.c(g.m('ADD',g.m('SUBTRACT',g.m('MULTIPLY',v,1.75),h),g.m('MULTIPLY',g.m('SUBTRACT',nx.outputs[0],.5),1.1)))
k=g.m('MULTIPLY',g.m('MULTIPLY',k,.32),g.c(g.m('MULTIPLY',v,6.)));g.put(mxs.inputs[0],g.m('MAXIMUM',g.m('MULTIPLY',src,.3),k))
g=G_(D.materials['N_镜面'].node_tree);bs=[n for n in g.t.nodes if n.type=='BSDF_PRINCIPLED'][0];ou=[n for n in g.t.nodes if n.type=='OUTPUT_MATERIAL'][0];v=breath(g)
tc=g.t.nodes.new('ShaderNodeTexCoord');xyz=g.n('SeparateXYZ',Vector=tc.outputs['Object']);nx=g.n('TexNoise',Vector=tc.outputs['Object'],Scale=34.,Detail=5.)
h=g.m('DIVIDE',g.m('ADD',xyz.outputs[1],.031),.062)
k=g.c(g.m('ADD',g.m('SUBTRACT',g.m('MULTIPLY',v,.62),h),g.m('MULTIPLY',g.m('SUBTRACT',nx.outputs[0],.5),.55)));k=g.m('MULTIPLY',k,g.c(g.m('MULTIPLY',v,6.)))
g.put(bs.inputs['Roughness'],g.m('ADD',g.m('MULTIPLY',k,.5),.012));x=g.n('MixShader');g.put(x.inputs[0],g.m('MULTIPLY',k,.6));g.put(x.inputs[1],bs.outputs[0]);g.put(x.inputs[2],g.n('BsdfDiffuse',Color=(.5,.52,.55,1)).outputs[0]);g.put(ou.inputs[0],x.outputs[0])
im=[]
if im:
    src=ou.inputs[0].links[0].from_socket;mp=g.n('Mapping',Vector=tc.outputs['Object'],Scale=(9.,9.,9.),Rotation=(0,0,.4));tx=g.t.nodes.new('ShaderNodeTexImage');tx.image=im[0];g.put(tx.inputs[0],mp.outputs[0]);du=g.n('TexNoise',Vector=tc.outputs['Object'],Scale=900.,Detail=2.);sm=g.n('TexNoise',Vector=tc.outputs['Object'],Scale=22.,Detail=5.)
    k=g.m('ADD',g.m('MULTIPLY',g.m('MULTIPLY',tx.outputs[0],g.c(g.m('MULTIPLY',g.m('SUBTRACT',sm.outputs[0],.42),5.))),.10),g.m('MULTIPLY',g.c(g.m('MULTIPLY',g.m('SUBTRACT',du.outputs[0],.66),9.)),.10))
    x=g.n('MixShader');g.put(x.inputs[0],k);g.put(x.inputs[1],src);g.put(x.inputs[2],g.n('BsdfDiffuse',Color=(.6,.6,.58,1)).outputs[0]);g.put(ou.inputs[0],x.outputs[0])

wh=O['方向盘_转'];bpy.context.view_layer.update();WI=wh.matrix_world.inverted();pt=[WI@o.matrix_world@v.co for o in wh.children_recursive if o.type=='MESH' for v in list(o.data.vertices)[::7]]
ext=[max(p[i] for p in pt)-min(p[i] for p in pt) for i in range(3)];ax=ext.index(min(ext));print('方向盘',ext,ax);bq=wh.matrix_basis.to_quaternion();wh.rotation_mode='QUATERNION';A_=Vector([1. if i==ax else 0. for i in range(3)])
Zs=1 if (wh.matrix_world.to_3x3()@A_).y>0 else -1
bake(wh,'rotation_quaternion',[tuple(bq@Quaternion(A_,math.radians(Zs*(2.5*nz(f,60,.8)+7*kick(f,12,.3)+SIDE*(38*ss(CRY-1,CRY+5,f)-12*ss(CRY+7,CRY+13,f))+7*jolt(f,7,1.7))))) for f in F])

ip=O['iPhone'];b=ip.location.copy();r=ip.rotation_euler.copy()
bake(ip,'location',[(b.x-SIDE*.014*ss(CRY+2,CRY+7,f)+.0012*kick(f,5,1.4),b.y,b.z) for f in F]);bake(ip,'rotation_euler',[(r.x,r.y+math.radians(SIDE*9*ss(CRY+2,CRY+7,f)+1.2*kick(f,5,1.4)),r.z) for f in F])
X.motes(N,clock=lambda f:T[max(0,min(N+1,int(f)))]-T[1])
S.frame_set(1);S.cycles.max_bounces=8;S.cycles.caustics_reflective=S.cycles.caustics_refractive=False
for o in D.objects:
    if o.type=='LIGHT' and o.name.startswith(('桥灯_','前车','对向','后车')):o.data.energy*=.45
S.cycles.sample_clamp_indirect=0
for o in D.objects:
    if o.type=='LIGHT' and(o.name.startswith('引桥灯') or(o.name.startswith('桥灯_') and not -330<o.location.y<560)):o.hide_render=True
text3d.finish(cam)
