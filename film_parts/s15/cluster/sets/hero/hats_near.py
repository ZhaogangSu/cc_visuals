"""render script"""
import bpy,bmesh,math,os,random,sys
import numpy as np
from mathutils import Vector as V, noise
HERE=os.path.dirname(os.path.abspath(__file__)); TEX=os.environ.get('HAT_TEX',HERE+'/tex_hats')+'/'; FONT=HERE+'/../../fonts/'
S=bpy.context.scene; D=bpy.data
for o in list(D.objects): D.objects.remove(o)
for c in list(D.collections): D.collections.remove(c)

def img(n,data):
    i=D.images.load(TEX+n,check_existing=True); i.colorspace_settings.name='Non-Color'; i.pack(); return i
def cloth(name,tint,tex,size,mean,rough=.88,sheen=.25,bump=1.0,contrast=1.0,wornto=(.55,.52,.46),coat=0,vary=True):
    """render script"""
    m=D.materials.new(name); m.use_nodes=True; nt=m.node_tree; N=nt.nodes; k=nt.links.new; b=N['Principled BSDF']; b.inputs['Sheen Weight'].default_value=sheen; b.inputs['Sheen Roughness'].default_value=.5; b.inputs['Specular IOR Level'].default_value=.25; b.inputs['Coat Weight'].default_value=coat; b.inputs['Coat Roughness'].default_value=.22
    def mt(op,a,c=None,clamp=False):
        n=N.new('ShaderNodeMath'); n.operation=op; n.use_clamp=clamp
        for i,v in enumerate((a,c)):
            if v is None: continue
            if hasattr(v,'links'): k(v,n.inputs[i])
            else: n.inputs[i].default_value=v
        return n.outputs[0]
    def att(n): q=N.new('ShaderNodeAttribute'); q.attribute_name=n; return q.outputs['Fac']
    def mix(f,a,c,mode='MIX'):
        n=N.new('ShaderNodeMix'); n.data_type='RGBA'; n.blend_type=mode
        for s,v in((n.inputs[0],f),(n.inputs[6],a),(n.inputs[7],c)):
            if hasattr(v,'links'): k(v,s)
            else: s.default_value=v
        return n.outputs[2]
    uv=N.new('ShaderNodeUVMap'); uv.uv_map='UVMap'; mp=N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1/size,1/size,1); mp.inputs['Rotation'].default_value=(0,0,.5); k(uv.outputs[0],mp.inputs[0])
    t=N.new('ShaderNodeTexImage'); t.image=img(tex+'_lum.jpg',1); k(mp.outputs[0],t.inputs[0]); lum=mt('POWER',mt('DIVIDE',t.outputs[0],mean),contrast)
    tc=N.new('ShaderNodeTexCoord'); big=N.new('ShaderNodeTexNoise'); big.inputs['Scale'].default_value=22; big.inputs['Detail'].default_value=6; big.inputs['Roughness'].default_value=.65; k(tc.outputs['Object'],big.inputs['Vector'])
    tint_=(*tint,1)
    if vary:
        oi=N.new('ShaderNodeObjectInfo'); hs=N.new('ShaderNodeHueSaturation'); hs.inputs['Color'].default_value=tint_; w=mt('FRACT',mt('MULTIPLY',oi.outputs['Random'],7.3)); q=mt('FRACT',mt('MULTIPLY',oi.outputs['Random'],13.7))
        k(mt('ADD',mt('MULTIPLY',w,.75),.75),hs.inputs['Value']); k(mt('ADD',mt('MULTIPLY',q,.4),.62),hs.inputs['Saturation']); k(mt('ADD',mt('MULTIPLY',mt('FRACT',mt('MULTIPLY',oi.outputs['Random'],3.1)),.03),.485),hs.inputs['Hue']); tint_=hs.outputs[0]
    g=N.new('ShaderNodeCombineColor'); [k(lum,g.inputs[i]) for i in range(3)]
    c=mix(1.0,tint_,g.outputs[0],'MULTIPLY'); fade=N.new('ShaderNodeMapRange'); fade.inputs['From Min'].default_value=.35; fade.inputs['From Max'].default_value=.7; fade.inputs['To Min'].default_value=.72; fade.inputs['To Max'].default_value=1.22; k(big.outputs[0],fade.inputs[0]); fg=N.new('ShaderNodeCombineColor'); [k(fade.outputs[0],fg.inputs[i]) for i in range(3)]; c=mix(1.0,c,fg.outputs[0],'MULTIPLY')
    wr=mt('MULTIPLY',att('wear'),mt('ADD',mt('MULTIPLY',lum,.7),.1),True); c=mix(wr,c,(*wornto,1)); st=att('stain'); c=mix(mt('MULTIPLY',st,.82),c,(.018,.014,.010,1)); sa=att('salt'); c=mix(mt('MULTIPLY',sa,.7),c,(.62,.62,.60,1)); k(c,b.inputs['Base Color'])
    k(mt('MAXIMUM',mt('SUBTRACT',mt('ADD',rough,mt('MULTIPLY',mt('SUBTRACT',big.outputs[0],.5),.18)),mt('MULTIPLY',st,.42)),.12),b.inputs['Roughness'])
    nm=N.new('ShaderNodeNormalMap'); ti=N.new('ShaderNodeTexImage'); ti.image=img(tex+'_nor.jpg',1); k(mp.outputs[0],ti.inputs[0]); k(ti.outputs[0],nm.inputs['Color']); nm.inputs['Strength'].default_value=bump; k(nm.outputs[0],b.inputs['Normal']); return m
def plain(name,c,rough=.8,sheen=.3,**kw):
    m=D.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*c,1); b.inputs['Roughness'].default_value=rough; b.inputs['Sheen Weight'].default_value=sheen
    for k,v in kw.items(): b.inputs[k.replace('_',' ')].default_value=v
    return m
TWILL=dict(tex='twill',size=.100,mean=.30,contrast=.75); SUEDE=dict(tex='suede',size=.24,mean=.30); FELT=dict(tex='felt',size=.24,mean=.48)

def fbm(P,sc,oct=3,seed=0):
    f=P.reshape(-1,3); return np.array([noise.fractal(V((p[0]*sc+seed*7.1,p[1]*sc,p[2]*sc)),.9,2,oct) for p in f]).reshape(P.shape[:-1])
def ns(P,sc,seed=0):
    f=P.reshape(-1,3); return np.array([noise.noise(V((p[0]*sc+seed*7.1,p[1]*sc-seed,p[2]*sc))) for p in f]).reshape(P.shape[:-1])
def normals(P,wrap):
    du=(np.roll(P,-1,1)-np.roll(P,1,1)) if wrap else np.gradient(P,axis=1); dv=np.gradient(P,axis=0); n=np.cross(du,dv); return n/np.maximum(np.linalg.norm(n,axis=2,keepdims=True),1e-9)
class Surf:
    def __init__(s,P,wrap,uv): s.P=P; s.wrap=wrap; s.uv=uv; s.N=normals(P,wrap); s.wear=np.zeros(P.shape[:2]); s.stain=np.zeros(P.shape[:2]); s.salt=np.zeros(P.shape[:2])
    def renorm(s): s.N=normals(s.P,s.wrap)
    def at(s,v,u,off=0):
        nr,nc=s.P.shape[:2]; a=np.clip(np.asarray(v,float),0,1)*(nr-1); i=np.minimum(a.astype(int),nr-2); f=(a-i)[...,None]; b=(np.asarray(u,float)%1.0)*nc if s.wrap else np.clip(u,0,1)*(nc-1); j=b.astype(int) if s.wrap else np.minimum(np.asarray(b).astype(int),nc-2); g=(b-j)[...,None]; j2=(j+1)%nc if s.wrap else j+1; j=j%nc
        q=lambda A:(A[i,j]*(1-g)+A[i,j2]*g)*(1-f)+(A[i+1,j]*(1-g)+A[i+1,j2]*g)*f
        return q(s.P)+q(s.N)*np.asarray(off)[...,None]
