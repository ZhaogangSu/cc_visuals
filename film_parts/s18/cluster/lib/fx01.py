"""render script"""
import bpy,math,os,random
from mathutils import Vector as V,Matrix,Euler
D=bpy.data;pi=math.pi
CL=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def O(n): return D.objects[n]
def smooth(x): x=max(0.,min(1.,x));return x*x*x*(x*(6*x-15)+10)
def lerp(a,b,t): return a+(b-a)*t
def init(frames,ev=None,look=None):
    S=bpy.context.scene;S.render.fps=30;S.render.fps_base=1;S.frame_start,S.frame_end=1,frames
    S.render.use_motion_blur=True;S.render.motion_blur_shutter=.5
    S.cycles.transparent_max_bounces=48
    if ev is not None:S.view_settings.exposure=ev
    if look:S.view_settings.look=look
    return S
def link(o,col='TAKE'):
    c=D.collections.get(col) or D.collections.new(col)
    if c.name not in bpy.context.scene.collection.children:bpy.context.scene.collection.children.link(c)
    c.objects.link(o);return o
def hide(*names,on=True):
    """render script"""
    for n in names:
        for c in D.collections:
            if c.name==n:c.hide_render=on
        for o in D.objects:
            if o.name==n or (n.endswith('*') and o.name.startswith(n[:-1])):o.hide_render=on
def fcurves(id):
    a=id.animation_data;r=[]
    if a and a.action:
        for l in a.action.layers:
            for s in l.strips:
                for b in s.channelbags:
                    if a.action_slot is None or b.slot_handle==a.action_slot.handle:r+=list(b.fcurves)
    return r
def linear(id):
    for f in fcurves(id):
        for k in f.keyframe_points:k.interpolation='LINEAR'
def key(id,path,pts,idx=-1,interp='BEZIER'):
    """render script"""
    for f,v in pts:
        if idx>=0:getattr(id,path)[idx]=v
        else:setattr(id,path,v)
        id.keyframe_insert(path,index=idx,frame=f)
    own=id.id_data;full=path if own==id else id.path_from_id(path)
    for c in fcurves(own):
        if c.data_path==full and (idx<0 or c.array_index==idx):
            for k in c.keyframe_points:k.interpolation=interp
def hermite(pts,f):
    """render script"""
    P=[(a,V(b) if hasattr(b,'__len__') else float(b)) for a,b in pts];n=len(P)
    if f<=P[0][0]:return P[0][1]
    if f>=P[-1][0]:return P[-1][1]
    i=max(k for k in range(n-1) if P[k][0]<=f)
    def tan(k):
        a,b=max(k-1,0),min(k+1,n-1);return (P[b][1]-P[a][1])/(P[b][0]-P[a][0])
    h=P[i+1][0]-P[i][0];t=(f-P[i][0])/h;a,b=P[i][1],P[i+1][1]
    return a*(2*t**3-3*t*t+1)+tan(i)*(h*(t**3-2*t*t+t))+b*(-2*t**3+3*t*t)+tan(i+1)*(h*(t**3-t*t))
def wob(t,s):
    """render script"""
    return (math.sin(t*1.7+s*3.1)+.6*math.sin(t*3.9+s*7.7)+.35*math.sin(t*7.3+s*1.9)+.15*math.sin(t*13.1+s*5.3))/2.1
def camera(frames,path,look,lens=35,focus=None,fstop=2.8,shake=1.,seed=1,roll=0,name='CAM'):
    """render script"""
    c=D.cameras.new(name);o=link(D.objects.new(name,c));bpy.context.scene.camera=o;c.sensor_width=36;c.clip_start=.02;c.clip_end=600
    o.rotation_mode='QUATERNION';c.dof.use_dof=focus is not None;c.dof.aperture_fstop=fstop;last=None
    g=lambda x,f:hermite(x,f) if isinstance(x,(list,tuple)) else x
    for f in range(0,frames+2):
        t=f/30;p=g(path,f)+V((wob(t,seed),wob(t,seed+1),wob(t,seed+2)))*.006*shake;d=g(look,f)-p
        q=d.to_track_quat('-Z','Y')@Euler((wob(t*.8,seed+3)*.0045*shake,wob(t*.8,seed+4)*.0045*shake,wob(t*.6,seed+5)*.006*shake+g(roll,f))).to_quaternion()
        if last and q.dot(last)<0:q.negate()
        last=q.copy();o.location=p;o.rotation_quaternion=q;o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_quaternion',frame=f)
        if isinstance(lens,(list,tuple)) or f==0:c.lens=g(lens,f);c.keyframe_insert('lens',frame=f)
        if focus is not None:c.dof.focus_distance=d.length if focus=='look' else g(focus,f);c.keyframe_insert('dof.focus_distance',frame=f)
    linear(o);linear(c);return o

