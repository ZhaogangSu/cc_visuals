"""render script"""
import bpy,math,os,random,json,re,sys
from mathutils import Vector,Matrix,Euler,noise
HERE=os.path.dirname(os.path.abspath(__file__));CL=os.path.dirname(HERE)
S=bpy.context.scene;O=bpy.data.objects;C=bpy.data.collections;FPS=30
sys.path.insert(0,CL+'/lib');exec(compile(open(CL+'/lib/hero_local.py',encoding='utf-8').read(),CL+'/lib/hero_local.py','exec'),{'__file__':CL+'/lib/hero_local.py','__name__':'hero_local'})
def _hero(path):
    import hero;hero.fetch(path);return hero

def setup(frames):
    S.render.fps=30;S.frame_start=1;S.frame_end=frames;S.render.engine='CYCLES';S.view_settings.view_transform='AgX';S.view_settings.look='AgX - Medium High Contrast'
    S.render.use_motion_blur=True;S.render.motion_blur_shutter=.5
    for o in list(O):
        if o.type=='CAMERA':O.remove(o)
def kf(o,path,pts,interp='LINEAR',index=-1):
    """render script"""
    for f,v in pts:setattr(o,path,v);o.keyframe_insert(path,frame=f,index=index)
    fix(o,interp,path)
def curves(idb):
    a=idb.animation_data and idb.animation_data.action
    if not a:return []
    if hasattr(a,'fcurves') and len(getattr(a,'fcurves',[])):return list(a.fcurves)
    return [c for l in a.layers for s in l.strips for b in s.channelbags for c in b.fcurves]
def fix(idb,interp='LINEAR',path=None):
    for c in curves(idb):
        if path is None or c.data_path==path:
            for k in c.keyframe_points:k.interpolation=interp
def hearse(at=(0,0,0),rz=0,parent=None):
    """render script"""
    if 'HEARSE' not in O:
        h=_hero(CL+'/sets/sc08_hearse.blend')
        with bpy.data.libraries.load(CL+'/sets/sc08_hearse.blend',link=False) as(f,t):t.collections=[n for n in f.collections if n in('HEARSE','HERO_cabin','HERO_casket','HERO_cupphone','ROSES_FULL','ROSES_TILTED')]
        for c in t.collections:S.collection.children.link(c)
        h.local()
    r=O['HEARSE']
    if parent:r.parent=parent
    r.location=at;r.rotation_euler=(0,0,rz);bpy.context.view_layer.update();return r
def body(lod=False,**state):
    """render script"""
    cn='HERO_hearse_LOD' if lod else 'HERO_hearse';H=O['HEARSE'];was=set(O);h=_hero(CL+'/sets/sc08_body.blend')
    with bpy.data.libraries.load(CL+'/sets/sc08_body.blend',link=False) as(f,t):t.collections=[cn];t.objects=[];names=list(f.objects)
    c=t.collections[0];S.collection.children.link(c);h.local();c.hide_render=c.hide_viewport=False;bpy.context.view_layer.update();P={}
    M=Matrix.Translation((0,.675,0))@Matrix.Rotation(math.pi,4,'Z')
    for o in list(c.all_objects):
        k=re.sub(r'\.\d{3}$','',o.name);P[k]=o
        if o.parent is None:
            m=o.matrix_world.copy();o.parent=H;o.matrix_parent_inverse=Matrix();o.matrix_basis=M@m
    for n in('灵车外壳','灵车外壳.001','外后视镜镜面'):
        if n in C:hide_col(n)
    for o in was:
        k=re.sub(r'\.\d{3}$','',o.get('hero_part','') or '')
        if k.startswith(('WINDSHIELD','DOOR_GLASS_','DOOR_FRAME_','DOOR_SEAL_','A_PILLAR_SEAL_','WIPER_')):vis(o,False)
    for k in P:
        if k.startswith(('CURTAIN_L','CURTAIN_R','CURTAIN_ROD_')):vis(P[k],False)
    r=P.get('HEARSE_ROOT') or P.get('HEARSE_ROOT_LOD')
    for k,v in state.items():r[k]=float(v)
    bpy.context.view_layer.update();return P
