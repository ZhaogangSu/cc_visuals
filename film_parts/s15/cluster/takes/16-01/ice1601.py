
"""render script"""
import bpy, math
import numpy as np
from mathutils import Vector

def _hash(i,j,k,s):
    n=(i.astype(np.int64)*374761393+j.astype(np.int64)*668265263+k.astype(np.int64)*2147483647+s*1274126177)&0xffffffff
    n=((n^(n>>13))*1274126177)&0xffffffff; n=(n^(n>>16))&0xffffffff; return n/4294967295.0*2-1
def noise(x,y,z=0.0,seed=0):
    """render script"""
    x,y,z=np.broadcast_arrays(np.asarray(x,float),np.asarray(y,float),np.asarray(z,float)); i,j,k=np.floor(x),np.floor(y),np.floor(z); u,v,w=x-i,y-j,z-k; u,v,w=[t*t*(3-2*t) for t in(u,v,w)]; o=0
    for a in(0,1):
        for b in(0,1):
            for c in(0,1): o=o+_hash(i+a,j+b,k+c,seed)*(u if a else 1-u)*(v if b else 1-v)*(w if c else 1-w)
    return o
def fbm(x,y,seed=0,n=3): return sum(noise(x*2**q,y*2**q,q*3.7,seed+q)*.5**q for q in range(n))/1.6
def _ss(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)

def _mat(name,make):
    m=bpy.data.materials.get(name)
    if m: return m
    m=bpy.data.materials.new(name)
    if not m.node_tree: m.use_nodes=True
    nt=m.node_tree; nt.nodes.clear(); N=lambda t,**k: _set(nt.nodes.new('ShaderNode'+t),k); L=nt.links.new; out=N('OutputMaterial'); L(make(N,L),out.inputs[0]); nt.nodes.new('NodeFrame').name='LOOK'; return m
def _set(n,k):
    for a,b in k.items(): setattr(n,a,b)
    return n
def _put(L,s,v): L(v,s) if hasattr(v,'node') else setattr(s,'default_value',v)
def _kit(N,L):
    class K: pass
    k=K(); k.P=N('TexCoord').outputs['Object']
    def noise_(scale,d=4,r=.6):
        n=N('TexNoise'); L(k.P,n.inputs['Vector']); n.inputs['Scale'].default_value=scale; n.inputs['Detail'].default_value=d; n.inputs['Roughness'].default_value=r; return n.outputs[0]
    def rng(v,a,b,c=0.,d=1.):
        n=N('MapRange',interpolation_type='SMOOTHSTEP')
        for i,q in enumerate((v,a,b,c,d)): _put(L,n.inputs[i],q)
        return n.outputs[0]
    def ma(op,a,b): n=N('Math',operation=op); _put(L,n.inputs[0],a); _put(L,n.inputs[1],b); return n.outputs[0]
    def mixc(f,a,b): n=N('Mix',data_type='RGBA'); _put(L,n.inputs[0],f); _put(L,n.inputs[6],a); _put(L,n.inputs[7],b); return n.outputs[2]
    def pr(**kw):
        n=N('BsdfPrincipled')
        for a,b in kw.items(): _put(L,n.inputs[a.replace('_',' ')],b)
        return n.outputs[0]
    def bump(h,s,d,nrm=None):
        n=N('Bump'); n.inputs['Strength'].default_value=s; n.inputs['Distance'].default_value=d; L(h,n.inputs['Height'])
        if nrm: L(nrm,n.inputs['Normal'])
        return n.outputs[0]
    def mix(f,a,b): n=N('MixShader'); _put(L,n.inputs[0],f); L(a,n.inputs[1]); L(b,n.inputs[2]); return n.outputs[0]
    def attr(name): n=N('Attribute'); n.attribute_name=name; return n.outputs['Fac']
    def dots(scale,r0,r1):
        v=N('TexVoronoi'); L(k.P,v.inputs['Vector']); v.inputs['Scale'].default_value=scale; return rng(v.outputs['Distance'],r0,r1,1.,0.)
    def milk(col,rough,nrm,through=.45,coat=.05):
        d=N('BsdfDiffuse'); t=N('BsdfTranslucent'); g=N('BsdfGlossy'); f=N('Fresnel'); f.inputs['IOR'].default_value=1.31
        for n in(d,t): _put(L,n.inputs['Color'],col)
        for n in(d,g,f): L(nrm,n.inputs['Normal'])
        _put(L,g.inputs['Roughness'],rough); a=N('MixShader'); a.inputs[0].default_value=through; L(d.outputs[0],a.inputs[1]); L(t.outputs[0],a.inputs[2]); return mix(f.outputs[0],a.outputs[0],g.outputs[0])
    k.milk=milk; k.noise,k.rng,k.ma,k.mixc,k.pr,k.bump,k.mix,k.attr,k.dots=noise_,rng,ma,mixc,pr,bump,mix,attr,dots; return k
