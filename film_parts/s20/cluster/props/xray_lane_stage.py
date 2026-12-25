

import bpy,math,random,sys,os
from mathutils import Vector
D=bpy.data; SC=bpy.context.scene; _alone='BINE' not in globals()
if _alone:
    sys.path.insert(0,'/home/user/vrcg/cluster/props'); import xray_lane as XL; ZB,CZ,ZT,XW,belt,joint,part,spin,rollers=XL.ZB,XL.CZ,1.362,XL.XW,XL.belt,XL.joint,XL.part,XL.spin,XL.rollers
    for o in list(D.collections['test_stage'].objects)+[o for o in D.objects if o.name.startswith('XL_glow')]: D.objects.remove(o)
    SC.timeline_markers.clear(); TEST=D.collections['test_stage']
else: TEST=D.collections.new('test_stage'); SC.collection.children.link(TEST)
RUN_=D.objects['XL_run']; SY_D=-.316
def area(n,loc,at,w,col,sx,sy=None,c=None,spread=180):
    l=D.lights.new(n,'AREA'); l.energy=w; l.color=col; l.shape='RECTANGLE'; l.size=sx; l.size_y=sy or sx; l.spread=math.radians(spread); o=D.objects.new(n,l); (D.collections[c] if c else TEST).objects.link(o); o.location=loc; o.rotation_euler=(Vector(at)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); o.visible_camera=False; return o
warm,cold=(1,.66,.36),(.62,.80,1)
area('XL_glow_tunnel',(0,.30,ZT-.006),(0,.30,0),2.6,(.66,.82,1),.06,2.4,'xl_machine'); area('XL_glow_slot',(-XW+.014,SY_D,1.05),(1,SY_D,.95),.30,(1,.90,.78),.012,.5,'xl_machine')
SC.frame_start,SC.frame_end=1,260; SC.render.fps=30; SC.render.resolution_x,SC.render.resolution_y=1920,1080
BY=lambda f:-2.35+.0175*(f-1); belt(BY); joint(.44)
def flat_mat(n,c,r,e=0):
    m=D.materials.new(n); m.use_nodes=True; b=next(q for q in m.node_tree.nodes if q.type=='BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value=(*c,1); b.inputs['Roughness'].default_value=r; b.inputs['Emission Color'].default_value=(*c,1); b.inputs['Emission Strength'].default_value=e; return m,b
def put(n,v,f,m,loc=(0,0,0),par=None):
    me=D.meshes.new(n); me.from_pydata(v,[],f); me.materials.append(m); o=D.objects.new(n,me); TEST.objects.link(o); o.location=loc; o.parent=par; return o

P_=os.path.join(os.path.dirname(os.path.abspath(XL.__file__)) if _alone else os.path.dirname(OUTB),'red_bundle.blend'); real=os.environ.get('XL_REAL')
with D.libraries.load(P_,link=False) as (a,b):
    if real: b.collections=['red_bundle']
    else: b.objects=['red_cloth']
if real:
    TEST.children.link(b.collections[0]); root=D.objects['red_bundle_root']; root.parent=RUN_; root.location=(0,0,.004)
else:
    o=b.objects[0]; TEST.objects.link(o); m=o.modifiers; m.clear(); q=m.new('d','DECIMATE'); q.ratio=min(1,14000/len(o.data.polygons)); bpy.context.view_layer.update(); me=D.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); nm,bs=flat_mat('stage_red_cloth',(.150,.0065,.0050),.9); bs.inputs['Sheen Weight'].default_value=.08; me.materials.clear(); me.materials.append(nm); me.polygons.foreach_set('material_index',[0]*len(me.polygons)); me.shade_smooth(); par=o.parent; D.objects.remove(o); par and D.objects.remove(par)
    for u in list(me.uv_layers): me.uv_layers.remove(u)
    for u in [a.name for a in me.attributes if not a.is_internal and not a.is_required]: me.attributes.remove(me.attributes[u])
    o=D.objects.new('stage_bundle',me); TEST.objects.link(o); o.parent=RUN_; o.location=(0,0,.004)
R=random.Random(5); put('stage_floor',[(-7,-10,0),(7,-10,0),(7,10,0),(-7,10,0)],[(0,1,2,3)],flat_mat('stage_floor',(.035,.037,.04),.30)[0])
put('stage_wall',[(-7,9.8,0),(7,9.8,0),(7,9.8,3.5),(-7,9.8,3.5)],[(0,1,2,3)],flat_mat('stage_wall',(.05,.055,.06),.8)[0])
for i in range(30):
    c=R.choice([(1,.62,.30),(.55,.75,1),(1,.8,.55),(.6,.8,1)]); m,_=flat_mat('stage_dot',c,.5,R.uniform(1,5)); r=R.uniform(.015,.04); s=R.choice([-1,1,1]); put('stage_dot',[(r,0,0),(0,r,0),(-r,0,0),(0,-r,0),(0,0,r),(0,0,-r)],[(0,1,4),(1,2,4),(2,3,4),(3,0,4),(1,0,5),(2,1,5),(3,2,5),(0,3,5)],m,(R.uniform(-4,4),s*R.uniform(6.5,9.3),R.uniform(.8,2.9)))
