"""render script"""
import os,sys,math,random
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.join(HERE,'..','..','lib'))
import numpy as np
import bpy,bmesh,s14 as Z,st139 as S,text3d as T,look
try:import real14 as RE
except ImportError:RE=None
from mathutils import Vector,Matrix,Euler,noise
N=450;T0=107;
O=bpy.data.objects;SC=bpy.context.scene;LINK=SC.collection.objects.link
cam=S.begin(N,.85,50)
S.state(place=14,hearse=False,yukon=True,toyota='碎窗',foil='torn',empty_room=True)
for c in('HEARSE','灵车_附'):
    if c in bpy.data.collections:S.hide(c)
sm=lambda a,b,x:(lambda u:u*u*(3-2*u))(min(1,max(0,(x-a)/(b-a))))
def upd():bpy.context.view_layer.update()
def node(m,k):return m.node_tree.nodes.new(k)
def box(n,lo,hi,m,parent=None):
    a,b=lo,hi;v=[(x,y,z) for x in(a[0],b[0]) for y in(a[1],b[1]) for z in(a[2],b[2])]
    return S.mesh(n,v,[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)],m,parent=parent)
def kf(o,p,pairs,mode='BEZIER'):S.key(o,p,pairs,mode)

RE.real_ground(detail=(1.0,.4,2.2,2.7),wet=.55)
from mathutils.bvhtree import BVHTree
upd()
def _bvh(ns):
    V=[];F=[]
    for n in ns:
        o=O[n];b0=len(V);V+=[o.matrix_world@v.co for v in o.data.vertices];F+=[tuple(b0+i for i in p.vertices) for p in o.data.polygons]
    return BVHTree.FromPolygons(V,F)
GBV=_bvh([n for n in('真地面','街面_近','街面_南','街面_路口') if n in O]);STB=None
def gz(x,y,z0=2.3):
    h=GBV.ray_cast(Vector((x,y,z0)),Vector((0,0,-1)));g=h[0].z if h[0] else .1
    if STB:
        h=STB.ray_cast(Vector((x,y,z0)),Vector((0,0,-1)));g=max(g,h[0].z) if h[0] else g
    return g

for w in bpy.data.worlds:
    for n in (w.node_tree.nodes if w.node_tree else ()):
        if n.type=='BACKGROUND':n.inputs['Strength'].default_value=.03

YR=O['育空_ROOT'];Y0=YR.location.copy();TL,TR=Vector(Z.TORCH_REST[0]),Z.TORCH_REST[1];DX=TL.x-(Y0.x+.866);D1,D2,F_GO=11,21,25;ACC=4.7
ss=lambda u:(lambda t:t*t*(3-2*t))(max(0,min(1,u)))
def ydist(f):t=max(0,(f-F_GO)/30);return .5*ACC*t*t
F_HIT=next(f for f in range(F_GO,N) if ydist(f)>=9.54-TL.y);F_HIT2=next(f for f in range(F_GO,N) if ydist(f)>=12.61-TL.y)
def bump(f,c,a,d=5.):return a*math.exp(-max(0,f-c)/d)*math.cos((f-c)*1.25) if f>=c else 0
def ydx(q):return DX*ss(q/7.2)-.62*ss((q-12.2)/8)+.10*math.sin(q*.23)*ss((q-18)/8)
for f in range(0,152):
    q=ydist(f);yaw=math.atan((ydx(q+.3)-ydx(q-.3))/.6);lean=-.013*sm(D1-7,D1-2,f)+.024*sm(D2-8,D2-3,f)+bump(f,D1,.006)-bump(f,D2,.007)
    z=-.012*sm(D1-7,D1-2,f)-.02*sm(D2-8,D2-3,f)+bump(f,D1-6,.007)+bump(f,D2-7,.011)+.0016*math.sin(f*2.4)*(f<F_GO+3)+sum(a*math.exp(-((f-c)/1.5)**2) for c,a in((F_HIT,.045),(F_HIT2,.028)))
    YR.location=(Y0.x+ydx(q),Y0.y-q,Y0.z+z);YR.rotation_euler=(-.012*sm(F_GO,F_GO+5,f),lean,yaw);YR.keyframe_insert('location',frame=f);YR.keyframe_insert('rotation_euler',frame=f)
    for k in('FL','FR','RL','RR'):
        w=O['育空_轮_'+k];w.rotation_euler.x=q/.41+(5.5*sm(F_GO-4,F_GO+20,f) if k[0]=='R' else 0);w.keyframe_insert('rotation_euler',index=0,frame=f)
S.linear(YR)
for k in('FL','FR','RL','RR'):S.linear(O['育空_轮_'+k])
YR.location=(0,0,-60);YR.keyframe_insert('location',frame=153)
for o in SC.objects:
    if o.type=='LIGHT' and o.name.startswith('灯_育空'):e=o.data.energy*(.05 if '近光' in o.name else .8);kf(o.data,'energy',[(1,e),(F_GO,e),(F_HIT-8,e*2.2),(150,e*2.2),(151,0)])
TROOT,TSPOT,TLENS=Z.torch(TL,TR,7);E0,LE0=TSPOT.data.energy,TLENS.default_value*(.30 if os.path.exists(os.path.join(HERE,'..','..','props','flashlight.blend')) else .18)
print('手电',[(o.name,len(o.data.polygons)) for o in TROOT.children if o.type=='MESH'],LE0)
for f,k in((1,1.),(F_HIT-14,1.),(F_HIT-12,.7),(F_HIT-10,1.),(F_HIT-1,1.),(F_HIT,2.2),(F_HIT+1,.12),(F_HIT+2,.75),(F_HIT+3,.05),(F_HIT+4,.28),(F_HIT+6,0.)):
    TSPOT.data.energy=E0*k;TSPOT.data.keyframe_insert('energy',frame=f);TLENS.default_value=LE0*k;TLENS.keyframe_insert('default_value',frame=f)
S.linear(TSPOT.data);S.linear(TLENS.id_data)
for f,sc,dz,ry in((1,(1,1,1),0,0),(F_HIT-1,(1,1,1),0,0),(F_HIT+1,(1.35,1.02,.42),-.022,.25),(F_HIT2-1,(1.35,1.02,.42),-.022,.25),(F_HIT2+1,(1.5,1.03,.26),-.030,-.18)):
    TROOT.scale=sc;TROOT.location=(TL.x,TL.y,TL.z+dz);TROOT.rotation_euler=(TR[0],TR[1]+ry,TR[2]+ry*.5)
    for p in('scale','location','rotation_euler'):TROOT.keyframe_insert(p,frame=f)
S.linear(TROOT)
ORANGE=Z.orange_snow()

G=9.8
def hit(x,y,z=1.):return gz(x,y,z)
def nodes(name):
    m=bpy.data.materials.new(name);m.use_nodes=True;t=m.node_tree;t.nodes.clear();return m,t
def nn(t,kind,ins=None,**kw):
    n=t.nodes.new(kind)
    for k,v in kw.items():setattr(n,k,v)
    for k,v in (ins or {}).items():
        if isinstance(v,bpy.types.NodeSocket):t.links.new(v,n.inputs[k])
        else:n.inputs[k].default_value=v
    return n
def M(t,op,a,b=0.,c=0.,clamp=False):return nn(t,'ShaderNodeMath',{0:a,1:b,2:c},operation=op,use_clamp=clamp).outputs[0]
def ramp(t,x,a,b,lo=0.,hi=1.):return nn(t,'ShaderNodeMapRange',{0:x,1:a,2:b,3:lo,4:hi},interpolation_type='SMOOTHSTEP').outputs[0]
def out(t,sh):nn(t,'ShaderNodeOutputMaterial',{0:sh})
def water(name,col,alpha=None,gloss=.18,trans=.62):
    """render script"""
    m,t=nodes(name);d=nn(t,'ShaderNodeBsdfDiffuse',{0:(*col,1)});tr=nn(t,'ShaderNodeBsdfTranslucent',{0:(*col,1)});g=nn(t,'ShaderNodeBsdfAnisotropic',{0:(1,1,1,1),'Roughness':.18})
    a=nn(t,'ShaderNodeMixShader',{0:trans,1:d.outputs[0],2:tr.outputs[0]});b=nn(t,'ShaderNodeMixShader',{0:gloss,1:a.outputs[0],2:g.outputs[0]});sh=b.outputs[0]
    if alpha:sh=nn(t,'ShaderNodeMixShader',{0:alpha(t),1:nn(t,'ShaderNodeBsdfTransparent').outputs[0],2:sh}).outputs[0]
    out(t,sh);return m
def jet_alpha(t):
    a=nn(t,'ShaderNodeAttribute',attribute_name='fl');h=nn(t,'ShaderNodeAttribute',attribute_name='h').outputs['Fac'];q=nn(t,'ShaderNodeAttribute',attribute_name='al').outputs['Fac']
    n=nn(t,'ShaderNodeTexNoise',{'Vector':a.outputs['Vector'],'Scale':1.,'Detail':6.,'Roughness':.68}).outputs[0]
    cut=ramp(t,h,.0,1.,.30,.56);e=ramp(t,M(t,'SUBTRACT',n,cut),-.02,.16);fade=ramp(t,h,.72,1.,1.,.12)
    lw=nn(t,'ShaderNodeLayerWeight',{0:.35}).outputs['Facing'];edge=ramp(t,lw,.55,1.,1.,.0)
    return M(t,'MULTIPLY',M(t,'MULTIPLY',M(t,'MULTIPLY',e,fade),edge),q)
def puff_alpha(k):
    def f(t):
        lw=nn(t,'ShaderNodeLayerWeight',{0:.5}).outputs['Facing'];c=nn(t,'ShaderNodeTexCoord').outputs['Object'];oi=nn(t,'ShaderNodeObjectInfo').outputs['Random']
        n=nn(t,'ShaderNodeTexNoise',{'W':M(t,'MULTIPLY',oi,40.),'Vector':c,'Scale':1.5,'Detail':4.},noise_dimensions='4D').outputs[0]
        return M(t,'MULTIPLY',M(t,'MULTIPLY',ramp(t,lw,.05,.95,1.,0.),ramp(t,n,.38,.72)),k)
    return f
M_ICE=water('冰雨_冰粒',(.9,.93,.98),None,.24,.5)

def gn_ballistic():
    t=bpy.data.node_groups.new('弹道','GeometryNodeTree');t.is_modifier=True
    t.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');t.interface.new_socket('粒',in_out='INPUT',socket_type='NodeSocketObject');t.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    I=nn(t,'NodeGroupInput');A=lambda n,k='FLOAT':nn(t,'GeometryNodeInputNamedAttribute',{'Name':n},data_type=k).outputs['Attribute']
    V=lambda op,a,b=None,s=None:nn(t,'ShaderNodeVectorMath',{**({0:a}),**({1:b} if b is not None else {}),**({'Scale':s} if s is not None else {})},operation=op).outputs[0]
    sec=nn(t,'GeometryNodeInputSceneTime').outputs['Seconds'];per=A('per');life=A('life');rel=M(t,'SUBTRACT',sec,A('t0'))
    age=nn(t,'GeometryNodeSwitch',{0:M(t,'GREATER_THAN',per,1e-4),1:rel,2:M(t,'FLOORED_MODULO',rel,per)},input_type='FLOAT').outputs[0]
    live=M(t,'MULTIPLY',M(t,'MULTIPLY',M(t,'GREATER_THAN',rel,0.),M(t,'GREATER_THAN',age,A('born'))),M(t,'LESS_THAN',age,life))
    ag=M(t,'MAXIMUM',age,0.);v=A('v','FLOAT_VECTOR');g=A('g','FLOAT_VECTOR');p=nn(t,'GeometryNodeInputPosition').outputs[0]
    pos=V('ADD',V('ADD',p,V('SCALE',v,s=ag)),V('SCALE',g,s=M(t,'MULTIPLY',M(t,'MULTIPLY',ag,ag),.5)));vel=V('ADD',v,V('SCALE',g,s=ag))
    env=M(t,'ADD',M(t,'SUBTRACT',1.,A('env')),M(t,'MULTIPLY',A('env'),M(t,'SINE',M(t,'MULTIPLY',M(t,'DIVIDE',ag,life),math.pi))))
    sz=M(t,'MULTIPLY',M(t,'MULTIPLY',A('size'),M(t,'MAXIMUM',env,.001)),M(t,'MAXIMUM',live,.001));sc=nn(t,'ShaderNodeCombineXYZ',{0:sz,1:sz,2:M(t,'MULTIPLY',sz,A('st'))}).outputs[0]
    rot=nn(t,'FunctionNodeAlignRotationToVector',{'Vector':vel},axis='Z').outputs[0];rot=nn(t,'FunctionNodeRotateRotation',{0:rot,1:nn(t,'FunctionNodeEulerToRotation',{0:A('sp','FLOAT_VECTOR')}).outputs[0]},rotation_space='LOCAL').outputs[0]
    geo=nn(t,'GeometryNodeSetPosition',{'Geometry':I.outputs[0],'Position':pos}).outputs[0]
    ob=nn(t,'GeometryNodeObjectInfo',{0:I.outputs[1]});ins=nn(t,'GeometryNodeInstanceOnPoints',{'Points':geo,'Instance':ob.outputs['Geometry'],'Rotation':rot,'Scale':sc}).outputs[0]
    nn(t,'NodeGroupOutput',{0:ins});return t
