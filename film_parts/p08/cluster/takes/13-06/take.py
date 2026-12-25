"""render script"""
import bpy,bmesh,sys,os,math,numpy as np
ROOT=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..')); sys.path.insert(0,os.path.join(ROOT,'lib'))
import json, s12kit as K, text3d as T, s13kit as X, stack13, dress13 as Q, look
from mathutils import Vector,Matrix,Quaternion
HERE=os.path.dirname(os.path.abspath(__file__)); D=bpy.data; N=510
S=K.start(N); X.state(spilled=True); X.clock(1,55,40,frames=N)
sys.path.insert(0,os.path.join(ROOT,'lib','props')); import teaware as TW; TW.dress()
old_=set(D.objects); Q.floor(); Q.table(avoid=[(.40,9.96,.13)]); dressed=[o for o in D.objects if o not in old_ and not o.parent]; TUBE,RIG=Q.tube(); WARM=Q.warm(power=16,color=(1,.74,.50))
F=lambda t:1+round(t*30)
HIT=151
TZ=.7352
import time; _t=[time.time()]
def tick(n):
    if os.environ.get('TICK'): print('MSG',n,round(time.time()-_t[0],1),flush=True)

def bake(o,path,fr,vals,kind=1):
    """render script"""
    vals=np.asarray(vals,float).reshape(len(fr),-1); ad=o.animation_data_create()
    if not ad.action: ad.action=D.actions.new(o.name)
    for i in range(vals.shape[1]):
        c=ad.action.fcurve_ensure_for_datablock(o,path,index=i); k=c.keyframe_points; k.clear(); k.add(len(fr)); co=np.empty(len(fr)*2); co[::2]=fr; co[1::2]=vals[:,i]
        k.foreach_set('co',co); k.foreach_set('interpolation',[kind]*len(fr)); c.update()
def show(o,f0,f1=None):
    fr=[0,f0]+([f1] if f1 else []); v=[1,0]+([1] if f1 else []); bake(o,'hide_render',fr,v,0); bake(o,'hide_viewport',fr,v,0)
def gone(o,f): bake(o,'hide_render',[0,f],[0,1],0); bake(o,'hide_viewport',[0,f],[0,1],0)
def link(o): S.collection.objects.link(o); return o
def qmul(a,b):
    w,x,y,z=a.T; W,X_,Y,Z=b.T
    return np.stack([w*W-x*X_-y*Y-z*Z,w*X_+x*W+y*Z-z*Y,w*Y-x*Z+y*W+z*X_,w*Z+x*Y-y*X_+z*W],1)
def qaxis(ax,an): ax=ax/np.maximum(np.linalg.norm(ax,axis=1,keepdims=True),1e-9); return np.concatenate([np.cos(an/2)[:,None],ax*np.sin(an/2)[:,None]],1)
def nlerp(a,b,t): s=np.sign((a*b).sum(1,keepdims=True)); s[s==0]=1; q=a+(b*s-a)*t; return q/np.linalg.norm(q,axis=1,keepdims=True)
def smooth(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)

CELL=.04; NX,NY=200,312; HP=os.path.join(HERE,'height.npy')
if os.path.exists(HP): HF=np.load(HP)/1000.
else:
    bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); HF=np.zeros((NX,NY)); MC={}
    def pts(me):
        """render script"""
        n=len(me.vertices); V=np.empty(n*3); me.vertices.foreach_get('co',V); V=V.reshape(-1,3); me.calc_loop_triangles(); t=np.empty(len(me.loop_triangles)*3,int); me.loop_triangles.foreach_get('vertices',t); t=t.reshape(-1,3); a,b,c=V[t[:,0]],V[t[:,1]],V[t[:,2]]
        k=np.clip(np.ceil(np.maximum(np.linalg.norm(b-a,axis=1),np.linalg.norm(c-a,axis=1))/.02),1,400).astype(int); out=[V]
        for q in np.unique(k):
            m=k==q
            if q>1: u,v=[x.ravel() for x in np.meshgrid(np.linspace(0,1,q+1),np.linspace(0,1,q+1))]; g=u+v<=1.0001; u,v=u[g][None,:,None],v[g][None,:,None]; out.append((a[m][:,None]*(1-u-v)+b[m][:,None]*u+c[m][:,None]*v).reshape(-1,3))
        return np.concatenate(out)
    for o in dg.objects:
        if o.type!='MESH' or o.hide_render or not o.data.polygons: continue
        if o.data.name not in MC: MC[o.data.name]=pts(o.data)
        M=np.array(o.matrix_world); q=MC[o.data.name]@M[:3,:3].T+M[:3,3]; q=q[(q[:,2]<2.0)&(q[:,2]>0)&(np.abs(q[:,0])<3.99)&(q[:,1]>0)&(q[:,1]<12.47)]
        np.maximum.at(HF,(((q[:,0]+4)/CELL).astype(int),(q[:,1]/CELL).astype(int)),q[:,2])
    if os.environ.get('SAVE_HF'): np.save(HP,(HF*1000).round().astype('uint16'))
def hf(p):
    i=np.clip(((p[:,0]+4)/CELL).astype(int),0,NX-1); j=np.clip((p[:,1]/CELL).astype(int),0,NY-1); return HF[i,j]
def hf1(x,y): return HF[int((x+4)/CELL),int(y/CELL)]
tick('机位：一条线')

