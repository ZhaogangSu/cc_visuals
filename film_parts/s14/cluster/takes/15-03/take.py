"""render script"""
import sys,os,math,random
HERE=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[os.path.dirname(HERE),os.path.join(HERE,'..','..','lib')]
import numpy as np
import bpy,bmesh,s15kit as K,text3d as T,s15_cabinx as CX,s15_roses as RO,s15_yukonx as YX,s15_hearsex as HX
from mathutils import Vector as V,Matrix,Euler,Quaternion,noise
from mathutils.bvhtree import BVHTree

HERO=os.path.join(HERE,'..','..','hero');HERO=HERO if os.path.exists(HERO) else '/home/user/vrcg/cluster/hero'
N=540;HIT=395;PLUG=(470,493,516);S=K.start(N);D=bpy.data;rad=math.radians;sm=K.smooth;pi=math.pi
def nz(a,b=0.):return noise.noise(V((a,b*7.31+.37,b*3.1)))
def ez(f,a,b):return K.ease((f-a)/(b-a))
def empty(n,par=None,loc=(0,0,0)):
    o=D.objects.new(n,None);S.collection.objects.link(o);o.parent=par;o.location=loc;return o
def keyall(o,f,props=('location','rotation_euler')):
    for p in props:o.keyframe_insert(p,frame=f)
for o in list(D.collections['火花'].objects):
    if o:o.hide_render=o.hide_viewport=True

SPD=[(0,15.5),(66,15.5),(110,13.5),(200,14.5),(380,13.6),(394,13.2),(402,15.8),(440,14.0),(541,12.5)]
YS=[222.];
for f in range(1,N+3):YS.append(YS[-1]-sm(SPD,f)/30)
RIG=empty('RIG');H=K.hearse();HR=HX.swap(H,tail=1.,frost=.35,hide=lambda o:o.name.startswith(('BODY','DOOR_','WHEEL_','前门玻璃','雪')));HR.hero.location.y=.675
for n in('CURTAIN_L','CURTAIN_R','CURTAIN_ROD_L','CURTAIN_ROD_R'):
    if n in HR.O:HR[n].hide_render=HR[n].hide_viewport=True
HR.prop('tint',.25);Y=K.yukon();YK=YX.apply(Y);H.parent=RIG;H.location=(0,0,0);Y.parent=RIG
RX=[(0,-4.6),(64,-4.4),(84,-2.8),(104,-.6),(122,.3),(136,0),(152,.55),(168,.30),(188,-.05),(230,.12),(375,-.1),(541,0)]
RYAW=[(0,0),(62,0),(66,5),(74,38),(86,42),(98,20),(110,-9),(122,6),(134,-1),(136,0),(148,5),(158,-1),(168,-6),(180,3),(192,-.8),(202,0),(541,0)]
K.path(RIG,N,lambda f:((sm(RX,f),YS[f],0),(0,0,sm(RYAW,f))))
def lat(f):
    """render script"""
    a=sm([(0,0),(63,0),(68,8.5),(94,9.5),(103,2),(111,-7.5),(120,4),(130,-1),(136,0),(145,-7),(154,-3),(162,8.5),(172,5),(182,-3),(194,0),(541,0)],f)
    return a+1.5*nz(f*.075,1)+(5*math.sin((f-HIT)*.9)*math.exp(-(f-HIT)/9) if f>=HIT else 0)
def kick(f,t=HIT,d=7.):return math.exp(-(f-t)/d) if f>=t else 0
def hbody(f):
    b=.010*nz(f*.33,2)+.006*nz(f*.9,3)
    k=f-HIT;push=-.16*math.sin(min(1,k/9)*pi) if 0<=k<9 else 0
    return ((0,push,b+.02*kick(f,HIT,6)*math.sin((f-HIT)*1.1)),(.5*nz(f*.21,4)-2.4*kick(f)*math.cos((f-HIT)*.55)*(f>=HIT),lat(f)*.33,.5*nz(f*.05,5)+1.3*kick(f)*math.sin((f-HIT)*.6)))
K.path(H,N,hbody);K.wheels(H,N,lambda f:YS[0]-YS[min(f,N+1)])

YR=[(0,30),(130,27),(180,20),(270,14.5),(335,10.4),(375,8.0),(390,6.85),(394,6.72),(396,6.74),(401,7.6),(408,9.0),(419,10.0),(435,10.3),(469,10.1),(541,10.0)]
def yuk(f):
    d=7*kick(f,HIT,8)*math.sin((f-HIT)*.35) if f>=HIT else 0
    return ((.10*nz(f*.02,8),sm(YR,f),.012*nz(f*.3,9)),(.35*nz(f*.11,10)+d*.35,.5*nz(f*.06,11),.5*nz(f*.03,12)))
K.path(Y,N,yuk);K.wheels(Y,N,lambda f:YS[0]-YS[min(f,N+1)],.41)
def ymat(f):
    l,r=yuk(f);return Matrix.LocRotScale(V(l),Euler([rad(a) for a in r]),None)
K.show([o for o in Y.children_recursive],128)

OLDM=set(D.materials)
OLD=[o for o in H.children_recursive if o.type in('MESH','CURVE','FONT') and not o.name.startswith(('BODY','DOOR_','WHEEL_','前门玻璃','圣卡','iPhone','PIN','HX_')) and '把手' not in o.name and not o.name.startswith(('ROSE','STEM','CASKET','LID','HANDLE'))]
CS=set(D.objects['CASKET_ROOT.001'].children_recursive);OLD=[o for o in OLD if o not in CS]
CAB=CX._hero('hearse_cabin','HERO_cabin');CX._hold(CAB,'HERO_cabin_HOLD',H,Matrix());cc=D.objects['HERO_cabin_CAR'];hh=D.objects['HERO_cabin_HOLD'];hh.matrix_basis=(H.matrix_world.inverted()@cc.matrix_world).inverted();bpy.context.view_layer.update();CX._hide(OLD)
for o in CAB.objs:
    a=o;up=[]
    while a:up.append(a.name);a=a.parent
    if o.name.startswith(('WINDSHIELD','DOOR_GLASS','WIPER_','DOOR_FRAME','DOOR_SEAL','A_PILLAR_SEAL','CURTAIN_FRONT','CASKET_PIN')) and not o.name.startswith('WINDSHIELD_HEADER') or any(n.startswith(('CASKET_PIN','后门_内饰')) for n in up):o.hide_render=o.hide_viewport=True
    if o.name.startswith('CURTAIN_TIED'):o.hide_render=o.hide_viewport=False