w=D.worlds.get('w') or D.worlds.new('w'); w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.006,.008,.011,1); SC.world=w; LA=[]
def shot(n,f,loc,at,lens,fst,foc,lamps,ride=True):
    ca=D.cameras.new('cam_'+n); ca.lens=lens; ca.clip_start=.01; o=D.objects.new('cam_'+n,ca); TEST.objects.link(o); L,A,Fo=map(Vector,(loc,at,foc)); o.rotation_euler=(A-L).to_track_quat('-Z','Y').to_euler(); o.location=L-(Vector((0,BY(f),ZB)) if ride else Vector()); o.parent=RUN_ if ride else None; ca.dof.use_dof=True; ca.dof.aperture_fstop=fst; ca.dof.focus_distance=(Fo-L).dot((A-L).normalized())
    SC.timeline_markers.new(n,frame=f).camera=o
    for i,(p,t,W_,c,sz) in enumerate(lamps):
        l=area(f'lamp_{n}_{i}',p,t,0,c,sz)
        for fr,v in ((f-2,0),(f-1,W_),(f+1,W_),(f+2,0)): l.data.energy=v; l.data.keyframe_insert('energy',frame=fr)
    return o
y=BY
shot('hero',38,(.42,-3.62,1.02),(-.20,-1.72,1.045),50,5.6,(0,-1.75,1.0),[((1.35,-2.45,1.72),(-.05,-1.75,1.),30,cold,.22),((-1.5,-3.6,1.6),(0,-1.9,.9),1.6,warm,.4),((.0,-1.2,2.6),(0,-2.2,.8),5,cold,.3)],False)
shot('drag',47,(-.14,-.78,.865),(.02,-1.66,.960),55,5.6,(0,-1.52,.95),[((.27,-2.55,1.12),(-.02,-1.6,1.),60,cold,.16),((-.24,-2.5,.95),(0,-1.6,.95),25,warm,.12),((.24,-1.05,1.33),(-.02,-1.62,1.0),4.5,cold,.10),((-.30,-1.38,1.20),(0,-1.62,.95),1.2,cold,.06)],False)
shot('mouth',70,(-.34,-2.52,.90),(.13,-1.72,1.025),75,8,(.05,-1.73,1.0),[((.78,-2.28,1.42),(.0,-1.70,1.0),24,cold,.10),((-1.3,-2.6,1.2),(0,-1.75,.95),1.6,warm,.4)],False)
shot('belt',224,(-.20,y(224)+.86,.880),(.0,y(224)+.44,.752),80,14,(-.03,y(224)+.46,.75),[((.62,y(224)+.30,.93),(-.02,y(224)+.45,.75),11,cold,.08),((-.7,y(224)+.5,1.3),(0,y(224)+.5,.75),1.2,warm,.3)])
shot('tunnel',132,(.13,y(132)-.98,.885),(-.02,y(132)+.3,.935),45,5.6,(0,y(132)-.05,.92),[((-.20,2.35,1.05),(0,1.0,.90),70,cold,.25),((.27,y(132)+.05,1.33),(0,y(132),.95),2.2,cold,.10)])
shot('label',160,(.10,y(160)-.86,.985),(.0,y(160)-.56,.756),90,11,(0,y(160)-.565,.757),[((-.32,y(160)-.22,.98),(0,y(160)-.56,.75),2.2,warm,.05),((.28,y(160)-.95,1.2),(0,y(160)-.5,.75),.35,cold,.25)])
shot('rollers',190,(.20,3.36,.90),(-.03,2.62,.735),75,9,(.02,2.74,.745),[((-.75,1.95,1.25),(0,2.7,.74),16,cold,.12),((.9,2.3,1.2),(0,2.7,.74),2,warm,.3)],False)
shot('exit',238,(.36,3.25,.93),(-.03,1.80,.965),65,6.3,(0,1.75,.95),[((-1.10,2.15,1.60),(0,1.85,.90),34,cold,.14),((1.4,2.9,1.4),(0,1.8,.9),2,warm,.5)],False)
shot('chair',250,(-.35,-2.70,.86),(-1.75,-.43,.60),70,5.6,(-1.75,-.60,.6),[((-3.0,.35,1.6),(-1.75,-.45,.6),75,cold,.25),((-.3,-1.0,1.4),(-1.75,-.45,.6),4,warm,.5)],False)
SC.camera=D.objects['cam_hero']
def demo_part(): part(None,.27,.215,.22,path=BY,extra=((0,0,0,.42,.585,.115),(0,-.52,0,.235,.325,.009)),every=3)
if not _alone: demo_part(); rollers(200,255,700,'out'); spin(205,260,-150)
r_=SC.render; r_.engine='CYCLES'; c_=SC.cycles; c_.samples=64; c_.use_denoising=True; c_.max_bounces=10; c_.transparent_max_bounces=32; c_.sample_clamp_indirect=4; c_.caustics_reflective=c_.caustics_refractive=False; r_.use_motion_blur=True; r_.motion_blur_shutter=.5
SC.view_settings.view_transform='AgX'; SC.view_settings.look='AgX - Medium High Contrast'; SC.view_settings.exposure=1.0
