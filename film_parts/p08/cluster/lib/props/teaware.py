"""render script"""
import bpy,os,math,random
import numpy as np
from mathutils import Vector,Matrix
D=bpy.data; TEX=os.path.dirname(os.path.abspath(__file__))+'/tex/'; mm=.001; PI2=2*math.pi
LID=.0533; G_=9.81; SIG=6.2e-5; LC=math.sqrt(SIG/G_)

class NT:
    """render script"""
    def __init__(s,name):
        s.m=D.materials.new(name); s.m.use_nodes=True; s.t=s.m.node_tree; s.t.nodes.clear(); s.o=s.n('OutputMaterial'); f=s.t.nodes.new('NodeFrame'); f.name='LOOK'; f.label='自带做旧，look.wear 跳过'
    def n(s,ty,a=None,**i):
        x=s.t.nodes.new('ShaderNode'+ty)
        for k,v in (a or {}).items(): setattr(x,k,v)
        for k,v in i.items(): s.set(x.inputs[int(k[1:])] if k[0]=='_' else x.inputs[k.replace('_',' ')],v)
        return x
    def set(s,sk,v):
        if v is None: return
        if hasattr(v,'is_linked'): s.t.links.new(v,sk)
        elif sk.type=='RGBA' and len(v)==3: sk.default_value=(*v,1)
        else: sk.default_value=v
    def M(s,op,a,b=None,c=None,clamp=False): return s.n('Math',dict(operation=op,use_clamp=clamp),_0=a,_1=b,_2=c).outputs[0]
    def add(s,a,b): return s.M('ADD',a,b)
    def mul(s,a,b,*c):
        x=s.M('MULTIPLY',a,b)
        for q in c: x=s.M('MULTIPLY',x,q)
        return x
    def ramp(s,x,a,b,c=0.,d=1.): return s.n('MapRange',dict(interpolation_type='SMOOTHSTEP'),_0=x,_1=a,_2=b,_3=c,_4=d).outputs[0]
    def mix(s,f,a,b,mode='MIX'):
        x=s.n('Mix',dict(data_type='RGBA',blend_type=mode,clamp_factor=True)); s.set(x.inputs[0],f); s.set(x.inputs[6],a); s.set(x.inputs[7],b); return x.outputs[2]
    def attr(s,n): return s.n('Attribute',dict(attribute_name=n)).outputs['Fac']
    def P(s): return s.n('TexCoord').outputs['Object']
    def rnd(s): return s.n('ObjectInfo').outputs['Random']
    def noise(s,sc,det=4,rough=.55,dist=0,v=None,st=None):
        v=v or s.shift()
        if st: v=s.n('VectorMath',dict(operation='MULTIPLY'),_0=v,_1=st).outputs[0]
        return s.n('TexNoise',None,Vector=v,Scale=sc,Detail=det,Roughness=rough,Distortion=dist).outputs[0]
    def shift(s):
        if not hasattr(s,'_s'): s._s=s.n('VectorMath',dict(operation='MULTIPLY_ADD'),_0=s.rnd(),_1=(3.7,1.9,5.3),_2=s.P()).outputs[0]
        return s._s
    def xyz(s,v=None): x=s.n('SeparateXYZ',None,_0=v or s.P()); return x.outputs
    def bump(s,h,dist,strength=1.,nrm=None): return s.n('Bump',None,Height=h,Distance=dist,Strength=strength,Normal=nrm).outputs[0]
    def bsdf(s,**k): return s.n('BsdfPrincipled',None,**k).outputs[0]
    def out(s,x,vol=None): s.set(s.o.inputs['Surface'],x); s.set(s.o.inputs['Volume'],vol); return s.m
    def soft(s,g,thin=(.93,.95,.94),edge=(.42,.47,.45)):
        """render script"""
        lp=s.n('LightPath').outputs; f=s.M('MAXIMUM',lp['Is Shadow Ray'],lp['Is Diffuse Ray']); w=s.n('LayerWeight',None,Blend=.35).outputs['Facing']
        t=s.n('BsdfTransparent',None,Color=s.mix(s.ramp(w,.45,1.),thin,edge)).outputs[0]; return s.n('MixShader',None,_0=f,_1=g,_2=t).outputs[0]
    def cyl(s,per=.427):
        """render script"""
        x=s.xyz(); return s.n('CombineXYZ',None,_0=s.mul(s.M('ARCTAN2',x[1],x[0]),.427/per/PI2),_1=s.mul(x[2],1/.2135)).outputs[0]
    def img(s,f,v):
        i=D.images.load(TEX+f,check_existing=True); i.colorspace_settings.name='Non-Color'; t=s.n('TexImage',None,Vector=v); t.image=i; return t.outputs[0]
def mat(f):
    name='茶具_'+f.__name__[2:]
    return D.materials.get(name) or f(NT(name))

BLUE={'碗':dict(z=((.0588,.00055,1.),(.0571,.00016,.8),(.0147,.00028,.9)),petal=(16,.0158,.0125)),'托':dict(r=((.0530,.0005,1.),(.0513,.00018,.8),(.0310,.0003,.8))),'盖':dict(r=((.0402,.0005,1.),(.0387,.00016,.8),(.0160,.0003,.9))),'杯':dict(z=((.0322,.00050,1.),(.0306,.00015,.8),(.0066,.00026,.9)),petal=(12,.0076,.0092),out=1)}
def blue(t,z=(),r=(),petal=None,out=0):
    """render script"""
    X,Y,Z=t.xyz(); R=t.M('SQRT',t.add(t.mul(X,X),t.mul(Y,Y))); wob=t.mul(t.M('SUBTRACT',t.noise(45,2,.5,0,t.P()),.5),.0007); fine=t.noise(700,3,.5,0,t.P()); side=t.M('GREATER_THAN',t.attr('arc'),.3)
    def line(v,c,w,k): d=t.M('ABSOLUTE',t.add(t.M('SUBTRACT',v,c),wob)); return t.mul(t.M('ADD',t.M('DIVIDE',t.M('SUBTRACT',w,d),.00012),.5,None,True),t.mul(k,t.add(.55,t.mul(fine,.8))))
    q=[line(Z,*a) for a in z]+[line(R,*a) for a in r]
    if petal:
        n,z0,h=petal; ph=t.M('SUBTRACT',t.M('FRACT',t.add(t.mul(t.M('ARCTAN2',Y,X),n/PI2),100.)),.5)
        for wd,hh in((2.06,h),(3.1,h*.70)):
            top=t.add(z0,t.mul(hh,t.M('SQRT',t.M('MAXIMUM',t.M('SUBTRACT',1.,t.M('POWER',t.mul(t.M('ABSOLUTE',ph),wd),2.5)),0.)))); q.append(t.mul(line(t.M('SUBTRACT',Z,top),0.,.00030,.9),t.M('GREATER_THAN',Z,z0+.0004),side))
    f=q[0]
    for a in q[1:]: f=t.M('MAXIMUM',f,a)
    return t.mul(f,.92,side) if out else t.mul(f,.92)
THIN=dict(w=.26,r=(1.,.70,.42),s=.0030)
def m_蓝线瓷碗(t): return porcelain(t,'碗')
def m_蓝线瓷托(t): return porcelain(t,'托')
def m_蓝线瓷盖(t): return porcelain(t,'盖')
def m_蓝线瓷杯(t): return porcelain(t,'杯')
def porcelain(t,kind):
    """render script"""
    dirt,bare,tint=t.attr('dirt'),t.attr('bare'),t.attr('tint'); big=t.noise(38,5,.6,.5); mid=t.noise(210,4,.65); fine=t.noise(1500,3,.7)
    d=t.mul(dirt,t.ramp(big,.30,.62,.25,1.1),t.ramp(mid,.30,.66,.35,1.15)); d=t.M('MINIMUM',d,1.)
    v=t.n('TexVoronoi',None,Vector=t.shift(),Scale=620.); pick=t.ramp(t.xyz(v.outputs['Color'])[0],.80,.81); rad=t.mul(t.xyz(v.outputs['Color'])[1],.045); hole=t.mul(t.ramp(t.M('SUBTRACT',v.outputs['Distance'],rad),.045,.0),pick)
    c=t.mix(t.ramp(big,.35,.7),(.845,.862,.850),(.880,.885,.862)); c=t.mix(t.mul(tint,.24),c,(.90,.84,.55)); c=t.mix(t.mul(d,.90),c,t.mix(mid,(.12,.045,.012),(.42,.22,.080))); c=t.mix(t.mul(hole,.30),c,(.40,.31,.21)); old=t.mul(t.ramp(t.noise(1.,5,.62,.7,None,(70.,70.,16.)),.50,.70),t.ramp(big,.40,.66)); c=t.mix(t.mul(old,.20),c,(.56,.40,.22))
    ink=t.mul(blue(t,**BLUE[kind]),t.M('SUBTRACT',1.,bare)); c=t.mix(ink,c,(.018,.050,.210))
    bc=t.mix(t.ramp(fine,.42,.62),(.46,.40,.32),(.66,.60,.51)); bc=t.mix(t.ramp(mid,.5,.7,0,.6),bc,(.20,.13,.08)); c=t.mix(bare,c,bc)
    pr=t.xyz(t.img('teaware_mask.jpg',t.cyl(.26)))
    r=t.add(.030,t.ramp(big,.45,.78,0,.055)); r=t.add(r,t.mul(pr[0],.13)); r=t.add(r,t.mul(pr[1],.07)); r=t.add(r,t.mul(d,.20)); r=t.M('MINIMUM',t.add(r,t.mul(bare,.8)),.92)
    x=t.xyz(); wheel=t.M('SINE',t.add(t.mul(x[2],1750.),t.add(t.M('ARCTAN2',x[1],x[0]),t.mul(big,5.))))
    h=t.bump(wheel,.000045,.55); h=t.bump(t.noise(75,2,.5),.00042,.55,h); h=t.bump(t.noise(420,1,.5),.00004,.6,h); h=t.bump(t.M('SUBTRACT',1.,hole),.00012,.8,h); h=t.bump(fine,.00012,t.mul(bare,.9),h)
    return t.out(t.bsdf(Base_Color=c,Roughness=r,IOR=1.56,Subsurface_Weight=t.mul(t.M('SUBTRACT',1.,bare),t.M('SUBTRACT',1.,ink,None,True),THIN['w'])
        ,Subsurface_Radius=THIN['r'],Subsurface_Scale=THIN['s'],Normal=h))
