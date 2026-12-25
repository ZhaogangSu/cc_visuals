"""render script"""
import bpy,sys,os,math,numpy as np
from mathutils import Vector,Matrix,noise,Quaternion
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
import polish_drop_shapes as P, polish_drop_anim as AN
TEX,NPZ,OUT=sys.argv[sys.argv.index('--')+1:][:3]
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
C=bpy.data.collections.new('polish_drop'); sc.collection.children.link(C); R=np.random.default_rng(77); MM=.001
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def mesh(name,v,quads=None,tris=None,mat=None,smooth=True,col=C):
    v=np.asarray(v,'f4')*MM; me=bpy.data.meshes.new(name); f=([list(map(int,q)) for q in quads] if quads is not None else [])+([list(map(int,q)) for q in tris] if tris is not None else [])
    me.from_pydata(v,[],f); me.shade_smooth() if smooth else me.shade_flat()
    for m in(mat if isinstance(mat,(list,tuple)) else [mat]): me.materials.append(m)
    o=bpy.data.objects.new(name,me); col.objects.link(o); return o
def uvs(o,fn):
    """render script"""
    me=o.data; n=len(me.loops); li=np.empty(n,int); me.loops.foreach_get('vertex_index',li); u=me.uv_layers.new(name='UV'); u.data.foreach_set('uv',np.asarray(fn(li),'f4').ravel())
def fnoise(p,s,o=4): return noise.fractal(Vector(p)*s,1.,2.,o,noise_basis='PERLIN_ORIGINAL')
def arc(cx,cz,r,a0,a1,n): t=np.radians(np.linspace(a0,a1,n)); return [(cx+r*math.cos(a),cz+r*math.sin(a)) for a in t]
def resample(p,step):
    p=np.array(p,float); d=np.hypot(*np.diff(p,axis=0).T); out=[p[0]]
    for a,b,l in zip(p[:-1],p[1:],d):
        n=max(1,int(math.ceil(l/step))); out+= [a+(b-a)*i/n for i in range(1,n+1)]
    return np.array(out)

def M(name): m=bpy.data.materials.new(name); m.use_nodes=True; return m,m.node_tree.nodes,m.node_tree.links,m.node_tree.nodes['Principled BSDF']
IMG={}
def img(f,data=True):
    if f not in IMG: i=bpy.data.images.load(os.path.join(TEX,f)); i.colorspace_settings.name='Non-Color' if data else 'sRGB'; i.pack(); IMG[f]=i
    return IMG[f]
def tex(N,L,f,scale=None,data=True,coord='UV',box=False,rot=0):
    t=N.new('ShaderNodeTexImage'); t.image=img(f,data); c=N.new('ShaderNodeTexCoord'); m=N.new('ShaderNodeMapping'); L.new(c.outputs[coord],m.inputs[0]); L.new(m.outputs[0],t.inputs[0]); m.inputs['Rotation'].default_value[2]=rot
    if scale: m.inputs['Scale'].default_value=(scale,)*3 if not isinstance(scale,tuple) else scale
    if box: t.projection='BOX'; t.projection_blend=.25
    return t
def ma(N,L,op,a,b=None,c=None,clamp=False):
    n=N.new('ShaderNodeMath'); n.operation=op; n.use_clamp=clamp
    for i,q in enumerate((a,b,c)):
        if q is None: continue
        if isinstance(q,(int,float)): n.inputs[i].default_value=q
        else: L.new(q,n.inputs[i])
    return n.outputs[0]
def mr(N,L,v,a,b,c,d,smooth=False):
    n=N.new('ShaderNodeMapRange'); L.new(v,n.inputs[0])
    if smooth: n.interpolation_type='SMOOTHSTEP'
    for i,q in enumerate((a,b,c,d)): n.inputs[i+1].default_value=q
    return n.outputs[0]
def nz(N,L,scale,detail=4,coord='Object',rough=.5):
    n=N.new('ShaderNodeTexNoise'); c=N.new('ShaderNodeTexCoord'); L.new(c.outputs[coord],n.inputs['Vector']); n.inputs['Scale'].default_value=scale; n.inputs['Detail'].default_value=detail; n.inputs['Roughness'].default_value=rough; return n.outputs[0]
def bump(N,L,h,dist,strength=1.,normal=None):
    b=N.new('ShaderNodeBump'); b.inputs['Distance'].default_value=dist; b.inputs['Strength'].default_value=strength; L.new(h,b.inputs['Height'])
    if normal: L.new(normal,b.inputs['Normal'])
    return b.outputs[0]
def mixc(N,L,f,a,b):
    n=N.new('ShaderNodeMix'); n.data_type='RGBA'
    if isinstance(f,(int,float)): n.inputs[0].default_value=f
    else: L.new(f,n.inputs[0])
    for i,q in((6,a),(7,b)):
        if isinstance(q,tuple): n.inputs[i].default_value=(*q,1)
        else: L.new(q,n.inputs[i])
    return n.outputs[2]
