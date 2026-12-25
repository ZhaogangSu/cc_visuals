
import bpy, math, os
from mathutils import Vector
S=bpy.context.scene; O=bpy.data.objects; S.frame_start=1; S.frame_end=9 if os.environ.get("CHK_F") else 5; S.render.use_motion_blur=False; S.view_settings.exposure=.2
def fam(n): return [O[n],*O[n].children_recursive] if n in O else []
def hide(objs,frames):
    for o in objs:
        for f in range(1,6): o.hide_render=f in frames; o.keyframe_insert('hide_render',frame=f)
hide(fam('HEARSE_ROOT')+fam('santa')+fam('coach'),range(1,6)); hide(fam('ESC'),(1,3,4)); hide(fam('ESC2'),(2,3)); hide(fam('BENZ_ROOT'),(1,5)); hide(fam('ROOT_A'),(1,2,3))
for n in('HEARSE','DOOR_OPEN'):
    if n in bpy.data.collections: bpy.data.collections[n].hide_render=True
cd=bpy.data.cameras.new('p'); c=O.new('p',cd); S.collection.objects.link(c); S.camera=c; cd.dof.use_dof=False; cd.clip_end=600; c.rotation_mode='QUATERNION'

Q=[((9.6,-15,2.1),  (-5.4,2.6,1.4),  120,(0,0,30),(5.5,(.62,.68,.78))),
   ((9.2,-5,1.8),   (-.2,7.6,1.0),    62,(10,-40,24),(2.6,(.45,.55,.80))),
   ((9.6,-13,2.4),  (-5.2,2.6,1.5),   95,(0,0,30),(.03,(.06,.07,.12))),
   ((8.8,-19,1.6),  (0,-8.0,.8),      80,(3.5,-110,8),(1.1,(.42,.42,.66))),
   ((9.0,-24,3.0),  (-1.0,14,1.0),    50,(0,0,30),(5.0,(.60,.67,.78)))]
sd=bpy.data.lights.new('sun','SUN'); sd.angle=.01; sd.color=(1,.91,.78); so=O.new('sun',sd); S.collection.objects.link(so)
w=bpy.data.worlds.new('sky'); w.use_nodes=True; S.world=w; bg=next(n for n in w.node_tree.nodes if n.type=='BACKGROUND')
for f,(p,t,l,(e,az,el),(k,col)) in enumerate(Q,1):
    c.location=p; c.rotation_quaternion=(Vector(t)-Vector(p)).to_track_quat('-Z','Y'); cd.lens=l
    c.keyframe_insert('location',frame=f); c.keyframe_insert('rotation_quaternion',frame=f); cd.keyframe_insert('lens',frame=f)
    a,h=math.radians(az),math.radians(el); so.rotation_euler=Vector((math.cos(a)*math.cos(h),math.sin(a)*math.cos(h),math.sin(h))).to_track_quat('Z','Y').to_euler(); so.keyframe_insert('rotation_euler',frame=f)
    sd.energy=e; sd.keyframe_insert('energy',frame=f); bg.inputs[0].default_value=(*col,1); bg.inputs[1].default_value=k; bg.inputs[0].keyframe_insert('default_value',frame=f); bg.inputs[1].keyframe_insert('default_value',frame=f)
