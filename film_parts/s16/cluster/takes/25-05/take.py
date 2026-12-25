"""render script"""
import sys,os;sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))));import s25lib as Z
import bpy,bmesh,math,random,look
sys.path.insert(0,os.path.join(Z.CL,'props_src'));import phone as PH,window as WN,parknight_s16 as PN
from mathutils import Vector,Matrix,Euler,noise
D=bpy.data;TOP=.6002
O=Vector((-2.10,-2.945,TOP));TH=math.radians(9)
U=Vector((-math.cos(TH),-math.sin(TH),0));R=Vector((-math.sin(TH),math.cos(TH),0));ROTZ=math.pi/2+TH
P=lambda r,u,z=0:O+R*r+U*u+Vector((0,0,z))
F=lambda s:1+s*30
GLASS=Vector((-1.985,-3.040,TOP));LIQ=.1005
HAND=Vector((-2.165,-2.905,TOP));MINI=Vector((-2.107,-2.880,TOP+.0003))
def loud(t):
    """render script"""
    def st(a,b):x=min(1,max(0,(t-a)/(b-a)));return x*x*(3-2*x)
    beat=max(0,1-((t*2.05)%1)*2.6)
    e=(1-st(3.6,4.6))*(.50+.30*beat+.35*max(0,noise.noise((t*3.1,2.2,0))))
    v=0
    for a,b,k in((4.35,5.0,.34),(5.15,5.75,.28),(5.95,6.9,.22)):v=max(v,k*st(a,a+.1)*(1-st(b-.35,b)))
    e+=v
    if t>16.5:u=t-16.5;e+=.42*math.exp(-u*2.6)*min(1,u*12)
    return e

class G:
    def __init__(s,m):s.nt=m.node_tree;s.N=s.nt.nodes;s.L=s.nt.links
    def n(s,t,**k):
        x=s.N.new('ShaderNode'+t)
        for a,b in k.items():setattr(x,a,b)
        return x
    def put(s,sock,v):
        if hasattr(v,'is_output') or hasattr(v,'links'):s.L.new(v,sock)
        else:sock.default_value=v
    def m(s,op,a,b=0.,c=None,clamp=False):
        x=s.n('Math',operation=op,use_clamp=clamp);s.put(x.inputs[0],a);s.put(x.inputs[1],b)
        if c is not None:s.put(x.inputs[2],c)
        return x.outputs[0]
    def ramp(s,v,a,b,lo=0.,hi=1.):
        x=s.n('MapRange',interpolation_type='SMOOTHSTEP');s.put(x.inputs[0],v)
        for i,q in enumerate((a,b,lo,hi)):s.put(x.inputs[i+1],q)
        return x.outputs[0]
    def mix(s,f,a,b):
        x=s.n('Mix',data_type='RGBA');s.put(x.inputs[0],f);s.put(x.inputs[6],a);s.put(x.inputs[7],b);return x.outputs[2]
    def noise(s,vec,scale,detail=4,dist=0.):
        x=s.n('TexNoise');s.put(x.inputs['Vector'],vec);x.inputs['Scale'].default_value=scale;x.inputs['Detail'].default_value=detail;x.inputs['Distortion'].default_value=dist;return x.outputs[0]
    def mapped(s,vec,loc=(0,0,0),rot=0,sc=(1,1,1),typ='POINT'):
        x=s.n('Mapping',vector_type=typ);s.put(x.inputs[0],vec);x.inputs['Location'].default_value=loc;x.inputs['Rotation'].default_value=(0,0,rot);x.inputs['Scale'].default_value=sc;return x.outputs[0]
    def scratch(s,vec,seed,rot,den,ln,lo):
        return s.ramp(s.noise(s.mapped(vec,(seed,seed*.37,0),rot,(den,ln,ln)),1,1),lo,lo+.03)

def wood():
    if 'p05_diff' not in D.images:
        with D.libraries.load(os.path.join(Z.CL,'sets','props_25-05.blend'),link=False) as(a,b):b.images=[n for n in a.images if n.startswith('p05_')]
    return {k:D.images['p05_'+k] for k in('diff','rough','nor')}
