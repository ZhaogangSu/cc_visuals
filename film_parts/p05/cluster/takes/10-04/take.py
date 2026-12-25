

import sys,os;R=os.path.abspath(__file__).split('/cluster/')[0];sys.path.insert(0,R+'/cluster/takes');from trap10 import *;from radio10 import *;from lib10 import _ip;import look,glass,street
from mathutils.bvhtree import BVHTree
begin(360,1.1);L,A,B,VAN=after_trap(steps=False,lin_int=False);END=362
RN=random.Random(1004)
SLAP=[]
OFF,DIM,LIFT,TXF,KEYUP,HOOK=20,31,222,252,314,350
snow((-3,12.5),(30,22),top=13,n=4600)
near=snow((-7.35,22.),(8,6),top=6,n=26000,seed=5,r=(.0028,.0062),emit=.02)

for x in(-.74,.74):
    h=light('面包车大灯','SPOT',(x,-3.02,.98),0,(1,.86,.66),.05,(x*1.05,-22,.35),62,parent=VAN);energy(h,[(1,400),(OFF,400),(OFF+1,150),(OFF+3,27),(OFF+7,0)])

def gains(m,ks):
    t=D.materials[m].node_tree
    for n in t.nodes:
        s=n.inputs.get('Emission Strength') if n.type=='BSDF_PRINCIPLED' else(n.inputs['Strength'] if n.type=='EMISSION' else None)
        if s is None:continue
        v0=s.default_value
        for f,k in ks:
            s.default_value=v0*k
            if s.is_linked:break
            s.keyframe_insert('default_value',frame=f)
gains('仪表',[(1,.5),(DIM,.5),(DIM+6,.05)]);gains('屏_蓝',[(1,0),(DIM,0)])
dl=light('仪表光','AREA',(.42,-1.56,1.40),.5,(.55,.8,1),.22,(.30,-1.2,1.9),parent=VAN);dl.visible_camera=False;energy(dl,[(1,.2),(DIM,.2),(DIM+6,.012)]);energy('灯_仪表',[(1,.04),(DIM,.04),(DIM+6,.004)])
db=light('仪表光映玻璃','AREA',(.42,-1.72,1.52),.9,(.5,.78,1),.25,(.42,-1.9,1.9),parent=VAN);db.visible_camera=False;energy(db,[(1,.35),(DIM,.35),(DIM+6,.008)])
_o=D.objects['仪表台'];bpy.context.view_layer.update();VI=VAN.matrix_world.inverted()
def bvh(n):
    o=D.objects[n];M=VI@o.matrix_world;e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh();return BVHTree.FromPolygons([M@v.co for v in e.vertices],[tuple(p.vertices) for p in e.polygons])
DB,GB=bvh('仪表台'),bvh('前挡玻璃')
def dz(x,y):
    h=DB.ray_cast(V((x,y,1.62)),V((0,0,-1)))[0];return h.z if h else 1.436
HITS=SLAP
BZ=lambda x,y:DB.ray_cast(V((x,y,1.62)),V((0,0,-1)))
def ring(f,freq,tau,cap=1.):
    """render script"""
    s=0.
    for h,a in HITS:
        t=(f-h)/30
        if 0<=t<tau*6:s+=a*math.exp(-t/tau)*math.sin(2*pi*freq*t+.6)
    return max(-cap,min(cap,s))
rd=Radio(VAN)