C=K.obj('CASKET_ROOT.001')
SL=CX.slide(C,H,N,lat,kick=[(HIT,(0,2.4,0))],start=-.095);BANG=SL.bang;cmat=SL.pose

CK=CX.swap_casket(C,roses=False)
D.objects['HERO_casket_根'].location=(0,0,0);bpy.context.view_layer.update()
for o in CK.objs:
    if any(q in o.name for q in('LINING','MATTRESS','PILLOW','PUFF','TUFT','BUTTONS','VELVET','THROW','PINE','BOARD','TACK','CRANK','INNER_WALL')) :o.hide_render=o.hide_viewport=True
for n in('TAG_',):
    for o in CK.objs:
        if o.name.startswith(n):o.hide_render=o.hide_viewport=True

for n,s in(('CURTAIN_TIED_R',-1),('CURTAIN_TIED_L',1)):
    for o in(D.objects[n],D.objects[n+'_rope']):
        o.rotation_mode='XYZ';b=o.matrix_local.copy()
        for f in range(0,N+2,3):
            q=.46+.05*lat(f)/9.5*-s;M=Matrix.Translation((s*.60,0,0))@Matrix.Diagonal((max(.25,q),1,1,1))@Matrix.Translation((-s*.60,0,0))@b
            l,r,c=M.decompose();o.location=l;o.scale=c;keyall(o,f,('location','scale'))
W=D.objects['WHEEL_TURN'];W0=W.matrix_basis.to_quaternion();W.rotation_mode='QUATERNION';wq=None
WS=[(0,0),(62,4),(66,-10),(76,-250),(84,-395),(92,-380),(101,-180),(110,150),(118,60),(126,-20),(134,0),(142,70),(150,-40),(158,-120),(168,60),(180,-15),(192,0),(541,0)]
for f in range(0,N+2):
    q=W0@Quaternion((0,0,1),rad(sm(WS,f)+9*nz(f*.07,20)+38*kick(f,HIT,8)*math.sin((f-HIT)*.7)))
    if wq and wq.dot(q)<0:q.negate()
    wq=q.copy();W.rotation_quaternion=q;W.keyframe_insert('rotation_quaternion',frame=f)
K.linear(W)
def pendulum(L,damp,gain=1.,lo=-9.,seed=0,th=.04,sub=8):
    """render script"""
    a,w,out=th,0.,[]
    for f in range(0,N+2):
        out.append(a)
        for i in range(sub):
            g=lat(f+i/sub)*gain+2.0*nz(f*.4,30+seed);w+=(-9.81/L*math.sin(a)+g/L*math.cos(a)-damp*w)/30/sub;a+=w/30/sub
            if a<lo:a=lo;w=-w*.35
    return out
cd=D.objects['圣卡_摆'];cd.rotation_mode='XYZ';P=pendulum(.17,2.2,.9,seed=1)
for f in range(0,N+2):cd.rotation_euler=(.12*nz(f*.2,41),-P[f],0);cd.keyframe_insert('rotation_euler',frame=f)
K.linear(cd)

wood=K.mat('ROSARY_WOOD',(.13,.045,.018),.32,**{'Coat Weight':.6});cord=K.mat('ROSARY_CORD',(.06,.04,.03),.8);brass=K.mat('ROSARY_BRASS',(.72,.47,.18),.28,1)
def ball(n,r,m,sq=.9):
    bm=bmesh.new();bmesh.ops.create_uvsphere(bm,u_segments=16,v_segments=10,radius=r)
    for v in bm.verts:v.co.z*=sq
    for p in bm.faces:p.smooth=True
    me=D.meshes.new(n);bm.to_mesh(me);bm.free();me.materials.append(m);return me
bead,big=ball('BEAD',.0062,wood),ball('BEAD_BIG',.0082,brass)
def beads(par,pts,every=11):
    cu=D.curves.new('CORD','CURVE');cu.dimensions='3D';cu.bevel_depth=.0009;sp=cu.splines.new('POLY');sp.points.add(len(pts)-1)
    for i,p in enumerate(pts):sp.points[i].co=(*p,1)
    cu.materials.append(cord);o=D.objects.new('CORD',cu);S.collection.objects.link(o);o.parent=par
    L=0;nx=.006;k=0
    for a,b in zip(pts,pts[1:]):
        a,b=V(a),V(b);d=(b-a).length
        while nx<=L+d:
            q=D.objects.new('BEAD',big if k%every==every-1 else bead);S.collection.objects.link(q);q.parent=par;q.location=a+(b-a)*((nx-L)/d);q.rotation_euler=(b-a).to_track_quat('Z','X').to_euler();nx+=.0128 if k%every not in(every-1,every-2) else .018;k+=1
        L+=d
P0=empty('ROSARY_WRAP',H,(-.556,.045,1.548))
beads(P0,[(.013*math.cos(t),-.030+.0075*t,.013*math.sin(t)) for t in[i*.35 for i in range(0,27)]])
R1=empty('ROSARY_SWING',H,(-.556,.045,1.537));R2=empty('ROSARY_TAIL',R1,(0,0,-.205));R3=empty('ROSARY_CROSS',R2,(0,0,-.075))
for s in(-1,1):beads(R1,[(0,s*.034*math.sin(pi*(t/14)**.8)*(1.15 if s>0 else .85)+s*.012*(1-t/14),-.205*t/14) for t in range(15)])
me=ball('MEDAL',.011,brass,.35);m=D.objects.new('MEDAL',me);S.collection.objects.link(m);m.parent=R2;m.rotation_euler=(pi/2,0,pi/2)
beads(R2,[(0,0,-.012-.063*t/6) for t in range(7)],4)
K.box('CROSS_V',(.007,.010,.058),wood,(0,0,-.031),.0016,R3);K.box('CROSS_H',(.007,.036,.010),wood,(0,0,-.021),.0016,R3)
for z,y in((-.0045,0),(-.0575,0),(-.021,.0165),(-.021,-.0165)):K.box('CROSS_CAP',(.0078,.0075,.0075),brass,(0,y,z),.001,R3)
A1=pendulum(.21,1.3,1.05,-.42,2);A2=[];a=w=0.
for f in range(0,N+2):
    A2.append(a);acc=(A1[min(N+1,f+1)]-2*A1[f]+A1[max(0,f-1)])*900
    for i in range(10):w+=(-9.81/.09*math.sin(a+A1[f]*.35)-acc*.55-2.4*w)/300;a=max(-1.5,min(1.5,a+w/300))