G=np.array([.40,9.96,TZ]); MZ=np.array([.489,10.061,.752])
CK=[
 (0   ,(-.415,10.030,1.060),(.505,9.862,.748),61,(.37,9.94,.757),10),
 (1.8 ,(-.385,10.045,1.045),(.505,9.861,.750),61,(.37,9.94,.757),10),
 (3.5 ,(-.355,10.060,1.030),(.510,9.857,.755),61,(.37,9.94,.757),10),
 (4.3 ,(-.395,10.050,1.030),(.68,9.72,.90),57,(.45,9.90,.78),7),
 (5.05,(-.500,10.080,1.06),(1.12,9.27,1.33),50,(1.35,9.15,1.3),4.5),
 (5.7 ,(-.640,10.200,1.12),(.98,9.42,1.10),49,(1.1,9.35,1.1),4.5),
 (6.4 ,(-.820,10.300,1.23),(.55,9.84,.94),49,(.5,9.9,.9),4.5),
 (7.6 ,(-1.03,10.18,1.40),(.40,9.95,1.02),48,(.4,9.95,.95),4),
 (9.0 ,(-1.04,9.42,1.47),(.38,9.98,1.07),47,(.35,9.95,.95),4),
 (10.4,(-.66,8.62,1.42),(.38,10.0,1.03),47,(.35,9.95,.92),4),
 (11.8,(.02,8.28,1.27),(.42,10.0,.94),50,(.42,10.0,.86),4.5),
 (13.1,(.52,8.50,1.12),(.48,10.02,.85),56,(.48,10.03,.80),6),
 (14.4,(.80,8.90,1.00),(.50,10.05,.79),64,(.50,10.05,.765),9),
 (15.7,(.95,9.22,.945),(.503,10.055,.772),70,(.50,10.055,.76),12),
 (17.0,(1.02,9.46,.905),(.503,10.055,.767),74,(.50,10.055,.76),13)]
fr=np.arange(1,N+1); kf=[1+k[0]*30 for k in CK]
def track(v,sig=7):
    e=30; f=np.arange(1-e,N+1+e).astype(float); y=K._spline(kf,[np.atleast_1d(q) for q in v],np.clip(f,1,N))
    for s,i0,i1 in((-1,e,e+1),(1,N+e-1,N+e-2)):
        vel=y[i0]-y[i1]; idx=np.arange(e) if s<0 else np.arange(N+e,N+2*e); y[idx]=y[i0]+vel*np.abs(idx-i0)[:,None]
    x=np.arange(-20,21); g=np.exp(-.5*(x/sig)**2); g/=g.sum()
    return np.stack([np.convolve(y[:,a],g,'same')[e:-e] for a in range(y.shape[1])],1)
CP,CL,CM,CF,CA=[track([k[i] for k in CK]) for i in(1,2,3,4,5)]
amp=.30+.70*smooth(HIT-10,HIT+20,fr)-.60*smooth(380,450,fr)
for a in range(3): CP[:,a]+=amp*(.007*K.noise(N,61+a,.5)+.0022*K.noise(N,71+a,2.2))
rot=np.stack([amp*(.16*K.noise(N,81+a,.6)+.07*K.noise(N,91+a,2.6)) for a in range(3)],1)
def jolt(f0,a,dec,seed):
    r=np.random.default_rng(seed); t_=np.maximum(fr-f0,0)/30; return (a*np.exp(-t_*30/dec)*(1-np.exp(-t_*40)))[:,None]*np.stack([g*np.sin(2*math.pi*w*t_+p) for g,w,p in zip(r.choice((-1.2,1.2),3),(4.1,3.4,4.7),(0,.5,-.4))],1)
LAND=HIT+22
rot+=jolt(HIT,.25,3,5)+jolt(LAND,.6,8,6); CP+=jolt(HIT,.003,3,7)+jolt(LAND,.009,8,8)
cd=D.cameras.new('CAM'); cam=link(D.objects.new('CAM',cd)); S.camera=cam; cd.sensor_width=36; cd.clip_start=.01; cd.clip_end=100; cd.dof.use_dof=True; cd.dof.aperture_ratio=1.33; cam.rotation_mode='QUATERNION'
CQ=[]
for i in range(N):
    q=(Vector(CL[i])-Vector(CP[i])).to_track_quat('-Z','Y')
    for a,x in zip('XYZ',rot[i]): q=q@Matrix.Rotation(math.radians(x),3,a).to_quaternion()
    if CQ and q.dot(CQ[-1])<0: q.negate()
    CQ.append(q)
bake(cam,'location',fr,CP); bake(cam,'rotation_quaternion',fr,[tuple(q) for q in CQ]); bake(cd,'lens',fr,CM)
tick('桌子在抖')

shk=smooth(-20,1,fr)*(1-smooth(84,108,fr)); shk=shk*(.8+.2*np.sin(fr*.9)); shk+=.15*np.where(fr>=HIT,np.exp(-(fr-HIT)/4.),0)+1.6*np.where(fr>=LAND,np.exp(-(fr-LAND)/9.),0)
tb=np.stack([np.random.default_rng(20+a).normal(0,1,N) for a in range(3)],1)*np.array([.00045,.00045,.00025])*shk[:,None]
for o in [D.objects['茶桌']]+dressed+[o for c in('15_茶具和桌上东西','茶泼了_13场砸桌后') for o in D.collections[c].all_objects if not o.parent and '水滴' not in o.name]: bake(o,'delta_location',fr,tb)

