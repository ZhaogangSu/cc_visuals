"""render script"""
import bpy, math, os, sys, json, random
import numpy as np
from mathutils import Vector as V, Matrix, noise
from mathutils.bvhtree import BVHTree
Z1=V((0,0,1))
ROOT=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..'))
sys.path[:0]=[ROOT+'/cluster/lib',ROOT+'/cluster/takes/26-08']
import text3d as T, path as PA
BED=os.environ.get('BED',ROOT+'/cluster/sets/carlyle_bedroom.blend'); OUT=os.environ.get('OUT',ROOT+'/cluster/sets/city_end.blend')
bpy.ops.wm.open_mainfile(filepath=BED); D=bpy.data; S=bpy.context.scene; R=random.Random(268)
G=-95.0; CARL=(-3.66,20.0,-11.95,12.05)

KILL=['主卧_斗柜杂物','主卧_花','主卧_门','床上碎东西','薯片','餐盘A_烤鸡牛排','餐盘B_鸡汤面','机位','主卧_随手物','灯_天光','主卧_床尾凳']
for c in KILL:
    c=D.collections.get(c)
    if c:
        for o in list(c.objects): D.objects.remove(o)
        D.collections.remove(c)
KP=('外_公园地面','外_树','外_松','外_水库','外_湖','外_路')
for o in list(D.objects):
    n=o.name
    if n.startswith('外_') and not n.startswith(KP): D.objects.remove(o)
    elif n in('黑色小手机','充电线','插座板','充电头','书1','书2'): pass
    elif n.startswith(('西窗1','西帘1杆头','青花瓶','座机')) and n in('西窗1锁','青花瓶'): D.objects.remove(o)
for c in ('主卧_门',):
    if c in D.collections: D.collections.remove(D.collections[c])
MAIN=D.collections.new('城市'); S.collection.children.link(MAIN)
HOME=D.collections.new('床上_尾声'); S.collection.children.link(HOME)

class NT:
    def __init__(s,t): s.t=t; s.N=t.nodes; s.L=t.links
    def n(s,k,**a):
        x=s.N.new(k)
        for q,v in a.items(): setattr(x,q,v)
        return x
    def put(s,sock,v):
        if isinstance(v,bpy.types.NodeSocket): s.L.new(v,sock)
        elif v is not None: sock.default_value=v
    def m(s,op,a,b=None,c=None,clamp=False):
        x=s.n('ShaderNodeMath',operation=op,use_clamp=clamp)
        for i,v in enumerate((a,b,c)): s.put(x.inputs[i],v)
        return x.outputs[0]
    def v(s,op,a,b=None,out=0):
        x=s.n('ShaderNodeVectorMath',operation=op); s.put(x.inputs[0],a)
        if b is not None: s.put(x.inputs[3] if op=='SCALE' else x.inputs[1],b)
        return x.outputs[out]
    def mix(s,f,a,b,k='RGBA',blend='MIX'):
        x=s.n('ShaderNodeMix',data_type=k,blend_type=blend) if k=='RGBA' else s.n('ShaderNodeMix',data_type=k)
        i={'RGBA':(0,6,7,2),'FLOAT':(0,2,3,0)}[k]; s.put(x.inputs[i[0]],f)
        for q,w in((i[1],a),(i[2],b)): s.put(x.inputs[q],(*w,1) if isinstance(w,tuple) and len(w)==3 else w)
        return x.outputs[i[3]]
    def ss(s,x,a,b,c=0.,d=1.):
        q=s.n('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP'); s.put(q.inputs[0],x)
        for i,w in enumerate((a,b,c,d)): s.put(q.inputs[i+1],w)
        return q.outputs[0]
    def xyz(s,x):
        q=s.n('ShaderNodeSeparateXYZ'); s.put(q.inputs[0],x); return q.outputs
    def com(s,x=0.,y=0.,z=0.):
        q=s.n('ShaderNodeCombineXYZ')
        for i,w in enumerate((x,y,z)): s.put(q.inputs[i],w)
        return q.outputs[0]
    def att(s,name): return s.n('ShaderNodeAttribute',attribute_name=name)
    def noise(s,vec,scale=5.,detail=2.,dim='3D',w=None):
        q=s.n('ShaderNodeTexNoise',noise_dimensions=dim); s.put(q.inputs['Vector'],vec) if vec is not None else None; q.inputs['Scale'].default_value=scale; q.inputs['Detail'].default_value=detail
        if w is not None: s.put(q.inputs['W'],w)
        return q.outputs[0]
    def wn(s,vec,dim='3D'):
        q=s.n('ShaderNodeTexWhiteNoise',noise_dimensions=dim); s.put(q.inputs['Vector'],vec); return q
    def ramp(s,f,pts):
        q=s.n('ShaderNodeValToRGB'); s.put(q.inputs[0],f); e=q.color_ramp.elements
        while len(e)<len(pts): e.new(.5)
        for i,(p,c) in enumerate(pts): e[i].position=p; e[i].color=(*c,1)
        return q.outputs[0]
    def grp(s,g,**a):
        q=s.n('ShaderNodeGroup'); q.node_tree=g
        for k,v in a.items(): s.put(q.inputs[k],v)
        return q
def group(name,ins,outs):
    g=D.node_groups.new(name,'ShaderNodeTree')
    for n,t in ins: g.interface.new_socket(n,in_out='INPUT',socket_type='NodeSocket'+t)
    for n,t in outs: g.interface.new_socket(n,in_out='OUTPUT',socket_type='NodeSocket'+t)
    q=NT(g); return g,q,q.n('NodeGroupInput').outputs,q.n('NodeGroupOutput').inputs

TM,q,i,o=group('时刻',[],[('帧','Float'),('天色','Float'),('灯','Float'),('雪幕','Float')])
for k,(n,v) in enumerate([('帧',1),('天色',0),('灯',0),('雪幕',0)]):
    x=q.n('ShaderNodeValue',name=n); x.outputs[0].default_value=v; q.L.new(x.outputs[0],o[k])

SK,q,i,o=group('天色组',[('方向','Vector')],[('Color','Color')])
d=q.xyz(q.v('NORMALIZE',i[0])); z=q.m('ADD',q.m('MULTIPLY',d[2],1.),.0,clamp=True); tm=q.grp(TM).outputs
w=q.ss(q.m('MULTIPLY',d[0],-1.),-.3,1.)
day=q.ramp(z,[(0,(.30,.31,.38)),(.045,(.42,.37,.42)),(.11,(.52,.42,.43)),(.2,(.42,.42,.50)),(.42,(.20,.30,.48)),(1,(.08,.14,.30))])
day=q.mix(w,day,q.ramp(z,[(0,(1.5,.62,.22)),(.12,(1.2,.66,.36)),(.35,(.48,.47,.52)),(1,(.10,.17,.34))]))
dus=q.ramp(z,[(0,(.052,.058,.092)),(.04,(.060,.062,.100)),(.10,(.024,.030,.060)),(.35,(.0095,.016,.042)),(1,(.003,.006,.020))])
dus=q.mix(w,dus,q.ramp(z,[(0,(.30,.12,.07)),(.045,(.17,.080,.062)),(.13,(.040,.036,.055)),(.3,(.014,.021,.048)),(1,(.003,.006,.020))]))
nig=q.ramp(z,[(0,(.030,.0155,.0088)),(.022,(.0150,.0092,.0070)),(.05,(.0072,.0060,.0062)),(.10,(.0040,.0038,.0042)),(.3,(.0012,.0014,.0020)),(1,(.0004,.0005,.0009))])
c=q.mix(q.ss(tm[1],0.,1.),day,dus); c=q.mix(q.ss(tm[1],1.,2.),c,nig); q.L.new(c,o[0])

AI,q,i,o=group('空气',[('Shader','Shader')],[('Shader','Shader')])
cd=q.n('ShaderNodeCameraData').outputs[2]; pos=q.n('ShaderNodeNewGeometry').outputs['Position']; pz=q.xyz(pos); tm=q.grp(TM).outputs
h_=q.m('SUBTRACT',pz[2],G); low=q.m('EXPONENT',q.m('DIVIDE',h_,-170.)); den=q.m('ADD',.000030,q.m('MULTIPLY',low,.00020))
drift=q.noise(q.v('ADD',q.v('MULTIPLY',pos,(.00035,.00035,.003)),q.com(q.m('MULTIPLY',tm[0],.00025),0.,0.)),1.,3.); den=q.m('MULTIPLY',den,q.mix(q.ss(drift,.3,.7),.45,1.75,'FLOAT')); den=q.m('MULTIPLY',den,q.m('ADD',.6,tm[3]))
f=q.m('SUBTRACT',1.,q.m('EXPONENT',q.m('MULTIPLY',q.m('MULTIPLY',cd,den),-1.)))
inc=q.v('SCALE',q.n('ShaderNodeNewGeometry').outputs['Incoming'],-1.); dx=q.xyz(inc); sky=q.grp(SK); q.put(sky.inputs[0],q.com(dx[0],dx[1],.012))
em=q.n('ShaderNodeEmission'); q.L.new(sky.outputs[0],em.inputs[0])
lp=q.n('ShaderNodeLightPath').outputs; f=q.m('MULTIPLY',f,q.m('MAXIMUM',lp['Is Camera Ray'],lp['Is Glossy Ray']))
mx=q.n('ShaderNodeMixShader'); q.put(mx.inputs[0],f); q.L.new(i[0],mx.inputs[1]); q.L.new(em.outputs[0],mx.inputs[2]); q.L.new(mx.outputs[0],o[0])
def mat(name):
    m=D.materials.new(name); m.use_nodes=True; m.node_tree.nodes.clear(); return m,NT(m.node_tree)
def done(m,q,sh,air=True,samp='NONE'):
    o=q.n('ShaderNodeOutputMaterial')
    if air: g=q.grp(AI); q.L.new(sh,g.inputs[0]); sh=g.outputs[0]
    q.L.new(sh,o.inputs[0]); m.cycles.emission_sampling=samp; return m
def wrap(m):
    q=NT(m.node_tree)
    for o in [x for x in q.N if x.type=='OUTPUT_MATERIAL' and x.is_active_output]:
        l=o.inputs[0].links[0].from_socket; g=q.grp(AI); q.L.new(l,g.inputs[0]); q.L.new(g.outputs[0],o.inputs[0])
        for l in list(o.inputs['Displacement'].links): q.L.remove(l)
def seen(q,e,s=1.):
    """render script"""
    lp=q.n('ShaderNodeLightPath').outputs; return q.m('MULTIPLY',e,q.m('MAXIMUM',lp['Is Camera Ray'],lp['Is Glossy Ray']))
def bsdf(q,col,rough=.8,normal=None):
    b=q.n('ShaderNodeBsdfPrincipled'); q.put(b.inputs['Base Color'],(*col[:3],1) if isinstance(col,tuple) else col); q.put(b.inputs['Roughness'],rough)
    if normal is not None: q.put(b.inputs['Normal'],normal)
    return b
def emis(q,b,col,st): q.put(b.inputs['Emission Color'],(*col[:3],1) if isinstance(col,tuple) else col); q.put(b.inputs['Emission Strength'],st)
def ontime(q,on,ph,fr):
    """render script"""
    a=q.ss(fr,on,q.m('ADD',on,5.)); k=q.ss(fr,q.m('ADD',on,5.),q.m('ADD',on,26.)); nz=q.noise(None,.33,0.,'1D',q.m('ADD',fr,q.m('MULTIPLY',ph,977.)))
    fl=q.mix(k,q.ss(nz,.42,.56),1.,'FLOAT'); br=q.m('ADD',.86,q.m('MULTIPLY',q.m('SINE',q.m('ADD',q.m('MULTIPLY',fr,q.m('ADD',.02,q.m('MULTIPLY',ph,.05))),q.m('MULTIPLY',ph,60.))),.14))
    dip=q.ss(q.noise(None,.045,1.,'1D',q.m('ADD',fr,q.m('MULTIPLY',ph,5311.))),.24,.33,.35,1.)
    return q.m('MULTIPLY',q.m('MULTIPLY',a,fl),q.m('MULTIPLY',br,dip))