GB=gn_ballistic()
r=random.Random(1)
def grain(name,sub,mat,jag=0.,smooth=True,seed=1):
    bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=sub,radius=1);r=random.Random(seed)
    for v in bm.verts:v.co*=1+r.uniform(-jag,jag)
    me=bpy.data.meshes.new(name);bm.to_mesh(me);bm.free();me.materials.append(mat);me.polygons.foreach_set('use_smooth',[smooth]*len(me.polygons));o=O.new(name,me);SC.collection.objects.link(o);o.hide_render=True;o.location=(0,0,-20);return o
def flight(name,P,inst,shadow=False,parent=None):
    """render script"""
    me=bpy.data.meshes.new(name);me.from_pydata([tuple(q['p']) for q in P],[],[])
    for k,d in(('t0',0),('life',1),('per',0),('size',.01),('st',1),('env',0),('born',0)):
        a=me.attributes.new(k,'FLOAT','POINT');a.data.foreach_set('value',[float(q.get(k,d)) for q in P])
    for k,d in(('v',(0,0,0)),('g',(0,0,-G)),('sp',(0,0,0))):
        a=me.attributes.new(k,'FLOAT_VECTOR','POINT');a.data.foreach_set('vector',[float(x) for q in P for x in q.get(k,d)])
    o=O.new(name,me);SC.collection.objects.link(o);m=o.modifiers.new('弹道','NODES');m.node_group=GB
    sid=[i.identifier for i in GB.interface.items_tree if i.name=='粒'][0]
    try:m[sid]=inst
    except Exception:getattr(m.properties.inputs,sid).value=inst
    o.visible_shadow=shadow;o.parent=parent;return o

MW=Matrix.Translation((TL.x,TL.y,0))@Matrix.Rotation(TR[2],4,'Z')
GZ=min(hit(TL.x+a,TL.y+b,1.) for a in(-.2,0,.2) for b in(-.2,0,.2))-.006
def ice_h(x,y):
    """render script"""
    zc=TL.z-GZ;rad=(.029 if y<-.070 else .0175+.0115*max(0,1-(y+.070)/.022)) if y<.137 else .0175
    e=math.sqrt((x/.29)**2+((y+.07)/.37)**2);b=max(0,1-max(0,e-.45)/.55*(1+.5*noise.noise((x*8,y*8,4.))));flat=(.010+.007*noise.noise((x*11,y*11,2.))+.0022*noise.noise((x*43,y*43,5.)))*min(1,b*3)
    R_=rad+.0095+.0035*noise.noise((x*24,y*24,9.));end=1 if -.139<y<.139 else math.exp(-((abs(y)-.139)/.010)**2);top=zc+math.sqrt(max(0,R_*R_-x*x)) if abs(x)<R_ else 0
    skirt=(zc*.55)*math.exp(-max(0,abs(x)-R_*.80)/.011);return max(0,max(flat,max(top,skirt)*end))
def clear_ice():
    m,t=nodes('冰_清');P=nn(t,'ShaderNodeNewGeometry').outputs['Position'];n1=nn(t,'ShaderNodeTexNoise',{'Vector':P,'Scale':60.,'Detail':4.}).outputs[0];n2=nn(t,'ShaderNodeTexNoise',{'Vector':P,'Scale':11.,'Detail':6.}).outputs[0]
    b=nn(t,'ShaderNodeBump',{'Height':n1,'Strength':.35,'Distance':.006}).outputs[0];gl=nn(t,'ShaderNodeBsdfGlass',{0:(.93,.975,1,1),'Roughness':.02,'IOR':1.31,'Normal':b})
    w=nn(t,'ShaderNodeVectorMath',{0:P,1:nn(t,'ShaderNodeVectorMath',{0:nn(t,'ShaderNodeTexNoise',{'Vector':P,'Scale':22.,'Detail':3.}).outputs[1],'Scale':.035},operation='SCALE').outputs[0]},operation='ADD').outputs[0]
    ed=nn(t,'ShaderNodeTexVoronoi',{'Vector':w,'Scale':17.},feature='DISTANCE_TO_EDGE').outputs[0];crk=M(t,'MULTIPLY',ramp(t,ed,.0,.022,.75,0.),ramp(t,n2,.47,.58))
    d=nn(t,'ShaderNodeBsdfDiffuse',{0:(.75,.82,.9,1)});tl=nn(t,'ShaderNodeBsdfTranslucent',{0:(.8,.87,.95,1)});milk=nn(t,'ShaderNodeMixShader',{0:.6,1:d.outputs[0],2:tl.outputs[0]})
    a=nn(t,'ShaderNodeMixShader',{0:M(t,'MAXIMUM',ramp(t,n2,.60,.84,.0,.30),crk),1:gl.outputs[0],2:milk.outputs[0]});lp=nn(t,'ShaderNodeLightPath').outputs['Is Shadow Ray']
    out(t,nn(t,'ShaderNodeMixShader',{0:lp,1:a.outputs[0],2:nn(t,'ShaderNodeBsdfTransparent',{0:(.90,.95,1,1)}).outputs[0]}).outputs[0]);return m
M_CLEAR=clear_ice();nx,ny=150,176;V=[];F=[];TOP=[]
for j in range(ny+1):
    for i in range(nx+1):x,y=-.33+.66*i/nx,-.52+.88*j/ny;V.append((x,y,ice_h(x,y)))
q0=len(V);V+=[(x,y,-.004) for x,y,_ in V]
for j in range(ny):
    for i in range(nx):
        a=j*(nx+1)+i;q=(a,a+1,a+nx+2,a+nx+1)
        if max(V[k][2] for k in q)>.0008:F.append(q);F.append(tuple(q0+k for k in reversed(q)))
from collections import Counter
E=Counter((a,b) for f in F for a,b in zip(f,f[1:]+f[:1]))
F+=[(b,a,a+q0,b+q0) for (a,b) in list(E) if a<q0 and b<q0 and (b,a) not in E]
ICE=S.mesh('手电_冰',V,F,M_CLEAR,True);ICE.matrix_world=Matrix.Translation((0,0,GZ))@MW;ICE.visible_shadow=True
LV=[(-30,.42),(0,.47),(10,.52),(15,.66),(26,.70),(33,.86),(44,.89),(52,1.),(72,1.03)]
def level(f):
    for (a,u),(b,v) in zip(LV,LV[1:]):
        if a<=f<=b:w=(f-a)/(b-a);return u+(v-u)*w*w*(3-2*w)
    return LV[0][1] if f<-30 else LV[-1][1]
for f in range(-30,76,2):
    k=level(f);ICE.scale=(1,1,.86+.14*min(1,k));ICE.keyframe_insert('scale',frame=f)
S.linear(ICE);S.key(ICE,'hide_render',[(0,False),(F_HIT,True)],'CONSTANT')
P=[];q=random.Random(21)
def frozen(x,y):
    return ice_h(x,y)
for i in range(1500):
    if i%3:t_=q.uniform(.0,.34);x=q.gauss(0,.018+.30*t_);y=-.15-t_;
    else:x,y=q.gauss(0,.13),q.gauss(-.06,.17)
    h=ice_h(x,y)
    if h<.012 or(abs(x)<.032 and -.14<y<.14):continue
    z=q.uniform(.05,.93)*h;f0=next((f for f in range(-30,76,2) if level(f)*h>z+.003),None)
    if f0 is None:continue
    w=ICE.matrix_basis.to_3x3().normalized()@Vector((x,y,0));P.append(dict(p=(TL.x+w.x,TL.y+w.y,GZ+z),v=(0,0,.0001),g=(0,0,0),life=(F_HIT-f0)/30,t0=f0/30,size=q.choice((.0005,.0007,.0009,.0013)),st=q.choice((1,1,1.2,2.4)),sp=(q.uniform(-.9,.9),q.uniform(-.9,.9),0)))
q=random.Random(5)
def icicle(x,y,z0,L_,rd,lean):
    V=[];F=[];n=9;m=8
    for j in range(m+1):
        u=j/m;rr=rd*(1-u)**.75*(1+.16*math.sin(j*2.3+x*90))+.0004;zz=z0-L_*u
        for i in range(n):a=6.283*i/n;V.append((x+lean[0]*u*u+rr*math.cos(a),y+lean[1]*u*u+rr*math.sin(a),zz))
    for j in range(m):
        for i in range(n):F.append((j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i))
    F+=[tuple(range(n-1,-1,-1)),tuple(range(m*n,m*n+n))];o=S.mesh('手电_冰挂',V,F,M_CLEAR,True);o.matrix_world=Matrix.Translation((0,0,GZ))@MW;S.key(o,'hide_render',[(0,False),(F_HIT,True)],'CONSTANT')
for yy,sd,L_,rd in((-.127,1,.031,.0036),(-.121,1,.012,.0021),(-.117,1,.020,.0030),(-.094,1,.009,.0018),(-.131,-1,.024,.0030),(-.104,-1,.014,.0024),(-.031,1,.017,.0027),(-.025,1,.007,.0016),(.088,1,.013,.0022),(.121,1,.024,.0031)):
    icicle(sd*((.031 if yy<-.07 else .021)+q.uniform(-.003,.002)),yy,TL.z-GZ+q.uniform(-.006,.004),L_,rd,(sd*q.uniform(-.002,.008),q.uniform(-.008,.005)))
BK=S.light('灯_冰','AREA',(TL.x-.46,TL.y+.40,TL.z+.17),0,(1.,.86,.66),.10,look=(TL.x,TL.y,TL.z));BK.visible_camera=False
kf(BK.data,'energy',[(1,1.3),(F_HIT-1,1.3),(F_HIT+5,0)])
G_ICE=grain('粒_冰',1,M_ICE,.28,False)
flight('冰里气泡',P,G_ICE)
q=random.Random(33);P=[]
for i in range(900):
    x,y=1.45+q.gauss(0,.8),2.0+q.gauss(0,1.2);P.append(dict(p=(x+.25,y-.5,2.3),v=(-.4,.75,-4.2),t0=q.uniform(-.8,2.6*q.random()**.6),life=.50,size=q.choice((.0014,.002,.003)),st=q.choice((2.,5.,8.))))
