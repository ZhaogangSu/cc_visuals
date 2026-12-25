"""render script"""
import bpy,math,random
from mathutils import Vector
FPS=30.
def part(root,n):return next(o for o in [root,*root.children_recursive] if o.name==n or o.name.rsplit('.',1)[0]==n)
def _lin(idb):
    ad=idb.animation_data
    if not ad or not ad.action:return
    a=ad.action;cs=[]
    if hasattr(a,'fcurves'):cs=list(a.fcurves)
    else:
        for l in a.layers:
            for s in l.strips:
                for b in s.channelbags:cs+=list(b.fcurves)
    for c in cs:
        for k in c.keyframe_points:k.interpolation='LINEAR'
def _node(root,n):
    m=part(root,'frost').data.materials[0];return m,m.node_tree.nodes[n]
def _keys(root,n,K):
    m,q=_node(root,n);s=q.outputs[0]
    for f,v in K:s.default_value=v;s.keyframe_insert('default_value',frame=f)
    _lin(m.node_tree)
def amount(root,K):_keys(root,'AMOUNT',K)
def breath(root,K,at=None):
    if at:q=_node(root,'BREATH_POS')[1];q.inputs[1].default_value=at[0]-_o(root).y;q.inputs[2].default_value=at[1]-_o(root).z
    _keys(root,'BREATH',K)
def _o(root):bpy.context.view_layer.update();return root.matrix_world.translation.copy()
def glass_x(y,z):
    """render script"""
    k=(0.0101874,-0.2859346,0.0573297,-0.1168162,0.0727535,-0.1863790,0.0198031,-0.0435977,0.1200543,0.0077218);i=0;x=0
    for a in range(4):
        for b in range(4-a):x+=k[i]*y**a*z**b;i+=1
    return x
def _skin(z):
    K=((-.07,.055),(.05,.054),(.13,.052),(.17,.047),(.21,.042),(.25,.030),(.27,.022),(.29,.013),(.31,.003),(.35,-.030),(.40,-.058))
    if z<=K[0][0]:return K[0][1]
    for (a,u),(b,v) in zip(K,K[1:]):
        if z<=b:return u+(v-u)*(z-a)/(b-a)
    return K[-1][1]
def knock(root,frame,at,strength=1.,which=None,chips=46,floor=-.52,seed=None):
    """render script"""
    n=root.get('_knocks',0)+1;root['_knocks']=n;w=which or min(n,2);o=_o(root);y,z=at[0]-o.y,at[1]-o.z;q=_node(root,f'KNOCK{w}')[1];q.inputs[1].default_value=y;q.inputs[2].default_value=z
    s=strength;_keys(root,'WIPE' if w==1 else 'WIPE2',[(frame-1,0),(frame,.30*s),(frame+1,.62*s),(frame+3,.80*s),(frame+7,.86*s),(frame+8,.92*s),(frame+21,.93*s),(frame+23,1.*s)])
    r=random.Random(seed if seed is not None else 100+n);src=[c for c in root.children if c.name.startswith('chip_')];col=bpy.context.scene.collection;res=[]
    for i in range(int(chips*s)):
        c=bpy.data.objects.new(f'霜片{n}_{i:02d}',r.choice(src).data);col.objects.link(c);c.parent=root
        a=r.random()*6.2832;d=.085*s*math.sqrt(r.random())*(.45+.55*r.random());cy=y+d*math.cos(a);cz=z+d*math.sin(a);late=r.random()<.18;f0=frame+(r.randint(8,26) if late else int(d/.085*3+r.random()*2))
        k=(.35 if late else 1.);vo=r.uniform(.05,.42)*k*(1-.5*d/.085);vy=(math.cos(a)*r.uniform(.05,.30)+r.gauss(0,.05))*k;vz=(math.sin(a)*r.uniform(.0,.22)+r.uniform(-.05,.12))*k;w3=[r.gauss(0,16)*k for _ in range(3)];sc=r.uniform(.35,1.15)*(1.25 if d<.03 else 1.)
        e0=(0,math.radians(70),0);t=0;c.scale=(0,)*3;c.keyframe_insert('scale',frame=f0-1);c.scale=(sc,)*3;c.keyframe_insert('scale',frame=f0);f=f0;x_=glass_x(cy,cz)+.0022
        while True:
            t=(f-f0)/FPS;zz=cz+vz*t-4.905*t*t/(1+.25*t);yy=cy+vy*t;xx=x_+vo*t*.94
            if zz>.34:xx=max(xx,glass_x(yy,zz)+.0015)
            else:xx=max(xx,_skin(zz)+.002)
            c.location=(xx,yy,zz);c.rotation_euler=[e0[j]+w3[j]*t for j in range(3)];c.keyframe_insert('location',frame=f);c.keyframe_insert('rotation_euler',frame=f)
            if zz<floor or f-f0>26:break
            f+=1
        c.scale=(0,)*3;c.keyframe_insert('scale',frame=f+1);_lin(c);res.append(c)
    return res
