"""render script"""
import bpy, math, os, random, time
import numpy as np
from mathutils import Vector as V, Matrix, noise
from mathutils.bvhtree import BVHTree
ROOT=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..'))
OUT=os.environ.get('OUT',ROOT+'/cluster/props/night_places.blend'); ONLY=[x for x in os.environ.get('ONLY','').split(',') if x]
bpy.ops.wm.read_factory_settings(use_empty=True); D=bpy.data; S=bpy.context.scene
UNIT=75.
def cap(c,lo,hi): s=1-min(c)/max(max(c),1e-6); return lo*s**2+hi*(1-s**2)
Z1=V((0,0,1)); X1=V((1,0,0)); Y1=V((0,1,0))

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
    def mul(s,*a):
        r=a[0]
        for b in a[1:]: r=s.m('MULTIPLY',r,b)
        return r
    def v(s,op,a,b=None,out=0):
        x=s.n('ShaderNodeVectorMath',operation=op); s.put(x.inputs[0],a)
        if b is not None: s.put(x.inputs[3] if op=='SCALE' else x.inputs[1],b)
        return x.outputs[out]
    def ln(s,a): return s.v('LENGTH',a,out=1)
    def dot(s,a,b): return s.v('DOT_PRODUCT',a,b,1)
    def mix(s,f,a,b,k='RGBA',blend='MIX'):
        x=s.n('ShaderNodeMix',data_type=k,blend_type=blend) if k=='RGBA' else s.n('ShaderNodeMix',data_type=k)
        i={'RGBA':(0,6,7,2),'FLOAT':(0,2,3,0)}[k]; s.put(x.inputs[i[0]],f)
        for q,w in((i[1],a),(i[2],b)): s.put(x.inputs[q],(*w,1) if k=='RGBA' and isinstance(w,tuple) and len(w)==3 else w)
        return x.outputs[i[3]]
    def f(s,t,a,b): return s.mix(t,a,b,'FLOAT')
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
    def att(s,name,o='Vector'): return s.n('ShaderNodeAttribute',attribute_name=name).outputs[o]
    def noise(s,vec,scale=5.,detail=2.,dim='3D',w=None):
        q=s.n('ShaderNodeTexNoise',noise_dimensions=dim)
        if vec is not None: s.put(q.inputs['Vector'],vec)
        s.put(q.inputs['Scale'],scale); q.inputs['Detail'].default_value=detail
        if w is not None: s.put(q.inputs['W'],w)
        return q.outputs[0]
    def wn(s,vec): q=s.n('ShaderNodeTexWhiteNoise',noise_dimensions='3D'); s.put(q.inputs['Vector'],vec); return q
    def ramp(s,f,pts):
        q=s.n('ShaderNodeValToRGB'); s.put(q.inputs[0],f); e=q.color_ramp.elements
        while len(e)<len(pts): e.new(.5)
        for i,(p,c) in enumerate(pts): e[i].position=p; e[i].color=(*c,1)
        return q.outputs[0]
    def grp(s,g,*a):
        q=s.n('GeometryNodeGroup' if s.t.type=='GEOMETRY' else 'ShaderNodeGroup'); q.node_tree=g
        for i,v in enumerate(a): s.put(q.inputs[i],v)
        return q.outputs

    def ga(s,name,vec=True): q=s.n('GeometryNodeInputNamedAttribute',data_type='FLOAT_VECTOR' if vec else 'FLOAT'); q.inputs['Name'].default_value=name; return q.outputs[0]
    def store(s,geo,name,val,vec=True):
        q=s.n('GeometryNodeStoreNamedAttribute',data_type='FLOAT_VECTOR' if vec else 'FLOAT',domain='POINT'); s.put(q.inputs['Geometry'],geo); q.inputs['Name'].default_value=name; s.put(q.inputs['Value'],val); return q.outputs[0]
def group(name,ins,outs,kind='ShaderNodeTree'):
    g=D.node_groups.new(name,kind)
    for n,t in ins: g.interface.new_socket(n,in_out='INPUT',socket_type='NodeSocket'+t)
    for n,t in outs: g.interface.new_socket(n,in_out='OUTPUT',socket_type='NodeSocket'+t)
    q=NT(g); return g,q,q.n('NodeGroupInput').outputs,q.n('NodeGroupOutput').inputs
AIR,q,i,o=group('np_air',[('Shader','Shader')],[('Shader','Shader')]); q.L.new(i[0],o[0]); AIR.use_fake_user=True
def drive(sock,ctrl,prop=None):
    d=sock.driver_add('default_value').driver
    if prop: d.type='SCRIPTED'; v=d.variables.new(); v.name='v'; v.targets[0].id=ctrl; v.targets[0].data_path=f'["{prop}"]'; d.expression='v'
    else: d.type='SCRIPTED'; d.expression='frame'

