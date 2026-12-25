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
def m_core():
    def f(N,L):
        k=_kit(N,L); red=k.attr('red'); h=k.attr('h'); c=k.mixc(k.rng(h,.0,.9),(.62,.77,.85,1),(.86,.92,.95,1)); c=k.mixc(k.ma('MULTIPLY',k.rng(k.noise(26,4),.35,.65),.35),c,(.66,.79,.86,1)); c=k.mixc(red,c,RED)
        return k.milk(c,k.rng(k.noise(120,4),.35,.65,.10,.4),k.bump(k.noise(420,5,.7),.7,.0014),.35)
    return _mat('ICE_冰泥',f)
def m_chip():
    def f(N,L):
        k=_kit(N,L); red=N('Attribute',attribute_type='INSTANCER',attribute_name='red').outputs['Fac']; rnd=N('Attribute',attribute_type='INSTANCER',attribute_name='rnd').outputs['Fac']
        vt=N('VectorTransform',vector_type='VECTOR',convert_from='WORLD',convert_to='OBJECT'); L(N('NewGeometry').outputs['Incoming'],vt.inputs[0]); nz=N('VectorMath',operation='NORMALIZE'); L(vt.outputs[0],nz.inputs[0])
        cr=N('VectorMath',operation='CROSS_PRODUCT'); L(k.P,cr.inputs[0]); L(nz.outputs[0],cr.inputs[1]); ln=N('VectorMath',operation='LENGTH'); L(cr.outputs[0],ln.inputs[0]); d=k.ma('ADD',ln.outputs['Value'],k.ma('MULTIPLY',k.ma('SUBTRACT',k.noise(2.6,5,.7),.5),.9))
        core=k.rng(d,.42,.92,1.,0.); amt=k.rng(rnd,.0,.55,.22,1.); frost=k.rng(k.noise(5.,6,.75),.60,.74,0.,.55); w=k.ma('MAXIMUM',k.ma('MULTIPLY',core,amt),frost); nr=k.bump(k.noise(3.2,4),.30,.12)
        clear=k.pr(Base_Color=k.mixc(red,(.93,.965,.985,1),(.95,.70,.66,1)),Roughness=k.rng(k.noise(2.,3),.4,.7,.02,.14),IOR=1.31,Transmission_Weight=1.,Normal=nr); body=k.mix(w,clear,k.milk(k.mixc(red,(.93,.955,.97,1),(.90,.62,.58,1)),.03,nr,.55))

        lp=N('LightPath'); t=N('BsdfTransparent'); t.inputs[0].default_value=(.90,.955,.985,1); body=k.mix(k.ma('MULTIPLY',lp.outputs['Is Diffuse Ray'],.85),body,k.milk((.93,.955,.97,1),.2,nr,.55)); return k.mix(k.ma('MULTIPLY',lp.outputs['Is Shadow Ray'],k.rng(w,0.,1.,.90,.52)),body,t.outputs[0])
    return _mat('ICE_碎块',f)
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
def _red(V,h,red,seed):
    if red<=0: return np.zeros(len(V))
    p=_ss(-.05,.55,fbm(V[:,0]*9,V[:,1]*9,seed+50)); return np.clip(red*(_ss(.75,.0,h)**1.4)*(.25+.75*p),0,1)
def _sph(n):
    import bmesh; bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=n,radius=1); bm.verts.index_update(); v=np.array([q.co[:] for q in bm.verts]); f=np.array([[q.index for q in p.verts] for p in bm.faces]); bm.free(); return v/np.linalg.norm(v,axis=1)[:,None],f
NL,NF=24,12
def _shape(i,n):
    """render script"""
    r=np.random.RandomState(4000+i); v,f=_sph(n); flake=i>=NL; m=r.randint(7,12); q=r.normal(size=(m,3)); q/=np.linalg.norm(q,axis=1)[:,None]; d=r.uniform(.50,.95,m)
    if flake: q[:,2]*=.25; q/=np.linalg.norm(q,axis=1)[:,None]; d=r.uniform(.55,1.,m); t=r.uniform(.07,.15); q=np.concatenate([q,[[r.uniform(-.2,.2),0,1],[0,r.uniform(-.2,.2),-1]]]); q/=np.linalg.norm(q,axis=1)[:,None]; d=np.concatenate([d,[t,t]])
    hard=r.choice((38,26,16,9)) if not flake else 30; c=np.maximum(v@q.T,1e-3)/d; R=1/np.power(np.power(c/c.max(1)[:,None],hard).sum(1),1/hard)/c.max(1); p=v*np.minimum(R,1.25)[:,None]
    w=p*2.1+i*7.3; p=p*(1+.10*noise(w[:,0],w[:,1],w[:,2],i)+.03*noise(w[:,0]*3.3,w[:,1]*3.3,w[:,2]*3.3,i+1))[:,None]
    if flake: p[:,2]+=.22*(p[:,0]**2)*r.choice((-1,1))+.05*np.sin(p[:,1]*3)
    else: p*=r.uniform(.68,1.,3)
    return p/np.linalg.norm(p,axis=1).max(),f