def m_玻璃(t):
    pr=t.xyz(t.img('teaware_mask.jpg',t.cyl(.36))); sm=t.ramp(t.noise(48,4,.6,.8),.50,.72)
    r=t.add(t.mul(pr[0],.20),t.add(t.mul(pr[1],.13),t.mul(sm,.035))); n=t.bump(t.noise(34,1,.4),.0006,.25)
    g=t.n('BsdfGlass',None,Color=(.985,.995,.99),Roughness=r,IOR=1.474,Normal=n).outputs[0]
    haze=t.bsdf(Base_Color=(.62,.60,.55),Roughness=.7); g=t.n('MixShader',None,_0=t.mul(t.add(t.mul(pr[1],.5),t.mul(pr[0],.12)),.42),_1=g,_2=haze).outputs[0]; return t.out(t.soft(g))
def m_茶汤(t):
    """render script"""
    g=t.n('BsdfGlass',None,Color=(1,1,1),Roughness=0.,IOR=t.attr('ior')).outputs[0]; T=(.975,.926,.70); s=[-math.log(x)/.010 for x in T]; k=max(s)*1.02
    return t.out(t.soft(g,(1,1,1),(.80,.80,.80)),t.n('VolumeAbsorption',None,Color=tuple(1-x/k for x in s),Density=k).outputs[0])
def m_水珠(t): return t.out(t.soft(t.n('BsdfGlass',None,Color=(.99,.985,.96),Roughness=0.,IOR=1.333).outputs[0],(.9,.9,.88),(.35,.34,.30)))
def m_茶珠(t): return t.out(t.soft(t.n('BsdfGlass',None,Color=(.95,.90,.58),Roughness=0.,IOR=1.333).outputs[0],(.88,.83,.55),(.35,.32,.18)))
def m_气泡(t):
    f=t.n('Fresnel',None,IOR=1.33).outputs[0]; return t.out(t.n('MixShader',None,_0=f,_1=t.n('BsdfTransparent',None,Color=(.97,.96,.92)).outputs[0],_2=t.n('BsdfAnisotropic',None,Color=(1,1,1),Roughness=0.).outputs[0]).outputs[0])
def m_茶叶(t):
    a=t.attr('rnd'); u=t.attr('lv'); b=t.noise(420,4,.6); c=t.mix(a,(.040,.034,.010),(.115,.078,.022)); c=t.mix(t.ramp(b,.45,.7,0,.75),c,(.024,.013,.005)); c=t.mix(t.ramp(t.M('ABSOLUTE',u),.12,.02,0,.55),c,(.17,.12,.045))
    vein=t.M('SINE',t.mul(t.add(t.attr('lu'),t.mul(t.M('ABSOLUTE',u),-.35)),70.)); return t.out(t.bsdf(Base_Color=c,Roughness=t.ramp(b,.3,.7,.16,.42),IOR=1.4,Subsurface_Weight=.25,Subsurface_Scale=.0012,Normal=t.bump(t.add(vein,t.mul(b,2.)),.00012,.6)))
def m_花瓣(t): b=t.noise(500,3); return t.out(t.bsdf(Base_Color=t.mix(t.ramp(b,.4,.7),(.62,.50,.27),(.33,.20,.07)),Roughness=.35,Subsurface_Weight=.5,Subsurface_Scale=.0015))
def m_竹(t):
    ed,mt=t.attr('ed'),t.attr('mt')
    lu,lv,a,wet,side,z=t.attr('lu'),t.attr('lv'),t.attr('rnd'),t.attr('wet'),t.attr('side'),t.xyz()[2]
    vec=t.n('CombineXYZ',None,_0=t.mul(lu,1.),_1=t.mul(t.add(lv,t.mul(z,.8)),1.),_2=t.mul(a,7.)).outputs[0]
    fib=t.noise(1.,4,.62,0,vec,(26.,2300.,30.)); fib2=t.noise(1.,3,.6,0,vec,(9.,620.,30.)); blot=t.noise(24,5,.62,.4); fine=t.noise(900,3,.7)
    c=t.mix(a,(.30,.155,.055),(.46,.27,.115)); c=t.mix(t.ramp(fib2,.36,.66),c,t.mix(a,(.20,.092,.030),(.35,.185,.070))); c=t.mix(t.ramp(fib,.60,.74,0,.75),c,(.085,.036,.012))
    nd=t.M('ABSOLUTE',t.M('SUBTRACT',t.M('FRACT',t.add(t.mul(lu,1/.19),t.mul(a,13.7))),.5)); node=t.ramp(nd,.012,.004); c=t.mix(t.mul(node,.6),c,(.10,.045,.016))
    w=t.mul(wet,t.ramp(blot,.30,.60,.35,1.)); c=t.mix(t.mul(w,.88),c,t.mix(fib2,(.011,.0055,.0025),(.034,.016,.0065))); c=t.mix(t.mul(side,t.ramp(blot,.25,.6,.70,.97)),c,(.0075,.0045,.0028))
    p=t.P();
    for x,y,r in((-.060,-.082,.0148),(.021,-.028,.0152),(-.128,.034,.0150),(.066,.071,.0147),(.012,.058,.0260)):
        q=t.n('VectorMath',dict(operation='SUBTRACT'),_0=p,_1=(x,y,.035)).outputs[0]; l=t.n('VectorMath',dict(operation='LENGTH'),_0=q).outputs['Value']; k=t.ramp(t.M('ABSOLUTE',t.M('SUBTRACT',l,r)),.0013,.0003); c=t.mix(t.mul(k,t.ramp(t.noise(60,3),.38,.60,0,.72)),c,(.016,.007,.003))
    pud=t.mul(t.ramp(t.noise(42,4,.6,.5),.50,.62),t.ramp(wet,.2,.55),t.M('SUBTRACT',1.,side)); r=t.add(t.ramp(fib2,.3,.7,.30,.50),t.ramp(blot,.35,.7,-.05,.18)); r=t.mix(pud,t.n('CombineColor',None,_0=r,_1=r,_2=r).outputs[0],(.035,.035,.035)); r=t.xyz(r)[0]
    n1,n2=t.noise(170,5,.68,.6),t.noise(20,4,.6,.8); tide=t.ramp(t.M('ABSOLUTE',t.M('SUBTRACT',n2,.50)),.011,.002); c=t.mix(t.mul(tide,t.ramp(n1,.3,.6,.15,.62)),c,(.050,.022,.009)); c=t.mix(t.mul(t.ramp(n2,.50,.54),.45),c,(.060,.028,.011)); c=t.mix(t.mul(pud,.55),c,(.022,.010,.004))
    bl=t.mul(t.ramp(t.add(ed,t.mul(n1,-3.2)),.6,-1.1),t.ramp(n2,.36,.56,.25,1.)); jt=t.ramp(t.add(mt,t.mul(n1,-5.)),.9,-1.8); bl=t.M('MINIMUM',t.add(t.mul(bl,.80),t.mul(jt,.85)),.92); bl=t.mul(bl,t.M('SUBTRACT',1.,side)); c=t.mix(bl,c,t.mix(t.ramp(fine,.35,.65),(.30,.255,.185),(.52,.465,.365)))
    c=t.mix(t.mul(t.ramp(mt,.45,.12),.95),c,(.010,.006,.004)); r=t.add(r,t.mul(bl,.38)); r=t.M('MINIMUM',r,.95)
    ds=t.mul(t.ramp(t.n('SeparateXYZ',None,_0=t.n('NewGeometry').outputs['Normal']).outputs[2],.8,1.),t.ramp(blot,.62,.40,0,.09),t.ramp(wet,.5,.1)); c=t.mix(ds,c,(.26,.235,.19)); r=t.add(r,t.mul(ds,.6))
    dry=t.M('SUBTRACT',1.,pud); h=t.bump(t.add(fib,t.mul(fib2,.8)),.00022,t.mul(dry,.75)); h=t.bump(fine,.00005,t.mul(dry,.5),h); h=t.bump(node,.0004,.6,h); h=t.bump(t.add(fine,n1),.00030,t.mul(bl,.9),h)
    c=t.mix(1.,c,(.20,.125,.085),'MULTIPLY'); t.m['泡深']=1
    return t.out(t.bsdf(Base_Color=c,Roughness=r,IOR=1.48,Coat_Weight=t.mul(pud,.9),Coat_Roughness=.015,Coat_IOR=1.33,Normal=h))
def m_黑水(t):
    a=t.noise(26,4,.6,.8); film=t.ramp(a,.50,.66); return t.out(t.bsdf(Base_Color=t.mix(film,(.0045,.0022,.0009),(.030,.017,.008)),Roughness=t.mul(film,.22),IOR=1.333,Normal=t.bump(t.noise(60,2),.0002,.3)))
def m_不锈钢(t):
    v=t.cyl(); q=t.xyz(t.img('teaware_mask.jpg',v)); z=t.xyz()[2]; br=t.noise(1.,3,.7,0,t.n('CombineXYZ',None,_0=t.xyz(v)[0],_1=z,_2=0.).outputs[0],(5.,5200.,1.)); big=t.noise(16,4,.6,.6); f=t.noise(700,3,.7); dirt=t.mul(t.attr('dirt'),t.ramp(big,.3,.6,.35,1.))
    sc=t.mul(q[1],t.ramp(big,.3,.6,.55,1.1)); c=t.mix(t.ramp(big,.35,.7),(.52,.505,.475),(.60,.585,.55)); c=t.mix(t.mul(dirt,.85),c,(.055,.030,.013)); c=t.mix(t.mul(sc,.75),c,(.55,.52,.46)); c=t.mix(t.mul(q[0],.38),c,(.26,.24,.21))
    r=t.add(.17,t.ramp(br,.3,.7,0,.09)); r=t.add(r,t.ramp(big,.4,.75,0,.12)); r=t.add(r,t.mul(q[0],.20)); r=t.add(r,t.mul(sc,.42)); r=t.add(r,t.mul(dirt,.3)); r=t.M('MINIMUM',t.add(r,t.mul(q[2],.12)),.9)
    h=t.bump(br,.00005,.35); h=t.bump(t.noise(20,2,.5),.0011,.30,h); h=t.bump(q[2],.0001,.6,h); h=t.bump(t.mul(sc,t.add(.6,f)),.00015,.7,h)
    return t.out(t.bsdf(Base_Color=c,Metallic=t.M('SUBTRACT',1.,t.M('MINIMUM',t.add(t.mul(sc,.62),t.mul(dirt,.6)),1.)),Roughness=r,Anisotropic=.45,Normal=h))
