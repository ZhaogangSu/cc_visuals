
import bpy,sys,os,math,random,re
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.join(HERE,'..','..','lib'));import p02,text3d as T3
from p02 import FPS,sm,fbm,key
from mathutils import Vector,Matrix
D=bpy.data;S=bpy.context.scene
T=p02.times('12-57');N=T['frames'];END=N/FPS;EV=T['events'];LN=T['lines']
up=EV['椅子往后'];dn=EV['椅子落回'];push=EV['Richie推杯'];touch=EV['两杯碰到'];L1,L2,L3,L4=[EV['灯%d'%i] for i in(1,2,3,4)]
LW=next(l for l in LN if l['who']=='翁老板');w0=LW['start'];w1=w0+1.7;we=LW['end']+.5
NF=870
lerp=lambda a,b,u:a+(b-a)*u
seg=lambda t,a,b:sm((t-a)/max(1e-6,b-a))
at=lambda A,t:A[max(0,min(N-1,int(t*FPS)))]
p02.setup(N)

def link(o): S.collection.objects.link(o);return o
def empty(name,loc=(0,0,0),parent=None): e=link(D.objects.new(name,None));e.location=loc;e.parent=parent;return e
def show(o,t):
    f=max(2,round(1+t*FPS));o.hide_render=True;o.keyframe_insert('hide_render',frame=f-1);o.hide_render=False;o.keyframe_insert('hide_render',frame=f)
def hide(o,t):
    if not o.animation_data: o.hide_render=False;o.keyframe_insert('hide_render',frame=0)
    o.hide_render=True;o.keyframe_insert('hide_render',frame=round(1+t*FPS))
def bake(o,fn,a=0,b=None):
    o.rotation_mode='XYZ'
    for f in range(max(1,round(1+a*FPS)),min(N,round(1+(END if b is None else b)*FPS))+1):
        l,r,s=fn((f-1)/FPS);o.location=l;o.rotation_euler=r;o.scale=s
        for p in('location','rotation_euler','scale'): o.keyframe_insert(p,frame=f)
def free(n):
    o=D.objects[n];m=o.matrix_world.copy();o.parent=None;o.matrix_world=m;o.rotation_mode='XYZ';return o
def mat(name,col,emit):
    m=D.materials.new(name);m.use_nodes=True;p=m.node_tree.nodes['Principled BSDF'];p.inputs['Base Color'].default_value=(*[c*.2 for c in col],1);p.inputs['Roughness'].default_value=.3
    p.inputs['Emission Color'].default_value=(*col,1);p.inputs['Emission Strength'].default_value=emit;return m
def P(m): return m.node_tree.nodes['Principled BSDF']

GW=Vector((.135,10.372,.7352))
PT=(.039,10.134,.29);PW=(-.088,10.304,-.42)
C0=D.objects['茶杯_客2'].matrix_world.translation.copy();C1=D.objects['茶杯_客1'].matrix_world.translation.copy()
for n in('盖碗','盖碗_盖'): D.objects[n].data.name='旧茶具'
TW=p02.dress(avoid=[(-.14,9.95,.16),(.02,9.93,.12),(-.30,9.92,.12),(.10,9.90,.08),(GW.x,GW.y,.085),(PT[0],PT[1],.10),(PW[0],PW[1],.10),(C0.x,C0.y,.05),(C1.x,C1.y,.05),(.42,9.97,.05),(.30,10.03,.05),(.205,10.095,.05),(.166,10.185,.05),(.15,10.28,.05)])
from props import teaware as TW,redmi as PH
import chair,numpy as np,blueline,dress13 as Q13,tea as TEA
blueline.paint()

for o in D.objects:
    if o.name.startswith(('墙上的羽绒服','衣钩')): o.hide_render=True
    if '_飞钞' in o.name: o.animation_data_clear();o.hide_render=True
for m in D.materials:
    if m.name.startswith('点钞机屏'):
        i=P(m).inputs['Emission Strength']
        for l in list(i.links): m.node_tree.links.remove(l)
        i.default_value=0

W0=[o for o in D.objects if o.type=='MESH' and abs(o.matrix_world.translation.x-1.41)<.31 and abs(o.matrix_world.translation.y-7.335)<.27 and o.matrix_world.translation.z<.75]
for dx,dy,rz in((-2.78,2.95,6),(-2.66,2.32,-9),(.26,2.75,4),(.34,2.12,-7),(-2.62,.98,14),(-.10,.72,-12)):
    M=Matrix.Translation((1.41+dx,7.335+dy,0))@Matrix.Rotation(math.radians(rz),4,'Z')@Matrix.Translation((-1.41,-7.335,0))
    for o in W0: c=link(o.copy());c.parent=None;c.matrix_world=M@o.matrix_world

for n in('纸巾盒','纸巾'):
    if D.objects.get(n):
        for o in(D.objects[n],*D.objects[n].children_recursive): o.hide_render=True