for f in range(0,N+2):
    R1.rotation_euler=(.35*nz(f*.09,43)+.5*kick(f,HIT,12)*math.sin((f-HIT)*.25),-A1[f],1.1+.7*nz(f*.03,44));R2.rotation_euler=(.3*nz(f*.13,45),-A2[f],0);R3.rotation_euler=(.2*nz(f*.17,46),-.5*A2[max(0,f-3)],.5*nz(f*.06,47))
    for o in(R1,R2,R3):o.keyframe_insert('rotation_euler',frame=f)
for o in(R1,R2,R3):K.linear(o)

for a,b in(('CURTAIN_SIDE_L','侧帘左'),('CURTAIN_SIDE_R','侧帘右')):D.objects[a].name=b
CX.curtains(N,lat,wind=[(HIT+4,1.)],names=('侧帘左','侧帘右'))

PH=D.objects['iPhone'];PH.rotation_euler.x=rad(63);PH.location=(-.046,-.030,.655);CX.swap_phone(PH,face=(0,0,1),long=(0,1,0));PHC=V((-.052,-.062,.688))

holes=[]
M=D.objects['育空_弹孔件'];iv=Y.matrix_world.inverted()@M.matrix_world;im=M.matrix_basis
ps=[V(p.center) for p in M.data.polygons if p.material_index==0];ps=[p for p in ps]
CPOS=[(0,(.052,.222,1.050)),(30,(.036,.204,1.040)),(55,(.022,.186,1.030)),(62,(.014,.180,1.035)),(74,(.004,.165,1.06)),(88,(-.004,.150,1.17)),(104,(-.03,.120,1.285)),(122,(-.055,.130,1.325)),(138,(-.02,.24,1.23)),(146,(.04,.42,1.08)),(153,(.22,.60,1.02)),(166,(.40,.79,1.02)),(181,(.42,.84,1.07)),
      (198,(.34,.92,1.30)),(217,(.17,1.05,1.50)),(250,(-.10,1.30,1.545)),(285,(-.27,1.62,1.56)),(326,(-.31,2.03,1.575)),(367,(-.25,2.48,1.60)),(395,(-.12,2.76,1.58)),(401,(-.09,2.90,1.55)),(411,(-.08,3.22,1.48)),(423,(-.08,3.88,1.42)),(440,(-.02,5.00,1.47)),(455,(.08,6.20,1.62)),(465,(.20,7.22,1.75)),(474,(.29,7.74,1.76)),(493,(-.05,7.80,1.70)),(513,(-.38,7.92,1.76)),(521,(-.44,8.14,1.745)),(535,(-.465,8.70,1.69)),(541,(-.465,8.76,1.69))]
CTGT=[(0,(-.047,-.066,.706)),(30,(-.048,-.066,.708)),(54,(-.049,-.066,.712)),(60,(-.02,-.09,.735)),(70,(.25,-.35,.95)),(80,(.39,-.43,1.02)),(96,(.38,-.43,1.03)),(107,(-.12,-.42,1.17)),(117,(-.52,-.04,1.35)),(124,(-.54,.10,1.36)),(131,(-.51,.33,1.31)),(139,(-.33,.78,1.18)),(147,(.02,1.16,1.02)),(154,(.32,1.32,.83)),(168,(.44,1.32,.79)),(182,(.40,1.42,.97)),
      (203,(.13,1.85,1.33)),(238,(-.03,2.2,1.41)),(280,(.02,2.35,1.46)),(326,(.04,3.0,1.47)),(370,(.05,4.4,1.36)),(395,(.0,5.6,1.28)),
      (423,(0,8.0,1.10)),(440,(0,8.6,1.22)),(455,(.12,8.9,1.45)),(469,(.32,9.06,1.60)),(476,(.30,9.05,1.59)),(490,(-.10,8.86,1.53)),(499,(-.13,8.88,1.53)),(512,(-.45,9.12,1.655)),(521,(-.47,9.16,1.66)),(541,(-.47,9.40,1.655))]
def cpos(f):
    p=V(sm(CPOS,f));p.x+=.0025*lat(f)*(f<136);return p
def ctgt(f):return V(sm(CTGT,f))
MM=[(0,45),(56,45),(76,30),(96,30),(112,32),(126,34),(142,26),(153,26),(168,32),(183,28),(215,26),(270,30),(326,36),(370,32),(395,28),(411,26),(440,32),(455,34),(469,38),(513,40),(541,40)]
def shk(f):return .0016+.0012*ez(f,60,80)+sum(q*kick(f,b,4) for q,b in zip((.010,.005,.012,.004,.004,.004),BANG))+.040*kick(f,HIT,6)+.002*(HIT+22<f<HIT+75)
FOC=[(0,.44),(58,.395),(72,.62),(96,.74),(108,.70),(120,.50),(128,.50),(140,1.0),(153,.75),(168,.55),(182,.65),(208,.9),(250,.85),(285,.55),(326,.42),(360,.6),(385,3.),(405,3.),(423,4.),(440,3.7),(455,2.7),(469,1.42),(491,1.08),(513,1.22),(531,.45),(541,.4)]
def foc(f):return sm(FOC,f)
def droll(f):return -lat(f)*.38*(1 if f<HIT else .5)+5*kick(f,HIT,6)*math.sin((f-HIT)*1.2)+sm([(0,-15),(56,-11),(74,0),(417,0),(440,-6),(460,3),(475,0),(495,-2),(515,2),(541,-3)],f)
cam=K.camera(N,cpos,ctgt,lambda f:sm(MM,f),droll,shk,2.1,foc,4.0,seed=3,clip=(.012,2500));cam.parent=H
for f in range(0,N+2,3):K.key(cam.data.dof,'aperture_fstop',f,1) if 0 else (setattr(cam.data.dof,'aperture_fstop',max(1.8,min(9,.22*sm(MM,f)**2/(50*foc(f))))),cam.data.dof.keyframe_insert('aperture_fstop',frame=f))