def m_facade():
    m,q=mat('城_楼面'); uv=q.att('uv').outputs['Vector']; A=q.att('A'); a=q.xyz(A.outputs['Vector']); sty=q.att('sty').outputs['Fac']; tint,lit,seed=a[0],a[1],a[2]; dark=q.att('dark').outputs['Fac']; tm=q.grp(TM).outputs; fr=tm[0]
    u=q.xyz(uv); cx,cy=q.m('FLOOR',u[0]),q.m('FLOOR',u[1]); fx,fy=q.m('FRACT',u[0]),q.m('FRACT',u[1]); r=q.wn(q.com(cx,cy,q.m('MULTIPLY',seed,317.))); rc=q.xyz(r.outputs['Color']); r0=r.outputs['Value']
    hw=q.mix(sty,.2,.36,'FLOAT'); ax=q.m('ABSOLUTE',q.m('SUBTRACT',fx,.5)); ay=q.m('ABSOLUTE',q.m('SUBTRACT',fy,.52))
    win=q.m('MULTIPLY',q.ss(ax,q.m('ADD',hw,.015),q.m('SUBTRACT',hw,.015)),q.ss(ay,.285,.255)); bar=q.ss(ay,.012,.024); mul=q.ss(ax,.012,.024); pane=q.m('MULTIPLY',win,q.mix(sty,bar,mul,'FLOAT'))
    pane=q.m('MULTIPLY',pane,q.m('GREATER_THAN',cy,-.5))
    fl=q.wn(q.com(cy,q.m('MULTIPLY',seed,91.),3.)).outputs['Value']; coln=q.wn(q.com(cx,q.m('MULTIPLY',seed,53.),7.)).outputs['Value']; ison=q.m('LESS_THAN',q.m('ADD',r0,q.m('MULTIPLY',q.m('LESS_THAN',coln,.33),q.m('SUBTRACT',1.,sty))),q.mix(sty,lit,q.m('MULTIPLY',lit,q.mix(q.m('LESS_THAN',fl,.42),.35,2.6,'FLOAT')),'FLOAT')); on=q.m('ADD',q.m('ADD',150.,q.m('MULTIPLY',rc[1],110.)),q.m('MULTIPLY',q.noise(q.v('MULTIPLY',q.n('ShaderNodeNewGeometry').outputs['Position'],(1.,1.,0.)),.0016,2.),150.))
    k=q.m('MULTIPLY',ison,ontime(q,on,rc[2],fr))
    warm=q.ramp(rc[0],[(0,(1,.30,.07)),(.22,(1,.47,.17)),(.42,(1,.64,.34)),(.58,(1,.82,.60)),(.72,(.95,.96,1)),(.82,(.62,.84,.95)),(.88,(.22,.40,1)),(.93,(.30,.48,1)),(.97,(1,.36,.26))]); warm=q.mix(q.m('MULTIPLY',sty,.62),warm,(1,.90,.74))
    room=q.m('MULTIPLY',q.mix(q.ss(fy,.3,.8),.45,1.25,'FLOAT'),q.mix(q.ss(ax,.1,.24),1.25,.6,'FLOAT')); room=q.m('MULTIPLY',room,q.m('ADD',.12,q.m('MULTIPLY',q.m('POWER',rc[1],3.),2.5))); r3=q.xyz(q.wn(q.com(cx,cy,q.m('ADD',q.m('MULTIPLY',seed,71.),11.))).outputs['Color']); bl=q.m('GREATER_THAN',fy,q.mix(r3[0],.28,1.25,'FLOAT')); cu=q.m('GREATER_THAN',ax,q.mix(r3[1],.03,.42,'FLOAT')); room=q.m('MULTIPLY',room,q.m('MULTIPLY',q.mix(bl,1.,.16,'FLOAT'),q.mix(q.m('MULTIPLY',cu,q.m('SUBTRACT',1.,sty)),1.,.30,'FLOAT')))
    e=q.m('MULTIPLY',q.m('MULTIPLY',q.m('MULTIPLY',pane,k),room),q.m('MULTIPLY',tm[2],q.mix(sty,2.6,2.1,'FLOAT')))
    pos=q.n('ShaderNodeNewGeometry').outputs['Position']; h=q.m('SUBTRACT',q.xyz(pos)[2],G); st=q.m('MULTIPLY',q.m('EXPONENT',q.m('DIVIDE',h,-9.)),q.m('MULTIPLY',tm[2],q.m('MULTIPLY',q.m('POWER',tint,2.),q.m('MULTIPLY',.85,q.ss(q.noise(pos,.006,2.),.42,.68)))))
    wall=q.ramp(tint,[(0,(.42,.38,.32)),(.22,(.50,.47,.41)),(.4,(.36,.30,.24)),(.55,(.27,.15,.10)),(.72,(.33,.20,.14)),(.86,(.24,.23,.23)),(1,(.55,.54,.52))]); wall=q.mix(q.m('ADD',.25,q.m('MULTIPLY',q.noise(pos,.35,5.),.6)),wall,(.07,.065,.06)); band=q.ss(q.m('ABSOLUTE',q.m('SUBTRACT',fy,.06)),.05,.03); wall=q.mix(q.m('MULTIPLY',band,.35),wall,(.6,.6,.62))
    bw=bsdf(q,wall,.85); emis(q,bw,(1,.5,.2),seen(q,q.m('MULTIPLY',st,.5))); gl=bsdf(q,(.012,.014,.018),.08); emis(q,gl,warm,seen(q,e))
    x=q.n('ShaderNodeMixShader'); q.put(x.inputs[0],pane); q.L.new(bw.outputs[0],x.inputs[1]); q.L.new(gl.outputs[0],x.inputs[2]); return done(m,q,x.outputs[0])
def m_plain(name,col,rough=.85,noisec=None,scale=.4):
    m,q=mat(name); pos=q.n('ShaderNodeNewGeometry').outputs['Position']; c=(*col,1) if noisec is None else q.mix(q.ss(q.noise(pos,scale,4.),.45,.62),col,noisec); return done(m,q,bsdf(q,c,rough).outputs[0])
def m_roof():
    m,q=mat('城_屋顶雪'); pos=q.n('ShaderNodeNewGeometry').outputs['Position']; tm=q.grp(TM).outputs; sd=q.att('A').outputs['Vector']; r=q.wn(q.v('MULTIPLY',sd,(91.,57.,33.))).outputs['Value']
    n=q.m('ADD',q.m('MULTIPLY',q.noise(pos,.16,8.),.7),q.m('MULTIPLY',q.noise(pos,1.1,5.),.3)); e0=q.m('ADD',.26,q.m('MULTIPLY',r,.18)); c=q.mix(q.m('MINIMUM',q.m('MAXIMUM',q.m('MULTIPLY',q.m('SUBTRACT',n,e0),6.),0.),1.),(.07,.068,.066),q.mix(q.noise(pos,.5,4.),(.42,.44,.47),(.68,.70,.74)))
    h=q.m('SUBTRACT',q.xyz(pos)[2],G); g=q.m('MULTIPLY',q.m('EXPONENT',q.m('DIVIDE',h,-26.)),q.mix(q.ss(q.noise(pos,.03,2.),.35,.65),.06,1.,'FLOAT')); b=bsdf(q,c,.9); emis(q,b,q.mix(1.,c,(1,.44,.14),blend='MULTIPLY'),seen(q,q.m('MULTIPLY',g,q.m('MULTIPLY',tm[2],.20)))); return done(m,q,b.outputs[0])
def m_flood():
    m,q=mat('城_泛光'); c=q.att('col').outputs['Color']; p=q.xyz(q.att('on').outputs['Vector']); tm=q.grp(TM).outputs; pos=q.n('ShaderNodeNewGeometry').outputs['Position']; b=bsdf(q,(.35,.33,.3),.7); emis(q,b,c,seen(q,q.m('MULTIPLY',q.m('MULTIPLY',p[2],ontime(q,p[0],p[1],tm[0])),q.m('MULTIPLY',tm[2],q.mix(q.noise(pos,.12,3.),.5,1.1,'FLOAT'))))); return done(m,q,b.outputs[0])
def m_trail():
    m,q=mat('灯_走过的路'); p=q.xyz(q.att('on').outputs['Vector']); fr=q.grp(TM).outputs[0]; d=q.m('SUBTRACT',fr,p[0]); e=q.m('MULTIPLY',q.m('GREATER_THAN',d,0.),q.m('ADD',q.m('MULTIPLY',q.m('EXPONENT',q.m('DIVIDE',d,-16.)),3.2),p[2])); x=q.n('ShaderNodeEmission'); x.inputs[0].default_value=(1,.40,.07,1); q.put(x.inputs[1],seen(q,e)); return done(m,q,x.outputs[0])
def m_street():
    m,q=mat('城_街'); u=q.xyz(q.att('uv').outputs['Vector']); tm=q.grp(TM).outputs; fr=tm[0]; cl=q.att('A').outputs['Fac']
    au=q.m('ABSOLUTE',u[0]); pos=q.n('ShaderNodeNewGeometry').outputs['Position']; base=q.mix(q.ss(au,.62,.72),q.mix(q.noise(pos,.3,4.),(.035,.036,.04),(.12,.125,.14)),(.62,.65,.7))
    lamp=q.m('POWER',q.m('ADD',.5,q.m('MULTIPLY',.5,q.m('COSINE',q.m('MULTIPLY',u[1],2*math.pi/28)))),5.) if 1 else q.m('POWER',q.m('ADD',.5,q.m('MULTIPLY',.5,q.m('COSINE',q.m('MULTIPLY',u[1],2*math.pi/28)))),2.); gl=q.m('MULTIPLY',q.m('ADD',.25,lamp),q.ss(au,1.1,.3))
    led=q.wn(q.com(q.m('FLOOR',q.m('MULTIPLY',cl,7.7)),0.,0.)).outputs['Value']; E_=q.mix(q.m('MULTIPLY',gl,q.mix(q.ss(q.noise(pos,.004,2.),.35,.6),.10,.36,'FLOAT')),(0,0,0),q.mix(q.ss(q.m('ADD',led,q.m('MULTIPLY',q.noise(pos,.0009,1.),.5)),.62,.72),(1.,.40,.10),(1.,.76,.50)))
    def cars(lane,sp,col,seed):
        v=q.m('ADD',u[1],q.m('MULTIPLY',fr,sp/30)); c=q.m('FLOOR',q.m('DIVIDE',v,17.)); f=q.m('MULTIPLY',q.m('SUBTRACT',q.m('FRACT',q.m('DIVIDE',v,17.)),.5),17.); r=q.wn(q.com(c,seed,cl)).outputs['Value']
        g=q.m('EXPONENT',q.m('MULTIPLY',q.m('ADD',q.m('POWER',q.m('DIVIDE',f,.8),2.),q.m('POWER',q.m('DIVIDE',q.m('SUBTRACT',q.m('ABSOLUTE',q.m('SUBTRACT',u[0],lane)),.055),.028),2.)),-1.)); g=q.m('ADD',g,q.m('MULTIPLY',.10,q.m('EXPONENT',q.m('MULTIPLY',q.m('ADD',q.m('POWER',q.m('DIVIDE',q.m('SUBTRACT',f,3.),2.6),2.),q.m('POWER',q.m('DIVIDE',q.m('SUBTRACT',u[0],lane),.07),2.)),-1.)))); return q.m('MULTIPLY',g,q.m('LESS_THAN',r,.42)),col
    for a in ((-.42,11,(1,.92,.75),1.3),(-.14,13,(1,.92,.75),2.3),(.14,-12,(1,.05,.015),3.3),(.42,-10,(1,.05,.015),4.3)):
        g,c=cars(*a); E_=q.mix(1.,E_,q.mix(q.m('MULTIPLY',g,1.),(0,0,0),tuple(6.*z_ for z_ in c)),blend='ADD')
    b=bsdf(q,base,.55); emis(q,b,E_,seen(q,q.m('MULTIPLY',tm[2],.55))); return done(m,q,b.outputs[0])
