
import sys,os;sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../lib'))
from kit21 import *
from mathutils import Matrix
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import text3d as T,dress_cem21 as DC,look,cem_props as CP
import numpy as np
N=270;LAND=175
setup(N,.36)

sun=D.objects['太阳']
def sunq(turn,el):
    a=math.atan2(.7835,.4896)+math.radians(turn);e=math.radians(el);return Vector((math.cos(a)*math.cos(e),math.sin(a)*math.cos(e),-math.sin(e))).to_track_quat('-Z','Y')
sun.rotation_mode='QUATERNION';sun.rotation_quaternion=sunq(-47,15)
sun.data.color=(1,.82,.60);sun.data.energy*=1.5
for n in('灌木_184','树_01'):D.objects[n].visible_shadow=False
nt=S.world.node_tree;bg=nt.nodes['Background'];bg.inputs['Strength'].default_value=.29;hs=nt.nodes.new('ShaderNodeHueSaturation');hs.inputs['Saturation'].default_value=.72
nt.links.new(nt.nodes['Environment Texture'].outputs[0],hs.inputs['Color']);nt.links.new(hs.outputs[0],bg.inputs['Color'])
look.lowkey(key=['太阳'],fill=.1)
bpy.context.view_layer.update()

G=D.objects['升降架_控制'];Q=[(1,.085),(55,.185),(110,.305),(150,.395),(LAND,.450)]
def q(f):return lerp(Q,f) if f<LAND else Q[-1][1]
for f in range(1,N+1):G['降']=float(q(f));G.keyframe_insert('["降"]',frame=f)
def lid(f):return -2.07*q(f)

P=[(1,(1.86,-4.62,.70)),(50,(1.84,-4.60,.62)),(105,(1.77,-4.57,.56)),(150,(1.70,-4.52,.54)),(LAND,(1.65,-4.46,.535)),(N,(1.27,-3.62,.515))]
A=[(1,(.70,-2.7,.72)),(45,(.67,-2.6,.67)),(105,(.06,-.8,.56)),(150,(.06,-.14,.52)),(LAND,(.06,-.14,.52)),(N,(.135,-.14,.515))]
cam=camera(N,P,A,lens=[(1,72),(40,70),(95,63),(LAND,66),(N,96)],fstop=4,shake=.35,seed=7)

D.objects['架_尼龙带'].hide_render=True;nyl=D.materials['尼龙带']
def box(n,s,m,par=None):
    me=D.meshes.new(n);x,y,z=(k/2 for k in s);v=[(i*x,j*y,k*z-z) for i in(-1,1) for j in(-1,1) for k in(-1,1)]
    me.from_pydata(v,[],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]);me.materials.append(m);o=D.objects.new(n,me);S.collection.objects.link(o);o.parent=par;return o
E=D.objects['接口_棺材']
for y in(-2.70,-1.24):
    b=box('带_底',(1.0,.05,.004),nyl,E);b.location=(0,y+1.97,.0)
    for x in(.115,1.165):
        o=box('带_垂',(.004,.05,1),nyl);o.location=(x,y,.235)
        for f in range(1,LAND+1):o.scale.z=.07-lid(f);o.keyframe_insert('scale',index=2,frame=f)
        for f in range(LAND,N+1,2):t=(f-LAND)/30;o.rotation_euler=(.085*math.exp(-t*2.6)*math.sin(t*15),(.05 if x>.6 else -.05)*(1-math.exp(-t*7)),0);o.keyframe_insert('rotation_euler',frame=f)

for n in('大漆_朱红','大漆_朱红_寿字'):
    for x in D.materials[n].node_tree.nodes:
        if x.type=='BUMP':
            k=x.inputs['Strength']
            if k.is_linked:x.inputs['Distance'].default_value*=.5
            else:k.default_value*=.5
CP.polish();CP.rig_wear();CP.wreath();CP.flame(N,hit=LAND)

for n,ph in(('树_01',0),('灌木_184',2)):
    o=D.objects[n];e0=o.rotation_euler.copy()
    for f in range(1,N+1,4):t=f/30;o.rotation_euler=(e0.x+.006*math.sin(t*1.5+ph)+.003*math.sin(t*3.3),e0.y+.005*math.sin(t*1.2+ph*2),e0.z);o.keyframe_insert('rotation_euler',frame=f)

