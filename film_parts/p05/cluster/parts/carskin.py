"""render script"""
import bpy,math,random
import numpy as np
from mathutils import Vector as V,Matrix,noise
from mathutils.bvhtree import BVHTree
D=bpy.data;S=bpy.context.scene
AT='cs'
_s=lambda a,b,x:(lambda t:t*t*(3-2*t))(min(1.,max(0.,(x-a)/(b-a))))

CARS={
 'LIN':dict(w=(-1.72,1.35),wz=.37,wr=.37,top=1.02,h=((.93,-.14,.865),(.93,.975,.885)),pf=(.015,-2.74,.445),pr=(0,2.59,.755),ex=(.52,2.50,.26),gl=(1.03,1.24)),
 'SPR':dict(w=(-1.985,1.74),wz=.475,wr=.38,top=1.40,h=((1.0,-.815,1.335),(1.0,-.24,1.335)),pf=(0,-3.03,.54),pr=(0,3.03,.62),ex=(.5,2.9,.33),gl=(1.36,1.75)),
 'VAN':dict(w=(-1.97,1.78),wz=.36,wr=.36,top=1.35,h=((1.02,-.66,1.30),(1.01,-.28,1.30)),pf=(0,-2.975,.635),pr=(-.42,3.0,.86),ex=(-.55,2.96,.33),gl=(1.36,1.75)),
}
class _N:
    def __init__(s,t):s.t=t
    def n(s,k,**a):
        q=s.t.nodes.new('ShaderNode'+k if not k.startswith('Group') or k=='Group' else 'Node'+k)
        for x,y in a.items():setattr(q,x,y)
        return q
    def put(s,sock,v):
        if hasattr(v,'is_linked'):s.t.links.new(v,sock)
        else:sock.default_value=v
    def m(s,op,*a,clamp=False):
        q=s.n('Math',operation=op,use_clamp=clamp)
        for i,v in enumerate(a):s.put(q.inputs[i],v)
        return q.outputs[0]
    def _fold(s,op,a):
        r=a[0]
        for b in a[1:]:r=s.m(op,r,b)
        return r
    def mul(s,*a):return s._fold('MULTIPLY',a)
    def add(s,*a):return s._fold('ADD',a)
    def mx(s,*a):return s._fold('MAXIMUM',a)
    def sub(s,a,b):return s.m('SUBTRACT',a,b)
    def inv(s,a):return s.m('SUBTRACT',1.,a)
    def lerp(s,f,a,b):return s.add(s.mul(a,s.inv(f)),s.mul(b,f))
    def r(s,x,a,b,c=0.,d=1.):
        if a>b:a,b,c,d=b,a,d,c
        q=s.n('MapRange',interpolation_type='SMOOTHSTEP')
        for i,v in enumerate((x,a,b,c,d)):s.put(q.inputs[i],v)
        return q.outputs[0]
    def xyz(s,x,y,z):
        q=s.n('CombineXYZ')
        for i,v in enumerate((x,y,z)):s.put(q.inputs[i],v)
        return q.outputs[0]
    def sep(s,v):
        q=s.n('SeparateXYZ');s.put(q.inputs[0],v);return q.outputs
    def v(s,op,*a,out=0):
        q=s.n('VectorMath',operation=op)
        for i,x in enumerate(a):s.put(q.inputs[i],x)
        return q.outputs[out]
    def noise(s,vec,sc=1.,det=4,rough=.55,dist=0.):
        q=s.n('TexNoise');s.put(q.inputs['Vector'],vec)
        for k,x in(('Scale',sc),('Detail',det),('Roughness',rough),('Distortion',dist)):q.inputs[k].default_value=x
        return q.outputs[0]
    def mix(s,f,a,b):
        q=s.n('Mix',data_type='RGBA');s.put(q.inputs[0],f);s.put(q.inputs[6],a);s.put(q.inputs[7],b);return q.outputs[2]
    def cells(s,vec,sc,lo,hi,have):
        """render script"""
        o=s.n('TexVoronoi');s.put(o.inputs['Vector'],vec);o.inputs['Scale'].default_value=sc;c=s.n('SeparateColor');s.put(c.inputs[0],o.outputs['Color'])
        rad=s.add(lo,s.mul(s.m('POWER',c.outputs[1],2.6),hi-lo));d=s.m('DIVIDE',o.outputs['Distance'],rad);on=s.m('LESS_THAN',c.outputs[0],have)
        return s.mul(s.m('SQRT',s.mx(s.inv(s.mul(d,d)),0.)),on),s.mul(s.r(d,1.05,.8),on)