SKY=(.085,.40,.80); SKYT=(.16,.60,.95)
def lacquer(name,trans=.42,sss=.9,rad=.00085,rough=.018,ior=1.475,spec=.5):
    """render script"""
    m,N,L,b=M(name); b.inputs['Base Color'].default_value=(*SKY,1); b.inputs['Roughness'].default_value=rough; b.inputs['IOR'].default_value=ior; b.inputs['Specular IOR Level'].default_value=spec
    b.inputs['Subsurface Weight'].default_value=sss; b.inputs['Subsurface Radius'].default_value=(.45,.9,1.35); b.inputs['Subsurface Scale'].default_value=rad
    try: b.subsurface_method='RANDOM_WALK'
    except Exception: pass
    if trans:
        g=N.new('ShaderNodeBsdfRefraction'); g.inputs[0].default_value=(*SKYT,1); g.inputs['Roughness'].default_value=rough+.05; g.inputs['IOR'].default_value=ior if spec else 1.0
        x=N.new('ShaderNodeMixShader'); x.inputs[0].default_value=trans; L.new(b.outputs[0],x.inputs[1]); L.new(g.outputs[0],x.inputs[2]); L.new(x.outputs[0],N['Material Output'].inputs[0])
        shadowpass(N,L,x.outputs[0],(.12,.42,.72))
    return m
def shadowpass(N,L,sh,col):
    """render script"""
    lp=N.new('ShaderNodeLightPath'); t=N.new('ShaderNodeBsdfTransparent'); t.inputs[0].default_value=(*col,1); x=N.new('ShaderNodeMixShader'); L.new(lp.outputs['Is Shadow Ray'],x.inputs[0]); L.new(sh,x.inputs[1]); L.new(t.outputs[0],x.inputs[2]); L.new(x.outputs[0],N['Material Output'].inputs[0])
m_lac=lacquer('lacquer_wet')
m_lac_wall=lacquer('lacquer_behind_glass',trans=.12,sss=.8,rad=.0016,rough=.6,spec=0.); m_lac_top=lacquer('lacquer_in_bottle_top',trans=.12,rad=.0016)
def glass(name,film):
    m,N,L,b=M(name); b.inputs['Transmission Weight'].default_value=1; b.inputs['IOR'].default_value=1.52; b.inputs['Roughness'].default_value=0; b.inputs['Base Color'].default_value=(.985,.995,.99,1)
    if not film:
        g=tex(N,L,'grease.jpg',34,coord='Object',box=True).outputs[0]; s=tex(N,L,'scratch.jpg',28,coord='Object',box=True).outputs[0]

        b.inputs['Coat Weight'].default_value=.0; L.new(mr(N,L,g,.45,1,0,.10),b.inputs['Roughness'])
        w=nz(N,L,75,1); L.new(bump(N,L,s,.000004,.6,bump(N,L,w,.00010,.35)),b.inputs['Normal']); shadowpass(N,L,b.outputs[0],(.94,.97,.96)); return m
    w=nz(N,L,90,1); L.new(bump(N,L,w,.00012,.35),b.inputs['Normal'])
    f=tex(N,L,'film.jpg').outputs[0]; geo=N.new('ShaderNodeNewGeometry')
    q=N.new('ShaderNodeBsdfPrincipled'); q.inputs['Base Color'].default_value=(*SKY,1); q.inputs['Subsurface Weight'].default_value=.0
    L.new(mr(N,L,geo.outputs['Backfacing'],0,1,.03,.7),q.inputs['Roughness']); L.new(mr(N,L,geo.outputs['Backfacing'],0,1,.5,0),q.inputs['Specular IOR Level']); L.new(bump(N,L,f,.00012,1.),q.inputs['Normal'])
    tl=N.new('ShaderNodeBsdfTranslucent'); tl.inputs[0].default_value=(*SKYT,1); x1=N.new('ShaderNodeMixShader'); x1.inputs[0].default_value=.55; L.new(q.outputs[0],x1.inputs[1]); L.new(tl.outputs[0],x1.inputs[2])
    x=N.new('ShaderNodeMixShader'); L.new(ma(N,L,'MULTIPLY',f,.97),x.inputs[0]); L.new(b.outputs[0],x.inputs[1]); L.new(x1.outputs[0],x.inputs[2])
    lp=N.new('ShaderNodeLightPath'); t=N.new('ShaderNodeBsdfTransparent'); L.new(mixc(N,L,f,(.96,.98,.97),(.10,.34,.55)),t.inputs[0]); y=N.new('ShaderNodeMixShader'); L.new(lp.outputs['Is Shadow Ray'],y.inputs[0]); L.new(x.outputs[0],y.inputs[1]); L.new(t.outputs[0],y.inputs[2]); L.new(y.outputs[0],N['Material Output'].inputs[0]); return m
m_glass=glass('glass_outer',False); m_inner=glass('glass_inner_with_film',True)
def crustmat():
    m,N,L,b=M('lacquer_dried'); n=nz(N,L,900,5); n2=nz(N,L,260,4); L.new(mixc(N,L,mr(N,L,n2,.35,.68,0,1),(.05,.27,.60),(.13,.45,.80)),b.inputs['Base Color']); L.new(mr(N,L,n,.35,.7,.16,.5),b.inputs['Roughness'])
    b.inputs['Subsurface Weight'].default_value=.6; b.inputs['Subsurface Radius'].default_value=(.4,.9,1.3); b.inputs['Subsurface Scale'].default_value=.0003; L.new(bump(N,L,n2,.00012,.8,bump(N,L,n,.00003,.7)),b.inputs['Normal']); return m