for n,dx in(('茶叶罐',-.355),):
    o=D.objects.get(n)
    if o and not (o.parent and o.parent.name in('纸巾盒','茶叶罐')): o.matrix_world=Matrix.Translation((dx,0,0))@o.matrix_world
m=D.materials.get('茶汤')
if m: P(m).inputs['Base Color'].default_value=(.20,.105,.014,1);P(m).inputs['Roughness'].default_value=.04

def wengphone(p,old,imgs):
    e=PH.build((p[0],p[1],.7353),p[2],kind='weng');bpy.context.view_layer.update();K={o.name.split('.')[0]:o for o in e.children_recursive}
    for n in('点0','点1','点2','屏光'): K[n].hide_render=True
    for o in(D.objects[old],D.objects[old+'_屏']): o.hide_render=o.hide_viewport=True
    m=D.materials.new('屏机_翁屏');m.use_nodes=True;nt=m.node_tree;q=P(m);q.inputs['Base Color'].default_value=(.004,.004,.005,1);q.inputs['Roughness'].default_value=.2;x=nt.nodes.new('ShaderNodeMix');x.data_type='RGBA'
    for k,n in zip((6,7),imgs): t=nt.nodes.new('ShaderNodeTexImage');t.image=D.images.load(os.path.join(HERE,n),check_existing=True);t.interpolation='Cubic';nt.links.new(t.outputs[0],x.inputs[k])
    nt.links.new(x.outputs[2],q.inputs['Emission Color']);K['屏'].data=K['屏'].data.copy();K['屏'].data.materials.clear();K['屏'].data.materials.append(m)
    e.name='翁老板手机_新';K['机身'].name=e.name+'_机身';return K['屏'].matrix_world.copy(),q.inputs['Emission Strength'],x.inputs[0]

from props import tongphone as TP
tp=TP.build((PT[0],PT[1],.7355),PT[2],lens=55);TP.show(tp,[(1,'talknum',161)],end=N);tp.name='通着的手机'
for n in('佟瑶的手机','佟瑶的手机_屏'): D.objects[n].hide_render=D.objects[n].hide_viewport=True
for o in tp.children_recursive:
    if o.name.split('.')[0]=='机身': o.name='通着的手机_机身'
    if o.name.split('.')[0]=='屏光': ld=o.data

s0=EV.get('歌停',.3);wp,we_,wx=wengphone(PW,'翁老板的手机',('翁屏_呼叫.png','翁屏_无人接听.png'));key(we_,'default_value',[(0,1.1),(s0,1.1),(s0+.12,.8),(s0+1.6,.8),(s0+1.8,0.)],'LINEAR');key(wx,'default_value',[(0,0.),(s0+.09,0.),(s0+.1,1.),(END,1.)],'LINEAR')
def area(name,M,e):
    l=D.lights.new(name,'AREA');l.shape='RECTANGLE';l.size=.066;l.size_y=.14;l.color=(.62,1.,.93);l.energy=e;o=link(D.objects.new(name,l));o.matrix_world=M@Matrix.Translation((0,0,.004))@Matrix.Rotation(math.pi,4,'X');return l
key(area('手机光2',wp,.12),'energy',[(0,.12),(s0,.12),(s0+.12,.04),(s0+1.6,.04),(s0+1.8,0.)],'LINEAR')

ch=chair.place('dining_chair_02');chair.back(1+up*FPS,.29);chair.sit(1+dn*FPS,slow=1)

GR=empty('盖碗组',tuple(GW));LR=empty('盖子组',tuple(GW));bow=D.objects['盖碗'];lidm=D.objects['盖碗_盖']
for o,g in((bow,GR),(lidm,LR)): o.parent=g;o.matrix_parent_inverse.identity();o.location=(0,0,0);o.rotation_euler=(0,0,0)
def co(o): a=np.empty(len(o.data.vertices)*3);o.data.vertices.foreach_get('co',a);return a.reshape(-1,3)
bv,lv=co(bow),co(lidm);HB=bv[:,2].max();_r=np.hypot(bv[:,0],bv[:,1]);_g=np.linspace(0,.0505,102);_h=np.array([bv[abs(_r-q)<.0012,2].max() if (abs(_r-q)<.0012).any() else np.nan for q in _g]);_h=np.interp(_g,_g[~np.isnan(_h)],_h[~np.isnan(_h)])
def seat(R,o):
    v=lv@np.array(R).T+np.array(o);q=np.hypot(v[:,0],v[:,1]);k=q<_g[-1];return float((np.interp(q[k],_g,_h)-v[k,2]).max())