def _parts(lod):
    """render script"""
    name=f'ICE_模板{lod}'; c=bpy.data.collections.get(name)
    if c: return c
    c=bpy.data.collections.new(name)
    for i in range(NL+NF):
        p,f=_shape(i,4 if lod==0 else 2); me=bpy.data.meshes.new(f'ICE_块{lod}_{i:02d}'); me.from_pydata(p.tolist(),[],f.tolist()); me.shade_smooth(); me.materials.append(m_chip()); c.objects.link(bpy.data.objects.new(f'ICE_块{lod}_{i:02d}',me))
    return c
def _nodes(lod):
    name=f'ICE_撒{lod}'; g=bpy.data.node_groups.get(name)
    if g: return g
    g=bpy.data.node_groups.new(name,'GeometryNodeTree'); g.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry'); N=g.nodes.new; L=g.links.new; a=N('NodeGroupInput'); b=N('NodeGroupOutput'); q=N('GeometryNodeInstanceOnPoints'); ci=N('GeometryNodeCollectionInfo'); ci.inputs['Collection'].default_value=_parts(lod); ci.inputs['Separate Children'].default_value=True; ci.inputs['Reset Children'].default_value=True
    def at(n,t): x=N('GeometryNodeInputNamedAttribute'); x.data_type=t; x.inputs['Name'].default_value=n; return next(o for o in x.outputs if o.enabled and o.name=='Attribute')
    mp=N('GeometryNodeMeshToPoints'); L(a.outputs[0],mp.inputs[0]); L(mp.outputs[0],q.inputs['Points']); L(ci.outputs[0],q.inputs['Instance']); q.inputs['Pick Instance'].default_value=True; L(at('kind','INT'),q.inputs['Instance Index']); L(at('rot','FLOAT_VECTOR'),q.inputs['Rotation']); L(at('sc','FLOAT'),q.inputs['Scale']); L(q.outputs[0],b.inputs[0]); return g
_PC={}
def _pieces(name,P,R,s,kind,red,rnd,parent,lod=0):
    """render script"""
    n=len(P)
    if not n: return
    me=bpy.data.meshes.new(name); me.vertices.add(n); me.vertices.foreach_set('co',np.asarray(P,np.float32).ravel()); e=np.stack([np.arctan2(R[:,2,1],R[:,2,2]),-np.arcsin(np.clip(R[:,2,0],-1,1)),np.arctan2(R[:,1,0],R[:,0,0])],1)
    for k,t,v,w in(('kind','INT',kind,'value'),('rot','FLOAT_VECTOR',e,'vector'),('sc','FLOAT',s,'value'),('red','FLOAT',red,'value'),('rnd','FLOAT',rnd,'value')): x=me.attributes.new(k,t,'POINT'); x.data.foreach_set(w,np.asarray(v,np.int32 if t=='INT' else np.float32).ravel())
    o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o); o.parent=parent; o.modifiers.new('撒','NODES').node_group=_nodes(lod); _PC[o.name]=(np.asarray(P),R,np.asarray(s),np.asarray(kind)); return o