def lacquer(o):
    m=D.materials.new('t05_旧漆桌面');m.use_nodes=True;img=wood()
    g=G(m);b=g.N['Principled BSDF'];w=g.n('NewGeometry').outputs['Position']
    mp=g.mapped(w,(.31,.12,0),.12,(1.45,1.45,1.45));tx=g.n('TexImage',image=img['diff']);rx=g.n('TexImage',image=img['rough']);nx=g.n('TexImage',image=img['nor'])
    for q in(tx,rx,nx):g.L.new(mp,q.inputs[0])
    hs=g.n('HueSaturation');hs.inputs['Value'].default_value=.85;hs.inputs['Saturation'].default_value=1.25;g.L.new(tx.outputs[0],hs.inputs['Color']);tn=g.n('Mix',data_type='RGBA',blend_type='MULTIPLY');tn.inputs[0].default_value=1;g.L.new(hs.outputs[0],tn.inputs[6]);tn.inputs[7].default_value=(1.,.50,.34,1);col=tn.outputs[2]
    def dist(c,sx=1.,sy=1.,rot=0.):
        q=g.mapped(w,(c.x,c.y,TOP),rot,(sx,sy,1),'TEXTURE');l=g.n('VectorMath',operation='LENGTH');g.L.new(q,l.inputs[0]);return l.outputs['Value']
    ring=0.
    for c,r,k,sd in((GLASS+Vector((.030,-.036,0)),.0335,.9,1),(GLASS+Vector((.012,-.088,0)),.0335,.4,5)):
        d=g.m('ABSOLUTE',g.m('SUBTRACT',dist(c),r));nn=g.noise(g.mapped(w,(sd,0,0)),26,3)
        a=g.m('MULTIPLY',g.ramp(d,.0022,.0004),g.ramp(nn,.40,.58,0,k));ring=g.m('ADD',ring,a,clamp=True)
    fp=0.
    for i,(r,u,a) in enumerate(((-.02,-.03,.5),(-.043,-.022,.35),(-.064,-.034,.2),(.02,.055,-.7),(-.09,.02,-.2),(-.10,.07,1.1))):
        c=P(r,u);d=dist(c,.0072,.0105,ROTZ+a);dd=dist(c+Vector((.002,.003,0)),1,1,0);wob=g.noise(w,150,1)
        rid=g.m('SINE',g.m('ADD',g.m('MULTIPLY',dd,9000.),g.m('MULTIPLY',wob,9.)))
        fp=g.m('ADD',fp,g.m('MULTIPLY',g.ramp(d,1.,.75,0,.8),g.ramp(rid,-.3,.5,.25,1.)),clamp=True)
    sm=g.ramp(g.noise(g.mapped(w,(2,1,0),.5,(9,20,9)),1,5,.8),.48,.72)
    s1=g.m('ADD',g.scratch(w,1.3,.35,620,14,.735),g.scratch(w,4.7,-.5,520,11,.745),clamp=True);s2=g.scratch(w,9.1,1.35,300,6,.75);sc=g.m('ADD',s1,s2,clamp=True)
    dust=g.m('ADD',g.ramp(g.noise(w,1100,2),.66,.74,0,.55),g.ramp(g.noise(w,13,6,.5),.42,.70,0,.06),clamp=True)
    col=g.mix(g.m('MULTIPLY',ring,.35),col,(.42,.33,.24,1));col=g.mix(g.m('MULTIPLY',sc,.30),col,(.34,.22,.13,1));col=g.mix(g.m('MULTIPLY',dust,.45),col,(.45,.41,.36,1));g.put(b.inputs['Base Color'],col)
    g.put(b.inputs['Roughness'],g.m('ADD',.25,g.m('MULTIPLY',rx.outputs[0],.4)));nm=g.n('NormalMap');nm.inputs[0].default_value=.8;g.L.new(nx.outputs[0],nm.inputs[1]);g.L.new(nm.outputs[0],b.inputs['Normal'])
    g.put(b.inputs['Coat Weight'],g.m('SUBTRACT',.85,g.m('MULTIPLY',g.ramp(g.noise(w,7,6,.4),.50,.70),.10)));b.inputs['Coat IOR'].default_value=1.62
    rg=g.m('ADD',.10,g.m('MULTIPLY',sm,.045));rg=g.m('ADD',rg,g.m('MULTIPLY',fp,.24));rg=g.m('ADD',rg,g.m('MULTIPLY',ring,.35));g.put(b.inputs['Coat Roughness'],g.m('ADD',rg,g.m('MULTIPLY',dust,.4),clamp=True))
    bp=g.n('Bump');bp.inputs['Strength'].default_value=.35;bp.inputs['Distance'].default_value=.0002;g.put(bp.inputs['Height'],g.m('SUBTRACT',g.m('MULTIPLY',g.noise(w,55,2),.5),sc));g.L.new(bp.outputs[0],b.inputs['Coat Normal'])
    ao=g.n('AmbientOcclusion');ao.samples=8;ao.inputs['Distance'].default_value=.009;k=g.ramp(ao.outputs['AO'],.30,.88,.10,1.)
    tn2=g.n('Mix',data_type='RGBA',blend_type='MULTIPLY');tn2.inputs[0].default_value=1;g.L.new(b.inputs['Base Color'].links[0].from_socket,tn2.inputs[6]);cb=g.n('CombineColor')
    for q in cb.inputs[:3]:g.L.new(k,q)
    g.L.new(cb.outputs[0],tn2.inputs[7]);g.L.new(tn2.outputs[2],b.inputs['Base Color']);cw=b.inputs['Coat Weight'].links[0].from_socket;g.put(b.inputs['Coat Weight'],g.m('MULTIPLY',cw,k))
    o.data.materials.clear();o.data.materials.append(m)