jx,jy,jz,js=[fbm(NF,h,s,2) for h,s in((6.5,61),(7.3,62),(8.1,63),(.9,64))];gx=fbm(NF,7.,66,2)
def trem(t):
    a=.8*math.exp(-3.5*(t-up))*(t>up)*(t<up+2)
    a+=.45*seg(t,dn+.55,dn+1.1)+.25*seg(t,w0,w0+1.)+.45*seg(t,w1+.6,w1+1.8)+.12*math.sin(1.9*t)*seg(t,w0,w0+1)*(.6+.4*at(js,t))
    return a*(1-seg(t,touch,touch+.20))
def tap(t): q=t-touch;return .0014*(1-math.exp(-16*q)) if q>0 else 0
TD=Vector((-.20,.98,0)).normalized();HI=Vector((-.65,.76,0)).normalized();AX=Vector((HI.y,-HI.x,0))
LOFF=.0050
def rest(k):
    b=None
    for d in np.arange(0,26.01,.5):
        R=Matrix.Rotation(math.radians(d),3,AX);h=seat(R,HI*(LOFF*k))+(R@Vector((0,0,.012))).z
        if b is None or h<b[0]: b=(h,d)
    return b[1]
KS=[.55+.45*i/6 for i in range(7)];RT=[rest(k) for k in KS];print('PV 盖子搁稳的角度',RT)
def bowl(t): A=trem(t);p=GW+TD*tap(t);return (p.x+.0004*A*at(gx,t),p.y+.0004*A*at(jx,t),p.z),(0,0,math.radians(.5)*A*at(jy,t)),(1,1,1)
def lidf(t):
    A=trem(t);q=t-touch;p=GW+TD*tap(t);k=1-.45*seg(t,touch,touch+.35)
    tilt=math.radians(float(np.interp(k,KS,RT)))+math.radians(2.3)*A*at(jx,t);side=math.radians(2.0)*A*at(jy,t)
    if q>0: tilt+=.026*math.exp(-6.5*q)*math.sin(24*q)
    RR=Matrix.Rotation(side,3,HI)@Matrix.Rotation(tilt,3,AX);e=RR.to_euler();o=HI*(LOFF*k)
    return (p.x+o.x+.0007*A*at(jz,t),p.y+o.y+.0007*A*at(gx,t),GW.z+seat(RR,o)+.00008+.0005*A*abs(at(jz,t))),tuple(e),(1,1,1)
bake(GR,bowl);bake(LR,lidf)
F_=lambda t:round(1+t*FPS)
TW.ripple(F_(up+.05),only=['盖碗'],amp=.0007);TW.ripple(F_(dn+.52),only=['盖碗'],amp=.0008);TW.ripple(F_(dn+.7),only=['盖碗'],kind='hum',until=F_(touch),hz=17,amp=.00016);TW.ripple(F_(touch),only=['盖碗'],amp=.0004)

c0,c1=C0,C1
for n in('茶杯_客1','茶杯_客2'):
    for o in(D.objects[n],*D.objects[n].children_recursive): o.hide_render=True
CB=os.path.join(HERE,'..','..','sets','cup_p02.blend');cup=empty('茶杯组');cup1=empty('茶杯组1',(c1.x,c1.y,.7352));tea=empty('茶面组',(0,0,0),cup)
if os.path.exists(CB):
    with D.libraries.load(CB) as(a,b): b.objects=list(a.objects)
    cs=[o for o in b.objects if o and o.type=='MESH' and o.name.startswith('茶杯_') and o not in(D.objects['茶杯_客1'],D.objects['茶杯_客2'])]
    for o in cs: link(o)
    bpy.context.view_layer.update()
    for o in cs:
        m=o.matrix_world.copy();up_=any(k in o.name for k in('茶面','茉莉','漂'));o.parent=tea if up_ else cup;o.matrix_parent_inverse.identity();o.matrix_basis=m
        c=link(o.copy());c.parent=cup1;c.matrix_parent_inverse.identity();c.matrix_basis=m
    tw=next(o for o in cs if o.name.startswith('茶杯_茶面')).data.materials[0];nv=lambda k:next(n for n in tw.node_tree.nodes if n.name==k).outputs[0]
    key(nv('抖'),'default_value',[(0,.10),(up,.10),(up+.1,3.),(up+1.8,.10),(dn+.5,.10),(dn+.65,2.4),(dn+2.4,.10),(push,.10),(push+.3,2.6),(touch-.1,1.6),(touch+.05,2.6),(touch+1.9,.06),(END,.05)],'LINEAR')
    key(nv('圈1半径'),'default_value',[(0,0.),(touch,0.),(touch+1.4,.055)],'LINEAR');key(nv('圈1强度'),'default_value',[(0,0.),(touch-.01,0.),(touch+.05,.00016),(touch+.8,.00005),(touch+1.5,0.)],'LINEAR')
    key(nv('圈2强度'),'default_value',[(0,0.),(END,0.)])
    print('PV 杯子取自 cup_p02',len(cs))