def _group(car):
    """render script"""
    n='CARSKIN_'+car;g=D.node_groups.get(n)
    if g:return g
    P=CARS[car];g=D.node_groups.new(n,'ShaderNodeTree');I=g.interface;F='NodeSocketFloat';C='NodeSocketColor'
    for k,tp,d in(('Color',C,(.5,.5,.5,1)),('Roughness',F,.4),('Coat',F,0.),('Metallic',F,0.),('Dark',F,1.),('Sat',F,1.),('Grime',F,1.),('Floor',F,0.),('Wheel',F,0.),('Beads',F,1.),('Runs',F,1.),('Seed',F,0.)):I.new_socket(k,in_out='INPUT',socket_type=tp).default_value=d
    for k,tp in(('Color',C),('Roughness',F),('Coat',F),('Coat Roughness',F),('Metallic',F),('Height',F),('Skin',F),('Film',F),('Frost',F)):I.new_socket(k,in_out='OUTPUT',socket_type=tp)
    t=_N(g);gi=t.n('GroupInput').outputs;go=t.n('GroupOutput').inputs;pos=t.n('Attribute',attribute_name=AT).outputs['Vector']
    sd=gi['Seed'];x,y,z=t.sep(pos);q=t.m('ABSOLUTE',x);P3=t.v('ADD',pos,t.xyz(t.mul(sd,13.7),t.mul(sd,5.1),0.))
    n1=t.noise(P3,1.7,5,.6,.5);n2=t.noise(P3,8.,5,.62,.6);n3=t.noise(P3,55.,4,.6);n4=t.noise(P3,380.,2,.6)
    up=t.sep(t.n('NewGeometry').outputs['Normal'])[2];top=P['top']

    hz=t.add(z,t.mul(t.sub(n1,.5),.55),t.mul(t.sub(n2,.5),.16));low=t.m('POWER',t.r(hz,top,.30),1.35)

    al=t.add(t.mul(y,.955),t.mul(z,.297));ac=t.add(t.mul(y,-.297),t.mul(z,.955));plume=None;wr=9.
    for w in P['w']:
        d=t.sub(y,w);hl=t.add(P['wz']+.02,t.mul(t.r(d,0.,1.0),.40),t.mul(t.sub(n2,.5),.22));a=t.mul(t.r(d,.0,.36),t.r(d,1.75,.35),t.r(t.sub(z,hl),.30,-.10));plume=t.mx(plume,a) if plume else a
        dz=t.sub(z,P['wz']);wr=t.m('MINIMUM',wr,t.m('SQRT',t.add(t.mul(d,d),t.mul(dz,dz))))
    st=t.r(t.noise(t.xyz(t.mul(x,9.),t.mul(al,5.),t.mul(ac,62.)),1.,4,.6),.44,.72)
    mud=t.m('MULTIPLY',t.mul(plume,t.add(.55,t.mul(st,.9)),t.r(n2,.28,.55,.45,1.)),1.15,clamp=True)
    line=t.r(hz,.50,.43);mud=t.mx(mud,t.mul(line,t.r(n2,.32,.55,.55,1.)))

    dv=t.xyz(x,t.mul(al,.55),ac);den=t.add(t.mul(plume,.50),t.mul(low,.13))
    b1,d1=t.cells(t.v('ADD',dv,(3.1,1.7,.3)),52.,.10,.46,t.mul(den,.62));b2,d2=t.cells(dv,150.,.12,.5,t.mul(den,1.2));dots=t.mx(d1,t.mul(d2,.8))

    wob=t.mul(t.sub(t.noise(P3,14.,2),.5),.016);rn=t.noise(t.xyz(t.mul(t.add(x,wob),31.),t.mul(t.add(y,wob),31.),t.mul(z,1.5)),1.,3,.62);side=t.mul(t.r(up,.6,.25),t.r(t.noise(P3,3.3,2),.42,.60),gi['Runs'])
    run=t.mul(t.r(rn,.64,.72),side);edge=t.mul(t.r(rn,.585,.64),t.inv(t.r(rn,.64,.67)),side)

    tide=t.mul(t.r(t.m('ABSOLUTE',t.sub(hz,.53)),.034,.0),t.r(n3,.32,.6));tide=t.mx(tide,t.mul(t.r(t.m('ABSOLUTE',t.sub(hz,top*.78)),.016,.0),t.r(n3,.3,.6),.8))
    salt=t.mul(t.r(t.add(t.mul(n1,.45),t.mul(n2,.55)),.43,.62),t.r(hz,top*1.05,top*.55),t.r(n3,.30,.66,.35,1.));salt=t.mx(salt,tide,t.mul(edge,t.r(hz,top*1.15,top*.6),.8))
    cry=t.mul(t.r(n4,.56,.68),t.mx(salt,t.mul(low,.4)))

    hand=None
    for h in P['h']:
        e=t.v('LENGTH',t.v('MULTIPLY',t.v('SUBTRACT',t.xyz(q,y,z),h),(4.,6.2,8.5)),out=1);a=t.r(t.add(e,t.mul(t.sub(n2,.5),1.1)),1.15,.35);hand=t.mx(hand,a) if hand else a
    grease=t.mul(hand,t.r(t.noise(t.xyz(t.mul(x,8.),t.mul(t.add(y,t.mul(z,.35)),58.),t.mul(z,13.)),1.,3,.55),.50,.60))

    pl=None
    for c,sgn in((P['pf'],-1),(P['pr'],1)):
        a=t.mul(t.r(t.m('ABSOLUTE',t.sub(x,c[0])),.20,.155),t.r(t.m('ABSOLUTE',t.sub(z,c[2])),.12,.082),t.r(t.m('ABSOLUTE',t.sub(y,c[1])),.10,.05))
        a=t.mul(a,t.r(t.add(n2,t.mul(t.sub(c[2],z),2.6),t.mul(t.sub(x,c[0]),.55*sgn),t.mul(t.sub(n3,.5),.25)),.40,.50));pl=t.mx(pl,a) if pl else a
    soot=t.mul(t.r(t.v('LENGTH',t.v('SUBTRACT',t.xyz(x if car=='VAN' else q,y,z),P['ex']),out=1),.42,.05),t.r(n2,.3,.6,.5,1.))
    ao=t.n('AmbientOcclusion');ao.samples=3;ao.inputs['Distance'].default_value=.045;crev=t.mul(t.r(ao.outputs['AO'],.88,.40),t.r(n2,.3,.55,.6,1.))

    W=gi['Wheel'];R=P['wr'];rim=t.mul(t.r(wr,R*.70,R*.62),W);tire=t.mul(t.r(wr,R*.66,R*.72),t.r(wr,R*1.12,R*1.02),W);ring=t.mul(tire,t.add(.10,t.mul(t.r(n2,.40,.62),.42)))
    G=gi['Grime'];wash=t.inv(t.mul(run,.60))
    film=t.mx(t.mul(low,.82),t.mul(t.r(n1,.40,.70),.10),gi['Floor']);film=t.m('MULTIPLY',t.mul(film,wash,t.inv(t.mul(hand,.55))),G,clamp=True)
    mud=t.m('MULTIPLY',t.mul(t.mx(mud,dots,pl,t.mul(crev,.75)),t.inv(t.mul(run,.45))),G,clamp=True)

    hs=t.n('HueSaturation');t.put(hs.inputs['Color'],gi['Color']);t.put(hs.inputs['Saturation'],gi['Sat']);t.put(hs.inputs['Value'],gi['Dark']);c=hs.outputs[0]
    fc=t.mix(t.r(n2,.35,.65),(.070,.064,.057,1),(.140,.133,.123,1));mc=t.mix(t.r(n3,.3,.7),(.030,.025,.020,1),(.085,.073,.060,1));mc=t.mix(t.mul(cry,.7),mc,(.42,.415,.41,1))
    c=t.mix(t.mul(film,.86),c,fc);sa=t.m('MULTIPLY',t.mul(t.mx(t.mul(salt,.62),t.mul(tide,.95),t.mul(cry,.75)),wash),G,clamp=True);c=t.mix(sa,c,(.56,.56,.555,1))
    c=t.mix(t.mul(grease,.45),c,(.05,.042,.034,1));c=t.mix(t.mul(mud,.94),c,mc);c=t.mix(t.mul(soot,.92),c,(.006,.006,.006,1))
    c=t.mix(t.mul(rim,t.r(n2,.25,.6,.55,.9)),c,t.mix(t.r(n3,.35,.65),(.030,.021,.014,1),(.070,.055,.042,1)));c=t.mix(t.mul(ring,.8),c,(.15,.147,.142,1))
    sk=t.m('MAXIMUM',t.mx(film,mud,sa,t.mul(rim,.75),ring,soot),t.mul(grease,.3),clamp=True)

    bd,bm=t.cells(t.v('ADD',P3,t.xyz(0.,0.,t.mul(n3,.004))),165.,.14,.50,t.mul(gi['Beads'],t.r(n1,.30,.56,.10,.55),t.inv(t.mul(mud,.8)),t.inv(run)));wet=t.mx(bm,t.mul(run,.55))
    t.put(go['Color'],t.mix(t.mul(bm,.22),c,(.02,.018,.015,1)));t.put(go['Roughness'],t.lerp(wet,t.lerp(sk,gi['Roughness'],.80),.07))
    t.put(go['Coat'],t.mx(t.mul(gi['Coat'],t.inv(sk)),t.mul(wet,.9)));t.put(go['Metallic'],t.mul(gi['Metallic'],t.inv(sk)))

    s1=t.r(t.noise(t.xyz(t.mul(x,30.),t.mul(t.add(y,z),7.),t.mul(t.sub(y,z),900.)),1.,1),.66,.74);s2=t.r(t.noise(t.xyz(t.mul(x,700.),t.mul(t.sub(y,t.mul(z,.4)),5.),t.mul(t.add(z,t.mul(y,.4)),800.)),1.,1),.66,.74);scr=t.mx(s1,s2)
    t.put(go['Coat Roughness'],t.lerp(wet,t.add(.045,t.mul(n2,.06),t.mul(scr,.13)),.03))
    t.put(go['Height'],t.add(bd,t.mul(t.mx(mud,t.mul(b1,1.2),t.mul(b2,.5)),.55),t.mul(sk,n3,.28),t.mul(cry,.22)));t.put(go['Skin'],t.add(t.noise(P3,210.,1,.5),t.mul(scr,-.35)));t.put(go['Film'],sk)

    fz=t.r(t.add(z,t.mul(t.sub(n2,.5),.30),t.mul(t.sub(n3,.5),.10)),P['gl'][1],P['gl'][0]);t.put(go['Frost'],t.mul(fz,t.r(t.noise(P3,70.,6,.75,1.8),.40,.60,.25,1.)))
    return g

