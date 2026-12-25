"""render script"""
import os,sys,math,random
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.join(HERE,'..','..','lib'))
import bpy,bmesh,numpy as np
from mathutils import Vector,Matrix,Quaternion
import st139 as S,s14 as Z,text3d as T,dress14 as DR,real14 as RL,look
O=bpy.data.objects;C=bpy.data.collections;sc=bpy.context.scene
N=330;SP0,SP1=36,156;FALL=163;BANG=214;AMB=224;rng=np.random.default_rng(1404);R=random.Random(1404)
def V(*a):return Vector(a)
def lerp(a,b,t):return a+(b-a)*t
def ss(a,b,x):
    t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)

cam=S.begin(N,.75,24)
S.state(place=14,toyota='撞后',yukon=True,foil='whole',rear=0,hearse=True,snow=True)
S.hide('育空_弹孔')
if '车顶把手_左' in O:S.hide('车顶把手_左')
def mesh_obj(name,co,faces,mat=None,smooth=False):
    me=bpy.data.meshes.new(name);me.from_pydata([tuple(map(float,p)) for p in co],[],[tuple(map(int,f)) for f in faces]);o=O.new(name,me);sc.collection.objects.link(o)
    if mat:me.materials.append(mat)
    if smooth:me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    return o
def bake(o,frames,locs,quats=None):
    o.rotation_mode='QUATERNION';p=None
    for i,f in enumerate(frames):
        o.location=locs[i];o.keyframe_insert('location',frame=f)
        if quats is not None:
            q=quats[i].copy()
            if p and q.dot(p)<0:q.negate()
            p=q;o.rotation_quaternion=q;o.keyframe_insert('rotation_quaternion',frame=f)
    S.linear(o)
def constant(o,path):
    for fc in S.curves(o):
        if fc.data_path==path:
            for k in fc.keyframe_points:k.interpolation='CONSTANT'
def vis(o,a,b=None):
    """render script"""
    K=[(0,a<=1)]+([(a,True)] if a>1 else [])+([(b+1,False)] if b else [])
    for f,h in K:o.hide_render=not h;o.keyframe_insert('hide_render',frame=f)
    constant(o,'hide_render')
def shapes(o,frames,COS):
    """render script"""
    o.data.vertices.foreach_set('co',COS[0].astype('f').ravel());o.shape_key_add(name='b',from_mix=False)
    for i in range(1,len(frames)):
        k=o.shape_key_add(name=f'k{i}',from_mix=False);k.data.foreach_set('co',COS[i].astype('f').ravel())
        for f,v in((frames[i-1],0.),(frames[i],1.))+(((frames[i+1],0.),) if i+1<len(frames) else ()):k.value=v;k.keyframe_insert('value',frame=f)
    S.linear(o.data.shape_keys)