LIPA=-1.35
def glassmat():
    m=D.materials.new('t05_杯玻璃');m.use_nodes=True;g=G(m);b=g.N['Principled BSDF'];b.inputs['Transmission Weight'].default_value=1;b.inputs['IOR'].default_value=1.5;b.inputs['Base Color'].default_value=(1,1,1,1)
    w=g.n('TexCoord').outputs['Object'];x=g.n('SeparateXYZ');g.L.new(w,x.inputs[0]);an=g.m('ARCTAN2',x.outputs[1],x.outputs[0]);zz=x.outputs[2];fp=0.
    for a,z,sa,sz,t in((-.45,.113,.17,.0095,.3),(-.08,.109,.17,.0100,.1),(.28,.1055,.16,.0095,-.2),(2.5,.112,.20,.0115,.5)):
        u=g.m('DIVIDE',g.m('SUBTRACT',an,a),sa);v=g.m('ADD',g.m('DIVIDE',g.m('SUBTRACT',zz,z),sz),g.m('MULTIPLY',u,t));uu=g.m('MULTIPLY',u,u);q=g.m('SQRT',g.m('ADD',uu,g.m('MULTIPLY',v,v)))
        rid=g.m('SINE',g.m('ADD',g.m('MULTIPLY',g.m('SQRT',g.m('ADD',uu,g.m('POWER',g.m('ABSOLUTE',g.m('ADD',v,.35)),2.))),46.),g.m('MULTIPLY',g.noise(w,220,1),5.)))
        fp=g.m('ADD',fp,g.m('MULTIPLY',g.m('MULTIPLY',g.ramp(q,1.,.70),g.ramp(rid,-.2,.5,.15,1.)),g.ramp(g.noise(w,140,2),.35,.6,.2,1.)),clamp=True)
    sm=g.ramp(g.noise(g.mapped(w,(3,1,0),0,(60,60,34)),1,5,.7),.54,.76,.0,.05);g.put(b.inputs['Roughness'],g.m('ADD',sm,g.m('MULTIPLY',fp,.26)))
    top=BZ+BH;la=g.m('DIVIDE',g.m('SUBTRACT',an,LIPA),.27);ed=g.m('ADD',g.m('MULTIPLY',g.m('MULTIPLY',la,la),.0050),g.m('MULTIPLY',g.noise(w,210,3),.0050));d=g.m('ADD',g.m('SUBTRACT',zz,top-.0090),g.m('MULTIPLY',ed,-1.))
    wr=g.ramp(g.m('SINE',g.m('ADD',g.m('MULTIPLY',an,95.),g.m('MULTIPLY',g.noise(w,120,2),8.))),-.8,.4,.12,1.)
    lip=g.m('MULTIPLY',g.m('MULTIPLY',g.ramp(g.m('ABSOLUTE',la),1.,.62),g.ramp(d,-.0012,.0022)),g.m('MULTIPLY',wr,g.ramp(g.noise(w,330,4,.6),.38,.66,.12,.62)),clamp=True)
    pg=g.n('BsdfPrincipled');pg.inputs['Base Color'].default_value=(.30,.018,.024,1);pg.inputs['Roughness'].default_value=.45;tl=g.n('BsdfTranslucent');tl.inputs[0].default_value=(.40,.03,.03,1);ad=g.n('MixShader');ad.inputs[0].default_value=.45;g.L.new(pg.outputs[0],ad.inputs[1]);g.L.new(tl.outputs[0],ad.inputs[2])
    m2=g.n('MixShader');g.put(m2.inputs[0],lip);g.L.new(b.outputs[0],m2.inputs[1]);g.L.new(ad.outputs[0],m2.inputs[2])
    lp=g.n('LightPath');tr=g.n('BsdfTransparent');tr.inputs[0].default_value=(.93,.95,.94,1);mx=g.n('MixShader');out=g.N['Material Output'];g.L.new(lp.outputs['Is Shadow Ray'],mx.inputs[0]);g.L.new(m2.outputs[0],mx.inputs[1]);g.L.new(tr.outputs[0],mx.inputs[2]);g.L.new(mx.outputs[0],out.inputs[0]);return m
def winemat():
    m=D.materials.new('t05_酒');m.use_nodes=True;g=G(m);b=g.N['Principled BSDF'];b.inputs['Transmission Weight'].default_value=1;b.inputs['IOR'].default_value=1.345;b.inputs['Roughness'].default_value=0;b.inputs['Base Color'].default_value=(1,.86,.52,1)
    lp=g.n('LightPath');tr=g.n('BsdfTransparent');tr.inputs[0].default_value=(1,.86,.58,1);mx=g.n('MixShader');out=g.N['Material Output'];g.L.new(lp.outputs['Is Shadow Ray'],mx.inputs[0]);g.L.new(b.outputs[0],mx.inputs[1]);g.L.new(tr.outputs[0],mx.inputs[2]);g.L.new(mx.outputs[0],out.inputs[0]);return m

