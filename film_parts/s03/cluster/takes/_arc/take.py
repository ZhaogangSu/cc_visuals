
import bpy, math, random
from mathutils import Vector
S=bpy.context.scene; O=bpy.data.objects; S.frame_start=1; S.frame_end=8; S.render.use_motion_blur=False; S.view_settings.exposure=.3
def fam(n): return [O[n],*O[n].children_recursive] if n in O else []
def hide(objs,frames):
    for o in objs:
        for f in range(1,9): o.hide_render=f in frames; o.keyframe_insert('hide_render',frame=f)
hide(fam('HEARSE_ROOT'),range(1,9)); hide(fam('santa')+fam('coach'),range(1,9))
hide(fam('ESC'),(1,3,4,6,8)); hide(fam('ROOT_A'),(1,2,6,7)); hide(fam('BENZ_ROOT'),(5,8)); hide(fam('ESC2'),(2,4))
if 'DOOR_OPEN' in bpy.data.collections: bpy.data.collections['DOOR_OPEN'].hide_render=True
cd=bpy.data.cameras.new('p'); c=O.new('p',cd); S.collection.objects.link(c); S.camera=c; cd.dof.use_dof=False; cd.clip_end=600; c.rotation_mode='QUATERNION'

Q=[((10,-22,1.8),   (-5.4,2.6,1.5),  190,(4.5,-50,48),(.9,(.42,.56,.85))),
   ((9.5,-9,1.9),   (-5.2,1.6,1.9),   62,(5.0,-65,38),(.8,(.45,.58,.85))),
   ((9.8,-24,1.7),  (-5.2,2.2,1.5),  120,(0,0,30),(1.5,(.60,.66,.74))),
   ((9.0,8.5,2.0),  (-5.4,2.0,1.6),   75,(3.2,-120,14),(.45,(.55,.55,.70))),
   ((9.6,-20,1.6),  (-1.5,9,1.0),    100,(0,0,30),(1.1,(.55,.62,.75))),
   ((9.5,-16,3.4),  (-5.4,2.4,1.5),  135,(0,0,30),(.02,(.05,.06,.1))),
   ((10,-25,1.9),   (-3.5,3.5,1.3),   85,(.6,-100,5),(.22,(.35,.33,.62))),
   ((8.8,-6.5,1.6), (-5.4,2.45,1.25), 90,(4.0,-35,60),(.9,(.45,.56,.8)))]
sd=bpy.data.lights.new('sun','SUN'); sd.angle=.01; sd.color=(1,.93,.82); so=O.new('sun',sd); S.collection.objects.link(so); so.rotation_mode='XYZ'
w=bpy.data.worlds.new('sky'); w.use_nodes=True; S.world=w; bg=next(n for n in w.node_tree.nodes if n.type=='BACKGROUND')
for f,(p,t,l,(e,az,el),(k,col)) in enumerate(Q,1):
    c.location=p; c.rotation_quaternion=(Vector(t)-Vector(p)).to_track_quat('-Z','Y'); cd.lens=l
    c.keyframe_insert('location',frame=f); c.keyframe_insert('rotation_quaternion',frame=f); cd.keyframe_insert('lens',frame=f)

    a,h=math.radians(az),math.radians(el); d=Vector((math.cos(a)*math.cos(h)*1,math.sin(a)*math.cos(h),math.sin(h))); so.rotation_euler=d.to_track_quat('Z','Y').to_euler(); so.keyframe_insert('rotation_euler',frame=f)
    sd.energy=e; sd.keyframe_insert('energy',frame=f); bg.inputs[0].default_value=(*col,1); bg.inputs[1].default_value=k; bg.inputs[0].keyframe_insert('default_value',frame=f); bg.inputs[1].keyframe_insert('default_value',frame=f)