wd=D.materials.new('林影');wd.use_nodes=True;n_=wd.node_tree.nodes;l_=wd.node_tree.links;b=n_['Principled BSDF'];b.inputs['Base Color'].default_value=(.030,.020,.016,1);b.inputs['Roughness'].default_value=1;b.inputs['Specular IOR Level'].default_value=0
tc=n_.new('ShaderNodeNewGeometry');mp=n_.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(1.6,1,.28);l_.new(tc.outputs['Position'],mp.inputs[0]);nz=n_.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=1.3;nz.inputs['Detail'].default_value=7;l_.new(mp.outputs[0],nz.inputs['Vector'])
sx=n_.new('ShaderNodeSeparateXYZ');l_.new(tc.outputs['Position'],sx.inputs[0]);zz=n_.new('ShaderNodeMapRange');l_.new(sx.outputs[2],zz.inputs[0])
for i,v in enumerate((1.8,4.0,.95,-.15)):zz.inputs[i+1].default_value=v
ad=n_.new('ShaderNodeMath');ad.operation='ADD';l_.new(nz.outputs[0],ad.inputs[0]);l_.new(zz.outputs[0],ad.inputs[1]);st=n_.new('ShaderNodeMapRange');l_.new(ad.outputs[0],st.inputs[0]);st.inputs[1].default_value=.80;st.inputs[2].default_value=.98;l_.new(st.outputs[0],b.inputs['Alpha'])
me=D.meshes.new('林影');me.from_pydata([(-4,7,-.2),(12,7,-.2),(12,7,4.2),(-4,7,4.2),(1.34,-3.5,.27),(9,-3.5,.27),(9,7,.27),(1.34,7,.27)],[],[(0,1,2,3),(4,5,6,7)])
for k in('visible_camera','visible_diffuse','visible_shadow','visible_transmission','visible_volume_scatter'):setattr(o,k,False)

DC.real_snow()
DC.graveside(leaves=((-.95,-3.95),(-1.55,-2.55),(-.62,-.72),(-1.9,-1.15),(-.15,-4.35),(-.42,-1.5),(-.38,-.52),(.35,-.36),(-.75,-2.0)))
g=np.random.default_rng(77)
def clods(name,n,m,R0,R1,z=.0):
    P_=[];R_=[]
    while len(P_)<n:
        x,y=g.uniform(-.75,1.75),g.uniform(-4.1,-.24);d=max(-.31-x,x-1.61,-3.78-y,y+.44)
        if d<-.30 or d>.33 or g.random()<max(0,d)*2.2:continue
        inn=-.04<x<1.32 and -3.52<y<-.49
        if inn:continue
        P_.append((x,y,(.072 if d<0 else float(DC.snow_z(x,y))+.006)));R_.append(R0+(R1-R0)*g.random()**3.5)
    return DC._grains(name,np.array(P_),np.array(R_),g,D.materials[m])
clods('泥块',900,'泥土',.002,.020);clods('冰碴',520,'雪',.002,.014)

CP.roses(seed=15)
E=D.objects['接口_棺材']

wm=D.materials.new('漆上水珠');wm.use_nodes=True;b=wm.node_tree.nodes['Principled BSDF'].inputs;b['Transmission Weight'].default_value=1;b['Roughness'].default_value=0;b['IOR'].default_value=1.33;b['Base Color'].default_value=(1,1,1,1)
S.frame_set(1);bpy.context.view_layer.update();dg=C.evaluated_depsgraph_get();cof=D.objects['COFFIN'];ci=cof.matrix_world.inverted();r=random.Random(8)
import bmesh
bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=2,radius=1);tv=np.array([v.co[:] for v in bm.verts]);tf=np.array([[v.index for v in f.verts] for f in bm.faces]);bm.free();BV=[];BF=[];parts=[D.objects[n].evaluated_get(dg) for n in('寿板_盖','寿板_右帮','寿板_前挡_寿字')]
def hit(o,d):
    best=None
    for p in parts:
        I=p.matrix_world.inverted();h=p.ray_cast(I@o,(I.to_3x3()@d).normalized())
        if h[0]:
            w=p.matrix_world@h[1];t=(w-o).length
            if best is None or t<best[0]:best=(t,w,(p.matrix_world.to_3x3()@h[2]).normalized())
    return best
