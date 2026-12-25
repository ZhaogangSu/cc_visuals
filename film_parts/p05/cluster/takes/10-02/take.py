
import sys,os;R=os.path.abspath(__file__).split('/cluster/')[0];sys.path.insert(0,R+'/cluster/takes');from lib10 import *
from lib10 import _ip
sys.path.insert(0,R+'/cluster/parts');import glass,look,street,carskin,road,air
from mathutils.bvhtree import BVHTree
N=390;begin(N,1.25);L,A,B,VR=cars(lin_int=False);RND=random.Random(1002)
carskin.apply(lincoln=True,sprinters=True,van=False,snow=1.);road.apply_street()
dg=bpy.context.evaluated_depsgraph_get()
for o in [o for o in VR.children_recursive if o.type=='MESH' and len(o.modifiers)]:
    me=D.meshes.new_from_object(o.evaluated_get(dg),preserve_all_data_layers=True,depsgraph=dg);o.modifiers.clear();o.data=me
hide(cols=['铁架','架上杂物','折叠桌设备','转椅','毛毯']);hide_tree('停17');hide('井盖汽31','雨刮片','雨刮臂','SPR_A_LAMP','SPR_B_LAMP','灯_屏1','灯_屏2','灯_录音机','灯_桌灯')
sm=lambda a,b,x:(lambda t:t*t*(3-2*t))(min(1,max(0,(x-a)/(b-a))))

BK=246
VX=[(1,-4.5),(160,-4.5),(266,-7.35),(N,-7.35)]
def vy(f):
    v=5.5/30;y1=32.6+v*13
    if f<=BK:return y1+v*(BK-f)
    t=min(1,(f-BK)/26);return y1-v*26*(t-t*t/2)
def vpose(f):
    x=_ip(VX,f);dx=_ip(VX,f+4)-_ip(VX,f-4);yaw=math.atan2(dx,8*5.5/30)*(1-sm(258,272,f));go=1-sm(250,274,f)
    n=lambda k,s:noise.noise(V((f/30*s,k*9.1,3.3)))
    pit=.0045*n(1,2.6)*go;z=.055+(.010*n(2,2.2)+.004*n(3,6))*go;rol=(.010*n(4,1.5)+.003*n(5,5))*go
    pit+=.030*sm(245,258,f)*(1-sm(269,275,f))-.013*math.exp(-max(0,f-273)/9)*math.sin(max(0,f-273)*.42)
    return V((x,vy(f),z)),Euler((pit,rol,yaw))
VR.rotation_mode='XYZ';VM={}
for f in range(-1,N+3):
    p,e=vpose(f);VR.location=p;VR.rotation_euler=e;VR.keyframe_insert('location',frame=f);VR.keyframe_insert('rotation_euler',frame=f);VM[f]=Matrix.Translation(p)@e.to_matrix().to_4x4()
ease(VR,'LINEAR')
def drive(o,keys):
    o=D.objects[o] if isinstance(o,str) else o;z=o.location.z;o.animation_data_clear();o.rotation_mode='XYZ'
    for f in range(0,N+2):
        a=_ip([(k[0],k[1:]) for k in keys],f);o.location=(a[0],a[1],z);o.rotation_euler=(0,0,rad(a[2]));o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_euler',frame=f)
    ease(o,'LINEAR')
y0=8.2+5.5*231/30
drive(L,[(0,-1.5,y0+5.5/30,0),(232,-1.5,8.2,0),(246,-1.5,6.1,0),(262,-1.5,5.12,0),(294,-1.5,5.1,0),(299,-1.5,5.0,0),(391,-1.5,5.0,0)])
prop(L,'行驶_米',[(1,0),(232,y0-8.2),(262,y0-5.1)]);prop(L,'近光',[(1,1)]);prop(L,'示宽尾灯',[(1,1)])
prop(L,'刹车灯',[(1,0),(150,0),(152,1),(178,1),(180,0),(228,0),(230,1)]);prop(L,'车身俯仰',[(1,0),(228,0),(240,1.8),(254,1.6),(268,-.6),(278,0),(294,0),(299,-1.1),(311,.3),(321,0)]);prop(L,'门_前右',[(1,0)])
drive(A,[(0,24,-.05,-90),(194,24,-.05,-90),(233,4.6,-.05,-90),(247,1.1,-.05,-90),(261,-.2,-.05,-90),(391,-.2,-.05,-90)])
drive(B,[(0,3.4,76,0),(203,3.4,62,0),(257,4.0,30,0),(273,4.7,20.6,-6),(285,3.6,15.0,-24),(298,1.75,10.95,-29),(391,1.75,10.95,-29)])
for n in('出租车','前车','对向1','对向3'):hide_tree(n,False)
drive('出租车',[(0,-4.6,69,0),(120,-4.6,38,0),(232,-4.6,2,0),(391,-4.6,-60,0)])
drive('前车',[(0,-1.6,61.5,0),(80,-1.7,45,0),(140,-4.4,26,-9),(170,-4.7,15,0),(232,-4.6,-18,0),(391,-4.6,-95,0)])
drive('对向1',[(0,3.0,12,180),(200,3.0,104,180),(391,3.0,190,180)]);drive('对向3',[(0,3.1,-52,180),(120,3.1,2,180),(210,3.1,48,180),(391,3.1,140,180)])
slide_door('A',[(1,0),(2,0)]);slide_door('B',[(1,0),(2,0)])