def _cs(o,M):
    """render script"""
    me=o.data;n=len(me.vertices);a=np.empty(n*3,np.float32);me.vertices.foreach_get('co',a);a=a.reshape(-1,3);M=np.array(M,np.float32);a=a@M[:3,:3].T+M[:3,3]
    if AT in me.attributes:me.attributes.remove(me.attributes[AT])
    me.attributes.new(AT,'FLOAT_VECTOR','POINT').data.foreach_set('vector',a.ravel());return a
def _skin(m,car,**k):
    N=m.node_tree.nodes
    if N.get('LOOK'):return
    t=_N(m.node_tree)
    for b in[x for x in N if x.type=='BSDF_PRINCIPLED']:
        P=b.inputs;g=t.n('Group');g.node_tree=_group(car);g.name='LOOK'
        for a,c in(('Color','Base Color'),('Roughness','Roughness'),('Coat','Coat Weight'),('Metallic','Metallic')):
            if P[c].is_linked:t.put(g.inputs[a],P[c].links[0].from_socket)
            else:g.inputs[a].default_value=P[c].default_value
        for a,v in k.items():g.inputs[a].default_value=v
        for a,c in(('Color','Base Color'),('Roughness','Roughness'),('Coat','Coat Weight'),('Coat Roughness','Coat Roughness'),('Metallic','Metallic')):t.put(P[c],g.outputs[a])
        old=P['Normal'].links[0].from_socket if P['Normal'].is_linked else None
        p=t.n('Bump');p.inputs['Strength'].default_value=.055;p.inputs['Distance'].default_value=.0015;t.put(p.inputs['Height'],g.outputs['Skin'])
        h=t.n('Bump');h.inputs['Strength'].default_value=.75;h.inputs['Distance'].default_value=.0013;t.put(h.inputs['Height'],g.outputs['Height'])
        if old:t.put(p.inputs['Normal'],old)
        t.put(h.inputs['Normal'],p.outputs[0]);t.put(P['Normal'],h.outputs[0]);t.put(P['Coat Normal'],h.outputs[0])
