"""render script"""
import bpy,os,json
import numpy as np
from mathutils import Matrix,Vector
WHERE='both'
D=bpy.data
FILE=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'sets','s13_a_shell.blend')
def _load():
    S={}
    with D.libraries.load(FILE,link=False) as (a,b):
        b.meshes=list(a.meshes);b.materials=list(a.materials);b.images=list(a.images);b.collections=list(a.collections);nm=list(a.meshes)+list(a.materials)+list(a.images)+list(a.collections)
    S.update(zip(nm,[*b.meshes,*b.materials,*b.images,*b.collections]));return S
def _swap(o,me,mods=True):
    if o.get('壳') or o.type!='MESH':return
    o.data=me;o['壳']=1
    if mods:o.modifiers.clear()
def _floor(S,xs,ys,name,mw=None):
    """render script"""
    i=S['壳_floor_h'];w,h=i.size;a=np.empty(w*h*4,'f4');i.pixels.foreach_get(a);a=a.reshape(h,w,4)[...,0];X,Y=np.meshgrid(xs,ys);u,v=(X+4.2)/8.4,(Y+3.2)/16.4;p,q=u*w-.5,v*h-.5
    c,r=np.clip(np.floor(p).astype(int),0,w-2),np.clip(np.floor(q).astype(int),0,h-2);t,s=np.clip(p-c,0,1),np.clip(q-r,0,1);z=((a[r,c]*(1-t)+a[r,c+1]*t)*(1-s)+(a[r+1,c]*(1-t)+a[r+1,c+1]*t)*s-1)*.0075
    V=np.stack((X,Y,z),-1).reshape(-1,3).astype('f4');n,m=len(xs),len(ys);k=(np.arange(m-1)[:,None]*n+np.arange(n-1)[None]).ravel();F=np.stack((k,k+1,k+n+1,k+n),1).astype('i4');U=np.stack((u,v),-1).reshape(-1,2).astype('f4');P=V[:,:2].copy()
    if mw is not None:V=(np.array(mw)[:3,:3]@V.T).T.astype('f4')+np.array(mw,'f4')[:3,3]
    me=D.meshes.new(name);me.vertices.add(len(V));me.vertices.foreach_set('co',V.ravel());me.loops.add(F.size);me.loops.foreach_set('vertex_index',F.ravel());me.polygons.add(len(F));me.polygons.foreach_set('loop_start',np.arange(0,F.size,4,dtype='i4'));me.update(calc_edges=True)
    for nm,q in(('S',P),('M',U)):l=me.uv_layers.new(name=nm);l.data.foreach_set('uv',q[F.ravel()].ravel())
    me.polygons.foreach_set('use_smooth',np.ones(len(F),bool));me.materials.append(S['壳_水泥地']);return me
def _tubes():
    """render script"""
    for m in D.materials:
        if not m.node_tree or '灯管' not in m.name or '头' in m.name or m.node_tree.nodes.get('壳端'):continue
        t=m.node_tree;p=next((n for n in t.nodes if n.type=='BSDF_PRINCIPLED'),None)
        if not p:continue
        tc=t.nodes.new('ShaderNodeTexCoord');sp=t.nodes.new('ShaderNodeSeparateXYZ');t.links.new(tc.outputs['Object'],sp.inputs[0]);ab=t.nodes.new('ShaderNodeMath');ab.operation='SUBTRACT';ab.inputs[1].default_value=.585;t.links.new(sp.outputs[2],ab.inputs[0]);a2=t.nodes.new('ShaderNodeMath');a2.operation='ABSOLUTE';t.links.new(ab.outputs[0],a2.inputs[0])
        r=t.nodes.new('ShaderNodeValToRGB');r.name='壳端';e=r.color_ramp.elements;e[0].position=.47;e[0].color=(1,1,1,1);e[1].position=.565;e[1].color=(.035,.018,.010,1);x=e.new(.525);x.color=(.62,.42,.27,1);t.links.new(a2.outputs[0],r.inputs[0])
        for k in('Base Color','Emission Color'):
            s=p.inputs[k]
            if s.is_linked:continue
            q=t.nodes.new('ShaderNodeMix');q.data_type='RGBA';q.blend_type='MULTIPLY';q.inputs[0].default_value=1;q.inputs[6].default_value=tuple(s.default_value);t.links.new(r.outputs[0],q.inputs[7]);t.links.new(q.outputs[2],s)
        m['done']=1
def _mats(S,scene):
    """render script"""
    by={x:m for m in S.values() if isinstance(m,bpy.types.Material) for x in json.loads(m.get('objs','[]'))};sw={x:m for m in S.values() if isinstance(m,bpy.types.Material) for x in json.loads(m.get('swap','[]'))}
    for o in scene.objects:
        if o.type not in('MESH','CURVE') or not o.data or not len(o.data.materials):continue
        if o.name in by:o.data.materials[0]=by[o.name]
        for i,m in enumerate(o.data.materials):
            if m and m.name in sw:o.data.materials[i]=sw[m.name]
def _lamps(S,scene):
    for o in scene.objects:
        if o.type!='MESH':continue
        b=o.name.split('.')[0]
        if b=='灯架' and o.data.materials and o.data.materials[0] and '灯架' in o.data.materials[0].name:_swap(o,S['壳灯架'] if o.bound_box[6][0]>o.bound_box[6][1] else S['壳灯架_单管'])
        elif b=='灯脚':_swap(o,S['壳灯脚'])
        elif b=='灯管端':_swap(o,S['壳灯管端'])
