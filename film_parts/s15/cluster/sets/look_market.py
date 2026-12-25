

import bpy, sys, os, math, random
from mathutils import Vector as V, noise
from mathutils.bvhtree import BVHTree
D=bpy.data; S=bpy.context.scene; LIB=os.environ.get('LIB') or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'lib'); sys.path.insert(0,LIB)
XS=(-11.5,-6.,0.,6.,11.5)
class _G:
    """render script"""
    def __init__(s,nt): s.nt=nt; s.N=nt.nodes; s.L=nt.links
    def put(s,sock,v):
        if isinstance(v,bpy.types.NodeSocket): s.L.new(v,sock)
        elif v is not None: sock.default_value=v
    def m(s,op,a,b=None,c=None,clamp=False):
        n=s.N.new('ShaderNodeMath'); n.operation=op; n.use_clamp=clamp
        for k,x in zip(n.inputs,(a,b,c)): s.put(k,x)
        return n.outputs[0]
    def ramp(s,x,a,b,lo=0.,hi=1.,smooth=True):
        n=s.N.new('ShaderNodeMapRange'); n.interpolation_type='SMOOTHSTEP' if smooth else 'LINEAR'
        for k,q in zip(('Value','From Min','From Max','To Min','To Max'),(x,a,b,lo,hi)): s.put(n.inputs[k],q)
        return n.outputs[0]
    def noise(s,vec,scale,detail=2.,rough=.55,dist=0.,w=None):
        n=s.N.new('ShaderNodeTexNoise'); n.noise_dimensions='4D' if w is not None else '3D'
        for k,q in(('Vector',vec),('Scale',scale),('Detail',detail),('Roughness',rough),('Distortion',dist)): s.put(n.inputs[k],q)
        if w is not None: s.put(n.inputs['W'],w)
        return n.outputs[0]
    def white(s,w):
        n=s.N.new('ShaderNodeTexWhiteNoise'); n.noise_dimensions='1D'; s.put(n.inputs['W'],w); return n.outputs['Value']
    def map(s,vec,scale=(1,1,1),loc=(0,0,0),rot=(0,0,0)):
        n=s.N.new('ShaderNodeMapping'); s.put(n.inputs['Vector'],vec); n.inputs['Scale'].default_value=scale; n.inputs['Rotation'].default_value=rot; s.put(n.inputs['Location'],loc); return n.outputs[0]
    def xyz(s,vec): n=s.N.new('ShaderNodeSeparateXYZ'); s.put(n.inputs[0],vec); return n.outputs
    def vec(s,x,y,z):
        n=s.N.new('ShaderNodeCombineXYZ')
        for k,q in zip(n.inputs,(x,y,z)): s.put(k,q)
        return n.outputs[0]
    def mix(s,f,a,b,blend='MIX'):
        n=s.N.new('ShaderNodeMix'); n.data_type='RGBA'; n.blend_type=blend; s.put(n.inputs[0],f); s.put(n.inputs[6],a); s.put(n.inputs[7],b); return n.outputs[2]
    def dim(s,col,f): return s.mix(1.,col,s.vec(f,f,f),'MULTIPLY')
    def pos(s): return s.N.new('ShaderNodeNewGeometry').outputs['Position']
    def sec(s,expr='frame/30'):
        """render script"""
        n=s.N.new('ShaderNodeValue'); d=n.outputs[0].driver_add('default_value').driver; d.type='SCRIPTED'; d.expression=expr; return n.outputs[0]
    def src(s,sock): return sock.links[0].from_socket if sock.is_linked else None
def _g(name): return _G(D.materials[name].node_tree)
def _floor():
    """render script"""
    g=_g('湿水泥地'); N=g.N; b=N['Principled BSDF']; p=g.pos(); t=g.sec(); h=N['Math.006'].outputs[0]
    h=g.m('ADD',h,g.ramp(g.m('ABSOLUTE',g.xyz(p)[0]),2.8,4.6,0.,.016))
    for k in('Map Range.001','Map Range.002'): g.put(N[k].inputs[0],h)
    pud=N['Map Range.001']; pud.inputs['From Min'].default_value=.448; pud.inputs['From Max'].default_value=.504; pud=pud.outputs[0]; wide=N['Noise Texture.001'].outputs[0]
    dm=N['Map Range.002']; dm.inputs['From Min'].default_value=.355; dm.inputs['From Max'].default_value=.480; N['Math.008'].inputs[1].default_value=.42; N['Math.009'].inputs[1].default_value=.40; N['Mix.007'].inputs[7].default_value=(.30,.30,.30,1); N['Mix.001'].inputs[7].default_value=(.74,.72,.68,1); N['Mix.002'].inputs[7].default_value=(.40,.40,.39,1)
    r=N.new('ShaderNodeValToRGB'); g.put(r.inputs[0],h); E=r.color_ramp.elements; E[0].position=.36; E[0].color=(1,1,1,1); E[1].position=.64; E[1].color=(.30,.33,.33,1)
    for x,c in((.435,(.84,.81,.76,1)),(.465,(.88,.87,.85,1)),(.505,(.62,.64,.63,1))): E.new(x).color=c
    scr=g.ramp(g.noise(g.map(p,(46,1.1,1),rot=(0,0,.16)),1.,2.,.6),.60,.70)
    hs=N.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value=.55; g.put(hs.inputs['Color'],g.src(b.inputs['Base Color'])); c=g.mix(1.,hs.outputs[0],r.outputs[0],'MULTIPLY'); c=g.mix(g.m('MULTIPLY',scr,.35),c,(.26,.26,.25,1))
    sc=N.new('ShaderNodeTexVoronoi'); sc.voronoi_dimensions='2D'; sc.inputs['Scale'].default_value=62.; g.put(sc.inputs['Vector'],p); cq=g.xyz(sc.outputs['Color'])
    side=g.ramp(g.m('ABSOLUTE',g.xyz(p)[0]),1.6,4.6,.10,1.); fl=g.m('MULTIPLY',g.m('GREATER_THAN',cq[0],g.m('SUBTRACT',1.,g.m('MULTIPLY',g.m('MULTIPLY',side,g.ramp(N['Noise Texture.003'].outputs[0],.46,.64)),.30))),g.m('LESS_THAN',sc.outputs['Distance'],.33)); fl=g.m('MULTIPLY',fl,g.m('SUBTRACT',1.,pud))
    g.put(b.inputs['Base Color'],g.mix(g.m('MULTIPLY',fl,.8),c,(.50,.52,.52,1)))
    ro=g.src(b.inputs['Roughness']); film=g.ramp(wide,.45,.72,0.,.075)
    dry=g.m('SUBTRACT',1.,pud); g.put(b.inputs['Roughness'],g.m('ADD',g.m('ADD',g.m('MULTIPLY',ro,.92),g.m('MULTIPLY',film,pud)),g.m('ADD',g.m('MULTIPLY',g.m('MULTIPLY',scr,dry),-.10),g.m('MULTIPLY',fl,-.28))))
    o=g.noise(g.vec(g.m('ADD',g.xyz(p)[0],g.m('MULTIPLY',t,.004)),g.xyz(p)[1],0.),.95,2.,.5,2.2)
    g.put(b.inputs['Thin Film Thickness'],g.m('MULTIPLY',g.m('MULTIPLY',g.ramp(o,.55,.60),pud),g.ramp(o,.55,.80,180.,900.,False))); b.inputs['Thin Film IOR'].default_value=1.75
    w=N['Noise Texture.004']; w.noise_dimensions='4D'; g.put(w.inputs['W'],g.m('MULTIPLY',t,.22)); w.inputs['Scale'].default_value=6.5; w.inputs['Detail'].default_value=1.5
    vo=N.new('ShaderNodeTexVoronoi'); vo.voronoi_dimensions='2D'; vo.inputs['Scale'].default_value=.62; vo.inputs['Randomness'].default_value=.7; g.put(vo.inputs['Vector'],p); q=g.xyz(vo.outputs['Color'])
    ph=g.m('FRACT',g.m('ADD',g.m('MULTIPLY',t,.36),q[0])); x=g.m('DIVIDE',g.m('SUBTRACT',vo.outputs['Distance'],g.m('MULTIPLY',ph,.27)),.030)
    ring=g.m('MULTIPLY',g.m('SINE',g.m('MULTIPLY',x,5.5)),g.m('MAXIMUM',g.m('SUBTRACT',1.,g.m('ABSOLUTE',x)),0.)); ring=g.m('MULTIPLY',ring,g.m('MULTIPLY',g.m('POWER',g.m('SUBTRACT',1.,ph),2.),g.m('GREATER_THAN',q[1],.45)))
    k=N['Math.013']; k.inputs[1].default_value=.085; g.put(N['Mix.009'].inputs[7],g.m('ADD',k.outputs[0],g.m('MULTIPLY',ring,.11)))
