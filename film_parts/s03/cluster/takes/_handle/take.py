
import sys,os,math; sys.dont_write_bytecode=True; sys.path.insert(0,os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../lib')))
import bpy,random; from mathutils import Vector; import s02_handle as H
S=bpy.context.scene; D=bpy.data; S.frame_start=1; S.frame_end=40; S.render.fps=30; S.render.use_motion_blur=True; S.render.motion_blur_shutter=.5
S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'; S.view_settings.exposure=1.0
for o in list(D.objects): D.objects.remove(o)
W=S.world or D.worlds.new('W'); S.world=W; W.use_nodes=True; next(n for n in W.node_tree.nodes if n.type=='BACKGROUND').inputs[0].default_value=(.0012,.0014,.0022,1)
def em(name,c,p): m=D.materials.new(name); m.use_nodes=True; b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs; b['Base Color'].default_value=(0,0,0,1); b['Emission Color'].default_value=(*c,1); b['Emission Strength'].default_value=p; return m
def quad(vs,m,**k):
    me=D.meshes.new('q'); me.from_pydata(vs,[],[tuple(range(i,i+4)) for i in range(0,len(vs),4)]); me.materials.append(m); o=D.objects.new('stage',me); S.collection.objects.link(o)
    for a,v in k.items(): setattr(o,a,v)
    return o
warm,cool,red,green=em('w',(1,.52,.20),5),em('c',(.55,.75,1),2.5),em('r',(1,.05,.03),18),em('g',(.05,.8,.2),9)
snow=D.materials.new('snow'); snow.use_nodes=True; next(n for n in snow.node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs['Base Color'].default_value=(.55,.56,.6,1)
wall=D.materials.new('wall'); wall.use_nodes=True; next(n for n in wall.node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs['Base Color'].default_value=(.05,.04,.035,1)
def lamp(p,to,e,size,col): l=D.lights.new('L','AREA'); l.energy=e; l.size=size; l.color=col; o=D.objects.new('KEY',l); S.collection.objects.link(o); o.location=p; o.rotation_euler=(Vector(to)-Vector(p)).to_track_quat('-Z','Y').to_euler(); o.visible_camera=False
def street(y0,h,side):
    """render script"""
    R=random.Random(int(y0)); q=quad([(1.6,y0-14,0),(14,y0-14,0),(14,y0+14,0),(1.6,y0+14,0)],snow); quad([(13,y0-14,0),(13,y0+14,0),(13,y0+14,7),(13,y0-14,7)],wall)
    for m,n,s in((warm,7,(.8,1.2)),(cool,2,(.7,.9)),(red,5,(.12,.12)),(green,3,(.12,.12))):
        v=[]
        for _ in range(n): y,z=y0+R.uniform(-13,13),R.uniform(.8,5.5) if s[0]>.5 else R.uniform(.6,2.4); v+=[(12.9,y,z),(12.9,y+s[0],z),(12.9,y+s[0],z+s[1]),(12.9,y,z+s[1])]
        quad(v,m,visible_diffuse=False)
    e=h.eye; lamp(e+Vector((1.5,2.6*side,1.7)),e,55,.35,(1,.60,.28)); lamp((7,y0+3*side,5),(3,y0+2,0),60,.4,(1,.62,.30))
C=D.cameras.new('c'); cam=D.objects.new('c',C); S.collection.objects.link(cam); S.camera=cam; C.sensor_width=36; C.dof.use_dof=True; C.dof.aperture_ratio=1.33
def shot(f,h,az,el,frac,mm,off=(0,0),fs=None,L=None,cam_z=None):
    """render script"""
    a=math.radians(az); e=math.radians(el); d=Vector((math.cos(a)*math.cos(e),math.sin(a)*math.cos(e),math.sin(e))); w=(L or h.c.L)*abs(math.cos(a))/frac; dist=w*mm/36; p=h.eye+d*dist; r=Vector((-math.sin(a),math.cos(a),0)); to=h.eye+r*off[0]*w+Vector((0,0,off[1]*w))
    cam.location=p+(to-h.eye)*0; cam.rotation_euler=(to-p).to_track_quat('-Z','Y').to_euler(); C.lens=mm; C.dof.focus_distance=dist; C.dof.aperture_fstop=fs or max(4,min(16,.055*mm*mm/(2*.025*dist*1000)))
    for o,pa in((cam,'location'),(cam,'rotation_euler'),(C,'lens'),(C.dof,'focus_distance'),(C.dof,'aperture_fstop')): o.keyframe_insert(pa,frame=f)
P={}
for i,n in enumerate(('benz','esc2','esc','hearse')): P[n]=H.place(n,root=None,loc=(0,40*i,0)); street(40*i,P[n],1 if n!='hearse' else 1)
H.pull('esc2',11); H.pull('hearse',26,open=True)
for f,n in enumerate(('benz','esc2','esc','hearse')): shot(f+1,P[n],-32 if n!='hearse' else 28,4,.36,400); shot(f+5,P[n],34 if n!='hearse' else -24,7,.60,400,(.04,-.02))
shot(9,P['esc2'],-25,4,.36,400); shot(25,P['esc2'],-25,4,.36,400); shot(26,P['hearse'],36,5,.34,400,(.12,-.05)); shot(39,P['hearse'],48,5,.45,400,(.42,-.10)); shot(40,P['hearse'],36,5,.34,400,(.12,-.05))
a=cam.animation_data.action
for o in(cam,C):
    a=o.animation_data.action
    for q in[q for l in a.layers for s in l.strips for b in s.channelbags for q in b.fcurves]:
        for k in q.keyframe_points: k.interpolation='CONSTANT'
