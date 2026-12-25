"""render script"""
import sys,os; ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))); sys.path.insert(0,ROOT+'/cluster/lib')
import bpy, math, random
from mathutils import Vector as V, Matrix, noise
import s16 as K, text3d as T, look
D=bpy.data; S=bpy.context.scene
K.setup(405,stage='前',hearse=True); K.mood(level=.46,side=.13)
K.append('props_1603.blend',['ROSES_BARE','PHOTO_FRAME']); K.append('hearse_casket.blend',['PETALS']); K.append('props_1603_gloves.blend',['GLOVES_LIMP'])
R=random.Random(1603); f=K.f

import bmesh
b=D.objects['BODY']; bm=bmesh.new(); bm.from_mesh(b.data)
im=[i for i,m in enumerate(b.data.materials) if m and m.name.startswith('H_interior')]; mw=b.matrix_world
kill=[q for q in bm.faces if q.material_index in im and all(3.45<(mw@v.co).y<3.85 and 1.28<(mw@v.co).z<1.36 for v in q.verts)]
bmesh.ops.delete(bm,geom=kill,context='FACES'); bm.to_mesh(b.data); bm.free()
import swap_casket as SC; SC.swap(); D.collections['CASKET_THROW'].hide_render=True

CAS=V((0,2.05,.75)); ro=D.objects['ROSES_BARE_ROOT']; ro.parent=D.objects['CASKET_ROOT']
for i,o in enumerate(sorted((o for o in ro.children_recursive if o.type=='MESH'),key=lambda o:o.name)):
    if o.name.startswith('GYP') or (o.name.startswith('LEAF') and i%7) or o.name in('ROSE.218','ROSE.221','ROSE.222','ROSE.223'): o.hide_render=True
FR=D.objects['FRAME_ROOT']; FR.location=(-.225,3.235,.752); FR.rotation_euler=(0,0,math.pi+.10)

def light(name,kind,loc,energy,color,size=.1,rot=None,parent=None):
    l=D.lights.new(name,kind); l.energy=energy; l.color=color
    if kind=='AREA': l.size=size
    else: l.shadow_soft_size=size
    o=D.objects.new(name,l); S.collection.objects.link(o); o.location=loc; o.parent=parent
    if rot: o.rotation_euler=rot
    return o
E0=12; WARM=(1.0,.70,.42)
dome=light('DOME_16_03','AREA',(-.40,2.35,1.68),E0,WARM,.16,rot=(0,-.30,0))
dome.data.shape='RECTANGLE'; dome.data.size=.045; dome.data.size_y=1.25; dome.data.specular_factor=.7; dome.visible_camera=False
tube=light('COLD_TUBE_16_03','AREA',(-2.35,4.35,2.05),46,(.72,.86,1.0),1.2); tube.data.shape='RECTANGLE'; tube.data.size=1.2; tube.data.size_y=.045
tube.rotation_mode='QUATERNION'; tube.rotation_quaternion=(V((-1.3,5.85,.7))-tube.location).to_track_quat('-Z','X'); tube.visible_camera=False
for n_,x_ in(('L',.80),('R',-.80)): light('TAIL_16_03_'+n_,'AREA',(x_,3.95,1.0),2.6 if n_=='R' else 1.4,(1,.035,.02),.12,rot=(math.pi/2-.55,0,0)).visible_camera=False
bk=light('DOME_16_03_BACK','AREA',(0,1.25,1.62),2.5,WARM,.6,rot=(-.5,0,0)); bk.visible_camera=False; bk.data.specular_factor=.4
for x in range(1,406,3):
    dome.data.energy=E0*(1+.05*noise.noise(V((x*.05,3,0)))+.03*noise.noise(V((x*.4,9,0)))); dome.data.keyframe_insert('energy',frame=x)
door=D.objects['DOOR_REAR']
for x in range(1,406,3): door.rotation_euler.z=-1.75+.05*math.exp(-x/110)*math.cos(x*.075); door.keyframe_insert('rotation_euler',frame=x)

sc_=D.objects['弹簧台秤']; sc_.location=(-1.76,5.80,sc_.location.z); sc_.rotation_euler.z=1.98

