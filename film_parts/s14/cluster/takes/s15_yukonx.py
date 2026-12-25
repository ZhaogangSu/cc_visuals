"""render script"""
import bpy,bmesh,math,random,os
import numpy as np
from mathutils import Vector,Matrix,Euler,Quaternion,noise
from mathutils.bvhtree import BVHTree
D=bpy.data;A=np.array;rad=math.radians;pi=math.pi
HERO=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'hero','yukon.blend')
if not os.path.exists(HERO):HERO='/home/user/vrcg/cluster/hero/yukon.blend'
R180=A([-1.,-1.,1.])
WX=A([0,1.313,1.4]);WT=A([0,-.8269,.5623]);WN=A([0,.5623,.8269])
SNOW=(.60,.59,.57);SALT=(.36,.365,.37);MUD=(.082,.080,.075)
def scn():return bpy.context.scene
def _col():
    c=D.collections.get('育空X')
    if not c:c=D.collections.new('育空X');scn().collection.children.link(c)
    return c
def curves(idb):
    ad=idb.animation_data
    if ad and ad.action:
        for l in ad.action.layers:
            for s in l.strips:
                for b in s.channelbags:yield from b.fcurves
def key(o,path,f,v=None,idx=-1,interp='LINEAR'):
    if v is not None:
        if path.startswith('['):o[path[2:-2]]=v
        else:setattr(o,path,v)
    o.keyframe_insert(path,index=idx,frame=f)
    for c in curves(o):
        if c.data_path==path:
            for k in c.keyframe_points:
                if abs(k.co.x-f)<.01:k.interpolation=interp
def nz3(P,s,o=0):return A([noise.noise(Vector((p[0]*s+o,p[1]*s+o*.7,p[2]*s-o))) for p in P])
def fbm(P,s,o=0,n=3):
    r=0;a=1.
    for i in range(n):r=r+a*nz3(P,s*2**i,o+i*7.3);a*=.5
    return r

def nd(t,k,ins={},**p):
    n=t.nodes.new(k)
    for a,b in p.items():setattr(n,a,b)
    for a,b in ins.items():
        if isinstance(b,bpy.types.NodeSocket):t.links.new(b,n.inputs[a])
        else:n.inputs[a].default_value=b
    return n
class S:
    """render script"""
    def __init__(s,t,o):s.t=t;s.o=o
    def m(s,op,b=0.,c=None,clamp=False):
        n=s.t.nodes.new('ShaderNodeMath');n.operation=op;n.use_clamp=clamp;s.t.links.new(s.o,n.inputs[0])
        for i,v in((1,b),(2,c)):
            if v is None:continue
            if isinstance(v,S):s.t.links.new(v.o,n.inputs[i])
            else:n.inputs[i].default_value=v
        return S(s.t,n.outputs[0])
    __add__=lambda s,b:s.m('ADD',b);__radd__=__add__;__mul__=lambda s,b:s.m('MULTIPLY',b);__rmul__=__mul__;__sub__=lambda s,b:s.m('SUBTRACT',b)
    def __rsub__(s,b):return s*-1.+b
    def max(s,b):return s.m('MAXIMUM',b)
    def min(s,b):return s.m('MINIMUM',b)
    def abs(s):return s.m('ABSOLUTE')
    def pw(s,b):return s.m('POWER',b)
    def st(s,a,b,c=0.,d=1.):return S(s.t,nd(s.t,'ShaderNodeMapRange',{0:s.o,1:a,2:b,3:c,4:d},interpolation_type='SMOOTHSTEP').outputs[0])
def tn(t,v,scale,detail=4,rough=.55,stretch=None):
    if stretch:v=nd(t,'ShaderNodeVectorMath',{0:v,1:stretch},operation='MULTIPLY').outputs[0]
    return S(t,nd(t,'ShaderNodeTexNoise',{'Vector':v,'Scale':scale,'Detail':detail,'Roughness':rough}).outputs[0])
def rootco(t,root):n=nd(t,'ShaderNodeTexCoord');n.object=root;return n.outputs['Object']
def pbsdf(m):return next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
def mat(n,col,rough=.5,metal=0,**kw):
    m=D.materials.get('育空X_'+n)
    if m:return m
    m=D.materials.new('育空X_'+n);m.use_nodes=True;b=pbsdf(m);b.inputs['Base Color'].default_value=(*col,1);b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal
    for k,v in kw.items():b.inputs[k.replace('_',' ')].default_value=v
    return m
def snowmat():
    m=D.materials.get('育空X_雪壳')
    if m:return m
    m=mat('雪壳',SNOW,.78,0,Subsurface_Weight=.22,Subsurface_Scale=.012);t=m.node_tree;b=pbsdf(m);v=nd(t,'ShaderNodeTexCoord').outputs['Object'];g=nd(t,'ShaderNodeAttribute',attribute_name='脏').outputs['Fac']
    n1=tn(t,v,14,6);n2=tn(t,v,90,5);n3=tn(t,v,420,3);d=(S(t,g)+n1*.9-.45+(n2-.5)*.5).st(.12,.88)
    c1=nd(t,'ShaderNodeMix',{0:d.o,6:(.64,.65,.66,1),7:(.215,.213,.205,1)},data_type='RGBA').outputs[2];c2=nd(t,'ShaderNodeMix',{0:(n2*(d.st(.5,1.))).st(.45,.62).o,6:c1,7:(*MUD,1)},data_type='RGBA').outputs[2];t.links.new(c2,b.inputs['Base Color'])
    t.links.new((n1*.35+.42-d*.12).o,b.inputs['Roughness']);h=n2*.6+n3*.4;t.links.new(nd(t,'ShaderNodeBump',{'Strength':.75,'Distance':.004,'Height':h.o}).outputs[0],b.inputs['Normal']);return m
def dirty(m,root,k):
    """render script"""
    b=pbsdf(m)
    if not b or m.get('yx'):return
    m['yx']=1;t=m.node_tree;v=rootco(t,root);x,y,z=[S(t,o) for o in nd(t,'ShaderNodeSeparateXYZ',{0:v}).outputs]
    n1=tn(t,v,3.2,8,.62);n2=tn(t,v,26,6,.6);n3=tn(t,v,150,3);dr=tn(t,v,16,5,.5,(1.,1.,.045));sp=tn(t,v,75,2,.5)
    low=z.st(.98,.27);fan=0
    for cy in(1.40,-1.75):fan=((y-cy)*(1.) + (z*-.55+.25)).abs().st(.55,.05)*z.st(1.02,.45) if isinstance(fan,int) else fan.max(((y-cy)+(z*-.55+.25)).abs().st(.55,.05)*z.st(1.02,.45))
    tail=y.st(-2.18,-2.45)*z.st(1.45,.6,.10,1.);film=(low*.74).max(fan*.70).max(tail*.70);run=tn(t,v,21,5,.6,(1.,1.,.030));wash=((run+(n1-.5)*.5).st(.50,.66)*.88).max((n1+(n2-.5)*.25).st(.56,.68)*.75)
    f=((film+(n1-.5)*.9+(dr-.5)*.75*film.st(.05,.5)+(n2-.5)*.35).st(.18,.92)*film.st(.02,.30)*(1.-wash))
    spots=((sp+(n1-.5)*.25).st(.60,.645)*(z.st(1.10,.40)).max(tail*.6)*film.st(.03,.4))
    f=(f*.86).max(spots*.80)*k;mudz=(z.st(.72,.34)*(n1*.8+n2*.4).st(.42,.75)*(1.-wash*.7)*k).min(1.)
    c=b.inputs['Base Color'];src=c.links[0].from_socket if c.is_linked else tuple(c.default_value);shade=nd(t,'ShaderNodeMix',{0:n2.st(.35,.7).o,6:(.225,.228,.228,1),7:(.47,.475,.48,1)},data_type='RGBA').outputs[2]
    a=nd(t,'ShaderNodeMix',{0:f.min(1.).o,6:src,7:shade},data_type='RGBA').outputs[2];a=nd(t,'ShaderNodeMix',{0:(mudz*.85).o,6:a,7:(.105,.103,.098,1)},data_type='RGBA').outputs[2];t.links.new(a,c)
    al=f.max(mudz*.9).min(1.)
    def blend(nm,to):
        i=b.inputs[nm];s=S(t,i.links[0].from_socket) if i.is_linked else None;d0=i.default_value if s is None else 0;r=(s*(1.-al) if s else (1.-al)*d0)+al*to;t.links.new(r.o,i)
    blend('Roughness',.86);blend('Metallic',0.)
    if b.inputs['Coat Weight'].default_value>0 or b.inputs['Coat Weight'].is_linked:blend('Coat Weight',0.)
    old=b.inputs['Normal'].links[0].from_socket if b.inputs['Normal'].is_linked else None;q=nd(t,'ShaderNodeBump',{'Strength':.5,'Distance':.0014,'Height':((n3*.4+n2*.6)*al+al*.5).o})
    if old:t.links.new(old,q.inputs['Normal'])
    t.links.new(q.outputs[0],b.inputs['Normal'])
    if m.name.endswith('_groove'):
        s=(tn(t,v,30,4)+(n2-.5)*.5).st(.40,.52);c0=b.inputs['Base Color'].links[0].from_socket;t.links.new(nd(t,'ShaderNodeMix',{0:s.o,6:c0,7:(.46,.465,.47,1)},data_type='RGBA').outputs[2],b.inputs['Base Color'])
