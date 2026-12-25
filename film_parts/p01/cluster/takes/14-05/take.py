"""render script"""
import os,sys,math,random
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.join(HERE,'..','..','lib'))
import bpy
from mathutils import Vector,Matrix,Quaternion,Euler,noise
import s14 as Z,st139 as S,text3d as T,dress14 as DR,look,real14 as RL
O=bpy.data.objects;D=bpy.data;SC=bpy.context.scene;N=270;GRIP=88
cam=S.begin(N,.75,26);S.state(place=14,toyota='碎窗',amber=True,yukon=True,foil='whole',rear=0,snow=True)
S.hide('育空_弹孔');RL.real_ground()
GZ={(s,k):S.ground(-.2+s*.83,4.9-k*1.4,1.) if k<14 else None for s in(-1,1) for k in range(27)}
for q in GZ:
    if GZ[q] is None or GZ[q]>.2:GZ[q]=.058
def gz(s,y):
    u=max(0,min(25.99,(4.9-y)/1.4));k=int(u);return GZ[s,k]*(1-u+k)+GZ[s,k+1]*(u-k)
for n in('iPhone_屏_来电','iPhone_字_来电_电量','iPhone_屏_锁屏'):S.hide(n)
for o in O:
    if o.name.startswith(('屏_','纸巾团')):o.hide_render=o.hide_viewport=True
O['屏漏光_中控'].hide_render=True
for n in D.materials['N_中控屏'].node_tree.nodes:
    if n.type=='EMISSION':n.inputs['Strength'].default_value=.004
for ms in O['iPhone_屏_通话'].material_slots:
    for n in ms.material.node_tree.nodes:
        if n.type=='EMISSION' and not n.inputs['Strength'].is_linked:n.inputs['Strength'].default_value*=.25
for n in('iPhone_屏_通话','iPhone_字_通话_电量','iPhone_字_通话_计时'):S.hide(n,False)
SC.render.motion_blur_shutter=.32
SC.cycles.transparent_max_bounces=max(SC.cycles.transparent_max_bounces,24)
T.speak('外婆','开车，小子！',en='¡Dale, muchacho!',start=20,dur=48)

Z.torch(*Z.TORCH_REST);Z.orange_snow()
Z.feet([(1.62,8.9),(1.42,5.6),(1.18,2.6),(1.02,1.55)],-90,stride=.72,size=.33,kind='boot',width=.13,seed=5,frames=[-90]*30)
Z.feet([(1.10,1.75),(1.38,1.62),(1.42,2.25),(1.62,2.7)],-90,stride=.27,size=.33,kind='boot',width=.15,seed=6,frames=[-90]*30)
R0,R1=O['HEARSE_ROOT'],O['真灵车_根'];CAR=Vector((-.2,2.,.03))
def sm(a,b,x):x=min(1,max(0,(x-a)/(b-a)));return x*x*(3-2*x)

VM,TAU=7.,1.55
def dist(f):
    t=max(0,(f-GRIP)/30);return VM*(t-TAU*(1-math.exp(-t/TAU)))
def vel(f):
    t=max(0,(f-GRIP)/30);return VM*(1-math.exp(-t/TAU))
def body(f):
    """render script"""
    s=sm(56,62,f)*(1-sm(86,100,f));t=(f-56)/30
    yaw=math.radians(1.5)*math.sin(2*math.pi*t/.74)*s
    x=.030*math.sin(2*math.pi*t/.74+.6)*s
    late=max(0,f-GRIP)/30;yaw+=math.radians(1.1)*math.sin(late*3.3)*math.exp(-late*1.1)
    jit=s*(1 if f<GRIP else .5)
    n=lambda k,r:noise.noise((f/30*r+k*7.3,k*3.1,.5))
    z=.0035*jit*n(1,14)+.004*sm(88,110,f)*n(2,7);roll=math.radians(.35)*jit*n(3,9)+math.radians(.8)*math.sin(2*math.pi*t/.74+1.2)*s
    squat=math.radians(-.9)*(sm(87,93,f)*math.exp(-late/1.3)+.35*sm(55,60,f)*(1-sm(84,88,f)))
    y=-dist(f)+(.012*n(4,11)*jit if f<GRIP else 0)-.05*sm(82,88,f)*(1-sm(88,94,f))
    return CAR+Vector((x,y,z)),Euler((squat,roll,yaw))
def bodyM(f):
    p,e=body(f);return Matrix.Translation(p)@e.to_matrix().to_4x4()
for r in(R0,R1):
    r.rotation_mode='XYZ'
    for f in range(0,N+2):
        p,e=body(f);r.location=p;r.rotation_euler=e;r.keyframe_insert('location',frame=f);r.keyframe_insert('rotation_euler',frame=f)
    S.linear(r)

spin=[0.]
for f in range(1,N+3):
    slip=9.5*sm(56,66,f)*(1-sm(84,92,f))+(3.2*math.exp(-(f-GRIP)/18) if f>=GRIP else 0)
    spin.append(spin[-1]+(vel(f)/.38+slip*1.45)/30)
for k,g in(('RL',1),('RR',1),('FL',.93),('FR',.96)):
    w=O[f'WHEEL_{k}.001'];a0=w.rotation_euler.x
    for f in range(0,N+2):w.rotation_euler.x=a0+spin[f]*g;w.keyframe_insert('rotation_euler',index=0,frame=f)
    S.linear(w)
g=O['前门玻璃_左'];g.location=Vector(g.location)+Vector(g['降10厘米'])

def nodes(name):
    t=D.node_groups.new(name,'GeometryNodeTree');t.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');t.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry');return t