D.objects['件_garden_gloves_01_i.001'].hide_render=True
bpy.context.view_layer.update(); gl_=D.objects['GLOVES_LIMP_ROOT']; tb=D.objects['棺材钢台']; ti=tb.matrix_world.inverted(); ok,hp,_n,_i=tb.evaluated_get(bpy.context.evaluated_depsgraph_get()).ray_cast(ti@V((-1.42,5.95,1.4)),(ti.to_3x3()@V((0,0,-1))).normalized()); TABLE_Z=(tb.matrix_world@hp).z if ok else .66; print('TABLE_Z',ok,TABLE_Z)
gl=D.objects['GLOVES_LIMP_ROOT']; gl.location=(-1.42,5.95,TABLE_Z); gl.rotation_euler=(0,0,2.35); G=V(gl.location); R0=V(gl.rotation_euler[:])
gl.location=G; gl.rotation_euler=R0

def mat(n,col,rough,metal=0):
    m=D.materials.new(n); m.use_nodes=True; p=m.node_tree.nodes['Principled BSDF']; p.inputs['Base Color'].default_value=(*col,1); p.inputs['Roughness'].default_value=rough; p.inputs['Metallic'].default_value=metal; return m
TL=D.objects['FRAME_TILT']; gw=D.objects['FRAME_GLASS']; bpy.context.view_layer.update()
L=TL.matrix_world.inverted()@gw.matrix_world; gp=[L@v.co for v in gw.data.vertices]; gx=sum(p.x for p in gp)/len(gp); gz0=min(p.z for p in gp); gz1=max(p.z for p in gp); gy=min(p.y for p in gp)
fr=D.objects['FRAME']; Lf=TL.matrix_world.inverted()@fr.matrix_world; x0=min(p.x for p in gp); x1=max(p.x for p in gp); z0,z1=gz0,gz1; prof=((-.0015,-.0016),(-.0005,-.0052),(.0010,-.0060),(.0022,-.0052),(.0026,-.0036),(.0078,-.0040),(.0084,-.0062),(.0098,-.0070),(.0114,-.0064),(.0120,-.0044),(.0122,.0110),(-.0015,.0110))
vs=[];fs=[];n_=len(prof)
for (cx_,cz_,sx_,sz_) in((x0,z0,-1,-1),(x1,z0,1,-1),(x1,z1,1,1),(x0,z1,-1,1)): vs+=[(cx_+sx_*d,gy+y,cz_+sz_*d) for d,y in prof]
for a in range(4): fs+=[(a*n_+i,a*n_+(i+1)%n_,((a+1)%4)*n_+(i+1)%n_,((a+1)%4)*n_+i) for i in range(n_)]
me_=D.meshes.new('FRAME_THIN'); me_.from_pydata(vs,[],fs); bm=bmesh.new(); bm.from_mesh(me_); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bmesh.ops.subdivide_edges(bm,edges=[e for e in bm.edges if e.calc_length()>.1],cuts=60)
for v in bm.verts:
    q=v.co*18; v.co+=V((noise.noise(q),noise.noise(q+V((7,0,0))),noise.noise(q+V((0,9,0)))))*.00035
bm.to_mesh(me_); bm.free(); ft=D.objects.new('FRAME_THIN',me_); S.collection.objects.link(ft); ft.parent=TL
sm=mat('FRAME_SILVER',(.50,.46,.40),.30,1); nt=sm.node_tree; q=nt.nodes['Principled BSDF']; tc_=nt.nodes.new('ShaderNodeTexCoord'); n1=nt.nodes.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value=45; n1.inputs['Detail'].default_value=9; nt.links.new(tc_.outputs['Object'],n1.inputs['Vector']); cr=nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color=(.07,.05,.035,1); cr.color_ramp.elements[1].color=(.55,.51,.45,1); cr.color_ramp.elements[0].position=.40; cr.color_ramp.elements[1].position=.60; nt.links.new(n1.outputs[0],cr.inputs[0]); nt.links.new(cr.outputs[0],q.inputs['Base Color']); mr=nt.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value=.4; mr.inputs[2].default_value=.6; mr.inputs[3].default_value=.62; mr.inputs[4].default_value=.24; nt.links.new(n1.outputs[0],mr.inputs[0]); nt.links.new(mr.outputs[0],q.inputs['Roughness'])
ft.data.materials.append(sm); fr.hide_render=True; fy=gy-.0070
bpy.ops.mesh.primitive_cube_add(size=1); pl=bpy.context.object; pl.name='PLATE_16_03'; pl.parent=TL; pl.scale=(.142,.0022,.024); pl.location=(gx,fy-.0010,gz0-.0085); pl.data.materials.append(mat('PLATE_16_03',(.80,.60,.30),.42,.45))
bv=pl.modifiers.new('b','BEVEL'); bv.width=.04; bv.segments=2
cu=D.curves.new('NAME_16_03','FONT'); cu.body='Mel Bonfiglio'; cu.font=T.font('NotoSerifSC-Bold.otf'); cu.size=.0188; cu.align_x='CENTER'; cu.align_y='CENTER'; cu.extrude=.0002; cu.materials.append(mat('ENGRAVE_16_03',(.012,.008,.005),.6))
nm=D.objects.new('NAME_16_03',cu); S.collection.objects.link(nm); nm.parent=TL; nm.location=(gx,fy-.0024,gz0-.0085); nm.rotation_euler=(math.pi/2,0,0)
for x in(-.064,.064):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.0022,segments=16,ring_count=8); o=bpy.context.object; o.parent=TL; o.location=(gx+x,fy-.0022,gz0-.0085); o.data.materials.append(pl.data.materials[0])