def m_黑胶木(t):
    big=t.noise(30,5,.62,.4); f=t.noise(2100,2,.6); scr=t.noise(1.,2,.5,0,t.P(),(60.,1500.,90.)); w=t.mul(t.attr('wear'),t.ramp(big,.3,.6,.4,1.)); up=t.ramp(t.n('SeparateXYZ',None,_0=t.n('NewGeometry').outputs['Normal']).outputs[2],.6,1.); dust=t.mul(up,t.ramp(big,.40,.66,.06,.42))
    c=t.mix(t.ramp(big,.3,.7),(.0085,.0080,.0078),(.017,.016,.015)); c=t.mix(t.ramp(scr,.64,.72,0,.5),c,(.06,.057,.052)); c=t.mix(dust,c,(.16,.145,.12)); drop=t.noise(330,2,.4); c=t.mix(t.ramp(drop,.70,.73,0,.35),c,(.22,.20,.17))
    r=t.add(.44,t.ramp(big,.3,.7,-.08,.12)); r=t.M('SUBTRACT',r,t.mul(w,.24)); r=t.add(r,t.mul(dust,.4)); return t.out(t.bsdf(Base_Color=c,Roughness=r,IOR=1.5,Normal=t.bump(t.add(f,t.mul(scr,.5)),.00008,t.M('SUBTRACT',.55,t.mul(w,.45)))))
def m_丝印(t):
    k=t.img('teaware_label.jpg',t.n('TexCoord').outputs['UV']); return t.out(t.n('MixShader',None,_0=t.mul(k,.85),_1=t.n('BsdfTransparent').outputs[0],_2=t.bsdf(Base_Color=(.50,.485,.44),Roughness=.6)).outputs[0])
def m_指示灯(t): return t.out(t.bsdf(Base_Color=(.20,.012,.006),Roughness=.18,Transmission_Weight=.3,Emission_Color=(1.,.10,.02,1),Emission_Strength=.9))
def m_电线(t): f=t.noise(140,4); return t.out(t.bsdf(Base_Color=t.mix(t.ramp(f,.4,.7),(.014,.013,.012),(.060,.053,.043)),Roughness=.52))

class Mesh:
    def __init__(s): s.V=[]; s.F=[]; s.I=[]; s.A={}; s.n=0; s.f=0
    def add(s,V,F,mi=0,**a):
        V=np.asarray(V,float).reshape(-1,3); s.V.append(V); s.F+=[tuple(int(i)+s.n for i in q) for q in F]; s.I+=[mi]*len(F) if np.isscalar(mi) else list(mi)
        for k in set(s.A)|set(a):
            if k not in s.A: s.A[k]=[np.zeros(s.n)]
            s.A[k].append(np.broadcast_to(np.asarray(a.get(k,0.),float),(len(V),)).copy())
        s.n+=len(V); return s
    def make(s,name,mats,face=None,smooth=True,sharp=None):
        me=D.meshes.new(name); V=np.vstack(s.V); me.from_pydata(V.tolist(),[],s.F); [me.materials.append(m) for m in mats]; me.polygons.foreach_set('material_index',np.array(s.I,np.int32))
        for k,v in s.A.items(): me.attributes.new(k,'FLOAT','POINT').data.foreach_set('value',np.concatenate(v).astype(np.float32))
        for k,v in (face or {}).items(): me.attributes.new(k,'FLOAT','FACE').data.foreach_set('value',np.asarray(v,np.float32))
        if smooth: me.shade_smooth() if sharp is None else (me.shade_smooth(),me.set_sharp_from_angle(angle=sharp))
        me.update(); return me
def smooth(P,ds=.0005):
    """render script"""
    P=[tuple(p)+(0,)*(3-len(p)) for p in P]; cut=[0]+[i for i in range(1,len(P)-1) if P[i][2]]+[len(P)-1]; out=[]
    for a,b in zip(cut,cut[1:]):
        Q=np.array([p[:2] for p in P[a:b+1]])*mm; n=len(Q); T=np.zeros(n); T[1:]=np.cumsum(np.sqrt(np.linalg.norm(np.diff(Q,axis=0),axis=1))); m=np.zeros_like(Q)
        for i in range(n):
            if n==2: m[i]=(Q[1]-Q[0])/(T[1]-T[0])
            elif i in(0,n-1): j=0 if i==0 else n-2; m[i]=(Q[j+1]-Q[j])/(T[j+1]-T[j])
            else: h0,h1=T[i]-T[i-1],T[i+1]-T[i]; d0,d1=(Q[i]-Q[i-1])/h0,(Q[i+1]-Q[i])/h1; m[i]=(d0*h1+d1*h0)/(h0+h1)
        for i in range(n-1):
            h=T[i+1]-T[i]; k=max(1,int(math.ceil(np.linalg.norm(Q[i+1]-Q[i])/ds)))
            for j in range(k): u=j/k; out.append((2*u**3-3*u*u+1)*Q[i]+(u**3-2*u*u+u)*h*m[i]+(3*u*u-2*u**3)*Q[i+1]+(u**3-u*u)*h*m[i+1])
    out.append(np.array(P[-1][:2])*mm); A=np.array(out); A[:,0]=np.maximum(A[:,0],0); return A
def lathe(P,seg=160,warp=None):
    """render script"""
    P=np.asarray(P); th=np.arange(seg)*PI2/seg; V=[];K=[];TH=[]; rows=[]
    for i,(r,z) in enumerate(P):
        if r<1e-7: rows.append((sum(map(len,V)),1)); V.append(np.array([(0,0,z)])); K.append([i]); TH.append([0.])
        else: rows.append((sum(map(len,V)),seg)); V.append(np.c_[r*np.cos(th),r*np.sin(th),np.full(seg,z)]); K.append([i]*seg); TH.append(th)
    F=[]
    for (a,n),(b,m) in zip(rows,rows[1:]):
        for j in range(seg):
            k=(j+1)%seg
            if n==1 and m==1: break
            F.append((a,b+k,b+j) if n==1 else (a+j,a+k,b) if m==1 else (a+j,a+k,b+k,b+j))
    V=np.vstack(V); K=np.concatenate(K).astype(int); TH=np.concatenate(TH)
    if warp: V=warp(V)
    return V,F,K,TH
def hand(seed,e=.0035,tilt=.0003,top=.06):
    """render script"""
    R=random.Random(seed); a,b,c,d=[R.uniform(0,PI2) for _ in range(4)]; e2,e3=e*R.uniform(.5,1),e*R.uniform(.2,.6)
    def f(V):
        V=V.copy(); t=np.arctan2(V[:,1],V[:,0]); k=1+(e2*np.cos(2*t+a)+e3*np.cos(3*t+b))*np.clip(V[:,2]/top,0,1); r=np.hypot(V[:,0],V[:,1]); V[:,0]*=k; V[:,1]*=k; V[:,2]+=tilt*np.cos(t+c)*np.clip(V[:,2]/top,0,1)**2*r/.03; return V
    return f
def r_at(inner,z): I=inner[::-1]; return float(np.interp(z,I[:,1],I[:,0]))
def tea(inner,level,seg=160,warp=None,glass=False,theta=22,nr=46):
    """render script"""
    a=math.atan2(r_at(inner,level+.001)-r_at(inner,level-.001),.002); h=math.sqrt(2)*LC*math.sqrt(max(0,1-math.sin(min(1.55,math.radians(theta)+a)))); zc=level+h; Rr=r_at(inner,zc); u=np.arange(1,nr+1)/nr; rho=1-(1-u)**1.5
    z=lambda r:level+h*np.exp(-(Rr-r)/LC); e=0 if glass else .00012; top=[(0,float(z(0)))]+[(x*Rr+(e if x==1 else 0),float(z(x*Rr))) for x in rho]; V1,F1,_,_=lathe(top[::-1],seg,warp); F1=[f for f in F1]
    side=[(Rr+e,zc)]+[(r+e*(r>1e-6),y-e*(y<zc-.002)) for r,y in inner if y<zc-1e-6]; V2,F2,_,_=lathe(side[::-1],seg,warp); m=Mesh().add(V1,F1).add(V2,F2)

    I=np.array(side); vol=abs(np.trapezoid(I[:,0]**2,I[:,1])) ; return m,zc,dict(R=Rr,h=vol/Rr**2,nr=nr,seg=seg,nt=len(V1),nf=len(F1),level=level)
def tea_mesh(name,inner,level,seg,warp,glass=False):
    m,zc,inf=tea(inner,level,seg,warp,glass); n=len(m.F); io=np.full(n,1.333/1.474 if glass else 1.333); io[:inf['nf']]=1.333; return m.make(name,[mat(m_茶汤)],{'ior':io}),zc,inf
def frames(P,up=(0,1,0)):
    P=np.asarray(P,float); T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]; U=np.tile(np.array(up,float),(len(P),1)); U-=T*(U*T).sum(1)[:,None]; U/=np.linalg.norm(U,axis=1)[:,None]; return P,T,U,np.cross(T,U)
def sweep(P,sec,up=(0,1,0),cap=True):
    """render script"""
    P,T,U,W=frames(P,up); n=len(P); V=[]
    for i in range(n): s=np.asarray(sec(i,i/(n-1))); V.append(P[i]+s[:,:1]*U[i]+s[:,1:]*W[i])
    k=len(V[0]); F=[(i*k+j,i*k+(j+1)%k,(i+1)*k+(j+1)%k,(i+1)*k+j) for i in range(n-1) for j in range(k)]
    if cap: F+=[tuple(range(k))[::-1],tuple(range((n-1)*k,n*k))]
    return np.vstack(V),F
