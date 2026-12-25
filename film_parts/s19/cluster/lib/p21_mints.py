"""render script"""
import bpy,math,os
import numpy as np
from mathutils import Vector,Euler,Matrix
from mathutils.bvhtree import BVHTree
D=bpy.data;C=bpy.context
SRC=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','hero','mints.blend')
R0=.00986
def _ss(a,b,x):t=np.clip((np.asarray(x,float)-a)/(b-a),0,1);return t*t*(3-2*t)
def _col():
    c=D.collections.get('p21_薄荷糖')
    if not c:c=D.collections.new('p21_薄荷糖');C.scene.collection.children.link(c)
    return c
def make(loc=(0,0,0),rot=0.,lod=False,single=False):
    """render script"""
    n='HERO_mint_单颗' if single else 'HERO_mints_LOD' if lod else 'HERO_mints'
    with D.libraries.load(SRC,link=False) as(a,b):b.collections=[n]
    src=b.collections[0];c=_col();obs=list(src.objects)
    for o in obs:c.objects.link(o)
    D.collections.remove(src);root=next((o for o in obs if o.type=='EMPTY'),obs[0])
    root.location=loc;root.rotation_mode='XYZ';root.rotation_euler=rot if hasattr(rot,'__len__') else (0,0,rot);C.view_layer.update();return root
def _find(root):
    if root:return root
    return next(o for o in _col().objects if o.name.startswith('HERO_mints'))
def part(root,k):return next(o for o in root.children_recursive if o.name.startswith('mints_'+k))
def bbox_pts(root=None):
    root=_find(root);C.view_layer.update();return [o.matrix_world@Vector(v) for o in root.children if o.name.startswith(('mints_锡纸','mints_尾巴','mints_标签','mints_糖')) for v in o.bound_box]
def show(root,keys):
    for o in (root,*root.children_recursive):
        for f,v in keys:o.hide_render=not v;o.keyframe_insert('hide_render',frame=f)
        o.hide_viewport=False
        for b in _bags(o.animation_data):
            for fc in b:
                if fc.data_path=='hide_render':
                    for k in fc.keyframe_points:k.interpolation='CONSTANT'
def _bags(ad):
    if ad and ad.action:
        for l in ad.action.layers:
            for s in l.strips:
                for b in s.channelbags:yield b.fcurves
def tail_flutter(f0,f1,root=None,strength=1.,seed=2108,wind=(.7,.35)):
    """render script"""
    root=_find(root);ks=part(root,'尾巴').data.shape_keys;kb=ks.key_blocks;fps=C.scene.render.fps/C.scene.render.fps_base;q=np.random.default_rng(seed)
    sub=16;n=int((f1-f0+1)*sub)+int(2*fps*sub);t=np.arange(n)/(fps*sub);T_=n/(fps*sub)

    g=np.zeros(n);a=q.uniform(0,.8)
    while a<T_:
        L=q.uniform(.5,1.4);g+=q.uniform(.35,1.)*_ss(a,a+.18,t)*_ss(a+L,a+L*.45,t);a+=L+q.uniform(.8,1.9)
    tb=lambda f:sum(np.sin(2*np.pi*f*r*t+q.uniform(0,6.28))*w for r,w in((.61,.6),(1.,1.),(1.43,.7),(2.17,.35)))/1.6
    def spring(force,hz,z):
        w=2*np.pi*hz;x=v=0.;o=np.empty(n);dt=1/(fps*sub)
        for i,F in enumerate(force):v+=(w*w*(F-x)-2*z*w*v)*dt;x+=v*dt;o[i]=x
        return o
    X={'左右':spring(g*(wind[0]*.45+.30*tb(2.6)),3.6,.20),'上下':spring(g*(wind[1]*.45+.22*tb(3.1)),4.2,.20),'拧':spring(g*(.14+.26*tb(2.3)),3.2,.22),'角':spring(g*(.18+.40*tb(3.7)),5.0,.16)}
    s0=int(2*fps*sub)
    for k,x in X.items():
        for f in range(f0,f1+1):kb[k].value=float(np.clip(x[s0+(f-f0)*sub]*strength,-2,2));kb[k].keyframe_insert('value',frame=f)
    for fcs in _bags(ks.animation_data):
        for fc in fcs:
            for k in fc.keyframe_points:k.interpolation='LINEAR'
    return X