def dirtywheel(m,k):
    """render script"""
    b=pbsdf(m)
    if not b or m.get('yx'):return
    m['yx']=1;t=m.node_tree;v=nd(t,'ShaderNodeTexCoord').outputs['Object'];n1=tn(t,v,7,7,.62);n2=tn(t,v,48,6);n3=tn(t,v,260,3);kind=m.name.split('.')[0].split('_')[-1]
    al=((n1+(n2-.5)*.6).st(.42,.74)*{'tireletter':.22,'tire':.55,'groove':.95}.get(kind,.62)*k).min(1.);col=nd(t,'ShaderNodeMix',{0:(n2+(n3-.5)*.4).st(.38,.66).o,6:(.13,.13,.127,1),7:(.40,.405,.41,1)},data_type='RGBA').outputs[2];c=b.inputs['Base Color'];src=c.links[0].from_socket if c.is_linked else tuple(c.default_value)
    a=nd(t,'ShaderNodeMix',{0:al.o,6:src,7:col},data_type='RGBA').outputs[2]
    if kind=='groove':a=nd(t,'ShaderNodeMix',{0:(tn(t,v,30,4)+(n2-.5)*.5).st(.40,.52).o,6:a,7:(.46,.465,.47,1)},data_type='RGBA').outputs[2]
    t.links.new(a,c)
    for nm,to in(('Roughness',.86),('Metallic',0.),('Coat Weight',0.)):
        i=b.inputs[nm];s=S(t,i.links[0].from_socket) if i.is_linked else None;d0=i.default_value;t.links.new(((s*(1.-al) if s else (1.-al)*d0)+al*to).o,i)
    old=b.inputs['Normal'].links[0].from_socket if b.inputs['Normal'].is_linked else None;q=nd(t,'ShaderNodeBump',{'Strength':.5,'Distance':.0012,'Height':((n3*.4+n2*.6)*al+al*.6).o})
    if old:t.links.new(old,q.inputs['Normal'])
    t.links.new(q.outputs[0],b.inputs['Normal'])

class Bag:
    def __init__(s):s.v=[];s.f=[];s.m=[];s.a=[];s.k=0
    def add(s,V,F,m=0,a=0.):
        V=np.asarray(V,float).reshape(-1,3);s.v.append(V);s.f+=[tuple(int(i)+s.k for i in f) for f in F];s.m+=[m]*len(F);s.a.append(np.broadcast_to(np.asarray(a,float),(len(V),)).copy());s.k+=len(V)
    def obj(s,name,mats,parent,smooth=False,attr='脏'):
        me=D.meshes.new(name);V=np.concatenate(s.v) if s.v else np.zeros((0,3));me.from_pydata(V.tolist(),[],s.f)
        for m in mats:me.materials.append(m)
        me.polygons.foreach_set('material_index',s.m);me.polygons.foreach_set('use_smooth',[smooth]*len(s.f))
        if s.a:q=me.attributes.new(attr,'FLOAT','POINT');q.data.foreach_set('value',np.concatenate(s.a).astype('f'))
        me.update();o=D.objects.new(name,me);_col().objects.link(o);o.parent=parent;return o
def ico(r,sub=1,seed=0,rough=.3,sq=(1,1,1)):
    b=bmesh.new();bmesh.ops.create_icosphere(b,subdivisions=sub,radius=1);V=A([v.co[:] for v in b.verts]);F=[[v.index for v in f.verts] for f in b.faces];b.free()
    n=nz3(V,1.6,seed*3.1)+.5*nz3(V,4.1,seed);return V*(1+rough*n)[:,None]*r*A(sq),F

class Yukon:pass
def apply(root,dirt=1.,crust=True,holes=True,frost=1.,crack='R',lod=False,seed=15):
    Yk=Yukon();Yk.root=root;Yk.scale_amt=dirt;Yk.first=None;Yk.vel=None;Yk.seed=seed;cn='HERO_yukon'+('_LOD' if lod else '');sf='_LOD' if lod else ''
    with D.libraries.load(HERO) as(a,b):b.collections=[cn]
    col=b.collections[0];scn().collection.children.link(col);O={}
    for o in col.objects:
        n=o.name.split('.')[0]
        if sf and n.endswith(sf):n=n[:-4]
        O[n]=o
    hr=O['yukon_ROOT'];Yk.O=O;Yk.hero=hr;old=D.objects['育空_车身'];sprung=old.parent or root
    hr.parent=sprung;hr.matrix_parent_inverse=Matrix();hr.location=(0,0,0);hr.rotation_euler=(0,0,pi)
    d=hr.driver_add('scale',0).driver;v=d.variables.new();v.targets[0].id=old;v.targets[0].data_path='scale[0]';d.type='AVERAGE'
    bpy.context.view_layer.update()

    for w in('FL','FR','RL','RR'):
        e=O['yukon_steer_'+w];l=A(e.location)*R180;e.parent=root;e.matrix_parent_inverse=Matrix();e.location=l;e.rotation_euler=(0,0,pi)
        q=D.objects['育空_轮_'+w];sg=-1. if w[1]=='R' else 1.;d=O['yukon_wheel_'+w].driver_add('rotation_euler',0).driver;d.type='SCRIPTED';v=d.variables.new();v.name='v';v.targets[0].id=q;v.targets[0].data_path='rotation_euler[0]';d.expression=f'v*{sg}';q.hide_render=True

    for n in[n for n in O if n.startswith('yukon_light_')]:D.objects.remove(O.pop(n))
    for prop,mn in(('low','育空_大灯'),('drl','育空_日行灯'),('tail','育空_尾灯')):
        m=D.materials.get(mn);b=pbsdf(m) if m else None
        if b is None:hr[prop]=1.;continue
        e=b.inputs['Emission Strength'].default_value or 1.;hr[prop]=1.
        d=hr.driver_add(f'["{prop}"]').driver;d.type='SCRIPTED';v=d.variables.new();v.name='v';v.targets[0].id_type='MATERIAL';v.targets[0].id=m;v.targets[0].data_path=f'node_tree.nodes["{b.name}"].inputs["Emission Strength"].default_value';d.expression=f'v/{e:.4f}'
    hr['drl_gain']=1.

    HX={o for o in O.values()}
    def world(o):
        M=Matrix()
        p=o
        while p and p is not hr:M=(Matrix.Translation(p.location)@p.rotation_euler.to_matrix().to_4x4() if p.rotation_mode!='QUATERNION' else p.matrix_basis)@M;p=p.parent
        return A(M)
    Yk.world=world
    def grab(names,keep=None):
        V=[];F=[];MI=[];k=0;ms=[]
        for n in names:
            o=O[n];me=o.data;c=np.empty(len(me.vertices)*3,'f');me.vertices.foreach_get('co',c);M=world(o);c=c.reshape(-1,3)@M[:3,:3].T+M[:3,3];V.append(c)
            for p in me.polygons:
                mt=me.materials[p.material_index]
                if keep and not keep(mt.name):continue
                if mt not in ms:ms.append(mt)
                F.append([i+k for i in p.vertices]);MI.append(ms.index(mt))
            k+=len(c)
        return np.concatenate(V),F,MI,ms
    shell=[n for n in O if n.startswith(('yukon_door','yukon_glass_F','yukon_glass_R','yukon_glass_q','yukon_glass_r')) or n in('yukon_body','yukon_hood','yukon_windshield','yukon_tailgate')]
    V,F,MI,ms=grab(shell);Yk.tree=BVHTree.FromPolygons([tuple(v) for v in V],F);Yk.tmat=[ms[i].name for i in MI]
    tr=lambda n:{'yukon_M_glass_front':'育空_风挡','yukon_M_glass_side':'育空_风挡','yukon_M_glass_tint':'育空_黑膜','yukon_M_chrome':'育空_铬','yukon_M_paint':'育空_漆'}.get(n.split('.')[0],'育空_黑塑料')
    me=D.meshes.new('育空_替身');me.from_pydata((V*R180).tolist(),[],F);nm=[];mi=[]
    for m in ms:
        q=D.materials.get(tr(m.name))
        if q not in nm:nm.append(q)
        mi.append(nm.index(q))
    for q in nm:me.materials.append(q)
    me.polygons.foreach_set('material_index',[mi[i] for i in MI]);me.update();old.shape_key_clear();old.data=me;old.hide_render=True;old.hide_viewport=False;old.visible_shadow=False
    wt=BVHTree.FromPolygons(*[(lambda v,f:([tuple(p) for p in v],f))(*grab(['yukon_windshield'])[:2])][0]);Yk.wtree=wt
    def gl(P):
        """render script"""
        h=wt.ray_cast(Vector(A(P)+WN*.25),Vector(-WN))
        if h[0] is None:return A(P,float),WN.copy()
        n=A(h[1]);return A(h[0]),(n if n@WN>0 else -n)
    Yk.gl=gl
    def glass(x,z):
        h=wt.ray_cast(Vector((-x,3.,z)),Vector((0,-1,0)))
        if h[0] is None:return Vector((x,-1,z)),Vector((0,-.56,.83))
        n=A(h[1]);n=n if n@WN>0 else -n;return Vector(A(h[0])*R180),Vector(n*R180)
    Yk.glass=glass

    bo=D.objects['育空_弹孔件'];bo.shape_key_clear();bo.hide_render=True;cs=[]
    for p in bo.data.polygons:
        if p.material_index==0:c=p.center;cs.append((c.x,c.z)) if c.z>1.42 else None
    for vv in bo.data.vertices:
        if vv.co.z>1.36 or vv.co.y>-1.5:
            q,n=glass(vv.co.x,vv.co.z)
            if abs(q.y-vv.co.y)<.3:vv.co.y=q.y-.003
    Yk.hole=[glass(*c) for c in sorted(cs,key=lambda c:-c[0])]

    for s in('L','R'):
        o=O['yukon_mirror_'+s];q=D.objects['育空_后视镜_'+s];me=o.data.copy();c=np.empty(len(me.vertices)*3,'f');me.vertices.foreach_get('co',c);cn=np.empty(len(me.loops)*3,'f');me.corner_normals.foreach_get('vector',cn);c=(c.reshape(-1,3)+A(world(o))[:3,3])*R180;me.vertices.foreach_set('co',c.astype('f').ravel());me.normals_split_custom_set((cn.reshape(-1,3)*R180).tolist());me.update()
        q.shape_key_clear();q.data=me;q.hide_render=False;o.hide_render=o.hide_viewport=True
    for n in('育空_牌照前','育空_牌照后'):
        if n in D.objects:D.objects[n].hide_render=True

    if dirt:
        for o in O.values():
            if o.type=='MESH':
                for m in o.data.materials:
                    b_=m.name.split('.')[0][8:]
                    if b_ in('paint','blackplastic','glossblack','chrome','darkchrome','rubber','steel','plate','plateink','condenser','tire','groove','rimface','rimpaint','tireletter','reflector','lug'):dirtywheel(m,dirt) if b_ in('tire','groove','rimface','rimpaint','tireletter','lug') else dirty(m,O['yukon_ROOT'],dirt)
    windglass(Yk,frost,holes)
    if holes:bullet(Yk)
    if crust and not lod:snowcrust(Yk)
    if not lod:lampwet(Yk,crack)
    wreckkeys(Yk,grab,world)
    Yk.wipe=lambda *a,**k:wipe(Yk,*a,**k);Yk.window=lambda f,open_,which='FR':window(Yk,f,open_,which);Yk.wreck=lambda amount,frame,debris=True:wreck(Yk,amount,frame,debris)
    def lamp(prop,val,frame):
        try:hr.driver_remove(f'["{prop}"]')
        except TypeError:pass
        key(hr,f'["{prop}"]',frame,float(val))
    Yk.lamp=lamp
    def steer(frame,deg):
        for w in('FL','FR'):e=O['yukon_steer_'+w];e.rotation_euler=(0,0,pi+rad(deg));key(e,'rotation_euler',frame)
    Yk.steer=steer
    def door(w,frame,deg):o=O['yukon_door_'+w];o.rotation_euler=(0,0,rad(deg)*(1 if w[1]=='R' else -1));key(o,'rotation_euler',frame)
    Yk.door=door
    def fold(s,frame,deg):
        q=D.objects['育空_后视镜_'+s];h=D.objects.get('育空X_镜铰_'+s)
        if not h:h=D.objects.new('育空X_镜铰_'+s,None);_col().objects.link(h);h.parent=q.parent;hp=Vector((.965 if s=='L' else -.965,-.90,1.33));h.location=hp;q.parent=h;q.matrix_parent_inverse=Matrix();q.location=-hp
        h.rotation_euler=(0,0,rad(deg)*(1 if s=='L' else -1));key(h,'rotation_euler',frame)
    Yk.fold=fold
    return Yk
