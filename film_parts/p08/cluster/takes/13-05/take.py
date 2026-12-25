"""render script"""
import bpy,sys,os,math,random,numpy as np
ROOT=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..'));sys.path.insert(0,os.path.join(ROOT,'lib'))
import s12kit as K,text3d as T,s13kit as X
from mathutils import Vector,Matrix
D=bpy.data;N=330;S=K.start(N);F=lambda t:1+t*30;R=math.radians
X.state(spilled=True,light='one');
from props import clock as CKP

import s13_dress_counter as CN
K.LIB=os.path.join(ROOT,'lib')
def bring(f_,collection):
    with D.libraries.load(os.path.join(ROOT,'sets',f_)) as (a_,b_):b_.collections=[collection]
    c_=b_.collections[0];S.collection.children.link(c_);return {o.name:o for o in c_.all_objects}
K.bring=bring
for n_ in(1,2,4):CN.PHASE[n_]=-int(next(t_ for t_,k_ in CN.timeline(n_)['events'] if k_=='停')+4)
CN.apply();S.frame_set(1);fz=[]
MC=[q for n_ in(1,2,3,4) for q in [D.objects[f'点钞机{n_}'],*D.objects[f'点钞机{n_}'].children_recursive]]
for o in MC:fz.append((o,o.location.copy(),o.rotation_euler.copy(),o.rotation_quaternion.copy(),o.scale.copy(),o.hide_render,[k_.value for k_ in o.data.shape_keys.key_blocks] if getattr(o.data,'shape_keys',None) else None))
for o,a_,b_,q_,c_,h_,v_ in fz:
    o.animation_data_clear();o.location,o.rotation_euler,o.rotation_quaternion,o.scale,o.hide_render=a_,b_,q_,c_,h_
    if v_:
        o.data.shape_keys.animation_data_clear()
        for k_,x_ in zip(o.data.shape_keys.key_blocks,v_):k_.value=x_
    if '_飞钞' in o.name:o.hide_render=o.hide_viewport=True
CKP.run(CKP.dress(),1,54,20,frames=N)
from props import teaware as TW
TW.dress()
import dress13 as Q,stack13
TB,TR=Q.tube((-1.0,10.85,1.50),rz=.60,power=60);Q.warm()
B3=D.objects['日光灯光.003'].data;B3.energy=8

M_=Matrix.Translation((2.595,6.262,0))@Matrix.Rotation(R(97),4,'Z')@Matrix.Translation((1.35,-5.18,0))
for n in('账本','账本底'):o=D.objects[n];o.matrix_world=M_@o.matrix_world
X.hide('圆珠笔');S.frame_set(1);dg=bpy.context.evaluated_depsgraph_get()
def bb_(o):v=[o.matrix_world@Vector(c) for c in o.bound_box];return [min(q[i] for q in v) for i in range(3)]+[max(q[i] for q in v) for i in range(3)]
LB=bb_(D.objects['账本底'])
for o in MC:
    if o.type=='MESH' and not o.hide_render and '壳' not in o.name:
        b_=bb_(o)
        if b_[5]>.8835 and b_[2]<.99 and b_[5]<1.05 and all(b_[i]<LB[i+3]-.004 and b_[i+3]>LB[i]+.004 for i in(0,1)):print('MSG 压着账本',o.name,[round(x,3) for x in b_]);o.hide_render=o.hide_viewport=True
def down(x,y,z=1.6):
    h=S.ray_cast(dg,Vector((x,y,z)),Vector((0,0,-1)));return h[1].z if h[0] else 0.
Q.put('stationery_supplies',(2.576,6.375,.8985),2.6,['pen_blue'],center=True)
GUN=Vector((.40,9.96,.735));gn=Q.pistol((.40,9.96),2.30);GD=Vector((-math.sin(2.30),math.cos(2.30),0))
bpy.context.view_layer.update();MZ=gn.matrix_world@Vector((.0072,.0875,.016))
Q.table(avoid=[(.40,9.96,.115),(.32,9.89,.075),(.24,9.82,.065),(.17,9.76,.06)])
def front(k,side,up): return tuple(MZ+GD*k+Vector((-GD.y,GD.x,0))*side+Vector((0,0,up)))

