
import bpy,math,random,sys
from mathutils import Vector,Matrix,noise
from math import pi,sin,cos,atan2,exp
OUT=sys.argv[sys.argv.index('--')+1];D=bpy.data
for o in list(D.objects):D.objects.remove(o)
C=D.collections.new('moka');bpy.context.scene.collection.children.link(C);random.seed(7)
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(max(0,min(1,(x-a)/(b-a))))
nz=lambda x,y=0,z=0:noise.noise((x,y,z))
def empty(n,loc=(0,0,0),p=None):
    e=D.objects.new(n,None);C.objects.link(e);e.location=loc;e.parent=p;e.empty_display_size=.02;return e
def mesh(n,V,F,m,p=None,loc=(0,0,0),edge=None,smooth=True):
    me=D.meshes.new(n);me.from_pydata(V,[],F);me.validate();me.materials.append(m);me.polygons.foreach_set('use_smooth',[smooth]*len(me.polygons))
    if edge is not None:a=me.attributes.new('磨',"FLOAT",'POINT');a.data.foreach_set('value',edge)
    o=D.objects.new(n,me);C.objects.link(o);o.location=loc;o.parent=p;return o

class T:
    def __init__(s,n):s.m=D.materials.new(n);s.m.use_nodes=True;s.nt=s.m.node_tree;s.nt.nodes.clear();s.o=s.n('OutputMaterial');s.b=s.n('BsdfPrincipled');s.l(s.b.outputs[0],s.o.inputs[0])
    def l(s,a,b):s.nt.links.new(a,b)
    def n(s,t,*ins,**k):
        x=s.nt.nodes.new('ShaderNode'+t)
        for a,v in k.items():setattr(x,a,v)
        for i,v in enumerate(ins):
            if v is None:continue
            if hasattr(v,'is_output'):s.l(v,x.inputs[i])
            else:x.inputs[i].default_value=v
        return x
    def f(s,op,*a,c=False):return s.n('Math',*a,operation=op,use_clamp=c).outputs[0]
    def r(s,x,a,b,c=0.,d=1.):return s.n('MapRange',x,a,b,c,d,interpolation_type='SMOOTHSTEP').outputs[0]
    def noise(s,v,sc,det=5,ro=.6,dis=0.):
        x=s.n('TexNoise',v);x.inputs['Scale'].default_value=sc;x.inputs['Detail'].default_value=det;x.inputs['Roughness'].default_value=ro;x.inputs['Distortion'].default_value=dis;return x.outputs[0]
    def mix(s,f,a,b):
        q=lambda c:(*c,1) if isinstance(c,tuple) and len(c)==3 else c
        return s.n('Mix',f,None,None,None,None,None,q(a),q(b),data_type='RGBA').outputs[2]
    def set(s,**k):
        for a,v in k.items():
            i=s.b.inputs[a.replace('_',' ')]
            if hasattr(v,'is_output'):s.l(v,i)
            else:i.default_value=v
    def scale(s,v,sc):return s.n('Mapping',v,(0,0,0),(0,0,0),sc).outputs[0]