def mats(P):
    nm=P.name[6:] if P.name.startswith('place_') else P.name; ctl=P.ctrl; M={}

    F,q,i,o=group('np_fire_'+nm,[('ton','Float'),('kind','Float'),('seed','Float')],[('k','Float'),('warm','Float')])
    on=q.n('ShaderNodeValue',name='on').outputs[0]; gain=q.n('ShaderNodeValue',name='gain').outputs[0]; fr=q.n('ShaderNodeValue',name='frame').outputs[0]
    drive(on,ctl,'on'); drive(gain,ctl,'gain'); drive(fr,ctl)
    x=q.m('DIVIDE',q.m('SUBTRACT',q.m('MULTIPLY',on,1.25),i[0]),.25,clamp=True); sd=q.m('MULTIPLY',i[2],917.)
    is_=lambda k:q.m('COMPARE',i[1],float(k),.4)
    gate=lambda sc,lo,hi:q.ss(q.noise(None,1.,0.,'1D',q.m('ADD',q.m('MULTIPLY',x,sc),sd)),lo,hi)
    k0=q.ss(x,0.,.3)
    warm=q.ss(x,.2,1.); k1=q.mul(q.ss(x,0.,.02),q.f(q.ss(x,.28,.4),gate(26.,.5,.56),1.),q.m('ADD',.10,q.m('MULTIPLY',.90,q.m('POWER',warm,1.6))))
    slow=q.noise(None,.035,0.,'1D',q.m('ADD',fr,q.m('MULTIPLY',sd,7.))); fast=q.noise(None,.9,0.,'1D',q.m('ADD',fr,sd))
    k2=q.mul(q.ss(x,0.,.02),q.f(q.ss(x,.65,.72),gate(34.,.46,.52),1.),q.f(q.ss(slow,.245,.215),1.,q.ss(fast,.42,.5,.12,1.)))
    ph=q.m('ADD',fr,q.m('MULTIPLY',sd,1.7)); wave=lambda w:q.m('ADD',.5,q.m('MULTIPLY',.5,q.m('SINE',q.m('MULTIPLY',ph,w))))
    k3=q.m('MULTIPLY',k0,q.ss(wave(.105),.45,.8,.06,1.)); k4=q.m('MULTIPLY',k0,q.ss(wave(.17),.1,.75,.35,1.15)); k5=q.m('MULTIPLY',k0,q.ss(wave(.33),.3,.6,.12,1.35))
    k=q.mul(k0,is_(0))
    for n,kk in((1,k1),(2,k2),(3,k3),(4,k4),(5,k5)): k=q.m('ADD',k,q.m('MULTIPLY',kk,is_(n)))
    q.put(o[0],q.m('MULTIPLY',k,gain)); q.put(o[1],q.m('SUBTRACT',1.,q.m('MULTIPLY',is_(1),q.m('SUBTRACT',1.,warm))))
    def new(name): m=D.materials.new('np_%s_%s'%(name,nm)); m.use_nodes=True; m.node_tree.nodes.clear(); M[name]=m; return m,NT(m.node_tree)
    def done(m,q,sh,air=True):
        if air: sh=q.grp(AIR,sh)[0]
        q.L.new(sh,q.n('ShaderNodeOutputMaterial').inputs[0]); m.cycles.emission_sampling='NONE'
    def seen(q,e): lp=q.n('ShaderNodeLightPath').outputs; return q.m('MULTIPLY',e,q.m('MAXIMUM',lp['Is Camera Ray'],lp['Is Glossy Ray']))
    def obj(q): return q.n('ShaderNodeTexCoord').outputs['Object']
    def fire(q,ton,kind=0.,seed=0.): return q.grp(F,ton,kind,seed)
    def bs(q,col,rough): b=q.n('ShaderNodeBsdfPrincipled'); q.put(b.inputs['Base Color'],col); q.put(b.inputs['Roughness'],rough); return b
    def em(q,b,col,k): q.put(b.inputs['Emission Color'],col); q.put(b.inputs['Emission Strength'],k)
    def baked(q,col): return q.v('MULTIPLY',col,q.att('bake')), fire(q,q.att('bton','Fac'))[0]

    m,q=new('surf'); p=obj(q); a=q.xyz(q.att('prm')); n1=q.noise(p,.35,5.); n2=q.noise(q.v('MULTIPLY',p,(1.,1.,.16)),2.6,4.); var=q.m('ADD',1.,q.m('MULTIPLY',a[2],q.m('ADD',q.m('MULTIPLY',q.m('SUBTRACT',n1,.5),2.6),q.m('MULTIPLY',q.m('SUBTRACT',n2,.5),1.3))))
    col=q.v('SCALE',q.att('base'),q.m('MAXIMUM',var,.15)); wet=q.m('MULTIPLY',a[1],q.ss(n1,.40,.54)); col=q.v('SCALE',col,q.m('SUBTRACT',1.,q.m('MULTIPLY',wet,.45)))
    b=bs(q,col,q.f(wet,a[0],.16)); c,k=baked(q,col); em(q,b,c,seen(q,k)); done(m,q,b.outputs[0])

    m,q=new('facade'); u=q.xyz(q.att('uv')); a=q.xyz(q.att('fac')); cx,cy=q.m('FLOOR',u[0]),q.m('FLOOR',u[1]); fx,fy=q.m('FRACT',u[0]),q.m('FRACT',u[1]); w=q.wn(q.com(cx,cy,q.m('MULTIPLY',a[1],317.))); r=q.xyz(w.outputs['Color']); r0=w.outputs['Value']
    hw=q.f(a[2],.20,.37); ax=q.m('ABSOLUTE',q.m('SUBTRACT',fx,.5)); ay=q.m('ABSOLUTE',q.m('SUBTRACT',fy,.54)); box=lambda e,g:q.m('MULTIPLY',q.ss(ax,q.m('ADD',hw,e+.012),q.m('ADD',hw,e-.012)),q.ss(ay,.27+g+.012,.27+g-.012))
    win=box(0.,0.); trim=q.m('SUBTRACT',box(.035,.03),win,clamp=True); bar=q.f(a[2],q.ss(q.m('ABSOLUTE',q.m('SUBTRACT',fy,.54)),.010,.018),q.ss(ax,.010,.016)); pane=q.m('MULTIPLY',win,bar)
    lit=q.m('LESS_THAN',r0,a[0]); shade=q.m('GREATER_THAN',fy,q.m('SUBTRACT',.86,q.m('MULTIPLY',q.m('POWER',r[1],1.5),.5))); cur=q.ss(ax,q.m('SUBTRACT',hw,q.m('MULTIPLY',r[2],.13)),q.m('SUBTRACT',hw,q.m('MULTIPLY',r[2],.09)))
    inner=q.f(q.m('MAXIMUM',shade,cur),q.f(q.noise(q.com(q.m('MULTIPLY',u[0],3.),q.m('MULTIPLY',u[1],4.),q.m('MULTIPLY',r0,99.)),.45,1.),.55,1.35),.45)
    tint=q.ramp(r[0],[(0,(1,.38,.10)),(.4,(1,.52,.20)),(.72,(1,.68,.38)),(.86,(.95,.9,.78)),(.93,(.62,.86,1)),(.97,(.25,.42,1))])
    e=q.mul(pane,lit,inner,q.m('ADD',.22,q.m('MULTIPLY',q.m('POWER',r[2],2.),1.2)),fire(q,q.m('MULTIPLY',r[1],.95),2.,r0)[0])
    p=obj(q); wall=q.v('SCALE',q.att('base'),q.m('ADD',.62,q.m('MULTIPLY',q.noise(p,.5,6.),.76))); wall=q.mix(q.m('MULTIPLY',trim,.65),wall,(.34,.32,.29)); sill=q.m('MULTIPLY',q.ss(ax,q.m('ADD',hw,.05),q.m('ADD',hw,.035)),q.ss(q.m('ABSOLUTE',q.m('SUBTRACT',fy,.235)),.028,.018)); wall=q.mix(sill,wall,(.7,.73,.78)); wall=q.mix(win,wall,(.05,.055,.06))
    c,k=baked(q,wall); b=bs(q,wall,q.f(win,.85,.12)); em(q,b,q.v('ADD',q.v('SCALE',c,k),q.v('SCALE',tint,e)),seen(q,1.)); done(m,q,b.outputs[0])

    m,q=new('glow'); g=q.xyz(q.att('gl')); f=fire(q,g[0],g[1],g[2]); c=q.att('col'); b=bs(q,q.v('ADD',q.v('SCALE',c,.02),(.012,.012,.012)),.4); em(q,b,c,seen(q,f[0])); done(m,q,b.outputs[0])

    def lampfire(q): g=q.xyz(q.att('sd')); return fire(q,g[0],q.xyz(q.att('prm'))[2],g[1])
    m,q=new('lamp'); f=lampfire(q); e=q.n('ShaderNodeEmission'); q.put(e.inputs[0],q.mix(f[1],q.mix(.6,q.att('E'),q.v('SCALE',(1.,.62,.55),q.ln(q.att('E')))),q.att('E'))); q.put(e.inputs[1],f[0]); done(m,q,e.outputs[0])
    def add(name,shape,col='E'):
        m,q=new(name); f=lampfire(q); h=shape(q); e=q.n('ShaderNodeEmission'); q.put(e.inputs[0],q.att(col)); lp=q.n('ShaderNodeLightPath').outputs; q.put(e.inputs[1],q.mul(f[0],h,lp['Is Camera Ray'])); s=q.n('ShaderNodeAddShader'); q.L.new(q.grp(AIR,e.outputs[0])[0],s.inputs[0]); q.L.new(q.n('ShaderNodeBsdfTransparent').outputs[0],s.inputs[1]); done(m,q,s.outputs[0],False)
    add('halo',lambda q:q.m('POWER',q.m('SUBTRACT',1.,q.ln(q.att('q')),clamp=True),4.))
    def streak(q):
        a=q.xyz(q.att('q')); fr=q.n('ShaderNodeValue',name='frame').outputs[0]; drive(fr,ctl); seed=q.m('MULTIPLY',q.xyz(q.att('sd'))[1],88.); far=q.m('POWER',a[1],.7); y=q.mul(a[1],q.att('slen','Fac'))
        band=q.noise(q.com(0.,q.m('MULTIPLY',y,.21),q.m('ADD',seed,q.m('MULTIPLY',fr,.02))),1.,3.); x=q.m('ADD',a[0],q.m('MULTIPLY',q.m('SUBTRACT',band,.5),q.m('MULTIPLY',far,2.6))); side=q.m('POWER',q.m('MAXIMUM',q.m('SUBTRACT',1.,q.m('POWER',q.m('MULTIPLY',x,1.35),2.)),0.),2.)
        r=q.noise(q.com(q.m('MULTIPLY',a[0],.7),q.m('MULTIPLY',y,.33),q.m('ADD',seed,q.m('MULTIPLY',fr,.035))),1.7,4.); al=q.m('MULTIPLY',q.ss(a[1],0.,.05),q.m('POWER',q.m('SUBTRACT',1.,a[1],clamp=True),2.2)); return q.mul(side,al,q.f(far,1.,q.ss(r,.46,.62,0.,2.6)),1.5)
    add('streak',streak)
    add('pool',lambda q:q.m('MULTIPLY',q.m('EXPONENT',q.m('MULTIPLY',q.m('POWER',q.ln(q.att('q')),2.),-3.5)),q.ss(q.ln(q.att('q')),1.,.75)))

    m,q=new('steam'); a=q.att('q'); g=q.xyz(q.att('age')); h=q.m('POWER',q.m('SUBTRACT',1.,q.ln(a),clamp=True),1.2); nz=q.noise(q.v('ADD',q.v('SCALE',a,1.3),q.com(q.m('MULTIPLY',g[1],99.),q.m('MULTIPLY',g[0],1.2),q.m('MULTIPLY',g[1],31.))),1.5,5.); al=q.mul(h,q.ss(nz,.36,.68),g[2],1.5)
    e=q.n('ShaderNodeEmission'); q.put(e.inputs[0],q.att('col')); q.put(e.inputs[1],q.m('ADD',.0,seen(q,fire(q,.3)[0]))); s=q.n('ShaderNodeMixShader'); q.put(s.inputs[0],q.m('MINIMUM',al,.85)); q.L.new(q.n('ShaderNodeBsdfTransparent').outputs[0],s.inputs[1]); q.L.new(q.grp(AIR,e.outputs[0])[0],s.inputs[2]); done(m,q,s.outputs[0],False)

    m,q=new('water'); fr=q.n('ShaderNodeValue',name='frame').outputs[0]; drive(fr,ctl); p=obj(q); b=bs(q,(.004,.007,.010,1),.10); bu=q.n('ShaderNodeBump'); bu.inputs['Strength'].default_value=.35; bu.inputs['Distance'].default_value=.6; q.L.new(q.noise(q.v('ADD',p,q.com(q.m('MULTIPLY',fr,.03),q.m('MULTIPLY',fr,.02),q.m('MULTIPLY',fr,.02))),.22,5.),bu.inputs['Height']); q.L.new(bu.outputs[0],b.inputs['Normal']); done(m,q,b.outputs[0])
    return M