g=D.materials.new('GLASS_16_03'); g.use_nodes=True; nt=g.node_tree; N=nt.nodes; N.clear(); LK=nt.links.new
def nd(t,**k):
    n=N.new('ShaderNode'+t)
    for a,v in k.items(): setattr(n,a,v)
    return n
def mth(op,a,b=None,c=None):
    n=nd('Math',operation=op)
    for i,v in enumerate((a,b,c)):
        if v is None: continue
        if isinstance(v,(int,float)): n.inputs[i].default_value=v
        else: LK(v,n.inputs[i])
    return n.outputs[0]
out=nd('OutputMaterial'); tc=nd('TexCoord'); sp=nd('SeparateXYZ'); LK(tc.outputs['Object'],sp.inputs[0])
val={}
for n in('cx','cz','rad','amp','wash'): v=nd('Value'); v.name=n; val[n]=v
W=max(p.x for p in gp)-min(p.x for p in gp); og=gw.matrix_world.inverted()@TL.matrix_world
u=mth('DIVIDE',mth('SUBTRACT',sp.outputs[0],(og@V((gx,0,0))).x),W); v_=mth('DIVIDE',mth('SUBTRACT',sp.outputs[2],(og@V((gx,gy,gz0))).z),W)
nz=nd('TexNoise'); LK(tc.outputs['Object'],nz.inputs['Vector']); nz.inputs['Scale'].default_value=9; nz.inputs['Detail'].default_value=3
wob=mth('MULTIPLY',mth('SUBTRACT',nz.outputs[0],.5),.22)
du=mth('SUBTRACT',mth('ADD',u,mth('MULTIPLY',wob,.35)),val['cx'].outputs[0]); dv=mth('SUBTRACT',mth('ADD',v_,mth('MULTIPLY',wob,.35)),val['cz'].outputs[0])
ca,sa=math.cos(1.02),math.sin(1.02)
def bar(cx,cz,w,h,soft):
    a=mth('SUBTRACT',mth('ADD',mth('MULTIPLY',du,ca),mth('MULTIPLY',dv,sa)),cx); b=mth('SUBTRACT',mth('SUBTRACT',mth('MULTIPLY',dv,ca),mth('MULTIPLY',du,sa)),cz)
    def edge(x,half):
        m=nd('MapRange'); m.interpolation_type='SMOOTHSTEP'; m.inputs[1].default_value=half+soft; m.inputs[2].default_value=half-soft; LK(mth('ABSOLUTE',x),m.inputs[0]); return m.outputs[0]
    return mth('MULTIPLY',edge(a,w),edge(b,h))
r=mth('DIVIDE',mth('SQRT',mth('ADD',mth('MULTIPLY',du,du),mth('MULTIPLY',dv,dv))),val['rad'].outputs[0])
def streak(off,half,soft,bend):
    a=mth('ADD',mth('MULTIPLY',du,ca),mth('MULTIPLY',dv,sa)); b=mth('SUBTRACT',mth('SUBTRACT',mth('MULTIPLY',dv,ca),mth('MULTIPLY',du,sa)),mth('ADD',off,mth('MULTIPLY',mth('MULTIPLY',a,a),bend)))
    q=mth('POWER',2.718,mth('MULTIPLY',mth('POWER',mth('DIVIDE',mth('MAXIMUM',mth('SUBTRACT',mth('ABSOLUTE',b),half),0),soft),2),-1)); e=mth('POWER',2.718,mth('MULTIPLY',mth('POWER',mth('DIVIDE',mth('ABSOLUTE',a),.62),4),-1)); return mth('MULTIPLY',q,e)