def _bvh(n):o=D.objects[n];mw=o.matrix_world;return BVHTree.FromPolygons([mw@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])
def _top(TB,x,y):
    h=-1e9
    for b in TB:
        a=b.ray_cast(Vector((x,y,50)),Vector((0,0,-1)))
        if a[0]:h=max(h,a[0].z)
    return h
def _fbm(P,q,f0,n=5,gain=.55):
    """render script"""
    o=0;w=1;s=0
    for i in range(n):
        for _ in range(4):a=q.uniform(0,6.283);o=o+w*np.sin((P[...,0]*math.cos(a)+P[...,1]*math.sin(a))*6.283*f0*q.uniform(.7,1.4)+q.uniform(0,6.283)+1.3*np.sin((P[...,0]*math.sin(a)-P[...,1]*math.cos(a))*6.283*f0*.6+q.uniform(0,6.28)));s+=w*w
        w*=gain;f0*=2.05
    return o/math.sqrt(s/1.)
def _nodes(n):
    m=D.materials.new('LOOK_薄荷糖_'+n)
    if not m.node_tree:m.use_nodes=True
    t=m.node_tree;t.nodes.clear();o=t.nodes.new('ShaderNodeOutputMaterial');b=t.nodes.new('ShaderNodeBsdfPrincipled');t.links.new(b.outputs[0],o.inputs['Surface']);return m,t,b
def _snow_mat():
    m,t,b=_nodes('雪窝');I=b.inputs;I['Base Color'].default_value=(.90,.925,.95,1);I['Roughness'].default_value=.55;I['Subsurface Weight'].default_value=1.;I['Subsurface Radius'].default_value=(.8,.95,1.1);I['Subsurface Scale'].default_value=.0022;I['Specular IOR Level'].default_value=.35
    tc=t.nodes.new('ShaderNodeTexCoord');h=None
    for sc,d in((1500,.00016),(420,.0004)):
        n=t.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=sc;n.inputs['Detail'].default_value=4;t.links.new(tc.outputs['Object'],n.inputs['Vector']);bp=t.nodes.new('ShaderNodeBump');bp.inputs['Distance'].default_value=d;bp.inputs['Strength'].default_value=.8;t.links.new(n.outputs[0],bp.inputs['Height'])
        if h:t.links.new(h,bp.inputs['Normal'])
        h=bp.outputs[0]
    t.links.new(h,I['Normal']);return m
def _ice_mat():m,t,b=_nodes('雪粒');I=b.inputs;I['Base Color'].default_value=(.96,.98,1,1);I['Roughness'].default_value=.12;I['IOR'].default_value=1.31;I['Transmission Weight'].default_value=.22;I['Subsurface Weight'].default_value=.8;I['Subsurface Scale'].default_value=.0006;return m
def _water_mat():m,t,b=_nodes('融水');I=b.inputs;I['Base Color'].default_value=(1,1,1,1);I['Roughness'].default_value=0;I['IOR'].default_value=1.333;I['Transmission Weight'].default_value=1.;return m
def _mesh(name,V,F,mat,smooth=True,parent=None):
    V=np.asarray(V,np.float32);F=np.asarray(F,np.int32);k=F.shape[1];me=D.meshes.new(name);me.vertices.add(len(V));me.vertices.foreach_set('co',V.ravel());me.loops.add(F.size);me.loops.foreach_set('vertex_index',F.ravel());me.polygons.add(len(F));me.polygons.foreach_set('loop_start',np.arange(0,F.size,k,dtype=np.int32));me.polygons.foreach_set('loop_total',np.full(len(F),k,np.int32))
    if smooth:me.polygons.foreach_set('use_smooth',np.ones(len(F),bool))
    me.update(calc_edges=True);me.validate();me.materials.append(mat);o=D.objects.new(name,me);_col().objects.link(o)
    if parent:o.parent=parent
    return o
