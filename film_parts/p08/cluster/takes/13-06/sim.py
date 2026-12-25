"""render script"""
import bpy,math,json,os,numpy as np
from mathutils import Matrix,Quaternion,Vector
HERE=os.path.dirname(os.path.abspath(__file__)); D=bpy.data; S=bpy.context.scene; NF=170; PRE=14
for o in list(D.objects): D.objects.remove(o)
bpy.ops.rigidbody.world_add(); W=S.rigidbody_world; W.substeps_per_frame=12; W.solver_iterations=16; W.point_cache.frame_start=1; W.point_cache.frame_end=NF+PRE; S.frame_start=1; S.frame_end=NF+PRE; S.render.fps=30
def box(n,dim,loc,rot=(0,0,0),kind='PASSIVE',mass=1,fr=.6,kin=False,e=.05):
    x,y,z=[a/2 for a in dim]; me=D.meshes.new(n); me.from_pydata([(a,b,c) for a in(-x,x) for b in(-y,y) for c in(-z,z)],[],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]); o=D.objects.new(n,me); S.collection.objects.link(o); o.location=loc; o.rotation_euler=rot
    S.rigidbody_world.collection.objects.link(o) if S.rigidbody_world.collection else None
    b=o.rigid_body; b.type=kind; b.collision_shape='BOX'; b.mass=mass; b.friction=fr; b.restitution=e; b.use_margin=True; b.collision_margin=.0005; b.kinematic=kin; return o
if not W.collection: W.collection=D.collections.new('RB')
box('地',(9,14,.2),(0,6,-.1),fr=.8); box('桌',(2.05,.93,.08),(.15,10.205,.695),fr=.9); box('墙1',(.2,14,3),(4.1,6,1.5)); box('墙2',(.2,14,3),(-4.1,6,1.5)); box('墙3',(9,.2,3),(0,12.6,1.5)); box('筐',(.75,.95,.48),(1.5,7.45,.24))
for n,d_,l in(('凳1',(.33,.33,.45),(-.3,9.33,.225)),('凳2',(.33,.33,.45),(.72,9.36,.225)),('椅',(.43,.55,.45),(.15,11.02,.225)),('盘',(.474,.304,.035),(.45,10.32,.7525)),('杯组',(.12,.17,.036),(.39,10.31,.789)),('公道杯',(.07,.07,.075),(.57,10.33,.8075)),
 ('壶',(.30,.22,.23),(.87,10.40,.85)),('账本',(.241,.31,.038),(.70,10.04,.754)),('客2杯',(.062,.062,.036),(.55,9.94,.753)),('客1杯',(.062,.062,.036),(-.27,9.93,.753)),('罐',(.094,.094,.13),(.05,10.53,.80)),('纸巾',(.24,.15,.09),(-.19,10.53,.78)),('烟缸',(.128,.128,.03),(-.37,10.22,.75)),('暖壶',(.15,.17,.32),(-.725,10.405,.895))): box(n,d_,l)
box('桌上旧捆',(.24,.26,.046),(.95,10.03,.758))

G0,G1,R0,R1=(.40,9.96),(.41,10.02),2.30,-1.2+2*math.pi; ga,gb=PRE+19,PRE+38
gun=box('枪',(.05,.19,.030),(*G0,.751),kin=True); grip=box('枪把',(.10,.06,.030),(0,0,0),kin=True); keep=box('枪口前头空着',(.085,.20,.16),(0,0,0),kin=True)
def gpose(f):
    u=min(1,max(0,(f-ga)/(gb-ga))); u=1-(1-u)**2.2; return G0[0]+(G1[0]-G0[0])*u,G0[1]+(G1[1]-G0[1])*u,R0+(R1-R0)*u
for f in range(1,NF+PRE+1):
    x,y,r=gpose(f); M=Matrix.Translation((x,y,.751))@Matrix.Rotation(r,4,'Z')
    for o,off in((gun,(-.008,0,0)),(grip,(.055,-.055,0)),(keep,(-.012,.135,.075 if f>gb-6 else -3))): m=M@Matrix.Translation(off); o.location=m.translation; o.rotation_euler=(0,0,r); o.keyframe_insert('location',frame=f); o.keyframe_insert('rotation_euler',frame=f)