def vis(o,on):
    if o:o.hide_render=o.hide_viewport=not on
def hide_col(*names,on=False):
    for n in names:
        if n in C:
            C[n].hide_render=not on
            for o in list(C[n].all_objects):vis(o,on)
def lamps(**e):
    """render script"""
    for c in C:
        if c.name.startswith('灯_') and c.name in [k.name for k in C['灯光'].children]:
            k=next((v for n,v in e.items() if c.name[2:].startswith(n)),0)
            for o in c.objects:
                if o.type=='LIGHT':
                    o['e0']=o.get('e0',o.data.energy);o.data.energy=o['e0']*k;vis(o,k>0)
def pulse(name,pts):
    """render script"""
    o=O[name];vis(o,True);e=o.get('e0',o.data.energy);o['e0']=e
    for f,k in pts:o.data.energy=e*k;o.data.keyframe_insert('energy',frame=f)
    fix(o.data)
def state(curtain='留缝',phone='锁屏',roses='FULL',window=0,mirror='司机',temp='79',cup=0):
    """render script"""
    for o in O:
        n=o.name
        if n.startswith('帘_'):vis(o,n.startswith('帘_'+str(curtain)))
        elif n.startswith('纸杯_') and o.type=='MESH':vis(o,bool(cup))
        elif n.startswith('iPhone_屏_'):vis(o,n=='iPhone_屏_'+phone)
        elif n.startswith('iPhone_字_'):vis(o,n.startswith('iPhone_字_'+phone))
        elif n.startswith('iPhone_'):vis(o,phone!='无')
        elif n in('温度_左','温度_右'):o.data.body=temp
    if '屏_时间' in O:vis(O['屏_时间'],False)
    for r in('FULL','TILTED'):hide_col('ROSES_'+r,on=(r==roses))
    g=O['前门玻璃_左'];g['p0']=g.get('p0',list(g.location));g.location=Vector(g['p0'])+Vector(g['降10厘米'])*(window/.10)
    bpy.context.view_layer.update();O['后视镜_转'].matrix_world=O['镜位_'+mirror].matrix_world.copy()
def light(name,typ,at,e,col=(1,1,1),size=.3,look=None,parent=None,**k):
    d=bpy.data.lights.new(name,typ);d.energy=e;d.color=col
    if typ=='AREA':d.size=size
    elif typ!='SUN':d.shadow_soft_size=size
    for a,v in k.items():setattr(d,a,v)
    o=O.new(name,d);S.collection.objects.link(o);o.location=at
    if parent:o.parent=parent
    if look is not None:o.rotation_euler=(Vector(look)-Vector(at)).to_track_quat('-Z','Y').to_euler()
    return o
def spline(pts,t):
    """render script"""
    P=[(a,Vector(b) if hasattr(b,'__len__') else b) for a,b in pts]
    if t<=P[0][0]:return P[0][1]
    if t>=P[-1][0]:return P[-1][1]
    i=max(j for j in range(len(P)-1) if P[j][0]<=t);a,p=P[i];b,q=P[i+1];h=b-a;u=(t-a)/h
    m0=(q-P[i-1][1])/(b-P[i-1][0]) if i>0 else (q-p)/h
    m1=(P[i+2][1]-p)/(P[i+2][0]-a) if i+2<len(P) else (q-p)/h
    return p*(2*u**3-3*u*u+1)+m0*(h*(u**3-2*u*u+u))+q*(3*u*u-2*u**3)+m1*(h*(u**3-u*u))
