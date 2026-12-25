

import bpy,sys,os,math,random
import numpy as np
from mathutils import Vector,Matrix,Quaternion
D=bpy.data;C=bpy.context;FPS=30
for o in list(D.objects): D.objects.remove(o)
S=C.scene;CUP=Vector((0,0,0));H=.0450;TEA=.0395;RIM=.0310
lerp=lambda a,b,u:a+(b-a)*u
ROOT_=D.objects.new('茶杯_根',None);S.collection.objects.link(ROOT_);ROOT_.empty_display_size=.03

class E:
    def __init__(s,nt,so): s.nt=nt;s.s=so
    def op(s,o,*a,r=False):
        n=s.nt.nodes.new('ShaderNodeMath');n.operation=o
        for i,x in enumerate(((a[0],s) if r else (s,)+a)):
            if isinstance(x,E): s.nt.links.new(x.s,n.inputs[i])
            else: n.inputs[i].default_value=x
        return E(s.nt,n.outputs[0])
    def __add__(s,o): return s.op('ADD',o)
    __radd__=__add__
    def __mul__(s,o): return s.op('MULTIPLY',o)
    __rmul__=__mul__
    def __sub__(s,o): return s.op('SUBTRACT',o)
    def __rsub__(s,o): return s.op('SUBTRACT',o,r=True)
    def __truediv__(s,o): return s.op('DIVIDE',o)
    def sin(s): return s.op('SINE')
    def cos(s): return s.op('COSINE')
    def exp(s): return s.op('EXPONENT',r=False) if False else s.op('POWER',math.e,r=True)
    def clamp(s): return s.op('MAXIMUM',0.).op('MINIMUM',1.)
    def ss(s,a,b):
        n=s.nt.nodes.new('ShaderNodeMapRange');n.interpolation_type='SMOOTHSTEP';s.nt.links.new(s.s,n.inputs[0]);n.inputs[1].default_value=a;n.inputs[2].default_value=b;return E(s.nt,n.outputs[0])
def mat(name):
    m=D.materials.new(name);m.use_nodes=True;m.node_tree.nodes.clear();return m,m.node_tree
def val(nt,ks,lin=True):
    n=nt.nodes.new('ShaderNodeValue');so=n.outputs[0]
    for t,v in ks: so.default_value=v;so.keyframe_insert('default_value',frame=1+t*FPS)
    if lin:
        for l in nt.animation_data.action.layers:
            for st in l.strips:
                for cb in st.channelbags:
                    for fc in cb.fcurves:
                        if fc.data_path==so.path_from_id('default_value'):
                            for k in fc.keyframe_points:k.interpolation='LINEAR'
    return E(nt,so)
def pbsdf(nt,**k):
    b=nt.nodes.new('ShaderNodeBsdfPrincipled')
    for a,v in k.items():
        s=b.inputs[a.replace('_',' ')]
        if isinstance(v,E): nt.links.new(v.s,s)
        elif hasattr(v,'links'): nt.links.new(v,s)
        else: s.default_value=v
    return b
def outp(nt,sh,): o=nt.nodes.new('ShaderNodeOutputMaterial');nt.links.new(sh,o.inputs[0]);return o
def mixc(nt,f,a,b):
    n=nt.nodes.new('ShaderNodeMix');n.data_type='RGBA';nt.links.new(f.s,n.inputs[0])
    for x,i in((a,6),(b,7)):
        if hasattr(x,'links'): nt.links.new(x,n.inputs[i])
        else: n.inputs[i].default_value=x
    return n.outputs[2]
def noise(nt,scale,detail=3,dist=0,co='Object'):
    c=nt.nodes.new('ShaderNodeTexCoord');n=nt.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=detail;n.inputs['Distortion'].default_value=dist;nt.links.new(c.outputs[co],n.inputs[0]);return E(nt,n.outputs[0])
def mesh(name,v,f,m=None,smooth=True,uv=None):
    me=D.meshes.new(name);me.from_pydata([tuple(map(float,x)) for x in v],[],f);me.validate()
    if uv is not None:
        u=me.uv_layers.new()
        for l in me.loops:u.data[l.index].uv=uv[l.vertex_index]
    if smooth: me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    o=D.objects.new(name,me);S.collection.objects.link(o)
    if m: me.materials.append(m)
    return o