def alu(name,z0,soot,coffee,lime):
    """render script"""
    t=T(name);P=t.n('VectorMath',t.n('TexCoord').outputs['Object'],(0,0,z0),operation='ADD').outputs[0];sp=t.n('SeparateXYZ',P).outputs;z=sp[2]
    ang=t.f('ARCTAN2',sp[1],sp[0]);pol=t.n('CombineXYZ',t.f('MULTIPLY',ang,.045),0.,z).outputs[0]
    big=t.noise(P,38,5,.62,.5);mid=t.noise(P,140,5,.7,.8);fine=t.noise(P,950,3,.7);scr=t.noise(t.scale(pol,(90,1,900)),1,4,.65,.3);scv=t.noise(t.scale(pol,(1500,1,60)),1,3,.6,.6)
    e=t.n('Attribute',attribute_name='磨').outputs['Fac'];e=t.f('MULTIPLY',e,t.r(big,.34,.58,.35,1.))
    pit=t.f('MULTIPLY',t.r(mid,.55,.70),t.r(big,.40,.62))
    col=t.mix(t.r(big,.3,.7),(.50,.495,.485),(.66,.655,.64));col=t.mix(t.f('MULTIPLY',pit,.72),col,(.15,.145,.14));col=t.mix(t.f('MULTIPLY',e,.85),col,(.86,.85,.83))
    ro=t.f('ADD',t.f('MULTIPLY',big,.26),.27);ro=t.f('ADD',ro,t.f('MULTIPLY',t.f('SUBTRACT',scr,.5),.22));ro=t.f('ADD',ro,t.f('MULTIPLY',pit,.25));ro=t.f('SUBTRACT',ro,t.f('MULTIPLY',e,.20));met=1.

    dr=t.noise(t.scale(pol,(330,1,24)),1,4,.6,.4);L=t.f('MULTIPLY',t.f('MULTIPLY',t.r(dr,.52,.68),t.r(z,.030,.066)),t.f('MULTIPLY',t.r(z,.082,.070),t.r(mid,.30,.55,.3,1.)));L=t.f('MULTIPLY',L,lime)
    col=t.mix(t.f('MULTIPLY',L,.75),col,(.60,.585,.54));ro=t.f('ADD',ro,t.f('MULTIPLY',L,.35))

    dc=t.noise(t.scale(pol,(210,1,9)),1,4,.6,.25);front=t.r(t.f('ABSOLUTE',ang),2.5,.10);th=t.f('SUBTRACT',.70,t.f('MULTIPLY',front,.17));w=t.f('SUBTRACT',t.f('ADD',dc,t.f('MULTIPLY',t.f('SUBTRACT',mid,.5),.10)),th)
    body=t.r(w,.0,.022);rim=t.f('MULTIPLY',body,t.r(w,.055,.012));reach=t.r(z,.012,.055);K=t.f('MULTIPLY',t.f('MULTIPLY',body,reach),coffee);KR=t.f('MULTIPLY',t.f('MULTIPLY',rim,reach),coffee)
    pool=t.f('MULTIPLY',t.f('MULTIPLY',t.r(z,.080,.0765),t.r(z,.066,.072)),t.f('MULTIPLY',t.r(mid,.42,.56),coffee));K=t.f('MAXIMUM',K,pool)
    col=t.mix(t.f('MULTIPLY',K,.62),col,(.115,.052,.018));col=t.mix(t.f('MULTIPLY',KR,.85),col,(.022,.009,.004));met=t.f('SUBTRACT',1.,t.f('MULTIPLY',K,.85));ro=t.f('ADD',ro,t.f('MULTIPLY',K,.10))

    hz=t.f('ADD',z,t.f('MULTIPLY',t.f('SUBTRACT',big,.5),.040));hz=t.f('ADD',hz,t.f('MULTIPLY',t.f('SUBTRACT',mid,.5),.014));bl=t.f('MULTIPLY',t.r(hz,.020,.004),soot);ye=t.f('MULTIPLY',t.f('MULTIPLY',t.r(hz,.040,.018),.5),soot)
    col=t.mix(ye,col,(.36,.235,.10));col=t.mix(t.f('MULTIPLY',bl,.93),col,(.012,.011,.010));met=t.f('MULTIPLY',met,t.f('SUBTRACT',1.,t.f('MULTIPLY',bl,.9)));ro=t.f('ADD',ro,t.f('MULTIPLY',bl,.34))
    ro=t.f('MINIMUM',t.f('MAXIMUM',ro,.12),.95)
    h=t.f('ADD',t.f('MULTIPLY',fine,.30),t.f('MULTIPLY',mid,.55));h=t.f('SUBTRACT',h,t.f('MULTIPLY',pit,.6));h=t.f('ADD',h,t.f('MULTIPLY',KR,.7));h=t.f('ADD',h,t.f('MULTIPLY',L,.5));h=t.f('ADD',h,t.f('MULTIPLY',t.r(scv,.62,.70),-.35))
    bp=t.n('Bump');bp.inputs['Strength'].default_value=.55;bp.inputs['Distance'].default_value=.00032;t.l(h,bp.inputs['Height']);bv=t.n('Bevel');bv.samples=4;bv.inputs[0].default_value=.0009;t.l(bv.outputs[0],bp.inputs['Normal'])
    t.set(Base_Color=col,Roughness=ro,Metallic=met,Normal=bp.outputs[0]);return t.m
