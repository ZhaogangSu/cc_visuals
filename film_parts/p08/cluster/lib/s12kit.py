"""render script"""
import bpy,math,numpy as np
from mathutils import Vector,Euler
D=bpy.data
def start(frames,exposure=None):
    S=bpy.context.scene;S.frame_start,S.frame_end=1,frames;S.render.fps=30;S.render.use_motion_blur=True;S.render.motion_blur_shutter=.5
    if exposure is not None:S.view_settings.exposure=exposure
    return S
def curves(o):
    """render script"""
    a=o.animation_data.action if o.animation_data else None
    return [] if not a else [c for l in a.layers for st in l.strips for b in st.channelbags for c in b.fcurves]
def interp(o,kind='LINEAR'):
    for c in curves(o):
        for k in c.keyframe_points:k.interpolation=kind
def _spline(F,P,f):
    """render script"""
    F=np.asarray(F,float);P=np.asarray(P,float);n=len(F)
    if n==1:return np.repeat(P,len(f),0)
    h=np.diff(F);d=np.diff(P,axis=0)/h[:,None];m=np.zeros_like(P);m[0],m[-1]=d[0],d[-1]
    for i in range(1,n-1):
        w1,w2=2*h[i]+h[i-1],h[i]+2*h[i-1];ok=d[i-1]*d[i]>0
        with np.errstate(divide='ignore',invalid='ignore'):v=(w1+w2)/(w1/d[i-1]+w2/d[i])
        m[i]=np.where(ok,v,0)
    i=np.clip(np.searchsorted(F,f,'right')-1,0,n-2);t=((f-F[i])/h[i])[:,None];H=h[i][:,None]
    return (2*t**3-3*t**2+1)*P[i]+(t**3-2*t**2+t)*H*m[i]+(-2*t**3+3*t**2)*P[i+1]+(t**3-t**2)*H*m[i+1]
def noise(n,seed,hz,fps=30):
    """render script"""
    r=np.random.default_rng(seed);k=int(n/fps*hz)+8;v=r.normal(0,1,k);x=np.arange(n)/fps*hz+2;i=x.astype(int);t=x-i;t=t*t*(3-2*t);y=v[i]*(1-t)+v[i+1]*t;return y/max(v.std(),1e-6)
def camera(frames,keys,shake=1.,fstop=2.8,seed=1,name='CAM',sensor=36):
    """render script"""
    n=frames;f=np.arange(1,n+1).astype(float);F=[k[0] for k in keys]
    p=_spline(F,[k[1] for k in keys],f);l=_spline(F,[k[2] for k in keys],f);mm=_spline(F,[[k[3]] for k in keys],f)[:,0];fo=_spline(F,[(k[4] if len(k)>4 and k[4] else k[2]) for k in keys],f)
    for a in range(3):p[:,a]+=shake*(.006*noise(n,seed+a,.5)+.002*noise(n,seed+10+a,2.2))
    rot=[shake*(.10*noise(n,seed+20+a,.6)+.05*noise(n,seed+30+a,2.6)+.012*noise(n,seed+40+a,7)) for a in range(3)]
    c=D.cameras.new(name);o=D.objects.new(name,c);S=bpy.context.scene;S.collection.objects.link(o);S.camera=o
    c.sensor_width=sensor;c.clip_start=.01;c.clip_end=500;c.dof.use_dof=True;c.dof.aperture_fstop=fstop;o.rotation_mode='QUATERNION';q0=None
    for i in range(n):
        P=Vector(p[i]);q=(Vector(l[i])-P).to_track_quat('-Z','Y');q=q@Euler([math.radians(r[i]) for r in rot]).to_quaternion()
        if q0 and q.dot(q0)<0:q.negate()
        q0=q.copy();o.location=P;o.rotation_quaternion=q;c.lens=float(mm[i]);c.dof.focus_distance=max(.03,(Vector(fo[i])-P).length)
        o.keyframe_insert('location',frame=i+1);o.keyframe_insert('rotation_quaternion',frame=i+1);c.keyframe_insert('lens',frame=i+1);c.keyframe_insert('dof.focus_distance',frame=i+1)
    interp(o);interp(c);return o
def key(o,path,keys,kind='BEZIER',index=-1):
    """render script"""
    for f,v in keys:
        if index>=0:getattr(o,path)[index]=v
        else:setattr(o,path,v)
        o.keyframe_insert(path,index=index,frame=f)
    for c in curves(o):
        if c.data_path==path and (index<0 or c.array_index==index):
            for k in c.keyframe_points:k.interpolation=kind
def vis(o,keys):
    """render script"""
    for f,v in keys:
        o.hide_render=not v;o.hide_viewport=not v;o.keyframe_insert('hide_render',frame=f);o.keyframe_insert('hide_viewport',frame=f)
def mat(name,color,rough=.5,metal=0,emit=0,emit_color=None,trans=0,coat=0,alpha=1):
    m=D.materials.get(name)
    if m:return m
    m=D.materials.new(name);m.use_nodes=True;p=m.node_tree.nodes['Principled BSDF'].inputs
    p['Base Color'].default_value=(*color,1);p['Roughness'].default_value=rough;p['Metallic'].default_value=metal;p['Transmission Weight'].default_value=trans;p['Coat Weight'].default_value=coat;p['Alpha'].default_value=alpha
    if emit:p['Emission Color'].default_value=(*(emit_color or color),1);p['Emission Strength'].default_value=emit
    return m