def num(nt,name,v,drv=None):
    n=nt.nodes.new('ShaderNodeValue');n.name=n.label=name;n.outputs[0].default_value=v
    if drv: n.outputs[0].driver_add('default_value').driver.expression=drv
    return E(nt,n.outputs[0])

CH=math.radians(-68)
prof=[]
def seg(a,b,k,f=lambda u:u): return [(lerp(a[0],b[0],f(i/k)),lerp(a[1],b[1],i/k)) for i in range(k)]
def outer(z): u=(z-.0045)/(H-.0045);return .0152+(RIM-.0152)*(math.sin(u*math.pi/2)**.78*.86+u*.14)-.0006*math.sin(max(0,u-.8)/.2*math.pi)
prof+=seg((.0004,.0026),(.0128,.0026),6)+seg((.0128,.0026),(.0131,.0002),4)+seg((.0131,.0002),(.0148,.0),4)+seg((.0148,.0),(.0153,.0006),3)+seg((.0153,.0006),(.0150,.0045),6)
zs=[.0045+(H-.0009-.0045)*(i/70)**.9 for i in range(1,71)];prof+=[(outer(z),z) for z in zs]
r0=outer(zs[-1]);th=.00125;rc=r0-th/2
prof+=[(rc+th/2*math.cos(a),zs[-1]+th/2*.95*math.sin(a)) for a in [math.pi*i/18 for i in range(1,18)]]
def inner(z): u=max(0,(z-.0042)/(zs[-1]-.0042));return lerp(.0135,outer(max(.0046,z))-th,min(1,u*3)**.7) if u<1 else r0-th
iz=[zs[-1]-(zs[-1]-.0050)*(i/60) for i in range(61)];prof+=[(inner(z),z) for z in iz]
rb,zb=prof[-1];prof+=[(rb*math.cos(a),zb-.0012*math.sin(a)) for a in [math.pi/2*i/14 for i in range(1,14)]]+[(.0004,zb-.0012)]
arc=[0]
for a,b in zip(prof,prof[1:]): arc.append(arc[-1]+math.hypot(b[0]-a[0],b[1]-a[1]))
AL=arc[-1]
th_=sorted([2*math.pi*i/300 for i in range(300)]+[(CH+math.radians(8*(i/90-.5)*2))%(2*math.pi) for i in range(91)]);nt_=len(th_)
V=[];UV=[];chip=[]
R=random.Random(12);cs=[(CH,.0021,.0),(CH+math.radians(3.6),.0013,.0004),(CH-math.radians(3.3),.00105,.0003)]
bal=[(Vector((math.cos(a)*(r0+.0003),math.sin(a)*(r0+.0003),H+q+.0007)),r) for a,r,q in cs]
for (r,z),s in zip(prof,arc):
    for j in range(nt_+1):
        a=th_[j%nt_];w=1+.0045*math.sin(2*a+.6)+.0022*math.sin(3*a+2)
        x,y,zz=r*w*math.cos(a),r*w*math.sin(a),z+(.00018*math.sin(2*a+1) if z>.02 else 0);c=0
        for b,br in bal:
            q=br*br-(x-b.x)**2-(y-b.y)**2
            if q>0 and z>.02:
                lo=b.z-math.sqrt(q)+.00012*math.sin(a*900+z*9000)
                if zz>lo: c=1;zz=lo
        V.append((x,y,zz));UV.append(((a/(2*math.pi)) if j<nt_ else 1.,s/AL));chip.append(c)
m_=nt_+1;F=[(i*m_+j,i*m_+j+1,(i+1)*m_+j+1,(i+1)*m_+j) for i in range(len(prof)-1) for j in range(nt_)]