CEND=GW-TD*.0783;WAY=[(0,c0),(.27,Vector((.405,9.975,0))),(.62,Vector((.205,10.095,0))),(.80,Vector((.166,10.185,0))),(1,CEND)]
WAY=[(a,(p[0],p[1],.73505)) for a,p in WAY];WAY=[(-.25,(c0.x+.10,c0.y-.03,.73505))]+WAY+[(1.2,tuple(CEND+TD*.016))]
def prog(t):
    a=seg(t,push,push+1.35);b=seg(t,push+1.30,touch+.40)/seg(touch,push+1.30,touch+.40);return .84*a+.16*min(1,b)
cw=fbm(NF,4.,71,2)
def cp(t): return p02.path(WAY,max(0,min(1,prog(t))))
def cupf(t):
    p=cp(t);v=(cp(t+.03)-cp(t-.03)).length/.06;j=min(1,v/.15);q=t-touch;b=-.0009*math.exp(-9*q)*math.sin(20*q) if q>0 else 0
    p=p+TD*b;return (p.x+.0005*j*at(cw,t),p.y,p.z),(math.radians(.4)*j*abs(at(gx,t)),math.radians(.4)*j*at(cw,t),.4*prog(t)),(1,1,1)
bake(cup,cupf)
def slosh(t):
    h=.05;a=(cp(t+h)-2*cp(t)+cp(t-h))/h/h;q=t-touch;w=.055*math.exp(-2.6*q)*math.sin(17*q) if q>0 else 0;w2=.05*math.exp(-2.8*(t-up))*math.sin(18*(t-up)) if t>up else 0
    e=(max(-.08,min(.08,a.y/9.8*1.4))+w+w2,max(-.08,min(.08,-a.x/9.8*1.4))+.4*w,0);c=Vector((0,0,.0398));o=c-Matrix.Rotation(e[1],3,'Y')@Matrix.Rotation(e[0],3,'X')@c;return tuple(o),e,(1,1,1)
bake(tea,slosh)

rz=random.Random(57)
AV=[(GW.x,GW.y,.062),(PT[0],PT[1],.085),(.205,10.095,.036),(.166,10.185,.036),(.152,10.26,.036),(.151,10.29,.036)]
o1=Q13.leaves(8,(.02,10.245,.115,10.325),11,AV);o2=Q13.shells(6,(-.02,10.225,.10,10.30),23,AV)
def deeper(o,c):
    m=o.data.materials[0].copy();o.data.materials[0]=m;p=P(m);I=p.inputs['Base Color'];x=m.node_tree.nodes.new('ShaderNodeMix');x.data_type='RGBA';x.blend_type='MULTIPLY';x.inputs[0].default_value=1
    if I.links: m.node_tree.links.new(I.links[0].from_socket,x.inputs[6])
    else: x.inputs[6].default_value=I.default_value
    x.inputs[7].default_value=(*c,1);m.node_tree.links.new(x.outputs[2],I)
deeper(o1,(.55,.32,.30));deeper(o2,(.42,.36,.30))
ch.data=ch.data.copy()
for i,m in enumerate(ch.data.materials):
    if m.name.startswith('椅_旧皮'):
        m=m.copy();ch.data.materials[i]=m;p=P(m);_n=m.node_tree.nodes
        if _n.get('Math.006') and _n.get('Map Range.002'): _n['Math.006'].inputs[1].default_value=.28;_n['Map Range.002'].inputs[1].default_value=.30;_n['Map Range.002'].inputs[2].default_value=1.05
        p.inputs['Specular IOR Level'].default_value=.30;p.inputs['Coat Weight'].default_value=.05;I=p.inputs['Base Color'];x=m.node_tree.nodes.new('ShaderNodeMix');x.data_type='RGBA';x.blend_type='MULTIPLY';x.inputs[0].default_value=1;m.node_tree.links.new(I.links[0].from_socket,x.inputs[6]);x.inputs[7].default_value=(.45,.42,.40,1);m.node_tree.links.new(x.outputs[2],I)

FT_=max(math.hypot(v.co.x,v.co.y) for o in cs if o.name.startswith('茶杯_杯身') for v in o.data.vertices if v.co.z<.0012);print('PV 圈足半径 %.4f'%FT_)
def NN(nt,op,*a):
    n=nt.nodes.new('ShaderNodeMath');n.operation=op
    for k,v in enumerate(a):
        if hasattr(v,'links'): nt.links.new(v,n.inputs[k])
        else: n.inputs[k].default_value=v
    return n.outputs[0]