def wsco(P):q=P-WX;return np.stack([P[...,0],q@WT],-1)

WP=((-.60,-.0565,.61),(.055,-.0565,.56))
def windglass(Yk,frost,holes):
    o=Yk.O['yukon_windshield'];m=D.materials.new('育空X_风挡');m.use_nodes=True;t=m.node_tree;t.nodes.clear();v=rootco(t,Yk.hero);x,y,z=[S(t,q) for q in nd(t,'ShaderNodeSeparateXYZ',{0:v}).outputs];w=(y-WX[1])*float(WT[1])+(z-WX[2])*float(WT[2])
    n1=tn(t,v,6,7,.6);n2=tn(t,v,45,6,.65);n3=tn(t,v,260,4,.6);xn=tn(t,v,20,8,.75,(1.,1.,1.))
    swept=None;ridge=None;arcs=None
    for px,pv,ln in WP:
        dx=x-px;dv=w-pv;r=(dx.m('MULTIPLY',dx)+dv.m('MULTIPLY',dv)).pw(.5);a=dv.m('ARCTAN2',dx);r0,r1=ln*.06,ln*1.06;j=(n2-.5)*.006
        s=(r+j).st(r1+.001,r1-.003)*r.st(r0,r0+.006)*a.st(-.06,.0)*(a+j).st(1.735,1.715)
        g=((r-r1+j).abs().st(.016,.002)*a.st(-.1,.1)*a.st(1.75,1.70)).max((((a-1.722)*r)+j).abs().st(.017,.002)*r.st(r0,r0+.05)*r.st(r1+.004,r1-.004))

        cv=nd(t,'ShaderNodeCombineXYZ',{0:(r*210.).o,1:(a*2.2).o,2:px*9.}).outputs[0];q=S(t,nd(t,'ShaderNodeTexNoise',{'Vector':cv,'Scale':1.,'Detail':4,'Roughness':.7}).outputs[0]).st(.50,.78)*s
        swept=s if swept is None else swept.max(s);ridge=g if ridge is None else ridge.max(g);arcs=q if arcs is None else arcs.max(q)
    edge=(x.abs()+w*.27).st(.60,.86).max(w.st(.55,.715)).max(w.st(.06,-.08));un=1.-swept
    fr=(un*(edge*.85+(xn-.5)*1.5+(n1-.5)*.8+.08).st(.28,.95)*frost).max(ridge*(n2*.8+n1*.6).st(.45,.85)*frost)
    film=(un*(n1*.5+n2*.35).st(.20,.62)*.30).max(arcs*.17).max(n1.st(.4,.9)*.035)
    dr=tn(t,v,38,3,.5,(1.,.05,.05));st_=dr.st(.64,.70)*n1.st(.42,.60)*un*.30
    dust=None;hol=None
    if holes:
        for (c,n),(r0,rz,*_) in zip(Yk.hole,HOLEK):
            c=A(c)*R180;d=nd(t,'ShaderNodeVectorMath',{0:v,1:tuple(c)},operation='DISTANCE').outputs['Value'];d=S(t,d);h=(d+(n3-.5)*.0022).st(r0+.0004,r0);q=(d+(n2-.5)*.022).st(rz*1.55,r0)*n3.st(.25,.70)*.62;pt=(d+(n2-.5)*.008).st(rz*2.0,rz*.6)
            dust=q if dust is None else dust.max(q);hol=h if hol is None else hol.max(h);patch=pt if 'patch' not in locals() else patch.max(pt)
    tr=nd(t,'ShaderNodeBsdfTransparent',{0:(.86,.92,.89,1)});rough=(film*.9+.008).o;gl=nd(t,'ShaderNodeBsdfGlossy',{0:(1,1,1,1),1:rough});fz=nd(t,'ShaderNodeFresnel',{0:1.52}).outputs[0];fz=S(t,fz)*1.4
    if holes:fz=fz*(1.-patch*.85)
    a=nd(t,'ShaderNodeMixShader',{0:fz.o,1:tr.outputs[0],2:gl.outputs[0]});al=film.max(st_)
    if holes:al=al.max(dust)
    df=nd(t,'ShaderNodeBsdfDiffuse',{0:(.50,.49,.47,1)});b=nd(t,'ShaderNodeMixShader',{0:al.min(.9).o,1:a.outputs[0],2:df.outputs[0]})
    bp=nd(t,'ShaderNodeBump',{'Strength':.8,'Distance':.002,'Height':(n2*.5+n3*.5).o}).outputs[0];wd=nd(t,'ShaderNodeBsdfDiffuse',{0:(.66,.70,.74,1),'Normal':bp});wt=nd(t,'ShaderNodeBsdfTranslucent',{0:(.55,.60,.66,1)});wm=nd(t,'ShaderNodeMixShader',{0:.35,1:wd.outputs[0],2:wt.outputs[0]})
    c=nd(t,'ShaderNodeMixShader',{0:(fr*(n3*.6+.62)).min(.94).o,1:b.outputs[0],2:wm.outputs[0]});out=nd(t,'ShaderNodeOutputMaterial')
    if holes:
        e=nd(t,'ShaderNodeBsdfTransparent',{0:(1,1,1,1)});c=nd(t,'ShaderNodeMixShader',{0:hol.o,1:c.outputs[0],2:e.outputs[0]})
    t.links.new(c.outputs[0],out.inputs[0]);o.data.materials.clear();o.data.materials.append(m)

    m2=next(q for q in Yk.O['yukon_glass_FR'].data.materials).copy();m2.name='育空X_侧窗';t=m2.node_tree;ou=next(n for n in t.nodes if n.type=='OUTPUT_MATERIAL');src=ou.inputs[0].links[0].from_socket;v=rootco(t,Yk.hero);z=S(t,nd(t,'ShaderNodeSeparateXYZ',{0:v}).outputs[2]);n1=tn(t,v,7,7,.62);n2=tn(t,v,60,6);dr=tn(t,v,45,3,.5,(1.,1.,.05))
    f=(((z.st(1.44,1.29)*.8+(n1-.5)*1.3).st(.35,1.)*.75*frost).max(n1.st(.3,.75)*.16)).max(dr.st(.62,.69)*.22)*(n2*.6+.6)
    df=nd(t,'ShaderNodeBsdfDiffuse',{0:(.52,.52,.51,1)});t.links.new(nd(t,'ShaderNodeMixShader',{0:f.min(.9).o,1:src,2:df.outputs[0]}).outputs[0],ou.inputs[0])
    for w in('FL','FR'):Yk.O['yukon_glass_'+w].data.materials[0]=m2

HOLEK=((.0044,.0135,14,35,.55,3),(.0050,.0165,17,205,.25,5),(.0041,.0115,12,300,.80,2))
def crackmat():
    m=D.materials.get('育空X_裂纹')
    if m:return m
    m=D.materials.new('育空X_裂纹');m.use_nodes=True;t=m.node_tree;t.nodes.clear();a=S(t,nd(t,'ShaderNodeAttribute',attribute_name='碎').outputs['Fac'])
    tr=nd(t,'ShaderNodeBsdfTransparent',{0:(.92,.97,.95,1)});g=nd(t,'ShaderNodeBsdfGlossy',{0:(.9,1.,.97,1),1:.10});d=nd(t,'ShaderNodeBsdfDiffuse',{0:(.70,.75,.74,1)});tl=nd(t,'ShaderNodeBsdfTranslucent',{0:(.62,.70,.68,1)});w=nd(t,'ShaderNodeMixShader',{0:.45,1:d.outputs[0],2:tl.outputs[0]})
    q=nd(t,'ShaderNodeMixShader',{0:.42,1:tr.outputs[0],2:g.outputs[0]});r=nd(t,'ShaderNodeMixShader',{0:a.min(1.).o,1:q.outputs[0],2:w.outputs[0]});t.links.new(r.outputs[0],nd(t,'ShaderNodeOutputMaterial').inputs[0]);return m