def _melt():
    """render script"""
    g=_g('化水'); bu=g.N.new('ShaderNodeBump'); bu.inputs['Strength'].default_value=.35; bu.inputs['Distance'].default_value=.004; g.put(bu.inputs['Height'],g.noise(g.pos(),16.,1.,w=g.m('MULTIPLY',g.sec(),.4)))
    for n in g.N:
        if n.type in('FRESNEL','BSDF_GLOSSY'): g.put(n.inputs['Normal'],bu.outputs[0])
def _foam():
    """render script"""
    g=_g('泡沫箱'); b=g.N['Principled BSDF']; v=g.N['Vector Math'].outputs[0]; z=g.xyz(g.N['Texture Coordinate'].outputs['Object'])[2]
    st=g.noise(g.map(v,(17,17,1.3)),1.,3.,.6); sm=g.noise(v,3.2,3.,.6)
    dirt=g.m('ADD',g.m('MULTIPLY',g.ramp(z,.0,.15,1.,0.),g.ramp(sm,.30,.62)),g.m('MULTIPLY',g.ramp(st,.56,.72),.55),clamp=True)
    c=g.dim(g.src(b.inputs['Base Color']),.74); g.put(b.inputs['Base Color'],g.mix(g.m('MULTIPLY',dirt,.72),c,(.20,.175,.135,1))); O=g.xyz(g.N['Texture Coordinate'].outputs['Object']); rn=g.N['Object Info'].outputs['Random']
    tape=g.m('MULTIPLY',g.m('LESS_THAN',g.m('ABSOLUTE',g.m('ADD',g.m('SUBTRACT',O[0],g.m('MULTIPLY',g.m('SUBTRACT',rn,.5),.22)),g.m('MULTIPLY',O[1],.10))),.026),g.m('GREATER_THAN',g.m('FRACT',g.m('MULTIPLY',rn,7.31)),.45)); tape=g.m('MULTIPLY',tape,g.m('LESS_THAN',sm,.60))
    hole=g.m('MULTIPLY',g.ramp(g.noise(v,8.5,2.,.7,.8),.665,.69),g.m('GREATER_THAN',g.m('FRACT',g.m('MULTIPLY',rn,3.77)),.35))
    g.put(b.inputs['Base Color'],g.mix(g.m('MULTIPLY',tape,.85),g.mix(g.m('MULTIPLY',hole,.55),g.src(b.inputs['Base Color']),(.22,.20,.17,1)),(.30,.19,.085,1)))
    g.put(b.inputs['Roughness'],g.m('MAXIMUM',g.m('SUBTRACT',g.ramp(st,.42,.66,.60,.30),g.m('MULTIPLY',tape,.40)),.16))
    bh=g.N.new('ShaderNodeBump'); bh.inputs['Distance'].default_value=.008; bh.inputs['Strength'].default_value=.8; g.put(bh.inputs['Height'],g.m('SUBTRACT',g.m('MULTIPLY',tape,.05),hole)); g.put(bh.inputs['Normal'],g.src(b.inputs['Normal'])); g.put(b.inputs['Normal'],bh.outputs[0])
    g=_g('蜡纸箱_白'); b=g.N['Principled BSDF']; tc=g.N.new('ShaderNodeTexCoord').outputs['Object']; rn=g.N.new('ShaderNodeObjectInfo').outputs['Random']; O=g.xyz(tc); v=g.vec(g.m('ADD',O[0],g.m('MULTIPLY',rn,37.)),g.m('ADD',O[1],g.m('MULTIPLY',rn,19.)),O[2])
    wt=g.ramp(g.m('ADD',O[2],g.m('MULTIPLY',g.m('SUBTRACT',g.noise(v,5.,4.,.6),.5),.42)),.01,.17,1.,0.); sm=g.ramp(g.noise(g.map(v,(4.,4.,9.)),1.,5.,.7,1.2),.54,.72)
    hu=g.N.new('ShaderNodeHueSaturation'); g.put(hu.inputs['Hue'],g.ramp(g.white(g.m('MULTIPLY',rn,91.)),0.,1.,.12,.88,False)); g.put(hu.inputs['Color'],g.src(b.inputs['Base Color'])); c=g.dim(g.mix(g.m('ADD',.26,g.m('MULTIPLY',sm,.45)),hu.outputs[0],(.66,.64,.60,1)),.70); c=g.mix(g.m('MULTIPLY',wt,g.m('ADD',.25,g.m('MULTIPLY',rn,.55))),c,(.17,.135,.095,1)); g.put(b.inputs['Base Color'],g.mix(g.m('MULTIPLY',sm,.45),c,(.13,.115,.095,1)))
def _steel():
    """render script"""
    g=_g('不锈钢'); b=g.N['Principled BSDF']; wz=g.xyz(g.pos())[2]; v=g.N['Vector Math'].outputs[0]
    s1=g.ramp(g.noise(g.map(v,(150,3.,150),rot=(0,0,.5)),1.,1.),.66,.72); s2=g.ramp(g.noise(g.map(v,(5.,190,5.),rot=(0,0,-.35)),1.,1.),.67,.73)
    fi=g.ramp(g.noise(v,26.,1.,.5,.6),.60,.68); wi=g.ramp(g.noise(g.map(v,(2.2,9.,2.2),rot=(0,0,.8)),1.,2.,.5,1.5),.50,.66)
    ro=g.m('ADD',g.src(b.inputs['Roughness']),g.m('ADD',g.m('MULTIPLY',g.m('MAXIMUM',s1,s2),.16),g.m('ADD',g.m('MULTIPLY',fi,.09),g.m('MULTIPLY',wi,-.05)))); g.put(b.inputs['Roughness'],g.m('MAXIMUM',ro,.09))
    g.put(b.inputs['Base Color'],g.mix(g.m('MULTIPLY',fi,.35),g.dim(g.src(b.inputs['Base Color']),.86),(.36,.34,.30,1)))
    ru=g.m('MULTIPLY',g.ramp(g.m('ADD',wz,g.m('MULTIPLY',g.m('SUBTRACT',g.noise(v,9.,4.,.7),.5),.9)),.05,.85,1.,0.),g.ramp(g.noise(v,31.,3.,.6),.36,.56)); g.put(b.inputs['Base Color'],g.mix(g.m('MULTIPLY',ru,.9),g.src(b.inputs['Base Color']),(.13,.052,.020,1))); g.put(b.inputs['Metallic'],g.m('SUBTRACT',.88,g.m('MULTIPLY',ru,.8))); g.put(b.inputs['Roughness'],g.m('ADD',g.src(b.inputs['Roughness']),g.m('MULTIPLY',ru,.35)))
_BAD=((0.,-14.,3.),(5.99,15.3,11.),(-6.,-8.7,7.))
def _flick(g,seed,t):
    """render script"""
    f=g.m('MULTIPLY',t,30.); burst=g.m('GREATER_THAN',g.white(g.m('ADD',g.m('FLOOR',g.m('DIVIDE',f,23.)),seed*7.3)),.52); hit=g.m('GREATER_THAN',g.white(g.m('ADD',g.m('FLOOR',g.m('DIVIDE',f,2.)),seed*31.7)),.5)
    return g.m('SUBTRACT',1.,g.m('MULTIPLY',g.m('MULTIPLY',burst,hit),.80))

LIT=({18.,-46.},{-8.7,15.3,35.3,-40.7},{10.,-14.,-38.,26.,42.},{15.3,3.3,-24.7,31.3},{-6.,30.,-62.})
STALL=(38,29,20,11,2,-9,-15,-26,-35,-44,-53,-62,-71)
def _table():
    """render script"""
    im=D.images.new('LOOK_TUBES',36,10,alpha=False,float_buffer=False); im.colorspace_settings.name='Non-Color'; px=[0.,0.,0.,1.]*360; r=random.Random(160)
    for i in range(5):
        for k in range(36):
            y0=-96+4*k; y=y0+(2. if i in(0,2,4) else 3.3); on=any(abs(y-q)<1. for q in LIT[i]); cool=r.choice(((.70,.93,1.),(.80,1.,.93),(.74,.95,1.),(.92,1.,.90))); far=.75+.25*min(1,max(0,(y+80)/60))
            base=(3.1 if i==2 else 6.2 if i in(1,3) else 5.) if on else (.045 if i==2 else .07); c=[q*base*far*r.uniform(.8,1.1) for q in cool]
            if i in(1,3):
                w=sum(max(0,1-abs(y-q)/3.2) for q in STALL if q in(38,29,20,11,2,-9,-26,-44,-62)); c=[a+b*w*3.4*far for a,b in zip(c,(1.,.55,.22))]
            t=[q*r.uniform(.75,1.05) for q in cool] if on else [.0039]*3
            for row,col in((i,[q/8 for q in c]),(i+5,t)): px[4*(row*36+k):4*(row*36+k)+3]=[min(1,q) for q in col]
    im.pixels=px; im.pack(); return im
