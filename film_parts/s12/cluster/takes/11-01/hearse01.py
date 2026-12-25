"""render script"""
import bpy,os,math
from mathutils import Vector,Matrix
import st139 as S
O=bpy.data.objects;D=bpy.data
WL={'FL':(.81,-1.50),'FR':(-.81,-1.50),'RL':(.81,2.20),'RR':(-.81,2.20)};AX_F,AX_R=1.50,2.20;TIPS=[(-.58,3.60,.32),(.58,3.60,.32)];RW=.3815
def setup(N):
    import hero11
    r=hero11.hearse();old=O['HEARSE_ROOT_OLD'];bpy.context.view_layer.update();A=old.matrix_world.copy();Ai=A.inverted()
    for k,v in dict(salt=.45,wet=.45,dust=.12,frost=.35,wear=.5,tint=.13,plate=1.,drl=0.).items():r[k]=v

    for n in('CURTAIN_R',):
        o=O[n];q=.44;o.matrix_world=A@Matrix.Translation((0,3.2*(1-q),0))@Matrix.Diagonal((1,q,1,1))@Ai@o.matrix_world

    with D.libraries.load(os.path.join(os.path.dirname(hero11.__file__),'..','hero','casket.blend'),link=False) as (a,b):b.collections=['HERO_casket_LOD']
    c=b.collections[0];bpy.context.scene.collection.children.link(c);e=O.new('casket_01',None);bpy.context.scene.collection.objects.link(e);e.parent=O['HEARSE_BODY'];bpy.context.view_layer.update()
    e.matrix_world=r.matrix_world@Matrix.Translation((0,-1.50,.74))
    for o in c.all_objects:
        o.hide_render=False
        if o.parent is None:o.parent=e
    l=S.light('cabin_strip','AREA',(0,0,0),7,(1,.66,.34),.05);l.data.shape='RECTANGLE';l.data.size=.05;l.data.size_y=1.4;l.parent=O['HEARSE_BODY'];bpy.context.view_layer.update();l.matrix_world=A@Matrix.Translation((-.10,2.0,1.60));l.visible_camera=False
    return r,old
def lamps(r,HEAD,BRAKE):
    for k,K in(('head',HEAD),('tail',[(1,1.)]),('brake',BRAKE)):
        for f,v in K:r[k]=float(v);r.keyframe_insert(f'["{k}"]',frame=f)
    for fc in S.curves(r):
        for k in fc.keyframe_points:k.interpolation='LINEAR'
