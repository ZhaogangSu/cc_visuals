"""render script"""
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'));import sc08 as K
import bpy,math,random
import numpy as np
import look as LOOK
from mathutils import Vector,Matrix,Euler,noise
N=420;K.setup(N);S=K.S;S.render.image_settings.media_type='IMAGE';O=K.O;C=K.C;T=K.T;R0=random.Random(801);SP=K.spline
YE=-99.06
A=1.9236e-4
def zr(y):return A*y*y+.02 if y>YE else A*YE*YE+.02
def slope(y):
    k=min(1,max(0,(y-YE+3)/6));return 2*A*y*k
F=range(1,N+1);sec=lambda f:(f-1)/30
def link(o,parent=None):
    S.collection.objects.link(o);o.parent=parent;return o
def empty(n,loc=(0,0,0),parent=None):
    o=O.new(n,None);link(o,parent);o.location=loc;return o

class NT:
    def __init__(s,m):s.t=m.node_tree;s.n=s.t.nodes
    def a(s,k,**d):
        o=s.n.new(k)
        for x,v in d.items():setattr(o,x,v)
        return o
    def put(s,sock,v):
        if hasattr(v,'links'):s.t.links.new(v,sock)
        else:sock.default_value=v
    def m(s,op,a,b=0.,c=None,cl=False):
        o=s.a('ShaderNodeMath',operation=op,use_clamp=cl)
        for i,v in enumerate((a,b,c)):
            if v is not None:s.put(o.inputs[i],v)
        return o.outputs[0]
    def ss(s,x,a,b,c=0.,d=1.):
        o=s.a('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP')
        for i,v in enumerate((x,a,b,c,d)):s.put(o.inputs[i],v)
        return o.outputs[0]
    def mix(s,f,a,b):
        o=s.a('ShaderNodeMix',data_type='RGBA');s.put(o.inputs[0],f);s.put(o.inputs[6],a);s.put(o.inputs[7],b);return o.outputs[2]
    def pos(s,sc=(1,1,1)):
        g=s.a('ShaderNodeNewGeometry');m=s.a('ShaderNodeMapping');m.inputs['Scale'].default_value=sc;s.t.links.new(g.outputs['Position'],m.inputs[0]);return m.outputs[0]
    def noise(s,sc,det=6,ro=.6,vec=None,dist=0):
        o=s.a('ShaderNodeTexNoise');o.inputs['Scale'].default_value=sc;o.inputs['Detail'].default_value=det;o.inputs['Roughness'].default_value=ro;o.inputs['Distortion'].default_value=dist;s.t.links.new(vec or s.pos(),o.inputs['Vector']);return o.outputs[0]

for o in list(O):
    if o.name.startswith(('隧道节','隧道路面')):
        y=o.matrix_world.translation.y
        if y<YE or y>85:O.remove(o)
for n in('后车','后车_光','后车_光.001','后车_灯','后车_车身'):
    if n in O:O.remove(O[n])
o=O['隧道杂物']
import bmesh
b=bmesh.new();b.from_mesh(o.data);bmesh.ops.delete(b,geom=[v for v in b.verts if v.co.y<YE+.1],context='VERTS');b.to_mesh(o.data);b.free()
def em(name):return next(n for n in bpy.data.materials[name].node_tree.nodes if n.type=='EMISSION').inputs['Strength']
def lamp_on(i,side):
    return (i%4==1) if side<0 else (i%4==3)
for nm in('隧道灯','隧道灯旧'):
    M=bpy.data.materials[nm];M.node_tree.nodes.clear();q=NT(M);g=q.a('ShaderNodeNewGeometry');x=q.a('ShaderNodeSeparateXYZ');q.t.links.new(g.outputs['Position'],x.inputs[0])
    idx=q.m('FLOOR',q.m('DIVIDE',q.m('ADD',x.outputs[1],2.54),5.08));md=q.m('FLOORED_MODULO',idx,4.);sd=q.m('GREATER_THAN',x.outputs[0],0.)
    on=q.m('COMPARE',md,q.m('ADD',1.,q.m('MULTIPLY',sd,2.)),.1)
    wm=q.m('LESS_THAN',q.m('FLOORED_MODULO',q.m('MULTIPLY',idx,.618),1.),.38);col=q.mix(wm,(.74,1,.80,1),(1,.72,.34,1))
    fl=q.a('ShaderNodeValue');fl.name='闪'
    for f in F:v=noise.noise(Vector((f*.23,3,1)));fl.outputs[0].default_value=(.1 if v>.22 else 1);fl.outputs[0].keyframe_insert('default_value',frame=f)
    K.fix(M.node_tree,'CONSTANT')
    bad=q.m('LESS_THAN',q.m('FLOORED_MODULO',q.m('MULTIPLY',idx,.377),1.),.2);pw=q.m('MULTIPLY',q.m('ADD',.004,on),q.a('ShaderNodeMix').outputs[0] if False else q.m('ADD',q.m('MULTIPLY',bad,fl.outputs[0]),q.m('SUBTRACT',1.,bad)))
    e=q.a('ShaderNodeEmission');q.put(e.inputs[0],col);q.put(e.inputs[1],q.m('MULTIPLY',pw,46.));q.t.links.new(e.outputs[0],q.a('ShaderNodeOutputMaterial').inputs[0])
TKP=K.CL+'/sets/kit08_tunnel.blend';TU=None
if os.path.exists(TKP):
    with bpy.data.libraries.load(TKP,link=False) as(f,t):t.texts=['kit_tunnel_api.py']
    TU=t.texts[0].as_module()
    for o in list(O):
        if o.name.startswith(('隧道节','隧道路面')) or o.name=='隧道杂物':O.remove(o)
    TL=TU.lay(TKP,YE,38,zr=lambda y:A*y*y,order='ABCABCD',portal=True,on=lamp_on)
    for (i,s_),o in TL['lamps'].items():
        if lamp_on(i,s_) and (i*.377)%1<.2:TU.flicker(o,1,N,seed=i+100)
