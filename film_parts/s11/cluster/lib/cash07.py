"""render script"""
import bpy, os, io, base64, math
import numpy as np
from math import sin, cos, tan, pi
from mathutils import Matrix, Vector, Quaternion
BLEND=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'sets','props_cash.blend')
HB=.205; PHX,PHY=.106,.079; LEAN=.40; FPS=30; SKIP=('钞','皮筋','纸带','箱板','胶带','报纸'); T0=.0135
F=lambda t: 1+t*FPS
def _s(x): x=np.clip(x,0,1); return x*x*(3-2*x)
def _rot(q):
    a,x,y,z=np.moveaxis(q,-1,0); return np.stack([np.stack([1-2*(y*y+z*z),2*(x*y-a*z),2*(x*z+a*y)],-1),np.stack([2*(x*y+a*z),1-2*(x*x+z*z),2*(y*z-a*x)],-1),np.stack([2*(x*z-a*y),2*(y*z+a*x),1-2*(x*x+y*y)],-1)],-2)
def _qm(a,b):
    w,x,y,z=np.moveaxis(a,-1,0); W,X,Y,Z=np.moveaxis(b,-1,0); return np.stack([w*W-x*X-y*Y-z*Z,w*X+x*W+y*Z-z*Y,w*Y-x*Z+y*W+z*X,w*Z+x*Y-y*X+z*W],-1)
def _curve(o,path,ks,idx=0,interp='LINEAR'):
    """render script"""
    ad=o.animation_data_create()
    if not ad.action: ad.action=bpy.data.actions.new(o.name+'_动')
    c=ad.action.fcurve_ensure_for_datablock(o,path,index=idx); ks=sorted({round(F(t),3):float(v) for t,v in ks}.items()); n0=len(c.keyframe_points); c.keyframe_points.add(len(ks)-n0); c.keyframe_points.foreach_set('co',[q for k in ks for q in k])
    e={'CONSTANT':0,'LINEAR':1,'BEZIER':2}[interp]; c.keyframe_points.foreach_set('interpolation',[e]*len(ks)); c.update()
_fr=lambda t: (round(F(t))-1)/FPS
def _show(o,t0,t1):
    ks=[(0,1. if t0 else 0.)]
    if t0: ks.append((_fr(t0),0.))
    if t1: ks.append((_fr(t1),1.))
    _curve(o,'hide_render',ks,interp='CONSTANT'); o.hide_render=bool(t0)