A_=[alu('铝_下座',0,1.,1.,1.),alu('铝_上身',0,.0,1.,.4),alu('铝_盖',.1485,0,.7,.2)]
def bake(name,burn):
    """render script"""
    t=T(name);P=t.n('TexCoord').outputs['Object'];z=t.n('SeparateXYZ',P).outputs[2];big=t.noise(P,60,4,.6,.4);mid=t.noise(P,320,5,.65);fine=t.noise(P,1400,2,.6)
    b=t.r(t.f('ADD',z,t.f('MULTIPLY',t.f('SUBTRACT',big,.5),.035)),.098,.066) if burn else t.f('MULTIPLY',t.r(big,.5,.75),.12)
    vo=t.n('TexVoronoi',t.n('VectorMath',P,t.n('VectorMath',t.n('TexNoise',P,None,240.).outputs[1],(.004,)*3,operation='MULTIPLY').outputs[0],operation='ADD').outputs[0],feature='DISTANCE_TO_EDGE');vo.inputs['Scale'].default_value=210
    cr=t.f('MULTIPLY',t.r(vo.outputs[0],.07,.015),b);col=t.mix(t.r(mid,.35,.7),(.012,.009,.008),(.030,.018,.012));col=t.mix(t.f('MULTIPLY',b,t.r(mid,.32,.62,.25,.95)),col,(.135,.112,.092));col=t.mix(t.f('MULTIPLY',cr,.95),col,(.004,.003,.003))
    ro=t.f('ADD',t.f('MULTIPLY',big,.28),.20);ro=t.f('ADD',ro,t.f('MULTIPLY',b,.42));ro=t.f('ADD',ro,t.f('MULTIPLY',t.f('SUBTRACT',mid,.5),.25))
    h=t.f('SUBTRACT',t.f('ADD',t.f('MULTIPLY',mid,t.f('MULTIPLY_ADD',b,.9,.12)),t.f('MULTIPLY',fine,.12)),t.f('MULTIPLY',cr,1.3));bp=t.n('Bump');bp.inputs['Strength'].default_value=.7;bp.inputs['Distance'].default_value=.0006;t.l(h,bp.inputs['Height'])
    t.set(Base_Color=col,Roughness=ro,Normal=bp.outputs[0],Specular_IOR_Level=.55);return t.m
BK=bake('胶木把',True);BN=bake('胶木钮',False)
def simple(n,c,ro,met,dirt=.5,bump=.4):
    t=T(n);P=t.n('TexCoord').outputs['Object'];a=t.noise(P,220,5,.65,.5);t.set(Base_Color=t.mix(t.f('MULTIPLY',t.r(a,.46,.64),dirt),c,tuple(x*.10 for x in c)),Roughness=t.f('MULTIPLY_ADD',a,.4,ro-.2),Metallic=met)
    bp=t.n('Bump');bp.inputs['Strength'].default_value=bump;bp.inputs['Distance'].default_value=.0003;t.l(a,bp.inputs['Height']);t.l(bp.outputs[0],t.b.inputs['Normal']);return t.m
BR=simple('黄铜阀',(.62,.40,.15),.36,1.);ST=simple('铆钉钢',(.50,.48,.46),.38,1.,.7)

NA=128
def octr(a,rnd):
    d=((a+pi/8)%(pi/4))-pi/8;k=cos(pi/8)/cos(d);k=min(k,.994-.10*(abs(abs(d)-pi/8))**2*0+0) if rnd<.5 else k;return k*(1-rnd)+rnd*(.962) if True else 1
