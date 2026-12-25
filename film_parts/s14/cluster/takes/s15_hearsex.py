"""render script"""
import bpy,math,os,random
import numpy as np
from mathutils import Vector,Matrix,Euler
D=bpy.data;pi=math.pi;A=np.array;rad=math.radians
HERO=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'hero','hearse.blend')
OY=.735;R0=.37;RH=.3815
SHELL=('BODY_shell','FENDER_L','FENDER_R','HOOD','DOOR_FL_panel','DOOR_FR_panel','DOOR_RL_panel','DOOR_RR_panel','HR_bumper_paint','HF_bumper','GLASS_WS','GLASS_FL','GLASS_FR','GLASS_RL','GLASS_RR','GLASS_SIDE_L','GLASS_SIDE_R')
def _local(o,top):
    """render script"""
    M=Matrix()
    while o is not None and o is not top:M=(o.matrix_parent_inverse@o.matrix_basis)@M;o=o.parent
    return M
def _co(me):P=np.empty(len(me.vertices)*3,'f');me.vertices.foreach_get('co',P);return P.reshape(-1,3).astype(float)
def _merge(name,items):
    V=[];F=[];n=0
    for me,M in items:
        P=_co(me);V.append(P@A(M)[:3,:3].T+A(M)[:3,3]);me.calc_loop_triangles();t=np.empty(len(me.loop_triangles)*3,'i');me.loop_triangles.foreach_get('vertices',t);F.append(t.reshape(-1,3)+n);n+=len(P)
    m=D.meshes.new(name);m.from_pydata(np.concatenate(V).tolist(),[],np.concatenate(F).tolist());return m
def _curves(idb):
    ad=idb.animation_data
    if ad and ad.action:
        for l in ad.action.layers:
            for s in l.strips:
                for b in s.channelbags:yield from b.fcurves
def _key(o,path,f,interp='LINEAR',idx=-1):
    o.keyframe_insert(path,index=idx,frame=f)
    for c in _curves(o):
        if c.data_path==path:
            for k in c.keyframe_points:
                if abs(k.co.x-f)<.01:k.interpolation=interp
def _follow(o,i,src,j,k=1.,base=0.):
    d=o.driver_add('rotation_euler',i).driver;d.type='SCRIPTED';v=d.variables.new();v.name='v';v.targets[0].id=src;v.targets[0].data_path=f'rotation_euler[{j}]';d.expression=f'(v-({base:.6f}))*{k:.6f}'
class Hearse:
    def __getitem__(s,n):return s.O[n]
    def prop(s,name,v,f=None):
        """render script"""
        s.hero[name]=float(v)
        if f is not None:_key(s.hero,f'["{name}"]',f)
        else:s.hero.update_tag()
    def lamp(s,name,v,f=None):
        if f is not None and not any(c.data_path==f'["{name}"]' for c in _curves(s.hero)):_key(s.hero,f'["{name}"]',f-1)
        s.prop(name,v,f)
        if name in('brake','tail') and f is not None:
            for l in s.tails:
                e=l.data.get('hx_e');e=e if e else l.data.energy;l.data['hx_e']=e;l.data.energy=e*(v*4.5+1 if name=='brake' else v);_key(l.data,'energy',f)
    def steer(s,f,deg):
        for n in('STEER_FL','STEER_FR'):s.O[n].rotation_euler.z=rad(deg);_key(s.O[n],'rotation_euler',f)
    def body(s,f,nod=0.,roll=0.,sink=0.):
        """render script"""
        b=s.O['HEARSE_BODY'];b.rotation_euler=(rad(nod),rad(roll),0);b.location=s.b0+Vector((0,0,sink));_key(b,'rotation_euler',f);_key(b,'location',f)
    def _mir(s,side):return [o for n,o in s.O.items() if o.type=='MESH' and n.startswith(f'MIRROR_F{side}') and not n.endswith('_arm')]
    def mirror_at(s,side,f):
        S=bpy.context.scene;now=S.frame_current;S.frame_set(int(f));o=s.O[f'MIRROR_F{side}'];M=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world.copy();S.frame_set(now)
        return M@Matrix.Translation(sum((Vector(b) for b in o.bound_box),Vector())/8)
    def mirror_off(s,side,f,arm=False):
        MW=s.mirror_at(side,f);L=s._mir(side);o0=s.O[f'MIRROR_F{side}'];c=sum((Vector(b) for b in o0.bound_box),Vector())/8;root=D.objects.new(f'HX_飞镜_{side}',None);bpy.context.scene.collection.objects.link(root)
        for o in L:
            z=D.objects.new('HX_飞镜件',o.data);bpy.context.scene.collection.objects.link(z);z.parent=root;z.matrix_local=Matrix.Translation(-c)@(_local(o0,s.hero).inverted()@_local(o,s.hero));_vis(z,f,True)
        for o in L+([s.O[n] for n in s.O if n.startswith(f'MIRROR_F{side}_arm')] if arm else []):_vis(o,f,False)
        root.matrix_world=MW;root.rotation_mode='XYZ';return root
    def scrape(s,keys,sides=('L','R'),z=(.45,.98),amount=1.):
        """render script"""
        if 'scrape' not in s.hero.keys():
            _scrape_all(s.O,s.hero,sides,z,amount)
        for f,v in keys:s.hero['scrape']=float(v);_key(s.hero,'["scrape"]',f)
