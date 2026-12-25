"""render script"""
import bpy,os
F=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','props','night_places.blend'))
def bring(names):
    with bpy.data.libraries.load(F,link=False) as (a,b): b.collections=[n for n in names if n in a.collections]
    miss=set(names)-{c.name for c in b.collections}
    if miss: raise RuntimeError('night_places 里没有 '+str(miss))
    for c in b.collections: bpy.context.scene.collection.children.link(c)
    for g in [g for g in bpy.data.node_groups if g.name.startswith('np_air')]: g.user_remap(bpy.data.node_groups['空气'])
def prop(o,k,keys):
    for f,v in keys: o[k]=float(v); o.keyframe_insert(f'["{k}"]',frame=f)
def halo(k,f):
    """render script"""
    for n in bpy.data.objects[k+'_lamps'].modifiers[0].node_group.nodes:
        if n.type!='MATH' or n.operation!='MULTIPLY': continue
        for i in n.inputs:
            if i.is_linked: continue
            if abs(i.default_value-9.)<1e-4 and f<.5: i.default_value=4.
            elif abs(i.default_value-.012)<1e-5: i.default_value=.012*f*(.2 if f<.5 else 1.)
def thin(k,d):
    """render script"""
    if not d: return
    import bmesh
    me=bpy.data.objects[k+'_lamps'].data; bm=bmesh.new(); bm.from_mesh(me); keep={}; dl=[]
    for v in bm.verts:
        c=v.co; key=(round(c.x/d),round(c.y/d),round(c.z/d*1.0))
        if any(q in keep for q in ((key[0]+a,key[1]+b,key[2]+e) for a in(-1,0,1) for b in(-1,0,1) for e in(-1,0,1)) if (keep.get(q,c+c*0+__import__('mathutils').Vector((9e9,0,0)))-c).length<d): dl.append(v)
        else: keep[key]=c.copy()
    bmesh.ops.delete(bm,geom=dl,context='VERTS'); print('留灯',k,len(keep),'去掉',len(dl)); bm.to_mesh(me); bm.free()
def plume(L,G):
    """render script"""
    m=bpy.data.materials.new('烟囱汽'); m.use_nodes=True; t=m.node_tree; t.nodes.clear(); N,K=t.nodes,t.links
    def M(op,a,b=None,c=None):
        n=N.new('ShaderNodeMath'); n.operation=op
        for i,x in enumerate((a,b,c)):
            if x is None: continue
            if hasattr(x,'node'): K.new(x,n.inputs[i])
            else: n.inputs[i].default_value=x
        return n.outputs[0]
    uv=N.new('ShaderNodeAttribute'); uv.attribute_name='汽'; sp=N.new('ShaderNodeSeparateXYZ'); K.new(uv.outputs['Vector'],sp.inputs[0]); u,v,w=sp.outputs
    tm=N.new('ShaderNodeGroup'); tm.node_tree=bpy.data.node_groups['时刻']; fr=tm.outputs[0]
    cb=N.new('ShaderNodeCombineXYZ'); K.new(M('SUBTRACT',M('MULTIPLY',u,5.5),M('MULTIPLY',fr,.045)),cb.inputs[0]); K.new(M('MULTIPLY',v,M('ADD',.5,M('MULTIPLY',u,1.1))),cb.inputs[1]); K.new(M('ADD',M('MULTIPLY',w,17.),M('MULTIPLY',fr,.006)),cb.inputs[2])
    nz=N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=1.; nz.inputs['Detail'].default_value=6.; nz.inputs['Distortion'].default_value=.6; K.new(cb.outputs[0],nz.inputs['Vector'])
    k=M('MINIMUM',M('MAXIMUM',M('MULTIPLY',M('SUBTRACT',nz.outputs[0],.36),3.),0.),1.); ed=M('POWER',M('MAXIMUM',M('SUBTRACT',1.,M('MULTIPLY',v,v)),0.),2.); fade=M('MULTIPLY',M('POWER',M('SUBTRACT',1.,u),1.3),M('MINIMUM',1.,M('MULTIPLY',u,22.)))
    al=M('MULTIPLY',M('MULTIPLY',k,ed),M('MULTIPLY',fade,.30))
    rp=N.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].color=(.075,.040,.018,1); rp.color_ramp.elements[1].color=(.010,.012,.018,1); rp.color_ramp.elements[1].position=.75; K.new(M('ADD',u,M('MULTIPLY',v,.12)),rp.inputs[0])
    e=N.new('ShaderNodeEmission'); K.new(rp.outputs[0],e.inputs[0]); tr=N.new('ShaderNodeBsdfTransparent'); mx=N.new('ShaderNodeMixShader'); lp=N.new('ShaderNodeLightPath'); K.new(M('MULTIPLY',al,lp.outputs[0]),mx.inputs[0]); K.new(tr.outputs[0],mx.inputs[1]); K.new(e.outputs[0],mx.inputs[2]); o=N.new('ShaderNodeOutputMaterial'); K.new(mx.outputs[0],o.inputs[0])
    for i,(x,y,h,ln,sd) in enumerate(L):
        V_,F_,A_=[],[],[]; n=28
        for j in range(n+1):
            a=j/n; cx=sd*ln*(a**1.5*.95+.02*a); cz=ln*.30*a**.55; r=.28+ln*.085*a**.8
            for b in(-1,0,1): V_.append((x+cx-sd*b*r*.35,y+a*3,G+h+cz+b*r)); A_+=[a,b,(i+.3)*.37]
        for j in range(n):
            for b in(0,1): q=j*3+b; F_.append((q,q+3,q+4,q+1))
        me=bpy.data.meshes.new('烟囱汽%d'%i); me.from_pydata(V_,[],F_); me.materials.append(m); at=me.attributes.new('汽','FLOAT_VECTOR','POINT'); at.data.foreach_set('vector',A_); ob=bpy.data.objects.new('烟囱汽%d'%i,me); bpy.context.scene.collection.objects.link(ob); ob.visible_shadow=False