for o,n in((A,'A'),(B,'B')):
    for s in(-1,1):
        q=light(f'SPRHEAD_{n}{s}','SPOT',(s*.72,-2.98,.95),240,(1,.93,.80),.06,spot=70);q.parent=o;q.rotation_euler=(rad(84),0,math.pi)
        e=mesh(f'SPRLENS_{n}{s}',[(s*.72+.085*math.cos(a*.785),-3.0,.95+.06*math.sin(a*.785)) for a in range(8)],[tuple(range(8))],mat('菜车灯',(1,.95,.85),.3,emit=14));e.parent=o

bpy.context.view_layer.update();S.frame_set(1);EYE=(.27,1.86)
g=glass.Windshield(VR,1002);g.base([(0,.10),(120,.30),(391,.34)])
g.breathe((.40,1.70),[6,50,94],r=.40,amount=.62,keep=.8);g.breathe((-.40,1.70),[28,73],r=.42,amount=.62,keep=.8);g.breathe((.05,1.90),[84],r=.55,amount=.5,keep=1)
g.wipe(EYE,112,34,.56,.25);g.wipe((-.40,1.80),126,26,.40,.20);g.breathe((.40,1.72),[178,204],r=.40,amount=.6,keep=.9);g.breathe((-.42,1.76),[196],r=.36,amount=.6,keep=1);g.breathe((-.05,1.80),[190],r=.44,amount=.6,keep=1);g.breathe((-.46,1.66),[236,300,352],r=.30,amount=.4,keep=.6)
g.clear((EYE[0]+.02,EYE[1]-.015),264,350,.27,1.1);g.drops(70,shake=BK+4);g.wipers(period=46,park=N,sweep=18);g.build()

def att(o,p):w=o.matrix_world.copy();o.parent=p;bpy.context.view_layer.update();o.matrix_parent_inverse=p.matrix_world.inverted();o.matrix_basis=w
S.frame_set(1);ax=V((0,.30,.21)).normalized();e1=T._empty('SW0',VR,(.42,-1.335,1.335));e1.rotation_mode='QUATERNION';e1.rotation_quaternion=ax.to_track_quat('Z','Y');e2=T._empty('SW1',e1);bpy.context.view_layer.update()
for o in list(VR.children_recursive):
    if o.type!='EMPTY' and (o.name.startswith(('盘圈','气囊盖','盘标','盘键')) or o.name in('辐','辐.001','辐.002','辐.003')):att(o,e2)
for f in range(0,N+2,2):
    e2.rotation_euler=(0,0,rad(5*noise.noise(V((f*.03,2,2)))*(1-sm(258,273,f))-48*sm(152,176,f)*(1-sm(190,218,f))+42*sm(212,234,f)*(1-sm(250,278,f))));e2.keyframe_insert('rotation_euler',frame=f)
ds=D.objects['仪表台'];MD=VR.matrix_world.inverted()@ds.matrix_world;db=BVHTree.FromPolygons([MD@q.co for q in ds.data.vertices],[list(p.vertices) for p in ds.data.polygons])
dz=lambda x,y:(lambda h:h.z if h else 1.42)(db.ray_cast(V((x,y,1.9)),V((0,0,-1)))[0])
hide(cols=['第21场_仪表台咖啡'],on=False);D.collections['第21场_仪表台咖啡'].hide_viewport=False
for o in D.collections['第21场_仪表台咖啡'].objects:o.hide_render=False
cupsrc=[D.objects[n] for n in('杯身.003','杯套.002')];print('PV dash',[(y,[round(dz(x,y),3) for x in(-.5,-.3,-.1,.1,.3,.5)]) for y in(-1.6,-1.7,-1.8,-1.9,-2.0,-2.1)])
SLOT=T._empty('CUPSTACK',VR)
for i,n in enumerate((2,1,1,2,1)):
    h=T._empty('NEST',SLOT,(.0012*(i%3-1),.001*(i%2),.017*i));h.rotation_euler=(rad(1.3*(i%2)),rad(-1.1*(i%3-1)),i*1.7)
    for o in cupsrc[:n if i==0 else 1]:
        q=o.copy();col().objects.link(q);q.parent=h;q.matrix_parent_inverse=Matrix();q.matrix_basis=o.matrix_world.copy();q.hide_render=False
