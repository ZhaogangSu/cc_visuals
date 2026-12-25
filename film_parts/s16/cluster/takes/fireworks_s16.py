"""render script"""
import bpy, math, sys, os
import numpy as np
FPS=30.; G0=9.81; GROUND=-95.; EYE=(-12.,-6.,2.5); WIND=(-1.4,-5.0,.2)
RGB=dict(gold=(1,.47,.13),green=(.10,1,.22),purple=(.46,.13,1),violet=(.80,.16,.95),white=(1,.86,.68),silver=(.80,.89,1),red=(1,.085,.045),blue=(.10,.24,1),lemon=(1,.80,.16),orange=(1,.27,.04))

KIND=dict(
 peony  =dict(n=640,m=7, k=1.50,L=2.2,tau=.085,tr=.40,gl=.0,tl=.0, sp=.050,rw=1.0, amp=3.0),
 pistil =dict(n=560,m=7, k=1.50,L=2.3,tau=.095,tr=.40,gl=.0,tl=.0, sp=.045,rw=1.0, amp=3.0),
 chrys  =dict(n=560,m=14,k=1.35,L=2.7,tau=.42, tr=.34,gl=.45,tl=.75,sp=.055,rw=.95,amp=2.6),
 willow =dict(n=330,m=30,k=.62, L=8.0,tau=2.1, tr=.50,gl=.75,tl=1.,sp=.085,rw=.85,amp=1.35),
 crackle=dict(n=340,m=9, k=1.45,L=2.1,tau=.17, tr=.38,gl=.6,tl=1., sp=.070,rw=.9, amp=1.5),
 palm   =dict(n=24, m=26,k=.85, L=3.7,tau=.95, tr=.62,gl=.65,tl=1.,sp=.090,rw=1.25,amp=2.6))
REG=[]
A0=.4/FPS

class _B:
    def __radd__(s,o):return s+o
    def __rmul__(s,o):return s*o
    def __rsub__(s,o):return s*-1.+o
    def __rtruediv__(s,o):return s**-1.*o
    def sat(s):return s.max(0.).min(1.)
    def step(s,a,b):x=((s-a)/(b-a)).sat();return x*x*(3.-2.*x)
class _P(_B):
    def __init__(s,a):s.a=np.asarray(a,float)
    def _o(s,o):return o.a if isinstance(o,_P) else o
    def __add__(s,o):return _P(s.a+s._o(o))
    def __sub__(s,o):return _P(s.a-s._o(o))
    def __mul__(s,o):return _P(s.a*s._o(o))
    def __truediv__(s,o):return _P(s.a/s._o(o))
    def __pow__(s,o):return _P(s.a**s._o(o))
    def __gt__(s,o):return _P((s.a>s._o(o))*1.)
    def max(s,o):return _P(np.maximum(s.a,s._o(o)))
    def min(s,o):return _P(np.minimum(s.a,s._o(o)))
    def sin(s):return _P(np.sin(s.a))
    def exp(s):return _P(np.exp(s.a))
class _N(_B):
    def __init__(s,t,k):s.t,s.k=t,k
    def _m(s,op,*a):
        n=s.t.nodes.new('ShaderNodeMath');n.operation=op
        for i,x in enumerate((s,)+a):
            if isinstance(x,_N):s.t.links.new(x.k,n.inputs[i])
            else:n.inputs[i].default_value=x
        return _N(s.t,n.outputs[0])
    def __add__(s,o):return s._m('ADD',o)
    def __sub__(s,o):return s._m('SUBTRACT',o)
    def __mul__(s,o):return s._m('MULTIPLY',o)
    def __truediv__(s,o):return s._m('DIVIDE',o)
    def __pow__(s,o):return s._m('POWER',o)
    def __gt__(s,o):return s._m('GREATER_THAN',o)
    def max(s,o):return s._m('MAXIMUM',o)
    def min(s,o):return s._m('MINIMUM',o)
    def sin(s):return s._m('SINE')
    def exp(s):return s._m('EXPONENT')

SCAL=('t0','k','life','sd','tau','hw','tr','rad','gl','tl','rise','fs','sp','wh','cool','ig'); VECS=('c','v','col','c2','w')
def _state(a,lag,t):
    """render script"""
    A=t-a['t0']; ae=A-lag; x=ae.max(0.).min(a['life']); y=x/a['life']; k=a['k']; rise=a['rise']; sd=a['sd']
    q=(1.-(k*x*-1.).exp())/k; go=q*(1.-rise)+y*(1.75-y*.75)*rise
    fall=(x-q)*G0/k*(1.-rise); air=A.max(0.)*(1.-rise)+lag*rise
    wob=rise*y*(1.-y)*4.; jit=lag*.55
    dx=wob*((x*8.3+sd).sin()*.9+(x*19.+sd*3.).sin()*.35)+(ae*23.+sd*5.).sin()*jit
    dy=wob*((x*7.1+sd*2.).sin()*1.1+(x*17.+sd).sin()*.35)+(ae*29.+sd*9.).sin()*jit
    c,v,w=a['c'],a['v'],a['w']
    P=[c[0]+v[0]*go+w[0]*air+dx,c[1]+v[1]*go+w[1]*air+dy,c[2]+v[2]*go+w[2]*air-fall-(lag*lag*3.).min(lag*2.6)*a['fs']]
    on=(ae>0.)*(a['life']-ae>0.)
    hot=(x*-19.).exp()*(1.-rise)*a['wh']
    speed=a['sp']*(k*x*-1.).exp()*(1.-rise)+a['sp']*(.875-y*.75)*rise
    ex=((4./(1.+speed*.033)).min(3.))**.45
    end=y.step(.70,1.)
    fl=1.-end*.55*((A*61.+sd*7.).sin()*(A*43.+sd*13.).sin()+1.)*.5
    S=on*(1.+hot*2.6)*(rise+(1.-rise)*((ae-a['ig'])/.08).step(0.,1.).max(a['ig']*-1000.+1.))*ex*(1.-y.step(.80,1.)*.93)*fl
    gr=((ae*131.+sd*11.).sin()*(ae*83.+sd*17.).sin()*.5+.5).step(.30,.80)*1.75
    z=lag/a['tau']; tail=(z*-1.).exp()*a['tr']*(1.-a['gl']*(1.-gr))*(rise+(1.-rise)*ae.step(.05,.42)*(ae/A.max(.01)).step(.15,.80).max(A.step(.35,1.3)))
    hl=lag/(A.step(.05,.6)*(1.-rise)*.016+rise*.016+.014); head=(hl*hl*-1.).exp()*a['hw']
    em=S*(head+tail)
    m=(y+(sd*3.).sin()*.05).step(.42,.60); red=end*a['cool']; tc=a['tl']*z.step(.05,1.1); em_h=(hot*1.25).sat()*.92
    old=z.step(.8,2.8)*a['tl']; C=[]
    for i in range(3):
        u=a['col'][i]*(1.-m)+a['c2'][i]*m
        u=u*(1.-tc)+(1.,.40,.085)[i]*tc; u=u*(1.-em_h)+(1.,.90,.74)[i]*em_h
        u=u*(1.-red)+(.62,.055,.010)[i]*red; u=u*(1.-old)+(.85,.15,.018)[i]*old
        C.append(u*em)
    R=a['rad']*(1.-z.step(0.,3.)*.62)*(rise+(1.-rise)*(A.step(0.,.45)*.62+.38).max(1.-a['wh']))*(em>.0015)
    return P,R,C