def m_points(flat=False):
    m,q=mat('灯_点'+('远' if flat else '')); c=q.att('col').outputs['Color']; p=q.xyz(q.att('on').outputs['Vector']); tm=q.grp(TM).outputs; u=q.xyz(q.att('uv').outputs['Vector']); r2=q.m('ADD',q.m('POWER',u[0],2.),q.m('POWER',u[1],2.))
    e=q.n('ShaderNodeEmission'); q.L.new(c,e.inputs[0]); q.put(e.inputs[1],seen(q,q.m('MULTIPLY',q.m('MULTIPLY',ontime(q,p[0],p[1],tm[0]),p[2]),tm[2])))
    if flat: return done(m,q,e.outputs[0])
    a=q.n('ShaderNodeMixShader'); q.put(a.inputs[0],q.m('ADD',q.ss(r2,.17,.07),q.m('MULTIPLY',q.m('POWER',q.ss(r2,1.,0.),3.),.16),clamp=True)); q.L.new(q.n('ShaderNodeBsdfTransparent').outputs[0],a.inputs[1]); q.L.new(done_air(q,e.outputs[0]),a.inputs[2]); return done(m,q,a.outputs[0],air=False)
def done_air(q,sh): g=q.grp(AI); q.L.new(sh,g.inputs[0]); return g.outputs[0]
def m_pool():
    m,q=mat('灯_雪上光圈'); u=q.xyz(q.att('uv').outputs['Vector']); p=q.xyz(q.att('on').outputs['Vector']); tm=q.grp(TM).outputs; r2=q.m('ADD',q.m('POWER',u[0],2.),q.m('POWER',u[1],2.)); g=q.m('MULTIPLY',q.m('EXPONENT',q.m('MULTIPLY',r2,-4.5)),q.ss(r2,1.,.7))
    e=q.n('ShaderNodeEmission'); q.L.new(q.att('col').outputs['Color'],e.inputs[0]); q.put(e.inputs[1],seen(q,q.m('MULTIPLY',q.m('MULTIPLY',g,ontime(q,p[0],p[1],tm[0])),q.m('MULTIPLY',tm[2],p[2]))))
    a=q.n('ShaderNodeAddShader'); q.L.new(e.outputs[0],a.inputs[0]); q.L.new(q.n('ShaderNodeBsdfTransparent').outputs[0],a.inputs[1]); return done(m,q,a.outputs[0],air=False)
def m_river():
    m,q=mat('城_河'); pos=q.n('ShaderNodeNewGeometry').outputs['Position']; fr=q.grp(TM).outputs[0]; b=q.n('ShaderNodeBump'); b.inputs['Strength'].default_value=.35; b.inputs['Distance'].default_value=1.
    q.L.new(q.noise(q.v('ADD',q.v('MULTIPLY',pos,(.03,.09,.02)),q.com(0.,q.m('MULTIPLY',fr,.004),q.m('MULTIPLY',fr,.012))),1.,4.),b.inputs['Height']); fl=q.v('ADD',pos,q.com(0.,q.m('MULTIPLY',fr,-.05),0.)); ic=q.m('MULTIPLY',q.ss(q.noise(fl,.012,6.),.53,.57),q.ss(q.noise(fl,.0016,3.),.46,.62)); s=bsdf(q,q.mix(ic,(.004,.006,.009),(.24,.27,.31)),q.mix(ic,.10,.65,'FLOAT'),b.outputs[0]); return done(m,q,s.outputs[0])
def m_room():
    """render script"""
    m,q=mat('卡_窗里'); u=q.xyz(q.att('uv').outputs['Vector']); p=q.xyz(q.att('on').outputs['Vector']); tm=q.grp(TM).outputs; ax=q.m('ABSOLUTE',q.m('SUBTRACT',u[0],.5)); wv=q.m('ADD',.75,q.m('MULTIPLY',.25,q.m('SINE',q.m('MULTIPLY',ax,95.))))
    cw=q.m('ADD',.18,q.m('MULTIPLY',p[1],.16)); cur=q.ss(ax,cw,q.m('ADD',cw,.02)); r2=q.m('ADD',q.m('POWER',q.m('SUBTRACT',u[0],q.m('ADD',.3,q.m('MULTIPLY',p[1],.4))),2.),q.m('POWER',q.m('SUBTRACT',u[1],.3),2.))
    g=q.m('ADD',q.m('MULTIPLY',q.m('EXPONENT',q.m('MULTIPLY',r2,-22.)),1.7),q.mix(u[1],.3,.75,'FLOAT')); g=q.mix(cur,g,q.m('MULTIPLY',wv,.55),'FLOAT')
    col=q.mix(p[1],(1,.42,.13),(1,.66,.36)); b=bsdf(q,q.mix(cur,(.02,.02,.025),(.4,.36,.3)),.25); emis(q,b,col,seen(q,q.m('MULTIPLY',q.m('MULTIPLY',g,ontime(q,p[0],p[1],tm[0])),q.m('MULTIPLY',p[2],1.2)))); return done(m,q,b.outputs[0])
def m_brick():
    m,q=mat('卡_白砖'); pos=q.n('ShaderNodeNewGeometry').outputs['Position']; p=q.xyz(pos); br=q.n('ShaderNodeTexBrick'); q.put(br.inputs['Vector'],q.com(q.m('ADD',p[0],p[1]),p[2],0.)); br.inputs['Scale'].default_value=1; br.inputs['Brick Width'].default_value=.215; br.inputs['Row Height'].default_value=.075; br.inputs['Mortar Size'].default_value=.006
    br.inputs['Color1'].default_value=(.62,.58,.50,1); br.inputs['Color2'].default_value=(.52,.48,.42,1); br.inputs['Mortar'].default_value=(.33,.31,.28,1)
    st=q.noise(q.v('MULTIPLY',pos,(1.2,1.2,.12)),1.,4.); c=q.mix(q.ss(st,.45,.75,0.,.55),br.outputs[0],(.2,.18,.16)); b=bsdf(q,c,.85); bu=q.n('ShaderNodeBump'); bu.inputs['Distance'].default_value=.006; q.L.new(br.outputs['Fac'],bu.inputs['Height']); bu.invert=True; q.L.new(bu.outputs[0],b.inputs['Normal'])
    return done(m,q,b.outputs[0])
def m_crown():
    m,q=mat('卡_绿铜顶'); pos=q.n('ShaderNodeNewGeometry').outputs['Position']; z=q.xyz(pos)[2]; tm=q.grp(TM).outputs; c=q.mix(q.ss(q.noise(pos,.8,4.),.4,.62),(.10,.30,.22),(.55,.36,.12)); b=bsdf(q,c,.45); b.inputs['Metallic'].default_value=.4
    e=q.m('MULTIPLY',q.ss(z,78.,47.,.35,1.),q.m('MULTIPLY',tm[2],.75)); emis(q,b,q.mix(.45,c,(1,.62,.25)),seen(q,q.m('MULTIPLY',e,1.4))); return done(m,q,b.outputs[0])
M=dict(fac=m_facade(),roof=m_roof(),stone=m_plain('城_石檐',(.52,.49,.43),.8),wood=m_plain('城_水塔木',(.10,.07,.05),.9),steel=m_plain('城_铁架',(.03,.03,.033),.6),street=m_street(),yard=m_plain('城_地',(.10,.10,.11),.9,(.42,.45,.5),.03),
       flood=m_flood(),trail=m_trail(),pts=m_points(),ptf=m_points(True),pool=m_pool(),river=m_river(),room=m_room(),brick=m_brick(),crown=m_crown(),snow=m_plain('城_窗台雪',(.8,.84,.9),.95))
def redo(name,build):
    m=D.materials.get(name)
    if not m: return
    m.node_tree.nodes.clear(); build(m,NT(m.node_tree))
def b_snow(m,q):
    pos=q.n('ShaderNodeNewGeometry').outputs['Position']; n=q.noise(pos,.05,6.); t=q.noise(pos,.6,4.); c=q.mix(q.ss(n,.38,.66),(.13,.14,.16),(.44,.47,.52)); c=q.mix(q.ss(t,.60,.72),c,(.10,.095,.09)); bu=q.n('ShaderNodeBump'); bu.inputs['Distance'].default_value=.5; q.L.new(t,bu.inputs['Height']); done(m,q,bsdf(q,c,.9,bu.outputs[0]).outputs[0])
def b_tree(m,q,c0=(.030,.024,.019),k=.55):
    g=q.n('ShaderNodeNewGeometry'); up=q.xyz(g.outputs['Normal'])[2]; done(m,q,bsdf(q,q.mix(q.m('MULTIPLY',q.ss(up,.45,.85),k),c0,(.55,.58,.62)),.9).outputs[0])
def b_ice(m,q):
    pos=q.n('ShaderNodeNewGeometry').outputs['Position']; n=q.ss(q.noise(pos,.018,7.),.44,.56); done(m,q,bsdf(q,q.mix(n,(.012,.016,.02),(.30,.33,.37)),q.mix(n,.12,.7,'FLOAT')).outputs[0])
def b_path(m,q):
    pos=q.n('ShaderNodeNewGeometry').outputs['Position']; done(m,q,bsdf(q,q.mix(q.noise(pos,.4,4.),(.03,.03,.032),(.22,.23,.25)),.6).outputs[0])
for n,b in (('外_雪地',b_snow),('外_公园路',b_path),('外_水库',b_ice),('外_马路',b_path),('外_树枝',b_tree),('外_常绿',lambda m,q:b_tree(m,q,(.010,.018,.011),.8))): redo(n,b)

class Mesh:
    def __init__(s,name,mats): s.name=name; s.mats=mats; s.v=[]; s.f=[]; s.mi=[]; s.uv=[]; s.A=[]; s.dark=[]; s.col=[]; s.on=[]
    def q(s,pts,mi=0,uv=((0,0),(1,0),(1,1),(0,1)),A=(0,0,0,0),dark=0,col=None,on=None):
        n=len(s.v); s.v+=pts; s.f.append(tuple(range(n,n+len(pts)))); s.mi.append(mi); s.uv+=list(uv)[:len(pts)] if len(uv)>=len(pts) else [(0,0)]*len(pts); s.A.append(A); s.dark.append(dark)
        if col is not None: s.col.append(col); s.on.append(on)
    def make(s,col=MAIN):
        me=D.meshes.new(s.name); me.from_pydata([tuple(p) for p in s.v],[],s.f);
        for m in s.mats: me.materials.append(M[m])
        me.polygons.foreach_set('material_index',s.mi); nl=len(me.loops)
        a=me.attributes.new('uv','FLOAT2','CORNER'); a.data.foreach_set('vector',np.array(s.uv,dtype=np.float32).ravel())
        A_=np.array(s.A,dtype=np.float32); a=me.attributes.new('A','FLOAT_VECTOR','FACE'); a.data.foreach_set('vector',A_[:,:3].ravel()); a=me.attributes.new('sty','FLOAT','FACE'); a.data.foreach_set('value',A_[:,3].copy())
        a=me.attributes.new('dark','FLOAT','FACE'); a.data.foreach_set('value',np.array(s.dark,dtype=np.float32))
        if s.col:
            a=me.attributes.new('col','FLOAT_VECTOR','FACE'); a.data.foreach_set('vector',np.array(s.col,dtype=np.float32).ravel()); a=me.attributes.new('on','FLOAT_VECTOR','FACE'); a.data.foreach_set('vector',np.array(s.on,dtype=np.float32).ravel())
        me.update(); o=D.objects.new(s.name,me); col.objects.link(o); print('网格',s.name,len(s.f)); return o
    def box(s,x0,x1,y0,y1,z0,z1,mi,bottom=False,**k):
        p=[V((x,y,z)) for z in(z0,z1) for x,y in((x0,y0),(x1,y0),(x1,y1),(x0,y1))]
        for f in ((0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7))+(((3,2,1,0),) if bottom else ()): s.q([p[i] for i in f],mi,**k)