def _hide(o):o.hide_render=o.hide_viewport=True
def _boxuv(o,mw,mat,M):
    """render script"""
    me=o.data;V=np.empty(len(me.vertices)*3,'f4');me.vertices.foreach_get('co',V);A=np.array(mw@o.matrix_world);V=(A[:3,:3]@V.reshape(-1,3).T).T+A[:3,3];li=np.empty(len(me.loops),'i4');me.loops.foreach_get('vertex_index',li);P=V[li];N=np.repeat(np.array([p.normal for p in me.polygons]),[p.loop_total for p in me.polygons],0);ax=np.abs(N).argmax(1)
    s=np.where((ax==0)[:,None],P[:,(1,2)],np.where((ax==1)[:,None],P[:,(0,2)],P[:,(0,1)])).astype('f4')
    for n,q in(('S',s),('M',M(P).astype('f4'))):l=me.uv_layers.get(n) or me.uv_layers.new(name=n);l.data.foreach_set('uv',q.ravel())
    me.materials.clear();me.materials.append(mat);o['壳']=1
def _basement(S,scene):
    O=scene.objects
    for me in list(S.values()):
        if isinstance(me,bpy.types.Mesh):
            for n in json.loads(me.get('for','[]')):
                if n in O:_swap(O[n],me)
    o=O['地面']
    if not o.get('壳'):
        d=lambda a,b,s:np.arange(a,b,s);xs=np.unique(np.round(np.r_[d(-4.2,.5,.032),d(.5,3.3,.009),d(3.3,4.2,.03),4.2],4));ys=np.unique(np.round(np.r_[d(-3.2,-1.5,.06),d(-1.5,4.2,.009),d(4.2,13.2,.034),13.2],4));_swap(o,_floor(S,xs,ys,'壳|地面',Matrix.Translation(o.matrix_world.translation).inverted()))
    c=S.get('壳_加的')
    if c and c.name not in scene.collection.children:scene.collection.children.link(c)
SH=Vector((0,15,-2.95))
def _street(S,scene):
    O=scene.objects
    for i in range(15):
        s='' if i==0 else f'.{i:03d}'
        for n in('踏板','踢板'):
            if n+s in O:_swap(O[n+s],S['壳|'+n+s])
        k='壳_防滑条'+s
        if '踏板'+s in O and k not in O:q=D.objects.new(k,S['壳|防滑条'+s]);scene.collection.objects.link(q);q.location=O['踏板'+s].matrix_world.translation+Vector((0,.1390,.0188))
    for k,n in enumerate(('梯墙','梯墙.001')):
        if n in O and not O[n].get('壳'):me=S[f'街|梯墙{k}'];me.transform(O[n].matrix_world.inverted()@Matrix.Translation(SH));_swap(O[n],me)
    if '底下门轴' not in O or O['底下门轴'].get('壳'):return

    h=O['底下门轴'];h['壳']=1;fz=h.matrix_world.translation.z;T=Vector((0,h.matrix_world.translation.y-.022,fz));bpy.context.view_layer.update();back=Matrix.Translation(-T)
    stair=lambda P:np.stack((np.clip((np.clip(P[:,1],-5.4,-.12)+5.5)/5.4*.5+.5*(P[:,0]>2.05),0,1),np.clip((P[:,2]+.05)/4.25,.002,.998)),-1);ceil=lambda P:np.stack(((P[:,0]-1.2)/8.4+.60,(P[:,1]+2.)/12.9),-1)
    for o in list(O):
        b=o.name.split('.')[0]
        if b in('底下门扇','底下门条','底下门把','底下门框','底下左墙','底下右墙','底下左墙低','底下右墙低','底下地','门后地'):_hide(o)
        elif b in('门上墙','门左墙','门右墙'):_boxuv(o,back,S['壳_楼梯墙'],stair)
        elif b in('底下顶','底下顶挡'):_boxuv(o,back,S['壳_天花板'],ceil)
    g=D.objects.new('壳_楼下地',_floor(S,np.arange(1.45,2.651,.008),np.arange(-1.50,.62,.008),'壳|楼下地'));scene.collection.objects.link(g);g.location=T
    c=S['壳_门整套'];scene.collection.children.link(c);slim=D.objects.new('壳_门缝',None);scene.collection.objects.link(slim);slim.parent=h;slim.scale=(.991,1,1)
    for o in list(c.objects):
        if o.name.split('.')[0]=='壳门_转轴':continue
        if o.get('动'):m=Matrix([o['位'][i:i+4] for i in(0,4,8,12)]);o.parent=slim;o.matrix_parent_inverse=Matrix();o.matrix_basis=m
        else:o.matrix_basis=Matrix.Translation(T)@Matrix([o['位'][i:i+4] for i in(0,4,8,12)])
def apply():
    scene=bpy.context.scene;O=scene.objects;bpy.context.view_layer.update();base='钢板门_转轴' in O and '地面' in O;street='梯墙' in O
    if not(base or street):return
    key='壳_载入';S=apply.__dict__.get(key)
    try:S and S['壳_水泥地'].name
    except ReferenceError:S=None
    if not S:S=_load();apply.__dict__[key]=S
    if base:_basement(S,scene)
    if street:_street(S,scene)
    _lamps(S,scene);_mats(S,scene);_tubes()
