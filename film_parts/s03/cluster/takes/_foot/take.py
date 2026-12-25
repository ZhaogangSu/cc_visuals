"""render script"""
import sys,os; sys.path.insert(0,os.path.abspath(os.path.join(os.path.dirname(__file__),'../../lib')))
from s02 import *; import numpy as np, footprints as FP
S,N=begin('_foot',.3); S.render.engine='CYCLES'; RAD=math.radians
def plane(n,x0,x1,col,ro,amp,seed):
    st=.03; xs=np.arange(x0,x1+st/2,st); ys=np.arange(-2,8+st/2,st); X,Y=np.meshgrid(xs,ys); Z=amp*FP._fbm(X,Y,.9,seed)+amp*.25*FP._fbm(X,Y,6,seed+2); i=np.arange(X.size).reshape(X.shape); q=np.stack([i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]],-1).reshape(-1,4)
    me=D.meshes.new(n); me.from_pydata(np.stack([X,Y,Z],-1).reshape(-1,3).tolist(),[],q.tolist()); me.polygons.foreach_set('use_smooth',[True]*len(q)); m=D.materials.new(n); m.use_nodes=True; t=m.node_tree; b=next(k for k in t.nodes if k.type=='BSDF_PRINCIPLED'); b.inputs['Roughness'].default_value=ro
    a=t.nodes.new('ShaderNodeTexNoise'); a.inputs['Scale'].default_value=170 if x0<0 else 60; a.inputs['Detail'].default_value=6; g=t.nodes.new('ShaderNodeNewGeometry'); t.links.new(g.outputs['Position'],a.inputs['Vector']); r=t.nodes.new('ShaderNodeMix'); r.data_type='RGBA'; t.links.new(a.outputs[0],r.inputs[0]); r.inputs[6].default_value=(*[c*.6 for c in col],1); r.inputs[7].default_value=(*[min(1,c*1.3) for c in col],1); t.links.new(r.outputs[2],b.inputs['Base Color']); p=t.nodes.new('ShaderNodeBump'); p.inputs['Distance'].default_value=.003; t.links.new(a.outputs[0],p.inputs['Height']); t.links.new(p.outputs[0],b.inputs['Normal']); me.materials.append(m); return link(D.objects.new(n,me))
A=plane('tar',-4,0,(.035,.035,.036),.35,.008,1); B=plane('oldsnow',0,4,(.72,.75,.79),.7,.02,3)
FP.trail(A,[(-1,-.6),(-1.1,1.6),(-.8,4)],shoe='dress',slush=.4,seed=3,near=.0035)
FP.trail(A,[(-2.1,-.5),(-2.3,3.5)],shoe='boot',slush=.4,seed=4,uneven=.7); FP.trail(A,[(-2.85,-.4),(-2.8,3.5)],stride=.42,width=.13,shoe='child',depth=.014,slush=.4,seed=5)
FP.knees(A,[(-1.6,5.2),(-1.5,7.0)],slush=.6,seed=6)
FP.trail(B,[(1.0,-.5),(1.1,3.5)],shoe='sneaker',slush=.3,seed=7,appear=[-60,-40,4,30,48,70],near=.0035)
FP.trail(B,[(2.2,-.5),(2.25,1.3,0),(2.3,4)],shoe='dress',size=43,slush=.3,seed=8,tint=(.72,.75,.79),mat='雪地',sink=True,margin=.24,near=.003); FP.trail(B,[(2.86,-.5),(2.86,1.3,180),(2.9,4)],shoe='heel',size=38,stride=.6,width=.15,slush=.3,seed=9,tint=(.72,.75,.79),mat='雪地',sink=True,margin=.24,near=.003)
K=[((-1.75,-1.05,.85),(-1.05,.75,.02),62),((-3.2,-1.35,.95),(-2.45,.9,.02),62),((-2.35,8.35,.62),(-1.52,6.5,.03),62),((.35,-.15,.65),(1.03,1.02,.02),75),((2.05,.35,.50),(2.55,1.28,.0),50)]
cd=D.cameras.new('TAKE'); c=link(D.objects.new('TAKE',cd)); cd.sensor_width=36; cd.clip_start=.03; cd.dof.use_dof=True; S.camera=c; l=D.lights.new('KEY','SPOT'); l.color=(1,.72,.42); l.spot_size=RAD(70); l.spot_blend=.7; l.shadow_soft_size=.06; key=link(D.objects.new('KEY',l))
for f in range(1,N+1):
    i=min(f,4)-1 if f<48 else 3
    if f==5: i=4
    p,t,z=K[i]; p,t=Vector(p),Vector(t); d=t-p; c.location=p; c.rotation_euler=d.to_track_quat('-Z','Y').to_euler(); cd.lens=z; cd.dof.focus_distance=d.length; cd.dof.aperture_fstop=8
    h=Vector((d.x,d.y,0)).normalized(); s=Vector((h.y,-h.x,0)); q=t+h*2.6+s*1.9*(-1 if i==2 else 1)+Vector((0,0,.75)); key.location=q; key.rotation_euler=(t-q).to_track_quat('-Z','Y').to_euler(); l.energy=170
    for o,k in((c,'location'),(c,'rotation_euler'),(cd,'lens'),(cd.dof,'focus_distance'),(key,'location'),(key,'rotation_euler')): o.keyframe_insert(k,frame=f)
for b in(c,cd,key):
    for fc in curves(b):
        for k in fc.keyframe_points: k.interpolation='CONSTANT'
w=D.worlds.new('w'); S.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.10,.14,.22,1); w.node_tree.nodes['Background'].inputs[1].default_value=.10
S.render.use_motion_blur=False