flight('冰雨',P,G_ICE)
def split(bm,p,n):
    res=[]
    for s in(1,-1):
        b=bm.copy();r=bmesh.ops.bisect_plane(b,geom=b.verts[:]+b.edges[:]+b.faces[:],dist=1e-5,plane_co=p,plane_no=n*s,clear_outer=True);e=[x for x in r['geom_cut'] if isinstance(x,bmesh.types.BMEdge)]
        if e:bmesh.ops.holes_fill(b,edges=e,sides=0)
        if len(b.verts)>5:res.append(b)
    return res
r=random.Random(77);bm=bmesh.new();nx,ny=22,28;vv=[]
for z in(0,1):
    for j in range(ny+1):
        for i in range(nx+1):x,y=-.31+.62*i/nx,-.50+.84*j/ny;vv.append(bm.verts.new((x,y,max(.004,ice_h(x,y)) if z else -.002)))
K=(nx+1)*(ny+1)
for j in range(ny):
    for i in range(nx):
        a=j*(nx+1)+i;q_=(a,a+1,a+nx+2,a+nx+1)
        if max(vv[K+k].co.z for k in q_)>.006:bm.faces.new([vv[K+k] for k in q_]);bm.faces.new([vv[k] for k in reversed(q_)])
for e in [e for e in bm.edges if len(e.link_faces)==1 and e.verts[0].co.z>.0]:
    a,b=e.verts;l=e.link_loops[0];a,b=l.vert,l.link_loop_next.vert;ia,ib=vv.index(a)-K,vv.index(b)-K;bm.faces.new((b,a,vv[ia],vv[ib]))
bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS');L=[bm]
for _ in range(40):
    L.sort(key=lambda b:-len(b.verts));b=L.pop(0);b.verts.ensure_lookup_table();c=sum((v.co for v in b.verts),Vector())/len(b.verts)+Vector((r.gauss(0,.03),r.gauss(0,.03),0));a=r.uniform(0,6.28);L+=split(b,c,Vector((math.cos(a),math.sin(a),r.uniform(-.5,.5))).normalized())
def lin(o):
    for fc in S.curves(o):
        if fc.data_path!='hide_render':
            for k in fc.keyframe_points:k.interpolation='LINEAR'
for j,b in enumerate(L):
    c=sum((v.co for v in b.verts),Vector())/len(b.verts);bmesh.ops.translate(b,verts=b.verts,vec=-c);me=bpy.data.meshes.new(f'碎冰_{j}');b.to_mesh(me);b.free();me.materials.append(M_CLEAR);o=O.new(f'碎冰_{j}',me);SC.collection.objects.link(o)
    p0=ICE.matrix_basis.to_3x3().normalized()@c+Vector((TL.x,TL.y,GZ));side=1 if p0.x>TL.x else -1;v=Vector((side*r.uniform(.2,1.7),r.uniform(-1.6,.8),r.uniform(.3,2.1)));w=Vector([r.uniform(-11,11) for _ in range(3)]);tf=2*v.z/G;t2=.55*tf
    for ff in range(F_HIT-1,min(N+2,F_HIT+int((tf+t2)*30)+3)):
        a=max(0,(ff-F_HIT)/30);u=min(a,tf);a2=max(0,min(t2,a-tf));q_=p0+Vector((v.x*u+v.x*.35*a2,v.y*u+v.y*.35*a2,v.z*u-.5*G*u*u+(.275*v.z*2*a2*.5-.5*G*a2*a2 if a2>0 else 0)));q_.z=max(GZ+.012,q_.z);o.location=q_;o.rotation_euler=[w[k]*(u+a2*.5)+(TR[2] if k==2 else 0) for k in range(3)];o.keyframe_insert('location',frame=ff);o.keyframe_insert('rotation_euler',frame=ff)
    lin(o);S.key(o,'hide_render',[(0,True),(F_HIT,False)],'CONSTANT')

SX=-8.6;DY=-3.4
src=O['北邻_门'];me=src.data.copy();bm=bmesh.new();bm.from_mesh(me);bm.transform(src.matrix_world)
kill=[i for i,m in enumerate(me.materials) if m and m.name in('黑漆铁','门玻璃亮')]
bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.material_index in kill],context='FACES')
for v in bm.verts:v.co.y=(v.co.y-13.3)*.83+DY
bm.to_mesh(me);bm.free();fr=O.new('大门_门框台阶',me);LINK(fr)
iron=bpy.data.materials.get('黑漆铁') or S.mat('门铁',(.02,.025,.02),.4,.3)
gl=S.mat('大门玻璃',(.75,.8,.72),.35,0,(.8,1,.82),.55)
tile=S.mat('门厅砖',(.42,.40,.34),.35);wal=S.mat('门厅墙',(.36,.40,.33),.7);brass=S.mat('门铜',(.55,.36,.12),.3,1)
leaf=[]
for sd in(-1,1):
    w=.655;h=O.new(f'大门_{"左右"[sd>0]}扇_轴',None);LINK(h);h.location=(SX-.10,DY+sd*w,.67);t=-sd
    Y=lambda a,b:(min(t*a,t*b),max(t*a,t*b))
    for a,b,z0,z1 in((.01,.11,0,2.32),(w-.11,w-.006,0,2.32),(.1,w-.1,0,.95),(.1,w-.1,2.12,2.32),(.1,w-.1,1.48,1.54)):
        y0,y1=Y(a,b);box('大门_扇',(-.025,y0,z0),(.025,y1,z1),iron,h)
    y0,y1=Y(.1,w-.1);box('大门_玻璃',(-.006,y0,.95),(.006,y1,2.12),gl,h)
    y0,y1=Y(w-.09,w-.06);box('大门_拉手',(.03,y0,.95),(.07,y1,1.35),brass,h);leaf.append((h,sd))
for h,sd in leaf:
    A=[(1,0),(8,0),(9,8),(12,96+4*sd),(16,78),(21,92-3*sd),(28,83),(38,88),(60,84+2*sd),(100,87),(135,70 if sd>0 else 84),(180,42 if sd>0 else 78),(260,36 if sd>0 else 80)]
    for f,a in A:h.rotation_euler.z=math.radians(a)*(-1 if sd<0 else 1);h.keyframe_insert('rotation_euler',index=2,frame=f+(T0 if f>1 else 0))
box('门厅_地',(-12.4,-4.5,.55),(SX-.1,-2.3,.655),tile);box('门厅_顶',(-12.4,-4.5,3.02),(SX-.22,-2.3,3.1),wal)
box('门厅_后',(-12.5,-4.5,.6),(-12.4,-2.3,3.1),wal);box('门厅_墙a',(-12.4,-4.55,.6),(SX-.22,-4.45,3.1),wal);box('门厅_墙b',(-12.4,-2.35,.6),(SX-.22,-2.25,3.1),wal)
for i in range(7):box('门厅_信箱',(-11.4+.24*i,-4.45,1.5),(-11.2+.24*i,-4.40,1.95),brass)
def heap(n,x0,x1,y0,y1,z,h,seed,st=.016):
    """render script"""
    X,Y=np.meshgrid(np.arange(x0,x1+st/2,st),np.arange(y0,y1+st/2,st));u=(X-x0)/(x1-x0)*2-1;v=(Y-y0)/(y1-y0)*2-1;b=np.clip(1-np.abs(u)**3,0,1)*np.clip(1-np.abs(v)**5,0,1)
    k=RE.vnoise(X,Y,4.5,seed,3);H=h*b*(.25+1.5*k)+(RE.vnoise(X,Y,45.,seed+1,2)-.5)*.010*b-.010-.05*(k<.36)*b
    ny_,nx_=X.shape;return S.mesh(n,[(a,b2,z+c) for a,b2,c in zip(X.ravel(),Y.ravel(),H.ravel())],[(j*nx_+i,j*nx_+i+1,(j+1)*nx_+i+1,(j+1)*nx_+i) for j in range(ny_-1) for i in range(nx_-1)],bpy.data.materials['雪'],True)
SB=BVHTree.FromPolygons([fr.matrix_world@v.co for v in fr.data.vertices],[tuple(p.vertices) for p in fr.data.polygons])
def stz(x,y):
    h_=SB.ray_cast(Vector((x,y,1.6)),Vector((0,0,-1)))[0];return h_.z if h_ is not None else None
pz=None;treads=[]
for i in range(140):
    x=SX+.02+i*.015;z=stz(x,DY)
    if z is None:break
    if pz is None or abs(z-pz)>.04:treads.append([x,x,z])
    treads[-1][1]=x;pz=z
hw=max([abs(y-DY) for y in np.arange(DY-1.6,DY+1.6,.04) if stz(treads[-1][1]-.03,y) is not None]+[.8])
print('台阶',[[round(q,2) for q in t] for t in treads],'半宽',round(hw,2))
for i,(a,b2,z) in enumerate(treads):
    if b2-a<.1 or z>.9:continue
    heap('台阶_雪',a,b2,DY-hw,DY-.42,z,.05,60+i);heap('台阶_雪',a,b2,DY+.46,DY+hw,z,.06,70+i);heap('台阶_雪',max(a,b2-.10),b2+.012,DY-hw,DY+hw,z,.022,80+i)

for n in('车_SUV_-1','车_SUV_-1_雪'):O[n].location.y+=.55
sc_=O['车_SUV_-1_雪'];bm=bmesh.new();bm.from_mesh(sc_.data)
while len(bm.faces)<60000:bmesh.ops.subdivide_edges(bm,edges=bm.edges[:],cuts=1,use_grid_fill=True)
bm.normal_update();q=[v.co.copy() for v in bm.verts];q=np.array(q);big=RE.vnoise(q[:,0]+q[:,2]*.7,q[:,1]+9,2.3,91,3)-.5;mid=RE.vnoise(q[:,0]+q[:,2]*.7,q[:,1]+9,9.,92,3)-.5;fine_=RE.vnoise(q[:,0]+q[:,2]*.7,q[:,1]+9,48.,93,2)-.5
for v,a,b2,c in zip(bm.verts,big,mid,fine_):
    up=max(0,v.normal.z);v.co.z+=(a*.09+b2*.035)*up;v.co+=v.normal*(c*.013+b2*.012)
me_=bpy.data.meshes.new('车雪');bm.to_mesh(me_);bm.free();me_.materials.append(bpy.data.materials['雪']);sc_.data=me_
DL=S.light('灯_门厅低',"SPOT",(-9.75,DY,2.35),2600,(.86,1.,.80),.045,look=(-3.5,DY,.2),angle=150,blend=.4)
S.light('灯_门厅顶','AREA',(-10.6,DY,2.95),60,(.86,1.,.80),.5)
kf(DL.data,'energy',[(1,0),(T0-3,0),(T0-2,900),(T0+9,1500),(T0+12,2400),(T0+17,1500),(215,1300),(262,400)])

