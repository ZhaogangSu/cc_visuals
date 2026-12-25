"""render script"""
import sys,os;sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../lib'));from kit21 import *
import numpy as np, text3d as T
from mathutils import Matrix
N=540;setup(N,-1.6);S.view_settings.view_transform='AgX';S.view_settings.look='AgX - Medium High Contrast';S.frame_set(1);R=random.Random(2105)
VAN=D.objects['VAN'];HERE=os.path.dirname(os.path.abspath(__file__))
C.view_layer.update()
def const(ob,frames=None,path=None):
    for fc in T._fc(ob):
        if path and not fc.data_path.startswith(path):continue
        for k in fc.keyframe_points:
            if frames is None or round(k.co.x) in frames:k.interpolation='CONSTANT'
def put(name,me,mats=(),loc=(0,0,0),parent=None,smooth=True):
    o=D.objects.new(name,me);S.collection.objects.link(o);o.location=loc
    if parent:o.parent=parent
    for m in mats:me.materials.append(m)
    if smooth:
        for p in me.polygons:p.use_smooth=True
    return o
def grid(name,nu,nv,fn,closed=False):
    """render script"""
    V=[fn(i/(nu if closed else nu-1),j/(nv-1)) for j in range(nv) for i in range(nu)];F=[];U=[]
    for j in range(nv-1):
        for i in range(nu if closed else nu-1):
            a=(i+1)%nu;F.append((j*nu+i,j*nu+a,(j+1)*nu+a,(j+1)*nu+i));w=nu if closed else nu-1;U+=[(i/w,j/(nv-1)),((i+1)/w,j/(nv-1)),((i+1)/w,(j+1)/(nv-1)),(i/w,(j+1)/(nv-1))]
    m=D.meshes.new(name);m.from_pydata(V,[],F);uv=m.uv_layers.new()
    for i,x in enumerate(U):uv.data[i].uv=x
    return m
class Mat:
    """render script"""
    def __init__(s,name):s.m=D.materials.new(name);s.m.use_nodes=True;s.t=s.m.node_tree;s.t.nodes.clear();s.out=s.n('OutputMaterial')
    def n(s,k,**kw):
        x=s.t.nodes.new('ShaderNode'+k)
        for a,b in kw.items():setattr(x,a,b)
        return x
    def set(s,node,**kw):
        for a,b in kw.items():
            i=node.inputs[int(a[1:])] if a[0]=='_' else node.inputs[a.replace('_',' ')]
            if hasattr(b,'is_output'):s.t.links.new(b,i)
            else:i.default_value=b
        return node
    def math(s,op,a,b=0.,c=None,clamp=False):
        x=s.n('Math',operation=op,use_clamp=clamp);s.set(x,_0=a,_1=b)
        if c is not None:s.set(x,_2=c)
        return x.outputs[0]
    def ramp(s,v,a,b,c=0.,d=1.):x=s.n('MapRange',interpolation_type='SMOOTHSTEP');s.set(x,_0=v,_1=a,_2=b,_3=c,_4=d);return x.outputs[0]
    def noise(s,vec,scale,detail=4,dims='3D',w=None,rough=.55,dist=0):
        x=s.n('TexNoise',noise_dimensions=dims);s.set(x,Vector=vec,Scale=scale,Detail=detail,Roughness=rough,Distortion=dist)
        if w is not None:s.set(x,W=w)
        return x.outputs[0]
    def xyz(s,v):x=s.n('SeparateXYZ');s.set(x,_0=v);return x.outputs
    def end(s,sh):s.t.links.new(sh,s.out.inputs[0]);return s.m
def value(m,name,keys,linear=False):
    v=m.n('Value');v.name=name;q=v.outputs[0]
    for f,x in keys:q.default_value=x;q.keyframe_insert('default_value',frame=f)
    if linear:
        for fc in T._fc(m.t):
            if name in fc.data_path:
                for k in fc.keyframe_points:k.interpolation='LINEAR'
    return q

for a in('hide_render','hide_viewport'):setattr(D.collections['第21场_仪表台咖啡'],a,False)
for o in [o for c in D.collections if '寿板_抬杠' in c.name for o in c.all_objects]+[D.objects['暖气报修条']]:
    if o:o.hide_render=o.hide_viewport=True

PW,PH=.108,.069;NOTE=Vector((.652,-18.402,.108))
def paper(u,v,lift=0,a=0,b=0,tw=0):
    s=1-v
    d=lift*s**1.6+.012*(s*s)+s**1.3*(.0052*a*1+.0042*b)+tw*s*(u-.5)*.022+.003*math.sin(u*3.1)*s
    return (-d,(.5-u)*PW,-s*PH*(1-.12*lift*20*s))
