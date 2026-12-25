"""render script"""
import bpy,math,os,json
import numpy as np
from mathutils import Vector as V, Matrix, Quaternion
H=os.path.dirname(os.path.abspath(__file__)); TEX=H+'/tex/'; pi=math.pi; MM=.001; LAST=None
SMOOTH=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((np.asarray(x,float)-a)/(b-a),0,1))

BOWL=[(0,5.0),(9,4.9),(15.5,4.6),(18.0,4.0),(18.9,2.6),(19.2,.9),(19.7,.15),(20.4,0),(21.0,.05),(21.5,.5),(21.8,1.8),(22.05,3.8),(22.7,5.4),(24.6,7.3),(28.0,10.4),(32.4,16.0),(36.4,23.9),(39.5,32.0),(42.3,39.2),(45.2,44.2),(47.9,47.1),(48.75,47.8),(49.0,48.25),(48.75,48.62),(48.2,48.7),(47.5,48.35),(46.2,47.2),(43.5,44.4),(40.8,39.9),(37.8,33.0),(34.4,25.5),(30.0,18.5),(24.5,13.0),(18.0,9.7),(10,8.35),(4,8.05),(0,8.0)]
LID=[(0,14.1),(5,14.0),(10,13.5),(18,11.8),(26.5,8.9),(34,5.3),(39.5,2.1),(41.3,.55),(42.0,.05),(42.7,.05),(43.3,.45),(43.5,1.15),(43.2,1.95),(41.5,3.9),(36,7.5),(28,11.3),(19,14.3),(13.2,15.8),(11.0,16.8),(10.1,18.4),(10.4,20.6),(11.5,23.0),(11.95,24.0),(11.6,24.6),(10.9,24.8),(10.2,24.5),(9.4,22.9),(8.3,20.9),(6.6,19.9),(3,19.6),(0,19.6)]
SAUCER=[(0,2.5),(14,2.4),(22,2.2),(25.6,1.7),(26.5,.6),(27.1,.08),(28.0,0),(28.9,.08),(29.5,.7),(30.2,2.5),(32.0,3.7),(38,5.7),(47,9.7),(53.5,13.8),(55.4,15.3),(55.9,16.0),(55.6,16.5),(54.9,16.5),(53.8,15.8),(49.5,13.0),(43,9.7),(36,7.4),(30.5,6.7),(28.0,7.0),(26.4,6.9),(25.2,5.9),(24.5,4.6),(23.2,4.2),(18,4.15),(8,4.1),(0,4.1)]
BZ=4.24; TEA=37.1; KTOP=24.8
WOB={'bowl':(.0021,.16,1),'lid':(.0016,.12,4),'saucer':(.0035,.35,8)}
def curve(P,step):
    """render script"""
    P=np.array(P,float); Q=np.vstack([2*P[0]-P[1],P,2*P[-1]-P[-2]]); out=[]
    for i in range(1,len(Q)-2):
        p0,p1,p2,p3=Q[i-1:i+3]; t0=0; t1=t0+np.linalg.norm(p1-p0)**.5; t2=t1+np.linalg.norm(p2-p1)**.5; t3=t2+np.linalg.norm(p3-p2)**.5
        d=np.linalg.norm(p2-p1); a=(p2-p1)/d; b=(p3-p2)/np.linalg.norm(p3-p2); c=(p1-p0)/np.linalg.norm(p1-p0); turn=math.acos(np.clip(a@b,-1,1))+math.acos(np.clip(a@c,-1,1)); n=max(2,int(round(max(d/step,turn/.24))))
        t=t1+(t2-t1)*np.arange(n)[:,None]/n
        A1=(t1-t)/(t1-t0)*p0+(t-t0)/(t1-t0)*p1; A2=(t2-t)/(t2-t1)*p1+(t-t1)/(t2-t1)*p2; A3=(t3-t)/(t3-t2)*p2+(t-t2)/(t3-t2)*p3
        B1=(t2-t)/(t2-t0)*A1+(t-t0)/(t2-t0)*A2; B2=(t3-t)/(t3-t1)*A2+(t-t1)/(t3-t1)*A3; out.append((t2-t)/(t2-t1)*B1+(t-t1)/(t2-t1)*B2)
    out=np.vstack(out+[P[-1:]]); out[:,0]=np.maximum(out[:,0],0); return out
def arclen(p): return np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))])
def wob(kind,th):
    a,h,sd=WOB[kind]; r=np.random.default_rng(sd); c=r.random(8)*6.28; th=np.asarray(th)
    return a*(.55*np.cos(2*th+c[0])+.3*np.cos(3*th+c[1])+.15*np.cos(5*th+c[2])), h*(.5*np.cos(th+c[3])+.35*np.cos(2*th+c[4])+.15*np.cos(3*th+c[5]))
def warp(kind,r,z,th):
    a,h=wob(kind,th); return r*(1+a),z+h*SMOOTH(0,{'bowl':48,'lid':-1,'saucer':16}[kind] or 1,z) if kind!='lid' else z+h*SMOOTH(20,43,r)
P_={k:curve(p,s) for k,p,s in(('bowl',BOWL,1.1),('lid',LID,1.0),('saucer',SAUCER,1.3))}
def _arcs():
    out={}
    for k,p in P_.items():
        s=arclen(p); i=int(p[:,0].argmax()); f=lambda z,side:float(np.interp(z,*(lambda a:(a[0][np.argsort(a[0])],a[1][np.argsort(a[0])]))((p[:i,1],s[:i]) if side=='o' else (p[i:,1],s[i:]))))
        g=lambda r,side:float(np.interp(r,p[:i,0],s[:i])) if side=='o' else float(np.interp(-r,-p[i:,0],s[i:]))
        d=dict(L=float(s[-1]),lip=float(s[i]))
        if k=='bowl': j=int(p[:20,1].argmin()); d.update(foot=float(s[(np.abs(p[:,0]-21.75)+(p[:,1]>4)*99+(np.arange(len(p))>i)*99).argmin()]),band0=g(39.6,'o'),band1=g(42.7,'o')+1.9,tea=f(TEA,'i'))
        if k=='lid': d.update(line=g(40.2,'i'),foot=float(s[p[:,1].argmax()]))
        if k=='saucer': d.update(line=g(53.0,'i'),foot=float(s[(np.abs(p[:,0]-28)+(np.arange(len(p))>i)*99).argmin()]),well=g(24.4,'i'))
        out[k]=d
    return out

def link(o,p=None): bpy.context.scene.collection.objects.link(o); o.parent=p; return o
def empty(n,p=None,loc=(0,0,0)): o=link(bpy.data.objects.new(n,None),p); o.empty_display_size=.02; o.location=loc; return o
def mesh(name,co,quads,mat,par=None,tris=None,uv=None,attrs=None):
    """render script"""
    me=bpy.data.meshes.new(name); co=np.asarray(co,float)*MM; q=np.asarray(quads,np.int32).reshape(-1,4); t=np.zeros((0,3),np.int32) if tris is None else np.asarray(tris,np.int32).reshape(-1,3)
    me.vertices.add(len(co)); me.vertices.foreach_set('co',co.ravel().astype(np.float32)); me.loops.add(q.size+t.size); me.loops.foreach_set('vertex_index',np.concatenate([q.ravel(),t.ravel()]))
    me.polygons.add(len(q)+len(t)); me.polygons.foreach_set('loop_start',np.concatenate([np.arange(len(q))*4,q.size+np.arange(len(t))*3]).astype(np.int32))
    if uv is not None: l=me.uv_layers.new(name='UVMap'); l.data.foreach_set('uv',np.asarray(uv,np.float32).ravel())
    for n,a in(attrs or {}).items(): x=me.attributes.new(n,'FLOAT','POINT'); x.data.foreach_set('value',np.asarray(a,np.float32))
    me.update(calc_edges=True); me.validate(); me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),bool)); me.materials.append(mat); return link(bpy.data.objects.new(name,me),par)