sys.path.insert(0,HERE); import tea
D.objects['茶水'].hide_render=D.objects['茶水'].hide_viewport=True; F_=tea.field(); water,_=tea.build([(1,tea.end_front(F_))],rings=[(.30,9.93,f) for f in(-6,14,33,52,74)],speed=[(1,1),(84,1),(108,0),(LAND-1,0),(LAND,2),(LAND+30,0)],name='茶水_抖')

TW.ripple(1,only=['茶杯_客2','茶杯_客1'],kind='hum',until=100,hz=21,amp=.0003); TW.ripple(LAND,kind='knock',amp=.0045,slosh=(.8,.7))
rc=np.random.default_rng(77)
for n_c,rad in(('茶杯_客1',.017),('茶杯_客2',.017),('茶杯3',.013),('茶杯4',.013),('茶杯5',.013),('公道杯',.022)):
    o=D.objects.get(n_c)
    if not o: continue
    z_=np.zeros(N); rx,ry=np.zeros(N),np.zeros(N)
    for f0,k in((LAND,1.),(LAND+9,.55)):
        f0+=int(rc.integers(0,3)); t_=np.maximum(fr-f0,0)/30; v0=.42*k*rc.uniform(.8,1.2); z_+=np.clip(v0*t_-4.9*t_*t_,0,1); e=.24*k*np.exp(-t_/.22)*(fr>=f0)*np.minimum(t_*12,1); a=rc.uniform(0,6.28); w=2*math.pi*rc.uniform(4.2,5.6); rx+=e*np.sin(w*t_)*math.cos(a); ry+=e*np.sin(w*t_+.6)*math.sin(a)
    z_+=rad*np.sin(np.hypot(rx,ry)); bake(o,'delta_location',fr,tb+np.stack([0*z_,0*z_,z_],1)); bake(o,'delta_rotation_euler',fr,np.stack([rx,ry,0*rx],1))
tick('枪：只是')

Z=np.load(os.path.join(HERE,'avalanche.npz')); AP=Z['p'].astype(float); AQ=Z['q'].astype(float)/32767; AQ/=np.linalg.norm(AQ,axis=2,keepdims=True); GN=Z['gun']; NA=len(AP); AT=np.arange(HIT,HIT+NA)
gun=Q.pistol((G[0],G[1]),2.30); r1=np.random.default_rng(31); creep=np.cumsum(np.where(r1.random(N)<.35,r1.uniform(0,1,N),0)*shk*(fr<112)); creep/=creep[111]; GX=np.stack([np.cos(GN[:,2]),np.sin(GN[:,2])],1)*(.0275*np.clip((GN[:,2]-2.30)/(GN[-1,2]-2.30),0,1))[:,None]; GN=GN.copy(); GN[:,:2]+=GX
gd=np.array([-.745,-.667]); loc=np.zeros((N,3)); eul=np.zeros((N,3)); s_=np.where(fr<HIT,np.clip(shk,0,1),0)
for i in range(N):
    g=GN[int(np.clip(fr[i]-HIT,0,NA-1))]; b=(1-creep[i])*.012+0; lif=np.clip(np.sin(np.clip((fr[i]-HIT-20)/16,0,1)*math.pi),0,1)*.006
    loc[i]=(g[0]+gd[0]*b+r1.normal(0,.0005)*s_[i]+tb[i,0],g[1]+gd[1]*b+r1.normal(0,.0005)*s_[i]+tb[i,1],TZ+abs(r1.normal(0,.0011))*s_[i]+lif)
    eul[i]=(r1.normal(0,.014)*s_[i],r1.normal(0,.010)*s_[i],g[2]-.30*(1-np.clip((g[2]-2.30)/(GN[-1,2]-2.30),0,1))+math.radians(-3.6*(1-creep[i])+r1.normal(0,.5)*s_[i]))
bake(gun,'location',fr,loc); bake(gun,'rotation_euler',fr,eul)

T.speak('他','小伙子，你跟建平是一间宿舍的？',start=30,dur=78,light=False); T.speak('佟瑶','爸！',start=140,dur=37,light=False); T.speak('佟瑶','你可拉倒吧！',start=179,dur=44,light=False)
T.speak('佟瑶','他一个外人都替建平哥想到这儿了，',start=232,dur=94,light=False); T.speak('佟瑶','你是他亲舅舅！',start=334,dur=52,light=False)

from props import calculator as CA
CF_=177; CAT=(1.35,10.62,0); CRZ=.35
calc=CA.build((1.9,6.9,1.45),0,number='1600000'); seq=['88888888','317','2300000','481600','99999999','0','70162348','1600000']; rr=np.random.default_rng(4); f=HIT-1; ev=[(1,'1600000')]
while f<CF_-2: ev.append((f,seq[int(rr.integers(len(seq)))])); f+=int(rr.integers(2,4))
CA.show(calc,ev); info=CA.smash(calc,CF_,at=CAT,rz=CRZ,kind='floor',pre=0); hp,hq=np.array(info['hit'][0]),np.array(info['hit'][1])
PRE=14; cp_,cq_=Z['cp'].astype(float),Z['cq'].astype(float); t=np.arange(HIT-PRE+1,CF_+1); cp_,cq_=cp_[:len(t)].copy(),cq_[:len(t)].copy()
for i in range(1,len(cq_)):
    if (cq_[i]*cq_[i-1]).sum()<0: cq_[i]*=-1