def _film(m,car,amount=1.,wipe=None,frost=0.,**k):
    """render script"""
    N=m.node_tree.nodes
    if N.get('LOOK'):return
    t=_N(m.node_tree);g=t.n('Group');g.node_tree=_group(car);g.name='LOOK';g.inputs['Color'].default_value=(.13,.125,.115,1);g.inputs['Beads'].default_value=0
    for a,v in k.items():g.inputs[a].default_value=v
    o=next(x for x in N if x.type=='OUTPUT_MATERIAL' and x.is_active_output).inputs[0];src=o.links[0].from_node
    if m.name.startswith('凌特') and src.type=='MIX_SHADER':o=src.inputs[1] if src.inputs[1].links[0].from_node.type!='BSDF_TRANSPARENT' else src.inputs[2]
    sh=o.links[0].from_socket;fac=t.mul(g.outputs['Film'],amount);fr=t.mul(g.outputs['Frost'],frost)
    if wipe:
        pos=t.n('Attribute',attribute_name=AT).outputs['Vector'];nn=t.noise(pos,40.,3);clean=rimm=None
        for pv,r0,r1,a0,a1 in wipe:
            x,y,z=t.sep(t.v('SUBTRACT',pos,pv));h=t.m('SQRT',t.add(t.mul(y,y),t.mul(z,z)));r=t.m('SQRT',t.add(t.mul(x,x),t.mul(h,h)));an=t.m('ARCTAN2',h,x)
            e=t.m('MINIMUM',t.m('MINIMUM',t.sub(r,r0),t.sub(r1,r)),t.mul(t.m('MINIMUM',t.sub(an,math.radians(a0)),t.sub(math.radians(a1),an)),r));e=t.add(e,t.mul(t.sub(nn,.5),.012))
            stk=t.mul(t.r(t.noise(t.xyz(t.mul(r,260.),t.mul(an,1.2),0.),1.,2),.60,.70),.30)
            c=t.mul(t.r(e,.0,.006),t.inv(stk));clean=t.mx(clean,c) if clean else c;b=t.r(t.m('ABSOLUTE',t.add(e,.008)),.014,.0);rimm=t.mx(rimm,b) if rimm else b
        fac=t.mx(t.mul(fac,t.inv(t.mul(clean,.94))),t.mul(rimm,t.inv(clean),.55,t.r(nn,.35,.6)));fr=t.mul(fr,t.inv(clean))
    col=t.mix(fr,g.outputs['Color'],(.60,.62,.64,1));df=t.n('BsdfDiffuse');t.put(df.inputs['Color'],col);tl=t.n('BsdfTranslucent');t.put(tl.inputs['Color'],col)
    a=t.n('MixShader');a.inputs[0].default_value=.35;t.put(a.inputs[1],df.outputs[0]);t.put(a.inputs[2],tl.outputs[0]);b=t.n('MixShader');t.put(b.inputs[0],t.m('MINIMUM',t.mx(fac,fr),.92));t.put(b.inputs[1],sh);t.put(b.inputs[2],a.outputs[0]);t.put(o,b.outputs[0])

def _mat(n,fn):
    if n in D.materials:return D.materials[n]
    m=D.materials.new(n);m.use_nodes=True;t=_N(m.node_tree);fn(t,m.node_tree.nodes['Principled BSDF'].inputs,t.n('Attribute',attribute_name=AT).outputs['Vector']);t.n('Value').name='LOOK';return m
def _bump(t,b,h,s,d):
    q=t.n('Bump');q.inputs['Strength'].default_value=s;q.inputs['Distance'].default_value=d;t.put(q.inputs['Height'],h);t.put(b['Normal'],q.outputs[0])
def _m_snow(t,b,P):
    a=t.noise(P,26.,6,.65);f=t.noise(P,520.,2,.7);k=t.n('Attribute',attribute_name='thin').outputs['Fac'];c=t.mix(t.r(a,.35,.68),(.50,.515,.54,1),(.70,.72,.75,1))
    t.put(b['Base Color'],t.mix(t.mul(k,.7),c,(.23,.235,.24,1)));t.put(b['Roughness'],t.r(k,.3,1.,.72,.28));b['Subsurface Weight'].default_value=.35;b['Subsurface Radius'].default_value=(.010,.012,.014);b['Subsurface Scale'].default_value=.5;_bump(t,b,t.add(a,t.mul(f,.35)),.8,.004)
def _m_crud(t,b,P):
    a=t.noise(P,34.,5,.65);f=t.noise(P,420.,2,.7);c=t.mix(t.r(a,.38,.62),(.050,.043,.036,1),(.24,.235,.225,1));t.put(b['Base Color'],t.mix(t.r(f,.60,.70,0.,.6),c,(.44,.44,.43,1)));t.put(b['Roughness'],t.r(a,.4,.6,.30,.80));_bump(t,b,t.add(a,t.mul(f,.4)),.9,.004)
def _m_water(t,b,P):
    b['Base Color'].default_value=(1,1,1,1);b['Roughness'].default_value=0;b['IOR'].default_value=1.33;b['Transmission Weight'].default_value=1
def _obj(n,parent,rest,co,faces,m,thin=None):
    """render script"""
    me=D.meshes.new(n);I=np.array(rest.inverted(),np.float64);co=np.asarray(co,np.float64).reshape(-1,3);me.from_pydata((co@I[:3,:3].T+I[:3,3]).tolist(),[],faces);me.update()
    me.attributes.new(AT,'FLOAT_VECTOR','POINT').data.foreach_set('vector',co.astype(np.float32).ravel())
    if thin is not None:me.attributes.new('thin','FLOAT','POINT').data.foreach_set('value',np.asarray(thin,np.float32))
    me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),bool));me.materials.append(m);o=D.objects.new(n,me);parent.users_collection[0].objects.link(o);o.parent=parent;return o
def _crust(n,parent,rest,bv,axis,u,v,step,fn,m,minup=.35,clip=None):
    """render script"""
    ax='xyz'.index(axis[-1]);sg=-1 if axis[0]=='-' else 1;ud,vd=[(1,2),(0,2),(0,1)][ax];d=V((0,0,0));d[ax]=-sg;nu,nv=int((u[1]-u[0])/step),int((v[1]-v[0])/step);co=[];th=[]
    for j in range(nv+1):
        for i in range(nu+1):
            p=V((0,0,0));p[ud]=u[0]+i*step+.35*step*noise.noise(V((i*.9,j*.9,3)));p[vd]=v[0]+j*step+.35*step*noise.noise(V((i*.9,j*.9,7)));p[ax]=sg*6;h=bv.ray_cast(p,d)
            if h[0] is None or(clip and not clip(h[0])):co.append(tuple(p));th.append(-9.);continue
            nn=h[1] if h[1].dot(d)<0 else -h[1];k=fn(h[0],nn) if -nn.dot(d)>minup else -.5;th.append(k);co.append(tuple(h[0]-d*max(k,-.0015)))
    w=nu+1;F=[]
    for j in range(nv):
        for i in range(nu):
            a=(j*w+i,j*w+i+1,(j+1)*w+i+1,(j+1)*w+i);T=[th[k] for k in a];c=[co[k][ax] for k in a]
            if min(T)<-1 or max(T)<=0 or max(c)-min(c)>step*2.2:continue
            F.append(a if (ax!=1)==(sg>0) else a[::-1])
    if not F:return None
    used=sorted({k for f in F for k in f});ix={k:i for i,k in enumerate(used)};tm=max(th);return _obj(n,parent,rest,[co[k] for k in used],[tuple(ix[k] for k in f) for f in F],m,[1-_s(0,.45*tm,th[k]) for k in used])