def particles(name,P,shape,material,parent=None,k=2.2,g=9.8,floor=.06,size_t=None,swirl=.05,align=False,spin_rate=4.):
    """render script"""
    me=D.meshes.new(name);me.from_pydata([p[0] for p in P],[],[]);r=random.Random(name)
    A=me.attributes.new('v0','FLOAT_VECTOR','POINT');B=me.attributes.new('inf','FLOAT_VECTOR','POINT');C=me.attributes.new('ph','FLOAT_VECTOR','POINT')
    for i,p in enumerate(P):A.data[i].vector=p[1];B.data[i].vector=(p[2],p[3],p[4]);C.data[i].vector=(r.uniform(0,6.28),r.uniform(0,6.28),r.uniform(0,6.28))
    o=O.new(name,me);SC.collection.objects.link(o);o.parent=parent
    t=nodes(name);n=t.nodes.new;L=t.links.new
    def M(op,a,b=None,c=None):
        m=n('ShaderNodeMath');m.operation=op
        for i,x in enumerate((a,b,c)):
            if x is None:continue
            if isinstance(x,(int,float)):m.inputs[i].default_value=x
            else:L(x,m.inputs[i])
        return m.outputs[0]
    def V(op,a,b=None,s=None):
        m=n('ShaderNodeVectorMath');m.operation=op
        for i,x in enumerate((a,b)):
            if x is None:continue
            if isinstance(x,(tuple,Vector)):m.inputs[i].default_value=x
            else:L(x,m.inputs[i])
        if s is not None:
            if isinstance(s,(int,float)):m.inputs['Scale'].default_value=s
            else:L(s,m.inputs['Scale'])
        return m.outputs[0]
    def attr(a):
        m=n('GeometryNodeInputNamedAttribute');m.data_type='FLOAT_VECTOR';m.inputs[0].default_value=a;return m.outputs[0]
    def sep(v):
        m=n('ShaderNodeSeparateXYZ');L(v,m.inputs[0]);return m.outputs
    def comb(x,y,z):
        m=n('ShaderNodeCombineXYZ')
        for i,q in enumerate((x,y,z)):
            if isinstance(q,(int,float)):m.inputs[i].default_value=q
            else:L(q,m.inputs[i])
        return m.outputs[0]
    I=n('NodeGroupInput');OUT=n('NodeGroupOutput');fr=n('GeometryNodeInputSceneTime').outputs['Frame'];inf=sep(attr('inf'));ph=sep(attr('ph'))
    age=M('DIVIDE',M('MAXIMUM',M('SUBTRACT',fr,inf[0]),0.),30.);e=M('DIVIDE',M('SUBTRACT',1.,M('EXPONENT',M('MULTIPLY',age,-k))),k)
    pos=n('GeometryNodeInputPosition').outputs[0];p=V('ADD',pos,V('SCALE',attr('v0'),s=e))
    amp=M('MULTIPLY',M('MINIMUM',age,1.),swirl)
    sw=comb(M('MULTIPLY',amp,M('SINE',M('MULTIPLY_ADD',age,3.1,ph[0]))),M('MULTIPLY',amp,M('SINE',M('MULTIPLY_ADD',age,2.3,ph[1]))),M('MULTIPLY',M('SUBTRACT',age,e),-g/k))
    q=sep(V('ADD',p,sw));zc=M('MAXIMUM',q[2],floor);fin=comb(q[0],q[1],zc)
    air=M('GREATER_THAN',q[2],floor)
    sp=n('GeometryNodeSetPosition');L(I.outputs[0],sp.inputs['Geometry']);L(fin,sp.inputs['Position'])
    u=M('DIVIDE',M('SUBTRACT',fr,inf[0]),inf[1])
    live=M('MULTIPLY',M('GREATER_THAN',u,0.),M('LESS_THAN',u,1.))
    if size_t:sz=M('MULTIPLY',M('MULTIPLY',inf[2],live),M('ADD',size_t[0],M('MULTIPLY',M('SQRT',M('MAXIMUM',u,0.)),size_t[1]-size_t[0])))
    else:sz=M('MULTIPLY',M('MULTIPLY',inf[2],live),M('MINIMUM',M('MULTIPLY',M('SUBTRACT',1.,u),6.),1.))
    oi=n('GeometryNodeObjectInfo');oi.inputs['Object'].default_value=shape
    ins=n('GeometryNodeInstanceOnPoints');L(sp.outputs[0],ins.inputs['Points']);L(oi.outputs['Geometry'],ins.inputs['Instance']);L(sz,ins.inputs['Scale'])
    if align:rot=comb(0.,ph[0],0.)
    else:

        ta=M('MULTIPLY',age,M('MULTIPLY_ADD',air,spin_rate,0.)) if spin_rate>6 else M('MULTIPLY',age,spin_rate)
        rot=comb(M('MULTIPLY',air,M('ADD',ph[0],ta)),M('MULTIPLY',air,M('MULTIPLY_ADD',ta,.7,ph[1])),ph[2])
    L(rot,ins.inputs['Rotation'])
    st=n('GeometryNodeStoreNamedAttribute');st.data_type='FLOAT';st.domain='INSTANCE';st.inputs['Name'].default_value='life';L(ins.outputs[0],st.inputs['Geometry']);L(u,st.inputs['Value'])
    s2=n('GeometryNodeStoreNamedAttribute');s2.data_type='FLOAT';s2.domain='INSTANCE';s2.inputs['Name'].default_value='rnd';L(st.outputs[0],s2.inputs['Geometry']);L(ph[1],s2.inputs['Value'])
    rl=n('GeometryNodeRealizeInstances');L(s2.outputs[0],rl.inputs[0]);sm_=n('GeometryNodeSetMaterial');L(rl.outputs[0],sm_.inputs[0]);sm_.inputs['Material'].default_value=material;L(sm_.outputs[0],OUT.inputs[0])
    md=o.modifiers.new('p','NODES');md.node_group=t;return o
def proto(name,V,F,smooth=True):
    me=D.meshes.new(name);me.from_pydata(V,[],F);me.polygons.foreach_set('use_smooth',[smooth]*len(F));o=O.new(name,me);SC.collection.objects.link(o);o.hide_render=True;o.location=(0,0,-60);return o
ph_=(1+5**.5)/2
ICO=proto('P_flake',[Vector(v).normalized()*r for v,r in zip([(-1,ph_,0),(1,ph_,0),(-1,-ph_,0),(1,-ph_,0),(0,-1,ph_),(0,1,ph_),(0,-1,-ph_),(0,1,-ph_),(ph_,0,-1),(ph_,0,1),(-ph_,0,-1),(-ph_,0,1)],(1,.7,.9,1.1,.8,1,.75,1.05,.9,1,.8,1.1))],
 [(0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),(1,5,9),(5,11,4),(11,10,2),(10,7,6),(7,1,8),(3,9,4),(3,4,2),(3,2,6),(3,6,8),(3,8,9),(4,9,5),(2,4,11),(6,2,10),(8,6,7),(9,8,1)])
QUAD=proto('P_card',[(-1,0,-1),(1,0,-1),(1,0,1),(-1,0,1)],[(0,1,2,3)])
if not QUAD.data.uv_layers:
    uv=QUAD.data.uv_layers.new(name='UV')
    for i,c in enumerate(((0,0),(1,0),(1,1),(0,1))):uv.data[i].uv=c
pv=[];pf=[]
for j in range(7):
    for i in range(6):
        u=(i/5-.5);v=j/6;w=math.sin(math.pi*min(1,v*.86+.10))**.6;pv.append((u*w,v-.5,.34*(u*w*2)**2*.5+.22*(v-.4)**2+.02*math.sin(9*u+5*v)))
for j in range(6):
    for i in range(5):a=j*6+i;pf.append((a,a+1,a+7,a+6))
