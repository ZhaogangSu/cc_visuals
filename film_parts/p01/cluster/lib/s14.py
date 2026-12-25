"""render script"""
import bpy,math,random,os
from mathutils import Vector,Matrix
import st139 as S
O=bpy.data.objects;C=bpy.data.collections
CAR=Vector((-.2,2.0,.03)); YUK=Vector((-.2,11.24,.03))
def car(x,y,z): return tuple(CAR+Vector((x,y,z)))
def show(name,frame,on=True):
    """render script"""
    o=O[name] if isinstance(name,str) else name
    for f,h in((frame-1,on),(frame,not on)): o.hide_render=h;o.hide_viewport=False;o.keyframe_insert('hide_render',frame=max(0,f))
    S.linear(o,True)
_M={}
def _snowmat(k):
    if k not in _M: _M[k]=S.mat('foot_'+k,{'rim':(.72,.74,.78),'pit':(.10,.10,.115)}[k],.7 if k=='rim' else .25)
    return _M[k]
def _shoe(kind,size):
    n=f'SHOE_{kind}_{size:.2f}'
    if n in bpy.data.meshes: return bpy.data.meshes[n]
    r=random.Random(n);N=36;V=[];F=[];me=bpy.data.meshes.new(n)
    def out(a,s):
        t=math.sin(a);w=.36*(1-.22*math.exp(-((t+.15)/.25)**2))*(1.08 if t>0 else .92)*(.82 if kind=='sneaker' else 1.);return Vector((math.cos(a)*w*.5*s,t*.5*s,0))
    rings=[(1.38,.000),(1.20,.016),(1.05,.013),(.96,.002),(.0,.0015)]
    for s,z in rings[:-1]:
        for i in range(N):
            a=2*math.pi*i/N;j=1+.07*(r.random()-.5)*(s>1);p=out(a,s*j)*size;V.append((p.x,p.y,z*(.6+.8*r.random()) if s>1 else z))
    c=len(V);V.append((0,0,.0015))
    for k in range(3):
        for i in range(N): F.append((k*N+i,k*N+(i+1)%N,(k+1)*N+(i+1)%N,(k+1)*N+i))
    for i in range(N): F.append((3*N+i,3*N+(i+1)%N,c))
    me.from_pydata(V,[],F);me.materials.append(_snowmat('rim'));me.materials.append(_snowmat('pit'))
    for i,p in enumerate(me.polygons): p.material_index=int(i>=2*N);p.use_smooth=True
    return me
def feet(path,start,every=13,stride=.68,size=.31,kind='boot',width=.11,seed=1,z=None,frames=None):
    """render script"""
    r=random.Random(seed);P=[Vector((p[0],p[1])) for p in path];seg=[(P[i],P[i+1],(P[i+1]-P[i]).length) for i in range(len(P)-1)];L=sum(s[2] for s in seg);n=int(L/stride)+1;res=[]
    real='真地面' in bpy.data.objects
    if real:
        import real14 as RL;pts=[]
        for i in range(n):
            d=min(i*stride,L-.001)
            for a,b,l in seg:
                if d<=l: break
                d-=l
            pts.append(tuple(a+(b-a).normalized()*d))
        RL.level(pts)
    for i in range(n):
        d=min(i*stride,L-.001);
        for a,b,l in seg:
            if d<=l: break
            d-=l
        t=(b-a).normalized();q=a+t*d;sd=1 if i%2 else -1;q=q+Vector((-t.y,t.x))*sd*width+Vector((r.uniform(-.03,.03),r.uniform(-.03,.03)))
        if real:
            f=frames[i] if frames else start+int(i*every+r.uniform(-1,1));o=RL.footprint(q.x,q.y,math.atan2(t.y,t.x)-math.pi/2+sd*-.13+r.uniform(-.08,.08),size,kind,f,seed*100+i);res.append((o,f,(q.x,q.y)));continue
        o=bpy.data.objects.new(f'foot_{seed}_{i}',_shoe(kind,size));bpy.context.scene.collection.objects.link(o)
        g=S.ground(q.x,q.y,1.0) if z is None else z
        o.location=(q.x,q.y,g+.002);o.rotation_euler=(0,0,math.atan2(t.y,t.x)-math.pi/2+sd*-.13+r.uniform(-.08,.08))
        f=frames[i] if frames else start+int(i*every+r.uniform(-1,1));res.append((o,f,(q.x,q.y)));o.scale=(1,1,.05);o.keyframe_insert('scale',frame=f);o.scale=(1,1,1);o.keyframe_insert('scale',frame=f+3);show(o,f)
    if real: RL.commit()
    return res

TORCH_REST=((1.42,1.72,.108),(0,0,math.radians(28)))
def _prop_file(name): return os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','props',name+'.blend')
def prop(name,loc=(0,0,0),rot=(0,0,0),parent=None,scale=1.):
    """render script"""
    with bpy.data.libraries.load(_prop_file(name),link=False) as (a,b): b.collections=[name]
    col=b.collections[0];P=list(col.all_objects);c=bpy.context.scene.collection
    tops=[o for o in P if o.parent not in P];root=next((o for o in tops if o.name.split('.')[0]==name),tops[0])
    if name=='flashlight' and parent and any(q.name.endswith('_lens') for q in parent.children):
        for o in [o for o in P if o.name.split('.')[0]=='反光杯和灯珠']: P.remove(o);bpy.data.objects.remove(o)
    for o in P: c.objects.link(o)
    bpy.data.collections.remove(col);root.parent=parent;root.matrix_parent_inverse.identity();root.location=loc;root.rotation_euler=rot;root.scale=(scale,)*3;return root
