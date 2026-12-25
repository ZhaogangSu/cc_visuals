"""render script"""
import bpy,sys,os,json,math,numpy as np
H=os.path.dirname(os.path.abspath(__file__)); sys.path.append(os.path.join(H,'..','..','parts')); import gaiwan as G
from mathutils import Vector as V,Quaternion
def fast():
    st=.12; R_=np.arange(8,72,st); Z_=np.arange(20,72,st); p=G.P_['bowl'][G.P_['bowl'][:,1]>6]; A,B=p[:-1],p[1:]; D=B-A; T=np.empty((len(R_),len(Z_)))
    for i,r in enumerate(R_):
        q=np.stack([np.full(len(Z_),r),Z_],-1); t=np.clip(((q[:,None]-A)*D).sum(-1)/np.maximum((D*D).sum(-1),1e-12),0,1); d=np.sqrt((((q[:,None]-A)-t[...,None]*D)**2).sum(-1)).min(1); y=q[:,1:2]; c=((A[:,1]>y)!=(B[:,1]>y))&(q[:,:1]<A[:,0]+(y-A[:,1])/np.where(D[:,1]==0,1e-9,D[:,1])*D[:,0]); T[i]=np.where(c.sum(1)%2==1,-d,d)
    old=G.sdf
    def sdf(Q):
        th=np.arctan2(Q[:,1],Q[:,0]); a,h=G.wob('bowl',th); r=np.hypot(Q[:,0],Q[:,1])/(1+a); z=Q[:,2]-h*G.SMOOTH(0,48,Q[:,2]); x=np.clip((r-R_[0])/st,0,len(R_)-1.001); y=np.clip((z-Z_[0])/st,0,len(Z_)-1.001); i,j=x.astype(int),y.astype(int); u,v=x-i,y-j; return (T[i,j]*(1-u)+T[i+1,j]*u)*(1-v)+(T[i,j+1]*(1-u)+T[i+1,j+1]*u)*v
    q=G.lid_points(40)+[25,0,55]; print('INFO 查表误差',float(np.abs(old(q)-sdf(q)).max())); G.sdf=sdf
def put(g,AZ,shift,deg):
    """render script"""
    lid=g['lid']; az=AZ-g['bowl'].rotation_euler.z; xy=shift*np.array([math.cos(az),math.sin(az)]); x=math.radians(deg)*np.array([-math.sin(az),math.cos(az)]); M=G.tiltm(*x,.7); z=G.drop(G.lid_points(360),M,xy,75.)
    lid.rotation_mode='QUATERNION'; lid.location=V((*xy,z))*.001; lid.rotation_quaternion=G.Matrix(M.tolist()).to_quaternion(); lid['pose']='斜搭'; lid['tilt']=[float(v) for v in x]; lid['yaw']=.7; lid['xy']=[float(v) for v in xy]; lid['z']=float(z); return dict(推开=shift,翘=deg,高=round(float(z),2))
ZC=9.3
def scan(P,az):
    """render script"""
    u=np.array([math.cos(az),math.sin(az)]); w=np.array([-u[1],u[0]])
    def f(s,th):
        M=G.tiltm(*(math.radians(th)*w),.7); z=G.drop(P,M,s*u,80.); q=P@M.T+[*(s*u),z]; d=G.sdf(q); k=q[d<.10][:,:2]@u; C=M@np.array([0,0,ZC])+[*(s*u),z]; return float(C[2]),float(C[:2]@u-(k.min()+k.max())/2),z
    return f