if (hq*cq_[-1]).sum()<0: hq=-hq
u=np.clip((t-(CF_-9))/9,0,1)**1.4; cp_+=(hp-cp_[-1])*u[:,None]; cq_=cq_*(1-u[:,None])+hq*u[:,None]; cq_/=np.linalg.norm(cq_,axis=1,keepdims=True)
calc.rotation_mode='QUATERNION'; bake(calc,'location',[1,t[0]-1,*t],np.vstack([[1.9,6.9,-5]]*2+[cp_])); bake(calc,'rotation_quaternion',t,cq_)
if os.environ.get('TICK'): print('MSG 计算器',info['radius'],info['end'],info['sounds'],flush=True)

objs=stack13.build(); IM=Z['m']; moved=np.linalg.norm(AP[-1]-AP[0],axis=1)>.004; spd=np.zeros((NA,len(objs))); spd[1:]=np.linalg.norm(np.diff(AP,axis=0),axis=2)*30; rt=np.random.default_rng(12)
for i in range(1,NA): s_=np.sign((AQ[i]*AQ[i-1]).sum(1)); s_[s_==0]=1; AQ[i]*=s_[:,None]
hot=np.where(spd[8:46].max(0)>2.2)[0]; burst=rt.choice(hot,26,replace=False); bfr={int(i):int(8+np.argmax(spd[8:46,i]>2.0)) for i in burst}
for i in(1381,1405,1460,1589): burst=np.append(burst[burst!=i],i); bfr[i]=int(8+np.argmax(spd[8:46,i]>2.0))
for i in np.where(spd.max(0)>9)[0]: burst=np.append(burst[burst!=i],i); bfr[int(i)]=max(1,int(np.argmax(spd[:,i]>5))-1)
for i,o in enumerate(objs):
    if not moved[i]: continue
    o.rotation_mode='QUATERNION'; ch=np.nonzero(np.abs(np.diff(AP[:,i],axis=0)).sum(1)+np.abs(np.diff(AQ[:,i],axis=0)).sum(1)>2e-4)[0]; a=max(0,ch.min()-1) if len(ch) else 0; e=min(NA,(ch.max() if len(ch) else 1)+2)
    bake(o,'location',AT[a:e],AP[a:e,i]); bake(o,'rotation_quaternion',AT[a:e],AQ[a:e,i])
    if i in bfr: gone(o,HIT+bfr[i])

for n_o in('盖碗_歪','盖碗盖_扣着','盖碗托_泼'):
    for o in [D.objects[n_o],*D.objects[n_o].children_recursive]: gone(o,LAND+5)

from props import cash as CASH
THIN=[CASH._bundle(f'薄钱捆{i}',1800+i,nl=13,bend=CASH.BEND[i%8]*.35,twist=CASH.TW[i%8]*.5,thick=.48,bands=1,fit=(.0790,.0340,.0056)) for i in range(8)]
for m_ in THIN: m_.transform(Matrix.Translation((0,0,-.0057))); m_.update()
r2=np.random.default_rng(90); npair=0
for i,o in enumerate(objs):
    e3=AP[-1,i]
    if not moved[i] or i in bfr or e3[2]<.30 and math.hypot(e3[0]-.6,e3[1]-9.6)>.65 or math.hypot(e3[0]-.45,e3[1]-9.95)>1.5: continue
    f0=HIT+int(np.argmax(spd[:,i]>.6)); f1=max(f0+4,LAND+int(r2.integers(0,8))); npair+=1; o.data=THIN[int(IM[i])]; q_=o.copy(); S.collection.objects.link(q_); q_.name='钱捆_上半'; q_.data=THIN[(int(IM[i])+3)%8]; q_.animation_data_clear(); q_.parent=o; q_.matrix_parent_inverse=Matrix(); q_.rotation_mode='XYZ'
    dx,dy,a_=np.clip(r2.normal(0,1,3),-1.8,1.8)*(.017,.009,.13); bake(q_,'location',[f0,f1,f1+9],[(0,0,.0114),(dx*.3,dy*.3,.0125),(dx,dy,.0114)]); bake(q_,'rotation_euler',[f0,f1,f1+9],[(0,0,0),(0,0,a_*.3),(0,0,a_)])
tick(f'成对 {npair}')

e_=AP[-1]; q=AQ[-1]; keep_=np.array([i not in bfr for i in range(len(objs))]); HF0=HF.copy()
def rotv(q,v): w,u=q[...,:1],q[...,1:]; t_=2*np.cross(u,v); return v+w*t_+np.cross(u,t_)
for lx in np.linspace(-.08,.08,7):
    for ly in np.linspace(-.036,.036,4):
        c_=e_+rotv(q,np.broadcast_to(np.array([lx,ly,.012]),e_.shape)); c_=c_[keep_&(c_[:,2]<1.9)]; np.maximum.at(HF,(np.clip(((c_[:,0]+4)/CELL).astype(int),0,NX-1),np.clip((c_[:,1]/CELL).astype(int),0,NY-1)),c_[:,2])

def fling(p,v,w,n=60):
    P_,Q_=[],[]; q=Quaternion(); p=np.array(p); v=np.array(v)
    for f in range(n):
        P_.append(p.copy()); Q_.append(tuple(q))
        for s in range(4):
            v[2]-=9.81/120; v*=.996; n_p=p+v/120; h=hf(n_p[None])[0]+.003
            if n_p[2]<h: n_p[2]=h; v=v*np.array([.5,.5,-.3]); w=w*.5
            p=n_p; q=q@Quaternion(Vector(w).normalized(),float(np.linalg.norm(w))/120)
    return np.array(P_),np.array(Q_)