def _look_up(g,x,y,im,row0):
    odd=g.m('MODULO',x,2.); u=g.m('DIVIDE',g.m('ADD',g.m('FLOOR',g.m('DIVIDE',g.m('SUBTRACT',g.m('ADD',y,96.),g.m('MULTIPLY',odd,1.3)),4.)),.5),36.)
    n=g.N.new('ShaderNodeTexImage'); n.image=im; n.interpolation='Closest'; n.extension='EXTEND'; g.put(n.inputs[0],g.vec(u,g.m('DIVIDE',g.m('ADD',x,row0+.5),10.),0.)); return n.outputs['Color']
def _tubes():
    im=_table()
    for i in range(5):
        l=D.objects[f'顶灯_{i}'].data; l.use_nodes=True; g=_G(l.node_tree); em=next(n for n in g.N if n.type=='EMISSION'); y=g.xyz(g.pos())[1]; t=g.sec(); s=8.
        for x,yy,k in _BAD:
            if abs(x-XS[i])<.5: s=g.m('MULTIPLY',s,g.mix(g.m('LESS_THAN',g.m('ABSOLUTE',g.m('SUBTRACT',y,yy)),2.),(1,1,1,1),_flick(g,k,t)))
        g.put(em.inputs['Color'],_look_up(g,float(i),y,im,0)); g.put(em.inputs['Strength'],s); l.color=(1,1,1); l.energy=l['满']=5800. if i==2 else 3400. if i in(1,3) else 2200.
    for name in('灯管_冷白','灯管_暖白'):
        g=_g(name); em=next(n for n in g.N if n.type=='EMISSION'); oi=g.N.new('ShaderNodeObjectInfo'); P=g.xyz(oi.outputs['Location']); t=g.sec(); s=g.src(em.inputs['Strength']); hung=g.m('GREATER_THAN',P[2],5.)
        col=_look_up(g,g.m('ROUND',g.m('DIVIDE',g.m('ADD',P[0],12.),6.)),P[1],im,5); g.put(em.inputs['Color'],g.mix(hung,(1.,.66,.33,1),col))
        for x,yy,k in _BAD:
            near=g.m('LESS_THAN',g.m('ADD',g.m('ABSOLUTE',g.m('SUBTRACT',P[0],x)),g.m('ABSOLUTE',g.m('SUBTRACT',P[1],yy))),.6); s=g.m('MULTIPLY',s,g.mix(near,(1,1,1,1),_flick(g,k,t)))
        g.put(em.inputs['Strength'],s)
def _pools():
    """render script"""
    S=bpy.context.scene; col=D.collections['灯光']
    for i in range(5):
        o=D.objects[f'吊线灯{i}']; me=o.data; k=[j for j,m in enumerate(me.materials) if m and m.name=='灯管_暖白'][0]; vs=[me.vertices[q].co for p in me.polygons if p.material_index==k for q in p.vertices]; c=sum(vs,V())/len(vs)
        l=D.lights.new(f'S16_BULB{i}','SPOT'); l.color=(1.,.66,.33); l.energy=400; l.spot_size=2.25; l.spot_blend=.85; l.shadow_soft_size=.06; q=D.objects.new(l.name,l); col.objects.link(q); q.parent=o; q.location=(c.x,c.y,min(w.co.z for w in me.vertices)-.02); q.visible_camera=False; q.visible_glossy=False
    for n in S.world.node_tree.nodes:
        if n.type=='BACKGROUND': n.inputs[1].default_value=.14
        if n.type=='MIX': n.inputs[6].default_value=(.80,.93,1.0,1)
def _sheet(name,vs,fs,uv,mat):
    me=D.meshes.new(name); me.from_pydata(vs,[],fs); at=me.attributes.new('uw','FLOAT_VECTOR','POINT')
    for i,q in enumerate(uv): at.data[i].vector=(q[0],q[1],0)
    me.materials.append(mat); o=D.objects.new(name,me); bpy.context.scene.collection.objects.link(o)
    o.visible_shadow=False; o.visible_diffuse=False; o.visible_glossy=False; o.visible_volume_scatter=False; return o
def _haze(e2):
    """render script"""
    S.cycles.transparent_max_bounces=max(S.cycles.transparent_max_bounces,16)
    def mat(name,breath):
        m=D.materials.new(name); m.use_nodes=True; g=_G(m.node_tree); g.N.clear(); geo=g.N.new('ShaderNodeNewGeometry'); p=geo.outputs['Position']; P=g.xyz(p); t=g.sec()
        d=g.N.new('ShaderNodeCameraData').outputs['View Distance']; dot=g.N.new('ShaderNodeVectorMath'); dot.operation='DOT_PRODUCT'; g.put(dot.inputs[0],geo.outputs['Normal']); g.put(dot.inputs[1],geo.outputs['Incoming']); face=g.ramp(g.m('ABSOLUTE',dot.outputs['Value']),.10,.65)
        if breath:
            at=g.N.new('ShaderNodeAttribute'); at.attribute_name='uw'; uv=g.xyz(at.outputs['Vector']); u,w=uv[0],uv[1]
            n=g.noise(g.vec(g.m('SUBTRACT',g.m('MULTIPLY',u,3.2),g.m('MULTIPLY',t,.42)),g.m('MULTIPLY',w,1.1),g.m('MULTIPLY',P[1],1.7)),1.5,3.,.6,.4)
            wd=g.m('ADD',.30,g.m('MULTIPLY',u,.62)); sh=g.ramp(g.m('DIVIDE',g.m('ABSOLUTE',w),wd),1.,.1); a=g.m('MULTIPLY',g.m('MULTIPLY',sh,g.m('POWER',g.m('SUBTRACT',1.,u,clamp=True),1.2)),g.ramp(n,.34,.68)); a=g.m('MULTIPLY',a,g.ramp(d,2.5,7.,0.,.30)); st=.40
        else:
            q=g.vec(g.m('ADD',P[0],g.m('MULTIPLY',t,.16)),g.m('ADD',P[1],g.m('MULTIPLY',t,.05)),g.m('SUBTRACT',g.m('MULTIPLY',P[2],1.9),g.m('MULTIPLY',t,.03)))
            n=g.noise(q,.34,3.,.55,.5); low=g.m('ADD',g.ramp(P[2],.2,3.2,1.,.38),g.ramp(P[2],0.,.35,-.35,0.)); a=g.m('MULTIPLY',g.m('MULTIPLY',low,g.ramp(n,.30,.70,.25,1.)),g.ramp(d,4.,15.,0.,.16)); st=.20
        a=g.m('MULTIPLY',a,face); em=g.N.new('ShaderNodeEmission'); em.inputs['Color'].default_value=(.76,.90,1.,1); v=em.inputs['Strength']; dr=v.driver_add('default_value').driver; dr.type='SCRIPTED'
        x=dr.variables.new(); x.name='e'; x.targets[0].id_type='LIGHT'; x.targets[0].id=D.objects['顶灯_2'].data; x.targets[0].data_path='energy'; dr.expression=f'e*{st/max(e2,1e-6):.8f}'
        tr=g.N.new('ShaderNodeBsdfTransparent'); mx=g.N.new('ShaderNodeMixShader'); g.put(mx.inputs[0],a); g.put(mx.inputs[1],tr.outputs[0]); g.put(mx.inputs[2],em.outputs[0]); ou=g.N.new('ShaderNodeOutputMaterial'); g.put(ou.inputs[0],mx.outputs[0]); m.cycles.emission_sampling='NONE'; return m
    vs=[];fs=[];uv=[]
    for y in(33.5,15.6,-20.4,-48.5): n=len(vs); vs+=[(-15,y,0),(15,y,0),(15,y,7.5),(-15,y,7.5)]; uv+=[(0,0),(1,0),(1,1),(0,1)]; fs.append((n,n+1,n+2,n+3))
    _sheet('S16_HAZE',vs,fs,uv,mat('S16_HAZE',False)); vs=[];fs=[];uv=[]
    for o in D.collections['冷风机'].objects:
        c=o.matrix_world.translation; s=-1 if c.x>0 else 1
        if not -34<c.y<30: continue
        for dy in(0.,):
            n=len(vs); K_=8
            for i in range(K_+1):
                u=i/K_; x=c.x+s*(.62+5.6*u); z=c.z+.05-2.9*u**1.7; hw=.30+1.25*u
                for w in(-1,1): vs.append((x,c.y+dy+w*.10,z+w*hw)); uv.append((u,w))
            fs+=[(n+2*i,n+2*i+2,n+2*i+3,n+2*i+1) for i in range(K_)]
    _sheet('S16_BREATH',vs,fs,uv,mat('S16_BREATH',True))