def _group():
    g=bpy.data.node_groups.get('FW16')
    if g:return g
    g=bpy.data.node_groups.new('FW16','GeometryNodeTree');N=g.nodes;L=g.links
    g.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');g.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    gi=N.new('NodeGroupInput');go=N.new('NodeGroupOutput')
    def at(name,vec=False):
        n=N.new('GeometryNodeInputNamedAttribute');n.data_type='FLOAT_VECTOR' if vec else 'FLOAT';n.inputs[0].default_value=name;o=next(x for x in n.outputs if x.enabled and x.name=='Attribute')
        if not vec:return _N(g,o)
        s=N.new('ShaderNodeSeparateXYZ');L.new(o,s.inputs[0]);return [_N(g,x) for x in s.outputs]
    def comb(a):
        n=N.new('ShaderNodeCombineXYZ')
        for i,x in enumerate(a):L.new(x.k,n.inputs[i])
        return n.outputs[0]
    a={q:at(q) for q in SCAL};a.update({q:at(q,True) for q in VECS})
    P,R,C=_state(a,at('lag'),_N(g,N.new('GeometryNodeInputSceneTime').outputs['Frame'])/FPS)
    sp=N.new('GeometryNodeSetPosition');L.new(gi.outputs[0],sp.inputs['Geometry']);L.new(comb(P),sp.inputs['Position'])
    st=N.new('GeometryNodeStoreNamedAttribute');st.data_type='FLOAT_VECTOR';st.domain='POINT';st.inputs['Name'].default_value='fc';L.new(sp.outputs[0],st.inputs['Geometry']);L.new(comb(C),next(q for q in st.inputs if q.name=='Value' and q.enabled))
    sr=N.new('GeometryNodeSetCurveRadius');L.new(st.outputs[0],sr.inputs[0]);L.new(R.k,sr.inputs['Radius']);L.new(sr.outputs[0],go.inputs[0]);return g
def _mat():
    m=bpy.data.materials.get('fw16_star')
    if m:return m
    m=bpy.data.materials.new('fw16_star');m.use_nodes=True;t=m.node_tree;t.nodes.clear();m.cycles.emission_sampling='NONE'
    a=t.nodes.new('ShaderNodeAttribute');a.attribute_name='fc';e=t.nodes.new('ShaderNodeEmission');t.links.new(a.outputs['Vector'],e.inputs[0]);o=t.nodes.new('ShaderNodeOutputMaterial');t.links.new(e.outputs[0],o.inputs[0]);return m
def _mat_smoke():
    """render script"""
    m=bpy.data.materials.get('fw16_smoke')
    if m:return m
    m=bpy.data.materials.new('fw16_smoke');m.use_nodes=True;t=m.node_tree;t.nodes.clear();N=t.nodes;L=t.links
    tc=N.new('ShaderNodeTexCoord').outputs['Object'];oi=N.new('ShaderNodeObjectInfo');sc=N.new('ShaderNodeSeparateColor');L.new(oi.outputs['Color'],sc.inputs[0]);den,evo,sd=[_N(t,x) for x in sc.outputs]
    def vm(op,a,b=None,sca=None):
        n=N.new('ShaderNodeVectorMath');n.operation=op;L.new(a,n.inputs[0])
        if b is not None:
            if hasattr(b,'links'):L.new(b,n.inputs[1])
            else:n.inputs[1].default_value=b
        if sca is not None:n.inputs['Scale'].default_value=sca
        return n.outputs['Value'] if op=='LENGTH' else n.outputs[0]
    def nz(v,s,d,w,rough=.58,dist=0.):
        n=N.new('ShaderNodeTexNoise');n.noise_dimensions='4D';L.new(v,n.inputs['Vector']);n.inputs['Scale'].default_value=s;n.inputs['Detail'].default_value=d;n.inputs['Roughness'].default_value=rough;n.inputs['Distortion'].default_value=dist;L.new(w.k,n.inputs['W']);return _N(t,n.outputs[0])
    r=_N(t,vm('LENGTH',tc));big=nz(tc,1.7,3,sd*37.+evo,.60,.35)
    fil=nz(vm('ADD',vm('SCALE',vm('NORMALIZE',tc),sca=3.1),vm('SCALE',tc,sca=.55)),1.6,1,sd*37.+evo*.6+9.)
    core=r.step(.0,.45)-1.;d=(big-.44+(fil-.5)*r*.8+core*.12).step(.0,.30)*(1.-(r+(big-.5)*.8).step(.42,.93))*(1.-r.step(.86,.99))
    v=N.new('ShaderNodeVolumeScatter');v.inputs['Color'].default_value=(.90,.87,.83,1);v.inputs['Anisotropy'].default_value=.05;L.new((d*den).k,v.inputs['Density']);o=N.new('ShaderNodeOutputMaterial');L.new(v.outputs[0],o.inputs['Volume']);return m