qz=lambda a:np.round(np.asarray(a)*2.**17)/2.**17
def mesh(name,surfs,mats,col):
    """render script"""
    vs=[];fs=[];uv=[];mi=[];at={'wear':[],'stain':[],'salt':[]}; n=0
    for s,m,flip in surfs:
        nr,nc=s.P.shape[:2]; vs.append(s.P.reshape(-1,3)); uu=s.uv.reshape(-1,2);
        for k in at: at[k].append(getattr(s,k).ravel())
        C=nc if s.wrap else nc-1; i,j=np.meshgrid(np.arange(nr-1),np.arange(C),indexing='ij'); j2=(j+1)%nc; q=np.stack([i*nc+j,i*nc+j2,(i+1)*nc+j2,(i+1)*nc+j],-1).reshape(-1,4); q=q[:,::-1] if flip else q
        U=uu[q].copy()
        if s.wrap:
            w=s.period; bad=np.ptp(U[:,:,0],axis=1)>w*.5; Ub=U[bad]; Ub[:,:,0]=np.where(Ub[:,:,0]<w*.5,Ub[:,:,0]+w,Ub[:,:,0]); U[bad]=Ub
        uv.append(U.reshape(-1,2)); fs.append(q+n); mi.append(np.full(len(q),m)); n+=nr*nc
    P=np.concatenate(vs); F=np.concatenate(fs); me=D.meshes.new(name); me.vertices.add(len(P)); me.vertices.foreach_set('co',qz(P).ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index',F.ravel().astype(np.int32)); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start',np.arange(0,F.size,4,dtype=np.int32)); me.polygons.foreach_set('material_index',np.concatenate(mi).astype(np.int32)); me.polygons.foreach_set('use_smooth',np.ones(len(F),bool))
    me.uv_layers.new(name='UVMap').data.foreach_set('uv',np.concatenate(uv).ravel().round(5).astype(np.float32))
    for k,v in at.items(): me.attributes.new(k,'FLOAT','POINT').data.foreach_set('value',np.round(np.clip(np.concatenate(v),0,1)*255)/255)
    for m in mats: me.materials.append(m)
    me.update(); me.validate(); o=D.objects.new(name,me); col.objects.link(o); return o
def strands(name,L,rad,mat,col):
    """render script"""
    if not L: return
    h=D.hair_curves.new(name); h.add_curves([len(a) for a in L]); h.points.foreach_set('position',qz(np.concatenate(L)).astype(np.float32).ravel()); r=np.concatenate([np.broadcast_to(np.asarray(q,float),(len(a),)) for a,q in zip(L,rad)]); (h.attributes.get('radius') or h.attributes.new('radius','FLOAT','POINT')).data.foreach_set('value',r.astype(np.float32)); h.materials.append(mat); o=D.objects.new(name,h); col.objects.link(o); return o
def stitches(line,st=.0031,gap=.0006,h=.00030,r=.00021,rng=None):
    """render script"""
    P,N=line; d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; out=[]; s=0.
    while s+st<d[-1]:
        e=st*rng.uniform(.88,1.12); q=np.linspace(s,s+e,6); p=np.stack([np.interp(q,d,P[:,i]) for i in range(3)],1); n=np.stack([np.interp(q,d,N[:,i]) for i in range(3)],1); up=np.array([-.6,.7,1,1,.7,-.6])*h; out.append(p+n*up[:,None]+rng.normal(0,.00004,3)); s+=e+gap
    return out
def lint(s,n,length,rng,rad=.000012,lo=0,hi=1):
    v=rng.uniform(lo,hi,n); u=rng.uniform(0,1,n); p=s.at(v,u); d=s.at(v,u,1.0)-p; L=length*np.exp(rng.normal(0,.55,n)); out=[]
    d=d+rng.normal(0,.7,d.shape); d/=np.linalg.norm(d,axis=1,keepdims=True); Q=[p]
    for k in range(3): d=d+rng.normal(0,.5,d.shape); d/=np.linalg.norm(d,axis=1,keepdims=True); Q.append(Q[-1]+d*(L/3)[:,None])
    Q=np.stack(Q,1); Q[:,:,2]=np.maximum(Q[:,:,2],.0003); return list(Q),[rad]*n

def crown(a,b,H,nt,nth,seams=6,pw=.62,seed=1,slump=.14,lean=(0,.006),fold=1.0,puff=.0022,front=.007,detail=True):
    t=np.linspace(0,1,nt)**1.05*.9995; th=np.arange(nth)/nth*2*math.pi; T,TH=np.meshgrid(t,th,indexing='ij'); an=T*math.pi/2; rho=np.cos(an)**pw; h=np.sin(an)**.95; X,Y=np.sin(TH),-np.cos(TH)
    P=np.stack([a*rho*X,b*rho*Y,H*h],-1); fr=np.clip(np.cos(TH),0,1)**3*np.sin(math.pi*np.clip(T*1.15,0,1)); P[...,1]-=front*fr
    rad=np.stack([X,Y,.35*np.ones_like(X)],-1); sm=np.abs(np.sin(TH*seams/2)); P+=rad*(puff*np.sqrt(sm)*np.sin(math.pi*np.clip(T,0,1))**.6)[...,None]
    m=np.clip((T-.10)/.35,0,1); m=m*m*(3-2*m); n=normals(P,True); low=ns(P,13,seed); rid=1-np.abs(ns(P,27,seed+3))*2.2; mid=ns(P,48,seed+5)
    P+=n*(m*(low*.013+np.clip(rid-.62,0,1)*.0065*fold+mid*.0022)*fold)[...,None]
    s=np.clip(P[...,2]/H,0,1); s=s*s*(3-2*s); P[...,0]+=lean[0]*s; P[...,1]+=lean[1]*s; P[...,2]*=1-slump*s; P[...,2]-=.012*fold*np.exp(-((P[...,0]-lean[0])**2+(P[...,1]-.012)**2)/.0011)*s
    R=np.linalg.norm(P[...,:2],axis=-1); dth=np.abs(((TH*seams/(2*math.pi)+.5)%1)-.5)*2*math.pi/seams; ds=np.maximum(R,.004)*np.sin(np.minimum(dth,1.5))
    if detail:
        n=normals(P,True); rip=np.sin(ns(P,60,seed+9)*9+T*170); P+=n*(-.0008*np.exp(-(ds/.0013)**2)+.00035*np.exp(-((ds-.0045)/.0035)**2)*(1+.8*rip)-.00035*np.exp(-((ds-.0036)/.0007)**2))[...,None]
    per=2*math.pi*(a+b)/2; arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=2).mean(1))]; uv=np.stack([TH/(2*math.pi)*per*np.maximum(np.round(4*np.cos(an)**.4)/4,.25)*0+TH/(2*math.pi)*per,np.broadcast_to(arc[:,None],T.shape)],-1)

    pan=np.round(TH*seams/(2*math.pi)); loc=(TH-pan*2*math.pi/seams); uv[...,0]=pan*.137+loc*np.maximum(R,.001)
    s=Surf(P,True,uv); s.period=1e9; s.T=T; s.TH=TH; s.ds=ds
    s.wear=.75*np.exp(-(ds/.0011)**2)*np.clip(.4+ns(P,90,seed+2)*1.6,0,1)+.35*np.clip(rid-.75,0,1)*m
    band=.20+.05*ns(P,22,seed+21)+.02*ns(P,70,seed+22); s.salt=.85*np.exp(-((T-band)/.012)**2)*np.clip(.55+1.5*ns(P,30,seed+23),0,1)+.25*np.exp(-((T-band*.72)/.008)**2)*np.clip(ns(P,40,seed+24)*2,0,1); s.stain=np.where(T<band,.30,0)*np.clip(1-(band-T)/.25,0,1)
    return s
