"""render script"""
import bpy,math,random
from mathutils import Vector as V,Matrix,Quaternion,noise as N
from mathutils.bvhtree import BVHTree
import s22 as K
S=bpy.context.scene
def kf(o,f,p=None,q=None,s=None):
    if p is not None: o.location=p;o.keyframe_insert('location',frame=f)
    if q is not None:
        o.rotation_mode='QUATERNION';q=Quaternion(q);l=o.get('_q')
        if l and Quaternion(l).dot(q)<0: q=-q
        o['_q']=list(q);o.rotation_quaternion=q;o.keyframe_insert('rotation_quaternion',frame=f)
    if s is not None: o.scale=(s,s,s) if isinstance(s,(int,float)) else s;o.keyframe_insert('scale',frame=f)
def add(n,d,par=None): o=bpy.data.objects.new(n,d);S.collection.objects.link(o);o.parent=par;return o
def get(n): return bpy.data.objects.get(n)

def real(what='blanket'):
    """render script"""
    import os,json;p=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))+'/cache/22_cloth.json'
    if not os.path.exists(p): return False
    import s22_cloth;return hasattr(s22_cloth,'blanket') and bool(json.load(open(p)).get('phone'))
def blanket(clip,start=1,**k):
    """render script"""
    K.off('羊绒毯');bpy.data.objects['羊绒毯'].hide_viewport=True
    if real(): import s22_cloth;return s22_cloth.blanket(clip,start,**k)
    print('## 用占位毯子');return _fake(clip,**k)
MOUND=((1.10,3.9),(.36,5.3),(-.42,2.9))
def _fake(clip,stop=9999,**k):
    NX,NY=150,64
    def P(i,j,g=-1):
        u=i/NX*2-1;v=j/NY;x=.34+1.14*u;y=-2.60+.48*min(1,v/.72);h=K.smooth((v-.68)/.2);z=.560;m=0
        for n in range(3):
            if n==0: a=math.exp(-(((x-1.10)-(v-.35)*.10)/.13)**2)*K.smooth(v/.10)*(1-K.smooth((v-.60)/.12));H=.125
            elif n==1: a=math.exp(-(((x-.52)+(v-.1)*.52)/.115)**2)*K.smooth(v/.12)*(1-.55*K.smooth((v-.7)/.3));H=.135
            else: a=max(0,1-((x+.45)/.31)**2-((v-.36)/.33)**2)**.62;H=.215
            z+=(H+(.032 if g==n else 0))*a;m+=a
            if n==1: y+=h*.10*a*(1.15 if g==1 else 1)
        z+=.016*N.noise(V((x*6,v*5,2)))+.022*max(0,1-abs(N.noise(V((x*6+v*3,v*2.6-x,7))))*2.4)**3+.010*max(0,1-abs(N.noise(V((x*13-v*5,v*5+x*2,3))))*2.2)**3
        z=z*(1-h)+h*(.55-(v-.7)*.95);y+=h*(.045+.05*max(.1,.6+N.noise(V((x*2.3,4,4))))*(.5+.5*math.sin(x*23+6*N.noise(V((x*1.9,1,0))))));return V((x+.03*h*N.noise(V((x*3,1,1))),y,z))
    F=[(j*(NX+1)+i,(j+1)*(NX+1)+i,(j+1)*(NX+1)+i+1,j*(NX+1)+i+1) for j in range(NY) for i in range(NX)]
    me=bpy.data.meshes.new('毯占位');me.from_pydata([P(i,j) for j in range(NY+1) for i in range(NX+1)],[],F);uv=me.uv_layers.new(name='UVMap')
    for l in me.loops: j,i=divmod(l.vertex_index,NX+1);uv.data[l.index].uv=(i/NX*2.3,j/NY*1.0)
    me.shade_smooth();me.materials.append(bpy.data.objects['羊绒毯'].data.materials[0]);o=add('毯占位',me);o.shape_key_add(name='B')
    try: import s22_cloth;me.materials[0]=s22_cloth._material()
    except Exception: pass
    if clip=='sleep':
        for g,(_,per) in enumerate(MOUND):
            s=o.shape_key_add(name='in%d'%g)
            for j in range(NY+1):
                for i in range(NX+1): s.data[j*(NX+1)+i].co=P(i,j,g)
            for f in range(1,S.frame_end+1): t=(min(f,stop)/30/per+g*.3)%1;s.value=K.smooth(t/.4) if t<.4 else 1-K.smooth((t-.4)/.55);s.keyframe_insert('value',frame=f)
    else:
        for n in range(0,111,5):
            s=o.shape_key_add(name=str(n));t=n/30;fall=min(1,(t/1.0)**1.6)
            for j in range(NY+1):
                for i in range(NX+1):
                    u=i/NX*2-1;v=j/NY*2-1;r=math.hypot(u,v);a=V((.1+u*.80,-.75-.75*(1-fall)+v*.55,1.10-.28*r*r+.14*math.sin(u*4.5+t*6)+.09*math.sin(v*5-t*5)))
                    b=V((.1+u*.62,-.75+v*.50,.035+.15*max(0,1-r)+.07*abs(N.noise(V((u*3,v*3,4))))+.07*max(0,1-abs(N.noise(V((u*2.4+v,v*2-u,2))))*2)**2));w=K.smooth(min(1,max(0,fall*1.15-r*.05+.02)));s.data[j*(NX+1)+i].co=a.lerp(b,w)
            for f,x in((n-4,0),(n+1,1),(n+6,0)):
                if n==110 and f>n+1: continue
                s.value=x;s.keyframe_insert('value',frame=f)
    a=o.modifiers.new('t','SOLIDIFY');a.thickness=.007;a=o.modifiers.new('s','SUBSURF');a.levels=0;a.render_levels=1;return o