AVE=[('五',-183,15),('麦',-22,11),('公园',110,20),('列',215,10),('三',330,14),('二',520,14),('一',720,14),('约',900,11)]
AVW=[-330,-480,-640,-800,-960,-1130,-1300,-1480]
XS=[(-160,-33),(-11,90),(130,205),(225,316),(344,506),(534,706),(734,889),(911,1075)]
XW=[(-316,-198),(-466,-344),(-626,-494),(-786,-654),(-946,-814),(-1116,-974),(-1286,-1144),(-1466,-1314),(-1660,-1494)]
YS=lambda k:-37+80.5*k
def lerp(tab,y):
    for (a,u),(b,v) in zip(tab,tab[1:]):
        if a<=y<=b: return u+(v-u)*(y-a)/(b-a)
    return tab[0][1] if y<tab[0][0] else tab[-1][1]
EX=lambda y:lerp([(-6700,-250),(-6000,250),(-5200,950),(-4500,1330),(-3800,1380),(-2700,1100),(2500,1100)],y); WX=lambda y:lerp([(-6700,-650),(-6200,-1100),(-5400,-1500),(-4500,-1700),(9000,-1700)],y)
def region(x,y):
    if WX(y)<x<EX(y) and -6650<y<1175 and not(x>560 and y>655): return 'P' if -1010<x<-203 and -1350<y<1010 else 'M'
    if x<-2900 and -9300<y: return 'J'
    if y<-9850 and y>-12500 and x<1720-(y+9850)*.25: return 'S'
    if y>1575 and x>-2000: return 'X'
    if y<1300 and y>-11200:
        sh=lerp([(-11200,3500),(-9800,2960),(-7500,1950),(-5600,1400),(-5000,1500)],y) if y<-5000 else EX(y)+265
        if x>sh and x<9000: return 'K'
    return 'W'
PTH=[PA.pos(f) for f in range(200,1081,8)]
def near_path(x,y,r): return any((x-p.x)**2+(y-p.y)**2<r*r for p in PTH)
CLR={'戴克高地':(190,260),'大桥':(0,0),'第八大道':(150,200),'鱼市场':(0,0),'教堂':(75,95),'美甲店':(0,0),'坚尼街':(120,150),'废车场':(130,170),'东139街':(80,110),'墓地':(62,80)}
def free(x,y,k=0):
    for n,p in PA.SP.items():
        if math.hypot(x-p.x,y-p.y)<CLR[n][k]: return False
    if abs(x-860)<190 and 640<y<760: return False
    return not(abs(x-728)<122 and 2232<y<3205)
B=[]; CB=[]
FLD=[]
def bld(x0,x1,y0,y1,h,lit=None,tint=None,sty=None,top=G):
    r=R.random(); lit=(r**1.8*.40+.03) if lit is None else lit; tint=R.random() if tint is None else tint; sty=(1. if h>75 and R.random()<.55 else 0.) if sty is None else sty
    b=dict(x0=x0,x1=x1,y0=y0,y1=y1,h=h,z0=top,tint=tint,lit=lit,sty=sty,seed=R.random(),zone=None)
    if x0>-170 and x1<720 and -420<y0<1180: B.append(b)
    else: CB.append(((x0+x1)/2,(y0+y1)/2,x1-x0,y1-y0,0.,top,h,tint,lit,b['seed'],sty))
    return b
def tower(x0,x1,y0,y1,h,lit=None,sty=None):
    if h>42 and R.random()<.7 and min(x1-x0,y1-y0)>16:
        a=h*R.uniform(.5,.85); b=bld(x0,x1,y0,y1,a,lit,None,sty); i=R.uniform(2,5); w=[i*R.choice((0,1)) for _ in range(4)]; w[0]=max(w[0],2); c=bld(x0+w[0],x1-w[1],y0+w[2],y1-w[3],h-a,b['lit'],b['tint'],b['sty'],G+a)
        if h>70 and R.random()<.6: e=(x1-x0)*.22; f=(y1-y0)*.22; bld(x0+e,x1-e,y0+f,y1-f,h*.09,.03,b['tint'],0.,G+h)
        c['top']=True
    else: b=bld(x0,x1,y0,y1,h,lit,None,sty); b['top']=True
def crown(x,y,w,h,z,col,st,on): FLD.append((x,y,w,h,z,col,st*.5,on))
def hgt(x,y,edge,ai):
    h=hgt_(x,y,edge,ai)
    if near_path(x,y,70) and y>560: h=min(h,R.uniform(18,27))
    if x>60 and -1400<y<1180: h=min(h,R.uniform(26,46))
    return h
def hgt_(x,y,edge,ai):
    u=R.random()
    if y>1010: return (R.uniform(16,27) if u<.88 else R.uniform(40,68)) if edge or u<.93 else 14
    if y>-1350:
        if x<-1010: return R.uniform(38,62) if edge and x>-1130 else R.uniform(16,30) if u<.75 else R.uniform(35,85)
        t=[(44,58),(18,44),(46,60),(24,56),(36,92),(28,80),(24,84),(30,82)][ai]; h=R.uniform(*t) if edge else (R.uniform(14,22) if ai<3 or u<.55 else R.uniform(20,50))
        return min(h,72) if -420<y<420 and x<330 else h
    if y>-3400:
        if x>450 or x<-1130: return R.uniform(20,70) if u<.86 else R.uniform(80,125)
        k=math.exp(-((y+2100)/950)**2)*math.exp(-((x+280)/640)**2); h=R.uniform(35,95)+k*R.uniform(30,160)*(1.35 if edge else .7); return h+k*R.uniform(50,160) if u<.16 else h
    if y>-5250: return R.uniform(15,34) if u<.88 else R.uniform(40,85)
    k=math.exp(-((y+6000)/480)**2)*math.exp(-((x+150)/480)**2); return R.uniform(20,50)+k*R.uniform(40,190)+(k*90 if u<.12 else 0)
TOW=[(-150,-2300,58,300,1),(150,-1950,34,262,1),(-420,-1470,20,425,1),(-300,-1390,17,395,1),(-60,-1500,24,420,1),(-560,-1560,30,300,1),(-640,-2050,44,265,1),(-230,-1980,50,325,1),(60,-2120,50,390,1),(-1180,-2700,48,360,1),(-1090,-2850,44,290,1),(-260,-5950,52,415,1),(-120,-6080,44,300,1),(80,-6020,38,275,1),(-30,-5800,40,245,1),(200,-1720,30,215,1),(-380,-1900,40,240,1)]
def intow(x0,x1,y0,y1): return any(x1>x-w/2-4 and x0<x+w/2+4 and y1>y-w/2-4 and y0<y+w/2+4 for x,y,w,h,_ in TOW)
for ai,(xa,xb) in enumerate(XS+XW):
    for k in range(-82,112):
        y0,y1=YS(k)+9,YS(k+1)-9; ym=(y0+y1)/2; xm=(xa+xb)/2
        if any(region(x,y)!='M' for x in(xa,xb) for y in(y0,y1)) or not free(xm,ym): continue
        if ai==1 and k==0: continue
        fine=xb<600 and xa>-170 and -1050<y0<520; xs=[]
        def put(x0_,x1_,a,b_,h,t):
            if intow(x0_,x1_,a,b_): return
            (tower if h>42 else bld)(x0_,x1_,a,b_,h);
        for e in(0,1):
            w=R.uniform(24,34); xa_,xb_=(xa,xa+w) if e==0 else (xb-w,xb); y=y0
            while y<y1-8:
                d=R.choice((R.uniform(16,30),y1-y)); d=y1-y if y1-y-d<14 else d; put(xa_,xb_,y,y+d-.05,hgt(xa_,ym,True,min(ai,7)),1); y+=d
        x=xa+34.1
        while x<xb-36:
            w=R.uniform(7,11) if fine and ai<3 else R.uniform(14,34); w=min(w,xb-34.1-x)
            if w<5: break
            for s_ in(0,1):
                h=hgt(x,ym,False,min(ai,7)); dd=R.uniform(18,27); put(x,x+w-.05,*((y0,y0+dd) if s_ else (y1-dd,y1)),h,0)
            x+=w
for x,y,w,h,s_ in TOW:
    n=3 if w>30 else 1; z=G
    for i in range(n):
        ww=w*(1-.2*i); hh=h*((.5,.32,.18)[i] if n==3 else 1.); bld(x-ww/2,x+ww/2,y-ww/2,y+ww/2,hh,R.choice((.07,.12,.17,.26)),.86,1.,z); z+=hh
    if s_ and w>30: crown(x,y,w*.42,h*.05,z,R.choice(((1,.86,.68),(1,.72,.42),(.75,.88,1),(1,.93,.82))),R.uniform(.35,.8),R.uniform(300,430))
crown(-150,-2300,30,32,G+300,(1,.80,.55),.75,352); crown(-150,-2300,15,26,G+332,(1,.86,.66),1.0,352); crown(-150,-2300,4,60,G+358,(1,.9,.8),.8,352); crown(150,-1950,18,34,G+262,(.95,.97,1),.7,372); crown(150,-1950,8,26,G+296,(.95,.97,1),.9,372); crown(-260,-5950,10,110,G+415,(.8,.9,1),.6,420)

GRID=[]; CL2=[]; TANK=[]
def clut(p,w,d,ang,h):
    ca,sa=math.cos(ang),math.sin(ang); at=lambda u,v:(p[0]+u*ca-v*sa,p[1]+u*sa+v*ca)
    CL2.append((*at(R.uniform(-.25,.25)*w,R.uniform(-.2,.2)*d),R.uniform(2.6,4.2),R.uniform(2.6,5),ang,G+h,R.uniform(2.3,3.2),R.random()*.8,0.,R.random(),0.))
    for _ in range(R.randrange(1,4)): CL2.append((*at(R.uniform(-.42,.42)*w,R.uniform(-.4,.4)*d),R.uniform(.5,1.1),R.uniform(.5,1.6),ang,G+h,R.uniform(.8,2.),.62,0.,R.random(),0.))
    for u,v,ww,dd in ((0,d/2-.15,w,.3),(0,-d/2+.15,w,.3),(w/2-.15,0,.3,d),(-w/2+.15,0,.3,d)): CL2.append((*at(u,v),ww,dd,ang,G+h,.9,.62,0.,.5,0.))
    if h>13 and R.random()<.2: TANK.append((*at(R.uniform(-.2,.2)*w,R.uniform(-.25,.25)*d),G+h,R.uniform(1.5,2.)))
def district(name,ang,cx,cy,bx,by,x0,x1,y0,y1,seg):
    ca,sa=math.cos(ang),math.sin(ang); W_=lambda u,v:(cx+u*ca-v*sa,cy+u*sa+v*ca); L=max(x1-x0,y1-y0)*.8; nu,nv=int(L/bx),int(L/by)
    for i in range(-nu,nu+1):
        for j in range(-nv,nv+1):
            X,Y=W_(i*bx,j*by)
            if not(x0<X<x1 and y0<Y<y1) or region(X,Y)!=name: continue
            c=[W_(i*bx+a*bx/2,j*by+b_*by/2) for a,b_ in((-1,-1),(1,-1),(1,1),(-1,1))]
            if any(region(*p)!=name for p in c): continue
            GRID.append((ang,bx,by,X,Y,c,name))
            if not free(X,Y):
                if min(math.hypot(X-p.x,Y-p.y) for p in PA.SP.values())<60: continue
            v=noise.noise(V((X*.0011,Y*.0011,3.7))); park=noise.noise(V((X*.0016+9,Y*.0016,8.1)))>.42
            if park: continue
            ind=v<-.38; proj=v>.44
            if proj:
                for _ in range(3):
                    p=W_(i*bx+R.uniform(-.3,.3)*bx,j*by+R.uniform(-.3,.3)*by)
                    if free(*p): CB.append((*p,R.uniform(14,20),R.uniform(34,52),ang+R.choice((0,math.pi/2)),G,R.uniform(36,62),.6,R.uniform(.05,.2),R.random(),0.))
                continue
            if ind:
                p=W_(i*bx,j*by); CB.append((*p,bx*R.uniform(.5,.8),by*R.uniform(.5,.8),ang,G,R.uniform(6,12),.86,.01,R.random(),1.)) if free(*p) else None; continue
            a=-bx/2+9
            while a<bx/2-14:
                w=R.uniform(.6,1.4)*seg
                for s_ in(-1,1):
                    dd=R.uniform(13,20); p=W_(i*bx+a+w/2,j*by+s_*(by/2-8-dd/2)); h=R.uniform(7,13) if R.random()<.90 else R.uniform(16,30)
                    if name=='X': h=R.uniform(12,21) if R.random()<.9 else R.uniform(30,55)
                    if name=='X' and near_path(*p,120): h=min(h,R.uniform(12,18))
                    if a+w<bx/2-6 and free(*p) and region(*p)==name:
                        tt=R.random()*.8; CB.append((*p,w-.1,dd,ang,G,h,tt,R.random()**2*.26,R.random(),0.))
                        if name=='X' and near_path(*p,420): clut(p,w,dd,ang,h)
                a+=w+(R.uniform(3,9) if R.random()<.25 else 0)