def dashboard():
    m=D.materials['仪表台塑料'];t=m.node_tree;b=t.nodes['Principled BSDF'];K=t.links.new;q=t.nodes.new('ShaderNodeTexCoord').outputs['Object']
    def noi(sc,det=5,ro=.6,di=0,st=None,rot=(0,0,0)):
        n=t.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=sc;n.inputs['Detail'].default_value=det;n.inputs['Roughness'].default_value=ro;n.inputs['Distortion'].default_value=di;v=q
        if st:p=t.nodes.new('ShaderNodeMapping');p.inputs['Scale'].default_value=st;p.inputs['Rotation'].default_value=rot;K(q,p.inputs[0]);v=p.outputs[0]
        K(v,n.inputs['Vector']);return n.outputs[0]
    def r(x,a,b_,c=0.,d=1.):
        n=t.nodes.new('ShaderNodeMapRange');n.interpolation_type='SMOOTHSTEP';K(x,n.inputs[0])
        for i,y in enumerate((a,b_,c,d)):n.inputs[i+1].default_value=y
        return n.outputs[0]
    def o(op,*a):
        n=t.nodes.new('ShaderNodeMath');n.operation=op
        for i,x in enumerate(a):
            if hasattr(x,'links'):K(x,n.inputs[i])
            else:n.inputs[i].default_value=x
        return n.outputs[0]
    def mix(f,a,b_):
        n=t.nodes.new('ShaderNodeMix');n.data_type='RGBA'
        for i,x in((0,f),(6,a),(7,b_)):
            if hasattr(x,'links'):K(x,n.inputs[i])
            else:n.inputs[i].default_value=(*x,1)
        return n.outputs[2]
    vo=t.nodes.new('ShaderNodeTexVoronoi');vo.feature='DISTANCE_TO_EDGE';vo.inputs['Scale'].default_value=430;ad=t.nodes.new('ShaderNodeVectorMath');ad.operation='MULTIPLY_ADD';wn=t.nodes.new('ShaderNodeTexNoise');wn.inputs['Scale'].default_value=300;K(q,wn.inputs['Vector']);K(wn.outputs[1],ad.inputs[0]);ad.inputs[1].default_value=(.0014,)*3;K(q,ad.inputs[2]);K(ad.outputs[0],vo.inputs['Vector'])
    grain=r(vo.outputs[0],.02,.30);sc=o('MAXIMUM',r(noi(22,3,.5,0,(1,46,1),(0,0,.5)),.655,.70),r(noi(15,3,.5,0,(1,60,1),(0,0,-1.05)),.665,.70));wipe=noi(9,4,.6,1.4,(1,3.4,1),(0,0,.3));fine=noi(1900,3,.7)
    dust=o('MULTIPLY',r(noi(6,7,.68),.34,.66,.15,.85),r(wipe,.40,.60,1.,.22));dust=o('MULTIPLY',dust,o('ADD',.45,o('MULTIPLY',r(fine,.40,.66),.9)));dust=o('MULTIPLY',dust,o('SUBTRACT',1.,o('MULTIPLY',sc,.8)))
    c=mix(r(grain,0,1),(.009,.009,.010),(.028,.0275,.028));c=mix(o('MULTIPLY',dust,.52),c,(.20,.185,.16));c=mix(o('MULTIPLY',sc,.35),c,(.09,.09,.09));K(c,b.inputs['Base Color'])
    K(o('ADD',o('ADD',.36,o('MULTIPLY',wipe,.18)),o('MULTIPLY',dust,.38)),b.inputs['Roughness']);b.inputs['Specular IOR Level'].default_value=.42
    bp=t.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=1.;bp.inputs['Distance'].default_value=.00045;K(o('SUBTRACT',grain,o('MULTIPLY',sc,.7)),bp.inputs['Height']);K(bp.outputs[0],b.inputs['Normal'])
dashboard()

bpy.context.view_layer.update();mp=P(D.objects.new('镜轴',None));col().objects.link(mp);mp.location=(0,-1.785,1.90);SH=V((0,-.19,-.19))
for n in('后视镜座','后视镜','镜面'):
    o=D.objects[n];M=Matrix.Translation(SH)@VI@o.matrix_world;o.animation_data_clear()
    if n=='后视镜座':o.parent=VAN;o.matrix_parent_inverse=Matrix();o.matrix_basis=M
    else:o.parent=mp;o.matrix_parent_inverse=Matrix();o.matrix_basis=Matrix.Translation(-mp.location)@M
for f in range(0,END):mp.rotation_euler=(rad(2.6)*ring(f,6.3,.30)-rad(2),rad(1.5)*ring(f,7.4,.24),rad(2.4)*ring(f,5.1,.34)+rad(3));mp.keyframe_insert('rotation_euler',frame=f)

CH=P(D.objects.new('挂件轴',None),mp);col().objects.link(CH);CH.location=(0,.052,-.092);CHL=.158;BRASS=mat('珠链',(.62,.5,.3),.3,1);RED=worn('红胶皮',(.42,.022,.012),.42,160,.15,edge=(.6,.2,.15));WOOD=worn('木柄',(.45,.27,.12),.55,120)
for i in range(43):lathe('链珠',[(0,-.0017),(.0012,-.0012),(.0017,0),(.0012,.0012),(0,.0017)],BRASS,(0,0,-.0036*i-.002),10,p=CH)
lathe('柄',[(0,0),(.0026,-.0005),(.0032,-.003),(.0030,-.040),(.0045,-.043),(0,-.043)],WOOD,(0,0,-CHL),18,p=CH)
lathe('皮碗',[(.0045,0),(.0062,-.001),(.0072,-.004),(.0125,-.008),(.0158,-.015),(.0168,-.019),(.0160,-.0195),(.0145,-.015),(.0110,-.009),(0,-.006)],RED,(0,0,-CHL-.040),32,p=CH)
for f in range(0,END):
    a,b=.022*math.sin(f/30*7.3),.016*math.sin(f/30*7.1+1)
    for h,k in HITS:
        t=(f-h)/30
        if t>=0:a+=.34*k*math.exp(-t/1.25)*math.sin(7.3*t);b+=.20*k*math.exp(-t/1.1)*math.sin(7.1*t+.3)
    CH.rotation_euler=(b,a,.5*math.sin(f*.031)+.6*ring(f,1.1,.9));CH.keyframe_insert('rotation_euler',frame=f)

CX,CY=.085,-1.675;CZ=dz(CX,CY)+.001;cup=P(D.objects.new('杯_根',None));col().objects.link(cup);cup.location=(CX,CY,CZ);cup.rotation_euler=(rad(.5),rad(-.4),0)
def tex(m,kind,**k):
    n=m.node_tree.nodes.new('ShaderNode'+kind)
    for a,v in k.items():n.inputs[a].default_value=v
    return n

