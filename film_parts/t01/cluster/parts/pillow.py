"""render script"""
import bpy, math, random, os
import numpy as np
from mathutils import Vector as V, Quaternion as Q, Matrix
A,B=.375,.25; NX,NY=104,70; HIT=9; TEAR=(-.42-.04,.42-.04); FILE=os.path.join(os.path.dirname(os.path.abspath(__file__)),'tex','pillow_sim.npz'); _D={}
def _load():
    if not _D: d=np.load(FILE); _D['P']=d['P'].astype(np.float32)/13000; _D['base']=d['base'].astype(np.float32)/13000
    return _D['P'],_D['base']
def _mat():
    m=bpy.data.materials.get('枕套缎条棉')
    if m: return m
    m=bpy.data.materials.new('枕套缎条棉'); m.use_nodes=True; nt=m.node_tree; A_=nt.nodes.new; L=nt.links.new; p=nt.nodes['Principled BSDF']; I=p.inputs; out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
    uv=A_('ShaderNodeUVMap'); uv.uv_map='UV'; sp=A_('ShaderNodeSeparateXYZ'); L(uv.outputs[0],sp.inputs[0])
    def M(op,a,b=None,c=None):
        n=A_('ShaderNodeMath'); n.operation=op
        for i,v in enumerate((a,b,c)):
            if v is None: continue
            if hasattr(v,'links'): L(v,n.inputs[i])
            else: n.inputs[i].default_value=v
        return n.outputs[0]

    st=M('SMOOTH_MIN',M('MAXIMUM',M('MULTIPLY',M('SINE',M('MULTIPLY',sp.outputs[1],628.3)),6),-1),1,.3); st=M('MULTIPLY_ADD',st,.5,.5)
    n1=A_('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value=7; n1.inputs['Detail'].default_value=5; L(uv.outputs[0],n1.inputs['Vector']); rp=A_('ShaderNodeValToRGB'); e=rp.color_ramp.elements; e[0].position=.32; e[0].color=(.76,.735,.69,1); e[1].position=.62; e[1].color=(.84,.825,.79,1); L(n1.outputs[0],rp.inputs[0]); L(rp.outputs[0],I['Base Color'])
    L(M('MULTIPLY_ADD',st,-.22,.74),I['Roughness']); I['Sheen Weight'].default_value=.35; I['Sheen Roughness'].default_value=.4; I['Subsurface Weight'].default_value=.18; I['Subsurface Radius'].default_value=(.006,.005,.004); I['Specular IOR Level'].default_value=.35

    wv=M('MULTIPLY',M('SINE',M('MULTIPLY',sp.outputs[0],7000)),M('SINE',M('MULTIPLY',sp.outputs[1],7000))); n2=A_('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value=85; n2.inputs['Detail'].default_value=6; n2.inputs['Roughness'].default_value=.62; L(uv.outputs[0],n2.inputs['Vector'])
    b1=A_('ShaderNodeBump'); b1.inputs['Strength'].default_value=.12; b1.inputs['Distance'].default_value=.0012; L(n2.outputs[0],b1.inputs['Height']); b2=A_('ShaderNodeBump'); b2.inputs['Strength'].default_value=.4; b2.inputs['Distance'].default_value=.00012; L(wv,b2.inputs['Height']); L(b1.outputs[0],b2.inputs['Normal']); L(b2.outputs[0],I['Normal'])
    tl=A_('ShaderNodeBsdfTranslucent'); tl.inputs[0].default_value=(.85,.76,.62,1); mx=A_('ShaderNodeMixShader'); mx.inputs[0].default_value=.22; L(b2.outputs[0],tl.inputs['Normal']); L(p.outputs[0],mx.inputs[1]); L(tl.outputs[0],mx.inputs[2]); L(mx.outputs[0],out.inputs[0]); return m

_per=[(i,0) for i in range(NX)]+[(NX,j) for j in range(NY)]+[(i,NY) for i in range(NX,0,-1)]+[(0,j) for j in range(NY,0,-1)]
_pi=np.array([a for a,b in _per]); _pj=np.array([b for a,b in _per]); NS=6
def _all(p):
    """render script"""
    c=p[0][_pi,_pj]; T=np.roll(c,-1,0)-np.roll(c,1,0); T/=np.linalg.norm(T,axis=1)[:,None]+1e-9; mid=p.reshape(-1,3).mean(0); o=c-mid; o-=(o*T).sum(1)[:,None]*T; o/=np.linalg.norm(o,axis=1)[:,None]+1e-9; up=np.cross(o,T); an=np.arange(NS)*2*math.pi/NS; r=.0015*(1+.12*np.sin(np.arange(len(c))*1.9))[:,None,None]
    tube=c[:,None]+o[:,None]*(.0008+r*np.cos(an)[None,:,None])+up[:,None]*(r*np.sin(an)[None,:,None]); return np.concatenate([p.reshape(-1,3),tube.reshape(-1,3)])
def _fill(p,g):
    """render script"""
    i=np.arange(5,NX-4,3); j=np.arange(4,NY-1,3); a=p[0][i][:,j]; b=p[1][i][:,j]; m=(a+b)/2; h=(a-b)/2; return np.concatenate([(m+h*.62).reshape(-1,3),(m-h*.62).reshape(-1,3)])+g,(len(i),len(j))
def _mesh(n,vs,fs,m,col,par,uv=None):
    me=bpy.data.meshes.new(n); me.from_pydata(vs.tolist(),[],fs); me.polygons.foreach_set('use_smooth',[True]*len(fs)); me.materials.append(m)
    if uv is not None: li=np.empty(len(me.loops),np.int32); me.loops.foreach_get('vertex_index',li); me.uv_layers.new(name='UV').data.foreach_set('uv',uv[li].astype(np.float32).ravel())
    o=bpy.data.objects.new(n,me); col.objects.link(o); o.parent=par; return o
def _flat(p):
    q=p.copy(); x,y,z=p[...,0],p[...,1],p[...,2]; e=np.clip(1-np.maximum(np.abs(x)/A,np.abs(y)/B),0,1); d=np.exp(-((x-.03)**2/.020+(y+.01)**2/.010)); f=np.minimum(1,e*5); q[...,0]*=1.02; q[...,1]*=1.03
    q[0,...,2]=z[0]*.66-.034*d[0]*f[0]; q[1,...,2]=np.maximum(z[1]*.62,-.045); return q
def build(seed=1,mat=None,**_):
    P,base=_load(); C=bpy.context.scene.collection; root=bpy.data.objects.new('枕头',None); C.objects.link(root); W=NY+1; K=(NX+1)*W; fs=[]
    for s in(0,1):
        for i in range(NX):
            for j in range(NY): q=(s*K+i*W+j,s*K+(i+1)*W+j,s*K+(i+1)*W+j+1,s*K+i*W+j+1); fs.append(q if s==0 else q[::-1])
    n=len(_per); fs+=[(2*K+q*NS+m,2*K+q*NS+(m+1)%NS,2*K+((q+1)%n)*NS+(m+1)%NS,2*K+((q+1)%n)*NS+m) for q in range(n) for m in range(NS)]
    x,y=np.meshgrid(np.linspace(0,2*A,NX+1),np.linspace(0,2*B,NY+1),indexing='ij'); u=np.stack([x,y],-1).reshape(-1,2); uv=np.concatenate([u,u+(1,0),np.stack([np.repeat(np.arange(n)*.007,NS),np.tile(np.arange(NS)*.0015,n)],-1)])
    o=_mesh('枕套',_all(base),fs,mat or _mat(),C,root,uv); d=o.modifiers.new('细分','SUBSURF'); d.levels=0; d.render_levels=1; o.shape_key_add(name='Basis'); k=o.shape_key_add(name='flat'); k.value=0; k.data.foreach_set('co',_all(_flat(base)).astype(np.float32).ravel()); root['body']=o; root['seed']=seed; return root
def throw(root,hit,at=(.41,1.47,.75),yaw=-1.22,fluff=70):
    P,base=_load(); N=len(P); rn=random.Random(root['seed']); g=np.random.default_rng(root['seed']); C=root.users_collection[0]; root.location=at; root.rotation_euler=(0,0,yaw); body=root['body']; f0=hit-HIT
    def keys(o,get):
        ks=[]
        if not o.data.shape_keys: o.shape_key_add(name='Basis')

        for k in range(N): b=o.shape_key_add(name='f%02d'%k); b.data.foreach_set('co',get(k).astype(np.float32).ravel()); ks.append(b)
        for k,b in enumerate(ks):
            pts=[(f0+k,1.0)]
            if k: pts.insert(0,(f0+k-1,0.0))
            if k<N-1: pts.append((f0+k+1,0.0))
            b.value=pts[0][1]
            for f,v in pts: b.value=v; b.keyframe_insert('value',frame=f)
        a=o.data.shape_keys.animation_data; fc=a.action.layers[0].strips[0].channelbag(a.action_slot).fcurves
        for c in fc:
            for kp in c.keyframe_points: kp.interpolation='LINEAR'
    keys(body,lambda k:_all(P[k]))
    dn=bpy.data.materials.get('绒芯') or bpy.data.materials.new('绒芯'); dn.use_nodes=True; I=dn.node_tree.nodes['Principled BSDF'].inputs; I['Base Color'].default_value=(.86,.83,.77,1); I['Roughness'].default_value=1; I['Sheen Weight'].default_value=.6; I['Subsurface Weight'].default_value=.4; I['Subsurface Radius'].default_value=(.02,.016,.012)
    g0=None; _,(a,b)=_fill(P[0],0); g0=g.normal(0,.0028,(2*a*b,3)); fs=[(s*a*b+i*b+j,s*a*b+(i+1)*b+j,s*a*b+(i+1)*b+j+1,s*a*b+i*b+j+1)[::1-2*s] for s in(0,1) for i in range(a-1) for j in range(b-1)]
    fl=_mesh('绒芯',_fill(P[0],g0)[0],fs,dn,C,root); keys(fl,lambda k:_fill(P[k],g0)[0]); fl.modifiers.new('细分','SUBSURF').render_levels=1
    vis=[(body,f0),(fl,hit)]
    import feather
    th=bpy.data.materials.get('线头') or bpy.data.materials.new('线头'); th.use_nodes=True; th.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.80,.77,.70,1); th.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.8
    def follow(o,i,s,k,off):
        p=P[:,0,i,NY]*(1-s)+P[:,1,i,NY]*s; q=P[:,0,i,NY-k]*(1-s)+P[:,1,i,NY-k]*s; loc=q+off; o.parent=root; F=list(range(hit,f0+N)); co=loc[HIT:]
        o.location=co[0]; o.keyframe_insert('location',frame=F[0]); ad=o.animation_data
        for c in ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves:
            kp=c.keyframe_points; kp.add(len(F)-1); kp.foreach_set('co',[z for f,v in zip(F,co[:,c.array_index]) for z in(f,v)]); kp.foreach_set('interpolation',[1]*len(F)); c.update()
        vis.append((o,hit))
    lo,hi=[(e+1)/2*NX for e in TEAR]
    for z in range(fluff):
        o=feather.build(rn.choice(('tuft','tuft','tuft','short','flat')),False,z%4,rn.uniform(.7,1.35)); o.rotation_euler=(rn.uniform(-1,1),rn.uniform(-.8,.8),1.57+rn.uniform(-.9,.9)); follow(o,int(rn.uniform(lo+3,hi-3)),rn.uniform(.15,.95),rn.choice((0,1,2,3,4)),np.array([rn.gauss(0,.004) for _ in range(3)]))
    for z in range(46):
        cu=bpy.data.curves.new('线头','CURVE'); cu.dimensions='3D'; cu.bevel_depth=.00016; cu.bevel_resolution=1; cu.materials.append(th); n=7; L=rn.uniform(.003,.012) if z>8 else rn.uniform(.015,.04); d=V((rn.gauss(0,.5),1,rn.gauss(0,.6))).normalized(); p=V(); sp=cu.splines.new('NURBS'); sp.points.add(n-1); sp.use_endpoint_u=True
        for k in range(n): sp.points[k].co=(*p,1); p=p+d*(L/n); d=(d+V((rn.gauss(0,.35),rn.gauss(0,.35),rn.gauss(0,.35)-.12))).normalized()
        o=bpy.data.objects.new('线头',cu); C.objects.link(o); follow(o,int(rn.uniform(lo,hi)),float(rn.random()<.5),0,np.zeros(3))
    for o,f in vis: o.hide_render=True; o.keyframe_insert('hide_render',frame=0); o.hide_render=False; o.keyframe_insert('hide_render',frame=f)
    X=base.reshape(-1,3); Xc=X-X.mean(0); W=Matrix.Translation(V(at))@Matrix.Rotation(yaw,4,'Z'); poses=[]
    for k in range(N):
        Y=P[k].reshape(-1,3); c=Y.mean(0); U,_,Vt=np.linalg.svd(Xc.T@(Y-c)); D=np.diag((1,1,np.sign(np.linalg.det(Vt.T@U.T)))); M=Matrix((Vt.T@D@U.T).tolist()); poses.append((W@V(c.tolist()),W.to_quaternion()@M.to_quaternion()))
    return lambda f:poses[max(0,min(N-1,int(round(f))-f0))]