district('X',0.,823,2360,190,80,-900,2600,1575,3500,17)
district('K',-.08,1500,0,200,84,1300,4800,-1500,1300,24); district('K',.32,1500,-3000,200,84,1300,5200,-5200,-1500,34); district('K',-.42,3000,-7000,230,95,1300,6200,-11200,-5200,50); district('K',.1,6000,-2000,260,110,4800,8600,-9000,1300,70)
district('J',.24,-4000,-3000,260,120,-8200,-2900,-9300,1500,80); district('S',-.3,-500,-10800,260,120,-5000,1750,-12500,-9850,80)

_PY=[(PA.pos(f).y,PA.pos(f).z-G) for f in range(600,1081,4)]
APT=[]
for x_,y_,w_,d_,h_ in PA.APT: APT.append((x_,y_,w_-1.,d_-1.,h_))
for L_ in (CB,CL2): L_[:]=[b for b in L_ if not any(abs(b[0]-a[0])<(b[2]+a[2])/2 and abs(b[1]-a[1])<(b[3]+a[3])/2 for a in APT)]
TANK[:]=[t for t in TANK if not any(abs(t[0]-a[0])<a[2]/2+3 and abs(t[1]-a[1])<a[3]/2+3 for a in APT)]

_T=[(PA.SP[n],hw,zt,[PA.pos(f) for f in range(fr,1081,40)]) for n,hw,zt,fr in (('鱼市场',175,3.,640),('教堂',50,6.,700),('墓地',45,5.,740),('东139街',60,24.,610),('第八大道',50,50.,555),('坚尼街',40,60.,500),('废车场',110,58.,445),('大桥',700,105.,385),('戴克高地',150,95.,335))]
def cap(x,y,h):
    if h<9 or (y<-1000 and x<350): return h
    for T_,hw,zt,ps in _T:
        for p in ps:
            t=(p.y-y)/(p.y-T_.y)
            if .02<t<.985 and abs(p.x+(T_.x-p.x)*t-x)<hw*t+14: h=min(h,max(4.5,((p.z-G)*(1-t)+zt*t)*.93-1))
    return h
for i,b in enumerate(CB):
    if b[1]>-3500 and b[5]==G and abs(b[0]-600)<1200: CB[i]=(*b[:6],cap(b[0],b[1],b[6]),*b[7:])
for b in B:
    if b['z0']==G: b['h']=cap((b['x0']+b['x1'])/2,(b['y0']+b['y1'])/2,b['h'])
_t={(round(b[0],2),round(b[1],2)):b[6] for b in CB}
_nr=[b for b in CB if near_path(b[0],b[1],460) and b[1]>1560]
def under(x,y,z): return any(abs(x-b[0])<b[2]/2+1 and abs(y-b[1])<b[3]/2+1 and z>b[5]+b[6]+.3 for b in _nr)
CL2[:]=[c for c in CL2 if not under(c[0],c[1],c[5])]; TANK[:]=[t for t in TANK if not under(t[0],t[1],t[2])]
for i,(x_,y_,w_,d_,h_) in enumerate(APT):
    CB.append((x_,y_,w_,d_,0.,G,h_,.15+.1*i%.6,.16,R.random(),0.)); clut((x_,y_),w_,d_,0.,h_)
    TANK[:]=[t for t in TANK if abs(t[0]-x_)>w_/2+2 or abs(t[1]-y_)>d_/2+2]
print('近楼',len(B),'远盒',len(CB),'街格',len(GRID))

CT=Mesh('城_楼群',['fac','roof','stone','wood']);
def wall(b,sd,near):
    x0,x1,y0,y1,z0,z1=b['x0'],b['x1'],b['y0'],b['y1'],b['z0'],b['z0']+b['h']+(1. if near else .4); a,c={'w':((x0,y1),(x0,y0)),'s':((x0,y0),(x1,y0)),'e':((x1,y0),(x1,y1)),'n':((x1,y1),(x0,y1))}[sd]; L=math.hypot(c[0]-a[0],c[1]-a[1]); H=z1-z0
    cw=2.6 if b['sty']<.5 else 3.4; ch=3.2; nx=max(1,round(L/cw)); base=(z1-1.2)-ch*round((H-1.2)/ch); P=lambda u,v:V((a[0]+(c[0]-a[0])*u/L,a[1]+(c[1]-a[1])*u/L,z0+v)); U=lambda u,v:(u/L*nx+R0,(z0+v-base)/ch); R0=0
    A=(b['tint'],b['lit'],b['seed']+{'w':0,'s':.11,'e':.23,'n':.37}[sd],b['sty'])
    us,vs,zn=[0,L],[0,H],None
    if b.get('zone') and b['zone'][0]==sd:
        w=b['zone'][1]; m=w['s']*.45; h0=w['o'].z-z0; zn=(max(.01,round((L/2-w['w']/2-m)/(L/nx))*L/nx),min(L-.01,round((L/2+w['w']/2+m)/(L/nx))*L/nx),max(.01,h0-w['hh']/2-m),min(H-.01,h0+w['hh']/2+m)); us=[0,zn[0],zn[1],L]; vs=[0,zn[2],zn[3],H]
    for i in range(len(us)-1):
        for j in range(len(vs)-1):
            p=[(us[i],vs[j]),(us[i+1],vs[j]),(us[i+1],vs[j+1]),(us[i],vs[j+1])]; CT.q([P(*k) for k in p],0,[U(*k) for k in p],A,1 if zn and i==1 and j==1 else 0)
def cyl(m,x,y,z0,z1,r0,r1,mi,n=10):
    p=[(math.cos(2*math.pi*i/n),math.sin(2*math.pi*i/n)) for i in range(n)]
    for i in range(n): a,b_=p[i],p[(i+1)%n]; m.q([V((x+a[0]*r0,y+a[1]*r0,z0)),V((x+b_[0]*r0,y+b_[1]*r0,z0)),V((x+b_[0]*r1,y+b_[1]*r1,z1)),V((x+a[0]*r1,y+a[1]*r1,z1))],mi)
for b in B:
    near=b['x0']<560 and -900<b['y0']<900; x0,x1,y0,y1=b['x0'],b['x1'],b['y0'],b['y1']; zt=b['z0']+b['h']
    for sd in ('w','s','e','n') if near else (('w','s') if b['x0']>-150 else ('w','s','e')): wall(b,sd,near)
    CT.q([V((x0,y0,zt)),V((x1,y0,zt)),V((x1,y1,zt)),V((x0,y1,zt))],1)
    if near:
        if b['h']>10 and b['sty']<.5:
            e=.7; CT.box(x0-e,x0+.35,y0-e,y1+(e if False else 0),zt+.35,zt+1.25,2,True); CT.box(x0+.35,x1,y0-e,y0+.35,zt+.35,zt+1.25,2,True)
        if b.get('top') or b['h']<24:
            w,d=x1-x0,y1-y0
            if w>9 and d>12:
                bx,by=x0+w*R.uniform(.35,.6),y0+d*R.uniform(.3,.6); CT.box(bx,bx+min(6,w*.35),by,by+min(5,d*.3),zt,zt+R.uniform(2.8,4.5),2)
                for _ in range(R.randrange(4)): ax,ay=x0+w*R.uniform(.12,.85),y0+d*R.uniform(.12,.85); CT.box(ax,ax+1.6,ay,ay+1.2,zt,zt+1.3,2)
            if b['h']>26 and R.random()<.6 and not b.get('sign') and w>9:
                tx,ty=x0+w*R.uniform(.55,.8),y0+d*R.uniform(.2,.8); r=R.uniform(1.6,2.2); zb=zt+R.uniform(3,6)
                for sx in(-1,1):
                    for sy in(-1,1): CT.box(tx+sx*r*.6-.12,tx+sx*r*.6+.12,ty+sy*r*.6-.12,ty+sy*r*.6+.12,zt,zb,3)
                cyl(CT,tx,ty,zb,zb+4.2,r,r*.96,3); cyl(CT,tx,ty,zb+4.2,zb+5.8,r*1.06,.05,1)
CT.make()

def cloud(name,rows):
    a=np.array(rows,dtype=np.float64); n=len(a); x,y,w,d,an,z,h,t,l,s,st=a.T; c,q_=np.cos(an),np.sin(an); sx=np.array([-1,1,1,-1])*.5; sy=np.array([-1,-1,1,1])*.5
    X=x[:,None]+(sx*w[:,None])*c[:,None]-(sy*d[:,None])*q_[:,None]; Y=y[:,None]+(sx*w[:,None])*q_[:,None]+(sy*d[:,None])*c[:,None]; v=np.zeros((n,8,3)); v[:,:4,0]=X; v[:,4:,0]=X; v[:,:4,1]=Y; v[:,4:,1]=Y; v[:,:4,2]=z[:,None]; v[:,4:,2]=(z+h)[:,None]
    F=np.array([(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)]); fi=(np.arange(n)[:,None,None]*8+F[None]).reshape(-1); me=D.meshes.new(name); me.vertices.add(n*8); me.vertices.foreach_set('co',v.astype(np.float32).ravel()); me.loops.add(n*20); me.loops.foreach_set('vertex_index',fi.astype(np.int32)); me.polygons.add(n*5); me.polygons.foreach_set('loop_start',np.arange(0,n*20,4,dtype=np.int32)); me.materials.append(M['fac']); me.materials.append(M['roof']); me.polygons.foreach_set('material_index',np.tile(np.array([0,0,0,0,1],dtype=np.int32),n))
    cw=np.where(st>.5,3.4,2.7); nw=np.maximum(1,np.round(w/cw)); nd=np.maximum(1,np.round(d/cw)); nh=np.maximum(1,np.round(h/3.2)); uv=np.zeros((n,5,4,2));
    for f,nn in enumerate((nw,nd,nw,nd)): uv[:,f,1,0]=nn; uv[:,f,2,0]=nn; uv[:,f,2,1]=nh; uv[:,f,3,1]=nh
    k=me.attributes.new('uv','FLOAT2','CORNER'); k.data.foreach_set('vector',uv.astype(np.float32).ravel()); A=np.zeros((n,5,4),dtype=np.float32); A[...,0]=t[:,None]; A[...,1]=l[:,None]; A[...,2]=s[:,None]+np.array([0,.11,.23,.37,0]); A[...,3]=st[:,None]; k=me.attributes.new('A','FLOAT_COLOR','FACE') if False else me.attributes.new('A','FLOAT_VECTOR','FACE'); k.data.foreach_set('vector',A[...,:3].ravel()); k=me.attributes.new('sty','FLOAT','FACE'); k.data.foreach_set('value',A[...,3].ravel())
    k=me.attributes.new('dark','FLOAT','FACE'); k.data.foreach_set('value',np.zeros(n*5,dtype=np.float32)); me.update(calc_edges=True); me.validate(); o=D.objects.new(name,me); MAIN.objects.link(o); print('网格',name,n*5)