PAPER=mat('杯纸湿',(.70,.66,.58),.55);t=PAPER.node_tree;b=t.nodes['Principled BSDF'];K=t.links.new
tc=t.nodes.new('ShaderNodeTexCoord');sp=t.nodes.new('ShaderNodeSeparateXYZ');K(tc.outputs['Object'],sp.inputs[0]);fb=tex(PAPER,'TexNoise',Scale=420,Detail=9,Roughness=.72,Distortion=1.2);K(tc.outputs['Object'],fb.inputs['Vector']);bl=tex(PAPER,'TexNoise',Scale=75,Detail=6,Roughness=.65);K(tc.outputs['Object'],bl.inputs['Vector'])
def rng(t,src,a,b,c,d):
    q=t.nodes.new('ShaderNodeMapRange');q.interpolation_type='SMOOTHSTEP';t.links.new(src,q.inputs[0])
    for i,x in enumerate((a,b,c,d)):q.inputs[i+1].default_value=x
    return q.outputs[0]
def mth(t,op,a,b):
    q=t.nodes.new('ShaderNodeMath');q.operation=op
    for i,x in enumerate((a,b)):
        if hasattr(x,'links'):t.links.new(x,q.inputs[i])
        else:q.inputs[i].default_value=x
    return q.outputs[0]
hz=mth(t,'ADD',sp.outputs[2],mth(t,'MULTIPLY',mth(t,'SUBTRACT',bl.outputs[0],.5),.010))
wetline=mth(t,'MULTIPLY',rng(t,hz,.0985,.1000,1,0),1.);lip=rng(t,hz,.1000,.1050,.05,.62);an=t.nodes.new('ShaderNodeMath');an.operation='ARCTAN2';K(sp.outputs[1],an.inputs[0]);K(sp.outputs[0],an.inputs[1])
side=mth(t,'MULTIPLY',rng(t,an.outputs[0],-2.2,-1.75,0,1),rng(t,an.outputs[0],-1.45,-1.0,1,0));drip=mth(t,'MULTIPLY',mth(t,'MULTIPLY',rng(t,mth(t,'ADD',an.outputs[0],mth(t,'MULTIPLY',mth(t,'SUBTRACT',bl.outputs[0],.5),.12)),1.86,1.89,0,1),rng(t,mth(t,'ADD',an.outputs[0],mth(t,'MULTIPLY',mth(t,'SUBTRACT',bl.outputs[0],.5),.10)),1.945,1.975,1,0)),rng(t,sp.outputs[2],.0820,.0832,0,.95))
lip2=mth(t,'MULTIPLY',rng(t,hz,.0985,.1035,0,.8),mth(t,'MULTIPLY',rng(t,an.outputs[0],1.45,1.8,0,1),rng(t,an.outputs[0],2.1,2.5,1,0)));drip=mth(t,'MAXIMUM',drip,lip2)
stain=mth(t,'MAXIMUM',drip,mth(t,'MAXIMUM',mth(t,'MULTIPLY',lip,mth(t,'ADD',side,.22)),mth(t,'MULTIPLY',side,rng(t,bl.outputs[0],.56,.60,0,.35))))
mx=t.nodes.new('ShaderNodeMix');mx.data_type='RGBA';K(stain,mx.inputs[0]);mx.inputs[6].default_value=(.70,.66,.58,1);mx.inputs[7].default_value=(.16,.075,.028,1)
m2=t.nodes.new('ShaderNodeMix');m2.data_type='RGBA';m2.blend_type='MULTIPLY';m2.inputs[0].default_value=.35;K(mx.outputs[2],m2.inputs[6]);K(rng(t,fb.outputs[0],.3,.7,.55,1.1),m2.inputs[7]);K(m2.outputs[2],b.inputs['Base Color']);K(rng(t,stain,0,.5,.58,.34),b.inputs['Roughness'])
bp=tex(PAPER,'Bump',Strength=.35,Distance=.00025);K(fb.outputs[0],bp.inputs['Height']);K(bp.outputs[0],b.inputs['Normal']);b.inputs['Subsurface Weight'].default_value=.25;b.inputs['Subsurface Radius'].default_value=(.004,.0025,.0015);b.inputs['Subsurface Scale'].default_value=1.
KRAFT=worn('杯套纸',(.27,.15,.07),.82,700,.12)
def bite(a,z):
    """render script"""
    u=(a+.62+pi)%(2*pi)-pi;w=max(0,min(1,(.17-abs(u)+.02*noise.noise(V((a*23,1,0))))/.055));return w*w*(3-2*w)*(1-.30*math.exp(-(u/.022)**2))*max(0,min(1,(z-.0975)/.005))