FM=bpy.data.materials.new('脚印_坑');FM.use_nodes=True;b=FM.node_tree.nodes['Principled BSDF'];oi=node(FM,'ShaderNodeObjectInfo');sp=node(FM,'ShaderNodeSeparateColor');mx=node(FM,'ShaderNodeMix');mx.data_type='RGBA'
L=FM.node_tree.links;L.new(oi.outputs['Color'],sp.inputs[0]);L.new(sp.outputs[0],mx.inputs[0]);mx.inputs[6].default_value=(.74,.76,.80,1);mx.inputs[7].default_value=(.016,.014,.016,1);L.new(mx.outputs[2],b.inputs['Base Color']);b.inputs['Roughness'].default_value=.42
RM=S.mat('脚印_翻雪',(.80,.82,.86),.75)
RX0,RX1,RY0,RY1=-7.62,-2.05,-7.4,1.4
def fmesh(seed,kind,size):
    """render script"""
    r=random.Random(seed);n=30;V=[];F=[];mi=[];sn=kind=='sneaker'
    def out(a,s):
        t=math.sin(a);w=.40*(1-.26*math.exp(-((t+.12)/.24)**2))*(1.08 if t>0 else .9)*(.84 if sn else 1);y=t*.5*s
        if t<-.3:y-=.16*(-t-.3)*s*(1+r.random()*.2)
        return math.cos(a)*w*.5*s,y
    for s,z in((1.55,-.035),(1.27,.024),(1.10,.022),(1.0,.004),(.6,.001)):
        for i in range(n):
            x,y=out(2*math.pi*i/n,s*(1+(.13*(r.random()-.5) if s>1 else 0)));V.append((x*size,y*size,z*(.45+1.1*r.random()) if s>1.2 else z))
    c=len(V);V.append((0,0,.0015))
    for k in range(4):
        for i in range(n):F.append((k*n+i,k*n+(i+1)%n,(k+1)*n+(i+1)%n,(k+1)*n+i));mi.append(int(k>=2))
    for i in range(n):F.append((4*n+i,4*n+(i+1)%n,c));mi.append(1)
    for q in range(9):
        x=r.uniform(-.32,.32)*size;y=-(.75+1.3*r.random()**1.6)*size;e=r.uniform(.012,.032);b0=len(V)
        V+=[(x+e,y,0),(x-e*.6,y+e,0),(x-e*.5,y-e*.9,0),(x,y,e*1.3)];F+=[(b0,b0+1,b0+3),(b0+1,b0+2,b0+3),(b0+2,b0,b0+3)];mi+=[0]*3
    m=bpy.data.meshes.new(f'脚印_{seed}');m.from_pydata(V,[],F);m.materials.append(RM);m.materials.append(FM);m.polygons.foreach_set('material_index',mi);m.polygons.foreach_set('use_smooth',[True]*len(F));m['k']=kind;m['s']=size;return m
upd();R=random.Random(1408);FEET=[];STAMP=[];STB=_bvh(['大门_门框台阶'])
def rect(o):
    p=[o.matrix_world@Vector(c) for c in o.bound_box];return min(q.x for q in p),max(q.x for q in p),min(q.y for q in p),max(q.y for q in p)
CARS=[rect(o) for o in SC.objects if o.type=='MESH' and not o.hide_render and o.name.startswith(('车_','垃圾桶','垃圾袋')) and '雪' not in o.name and not any(c.hide_render for c in o.users_collection)]
def mark(m,x,y,yaw,f,z=None,rr=R):
    """render script"""
    if z is None:
        if any(a-.12<x<b2+.12 and c-.12<y<d2+.12 for a,b2,c,d2 in CARS):return None
        g=[gz(x+dx,y+dy) for dx,dy in((0,0),(.09,0),(-.09,0),(0,.12),(0,-.12),(.07,.08),(-.07,-.08))];z=max(g) if max(g)-min(g)<.05 else g[0]+.02
        if z>.72:return None
    if RX0+.3<x<RX1-.3 and RY0+.3<y<RY1-.3:
        t=rr.uniform(190,212)+5*math.exp(-((x+6)**2+(y+3.4)**2)/8);kind,size=m.get('k','boot'),m.get('s',.31)
        STAMP.append((x,y,yaw,kind,size,f+T0,t,rr.uniform(12,20),rr.random()));FEET.append(1);return None
    o=O.new('脚印',m);LINK(o);o.rotation_euler=(0,0,yaw-math.pi/2);z+=.007
    f+=T0;t=rr.uniform(188,214)+6*math.exp(-((x+6)**2+(y+3.4)**2)/8);d=rr.uniform(11,20);o.location=(x,y,z);o.keyframe_insert('location',frame=t+d*.5);o.location.z=z-.05;o.keyframe_insert('location',frame=t+d+8);o.location.z=z
    for ff,s in((f,.05),(f+2,1.),(t,1.),(t+d,.12)):o.scale=(1,1,s);o.keyframe_insert('scale',frame=ff)
    for ff,s in((f,1.),(t,1.),(t+d*.85,0.)):o.color=(s,s,s,1);o.keyframe_insert('color',frame=ff)
    for ff,h in((0,True),(int(f),False),(int(t+d+9),True)):o.hide_render=h;o.keyframe_insert('hide_render',frame=ff)
    FEET.append((o,f,x,y));return o
def run(k,pts,start,every,stride,size,kind,skip=(),wid=.10):
    P=[Vector(p) for p in pts];C=[]
    for i in range(len(P)-1):
        p0,p1,p2,p3=P[max(0,i-1)],P[i],P[i+1],P[min(len(P)-1,i+2)]
        for j in range(24):
            t=j/24;C.append(.5*((2*p1)+(p2-p0)*t+(2*p0-5*p1+4*p2-p3)*t*t+(3*p1-p0-3*p2+p3)*t**3))
    C.append(P[-1]);D=[0]
    for a,b2 in zip(C,C[1:]):D.append(D[-1]+(b2-a).length)
    M=[fmesh(k*10+j,kind,size*(1+.03*j)) for j in range(3)];r=random.Random(k);d=.0;f=start;i=0;res=[]
    while d<D[-1]:
        j=max(q for q in range(len(D)) if D[q]<=d);j=min(j,len(C)-2);tg=(C[j+1]-C[j]).normalized();p=C[j]+tg*(d-D[j]);sd=1 if i%2 else -1
        if not any(a<=d<=b2 for a,b2 in skip):
            q=p+Vector((-tg.y,tg.x))*sd*wid+Vector((r.uniform(-.05,.05),r.uniform(-.05,.05)));mark(M[i%3],q.x,q.y,math.atan2(tg.y,tg.x)-sd*.12+r.uniform(-.12,.12),f,rr=r)
        res.append((f,p.copy(),tg.copy()));st=(.55 if d<1.1 else stride*r.uniform(.9,1.1));f+=every*(.7 if d<1.1 else 1)*r.uniform(.9,1.1)
        if any(a<=d<=b2 for a,b2 in skip):f+=9
        d+=st;i+=1
    return res
G=(-8.35,DY)
W1=run(1,[G,(-7.5,-3.2),(-6.7,-1.6),(-6.5,2),(-6.3,7),(-6.6,15)],13,5.8,1.28,.335,'boot')
W2=run(2,[G,(-7.4,-3.5),(-6.7,-5.2),(-6.7,-8.5),(-6.9,-15)],16,6.6,1.12,.285,'sneaker')
W3=run(3,[G,(-7.2,-3.45),(-5,-3.35),(-1.6,-3.3),(2.5,-2.6),(5.2,-3.1),(7.2,-5.2)],19,6.8,1.18,.32,'boot',skip=[(2.3,3.7)])
W4=run(4,[G,(-7.2,-3.3),(-4.9,-3.15),(-2.6,-3.0),(-1.1,-.9),(-.3,3),(-.1,8),(.4,15)],23,6.1,1.25,.30,'sneaker')
W5=run(5,[G,(-7.2,-3.6),(-4.9,-3.75),(-2.3,-4.7),(-1.2,-8),(-.6,-15)],28,6.7,1.15,.34,'boot')
W6=run(6,[G,(-7.2,-3.5),(-5,-3.55),(-1.5,-4.2),(1.2,-4.9),(4.6,-5.2),(6.8,-7.5),(7.0,-12)],34,6.9,1.05,.265,'sneaker')
W7=run(7,[G,(-7.2,-3.3),(-5,-3.25),(-2.0,-2.9),(.6,-1.4),(1.35,1.6),(1.45,4.6),(2.6,6.3),(5.0,7.3),(7,9.5)],44,5.7,1.22,.31,'boot')
def blob(n,rad,seed,m1,ay=1.,rim=1.3,dep=1.):
    r=random.Random(seed);n2=34;V=[];F=[];mi=[];J=[1+.16*noise.noise((math.cos(i*2*math.pi/n2)*1.7+seed,math.sin(i*2*math.pi/n2)*1.7,0))*2 for i in range(n2)]
    for s,z in((rim*1.12,-.012),(rim,.05*dep),(1.08,.04*dep),(.95,.004),(.5,.002)):
        for i in range(n2):
            a=2*math.pi*i/n2;V.append((math.cos(a)*rad*s*J[i],math.sin(a)*rad*ay*s*J[i],z*(.6+.8*r.random()) if s>1 else z))
    c=len(V);V.append((0,0,.002))
    for k in range(4):
        for i in range(n2):F.append((k*n2+i,k*n2+(i+1)%n2,(k+1)*n2+(i+1)%n2,(k+1)*n2+i));mi.append(int(k>=2))
    for i in range(n2):F.append((4*n2+i,4*n2+(i+1)%n2,c));mi.append(1)
    m=bpy.data.meshes.new(n);m.from_pydata(V,[],F);m.materials.append(RM);m.materials.append(m1);m.polygons.foreach_set('material_index',mi);m.polygons.foreach_set('use_smooth',[True]*len(F));return m

sl=[w for w in W3 if -6.5<w[1].x<-4.4];f0=int(sl[0][0]) if sl else 60
def dent(x,y,yaw,a,b2,dep,f):STAMP.append((x,y,yaw,'dent',(a,b2,dep),f+T0,R.uniform(196,210),16,R.random()))
dent(-6.35,-3.36,0,.52,.085,.035,f0+1);dent(-5.55,-3.44,.22,.40,.24,.085,f0+5);dent(-5.10,-3.33,.1,.22,.17,.055,f0+6)
for i,(dx,dy) in enumerate(((.10,.50),(.22,-.52),(.80,.18),(.74,.42),(.92,-.20))):dent(-5.55+dx,-3.46+dy,1.1*i,.105,.055,.040,f0+9+3*i)

