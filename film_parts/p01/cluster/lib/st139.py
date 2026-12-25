"""render script"""
import bpy,math,random
from mathutils import Vector,Matrix,Quaternion,Euler,noise
O=bpy.data.objects;C=bpy.data.collections
def hide(name,h=True):
    """render script"""
    for d in (O,C):
        if name in d:d[name].hide_render=h;d[name].hide_viewport=h
def begin(frames,exposure=.7,lens=30):
    """render script"""
    sc=bpy.context.scene;sc.frame_start=1;sc.frame_end=frames;sc.render.fps=30;sc.render.fps_base=1;sc.render.use_motion_blur=True;sc.render.motion_blur_shutter=.5
    sc.view_settings.view_transform='AgX';sc.view_settings.exposure=exposure
    d=bpy.data.cameras.new('cam');c=O.new('cam',d);sc.collection.objects.link(c);sc.camera=c;d.sensor_fit='HORIZONTAL';d.sensor_width=36;d.lens=lens;d.clip_start=.003;d.clip_end=600;return c
def state(place=11,hearse=True,toyota='整',amber=False,foil='whole',door5a=0.,snow=True,rear=None,roses='ROSES_FULL',yukon=False,shells=False,empty_room=True):
    """render script"""
    P={11:((-3.35,.6),(-3.45,8.1),'摆位_11','摆位_14'),14:((-.2,2.),(3.2,2.8),'摆位_14','摆位_11')}[place]
    hide(P[2],False);hide(P[3],True)
    for r in('HEARSE_ROOT','真灵车_根'):
        if r in O:O[r].location=(*P[0],.03)
    for c in('HEARSE','灵车_附','灵车外壳','CASKET','后厢'):hide(c,not hearse)
    for k in('ROSES_FULL','ROSES_TILTED'):hide(k,k!=roses)
    if rear is not None:
        for n in('DOOR_REAR','DOOR_REAR.001'):
            if n in O:O[n].rotation_euler.z=math.radians(rear)
    O['丰田_根'].location=(*P[1],.03)
    for k in('整','撞后','碎窗'):hide('丰田_'+k,k!=toyota)
    for o in C['丰田_'+toyota].objects:o.hide_render=False
    amber_level(1 if amber else 0)
    if '2C_撕开' in C:
        hide('2C_撕开',foil!='torn');hide('2C_整的',foil=='torn');hide('弹壳_14',not shells)
        for o in O:
            if o.name.startswith('2C_椅'):o.hide_render=('_空' in o.name)!=empty_room
        '门_5A' in O and (setattr(O['门_5A'].rotation_euler,'z',door5a),hide('灯_5A透出',door5a==0))
    for o in O:
        if o.name.startswith('灯_育空'):o.hide_render=not yukon
    hide('飘雪',not snow);bpy.context.view_layer.update()