def rim(c,inset=.007,thick=.0022):
    """render script"""
    P0=c.P[0]; cen=P0.mean(0); d=cen-P0; d[:,2]=0; d/=np.maximum(np.linalg.norm(d,axis=1,keepdims=True),1e-9); rows=[P0,P0+d*.0006+[0,0,-.0009],P0+d*thick+[0,0,-.0012],P0+d*inset+[0,0,.004],P0+d*inset*1.1+[0,0,.016]]
    s=Surf(np.stack(rows),True,np.stack([np.stack([c.uv[0,:,0],np.full(len(P0),-k*.003)],-1) for k in range(5)])); s.period=1e9; s.wear[1:3]=.55*np.clip(.5+ns(s.P[1:3],80,5)*1.7,0,1); return s
def brim(c,span,reach,curl,nv,nu,side=.35,seed=2,sag=0.,thick=.0030,rows=0,shape=.55,zlift=.0035):
    """render script"""
    u=np.linspace(-1,1,nu); v=np.linspace(0,1,nv); VV,U=np.meshgrid(v,u,indexing='ij'); nth=c.P.shape[1]; base=c.at(np.full(nu,.012),(u*span/(2*math.pi))%1.0); base=base+np.array([0,.004,0]); th=u*span
    L=reach*np.cos(np.clip(u,-1,1)*math.pi/2*.985)**shape+.0035; dx=np.sin(th)*side; dy=-np.ones(nu); q=np.hypot(dx,dy); P=base[None]+np.stack([dx/q,dy/q,np.zeros(nu)],-1)[None]*(L[None]*VV)[...,None]
    x=P[...,0]/.085; w=.25+.75*VV; P[...,2]+=zlift-curl*x**2*w+sag*VV**2*-1+.0016*ns(P,18,seed)*VV+.0006*ns(P,45,seed+1)
    n=normals(P,False); n*=np.sign(n[...,2:3].mean()); top=P.copy(); pr=np.clip((VV-.97)/.03,0,1); top-=n*(pr**2*thick*.5)[...,None]
    row=np.zeros_like(VV)
    for k in range(rows): row+=np.exp(-(((VV-(.14+.80*k/(max(rows-1,1))))*L[None])/.0008)**2)
    top-=n*(row*.0004)[...,None]; top+=n*(.00022*np.sin(VV*L[None]*0+ns(P,75,seed+3)*7))[...,None]
    uv=P[...,:2].copy()+.31; A=Surf(top,False,uv);
    if A.N[...,2].mean()<0: A.N=-A.N
    A.VV=VV; A.wear=.9*np.exp(-((1-VV)*L[None]/.0016)**2)*np.clip(.55+ns(P,95,seed+4)*1.8,0,1)+.20*np.clip(ns(P,28,seed+6)*2,0,1); g=np.exp(-((P[...,0]-.030)**2/.0007+((1-VV)*L[None]-.018)**2/.00035)); A.stain=np.clip(g*.95+.35*np.exp(-((P[...,0]+.028)**2/.0009+((1-VV)*L[None]-.012)**2/.0002)),0,1)*np.clip(.65+ns(P,60,seed+8)*1.2,0,1)
    A.salt=.5*np.clip(ns(P,24,seed+11)*2.4-.9,0,1)

    bot=P-n*thick; e1=top[-1]; e3=bot[-1]; out=np.stack([dx/q,dy/q,np.zeros(nu)],-1); mid=(e1+e3)/2+out*thick*.42
    B=np.stack([e1,(e1+mid)/2+out*thick*.12,mid,(e3+mid)/2+out*thick*.12,*bot[::-1][::max(1,nv//14)],bot[0]]); Bs=Surf(B,False,B[...,:2]+.7); Bs.wear[:4]=.8*np.clip(.5+ns(B[:4],95,seed+4)*1.8,0,1); return A,Bs,L
def seat(parts,extra=(),want=None):
    """render script"""
    P=np.concatenate([p.P.reshape(-1,3) for p in parts]); best=None
    for a in np.linspace(-.35,.35,141):
        z=P[:,1]*math.sin(a)+P[:,2]*math.cos(a); y=P[:,1]; q=abs(z[y<-.03].min()-z[y>.03].min())
        if best is None or q<best[0]: best=(q,a)
    c,s=math.cos(best[1]),math.sin(best[1]); M=np.array([[1,0,0],[0,c,-s],[0,s,c]]); Q=P@M.T; off=np.array([(Q[:,0].max()+Q[:,0].min())/2,(Q[:,1].max()+Q[:,1].min())/2,Q[:,2].min()-.0002]); f=lambda A:A@M.T-off
    for p in parts: p.P=f(p.P); p.renorm()
    for p in parts:
        if not p.wrap and p.N[...,2].mean()<0: p.N=-p.N
        if p.wrap and (p.N*(p.P-p.P.reshape(-1,3).mean(0))).sum()<0: p.N=-p.N
    return f
def seamlines(c,seams,rng,mat,col,off=.0036,lo=.02,hi=.965,name='seam'):
    L=[]
    for k in range(seams):
        for sgn in(-1,1):
            v=np.linspace(lo,hi,260); j=int(round(k/seams*c.P.shape[1]))%c.P.shape[1]; R=np.interp(v,np.linspace(0,1,c.P.shape[0]),np.linalg.norm((c.P[:,j]-c.P[-1,0])[:,:2],axis=1)); u=k/seams+sgn*np.minimum(off/np.maximum(R,.003),.42/seams*2*math.pi)/(2*math.pi); L+=stitches((c.at(v,u),c.at(v,u,1.)-c.at(v,u)),rng=rng)
    strands(name,L,[.00020]*len(L),mat,col)
def eyelets(c,seams,rng,mat,dark,col,v0=.66):
    L=[]
    for k in range(seams):
        u0=(k+.5)/seams; p=c.at(np.array([v0]),np.array([u0]))[0]; n=c.at(np.array([v0]),np.array([u0]),1.)[0]-p; n/=np.linalg.norm(n); a=np.cross(n,[0,0,1]); a/=np.linalg.norm(a); b=np.cross(n,a)
        for i in range(44):
            f=i/44*2*math.pi+rng.normal(0,.03); d=a*math.cos(f)+b*math.sin(f); L.append(np.stack([p+d*.0018+n*-.0002,p+d*.0022+n*.0006,p+d*.0032+n*.00075,p+d*.0041+n*.0004,p+d*.0044-n*.0003]))
        me=D.meshes.new('hole'); me.from_pydata([tuple(p+n*.00012+(a*math.cos(f)+b*math.sin(f))*.0021) for f in np.arange(16)/16*2*math.pi],[],[tuple(range(16))]); me.materials.append(dark); col.objects.link(D.objects.new('hole',me))
    strands('eyelets',L,[.00026]*len(L),mat,col)
def button(c,mat,col,r=.0068):
    p=c.P[-1].mean(0); bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=16,radius=1); o=bpy.context.object; o.name='button'; me=o.data
    for v in me.vertices: v.co=V((v.co.x*r,v.co.y*r,v.co.z*r*.42))+V(p)+V((0,0,.0008))
    for q in me.polygons: q.use_smooth=True
    for a,v in(('wear',.35),('stain',.1),('salt',0.)): me.attributes.new(a,'FLOAT','POINT').data.foreach_set('value',[v]*len(me.vertices))
    me.uv_layers[0].name='UVMap'; me.materials.append(mat)
    for l in me.uv_layers[0].data: l.uv=(l.uv.x*.04,l.uv.y*.02)
    for q in list(o.users_collection): q.objects.unlink(o)
    col.objects.link(o)
def bvh(c):
    from mathutils.bvhtree import BVHTree
    nr,nc=c.P.shape[:2]; return BVHTree.FromPolygons([tuple(p) for p in c.P.reshape(-1,3)],[(i*nc+j,i*nc+(j+1)%nc,(i+1)*nc+(j+1)%nc,(i+1)*nc+j) for i in range(nr-1) for j in range(nc)])
def patch(c,col,lines,w,h,z,back,ink,rng,round_=True):
    """render script"""
    t=bvh(c)
    def press(x,y,off):
        q,n,_,_=t.ray_cast(V((x,-.5,z+y)),V((0,1,0)));
        if q is None: q,n,_,_=t.find_nearest(V((x,-.1,z+y)))
        n=n if n.y<0 else -n; return np.array(q+n*off)
    n=64; g=[]; f=lambda a,b:(a*math.sqrt(max(0,1-b*b/2))*w/2,b*math.sqrt(max(0,1-a*a/2))*h/2) if round_ else (a*w/2,b*h/2)
    A=np.array([[press(*f(a,b),.0011) for a in np.linspace(-1,1,n)] for b in np.linspace(-1,1,n)]); s=Surf(A,False,np.stack(np.meshgrid(np.linspace(0,w,n),np.linspace(0,h,n)),-1)); s.wear=np.clip(ns(A,60,3)*.9,0,.5); s.stain=.4*np.clip(ns(A,35,8)*2-.2,0,1); mesh('badge',[(s,0,False)],[back],col)
    L=[]
    for i in range(420):
        a=i/420*2*math.pi; x,y=math.cos(a),math.sin(a); x,y=(x*w/2,y*h/2) if round_ else (max(-1,min(1,x*1.42))*w/2,max(-1,min(1,y*1.42))*h/2); k=.0013/max(1e-6,math.hypot(x,y)); L.append(np.stack([press(x*(1-k),y*(1-k),.0012),press(x,y,.0020),press(x*(1+k),y*(1+k),.0003)]))
    strands('edge',L,[.00024]*len(L),ink,col); L=[]
    for txt,size,y0 in lines:
        cu=D.curves.new('t','FONT'); cu.body=txt; cu.font=D.fonts.load(FONT+'NotoSansSC-Bold.otf',check_existing=True); cu.size=size; cu.align_x='CENTER'; cu.align_y='CENTER'; cu.resolution_u=4; cu.space_character=1.08; ob=D.objects.new('t',cu); S.collection.objects.link(ob); bpy.context.view_layer.update(); me=D.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get())); D.objects.remove(ob)
        from mathutils.bvhtree import BVHTree
        tt=BVHTree.FromPolygons([(v.co.x,v.co.y,0) for v in me.vertices],[p.vertices[:] for p in me.polygons]); xs=[v.co.x for v in me.vertices]; ys=[v.co.y for v in me.vertices]; y=min(ys); step=.00026
        while y<max(ys):
            x=min(xs)-.0001; run=None
            while x<max(xs)+.0004:
                inside=tt.ray_cast(V((x,y,1)),V((0,0,-1)))[0] is not None
                if inside and run is None: run=x
                if not inside and run is not None:
                    if x-run>.0003: q=np.linspace(run-.0001,x+.0001,max(4,int((x-run)/.0012)+3)); up=np.sin(np.linspace(0,math.pi,len(q)))*.0006+.0011; L.append(np.stack([press(a,y0+y+rng.normal(0,.00004),b) for a,b in zip(q,up)]))
                    run=None
                x+=.00016
            y+=step
    strands('letters',L,[.00019]*len(L),ink,col); return
def scales_ice(surfs,col,ns_,ni,seed,scale_mat,ice_mat):
    r=random.Random(seed); rng=np.random.default_rng(seed); hub=[(r.choice(surfs),r.uniform(.15,.8),r.random()) for _ in range(3)]
    for name,n,mt in(('scales',ns_,scale_mat),('beads',ni,ice_mat)):
        if not n: continue
        bm=bmesh.new()
        for i in range(n):
            s,v,u=r.choice(hub); v,u=(v+r.gauss(0,.10),u+r.gauss(0,.05)) if name=='scales' else (r.uniform(.05,.95),r.random()); v=min(.97,max(.03,v)); u=u%1 if s.wrap else min(.95,max(.05,u)); p=s.at(np.array([v]),np.array([u]))[0]; nn=V(s.at(np.array([v]),np.array([u]),1.)[0]-p); q=nn.to_track_quat('Z','Y')
            if name=='scales':
                a=r.uniform(0,6.28); k=r.uniform(.0018,.0036); tilt=r.uniform(-.25,.25); L=[bm.verts.new(V(p)+q@V((0,0,.0010)))]
                for j in range(16):
                    f=j*math.tau/16+a; e=1+.10*math.cos(5*f); x,y=math.cos(f)*k*e,math.sin(f)*k*1.15*e; L.append(bm.verts.new(V(p)+q@V((x,y,.0007+tilt*x+.10*k*math.cos(2*f)))))
                for j in range(16): bm.faces.new((L[0],L[1+j],L[1+(j+1)%16]))
            else:
                k=.0006*math.exp(abs(r.gauss(0,.6)))
                for w in bmesh.ops.create_icosphere(bm,subdivisions=2,radius=k)['verts']: w.co=V(p)+q@V((w.co.x*r.uniform(.97,1.03),w.co.y,w.co.z*.72+k*.45))
        [setattr(w,'co',V(qz(w.co))) for w in bm.verts]; me=D.meshes.new(name); bm.to_mesh(me); [setattr(p,'use_smooth',True) for p in me.polygons]; me.materials.append(mt); col.objects.link(D.objects.new(name,me))
SCALE=plain('HAT_SCALE',(.66,.70,.72),.16,0,Metallic=.35,Alpha=.72,Thin_Film_Thickness=430.,Thin_Film_IOR=1.45); ICE=plain('HAT_BEAD',(.95,.98,1),.05,0,Transmission_Weight=1.,IOR=1.31); DARK=plain('HAT_HOLE',(.004,.004,.004),1,0)
def newcol(n): c=D.collections.new(n); S.collection.children.link(c); return c

def cap(name,tint,thread,seed,k=1.0,hero=False,badge=None,**kw):
    col=newcol(name); rng=np.random.default_rng(seed); q=(110,432,64,220) if hero else (22,96,9,40)
    c=crown(.079*k,.097*k,.112*k,q[0],q[1],6,seed=seed,detail=hero,**kw); r=rim(c); t,b,L=brim(c,1.13,.071*k,.020*k,q[2],q[3],seed=seed+1,rows=6 if hero else 0); seat([c,r,t,b])
    m=cloth(name+'_twill',tint,vary=not hero,**TWILL); th=plain(name+'_thread',thread,.6,.2); o=mesh(name+'_mesh',[(c,0,True),(r,0,False),(t,0,False),(b,0,True)],[m],col)
    button(c,m,col,.0068*k)
    if hero:
        seamlines(c,6,rng,th,col); eyelets(c,6,rng,th,DARK,col); X=[]
        for j in range(6):
            v=.14+.80*j/5; u=np.linspace(.03,.97,420); X+=stitches((t.at(np.full(420,v),u),t.at(np.full(420,v),u,1.)-t.at(np.full(420,v),u)),rng=rng)
        u=np.linspace(0,1,900); X+=stitches((c.at(np.full(900,.035),u),c.at(np.full(900,.035),u,1.)-c.at(np.full(900,.035),u)),rng=rng); strands('rows',X,[.00020]*len(X),th,col)
        A,ra=lint(c,15000,.0011,rng); B_,rb=lint(t,6000,.0010,rng); fz=plain(name+'_lint',tuple(min(1,v*1.5+.07) for v in tint),.9,.6); strands('lint',A+B_,ra+rb,fz,col)
        E=[]; u=rng.uniform(.04,.96,520); p=t.at(np.full(520,1.),u); d=p-t.at(np.full(520,.9),u); d/=np.linalg.norm(d,axis=1,keepdims=True)
        for i in range(520):
            e=d[i]+rng.normal(0,.6,3); e/=np.linalg.norm(e); l=.0014*math.exp(rng.normal(0,.7)); a=[p[i]-e*.0004]
            for _ in range(4): e=e+rng.normal(0,.35,3); e/=np.linalg.norm(e); a.append(np.maximum(a[-1]+e*l/4,[-9,-9,.0003]))
            E.append(np.stack(a))
        strands('fray',E,[.00005]*len(E),plain(name+'_fray',(.62,.58,.50),.9,.4),col)
        if badge: patch(c,col,*badge,rng)
        scales_ice([c,t],col,11,150,seed,SCALE,ICE)
    return col
def fleece(name,s,n,lo,hi,rng,mat,col,length=.011,mask=None):
    """render script"""
    L=[];R=[]; v=rng.uniform(lo,hi,n); u=rng.uniform(0,1,n); p=s.at(v,u); nn=s.at(v,u,1.)-p
    for i in range(n):
        if mask is not None and not mask(v[i],u[i],p[i]): continue
        ax=nn[i]+rng.normal(0,.45,3); ax/=np.linalg.norm(ax); a=np.cross(ax,rng.normal(0,1,3)); a/=np.linalg.norm(a); b=np.cross(ax,a); l=length*rng.uniform(.65,1.15); cr=rng.uniform(.0011,.0021); turns=rng.uniform(1.4,2.6); ph=rng.uniform(0,6.28); w=np.linspace(0,1,12); core=p[i]+ax*(w*l*.62)[:,None]+(a*np.cos(w*turns*6.28+ph)[:,None]+b*np.sin(w*turns*6.28+ph)[:,None])*(cr*np.minimum(1,w*3))[:,None]
        for _ in range(9): q=core+rng.normal(0,.00042,3)+np.cumsum(rng.normal(0,.00012,(12,3)),0); q[:,2]=np.maximum(q[:,2],.0004); L.append(q); R.append(np.linspace(.000050,.000022,12))
    strands(name,L,R,mat,col)
def trapper(name,tint,seed,hero=False):
    col=newcol(name); rng=np.random.default_rng(seed); q=(100,400) if hero else (20,84); c=crown(.084,.102,.118,*q,4,pw=.58,seed=seed,slump=.13,fold=.8,front=0,detail=hero); r=rim(c)

    def sheet(nv,nu,f): vv,uu=np.meshgrid(np.linspace(0,1,nv),np.linspace(-1,1,nu),indexing='ij'); P=np.array([[f(vv[i,j],uu[i,j]) for j in range(nu)] for i in range(nv)]); return Surf(P,False,P[...,[0,1]]+P[...,[2,2]]*np.array([.3,1.]))
    n1,n2=(40,120) if hero else (7,22)
    def ff(v,u):
        th=u*1.02; hgt=.062*(1-.45*abs(u)**4); p=c.at(np.array([.02+v*hgt/.118*.62]),np.array([(th/(2*math.pi))%1]))[0]; o=np.array([math.sin(th),-math.cos(th),0]); return p+o*(.004+.011*math.sin(math.pi*min(1,v*.8+.15))+.003*noise.noise(V((u*3,v*2,seed))))
    fl=sheet(n1,n2,ff)
    def ear(sg):
        def f(v,u):
            th=sg*math.pi/2+.10*sg+u*.62; p=c.at(np.array([.012]),np.array([(th/(2*math.pi))%1]))[0]; w=1-.55*v**2.2; ln=.100*math.sqrt(max(0,1-(abs(u)**2.6)))*1.0+.004; x=p[0]+sg*ln*v; y=p[1]*(1-v)+(p[1]*w+.004)*v; z=max(0,p[2]+.006)*(1-v)**3+.0085+.010*max(0,noise.noise(V((x*16,y*16,seed+sg))))*v+.010*v**3*(.5+.5*math.sin(u*2+sg)); return (x,y,z)
        return sheet(n1,n2,f)
    e1,e2=ear(-1),ear(1); seat([c,r,fl,e1,e2])
    for e in(fl,e1,e2):
        if e is not fl and e.N[...,2].mean()<0: e.N=-e.N
    if (fl.N*(fl.P-c.P.reshape(-1,3).mean(0))).sum()<0: fl.N=-fl.N
    for s_ in(c,e1,e2): s_.stain=np.clip(s_.stain+.75*np.clip(ns(s_.P,21,seed+30)*2.2-.45,0,1),0,1); s_.wear=np.clip(s_.wear+.35*np.clip(ns(s_.P,34,seed+31)*2-.4,0,1),0,1)
    def under(s,d):
        b=Surf(s.P-s.N*d,False,s.uv); return b
    su=cloth(name+'_suede',tint,rough=.95,sheen=.45,bump=1.3,wornto=(.42,.27,.15),vary=not hero,**SUEDE); wo=cloth(name+'_wool',(.52,.42,.29),tex='felt',size=.12,mean=.48,rough=1,sheen=.3,bump=1.5,vary=False)
    mesh(name+'_mesh',[(c,0,True),(r,0,False),(fl,1,False),(e1,0,False),(e2,0,False)]+[(under(x,.0055),1,True) for x in(e1,e2)],[su,wo],col)
    wm=plain(name+'_curls',(.56,.45,.31),.75,.4)
    if hero:
        th=plain(name+'_thread',(.30,.20,.11),.6,.2); seamlines(c,4,rng,th,col,off=.0042); fleece('fleece_front',fl,3300,.0,1,rng,wm,col);
        for e in(e1,e2): fleece('fleece_ear',Surf(e.P-e.N*.002,False,e.uv),2600,.05,1,rng,wm,col,.010,mask=lambda v,u,p:abs(u-.5)>.462 or v>.955)
        X=[]
        for e in(e1,e2):
            a=np.linspace(.04,.93,200); X+=stitches((e.at(a,np.full(200,.10)),e.at(a,np.full(200,.10),1.)-e.at(a,np.full(200,.10))),rng=rng); X+=stitches((e.at(a,np.full(200,.90)),e.at(a,np.full(200,.90),1.)-e.at(a,np.full(200,.90))),rng=rng); a=np.linspace(.10,.90,160); X+=stitches((e.at(np.full(160,.93),a),e.at(np.full(160,.93),a,1.)-e.at(np.full(160,.93),a)),rng=rng)
        strands('ear_rows',X,[.00024]*len(X),th,col); A,ra=lint(c,9000,.0008,rng); strands('nap',A,ra,plain(name+'_nap',tuple(min(1,v*1.4+.03) for v in tint),.9,.6),col)
        K=[]
        for e,sg in((e1,-1),(e2,1)):
            p=e.at(np.array([.95]),np.array([.5]))[0]; w=np.linspace(0,1,60); y=p[1]+.055*w*sg*.6+.018*np.sin(w*5+sg); x=p[0]+sg*(.006+.030*np.sin(w*3.0)); z=np.interp(w,[0,.12,1],[p[2]+.002,.0022,.0018]); core=np.stack([x,y,z],1); d=np.gradient(core,axis=0); d/=np.linalg.norm(d,axis=1,keepdims=True); a=np.cross(d,[0,0,1]);
            for k3 in range(3): f=w*70+k3*2.094; K.append(core+a*(np.cos(f)*.0008)[:,None]+np.array([0,0,1])*(np.sin(f)*.0008)[:,None])
        strands('cord',K,[.0009]*len(K),plain(name+'_cord',(.10,.065,.035),.8,.3),col); scales_ice([c,e1,e2],col,16,120,seed,SCALE,ICE)
    else: fleece('fleece_front',fl,420,.0,1,rng,wm,col,.012)
    return col
def beret(name,tint,seed,hero=False):
    col=newcol(name); rng=np.random.default_rng(seed); nt,nth=(110,400) if hero else (24,84); t=np.linspace(0,1,nt); th=np.arange(nth)/nth*2*math.pi; T,TH=np.meshgrid(t,th,indexing='ij'); prof=np.array([(.082,0),(.083,.010),(.092,.017),(.112,.023),(.128,.030),(.132,.036),(.126,.042),(.105,.047),(.075,.050),(.04,.0515),(.0006,.0515)]); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(prof,axis=0),axis=1))]; d/=d[-1]; r=np.interp(t,d,prof[:,0]); z=np.interp(t,d,prof[:,1]); ker=np.ones(max(3,nt//16))/max(3,nt//16)
    P=np.stack([r[:,None]*np.sin(TH)*.97,-r[:,None]*np.cos(TH)*1.03,np.broadcast_to(z[:,None],T.shape)],-1); m=np.clip((T-.12)/.3,0,1); s=np.clip(P[...,0]/.13,-1,1); P[...,2]-=m*(.012*s*np.abs(s)+.010*np.clip(s,0,1)**2*0); P[...,0]+=.016*m*(1-np.clip(T-.9,0,.1)*0); n=normals(P,True); n*=np.sign((n*(P-[0,0,.02])).sum()); P+=n*(m*(ns(P,15,seed)*.008+ns(P,34,seed+2)*.0035+np.clip(1-np.abs(ns(P,20,seed+4))*3-.55,0,1)*.004))[...,None]; P[...,2]=np.maximum(P[...,2],.0002+.004*m)
    uv=np.stack([P[...,0]+.4,P[...,1]+.4],-1); c=Surf(P,True,uv); c.period=1e9; c.T=T; c.salt=.35*np.clip(ns(P,26,seed+9)*2.2-.8,0,1); c.stain=.5*np.clip(ns(P,18,seed+10)*2-.6,0,1); ri=rim(c,.004,.0015); seat([c,ri]); m_=cloth(name+'_felt',tint,rough=.96,sheen=.55,bump=1.2,wornto=(.22,.21,.2),vary=not hero,**FELT); mesh(name+'_mesh',[(c,0,True),(ri,0,False)],[m_],col)
    p=c.P[-1].mean(0); K=[np.stack([p+[0,0,-.001],p+[.0006,0,.004],p+[.0018,.0006,.0085],p+[.0040,.0012,.0118]])]; strands('stalk',K,[np.array([.0016,.0013,.0012,.0007])],plain(name+'_stalk',tint,.95,.5),col)
    if hero: A,ra=lint(c,42000,.0022,rng,.000013); strands('nap',A,ra,plain(name+'_nap',tuple(min(1,v*1.8+.03) for v in tint),.9,.7),col); scales_ice([c],col,8,170,seed,SCALE,ICE)
    return col
def rainhat(name,tint,seed,hero=False):
    """render script"""
    col=newcol(name); rng=np.random.default_rng(seed); q=(100,400) if hero else (20,84); c=crown(.080,.099,.104,*q,6,pw=.55,seed=seed,slump=.08,lean=(.004,.004),fold=.55,puff=.0012,front=0,detail=hero)
    nv=46 if hero else 9; nth=q[1]; v=np.linspace(0,1,nv); th=np.arange(nth)/nth*2*math.pi; VV,TH=np.meshgrid(v,th,indexing='ij'); L=.046+.058*(.5-.5*np.cos(TH))**1.6; base=c.at(np.full(nth,.01),th/(2*math.pi)); P=base[None]+np.stack([np.sin(TH),-np.cos(TH),np.zeros_like(TH)],-1)*(L*VV)[...,None]; P[...,2]+=.004-VV*L*.34-.020*VV**2*np.abs(np.sin(TH))**2+.011*VV*np.sin(TH*3+seed)*.6+.006*VV*ns(P,14,seed); pr=np.clip((VV-.965)/.035,0,1); row=sum(np.exp(-(((VV-w)*L)/.0008)**2) for w in(.22,.44,.66,.90)); P[...,2]-=pr**2*.0012+(row*.0004 if hero else 0)
    t=Surf(P,True,np.stack([P[...,0]+.5,P[...,1]+.5],-1)); t.period=1e9; bt=Surf(P-np.array([0,0,.0016]),True,t.uv); bt.period=1e9; seat([c,t,bt]); dz=.62*np.quantile(t.P[-3:,:,2],.75)
    z=t.P[...,2]-dz; w_=.004; t.P[...,2]=.0020+w_*np.log1p(np.exp(np.clip(z/w_,-30,30)))+.0012*np.clip(ns(t.P,26,seed+12),0,1); bt.P=t.P-np.array([0,0,.0016]); c.P[...,2]=c.P[...,2]-dz+.0035
    j_=t.P[0,:,2]-c.at(np.full(nth,.01),th/(2*math.pi))[:,2]; c.P[...,2]+=np.median(j_); [q_.renorm() for q_ in(c,t,bt)]
    if (c.N*(c.P-c.P.reshape(-1,3).mean(0))).sum()<0: c.N=-c.N
    for q_ in(t,bt):
        if q_.N[...,2].mean()<0: q_.N=-q_.N

    for s_ in(c,t): s_.salt=.55*np.clip(ns(s_.P,20,seed+3)*2.6-.9,0,1); s_.stain=.8*np.clip(ns(s_.P,16,seed+4)*2.2-.75,0,1); s_.wear=.6*np.clip(1-np.abs(ns(s_.P,30,seed+6))*7,0,1)*np.clip(ns(s_.P,11,seed+7)*2,0,1)
    m=cloth(name+'_oilskin',tint,tex='suede',size=.24,mean=.30,rough=.34,sheen=0,bump=.35,contrast=.35,wornto=(.62,.52,.30),coat=.35,vary=not hero); nt=m.node_tree; [setattr(n.image,'name',n.image.name) for n in nt.nodes if n.type=='TEX_IMAGE']
    mesh(name+'_mesh',[(c,0,True),(t,0,False),(bt,0,True)],[m],col)
    if hero:
        th_=plain(name+'_thread',(.40,.30,.08),.6,.1); seamlines(c,6,rng,th_,col); X=[]; u=np.linspace(0,1,1500)
        for w in(.22,.44,.66,.90): X+=stitches((t.at(np.full(1500,w),u),t.at(np.full(1500,w),u,1.)-t.at(np.full(1500,w),u)),rng=rng)
        strands('rows',X,[.00021]*len(X),th_,col); scales_ice([c,t],col,14,520,seed,SCALE,plain(name+'_drops',(1,1,1),.0,0,Transmission_Weight=1.,IOR=1.33))
    return col
def fedora(name,tint,seed,hero=False):
    """render script"""
    col=newcol(name); rng=np.random.default_rng(seed); nt,nth=(150,480) if hero else (30,96); th=np.arange(nth)/nth*2*math.pi; sst=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
    prof=np.array([(1.,0),(.985,.018),(.965,.040),(.94,.064),(.905,.086),(.85,.103),(.76,.113),(.62,.117),(.42,.117),(.2,.116),(.004,.1155)]); q=prof*np.array([.09,1]); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))]; d/=d[-1]; t=np.linspace(0,1,nt); ker=np.ones(5)/5; r=np.convolve(np.pad(np.interp(t,d,prof[:,0]),2,'edge'),ker,'valid'); z=np.convolve(np.pad(np.interp(t,d,prof[:,1]),2,'edge'),ker,'valid')
    T,TH=np.meshgrid(t,th,indexing='ij'); X=np.sin(TH); Y=-np.cos(TH); P=np.stack([.079*r[:,None]*X,.100*r[:,None]*Y,np.broadcast_to(z[:,None],T.shape)],-1); x,y,h=P[...,0].copy(),P[...,1].copy(),P[...,2]/.117
    P[...,2]-=.034*np.exp(-(x/(.017+.010*sst(-.08,.08,y)))**2)*sst(.108,.060,np.abs(y+.006))*sst(.55,.95,h)
    for sg in(-1,1): w=np.exp(-((x-sg*.047)/.022)**2-((y+.060)/.026)**2)*sst(.35,.85,h); P[...,0]-=sg*.017*w; P[...,1]+=.008*w; P[...,2]-=.006*w
    P[...,0]+=.007*h**2; P[...,1]+=.006*h**2; P[...,2]*=1-.05*np.clip(h,0,1)*(1+Y*.6*r[:,None]); n=normals(P,True); n*=np.sign((n*(P-[0,0,.05])).sum()); m=sst(.02,.25,T); P+=n*(m*(ns(P,16,seed)*.0052+ns(P,37,seed+2)*.0020+np.clip(1-np.abs(ns(P,24,seed+4))*3.2-.6,0,1)*.0035))[...,None]
    R=np.linalg.norm(P[...,:2],axis=-1); uv=np.where((h>.93)[...,None],P[...,:2]+.4,np.stack([TH*.09+.1,P[...,2]+.02],-1)); uv=np.stack([P[...,0]+.4+P[...,2]*X*.8,P[...,1]+.4+P[...,2]*Y*.8],-1); c=Surf(P,True,uv); c.period=1e9
    nv=60 if hero else 11; v=np.linspace(0,1,nv); VV,TB=np.meshgrid(v,th,indexing='ij'); L=.056+.005*np.cos(TB)+.0025*np.sin(TB*2+1); up=np.abs(np.sin(TB))**1.6; back=np.clip(-np.cos(TB),0,1)**2
    B=P[0][None]+np.stack([np.sin(TB),-np.cos(TB),0*TB],-1)*(L*VV)[...,None]*np.array([1,1.,1]); B[...,2]=.0070*(1-VV)**2+.0195*up*VV**2.3+.006*back*VV**2+.0030*VV*ns(B*[1,1,0],11,seed+7)+.0020*VV*np.sin(TB*5+seed)*up+.0008*ns(B,42,seed+8); B[...,2]-=B[...,2].min(); thick=.0024; pr=np.clip((VV-.975)/.025,0,1)
    nb=normals(B,True); nb*=np.sign(nb[...,2].mean()); top=B+nb*thick*(1-.5*pr**2)[...,None]; bot=B+nb*thick*.5*(pr**2)[...,None]; t_=Surf(top,True,B[...,:2]+.4); b_=Surf(bot[::-1],True,B[::-1,:,:2]+.4); e=B[-1]; ed=Surf(np.stack([top[-1],top[-1]*.35+bot[-1]*.65+nb[-1]*0+np.stack([np.sin(th),-np.cos(th),0*th],-1)*.0009,bot[-1]]),True,np.stack([B[-1,:,:2]+.4]*3))
    for q_ in(t_,b_,ed): q_.period=1e9
    lift=top[0,:,2]-c.P[0,:,2]-.0006; f_=np.exp(-(T/.12)**2); c.P[...,2]+=lift[None]*f_+lift.mean()*(1-f_); [q_.renorm() for q_ in(c,t_,b_,ed)]
    if (c.N*(c.P-[0,0,.05])).sum()<0: c.N=-c.N
    if t_.N[...,2].mean()<0: t_.N=-t_.N
    H_=c.P[...,2]; tide=.046+.006*ns(c.P*[1,1,0],24,seed+21)+.0025*ns(c.P*[1,1,0],80,seed+22); c.salt=np.clip(.9*np.exp(-((H_-tide)/.0016)**2)*np.clip(.6+1.4*ns(c.P,30,seed+23),0,1)+.4*np.exp(-((H_-tide-.012)/.0011)**2)*np.clip(ns(c.P,26,seed+24)*2.2,0,1),0,1); c.stain=np.clip(.62*sst(0,.004,tide-H_)+.35*np.clip(ns(c.P,20,seed+25)*2-.5,0,1),0,1)
    cur=np.exp(-((np.abs(c.P[...,0]-.007)-.024)/.006)**2)*sst(.75,.98,h); c.wear=np.clip(.65*cur*np.clip(.6+1.5*ns(c.P,70,seed+26),0,1)+.4*np.clip(ns(c.P,33,seed+27)*2-.5,0,1),0,1); t_.wear=np.clip(1.0*np.exp(-((1-VV)*L/.0022)**2)*np.clip(.7+1.3*ns(t_.P,85,seed+28),0,1)+.30*np.clip(ns(t_.P,30,seed+29)*2-.3,0,1),0,1); ed.wear[:]=np.clip(.75+1.2*ns(ed.P,90,seed+28),0,1); t_.stain=np.clip(.7*np.exp(-(VV*L/.010)**2)+.55*np.clip(ns(t_.P,19,seed+30)*2.3-.55,0,1),0,1); t_.salt=.6*np.exp(-((VV*L-.013-.006*ns(t_.P*[1,1,0],30,seed+31))/.0010)**2)*np.clip(.4+1.6*ns(t_.P,34,seed+32),0,1)
    m_=cloth(name+'_felt',tint,rough=.97,sheen=.5,bump=.8,contrast=.7,wornto=(.40,.33,.25),vary=not hero,**FELT); mesh(name+'_mesh',[(c,0,True),(t_,0,False),(b_,0,False),(ed,0,False)],[m_],col)

    zz=np.linspace(0,1,40 if hero else 5); hr=.034; rows=[]; Hc=c.P[...,2]
    for w in zz:
        a=c.P[0,:,2]+.0012+w*hr; j=np.array([np.interp(a[i],Hc[:nt//2,i],np.arange(nt//2)) for i in range(nth)]); rows.append(c.at(j/(nt-1),th/(2*math.pi),.0011+.0009*(1-w)*np.clip(.5+ns(np.stack([np.stack([c.P[0,:,0],c.P[0,:,1],0*th],-1)]),30,seed+40)[0]*2,0,1)))
    rb=Surf(np.stack(rows),True,np.stack([np.broadcast_to((th*.09)[None],(len(zz),nth)),np.broadcast_to((zz*hr)[:,None],(len(zz),nth))],-1)); rb.period=2*math.pi*.09; rb.P-=0; rb.stain=.45*np.clip(ns(rb.P,28,seed+41)*2,0,1); rb.salt=.8*np.exp(-((zz[:,None]*hr-.022-.005*ns(rb.P*[1,1,0],26,seed+42))/.0013)**2)*np.clip(.5+1.5*ns(rb.P,40,seed+43),0,1); rb.wear[[0,-1]]=.8; rb.wear[[1,-2]]=.4
    if hero: rb.P+=rb.N*np.sign((rb.N*(rb.P-[0,0,.03])).sum())*(.00022*np.sin(zz*hr/.0011*2*math.pi))[:,None,None]; rb.renorm()
    rm=cloth(name+'_ribbon',(.030,.022,.018),tex='twill',size=.05,mean=.30,contrast=.5,rough=.55,sheen=.15,bump=.35,wornto=(.30,.24,.18),vary=not hero); parts=[(rb,0,True)]
    u0=.76;
    for w0,w1,o in((-.020,.020,.0022),(-.0045,.0045,.0042)):
        uu=np.linspace(w0,w1,40 if hero else 5); G=[]
        for w in np.linspace(.03,.97,24 if hero else 4): i=u0+uu/(2*math.pi*.09); pp=rb.at(np.full(len(uu),w),i); nn=np.stack([np.sin(i*2*math.pi),-np.cos(i*2*math.pi),0*i],-1); k=(uu-w0)/(w1-w0); G.append(pp+nn*(o+.0022*np.sin(k*math.pi)**.5*(1-.5*abs(2*w-1)) -.0016*np.exp(-(uu/.004)**2)*(w1>.01))[:,None])
        g=Surf(np.stack(G),False,np.stack(np.meshgrid(uu+.3,np.linspace(0,hr,len(G))),-1)); g.wear[:, [0,-1]]=.7; parts.append((g,0,True))
    mesh(name+'_ribbon',parts,[rm],col)
    if hero:
        A,ra=lint(c,34000,.0016,rng,.000014,lo=.30); B_,rb_=lint(t_,20000,.0015,rng,.000014); E_=lint(ed,6000,.0019,rng,.000015); strands('nap',A+B_+E_[0],ra+rb_+E_[1],plain(name+'_nap',tuple(min(1,v*1.7+.03) for v in tint),.9,.6),col); th_=plain(name+'_thread',(.16,.11,.07),.6,.2); u=np.linspace(0,1,1400); X_=[]
        for w in(.03,.97): X_+=stitches((rb.at(np.full(1400,w),u),np.stack([np.sin(u*6.2832),-np.cos(u*6.2832),0*u],-1)),st=.0022,gap=.0030,rng=rng)
        strands('ribbon_thread',X_,[.00016]*len(X_),th_,col); drops=plain(name+"_drops",(1,1,1),.0,0,Transmission_Weight=1.,IOR=1.33); scales_ice([c],col,5,160,seed,SCALE,drops); scales_ice([t_],col,7,420,seed+1,SCALE,drops); rim_=Surf(np.stack([t_.at(np.full(nth,w),th/(2*math.pi)) for w in(.90,.93,.96,.985)]),True,np.zeros((4,nth,2))); rim_.N=np.stack([t_.N[-3]]*4); scales_ice([rim_],col,0,300,seed+2,SCALE,drops)
    return col
if __name__=='__main__':
    fedora('HERO_hat_felt',(.105,.074,.050),81,hero=True); fedora('HAT_felt',(.070,.055,.045),82); fedora('HAT_felt2',(.030,.030,.033),83)
    if os.environ.get('HAT_ONLY')=='felt': D.libraries.write(HERE+'/hat_felt.blend',{D.collections['HERO_hat_felt']},fake_user=True,compress=True); [print('HATS',c.name,[len(o.data.polygons) if o.type=='MESH' else len(o.data.points) for o in c.objects],[round(max(v.co[i] for v in c.objects[0].data.vertices)-min(v.co[i] for v in c.objects[0].data.vertices),3) for i in range(3)],min(v.co.z for v in c.objects[0].data.vertices)) for c in D.collections]; sys.exit()

    cap('HERO_hat_cap',(.30,.030,.024),(.46,.40,.32),11,hero=True,badge=([('MARINO',.0118,.0060),('SCALLOPS',.0074,-.0048),('SINCE 1961',.0046,-.0122)],.064,.040,.047,plain('BADGE_a',(.56,.50,.36),.9,.3),plain('BADGE_ai',(.035,.05,.10),.55,.2)))
    cap('HERO_hat_kid',(.50,.30,.045),(.70,.62,.44),23,k=.83,hero=True,badge=([('LITTLE',.0088,.0062),('FLUKE',.0128,-.0052)],.044,.034,.039,plain('BADGE_b',(.68,.66,.58),.9,.3),plain('BADGE_bi',(.05,.11,.26),.55,.2)))
    trapper('HERO_hat_trapper',(.135,.066,.030),31,hero=True); beret('HERO_hat_beret',(.030,.032,.040),41,hero=True); rainhat('HERO_hat_rain',(.62,.36,.022),51,hero=True)

    for i,(tint,sd) in enumerate((((.022,.034,.075),61),((.26,.032,.026),62),((.030,.030,.032),63),((.24,.19,.11),64),((.055,.075,.04),65),((.42,.40,.36),66))): cap(f'HAT_cap{i+1}',tint,(.4,.4,.4),sd,k=1+.02*(i%3))
    trapper('HAT_trapper',(.13,.068,.034),71); trapper('HAT_trapper2',(.045,.043,.042),72); beret('HAT_beret',(.028,.030,.036),73); beret('HAT_beret2',(.11,.022,.022),74); rainhat('HAT_rain',(.60,.35,.022),75)
    for c in D.collections:
        P=[v.co for o in c.objects if o.type=='MESH' for v in o.data.vertices]; print('HATS',c.name,'poly',sum(len(o.data.polygons) for o in c.objects if o.type=='MESH'),'hair pts',sum(len(o.data.points) for o in c.objects if o.type=='CURVES'),'size',[round(max(p[i] for p in P)-min(p[i] for p in P),3) for i in range(3)],'min z',round(min(p.z for p in P),4))
    D.orphans_purge(do_recursive=True)
    G=lambda *n:{D.collections[k] for k in n}
    for f,c in(('hat_felt',G('HERO_hat_felt')),('hat_caps',G('HERO_hat_cap','HERO_hat_kid')),('hat_trapper',G('HERO_hat_trapper')),('hat_soft',G('HERO_hat_beret','HERO_hat_rain')),('hats_crowd',{c for c in D.collections if c.name.startswith('HAT_')})): D.libraries.write(f'{HERE}/{f}.blend',c,fake_user=True,compress=True)
