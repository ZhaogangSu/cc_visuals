"""render script"""
import sys,os; sys.path.insert(0,os.path.abspath(os.path.join(os.path.dirname(__file__),'../../lib')))
import s02
from s02 import *
S,N=begin('_van',.6)

tmp='/tmp/van_tmp.blend'
if os.path.exists(tmp):
    _l=D.libraries.load
    class _B:
        def __getattr__(s,k): return getattr(D,k)
        def __getitem__(s,k): return getattr(D,k)
    class _L:
        def load(s,p,**k): return _l(tmp,**k)
    class _D(_B):
        libraries=_L()
    s02.D=_D()
van=load_van(light=2.5); s02.D=D
K=[((4.6,-3.0,1.55),(.9,.2,1.15),30),((1.7,-6.2,1.5),(0,-2.4,1.05),40),((.05,-.75,1.75),(-.02,2.2,1.25),20),((.22,.62,1.95),(-.45,.80,1.50),26),((-3.0,3.6,1.0),(-.95,1.7,.75),38),((-.30,-.75,1.72),(-.1,-2.3,1.72),20),((2.5,1.0,.75),(1.0,1.55,.75),40),((.1,-.35,1.85),(.05,.75,.74),24),((-.05,-.10,1.95),(.42,-1.0,1.25),35),((-.12,.42,1.34),(.64,.98,.98),32),((1.85,.35,1.72),(1.0,.75,1.86),50),((1.75,-.95,1.45),(1.0,-.45,1.25),50),((2.1,-2.9,.85),(.95,-1.75,.55),45),((-1.9,.4,1.5),(-1.0,1.3,1.42),50),((.95,-3.75,1.2),(.72,-2.7,1.05),50)]
cd=D.cameras.new('TAKE'); c=link(D.objects.new('TAKE',cd)); cd.clip_start=.02; S.camera=c
a=D.lights.new('look','AREA'); a.size=1.6; lo=link(D.objects.new('look',a)); a.color=(1,.90,.78)
for f,(p,l,z) in enumerate(K,1):
    p,l=V(*p),V(*l); c.location=p; c.rotation_euler=(l-p).to_track_quat('-Z','Y').to_euler(); cd.lens=z
    out=f in(1,2,5,7,11,12,13,14,15); d=(l-p).normalized(); r=d.cross(Vector((0,0,1))).normalized()
    lo.location=(p-d*1+r*2.6+Vector((0,0,1.9)) if out else p+Vector((0,0,.25))); lo.rotation_euler=(l-lo.location).to_track_quat('-Z','Y').to_euler(); a.energy=(110 if f<8 else 45) if out else (0 if f==6 else (4 if f in(9,10) else 0))
    for o,k in((c,'location'),(c,'rotation_euler'),(cd,'lens'),(lo,'location'),(lo,'rotation_euler'),(a,'energy')): o.keyframe_insert(k,frame=f)
    if f==6: pass
S.render.use_motion_blur=False