def wet(name,V,F,U,W,grow):
    m=D.materials.new(name);m.use_nodes=True;nt=m.node_tree;L=nt.links.new;p=P(m);M=lambda op,*a:NN(nt,op,*a);g=nt.nodes.new('ShaderNodeNewGeometry' if grow else 'ShaderNodeTexCoord');no=[]
    def q(n): x=nt.nodes.new('ShaderNodeAttribute');x.attribute_name=n;return x.outputs['Fac']
    for sc in(95,330): n=nt.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=sc;n.inputs['Detail'].default_value=3;L(g.outputs['Position' if grow else 'Object'],n.inputs['Vector']);no.append(n.outputs[0])
    def ss(v,a,b): n=nt.nodes.new('ShaderNodeMapRange');n.interpolation_type='SMOOTHSTEP';L(v,n.inputs[0]);n.inputs[1].default_value=a;n.inputs[2].default_value=b;return n.outputs[0]
    a=ss(M('ADD',q('w'),M('ADD',M('MULTIPLY',M('SUBTRACT',no[0],.5),1.5),M('MULTIPLY',M('SUBTRACT',no[1],.5),.5))),.42,.52)
    if grow:
        k=nt.nodes.new('ShaderNodeValue');a=M('MULTIPLY',a,M('LESS_THAN',q('u'),k.outputs[0]))
        for f in range(1+int((push-.1)*FPS),1+int((touch+.6)*FPS)): k.outputs[0].default_value=prog((f-1)/FPS);k.outputs[0].keyframe_insert('default_value',frame=f)
    p.inputs['Base Color'].default_value=(.030,.012,.006,1);p.inputs['Roughness'].default_value=.03;p.inputs['IOR'].default_value=1.33
    b=nt.nodes.new('ShaderNodeBump');b.inputs['Distance'].default_value=.0004;b.inputs['Strength'].default_value=.6;L(no[0],b.inputs['Height']);L(b.outputs[0],p.inputs['Normal']);L(M('MULTIPLY',a,.88),p.inputs['Alpha'])
    me=D.meshes.new(name);me.from_pydata(V,[],F);me.shade_smooth()
    for n,v in(('u',U),('w',W)): me.attributes.new(n,'FLOAT','POINT').data.foreach_set('value',v)
    me.materials.append(m);return link(D.objects.new(name,me))
V=[];U=[];W=[];nu,nv=160,24
for i in range(nu+1):
    u=.05+.95*i/nu;a_=p02.path(WAY,u);d_=(p02.path(WAY,min(1.19,u+.01))-p02.path(WAY,u-.01)).normalized();n_=Vector((-d_.y,d_.x,0))
    for j in range(nv+1): v=(j/nv*2-1)*1.25;q=a_+n_*v*FT_;V.append((q.x,q.y,.73512));U.append(u);W.append(1.05*math.exp(-((abs(v)-.93)/.15)**2)+.36*(abs(v)<.9)-.22*(1-u)-.5*(abs(v)>1.2))
wet('水痕',V,[(i*(nv+1)+j,(i+1)*(nv+1)+j,(i+1)*(nv+1)+j+1,i*(nv+1)+j+1) for i in range(nu) for j in range(nv)],U,W,True)
V=[];U=[];W=[];nk=72
for q,w in((.93,.9),(1.0,1.2),(1.07,.8),(1.16,-.4)):
    for k in range(nk): t=2*math.pi*k/nk;V.append((FT_*q*math.cos(t),FT_*q*math.sin(t),.0009*max(0,1.07-q)/.14+.0001));U.append(0.);W.append(w)
wet('圈足水',V,[(i*nk+k,i*nk+(k+1)%nk,(i+1)*nk+(k+1)%nk,(i+1)*nk+k) for i in range(3) for k in range(nk)],U,W,False).parent=cup

lm=None
for o in cup.children_recursive:
    n=o.name.split('.')[0]
    if n.startswith(('茶杯_漂叶','茶杯_沉叶')) and o.type=='MESH':
        if lm is None: lm=o.data.materials[0].copy();lm.name='茶叶_泡久了';p=P(lm);I=p.inputs['Base Color'];x=lm.node_tree.nodes.new('ShaderNodeMix');x.data_type='RGBA';x.blend_type='MULTIPLY';x.inputs[0].default_value=1;x.inputs[6].default_value=I.default_value;x.inputs[7].default_value=(.60,.36,.24,1);I.links and lm.node_tree.links.new(I.links[0].from_socket,x.inputs[6]);lm.node_tree.links.new(x.outputs[2],I)
        o.data=o.data.copy();o.data.materials[0]=lm;L_=max(abs(v.co.x) for v in o.data.vertices);k=.55 if '漂' in n else .72
        for v in o.data.vertices: a=v.co.x/L_*1.25;v.co=(math.sin(a)/1.25*L_*k,v.co.y*k*.9,v.co.z*k+(1-math.cos(a))/1.25*L_*k*.8)
        if '漂' in n: o.location.z-=.0011;o.rotation_euler.x+=.35;o.rotation_euler.y-=.25

