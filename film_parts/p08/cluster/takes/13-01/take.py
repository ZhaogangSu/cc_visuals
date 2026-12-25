
import bpy,sys,os,math,random
ROOT=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..')); sys.path.insert(0,os.path.join(ROOT,'lib'))
import s12kit as K, text3d as T, s13kit as X
from mathutils import Vector,Matrix
D=bpy.data; N=360; S=K.start(N); X.state(box_open=False); X.clock(1,53,20,frames=N); r=random.Random(1301)
sys.path.insert(0,os.path.join(ROOT,'lib','props')); import teaware as TW; TW.dress()

def slide(o,p0,p1,a0,a1,f1):
    """render script"""
    o.rotation_mode='XYZ'
    for f in range(1,f1+1,2):
        u=min(1,(f-1)/(f1-1)); e=1-(1-u)**2; o.location=[p0[i]+(p1[i]-p0[i])*e for i in range(3)]; o.rotation_euler=(0,.006*math.sin(f*2.1)*(1-u),a0+(a1-a0)*e)
        o.keyframe_insert('location',frame=f); o.keyframe_insert('rotation_euler',frame=f)
    o.location=p1; o.rotation_euler=(0,0,a1); o.keyframe_insert('location',frame=f1); o.keyframe_insert('rotation_euler',frame=f1)
c1,c2=D.objects['可搬开的白菜筐'],D.objects['可搬开的白菜筐.001']
A0,A1=(-2.45,10.78,0),(-1.62,10.36,0); B0,B1=(-2.35,11.42,0),(-1.72,11.5,0)
slide(c1,A0,A1,1.2,1.75,44); slide(c2,B0,B1,1.6,1.42,26)

roll=max((q for q in c1.children_recursive if q.type=='MESH' and '大白菜' in q.name),key=lambda q:q.matrix_world.translation.z-.6*q.matrix_world.translation.x)
roll.parent=None; roll.rotation_mode='XYZ'
P=[(20,(-2.05,10.55,.21),(0,0,.4)),(27,(-2.10,10.68,.24),(.3,-.5,.5)),(36,(-2.19,10.83,.10),(.8,-2.2,.7)),(41,(-2.22,10.87,.125),(1.,-2.9,.8)),(47,(-2.25,10.91,.095),(1.1,-3.6,.9)),(70,(-2.33,10.96,.09),(1.2,-5.1,1.5)),(100,(-2.36,10.98,.09),(1.2,-5.5,1.9)),(130,(-2.355,10.978,.09),(1.2,-5.42,1.97))]
for f,p,a in [(1,(0,0,0),(0,0,0))]+P:
    if f==1:
        continue
    roll.location=p; roll.rotation_euler=a; roll.keyframe_insert('location',frame=f); roll.keyframe_insert('rotation_euler',frame=f)
for f in range(1,20,2):
    u=(f-1)/43; e=1-(1-u)**2; roll.location=(A0[0]+(A1[0]-A0[0])*e-.05,A0[1]+(A1[1]-A0[1])*e+.1,.21); roll.rotation_euler=(0,0,.35); roll.keyframe_insert('location',frame=f); roll.keyframe_insert('rotation_euler',frame=f)

