"""render script"""
import bpy,os,sys,random
import numpy as np
from mathutils import Vector as V,Vector,Matrix,noise
D=bpy.data;LIB=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,LIB)
OY=.675
LOOK=dict(tail=.35,plate=.5,salt=.5,wet=.6,dust=.3,wear=.6,frost=.25,tint=.15)

FRONT=('16-02',)
DOUBLE=('WINDSHIELD','WINDSHIELD_FRIT','WINDSHIELD_HAZE','WINDSHIELD_COWL','DOOR_GLASS_L','DOOR_GLASS_R','WIPER_L','WIPER_R','DOOR_FRAME_L','DOOR_FRAME_R','DOOR_SEAL_L','DOOR_SEAL_R','A_PILLAR_SEAL_L','A_PILLAR_SEAL_R')
SKIN=('BODY_shell','FENDER_L','FENDER_R','HF_bumper','HOOD','GLASS_WS','HR_bumper_paint')
def disk(hero):
    """render script"""
    if os.environ.get('HEARSE_DISK')=='1' and not getattr(hero,'_disk',0):
        import hashlib;hero._disk=1
        def get(w):
            f=hero.HERO[w][1]
            if f not in hero._got:p=f'{hero.C}/hero/{f}';d=open(p,'rb').read();hero._got[f]=(p,hashlib.sha1(b'blob %d\0'%len(d)+d).hexdigest())
            return hero._got[f]
        hero.get=get
def _col(name):return next((c for c in D.collections if c.get('hero_as')==name),None)
def part(n,prop='hearse'):
    c=_col(prop);return next((o for o in c.all_objects if o.get('hero_part')==n),None) if c else None
def car():return part('HEARSE_ROOT')
def key(frame=None,**k):
    r=car()
    if not r:return
    for n,v in k.items():
        r[n]=float(v)
        if frame is not None:r.keyframe_insert(f'["{n}"]',frame=frame)
def drop(obs):
    """render script"""
    for o in obs:D.objects.remove(o)
def purge(mats=()):
    for _ in range(3):
        for t in(D.meshes,D.curves,D.lights):
            for x in[x for x in t if not x.users]:t.remove(x)
    for m in[m for m in mats if not m.users or (m.use_fake_user and m.users==1)]:D.materials.remove(m)
    for i in[i for i in D.images if not i.users]:D.images.remove(i)
def _empty(n,at,parent=None):
    o=D.objects.new(n,None);bpy.context.scene.collection.objects.link(o);o.empty_display_size=.2;o.parent=parent;o.location=at;return o
def _under(o,p):
    """render script"""
    w=o.matrix_world.copy();o.parent=p;o.matrix_parent_inverse=p.matrix_world.inverted()@w@o.matrix_basis.inverted()