def circ(r,n=20): a=np.arange(n)*PI2/n; return np.c_[r*np.cos(a),r*np.sin(a)]
def rrect(w,h,r,n=5):
    a=[];
    for cx,cy,s in((w/2-r,h/2-r,0),(-w/2+r,h/2-r,1),(-w/2+r,-h/2+r,2),(w/2-r,-h/2+r,3)): a+=[(cx+r*math.cos(math.pi/2*(s+i/n)),cy+r*math.sin(math.pi/2*(s+i/n))) for i in range(n+1)]
    return np.array(a)
def dense(s,step=.0011):
    """render script"""
    o=[]
    for a,b in zip(s,np.roll(s,-1,0)): k=max(1,int(np.linalg.norm(b-a)/step)); o+=[a+(b-a)*j/k for j in range(k)]
    return np.array(o)
def spline(P,n): return smooth_path(np.asarray(P,float),n)
def smooth_path(Q,n):
    T=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Q,axis=0),axis=1))]; u=np.linspace(0,T[-1],n); m=np.gradient(Q,T,axis=0); out=[]
    for x in u: i=min(len(T)-2,max(0,int(np.searchsorted(T,x,side='right'))-1)); h=T[i+1]-T[i]; s=(x-T[i])/h; out.append((2*s**3-3*s*s+1)*Q[i]+(s**3-2*s*s+s)*h*m[i]+(3*s*s-2*s**3)*Q[i+1]+(s**3-s*s)*h*m[i+1])
    return np.array(out)
def beads(L,name,m,seed=0):
    """render script"""
    R=random.Random(seed); M=Mesh(); n=14; k=6
    for p,nn,r,hh,dr in L:
        nn=Vector(nn).normalized(); dn=Vector((0,0,-1)); d=dn-nn*dn.dot(nn); u=(d if d.length>.15 else nn.orthogonal()).normalized(); w=nn.cross(u); p=Vector(p); a1,a2=R.uniform(0,6),R.uniform(0,6); e=.13 if r>.0006 else .05; V=[]
        for j in range(k+1):
            q=math.pi/2*j/k; cr,ch=math.cos(q)**.8 if j<k else 0,math.sin(q)
            for i in range(n):
                t=PI2*i/n; g=r*cr*(1+e*math.cos(2*t+a1)+e*.6*math.cos(3*t+a2)); x=g*math.cos(t); x=x*(1+dr) if x<0 else x; y=g*math.sin(t)*(1-.35*dr/(1+dr)*(x<0)*min(1,-x/(r*(1+dr)+1e-9))); sag=1+.25*min(1,dr)*(x/r); V.append(p+u*x+w*y+nn*(ch*r*hh*sag-.00006*(j==0)))
                if j==k: break
        b=k*n; F=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(k-1) for i in range(n)]+[((k-1)*n+i,(k-1)*n+(i+1)%n,b) for i in range(n)]+[tuple(range(n))[::-1]]; M.add([tuple(v) for v in V],F)
    return M.make(name,[m])
def leaf(M,pos,rot,L,W,seed,mi=0):
    """render script"""
    R=random.Random(seed); nx,ny=12,6; k1,k2,tw,f=R.uniform(-1.6,1.6),R.uniform(.5,2.2)*R.choice((1,1,-1)),R.uniform(-1.2,1.2),R.uniform(0,6); V=[];U=[];S=[]
    for i in range(nx+1):
        s=i/nx; wd=W*(math.sin(math.pi*min(1,s*.94+.04))**.75)*(1+.10*math.sin(s*17+f))
        for j in range(ny+1):
            v=j/ny*2-1; a=k2*v; x=L*(s-.5); y=wd*(math.sin(a)/k2 if abs(k2)>.1 else v); z=wd*(1-math.cos(a))/k2+.06*W*math.sin(s*21+v*3+f); b=tw*(s-.5); y,z=y*math.cos(b)-z*math.sin(b),y*math.sin(b)+z*math.cos(b); q=k1*(s-.5); x,z=x*(math.sin(q)/q if abs(q)>.05 else 1),z+L*(s-.5)*math.sin(q)*.5; V.append(tuple(Vector(pos)+rot@Vector((x,y,z)))); U.append(s); S.append(v)
    M.add(V,[(i*(ny+1)+j,(i+1)*(ny+1)+j,(i+1)*(ny+1)+j+1,i*(ny+1)+j+1) for i in range(nx) for j in range(ny)],mi,lu=U,lv=S,rnd=R.random()); return M
def rotm(R,flat=.35): return Matrix.Rotation(R.uniform(0,PI2),3,'Z')@Matrix.Rotation(R.gauss(0,flat),3,'X')@Matrix.Rotation(R.gauss(0,flat),3,'Y')
g_=lambda x,c,w:np.exp(-((x-c)/w)**2)
def paint(P,K,lip,side=1):
    """render script"""
    A=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]*1e3; return dict(arc=side*(A[lip]-A[K]))

CU_IN=[(48.45,61.95),(47.55,60.4),(44.6,53.6),(41.4,44),(36.8,32.5),(29.6,22.8),(20,17.2),(10,15.5),(0,15.2)]
def gaiwan_bowl():
    o=smooth([(0,11.6),(16.6,11.4),(18.1,9.6),(18.7,8.1,1),(19.4,7.95),(20.7,7.95),(21.3,8.2,1),(21.7,9.4),(22.1,13),(24.6,15.6),(31.2,21.6),(38.2,31.2),(42.6,43),(45.8,53.2),(48.2,59.8),(48.95,61.7),(48.8,62.05)]); i=smooth([(48.8,62.05)]+CU_IN); P=np.vstack([o,i[1:]]); n=len(o); w=hand(5,.0028); V,F,K,T=lathe(P,224,w); r,z,inn=P[K,0],P[K,1],K>=n
    bare=((r>.0181)&(r<.0214)&(z<.0088)&~inn)*1.; dirt=np.where(inn,.42*g_(z,.0520,.0012)+.20*g_(z,.0565,.0024)+.22*g_(z,.018,.003)+.02,.0)+.55*g_(r,.0221,.0009)*(z<.0135)*~inn+.10*g_(z,.0615,.0008)
    return Mesh().add(V,F,0,bare=bare,dirt=dirt,tint=np.exp(-np.abs(z-.045)/.010),**paint(P,K,n-1)).make('盖碗_碗',[mat(m_蓝线瓷碗)]),i,w
def gaiwan(level=.0470,wet=True):
    bowl,inn,w=gaiwan_bowl(); L=[('碗',bowl,(0,0,0),None,None)]
    if level:
        t,zc,inf=tea_mesh('盖碗_茶汤',inn,level,224,w); L.append(('茶汤',t,(0,0,0),'碗',inf)); R=random.Random(4); M=Mesh()
        for k in range(105):
            z=.0182+(level-.0182-.0035)*R.random()**1.25; rr=(r_at(inn,z)-.0075)*math.sqrt(R.random()); a=R.uniform(0,PI2); leaf(M,(rr*math.cos(a),rr*math.sin(a),z),rotm(R,.45),R.uniform(.010,.021),R.uniform(.0026,.0052),k)
        for k in range(16): z=R.uniform(level-.007,level-.0022); a=R.uniform(0,PI2); rr=R.uniform(0,.032); leaf(M,(rr*math.cos(a),rr*math.sin(a),z),rotm(R,.3),R.uniform(.008,.012),R.uniform(.0022,.0034),k+500,1)
        for V in M.V: r=np.hypot(V[:,0],V[:,1]); I=inn[::-1]; k=np.minimum(1,.0455/np.maximum(r,1e-9)); V[:,:2]*=k[:,None]; V[:,2]=np.minimum(np.maximum(V[:,2],np.interp(r*k,I[:,0],I[:,1])+.0007),level-.0004)
        L.append(('泡开的茶叶',M.make('盖碗_茶叶',[mat(m_茶叶),mat(m_花瓣)]),(0,0,0),'碗',None)); L.append(('沿边的泡',bubbles(inf,level,w,3,34),(0,0,0),'碗',None))
    return L
def bubbles(inf,level,warp,seed,n):
    R=random.Random(seed); L=[]; a0=[R.uniform(0,PI2) for _ in range(3)]
    for k in range(n): r=R.uniform(.00025,.00095); a=R.choice(a0)+R.gauss(0,.22); d=r*.9+abs(R.gauss(0,.0011)); q=inf['R']-d; h=level+math.sqrt(2)*LC*.45*math.exp(-d/LC); p=warp(np.array([(q*math.cos(a),q*math.sin(a),h)]))[0]; L.append((tuple(p),(0,0,1),r,.85,0))
    return beads(L,'茶泡',mat(m_气泡),seed)
def gaiwan_lid(dirty=1.):
    o=smooth([(0,15.4),(12,15.0),(24,13.0),(35.3,7.9),(42.6,1.4),(43.9,.15),(44.35,0),(44.5,.35)]); i=smooth([(44.5,.35),(43.6,2.0),(36.2,9.8),(25,15.2),(14.6,17.4),(11.9,18.3),(11.0,20.2),(11.3,23.5),(12.6,26.6),(13.2,27.7,0),(12.7,28.1),(11.9,27.9),(10.6,25.2),(9.0,21.6),(6,20.1),(0,19.8)]); P=np.vstack([o,i[1:]]); n=len(o); V,F,K,T=lathe(P,224,hand(9,.003,.00025,.03)); r,z,un=P[K,0],P[K,1],K<n
    lump=.55+.45*np.sin(T*2+1)*np.sin(T*5+.4)+.25*np.sin(T*13); e=.0445-r
    dirt=dirty*np.clip(np.where(un,1.05*np.exp(-e/.0021)*(.55+.45*lump)+.50*g_(e,.0052,.0008)*lump+.03,.95*np.exp(-e/.0008)*lump+.42*np.exp(-e/.0035)*np.clip(lump-.55,0,1)+.35*g_(r,.0118,.0012)*(z<.0195)+.30*(r<.0095)*g_(z,.0205,.0012)),0,1.2)
    bare=((z>.02765)&(r>.0112)&(r<.0131))*.85; return Mesh().add(V,F,0,dirt=dirt,bare=bare,**paint(P,K,n-1,-1)).make('盖碗_盖',[mat(m_蓝线瓷盖)])
