
import sys,math,look,ice_bin
from mathutils import Vector
SH=[('pit',(0,-.012,0),11,47,.95,80,0),('pit',(.02,-.02,.0),40,21,1.05,75,0),('pit',(-.004,0,-.004),8,43,.72,85,0),('eye_a',(.015,.045,-.01),-38,30,.52,100,0),((-.2,-.3,.15),(0,0,0),-32,20,.85,60,0),('pit',(.02,-.005,0),14,46,.55,100,1),('pit',(-.09,.012,0),-24,34,.36,100,0)]
def make(**k):
    r=ice_bin.make();n=[0];ids=[int(x) for x in sys.argv[-1].split(',')]
    def cam(c,**_):
        import bpy
        t,o,az,el,d,mm,m=SH[ids[n[0]]];n[0]+=1;a,e=math.radians(az),math.radians(el);p=Vector(r[t] if isinstance(t,str) else t)+Vector(o);v=Vector((math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)))
        r['melt']=float(m);r.update_tag();c.data.lens=mm;c.location=p+v*d;c.rotation_euler=v.to_track_quat('Z','Y').to_euler();bpy.context.view_layer.update();real(c,focus=p,depth=.30)
    real=look.camera;look.camera=cam;return r
