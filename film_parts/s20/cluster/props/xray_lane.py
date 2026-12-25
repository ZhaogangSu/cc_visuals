

import bpy,bmesh,math,random,os,sys
import numpy as np
from mathutils import Vector,Matrix,noise
pi=math.pi; D=bpy.data

ZB=.75
RO=.030
Y0=2.27
TH=.0026
BW=.343
LOOP=4*Y0+2*pi*RO
CY=1.66
CZ=1.352
SL=.594
XW=.36
NI,NJ=5,22

def _keys(idb,path,frames,vals,index=0):
    """render script"""
    ad=idb.animation_data or idb.animation_data_create()
    if ad.action is None: ad.action=D.actions.new(idb.name+'_anim')
    a=ad.action; fc=a.fcurve_ensure_for_datablock(idb,path,index=index); fc.keyframe_points.clear(); n=len(frames); fc.keyframe_points.add(n)
    c=np.empty(n*2,np.float32); c[0::2]=frames; c[1::2]=vals; fc.keyframe_points.foreach_set('co',c); fc.keyframe_points.foreach_set('interpolation',np.full(n,1,np.int32)); fc.update(); return fc
def _get(n):
    o=D.objects.get(n)
    if o is None: raise KeyError(n+' is not in the file: append collection xray_lane first')
    return o
def _fn(g):
    if callable(g): return g
    k=sorted(g); v=[g[i] for i in k]; return lambda f:float(np.interp(f,k,v))
def belt(g,frames=None):
    g=_fn(g); s=bpy.context.scene; F=np.arange(*(frames or (s.frame_start,s.frame_end+1))); o=_get('XL_run'); _keys(o,'location',F,[g(f) for f in F],1); return g
def joint(at):
    _get('XL_joint').location.y=float(at)
def spin(f0,f1,deg,start=0.,rock=1.6,obj='XL_chair_turn'):
    """render script"""
    o=_get(obj); T=f1-f0; F=np.arange(f0,f1+26); u=np.clip((F-f0)/T,0,1); a=deg*(1-(1-u)**2); w=np.clip(F-f1,0,None); a=a-np.sign(deg)*rock*(1-np.exp(-w/3.)*np.cos(w*.55)); _keys(o,'rotation_euler',F,np.radians(start+a),2)
def rollers(f0,f1,deg,which='in'):
    for k,o in enumerate(sorted((o for o in D.objects if o.name.startswith('XL_roller_'+which)),key=lambda o:o.location.y)):
        r=random.Random(k); a=deg*r.uniform(.6,1.3); F=np.arange(f0,f1+1); u=(F-f0)/(f1-f0); _keys(o,'rotation_euler',F,o.rotation_euler.x-np.radians(a*(1-(1-u)**2)),0)
def swap():
    """render script"""
    X=('传送带','带架','铅帘','隧道罩','隧道口黑','机身','螺丝','警示贴','急停','标签','滚筒','边','操作员椅','铭牌'); n=0
    for c in ('X光机','滚筒台','操作员台'):
        for o in (D.collections[c].objects if c in D.collections else ()):
            b=o.name.split('.')[0]
            if b in X or b.startswith('警示贴') or b.startswith('急停'): o.hide_render=o.hide_viewport=True; n+=1
    return n

def _strip_objs(w): return sorted((o for o in D.objects if o.name.startswith('XL_strip_'+w)),key=lambda o:o.name)
def part(f_box_in,box_width,box_height,box_length=.30,speed=.0175,box_x=0.,path=None,z0=None,cam=None,cam_half=(.055,.07,.05),cam_keep=.02,extra=(),frames=None,which='in,out',substeps=16,every=1,corner=.014,verbose=True):
    """render script"""
    s=bpy.context.scene; f0,f1=frames or (s.frame_start,s.frame_end); z0=ZB+.001 if z0 is None else z0
    P_=path or (lambda f:-CY-box_length/2+speed*(f-f_box_in))
    if cam is None: C_=None
    elif callable(cam): C_=cam
    else:
        fr=s.frame_current; T={}
        for f in range(f0-1,f1+2): s.frame_set(f); T[f]=np.array(cam.matrix_world.translation)
        s.frame_set(fr); C_=lambda f:T[min(max(int(math.floor(f)),f0-1),f1)]*(1-(f-math.floor(f)))+T[min(max(int(math.floor(f))+1,f0-1),f1+1)]*(f-math.floor(f))
    half=np.array([[box_width/2,box_length/2,box_height/2]]+[[e[3]/2,e[4]/2,e[5]/2] for e in extra]); off=np.array([[box_x,0,z0+box_height/2]]+[[box_x+e[0],e[1],e[2]+e[5]/2] for e in extra])
    for w in which.split(','):
        O=_strip_objs(w); R=_sim(O,w,f0,f1,P_,C_,half,off,np.array(cam_half)+cam_keep,substeps,corner,every); _bake(O,R,f0,every)
        if verbose: print('XL.part',w,len(O),'strips',f0,f1,'peak lift %.2f m'%float((R[:,:,-1,:,2]-R[:1,:,-1,:,2]).max()))