wet=D.materials.new('拖痕'); wet.use_nodes=True; t=wet.node_tree; p=t.nodes['Principled BSDF'].inputs; p['Base Color'].default_value=(.045,.043,.04,1); p['Roughness'].default_value=.07; p['Coat Weight'].default_value=.4
g=t.nodes.new; uv=g('ShaderNodeUVMap'); uv.uv_map='UVMap'; mp=g('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(9,26,1); nz=g('ShaderNodeTexNoise'); nz.inputs['Detail'].default_value=6; mr=g('ShaderNodeMapRange'); mr.inputs[1].default_value=.40; mr.inputs[2].default_value=.62; mr.inputs[4].default_value=.85
t.links.new(uv.outputs[0],mp.inputs[0]); t.links.new(mp.outputs[0],nz.inputs['Vector']); t.links.new(nz.outputs[0],mr.inputs[0]); eu=g('ShaderNodeUVMap'); eu.uv_map='边'; sx=g('ShaderNodeSeparateXYZ'); t.links.new(eu.outputs[0],sx.inputs[0])

pp=g('ShaderNodeMath'); pp.operation='PINGPONG'; pp.inputs[1].default_value=.5; t.links.new(sx.outputs[1],pp.inputs[0]); er=g('ShaderNodeMapRange'); er.interpolation_type='SMOOTHSTEP'; er.inputs[1].default_value=.0; er.inputs[2].default_value=.45; er.inputs[4].default_value=.55; t.links.new(pp.outputs[0],er.inputs[0])
mu=g('ShaderNodeMath'); mu.operation='MULTIPLY'; t.links.new(mr.outputs[0],mu.inputs[0]); t.links.new(er.outputs[0],mu.inputs[1]); t.links.new(mu.outputs[0],p['Alpha'])
def streak(a,b,w,seg,f1,k):
    a,b=Vector(a),Vector(b); d=(b-a); n=Vector((-d.y,d.x,0)).normalized()
    for i in range(seg):
        u,v=i/seg,(i+1)/seg; me=D.meshes.new('拖痕'); q=[a+d*u-n*w,a+d*v-n*w,a+d*v+n*w,a+d*u+n*w]; me.from_pydata([(x.x,x.y,.0022+.0002*k) for x in q],[],[(0,1,2,3)]); me.uv_layers.new(name='UVMap')
        for l,c in zip(me.uv_layers[0].data,((u,0),(v,0),(v,w),(u,w))): l.uv=(c[0]*d.length*.12+k,c[1]+k)
        ed=me.uv_layers.new(name='边')
        for l,c in zip(ed.data,((u,0),(v,0),(v,1),(u,1))): l.uv=c
        o=D.objects.new('拖痕',me); S.collection.objects.link(o); me.materials.append(wet)
        e=1-(1-min(1,max(0,(u-.45)/.55)))**.5; f=1+e*(f1-1)
        if f>2: K.vis(o,[(0,False),(int(f)+3,True)])
for k,(off,w) in enumerate(((-.17,.022),(.17,.03),(.02,.012))):
    n=Vector((.45,.89,0)); streak(Vector((-3.38,11.2,0))+n*off,Vector(A1)+n*off,w,26,44,k)
    streak((-3.38,11.42+off,0),(B1[0],B1[1]+off,0),w,22,26,k+3)
K.footprints([(-3.05,10.72,-70,'L'),(-2.75,10.98,-80,'R'),(-2.45,10.66,-95,'L'),(-2.2,11.02,-85,'R'),(-3.0,11.62,-60,'R'),(-1.35,11.05,-120,'L'),(-1.15,10.75,-150,'R'),(-1.25,9.95,-175,'L'),(-1.02,9.55,-180,'R')],[-90+i for i in range(9)])

lid=D.objects['木箱盖']; bpy.context.view_layer.update(); mw=lid.matrix_world.to_3x3().normalized(); lid.parent=None; lid.rotation_mode='QUATERNION'; lid.scale=(1,1,1)
for f in range(1,N+1,2):
    a=.16+(.20*math.exp(-(f-1)/12)*abs(math.cos((f-1)*.30)) if f<70 else 0)
    M=Matrix.Rotation(math.pi/2-a,3,'Y')@mw; lid.rotation_quaternion=M.to_quaternion(); lid.location=(-3.995+.012+math.sin(a)*.19,11.12,.012+math.cos(a)*.19)
    if f<72: lid.keyframe_insert('location',frame=f); lid.keyframe_insert('rotation_quaternion',frame=f)

dm=K.mat('浮灰',(.8,.78,.7),.9); bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=.0005); base=bpy.context.object; base.data.materials.append(dm); base.location=(0,0,-5)
for i in range(130):
    o=D.objects.new('浮灰',base.data); S.collection.objects.link(o); x,y,z=r.uniform(-3.8,-2.2),r.uniform(10.3,11.9),r.uniform(.15,1.3); s=r.uniform(.5,1.5); o.scale=(s,s,s); vx,vy,vz=r.uniform(-.12,.2),r.uniform(-.15,.1),r.uniform(-.1,.16)
    for f in (1,120,240,360): o.location=(x+vx*f/120+r.uniform(-.03,.03),y+vy*f/120+r.uniform(-.03,.03),max(.03,z+vz*f/120)); o.keyframe_insert('location',frame=f)

K.footprints([(-.78,9.62,-100,'L'),(-.62,9.98,-85,'R'),(-.98,10.9,-95,'R'),(-.75,11.2,-90,'L')],[-60]*4,name='PRINT2')

