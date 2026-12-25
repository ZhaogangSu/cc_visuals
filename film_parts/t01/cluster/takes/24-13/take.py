
import os,sys; H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[os.path.dirname(H),os.path.join(H,'..','..','lib')]
import bpy,math,random
sys.path.append(os.path.join(H,'..','..','parts'))
import lib24 as K, text3d as T, look, cash, counter, steeldoor, basement_dress, tea24
from mathutils import Vector as V, Matrix, Euler, noise
from bpy_extras.object_utils import world_to_camera_view as wv
O=bpy.data.objects; F=K.F; rad=math.radians; R=random.Random(1313); S=bpy.context.scene
t=K.Take('24-13',ev=1.0); t.subs()
def link(o,p=None): S.collection.objects.link(o); o.parent=p; return o
def mesh(n,vs,fs,m,p=None,smooth=True):
    me=bpy.data.meshes.new(n); me.from_pydata(vs,[],fs); me.materials.append(m)
    if smooth: me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    return link(bpy.data.objects.new(n,me),p)
def cyl(n,r,h,m,loc,axis='Z',p=None,seg=32,bev=.0012):
    q={'Z':Matrix(),'Y':Matrix.Rotation(rad(90),4,'X'),'X':Matrix.Rotation(rad(90),4,'Y')}[axis]
    vs=[q@V((r*math.cos(a*math.tau/seg),r*math.sin(a*math.tau/seg),z)) for z in(-h/2,h/2) for a in range(seg)]
    o=mesh(n,vs,[(i,(i+1)%seg,seg+(i+1)%seg,seg+i) for i in range(seg)]+[tuple(range(seg))[::-1],tuple(range(seg,2*seg))],m,p); o.location=loc
    b=o.modifiers.new('B','BEVEL'); b.width=bev; b.segments=3; b.limit_method='ANGLE'; o.modifiers.new('W','WEIGHTED_NORMAL'); return o

IRON=bpy.data.materials['旧钢梁']

D=steeldoor.fit(swing='out'); EYE0=V((1.680,-1.78,1.235))
TH0=23.
steeldoor.pose(D,TH0); HIT=steeldoor.open(D,2,F(1.75),77); aim=D['edge']; steeldoor.led(D,[(1,1)]); print('INFO 门撞墙',HIT)

K.show('点钞机1','点钞机2','点钞机3','点钞机4','凳子_客1','凳子_客2','翁老板的手机',vis=False)
X=tea24.table(bowl=False)
K.show('plastic_crate_02.060','plastic_crate_02.062','plastic_crate_02.064','plastic_crate_02.040','plastic_crate_02.058','plastic_broom','dustpan','hand_truck','凳子_数钱的',vis=False)
C=V((1.80,2.25,0))
for n,dx,dy,z,rz in(('plastic_crate_02.010',.02,.02,0,4),('plastic_crate_02.018',-.015,.01,.236,-3),('plastic_crate_02.054',0,0,.472,7)):
    o=O[n]; o.rotation_mode='XYZ'; o.location=(C.x+dx,C.y+dy,z); o.rotation_euler=(0,0,rad(rz))
for n,x,y,z,rz in(('plastic_crate_02.014',1.04,2.69,0,-8),('plastic_crate_02.050',1.02,2.67,.236,5),('plastic_crate_02.012',1.22,4.25,0,88),('plastic_crate_02.028',1.24,4.28,.236,94),('plastic_crate_02.052',1.86,4.9,0,2),('plastic_crate_02.030',1.30,1.02,0,97)):
    o=O[n]; o.rotation_mode='XYZ'; o.location=(x,y,z); o.rotation_euler=(0,0,rad(rz))
bag=O['垃圾袋2']; bag.rotation_mode='XYZ'; bag.location=(1.04,2.66,.44); bag.rotation_euler=(rad(6),rad(4),rad(140)); bag.scale=(.92,.92,.98)
b3=O['垃圾袋4']; b3.rotation_mode='XYZ'; b3.location=(.30,2.15,0)

MV=V((4.66,.42,0)); bpy.context.view_layer.update(); MX,MY=2.27,3.36
for o in list(bpy.data.collections['06_案板上的钱'].objects)+list(bpy.data.collections['08_案板上杂物'].objects)+[O['不锈钢案板1']]:
    w=o.matrix_world.translation
    if o.parent or not(-2.75<w.x<-.75 and 2.6<w.y<3.5): continue
    o.location+=MV
    if o.location.z>.86 and abs(o.location.x-MX)<.215 and -.30<o.location.y-MY<.19 and o.type=='MESH' and '案板' not in o.name: o.hide_render=True
