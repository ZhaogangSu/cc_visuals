"""render script"""
import bpy,bmesh,math,random,sys,os,traceback
import numpy as np
from mathutils import Vector as V,Matrix,Euler,noise as N3
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
D=bpy.data;S=bpy.context.scene;PI=math.pi;up=bpy.context.view_layer.update;ONLY=None
PH=os.environ.get('PH','/tmp/claude-0/s/901010009134/scratchpad/n22/det/ph')
def link(o,par=None): C.objects.link(o);o.parent=par;return o
def mesh(n,vs,fs,m,smooth=True,par=None):
    me=D.meshes.new(n);me.from_pydata([tuple(v) for v in vs],[],fs)
    for q in (m if isinstance(m,list) else [m]): me.materials.append(q)
    if smooth and fs: me.shade_smooth()
    return link(D.objects.new(n,me),par)
def emp(n,loc=(0,0,0),rz=0,par=None): o=link(D.objects.new(n,None),par);o.empty_display_size=.05;o.location=loc;o.rotation_euler[2]=rz;return o
def M(n,rgb,r=.5,me=0,**k):
    m=D.materials.new(n);m.use_nodes=True;p=m.node_tree.nodes['Principled BSDF'];p.inputs['Base Color'].default_value=(*rgb,1);p.inputs['Roughness'].default_value=r;p.inputs['Metallic'].default_value=me
    for a,b in k.items(): p.inputs[a.replace('_',' ')].default_value=b
    return m
class NT:
    def __init__(s,m): s.t=m.node_tree;s.p=next((n for n in s.t.nodes if n.type=='BSDF_PRINCIPLED'),None)
    def n(s,typ,**k):
        q=s.t.nodes.new(typ)
        for a,b in k.items(): setattr(q,a,b)
        return q
    def set(s,q,i,v):
        if v is None: return
        if isinstance(v,bpy.types.NodeSocket): s.t.links.new(v,q.inputs[i])
        else: q.inputs[i].default_value=v
    def m(s,op,a,b=None,c=None,cl=False):
        q=s.n('ShaderNodeMath',operation=op,use_clamp=cl)
        for i,v in enumerate((a,b,c)): s.set(q,i,v)
        return q.outputs[0]
    def noise(s,vec,sc,det=4,rough=.55,dist=0,out=0):
        q=s.n('ShaderNodeTexNoise');s.set(q,'Vector',vec);q.inputs['Scale'].default_value=sc;q.inputs['Detail'].default_value=det;q.inputs['Roughness'].default_value=rough;q.inputs['Distortion'].default_value=dist;return q.outputs[out]
    def edge(s,vec,sc,rnd=1.): q=s.n('ShaderNodeTexVoronoi',feature='DISTANCE_TO_EDGE');s.set(q,0,vec);q.inputs['Scale'].default_value=sc;q.inputs['Randomness'].default_value=rnd;return q.outputs[0]
    def map(s,v,a,b,c=0.,d=1.,sm=True):
        q=s.n('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP' if sm else 'LINEAR')
        for i,x in enumerate((v,a,b,c,d)): s.set(q,i,x)
        return q.outputs[0]
    def mix(s,f,a,b,bt='MIX'):
        q=s.n('ShaderNodeMix',data_type='RGBA',blend_type=bt);s.set(q,0,f);s.set(q,6,a if isinstance(a,bpy.types.NodeSocket) else (*a,1));s.set(q,7,b if isinstance(b,bpy.types.NodeSocket) else (*b,1));return q.outputs[2]
    def crd(s,k='Object'): return s.n('ShaderNodeTexCoord').outputs[k]
    def geo(s,k): return s.n('ShaderNodeNewGeometry').outputs[k]
    def scale(s,v,xyz,rot=(0,0,0)): q=s.n('ShaderNodeMapping');s.set(q,0,v);q.inputs['Scale'].default_value=xyz;q.inputs['Rotation'].default_value=rot;return q.outputs[0]
    def get(s,k):
        i=s.p.inputs[k];return i.links[0].from_socket if i.is_linked else (tuple(i.default_value)[:3] if hasattr(i.default_value,'__len__') else i.default_value)
    def put(s,k,v): s.set(s.p,k,v)
    def bump(s,h,dist,st=1.):
        q=s.n('ShaderNodeBump');q.inputs['Distance'].default_value=dist;q.inputs['Strength'].default_value=st;s.set(q,'Height',h);i=s.p.inputs['Normal']
        if i.is_linked: s.t.links.new(i.links[0].from_socket,q.inputs['Normal'])
        s.t.links.new(q.outputs[0],i)
    def xyz(s,v): q=s.n('ShaderNodeSeparateXYZ');s.set(q,0,v);return q.outputs
    def attr(s,name): q=s.n('ShaderNodeAttribute');q.attribute_name=name;return q.outputs['Fac']
    def val(s,name,v): q=s.n('ShaderNodeValue');q.name=q.label=name;q.outputs[0].default_value=v;return q.outputs[0]