def foot(name,r0,r1,par,loc,k):
    m=D.materials.new(name);m.use_nodes=True;nt=m.node_tree;p=P(m);p.inputs['Base Color'].default_value=(.004,.002,.001,1);p.inputs['Roughness'].default_value=.6;p.inputs['Specular IOR Level'].default_value=0
    a=nt.nodes.new('ShaderNodeAttribute');a.attribute_name='w';nt.links.new(a.outputs['Fac'],p.inputs['Alpha']);V=[];W=[];q=9;n=72
    for i in range(q):
        u=i/(q-1)
        for j in range(n): t=2*math.pi*j/n;rr=r0+(r1-r0)*u;V.append((rr*math.cos(t),rr*math.sin(t),0));W.append(k*(1-u)**2.2)
    me=D.meshes.new(name);me.from_pydata(V,[],[(i*n+j,(i+1)*n+j,(i+1)*n+(j+1)%n,i*n+(j+1)%n) for i in range(q-1) for j in range(n)]);me.attributes.new('w','FLOAT','POINT').data.foreach_set('value',W);me.materials.append(m)
    o=link(D.objects.new(name,me));o.parent=par;o.location=loc;o.visible_shadow=False;return o
foot('脚影_杯',FT_*.9,FT_+.0085,cup,(0,0,.00010),.80);foot('脚影_托',.0285,.0500,GR,(0,0,.00012),.70)
wm=D.materials.new('溅出的水');wm.use_nodes=True;p=P(wm);p.inputs['Base Color'].default_value=(.95,.86,.66,1);p.inputs['Transmission Weight'].default_value=1;p.inputs['Roughness'].default_value=.02;p.inputs['IOR'].default_value=1.33
V=[];F=[]
for i in range(70):
    a=rz.uniform(0,6.28);d=.066+.15*rz.random()**1.7;x,y=GW.x+d*math.cos(a)-.02,GW.y+d*math.sin(a)-.02;r_=.0007+.0030*rz.random()**3;el=rz.uniform(.7,1.4);b0=len(V)
    if x>.205 or (abs(x-.155)<.045 and y<10.33) or (Vector((x,y))-GW.xy).length<.064: continue
    for q,h_ in((1.,0.),(.94,.30),(.72,.62),(.38,.84)):
        for k in range(16): t_=2*math.pi*k/16;V.append((x+r_*q*el*math.cos(t_)*(1+.12*math.sin(2*t_+i)),y+r_*q*math.sin(t_),.7352+r_*h_*.62))
    V.append((x,y,.7352+r_*.56))
    F+=[(b0+l*16+k,b0+l*16+(k+1)%16,b0+(l+1)*16+(k+1)%16,b0+(l+1)*16+k) for l in range(3) for k in range(16)]+[(b0+48+k,b0+48+(k+1)%16,b0+64) for k in range(16)]
me=D.meshes.new('水珠');me.from_pydata(V,[],F);me.polygons.foreach_set('use_smooth',[True]*len(F));me.materials.append(wm);link(D.objects.new('溅出的水珠',me))

r0=D.objects.get('茶渍圈')
if r0: c=link(r0.copy());c.parent=None;c.matrix_world=Matrix.Translation(Vector((c0.x,c0.y,0))-Vector((r0.matrix_world.translation.x,r0.matrix_world.translation.y,0)))@r0.matrix_world

st=free('凳子_客2');s1=st.location.copy()
bake(st,lambda t:((s1.x-.03*seg(t,push-.3,push+.4),s1.y+.075*seg(t,push-.3,push+.4),s1.z),(0,0,st.rotation_euler.z),(1,1,1)),push-.4,push+.5)

e1=empty('气1');e2=empty('气2')
def st1(t): A=trem(t);return tuple(GW),(0,0,0),(1+.10*A*at(jx,t),1+.10*A*at(jy,t),1+.08*A*at(jz,t))
def st2(t): p=cp(t);v=(cp(t+.05)-cp(t-.05))/.1;c=lambda q:max(-.6,min(.6,q*1.6));return (p.x,p.y,.735),(c(v.y),c(-v.x),0),(1,1,1)
bake(e1,st1);bake(e2,st2)

rb=touch+2.1;RS=rb+2.5;SV=Vector((-.75,-.66,0))
pos=[(-2,(-.27,9.72,.99)),(0,(-.25,9.70,1.00)),(3.2,(-.34,9.36,1.10)),(up-.1,(-.38,9.22,1.17)),(up+.8,(-.38,9.12,1.36)),(dn,(-.36,9.16,1.37)),(dn+1.4,(-.33,9.36,1.17)),(w1-.6,(-.325,9.83,.955)),(we,(-.335,9.955,.898)),
     (touch-1,(-.338,9.952,.896)),(touch+.6,(-.322,9.966,.891)),(rb,(-.326,9.955,.894))]
