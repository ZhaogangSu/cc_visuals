"""render script"""
import bpy, math, random, json, os
from mathutils import Vector, Matrix, Euler, noise
LIB=os.path.dirname(os.path.abspath(__file__)); CL=os.path.dirname(LIB); D=bpy.data
VAN=Vector((10.2,-26.0,0))
def V(x,y,z): return Vector((VAN.x-x, VAN.y-y, z))

def begin(take, exposure=0.0):
    j=json.load(open(f'{CL}/takes/{take}/take.json')); S=bpy.context.scene
    S.frame_start=1; S.frame_end=j['frames']; S.render.fps=30; S.render.fps_base=1
    S.view_settings.exposure=exposure; S.render.use_motion_blur=True; S.render.motion_blur_shutter=.5
    random.seed(take); return S, j['frames']

def link(o,col='S02'):
    c=D.collections.get(col)
    if not c: c=D.collections.new(col); bpy.context.scene.collection.children.link(c)
    c.objects.link(o); return o

def load_van(root_loc=VAN, rot_z=math.pi, light=1.0, hide=('V_sandwich_hand','V_dash_coffee')):
    """render script"""
    with D.libraries.load(f'{CL}/sets/van.blend', link=False) as (a,b): b.collections=['VAN']
    c=b.collections[0]; bpy.context.scene.collection.children.link(c)
    root=next(o for o in c.all_objects if o.name.startswith('车_根'))
    root.location=root_loc; root.rotation_euler=(0,0,rot_z)
    for n in hide:
        if n in D.collections: D.collections[n].hide_render=True
    for o in D.collections['V_lights'].objects:
        if o.type=='LIGHT': o.data.energy*=light
    bpy.context.view_layer.update(); return root

def ease(a,b,x):
    x=max(0,min(1,(x-a)/(b-a) if b!=a else float(x>=b))); return x*x*x*(x*(6*x-15)+10)
def lerp(a,b,t): return a+(b-a)*t
def bake(o,path,vals,index=-1,f0=1):
    """render script"""
    for i,v in enumerate(vals):
        if index>=0:
            getattr(o,path)[index]=v; o.keyframe_insert(path,index=index,frame=f0+i)
        else:
            setattr(o,path,v); o.keyframe_insert(path,frame=f0+i)
def hide_until(o,f_on,f_off=None):
    for f,h in((0,True),(f_on,False),*(((f_off,True),) if f_off else ())):
        o.hide_render=h; o.keyframe_insert('hide_render',frame=f)
def _spline(keys,f):
    n=len(keys)
    if f<=keys[0][0]: return keys[0][1]
    if f>=keys[-1][0]: return keys[-1][1]
    i=max(k for k in range(n) if keys[k][0]<=f); i=min(i,n-2)
    t0,p0=keys[i]; t1,p1=keys[i+1]; h=t1-t0; u=(f-t0)/h
    m0=(p1-keys[i-1][1])/(t1-keys[i-1][0]) if i>0 else (p1-p0)/h
    m1=(keys[i+2][1]-p0)/(keys[i+2][0]-t0) if i+2<n else (p1-p0)/h
    u2=u*u;u3=u2*u
    return p0*(2*u3-3*u2+1)+m0*h*(u3-2*u2+u)+p1*(-2*u3+3*u2)+m1*h*(u3-u2)
