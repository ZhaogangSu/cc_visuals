
import bpy,sys,os
HERE=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[os.path.join(HERE,'..','_06b'),os.path.join(HERE,'..','..','lib')]
from mathutils import Vector
import look
R=Vector((.744,-.668,0)).normalized();N=Vector((-.668,-.744,0)).normalized();O=Vector((10.66,14.63,0));P=lambda u,n,z:O+R*u+N*n+Vector((0,0,z));D=bpy.data;s=bpy.context.scene;G={'P':P,'D':D}
C=open(os.path.join(HERE,'views.txt')).read().split('\n');exec(C[0],G);V=[eval(l,G) for l in C[1:] if l.strip()]
for o in s.objects:
    if o.type=='LIGHT' and '办公室' not in [c.name for c in o.users_collection] and not o.name.startswith('OD_') and '日光灯' not in o.name and '暖风机' not in o.name: o.hide_render=True
cd=D.cameras.new('c');c=D.objects.new('c',cd);s.collection.objects.link(c);s.camera=c;s.render.use_motion_blur=False;s.frame_start=1;s.frame_end=len(V);c.rotation_mode='QUATERNION';cd.clip_start=.01;cd.dof.use_dof=True
for i,(p,q,l,*a) in enumerate(V):
    c.location=p;c.rotation_quaternion=(q-p).to_track_quat('-Z','Y');cd.lens=l;d=(q-p).length;cd.dof.focus_distance=d;cd.dof.aperture_fstop=max(1.4,min(22,.45*l*l/(2*.025*d*1000)))
    for o,k in((c,'location'),(c,'rotation_quaternion'),(cd,'lens'),(cd.dof,'focus_distance'),(cd.dof,'aperture_fstop')): o.keyframe_insert(k,frame=i+1)
look.wear(1.0)
