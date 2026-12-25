"""render script"""
import numpy as np

_P=np.random.default_rng(11).permutation(256);_P=np.concatenate([_P,_P,_P]);_V=np.random.default_rng(12).random(256).astype(np.float32)
_Q=np.linalg.qr(np.random.default_rng(5).normal(size=(3,3)))[0].astype(np.float32)
def vnoise(p):
    """render script"""
    p=np.asarray(p,np.float32)@_Q;i=np.floor(p).astype(np.int32);f=p-i;f=f*f*f*(f*(f*6-15)+10);i&=255;r=0
    for a in(0,1):
        for b in(0,1):
            h=_P[_P[i[...,0]+a]+((i[...,1]+b)&255)]
            for c in(0,1):
                r=r+_V[_P[h+((i[...,2]+c)&255)]]*(f[...,0] if a else 1-f[...,0])*(f[...,1] if b else 1-f[...,1])*(f[...,2] if c else 1-f[...,2])
    return r
def fbm(p,o=4,g=.5):
    p=np.asarray(p,np.float32);r=0;a=1;s=0
    for k in range(o): r=r+a*vnoise(p*2**k+17.3*k);s+=a;a*=g
    return r/s
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def unit(v): v=np.asarray(v,float);return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-12)
def tube(P,r,closed=False,seg=10,n0=None,cap=True):
    """render script"""
    P=np.asarray(P,float);N=len(P);T=unit(np.roll(P,-1,0)-np.roll(P,1,0)) if closed else unit(np.gradient(P,axis=0))
    n=np.array(n0 if n0 is not None else (0,1,0) if abs(T[0][1])<.8 else (1,0,0),float);R=[]
    for t in T: n=n-t*(n@t);n/=np.linalg.norm(n);R.append(n)
    R=np.array(R);B=np.cross(T,R);a=np.linspace(0,2*np.pi,seg,endpoint=False);r=np.broadcast_to(r,(N,))
    V=(P[:,None]+r[:,None,None]*(np.cos(a)[None,:,None]*R[:,None]+np.sin(a)[None,:,None]*B[:,None])).reshape(-1,3)
    L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))];F=[];U=[]
    if closed:
        c=np.linalg.norm(V[:seg][:,None]-(V[-seg:])[None],axis=-1).argmin(1);sh=int(c[0])
    for i in range(N if closed else N-1):
        j=(i+1)%N
        for k in range(seg):
            q=(k+1)%seg;a_,b_=(k,q) if not(closed and i==N-1) else ((k-sh)%seg,(q-sh)%seg)
            F.append((i*seg+k,i*seg+q,j*seg+b_,j*seg+a_));U+=[(k/seg,L[i]),((k+1)/seg,L[i]),((k+1)/seg,L[i]+.2),(k/seg,L[i]+.2)]
    if cap and not closed:
        F.append(tuple(range(seg))[::-1]);F.append(tuple((N-1)*seg+k for k in range(seg)));U+=[(0,0)]*(2*seg)
    return V,F,U
def join(parts):
    """render script"""
    V=[];F=[];U=[];M=[];o=0
    for v,f,u,m in parts:
        V.append(np.asarray(v,float));F+=[tuple(int(i)+o for i in q) for q in f];U+=list(u);M+=[m]*len(f);o+=len(v)
    return np.concatenate(V),F,U,M
def lattice(sdf,box,c):
    """render script"""
    x0,y0,x1,y1=box;xs=np.arange(x0-c,x1+2*c,c);ys=np.arange(y0-c,y1+2*c,c);X,Y=np.meshgrid(xs,ys);P=np.stack([X,Y],-1).reshape(-1,2);d=sdf(P);S=np.abs(d)<c*.72;Q=P.copy();e=c*.02
    for _ in range(4):
        q=Q[S];dd=sdf(q);g=np.stack([sdf(q+(e,0))-sdf(q-(e,0)),sdf(q+(0,e))-sdf(q-(0,e))],-1)/(2*e);g/=np.maximum((g**2).sum(-1,keepdims=True),.25);Q[S]=q-g*dd[:,None]
    ok=S|(d<0);nx=len(xs);F=[]
    for j in range(len(ys)-1):
        for i in range(nx-1):
            q=[j*nx+i,j*nx+i+1,(j+1)*nx+i+1,(j+1)*nx+i];k=[v for v in q if ok[v]]
            if len(k)<3 or (all(S[v] for v in k) and sdf(Q[k].mean(0)[None])[0]>-c*.02): continue
            F.append(tuple(k))
    use=np.unique(np.concatenate([np.array(f) for f in F]));mp=-np.ones(len(P),int);mp[use]=np.arange(len(use));F=[tuple(int(mp[v]) for v in f) for f in F];E={}
    for f in F:
        for a,b in zip(f,f[1:]+f[:1]): E[(a,b)]=1
    rim=[(a,b) for a,b in E if (b,a) not in E];return Q[use],F,rim,np.minimum(sdf(Q[use]),0)