core=mth('MINIMUM',mth('ADD',mth('MULTIPLY',streak(0,.004,.050,.22),.75),mth('MULTIPLY',streak(-.115,.0,.016,.26),.28)),1); halo=mth('POWER',2.718,mth('MULTIPLY',r,-1.5))
nf=nd('TexNoise'); mp=nd('Mapping'); mp.inputs['Scale'].default_value=(14,14,150); mp.inputs['Rotation'].default_value=(0,.5,0); LK(tc.outputs['Object'],mp.inputs[0]); LK(mp.outputs[0],nf.inputs['Vector']); nf.inputs['Detail'].default_value=6
smear=mth('ADD',.82,mth('MULTIPLY',nf.outputs[0],.36))
st=mth('MULTIPLY',mth('ADD',mth('MULTIPLY',mth('ADD',core,mth('MULTIPLY',halo,.015)),val['amp'].outputs[0]),val['wash'].outputs[0]),smear)
em=nd('Emission'); em.inputs[0].default_value=(1,.86,.68,1); LK(st,em.inputs[1])
tr=nd('BsdfTransparent'); ds=mth('SUBTRACT',1,mth('MINIMUM',mth('MULTIPLY',core,.30),.30)); cc=nd('CombineColor')
for i in range(3): LK(ds,cc.inputs[i])
LK(cc.outputs[0],tr.inputs[0]); ad=nd('AddShader'); LK(tr.outputs[0],ad.inputs[0]); LK(em.outputs[0],ad.inputs[1])
gs=nd('BsdfGlossy'); gs.inputs['Roughness'].default_value=.03; fz=nd('Fresnel'); fz.inputs[0].default_value=1.45; mx=nd('MixShader'); LK(fz.outputs[0],mx.inputs[0]); LK(ad.outputs[0],mx.inputs[1]); LK(gs.outputs[0],mx.inputs[2]); LK(mx.outputs[0],out.inputs[0])
gw.data.materials.clear(); gw.data.materials.append(g)
for n,ks in dict(cx=((1,-.62),(190,-.50),(300,-.33),(405,.30)),cz=((1,.80),(405,.72)),rad=((1,.2),(405,.2)),amp=((1,.13),(405,.13)),wash=((1,0),(405,0))).items():
    s_=val[n].outputs[0]
    for x,q in ks: s_.default_value=q; s_.keyframe_insert('default_value',frame=x)

pm=D.materials['S16_photo'].node_tree; pb=next(n for n in pm.nodes if n.type=='BSDF_PRINCIPLED'); pi=next(n for n in pm.nodes if n.type=='TEX_IMAGE'); pm.links.new(pi.outputs[0],pb.inputs['Emission Color']); pb.inputs['Emission Strength'].default_value=.09
key=light('PHOTO_KEY_16_03','SPOT',(.42,3.50,1.52),25,(1,.78,.54),.06); key.data.spot_size=.55; key.data.spot_blend=.8; key.rotation_mode='QUATERNION'; key.rotation_quaternion=(V((-.225,3.24,.88))-key.location).to_track_quat('-Z','Y')

fl_=light('PHOTO_KEY_16_03_LOW','AREA',(.13,3.66,.86),.42,(1,.76,.50),.10); fl_.visible_camera=False; fl_.rotation_mode='QUATERNION'; fl_.rotation_quaternion=(V((-.225,3.25,.82))-fl_.location).to_track_quat('-Z','Y')

PM=[o for o in D.collections['PETALS'].objects if o.type=='MESH']
for o in PM: o.hide_render=True
def petal(i,loc,rot,s=1.0):
    o=D.objects.new('PET_16_03',PM[i%len(PM)].data); S.collection.objects.link(o); o.rotation_mode='XYZ'

    o.location=loc; o.rotation_euler=rot; s*=.72; o.scale=(s,s,s); return o
def lid_z(x):
    return 1.362-.17*min(1,(abs(x)/.36))**3