def mover(q):
    vel=q.ga('vel'); tr=q.xyz(q.ga('trk')); t=q.n('GeometryNodeInputSceneTime').outputs['Seconds']; s=q.m('FLOORED_MODULO',q.m('ADD',tr[1],q.m('MULTIPLY',q.ln(vel),t)),q.m('MAXIMUM',tr[0],.001)); return q.v('ADD',q.n('GeometryNodeInputPosition').outputs[0],q.v('SCALE',q.v('NORMALIZE',vel),s))
def gn_move(P):
    g,q,i,o=group('np_traffic_'+P.name,[('Geometry','Geometry')],[('Geometry','Geometry')],'GeometryNodeTree'); sp=q.n('GeometryNodeSetPosition'); q.L.new(i[0],sp.inputs[0]); q.put(sp.inputs['Position'],mover(q)); q.L.new(sp.outputs[0],o[0]); return g
def camera(q):
    c=q.n('GeometryNodeInputActiveCamera').outputs[0]; oi=q.n('GeometryNodeObjectInfo',transform_space='RELATIVE'); q.L.new(c,oi.inputs['Object']); ci=q.n('GeometryNodeCameraInfo'); q.L.new(c,ci.inputs[0]); return oi.outputs['Location'],q.m('DIVIDE',q.xyz(ci.outputs['Sensor'])[0],q.m('MULTIPLY',q.m('MAXIMUM',ci.outputs['Focal Length'],1.),1920.))