def edgev(a):d=abs(((a+pi/8)%(pi/4))-pi/8);return exp(-((pi/8-d)/.050)**2)
def body(n,prof,m,p=None,loc=(0,0,0),spout=False,seed=0,caps=(True,True)):
    """render script"""
    V=[];E=[];F=[]
    for r,z,rd,eb in prof:
        for i in range(NA):
            a=2*pi*(i+.5)/NA;R=r*octr(a,rd);R*=1+.0045*nz(cos(a)*1.4+seed,sin(a)*1.4,z*18)+.0016*nz(cos(a)*6+seed,sin(a)*6,z*130);x,y=R*cos(a),R*sin(a);zz=z+.0005*nz(cos(a)*1.2,sin(a)*1.2,seed+3)*(z>.004)
            if spout and z>.098:
                b=atan2(y,x);g=ss(.098,.150,z)**1.4
                if abs(b)<.62:k=(1-abs(b)/.62)**1.5*g;x+=.0185*k;y*=1-.50*k
            V.append((x,y,zz));E.append(max(eb,edgev(a)*(1-rd)))
    for j in range(len(prof)-1):
        for i in range(NA):k=(i+1)%NA;F.append((j*NA+i,j*NA+k,(j+1)*NA+k,(j+1)*NA+i))
    if caps[0]:F.append(tuple(range(NA-1,-1,-1)))
    if caps[1]:F.append(tuple((len(prof)-1)*NA+i for i in range(NA)))
    return mesh(n,V,F,m,p,loc,E)
def lin(a,b,n,**k):return [tuple(a[i]+(b[i]-a[i])*t/n for i in range(4)) for t in range(n)]
POT=empty('moka_壶')
body('壶下座',[(.0360,.0012,.6,0),(.0420,.0002,.35,.1),(.0452,.0010,.12,.6),(.0466,.0032,.02,.4),*lin((.0467,.006,.0,0),(.0402,.0585,.0,0),18),(.0398,.0605,.02,.5),(.0388,.0622,.25,.5),(.0378,.0632,.8,.2),(.0372,.0640,1,0),(.0372,.0700,1,0)],A_[0],POT,seed=1)

def ring(n,pr,m,p,loc=(0,0,0),k=96,wob=0.):
    V=[(r*cos(2*pi*i/k)*(1+wob*nz(cos(2*pi*i/k)*3,sin(2*pi*i/k)*3,z*200)),r*sin(2*pi*i/k)*(1+wob*nz(cos(2*pi*i/k)*3,sin(2*pi*i/k)*3,z*200)),z) for r,z in pr for i in range(k)];F=[(j*k+i,j*k+(i+1)%k,(j+1)*k+(i+1)%k,(j+1)*k+i) for j in range(len(pr)-1) for i in range(k)]
    return mesh(n,V,F,m,p,loc,[.35]*len(V))
ring('螺纹',[(.0372,.0640),(.0381,.0646),(.0372,.0652),(.0381,.0658),(.0372,.0664),(.0381,.0670),(.0372,.0676)],A_[0],POT)
ring('胶圈',[(.0360,.0674),(.0384,.0675),(.0389,.0682),(.0384,.0690),(.0360,.0691)],simple('旧胶圈',(.42,.36,.27),.7,0,.8),POT,wob=.01)
body('壶上身',[(.0355,.0690,1,0),(.0396,.0691,1,.4),(.0403,.0698,1,.7),(.0403,.0742,1,.4),(.0397,.0752,1,.6),(.0378,.0760,.7,.1),(.0366,.0775,.35,0),(.0362,.0800,.08,0),*lin((.0363,.082,0,0),(.0458,.1435,0,0),18),(.0466,.1452,0,.6),(.0474,.1466,0,.9),(.0474,.1480,0,1.),(.0466,.1486,0,.8),(.0448,.1484,0,.3),(.0440,.1440,0,0),*lin((.0438,.142,0,0),(.0352,.086,.2,0),6),(.030,.084,1,0)],A_[1],POT,spout=True,seed=5)
ring('芯柱',[(.0085,.083),(.0070,.118),(.0066,.1195),(.0040,.1200),(.0040,.112)],A_[1],POT,k=24)
ring('壶里的咖啡',[(.0385,.1080),(.0001,.1080)],simple('黑咖啡',(.012,.005,.002),.22,0,.2,.05),POT)