def _vis(o,f,on):
    for ff,h in((0,on),(f,not on)):
        o.hide_render=o.hide_viewport=h;_key(o,'hide_render',ff,'CONSTANT');_key(o,'hide_viewport',ff,'CONSTANT')
def _scrape_all(O,hero,sides,z,amount):
    hero['scrape']=0.;seen=set()
    for n in SHELL[:9]+('TRIM_sill_L','TRIM_sill_R','HANDLE_FL','HANDLE_FR','HANDLE_RL','HANDLE_RR'):
        for m in (O[n].data.materials if n in O else ()):
            if m and m.name not in seen:seen.add(m.name);_scrape_mat(m,hero,sides,z,amount)
def _scrape_mat(m,root,sides,z,amount):
    t=m.node_tree;L=t.links;b=next((n for n in t.nodes if n.type=='BSDF_PRINCIPLED'),None)
    if not b:return
    def N(k,**kw):
        n=t.nodes.new(k)
        for a,v in kw.items():setattr(n,a,v)
        return n
    def M(op,a,c=0.,clamp=False):
        n=N('ShaderNodeMath',operation=op,use_clamp=clamp)
        for i,v in((0,a),(1,c)):
            if hasattr(v,'links'):L.new(v,n.inputs[i])
            else:n.inputs[i].default_value=v
        return n.outputs[0]
    def step(x,a,c):
        n=N('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP');L.new(x,n.inputs[0])
        for i,v in enumerate((a,c,0,1)):
            if hasattr(v,'links'):L.new(v,n.inputs[i+1])
            else:n.inputs[i+1].default_value=v
        return n.outputs[0]
    tc=N('ShaderNodeTexCoord');tc.object=root;sp=N('ShaderNodeSeparateXYZ');L.new(tc.outputs['Object'],sp.inputs[0]);x,y,zz=sp.outputs
    def nz(scale,detail=4):
        mp=N('ShaderNodeMapping');mp.inputs['Scale'].default_value=scale;L.new(tc.outputs['Object'],mp.inputs[0]);n=N('ShaderNodeTexNoise');n.inputs['Detail'].default_value=detail;n.inputs['Roughness'].default_value=.7;L.new(mp.outputs[0],n.inputs['Vector']);return n.outputs[0]
    pv=N('ShaderNodeValue');d=pv.outputs[0].driver_add('default_value').driver;d.type='AVERAGE';v=d.variables.new();v.targets[0].id=root;v.targets[0].data_path='["scrape"]'
    side=M('MULTIPLY',x,-1.) if sides==('L',) or sides=='L' else x if sides==('R',) or sides=='R' else M('ABSOLUTE',x)
    out=step(side,.925,.944)
    band=M('MULTIPLY',step(zz,z[0]-.05,z[0]+.05),M('SUBTRACT',1.,step(zz,z[1]-.05,z[1]+.05)))
    yf=M('ADD',M('SUBTRACT',3.1,M('MULTIPLY',pv.outputs[0],6.4)),M('MULTIPLY',nz((2,3,9)),.4));gone=step(y,yf,M('ADD',yf,.12))
    line=M('MAXIMUM',step(nz((3,.35,70)),.50,.60),M('MULTIPLY',step(nz((3,.8,190),2),.52,.62),.8));wide=step(nz((2,.5,11)),.50,.60)
    raw=M('MULTIPLY',M('MULTIPLY',M('MULTIPLY',out,band),gone),amount,True);metal=M('MULTIPLY',raw,line,True);prim=M('MULTIPLY',raw,M('MULTIPLY',wide,.85),True)
    def mix(sock,fac,val,col=False):
        n=N('ShaderNodeMix',data_type='RGBA' if col else 'FLOAT');a,c,o=(6,7,2) if col else (2,3,0);L.new(fac,n.inputs[0])
        if sock.is_linked:L.new(sock.links[0].from_socket,n.inputs[a])
        else:n.inputs[a].default_value=sock.default_value
        n.inputs[c].default_value=val;L.new(n.outputs[o],sock)
    mix(b.inputs['Base Color'],prim,(.20,.19,.18,1),True);mix(b.inputs['Base Color'],metal,(.56,.55,.53,1),True);mix(b.inputs['Metallic'],metal,1.)
    mix(b.inputs['Roughness'],prim,.75);mix(b.inputs['Roughness'],metal,.33);mix(b.inputs['Coat Weight'],M('MAXIMUM',prim,metal),0.)