def lathe(name,kind,mat,par,seg=256):
    p=P_[kind]; s=arclen(p); n=len(p); th=np.arange(seg)*2*pi/seg; r,z=warp(kind,p[:,0][None],p[:,1][None],th[:,None]); r=np.broadcast_to(r,(seg,n)); z=np.broadcast_to(z,(seg,n))

    co=np.stack([r*np.cos(th)[:,None],r*np.sin(th)[:,None],z],-1).reshape(-1,3)
    k,i=np.meshgrid(np.arange(seg),np.arange(n-1),indexing='ij'); k2=(k+1)%seg; q=np.stack([k*n+i,k2*n+i,k2*n+i+1,k*n+i+1],-1).reshape(-1,4)
    u0,u1=k/seg,(k+1)/seg; v0,v1=1-s[i]/s[-1],1-s[i+1]/s[-1]; uv=np.stack([np.stack([u0,v0],-1),np.stack([u1,v0],-1),np.stack([u1,v1],-1),np.stack([u0,v1],-1)],-2).reshape(-1,2)

    j=np.arange(n); im=int(p[:,0].argmax()); q_=lambda c,w:np.exp(-((s-c)/w)**2); at=_arcs()[kind]; R=np.random.default_rng(3); ph=R.random(3)*6; jit=(np.sin(3*th+ph[0])+.6*np.sin(8*th+ph[1])+.4*np.sin(19*th+ph[2]))[:,None]
    if kind=='bowl': i0=int((np.abs(p[:,0]-19.15)+(j>im)*99+np.abs(p[:,1]-1.2)).argmin()); i1=int((np.abs(p[:,0]-21.65)+(j>im)*99+np.abs(p[:,1]-1.1)).argmin()); a,b=s[i0],s[i1]; pool=q_(at['foot']+3.4,1.5)+.6*q_(s[int((np.abs(p[:,0]-18)+(j>im)*99).argmin())],1.6)
    elif kind=='saucer': a,b=at['foot']-1.1,at['foot']+1.2; pool=q_(s[int((np.abs(p[:,0]-30.6)+(j>im)*99).argmin())],1.6)+.8*q_(at['well'],1.1)+.35*q_(at['well']-6,3)
    else: a,b=at['foot']-.75,at['foot']+.7; i0=int((np.abs(p[:,0]-10.2)+(j<im)*99+np.abs(p[:,1]-18)).argmin()); pool=.9*q_(s[i0]-.6,1.7)+.7*q_(s[-1]-7.2,1.3)
    bare=SMOOTH(-.12,.12,np.minimum(s[None]-a-.16*jit,b+.16*jit-s[None])); tile=lambda x:np.broadcast_to(x,(seg,n)).ravel()
    return mesh(name,co,q,mat,par,uv=uv,attrs=dict(bare=tile(bare),pool=tile(np.clip(pool[None]*(1+.16*jit),0,1.2)),lipd=tile(np.abs(s-s[im])),inner=tile((j>im) if kind!='lid' else (j<im))))
def shell(C,N,t):
    """render script"""
    nu,nv=C.shape[:2]; a=(C+N*t[...,None]/2).reshape(-1,3); b=(C-N*t[...,None]/2).reshape(-1,3); n=nu*nv; i,j=np.meshgrid(np.arange(nu-1),np.arange(nv-1),indexing='ij'); f=np.stack([i*nv+j,(i+1)*nv+j,(i+1)*nv+j+1,i*nv+j+1],-1).reshape(-1,4)
    e=np.concatenate([np.arange(nv),np.arange(1,nu)*nv+nv-1,(nu-1)*nv+np.arange(nv-2,-1,-1),np.arange(nu-2,0,-1)*nv]); e2=np.roll(e,-1)
    return np.vstack([a,b]),np.vstack([f[:,::-1],f+n,np.stack([e,e2,e2+n,e+n],-1)])
def normals(C): du=np.gradient(C,axis=0); dv=np.gradient(C,axis=1); n=np.cross(du,dv); return n/np.maximum(np.linalg.norm(n,axis=-1,keepdims=True),1e-9)
class Bag:
    def __init__(s): s.v=[];s.f=[];s.a={};s.n=0
    def add(s,v,f,**at):
        s.v.append(v); s.f.append(f+s.n); s.n+=len(v)
        for k,x in at.items(): s.a.setdefault(k,[]).append(np.broadcast_to(np.asarray(x,float),(len(v),)))
    def co(s): return np.vstack(s.v)
    def make(s,name,mat,par,co=None): return mesh(name,s.co() if co is None else co,np.vstack(s.f),mat,par,attrs={k:np.concatenate(x) for k,x in s.a.items()})
def tube(P,r,k=10):
    P=np.array(P,float); T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True); up=np.array([.31,.77,.55]); A=np.cross(T,up); A/=np.linalg.norm(A,axis=1,keepdims=True); B=np.cross(T,A); a=np.arange(k)*2*pi/k; r=np.broadcast_to(r,(len(P),))
    v=(P[:,None]+r[:,None,None]*(np.cos(a)[None,:,None]*A[:,None]+np.sin(a)[None,:,None]*B[:,None])).reshape(-1,3); i,j=np.meshgrid(np.arange(len(P)-1),np.arange(k),indexing='ij'); return v,np.stack([i*k+j,i*k+(j+1)%k,(i+1)*k+(j+1)%k,(i+1)*k+j],-1).reshape(-1,4)

class G:
    def __init__(s,name):
        s.m=bpy.data.materials.new(name); s.m.use_nodes=True; s.N=s.m.node_tree.nodes; s.L=s.m.node_tree.links; s.b=next(n for n in s.N if n.type=='BSDF_PRINCIPLED'); s.p=s.b.inputs; s.out=next(n for n in s.N if n.type=='OUTPUT_MATERIAL'); f=s.N.new('NodeFrame'); f.name='LOOK'; s.c={}
    def n(s,t,**k): q=s.N.new('ShaderNode'+t); [setattr(q,a,b) for a,b in k.items()]; return q
    def put(s,v,i):
        if hasattr(v,'links'): s.L.new(v,i)
        elif isinstance(v,tuple) and len(v)==3 and len(i.default_value)==4: i.default_value=(*v,1)
        else: i.default_value=v
    def set(s,**k): [s.put(v,s.p[a.replace('_',' ')]) for a,v in k.items()]
    def m_(s,op,*a,clamp=False): q=s.n('Math',operation=op,use_clamp=clamp); [s.put(v,q.inputs[i]) for i,v in enumerate(a)]; return q.outputs[0]
    def add(s,*a): r=a[0]; [r:=s.m_('ADD',r,x) for x in a[1:]]; return r
    def mul(s,*a): r=a[0]; [r:=s.m_('MULTIPLY',r,x) for x in a[1:]]; return r
    def mix(s,f,a,b,mode='MIX'): q=s.n('Mix',data_type='RGBA',blend_type=mode); s.put(f,q.inputs[0]); s.put(a,q.inputs[6]); s.put(b,q.inputs[7]); return q.outputs[2]
    def attr(s,k):
        if k not in s.c: s.c[k]=s.n('Attribute',attribute_name=k).outputs['Fac']
        return s.c[k]
    def obj(s):
        if 'o' not in s.c: s.c['o']=s.n('TexCoord').outputs['Object']
        return s.c['o']
    def noise(s,mm,det=3,rough=.55,dist=0,vec=None,stretch=None):
        q=s.n('TexNoise'); q.inputs['Scale'].default_value=1000/mm; q.inputs['Detail'].default_value=det; q.inputs['Roughness'].default_value=rough; q.inputs['Distortion'].default_value=dist; v=vec or s.obj()
        if stretch: mp=s.n('Mapping'); mp.inputs['Scale'].default_value=stretch; s.L.new(v,mp.inputs[0]); v=mp.outputs[0]
        s.L.new(v,q.inputs['Vector']); return q.outputs[0]
    def ramp(s,x,a,b,c=0.,d=1.): q=s.n('MapRange',interpolation_type='SMOOTHSTEP'); s.put(x,q.inputs[0]); [setattr(q.inputs[i+1],'default_value',v) for i,v in enumerate((a,b,c,d))]; return q.outputs[0]
    def bump(s,h,mm,nrm=None,st=1.): q=s.n('Bump'); q.inputs['Strength'].default_value=st; q.inputs['Distance'].default_value=mm*MM; s.L.new(h,q.inputs['Height']); nrm and s.L.new(nrm,q.inputs['Normal']); return q.outputs[0]