LID=empty('moka_盖',(-.044,0,.1485),POT)
body('盖',[(.0452,-.0006,.0,.2),(.0477,.0000,0,.8),(.0478,.0014,0,1.),(.0468,.0022,0,.5),(.0440,.0034,0,0),(.0330,.0082,.03,0),(.0210,.0126,.15,0),(.0135,.0150,.5,.1),(.0105,.0157,.9,.5),(.0100,.0164,1,.6),(.0060,.0168,1,.3)],A_[2],LID,loc=(.044,0,0),spout=False,seed=9)
def octk(n,pr,m,p,loc,rot=0.):
    k=48;V=[(r*(cos(pi/8)/cos(((2*pi*i/k+pi/8)%(pi/4))-pi/8)*.75+.25*.97)*cos(2*pi*i/k+rot),r*(cos(pi/8)/cos(((2*pi*i/k+pi/8)%(pi/4))-pi/8)*.75+.25*.97)*sin(2*pi*i/k+rot),z) for r,z in pr for i in range(k)];F=[(j*k+i,j*k+(i+1)%k,(j+1)*k+(i+1)%k,(j+1)*k+i) for j in range(len(pr)-1) for i in range(k)]+[tuple((len(pr)-1)*k+i for i in range(k))]
    return mesh(n,V,F,m,p,loc)
kn=octk('盖钮',[(.0050,0),(.0056,.0006),(.0050,.0040),(.0052,.0065),(.0078,.0125),(.0088,.0165),(.0087,.0182),(.0074,.0197),(.0050,.0203),(.0020,.0204)],BN,LID,(.044,0,.0163),.2);kn.rotation_euler=(.05,-.03,.4)
octk('盖钮螺钉',[(.0022,0),(.0022,.0008),(.0014,.0011)],ST,kn,(0,0,.0200))

def cyl(n,a,b,r,m,p,k=20,dome=.25):
    a,b=Vector(a),Vector(b);d=b-a;L=d.length;q=d.to_track_quat('Z','Y').to_matrix().to_4x4();M=Matrix.Translation(a)@q;pr=[(r*.55,-r*dome),(r*.92,-r*dome*.35),(r,0),(r,L),(r*.92,L+r*dome*.35),(r*.55,L+r*dome)]
    V=[tuple(M@Vector((R*cos(2*pi*i/k),R*sin(2*pi*i/k),z))) for R,z in pr for i in range(k)];F=[(j*k+i,j*k+(i+1)%k,(j+1)*k+(i+1)%k,(j+1)*k+i) for j in range(5) for i in range(k)]+[tuple(range(k-1,-1,-1)),tuple(5*k+i for i in range(k))]
    return mesh(n,V,F,m,p,edge=[.5]*len(V))
def sweep(n,path,sec,m,p,ns=28,ends=True,fn=None):
    """render script"""
    P=[Vector((x,0,z)) for x,z in path];Q=[]
    for i in range(len(P)-1):
        a,b,c,d=P[max(0,i-1)],P[i],P[i+1],P[min(len(P)-1,i+2)]
        for k in range(8):t=k/8;Q.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    Q.append(P[-1]);V=[];F=[];M=len(Q)
    for i,q in enumerate(Q):
        t=(Q[min(M-1,i+1)]-Q[max(0,i-1)]).normalized();u=i/(M-1);w,h,sq=sec(u);nrm=Vector((0,1,0)).cross(t)
        for j in range(ns):
            a=2*pi*j/ns;c,s=cos(a),sin(a);c=math.copysign(abs(c)**sq,c);s=math.copysign(abs(s)**sq,s);v=q+Vector((0,1,0))*c*w+nrm*s*h
            if fn:v=v+fn(v,u,(Vector((0,1,0))*c+nrm*s).normalized())
            V.append(tuple(v))
    for i in range(M-1):
        for j in range(ns):k=(j+1)%ns;F.append((i*ns+j,i*ns+k,(i+1)*ns+k,(i+1)*ns+j))
    F+=[tuple(range(ns-1,-1,-1)),tuple((M-1)*ns+j for j in range(ns))];return mesh(n,V,F,m,p)