pl=K.light('PHONELIGHT','AREA',(0,.075,.006),0,(.74,.80,1),(.060,.130),(180,0,0),PH)
for f in range(1,N,4):K.key(pl.data,'energy',f,.10+.012*nz(f*.4,60))

B=D.objects['DOOR_REAR'];B.rotation_mode='XYZ'
for f in range(0,N+2):
    a=sm([(0,0),(HIT,0),(HIT+2,-7),(HIT+6,-24),(HIT+11,-70),(HIT+17,-116),(HIT+23,-98),(HIT+31,-109),(HIT+40,-104),(496,-105)],f)+(3.5*nz(f*.25,50) if f>HIT+24 else 0)
    B.rotation_euler.z=rad(a);B.keyframe_insert('rotation_euler',frame=f)
K.linear(B)

bod=D.objects['育空_车身'];dg=bpy.context.evaluated_depsgraph_get();tr=BVHTree.FromPolygons([bod.matrix_basis@v.co for v in bod.data.vertices],[p.vertices for p in bod.data.polygons])
def glass(x,z):
    p,n=YK.glass(x,z);return V(p),V(n)
HOLES=[V(h[0]) for h in YK.hole]
print('# HOLES',[tuple(round(c,3) for c in h) for h in HOLES])

CX._hide([o for o in D.collections['ROSES_FULL'].objects if o.type=='MESH'])
with D.libraries.load(os.path.join(HERO,'roses.blend')) as (a,b):b.collections=['HERO_roses','HERO_rose_single','HERO_petals']
cR,cS,cP=b.collections;S.collection.children.link(cR);bpy.context.view_layer.update()
RR0=D.objects['ROSES_ROOT'];lid=[o for o in CK.objs if o.name.startswith('LID_') and 'SHELL' in o.name];ci=C.matrix_world.inverted();lz=[]
for o in lid:
    t=BVHTree.FromPolygons([ci@o.matrix_world@v.co for v in o.data.vertices],[q.vertices for q in o.data.polygons]);lz+=[q.z for y in(-.4,-.2,.2,.4) for q in[t.ray_cast(V((0,y,2)),V((0,0,-1)))[0]] if q]
RR0.parent=C;RR0.matrix_parent_inverse=Matrix();RR0.location=(0,0,max(lz));RR0.rotation_euler=(0,0,0);print('# LID',max(lz))
blooms=sorted([o for o in cR.all_objects if o.name.startswith('ROSE_') and o.type=='MESH' and 'open' in o],key=lambda o:o.name)
def joined(parts,name,R):
    bm=bmesh.new();ms=[]
    for o in parts:
        me=o.data.copy();me.transform(R@(o.parent.matrix_world.inverted()@o.matrix_world if o.parent else Matrix()));off=len(ms);ms+=list(me.materials)
        for q in me.polygons:q.material_index+=off
        bm.from_mesh(me);D.meshes.remove(me)
    m=D.meshes.new(name);bm.to_mesh(m);bm.free()
    for q in ms:m.materials.append(q)
    return m
up=Matrix.Rotation(-pi/2,4,'X');SRCR=[]
for o in blooms:
    if o.data not in[q for q,_ in SRCR]:SRCR.append((o.data,o))
heads=[]
for me,o in SRCR[:7]:q=me.copy();q.transform(up);heads.append(q)
S.collection.children.link(cS);bpy.context.view_layer.update()
sing=[joined([o for o in cS.all_objects if o.type=='MESH' and o.parent and o.parent.name=='ROSE_SINGLE_'+k],'ROSE_'+k,Matrix()) for k in('FULL','OPENING','HALF')]
S.collection.children.unlink(cS)
RSRC=[heads[0],heads[1],heads[2],sing[0],heads[3],sing[1],heads[4],heads[5],sing[2],heads[6]];PSRC=[o.data for o in sorted(cP.all_objects,key=lambda o:o.name) if o.type=='MESH']
HMAT=set(D.materials)-OLDM
RR=random.Random(1503);MB={o:o.matrix_basis.copy() for o in blooms}
def trem(f):return .035+.16*sum(kick(f,b,7) for b in BANG)+.05*ez(f,260,385)+.4*kick(f,HIT,8)
NF=[f for f in range(0,N+2)]
for k,o in enumerate(blooms):
    l,q,_=MB[o].decompose();Lc,Qc=[],[];pq=None;pv=V((0,0,-.05))
    for f in NF:
        a=trem(f);e=Euler((a*(nz(f*.42,k)+.6*nz(f*1.1,k+9)),a*(nz(f*.39,k+50)+.6*nz(f*1.2,k+70))+.010*lat(f),0)).to_quaternion();w=e@q
        if pq and pq.dot(w)<0:w.negate()
        pq=w.copy();Lc.append((l+pv-(e@pv))[:]);Qc.append(w[:])
    o.rotation_mode='QUATERNION';CX._bake(o,0,loc=np.array(Lc),quat=np.array(Qc))
order=sorted(blooms,key=lambda o:-(o.matrix_basis.translation.y+.35*RR.random()));taken=order[:46]
targets=list(zip(PLUG,HOLES))
def camrig(f):
    l,q=hbody(f);return Matrix.LocRotScale(V(l),Euler([rad(a) for a in q]),None)@cpos(f)