def porcelain(kind,gold=None,translucency=1.):
    """render script"""
    g=G('盖碗_瓷_'+kind); i=bpy.data.images.load(f'{TEX}gaiwan_{kind}.jpg',check_existing=True); i.colorspace_settings.name='Non-Color'; t=g.n('TexImage',image=i,interpolation='Cubic'); t.extension='REPEAT'; sp=g.n('SeparateColor'); g.L.new(t.outputs[0],sp.inputs[0]); gr,st,ink=sp.outputs[:3]
    bare,pool,lip=g.attr('bare'),g.attr('pool'),g.attr('lipd'); big=g.noise(26,3); mid=g.noise(5,4,.6); fine=g.noise(.35,2)
    c=g.mix(g.ramp(big,.3,.7),(.80,.785,.735),(.845,.835,.80)); c=g.mix(g.mul(pool,.62),c,(.56,.665,.625))
    c=g.mix(g.mul(ink,.90),c,(.050,.088,.215))

    vo=g.n('TexVoronoi'); vo.inputs['Scale'].default_value=1000/5.2; g.L.new(g.obj(),vo.inputs['Vector']); cs=g.n('SeparateColor'); g.L.new(vo.outputs['Color'],cs.inputs[0]); rr=g.mul(g.ramp(cs.outputs[0],.80,1.,0.,1.),.036); pin=g.m_('MULTIPLY',g.m_('SUBTRACT',1.,g.m_('SMOOTH_MIN' if False else 'DIVIDE',vo.outputs['Distance'],g.add(rr,1e-4)),clamp=True),g.m_('GREATER_THAN',cs.outputs[0],.80)); pin=g.ramp(pin,0,.45)
    c=g.mix(g.mul(pin,g.ramp(cs.outputs[1],.35,.6,.25,.85)),c,(.13,.075,.035))
    c=g.mix(g.mul(st,g.add(.55,g.mul(mid,.55))),c,(.225,.098,.026)); c=g.mix(g.mul(gr,.10),c,(.45,.33,.20))
    clay=g.mix(g.ramp(fine,.35,.7),(.62,.545,.44),(.47,.385,.285)); clay=g.mix(g.ramp(mid,.45,.7,0,.75),clay,(.20,.155,.11)); c=g.mix(bare,c,clay)
    g.set(Base_Color=c,Roughness=g.add(.42,g.mul(bare,.45)),Specular_IOR_Level=.12,Subsurface_Weight=g.m_('SUBTRACT',g.m_('SUBTRACT',.92,g.mul(bare,.5)),g.mul(ink,.35),clamp=True),Subsurface_Radius=(1.,.70,.42),Subsurface_Scale=.0030*translucency)
    glaze=g.m_('SUBTRACT',1.,bare); g.set(Coat_Weight=glaze,Coat_IOR=1.52,Coat_Roughness=g.m_('ADD',g.add(.018,g.mul(gr,.30)),g.mul(st,.16),clamp=True))
    h=g.add(g.mul(g.noise(13,1,.4),.055),g.mul(g.noise(3.1,2,.5),.0055),g.mul(gr,.0012),g.mul(pin,-.05),g.mul(ink,.0015)); n=g.bump(h,1.); body=g.bump(g.mul(fine,bare),.09,n); g.set(Normal=body,Coat_Normal=n)
    if gold:
        s0,s1,gap=gold; uv=g.n('SeparateXYZ'); g.L.new(g.n('TexCoord').outputs['UV'],uv.inputs[0]); L=_arcs()[kind]['L']; s=g.m_('MULTIPLY',g.m_('SUBTRACT',1.,uv.outputs[1]),L); n1=g.noise(9,3); s=g.add(s,g.mul(g.m_('SUBTRACT',n1,.5),.35))
        line=g.mul(g.ramp(s,s0-.05,s0+.05),g.ramp(s,s1+.05,s1-.05)); wear=g.noise(2.0,5,.72,.3); u=uv.outputs[0]; away=g.add(*[g.mul(g.ramp(g.m_('ABSOLUTE',g.m_('SUBTRACT',u,a)),w,w*.55),k) for a,w,k in gap],g.mul(g.ramp(s,s1-.5,s1),.13),g.mul(n1,.12)); keep=g.ramp(g.m_('SUBTRACT',wear,g.mul(away,.62)),.27,.31); k=g.mul(line,keep)
        c2=g.mix(g.mul(line,.16),c,(.38,.24,.10)); g.put(c2,g.p['Base Color']); au=g.n('BsdfPrincipled'); au.inputs['Base Color'].default_value=(.80,.52,.20,1); au.inputs['Metallic'].default_value=1; g.put(g.add(.20,g.mul(mid,.22),g.mul(gr,.2)),au.inputs['Roughness']); g.L.new(g.bump(g.add(g.mul(k,.012),g.mul(g.noise(.5,2),.004)),1.,n),au.inputs['Normal'])
        mx=g.n('MixShader'); g.L.new(k,mx.inputs[0]); g.L.new(g.b.outputs[0],mx.inputs[1]); g.L.new(au.outputs[0],mx.inputs[2]); g.L.new(mx.outputs[0],g.out.inputs[0])
    return g.m
def liquid(name,ior=1.333,absorb=None):
    """render script"""
    g=G(name); g.N.remove(g.b); gl=g.n('BsdfGlass'); gl.inputs['Roughness'].default_value=0; gl.inputs['IOR'].default_value=ior; tr=g.n('BsdfTransparent'); tr.inputs[0].default_value=(.97,.97,.97,1); lp=g.n('LightPath'); mx=g.n('MixShader'); g.L.new(g.m_('MAXIMUM',lp.outputs['Is Shadow Ray'],lp.outputs['Is Diffuse Ray']),mx.inputs[0]); g.L.new(gl.outputs[0],mx.inputs[1]); g.L.new(tr.outputs[0],mx.inputs[2]); g.L.new(mx.outputs[0],g.out.inputs[0])
    if absorb: va=g.n('VolumeAbsorption'); d=max(absorb)*1.02; va.inputs['Color'].default_value=(*[1-a/d for a in absorb],1); va.inputs['Density'].default_value=d; g.L.new(va.outputs[0],g.out.inputs['Volume'])
    return g.m