W_,H_=4096,1024;rng=np.random.default_rng(1213)
def sn(w,h,cx,cy):
    g=rng.random((cy+2,cx));y=np.linspace(0,cy,h,endpoint=False);x=np.linspace(0,cx,w,endpoint=False);yi,xi=y.astype(int),x.astype(int);fy,fx=(y-yi)[:,None],(x-xi)[None];fy=fy*fy*(3-2*fy);fx=fx*fx*(3-2*fx)
    A=g[yi][:,xi];B=g[yi][:,(xi+1)%cx];C_=g[yi+1][:,xi];D_=g[yi+1][:,(xi+1)%cx];return (A*(1-fx)+B*fx)*(1-fy)+(C_*(1-fx)+D_*fx)*fy
def fb(cx,cy,o=4): return sum(sn(W_,H_,cx*2**i,cy*2**i)*.5**i for i in range(o))/sum(.5**i for i in range(o))
s_=np.linspace(0,AL,H_)[:,None];a_=np.linspace(0,2*math.pi,W_,endpoint=False)[None]
kmax=max(range(len(prof)),key=lambda i:prof[i][1]);iout=[i for i in range(len(prof)) if i<=kmax]
z_=np.interp(s_[:,0],arc,[p[1] for p in prof])[:,None];ins=(s_[:,0]>arc[kmax])[:,None]
n1,n2,n3=fb(24,6),fb(90,24),fb(6,5)
def line(d,w,soft=.00009): return np.clip((w-np.abs(d))/soft+.5,0,1)
wob=(sn(W_,H_,14,1)-.5)*.0004
blue=line(z_-(H-.0043)-wob,.00050+.0003*(n2-.4))+line(z_-(H-.0057)-wob*1.4,.00011)*.8+line(z_-.0062-wob,.00024)*.9
pn=14;ph=(a_*pn/(2*math.pi)+.05*(sn(W_,H_,28,1)-.5))%1-.5;top=.0072+.0092*np.sqrt(np.clip(1-(np.abs(ph)*2.05)**2.6,0,1));top2=.0072+.0066*np.sqrt(np.clip(1-(np.abs(ph)*3.0)**2.2,0,1))
blue+=line(z_-top,.00034+.0002*(n2-.4))*(z_>.0070)+line(z_-top2,.00020)*.0
blue+=np.clip((.00035-np.abs(ph)*2*math.pi/pn*.025)/.0001,0,1)*(z_>.0078)*(z_<.0105)*.8
blue=np.clip(blue,0,1)*(~ins)*(.80+.5*(n2*.5+n1*.5))
st=np.zeros((H_,W_))
for zl,w,k in((TEA+.0006,.0006,1.),(TEA+.0021,.00035,.6),(TEA+.0036,.00025,.45),(TEA-.006,.0004,.4),(TEA-.013,.0005,.35)): st+=np.clip(1-np.abs(z_-zl-(n3-.5)*.0009)/(w*(.6+1.4*n1)),0,1)*k*(.35+1.1*n1)
st=st*ins+ins*np.clip((TEA+.0036-z_)/.004,0,1)*.22*n1*1.6
st+=(~ins)*(np.clip((.0068-z_)/.0035,0,1)*.7*n1+np.clip(n3*1.5-.72,0,1)*n1*.5)
u=(H-z_)/.017;ca=CH+.012+.10*u*u+(sn(W_,H_,1,18)[:,:1]-.5)*.05
crk=np.clip((.00007*(1.15-u)-np.abs((a_-ca+math.pi)%(2*math.pi)-math.pi)*.03)/.00004+.6,0,1)*(u<1)*(u>0)
buf=np.ones((H_,W_,4),np.float32);buf[...,0]=np.clip(blue,0,1);buf[...,1]=np.clip(st,0,1);buf[...,2]=0*crk