def _sway():
    """render script"""
    r=random.Random(1616)
    def drive(o,path,i,k,w,ph):
        d=o.driver_add(path,i).driver; d.type='SCRIPTED'; d.expression=f'{k:.6f}*(sin(frame*{w:.4f}+{ph:.3f})+0.45*sin(frame*{w*1.73:.4f}+{ph*2.1:.3f}))'
    def swing(o,pivot,axis,amp,w):
        """render script"""
        ph=r.uniform(0,6.28); L=V(o.matrix_world.translation); h=V(pivot)-L; rz=o.rotation_euler.z; c,s=math.cos(rz),math.sin(rz); drive(o,'delta_rotation_euler',axis,amp,w,ph)
        ax=V((c,s,0)) if axis==0 else V((-s,c,0)); dv=-ax.cross(h)*amp
        for i in range(3):
            if abs(dv[i])>1e-5: drive(o,'delta_location',i,dv[i],w,ph)
    for o in D.collections['灯箱招牌'].objects:
        if o.type=='MESH' and not o.parent: swing(o,V(o.matrix_world.translation)+V((0,0,2.2)),1,r.uniform(.006,.011),r.uniform(.030,.042))
    for i in range(5):
        o=D.objects[f'吊线灯{i}']; bb=[V(q) for q in o.bound_box]; c=sum(bb,V())/8; swing(o,(c.x,c.y,max(q.z for q in bb)),i%2,.009,r.uniform(.045,.056))
    if '西门牌' in D.objects: swing(D.objects['西门牌'],V(D.objects['西门牌'].matrix_world.translation),0,.008,.037)
    for o in D.objects:
        if o.type=='MESH' and o.name.startswith('软帘') and not o.parent: h=max((o.matrix_world@V(q)).z for q in o.bound_box); t=o.matrix_world.translation; swing(o,(t.x,t.y,h),1 if o.dimensions.y>o.dimensions.x else 0,r.uniform(.008,.016),r.uniform(.050,.075))
def _lamps():
    """render script"""
    r=random.Random(5); src=D.objects['吊线灯0']; bb=[V(q) for q in src.bound_box]; c=sum(bb,V())/8
    for x,y in((-6.1,29.3),(-5.9,37.6),(-6.2,-15.2),(-6.,-26.4),(-6.1,-35.),(-6.,-44.3),(6.1,2.2),(6.2,-9.2),(5.9,-26.),(6.1,-35.3),(6.,29.2),(6.2,38.1),(6.1,-44.)):
        o=D.objects.new('LOOK_BULB',src.data); D.collections['杂物'].objects.link(o); o.location=(x-c.x,y-c.y,r.uniform(-.15,.25)); o.delta_rotation_euler=(0,0,0)
def _litter():
    """render script"""
    r=random.Random(77); B={k:([],[]) for k in('冰粒','泡沫箱','瓦楞纸','红网袋','绿橡胶')}
    def put(k,vs,fs): a,b=B[k]; n=len(a); a.extend(vs); b.extend([tuple(i+n for i in f) for f in fs])
    CU=((-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)); CF=((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7))
    def lump(k,x,y,s,flat=.6):
        a=r.uniform(0,6.28); ca,sa=math.cos(a),math.sin(a); q=[(cx*s*r.uniform(.5,1.1),cy*s*r.uniform(.5,1.1),(cz+1)*.5*s*flat*r.uniform(.7,1.5)) for cx,cy,cz in CU]; put(k,[(x+u*ca-v*sa,y+u*sa+v*ca,.001+w) for u,v,w in q],CF)
    def where():
        s=r.choice((-1,1)); return s*(3.55+abs(r.gauss(0,.55))),r.uniform(-46,46)
    for _ in range(150):
        x,y=where(); n=r.randrange(5,26); d=r.uniform(.05,.30)
        for _ in range(n): lump('冰粒',x+r.gauss(0,d),y+r.gauss(0,d),r.choice((.004,.006,.009,.013)))
    for _ in range(90):
        x,y=where(); d=r.uniform(.05,.35)
        for _ in range(r.randrange(3,14)): lump('泡沫箱',x+r.gauss(0,d),y+r.gauss(0,d),r.choice((.004,.005,.008,.018)),.8)
    for _ in range(120):
        x,y=where(); a=r.uniform(0,6.28); w,h=r.uniform(.03,.16),r.uniform(.03,.11); n=8; P=[(math.cos(6.283*i/n)*w*r.uniform(.7,1.15),math.sin(6.283*i/n)*h*r.uniform(.7,1.15)) for i in range(n)]
        put('瓦楞纸',[(x+u*math.cos(a)-v*math.sin(a),y+u*math.sin(a)+v*math.cos(a),.003+max(0,r.gauss(0,.007))) for u,v in P]+[(x,y,.004)],[(i,(i+1)%n,n) for i in range(n)])
    for k,cnt,L_,hw in(('红网袋',46,.5,.0022),('绿橡胶',40,.12,.0016)):
        for _ in range(cnt):
            x,y=where(); a=r.uniform(0,6.28); tw=r.uniform(-3,3); st=L_*r.uniform(.4,1.2)/14; vs=[]
            for i in range(15):
                ca,sa=math.cos(a),math.sin(a); vs+=[(x-sa*hw,y+ca*hw,.004),(x+sa*hw,y-ca*hw,.004),(x,y,.004+2*hw)]; x+=ca*st; y+=sa*st; a+=tw*.12+r.uniform(-.25,.25)+(.42 if k=='绿橡胶' else 0)
            put(k,vs,[(3*i+a_,3*i+b_,3*i+3+b_,3*i+3+a_) for i in range(14) for a_,b_ in((0,1),(1,2),(2,0))])
    for k,(a,b) in B.items():
        me=D.meshes.new('LOOK_LITTER_'+k); me.from_pydata(a,[],b); me.materials.append(D.materials[k]); o=D.objects.new(me.name,me); D.collections['大棚'].objects.link(o)
def _walls():
    """render script"""
    g=_g('白彩钢墙'); b=g.N['Principled BSDF']; p=g.pos(); P=g.xyz(p); q=g.vec(g.m('ADD',P[0],P[1]),0.,P[2])
    n=g.noise(q,1.1,4.,.65,.5); st=g.noise(g.map(q,(7.,1.,.28)),1.,4.,.6); z=g.m('ADD',P[2],g.m('MULTIPLY',g.m('SUBTRACT',n,.5),1.6))
    c=g.dim(g.src(b.inputs['Base Color']),.72); c=g.mix(g.ramp(z,.1,1.7,.80,.12),c,(.105,.098,.085,1)); g.put(b.inputs['Base Color'],g.mix(g.m('MULTIPLY',g.ramp(st,.56,.74),g.ramp(P[2],1.5,5.6,.35,.75)),c,(.15,.095,.055,1)))
def _slim():
    """render script"""
    me=D.objects['叉车0'].data; t=D.objects.new('TMP',me.copy()); S.collection.objects.link(t); m=t.modifiers.new('d','DECIMATE'); m.ratio=.45; dg=bpy.context.evaluated_depsgraph_get(); n=D.meshes.new_from_object(t.evaluated_get(dg)); nm=me.name; k=len(me.vertices)
    for q in [q for q in D.objects if q.type=='MESH' and q.data is me]: q.data=n
    D.objects.remove(t); D.meshes.remove(me); n.name=nm; print('SLIM',k,'->',len(n.vertices))
def _broken(name,seed,lid=False):
    """render script"""
    r=random.Random(seed); X,Y,Z=(31,21,2 if lid else 15); h=.02; off=V((seed*3.1,1.7,.3))
    bites=[(V((r.choice((0,X)),r.choice((0,Y)),r.uniform(0,Z) if lid else Z)),r.uniform(5.5,9.5)) for _ in range(r.choice((1,2)))]
    def solid(i,j,k):
        if not(0<=i<X and 0<=j<Y and 0<=k<Z): return False
        if not lid and 2<=i<X-2 and 2<=j<Y-2 and k>=2: return False
        p=V((i+.5,j+.5,k+.5)); return all((p-c).length+3.2*noise.noise(p*.33+off)+1.2*noise.noise(p*.9+off)>R for c,R in bites)
    G={(i,j,k) for i in range(X) for j in range(Y) for k in range(Z) if solid(i,j,k)}; ix={}; vs=[]; fs=[]
    def vid(c):
        if c not in ix: ix[c]=len(vs); vs.append(V(c))
        return ix[c]
    Q=(((1,0,0),((1,0,0),(1,1,0),(1,1,1),(1,0,1))),((-1,0,0),((0,0,0),(0,0,1),(0,1,1),(0,1,0))),((0,1,0),((0,1,0),(0,1,1),(1,1,1),(1,1,0))),((0,-1,0),((0,0,0),(1,0,0),(1,0,1),(0,0,1))),((0,0,1),((0,0,1),(1,0,1),(1,1,1),(0,1,1))),((0,0,-1),((0,0,0),(0,1,0),(1,1,0),(1,0,0))))
    for c in sorted(G):
        for d,q in Q:
            if (c[0]+d[0],c[1]+d[1],c[2]+d[2]) not in G: fs.append(tuple(vid((c[0]+a,c[1]+b,c[2]+e)) for a,b,e in q))
    nb=[set() for _ in vs]
    for f in fs:
        for a,b in zip(f,f[1:]+f[:1]): nb[a].add(b); nb[b].add(a)
    near=[min((v-c).length-R for c,R in bites)<4.5 for v in vs]
    for _ in range(2): vs=[v.lerp(sum((vs[j] for j in nb[i]),V())/len(nb[i]),.55 if near[i] else .12) for i,v in enumerate(vs)]
    me=D.meshes.new(name); me.from_pydata([((v.x-X/2)*h,(v.y-Y/2)*h,v.z*h) for v in vs],[],fs); me.materials.append(D.materials['泡沫箱']); me.polygons.foreach_set('use_smooth',[True]*len(fs)); return me