def vcol(o,name,vals): o.data.attributes.new(name,'FLOAT','POINT').data.foreach_set('value',np.asarray(vals,np.float32))
def try_(f):
    if ONLY and f.__name__ not in ONLY: return
    try: f();print('## 好',f.__name__,flush=True)
    except Exception: print('## 坏',f.__name__);traceback.print_exc()
def bvh(o):
    dg=bpy.context.evaluated_depsgraph_get();e=o.evaluated_get(dg);me=e.to_mesh();mw=o.matrix_world;b=BVHTree.FromPolygons([mw@v.co for v in me.vertices],[tuple(p.vertices) for p in me.polygons]);e.to_mesh_clear();return b
def rug_h(x,y): x-=.25;y+=.95;return .018+.0035*N3.noise(V((x*2.2,y*2.2,2)))+.012*max(0,N3.noise(V((x*.9,y*.9,8)))-.35)+.0005
def drop_z(x,y,z0): up();h=S.ray_cast(bpy.context.evaluated_depsgraph_get(),V((x,y,z0)),V((0,0,-1)));return h[1].z if h[0] else None
def tube(vs,fs,P,r,n=8,cap=True):
    P=[V(p) for p in P];i0=len(vs);k=len(P);r=r if isinstance(r,(list,tuple)) else [r]*k;T=[(P[min(i+1,k-1)]-P[max(i-1,0)]).normalized() for i in range(k)];nn=T[0].orthogonal().normalized()
    for i in range(k):
        nn=(nn-T[i]*nn.dot(T[i])).normalized();bb=T[i].cross(nn);vs.extend(P[i]+(nn*math.cos(2*PI*j/n)+bb*math.sin(2*PI*j/n))*r[i] for j in range(n))
    fs+=[(i0+i*n+j,i0+i*n+(j+1)%n,i0+(i+1)*n+(j+1)%n,i0+(i+1)*n+j) for i in range(k-1) for j in range(n)]
    if cap: fs+=[tuple(i0+j for j in range(n))[::-1],tuple(i0+(k-1)*n+j for j in range(n))]
def ip(x,ks):
    xs=[k[0] for k in ks];ys=[k[1] for k in ks]
    if x<=xs[0]: return ys[0]
    if x>=xs[-1]: return ys[-1]
    i=max(j for j in range(len(xs)) if xs[j]<=x);i=min(i,len(xs)-2);h=xs[i+1]-xs[i];t=(x-xs[i])/h
    d=lambda j:(ys[min(j+1,len(ys)-1)]-ys[max(j-1,0)])/(xs[min(j+1,len(xs)-1)]-xs[max(j-1,0)])
    return ys[i]*(2*t**3-3*t*t+1)+d(i)*h*(t**3-2*t*t+t)+ys[i+1]*(3*t*t-2*t**3)+d(i+1)*h*(t**3-t*t)