def mesh(name,verts,faces,m=None,smooth=False):
    me=D.meshes.new(name);me.from_pydata(verts,[],faces);me.update();o=D.objects.new(name,me);bpy.context.scene.collection.objects.link(o)
    if m:me.materials.append(m)
    if smooth:me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    return o
def steam(name,at,h=.16,r=.03,density=9,speed=.09,frames=600,seed=0,amount=None):
    """render script"""
    vs=[];n=14
    for z,k in((0,.7),(h*.35,.9),(h,1.6)):vs+=[(k*r*math.cos(2*math.pi*i/n),k*r*math.sin(2*math.pi*i/n),z) for i in range(n)]
    fs=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(2) for i in range(n)]+[tuple(range(n))[::-1],tuple(range(2*n,3*n))]
    m=D.materials.new(name);m.use_nodes=True;t=m.node_tree;t.nodes.clear();N=t.nodes.new;L=t.links.new
    out=N('ShaderNodeOutputMaterial');v=N('ShaderNodeVolumePrincipled');v.inputs['Color'].default_value=(.95,.97,1,1);v.inputs['Anisotropy'].default_value=.35;L(v.outputs[0],out.inputs['Volume'])
    tc=N('ShaderNodeTexCoord');mp=N('ShaderNodeMapping');mp.inputs['Scale'].default_value=(1,1,.45);L(tc.outputs['Object'],mp.inputs[0])
    no=N('ShaderNodeTexNoise');no.noise_dimensions='4D';no.inputs['Scale'].default_value=1.3/r;no.inputs['Detail'].default_value=2.5;no.inputs['Distortion'].default_value=1.2;L(mp.outputs[0],no.inputs['Vector'])
    def rng(src,a,b,c,d):
        x=N('ShaderNodeMapRange')
        for i,q in enumerate((a,b,c,d)):x.inputs[i+1].default_value=q
        L(src,x.inputs[0]);return x.outputs[0]
    se=N('ShaderNodeSeparateXYZ');L(tc.outputs['Object'],se.inputs[0]);cx=N('ShaderNodeCombineXYZ');L(se.outputs[0],cx.inputs[0]);L(se.outputs[1],cx.inputs[1]);ln=N('ShaderNodeVectorMath');ln.operation='LENGTH';L(cx.outputs[0],ln.inputs[0])
    def mul(a,b):
        x=N('ShaderNodeMath');x.operation='MULTIPLY';L(a,x.inputs[0])
        if isinstance(b,(int,float)):x.inputs[1].default_value=b
        else:L(b,x.inputs[1])
        return x
    g=mul(mul(mul(rng(no.outputs[0],.52,.75,0,1),rng(se.outputs[2],0,h,1,0)).outputs[0],rng(ln.outputs['Value'],r*.3,r*1.2,1,0)).outputs[0],density*4);g.name='AMOUNT';L(g.outputs[0],v.inputs['Density'])
    for f,q in((1,0),(frames,1)):
        mp.inputs['Location'].default_value=(0,0,-q*frames/30*speed*.45);mp.inputs['Location'].keyframe_insert('default_value',frame=f);no.inputs['W'].default_value=seed+q*frames/30*.35;no.inputs['W'].keyframe_insert('default_value',frame=f)
    for f,q in amount or ():g.inputs[1].default_value=density*4*q;g.inputs[1].keyframe_insert('default_value',frame=f)
    interp(t);o=mesh(name,vs,fs,m);o.location=at;o.visible_shadow=False;return o
def footprints(steps,frames_at,size=.29,fade=None,name='PRINT'):
    """render script"""
    out=[];L=size
    for i,((x,y,a,s),f) in enumerate(zip(steps,frames_at)):
        k=-1 if s=='L' else 1
        def shape(cy,l,w,n=18,bend=0):
            return [(w*math.sin(2*math.pi*j/n)*(1-.12*math.cos(2*math.pi*j/n))+bend*k*(.5+.5*math.cos(2*math.pi*j/n)),cy+l*math.cos(2*math.pi*j/n),0) for j in range(n)]
        vs=shape(L*.17,L*.31,L*.165,bend=-.01)+shape(-L*.36,L*.14,L*.12);fs=[tuple(range(18))[::-1],tuple(range(18,36))[::-1]]
        m=D.materials.new(f'{name}_{i}');m.use_nodes=True;t=m.node_tree;p=t.nodes['Principled BSDF'].inputs;p['Base Color'].default_value=(.035,.034,.032,1);p['Roughness'].default_value=.08;p['Coat Weight'].default_value=.5
        nz=t.nodes.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=60;nz.inputs['Detail'].default_value=4;mr=t.nodes.new('ShaderNodeMapRange');mr.inputs[1].default_value=.35;mr.inputs[2].default_value=.6;t.links.new(nz.outputs[0],mr.inputs[0])
        mm=t.nodes.new('ShaderNodeMath');mm.operation='MULTIPLY';t.links.new(mr.outputs[0],mm.inputs[0]);t.links.new(mm.outputs[0],p['Alpha'])
        K_=[(f-1,0),(f+2,.8)]+([(f+fade[0],.8*fade[1])] if fade else [])
        for fr,v in K_:mm.inputs[1].default_value=v;mm.inputs[1].keyframe_insert('default_value',frame=fr)
        o=mesh(f'{name}_{i:02d}',vs,fs,m);o.location=(x,y,.0025);o.rotation_euler.z=math.radians(a);out.append(o)
    return out