def facetmat():
    m=D.materials.get('育空X_碎面')
    if m:return m
    m=D.materials.new('育空X_碎面');m.use_nodes=True;t=m.node_tree;t.nodes.clear();a=S(t,nd(t,'ShaderNodeAttribute',attribute_name='碎').outputs['Fac']);v=nd(t,'ShaderNodeTexCoord').outputs['Object'];n=tn(t,v,520,4,.7);n2=tn(t,v,150,3)
    tr=nd(t,'ShaderNodeBsdfTransparent',{0:(.86,.92,.89,1)});g=nd(t,'ShaderNodeBsdfGlossy',{0:(1,1,1,1),1:.02});f=S(t,nd(t,'ShaderNodeFresnel',{0:1.52}).outputs[0])*1.5*a.st(.12,.75);q=nd(t,'ShaderNodeMixShader',{0:f.o,1:tr.outputs[0],2:g.outputs[0]})
    d=nd(t,'ShaderNodeBsdfDiffuse',{0:(.66,.71,.70,1),'Normal':nd(t,'ShaderNodeBump',{'Strength':1.,'Distance':.0012,'Height':n.o}).outputs[0]});r=nd(t,'ShaderNodeMixShader',{0:(a*(n*.9+n2*.7)).st(.12,.78).o,1:q.outputs[0],2:d.outputs[0]});t.links.new(r.outputs[0],nd(t,'ShaderNodeOutputMaterial').inputs[0]);return m
def bullet(Yk):
    R=random.Random(Yk.seed);bg=Bag();ch=Bag();Yk.holeframes=[]
    for hi,(c,n) in enumerate(Yk.hole):
        c=A(c)*R180;n=A(n)*R180;u=np.cross(WT,n);u/=np.linalg.norm(u);v=np.cross(n,u);Yk.holeframes.append((c,u,v,n))
        def P(a,r,h=0.):q,nn=Yk.gl(c+u*math.cos(a)*r+v*math.sin(a)*r);return q+nn*h
        r0,rz,k,tilt,pull_,arcs_=HOLEK[hi%len(HOLEK)];tilt=rad(tilt);kf=k+R.randint(5,9);An=sorted(2*pi*i/kf+R.uniform(-.8,.8)*pi/kf for i in range(kf));RR=[r0,r0+(rz-r0)*.28,r0+(rz-r0)*.62,rz]

        jit=[[1+R.uniform(-.16,.16) for _ in range(kf)] for _ in RR]
        for j in range(len(RR)-1):
            for i in range(kf):
                if j==2 and R.random()<.45:continue
                i2=(i+1)%kf;a0,a1=An[i],An[i2]+(2*pi if i2==0 else 0);q=A([P(a0,RR[j]*jit[j][i]),P(a1,RR[j]*jit[j][i2]),P(a1,RR[j+1]*jit[j+1][i2]),P(a0,RR[j+1]*jit[j+1][i])]);cc=q.mean(0);ti=[.20,.13,.06][j];w=u*R.gauss(0,ti)+v*R.gauss(0,ti);h=(q-cc)@w;sink=[-.0026,-.0012,-.0004][j]
                bg.add(cc+(q-cc)*.97+n*(h[:,None]+.0008+sink*R.uniform(.5,1.2)),[(3,2,1,0)],1,[1.,.80,.40][j]*R.uniform(.5,1.2))
        def rib(p,q,w0,w1,wh,depth=.0042):
            """render script"""
            d=q-p;l=np.linalg.norm(d)
            if l<1e-5:return
            d/=l;s=np.cross(n,d);t=R.uniform(-.7,.7);z=-n*depth*.6+s*t*depth*.6
            bg.add([p+s*w0+n*.0004,q+s*w1+n*.0004,q-s*w1+n*.0004,p-s*w0+n*.0004],[(0,1,2,3)],0,wh);bg.add([p,q,q+z,p+z],[(0,1,2,3)],0,wh*.25)

        An=[];a=tilt
        for i in range(k):a+=2*pi/k*R.choice((.45,.7,1.,1.25,1.6));An.append(a)
        An=[tilt+(a-tilt)*2*pi/(An[-1]-tilt) for a in An];ends=[]
        for i,a in enumerate(An):
            L=(.018+.075*R.random()**1.7)*(1+pull_*1.6*max(0,math.cos(a-tilt))**2)*(1 if R.random()<.8 else 1.9)
            if i==0:L=(.19,.13,.27)[hi%3]
            ends.append(L);r=rz*R.uniform(.55,.95);p=P(a,r);wn=R.uniform(-.35,.35);gap=R.uniform(.3,.8)*L
            while r<L:
                dr=R.uniform(.006,.017);r2=min(L,r+dr);a+=(R.gauss(0,.05)+wn*.03)*(.03/max(r,.03))**.4;q=P(a,r2);f=1-r/L;g=1-r2/L
                if abs(r-gap)>.006:rib(p,q,.00013*f**.6+.00003,.00013*g**.6+.00003,.05+.30*math.exp(-r/.018))
                p=q;r=r2
                if R.random()<.06 and r>.02 and r<L*.75:
                    b=a+R.choice((-1,1))*R.uniform(.18,.45);pp=p;rr=r;Lb=r+R.uniform(.012,.045)
                    while rr<Lb:r3=rr+.009;b+=R.gauss(0,.05);qq=P(b,r3);rib(pp,qq,.00007*(1-(rr-r)/(Lb-r))+.00003,.00003,.05);pp=qq;rr=r3

        for _ in range(arcs_):
            rr=R.uniform(1.25,3.1)*rz;a=tilt+R.uniform(-1.6,1.6);sp=R.uniform(.25,.75);m=6;Q=[P(a+sp*t/m,rr*(1+.05*math.sin(t*1.7+a)+R.uniform(-.015,.015))) for t in range(m+1)]
            for t in range(m):w=lambda t:.00009*math.sin(pi*t/m)+.00002;rib(Q[t],Q[t+1],w(t),w(t+1),.07)

        m=22;ring=lambda r,h,j:[P(2*pi*i/m,r*(1+j*math.sin(i*2.7+hi)+j*.7*math.sin(i*5.1)),h) for i in range(m)];W=ring(r0*1.02,-.0004,.09)+ring(r0*.88,-.0026,.10)+ring(r0*1.45,-.0062,.16);bg.add(W,[(j*m+i,j*m+(i+1)%m,(j+1)*m+(i+1)%m,(j+1)*m+i) for j in(0,1) for i in range(m)],1,.9)

        for _ in range(520):
            r=r0+abs(R.gauss(0,rz*.55));a=R.uniform(0,2*pi);s=R.uniform(.00012,.0006)*(1.4 if r<rz*.8 else 1);q=P(a,r)-v*max(0,R.gauss(0,.010))*(R.random()<.35);q=Yk.gl(q)[0]+n*s*.3;M=A(Euler((R.uniform(0,6),R.uniform(0,6),R.uniform(0,6))).to_matrix());T=(A([(1,0,0),(-.5,.8,0),(-.6,-.7,.1),(0,.1,.9)])*A([R.uniform(.6,1.4),R.uniform(.6,1.4),R.uniform(.4,1)]))@M.T;ch.add(q+T*s,[(0,1,2),(0,3,1),(1,3,2),(2,3,0)],0,R.uniform(.5,1.))
    o=bg.obj('育空X_弹孔',[crackmat(),facetmat()],Yk.hero,False,'碎');o.visible_shadow=False;q=ch.obj('育空X_玻璃渣',[crackmat()],Yk.hero,False,'碎');Yk.bullet=[o,q]

    b=Bag();hd=Yk.O['yukon_hood']
    for x,y in((-.22,1.95),(.35,1.72)):
        h=Yk.tree.ray_cast(Vector((x,y,2)),Vector((0,0,-1)))
        if not h[0]:continue
        c=A(h[0]);n=A(h[1]);n=n if n[2]>0 else -n;u=np.cross(n,[0,1.,0]);u/=np.linalg.norm(u);v=np.cross(n,u);k=30;pr=((.0,-.012,0,1),(.0048,-.010,0,1),(.0054,-.0015,0,0),(.0066,.0012,.05,0),(.0085,.0009,.10,0),(.0125,.0004,.22,0));L=[]
        for r,hh,j,_ in pr:L.append([c+(u*math.cos(2*pi*i/k)+v*math.sin(2*pi*i/k))*r*(1+j*(math.sin(i*1.9+x*9)+.6*math.sin(i*4.3)))+n*hh for i in range(k)])
        V=np.concatenate(L)
        for j in range(5):b.add(V,[(j*k+i,(j+1)*k+i,(j+1)*k+(i+1)%k,j*k+(i+1)%k) for i in range(k)],0 if j<2 else 1)
    b.obj('育空X_铁皮弹孔',[mat('孔黑',(.002,.002,.002),.9),mat('裸铁',(.42,.41,.40),.34,1.)],Yk.hero,True)

def shell(Yk,b,G,d,T,dt,tree=None,jump=.05):
    """render script"""
    tree=tree or Yk.tree;a_,b_=G.shape[:2];P=np.zeros((a_,b_,3));ok=np.zeros((a_,b_),bool);DD=np.broadcast_to(np.asarray(d,float),G.shape)
    for i in range(a_):
        for j in range(b_):
            if T[i,j]<=-.004:continue
            h=tree.ray_cast(Vector(G[i,j]),Vector(DD[i,j]),2.5)
            if h[0] is None:continue
            n=A(h[1]);n=n if n@DD[i,j]<0 else -n;w=n*.65-DD[i,j]*.35;P[i,j]=A(h[0])+w/np.linalg.norm(w)*(max(T[i,j],-.004)-.0008);ok[i,j]=True
    F=[]
    for i in range(a_-1):
        for j in range(b_-1):
            q=((i,j),(i+1,j),(i+1,j+1),(i,j+1))
            if all(ok[k] for k in q) and max(T[k] for k in q)>.0003:
                z=A([P[k] for k in q])
                if np.ptp(z,axis=0).max()<jump:F.append([k[0]*b_+k[1] for k in q])
    if not F:return
    u=np.unique(A(F));mp=np.full(a_*b_,-1);mp[u]=np.arange(len(u));b.add(P.reshape(-1,3)[u],mp[A(F)],0,np.broadcast_to(dt,(a_,b_)).reshape(-1)[u])