for nm in('白瓷砖墙','顶瓷砖','腰线蓝砖','墙脚深砖','走道混凝土'):
    M=bpy.data.materials[nm];q=NT(M);P=next(x for x in q.n if x.type=='BSDF_PRINCIPLED').inputs
    tc=q.a('ShaderNodeTexCoord');z=q.a('ShaderNodeSeparateXYZ');q.t.links.new(tc.outputs['Object'],z.inputs[0]);z=z.outputs[2]
    c=P['Base Color'].links[0].from_socket if P['Base Color'].is_linked else tuple(P['Base Color'].default_value);ro=P['Roughness'].links[0].from_socket if P['Roughness'].is_linked else P['Roughness'].default_value
    big=q.noise(.55,7,.62,dist=.8);st=q.noise(1.,7,.68,q.pos((5.5,5.5,.16)));st2=q.noise(1.,6,.6,q.pos((13,13,.35)));sp=q.noise(9.,8,.7)
    c=q.mix(q.ss(big,.30,.68,.25,.85),c,(.36,.27,.12,1)) if '砖' in nm and '蓝' not in nm else c
    soot=q.m('MULTIPLY',q.ss(z,1.0,3.7,.25,1.),q.ss(q.m('ADD',q.m('MULTIPLY',st,.6),q.m('MULTIPLY',big,.4)),.36,.60,.15,1.));c=q.mix(q.m('MULTIPLY',soot,.88),c,(.020,.017,.013,1))
    rust=q.m('MULTIPLY',q.ss(st2,.57,.68),q.ss(big,.45,.60));c=q.mix(q.m('MULTIPLY',rust,.8),c,(.13,.045,.012,1))
    salt=q.m('MULTIPLY',q.ss(z,1.5,.4),q.ss(q.m('ADD',q.m('MULTIPLY',st,.5),q.m('MULTIPLY',sp,.5)),.50,.62));c=q.mix(q.m('MULTIPLY',salt,.55),c,(.42,.40,.36,1))
    d=q.m('ADD',q.m('MULTIPLY',soot,.45),q.m('ADD',q.m('MULTIPLY',rust,.3),q.m('MULTIPLY',salt,.4)))
    wet=q.m('MULTIPLY',q.ss(st,.56,.66),q.ss(big,.40,.56));rr=q.m('MAXIMUM',q.m('SUBTRACT',q.m('ADD',ro,q.m('ADD',d,q.m('MULTIPLY',sp,.12))),q.m('MULTIPLY',wet,.75)),.07);c=q.mix(q.m('MULTIPLY',wet,.55),c,(.018,.014,.009,1))
    wn=q.n.get('White Noise Texture')
    if wn:
        sc=q.a('ShaderNodeSeparateColor');q.t.links.new(wn.outputs['Color'],sc.inputs[0]);gone=q.m('MULTIPLY',q.m('GREATER_THAN',sc.outputs[2],q.ss(big,.40,.66,.995,.90)),1.);chip=q.m('MULTIPLY',q.m('GREATER_THAN',sc.outputs[1],.86),q.ss(q.noise(17.,3,.5),.60,.63));gone=q.m('MAXIMUM',gone,chip)
        c=q.mix(gone,c,q.mix(sp,(.035,.028,.020,1),(.15,.12,.085,1)));rr=q.m('MAXIMUM',rr,q.m('MULTIPLY',gone,.92))
        b=q.a('ShaderNodeBump');b.inputs['Strength'].default_value=.9;b.inputs['Distance'].default_value=.012;q.put(b.inputs['Height'],q.m('ADD',q.m('MULTIPLY',gone,-1.),q.m('MULTIPLY',q.m('MULTIPLY',gone,sp),.6)))
        if P['Normal'].is_linked:q.put(b.inputs['Normal'],P['Normal'].links[0].from_socket)
        q.put(P['Normal'],b.outputs[0])
    q.put(P['Base Color'],c);q.put(P['Roughness'],rr)

M=bpy.data.materials['隧道路面'];q=NT(M);P=next(x for x in q.n if x.type=='BSDF_PRINCIPLED').inputs;c=P['Base Color'].links[0].from_socket;ro=P['Roughness'].links[0].from_socket;nm0=P['Normal'].links[0].from_socket
w=q.noise(1.,5,.55,q.pos((1.25,.42,1)),.5);fine=q.noise(22.,6,.7);wv=q.m('ADD',w,q.m('MULTIPLY',q.m('SUBTRACT',fine,.5),.07));pud=q.ss(wv,.545,.565);damp=q.ss(wv,.47,.56);rim=q.m('MULTIPLY',q.ss(wv,.42,.50),q.m('SUBTRACT',1.,q.ss(wv,.50,.535)))
rg=q.noise(1.,5,.6,q.pos((9.,.7,1)));c=q.mix(q.m('MULTIPLY',q.m('MULTIPLY',rim,q.ss(q.noise(34.,7,.75),.40,.62)),.75),c,(.36,.35,.33,1));c=q.mix(q.m('MULTIPLY',q.ss(rg,.54,.70),.35),c,(.27,.26,.245,1))
c=q.mix(q.m('MULTIPLY',damp,.68),c,(.007,.007,.007,1));patch=q.ss(q.noise(.38,2,.4),.585,.592);c=q.mix(q.m('MULTIPLY',patch,.6),c,(.012,.012,.012,1))
rr=q.m('ADD',q.m('MULTIPLY',ro,.55),.42,cl=True);rr=q.m('ADD',q.m('MULTIPLY',rr,q.m('SUBTRACT',1.,q.m('MULTIPLY',damp,.55))),0.);rr=q.m('ADD',q.m('MULTIPLY',rr,q.m('SUBTRACT',1.,pud)),q.m('MULTIPLY',pud,.035))
rp=q.a('ShaderNodeTexNoise',noise_dimensions='4D');rp.inputs['Scale'].default_value=7.;rp.inputs['Detail'].default_value=3;q.t.links.new(q.pos(),rp.inputs['Vector']);W=rp.inputs['W'];W.default_value=0;W.keyframe_insert('default_value',frame=1);W.default_value=26;W.keyframe_insert('default_value',frame=N);K.fix(M.node_tree)
b1=q.a('ShaderNodeBump');b1.inputs['Strength'].default_value=.75;b1.inputs['Distance'].default_value=.02;q.put(b1.inputs['Height'],q.m('ADD',q.m('MULTIPLY',fine,.55),q.m('ADD',q.m('MULTIPLY',wv,-3.),q.m('MULTIPLY',patch,.25))));q.put(b1.inputs['Normal'],nm0)
b2=q.a('ShaderNodeBump');b2.inputs['Strength'].default_value=.12;b2.inputs['Distance'].default_value=.01;q.put(b2.inputs['Height'],rp.outputs[0])
vm=q.a('ShaderNodeMix',data_type='VECTOR');q.put(vm.inputs[0],pud);q.put(vm.inputs[4],b1.outputs[0]);q.put(vm.inputs[5],b2.outputs[0]);q.put(P['Normal'],vm.outputs[1]);q.put(P['Base Color'],c);q.put(P['Roughness'],rr)
em('大灯面').default_value=60;em('尾灯').default_value=16;em('刹车灯').default_value=26

with bpy.data.libraries.load(K.CL+'/sets/canal_st.blend',link=False) as(f,t):
    t.collections=[c for c in('楼','路灯','灯_街灯','霓虹','灯_霓虹','灯_招牌','红绿灯','路面','蒸汽烟囱','蒸汽') if c in f.collections]
OUT=empty('街',(0,YE-64.0,zr(YE)-.03))
for c in t.collections:
    S.collection.children.link(c)
    for o in c.all_objects:
        if o.parent is None:o.parent=OUT
for n in('近段路面','拱门光','拱门光.001'):
    if n in O:K.vis(O[n],False)
for o in O:
    if o.name.startswith('路缘'):K.vis(o,False)

def mat(n,col,rough=.8,e=None):
    m=bpy.data.materials.new(n);m.use_nodes=True;p=m.node_tree.nodes['Principled BSDF'];p.inputs['Base Color'].default_value=(*col,1);p.inputs['Roughness'].default_value=rough
    if e:p.inputs['Emission Color'].default_value=(*col,1);p.inputs['Emission Strength'].default_value=e
    return m
def noisy(m,sc=3,bump=.3,d=.02):
    nt=m.node_tree;p=nt.nodes['Principled BSDF'];nz=nt.nodes.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=sc;nz.inputs['Detail'].default_value=8;tc=nt.nodes.new('ShaderNodeTexCoord');bp=nt.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=bump;bp.inputs['Distance'].default_value=d
    nt.links.new(tc.outputs['Object'],nz.inputs['Vector']);nt.links.new(nz.outputs[0],bp.inputs['Height']);nt.links.new(bp.outputs[0],p.inputs['Normal'])
    mx=nt.nodes.new('ShaderNodeMix');mx.data_type='RGBA';c=p.inputs['Base Color'].default_value[:];mx.inputs[6].default_value=[x*.45 for x in c[:3]]+[1];mx.inputs[7].default_value=c;nt.links.new(nz.outputs[0],mx.inputs[0]);nt.links.new(mx.outputs[2],p.inputs['Base Color']);return m
with bpy.data.libraries.load(K.CL+'/sets/sc08_01_tex.blend',link=False) as(f,t):t.images=[x for x in f.images if x.startswith('T01_')]
IM=lambda n:bpy.data.images['T01_'+n]
def scan(name,tex,sc,disp=.02,wet=0,tint=(1,1,1),dark=1.):
    m=bpy.data.materials.new(name);m.use_nodes=True;q=NT(m);P=q.n['Principled BSDF'].inputs;v=q.pos((1/sc,)*3)
    def T_(k):
        o=q.a('ShaderNodeTexImage',image=IM(f'{tex}_{k}'),projection='BOX',projection_blend=.25);q.t.links.new(v,o.inputs[0]);return o.outputs[0]
    return m,q,P,T_