CAMR=[camrig(f) for f in range(0,N+3)]
RO.use(roses=RSRC,petals=PSRC,bloom='+Y');GL=RO.surface([bod],Y);LAND=[]
def flight(o,t0,t1,p0,q0,loc,qend,spin,frames_end=N,quiver=1.,seed=0,via=None,suck=None,clear=.75):
    """render script"""
    o.rotation_mode='QUATERNION';o.parent=RIG;prev=None
    via=via or V((RR.uniform(-.38,.34),3.62,RR.uniform(1.12,1.62)));
    for f in range(t0-1,frames_end+2):
        if f<=t0:p,q=p0.copy(),q0.copy()
        elif f>=t1:
            Mx=ymat(f);k=math.exp(-(f-t1)/5);p=Mx@(loc+V((0,-.012*k*math.sin((f-t1)*1.7),0))+(suck*min(1,(f-t1)/3) if suck else V()));q=Mx.to_quaternion()@qend@Euler((.05*quiver*nz(f*.8,seed)+.22*k*math.sin((f-t1)*1.5),.04*quiver*nz(f*.7,seed+5),0)).to_quaternion()
        else:
            u=(f-t0)/(t1-t0);uy=u**1.55;pe=ymat(t1)@loc;y=p0.y+(pe.y-p0.y)*uy
            uv=max(0,min(1,(via.y-p0.y)/(pe.y-p0.y)));g=uy/uv if uy<uv else (uy-uv)/(1-uv)
            if uy<uv:g2=g*g*(3-2*g);x=p0.x+(via.x-p0.x)*g2;z=p0.z+(via.z-p0.z)*g2+.05*math.sin(pi*g)
            else:g2=g;x=via.x+(pe.x-via.x)*g2;z=via.z+(pe.z-via.z)*g2+.10*math.sin(pi*g)*nz(seed*1.3,71)*2
            am=.10*math.sin(pi*min(1,g)) if uy>=uv else 0;p=V((x+am*nz(f*.12,seed+20),y,z+am*nz(f*.13,seed+30)))
            tum=Euler((spin[0]*u,spin[1]*u,spin[2]*u)).to_quaternion();b=K.ease((u-.72)/.28);q=(q0@tum).slerp(ymat(f).to_quaternion()@qend,b)
        if t0<f<t1 and clear:
            c=CAMR[min(f,N+1)];d=p-c;k=clear-math.hypot(d.x,d.z)
            if k>0 and -.6<d.y<1.5:
                w=K.ease(min(1,(f-t0)/8))*K.ease((1.5-d.y)/.7)*K.ease((d.y+.6)/.3);a=V((d.x,0,d.z*.8+.05));a=a.normalized() if a.length>.02 else V((1,0,.3)).normalized();p=p+a*k*w*(.55 if p.y<3.9 else 1)
        if prev and prev.dot(q)<0:q.negate()
        prev=q.copy();o.location=p;o.rotation_quaternion=q;keyall(o,f,('location','rotation_quaternion'))
    K.linear(o);K.show([o],t0)
def lie(n,ang,lift):
    """render script"""
    up=(V((0,0,1))-n*n.z).normalized();sd=n.cross(up);ax=(up*math.cos(ang)+sd*math.sin(ang));ax=(ax*math.cos(lift)+n*math.sin(lift)).normalized();ax=-ax;z=(n-ax*n.dot(ax)).normalized();x=ax.cross(z);return Matrix((x,ax,z)).transposed().to_quaternion()
Cm=lambda f:Matrix.LocRotScale(V(hbody(f)[0]),Euler([rad(a) for a in hbody(f)[1]]),None)@cmat(f)
root0=RR0.matrix_basis
spots=[]
def free(x,z,d,hd=.17):
    return all((x-a)**2+((z-b)*1.6)**2>d*d for a,b in spots) and all((x-h.x)**2+((z-h.z)*1.4)**2>hd*hd for h in HOLES)
for i,o in enumerate(taken):
    r=RO.rose(i,'rose',(.09,.16,.30)[i%3]);r.scale=(RR.uniform(.86,1.08),)*3;pose='open' if i<3 or RR.random()<.45 else 'side'
    if i<3:
        t1,h=targets[i];t0=t1-32;g,n=glass(h.x,h.z);loc=h+n*.060;suck=n*-.022;qe=lie(n,(.5,pi,-.5)[i],1.05);r.scale=(1.05,)*3;hold=h
    else:
        suck=hold=None
        stick=i<17
        for tryn in range(400):
            x,z=RR.uniform(-.72,.72),RR.uniform(1.27,1.72)
            if free(x,z,.20-tryn*.0002,.23 if i<12 else .15) and not(i>=12 and abs(x-HOLES[2].x)<.2):break
        if stick:spots.append((x,z))
        g,n=glass(x,z);lf=RR.uniform(.25,.75);loc=g+n*(.05+.13*math.sin(lf));qe=lie(n,RR.uniform(-1.3,1.3)+(pi if RR.random()<.3 else 0),lf)
        if stick:t0=int(HIT+2+(i-3)*3.2) if i<12 else int(462+(i-12)*7);t1=t0+RR.randint(32,42)
        else:
            sd=RR.choice((-1,1));loc=V(RR.choice(((sd*RR.uniform(1.35,2.3),RR.uniform(-1.5,.5),RR.uniform(.7,1.8)),(RR.uniform(-1.1,1.1),RR.uniform(-.6,.8),RR.uniform(2.25,2.9)))));t0=int(HIT+1+(i-17)*1.25+RR.uniform(0,5));t1=t0+RR.randint(30,42)
    mw=Cm(t0)@root0@MB[o];p0=mw.translation;ax=(mw.to_quaternion()@V((0,0,1)));q0=(-ax).to_track_quat('Y','Z')
    flight(r,t0,t1,p0,q0,loc,qe,[RR.uniform(-9,9),RR.uniform(-6,6),RR.uniform(-9,9)],seed=i,suck=suck,quiver=.25 if i<3 else 1,via=V((HOLES[i].x*.6,3.62,1.45)) if i<3 else None,clear=.18 if i in(8,24) else .75)
    K.show([o],None,t0)
    if i>=17:K.show([r],t0,t1);continue
    at=(h if i<3 else g);q=RO.smashed_on_glass(GL,at,pose=pose,kind=i,seed=40+i,squash=.5 if i<3 else RR.uniform(.35,.62),spin=RR.uniform(-1.3,1.3),parent=Y,extra=5,hole=hold);K.show([r],t0,t1);K.show([q],t1);LAND.append((q,t1))

    sc=q.scale.x
    for f,k in((t1,.80),(t1+1,1.10),(t1+3,.98),(t1+6,1.)):q.scale=(sc*k,sc*k,sc*(2-k));q.keyframe_insert('scale',frame=f)