def camera(keys, frames, shake=1.0, seed=2, fstop=2.0, shift=(0,0), clip=(.03,300), roll=None):
    """render script"""
    cd=D.cameras.new('TAKE'); c=link(D.objects.new('TAKE',cd)); cd.sensor_width=36; cd.clip_start,cd.clip_end=clip
    cd.dof.use_dof=True; cd.dof.aperture_fstop=fstop; cd.shift_x,cd.shift_y=shift; c.rotation_mode='QUATERNION'; last=None
    P=[(k[0],Vector(k[1])) for k in keys]; L=[(k[0],Vector(k[2])) for k in keys]; Z=[(k[0],math.log(k[3])) for k in keys]
    F=[(k[0],k[4] if len(k)>4 and k[4] else (Vector(k[2])-Vector(k[1])).length) for k in keys]
    for f in range(1,frames+1):
        p,l,z,fo=_spline(P,f),_spline(L,f),math.exp(_spline(Z,f)),_spline(F,f); t=f/30
        nz=lambda k,s:(noise.noise((t*s,k*7.3,seed))+.45*noise.noise((t*s*2.7,k*3.1,seed+9)))
        a=shake*math.radians(.42)*min(1,35/z)
        q=(l-p).to_track_quat('-Z','Y')@Euler((nz(1,.55)*a,nz(2,.5)*a,nz(3,.4)*a*1.3+math.radians(_spline(roll,f) if roll else 0))).to_quaternion()
        if last and q.dot(last)<0: q.negate()
        last=q; c.location=p+Vector((nz(4,.5),nz(5,.45),nz(6,.6)))*.008*shake*min(1,35/z); c.rotation_quaternion=q
        cd.lens=z; cd.dof.focus_distance=max(.05,fo)
        for a_ in('location','rotation_quaternion'): c.keyframe_insert(a_,frame=f)
        cd.keyframe_insert('lens',frame=f); cd.dof.keyframe_insert('focus_distance',frame=f)
    bpy.context.scene.camera=c; return c

def mat(name,color=(.8,.8,.8),rough=.5,metal=0,emit=None,power=0,trans=0,alpha=1,coat=0):
    m=D.materials.new(name); m.use_nodes=True; b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'); I=b.inputs
    I['Base Color'].default_value=(*color,1); I['Roughness'].default_value=rough; I['Metallic'].default_value=metal
    I['Transmission Weight'].default_value=trans; I['Alpha'].default_value=alpha; I['Coat Weight'].default_value=coat
    if emit: I['Emission Color'].default_value=(*emit,1); I['Emission Strength'].default_value=power
    return m

def snow(center, size, frames, density=6.0, speed=1.1, wind=(.25,.1), flake=.006, seed=5, keepout=None):
    """render script"""
    R=random.Random(seed); out=[]; m=D.materials.get('snowflake') or mat('snowflake',(.9,.93,1),.6)
    T=frames/30
    for k in range(3):
        v=speed*(.75+.25*k); H=size[2]+v*T; wx,wy=wind[0]*(1+.3*k),wind[1]*(1-.4*k)
        n=int(density/3*size[0]*size[1]*H); vs=[];fs=[]
        for _ in range(n):
            x,y,z=R.uniform(-.5,.5)*size[0]+center[0],R.uniform(-.5,.5)*size[1]+center[1],R.uniform(0,H); s=flake*R.uniform(.5,1.5)
            if keepout:
                hit=False
                for q in range(9):
                    tt=T*q/8; zz=z-v*tt; xx=x+wx*(tt-T/2); yy=y+wy*(tt-T/2)
                    if keepout[0]<xx<keepout[1] and keepout[2]<yy<keepout[3] and -.5<zz<keepout[4]+v*T/8: hit=True;break
                if hit: continue
            i=len(vs); a=R.uniform(0,6.3); c,e=math.cos(a)*s,math.sin(a)*s
            vs+=[(x+c,y+e,z),(x-c,y-e,z),(x,y,z+s),(x,y,z-s),(x-e,y+c,z),(x+e,y-c,z)]
            fs+=[(i,i+4,i+2),(i+4,i+1,i+2),(i+1,i+5,i+2),(i+5,i,i+2),(i+4,i,i+3),(i+1,i+4,i+3),(i+5,i+1,i+3),(i,i+5,i+3)]
        me=D.meshes.new(f'snow{k}'); me.from_pydata(vs,[],fs); me.materials.append(m); o=link(D.objects.new(f'snow{k}',me))
        for f,s in((1,-.5),(frames,.5)):
            o.location=(wx*T*s,wy*T*s,-v*T*(s+.5)); o.keyframe_insert('location',frame=f)
        linear(o); out.append(o)
    return out