def camera(frames,pos,look,lens,focus,fstop=2.8,parent=None,shake=.004,rot=.25,seed=8,roll=0,near=.02):
    """render script"""
    d=bpy.data.cameras.new('CAM');o=O.new('CAM',d);S.collection.objects.link(o);S.camera=o;d.sensor_width=36;d.clip_start=near;d.clip_end=2000;d.dof.use_dof=True;o.rotation_mode='QUATERNION'
    if parent:o.parent=parent
    g=lambda v,t:spline(v,t) if isinstance(v,list) else (Vector(v) if hasattr(v,'__len__') else v);last=None
    for f in range(1,frames+1):
        t=(f-1)/30;p=g(pos,t);l=g(look,t);n=lambda k,s:noise.noise(Vector((t*s,seed*7.3+k*11.1,k*3.7)))
        p=p+Vector((n(1,.7)+.4*n(4,2.3),n(2,.6)+.4*n(5,2.1),n(3,.9)+.4*n(6,2.9)))*shake*2
        q=(l-p).to_track_quat('-Z','Y')@Euler([math.radians(x) for x in(rot*2*n(7,.8),rot*2*n(8,.7),g(roll,t)+rot*2*n(9,.5))]).to_quaternion()
        if last and last.dot(q)<0:q.negate()
        last=q;o.location=p;o.rotation_quaternion=q;fo=g(focus,t);d.dof.focus_distance=(fo-p).length if isinstance(fo,Vector) else fo;d.lens=g(lens,t);d.dof.aperture_fstop=g(fstop,t)
        o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_quaternion',frame=f);d.keyframe_insert('lens',frame=f);d.dof.keyframe_insert('focus_distance',frame=f);d.dof.keyframe_insert('aperture_fstop',frame=f)
    fix(o);fix(d);return o
def outside(which='canal',strength=1.0,rz=0,frames=None,speed=0):
    """render script"""
    w=bpy.data.worlds.new('窗外');S.world=w;w.use_nodes=True;n=w.node_tree;b=n.nodes['Background'] if 'Background' in n.nodes else n.nodes.new('ShaderNodeBackground');e=n.nodes.new('ShaderNodeTexEnvironment');e.image=bpy.data.images.load(f'{CL}/sets/sc08_out_{which}.exr');m=n.nodes.new('ShaderNodeMapping');c=n.nodes.new('ShaderNodeTexCoord')
    n.links.new(c.outputs['Generated'],m.inputs[0]);n.links.new(m.outputs[0],e.inputs[0]);n.links.new(e.outputs[0],b.inputs[0]);b.inputs[1].default_value=strength
    o=next((x for x in n.nodes if x.type=='OUTPUT_WORLD'),None) or n.nodes.new('ShaderNodeOutputWorld');n.links.new(b.outputs[0],o.inputs[0])
    r=m.inputs['Rotation']
    if frames and speed:
        for f in(1,frames):r.default_value=(0,0,rz+math.radians(speed)*(f-1)/30);r.keyframe_insert('default_value',frame=f)
        fix(n)
    else:r.default_value=(0,0,rz)
    return b

import sys
sys.path.insert(0,CL+'/lib');import text3d as T
def say(who,zh,en='',t=0,dur=1,at=(0,0,1.3),look=None,parent=None,size=.1,width=12,**k):
    """render script"""
    L=T.speak(who,zh,en=en,start=1+t*30,dur=dur*30,loc=at,rot=(math.pi/2,0,0),size=size,width=width,**k);r=L.root
    if look is not None:d=Vector(look)-Vector(at);r.rotation_euler=(math.pi/2,0,math.atan2(d.y,d.x)+math.pi/2)
    if parent:r.parent=parent;r.matrix_parent_inverse.identity()
    return L

def kit(name,parent=None,loc=(0,0,0),rot=(0,0,0),scale=1,suffix=''):
    """render script"""
    p=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','sets',f'kit08_{name}.blend')
    if not os.path.exists(p): print('NOTE 还没有道具',name); return None,None
    with bpy.data.libraries.load(os.path.abspath(p),link=False) as (a,b): b.collections=[c for c in a.collections if c==f'KIT_{name}']
    c=b.collections[0]; bpy.context.scene.collection.children.link(c); e=bpy.data.objects.new(f'KIT_{name}_根{suffix}',None); bpy.context.scene.collection.objects.link(e)
    for o in list(c.all_objects):
        if o is not None and o.parent is None: o.parent=e
    e.parent=parent; e.location=loc; e.rotation_euler=rot; e.scale=(scale,)*3; return c,e