def petal_mat():
    g=G('盖碗_茉莉'); e,b=g.attr('edge'),g.attr('base'); n=g.noise(1.7,4,.6); f=g.noise(.45,2); edge=g.ramp(g.add(e,g.mul(g.m_('SUBTRACT',n,.5),.85)),.62,1.12)
    c=g.mix(b,(.86,.835,.735),(.70,.72,.44)); c=g.mix(g.mul(edge,.72),c,(.66,.43,.14)); c=g.mix(g.mul(g.ramp(n,.66,.78),.55),c,(.40,.21,.065)); g_=g.attr('green'); c=g.mix(g_,c,(.30,.31,.09))
    vein=g.m_('ABSOLUTE',g.m_('SINE',g.add(g.mul(g.attr('across'),16.),g.mul(n,3.))))
    g.set(Base_Color=c,Roughness=.38,Subsurface_Weight=1.,Subsurface_Radius=(1.,.82,.55),Subsurface_Scale=.0011,Specular_IOR_Level=.3,Coat_Weight=.85,Coat_Roughness=.07,Coat_IOR=1.34,Normal=g.bump(g.add(g.mul(vein,.018),g.mul(f,.03)),1.))
    tr=g.n('BsdfTransparent'); tr.inputs[0].default_value=(1,.97,.86,1); mx=g.n('MixShader'); g.L.new(g.mul(g.m_('SUBTRACT',1.,g_),g.add(.05,g.mul(b,.22),g.mul(f,.10))),mx.inputs[0]); g.L.new(g.b.outputs[0],mx.inputs[1]); g.L.new(tr.outputs[0],mx.inputs[2]); g.L.new(mx.outputs[0],g.out.inputs[0]); return g.m
def leaf_mat():
    g=G('盖碗_茶叶'); n=g.noise(4,5,.62); f=g.noise(.8,3); a,u=g.attr('across'),g.attr('along'); k=g.attr('tone')
    c=g.mix(g.ramp(n,.3,.7),(.150,.155,.034),(.255,.215,.060)); c=g.mix(k,c,(.21,.125,.034)); vv=g.m_('ABSOLUTE',a); mid=g.ramp(vv,.10,.02); side=g.ramp(g.m_('SINE',g.mul(g.m_('SUBTRACT',u,g.mul(vv,.13)),58.)),.86,1.,0,.7); c=g.mix(g.mul(mid,.6),c,(.36,.34,.13)); c=g.mix(g.mul(side,.4),c,(.30,.29,.10)); c=g.mix(g.mul(g.ramp(vv,.80,1.),.7),c,(.13,.065,.02))
    h=g.add(g.mul(mid,.09),g.mul(side,.05),g.mul(f,.06)); tl=g.n('BsdfTranslucent'); g.L.new(g.mix(.5,c,(.42,.40,.06)),tl.inputs[0]); g.set(Base_Color=c,Roughness=.34,Coat_Weight=.6,Coat_Roughness=.10,Normal=g.bump(h,1.)); mx=g.n('MixShader'); mx.inputs[0].default_value=.38; g.L.new(g.b.outputs[0],mx.inputs[1]); g.L.new(tl.outputs[0],mx.inputs[2]); g.L.new(mx.outputs[0],g.out.inputs[0]); return g.m

def flower(bag,R,tilt,az,loc,openk=1.,scale=1.):
    """render script"""
    M=np.array(Matrix.Rotation(az,3,'Z')@Matrix.Rotation(tilt,3,'Y')); place=lambda v:(v*scale)@M.T+np.array(loc)
    for n,a0,a1,L,W,r0,z0 in((6,.72*openk,.75,9.6,3.1,1.0,0),(6,.40*openk,.72,9.0,3.0,.85,.5),(4,.10*openk,.42,7.4,2.6,.55,.9)):
        ph=R.random()*6
        for k in range(n):
            nu,nv=20,11; u=np.linspace(0,1,nu); v=np.sin(np.linspace(-1,1,nv)*pi/2); l=L*R.uniform(.84,1.10); w=W*R.uniform(.86,1.12)*(.16+.84*SMOOTH(-.08,.52,u))*np.sqrt(np.clip(1-np.clip((u-.60)/.405,0,1)**2.3,0,1)); al=a0*R.uniform(.7,1.3)+a1*R.uniform(.6,1.35)*u**1.3-.55*R.uniform(0,1.)*SMOOTH(.72,1,u); ds=l/(nu-1)
            rr=r0+np.concatenate([[0],np.cumsum(np.sin(al[1:])*ds)]); zz=z0+np.concatenate([[0],np.cumsum(np.cos(al[1:])*ds)]); cup=R.uniform(.14,.34); tw=R.uniform(-.28,.28); p=R.random(4)*6; U,VV=np.meshgrid(u,v,indexing='ij')
            off=cup*(VV**2)*w[:,None]+tw*VV*w[:,None]*U+.22*np.sin(5*U+p[0])*VV+.16*np.sin(9*U+p[1]+2*VV)*np.abs(VV)*U+.13*np.sin(3.2*VV+p[2]+4*U)*U
            C=np.stack([rr[:,None]-np.cos(al)[:,None]*off,w[:,None]*VV,zz[:,None]+np.sin(al)[:,None]*off],-1); t=.17*(1-.55*np.abs(VV)**4)*(1-.45*SMOOTH(.8,1,U))*(1+.6*(1-SMOOTH(0,.25,U))); vs,f=shell(C,normals(C),t); a=ph+2*pi*k/n+R.uniform(-.16,.16); c,s=math.cos(a),math.sin(a); vs=vs@np.array([[c,s,0],[-s,c,0],[0,0,1]])
            d=np.maximum(np.abs(VV)**3*SMOOTH(.15,.6,U),SMOOTH(.62,1,U)); x=lambda q:np.tile(q.ravel(),2); bag.add(place(vs),f,edge=x(d),base=x(1-SMOOTH(0,.32,U)),green=0,across=x(VV))
    z=np.linspace(1.4,-7.5,14); v,f=tube(np.stack([.25*np.sin(z*.5),0*z,z],-1),np.interp(z,[-7.5,-6,-1,1.4],[.95,.70,.95,1.35]),14); bag.add(place(v),f,edge=0,base=.8,green=np.repeat(SMOOTH(-1,-6,z)*.45,14),across=0)
    for k in range(8):
        a=k*pi/4+R.uniform(-.2,.2); t=np.linspace(0,1,9); l=R.uniform(3.6,5.2); o=R.uniform(.5,1.6); rr=.95+o*t**1.5; v,f=tube(np.stack([rr*np.cos(a+.2*t),rr*np.sin(a+.2*t),-7.2+l*t],-1),.24*(1-.75*t),6); bag.add(place(v),f,edge=0,base=0,green=1,across=0)
    z=np.linspace(-7.2,-10.5,6); v,f=tube(np.stack([.12*(z+7.2)**2*.3,0*z,z],-1),np.linspace(1.0,.45,6),10); bag.add(place(v),f,edge=0,base=0,green=1,across=0)
