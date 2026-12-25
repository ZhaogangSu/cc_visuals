import bpy,sys,os
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','lib'));import p02
from mathutils import Vector
V=[((-.62,9.42,.98),(-.02,10.22,.755),65,(-.09,10.25,.74)),
((1.02,9.55,.93),(.25,10.35,.77),65,(.17,10.33,.77)),
((-1.15,9.72,.95),(-.50,10.12,.76),60,(-.55,10.05,.75)),
((.15,9.30,1.22),(.18,10.25,.76),50,(.17,10.30,.76)),
((-.28,9.95,.86),(.16,10.37,.775),85,(.17,10.35,.785)),
((1.35,9.55,1.0),(.92,10.10,.78),60,(.90,10.05,.76)),
((-.70,9.90,.83),(-.37,10.22,.76),75,(-.38,10.20,.76)),
((-.30,9.45,1.0),(.15,11.0,.75),65,(.15,10.9,.7))]
n=len(V);p02.setup(n);S=bpy.context.scene;S.render.use_motion_blur=False
c=bpy.data.cameras.new('CAM');o=bpy.data.objects.new('CAM',c);S.collection.objects.link(o);S.camera=o;c.sensor_width=36;c.clip_start=.004;o.rotation_mode='QUATERNION'
for i,(p,l,f,q) in enumerate(V):
    p,l=Vector(p),Vector(l);o.location=p;o.rotation_quaternion=(l-p).to_track_quat('-Z','Y');c.lens=f
    for x,d in((o,'location'),(o,'rotation_quaternion'),(c,'lens')): x.keyframe_insert(d,frame=i+1)
p02.film(o,focus=None,wear=float(os.environ.get('WEAR','1')))
c.dof.use_dof=True;c.dof.aperture_ratio=1.33
for i,(p,l,f,q) in enumerate(V):
    z=(Vector(l)-Vector(p)).normalized().dot(Vector(q)-Vector(p));c.dof.focus_distance=z;c.dof.aperture_fstop=max(1.4,min(22,.3*f*f/(2*.025*z*1000)))
    for d in('focus_distance','aperture_fstop'): c.dof.keyframe_insert(d,frame=i+1)