m1=counter.build(seed=1,note='3号机'); m1.location=(MX,MY,.8815); m1.rotation_euler.z=rad(-10); counter.run(m1,end=t.n,count0=412)
m2=counter.build(seed=4,stickers=(1,3)); m2.location=(MX+.44,MY+.05,.8815); m2.rotation_euler.z=rad(9); counter.run(m2,end=t.n)
for o in list(O):
    if o.name.startswith(('钱捆','散张')) and not o.parent and .87<o.location.z<1.3 and abs(o.location.x-MX-.44)<.22 and abs(o.location.y-MY)<.22: o.hide_render=True

KD=[(k,i) for k,i in cash.POOL]; W8=list(cash.PW); BM=[]
for k,i in KD: q=cash.bundle(k,i,lod=0); BM.append(q.data); bpy.data.objects.remove(q)
SH=[]
for i in range(3): q=cash.note(seed=20+i); SH.append(q.data); bpy.data.objects.remove(q)
for o in list(O):
    if o.name.startswith(('钱捆','地上的钱','地上那捆')) and o.type=='MESH': o.data=R.choices(BM,W8)[0]
    elif o.name.startswith('散张') and o.type=='MESH': o.data=R.choice(SH)
def fill(n,shape,seed,**k):
    c=O[n]
    for q in c.children_recursive:
        if q.name.startswith(('钱捆','散张')): q.hide_render=True
    p=cash.pile(shape,seed,**k); p.parent=c; p.location=(0,0,.0085); return p
top=O['plastic_crate_02.054']; HP=fill('plastic_crate_02.054','筐冒尖',0,lod=1,notes=5,leaves=4,mud=14); TOP=top.location.z+.0085+HP['top']; print('INFO 筐顶',round(TOP,3))
fill('plastic_crate_02.050','筐满',1); fill('plastic_crate_02.028','筐满',2,notes=3); fill('plastic_crate_02.052','筐冒尖',1)
for nm,x,y,rz in(('码放',MX-.02+.78,MY+.02,4),('码放小',MX+1.02,MY-.12,-12)):
    p=cash.pile(nm,0); p.location=(x,y,.8815); p.rotation_euler.z=rad(rz)
for i,(x,y,rz,kd) in enumerate(((MX-.16,MY-.235,24,'旧'),(MX+.02,MY-.265,-9,'旧双筋'),(MX+.19,MY-.245,14,'便条'),(MX+.24,MY-.10,82,'散开'))): q=cash.bundle(kd,i,lod=1); q.location=(x,y,.8818); q.rotation_euler.z=rad(rz)
rb=cash.rubber(9,area=(.5,.12),seed=2); rb.location=(MX+.05,MY-.27,.8818)
bpy.context.view_layer.update()

def prop(*a,**k):
    try: return K.prop(*a,**k)
    except Exception as e: print('INFO 没有道具',a[0],e)

mo=V((MX-.02,MY-.165,.995)); LAND=[]
for i,(s0,d,e,fl) in enumerate(((1.45,1.1,(MX-.13,MY-.31),.8825),(2.0,1.45,(1.93,2.74),.002),(2.35,1.05,(MX+.12,MY-.33),.8830),(2.7,1.5,(2.10,2.60),.002),(2.95,1.5,(C.x+.15,C.y+.13),TOP-.012),(4.1,1.4,(1.97,2.80),.003))):
    q=cash.note(seed=i); q.location=mo+V((.01*i%.03,0,.002*i)); q.rotation_mode='XYZ'; q.rotation_euler=(rad(-28),0,rad(-10+R.uniform(-14,14)))
    L_=cash.flutter(q,F(s0),F(s0+d),end=e,floor=fl,seed=i,out=(R.uniform(-.35,.05),-.75,.55)); LAND.append((round(s0,2),round(s0+d,2)))
    q.hide_render=True; q.keyframe_insert('hide_render',frame=F(s0)-1); q.hide_render=False; q.keyframe_insert('hide_render',frame=F(s0))
print('INFO 票子',LAND)

off=bpy.data.materials['灯管坏']
for o in list(O):
    if o.name.startswith('灯管') and not o.name.startswith('灯管端') and o.parent and o.parent.name!='日光灯3':
        for sl in o.material_slots: sl.link='OBJECT'; sl.material=off
    if o.type=='LIGHT' and o.name not in('日光灯光.003','楼梯口灯') and o!=X['warm'] and '门红灯' not in o.name and o.name!='led_light' and not o.name.startswith('glow'): o.data.energy=0; o.hide_render=True
L3=O['日光灯3']; L3.rotation_mode='XYZ'; L3.location=(2.42,3.92,2.02); key=O['日光灯光.003']; key.data.energy=120; key.data.color=(.80,1,.93); key.visible_camera=False
for c in L3.children:
    if c.name.startswith('灯管') and '端' not in c.name:
        m=bpy.data.materials['灯管亮'].copy(); m.name='灯管亮_屏'; c.material_slots[0].link='OBJECT'; c.material_slots[0].material=m