def _amber():
    m=bpy.data.materials['丰田黄灯'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'];return m,[o for o in C['丰田_黄灯'].objects if o.type=='LIGHT']
def amber_level(v,frame=None):
    """render script"""
    m,L=_amber();m.default_value=55*v
    for l in L:l.hide_render=False;l.data.energy=32*v
    if frame is not None:
        m.keyframe_insert('default_value',frame=frame)
        for l in L:l.data.keyframe_insert('energy',frame=frame)
def key(target,path,pairs,interp='BEZIER',index=-1):
    """render script"""
    for f,v in pairs:
        if index>=0:getattr(target,path)[index]=v
        else:setattr(target,path,v)
        target.keyframe_insert(path,index=index,frame=f)
    idb=target.id_data
    for fc in curves(idb):
        if fc.data_path.endswith(path):
            for k in fc.keyframe_points:k.interpolation=interp
def curves(idb):
    a=idb.animation_data and idb.animation_data.action
    if not a:return []
    if hasattr(a,'fcurves'):return list(a.fcurves)
    return [fc for la in a.layers for st in la.strips for cb in st.channelbags for fc in cb.fcurves]
def linear(idb,constant=False):
    for fc in curves(idb):
        for k in fc.keyframe_points:k.interpolation='CONSTANT' if constant else 'LINEAR'
def flicker(lights,mats,frames,seed=1,rate=.05,lo=.12,level=None):
    """render script"""
    r=random.Random(seed);v=1.;off=0;B=[(O[n],O[n].data.energy) for n in lights if n in O];M=[(s,s.default_value) for s in mats]
    for f in range(1,frames+1):
        if off>0:off-=1;v=lo if r.random()<.65 else .8
        else:
            v=1.-.05*r.random()
            if r.random()<rate:off=r.randint(2,9)
        g=v if level is None else v*level(f)
        for o,e in B:o.data.energy=e*g;o.data.keyframe_insert('energy',frame=f)
        for s,e in M:s.default_value=e*g;s.keyframe_insert('default_value',frame=f)
def _hermite(keys,f):
    """render script"""
    if f<=keys[0][0]:return keys[0][1]
    if f>=keys[-1][0]:return keys[-1][1]
    i=max(j for j in range(len(keys)-1) if keys[j][0]<=f);n=len(keys);(t0,a),(t1,b)=keys[i],keys[i+1];h=t1-t0;u=(f-t0)/h
    def slope(j,k):
        if j==0 or j==n-1:
            q=(j,j+1) if j==0 else (j-1,j);return (keys[q[1]][1][k]-keys[q[0]][1][k])/(keys[q[1]][0]-keys[q[0]][0])
        d0=(keys[j][1][k]-keys[j-1][1][k])/(keys[j][0]-keys[j-1][0]);d1=(keys[j+1][1][k]-keys[j][1][k])/(keys[j+1][0]-keys[j][0])
        if d0*d1<=0:return 0.
        return 2*d0*d1/(d0+d1)
    out=[]
    for k in range(len(a)):
        m0,m1=slope(i,k)*h,slope(i+1,k)*h;u2=u*u;u3=u2*u;out.append((2*u3-3*u2+1)*a[k]+(u3-2*u2+u)*m0+(-2*u3+3*u2)*b[k]+(u3-u2)*m1)
    return tuple(out)
def camera_path(cam,keys,hand=1.,seed=3,walk=0.):
    """render script"""
    cur=dict(lens=cam.data.lens,roll=0.,focus=None,fstop=None);K=[]
    for k in keys:cur=dict(cur,**k);K.append(dict(cur))
    P=[(k['f'],tuple(k['pos'])) for k in K];T=[(k['f'],tuple(k['look'])) for k in K];L=[(k['f'],(k['lens'],math.radians(k['roll']))) for k in K]
    dof=[k for k in K if k['focus'] is not None];D=cam.data.dof;D.use_dof=bool(dof);FZ=[(k['f'],(math.log(k['focus']),k['fstop'] or 2.8)) for k in dof]
    cam.rotation_mode='QUATERNION';pq=None;s=seed*17.3
    for f in range(K[0]['f']-1,K[-1]['f']+2):
        p=Vector(_hermite(P,f));t=Vector(_hermite(T,f));l,r=_hermite(L,f);tm=f/30
        n=lambda a,b,q:noise.noise((tm*b+s,a*9.7+s,q))
        d=(t-p).length;h=hand*min(1,max(.15,d/2.))
        p=p+h*Vector((n(1,.6,0)*.012+n(2,2.1,0)*.0025,n(3,.6,0)*.012+n(4,2.1,0)*.0025,n(5,.6,0)*.010+n(6,2.4,0)*.003))
        if walk:p.z+=walk*math.sin(tm*2*math.pi*1.9);p+=Vector((math.sin(tm*math.pi*1.9),0,0))*walk*.5
        q=(t-p).to_track_quat('-Z','Y')@Euler((hand*(.006*n(7,.7,1)+.0016*n(8,3.,1)),hand*(.007*n(9,.6,1)+.0016*n(10,3.,1)),r+hand*.005*n(11,.5,1))).to_quaternion()
        if pq and q.dot(pq)<0:q.negate()
        pq=q.copy();cam.location=p;cam.rotation_quaternion=q;cam.data.lens=l;cam.keyframe_insert('location',frame=f);cam.keyframe_insert('rotation_quaternion',frame=f);cam.data.keyframe_insert('lens',frame=f)
        if dof:
            z,a=_hermite(FZ,f);D.focus_distance=math.exp(z);D.aperture_fstop=a;D.keyframe_insert('focus_distance',frame=f);D.keyframe_insert('aperture_fstop',frame=f)
    linear(cam);linear(cam.data);return cam
def mat(name,color,rough=.5,metal=0.,emit=None,strength=0.,**kw):
    """render script"""
    m=bpy.data.materials.new(name);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(*color,1);b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal
    if emit:b.inputs['Emission Color'].default_value=(*emit,1);b.inputs['Emission Strength'].default_value=strength
    for k,v in kw.items():b.inputs[k.replace('_',' ')].default_value=v
    return m
def light(name,kind,loc,energy,color=(1,1,1),size=.2,look=None,blend=.5,angle=60):
    d=bpy.data.lights.new(name,kind);d.energy=energy;d.color=color;o=O.new(name,d);bpy.context.scene.collection.objects.link(o);o.location=loc
    if kind=='AREA':d.size=size
    elif kind!='SUN':d.shadow_soft_size=size
    if kind=='SPOT':d.spot_size=math.radians(angle);d.spot_blend=blend
    if look:o.rotation_euler=(Vector(look)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    return o
def mesh(name,verts,faces,material=None,smooth=False,parent=None):
    me=bpy.data.meshes.new(name);me.from_pydata([tuple(v) for v in verts],[],faces);o=O.new(name,me);bpy.context.scene.collection.objects.link(o)
    if material:me.materials.append(material)
    if smooth:me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    if parent:o.parent=parent
    return o
def ground(x,y,z=3.):
    """render script"""
    h=bpy.context.scene.ray_cast(bpy.context.evaluated_depsgraph_get(),Vector((x,y,z)),Vector((0,0,-1)));return h[1].z if h[0] else 0.