def _dome():
    v=[(0,0,1.)];f=[(0,1+i,1+(i+1)%10) for i in range(10)]
    for a,z in((.55,.84),(.90,.45),(1.,0.)):v+=[(a*math.cos(i*math.pi/5),a*math.sin(i*math.pi/5),z) for i in range(10)]
    for r in(0,1):f+=[(1+r*10+i,11+r*10+i,11+r*10+(i+1)%10,1+r*10+(i+1)%10) for i in range(10)]
    return v,f
def _beads(n,parent,rest,tris,per,seed,m,zlo=.55,ok=None):
    """render script"""
    if not len(tris):return None
    rs=np.random.default_rng(seed);R=random.Random(seed);nrm=np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0]);ar=np.linalg.norm(nrm,axis=1);nrm=nrm/np.maximum(ar,1e-12)[:,None];cnt=int(ar.sum()/2*per)
    if cnt<1:return None
    k=rs.choice(len(tris),cnt,p=ar/ar.sum());a,b=rs.random((2,cnt));s=a+b>1;a[s]=1-a[s];b[s]=1-b[s];p=tris[k,0]+a[:,None]*(tris[k,1]-tris[k,0])+b[:,None]*(tris[k,2]-tris[k,0]);nn=nrm[k];dv,df=_dome();co=[];F=[]
    for i in range(cnt):
        q=V(p[i]);N=V(nn[i])
        if q.z<zlo or N.dot(q-V((0,max(-2.,min(2.,q.y)),.85)))<0 or(ok and not ok(q)):continue
        if R.random()>_s(.25,.62,noise.noise(q*2.3+V((seed,0,0)))*.5+.5)*_s(zlo,zlo+.35,q.z)+.08:continue
        r=.0009+.0024*R.random()**3.2;vert=1-abs(N.z);dn=V((0,0,-1))+N*N.z;dn=dn.normalized() if dn.length>.05 else V((1,0,0));sd=N.cross(dn);e=1+vert*R.uniform(.05,.45);hh=R.uniform(.42,.62)
        tail=R.uniform(.01,.05) if vert>.6 and r>.0019 and R.random()<.35 else 0;b0=len(co)
        for vx,vy,vz in dv:
            t_=tail*max(0,-vx)**3;c=t_>.003;co.append(tuple(q+dn*(vx*e*r-t_)+sd*(vy*r*(1.-.18*max(0,-vx))*(.45 if c else 1))+N*(vz*r*hh*(.5 if c else 1)-.0001)))
        F+=[tuple(b0+j for j in f) for f in df]
    if not co:return None
    o=_obj(n,parent,rest,co,F,m);o.visible_shadow=False;return o
def _arch(n,parent,bv,car,m,seed):
    """render script"""
    P=CARS[car];co=[];F=[];R=random.Random(seed)
    for w in P['w']:
        for sx in(-1,1):
            ring=[]
            for i in range(97):
                a=math.radians(-8+196*i/96);d=V((0,math.cos(a),math.sin(a)));best=None
                for xx in((.99,.96,.93) if car=='VAN' else (.93,.90,.87)):
                    h=bv.ray_cast(V((sx*xx,w,P['wz']))+d*P['wr']*1.03,d,.30)
                    if h[0]:best=(h[0],xx);break
                if car=='VAN' and best is None:best=(V((sx*.96,w,.36))+d*.505,.96)
                ring.append((a,d,best))
            for lay in range(3):
                pv=None
                for a,d,b in ring:
                    if b is None:pv=None;continue
                    k=noise.noise(V((a*5.+lay*3.1+seed,w,sx+lay)))*.5+.5;f=noise.noise(V((a*21.+lay,w,sx*2.)))*.5+.5;rr=_s(.40,.72,k*.65+f*.35)*(.012+.026*_s(-.6,.7,math.cos(a)))
                    c=b[0]+V((-sx*(.012+.028*lay),0,0))-d*rr*.35
                    if rr<.0015:pv=None;continue
                    b0=len(co)
                    for j in range(8):
                        q=j*math.pi/4;s=rr*(1+.35*noise.noise(V((a*30,q*2,lay+w))));co.append(tuple(c+d*math.cos(q)*s+V((math.sin(q)*s*1.1,0,0))))
                    if pv is not None:F+=[(pv+j,pv+(j+1)%8,b0+(j+1)%8,b0+j) for j in range(8)]
                    pv=b0
                    if rr>.016 and math.sin(a)>.35 and R.random()<.22:
                        L=R.uniform(.012,.045);r0=R.uniform(.002,.0045);b0=len(co)
                        for z_,g_ in((0,1),(.45,.62),(.8,.35),(1,.05)):co+=[tuple(c+V((r0*g_*math.cos(q*1.0472),r0*g_*math.sin(q*1.0472),-rr*.6-L*z_))) for q in range(6)]
                        F+=[(b0+l*6+j,b0+(l+1)*6+j,b0+(l+1)*6+(j+1)%6,b0+l*6+(j+1)%6) for l in range(3) for j in range(6)]
    return _obj(n,parent,Matrix(),co,F,m) if F else None

_bn=lambda x:x.name[:-4] if x.name[-4:-3]=='.' and x.name[-3:].isdigit() else x.name
def _lump(p,s,seed):return noise.fractal(V((p.x*s+seed*3.3,p.y*s,p.z*s+seed)),1.,2.,5)*.5+.5
def _mesh(objs):
    """render script"""
    v=[];f=[];b=0
    for o,a,ok in objs:
        for p in o.data.polygons:
            if ok is None or ok(p,a):f.append([b+i for i in p.vertices])
        v+=a.tolist();b+=len(a)
    A=np.array(v,np.float64).reshape(-1,3);T=[(q[0],q[i],q[i+1]) for q in f for i in range(1,len(q)-1)];return BVHTree.FromPolygons(v,f),(A[np.array(T)] if T else np.zeros((0,3,3)))