def grid(x,y):X,Y=np.meshgrid(x,y,indexing='ij');return X,Y
def sst(a,b,v):t=np.clip((v-a)/(b-a),0,1);return t*t*(3-2*t)
def fb(X,Y,s,o=0,n=4):return fbm(np.stack([X.ravel(),Y.ravel(),0*X.ravel()+o],-1),s,o,n).reshape(X.shape)
def snowcrust(Yk):
    R=random.Random(Yk.seed+1);b=Bag();up=A([0,0,-1.]);o1=lambda X:np.ones_like(X)
    X,Z=grid(np.arange(-.97,.971,.0075),np.arange(.283,.66,.0075));n=fb(X,Z,5,1.3);m=fb(X,Z,28,4.,3);T=(.55*sst(.42,.30,Z)+.20*sst(.60,.52,Z)*sst(.50,.56,Z)*1.5+.20*sst(.55,.9,abs(X))*sst(.66,.45,Z)+n*.50+m*.26-.30)*.034
    shell(Yk,b,np.stack([X,3.*o1(X),Z],-1),(0,-1,0),np.minimum(T,.019),.40+.45*sst(.55,.32,Z)+.15*m)
    X,Y=grid(np.arange(-.77,.771,.008),np.arange(1.27,1.53,.008));yc=1.418-.20*X*X;n=fb(X,Y,6,9.);m=fb(X,Y,34,2.,3);T=(.75*np.exp(-((Y-yc+.02)/.035)**2)+n*.40+m*.14-.38)*.050
    shell(Yk,b,np.stack([X,Y,2.3*o1(X)],-1),up,np.minimum(T,.026),.10+.1*m)
    X,Y=grid(np.arange(-.80,.801,.011),np.arange(1.45,2.52,.011));n=fb(X,Y,3.2,21.);m=fb(X,Y,24,5.,3);T=(.40*sst(.50,.70,abs(X))+.22*sst(1.75,1.46,Y)+n*.60+m*.15-.52)*.034
    shell(Yk,b,np.stack([X,Y,2.3*o1(X)],-1),up,np.minimum(T,.014),.12+.12*m)
    X,Y=grid(np.arange(-.625,.626,.0145),np.arange(-2.24,.58,.0145));n=fb(X,Y,1.9,31.);m=fb(X,Y,17,8.,3);T=(.30*sst(.35,.60,abs(X))+.16+n*.42+m*.12-.14-.35*sst(.1,.55,Y))*.050
    shell(Yk,b,np.stack([X,Y,2.4*o1(X)],-1),up,np.minimum(T,.028),.08+.08*m)
    X,Y=grid(np.arange(-.93,.931,.009),np.arange(-2.70,-2.50,.008));n=fb(X,Y,5,41.);m=fb(X,Y,30,3.,3);T=(.55+n*.45+m*.16-.40)*.040
    shell(Yk,b,np.stack([X,Y,.80*o1(X)],-1),up,np.minimum(T,.026),.40+.2*m)
    X,Z=grid(np.arange(-.90,.901,.010),np.arange(.31,.60,.009));n=fb(X,Z,6,51.);m=fb(X,Z,30,6.,3);T=(.30*sst(.5,.33,Z)+n*.55+m*.18-.38)*.030
    shell(Yk,b,np.stack([X,-3.*o1(X),Z],-1),(0,1,0),np.minimum(T,.014),.60+.2*m)
    for s in(1,-1):
        X,Y=grid(np.arange(.948,1.028,.008),np.arange(-.80,1.13,.010));n=fb(X*s,Y,7,61.+s);m=fb(X,Y,34,s,3);T=(.42*sst(1.02,.96,X)+n*.55+m*.16-.20)*.036;shell(Yk,b,np.stack([X*s,Y,.47*o1(X)],-1),up,np.minimum(T,.022),.5+.25*m)
        for cy in(1.701,-1.373):
            an,r=grid(np.radians(np.arange(-14,195,1.1)),np.arange(.472,.560,.008));Y=cy+r*np.cos(an);Z=.42+r*np.sin(an)*1.02;n=fb(an*.5+s,r,6,71.+cy);m=fb(an*.5,r,40,s+cy,3);T=(.60*sst(.545,.485,r)+.30*sst(.6,.0,np.abs(an-(pi if cy>0 else pi)))+n*.45+m*.18-.42)*.036
            shell(Yk,b,np.stack([s*1.6*o1(Y),Y,Z],-1),(-s,0,0),np.minimum(T,.020),.65+.25*m,jump=.03)

            for _ in range(26):a=R.uniform(.25,2.9);q=A([s*R.uniform(.62,.93),cy+.50*math.cos(a),.42+.50*math.sin(a)]);V,F=ico(R.uniform(.012,.040),2,R.random()*99,.45,(1.2,1.,.7));b.add(V+q,F,0,R.uniform(.55,1.))

    f=Yk.tree;gx=np.arange(-.640,.641,.0065);gz=np.arange(.672,1.09,.0065);X,Z=grid(gx,gz);H=np.full(X.shape,np.nan);isg=np.zeros(X.shape,bool)
    for i in range(X.shape[0]):
        for j in range(X.shape[1]):
            h=f.ray_cast(Vector((X[i,j],3,Z[i,j])),Vector((0,-1,0)))
            if h[0] and ('darkchrome' in Yk.tmat[h[2]] or ('glossblack' in Yk.tmat[h[2]] and abs(X[i,j])>.20)):H[i,j]=h[0].y;isg[i,j]=True
    near=lambda M,k:np.lib.stride_tricks.sliding_window_view(np.pad(M,k,constant_values=np.nan if M.dtype!=bool else False),(2*k+1,2*k+1))
    import warnings
    with warnings.catch_warnings():warnings.simplefilter('ignore');env=np.nanmax(near(H,4),axis=(2,3))
    dens=near(isg,3).mean((2,3));ok=~np.isnan(env)&(dens>.12)
    fill=np.where(np.isnan(env),np.nanmean(env),env)
    for _ in range(6):q=np.pad(fill,1,mode='edge');fill=(q[1:-1,1:-1]*2+q[:-2,1:-1]+q[2:,1:-1]+q[1:-1,:-2]+q[1:-1,2:])/6
    n0=fb(X,Z*1.6,5.5,81.);n1=fb(X,Z,24,83.,4);n2=fb(X,Z,75,85.,3);T=.62*sst(.875,.700,Z)+.16*sst(.35,.62,abs(X))*sst(.95,.72,Z)+n0*.62+n1*.30+n2*.10-.33
    th=np.clip(T/.22,0,1)**.6;Yq=fill-.0135+.0105*th+n1*.0045+n2*.0028;use=ok&(T>0);gs=Bag();idx=lambda i,j:i*X.shape[1]+j;F=[(idx(i,j),idx(i,j+1),idx(i+1,j+1),idx(i+1,j)) for i in range(X.shape[0]-1) for j in range(X.shape[1]-1) if use[i:i+2,j:j+2].sum()>=3 and ok[i:i+2,j:j+2].all()]
    if F:
        u=np.unique(A(F));mp=np.full(X.size,-1);mp[u]=np.arange(len(u));P=np.stack([X,Yq,Z],-1).reshape(-1,3)[u];gd=np.clip(.62-.55*th+.5*n1,0,1).ravel()[u];FF=[tuple(mp[list(q)]) for q in F];gs.add(P,FF,0,gd);E={}
        for q in FF:
            for i in range(4):e=(q[i],q[(i+1)%4]);E[e]=1
        bd=[e for e in E if (e[1],e[0]) not in E];gs.add(np.concatenate([P,P-A([0,.012,0])]),[(e[1],e[0],e[0]+len(P),e[1]+len(P)) for e in bd],0,np.r_[gd,gd])
    cand=np.argwhere(ok);edge=np.argwhere(ok&(np.abs(T)<.10))
    def crumb(i,j,r):
        V,F_=ico(1.,1,R.random()*99,.9,(R.uniform(.7,1.6),R.uniform(.5,1.),R.uniform(.5,1.1)));gs.add(V*r+[X[i,j]+R.uniform(-.003,.003),fill[i,j]-R.uniform(.002,.012),Z[i,j]+R.uniform(-.003,.003)],F_,R.random()<.25,R.uniform(.1,.7))
    for _ in range(420 if len(edge) else 0):crumb(*edge[R.randrange(len(edge))],R.uniform(.0010,.0036))
    for _ in range(110 if len(cand) else 0):
        i,j=cand[R.randrange(len(cand))]
        if isg[i,j]:crumb(i,j,R.uniform(.0008,.0026))
    ice0=mat('冰碴',(.72,.75,.77),.22,0,Transmission_Weight=.6,IOR=1.31)
    if gs.v:gs.obj('育空X_格栅雪',[snowmat(),ice0],Yk.hero,True)

    for _ in range(34):
        x=R.uniform(-.80,.80);h=f.ray_cast(Vector((x,3,.305)),Vector((0,-1,0)))
        if not h[0]:continue
        L=R.uniform(.012,.06)*(1.4 if R.random()<.2 else 1);r0=R.uniform(.003,.007);y=h[0].y-R.uniform(.0,.03);k=8;W=[]
        for j in range(5):u=j/4;W+=[(x+math.cos(2*pi*i/k)*r0*(1-u)**.7+.004*u*math.sin(x*50),y+math.sin(2*pi*i/k)*r0*(1-u)**.7,.300-L*u) for i in range(k)]
        b.add(W,[(j*k+i,j*k+(i+1)%k,(j+1)*k+(i+1)%k,(j+1)*k+i) for j in range(4) for i in range(k)],1,.4)
    ice=mat('冰',(.80,.84,.86),.08,0,Transmission_Weight=.85,IOR=1.31);Yk.crust=b.obj('育空X_雪壳',[snowmat(),ice],Yk.hero,True)

    w=Yk.O['yukon_wheel_FR'].data;t=BVHTree.FromPolygons([tuple(v.co) for v in w.vertices],[tuple(p.vertices) for p in w.polygons]);bw=Bag();an,xs=grid(np.linspace(0,2*pi,150),np.arange(-.075,.062,.010));n=fb(np.cos(an)*.25,np.sin(an)*.25,9,3.);m=fbm(np.stack([np.cos(an).ravel()*.25,np.sin(an).ravel()*.25,xs.ravel()],-1),45,2,3).reshape(an.shape);T=(n*.7+m*.18-.02)*.050;dr=np.stack([0*an,np.cos(an),np.sin(an)],-1);G=dr*.205;G[...,0]=xs
    shell(Yk,bw,G,dr,np.minimum(T,.030),.55+.3*m,t,.04);me=None
    for q in('FL','FR','RL','RR'):
        if not bw.v:break
        if me is None:o=bw.obj('育空X_轮雪_'+q,[snowmat()],Yk.O['yukon_wheel_'+q],True);me=o.data
        else:o=D.objects.new('育空X_轮雪_'+q,me);_col().objects.link(o);o.parent=Yk.O['yukon_wheel_'+q]