def leak(nm,at,to,e,size=.5,col=(.72,.88,1.),on=0,off=11.,sy=.05):
    l=D.lights.new(nm,'AREA');l.shape='RECTANGLE';l.size=size;l.size_y=sy;l.energy=e;l.color=col;o=D.objects.new(nm,l);S.collection.objects.link(o);o.location=at;o.rotation_euler=(Vector(to)-Vector(at)).to_track_quat('-Z','Y').to_euler();o.visible_camera=False
    K.key(l,'energy',([(int(F(on)),0),(int(F(on+.5)),e)] if on else [(1,e)])+([(int(F(off-.6)),e),(int(F(off)),0)] if off<11 else []))
leak('漏光_神龛',(-.55,10.55,1.55),(1.17,9.2,1.02),15,.22,(1,.90,.76),off=3.9)
leak('漏光_钱垛顶',(.95,10.45,2.2),(1.25,9.2,1.05),36,.5,off=3.9)
leak('漏光_楼梯口',(3.80,11.6,2.2),(2.95,10.95,.35),56,.6,on=1.3,off=5.7)
leak('漏光_门缝',(3.88,9.7,2.0),(3.35,8.85,.45),27,.5,on=3.1,off=6.1)
leak('漏光_案板',(.9,6.3,2.1),(1.5,7.1,.5),12,on=4.9,off=9.2)
leak('漏光_账本',(1.55,6.75,1.95),(2.58,6.3,.9),7,.35,on=4.6,off=8.6)
RT=Vector((-GD.y,GD.x,0))
leak('漏光_枪背',tuple(GUN-GD*.28+RT*.55+Vector((0,0,.36))),tuple(GUN+Vector((0,0,.02))),4.5,.40,(.86,.96,.93),on=8.6,sy=.07)
leak('漏光_枪脸',front(.24,.32,.20),tuple(MZ),1.3,.20,(.86,.95,1.),on=8.6)
K.key(B3,'energy',[(1,8),(int(F(8.2)),8),(int(F(8.9)),0)])

P=[(0.0,(-.10,9.90,.92),(-.085,10.29,.745),60),
   (.40,(-.06,9.84,.93),(.0,10.29,.76),58),
   (.95,(.14,9.50,1.00),(.75,10.1,.86),54),
   (1.45,(.42,9.33,1.06),(1.22,9.18,1.05),50),
   (1.95,(.62,9.41,1.06),(1.22,9.21,1.04),50),
   (2.35,(.80,9.53,1.03),(1.28,9.28,1.0),50),
   (2.85,(1.28,9.74,.90),(2.5,10.7,.60),54),
   (3.50,(1.85,9.98,.74),(2.98,11.1,.44),60),
   (4.00,(2.35,9.78,.68),(3.36,10.1,.36),56),
   (4.50,(2.62,9.10,.78),(3.42,8.6,.46),52),
   (4.95,(2.66,8.35,.96),(2.95,6.9,.86),54),
   (5.45,(2.72,7.50,1.10),(2.56,6.28,.93),58),
   (6.40,(2.62,7.20,1.13),(2.56,6.27,.92),62),
   (7.50,(2.50,7.05,1.13),(2.54,6.27,.92),62),
   (7.95,(2.34,7.02,1.12),(2.40,6.28,.92),61),
   (8.35,(1.90,7.02,1.06),(1.1,6.9,.76),54),
   (8.75,(1.25,7.45,.98),(.2,8.4,.80),50),
   (9.15,(.62,8.30,.92),(.36,9.9,.77),52),
   (9.60,front(.70,-.10,.10),tuple(MZ),55),
   (10.15,front(.38,-.045,.055),tuple(MZ),58),
   (11.0,front(.262,.030,.034),tuple(MZ),60)]
f=np.arange(1,N+1);sh=np.interp(f,[1,F(9),F(9.9),N],[.8,.9,.35,.26])