def hide(root):
    """render script"""
    for n in root.get('hide',[]):
        o=bpy.data.objects.get(n)
        if o:o.hide_render=True;o.hide_viewport=True
def _at(K,f):
    if f<=K[0][0]:return K[0][1]
    for (a,u),(b,v) in zip(K,K[1:]):
        if f<=b:t=(f-a)/(b-a);t=t*t*(3-2*t);return u+(v-u)*t
    return K[-1][1]
def _spring(o,K,deg,hz,zeta,end,axis,free=0.):
    """render script"""
    x=v=0.;sub=24;w=2*math.pi*hz;f0,f1=K[0][0]-1,K[-1][0]+16
    for f in range(f0,f1+1):
        if f>f0:
            for i in range(sub):
                g=_at(K,f-1+(i+1)/sub);dt=1/FPS/sub;v+=(w*w*(g-x)-2*zeta*w*v)*dt;x+=v*dt
                if x<0:x=0;v=-v*.32
                if x>1.03:x=1.03;v=-v*.25
        a=math.radians(deg)*x;e=list(o.rotation_euler);e[axis]=a;o.rotation_euler=e;o.keyframe_insert('rotation_euler',index=axis,frame=f)
    _lin(o)
def pull(root,K):
    h=part(root,'handle');_spring(h,[(int(f),v) for f,v in K],h['travel_deg'],h['spring_hz'],h['spring_damping'],0,2)
def outer(root,K):
    h=part(root,'handle_out');_spring(h,[(int(f),v) for f,v in K],h['travel_deg'],h['spring_hz'],h['spring_damping'],0,h['axis_index'])
def lock(root,frame,down=True):
    p=part(root,'lock_pin');z0,z1=(p['z_unlocked'],p['z_locked']) if down else (p['z_locked'],p['z_unlocked'])
    for f,k in((frame-1,0),(frame,.72),(frame+1,1.),(frame+2,.93),(frame+3,1.)):p.location.z=z0+(z1-z0)*k;p.keyframe_insert('location',index=2,frame=f)
    _lin(p)
def strip_outer(door=None,box=((.70,1.975,1.078),(.76,2.202,1.131))):
    """render script"""
    import bmesh
    o=door or bpy.data.objects['DOOR_FL.001'];o.data=o.data.copy();bpy.context.view_layer.update();mw=o.matrix_world.copy();bm=bmesh.new();bm.from_mesh(o.data);bm.verts.ensure_lookup_table();inb=lambda p:all(box[0][i]<p[i]<box[1][i] for i in range(3));seen=set();bad=[]
    for v in bm.verts:
        if v.index in seen or not inb(mw@v.co):continue
        st=[v];seen.add(v.index);I=[v]
        while st:
            for e in st.pop().link_edges:
                for w in e.verts:
                    if w.index not in seen:seen.add(w.index);st.append(w);I.append(w)
        if all(inb(mw@q.co) for q in I):bad+=I
    n=len(bad);bmesh.ops.delete(bm,geom=bad,context='VERTS');bm.to_mesh(o.data);bm.free();return n