def leaf(bag,R,L,W,place,bend=.5,fold=.35,twist=.5,tone=0.,clamp=None):
    nu,nv=30,9; u=np.linspace(0,1,nu); v=np.linspace(-1,1,nv); w=W*np.sin(pi*np.clip(u*.955+.03,0,1)**.86)**.9*(1-.25*u); U,VV=np.meshgrid(u,v,indexing='ij'); ser=1+.05*(np.arange(nu)%2)*SMOOTH(.12,.25,u); al=bend*(u-.35)*2+.25*np.sin(u*7+R.random()*6); ds=L/(nu-1); x=np.concatenate([[0],np.cumsum(np.cos(al[1:])*ds)]); z=np.concatenate([[0],np.cumsum(np.sin(al[1:])*ds)]); p=R.random(3)*6
    tw=twist*(u-.5)*2; y=VV*(w*ser)[:,None]; h=fold*np.abs(VV)**1.4*w[:,None]+.10*W*np.sin(11*U+p[0]+2*VV)*np.abs(VV)+.05*W*np.sin(23*U+p[1])*VV**2; yy=y*np.cos(tw)[:,None]-h*np.sin(tw)[:,None]; hh=y*np.sin(tw)[:,None]+h*np.cos(tw)[:,None]
    C=np.stack([x[:,None]-L/2-np.sin(al)[:,None]*hh,yy,z[:,None]+np.cos(al)[:,None]*hh],-1); C=place(C); C=clamp(C) if clamp else C; vs,f=shell(C,normals(C),.19*(1-.5*np.abs(VV)**3)); x_=lambda q:np.tile(q.ravel(),2); bag.add(vs,f,across=x_(VV),along=x_(U),tone=tone)
def rot(z,y=0,x=0): return np.array(Matrix.Rotation(z,3,'Z')@Matrix.Rotation(y,3,'Y')@Matrix.Rotation(x,3,'X'))
def inner_r(z):
    p=P_['bowl']; i=int(p[:,0].argmax())+4; return np.interp(z,p[i:,1][::-1],p[i:,0][::-1])
def inner_z(r): p=P_['bowl']; i=int(p[:,0].argmax())+4; return np.interp(r,p[i:,0][::-1],p[i:,1][::-1])
def bessel(m,z):
    t=(np.arange(48)+.5)*pi/48; return np.stack([np.cos(m*a-z*np.sin(a)) for a in t]).mean(0)

WAVES=((0,5.4,.052,.55,1.),(1,6.6,.040,.34,-.83),(3,4.7,.050,.20,1.37))
LV=(-12,-8,-4,4,8)
def tea_mesh(bag_pts,mat,par,seg=320,dr=.42):
    RW=lambda L:float(inner_r(TEA+L)); R0=RW(0); lc,hm=2.4,1.45; ov=.34; d=np.concatenate([np.arange(0,R0-4,dr),R0-4+4*(np.linspace(0,1,17)**.75)]); d[0]=0; th=np.arange(seg)*2*pi/seg

    def top(L):
        Rw=RW(L); r=d*(1+(Rw/R0-1)*SMOOTH(.55,1,d/R0)); z=np.zeros_like(r)
        for _ in range(4): z=hm*np.exp(-(Rw+z*.42-r)/lc*1.15)*SMOOTH(0,1,(r-(Rw-14))/10); z=np.minimum(z,hm); r=np.where(d>=R0-4,np.minimum(d*(1+(Rw/R0-1)*SMOOTH(.55,1,d/R0))+z*.42*SMOOTH(R0-4,R0,d),99),r)
        r[-1]=float(inner_r(TEA+L+z[-1]))+ov; return r,z

    n=260; cs=2*R0/n; g=np.zeros((n,n)); q=bag_pts[(bag_pts[:,2]>-.05)&(bag_pts[:,2]<.8)]; ix=((q[:,0]+R0)/cs).astype(int).clip(0,n-1); iy=((q[:,1]+R0)/cs).astype(int).clip(0,n-1); np.maximum.at(g,(iy,ix),np.clip(q[:,2]-.02,0,.55))
    for _ in range(26):
        for ax,sh in((0,1),(0,-1),(1,1),(1,-1)): g=np.maximum(g,np.roll(g,sh,ax)*math.exp(-cs/.95))

    for _ in range(3): g=(g+np.roll(g,1,0)+np.roll(g,-1,0)+np.roll(g,1,1)+np.roll(g,-1,1))/5
    r,z=top(0); X,Y=r[:,None]*np.cos(th),r[:,None]*np.sin(th); fx,fy=(X+R0)/cs-.5,(Y+R0)/cs-.5; i,j=fx.astype(int).clip(0,n-2),fy.astype(int).clip(0,n-2); a,b=(fx-i).clip(0,1),(fy-j).clip(0,1); dim=(g[j,i]*(1-a)+g[j,i+1]*a)*(1-b)+(g[j+1,i]*(1-a)+g[j+1,i+1]*a)*b; dim*=SMOOTH(R0-1,R0-5,r)[:,None]; dim[0]=dim[0].mean()
    zb=lambda L:np.linspace(TEA+L+.6,8.3,26)[1:]
    def whole(L):
        r,z=top(L); zs=zb(L); rs=inner_r(zs)+ov; T=np.stack([r[:,None]*np.cos(th),r[:,None]*np.sin(th),z[:,None]+dim+L],-1); S=np.stack([rs[:,None]*np.cos(th),rs[:,None]*np.sin(th),np.broadcast_to((zs-TEA-.12)[:,None],(len(zs),seg))],-1); return np.concatenate([T.reshape(-1,3),S.reshape(-1,3),[[0,0,8-TEA-ov]]])
    co=whole(0); nr=len(d)+25; k,m=np.meshgrid(np.arange(nr-1),np.arange(seg),indexing='ij'); m2=(m+1)%seg; f=np.stack([k*seg+m,(k+1)*seg+m,(k+1)*seg+m2,k*seg+m2],-1).reshape(-1,4)[seg:]; c=nr*seg; m=np.arange(seg); m2=(m+1)%seg

    tri=np.concatenate([np.stack([0*m,seg+m,seg+m2],-1),np.stack([(nr-1)*seg+m,0*m+c,(nr-1)*seg+m2],-1)]); keep=np.ones(len(co),bool); keep[1:seg]=False; idx=np.cumsum(keep)-1; o=mesh('盖碗_茶汤',co[keep],idx[f],mat,par,tris=idx[tri])
    base=o.shape_key_add(name='Basis'); nt=len(d)*seg; A=.115
    def keyf(name,cc,expr,tea):
        k=o.shape_key_add(name=name,from_mix=False); k.data.foreach_set('co',(cc[keep]*MM).astype(np.float32).ravel()); k.slider_min=-2; k.slider_max=2; dv=k.driver_add('value').driver; dv.type='SCRIPTED'
        for n_ in('ripple','hz','phase','level'):
            if n_[0] in {'r':expr,'h':expr,'p':expr,'l':expr}[n_[0]].replace('cos','').replace('sin','').replace('frame','').replace('max','').replace('min','').replace('abs',''): v=dv.variables.new(); v.name=n_[0]; v.targets[0].id=tea; v.targets[0].data_path=f'["{n_}"]'
        dv.expression=expr
    tea=par.parent
    for L in LV: s=abs(L)-4; keyf(f'level{L}',whole(L),(f'max(0,1-abs(l{-L:+d})/4)' if abs(L)<max(LV) or L==-8 else (f'min(1,max(0,(-l-8)/4))' if L<0 else 'min(1,max(0,(l-4)/4))')),tea)
    for m_,lam,al,k_,sp in WAVES:
        kap=2*pi/lam-1j*al; e=bessel(m_,kap*d)/abs(bessel(m_,np.array([kap*R0]))[0]); e=e*k_*A*SMOOTH(R0,R0-1.6,d)*(1 if m_ else 1)
        for nm,cplx,tr in(('c',1,'cos'),('s',1j,'sin')):
            dz=np.real(e[:,None]*cplx*np.exp(1j*m_*th)[None]); cc=co.copy(); cc[:nt,2]+=dz.ravel(); keyf(f'ripple{m_}{nm}',cc,f'r*{tr}(6.28318*h*{sp}*frame/30+p)',tea)
    return o