def saucer():
    o=smooth([(0,4.6),(24.5,4.5),(26.2,2.2),(26.7,.15,1),(27.2,0),(29.0,0),(29.5,.2,1),(30,2.6),(33,5.0),(42,8.0),(50.5,10.8),(55.2,13.2),(55.9,13.85),(55.6,14.05)]); i=smooth([(55.6,14.05),(54.4,13.5),(49.5,11.8),(40,9.6),(29,8.6),(26.3,9.4),(24.9,9.5),(23.7,8.3),(22.6,7.9),(12,7.8),(0,7.8)]); P=np.vstack([o,i[1:]]); n=len(o); V,F,K,T=lathe(P,224,hand(11,.003,.0002,.014)); r,z,t=P[K,0],P[K,1],K>=n
    dirt=np.where(t,.75*g_(r,.0236,.0013)+.38*g_(r,.0275,.002)*(.5+.5*np.sin(T*3))+.30*g_(r+.0016*np.sin(T*2),.0395,.0009)*(np.sin(T+1)>-.3)+.015,.0); bare=((r>.0264)&(r<.0296)&(z<.0012)&~t)*1.; return Mesh().add(V,F,0,dirt=dirt,bare=bare,**paint(P,K,n-1,-1)).make('盖碗_托',[mat(m_蓝线瓷托)])
CUPS=[dict(m=0,f=0,h=1,lv=.0262,ex=.0),dict(m=.055,f=-.9,h=.965,lv=.0240,ex=.6),dict(m=-.045,f=.35,h=.955,lv=.0252,ex=.3),dict(m=.02,f=-.3,h=1.0,lv=.0,ex=1.),dict(m=.07,f=-1.6,h=.985,lv=.0125,ex=.8)]
def cup(i=0,level=None):
    """render script"""
    c=CUPS[i%5]; level=c['lv'] if level is None else level; f=lambda P:[(r*(1+c['m']*math.sin(math.pi*min(1,z/36)))+c['f']*max(0,z/36)**5,z*c['h'] if z>5 else z,*k) for r,z,*k in P]
    o=smooth(f([(0,3.4),(11.6,3.3),(12.6,1.8),(13.0,.15,1),(13.4,0),(14.7,0),(15.1,.2,1),(15.45,1.4),(15.7,4.4),(18.2,6.4),(23.2,12),(27.1,21),(29.4,29.6),(30.75,35),(30.95,35.8),(30.75,36)])); inn=smooth(f([(30.75,36),(30.3,35.6),(28.7,29.4),(26.1,21.2),(22.0,13),(16.6,8.3),(8.5,6.7),(0,6.5)])); P=np.vstack([o,inn[1:]]); n=len(o); w=hand(20+i,.0045,.00035,.036); V,F,K,T=lathe(P,192,w); r,z,ii=P[K,0],P[K,1],K>=n
    bot=float(inn[-1,1]); tl=max(level,.0145)
    dirt=np.where(ii,(.55+.45*c['ex'])*(.95*g_(z,bot+.0016+.0004*np.sin(T*3+i),.0011)*(.6+.4*np.sin(T*2+i))+.32*g_(r,.0075,.0009)*(z<bot+.001)*(np.sin(T+i)>-.5)+.08*(z<bot+.0015))+.42*g_(z,tl+.0036+.0003*np.sin(T*2+i*2),.0005)+.24*g_(z,tl+.0065+.0005*np.sin(T+i),.0004)+.02*(z<tl+.004)+.03*c['ex'],.35*g_(z,.0044,.0007)*(r<.0175)); bare=((r>.0126)&(r<.0152)&(z<.0009)&~ii)*1.
    if i%5==3:
        a=(T-1.1+math.pi)%PI2-math.pi; k=np.clip(1-(a/.062)**2,0,1)*np.clip((z-.0338)/.0022,0,1); V[:,2]-=.0016*k*(1+.35*np.sin(a*190)); bare=np.maximum(bare,(k>.10)*1.); dirt=np.maximum(dirt,.35*(k>.05))
    M=Mesh().add(V,F,0,dirt=dirt,bare=bare,tint=np.exp(-np.abs(z-level-.001)/.007) if level else 0.,**paint(P,K,n-1)); L=[('杯',M.make(f'小杯{i}',[mat(m_蓝线瓷杯)]),(0,0,0),None,None)]
    if level:
        t,zc,inf=tea_mesh(f'小杯{i}_茶汤',inn,level,192,w); L.append(('茶汤',t,(0,0,0),'杯',inf)); L.append(('沿边的泡',bubbles(inf,level,w,30+i,9),(0,0,0),'杯',None)); R=random.Random(i); m2=Mesh()
        for k in range(4): a=R.uniform(0,6); q=R.uniform(.002,.013); leaf(m2,(q*math.cos(a),q*math.sin(a),bot+.0008+abs(q)*.03),rotm(R,.06),R.uniform(.0014,.0042),R.uniform(.0005,.0011),k+i*9)
        L.append(('茶末',m2.make('茶末',[mat(m_茶叶)]),(0,0,0),'杯',None))
    return L
def pitcher(level=.0375):
    lip=lambda V:_spout(V); o=smooth([(0,1.6),(20,1.4),(26,.35),(28.5,0),(31,.5),(33.6,3.2),(35.0,8),(35.9,18),(35.7,34),(33.8,48),(32.6,58),(33.6,67),(35.5,72.6),(35.75,73.6),(35.2,74.3),(34.4,74.2)]); inn=smooth([(34.4,74.2),(33.9,73.2),(31.8,67),(30.8,58),(32.0,48),(33.9,34),(34.1,18),(33.1,9.6),(30.5,6.4),(24,5.2),(0,4.8)]); m,zc,inf=tea(inn,level,192,None,True)
    cut=np.vstack([inn[inn[:,1]>zc+1e-5],[(inf['R'],zc)]]); V,F,_,_=lathe(np.vstack([o,cut[1:]]),192); M=Mesh().add(lip(V),F)
    H=spline([(34.6,0,57),(41,0,59.5),(52,0,58),(58.5,0,47),(56.5,0,32),(47,0,22.5),(38.5,0,20),(35.3,0,19.2)],64)*mm; V2,F2=sweep(H,lambda i,u:circ(.0028*(1+.55*max(0,1-u/.07)+.5*max(0,1-(1-u)/.06))*(1.0 if .02<u<.98 else 1),20)); V2=V2@np.array(((math.cos(-.5),math.sin(-.5),0),(-math.sin(-.5),math.cos(-.5),0),(0,0,1))); M.add(V2,F2)
    io=np.full(len(m.F),1.333/1.474); io[:inf['nf']]=1.333; L=[('玻璃',M.make('公道杯_玻璃',[mat(m_玻璃)]),(0,0,0),None,None),('茶汤',m.make('公道杯_茶汤',[mat(m_茶汤)],{'ior':io}),(0,0,0),'玻璃',inf)]
    R=random.Random(7); W=[];T=[]
    for k in range(120):
        z=R.uniform(.012,.066); r=float(np.interp(z,o[16:,1],o[16:,0])); dz=.0005; s=(float(np.interp(z+dz,o[16:,1],o[16:,0]))-r)/dz; a=R.uniform(0,PI2); L_=min(.0021,R.lognormvariate(-7.75,.55)); W.append(((r*math.cos(a),r*math.sin(a),z),(math.cos(a),math.sin(a),-s),L_,.42,(.9*R.random() if L_>.0009 else .1)))
    for k in range(95):
        z=zc+.0025+(.071-zc-.0025)*R.random()**1.35; I=inn[::-1]; r=float(np.interp(z,I[:,1],I[:,0])); s=(float(np.interp(z+.0005,I[:,1],I[:,0]))-r)/.0005; a=R.gauss(2.6,1.0) if k%3 else R.uniform(0,PI2); q=min(.0024,R.lognormvariate(-7.35,.55)); T.append(((r*math.cos(a),r*math.sin(a),z),(-math.cos(a),-math.sin(a),s),q,.40,(R.uniform(.8,3.2) if q>.0009 else .2)))
    L+=[('外壁水珠',beads(W,'公道杯_水珠',mat(m_水珠),1),(0,0,0),'玻璃',None),('里壁挂的茶',beads(T,'公道杯_茶珠',mat(m_茶珠),2),(0,0,0),'玻璃',None),('沿边的泡',bubbles(inf,level,lambda v:v,8,22),(0,0,0),'玻璃',None)]; return L
def _spout(V,a0=math.pi*.62):
    V=V.copy(); z=np.clip((V[:,2]-.061)/.013,0,1); z=z*z*(3-2*z); t=np.arctan2(V[:,1],V[:,0]); a=(t-a0+math.pi)%PI2-math.pi; k=np.exp(-(a/.26)**2)*z; n=np.exp(-((abs(a)-.52)/.20)**2)*z; r=np.hypot(V[:,0],V[:,1]); q=(r+.0072*k-.0016*n)/np.maximum(r,1e-9); V[:,0]*=q; V[:,1]*=q; V[:,2]+=.0012*k; return V