def burnt(v,u,n):
    b=ss(.60,.98,u);return n*(.0016*nz(v.x*150,v.y*150,v.z*150)-.0012+.0009*nz(v.x*420,v.y*420,v.z*420))*b+n*.00025*nz(v.x*90,v.y*90,v.z*90)
sweep('把手座',[(-.0425,.1335),(-.0500,.1365),(-.0565,.1385)],lambda u:(.0070-.001*u,.0085-.0018*u,.55),A_[1],POT,24)
sweep('把手座下',[(-.0410,.1160),(-.0450,.1190),(-.0475,.1250)],lambda u:(.0050,.0040,.6),A_[1],POT,20)
sweep('壶把',[(-.0535,.1385),(-.0620,.1425),(-.0745,.1450),(-.0850,.1400),(-.0868,.1250),(-.0835,.1020),(-.0795,.0800),(-.0770,.0660),(-.0745,.0560)],
      lambda u:(.0062+.0024*ss(.05,.35,u)-.0016*ss(.6,1.,u)+.0008*sin(u*9),.0052+.0020*ss(.1,.3,u)-.0022*ss(.90,1.,u),.62),BK,POT,32,fn=burnt)
cyl('把手铆钉',(-.0585,-.0083,.1400),(-.0585,.0083,.1400),.0021,ST,POT,dome=.6)
for s in(-1,1):
    cyl(f'合页耳{s}',(-.0475,s*.0058-.0013,.1485),(-.0475,s*.0058+.0013,.1485),.0043,A_[1],POT,24,.08)
cyl('合页筒',(-.0035,-.0042,.0005),(-.0035,.0042,.0005),.0037,A_[2],LID,20,.05);cyl('合页销',(-.0475,-.0084,.1487),(-.0475,.0084,.1487),.0014,ST,POT,14,.6)
sweep('盖尾',[(-.0035,.0030),(.0010,.0036),(.0080,.0030)],lambda u:(.0042,.0014,.6),A_[2],LID,16);sweep('盖尾翘',[(-.0035,.0030),(-.0090,.0062),(-.0128,.0090)],lambda u:(.0046-.001*u,.0013,.6),A_[2],LID,16)

va=-pi/2;vr=.0400*cos(pi/8)+.0008;VE=empty('阀',(vr*cos(va),vr*sin(va),.0420),POT);VE.rotation_euler=(pi/2-.11,0,0)
def hexa(n,R,z0,z1,p,m):
    V=[];pr=[(R,z0),(R,z1-R*.10),(R*.90,z1)]
    for r,z in pr:V+=[(r*cos(pi/3*i),r*sin(pi/3*i),z) for i in range(6)]
    return mesh(n,V,[(j*6+i,j*6+(i+1)%6,(j+1)*6+(i+1)%6,(j+1)*6+i) for j in range(2) for i in range(6)]+[tuple(12+i for i in range(6))],m,p,smooth=False)
hexa('阀座',.0062,-.002,.0032,VE,BR);cyl('阀芯',(0,0,.002),(0,0,.0062),.0036,BR,VE,24,.12);cyl('阀针',(0,0,.006),(0,0,.0074),.0013,ST,VE,12,.4)