def gn_lamps(P,M):
    g,q,i,o=group('np_lamps_'+P.name,[('Geometry','Geometry')],[('Geometry','Geometry')],'GeometryNodeTree'); pxv=q.n('ShaderNodeValue',name='px').outputs[0]; drive(pxv,P.ctrl,'px')
    sp=q.n('GeometryNodeSetPosition'); q.L.new(i[0],sp.inputs[0]); q.put(sp.inputs['Position'],mover(q)); pts=sp.outputs[0]; C,pa=camera(q)
    pos=q.n('GeometryNodeInputPosition').outputs[0]; vw=q.v('SUBTRACT',C,pos); d=q.ln(vw); n=q.v('NORMALIZE',vw); a=q.xyz(q.ga('prm')); sd=q.xyz(q.ga('sd')); I,r=a[0],a[1]; ex=q.xyz(q.ga('ext')); dn=q.ga('dirn'); tr=q.xyz(q.ga('trk')); rf=q.xyz(q.ga('refl'))
    R=q.m('MAXIMUM',r,q.mul(pxv,pa,d))

    p=q.f(q.m('GREATER_THAN',ex[0],0.),1.,q.m('MINIMUM',1.,q.m('POWER',q.m('DIVIDE',ex[0],q.m('MULTIPLY',R,.8)),1.4))); rnd=q.m('FRACT',q.m('MULTIPLY',sd[1],7.31)); fade=q.m('MULTIPLY',q.m('SUBTRACT',p,rnd),q.m('DIVIDE',5.,p),clamp=True); fade=q.f(q.m('GREATER_THAN',p,.999),fade,1.)
    face=q.f(q.m('GREATER_THAN',q.ln(dn),.1),1.,q.ss(q.dot(dn,n),-.05,.9)); k=q.mul(I,fade,face,1/UNIT); lum=q.m('DIVIDE',k,q.mul(R,R,p,math.pi)); lum=q.m('DIVIDE',lum,q.m('ADD',1.,q.m('DIVIDE',lum,ex[1])))
    de=q.n('GeometryNodeDeleteGeometry'); q.L.new(pts,de.inputs[0]); q.put(de.inputs['Selection'],q.m('LESS_THAN',k,1e-6)); base=de.outputs[0]; nearoff=lambda x:q.v('ADD',pos,q.v('SCALE',n,q.m('MINIMUM',x,q.m('MULTIPLY',d,.3))))
    def inst(geo,mesh,sel,loc,rot,scale,E,mat,extra=None):
        geo=q.store(geo,'E',q.v('SCALE',q.ga('col'),E));
        if extra: geo=q.store(geo,extra[0],extra[1],False)
        s2=q.n('GeometryNodeSeparateGeometry',domain='POINT'); q.L.new(geo,s2.inputs[0]); q.put(s2.inputs['Selection'],sel) if sel is not None else None
        mp=q.n('GeometryNodeMeshToPoints'); q.L.new(s2.outputs[0],mp.inputs['Mesh']); q.put(mp.inputs['Position'],loc); mp.inputs['Radius'].default_value=.01
        ip=q.n('GeometryNodeInstanceOnPoints'); q.L.new(mp.outputs[0],ip.inputs['Points']); q.L.new(mesh,ip.inputs['Instance']); q.put(ip.inputs['Rotation'],rot); q.put(ip.inputs['Scale'],scale)
        re=q.n('GeometryNodeRealizeInstances'); q.L.new(ip.outputs[0],re.inputs[0]); sm=q.n('GeometryNodeSetMaterial'); q.L.new(re.outputs[0],sm.inputs[0]); sm.inputs['Material'].default_value=M[mat]; return sm.outputs[0]
    def align(vec,axis,pivot='AUTO'): x=q.n('FunctionNodeAlignRotationToVector',axis=axis,pivot_axis=pivot); q.put(x.inputs['Vector'],vec); return x.outputs[0]
    keep=lambda geo,name,val,vec=True:q.store(geo,name,val,vec)
    cir=q.n('GeometryNodeMeshCircle',fill_type='NGON'); cir.inputs['Vertices'].default_value=9; cir.inputs['Radius'].default_value=1.; J=q.n('GeometryNodeJoinGeometry')
    def quad(nx=2,ny=2,y0=-1.):
        x=q.n('GeometryNodeMeshGrid'); x.inputs[0].default_value=2; x.inputs[1].default_value=2 if y0<0 else 1; x.inputs[2].default_value=nx; x.inputs[3].default_value=ny; s_=q.n('GeometryNodeSetPosition'); q.L.new(x.outputs[0],s_.inputs[0]); s_.inputs['Offset'].default_value=(0,0 if y0<0 else .5,0); return q.store(s_.outputs[0],'q',q.n('GeometryNodeInputPosition').outputs[0])

    b1=keep(keep(base,'_n',n),'_R',R,False); J.inputs[0]; _n,_R=q.ga('_n'),q.ga('_R',False)
    out=[inst(b1,cir.outputs[0],None,nearoff(q.m('MULTIPLY',R,1.4)),align(_n,'Z'),_R,lum,'lamp')]
    if P.has['halo']:
        Rh=q.mul(R,9.,sd[2]); hal=q.m('DIVIDE',q.m('MULTIPLY',k,.012),q.mul(Rh,Rh,p,math.pi*.07)); hal=q.m('DIVIDE',hal,q.m('ADD',1.,q.m('DIVIDE',hal,q.m('MULTIPLY',ex[1],.22)))); b2=keep(b1,'_H',Rh,False); out.append(inst(b2,quad(),q.m('GREATER_THAN',sd[2],0.),nearoff(q.m('MULTIPLY',Rh,.6)),align(_n,'Z'),q.ga('_H',False),hal,'halo'))
    if P.has['refl']:
        h=q.m('MAXIMUM',q.m('SUBTRACT',q.xyz(pos)[2],rf[1]),.05); H=q.m('MAXIMUM',q.m('SUBTRACT',q.xyz(C)[2],rf[1]),1.); hv=q.v('MULTIPLY',vw,(1,1,0)); Dh=q.ln(hv); sl=q.m('MINIMUM',q.m('ADD',q.m('MULTIPLY',q.m('DIVIDE',q.m('MULTIPLY',Dh,h),q.m('ADD',h,H)),2.6),h),rf[2]); w=q.m('MAXIMUM',q.m('ADD',.40,q.m('MULTIPLY',h,.075)),q.m('MULTIPLY',R,1.1)); Es=q.m('DIVIDE',q.mul(k,.42,rf[0]),q.m('MULTIPLY',q.mul(w,sl,p),q.m('MULTIPLY',q.m('DIVIDE',H,d),.45))); pz=q.xyz(pos)
        b3=keep(keep(keep(base,'_e',q.v('NORMALIZE',hv)),'slen',sl,False),'_w',w,False); out.append(inst(b3,quad(2,5,0.),q.m('GREATER_THAN',rf[0],0.),q.com(pz[0],pz[1],q.m('ADD',rf[1],.04)),align(q.ga('_e'),'Y','Z'),q.com(q.ga('_w',False),q.ga('slen',False),1.),Es,'streak'))
    if P.has['pool']:
        pz=q.xyz(q.v('ADD',pos,q.v('SCALE',q.v('MULTIPLY',dn,(1,1,0)),q.m('MULTIPLY',tr[2],1.)))); un=q.m('DIVIDE',q.mul(I,.09/UNIT),q.m('MULTIPLY',tr[2],tr[2]))
        out.append(inst(pts,quad(),q.m('GREATER_THAN',tr[2],0.),q.com(pz[0],pz[1],q.m('ADD',rf[1],.06)),align(dn,'Y','Z'),q.com(q.m('MULTIPLY',tr[2],.42),tr[2],1.),un,'pool'))
    for x in reversed(out): q.L.new(x,J.inputs[0])
    q.L.new(J.outputs[0],o[0]); return g