def squash(o,q=1.):
    """render script"""
    for v in o.data.vertices:
        x,y,z=v.co;a=math.atan2(y,x);k=max(0,z-.02)/.085;d=math.exp(-((a-2.3+pi)%(2*pi)-pi)**2/.10);g=1+k*(.012*math.cos(2*a+.6)+.004*math.cos(5*a))-.030*k*d*q;bt=bite(a,z)*q;fz=max(0,min(1,(z-.1025)/.002));rr=math.hypot(x,y);g+=bt*(.017 if rr<.0390 else -.020);fr_=.00016*noise.noise(V((a*55,z*900,3)))*fz+.00042*noise.noise(V((a*130,rr*2600,7)))*fz*min(1,bt*1.6);v.co=(x*g+fr_*x/max(rr,1e-6)*.7,y*g+fr_*y/max(rr,1e-6)*.7,z+(.0007*math.cos(2*a+1.1)-.0009*d)*max(0,(z-.09)/.015)-.0014*bt+fr_)
IN=[(.0385,.101),(.0389,.1018),(.0397,.1022),(.0405,.1027),(.0408,.1038),(.0405,.1049),(.0397,.1055),(.0389,.1053),(.0383,.1046),(.0380,.1035),(.0377,.1015)]
pc=lathe('纸杯',[(.0,.004),(.0265,.004),(.0275,.0),(.0285,.001)]+[(.0285+.01*i/24,.001+.1*i/24) for i in range(1,24)]+IN+[(.0377-.0098*i/20,.1015-.0945*i/20) for i in range(1,21)]+[(0,.0068)],PAPER,seg=900,p=cup);squash(pc)

hv=[];hf=[]
for i in range(46):
    a=-.62+RN.gauss(0,.10);r0=.0392+RN.uniform(-.0008,.0010);d=V((math.cos(a)*RN.uniform(-.6,1)+RN.gauss(0,.5),math.sin(a)*RN.uniform(-.6,1)+RN.gauss(0,.5),RN.uniform(.3,1.3))).normalized();ln_=RN.uniform(.0004,.0016);p0=V((r0*.998*math.cos(a),r0*.998*math.sin(a),.1036));w=.00003;c1=d.cross(V((0,0,1))).normalized()*w;k=len(hv);bend=V((RN.gauss(0,.3),RN.gauss(0,.3),-.4))*ln_
    for q_ in range(5):t_=q_/4;pq=p0+d*ln_*t_+bend*t_*t_;hv+=[pq-c1*(1-.7*t_),pq+c1*(1-.7*t_)]
    hf+=[(k+2*q_,k+2*q_+1,k+2*q_+3,k+2*q_+2) for q_ in range(4)]
P(mesh('纸毛',hv,hf,PAPER),cup)

sm_=mesh('杯缝',[((.02868+.01*k/24)*math.cos(a),(.02868+.01*k/24)*math.sin(a),.0015+.0985*k/24) for k in range(25) for a in(-2.05,-1.99,-1.93)],[(3*k+j,3*k+j+1,3*k+j+4,3*k+j+3) for k in range(24) for j in(0,1)],PAPER,True);P(sm_,cup);squash(sm_)

SL=[];SN=432
for z0,r0 in[(.026+.054*i/12,.0318+.0054*i/12) for i in range(13)]:
    SL+=[((r0+.00028*math.cos(54*2*pi*i/SN))*math.cos(2*pi*i/SN),(r0+.00028*math.cos(54*2*pi*i/SN))*math.sin(2*pi*i/SN),z0+.0006*math.sin(2*pi*i/SN+1)) for i in range(SN)]
sl=mesh('杯套',SL,[(j*SN+i,j*SN+(i+1)%SN,(j+1)*SN+(i+1)%SN,(j+1)*SN+i) for j in range(12) for i in range(SN)],KRAFT,True);P(sl,cup);squash(sl,.6);q=sl.modifiers.new('厚','SOLIDIFY');q.thickness=.0012;q.offset=1

LV=.1000;RI=.0376;NR,NA=72,144
def lv(r,a):
    return .0009*math.exp(-(RI-r)/.0011)
v=[(0,0,0)]+[(RI*(j/NR)**.92*math.cos(2*pi*i/NA),RI*(j/NR)**.92*math.sin(2*pi*i/NA),lv(RI*(j/NR)**.92,i)) for j in range(1,NR+1) for i in range(NA)]
f=[(0,1+i,1+(i+1)%NA) for i in range(NA)]+[(1+(j-1)*NA+i,1+j*NA+i,1+j*NA+(i+1)%NA,1+(j-1)*NA+(i+1)%NA) for j in range(1,NR) for i in range(NA)]
CM=mat('咖啡液',(.020,.0065,.0018),.02);b=CM.node_tree.nodes['Principled BSDF'].inputs;b['IOR'].default_value=1.345;b['Specular IOR Level'].default_value=.62
t=CM.node_tree;tc=t.nodes.new('ShaderNodeTexCoord');oil=tex(CM,'TexNoise',Scale=62,Detail=5,Roughness=.6,Distortion=2.2);K=t.links.new;K(tc.outputs['Object'],oil.inputs['Vector']);K(rng(t,oil.outputs[0],.50,.66,.012,.11),b['Roughness'])
mx=t.nodes.new('ShaderNodeMix');mx.data_type='RGBA';K(rng(t,oil.outputs[0],.52,.72,0,.6),mx.inputs[0]);mx.inputs[6].default_value=(.014,.0045,.0012,1);mx.inputs[7].default_value=(.060,.026,.009,1);K(mx.outputs[2],b['Base Color'])
def inner(a):d_=math.exp(-((a-2.3+pi)%(2*pi)-pi)**2/.10);return 1+.94*(.012*math.cos(2*a+.6)+.004*math.cos(5*a))-.0282*d_
v=[(x*inner(math.atan2(y,x)),y*inner(math.atan2(y,x)),z) for x,y,z in v]
cf=mesh('咖啡',v,f,CM,True);P(cf,cup);cf.location=(0,0,LV);cf.shape_key_add(name='B')
co=np.array(v)
def modes(q,dh):
    k=cf.shape_key_add(name=q);k.slider_min=-10;k.slider_max=10;k.value=0;c=co.copy();c[:,2]+=dh;k.data.foreach_set('co',c.astype(np.float32).ravel());return k
