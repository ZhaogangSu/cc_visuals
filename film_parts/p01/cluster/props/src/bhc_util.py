"""render script"""
import numpy as np,os
P='/tmp/claude-0/s/751512884771/scratchpad/props/'
OUT='/home/user/vrcg/cluster/props/'
def smooth(x,a,b):
    t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def _h(i,j,k,s):
    n=(i.astype(np.uint32)*np.uint32(374761393)+j.astype(np.uint32)*np.uint32(668265263)+k.astype(np.uint32)*np.uint32(2147483647)+np.uint32(s*1274126177&0xffffffff))
    n=(n^(n>>np.uint32(13)))*np.uint32(1274126177);n=(n^(n>>np.uint32(16)))*np.uint32(2246822519);return ((n^(n>>np.uint32(13)))&np.uint32(0xffffff)).astype(np.float32)/16777215.
def vn(p,s=0):
    """render script"""
    f=np.floor(p);i=f.astype(np.int64);t=(p-f).astype(np.float32);t=t*t*t*(t*(t*6-15)+10);r=0
    for a in(0,1):
        for b in(0,1):
            for c in(0,1):
                w=(t[...,0] if a else 1-t[...,0])*(t[...,1] if b else 1-t[...,1])*(t[...,2] if c else 1-t[...,2]);r=r+w*_h(i[...,0]+a,i[...,1]+b,i[...,2]+c,s)
    return r
def fbm(p,s=0,o=5,g=.5):
    r=0;a=1.;n=0.
    for k in range(o):r=r+a*vn(p*(2.03**k)+17.3*k,s+k*7);n+=a;a*=g
    return r/n
def srgb(c):
    c=np.clip(c,0,1);return np.where(c<.0031308,c*12.92,1.055*c**(1/2.4)-.055)
def save(a,path,q=93):
    from PIL import Image
    os.makedirs(os.path.dirname(path),exist_ok=True);Image.fromarray((np.clip(a,0,1)*255+.5).astype(np.uint8)[::-1]).save(path,quality=q,subsampling=0)
class Lathe:
    """render script"""
    def __init__(s,prof,W,H):
        p=np.array(prof,float);d=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))];s.p=p;s.d=d;s.L=d[-1];s.W,s.H=W,H
        s.v=(np.arange(H)+.5)/H;s.u=(np.arange(W)+.5)/W;s.x=np.interp(s.v*s.L,d,p[:,0]);s.r=np.interp(s.v*s.L,d,p[:,1])
        s.TH,s.S=np.meshgrid(s.u*2*np.pi,s.v*s.L);s.X=np.repeat(s.x[:,None],W,1).astype(np.float32);s.R=np.repeat(s.r[:,None],W,1).astype(np.float32)
        s.P=np.stack([s.X,s.R*np.cos(s.TH),s.R*np.sin(s.TH)],-1).astype(np.float32)
    def normal(s,h,k=1.):
        """render script"""
        du=2*np.pi*np.maximum(s.R,2e-4)/s.W;dv=s.L/s.H
        gx=(np.roll(h,-1,1)-np.roll(h,1,1))/(2*du);gy=np.gradient(h,axis=0)/dv
        n=np.stack([-gx*k,-gy*k,np.ones_like(h)],-1);n/=np.linalg.norm(n,axis=-1,keepdims=True);return n*.5+.5
def scratches(L,n,seed,lmin,lmax,wid,bias=None,arc=.0):
    """render script"""
    r=np.random.default_rng(seed);m=np.zeros((L.H,L.W),np.float32)
    for _ in range(n):
        v0=r.random() if bias is None else bias(r);u0=r.random();rr=max(np.interp(v0*L.L,L.d,L.p[:,1]),1e-3);a=r.uniform(0,2*np.pi);l=r.uniform(lmin,lmax)*r.random()**.7;b=r.normal(0,arc)
        k=int(l/min(L.L/L.H,2*np.pi*rr/L.W)*1.5)+2;t=np.linspace(0,1,k);an=a+b*t;y=(v0*L.L+np.cumsum(np.sin(an))*l/k)/L.L*L.H;x=(u0*2*np.pi*rr+np.cumsum(np.cos(an))*l/k)/(2*np.pi*rr)*L.W
        dep=r.uniform(.25,1)*np.sin(np.pi*np.clip(t,.02,.98))**.4;w=r.uniform(*wid)
        for q in range(-int(w)-1,int(w)+2):
            f=np.clip(w+.5-abs(q),0,1)
            xi=(x-np.sin(an)*q).astype(int)%L.W;yi=(y+np.cos(an)*q).astype(int);ok=(yi>=0)&(yi<L.H);np.maximum.at(m,(yi[ok],xi[ok]),(dep*f)[ok].astype(np.float32))
    return m

