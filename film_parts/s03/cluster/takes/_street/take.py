
import sys,os; sys.path.insert(0,os.path.abspath(os.path.join(os.path.dirname(__file__),'../../lib')))
from s02 import *
S,N=begin('_street',.6); S.render.use_motion_blur=False
C=[(V(.3,-1.5,1.75),(0,0,1),35),(V(.3,-1.5,1.75),(0,0,1),85),(V(.3,-1.5,1.75),(0,0,1),300),
   ((5.6,-15,.32),(.5,2,1.5),28),((3.6,-2.5,1.5),(-5,2.6,1.6),32),((4.2,-5.2,1.1),(0,0,.8),40),
   ((3.4,3.6,1.3),(.1,8.4,.8),35),((3.2,-7.5,6.5),(-.2,.6,0),32),((4.5,20,1.6),(5.5,-30,2.0),35),((6.5,-3,1.5),(17,1,2.6),28)]
cd=D.cameras.new('TAKE'); c=link(D.objects.new('TAKE',cd)); cd.clip_end=400; c.rotation_mode='QUATERNION'; S.camera=c
for f,(p,l,z) in enumerate(C,1):
    p,l=Vector(p),Vector(l); c.location=p; c.rotation_quaternion=(l-p).to_track_quat('-Z','Y'); cd.lens=z
    c.keyframe_insert('location',frame=f); c.keyframe_insert('rotation_quaternion',frame=f); cd.keyframe_insert('lens',frame=f)
for k in curves(c)+curves(cd):
    for q in k.keyframe_points: q.interpolation='CONSTANT'