m_crust=crustmat()
def capmat():
    m,N,L,b=M('cap_black_pp'); g=tex(N,L,'grease.jpg',30,coord='Object',box=True).outputs[0]; s=tex(N,L,'scratch.jpg',36,coord='Object',box=True).outputs[0]; n=nz(N,L,420,5); d=nz(N,L,3200,3)
    geo=N.new('ShaderNodeNewGeometry'); up=N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Normal'],up.inputs[0]); dust=ma(N,L,'MULTIPLY',mr(N,L,up.outputs[2],.25,.95,0,1),mr(N,L,d,.52,.72,0,1)); ed=mr(N,L,geo.outputs['Pointiness'],.53,.60,0,1)
    c=mixc(N,L,ma(N,L,'MULTIPLY',ed,mr(N,L,n,.45,.6,0,.55)),(.010,.0105,.012),(.075,.075,.078)); c=mixc(N,L,ma(N,L,'MULTIPLY',s,.55),c,(.10,.10,.105)); c=mixc(N,L,ma(N,L,'MULTIPLY',dust,.34),c,(.42,.40,.37)); L.new(c,b.inputs['Base Color'])
    r=ma(N,L,'ADD',mr(N,L,g,0,1,.27,.50),ma(N,L,'MULTIPLY',s,.2)); r=ma(N,L,'ADD',r,ma(N,L,'MULTIPLY',dust,.3),clamp=True); L.new(r,b.inputs['Roughness']); b.inputs['IOR'].default_value=1.49; L.new(bump(N,L,s,.00001,-.7,bump(N,L,d,.000006,.5)),b.inputs['Normal']); return m
m_cap=capmat()
def labelmat():
    m,N,L,b=M('label_paper'); t=tex(N,L,'label.png',data=False); L.new(t.outputs[0],b.inputs['Base Color']); L.new(t.outputs[1],b.inputs['Alpha']); g=tex(N,L,'grease.jpg',(1.6,1,1)).outputs[0]; L.new(mr(N,L,g,0,1,.62,.36),b.inputs['Roughness']); n=nz(N,L,2600,3); L.new(bump(N,L,n,.000012,.6),b.inputs['Normal']); b.inputs['Specular IOR Level'].default_value=.35; return m
m_label=labelmat()
def tissuemat():
    m,N,L,b=M('tissue_paper'); c=tex(N,L,'tissue_c.jpg',(3,3,3)); h=tex(N,L,'tissue_h.jpg',(3,3,3)).outputs[0]; s=tex(N,L,'tissue_stain.jpg').outputs[0]
    tp=N.new('ShaderNodeAttribute'); tp.attribute_name='top'; k=ma(N,L,'MULTIPLY',s,tp.outputs['Fac']); L.new(mixc(N,L,k,mixc(N,L,.10,c.outputs[0],(.80,.76,.68)),(.085,.38,.74)),b.inputs['Base Color']); b.inputs['Specular IOR Level'].default_value=.18; L.new(mr(N,L,k,.4,1,.9,.22),b.inputs['Roughness']); nb=bump(N,L,h,.00016,1.); L.new(nb,b.inputs['Normal'])
    t=N.new('ShaderNodeBsdfTranslucent'); t.inputs[0].default_value=(.80,.79,.76,1); L.new(nb,t.inputs[1]); x=N.new('ShaderNodeMixShader'); L.new(mr(N,L,k,0,1,.38,.12),x.inputs[0]); L.new(b.outputs[0],x.inputs[1]); L.new(t.outputs[0],x.inputs[2]); L.new(x.outputs[0],N['Material Output'].inputs[0]); return m
m_tis=tissuemat()
def abs_():
    m,N,L,b=M('swatch_white_abs'); g=tex(N,L,'grease.jpg',26,coord='Object',box=True).outputs[0]; s=tex(N,L,'scratch.jpg',30,coord='Object',box=True).outputs[0]; b.inputs['Base Color'].default_value=(.80,.79,.75,1); b.inputs['Subsurface Weight'].default_value=.7; b.inputs['Subsurface Radius'].default_value=(1,.85,.65); b.inputs['Subsurface Scale'].default_value=.0012
    L.new(ma(N,L,'ADD',mr(N,L,g,0,1,.13,.33),ma(N,L,'MULTIPLY',s,.25)),b.inputs['Roughness']); L.new(bump(N,L,s,.000006,-.6,bump(N,L,nz(N,L,160,2),.00004,.25)),b.inputs['Normal']); return m
m_abs=abs_()
m_hair,N,L,b=M('nylon_bristle'); b.inputs['Base Color'].default_value=(.018,.017,.018,1); b.inputs['Roughness'].default_value=.28; b.inputs['IOR'].default_value=1.53
m_lint,N,L,b=M('lint'); b.inputs['Base Color'].default_value=(.62,.60,.57,1); b.inputs['Roughness'].default_value=.8
m_steel,N,L,b=M('staple_wire'); b.inputs['Base Color'].default_value=(.6,.58,.55,1); b.inputs['Metallic'].default_value=1; b.inputs['Roughness'].default_value=.3