for q,ax in(('sx',0),('sy',1)):
    k=modes(q,.0011*np.sin(pi/2*co[:,ax]/RI))
    for fr in range(0,END):k.value=(.10*math.sin(fr/30*4.3+ax*1.4)+.05*math.sin(fr/30*2.9+ax*2.2))*(1+.5*math.sin(fr/30*.7+ax));k.keyframe_insert('value',frame=fr)
linear_keys(cf)
for fr in range(0,END):cup.location=(CX+.0006*ring(fr,9,.06),CY,CZ+.0016*abs(ring(fr,7,.07)));cup.keyframe_insert('location',frame=fr)

def ico(n,sub=2):
    b=bmesh.new();bmesh.ops.create_icosphere(b,subdivisions=sub,radius=1);r=[v.co.copy() for v in b.verts],[tuple(v.index for v in q.verts) for q in b.faces];b.free();return r
IV,IF=ico(0);BV=[];BF=[]
for a0,n in((1.1,9),(1.9,5),(2.9,11),(-.6,6),(-2.6,4)):
    for i in range(n):
        r=RN.uniform(.00035,.0011);a=a0+RN.gauss(0,.13);d=RI-r*.7-abs(RN.gauss(0,.0011));k=len(BV);BV+=[(d*math.cos(a)+c.x*r,d*math.sin(a)+c.y*r,.0004+c.z*r*.8) for c in IV];BF+=[tuple(i_+k for i_ in q) for q in IF]
BM=mat('泡膜',(.9,.75,.55),.03);b=BM.node_tree.nodes['Principled BSDF'].inputs;b['Alpha'].default_value=.22;b['Specular IOR Level'].default_value=1.;bb=mesh('气泡',BV,BF,BM,True);P(bb,cf)

def flat(L_,n,m,h=.35):
    v=[];f=[]
    for x,y,r in L_:
        z=dz(x,y);k=len(v);e=RN.uniform(.8,1.25);v+=[(x+c.x*r*e,y+c.y*r/e,z+max(-.0002,c.z*r*h)) for c in IV];f+=[tuple(i+k for i in q) for q in IF]
    return P(mesh(n,v,f,m,True))
flat([(CX+dx,CY+dy,r) for dx,dy,r in((-.052,.012,.0032),(-.060,.020,.0016),(-.047,.026,.0011),(.050,.030,.0024),(.057,.024,.0010),(.012,.055,.0019),(-.070,.004,.0008))],'洒出来的咖啡',CM)
RS=mat('干咖啡印',(.05,.022,.008),.35);RS.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value=.55
for x0,y0,r0,g0,g1 in((-.005,-1.705,.0277,.3,5.1),(.012,-1.692,.0279,2.2,4.4)):
    n=90;v=[];f=[]
    for i in range(n+1):
        a=g0+(g1-g0)*i/n;w_=.0005+.0006*abs(noise.noise(V((a*3,x0*50,0))))
        for r in(r0-w_,r0+w_):x,y=x0+r*math.cos(a),y0+r*math.sin(a);v.append((x,y,dz(x,y)+.0004))
    P(mesh('杯底印',v,[(2*i,2*i+1,2*i+3,2*i+2) for i in range(n)],RS))
CR=worn('饼干渣',(.36,.22,.10),.9,900,.3);GR=mat('灰粒',(.42,.40,.36),.9);cl=[[],[]]
for i in range(260):
    x,y=RN.uniform(-.24,.22),RN.uniform(-1.80,-1.60)
    if math.hypot(x-CX,y-CY)<.034:continue
    q=i%6==0;cl[0 if q else 1].append((x,y,RN.uniform(.0006,.0017) if q else RN.uniform(.00015,.0005)))