RED=(.62,.13,.10,1)
def m_shell():
    def f(N,L):
        k=_kit(N,L); red=k.attr('red'); ripple=k.bump(k.noise(230,3),.30,.0012); cloud=k.rng(k.noise(95,5,.7),.47,.66); bub=k.dots(620,.10,.22); w=k.ma('MAXIMUM',k.rng(cloud,0.,1.,.30,.80),k.ma('MULTIPLY',bub,.55))
        clear=k.pr(Base_Color=k.mixc(red,(.93,.975,1,1),(.95,.62,.58,1)),Roughness=k.rng(k.noise(60,4),.38,.70,.015,.16),IOR=1.31,Transmission_Weight=1.,Normal=ripple)
        white=k.milk(k.mixc(red,(.80,.885,.94,1),(.78,.42,.38,1)),.10,ripple); return k.mix(w,clear,white)
    return _mat('ICE_清冰壳',f)
def m_core():
    def f(N,L):
        k=_kit(N,L); red=k.attr('red'); h=k.attr('h'); c=k.mixc(k.rng(h,.0,.9),(.34,.56,.70,1),(.80,.89,.94,1)); c=k.mixc(k.ma('MULTIPLY',k.rng(k.noise(26,4),.35,.65),.35),c,(.50,.68,.78,1)); c=k.mixc(red,c,RED)
        return k.milk(c,k.rng(k.noise(120,4),.35,.65,.10,.4),k.bump(k.noise(420,5,.7),.7,.0014),.35)
    return _mat('ICE_冰泥',f)
def m_flake():
    def f(N,L):
        k=_kit(N,L); a=k.pr(Base_Color=(.95,.985,1,1),Roughness=.05,IOR=1.31,Transmission_Weight=1.,Normal=k.bump(k.noise(500,3),.25,.0006)); b=k.milk((.84,.91,.95,1),.15,k.bump(k.noise(500,3),.25,.0006)); return k.mix(k.rng(k.noise(150,3),.45,.62,.05,.7),a,b)
    return _mat('ICE_薄片',f)
def m_slab():
    def f(N,L):
        k=_kit(N,L); red=k.attr('red'); h=k.attr('h'); core=k.ma('MULTIPLY',k.rng(h,.30,.95),k.rng(k.noise(34,6,.72),.36,.62)); frost=k.rng(k.noise(150,7,.75),.56,.72,0.,.35)
        nr=k.bump(k.noise(24,4),.35,.004,k.bump(k.noise(260,4),.18,.0008)); clear=k.pr(Base_Color=k.mixc(red,(.90,.965,1,1),(.95,.62,.58,1)),Roughness=k.rng(k.noise(30,4),.35,.7,.01,.12),IOR=1.31,Transmission_Weight=1.,Normal=nr)
        white=k.milk((.82,.90,.94,1),.25,nr); return k.mix(frost,clear,white)
    return _mat('ICE_冰坨',f)