for dx in(-.5,.5): K.box('吊链',(.003,.003,.42),IRON,(dx,0,.21),parent=L3,bev=0)
for f in range(1,t.n+1,3):
    s=(f-1)/30; a=K.smooth(.7,2.0,s)*math.exp(-max(0,s-2.0)*.16); L3.rotation_euler=(rad(2.6*a*math.sin((s-.7)*2.5)),rad(.5*a*math.sin(s*1.9)),rad(4)); L3.keyframe_insert('rotation_euler',frame=f)
st=O['楼梯口灯']; st.data.color=(1,.62,.30); st.data.shadow_soft_size=.05
K.key(st.data,'energy',[1,F(.25),F(.9),F(3)],[0,.6,3.2,3.2])
S.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.0
for f_,e_ in((1,1.7),(F(.9),1.3),(F(2.0),1.0)): S.view_settings.exposure=e_; S.keyframe_insert('view_settings.exposure',frame=f_)

DR=basement_dress.dress(curtain=dict(loc=(2.05,5.75),w=1.15,rz=.04))
for i,q in enumerate(DR['curtain']):
    for f in range(1,t.n+1,4): s=(f-1)/30; e=K.smooth(1.3,2.6,s)*math.exp(-max(0,s-2.6)*.35); q.rotation_euler.x=rad(3.2*e*math.sin((s-1.3)*2.9-i*.35)+.3*math.sin(s*1.1+i)); q.keyframe_insert('rotation_euler',frame=f)

E=V((1.700,1.00,1.115))
TEA=X['warm'].matrix_world.translation.copy(); tea=V((TEA.x,TEA.y,.86)); print('INFO 茶灯',TEA)
e1=E+V((-.005,.03,0)); d1=(tea-e1); slide=e1+d1.normalized()*1.35
t.cam([(0,EYE0,(1.640,-.25,1.185),62,4),(.7,(1.680,-1.74,1.228),(1.680,-.25,1.165),62,4),(1.35,(1.683,-1.56,1.215),(1.79,2.25,.86),62,4),(2.4,(1.70,-.72,1.18),(1.89,2.45,.80),62,4),(3.6,(1.705,.42,1.13),(1.81,2.22,.745),62,4),(4.7,(1.700,.90,1.115),(1.79,2.22,.735),62,4),(5.35,E,(1.76,2.22,.76),62,4),(6.35,e1,V((slide.x+.09,slide.y,.985)),62,4),(6.5,e1+V((0,.004,0)),V((slide.x+.09,slide.y,.985)),62,4)],shake=.35)
mach=V((MX,MY-.14,.99)); crate=V((C.x-.02,C.y-.05,TOP-.03)); leafp=V((C.x-.03,C.y-.03,TOP-.01))
for q in O['plastic_crate_02.054'].children_recursive:
    if q.name.startswith('plastic_crate'): q.data=q.data.copy(); b=q.modifiers.new('B','BEVEL'); b.width=.0009; b.segments=2; b.limit_method='ANGLE'; b.angle_limit=rad(32)

vp=[]
for f in range(1,t.n+1,8): S.frame_set(f); vp.append((t.camera.matrix_world.normalized().inverted(),t.camera.data.lens/36))
def seen(o):
    p=o.matrix_world.translation
    for M,k in vp:
        q=M@p; z=-q.z
        if z>-.45 and abs(q.x)*k<.5*max(z,0)+.62 and abs(q.y)*k<.29*max(z,0)+.62: return True
S.frame_set(1); hid=0
for o in list(S.objects):
    if o.type=='MESH' and not o.hide_render and o.name.startswith(('钱捆','散张','plastic_crate','大白菜','白菜','纸箱','地上')) and not o.animation_data and not seen(o): o.hide_render=True; hid+=1
print('INFO 没进过画面、藏掉',hid)
w=O['楼梯左墙']; w.data=w.data.copy(); m=w.data.materials[0].copy(); w.data.materials[0]=m
m.node_tree.nodes['Mapping'].inputs['Scale'].default_value=(1.15,)*3; uv=w.data.uv_layers[0].data
for p in w.data.polygons:
    for li in p.loop_indices: q=w.matrix_world@w.data.vertices[w.data.loops[li].vertex_index].co; uv[li].uv=(q.y,q.z) if abs(p.normal.x)>.5 else (q.x,q.z)
look.wear(1.0,skip=('水珠','猫眼'))
look.haze(.011,box=((-4,-.05,0),(4,12.5,2.42)))
look.camera(t.camera,focus=[(1,aim),(F(.65),aim),(F(1.25),crate),(F(1.9),crate),(F(2.45),mach),(F(2.85),mach),(F(3.45),leafp),(F(5.3),leafp),(F(6.1),tea),(t.n,tea)],depth=.20,frames=(1,t.n))
K.T.finish(t.camera)