fk=[F(q[0]) for q in P];pp=K._spline(fk,[q[1] for q in P],f.astype(float));mm_=K._spline(fk,[[q[3]] for q in P],f.astype(float))[:,0]
dv=[Vector(q[2])-Vector(q[1]) for q in P];az=np.unwrap([math.atan2(v.x,v.y) for v in dv]);el=[math.atan2(v.z,v.xy.length) for v in dv]
an=K._spline(fk,[[a,b] for a,b in zip(az,el)],f.astype(float));g_=np.exp(-.5*(np.arange(-18,19)/6.)**2);g_/=g_.sum()
def soft(v):v=np.concatenate([2*v[0]-v[18:0:-1],v,2*v[-1]-v[-2:-20:-1]]);return np.convolve(v,g_,'valid')
sm_=np.stack([soft(an[:,0]),soft(an[:,1])],1);KEYS=[]
for i in range(N):
    a,b=sm_[i];w_=min(1,max(0,(i/30-9.15)/.65));w_=w_*w_*(3-2*w_);v=Vector((math.sin(a)*math.cos(b),math.cos(a)*math.cos(b),math.sin(b)));q=Vector(pp[i]);v=v.lerp((MZ-q).normalized(),w_);KEYS.append((i+1,tuple(q),tuple(q+v),float(mm_[i])))
cam=K.camera(N,KEYS,shake=sh,fstop=4.0,seed=5)

MON=stack13.meshes();r=random.Random(31)
def bundle(x,y,z,yaw=0,rx=0,ry=0,nm='码着的钱'):
    o=D.objects.new(nm,MON[r.randrange(8)]);S.collection.objects.link(o);o.location=(x,y,z+.0118);o.rotation_euler=(rx,ry,yaw);return o

CX,CY=stack13.C
st=stack13.build();rj=random.Random(77)
for o in st:o.location.x+=rj.gauss(0,.0045);o.location.y+=rj.gauss(0,.0022);o.rotation_euler.z+=rj.gauss(0,.022)
zt=max(o.location.z for o in st);top=min((o for o in st if o.location.z>zt-.004),key=lambda o:o.location.x+.3*o.location.y);p0=top.location.copy();yaw=top.rotation_euler.z;f0=int(F(1.72))
fx,fy=1.02,8.86
for i in range(0,34):
    s=i/30
    if s<.34:u=(s/.34)**2;p=p0+Vector((-.13*u,-.03*u,-.012*u));e=(0,-.5*u,yaw)
    else:
        q=s-.34;zz=p0.z-.012-.4*q-4.9*q*q;u=min(1,q/.50);p=Vector((p0.x-.13+(fx-p0.x+.13)*u,p0.y-.03+(fy-p0.y+.03)*u,max(.0118,zz)));e=(1.9*u,-.5-5.78*u,yaw+.9*u)
        if zz<.0118:e=(0,-math.tau,yaw+.9)
    top.location=p;top.rotation_euler=e;top.keyframe_insert('location',frame=f0+i);top.keyframe_insert('rotation_euler',frame=f0+i)
K.interp(top)
for i in range(26):
    a=r.uniform(0,6.28);q=r.uniform(.42,.62);x,y=CX+q*math.cos(a),CY+q*math.sin(a)
    if x>.95 or y<9.0:bundle(x,y,.001,r.uniform(0,6.28),nm='散的钱')
pile=[]
for i in range(60):
    x,y=r.gauss(3.0,.30),r.gauss(10.74,.18)
    if x<2.55 or y>11.05:continue
    z=0.
    for a,b_,c_ in pile:
        if math.hypot(a-x,b_-y)<.115:z=max(z,c_+.024)
    if z>.17:continue
    pile.append((x,y,z));bundle(x,y,z,r.uniform(0,3.14),r.uniform(-.14,.14)*(z>0),r.uniform(-.14,.14)*(z>0),'淌出来的钱')
src=[(o,o.matrix_world.copy()) for o in D.collections['09_菜筐里的钱'].all_objects if o.type=='MESH' and -.70<o.matrix_world.translation.x<-.12 and 2.30<o.matrix_world.translation.y<2.78]
for dx,dy,dz,a in((2.22,-.95,0,.05),(2.20,-.42,0,-.09),(2.80,-.70,0,.12),(2.80,-.70,.235,.02)):
    M=Matrix.Translation((-.415+dx,2.54+dy,dz))@Matrix.Rotation(a,4,'Z')@Matrix.Translation((.415,-2.54,0))
    for o,m in src:q=D.objects.new('门口的筐',o.data);S.collection.objects.link(q);q.matrix_world=M@m