def _card():
    """render script"""
    me=bpy.data.meshes.get('fw16_card')
    if me:return me
    m=bpy.data.materials.new('fw16_card');m.use_nodes=True;t=m.node_tree;t.nodes.clear();N=t.nodes;L=t.links;tc=N.new('ShaderNodeTexCoord').outputs['Object'];oi=N.new('ShaderNodeObjectInfo');sc=N.new('ShaderNodeSeparateColor');L.new(oi.outputs['Color'],sc.inputs[0]);den,evo,sd=[_N(t,x) for x in sc.outputs]
    ln=N.new('ShaderNodeVectorMath');ln.operation='LENGTH';L.new(tc,ln.inputs[0]);r=_N(t,ln.outputs['Value']);n=N.new('ShaderNodeTexNoise');n.noise_dimensions='4D';L.new(tc,n.inputs['Vector']);n.inputs['Scale'].default_value=1.7;n.inputs['Detail'].default_value=5;n.inputs['Distortion'].default_value=.4;L.new((sd*37.+evo).k,n.inputs['W']);b=_N(t,n.outputs[0])
    al=(b-.38).step(.0,.34)*(1.-(r+(b-.5)*.9).step(.30,.88))*(1.-r.step(.80,.98))*den
    a=N.new('ShaderNodeBsdfDiffuse');q=N.new('ShaderNodeBsdfTranslucent');a.inputs[0].default_value=q.inputs[0].default_value=(.42,.40,.38,1);h=N.new('ShaderNodeMixShader');L.new(a.outputs[0],h.inputs[1]);L.new(q.outputs[0],h.inputs[2]);tr=N.new('ShaderNodeBsdfTransparent');x=N.new('ShaderNodeMixShader');L.new(al.k,x.inputs[0]);L.new(tr.outputs[0],x.inputs[1]);L.new(h.outputs[0],x.inputs[2]);o=N.new('ShaderNodeOutputMaterial');L.new(x.outputs[0],o.inputs[0])
    me=bpy.data.meshes.new('fw16_card');me.from_pydata([(-1,-1,0),(1,-1,0),(1,1,0),(-1,1,0)],[],[(0,1,2,3)]);me.materials.append(m);return me
def _ball():
    me=bpy.data.meshes.get('fw16_puff')
    if me:return me
    import bmesh
    b=bmesh.new();bmesh.ops.create_icosphere(b,subdivisions=3,radius=1.);me=bpy.data.meshes.new('fw16_puff');b.to_mesh(me);b.free();me.materials.append(_mat_smoke());return me

def _sphere(rg,n,rough=.075):
    i=np.arange(n)+.5;z=1-2*i/n;p=i*2.399963;d=np.stack([np.sqrt(1-z*z)*np.cos(p),np.sqrt(1-z*z)*np.sin(p),z],1)+rg.normal(0,rough+.35/math.sqrt(n),(n,3));d/=np.linalg.norm(d,axis=1)[:,None]
    q,r=np.linalg.qr(rg.normal(size=(3,3)));return d@q.T
class _Strands:
    def __init__(s,rg):s.d={q:[] for q in SCAL+VECS};s.lag=[];s.sz=[];s.rg=rg
    def add(s,n,m,reach=3.3,**k):
        """render script"""
        b=dict(k=1.5,tau=.1,hw=1.,tr=.4,gl=0.,tl=0.,rise=0.,fs=1.,wh=1.,cool=1.,ig=0.,w=(0,0,0));b.update(k);b['sd']=s.rg.uniform(.5,60,n);b.setdefault('c2',b['col'])
        b['sp']=np.linalg.norm(np.broadcast_to(np.asarray(b['v'],float),(n,3)),axis=1)*(2./np.broadcast_to(b['life'],(n,)) if np.max(b['rise'])>0 else 1.)
        for q in SCAL:s.d[q].append(np.broadcast_to(np.asarray(b[q],float),(n,)).copy())
        for q in VECS:s.d[q].append(np.broadcast_to(np.asarray(b[q],float),(n,3)).copy())
        u=np.linspace(0,1,m)**1.55;s.lag.append((np.broadcast_to(np.asarray(b['tau'],float),(n,))[:,None]*reach*u[None]).ravel());s.sz+=[m]*n
    def pack(s):
        s.d={q:np.concatenate(x).astype(np.float32) for q,x in s.d.items()};s.lag=np.concatenate(s.lag).astype(np.float32);s.sz=np.array(s.sz);s.ix=np.repeat(np.arange(len(s.sz)),s.sz);s.seg=np.flatnonzero(np.diff(s.ix)==0);return s
    def eval(s,frame):
        a={q:_P(s.d[q][s.ix]) for q in SCAL};a.update({q:[_P(s.d[q][s.ix,i]) for i in range(3)] for q in VECS})
        P,R,C=_state(a,_P(s.lag),_P(np.full(len(s.lag),frame/FPS)));return np.stack([x.a for x in P],1),R.a,np.stack([x.a for x in C],1)
    def flux(s,frame):
        """render script"""
        P,R,C=s.eval(frame);i=s.seg;l=np.linalg.norm(P[i+1]-P[i],axis=1)+(s.lag[i]==0)*R[i]*2;e=(C[i]+C[i+1])*.5*(l*(R[i]+R[i+1])*.5*2*math.pi**2)[:,None];w=e.sum(1);W=w.sum()
        return e.sum(0),(P[i]*w[:,None]).sum(0)/W if W>1e-6 else None
def _rgb(c):return np.array(RGB[c] if isinstance(c,str) else c,float)