SEG=288; TH=np.arange(SEG)*2*np.pi/SEG
def helix(th,z,z0,pitch,turns,h,w,fade=.45):
    """render script"""
    o=np.zeros(np.broadcast(th,z).shape)
    for k in range(int(turns)+2):
        t=th+2*np.pi*k; q=t<=2*np.pi*turns; zc=z0-pitch*t/2/np.pi; e=np.clip(np.minimum(t,2*np.pi*turns-t)/fade,0,1); e=e*e*(3-2*e); d=abs(z-zc)/w; o=np.maximum(o,np.where(q,e*h*(1-ss(.28,1.,d)),0))
    return o
OUTER=resample([(0,.9),(8,.75)]+[(9.8,.55)]+arc(11.2,.55,.55,200,300,6)+arc(12.7,2.7,2.7,-80,0,14)+[(15.42,9),(15.5,18),(15.42,26)]+[(15.36,31.5)]+arc(10.4,32.2,4.95,0,78,18)+arc(12.35-4.55,41.3-.15,0.01,0,0,1)[:0]+[(8.6,38.0),(7.3,38.55)]+arc(7.45,39.9,1.3,-100,-172,8)[0:]+[(5.95,40.6)]+arc(5.95,41.35,.62,-80,80,8)+[(5.72,42.3),(5.70,49.6)]+arc(5.05,50.35,.65,0,90,9),.42)
INNER=resample([(5.05,51.),(4.5,51.)]+arc(4.3,50.3,.7,90,180,8)+[(3.6,42.2)]+arc(5.2,41.6,1.6,180,262,8)+[(8.7,37.3)]+arc(9.6,32.1,3.75,72,0,12)+[(13.38,26),(13.45,15),(13.3,10.4)]+arc(9.9,9.9,3.4,0,-80,14)+[(5,6.75),(0,7.15)],.45)
OUTER[0,0]=0; INNER[-1,0]=0
def lathe(prof,disp=None,seg=SEG):
    r,z=prof[:,0],prof[:,1]; th=np.arange(seg)*2*np.pi/seg; Rr=np.repeat(r[:,None],seg,1); Z=np.repeat(z[:,None],seg,1)
    if disp is not None: Rr=Rr+disp(th[None],Z,Rr)*(Rr>.05)
    return np.stack([Rr*np.cos(th),Rr*np.sin(th),Z],-1)
def grid_faces(n,seg,off=0,flip=False,closed=True):
    q=np.arange(n*seg).reshape(n,seg)+off; a,b=q[:-1],q[1:]
    F=np.stack([a,np.roll(a,-1,1),np.roll(b,-1,1),b],-1) if closed else np.stack([a[:,:-1],a[:,1:],b[:,1:],b[:,:-1]],-1)
    F=F.reshape(-1,4); return F[:,::-1] if flip else F
def wobble(th,z,a): return a*(np.sin(2*th+.13*z+.6)+.6*np.sin(3*th-.21*z+1.9)+.35*np.sin(5*th+.33*z))
def d_outer(th,z,r):
    d=wobble(th,z,.022)*ss(1,4,z)*ss(41,38,z)
    seam=np.exp(-(np.angle(np.exp(1j*(th-.42)))*r/.13)**2)+np.exp(-(np.angle(np.exp(1j*(th-.42-np.pi)))*r/.13)**2)
    d+=.055*seam*ss(1.5,3,z)*ss(50.2,49.6,z)
    return d+helix(th,z,48.35,2.12,1.62,.82,.72)*(z>41.8)
def stipple(V):
    r=np.hypot(V[...,0],V[...,1]); t=np.arctan2(V[...,1],V[...,0]); k=(V[...,2]<.6)&(r>9.8)&(r<12.6); V[...,2]-=k*.10*np.clip(np.sin(110*t),0,1)*np.exp(-((r-11.2)/.6)**2); return V
A=stipple(lathe(OUTER,d_outer)); B=lathe(INNER,lambda th,z,r:wobble(th,z+7,.05)*ss(9,14,z)*ss(41,38,z))
na,nb=len(A),len(B); V=np.concatenate([A.reshape(-1,3),B.reshape(-1,3)]); F=np.concatenate([grid_faces(na,SEG),grid_faces(nb,SEG,na*SEG),])
s=np.arange(SEG); o1,b1=(na-1)*SEG+s,na*SEG+s; F=np.concatenate([F,np.stack([o1,np.roll(o1,-1),np.roll(b1,-1),b1],-1)])
bottle=mesh('bottle_glass',V,F,mat=[m_glass,m_inner]); mi=np.zeros(len(F),'i4'); mi[(na-1)*SEG:(na-1)*SEG+(nb-1)*SEG]=1; bottle.data.polygons.foreach_set('material_index',mi)
def uv_b(li):
    th=(li%SEG)/SEG; z=V[li,2]; u=th.copy(); w=u.reshape(-1,4); w[(w.max(1)>.75)[:,None]&(w<.25)]+=1; return np.stack([w.ravel(),np.clip((z-6)/45,0,1)],1)
uvs(bottle,uv_b)
bm=bottle.data