PETAL=proto('P_petal',pv,pf)
MSNOW=S.mat('雪粉_飞',(.86,.88,.92),.6);MSNOW.node_tree.nodes['Principled BSDF'].inputs['Subsurface Weight'].default_value=0
MPET=S.mat('白玫瑰瓣_飞',(.86,.80,.70),.55,Sheen_Weight=.3)
MDUST=S.mat('仪表台灰',(.62,.55,.46),.9)
def fog_mat(name,dens):
    m=D.materials.new(name);m.use_nodes=True;t=m.node_tree;t.nodes.clear();n=t.nodes.new;L=t.links.new
    out=n('ShaderNodeOutputMaterial');mx=n('ShaderNodeMixShader');tr=n('ShaderNodeBsdfTransparent');df=n('ShaderNodeBsdfDiffuse');tl=n('ShaderNodeBsdfTranslucent');ad=n('ShaderNodeMixShader')
    df.inputs[0].default_value=tl.inputs[0].default_value=(.8,.82,.86,1);ad.inputs[0].default_value=.5;L(df.outputs[0],ad.inputs[1]);L(tl.outputs[0],ad.inputs[2])
    uv=n('ShaderNodeUVMap');uv.uv_map='UV';ge=n('ShaderNodeNewGeometry');gr=n('ShaderNodeVectorMath');gr.operation='DISTANCE';gr.inputs[1].default_value=(.5,.5,0);L(uv.outputs[0],gr.inputs[0])
    fall=n('ShaderNodeMapRange');fall.interpolation_type='SMOOTHERSTEP';fall.inputs[1].default_value=.5;fall.inputs[2].default_value=.03;L(gr.outputs['Value'],fall.inputs[0])
    lf=n('ShaderNodeAttribute');lf.attribute_name='life';rd=n('ShaderNodeAttribute');rd.attribute_name='rnd'
    nz=n('ShaderNodeTexNoise');nz.noise_dimensions='4D';nz.inputs['Scale'].default_value=3.2;nz.inputs['Detail'].default_value=5;L(uv.outputs[0],nz.inputs['Vector'])
    w=n('ShaderNodeMath');w.operation='MULTIPLY_ADD';w.inputs[1].default_value=7;L(rd.outputs['Fac'],w.inputs[0]);L(lf.outputs['Fac'],w.inputs[2]);L(w.outputs[0],nz.inputs['W'])
    nr=n('ShaderNodeMapRange');nr.inputs[1].default_value=.36;nr.inputs[2].default_value=.72;L(nz.outputs[0],nr.inputs[0])
    cr=n('ShaderNodeValToRGB');E=cr.color_ramp.elements;E[0].position=0;E[0].color=(0,0,0,1);E[1].position=1;E[1].color=(0,0,0,1);x=E.new(.10);x.color=(1,1,1,1);x=E.new(.45);x.color=(.55,)*3+(1,);L(lf.outputs['Fac'],cr.inputs[0])
    v=fall.outputs[0]
    for s in(nr.outputs[0],cr.outputs[0]):
        m2=n('ShaderNodeMath');m2.operation='MULTIPLY';L(v,m2.inputs[0]);L(s,m2.inputs[1]);v=m2.outputs[0]
    m3=n('ShaderNodeMath');m3.operation='MULTIPLY';m3.inputs[1].default_value=dens;L(v,m3.inputs[0]);L(m3.outputs[0],mx.inputs[0]);L(tr.outputs[0],mx.inputs[1]);L(ad.outputs[0],mx.inputs[2]);L(mx.outputs[0],out.inputs[0]);return m

SLAP=10;SHIFT=41
SLAM=[(SLAP,1.),(SHIFT,.30)]
def hit(f):return sum(w*math.exp(-(f-a)/5) for a,w in SLAM if f>=a)
def lamp(name,kind,loc,color,size,fn,look=None,parent=R0,sy=None,angle=60,spec=1.):
    o=S.light(name,kind,loc,1,color,size,look,.6,angle);o.parent=parent;o.visible_camera=False
    if sy:o.data.shape='RECTANGLE';o.data.size_y=sy
    o.data.specular_factor=spec
    for f in range(0,N+2):o.data.energy=max(0,fn(f));o.data.keyframe_insert('energy',frame=f)
    S.linear(o.data);return o

WARM=(1,.62,.32)
O['灯_后厢'].data.color=WARM
S.key(O['灯_后厢'].data,'energy',[(1,.6),(86,.6),(110,.9),(140,.9),(160,2.2),(270,2.2)])

def sweep(k,side,y0,watt,col=(1,.47,.14)):
    d=D.lights.new(f'扫光_{k}','AREA');d.shape='RECTANGLE';d.size=.05;d.size_y=.62;d.spread=math.radians(56);d.color=col;o=O.new(d.name,d);SC.collection.objects.link(o);o.parent=R0;o.visible_camera=False
    o.rotation_mode='QUATERNION';o.rotation_quaternion=Vector((-side*.42,.10,-.60)).to_track_quat('-Z','X')
    for f in range(0,N+2):
        y=y0+1.6*dist(f);o.location=(side*.50,max(-1.4,min(3.6,y)),1.38+.21*sm(-.25,.15,y)+.11*sm(.15,.65,y));d.energy=watt*sm(-1.15,-.8,y)*(1-sm(2.9,3.4,y))*(1-.93*sm(.05,.95,y))*sm(88,94,f)
        o.keyframe_insert('location',frame=f);d.keyframe_insert('energy',frame=f)
    S.linear(o);S.linear(d);return o
for k in range(8):sweep(k,1 if k%2 else -1,-.55-.85*k,6.)
lamp('帘背光','AREA',(.42,1.25,1.66),(1,.50,.22),.05,lambda f:.4+2.6*sm(94,104,f)*(1-sm(118,130,f)),look=(-.10,.6,1.2),sy=.5,spec=.4)

for i in range(7):
    y=2.7-i*.62
    def en(f,y=y):
        rel=y-(CAR.y-dist(f));on=sm(.95,1.35,rel)*(1-sm(2.8,3.15,rel));return .45*on
    lamp(f'路灯流_{i}','AREA',(CAR.x+(.12 if i%2 else -.14),y,1.74),(1,.46,.13),.10,en,look=(CAR.x,y,1.),parent=None,sy=.34,spec=2.)