def srf(n,m,off=0): return [(off+i*m+j,off+(i+1)*m+j,off+(i+1)*m+j+1,off+i*m+j+1) for i in range(n-1) for j in range(m-1)]
g2=lambda a,b:math.exp(-(a*a+b*b))
def crumple(seed,mat_,loc,R0=.031,size=(.184,.267),soft=False,name='d22_纸团'):
    g=random.Random(seed);b=bmesh.new();nx,ny=14,20;uv=b.loops.layers.uv.new();W,H=size;vs=[[b.verts.new(((i/nx-.5)*W,(j/ny-.5)*H,0)) for i in range(nx+1)] for j in range(ny+1)]
    for j in range(ny):
        for i in range(nx):
            fc=b.faces.new((vs[j][i],vs[j][i+1],vs[j+1][i+1],vs[j+1][i]))
            for l,(a,d) in zip(fc.loops,((i,j),(i+1,j),(i+1,j+1),(i,j+1))): l[uv].uv=(a/nx,d/ny)
    def fold(n,d,ang):
        bmesh.ops.bisect_plane(b,geom=b.verts[:]+b.edges[:]+b.faces[:],dist=1e-5,plane_co=n*d,plane_no=n)
        for v in b.verts:
            s=v.co.dot(n)-d
            if s>1e-6: v.co-=n*(2*s)*ang
    for k in range(46):
        n=V((g.gauss(0,1),g.gauss(0,1),g.gauss(0,.55 if k<16 else 1))).normalized();ext=max(v.co.dot(n) for v in b.verts);d=R0*g.uniform(.84,1.18) if k>15 else max(R0*g.uniform(.8,1.15),ext*g.uniform(.35,.7))
        if ext>d*1.01:
            if len(b.verts)<5200: fold(n,d,g.uniform(.70 if soft else .74,.92 if soft else 1.))
            else:
                for v in b.verts:
                    s=v.co.dot(n)-d
                    if s>0: v.co-=n*2*s
        if k<16:
            for v in b.verts: v.co+=N3.noise_vector(v.co*28+V((k*3,seed,0)))*(.0052 if soft else .0035)
    for v in b.verts: v.co+=N3.noise_vector(v.co*60+V((seed,0,0)))*(.0032 if soft else .0022)
    if soft:
        L_=b.loops.layers.uv.active;c0=[(0,0),(1,0),(1,1),(0,1)][seed%4]
        for v in b.verts:
            if v.link_loops:
                q=v.link_loops[0][L_].uv;d=math.hypot(q.x-c0[0],q.y-c0[1])
                if d<.30: v.co+=(v.co.normalized()+V((0,0,.25)))*R0*.95*(1-d/.30)**1.3
        for _ in range(1): bmesh.ops.smooth_vert(b,verts=b.verts[:],factor=.35,use_axis_x=True,use_axis_y=True,use_axis_z=True)
    me=D.meshes.new(name);b.to_mesh(me);b.free();me.transform(Euler((g.uniform(0,6),g.uniform(0,6),0)).to_matrix().to_4x4());me.materials.append(mat_);cx=sum((v.co for v in me.vertices),V())/len(me.vertices);z=min(v.co.z for v in me.vertices);me.transform(Matrix.Translation((-cx.x,-cx.y,-z)))
    if soft:
        for v in me.vertices:
            if v.co.z<.007: v.co.z*=.35
    me.shade_smooth()
    if not soft: me.set_sharp_from_angle(angle=math.radians(24))
    o=link(D.objects.new(name,me));o.location=loc;s=o.modifiers.new('s','SOLIDIFY');s.thickness=.00024;s.offset=0;return o

_IMP={}
def ph(i):
    """render script"""
    if i in _IMP: return _IMP[i]
    b=set(D.objects);bpy.ops.import_scene.gltf(filepath=f'{PH}/{i}/{i}.gltf');new=[o for o in D.objects if o not in b];up();r={}
    for o in new:
        if o.type=='MESH': me=o.data.copy();me.transform(o.matrix_world.to_3x3().to_4x4());r[o.name.split('.')[0]]=me
    for o in new: D.objects.remove(o)
    for me in r.values():
        for m in me.materials:
            if not m.name.startswith('ph_'): m.name='ph_'+m.name
    _IMP[i]=r;return r
def tex(i,k,nc=True):
    f=next(f for f in sorted(os.listdir(f'{PH}/{i}/textures'),reverse=True) if k in f and f.endswith('.jpg'));im=D.images.load(f'{PH}/{i}/textures/{f}',check_existing=True);im.colorspace_settings.name='Non-Color' if nc else 'sRGB';return im
def boxt(t,im,sz,vec=None):
    q=t.n('ShaderNodeTexImage');q.image=im;q.projection='BOX';q.projection_blend=.25;t.set(q,0,t.scale(vec or t.crd(),(1/sz,)*3));return q.outputs[0]
def lum(t,c): g=t.n('ShaderNodeRGBToBW');t.set(g,0,c);return g.outputs[0]
def center(me):
    P=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',P);P=P.reshape(-1,3);c=(P.min(0)+P.max(0))/2;me.transform(Matrix.Translation((-c[0],-c[1],-P[:,2].min())));return me
def finish(name,out):
    """render script"""
    c=D.collections[name];keep=set(c.objects)
    for o in list(D.objects):
        if o not in keep: D.objects.remove(o)
    for q in list(D.collections):
        if q!=c: D.collections.remove(q)
    if c.name not in S.collection.children: S.collection.children.link(c)
    for w in list(D.worlds): D.worlds.remove(w)
    for _ in range(4): bpy.ops.outliner.orphans_purge(do_recursive=True)
    for i in D.images:
        if i.source=='FILE' and not i.packed_file and i.users: i.pack()
    dg=bpy.context.evaluated_depsgraph_get();n=0
    for o in c.objects:
        if o.type in('MESH','CURVE'):
            e=o.evaluated_get(dg);me=e.to_mesh();n+=len(me.polygons) if me else 0;e.to_mesh_clear()
    print('## 面数(算完修改器)',n,'物体',len(c.objects),'没打包',[i.name for i in D.images if i.source=='FILE' and not i.packed_file]);print('## 贴图',[(round(i.packed_file.size/1e6,1),i.name) for i in sorted((i for i in D.images if i.packed_file),key=lambda i:-i.packed_file.size)][:12])
    bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=out+'.tmp',compress=True,copy=True,relative_remap=False);os.replace(out+'.tmp',out);print('## MB',round(os.path.getsize(out)/1e6,1),flush=True)