def _crowd():
    """render script"""
    r=random.Random(1602); bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); col=D.collections['码箱']; taken=[]
    def free(x,y,rad,top):
        if any((x-a)**2+(y-b)**2<(rad+c)**2 for a,b,c in taken) or (x<0 and -21<y<-9): return False
        for i in range(-3,4):
            for j in range(-3,4):
                ok,p,*_=S.ray_cast(dg,V((x+i*rad/3,y+j*rad/3,top)),V((0,0,-1)))
                if not ok or p.z>.05: return False
        for a in range(8):
            d=V((math.cos(a*.785),math.sin(a*.785),0))
            for z in(.15,.6,1.2):
                if z<top and S.ray_cast(dg,V((x,y,z)),d,distance=rad)[0]: return False
        return True
    def add(me,x,y,z,rot): o=D.objects.new('LOOK_JUNK',me); col.objects.link(o); o.location=(x,y,z); o.rotation_euler=rot; return o
    kinds=[['泡沫箱%d'%i for i in range(8)],['蜡纸箱白%d'%i for i in range(8)],['黄纸箱%d'%i for i in range(8)],['鱼箱_灰','鱼箱_蓝','鱼箱_黄']]; n=0
    for _ in range(900):
        if n>=46: break
        x=r.choice((-1,1))*r.uniform(8.7,13.7); y=r.uniform(-44,45); ks=[k for k in r.choice(kinds) if k in D.meshes]; me=D.meshes[r.choice(ks)]; w,d,h=[max(v.co[i] for v in me.vertices)-min(v.co[i] for v in me.vertices) for i in range(3)]; nx,ny=r.choice(((1,1),(2,1),(1,2),(2,2))); rad=math.hypot(nx*w,ny*d)/2+.03; hi=r.randrange(2,7)
        if not _nohat(x,y,rad+.4) or not free(x,y,rad,hi*h+.4): continue
        taken.append((x,y,rad)); n+=1; a0=r.choice((0,math.pi/2))+r.gauss(0,.12); same=ks[:3] if r.random()<.5 else ks
        for i in range(nx):
            for j in range(ny):
                lean=r.gauss(0,.010); top=max(1,hi-r.choice((0,0,1,2)))
                for k in range(top):
                    u,v=(i-(nx-1)/2)*w*1.02+lean*k+r.gauss(0,.012),(j-(ny-1)/2)*d*1.02+r.gauss(0,.012); add(D.meshes[r.choice(same)],x+u*math.cos(a0)-v*math.sin(a0),y+u*math.sin(a0)+v*math.cos(a0),k*h+.001,(0,0,a0+r.gauss(0,.035)))
    B=[_broken(f'LOOK_BROKEN{i}',11+i) for i in range(3)]; L=[D.meshes[f'LOOK_LID{i}'] for i in range(3)]; m=0
    for _ in range(1500):
        if m>=34: break
        x=r.choice((-1,1))*(r.uniform(3.75,4.7) if r.random()<.6 else r.uniform(8.6,13.5)); y=r.uniform(-42,44); lid=r.random()<.55
        if not _nohat(x,y,.75) or not free(x,y,.40,.75): continue
        taken.append((x,y,.40)); m+=1; a=r.uniform(0,6.28)
        if lid: add(r.choice(L),x,y,.002,(0,0,a))
        elif r.random()<.5: add(r.choice(B),x,y,.002,(0,0,a))
        else: add(r.choice(B),x,y,.212,(math.pi/2,0,a))
    print('CROWD stacks',n,'broken',m,'objects',sum(o.name.startswith('LOOK_JUNK') for o in D.objects))