import dress13 as Q, look
g=g_=Q.pistol((.42,9.98),.9); a0=.9; Q.floor(.75,spots=[(-1.55,11.05,.62),(-2.12,10.62,.34)]); Q.table(avoid=[(.42,9.98,.15),(.30,9.72,.16)]); Q.tube((1.78,10.85,1.50),rz=-.85,power=85); Q.warm(power=16)
for f in range(1,N+1,1 if N<200 else 2):
    u=max(0,(f-196)/62); w=2.6*math.exp(-u*3.2)-2.6*math.exp(-3.2*1.6) if u<1.6 else 0
    if f<196: w=2.6-2.6*math.exp(-3.2*1.6)
    g.rotation_euler.z=a0-w*.62; g.location.x=.42-.035*w/2.6; g.keyframe_insert('rotation_euler',index=2,frame=f); g.keyframe_insert('location',index=0,frame=f)
K.steam('盖碗热气',(.17,10.37,.795),h=.17,r=.034,density=10,frames=N,seed=3); K.steam('杯热气',(.55,9.94,.775),h=.11,r=.022,density=7,frames=N,seed=8)
X.hide('盖碗_盖',on=False)

Q.ring(.305,9.865,.031,5); Q.ring(.262,9.905,.024,9)
_sm=Q._m('撒掉的盐',(.78,.77,.74),.35)
for _i,(_x,_y,_r,_n) in enumerate(((.268,9.850,.016,620),(.285,9.862,.034,620),(.255,9.872,.060,380))):
    _V=[];_F=[];_R=random.Random(40+_i)
    for _ in range(_n):
        _a=_R.gauss(_x,_r*1.5);_b2=_R.gauss(_y,_r);_s=_R.uniform(.00028,.00062);_t=_R.random()*1.57;_c,_d=math.cos(_t)*_s,math.sin(_t)*_s;_k=len(_V)
        if (_a-.42)**2+(_b2-9.98)**2<.012: continue
        _V+=[(_a+_c,_b2+_d,Q.TOP+.0001),(_a-_d,_b2+_c,Q.TOP+.0001),(_a-_c,_b2-_d,Q.TOP+.0001),(_a+_d,_b2-_c,Q.TOP+.0001),(_a,_b2,Q.TOP+.0001+_s*1.1)]
        _F+=[(_k,_k+1,_k+4),(_k+1,_k+2,_k+4),(_k+2,_k+3,_k+4),(_k+3,_k,_k+4)]
    Q._obj('盐',_V,_F,_sm,smooth=False)
import stack13; stack13.build()

cam=K.camera(N,[(1,(-.62,9.05,.17),(-1.62,10.55,.16),40,(-1.6,10.4,.2)),(50,(-1.30,9.40,.17),(-2.45,10.6,.12),40,(-2.35,10.05,.1)),(92,(-2.30,10.25,.34),(-3.45,11.1,.14),42,(-3.3,11.0,.15)),
  (128,(-3.12,10.36,1.02),(-3.60,11.02,.07),44,(-3.58,11.0,.07)),(160,(-3.06,10.60,1.06),(-3.59,11.20,.07),48,(-3.58,11.15,.07)),(188,(-3.02,10.72,1.07),(-3.59,11.27,.07),50,(-3.58,11.22,.07))],shake=.7,fstop=2.8,seed=1301)

CUT=180
cam2=K.camera(N,[(CUT,(.14,9.22,1.03),(.38,10.02,.765),60,(.40,10.0,.75)),(246,(.24,9.23,1.01),(.385,10.01,.757),67,(.40,10.0,.75)),(304,(.36,9.24,.995),(.41,9.985,.752),75,(.42,9.98,.75)),(360,(.46,9.265,.98),(.42,9.985,.750),80,(.42,9.98,.75))],shake=.7,fstop=2.8,seed=1302)
for a_,b_ in((cam,cam2),(cam.data,cam2.data)):
    B_={(c.data_path,c.array_index):c for c in K.curves(b_)}
    for c in K.curves(a_):
        for k in c.keyframe_points:
            if k.co.x>=CUT: k.co.y=B_[c.data_path,c.array_index].evaluate(k.co.x)
        c.update()
S.camera=cam; D.objects.remove(cam2)
def hardcut(o):
    for c in K.curves(o):
        x,y=c.evaluate(CUT-1),c.evaluate(CUT)
        for f,v,i in((CUT-1,x,'CONSTANT'),(CUT-.5,y,'LINEAR'),(CUT,y,None)):
            k=c.keyframe_points.insert(f,v)
            if i: k.interpolation=i
        c.update()