def _tr(N,L): t=N('BsdfTranslucent'); t.inputs[0].default_value=(.80,.90,.97,1); return t.outputs[0]
def m_fog():
    def f(N,L):
        k=_kit(N,L); w=k.ma('MULTIPLY',k.rng(k.noise(70,7,.75),.44,.68),k.attr('h')); t=N('BsdfTransparent'); a=N('BsdfDiffuse'); a.inputs[0].default_value=(.86,.93,.97,1); a=k.mix(.5,a.outputs[0],_tr(N,L)); return k.mix(w,t.outputs[0],a)
    return _mat('ICE_白芯',f)
def m_water():
    def f(N,L):
        k=_kit(N,L); red=k.attr('red'); g=k.pr(Base_Color=k.mixc(red,(.98,1,1,1),(.93,.55,.50,1)),Roughness=.01,IOR=1.33,Transmission_Weight=1.,Normal=k.bump(k.noise(45,2),.06,.002)); return g
    return _mat('ICE_化开的水',f)
def m_air():
    def f(N,L): k=_kit(N,L); return k.pr(Base_Color=(1,1,1,1),Roughness=.0,IOR=1/1.31,Transmission_Weight=1.)
    return _mat('ICE_气泡',f)

def _mesh(name,V,F,mat,parent,smooth=True,**attrs):
    me=bpy.data.meshes.new(name); F=np.asarray(F,np.int32); n=F.shape[1]; me.vertices.add(len(V)); me.vertices.foreach_set('co',np.asarray(V,np.float32).ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index',F.ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start',np.arange(len(F),dtype=np.int32)*n)
    me.update(calc_edges=True)
    for k,a in attrs.items(): at=me.attributes.new(k,'FLOAT','POINT'); at.data.foreach_set('value',np.asarray(a,np.float32))
    me.materials.append(mat); me.shade_smooth() if smooth else me.shade_flat(); o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o); o.parent=parent; return o
_T={}
def _hulls(kind,seed):
    """render script"""
    if (kind,seed) in _T: return _T[kind,seed]
    import bmesh; r=np.random.RandomState(900+seed); out=[]
    for _ in range(28 if kind=='chunk' else 14):
        n=r.randint(9,15) if kind=='chunk' else r.randint(6,10); p=r.normal(size=(n,3)); p/=np.linalg.norm(p,axis=1)[:,None]; p*=r.uniform(.72,1.,(n,1)); p*=(r.uniform(.65,1.,3) if kind=='chunk' else np.array((1.,r.uniform(.5,.95),.16)))
        bm=bmesh.new(); [bm.verts.new(q) for q in p]; g=bmesh.ops.convex_hull(bm,input=bm.verts[:]); bmesh.ops.delete(bm,geom=list({v for v in bm.verts if not v.link_faces}),context='VERTS'); bmesh.ops.triangulate(bm,faces=bm.faces[:]); bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]); bm.verts.index_update()
        out.append((np.array([v.co[:] for v in bm.verts]),np.array([[v.index for v in f.verts] for f in bm.faces]))); bm.free()
    _T[kind,seed]=out; return out
def _rot(r,n,flat=None):
    q=r.normal(size=(n,4))
    if flat is not None: q[:,1:3]*=flat
    q/=np.linalg.norm(q,axis=1)[:,None]; w,x,y,z=q.T
    return np.stack([np.stack([1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],1),np.stack([2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],1),np.stack([2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)],1)],1)
def _place(P,s,r,kind,seed,flat=None):
    """render script"""
    H=_hulls(kind,seed); M=_rot(r,len(P),flat); pick=r.randint(0,len(H),len(P)); V=[];F=[];b=0
    for t,(hv,hf) in enumerate(H):
        i=np.where(pick==t)[0]
        if not len(i): continue
        v=np.einsum('nij,vj->nvi',M[i],hv)*s[i,None,None]+P[i,None,:]; V.append(v.reshape(-1,3)); F.append((hf[None]+np.arange(len(i))[:,None,None]*len(hv)).reshape(-1,3)+b); b+=len(i)*len(hv)
    return np.concatenate(V),np.concatenate(F)
