import numpy as np
class Me:
    """render script"""
    def __init__(s):s.v=[];s.f=[];s.uv=[];s.um=[];s.A=[];s.C=[];s.mi=[];s.n=0
    def add(s,v,f,uv=None,um=None,A=(0,0,0,0),C=(.15,.155,.15),mat=0,box=True):
        v=np.asarray(v,'f8').reshape(-1,3);k=len(v);s.v.append(v);f=[tuple(int(i)+s.n for i in q) for q in f];s.f+=f;s.mi+=[mat]*len(f)
        s.uv.append(None if uv is None else np.asarray(uv,'f4').reshape(-1,2));s.um.append(np.zeros((k,2),'f4') if um is None else np.asarray(um,'f4').reshape(-1,2))
        s.A.append(np.broadcast_to(np.asarray(A,'f4'),(k,4)).copy());C=np.asarray(C,'f4');C=np.concatenate([C,np.ones(C.shape[:-1]+(1,),'f4')],-1) if C.shape[-1]==3 else C;s.C.append(np.broadcast_to(C,(k,4)).copy());s.n+=k
    def build(s,name,mats,M=None,smooth=35):
        import bpy,math
        V=np.concatenate(s.v);U=[a if a is not None else np.zeros((len(v),2),'f4') for a,v in zip(s.uv,s.v)];U=np.concatenate(U);hasuv=np.concatenate([np.full(len(v),a is not None) for a,v in zip(s.uv,s.v)]);UM=np.concatenate(s.um)
        W=V if M is None else (np.asarray(M)[:3,:3]@V.T).T+np.asarray(M)[:3,3]
        W=np.round(W*2**14)/2**14;me=bpy.data.meshes.new(name);me.from_pydata(W.tolist(),[],s.f);nl=len(me.loops);li=np.empty(nl,'i4');me.loops.foreach_get('vertex_index',li);nf=len(me.polygons);no=np.empty(nf*3,'f4');me.polygons.foreach_get('normal',no);no=no.reshape(-1,3);tot=np.empty(nf,'i4');me.polygons.foreach_get('loop_total',tot)
        ln=np.repeat(no,tot,0);ax=np.abs(ln).argmax(1);P=V[li];box=np.where((ax==0)[:,None],P[:,(1,2)],np.where((ax==1)[:,None],P[:,(0,2)],P[:,(0,1)]))
        L=np.where(hasuv[li][:,None],U[li],box);L=(np.round(L*4096)/4096).astype('f4');a=me.uv_layers.new(name='S');a.data.foreach_set('uv',L.ravel());b=me.uv_layers.new(name='M');b.data.foreach_set('uv',(np.round(UM[li]*8192)/8192).astype('f4').ravel()) if UM.any() else me.uv_layers.remove(b)
        for n,q in(('A',s.A),('C',s.C)):t=me.attributes.new(n,'BYTE_COLOR','POINT');q=np.concatenate(q);q=np.round(q*12)/12 if n=='A' else q;t.data.foreach_set('color',q.astype('f4').ravel())
        if name=='壳_冷凝水珠':me.attributes.remove(me.attributes['A']);me.attributes.remove(me.attributes['C']);me.uv_layers.remove(me.uv_layers['S'])
        for m in mats:me.materials.append(m)
        me.polygons.foreach_set('material_index',s.mi);me.polygons.foreach_set('use_smooth',[True]*nf)
        if smooth and smooth<180:me.set_sharp_from_angle(angle=math.radians(smooth))
        me.update();return me
def grid(o,u,v,nu,nv,flip=False):
    """render script"""
    o,u,v=(np.asarray(q,'f8') for q in(o,u,v));s=np.linspace(0,1,nu+1);t=np.linspace(0,1,nv+1);T,S=np.meshgrid(t,s,indexing='ij');P=o+S[...,None]*u+T[...,None]*v;w=nu+1
    i=(np.arange(nv)[:,None]*w+np.arange(nu)[None]).ravel();f=np.stack((i,i+1,i+w+1,i+w),1)
    return P,(f[:,::-1] if flip else f),S,T