import numpy as np
def star_ground():
    st=.0125;xs=np.arange(RX0,RX1,st);ys=np.arange(RY0,RY1,st);X,Y=np.meshgrid(xs,ys);cs=.05;cx=np.arange(RX0-.1,RX1+.15,cs);cy=np.arange(RY0-.1,RY1+.15,cs)
    B=np.array([[min(gz(a,b2,2.2),.62) for a in cx] for b2 in cy])
    for _ in range(14):Q=B.copy();Q[1:-1,1:-1]=(B[1:-1,1:-1]*4+B[:-2,1:-1]+B[2:,1:-1]+B[1:-1,:-2]+B[1:-1,2:])/8;B=Q
    u=(X-cx[0])/cs;v=(Y-cy[0])/cs;i=u.astype(int);j=v.astype(int);fu=u-i;fv=v-j;H=(B[j,i]*(1-fu)+B[j,i+1]*fu)*(1-fv)+(B[j+1,i]*(1-fu)+B[j+1,i+1]*fu)*fv
    gr=RE.vnoise(X,Y,46.,31,3)-.5;dt=(RE.disp('snow_02_disp.jpg',X+.7,Y,2.6,st)-.5)*.010+(RE.vnoise(X,Y,1.7,32,3)-.5)*.055+gr*.013+np.clip(gr-.16,0,1)*.075*(RE.vnoise(X,Y,3.1,33,2)>.5)
    ed=np.minimum(np.minimum(X-RX0,RX1-X),np.minimum(Y-RY0,RY1-Y));w=RE.ss(0,.25,ed);_,p,sl,we,uu=RE.zones(X,Y,H);sw=1-RE.ss(-4.9,-4.5,X);H=H+dt*w*(.35+.65*sw)+.006
    dz=np.zeros_like(H);t0=np.full_like(H,1e6);t1=np.full_like(H,1e6);du=np.full_like(H,10.);pk=np.zeros_like(H);nz=RE.vnoise(X,Y,26.,5,3)-.5;n2=RE.vnoise(X,Y,9.,6,3)-.5
    for x,y,yaw,kind,size,f,t,d,rn in sorted(STAMP,key=lambda q:q[5]):
        rad=.75 if kind!='dent' else size[0]*1.9;a0,a1=np.searchsorted(xs,(x-rad,x+rad));b0,b1=np.searchsorted(ys,(y-rad,y+rad));k=np.s_[b0:b1,a0:a1]
        if a1-a0<4 or b1-b0<4:continue
        c,q=math.cos(yaw),math.sin(yaw);dx=X[k]-x;dy=Y[k]-y;al=dx*c+dy*q;ac=-dx*q+dy*c
        if kind=='dent':
            a,b2,dep=size;e=np.sqrt((al/a)**2+(ac/b2)**2)+n2[k]*.55+nz[k]*.25;z=-dep*(1-RE.ss(.45,1.05,e))*(1+.5*n2[k])+dep*.42*np.exp(-((e-1.18)/.14)**2);pr=1-RE.ss(.6,1.,e)
        else:
            L_=size*.5;s_=al/L_;wd=size*.185*(1-.24*np.exp(-((s_+.15)/.26)**2))*np.where(s_>0,1.08,.92)*(.88 if kind=='sneaker' else 1.);e=np.maximum(np.abs(ac)/wd,0)**2+np.where(np.abs(s_)>.55,((np.abs(s_)-.55)/.47)**2,0);e=np.sqrt(e)+nz[k]*.22
            ins=1-RE.ss(.80,1.10,e);dep=.052+.018*rn;z=-dep*ins*(1+.28*np.clip(s_,-1,1))-.006*ins*(np.sin(al*(150 if kind=='boot' else 230)+(ac*60 if kind!='boot' else 0))>0)
            dr=np.exp(-(ac/(wd*.8))**4)*RE.ss(-2.1,-1.,s_)*(1-RE.ss(-1.05,-.85,s_));z-=dep*.42*dr*(1+n2[k])
            z+=.024*np.exp(-((e-1.30)/.17)**2)*(1+2.2*nz[k])*(1+.7*np.clip(-s_,-1,1));z+=.020*RE.ss(.12,.3,nz[k])*np.exp(-((s_+1.5)/.7)**2-(ac/.13)**2);pr=np.maximum(ins,.5*dr)
        m=np.abs(z)>np.maximum(.0025,np.abs(dz[k])*.6);z*=w[k]
        for A,v_ in((dz,z),(t0,np.full_like(z,f)),(t1,np.full_like(z,t)),(du,np.full_like(z,d)),(pk,pr)):A[k]=np.where(m,v_,A[k])

    keep=(X>-7.66)|(np.abs(Y-DY)>.95);H=np.where(keep,H,-.3)
    for a,b2,c,d2 in CARS:pass
    me=RE.grid_mesh('踩过的雪',X,Y,H,bpy.data.materials['真雪地']);RE._attrs(me,X.ravel(),Y.ravel(),p.ravel(),sl.ravel(),we.ravel(),uu.ravel())
    for n,A in(('dz',dz),('t0',t0),('t1',t1),('du',du),('pk',pk)):me.attributes.new(n,'FLOAT','POINT').data.foreach_set('value',A.astype(np.float32).ravel())
    o=O.new('踩过的雪',me);LINK(o)
    for n in('街面_近','真地面'):
        q=O[n].data;a=np.empty(len(q.vertices)*3,np.float32);q.vertices.foreach_get('co',a);a=a.reshape(-1,3);m=(a[:,0]>RX0+.07)&(a[:,0]<RX1-.07)&(a[:,1]>RY0+.07)&(a[:,1]<RY1-.07);a[m,2]=-.35;q.vertices.foreach_set('co',a.ravel());q.update()
    t=bpy.data.node_groups.new('雪_踩和填','GeometryNodeTree');t.is_modifier=True;t.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');t.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    E=RE.nn;MM=RE.M;I=E(t,'NodeGroupInput');A=lambda n:E(t,'GeometryNodeInputNamedAttribute',{'Name':n},data_type='FLOAT').outputs['Attribute'];fr=E(t,'GeometryNodeInputSceneTime').outputs['Frame']
    k=MM(t,'MULTIPLY',MM(t,'DIVIDE',MM(t,'SUBTRACT',fr,A('t0')),2.5,clamp=True),MM(t,'SUBTRACT',1.,MM(t,'DIVIDE',MM(t,'SUBTRACT',fr,A('t1')),A('du'),clamp=True)))
    up_=E(t,'ShaderNodeCombineXYZ',{2:MM(t,'ADD',MM(t,'MULTIPLY',k,A('dz')),MM(t,'MULTIPLY',MM(t,'DIVIDE',MM(t,'SUBTRACT',fr,188.),60.,clamp=True),.018))}).outputs[0];g=E(t,'GeometryNodeSetPosition',{'Geometry':I.outputs[0],'Offset':up_}).outputs[0]
    ca=E(t,'GeometryNodeInputNamedAttribute',{'Name':'rg'},data_type='FLOAT_COLOR').outputs['Attribute'];sp=E(t,'FunctionNodeSeparateColor',{0:ca});cc=E(t,'FunctionNodeCombineColor',{0:MM(t,'MAXIMUM',sp.outputs[0],MM(t,'MULTIPLY',MM(t,'MULTIPLY',k,A('pk')),.85)),1:sp.outputs[1],2:sp.outputs[2]}).outputs[0]
    g=E(t,'GeometryNodeStoreNamedAttribute',{'Geometry':g,'Name':'rg','Value':cc},data_type='FLOAT_COLOR',domain='POINT').outputs[0];E(t,'NodeGroupOutput',{0:g});o.modifiers.new('雪','NODES').node_group=t;return o
star_ground()

nit=S.mat('丁腈手套蓝',(.03,.20,.62),.42);nit.node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value=.3
def glove(n,mat,s=1.,curl=0.,seed=0):
    """render script"""
    bm=bmesh.new();r=random.Random(seed)
    def tube(p0,p1,w0,w1,th=.010):
        p0,p1=Vector(p0),Vector(p1);d=(p1-p0);t=d.normalized();sx=Vector((t.y,-t.x,0));R0=[]
        for k in range(6):
            u=k/5;c=p0+d*u;w=(w0+(w1-w0)*u)*(1 if k<5 else .55);z=.006*math.sin(u*5+seed)+r.uniform(-.002,.002)
            R0.append([bm.verts.new((c.x+sx.x*w*math.cos(a),c.y+sx.y*w*math.cos(a),c.z+z+th*(1-.4*u)*math.sin(a)+.008)) for a in[2*math.pi*i/10 for i in range(10)]])
        for a,b2 in zip(R0,R0[1:]):
            for i in range(10):bm.faces.new((a[i],a[(i+1)%10],b2[(i+1)%10],b2[i]))
        bm.faces.new(R0[-1])
    tube((0,-.12,0),(0,.045,0),.040,.050,.012)
    for x,a,l in((-.036,.20,.070),(-.012,.05,.082),(.012,-.06,.078),(.034,-.24,.060)):tube((x,.035,0),(x-math.sin(a)*l*.6+r.uniform(-.01,.01),.035+l,0),.0125,.010,.008)
    tube((-.035,-.03,0),(-.088,.030,0),.017,.012,.009)
    m=bpy.data.meshes.new(n);bm.to_mesh(m);bm.free();m.materials.append(mat);m.polygons.foreach_set('use_smooth',[True]*len(m.polygons))
    if curl:
        for v in m.vertices:
            y=v.co.y;q=.012
            if y>0:v.co=(v.co.x,q+v.co.z*.9,-max(0,y-.02)+.004)
            else:v.co=(v.co.x*.95,-q-v.co.z*.9,min(0,y+.02)*.9+.004)
            v.co.x+=.012*math.sin(abs(y)*30)
    m.update();o=O.new(n,m);LINK(o);o.scale=(s,)*3;return o
def dropat(o,x,y,yaw,f,side):
    f+=T0;g=gz(x,y);P=[(f,(x-side[0],y-side[1],g+.95),(1.2,.4,yaw-2)),(f+5,(x-side[0]*.5,y-side[1]*.5,g+.75),(.5,-.8,yaw-1)),(f+11,(x,y,g+.02),(.12,.05,yaw)),(f+14,(x+.02,y+.02,g+.014),(0,0,yaw))]
    for ff,l,ro in P:o.location=l;o.rotation_euler=ro;o.keyframe_insert('location',frame=ff);o.keyframe_insert('rotation_euler',frame=ff)
    for ff,z in((196,g+.014),(232,g-.06)):o.location.z=z;o.keyframe_insert('location',frame=ff)
    for q in(o,*o.children):Z.show(q,f-1);Z.show(q,234,False)
at=lambda W,x0:min(W,key=lambda w:abs(w[1].x-x0));at2=lambda W,y0:min(W,key=lambda w:abs(w[1].y-y0))
w=at(W6,-6.6);dropat(glove('掉落_手套',nit,1.15,seed=2),w[1].x+.05,w[1].y-.48,2.3,int(w[0]),(.5,-.1))
msk=S.mat('口罩白',(.86,.90,.92),.8)
def mask(n,s=1.):
    V=[];F=[];nx,ny=14,8
    for j in range(ny+1):
        for i in range(nx+1):
            u=i/nx*2-1;v=j/ny*2-1;V.append((u*.088,v*.046*(1-.25*u*u),.022*(1-u*u)*(1-v*v)+.0025*((j%2)*2-1)))
    for j in range(ny):
        for i in range(nx):a=j*(nx+1)+i;F.append((a,a+1,a+nx+2,a+nx+1))
    o=S.mesh(n,V,F,msk,True)
    for sd in(-1,1):
        cu=bpy.data.curves.new(n+'带','CURVE');cu.dimensions='3D';cu.bevel_depth=.0022;q=cu.splines.new('NURBS');pts=[(sd*.086,.036,0),(sd*.13,.05,.004),(sd*.15,-.005,.006),(sd*.125,-.05,.004),(sd*.086,-.036,0)];q.points.add(4);q.use_endpoint_u=True
        for p,c in zip(q.points,pts):p.co=(*c,1)
        cu.materials.append(msk);e=O.new(n+'带',cu);LINK(e);e.parent=o
    o.scale=(s,)*3;return o
mk=mask('掉落_口罩',1.35);w=at(W4,-4.3);dropat(mk,w[1].x+.1,w[1].y+.30,.6,int(w[0]),(.2,-.2))

for i in range(34):
    r=random.Random(i);e=r.uniform(.012,.045);m=bpy.data.meshes.new('雪块');bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=1,radius=e)
    for v in bm.verts:v.co*=r.uniform(.7,1.2)
    bm.to_mesh(m);bm.free();m.materials.append(RM);o=O.new('震落雪',m);LINK(o);x=SX+r.uniform(.12,.4);y=DY+r.uniform(-.85,.85);z0=3.5;f=T0+10+int(5*r.random());vx=r.uniform(.2,1.1)
    for k in range(0,22,3):
        t=k/30;z=z0-4.9*t*t;xx=x+vx*t;g=.66-.17*max(0,math.floor((xx-SX+.0)/.31)) if xx<-7.7 else .19;g=max(.17,g)
        o.location=(xx,y,max(g,z));o.keyframe_insert('location',frame=f+k)
        if z<g:break
    Z.show(o,f);Z.show(o,196+int(30*r.random()),False)

LIT={}
def lit(me,k):
    q=(me.name,k)
    if q not in LIT:
        m=me.copy();LIT[q]=m
        for i,mt in enumerate(m.materials):
            if mt and mt.name.startswith(('窗里灭','窗里黑')):m.materials[i]=bpy.data.materials[f'窗里亮{k}']
    return LIT[q]
CNT=0
for n,t,k,off in(('窗.006',148,3,None),('窗.010',161,0,None),('窗.011',171,6,236),('窗.018',184,2,None)):
    o=O[n];q=O.new('亮_'+n,lit(o.data,k));q.matrix_world=o.matrix_world.copy();LINK(q);CNT+=1
    for f,on in[(1,0),(t,1),(t+2,0),(t+4,1)]+([(off,0)] if off else []):
        for x,h in((q,not on),(o,bool(on))):x.hide_render=h;x.keyframe_insert('hide_render',frame=f)