cl=[(r.uniform(-.36,.38),r.uniform(-1.1,.7)) for _ in range(46)]
for i in range(480):
    if i%7<5:
        c=r.choice(cl);x,y=c[0]+r.gauss(0,.05),c[1]+r.gauss(0,.07);h=hit(cof.matrix_world@Vector((x,y,2)),Vector((0,0,-1)))
    elif i%7==5:h=hit(cof.matrix_world@Vector((1.5,r.uniform(-1.1,.6),.45+.45*r.random()**.6)),Vector((-1,0,0)))
    else:h=hit(cof.matrix_world@Vector((r.uniform(-.33,.33),-2,r.uniform(.3,.95))),Vector((0,1,0)))
    if not h:continue
    R=.0005+.0016*r.random()**3;M=ci@Matrix.Translation(h[1])@h[2].to_track_quat('Z','Y').to_matrix().to_4x4()@Matrix.Diagonal((R*r.uniform(.85,1.2),R*r.uniform(.85,1.2),R*.55,1))
    m_=np.array(M);BF.append(tf+len(BV)*len(tv));BV.append(tv@m_[:3,:3].T+m_[:3,3])
me=D.meshes.new('水珠');me.from_pydata(np.concatenate(BV).tolist(),[],np.concatenate(BF).tolist());me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));me.materials.append(wm);o=D.objects.new('水珠',me);S.collection.objects.link(o);o.parent=cof

DC.branch_shadow(start=(-.72,-.14,.80),end=(-.02,-.14,.66),dist=2.4,leaves=0)

import bmesh
sm=D.materials.new('雪粉');sm.use_nodes=True;b=sm.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(.95,.97,1,1);b.inputs['Emission Color'].default_value=(1,.97,.92,1);b.inputs['Emission Strength'].default_value=.3
def dust(k,n,sx,sr):
    bm=bmesh.new();g=random.Random(k)
    for _ in range(n):bmesh.ops.create_icosphere(bm,subdivisions=1,radius=g.choice((.0006,.0008,.0011,.0016)),matrix=Matrix.Translation((g.gauss(0,sx),g.gauss(0,.012),g.gauss(0,sr))))
    me=D.meshes.new('雪粉');bm.to_mesh(me);bm.free();me.materials.append(sm);return me
DU=[dust(k,60,.045,.018) for k in range(5)];r=random.Random(9)
def fall(f0,x,z,life,vx,k):
    o=D.objects.new('雪粉',DU[k%5]);S.collection.objects.link(o);o.visible_shadow=False
    for i in range(9):
        u=i/8;t=life/30*u;o.location=(x+vx*t+.03*t*t,-.150-.03*t,z-min(1.1*t*t,.62*t));s=.5+1.6*u;o.scale=(s,1+1.5*u,s*(1+1.2*u));o.keyframe_insert('location',frame=f0+life*u);o.keyframe_insert('scale',frame=f0+life*u)
    for f,h in((1,True),(int(f0),False),(int(f0+life),True)):o.hide_render=h;o.keyframe_insert('hide_render',frame=f)
for i in range(13):fall(LAND+r.uniform(0,7),.30+r.gauss(0,.05),r.uniform(1.0,1.03),r.uniform(20,30),r.uniform(.05,.14),i)

DC.snow_sparkle(near=[(.1,-4.0),(-.6,-1.6),(-.6,-.6)])
look.wear(1.0,skip=('HERO','ROSE','PETAL','大漆','金箔','杉木','玫瑰','针叶','柏叶','草皮'))
look.haze(.0026,box=((-60,-3.2,-1),(40,90,12)),color=(.90,.94,1))
W=lambda x,y,z,f:(.64+x,-1.97+y,.17+z+lid(f))
look.camera(cam,focus=[(1,W(.10,-.95,1.0,1)),(82,W(.10,-.9,.98,82)),(118,(-.22,-.14,.55)),(N,(-.22,-.14,.55))],depth=.13,frames=(1,N))
T.speak('Rosalie','只有他们两个人了。',en='Just the two of them.',start=195,dur=66)
T.finish(cam)