def gn_steam(P,M):
    g,q,i,o=group('np_steam_'+P.name,[('Geometry','Geometry')],[('Geometry','Geometry')],'GeometryNodeTree'); C,pa=camera(q); p=q.n('GeometryNodeInputPosition').outputs[0]; s=q.xyz(q.ga('stm')); t=q.n('GeometryNodeInputSceneTime').outputs['Seconds']
    age=q.m('FRACT',q.m('ADD',q.m('DIVIDE',t,s[1]),s[2])); rise=q.v('SCALE',q.ga('vel'),q.m('MULTIPLY',s[1],q.m('SUBTRACT',age,q.m('MULTIPLY',q.m('MULTIPLY',age,age),.3)))); wob=q.v('SCALE',q.com(q.m('SINE',q.m('ADD',q.m('MULTIPLY',s[2],50.),q.m('MULTIPLY',age,5.))),q.m('COSINE',q.m('MULTIPLY',s[2],70.)),0.),q.mul(s[0],age,.5)); pos=q.v('ADD',p,q.v('ADD',rise,wob)); size=q.m('MULTIPLY',s[0],q.m('ADD',.25,age))
    al=q.m('MULTIPLY',q.ss(age,0.,.1),q.m('POWER',q.m('SUBTRACT',1.,age),1.3)); geo=q.store(q.store(q.store(i[0],'age',q.com(age,s[2],al)),'_sz',size,False),'_n',q.v('NORMALIZE',q.v('SUBTRACT',C,pos))); mp=q.n('GeometryNodeMeshToPoints'); q.L.new(geo,mp.inputs['Mesh']); q.put(mp.inputs['Position'],pos)
    x=q.n('GeometryNodeMeshGrid'); [q.put(x.inputs[j],v) for j,v in enumerate((2,2,2,2))]; quad=q.store(x.outputs[0],'q',q.n('GeometryNodeInputPosition').outputs[0]); ip=q.n('GeometryNodeInstanceOnPoints'); q.L.new(mp.outputs[0],ip.inputs['Points']); q.L.new(quad,ip.inputs['Instance']); al_=q.n('FunctionNodeAlignRotationToVector',axis='Z'); q.put(al_.inputs['Vector'],q.ga('_n')); q.L.new(al_.outputs[0],ip.inputs['Rotation']); q.put(ip.inputs['Scale'],q.ga('_sz',False))
    re=q.n('GeometryNodeRealizeInstances'); q.L.new(ip.outputs[0],re.inputs[0]); sm=q.n('GeometryNodeSetMaterial'); q.L.new(re.outputs[0],sm.inputs[0]); sm.inputs['Material'].default_value=M['steam']; q.L.new(sm.outputs[0],o[0]); return g