def samp(img,x,y):
    """render script"""
    h,w=img.shape[:2];x=np.clip(x,0,w-1.001);y=np.clip(y,0,h-1.001);i=x.astype(int);j=y.astype(int);u=x-i;v=y-j
    return img[j,i]*(1-u)*(1-v)+img[j,i+1]*u*(1-v)+img[j+1,i]*(1-u)*v+img[j+1,i+1]*u*v
def nmap(h,ppm):
    """render script"""
    gy,gx=np.gradient(h*ppm);n=np.stack([-gx,gy,np.ones_like(h)],-1);n/=np.linalg.norm(n,axis=-1,keepdims=True);return ((n*.5+.5)*255+.5).clip(0,255).astype(np.uint8)
def srgb(c): c=np.clip(c,0,1);return np.where(c<=.0031308,c*12.92,1.055*c**(1/2.4)-.055)
def pack(meshes):
    d={}
    for n,(V,F,U,M) in meshes.items():
        d[n+'|v']=np.asarray(V,np.float32);d[n+'|n']=np.array([len(f) for f in F],np.int32);d[n+'|i']=np.concatenate([np.array(f) for f in F]).astype(np.int32);d[n+'|u']=np.asarray(U,np.float32);d[n+'|m']=np.asarray(M,np.int32)
    return d

def b_mesh(Z,name,mats,scale=.001,smooth=True,me_name=None):
    import bpy
    V=Z[name+'|v']*scale;n=Z[name+'|n'];I=Z[name+'|i'];me=bpy.data.meshes.new(me_name or name);me.vertices.add(len(V));me.vertices.foreach_set('co',V.ravel());me.loops.add(len(I));me.loops.foreach_set('vertex_index',I);me.polygons.add(len(n));me.polygons.foreach_set('loop_start',np.r_[0,np.cumsum(n)[:-1]].astype(np.int32));me.polygons.foreach_set('material_index',Z[name+'|m'])
    uv=me.uv_layers.new(name='UV');uv.data.foreach_set('uv',Z[name+'|u'].ravel());me.polygons.foreach_set('use_smooth',[smooth]*len(n))
    for m in mats: me.materials.append(m)
    me.update(calc_edges=True);me.validate();return me
class NT:
    """render script"""
    def __init__(s,name):
        import bpy
        s.m=bpy.data.materials.new(name);s.m.use_nodes=True;s.t=s.m.node_tree;s.b=s.t.nodes['Principled BSDF'];s.out=next(n for n in s.t.nodes if n.type=='OUTPUT_MATERIAL');f=s.t.nodes.new('NodeFrame');f.name='LOOK';f.label='自带做旧，look.wear 会跳过'
    def n(s,kind,**k):
        x=s.t.nodes.new('ShaderNode'+kind)
        for a,v in k.items(): setattr(x,a,v)
        return x
    def l(s,a,b): s.t.links.new(a,b)
    def img(s,path,data=False,uv=None,name=None):
        import bpy
        i=bpy.data.images.load(path,check_existing=True);i.colorspace_settings.name='Non-Color' if data else 'sRGB'
        if not i.packed_file:i.pack()
        x=s.n('TexImage',image=i);x.extension='EXTEND'
        if uv:s.l(uv,x.inputs[0])
        return x
    def math(s,op,a,b=None):
        x=s.n('Math',operation=op)
        for i,v in enumerate((a,b)):
            if v is None: continue
            if hasattr(v,'links'): s.l(v,x.inputs[i])
            else: x.inputs[i].default_value=v
        return x.outputs[0]
    def set(s,b=None,**k):
        for a,v in k.items():
            q=(b or s.b).inputs[a.replace('_',' ')]
            if hasattr(v,'links'): s.l(v,q)
            else: q.default_value=v
    def normal(s,path,strength=1.):
        x=s.n('NormalMap');x.inputs['Strength'].default_value=strength;s.l(s.img(path,True).outputs[0],x.inputs['Color']);return x.outputs[0]
def b_save(path):
    import bpy,os
    for b in (bpy.data.meshes,bpy.data.materials,bpy.data.images):
        for x in list(b):
            if not x.users: b.remove(x)
    t=path+'.tmp.blend';bpy.ops.wm.save_as_mainfile(filepath=t,compress=True,copy=True);os.replace(t,path);print('存',path,round(os.path.getsize(path)/1e6,2),'MB 面',sum(len(o.data.polygons) for o in bpy.data.objects if o.type=='MESH'))