def link(o,p=None):bpy.context.scene.collection.objects.link(o);o.parent=p;return o
def lathe(name,prof,mat,n=96):
    bm=bmesh.new();rings=[]
    for r,z in prof:rings.append([bm.verts.new((r*math.cos(a*2*math.pi/n),r*math.sin(a*2*math.pi/n),z)) for a in range(n)] if r>1e-6 else [bm.verts.new((0,0,z))])
    for a,b in zip(rings,rings[1:]):
        for i in range(n):
            j=(i+1)%n
            if len(a)==1:bm.faces.new((a[0],b[i],b[j]))
            elif len(b)==1:bm.faces.new((a[i],a[j],b[0]))
            else:bm.faces.new((a[i],b[i],b[j],a[j]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);me=D.meshes.new(name);bm.to_mesh(me);bm.free();me.shade_smooth();me.materials.append(mat);return link(D.objects.new(name,me))
BZ,BH,BR=.083,.050,.0465
def bowl(z):return BR*math.sin(min(1,max(0,(z-BZ)/BH))**.5*math.pi/2)**.92
def glass():
    e=link(D.objects.new('t05_香槟杯',None));e.location=GLASS;e.rotation_euler=(0,0,.7);T=.0009
    inn=[(0,BZ)]+[(bowl(BZ+BH*(i/26)**2),BZ+BH*(i/26)**2) for i in range(1,27)]
    outp=[(r+T,z-T*.6) for r,z in inn[1:]];outp[-1]=(BR+T,BZ+BH)
    prof=inn+[(BR+T*.5,BZ+BH+.0006)]+outp[::-1][:-4]+[(.0062,BZ-.0035),(.0040,BZ-.009),(.0032,BZ-.022),(.0030,.045),(.0032,.020),(.0044,.0095),(.0085,.0052),(.018,.0034),(.030,.0021),(.0335,.0016),(.0340,.0009),(.0334,.0003),(.030,.0002),(0,.0005)]
    lathe('t05_杯',prof,glassmat()).parent=e

    n=96;nr=54;RL=bowl(LIQ);bm=bmesh.new();c=bm.verts.new((0,0,LIQ));pr=None;first=None
    for k in range(1,nr+1):
        r=RL*k/nr;z=LIQ+(.0011*math.exp(-(RL-r)/.0011));q=[bm.verts.new((r*math.cos(a*2*math.pi/n),r*math.sin(a*2*math.pi/n),z)) for a in range(n)]
        for i in range(n):
            j=(i+1)%n;bm.faces.new((c,q[i],q[j]) if pr is None else (pr[i],q[i],q[j],pr[j]))
        pr=q
    zs=[BZ+(LIQ-BZ)*(1-i/12)**1.6 for i in range(1,12)]
    for z in zs:
        r=bowl(z)+.00012;q=[bm.verts.new((r*math.cos(a*2*math.pi/n),r*math.sin(a*2*math.pi/n),z)) for a in range(n)]
        for i in range(n):j=(i+1)%n;bm.faces.new((pr[i],q[i],q[j],pr[j]))
        pr=q
    b=bm.verts.new((0,0,BZ-.00012))
    for i in range(n):bm.faces.new((pr[i],b,pr[(i+1)%n]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);me=D.meshes.new('t05_酒');bm.to_mesh(me);bm.free();me.shade_smooth();me.materials.append(winemat());w=link(D.objects.new('t05_酒',me),e);w['RL']=RL;return e,w

def lamp():
    for o in[*D.collections['台灯'].all_objects,D.objects['灯_台灯']]:
        if o.parent is None:o.location+=Vector((-.05,-.008,0))
def table():
    """render script"""
    o=D.objects['边几面'];c0=Vector((-2.15,-3.10,0));c1=Vector((-2.22,-3.125,0));k=.36/.29
    o.matrix_world=Matrix.Translation(c1)@Matrix.Diagonal((k,k,1,1))@Matrix.Translation(-c0)@o.matrix_world
    for n in('边几柱','边几脚','边几脚.001','边几脚.002'):D.objects[n].matrix_world=Matrix.Translation(c1-c0)@D.objects[n].matrix_world
    lacquer(o)
def phone():
    """render script"""
    old=D.objects['pr_desk_phone']
    for o in[old,*old.children_recursive]:o.hide_render=o.hide_viewport=True
    with D.libraries.load(os.path.join(Z.CL,'sets','props','phone_s16.blend'),link=False) as(a,b):b.collections=['PHONE']
    bpy.context.scene.collection.children.link(b.collections[0]);D.objects['PHONE'].matrix_world=Matrix.Translation((-2.018,-3.212,TOP))@Matrix.Rotation(math.radians(97),4,'Z');D.objects['PHONE_line'].hide_render=True;PH.offhook(True)
    bpy.context.view_layer.update();h=D.objects['PHONE_handset'];h.parent=None;PH.rest_handset(h,HAND.x,HAND.y,TOP,yaw=math.radians(2),roll=-90.,sink=.0003);abs_hand(h);bpy.context.view_layer.update();z=TOP+.0058
    PH.connect([(-1.985,-3.372,z+.002),(-2.07,-3.390,z),(-2.18,-3.378,z),(-2.30,-3.362,z),(-2.395,-3.31,z),(-2.432,-3.21,z),(-2.395,-3.11,z),(-2.29,-3.058,z),(-2.215,-3.045,z)],ground=TOP,turns=150,per_turn=28,sides=10);return h
def abs_hand(h):
    """render script"""
    m=h.data.materials[0];g=G(m);b=g.N['Principled BSDF'];I=b.inputs;I['Subsurface Weight'].default_value=0;o=g.n('TexCoord').outputs['Object'];x=g.n('SeparateXYZ');g.L.new(o,x.inputs[0]);X,Y,Zz=x.outputs
    hand=g.m('MULTIPLY',g.ramp(g.m('ABSOLUTE',Y),.058,.022),g.ramp(g.noise(o,55,3,.4),.30,.62,.45,1.),clamp=True)
    ring=0.
    for k in('ear','mouth'):
        yc=PH.PODS[k][0]*.001;d=g.m('SQRT',g.m('ADD',g.m('MULTIPLY',X,X),g.m('POWER',g.m('ABSOLUTE',g.m('SUBTRACT',Y,yc)),2.)));R=.0098 if k=='ear' else .0062
        ring=g.m('ADD',ring,g.m('MULTIPLY',g.m('MULTIPLY',g.ramp(d,R+.0085,R),g.ramp(Zz,-.012,-.018)),g.ramp(g.noise(o,420,4),.34,.60,.25,1.)),clamp=True)
    yy=g.m('MINIMUM',g.m('ABSOLUTE',g.m('DIVIDE',Y,.088)),1.15);sz=g.m('MULTIPLY',g.m('ADD',1.2,g.m('MULTIPLY',g.m('SUBTRACT',1.,g.m('MULTIPLY',yy,yy)),PH.ARC*.92)),.001)
    seam=g.m('MULTIPLY',g.ramp(g.m('ABSOLUTE',g.m('SUBTRACT',Zz,sz)),.00062,.00022),g.ramp(g.noise(o,90,2),.25,.6,.55,1.))
    old=I['Base Color'].links[0].from_socket;c=g.mix(g.m('MULTIPLY',ring,.62),old,(.15,.125,.095,1));c=g.mix(g.m('MULTIPLY',seam,.72),c,(.07,.050,.032,1));g.put(I['Base Color'],c)
    rr=g.m('ADD',.435,g.m('MULTIPLY',hand,-.17));rr=g.m('ADD',rr,g.m('MULTIPLY',g.m('SUBTRACT',g.noise(o,70,4,.3),.5),.09));rr=g.m('ADD',rr,g.m('MULTIPLY',ring,.30));g.put(I['Roughness'],g.m('ADD',rr,g.m('MULTIPLY',seam,.2),clamp=True))
    gr=g.n('Bump');gr.inputs['Strength'].default_value=1.;gr.inputs['Distance'].default_value=.000055;g.L.new(I['Normal'].links[0].from_socket,gr.inputs['Normal'])
    g.put(gr.inputs['Height'],g.m('MULTIPLY',g.m('ADD',g.noise(o,1500,2),g.m('MULTIPLY',g.noise(o,640,1),.7)),g.m('SUBTRACT',1.,g.m('MULTIPLY',hand,.8))));g.L.new(gr.outputs[0],I['Normal'])
def curve(name,pts,rad,mat,cyc=False):
    cu=D.curves.new(name,'CURVE');cu.dimensions='3D';cu.bevel_depth=rad;cu.bevel_resolution=2;sp=cu.splines.new('POLY');sp.points.add(len(pts)-1);sp.use_cyclic_u=cyc
    for q,p in zip(sp.points,pts):q.co=(*p,1)
    cu.materials.append(mat);return link(D.objects.new(name,cu))
def simple(n,col,met,ro):
    m=D.materials.new(n);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'].inputs;b['Base Color'].default_value=(*col,1);b['Metallic'].default_value=met;b['Roughness'].default_value=ro;return m
def clutter():
    """render script"""
    rnd=random.Random(77);gold=simple('t05_耳环',(.80,.55,.24),1,.20);pin=simple('t05_发卡',(.035,.028,.024),.7,.38);lint=simple('t05_线头',(.62,.58,.52),0,.9);crumb=simple('t05_碎屑',(.30,.19,.09),0,.9)
    for c,a,t in((P(.055,-.020),.3,.05),(P(.083,-.006),1.4,.10)):
        rr=.0105;curve('耳环',[c+Vector((math.cos(a)*math.cos(q)*rr-math.sin(a)*math.sin(q)*rr,math.sin(a)*math.cos(q)*rr+math.cos(a)*math.sin(q)*rr,.0011+rr*t*(1+math.sin(q)))) for q in[i*2*math.pi/72 for i in range(71)]],.0010,gold)
    for c,a in((P(.118,.052),.5),(P(.098,.040),-.35)):
        pts=[]
        for i in range(60):
            u=i/59;x=(abs(u-.5)*2)*.046;sd=(1 if u>.5 else -1);y=sd*.0013+(sd*.0007*math.sin(x*420) if sd>0 and .012<x<.034 else 0);pts.append(c+Vector((x*math.cos(a)-y*math.sin(a),x*math.sin(a)+y*math.cos(a),.0009+(.0010 if sd>0 else 0)*(x/.046))))
        curve('发卡',pts,.00055,pin)
    for i in range(46):
        q=P(rnd.uniform(-.16,.17),rnd.uniform(-.12,.20));a=rnd.uniform(0,6.3);k=rnd.uniform(-260,260);n=14;L=rnd.uniform(.003,.010);p=q.copy();pts=[]
        for j in range(n):a+=k*L/n+rnd.uniform(-.3,.3);p=p+Vector((math.cos(a),math.sin(a),0))*L/n;pts.append(p+Vector((0,0,.0002+.0012*abs(math.sin(j*.5+i)))))
        curve('线头',pts,rnd.uniform(.000018,.00004),lint)
    bm=bmesh.new()
    for i in range(110):
        q=P(rnd.gauss(.0,.09),rnd.gauss(.01,.08));ico(bm,(q.x,q.y,TOP+.0003),rnd.uniform(.00012,.0005),rnd)
    me=D.meshes.new('碎屑');bm.to_mesh(me);bm.free();me.materials.append(crumb);link(D.objects.new('碎屑',me))
def hide_old():
    for o in[D.objects['pr_mini_phone'],*D.objects['pr_mini_phone'].children_recursive]:o.hide_render=o.hide_viewport=True
def blackphone():
    with D.libraries.load(os.path.join(Z.CL,'hero','blackphone.blend'),link=False) as(a,b):b.collections=['HERO_blackphone']
    bpy.context.scene.collection.children.link(b.collections[0]);o=D.objects['blackphone_root'];o['lcd']=0.;o.rotation_mode='XYZ';o.location=MINI;o.rotation_euler=(0,0,math.radians(5));o.update_tag();return o
def leftover():
    table();lamp();hs=phone();clutter();mi=blackphone();hide_old();e,w=glass();return dict(handset=hs,mini=mi,phone=D.objects['PHONE'],glass=e,wine=w)

def linear(o):
    for fc in Z.T._fc(o):
        for k in fc.keyframe_points:k.interpolation='LINEAR'
def tremble(o,amp,rot,seed,creep=0):
    L=o.location.copy();E=o.rotation_euler.copy();acc=0
    for f in range(1,631):
        e=loud((f-1)/30);n=lambda k:noise.noise((f*.77+seed*9.1,k*5.3,seed));acc+=creep*e/30
        o.location=L+Vector((n(1),n(2),abs(n(3))))*amp*e;o.rotation_euler=(E.x+n(4)*rot*e,E.y+n(5)*rot*e,E.z+n(6)*rot*.6*e+acc);o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_euler',frame=f)
    linear(o)
def ripples(w):
    me=w.data;RL=w['RL'];w.shape_key_add(name='Basis');KS=((2*math.pi/.0058,.00013,7.3,'a'),(2*math.pi/.0097,.00017,4.4,'b'))
    for k,A,hz,nm in KS:
        for ph,fn in(('c',math.cos),('s',math.sin)):
            sk=w.shape_key_add(name=nm+ph);sk.slider_min=-2;sk.slider_max=2
            for v in me.vertices:
                r=math.hypot(v.co.x,v.co.y)
                if v.co.z>LIQ-1e-5 and r<=RL+1e-5:
                    an=math.atan2(v.co.y,v.co.x);sk.data[v.index].co.z=v.co.z+A*fn(k*r)*(.55+.45*math.exp(-r/.02))*(1+.22*math.cos(2*an+k*.01))*min(1,(RL-r)/.002+.15)
    lag=0
    for f in range(1,631):
        t=(f-1)/30;lag=lag*.90+loud(t)*.10 if f>1 else loud(0);e=max(0,lag*1.25-.004)+.012*max(0,1-abs(t-11.6)/2.2)
        for k,A,hz,nm in KS:
            for ph,fn in(('c',math.cos),('s',math.sin)):
                sk=me.shape_keys.key_blocks[nm+ph];sk.value=e*fn(2*math.pi*hz*t);sk.keyframe_insert('value',frame=f)
    for fc in Z.T._fc(me.shape_keys):
        for q in fc.keyframe_points:q.interpolation='LINEAR'
def light(n,kind,loc,look,e,size=.1,sy=None,col=(1,.72,.43),keys=None,only=None):
    d=D.lights.new(n,kind);d.color=col;d.energy=e;o=link(D.objects.new(n,d));o.location=loc;o.rotation_euler=(Vector(look)-Vector(loc)).to_track_quat('-Z','Y').to_euler();o.visible_camera=o.visible_transmission=False
    if kind=='AREA':d.shape='RECTANGLE';d.size=size;d.size_y=sy or size
    if kind=='SPOT':d.spot_size=size;d.spot_blend=1.;d.shadow_soft_size=.07
    for t,v in keys or():d.energy=e*v;d.keyframe_insert('energy',frame=F(t))
    if only:
        c=D.collections.new('t05_受光_'+n)
        for x in only:c.objects.link(x)
        o.light_linking.receiver_collection=c
    return o
def ico(bm,c,r,rnd):
    import bmesh
    v=bmesh.ops.create_icosphere(bm,subdivisions=1,radius=r)['verts']
    for q in v:q.co=q.co*rnd.uniform(.75,1.2)+Vector(c)

def dustfx(s,rnd):
    m=D.materials.new('t05_灰');m.use_nodes=True;m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.95,.90,.82,1)
    for i in range(130):
        bm=bmesh.new();ico(bm,(0,0,0),rnd.uniform(.00013,.00034),rnd);me=D.meshes.new('灰');bm.to_mesh(me);bm.free();me.materials.append(m);o=link(D.objects.new('灰',me))
        a=Vector((rnd.uniform(-2.45,-1.93),rnd.uniform(-3.08,-2.72),TOP+rnd.uniform(.05,.40)));ph=rnd.uniform(0,9);v=Vector((rnd.uniform(-.004,.004),rnd.uniform(-.004,.004),rnd.uniform(-.0062,-.0004)))
        for f in range(1,632,21):
            t=f/30;o.location=a+v*t+Vector((math.sin(t*.45+ph),math.cos(t*.37+ph*2),math.sin(t*.52+ph*3)))*.010;o.keyframe_insert('location',frame=f)
def clear_glass():
    """render script"""
    for i in(0,1):
        m=D.materials[f'w28_glass_in{i}'];g=G(m);sp=next(n for n in g.N if n.type=='SEPARATE_COLOR');a=g.ramp(sp.outputs[0],.30,.62);b=g.m('MULTIPLY',sp.outputs[1],.10)
        for out,new in((sp.outputs[0],a),(sp.outputs[1],b)):
            for l in list(out.links):
                if l.to_node!=new.node:t=l.to_socket;g.L.remove(l);g.L.new(new,t)
def hop(s,rnd):
    bpy.context.view_layer.update();M=D.objects['PHONE'].matrix_world;c=M@Vector((.004,.076,.05));zt=c.z;m=D.materials['t05_灰'];d=bpy.context.evaluated_depsgraph_get()
    for i in range(22):
        bm=bmesh.new();ico(bm,(0,0,0),rnd.uniform(.00025,.0006),rnd);me=D.meshes.new('灰粒');bm.to_mesh(me);bm.free();me.materials.append(m);o=link(D.objects.new('灰粒',me));x,y=c.x+rnd.gauss(0,.012),c.y+rnd.gauss(0,.012);ph=rnd.random();hz=rnd.uniform(3.5,6);h=rnd.uniform(.002,.007)
        ok,hit,*_=s.ray_cast(d,Vector((x,y,zt+.05)),Vector((0,0,-1)));z0=hit.z if ok else zt
        for f in range(1,240):
            t=(f-1)/30;u=(t*hz+ph)%1;o.location=(x+.0012*noise.noise((t*2,i,0)),y+.0012*noise.noise((t*2,i,5)),z0+.0003+4*u*(1-u)*h*loud(t));o.keyframe_insert('location',frame=f)
        linear(o)
WIN=(-5.65,-1.9,.8);WINE=(GLASS.x,GLASS.y,TOP+LIQ);PAIR=(-2.135,-2.893,.622)

KEYS=[(0,(-2.070,-3.030,.800),1.15,13,36,44,(-2.02,-3.03,.66),.30),
 (3.8,(-2.045,-3.015,.672),.98,28,23,64,(-2.0,-3.04,.68),.24),
 (7.0,(-2.010,-3.015,.690),.84,34,8,72,WINE,.12),
 (9.9,(-2.000,-3.012,.692),.74,37,0,77,WINE,.10),
 (11.7,(-2.030,-2.985,.705),.735,29,-7,72,WINE,.12),
 (13.1,(-2.110,-2.895,.745),.80,13,-17,60,(-2.4,-2.75,.73),.24),
 (14.3,(-2.150,-2.822,.757),.88,2.5,-24,51,WIN,.34),
 (15.9,(-2.150,-2.822,.755),.855,2.5,-24,51,WIN,.34),
 (16.7,(-2.130,-2.845,.745),.81,5,-22.5,52,WINE,.16),
 (18.6,(-2.110,-2.915,.640),.735,20,-9,61,PAIR,.20),
 (19.9,(-2.115,-2.905,.645),.72,20,-10,62,PAIR,.20),
 (21,(-2.140,-2.850,.735),.745,10.5,-17,54,(-2.4,-2.75,.70),.30)]
SLIDE=413
def camkeys():
    K=[]
    for t,q,d,p,a,l,_,_ in KEYS:
        p,a=math.radians(p),math.radians(a);K.append((630 if t==21 else round(F(t)),tuple(Vector(q)+d*Vector((math.cos(p)*math.cos(a),math.cos(p)*math.sin(a),math.sin(p)))),q,l))
    return K
def main():
    s=Z.begin('25-05');rnd=random.Random(5)
    Z.hide('窗外烟花','水晶吊灯','灯_吊灯','灯_画灯','灯_壁灯','灯_门厅','灯_台灯.001','灯_台灯.002','灯_台灯.003','灯_台灯.004','兰花','购物袋','行李箱','杂志','围巾','钢琴','地毯','茶几','羊绒毯','门厅','门厅地面','机位','墙钟','书','灯_窗引导','灯_窗引导.001','靠枕2','贵妃榻','榻靠枕','沙发靠背','沙发靠背滚边','靠垫0','靠垫1','靠垫2','靠垫0滚边','靠垫1滚边','靠垫2滚边','杂物','灯泡.001','灯泡.002','灯泡.003')
    Z.hide('小物_25')
    for lid in('25-31_ri','25-33_ri','25-35_ri','25-37_ri','25-38_him'):Z.say(lid)
    g=leftover();hs=g['handset']
    hs.rotation_mode='XYZ'
    tremble(hs,.0006,.010,3,.0045);tremble(g['phone'],.00016,.0011,7);ripples(g['wine']);dustfx(s,rnd);hop(s,rnd)

    lamp=D.objects['灯_台灯'].data;L0=6.5
    for t,v in((0,1),(7,.92),(13.4,.74),(14.5,.55),(16.3,.55),(18.4,.70),(19.8,.95),(21,.95)):lamp.energy=L0*v;lamp.keyframe_insert('energy',frame=F(t))
    lamp.specular_factor=0
    ex=D.collections.new('t05_墙退到黑里')
    for o in D.collections['房间_外壳'].all_objects:
        if o.type=='MESH' and '地板' not in o.name:ex.objects.link(o)
    light('t05_窗外冷光','AREA',(-4.30,-1.35,2.45),(-2.35,-2.95,.60),5.,.9,1.1,(.40,.58,1.),((0,1),(13.6,1),(20.3,1),(21,.8)))
    light('t05_落在两样东西上','SPOT',(-2.02,-3.05,1.10),(-2.165,-2.942,.61),7.,math.radians(26),keys=((0,.10),(17.8,.10),(19.8,1),(21,.9)))
    D.objects['t05_落在两样东西上'].data.specular_factor=0;D.objects['t05_落在两样东西上'].visible_glossy=False

    light('t05_侧后','SPOT',(-2.86,-3.36,1.00),(-2.08,-2.98,.61),16.,math.radians(38),None,(1,.60,.26),((0,1),(13.4,.8),(14.6,.55),(16.3,.55),(19.6,1),(21,1)))
    D.objects['t05_侧后'].data.specular_factor=0
    wb=light('t05_酒透光','AREA',(-2.105,-3.085,.716),(-1.985,-3.04,.712),.045,.11,.05,(1,.66,.32),((0,1),(13.4,.9),(14.8,1.2),(21,1)));wb.visible_glossy=False

    lv=D.materials['phone_led_LOOK'].node_tree.nodes['LAMP'].outputs[0];lp=light('t05_免提灯光','POINT',D.objects['PHONE_spkled'].matrix_world@Vector(D.objects['PHONE_spkled'].bound_box[1])+Vector((.004,0,.006)),(0,0,0),.0016,col=(1,.12,.04));lp.data.shadow_soft_size=.003
    for f in range(1,631,2):
        e=.8+.5*loud((f-1)/30);lv.default_value=e;lv.keyframe_insert('default_value',frame=f);lp.data.energy=.0016*e;lp.data.keyframe_insert('energy',frame=f)

    s.world.node_tree.animation_data_clear()
    light('t05_第一丝颜色','AREA',(-5.6,-1.4,2.6),(-2.4,-2.6,.6),9.,1.6,1.2,(1,.60,.24),((0,0),(20.3,0),(20.6,.45),(21,1)))
    for o in list(D.collections['窗'].all_objects):
        if o and sum((o.matrix_world@Vector(q)).y for q in o.bound_box)<0:o.hide_render=o.hide_viewport=True
    WN.place(hide_old=False);print('SLIDE',WN.slide(SLIDE));WN.street(1.0);clear_glass()
    PN.attach();PN.animate(1,630)
    air=D.node_groups['ext_雪夜_AIR'].nodes['col'].inputs[0];c0=Vector((.0020,.0029,.0046))
    for t,v in((0,0),(20.3,0),(20.6,.5),(21,1)):air.default_value=(*(c0+Vector((.0010,.0010,.0012))*v),1);air.keyframe_insert('default_value',frame=F(t))
    light('t05_雪反进屋','AREA',(-4.40,-1.65,2.40),(-2.1,-2.9,.65),1.1,1.3,1.4,(1.,.70,.45),((0,0),(13.8,0),(14.4,.6),(15.0,1),(15.5,.5),(16.6,0)))
    cx=D.collections.new('t05_冷光不照')
    for o in[*ex.all_objects,D.objects['t05_杯'],D.objects['t05_酒'],D.objects['木地板'],*(q for q in D.collections['房间_小设施'].all_objects if q.type=='MESH')]:
        if o.name not in cx.objects:cx.objects.link(o)
    for n in('t05_窗外冷光','t05_第一丝颜色','t05_雪反进屋'):
        D.objects[n].light_linking.receiver_collection=cx
    for q in cx.collection_objects:q.light_linking.link_state='EXCLUDE'
    for n in('灯_台灯','t05_侧后','t05_落在两样东西上'):
        if n in D.objects:
            D.objects[n].light_linking.receiver_collection=ex
            for q in ex.collection_objects:q.light_linking.link_state='EXCLUDE'
    s.view_settings.exposure=2.25
    look.wear(.6,skip=('t05','LOOK','rm_墙','rm_天花','青白瓷','ext','烟','w28','blackphone'))
    look.haze(.010,box=((-2.75,-3.46,.602),(-1.62,-2.50,1.22)),color=(1,.97,.92),aniso=.45)
    c=Z.camera(camkeys(),shake=.45,seed=5);dd=c.data;dd.dof.aperture_ratio=1.33
    for fc in list(Z.T._fc(dd)):
        if 'focus_distance' in fc.data_path:
            while fc.keyframe_points:fc.keyframe_points.remove(fc.keyframe_points[-1])
    fr=[630 if k[0]==21 else F(k[0]) for k in KEYS];ck=camkeys();A=[Vector(k[1]) for k in ck];B=[Vector(k[2]) for k in ck];LL=[Vector((k[3],0,0)) for k in ck];ts=[k[0] for k in ck]
    for f in[*range(1,630,3),630]:
        i=max(k for k in range(len(fr)) if fr[k]<=f);n=min(i+1,len(fr)-1);u=0 if n==i else (f-fr[i])/(fr[n]-fr[i]);u=u*u*(3-2*u);p=Z._cr(A,ts,f);v=(Z._cr(B,ts,f)-p).normalized();ln=Z._cr(LL,ts,f).x
        z=[(Vector(KEYS[k][6])-p).dot(v) for k in(i,n)];d=z[0]**(1-u)*z[1]**u;dp=KEYS[i][7]*(1-u)+KEYS[n][7]*u
        dd.dof.focus_distance=d;dd.dof.aperture_fstop=max(1.8,min(22,dp*ln**2/(2*.025*d*1000)));dd.dof.keyframe_insert('focus_distance',frame=f);dd.dof.keyframe_insert('aperture_fstop',frame=f)
    Z.finish(c);return g
if __name__=='__main__':main()