for i,j in enumerate(burst):
    cu=D.curves.new('崩开的橡皮筋','CURVE'); cu.dimensions='3D'; cu.bevel_depth=.0014; cu.bevel_resolution=1; sp=cu.splines.new('BEZIER'); sp.bezier_points.add(5); sp.use_cyclic_u=True
    for k,b in enumerate(sp.bezier_points): a=k/6*6.283; b.co=(.036*math.cos(a)*rt.uniform(.6,1.2),.026*math.sin(a)*rt.uniform(.6,1.2),rt.uniform(-.008,.008)); b.handle_left_type=b.handle_right_type='AUTO'
    cu.materials.append(D.materials[f'橡皮筋{i%4}']); o=link(D.objects.new('崩开的橡皮筋',cu)); o.rotation_mode='QUATERNION'; f0=bfr[int(j)]; a,b=fling(AP[f0,j],(rt.normal(-.8,1.1),rt.normal(.9,1.1),rt.uniform(1.2,3.4)),rt.normal(0,14,3)); t=np.arange(HIT+f0,HIT+f0+60); bake(o,'location',t,a); bake(o,'rotation_quaternion',t,b); show(o,HIT+f0)

bm_=stack13.bill_material()
NOTE=[]; gx,gy=17,5; u_,v_=np.meshgrid(np.linspace(-1,1,gx),np.linspace(-1,1,gy),indexing='ij'); ii=np.arange(gx*gy).reshape(gx,gy); fc=np.stack([ii[:-1,:-1],ii[1:,:-1],ii[1:,1:],ii[:-1,1:]],-1).reshape(-1,4).tolist()
def curl(A,sk,di,ed,tw):
    """render script"""
    s_=np.linspace(-1,1,161); th=A/2*(s_+sk*(s_*s_-.33))+ed*np.clip((s_-.45)/.55,0,1)**1.5; d_=.078*(s_[1]-s_[0]); X_=np.cumsum(np.cos(th))*d_; Z_c=np.cumsum(np.sin(th))*d_; X_-=X_[80]; Z_c-=Z_c.mean()
    q=np.clip(u_+di*v_,-1,1); x=np.interp(q,s_,X_)+(u_+di*v_-q)*.078; return np.stack([x-di*v_*.078*math.cos(A/4),v_*.0332*(1-.03*np.abs(u_)),np.interp(q,s_,Z_c)+tw*u_*v_*.010+.0014*np.sin(u_*7+sk*9)*v_],-1).reshape(-1,3)
for m in range(24):
    r=np.random.default_rng(300+m); g=r.choice((-1,1)); A=math.radians(30+90*m/23); c0=curl(g*math.radians(r.uniform(6,26)),r.uniform(-.5,.5),r.uniform(-.1,.1),r.uniform(-.35,.35),r.uniform(-.5,.5)); c1=curl(g*A,r.uniform(-.8,.8),r.uniform(-.35,.35),r.uniform(-1.1,1.1),r.uniform(-1,1)); c2=curl(-g*A*.55,r.uniform(-.8,.8),r.uniform(-.35,.35),r.uniform(-.9,.9),r.uniform(-1.4,1.4))
    me=D.meshes.new(f'飞钞{m}'); me.from_pydata(c0.tolist(),[],fc); ul=me.uv_layers.new(name='UV'); vi=np.empty(len(me.loops),int); me.loops.foreach_get('vertex_index',vi); ul.data.foreach_set('uv',np.stack([(u_+1)/2,(v_+1)/2],-1).reshape(-1,2)[vi].ravel()); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); me.materials.append(bm_)
    tmp=D.objects.new('_k',me); tmp.shape_key_add(name='Basis')
    for nm,cc in(('屈',c1),('反',c2)): tmp.shape_key_add(name=nm,from_mix=False).data.foreach_set('co',cc.astype('f').ravel())
    D.objects.remove(tmp); NOTE.append(me)
rk=np.random.default_rng(555)
def flap(me,f0,f1,end):
    """render script"""
    t=np.arange(f0-3,f1+4,3); w,p=rk.uniform(1.6,3.2),rk.uniform(0,6.28); y=np.sin(t/30*w*2*math.pi+p)*(.75+.25*np.sin(t*.13+p)); fl=1-smooth(end-2,end+12,t)*(1-rk.uniform(.0,.30))
    bake(me.shape_keys,'key_blocks["屈"].value',t,np.clip(.55+.5*y,0,1)*fl); bake(me.shape_keys,'key_blocks["反"].value',t,np.clip(-y-.25,0,1)*(1-smooth(end-2,end+8,t)))