for i in range(26):
    k=i%3
    if k==0: x=R.uniform(-.24,.24); p=(x,R.uniform(2.3,3.05),lid_z(x)+.004)
    elif k==1: p=(R.uniform(-.5,.55),R.uniform(3.2,3.5),.757)
    else: p=(R.uniform(-.9,1.0),R.uniform(3.9,5.6),.004)
    petal(i,p,(R.uniform(-.2,.2),R.uniform(-.2,.2),R.uniform(0,6.28)))
def fall(i,start,p0,p1,dur,z1):
    o=petal(i,p0,(0,0,0),1.0); a=R.uniform(0,6.28); r0=[R.uniform(-1,1) for _ in range(3)]; d=V(p1)-V(p0)
    for x in range(start-2,start+dur+1,2):
        t=min(1,max(0,(x-start)/dur)); w=min(1,t*5)*(1-t)**.5; z=p0[2]+(z1-p0[2])*(t*.75+t*t*.25)
        o.location=(p0[0]+d.x*t+.05*w*math.sin(a+t*9),p0[1]+d.y*t+.04*w*math.cos(a+t*7.4),z)
        o.rotation_euler=(r0[0]*(1-t)+.75*w*math.sin(a+t*9+1),.75*w*math.cos(a+t*9),a+t*2.6*r0[2]); o.keyframe_insert('location',frame=x); o.keyframe_insert('rotation_euler',frame=x)
fall(2,-20,(.20,2.75,1.60),(.33,3.72,0),110,.76)
fall(5,48,(-.12,2.70,1.62),(-.30,3.62,0),80,.76)
fall(8,92,(.12,2.62,1.60),(.16,3.02,0),44,1.36)
fall(11,150,(-.05,2.80,1.62),(.05,3.42,0),76,.757)
fall(4,286,(-.02,2.95,1.58),(-.08,3.47,0),92,.757)
fall(14,205,(-.18,2.80,1.60),(-.17,3.36,0),72,.757)
fall(4,262,(-.02,2.85,1.58),(-.40,3.40,0),74,.757)
fall(17,298,(-.33,2.95,1.45),(-.30,3.33,0),58,.757)

tilt=D.objects['FRAME_TILT']; bpy.context.view_layer.update()
GM=D.objects['FRAME_GLASS'].matrix_world; bb=[GM@V(c) for c in D.objects['FRAME_GLASS'].bound_box]; gc=sum(bb,V())/8
up=V((0,0,1)); face=gc+V((0,0,.040)); out=(FR.matrix_world.to_3x3()@V((0,-1,0))).normalized()
mid=gc+V((0,0,-.030))
cam=K.camera([
  (1,  (-2.02,7.08,.865),(-1.40,5.92,.795),60),
  (32, (-1.86,6.80,.915),(-1.18,5.48,.84),60),
  (66, (-1.42,6.32,1.13),(-.34,3.80,1.08),60),
  (104,(-.80,5.76,1.33),(-.05,2.95,1.23),64),
  (152,(-.33,5.36,1.44),(-.02,2.72,1.375),72),
  (205,tuple(mid+out*1.80+V((.06,0,.20))),tuple(mid+V((.03,0,.004))),72),
  (235,tuple(mid+out*1.70+V((.045,0,.15))),tuple(mid+V((.015,0,-.022))),72),
  (362,tuple(mid+out*1.52+V((.01,0,.12))),tuple(mid+V((0,0,-.012))),71),
  (405,tuple(face+out*.27+V((0,0,.014))),tuple(face),50)],
  shake=.55,fstop=4,seed=3)

for n_ in('dirt.py','scale.py'): exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),n_),encoding='utf-8').read())
dress_scale()

T.speak('Benny','圣母啊。',en='Holy Mother of God.',start=109,dur=48)
T.speak('Benny','这是 Mel。',en="That's Mel.",start=169,dur=51)
T.narr('1949年，他14岁，在鱼市场扛鱼，一天200箱。',280,397)
look.wear(1.0)
look.haze(.002,box=((-2.7,.6,.3),(1.7,7.9,2.6)))
look.lowkey(key=['DOME_16_03','COLD_TUBE','PHOTO_KEY','TAIL_16_03'],fill=.035)
look.camera(cam,focus=[(1,(-1.42,5.95,.71)),(26,(-1.42,5.95,.70)),(60,(0,2.95,1.3)),(163,(.02,2.62,1.42)),(204,tuple(gc)),(405,tuple(gc))],frames=(1,405),depth=.17)
T.finish(cam)