def meshtree(o):me=o.data;return BVHTree.FromPolygons([tuple(v.co) for v in me.vertices],[tuple(p.vertices) for p in me.polygons])
def lampwet(Yk,crack):
    R=random.Random(Yk.seed+2);b=Bag();fg=Bag();cr=Bag()
    for sd,s in(('R',1),('L',-1)):
        o=Yk.O.get('yukon_lamp_lens_'+sd)
        if not o:continue
        t=meshtree(o)
        def hit(x,z):
            h=t.ray_cast(Vector((s*x,3.,z)),Vector((0,-1,0)))
            if h[0] is None:return None,None
            n=A(h[1]);return A(h[0]),n if n[1]>0 else -n
        for _ in range(900):
            z=.812+abs(R.gauss(0,.075));x=R.uniform(.675,.945) if R.random()<.55 else .945-abs(R.gauss(0,.06))
            if z>1.115:continue
            p,n=hit(x,z)
            if p is None:continue
            r=R.uniform(.0004,.0011)*(1.9 if R.random()<.12 else 1);u=np.cross(n,[0,0,1.]);u/=np.linalg.norm(u);v=np.cross(n,u);V,F=ico(1.,1,R.random()*50,.12);k=R.uniform(.9,1.7);b.add(p-n*.0036+(V[:,:1]*u+V[:,1:2]*v*k+V[:,2:]*n*.45)*r,F,0)
        X,Z=grid(np.linspace(.672,.952,46),np.linspace(.806,1.12,46));n_=fb(X*s,Z,11,3.+s);al=np.clip(.75*sst(.98,.80,Z)+.55*sst(.86,.95,X)+n_*.55-.12,0,1);P=np.zeros(X.shape+(3,));ok=np.zeros(X.shape,bool)
        for i in range(46):
            for j in range(46):
                p,n=hit(X[i,j],Z[i,j])
                if p is not None:P[i,j]=p-n*.0034;ok[i,j]=True
        F=[(i*46+j,(i+1)*46+j,(i+1)*46+j+1,i*46+j+1) for i in range(45) for j in range(45) if ok[i:i+2,j:j+2].all() and np.ptp(P[i:i+2,j:j+2,1])<.08];fg.add(P.reshape(-1,3),F,0,al.ravel())
        if crack==sd:
            c,n=hit(.885,.880)
            if c is None:continue
            u=np.cross([0,0,1.],n);u/=np.linalg.norm(u);v=np.cross(n,u)
            def P_(a,r):
                q=c+u*math.cos(a)*r+v*math.sin(a)*r;h=t.ray_cast(Vector(q+n*.05),Vector(-n));return (A(h[0]) if h[0] and (A(h[0])-q)@(A(h[0])-q)<.003 else q)
            k=9;An=[2*pi*i/k+R.uniform(-.25,.25) for i in range(k)];hr_=[R.uniform(.014,.034) for _ in range(k)];poly=[(math.cos(a)*r,math.sin(a)*r) for a,r in zip(An,hr_)]
            def rib(p,q,w0,w1,wh):
                d=q-p;l=np.linalg.norm(d)
                if l<1e-5:return
                sd_=np.cross(n,d/l);z=-n*.0032+sd_*R.uniform(-.0016,.0016);cr.add([p+sd_*w0+n*.0004,q+sd_*w1+n*.0004,q-sd_*w1+n*.0004,p-sd_*w0+n*.0004],[(0,1,2,3)],0,wh);cr.add([p,q,q+z,p+z],[(0,1,2,3)],0,wh*.6)
            for i in range(k):
                rib(P_(An[i],hr_[i]),P_(An[(i+1)%k],hr_[(i+1)%k]),.0004,.0004,.55);a=An[i];r=hr_[i];p=P_(a,r);L=r+R.uniform(.04,.20)
                while r<L:r2=r+R.uniform(.012,.03);a+=R.gauss(0,.05);q=P_(a,r2);rib(p,q,.00045*(1-(r-hr_[i])/(L-hr_[i]+.03))+.0001,.0002,.38);p=q;r=r2
                if R.random()<.7:rib(P_(An[i],hr_[i]*2.1),P_(An[(i+1)%k],hr_[(i+1)%k]*2.0),.0003,.0003,.3)

            o.data=o.data.copy();bm=bmesh.new();bm.from_mesh(o.data)
            def inp(x,y):
                r=False;j=k-1
                for i in range(k):
                    if (poly[i][1]>y)!=(poly[j][1]>y) and x<(poly[j][0]-poly[i][0])*(y-poly[i][1])/(poly[j][1]-poly[i][1])+poly[i][0]:r=not r
                    j=i
                return r
            es=[e for e in bm.edges if any(np.linalg.norm(A(w.co)-c)<.06 for w in e.verts)]
            fs=list({f_ for e in es for f_ in e.link_faces});r_=bmesh.ops.subdivide_edges(bm,edges=es,cuts=5,use_grid_fill=True);bm.faces.ensure_lookup_table()
            kill=[f_ for f_ in bm.faces if (lambda q:np.linalg.norm(q)<.06 and inp(q@u,q@v))(A(f_.calc_center_median())-c)];bmesh.ops.delete(bm,geom=kill,context='FACES');bm.to_mesh(o.data);bm.free();o.data.shade_smooth();o.data.set_sharp_from_angle(angle=rad(35))
    water=mat('水珠',(1,1,1),.02,0,Transmission_Weight=1.,IOR=1.33);x=b.obj('育空X_灯内水珠',[water],Yk.hero,True);x.visible_shadow=False
    m=D.materials.new('育空X_灯内水汽');m.use_nodes=True;t=m.node_tree;t.nodes.clear();v=nd(t,'ShaderNodeTexCoord').outputs['Object'];al=S(t,nd(t,'ShaderNodeAttribute',attribute_name='脏').outputs['Fac'])*(tn(t,v,420,3)*.7+.35)*.42;df=nd(t,'ShaderNodeBsdfDiffuse',{0:(.75,.78,.8,1)});tl=nd(t,'ShaderNodeBsdfTranslucent',{0:(.75,.78,.8,1)});w=nd(t,'ShaderNodeMixShader',{0:.6,1:df.outputs[0],2:tl.outputs[0]});t.links.new(nd(t,'ShaderNodeMixShader',{0:al.o,1:nd(t,'ShaderNodeBsdfTransparent').outputs[0],2:w.outputs[0]}).outputs[0],nd(t,'ShaderNodeOutputMaterial').inputs[0])
    x=fg.obj('育空X_灯内水汽',[m],Yk.hero,True);x.visible_shadow=False;Yk.lampx=[]
    if cr.v:x=cr.obj('育空X_灯壳裂纹',[crackmat()],Yk.hero,False,'碎');x.visible_shadow=False

def splitmesh(o,ch):
    """render script"""
    me=o.data;nl=len(me.loops);cn=np.empty(nl*3,'f');me.corner_normals.foreach_get('vector',cn);vi=np.empty(nl,'i');me.loops.foreach_get('vertex_index',vi);tot=np.empty(len(me.polygons),'i');me.polygons.foreach_get('loop_total',tot);lc=np.repeat(ch,tot);co=np.empty(len(me.vertices)*3,'f');me.vertices.foreach_get('co',co);co=co.reshape(-1,3)
    k=vi.astype('i8')*4096+(lc+1);u,inv=np.unique(k,return_inverse=True);V=co[u//4096];st=np.concatenate([[0],np.cumsum(tot)]);F=[inv[a:b].tolist() for a,b in zip(st[:-1],st[1:])];mi=np.empty(len(tot),'i');me.polygons.foreach_get('material_index',mi)
    q=D.meshes.new(me.name+'_碎');q.from_pydata(V.tolist(),[],F);[q.materials.append(m) for m in me.materials];q.polygons.foreach_set('material_index',mi);q.polygons.foreach_set('use_smooth',[True]*len(F));q.update();q.normals_split_custom_set(cn.reshape(-1,3).tolist());q.update();o.data=q;return (u%4096).astype(int)-1
def folds(x,y):
    """render script"""
    return y-(1.925+.10*x),y-(2.215-.07*x)
def gridpieces(P,ch):
    """render script"""
    for k,(gone,rx,ry,rz,back,hinge) in enumerate(((0,-9,5,0,.030,(-1,1)),(0,4,-16,3,.055,(-1,0)),(0,-20,2,-3,.060,(0,1)),(1,0,0,0,0,(0,0)),(0,15,3,4,.045,(0,-1)),(1,0,0,0,0,(0,0)),(0,6,14,-3,.050,(1,-1)))):
        i=np.where(ch==k)[0]
        if not len(i):continue
        lo,hi=P[i].min(0),P[i].max(0);c=(lo+hi)/2
        if gone:P[i]=c+A([0,-.20,-.05]);continue
        pv=c+A([hinge[0]*(hi-lo)[0]/2,0,hinge[1]*(hi-lo)[2]/2]);M=A(Euler((rad(rx),rad(rz),rad(ry))).to_matrix());P[i]=(P[i]-pv)@M.T+pv+A([0,-back*.35,0])
    return P
def crush(c,kind=''):
    x,y,z=c.T.copy();t=np.clip((y-1.47)/1.12,0,1);n1=np.zeros(len(c));n2=n1.copy();n3=n1.copy();i=np.where(y>1.40)[0]
    if len(i):n1[i]=nz3(c[i],2.6);n2[i]=nz3(c[i],7.,9);n3[i]=nz3(c[i],17.,4)
    n2=np.abs(n2)*1.5-.35;y2=y-t**1.3*.42+t*n1*.11+t*n2*.030;x2=x*(1-.055*np.clip(3*t,0,1))+t*n2*.020;z2=z+t*n1*.035-t*(z<.9)*.03
    if kind=='hood':
        a,b=folds(x,y);yr=1.925+.10*x;yv=2.215-.07*x;y0=1.45;ye=2.56;hp,hv,he=.245-.06*x*x,.105,.060
        rd=lambda d,w=.007:.5*(d+np.sqrt(d*d+w*w));k0=hp/(yr-y0);k1=(hv-hp)/(yv-yr);k2=(he-hv)/(ye-yv);z2=z+k0*rd(y-y0,.02)+(k1-k0)*rd(a)+(k2-k1)*rd(b)
        m0=.67;y2=y0+np.where(y<y0,y-y0,0)+np.clip(y-y0,0,None)*m0;y2=np.where(y<y0,y,y2);x2=x*(1-.02*np.clip((y-y0)/1.08,0,1))
    elif kind!='low':
        g=np.clip((z-1.12)/.12,0,1)*np.sin(pi*np.clip((y-1.5)/.95,0,1));z2=z2+g*(.075+.05*n2);x2=x2-np.sign(x)*g*.03
    return np.stack([x2,y2,z2],-1)
def chunkmove(P,ch,R,back,rot,drop,gone,shrink=None):
    for k in np.unique(ch[ch>=0]):
        i=np.where(ch==k)[0];c=P[i].mean(0)
        if R.random()<gone:P[i]=c+(P[i]-c)*.0+A([0,-.16,-.05]);continue
        M=A(Euler([rad(R.gauss(0,rot)) for _ in range(3)]).to_matrix());P[i]=(P[i]-c)@M.T+c+A([R.gauss(0,.010),-abs(R.gauss(0,back)),-(R.random()<.3)*R.uniform(0,drop)])
    return P
def cutfolds(o,world):
    """render script"""
    me=o.data.copy();W=world(o);old=o.data;tr=BVHTree.FromPolygons([tuple(v.co) for v in old.vertices],[tuple(p.vertices) for p in old.polygons]);cn=np.empty(len(old.loops)*3,'f');old.corner_normals.foreach_get('vector',cn);cn=cn.reshape(-1,3);bm=bmesh.new();bm.from_mesh(me);Wi=Matrix(W).inverted()
    for y0,k in((1.925,.10),(2.215,-.07)):
        for d in(-.030,-.010,0,.010,.030):
            n=(Wi.to_3x3()@Vector((-k,1,0))).normalized();bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],dist=1e-5,plane_co=Wi@Vector((0,y0+d,1.3)),plane_no=n)
    bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>4]);bm.to_mesh(me);bm.free();me.update();N=[]
    for p in me.polygons:
        i=tr.find_nearest(p.center)[2];q=old.polygons[i];L=list(q.loop_indices);C=[old.vertices[v].co for v in q.vertices]
        for v in p.vertices:
            c=me.vertices[v].co;w=A([1/((c-u).length+1e-5)**2 for u in C]);u=(cn[L]*w[:,None]).sum(0);N.append(u/max(np.linalg.norm(u),1e-9))
    me.normals_split_custom_set([tuple(x) for x in N]);o.data=me;c=np.empty(len(me.vertices)*3,'f');me.vertices.foreach_get('co',c);c=c.reshape(-1,3)@W[:3,:3].T+W[:3,3];a,b=folds(c[:,0],c[:,1])
    for nm,v in(('折1',a),('折2',b)):me.attributes.new(nm,'FLOAT','POINT').data.foreach_set('value',v.astype('f'))