def stand(o,x,y,rot,slide,fall=0,roll=0,f1=0):
    o.parent=VR;o.matrix_parent_inverse=Matrix();o.rotation_mode='QUATERNION';q1=None
    for f in range(0,N+2):
        g=sm(BK+3,BK+20,f)*slide;jt=.0012*noise.noise(V((f*.45,x*9,1)))*(1-sm(BK+12,BK+28,f));yy=y-g;zz=dz(x,yy)+.003
        if fall:tp=math.pi/2*(sm(BK+7,BK+17,f) if f<BK+17 else 1-.10*abs(math.sin((f-BK-17)*.5))*math.exp(-(f-BK-17)/5));rl=roll*sm(BK+14,BK+52,f)
        else:tp=rad(11)*sm(BK+3,BK+11,f)*(1-sm(BK+20,BK+27,f))+rad(2.5)*math.sin(max(0,f-BK-27)*.6)*math.exp(-max(0,f-BK-27)/8);rl=0
        e=V((x+jt+rl*.034,yy-.028,zz));Q=Euler((tp,0,0)).to_matrix();o.location=e+Q@V((0,.028,0))+V((0,0,.010*fall*math.sin(min(tp,math.pi/2))));q=(Q@Euler((0,0,rot+rl)).to_matrix()).to_quaternion()
        if q1 and q.dot(q1)<0:q.negate()
        q1=q;o.rotation_quaternion=q;o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_quaternion',frame=f)
    ease(o,'LINEAR')
stand(SLOT,-.20,-1.74,0,.05);stand(D.objects['热咖啡1'],-.05,-1.72,.4,.06,1,-1.9);stand(D.objects['热咖啡2'],-.36,-1.78,1.9,.075)

hg=T._empty('HANG',VR,(-.47,-1.345,2.165));prof=[(0,0),(.028,-.03),(.014,-.03),(.036,-.062),(.018,-.062),(.043,-.098),(.008,-.098),(.008,-.115)];pts=[(x,0,-.085+z) for x,z in prof]+[(-x,0,-.085+z) for x,z in reversed(prof[1:])]
n=len(pts);tv=[(x,-.0012,z) for x,_,z in pts]+[(x,.0012,z) for x,_,z in pts];tf=[tuple(range(n)),tuple(range(2*n-1,n-1,-1))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]
tr_=mesh('PINE',tv,tf,mat('香片',(.03,.16,.06),.75));tr_.parent=hg;tr_.rotation_euler=(0,0,.35);sg=mesh('STRING',[(-.0007,0,0),(.0007,0,0),(.0007,0,-.086),(-.0007,0,-.086)],[(0,1,2,3)],mat('棉线',(.6,.58,.5),.9));sg.parent=hg
th=ph_=0;w1=w2=0
for f in range(1,N+2):
    ayy=(vy(f+1)-2*vy(f)+vy(f-1))*900;axx=(_ip(VX,f+3)-2*_ip(VX,f)+_ip(VX,f-3))*100
    for _ in range(4):
        w1+=(-70*th+ayy*7-1.1*w1)/120;th+=w1/120;w2+=(-70*ph_+(axx*7+22*noise.noise(V((f*.06,8,1))))-1.*w2)/120;ph_+=w2/120
    hg.rotation_euler=(-max(-1.2,min(1.2,th)),max(-.5,min(.5,ph_)),0);hg.keyframe_insert('rotation_euler',frame=f)
ease(hg,'LINEAR')
D.objects['后视镜'].location.z+=0

hide('灯_挡风玻璃天光','灯_拍拍灯');q=D.objects['灯_仪表'];q.data.color=(1,.40,.07);q.data.energy=.10
for n,k in(('屏_蓝',.25),('仪表',1.)):
    if n in D.materials and D.materials[n].node_tree:
        for b in D.materials[n].node_tree.nodes:
            if 'Emission Strength' in b.inputs and not b.inputs['Emission Strength'].is_linked:b.inputs['Emission Strength'].default_value*=k