rb=np.random.default_rng(2024); pp,vv0,st=[],[],[]
def puff(f,c,ce,sp,vm,vs,sg): pp.append(np.array(ce)+rb.normal(0,1,(c,3))*sp); vv0.append(np.array(vm)+rb.normal(0,1,(c,3))*vs); st.append(f+rb.uniform(0,1,c)*sg)
for j in burst: f0=bfr[int(j)]; vb=(AP[f0+1,j]-AP[f0,j])*30; puff(HIT+f0,13,AP[f0,j],(.05,.05,.03),(vb[0]*.5,vb[1]*.5,3.2),(1.1,1.1,1.1),4)
puff(LAND,60,(.75,9.75,.95),(.25,.2,.05),(-.6,.7,3.6),(1.1,1.0,.9),12); puff(LAND+8,60,(.35,10.0,.95),(.25,.2,.05),(-.7,.3,3.6),(1.1,1.0,.9),16); puff(LAND+4,40,(1.0,9.35,.6),(.3,.2,.1),(-.6,.2,3.8),(1.0,1.0,.9),16)
NB=sum(map(len,pp)); puff(HIT+3,60,(1.35,9.15,1.5),(.2,.2,.1),(-.8,.8,1.2),(.9,.9,.8),20); puff(LAND,130,(.5,9.9,.95),(.35,.25,.06),(-.4,.2,2.2),(1.0,1.0,.9),24); puff(LAND+4,60,(1.0,9.35,.7),(.3,.25,.1),(-.3,.2,2.4),(1.0,1.0,.9),20)
p=np.concatenate(pp); v=np.concatenate(vv0); st=np.concatenate(st); n=len(p); v[:,2]=np.maximum(v[:,2],1.2); Z_=np.tile([0,0,1.],(n,1))
om=np.where(rb.random(n)<.4,rb.uniform(7,13,n)*np.where(rb.random(n)<.5,1,-1),0); fw=rb.uniform(4.2,7.5,n); ph=rb.uniform(0,6.28,n); head=rb.uniform(0,6.28,n); hw_=rb.normal(0,1.1,n); vt=np.where(np.arange(n)<NB,rb.uniform(.42,.80,n),rb.uniform(.12,.32,n)); an=rb.uniform(0,6.28,n); roll=rb.uniform(0,6.28,n); rest=np.zeros(n); q_prev=np.tile([1.,0,0,0],(n,1)); lift=rb.uniform(.004,.012,n)
flatq=qmul(qaxis(Z_,rb.uniform(0,6.28,n)),qaxis(np.stack([np.ones(n),rb.normal(0,.05,n),np.zeros(n)],1),np.where(rb.random(n)<.5,math.pi,0)+rb.normal(0,.05,n)))
FR=np.arange(HIT,N+1); OP=np.zeros((len(FR),n,3)); OQ=np.zeros((len(FR),n,4)); dt=1/60; wav=[(np.random.default_rng(40+i).normal(0,1.6,3),np.random.default_rng(60+i).uniform(0,6.28,3),np.random.default_rng(80+i).normal(0,1.5)) for i in range(5)]
for fi,f in enumerate(FR):
    OP[fi]=p; OQ[fi]=q_prev; cp=CP[f-1]; envl=smooth(HIT,HIT+20,f)*(1-smooth(270,395,f))
    vc=np.array([.35,9.75])
    for s in range(2):
        on=(f+s/2>=st)&(rest==0); ts=(f+s/2)/30
        rel=p[:,:2]-vc; rr=np.linalg.norm(rel,axis=1)+1e-6; wind=np.zeros((n,3)); tg=np.stack([-rel[:,1],rel[:,0]],1)/rr[:,None]; k_=np.minimum(rr/.8,1)*np.exp(-(rr/2.4)**2)
        wind[:,:2]+=tg*(.95*envl*k_)[:,None]-rel*.12*envl; wind[:,2]+=envl*(.95*np.exp(-(rr/2.0)**2)-.05)*np.where(p[:,2]>1.9,.1,1)
        for kv,phv,om_ in wav: ar=p@kv+om_*ts; wind+=np.stack([np.sin(ar+phv[0]),np.cos(ar+phv[1]),.5*np.sin(ar+phv[2])],1)*(.10+.17*envl)
        sp=np.linalg.norm(v-wind,axis=1); kd=1.7+.75*sp; acc=(wind-v)*kd[:,None]; acc[:,2]-=kd*vt
        side=np.stack([-np.sin(head),np.cos(head),np.zeros(n)],1); swing=np.cos(fw*ts+ph); acc+=side*(swing*2.6)[:,None]; acc[:,2]+=1.1*np.abs(swing)-.7
        r_=p-cp; dc=np.linalg.norm(r_,axis=1)+1e-6; c_=dc<.42; acc[c_]+=r_[c_]/dc[c_][:,None]*(.42-dc[c_])[:,None]*260
        v=np.where(on[:,None],v+np.clip(acc,-60,60)*dt,v); p=np.where(on[:,None],p+v*dt,p)
        c_=on&(p[:,2]>2.30); p[c_,2]=2.30; v[c_,2]=-.15
        for a_,lo_,hi in((0,-3.9,3.9),(1,.1,12.42)): b=(p[:,a_]<lo_)|(p[:,a_]>hi); v[b,a_]*=-.3; p[:,a_]=np.clip(p[:,a_],lo_,hi)
        h=hf(p)+lift; dn=on&(p[:,2]<=h)&(f-st>10); deep=dn&(h-p[:,2]>.05); v[deep,:2]*=-.4; p[deep,:2]+=v[deep,:2]*dt*3; dn&=~deep; p[dn,2]=h[dn]; rest[dn]=f
        an=an+om*dt*on*np.clip(sp/vt*.8,.5,1.8); head=head+hw_*dt*on
    pit=np.where(om!=0,an,.85*np.sin(fw*ts+ph+1.2)); rl=.35*np.sin(fw*.63*ts+roll); q=qmul(qmul(qaxis(Z_,head),qaxis(np.tile([1.,0,0],(n,1)),pit)),qaxis(np.tile([0,1.,0],(n,1)),rl))
    rs_=rest>0; q[rs_]=nlerp(q_prev[rs_],flatq[rs_],.35); sgn=np.sign((q*q_prev).sum(1)); sgn[sgn==0]=1; q_prev=q*sgn[:,None]
