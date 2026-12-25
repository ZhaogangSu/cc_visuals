"""render script"""
import bpy,math,os
from mathutils import Matrix,Vector,Euler,noise
ROOT=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
D=bpy.data
def scene(frames,start=1):
    S=bpy.context.scene;S.frame_start=start;S.frame_end=frames;S.render.fps=30;S.render.film_transparent=False;S.render.use_motion_blur=True;S.render.motion_blur_shutter=.5
    S.render.use_compositing=False;S.render.use_sequencer=False;S.timeline_markers.clear();return S
def objs(col):
    c=D.collections.get(col) if isinstance(col,str) else col
    return [o for o in list(c.all_objects) if o] if c else []
def hide(*names):
    """render script"""
    for n in names:
        for o in objs(n) or [D.objects.get(n)]:
            if o:o.hide_render=True;o.hide_viewport=True
def curves(idb):
    """render script"""
    a=idb.animation_data and idb.animation_data.action
    return [f for l in a.layers for s in l.strips for b in s.channelbags for f in b.fcurves] if a else []
def interp(idb,kind='LINEAR'):
    for f in curves(idb):
        for k in f.keyframe_points:k.interpolation=kind
        f.update()
def key(o,path,frames_vals,index=-1,kind='BEZIER'):
    """render script"""
    for f,v in frames_vals:
        if index<0:setattr(o,path,v)
        else:getattr(o,path)[index]=v
        o.keyframe_insert(path,index=index,frame=f)
    for c in curves(o):
        if c.data_path==path and(index<0 or c.array_index==index):
            for k in c.keyframe_points:
                k.interpolation=kind
                if kind=='BEZIER':k.handle_left_type=k.handle_right_type='AUTO_CLAMPED'
def spline(pts,f):
    """render script"""
    sc=not hasattr(pts[0][1],'__len__');P=[(a,Vector((b,0)) if sc else Vector(b)) for a,b in pts]
    if f<=P[0][0]:r=P[0][1]
    elif f>=P[-1][0]:r=P[-1][1]
    else:
        i=max(k for k in range(len(P)-1) if P[k][0]<=f);t0,p0=P[i];t1,p1=P[i+1];h=t1-t0;u=(f-t0)/h
        m=lambda k:(P[min(k+1,len(P)-1)][1]-P[max(k-1,0)][1])/(P[min(k+1,len(P)-1)][0]-P[max(k-1,0)][0])
        r=p0*(2*u**3-3*u*u+1)+m(i)*h*(u**3-2*u*u+u)+p1*(-2*u**3+3*u*u)+m(i+1)*h*(u**3-u*u)
    return r[0] if sc else r
def shake(f,seed=0,amp=1.):
    """render script"""
    t=f/30.;n=lambda k,s:noise.noise((t*s+seed*17.3,k*9.1+.37,seed*3.7))+.35*noise.noise((t*s*3.1+5,k*9.1,seed*3.7))
    return Vector((n(0,.55),n(1,.5),n(2,.7)))*.010*amp,Vector((n(3,.6),n(4,.55),n(5,.45)))*.55*amp
def camera(name,frames,pos,look,lens,focus=None,fstop=2.8,roll=None,hand=1.,seed=3,parent=None):
    """render script"""
    c=D.cameras.new(name);o=D.objects.new(name,c);bpy.context.scene.collection.objects.link(o);o.rotation_mode='QUATERNION';c.clip_start=.01;c.clip_end=30000;c.sensor_width=36
    if parent:o.parent=parent
    c.dof.use_dof=True;last=None;L=lens if hasattr(lens,'__len__') else [(1,lens)]
    for f in range(0,frames+2):
        p=spline(pos,f);l=spline(look,f);q=(l-p).to_track_quat('-Z','Y');d,a=shake(f,seed,hand);z=spline(L,f)
        q=q@Euler([math.radians(x)*35/max(z,35) for x in a]).to_quaternion()
        if roll:q=q@Euler((0,0,math.radians(spline(roll,f)))).to_quaternion()
        if last and last.dot(q)<0:q=-q
        last=q.copy();o.location=p+q@d;o.rotation_quaternion=q;c.lens=z;c.dof.focus_distance=max(.02,spline(focus,f) if focus else (l-p).length)
        fs=spline(fstop,f) if hasattr(fstop,'__len__') else fstop;c.dof.aperture_fstop=fs
        for id_,pa in((o,'location'),(o,'rotation_quaternion'),(c,'lens'),(c.dof,'focus_distance'),(c.dof,'aperture_fstop')):id_.keyframe_insert(pa,frame=f)
    interp(o);interp(c);bpy.context.scene.camera=o;return o
def lamps(spec):
    """render script"""
    g={k:float(v) for k,v in(x.split(':') for x in spec.split(',') if x)}
    for c in list(D.collections):
        if c.name.startswith('灯_') and c.get('s04',1):
            for o in list(c.objects):
                if o and o.type=='LIGHT' and o.get('cab'):
                    e=o.get('e0',o.data.energy);o['e0']=e;m=g.get(c.name[2:],0);o.data.energy=e*m;o.hide_render=m==0