flat(cl[0],'渣',CR,.7);flat(cl[1],'灰',GR,.8)
lathe('杯盖',[(0,.011),(.030,.011),(.0325,.0116),(.0332,.014),(.0345,.0148),(.036,.0143),(.0370,.010),(.0378,.006),(.0395,.0050),(.0415,.0046),(.0422,.0028),(.0420,0),(.0410,0),(.0408,.0026),(.0370,.0035),(.035,.012),(0,.0095)],worn('杯盖塑料',(.022,.020,.019),.34,300,.2),(-.062,-1.672,dz(-.062,-1.672)+.001),128,(rad(2),0,0))

sm=D.materials.new('咖啡热气');sm.use_nodes=True;t=sm.node_tree;t.nodes.clear();N=t.nodes.new;K=t.links.new;ot=N('ShaderNodeOutputMaterial');pv=N('ShaderNodeVolumeScatter');pv.inputs['Anisotropy'].default_value=.45;pv.inputs['Color'].default_value=(.95,.97,1,1);K(pv.outputs[0],ot.inputs['Volume'])
tc=N('ShaderNodeTexCoord');mp_=N('ShaderNodeMapping');K(tc.outputs['Object'],mp_.inputs[0]);nz=N('ShaderNodeTexNoise');nz.noise_dimensions='4D';nz.inputs['Scale'].default_value=1.;nz.inputs['Detail'].default_value=3;nz.inputs['Distortion'].default_value=.9;K(mp_.outputs[0],nz.inputs['Vector'])
mp_.inputs['Scale'].default_value=(46,46,14)
for fr in(1,451):
    mp_.inputs['Location'].default_value=(.4*fr/450,0,-14*.055*fr/30);mp_.inputs['Location'].keyframe_insert('default_value',frame=fr);nz.inputs['W'].default_value=fr/30*.35;nz.inputs['W'].keyframe_insert('default_value',frame=fr)
sp=N('ShaderNodeSeparateXYZ');K(tc.outputs['Object'],sp.inputs[0]);ln=N('ShaderNodeCombineXYZ');K(sp.outputs[0],ln.inputs[0]);K(sp.outputs[1],ln.inputs[1]);le=N('ShaderNodeVectorMath');le.operation='LENGTH';K(ln.outputs[0],le.inputs[0])
def mr(src,a,b,c,d):
    q=N('ShaderNodeMapRange');q.interpolation_type='SMOOTHSTEP';K(src,q.inputs[0]);[setattr(q.inputs[i+1],'default_value',x) for i,x in enumerate((a,b,c,d))];return q.outputs[0]
def mul(a,b):
    q=N('ShaderNodeMath');q.operation='MULTIPLY';K(a,q.inputs[0])
    if isinstance(b,(int,float)):q.inputs[1].default_value=b
    else:K(b,q.inputs[1])
    return q.outputs[0]
K(mul(mul(mul(mr(nz.outputs[0],.52,.70,0,1),mr(le.outputs['Value'],.008,.036,1,0)),mr(sp.outputs[2],.03,.15,1,0)),42),pv.inputs['Density'])
bx=mesh('热气',[(x,y,z) for z in(.001,.155) for x,y in((-.036,-.036),(.036,-.036),(.036,.036),(-.036,.036))],[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],sm);P(bx,cup);bx.location=(0,0,.1025);bx.visible_shadow=False

def hop(o,k,sp=0.,sd=0):
    l0=o.location.copy();r0=o.rotation_euler.copy();x=0.
    for fr in range(0,END):
        for h,a in HITS:
            if abs(fr-h)<.5:x+=a*sp
        o.location=l0+V((0,0,k*abs(ring(fr,4.4,.12))));o.rotation_euler=(r0.x,r0.y,r0.z+x+rad(4)*ring(fr,5+sd,.1));o.keyframe_insert('location',frame=fr);o.keyframe_insert('rotation_euler',frame=fr)
pen=P(D.objects.new('笔_根',None));col().objects.link(pen);pen.location=(-.02,-1.735,dz(-.02,-1.735)+.0045);pen.rotation_euler=(0,0,rad(24))
lathe('笔杆',[(0,-.066),(.0008,-.066),(.0032,-.054),(.0042,-.050),(.0042,.045),(.0038,.046),(.0038,.060),(.0015,.061),(.0015,.068),(0,.068)],mat('笔蓝',(.02,.05,.22),.25),rot=(0,pi/2,0),seg=20,p=pen);box('笔夹',(.045,0,.0055),(.034,.003,.0012),STEEL,.0004,p=pen);hop(pen,.007,.05)

g=glass.Windshield(VAN,1004);g.base([(1,.46),(OFF,.46),(75,.28),(361,.27)]);g.breathe((.40,1.70),[34,112,226],r=.30,amount=.55,hold=16,fall=50);g.breathe((-.45,1.72),[153,268],r=.26,amount=.45,hold=16,fall=50)
g.clear((.16,1.70),OFF,95,.20);g.clear((-.03,1.675),175,262,.24);g.drops(46);g.build(2560)