def swap(root,salt=.75,wet=.35,dust=.3,wear=.6,frost=.25,head=1.,drl=1.,tail=1.,plate=1.,lod=False,hide=True):
    """render script"""
    H=Hearse();H.root=root;S=bpy.context.scene;sf='_LOD' if lod else ''
    with D.libraries.load(HERO) as(a,b):b.collections=['HERO_hearse'+sf]
    col=b.collections[0];col.name='灵车X';col.hide_render=False;S.collection.children.link(col);O=H.O={}
    for o in col.objects:
        n=o.name.split('.')[0];n=n[:-4] if sf and n.endswith(sf) else n;O[n]=o
    for n,o in O.items():o.name='HX_'+n
    he=H.hero=O['HEARSE_ROOT'];H.b0=O['HEARSE_BODY'].location.copy()
    old=[o for o in root.children_recursive if not o.name.startswith(('HX_','LOOK'))]

    T=Matrix.Translation((0,OY,0))@Matrix.Rotation(pi,4,'Z');byn={o.name:o for o in old}
    B=byn.get('BODY');inv=lambda o:_local(o,root).inverted()
    if B:B.data=_merge('HX_替身',[(O[n].data,inv(B)@T@_local(O[n],he)) for n in SHELL if n in O])
    dr=byn.get('DOOR_REAR')
    if dr:
        z0=dr.rotation_euler.z;dr.location=dr.parent.matrix_world.inverted()@root.matrix_world@(T@_local(O['DOOR_REAR'],he)).translation if dr.parent!=root else (T@_local(O['DOOR_REAR'],he)).translation
        p=O['DOOR_REAR_panel'];dr.data=_merge('HX_尾门替身',[(p.data,Matrix.Rotation(pi,4,'Z')@_local(p,O['DOOR_REAR']))]);_follow(O['DOOR_REAR'],2,dr,2,1.,z0)
    for w in('FL','FR','RL','RR'):
        q=byn.get('WHEEL_'+w)
        if q:q.location=(T@_local(O['WHEEL_'+w],he)).translation;q.data=q.data.copy();_follow(O['WHEEL_'+w],0,q,0,R0/RH,q.rotation_euler.x)
    if hide:
        for o in old:
            if o.type in('MESH','CURVE','FONT') and (hide is True or hide(o)):o.hide_render=True

    for n in [n for n,o in O.items() if o.type=='LIGHT']:D.objects.remove(O.pop(n))
    H.tails=[]
    for o in old:
        if o.type!='LIGHT':continue
        sx=1 if o.location.x>=0 else -1
        if '近光' in o.name:o.location=(sx*.71,OY-2.90,.79)
        elif '_尾' in o.name:o.location=(sx*.79,OY+3.03,1.06);H.tails.append(o)
    for k,v in dict(salt=salt,wet=wet,dust=dust,wear=wear,frost=frost,head=head,drl=drl,tail=tail,plate=plate).items():he[k]=float(v)
    he.parent=root;he.matrix_parent_inverse=Matrix();he.location=(0,OY,0);he.rotation_euler=(0,0,pi);he.update_tag();bpy.context.view_layer.update();return H