def _mat(name,col,rough,metal=0.):
    m=D.materials.new(name); m.use_nodes=True; g=_G(m.node_tree); b=g.N['Principled BSDF']; b.inputs['Base Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal; return m,g,b
def _box(vs,fs,x0,x1,y0,y1,z0,z1):
    n=len(vs); vs+=[(x,y,z) for z in(z0,z1) for x,y in((x0,y0),(x1,y0),(x1,y1),(x0,y1))]; fs+=[tuple(n+i for i in f) for f in((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7))]
def _posts():
    """render script"""
    m,g,b=_mat('LOOK_GUARD',(.6,.4,.03),.55); P=g.xyz(g.N.new('ShaderNodeTexCoord').outputs['Object']); v=g.vec(P[0],P[1],P[2]); oi=g.N.new('ShaderNodeObjectInfo').outputs['Random']; k=g.vec(g.m('ADD',P[0],g.m('MULTIPLY',oi,37.)),P[1],P[2])
    st=g.m('GREATER_THAN',g.m('FRACT',g.m('DIVIDE',g.m('ADD',g.m('ADD',P[2],P[0]),P[1]),.20)),.5); c=g.mix(st,(.50,.31,.025,1),(.018,.018,.018,1)); wear=g.ramp(g.noise(g.map(k,(9.,9.,30.)),1.,4.,.65),.53,.60)
    b2=g.ramp(P[2],.15,.75,0.,1.); wear=g.m('MULTIPLY',wear,g.ramp(g.m('ABSOLUTE',g.m('SUBTRACT',P[2],.45)),.55,.10,.35,1.)); rust=g.ramp(g.noise(k,14.,3.,.6),.42,.62)
    g.put(b.inputs['Base Color'],g.mix(wear,c,g.mix(rust,(.30,.29,.28,1),(.11,.045,.018,1)))); g.put(b.inputs['Metallic'],g.m('MULTIPLY',wear,g.m('SUBTRACT',.8,g.m('MULTIPLY',rust,.8)))); g.N.remove(b2.node)
    vs=[];fs=[]; a,L,t=.205,.085,.010
    for sx in(-1,1):
        for sy in(-1,1):
            _box(vs,fs,*sorted((sx*(a-L),sx*a)),*sorted((sy*a,sy*(a-t))),.03,1.05); _box(vs,fs,*sorted((sx*a,sx*(a-t))),*sorted((sy*(a-L),sy*(a-t))),.03,1.05)
    me=D.meshes.new('LOOK_GUARD'); me.from_pydata(vs,[],fs); me.materials.append(m); r=random.Random(9)
    vs=[];fs=[]; path=[V((0,-.33,0)),V((.004,-.33,.35)),V((.02,-.325,.62))]+[V((.03,-.25-.075*math.cos(q),.62+.075*math.sin(q))) for q in(.4,.8,1.2,1.57)]+[V((.045,0,.690))]+[V((.03,.25+.075*math.cos(q),.62+.075*math.sin(q))) for q in(1.57,1.2,.8,.4)]+[V((.01,.325,.62)),V((0,.33,.35)),V((0,.33,0))]
    for i,p in enumerate(path):
        d=(path[min(i+1,len(path)-1)]-path[max(i-1,0)]).normalized(); u=V((1,0,0)); w=d.cross(u).normalized(); u=w.cross(d)
        for j in range(12): vs.append(p+(u*math.cos(j*.5236)+w*math.sin(j*.5236))*.027)
        if i: n=12*(i-1); fs+=[(n+j,n+(j+1)%12,n+12+(j+1)%12,n+12+j) for j in range(12)]
    ho=D.meshes.new('LOOK_HOOP'); ho.from_pydata(vs,[],fs); ho.materials.append(m); ho.polygons.foreach_set('use_smooth',[True]*len(fs)); dg=bpy.context.evaluated_depsgraph_get(); k=0
    for o in [o for o in D.collections['大棚'].objects if o.name.startswith('立柱')]:
        q=D.objects.new('LOOK_GUARD',me); D.collections['大棚'].objects.link(q); q.location=(o.location.x,o.location.y,0); s=-1 if o.location.x>0 else 1; x,y=o.location.x+s*.42,o.location.y
        if not any(S.ray_cast(dg,V((x+s*dx,y-.42,z)),V((0,1,0)),distance=.84)[0] for dx in(-.05,.0,.06) for z in(.08,.3,.6)):
            q=D.objects.new('LOOK_HOOP',ho); D.collections['大棚'].objects.link(q); q.location=(x,y,0); q.rotation_euler=(0,0,(math.pi if s<0 else 0)+r.gauss(0,.05)); k+=1
    print('GUARD hoops',k)
def _drains():
    """render script"""
    m,g,b=_mat('LOOK_GRATE',(.05,.047,.043),.45,.6); p=g.pos(); ru=g.ramp(g.noise(p,7.,4.,.65),.48,.66); g.put(b.inputs['Base Color'],g.mix(ru,(.060,.058,.055,1),(.105,.050,.024,1))); g.put(b.inputs['Metallic'],g.m('SUBTRACT',.75,g.m('MULTIPLY',ru,.65))); g.put(b.inputs['Roughness'],g.ramp(g.noise(p,23.,2.),.35,.65,.28,.62))
    g=_g('沟盖'); b=g.N['Principled BSDF']
    for l in list(b.inputs['Base Color'].links): g.L.remove(l)
    b.inputs['Base Color'].default_value=(.006,.006,.006,1); b.inputs['Roughness'].default_value=.12; vs=[];fs=[]; z0,z1=.0045,.0125; W=.108
    for a,c in((-W,-W+.016),(W-.016,W)): _box(vs,fs,a,c,-.494,.494,z0,z1)
    for i in range(33): y=-.482+i*.0301; _box(vs,fs,-W+.016,W-.016,y-.0075,y+.0075,z0,z1-.001)
    _box(vs,fs,-.007,.007,-.49,.49,z0,z1-.0005); me=D.meshes.new('LOOK_GRATE'); me.from_pydata(vs,[],fs); me.materials.append(m); r=random.Random(4)
    for x in(-4.55,4.55):
        for y in range(-60,48): o=D.objects.new('LOOK_GRATE',me); D.collections['大棚'].objects.link(o); o.location=(x+r.gauss(0,.002),y+.5,max(0,r.gauss(0,.0012))); o.rotation_euler=(r.gauss(0,.0012),r.gauss(0,.004),r.gauss(0,.003))
import json
def _hatspots():
    out=[]
    def walk(x):
        if isinstance(x,dict):
            if 'p' in x and len(x['p'])>=2: out.append(tuple(x['p'][:2]))
            for v in x.values(): walk(v)
        elif isinstance(x,list):
            if x and all(isinstance(q,(int,float)) for q in x) and len(x)>=3: return
            for v in x: walk(v)
    walk(json.load(open(LIB+'/hats16.json',encoding='utf-8'))); return out
HATS=_hatspots()
def _nohat(x,y,rad): return all((x-a)**2+(y-b)**2>rad*rad for a,b in HATS)
def _boxes():
    """render script"""
    import bmesh; r=random.Random(160216); KEY=('泡沫箱','蜡纸箱白','黄纸箱'); src=[m for m in D.meshes if m.name[:-1] in KEY and m.name[-1].isdigit()]; bad={}
    for me in src:
        foam=me.name.startswith('泡沫箱'); bad[me.name]=[]
        for v in range(2):
            b=bmesh.new(); b.from_mesh(me); lo=[min(q.co[i] for q in b.verts) for i in range(3)]; hi=[max(q.co[i] for q in b.verts) for i in range(3)]
            for _ in range(r.choice((1,2,2,3))):
                sx,sy=r.choice((-1,1)),r.choice((-1,1)); up=r.random()<.75; c=V((hi[0] if sx>0 else lo[0],hi[1] if sy>0 else lo[1],hi[2] if up else lo[2]))
                if foam:
                    n=V((sx*r.uniform(.4,1),sy*r.uniform(.4,1),(1 if up else -1)*r.uniform(.25,1))).normalized(); p=c-n*r.uniform(.018,.055); q=bmesh.ops.bisect_plane(b,geom=b.verts[:]+b.edges[:]+b.faces[:],plane_co=p,plane_no=n,clear_outer=True); e=[g for g in q['geom_cut'] if isinstance(g,bmesh.types.BMEdge)]
                    if e:
                        try: bmesh.ops.edgeloop_fill(b,edges=e)
                        except Exception: pass
                else:
                    R,dp=r.uniform(.12,.24),r.uniform(.012,.035)
                    for q in b.verts:
                        d=(q.co-c).length
                        if d<R: q.co+=(V((0,0,q.co.z))-V((q.co.x,q.co.y,q.co.z))).normalized()*dp*(1-d/R)+V((0,0,-dp*.5*(1-d/R) if up else 0))
            m=D.meshes.new(me.name+f'_旧{v}'); b.to_mesh(m); b.free(); bad[me.name].append(m)
            for k in me.materials:
                if len(m.materials)<len(me.materials): m.materials.append(k)
    cols=[c for c in D.collections if c.name in('码箱','Benny摊') or c.name.startswith('摊_')]; n=0; tops=[]
    for c in cols:
        L=[o for o in c.objects if o.type=='MESH' and o.data.name in bad and not o.parent]
        for o in L:
            x,y,z=o.location; h=max(q[2] for q in o.bound_box); q=random.Random(f'{c.name}{round(x/1.3)}{round(y/1.3)}'); lx,ly=q.gauss(0,.022),q.gauss(0,.022)
            if c.name in('码箱','Benny摊') and not any(p is not o and abs(p.location.x-x)<.36 and abs(p.location.y-y)<.30 and p.location.z>z+.1 for p in L): tops.append((x,y,z+h,o.data.name,o.rotation_euler.z,(lx,ly)))
            top=not any(p is not o and abs(p.location.x-x)<.36 and abs(p.location.y-y)<.30 and p.location.z>z+.1 for p in L)
            if c.name in('码箱','Benny摊') and not _nohat(x,y,.85):
                if not top: o.location.x+=r.gauss(0,.009); o.location.y+=r.gauss(0,.009); o.rotation_euler.z+=r.gauss(0,.022)
                continue
            o.location.x+=lx*max(0,z-.15)+r.gauss(0,.008); o.location.y+=ly*max(0,z-.15)+r.gauss(0,.008); o.rotation_euler.z+=r.gauss(0,.038)
            if r.random()<.42: o.data=r.choice(bad[o.data.name]); n+=1
    lids=[_broken(f'LOOK_LID{i}',31+i,True) for i in range(3)]; k=[0,0]; E=D.meshes['泡沫箱_空']
    for x,y,z,name,a,(lx,ly) in tops:
        if not name.startswith(('泡沫箱','蜡纸箱白')) or z>2.6 or not _nohat(x,y,.95): continue
        t=r.random(); x+=lx*z; y+=ly*z
        if t<.20: me=r.choice(lids); rot=(0,0,a+r.gauss(0,.35)); dz=.002; k[0]+=1; x+=r.gauss(0,.05); y+=r.gauss(0,.05)
        elif t<.29: me=E; dz=.002; rot=(0,0,a+r.uniform(-.6,.6)); k[1]+=1
        else: continue
        o=D.objects.new('LOOK_TOP',me); D.collections['码箱'].objects.link(o); o.location=(x,y,z+dz); o.rotation_euler=rot
    print('BOXES worn',n,'tops',len(tops),'lids/empties',k)
def _faded():
    """render script"""
    for name,val,sat in(('黄塑料箱',.62,.62),('蓝塑料',.75,.7),('灰塑料箱',.8,.8),('lambert40',.55,.72),('lambert62',.55,.72),('lambert39',.55,.72),('lambert74',.6,.6),('Transpalet_Renk',.55,.65),('黄漆',.62,.66)):
        m=D.materials.get(name)
        if not m: print('no mat',name); continue
        g=_g(name); b=next(n for n in g.N if n.type=='BSDF_PRINCIPLED'); c0=g.src(b.inputs['Base Color']); tc=g.N.new('ShaderNodeTexCoord').outputs['Object']; p=g.pos(); z=g.xyz(p)[2]; rn=g.N.new('ShaderNodeObjectInfo').outputs['Random']; k=g.N.new('ShaderNodeVectorMath'); k.operation='ADD'; g.put(k.inputs[0],p); g.put(k.inputs[1],g.vec(g.m('MULTIPLY',rn,31.),0.,0.)); k=k.outputs[0]
        h=g.N.new('ShaderNodeHueSaturation'); g.put(h.inputs['Color'],c0 or tuple(b.inputs['Base Color'].default_value)); blot=g.noise(k,2.3,4.,.6); g.put(h.inputs['Saturation'],g.ramp(blot,.3,.7,sat*1.1,sat*.75)); h.inputs['Value'].default_value=val
        sc=g.m('MAXIMUM',g.ramp(g.noise(g.map(k,(3.,70.,70.),rot=(0,.35,.2)),1.,2.),.63,.69),g.ramp(g.noise(g.map(k,(60.,60.,3.),rot=(.3,0,0)),1.,2.),.65,.71)); chip=g.ramp(g.noise(k,16.,4.,.7),.62,.66)
        c=g.mix(g.m('MULTIPLY',sc,.5),h.outputs[0],(.42,.38,.30,1)); c=g.mix(g.m('MULTIPLY',chip,.8),c,(.085,.055,.04,1) if name.startswith(('lamb','Tran','黄漆')) else (.20,.16,.10,1))
        mud=g.m('MULTIPLY',g.ramp(g.m('ADD',z,g.m('MULTIPLY',g.m('SUBTRACT',g.noise(k,6.,4.,.65),.5),.7)),.02,.60,1.,0.),.80); g.put(b.inputs['Base Color'],g.mix(mud,c,(.075,.060,.045,1)))
        rr=g.src(b.inputs['Roughness']) or b.inputs['Roughness'].default_value; g.put(b.inputs['Roughness'],g.m('ADD',g.m('MULTIPLY',g.m('ADD',rr,g.m('MULTIPLY',sc,.12)),.85),.10,clamp=True))
    for name,col,em in(('lambert8',(.13,.12,.10),0.),('lambert25',(.55,.54,.48),.02),('lambert56',(.10,.12,.2),0.)):
        b=next(n for n in D.materials[name].node_tree.nodes if n.type=='BSDF_PRINCIPLED'); L=D.materials[name].node_tree.links
        for s in('Base Color','Emission Color','Emission Strength'):
            for l in list(b.inputs[s].links): L.remove(l)
        b.inputs['Base Color'].default_value=(*col,1); b.inputs['Emission Strength'].default_value=em; b.inputs['Emission Color'].default_value=(1,.93,.8,1)
def _signs():
    """render script"""
    for name,off,lo in(('灯箱',.42,.05),('办公室窗亮',.62,.012)):
        g=_g(name); em=next(n for n in g.N if n.type=='EMISSION'); P=g.xyz(g.N.new('ShaderNodeObjectInfo').outputs['Location']); w=g.white(g.m('ADD',g.m('FLOOR',g.m('MULTIPLY',P[1],.5)),g.m('MULTIPLY',g.m('FLOOR',P[0]),7.13))); s=g.m('ADD',lo,g.m('MULTIPLY',g.m('GREATER_THAN',w,off),g.ramp(w,off,1.,.22,.85,False)))
        g.put(em.inputs['Strength'],g.m('MULTIPLY',g.src(em.inputs['Strength']),s))
    W,H=128,40; rows=('12.40',' 0.00','38.15',' 7.85'); SEG={'0':'abcdef','1':'bc','2':'abged','3':'abgcd','4':'fgbc','5':'afgcd','6':'afgedc','7':'abc','8':'abcdefg','9':'abcdfg',' ':''}; px=[.012,.004,.003,1.]*(W*H*4)
    def dot(row,x,y,v):
        if 0<=x<W and 0<=y<H: i=4*((row*H+y)*W+x); px[i]=max(px[i],v); px[i+1]=max(px[i+1],v*.10); px[i+2]=max(px[i+2],v*.03)
    for row,t in enumerate(rows):
        x=8
        for ch in t:
            if ch=='.':
                for a in range(3):
                    for b in range(3): dot(row,x-3+a,7+b,1.)
                continue
            for s in 'abcdefg':
                v=1. if s in SEG[ch] else .07
                for q in range(9):
                    for w in range(3):
                        X,Y={'a':(2+q,24+w),'g':(2+q,12+w),'d':(2+q,0+w),'f':(0+w,15+q),'b':(11+w,15+q),'e':(0+w,3+q),'c':(11+w,3+q)}[s]; dot(row,x+X+Y//9,7+Y,v)
            x+=22
        for k,bits in enumerate(('10000 10000 10000 10000 11111','11110 10001 11110 10001 11110')):
            for j,line in enumerate(bits.split()):
                for i,c in enumerate(line):
                    if c=='1':
                        for a in range(2):
                            for b in range(2): dot(row,99+k*13+i*2+a,17-j*2+b,.8)
    im=D.images.new('LOOK_SCALE',W,H*4); im.pixels=px; im.pack(); g=_g('红字显示'); em=next(n for n in g.N if n.type=='EMISSION'); O=g.xyz(g.N.new('ShaderNodeTexCoord').outputs['Object']); rn=g.N.new('ShaderNodeObjectInfo').outputs['Random']
    u=g.m('DIVIDE',g.m('ADD',O[0],.11),.22); v=g.m('DIVIDE',g.m('ADD',g.m('DIVIDE',g.m('SUBTRACT',O[2],1.03),.07),g.m('FLOOR',g.m('MULTIPLY',rn,3.99))),4.); n=g.N.new('ShaderNodeTexImage'); n.image=im; g.put(n.inputs[0],g.vec(u,v,0.)); g.put(em.inputs['Color'],n.outputs[0]); g.put(em.inputs['Strength'],g.m('MULTIPLY',g.src(em.inputs['Strength']),.55))
def _tools():
    """render script"""
    import bmesh; r=random.Random(88); bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); col=D.collections['地上东西']; Z=V((0,0,1)); ROWS=[-9,-15,-26,-35,2,11,20,29,38]
    def put(me,p,rot): o=D.objects.new('LOOK_TOOL',me); col.objects.link(o); o.location=p; o.rotation_euler=rot; return o
    def surf(x,y,z=1.7): ok,p,n,_,o,_=S.ray_cast(dg,V((x,y,z)),V((0,0,-1))); return (p,n,o.name) if ok else (None,None,'')
    vs=[];fs=[]; N=9
    for t,(y,w,h) in enumerate(((0.,.062,.055),(.10,.060,.050),(.19,.050,.030),(.225,.040,.012))):
        for i in range(N): a=math.pi*i/(N-1); vs.append((-w*math.cos(a),y,h-h*math.sin(a)*1.0+.0))
        if t: fs+=[(N*(t-1)+i,N*(t-1)+i+1,N*t+i+1,N*t+i) for i in range(N-1)]
    fs.append(tuple(range(N))); n0=len(vs)
    for y,q in((0.,.010),(-.02,.013),(-.11,.014),(-.125,.009)): vs+=[(q*math.cos(k*.785),y,.036+q*math.sin(k*.785)) for k in range(8)]
    for j in range(3): fs+=[(n0+8*j+k,n0+8*j+(k+1)%8,n0+8*j+8+(k+1)%8,n0+8*j+8+k) for k in range(8)]
    fs.append(tuple(n0+24+k for k in range(8))); sc=D.meshes.new('LOOK_SCOOP'); sc.from_pydata(vs,[],fs); sc.materials.append(D.materials['镀锌']); sc.polygons.foreach_set('use_smooth',[True]*len(fs)); k=[0,0,0,0]
    pm,g,b=_mat('LOOK_WRAP',(.55,.53,.47),.62); v=g.N.new('ShaderNodeTexCoord').outputs['Object']; g.put(b.inputs['Base Color'],g.mix(g.ramp(g.noise(v,14.,3.),.42,.62),(.52,.50,.44,1),(.24,.18,.13,1))); wraps=[]
    for i in range(4):
        bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=4,radius=.06); of=V((i*7.7,2,3))
        for q in bm.verts: c=q.co*18+of; d=abs(noise.noise(c*.9))*1.1+abs(noise.noise(c*2.1))*.45; q.co=q.co*(1.28-d)*V((1,1,1)).length/1.732; q.co.z=q.co.z*(.62+.1*i)
        lo=min(q.co.z for q in bm.verts)
        for q in bm.verts: q.co.z-=lo
        m=D.meshes.new(f'LOOK_WRAP{i}'); bm.to_mesh(m); bm.free(); m.materials.append(pm); wraps.append(m)
    hoses=[]
    for i in range(3):
        P=[]; R0=.27; q=random.Random(50+i); tot=int(3.6*28)
        for j in range(tot): a=j*2*math.pi/28; R=R0+.03*math.sin(a*.37+i)+.05*noise.noise(V((a*.3,i,0))); P.append(V((R*math.cos(a)+.012*a*.4,R*math.sin(a)*(.86+.05*i),.014+.021*(a/6.283)*(.5+.5*math.sin(a*1.1+i)))))
        d=(P[-1]-P[-2]).normalized(); a=math.atan2(d.y,d.x)
        for j in range(60): a+=.05*math.sin(j*.13+i)+q.gauss(0,.012); P.append(P[-1]+V((math.cos(a),math.sin(a),0))*.028); P[-1].z=max(.0125,P[-1].z*.93)
        vs=[];fs=[]
        for j,p in enumerate(P):
            t=(P[min(j+1,len(P)-1)]-P[max(j-1,0)]).normalized(); u=t.cross(Z).normalized(); w=u.cross(t)
            vs+=[p+(u*math.cos(e*1.0472)+w*math.sin(e*1.0472))*.012 for e in range(6)]
            if j: fs+=[(6*j-6+e,6*j-6+(e+1)%6,6*j+(e+1)%6,6*j+e) for e in range(6)]
        m=D.meshes.new(f'LOOK_HOSE{i}'); m.from_pydata(vs,[],fs); m.materials.append(D.materials['绿水管']); m.polygons.foreach_set('use_smooth',[True]*len(fs)); hoses.append(m)
    for y0 in ROWS:
        for s in(-1,1):
            for _ in range(14):
                x,y=s*r.uniform(5.7,6.8),y0+r.uniform(-3,3.6); p,n,nm=surf(x,y)
                if p is not None and nm.startswith('冰面') and _nohat(x,y,.35): put(sc,p+Z*.004,(r.uniform(-.25,.05),r.uniform(-.2,.2),r.uniform(0,6.28))); k[0]+=1; break
            for _ in range(10):
                x,y=s*r.uniform(3.7,4.4),y0+r.uniform(-3.5,3.5)
                if all((q:=surf(x+a,y+b))[0] is not None and q[0].z<.03 for a in(-.3,0,.3) for b in(-.3,0,.3)) and _nohat(x,y,.6): put(r.choice(hoses),(x,y,.002),(0,0,r.uniform(0,6.28))); k[1]+=1; break
            for _ in range(6):
                x,y=s*(3.4+abs(r.gauss(0,1.3))),y0+r.uniform(-4,4); p,n,nm=surf(x,y)
                if p is not None and p.z<1.2 and n.z>.95 and not nm.startswith(('HEARSE','软')) and _nohat(x,y,.3): t=r.uniform(.6,1.35); o=put(r.choice(wraps),p,(0,0,r.uniform(0,6.28))); o.scale=(t,t,t*r.uniform(.6,1)); k[2]+=1
            for _ in range(5):
                x,y=s*r.uniform(3.6,6.9),y0+r.uniform(-3.5,3.5); p,n,nm=surf(x,y); c=D.collections.get(r.choice(('件_绿手套','件_garden_gloves_01')))
                if p is not None and p.z<1.1 and n.z>.97 and _nohat(x,y,.35): o=D.objects.new('LOOK_GLOVE',None); col.objects.link(o); o.instance_type='COLLECTION'; o.instance_collection=c; o.location=p; o.rotation_euler=(0,0,r.uniform(0,6.28)); k[3]+=1; break
    print('TOOLS scoops,hoses,wrap,gloves',k)