def _pile(H,H0,box,size,melt,cap,r):
    """render script"""
    x0,x1,y0,y1=box; a,b=size; g=max(.0012,min(.0025,a*.35)); X,Y=np.meshgrid(np.arange(x0,x1+g,g),np.arange(y0,y1+g,g)); Z=H(X,Y); D=np.maximum(H0(X,Y)-Z,0)*(Z>0); T=np.where(Z>0,np.maximum(Z-1.5*b,0),0); ny,nx=Z.shape; area=float((Z>0).sum())*g*g; thick=float(Z[Z>0].mean()) if area else 0; out=[]
    mid=(a*b)**.5*1.05; plan=((mid,b,.62,.25),(a,mid,.55,.35),(max(a*.18,.0009),a*.75,.17,.35),(mid*.8,b*.95,.13,1.01))
    for ci,(lo,hi,cover,fl) in enumerate(plan):
        m=(lo+hi)/2*.85; n=int(min(area/(m*m)*cover*(1+(min(thick,1.6*b)/m if ci<2 else 0)),cap*(.18,.45,.27,.10)[ci])); px=r.uniform(x0,x1,n*5); py=r.uniform(y0,y1,n*5); ss=.5*(lo+(hi-lo)*r.beta(1.2,1.9,n*5)); u=r.rand(n*5); isf=r.rand(n*5)<fl; got=0
        for q in range(n*5):
            if got>=n: break
            i,j=min(int((px[q]-x0)/g),nx-1),min(int((py[q]-y0)/g),ny-1); z=Z[j,i]; s=ss[q]
            if z<=0:
                if u[q]>.30*math.exp(z/.011): continue
                z=s*2.2
            w=max(1,int(s*.62/g)); W=(slice(max(0,j-w),j+w+1),slice(max(0,i-w),i+w+1)); t=T[W]; h=.55*float(t.max())+.45*float(t.mean()); th=s*(.30 if isf[q] else .74); dm=float(D[W].max())
            if h+th*1.25>z-(dm-D[j,i])+(0 if dm>.003 else (b*.22,b*.22,a*.35,b*.45)[ci]): continue
            yy,xx=np.ogrid[W[0].start-j:W[0].start-j+t.shape[0],W[1].start-i:W[1].start-i+t.shape[1]]; dome=np.sqrt(np.clip(1-(xx*xx+yy*yy)/(w+.6)**2,0,1)); np.maximum(t,np.where(dome>0,h+th*(.55+1.1*dome),0),out=t); out.append((px[q],py[q],max(h+th*.80,th*.92),s,isf[q],ci)); got+=1
    return np.array(out).reshape(-1,6)
def _build(name,H,H0,box,loc,rot,seed,size,melt,red,tris,water,flakes):
    """render script"""
    r=np.random.RandomState(seed); root=bpy.data.objects.new(name,None); root.empty_display_size=.05; bpy.context.scene.collection.objects.link(root); root.location=loc; root.rotation_euler=(0,0,rot) if np.isscalar(rot) else rot
    x0,x1,y0,y1=box; a,b=size; O=_pile(H,H0,box,size,melt,tris/20,r)
    if len(O):
        P,s,fl,ci=O[:,:3],O[:,3],O[:,4]>.5,O[:,5]; n=len(O); hm=max(P[:,2].max(),.01); R=np.where(fl[:,None,None],_rot(r,n,flat=.30),_rot(r,n)); kind=np.where(fl,NL+r.randint(0,NF,n),r.randint(0,NL,n)); rd=_red(P,np.clip(P[:,2]/hm,0,1),red*.6,seed); rn=r.rand(n)
        for l,q in((0,ci!=2),(1,ci==2)): _pieces(name+('_碎块','_细碴')[l],P[q],R[q],s[q],kind[q],rd[q],rn[q],root,l)

    g=max(.0022,math.sqrt((x1-x0)*(y1-y0)/45000)); X,Y=np.meshgrid(np.arange(x0,x1+g,g),np.arange(y0,y1+g,g)); Z=H(X,Y); low=(.0015+.006*melt)*(1+.8*fbm(X*30,Y*30,seed+3)); C=np.where(Z>0,np.maximum(np.minimum(low,Z*.45),Z-1.7*b),-.0006); idx=np.arange(X.size).reshape(X.shape); c=np.maximum.reduce([Z[:-1,:-1],Z[1:,:-1],Z[:-1,1:],Z[1:,1:]])>.002
    def sheet(nm,C,c,mat):
        F=np.stack([idx[:-1,:-1][c],idx[:-1,1:][c],idx[1:,1:][c],idx[1:,:-1][c]],1)
        if not len(F): return
        u,inv=np.unique(F,return_inverse=True); V=np.stack([X.ravel()[u],Y.ravel()[u],C.ravel()[u]],1); hh=np.clip(V[:,2]/.03,0,1); return _mesh(nm,V,inv.reshape(-1,4),mat,root,h=hh,red=_red(V,hh,red,seed))
    sheet(name+'_冰泥',C,c,m_core())
    if water:
        e=np.maximum(.012+.010*fbm(X*14,Y*14,seed+21),.002); f=np.where(Z>0,.0011,.0011*np.sqrt(np.clip(1+Z/e,0,1))); o=sheet(name+'_水膜',f,(np.minimum.reduce([f[:-1,:-1],f[1:,:-1],f[:-1,1:],f[1:,1:]])>0)&(np.minimum.reduce([Z[:-1,:-1],Z[1:,:-1],Z[:-1,1:],Z[1:,1:]])<.004),m_water())
        if o: o.visible_shadow=False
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
    bpy.context.view_layer.update(); V=[];F=[];b=0; T={}
    for o in root.children_recursive:
        if o.type!='MESH' or any(k in o.name for k in('水膜','细碴','气泡','_芯')): continue
        M=np.array(o.matrix_world)
        if o.name in _PC:
            P,R,s,kd=_PC[o.name]
            for k in np.unique(kd):
                v,f=T.setdefault(k,_shape(int(k),2)); i=np.where(kd==k)[0]; w=np.einsum('nij,vj->nvi',R[i],v)*s[i,None,None]+P[i,None,:]; w=w.reshape(-1,3); V.append(w@M[:3,:3].T+M[:3,3]); F.append((f[None]+np.arange(len(i))[:,None,None]*len(v)).reshape(-1,3)+b); b+=len(w)
        else:
            w=np.empty(len(o.data.vertices)*3,np.float32); o.data.vertices.foreach_get('co',w); w=w.reshape(-1,3); q=np.empty(len(o.data.loops),np.int32); o.data.loops.foreach_get('vertex_index',q); q=q.reshape(-1,4); V.append(w@M[:3,:3].T+M[:3,3]); F.append(np.concatenate([q[:,:3],q[:,[0,2,3]]])+b); b+=len(w)
    return BVHTree.FromPolygons(np.concatenate(V).tolist(),np.concatenate(F).tolist())