m,q,P,T_=scan('洞口混凝土','concrete_wall_008',2.4);CON=m
z=q.a('ShaderNodeSeparateXYZ');q.t.links.new(q.pos(),z.inputs[0]);zl=q.m('SUBTRACT',z.outputs[2],zr(YE));st=q.noise(1.,7,.66,q.pos((4.2,4.2,.14)));st2=q.noise(1.,6,.6,q.pos((11,11,.30)));big=q.noise(.8,6,.6,dist=.6)
c=q.mix(1.,T_('Diffuse'),(.15,.135,.115,1));c.node.blend_type='MULTIPLY'
wet=q.m('MAXIMUM',q.ss(st,.50,.60),q.ss(q.m('ADD',zl,q.m('MULTIPLY',big,1.4)),1.35,.85));alk=q.m('MULTIPLY',q.ss(st2,.60,.70),q.ss(big,.48,.60));seam=q.m('LESS_THAN',q.m('PINGPONG',q.m('ADD',zl,.2),.61),.009)
c=q.mix(q.m('MULTIPLY',wet,.72),c,(.010,.009,.007,1));c=q.mix(q.m('MULTIPLY',alk,.5),c,(.17,.165,.15,1));c=q.mix(q.m('MULTIPLY',seam,.8),c,(.006,.005,.004,1));q.put(P['Base Color'],c)
q.put(P['Roughness'],q.m('SUBTRACT',T_('Rough'),q.m('MULTIPLY',wet,.50),cl=True));b=q.a('ShaderNodeBump');b.inputs['Strength'].default_value=.9;b.inputs['Distance'].default_value=.02;q.put(b.inputs['Height'],q.m('SUBTRACT',q.m('ADD',T_('Displacement'),q.m('MULTIPLY',big,.8)),seam));q.put(P['Normal'],b.outputs[0])
m,q,P,T_=scan('吹雪','snow_02',1.3);SNOW=m
dn=q.noise(2.2,8,.66);c=q.mix(1.,T_('Diffuse'),(.74,.76,.80,1));c.node.blend_type='MULTIPLY';c=q.mix(q.m('MULTIPLY',q.ss(dn,.46,.66),.75),c,(.10,.085,.065,1));q.put(P['Base Color'],c);q.put(P['Roughness'],T_('Rough'));P['Subsurface Weight'].default_value=.12;P['Subsurface Radius'].default_value=(.02,.025,.03)
b=q.a('ShaderNodeBump');b.inputs['Strength'].default_value=1.;b.inputs['Distance'].default_value=.03;q.put(b.inputs['Height'],q.m('ADD',T_('Displacement'),q.m('MULTIPLY',dn,.6)));q.put(P['Normal'],b.outputs[0])
def box(n,mn,mx,m,parent=None):
    v=[(x,y,z) for x in(mn[0],mx[0]) for y in(mn[1],mx[1]) for z in(mn[2],mx[2])];me=bpy.data.meshes.new(n);me.from_pydata(v,[],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]);me.materials.append(m)
    o=link(O.new(n,me),parent);md=o.modifiers.new('b','BEVEL');md.width=.04;md.segments=2;return o
z0=zr(YE)
def drift(n,x0,x1,y0,y1,hf,nx=26,ny=220,seed=0):
    v=[];fc=[]
    for i in range(nx):
        for j in range(ny):
            u=i/(nx-1);y=y0+(y1-y0)*j/(ny-1);w=.72+.5*noise.fractal(Vector((y*.7,seed,0)),1,2,5)+.18*noise.fractal(Vector((y*4,seed,3)),1,2,4);x=x0+(x1-x0)*u*max(.25,w);a=hf*(1-u)**1.6*max(.25,.8+.7*noise.noise(Vector((y*.45,seed,9))))
            h=a+(.030*noise.fractal(Vector((x*5,y*5,seed)),1,2,5)+.02*noise.fractal(Vector((x*17,y*17,seed)),1,2,4))*(1-u*.6)-.035*u;v.append((x,y,zr(y)-.01+h))
    for i in range(nx-1):
        for j in range(ny-1):a=i*ny+j;fc.append((a,a+1,a+ny+1,a+ny))
    me=bpy.data.meshes.new(n);me.from_pydata(v,[],fc);me.materials.append(SNOW);me.polygons.foreach_set('use_smooth',[True]*len(fc));return link(O.new(n,me))
def wall(n,mn,mx,m):
    o=box(n,mn,mx,m);o.modifiers.clear();bm=bmesh.new();bm.from_mesh(o.data)
    for ax in range(3):
        for k in range(1,int((mx[ax]-mn[ax])/.18)):
            bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=[mn[a]+(k*.18 if a==ax else 0) for a in range(3)],plane_no=[a==ax for a in range(3)])
    for v in bm.verts:
        e=sum(min(v.co[a]-mn[a],mx[a]-v.co[a])<.001 for a in range(3));p=v.co*3.1;d=.016*noise.fractal(p,1,2,4);cx_=Vector([(mn[a]+mx[a])/2 for a in range(3)])
        v.co+=(cx_-v.co).normalized()*(d+(.035*max(0,noise.noise(v.co*4.3)) if e>1 else 0))
    bm.to_mesh(o.data);bm.free();o.data.polygons.foreach_set('use_smooth',[True]*len(o.data.polygons));return o
for sx in(() if TU else (-1,1)):
    xi=3.55 if sx<0 else 4.25
    for i in range(3):
        y=YE-.45-i*4.2;h=4.4-i*1.35;a,b_=sorted((sx*xi,sx*(xi+.5)));wall('引道墙',(a,y-4.15,z0-.4),(b_,y,z0+h),CON);o=drift('墙顶雪',sx*(xi-.06),sx*(xi+.60),y-4.15,y,.13,14,90,i+sx);o.location.z=z0+h-zr(y)+.02
    drift('墙脚雪',sx*(xi+.02),sx*(xi-(.62 if sx<0 else 1.25)),YE-.35,YE-13.5,.34 if sx<0 else .55,seed=4+sx)
if not TU:wall('洞口石框_上',(-4.6,YE-.55,z0+4.15),(5.3,YE+.05,z0+6.2),CON);wall('洞口石框_左',(-4.6,YE-.55,z0-.3),(-3.45,YE+.02,z0+4.3),CON);wall('洞口石框_右',(4.12,YE-.55,z0-.3),(5.3,YE+.02,z0+4.3),CON)
ORG=(1,.47,.13)
K.light('洞口钠灯','SPOT',(-.4,YE-22,z0+8.4),7000,ORG,.10,look=(-1.9,YE-5,z0),spot_size=1.9,spot_blend=.9)
K.light('洞口钠灯远','SPOT',(-6.3,YE-46,z0+9),6000,ORG,.2,look=(-1,YE-36,z0),spot_size=2.2,spot_blend=.8)
bpy.context.view_layer.update()
for o in OUT.children_recursive:
    if o.type=='LIGHT':o.data.energy*=(.10 if (o.matrix_world.translation.y>YE-30) else .35) if o.name.startswith('街灯') else .12