CUBE=np.array([(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)],float)*.5
CF=np.array([(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
OCT=np.array([(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)],float)*.5
OF=np.array([(0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5)])
def swarm(name,frames,P,size,mat,spin=None,unit='cube',a=None,b=None,on=None):
    """render script"""
    U,F=(CUBE,CF) if unit=='cube' else (OCT,OF);n=len(size);ax=rng.normal(size=(n,3));ax/=np.linalg.norm(ax,axis=1)[:,None];a0=rng.uniform(0,6.28,n) if spin is not None else np.zeros(n);spin=np.zeros(n) if spin is None else spin
    loc=U[None]*size[:,None,:];on=np.ones((len(frames),n)) if on is None else on;COS=[];path=np.concatenate([[np.zeros(n)],np.cumsum(np.linalg.norm(np.diff(np.array(P),axis=0),axis=2),axis=0)])
    for t in range(len(frames)):
        th=(a0+spin*path[t])[:,None,None];k=ax[:,None,:];r=loc*np.cos(th)+np.cross(k,loc)*np.sin(th)+k*(k*loc).sum(-1,keepdims=True)*(1-np.cos(th));COS.append((r*on[t][:,None,None]+P[t][:,None,:]).reshape(-1,3))
    FF=(F[None]+np.arange(n)[:,None,None]*len(U)).reshape(-1,F.shape[1]);o=mesh_obj(name,COS[0],FF,mat);shapes(o,frames,COS)
    if a:vis(o,a,b)
    return o

g=O['前门玻璃_左'];gv=Vector(g['降10厘米']);g0=g.location.copy()
for f,k in((1,0),(3,.03),(5,.02),(29,1.33),(31,1.30),(33,1.31)):g.location=g0+gv*k;g.keyframe_insert('location',frame=f)
S.linear(g)
def nz(x,y,s,seed):
    """render script"""
    r=np.random.default_rng(seed);v=0
    for i in range(5):
        a=r.uniform(0,6.28);k=s*r.uniform(.6,1.7);v=v+np.sin((x*math.cos(a)+y*math.sin(a))*k+r.uniform(0,6.28))
    return v/3
try:import fx14 as FX
except ImportError:FX=None
def nd(t,op=None,**k):
    x=Nn.new('ShaderNode'+t)
    if op:x.operation=op
    for i,v in k.items():
        i=int(i[1:]);L.new(v,x.inputs[i]) if hasattr(v,'links') else setattr(x.inputs[i],'default_value',v)
    return x

RL.real_ground(detail=(.62,1.05,2.12,5.35),wet=.5,crumbs=9000)
def gb(x,y):return float(RL._ground_h(np.array([x]),np.array([y]))[0])
def street(p):return RL._ground_h(p[:,0],p[:,1])+.003
P_=[Vector(p) for p in((1.38,10.6),(1.30,7.4),(1.26,5.4),(1.24,2.6),(1.16,1.72))];rr=random.Random(5)
def along(P,d):
    for a,b in zip(P,P[1:]):
        l=(b-a).length
        if d<=l:break
        d-=l
    t=(b-a).normalized();return a+t*min(d,l),t
for i in range(12):
    q,t=along(P_,i*.808);sd=1 if i%2 else -1;q=q+Vector((-t.y,t.x))*sd*.115+Vector((rr.uniform(-.02,.02),rr.uniform(-.03,.03)));RL.footprint(q.x,q.y,math.atan2(t.y,t.x)-math.pi/2+sd*-.13+rr.uniform(-.07,.07),size=.345,frame=-9,seed=60+i)

STEP=[(44,1.44,2.12,1.35,.0),(52,1.70,1.93,1.72,.05),(63,1.58,2.44,1.75,.08),(72,1.87,2.22,2.15,.0),(84,1.63,2.84,2.2,.10),(93,1.91,2.66,2.55,.05),(106,1.63,3.26,2.45,.13),(114,1.91,3.12,2.95,.08),(127,1.65,3.72,2.85,.18),(136,1.92,3.58,3.25,.12)]
for i,(f,x,y,a,sm_) in enumerate(STEP):RL.footprint(x,y,a,size=.345,frame=f,seed=80+i,depth=.040,smear=sm_)
PRESS=list(RL._PRESSED);RL.commit()
RL.drag([(1.60,4.52),(1.575,4.30),(1.52,4.02)],.10,146,157,depth=.040,seed=11,seglen=.10);RL.drag([(1.86,4.46),(1.90,4.22),(1.93,3.93)],.10,149,159,depth=.036,seed=12,seglen=.10)
RL.drag([(1.70,4.72),(1.73,4.98),(1.71,5.30)],.40,FALL-1,FALL+7,depth=.050,seed=13,seglen=.20)

def ballistic(p0,v0,start,frames,floor,g=9.8,e=.25,fr_=.72,drag=0.,sub=4):
    p=p0.copy();v=v0.copy();out=[];f=frames[0];tgt=0;dt=1/30/sub
    while tgt<len(frames):
        if f>=frames[tgt]:out.append(p.copy());tgt+=1;continue
        for _ in range(sub):
            on=(start<=f)[:,None];v+=on*np.array([0,0,-g])*dt;v*=1-on*drag*dt;p+=on*v*dt;h=floor(p);b=(p[:,2]<h)&on[:,0]
            if b.any():p[b,2]=h[b];v[b,2]*=-e;v[b,:2]*=fr_;v[b&(np.abs(v[:,2])<.25),2]=0
        f+=1
    return out

TR0,TRR=V(*Z.TORCH_REST[0]),Z.TORCH_REST[1][2];HIT=170;STOP=236
troot,tspot,tlens=Z.torch(energy=60);tspot.visible_camera=False;TB=[c for c in troot.children if c.type=='MESH']
body_=[c for c in TB if c.name.endswith('_body')][0];lens_=[c for c in TB if c.name.endswith('_lens')][0]
def aimq(d,roll=0.):return Vector(d).normalized().to_track_quat('-Y','Z')@Quaternion((0,1,0),roll)
HP=[(1,(1.10,1.72,1.60)),(20,(1.08,1.75,1.61)),(36,(1.09,1.73,1.60)),(41,(1.18,1.66,1.70)),(54,(1.22,1.70,1.60)),(66,(1.27,1.62,1.70)),(78,(1.24,1.70,1.62)),(92,(1.34,1.80,1.66)),(106,(1.46,2.10,1.60)),(118,(1.60,2.75,1.66)),(130,(1.62,3.45,1.55)),(142,(1.64,4.0,1.58)),(151,(1.60,4.25,1.50))]
HL=[(1,(-.25,2.45,1.30)),(12,(.10,2.40,1.52)),(22,(-.10,2.30,1.40)),(34,(.10,2.38,1.54)),(38,(.0,2.0,1.9)),(42,(.1,2.5,1.45)),(54,(.0,2.3,1.6)),(62,(-.6,.8,2.8)),(68,(.1,2.4,1.5)),(80,(.05,2.2,1.6)),(92,(.2,2.3,1.5)),(100,(-1.4,.6,2.6)),(108,(.3,2.15,1.5)),(118,(1.2,1.6,.6)),(130,(1.62,1.9,.0)),(142,(1.70,2.1,.1)),(147,(1.4,1.0,1.4)),(151,(.6,-1,4.5))]
REL=151;hp=V(*S._hermite(HP,REL));T1=(HIT-REL)/30;LND=V(1.50,2.98,gb(1.50,2.98)+.022);vz=(LND.z-hp.z+4.9*T1*T1)/T1
def yaw(f):u=min(1,max(0,(f-HIT)/(STOP-HIT)));return TRR-2*math.pi*2.35*(1-u)**2.1
def troll(f):
    u=min(1,max(0,(f-HIT)/(STOP-HIT)));w=1-(1-u)**2;return V(lerp(LND.x,TR0.x,w)+.10*math.sin(w*math.pi)*(1-w),lerp(LND.y,TR0.y,w),0)
qL=Quaternion((0,0,1),yaw(HIT))@Quaternion((1,0,0),-.30);qR=aimq(V(*S._hermite(HL,REL))-hp);FT=list(range(1,STOP+1));TP=[];TQ=[]
for f in FT:
    if f<=REL:
        p=V(*S._hermite(HP,f));t=V(*S._hermite(HL,f));jit=1. if f>36 else .22;p+=V(math.sin(f*1.9),math.sin(f*2.6+1),math.sin(f*2.2+2))*.006*jit;TP.append(p);TQ.append(aimq(t-p))
    elif f<=HIT:
        t=(f-REL)/30;u=t/T1;p=hp.lerp(LND,u);p.z=hp.z+vz*t-4.9*t*t;TP.append(p);ax=V(.62,.25,.74).normalized();TQ.append(Quaternion(ax,(1-u)*-7.6)@qR.slerp(qL,ss(.0,1.,u)))
    else:
        t=f-HIT;p=troll(f);h=0;tip=0
        for a,b,hh,tt in((0,11,.17,.75),(11,18,.055,-.40),(18,22,.014,.12)):
            if a<=t<b:w=(t-a)/(b-a);h=hh*4*w*(1-w);tip=tt*math.sin(w*math.pi)
        p.z=lerp(gb(p.x,p.y)+.024,TR0.z,float(ss(200,STOP,f)))+h;u=min(1,t/(STOP-HIT));TP.append(p);TQ.append(Quaternion((0,0,1),yaw(f))@Quaternion((1,0,0),-.30*max(0,1-t/8)+tip)@Quaternion((0,1,0),-5.5*(1-u)**2))
TQ[-1]=Quaternion((0,0,1),TRR);bake(troot,FT,TP,TQ);
if hasattr(Z,'prop') and os.path.exists(os.path.join(HERE,'..','..','props','flashlight.blend')):
    body_.hide_render=body_.hide_viewport=True;bodies=[c for c in Z.prop('flashlight',(0,0,0),(0,0,0),parent=troot).children_recursive if c.type=='MESH']
else:bodies=[body_]
for c in bodies:vis(c,REL)
for f,h in((0,False),(39,True),(REL,False)):lens_.hide_render=h;lens_.keyframe_insert('hide_render',frame=f)
constant(lens_,'hide_render')
S.key(tspot.data,'energy',[(1,34),(36,34),(41,60),(HIT-1,60),(HIT,8),(HIT+2,70),(HIT+11,20),(HIT+13,60),(N,60)],'LINEAR')
S.key(tlens,'default_value',[(1,30),(36,30),(40,9),(HIT-1,14),(HIT,2),(HIT+2,14),(N,12)],'LINEAR')
bpy.context.view_layer.update()

TK=[troll(f) for f in range(HIT+22,STOP+1,6)];RL.drag([(p.x,p.y) for p in TK if p.y<2.0 or p.y>2.62] if False else [(p.x,p.y) for p in TK[-4:]],.055,HIT+34,STOP-6,depth=.010,seed=15,seglen=.09)

NOZ=V(.185,2.262,1.498);AIM=[(36,(1.10,1.72,1.640)),(62,(1.10,1.70,1.645)),(92,(1.10,1.735,1.640)),(126,(1.10,1.76,1.630)),(156,(1.10,1.75,1.625))]
def target(f):return V(*S._hermite(AIM,f))+V(0,.008*math.sin(f*.9),.006*math.sin(f*1.3))
def zq(d):return Vector(d).normalized().to_track_quat('Z','Y')
PM=bpy.data.materials.new('PEPPER_DROP');PM.use_nodes=True;nt=PM.node_tree;Nn=nt.nodes;L=nt.links;Nn.clear();a_=nd('BsdfTranslucent',_0=(1,.40,.06,1)).outputs[0];g_=nd('BsdfGlossy',_0=(1,.72,.40,1),_1=.18).outputs[0];L.new(nd('MixShader',_0=.22,_1=a_,_2=g_).outputs[0],nd('OutputMaterial').inputs[0])
def puffmesh(k,n,half,r0,r1,big=1.):
    r=rng.uniform(r0,r1,n);th=half*np.abs(rng.normal(0,.46,n));ph=rng.uniform(0,6.28,n);d=np.c_[np.sin(th)*np.cos(ph),np.sin(th)*np.sin(ph),np.cos(th)]
    w=big*(.00016+rng.gamma(1.5,.00013,n));ln=w*rng.uniform(1.5,5,n);a=np.cross(d,rng.normal(size=(n,3)));a/=np.linalg.norm(a,axis=1)[:,None];b=np.cross(d,a);c=d*r[:,None]
    cv=np.stack([c+a*w[:,None],c-a*w[:,None],c+b*w[:,None],c-b*w[:,None],c+d*ln[:,None],c-d*ln[:,None]],1).reshape(-1,3);me=bpy.data.meshes.new(f'PUFF_{k}');F=(OF[None]+np.arange(n)[:,None,None]*6).reshape(-1,3)
    me.vertices.add(len(cv));me.vertices.foreach_set('co',cv.astype('f').ravel());me.loops.add(F.size);me.loops.foreach_set('vertex_index',F.astype('i').ravel());me.polygons.add(len(F));me.polygons.foreach_set('loop_start',np.arange(0,F.size,3,dtype='i'));me.update(calc_edges=True);me.materials.append(PM);return me
if FX and hasattr(FX,'spray'):FX.spray(SP0,SP1-SP0,NOZ,(target(SP0)-NOZ).normalized(),(.02,.10,0))
else:
    PU=[puffmesh(i,5200,math.radians(8.5),.25,1.05) for i in range(6)];PF2=[puffmesh(20+i,3800,math.radians(17),.45,1.1) for i in range(4)];i=0
    for f in np.arange(SP0,SP1,2.):
        f=float(f);o=O.new('SPRAY',PU[i%6]);sc.collection.objects.link(o);d=target(f)-NOZ;L_=d.length;o.location=NOZ;o.rotation_mode='QUATERNION';o.rotation_quaternion=zq(d)@Quaternion((0,0,1),i*2.4)
        for a,s,dz in((0,.02,0),(1.5,.34,0),(3.5,.68,0),(6,.98,-.01),(9,1.22,-.05)):o.scale=(L_*s,)*3;o.location=NOZ+V(0,0,dz);o.keyframe_insert('scale',frame=f+a);o.keyframe_insert('location',frame=f+a)
        S.linear(o);vis(o,int(f)+1,int(f+8));i+=1
        if i%2:continue
        o=O.new('SPRAY_FAR',PF2[i//2%4]);sc.collection.objects.link(o);o.rotation_mode='QUATERNION';o.rotation_quaternion=zq(d+V(0,0,-.05))@Quaternion((0,0,1),i*1.7)
        for a,s,dz in((7,.80,0),(12,1.12,-.06),(19,1.34,-.24),(27,1.44,-.56)):o.scale=(L_*s,)*3;o.location=NOZ+V(0,.03*(a-7)/10,dz);o.keyframe_insert('scale',frame=f+a);o.keyframe_insert('location',frame=f+a)
        S.linear(o);vis(o,int(f)+8,int(f)+26)
def volmat(name,col,kind,sc3,lo_,hi_,drift=(0,0,0),aniso=.62):
    """render script"""
    global nt,Nn,L
    m=bpy.data.materials.new(name);m.use_nodes=True;nt=m.node_tree;Nn=nt.nodes;L=nt.links;Nn.clear();tc=nd('TexCoord').outputs['Object'];mp=nd('Mapping',_0=tc);mp.inputs['Scale'].default_value=sc3
    if any(drift):
        for f in(1,N):mp.inputs['Location'].default_value=[q*f for q in drift];mp.inputs['Location'].keyframe_insert('default_value',frame=f)
    no=Nn.new('ShaderNodeTexNoise');no.noise_dimensions='4D';no.inputs['Scale'].default_value=1;no.inputs['Detail'].default_value=5;no.inputs['Roughness'].default_value=.62;no.inputs['Distortion'].default_value=.6;L.new(mp.outputs[0],no.inputs['Vector']);oi=nd('ObjectInfo')
    for f in(1,N):no.inputs['W'].default_value=f*.03;no.inputs['W'].keyframe_insert('default_value',frame=f)
    S.linear(nt);w=nd('MapRange',_0=no.outputs[0],_1=lo_,_2=hi_).outputs[0];p=nd('SeparateXYZ',_0=tc);M=lambda op,a,b:nd('Math',op,_0=a,_1=b).outputs[0]
    if kind=='cone':
        rr=M('POWER',M('ADD',M('MULTIPLY',p.outputs[0],p.outputs[0]),M('MULTIPLY',p.outputs[1],p.outputs[1])),.5);k=M('DIVIDE',rr,M('ADD',M('MULTIPLY',p.outputs[2],.145),.003));e=nd('MapRange',_0=k,_1=1.,_2=.05,_3=0.,_4=1.).outputs[0];e=M('DIVIDE',M('POWER',e,1.5),M('POWER',M('ADD',p.outputs[2],.05),1.35));e=M('MULTIPLY',e,nd('MapRange',_0=p.outputs[2],_1=1.,_2=.6).outputs[0])
    else:e=M('POWER',nd('MapRange',_0=nd('VectorMath','LENGTH',_0=tc).outputs['Value'],_1=1.,_2=.15).outputs[0],1.4)
    de=M('MULTIPLY',M('MULTIPLY',e,w),nd('SeparateColor',_0=oi.outputs['Color']).outputs[0]);v=nd('VolumePrincipled');v.inputs['Color'].default_value=(*col,1);v.inputs['Anisotropy'].default_value=aniso;L.new(de,v.inputs['Density']);L.new(v.outputs[0],nd('OutputMaterial').inputs['Volume']);return m
JM=volmat('JET',(1.,.50,.12),'cone',(26,26,5),.30,.72,(0,0,-.55));cv=[(0,0,0)];F=[]
for b in range(24):cv.append((math.cos(b/24*6.2832)*.152,math.sin(b/24*6.2832)*.152,1.))
F=[(0,1+(b+1)%24,1+b) for b in range(24)]+[tuple(range(1,25))]
jet=mesh_obj('JET',cv,F,JM);jet.rotation_mode='QUATERNION';jet.location=NOZ;pq=None
for f in[SP0]+list(range(SP0+4,SP1+10,2)):
    d=target(f)-NOZ;q=zq(d)
    if pq and q.dot(pq)<0:q.negate()
    pq=q;jet.rotation_quaternion=q;jet.scale=(d.length*(1.15 if f>SP0 else .1),)*3;jet.keyframe_insert('rotation_quaternion',frame=f);jet.keyframe_insert('scale',frame=f)
for f,v in((SP0-1,0),(SP0+2,2.6),(SP1-1,2.6),(SP1+5,0)):jet.color=(v,1,1,1);jet.keyframe_insert('color',frame=f)
S.linear(jet);vis(jet,SP0,SP1+5)
if FX and hasattr(FX,'spray'):jet.hide_render=True;jet.animation_data_clear()
bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=2,radius=1);BL=bpy.data.meshes.new('BALL');bm.to_mesh(BL);bm.free();BL.materials.append(None)
def cloud(name,mat,K):
    """render script"""
    o=O.new(name,BL);sc.collection.objects.link(o);o.material_slots[0].link='OBJECT';o.material_slots[0].material=mat;o.rotation_euler=(0,0,.3)
    for f,c_,r_,d_ in K:
        o.location=c_;o.scale=r_;o.color=(d_,1,1,1)
        for p_ in('location','scale','color'):o.keyframe_insert(p_,frame=f)
    S.linear(o);vis(o,int(K[0][0]),int(K[-1][0]));return o
OM=volmat('ORANGE_CLOUD',(1.,.48,.11),'ball',(3.2,3.2,3.2),.40,.70)
cloud('CLOUD',OM,[(42,(1.0,1.78,1.62),(.06,.06,.06),0),(48,(1.08,1.76,1.62),(.16,.18,.14),7),(80,(1.18,1.80,1.52),(.34,.36,.34),4.2),(120,(1.26,1.95,1.36),(.46,.56,.50),2.9),(156,(1.32,2.10,1.18),(.56,.74,.66),2.0),(180,(1.40,2.25,.92),(.66,.92,.74),1.05),(215,(1.5,2.45,.70),(.78,1.1,.70),.45),(260,(1.6,2.7,.6),(.9,1.3,.7),0)])
BM=volmat('BREATH',(.93,.95,1.),'ball',(2.4,2.4,2.4),.36,.66)
for f0,n_,cut in((-14,38,0),(16,38,0),(33,16,1)):
    d0=10. if not cut else 6.;cloud('BREATH',BM,[(f0,(1.03,1.76,1.55),(.02,.02,.02),0),(f0+3,(.99,1.79,1.555),(.045,.045,.04),d0*2),(f0+9,(.88,1.87,1.56),(.09,.10,.085),d0*1.1),(f0+n_*.6,(.80,1.93,1.585),(.13,.15,.12),d0*.35),(f0+n_,(.76,1.98,1.62),(.17,.19,.15),0)])

F3=list(range(48,190,3));n=3000;t0=rng.uniform(46,162,n);u=rng.uniform(.75,1.45,n);p0=np.array([tuple(NOZ+(target(min(a,156))-NOZ)*b) for a,b in zip(t0,u)])+rng.normal(0,.05,(n,3));v0=np.c_[rng.normal(.35,.18,n),rng.normal(.06,.16,n),rng.normal(-.1,.1,n)]
ph=ballistic(p0,v0,t0,F3,street,e=.0,fr_=.0,drag=3.2);swarm('ORANGE_RAIN',F3,ph,(.0006+rng.gamma(1.6,.0005,n))[:,None]*np.array([[.7,.7,1.5]]),PM,None,'oct',a=48,on=np.array([(t0<=f)*1. for f in F3]))
STN=RL.orange_stain(0.,center=(1.45,2.0));me=STN.data;n=len(me.vertices);cv=np.empty(n*3,'f');me.vertices.foreach_get('co',cv);cv=cv.reshape(-1,3)
for A,B,d_ in PRESS:
    k=d_>-.03;xs_=A[k];ys_=B[k]
    if len(xs_):
        c_=np.c_[xs_,ys_][::7];near=(np.abs(cv[:,None,0]-c_[None,:,0])<.013)&(np.abs(cv[:,None,1]-c_[None,:,1])<.013);cv[near.any(1),2]-=.08
me.vertices.foreach_set('co',cv.ravel());me.update()
for f,v in((1,0),(50,0),(80,.30),(120,.70),(165,1.)):STN.color=(1,1,1,v);STN.keyframe_insert('color',frame=f)
S.linear(STN)
ice=S.mat('ICE_DUST',(.86,.9,.96),.35)
def kick(name,f,x,y,n,sx,sy,up,vy=0.,big=1.):
    Fk=list(range(f,f+44,2));p=np.c_[rng.normal(x,sx,n),rng.normal(y,sy,n),np.full(n,gb(x,y)+.03)];a=rng.uniform(0,6.28,n);s_=rng.gamma(2,.4,n);v=np.c_[np.cos(a)*s_,np.sin(a)*s_+vy,rng.gamma(2.2,up,n)]
    swarm(name,Fk,ballistic(p,v,np.zeros(n),Fk,street,e=.05,fr_=.4,drag=1.5),big*(rng.gamma(1.6,.0024,n)+.0012)[:,None]*np.ones((1,3)),ice,rng.uniform(0,20,n),'oct',a=f)
for i,(f,x,y,a,_s) in enumerate(STEP):kick(f'K{i}',f,x,y,70,.05,.08,.35,.3)
kick('K_SLIDE',148,1.72,4.2,420,.14,.18,.45,-1.4);kick('K_FALL',FALL,1.70,4.85,1300,.16,.20,.85,.4,1.3);kick('K_TORCH',HIT,LND.x,LND.y,220,.03,.03,.5,-.4);kick('K_TORCH2',HIT+11,troll(HIT+11).x,troll(HIT+11).y,90,.03,.03,.32,-.3)
SMK=volmat('SNOWSMOKE',(.93,.95,1.),'ball',(2.6,2.6,2.6),.40,.66)
cloud('SNOWSMOKE',SMK,[(FALL-1,(1.70,4.80,.12),(.12,.12,.08),0),(FALL+3,(1.70,4.84,.20),(.34,.38,.20),5),(FALL+18,(1.68,4.88,.30),(.55,.62,.34),1.6),(FALL+48,(1.62,4.95,.38),(.8,.95,.42),0)])

FL=list(range(8,62,3));n=46;t0=rng.uniform(10,40,n);yy=rng.uniform(1.92,2.28,n);A=np.c_[rng.uniform(.56,.62,n),yy,1.575+rng.uniform(-.02,.03,n)];B=np.c_[rng.uniform(.18,.40,n),yy+rng.uniform(-.2,.1,n),rng.uniform(1.25,1.46,n)];Pp=[]
for f in FL:
    t=((f-t0)/26)[:,None];tc_=np.clip(t,0,1);q=A+(B-A)*tc_;q[:,2]=A[:,2]+(B[:,2]-A[:,2])*tc_[:,0]**1.7;q[:,1]+=.012*np.sin(f*.4+t0);q+=np.minimum(t,0)*np.array([-.25,0,-.75]);q+=np.maximum(t-1,0)*np.array([0,0,-.7]);Pp.append(q)
swarm('FLAKES_IN',FL,Pp,(rng.uniform(.0014,.0032,n))[:,None]*np.ones((1,3)),ice,rng.uniform(0,3,n),'oct',a=8,b=60)

for c in('丰田_整','丰田_碎窗','丰田_撞后'):C[c].hide_render=False;C[c].hide_viewport=False
for o in C['丰田_整'].objects:o.hide_render=True;o.hide_viewport=True
gr=O['丰田_碎玻璃和熊']
for o in list(C['丰田_碎窗'].objects):
    if o is not gr:vis(o,BANG)
for o in C['丰田_撞后'].objects:vis(o,1,BANG-1)
TMAT=Matrix.Translation((3.2,2.8,.03));GUN=V(1.60,5.0,.72);HITP=V(2.95,4.1,1.32)
fl=S.light('MUZZLE','POINT',GUN,0,(1.,.62,.25),.05)
for f,e in((BANG-1,0),(BANG,900),(BANG+1,260),(BANG+2,0)):fl.data.energy=e;fl.data.keyframe_insert('energy',frame=f)
S.linear(fl.data,True)
dv=HITP-GUN;tm=S.mat('TRACER',(1,.6,.2),.5,emit=(1.,.62,.24),strength=60);co=[];F=[]
for a,rr in((0.,.0008),(.25,.0035),(1.,.0022)):
    for b in range(6):co.append((math.cos(b*1.0472)*rr,math.sin(b*1.0472)*rr,a))
for a in range(2):
    for b in range(6):F.append((a*6+b,a*6+(b+1)%6,(a+1)*6+(b+1)%6,(a+1)*6+b))
tr=mesh_obj('TRACER',co,F,tm);tr.location=GUN;tr.rotation_mode='QUATERNION';tr.rotation_quaternion=zq(dv);tr.scale=(1,1,dv.length);vis(tr,BANG,BANG+1)

A_=O['车_丰田_撞后'].data;kb={tuple(round(x,3) for x in p.center) for p in O['车_丰田_碎窗'].data.polygons};tri=[]
for p in A_.polygons:
    if tuple(round(x,3) for x in p.center) in kb:continue
    q=[A_.vertices[i].co+p.normal*.006 for i in p.vertices];tri+=[(q[0],q[i],q[i+1]) for i in range(1,len(q)-1)]
wm=S.mat('CRAZED',(.93,.96,.97),.35,emit=(.9,.95,1),strength=.10);nt=wm.node_tree;b=nt.nodes['Principled BSDF'];vo=nt.nodes.new('ShaderNodeTexVoronoi');vo.feature='DISTANCE_TO_EDGE';vo.inputs['Scale'].default_value=85;tc=nt.nodes.new('ShaderNodeTexCoord');nt.links.new(tc.outputs['Object'],vo.inputs['Vector']);rp=nt.nodes.new('ShaderNodeValToRGB');rp.color_ramp.elements[0].color=(.25,.32,.33,1);rp.color_ramp.elements[1].color=(.95,.98,1,1);rp.color_ramp.elements[1].position=.09;nt.links.new(vo.outputs[0],rp.inputs[0]);nt.links.new(rp.outputs[0],b.inputs['Base Color'])
pane=mesh_obj('PANE_WHITE',[TMAT@v for t in tri for v in t],[(3*i,3*i+1,3*i+2) for i in range(len(tri))],wm);vis(pane,BANG,BANG+3)

car=O['车_丰田_碎窗'];car.hide_viewport=False;bpy.context.view_layer.update();ce=car.evaluated_get(bpy.context.evaluated_depsgraph_get())
hx=np.arange(2.0,4.4,.04);hy=np.arange(3.6,6.6,.04);HF=np.zeros((len(hx),len(hy)))
for i,x in enumerate(hx):
    for j,y in enumerate(hy):
        h=ce.ray_cast(V(x-3.2,y-2.8,2.),V(0,0,-1));HF[i,j]=max(h[1].z+.03 if h[0] else -9,gb(x,y))
def carfloor(p):
    i=np.clip(((p[:,0]-hx[0])/.04).round().astype(int),0,len(hx)-1);j=np.clip(((p[:,1]-hy[0])/.04).round().astype(int),0,len(hy)-1);return HF[i,j]+.004
ar=np.array([((t[1]-t[0]).cross(t[2]-t[0])).length for t in tri]);ar/=ar.sum();T3=np.array([[tuple(TMAT@v) for v in t] for t in tri])
def pane_pts(n):
    k=rng.choice(len(tri),n,p=ar);u=rng.uniform(0,1,(n,2));s=u.sum(1)>1;u[s]=1-u[s];return T3[k,0]+(T3[k,1]-T3[k,0])*u[:,:1]+(T3[k,2]-T3[k,0])*u[:,1:]
GF=list(range(BANG+3,BANG+75,2));gm=bpy.data.materials.get('钢化玻璃粒');n=950;p=pane_pts(n);d=np.linalg.norm(p-np.array(HITP),axis=1);v=np.array([0,.7,.71])*rng.gamma(2,.45,n)[:,None]*np.exp(-d*1.1)[:,None]*1.7+rng.normal(0,.28,(n,3));v[:,1]+=.55+rng.uniform(0,.9,n);t0=BANG+3+d*14+rng.uniform(0,4,n)
swarm('GLASS_BURST',GF,ballistic(p,v,t0,GF,carfloor,e=.28,fr_=.95),rng.uniform(.005,.0125,n)[:,None]*rng.uniform(.6,1.2,(n,3)),gm,rng.uniform(3,25,n),a=BANG+4)

def split(o,keep,name):
    me=o.data.copy();bm=bmesh.new();bm.from_mesh(me);bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.material_index not in keep],context='FACES');bm.to_mesh(me);bm.free();q=O.new(name,me);C['丰田_碎窗'].objects.link(q);q.parent=o.parent;q.matrix_parent_inverse=o.matrix_parent_inverse.copy();q.matrix_basis=o.matrix_basis.copy();return q
bear=split(gr,(1,2,3,4),'BEAR_SEAT');gg=split(gr,(0,),'GRAINS');gr.hide_render=True;vis(bear,BANG)
me=gg.data;nv=len(me.vertices);co=np.empty(nv*3,'f');me.vertices.foreach_get('co',co);co=co.reshape(-1,3).astype(float);par=np.arange(nv);e=np.empty(len(me.edges)*2,dtype=np.int32);me.edges.foreach_get('vertices',e);e=e.reshape(-1,2)
for _ in range(12):
    m_=np.minimum(par[e[:,0]],par[e[:,1]]);np.minimum.at(par,e[:,0],m_);np.minimum.at(par,e[:,1],m_)
ids,inv=np.unique(par,return_inverse=True);cnt=np.bincount(inv);ctr=np.stack([np.bincount(inv,co[:,k])/cnt for k in range(3)],1);n=len(ids);p1=pane_pts(n)-np.array([3.2,2.8,.03]);p1=p1[np.argsort(p1[:,1])];p0=np.empty_like(p1);p0[np.argsort(ctr[:,1])]=p1
t0=BANG+4+rng.uniform(0,10,n);dur=rng.uniform(9,20,n);G2=list(range(BANG+4,BANG+36,2));CO=[]
for f in G2:
    t=np.clip((f-t0)/dur,0,1)[:,None];q=p0+(ctr-p0)*t;q[:,2]=p0[:,2]+(ctr[:,2]-p0[:,2])*t[:,0]**2+.10*4*t[:,0]*(1-t[:,0])*(.3+.7*np.sin(ids*7.)**2);CO.append(co-ctr[inv]+q[inv])
shapes(gg,G2,CO);vis(gg,BANG+4)

S.amber_level(0,1)
for i,f in enumerate(range(AMB,N+2,15)):S.amber_level(1 if i%2==0 else 0,f)
m_,L_=S._amber();S.linear(m_.id_data,True)
for o in L_:S.linear(o.data,True)

DR.street(level=.7,frames=N);DR.falling_snow(N,((.55,.6,0),(4.6,8.,3.2)),420,avoid='hearse');DR.frost('前门玻璃_左',.30)
def aL(n,loc,look,e,col,size):
    o=S.light(n,'AREA',loc,e,col,size,look);o.visible_camera=False;return o
if '灯_丰田车内' in O:
    l=O['灯_丰田车内'];l.location=(-.25,1.05,1.42) if l.parent else (2.95,3.85,1.45);l.data.energy=.5
rk=aL('K_STREETLAMP',(-.9,8.2,5.2),(2.6,3.8,.8),120,(1.,.50,.17),.25)
S.key(rk.data,'energy',[(1,0),(170,0),(BANG+4,120),(N,120)],'LINEAR')
w=sc.world
if w and w.node_tree:
    for n_ in w.node_tree.nodes:
        if n_.type=='BACKGROUND' and not n_.inputs[1].is_linked:n_.inputs[1].default_value*=.12

CK=[dict(f=1,pos=(.045,2.375,1.522),look=(.50,2.085,1.548),lens=85),
 dict(f=36,pos=(.065,2.360,1.530),look=(.52,2.075,1.552),lens=85),
 dict(f=74,pos=(.090,2.345,1.536),look=(.60,2.025,1.560),lens=74),
 dict(f=98,pos=(.20,2.265,1.546),look=(.88,1.96,1.54),lens=54),
 dict(f=115,pos=(.40,2.155,1.550),look=(1.15,2.06,1.46),lens=42),
 dict(f=126,pos=(.54,2.150,1.555),look=(1.42,2.42,1.10),lens=38),
 dict(f=139,pos=(.70,2.10,1.50),look=(1.62,3.20,.48),lens=36),
 dict(f=152,pos=(.86,2.03,1.18),look=(1.68,3.95,.24),lens=38),
 dict(f=163,pos=(.96,1.99,.82),look=(1.66,4.30,.24),lens=40),
 dict(f=172,pos=(1.02,1.98,.52),look=(1.58,3.30,.15),lens=40),
 dict(f=182,pos=(1.05,2.18,.34),look=(1.60,3.05,.14),lens=38),
 dict(f=194,pos=(1.10,3.05,.36),look=(1.70,4.35,.20),lens=36),
 dict(f=206,pos=(1.12,4.42,.64),look=(2.05,5.05,.55),lens=34),
 dict(f=215,pos=(1.24,5.38,1.02),look=(2.80,4.20,1.10),lens=34),
 dict(f=228,pos=(1.55,5.98,.92),look=(2.80,4.42,.98),lens=36),
 dict(f=246,pos=(2.02,6.25,.74),look=(2.74,4.55,.92),lens=40),
 dict(f=270,pos=(2.38,5.95,1.26),look=(2.93,4.08,1.12),lens=45),
 dict(f=296,pos=(2.62,5.64,1.42),look=(2.94,3.95,1.12),lens=50),
 dict(f=330,pos=(3.02,5.50,1.45),look=(2.93,3.92,1.12),lens=55)]
S.camera_path(cam,CK,hand=.45,seed=4)
T.shake_camera(cam,FALL,.016,8);T.shake_camera(cam,BANG,.03,12)
look.wear(1.0,skip=('地','碎冰','PEPPER','JET','CLOUD','BREATH','CRAZED','TRACER','ICE_DUST','DR_','torch'))
look.haze(.006,box=((-3.5,-3.,.0),(5.,9.,3.4)))
look.lowkey(key=['TORCH','MUZZLE','灯_丰田黄','K_STREETLAMP','灯_丰田车内','灯_育空_近光'],fill=.06)
for n_ in('灯_育空_近光L','灯_育空_近光R'):O[n_].data.energy*=.16
for m in bpy.data.materials:
    if m.node_tree and any(k in m.name for k in('BADGES','车牌','umberplates','牌照_')):
        for b in[x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED']:
            for q in list(b.inputs['Base Color'].links):m.node_tree.links.remove(q)
            b.inputs['Base Color'].default_value=(.012,.012,.012,1);b.inputs['Emission Strength'].default_value=0
look.camera(cam,focus=[(1,V(.49,2.09,1.545)),(60,V(.52,2.07,1.55)),(100,V(.95,1.95,1.55)),(122,V(1.35,2.3,1.0)),(136,V(1.65,3.2,.08)),(152,V(1.75,4.1,.08)),(165,V(1.68,4.6,.1)),(171,V(1.5,2.98,.1)),(183,V(1.47,2.62,.1)),(196,V(1.7,4.2,.08)),(BANG,V(2.9,4.17,1.2)),(246,V(2.7,4.95,.85)),(270,V(2.95,4.2,1.2)),(N,V(2.92,3.95,1.15))],depth=.22,frames=(1,N))
cam.data.clip_start=.045
sc.frame_set(1)
T.finish(cam)