def prop_part(root,name): return next(o for o in [root,*root.children_recursive] if o.name==name or o.name.rsplit('.',1)[0]==name)
def _torch_real(root,name):
    """render script"""
    with bpy.data.libraries.load(_prop_file('flashlight'),link=False) as (a,b): b.collections=['flashlight']
    col=b.collections[0];P=[o for o in col.all_objects if o.type=='MESH'];E=[o for o in col.all_objects if o.type!='MESH'];c=bpy.context.scene.collection
    lens=next(o for o in P if o.name.split('.')[0]=='反光杯和灯珠');body=[o for o in P if o is not lens]
    for o in P: o.parent=None;o.matrix_parent_inverse.identity();c.objects.link(o)
    rest=[o.name for o in body[1:]]
    with bpy.context.temp_override(active_object=body[0],object=body[0],selected_objects=body,selected_editable_objects=body): bpy.ops.object.join()
    for n in rest:
        if n in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[n])
    for o,n in((body[0],'_body'),(lens,'_lens')): o.name=o.data.name=name+n;o.parent=root
    lens.visible_shadow=False;m=lens.data.materials[0];m.name=name+'_lens'
    for o in E: bpy.data.objects.remove(o)
    bpy.data.collections.remove(col);return m.node_tree.nodes['EMIT'].inputs[1]
def torch(loc=None,rot=None,energy=60,name='TORCH'):
    """render script"""
    c=bpy.context.scene.collection;root=bpy.data.objects.new(name,None);c.objects.link(root);root.empty_display_size=.05
    if os.path.exists(_prop_file('flashlight')): sock=_torch_real(root,name)
    else:
        me=bpy.data.meshes.new(name);V=[];F=[];N=28
        pr=[(.135,.0),(.135,.017),(.128,.019),(.05,.019),(.048,.0175),(-.055,.0175),(-.075,.024),(-.082,.029),(-.128,.029),(-.133,.0275),(-.133,.024),(-.112,.012)]
        for y,q in pr:
            for i in range(N): a=2*math.pi*i/N;k=q*(1+(.02 if (i%2 and -.055<y<.129) else 0));V.append((k*math.cos(a),y,k*math.sin(a)))
        for j in range(len(pr)-1):
            for i in range(N): F.append((j*N+i,j*N+(i+1)%N,(j+1)*N+(i+1)%N,(j+1)*N+i))
        me.from_pydata(V,[],F);me.materials.append(S.mat('torch_body',(.012,.012,.014),.32));me.update()
        for p in me.polygons:p.use_smooth=True
        b=bpy.data.objects.new(name+'_body',me);c.objects.link(b);b.parent=root
        lm=bpy.data.materials.new(name+'_lens');lm.use_nodes=True;nt=lm.node_tree;nt.nodes.clear();e=nt.nodes.new('ShaderNodeEmission');o=nt.nodes.new('ShaderNodeOutputMaterial');nt.links.new(e.outputs[0],o.inputs[0]);e.inputs[0].default_value=(1,.93,.80,1);e.inputs[1].default_value=9
        d=bpy.data.meshes.new(name+'_lens');r=.0245;d.from_pydata([(0,-.1325,0)]+[(r*math.cos(2*math.pi*i/N),-.1325,r*math.sin(2*math.pi*i/N)) for i in range(N)],[],[(0,1+i,1+(i+1)%N) for i in range(N)]);d.materials.append(lm)
        l=bpy.data.objects.new(name+'_lens',d);c.objects.link(l);l.parent=root;l.visible_shadow=False;sock=e.inputs[1]
    ld=bpy.data.lights.new(name+'_beam','SPOT');ld.energy=energy;ld.color=(1,.93,.82);ld.spot_size=math.radians(34);ld.spot_blend=.55;ld.shadow_soft_size=.02
    s=bpy.data.objects.new(name+'_beam',ld);c.objects.link(s);s.parent=root;s.location=(0,-.15,0);s.rotation_euler=(math.radians(-90),0,0)
    if loc is not None: root.location=loc
    if rot is not None: root.rotation_euler=rot
    return root,s,sock
def orange_snow(level=1.,center=(1.45,2.0),r=.75,seed=4):
    """render script"""
    if '真地面' in bpy.data.objects:
        import real14 as RL;return RL.orange_stain(level,center,r,seed)
    rnd=random.Random(seed);V=[];F=[]
    for k in range(520):
        a=rnd.uniform(0,6.283);d=r*abs(rnd.gauss(0,.45));x=center[0]+math.cos(a)*d*.75;y=center[1]+math.sin(a)*d*1.5;q=rnd.uniform(.004,.028)*(1.6 if d<r*.3 else 1);z=S.ground(x,y,1.)+.003+k*2e-6;n=9;b=len(V);V.append((x,y,z))
        for i in range(n):
            t=6.283*i/n;u=q*rnd.uniform(.6,1.25);V.append((x+math.cos(t)*u,y+math.sin(t)*u,z))
        F+=[(b,b+1+i,b+1+(i+1)%n) for i in range(n)]
    me=bpy.data.meshes.new('ORANGE_SNOW');me.from_pydata(V,[],F);m=S.mat('orange_snow',(.62,.13,.012),.35);nt=m.node_tree;pb=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    if not pb.inputs['Alpha'].is_linked:
        oi=nt.nodes.new('ShaderNodeObjectInfo');mu=nt.nodes.new('ShaderNodeMath');mu.operation='MULTIPLY';mu.inputs[1].default_value=.8;nt.links.new(oi.outputs['Alpha'],mu.inputs[0]);nt.links.new(mu.outputs[0],pb.inputs['Alpha'])
    me.materials.append(m);o=bpy.data.objects.new('ORANGE_SNOW',me);bpy.context.scene.collection.objects.link(o);o.color=(1,1,1,level);return o