done=set()
for o in OUT.children_recursive:
    if o.type!='MESH':continue
    for m in o.data.materials:
        if not m or m in done or not m.node_tree:continue
        done.add(m);k_=.55 if '街灯' in o.name or '路灯' in o.name else .20
        for n_ in m.node_tree.nodes:
            i_=n_.inputs.get('Strength') if n_.type=='EMISSION' else n_.inputs.get('Emission Strength') if n_.type=='BSDF_PRINCIPLED' else None
            if i_ is None:continue
            if i_.is_linked:q=NT(m);src=i_.links[0].from_socket;q.put(i_,q.m('MULTIPLY',src,k_))
            else:i_.default_value*=k_
        if '路面' in o.name or '人行道' in o.name or '横街' in o.name:
            p_=next((x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED'),None)
            if p_ and p_.inputs['Roughness'].is_linked:
                q=NT(m);src=p_.inputs['Roughness'].links[0].from_socket;wp=q.ss(q.noise(.7,5,.6,q.pos((1.3,.5,1))),.50,.56);q.put(p_.inputs['Roughness'],q.m('ADD',q.m('MULTIPLY',src,wp),q.m('MULTIPLY',q.m('SUBTRACT',1.,wp),.62)))

def Yh(t):return 3.4-9.02*t+.22*math.sin(t*.8)
def drive(o,Yf,x,frames=F,sway=.03,seed=0):
    o.animation_data_clear();o.rotation_mode='XYZ'
    for f in frames:
        t=sec(f);y=Yf(t);o.location=(x+sway*noise.noise(Vector((t*.35,seed,0)))*2,y,zr(y-1.4)*.5+zr(y+1.4)*.5+.004*noise.noise(Vector((t*3,seed,5))));o.rotation_euler=(math.atan(slope(y))+.003*noise.noise(Vector((t*2.2,seed,9))),0,0)
        o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_euler',frame=f)
    K.fix(o)
R=K.hearse();B=K.body(tail=1,head=1,salt=.8,wet=1,tint=.15);CAR=B['HEARSE_ROOT'];drive(R,Yh,-1.6,seed=1)
drive(O['前车'],lambda t:Yh(t)-26-.5*t,-1.6,seed=2);drive(O['前车2'],lambda t:Yh(t)-58-.6*t,-1.6,seed=3)
drive(O['左前'],lambda t:22-6.6*t,1.75,seed=4);drive(O['左前2'],lambda t:Yh(t)-40-.8*t,1.7,seed=5)
for n in('WHEEL_FL','WHEEL_FR','WHEEL_RL','WHEEL_RR'):
    w=B[n];w.rotation_mode='XYZ';x0=w.rotation_euler.x
    for f in F:w.rotation_euler.x=x0+(Yh(sec(f))-Yh(0))/.3815;w.keyframe_insert('rotation_euler',index=0,frame=f)
    K.fix(w)
K.state(curtain='留缝',phone='无',roses='FULL');K.lamps(后厢顶灯=.35,屏幕仪表=1)
for nm_ in('LID_HEAD_TUFT','LID_FOOT_TUFT','LID_HEAD_BUTTONS','LID_FOOT_BUTTONS'):K.vis(O.get(nm_),False)
K.hide_col('CASKET_INTERIOR','CASKET_MATTRESS','CASKET_FALSE_BOTTOM','CASKET_WATERDROPS','CASKET_THROW','ROSES_TILTED','iPhone','纸杯','车钥匙','PHOTO_FRAME','玻璃雾气','杯架','副仪表台','空调面板','中控台','滚轮','地板')
for f,v in((1,0),(158,0),(160,1),(188,1),(191,0),(330,0),(332,1),(352,1),(354,0)):CAR['brake']=float(v);CAR.keyframe_insert('["brake"]',frame=f)
K.fix(CAR)
for i,x in enumerate((-.72,.72)):
    K.light(f'灵车大灯{i}','SPOT',(x,-2.45,.72),420,(1,.93,.82),.06,look=(x*1.3,-14,.0),parent=R,spot_size=1.0,spot_blend=.7)
    K.light(f'灵车尾光{i}','AREA',(x,3.80,1.12),34,(1,.025,.008),.18,look=(x,8,.1),parent=R).visible_camera=False

def puffmat():
    m=bpy.data.materials.new('排气白雾');m.use_nodes=True;nt=m.node_tree;n=nt.nodes;L=nt.links;n.clear()
    out=n.new('ShaderNodeOutputMaterial');mx=n.new('ShaderNodeMixShader');tr=n.new('ShaderNodeBsdfTransparent');df=n.new('ShaderNodeBsdfDiffuse');tl=n.new('ShaderNodeBsdfTranslucent');ad=n.new('ShaderNodeMixShader');df.inputs[0].default_value=tl.inputs[0].default_value=(.9,.92,.95,1)
    tc=n.new('ShaderNodeTexCoord');oi=n.new('ShaderNodeObjectInfo');gr=n.new('ShaderNodeTexGradient');gr.gradient_type='SPHERICAL';nz=n.new('ShaderNodeTexNoise');nz.noise_dimensions='4D';nz.inputs['Scale'].default_value=1.7;nz.inputs['Detail'].default_value=5
    w=nz.inputs['W'];w.default_value=0;w.keyframe_insert('default_value',frame=1);w.default_value=14;w.keyframe_insert('default_value',frame=N)
    va=n.new('ShaderNodeVectorMath');va.operation='ADD';L.new(tc.outputs['Object'],va.inputs[0]);L.new(oi.outputs['Random'],va.inputs[1]);L.new(va.outputs[0],nz.inputs['Vector']);L.new(tc.outputs['Object'],gr.inputs[0])
    mr=n.new('ShaderNodeMapRange');mr.inputs[1].default_value=.44;mr.inputs[2].default_value=.86;nz.inputs['Roughness'].default_value=.68;nz.inputs['Distortion'].default_value=.7;L.new(nz.outputs[0],mr.inputs[0])
    m1=n.new('ShaderNodeMath');m1.operation='MULTIPLY';L.new(mr.outputs[0],m1.inputs[0]);gp=n.new('ShaderNodeMath');gp.operation='POWER';gp.inputs[1].default_value=1.7;L.new(gr.outputs[1],gp.inputs[0]);L.new(gp.outputs[0],m1.inputs[1]);m2=n.new('ShaderNodeMath');m2.operation='MULTIPLY';L.new(m1.outputs[0],m2.inputs[0]);L.new(oi.outputs['Alpha'],m2.inputs[1])
    L.new(df.outputs[0],ad.inputs[1]);L.new(tl.outputs[0],ad.inputs[2]);L.new(m2.outputs[0],mx.inputs[0]);L.new(tr.outputs[0],mx.inputs[1]);L.new(ad.outputs[0],mx.inputs[2]);L.new(mx.outputs[0],out.inputs[0]);K.fix(nt);return m
PM=puffmat();me=bpy.data.meshes.new('puff');me.from_pydata([(-1,0,-1),(1,0,-1),(1,0,1),(-1,0,1)],[],[(0,1,2,3)]);me.materials.append(PM)
for i in range(16):
    o=link(O.new(f'排气{i}',me));o.visible_shadow=False;per=48;f0=1+i*3
    for c in range(-1,N//per+1):
        s0=f0+c*per
        if s0>N or s0+per<1:continue
        r=random.Random(i*100+c);y0=Yh(sec(s0))+3.95;x0=-1.6+(.55 if i%2 else -.55)
        for k,(u,sc,a) in enumerate(((0,.10,.0),(.12,.2,.75),(.5,.5,.4),(.97,.85,0))):
            f=s0+u*per;y=y0-u*1.6*2.0;o.location=(x0+r.uniform(-.25,.25)*u,y,zr(y)+.28+.45*u+sc*.3);o.scale=(sc,sc,sc);o.color=(1,1,1,a);o.rotation_euler=(0,r.uniform(-3,3)+u,0)
            for p in('location','scale','color','rotation_euler'):o.keyframe_insert(p,frame=f)
    K.fix(o)
    for cu in K.curves(o):
        for k in cu.keyframe_points:
            if abs(((k.co.x-f0)%per)-.97*per)<.01:k.interpolation='CONSTANT'

if TU:
    SPR=TU.spray(R,-8,N+12,1.,speed=9.)
for sd in(() if TU else (-1,1)):
    for i in range(24):
        o=link(O.new(f'水雾{sd}{i}',me),R);o.visible_shadow=False;per=12;r=random.Random(700+i+sd*50);f0=1+(i*per/24)
        c=-1
        while f0+c*per<N:
            s0=f0+c*per;c+=1
            if s0+per<1:continue
            x0=sd*(.80+r.uniform(-.12,.12));rr_=r.uniform(-.5,.5)+r.choice((0,3.14))
            for u,y,z,sc,a in((0,3.05,.08,.12,0),(.12,3.5,.13,.26,.26),(.45,4.7,.24,.52,.13),(.96,7.2,.45,.95,0)):
                if sd<0 and 283<s0<350:y=3.05+(y-3.05)*.40;a*=.55
                f=s0+u*per;o.location=(x0+sd*.15*u*r.uniform(-.3,1),y,z*r.uniform(.8,1.2));o.scale=(sc*r.uniform(.9,1.5),sc,sc*r.uniform(.45,.8));o.color=(1,1,1,a);o.rotation_euler=(0,rr_+u*.6,0)
                for p in('location','scale','color','rotation_euler'):o.keyframe_insert(p,frame=f)
        K.fix(o)
        for cu in K.curves(o):
            for k in cu.keyframe_points:
                if abs(((k.co.x-f0)%per)-.96*per)<.01:k.interpolation='CONSTANT'
dv=[];df_=[];r=random.Random(77)
for i in range(900):
    u=r.random();sd=r.choice((-1,1));c=Vector((sd*(.82+r.gauss(0,.10+.10*u)),3.1+u*3.4,.06+r.random()**2*(.25+.75*u)));s_=r.uniform(.0012,.0038);j=len(dv);dv+=[c+Vector(p)*s_ for p in((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1))];df_+=[(j+a,j+b,j+c_) for a,b,c_ in((0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5))]
dm=bpy.data.meshes.new('水珠');dm.from_pydata(dv,[],df_);WM=mat('水珠',(.9,.9,.9),.05);dm.materials.append(WM);wo=link(O.new('甩水珠',dm),R)
for f in F:
    u=(f*.5)%1;wo.location=(0,0,.0);wo.rotation_euler=(0,0,0);wo.scale=(1,1,1+.25*noise.noise(Vector((f*.9,1,1))));wo.location.y=.34*(f%5)-.7;wo.keyframe_insert('location',frame=f);wo.keyframe_insert('scale',frame=f)
if TU:K.vis(wo,False)
K.fix(wo,'LINEAR')
for cu in K.curves(wo):
    for k in cu.keyframe_points:
        if round(k.co.x)%5==4:k.interpolation='CONSTANT'

import road as RD
RD.lay(x=(-8.4,8.4),y=(YE-26,YE-.5),datum=zr(YE)-.03,tracks=[RD.wheel_track([(-1.6,Yh(i/10),0) for i in range(100,141)],x,y,w=.245,frames=[1+i*3 for i in range(100,141)]) for x,y in((-.83,-1.36),(.83,-1.36),(-.83,2.84),(.83,2.84))],lanes=(-1.6,1.75),kerbs=((-8.4,-1),(8.4,1)),fine=[(-2.4,YE-4,3.0)],bury='坚尼街路面',fresh=.35)

door=B['GLASS_REAR'];tint=bpy.data.materials.new('后窗玻璃');tint.use_nodes=True
for sl in door.material_slots:sl.material=tint
def fftn(h,w,beta,seed,ax=1.,ay=1.):
    g=np.random.default_rng(seed);f=np.fft.rfft2(g.standard_normal((h,w)));ky=np.fft.fftfreq(h)[:,None]*h*ay;kx=np.fft.rfftfreq(w)[None]*w*ax*h/w;k=np.sqrt(kx*kx+ky*ky);k[0,0]=1e9;a=np.fft.irfft2(f*k**(-beta/2),(h,w));a-=a.min();a/=a.max();r_=np.argsort(np.argsort(a.ravel()[::7]));lo,hi=np.percentile(a,(2,98));return np.clip((a-lo)/(hi-lo),0,1)
GH,GW=768,2560;yy,xx=np.mgrid[0:GH,0:GW].astype('f');X=(xx/GW-.5)*1.44;Z=yy/GH*.44
sst=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
film=.20+.60*sst(fftn(GH,GW,2.6,1),.35,.9)*(.35+.65*sst(Z,.30,.02))+.35*sst(Z,.10,.0)+.25*sst(np.abs(X),.50,.70)
film*=.55+.45*fftn(GH,GW,1.3,2);streak=fftn(GH,GW,2.0,3,ax=.05,ay=1.);film*=.45+.75*sst(streak,.35,.75)
film+=.35*(fftn(GH,GW,.6,4)>.93)*fftn(GH,GW,2.2,5)
hgt=np.zeros((GH,GW),'f');rg=np.random.default_rng(6)
def blob(cx_,cz,rx,rz,ang):
    c_,s_=math.cos(ang),math.sin(ang);u=(X-cx_)*c_+(Z-cz)*s_;v=-(X-cx_)*s_+(Z-cz)*c_;return np.sqrt((u/rx)**2+(v/rz)**2)
SK=fftn(GH,GW,1.1,9)
PADS=[(-.026,-.006,.0150,.030,.38,.75),(.025,-.012,.0135,.031,-.12,.85),(-.004,-.034,.022,.010,0,.45),(-.026,.030,.0105,.0085,.2,.8),(-.006,.036,.0105,.0085,0,.85),(.014,.034,.0100,.0085,-.1,.8),(.031,.026,.0090,.0080,-.3,.7),(-.054,.012,.0085,.0135,.80,.7),(-.070,.030,.0090,.0150,.70,1.)]
for bx,bz,ang,ln in((-.029,.047,.16,.92),(-.008,.054,.03,1.05),(.014,.052,-.08,1.),(.035,.041,-.24,.78)):
    for a_,hl,rx,kk in((.010,.0085,.0070,.55),(.031,.0080,.0068,.65),(.053,.0110,.0076,1.)):PADS.append((bx-math.sin(ang)*a_*ln,bz+math.cos(ang)*a_*ln,rx,hl*ln,ang,kk))
def hand(cx_,cz,a0,mir,drag):
    global film
    for dx,dz,rx,rz,a_,kk in PADS:
        dx*=mir;a_*=mir;c_,s_=math.cos(a0),math.sin(a0);x_=cx_+dx*c_-dz*s_;z_=cz+dx*s_+dz*c_
        for k in range(5):
            d=blob(x_+.002*k*drag,z_-.006*k*drag,rx,rz,a_+a0)+.35*(SK-.5);m=sst(d,1.10,.62)*(1-.19*k)*kk*(.55+.45*SK);film=film*(1-.85*m)+.16*np.exp(-((d-1.08)/.12)**2)*(k==0)*SK*kk
hand(-.34,.165,.16,1,1.0);hand(.36,.200,-.26,-1,.6)
for i in range(1500):
    cx_,cz=rg.uniform(-.70,.70),rg.uniform(.0,.43);rd=.0011+.0045*rg.random()**5;px=int((cx_/1.44+.5)*GW);pz=int(cz/.44*GH);w_=int(rd*2.2/.44*GH)+2;a,b_=max(0,pz-w_),min(GH,pz+w_);c_,d_=max(0,px-w_),min(GW,px+w_)
    if b_<=a or d_<=c_:continue
    q_=np.clip(1-((X[a:b_,c_:d_]-cx_)**2+((Z[a:b_,c_:d_]-cz)*rg.uniform(.75,1))**2)/rd**2,0,1);hgt[a:b_,c_:d_]=np.maximum(hgt[a:b_,c_:d_],np.sqrt(q_)*rd/.0055);film[a:b_,c_:d_]*=1-.9*(q_>0)
for i in range(26):
    cx_=rg.uniform(-.66,.66);z1=rg.uniform(.12,.42);z0_=rg.uniform(0,z1*.6);wv_=cx_+.006*np.cumsum(rg.standard_normal(GH))/18;wd_=rg.uniform(.0012,.0028);m=np.exp(-((X-wv_[:,None])/wd_)**2)*(Z<z1)*(Z>z0_);film*=1-.85*m;film+=.18*np.exp(-((np.abs(X-wv_[:,None])-wd_*2.0)/.0008)**2)*(Z<z1)*(Z>z0_);hd=blob(wv_[int(z0_/.44*GH)],z0_,.0030,.0042,0);hgt=np.maximum(hgt,np.sqrt(np.clip(1-hd*hd,0,1))*.75)
im=bpy.data.images.new('后窗脏',GW,GH,float_buffer=True,is_data=True);px=np.zeros((GH,GW,4),'f');px[...,0]=np.clip(film,0,.92);px[...,1]=hgt;px[...,2]=hgt>.02;px[...,3]=1;im.pixels.foreach_set(px.ravel());im.pack()
tint.node_tree.nodes.clear();q=NT(tint);tc=q.a('ShaderNodeTexCoord');GO=empty('后窗坐标',(0,0,0),R);tc.object=GO;mp=q.a('ShaderNodeMapping',vector_type='POINT');q.t.links.new(tc.outputs['Object'],mp.inputs[0]);mp.inputs['Location'].default_value=(.5,-1.27/.44,0);sx=q.a('ShaderNodeSeparateXYZ');q.t.links.new(tc.outputs['Object'],sx.inputs[0]);cb=q.a('ShaderNodeCombineXYZ');q.put(cb.inputs[0],q.m('ADD',q.m('DIVIDE',sx.outputs[0],1.44),.5));q.put(cb.inputs[1],q.m('DIVIDE',q.m('SUBTRACT',sx.outputs[2],1.27),.44))
ti=q.a('ShaderNodeTexImage',image=im,extension='EXTEND');q.t.links.new(cb.outputs[0],ti.inputs[0]);cs=q.a('ShaderNodeSeparateColor');q.t.links.new(ti.outputs[0],cs.inputs[0]);fm,hg,dr=cs.outputs[0],cs.outputs[1],cs.outputs[2]
bu=q.a('ShaderNodeBump');bu.inputs['Strength'].default_value=1.;bu.inputs['Distance'].default_value=.005;q.put(bu.inputs['Height'],hg);wb=q.a('ShaderNodeBump');wb.inputs['Strength'].default_value=.02;q.put(wb.inputs['Height'],q.noise(3.,2,.5,tc.outputs['Object']));q.put(bu.inputs['Normal'],wb.outputs[0])
tr=q.a('ShaderNodeBsdfTransparent');tr.inputs[0].default_value=(.60,.63,.62,1);rf=q.a('ShaderNodeBsdfRefraction');rf.inputs['Color'].default_value=(.85,.88,.88,1);rf.inputs['Roughness'].default_value=.02;rf.inputs['IOR'].default_value=1.33;q.put(rf.inputs['Normal'],bu.outputs[0])
di=q.a('ShaderNodeBsdfDiffuse');di.inputs[0].default_value=(.42,.41,.38,1);tl=q.a('ShaderNodeBsdfTranslucent');tl.inputs[0].default_value=(.42,.41,.38,1);md=q.a('ShaderNodeMixShader');md.inputs[0].default_value=.5;q.put(md.inputs[1],di.outputs[0]);q.put(md.inputs[2],tl.outputs[0])
m1=q.a('ShaderNodeMixShader');q.put(m1.inputs[0],q.m('MULTIPLY',dr,.8));q.put(m1.inputs[1],tr.outputs[0]);q.put(m1.inputs[2],rf.outputs[0]);m2=q.a('ShaderNodeMixShader');q.put(m2.inputs[0],q.m('MULTIPLY',fm,.88));q.put(m2.inputs[1],m1.outputs[0]);q.put(m2.inputs[2],md.outputs[0])
gl=q.a('ShaderNodeBsdfGlossy');q.put(gl.inputs['Roughness'],q.m('ADD',.03,q.m('MULTIPLY',fm,.35)));q.put(gl.inputs['Normal'],bu.outputs[0]);fr=q.a('ShaderNodeFresnel');fr.inputs[0].default_value=1.42;q.put(fr.inputs['Normal'],bu.outputs[0]);m3=q.a('ShaderNodeMixShader');q.put(m3.inputs[0],fr.outputs[0]);q.put(m3.inputs[1],m2.outputs[0]);q.put(m3.inputs[2],gl.outputs[0]);q.t.links.new(m3.outputs[0],q.a('ShaderNodeOutputMaterial').inputs[0])
for n_,d_ in(('圣卡_摆',(.10,0,.20)),('ROSES_FULL_ROOT',(0,0,-.05))):
    if n_ in O:O[n_].location+=Vector(d_)
    elif not(n_=='ROSES_FULL_ROOT' and 'ROSES_ROOT' in O):print('缺',n_)

bpy.context.view_layer.update()
for o in [o for n_ in('ROSES_FULL','HERO_roses') if n_ in C for o in C[n_].all_objects]:
    if o.type!='MESH' or o.name.startswith(('TRAY','STEMS')):continue
    if o.name.startswith('ROSE'):
        q=o.rotation_euler.copy() if o.rotation_mode!='QUATERNION' else o.rotation_quaternion.to_euler();o.rotation_mode='XYZ';sd=R0.random()*90
        for f in range(1,N+3,3):
            t=sec(f);o.rotation_euler=(q.x+.045*noise.noise(Vector((t*3.1,sd,0))),q.y+.045*noise.noise(Vector((t*2.7,sd,3))),q.z+.02*noise.noise(Vector((t*2,sd,6))));o.keyframe_insert('rotation_euler',frame=f)
for nme,ax,am,w in(('圣卡_摆',0,.20,3.9),('圣卡_摆',1,.13,4.6),('圣卡_转',2,.55,1.9)):
    if nme not in O:continue
    o=O[nme];o.rotation_mode='XYZ';b0=o.rotation_euler[ax]
    for f in range(1,N+2,2):
        t=sec(f);o.rotation_euler[ax]=b0+am*math.sin(t*w+ax)*(.7+.3*math.sin(t*.9));o.keyframe_insert('rotation_euler',index=ax,frame=f)

WARM=(1,.56,.22)
K.light('前排暖光','AREA',(.12,-.62,1.12),6,WARM,.35,look=(.05,.5,1.45),parent=R).visible_camera=False
K.light('前排暖顶','POINT',(.0,-.12,1.50),2.0,WARM,.05,parent=R).visible_camera=False
kl=K.light('帘缝漏光','AREA',(0,.66,1.50),3.4,(1,.60,.26),.15,look=(0,2.6,1.47),parent=R,shape='RECTANGLE',size_y=.42);kl.visible_camera=False
K.light('帘顶漏光','AREA',(.0,.70,1.755),1.1,(1,.60,.26),.9,look=(0,2.5,1.5),parent=R,shape='RECTANGLE',size_y=.03).visible_camera=False
K.light('后厢弱光','AREA',(0,2.3,1.77),.35,(1,.74,.46),.7,look=(0,2.45,1.2),parent=R).visible_camera=False
K.light('棺头弱光','AREA',(-.50,3.36,1.27),.9,(1,.66,.34),.10,look=(.12,3.08,.98),parent=R).visible_camera=False
sw=K.light('灯影','AREA',(0,2,1.6),0,(.82,1,.86),.16,look=(0,2,1.2),parent=R,shape='RECTANGLE',size_y=1.1);sw.visible_camera=False;sw.visible_glossy=False;sw.rotation_mode='XYZ'
IDX=[(i,s_) for i in range(-19,17) for s_ in(-1,1) if lamp_on(i,s_)]
for f in F:
    yh=Yh(sec(f));i,s_=min(IDX,key=lambda a:abs(a[0]*5.08-(yh+2.2)));dy=i*5.08-(yh+2.2);k=max(0,1-abs(dy)/4.6);wm=(i*.618)%1<.38;p=Vector((s_*.56,2.2+dy*.30,1.72));sw.location=p;sw.rotation_euler=(Vector((-.05*s_,2.35+dy*.12,1.25))-p).to_track_quat('-Z','Y').to_euler();sw.data.energy=9*k*k*(3-2*k);sw.data.color=(1,.74,.40) if wm else (.80,1,.86)
    for o_,a_ in((sw,'location'),(sw,'rotation_euler'),(sw.data,'energy'),(sw.data,'color')):o_.keyframe_insert(a_,frame=f)
K.fix(sw);K.fix(sw.data)
gz=K.light('玻璃擦光','AREA',(1,5.4,2.4),0,(.85,1,.88),.12,parent=R,shape='RECTANGLE',size_y=1.1);gz.visible_camera=False;gz.visible_glossy=False;gz.rotation_mode='XYZ'
for f in F:
    yh=Yh(sec(f));i,s_=min(IDX,key=lambda a:abs(a[0]*5.08-(yh+5.3)));dy=i*5.08-(yh+5.3);k=max(0,1-abs(dy)/3.6);p=Vector((s_*2.3,4.7+dy*.5,2.7));gz.location=p;gz.rotation_euler=(Vector((0,3.65,1.47))-p).to_track_quat('-Z','Y').to_euler();gz.data.energy=2.5+26*k*k*(3-2*k);gz.data.color=(1,.76,.44) if (i*.618)%1<.38 else (.82,1,.88)
    for o_,a_ in((gz,'location'),(gz,'rotation_euler'),(gz.data,'energy'),(gz.data,'color')):o_.keyframe_insert(a_,frame=f)
K.fix(gz);K.fix(gz.data)

PT=bpy.data.materials.new('花瓣');PT.use_nodes=True;I=PT.node_tree.nodes['Principled BSDF'].inputs;I['Base Color'].default_value=(.82,.78,.68,1);I['Roughness'].default_value=.55;I['Subsurface Weight'].default_value=.35;I['Subsurface Radius'].default_value=(.01,.008,.005)
def petal(sz,sd):
    r=random.Random(sd);v=[];fc=[];nu,nv=9,8
    for i in range(nu):
        for j in range(nv):
            u=i/(nu-1);w=(j/(nv-1)-.5)*2;wd=math.sin(math.pi*min(1,.12+u*.80))**.75;v.append((w*wd*.5*sz,(u-.5)*sz*1.05-.07*sz*abs(w)**2*(u>.9),(.16*w*w+.10*(u-.5)**2+.03*math.sin(w*4+sd))*sz))
    for i in range(nu-1):
        for j in range(nv-1):a=i*nv+j;fc.append((a,a+1,a+nv+1,a+nv))
    me=bpy.data.meshes.new('花瓣');me.from_pydata(v,[],fc);me.materials.append(PT);me.polygons.foreach_set('use_smooth',[True]*len(fc));o=link(O.new('花瓣',me),R);md=o.modifiers.new('s','SOLIDIFY');md.thickness=.0006;return o
dg=bpy.context.evaluated_depsgraph_get();Di=door.matrix_world.inverted()@R.matrix_world
def onglass(x,z):
    a=Di@Vector((x,3.2,z));d=(Di.to_3x3()@Vector((0,1,0))).normalized();h,p,nn,_=door.ray_cast(a,d)
    if not h:return Vector((x,3.6,z)),Vector((0,1,.6)).normalized()
    p=Di.inverted()@p;nn=(Di.inverted().to_3x3()@nn).normalized();return p,(nn if nn.y>0 else -nn)
for i,(x,z,sz,sl) in enumerate(((-.40,1.52,.050,.0),(-.27,1.395,.055,.03),(.33,1.47,.052,.0),(.22,1.37,.046,0),(.47,1.40,.056,.0),(-.12,1.36,.050,0),(-.50,1.40,.047,0))):
    o=petal(sz,i);ro=R0.uniform(-3,3);o.rotation_mode='QUATERNION'
    for f in range(1,N+4,4):
        t=sec(f);p,nn=onglass(x,z-sl*min(1,max(0,(t-6.5)/3)));o.location=p-nn*.007;o.rotation_quaternion=nn.to_track_quat('Z','Y')@Euler((.10*noise.noise(Vector((t*3,i,1))),.10*noise.noise(Vector((t*3,i,5))),ro)).to_quaternion();o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_quaternion',frame=f)
    K.fix(o)

REL=[(0,10.8),(1.5,9.5),(3,8.1),(4.4,6.9),(5.5,5.95),(6.4,5.4),(7.3,5.05),(8.2,4.72),(8.9,4.52),(9.5,4.55),(10.0,4.95),(10.5,4.75),(11,3.8),(11.5,2.6),(12.2,1.5),(13,.55),(14,-.25)]
PX=[(0,-.10),(1.5,-.22),(3,-.42),(4.4,-.72),(5.5,-1.20),(6.4,-1.56),(7.3,-1.66),(8.2,-1.95),(8.9,-2.13),(9.5,-2.22),(10,-2.66),(10.45,-2.95),(11,-3.0),(11.6,-3.0),(12.4,-3.02),(14,-3.02)]
PH=[(0,.23),(1.5,.20),(3,.27),(4.4,.52),(5.5,1.08),(6.4,1.54),(7.2,1.65),(8.1,1.62),(8.9,1.61),(9.5,1.58),(10,1.10),(10.5,.52),(11.1,.45),(11.7,.62),(12.6,.98),(14,1.22)]
LENS=[(0,85),(3,82),(4.8,70),(6.3,50),(7.4,46),(8.2,47),(8.9,58),(9.5,58),(10.2,42),(11.0,38),(11.8,42),(13,50),(14,52)]
cy=lambda t:Yh(t)+SP(REL,t);cx=lambda t:SP(PX,t);ch=lambda t:SP(PH,t)
LK=[(0,(-.42,7,.74)),(1.5,(-.55,5.8,.80)),(3.0,(-.78,4.4,.92)),(4.4,(-1.02,3.2,1.06)),(5.5,(-1.38,2.3,1.32)),(6.4,(-1.58,1.8,1.42)),(7.3,(-1.62,1.6,1.42)),(8.2,(-1.70,2.6,1.35)),(8.9,(-1.64,3.9,1.46)),(9.5,(-1.66,4.0,1.47)),(10,(-2.42,4,1.0)),(10.45,(-2.78,5,.58)),(11.1,(-2.82,7,.74)),(11.8,(-2.62,9,1.15)),(12.8,(-2.25,11,1.45)),(14,(-2.1,12,1.55))]
FO=[(0,('R',(.62,3.7,.7))),(3.4,('R',(.68,3.6,.8))),(4.6,('R',(.62,3.55,1.2))),(5.8,('R',(.3,3.66,1.45))),(6.7,('R',(-.05,3.68,1.45))),(7.3,('R',(-.05,3.68,1.45))),(7.9,('R',(0,2.9,1.42))),(8.5,('R',(0,2.4,1.5))),(9.0,('R',(.05,.5,1.5))),(9.6,('R',(.05,.5,1.5))),(10.2,('R',(-.9,2.9,.4))),(10.9,('R',(-.95,1.9,.5))),(11.5,('R',(-1.,-.6,.8))),(12.4,('C',5.5)),(14,('C',6.5))]
def fpos(t):
    a=max((x for x in FO if x[0]<=t),key=lambda x:x[0]);b=next((x for x in FO if x[0]>t),a);u=0 if a is b else (t-a[0])/(b[0]-a[0]);u=u*u*(3-2*u);cam=Vector((cx(t),cy(t),zr(cy(t))+ch(t)))
    def D(v):
        if v[0]=='C':return v[1]
        p=v[1];w=Vector((-1.6+p[0],Yh(t)+p[1],zr(Yh(t)+p[1])+p[2]));return (w-cam).length
    return D(a[1])*(1-u)+D(b[1])*u
pos=[];look=[];foc=[];fst=[]
for i in range(0,113):
    t=i/8;y=cy(t);x,dy,h=SP([(a,Vector(b)) for a,b in LK],t);d=max(.3,fpos(t));l=SP(LENS,t);pos.append((t,(cx(t),y,zr(y)+ch(t))));look.append((t,(x,y-dy,zr(y-dy)+h)));foc.append((t,d));fst.append((t,max(1.8,min(11,.34*l*l/(50*d)))))
CAM=K.camera(N,pos,look,LENS,foc,fst,shake=.0055,rot=.16,seed=8,roll=[(0,.8),(2.5,-.7),(4.6,.5),(6.6,0),(9.2,0),(10.1,-2.2),(11.1,-1.0),(12.4,.4),(14,0)]);CAM.data.dof.aperture_ratio=1.33

SM=mat('雪片',(.93,.95,1),.65);I=SM.node_tree.nodes['Principled BSDF'].inputs;I['Subsurface Weight'].default_value=.0;I['Emission Color'].default_value=(1,.62,.30,1);I['Emission Strength'].default_value=.05
def flakes(name,n,box_,szf,seed,big=False):
    r=random.Random(seed);v=[];fc=[]
    for i in range(n):
        c=Vector([r.uniform(*box_[k]) for k in range(3)]);s=szf(r)
        for _ in range(r.choice((2,3,4)) if big else 1):
            q=Euler([r.uniform(0,6.3) for _ in range(3)]).to_matrix();o_=c+Vector([r.gauss(0,.45)*s for _ in range(3)]) if big else c;j=len(v);k=r.choice((5,6))
            v+=[o_+q@Vector((math.cos(a*6.283/k)*s*r.uniform(.55,1.1),math.sin(a*6.283/k)*s*r.uniform(.45,1.0),s*.22*r.uniform(-1,1))) for a in range(k)];fc.append(tuple(range(j,j+k)))
    me=bpy.data.meshes.new(name);me.from_pydata(v,[],fc);me.materials.append(SM);o=link(O.new(name,me));o.visible_shadow=False;return o
FS=288;r=random.Random(91)
def drive_snow(o,vel,wob,sd):
    o.rotation_mode='XYZ'
    for f,h in((1,True),(FS,False)):o.hide_render=h;o.keyframe_insert('hide_render',frame=f)
    for f in range(FS,N+3,3):
        t=sec(f)-10.6;o.location=(vel[0]*t+wob*noise.noise(Vector((t*.9,sd,0))),vel[1]*t+wob*.7*noise.noise(Vector((t*.8,sd,3))),vel[2]*t+wob*.6*noise.noise(Vector((t*1.1,sd,6))));o.keyframe_insert('location',frame=f)
    K.fix(o,'BEZIER')
    for c_ in K.curves(o):
        if c_.data_path=='hide_render':
            for k in c_.keyframe_points:k.interpolation='CONSTANT'
Y0=YE-1.0
for g in range(10):
    drive_snow(flakes(f'雪中{g}',900,((-6.5,5.5),(Y0-21,Y0),(z0-.2,z0+8.5)),lambda r:.0035*math.exp(r.gauss(0,.40)),900+g),(r.gauss(.5,.7),r.uniform(1.6,4.6),r.uniform(-1.9,-.8)),r.uniform(.2,.6),g)
for g in range(6):
    drive_snow(flakes(f'雪近{g}',170,((-4.6,.6),(Y0-14,Y0),(z0-.1,z0+3.6)),lambda r:.0068*math.exp(r.gauss(0,.38)),930+g,True),(r.gauss(.3,.8),r.uniform(1.5,5.2),r.uniform(-1.5,-.6)),r.uniform(.3,.8),30+g)
for g in range(6):
    drive_snow(flakes(f'雪远{g}',3600,((-11,11),(Y0-75,Y0-18),(z0-.2,z0+17)),lambda r:.0062*math.exp(r.gauss(0,.30)),950+g),(r.gauss(.6,.5),r.uniform(1.4,3.6),r.uniform(-1.7,-.9)),r.uniform(.3,.9),50+g)
for g in range(4):
    drive_snow(flakes(f'雪粉{g}',1500,((-3.4,4),(Y0-16,Y0+3),(z0+.02,z0+.16)),lambda r:.0018*math.exp(r.gauss(0,.35)),970+g),(r.uniform(1.0,2.2),r.uniform(2.5,5.5),r.uniform(-.02,.01)),.25,70+g)
for g in range(3):
    drive_snow(flakes(f'雪进洞{g}',420,((-3.3,3.9),(Y0-9,Y0+.5),(z0+.1,z0+3.9)),lambda r:.0036*math.exp(r.gauss(0,.4)),980+g),(r.gauss(.1,.4),r.uniform(3.4,5.6),r.uniform(-.8,-.2)),.5,80+g)

for f,v in((1,.55),(150,.55),(196,1.25),(288,1.25),(318,.55),(345,.55),(372,.7),(420,.8)):S.view_settings.exposure=v;S.keyframe_insert('view_settings.exposure',frame=f)

ICE=bpy.data.materials.new('冰_glass');ICE.use_nodes=True;I=ICE.node_tree.nodes['Principled BSDF'].inputs;I['Base Color'].default_value=(.80,.84,.82,1);I['Roughness'].default_value=.12;I['Transmission Weight'].default_value=.85;I['IOR'].default_value=1.31
r=random.Random(31);v=[];fc=[]
for y0 in(3,-14,-29,-47,-58,-72,-83,-93):
    sx=r.choice((-1,1));
    for i in range(r.randint(9,20)):
        y=y0+r.gauss(0,.7);x=(-3.33 if sx<0 else 4.02)-sx*r.uniform(.0,.05);zt=zr(y)+r.choice((3.62,3.60,1.02)) ;ln=r.uniform(.05,.55)*(.4 if zt<zr(y)+2 else 1);rd=.008+ln*.035;j=len(v);sg=7
        for k in range(sg):
            u=k/(sg-1);rr=rd*(1-u)**.8*(1+.25*math.sin(k*2.3+i))+.0012
            for a in range(7):v.append((x+math.cos(a*.898)*rr+.01*math.sin(k+i),y+math.sin(a*.898)*rr,zt-ln*u))
        for k in range(sg-1):
            for a in range(7):fc.append((j+k*7+a,j+k*7+(a+1)%7,j+k*7+7+(a+1)%7,j+k*7+7+a))
me=bpy.data.meshes.new('冰柱');me.from_pydata(v,[],fc);me.materials.append(ICE);me.polygons.foreach_set('use_smooth',[True]*len(fc));link(O.new('冰柱',me))
next(x for x in S.world.node_tree.nodes if x.type=='BACKGROUND').inputs[1].default_value=.5
LOOK.wear(1.0,skip=('花瓣','H_tail','排气','S16_white','rose','petal','隧道灯','灯面','尾灯','刹车'))
LOOK.haze(.007,box=((-3.45,YE+.1,zr(YE)-2.5),(4.15,12,6.6)));LOOK.haze(.0042,box=((-13,YE-95,zr(YE)-.5),(13,YE-.6,zr(YE)+16)),color=(.95,.95,1))
KITS={n_:K.kit(n_,parent=(R if n_=='tail' else None)) for n_ in('tail','tunnel','rose','lid')} if False else {}
K.T.finish(K.S.camera)