PA=Vector((-.326,9.955,.894));PB=Vector((-.350,9.560,.932))
pos+=[(rb+.1*i,tuple(PA.lerp(PB,seg(rb+.1*i,rb,RS)))) for i in range(1,int((END+3-rb)/.1))]
look=[(-2,(.045,10.19,.735)),(0,(.045,10.19,.737)),(1.6,(.050,10.17,.732)),(2.4,(.060,10.24,.742)),(3.4,(.09,10.50,.79)),(up,(.10,10.85,.80)),(up+.8,(.13,11.0,.765)),(dn,(.13,10.95,.75)),(dn+1.4,(.13,10.60,.75)),(w1-.6,(.137,10.375,.757)),(we,(.140,10.362,.774)),(push+1.0,(.160,10.342,.768)),
      (touch-.6,(.150,10.342,.770)),(touch+.2,(.143,10.340,.772)),(rb,(.143,10.340,.772))]+[(rb+.1*i,tuple(Vector((.143,10.340,.772)).lerp(Vector((.146,10.345,.790)),seg(rb+.1*i,rb,RS)))) for i in range(1,int((END+3-rb)/.1))]
LEN=[(-1,(55,0)),(up,(50,0)),(dn,(50,0)),(w1-.6,(68,0)),(we,(82,0)),(push+1.0,(76,0)),(touch-.6,(78,0)),(touch+.3,(91,0)),(rb,(92,0))]+[(rb+.1*i,(lerp(92,80,seg(rb+.1*i,rb,RS)),0)) for i in range(1,int((END+3-rb)/.1))]
CAM=p02.cam(NF,pos,look,lens=LEN,shake=.55,seed=17)
def puff(loc,par,nm,sd,g,w,to):
    q=TEA.steam(loc,h=.14,w=w,gain=g,seed=sd,n=N,cam=CAM,lean=.00123,parent=par,name=nm);k_=0
    for o in q.children:
        for n in o.data.materials[0].node_tree.nodes:
            if n.type=='MATH' and n.operation=='MULTIPLY' and not n.inputs[1].is_linked and abs(n.inputs[1].default_value-.00123)<1e-7: key(n.inputs[1],'default_value',[(0,0.),(touch+.1,0.),(touch+2.8,to),(END,to)]);k_+=1
    assert k_==len(q.children),k_
puff((HI.x*-.030,HI.y*-.030,.052),e1,'热气_盖碗',3,.42,.034,.030);puff((0,0,.0400),e2,'热气_茶杯',5,.45,.031,-.034)
fr=lambda t:1+round(t*FPS);RIMP=GW+SV*.030+Vector((0,0,.052));TCH=GW-TD*.052+SV*.012+Vector((0,0,.026))
FOC=[(1,Vector((.04,10.13,.745))),(fr(1.8),Vector((.04,10.13,.745))),(fr(4.2),Vector((.13,10.80,.85))),(fr(dn+.9),Vector((.13,10.90,.85))),(fr(w0+1.2),RIMP),(fr(push+1.2),RIMP),(fr(touch-.5),TCH),(N,TCH)]
KEY,WRM=p02.film(CAM,FOC,N,power=7.,haze=.005,wear=.8,depth=.08,skip=('茶','茉莉','热气','溅出','屏机','白瓷','蓝线瓷','水痕','圈足水','脚影','茶叶片','翁老板','通话','拨号'))

LAMPS={'后右':'日光灯光.006','后左':'日光灯光.005','会闪':'会闪的那盏','中左':'日光灯光.004','案板右':'日光灯光.003','案板左':'日光灯光.002','前右':'日光灯光.001','前左':'日光灯光'}
order=['前右','前左','案板左','案板右','中左','会闪','后左','后右'];offt={}
for k,g,d in zip(order,(1,1,2,2,2,3,3,4),(0,.10,0,.12,.34,0,.30,0)): offt[k]=EV['灯%d'%g]+d
tubes=[o for o in D.objects if re.match(r'灯管(\.\d+)?$',o.name)]
def dim(o,prop,v0,t,last=False,flick=False):
    ks=[(0,v0),(t-.02,v0),(t+.07,v0*.16),(t+.16,v0*(.12 if last else .30)),(t+.24,v0*.05),(t+.75,0.)]
    if flick: ks=[(0,v0),(t-.5,v0),(t-.44,v0*.2),(t-.36,v0*.9),(t-.28,v0*.1),(t-.12,v0*.8)]+ks[2:]
    key(o,prop,ks,'LINEAR')
for k in order: D.objects[LAMPS[k]].data=D.objects[LAMPS[k]].data.copy();D.objects[LAMPS[k]].data.animation_data_clear()
for k in order:
    L=D.objects[LAMPS[k]];t=offt[k];dim(L.data,'energy',L.data.energy,t,k=='后右',k=='会闪');p=L.matrix_world.translation
    for g in tubes:
        q=g.matrix_world.translation
        if abs(q.x+.59-p.x)<.5 and abs(q.y-p.y)<.4:
            for s in g.material_slots: m=s.material.copy();s.link='OBJECT';s.material=m;i=P(m).inputs['Emission Strength'];dim(i,'default_value',i.default_value,t,k=='后右',k=='会闪')