L_=TB.data;e0=L_.energy;tm=D.materials['灯管亮着'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'];t0=tm.default_value
keys=[(1,1)]
for t in(2.02,5.7,8.75):
    q=int(F(t));keys+=[(q,1),(q+1,.4),(q+3,.9),(q+4,.5),(q+6,1)]
for q,v in keys:L_.energy=e0*v;L_.keyframe_insert('energy',frame=q);tm.default_value=t0*v;tm.keyframe_insert('default_value',frame=q)
K.interp(L_,'CONSTANT');K.interp(D.materials['灯管亮着'].node_tree,'CONSTANT')

tea=D.objects['桌沿水滴'].data.materials[0]
for j,(x,ph,per) in enumerate(((-.38,.1,.62),(.66,.35,.81),(.12,.2,1.1))):
    vs=[(.0042*math.sin(math.pi*a/6)*math.cos(math.tau*b/10),.0042*math.sin(math.pi*a/6)*math.sin(math.tau*b/10),.0065*math.cos(math.pi*a/6)) for a in range(7) for b in range(10)]
    d=K.mesh(f'滴{j}',vs,[(a*10+b,a*10+(b+1)%10,(a+1)*10+(b+1)%10,(a+1)*10+b) for a in range(6) for b in range(10)],tea,True);t=ph
    while t<11:
        for u in(0,.12,.24,.36):d.location=(x,9.735,.70-4.9*u*u);d.keyframe_insert('location',frame=F(t+u))
        d.hide_render=False;d.keyframe_insert('hide_render',frame=int(F(t)));d.hide_render=True;d.keyframe_insert('hide_render',frame=int(F(t+.36))+1);t+=per
K.steam('茶气',(.10,10.16,.745),h=.26,r=.06,density=4,frames=N,seed=3)

from props import redmi as RM
ph=D.objects['翁老板的手机_屏'];bx=[ph.matrix_world@Vector(q) for q in ph.bound_box];ce=sum(bx,Vector())/8;zr=ph.matrix_world.to_euler().z;X.hide('翁老板的手机','翁老板的手机_屏')
pe=RM.build((ce.x,ce.y,.7352),zr,kind='weng',state='off');bpy.context.view_layer.update();pc,pn=RM.point(pe,.5,.26)
c=D.curves.new('手机时间','FONT');c.body='1:54';c.font=T.font('NotoSansSC-Regular.otf');c.size=.021;c.align_x='CENTER';c.align_y='CENTER';tm2=K.mat('手机时间',(1,1,1),emit=1);c.materials.append(tm2)
o=D.objects.new('手机时间',c);S.collection.objects.link(o);o.location=pc+pn*.0006;o.rotation_euler=(Matrix.Rotation(zr,3,'Z')).to_euler()
for q,v in((1,1),(36,1),(44,.25),(62,.25),(64,0)):
    j=tm2.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'];j.default_value=2.2*v;j.keyframe_insert('default_value',frame=q)
K.vis(o,[(1,True),(64,False)])

T._W=type('W',(dict,),{'__contains__':lambda s,k:True,'__getitem__':lambda s,k:1.})()
T.speak('翁老板','你要我报警？',start=5,dur=49,light=False)
T.speak('翁老板','你看看我这间屋子！',start=61,dur=66,light=False)
T.speak('他','不用您报，我来报。',start=259,dur=66,light=False)
T.note('账本\n洗钱罪，一项最高判20年',at=(2.52,6.30,1.0),to=(2.58,6.36,.905),start=int(F(5.5)),end=int(F(8.2)))
PH=(-.085,10.29,.745)
Q.finish(cam,[(1,PH),(F(.5),PH),(F(1.2),(1.17,9.2,1.05)),(F(2.1),(1.2,9.33,.98)),(F(2.8),(2.7,11.0,.5)),(F(3.6),(2.95,11.05,.48)),(F(4.1),(3.3,9.95,.4)),(F(4.6),(3.4,8.7,.44)),(F(5.2),(2.6,6.4,.93)),(F(8.0),(2.56,6.28,.92)),(F(8.4),(1.2,7.0,.6)),(F(8.8),tuple(MZ)),(N,tuple(MZ))],N,keys=['日光灯光.003','漏光'],depth=.26)
T.finish(cam)
