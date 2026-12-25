import sys,os; sys.path.insert(0,os.path.abspath(os.path.join(os.path.dirname(__file__),'../../lib')))
from s02 import *
S,N=begin('_termfeed',1.4); S.render.use_motion_blur=False
if 'HEARSE' in D.collections: D.collections['HEARSE'].hide_render=True
cd=D.cameras.new('c'); cam=link(D.objects.new('c',cd)); S.camera=cam
for f,p,t,l in((1,(-3.6,-1.2,3.1),(-5.4,2.6,.7),20),(2,(-2.2,5.5,4.2),(1.0,22,.4),24),(3,(6.8,-3.5,6.5),(-3.6,3.2,.6),26),(4,(-3.0,-20.2,3.7),(.7,-9.0,.5),22)):
    cam.location=p; cam.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler(); cd.lens=l
    for a in('location','rotation_euler'): cam.keyframe_insert(a,frame=f)
    cd.keyframe_insert('lens',frame=f)
for b in(cam,cd):
    for c in curves(b):
        for k in c.keyframe_points: k.interpolation='CONSTANT'