def lathe_mesh(name,prof,N,disp=None,step=None,flip=False):
    """render script"""
    import bpy
    p=np.array(prof,float);d=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))]
    if step:
        t=np.unique(np.r_[d,np.arange(0,d[-1],step)]);t=t[np.r_[True,np.diff(t)>step*.02]]
    else:t=d
    x=np.interp(t,d,p[:,0]);r=np.interp(t,d,p[:,1]);M=len(t);th=np.arange(N)*2*np.pi/N
    T,X=np.meshgrid(th,x);R=np.repeat(r[:,None],N,1)
    if disp is not None:R=disp(X,R,T,np.repeat(t[:,None],N,1))
    V=np.stack([R*np.cos(T),-X,R*np.sin(T)],-1).reshape(-1,3)
    i=np.arange(M-1)[:,None]*N;k=np.arange(N)[None];a=i+k;b=i+(k+1)%N;F=np.stack([a,b,b+N,a+N],-1).reshape(-1,4)
    if not flip:F=F[:,::-1]
    me=bpy.data.meshes.new(name);me.from_pydata(V.tolist(),[],F.tolist());uv=me.uv_layers.new(name='UV')
    ua=np.repeat(np.arange(N)[None],M-1,0);va=np.repeat(np.arange(M-1)[:,None],N,1);U=np.stack([ua,ua+1,ua+1,ua],-1)/N;Vv=np.stack([t[va],t[va],t[va+1],t[va+1]],-1)/d[-1]
    if not flip:U=U[...,::-1];Vv=Vv[...,::-1]
    uv.data.foreach_set('uv',np.stack([U,Vv],-1).reshape(-1).astype(np.float32));me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));me.update();return me
def nn(nt,t,i=None,**k):
    n=nt.nodes.new(t)
    for a,b in k.items():setattr(n,a,b)
    for a,b in (i or {}).items():
        if hasattr(b,'is_output'):nt.links.new(b,n.inputs[a])
        else:n.inputs[a].default_value=b
    return n
def mapmat(name,base,nor,rm,nstr=1.,**ex):
    """render script"""
    import bpy
    m=bpy.data.materials.new(name);m.use_nodes=True;nt=m.node_tree;b=nt.nodes['Principled BSDF']
    def im(p,nc):
        g=bpy.data.images.load(p);g.colorspace_settings.name='Non-Color' if nc else 'sRGB';g.pack();return nn(nt,'ShaderNodeTexImage',image=g,interpolation='Cubic')
    nt.links.new(im(base,0).outputs[0],b.inputs['Base Color']);s=nn(nt,'ShaderNodeSeparateColor',{0:im(rm,1).outputs[0]});nt.links.new(s.outputs[1],b.inputs['Roughness']);nt.links.new(s.outputs[2],b.inputs['Metallic'])
    nm=nn(nt,'ShaderNodeNormalMap',{'Strength':nstr,'Color':im(nor,1).outputs[0]});nt.links.new(nm.outputs[0],b.inputs['Normal'])
    for k,v in ex.items():b.inputs[k.replace('_',' ')].default_value=v
    return m
def fresh(name):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True);c=bpy.data.collections.new(name);bpy.context.scene.collection.children.link(c);return c
def add(c,name,data,parent=None,loc=(0,0,0)):
    import bpy
    o=bpy.data.objects.new(name,data);c.objects.link(o);o.parent=parent;o.location=loc;return o
def store(name):
    import bpy
    f=sum(len(o.data.polygons) for o in bpy.data.objects if o.type=='MESH')
    bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=OUT+name+'.blend',compress=True);print(name,'面',f,'MB',os.path.getsize(OUT+name+'.blend')/1e6,[(o.name,[round(x,4) for x in o.dimensions]) for o in bpy.data.objects])