class Shell:pass
def shell(pos,frame,kind='peony',color='gold',size=8,seed=1,*,eye=EYE,gain=3.,boost=1.,lod=1.,smoke=1.,rise=1.,wind=WIND,coll=None,px=2.5e-4):
    rg=np.random.default_rng([2516,int(seed)]);K=dict(KIND[kind]);pos=np.asarray(pos,float);t0=frame/FPS-A0;R=13.7*size;sc=(size/8)**.35;dist=float(np.linalg.norm(pos-np.asarray(eye)));rad=px*dist*(950/dist)**.4*K['rw']
    n=max(8,int(K['n']*(size/8)**.8*lod)) if kind!='palm' else K['n'];m=K['m'];k=K['k'];L=K['L']*sc;S=_Strands(rg)
    ca,_,cb=(color.partition('>') if isinstance(color,str) else (color,'',''));ca=_rgb(ca);cb=_rgb(cb) if cb else ca
    if kind in('willow','palm'):ca=cb=np.array([1,.50,.15])
    reach=R*k/(1-math.exp(-k*L*.92))
    def burst(n,frac,col,c2,L,**o):
        d=_sphere(rg,n);ax=rg.normal(0,1,(3,3));lump=1+.022*np.sin(d@ax[0]*2.3+rg.uniform(0,6))+.018*np.sin(d@ax[1]*3.7+1)+.015*np.sin(d@ax[2]*6.)
        s=rg.normal(1,K['sp'],n);slow=rg.random(n)<.05;s[slow]*=rg.uniform(.45,.9,slow.sum())
        life=L*np.clip(rg.normal(1,.085,n),.72,1.25);b=dict(m=m,tau=K['tau']*rg.uniform(.8,1.2,n),tr=K['tr'],gl=K['gl'],tl=K['tl'],ig=np.where(rg.random(n)<.16,0.,rg.uniform(.02,.26,n)));b.update(o)
        kk=k*rg.uniform(.94,1.06,n);vv=d*(s*lump*reach*frac)[:,None];tt=np.linspace(.1,14,200)[:,None];q=(1-np.exp(-kk*tt))/kk;z=pos[2]+vv[:,2]*q-(tt-q)*G0/kk;low=z<GROUND+28
        life=np.minimum(life,np.where(low.any(0),tt[low.argmax(0),0],99.)*rg.uniform(.80,1.,n))
        am=np.exp(rg.normal(0,.22,n))[:,None]*K['amp']*boost
        S.add(n,b.pop('m'),c=pos,v=vv,t0=t0,k=kk,life=life,rad=rad*rg.uniform(.85,1.15,n),col=col*am,c2=c2*am,w=wind,**b);return life
    if kind=='palm':
        g=6;d=np.repeat(_sphere(rg,n,.16),g,0)+rg.normal(0,.030,(n*g,3));d[:,2]+=.12;s=np.repeat(rg.uniform(.80,1.05,n),g)*rg.uniform(.80,1.,n*g);am=np.exp(rg.normal(0,.3,n*g))[:,None]*K['amp']*boost
        S.add(n*g,m,c=pos,v=d*(s*reach)[:,None],t0=t0,k=k,life=L*np.repeat(rg.uniform(.85,1.1,n),g)*rg.uniform(.85,1.05,n*g),tau=K['tau']*rg.uniform(.7,1.2,n*g),tr=K['tr'],gl=K['gl'],tl=1.,rad=rad*rg.uniform(.7,1.1,n*g),col=ca*am,w=wind)
    elif kind=='crackle':
        i0=0;life=burst(n,1.,ca,cb,L);S0=_Strands(rg);S0.d={q:[x.copy() for x in v] for q,v in S.d.items()};S0.lag=[np.zeros(n)];S0.sz=[1]*n;g=6
        p=S0.pack();a={q:_P(p.d[q]) for q in SCAL};a.update({q:[_P(p.d[q][:,i]) for i in range(3)] for q in VECS});tc=life*.985;Pc,_,_=_state(a,_P(np.zeros(n)),_P(t0+tc));Pc=np.stack([x.a for x in Pc],1)
        d=rg.normal(size=(n*g,3));d/=np.linalg.norm(d,axis=1)[:,None];wt=rg.choice([0.,1.],n*g,p=[.12,.88])[:,None]
        S.add(n*g,4,c=np.repeat(Pc,g,0)+d*.4,v=d*rg.gamma(6,3.2,n*g)[:,None],t0=np.repeat(t0+tc,g)+rg.uniform(0,.30,n*g)*np.repeat(rg.random(n)<.7,g),k=5.,life=rg.uniform(.07,.19,n*g),tau=.022,tr=.5,rad=rad*rg.uniform(.7,1.25,n*g),col=np.array([1,.84,.58])*wt*7.*boost,wh=0.,cool=.3,w=wind)
    else:burst(n,1.,ca,cb,L)
    if kind=='pistil':
        o=np.array([1,.55,.16]) if color.split('>')[0] not in('gold','lemon','orange') else _rgb('blue')
        burst(max(8,int(n*.24)),.44,o,o,L*.86,ig=rg.uniform(.10,.34,max(8,int(n*.24))))
    if kind=='chrys':burst(max(8,int(n*.12)),.55,ca,cb,L*.7,ig=rg.uniform(.12,.36,max(8,int(n*.12))))
    nf=70;d=_sphere(rg,nf,.3)
    S.add(nf,3,c=pos,v=d*(rg.gamma(3.,55.,nf)*sc)[:,None],t0=t0,k=9.,life=rg.uniform(.022,.058,nf),tau=.006,tr=.6,rad=1.5*sc*rg.uniform(.35,1.2,nf),col=np.array([1,.90,.74])*11.*boost,wh=0.,cool=0.,w=wind)
    T=2.6+.29*size
    if rise>0:
        c0=np.array([pos[0]+rg.uniform(-14,14),pos[1]+rg.uniform(-18,18),GROUND]);nr=5
        S.add(nr,22,c=c0,v=(pos-c0)*np.append(1.,rg.uniform(.985,.998,nr-1))[:,None],t0=t0-T,life=T,rise=1.,tau=np.append(.10,rg.uniform(.25,.55,nr-1)),tr=.55,hw=np.append(1.,np.zeros(nr-1)),gl=.8,tl=1.,rad=rad*np.append(1.,np.full(nr-1,.62)),col=np.array([1,.56,.22])*1.1*rise*boost,cool=.6,w=wind,k=1.,fs=1.6)
        S.d['sd'][-1][:]=S.d['sd'][-1][0]
    S.pack();tag=f'fw16_{len(REG):02d}_{kind}';D=bpy.data;C=coll or D.collections.get('FIREWORKS')
    if C is None:C=D.collections.new('FIREWORKS');bpy.context.scene.collection.children.link(C)

    hc=D.hair_curves.new(tag);hc.add_curves(S.sz.tolist());hc.set_types(type='POLY')
    for q in SCAL:hc.attributes.new(q,'FLOAT','CURVE').data.foreach_set('value',S.d[q])
    for q in VECS:hc.attributes.new(q,'FLOAT_VECTOR','CURVE').data.foreach_set('vector',S.d[q].ravel())
    hc.attributes.new('lag','FLOAT','POINT').data.foreach_set('value',S.lag);P0,_,_=S.eval(frame+20);hc.attributes['position'].data.foreach_set('vector',P0.astype('f').ravel())
    hc.materials.append(_mat());o=D.objects.new(tag,hc);C.objects.link(o);o.modifiers.new('FW16','NODES').node_group=_group()
    o.visible_diffuse=False;o.visible_shadow=False;o.visible_volume_scatter=False
    s=Shell();s.pos,s.frame,s.kind,s.color,s.size,s.R,s.S,s.ob,s.gain,s.dist=pos,int(frame),kind,color,size,R,S,o,gain,dist
    s.f0=int(math.floor(frame-T*FPS)) if rise>0 else int(frame);s.f1=int(math.ceil(max((S.d['t0']+S.d['life']+S.d['tau']*3.3))*FPS))+1
    _span(o,s.f0,s.f1)

    fr=sorted({int(frame)-1,*range(int(frame),int(frame)+14),*range(int(frame)+14,s.f1,3),s.f1});s.env=[];fl0=S.flux(frame)[0]
    l=D.lights.new(tag+'_L','POINT');l.shadow_soft_size=R*.60;lo=D.objects.new(tag+'_L',l);C.objects.link(lo);lo.visible_camera=lo.visible_glossy=lo.visible_transmission=False;last=(pos,np.array([1,.8,.6]))
    for f in fr:
        e,p=S.flux(f) if f>=frame and f<s.f1 else (np.zeros(3),None)
        if f>frame and f<s.f1:e=e+fl0*.6*math.exp(-(f-frame)/4.)
        last=(p if p is not None else last[0],e/e.max() if e.max()>1e-3 else last[1]);s.env.append((f,*(e*gain),*last[0]))
    s.env=np.array(s.env);E=s.env[:,1:4].max(1);col=s.env[:,1:4]/np.maximum(E,1e-9)[:,None]
    for i in range(len(E)-2,-1,-1):
        if E[i]<1e-3:col[i]=col[i+1]
    for i in range(1,len(E)):
        if E[i]<1e-3:col[i]=col[i-1]
    _keys(l,'energy',fr,E[:,None]);_keys(l,'color',fr,col);_keys(lo,'location',fr,s.env[:,4:7]);_span(lo,int(frame),s.f1);s.lamp=lo

    s.puff=None;card=smoke=='card';smoke=1. if card else smoke
    if smoke>0:
        b=D.objects.new(tag+'_S',_card() if card else _ball());C.objects.link(b);s.puff=b;fa,fb=int(frame)+3,int(frame)+300;ts=np.array([fa,*range(int(frame)+10,fb,10),fb]);a=(ts-frame)/FPS;w=np.asarray(wind,float)
        dn=smoke*.023*(105/R)*np.clip((a-.4)/2.0,0,1)**1.5*np.exp(-a/5.5)*np.clip((10-a)/3,0,1);sz=R*(.50+.42*(1-np.exp(-a/.9))+.045*a)
        if card:dn=np.clip(dn*R*.55,0,.6)
        _keys(b,'color',ts,np.stack([dn,a*.07,np.full(len(a),rg.random()),np.ones(len(a))],1));_keys(b,'location',ts,pos+w*a[:,None]+np.array([0,0,-1.2])*a[:,None]);_keys(b,'scale',ts,np.stack([sz*1.02,sz*1.08+a*1.5,sz*.90],1))
        if card:
            from mathutils import Vector
            f=pos-np.asarray(eye);f/=np.linalg.norm(f);b.delta_location=tuple(f*R*.6);b.rotation_euler=Vector(-f).to_track_quat('Z','Y').to_euler()
        else:b.rotation_euler=tuple(rg.uniform(0,6.28,3)*np.array([.08,.08,1]));b.visible_shadow=False;b.visible_diffuse=False;b.visible_glossy=False;_span(b,fa,fb)
    REG.append(s);return s