print('MSG 钞票',n,'最后还在飞',int((rest==0).sum()),'第390帧在飞',int(((rest==0)|(rest>390)).sum()))
CH=[K.mesh(f'纸屑{k}',[(x*(.004+.002*k),y*(.0025+.001*k),.0008*((k+j)%3)) for j,(x,y) in enumerate(((-1,-.8),(.2,-1),(1,-.3),(.7,.9),(-.6,1)))],[(0,1,2,3,4)],K.mat('纸屑13',(.42,.39,.30),.9)) for k in range(4)]
for c in CH: c.hide_render=c.hide_viewport=True
for i in range(n):
    a=max(0,int(math.ceil(st[i]))-HIT); b=len(FR) if rest[i]==0 else min(len(FR),int(rest[i])-HIT+16); ix=np.arange(a,b,2)
    if ix[-1]!=b-1: ix=np.append(ix,b-1)
    me=NOTE[int(rk.integers(24))].copy() if i<NB else CH[i%4].data
    if i<NB: flap(me,int(FR[a]),int(FR[b-1]),rest[i] if rest[i]>0 else 9999)
    o=link(D.objects.new('飞钞',me)); o.rotation_mode='QUATERNION'; bake(o,'location',FR[ix],OP[ix,i]); bake(o,'rotation_quaternion',FR[ix],OQ[ix,i]); show(o,FR[a]+1)
tick('灯：砸')

F0,F1=372,476; t=np.arange(F0,N+1); u=np.clip((t-F0)/(F1-F0),0,1); w_=2*math.pi*3.1; am=.16*(1-u)**.8+.0; sw=np.sin(w_*u+.4); end=np.array([MZ[0]+.012,MZ[1]+.004,TZ+.034]); yaw_=-1.2+math.pi/2+.35
side=np.array([math.cos(yaw_),math.sin(yaw_)]); z0=1.72; path=np.zeros((len(t),3)); path[:,:2]=end[:2]+np.outer(am*(sw-math.sin(w_+.4)*u),side)+np.outer(.10*(1-u)**1.3,[-.3,-.6]); path[:,2]=end[2]+(z0-end[2])*(1-u)**1.02+.035*(1-u)**.5*np.cos(2*(w_*u+.4))*(u<1)*np.clip((1-u)*6,0,1)
tl_=.62*np.cos(w_*u+.4)*np.clip((1-u)*5,0,1); set_=np.where(t>F1,.05*np.sin((t-F1)*.55)*np.exp(-(t-F1)/7),0); last=link(D.objects.new('最后一张',NOTE[3].copy())); flap(last.data,F0,N,F1-8); last.data.materials.clear(); last.data.materials.append(bm_); last.rotation_mode='QUATERNION'
qs=[tuple(Quaternion((0,0,1),yaw_+.5*(1-a))@Quaternion((0,1,0),-b+.10+c)@Quaternion((1,0,0),.12*math.sin(5*a)*(1-a)+.07)) for a,b,c in zip(u,tl_,set_)]; bake(last,'location',t,path); bake(last,'rotation_quaternion',t,qs); show(last,F0)

