
import sys,os,math,time; sys.path.insert(0,os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../lib')))
import bpy; from mathutils import Vector
from s02_props import *
S=bpy.context.scene; S.frame_start=1; S.frame_end=10; S.view_settings.view_transform='AgX'
for m in list(bpy.data.meshes):
    if m.name.startswith('P_'): m.name='old_'+m.name
def lamp(loc,to,e,size,col,t='AREA'):
    l=bpy.data.lights.new('L',t); l.energy=e; l.color=col; o=bpy.data.objects.new('L',l); S.collection.objects.link(o); o.location=loc; o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    if t=='AREA': l.size=size
    else: l.shadow_soft_size=size; l.spot_size=1.5
    return o
def slab(x0,x1,y0,y1,z0,z1,m):
    me=bpy.data.meshes.new('slab'); me.from_pydata([(x,y,z) for x in(x0,x1) for y in(y0,y1) for z in(z0,z1)],[],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]); me.materials.append(m); o=bpy.data.objects.new('slab',me); S.collection.objects.link(o)
top=_mat=bpy.data.materials.new('top'); top.use_nodes=True; b=top.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(.20,.17,.13,1); b.inputs['Roughness'].default_value=.5
F=os.environ.get('PV_F','')
want=[int(x) for x in F.split()] if F and F[0].isdigit() else [1,3,5,6,8,10]
K=[]
if any(f<=3 for f in want):
    N=[n for n in names() if n not in('metal_office_desk','painted_wooden_table','steel_frame_shelves','steel_frame_shelves_03')]; x=y=h=0
    for i,n in enumerate(N):
        o=place(n,(i%11*.45,-(i//11)*.55-20,0),.5); d=max(o.dimensions) or max(max(v.co[k] for v in o.data.vertices)-min(v.co[k] for v in o.data.vertices) for k in range(3)); o.scale=(.34/d,)*3
    slab(-1,6,-26,-18,-.1,0,top); lamp((0,-22,4),(2.3,-22,0),160,1.5,(1,.9,.8)); lamp((5,-19,3),(2.3,-22,0),60,1,(.6,.75,1))
    for f,yy in((1,-20.55),(2,-22.2),(3,-23.6)): K.append((f,(2.3,yy-2.6,2.2),(2.3,yy,0),40,5))
t=time.time()
if any(4<=f<=6 for f in want):
    M=desk_mess((0,0,.75),(1.35,.62),seed=3); slab(-.69,.69,-.32,.32,.72,.75,top); print('PV 桌子',len(M['objs']),'件',round(time.time()-t,1),'秒')
    lamp((-.75,.42,1.35),(0,0,.75),14,.10,(1,.66,.36)); lamp((1.2,1.4,1.7),(0,0,.8),5,.6,(.45,.68,1))
    K+=[(4,(.1,-1.25,1.75),(0,0,.75),35,5.6),(5,(-.38,-.62,.98),(.05,.02,.80),50,2.8),(6,(.62,-.48,.93),(.10,.06,.80),60,2.8)]
t=time.time()
if any(f>=7 for f in want):
    for i in range(3): m=shelf_mess((10,0,.4+.45*i),(1.9,.35,.42),seed=5+i); slab(9.03,10.97,-.19,.19,.37+.45*i,.4+.45*i,top); print('PV 架子',len(m['objs']),'件',round(time.time()-t,1),'秒')
    slab(9,11,.24,.26,0,2,top); lamp((8.9,-1.0,1.6),(10,0,.9),16,.15,(1,.70,.42)); lamp((11.4,-.8,1.9),(10,0,.9),5,.5,(.45,.68,1))
    K+=[(7,(10,-2.3,1.05),(10,0,.95),35,5.6),(8,(9.4,-.9,1.0),(9.9,0,1.0),50,2.8),(9,(10.6,-.9,1.5),(10.3,0,1.35),50,2.8),(10,(10.6,-.9,.6),(10.2,0,.6),50,2.8)]
cd=bpy.data.cameras.new('c'); c=bpy.data.objects.new('c',cd); S.collection.objects.link(c); S.camera=c; cd.dof.use_dof=True
for f,p,l,z,fs in K:
    c.location=p; c.rotation_euler=(Vector(l)-Vector(p)).to_track_quat('-Z','Y').to_euler(); cd.lens=z; cd.dof.focus_distance=(Vector(l)-Vector(p)).length; cd.dof.aperture_fstop=fs
    for a in('location','rotation_euler'): c.keyframe_insert(a,frame=f)
    cd.keyframe_insert('lens',frame=f); cd.dof.keyframe_insert('focus_distance',frame=f); cd.dof.keyframe_insert('aperture_fstop',frame=f)