_OC=np.array([(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)],float);_OF=np.array([(0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5)])
def _sub(V,F):
    V=list(map(tuple,V));e={}
    def m(a,b):
        k=(min(a,b),max(a,b))
        if k not in e:e[k]=len(V);V.append(tuple((np.array(V[a])+V[b])/np.linalg.norm(np.array(V[a])+V[b])))
        return e[k]
    G=[]
    for a,b,c in F:x,y,z=m(a,b),m(b,c),m(c,a);G+=[(a,x,z),(x,b,y),(z,y,c),(x,y,z)]
    return np.array(V),np.array(G)
def _grains(name,P,r,q,mat,parent,smooth=True,squash=(.55,1.1)):
    B,F=_sub(_OC,_OF);n=len(P);V=B[None]*(1+q.normal(0,.22,(n,len(B),1)))*np.stack([q.uniform(*squash,n),q.uniform(*squash,n),q.uniform(*squash,n)],-1)[:,None];A=np.linalg.qr(q.normal(size=(n,3,3)))[0];V=np.einsum('nij,nkj->nki',A,V)*np.asarray(r)[:,None,None]+np.asarray(P)[:,None]
    return _mesh(name,V.reshape(-1,3),(F[None]+np.arange(n)[:,None,None]*len(B)).reshape(-1,3),mat,smooth,parent)
def _beads(name,P,N,r,q,mat,parent,flat=.62):
    """render script"""
    a=np.arange(22)/22*6.283;V=[];F=[];cs=((.0,1.),(.42,.93),(.70,.76),(.88,.52),(.97,.27),(1.0,.05),(.97,-.12))
    for p,n,r0 in zip(P,N,r):
        n=Vector(n).normalized();u=n.orthogonal().normalized();w=n.cross(u);u,w,n=map(np.array,(u,w,n));ph=q.uniform(0,6.28,3);ed=1+(.10*np.sin(2*a+ph[0])+.06*np.sin(3*a+ph[1]))*min(1,r0/.0006);o=len(V)
        V.append(p+n*r0*flat)
        for c,h in cs[1:]:V+=list(p+r0*c*ed[:,None]*(np.cos(a)[:,None]*u+np.sin(a)[:,None]*w)+n*r0*flat*h)
        F+=[(o,o+1+i,o+1+(i+1)%22,o+1+(i+1)%22) for i in range(0)]
        for i in range(22):
            j=(i+1)%22;F.append((o,o+1+i,o+1+j))
            for k in range(len(cs)-2):x=o+1+22*k;F+=[(x+i,x+22+i,x+22+j),(x+i,x+22+j,x+j)]
    return _mesh(name,V,F,mat,True,parent)
