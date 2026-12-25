
import sys,os; sys.path.insert(0,os.path.abspath(os.path.join(os.path.dirname(__file__),'../../lib')))
from s02 import *; import s02_tapes as TP
S,N=begin('_tapes',1.0); S.render.use_motion_blur=False; S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'
SH=TP.shelf((0,0,1.0),(0,0,0),(.90,.20,.62),1); WA=TP.wall((3,.0,1.35),(0,0,0),.90,.70,1); PB=TP.pastry_box((6,0,1.0),(0,0,-.30)); PC=TP.pastry_box((9,0,1.0),(0,0,.35),open_=0)
E=D.objects.new('van',None); link(E); E.location=(12,0,0); E.rotation_euler=(0,0,-math.pi/2); TP.tape_rack(E)
tb=mat('table',(.055,.034,.020),.45)
def slab(n,c,s,m): me=D.meshes.new(n); x,y,z=[v/2 for v in s]; me.from_pydata([(a*x,b*y,e*z) for a in(-1,1) for b in(-1,1) for e in(-1,1)],[],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]); me.materials.append(m); o=link(D.objects.new(n,me)); o.location=c; return o
for x in(6,9): slab('table',(x,.1,.975),(1.6,1.2,.05),tb)
slab('back',(5,1.6,1.4),(20,.05,3),mat('back',(.03,.03,.032),.8)); slab('wallb',(3,.03,1.35),(1.8,.04,1.6),mat('wallp',(.09,.09,.085),.6)); slab('shb',(0,.225,1.35),(1.5,.02,1.2),D.materials['wallp']); slab('shc',(12,.83,2.1),(1.5,.02,1.2),D.materials['wallp'])

C=[((-.10,-.62,1.13),(-.24,.0,1.105),            85,(-.95,-.42,1.42),(-.2,0,1.1),2.2,.07),
   ((.44,-.66,1.17),(.27,.0,1.10),               85,(1.00,-.40,1.40),(.25,0,1.1),2.0,.07),
   ((3.12,-1.30,1.40),(3.0,0,1.35),              50,(2.15,-.42,1.78),(3.05,0,1.33),4.5,.08),
   ((3.24,-.52,1.44),(3.10,0,1.42),              85,(2.45,-.30,1.72),(3.12,0,1.4),1.8,.06),
   ((5.72,-.78,1.34),(6.0,-.02,1.055),           62,(6.75,.42,1.62),(6.0,0,1.04),4.5,.10),
   ((-.36,-.60,1.38),(-.27,0,1.335),             85,(-1.0,-.35,1.62),(-.2,0,1.32),2.2,.07),
   ((9.25,-.75,1.28),(9.0,-.02,1.035),           62,(8.25,.35,1.55),(9.0,0,1.04),4.5,.10),
   ((12.3,-.10,1.97),(12.40-.05,.65,2.02),       50,(11.75,-.05,2.32),(12.4,.65,2.0),2.2,.05),
   ((2.72,-.14,1.40),(3.0,-.0,1.37),             85,(3.7,-.25,1.7),(2.95,0,1.38),2.0,.06),
   ((.55,-1.75,1.42),(0,.05,1.31),               50,(-1.3,-.9,1.95),(0,0,1.3),9,.10)]
cd=D.cameras.new('TAKE'); c=link(D.objects.new('TAKE',cd)); cd.sensor_width=36; cd.clip_start=.01; c.rotation_mode='QUATERNION'; S.camera=c; cd.dof.use_dof=True
ld=D.lights.new('key','AREA'); ld.shape='DISK'; ld.color=(1,.70,.40); lo=link(D.objects.new('key',ld)); lo.rotation_mode='QUATERNION'; lo.visible_camera=False
for f,(p,l,z,a,b,e,s) in enumerate(C,1):
    p,l,a,b=map(Vector,(p,l,a,b)); c.location=p; c.rotation_quaternion=(l-p).to_track_quat('-Z','Y'); cd.lens=z; d=(l-p).length; cd.dof.focus_distance=d*.985; cd.dof.aperture_fstop=max(4,min(16,.12*z*z/(.05*d*1000))); lo.location=a; lo.rotation_quaternion=(b-a).to_track_quat('-Z','Y'); ld.energy=e; ld.size=s
    for o,k in((c,'location'),(c,'rotation_quaternion'),(cd,'lens'),(cd.dof,'focus_distance'),(cd.dof,'aperture_fstop'),(lo,'location'),(lo,'rotation_quaternion'),(ld,'energy'),(ld,'size')): o.keyframe_insert(k,frame=f)
w=D.worlds.new('w'); S.world=w; w.use_nodes=True; bg=next(n for n in w.node_tree.nodes if n.type=='BACKGROUND'); bg.inputs[0].default_value=(.35,.5,.8,1); bg.inputs[1].default_value=.010
def sharp(*a): bpy.context.scene.render.use_simplify=False
bpy.app.handlers.frame_change_pre.append(sharp)