pm=K.petal_mesh()
PK=[0]
def petal(sc):
    PK[0]+=1;o=RO.petal(PK[0],'PETAL_FLY');sc*=.8;o.scale=(sc,)*3;return o
for i in range(120):
    o=petal(RR.uniform(1.3,2.3));x0,y0=RR.uniform(-.28,.28),RR.uniform(1.75,2.9)
    for tryn in range(80):
        x,z=RR.uniform(-.78,.78),RR.uniform(1.26,1.80)
        if all((x-h.x)**2+((z-h.z)*1.4)**2>.20**2 for h in HOLES):break
    g,n=glass(x,z);t0=int(HIT+1+RR.random()**1.7*80);t1=t0+RR.randint(22,36);e=n.to_track_quat('Z','Y')@Euler((RR.uniform(-.5,.5),RR.uniform(-.5,.5),RR.uniform(0,6.28))).to_quaternion()
    flight(o,t0,t1,V((x0,y0,1.42+RR.uniform(0,.2))),Euler([RR.uniform(0,6) for _ in range(3)]).to_quaternion(),(g+n*RR.uniform(.006,.03) if i<38 else V((RR.uniform(-1.6,1.6),RR.uniform(-1.2,.6),RR.uniform(1.95,2.9)))),e,[RR.uniform(-22,22) for _ in range(3)],quiver=4,seed=100+i,clear=.10 if i%40==7 else .45)
    if i>=38:K.show([o],t0,t1)

for hi,(tp,h) in enumerate(targets):
    for i in range(11):
        o=petal(RR.uniform(.7,1.3));o.parent=Y;t1=tp-3-int(i*2.6);t0=t1-RR.randint(9,13);a=RR.uniform(0,6.28);p0=h+V((.30*math.cos(a),RR.uniform(-.55,-.25),.22*math.sin(a)+.05));sc=o.scale.x;sp=[RR.uniform(-9,9) for _ in range(3)]
        for f in range(t0-1,t1+2):
            u=max(0,min(1,(f-t0)/(t1-t0)));w=u**2.2;q=p0.lerp(h,w);o.location=q+V((.04*math.sin(u*7+a)*(1-u),0,.04*math.cos(u*7+a)*(1-u)));o.rotation_euler=[v*u for v in sp];o.scale=(sc*(1-.6*w),)*3;keyall(o,f,('location','rotation_euler','scale'))
        K.linear(o);K.show([o],t0,t1+1)
for i in range(34):
    o=petal(RR.uniform(1.0,1.5));o.parent=H;R=random.Random(900+i);bx,by,bz=R.uniform(-.40,.40),R.uniform(.7,3.1),R.uniform(1.44,1.74);ph0=R.uniform(0,50);vy=R.uniform(-.10,.22);sp=[R.uniform(-3,3) for _ in range(3)]
    for f in range(0,HIT+30,2):
        t=f/30;x=bx+.22*nz(t*.5,ph0)+.020*lat(f)*math.exp(-f/60);y=(by+vy*t-.2)%2.9+.35;z=bz+.10*nz(t*.7,ph0+9)
        if f>HIT:y+=.0045*(f-HIT)**2
        z=max(1.40,min(1.76,z));q=V((max(-.52,min(.52,x)),y,z));cq=cpos(f);dd=q-cq
        if .01<dd.length<.55:q=cq+dd.normalized()*(.40+.15*dd.length/.55)
        o.location=q;o.rotation_euler=[a*t+2*nz(t*.6,ph0+k) for k,a in enumerate(sp)];keyall(o,f)
    K.linear(o)

for q,t1 in LAND:RO.tremble([q],(t1+6,N+1),wind=15,seed=int(t1),step=2)
CX.dust(H,N,lat,cam=cam,wind=[(HIT+4,1.)])

wm=K.mat('LENS_PETAL',(.95,.93,.90),.6,**{'Subsurface Weight':.2});wb=next(n for n in wm.node_tree.nodes if n.type=='BSDF_PRINCIPLED');wb.inputs['Emission Color'].default_value=(1,.985,.96,1)
for f,v in((520,.0),(529,.2),(533,1.6),(537,7),(540,14)):wb.inputs['Emission Strength'].default_value=v;wb.inputs['Emission Strength'].keyframe_insert('default_value',frame=f)
RL=random.Random(77);pml=pm.copy();pml.materials.clear();pml.materials.append(wm);LP=[]
for i in range(26):
    o=D.objects.new('PETAL_LENS',pml);S.collection.objects.link(o);o.parent=cam;s=RL.uniform(3.2,4.6);o.scale=(s,)*3;gx,gy=((i*7)%13/12-.5)*2,((i*5)%8/7-.5)*2;dz=.11+.0022*i;t1=528+i*.30;t0=t1-RL.uniform(8,11);ex,ey=gx*dz*.78,gy*dz*.46
    a=[RL.uniform(-3,3) for _ in range(3)];e=[RL.uniform(-.25,.25),RL.uniform(-.25,.25),RL.uniform(0,6.28)]
    for f in range(int(t0),N+2):
        u=max(0,min(1,(f-t0)/(t1-t0)));g=1-(1-u)**2;d=dz+(1-g)*.5
        o.location=(ex*(d/dz)*(1+.9*(1-g)),ey*(d/dz)+.10*(1-g),-d);o.rotation_euler=[e[k]+a[k]*(1-g)+.05*nz(f*.6,i+k) for k in range(3)];keyall(o,f)
    K.linear(o);K.show([o],int(t0)+1)

def kl(l,ks):
    for f,v in ks:K.key(l.data,'energy',f,v)