me=grid('纸条',36,26,lambda u,v:paper(u,v,.012));note=put('纸条',me,loc=NOTE)
m=Mat('便签纸');t=m.n('TexImage');t.image=D.images.load(os.path.join(HERE,'tex/broken.jpg'));b=m.n('BsdfPrincipled');hs=m.n('Mix',data_type='RGBA',blend_type='MULTIPLY');hs.inputs[0].default_value=1.;m.t.links.new(t.outputs[0],hs.inputs[6]);hs.inputs[7].default_value=(1.,.90,.92,1);m.set(b,Base_Color=hs.outputs[2],Roughness=.75)
tl=m.n('BsdfTranslucent');m.set(tl,Color=t.outputs[0]);mx=m.n('MixShader');m.set(mx,_0=.25,_1=b.outputs[0],_2=tl.outputs[0]);me.materials.append(m.end(mx.outputs[0]))
note.shape_key_add(name='B')
def mode(name,fn):
    k=note.shape_key_add(name=name)
    for i,v in enumerate(me.vertices):
        u=(i%36)/35;s=1-(i//36)/25;k.data[i].co=Vector(v.co)+Vector((fn(u,s),0,abs(fn(u,s))*.25*s))
    k.slider_min=-3;k.slider_max=3;return k
ks=[mode('s1',lambda u,s:-.0085*s**1.2*math.sin(5.2*s+1.1*u)),mode('c1',lambda u,s:-.0085*s**1.2*math.cos(5.2*s+1.1*u)),mode('s2',lambda u,s:-.0042*s*math.sin(9*s-4.5*u)),mode('c2',lambda u,s:-.0042*s*math.cos(9*s-4.5*u)),mode('lift',lambda u,s:-.02*s**1.5),mode('twist',lambda u,s:-.02*s**1.2*(u-.5))]
for f in range(1,N+1):
    t=f/30;g=.75+.55*noise.noise((t*1.7,3.3,0));ph=2*math.pi*5.1*t+1.5*noise.noise((t*2,9,0));p2=2*math.pi*8.3*t+2*noise.noise((t*3,5,1))
    for k,v in zip(ks,(g*math.cos(ph),-g*math.sin(ph),g*math.cos(p2),-g*math.sin(p2),.25+.9*noise.noise((t*2.3,1.7,4)),1.3*noise.noise((t*3.1,6.1,2)))):k.value=v;k.keyframe_insert('value',frame=f)
tp=Mat('胶带');b=tp.n('BsdfPrincipled');tc=tp.n('TexCoord');tp.set(b,Base_Color=(.60,.50,.32,1),Roughness=.42);ta=tp.n('BsdfTransparent');tz_=tp.n('TexCoord');tm=tp.n('MixShader');tp.set(tm,_0=tp.ramp(tp.noise(tz_.outputs['UV'],9,5),.25,.75,.28,.62),_1=ta.outputs[0],_2=b.outputs[0]);tp.end(tm.outputs[0])
for y,a,w in((.033,.13,.040),(-.036,-.20,.035)):
    sd=y*900;o=put('胶带',grid('胶带',60,18,lambda u,v:(-.0012-.0075*max(0,abs(u-.5)*2-.80)**1.5*3.-.0006*noise.noise((u*7,v*3,sd))-.0022*max(0,v-.8)*(1+noise.noise((u*5,sd,0)))*2,(.5-u)*w+.0011*noise.noise((v*26,sd,u>.5))*abs(u-.5)*2,(v-.5)*.0185+.0004*noise.noise((u*30,sd,v>.5))*abs(v-.5)*2)),[tp.m],NOTE+Vector((0,y,.005)));o.rotation_euler=(a,0,0)

iv=VAN.matrix_world.inverted()
CUP=[Vector((.80,-18.60,.158)),Vector((.835,-18.72,.160))]
for n,p,a in zip(('热咖啡1','热咖啡2'),CUP,(2.6,3.9)):o=D.objects[n];o.location=iv@p;o.rotation_euler=(0,0,a)

for x in('杯盖.002','喝口.002'):D.objects[x].hide_render=True
lid=D.objects['杯盖.002'].copy();S.collection.objects.link(lid);lid.parent=None;lid.hide_render=False;lid.location=Vector((.765,-18.52,.055));lid.rotation_euler=(.05,-.12,.6)
cm=Mat('咖啡面');b=cm.n('BsdfPrincipled');cm.set(b,Base_Color=(.045,.018,.006,1),Roughness=.06);cm.end(b.outputs[0])
put('咖啡面',grid('咖啡面',40,2,lambda u,v:(math.cos(u*6.2832)*.0385*v,math.sin(u*6.2832)*.0385*v,0),True),[cm.m],CUP[0]+Vector((0,0,.103)))
def steam(p,h,w,seed,dens):
    m=Mat(f'热气{seed}');tc=m.n('TexCoord');x,y,_=m.xyz(tc.outputs['UV'])
    t=value(m,'t',[(1,0),(N,N/30)],True)
    v=m.n('CombineXYZ');wob=m.math('MULTIPLY',m.math('SUBTRACT',m.noise(tc.outputs['UV'],1.6,2,'4D',m.math('MULTIPLY',t,.5)),.5),m.math('MULTIPLY',y,.95))
    x2=m.math('ADD',x,wob);m.set(v,X=m.math('MULTIPLY',x2,1.9),Y=m.math('SUBTRACT',m.math('MULTIPLY',y,1.7),m.math('MULTIPLY',t,.62)),Z=float(seed))
    n=m.noise(v.outputs[0],2.4,5,'4D',m.math('MULTIPLY',t,.35),.5,1.1)
    c=m.math('ABSOLUTE',m.math('SUBTRACT',x2,.5));side=m.ramp(m.math('DIVIDE',c,m.math('ADD',.13,m.math('MULTIPLY',y,.27))),.0,1.05,1,0)
    a=m.math('MULTIPLY',m.math('MULTIPLY',m.ramp(n,.33,.80),side),m.math('MULTIPLY',m.ramp(y,.0,.07),m.ramp(y,.35,1.,1,0)));a=m.math('MULTIPLY',a,dens,clamp=True)
    df=m.n('BsdfDiffuse');m.set(df,Color=(.95,.96,1,1));tr=m.n('BsdfTranslucent');m.set(tr,Color=(.95,.96,1,1));ad=m.n('AddShader');m.set(ad,_0=df.outputs[0],_1=tr.outputs[0])
    tp=m.n('BsdfTransparent');mx=m.n('MixShader');m.set(mx,_0=a,_1=tp.outputs[0],_2=ad.outputs[0])
    o=put('热气',grid('热气',2,2,lambda u,v:((u-.5)*w,0,v*h)),[m.end(mx.outputs[0])],p);o.visible_shadow=False;return o
ST=[steam(CUP[0]+Vector((0,0,.10)),.30,.17,1,.75),steam(CUP[0]+Vector((.012,.01,.10)),.24,.14,2,.55),steam(CUP[1]+Vector((-.02,.01,.128)),.20,.10,3,.42)]

LENS=Vector((.125,-17.72,.53))
m=Mat('霜和哈气');g=m.n('NewGeometry');P=g.outputs['Position'];x,y,z=m.xyz(P)
big=m.noise(P,5.5,5);fine=m.noise(P,60,6,rough=.7,dist=1.4);vo=m.n('TexVoronoi',feature='DISTANCE_TO_EDGE');m.set(vo,Vector=P,Scale=85.)
edge=m.math('ADD',z,m.math('MULTIPLY',m.math('SUBTRACT',big,.5),-.42));fr=m.ramp(edge,.28,.50,1,0)
cry=m.math('ADD',m.math('MULTIPLY',m.ramp(fine,.38,.62),.65),m.ramp(vo.outputs[0],.0,.06,.35,0));frost=m.math('MULTIPLY',fr,cry,clamp=True)
br=[];
for i,f in enumerate((12,108,352,446)):br+=[(f,.03),(f+22,1.),(f+80,.03)]
hb=value(m,'哈气',br);d=m.n('VectorMath',operation='DISTANCE');m.set(d,_0=P,_1=LENS+Vector((-.13,0,.02)));rad=m.math('ADD',.05,m.math('MULTIPLY',hb,.12))
fog=m.math('MULTIPLY',m.ramp(m.math('ADD',m.math('DIVIDE',d.outputs['Value'],rad),m.math('MULTIPLY',big,.5)),.45,1.35,1,0),m.math('MULTIPLY',hb,.85))
cl=value(m,'爬',[(1,0),(385,0),(440,.32),(500,.72),(540,1.)]);d2=m.n('VectorMath',operation='DISTANCE');m.set(d2,_0=P,_1=LENS+Vector((-.16,0,-.08)))
creep=m.math('MULTIPLY',m.ramp(m.math('SUBTRACT',m.math('ADD',d2.outputs['Value'],m.math('MULTIPLY',m.math('SUBTRACT',big,.5),.45)),m.math('MULTIPLY',cl,.62)),-.16,.10,1,0),m.math('MULTIPLY',m.ramp(cl,0,.12),m.math('ADD',.66,m.math('MULTIPLY',fine,.26))))
a=m.math('MAXIMUM',m.math('MAXIMUM',m.math('MULTIPLY',frost,.92),fog),creep)
df=m.n('BsdfDiffuse');m.set(df,Color=(.86,.91,.97,1));tr=m.n('BsdfTranslucent');m.set(tr,Color=(.86,.91,.97,1));ad=m.n('MixShader');m.set(ad,_0=.6,_1=df.outputs[0],_2=tr.outputs[0])
tp=m.n('BsdfTransparent');mx=m.n('MixShader');m.set(mx,_0=a,_1=tp.outputs[0],_2=ad.outputs[0]);m.end(mx.outputs[0])
for n,off in(('侧窗1',(0,-.007,0)),):
    s=D.objects[n];o=s.copy();o.data=s.data.copy();S.collection.objects.link(o);o.name='霜_'+n;o.data.materials.clear();o.data.materials.append(m.m);o.visible_shadow=False
    o.matrix_world=Matrix.Translation(off)@s.matrix_world

E=D.objects['长焦相机_原点'];E.parent=None;E.rotation_mode='XYZ';E.location=(.125,-18.36,.42);E.rotation_euler=(-.028,0,math.pi+.008);C.view_layer.update()
EM=E.matrix_world.copy()
bk=Mat('黑胶');b=bk.n('BsdfPrincipled');bk.set(b,Base_Color=(.012,.012,.013,1),Roughness=.55);bk.end(b.outputs[0])
stl=Mat('脚架灰');b=stl.n('BsdfPrincipled');stl.set(b,Base_Color=(.10,.10,.105,1),Metallic=.7,Roughness=.38);stl.end(b.outputs[0])
def tube(name,r,a,b,mat,n=24):
    a,b=Vector(a),Vector(b);q=(b-a).to_track_quat('Z','Y');return put(name,grid(name,n,2,lambda u,v:a+(b-a)*v+q@Vector((math.cos(u*6.2832)*r,math.sin(u*6.2832)*r,0)),True),[mat.m])
foot=EM@Vector((0,-.2,-.03))
tube('独脚架',.0125,foot,foot+Vector((.03,.02,-.95)),stl);tube('独脚架粗',.017,foot+Vector((.012,.008,-.38)),foot+Vector((.03,.02,-.95)),stl);tube('脚架锁',.021,foot+Vector((.0115,.0078,-.365)),foot+Vector((.0128,.0085,-.405)),bk);tube('云台',.024,foot+Vector((0,0,-.005)),foot+Vector((0,0,-.04)),bk)

D.objects['仪表台'].modifiers.new('细','SUBSURF').levels=1;D.objects['仪表台'].modifiers['细'].render_levels=1
for o in D.objects:
    if o.type=='MESH' and o.name.split('.')[0] in('收音机','风口框','风叶','键','旋钮','仪表罩','气囊盖','辐','盘键') and len(o.data.vertices)<900:
        bv=o.modifiers.new('磨圆','BEVEL');bv.width=.0011;bv.segments=3;bv.limit_method='ANGLE';bv.angle_limit=.6
C.view_layer.update()
exec(compile(open(os.path.join(HERE,'dash05.py'),encoding='utf-8').read(),'dash05.py','exec'))

q=Mat('积雪_挡风');g=q.n('NewGeometry');x,y,z=q.xyz(g.outputs['Position']);n1=q.noise(g.outputs['Position'],7,5);n2=q.noise(g.outputs['Position'],90,4)
mel=q.ramp(q.math('ADD',z,q.math('MULTIPLY',q.math('SUBTRACT',n1,.5),-.16)),.185,.225,1,0);df=q.n('BsdfDiffuse');q.set(df,Color=(.80,.84,.90,1));tr=q.n('BsdfTranslucent');cr=q.n('ValToRGB');q.t.links.new(q.math('ADD',q.math('MULTIPLY',n1,.93),q.math('MULTIPLY',n2,.07)),cr.inputs[0]);e=cr.color_ramp.elements;e[0].position=.34;e[0].color=(.044,.043,.041,1);e[1].position=.70;e[1].color=(.008,.0085,.009,1);q.t.links.new(cr.outputs[0],tr.inputs[0])
ad=q.n('AddShader');q.set(ad,_0=tr.outputs[0]);sw=q.n('MixShader');q.set(sw,_0=g.outputs['Backfacing'],_1=tr.outputs[0],_2=tr.outputs[0]);tp=q.n('BsdfTransparent');q.set(tp,Color=(.30,.34,.38,1));mx=q.n('MixShader');q.set(mx,_0=mel,_1=sw.outputs[0],_2=tp.outputs[0]);q.end(mx.outputs[0])
for n,off in(('前挡玻璃',(.012,0,.008)),('侧窗-1',(0,-.012,0))):
    s_=D.objects[n];o=s_.copy();o.data=s_.data.copy();S.collection.objects.link(o);o.name='积雪_'+n;o.data.materials.clear();o.data.materials.append(q.m);o.matrix_world=Matrix.Translation(off)@s_.matrix_world

o=D.objects['相机小屏'];o.hide_render=True
q=Mat('相机屏_黑');b=q.n('BsdfPrincipled');q.set(b,Base_Color=(.006,.006,.008,1),Roughness=.12);lp=os.path.join(os.path.dirname(os.path.abspath(__file__)),'last.png')
if os.path.exists(lp):
    ti=q.n('TexImage');ti.image=D.images.load(lp);on=value(q,'亮',[(320,0),(321,1)]);q.set(b,Emission_Color=ti.outputs[0],Emission_Strength=q.math('MULTIPLY',on,3.2))
q.end(b.outputs[0]);LCD=put('小屏',grid('小屏',2,2,lambda u,v:((.5-u)*.074,0,(v-.5)*.0495)),[q.m],(.0265,.0455,.032),E)

EYE=Vector((.0145,.0432,.0845))
q=Mat('目镜里');tc=q.n('TexCoord');d=q.n('VectorMath',operation='DISTANCE');q.set(d,_0=tc.outputs['UV'],_1=(.56,.5,0));v=d.outputs['Value']
cr=q.n('ValToRGB');q.t.links.new(v,cr.inputs[0]);e=cr.color_ramp.elements;e[0].position=.0;e[0].color=(.75,.30,.05,1);e[1].position=.42;e[1].color=(.004,.003,.003,1)
for p_,c_ in((.12,(.6,.13,.02,1)),(.20,(.42,.015,.008,1)),(.31,(.30,.008,.005,1))):x=e.new(p_);x.color=c_
em=q.n('Emission');q.set(em,Color=cr.outputs[0],Strength=value(q,'亮',[(1,2.2),(118,2.2),(131,.25),(357,0),(540,0)]));q.end(em.outputs[0])
put('目镜',grid('目镜',2,2,lambda u,v:((.5-u)*.026,0,(v-.5)*.017)),[q.m],EYE,E)

import p21_hats
HAT=p21_hats.beanie(on='相机');HAT.parent=E;p21_hats.settle(HAT,330,535);p21_hats.show(HAT,[(1,False),(335,True)])

COF=D.objects['COFFIN'];import props21
bz=props21.bier(loc=(0,0,0));bz.root.parent=COF;bz.root.location=(0,0,-.52)
key(COF,'location',[(1,(0,-1.7,.52)),(319,(0,-1.7,.52)),(360,(0,-1.45,.52)),(420,(0,-.65,.52)),(540,(0,1.35,.52))])
key(COF,'rotation_euler',[(1,(0,0,-.23)),(300,(0,0,-.215)),(345,(0,0,-.10)),(400,(0,0,0)),(540,(0,0,0))])

TELE=Vector((.10,-17.60,.53))
q=Mat('热浪');g=q.n('NewGeometry');t=value(q,'t',[(1,0),(N,N/30)],True);mp=q.n('Mapping');q.set(mp,Vector=g.outputs['Position'],Scale=(1.,1.,.55));cv=q.n('CombineXYZ');q.set(cv,Z=q.math('MULTIPLY',t,-.16));q.set(mp,Location=cv.outputs[0])
h=q.noise(mp.outputs[0],17,2.5,'4D',q.math('MULTIPLY',t,1.5));bm=q.n('Bump');q.set(bm,Strength=1.,Distance=.02,Height=h);rf=q.n('BsdfRefraction');q.set(rf,Color=(1,1,1,1),Roughness=0.,IOR=1.0042,Normal=bm.outputs[0]);ve=q.n('Emission');q.set(ve,Color=(.62,.70,.80,1),Strength=q.math('ADD',.11,q.math('MULTIPLY',q.noise(mp.outputs[0],2.2,3),.11)));ad=q.n('AddShader');q.set(ad,_0=rf.outputs[0],_1=ve.outputs[0]);q.end(ad.outputs[0])
HZ=put('热浪',grid('热浪',2,2,lambda u,v:((u-.5)*3,0,(v-.5)*2)),[q.m],(.1,-13.2,.7),smooth=False)
for a in('shadow','diffuse','glossy','transmission','volume_scatter'):setattr(HZ,'visible_'+a,False)
def bank(u,v):
    x=-3.2+5.0*u;y=-9.75+1.5*v;h=(.16+.95*max(0,1-u*1.25)**1.4)*math.sin(math.pi*v)**.7;q_=Vector((x,y,0));return (x,y,-1.0+1.25*h+.16*noise.noise(q_*1.7)*(h>.02)+.07*noise.noise(q_*5)+.03*noise.noise(q_*14))
put('铲起来的雪堆',grid('铲起来的雪堆',150,50,bank),[D.materials['雪']])
cr_=random.Random(31);fm=Mat('烛火');em=fm.n('Emission');fm.set(em,Color=(1.,.42,.10,1),Strength=45.);fm.end(em.outputs[0]);fg=grid('烛火',10,7,lambda u,v:(math.cos(u*6.2832)*.010*math.sin(math.pi*v**.8),math.sin(u*6.2832)*.010*math.sin(math.pi*v**.8),.042*v),True)
wx=Mat('蜡');b=wx.n('BsdfPrincipled');wx.set(b,Base_Color=(.72,.62,.44,1),Roughness=.5);wx.end(b.outputs[0]);cy=grid('蜡烛',16,2,lambda u,v:(math.cos(u*6.2832)*.013,math.sin(u*6.2832)*.013,-v*1.),True)
for i,(x,z,h_) in enumerate(((-1.66,1.18,.24),(-1.50,1.27,.33),(-1.36,1.14,.20))):
    y=9.05+.05*i;put('蜡烛',cy,[wx.m] if i==0 else [],(x,y,z-.006)).scale=(1,1,h_)
    o=put('烛火',fg,[fm.m] if i==0 else [],(x,y,z));p1=cr_.uniform(0,9)
    for f in range(1,N+1,3):o.scale=(1.1,1.1,1.25+.28*noise.noise((f*.11,p1,0))+.12*noise.noise((f*.37,p1,3)));o.keyframe_insert('scale',frame=f)
put('烛架',grid('烛架',2,2,lambda u,v:(-1.85+.70*u,9.1,.40+.54*v)),[bk.m],smooth=False)
sn=Mat('雪沫');b=sn.n('BsdfPrincipled');sn.set(b,Base_Color=(.93,.95,1,1),Roughness=.6);tr=sn.n('BsdfTranslucent');sn.set(tr,Color=(.93,.95,1,1));mx=sn.n('MixShader');sn.set(mx,_0=.4,_1=b.outputs[0],_2=tr.outputs[0]);sn.end(mx.outputs[0])
fr_=random.Random(77);fl=[]
for i in range(3):
    V=[];F=[]
    for j in range(9):
        c=Vector([fr_.gauss(0,.35) for _ in range(3)]);n=len(V)
        for _ in range(3):V.append(c+Vector([fr_.uniform(-.7,.7) for _ in range(3)]))
        F.append((n,n+1,n+2))
    x=D.meshes.new(f'雪沫{i}');x.from_pydata(V,[],F);x.materials.append(sn.m);fl.append(x)
SNOW=[]
for i in range(150):
    y=fr_.uniform(-12.6,-3.0);s=(y+17.6)/14.8;x=.10-.25*s+fr_.uniform(-.8,.8)*s;o=D.objects.new('雪沫',fl[i%3]);S.collection.objects.link(o);SNOW.append(o)
    r_=fr_.uniform(.0018,.0048);o.scale=(r_,)*3;f0=fr_.uniform(126,262);z=.53+.42*s+.42*s+fr_.uniform(0,.12);v=fr_.uniform(.11,.24);w=fr_.uniform(.05,.13);p1=fr_.uniform(0,6.28)
    for f in range(int(f0),342,9):
        t=(f-f0)/30;o.location=(x+.05*t+.035*math.sin(t*1.9+p1),y+.02*math.sin(t*1.3+p1),z-v*t);o.rotation_euler=(t*w*20,t*3+p1,t*2);o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_euler',frame=f)
for o in SNOW+[HZ]:
    for f,h in((1,True),(135,False),(336,True)):o.hide_render=h;o.keyframe_insert('hide_render',frame=f)
    for fc in T._fc(o):
        if fc.data_path=='hide_render':
            for k in fc.keyframe_points:k.interpolation='CONSTANT'

eye=EM@EYE;back=lambda d,x=0,z=0:eye+Vector((x,-d,z))

PIV=EM@Vector((0,-.2,-.03))
def droop(f):
    if f<334:return 0
    t=(f-334)/30;return math.radians(6.5)*(1-math.exp(-t*5))+math.radians(2.2)*math.exp(-t*2.6)*math.sin(t*15)
def epose(f):return Matrix.Translation(PIV)@Matrix.Rotation(-droop(f),4,'X')@Matrix.Translation(-PIV)@EM
for f in range(333,460):E.matrix_world=epose(f);E.keyframe_insert('location',frame=f);E.keyframe_insert('rotation_euler',frame=f)
HC=epose(400)@Vector((0,-.04,.125))
B=.925
pos=[(1,(.170,-18.520,.135)),(26,(.182,-18.530,.140)),(44,(.165,-18.60,.205)),(64,(.14,-18.69,.300)),(84,(.13,-18.82,.42)),(106,(.128,-18.88,.500)),(119,tuple(back(.25,.01,.02))),(131,tuple(back(.030))),(134,tuple(back(.026))),
     (135,TELE),(335,TELE+Vector((.015,0,.004))),(336,tuple(HC+Vector((-.004,-.158,.0)))),(352,tuple(HC+Vector((-.016,-.222,.012)))),(380,tuple(HC+Vector((-.062,-.40,.022)))),(420,(.022,-19.00,.575)),(470,(-.022,-19.14,.570)),(540,(-.058,-19.29,.562))]
aim=[(1,(.655,-18.402,.066)),(26,(.655,-18.412,.068)),(44,(.77,-18.60,.175)),(64,(.82,-18.645,.225)),(84,(.66,-18.12,.32)),(106,(.17,-17.9,.460)),(119,tuple(eye)),(131,tuple(eye+Vector((0,.05,0)))),(134,tuple(eye+Vector((0,.05,0)))),
     (135,(-.58,-2.77,.90)),(175,(-.48,-2.77,.915)),(245,(-.45,-2.77,.920)),(285,(-.42,-2.77,.915)),(313,(-.27,-2.77,.885)),(335,(-.25,-2.77,.89)),(336,tuple(HC)),(352,tuple(HC+Vector((.0,0,.004)))),(380,tuple(HC+Vector((-.012,0,.004)))),(420,(.085,-18.32,.548)),(470,(.070,-18.32,.540)),(540,(.055,-18.32,.532))]
lens=[(1,72),(26,70),(44,62),(64,56),(84,42),(106,34),(134,26),(135,272),(245,280),(285,286),(313,318),(335,322),(336,40),(400,41),(540,42)]
foc=[(1,.500),(26,.488),(44,.64),(64,.69),(84,.64),(106,.52),(119,.25),(131,.03),(134,.03),(135,5.),(146,8.5),(155,8.7),(177,16.8),(193,14.3),(207,14.90),(218,14.80),(335,14.80),(336,.068),(352,.135),(380,.315),(420,.58),(470,.72),(540,.885)]
cam=camera(N,pos,aim,lens,fstop=2.8,focus=foc,shake=.28,seed=5)
for o in(cam,cam.data):const(o,(134,335))
for f,v in((1,5.6),(44,5.6),(64,5.),(84,4.),(135,3.6),(336,5.6),(400,4.)):cam.data.dof.aperture_fstop=v;cam.data.dof.keyframe_insert('aperture_fstop',frame=f)
const(cam.data,frames=(134,335),path='dof.aperture')
for o in ST:
    c=o.constraints.new('LOCKED_TRACK');c.target=cam;c.track_axis='TRACK_NEGATIVE_Y';c.lock_axis='LOCK_Z'

q=Mat('黑');em=q.n('Emission');q.set(em,Strength=0.);q.end(em.outputs[0]);BK=put('反光板',grid('反光板',2,2,lambda u,v:((u-.5)*.6,(v-.5)*.6,0)),[q.m],(0,0,-.05),cam)
for a in('shadow','diffuse','glossy','transmission'):setattr(BK,'visible_'+a,False)
for f,y in((1,-.6),(132,-.6),(133,0),(135,0),(136,-.6),(316,-.6),(317,-.42),(318,0),(320,0),(321,-.6),(333,-.6),(334,0),(336,0),(337,-.6)):BK.location=(0,y,-.05);BK.keyframe_insert('location',frame=f)
const(BK,(1,132,133,135,136,316,320,321,333,334,336,337))
q=Mat('取景虚边');tc=q.n('TexCoord');x,y,_=q.xyz(tc.outputs['UV']);X=q.math('MULTIPLY',q.math('ABSOLUTE',q.math('SUBTRACT',x,.5)),2*1.25);Y=q.math('MULTIPLY',q.math('ABSOLUTE',q.math('SUBTRACT',y,.492)),2*1.25)
rr_=q.math('POWER',q.math('ADD',q.math('POWER',X,4.),q.math('POWER',Y,4.)),.25);tp=q.n('BsdfTransparent');bl=q.n('Emission');q.set(bl,Color=(0,0,0,1),Strength=0.);mx=q.n('MixShader');q.set(mx,_0=q.ramp(rr_,.86,1.06,0,.97),_1=tp.outputs[0],_2=bl.outputs[0]);q.end(mx.outputs[0])
VG=put('取景虚边',grid('取景虚边',2,2,lambda u,v:((u-.5)*1.25*36,(v-.5)*1.25*20.25,0)),[q.m],(0,0,-6.),cam,False)
for a in('shadow','diffuse','glossy','transmission'):setattr(VG,'visible_'+a,False)
for f in range(134,338):k_=6/lerp([(k,v) for k,v in lens if 135<=k<=335],f);VG.scale=(k_,k_,1);VG.keyframe_insert('scale',frame=f)
for f,h in((1,True),(135,False),(336,True)):VG.hide_render=h;VG.keyframe_insert('hide_render',frame=f)
const(VG,path='hide_render')
exposure([(1,-.9),(64,-1.1),(100,-2.6),(134,-2.6)]);exposure([(135,-8.),(147,-3.6),(160,-3.3),(326,-3.3),(335,-7.)]);exposure([(336,-3.),(352,-2.55),(480,-2.6),(540,-3.15)]);const(S,(134,335))

SUN=D.objects['太阳'];TS=Vector((-.80,-.42,.42)).normalized();SUN.rotation_mode='XYZ';SUN.rotation_euler=(-TS).to_track_quat('-Z','Y').to_euler()
C0=Vector((-.12,-2.80,1.0));e1=TS.cross(Vector((0,0,1))).normalized();e2=e1.cross(TS).normalized();e2=e2 if e2.z>0 else -e2;dn=(e1*math.cos(1.05)+e2*math.sin(1.05));dt=dn.cross(TS).normalized();gm=Mat('楼影');em=gm.n('BsdfDiffuse');gm.end(em.outputs[0])
for a0,a1 in((-45,-.02),(1.75,60)):
    o=put('楼影',grid('楼影',2,2,lambda u,v:C0+TS*14+dt*(u-.5)*130+dn*(a0+(a1-a0)*v)),[gm.m],smooth=False)
    for a in('camera','diffuse','glossy','transmission','volume_scatter'):setattr(o,'visible_'+a,False)
    for f,k_ in((1,.07),(540,-.12)):o.location=dn*k_;o.keyframe_insert('location',frame=f)
    for fc in T._fc(o):
        for k in fc.keyframe_points:k.interpolation='LINEAR'

def area(name,loc,to,size,e,col):
    l=D.lights.new(name,'AREA');l.size=size;l.energy=e;l.color=col;o=D.objects.new(name,l);S.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler();o.visible_camera=False;o.visible_glossy=False;return o
area('主光_司机窗',(.66,-17.80,.48),(.74,-18.55,.12),.42,15.,(.84,.91,1.))
area('主光_司机窗前半',(.28,-17.80,.55),(.655,-18.40,.08),.42,13.,(.84,.91,1.))
for o in(area('主光_帽子右侧',(.60,-18.40,.68),tuple(HC),.14,24.,(.86,.92,1.)),area('主光_帽子上后',(.08,-17.98,.98),tuple(HC),.18,18.,(.84,.91,1.))):o.visible_volume_scatter=False;o.data.spread=.75
area('暖_风口灯',(.632,-18.345,.012),(.66,-18.41,.06),.02,.03,(1.,.40,.10))

def phone_mat(name,add):
    q=Mat(name);tc=q.n('TexCoord');x,y,_=q.xyz(tc.outputs['UV']);cr=q.n('ValToRGB');q.t.links.new(y,cr.inputs[0]);cr.color_ramp.interpolation='CONSTANT';e=cr.color_ramp.elements
    e[0].position=0;e[0].color=(.55,.66,.80,1);e[1].position=.46;e[1].color=(.55,.03,.015,1)
    dd=q.n('VectorMath',operation='DISTANCE');sc=q.n('Mapping');q.set(sc,Vector=tc.outputs['UV'],Scale=(1.,2.,1.));q.set(dd,_0=sc.outputs[0],_1=(.5,1.44,0));go=q.n('Mix',data_type='RGBA')
    q.t.links.new(q.ramp(dd.outputs['Value'],.24,.34,1,0),go.inputs[0]);q.t.links.new(cr.outputs[0],go.inputs[6]);go.inputs[7].default_value=(.85,.52,.16,1)
    ln=q.math('MULTIPLY',q.math('GREATER_THAN',q.math('SINE',q.math('MULTIPLY',y,60.)),.35),q.math('LESS_THAN',y,.36));col=q.n('Mix',data_type='RGBA');q.t.links.new(q.math('MULTIPLY',ln,.75),col.inputs[0]);q.t.links.new(go.outputs[2],col.inputs[6]);col.inputs[7].default_value=(.05,.06,.08,1)
    K=[(1,0),(257,0),(261,1),(302,1),(312,.0)] if add else [(1,0),(257,0),(261,1),(395,1),(402,.35),(440,.35),(446,0)]
    em=q.n('Emission');q.set(em,Color=col.outputs[2],Strength=q.math('MULTIPLY',value(q,'亮',K,True),1.9 if add else 1.6))
    if add:tp=q.n('BsdfTransparent');a=q.n('AddShader');q.set(a,_0=em.outputs[0],_1=tp.outputs[0]);q.end(a.outputs[0])
    else:gl=q.n('BsdfGlossy');q.set(gl,Color=(.04,.04,.045,1),Roughness=.06);a=q.n('AddShader');q.set(a,_0=em.outputs[0],_1=gl.outputs[0]);q.end(a.outputs[0])
    return q
ph=D.objects.new('手机',None);S.collection.objects.link(ph);ph.location=(.80,-18.45,.197);ph.rotation_euler=(0,-.12,-math.pi/2+.35)
bm_=D.meshes.new('手机壳');w_,h_,t_=.0375,.077,.0085;bm_.from_pydata([(x*w_,y*h_,z) for z in(-t_,0) for x,y in((-1,-1),(1,-1),(1,1),(-1,1))],[],[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]);o=put('手机壳',bm_,[bk.m],(0,0,0),ph,False);bv=o.modifiers.new('B','BEVEL');bv.width=.0035;bv.segments=4
put('手机屏',grid('手机屏',2,2,lambda u,v:((u-.5)*.069,(v-.5)*.146,.0006)),[phone_mat('手机屏',False).m],(0,0,0),ph)
gh=put('车窗上的手机光',grid('车窗上的手机光',2,2,lambda u,v:((u-.5)*.125,0,(v-.5)*.25)),[phone_mat('手机倒影',True).m],(-.66,-6.6,.80));gh.rotation_euler=(0,.16,0)
for a in('shadow','diffuse','glossy','transmission'):setattr(gh,'visible_'+a,False)
for f,h in((1,True),(256,False),(314,True)):gh.hide_render=h;gh.keyframe_insert('hide_render',frame=f)
const(gh)
key(gh,'location',[(256,(-.67,-6.6,.785)),(314,(-.64,-6.6,.815))])

def swing(f,a0,per,tau,idle):
    t=f/30;d=(f-334)/30;return idle*math.sin(t*2*math.pi/per)*(.6+.4*math.sin(t*.7))+(a0*math.exp(-d/tau)*math.cos(d*2*math.pi/per) if d>=0 else 0)
D.objects['背带'].hide_render=True;e0=D.objects.new('背带轴',None);S.collection.objects.link(e0);e0.parent=E;e0.location=(0,0,.075);
def strap(u,v):
    a=math.pi*u;sg=math.sin(a);x=math.cos(a)*(.084+.012*math.sin(a*2)**2)-.018*sg;y=.012+.022*sg+.012*math.sin(a*3+.6)*sg;z=-.37*sg**.62-.012*math.sin(a*2.)*sg
    tw=.25+1.15*math.sin(a*1.35+.35);w=.0055+.0135*min(1,max(0,(sg-.42)*4));e=(v-.5)*2*w
    return (x+e*math.sin(tw)*.9,y+e*math.cos(tw),z+e*.18*math.sin(a*2.6)+.0016*(1-(2*v-1)**2))
q=Mat('背带布');tc=q.n('TexCoord');x,y,_=q.xyz(tc.outputs['UV']);wv_=q.math('MULTIPLY',q.math('SINE',q.math('MULTIPLY',x,2600.)),q.math('SINE',q.math('MULTIPLY',y,60.)));bm=q.n('Bump');q.set(bm,Strength=.5,Distance=.0004,Height=wv_);b=q.n('BsdfPrincipled')
q.set(b,Base_Color=(.022,.023,.026,1),Roughness=.82,Sheen_Weight=.35,Normal=bm.outputs[0]);q.end(b.outputs[0]);sp=put('软背带',grid('软背带',150,7,strap),[q.m],(0,0,0),e0);sp.modifiers.new('S','SOLIDIFY').thickness=.0014
e1=D.objects.new('镜头盖轴',None);S.collection.objects.link(e1);e1.parent=E;e1.location=(-.084,.012,.074)
put('盖绳',grid('盖绳',8,2,lambda u,v:(math.cos(u*6.2832)*.0011,math.sin(u*6.2832)*.0011,-.105*v),True),[bk.m],(0,0,0),e1)
def capf(u,v):
    a=u*2*math.pi;p=((0,-.004),(.028,-.004),(.0305,-.002),(.0305,.004),(.028,.0045),(0,.0045))[round(v*5)];k=1+(.012*math.sin(a*60) if 2<=round(v*5)<=3 else 0)
    return (math.cos(a)*p[0]*k,p[1],math.sin(a)*p[0]*k-.105-.030)
put('镜头盖',grid('镜头盖',120,6,capf,True),[bk.m],(0,0,0),e1,False)
for f in range(1,N+1):
    e0.rotation_euler=(swing(f,.22,1.05,1.5,.010),swing(f+9,.05,.8,1.2,.006),0);e1.rotation_euler=(swing(f,.42,.74,2.2,.02),swing(f+6,.5,.77,2.5,.025),.5*swing(f,.8,2.3,3.,.12));e0.keyframe_insert('rotation_euler',frame=f);e1.keyframe_insert('rotation_euler',frame=f)

T.speak('Haggerty','前面那个字，写的是什么？',en='What does that say, on the front?',start=165,dur=85,light=False)
T.speak('Priya','长寿。',en='Long life.',start=265,dur=47,light=False)
T.narr('19年里，他拍过 Mel 几万张照片，这是最后一张。',345,495)
S.frame_set(1)
import look
look.wear(1.0,skip=('金箔','杉木','胶带','HERO','P21帽','大漆','绒','毛线','目镜','雪','机屏','黑','硬币','咖啡面','P21','手机','纸_','便签'))
look.wear(.2,only=[m.name for m in D.materials if '大漆' in m.name])
look.haze(.012,box=((-3.6,-19.44,-.5),(1.25,-17.75,1.1)))
T.finish(cam)