def _sim(O,w,f0,f1,path,cam,half,off,chalf,sub,corner,every):
    X0=np.stack([np.array(o['x']) for o in O]); lay=np.array([o['layer'] for o in O]); yc=np.array([o['y'] for o in O]); L=np.array([o['length'] for o in O]); n=len(O); sgn=-1 if w=='in' else 1
    P=np.zeros((n,NJ,NI,3)); jj=np.linspace(0,1,NJ); P[...,0]=X0[:,None,:]; P[...,1]=yc[:,None,None]; P[...,2]=CZ-L[:,None,None]*jj[None,:,None]
    dz=L/(NJ-1); dx=(X0[:,-1]-X0[:,0])/(NI-1); V=np.zeros_like(P); top=P[:,:2].copy(); dt=1/30/sub; g=9.81

    part_=[];xs=X0
    for a in range(n):
        q=[]
        for i in range(NI):
            best=None
            for b in range(n):
                if lay[b]!=lay[a] and xs[b,0]-1e-3<=xs[a,i]<=xs[b,-1]+1e-3:
                    u=np.clip((xs[a,i]-xs[b,0])/dx[b],0,NI-1-1e-6); best=(b,int(u),u-int(u))
            q.append(best or (a,min(i,NI-2),float(i-min(i,NI-2))))
        part_.append(q)
    pb=np.array([[c[0] for c in q] for q in part_]); pi0=np.array([[c[1] for c in q] for q in part_]); pw=np.array([[c[2] for c in q] for q in part_])[:,None,:,None]; has=(lay[pb]!=lay[:,None])[:,None,:,None]; side=np.where(lay==0,-1.,1.)[:,None,None,None]
    def dist(A,B,rest,k,wa,wb):
        d=B-A; l=np.sqrt((d*d).sum(-1,keepdims=True))+1e-12; c=d*((l-rest)/l*k); s=wa+wb+1e-9; return c*wa/s,-c*wb/s
    im=np.ones((n,NJ,NI,1)); im[:,:2]=0; rz=dz[:,None,None,None]; rx=dx[:,None,None,None]; rd=np.sqrt(rz*rz+rx*rx)
    def pair(sa,sb,rest,k):
        a,b=dist(P[sa],P[sb],rest,k,im[sa],im[sb]); P[sa]+=a; P[sb]+=b
    S=np.s_; ev=[S[:,i:NJ-1:2] for i in (0,1)]; od=[S[:,i+1:NJ:2] for i in (0,1)]
    def sdf_push(P,V,c,h,vel,r,mu,limit):
        q=P-c; a=np.abs(q)-(h-r); o=np.maximum(a,0); lo=np.sqrt((o*o).sum(-1,keepdims=True)); inn=np.minimum(a.max(-1,keepdims=True),0); d=lo+inn-r-.0022; hit=d<0
        if not hit.any(): return
        nr=o*np.sign(q)/(lo+1e-9); ax=a.copy(); ax[...,0]-=limit; ax=(ax==ax.max(-1,keepdims=True))*np.sign(q); nr=np.where(lo>1e-6,nr,ax)
        P-=np.where(hit,nr*d,0)*(im>0); np.copyto(CN,nr,where=hit); np.copyto(CV,np.broadcast_to(vel,CV.shape),where=hit); CM[:]|=hit; rel=V-vel; t=rel-nr*(rel*nr).sum(-1,keepdims=True); np.subtract(P,np.where(hit,t*dt*mu,0)*(im>0),out=P)
    CN=np.zeros_like(P); CV=np.zeros_like(P); CM=np.zeros((n,NJ,NI,1),bool); out=[]; ph=np.random.default_rng(7 if w=='in' else 8).uniform(0,6.28,(n,2)); pre=0
    for f in range(f0-pre,f1+1):
        for s_ in range(sub):
            ff=f-1+(s_+1)/sub if f>f0 else f0; e=.02; by=path(ff); bv=(path(ff+e)-path(ff-e))/(2*e)*30
            air=.05*np.sin(ff*.11+ph[:,0])+.03*np.sin(ff*.23+ph[:,1])
            V[...,2]-=g*dt; V[...,1]+=air[:,None,None]*dt; V*=1-.55*dt

            Vm=V.copy(); Vm[:,1:-1]=(V[:,:-2]+V[:,2:])*.5; Vm[:,-1]=V[:,-2]; V+=(Vm-V)*min(1,16*dt); Vx=V.mean(2,keepdims=True); V+=(Vx-V)*min(1,14*dt)
            V[im[...,0]==0]=0; Q=P.copy(); P+=V*dt; CM[:]=False
            for it in range(3):
                for a,b in zip(ev,od): pair(a,b,rz,1.)
                for i in (0,1): pair(S[:,:,i:NI-1:2],S[:,:,i+1:NI:2],rx,1.)
                pair(S[:,:-1,:-1],S[:,1:,1:],rd,.45); pair(S[:,:-1,1:],S[:,1:,:-1],rd,.45)

                for k in (1,2):
                    m=(P[:,:-2*k]+P[:,2*k:])*.5-P[:,k:-k]; sl=np.s_[:,k:-k]; kk=(.030,.022)[k-1]; P[sl]+=m*kk*im[sl]; P[:,2*k:]-=m*kk*.5*im[:,2*k:]; P[:,:-2*k]-=m*kk*.5*im[:,:-2*k]
                m=(P[:,:,:-2]+P[:,:,2:])*.5-P[:,:,1:-1]; P[:,:,1:-1]+=m*.35*im[:,:,1:-1]; P[:,:,2:]-=m*.17*im[:,:,2:]; P[:,:,:-2]-=m*.17*im[:,:,:-2]

                tj=np.gradient(P,axis=1); ti=np.gradient(P,axis=2); nn=np.cross(tj,ti); nn/=np.linalg.norm(nn,axis=-1,keepdims=True)+1e-12; nn=nn*np.where(nn[:,:1,:1,1:2]<0,-1,1)
                jx=np.arange(NJ)[None,:,None]; B=P[pb[:,None,:],jx,pi0[:,None,:]]*(1-pw)+P[pb[:,None,:],jx,pi0[:,None,:]+1]*pw
                d_=P-B; gap=(d_*nn).sum(-1,keepdims=True)*side; near=np.exp(-((d_*d_).sum(-1,keepdims=True)/.035**2)); c=np.where(has,np.clip(.0040-gap,0,.0015),0)*.5*near; d_=nn*side*c*im; P+=d_; Q+=d_

                for h,o in zip(half,off): sdf_push(P,V,np.array([o[0],by+o[1],o[2]]),h,np.array([0,bv,0]),min(corner,h.min()*.9),.35,.012)
                if cam is not None:
                    cc=np.array(cam(ff),float); cv=(np.array(cam(ff+.05),float)-np.array(cam(ff-.05),float))/.1*30; sdf_push(P,V,cc,chalf,cv,min(chalf)*.85,.05,0.)
                lo=P[...,2]<ZB+.0025; P[...,2]=np.where(lo,ZB+.0025,P[...,2]); P[...,1]+=np.where(lo,(bv*dt-(P[...,1]-Q[...,1]))*.10,0); P[...,2]=np.minimum(P[...,2],CZ-.002+.004*(np.arange(NJ)<2)[None,:,None]); np.clip(P[...,0],-XW+.002,XW-.002,out=P[...,0]); P[:,:2]=top
            for j in range(2,NJ):
                d=P[:,j]-P[:,j-1]; l=np.sqrt((d*d).sum(-1,keepdims=True))+1e-12; m=dz[:,None,None]*1.004; P[:,j]=np.where(l>m,P[:,j-1]+d*m/l,P[:,j])
            V=(P-Q)/dt; vn=((V-CV)*CN).sum(-1,keepdims=True); V-=np.where(CM,CN*(vn-np.clip(vn,0,.12)),0)
            sp=np.linalg.norm(V,axis=-1,keepdims=True); V*=np.minimum(1,2.6/(sp+1e-9)); V[P[...,2]<ZB+.003]*=.94
        if (f-f0)%every==0 or f==f1: out.append(P.copy())
    return np.stack(out)
