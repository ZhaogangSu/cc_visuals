
import sys,bpy,os;sys.path.insert(0,'/home/user/vrcg/cluster/props')
_w='/tmp/claude-0/s/819700341088/scratchpad/c19/coat/w60.npz'
if os.path.exists(_w):os.environ['WCOUT']=_w
import wool_coat as WC,look,h19
from mathutils import Vector
CAM=[('collar',(-.30,.50,1.03),(-.080,.03,.945),100),('collar',(-.35,1.75,1.12),(-.01,0,.80),60),('cart',(1.55,1.95,1.32),(.30,.60,.68),50),('cart',(.80,1.75,.52),(.425,.99,.34),85),('collar',(.2,.45,.95),(-.06,.03,.90),70),('cart',(.95,.75,.70),(.40,.35,.55),70)]
a=sys.argv[sys.argv.index('--')+1:];IDX=[int(x) for x in a[2].split(',')]
def make():
    R={}
    for i in IDX:
        if CAM[i][0] not in R:R[CAM[i][0]]=WC.make(pose=CAM[i][0])
    if 'collar' in R:WC.hair_color(R['collar'],[(1,'mixed')])
    old=look.camera;n=[0]
    def cam(c,focus=None,**k):
        ps,p,a,l=CAM[IDX[n[0]]];n[0]+=1;c.location=p;c.rotation_euler=(Vector(a)-Vector(p)).to_track_quat('-Z','Y').to_euler();c.data.lens=l;c.data.clip_start=.01
        for k_,r in R.items():
            for o in r.children_recursive:o.hide_render=k_!=ps
        for o in list(bpy.data.objects):
            if o.type=='LIGHT':bpy.data.objects.remove(o)
        A=Vector(a);d=(A-Vector(p)).length;f=(A-Vector(p));f.z=0;f.normalize();s=f.cross(Vector((0,0,1)));q=max(d,.7);U=Vector((0,0,1))
        L=lambda nm,v,e,cl,sz:h19.light(nm,'AREA',A+v*q,e*q*q,cl,q*sz,at=A)
        L('KEY',-s*1.0-f*.10+U*.45,130,(.78,.89,1),.22);L('RIM',s*.35+f*.85+U*.75,70,(.80,.90,1),.3);L('WARM',s*.9-f*.8+U*.15,9,(1,.62,.32),.5)
        old(c,focus=Vector(WC.hair_point(R[ps])) if l==100 else A,depth=.10 if d<.8 else .25)
    look.camera=cam;return list(R.values())[0]