def _root(name,zero=()):
    """render script"""
    R=D.objects[name];old={k:R[k] for k in zero if k in R}
    for k in old:R[k]=0.
    if old:R.update_tag()
    bpy.context.view_layer.update();I=R.matrix_world.inverted();M={o:I@o.matrix_world for o in R.children_recursive};M[R]=Matrix()
    for k,v in old.items():R[k]=v
    if old:R.update_tag()
    bpy.context.view_layer.update();return R,M
def apply(lincoln=True,sprinters=True,van=True,snow=1.0,beads=1.0,grime=1.0,dark=.58):
    sm=_mat('车身雪',_m_snow);cm=_mat('车身冰泥雪',_m_crud);wm=_mat('车身水珠',_m_water)
    if lincoln and 'LINCOLN_ROOT' in D.objects:_lincoln(snow,beads,grime,dark,sm,cm,wm)
    if sprinters:
        for i,n in enumerate(('SPR_A','SPR_B')):
            if n in D.objects:_sprinter(n,i,snow,beads,grime,dark,sm,cm,wm)
    if van and 'VAN_ROOT' in D.objects:_van(snow,beads,grime,dark,sm,cm,wm)
def _lincoln(snow,beads,grime,dark,sm,cm,wm):
    R,M=_root('LINCOLN_ROOT',('门_前左','门_前右','门_后左','门_后右','引擎盖','后备箱','行驶_米','方向_度','车身俯仰','车身侧倾','车身起伏','雨刷'));C={};k=dict(Grime=grime)
    for o in M:
        if o.type=='MESH' and any(m and(m.name.startswith('L_')) for m in o.data.materials):C[o]=_cs(o,M[o])
    for m in {m.name:m for o in C for m in o.data.materials if m}.values():
        n=_bn(m)
        if n in('L_雪','L_水珠','L_底盘','L_灯泡_近光','L_灯泡_示宽','L_反光碗','L_玻璃黑边'):continue
        if n=='L_风挡玻璃':_film(m,'LIN',.85,[((.12,-1.09,1.03),.10,.625,3,92),((-.70,-1.08,1.03),.08,.63,3,92)],frost=.8,Floor=.42,**k)
        elif n=='L_玻璃':_film(m,'LIN',.75,frost=.75,Floor=.20,**k)
        elif n in('L_灯罩透明','L_尾灯红罩','L_倒车灯罩','L_琥珀罩'):_film(m,'LIN',.62,frost=.25,Floor=.42,**k)
        elif n=='L_镜面':_film(m,'LIN',.6,Floor=.25,**k)
        elif n=='L_漆_珍珠白':_skin(m,'LIN',Dark=dark,Sat=.22,**k)
        elif n=='L_门框内漆':_skin(m,'LIN',Dark=dark,Sat=.22,Floor=.25,Beads=0,**k)
        elif n=='L_镀铬':_skin(m,'LIN',Dark=.78,Floor=.20,Wheel=1.,Runs=.15,**k)
        elif n in('L_轮圈','L_刹车盘'):_skin(m,'LIN',Dark=.7,Floor=.40,Wheel=1.,Beads=.4,**k)
        elif n in('L_轮胎','L_胎字'):_skin(m,'LIN',Floor=.30,Wheel=1.,Beads=.3,**k)
        elif m.node_tree.nodes.get('Principled BSDF'):_skin(m,'LIN',Floor=.18,**k)
    ob={o.name:o for o in M}
    pick=lambda *ns:[(ob[n],C[ob[n]],lambda p,a,o=ob[n]:_bn(o.data.materials[p.material_index])=='L_漆_珍珠白') for n in ns]
    B=ob['LINCOLN_BODY'];body,tb=_mesh(pick('L_BODY_漆面'));hood,th=_mesh(pick('L_HOOD_漆面'));trk,tt=_mesh(pick('L_TRUNK_漆面'))
    if snow>0:
        for n in('L_雪_BODY','L_雪_HOOD','L_雪_TRUNK','L_风挡下沿雪'):
            if n in ob:ob[n].hide_render=True
        def roof(p,n):return snow*(.016*(_lump(p,3.2,1)-.34)+.005*(_lump(p,17,2)-.5)-.05*_s(.50,.62,abs(p.x))-.05*_s(.78,.60,n.z))
        _crust('雪_车顶',B,M[B],body,'z',(-.70,.70),(-.55,1.45),.014,roof,sm,.45,lambda p:p.z>1.30)
        def hd(p,n):
            hot=1-_s(.30,1.0,math.hypot(p.x/.72,(p.y+1.75)/.80));return snow*(.013*(_lump(p,4.2,3)-.36)+.004*(_lump(p,19,4)-.5)-.022*hot-.05*_s(.80,.62,n.z))
        _crust('雪_引擎盖',ob['HOOD'],M[ob['HOOD']],hood,'z',(-.80,.80),(-2.62,-1.02),.013,hd,sm,.5)
        def tk(p,n):return snow*(.018*(_lump(p,3.6,5)-.30)+.005*(_lump(p,18,6)-.5)-.05*_s(.80,.60,n.z))
        _crust('雪_后备箱',ob['TRUNK'],M[ob['TRUNK']],trk,'z',(-.78,.78),(1.60,2.58),.014,tk,sm,.5)
        gl,_=_mesh([(ob[n],C[ob[n]],None) for n in('L_风挡','L_雨刷盖板','L_风挡黑边') if ob[n] in C] )
        def cowl(p,n):
            e=p.y+1.09+.010*p.x*0;w=.055+.05*_lump(p,6,7)+.05*_s(.45,.72,abs(p.x));return snow*(.030*_s(w,w*.35,e)*(.55+.6*_lump(p,11,8))-.003)
        _crust('雪_风挡下沿',B,M[B],gl,'z',(-.74,.74),(-1.13,-.86),.008,cowl,sm,.2)
    _arch('冰_林肯轮拱',B,body,'LIN',cm,11)
    fr,_=_mesh([(o,C[o],None) for o in C if o.name in('L_车牌前','L_车牌前_压边')]);bk,_=_mesh([(o,C[o],None) for o in C if o.name in('L_车牌后','L_车牌后_压边')])
    _plate('泥_林肯前牌',B,M[B],fr,'-y',CARS['LIN']['pf'],cm,1);_plate('泥_林肯后牌',ob['TRUNK'],M[ob['TRUNK']],bk,'y',CARS['LIN']['pr'],cm,2)
    if beads>0:
        for i,(pa,tr) in enumerate(((B,tb),(ob['HOOD'],th),(ob['TRUNK'],tt))):_beads('珠_林肯%d'%i,pa,M[pa],tr,1700*beads,20+i,wm)
        for i,d in enumerate(('FL','FR','RL','RR')):
            pa=ob['DOOR_'+d];_beads('珠_门'+d,pa,M[pa],_mesh(pick(f'L_DOOR_{d}_漆面'))[1],1900*beads,30+i,wm)
            if ob['L_玻璃_'+d] in C:_beads('珠_窗'+d,pa,M[pa],_mesh([(ob['L_玻璃_'+d],C[ob['L_玻璃_'+d]],None)])[1],1500*beads,40+i,wm)