im=D.images.new('杯子画片',W_,H_,alpha=False,float_buffer=False);im.colorspace_settings.name='Non-Color';im.pixels.foreach_set(buf.ravel());im.update();im.pack()
m,nt=mat('旧瓷杯');L=nt.links.new
tx=nt.nodes.new('ShaderNodeTexImage');tx.image=im;tx.extension='EXTEND';sp=nt.nodes.new('ShaderNodeSeparateColor');L(tx.outputs[0],sp.inputs[0]);bl,sta,cr=(E(nt,sp.outputs[i]) for i in range(3))
at=nt.nodes.new('ShaderNodeAttribute');at.attribute_name='chip';cp=E(nt,at.outputs['Fac']).ss(.3,.7)
co=nt.nodes.new('ShaderNodeTexCoord');sx=nt.nodes.new('ShaderNodeSeparateXYZ');L(co.outputs['Object'],sx.inputs[0]);oz=E(nt,sx.outputs[2])
lip=oz.ss(H-.00095,H-.0003)*(noise(nt,420,3)*.9+.35).clamp()
g0=noise(nt,60,4);c=mixc(nt,g0,(.77,.80,.76,1),(.84,.85,.80,1));c=mixc(nt,(bl*.92).clamp(),c,(.018,.05,.21,1));c=mixc(nt,(sta*.85).clamp(),c,(.30,.145,.045,1));c=mixc(nt,(lip*.8).clamp(),c,(.20,.09,.035,1))
c=mixc(nt,(cr*.85).clamp(),c,(.09,.045,.02,1));g1=noise(nt,900,4);cc=mixc(nt,g1.ss(.35,.68),(.62,.53,.40,1),(.30,.19,.10,1));c=mixc(nt,cp,c,cc)
foot=oz.ss(.0011,.0006);c=mixc(nt,(foot*.95).clamp(),c,mixc(nt,noise(nt,700,5),(.50,.40,.29,1),(.33,.24,.16,1)))
pit=noise(nt,1500,1).ss(.74,.80)
bp=nt.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=1;bp.inputs['Distance'].default_value=1
h=noise(nt,38,2,.4)*.00030+noise(nt,130,2)*.00007+pit*-.00004+cp*g1*.00030-cr*.00005;L(h.s,bp.inputs['Height'])
ro=(noise(nt,45,5).ss(.35,.75)*.13+.07+sta*.18+cp*.62+foot*.6+pit*.3).clamp()
b=pbsdf(nt,Base_Color=c,Roughness=ro,IOR=1.52,Subsurface_Weight=.18,Subsurface_Scale=.0012,Normal=bp.outputs[0]);b.inputs['Subsurface Radius'].default_value=(1,.8,.6);outp(nt,b.outputs[0])
cup=mesh('茶杯_杯身',V,F,m,uv=UV);a=cup.data.attributes.new('chip','FLOAT','POINT');a.data.foreach_set('value',[float(x) for x in chip]);cup.parent=ROOT_

rt=inner(TEA)+.0003;nr,na=60,160
V=[(0,0,TEA)];F=[]
for i in range(1,nr+1):
    r=rt*i/nr;z=TEA+.00065*math.exp(-(rt-r)/.0008)
    V+=[(r*math.cos(2*math.pi*j/na)*(1+.0045*math.sin(4*math.pi*j/na+.6)),r*math.sin(2*math.pi*j/na)*(1+.0045*math.sin(4*math.pi*j/na+.6)),z) for j in range(na)]
F+=[(0,1+j,1+(j+1)%na) for j in range(na)]+[(1+(i-1)*na+j,1+i*na+j,1+i*na+(j+1)%na,1+(i-1)*na+(j+1)%na) for i in range(1,nr) for j in range(na)]
m,nt=mat('茉莉茶汤');L=nt.links.new
co=nt.nodes.new('ShaderNodeTexCoord');sx=nt.nodes.new('ShaderNodeSeparateXYZ');L(co.outputs['Object'],sx.inputs[0]);x,y=E(nt,sx.outputs[0]),E(nt,sx.outputs[1])
r=(x*x+y*y).op('SQRT');an=y.op('ARCTAN2',x);tt=num(nt,'时间',0.,'frame/30');k=2*math.pi
amp=num(nt,'抖',1.)
ed=r.ss(0.,.006)

def dist(a,b): dx=x-a;dy=y-b;return (dx*dx+dy*dy).op('SQRT',0.)