def _lot():
    """render script"""
    g=_g('积雪沥青'); b=g.N['Principled BSDF']; p=g.pos(); bu=[n for n in g.N if n.type=='BUMP'][-1]; bu.inputs['Strength'].default_value=.45
    d=g.ramp(g.noise(p,.55,5.,.65,.8),.40,.66); h=g.N.new('ShaderNodeHueSaturation'); h.inputs['Saturation'].default_value=.35; g.put(h.inputs['Color'],g.src(b.inputs['Base Color'])); g.put(b.inputs['Base Color'],g.mix(g.m('MULTIPLY',d,.55),h.outputs[0],(.13,.125,.12,1)))
    sl,g,b=_mat('LOOK_SLUSH',(.05,.05,.052),.25); p=g.pos(); n=g.noise(p,3.2,5.,.7); g.put(b.inputs['Base Color'],g.mix(g.ramp(n,.50,.66),(.018,.018,.020,1),(.24,.245,.25,1))); g.put(b.inputs['Roughness'],g.ramp(n,.40,.64,.07,.65)); bn=g.N.new('ShaderNodeBump'); bn.inputs['Distance'].default_value=.02; bn.inputs['Strength'].default_value=.5; g.put(bn.inputs['Height'],g.noise(p,11.,4.,.6)); g.put(b.inputs['Normal'],bn.outputs[0])
    sn,g,b=_mat('LOOK_DIRTYSNOW',(.5,.5,.52),.75); p=g.pos(); z=g.xyz(p)[2]; n=g.noise(p,5.,5.,.7); c=g.mix(g.ramp(n,.38,.62),(.62,.64,.68,1),(.20,.19,.18,1)); g.put(b.inputs['Base Color'],g.mix(g.ramp(z,-.03,.05,.75,0.),c,(.07,.065,.06,1))); bn=g.N.new('ShaderNodeBump'); bn.inputs['Distance'].default_value=.02; g.put(bn.inputs['Height'],g.noise(p,30.,4.,.7)); g.put(b.inputs['Normal'],bn.outputs[0])
    paths=[((-.3,50.5),(-.2,60),(.8,72),(6,84),(22,90),(45,92)),((.8,50.5),(1.2,58),(-1.,70),(-9,82),(-26,88),(-48,90)),((-1.4,51.5),(-6,60),(-16,64),(-30,66),(-50,67)),((2.,52),(7,60),(17,64),(33,65),(52,66)),((-48,94),(-20,93.4),(10,94),(50,93.6)),((9.,54),(12,66),(13,80),(20,92))]
    r=random.Random(19); SV=[];SF=[];RV=[];RF=[]
    def spline(P,step=.28):
        out=[]; Q=[V((*q,0)) for q in P]; Q=[2*Q[0]-Q[1]]+Q+[2*Q[-1]-Q[-2]]
        for i in range(1,len(Q)-2):
            a,b_,c_,d_=Q[i-1:i+3]; m=max(2,int((c_-b_).length/step))
            for j in range(m): t=j/m; out.append(.5*((2*b_)+(c_-a)*t+(2*a-5*b_+4*c_-d_)*t*t+(3*b_-a-3*c_+d_)*t**3))
        return out
    for k,P in enumerate(paths):
        L=spline(P)
        for side in(-.80,.80):
            wob=[noise.noise(V((i*.05,k*3.1,side)))*.14 for i in range(len(L))]; n0=len(SV); m0=len(RV)
            for i,q in enumerate(L):
                t=(L[min(i+1,len(L)-1)]-L[max(i-1,0)]).normalized(); u=V((-t.y,t.x,0)); c=q+u*(side+wob[i]); hw=.125+.035*noise.noise(V((i*.11,k,9)))
                SV+=[c-u*hw+V((0,0,-.024)),c+u*hw+V((0,0,-.024))]
                for e in(-1,1):
                    amp=max(.0,.045+.075*noise.noise(V((i*.16,k*5.3+e,side*4))))*min(1,i/8,(len(L)-1-i)/8); w=.07+.07*abs(noise.noise(V((i*.13,k*2.+e*9,side))))
                    for f,hh in((0.,-.031),(.35,.55),(.7,1.),(1.2,.72),(2.,.18),(2.9,-.031)): RV.append(c+u*e*(hw-.02+w*f)+V((r.gauss(0,.008),r.gauss(0,.008),hh if hh<0 else -.03+amp*hh*r.uniform(.75,1.2))))
                if i:
                    a=n0+2*i; SF.append((a-2,a-1,a+1,a)); a=m0+12*i
                    for e in(0,6): RF+=[(a-12+e+j,a-12+e+j+1,a+e+j+1,a+e+j) for j in range(5)]
    for name,vv,ff,mm in(('LOOK_SLUSH',SV,SF,sl),('LOOK_BERM',RV,RF,sn)):
        me=D.meshes.new(name); me.from_pydata(vv,[],ff); me.materials.append(mm); me.polygons.foreach_set('use_smooth',[True]*len(ff)); o=D.objects.new(name,me); D.collections['停车场'].objects.link(o); print('LOT',name,len(vv))