def ang(p,l):
    d=Vector(l)-Vector(p);return math.degrees(math.atan2(d.y,d.x)),math.degrees(math.atan2(d.z,math.hypot(d.x,d.y)))
PH=(-12.80,.95,4.20)
K=[
 (1,(2.06,1.34,.225),(1.415,1.690,.098),62,1.),
 (45,(2.055,1.44,.205),(1.415,1.695,.104),62,.5),
 (74,(2.045,1.54,.200),(1.40,1.715,.125),56,0),
 (90,(2.045,1.40,.30),(1.02,1.30,.22),48,0),
 (106,(2.10,-.70,1.00),(-3.6,-2.6,.75),42,0),
 (122,(2.20,-3.60,2.30),(-7.6,-3.9,.90),45,0),
 (150,(2.15,-4.65,3.45),(-6.4,-4.12,.35),46,0),
 (188,(1.35,-4.75,4.45),(-5.9,-3.75,.25),46,0),
 (208,(.05,-3.45,5.50),(-6.2,-2.0,1.2),41,0),
 (228,(-2.75,-.55,6.35),(-8.2,2.2,4.0),35,0),
 (245,(-5.55,2.62,6.08),(-9.4,3.9,4.9),32,0),
 (257,(-7.55,4.08,5.40),(-10.4,3.85,4.80),31,0),
 (267,(-8.62,4.12,4.88),(-11.2,3.1,4.80),30,0),
 (280,(-9.28,3.62,4.76),(-12.3,1.05,4.60),40,0),
 (295,(-9.78,3.07,4.585),(-12.9,.55,4.53),50,.5),
 (307,(-10.10,2.72,4.60),(-12.8,.75,4.36),47,.4),
 (320,(-10.85,2.22,4.70),(-12.55,1.20,4.10),42,0),
 (336,(-11.62,1.75,4.58),(-12.83,.99,4.22),44,-.4),
 (352,(-11.86,1.50,4.47),(-12.83,.97,4.225),46,0),
 (366,(-11.70,1.72,4.55),(-12.80,1.05,4.25),43,0),
 (384,(-10.15,2.96,4.90),(-12.5,1.55,4.55),32,0),
 (397,(-9.10,4.00,4.92),(-11.9,2.6,4.8),29,0),
 (403,(-8.60,4.12,4.90),(-11.2,3.0,4.86),28,0),
 (411,(-7.62,4.08,5.42),(-9.6,2.0,4.7),28,0),
 (420,(-6.10,3.35,5.60),(-6.2,-1.5,2.9),30,0),
 (432,(-3.60,2.55,4.10),(-1.6,-6.5,.4),34,0),
 (450,(-1.00,-.10,1.75),(-.15,-9.5,.05),38,-.8)]
Ps=[];As=[];Ls=[];Fs=[];pv=None
for k in K:
    y,t=ang(k[1],k[2])
    if pv is not None:
        while y-pv>180:y-=360
        while y-pv<-180:y+=360
    pv=y;Ps.append((k[0],k[1]));As.append((k[0],(y,t)));Ls.append((k[0],(k[3],k[4])))
cam.rotation_mode='QUATERNION';pq=None
def pose(f):
    p=Vector(S._hermite(Ps,f));y,t=S._hermite(As,f);l,ro=S._hermite(Ls,f);y,t=math.radians(y),math.radians(t)
    fw=Vector((math.cos(t)*math.cos(y),math.cos(t)*math.sin(y),math.sin(t)));up=Vector((-math.sin(t)*math.cos(y),-math.sin(t)*math.sin(y),math.cos(t)));rt=fw.cross(up)
    return p,Matrix((rt,up,-fw)).transposed(),l,ro

for f in range(0,N+2):
    p,M,l,ro=pose(f);tm=f/30;n=lambda a,b2,q=0:noise.noise((tm*b2+51.7,a*9.7+51.7,q))
    h=.55+.5*sm(95,130,f)*(1-sm(225,255,f))+.4*sm(408,430,f);pz=.3+.7*sm(88,110,f)-.7*(sm(250,260,f)*(1-sm(276,290,f))+sm(388,396,f)*(1-sm(410,420,f)))
    kick=sum(a*math.exp(-(f-c)/7)*math.sin((f-c)*1.7) for c,a in((D1,.004),(D2,.005),(F_HIT,.035),(F_HIT2,.022),(T0+9,.014)) if f>=c)
    p=p+pz*h*Vector((n(1,.5)*.03+n(2,1.9)*.004,n(3,.5)*.03+n(4,1.9)*.004,n(5,.5)*.02+n(6,2.2)*.003))
    e=Euler((h*(.006*n(7,.6)+.0013*n(8,2.8))+kick*.35,h*(.006*n(9,.6)+.0013*n(10,2.8)),math.radians(ro)+h*.006*n(11,.45)+kick*.5))
    q=(M@e.to_matrix()).to_quaternion()
    if pq and q.dot(pq)<0:q.negate()
    pq=q.copy();cam.location=p;cam.rotation_quaternion=q;cam.data.lens=l;
    cam.keyframe_insert('location',frame=f);cam.keyframe_insert('rotation_quaternion',frame=f);cam.data.keyframe_insert('lens',frame=f)
S.linear(cam);S.linear(cam.data)

blk=S.mat('遮光',(0,0,0),1.)
def pane(f0,x,y,win,col,a=0.,W=1.8,H=1.5,off=260,z=.19):
    c=Vector((x,y,z));Lp=Vector(win);k=.07;ex,ey=Vector((math.cos(a),math.sin(a),0)),Vector((-math.sin(a),math.cos(a),0));obs=[]
    def flat(*q):obs.append(S.mesh('窗光挡片',[Lp+(c+ex*X+ey*Y-Lp)*k for X,Y in q],[(0,1,2,3)],blk))
    def bar(x0,x1,y0,y1):flat((x0,y0),(x1,y0),(x1,y1),(x0,y1))
    B=14;bar(-B,B,H/2,B);bar(-B,B,-B,-H/2);bar(-B,-W/2,-H/2,H/2);bar(W/2,B,-H/2,H/2);bar(-.045,.045,-H/2,H/2);bar(-W/2,W/2,.02,.10)
    li=S.light('灯_窗光','SPOT',Lp,0,col,.007,look=(x,y,z),angle=70,blend=.6);e=70*(c-Lp).length_squared
    kf(li.data,'energy',[(1,0),(f0-1,0),(f0,e),(f0+2,.25*e),(f0+4,e),(off,e),(off+3,0)],'CONSTANT')
    for o in obs:
        o.visible_camera=False
        for f,h in((1,True),(f0-1,False),(off+4,True)):o.hide_render=h;o.keyframe_insert('hide_render',frame=f)
        S.linear(o,True)
warm=(1.,.60,.25);cold=(.72,.86,1.)
pane(148,-6.25,-5.9,(-8.35,-4.9,5.0),warm,1.45,1.5,1.3,262);pane(171,-6.1,-.4,(-8.35,1.1,8.3),(1.,.72,.42),1.65,1.5,1.6,236)

def snow2(srcn,name,rate,grow,seed):
    s=O[srcn];o=s.copy();o.data=s.data.copy();o.name=name;s.users_collection[0].objects.link(o);md=o.modifiers[0];g=md.node_group=md.node_group.copy();Nn=g.nodes;v=Nn.new('ShaderNodeValue');v.label='快放'
    for l in list(g.links):
        if l.from_node.bl_idname=='GeometryNodeInputSceneTime':t=l.to_socket;g.links.remove(l);g.links.new(v.outputs[0],t)
    amt=Nn.new('ShaderNodeValue')
    for l in list(g.links):
        if l.from_node.name=='Named Attribute.002':
            t=l.to_socket;fs=l.from_socket;g.links.remove(l);mm=Nn.new('ShaderNodeMath');mm.operation='MULTIPLY';g.links.new(fs,mm.inputs[0]);g.links.new(amt.outputs[0],mm.inputs[1]);g.links.new(mm.outputs[0],t)
    x=seed*100.;so=v.outputs[0];sa=amt.outputs[0]
    for f in range(1,N+2):
        so.default_value=x;so.keyframe_insert('default_value',frame=f);sa.default_value=grow(f);sa.keyframe_insert('default_value',frame=f);x+=rate(f)
    S.linear(g);o.hide_render=False;return o
surge=lambda f:sm(184,204,f)*(1-sm(232,256,f))
snow2('飘雪_近','飘雪_密1',lambda f:1+1.6*surge(f),lambda f:.05+1.25*sm(176,200,f)*(1-.55*sm(245,268,f)),1)
snow2('飘雪_近','飘雪_密2',lambda f:1+2.6*surge(f),lambda f:.02+1.35*sm(186,216,f)*(1-.7*sm(245,268,f)),2)
ts=O['车_丰田_碎窗_雪'];ts.data=ts.data.copy();ts.shape_key_add(name='B',from_mix=False);kb=ts.shape_key_add(name='厚',from_mix=False)
for i,v in enumerate(ts.data.vertices):
    u=max(0,v.normal.z);kb.data[i].co=v.co+Vector((v.normal.x*.05,v.normal.y*.05,.17*u**.6*(1+.35*noise.noise(v.co*2.3))))
kf(kb,'value',[(186,0),(256,1)],'LINEAR')
upd();tr=O['丰田_根'].matrix_world;V=[];F=[];nx,ny=26,34;dg=bpy.context.evaluated_depsgraph_get()
for j in range(ny+1):
    for i in range(nx+1):
        p=tr@Vector((-.70+1.40*i/nx,.85+1.28*j/ny,2.2));h=SC.ray_cast(dg,p,Vector((0,0,-1)));V.append((p.x,p.y,h[1].z if h[0] and h[1].z>.6 else .9))