for o in D.collections['灯_育空'].objects:
    if '近光' in o.name:kl(o,[(127,0),(140,1500),(260,4000),(375,6500),(395,7500),(399,7500),(412,3500),(424,1500),(440,1500),(455,2500),(470,3000),(540,2500)])

kl(K.light('GAPSNOW','AREA',(0,6.2,3.4),0,(.80,.90,1),(3.2,4.0),(0,0,0),RIG),[(394,0),(408,4),(540,6)])
kl(K.light('DOORWAY','AREA',(0,3.55,1.70),0,(1,.90,.78),(.9,.3),(-68,0,0),RIG),[(395,0),(410,6),(465,6),(540,10)])

BL=D.collections.new('SWEEP_BLOCK');S.collection.children.link(BL)
gob=K.mat('GOBO',(0,0,0),1)
def board(sd,y0,y1,z0,z1):
    o=K.box('GOBO',(.004,y1-y0,z1-z0),gob,(sd*.735,(y0+y1)/2,(z0+z1)/2),0,H);BL.objects.link(o)
    for a in('visible_camera','visible_diffuse','visible_glossy','visible_transmission','visible_volume_scatter'):setattr(o,a,False)
for sd in(-1,1):
    for q in((-3,6,-.5,1.02),(-3,6,1.70,3.2),(-3,-.72,1.02,1.70),(.30,.85,1.02,1.70),(1.93,2.05,1.02,1.70),(3.15,6,1.02,1.70),(.85,3.15,1.02,1.22)):board(sd,*q)
for o in [*[o for o in CAB.objs if o.type=='MESH' and not o.hide_render],*C.children_recursive,*[x for x in H.children_recursive if x.name.startswith(('驾驶座','副驾座','BEAD','CORD','CROSS','PIN','方向盘','滚轮','铁销','仪表','中控','iPhone','圣卡','帘','后厢','MEDAL'))]]:
    if o.type in('MESH','CURVE') and o.name not in BL.objects:BL.objects.link(o)
RB=D.collections.new('RIM_NOBLOCK');S.collection.children.link(RB);RB.objects.link(next(o for o in BL.objects))
for sd,ofs,e,col in((-1,0,2.6,(1,.50,.16)),(1,8.,1.7,(1,.56,.22))):
    l=K.light('LAMPSWEEP','SPOT',(0,0,0),0,col,.10,parent=H);l.data.spot_size=rad(130);l.data.spot_blend=.6;l.rotation_mode='XYZ';l.rotation_euler=(0,rad(sd*58),0);l.light_linking.blocker_collection=BL
    for f in range(0,N+2):
        u=((YS[0]-YS[f]+ofs+4)%16)/16;l.location=(sd*3.1,-5.5+13*u,3.0);l.data.energy=e*8500*math.sin(pi*u)**1.6;l.keyframe_insert('location',frame=f);l.data.keyframe_insert('energy',frame=f)
    K.linear(l);K.linear(l.data)

for q in((-3,-.50,0,3),(.50,3,0,3),(-.5,.5,0,1.20),(-.5,.5,1.62,3)):
    o=K.box('GOBO',(q[1]-q[0],.004,q[3]-q[2]),gob,((q[0]+q[1])/2,3.66,(q[2]+q[3])/2),0,H);BL.objects.link(o)
    for a in('visible_camera','visible_diffuse','visible_glossy','visible_transmission','visible_volume_scatter'):setattr(o,a,False)
    K.show([o],None,HIT+3)
for sx in(-.84,.84):
    l=K.light('REARBEAM','SPOT',(sx,-2.9,.98),0,(.84,.92,1),.07,parent=Y);l.data.spot_size=rad(34);l.data.spot_blend=.8;l.rotation_mode='QUATERNION';l.light_linking.blocker_collection=BL
    for f in range(128,HIT+66):
        d=max(2.2,sm(YR,f)-2.9-2.4);a=V((0,2.6+max(0,f-HIT)*.02,1.5))-V((sx,sm(YR,f)-2.9,.98));l.rotation_quaternion=a.to_track_quat('-Z','Y');l.keyframe_insert('rotation_quaternion',frame=f)
        I=sm([(128,.6),(150,1.6),(230,2.4),(300,4.),(370,6.5),(HIT,9.),(HIT+3,18.),(HIT+14,14.),(HIT+30,5.),(HIT+45,2.),(HIT+62,0),(N+1,0)],f)*(1+.18*nz(f*.35,90+sx));l.data.energy=max(0,I)*39.5*d*d;l.data.keyframe_insert('energy',frame=f)
    K.linear(l);K.linear(l.data)

for nm,p,a,w,col,ks in(('RIM_WHEEL',(1.05,-1.25,1.62),(.40,-.43,1.0),.16,(1,.55,.20),[(1,0),(60,2),(72,34),(100,30),(132,22),(146,0)]),
                ('RIM_SEAT',(-1.0,-.55,1.60),(-.30,.25,.95),.12,(.75,.87,1),[(100,0),(118,14),(140,18),(156,0)]),
                ('RIM_CURTAIN',(1.15,1.55,1.62),(.20,.70,1.05),.14,(1,.56,.22),[(120,0),(136,26),(176,30),(200,0)]),
                ('RIM_CASKET',(-1.1,3.0,1.55),(.05,2.0,1.22),.16,(.76,.88,1),[(176,0),(200,26),(300,24),(HIT-6,34),(HIT+6,50),(HIT+24,0)]),
                ('RIM_EDGE',(.42,3.50,1.60),(.33,2.2,1.05),.10,(.84,.92,1),[(140,3),(170,8),(300,7),(HIT,10),(HIT+10,16),(HIT+24,0)])):
    l=K.light(nm,'AREA',p,0,col,(w,w),parent=H);l.rotation_mode='QUATERNION';l.rotation_quaternion=(V(a)-V(p)).to_track_quat('-Z','Y');l.data.spread=rad(80);l.light_linking.blocker_collection=RB if 'EDGE' in nm else BL;kl(l,ks)