c=cam([(1,(.055,-1.215,1.608)),(84,(.046,-1.300,1.644)),(136,(.034,-1.338,1.650)),(188,(-.262,-1.055,1.535)),(222,(-.266,-1.062,1.532)),(245,(-.252,-1.035,1.662)),(316,(-.243,-1.085,1.672)),(349,(-.262,-1.075,1.550)),(361,(-.266,-1.085,1.546))],
      [(1,(.092,-1.700,1.556)),(84,(.090,-1.690,1.533)),(136,(.087,-1.690,1.535)),(188,(-.330,-1.500,1.395)),(222,(-.330,-1.500,1.397)),(245,(-.165,-1.985,1.637)),(316,(-.186,-2.000,1.650)),(349,(-.326,-1.500,1.386)),(361,(-.324,-1.500,1.380))],
      65,roll=[(1,0),(100,-.8),(150,.4),(222,-.6),(316,0),(361,-.4)],shake=.22,parent=VAN,
      focus=[(1,.440),(84,.384),(136,.350),(188,.482),(220,.478),(239,.382),(316,.336),(347,.462),(361,.450)],fstop=8)
d=c.data.dof;d.aperture_ratio=1.33
for f in range(0,362,2):d.aperture_fstop=_ip([(1,6.3),(78,10.),(136,10.),(188,8.),(222,8.),(245,9.5),(316,9.5),(349,8.),(361,8.)],f);d.keyframe_insert('aperture_fstop',frame=f)
for h,a in SLAP:T.shake_camera(c,h,.0008*a,8,seed=4)
bpy.context.view_layer.update();street.night(key='dash',mist=0)

for o in D.objects:
    if o.type=='LIGHT' and o.name.startswith('灯_'):o.data.energy*=0. if '天光' in o.name else .10
def lamp(n,p,w,h,e,c,to):
    o=light(n,'AREA',p,e,c,w,to,parent=VAN);o.data.shape='RECTANGLE';o.data.size=w;o.data.size_y=h;o.visible_camera=False;return o
key=lamp('厢灯主光',(.60,-1.855,1.700),.13,.10,.62,(.84,.92,1),(CX,CY,1.50))
nr=lamp('霓虹侧逆光',(-.66,-1.80,1.690),.05,.14,.20,(1,.07,.035),(-.05,-1.60,1.45))
def glint(n,p,w,h,e,c,to,seed):
    """render script"""
    o=mesh(n,[(-w/2,-h/2,0),(w/2,-h/2,0),(w/2,h/2,0),(-w/2,h/2,0)],[(0,1,2,3)]);P(o);o.location=p;o.rotation_euler=(V(to)-V(p)).to_track_quat('Z','Y').to_euler();m=D.materials.new(n);m.use_nodes=True;t=m.node_tree;t.nodes.clear();K=t.links.new
    q=t.nodes.new('ShaderNodeSeparateXYZ');K(t.nodes.new('ShaderNodeTexCoord').outputs['Object'],q.inputs[0]);nz=t.nodes.new('ShaderNodeTexNoise');nz.noise_dimensions='4D';nz.inputs['Scale'].default_value=75;nz.inputs['Detail'].default_value=3;K(t.nodes['Texture Coordinate'].outputs['Object'],nz.inputs['Vector'])
    for f_ in(1,361):nz.inputs['W'].default_value=seed+f_/30*.10;nz.inputs['W'].keyframe_insert('default_value',frame=f_)
    ga=lambda x,k:mth(t,'POWER',2.71828,mth(t,'MULTIPLY',mth(t,'MULTIPLY',x,x),-1/(k*k)))
    a=mth(t,'MULTIPLY',mth(t,'MULTIPLY',ga(mth(t,'ADD',q.outputs[0],mth(t,'MULTIPLY',mth(t,'SUBTRACT',nz.outputs[0],.5),w*.35)),w*.20),ga(q.outputs[1],h*.27)),rng(t,nz.outputs[0],.34,.60,.18,1.25));em=t.nodes.new('ShaderNodeEmission');em.inputs[0].default_value=(*c,1);K(mth(t,'MULTIPLY',a,e),em.inputs[1]);tr=t.nodes.new('ShaderNodeBsdfTransparent');ad=t.nodes.new('ShaderNodeAddShader');K(em.outputs[0],ad.inputs[0]);K(tr.outputs[0],ad.inputs[1]);ou=t.nodes.new('ShaderNodeOutputMaterial');K(ad.outputs[0],ou.inputs[0])
    o.data.materials.append(m);o.visible_camera=False;o.visible_diffuse=False;o.visible_shadow=False;o.visible_transmission=False;o.visible_volume_scatter=False;return o