for _ in range(5):V=[(x,y,z if not(0<i%(nx+1)<nx and nx<i<len(V)-nx-1) else .5*z+.125*(V[i-1][2]+V[i+1][2]+V[i-nx-1][2]+V[i+nx+1][2])) for i,(x,y,z) in enumerate(V)]
F=[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i) for j in range(ny) for i in range(nx)]
sh=S.mesh('丰田_后窗新雪',V,F,bpy.data.materials['雪'],True);sh.shape_key_add(name='B');k2=sh.shape_key_add(name='厚')
for i,v in enumerate(sh.data.vertices):
    a,c=(i%(nx+1))/nx*2-1,(i//(nx+1))/ny*2-1;e=max(0,1-a**6)*max(0,1-c**6);k2.data[i].co=v.co+Vector((0,0,.20*e*(1+.4*noise.noise(v.co*2.5))));sh.shape_key_blocks if 0 else None;v.co.z-=.10;sh.data.shape_keys.key_blocks['B'].data[i].co.z-=.10
kf(k2,'value',[(188,0),(250,1)],'LINEAR')
f=1;on=1
while f<228:
    u=sm(184,228,f);S.amber_level((1.15 if on else 0)*(1-u)**1.3*(1 if u<.97 else 0),int(f));f+=11+17*u;on=1-on
S.amber_level(0,230)
nt=bpy.data.materials['丰田黄灯'].node_tree;S.linear(nt,True)
for o in S._amber()[1]:S.linear(o.data,True)

kf(ORANGE,'color',[(1,(1,1,1,1)),(186,(1,1,1,1)),(250,(1,1,1,.35))])

for nm,col,ph0,x,y in(('红',(1.,.02,.015),0,4.6,9.3),('蓝',(.03,.10,1.),11,5.2,9.9)):
    a=S.light('灯_警_'+nm,'SPOT',(x,y,1.55),0,col,.05,angle=46,blend=.55);b2=S.light('灯_警近_'+nm,'POINT',(x-3,y-1,1.9),0,col,.12)
    a.rotation_mode='XYZ'
    for f in range(296,N+2):
        t=((f-296+ph0)%22)/22;g=sm(300,322,f);tgt=Vector((-8.75,4.12+ (t-.5)*30,5.02+.55*math.sin(t*math.pi)));q=(tgt-a.location).to_track_quat('-Z','Y').to_euler('XYZ',a.rotation_euler);a.rotation_euler=q;a.keyframe_insert('rotation_euler',frame=f)
        e=g*(math.exp(-((t-.5)/.20)**2));st_=.22+.78*sm(388,410,f);a.data.energy=34000*e*st_;a.data.keyframe_insert('energy',frame=f);b2.data.energy=900*e*st_;b2.data.keyframe_insert('energy',frame=f)
    kf(a.data,'energy',[(1,0),(295,0)]);kf(b2.data,'energy',[(1,0),(295,0)]);S.linear(a);S.linear(a.data);S.linear(b2.data)
    c2=S.light('灯_警顶_'+nm,'AREA',(-9.05,4.12,4.75),0,col,.55,look=(-11.3,2.6,6.36))
    c2.visible_camera=False
    for f in range(296,N+2):
        t=((f-296+ph0)%22)/22;c2.rotation_euler=(Vector((-11.0,4.6-5.5*t,6.36))-c2.location).to_track_quat('-Z','Y').to_euler();c2.keyframe_insert('rotation_euler',frame=f);c2.data.energy=sm(302,326,f)*9*(1-sm(400,414,f))*math.exp(-((t-.5)/.2)**2);c2.data.keyframe_insert('energy',frame=f)
    S.linear(c2);S.linear(c2.data)

for n,d in(('2C_椅0-11_空',(-.11,1.85,0)),('2C_椅0-12_空',(-1.0,1.4,0))):O[n].location=O[n].location+Vector(d)
O['灯_2C_0'].data.energy=.6;O['灯_2C_0'].data.color=(.80,.92,1.);O['灯_2C_1'].data.color=(.80,.92,1.)
r=random.Random(5)
for i in range(1,N+1,2):v=.35*(1 if r.random()>.12 else r.uniform(.2,2.6));O['灯_2C_1'].data.energy=v;O['灯_2C_1'].data.keyframe_insert('energy',frame=i)
cw=S.mat('走廊墙',(.30,.33,.27),.75);cf=S.mat('走廊地',(.20,.17,.14),.5)
box('走廊_地',(-14.9,-2.6,3.55),(-13.17,2.2,3.645),cf);box('走廊_顶',(-14.9,-2.6,6.2),(-13.19,2.2,6.3),cw);box('走廊_后',(-15.0,-2.6,3.6),(-14.9,2.2,6.3),cw);box('走廊_左',(-14.9,-2.7,3.6),(-13.19,-2.6,6.3),cw);box('走廊_右',(-14.9,2.2,3.6),(-13.19,2.3,6.3),cw)
S.light('灯_走廊','AREA',(-14.1,-.9,6.1),5,(1.,.72,.40),.35);S.light('灯_走廊斜','SPOT',(-14.75,-1.1,5.75),420,(1.,.70,.38),.05,look=(-10.6,1.9,3.8),angle=62,blend=.5)
dh=O.new('2C门_轴',None);LINK(dh);dh.location=(-13.19,-.62,3.66);dm=S.mat('2C门漆',(.17,.08,.05),.45)
box('2C门_扇',(-.045,0,0),(0,.98,2.25),dm,dh);box('2C门_把',(.0,.86,.98),(.05,.93,1.03),brass,dh);box('2C门_把2',(-.095,.86,.98),(-.045,.93,1.03),brass,dh)
kf(dh,'rotation_euler',[(f,(0,0,math.radians(a))) for f,a in((255,66),(285,62),(304,65),(318,48),(334,15),(342,10),(356,13),(370,24),(392,50),(410,58))])
g=glove('椅背手套',nit,1.05,curl=1.,seed=4);g.location=(-10.095,3.44,4.535);g.rotation_euler=(0,0,math.pi/2)
kf(g,'rotation_euler',[(250,(.04,0,math.pi/2)),(272,(-.05,0,math.pi/2+.02)),(300,(.05,0,math.pi/2)),(340,(-.03,0,math.pi/2)),(380,(.03,0,math.pi/2))])
g2=glove('地上手套',nit,1.05,seed=9);g2.location=(-12.15,.35,3.66);g2.rotation_euler=(0,0,.7)
m2=mask('地上口罩',1.1);m2.location=(-12.55,-.25,3.67);m2.rotation_euler=(0,0,1.9)

fo=O['2C_撕剩的铝箔'];fo.data=fo.data.copy();fo.shape_key_add(name='B',from_mix=False);MW=fo.matrix_world;Ks=[fo.shape_key_add(name=f'掀{i}',from_mix=False) for i in(0,1)];inv=MW.inverted().to_3x3()
for i,v in enumerate(fo.data.vertices):
    p=MW@v.co;e=min(1,max(0,(-8.905-p.x)/.10));fr2=max(0,1-abs(p.z-4.95)/1.1)*max(0,min(1,(abs(p.y-4.1)*-1+.62)/.35));w=max(e,.0)*(.35+.65*fr2);sg=-1 if p.y<4.1 else 1
    Ks[0].data[i].co=v.co+inv@(Vector((-.075,sg*.05,.02))*w*(1+.4*noise.noise(p*9)));Ks[1].data[i].co=v.co+inv@(Vector((.03*math.sin(p.z*22),0,-.02*math.cos(p.y*26)))*w)
for f in range(210,N+2,2):
    t=f/30;gst=.5+.5*math.sin(t*2*math.pi*.42+math.sin(t*1.7));Ks[0].value=max(0,gst**2+.25*noise.noise((t*3.1,2,0)));Ks[0].keyframe_insert('value',frame=f);Ks[1].value=noise.noise((t*6.,7,0))*1.4*(.3+gst);Ks[1].keyframe_insert('value',frame=f)
for k in Ks:k.slider_min=-2;k.slider_max=2

fm_=bpy.data.materials.get('雪花') or RM;bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=1,radius=1);fl=bpy.data.meshes.new('屋里雪');bm.to_mesh(fl);bm.free();fl.materials.append(fm_)
for i in range(120):
    r=random.Random(900+i);o=O.new('屋里雪',fl);LINK(o);o.scale=(r.uniform(.0022,.0050),)*3;life=r.uniform(95,170);f=190+r.random()*190;y0=r.uniform(3.75,4.42);z0=r.uniform(4.66,5.12);vx=r.uniform(.5,1.35);dy=r.uniform(-1.5,.4)
    for k in range(0,9):
        u=k/8;t=u*life/30;o.location=(-8.55-vx*1.5*(1-math.exp(-t/1.5))-.05*t,y0+dy*u+.10*math.sin(t*2.1+i),max(3.67,z0-.30*t+.10*math.sin(t*1.3+i*2)));o.keyframe_insert('location',frame=f+u*life)
    S.linear(o);Z.show(o,max(1,int(f)));Z.show(o,int(f+life)+1,False)

PR=O.new('手机_根',None);LINK(PR)

nx=Vector((.80,.17,.58)).normalized();yx=(Vector((0,0,1))-nx*nx.z).normalized();xx=yx.cross(nx).normalized();PR.matrix_world=Matrix.Translation((-12.80,.955,4.185))@Matrix((xx,yx,nx)).transposed().to_4x4()@Matrix.Scale(1.5,4)
SW,SH=.150,.070
def rrect(w,h,rad,z0,z1,n,m):
    P=[]
    for cx,cy,a0 in((w/2-rad,h/2-rad,0),(-w/2+rad,h/2-rad,90),(-w/2+rad,-h/2+rad,180),(w/2-rad,-h/2+rad,270)):
        for i in range(7):a=math.radians(a0+15*i);P.append((cx+rad*math.cos(a),cy+rad*math.sin(a)))
    k=len(P);return S.mesh(n,[(x,y,z0) for x,y in P]+[(x,y,z1) for x,y in P],[tuple(range(k,2*k)),tuple(range(k-1,-1,-1))]+[(i,(i+1)%k,k+(i+1)%k,k+i) for i in range(k)],m,parent=PR)
cs=S.mat('手机壳',(.55,.05,.12),.45);bz=S.mat('手机黑边',(.004,.004,.005),.08)
rrect(SW+.016,SH+.014,.013,-.010,-.0012,'手机_壳',cs);rrect(SW+.008,SH+.007,.010,-.002,0,'手机_面',bz)
for sd,c in((-1,(.02,.20,.55)),(1,(.75,.03,.02))):
    g_=rrect(.034,SH+.012,.012,-.010,.0012,'掌机_手柄',S.mat('手柄',c,.4));g_.location.x=sd*(SW/2+.025)
    for q,(dx,dy,rd) in enumerate(((0,.018*1,.0072),(0,-.012,.0036),(.0075,-.0195,.0036),(-.0075,-.0195,.0036),(0,-.027,.0036))):
        e_=rrect(rd*2,rd*2,rd*.99,.0012,.0045 if q==0 else .0028,'掌机_键',bz);e_.location=(sd*(SW/2+.025)+dx,dy*sd if q==0 else dy,0)
PX=bpy.data.materials.new('像素');PX.use_nodes=True;nd=PX.node_tree.nodes;lk=PX.node_tree.links;nd.clear();ou=nd.new('ShaderNodeOutputMaterial');em=nd.new('ShaderNodeEmission');tr2=nd.new('ShaderNodeBsdfTransparent');ms=nd.new('ShaderNodeMixShader');oi=nd.new('ShaderNodeObjectInfo');tc=nd.new('ShaderNodeTexCoord');tc.object=PR;sx=nd.new('ShaderNodeSeparateXYZ');lk.new(tc.outputs['Object'],sx.inputs[0])
def lim(o,l):
    a=nd.new('ShaderNodeMath');a.operation='ABSOLUTE';lk.new(o,a.inputs[0]);b=nd.new('ShaderNodeMath');b.operation='LESS_THAN';b.inputs[1].default_value=l;lk.new(a.outputs[0],b.inputs[0]);return b.outputs[0]
mu=nd.new('ShaderNodeMath');mu.operation='MULTIPLY';lk.new(lim(sx.outputs[0],SW/2),mu.inputs[0]);lk.new(lim(sx.outputs[1],SH/2),mu.inputs[1])
br=nd.new('ShaderNodeValue');br.label='屏幕亮度';lk.new(oi.outputs['Color'],em.inputs['Color']);lk.new(br.outputs[0],em.inputs['Strength']);lk.new(mu.outputs[0],ms.inputs[0]);lk.new(tr2.outputs[0],ms.inputs[1]);lk.new(em.outputs[0],ms.inputs[2]);lk.new(ms.outputs[0],ou.inputs[0])
u=SH/28.
def quad(cells,col,z,n='像素块'):
    V=[];F=[]
    for x,y,w,h in cells:b0=len(V);V+=[(x*u,y*u,0),((x+w)*u,y*u,0),((x+w)*u,(y+h)*u,0),(x*u,(y+h)*u,0)];F.append((b0,b0+1,b0+2,b0+3))
    o=S.mesh(n,V,F,PX,parent=PR);o.location.z=z;o.color=(*col,1);o.visible_shadow=False;return o
FALL=354;V0=.62
quad([(-30,-14,60,28)],(.012,.020,.085),.0004)
r=random.Random(3)
def scroll(o,x0,sp,stop=FALL):
    o.location.x=(x0-0*sp)*u;o.keyframe_insert('location',index=0,frame=240);o.location.x=(x0-(stop-240)*sp)*u;o.keyframe_insert('location',index=0,frame=stop);S.linear(o)
for i in range(46):scroll(quad([(0,0,.6,.6)],(.35,.45,.75),.0005),-30+i*2.6+r.random()*2,V0*.12);O[-1] if 0 else None
for o in[o for o in SC.objects if o.name.startswith('像素块')][1:]:o.location.y=r.uniform(-4,13)*u
hill=[];x=-30
while x<70:h=r.randint(3,9);w=r.randint(5,9);hill.append((x,-14,w,6+h));x+=w
scroll(quad(hill,(.035,.05,.19),.0006),0,V0*.3)