_TOP={}
def top(root,x,y):
    """render script"""
    if root.name not in _TOP: _TOP[root.name]=bvh(root)
    h=_TOP[root.name].ray_cast(Vector((x,y,root.matrix_world.translation.z+5)),Vector((0,0,-1))); return h[0].z if h[0] else None
def region(size_xy,depth=.04,loc=(0,0,0),rot=0,seed=1,size=(.008,.035),melt=.5,red=0.,tris=300000,water=True,edge=.10,flakes=1.4,shape=None,press=(),round=False):
    """render script"""
    A,B=size_xy[0]/2,size_xy[1]/2; pad=.03 if edge else 0
    def H(x,y):
        q=1+.55*fbm(x*3.1,y*3.1,seed)+.30*fbm(x*11,y*11,seed+7); z=depth*q
        if edge:
            w=edge*(.35+.25*fbm(x*8,y*8,seed+13)); d=(((1-np.hypot(x/A,y/B))*min(A,B)) if round else np.minimum(A-np.abs(x),B-np.abs(y)))-w*.4-min(.5*edge+.012,.045)*(.5+.9*fbm(x*13,y*13,seed+17)+.45*noise(x*48,y*48,0,seed+19)); z=np.where(d>0,z*_ss(0,edge,d)**.6,d)
        elif round: z=np.where(np.hypot(x/A,y/B)<1,z,-.02)
        return np.where(z>0,z*shape(x,y),z) if shape else z
    return _build('ICE_一片',_press(H,press),H,(-A-pad,A+pad,-B-pad,B+pad),loc,rot,seed,size,melt,red,tris,water and bool(edge),flakes)
def heap(radius=(.10,.12),height=.06,loc=(0,0,0),rot=0,seed=1,size=(.008,.032),melt=.5,red=0.,tris=120000,water=True,flakes=1.6,press=()):
    """render script"""
    A,B=radius; height=min(height,.62*min(A,B))
    def H(x,y):
        t=np.arctan2(y/B,x/A); q=np.hypot(x/A,y/B)/(1+.12*noise(np.cos(t)*1.7+9,np.sin(t)*1.7,seed*.37,seed)+.10*noise(np.cos(t)*4,np.sin(t)*4,1.3,seed+2)+.10*noise(x*45,y*45,0,seed+4)); return np.where(q<1,height*np.clip(1-q,0,1)**.78*(1+.35*fbm(x*24,y*24,seed+5))*1.05,(1-q)*min(A,B))
    p=.045; return _build('ICE_一堆',_press(H,press),H,(-A*1.15-p,A*1.15+p,-B*1.15-p,B*1.15+p),loc,rot,seed,size,melt,red,tris,water,flakes)
def scatter(points,size=(.002,.006),seed=1,parent=None):
    """render script"""
    r=np.random.RandomState(seed); P=np.array(points,float); n=len(P); s=.5*(size[0]+(size[1]-size[0])*r.beta(1.1,2.6,n)); fl=r.rand(n)<.4; P[:,2]+=s*np.where(fl,.28,.70); root=bpy.data.objects.new('ICE_冰碴',None); bpy.context.scene.collection.objects.link(root); root.parent=parent
    _pieces('ICE_冰碴_碎块',P,np.where(fl[:,None,None],_rot(r,n,flat=.2),_rot(r,n)),s,np.where(fl,NL+r.randint(0,NF,n),r.randint(0,NL,n)),np.zeros(n),r.rand(n),root,0 if size[1]>.006 else 1); return root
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
def tris(root):
    """render script"""
    return sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in root.children_recursive if o.type=='MESH')