s1,s2,s3=dist(.026,.013),dist(-.034,.006),dist(.004,-.037)
rip=(s1*(k/.0063)-tt*(k*2.2)).sin()*.42+(s2*(k/.0056)-tt*(k*2.2)+1.3).sin()*.30+(s3*(k/.0069)-tt*(k*1.7)+.6).sin()*.22+(r*(k/.0061)+tt*(k*1.6)).sin()*.16
rip=rip*amp*.000015
for i in(1,2):
    d=((dist(.0061,-.0080) if i==1 else r)-num(nt,'圈%d半径'%i,0.))/.0034;rip=rip+(d*d*-1.).exp()*(d*3.).cos()*num(nt,'圈%d强度'%i,0.)
bp=nt.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=1;bp.inputs['Distance'].default_value=1;L(rip.s,bp.inputs['Height'])
gl=nt.nodes.new('ShaderNodeBsdfGlossy');gl.inputs['Roughness'].default_value=.03;rf=nt.nodes.new('ShaderNodeBsdfRefraction');rf.inputs['Roughness'].default_value=.0;rf.inputs['IOR'].default_value=1.33;rf.inputs['Color'].default_value=(.97,.80,.38,1)
fr=nt.nodes.new('ShaderNodeFresnel');fr.inputs[0].default_value=1.36
for q in(gl,rf,fr): L(bp.outputs[0],q.inputs['Normal'])
mx=nt.nodes.new('ShaderNodeMixShader');L((E(nt,fr.outputs[0])*1.6+.015).clamp().s,mx.inputs[0]);L(rf.outputs[0],mx.inputs[1]);L(gl.outputs[0],mx.inputs[2])
tr=nt.nodes.new('ShaderNodeBsdfTransparent');tr.inputs[0].default_value=(.97,.88,.62,1);lp=nt.nodes.new('ShaderNodeLightPath');mx2=nt.nodes.new('ShaderNodeMixShader')
df=nt.nodes.new('ShaderNodeBsdfTranslucent');df.inputs[0].default_value=(.95,.56,.12,1);d2=nt.nodes.new('ShaderNodeBsdfDiffuse');d2.inputs[0].default_value=(.95,.56,.12,1);dm=nt.nodes.new('ShaderNodeMixShader');L(df.outputs[0],dm.inputs[1]);L(d2.outputs[0],dm.inputs[2]);bd=nt.nodes.new('ShaderNodeMixShader');bd.inputs[0].default_value=.20;L(rf.outputs[0],bd.inputs[1]);L(dm.outputs[0],bd.inputs[2]);L(bd.outputs[0],mx.inputs[1])
L(E(nt,lp.outputs['Is Shadow Ray']).op('MAXIMUM',E(nt,lp.outputs['Is Diffuse Ray'])).s,mx2.inputs[0]);L(mx.outputs[0],mx2.inputs[1]);L(tr.outputs[0],mx2.inputs[2]);outp(nt,mx2.outputs[0])
tea=mesh('茶杯_茶面',V,F,m);tea.parent=ROOT_

def leafmat(name,c1,c2,sss,rough):
    m,nt=mat(name);n=noise(nt,500,4);c=mixc(nt,n.ss(.3,.7),c1,c2);b=pbsdf(nt,Base_Color=c,Roughness=rough,Subsurface_Weight=sss,Subsurface_Scale=.0015)
    t=nt.nodes.new('ShaderNodeBsdfTranslucent');nt.links.new(c,t.inputs[0]);x=nt.nodes.new('ShaderNodeMixShader');x.inputs[0].default_value=.3;nt.links.new(b.outputs[0],x.inputs[1]);nt.links.new(t.outputs[0],x.inputs[2]);outp(nt,x.outputs[0]);return m