def bake(HIT=193,GO=229,EDGE_=280,end=300,AZ=math.radians(188),s0=19.,out=17.,creep=19.,amp=.60):
    fast(); S=bpy.context.scene; env=lambda s:.55+.30*float(G.SMOOTH(0,6.2,s))+.35*math.exp(-((s-3.5)/.5)**2)+.30*math.exp(-((s-5.7)/.45)**2); SM=lambda x:(lambda t:t*t*(3-2*t))(min(1,max(0,x)))
    G.pose_lid=lambda *a,**k:''; g=G.build(pose='斜搭',level_mm=1.5); lid=g['lid']; az=AZ-g['bowl'].rotation_euler.z; P=G.lid_points(300); f=scan(P,az)
    ths=np.arange(-27,-8,.5); th0=float(ths[int(np.argmin([f(s0,x)[0] for x in ths]))]); e=[f(s0,x)[1] for x in(th0,)]
    T=np.arange(-20,24.1,4.); SS=[]
    for x in T:
        lo,hi=17.,27.
        for _ in range(9): m=(lo+hi)/2; lo,hi=(m,hi) if f(m,x)[1]<0 else (lo,m)
        SS.append((lo+hi)/2)
    SS=np.convolve(np.r_[SS[0],SS,SS[-1]],[.25,.5,.25],'valid'); print('INFO 开头',s0,th0,'重心离支线',e,'平衡线',[(float(a),round(float(b),2)) for a,b in zip(T,SS)])
    b=put(g,AZ,s0,th0); hits=G.rattle(lid,1,HIT-2,[(k,amp*env(k/30)) for k in range(1,HIT)]); K=[]
    for k in range(1,HIT-1): S.frame_set(k); K.append((k,list(lid.location),list(lid.rotation_quaternion)))
    lid.animation_data_clear(); u=np.array([math.cos(az),math.sin(az)]); w=np.array([-u[1],u[0]]); PF=G.lid_points(720); prev=Quaternion(K[-1][2]); gap=[]; lift=None; tea=G.TEA+1.5
    for k in [HIT]+list(range(GO-1,end+1)):
        x=(k-GO)/(EDGE_-GO); a=SM(x)**1.15; th=th0+(out-th0)*a+(creep-out)*max(0,(k-EDGE_)/(end-EDGE_))**1.6; lead=SM(x/.62); s=s0+(float(np.interp(th,T,SS))-s0)*lead
        if k>EDGE_: th+=.28*math.sin((k-EDGE_)*.62)*math.exp(-(k-EDGE_)/11)
        M=G.tiltm(*(math.radians(th)*w),.7+.05*a); z=G.drop(PF,M,s*u,80.); q=PF@M.T+[*(s*u),z]; gap.append(float(G.sdf(q).min())); r=np.hypot(q[:,0],q[:,1])<44
        if lift is None and k>=GO and q[r,2].min()>tea: lift=k
        Q=G.Matrix(M.tolist()).to_quaternion(); Q.make_compatible(prev); prev=Q; K.append((k,[s*u[0]*.001,s*u[1]*.001,z*.001],list(Q)))
        if k in(HIT,GO+17,GO+34,EDGE_,end): print('INFO 帧',k,'推开',round(s,2),'倾',round(th,1),'z',round(z,2),'缝',round(gap[-1],3),'重心离支线',round(f(s,th)[1],2),'里沿',round(float(q[(q[:,:2]@u).argmin(),2]),1),'茶面',round(tea,1))
        if k==HIT:
            d=G.sdf(q); c=q[d<.45]; an=np.degrees(np.arctan2(c[:,1],c[:,0])); crev=[]
            for b0 in np.unique(np.round(an)): i=np.round(an)==b0; crev.append([float(b0),*[float(v) for v in c[i][np.argmin(d[d<.45][i])]]])
    json.dump(dict(keys=K,hits=hits,before=str(b),after='推开 %.1f 外倾 %.0f'%(s,th),lift=lift,crev=crev,HIT=HIT,GO=GO,EDGE=EDGE_),open(os.path.join(H,'lid.json'),'w'),ensure_ascii=False); print('INFO 完',b,'磕碰',len(hits),'离水',lift,'最小缝',min(gap),'暗缝点',len(crev),[c[0] for c in crev])
if __name__=='__main__': bake()