l=K.light('COLDRIM','AREA',(-2.5,.75,3.0),0,(.72,.87,1),(.35,.35),parent=Y);l.rotation_mode='QUATERNION';l.rotation_quaternion=(V((.05,-1.0,1.52))-l.location).to_track_quat('-Z','Y')
kl(l,[(HIT,0),(HIT+25,120),(455,420),(520,420),(540,300)])
l=K.light('COLDSIDE','AREA',(2.6,-1.5,2.2),0,(.80,.90,1),(.3,.3),parent=Y);l.rotation_mode='QUATERNION';l.rotation_quaternion=(V((0,-1.0,1.5))-l.location).to_track_quat('-Z','Y');kl(l,[(HIT+20,0),(455,60),(540,60)])
for sx in(-.70,.70):
    l=K.light('TAILRED','AREA',(sx,3.80,.98),0,(1,.035,.012),(.10,.22),(-90,0,180),H);kl(l,[(HIT,0),(HIT+6,14),(440,30),(540,42)])

vm=D.materials.new('COLDAIR');vm.use_nodes=True;vt=vm.node_tree;vt.nodes.clear();vs=vt.nodes.new('ShaderNodeVolumeScatter');vo=vt.nodes.new('ShaderNodeOutputMaterial');vt.links.new(vs.outputs[0],vo.inputs['Volume']);vs.inputs['Anisotropy'].default_value=.6;vs.inputs['Color'].default_value=(.9,.95,1,1)
for f,v in((HIT,0),(HIT+4,.030),(HIT+14,.016),(HIT+24,.002),(HIT+28,0)):vs.inputs['Density'].default_value=v;vs.inputs['Density'].keyframe_insert('default_value',frame=f)
o=K.box('COLDAIR',(2.6,4.6,2.1),vm,(0,5.6,1.25),0,RIG);o.visible_shadow=False;K.show([o],HIT+1,HIT+28)

for m in list(D.materials):
    if not m.node_tree or not m.users:continue
    n=m.name.lower();b=next((q for q in m.node_tree.nodes if q.type=='BSDF_PRINCIPLED'),None);t=m.node_tree
    if not b or m in HMAT:continue
    if ('petal' in n or '花瓣' in n) and n!='lens_petal':
        o=next(q for q in t.nodes if q.type=='OUTPUT_MATERIAL' and q.is_active_output);tr_=t.nodes.new('ShaderNodeBsdfTranslucent');mx=t.nodes.new('ShaderNodeMixShader');mx.inputs[0].default_value=.38;tr_.inputs[0].default_value=(.92,.91,.84,1)
        src=o.inputs['Surface'].links[0].from_socket;t.links.new(src,mx.inputs[1]);t.links.new(tr_.outputs[0],mx.inputs[2]);t.links.new(mx.outputs[0],o.inputs['Surface'])
    elif 'leaf' in n or 'green' in n or '叶' in n or '杆' in n:
        c=b.inputs['Base Color'];h=t.nodes.new('ShaderNodeMix');h.data_type='RGBA';h.blend_type='MULTIPLY';h.inputs[0].default_value=1;A,B_=[q for q in h.inputs if q.type=='RGBA'];B_.default_value=(.34,.24,.16,1)
        if c.is_linked:t.links.new(c.links[0].from_socket,A)
        else:A.default_value=c.default_value
        t.links.new(next(q for q in h.outputs if q.type=='RGBA'),c);b.inputs['Roughness'].default_value=max(.5,b.inputs['Roughness'].default_value)
        for k in('Subsurface Weight','Transmission Weight'):b.inputs[k].default_value*=.3
    elif 'gmc' in n:
        t.nodes.clear();a=t.nodes.new('ShaderNodeBsdfTransparent');o=t.nodes.new('ShaderNodeOutputMaterial');t.links.new(a.outputs[0],o.inputs[0])

l=K.light('PINLAMP','SPOT',(0,0,0),0,(1,.52,.18),.035,parent=H);l.data.spot_size=rad(75);l.data.spot_blend=.7;l.rotation_mode='QUATERNION'
for f in range(0,N+2):
    u=(f-(BANG[2] if len(BANG)>2 else 168)+13)/30;q=V((.80,.95+1.75*u,1.62));l.location=q;l.rotation_quaternion=(V((.40,1.30,.90))-q).to_track_quat('-Z','Y');l.data.energy=95*math.sin(pi*max(0,min(1,u)))**1.4
    for a in('location','rotation_quaternion'):l.keyframe_insert(a,frame=f)
    l.data.keyframe_insert('energy',frame=f)
K.linear(l);K.linear(l.data)
K.snow_near(5.0)
for t in D.node_groups:
    for q in t.nodes:
        if q.bl_idname=='FunctionNodeCompare' and abs(q.inputs[1].default_value-5.0)<.01:
            for f,v in((1,5.),(407,5.),(433,1.1),(495,1.1)):q.inputs[1].default_value=v;q.inputs[1].keyframe_insert('default_value',frame=f)

T.speak('小雨','前面300米，右转。',en='Three hundred metres, turn right.',start=3,dur=61,face=cam,loc=(0,0,0))
T.speak('小雨','就是现在，右转！',en='Now! Turn right!',start=66,dur=58,face=cam,loc=(0,0,0))
T.speak('外婆','天主圣母玛利亚，求你为我们罪人祈求。',en='Santa María, Madre de Dios, ruega por nosotros los pecadores…',start=130,dur=114,face=cam,loc=(0,0,0))
T.speak('Wilson','现在，还有我们临终的时候。',en='…ahora y en la hora de nuestra muerte.',start=254,dur=86,face=cam,loc=(0,0,0))
import look
look.wear(1.0,skip=('petal','PETAL','GOBO','手机','圣卡',*[m.name for m in HMAT]))
import s15_look as LOOK
SOD=[l for l in D.lights if l.name.startswith('灯_路灯钠')]
LK=LOOK.apply('cabin',cam,lights=1)
for o in LK['halos']+LK['cones']:
    if any(a==Y for a in (o.parent,o.parent and o.parent.parent)):K.show([o],HIT+6)
S.frame_set(1)
for l in SOD:
    e=l.energy
    for f,k in((HIT+10,1),(452,.22),(N,.22)):l.energy=e*k;l.keyframe_insert('energy',frame=f)
T.finish(cam)