import sys; sys.path.insert(0,os.path.join(HERE,'..','..','lib')); import stack13
B=[]; info=[]
for x,y,z,a,m in stack13.layout(0):
    o=box('捆',(.164,.0735,.0232),(x,y,z),(0,0,a),'ACTIVE',.105,.8); b_=o.rigid_body; b_.use_deactivation=True; b_.use_start_deactivated=True; b_.deactivate_linear_velocity=.12; b_.deactivate_angular_velocity=.7; b_.linear_damping=.10; b_.angular_damping=.30; B.append(o); info.append(m)

calc=box('计算器',(.128,.182,.024),(0,0,0),kind='ACTIVE',mass=.3,e=.3,kin=True); p0,p1=Vector((1.9,6.9,1.45)),Vector((1.50,8.88,1.70))
for f in range(1,PRE+1):
    u=(f-1)/(PRE-1); calc.location=p0.lerp(p1,u)+Vector((0,0,.30*4*u*(1-u))); calc.rotation_euler=(-.35+(1-u)*7,.2*(1-u),.6+(1-u)*2); calc.keyframe_insert('location',frame=f); calc.keyframe_insert('rotation_euler',frame=f)
for f,v in((1,True),(PRE,True),(PRE+1,False)): calc.rigid_body.kinematic=v; calc.rigid_body.keyframe_insert('kinematic',frame=f)

dr=np.array(stack13.DIR); dr=dr/np.linalg.norm(dr); sd=np.array([-dr[1],dr[0]]); yaw=math.atan2(-dr[0],dr[1])
for i in range(4):
    s0=PRE+(1,3,6,10)[i]; z0=(.90,.80,.96,.86)[i]; c0=np.array(stack13.C)-dr*.44+sd*(i-1.5)*.20
    pl=box('推',(.198,.03,1.25),(0,0,0),kin=True,fr=.15)
    for f in range(1,NF+PRE+1):
        u=min(1,max(0,(f-s0)/16)); go=u**1.7; M=Matrix.Translation((c0[0]+dr[0]*.46*go,c0[1]+dr[1]*.46*go,z0))@Matrix.Rotation(yaw,4,'Z')@Matrix.Rotation(-.98*go,4,'X')@Matrix.Translation((0,0,.64))
        if f>s0+16: M=Matrix.Translation((0,0,min(6,.45*(f-s0-16))))@M
        pl.location=M.translation; pl.rotation_euler=M.to_euler(); pl.keyframe_insert('location',frame=f); pl.keyframe_insert('rotation_euler',frame=f)
P=[];Q=[];CPs=[];CQs=[]
for f in range(1,NF+PRE+1):
    S.frame_set(f); dg=bpy.context.evaluated_depsgraph_get(); M=[o.evaluated_get(dg).matrix_world for o in B]; m=calc.evaluated_get(dg).matrix_world; CPs.append(m.translation[:]); CQs.append(m.to_quaternion()[:])
    if f>=PRE: P.append([m.translation[:] for m in M]); Q.append([m.to_quaternion()[:] for m in M])
    if f%25==0: print('MSG',f,flush=True)
P=np.array(P,'f4');Q=np.array(Q,'f4'); np.savez_compressed(os.path.join(HERE,'avalanche.npz'),p=P.astype('f4'),q=(Q*32767).round().astype('i2'),m=np.array(info,'i1'),cp=np.array(CPs,'f4'),cq=np.array(CQs,'f4'),gun=np.array([gpose(f) for f in range(PRE,NF+PRE+1)],'f4'))
e=P[-1]; g=e[(e[:,2]<.735)]; print('MSG 地上',len(g),'x',np.percentile(g[:,0],[2,98]),'y',np.percentile(g[:,1],[2,98]));
for i in(10,16,22,28,34,40,50,70): print('MSG 格',i,'桌上',int(((P[i][:,2]>.735)&(P[i][:,1]>9.74)&(P[i][:,1]<10.67)&(P[i][:,0]<1.17)).sum()))
tbl=(e[:,2]>.735)&(e[:,1]>9.74)&(e[:,1]<10.67)&(e[:,0]<1.17); print('MSG 桌上',tbl.sum(),'x',np.percentile(e[tbl,0],[2,50,98]),'y',np.percentile(e[tbl,1],[2,50,98]),'高',np.percentile(e[tbl,2],[50,95,100]),'墙留下',((e[:,1]<9.74)&(e[:,2]>.3)).sum(),'还动',(np.abs(P[-1]-P[-10]).sum(1)>.002).sum())