def bsdf(m):return next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
def mat(name,base=(.8,.8,.8),rough=.5,metal=0,emit=None,strength=0,alpha=1,trans=0,ior=1.45):
    m=D.materials.new(name);m.use_nodes=True;i=bsdf(m).inputs
    i['Base Color'].default_value=(*base,1);i['Roughness'].default_value=rough;i['Metallic'].default_value=metal;i['Alpha'].default_value=alpha
    i['Transmission Weight'].default_value=trans;i['IOR'].default_value=ior
    if emit:i['Emission Color'].default_value=(*emit,1);i['Emission Strength'].default_value=strength
    return m

def snow(center,size,count=6000,fall=1.1,wind=(.35,.12),flake=.011,seed=3,avoid=None,start=0,glow=.0,name='SNOW'):
    """render script"""
    me=D.meshes.new(name);me.from_pydata([(0,0,0)],[],[]);sx,sy,sz=size;o=link(D.objects.new(name,me))
    ng=D.node_groups.new(name,'GeometryNodeTree');ng.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');ng.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    N=ng.nodes;L=ng.links
    def nd(t,**k):
        n=N.new(t)
        for a,b in k.items():setattr(n,a,b)
        return n
    def M(op,a,b=None,c=None):
        n=nd('ShaderNodeMath',operation=op)
        for i,x in enumerate((a,b,c)):
            if x is None:continue
            if isinstance(x,(int,float)):n.inputs[i].default_value=x
            else:L.new(x,n.inputs[i])
        return n.outputs[0]
    pts=nd('GeometryNodeMeshLine');pts.inputs['Count'].default_value=count;pts.inputs['Offset'].default_value=(0,0,0)
    idn=nd('GeometryNodeInputIndex').outputs[0]
    def rnd(s,lo=0.,hi=1.):
        n=nd('FunctionNodeRandomValue',data_type='FLOAT');fl=[x for x in n.inputs if x.type=='VALUE' and x.enabled];fl[0].default_value,fl[1].default_value=lo,hi
        L.new(idn,n.inputs['ID']);n.inputs['Seed'].default_value=seed*100+s;return next(x for x in n.outputs if x.enabled)
    t=nd('GeometryNodeInputSceneTime').outputs['Seconds'];v=rnd(3,.7,1.25);T=sz/fall
    ph=M('FRACT',M('ADD',rnd(2),M('DIVIDE',M('MULTIPLY',t,v),T)));age=M('MULTIPLY',M('SUBTRACT',ph,.5),T)
    sw=lambda s,a:M('MULTIPLY',M('SINE',M('ADD',M('MULTIPLY',t,rnd(s,.7,1.9)),rnd(s+1,0,6.28))),a)
    X=M('ADD',M('ADD',M('MULTIPLY',M('SUBTRACT',rnd(0),.5),sx),M('MULTIPLY',age,wind[0])),M('ADD',sw(10,.09),center[0]))
    Y=M('ADD',M('ADD',M('MULTIPLY',M('SUBTRACT',rnd(1),.5),sy),M('MULTIPLY',age,wind[1])),M('ADD',sw(12,.09),center[1]))
    Z=M('ADD',M('MULTIPLY',M('SUBTRACT',.5,ph),sz),center[2])
    fade=M('MAXIMUM',M('MINIMUM',M('MINIMUM',M('MULTIPLY',ph,14),M('MULTIPLY',M('SUBTRACT',1,ph),30)),1),0)
    if start:fade=M('MULTIPLY',fade,M('MINIMUM',M('MAXIMUM',M('MULTIPLY',M('SUBTRACT',t,M('ADD',rnd(20,0,2.5),start/30)),2),0),1))
    for a in ([] if not avoid else [avoid] if isinstance(avoid[0],(int,float)) else avoid):
        ins=M('MULTIPLY',M('MULTIPLY',M('GREATER_THAN',X,a[0]),M('LESS_THAN',X,a[1])),M('MULTIPLY',M('MULTIPLY',M('GREATER_THAN',Y,a[2]),M('LESS_THAN',Y,a[3])),M('LESS_THAN',Z,a[4])))
        fade=M('MULTIPLY',fade,M('SUBTRACT',1,ins))
    pos=nd('ShaderNodeCombineXYZ')
    for i,q in enumerate((X,Y,Z)):L.new(q,pos.inputs[i])
    sp=nd('GeometryNodeSetPosition');L.new(pts.outputs[0],sp.inputs['Geometry']);L.new(pos.outputs[0],sp.inputs['Position'])
    ico=nd('GeometryNodeMeshIcoSphere');ico.inputs['Radius'].default_value=flake;ico.inputs['Subdivisions'].default_value=1
    tr=nd('GeometryNodeTransform');L.new(ico.outputs[0],tr.inputs['Geometry']);tr.inputs['Scale'].default_value=(1,.75,.35)
    sm=nd('GeometryNodeSetMaterial');L.new(tr.outputs[0],sm.inputs['Geometry']);sm.inputs['Material'].default_value=mat(name,(.92,.94,1),.6,emit=(.8,.88,1),strength=glow)
    rot=nd('ShaderNodeCombineXYZ')
    for i in range(3):L.new(M('ADD',rnd(30+i,0,6.28),M('MULTIPLY',t,rnd(40+i,-2.5,2.5))),rot.inputs[i])
    ip=nd('GeometryNodeInstanceOnPoints');L.new(sp.outputs[0],ip.inputs['Points']);L.new(sm.outputs[0],ip.inputs['Instance']);L.new(rot.outputs[0],ip.inputs['Rotation']);L.new(M('MULTIPLY',fade,rnd(4,.5,1.5)),ip.inputs['Scale'])
    out=nd('NodeGroupOutput');L.new(ip.outputs[0],out.inputs[0]);o.modifiers.new('snow','NODES').node_group=ng;return o