for n_,t in(('烛火红',L4-.2),('监视画面',L1+1.),('红点',L1+1.),('灯泡',L1),('门铃橙',L1)):
    m=D.materials.get(n_)
    if m: i=P(m).inputs['Emission Strength'];v=i.default_value;key(i,'default_value',[(0,v),(t,v),(t+.3,0.)])
for n_ in('楼上透下来的光','楼梯口灯'):
    o=D.objects.get(n_)
    if o: v=o.data.energy;key(o.data,'energy',[(0,v),(L1,v),(L1+.4,0.)])

def sink(o,v,t,pre=()): key(o,'energy',[*(pre or[(0,v)]),(t-.02,v),(t+.06,v*.45),(t+.28,v*.28),(t+1.0,0.)],'LINEAR')
for n,x,y,z,e,t in(('远墙一片',2.30,12.45,.75,2.4,L1),('纸箱一片',1.62,12.15,.65,2.4,L2),('近墙一片',1.08,12.45,.75,2.0,L3)):
    q=D.lights.new(n,'AREA');q.shape='RECTANGLE';q.size=.30;q.size_y=.06;q.color=(.86,.96,.92);q.spread=math.radians(58);o=link(D.objects.new(n,q));o.location=(x,y-.55,2.15);o.rotation_euler=(Vector((x,y,z))-o.location).to_track_quat('-Z','Y').to_euler();o.visible_camera=False;sink(q,e,t)

l_=D.lights.new('椅边光','AREA');l_.shape='RECTANGLE';l_.size=.05;l_.size_y=.60;l_.color=(.80,.90,1.);l_.spread=math.radians(70);EDG=link(D.objects.new('椅边光',l_));EDG.location=(-.62,11.62,1.30);EDG.rotation_euler=(Vector((.12,11.12,.72))-EDG.location).to_track_quat('-Z','Y').to_euler();EDG.visible_camera=False
sink(l_,4.,L4,[(0,20.),(w0,20.),(w0+2.5,4.)])

b_=D.lights.new('杯后暖光','AREA');b_.shape='RECTANGLE';b_.size=.10;b_.size_y=.07;b_.color=(1.,.62,.30);b_.spread=math.radians(80);BK=link(D.objects.new('杯后暖光',b_));BK.location=(.400,10.600,.875);BK.rotation_euler=(Vector((.145,10.335,.772))-BK.location).to_track_quat('-Z','Y').to_euler();BK.visible_camera=BK.visible_glossy=False
key(b_,'energy',[(0,.5),(w0,.5),(w1+1.,.9),(END,.9)],'LINEAR')
RC=D.collections.new('杯后暖光_只照瓷');BK.light_linking.receiver_collection=RC
for o in(*GR.children_recursive,*LR.children_recursive,*cup.children_recursive):
    if o.type=='MESH' and not o.name.startswith(('热气','脚影','圈足')): RC.objects.link(o)

blueline.thin(.63)
for m in D.materials:
    if m.name.startswith(('蓝线瓷','旧瓷杯')) and m.node_tree:
        for n in m.node_tree.nodes:
            if n.type=='BSDF_PRINCIPLED': n.inputs['Coat Weight'].default_value=1.;n.inputs['Coat Roughness'].default_value=.018;n.inputs['Coat IOR'].default_value=1.52
def tint(m,c,sat=None):
    nt=m.node_tree;p=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');I=p.inputs['Base Color'];x=nt.nodes.new('ShaderNodeMix');x.data_type='RGBA';x.blend_type='MULTIPLY';x.inputs[0].default_value=1
    if I.links: nt.links.new(I.links[0].from_socket,x.inputs[6])
    else: x.inputs[6].default_value=I.default_value
    x.inputs[7].default_value=(*c,1);o=x.outputs[2]
    if sat is not None: h=nt.nodes.new('ShaderNodeHueSaturation');h.inputs['Saturation'].default_value=sat;nt.links.new(o,h.inputs['Color']);o=h.outputs[0]
    nt.links.new(o,I);return p

for n in('茶杯3','茶杯4','茶杯5','公道杯'):
    o=D.objects.get(n)
    for q in o.material_slots if o else ():
        if q.material and q.material.name.startswith('茶具_白瓷'): m=q.material.copy();q.link='OBJECT';q.material=m;p=tint(m,(.36,.31,.25));p.inputs['Subsurface Weight'].default_value=.12
m=D.materials.get('扫描_桌面')
if m: tint(m,(1,1,1),.80)

c_=CAM.data
for bag in c_.animation_data.action.layers[0].strips[0].channelbags:
    for fc in bag.fcurves:
        if fc.data_path=='dof.aperture_fstop':
            for k in fc.keyframe_points: k.co[1]=max(k.co[1],lerp(20.,0.,seg((k.co[0]-1)/FPS,2.2,4.2)))
            fc.update()

p02.subs('12-57',CAM)