def snow_nest(root,TB,seed=2108,depth=.0042,size=(.150,.125),step=.00035):
    """render script"""
    q=np.random.default_rng(seed);M=root.matrix_world;yaw=M.to_euler().z;c,s=math.cos(yaw),math.sin(yaw);o=M.translation;nx,ny=int(size[0]/step),int(size[1]/step);cx=.010
    lx,ly=np.meshgrid(cx+(np.arange(nx)/(nx-1)-.5)*size[0],(np.arange(ny)/(ny-1)-.5)*size[1],indexing='ij');P2=np.stack([lx,ly],-1);wx=o.x+lx*c-ly*s;wy=o.y+lx*s+ly*c
    k=8;gx,gy=np.arange(0,nx+k,k).clip(max=nx-1),np.arange(0,ny+k,k).clip(max=ny-1);gx,gy=np.unique(gx),np.unique(gy);Z=np.array([[_top(TB,wx[i,j],wy[i,j]) for j in gy] for i in gx]);Z=np.where(Z<o.z-.02,o.z-.02,Z)
    base=np.stack([np.interp(np.arange(nx),gx,Z[:,j]) for j in range(len(gy))],1);base=np.stack([np.interp(np.arange(ny),gy,base[i]) for i in range(nx)],0)-o.z

    dx=np.maximum(np.abs(lx)-.0228,0);dr=np.hypot(dx,np.maximum(np.abs(ly)-.0068,0));f=_fbm(P2,q,17,5);f2=_fbm(P2,q,150,4)
    ed=.025+.011*f+.010*np.cos(np.arctan2(ly,lx-cx)-2.4);t=depth*np.clip(1.05+.42*f,.25,1.9)*_ss(ed+.013,ed-.012,dr)*(1+.13*f2)*_ss(size[0]/2,size[0]/2-.012,np.abs(lx-cx))*_ss(size[1]/2,size[1]/2-.012,np.abs(ly))-.0004
    t+=.0022*np.exp(-((dr-.0042)/.0032)**2)*_ss(-.8,.7,_fbm(P2,q,45,2))
    t=(t+.0004)*(1-.62*np.exp(-(np.hypot(lx-.033,ly-.007)/.013)**2))-.0004
    under=np.where(np.abs(lx)<.0236,R0-np.sqrt(np.maximum(R0**2-ly**2,0))-.00012,9);under=np.where(np.abs(ly)>R0+.0002,9,under)
    gap=.00045*np.clip(1+.8*_fbm(P2,q,120,3),.1,2.2);near=under-gap*_ss(.0002,.003,under)
    h=np.minimum(base+t,near);h=np.where(t<=0,base-.0006,h);V=np.stack([lx,ly,h],-1);i=np.arange(nx-1)[:,None];j=np.arange(ny-1)[None];F=np.stack([i*ny+j,(i+1)*ny+j,(i+1)*ny+j+1,i*ny+j+1],-1).reshape(-1,4);on=(t>-.0002).reshape(-1);F=F[on[F].any(1)]

    snow=_mesh('mints_雪窝',V.reshape(-1,3),F,_snow_mat(),True,root);ice=_ice_mat();wat=_water_mat();out=[snow]
    def on_snow(n,w):p=np.clip(w,0,None).ravel();return q.choice(p.size,n,p=p/p.sum())
    H=h.ravel();LX,LY=lx.ravel(),ly.ravel();free=(near-h).ravel()>.0004;w=((t>0)*(1.1+.7*f2)).ravel()*free
    n=9000;k=on_snow(n,w);r=.00016+.00050*q.random(n)**2.6;P=np.stack([LX[k]+q.normal(0,step,n),LY[k]+q.normal(0,step,n),H[k]+r*.35],-1);out.append(_grains('mints_雪粒',P,r,q,snow.data.materials[0],root,squash=(.6,1.15)))
    edge=np.exp(-((dr-.0016)/.0016)**2).ravel()*free+.12*((t>-.001)&(t<.0008)).ravel();n=1500;k=on_snow(n,edge*((t>-.001).ravel()));r=.00018+.00062*q.random(n)**2.4;P=np.stack([LX[k],LY[k],H[k]+r*.4],-1);out.append(_grains('mints_冰粒',P,r,q,ice,root,squash=(.7,1.1)))

    n=900;a=q.uniform(0,6.283,n);rr=.030+np.abs(q.normal(0,.030,n));x,y=cx+rr*np.cos(a)*1.15,rr*np.sin(a);z=np.array([_top(TB,o.x+u*c-v*s,o.y+u*s+v*c) for u,v in zip(x,y)])-o.z;ok=np.abs(z)<.012;r=.00015+.0008*q.random(n)**3.2;out.append(_grains('mints_散雪',np.stack([x,y,z+r*.3],-1)[ok],r[ok],q,snow.data.materials[0],root))
    bare=lambda x,y:t[np.clip(((x-cx)/size[0]+.5)*(nx-1),0,nx-1).astype(int),np.clip((y/size[1]+.5)*(ny-1),0,ny-1).astype(int)]<-.0002
    n=130;a=q.uniform(0,6.283,n);rr=.034+np.abs(q.normal(0,.016,n));x,y=cx+rr*np.cos(a)*1.1,rr*np.sin(a);z=np.array([_top(TB,o.x+u*c-v*s,o.y+u*s+v*c) for u,v in zip(x,y)])-o.z;ok=(np.abs(z)<.010)&bare(x,y);r=.0004+.0015*q.random(n)**2.;out.append(_beads('mints_石上水珠',np.stack([x,y,z],-1)[ok],np.tile((0,0,1.),(ok.sum(),1)),r[ok],q,wat,root,.36))
    return out