def foldpaint(Yk):
    """render script"""
    o=Yk.O['yukon_hood'];Yk.hero['wrecked']=0.
    for i,m in enumerate(o.data.materials):
        if 'paint' not in m.name:continue
        m=m.copy();m.name='育空X_引擎盖漆';o.data.materials[i]=m;b=pbsdf(m);t=m.node_tree;v=rootco(t,Yk.hero);at=lambda n:S(t,nd(t,'ShaderNodeAttribute',attribute_name=n).outputs['Fac']).abs();d=at('折1').m('MINIMUM',at('折2')*1.35);n1=tn(t,v,34,6,.7);n2=tn(t,v,160,4)
        w=nd(t,'ShaderNodeValue');w.name='wrecked';fc=w.outputs[0].driver_add('default_value').driver;fc.type='SCRIPTED';q=fc.variables.new();q.name='v';q.targets[0].id=Yk.hero;q.targets[0].data_path='["wrecked"]';fc.expression='v';on=S(t,w.outputs[0])
        e=d-(n1-.40)*.060-(n2-.5)*.012;bare=e.st(.0045,.0025)*on;prim=e.st(.0090,.0070)*on;c=b.inputs['Base Color'];src=c.links[0].from_socket if c.is_linked else tuple(c.default_value)
        a=nd(t,'ShaderNodeMix',{0:prim.o,6:src,7:(.21,.215,.22,1)},data_type='RGBA').outputs[2];t.links.new(nd(t,'ShaderNodeMix',{0:bare.o,6:a,7:(.52,.52,.51,1)},data_type='RGBA').outputs[2],c)
        for nm,p_,m_ in(('Metallic',0.,1.),('Roughness',.7,.36),('Coat Weight',0.,0.)):
            i_=b.inputs[nm];s_=S(t,i_.links[0].from_socket) if i_.is_linked else None;s0=s_*(1.-prim) if s_ else (1.-prim)*i_.default_value;t.links.new((s0+(prim-bare)*p_+bare*m_).o,i_)
        old=b.inputs['Normal'].links[0].from_socket if b.inputs['Normal'].is_linked else None;q=nd(t,'ShaderNodeBump',{'Strength':.6,'Distance':.0009,'Height':(1.-prim).o})
        if old:t.links.new(old,q.inputs['Normal'])
        t.links.new(q.outputs[0],b.inputs['Normal'])
def wreckkeys(Yk,grab,world):
    R=random.Random(Yk.seed+3);rs=np.random.RandomState(Yk.seed);O=Yk.O;Yk.wk=[];cutfolds(O['yukon_hood'],world);foldpaint(Yk)
    def addkey(o,fn):
        me=o.data;n=len(me.vertices);c=np.empty(n*3,'f');me.vertices.foreach_get('co',c);M=world(o) if o.name.startswith('yukon') else np.eye(4);W=c.reshape(-1,3)@M[:3,:3].T+M[:3,3];Q=fn(W.astype(float));L=(Q-M[:3,3])@np.linalg.inv(M[:3,:3]).T
        if np.abs(L-c.reshape(-1,3)).max()<1e-4:return
        if not me.shape_keys:o.shape_key_add(name='基础',from_mix=False)
        k=o.shape_key_add(name='撞毁',from_mix=False);k.data.foreach_set('co',L.astype('f').ravel());k.value=0;Yk.wk.append(k)
    def centers(o):me=o.data;c=np.empty(len(me.polygons)*3,'f');me.polygons.foreach_get('center',c);M=world(o);mi=np.empty(len(me.polygons),'i');me.polygons.foreach_get('material_index',mi);return c.reshape(-1,3)@M[:3,:3].T+M[:3,3],A([m.name.split('.')[0] for m in me.materials])[mi]

    o=O['yukon_body'];C,mn=centers(o);g=(np.abs(C[:,0])<.70)&(C[:,2]>.64)&(C[:,2]<1.14)&(C[:,1]>2.40);mesh=g&np.isin(mn,['yukon_M_darkchrome','yukon_M_glossblack']);fr=g&(mn=='yukon_M_chrome');sd=A([(-.52,1.00),(-.50,.78),(-.17,.98),(-.12,.74),(.20,.90),(.50,1.02),(.47,.76)]);ch=np.full(len(C),-1)
    if mesh.any():
        c2=C[mesh][:,[0,2]];r=np.round((c2[:,1]-.660)/.0285);x_=c2[:,0]/.066;ce=[]
        for dr in(-1,0,1):
            rr=r+dr;of=.5*(rr%2);cc=np.round(x_-of)+of;ce.append(np.stack([cc*.066,.660+rr*.0285],-1))
        ce=np.stack(ce,1);i=((ce-c2[:,None])**2*[1,2.2]).sum(-1).argmin(1);ce=ce[np.arange(len(i)),i];w=ce+.030*np.stack([np.sin(ce[:,1]*31),np.sin(ce[:,0]*27)],-1);ch[mesh]=np.linalg.norm((w[:,None]-sd[None])*[1,1.2],axis=-1).argmin(1)
    s2=A([(-.62,1.05),(-.25,1.1),(.22,1.12),(.63,1.0),(.60,.72),(-.55,.70),(0,.67)])
    if fr.any():ch[fr]=40+np.linalg.norm(C[fr][:,None,[0,2]]-s2[None],axis=-1).argmin(1)
    vc=splitmesh(o,ch);Yk.gridseed=sd
    def body(P):
        Q=crush(P);a=np.where(vc<40,vc,-1);Q=gridpieces(Q,a);b=np.where(vc>=40,vc,-1);return chunkmove(Q,b,R,.02,5,.03,0)
    addkey(o,body);addkey(O['yukon_hood'],lambda P:crush(P,'hood'))
    for n in list(O):
        o=O[n]
        if o.type!='MESH' or n in('yukon_body','yukon_hood','yukon_interior','yukon_steeringwheel') or 'wheel' in n or 'caliper' in n or 'wind' in n or 'wiper' in n or 'door' in n or 'mirror' in n or 'glass' in n:continue
        W=world(o);bb=A([W[:3,:3]@A(q)+W[:3,3] for q in o.bound_box])
        if bb[:,1].max()<1.5:continue
        s=1 if n.endswith('_R') else -1
        if n.startswith('yukon_lamp_'):
            broken=1. if s>0 else .55;rt=A(Euler((rad(-9*broken),rad(7*s*broken),rad(-6*s))).to_matrix());pv=A([s*.82,2.32,.96])
            def tilt(P,rt=rt,pv=pv):p=pv[None];return (P-pv)@rt.T+crush(p)[0]
            if '_lens_' in n:
                C,_=centers(o);k=26 if s>0 else 13;j=C[rs.randint(0,len(C),k)];ch=np.linalg.norm(C[:,None]-j[None],axis=-1).argmin(1) if len(C)*k<4e6 else np.zeros(len(C),int);vc2=splitmesh(o,ch);addkey(o,lambda P,vc2=vc2,g=.62 if s>0 else .25:chunkmove(tilt(P),vc2,R,.02,9,.03,g))
            else:addkey(o,tilt)
        elif 'plate' in n:addkey(o,lambda P:(lambda q,p:(P-p)@q.T+crush(p[None])[0])(A(Euler((rad(-16),rad(13),rad(5))).to_matrix()),A([.09,2.69,.62])))
        else:addkey(o,lambda P:crush(P,'low'))
    for o in _col().objects:
        if '格栅雪' in o.name:addkey(o,lambda P:P*[.8,1,.3]+A([0,-.75,.35]))
        elif o.type=='MESH' and o.parent==Yk.hero:addkey(o,(lambda P:(lambda q,k:np.where(k[:,None],crush(P,'hood'),q))(crush(P),(P[:,2]>1.17)&(np.abs(P[:,0])<.79)&(P[:,1]>1.45))) if '灯' not in o.name else (lambda P:crush(P)*[1,1,1]+A([0,-.03,0])))
    bo=D.objects['育空_弹孔件']

    hr=Yk.hero
    for s in('L','R'):
        hr['dead_'+s]=0.
        for n,o in O.items():
            if n.startswith('yukon_lamp_') and n.endswith('_'+s) and o.animation_data and not any(k in n for k in('tail','brake','reverse','turn_R')):
                for d in o.animation_data.drivers:v=d.driver.variables.new();v.name='d';v.targets[0].id=hr;v.targets[0].data_path=f'["dead_{s}"]';d.driver.expression='('+d.driver.expression+')*(1-d)'