LV=22.4; low=INNER[::-1]; low=low[low[:,1]<LV+1.35]; low=low[np.argsort(np.arange(len(low)))]
wall=low.copy(); wall[:,0]+=.07; wall[:,1]-=.05*(low[:,1]<14); wall[0,0]=0; ri=wall[-1,0]
sf=[(ri-d,LV+1.35*math.exp(-d/.62)*(1-.0) ) for d in np.concatenate([np.linspace(.06,3,22),np.linspace(3.6,ri,14)])]; sf[-1]=(0,sf[-1][1])
Q=lathe(np.concatenate([wall,sf]),lambda th,z,r:wobble(th,z+7,.05)*ss(9,14,z)*(r>13)); n=len(Q); V2=Q.reshape(-1,3); F2=grid_faces(n,SEG)
lac=mesh('lacquer_in_bottle',V2,F2,mat=[m_lac_wall,m_lac_top]); mi=np.zeros(len(F2),'i4'); mi[(len(wall)-1)*SEG:]=1; lac.data.polygons.foreach_set('material_index',mi)

i0=int(np.argmax(OUTER[:,1]>39.2)); k=np.concatenate([np.arange(i0,na)]); G=np.concatenate([A[k],B[1:16]]); gn=len(G)
def normals(G):
    du=np.roll(G,-1,1)-np.roll(G,1,1); dv=np.gradient(G,axis=0); n=np.cross(du,dv); return n/np.maximum(np.linalg.norm(n,axis=-1,keepdims=True),1e-9)
def finer(G,m):
    n=len(G); t=np.linspace(0,n-1,(n-1)*m+1); i=np.minimum(t.astype(int),n-2); f=(t-i)[:,None,None]; return G[i]*(1-f)+G[i+1]*f
G=finer(G,3); gn=len(G); GN=normals(G); th=TH[None]; Zg=G[...,2]; rg=np.hypot(G[...,0],G[...,1])
nA=np.array([[fnoise((p[0]*1.0,p[1]*1.0,p[2]*.9+5),.33,3) for p in row] for row in G]); nB=np.array([[fnoise((p[0],p[1],p[2]*.55+40),1.0,2) for p in row] for row in G])
inside=np.arange(gn)[:,None]>(na-i0-.5)*3
hel=helix(th,Zg,48.35,2.12,1.62,.82,.72)*(~inside)
dang=lambda a: np.angle(np.exp(1j*(th-a)))
rimw=np.exp(-((Zg-50.75)/.55)**2)
cov=ss(.00,.22,nA+.25*nB+.05)
t=rimw*(.10+.30*nA+.10*nB)+(~inside)*ss(49.9,48,Zg)*(cov*(.20+.10*nB)*(1.25-.9*hel/.82)-.015*(cov<=0))*ss(41.4,43,Zg)
t+=(~inside)*ss(.0,.3,.62-hel)*.13*ss(-.12,.2,nA)*ss(42,43,Zg)*ss(49.8,49,Zg)*ss(0,.1,cov)
runs=[(-1.15,1.05,40.0,.62),(-2.35,.55,43.6,.40),(.95,.8,42.0,.5),(2.5,1.2,41.2,.6)]
for a,w,z1,h in runs:
    d=dang(a+.05*np.sin(Zg*.9))*rg; e=np.clip(1-(d/(w*(.75+.5*ss(z1+3,z1,Zg))))**2,0,1)**.6; t=np.maximum(t,(~inside)*e*h*(.55+.45*ss(z1+2.2,z1+.4,Zg))*ss(z1-.75,z1+.1,Zg)-.02*(e<=0))
lump=np.exp(-((dang(np.pi)*rg/1.5)**2))*np.exp(-((Zg-50.8)/.8)**2)*(rg>4.2)
t=np.maximum(t,lump*.95-.03); t=np.where(np.exp(-((dang(0)*rg/1.6)**2))*rimw>.3,np.minimum(t,.05),t)
t[0]=t[-1]=-1; VG=G+GN*np.clip(t,0,None)[...,None]+GN*.006; FG=grid_faces(gn,SEG); kk=(t.reshape(-1)[FG]>.002).any(1); FG=FG[kk]
crust=mesh('dried_lacquer_neck',VG.reshape(-1,3),FG,mat=m_crust)
import bmesh
def clean(o):
    b=bmesh.new(); b.from_mesh(o.data); bmesh.ops.delete(b,geom=[v for v in b.verts if not v.link_faces],context='VERTS'); b.to_mesh(o.data); b.free()
clean(crust)