CUPAT=((-.092,-.057,.021),(-.031,-.019,.021),(-.068,.052,.021),(.120,.006,.037))
free=lambda x,y:all((x-a)**2+(y-b)**2>c*c for a,b,c in CUPAT)
def tray():
    R=random.Random(3); rs=np.random.default_rng(3); M=Mesh(); X,Y,T_=.46,.28,.0349; fw=.020
    blobs=[(rs.uniform(-.2,.2),rs.uniform(-.12,.12),rs.uniform(.015,.05)) for _ in range(9)]+[(-.02,-.02,.09),(-.09,.02,.07),(.12,.01,.06)]; wetf=lambda x,y:np.clip(sum(np.exp(-((x-a)**2+(y-b)**2)/c**2) for a,b,c in blobs),0,1)
    SP=[]
    def board(cx,cy,L,w,z0,z1,axis,rd,mitre=0,nl=24,bend=0.,chew=.0):
        """render script"""
        s0=dense(rrect(w,z1-z0,rd,5),.0011 if chew else .05); n=len(s0); V=[];lu=[];lv=[];ed=[];mt=[]; sg=1 if (cy if axis=='x' else cx)>0 else -1; H_=z1-z0; ph=rs.uniform(0,PI2,(4,6)); fr=rs.uniform(30,420,(4,6)); chips=[(rs.integers(0,4),rs.uniform(-L/2,L/2),rs.uniform(.0012,.0045),rs.uniform(.5,1.7)) for _ in range(int(L*(38 if mitre else 9)))]
        for i in range(nl+1):
            u=i/nl*2-1
            for a,b in s0:
                h=L/2-(mitre*(w/2-a*sg)+.00014 if mitre else 0); l=u*h; ca,cb=(w/2-abs(a)),(H_/2-abs(b)); q=(0 if a>0 else 1)+(0 if b>0 else 2)
                if chew and max(ca,cb)<rd*1.15:
                    k=chew*(.55+.5*float(np.sum(np.sin(l*fr[q]+ph[q])))/2.4); k=max(0,k)+sum(chew*c_*max(0,1-((l-y_)/w_)**2) for q_,y_,w_,c_ in chips if q_==q); k*=min(1,(rd*1.15-max(ca,cb))/(rd*.6)); a-=math.copysign(k,a); b-=math.copysign(k*.8,b)
                z=b+(z0+z1)/2+bend*(1-u*u); V.append((cx+l,cy+a,z) if axis=='x' else (cx+a,cy+l,z)); lu.append(l); lv.append(a); ed.append(ca*1e3); mt.append(min(9,(h-abs(l))*1e3) if mitre else 9.)
        F=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(nl) for j in range(n)]+[tuple(range(n))[::-1],tuple(range(nl*n,nl*n+n))]; F=F if axis=='x' else [f[::-1] for f in F]
        V=np.array(V); inn=np.abs(V[:,0])<X/2-fw+.0005; inn&=np.abs(V[:,1])<Y/2-fw+.0005; side=np.clip((z1-.0016-V[:,2])/.003,0,1)*inn; wet=wetf(V[:,0],V[:,1])*np.where(inn,1,.45)+.35*np.clip((.006-V[:,2])/.006,0,1); a0=R.random(); lr=R.random(); M.add(V,F,0,lu=np.array(lu),lv=np.array(lv)+lr,rnd=a0,wet=np.clip(wet,0,1),side=side,ed=np.array(ed),mt=np.array(mt))
        if chew:
            for _ in range(int(L*(170 if mitre else 26))):
                l=R.uniform(-.47,.47)*(L-(2*w if mitre else 0)); e=R.choice((-1,1)); ln=R.uniform(.0010,.0048); t_=R.uniform(.00004,.00013); a=e*(w/2-rd*.45); z=z1-rd*.42; up=R.uniform(-.0001,.0007); ou=e*R.uniform(-.0002,.0006); sd=R.choice((-1,1)); P=[(l,a-t_,z),(l,a+t_,z+t_),(l+sd*ln*.55,a+ou*.4+t_*.7,z+up*.45),(l+sd*ln*.55,a+ou*.4-t_*.7,z+up*.45),(l+sd*ln,a+ou,z+up)]; SP.append(([(cx+x,cy+y,q) if axis=='x' else (cx+y,cy+x,q) for x,y,q in P],a0,lr))
    for s in(-1,1): board(0,s*(Y/2-fw/2),X-.0002,fw,.0025,.0368,'x',.0034,1,230,0,.00042); board(s*(X/2-fw/2),0,Y-.0002,fw,.0025,.0368,'y',.0034,1,150,0,.00042)
    n=30; pitch=(X-2*fw)/n
    for i in range(n): board(-X/2+fw+pitch*(i+.5)+R.gauss(0,.00025),0,Y-2*fw+.004,pitch-.0040+R.gauss(0,.0003),.0268,T_-abs(R.gauss(0,.00007)),'y',.0015,0,70,-abs(R.gauss(0,.00010)),.00022)
    for y in(-.055,.055): board(0,y,X-2*fw,.014,.0195,.0267,'x',.001)
    for P,a0,lr in SP: M.add(P,[(0,1,2,3),(3,2,4)],0,lu=0.,lv=lr,rnd=a0,ed=-1.,mt=9.)
    x,y=X/2-fw+.001,Y/2-fw+.001; M.add([(-x,-y,.004),(x,-y,.004),(x,y,.004),(-x,y,.004)],[(0,1,2,3)],0,side=1.,wet=1.)
    nx,ny=60,36; V=[(-x+2*x*i/nx,-y+2*y*j/ny,.0188) for j in range(ny+1) for i in range(nx+1)]; M.add(V,[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i) for j in range(ny) for i in range(nx)],1)
    for sx in(-1,1):
        for sy in(-1,1): V,F,_,_=lathe([(0,0),(.006,0),(.0065,.0005),(.0065,.0032),(0,.0032)],20); M.add(V+np.array((sx*.205,sy*.115,0)),F,2)
    L=[('盘',M.make('茶盘',[mat(m_竹),mat(m_黑水),mat(m_黑胶木)],sharp=math.radians(50)),(0,0,0),None,None)]; m=Mesh(); c=[(R.uniform(-.17,.17),R.uniform(-.10,.10)) for _ in range(6)]
    for k in range(120):
        a,b=R.choice(c); X_,Y_=a+R.gauss(0,.05),b+R.gauss(0,.035); i=round((X_+X/2-fw)/pitch); gap=-X/2+fw+pitch*i
        if abs(X_)>.198 or abs(Y_)>.108: continue
        low=not free(X_,Y_)
        if low and k%5==0: continue
        if k%5: leaf(m,(gap+R.gauss(0,.0004),Y_,R.choice((.0193,.0195,.0195) if low else (.0193,.0195,.0300,.0325,.0335))),Matrix.Rotation(math.pi/2+R.gauss(0,.12),3,'Z')@Matrix.Rotation(R.uniform(.6,1.5),3,'X'),R.uniform(.006,.015),R.uniform(.0010,.0017),k)
        else: leaf(m,(X_,Y_,T_+.0007),rotm(R,.05),R.uniform(.004,.012),R.uniform(.0012,.0024),k)
    for k in range(200): leaf(m,(R.uniform(-.2,.2),R.uniform(-.11,.11),.0191),rotm(R,.1),R.uniform(.002,.009),R.uniform(.0006,.0018),k+900)
    L.append(('缝里的茶叶',m.make('茶盘_茶叶',[mat(m_茶叶)]),(0,0,0),'盘',None)); B=[]
    for k in range(330):
        a,b,cc=R.choice(blobs); x,y=a+R.gauss(0,cc*.8),b+R.gauss(0,cc*.6); q=(x+X/2-fw)/pitch%1*pitch;
        if abs(x)<X/2-fw and abs(y)<Y/2-fw and .0034<q<pitch-.0034 and free(x,y): r=min(.0030,R.lognormvariate(-7.2,.62),q-.0021,pitch-q-.0021); B.append(((x,y,T_-.00012),(0,0,1),max(r,.0003),.38,0))
    L.append(('盘上水珠',beads(B,'茶盘_水珠',mat(m_茶珠),5),(0,0,0),'盘',None)); return L