def steam(loc,frames,direction=(0,0,1),speed=.5,rise=.25,size=(.05,.5),life=60,rate=6,density=.4,color=(1,1,1),seed=1,start=1,end=None,glow=0,name='STEAM'):
    """render script"""
    cam=bpy.context.scene.camera;end=end or frames;r=random.Random(seed);m=D.materials.new(name);m.use_nodes=True;nt=m.node_tree;N=nt.nodes;L=nt.links;N.clear()
    def nd(t,**k):
        n=N.new(t)
        for a,b in k.items():setattr(n,a,b)
        return n
    tc=nd('ShaderNodeTexCoord');oi=nd('ShaderNodeObjectInfo');no=nd('ShaderNodeTexNoise',noise_dimensions='4D')
    for k,v in(('Scale',2.2),('Detail',5),('Roughness',.6),('Distortion',.6)):no.inputs[k].default_value=v
    L.new(tc.outputs['Object'],no.inputs['Vector']);w=nd('ShaderNodeMath',operation='MULTIPLY_ADD');L.new(oi.outputs['Random'],w.inputs[0]);w.inputs[1].default_value=40;L.new(w.outputs[0],no.inputs['W'])
    key(w.inputs[2],'default_value',[(0,0),(frames+1,(frames+1)/45)],interp='LINEAR')
    ln=nd('ShaderNodeVectorMath',operation='LENGTH');L.new(tc.outputs['Object'],ln.inputs[0])
    a=nd('ShaderNodeMapRange',interpolation_type='SMOOTHERSTEP');L.new(ln.outputs['Value'],a.inputs[0]);a.inputs[1].default_value=1;a.inputs[2].default_value=0
    b=nd('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP');L.new(no.outputs[0],b.inputs[0]);b.inputs[1].default_value=.36;b.inputs[2].default_value=.72
    x=nd('ShaderNodeMath',operation='MULTIPLY');L.new(a.outputs[0],x.inputs[0]);L.new(b.outputs[0],x.inputs[1]);y=nd('ShaderNodeMath',operation='MULTIPLY');L.new(x.outputs[0],y.inputs[0]);L.new(oi.outputs['Alpha'],y.inputs[1])
    df=nd('ShaderNodeBsdfDiffuse');tl=nd('ShaderNodeBsdfTranslucent');df.inputs[0].default_value=tl.inputs[0].default_value=(*color,1)
    ad=nd('ShaderNodeMixShader');L.new(df.outputs[0],ad.inputs[1]);L.new(tl.outputs[0],ad.inputs[2]);s=ad.outputs[0]
    if glow:
        em=nd('ShaderNodeEmission');em.inputs[0].default_value=(*color,1);em.inputs[1].default_value=glow;q=nd('ShaderNodeAddShader');L.new(s,q.inputs[0]);L.new(em.outputs[0],q.inputs[1]);s=q.outputs[0]
    tp=nd('ShaderNodeBsdfTransparent');mx=nd('ShaderNodeMixShader');L.new(y.outputs[0],mx.inputs[0]);L.new(tp.outputs[0],mx.inputs[1]);L.new(s,mx.inputs[2]);out=nd('ShaderNodeOutputMaterial');L.new(mx.outputs[0],out.inputs[0])
    me=D.meshes.new(name);me.from_pydata([(-1,-1,0),(1,-1,0),(1,1,0),(-1,1,0)],[],[(0,1,2,3)]);me.materials.append(m);d=V(direction).normalized();obs=[]
    g=(lambda f:hermite(loc,f)) if hasattr(loc[0],'__len__') else (lambda f:V(loc))
    for i,f0 in enumerate(range(start-life if start<=1 else start,end,rate)):
        o=link(D.objects.new(f'{name}_{i:03d}',me));o.visible_shadow=False;o.visible_diffuse=False
        dv=V((r.gauss(0,1),r.gauss(0,1),r.gauss(0,1)))*.13;sd=r.uniform(-.4,.4);z=r.uniform(0,6.3)
        q=o.constraints.new('TRACK_TO');q.target=cam;q.track_axis='TRACK_Z';q.up_axis='UP_Y'
        for k in range(11):
            f=f0+life*k/10;t=k/10;T=life*t/30
            p=g(f0)+(d+dv)*speed*(1-math.exp(-1.6*T))/1.6+V((wob(T*.7+z,seed)*.12*size[1]*t,wob(T*.7+z,seed+4)*.12*size[1]*t,rise*T))
            sz=lerp(size[0],size[1],t**.65)*(1+sd*.3);o.location=p;o.scale=(sz,sz,sz);o.color=(1,1,1,density*min(1,t*7)*(1-t)**1.6)
            for pth in('location','scale','color'):o.keyframe_insert(pth,frame=f)
        linear(o)
        for hv,hf in((True,f0-1),(False,f0),(True,f0+life)):o.hide_render=hv;o.keyframe_insert('hide_render',frame=hf)
        obs.append(o)
    return obs

def flicker(light,frames,base,amt=.15,seed=1,speed=1.,drops=()):
    """render script"""
    for f in range(0,frames+2,2):
        light.energy=base*(1+amt*wob(f/10*speed,seed))*(.25 if any(0<=f-d<4 for d in drops) else 1);light.keyframe_insert('energy',frame=f)
def area(name,loc,target,size,energy,color=(1,1,1),size_y=None):
    l=D.lights.new(name,'AREA');l.size=size;l.energy=energy;l.color=color
    if size_y:l.shape='RECTANGLE';l.size_y=size_y
    o=link(D.objects.new(name,l));o.location=loc;o.rotation_euler=(V(target)-V(loc)).to_track_quat('-Z','Y').to_euler();return o
def spot(name,loc,target,energy,color=(1,1,1),angle=40,blend=.4,radius=.05):
    l=D.lights.new(name,'SPOT');l.energy=energy;l.color=color;l.spot_size=math.radians(angle);l.spot_blend=blend;l.shadow_soft_size=radius
    o=link(D.objects.new(name,l));o.location=loc;o.rotation_euler=(V(target)-V(loc)).to_track_quat('-Z','Y').to_euler();return o