def curves(ob):
    a=ob.animation_data.action if ob.animation_data else None
    if not a: return []
    if hasattr(a,'fcurves'): return list(a.fcurves)
    return [c for l in a.layers for s in l.strips for b in s.channelbags for c in b.fcurves if b.slot==ob.animation_data.action_slot]
def linear(ob):
    for c in curves(ob):
        for k in c.keyframe_points: k.interpolation='LINEAR'

def breath(pos, frame, dir=(0,0,.1), size=.16, life=45, power=.35, seed=1):
    """render script"""
    o=[]
    for k in range(3):
        m=D.materials.new('breath'); m.use_nodes=True; t=m.node_tree; t.nodes.clear(); N=t.nodes.new; L=t.links.new
        tc=N('ShaderNodeTexCoord'); gr=N('ShaderNodeTexGradient'); gr.gradient_type='SPHERICAL'; mp=N('ShaderNodeMapping'); L(tc.outputs['Object'],gr.inputs[0])
        L(tc.outputs['Object'],mp.inputs[0]); nz=N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=2.2; nz.inputs['Detail'].default_value=4; L(mp.outputs[0],nz.inputs[0])
        mp.inputs['Location'].default_value=(seed*3.1+k,k*5,0)
        mu=N('ShaderNodeMath'); mu.operation='MULTIPLY'; L(gr.outputs[1],mu.inputs[0]); L(nz.outputs[0],mu.inputs[1])
        al=N('ShaderNodeMath'); al.operation='MULTIPLY'; L(mu.outputs[0],al.inputs[0])
        for f,v in((frame,0),(frame+8,power*2),(frame+life,0)): al.inputs[1].default_value=v; al.inputs[1].keyframe_insert('default_value',frame=f)
        tr=N('ShaderNodeBsdfTransparent'); df=N('ShaderNodeBsdfTranslucent'); mx=N('ShaderNodeMixShader'); L(al.outputs[0],mx.inputs[0]); L(tr.outputs[0],mx.inputs[1]); L(df.outputs[0],mx.inputs[2]); ou=N('ShaderNodeOutputMaterial'); L(mx.outputs[0],ou.inputs[0])
        me=D.meshes.new('breath'); me.from_pydata([(-1,-1,0),(1,-1,0),(1,1,0),(-1,1,0)],[],[(0,1,2,3)]); me.materials.append(m)
        q=link(D.objects.new('breath',me)); d=Vector(dir); p=Vector(pos)
        for f,u in((frame,0),(frame+life,1)):
            q.location=p+d*u*(1+.4*k)+Vector((.03*k,.02*k,.04*k*u)); s=size*(.35+u*(1+.3*k)); q.scale=(s,s,s); q.keyframe_insert('location',frame=f); q.keyframe_insert('scale',frame=f)
        hide_until(q,frame,frame+life); q.visible_shadow=False
        cc=q.constraints.new('TRACK_TO'); cc.track_axis='TRACK_Z'; cc.up_axis='UP_Y'; cc.target=bpy.context.scene.camera; o.append(q)
    return o

def fr(sec): return int(round(sec*30))+1
def subs(take):
    """render script"""
    import text3d as T
    for c in json.load(open(f'{LIB}/s02_cues.json'))[take]['lines']:
        if c['who']=='旁白': T.narr(c['zh'],fr(c['start']),fr(c['end']))
        else: T.CUES.append({'k':'line','who':c['who'],'zh':c['zh'],'en':c['en'],'f0':fr(c['start']),'f1':fr(c['end'])})
def end(take,cam=None):
    """render script"""
    import text3d as T
    subs(take); T.finish(cam or bpy.context.scene.camera)