def drops(name,spec,mat,par):
    """render script"""
    P=np.array([s[0] for s in spec]); N=np.array([s[1] for s in spec]); r=np.array([s[2] for s in spec]); hh=np.array([s[3] for s in spec]); R=np.random.default_rng(5); bg=r>.55; V_=[];F=[];b=0
    for sel,nr,nk in((bg,6,20),(~bg,3,9)):
        P1,N1,r1,h1=P[sel],N[sel],r[sel],hh[sel]; m=len(P1)
        if not m: continue
        A=np.cross(N1,[.3,.8,.52]); A/=np.linalg.norm(A,axis=1,keepdims=True); B=np.cross(N1,A); ro=np.sin(np.linspace(0,1,nr+1)[1:]*pi/2); a=np.arange(nk)*2*pi/nk; ph=R.random((m,3))*6; out=1+.09*np.cos(2*a[None]+ph[:,:1])+.06*np.cos(3*a[None]+ph[:,1:2])+.03*np.cos(5*a[None]+ph[:,2:])
        rr=ro[None,:,None]*(1+(out[:,None]-1)*ro[None,:,None])*r1[:,None,None]; z=(h1*r1)[:,None,None]*(1-ro[None,:,None]**2)**.62-.035; v=P1[:,None,None]+rr[...,None]*(np.cos(a)[None,None,:,None]*A[:,None,None]+np.sin(a)[None,None,:,None]*B[:,None,None])+np.broadcast_to(z,rr.shape)[...,None]*N1[:,None,None]
        apex=P1+N1*(h1*r1-.035)[:,None]; bot=P1-N1*.05; n=nr*nk+2; V_.append(np.concatenate([v.reshape(m,-1,3),apex[:,None],bot[:,None]],1).reshape(-1,3)); k,j=np.meshgrid(np.arange(nr-1),np.arange(nk),indexing='ij'); q=np.stack([k*nk+j,(k+1)*nk+j,(k+1)*nk+(j+1)%nk,k*nk+(j+1)%nk],-1).reshape(-1,4); j=np.arange(nk); t=np.concatenate([np.stack([0*j+nr*nk,j,(j+1)%nk],-1),np.stack([(nr-1)*nk+j,0*j+nr*nk+1,(nr-1)*nk+(j+1)%nk],-1)])
        o=b+np.arange(m)[:,None,None]*n; F.append((q[None]+o).reshape(-1,4)); F.append((t[None]+o).reshape(-1,3)); b+=n*m
    return mesh(name,np.vstack(V_),np.vstack([f for f in F if f.shape[1]==4]),mat,par,tris=np.vstack([f for f in F if f.shape[1]==3]))
def on_surface(kind,s,th):
    """render script"""
    p=P_[kind]; S=arclen(p); f=lambda x:(np.interp(x,S,p[:,0]),np.interp(x,S,p[:,1])); r,z=f(s); r1,z1=f(s+.4); r0,z0=f(s-.4); tr,tz=r1-r0,z1-z0; l=np.hypot(tr,tz); nr,nz=tz/l,-tr/l; r,z=warp(kind,r,z,th); return np.stack([r*np.cos(th),r*np.sin(th),z],-1),np.stack([nr*np.cos(th),nr*np.sin(th),nz],-1)

_SD=None; _DR=.25; _R0,_Z0=15.,25.
def _sd_table():
    """render script"""
    global _SD
    p=P_['bowl'][P_['bowl'][:,1]>_Z0-6]; k=np.linalg.norm(np.diff(p,axis=0),axis=1)<5; A,B=p[:-1][k],p[1:][k]; D=B-A; l=(D*D).sum(1); r=np.arange(_R0,65,_DR)[:,None]; out=[]
    for zz in np.arange(_Z0,75,_DR):
        x,y=r-A[:,0],zz-A[:,1]; t=np.clip((x*D[:,0]+y*D[:,1])/l,0,1); d=np.sqrt(((x-t*D[:,0])**2+(y-t*D[:,1])**2).min(1)); c=(((A[:,1]>zz)!=(B[:,1]>zz))&(r<A[:,0]+y/np.where(D[:,1]==0,1e-9,D[:,1])*D[:,0])).sum(1)%2==1; out.append(np.where(c,-d,d))
    _SD=np.array(out)
def sdf(Q):
    """render script"""
    if _SD is None: _sd_table()
    th=np.arctan2(Q[:,1],Q[:,0]); a,h=wob('bowl',th); r=(np.hypot(Q[:,0],Q[:,1])/(1+a)-_R0)/_DR; z=(Q[:,2]-h*SMOOTH(0,48,Q[:,2])-_Z0)/_DR; r=np.clip(r,0,_SD.shape[1]-1.01); z=np.clip(z,0,_SD.shape[0]-1.01); i=r.astype(int); j=z.astype(int); u,v=r-i,z-j
    return (_SD[j,i]*(1-u)+_SD[j,i+1]*u)*(1-v)+(_SD[j+1,i]*(1-u)+_SD[j+1,i+1]*u)*v
def lid_points(nth=300):
    p=P_['lid']; p=p[(p[:,0]>19)&(p[:,1]<11.5)]; th=np.arange(nth)*2*pi/nth; r,z=warp('lid',p[:,0][None],p[:,1][None],th[:,None]); return np.stack([r*np.cos(th)[:,None],r*np.sin(th)[:,None],np.broadcast_to(z,r.shape)],-1).reshape(-1,3)
def tiltm(a,b,yaw):
    v=V((a,b,0)); return np.array((Matrix.Rotation(v.length,3,v.normalized()) if v.length>1e-9 else Matrix.Identity(3))@Matrix.Rotation(yaw,3,'Z'))
def drop(pts,M,xy,z0,gap=.02,it=40):
    """render script"""
    q=pts@M.T+np.array([*xy,0]); z=z0
    for _ in range(it):
        d=sdf(q+[0,0,z]).min()-gap
        if abs(d)<.004: break
        z-=d if d>0 else d*1.6
    return z
def settle(xy,yaw=0.,a0=(0,0)):
    """render script"""
    pts=lid_points(144); com=np.array([0,0,11.5])
    def E(ab,z0=62.):
        M=tiltm(*ab,yaw); q=pts
        z=drop(q,M,xy,z0); return z+(M@com)[2],z
    x=np.array(a0,float); e,z=E(x); st=.10; u=np.array(xy,float); u=u/np.hypot(*u) if np.hypot(*u)>.1 else np.array([1.,0]); D=[np.array([-u[1],u[0]]),u]; D=[D[0],-D[0],D[1],-D[1]]
    while st>.0008:
        ok=False
        for d in D:
            y=x+st*d; e2,z2=E(y,z+20)
            if e2<e-1e-4: x,e,z,ok=y,e2,z2,True; break
        if not ok: st*=.5
    return x,drop(lid_points(720),tiltm(*x,yaw),xy,z+3)
def part(g,n): return g[n]
def _owner(o):
    while o.parent and 'gaiwan' not in o: o=o.parent
    return o