def width(h):
    """render script"""
    r={}
    for k,skip in(('车身',('MIRROR','HANDLE')),('连把手',('MIRROR',)),('连后视镜',())):
        r[k]=round(2*max(np.abs((P@A(M)[:3,:3].T+A(M)[:3,3])[:,0]).max() for n,o in h.O.items() if o.type=='MESH' and len(o.data.vertices) and not n.startswith(skip) for P,M in((_co(o.data),_local(o,h.hero)),)),4)
    return r

def _parts(root):
    O={}
    for o in [root,*root.children_recursive]:
        n=o.name.split('.')[0];n=n[3:] if n.startswith('HX_') else n;n=n[:-4] if n.endswith('_LOD') else n;O.setdefault(n,o)
    return O
def _roots(x):
    """render script"""
    if isinstance(x,dict):x=[o for k,o in x.items() if k.split('.')[0].startswith('HEARSE_ROOT')] or list(x.values())
    elif isinstance(x,str):x=[D.objects[x]]
    elif isinstance(x,bpy.types.Collection):x=[o for o in x.all_objects if o.type=='EMPTY' and 'HEARSE_ROOT' in o.name]
    elif isinstance(x,bpy.types.Object):x=[x]
    out=[]
    for o in x:
        if not isinstance(o,bpy.types.Object):out+=_roots(o);continue
        while o.parent and 'HEARSE_ROOT' not in o.name:o=o.parent
        if o not in out:out.append(o)
    return out
def _simple(name,col,rough,metal=0.):
    m=D.materials.get(name)
    if not m:
        m=D.materials.new(name);m.use_nodes=True;b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED');b.inputs['Base Color'].default_value=(*col,1);b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal
    return m