class Cash:
    def __init__(s,HITS,end=13.2):
        assert len(HITS)==13,'钱是13层，HITS 要13个'
        s.H=[float(h) for h in HITS]; s.end=end
        with bpy.data.libraries.load(BLEND) as (a,b): b.texts=['cash07_data']
        t=b.texts[0]; d=np.load(io.BytesIO(base64.b64decode(t.as_string().replace('\n','')))); bpy.data.texts.remove(t)
        s.T=d['T'].astype(float); s.C=d['clips'].astype(float); s.C[...,3:]/=np.linalg.norm(s.C[...,3:],axis=-1,keepdims=True); s.fl=d['floor']; s.dz=d['dz']; s.ph=d['ph'].astype(float); s.N=len(s.T); s.t1=np.full(s.N,99.); s.burst=[]; s.hit=np.zeros(s.N,int)
        sq=lambda k: min(1,(s.H[k+1]-s.H[k])/.55) if k<12 else 1
        for k,i,u in d['burst']: s.burst.append((int(k),int(i),s.H[int(k)]+float(u)*sq(int(k)))); s.t1[int(i)]=s.burst[-1][2]; s.hit[int(i)]=int(k)
        for k,i,u in d['pick']: s.t1[int(i)]=s.H[int(k)]+float(u); s.hit[int(i)]=int(k)
        s._c={}

        dt=1/120; n=int(end/dt)+2; s.pz=np.zeros(n)
        for j in range(n):
            t=j*dt; z=s.ph[0,0]
            for k,h in enumerate(s.H):
                u=min(max((t-h)*60,0),s.ph.shape[1]-1); a=int(u); b=min(a+1,s.ph.shape[1]-1); z+=s.ph[k,a]*(1-u+a)+s.ph[k,b]*(u-a)-s.ph[k,0]
            s.pz[j]=z-.0045-.076*sin(LEAN)
    def z(s,old): return old-.302+HB if old>=.302 else old*HB/.302
    def pose(s,t):
        """render script"""
        key=round(t*240)
        if key in s._c: return s._c[key]
        p=s.C[0,0,:,:3].copy(); q=s.C[0,0,:,3:].copy()
        for k,h in enumerate(s.H):
            u=(t-h)*60
            if u<=0: break
            n=s.C.shape[1]-1; u=min(u,n); a=int(u); b=min(a+1,n); w=u-a; A=s.C[k,a]*(1-w)+s.C[k,b]*w; Z=s.C[k,0]; p+=A[:,:3]-Z[:,:3]; qa=A[:,3:]/np.linalg.norm(A[:,3:],axis=1,keepdims=True); q=_qm(_qm(qa,Z[:,3:]*(1,-1,-1,-1)),q)
        q/=np.linalg.norm(q,axis=1,keepdims=True); r=(p,q,_rot(q))
        if len(s._c)>900: s._c.clear()
        s._c[key]=r; return r
    def floor(s,x,y):
        u=np.clip((np.asarray(x,float)+.215)/.43*86,0,85.999); v=np.clip((np.asarray(y,float)+.161)/.322*64,0,63.999); i,j=u.astype(int),v.astype(int); a,b=u-i,v-j; f=s.fl; return f[j,i]*(1-a)*(1-b)+f[j,i+1]*a*(1-b)+f[j+1,i]*(1-a)*b+f[j+1,i+1]*a*b
    def surfs(s,X,Y,t,skip=None):
        X,Y=np.asarray(X,float),np.asarray(Y,float); p,q,R=s.pose(t); al=s.t1>t
        if skip is not None: al[skip]=False
        I=np.where(al)[0]; h=s.floor(X,Y)
        if not len(I): return h
        p,R,T=p[I],R[I],s.T[I]; n=R[:,:,2]*np.where(R[:,2,2]>0,1,-1)[:,None]; dx=X[:,None]-p[:,0]; dy=Y[:,None]-p[:,1]; nz=np.maximum(n[:,2],.2); dz=(T/2-dx*n[:,0]-dy*n[:,1])/nz; g=np.stack([dx,dy,dz],-1); gx=(g*R[:,:,0]).sum(-1); gy=(g*R[:,:,1]).sum(-1); ok=(abs(gx)<.0335)&(abs(gy)<.0785)&(n[:,2]>.5); z=np.where(ok,p[:,2]+dz-T*.13*np.exp(-(gy/.022)**2),-1); return np.maximum(h,z.max(1))
    def surf(s,x,y,t): return float(s.surfs([x],[y],t)[0])
    def colz(s,t): return float(np.interp(t*120,np.arange(len(s.pz)),s.pz))
    def phone0(s,t): return (PHX,PHY+.004,s.colz(t)+.0045+.076*sin(LEAN)),(LEAN,0,0)

    def build(s,root,phone=None):
        D=bpy.data; S=bpy.context.scene; phone=phone or s.phone0; rnd=np.random.default_rng(4)
        for n in('纸箱_plain','8TH AVE'):
            o=D.objects.get(n)
            for q in (list(o.children_recursive)+[o] if o else []): D.objects.remove(q)
        for o in list(D.objects):
            if o.name.startswith(('橡皮筋','扎钞纸带','旧报纸')): D.objects.remove(o)
        with D.libraries.load(BLEND) as (a,b): b.collections=['钱箱07','钱箱07_零件']
        col,lib=b.collections; S.collection.children.link(col); packs=[o.data for o in sorted(lib.objects,key=lambda o:o.name) if o.name.startswith('钱_捆')]; wads=[o.data for o in sorted(lib.objects,key=lambda o:o.name) if o.name.startswith('钱_沓')]
        for o in list(lib.objects): D.objects.remove(o)
        D.collections.remove(lib)
        for o in col.objects: o.parent=root; o.matrix_parent_inverse=Matrix()
        g=lambda p: sorted((o for o in col.objects if o.name.startswith(p)),key=lambda o:o.name); R={'近墙':g(('箱_近壁','箱_近盖')),'断皮筋':g('皮筋_断'),'报纸':g('箱_报纸'),'散':g(('纸带_底','皮筋_底','箱_碎板')),'盖字':g('箱_盖西')[0],'捆':[],'沓':[],'集合':col}
        for o in R['近墙']: o.visible_camera=False
        def inst(n,me): o=D.objects.new(n,me); col.objects.link(o); o.parent=root; o.rotation_mode='QUATERNION'; return o
        def track(o,ts,P,Q):
            for j in range(3): _curve(o,'location',list(zip(ts,P[:,j])),j)
            Q=Q.copy()
            for i in range(1,len(Q)):
                if Q[i]@Q[i-1]<0: Q[i]*=-1
            for j in range(4): _curve(o,'rotation_quaternion',list(zip(ts,Q[:,j])),j)

        fr=sorted({0}|{f for h in s.H for f in range(int(h*FPS),int((h+.40)*FPS)+2)}); ts=[f/FPS for f in fr]; Ps=[s.pose(t) for t in ts]; PP=np.array([a[0] for a in Ps]); QQ=np.array([a[1] for a in Ps]); vi=rnd.permutation(np.arange(s.N)%len(packs)); fl=rnd.random(s.N)<.5; bset={i for _,i,_ in s.burst}
        flip=np.array([0,0,0,1.])
        for i in range(s.N):
            o=inst('钱捆',packs[vi[i]]); m=[j for j,t in enumerate(ts) if t<=s.t1[i]+.04]; Q=QQ[m,i]; Q=_qm(Q,np.broadcast_to(flip,Q.shape)) if fl[i] else Q; o.scale=(1,1,s.T[i]/T0); track(o,[ts[j] for j in m],PP[m,i],Q); _show(o,None,s.t1[i]); R['捆'].append(o)

        U,V=[a.ravel() for a in np.meshgrid((-.03,0,.03),(-.074,-.037,0,.037,.074))]
        for k,i,t0 in s.burst:
            if math.hypot(*(s.pose(t0)[0][i][:2]-(PHX,PHY)))<.055: continue
            gap=min(.40,(s.H[k+1]-s.H[k]) if k<12 else .45); t0=_fr(t0); du=min(.21,gap*.55)
            for j in range(3):
                o=inst('钱沓',wads[int(rnd.integers(len(wads)))]); lv=1-j; a=t0+(.034,.067,.100)[j]*min(1,gap/.36)+rnd.uniform(0,.012); n=9; P=[];Q=[];tt=[]; p,q,Rm=s.pose(t0); up=1 if Rm[i,2,2]>0 else -1; yaw0=math.atan2(Rm[i,1,1],Rm[i,0,1])-pi/2; dk=rnd.normal(0,.05)
                st=[t0]+[a+du*u/n for u in range(n+1)]; z_=[]; X=[]
                for m,t in enumerate(st):
                    u=0 if m==0 else (m-1)/n; e=u**1.9; (ex,ey,ez),er=phone(t); pz=s.pose(min(t,s.t1[i]))[0][i]; x=pz[0]+(ex-pz[0])*e; y=pz[1]+(ey-pz[1])*e; ty=er[2]; dy=(ty-yaw0+pi/2)%pi-pi/2; w=yaw0+dy*_s(u*1.2)+dk*sin(pi*u); hw=s.T[i]/6; c_,s_=cos(w),sin(w); own=pz[2]+lv*up*up*s.T[i]/3
                    if m<2: zc=own
                    else: zc=max(own-(own-s.surfs([x],[y],t,skip=i)[0]-hw)*_s(u*2.5),s.surfs(x+U*c_-V*s_,y+U*s_+V*c_,t,skip=i).max()+hw+.0006)
                    sc=1-.55*float(_s((u-.55)/.4)); low=ey-.076*cos(er[0]); by=min(max(y-.074,low),y+.074); under=ez+(max(low,by)-ey)*tan(er[0])-.0045
                    if abs(x-ex)<.039+.033*abs(c_)+.078*abs(s_) and y>low-.078*abs(c_)-.033*abs(s_) : sc=min(sc,.35); zc=min(zc,under-hw*sc-.0015)
                    X.append((x,y,zc,w,sc)); tt.append(t)
                for m,(x,y,zc,w,sc) in enumerate(X): P.append((x,y,zc)); u=max(0,(m-1)/n); Q.append(tuple(Quaternion((0,0,1),w)@Quaternion((1,0,0),.05*sin(pi*min(1,u*1.6))*(1 if m>1 and sc>.9 else 0)*(-1 if y>phone(t0)[0][1] else 1))))
                track(o,tt,np.array(P),np.array(Q)); o.scale=(1,1,s.T[i]/T0)
                _curve(o,'scale',[(t,x[4]*s.T[i]/T0) for t,x in zip(tt,X)],2); _show(o,t0,max(t0+.034,tt[-1])); R['沓'].append(o)

        bt={(k,i):t for k,i,t in s.burst}
        for n,o in enumerate(R['断皮筋']):
            k,i=o['k'],o['i']; t0=_fr(bt[(k,i)]); kb=o.data.shape_keys; fr_=[b.frame for b in kb.key_blocks]; nc=len(fr_)-(12-k); e=t0+(nc-1)/60; ks=[(0,fr_[0]),(t0,fr_[0]),(e,fr_[nc-1])]; done=k; zk=[(0,0.)]; z=0.
            for kk in range(k+1,13):
                d=float(s.dz[n,kk]-s.dz[n,kk-1]); a,b=s.H[kk]+.03,s.H[kk]+.12
                if a<e:
                    zk+=[(a+(b-a)*w,z+d*w*w) for w in(0,.25,.5,.75,1)]; z+=d; done=kk
                else:
                    if done>k and ks[-1][1]==fr_[nc-1]: t9=max(e,zk[-1][0]); ks+=[(t9,fr_[nc-1]),(t9+.034,fr_[nc-1+done-k])]; zk+=[(t9,z),(t9+.034,0.)]; z=0.; a=max(a,t9+.035); b=max(b,a+.06)
                    f0=fr_[nc-1+kk-1-k]; f1=fr_[nc-1+kk-k]; ks+=[(a+(b-a)*w,f0+(f1-f0)*w*w) for w in(0,.25,.5,.75,1)]
            if z and ks[-1][1]==fr_[nc-1]: t9=max(e,zk[-1][0]); ks+=[(t9,fr_[nc-1]),(t9+.034,fr_[-1])]; zk+=[(t9,z),(t9+.034,0.)]
            _curve(kb,'eval_time',ks)
            if len(zk)>1: _curve(o,'location',zk,2)
            _show(o,t0,None)

        for o in g('纸带_底'):
            x,y=o.location.x,o.location.y; a=np.linspace(0,2*pi,9)[:-1]; X=np.append(x+.05*np.cos(a),x); Y=np.append(y+.03*np.sin(a),y); t=0.
            while t<s.end and (s.surfs(X,Y,t)-s.floor(X,Y)).max()>.004: t+=1/FPS
            f=min(1,.0035/max(1e-4,o['高'])); _curve(o,'scale',[(0,f),(t+.05,f)]+[(t+.05+u,f+(1-f)*(1-math.exp(-u*7)*cos(u*26))*.85) for u in np.linspace(.03,.7,18)],2)
        bpy.context.view_layer.update(); return R