def wreck(Yk,amount,frame,debris=True,t=2.0,ground=0.):
    """render script"""
    for k in Yk.wk:k.value=amount;k.keyframe_insert('value',frame=frame)
    key(Yk.hero,'["wrecked"]',frame,1. if amount>=.3 else 0.,interp='CONSTANT')
    if amount>=.3 and Yk.first is None:
        Yk.first=frame;hr=Yk.hero
        for f,v in((frame-1,0.),(frame,1.),(frame+3,.55),(frame+5,1.)):key(hr,'["dead_R"]',f,v,interp='CONSTANT')
        for f,v in((frame-1,0.),(frame,.7),(frame+2,.15),(frame+4,.6),(frame+7,.25)):key(hr,'["dead_L"]',f,v,interp='CONSTANT')
        if debris:shatter(Yk,frame,t=t,ground=ground,settled=frame<=scn().frame_start)
def shatter(Yk,frame,n=110,vel=None,t=2.0,seed=5,ground=0.,settled=False):
    """render script"""
    life=max(20,int(t*30));R=random.Random(seed);Sc=scn();f0=Sc.frame_current;Sc.frame_set(frame-3);a=Yk.root.matrix_world.translation.copy();Sc.frame_set(frame-1);b=Yk.root.matrix_world.translation.copy();M=Yk.root.matrix_world.copy();Sc.frame_set(f0);v0=Vector(vel) if vel else (b-a)*15*.42
    clear=mat('灯壳片',(.80,.86,.88),.06,0,Transmission_Weight=.75,IOR=1.5);blk=Yk.O['yukon_body'].data.materials;gm=lambda k:next((m for m in blk if m.name.startswith('yukon_M_'+k)),None);bp,dc,ch=gm('blackplastic'),gm('darkchrome'),gm('chrome');pn=gm('paint');sn=snowmat();out=[]
    def shard(s,th,m):
        k=R.randint(4,7);an=sorted(R.uniform(0,2*pi) for _ in range(k));p=[(math.cos(q)*s*R.uniform(.45,1.),math.sin(q)*s*R.uniform(.45,1.)*.8) for q in an];cv=R.uniform(-3,3);V=[(x,y,cv*(x*x)+h) for h in(-th/2,th/2) for x,y in p];g=Bag();g.add(V,[tuple(range(k))[::-1],tuple(range(k,2*k))]+[(i,(i+1)%k,k+(i+1)%k,k+i) for i in range(k)]);return g,m
    def hexes(big=False):
        g=Bag();w_,h_=(R.randint(6,8),R.randint(8,12)) if big else (R.randint(2,4),R.randint(3,6));cells=[(i,j) for i in range(w_) for j in range(h_) if ((i-(w_-1)/2)/(w_/2))**2+((j-(h_-1)/2)/(h_/2))**2<R.uniform(.75,1.35)] or [(0,0)]
        for i,j in cells:
            cx,cz=(i+.5*(j%2))*.066,j*.0285;h=[(-.031,0),(-.0155,.0132),(.0155,.0132),(.031,0),(.0155,-.0132),(-.0155,-.0132)];V=[]
            for k,y in((1.06,-.009),(1.06,.009),(.86,.009),(.86,-.009)):V+=[(cx+x*k,y,cz+z*k) for x,z in h]
            g.add(V,[(a_*6+e,a_*6+(e+1)%6,((a_+1)%4)*6+(e+1)%6,((a_+1)%4)*6+e) for a_ in range(4) for e in range(6)])
        V=np.concatenate(g.v);c=V.mean(0);g.v=[v-c for v in g.v];return g,dc
    for i in range(n):
        u=R.random()
        if i in(60,61):g,m=hexes(True)
        elif u<.36:g,m=shard(R.uniform(.004,.016) if R.random()<.7 else R.uniform(.018,.045),.0028,clear)
        elif u<.42:g,m=hexes()
        elif u<.72:g,m=shard(R.uniform(.008,.05),.003,bp)
        elif u<.78:
            g=Bag();L=R.uniform(.05,.16);t=[(x,.4*x*x*R.uniform(-3,3)) for x in np.linspace(-L/2,L/2,7)];V=[(x,z+dz,dy) for x,z in t for dz,dy in((-.010,0),(0,.004),(.010,0),(0,-.001))];g.add(V,[(j*4+e,j*4+(e+1)%4,j*4+4+(e+1)%4,j*4+4+e) for j in range(6) for e in range(4)]+[(3,2,1,0),(24,25,26,27)]);m=ch
        else:
            g=Bag();V,F=ico(R.uniform(.006,.035),2,R.random()*99,.5,(1.2,1.,.7));g.add(V,F,0,R.uniform(.3,.9));m=sn
        o=g.obj('育空X_碎件',[m],None,m is sn)
        lamp=m is clear;x=(R.choice((1,-1,-1))*R.uniform(.70,.95)) if lamp else R.uniform(-.9,.9);p=M@Vector((x,-2.40-R.uniform(0,.12),R.uniform(.82,1.10) if lamp else R.uniform(.30,1.10)))
        v=v0*R.uniform(.35,1.5)+M.to_3x3()@Vector((R.gauss(0,1.3)+x*.8,-abs(R.gauss(1.4,1.2)),R.uniform(.2,2.9)));w=Vector([R.gauss(0,14) for _ in range(3)]);q=Euler([R.uniform(0,6) for _ in range(3)]).to_quaternion();o.rotation_mode='QUATERNION';rest=0;hit=False;thin=Vector((0,1,0)) if m is dc else Vector((0,0,1));path=[]
        for f in range(frame,frame+life):
            path.append((f,p.copy(),q.copy()))
            if rest>2 and hit>8:break
            late=f>frame+life-14
            if late:v.x*=.7;v.y*=.7;v.z=min(v.z,-1.)
            for _ in range(2):
                v.z-=9.81/60;p=p+v/60
                if p.z<ground+.006 and v.z<0:
                    hit+=1
                    p.z=ground+.006;v.z*=-R.uniform(.12,.38);v.x*=.62;v.y*=.62;w*=.55
                    if abs(v.z)<.25:v.z=0;v*=.6;w*=.4;rest+=v.length<.25
            if hit and m is not sn:
                u_=q@thin;tgt=Vector((0,0,1 if u_.z>=0 else -1));q=Quaternion().slerp(u_.rotation_difference(tgt),.35)@q;w*=.5
            if w.length>.05:q=Quaternion(w.normalized(),w.length/30)@q
        f_,p_,q_=path[-1];p_.z=ground+.006
        if m is not sn:u_=q_@thin;q_=u_.rotation_difference(Vector((0,0,1 if u_.z>=0 else -1)))@q_;path.append((f_+2,p_,q_))
        if settled:path=[(frame,p_,q_)]
        for f,p1,q1 in path:o.location=p1;o.rotation_quaternion=q1;o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_quaternion',frame=f)
        for c in curves(o):
            for k in c.keyframe_points:k.interpolation='LINEAR'
        for h in('hide_render','hide_viewport'):
            setattr(o,h,True);o.keyframe_insert(h,frame=0);setattr(o,h,False);o.keyframe_insert(h,frame=frame)
        out.append(o)
    Yk.debris=out;return out

def wipe(Yk,frames,period=36,resist=0.,stuck=(),phase=0.,seed=7,full=1.655):
    """render script"""
    R=random.Random(seed);f0,f1=frames;th=0.;ph=phase;pv=[0.,0.];thr=.004+.11*resist;os=[Yk.O['yukon_wiper_L'],Yk.O['yukon_wiper_R']]
    for o in os:o.rotation_euler=(0,0,0);key(o,'rotation_euler',f0-1)
    for f in range(f0,f1+1):
        blk=next((s for s in stuck if s[0]<=f<=s[1]),None)
        slow=1-.35*resist*(.5+.5*noise.noise(Vector((f*.13,seed,0))));ph+=(1/period)*slow*(0 if blk and ph%1>.0 and abs(full*(.5-.5*math.cos(2*pi*ph))-blk[2]*full)<.05 else 1)
        tg=full*(.5-.5*math.cos(2*pi*ph))*(1-.12*resist)
        if blk:tg=min(tg,blk[2]*full)
        for i,o in enumerate(os):
            e=tg-pv[i];h=thr*(1+.35*i)
            if abs(e)>h:pv[i]+=e*(.80 if resist<.05 else .62)
            elif resist<.05:pv[i]=tg
            t=pv[i]+(R.gauss(0,.0032)*resist*3 if resist>.05 else 0)
            if blk and abs(pv[i]-blk[2]*full)<.12:t+=.016*math.sin(f*2.7+i)*(1 if f%2 else -.7)+R.gauss(0,.006)
            o.rotation_euler=(0,0,-max(0,min(full+.02,t)));o.keyframe_insert('rotation_euler',index=2,frame=f)
    for o in os:
        o.rotation_euler=(0,0,o.rotation_euler.z)
        for c in curves(o):
            for k in c.keyframe_points:k.interpolation='LINEAR'
def window(Yk,frame,open_,which='FR'):key(Yk.hero,f'["window_{which}"]',frame,float(open_),interp='BEZIER')