fl=np.ones(N)
for a,b,k in((0,2,-.30),(22,24,-.55),(24,26,.20),(26,29,-.45),(31,32,-.30),(38,39,-.25)): fl[(fr>=HIT+a)&(fr<HIT+b)]=1+k
t=np.arange(1,N+1); k0=np.clip(t-1,0,999); k1=np.clip(t-HIT,0,999); k2=np.clip(t-LAND,0,999); b0=np.array(RIG.rotation_euler)
y=.006*np.sin(k0*.16)+.012*np.sin(k1*.19)*np.exp(-k1/60)+.115*np.sin(k2*.185)*np.exp(-k2/120); z_=.05*np.sin(k2*.071)*np.exp(-k2/150); bake(RIG,'rotation_euler',t,np.stack([b0[0]+y,b0[1]+y*.18,b0[2]+z_],1))
op=smooth(HIT-2,LAND+6,fr); bake(TUBE.data,'energy',fr,(TUBE.data.energy*(1-op)+16*op)*fl); bake(TUBE.data,'spread',fr,math.radians(88)*(1-op)+math.pi*op); bake(TUBE,'rotation_euler',fr,np.stack([-.48+.13*op,0*fr,0*fr],1))
em=D.materials['灯管亮着'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength']; b=em.default_value
for f in range(HIT-1,HIT+42): em.default_value=b*float(fl[f-1]); em.keyframe_insert('default_value',frame=f)
K.interp(D.materials['灯管亮着'].node_tree,'CONSTANT')

fv=[(-1.2,0,0),(2.6,0,0),(2.6,0,.95),(-1.2,0,.95)]; flag=K.mesh('黑旗',fv,[(0,1,2,3)],K.mat('黑旗布',(.003,.003,.003),1)); u=smooth(HIT-2,LAND+6,fr)
for k_ in('visible_camera','visible_diffuse','visible_glossy','visible_transmission','visible_volume_scatter'): setattr(flag,k_,False)
bake(flag,'location',fr,np.stack([0*fr,0*fr+10.35,1.24+1.3*u],1)); show(flag,1,LAND+7)
sl=D.lights.new('钱垛侧光','AREA'); sl.size=.22; sl.color=(1,.80,.55); so=link(D.objects.new('钱垛侧光',sl)); so.location=(1.80,10.55,1.85); so.rotation_euler=(Vector((1.25,9.15,.95))-Vector(so.location)).to_track_quat('-Z','Y').to_euler(); so.visible_camera=False; bake(sl,'energy',fr,11*(1-.8*smooth(LAND,LAND+40,fr)))

gl=D.lights.new('枪边光','AREA'); gl.shape='RECTANGLE'; gl.size=.55; gl.size_y=.05; gl.color=(.86,.96,.93); go=link(D.objects.new('枪边光',gl)); go.location=(1.28,9.80,.98); go.rotation_euler=(Vector((.40,9.96,.75))-Vector(go.location)).to_track_quat('-Z','Y').to_euler(); go.visible_camera=False
ul=D.lights.new('枪顶细光','AREA'); ul.shape='RECTANGLE'; ul.size=.014; ul.size_y=.50; ul.color=(.92,1,.94); uo=link(D.objects.new('枪顶细光',ul)); uo.location=(.20,9.98,1.45); uo.visible_camera=False
el=D.lights.new('枪尾光','AREA'); el.shape='RECTANGLE'; el.size=.40; el.size_y=.08; el.color=(.90,1,.93); eo=link(D.objects.new('枪尾光',el)); eo.location=(-.28,10.80,1.02); eo.rotation_euler=(Vector((.43,10.02,.76))-Vector(eo.location)).to_track_quat('-Z','Y').to_euler(); eo.visible_camera=False; bake(el,'energy',fr,3.4*smooth(360,430,fr))
bake(WARM.data,'energy',fr,5+11*smooth(LAND-2,LAND+12,fr))
gc=D.collections.new('只照枪'); [gc.objects.link(o) for o in gun.children_recursive]; gs=D.collections.new('只照套筒'); [gs.objects.link(o) for o in gun.children_recursive if not o.name.startswith(('枪身','弹匣','扳机'))]
go.light_linking.receiver_collection=gs; uo.light_linking.receiver_collection=gs; eo.light_linking.receiver_collection=gc; bake(ul,'energy',fr,1.5*(1-smooth(HIT+5,LAND,fr))); bake(gl,'energy',fr,1.9*(1-smooth(HIT+5,LAND,fr)))

bl=D.lights.new('钱堆后光','AREA'); bl.size=.25; bl.color=(.88,1,.92); bo=link(D.objects.new('钱堆后光',bl)); bo.location=(.90,11.45,1.35); bo.rotation_euler=(Vector((.35,10.10,.85))-Vector(bo.location)).to_track_quat('-Z','Y').to_euler(); bo.visible_camera=False; bake(bl,'energy',fr,8*smooth(LAND-4,LAND+10,fr)*(1-.45*smooth(300,420,fr)))
def dim(name,k):
    m=D.materials.get(name); p=m and m.node_tree.nodes.get('Principled BSDF')
    if not p: print('MSG 没找到材质',name); return
    q=p.inputs['Base Color']
    if q.is_linked:
        g=m.node_tree.nodes.new('ShaderNodeMix'); g.data_type='RGBA'; g.blend_type='MULTIPLY'; g.inputs[0].default_value=1; m.node_tree.links.new(q.links[0].from_socket,g.inputs[6]); g.inputs[7].default_value=(k,k,k,1); m.node_tree.links.new(g.outputs[2],q)
    else: c=q.default_value; q.default_value=(c[0]*k,c[1]*k,c[2]*k,1)
dim('扫描_桌面',.42); dim('收据纸',.38); dim('旧票子',.5)

Q.finish(cam,[(int(f),tuple(CF[f-1])) for f in (*range(1,N,6),N)],N,keys=['钱垛侧光','枪边光','枪顶细光','枪尾光','钱堆后光'],depth=.16)
for fc in [c for ly in cd.animation_data.action.layers for st_ in ly.strips for b in st_.channelbags for c in b.fcurves if c.data_path=='dof.aperture_fstop']:
    for k in fc.keyframe_points: k.co.y*=1-.42*float(smooth(LAND-10,LAND+15,k.co.x)*(1-smooth(300,400,k.co.x)))
    fc.update()
dn=next(n for n in D.materials['LOOK_HAZE'].node_tree.nodes if n.type=='PRINCIPLED_VOLUME').inputs['Density']
for f,v in((HIT,.006),(LAND+4,.010),(LAND+40,.022),(330,.016),(N,.010)): dn.default_value=v; dn.keyframe_insert('default_value',frame=f)

if os.environ.get('SAVE_PILE'):
    rd=lambda a:[round(float(x),4) for x in a]
    json.dump({"note":"13-06 末帧。bundles:[钱捆网格序号,x,y,z,qw,qx,qy,qz]；bills:[x,y,z,qw,qx,qy,qz,票子网格序号]；gun:[x,y,rz]；calc_smash 是 calculator.smash 的参数，末帧早已停稳","bundles":[[int(IM[i])]+rd(AP[-1,i])+rd(AQ[-1,i]) for i in range(len(objs)) if i not in bfr],"bills":[rd(OP[-1,i])+rd(OQ[-1,i])+[i%10] for i in range(NB) if rest[i]>0],"last_bill":rd(path[-1])+rd(qs[-1]),"calc_smash":{"at":list(CAT),"rz":CRZ,"kind":"floor","frame":CF_},"gun":rd(GN[-1])},open(os.path.join(HERE,'pile_end.json'),'w'))
tick('完')
S.frame_set(1); T.finish(cam)
