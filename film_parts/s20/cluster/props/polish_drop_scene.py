
T=bpy.data.collections.new('test_scene'); sc.collection.children.link(T)
mt,N,L,b=M('test_table'); n=nz(N,L,30,8); L.new(mixc(N,L,n,(.012,.010,.009),(.04,.032,.027)),b.inputs['Base Color']); L.new(mr(N,L,n,.3,.7,.16,.38),b.inputs['Roughness'])
mesh('test_table',[(-900,-500,0),(900,-500,0),(900,700,0),(-900,700,0)],[(0,1,2,3)],mat=mt,col=T)
def area(name,loc,to,e,sx,sy,col,cam=False):
    l=bpy.data.lights.new(name,'AREA'); l.shape='RECTANGLE'; l.size,l.size_y=sx,sy; l.energy=e; l.color=col; o=bpy.data.objects.new(name,l); T.objects.link(o); o.location=loc; o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); o.visible_camera=cam; return o
area('key_window_back',(-.16,.42,.22),(.035,0,.03),1.5,.16,.26,(.80,.90,1.))
area('strip_behind_blue',(.10,.30,.035),(.045,0,.035),.10,.05,.16,(1,.80,.58))
area('fill_front',(.25,-.6,.30),(.03,0,.03),.10,.4,.4,(1,.72,.46))
import random; rr=random.Random(4)
for i in range(9):
    l=bpy.data.materials.new('bokeh%d'%i); l.use_nodes=True; nt=l.node_tree; nt.nodes.clear(); e=nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value=(*rr.choice([(1,.5,.2),(1,.7,.4),(.5,.7,1),(1,.3,.3)]),1); e.inputs[1].default_value=rr.uniform(.25,1.1); q=nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0],q.inputs[0])
    x,z=rr.uniform(-420,460),rr.uniform(30,330); r=rr.uniform(4,9); mesh('bokeh%d'%i,[(x-r,1500,z-r),(x+r,1500,z-r),(x+r,1500,z+r),(x-r,1500,z+r)],[(0,1,2,3)],mat=l,col=T)
w=bpy.data.worlds.new('dark'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.0025,.003,.004,1)
def cam(name,loc,to,fs,lens=100,foc=None):
    c=bpy.data.cameras.new(name); c.lens=lens; c.sensor_width=36; c.clip_start=.005; o=bpy.data.objects.new(name,c); T.objects.link(o); o.location=loc; d=Vector(to)-Vector(loc); o.rotation_euler=d.to_track_quat('-Z','Y').to_euler(); c.dof.use_dof=True; c.dof.focus_distance=(Vector(foc)-Vector(loc)).dot(d.normalized()) if foc else d.length; c.dof.aperture_fstop=fs; return o
DX=float(P.XA)/1000
c1=cam('CAM_wide',(.055,-.285,.062),(.027,0,.030),8,foc=(DX-.004,0,.045)); c2=cam('CAM_tip',(.075,-.150,.056),(.040,0,.0455),8,foc=(DX,0,.047)); c3=cam('CAM_land',(.060,-.165,.050),(.0455,0,.0085),8,foc=(DX,0,.006)); c4=cam('CAM_neck',(-.03,-.17,.075),(.004,0,.046),8,foc=(0,-.006,.047))
sc.camera=c1
sc.render.engine='CYCLES'; sc.cycles.samples=64; sc.cycles.max_bounces=12; sc.cycles.transmission_bounces=12; sc.cycles.glossy_bounces=6; sc.cycles.transparent_max_bounces=32; sc.cycles.caustics_refractive=False; sc.cycles.caustics_reflective=False; sc.cycles.sample_clamp_indirect=4
sc.render.use_motion_blur=True; sc.render.motion_blur_shutter=.5; sc.render.resolution_x,sc.render.resolution_y=1920,1080
sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.view_settings.exposure=1.2