cloud('城_远楼',CB); cloud('城_屋顶杂物',CL2)
TK=Mesh('城_水塔',['wood','roof','steel'])
def tank(x,y,z,r,n=14,leg=3.4):
    for sx in(-1,1):
        for sy in(-1,1): TK.box(x+sx*r*.62-.1,x+sx*r*.62+.1,y+sy*r*.62-.1,y+sy*r*.62+.1,z,z+leg,2)
    for zz in(.35,.98):
        for sx in(-1,1): TK.box(x-r*.66,x+r*.66,y+sx*r*.62-.07,y+sx*r*.62+.07,z+leg*zz-.12,z+leg*zz,2,True); TK.box(x+sx*r*.62-.07,x+sx*r*.62+.07,y-r*.66,y+r*.66,z+leg*zz-.12,z+leg*zz,2,True)
    cyl(TK,x,y,z+leg,z+leg+r*2.1,r,r*.97,0,n); cyl(TK,x,y,z+leg+r*2.1,z+leg+r*2.75,r*1.07,.06,1,n)
    for k_ in range(6): cyl(TK,x,y,z+leg+r*(.15+.36*k_),z+leg+r*(.15+.36*k_)+.05,r+.03,r+.03,2,n)
for x,y,z,r in TANK: tank(x,y,z,r,10)
TK.make()

SM=Mesh('城_街道',['street','yard','river'])
def land(pts,z=-.25): SM.q([V((x,y,G+z)) for x,y in pts],1,[(0,0)]*len(pts))
ys=[-6650,-6200,-5400,-5200,-4500,-3800,-2700]; land([(EX(y),y) for y in ys]+[(1100,650),(560,660),(560,1180),(-1700,1180)]+[(WX(y),y) for y in reversed(ys)],-.5)
land([(-12000,-9300),(-2900,-9300),(-2900,9000),(-12000,9000)]); land([(-9000,-12500),(2380,-12500),(1720,-9850),(-9000,-9850)])
ks=[-11200,-9800,-7500,-5600,-5000]; land([(3500,-11200),(14000,-11200),(14000,1300),(1365,1300),(1365,-2700),(1645,-3800),(1595,-4500),(1500,-5000),(1400,-5600),(1950,-7500),(2960,-9800)])
land([(-2000,1560),(14000,1560),(14000,12500),(-2000,12500)])
land([(1178,-900),(1225,-900),(1225,650),(1178,650)],.6)
SM.q([V((-16000,-22000,G-3)),V((16000,-22000,G-3)),V((16000,13000,G-3)),V((-16000,13000,G-3))],2)
def strip(ax,c,w,a,b,cl,z=.05):
    p=[(c-w,a),(c+w,a),(c+w,b),(c-w,b)]; uv=[(-1,a),(1,a),(1,b),(-1,b)]
    if ax=='x': p=[(q_[1],q_[0]) for q_ in p]
    P_=[V((*q_,G+z)) for q_ in p]
    if ax=='x': P_.reverse(); uv.reverse()
    SM.q(P_,0,uv,(cl,)*4)
def seg(p,q_,w,cl,z=.05):
    d=V((q_[0]-p[0],q_[1]-p[1],0)); L=d.length; n=V((d.y,-d.x,0))/L*w; a=V((*p,G+z)); b=V((*q_,G+z)); v0=p[0]*d.x/L+p[1]*d.y/L; SM.q([a-n,a+n,b+n,b-n],0,[(-1,v0),(1,v0),(1,v0+L),(-1,v0+L)],(cl,)*4)
def runs(f,a,b,st=80):
    out=[]; s_=None; t=a
    while t<=b:
        if f(t):
            if s_ is None: s_=t
        elif s_ is not None: out.append((s_,t)); s_=None
        t+=st
    if s_ is not None: out.append((s_,b))
    return out
for n_,(x,w) in enumerate([(a[1],a[2]) for a in AVE]+[(x,13) for x in AVW]):
    for a,b in runs(lambda y:region(x,y)=='M' or (n_==0 and region(x-25,y)=='P'),-6650,9000): strip('y',x,w,a,b,n_*.137,.12 if n_ else 3.2)
strip('y',-1000,12,-1350,1010,.77,3.)
for k_ in range(-82,112):
    for a,b in runs(lambda x:region(x,YS(k_))=='M',-1700,1400,40): strip('x',YS(k_),11 if k_%8==0 else 7,a,b,.5+(k_%23)*.029)
for i_,(ang,bx_,by_,X,Y,c,nm) in enumerate(GRID):
    s1=.31+(round(X/400)%7)*.11
    if nm=='X' and abs(X-728)<215 and 2190<Y<3245 and (abs(c[0][0]+c[2][0]-1456)/2<122 or True): continue
    seg(c[0],c[1],6.5 if round(Y/by_)%5 else 11,s1,.02); seg(c[1],c[2],6.5 if round(X/bx_)%4 else 12,s1+.05,.04)
strip('y',728,7.4,2344,3190,.31,.24)
HW_=[[(EX(y)-14,y) for y in range(-6400,650,300)],[(WX(y)+16,y) for y in range(-6500,1100,400)],[(1190,3250),(1150,3750),(1900,4050),(3000,4250),(4500,5000),(6800,5600)],[(1420,1200),(1500,900),(1900,-800),(2100,-2600),(1800,-4200),(1720,-5600),(2300,-7300),(3150,-9200),(3300,-10100)],[(-3050,3000),(-3100,2000),(-3150,-2000),(-3600,-5000),(-4300,-9200)],[(3300,1280),(3900,900),(5200,-600),(7600,-2400)]]
for i_,p in enumerate(HW_):
    for a,b in zip(p,p[1:]): seg(a,b,15,.93-.09*i_,.5)
SM.make()

import bmesh
for o in [o for o in D.objects if o.name.startswith(('外_公园地面','外_树群','外_松群','外_路','外_水库'))]:
    bm=bmesh.new(); bm.from_mesh(o.data); mw=o.matrix_world
    bmesh.ops.delete(bm,geom=[f for f in bm.faces if (mw@f.calc_center_median()).y>1000 and '水库' not in o.name],context='FACES'); bm.to_mesh(o.data); bm.free()

import bmesh
for o in [o for o in D.objects if o.name.startswith(('外_公园地面','外_树群','外_松群','外_路'))]:
    n=o.copy(); n.data=o.data.copy(); n.name=o.name+'_南'; o.users_collection[0].objects.link(n); W0=o.matrix_world.copy(); bm=bmesh.new(); bm.from_mesh(n.data); bmesh.ops.transform(bm,matrix=W0,verts=bm.verts)
    for v in bm.verts: v.co.y=-1400-v.co.y
    bmesh.ops.delete(bm,geom=[f for f in bm.faces if min(v.co.y for v in f.verts)<-1352],context='FACES'); bmesh.ops.reverse_faces(bm,faces=bm.faces); bm.to_mesh(n.data); bm.free(); n.matrix_world=Matrix()
    if o.instance_type=='FACES':
        for ch in o.children: c=ch.copy(); (ch.users_collection[0]).objects.link(c); c.parent=n; c.matrix_parent_inverse=ch.matrix_parent_inverse

CA=Mesh('卡莱尔',['brick','stone','crown','roof','room','snow','fac']); x0,x1,y0,y1=CARL; FL=3.35; NF=(-22,13)
def side(P,cols,L,hole=lambda i,n:False,nb=None):
    """render script"""
    ed=[0]+[(a+b)/2 for a,b in zip(cols,cols[1:])]+[L]
    for n in range(*NF):
        zb=n*FL-.78+.78-1.0+.0; z0_=n*FL-.6; z1_=z0_+FL; a,b=n*FL+.78,n*FL+2.48
        for i,c in enumerate(cols):
            l,r=c-.7,c+.7; Q=lambda u0,u1,v0,v1,d=0,mi=0,**k:CA.q([P(u0,v0,d),P(u1,v0,d),P(u1,v1,d),P(u0,v1,d)],mi,**k)
            Q(ed[i],l,z0_,z1_); Q(r,ed[i+1],z0_,z1_); Q(l,r,z0_,a); Q(l,r,b,z1_)
            if hole(i,n): continue
            for u0,u1,s_ in((l,l,1),(r,r,-1)): CA.q([P(u0,a,0),P(u0,a,.16),P(u0,b,.16),P(u0,b,0)],1)
            CA.q([P(l,b,0),P(r,b,0),P(r,b,.16),P(l,b,.16)],1)
            lit=R.random()<.26; on=R.uniform(60,420); CA.q([P(l,a,.17),P(r,a,.17),P(r,b,.17),P(l,b,.17)],4,on=(on,R.random(),R.uniform(.12,.42) if lit else 0.),col=(1,1,1))
            for u0,u1,v0,v1 in((l,l+.06,a,b),(r-.06,r,a,b),(l,r,a,a+.07),(l,r,b-.06,b),(l,r,(a+b)/2-.03,(a+b)/2+.03)): Q(u0,u1,v0,v1,.12,1)
            for mi,(v0,v1,dd) in ((1,(a-.07,a-.01,-.12)),(5,(a-.01,a+R.uniform(.02,.08),-.1))):
                p=[P(l-.05,v0,dd),P(r+.05,v0,dd),P(r+.05,v1,dd),P(l-.05,v1,dd),P(l-.05,v1,.16),P(r+.05,v1,.16)]; CA.q(p[:4],mi); CA.q([p[3],p[2],p[5],p[4]],mi)

_q=CA.q
def q2(pts,mi=0,uv=((0,0),(1,0),(1,1),(0,1)),A=(0,0,0,0),dark=0,col=(1,1,1),on=(0,0,0)): _q(pts,mi,uv,A,dark,col,on)
CA.q=q2
wc=[-10.75+2.4*k_ for k_ in range(10)]
side(lambda u,z,d:V((x0+d,y1-u,z)),[y1-y for y in reversed(wc)],y1-y0,lambda i,n:n==0 and i in(4,5))
side(lambda u,z,d:V((x0+u,y0+d,z)),[1.8+2.5*k_ for k_ in range(9)],x1-x0)
zt=NF[1]*FL-.6; zb=NF[0]*FL-.6
side(lambda u,z,d:V((x1-d,y0+u,z)),[1.8+2.45*k_ for k_ in range(9)],y1-y0); side(lambda u,z,d:V((x1-u,y1-d,z)),[1.8+2.5*k_ for k_ in range(9)],x1-x0)
for z_ in (zt-FL*2-.2,zt-.5): CA.box(x0-.35,x1+.35,y0-.35,y1+.35,z_,z_+.55,1,True)
CA.q([V((x0,y0,zt+.01)),V((x1,y0,zt+.01)),V((x1,y1,zt+.01)),V((x0,y1,zt+.01))],3)
cx_,cy_=(x0+x1)/2,(y0+y1)/2; z_=zt
for r_,h_ in((9.6,7),(7.9,6)):
    n_=8; p=[(math.cos(math.pi/8+k_*math.pi/4)*r_*1.08,math.sin(math.pi/8+k_*math.pi/4)*r_*1.08) for k_ in range(8)]
    for k_ in range(8):
        a,b=p[k_],p[(k_+1)%8]; A_=V((cx_+a[0],cy_+a[1],z_)); B_=V((cx_+b[0],cy_+b[1],z_)); CA.q([A_,B_,B_+Z1*h_,A_+Z1*h_],0); d_=(B_-A_); nn=V((d_.y,-d_.x,0)).normalized()*.05
        for m_ in(.3,.7): c=A_+d_*m_+nn; t_=d_.normalized()*.75; CA.q([c-t_+Z1*1.6,c+t_+Z1*1.6,c+t_+Z1*(h_-1.2),c-t_+Z1*(h_-1.2)],4,on=(R.uniform(200,300),R.random(),1.1))
    CA.q([V((cx_+a[0],cy_+a[1],z_+h_)) for a in p],3,[(0,0)]*8); cyl(CA,cx_,cy_,z_+h_-.5,z_+h_+.1,r_*1.12,r_*1.12,1,8); z_+=h_