def _plate(n,pa,rest,bv,axis,c,m,seed):
    def f(p,nn):
        k=_lump(p,14,seed)+2.4*(c[2]-p.z)+.5*(p.x-c[0])*(-1 if seed%2 else 1);return .0065*(k-.50)+.0015*(_lump(p,70,seed)-.5)
    return _crust(n,pa,rest,bv,axis,(c[0]-.155,c[0]+.155),(c[2]-.085,c[2]+.085),.0032,f,m,.3)
def _sprinter(name,seed,snow,beads,grime,dark,sm,cm,wm):
    R,M=_root(name);k=dict(Grime=grime*(1.12 if seed else 1.),Seed=float(seed+1));inn=lambda p:p.x<-.72 and -.36<p.y<1.56 and .52<p.z<2.38;body=None
    for o in list(M):
        if o.type!='MESH' or not any(m and m.name.startswith(('凌特_','牌照')) for m in o.data.materials):continue
        if o.data.users>1:o.data=o.data.copy()
        door=o.parent.name==name+'_DOOR';rc=o.data.attributes.get('rc_'+(name+'_DOOR' if door else name))
        if rc:
            a=np.empty(len(o.data.vertices)*3,np.float32);rc.data.foreach_get('vector',a);C=a.reshape(-1,3)
            if AT in o.data.attributes:o.data.attributes.remove(o.data.attributes[AT])
            o.data.attributes.new(AT,'FLOAT_VECTOR','POINT').data.foreach_set('vector',a)
        else:C=_cs(o,M[o])
        for m in o.data.materials:
            n=m.name
            if '玻璃' in n:_film(m,'SPR',.8,[((.08,-2.225,1.45),.10,.75,5,92),((-.70,-2.2,1.45),.10,.73,5,92)],frost=.7,Floor=.36,**k)
            elif '白漆' in n:_skin(m,'SPR',Dark=dark*.95,Sat=.3,**k)
            elif 'Interrieur' in n:_skin(m,'SPR',Floor=.15,Beads=0,**k)
            elif 'Phare' in n:_skin(m,'SPR',Dark=.8,Floor=.42,**k)
            elif 'material' in n:_skin(m,'SPR',Dark=.42,Floor=.16,Wheel=1.,Beads=.3,Runs=.2,**k)
            elif '福旺字' in n:_skin(m,'SPR',Dark=.75,Sat=.8,**k)
            else:_skin(m,'SPR',Floor=.18,**k)
        if '车身' in o.name:
            pt=[i for i,m in enumerate(o.data.materials) if '白漆' in m.name];tr=_mesh([(o,C,lambda p,a:p.material_index in pt)])[1]
            if door:
                if beads>0:_beads('珠_'+name+'门',o.parent,Matrix(),tr,900*beads,60+seed,wm,ok=inn)
            else:
                body=o;bv,_=_mesh([(o,C,None)])
                if beads>0:_beads('珠_'+name,R,Matrix(),tr,800*beads,50+seed,wm,ok=lambda p:not inn(p) and p.z<2.3)
    if not body:return
    if snow>0:
        s0=seed*9.
        def rf(p,n):return snow*(.030*(_lump(p,1.9,s0+1)-.28)+.008*(_lump(p,13,s0+2)-.5)-.06*_s(.62,.80,abs(p.x))-.06*_s(.86,.70,n.z))
        _crust('雪_顶'+name,R,Matrix(),bv,'z',(-.86,.86),(-1.25,2.95),.030,rf,sm,.6,lambda p:p.z>2.4)
        def hd(p,n):
            hot=1-_s(.25,.9,math.hypot(p.x/.75,(p.y+2.55)/.42));return snow*(.013*(_lump(p,4.2,s0+3)-.34)+.004*(_lump(p,19,4)-.5)-.022*hot+.030*_s(-2.42,-2.26,p.y)*(.4+_lump(p,9,5))*_s(-2.10,-2.20,p.y)-.05*_s(.62,.45,n.z))
        _crust('雪_盖'+name,R,Matrix(),bv,'z',(-.86,.86),(-2.95,-2.02),.016,hd,sm,.4,lambda p:1.0<p.z<1.75)
    _arch('冰_轮拱'+name,R,bv,'SPR',cm,21+seed);_wipers('雨刷_'+name,R,bv,seed)
    P=CARS['SPR'];_plate('泥_前牌'+name,R,Matrix(),_box(P['pf'],-1),'-y',P['pf'],cm,3+seed*2);_plate('泥_后牌'+name,R,Matrix(),_box(P['pr'],1),'y',P['pr'],cm,4+seed*2)