MC=leafmat('茉莉花托',(.42,.40,.14,1),(.56,.50,.22,1),.1,.4);ML=leafmat('茶叶',(.055,.065,.018,1),(.13,.11,.035,1),.05,.25)
def petalmat():
    m,nt=mat('茉莉花瓣');L=nt.links.new;at=nt.nodes.new('ShaderNodeAttribute');at.attribute_name='瓣';sp=nt.nodes.new('ShaderNodeSeparateXYZ');L(at.outputs['Vector'],sp.inputs[0]);u,v=E(nt,sp.outputs[0]),E(nt,sp.outputs[1]);n=noise(nt,420,4)
    c=mixc(nt,n.ss(.3,.7),(.80,.74,.55,1),(.88,.85,.73,1));c=mixc(nt,(u.ss(.42,.0)*.75).clamp(),c,(.60,.60,.24,1));c=mixc(nt,((u+(n-.5)*.55).ss(.82,1.08)*.7).clamp(),c,(.42,.25,.09,1))
    ve=(v*26.+(n-.5)*3.).sin();bp=nt.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.8;bp.inputs['Distance'].default_value=1;L((ve*.000018+n*.00016).s,bp.inputs['Height'])
    b=pbsdf(nt,Base_Color=c,Roughness=.38,IOR=1.42,Subsurface_Weight=.35,Subsurface_Scale=.0012,Normal=bp.outputs[0]);t=nt.nodes.new('ShaderNodeBsdfTranslucent');L(c,t.inputs[0]);L(bp.outputs[0],t.inputs['Normal']);x=nt.nodes.new('ShaderNodeMixShader');x.inputs[0].default_value=.58;L(b.outputs[0],x.inputs[1]);L(t.outputs[0],x.inputs[2]);outp(nt,x.outputs[0]);return m
MP=petalmat()
def flower(seed,size):
    R=random.Random(seed);V=[];F=[];A=[];nu,nv=18,12
    for lay,(np_,k,up) in enumerate(((6,1.,.10),(5,.76,.50),(3,.45,.95))):
        for p in range(np_):
            a=2*math.pi*(p+.5*lay)/np_+R.uniform(-.24,.24);ln=size*k*R.uniform(.80,1.10);wd=ln*R.uniform(.34,.43);cu=up+R.uniform(-.22,.24);tw=R.uniform(-.5,.5);sb=R.uniform(-.16,.16);tip=R.uniform(-.5,.6);b0=len(V);f1,f2=R.uniform(0,6),R.uniform(0,6)
            for i in range(nu+1):
                u=i/nu;w=wd*(.30+.70*math.sin(math.pi*min(1.,.16+u*.62)))*math.sqrt(max(0.,1-max(0.,(u-.55)/.45)**2.4))*(1+.05*math.sin(u*9+f1));rr=size*.05+ln*(u-.16*cu*u*u)
                for j in range(nv+1):
                    v=j/nv*2-1;z=ln*(cu*u*.85-.42*u*u*(1-cu)+tip*max(0,u-.6)**2*1.6)+w*.42*v*v*(1-.5*u)+w*tw*v*u+ln*.022*math.sin(v*4.2+u*6+f2)*u+ln*.010*math.sin(v*11+u*13+f1)*u
                    x=rr;y=v*w+sb*ln*u*u;V.append((x*math.cos(a)-y*math.sin(a),x*math.sin(a)+y*math.cos(a),z+lay*size*.025));A.append((u,v,0.))
            F+=[(b0+i*(nv+1)+j,b0+(i+1)*(nv+1)+j,b0+(i+1)*(nv+1)+j+1,b0+i*(nv+1)+j+1) for i in range(nu) for j in range(nv)]
    npf=len(F);b0=len(V)
    for i in range(6):
        z=size*(.10-.10*i);rr=size*(.03,.06,.075,.06,.065,.03)[i];V+=[(rr*math.cos(j*math.pi/5),rr*math.sin(j*math.pi/5),z) for j in range(10)];A+=[(.1,0,0)]*10
    F+=[(b0+i*10+j,b0+(i+1)*10+j,b0+(i+1)*10+(j+1)%10,b0+i*10+(j+1)%10) for i in range(5) for j in range(10)]+[tuple(b0+j for j in range(10))]
    me=D.meshes.new('茉莉花');me.from_pydata(V,[],F);at=me.attributes.new('瓣','FLOAT_VECTOR','POINT');at.data.foreach_set('vector',[q for a in A for q in a]);me.polygons.foreach_set('use_smooth',[True]*len(F));me.materials.append(MP);me.materials.append(MC);o=D.objects.new('茉莉花',me);S.collection.objects.link(o)
    for i in range(npf,len(F)):o.data.polygons[i].material_index=1
    sd=o.modifiers.new('厚','SOLIDIFY');sd.thickness=size*.007;return o