cyl(CA,cx_,cy_,z_,z_+10.5,7.4,1.5,2,8); cyl(CA,cx_,cy_,z_+10.5,z_+13,1.3,1.1,4,8); cyl(CA,cx_,cy_,z_+13,z_+16.5,1.4,.05,2,8); print('冠顶',z_+16.5)
for r_ in ((x0-0.02,60,y0-15,y1+20,G,-62),(26,88,y0-15,y1+20,-62,-28)):
    b=dict(x0=r_[0],x1=r_[1],y0=r_[2],y1=r_[3],z0=r_[4],h=r_[5]-r_[4],tint=.22,lit=.4,sty=0.,seed=R.random(),zone=None); CTb=CT; CT=Mesh('卡莱尔裙楼'+str(r_[5]),['fac','roof','stone','wood'])
    for sd in 'wsen': wall(b,sd,True)
    CT.q([V((b['x0'],b['y0'],r_[5])),V((b['x1'],b['y0'],r_[5])),V((b['x1'],b['y1'],r_[5])),V((b['x0'],b['y1'],r_[5]))],1); CT.make(); CT=CTb
CA.make()
Z1=V((0,0,1))

CAMS=[PA.pos(f) for f in range(240,1081,24)]; FR=list(range(240,1081,24)); EYE=PA.pos(1080)
PT=Mesh('灯_近处',['pts']); PF=Mesh('灯_远处',['ptf'])
SOD=(1,.36,.07); WRM=(1,.54,.21); LED=(1,.76,.50); CLD=(.82,.92,1.)
def pt(p,px,st,col,on,far=True):
    p=V(p); d=min([(c-p).length for c,f in zip(CAMS,FR) if f>=on and p.y<c.y+200] or [(EYE-p).length]); de=(EYE-p).length; s=max(.11,min(px*.00036*de,px*.00060*d)); boost=min(3.,max(1.,(px*.00036*de/s)**2*.6)); n=(EYE-p)/de; r=n.cross(Z1).normalized(); u=r.cross(n); m=PF if far else PT; k=1. if far else 2.6
    m.q([p-r*s*k-u*s*k,p+r*s*k-u*s*k,p+r*s*k+u*s*k,p-r*s*k+u*s*k],0,((-1,-1),(1,-1),(1,1),(-1,1)),col=col,on=(on,R.random(),st*boost*(GAIN if far else .8)*min(1.,6500/de)**.55))
GAIN=.34
def onat(x,y): return 185+120*(noise.noise(V((x*.0009,y*.0009,1.3)))*.5+.5)+R.uniform(0,30)
Z1=V((0,0,1))
def lampcol(x,y,m=False):
    v=noise.noise(V((x*.0013,y*.0013,5.))); return (R.choice((LED,LED,WRM)) if v>-.05 else SOD) if m else (R.choice((SOD,SOD,WRM)) if v<.12 else R.choice((LED,CLD,LED)))
for x,w in [(a[1],a[2]) for a in AVE]+[(x,13) for x in AVW]:
    y=-6600
    while y<8600:
        if region(x,y)=='M' and free(x,y): pt((x+R.choice((-1,1))*w*.8,y,G+9.5),R.uniform(.8,1.1),R.uniform(3,5.5),lampcol(x,y,True),onat(x,y))
        y+=R.uniform(28,40)
for k_ in range(-82,112):
    x=-1690
    while x<1380:
        if region(x,YS(k_))=='M' and free(x,YS(k_)): pt((x,YS(k_)+R.choice((-6,6)),G+8.5),R.uniform(.6,.95),R.uniform(2,4.),lampcol(x,YS(k_),True),onat(x,YS(k_)))
        x+=R.uniform(38,62)
for ang,bx_,by_,X,Y,c,nm in GRID:
    de=(V((X,Y,G))-EYE).length; st_=46 if de<9000 else 75 if de<14000 else 110
    for a,b in ((c[0],c[1]),(c[1],c[2])):
        L=math.hypot(b[0]-a[0],b[1]-a[1]); n=max(1,round(L/st_))
        for i in range(n):
            t=(i+R.uniform(.35,.65))/n; x,y=a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t
            if R.random()<.12+.45*(noise.noise(V((x*.002,y*.002,2.2)))>.05) or not free(x,y,1): continue
            pt((x,y,G+9),R.uniform(.6,1.05),R.uniform(1.8,4.2),lampcol(x,y),onat(x,y))
    if R.random()<.22:
        x,y=c[1];
        if free(x,y,1): pt((x,y,G+11),R.uniform(1.2,1.9),R.uniform(4,8),R.choice((CLD,LED,LED,WRM,(1,.12,.06),(.15,.45,1),(.2,1,.4))),onat(x,y))
for i_,p in enumerate(HW_):
    for a,b in zip(p,p[1:]):
        L=math.hypot(b[0]-a[0],b[1]-a[1]); n=int(L/34)
        for i in range(n):
            x,y=a[0]+(b[0]-a[0])*i/n,a[1]+(b[1]-a[1])*i/n
            if free(x,y): pt((x,y,G+12),.95,4.6,SOD if i_ in(0,3,4,6) else LED,300+i_*9+i*.5)
for b in CB:
    if b[6]>40 and R.random()<.5: pt((b[0]+R.uniform(-.4,.4)*b[2],b[1]+b[3]/2+.6,b[5]+b[6]*R.uniform(.4,.95)),.7,R.uniform(1.5,3.),R.choice((WRM,LED,CLD)),R.uniform(230,460))
def bridge(a,b,n,h1,z=42,col=(.88,.94,1),on=300,st=3.4):
    a,b=V(a),V(b)
    for i in range(n+1):
        t=i/n; p=a.lerp(b,t); k_=abs((t-.5)*2); zc=(h1-z)*(((k_/.6)**2) if k_<.6 else ((1-k_)/.4)**1.3)+z+4; pt((p.x,p.y,G+zc),.8,st,col,on+i*.5); pt((p.x,p.y,G+z),.8,2.6,SOD,on+R.random()*40)
    for t in(.2,.8):
        p=a.lerp(b,t); CTB.append((p.x,p.y,9,9,0.,G,h1,.9,0.,R.random(),0.))
        for q_ in range(7): pt((p.x,p.y+5,G+z+(h1-z)*q_/6),.9,2.4,(1,.72,.42),on+10)
        pt((p.x,p.y,G+h1+4),1.3,5,(1,.06,.03),on)
    SMB.append((a,b,z))
CTB=[];SMB=[]
bridge((1080,-1150,0),(1420,-1200,0),40,106,40,(1,.80,.55),286)
bridge((1010,1335,0),(1560,1240,0),30,74,31,(.90,.93,1),336)
cloud('城_桥塔',CTB); DK=Mesh('城_桥面',['steel'])
for a,b,z in SMB:
    d=(b-a).normalized(); n=V((d.y,-d.x,0))*9; zz=V((0,0,G+z)); DK.q([a-n+zz,a+n+zz,b+n+zz,b-n+zz],0)
DK.make()
for x,y,w,h,s_ in TOW: pt((x,y,G+h*1.06+14),1.3,6,(1,.05,.02),R.uniform(260,360))
PL=Mesh('灯_公园光圈',['pool'])
def lamp(x,y,on,c=WRM,k=1.):
    z=ground(x,y); pt((x,y,z+4.4),.8,5.,c,on,False); r=R.uniform(9,13); PL.q([V((x-r,y-r,z+.5)),V((x+r,y-r,z+.5)),V((x+r,y+r,z+.5)),V((x-r,y+r,z+.5))],0,((-1,-1),(1,-1),(1,1),(-1,1)),col=c,on=(on,R.random(),.34*k))
_pk=D.objects['外_公园地面']; _ps=D.objects['外_公园地面_南']
def ground(x,y):
    o=_pk if y>-700 else _ps; h=o.ray_cast(o.matrix_world.inverted()@V((x,y,200)),V((0,0,-1))); return (o.matrix_world@h[1]).z if h[0] else G
bpy.context.view_layer.update()
for o in [o for o in D.objects if o.name.startswith('外_路') and o.type=='MESH']:
    pv=None
    for v in list(o.data.vertices)[::2]:
        p=o.matrix_world@v.co
        if p.y>1000: continue
        if pv is None or (p-pv).length>38: lamp(p.x+2.5,p.y+2.5,235+(p.y+1350)*.02+R.uniform(0,60)); pv=p
for k_ in range(66): lamp(-201,-1340+k_*35,220+R.uniform(0,60),LED,.8); lamp(-1008,-1340+k_*35,240+R.uniform(0,60),SOD,.8)
for y_ in(-1150,-420,75,760):
    for k_ in range(24): lamp(-985+k_*34,y_+40*math.sin(k_*.26),250+k_*3,SOD)
PL.make(); PT.make(); PF.make()

TL=Mesh('灯_走过的路',['trail']); f=PA.ROUTE[0][0]; pv=None
while f<809:
    p=PA.car(f)
    if not PA.hidden(f) and (pv is None or (p-pv).length>24):
        d=min((PA.pos(g)-p).length for g in range(int(f),1081,60)); de=(EYE-p).length; s=max(.25,min(.00030*de,.0006*d)); n=(EYE-p)/de; r=n.cross(Z1).normalized(); u=r.cross(n); TL.q([p-r*s-u*s,p+r*s-u*s,p+r*s+u*s,p-r*s+u*s],0,col=(1,1,1),on=(f,0,.40)); pv=p
    f+=.12
TL.make()

def ball(name,loc,r,col,st,halo=4.5):
    m,q=mat(name); e=q.n('ShaderNodeEmission',name='亮'); e.inputs[0].default_value=(*col,1); e.inputs[1].default_value=st; done(m,q,e.outputs[0],air=False); me=D.meshes.new(name); import bmesh; bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=3,radius=r); bm.to_mesh(me); bm.free(); [setattr(p_,'use_smooth',True) for p_ in me.polygons]; me.materials.append(m); o=D.objects.new(name,me); MAIN.objects.link(o); o.location=loc; o.visible_diffuse=False
    if halo:
        m2,q=mat(name+'_晕'); e2=q.n('ShaderNodeEmission',name='亮'); e2.inputs[0].default_value=(*col,1); e2.inputs[1].default_value=0; f_=q.xyz(q.n('ShaderNodeLayerWeight').outputs['Facing'])[0] if False else q.m('POWER',q.m('SUBTRACT',1.,q.n('ShaderNodeLayerWeight').outputs['Facing']),3.); x=q.n('ShaderNodeMixShader'); q.put(x.inputs[0],q.m('MULTIPLY',f_,.10)); q.L.new(q.n('ShaderNodeBsdfTransparent').outputs[0],x.inputs[1]); q.L.new(e2.outputs[0],x.inputs[2]); done(m2,q,x.outputs[0],air=False); h_=D.objects.new(name+'_晕',me.copy()); h_.data.materials[0]=m2; MAIN.objects.link(h_); h_.parent=o; h_.scale=(halo,)*3; h_.visible_diffuse=h_.visible_shadow=False
    return o
ball('灵车灯',(0,0,0),1,(1,.45,.09),0,5.5)
pe=D.objects.new('飞机',None); MAIN.objects.link(pe)
for n_,p,r,c in(('飞机_红',(0,0,0),7,(1,.07,.03)),('飞机_白',(60,0,2),4,(1,.95,.9)),('飞机_翼',(12,42,1),3.5,(1,.07,.03))): ball(n_,p,r,c,0).parent=pe