PL=empty('moka_炉');t=T('铸铁盘');P=t.n('TexCoord').outputs['Object'];sp=t.n('SeparateXYZ',P).outputs;rad=t.f('SQRT',t.f('ADD',t.f('MULTIPLY',sp[0],sp[0]),t.f('MULTIPLY',sp[1],sp[1])))
big=t.noise(P,45,5,.62,.6);mid=t.noise(P,260,5,.65);sp_=t.r(t.f('ADD',big,t.f('MULTIPLY',mid,.25)),.60,.70);gre=t.r(big,.46,.60)
col=t.mix(t.r(mid,.35,.7),(.018,.016,.015),(.050,.042,.036));col=t.mix(t.f('MULTIPLY',gre,.6),col,(.040,.020,.008));col=t.mix(t.f('MULTIPLY',sp_,.8),col,(.010,.006,.004));ro=t.f('SUBTRACT',t.f('MULTIPLY_ADD',mid,.3,.52),t.f('MULTIPLY',gre,.24))
h=t.f('ADD',mid,t.f('MULTIPLY',sp_,.8));bp=t.n('Bump');bp.inputs['Strength'].default_value=.6;bp.inputs['Distance'].default_value=.0006;t.l(h,bp.inputs['Height'])
hv=t.n('Value');hv.name='热';hv.outputs[0].default_value=1.;ho=t.f('MULTIPLY',t.r(rad,.0735,.058),t.r(rad,.026,.050));ho=t.f('MULTIPLY',ho,t.f('MULTIPLY',t.r(big,.66,.40,.15,1.),t.f('SUBTRACT',1.,t.f('MULTIPLY',sp_,.85))));ho=t.f('MULTIPLY',ho,t.f('MULTIPLY',hv.outputs[0],.045))
t.set(Base_Color=col,Roughness=ro,Metallic=.25,Normal=bp.outputs[0],Emission_Color=(1,.075,.012,1),Emission_Strength=ho);IR=t.m
pr=[(.0725,-.0085),(.0725,-.0016),(.0718,-.0006),(.0700,0)]
for r in(.064,.055,.046):pr+=[(r+.0016,0),(r+.0008,-.0007),(r-.0008,-.0007),(r-.0016,0)]
pr+=[(.030,0),(.022,0),(.021,-.0018),(.0001,-.0018)];ring('铸铁盘',pr,IR,PL,wob=.002);ring('盘边钢圈',[(.0730,-.0095),(.0775,-.0088),(.0790,-.0072),(.0782,-.0052),(.0755,-.0046),(.0730,-.0052)],simple('烧蓝的钢圈',(.36,.31,.27),.36,1.,.75),PL)

cm=simple('焦咖啡',(.030,.013,.006),.55,0,.8,1.);V=[];F=[]
for q in range(26):
    a=random.gauss(-.3,1.0);r=random.uniform(.047,.070);s=random.uniform(.0012,.0058)*(.5+random.random());b=len(V);k=14;cx,cy=r*cos(a),r*sin(a);ro=random.random()*6
    V.append((cx,cy,.0007))
    for i in range(k):g=2*pi*i/k;rr=s*(.75+.5*nz(cos(g)*1.6+q*3,sin(g)*1.6,1));V.append((cx+rr*cos(g+ro)*1.5,cy+rr*sin(g+ro),.0001))
    F+=[(b,b+1+i,b+1+(i+1)%k) for i in range(k)]
mesh('焦咖啡',V,F,cm,PL)
C['steam_from']=(.012,.004,.166);SP=empty('moka_汽口',(.040,.006,.1515),POT)
bpy.context.preferences.filepaths.save_version=0
D.libraries.write(OUT,{C},fake_user=True,compress=True)
bpy.context.view_layer.update();print('面',sum(len(o.data.polygons) for o in C.objects if o.type=='MESH'))
for e in(POT,PL):
    pts=[o.matrix_world@Vector(b) for o in e.children_recursive if o.type=='MESH' for b in o.bound_box];print(e.name,[round(min(p[i] for p in pts),4) for i in range(3)],[round(max(p[i] for p in pts),4) for i in range(3)])