gs=glint('液面反光',(.116,-1.930,1.632),.026,.092,13.,(.92,.96,1),(CX,CY,1.538),3.)
move(gs,[(0,(.128,-1.930,1.628)),(361,(.098,-1.930,1.637))])
glint('液面红影',(.158,-1.930,1.622),.016,.060,3.2,(1,.05,.02),(CX,CY,1.538),9.)
for n_,p_,sz,e_,c_ in(('雾上红',(-.42,-2.35,1.62),.10,.55,(1,.06,.03)),('雾上冷',(.52,-2.40,1.66),.14,.60,(.82,.92,1)),('雾上绿',(-.12,-2.36,1.56),.05,.10,(.08,1,.40))):lamp(n_,p_,sz,sz,e_,c_,(p_[0]*.9,-1.9,1.62))
km=lamp('话筒勾边',(-.02,-1.80,1.745),.05,.07,.10,(.86,.93,1),(-.30,-1.48,1.50))
rim=lamp('轮廓光',(.05,-1.70,1.93),1.1,.06,.36,(1,.72,.45),(.05,-1.50,1.40))
def flick(o,e0,seed,a,b,dip):
    r2=random.Random(seed);k=[(1,e0)];f=r2.randint(30,60)
    while f<END:k+=[(f,e0),(f+1,e0*r2.uniform(dip,dip+.25)),(f+3,e0*1.06),(f+5,e0*.72),(f+7,e0)];f+=r2.randint(a,b)
    energy(o,k)
for o in D.objects:
    if o.name in('SPR_A_LAMP','SPR_B_LAMP'):o.data.energy*=.21
flick(nr,.20,5,70,140,.4)

rd.HOLD=Matrix.Translation((-.292,-1.425,1.685))@Euler((-.20,-.10,-.42)).to_matrix().to_4x4()
HX,HY=rd.HANG.translation.x,rd.HANG.translation.y;HO=tuple(rd.HOLD.translation)
MP=[(215,(HX,HY,1.366)),(218,(HX,HY-.001,1.3645)),(220,(HX,HY+.004,1.374)),(LIFT,(HX+.001,HY+.018,1.393)),(226,(HX+.003,HY+.066,1.478)),(231,(HX-.002,HY+.098,1.612)),(236,(HX-.008,HY+.108,1.688)),(240,(HO[0]-.002,HO[1]+.002,HO[2]+.007)),(247,HO)]
MR=[(215,(0,0,0)),(218,(.03,0,0)),(LIFT,(-.22,.10,-.06)),(228,(-.42,.16,-.24)),(236,(-.27,-.05,-.46)),(247,(-.20,-.10,-.42))]

DP=[(314,HO),(321,(HO[0]+.001,HO[1]+.001,HO[2]-.014)),(338,(HX+.003,HY+.046,1.432)),(344,(HX+.001,HY+.017,1.394)),(347,(HX,HY+.004,1.378)),(HOOK,(HX,HY,1.366))]
DR=[(314,(-.20,-.10,-.42)),(322,(-.24,-.07,-.36)),(338,(-.22,.05,-.10)),(346,(-.08,.04,-.02)),(HOOK,(0,.028,0))]
def micM(f):
    if f<=247:P_,R_=MP,MR
    else:P_,R_=DP,DR
    p=V(_ip(P_,f));r=V(_ip(R_,f));k=max(0,min(1,(f-231)/16))*max(0,min(1,(344-f)/28));k=k*k*(3-2*k);h=rd.held(f)
    q=h.to_euler();p+=(h.translation-rd.HOLD.translation)*k;r+=(V(q)-V((-.20,-.10,-.42)))*k
    if f>=HOOK:t=(f-HOOK)/30;r.y=.028*math.exp(-t/.35)*math.cos(2*pi*2.6*t);p.z+=.0006*math.exp(-t/.05)*math.sin(2*pi*9*t)
    return Matrix.Translation(p)@Euler(tuple(r)).to_matrix().to_4x4()
rd.pose(micM,1,360,kick=LIFT,quake=ring);rd.tx(TXF)
for q in T._fc(rd.lamp.data):
    for k in q.keyframe_points:k.co.y*=.55
for q in T._fc(D.objects['话筒灯罩'].data.materials[0].node_tree):
    for k in q.keyframe_points:k.co.y*=.45
for f_,k_ in((KEYUP-1,1),(KEYUP,0)):
    rd.q.default_value=26*.45*k_;rd.q.keyframe_insert('default_value',frame=f_);rd.lamp.data.energy=.045*.55*k_;rd.lamp.data.keyframe_insert('energy',frame=f_)
    rd.txo.hide_render=not k_;rd.txo.keyframe_insert('hide_render',frame=f_);rd.rxo.hide_render=bool(k_);rd.rxo.keyframe_insert('hide_render',frame=f_)
for f_,x_ in((KEYUP-3,.0302),(KEYUP,.0325)):rd.ptt.location.x=x_;rd.ptt.keyframe_insert('location',frame=f_)
rd.lcd.default_value=.32;rd.glow.data.energy*=.30

look.wear(.6,only={m.name for c_ in('VAN_CAB','VAN_SEATS') for o in D.collections[c_].all_objects if o.type=='MESH' for m in o.data.materials if m and m.name!='仪表台塑料' and '玻璃' not in m.name})
T.speak('Priya','Tom，这是绑架，就在我们眼前。',en="Tom. That's a kidnapping, right in front of us.",start=fnum(1.2),dur=94)
T.speak('Haggerty','我看见了。',en='I can see that.',start=fnum(5.0),dur=54)
T.speak('Priya','这一次必须得上报！',en='This one we have to call in!',start=fnum(7.6),dur=66)
T.finish(c)