def pose_lid(pose='斜搭',g=None,az=None,shift=None,loc=(.112,-.030,0),yaw=.7):
    """render script"""
    g=g or LAST; lid,bowl=g['lid'],g['bowl']; lid.rotation_mode='QUATERNION'; az=(g['open_az'] if az is None else az)-bowl.rotation_euler.z
    if pose=='仰放':
        M=Matrix.Rotation(yaw,4,'Z')@Matrix.Rotation(pi,4,'X'); L=bowl.matrix_basis.inverted()@Matrix.Translation((loc[0],loc[1],loc[2]+(KTOP+.02)*MM))@M; lid.location=L.to_translation(); lid.rotation_quaternion=L.to_quaternion(); lid['pose']=pose; return dict(pose=pose)
    s={'斜搭':23.,'半掩':3.4,'盖正':0.}[pose] if shift is None else shift; xy=s*np.array([math.cos(az),math.sin(az)]); ax=np.array([-math.sin(az),math.cos(az)]); a0=ax*{'斜搭':.40,'半掩':-.08,'盖正':0}[pose]
    x,z=settle(xy,yaw,a0); lid.location=V((*xy,z))*MM; M=tiltm(*x,yaw); lid.rotation_quaternion=Matrix(M.tolist()).to_quaternion(); q=lid_points(720)@M.T+[*xy,z]; d=sdf(q); c=q[d<.09]; lid['pose']=pose; lid['tilt']=[float(v) for v in x]; lid['yaw']=yaw; lid['xy']=[float(v) for v in xy]; lid['z']=float(z)
    low=float(q[np.hypot(q[:,0],q[:,1])<44,2].min()-TEA-g['tea']['level']); return dict(pose=pose,tilt_deg=round(math.degrees(float(np.hypot(*x))),1),above_tea_mm=round(low,1),min_gap_mm=round(float(d.min()),3),contacts=[(round(math.degrees(t))) for t in np.unique(np.round(np.arctan2(c[:,1],c[:,0]),1))])
def rattle(lid,f0,f1,amp=.25,hz=8.5,seed=0,step=1):
    """render script"""
    if 'tilt' not in lid: raise ValueError('先 pose_lid 成 斜搭/半掩/盖正')
    x0=np.array(lid['tilt']); xy=np.array(lid['xy']); yaw=lid['yaw']; z0=lid['z']; pts=lid_points(720); q=pts@tiltm(*x0,yaw).T+[*xy,z0]; pts=pts[sdf(q)<2.6]; n=np.hypot(*x0); ax=x0/n if n>.02 else np.array([-xy[1],xy[0]])/np.hypot(*xy) if np.hypot(*xy)>1 else np.array([1.,0]); side=np.array([-ax[1],ax[0]])
    env=(lambda f:np.interp(f,*zip(*amp))) if isinstance(amp,(list,tuple)) else (lambda f:amp*float(SMOOTH(f0-1,f0+6,f)*SMOOTH(f1+1,f1-3,f))); R=np.random.default_rng(seed); ph=R.random(6)*6; hits=[]; last=0; lid.rotation_mode='QUATERNION'; qp=None; keys=[]
    for f in range(int(f0),int(f1)+1,step):
        t=f/30*2*pi*hz; e=env(f) if f<f1 else 0.; w=np.sin(t+1.3*np.sin(t*.137+ph[0])); mod=.62+.38*np.sin(t*.213+ph[1])*np.sin(t*.081+ph[2]); u=e*mod*(.75*w+.25*np.sin(t*1.71+ph[3])); v=e*mod*.35*np.sin(t*.77+ph[4])
        x=x0+ax*u/40+side*v/40; M=tiltm(*x,yaw+.0009*e*np.sin(t*.31+ph[5])/.25); z=drop(pts,M,xy,z0+1.5) if e>0 else z0; lid.location=V((*xy,z))*MM; q=Matrix(M.tolist()).to_quaternion()
        if qp: q.make_compatible(qp)
        qp=q; lid.rotation_quaternion=q; lid.keyframe_insert('location',frame=f); lid.keyframe_insert('rotation_quaternion',frame=f); s=np.sign(u)
        if last and s and s!=last: hits.append(f)
        last=s or last
    linear(lid); return hits
def fcurves(o):
    a=o.animation_data.action if o.animation_data else None
    if not a: return []
    if hasattr(a,'fcurves'): return list(a.fcurves)
    return [c for l in a.layers for s in l.strips for b in s.channelbags for c in b.fcurves]
def linear(o,path=None):
    for c in fcurves(o):
        if path is None or c.data_path==path:
            for k in c.keyframe_points: k.interpolation='LINEAR'
def ripple(g,keys):
    t=g['tea']
    for f,v in keys: t['ripple']=float(v); t.keyframe_insert('["ripple"]',frame=f)
    linear(t,'["ripple"]')
def level(g,keys):
    t=g['tea']
    for f,v in keys: t['level']=float(v); t.keyframe_insert('["level"]',frame=f)
def spin(g,f0,f1,rps=.16,decay=2.2,rest=.02,step=4):
    """render script"""
    s=g['swirl']; a0=s.rotation_euler.z
    for f in list(range(int(f0),int(f1),step))+[int(f1)]: t=(f-f0)/30; s.rotation_euler.z=a0+2*pi*(rest*t+rps*decay*(1-math.exp(-t/decay))); s.keyframe_insert('rotation_euler',index=2,frame=f)
    linear(s,'rotation_euler')