def posts(P,sc,G):
    """render script"""
    V_,F_=[],[]
    for k in range(25):
        x=P.x-200*sc+k*400*sc/24+(k*37%5-2)*.5; w=.8 if k%4 else 2.6; y=P.y+90*sc; b=len(V_)
        V_+=[(x-w,y,G-2),(x+w,y,G-2),(x+w,y,G+11),(x-w,y,G+11)]; F_.append((b,b+1,b+2,b+3))
    m=bpy.data.materials.new('鱼市场_柱'); m.use_nodes=True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.02,.022,.025,1); me=bpy.data.meshes.new('鱼市场_柱'); me.from_pydata(V_,[],F_); me.materials.append(m); o=bpy.data.objects.new('鱼市场_柱',me); bpy.context.scene.collection.objects.link(o)
def near(PA,f0=640):
    """render script"""
    import random; from mathutils import Matrix,Vector
    r=random.Random(26); sc=bpy.context.scene; F2=os.path.join(os.path.dirname(F),'bronx_near.blend'); old=set(bpy.data.objects)
    with bpy.data.libraries.load(F2,link=False) as (a,b): b.collections=['bronx_near','roof_foreground']
    bn,rf=b.collections; sc.collection.children.link(bn)
    for g in [g for g in bpy.data.node_groups if g.name.startswith('np_air')]: g.user_remap(bpy.data.node_groups['空气'])
    O=bpy.data.objects; e=O['bronx_near']; e.location=(728,2320,PA.G); e['on']=1.; e['gain']=.85; prop(O['bronx_salon'],'on',[(805,0.),(849,1.)]); prop(O['bronx_salon'],'gain',[(809,1.3),(900,2.),(1080,4.)])
    lib={o for o in bpy.data.collections['bronx_modules'].all_objects if o}
    for o in [o for o in bn.all_objects if o]:
        if o in lib or o.type=='EMPTY': continue
        if '_steam' in o.name: o.hide_render=True; continue
        for f,v in ((1,True),(f0-1,True),(f0,False)): o.hide_render=v; o.keyframe_insert('hide_render',frame=f)
    R=O['roof_foreground']; R['on']=1.; R['gain']=1.
    col=bpy.data.collections.new('近处零件'); sc.collection.children.link(col); col.objects.link(R); bpy.context.view_layer.update()
    dk=bpy.data.materials.new('黑窗'); dk.use_nodes=True; q=dk.node_tree.nodes['Principled BSDF']; q.inputs['Base Color'].default_value=(.01,.012,.016,1); q.inputs['Roughness'].default_value=.06
    parts={}
    for k in ('rf_water_tank','rf_chimney','rf_antennas','rf_skylight','rf_bridge_truss','rf_fire_escape'):
        c=bpy.data.collections[k]; E=O[k]; parts[k]=[o for o in c.objects if o and o is not E and '_steam' not in o.name]
        E.parent=None; E.matrix_world=Matrix(); col.objects.link(E)
        parts[k]=[(o,o.matrix_parent_inverse@o.matrix_basis) for o in parts[k]]
    def put(k,loc,rz=0.,s=1.,dark=False,light=True,f1=None):
        M=Matrix.Translation(loc)@Matrix.Rotation(rz,4,'Z')@Matrix.Scale(s,4)
        for o,m in parts[k]:
            if o.type=='LIGHT' and (dark or not light): continue
            n=o.copy(); n.parent=None; n.matrix_world=M@m; col.objects.link(n); n.hide_render=False
            if dark and 'signs_and_windows' in n.name:
                for i in range(len(n.material_slots)): n.material_slots[i].link='OBJECT'; n.material_slots[i].material=dk
            if f1:
                for f,v in ((1,True),(f1[0]-1,True),(f1[0],False),(f1[1],False),(f1[1]+1,True)): n.hide_render=v; n.keyframe_insert('hide_render',frame=f)
    ch=[]
    for i,(x,y,w,d,h) in enumerate(PA.APT):
        sg=1 if x<728 else -1; z=PA.G+h; fr=(f0,1081)
        for row in (1,2):
            for c in range(3): put('rf_fire_escape',(x-w/2+3.2+6.4*c,y+d/2,z-9.3*row),0.,dark=r.random()<.55,light=r.random()<.5,f1=fr)
            for c in range(4): put('rf_fire_escape',(x+sg*w/2,y-d/2+3.2+6.4*c,z-9.3*row),-sg*1.5707963,dark=r.random()<.62,light=r.random()<.4,f1=fr)
        put('rf_water_tank',(x+sg*4.6,y+(-1)**i*6.5,z),i*.7,f1=fr); put('rf_antennas',(x-sg*3,y+3-(i%3)*3,z),i*1.1,f1=fr); cx,cy=x+sg*1.,y-(-1)**i*8.; put('rf_chimney',(cx,cy,z),.2*i,f1=fr); ch.append((cx,cy,h+3.6))
        if i%2==0: put('rf_skylight',(x-sg*4.5,y-(-1)**i*5.5,z+.05),.1,f1=fr)

    P=[PA.pos(f) for f in range(500,620)]; at=lambda y: min(P,key=lambda p:abs(p.y-y)); y=1190.; pv=[]
    while y<1550:
        p=at(y); t=(at(y+20)-at(y-20)); t.z=0; t.normalize(); sd=Vector((-t.y,t.x,0)); q=Vector((p.x,y,0))+sd*17; put('rf_bridge_truss',(q.x,q.y,PA.G+29),__import__('math').atan2(t.y,t.x),1.,f1=(500,700)); pv.append(q); y+=26*t.y
    V_,F_=[],[]
    for q in pv[::3]:
        b=len(V_); V_+=[(q.x+a*2.2,q.y+c*1.4,zz) for zz in (PA.G-3,PA.G+29) for a,c in ((-1,-1),(1,-1),(1,1),(-1,1))]; F_+=[(b,b+1,b+5,b+4),(b+1,b+2,b+6,b+5),(b+2,b+3,b+7,b+6),(b+3,b,b+4,b+7)]
    m=bpy.data.materials.new('桥墩'); m.use_nodes=True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.10,.095,.085,1); me=bpy.data.meshes.new('桥墩'); me.from_pydata(V_,[],F_); me.materials.append(m); o=bpy.data.objects.new('桥墩',me); col.objects.link(o)
    print('近处：对象',len(set(O)-old),'灯',sum(o.type=='LIGHT' for o in set(O)-old)); return ch