wd=D.worlds.new('城_天'); wd.use_nodes=True; wd.node_tree.nodes.clear(); q=NT(wd.node_tree); S.world=wd
gc=q.n('ShaderNodeTexCoord').outputs['Generated']; sk=q.grp(SK); q.L.new(gc,sk.inputs[0]); tm=q.grp(TM).outputs; dz=q.xyz(gc); cl=q.noise(q.v('ADD',q.v('DIVIDE',gc,q.com(q.m('ADD',dz[2],.12),q.m('ADD',dz[2],.12),1.)),q.com(q.m('MULTIPLY',q.m('ADD',tm[0],q.m('MULTIPLY',q.ss(tm[0],90.,360.),1500.)),-.0006),0.,0.)),.9,6.)
cc=q.mix(q.m('MULTIPLY',q.ss(cl,q.mix(q.ss(tm[1],1.,1.7),.5,.43,'FLOAT'),q.mix(q.ss(tm[1],1.,1.7),.78,.64,'FLOAT')),q.ss(dz[2],.0,.05,.0,q.mix(q.ss(tm[1],1.,2.),.28,.88,'FLOAT'))),sk.outputs[0],q.mix(q.ss(tm[1],.3,1.6),(.62,.46,.5),q.mix(q.ss(dz[2],.02,.42),q.mix(q.ss(cl,.5,.8),(.0300,.0185,.0115),(.0185,.0125,.0088)),q.mix(q.ss(cl,.5,.8),(.0120,.0090,.0078),(.0070,.0060,.0058)))))
st=q.n('ShaderNodeTexVoronoi'); st.inputs['Scale'].default_value=150; q.L.new(gc,st.inputs[0]); sd=q.wn(st.outputs['Position']); tw_=q.m('ADD',.7,q.m('MULTIPLY',.3,q.m('SINE',q.m('ADD',q.m('MULTIPLY',tm[0],.12),q.m('MULTIPLY',sd.outputs['Value'],700.)))))
se=q.m('MULTIPLY',q.m('MULTIPLY',q.ss(st.outputs['Distance'],.085,.03),q.m('POWER',q.xyz(sd.outputs['Color'])[1],9.)),q.m('MULTIPLY',q.ss(dz[2],.06,.35),q.m('MULTIPLY',q.ss(tm[1],1.2,2.),q.m('MULTIPLY',tw_,.10))))
bg=q.n('ShaderNodeBackground',name='天'); q.L.new(q.mix(1.,cc,q.com(q.m('MULTIPLY',se,.8),q.m('MULTIPLY',se,.9),se),blend='ADD'),bg.inputs[0]); bg.inputs[1].default_value=1; q.L.new(bg.outputs[0],q.n('ShaderNodeOutputWorld').inputs[0]); wd.cycles.sampling_method='MANUAL'; wd.cycles.sample_map_resolution=256

def flat(name,col,st):
    m,q=mat(name); e=bsdf(q,tuple(x*.02 for x in col),.12); emis(q,e,col,st); return done(m,q,e.outputs[0],air=False,samp='AUTO')
def em(n): e=D.objects.new(n,None); HOME.objects.link(e); return e
def slab(name,w,h,d,r,mt,par,z=0,bev=.0012):
    c=D.curves.new(name,'CURVE'); c.dimensions='2D'; c.fill_mode='BOTH'; c.extrude=d/2; c.bevel_depth=bev; c.bevel_resolution=2; s=c.splines.new('POLY'); P_=[]
    for sx,sy,a0 in((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)):
        for k_ in range(7): a=math.radians(a0+15*k_); P_.append((sx*(w/2-r)+r*math.cos(a),sy*(h/2-r)+r*math.sin(a)))
    s.points.add(len(P_)-1)
    for p_,(x,y) in zip(s.points,P_): p_.co=(x,y,0,1)
    s.use_cyclic_u=True; o=D.objects.new(name,c); HOME.objects.link(o); o.parent=par; o.location.z=z; c.materials.append(mt); return o
def txt(name,s,font,size,x,y,z,mt,par,off=0):
    c=D.curves.new(name,'FONT'); c.body=s; c.font=T.font(font); c.size=size; c.align_x='CENTER'; c.align_y='CENTER'; c.offset=off; o=D.objects.new(name,c); HOME.objects.link(o); o.parent=par; o.location=(x,y,z); c.materials.append(mt); return o
def pbr(name,col,rough,metal=0.):
    m,q=mat(name); b=bsdf(q,col,rough); b.inputs['Metallic'].default_value=metal; return done(m,q,b.outputs[0],air=False)
tab=em('平板'); alu=pbr('平板_铝',(.35,.36,.38),.35,.9); blk=pbr('平板_黑边',(.004,.004,.005),.06)
TW,TH=.248,.178; slab('平板_壳',TW,TH,.006,.011,alu,tab); slab('平板_面',TW-.004,TH-.004,.0008,.01,blk,tab,.0043,.0003)
def rec(name,x0,x1,y0,y1,z,mt,par=tab):
    me=D.meshes.new(name); me.from_pydata([(x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z)],[],[(0,1,2,3)]); me.materials.append(mt); o=D.objects.new(name,me); HOME.objects.link(o); o.parent=par; return o
sw,sh=.116,.081; Z_=.0052
rec('图_底',-sw,sw,-sh,sh,Z_,flat('图_底色',(.30,.33,.36),.30)); wht=flat('图_路',(.85,.87,.9),.42); bk=flat('图_街区',(.42,.43,.42),.30); grn=flat('图_绿地',(.22,.42,.25),.28); box=flat('图_店',(.45,.62,.80),.55); ink=flat('图_字',(.02,.03,.05),.05); bdr=flat('图_店框',(.08,.20,.42),.25)

for nm,a in (('A',(-sw,-.052,.026,sh)),('B',(-.044,.040,.026,.081)),('C',(.052,sw,.026,sh)),('D',(-sw,-.052,-sh,-.036)),('E',(-.044,.040,-sh,-.036)),('F',(.052,sw,-sh,-.036))): rec('图_块'+nm,a[0],a[1],a[2],a[3],Z_+.0002,grn if nm=='F' else bk)
rec('图_149街',-sw,sw,-.034,-.006,Z_+.0003,wht); rec('图_149街线',-sw,sw,-.0204,-.0196,Z_+.0004,flat('图_线',(.95,.75,.3),.4))
rec('图_大道1',-.052,-.044,-sh,sh,Z_+.0003,wht); rec('图_大道2',.040,.052,-sh,sh,Z_+.0003,wht)
rec('图_店外框',-.0390,.0370,-.0040,.0560,Z_+.0005,bdr); rec('图_店里',-.0374,.0354,-.0024,.0544,Z_+.0006,box)
txt('图_Nail Salon','Nail Salon','NotoSansSC-Bold.otf',.0145,-.001,.0435,Z_+.0009,ink,tab); txt('图_街名','E 149th St','NotoSansSC-Bold.otf',.0085,.083,-.0135,Z_+.0009,flat('图_灰字',(.10,.11,.13),.1),tab)
dot=em('图_圆点'); dot.parent=tab; dot.location=(-.012,-.021,Z_+.0014); wg=flat('图_Wilson绿',(.10,1.,.03),1.1); wh=flat('图_白圈',(1,1,1),.6)
def disc(name,r,z,mt,par):
    n=40; me=D.meshes.new(name); me.from_pydata([(r*math.cos(a*2*math.pi/n),r*math.sin(a*2*math.pi/n),z) for a in range(n)],[],[tuple(range(n))]); me.materials.append(mt); o=D.objects.new(name,me); HOME.objects.link(o); o.parent=par; return o
halo,hq=mat('图_光晕'); e=hq.n('ShaderNodeEmission'); e.inputs[0].default_value=(.1,1,.03,1); e.inputs[1].default_value=.55; x=hq.n('ShaderNodeMixShader'); x.inputs[0].default_value=.4; hq.L.new(hq.n('ShaderNodeBsdfTransparent').outputs[0],x.inputs[1]); hq.L.new(e.outputs[0],x.inputs[2]); done(halo,hq,x.outputs[0],air=False)
disc('图_光圈',.0125,-.0003,halo,dot); disc('图_圆点白',.0082,0,wh,dot); disc('图_圆点绿',.0064,.0003,wg,dot)
txt('图_Wilson','Wilson','NotoSansSC-Bold.otf',.0135,.0335,-.0005,.0004,flat('图_名字',(.004,.09,.004),.12),dot,.0002)
gl=slab('平板_玻璃',TW-.004,TH-.004,.0002,.01,D.materials.get('玻璃_窗') or blk,tab,.0085,.0001); D.objects.remove(gl)

def aim(o,loc,to,up=0.):
    n=(V(to)-V(loc)).normalized(); x=Z1.cross(n).normalized(); y=n.cross(x); o.matrix_world=Matrix((x,y,n)).transposed().to_4x4(); o.location=V(loc); o.rotation_mode='QUATERNION'; o.rotation_quaternion=(Matrix((x,y,n)).transposed()).to_quaternion()
aim(tab,PA.TAB,PA.TAB+V((-.30,-.80,.42)))
pad=em('便签本'); mpad,q=mat('便签_纸'); pos=q.n('ShaderNodeTexCoord').outputs['Object']; b=bsdf(q,q.mix(q.noise(pos,40.,4.),(.66,.61,.50),(.74,.69,.58)),.8); bu=q.n('ShaderNodeBump'); bu.inputs['Strength'].default_value=.3; bu.inputs['Distance'].default_value=.0004; q.L.new(q.noise(pos,700.,3.),bu.inputs['Height']); q.L.new(bu.outputs[0],b.inputs['Normal']); done(mpad,q,b.outputs[0],air=False)
inkc=pbr('便签_墨水',(.012,.02,.075),.45); hd=pbr('便签_抬头',(.10,.09,.08),.6); CW,CH=.128,.178
for k_ in range(7): sh_=slab('便签_页'+str(k_),CW,CH,.0006,.0012,mpad,pad,-.0009*k_,.0001); sh_.rotation_euler.z=R.uniform(-.012,.012); sh_.location.x=R.uniform(-.0008,.0008)
txt('便签_抬头字','THE CARLYLE','NotoSerifSC-Regular.otf',.0082,0,.071,.0006,hd,pad); txt('便签_抬头字2','NEW YORK','NotoSerifSC-Regular.otf',.0045,0,.0635,.0006,hd,pad)
_pen=[('6',-.029,.028,.05,.040),('月',.010,.026,.02,.040),('6',-.041,-.026,.09,.038),('号',-.006,-.029,.0,.037),('桌',.034,-.025,.06,.039)]
for i_,(s_,x_,y_,a_,z_) in enumerate(_pen):
    o=txt('便签_笔%d'%i_,s_,'LiuJianMaoCao-Regular.ttf' if s_=='6' else 'MaShanZheng-Regular.ttf',z_,x_,y_,.0007,inkc,pad,0 if s_=='6' else -.00055); o.rotation_euler.z=a_; o.data.shear=.12
_l=PA.TAB+V((.215,-.10,-.045)); aim(pad,_l,_l+V((-.42,-.62,.60)))

for o in D.objects:
    if o.name in('西窗1边梃','西窗1边梃.001','西窗1下梃','西窗1上梃','西窗1玻璃'): o.location.z+=.77
    if o.name in('西窗1窗台雪',): o.location.z-=.02

for n_,sg in(('西帘1帘',1),('西帘1帘.001',-1)):
    o=D.objects[n_]; o.shape_key_add(name='平'); k_=o.shape_key_add(name='鼓'); w_=o.matrix_world; wi=w_.inverted()
    for i,v in enumerate(o.data.vertices):
        p=w_@v.co; h_=max(0,min(1,(2.5-p.z)/2.3)); a=h_**1.3; p2=p+V((.30*a+.05*math.sin(p.z*4+p.y*9)*a, sg*.20*a*(.6+.4*math.sin(p.z*2.6)),.03*a)); k_.data[i].co=wi@p2

for c in list(D.cameras): D.cameras.remove(c)
for _ in range(3): D.orphans_purge(do_recursive=True)
S.view_settings.view_transform='AgX'; S.view_settings.look='None'; S.render.fps=30; S.frame_start=1; S.frame_end=1080
S.cycles.transparent_max_bounces=24; S.cycles.max_bounces=6; S.cycles.sample_clamp_indirect=4
if S.animation_data: S.animation_data_clear()

def _drop(o):
    for c in list(o.children): _drop(c)
    D.objects.remove(o)
for n_ in ('平板','便签本'): _drop(D.objects[n_])
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=OUT,compress=True); print('存好',OUT,round(os.path.getsize(OUT)/1e6,1),'MB')