def _dew(root,seed=2109,n=150,frost=170):
    """render script"""
    q=np.random.default_rng(seed);P=[];N=[];K=[]
    for nm,share in(('锡纸口',.62),('标签',.38)):
        o=part(root,nm);me=o.data;m=len(me.polygons);ce=np.empty(m*3,np.float32);no=np.empty(m*3,np.float32);ar=np.empty(m,np.float32);me.polygons.foreach_get('center',ce);me.polygons.foreach_get('normal',no);me.polygons.foreach_get('area',ar);ce=ce.reshape(-1,3)+np.float32(o.location);no=no.reshape(-1,3)
        vis=(ce[:,2]>.0045)&(np.hypot(ce[:,1],ce[:,2]-R0)>.0080)&(((ce[:,1:]-(0,R0))*no[:,1:]).sum(1)>0)&(ce[:,0]<.029);w=ar*vis*np.where(no[:,2]>0,.4+no[:,2],.22)*(ce[:,0]>(.0145 if nm=='锡纸口' else -9))
        k=q.choice(m,int((n+frost)*share),p=w/w.sum());P.append(ce[k]);N.append(no[k])
    P=np.concatenate(P);N=np.concatenate(N);i=q.permutation(len(P));P,N=P[i],N[i];r=.00013+.00075*q.random(n)**3.;up=(N[n:,2]>.25);r2=.00014+.00036*q.random(len(P)-n)**2
    a=_beads('mints_水珠',P[:n],N[:n],r,q,D.materials['LOOK_薄荷糖_融水'],root,.66);b=_grains('mints_落雪',(P[n:]+N[n:]*r2[:,None]*.4)[up],r2[up],q,D.materials['LOOK_薄荷糖_雪粒'],root);return [a,b]
def roll_on_stone(loc=None,rot=None,seed=2108,nest=True,surfaces=('主碑_碑身','碑顶雪_拂开')):
    """render script"""
    e=D.objects.get('接口_薄荷糖');C.view_layer.update()
    if loc is None:loc=e.matrix_world.translation if e else (0,0,0)
    if rot is None:rot=e.matrix_world.to_euler().z if e else .35
    for o in D.objects:
        if o.name in('糖_纸卷','糖_锡纸口','糖_小尾巴','糖_底'):o.hide_render=o.hide_viewport=True
    root=make((loc[0],loc[1],0),rot);TB=[_bvh(n) for n in surfaces if n in D.objects];c,s=math.cos(root.rotation_euler.z),math.sin(root.rotation_euler.z)
    z=[_top(TB,loc[0]+x*c-y*s,loc[1]+x*s+y*c) for x in np.linspace(-.023,.024,24) for y in(-.0015,0,.0015)];root.location.z=max(z)+.0008;C.view_layer.update()
    if nest:snow_nest(root,TB,seed);_dew(root,seed+1)
    return root