class Geo:
    def __init__(s): s.v=[]; s.f=[]; s.a={}; s.n=0
    def arr(s): return np.concatenate(s.v) if s.v else np.zeros((0,3),np.float32)
def setattr_(me,name,x):
    x=np.asarray(x,np.float32); x=x.astype(np.float16).astype(np.float32) if name!='uv' and abs(x).max()<60000 else x; vec=x.ndim==2; a=me.attributes.new(name,'FLOAT_VECTOR' if vec else 'FLOAT','POINT'); a.data.foreach_set('vector' if vec else 'value',x.ravel())
FONT={}; GLY={}; TS=D.scenes.new('tmp')
def glyph(t,size,fnt,tube):
    k=(t,fnt,round(tube/size,5))
    if k not in GLY:
        cu=D.curves.new('t','FONT'); cu.body=t; cu.font=font(fnt); cu.size=1; cu.align_x='CENTER'; cu.align_y='CENTER'; cu.resolution_u=3 if tube else 1; cu.fill_mode='NONE' if tube else 'FRONT'; cu.bevel_depth=tube/size; cu.bevel_resolution=0
        ob=D.objects.new('t',cu); TS.collection.objects.link(ob); vl=TS.view_layers[0]; vl.update(); me=ob.evaluated_get(vl.depsgraph).to_mesh(); GLY[k]=([v.co.copy() for v in me.vertices],[tuple(p.vertices) for p in me.polygons]); D.objects.remove(ob); D.curves.remove(cu)
    v,f=GLY[k]; return [x*size for x in v],f
def font(f):
    if f not in FONT: FONT[f]=D.fonts.load(ROOT+'/cluster/fonts/'+f)
    return FONT[f]