def leaf(seed,ln,wd):
    R=random.Random(seed);V=[];F=[];nu,nv=22,6;be=R.uniform(-.5,.5);tw=R.uniform(.6,1.8);cl=R.uniform(.7,1.6)
    for i in range(nu+1):
        u=i/nu;w=wd*max(.01,math.sin(math.pi*(u*.94+.03)))**.7*(1+.12*math.sin(u*31+seed))
        for j in range(nv+1):
            v=j/nv*2-1;a=v*cl+tw*(u-.5);V.append(((u-.5)*ln,w*math.sin(a)+be*ln*(u-.5)**2*2,w*(1-math.cos(a))*.55+ln*.02*math.sin(u*8+seed)))
    F=[(i*(nv+1)+j,(i+1)*(nv+1)+j,(i+1)*(nv+1)+j+1,i*(nv+1)+j+1) for i in range(nu) for j in range(nv)]
    o=mesh('茶叶',V,F,ML);sd=o.modifiers.new('厚','SOLIDIFY');sd.thickness=.00022;return o
def put(o,n,loc,rot): o.name=n;o.parent=ROOT_;o.location=loc;o.rotation_euler=rot;return o
P_=lambda a,r,dz:(r*math.cos(a),r*math.sin(a),TEA+dz)
put(flower(3,.0096),'茶杯_茉莉大',P_(-1.0,.0100,.0008),(.10,-.06,.3));put(flower(8,.0076),'茶杯_茉莉小',P_(.9,.0185,.0006),(-.16,.12,1.9))
put(leaf(4,.0125,.0016),'茶杯_漂叶1',P_(2.2,.0190,.0001),(0,0,1.));put(leaf(6,.0085,.0012),'茶杯_漂叶2',P_(3.6,.0200,.0001),(.1,0,2.))
put(mesh('漂瓣',[(x*.0055,y*.0027*max(.02,math.sin(math.pi*(x*.5+.5)*.94+.09))**.7,.0008*(y*y+.6*x*x)) for x in np.linspace(-1,1,11) for y in np.linspace(-1,1,7)],[(i*7+j,(i+1)*7+j,(i+1)*7+j+1,i*7+j+1) for i in range(10) for j in range(6)],MP),'茶杯_漂瓣',P_(-2.4,.0185,.0003),(0,0,.4))
me=D.objects['茶杯_漂瓣'].data;at=me.attributes.new('瓣','FLOAT_VECTOR','POINT');at.data.foreach_set('vector',[q for x in np.linspace(0,1,11) for y in np.linspace(-1,1,7) for q in (float(x),float(y),0.)])
R=random.Random(77)
for i in range(11):
    a,r=R.uniform(0,6.28),.0115*math.sqrt(R.random());o=leaf(20+i,R.uniform(.007,.013),R.uniform(.0010,.0019));o.name='茶杯_沉叶%d'%i;o.parent=ROOT_;o.location=(r*math.cos(a),r*math.sin(a),.0050+.0003*i);o.rotation_euler=(R.uniform(-.3,.3),R.uniform(-.3,.3),R.uniform(0,6.28))
def bag(name,objs):
    c=D.collections.new(name);S.collection.children.link(c)
    for o in objs:
        for q in list(o.users_collection): q.objects.unlink(o)
        c.objects.link(o)
a=sys.argv[sys.argv.index('--')+1:];bag('茶杯',list(D.objects))
extra=[]
for i in range(5): o=leaf(50+i,.004+.0014*i,.0006+.0001*i);o.name='散茶叶%d'%i;extra.append(o)
o=flower(15,.0085);o.name='散茉莉';extra.append(o);bag('散茶',extra)
D.libraries.write(a[0],{D.collections['茶杯'],D.collections['散茶']},fake_user=True,compress=True)
