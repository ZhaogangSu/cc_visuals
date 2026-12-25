import bpy,sys,os,math
sys.path.insert(0,'/home/user/vrcg/cluster/lib')
import s09_kit as K
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view as wv
D=bpy.data;S=K.scene(8,exposure=1.2);S.render.use_motion_blur=False
R=K.lincoln();B=D.objects['LINCOLN_BODY'];r=D.objects['S09_belt_ROOT'];r.parent=B
m=D.objects['INT_BODY_BELTS'];me=m.data;import bmesh
bm=bmesh.new();bm.from_mesh(me);bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.co.x>.15 and v.co.y<.25],context='VERTS');bm.to_mesh(me);bm.free()
S.world=D.worlds.new('w');S.world.use_nodes=True;S.world.node_tree.nodes['Background'].inputs[0].default_value=(.02,.026,.035,1);S.world.node_tree.nodes['Background'].inputs[1].default_value=.35
for o in D.objects:
    if o.type=='LIGHT':o.hide_render=True
exec(open('/opt/work/tmp_belt/shots.py').read())