def _fuse(V,F,voxel,smooth):
    """render script"""
    me=bpy.data.meshes.new('_ice'); me.from_pydata(V.tolist(),[],F.tolist()); o=bpy.data.objects.new('_ice',me); bpy.context.scene.collection.objects.link(o); m=o.modifiers.new('r','REMESH'); m.mode='VOXEL'; m.voxel_size=voxel; m.adaptivity=0
    if smooth: q=o.modifiers.new('s','SMOOTH'); q.factor=.5; q.iterations=smooth
    dg=bpy.context.evaluated_depsgraph_get(); dg.update(); e=o.evaluated_get(dg); x=e.to_mesh(); nv=len(x.vertices); W=np.empty(nv*3,np.float32); x.vertices.foreach_get('co',W); lt=np.empty(len(x.polygons),np.int32); x.polygons.foreach_get('loop_total',lt); vi=np.empty(len(x.loops),np.int32); x.loops.foreach_get('vertex_index',vi)
    ok=bool(len(lt)) and bool((lt==4).all()); Q=vi.reshape(-1,4) if ok else np.array([(a[0],a[1],a[2],a[-1]) for a in [tuple(p.vertices) for p in x.polygons]]); e.to_mesh_clear(); bpy.data.objects.remove(o); bpy.data.meshes.remove(me); return W.reshape(-1,3),Q
def _red(V,h,red,seed):
    if red<=0: return np.zeros(len(V))
    p=_ss(-.05,.55,fbm(V[:,0]*9,V[:,1]*9,seed+50)); return np.clip(red*(_ss(.75,.0,h)**1.4)*(.25+.75*p),0,1)
def _build(name,H,box,loc,rot,seed,size,melt,red,tris,water,flakes):
    """render script"""
    r=np.random.RandomState(seed); root=bpy.data.objects.new(name,None); root.empty_display_size=.05; bpy.context.scene.collection.objects.link(root); root.location=loc; root.rotation_euler=(0,0,rot) if np.isscalar(rot) else rot
    x0,x1,y0,y1=box; g=max(.0022,math.sqrt((x1-x0)*(y1-y0)/(tris*.12))); X,Y=np.meshgrid(np.arange(x0,x1+g,g),np.arange(y0,y1+g,g)); Z=H(X,Y); area=float((Z>.001).sum())*g*g; hm=max(float(Z.max()),1e-4)
    a,b=size; mean=(a*b)**.5

    drop=min(mean*.42,.007)*(1-.45*melt); C=np.where(Z>drop,Z-drop,0)*(1+.10*fbm(X/mean*.6,Y/mean*.6,seed+3))+np.where(Z>drop,.0008,-.0006); idx=np.arange(X.size).reshape(X.shape); c=(np.maximum.reduce([Z[:-1,:-1],Z[1:,:-1],Z[:-1,1:],Z[1:,1:]])>drop*.6)
    F=np.stack([idx[:-1,:-1][c],idx[:-1,1:][c],idx[1:,1:][c],idx[1:,:-1][c]],1); u,inv=np.unique(F,return_inverse=True); V=np.stack([X.ravel()[u],Y.ravel()[u],C.ravel()[u]],1); h=np.clip(V[:,2]/hm,0,1);
    if len(u): _mesh(name+'_冰泥',V,inv.reshape(-1,4),m_core(),root,h=h,red=_red(V,h,red,seed))

    n=int(min(area/(mean*mean)*2.1,tris*.05)); px,py=r.uniform(x0,x1,n*4),r.uniform(y0,y1,n*4); pz=H(px,py); k=(pz>.0012)|((pz>-.004*(1+r.rand(len(pz))*2))&(r.rand(len(pz))<.16)); px,py,pz=px[k][:n],py[k][:n],pz[k][:n]; s=.5*(a+(b-a)*r.beta(1.1,3.0,len(px))); s=np.minimum(s,np.maximum(pz*1.1,.55*a+.18*b)); z=np.maximum(pz-s*r.uniform(.15,1.25,len(px)),s*.42)
    V,F=_place(np.stack([px,py,z],1),s,r,'chunk',seed%5); vox=max(a*.17,.0009,math.sqrt(area*2.6/(tris*.33))); vox=min(vox,mean*.30); W,Q=_fuse(V,F,vox,int(round(1+4*melt)))
    W[:,2]=np.maximum(W[:,2],.0002); W=W+np.stack([noise(W[:,0]*400,W[:,1]*400,W[:,2]*400,seed+9+i) for i in range(3)],1)*vox*.16; h=np.clip(W[:,2]/hm,0,1); _mesh(name+'_冰粒',W,Q,m_shell(),root,h=h,red=_red(W,h,red*.7,seed))

    nf=int(min(area/(mean*mean)*flakes,tris*.012));
    if nf:
        px,py=r.uniform(x0,x1,nf*4),r.uniform(y0,y1,nf*4); pz=H(px,py); k=(pz>.001)|((pz>-.012)&(r.rand(len(pz))<.10)); px,py,pz=px[k][:nf],py[k][:nf],pz[k][:nf]; s=.5*mean*r.uniform(.22,.85,len(px)); V,F=_place(np.stack([px,py,np.maximum(pz,0)+s*.10+.0003],1),s,r,'flake',seed%5,flat=.28); V[:,2]=np.maximum(V[:,2],.0002); _mesh(name+'_薄片',V,F,m_flake(),root,smooth=False)
    if water:
        e=.010+.008*fbm(X*14,Y*14,seed+21); T=_ss(-1,0,(Z+np.where(Z>0,1,0)-np.where(Z>0,0,e)*0)/.02); f=np.where(Z>0,.0011,.0011*np.sqrt(np.clip(1+Z/np.maximum(e,.002),0,1))); c=(np.minimum.reduce([f[:-1,:-1],f[1:,:-1],f[:-1,1:],f[1:,1:]])>0)&(np.minimum.reduce([Z[:-1,:-1],Z[1:,:-1],Z[:-1,1:],Z[1:,1:]])<.004)
        F=np.stack([idx[:-1,:-1][c],idx[:-1,1:][c],idx[1:,1:][c],idx[1:,:-1][c]],1)
        if len(F): u,inv=np.unique(F,return_inverse=True); V=np.stack([X.ravel()[u],Y.ravel()[u],f.ravel()[u]],1); o=_mesh(name+'_水膜',V,inv.reshape(-1,4),m_water(),root,red=_red(V,np.zeros(len(V)),red,seed)); o.visible_shadow=False
    return root