CARGO_CUT=r'LINING|MATTRESS|PILLOW|THROW|LID_(HEAD|FOOT)_(TUFT|PUFF|BUTTONS)|VELVET_SHEET|TACK_|PINE|BOARD_|CRANK|DOUBLE_BOTTOM'
def cargo(parent=None,flowers=True,gap=.072,cut=CARGO_CUT):
    """render script"""
    import re,random,hashlib
    out={}
    for what,cn,at in(('casket','HERO_casket',(0,2.05,.7505)),('roses','HERO_roses',(0,2.05,1.3575)))[:2 if flowers else 1]:
        p=os.path.join(ROOT,'hero',what+'.blend')
        with D.libraries.load(p,link=False) as(f,t):t.collections=[cn]
        c=t.collections[0];bpy.context.scene.collection.children.link(c);d=open(p,'rb').read();c['hero']=c['hero_as']=what;c['hero_sha']=hashlib.sha1(b'blob %d\0'%len(d)+d).hexdigest();c['hero_lod']=False
        A=list(c.all_objects);base=lambda o:re.sub(r'\.\d{3}$','',o.name)
        for o in A:o['hero_part']=base(o)
        top=[o for o in A if o.parent is None];M=Matrix.Translation(at)@Matrix.Rotation(math.pi,4,'Z')
        for o in top:
            o.matrix_basis=M@o.matrix_basis
            if parent:o.parent=parent;o.matrix_parent_inverse.identity()
        for o in A:
            if what=='casket' and cut and re.match(cut,o['hero_part']):D.objects.remove(o)
            else:out[o['hero_part']]=o
    if flowers:
        out['ROSES_ROOT'].name='ROSES_FULL_ROOT';c.name='ROSES_FULL';bpy.context.view_layer.update();r=random.Random(306);P=[]
        for k in sorted((k for k in out if re.fullmatch(r'ROSE_\d{3}',k)),key=lambda k:r.random()):
            q=out[k].matrix_world.translation
            if gap and any((q-x).length<gap for x in P):out[k].hide_render=out[k].hide_viewport=True
            else:P.append(q.copy())
    return out
def hang_cabin(root='HEARSE_ROOT',spec='屏幕仪表:1,后厢垫光:1.2',flowers='ROSES_FULL',file='hearse_cabin.blend'):
    """render script"""
    H=D.objects[root];src=os.path.join(ROOT,'sets',file)
    for o in [k for k in H.children_recursive]:o.hide_render=True;o.hide_viewport=True
    skip={'机位','棺材占位','棺材占位'};have=set(D.collections.keys())
    with D.libraries.load(src,link=False) as(f,t):
        kids=[c for c in f.collections if c not in skip and not c.startswith('ROSES_') and not c.startswith('PETAL')]
        want=kids+[flowers]*(flowers in f.collections);t.collections=want
    new=[c for c in t.collections if c];seen={};col=D.collections.new('CABIN');bpy.context.scene.collection.children.link(col)
    sub={k.name for c in new for k in c.children_recursive}
    for c in new:
        if c.name not in sub:col.children.link(c)
    A=[o for o in list(col.all_objects) if o];bpy.context.view_layer.update()
    for o in A:
        seen[o.name.split('.0')[0]]=o
        if o.type=='LIGHT':o['cab']=1
    for o in A:
        if o.parent is None:
            m=o.matrix_world.copy()
            if o.type!='LIGHT' and o.name.startswith('HEARSE_ROOT'):m=Matrix.Identity(4)
            o.parent=H;o.matrix_parent_inverse.identity();o.matrix_basis=m
    if file!='hearse_cabin.blend':seen.update(cargo(parent=H))
    lamps(spec);return seen
def tin(o,a,b):
    """render script"""
    for f,h in((0,True),(a,False),(b+1,True)):
        o.hide_render=h;o.keyframe_insert('hide_render',frame=f)
    interp(o,'CONSTANT')

PROPS=os.path.join(os.path.dirname(HERE),'props') if 'HERE' in globals() else os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'props')
_prop={}
def prop(name,loc=(0,0,0),rot=(0,0,0),scale=1,parent=None,tag=''):
    """render script"""
    if name not in _prop:
        with bpy.data.libraries.load(os.path.join(PROPS,name+'.blend'),link=False) as (a,b):b.collections=[name]
        c=b.collections[0];_prop[name]=[(o,o.name) for o in c.all_objects]
        first=True
    else:first=False
    r=bpy.data.objects.new(f'PROP_{name}{tag}',None);bpy.context.scene.collection.objects.link(r)
    M={};src=_prop[name]
    for o,n in src:M[o]=o if first else o.copy()
    for o,n in src:
        q=M[o];bpy.context.scene.collection.objects.link(q)
        if q.parent in M:q.parent=M[q.parent]
        elif not q.parent:q.parent=r
    r.location=loc;r.rotation_euler=rot;r.scale=(scale,)*3 if isinstance(scale,(int,float)) else scale
    if parent:r.parent=parent
    return r,{n:M[o] for o,n in src}