lamp('帘缝白光','SPOT',(.02,.62,1.47),(.86,.92,1),.01,lambda f:15*(1+.10*noise.noise((f*.3,2,2)))*(1-sm(88,104,f)),look=(-.20,-.80,1.13),angle=30)
lamp('街灯进风挡','AREA',(-.15,-1.15,1.95),(1,.50,.17),.9,lambda f:3.2*(1-.7*sm(100,120,f)),look=(-.1,-.55,1.05),sy=.4,spec=.7)
lamp('黄灯进窗','AREA',(.95,-.35,1.36),(1,.42,.03),.35,lambda f:(5. if (f//15)%2==0 else 0)*(1-sm(92,110,f)),look=(-.1,-.75,1.05),sy=.35)
lamp('仪表映轮','AREA',(.40,-.70,1.12),(.75,.85,1),.30,lambda f:.12+.25*sm(56,64,f),look=(.40,0,1.15),sy=.1)
lamp('挡位小灯','AREA',(-.16,-.30,.86),(1,.55,.24),.05,lambda f:.05*sm(20,34,f)*(1-sm(56,70,f)),look=(.05,-.17,.67))
lamp('D的光','POINT',(.0745,-.1525,.6695),(1,.55,.20),.004,lambda f:(.045 if f>=SHIFT else 0)*(1+.10*noise.noise((f*.4,7,7))),spec=.6)
r=random.Random(44);V=[];F=[]
for _ in range(420):
    a=r.uniform(0,6.28);d=.022+abs(r.gauss(0,.030));x=.048+math.cos(a)*d;y=-.170+math.sin(a)*d*1.5
    if abs(x)>.095 or not -.26<y<.03:continue
    k=len(V);q=r.uniform(.00012,.00045);z=.6610+r.uniform(0,.0003)
    for j in range(5):V.append((x+q*math.cos(j*1.257+a)*r.uniform(.6,1.5),y+q*math.sin(j*1.257+a)*r.uniform(.6,1.5),z+q*.5*(j%2)))
    F.append(tuple(range(k,k+5)))
S.mesh('底座积灰',V,F,S.mat('底座灰',(.42,.36,.29),.9),parent=R1)
tl=D.materials['H_tail.001'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'];S.key(tl,'default_value',[(1,9),(270,9)])
tb=D.materials['H_tailbar.001'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'];S.key(tb,'default_value',[(1,14),(270,14)])
for s in(-1,1):lamp(f'尾灯光_{s}','AREA',(s*.70,3.78,1.05),(1,.03,.012),.16,lambda f:16*sm(120,136,f)+2,look=(s*.72,6.2,.1),sy=.5,spec=.5)

for n in D.materials['H_tint.001'].node_tree.nodes:
    if n.type=='BSDF_TRANSPARENT':n.inputs[0].default_value=(.42,.44,.44,1)
vb=D.materials['N_黑绒'].node_tree.nodes
for n in vb:
    if n.type=='BSDF_PRINCIPLED':n.inputs['Sheen Weight'].default_value=1.;n.inputs['Sheen Tint'].default_value=(1,.45,.30,1);n.inputs['Sheen Roughness'].default_value=.38

for n in SC.world.node_tree.nodes:
    if n.type=='BACKGROUND':
        if n.inputs[1].is_linked:
            l=n.inputs[1].links[0].from_socket;m=SC.world.node_tree.nodes.new('ShaderNodeMath');m.operation='MULTIPLY';m.inputs[1].default_value=.4;SC.world.node_tree.links.new(l,m.inputs[0]);SC.world.node_tree.links.new(m.outputs[0],n.inputs[1])
        else:n.inputs[1].default_value*=.4
for n in('灯_育空_近光L','灯_育空_近光R'):S.key(O[n].data,'energy',[(1,700),(125,700),(138,1200),(154,1200),(192,90),(270,60)])

import bmesh
for n in('仪表台_上软包','仪表台_饰条','仪表台_亮条','仪表台_亮条2'):
    o=O[n];bm=bmesh.new();bm.from_mesh(o.data);mi=R1.matrix_world.inverted()@o.matrix_world;im=mi.inverted()
    for x in(.205,.612):bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=im@Vector((x,0,1)),plane_no=(im.to_3x3()@Vector((1,0,0))).normalized())
    bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=im@Vector((0,-.90,1)),plane_no=(im.to_3x3()@Vector((0,1,0))).normalized())
    kill=[f for f in bm.faces if .205<(mi@f.calc_center_median()).x<.612 and (mi@f.calc_center_median()).y>-.90]
    bmesh.ops.delete(bm,geom=kill,context='FACES');o.data=o.data.copy();bm.to_mesh(o.data);bm.free()

card=O['圣卡_摆'];tw=O['圣卡_转'];ax=ay=vx=vy=tz=vt=0.;tz0=tw.rotation_euler.z;w2=(2*math.pi*1.35)**2;sub=8;pv_=0.
for f in range(0,N+2):
    for a,w in SLAM:
        if f==a:vx+=3.6*w;vy+=2.6*w;vt+=17*w
    acc=(vel(f+1)-vel(f))*30;p0=body(f-1)[0].x;p1=body(f)[0].x;p2=body(f+1)[0].x;lat=(p2-2*p1+p0)*900
    for _ in range(sub):
        h=1/30/sub;vx+=(-w2*math.sin(ax)+acc/.13*math.cos(ax)-2.0*vx)*h;ax+=vx*h;vy+=(-w2*math.sin(ay)+lat*.35-2.0*vy)*h;ay+=vy*h;vt+=(-95*tz-2.6*vt)*h;tz+=vt*h
    ax=max(-1.0,min(1.0,ax));ay=max(-.8,min(.8,ay));card.rotation_euler=(ax,ay,0);card.keyframe_insert('rotation_euler',frame=f);tw.rotation_euler.z=tz0+max(-.9,min(.9,tz));tw.keyframe_insert('rotation_euler',index=2,frame=f)
S.linear(card);S.linear(tw)
wh=O['方向盘_转']
for f in range(0,N+2):
    s=sm(55,60,f)*(1-sm(120,150,f));h=.6*hit(f);wh.rotation_euler.z=math.radians(-4*sm(48,54,f)*(1-sm(56,60,f))+(1.5*math.sin(f*2.5)+.8*math.sin(f*4.1))*s+1.2*math.sin(f*2.8)*h-11*math.sin(2*math.pi*(f-60)/22)*sm(60,66,f)*(1-sm(84,96,f)));wh.keyframe_insert('rotation_euler',index=2,frame=f)
S.linear(wh)
def rpm(f):
    if f<55:return .75+.02*math.sin(f*.6)+.16*hit(f)-.10*sm(SHIFT,SHIFT+4,f)*(1-sm(SHIFT+5,SHIFT+13,f))
    if f<GRIP:return .75+5.45*(1-math.exp(-(f-55)/6.5))+.13*math.sin(f*1.9)
    return 6.2-2.4*sm(88,96,f)+1.6*sm(100,150,f)
for n,fn,full in(('指针_转速',lambda f:(rpm(f)-.75)/7,215),('指针_时速',lambda f:min(1,(sm(58,78,f)*(1-sm(86,92,f))*46+vel(f)*2.24)/160),205)):
    e=O[n];q0=e.rotation_euler.to_quaternion();e.rotation_mode='QUATERNION'
    for f in range(0,N+2):e.rotation_quaternion=q0@Quaternion((0,0,1),-math.radians(full)*fn(f));e.keyframe_insert('rotation_quaternion',frame=f)
    S.linear(e)
def flash(f):
    v=1.
    for a,w in((SLAP,1.),):
        d=f-a
        if 0<=d<9:v=[2.6,.12,1.9,.25,1.5,.6,1.2,.9,1.05][d]*w+(1-w)
    return v
for n in('N_仪表盘','N_指针'):
    s=[x for x in D.materials[n].node_tree.nodes if x.type=='EMISSION'][0].inputs['Strength'];b=s.default_value
    for f in range(0,N+2):s.default_value=b*flash(f)*(1+.35*sm(55,62,f));s.keyframe_insert('default_value',frame=f)
    S.linear(s.id_data,True)
for n in('屏漏光_仪表',):
    l=O[n].data;b=l.energy
    for f in range(0,60):l.energy=b*flash(f)*1.6;l.keyframe_insert('energy',frame=f)
    S.linear(l,True)
r=random.Random(5);P=[]
for _ in range(230):
    x=r.gauss(-.12,.15);y=r.uniform(-.90,-.72);P.append(((x,y,1.15),(r.uniform(-.3,.3),r.uniform(-.05,.42),r.uniform(.25,1.25)),SLAP+r.uniform(0,1.5),r.uniform(35,80),r.uniform(.0006,.0016)))
particles('灰_仪表台',P,ICO,MDUST,parent=R0,k=5.5,g=.55,floor=1.0,swirl=.04)

def solid(p):
    """render script"""
    x,y,z=p;q=.0048
    if y<-.895 and z>1.02:return (x,-.895,z),(0,1,0)
    if y<-.70:
        w=1.232+.43*(y+.91)
        if z>w-.012:d=(z-w+.012);return (x,y+d*.36,max(1.143+q,z-d*.85)),(0,.39,-.92)
        cy,cz,R=-.745,1.100,.043+q
        if y<cy and z<1.143+q and z>1.02:return (x,y,1.143+q),(0,0,1)
        if y>=cy and z>=cz:
            dy,dz=y-cy,z-cz;d=math.hypot(dy,dz)
            if d<R and d>1e-6:return (x,cy+dy/d*R,cz+dz/d*R),(0,dy/d,dz/d)
    if z<1.10 and z>=.975 and y<-.700+q:return (x,-.700+q,z),(0,1,0)
    if z<.975 and z>.6 and y<-.650+q:return (x,-.650+q,z),(0,1,0)
    if z<.42:return (x,y,.42),(0,0,1)
    return None,None
NB=59;ST=.0112;TAIL=7;NP=NB+TAIL;rx=random.Random(4)
def big(i):return i<NB and i%11==0
lnk=[(i,(i+1)%NB,ST) for i in range(NB)]+[(0,NB,ST)]+[(i,i+1,ST) for i in range(NB,NP-2)]+[(NP-2,NP-1,.021)]
A0=Vector((-.36,-.10,.96));A1=Vector((-.115,-.765,1.150))
pt=[]
for i in range(NP):
    if i<NB:u=i/NB;w=(1-abs(2*u-1))*NB*ST/2;pt.append(A0+Vector((.03*(1 if u<.5 else -1)+.05*w,.25*w,-.92*w)))
    else:pt.append(A0+Vector((.01,.03+.004*(i-NB),-.011*(i-NB+1))))
old=[p.copy() for p in pt];SUB=14;hS=1/30/SUB;BEAD=[]
def grab(f):
    u=(f-3)/(SLAP-3);u=max(0,min(1,u));e=u*u*(1.6-.6*u);p=A0.lerp(A1,e);p.z+=.16*math.sin(math.pi*min(1,e))**.8;return p
for f in range(0,151):
    BEAD.append([p.copy() for p in pt]);ac=(vel(f+1)-vel(f))*30
    for s_ in range(SUB):
        ff=f+s_/SUB;held=ff<SLAP
        if held!=(ff-1/SUB<SLAP):
            for i in range(NP):old[i]=pt[i]-(pt[i]-old[i])*(.05 if i in(0,1,2,3,NB-1,NB-2,NB-3) else .42)
        for i in range(NP):
            v=(pt[i]-old[i])*(.9985 if i<NP-1 else .999);old[i]=pt[i].copy();pt[i]=pt[i]+v+Vector((0,ac,-9.8))*hS*hS
            if f in(56,64,72,80) and s_==0:old[i]=old[i]-Vector((rx.uniform(-.0006,.0006),0,.0006))
        if held:
            g_=grab(ff)
            for i in(0,1,NB-1):pt[i]=g_+Vector((.006*(i==1)-.006*(i==NB-1),0,0))
        for _ in range(9):
            for a,b,l in lnk:
                d=pt[b]-pt[a];L_=d.length
                if L_>1e-9:
                    k=(L_-l)/L_
                    if a<NP-2 and k<0:k*=.35
                    if held and a in(0,1,NB-1):pt[b]=pt[b]-d*k
                    elif held and b in(0,1,NB-1):pt[a]=pt[a]+d*k
                    else:pt[a]=pt[a]+d*k*.5;pt[b]=pt[b]-d*k*.5
        for i in range(NP):
            q,n_=solid(pt[i])
            if q:
                q=Vector(q);n_=Vector(n_);v=pt[i]-old[i];vn=v.dot(n_);vt_=v-n_*vn;pt[i]=q;fr_=.80 if f<GRIP else .93;old[i]=q-vt_*fr_+n_*vn*.22*(1 if vn<0 else 0)
def bake(o,path,F0,vals):
    for f,v in zip(F0,vals):setattr(o,path,v);o.keyframe_insert(path,frame=f)
    S.linear(o)
WOOD=S.mat('念珠_深木',(.060,.020,.009),.30,Coat_Weight=.45);SILV=S.mat('念珠_旧银',(.55,.52,.47),.34,1.)
def sph(name,rad,m,n=12,k=8,sq=.92):
    V=[(0,0,rad*sq)]+[(rad*math.sin(math.pi*j/k)*math.cos(2*math.pi*i/n),rad*math.sin(math.pi*j/k)*math.sin(2*math.pi*i/n),rad*sq*math.cos(math.pi*j/k)) for j in range(1,k) for i in range(n)]+[(0,0,-rad*sq)]
    F=[(0,1+i,1+(i+1)%n) for i in range(n)]+[(1+(j-1)*n+i,1+j*n+i,1+j*n+(i+1)%n,1+(j-1)*n+(i+1)%n) for j in range(1,k-1) for i in range(n)]+[(1+(k-2)*n+(i+1)%n,1+(k-2)*n+i,1+(k-1)*n) for i in range(n)]
    me=D.meshes.new(name);me.from_pydata(V,[],F);me.materials.append(m);me.polygons.foreach_set('use_smooth',[True]*len(F));return me
B1=sph('珠',.0049,WOOD);B2=sph('大珠',.0062,WOOD);B3=sph('银珠',.0045,SILV)
for i in range(NP-1):
    o=O.new(f'念珠_{i:02d}',B3 if i==NB else B2 if big(i) or i==NP-3 else B1);SC.collection.objects.link(o);o.parent=R0;bake(o,'location',range(151),[b[i] for b in BEAD])
cv=[];cf=[]
for a,b in(((-.0032,-.0022,-.034),(.0032,.0022,.004)),((-.0115,-.0022,-.0125),(.0115,.0022,-.0065))):
    k=len(cv);cv+=[(x,y,z) for z in(a[2],b[2]) for x,y in((a[0],a[1]),(b[0],a[1]),(b[0],b[1]),(a[0],b[1]))];cf+=[tuple(k+j for j in q) for q in((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7))]
cr_=S.mesh('念珠_十字架',cv,cf,SILV,parent=R0);cr_.rotation_mode='QUATERNION';md_=cr_.modifiers.new('b','BEVEL');md_.width=.0008;md_.segments=2
qs=[];pq_=Quaternion()
for b in BEAD:
    d=(b[NP-2]-b[NP-1]).normalized();q=pq_.copy();z=q@Vector((0,0,1));q=z.rotation_difference(d)@q;qs.append(q);pq_=q
bake(cr_,'rotation_quaternion',range(151),qs);bake(cr_,'location',range(151),[b[NP-2] for b in BEAD])

piv=O.new('档杆_轴',None);SC.collection.objects.link(piv);piv.parent=R1;piv.location=(.048,-.170,.661)
for n in('换挡杆','换挡杆_亮片'):
    o=O[n];l=o.location.copy();e=o.rotation_euler.copy();o.parent=piv;o.matrix_parent_inverse=Matrix();o.location=l-piv.location;o.rotation_euler=e
def lever(f):
    return -20+32*(.18*sm(SHIFT-7,SHIFT-4,f)+.82*sm(SHIFT-3,SHIFT,f))-3.5*math.exp(-max(0,f-SHIFT)/2.2)*math.sin((f-SHIFT)*1.9)*(f>SHIFT)+.6*math.sin(f*2.7)*sm(56,62,f)*(1-sm(86,96,f))
for f in range(0,N+2):piv.rotation_euler.x=math.radians(-lever(f));piv.keyframe_insert('rotation_euler',index=0,frame=f)
S.linear(piv)
def lit(o,name,F1):
    m=D.materials.new(name);m.use_nodes=True;t=m.node_tree;t.nodes.clear();e=t.nodes.new('ShaderNodeEmission');u=t.nodes.new('ShaderNodeOutputMaterial');t.links.new(e.outputs[0],u.inputs[0]);e.inputs[0].default_value=(1,.60,.26,1)
    S.key(e.inputs[1],'default_value',F1,'CONSTANT');o.data=o.data.copy();o.data.materials.clear();o.data.materials.append(m)
    if o.material_slots:o.material_slots[0].link='DATA'
g0=[('P',SHIFT-3),('R',SHIFT-2),('N',SHIFT-1),('D',SHIFT)]
for i,(k,fr) in enumerate(g0):
    a=0 if i==0 else fr;b=g0[i+1][1] if i<3 else 999;kk=[(0,.22)]+([(1,7.)] if i==0 else [(fr,7.)])+([(b,.22)] if b<999 else []);lit(O['挡位'+k],'档位灯_'+k,kk)
    O['挡位'+k].scale=[v*1.9 for v in O['挡位'+k].scale]
p0=O['表_挡位'];p1=p0.copy();p1.data=p0.data.copy();p1.data.body='D';SC.collection.objects.link(p1);p1.name='表_挡位D';Z.show(p1,SHIFT);Z.show(p0,SHIFT,False)

def curtain(name,s):
    o=O[name];me=o.data;o.shape_key_add(name='本',from_mix=False);a=o.shape_key_add(name='风',from_mix=False);b=o.shape_key_add(name='波1',from_mix=False);c=o.shape_key_add(name='波2',from_mix=False)
    for i,v in enumerate(me.vertices):
        p=v.co;x,y,z=p;h=min(1,max(0,(1.70-z)/1.08));e=abs(x);inn=1-min(1,max(0,(e-.09)/.51))
        q=Vector((s*(.60-(.60-e)*(1-.62*min(1,h*2.1)**.7)),y+.30*h**.8*(.35+.65*inn)+.05*math.sin(e*26+z*4)*h**.5,z+.06*h*inn));a.data[i].co=q
        d=.055*h**.6*(.3+.7*inn);b.data[i].co=p+Vector((s*.35*d*math.sin(z*9),d*math.sin(z*9+e*7),0));c.data[i].co=p+Vector((s*.35*d*math.cos(z*9),d*math.cos(z*9+e*7),0))
    for f in range(0,N+2):
        t=(f-GRIP)/30;w=sm(87,98,f)*(1.05+.12*math.sin(f*.5+s)) if f<112 else 1.05-.55*sm(112,175,f)+.12*math.sin(f*.5+s)
        amp=.12+.25*hit(f)+.25*sm(56,64,f)+.9*sm(90,99,f)*(1-.5*sm(130,190,f));a.value=min(1.2,w);b.slider_min=c.slider_min=-2;b.slider_max=c.slider_max=2;a.slider_max=2
        b.value=amp*math.cos(f*.42+s*.5);c.value=amp*math.sin(f*.42+s*.5)
        for k in(a,b,c):k.keyframe_insert('value',frame=f)
    S.linear(me.shape_keys)
curtain('帘_留缝_左',1);curtain('帘_留缝_右',-1)

rr=O['ROSES_FULL_ROOT'];rr.scale=(.86,.86,.86)
r=random.Random(11);P=[]
for i in range(13):
    f0=108+i*1.9+r.uniform(-1,1);yc=2.+r.uniform(1.75,2.55)-dist(f0);side=r.choice((-1,1))
    P.append(((CAR.x+side*r.uniform(.05,.26),yc,1.60+r.uniform(-.03,.06)),(side*r.uniform(.05,.75),r.uniform(-1.9,-.2),r.uniform(.2,.9)),f0,400,r.uniform(.034,.050)))
particles('玫瑰花瓣',P,PETAL,MPET,k=2.6,g=1.55,floor=.10,swirl=.13,spin_rate=6.5)

src=O['ROSE.006'];src.hide_render=True;me=src.data;rose=O.new('落下的玫瑰',me.copy());me=rose.data;SC.collection.objects.link(rose);sz=1.45*src.matrix_world.to_scale().x
mp=D.materials.new('玫瑰瓣_近');mp.use_nodes=True;t=mp.node_tree;t.nodes.clear();n=t.nodes.new;L=t.links.new
out=n('ShaderNodeOutputMaterial');mx=n('ShaderNodeMixShader');mx.inputs[0].default_value=.46;pb=n('ShaderNodeBsdfPrincipled');tl_=n('ShaderNodeBsdfTranslucent');tc=n('ShaderNodeTexCoord')
nz1=n('ShaderNodeTexNoise');nz1.inputs['Scale'].default_value=55;nz1.inputs['Detail'].default_value=6;L(tc.outputs['Object'],nz1.inputs['Vector']);cr=n('ShaderNodeValToRGB');e=cr.color_ramp.elements;e[0].position=.30;e[0].color=(.50,.36,.20,1);e[1].position=.46;e[1].color=(.84,.79,.68,1);L(nz1.outputs[0],cr.inputs[0])
wv_=n('ShaderNodeTexWave');wv_.inputs['Scale'].default_value=95;wv_.inputs['Distortion'].default_value=7;wv_.inputs['Detail'].default_value=3;L(tc.outputs['Object'],wv_.inputs['Vector']);bm_=n('ShaderNodeBump');bm_.inputs['Strength'].default_value=.22;bm_.inputs['Distance'].default_value=.0006;L(wv_.outputs[1],bm_.inputs['Height'])
L(cr.outputs[0],pb.inputs['Base Color']);pb.inputs['Roughness'].default_value=.48;pb.inputs['Sheen Weight'].default_value=.25;tl_.inputs[0].default_value=(.90,.80,.60,1);L(bm_.outputs[0],pb.inputs['Normal']);L(bm_.outputs[0],tl_.inputs['Normal']);L(pb.outputs[0],mx.inputs[1]);L(tl_.outputs[0],mx.inputs[2]);L(mx.outputs[0],out.inputs[0])
for i,m in enumerate(me.materials):
    if m and 'petal' in m.name:me.materials[i]=mp
for v in me.vertices:
    c=v.co;q=c.length;v.co=c+Vector((noise.noise(c*42),noise.noise(c*42+Vector((9,0,0))),noise.noise(c*42+Vector((0,9,0)))))*.0045*min(1,q/.03)
stv=[];stf=[]
for j in range(9):
    q=j/8;c0=Vector((.010*math.sin(q*2.6),.006*q*q,-.012-.115*q))
    for i in range(7):a=2*math.pi*i/7;stv.append(c0+Vector((math.cos(a),math.sin(a),0))*(.0030+.0008*(j%3==0)))
for j in range(8):
    for i in range(7):stf.append((j*7+i,j*7+(i+1)%7,(j+1)*7+(i+1)%7,(j+1)*7+i))
stem=S.mesh('落下的玫瑰_梗',stv,stf,D.materials['S16_green'],True,rose)
lf=O['LEAF'].data if 'LEAF' in O else None
if lf:
    for k,(zz,rz) in enumerate(((-.055,.6),(-.082,3.5))):
        o=O.new(f'落下的玫瑰_叶{k}',lf);SC.collection.objects.link(o);o.parent=rose;o.location=(.007,.0,zz);o.rotation_euler=(1.0,.3,rz);o.scale=(.9,)*3
REST=Vector((1.715,1.25,S.ground(1.715,1.25,1.)+.040));LAND=189;OUT0=124
p0=body(OUT0)[0]+Vector((.06,2.30,1.62));t1=(LAND-OUT0)/30;vz=(REST.z-p0.z+.5*5.2*t1*t1)/t1
qr=Euler((math.radians(-62),math.radians(16),math.radians(-28))).to_quaternion();rose.rotation_mode='QUATERNION';rose.scale=(sz,)*3
for f in range(0,N+2):
    if f<=OUT0:p=body(f)[0]+Vector((.06,2.30,1.62));a=1.
    elif f<=LAND:t=(f-OUT0)/30;p=Vector((p0.x+(REST.x-.03-p0.x)*t/t1,p0.y+(REST.y+.22-p0.y)*t/t1,p0.z+vz*t-2.6*t*t));a=1-t/t1
    else:
        t=(f-LAND)/30;a=0;b=.055*abs(math.sin(math.pi*min(1,t/.21))) if t<.21 else .012*abs(math.sin(math.pi*min(1,(t-.21)/.12)));q=1-math.exp(-t*7);p=Vector((REST.x-.03+.03*q,REST.y+.22-.22*q,REST.z+b))
    tum=Quaternion((.8,.5,.33),a*9.5)@qr
    if f>LAND:t=(f-LAND)/30;tum=Quaternion((1,.2,0),-.75*math.exp(-t*6)*math.cos(t*19))@qr;
    if f>GRIP and f>205:tum=Quaternion((1,.2,0),.035*noise.noise((f*.09,1,1)))@tum
    rose.location=p;rose.rotation_quaternion=tum;rose.keyframe_insert('location',frame=f);rose.keyframe_insert('rotation_quaternion',frame=f)
S.linear(rose)
r=random.Random(16);sv=[];sf=[];up=qr.inverted()@Vector((0,0,1));cand=[q for q in me.polygons if q.normal.dot(up)>.35 or -q.normal.dot(up)>.35];hx=sorted(cand,key=lambda q:-q.center.dot(up))[:max(60,len(cand)//4)]
for q in r.sample(hx,min(170,len(hx))):
    b=len(sv);rd=r.choice((.0007,.001,.0014,.002))*r.uniform(.7,1.2)
    for v in ICO.data.vertices:sv.append(q.center+up*rd*.5+Vector(v.co)*rd*r.uniform(.8,1.2))
    sf+=[tuple(b+k for k in g_.vertices) for g_ in ICO.data.polygons]
fl=S.mesh('玫瑰上的雪',sv,sf,MSNOW,True,rose);Z.show(fl,LAND+1)
r=random.Random(15);P=[((REST.x+r.gauss(0,.03),REST.y+.2+r.gauss(0,.03),.09),(r.gauss(0,.55),r.gauss(-.25,.5),r.uniform(.3,1.5)),LAND+r.uniform(0,1),r.uniform(12,30),r.uniform(.0012,.0045)) for _ in range(150)]
particles('雪粉_花落',P,ICO,MSNOW,k=2.,g=9.,floor=.085,swirl=.01)

r=random.Random(21);P=[];Q=[]
def rear(f,s):return bodyM(f)@Vector((s*.83,2.95,.10))
for i in range(5200):
    f=57+(r.random()**1.25)*185;s=r.choice((-1,1));p=rear(f,s);v=vel(f);sl=1. if f<GRIP else .55+.45*math.exp(-(f-GRIP)/40)
    P.append(((p.x+r.gauss(0,.10),p.y+r.uniform(-.1,.15),.08),(r.gauss(0,.55)+s*.25,-v*.35+sl*r.uniform(.6,5.4),r.uniform(.5,3.0)*sl),f,r.uniform(30,75),r.choice((.002,.003,.004,.005,.008))*r.uniform(.7,1.3)))
for i in range(1500):
    f=r.uniform(126,152);s=r.choice((-1,1));p=rear(f,s)
    P.append(((p.x+r.gauss(0,.12),p.y+.1,.12),(-s*r.uniform(-.3,1.25),r.uniform(5.,10.5),r.uniform(1.2,3.6)),f,r.uniform(30,60),r.uniform(.0018,.0055)))
particles('雪粉_轮胎',P,ICO,MSNOW,k=2.0,g=4.2,floor=.07,swirl=.06,spin_rate=5)
for i in range(70):
    f=60+i*2.1;s=(-1,1)[i%2];p=rear(f,s*.8);v=vel(f);sl=1. if f<GRIP else .7
    Q.append(((p.x+r.gauss(0,.2),p.y+.2,.22),(r.gauss(0,.35),-v*.55+r.uniform(.2,2.2)*sl,r.uniform(.15,.75)),f,(max(12,min(60,150-f)) if f<128 else r.uniform(45,85)),r.uniform(.40,.8)))
mist=particles('雪雾_轮胎',Q,QUAD,fog_mat('雪雾',.22),k=1.5,g=.10,floor=.2,size_t=(.35,1.6),swirl=.15,align=True);mist.visible_shadow=False

def groundz(x,y):return S.ground(x,y,.35)
bpy.context.view_layer.update()
Mr=S.mat('辙_压实',(.20,.21,.235),.22);Mr2=S.mat('辙_边雪',(.74,.76,.80),.75);Mr.node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value=.35
SEG=.45;r=random.Random(31);prof=[(-.21,.004,1),(-.165,.045,1),(-.125,.030,1),(-.108,.006,0),(-.05,.004,0),(.0,.008,0),(.05,.004,0),(.108,.006,0),(.125,.032,1),(.17,.050,1),(.215,.004,1)]
hidden=[c for c in('HEARSE','灵车_附','灵车外壳','CASKET','后厢')]
f=GRIP;ys=4.86
tz_=[.052]
for k in range(76):
    y0=ys-k*SEG;y1=y0-SEG;need=4.843-(y1+.05)
    while f<N and dist(f)<need:f+=1
    V=[];F=[];MI=[];n=7
    for s in(-1,1):
        for j in range(n):
            y=y0+(y1-y0)*j/(n-1);wob=.030*math.sin((y+3)*1.05)*math.exp(-(4.8-y)/7);b=len(V)
            for i,(px,pz,m) in enumerate(prof):
                q=noise.noise((px*9+s*5,y*7,1.));q2=noise.noise((px*31+s*5,y*29,4.))
                tread=.004*(1 if (int((y+100)*34)+i)%2 else -1) if not m else 0
                V.append((CAR.x+s*.83+wob+px*(1+.18*q)+.012*q2*m,y,.004+gz(s,y)+pz*(.8+.55*q+.4*q2)+tread))
            if j:
                for i in range(len(prof)-1):F.append((b-len(prof)+i,b-len(prof)+i+1,b+i+1,b+i));MI.append(1 if prof[i][2] or prof[i+1][2] else 0)
    o=S.mesh(f'车辙_{k:02d}',V,F,Mr,True);o.data.materials.append(Mr2);o.data.polygons.foreach_set('material_index',MI)
    if k:Z.show(o,max(GRIP,f))
    if f>=N:break

DR.street(level=.9,frames=N)

for k in range(0,N//15+1):S.amber_level(0 if k%2 else .30,max(1,k*15))
S.linear(D.materials['丰田黄灯'].node_tree,True)
for o in D.collections['丰田_黄灯'].objects:
    if o.type=='LIGHT':S.linear(o.data,True)

K=[(0,(-.055,.12,1.270)),(10,(-.035,.055,1.245)),(20,(-.030,.02,1.225)),(28,(.045,.09,1.03)),(36,(.112,.150,.840)),(46,(.104,.128,.818)),(53,(.165,.015,.985)),(62,(.355,-.01,1.172)),(76,(.350,-.045,1.165)),(88,(.05,.05,1.30)),(100,(.0,.08,1.30))]
slide=[Vector((0,0,0))]*(GRIP+1);acc=0
for f in range(GRIP+1,N+3):
    t=(f-GRIP)/30;acc+=vel(f-.5)/30*math.exp(-(t/.62)**2);slide.append(acc)
X0=body(GRIP)[0]
ZR=[(0,(1.285,)),(.25,(1.33,)),(.62,(1.455,)),(1.05,(1.60,)),(1.7,(1.685,)),(2.5,(1.675,)),(3.1,(1.55,)),(3.7,(1.47,)),(4.6,(1.40,))]
def back(f):
    u=max(0,(f-139)/30);return 1.50*(1-math.exp(-(u/.95)**1.6))-.34*sm(196,300,f)
def pos(f):
    lp=Vector(S._hermite(K,f))
    if f<=GRIP:return bodyM(f)@lp
    q=bodyM(GRIP)@Vector(S._hermite(K,GRIP));y=q.y-slide[f]+back(f)
    rel=y-body(f)[0].y;w=sm(GRIP,GRIP+10,f)
    x=CAR.x+(q.x-CAR.x)*(1-sm(88,100,f))-.02*sm(100,120,f)+1.84*sm(139,192,f)
    z=.03+S._hermite(ZR,rel)[0]
    z=q.z*(1-w)+z*w;drop=sm(139,190,f);z=z*(1-drop)+(.19-.022*sm(192,274,f))*drop
    return Vector((x,y,z))
LK=[(0,(.005,-.42,1.262)),(12,(-.02,-.42,1.236)),(20,(-.05,-.50,1.195)),(27,(.02,-.35,.95)),(36,(.056,-.160,.674)),(46,(.058,-.158,.670)),(53,(.26,-.50,.90)),(61,(.485,-.80,1.090)),(76,(.480,-.80,1.090)),(92,(.03,-.72,1.17)),(108,(0,-.55,1.10)),(122,(0,.10,1.02)),(136,(0,1.6,1.06)),(150,(0,3.3,.98)),(200,(0,3.5,.95)),(275,(0,3.5,.9))]
AIM=Vector((1.53,.70,.115))
LE=[(0,(55,)),(20,(58,)),(36,(60,)),(46,(62,)),(61,(60,)),(76,(60,)),(91,(31,)),(112,(30,)),(130,(32,)),(150,(36,)),(182,(50,)),(212,(58,)),(271,(64,))]
FC=[(0,(0,-.42,1.26)),(16,(0,-.43,1.25)),(23,(-.12,-.76,1.15)),(34,(.055,-.163,.685)),(47,(.055,-.163,.685)),(58,(.50,-.80,1.09)),(80,(.48,-.80,1.09)),(94,(0,-.72,1.10)),(112,(0,-.2,1.1)),(124,(0,1.2,1.36)),(134,(0,2.1,1.55)),(146,(0,3.6,1.2))]
foc=O.new('焦点',None);SC.collection.objects.link(foc)
r=random.Random(77);cam.rotation_mode='QUATERNION';pq=None;D_=cam.data.dof;D_.use_dof=True
def nz(f,k,rate):return noise.noise((f/30*rate+k*5.1,k*9.7,3.3))
for f in range(0,N+2):
    p=pos(f);tg=body(f)[0]+Vector(S._hermite(LK,f)) if f>GRIP else bodyM(f)@Vector(S._hermite(LK,f))
    d=(tg-p).normalized();u=sm(142,188,f)
    if u:
        e=(Vector((AIM.x,AIM.y,p.z-.062))-p).normalized();d=d.lerp(e,u).normalized()
    ht=hit(f)*(1 if f<60 else 0);rev=sm(56,62,f)*(1-sm(88,96,f));wind=sm(126,142,f)*(1-sm(150,185,f));thr=sm(88,91,f)*math.exp(-max(0,f-90)/12)
    A=.004*ht+.0016*rev+.0035*wind+.0045*thr;R=.010*ht+.0035*rev+.012*wind+.010*thr
    p=p+Vector((nz(f,1,.6)*.010+nz(f,2,11)*A*1.6,nz(f,3,.6)*.008+nz(f,4,11)*A+.016*hit(f),nz(f,5,.6)*.008+nz(f,6,13)*A*1.6))
    q=d.to_track_quat('-Z','Y')@Euler((nz(f,7,.7)*.012+nz(f,8,12)*R*1.3-.010*ht,nz(f,9,.6)*.012+nz(f,10,11)*R*1.3,nz(f,11,.5)*.012+nz(f,12,9)*R*1.5+math.radians(-1.6)*sm(56,66,f)*(1-sm(86,100,f)))).to_quaternion()
    if pq and q.dot(pq)<0:q.negate()
    pq=q.copy();cam.location=p;cam.rotation_quaternion=q;cam.keyframe_insert('location',frame=f);cam.keyframe_insert('rotation_quaternion',frame=f)
    cam.data.lens=S._hermite(LE,f)[0];cam.data.keyframe_insert('lens',frame=f)
    k=sm(187,210,f);z0=(bodyM(f)@Vector(S._hermite(FC,f)));dd=q@Vector((0,0,-1));z1=(z0-p).dot(dd);z2=(REST+Vector((0,0,.02))-p).dot(dd);z_=math.exp(math.log(max(.2,z1))*(1-k)+math.log(max(.2,z2))*k) if f>150 else max(.2,z1);foc.location=p+dd*z_;foc.keyframe_insert('location',frame=f)
S.linear(cam);S.linear(cam.data);S.linear(foc)

for n in('灯_路灯1','灯_路灯2','灯_路灯6','灯_路灯7'):O[n].data.energy*=.45
Z.show('飘雪_近',138)
look.wear(1.0,skip=('petal','玫瑰','leaf','念珠_旧银','橙','orange'))
h1=look.haze(.0035,box=((-9,-60,0),(9,9,9)))
h2=look.haze(.008,box=((-.56,-.60,.45),(.56,3.35,1.70)));h2.parent=R0
look.lowkey(key=['扫光','帘缝白光','街灯进风挡','黄灯进窗','挡位小灯','D的光','仪表映轮','帘背光','路灯流','尾灯光','灯_后厢','灯_路灯1','灯_路灯2','灯_路灯6','灯_路灯7','灯_红灯','灯_丰田黄','TORCH','近光'],fill=.1)
look.camera(cam,focus=foc,frames=(1,N),depth=.30)
for f in [*range(163,N,6),N]:
    SC.frame_set(f);v=D_.aperture_fstop;k=sm(160,190,f);D_.aperture_fstop=max(1.8,v*(1-.80*k));D_.keyframe_insert('aperture_fstop',frame=f)
SC.frame_set(1)
T.finish(cam)