def _press(H,press):
    """render script"""
    if not press: return H
    def K(x,y):
        z=H(x,y)
        for cx,cy,rx,ry,a,dp in press:
            c,q=math.cos(a),math.sin(a); u=((x-cx)*c+(y-cy)*q)/rx; v=(-(x-cx)*q+(y-cy)*c)/ry; d=np.hypot(u,v); on=z>.001; z=np.where(on,np.maximum(z-dp*(1-_ss(.70,1.08,d))+min(dp*.22,.006)*np.exp(-((d-1.18)/.16)**2),.0011),z)
        return z
    return K
def bvh(root):
    """render script"""
    from mathutils.bvhtree import BVHTree
    bpy.context.view_layer.update(); V=[];F=[];b=0
    for o in root.children_recursive:
        if o.type!='MESH' or '水膜' in o.name or '薄片' in o.name or '气泡' in o.name or '_芯' in o.name: continue
        M=o.matrix_world; V+=[M@v.co for v in o.data.vertices]; F+=[tuple(b+i for i in p.vertices) for p in o.data.polygons]; b=len(V)
    return BVHTree.FromPolygons(V,F)
_TOP={}
def top(root,x,y):
    """render script"""
    if root.name not in _TOP: _TOP[root.name]=bvh(root)
    h=_TOP[root.name].ray_cast(Vector((x,y,root.matrix_world.translation.z+5)),Vector((0,0,-1))); return h[0].z if h[0] else None