def _fcurves(idb):
    ad=idb.animation_data;a=ad.action;return a.layers[0].strips[0].channelbag(ad.action_slot).fcurves
def _keys(idb,path,frames,vals,interp='LINEAR'):
    vec=vals.shape[1]>1;setattr(idb,path,tuple(map(float,vals[0])) if vec else type(getattr(idb,path))(vals[0][0]));idb.keyframe_insert(path,frame=float(frames[0]))
    for fc in _fcurves(idb):
        if fc.data_path!=path:continue
        kp=fc.keyframe_points;kp.add(len(frames)-1);co=np.empty((len(frames),2));co[:,0]=frames;co[:,1]=vals[:,fc.array_index];kp.foreach_set('co',co.ravel())
        for k in kp:k.interpolation=interp
        fc.update()
def _span(o,f0,f1):
    for q in('hide_render','hide_viewport'):_keys(o,q,[f0-1,f0,f1],np.array([[1.],[0.],[1.]]),'CONSTANT')
def light_at(p,f,shells=None):
    """render script"""
    e=np.zeros(3);p=np.asarray(p,float)
    for s in(REG if shells is None else shells):
        if s.env[0,0]<f<s.env[-1,0]:
            v=[np.interp(f,s.env[:,0],s.env[:,i]) for i in range(1,7)];e+=np.array(v[:3])/(4*math.pi*np.sum((np.array(v[3:])-p)**2))
    return e