def _wipers(n,R,bv,seed):
    """render script"""
    if '雨刷黑' not in D.materials:
        m=D.materials.new('雨刷黑');m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'].inputs;b['Base Color'].default_value=(.012,.012,.012,1);b['Roughness'].default_value=.42;_skin(m,'SPR',Floor=.25)
    co=[];F=[]
    def tube(P,w,h):
        b0=len(co)
        for i,(p,nn) in enumerate(P):
            a=(P[min(i+1,len(P)-1)][0]-P[max(i-1,0)][0]).normalized();sd=a.cross(nn).normalized()
            co.extend(tuple(p+sd*(w*u)+nn*(h*v)) for u,v in((-1,0),(-1,.7),(-.6,1),(.6,1),(1,.7),(1,0)))
        for i in range(len(P)-1):F.extend((b0+i*6+j,b0+i*6+(j+1)%6,b0+i*6+6+(j+1)%6,b0+i*6+6+j) for j in range(6))
        F.append(tuple(b0+j for j in range(6)));F.append(tuple(b0+(len(P)-1)*6+j for j in range(6)))
    def g(x,y,up):
        h=bv.ray_cast(V((x,y,4)),V((0,0,-1)))
        if not h[0]:return None
        nn=h[1] if h[1].z>0 else -h[1];return h[0]+nn*up,nn
    for px,L in((.08,.70),(-.70,.68)):
        bl=[g(px+.05+L*i/16,-2.165+.10*(px+.05+L*i/16)**2,.003) for i in range(17)];arm=[g(px+(.05+L*.5)*i/8,-2.225+(.062+.10*(px+.05+L*.5)**2)*(i/8)**1.3,.020-.004*i/8) for i in range(9)]
        for P,w,h in((bl,.0045,.011),(arm,.0075,.008)):
            P=[q for q in P if q]
            if len(P)>2:tube(P,w,h)
    if F:
        o=_obj(n,R,Matrix(),co,F,D.materials['雨刷黑']);o.data.polygons.foreach_set('use_smooth',[False]*len(o.data.polygons))
def _box(c,s):y=c[1]+.007*s;return BVHTree.FromPolygons([(c[0]-.2,y,c[2]-.1),(c[0]+.2,y,c[2]-.1),(c[0]+.2,y,c[2]+.1),(c[0]-.2,y,c[2]+.1)],[(0,1,2,3)])
def _van(snow,beads,grime,dark,sm,cm,wm):
    R,M=_root('VAN_ROOT');C={};k=dict(Grime=grime,Seed=4.);ext=D.collections['VAN_EXT'];ob={}
    for o in M:ob.setdefault(_bn(o),o)
    for o in M:
        if o.type=='MESH' and(ext in o.users_collection or o.name.startswith(('外镜','雨刮'))):
            if o.data.users>1:o.data=o.data.copy()
            C[o]=_cs(o,M[o])
    sw={}
    for o in C:
        for sl in o.material_slots:
            m=sl.material
            if not m or _bn(m)=='雪':continue
            if m not in sw:
                q=m.copy();n=_bn(m);q.name='外_'+n;sw[m]=q
                if n in('孔','缝','灯腔','反光','灯珠关'):continue
                if n in('透明壳','尾灯红','尾灯白','尾灯橙','橙灯'):_film(q,'VAN',.65,frost=.25,Floor=.42,**k)
                elif n=='镜面':_film(q,'VAN',.6,Floor=.25,**k)
                elif n=='车_外漆':_skin(q,'VAN',Dark=dark*.95,Sat=.4,**k)
                elif n in('钢圈银','轮胎','镀锌'):_skin(q,'VAN',Dark=.75,Floor=.36,Wheel=1.,Beads=.3,**k)
                elif n=='车身字':_skin(q,'VAN',Dark=.75,Sat=.75,**k)
                elif q.node_tree.nodes.get('Principled BSDF'):_skin(q,'VAN',Floor=.16,**k)
            sl.material=sw[m]
    o=ob['车身外皮'];pt=[i for i,m in enumerate(o.data.materials) if m.name.startswith('外_车_外漆')];bv,tr=_mesh([(o,C[o],None)]);tr=_mesh([(o,C[o],lambda p,a:p.material_index in pt)])[1]
    g=ob.get('滑门槽')
    if g and not g.get('carskin'):
        g['carskin']=1;g.data=g.data.copy()
        for sp in g.data.splines:
            for p in(sp.bezier_points if sp.type=='BEZIER' else sp.points):
                h=bv.ray_cast(V((-3,p.co[1],1.105)),V((1,0,0)))[0]
                if not h:continue
                if sp.type=='BEZIER':
                    d=V((h.x-.001,p.co.y,1.105))-p.co;p.handle_left+=d;p.handle_right+=d;p.co+=d
                else:p.co=(h.x-.001,p.co[1],1.105,1)
    if snow>0:
        if '顶上雪' in ob:ob['顶上雪'].hide_render=True
        rv,_=_mesh([(o,C[o],None)]+[(ob[n],C[ob[n]],None) for n in('车顶盖',) if n in ob])
        def rf(p,n):return snow*(.028*(_lump(p,2.1,31)-.28)+.008*(_lump(p,13,32)-.5)-.06*_s(.60,.76,abs(p.x))-.06*_s(.86,.70,n.z))
        _crust('雪_顶VAN',R,Matrix(),rv,'z',(-.80,.80),(-1.3,2.90),.030,rf,sm,.6,lambda p:p.z>2.3)
        def hd(p,n):hot=1-_s(.25,.9,math.hypot(p.x/.75,(p.y+2.5)/.40));return snow*(.012*(_lump(p,4.2,33)-.32)+.004*(_lump(p,19,34)-.5)-.008*hot-.05*_s(.62,.45,n.z))
        _crust('雪_盖VAN',R,Matrix(),bv,'z',(-.86,.86),(-2.92,-2.18),.016,hd,sm,.4,lambda p:1.0<p.z<1.6)
    _arch('冰_轮拱VAN',R,bv,'VAN',cm,31);P=CARS['VAN'];_plate('泥_前牌VAN',R,Matrix(),_box(P['pf'],-1),'-y',P['pf'],cm,7);_plate('泥_后牌VAN',R,Matrix(),_box(P['pr'],1),'y',P['pr'],cm,8)
    if beads>0:_beads('珠_VAN',R,Matrix(),tr,800*beads,70,wm,ok=lambda p:p.z<2.3)