def region(size_xy,depth=.04,loc=(0,0,0),rot=0,seed=1,size=(.006,.022),melt=.5,red=0.,tris=300000,water=True,edge=.10,flakes=1.4,shape=None,press=(),round=False):
    """render script"""
    A,B=size_xy[0]/2,size_xy[1]/2; pad=.03 if edge else 0
    def H(x,y):
        q=1+.55*fbm(x*3.1,y*3.1,seed)+.30*fbm(x*11,y*11,seed+7); z=depth*q
        if edge:
            w=edge*(.35+.25*fbm(x*8,y*8,seed+13)); d=(((1-np.hypot(x/A,y/B))*min(A,B)) if round else np.minimum(A-np.abs(x),B-np.abs(y)))-w*.4-.018*fbm(x*17,y*17,seed+17); z=np.where(d>0,z*_ss(0,edge,d)**.6,d)
        elif round: z=np.where(np.hypot(x/A,y/B)<1,z,-.02)
        return np.where(z>0,z*shape(x,y),z) if shape else z
    return _build('ICE_一片',_press(H,press),(-A-pad,A+pad,-B-pad,B+pad),loc,rot,seed,size,melt,red,tris,water and bool(edge),flakes)
def heap(radius=(.10,.12),height=.06,loc=(0,0,0),rot=0,seed=1,size=(.005,.018),melt=.5,red=0.,tris=120000,water=True,flakes=1.6,press=()):
    """render script"""
    A,B=radius; height=min(height,.62*min(A,B))
    def H(x,y):
        t=np.arctan2(y/B,x/A); q=np.hypot(x/A,y/B)/(1+.12*noise(np.cos(t)*1.7+9,np.sin(t)*1.7,seed*.37,seed)+.07*noise(np.cos(t)*4,np.sin(t)*4,1.3,seed+2)); return np.where(q<1,height*np.clip(1-q,0,1)**.78*(1+.35*fbm(x*24,y*24,seed+5))*1.05,(1-q)*min(A,B))
    p=.045; return _build('ICE_一堆',_press(H,press),(-A*1.15-p,A*1.15+p,-B*1.15-p,B*1.15+p),loc,rot,seed,size,melt,red,tris,water,flakes)
def scatter(points,size=(.002,.006),seed=1,parent=None):
    """render script"""
    r=np.random.RandomState(seed); P=np.array(points,float); s=.5*(size[0]+(size[1]-size[0])*r.beta(1.1,2.6,len(P))); P[:,2]+=s*.42; k=r.rand(len(P))<.6; root=bpy.data.objects.new('ICE_冰碴',None); bpy.context.scene.collection.objects.link(root); root.parent=parent
    for kind,sel in(('chunk',k),('flake',~k)):
        if sel.any(): V,F=_place(P[sel],s[sel],r,kind,seed%5,flat=.35 if kind=='flake' else None); _mesh('ICE_冰碴_'+kind,V,F,m_flake(),root,smooth=False)
    return root