def show(rows,shift=0,**k):
    """render script"""
    return [shell(r[0],r[1]+shift,*r[2:6],**{**k,**(r[6] if len(r)>6 else {})}) for r in rows]
def clouds(z=330.,center=(-900.,190.),radius=430.,albedo=.23,coll=None):
    """render script"""
    D=bpy.data;m=D.materials.new('fw16_cloud');m.use_nodes=True;t=m.node_tree;t.nodes.clear();N=t.nodes;L=t.links;P=N.new('ShaderNodeNewGeometry').outputs['Position']
    def nz(s,d,st):
        mp=N.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=st;L.new(P,mp.inputs[0]);n=N.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=s;n.inputs['Detail'].default_value=d;n.inputs['Roughness'].default_value=.52;n.inputs['Distortion'].default_value=.4;L.new(mp.outputs[0],n.inputs['Vector']);return _N(t,n.outputs[0])
    s=N.new('ShaderNodeSeparateXYZ');L.new(P,s.inputs[0]);dx=(_N(t,s.outputs[0])-center[0])/radius;dy=(_N(t,s.outputs[1])-center[1])/radius
    f=((dx*dx+dy*dy)*-.9).exp()*(nz(.0042,4,(1,.6,1))*.75+nz(.017,3,(1,.7,1))*.25).step(.22,.80)*albedo
    c=N.new('ShaderNodeCombineColor')
    for i,k in enumerate((1.,.985,.96)):L.new((f*k).k,c.inputs[i])
    b=N.new('ShaderNodeBsdfDiffuse');L.new(c.outputs[0],b.inputs[0]);o=N.new('ShaderNodeOutputMaterial');al=((dx*dx+dy*dy)*-.5).exp().step(.02,.60)*.92;tr=N.new('ShaderNodeBsdfTransparent');mx=N.new('ShaderNodeMixShader');L.new(al.k,mx.inputs[0]);L.new(tr.outputs[0],mx.inputs[1]);L.new(b.outputs[0],mx.inputs[2]);L.new(mx.outputs[0],o.inputs[0])
    me=D.meshes.new('fw16_cloud');me.from_pydata([(x,y,z) for x,y in((-4500,-3500),(-60,-3500),(-60,3500),(-4500,3500))],[],[(0,1,2,3)]);me.materials.append(m);o=D.objects.new('fw16_cloud',me);(coll or bpy.context.scene.collection).objects.link(o);o.visible_shadow=o.visible_diffuse=False;return o
def at(az,dist,z,eye=EYE):
    """render script"""
    a=math.radians(az);return (round(eye[0]+dist*math.cos(a),1),round(eye[1]+dist*math.sin(a),1),z)

SHOW_2506=[(at(163,935,140),13,'chrys','gold',10,1),(at(172,930,62),40,'peony','red>silver',8,2),(at(153,980,112),62,'pistil','purple',8,3),(at(166,965,76),80,'crackle','gold',8,4),
 (at(158,940,170),98,'willow','gold',10,5),(at(176,920,96),120,'peony','green>white',8,6),(at(149,1010,70),138,'pistil','red',8,7),(at(168,945,162),156,'chrys','gold>green',10,8),
 (at(157,960,58),182,'palm','gold',8,9),(at(173,925,118),196,'peony','purple>silver',8,10),(at(151,1000,146),214,'pistil','green',10,11),(at(161,470,150),236,'willow','gold',12,12,{'gain':1.5,'lod':1.4}),
 (at(147,1010,126),262,'peony','red>gold',10,13),(at(118,1080,190),284,'chrys','gold',12,14),(at(131,1000,82),306,'crackle','gold',8,15),(at(107,1150,148),326,'pistil','purple',10,16,{'gain':9.}),
 (at(150,960,136),343,'peony','green>white',10,17,{'gain':9.}),(at(166,930,170),354,'chrys','gold',12,18,{'gain':9.}),(at(158,940,196),372,'willow','gold',12,19,{'gain':9.})]
_k25=[('peony','gold'),('peony','green'),('pistil','purple'),('chrys','gold'),('peony','red>silver'),('crackle','gold')]

def show_2507(booms,eye=(-1.6,-1.7,1.),az=(168,186),last=437,**k):
    r=np.random.default_rng(2507);k={**dict(lod=.4,smoke=.7,eye=eye),**k}
    return [shell(at(float(r.uniform(*az)),float(r.uniform(920,975)),float(r.uniform(55,125))),b,*(('willow','gold') if b==last else _k25[i%6]),12 if b==last else 8,100+i,**k) for i,b in enumerate(booms)]

def project(P,cam):
    """render script"""
    p,az,el,le=cam;a,e=math.radians(az),math.radians(el);F=np.array([math.cos(a)*math.cos(e),math.sin(a)*math.cos(e),math.sin(e)]);X=np.cross(F,(0,0,1));X/=np.linalg.norm(X);U=np.cross(X,F);d=np.asarray(P)-np.asarray(p);z=d@F
    return .5+d@X/z*le/36,.5+d@U/z*le/36*16/9,z