def _stump(O,hero,s):
    """render script"""
    import bmesh
    a=O.get(f'MIRROR_F{s}_arm')
    if not a:return
    for n,o in O.items():
        if n.startswith(f'MIRROR_F{s}'):o.hide_render=o.hide_viewport=True
    name=f'MIRROR_STUMP_{s}'
    if name in O:return O[name]
    sg=-1. if s=='L' else 1.;M=_local(a,hero);R=random.Random(15+(s=='R'));b=bmesh.new();b.from_mesh(a.data);b.transform(M);bmesh.ops.remove_doubles(b,verts=b.verts,dist=1e-5)
    bmesh.ops.bisect_plane(b,geom=b.verts[:]+b.edges[:]+b.faces[:],plane_co=(sg*.921,1.346,1.11),plane_no=Vector((sg,.22,.30)).normalized(),clear_outer=True)
    ed=[e for e in b.edges if e.is_boundary and min(abs(v.co.x) for v in e.verts)>.895];rim={v for e in ed for v in e.verts};cap=bmesh.ops.holes_fill(b,edges=ed,sides=0)['faces']
    if cap:cap=bmesh.ops.triangulate(b,faces=cap)['faces']
    for k in range(2):cap=bmesh.ops.poke(b,faces=cap)['faces'] if cap else cap
    inner={v for f in cap for v in f.verts}-rim
    for v in inner:v.co+=Vector((sg*R.uniform(-.010,.013),0,0))
    for v in rim:v.co+=Vector((sg*R.uniform(-.004,.007),0,R.uniform(-.001,.001)))
    for f in cap:f.material_index=1;f.smooth=False
    c=sum((v.co for v in rim),Vector())/max(1,len(rim))
    def tube(P,r,mi,n=8):
        prev=None
        for i,p in enumerate(P):
            d=(P[min(i+1,len(P)-1)]-P[max(i-1,0)]).normalized();u=d.cross(Vector((.3,1,.2))).normalized();w=d.cross(u);ring=[b.verts.new(p+(u*math.cos(6.2832*k/n)+w*math.sin(6.2832*k/n))*r) for k in range(n)]
            if prev:
                for k in range(n):f=b.faces.new((prev[k],prev[(k+1)%n],ring[(k+1)%n],ring[k]));f.material_index=mi;f.smooth=True
            else:b.faces.new(ring[::-1]).material_index=mi
            prev=ring
        b.faces.new(prev).material_index=mi
    tube([c+Vector((sg*x,y,z)) for x,y,z in((-.02,0,0),(.010,0,0),(.019,-.003,-.004),(.026,-.009,-.011))],.0045,2,10)
    for j,(y,L) in enumerate(((.014,.062),(-.012,.040))):tube([c+Vector((sg*(-.012+.030*math.sin(q*1.7)),y-.012*q*q,-L*q*q+.004*q)) for q in[i/7 for i in range(8)]],.0014,3+j,6)
    b.transform(M.inverted());bmesh.ops.recalc_face_normals(b,faces=b.faces);me=D.meshes.new(name);b.to_mesh(me);b.free()
    for m in(a.data.materials[0] if a.data.materials else None,_simple('HX_断茬',(.075,.072,.068),.82),_simple('HX_铁芯',(.42,.40,.38),.38,1.),_simple('HX_线皮黑',(.012,.012,.012),.5),_simple('HX_线皮灰',(.16,.15,.14),.55)):me.materials.append(m)
    o=D.objects.new(name,me);(a.users_collection[0] if a.users_collection else bpy.context.scene.collection).objects.link(o);o.parent=a.parent;o.matrix_parent_inverse=a.matrix_parent_inverse.copy();o.matrix_basis=a.matrix_basis.copy();return o
def _window(O,hero,w):
    """render script"""
    g=O.get('GLASS_FL')
    if not g:return
    if 'hx_basis' not in g.keys():g['hx_basis']=[v for row in g.matrix_basis for v in row]
    B=[*g['hx_basis']];B=Matrix([B[i*4:i*4+4] for i in range(4)]);g.matrix_basis=B
    w=max(0.,min(1.,float(w)));z=1.562-.477*w;x=float(np.interp(z,(1.085,1.2,1.3,1.4,1.5,1.562),(-.862,-.865,-.852,-.830,-.799,-.781)))
    X=Matrix.Translation((x,0,z))@Matrix.Rotation(-.124*w,4,'Y')@Matrix.Translation((.781,0,-1.562))
    if w>0:P=_local(g,hero)@B.inverted();g.matrix_basis=P.inverted()@X@P@B
def hurt(roots,front='+Y',window=1.0,salt=.5,wet=.6,dust=.3,wear=.6,frost=.25,scrape=1.,z=(.45,.98)):
    """render script"""
    if front!='+Y':raise ValueError("hurt 只认主角灵车自己的坐标，车头 +Y；场里转了方向不影响")
    L=_roots(roots)
    for h in L:
        O=_parts(h)
        if 'BODY_shell' not in O:raise ValueError(f'{h.name} 底下没有主角灵车的部件')
        for k,v in dict(salt=salt,wet=wet,dust=dust,wear=wear,frost=frost).items():h[k]=float(v)
        if 'scrape' not in h.keys():
            for n in O:
                o=O[n]
                if o.type=='MESH' and n in SHELL[:9]+('TRIM_sill_L','TRIM_sill_R','HANDLE_FL','HANDLE_FR','HANDLE_RL','HANDLE_RR') and o.data.users>1:o.data=o.data.copy()
            _scrape_all(O,h,('L','R'),z,1.)
        h['scrape']=float(scrape)
        for s in'LR':_stump(O,h,s)
        _window(O,h,window);h.update_tag()
    bpy.context.view_layer.update();return L