Q.cabbage_bits([(-1.95,10.12,.21,2.3),(-2.18,10.50,.13,4.1),(-2.95,10.55,.15,.2),(-3.12,11.35,.16,2.0),(-1.75,9.72,.09,3.7),(-2.35,10.05,.14,1.7)],7)
Q.crumbs(700,(-3.2,9.3,-.6,11.6),Q._m('地上泥渣',(.045,.036,.026),.85),.0028,21,z=.0,flat=.8)

b=D.lights.new('箱上冷光','AREA'); b.shape='RECTANGLE'; b.size=1.1; b.size_y=.03; b.energy=30; b.color=(.86,1,.90); b.spread=2.2; bo=D.objects.new('箱上冷光',b); bpy.context.scene.collection.objects.link(bo); bo.location=(-2.55,12.15,1.55); bo.visible_camera=False
from mathutils import Vector as _V
bo.rotation_euler=(_V((-2.6,10.7,0))-bo.location).to_track_quat('-Z','Y').to_euler()

_w=D.materials['枪托木'].node_tree; _b=_w.nodes['Principled BSDF']; _i=_b.inputs['Base Color']; _c=_i.links[0].from_socket
_h=_w.nodes.new('ShaderNodeHueSaturation'); _h.inputs['Saturation'].default_value=.95; _h.inputs['Value'].default_value=.30; _w.links.new(_c,_h.inputs['Color']); _w.links.new(_h.outputs[0],_i)
for l in list(_b.inputs['Roughness'].links): _w.links.remove(l)
_b.inputs['Roughness'].default_value=.48; _b.inputs['Coat Weight'].default_value=0

_r=D.lights.new('神龛倒影','AREA'); _r.shape='RECTANGLE'; _r.size=.035; _r.size_y=.22; _r.energy=.5; _r.color=(1,.10,.03); _ro=D.objects.new('神龛倒影',_r); bpy.context.scene.collection.objects.link(_ro); _ro.location=(-3.0,12.2,.32); _ro.rotation_euler=_V((.52,-.85,-.05)).to_track_quat('-Z','Y').to_euler(); _ro.visible_camera=False

g2=D.lights.new('箱里光','AREA'); g2.shape='RECTANGLE'; g2.size=.9; g2.size_y=.04; g2.color=(.86,1,.90); g2.spread=.9; g2.energy=2.2; go=D.objects.new('箱里光',g2); bpy.context.scene.collection.objects.link(go); go.location=(-3.15,11.6,1.35); go.visible_camera=False; go.rotation_euler=(_V((-3.6,11.05,.05))-go.location).to_track_quat('-Z','Y').to_euler()
Q.warm(loc=(-1.05,11.9,.35),to=(-2.3,10.6,.1),power=4,color=(1,.22,.07),size=.08).name='箱边暖光'

T.speak('翁老板','我要 Anthony 的命。',start=232,dur=52,light=False)
T.speak('翁老板','天亮以前。',start=292,dur=38,light=False)

D.objects['账本2'].location.x+=.20

gl=D.lights.new('枪背光','AREA'); gl.shape='RECTANGLE'; gl.size=.55; gl.size_y=.07; gl.energy=5.; gl.color=(.86,.96,.93); go=D.objects.new('枪背光',gl); bpy.context.scene.collection.objects.link(go); go.visible_camera=False
from mathutils import Vector as V3
go.location=(.30,10.88,1.10); go.rotation_euler=(V3((.41,9.98,.76))-V3(go.location)).to_track_quat('-Z','Y').to_euler()
gc=D.collections.new('只照枪')
for o in [g_]+list(g_.children_recursive): gc.objects.link(o)
go.light_linking.receiver_collection=gc
FOC=[(1,(-1.6,10.4,.2)),(60,(-2.4,10.3,.1)),(110,(-3.45,11.0,.12)),(CUT-1,(-3.58,11.15,.09)),(CUT,(.40,9.99,.76)),(360,(.42,9.98,.75))]
Q.finish(cam,FOC,N,keys=['神龛倒影','箱边暖光','箱上冷光','箱里光','枪背光']); hardcut(cam); import look
for f in(CUT-1,CUT):
    S.frame_set(f); look.camera(cam,focus=FOC); [cam.data.dof.keyframe_insert(q,frame=f) for q in('focus_distance','aperture_fstop')]
K.interp(cam.data); hardcut(cam.data); S.frame_set(1)
T.finish(cam)