def worn(P):
    """render script"""
    for m in{s.material for o in P.values() for s in o.material_slots if s.material}:
        if m.node_tree and 'LOOK' not in m.node_tree.nodes:f=m.node_tree.nodes.new('NodeFrame');f.name='LOOK'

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
def damage(scrape=1.,sides=('L','R'),z=(.45,.98),mirrors=True,window=True):
    """render script"""
    r=car()
    if r is None or r.get('damaged'):return
    r['damaged']=1;r['scrape']=float(scrape);seen=set();rnd=random.Random(15)
    for n in('BODY_shell','FENDER_L','FENDER_R','DOOR_FL_panel','DOOR_FR_panel','DOOR_RL_panel','DOOR_RR_panel'):
        o=part(n)
        for m in(o.data.materials if o else ()):
            if m and m.name not in seen:seen.add(m.name);_scrape_mat(m,r,sides,z,1.)
    if mirrors:
        import bmesh
        for sd,sx in(('L',-1),('R',1)):
            c=_col('hearse');drop([o for o in c.all_objects if o.get('hero_part','').startswith('MIRROR_F'+sd) and not o['hero_part'].endswith('_arm')])
            a=part(f'MIRROR_F{sd}_arm')
            if not a:continue
            a.data=a.data.copy();M=r.matrix_world.inverted()@a.matrix_world;Mi=M.inverted();bm=bmesh.new();bm.from_mesh(a.data);cut=lambda y,q:.868+.007*noise.noise(V((y*90,q*90,3+sx)))
            for v in[v for v in bm.verts if abs((M@v.co).x)>cut((M@v.co).y,(M@v.co).z)+.004]:v.tag=True
            bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.tag],context='VERTS')
            for v in bm.verts:
                if v.is_boundary:q=M@v.co;q.x=sx*(cut(q.y,q.z)+rnd.uniform(-.003,.003));v.co=Mi@q
            e=[q for q in bm.edges if q.is_boundary]
            if e:
                g=bmesh.ops.holes_fill(bm,edges=e,sides=0)['faces'];raw=D.materials.get('TORN') or D.materials.new('TORN');raw.use_nodes=True;p=raw.node_tree.nodes['Principled BSDF'];p.inputs['Base Color'].default_value=(.05,.05,.052,1);p.inputs['Roughness'].default_value=.9;a.data.materials.append(raw)
                for f in g:f.material_index=len(a.data.materials)-1
            P=[M@v.co for v in bm.verts if v.is_boundary or abs((M@v.co).x)>.862];bm.to_mesh(a.data);bm.free()
            if P:
                at=sum(P,V())/len(P)
                for i,col in enumerate(((.012,.012,.013),(.16,.012,.010))):
                    cu=D.curves.new('WIRE_'+sd,'CURVE');cu.dimensions='3D';cu.bevel_depth=.0011;cu.bevel_resolution=2;sp=cu.splines.new('BEZIER');sp.bezier_points.add(2);L=.05+.03*i
                    for b,q in zip(sp.bezier_points,((0,0,0),(sx*.022,-.006*i,-.012),(sx*(.026+.008*i),-.012-.010*i,-L))):b.co=at+V((0,.008*i,0))+V(q);b.handle_left_type=b.handle_right_type='AUTO'
                    m=D.materials.new('WIRE');m.use_nodes=True;m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(*col,1);cu.materials.append(m);w=D.objects.new('WIRE_'+sd,cu);bpy.context.scene.collection.objects.link(w);w.parent=a;w.matrix_parent_inverse=Mi
    if window:drop([o for o in[part('GLASS_FL')] if o])