def kettle(cord=True):
    st,bk=mat(m_不锈钢),mat(m_黑胶木); M=Mesh(); b=smooth([(0,1),(70,1),(74,0),(76.5,1.2),(78,4),(78,12.5),(76.2,16.4),(72.5,18),(66,18.3),(64.5,17.2),(0,17.2)],.0011); V,F,K,T=lathe(b,128); M.add(V,F,0,wear=g_(b[K,1],.0155,.002)*.8)
    a0=-2.05
    na,nz=60,6; V=[];U=[]
    for j in range(nz+1):
        for i in range(na+1): a=a0+(i/na-.5)*.62; z=.0046+.0076*j/nz; V.append((.07806*math.cos(a),.07806*math.sin(a),z)); U.append((i/na,j/nz))
    F=[(j*(na+1)+i,j*(na+1)+i+1,(j+1)*(na+1)+i+1,(j+1)*(na+1)+i) for j in range(nz) for i in range(na)]; lab=Mesh().add(V,F).make('水壶_丝印',[mat(m_丝印)]); uv=lab.uv_layers.new()
    for l in lab.loops: uv.data[l.index].uv=U[l.vertex_index]
    a=a0+.44; c,s=math.cos(a),math.sin(a); Rz=np.array(((c,s,0),(-s,c,0),(0,0,1)))
    def box(w,d,h,x,z,mi,tilt=0): sec=rrect(w,h,.0012,4); V,F=sweep([(x-d,0,z),(x,0,z+tilt),(x+.0006,0,z+tilt)],lambda i,u:sec*(1 if i<2 else .93)); M.add(V@Rz,F,mi,wear=.6)
    box(.015,.004,.0090,.0790,.0090,0); box(.0112,.004,.0066,.0806,.0090,0,.0006)
    V,F=sweep(np.array([(.076,0,.0118),(.0788,0,.0118),(.0793,0,.0118)]),lambda i,u:circ((.0016,.0016,.0010)[i],16)); a=a0+.62; c,s=math.cos(a),math.sin(a); M.add(V@np.array(((c,s,0),(-s,c,0),(0,0,1))),F,1)
    if cord:
        V,F=sweep(spline([(-.030,-.066,.0065),(-.034,-.084,.0062),(-.046,-.115,.0034),(-.085,-.160,.0033),(-.104,-.205,.0034),(-.085,-.262,.0034),(-.064,-.310,.0036),(-.057,-.334,.0010),(-.054,-.346,-.018),(-.053,-.350,-.09),(-.053,-.350,-.40)],150),lambda i,u:circ(max(.0031,.0052-.045*u),14),(1,0,0)); M.add(V,F,2)
    L=[('底座',M.make('水壶_底座',[bk,mat(m_指示灯),mat(m_电线)],sharp=math.radians(40)),(0,0,0),None,None),('丝印',lab,(0,0,0),'底座',None)]
    M=Mesh(); o=smooth([(0,1.5),(58,1.5),(62,0),(66.5,0),(67.2,.6,1),(67.2,9.6),(66.6,10.4,1),(68.0,11.4),(68.1,13),(68.0,20),(66.8,60),(63.6,105),(60.2,136),(58.0,150),(55,156.5),(48,161),(45.6,161.6),(45,162.8),(44.3,163.2),(43.6,162.4),(43.4,158),(50,154),(56.5,140),(62.5,104),(65.6,60),(66.8,20),(60,14.5),(0,14)],.0011); V,F,K,T=lathe(o,160); z,r=o[K,1],o[K,0]
    fi=np.array([1 if z[list(f)].max()<.0102 and r[list(f)].max()<.0674 else 0 for f in F]); low=.60*np.exp(-np.clip(z-.0113,0,1)/.006)+.35*g_(z,.158,.003)
    M.add(V,F,fi,dirt=low,wear=.3)
    P=spline([(58,0,46),(68,0,52),(84,0,68),(98,0,98),(107,0,128),(118,0,151),(131,0,163.5),(140,0,166.4)],110)*mm; rad=lambda u:.0128*(1-u)**1.6+.0052+.0011*max(0,(u-.93)/.07)**2; V,F=sweep(P,lambda i,u:circ(rad(u),32),cap=False); n=len(V); M.add(V,F,0,dirt=np.repeat(.7*g_(np.linspace(0,1,110),.115,.03)+.55*g_(np.linspace(0,1,110),1.,.02),32)); V2,F2=sweep(P[40:],lambda i,u:circ(rad((i+40)/109)-.0008,32),cap=False); M.add(V2,[f[::-1] for f in F2],0,dirt=.8); b1=n-32; k0=M.n-32; M.F+=[(k0-len(V2)-32+32+j-0,k0-len(V2)-32+32+(j+1)%32,k0+(j+1)%32,k0+j) for j in range(32)]; M.I+=[0]*32

    P=spline([(-55,0,146),(-70,0,160),(-95,0,170),(-122,0,166),(-138,0,148),(-142,0,120),(-134,0,90),(-122,0,68),(-116,0,58)],90)*mm; V,F=sweep(P,lambda i,u:rrect(.023-.004*math.cos(PI2*u*1.0),.0145+.0022*math.sin(math.pi*u)+.0011*math.sin(u*44)*(.45<u<.85),.0058,5)); M.add(V,F,1,wear=np.repeat(np.clip(np.sin(np.linspace(0,math.pi,90))**2,0,1),24))
    for z,x0,x1 in((.1435,-.0555,-.0700),(.0700,-.0640,-.1220)): V,F=sweep(np.array([(x0,0,z),((x0+x1)/2,0,z+.002),(x1,0,z+(.009 if z>.1 else .002))]),lambda i,u:rrect(.019,.0032,.0012,3)); M.add(V,F,0,dirt=.35)
    for z,x in((.1705,-.0965),(.0805,-.1215)):
        V,F,_,_=lathe([(0,-.001),(.0032,-.001),(.0034,.0002),(.0028,.0011),(.0010,.0016),(0,.0016)],24); M.add(V@np.array(((1,0,0),(0,0,1),(0,-1,0)))+np.array((x,-.0118 if z<.1 else -.0122,z-.0004)),F,0,dirt=.5)
    L.append(('壶身',M.make('水壶_壶身',[st,bk],sharp=math.radians(38)),(0,0,.0186),None,None))
    M=Mesh(); o=smooth([(0,-6),(38,-6),(42.4,-5),(42.8,-.5,1),(43.4,1.0),(47.5,1.2),(48.2,1.8),(47.6,2.6),(40,5.6),(24,9.6),(10,11.2),(0,11.4)],.0009); V,F,K,T=lathe(o,128); M.add(V,F,0,dirt=.45*g_(o[K,0],.0475,.0012)+.5*g_(o[K,0],.0100,.0012)); k=smooth([(0,10.8),(8.6,10.8),(8.9,12),(7.2,14.6),(8.4,18.6),(13.2,21.6),(14.6,24.6),(13.6,27.4),(9,28.8),(0,29.2)],.0007); V,F,K,T=lathe(k,64); M.add(V,F,1,wear=(k[K,1]>.020)*.9); L.append(('壶盖',M.make('水壶_壶盖',[st,bk]),(0,0,.1624),'壶身',None))
    R=random.Random(12); B=[]
    for q in range(60): z=R.uniform(.02,.14); a=R.gauss(-1.9,.8); r=float(np.interp(z,[.02,.06,.105,.136],[.068,.0668,.0636,.0602])); B.append(((r*math.cos(a),r*math.sin(a),z),(math.cos(a),math.sin(a),.07),min(.0021,R.lognormvariate(-7.4,.5)),.42,R.uniform(0,1.2)))
    L.append(('壶上水珠',beads(B,'水壶_水珠',mat(m_水珠),6),(0,0,0),'壶身',None)); return L

TEA=[]
def _render():
    c=bpy.context.scene.cycles; c.transmission_bounces=max(12,c.transmission_bounces); c.max_bounces=max(12,c.max_bounces); c.glossy_bounces=min(c.glossy_bounces,4); c.transparent_max_bounces=max(16,c.transparent_max_bounces)
def _put(name,me,col,parent,loc,inf=None,owner=None):
    if isinstance(me,bpy.types.Object): q=me; o=q.copy(); o.name=name; o.parent=None; o.animation_data_clear(); o.matrix_parent_inverse=Matrix()
    else: o=D.objects.new(name,me)
    (col or bpy.context.scene.collection).objects.link(o); o.parent=parent
    if isinstance(loc,Matrix): o.matrix_basis=loc; o['茶_浮']=1 if '漂' in name or '茉莉' in name else 0
    else: o.location=loc
    if '的泡' in name: o.visible_shadow=o.visible_diffuse=False
    if inf:
        for k,v in inf.items(): o['茶_'+k]=v
        TEA.append((owner or name,o))
    return o
P02=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))+'/sets/cup_p02.blend'
P02_IN=[(29.6,43.4),(29.1,41),(28.95,39),(28.95,37),(28.6,35),(28.1,33),(27.6,31),(27.05,29),(26.4,27),(25.75,25),(25,23),(24.2,21),(23.35,19),(22.4,17),(20.6,15),(18.9,13),(17.4,11),(16,9),(14.5,7),(13.6,5),(12,4.4),(0,4.3)]
_P={}
def cup12(turn=0):
    """render script"""
    if not _P:
        with D.libraries.load(P02,link=False) as (a,b): b.objects=[n for n in a.objects if n.startswith('茶杯_')]
        for o in b.objects: _P[o.name.split('.')[0][3:]]=o
        for m in {s.material for o in _P.values() if o.type=='MESH' for s in o.material_slots if s.material}:
            if not m.node_tree.nodes.get('LOOK'): f=m.node_tree.nodes.new('NodeFrame'); f.name='LOOK'
            for b in m.node_tree.nodes:
                if m.name.startswith('旧瓷杯') and b.type=='BSDF_PRINCIPLED':
                    b.subsurface_method='RANDOM_WALK'
                    for q,v in(('Subsurface Weight',THIN['w']),('Subsurface Radius',THIN['r']),('Subsurface Scale',THIN['s'])): b.inputs[q].default_value=v
    inn=smooth(P02_IN); t,zc,inf=tea_mesh('蓝边杯_茶汤',inn,.0395,192,None); L=[('杯身',_P['杯身'].data,(0,0,0),None,None),('茶汤',t,(0,0,0),'杯身',inf),('沿边的泡',bubbles(inf,.0395,lambda v:v,40+int(turn*10),11),(0,0,0),'杯身',None)]; Rz=Matrix.Rotation(turn,4,'Z')
    for n,o in _P.items():
        if n in('杯身','根','茶面') or (turn and n=='茉莉小'): continue
        L.append((n,o,Rz@o.matrix_basis,'杯身',None))
    return L
def _follow(o,p):
    """render script"""
    for k in('hide_render','hide_viewport'): d=o.driver_add(k).driver; d.type='SUM'; v=d.variables.new(); v.name='h'; v.targets[0].id=p; v.targets[0].data_path=k
KINDS={'盖碗':lambda s:[('托',saucer(),(0,0,0),None,None)]+gaiwan()+[('盖',gaiwan_lid(),(.0006,0,LID),None,None)],'小杯':lambda s:cup(s),'公道杯':lambda s:pitcher(),'茶盘':lambda s:tray(),'水壶':lambda s:kettle(False)}
def build(loc=(0,0,0),rz=0,what='全套',seed=0,col=None):
    _render(); e=D.objects.new('茶具_'+what,None); e.empty_display_size=.03; (col or bpy.context.scene.collection).objects.link(e); e.location=loc; e.rotation_euler=(0,0,rz)
    if what=='全套':
        for w,p,r,s in(('茶盘',(0,0,0),0,0),('盖碗',(-.28,.04,0),.3,0),('小杯',(-.09,-.06,.035),0,2),('小杯',(-.03,-.02,.035),2,3),('小杯',(-.07,.05,.035),1,4),('公道杯',(.12,.01,.035),0,0),('水壶',(.42,.08,0),2.57,0),('小杯',(.10,-.38,0),1,0),('小杯',(-.72,-.39,0),4,1)): build(p,r,w,s,col).parent=e
        return e
    N={}
    for n,me,p,up,inf in KINDS[what](seed): N[n]=_put(f'{what}_{n}',me,col,N[up] if up else e,p,inf,what);
    return e
TAG='茶具_换过'
OLD={'茶杯_客1':0,'茶杯_客2':1,'茶杯3':2,'茶杯4':3,'茶杯5':4}