X0=-14.;RX=lambda f:X0+(f-240)*V0
gaps=[RX(FALL)-1.+k for k in(0,)];jumps=[];f=246
while f<FALL-24:jumps.append(f);f+=r.choice((22,26,30))
hole=[(RX(j+4),RX(j+4)+V0*8.5) for j in jumps[::2]]+[(RX(FALL)-1.2,RX(FALL)+13)];blkp=[RX(j+8) for j in jumps[1::2]]
gr=[];x=-34.
for a,b2 in sorted(hole):gr.append((x,-14,a-x,5));x=b2
gr.append((x,-14,60,5));scroll(quad(gr,(.10,.62,.20),.0008),0,V0)
scroll(quad([(a,b2+3.9,c,1.1) for a,b2,c,d in gr],(.45,1.,.25),.0009),0,V0)
scroll(quad([(b2-1,-9,2.4,3) for b2 in blkp],(.95,.32,.05),.0010),0,V0)
scroll(quad([(RX(j+9)+q*2.4,-.5+(q%2),1.2,1.2) for j in jumps for q in range(-1,2)],(1.,.80,.10),.0010),0,V0)
A=dict(头=[(-1.4,4.4,3.,2.6)],身=[(-1.6,1.9,3.2,2.6)],腿1=[(-1.5,0,1.1,2),(.7,.6,1.1,1.4)],腿2=[(-1.7,.7,1.1,1.3),(.5,0,1.1,2)],帽=[(-1.7,6.4,3.6,1.0),(1.2,6.4,1.5,.5)])
RT=O.new('像素小人',None);LINK(RT);RT.parent=PR;RT.location=(X0*u,-9*u,0);pp={}
for k,c,z in(('头',(1.,.62,.36),.0013),('身',(1.,.10,.12),.0013),('腿1',(.15,.45,1.),.0012),('腿2',(.15,.45,1.),.0012),('帽',(1.,.85,.1),.0014)):pp[k]=quad(A[k],c,z);pp[k].parent=RT
for f in range(240,min(N,FALL+40)):
    y=-9.
    for j in jumps:
        t=(f-j)/15
        if 0<=t<=1:y=-9+8.2*4*t*(1-t)
    if f>=FALL:t=f-FALL;y=-9+(1.6*t-.24*t*t)
    RT.location.y=y*u;RT.keyframe_insert('location',index=1,frame=f)
    if f>=FALL:RT.rotation_euler.z=-.16*(f-FALL);RT.keyframe_insert('rotation_euler',index=2,frame=f)
    if f%4==2:
        a=(f//4)%2
        for k,h in(('腿1',a),('腿2',1-a)):pp[k].hide_render=bool(h);pp[k].keyframe_insert('hide_render',frame=f)
S.linear(RT)
hearts=[quad([(18+4*i,10,1,1),(20+4*i,10,1,1),(18+4*i,9,3,1),(19+4*i,8,1,1)],(1.,.08,.14),.0014) for i in range(3)]
for i,(h,f) in enumerate(zip(hearts,(FALL+8,290,322))):Z.show(h,f,False)
DG={'0':'757','1':'262','2':'636','4':'551','7':'711'}
for i in range(9):b_=quad([(-27+1.6*i,10,1.1,1.4)],(.9,.95,1.),.0014);Z.show(b_,250+i*11)
ls=S.light('灯_手机','AREA',(0,0,.02),.2,(.45,.75,.8),.12);ls.parent=PR;ls.rotation_euler=(math.pi,0,0);ls.visible_camera=False
B0=2.6;pt=[(1,B0),(FALL+6,B0),(FALL+8,B0*1.7),(FALL+11,B0*.5),(FALL+13,B0*.8),(FALL+24,B0*.30),(N,B0*.07)];so=br.outputs[0]
for f,v in pt:so.default_value=v;so.keyframe_insert('default_value',frame=f);ls.data.energy=v*.60;ls.data.keyframe_insert('energy',frame=f)
S.linear(PX.node_tree);S.linear(ls.data)

kf(O['灯_路灯1'].data,'energy',[(1,420),(88,420),(114,2200),(252,2200),(284,500),(380,500),(404,6500)])

def grime(name,base,dark,z0):
    m=bpy.data.materials[name];t=m.node_tree;b=next(x for x in t.nodes if x.type=='BSDF_PRINCIPLED');P_=RE.nn(t,'ShaderNodeNewGeometry').outputs['Position'];s3=RE.nn(t,'ShaderNodeSeparateXYZ',{0:P_}).outputs
    st=RE.nn(t,'ShaderNodeTexNoise',{'Vector':RE.nn(t,'ShaderNodeVectorMath',{0:P_,1:(3.2,3.2,.35)},operation='MULTIPLY').outputs[0],'Scale':1.6,'Detail':5.}).outputs[0]
    low=RE.ramp(t,RE.M(t,'ADD',s3[2],RE.M(t,'MULTIPLY',st,.7)),z0+.45,z0+1.25,1.,0.);wt=RE.M(t,'MULTIPLY',RE.ramp(t,st,.56,.66),RE.ramp(t,s3[2],z0+1.2,z0+2.6,0.,.55));k=RE.M(t,'MAXIMUM',RE.M(t,'MULTIPLY',low,.75),wt)
    t.links.new(RE.mix(t,k,(*base,1),(*dark,1)),b.inputs['Base Color'])
if '2C墙' in bpy.data.materials:grime('2C墙',(.27,.27,.21),(.07,.055,.035),3.66)

def can(x,y,z,yaw):
    pr=[(0,.004),(.020,.004),(.0255,.0),(.0285,.006),(.033,.018),(.033,.108),(.0295,.117),(.0265,.1205),(.0272,.1225),(.0255,.1225),(.0245,.117),(0,.1165)];n=56;V=[];F=[]
    for j,(r_,h_) in enumerate(pr):
        for i in range(n):a=6.2832*i/n;dn=.0042*math.exp(-((a-2.6)/.34)**2-((h_-.07)/.022)**2);V.append(((r_-dn)*math.cos(a),(r_-dn)*math.sin(a),h_))
    F=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(len(pr)-1) for i in range(n)]
    red=S.mat('罐漆',(.30,.012,.014),.24,.55);al=S.mat('罐铝',(.72,.72,.70),.22,1);o=S.mesh('2C_汽水罐',V,F,red,True);o.data.materials.append(al)
    for p in o.data.polygons:p.material_index=1 if p.index//n<4 or p.index//n>4 else 0
    o.location=(x,y,z);o.rotation_euler=(0,0,yaw);b=o.modifiers.new('b','BEVEL');b.width=.0012;b.segments=2;b.limit_method='ANGLE';b.angle_limit=.5;return o
can(-10.63,2.63,4.402,.6)
near=set()
for o in SC.objects:
    if o.type in('MESH','CURVE'):
        c=o.matrix_world@(sum((Vector(q) for q in o.bound_box),Vector())/8)
        if (-14<c.x<-8.7 and -2.5<c.y<5.4 and 3.5<c.z<6.5) or o.name.startswith(('大门','TORCH','手机','掌机','育空_轮','2C','椅背')):near|={m.material.name for m in o.material_slots if m.material}
near-={'2C墙','2C地','走廊墙','走廊地'}
look.wear(1.0,only=near,bevel=.0012)
look.haze(.0025,box=((-9.,-62,-.5),(9.5,24,14)));look.haze(.007,box=((-13.17,-1.65,3.66),(-8.9,5.3,6.3)))
look.lowkey(key=['灯_门厅低','灯_窗光','灯_警','灯_走廊','灯_手机','TORCH','灯_冰','灯_育空','灯_路灯1','灯_2C_','灯_丰田黄'],fill=.06)
CH=(-12.6,.65,4.5)
BP=(-12.80,.955,4.185)
FZ=[(1,(TL.x+.05,TL.y-.06,TL.z+.02),.22),(82,(TL.x+.05,TL.y-.06,TL.z+.02),.22),(104,(-3.,-2.4,.4),.35),(116,(-7.2,-3.4,.6),.5),(205,(-6.,-3.4,.2),.5),(238,(-8.7,4.1,5.),.35),(262,(-8.95,3.8,4.8),.3),(280,CH,.20),(306,CH,.20),(326,BP,.26),(372,BP,.26),(400,(-12.4,1.2,4.5),.3),(409,(-4.,-1.,1.),.4),(420,(-.2,-3.,.1),.35),(450,(-.2,-4.6,.1),.35)]
D=cam.data.dof;D.use_dof=True;D.aperture_ratio=1.33;Pz={f:pose(f) for f in range(1,N+1)}
for f in range(1,N+1):
    p,Mx,l_,_=Pz[f];fw=-Mx.col[2];z=lambda q:max(.2,(Vector(q)-p).dot(fw));a=max((k for k in FZ if k[0]<=f),key=lambda k:k[0]);b2=min((k for k in FZ if k[0]>f),key=lambda k:k[0],default=a);t=sm(a[0],b2[0],f) if b2 is not a else 0
    d=math.exp(math.log(z(a[1]))*(1-t)+math.log(z(b2[1]))*t);dp=a[2]*(1-t)+b2[2]*t;D.focus_distance=d;D.aperture_fstop=max(1.4,min(16,dp*l_*l_/(2*.025*d*1000)));D.keyframe_insert('focus_distance',frame=f);D.keyframe_insert('aperture_fstop',frame=f)

def only_in(o,spans):
    """render script"""
    if o.hide_render or any(fc.data_path=='hide_render' for fc in S.curves(o)):return
    ks=[(0,True)]
    for a,b2 in spans:ks+=[(a,False),(b2,True)]
    for f,h in ks:o.hide_render=h;o.keyframe_insert('hide_render',frame=f)
    o.hide_render=False
    for fc in S.curves(o):
        if fc.data_path=='hide_render':
            for k in fc.keyframe_points:k.interpolation='CONSTANT'
only_in(O['育空_白汽'],[(1,92)]);only_in(O['飘雪_密1'],[(176,268)]);only_in(O['飘雪_密2'],[(186,268)]);O['飘雪_北'].hide_render=True

def off_between(o,a,b2):
    if o.hide_render or any(fc.data_path=='hide_render' for fc in S.curves(o)):return
    for f,h in((1,False),(a,True),(b2,False)):o.hide_render=h;o.keyframe_insert('hide_render',frame=f)
    o.hide_render=False
    for fc in S.curves(o):
        if fc.data_path=='hide_render':
            for k in fc.keyframe_points:k.interpolation='CONSTANT'
for o in SC.objects:
    if o.type not in('MESH','CURVE') or o.name.startswith(('LOOK','屋里雪','像素')):continue
    q=[o.matrix_world@Vector(c) for c in o.bound_box];x0,x1,y0,y1=min(v.x for v in q),max(v.x for v in q),min(v.y for v in q),max(v.y for v in q)
    if x0>-7.4 or (x0>-9.2 and (y1<-3 or y0>9)) or o.name.startswith('飘雪'):off_between(o,290,388)
for o in list(SC.objects):
    n=o.name
    if o.type!='LIGHT':continue
    x,y,z=o.matrix_world.translation
    if n.startswith(('灯_2C_','灯_走廊')):only_in(o,[(222,408)])
    elif n.startswith(('灯_门厅',)):only_in(o,[(100,262)])
    elif n.startswith(('灯_红灯','灯_店','灯_遮阳棚','灯_路灯横','灯_路灯0','灯_路灯2','灯_路灯3','灯_路灯4','灯_路灯5','灯_路灯6','灯_路灯7','灯_路灯8','灯_路灯9')):
        if n.startswith('灯_路灯') and -30<y<14:only_in(o,[(1,112),(395,N+1)])
        else:o.hide_render=True
T.finish(cam)