def _dress(o,p):
    """render script"""
    tj=np.gradient(p,axis=0); ti=np.gradient(p,axis=1); n=np.cross(tj,ti); n/=np.linalg.norm(n,axis=-1,keepdims=True)+1e-12
    if n[0,0,1]<0: n=-n
    q=p+n*np.array(o['curl']).reshape(NJ,NI)[...,None]; q[...,2]=np.maximum(q[...,2],ZB+.0020); return q
def _bake(O,R,f0,every):
    for k,o in enumerate(O):
        me=o.data
        if me.shape_keys: o.shape_key_clear()
        if o.animation_data: o.animation_data_clear()
        M=np.array(o.matrix_world.inverted())
        for t in range(len(R)):
            kb=o.shape_key_add(name=f't{t:04d}',from_mix=False); q=_dress(o,R[t,k]).reshape(-1,3); q=q@M[:3,:3].T+M[:3,3]; kb.points.foreach_set('co',q.astype(np.float32).ravel()); kb.interpolation='KEY_LINEAR'
        K=me.shape_keys; K.use_relative=False; F=[kb.frame for kb in K.key_blocks]; n=len(F)
        if n>1: _keys(K,'eval_time',[f0,f0+(n-1)*every],[F[0],F[-1]])
        else: K.eval_time=F[0]
def hang():
    """render script"""
    for w in ('in','out'):
        O=_strip_objs(w); X0=np.stack([np.array(o['x']) for o in O]); R=np.zeros((1,len(O),NJ,NI,3));
        for k,o in enumerate(O): R[0,k,...,0]=X0[k]; R[0,k,...,1]=o['y']; R[0,k,...,2]=(CZ-o['length']*np.linspace(0,1,NJ))[:,None]
        _bake(O,R,1,1)
if __name__=='__main__': exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'xray_lane_build.py')).read(),'xray_lane_build.py','exec'))