na_,nz_=120,64; a=np.linspace(-1,1,na_)*(27/15.52/2)+math.radians(-158); zl=np.linspace(8.6,24.6,nz_); At,Zt=np.meshgrid(a,zl); rl=np.interp(Zt,OUTER[(OUTER[:,1]>5)&(OUTER[:,1]<30),1],OUTER[(OUTER[:,1]>5)&(OUTER[:,1]<30),0])+wobble(At,Zt,.022)+.055
uu=np.linspace(0,1,na_)[None]; vv=np.linspace(0,1,nz_)[:,None]; curl=np.clip(1-np.hypot((uu-1)*27/6.5,(vv-1)*16/6.5),0,1)**2*.9+np.clip(1-np.hypot((uu)*27/4.,(vv)*16/4.),0,1)**2*.5; bub=.05*np.array([[max(0,noise.noise(Vector((q*3.1,w*2.3,3)))) for q in np.linspace(0,6,na_)] for w in np.linspace(0,4,nz_)])
rl=rl+curl+bub; label=mesh('label_blank',np.stack([rl*np.cos(At),rl*np.sin(At),Zt],-1).reshape(-1,3),grid_faces(nz_,na_,closed=False),mat=m_label)
def uvg(nu,nv): return lambda li: np.stack([(li%nu)/(nu-1),(li//nu)/(nv-1)],1)
uvs(label,uvg(na_,nz_))

CL=34.; RC=P.CAPR
cp=[(0,CL)]+[(RC-2.6,CL-.12)]+arc(RC-1.0,CL-1.05,1.0,88,0,10)+[(RC,CL-3),(RC,CL-3.2),(RC,2.6),(RC,2.45)]+[(RC-.12,2.35),(RC-.12,1.95),(RC,1.85)]+arc(RC-.45,.45,.45,0,-90,6)+arc(RC-1.0,.35,.35,-90,-180,5)+[(RC-1.35,10.0)]+[(RC-1.6,10.5),(3.6,10.5),(3.4,10.3),(3.4,8.9),(3.2,8.7),(2.45,8.6)]+[(2.35,8.4),(2.2,1.2)]+arc(1.95,.9,.25,0,-60,4)+[(1.62,.2),(1.60,-4),(1.55,-13.6)]+[(1.60,-13.9),(1.82,-14.3),(1.86,-14.5),(1.86,-16.7)]+arc(1.7,-16.8,.16,0,-90,4)+[(1.35,-16.96),(1.3,-16.2),(0,-16.2)]
cp=resample(cp,.55); cp[0,0]=cp[-1,0]=0
def d_cap(th,z,r):
    rib=.5+.5*np.cos(63*th); d=-(1-rib**.6)*.20*ss(4.2,5.2,z)*ss(CL-4.2,CL-5.4,z)*(r>RC-.05)
    d-=(r>5.4)*(r<5.95)*(z<10)*helix(th,z,8.4,2.12,2.2,.45,.5)
    sm=np.exp(-(np.angle(np.exp(1j*(th-1.2)))*r/.07)**2)+np.exp(-(np.angle(np.exp(1j*(th-1.2-np.pi)))*r/.07)**2); return d+.03*sm*(r>1.4)
SC=504; QC=lathe(cp[::-1],d_cap,SC); s=np.sin(P.TILT);c=np.cos(P.TILT); ox,oz=P.OPEN,float(P.zax(P.OPEN)); ax=np.array([-c,0,s]); ey=np.array([0,1.,0]); ex=np.cross(ey,ax)
toW=lambda q: q[...,0:1]*ex+q[...,1:2]*ey+q[...,2:3]*ax+np.array([ox,0,oz])
n=len(QC); cap=mesh('cap_with_stem',toW(QC).reshape(-1,3),grid_faces(n,SC),mat=m_cap)

def skin(name,prof,seg,tf,mat):
    q=lathe(resample(prof,.12),None,seg); N_=normals(q); t=tf(q); t[0]=t[-1]=-1; v=q+N_*(np.clip(t,0,None)+.004)[...,None]; f=grid_faces(len(q),seg); f=f[(t.reshape(-1)[f]>0).any(1)]; o=mesh(name,toW(v).reshape(-1,3),f,mat=mat); clean(o); return o
fn=lambda q,s,o,sd: np.array([[fnoise((p[0]+sd,p[1],p[2]),s,o) for p in r] for r in q])
skin('dried_lacquer_skirt',[(RC-1.36,7),(RC-1.36,.4)]+arc(RC-1.0,.35,.36,180,270,5)+arc(RC-.45,.45,.46,-90,0,6)+[(RC+.01,1.2)],200,lambda q: .20*(fn(q,.42,3,3)+.02)+.04*fn(q,1.3,2,9)-.12*ss(.4,1.1,q[...,2])*(np.hypot(q[...,0],q[...,1])>RC-.3),m_crust)
skin('dried_lacquer_stem',[(1.86,-16.75),(1.86,-14.5),(1.6,-13.9),(1.55,-13.6),(1.6,-2)],96,lambda q: .22*(fn(q*[1,1,.45],.55,2,3)-.03)+.03*fn(q,1.2,2,1)+.13*ss(-10.5,-15.,q[...,2]),m_lac)

def curves(name,lines,rad,mat,taper=None):
    cu=bpy.data.curves.new(name,'CURVE'); cu.dimensions='3D'; cu.bevel_depth=1.*MM; cu.bevel_resolution=1; cu.use_fill_caps=True
    for i,p in enumerate(lines):
        s=cu.splines.new('POLY'); s.points.add(len(p)-1); q=np.ones((len(p),4),'f4'); q[:,:3]=np.asarray(p)*MM; s.points.foreach_set('co',q.ravel()); r=rad[i] if hasattr(rad,'__len__') else rad; rr=np.full(len(p),r,'f4'); s.points.foreach_set('radius',rr); s.use_smooth=True
    cu.materials.append(mat); o=bpy.data.objects.new(name,cu); C.objects.link(o); return o
NB=330; hair=[]; hr=[]
for i in range(NB):
    r=math.sqrt((i+.5)/NB); a=i*2.399963+R.normal(0,.05); u,w=r*math.cos(a),r*math.sin(a); e=P.S1-.35-1.9*r**3*R.random()-R.random()*.5; stray=0
    if r>.86 and R.random()<.10: stray=R.uniform(.25,1.0)
    k1,k2,k3=R.uniform(0,6,3); pts=[]
    for s in np.linspace(P.S0-.6,e,20):
        cx,cz,al=P.cen(s); A_,B_=P.bundle(s); t=(s-P.S0)/P.L_HAIR; j=.035*np.sin(5*t+k1)*min(1,t*3+.1); j2=.035*np.sin(4*t+k2)
        q=1+stray*.55*ss(.25,1,t); y=(u*q)*(A_-.02)+j; h=(w*q)*(B_-.02)+j2
        if h<0 and stray: h=h/q
        pts.append((cx+h*math.sin(al),y,cz+h*math.cos(al)))
    hair.append(pts); hr.append(R.uniform(.036,.044))
curves('bristles',hair,hr,m_hair)

D=np.load(NPZ)

def seqmesh(name,keys,F,T,mat):
    o=mesh(name,keys[0],F,T,mat=mat); o.shape_key_add(name='k000',from_mix=False)
    for i in range(1,len(keys)):
        kb=o.shape_key_add(name='k%03d'%i,from_mix=False); kb.data.foreach_set('co',(keys[i]*MM).astype('f4').ravel())
    sk=o.data.shape_keys; sk.use_relative=False
    for kb in sk.key_blocks: kb.interpolation='KEY_LINEAR'
    o.cycles.use_motion_blur=True; o.cycles.use_deform_motion=True; o.cycles.motion_steps=4; md=o.modifiers.new('smooth','SUBSURF'); md.levels=0; md.render_levels=1; return o
T1,T2=D['T1'],D['T2']; hang=seqmesh('drop_hang',D['hang'],D['F1'][:,::-1],T1[:,::-1],m_lac); up=seqmesh('drop_retract',D['up'],D['F1'][:,::-1],T1[:,::-1],m_lac); fall=seqmesh('drop_fall',D['fall'],D['F2'][:,::-1],T2[:,::-1],m_lac)
hang['t_keys']=[float(x) for x in D['t_hang']]; hang['l_keys']=[float(D['ZT']-k[-1,2]) for k in D['hang']]; up['t_keys']=[float(x) for x in D['t_up']]; fall['t_keys']=[float(x) for x in D['t_fall']]; fall['t_touch']=float(D['t_touch'])

c,s=math.cos(P.SW['ang']),math.sin(P.SW['ang'])
def sw(u,v,h=0.): x=P.SW['x']+u*c-v*s; y=P.SW['y']+u*s+v*c; return np.stack([x,y,P.base(x,y)+h],-1)
nu,nv=130,61; uL=np.linspace(-11.5,15.5,nu); tv=np.linspace(-1,1,nv); tv=np.sign(tv)*(1-(1-abs(tv))**1.6)
hw=6.6*np.clip(1-np.clip((uL-3.5)/12.02,0,1)**2.6,0,1)**.5*(1-.10*ss(2,-11.5,uL)); hw=np.maximum(hw*np.clip(1-np.clip((-uL-9.6)/1.95,0,1)**2.2,0,1)**.5,.03)
U,TV=np.meshgrid(uL,tv,indexing='ij'); W_=hw[:,None]*TV; edge=np.minimum(hw[:,None]*(1-abs(TV)),np.minimum(U+11.5,15.5-U)); rb=.32; e=np.clip(1-edge/rb,0,1); drop=rb*(1-np.sqrt(np.clip(1-e*e,0,1)))
top=sw(U,W_,-drop); bot=sw(U*.995,W_*.985,-.95+drop*.5); VS=np.concatenate([top.reshape(-1,3),bot.reshape(-1,3)]); f1=grid_faces(nu,nv,closed=False); f2=grid_faces(nu,nv,nu*nv,flip=True,closed=False); q=np.arange(nu*nv).reshape(nu,nv); ring=np.concatenate([q[:,0],q[-1,1:],q[::-1,-1][1:],q[0,::-1][1:-1]]); rr=np.roll(ring,-1); f3=np.stack([ring,rr,rr+nu*nv,ring+nu*nv],-1)
nail=mesh('swatch_nail',VS,np.concatenate([f1,f2,f3])[:,::-1],mat=m_abs)
def box(name,u0,u1,w,z0,z1,mat,bev=.35):
    b=bmesh.new(); bmesh.ops.create_cube(b,size=1.)
    for v in b.verts: u=u0+(u1-u0)*(v.co.x+.5); y=w*v.co.y; z=z0+(z1-z0)*(v.co.z+.5); v.co=((P.SW['x']+u*c-y*s)*MM,(u*s+y*c)*MM,z*MM)
    bmesh.ops.bevel(b,geom=b.edges[:],offset=bev*MM,segments=3,affect='EDGES'); me=bpy.data.meshes.new(name); b.to_mesh(me); b.free(); me.shade_smooth(); me.materials.append(mat); o=bpy.data.objects.new(name,me); C.objects.link(o); return o
zb=P.SW['z']; box('swatch_stick',-41,-7,3.8,zb-2.05,zb-.72,m_abs); box('swatch_gate',-41.8,-40.6,1.5,zb-1.75,zb-1.05,m_abs,.15)

TX,TY,TW=20.,-36.,72.; obs=[]
def fld(sd,s): return np.array([[noise.noise(Vector((x*s,y*s,sd*7.3))) for x in g] for y in g])
NL_=7; TOPZ=zb-2.12
for i in range(NL_):
    NG=150 if i==NL_-1 else 76; g=np.linspace(0,1,NG); GX,GY=np.meshgrid(g,g); common=fld(1,2.2); t=(i+1)/NL_; n=fld(20+i,3.5); n2=fld(50+i,9.); ed=np.minimum(np.minimum(GX,1-GX),np.minimum(GY,1-GY)); e=ss(.16,.0,ed)
    z=.10+(TOPZ-.10)*t; z=z+t*(.30*common+.10*n)*ss(.0,.35,np.hypot(GX-.36,GY-.5))+.05*n2+e*(t*(.35+.55*n)+.12*n2)-.15*t*e
    jx,jy=R.uniform(-.7,.7,2); wv=.35*np.sin(3*GY*3+i)+.2*n2
    X=TX+TW*(GX+(jx+wv*(abs(GX-.5)*2)**3)/TW); Yy=TY+TW*(GY+(jy+.3*np.sin(8*GX+i*2)*(abs(GY-.5)*2)**3)/TW); z=np.maximum(z,.08+.02*i)
    o=mesh('tissue_layer_%d'%i,np.stack([X,Yy,z],-1).reshape(-1,3),grid_faces(NG,NG,closed=False),mat=m_tis); uvs(o,uvg(NG,NG)); at=o.data.attributes.new('top','FLOAT','POINT'); at.data.foreach_set('value',np.full(NG*NG,1. if i==NL_-1 else 0.,'f4')); obs.append(o)

NT_=NG; NG=76
for i in(0,2,4):
    a,b=obs[i].data,obs[i+1].data; pa=np.array([a.vertices[j*NG+NG-1].co for j in range(NG)])/MM; pb=np.array([b.vertices[j*NG+NG-1].co for j in range(NG)])/MM; v=[]
    for k in np.linspace(0,1,9): h=pa*(1-k)+pb*k; h[:,0]+=.55*np.sin(np.pi*k)+0*k; v.append(h)
    o=mesh('tissue_fold_%d'%i,np.concatenate(v),grid_faces(9,NG,closed=False),mat=m_tis); uvs(o,lambda li:np.stack([(li%NG)/(NG-1),(li//NG)/8*.02],1))

def lint(p,l,sd):
    q=[np.array(p,float)]; a=R.uniform(0,6.28); b=R.normal(0,.9)
    for t in np.linspace(0,1,12): q.append(q[-1]+np.array([math.cos(a+b*t),math.sin(a+b*t),.12*math.sin(3*t+sd)])*l/12)
    return q
L_=[]; NG=NT_
for i in range(5):
    d=R.uniform(6,28); a=R.uniform(-.5,.5); p=toW(np.array([(RC+.05)*math.cos(a),(RC+.05)*math.sin(a),d]));
    if p[2]<oz: p=toW(np.array([-(RC+.05)*math.cos(a),(RC+.05)*math.sin(a),d]))
    L_.append(lint(p,R.uniform(.8,2.2),i))
for i in range(9): x,y=R.uniform(.2,.9),R.uniform(.05,.4); j=int(y*(NG-1))*NG+int(x*(NG-1)); p=np.array(obs[-1].data.vertices[j].co)/MM+[0,0,.05]; L_.append(lint(p,R.uniform(1,3.5),i+9))
for i in range(3): L_.append(lint(sw(np.array(R.uniform(5,13)),np.array(R.uniform(-3,3)),.02),R.uniform(.4,1.1),i+30))
curves('lint',L_,.0085,m_lint)

sc.render.fps=30; sc.frame_start,sc.frame_end=1,420; ev=AN.animate(1,280,420); print('EVENTS',ev)
C['how']='polish_drop_anim.animate(f_gather,f_pinch,f_end,slow=1)'
exec(open(os.path.join(HERE,'polish_drop_scene.py')).read())
bpy.context.view_layer.update()
for o in C.objects: o.data.name=o.name
tot=0
for o in C.objects:
    if o.type=='MESH': bb=np.array([o.matrix_world@Vector(b) for b in o.bound_box])*1000; tot+=len(o.data.polygons); print('%-22s faces %6d  x %6.1f..%5.1f  y %6.1f..%5.1f  z %5.2f..%5.2f'%(o.name,len(o.data.polygons),*sum(zip(bb.min(0),bb.max(0)),())))
print('faces',tot); bpy.ops.wm.save_as_mainfile(filepath=OUT,compress=True); print('MB',os.path.getsize(OUT)/1e6)