for fn in(_slim,_walls,_floor,_melt,_foam,_steel,_tubes,_pools,_lamps,lambda:_haze(5800.),_sway,_litter,_posts,_drains,_boxes,_faded,_signs,_crowd,_tools,_lot): print('LOOK',getattr(fn,'__name__','')); fn()
import look; look.wear(1.0)
for nt in [D.node_groups['LOOK_WEAR']]+[m.node_tree for m in D.materials if m.node_tree]:
    for n in nt.nodes:
        if n.type in('AMBIENT_OCCLUSION','BEVEL'): n.samples=min(n.samples,2)
S['LOOK_BAKED']=1
t=D.texts['market_switch']; q=t.as_string(); a="    bpy.context.scene.view_settings.exposure=1.35 if 外 else .25\n"; assert a in q
q=q.replace(a,a+"    for n in w.node_tree.nodes:\n        if n.type=='BACKGROUND':n.inputs[1].default_value=1. if 外 else .14\n").replace('(.95,.98,.94)','(.80,.93,1.)'); t.clear(); t.write(q)
for n in('Diffuse.jpg.003','Diffuse.jpg.005'):
    im=D.images[n]; cs=im.colorspace_settings.name; im.scale(1024,1024); im.file_format='JPEG'; q=bpy.app.tempdir+n+'.jpg'; im.save(filepath=q,quality=84); a=D.images.load(q); a.colorspace_settings.name=cs; im.user_remap(a); D.images.remove(im); a.pack(); a.name=n; a.filepath='//'+n; print('PACK',n,os.path.getsize(q))
for _ in range(2): D.orphans_purge(do_local_ids=True,do_linked_ids=True,do_recursive=True)
out=sys.argv[-1]; bpy.ops.wm.save_as_mainfile(filepath=out,compress=True); print('OUT',os.path.getsize(out)/1e6)
