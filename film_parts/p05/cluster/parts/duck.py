

import bpy,math,os,random
from mathutils import Vector as V,Matrix,Euler,noise
HERE=os.path.dirname(os.path.abspath(__file__));G=9.81;OILZ=.8465
def _ease(id_,kind='LINEAR'):
    ad=id_.animation_data
    if ad and ad.action:
        for ly in ad.action.layers:
            for st in ly.strips:
                for b in st.channelbags:
                    for fc in b.fcurves:
                        for k in fc.keyframe_points:k.interpolation=kind
def fit(shop='烧腊店.002',back=.02,door=1.0,wall=.42):
    """render script"""
    import bmesh
    o=bpy.data.objects[shop];me=o.data=o.data.copy();nm=[m.name.split('.')[0] for m in me.materials];M=o.matrix_world;P=[M@v.co for v in me.vertices];ylo=min(p.y for p in P);yhi=max(p.y for p in P)
    side=1 if sum(p.x for p in P)<0 else -1
    bm=bmesh.new();bm.from_mesh(me);kill=[]
    for f in bm.faces:
        c=M@f.calc_center_median();n=nm[f.material_index];ind=(yhi-c.y if side>0 else c.y-ylo)<door-.03
        if n in('烤鸭皮','豉油鸡','叉烧','砧板','烧腊灯管') or not ind and(n=='橱窗玻璃' or n=='不锈钢' and c.z>.775 or n=='卷帘盒' and c.z<2.62 and c.z>.3):kill.append(f)
    bmesh.ops.delete(bm,geom=kill,context='FACES');bm.to_mesh(me);bm.free();suf=shop[len('烧腊店'):]
    for i,m in enumerate(me.materials):
        if wall<1 and m.name.split('.')[0] in('烧腊瓷砖','塑料白'):
            m=m.copy();m.name='烧腊里墙_LOOK';me.materials[i]=m;t=m.node_tree;b=next(x for x in t.nodes if x.type=='BSDF_PRINCIPLED').inputs['Base Color'];q=t.nodes.new('ShaderNodeMix');q.data_type='RGBA';q.blend_type='MULTIPLY';q.inputs[0].default_value=1;q.inputs[7].default_value=(wall,wall*.82,wall*.58,1)
            if b.is_linked:t.links.new(b.links[0].from_socket,q.inputs[6])
            else:q.inputs[6].default_value=b.default_value
            t.links.new(q.outputs[2],b)
    for n in('烧腊顶','烧腊后'):
        l=bpy.data.objects.get(n+suf)
        if l:l.data=l.data.copy();l.data.energy*=back
    return o
def window(loc=(0,0,0),rot=(0,0,0),power=1.,frames=None,seed=1):
    S=bpy.context.scene;N=int(frames or S.frame_end);old=set(bpy.data.objects)
    with bpy.data.libraries.load(HERE+'/duck.blend') as(a,b):b.collections=['烧腊橱窗']
    c=b.collections[0];S.collection.children.link(c);O={o.name.split('.')[0]:o for o in c.objects};root=O['烧腊橱窗'];root.location=loc;root.rotation_euler=rot;rnd=random.Random(seed)
    for o in c.objects:
        if o.type=='LIGHT':o.data.energy*=power

    hang=[o for o in c.objects if o.name.startswith('挂_')];hang.sort(key=lambda o:-o.location.x);R={}
    for i,e in enumerate(hang):
        k=e.name[2:].split('.')[0];bird=k[:4]in('duck','chic');amp=(.42 if k[:4]=='duck' else .16) if bird else(.05 if k[:4]=='pork' else .22);w=rnd.uniform(.50,.85);ph=rnd.uniform(0,6.28);y0=e['yaw'];off=math.sin(ph)
        rf=lambda f,y0=y0,amp=amp,w=w,ph=ph,off=off,i=i:Euler((.016*noise.noise(V((f*.021,i*3.1,1)))+.006*math.sin(f/30*3.6+ph),.018*noise.noise(V((f*.019,i*3.1,9)))+.005*math.sin(f/30*3.9+ph*2),y0+amp*(math.sin(w*f/30+ph)-off)*.8+amp*.25*noise.noise(V((f*.012,i,5)))))
        R[e.name]=rf
        for f in [*range(0,N+1,4),N+1]:e.rotation_euler=rf(f);e.keyframe_insert('rotation_euler',frame=f)

    me=bpy.data.meshes.get('油滴_掉')
    if not me:
        import bmesh
        bm=bmesh.new();bmesh.ops.create_uvsphere(bm,u_segments=14,v_segments=10,radius=.0025)
        for v in bm.verts:
            if v.co.z>0:t=v.co.z/.0025;v.co.x*=1-.5*t*t;v.co.y*=1-.5*t*t;v.co.z*=1.5
        me=bpy.data.meshes.new('油滴_掉');bm.to_mesh(me);bm.free();me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));me.materials.append(next(m for m in bpy.data.materials if m.name.startswith('油珠_水_LOOK')))
    for i,e in enumerate(hang):
        d=bpy.data.objects.new('油滴',me);c.objects.link(d);d.parent=root;tip=V(e['tip']);f=-rnd.randint(0,90);per=(95,150) if 'duck' in e.name else (170,320)
        at=lambda g,e=e,tip=tip:e.location+R[e.name](g).to_matrix()@tip
        while f<N:
            P=rnd.randint(*per);rel=f+P
            for q in range(0,P,5):
                t=q/P;s=.15+.85*t**1.5;d.scale=(s,s,s*(1+.5*max(0,t-.8)/.2));d.location=at(f+q)-V((0,0,.0025*s+.002*t));[d.keyframe_insert(p,frame=f+q) for p in('scale','location')]
            p=at(rel)-V((0,0,.0055));T=math.sqrt(max(0,2*(p.z-OILZ)/G))*30;d.scale=(1,1,1.5)
            for q in range(0,int(T)+1):d.location=(p.x,p.y,p.z-.5*G*(q/30)**2);d.keyframe_insert('location',frame=rel+q);d.scale=(.85,.85,1.15+.02*q);d.keyframe_insert('scale',frame=rel+q)
            d.scale=(.001,)*3;d.location=(p.x,p.y,OILZ-.004);g=rel+int(T)+1;[d.keyframe_insert(q,frame=g) for q in('scale','location')];f=g+rnd.randint(6,30);d.location=at(f);[d.keyframe_insert(q,frame=f-1) for q in('scale','location')]
        _ease(d)

    for o in [o for o in c.objects if o.name.startswith('溜水珠')]:
        x,y,z=o.location;f=-rnd.randint(0,60);z1=z
        while f<=N:
            o.location=(x,y,z1);o.keyframe_insert('location',frame=f);f+=rnd.randint(25,80);o.keyframe_insert('location',frame=f);f+=rnd.randint(5,16);z1-=rnd.uniform(.015,.075);x+=rnd.uniform(-.002,.002)
            if z1<.90:z1=z
            if z1==z:o.location=(x,y,.80);o.keyframe_insert('location',frame=f);o.location=(x,y,z1);f+=1
        _ease(o)

    m=next(m for m in bpy.data.materials if m.name.startswith('热气_LOOK'));t=m.node_tree;u=t.nodes['UP'].inputs['Location'];w=t.nodes['W'].inputs['W']
    for f in(0,N+1):u.default_value=(0,0,-.23*f/30);u.keyframe_insert('default_value',frame=f);w.default_value=.22*f/30;w.keyframe_insert('default_value',frame=f)
    _ease(t);S.frame_set(S.frame_current);return root