POSE={'盖碗_歪':((.1453,10.350),(0,.5,.06)),'盖碗托_泼':((.082,10.338),(0,0,1.1)),'盖碗盖_扣着':((.325,10.112),(0,0,.4))}
def dress(only=None):
    """render script"""
    _render(); done=[]
    def swap(n,parts,mv=(0,0,0)):
        o=D.objects.get(n)
        if not o or o.get(TAG) or (only and n not in only): return
        o[TAG]=1
        o.modifiers.clear(); o.data=parts[0][1]; o.location=Vector(o.location)+Vector(mv); N={parts[0][0]:o}; col=o.users_collection[0]
        for s in o.material_slots: s.link='DATA'
        for q,me,p,up,inf in parts[1:]: N[q]=c=_put(f'{q}_{n}',me,col,N.get(up,o),p,inf,n); _follow(c,o)
        done.append(n); return o
    if any(n in D.objects and not D.objects[n].get(TAG) for n in (only or ('盖碗','盖碗_盖',*OLD,'公道杯','茶盘','电水壶','盖碗_歪','盖碗盖_扣着','盖碗托_泼'))):
        lid=gaiwan_lid(); bowl=gaiwan(); sau=saucer(); f=-.0005
        swap('茶盘',tray(),(0,0,f)); swap('盖碗',bowl+[('托',sau,(0,0,0),None,None)],(-.010,0,f)); swap('盖碗_盖',[('盖',lid,(0,0,0),None,None)],(.0006,0,LID))
        for n,i in OLD.items(): swap(n,cup12(2.3*i) if '客' in n else cup(i),(0,0,f if '客' in n else f+.0001))
        o=D.objects.get('茶杯_客2')
        if o and '茶杯_客2' in done: o.rotation_euler.z+=2.3
        swap('公道杯',pitcher(),(0,0,f+.0001)); swap('电水壶',kettle(),(0,0,f))
        R=random.Random(8); m=Mesh(); inn=smooth([(48.8,62.05)]+CU_IN)
        for k in range(46): a=R.gauss(-1.9,.9); q=R.uniform(.004,.034); z=float(np.interp(q,inn[::-1][:,0],inn[::-1][:,1])); leaf(m,(q*math.cos(a),q*math.sin(a),z+.0012+R.random()*.002),Matrix.Rotation(a,3,'Z')@Matrix.Rotation(-math.atan(max(0,q-.012)*38),3,'Y')@rotm(R,.12),R.uniform(.009,.019),R.uniform(.0025,.0048),k,int(k%9==0))
        swap('盖碗_歪',[bowl[0],('糊着的茶叶',m.make('碗底茶叶',[mat(m_茶叶),mat(m_花瓣)]),(0,0,0),'碗',None)]); swap('盖碗盖_扣着',[('盖',lid,(0,0,0),None,None)]); swap('盖碗托_泼',[('托',sau,(0,0,0),None,None)])
        for n in('盖碗_歪','盖碗盖_扣着','盖碗托_泼'):
            o=D.objects.get(n)
            if o and n in done: o.location.xy,o.rotation_euler=POSE[n]; B=o.matrix_basis; o.location.z+=.7350-min((B@v.co).z for v in o.data.vertices)
    print('换茶具',done); return done

def _bes(m,x): t=(np.arange(400)+.5)*math.pi/400; x=np.asarray(x,float); return np.cos(m*t-x[...,None]*np.sin(t)).mean(-1)
def _zeros(m,n):
    x=np.arange(.8 if m else .5,70,.05); y=_bes(m,x); z=[]
    for i in np.nonzero(y[:-1]*y[1:]<0)[0]:
        a,b=x[i],x[i+1]
        for _ in range(30): c=(a+b)/2; a,b=(c,b) if _bes(m,np.array([a]))[0]*_bes(m,np.array([c]))[0]>0 else (a,c)
        if a>1.5: z.append((a+b)/2)
        if len(z)==n: break
    return z
_Z={}
def modes(R,h):
    """render script"""
    if not _Z: _Z.update({0:_zeros(2,13),1:_zeros(1,7),2:_zeros(2,4)})
    L=[]; nu=6e-7
    for m,z in _Z.items():
        for x in z:
            k=x/R; w=math.sqrt((G_*k+SIG*k**3)*math.tanh(k*h)); s=math.sqrt(nu*w/2); g=2*nu*k*k+.35*k*s+s/R
            for p in((0,) if m==0 else (0,1)): L.append((m,p,k,w,g))
    return L
def shape(md,R,r,th): m,p,k=md[:3]; return _bes(0,k*r)-_bes(0,np.array(k*R)) if m==0 else _bes(m,k*r)*(np.sin(m*th) if p else np.cos(m*th))
EV={}
def ripple(frame,only=None,kind='knock',amp=.0005,at=(0,0),until=None,hz=22.,slosh=(1.,.3)):
    """render script"""
    if not TEA: TEA.extend((o.parent.name,o) for o in bpy.context.scene.objects if '茶_R' in o and o.parent)
    n=0; kind={'碰':'knock','滴':'drop','抖':'hum'}.get(kind,kind); assert kind in('knock','drop','hum'),kind
    if kind=='hum' and until is None: until=frame+60
    for owner,o in TEA:
        if only and owner not in only: continue
        EV.setdefault(o.name,[]).append((kind,frame,until,amp,tuple(at),hz,tuple(slosh))); _bake(o); n+=1
    return n
def solve(o):
    """render script"""
    R,h=o['茶_R'],o['茶_h']; ms=modes(R,h); fps=bpy.context.scene.render.fps; ev=EV[o.name]; W=np.array([m[3] for m in ms]); g=np.array([m[4] for m in ms]); Wd=np.sqrt(np.maximum(W*W-g*g,1.))
    nr,na=40,48; r=(np.arange(nr)+.5)/nr*R; th=np.arange(na)*PI2/na; RR,TT=np.meshgrid(r,th,indexing='ij'); A=np.stack([shape(m,R,RR,TT).ravel() for m in ms],1); wt=np.sqrt(RR.ravel()); fit=lambda y:np.linalg.lstsq(np.vstack([A*wt[:,None],np.eye(len(ms))*.05]),np.r_[y.ravel()*wt,np.zeros(len(ms))],rcond=None)[0]
    f0=min(e[1] for e in ev); f1=max((e[2] or e[1]) for e in ev)+int(5*fps); T=np.arange(f0,f1+.001,.25); q=np.zeros((len(T),len(ms)))
    for kind,fr,un,amp,at,hz,sl in ev:
        t=(T-fr)/fps; on=t>=0; tt=np.where(on,t,0)[:,None]
        if kind=='hum':
            s=8; dt=.25/fps/s; F=fit(np.exp(-(R-RR)/.0022)+.25*np.cos(TT-1)*(RR/R)); x=np.zeros(len(ms)); v=np.zeros(len(ms)); Q=np.zeros_like(q); E=np.exp(-g*dt); C,S=np.cos(Wd*dt),np.sin(Wd*dt); O=PI2*hz; du=(un-fr)/fps
            for i in range(len(T)):
                Q[i]=x
                for j in range(s):
                    a=t[i]+j*dt; en=0 if a<0 or a>du else min(1,a/.25)*min(1,(du-a)/.12); xf=F*en*math.sin(O*a)*(1+.25*math.sin(a*7.3)); y=x-xf; x,v=xf+E*(y*C+(v+g*y)/Wd*S),E*(v*C-(v*g+W*W*y)/Wd*S)
        else:
            if kind=='drop': X,Y=RR*np.cos(TT)-at[0],RR*np.sin(TT)-at[1]; d=np.hypot(X,Y); w=max(.0022,R*.075); c=fit(-(1-(d/w)**2*.5)*np.exp(-(d/w)**2*.5)*np.clip((R-RR)/.002,0,1)); u=c[None]*np.cos(Wd*tt)
            else: a0=math.atan2(sl[1],sl[0]); c=fit(np.exp(-((RR-R*.86)/(.0026))**2)*(1+.35*np.cos(TT-a0))); c2=fit(np.sin(math.pi*np.minimum(1,RR/R*.8))*np.cos(TT-a0)*np.clip((R-RR)/.004,0,1)*.55); u=c[None]*np.cos(Wd*tt)+c2[None]*np.sin(Wd*tt)
            Q=u*np.exp(-g*tt)*on[:,None]
        pk=np.abs(Q[::3]@A.T); pk=np.sort(pk.max(1))[-max(1,len(pk)//60)]; q+=Q*(amp/max(pk,1e-9))
    return ms,T,q
def _bake(o):
    me=o.data; R=o['茶_R']; nr,seg,nt=int(o['茶_nr']),int(o['茶_seg']),int(o['茶_nt']); ms,T,q=solve(o)
    if not me.shape_keys:
        if me.users>1: o.data=me=me.copy()
        V=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',V); V=V.reshape(-1,3); u=np.arange(1,nr+1)/nr; rho=np.repeat((1-(1-u)**1.5)[::-1],seg); th=np.tile(np.arange(seg)*PI2/seg,nr); o.shape_key_add(name='静')
        for i,m in enumerate(ms):
            z=np.r_[shape(m,R,rho*R,th),shape(m,R,np.zeros(1),np.zeros(1))]; assert len(z)==nt; c=V.copy(); c[:nt,2]+=z*mm; k=o.shape_key_add(name=f'波{i}',from_mix=False); k.slider_min,k.slider_max=-10,10; k.data.foreach_set('co',c.ravel())
    K=me.shape_keys; ad=K.animation_data_create()
    if ad.action: a=ad.action; ad.action=None; D.actions.remove(a)
    a=D.actions.new('茶面_'+o.name); s=a.slots.new(id_type='KEY',name='茶面'); ad.action=a; ad.action_slot=s; cb=a.layers.new('层').strips.new(type='KEYFRAME').channelbag(s,ensure=True); lin=np.ones(len(T),np.int32)
    q[-1]=0
    for i in range(len(ms)):
        fc=cb.fcurves.new(f'key_blocks["波{i}"].value'); fc.keyframe_points.add(len(T)); fc.keyframe_points.foreach_set('co',np.c_[T,q[:,i]/mm].ravel()); fc.keyframe_points.foreach_set('interpolation',lin); fc.update()
    for c in (o.parent.children if o.parent else ()):
        if not c.get('茶_浮'): continue
        c.delta_location=(0,0,0); p=c.location; r0,t0=min(R*.97,math.hypot(p.x,p.y)),math.atan2(p.y,p.x); e=.003; X=np.array([r0*math.cos(t0)+d for d in(0,e,-e,0,0)]),np.array([r0*math.sin(t0)+d for d in(0,0,0,e,-e)]); rr,tt=np.minimum(np.hypot(*X),R),np.arctan2(X[1],X[0]); A=np.stack([shape(m,R,rr,tt) for m in ms],1); z=q[::4]@A.T; Tf=T[::4]
        for i,f in enumerate(Tf):
            c.delta_location.z=.8*float(z[i].mean()); c.delta_rotation_euler=(.7*float(z[i,3]-z[i,4])/(2*e),-.7*float(z[i,1]-z[i,2])/(2*e),0); c.keyframe_insert('delta_location',index=2,frame=f); c.keyframe_insert('delta_rotation_euler',frame=f)