def build(pose='斜搭',open_az=math.radians(60),level_mm=0.,seed=7,gold=True,condensation=1.,bubbles=True,translucency=1.,spill=True):
    global LAST
    R=np.random.default_rng(seed); g=empty('盖碗_根'); g['gaiwan']=1; sa=empty('盖碗_saucer',g); bo=empty('盖碗_bowl',g,(.0006,-.0005,BZ*MM)); bo.rotation_euler.z=.35; li=empty('盖碗_lid',bo); te=empty('盖碗_tea',bo,(0,0,TEA*MM)); sw=empty('盖碗_swirl',te)
    for k,o in dict(saucer=sa,bowl=bo,lid=li,tea=te,swirl=sw).items(): g[k]=o
    g['open_az']=open_az; g['rim_z']=(BZ+48.7)*MM; g['rim_r']=.049; g['tea_z']=(BZ+TEA)*MM
    for k,v,a,b,d in(('ripple',0.,0.,1.,'茶面细纹'),('hz',2.3,0.,12.,'细纹每秒走几圈'),('phase',0.,-100.,100.,'相位'),('level',float(level_mm),-12.,8.,'茶面升降，毫米')): te[k]=v; te.id_properties_ui(k).update(min=a,max=b,description=d)
    A=_arcs(); at=A['bowl']; mb=porcelain('bowl',(at['lip']-1.55,at['lip']-.35,((.63,.085,1.),(.22,.05,.62),(.80,.03,.5))) if gold else None,translucency); ml=porcelain('lid',None,translucency); ms=porcelain('saucer',None,translucency)
    lathe('盖碗_碗胎',  'bowl',mb,bo,288); lathe('盖碗_盖胎','lid',ml,li,256); lathe('盖碗_托胎','saucer',ms,sa,224)

    fl=Bag()
    for x,y,t,a,o,z in((-13.5,8.0,.38,.6,1.08,-3.0),(11.0,14.5,1.02,3.9,.85,-1.6),(5.5,-17.0,1.40,5.2,.95,-.6)): flower(fl,R,t,a,(x,y,z),o)
    lf=Bag(); up=lambda x,y,z,a,b,c:(lambda C:C@rot(a,b,c).T+[x,y,z])
    for L,W,x,y,z,a,b,c,be,to in((21,3.6,-21,-14,-.15,1.0,.05,.10,.10,.25),(15,2.6,24,-3,-.1,2.1,-.06,.2,.16,.6),(17,2.9,-2,27,-3.2,.3,.5,.5,.5,.1),(19,3.4,-27,2,-8,1.7,1.05,.3,.45,.3),(18,3.0,20,-12,-11,.4,1.2,.4,.5,.5),(16,2.8,3,2,-9,2.5,.8,.9,.7,.0)): leaf(lf,R,L,W,up(x,y,z,a,b,c),bend=be,fold=R.uniform(.1,.4),twist=R.uniform(-.5,.5) if z<-1 else .12,tone=to)
    v,f=tube(np.stack([np.linspace(14,24,10),np.linspace(20,14,10)+1.5*np.sin(np.linspace(0,3,10)),np.linspace(-.9,-2.6,10)],-1),np.linspace(.75,.5,10)); lf.add(v,f,across=.05,along=.3,tone=.3)
    mp,mlf=petal_mat(),leaf_mat(); fl.make('盖碗_茉莉花',mp,sw); lf.make('盖碗_浮叶',mlf,sw)
    dn=Bag()
    def seat(h):
        def f(C):
            r=np.hypot(C[...,0],C[...,1]); k=np.minimum(1,29/np.maximum(r,1e-6)); C=C.copy(); C[...,:2]*=k[...,None]; C[...,2]=np.maximum(C[...,2],inner_z(np.hypot(C[...,0],C[...,1]))-TEA+.45+h*.25); return C
        return f
    for i in range(26): r=22*R.random()**.6; a=R.random()*6.28; h=i*.24; leaf(dn,R,R.uniform(12,24),R.uniform(2.2,4.2),up(r*math.cos(a),r*math.sin(a),float(inner_z(r))-TEA+1.1+h,R.random()*6.28,R.uniform(-.25,.25),R.uniform(-.5,.5)),bend=R.uniform(-.5,.7),fold=R.uniform(-.1,.5),twist=R.uniform(-.7,.7),tone=R.random()**2,clamp=seat(h))
    dn.make('盖碗_沉叶',mlf,te)

    tm=liquid('盖碗_茶汤水',1.333,(3.2,13.5,56.)); pts=np.vstack([fl.co(),lf.co()]); tea_mesh(pts,tm,sw)
    dv=sw.driver_add('location',2).driver; dv.type='SCRIPTED'; dv.expression='0*l'; v=dv.variables.new(); v.name='l'; v.targets[0].id=te; v.targets[0].data_path='["level"]'
    for o in sw.children:
        if '茶汤' in o.name: continue
        for path,i,ex in(('location',2,'l*.001+r*.00007*sin(6.28318*h*frame/30+1)'),('rotation_euler',0,'r*.006*sin(6.28318*h*.83*frame/30)'),('rotation_euler',1,'r*.005*sin(6.28318*h*1.37*frame/30+2)')):
            d=o.driver_add(path,i).driver; d.type='SCRIPTED'
            for nm,k in(('l','level'),('r','ripple'),('h','hz')):
                if nm!='l' or i==2: v=d.variables.new(); v.name=nm; v.targets[0].id=te; v.targets[0].data_path=f'["{k}"]'
            d.expression=ex
    w=liquid('盖碗_水珠')
    if condensation>0:
        a=A['lid']; S=a['lip']-1.8; got=[]; X=np.zeros((0,4))
        for n,r0,r1 in((26,1.0,1.75),(110,.5,1.0),(520,.2,.5),(1150,.10,.2)):
            n=int(n*condensation); s=S*np.sqrt(R.random(n*4))*.985; th=R.random(n*4)*2*pi; r=r0*(r1/r0)**(R.random(n*4)**1.6); p,nn=on_surface('lid',s,th); nn=-nn if nn[0][2]>0 else nn; c=0
            for i in range(n*4):
                if c>=n: break
                if len(X) and (((X[:,:3]-p[i])**2).sum(1)<(X[:,3]+r[i]*1.12)**2).any(): continue
                if r0>.4 and s[i]<S*.25 and R.random()<.4: continue
                got.append((p[i],nn[i],r[i],R.uniform(.38,.52))); c+=1
                if r[i]>.16: X=np.vstack([X,[*p[i],r[i]]])
        drops('盖碗_盖内水珠',got,w,li)
    if bubbles:
        bm=G('盖碗_茶泡_glass'); bm.N.remove(bm.b); tr=bm.n('BsdfTransparent'); gl=bm.n('BsdfGlossy'); gl.inputs['Roughness'].default_value=.02; lw=bm.n('LayerWeight'); lw.inputs[0].default_value=.18; mx=bm.n('MixShader'); bm.L.new(bm.m_('MULTIPLY',lw.outputs['Facing'],.75),mx.inputs[0]); bm.L.new(tr.outputs[0],mx.inputs[1]); bm.L.new(gl.outputs[0],mx.inputs[2]); bm.L.new(mx.outputs[0],bm.out.inputs[0])
        sp=[]; Rw=float(inner_r(TEA)); th0=2.1
        for i in range(15): r=R.uniform(.35,1.05); th0+=(R.uniform(.045,.07) if i%5 else R.uniform(.5,1.6)); q=Rw-1.0-r*.55; sp.append(((q*math.cos(th0),q*math.sin(th0),.62-.25*r),(0,0,1.),r,.85))
        for x,y,r in((-3.6,9.2,.7),(-3.0,10.4,.45),(15,-12.6,.6),(1.,24.,.4)): sp.append(((x,y,.03),(0,0,1.),r,.9))
        o=drops('盖碗_小泡',sp,bm.m,sw); d=o.driver_add('location',2).driver; d.type='SCRIPTED'; v=d.variables.new(); v.name='l'; v.targets[0].id=te; v.targets[0].data_path='["level"]'; d.expression='l*.001'
    if spill:
        n=60; a=np.linspace(-.9,1.15,n); k=np.sqrt(np.clip(1-np.abs(np.linspace(-1,1,n))**4,0,1)); q=np.linspace(0,1,9); r0,r1=21.3,24.75; mid=23.05; pr=np.array([-.35,.05,.42,.50,.50,.52,.62,.85,1.05]); C=[]
        for t in(1,0): C.append(np.stack([np.stack([(mid+((r0+(r1-r0)*q)-mid)*(.25+.75*kk))*math.cos(aa),(mid+((r0+(r1-r0)*q)-mid)*(.25+.75*kk))*math.sin(aa),(4.1+(pr*kk if t else 0*q-.15))],-1) for aa,kk in zip(a,k)]))
        nv=9; v=np.concatenate([C[0].reshape(-1,3),C[1].reshape(-1,3)]); i,j=np.meshgrid(np.arange(n-1),np.arange(nv-1),indexing='ij'); f=np.stack([i*nv+j,(i+1)*nv+j,(i+1)*nv+j+1,i*nv+j+1],-1).reshape(-1,4); N_=n*nv; e=np.concatenate([np.arange(nv),np.arange(1,n)*nv+nv-1,(n-1)*nv+np.arange(nv-2,-1,-1),np.arange(n-2,0,-1)*nv]); e2=np.roll(e,-1); mesh('盖碗_托里的茶',v,np.vstack([f[:,::-1],f+N_,np.stack([e,e2,e2+N_,e+N_],-1)]),liquid('盖碗_洒茶水',1.333,(12.,60.,260.)),sa)
        s1=A['saucer']; s=np.array([s1['well']-6,s1['well']-9.5,s1['lip']+7,s1['well']-4.6,s1['lip']+12]); th=np.array([.5,.62,2.6,1.35,-2.]); p,nn=on_surface('saucer',s,th); nn*=np.sign(nn[:,2:]); drops('盖碗_托上水珠',[(p[i],nn[i],r,.34) for i,r in enumerate((2.0,.9,.6,1.2,.45))],w,sa)
    LAST=g; g['pose']=str(pose_lid(pose,g)); return g
if __name__=='__main__': json.dump(_arcs(),open(TEX+'gaiwan_arc.json','w')); print(_arcs())