def rbox(a,b,r=.002,seg=2,sub=None):
    """render script"""
    a,b=np.asarray(a,'f8'),np.asarray(b,'f8');c,h=(a+b)/2,(b-a)/2;r=min(r,h.min()*.999);sub=sub or (1,1,1);V=[];F=[];n=0
    def line(hh,k):
        q=[-hh+r*(1-np.cos(t)) for t in np.linspace(0,np.pi/2,seg+1)];core=np.linspace(-hh+r,hh-r,k+1);return np.array(sorted(set(np.round(np.r_[q,core,[-x for x in q]],7))))
    for ax in range(3):
        i,j=(ax+1)%3,(ax+2)%3;li,lj=line(h[i],sub[i]),line(h[j],sub[j])
        for sg in(-1,1):
            Q=np.zeros((len(lj),len(li),3));Q[...,i],Q[...,j]=np.meshgrid(li,lj);Q[...,ax]=sg*h[ax];w=len(li);k=(np.arange(len(lj)-1)[:,None]*w+np.arange(w-1)[None]).ravel();f=np.stack((k,k+1,k+w+1,k+w),1);F.append((f if sg>0 else f[:,::-1])+n);V.append(Q.reshape(-1,3));n+=Q.shape[0]*w
    V=np.concatenate(V);F=np.concatenate(F);core=np.clip(V,-(h-r),h-r);d=V-core;L=np.linalg.norm(d,axis=1,keepdims=True);V=np.where(L>1e-9,core+d/np.maximum(L,1e-9)*np.minimum(L*9,r),V)
    k=np.round(V,6);_,ix,inv=np.unique(k,axis=0,return_index=True,return_inverse=True);inv=inv.ravel();F=inv[F];F=np.array([q for q in F if len(set(q))==4]);return V[ix]+c,F
def tube(path,rad,n=16,cap=True,rfun=None):
    """render script"""
    P=np.asarray(path,'f8');k=len(P);t=np.gradient(P,axis=0);t/=np.linalg.norm(t,axis=1,keepdims=True)+1e-12;up=np.array((0,0,1.)) if abs(t[0][2])<.9 else np.array((1.,0,0));a=np.cross(up,t[0]);a/=np.linalg.norm(a);V=[];UV=[];rad=np.broadcast_to(np.asarray(rad,'f8'),(k,));s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
    for i in range(k):
        a=a-t[i]*(a@t[i]);a/=np.linalg.norm(a);b=np.cross(t[i],a);th=np.linspace(0,2*np.pi,n+1);r=rad[i]*(np.ones(n+1) if rfun is None else rfun(th,s[i]));V.append(P[i]+np.outer(np.cos(th)*r,a)+np.outer(np.sin(th)*r,b));UV.append(np.stack((th*rad.mean(),np.full(n+1,s[i])),1))
    w=n+1;i=(np.arange(k-1)[:,None]*w+np.arange(n)[None]).ravel();F=[tuple(q) for q in np.stack((i,i+1,i+w+1,i+w),1)]
    if cap:F+=[tuple(range(n-1,-1,-1)),tuple(range((k-1)*w,(k-1)*w+n))]
    return np.concatenate(V),F,np.concatenate(UV)
def lathe(prof,n=24,o=(0,0,0),axis='z'):
    """render script"""
    P=np.asarray(prof,'f8');th=np.linspace(0,2*np.pi,n+1);V=np.stack((P[:,0,None]*np.cos(th),P[:,0,None]*np.sin(th),np.repeat(P[:,1,None],n+1,1)),-1);w=n+1;i=(np.arange(len(P)-1)[:,None]*w+np.arange(n)[None]).ravel();F=np.stack((i,i+1,i+w+1,i+w),1);V=V.reshape(-1,3)
    if axis=='y':V=V[:,(0,2,1)]*(1,1,1);F=F[:,::-1]
    if axis=='-y':V=V[:,(0,2,1)]*(1,-1,1)
    if axis=='x':V=V[:,(2,0,1)]
    return V+np.asarray(o),F
def vnoise(x,seed,oct=3):
    """render script"""
    x=np.asarray(x,'f8');o=0;a=1.
    for k in range(oct):
        r=np.random.default_rng(abs(int(seed))+k).normal(0,1,4096);i=np.floor(x).astype(int);t=x-i;t=t*t*(3-2*t);o=o+a*(r[i%4096]*(1-t)+r[(i+1)%4096]*t);x=x*2.03+7;a*=.5
    return o
def n2(x,y,seed,oct=3):
    x,y=np.asarray(x,'f8'),np.asarray(y,'f8');o=0;a=1.
    for k in range(oct):
        r=np.random.default_rng(abs(int(seed))+k).normal(0,1,(256,256));i,j=np.floor(x).astype(int),np.floor(y).astype(int);t,u=x-i,y-j;t=t*t*(3-2*t);u=u*u*(3-2*u);i,j,i1,j1=i%256,j%256,(i+1)%256,(j+1)%256;o=o+a*((r[i,j]*(1-t)+r[i1,j]*t)*(1-u)+(r[i,j1]*(1-t)+r[i1,j1]*t)*u);x=x*2.03+3.7;y=y*2.03+9.1;a*=.5
    return o