def slab(dim=(.30,.14,.12),loc=(0,0,0),rot=0,seed=1,melt=.4,red=0.,bubbles=260,tris=60000,water=True):
    """render script"""
    r=np.random.RandomState(seed); root=bpy.data.objects.new('ICE_冰坨',None); bpy.context.scene.collection.objects.link(root); root.location=loc; root.rotation_euler=(0,0,rot) if np.isscalar(rot) else rot; d=np.array(dim)/2; n=max(12,int(math.sqrt(tris/12))); V=[];F=[];b=0; e=(.006+.022*melt)*min(1,min(dim)/.12)
    t=np.linspace(-1,1,n+1); U,W=np.meshgrid(t,t); id_=np.arange((n+1)**2).reshape(n+1,n+1); q=np.stack([id_[:-1,:-1],id_[:-1,1:],id_[1:,1:],id_[1:,:-1]],-1).reshape(-1,4)
    for ax in range(3):
        for sg in(-1,1): p=np.zeros((U.size,3)); p[:,ax]=sg; p[:,(ax+1)%3]=U.ravel()*sg; p[:,(ax+2)%3]=W.ravel(); V.append(p*d); F.append(q+b); b+=U.size
    V=np.concatenate(V); F=np.concatenate(F); inner=np.clip(V,-(d-e),d-e); v=V-inner; l=np.linalg.norm(v,axis=1)[:,None]; nn=v/np.maximum(l,1e-9); V=inner+nn*np.where(l>1e-9,e,0)
    k=np.maximum(np.abs(V)/d,0); face=np.sort(k,axis=1)[:,1]; dent=(1-face**2)*(.004+.010*melt)*min(1,min(dim)/.12); lo=noise(V[:,0]*16,V[:,1]*16,V[:,2]*16,seed)*.0040+noise(V[:,0]*55,V[:,1]*55,V[:,2]*55,seed+1)*.0010; up=V[:,2]>-d[2]+e; V=V+nn*((lo-dent)*np.where(up,1,.1))[:,None]*(1+melt); V[:,2]+=d[2]-0; V[:,2]=np.maximum(V[:,2]-V[:,2].min()*0,.0003)
    key=np.round(V/2e-5).astype(np.int64); _,first,inv=np.unique(key,axis=0,return_index=True,return_inverse=True); V=V[first]; F=inv.reshape(-1)[F]; h=np.clip(V[:,2]/dim[2],0,1); _mesh('ICE_冰坨_面',V,F,m_slab(),root,h=1-h,red=_red(V,h,red,seed))

    m=26
    for i in range(7):
        a=np.linspace(-1,1,m); A,B=np.meshgrid(a,a); rr=np.sqrt(A*A+B*B); hh=np.clip(1-rr,0,1)**.7*r.uniform(.6,1.); X=A*d[0]*.80; Z=d[2]+B*d[2]*.62; Y=(i-3)/3*d[1]*.45*(1-.3*rr)+noise(A*2.2+i,B*2.2,i*1.7,seed+30)*d[1]*.20; id2=np.arange(m*m).reshape(m,m); q=np.stack([id2[:-1,:-1],id2[:-1,1:],id2[1:,1:],id2[1:,:-1]],-1).reshape(-1,4); _mesh('ICE_冰坨_芯',np.stack([X,Y,Z],-1).reshape(-1,3),q,m_fog(),root,h=hh.ravel()*.75)
    if bubbles:
        ang=r.uniform(0,6.28,bubbles); P=np.stack([np.cos(ang)*r.uniform(.25,.85,bubbles)*d[0],np.sin(ang)*r.uniform(.2,.8,bubbles)*d[1],d[2]*(1+r.uniform(-.75,.75,bubbles))],1); s=r.gamma(2.,.00038,bubbles)+.0002; V,F=_place(P,s,r,'chunk',0); _mesh('ICE_冰坨_气泡',V,F,m_air(),root)
    if water:
        A,B=np.meshgrid(np.linspace(-1.25,1.25,90),np.linspace(-1.5,1.5,70)); X=A*d[0]; Y=B*d[1]; q=np.minimum(d[0]-np.abs(X),d[1]-np.abs(Y))+.014+.012*fbm(X*20,Y*20,seed+40); f=.0012*np.sqrt(np.clip(q/.01,0,1)); id2=np.arange(X.size).reshape(X.shape); c=np.minimum.reduce([f[:-1,:-1],f[1:,:-1],f[:-1,1:],f[1:,1:]])>0; F=np.stack([id2[:-1,:-1][c],id2[:-1,1:][c],id2[1:,1:][c],id2[1:,:-1][c]],1); u,inv=np.unique(F,return_inverse=True); V=np.stack([X.ravel()[u],Y.ravel()[u],f.ravel()[u]],1); o=_mesh('ICE_水膜',V,inv.reshape(-1,4),m_water(),root,red=_red(V,np.zeros(len(V)),red,seed)); o.visible_shadow=False
    return root
def hide(root,frame,back=None):
    """render script"""
    for o in root.children_recursive:
        o.hide_render=False; o.keyframe_insert('hide_render',frame=max(1,frame-1)); o.hide_render=True; o.keyframe_insert('hide_render',frame=frame)
        if back: o.hide_render=False; o.keyframe_insert('hide_render',frame=back)
def tris(root): return sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in root.children_recursive if o.type=='MESH')
