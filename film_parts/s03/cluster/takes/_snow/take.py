"""render script"""
import sys,os; sys.path.insert(0,os.path.abspath(os.path.join(os.path.dirname(__file__),'../../lib')))
from s02 import *; import look
from s02_snowfield import build
S,N=begin('_snow',.6); O=D.objects; RAD=math.radians; FINE=float(os.environ.get('SNOW_FINE','.0035'))
if 'ESCALADE' in D.collections: D.collections['ESCALADE'].hide_render=False
SF=build(fine=FINE)
SF.walk(frames=[2,3,4,5,6,7,14,24],rise=(36,43,48))
O['DOOR_SHUT'].hide_render=True; D.collections['DOOR_OPEN'].hide_render=False
for o in D.collections['DOOR_OPEN'].objects: o.hide_render=False
K=[((-0.16, -0.35, 0.4), (-1.1, 0.72, 0.02), 72),
 ((2.6, -3.4, 1.35), (-0.35, 0.9, 0.0), 40),
 ((0.35, 1.75, 0.8), (-1.12, 0.56, -0.01), 120),
 ((-1.55, 3.2, 0.62), (-2.42, 6.6, 0.16), 110),
 ((-0.2, 2.2, 0.85), (-1.8, 4.75, 0.62), 50),
 ((0.9, 0.2, 0.7), (-0.8, -1.36, -0.02), 110),
 ((-0.75, 2.5, 0.95), (-1.72, 4.32, 0.15), 85),
 ((1.75, -0.9, 0.42), (-1.0, 1.55, -0.01), 200),
 ((0.75, -5.3, 0.95), (0, -2.35, 0.0), 70),
 ((-1.0, -1.4, 0.8), (1.12, 0.05, -0.01), 90),
 ((0.6, 2.5, 0.7), (-1.32, 1.7, 0.06), 130),
 ((-4.9, 2.3, 1.0), (-1.3, 1.6, 0.05), 80)]
cd=D.cameras.new('TAKE'); c=link(O.new('TAKE',cd)); cd.sensor_width=36; cd.clip_start=.03; cd.dof.use_dof=True; S.camera=c
for f in range(1,N+1):
    p,l,z=K[f-1] if f<=12 else ((-.85,2.35,.95),(-1.95,4.25,.15),60); p,l=Vector(p),Vector(l); d=(l-p).length; c.location=p; c.rotation_euler=(l-p).to_track_quat('-Z','Y').to_euler(); cd.lens=z; cd.dof.focus_distance=d; cd.dof.aperture_fstop=max(2.8,min(22,.22*z*z/(2*.025*d*1000)))
    for o,k in((c,'location'),(c,'rotation_euler'),(cd,'lens'),(cd.dof,'focus_distance'),(cd.dof,'aperture_fstop')): o.keyframe_insert(k,frame=f)
for b in(c,cd):
    for fc in curves(b):
        for k in fc.keyframe_points: k.interpolation='CONSTANT'
def spot(n,p,to,en,col,deg,size):
    l=D.lights.new(n,'SPOT'); l.energy=en; l.color=col; l.spot_size=RAD(deg); l.spot_blend=.6; l.shadow_soft_size=size; o=link(O.new(n,l)); o.location=p; o.rotation_euler=(Vector(to)-Vector(p)).to_track_quat('-Z','Y').to_euler(); return o
spot('K_DOOR',(-5.95,2.47,.88),(-1.6,2.9,.10),1000,(1,.58,.22),84,.07); spot('K_EDGE',(-.62,5.22,.52),(-1.12,1.2,.0),330,(1,.68,.34),40,.05); spot('K_WINDOW',(-4.6,7.4,.80),(-2.2,5.6,.16),70,(1,.62,.28),60,.12)
S.render.use_motion_blur=False
look.wear(.6,skip=('snow',)); look.lowkey(key=['K_'],fill=.05); O['sl0'].data.energy*=1