def tree(o,f=None):
    """render script"""
    if o.get('s22'):
        import s22_cloth as C
        P=C.positions(o,S.frame_current if f is None else f);ny,nx=P.shape[:2];return BVHTree.FromPolygons([V(q) for q in P.reshape(-1,3).tolist()],[(j*nx+i,j*nx+i+1,(j+1)*nx+i+1,(j+1)*nx+i) for j in range(ny-1) for i in range(nx-1)])
    if f is not None: S.frame_set(f)
    dg=bpy.context.evaluated_depsgraph_get();e=o.evaluated_get(dg);me=e.to_mesh();mw=e.matrix_world.copy();me.calc_loop_triangles()
    t=BVHTree.FromPolygons([mw@v.co for v in me.vertices],[tuple(x.vertices) for x in me.loop_triangles]);e.to_mesh_clear();return t
LIFT=.0045
def down(t,x,y,z=2.2):
    h=t.ray_cast(V((x,y,z)),V((0,0,-1)));return (h[0],h[1] if h[1].z>0 else -h[1]) if h[0] else None
def axes(z,up,roll=0):
    """render script"""
    z=z.normalized();y=(up-z*up.dot(z)).normalized();x=y.cross(z);return Matrix((x,y,z)).transposed().to_quaternion()@Quaternion((0,0,1),math.radians(roll))

def phone():
    """render script"""
    r=K.blackphone()
    if not r: raise RuntimeError('没有 cluster/hero/blackphone.blend')
    p=add('PHONE22',None);p.rotation_mode='QUATERNION';r.parent=p;r.matrix_parent_inverse=Matrix();r.location=(0,0,-.0055);r.rotation_mode='XYZ';r.rotation_euler=(0,0,0);c=V((0,.0175,.0052))
    d=bpy.data.lights.new('LCD','AREA');d.shape='RECTANGLE';d.size=.020;d.size_y=.014;d.color=(.30,1,.62);d.energy=0;l=add('LCD',d,p);l.location=c+V((0,0,.0035));l.rotation_euler=(math.pi,0,0);l.visible_camera=False;l.visible_glossy=False
    def lit(ks,k=1):
        for f,v in ks: r['lcd']=float(v);r.keyframe_insert('["lcd"]',frame=f);d.energy=.010*k*v;d.keyframe_insert('energy',frame=f)
    return p,c,lit