class Place:
    def __init__(s,name,cell=3.,thr=.12,vox=0.,amb=.07,seed=1,px=.75):
        s.name=name; s.cell=cell; s.thr=thr; s.vox=vox; s.amb=amb; s.R=random.Random(seed); s.surf=Geo(); s.fac=Geo(); s.glow=Geo(); s.car=Geo(); s.water=[]; s.L=[]; s.Lx=[]; s.st=[]; s.M=Matrix(); s.noshadow=set(); s.edge=None; s.sky=(.62,.60,.80)
        s.col=D.collections.new(name); S.collection.children.link(s.col); c=s.ctrl=D.objects.new(name,None); s.col.objects.link(c); c.empty_display_size=20; c.empty_display_type='PLAIN_AXES'
        for k,v,t in(('on',1.,'0..1 lamps strike one after another'),('gain',1.,'brightness of everything'),('px',px,'smallest lamp radius, pixels of a 1920 frame')): c[k]=v; c.id_properties_ui(k).update(min=0.,max=1. if k=='on' else 100.,description=t)
    def at(s,x=0,y=0,z=0,rot=0): s.M=Matrix.Translation((x,y,z))@Matrix.Rotation(math.radians(rot),4,'Z'); return s

    def quad(s,a,b,c,d,base,cell=None,prm=(.85,0,.35),shadow=True,fac=None,uv=None,geo=None,bend=None):
        a,b,c,d=(np.array(s.M@V(p)) for p in(a,b,c,d)); cell=cell or s.cell; nx=max(1,int(math.ceil(max(np.linalg.norm(b-a),np.linalg.norm(c-d))/cell-.01))); ny=max(1,int(math.ceil(max(np.linalg.norm(d-a),np.linalg.norm(c-b))/cell-.01)))
        u,v=np.meshgrid(np.linspace(0,1,nx+1),np.linspace(0,1,ny+1)); u=u.ravel()[:,None]; v=v.ravel()[:,None]; p=a*(1-u)*(1-v)+b*u*(1-v)+c*u*v+d*(1-u)*v
        if bend: p=bend(p)
        i=np.arange((nx+1)*(ny+1)).reshape(ny+1,nx+1); f=np.stack([i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]],-1).reshape(-1,4); at=dict(base=np.array(base,np.float32))
        g=geo or(s.fac if fac else s.surf)
        if g is s.car: at.update(s.mv)
        if fac: at['fac']=np.array(fac,np.float32); at['uv']=np.stack([uv[0]+(uv[2]-uv[0])*u[:,0],uv[1]+(uv[3]-uv[1])*v[:,0],0*u[:,0]],-1).astype(np.float32)
        else: at['prm']=np.array(prm,np.float32)
        if not shadow and g is not s.car: s.noshadow.update(range(len(g.f),len(g.f)+len(f))) if g is s.surf else None
        g.v.append(p.astype(np.float32)); k=len(p); g.f+=[tuple(x) for x in (f+g.n).tolist()]; g.n+=k
        for n,x in at.items(): g.a.setdefault(n,[]).append(x if x.ndim==2 else np.broadcast_to(x,(k,3)))
    def box(s,x0,x1,y0,y1,z0,z1,base,top=None,**k):
        p=[(x,y,z) for z in(z0,z1) for x,y in((x0,y0),(x1,y0),(x1,y1),(x0,y1))]
        for n,f in enumerate(((0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7))): s.quad(*[p[i] for i in f],top if n==4 and top else base,**k)
    def poly(s,pts,base,**k):
        for i in range(1,len(pts)-1): s.quad(pts[0],pts[i],pts[i+1],pts[i+1],base,cell=99,**k)
    def tube(s,pts,r,base,n=4,shadow=False,geo=None):
        pts=[V(p) for p in pts]; rs=r if isinstance(r,(list,tuple)) else [r]*len(pts)
        for a,b,ra,rb in zip(pts,pts[1:],rs,rs[1:]):
            d=(b-a).normalized(); x=d.cross(Z1 if abs(d.z)<.9 else X1).normalized(); y=d.cross(x); c=[(math.cos(2*math.pi*i/n),math.sin(2*math.pi*i/n)) for i in range(n+1)]
            for i in range(n): s.quad(a+(x*c[i][0]+y*c[i][1])*ra,a+(x*c[i+1][0]+y*c[i+1][1])*ra,b+(x*c[i+1][0]+y*c[i+1][1])*rb,b+(x*c[i][0]+y*c[i][1])*rb,base,cell=999,shadow=shadow,geo=geo)
    def wall(s,a,b,z0,z1,base,lit=.2,cw=2.6,ch=3.1,style=0,cell=None):
        a=V((*a,0)); b=V((*b,0)); L=(b-a).length; nx=max(1,round(L/cw)); ny=max(1,round((z1-z0)/ch)); s.quad(a+Z1*z0,b+Z1*z0,b+Z1*z1,a+Z1*z1,base,cell=cell,fac=(lit,s.R.random(),style),uv=(0,0,nx,ny))
    def building(s,x0,x1,y0,y1,z1,base,lit=.2,z0=0,shop=0,cw=2.6,ch=3.1,style=0,roof=(.62,.66,.72),par=.7,cell=None,sides='nesw'):
        """render script"""
        c={'s':((x0,y0),(x1,y0)),'e':((x1,y0),(x1,y1)),'n':((x1,y1),(x0,y1)),'w':((x0,y1),(x0,y0))}
        for k in 'nesw':
            a,b=c[k]; zz=z0+shop
            if shop: s.quad((*a,z0),(*b,z0),(*b,zz),(*a,zz),[v*.8 for v in base],cell=cell)
            if k in sides: s.wall(a,b,zz,z1,base,lit,cw,ch,style,cell)
            else: s.quad((*a,zz),(*b,zz),(*b,z1),(*a,z1),base,cell=cell)
            if par: s.quad((*a,z1),(*b,z1),(*b,z1+par),(*a,z1+par),[v*.9 for v in base],cell=cell)
        s.quad((x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1),roof,cell=cell)
    def ground(s,x0,x1,y0,y1,z,base,cell=None,prm=(.9,0,.3),bend=None): s.quad((x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z),base,cell=cell,prm=prm,bend=bend)

    def lamp(s,p,col,I,r=.12,kind=0,ton=0.,halo=0.,refl=None,dirn=None,vel=None,L=1.,phase=0.,pool=0.,sp=0.,seed=None,bake=True):
        """render script"""
        p=s.M@V(p); r3=s.M.to_3x3(); ton=round(ton,3); I=round(I,2)
        if refl and s.edge: refl=(refl[0],refl[1],max(2.,min(refl[2],s.edge-p.y)))
        dirn=r3@V(dirn) if dirn else V((0,0,0)); s.L.append((tuple(p),tuple(col),I,r,kind,max(0,min(.999,ton)),round(s.R.random() if seed is None else seed,3),halo,tuple(dirn),tuple(r3@V(vel)) if vel else (0,0,0),L,phase,pool,refl or (0,0,1),sp,bake and not vel))
    def fill(s,p,col,I,ton=0.): s.Lx.append((tuple(s.M@V(p)),tuple(col),I,ton))
    def shine(s,verts,faces,col,cd,kind=0,ton=0.,seed=None):
        v=[tuple(s.M@V(p)) for p in verts]; n=len(v); c=np.asarray(col,np.float32); c=np.atleast_2d(c)*np.float32(cd/UNIT); mx=c.max(1)+1e-6; sat=1-c.min(1)/mx; cp=(.60*sat**2+2.3*(1-sat**2))*getattr(s,'capk',1.); c=c/(1+mx/cp)[:,None]; c=c[0] if len(c)==1 else c; g=s.glow; g.v.append(np.array(v,np.float32)); g.f+=[tuple(i+g.n for i in f) for f in faces]; g.n+=n
        g.a.setdefault('col',[]).append(np.broadcast_to(c,(n,3)) if c.ndim==1 else c); g.a.setdefault('gl',[]).append(np.broadcast_to(np.array((max(0,min(.999,ton)),kind,s.R.random() if seed is None else seed),np.float32),(n,3)))
    def pane(s,a,b,c,d,col,cd,**k): s.shine((a,b,c,d),[(0,1,2,3)],col,cd,**k)
    def text(s,t,o,right,up,size,col,cd,fnt='NotoSansSC-Bold.otf',tube=0.,width=None,**k):
        vs,fs=glyph(t,size,fnt,tube)
        if not vs: return 0
        w=max(v.x for v in vs)-min(v.x for v in vs); f=min(1,width/w) if width else 1; o,right,up=V(o),V(right),V(up); nn=right.cross(up); s.shine([o+right*v.x*f+up*v.y*f+nn*v.z for v in vs],fs,col,cd,**k); return w*f
    def steam(s,p,n,size,life,vel,col,spread=.5):
        for i in range(n): s.st.append((tuple(s.M@V((p[0]+s.R.uniform(-1,1)*spread,p[1]+s.R.uniform(-1,1)*spread,p[2]))),(size*s.R.uniform(.7,1.3),life*s.R.uniform(.8,1.2),(i+s.R.random()*.6)/n),tuple(V(vel)*s.R.uniform(.8,1.2)),tuple(col)))

    def finish(s):
        t0=time.time(); M=mats(s); s.has=dict(halo=any(l[7]>0 for l in s.L),refl=any(l[13][0]>0 for l in s.L),pool=any(l[12]>0 for l in s.L))
        def link(name,me,mat,glossy=True):
            if mat: me.materials.append(M[mat])
            o=D.objects.new(s.name+'_'+name,me); s.col.objects.link(o); o.parent=s.ctrl; o.visible_diffuse=False; o.visible_shadow=False; o.visible_glossy=glossy; return o

        src=[(l[0],l[1],l[2],l[5]) for l in s.L if l[15] and l[4]!=3 and l[2]>0]+[l for l in s.Lx]
        if s.vox and src:
            b={}
            for p,c,I,t in src:
                k=tuple(int(math.floor(x/s.vox)) for x in p); e=b.setdefault(k,np.zeros(8)); e[:3]+=np.array(p)*I; e[3:6]+=np.array(c)*I; e[6]+=t*I; e[7]+=I
            src=[(tuple(e[:3]/e[7]),tuple(e[3:6]/e[7]),e[7],e[6]/e[7]) for e in b.values()]
        gs=[g for g in(s.surf,s.fac) if g.n]; allv=[g.arr() for g in gs]
        if gs:
            fs=[];off=0
            for g in gs: fs+=[tuple(i+off for i in f) for j,f in enumerate(g.f) if not(g is s.surf and j in s.noshadow)]; off+=g.n
            tree=BVHTree.FromPolygons(np.concatenate(allv).tolist(),fs); rays=0
            for g,v in zip(gs,allv):
                nor=np.zeros_like(v); cen=np.zeros_like(v); cnt=np.zeros(len(v)); F=np.array(g.f); n=np.cross(v[F[:,2]]-v[F[:,0]],v[F[:,3]]-v[F[:,1]]); n/=np.linalg.norm(n,axis=1)[:,None]+1e-9; fc=v[F].mean(1)
                for j in range(4): np.add.at(nor,F[:,j],n); np.add.at(cen,F[:,j],fc); np.add.at(cnt,F[:,j],1)
                nor/=np.linalg.norm(nor,axis=1)[:,None]+1e-9; cen/=np.maximum(cnt,1)[:,None]; o=v+(cen-v)*.06+nor*.04; bb=gs[0].arr(); lo,hi=bb[:,:2].min(0),bb[:,:2].max(0); ed=np.clip(np.minimum(v[:,:2]-lo,hi-v[:,:2]).min(1)/((hi-lo).min()*.13),0,1); ed=(ed*ed*(3-2*ed))[:,None]; E=(.55+.45*np.clip(nor[:,2:3],-1,1))*np.array(s.sky)*ed; T=np.zeros(len(v)); W=np.zeros(len(v))
                for p,c,I,t in src:
                    d=np.array(p)-o; d2=(d*d).sum(1)+.15; near=np.nonzero(d2<I/s.thr)[0]
                    if not len(near): continue
                    dd=np.sqrt(d2[near]); cs=(d[near]*nor[near]).sum(1)/dd; e=I/d2[near]*np.minimum(1,2*(1-d2[near]*s.thr/I)); hit=np.zeros(len(near)); lit=np.nonzero((cs>.01)&(e*cs>s.thr*.5))[0]; pv=V(p); rays+=len(lit)
                    for j in lit:
                        k=near[j]; oo=V(o[k]); w=pv-oo; l=w.length; r=tree.ray_cast(oo,w,max(.01,l-.35))
                        if r[0] is None: hit[j]=1
                    x=e*(np.maximum(cs,0)*hit+s.amb); E[near]+=x[:,None]*np.array(c); T[near]+=x*t; W[near]+=x
                g.a['bake']=[np.round(E/(math.pi*UNIT),5).astype(np.float32)]; g.a['bton']=[np.where(W>0,T/np.maximum(W,1e-9),0).astype(np.float32)]
            print(s.name,'sources',len(src),'rays',rays,end=' ')
        def mesh(g,name,mat):
            if not g.n: return
            me=D.meshes.new(s.name+'_'+name); me.from_pydata((np.round(g.arr()*1024)/1024).tolist(),[],g.f)
            for k,x in g.a.items(): setattr_(me,k,np.concatenate(x))
            return link(name,me,mat)
        mesh(s.surf,'ground_and_solids','surf'); mesh(s.fac,'walls','facade'); mesh(s.glow,'signs_and_windows','glow')
        if s.car.n:
            n=s.car.n; s.car.a['bake']=[np.full((n,3),1,np.float32)*np.array(getattr(s,'carlight',(.05,.04,.03)),np.float32)]; s.car.a['bton']=[np.full(n,.4,np.float32)]; o=mesh(s.car,'traffic','surf'); o.modifiers.new('traffic','NODES').node_group=gn_move(s)
        for n,p in enumerate(s.water): me=D.meshes.new(s.name+'_water'); me.from_pydata(p,[],[(0,1,2,3)]); link('water',me,'water')
        if s.L:
            me=D.meshes.new(s.name+'_lamps'); me.from_pydata([[round(x,2) for x in l[0]] for l in s.L],[],[]); A=lambda f:np.array([f(l) for l in s.L],np.float32)
            for k,f in(('col',lambda l:l[1]),('prm',lambda l:(l[2],l[3],l[4])),('sd',lambda l:(l[5],l[6],l[7])),('dirn',lambda l:l[8]),('vel',lambda l:l[9]),('trk',lambda l:(l[10],l[11],l[12])),('refl',lambda l:l[13]),('ext',lambda l:(l[14],cap(l[1],.85,3.4),0))): setattr_(me,k,A(f))
            o=link('lamps',me,None,False); o.modifiers.new('lamps','NODES').node_group=gn_lamps(s,M)
        if s.st:
            me=D.meshes.new(s.name+'_steam'); me.from_pydata([x[0] for x in s.st],[],[]); [setattr_(me,k,np.array([x[j] for x in s.st])) for j,k in((1,'stm'),(2,'vel'),(3,'col'))]; o=link('steam',me,None,False); o.modifiers.new('steam','NODES').node_group=gn_steam(s,M)
        print(s.name,'faces',len(s.surf.f)+len(s.fac.f)+len(s.glow.f)+len(s.car.f),'lamps',len(s.L),round(time.time()-t0,1),'s',flush=True)
exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'night_places_sets.py'),encoding='utf-8').read(),'night_places_sets.py','exec'))