def swap(cabin=True,front=None,damaged=True):
    if os.environ.get('HEARSE_OLD')=='1' or _col('hearse'):return car()
    import hero;disk(hero);S=bpy.context.scene;up=bpy.context.view_layer.update
    os.environ['HERO_HEARSE']='0'
    old=D.collections.get('HEARSE');mats=set()
    if old:
        mats={s.material for o in old.all_objects for s in o.material_slots if s.material}
        for o in D.objects:
            if o.parent and o.parent.name in old.all_objects and o.name not in old.all_objects:w=o.matrix_world.copy();o.parent=None;o.matrix_world=w
        drop(list(old.all_objects));D.collections.remove(old);purge(mats)
    if front is None:front=any(t in a for a in sys.argv for t in FRONT)
    root=_empty('CAR~',(0,0,0));up();P=hero.add('hearse',at=(0,OY,0),rotz=180,parent=root);worn(P);R=P['HEARSE_ROOT'];R.name='HERO_HEARSE_ROOT';root.name='HEARSE_ROOT';up()
    pts=[]
    for n in SKIN:
        o=P.get(n) if n in P else None
        if o:a=np.empty(len(o.data.vertices)*3,np.float32);o.data.vertices.foreach_get('co',a);M=np.array(o.matrix_world);pts.append(a.reshape(-1,3)@M[:3,:3].T+M[:3,3])
    pts=np.concatenate(pts)[::2].astype(np.float32);me=D.meshes.new('BODY');me.vertices.add(len(pts));me.vertices.foreach_set('co',pts.ravel());me.update()
    for n in('H_tail','H_tailbar'):
        if n not in D.materials:m=D.materials.new(n);m.use_nodes=True
        me.materials.append(D.materials[n])
    body=D.objects.new('BODY',me);S.collection.objects.link(body);body.parent=root;body.hide_render=True;up();_under(P['HEARSE_BODY'],body)
    for n in('FL','FR','RL','RR'):
        w=P['WHEEL_'+n];w.name='HERO_WHEEL_'+n;at=w.matrix_world.translation.copy();c=_empty('WHEEL_'+n,(0,0,0))
        q=w.parent;c.parent=q;c.matrix_parent_inverse=q.matrix_world.inverted()@Matrix.Translation(at);up();_under(w,c)
    if cabin:
        drop([P[n] for n in('CURTAIN_L','CURTAIN_R','CURTAIN_ROD_L','CURTAIN_ROD_R') if n in P])
        C=hero.add('cabin',at=(0,0,0));worn(C);up();q=C['HERO_cabin_ROOT'];q.parent=P['HEARSE_BODY'];q.matrix_parent_inverse=Matrix();q.matrix_world=R.matrix_world.copy();up();kill=[];Ri=R.matrix_world.inverted()
        def ahead(o):
            y=[(Ri@o.matrix_world@V(b)).y for b in o.bound_box] if o.type in('MESH','FONT','CURVE') else [(Ri@o.matrix_world.translation).y]
            return min(y)>.15 or(min(y)>0 and max(y)>.5)
        for n,o in C.items():
            if n in DOUBLE:kill+=[o,*o.children_recursive]
            elif not front and o.type!='EMPTY' and ahead(o):kill.append(o)
            elif o.hide_render and n.startswith('CURTAIN_TIED'):kill.append(o)

        e=P.get('DECK_edge');fm=D.materials.get('N_后厢地板')
        if e and fm:
            e.location.z-=.008;e.data=e.data.copy();e.data.materials.clear();e.data.materials.append(fm);t=fm.node_tree.nodes
            for n in t:
                if n.type=='MAPPING' and abs(n.inputs['Scale'].default_value[0]-70)<1:n.inputs['Scale'].default_value=(210,9,210)
                if n.type=='MIX' and n.data_type=='RGBA':
                    a,b=n.inputs[6],n.inputs[7];x,y=V(a.default_value),V(b.default_value);a.default_value=x*.75+y*.25;b.default_value=y*.75+x*.25
        for m in D.materials:
            if m.name.split('.')[0]=='N_黑绒' and m.node_tree:
                for n in m.node_tree.nodes:
                    if n.type=='TEX_IMAGE' and 'velvet' in n.image.name:n.projection='BOX';n.projection_blend=.2
        kill={o.name for o in kill};cm={s.material for n in kill for s in D.objects[n].material_slots if s.material};drop([D.objects[n] for n in kill]);purge(cm)
    for k,v in LOOK.items():R[k]=v
    if damaged:damage()
    up();print('HEARSE swapped; hero root at',[round(x,3) for x in R.matrix_world.translation]);return R
def roses(root_name='ROSES_BARE_ROOT',at=None,rot=None,state='BARE',seed=5,whole=((-.09,-.36),(.10,-.22),(-.04,.21))):
    """render script"""
    import hero;disk(hero);sys.path.insert(0,os.path.dirname(LIB)+'/props_src');import roses as RO
    old=D.objects.get(root_name);mats=set()
    if old:
        kids=list(old.children_recursive);mats={s.material for o in kids for s in o.material_slots if s.material};c=old.users_collection[0];drop(kids+[old])
        if not c.all_objects and c!=bpy.context.scene.collection:D.collections.remove(c)
        purge(mats)
    r=_empty(root_name,at or (0,0,.6065));r.rotation_euler=rot or (0,0,3.14159265);P=hero.add('roses',parent=r);worn(P);bpy.context.view_layer.update();RO.roses_state(P['ROSES_ROOT'],state,seed=seed)
    if whole and state=='BARE':
        H=RO._heads(P['ROSES_ROOT']);keep=[]
        for x,y in whole:
            o=min((o for o in H if o not in keep and .35<o.get('open',0)<.95),key=lambda o:(RO._M(o['rest']).translation.xy-V((x,y))).length);keep.append(o)
        for o in H:RO._hide(o,o not in keep)
        for o in keep:
            m=RO._slid(RO._M(o['rest']),(0,.054),5.4);o.matrix_basis=m;st=RO._stem(P['ROSES_ROOT'],o)
            if st:st.matrix_basis=m@RO._M(o['rest']).inverted()@RO._M(st['rest']);RO._hide(st,False)
    dead=[o for o in P.values() if o.hide_render];drop(dead);purge();print('ROSES',state,'left',sum(o.name.startswith('ROSE_') for o in _col('roses').all_objects),'heads');return r