REST=(V((.70,-1.15,.0285)),Matrix.Rotation(math.radians(152),3,'Z').to_quaternion())

def water():
    m=bpy.data.materials.get('S22_水')
    if m: return m
    m=K.mat('S22_水',(.96,.98,1),.02);p=m.node_tree.nodes['Principled BSDF'];p.inputs['Transmission Weight'].default_value=1;p.inputs['IOR'].default_value=1.33;return m
def bead(n,r,flat=1,par=None):
    import bmesh
    me=bpy.data.meshes.new(n);b=bmesh.new();bmesh.ops.create_icosphere(b,subdivisions=3,radius=r)
    for v in b.verts: v.co.z*=flat
    b.to_mesh(me);b.free();me.shade_smooth();me.materials.append(water());return add(n,me,par)
def scale_mat():
    """render script"""
    sm=bpy.data.materials.new('S22_鱼鳞');sm.use_nodes=True;nt=sm.node_tree;N_=nt.nodes.new;L=nt.links.new;p=nt.nodes['Principled BSDF']
    for a,b in(('Metallic',.45),('Roughness',.20),('Specular IOR Level',.8),('Coat Weight',.6),('Coat Roughness',.06),('Thin Film Thickness',260),('Thin Film IOR',1.36),('Alpha',.66)): p.inputs[a].default_value=b
    at=N_('ShaderNodeUVMap');at.uv_map='R';sp=N_('ShaderNodeSeparateXYZ');L(at.outputs[0],sp.inputs[0])
    nz=N_('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=5;L(at.outputs[0],nz.inputs['Vector'])
    def m(op,a,b=None,c=None):
        q=N_('ShaderNodeMath');q.operation=op
        for i,v in enumerate((a,b,c)):
            if v is None: continue
            if hasattr(v,'is_output'): L(v,q.inputs[i])
            else: q.inputs[i].default_value=v
        return q.outputs[0]
    ring=m('SINE',m('MULTIPLY_ADD',sp.outputs[0],104.,m('MULTIPLY',nz.outputs[0],14.)));ray=m('POWER',m('ABSOLUTE',m('SINE',m('MULTIPLY',sp.outputs[1],22.))),6.)
    h=m('ADD',m('MULTIPLY',ring,.5),m('MULTIPLY',ray,-.6));bp=N_('ShaderNodeBump');bp.inputs['Strength'].default_value=.6;bp.inputs['Distance'].default_value=.00006;L(h,bp.inputs['Height']);L(bp.outputs[0],p.inputs['Normal'])
    r=N_('ShaderNodeValToRGB');e=r.color_ramp.elements;e[0].position=.2;e[0].color=(.34,.37,.36,1);e[1].position=.8;e[1].color=(.80,.83,.84,1);L(nz.outputs[0],r.inputs[0]);mr=N_('ShaderNodeMix');mr.data_type='RGBA';mr.blend_type='MULTIPLY';mr.inputs[0].default_value=1;L(r.outputs[0],mr.inputs[6])
    rg=m('MULTIPLY_ADD',ring,.16,.84);cb=N_('ShaderNodeCombineColor');[L(rg,cb.inputs[i]) for i in range(3)];L(cb.outputs[0],mr.inputs[7]);L(mr.outputs[2],p.inputs['Base Color'])

    side=m('MULTIPLY',m('COSINE',sp.outputs[1]),sp.outputs[0]);al=m('MULTIPLY_ADD',side,-.24,.62);rim=m('POWER',sp.outputs[0],14.);L(m('MINIMUM',m('MULTIPLY_ADD',rim,.22,al),1.),p.inputs['Alpha']);return sm
def scale_mesh(seed=1):
    """render script"""
    r=random.Random(seed);n=72;K_=9;ph=r.uniform(0,6);asp=r.uniform(1.12,1.3);cu=r.uniform(.16,.30);ax=r.uniform(-.6,.6);vs=[];uv=[]
    for i in range(K_+1):
        a=max(.02,i/K_)
        for k in range(n):
            t=2*math.pi*k/n;c,q=math.cos(t),math.sin(t);R_=1+.035*math.sin(2*t+ph)+.02*math.sin(5*t+ph*2)
            if c<-.25: R_*=1-.10*K.smooth((-c-.25)/.4)+.045*math.cos(t*11)*K.smooth((-c-.25)/.3)
            x=c*a*R_*asp-.12*a;y=q*a*R_;d=x*math.sin(ax)+y*math.cos(ax);vs.append((x,y,-cu*(d*d)-.10*a*a+.018*a*a*math.sin(3*t+ph)));uv.append((a*R_,t))
    fs=[(i*n+k,(i+1)*n+k,(i+1)*n+(k+1)%n,i*n+(k+1)%n) for i in range(K_) for k in range(n)]+[tuple(range(n))[::-1]];m=bpy.data.meshes.new('鱼鳞');m.from_pydata(vs,[],fs);u=m.uv_layers.new(name='R')
    for f in m.polygons:
        ks=[uv[v] for v in f.vertices];w=len(ks)==4 and any(x[1]>5.5 for x in ks)
        for l,x in zip(f.loop_indices,ks): u.data[l].uv=(x[0],x[1]+(6.28319 if w and x[1]<1 else 0))
    m.shade_smooth();return m
def stain(o,name):
    """render script"""
    e=add(name,None);e.empty_display_size=.02;e.scale=(.0001,)*3
    M=[m for m in bpy.data.materials if m.name.startswith('羊绒') and m.name!='羊绒毛尖'] if o.get('s22') else [x.material for x in o.material_slots if x.material]
    for m in M:
        if not m.use_nodes: continue
        nt=m.node_tree;p=next((n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'),None)
        if not p: continue
        c=nt.nodes.new('ShaderNodeTexCoord');c.object=e;ln=nt.nodes.new('ShaderNodeVectorMath');ln.operation='LENGTH';nz=nt.nodes.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=2.2;ad=nt.nodes.new('ShaderNodeMath');ad.operation='MULTIPLY_ADD';ad.inputs[1].default_value=.55
        nt.links.new(c.outputs['Object'],ln.inputs[0]);nt.links.new(c.outputs['Object'],nz.inputs['Vector']);nt.links.new(nz.outputs[0],ad.inputs[0]);nt.links.new(ln.outputs['Value'],ad.inputs[2])
        r=nt.nodes.new('ShaderNodeMapRange');r.interpolation_type='SMOOTHSTEP';r.inputs[1].default_value=.95;r.inputs[2].default_value=1.4;r.inputs[3].default_value=.66;r.inputs[4].default_value=1;nt.links.new(ad.outputs[0],r.inputs[0])
        mx=nt.nodes.new('ShaderNodeMix');mx.data_type='RGBA';mx.blend_type='MULTIPLY';mx.inputs[0].default_value=1;b=p.inputs['Base Color']
        if b.is_linked: nt.links.new(b.links[0].from_socket,mx.inputs[6])
        else: mx.inputs[6].default_value=b.default_value
        nt.links.new(r.outputs[0],mx.inputs[7]);nt.links.new(mx.outputs[2],b)
    return e
def dust(box,n=110,seed=4,r0=.0005,r1=.0011):
    a,b=box;r=random.Random(seed);m=K.mat('S22_灰尘',(.9,.92,1),.8);m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=.25;import bmesh
    me=bpy.data.meshes.new('灰尘');bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=1,radius=1);bm.to_mesh(me);bm.free();me.materials.append(m)
    for i in range(n):
        o=add('灰尘',me);z=r.uniform(r0,r1);o.scale=(z,z*r.uniform(.4,1),z);p=V([r.uniform(a[k],b[k]) for k in range(3)]);v=V((r.uniform(.004,.012),r.uniform(-.004,.004),r.uniform(-.008,.002)))
        for f in range(1,S.frame_end+12,12): t=f/30;o.location=p+v*t+V((N.noise(V((i,t*.3,0))),N.noise(V((i,t*.3,5))),N.noise(V((i,t*.3,9)))))*.03;o.keyframe_insert('location',frame=f)
        o.visible_shadow=False

POSE={}
def cuts(cam,segs,hand=.25,seed=1):
    """render script"""
    cam.rotation_mode='QUATERNION';pq=None;POSE.clear()
    def pose(f,ks,roll):
        F=[k[0] for k in ks];t=f/30;n=K.noise
        g=lambda i:K._spl([V(k[i]) if i<3 else V((k[3],0,0)) for k in ks],F,f)
        p=g(1);a=g(2);d=(a-p).length;p=p+V((n(seed,t*.5),n(seed+1,t*.55),n(seed+2,t*.6)))*.010*hand*min(1,d);q=(a-p).to_track_quat('-Z','Y')@Quaternion((0,0,1),math.radians(roll)+.004*hand*n(seed+5,t*.5))@Quaternion((1,0,0),.0030*hand*n(seed+3,t*.8))@Quaternion((0,1,0),.0030*hand*n(seed+4,t*.7));return p,q,g(3).x
    for i,(a,b,ks,roll) in enumerate(segs):
        fr=[a-.5 if i else 0,*range(a,b+1),b+.49 if i<len(segs)-1 else b+1]
        for f in fr:
            p,q,l=pose(f,ks,roll)
            if pq and pq.dot(q)<0: q=-q
            pq=q.copy();cam.location=p;cam.rotation_quaternion=q;cam.data.lens=l;POSE[f]=(p.copy(),q@V((0,0,-1)),l)
            for o,c in((cam,'location'),(cam,'rotation_quaternion'),(cam.data,'lens')): o.keyframe_insert(c,frame=f)
def focus(cam,ks,end):
    """render script"""
    d=cam.data.dof;d.use_dof=True;d.aperture_ratio=1.33;d.aperture_blades=0
    for i,(a,b,pts,dep) in enumerate(ks):
        for f in sorted({a-.5 if i else 0,*range(a,b+1,3),b,b+.49 if i<len(ks)-1 else b+1}):
            p,fw,l=POSE[f if f in POSE else round(f)];P=[(k,q(f) if callable(q) else V(q)) for k,q in pts];z=max(.05,(V(K.ev(f,P))-p).dot(fw))
            d.focus_distance=z;d.aperture_fstop=max(1.6,min(22,dep*l**2/(2*.025*z*1000)));d.keyframe_insert('focus_distance',frame=f);d.keyframe_insert('aperture_fstop',frame=f)
    S.frame_set(1)
def lights(take,cam,segs,**k):
    """render script"""
    import s22_light as G
    G.day(cam,take=take,haze=False,**k);A=[]
    for i,(f0,p,to,e,sz) in enumerate(segs):
        e*=.18
        a=K.area(p,to,e,sz,(.72,.86,1),'雪光%d'%i);A.append(a);f1=segs[i+1][0] if i+1<len(segs) else None
        for f,v in(([(f0-.51,0),(f0-.5,e)] if i else [(0,e)])+([(f1-.51,e),(f1-.5,0)] if f1 else [])): a.data.energy=v;a.data.keyframe_insert('energy',frame=f)
    return G,A
def finish_look(skip=()):
    import look
    look.wear(.6,skip=('羊绒','毯','流苏','鱼鳞','灰尘','水','blackphone','丝绒',*skip))

def floor_clear():
    """render script"""
    bpy.context.view_layer.update()
    for o in S.objects:
        if o.name.startswith('杂志') and o.matrix_world.translation.z<.15: o.hide_render=o.hide_viewport=True

def sofa_dark():
    """render script"""
    if K.prop('sofa22',replace=()):
        for o in bpy.data.collections['长沙发'].all_objects: o.hide_render=o.hide_viewport=True
        return
    for n,c in(('rm_浅灰丝绒',(.040,.046,.056)),('rm_米色绒',(.16,.14,.115)),('rm_灰蓝绒',(.03,.05,.07))):
        m=bpy.data.materials.get(n)
        if not m: continue
        nt=m.node_tree;p=next(x for x in nt.nodes if x.type=='BSDF_PRINCIPLED')
        for k in('Base Color','Roughness','Normal'):
            for l in list(p.inputs[k].links): nt.links.remove(l)
        p.inputs['Base Color'].default_value=(*c,1);p.inputs['Roughness'].default_value=.85;p.inputs['Specular IOR Level'].default_value=.15;p.inputs['Sheen Weight'].default_value=.55;p.inputs['Sheen Roughness'].default_value=.32;p.inputs['Sheen Tint'].default_value=(.75,.82,.9,1)
        tc=nt.nodes.new('ShaderNodeTexCoord');a=nt.nodes.new('ShaderNodeTexNoise');a.inputs['Scale'].default_value=900;a.inputs['Detail'].default_value=2;b=nt.nodes.new('ShaderNodeTexNoise');b.inputs['Scale'].default_value=38;b.inputs['Detail'].default_value=5
        x=nt.nodes.new('ShaderNodeBump');x.inputs['Strength'].default_value=.35;x.inputs['Distance'].default_value=.004;y=nt.nodes.new('ShaderNodeBump');y.inputs['Strength'].default_value=.5;y.inputs['Distance'].default_value=.0006
        for g in(a,b): nt.links.new(tc.outputs['Object'],g.inputs['Vector'])
        nt.links.new(b.outputs[0],x.inputs['Height']);nt.links.new(a.outputs[0],y.inputs['Height']);nt.links.new(x.outputs[0],y.inputs['Normal']);nt.links.new(y.outputs[0],p.inputs['Normal'])

def path(o):
    """render script"""
    import text3d as T
    c={x.array_index:x for x in T._fc(o) if x.data_path=='location'};return lambda f:V([c[i].evaluate(f) for i in range(3)])

def fur(B,cam,frames,total=450000):
    """render script"""
    import sys
    if any(a.endswith(('check.py','motion.py')) for a in sys.argv): return
    import s22_cloth as C;C.fur(B,cam,frames=frames,total=total)

def lamp_at(t,p,cam_dir,dist=1.1,side=(60,150),west=True):
    """render script"""
    p=V(p);base=math.atan2(cam_dir[1],cam_dir[0]);best=None
    for el in range(14,72,4):
        for a in range(side[0],side[1]+1,10):
            for sg in(1,-1):
                A_=base+sg*math.radians(a);e=math.radians(el);d=V((math.cos(A_)*math.cos(e),math.sin(A_)*math.cos(e),math.sin(e)));n=0
                for j in range(9):
                    q=p+V((.012*math.cos(j),.012*math.sin(j),.012)) if j else p+V((0,0,.012));n+=t.ray_cast(q,d,dist)[0] is None
                sc=n/9*2-el/60-(d.x*.5 if west else 0)-abs(a-115)/150
                if best is None or sc>best[0]: best=(sc,p+d*dist,el,sg*a,n)
    print('## 灯位',[round(x,2) for x in best[1]],'仰角',best[2],'离镜头',best[3],'通',best[4],'/9');return best[1]

def fine_weave(k=4.):
    """render script"""
    m=bpy.data.materials.get('羊绒_面')
    if not m: return
    for n in m.node_tree.nodes:
        if n.type=='MAPPING': n.inputs['Scale'].default_value=[x*k for x in n.inputs['Scale'].default_value[:2]]+[1]
        elif n.type=='BUMP': n.inputs['Distance'].default_value/=k*.8
        elif n.type=='NORMAL_MAP': n.inputs['Strength'].default_value=1.1