E=g.pt(*EYE,0);d=D.cameras.new('CAM');cm=D.objects.new('CAM',d);col().objects.link(cm);S.camera=cm;cm.parent=VR;d.sensor_width=36;d.clip_start=.01;d.clip_end=5000;d.dof.use_dof=True;d.dof.aperture_ratio=1.33;cm.rotation_mode='QUATERNION'
AIM=[(1,(-1.5,40,1.2)),(150,(-1.5,22,1.1)),(232,(-1.3,8,1.1)),(300,(-.2,7.2,1.1)),(N,(.55,8.4,1.1))];fd=(VM[N].inverted()@V(AIM[-1][1])-E).normalized()
fin=lambda k:tuple(E-fd*k)
PO=[(1,(-.10,.30,1.93)),(112,(-.02,-.06,1.90)),(190,(.03,-.27,1.885)),(250,(.06,-.42,1.88)),(338,fin(.62)),(N,fin(.46)),(N+24,fin(.42))]
LK=[(1,(-.02,-1.8,1.78)),(112,(.10,-1.8,1.80)),(150,(.21,-1.8,1.83)),(196,(.20,-1.8,1.82)),(238,(-.05,-1.8,1.665)),(274,(-.05,-1.8,1.665)),(330,tuple(E)),(N,tuple(E))]
LE=[(1,45),(112,50),(250,52),(N,60)];FO=[(1,1.95),(118,1.62),(142,22),(182,24),(202,1.42),(262,1.27),(286,1.2),(322,22),(N,21.4)]
FSN=[(1,3.4),(112,4.0),(142,2.8),(200,4.0),(286,4.0),(322,2.8),(N,3.5)];q0=None
for f in range(0,N+2):
    p=V(_ip(PO,f));r,tt=hand(f,7,.35);w=sm(282,344,f);a=(V(_ip(LK,f))-p).normalized();b=(VM[f].inverted()@V(_ip(AIM,f))-p).normalized()
    dr=(a*(1-w)+b*w).normalized();jolt=.006*math.exp(-abs(f-273)/6)*math.sin((f-273)*1.1) if f>=273 else 0;q=dr.to_track_quat('-Z','Y')@Euler((r.x+jolt-.010*sm(247,258,f)*(1-sm(268,276,f)),r.y,r.z)).to_quaternion()
    if q0 and q.dot(q0)<0:q.negate()
    q0=q;cm.location=p+tt+V((0,-.02*sm(248,262,f)*(1-sm(268,284,f)),0));cm.rotation_quaternion=q;cm.keyframe_insert('location',frame=f);cm.keyframe_insert('rotation_quaternion',frame=f)
    d.lens=_ip(LE,f);d.keyframe_insert('lens',frame=f);d.dof.focus_distance=_ip(FO,f);d.dof.keyframe_insert('focus_distance',frame=f);d.dof.aperture_fstop=_ip(FSN,f);d.dof.keyframe_insert('aperture_fstop',frame=f)
ease(cm,'LINEAR');ease(d,'LINEAR')
street.night(key='dash',lamps={'街灯'+k:v for k,v in(('.015',.7),('.014',.8),('.013',.7),('.012',1.),('.011',.8),('.010',1.),('.009',.7),('.008',.6),('.007',.6),('.006',.4),('.005',.4))},mist=0);air.snow2(cm,(1,N),box=[L,A,B,VR],wind=(.5,.3));air.exhaust(L,(1,N),mode='card')
look.wear(1.0,bevel=0,only={m.name for c in('VAN_CAB','VAN_SEATS','第21场_仪表台咖啡') for o in D.collections[c].objects for m in getattr(o.data,'materials',[]) if m})

def link(o,n,objs):
    c=D.collections.new(n)
    for q in objs:c.objects.link(q)
    o.light_linking.receiver_collection=c
NA_=(1,.47,.15);FL=[(-6.1,98,8.9,95,NA_),(-6.1,70,8.9,95,NA_),(6.1,78,8.9,90,street.SODIUM),(-6.1,42,8.9,95,NA_),(6.1,22,8.9,120,street.SODIUM),(-6.1,14,8.9,90,NA_),(6.1,-16,8.9,50,(.8,.9,1)),
    (10.5,60,5.5,110,(1,.05,.03)),(-10.5,52,5.0,40,(.05,1,.35)),(-10.8,24,5.2,100,(1,.06,.04)),(10.8,14,5.6,130,(1,.05,.03)),(-10.8,2,5.4,35,(.05,1,.4))]
c0=None
for i,(x,y,z,w,c) in enumerate(FL):
    q=light(f'FOGLIT{i}','POINT',(x,y,z),w,c,.25);q.visible_camera=False
    if c0 is None:link(q,'FOGLIT',[g.fog,*g.dropobj]);c0=q.light_linking.receiver_collection
    else:q.light_linking.receiver_collection=c0
q=light('DASHRIM','AREA',(-.25,-2.75,1.86),1.2,(.80,.90,1),.5,look=(0,-1.6,1.45),parent=VR);q.visible_camera=False
link(q,'DASHRIM',[o for c in('VAN_CAB','VAN_SEATS') for o in D.collections[c].objects if o.type in('MESH','CURVE')]+[tr_]+[o for o in col().objects if o.name.startswith(('杯身','杯套'))]+[o for o in D.collections['第21场_仪表台咖啡'].objects if o.type=='MESH'])
T.narr('Priya 已经憋了两个多小时，正说到上厕所的事。',25,155)
T.finish(cm)