CAM06=((-15.6,-6.6,2.9),164,6,32)
def sketch(shells,f,cam,path,W=1280,H=720,exp=5.66):
    """render script"""
    I=np.zeros((H,W,3));pxm=lambda z:z*36/cam[3]/W
    for s in shells:
        P,R,C=s.S.eval(f);i=s.S.seg;i=i[(R[i]+R[i+1])>0]
        if not len(i):continue
        X,Y,z=project(P,cam);X=X*W;Y=(1-Y)*H;l=np.hypot(X[i+1]-X[i],Y[i+1]-Y[i]);n=np.clip(np.ceil(l*1.5),1,60).astype(int);j=np.repeat(i,n);u=(np.arange(n.sum())-np.repeat(np.cumsum(n)-n,n)+.5)/np.repeat(n,n)
        x=X[j]*(1-u)+X[j+1]*u;y=Y[j]*(1-u)+Y[j+1]*u;r=(R[j]*(1-u)+R[j+1]*u)/pxm(z[j]);w=2*r*(np.repeat(l,n)+2*r)/np.repeat(n,n);c=(C[j]*(1-u)[:,None]+C[j+1]*u[:,None])*w[:,None]
        for ox in(0,1):
            for oy in(0,1):
                x0=np.floor(x-.5).astype(int)+ox;y0=np.floor(y-.5).astype(int)+oy;k=(1-abs(x-.5-x0))*(1-abs(y-.5-y0));ok=(x0>=0)&(x0<W)&(y0>=0)&(y0<H);np.add.at(I,(y0[ok],x0[ok]),c[ok]*k[ok,None])
    if path is None:return I*exp
    v=I*exp;L=v.max(2,keepdims=True);v=v+np.maximum(L-1.6,0)*.12;v=1-np.exp(-v);b=(np.clip(v,0,1)**(1/2.2)*255).astype('uint8');open(path,'wb').write(b'P6 %d %d 255\n'%(W,H)+b.tobytes())
def selftest(out=None):
    import time
    s=bpy.context.scene;s.render.fps=30;ok=True;t=time.time()
    for o in list(s.objects):bpy.data.objects.remove(o)
    one=[shell(at(164,950,95),30+i*4,k,c,z,50+i) for i,(k,c,z) in enumerate((('peony','red>silver',6),('chrys','gold',8),('willow','gold',12),('pistil','green',10),('crackle','gold',8),('palm','gold',8)))]
    print('== 每朵：条数 段数 三角(一段两个) 寿命帧 直径米 占画面宽 高')
    for q in one:
        P,R,C=q.S.eval(q.frame+50);v=R>0;X,Y,_=project(P[v],CAM06);sg=len(q.S.seg);d=np.percentile(np.linalg.norm(P[v]-np.median(P[v],0),axis=1),97)*2;good=2*sg<150000;ok&=good
        print(f'  {q.kind:8s}{q.size:3d}in {len(q.S.sz):5d} {sg:6d} {2*sg:6d} {q.frame-q.f0:4d}+{q.f1-q.frame:3d}  {d:5.0f}m  {np.ptp(X)*100:4.1f}% {np.ptp(Y)*100:4.1f}%',('' if good else '  !! 面数'))
    print('== 光通量 kW（火线自己的，没乘 gain），炸开后第几帧')
    fs=(0,1,2,3,5,10,20,30,45,60,90,130);print('          '+''.join(f'{f:7d}' for f in fs))
    for q in one:print(f'  {q.kind:8s}'+''.join(f'{q.S.flux(q.frame+f)[0].sum()/1e3:7.1f}' for f in fs))
    print('== 刚炸开糊不糊：4K、31毫米的真实像素，亮的像素占多少（心 <0.4R / 外圈 0.5-0.9R），第 2 3 4 6 10 帧')
    for q in one:
        row=[]
        for d in(2,3,4,6,10):
            P,R,_=q.S.eval(q.frame+d);h=np.flatnonzero((q.S.lag==0)&(R>0)&(q.S.d['rise'][q.S.ix]==0));c=np.median(P[h],0);v=c-np.array(EYE);cam=(EYE,math.degrees(math.atan2(v[1],v[0])),math.degrees(math.asin(v[2]/np.linalg.norm(v))),186.);I=sketch([q],q.frame+d,cam,None,640,360).max(2)
            rr=np.percentile(np.linalg.norm(P[h]-c,axis=1),90)/(np.linalg.norm(v)*36/186/640);yy,xx=np.mgrid[:360,:640];D=np.hypot(xx-319.5,yy-179.5)/rr;row.append((I[D<.4]>1.).mean() if (D<.4).any() else 0);row.append((I[(D>.5)&(D<.9)]>1.).mean())
        ok&=max(row[4:6])<.62;print(f'  {q.kind:8s}'+'  '.join(f'{row[i]*100:3.0f}/{row[i+1]*100:3.0f}%' for i in range(0,10,2)),'' if max(row[4:6])<.62 else '!! 第4帧还是一团')
    print('== 节点算的 和 numpy 算的，乱序跳帧')
    seq=[95.,41.,130.,30.,30.25,29.75,60.,12.,41.,200.,95.,33.5];seen={};worst=0;wr=0;we=0
    for f in seq:
        s.frame_set(int(f//1),subframe=f%1);dg=bpy.context.evaluated_depsgraph_get()
        for q in one:
            e=q.ob.evaluated_get(dg)
            if e.hide_render:continue
            d=e.data;n=len(d.points);p=np.empty(n*3,'f');d.attributes['position'].data.foreach_get('vector',p);r=np.empty(n,'f');d.attributes['radius'].data.foreach_get('value',r);c=np.empty(n*3,'f');d.attributes['fc'].data.foreach_get('vector',c)
            P,R,C=q.S.eval(f);v=(R>0)&(r>0);ok&=n==len(q.S.lag);worst=max(worst,np.abs(p.reshape(-1,3)-P)[v].max(initial=0));wr=max(wr,((R>0)!=(r>0)).mean());we=max(we,np.abs(c.reshape(-1,3)-C)[v].max(initial=0)/max(C.max(),1e-6))
            key=(q.ob.name,f);h=(p.tobytes(),r.tobytes(),c.tobytes())
            if key in seen:same=seen[key]==h;ok&=same;print('  重复到第',f,'帧',q.kind,'逐位相同' if same else '!! 不同')
            seen[key]=h
    print(f'  位置最大差 {worst*1000:.1f} mm，半径开关不同的点 {wr*100:.3f}%，亮度最大差 {we*100:.2f}%');ok&=worst<.05 and wr<.002 and we<.03
    q=one[0];a,b=q.S.eval(30.),q.S.eval(29.75);print('  前后四分之一帧走的距离（米，炸开那一帧）',np.round(np.percentile(np.linalg.norm(q.S.eval(35.25)[0]-q.S.eval(34.75)[0],axis=1),(5,50,95)),2))
    s.frame_set(60);dg=bpy.context.evaluated_depsgraph_get();le=one[0].lamp.evaluated_get(dg).data.energy;ex=one[0].S.flux(60)[0].max()*one[0].gain;print(f'  第60帧第一朵的灯 {le:.0f} W，应为约 {ex:.0f} W');ok&=abs(le/ex-1)<.05
    if out:
        os.makedirs(out,exist_ok=True)
        for q in one:
            q2=[q];sheet=[]
            for j,d in enumerate((2,4,8,35,80)):sketch(q2,q.frame+d,((-15.6,-6.6,2.9),164,5,60),f'{out}/{q.kind}_{j}.ppm',640,360)
    for o in [x for q in one for x in(q.ob,q.lamp,q.puff) if x]:bpy.data.objects.remove(o)
    REG.clear();show(SHOW_2506);print('== 25-06 全场',len(REG),'朵；每朵在画面里的位置（炸开后45帧，用示意机位，262 帧以后机器已经转开）')
    print('  总段数',sum(len(q.S.seg) for q in REG),' 顶点属性约 %.0f MB'%(sum(len(q.S.lag)*32+len(q.S.sz)*4*(len(SCAL)+3*len(VECS)) for q in REG)/1e6))
    for q in REG:
        P,R,_=q.S.eval(q.frame+45);v=R>0;X,Y,_=project(P[v],CAM06);inpark=-1008<q.pos[0]<-212;top=P[v][:,2].max();ok&=inpark and 150<=q.pos[2]+95<=350 and P[v][:,2].min()>GROUND
        print(f'  @{q.frame:3d} {q.kind:8s}{q.size:3d}in 离窗 {q.dist:5.0f}m 离地 {q.pos[2]+95:4.0f}m 顶 z={top:4.0f}  x {X.min():5.2f}…{X.max():5.2f}  y {Y.min():5.2f}…{Y.max():5.2f}','' if inpark else '!! 不在公园里')
    print('== 25-06 每帧受光（mW/m²，三色之和）：窗外石墙 / 湖边雪地(-850,150,-95) / 云底(-850,150,200)')
    for f in sorted({*range(1,391,10),*[q.frame for q in REG],*[q.frame+2 for q in REG]}):
        w=[light_at(p,f).sum()*1e3 for p in((-4.8,0,1),(-850,150,-95),(-850,150,200))];print(f'  {f:3d} {w[0]:8.1f} {w[1]:9.0f} {w[2]:9.0f}  '+'#'*min(70,int(w[0]*.4)))
    if out:
        for f in(20,60,110,170,215,250):sketch(REG,f,CAM06,f'{out}/show_{f:03d}.ppm')
    print('SELFTEST','OK' if ok else 'FAILED',round(time.time()-t,1),'s',flush=True);return ok
def testblend(frame,path=None,**k):
    """render script"""
    D=bpy.data;s=bpy.context.scene
    for o in list(s.objects):D.objects.remove(o)
    def mat(n,c,r=.8):
        m=D.materials.new(n);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(*c,1);b.inputs['Roughness'].default_value=r;return m
    def box(n,x0,x1,y0,y1,z0,z1,m):
        me=D.meshes.new(n);me.from_pydata([(x,y,z) for x in(x0,x1) for y in(y0,y1) for z in(z0,z1)],[],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]);me.materials.append(m);o=D.objects.new(n,me);s.collection.objects.link(o);return o
    r=np.random.default_rng(5);sn=mat('snow',(.8,.82,.86));st=mat('stone',(.50,.455,.38));dk=mat('blocks',(.22,.18,.15))
    wd=D.worlds.new('night');wd.use_nodes=True;wd.node_tree.nodes['Background'].inputs[0].default_value=(.0022,.0016,.0012,1);s.world=wd
    box('ground',-3000,-12,-2500,2500,-96,-95,sn);box('wall',-30,-26,6.2,9,-20,30,st)
    y=-900.
    while y<1500:w=r.uniform(24,60);box('cpw',-1090,-1045,y,y+w-3,-95,-95+r.uniform(35,85),dk);y+=w
    clouds()
    show(SHOW_2506,**k);c=D.cameras.new('C06');p,az,el,le=CAM06;c.lens=le;c.clip_end=9000;o=D.objects.new('C06',c);s.collection.objects.link(o);from mathutils import Vector
    a,e=math.radians(az),math.radians(el);o.location=p;o.rotation_euler=Vector((math.cos(a)*math.cos(e),math.sin(a)*math.cos(e),math.sin(e))).to_track_quat('-Z','Y').to_euler();s.camera=o
    s.frame_start,s.frame_end=1,390;s.frame_set(frame)
    s.view_settings.exposure=2.5;s.keyframe_insert('view_settings.exposure',frame=1);s.render.use_motion_blur=True;s.render.motion_blur_shutter=.5;s.render.fps=30
    path=path or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'sets/props/fwtest_s16.blend');bpy.ops.wm.save_as_mainfile(filepath=path,compress=True);print('SAVED',path,round(os.path.getsize(path)/1e6,1),'MB')
if __name__=='__main__' and '--' in sys.argv:
    _a=sys.argv[sys.argv.index('--')+1:]
    if _a[:1]==['selftest']:
        if not selftest(_a[1] if len(_a)>1 else None):sys.exit(1)
    elif _a[:1]==['testblend']:testblend(int(_a[1]) if len(_a)>1 else 60)
