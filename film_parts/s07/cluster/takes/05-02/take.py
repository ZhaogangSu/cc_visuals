"""render script"""
import os,sys; H=os.path.dirname(os.path.abspath(__file__)); R_=os.path.abspath(os.path.join(H,'..','..')); sys.path.insert(0,os.path.join(R_,'lib'))
import bpy,bmesh,math,random
import numpy as np
from mathutils import Vector as V, Matrix as M4, Quaternion as Q, noise
from mathutils.bvhtree import BVHTree
import s05 as S, room05 as R, text3d as T
N=S.begin('05-02'); R.setup(near=(-.75,-1.85,.05)); D=bpy.data.objects; SC=bpy.context.scene
rnd=random.Random(502)
def link(o):SC.collection.objects.link(o);return o
def linear(o):T._interp(o,'LINEAR')
def mesh(name,v,f,mat,smooth=True):
    me=bpy.data.meshes.new(name);me.from_pydata([tuple(map(float,p)) for p in v],[],[tuple(map(int,q)) for q in f]);me.materials.append(mat)
    if smooth:me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    return link(bpy.data.objects.new(name,me))
def mat(name,col,rough,**k):
    m=bpy.data.materials.new(name+'_LOOK');m.use_nodes=True;b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED');b.inputs['Base Color'].default_value=(*col,1);b.inputs['Roughness'].default_value=rough
    for a,v in k.items():b.inputs[a.replace('_',' ')].default_value=v
    return m

SYL=[]
for a,b,_,txt in S.said('他'):
    c=[x for x in txt.rstrip('。')];st=(b-a)/len(c)
    SYL+=[(a+i*st,st*rnd.uniform(.75,1.05),rnd.uniform(.55,1)) for i,x in enumerate(c) if x!='，']
def voice(t):
    e=0
    for a,d,g in SYL:
        u=(t-a)/d
        if 0<=u<1.6:e=max(e,g*(math.sin(math.pi*min(u,.5)) if u<.5 else math.exp(-(u-.5)*3.2)))
    return e

G=V((-1.35,-2.6903,.6525)); BODY=R.part('PHONE','body'); TREE=BVHTree.FromPolygons([BODY.matrix_world@v.co for v in BODY.data.vertices],[p.vertices for p in BODY.data.polygons])
def skin(x,y):
    """render script"""
    p,n,_,_=TREE.ray_cast(V((x,y,.70)),V((0,0,-1)));return (p,n) if p else (V((x,y,G.z)),V((0,0,1)))
n0=(skin(-1.35,-2.665)[1]+skin(-1.31,-2.71)[1]+skin(-1.385,-2.70)[1]).normalized()
def plane(x,y):return G.z+.0004-((x-G.x)*n0.x+(y-G.y)*n0.y)/n0.z
DUST=mat('灰粒',(.36,.33,.29),.95,Sheen_Weight=.6);FUZZ=mat('细绒',(.55,.50,.44),.7,Sheen_Weight=.8)
def clump(r,seed,sub=3):
    bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=sub,radius=r)
    for v in bm.verts:
        d=v.co.normalized();k=1+.55*noise.noise(d*1.3+V((seed,0,0)))+.35*noise.noise(d*3.1+V((0,seed,0)))+.18*noise.noise(d*7+V((0,0,seed)));v.co=V((d.x*1.25,d.y*.9,d.z*.62))*r*k
    me=bpy.data.meshes.new('灰粒');bm.to_mesh(me);bm.free();me.materials.append(DUST);me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));return me
def tube(P,r,mat_,name,k=6,taper=False):
    P=[V(p) for p in P];v=[];f=[];n=None
    for i,p in enumerate(P):
        t=(P[min(i+1,len(P)-1)]-P[max(i-1,0)]).normalized();n=(n-t*n.dot(t)).normalized() if n else t.orthogonal().normalized();b=t.cross(n);w=r*(1-.55*abs(2*i/(len(P)-1)-1)**3) if taper else r
        for j in range(k):a=j/k*2*math.pi;v.append(p+(n*math.cos(a)+b*math.sin(a))*w)
        if i:f+=[((i-1)*k+j,(i-1)*k+(j+1)%k,i*k+(j+1)%k,i*k+j) for j in range(k)]
    return mesh(name,v,f,mat_)
speck=link(bpy.data.objects.new('灰粒',clump(.00046,3)))
hair=tube([(.0042*math.cos(a*2.5+.3)*(1-.25*a),.0034*math.sin(a*2.5+.3)-.0012*a,.00035+.0007*math.sin(a*3.1)**2) for a in np.linspace(0,1,40)],.000042,FUZZ,'细绒',5,True)
def flutter(o,home,vt,kick,spin,seed,drift):
    """render script"""
    r=random.Random(seed);p=V((*home,0));v=V((0,0,0));e=V((0,0,0));w=V((0,0,0));dt=1/600;o.rotation_mode='XYZ';last=0
    for k in range(int(S.TL['fps']*3.9)*20+1):
        t=k*dt;a=voice(t)
        if p.z<=0 and a>.45 and a>last and t-getattr(flutter,'t',-1)>.05:
            flutter.t=t;v=V((r.gauss(0,.012)+(home[0]-p.x)*drift,r.gauss(0,.012)+(home[1]-p.y)*drift,kick*a*r.uniform(.6,1.15)));w=V((r.gauss(0,spin),r.gauss(0,spin),r.gauss(0,spin*1.4)))
        last=a;tau=vt/9.81;v+=(V((0,0,-9.81))-v/tau)*dt;p+=v*dt
        if p.z<=0:p.z=0;v=V((0,0,0));w*=.90;e.x+=(round(e.x/math.pi)*math.pi-e.x)*.02;e.y+=(round(e.y/math.pi)*math.pi-e.y)*.02
        else:e+=w*dt
        if k%20==0:
            o.location=(p.x,p.y,plane(p.x,p.y)+p.z+.00018);o.rotation_euler=e;o.keyframe_insert('location',frame=k//20+1);o.keyframe_insert('rotation_euler',frame=k//20+1)
    linear(o)
flutter.t=-1;flutter(speck,(-1.3530,-2.6795),.16,.17,26,5,2.2)
flutter.t=-1;flutter(hair,(-1.3445,-2.6850),.10,.13,7,9,1.6)
SP=[clump(.00013,i+20,2) for i in range(4)]
for i in range(150):
    a=rnd.uniform(0,2*math.pi);q=rnd.gauss(0,.022);x,y=G.x+q*math.cos(a)*1.3,G.y+q*math.sin(a)*.8;p,n=skin(x,y)
    if p.z>.62 and n.z>.8:o=link(bpy.data.objects.new('细灰',rnd.choice(SP)));o.location=p;o.scale=[rnd.uniform(.35,1.3)]*3;o.rotation_euler=(0,0,a*3)
R.led([(f/30,1.0 if voice(f/30)<.02 else .82+.42*voice(f/30)) for f in range(0,N,2)])

OLD=R.part('PHONE','cord');me=OLD.data=OLD.data.copy();bm=bmesh.new();bm.from_mesh(me);keep={i for i,m in enumerate(me.materials) if any(k in m.name for k in('boot','plug','brass'))}
bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.material_index not in keep],context='FACES');bm.to_mesh(me);bm.free();CORD=next(m for m in me.materials if 'cord' in m.name)
def spline(P,step=.0012):
    P=[V(p) for p in P];O=[]
    for i in range(len(P)-1):
        a,b,c,d=P[max(i-1,0)],P[i],P[i+1],P[min(i+2,len(P)-1)];n=max(2,int((c-b).length/step))
        for k in range(n):u=k/n;O.append(.5*((2*b)+(c-a)*u+(2*a-5*b+4*c-d)*u*u+(3*b-a-3*c+d)*u**3))
    O.append(P[-1]);return O
FL=.0255
A=[(-1.2183,-2.5285,.6340),(-1.2170,-2.5100,.6330),(-1.2120,-2.4840,.6100),(-1.2060,-2.4660,.5200),(-1.2020,-2.4560,.3600),(-1.2010,-2.4460,.1800),(-1.1990,-2.4250,.0640),(-1.1960,-2.3850,FL),(-1.2080,-2.3100,FL),(-1.1850,-2.2300,FL),(-1.1230,-2.1750,FL),(-1.0750,-2.1050,FL),(-1.0050,-2.0600,FL),(-.9300,-2.0350,FL),(-.8650,-1.9600,FL),(-.8200,-1.8800,FL),(-.7300,-1.8450,FL),(-.6600,-1.7750,FL),(-.6200,-1.6900,FL),(-.5450,-1.6350,FL),(-.4700,-1.6250,FL),(-.4150,-1.5700,FL)]
B=[(-1.1905,-2.5990,.6170),(-1.1790,-2.5940,.6120),(-1.1660,-2.5680,.6000),(-1.1640,-2.5400,.5500),(-1.1640,-2.5200,.4200),(-1.1640,-2.5000,.2200),(-1.1640,-2.4700,.0800),(-1.1640,-2.4250,FL),(-1.1600,-2.3500,FL),(-1.1500,-2.2700,FL),(-1.0750,-2.2000,FL+.002),(-1.0900,-2.1300,FL+.011),(-1.0200,-2.0200,FL+.002),(-.9450,-1.9800,FL),(-.8950,-1.9950,FL+.011),(-.8000,-1.9350,FL),(-.7650,-1.8450,FL+.011),(-.6900,-1.7350,FL),(-.6550,-1.6400,FL),(-.5700,-1.5700,FL),(-.4850,-1.5550,FL),(-.4150,-1.5700,FL)]
def coil(P,name):
    """render script"""
    C=spline(P);n=None;O=[];ph=0;tot=0;L=sum((b-a).length for a,b in zip(C,C[1:]))
    for i,p in enumerate(C[:-1]):
        t=(C[i+1]-p);l=t.length;t.normalize();n=(n-t*n.dot(t)).normalized() if n else t.orthogonal().normalized();b=t.cross(n)
        pull=1+1.15*max(0,min(1,(p.z-.06)/.45))+.55*max(0,noise.noise(p*7+V((3,1,0))));r=.0047*(1-.10*(pull-1))*(1+.07*noise.noise(p*30));pitch=.00345*pull;edge=min(1,tot/.012)
        k=max(1,round(l/pitch*13))
        for j in range(k):
            u=j/k;a=ph+2*math.pi*l*u/pitch;O.append(p+t*l*u+(n*math.cos(a)+b*math.sin(a))*r*edge)
        ph+=2*math.pi*l/pitch;tot+=l
    print('卷线',name,round(L,2),'米',len(O)//13,'圈');return tube(O,.00138,CORD,name,6)
CA,CB=coil(A,'卷线_听筒'),coil(B,'卷线_机座')

f0=D['dt_薯条'];c0=sum((V(q) for q in f0.bound_box),V())/8;zmin=min(q[2] for q in f0.bound_box)
FM=f0.data.copy();FM.transform(M4.Translation(-V((c0.x,c0.y,zmin))))
for x,y,rz,s in((-1.055,-1.965,2.2,1.05),(-.985,-1.905,.4,.86),(-.70,-1.905,1.1,1.0),(-.585,-1.80,2.7,.9),(-.625,-1.555,-.5,1.1)):
    o=link(bpy.data.objects.new('掉的薯条',FM));o.location=(x,y,.0195);o.rotation_euler=(rnd.uniform(-.1,.1),rnd.uniform(-.08,.08),rz);o.scale=(s,s*.95,s)
CR=mat('薯条渣',(.62,.36,.10),.6);cm=[clump(.0011,40+i,2) for i in range(3)]
for m in cm:m.materials.clear();m.materials.append(CR)
for i in range(46):
    u=rnd.random();o=link(bpy.data.objects.new('薯条渣',rnd.choice(cm)));o.location=(-1.10+.60*u+rnd.gauss(0,.05),-2.02+.45*u+rnd.gauss(0,.05),.0205);o.scale=[rnd.uniform(.3,1.4)]*3;o.rotation_euler=(rnd.random()*6,rnd.random()*6,rnd.random()*6)

CK=D['CORK_cork'];CK.data=CK.data.copy();n=len(CK.data.vertices);X=np.empty(n*3);CK.data.vertices.foreach_get('co',X);X=X.reshape(-1,3)
AX=np.array((.6491747,-.7590717,-.0488093));AX/=np.linalg.norm(AX);c=X.mean(0);t=(X-c)@AX;E1=np.cross(AX,(0,0,1));E1/=np.linalg.norm(E1);E2=np.cross(AX,E1);sh=1-.052*np.clip((t-.004)/.006,0,1)
Y=np.stack([t,((X-c)@E1)*sh,((X-c)@E2)*sh],1)
CK.data.vertices.foreach_set('co',Y.ravel());CK.data.update();rr=np.hypot(Y[:,1],Y[:,2])
def rad(a,b):k=(t>a)&(t<b);return float(np.percentile(rr[k],97)),float((a+b)/2)
(r1,x1),(r2,x2)=rad(.0105,.0165),rad(-.0225,-.0175);al=math.asin((r1-r2)/(x1-x2));Rm=(x1-x2)*r1/(r1-r2)
ZT=.4556;P0=V((.111,-1.346));P1=V((.146,-1.716));ch=P1-P0;Rc=Rm-x1
hf=math.asin(ch.length/2/Rc);mid=(P0+P1)/2;nr=V((ch.y,-ch.x)).normalized();APEX=mid+nr*Rc*math.cos(hf);LEN=2*hf*Rc
th0=math.atan2(P0.y-APEX.y,P0.x-APEX.x);print('塞子 半径',round(r1,4),round(r2,4),'弧半径',round(Rc,3),'弧长',round(LEN,3),'转角',round(math.degrees(2*hf)),'圈数',round(LEN/2/math.pi/r1,2))
def cork(s):
    """render script"""
    th=th0-s/Rc;d=V((math.cos(th),math.sin(th),0));tilt=M4.Rotation(-al,4,'Y');sp=(s/Rc)/math.sin(al)
    m=M4.Rotation(th,4,'Z')@tilt@M4.Rotation(-sp,4,'X');h=r1*math.cos(al)-x1*math.sin(al)
    m.translation=V((APEX.x,APEX.y,0))+d*Rc+V((0,0,ZT+h+.0002));return m
T0,DUR=6.35,2.15
def dist(t):
    u=max(0,t-T0)/DUR;return LEN*(.12*u+.88*u**2.1) if u<1 else LEN+(t-T0-DUR)*LEN/DUR*(.12+.88*2.1)
CK.rotation_mode='QUATERNION';CK.parent=None;ft=T0+DUR;lq=None
for f in range(1,N+1):
    t=(f-1)/30;s=dist(t);k=voice(t)
    if t<T0:s=.0011*k*math.sin(t*2*math.pi*13)*min(1,max(0,(t-3.6)/1.5))*(1+1.6*max(0,t-5.4))
    if t<=ft:m=cork(s)
    else:
        u=t-ft;m=cork(LEN);v=(cork(LEN)-cork(LEN-.002)).translation/.002*(LEN/DUR*(.12+.88*2.1));m=cork(LEN+.30*u);z=m.translation.z;p=cork(LEN).translation+v*u;p.z=max(.040,z-4.905*u*u);m=(M4.Rotation(9*min(u,.29),4,v.cross(V((0,0,-1))).normalized()))@m if u else m;p=cork(LEN).translation+v*min(u,.29)+V((0,0,0));p.z=max(.040,z-4.905*u*u);m.translation=p
    q=m.to_quaternion()
    if lq and lq.dot(q)<0:q=-q
    lq=q;CK.location=m.translation;CK.rotation_quaternion=q;CK.keyframe_insert('location',frame=f);CK.keyframe_insert('rotation_quaternion',frame=f)
linear(CK)

def damp():
    o=D['亚麻桌布'];o.data=o.data.copy();m=o.data.materials[0].copy();o.data.materials[0]=m;t_=m.node_tree;Nn,L=t_.nodes,t_.links;b=next(x for x in Nn if x.type=='BSDF_PRINCIPLED')
    def I(n,i,v):
        if v is None:return
        (L.new(v,n.inputs[i]) if hasattr(v,'links') else setattr(n.inputs[i],'default_value',v))
    def F(op,a,b_=None,c_=None,cl=False):
        n=Nn.new('ShaderNodeMath');n.operation=op;n.use_clamp=cl;I(n,0,a);I(n,1,b_);I(n,2,c_);return n.outputs[0]
    def step(x,a,b_):n=Nn.new('ShaderNodeMapRange');n.interpolation_type='SMOOTHSTEP';I(n,0,x);n.inputs[1].default_value,n.inputs[2].default_value=a,b_;return n.outputs[0]
    g=Nn.new('ShaderNodeNewGeometry').outputs['Position'];s=Nn.new('ShaderNodeSeparateXYZ');L.new(g,s.inputs[0]);x,y,z=s.outputs
    def ns(sc,de=3):n=Nn.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=sc;n.inputs['Detail'].default_value=de;L.new(g,n.inputs['Vector']);return F('SUBTRACT',n.outputs[0],.5)
    nz,fine=ns(160),ns(900,2)
    def rng(cx,cy,r,w,cut):
        """render script"""
        dx,dy=F('SUBTRACT',x,cx),F('SUBTRACT',y,cy);d=F('SQRT',F('ADD',F('MULTIPLY',dx,dx),F('MULTIPLY',dy,dy)));d=F('ADD',d,F('ADD',F('MULTIPLY',nz,.0042),F('MULTIPLY',fine,.0012)));e=F('ABSOLUTE',F('SUBTRACT',d,r));k=F('SUBTRACT',1,step(e,w*.45,w))
        a=F('ARCTAN2',dy,dx);k=F('MULTIPLY',k,F('ADD',.55,F('MULTIPLY',step(F('SINE',F('ADD',a,cut)),-.95,-.4),.45)));return k,F('SUBTRACT',1,step(d,r-.002,r+.001))
    k1,i1=rng(P0.x,P0.y,.0152,.0034,.6);k2,_=rng(P0.x+.0085,P0.y+.0105,.0150,.0020,2.4)

    ax,ay=F('SUBTRACT',x,APEX.x),F('SUBTRACT',y,APEX.y);ro=F('SQRT',F('ADD',F('MULTIPLY',ax,ax),F('MULTIPLY',ay,ay)));ca,sa=math.cos(th0),math.sin(th0)
    an=F('ARCTAN2',F('SUBTRACT',F('MULTIPLY',ay,ca),F('MULTIPLY',ax,sa)),F('ADD',F('MULTIPLY',ax,ca),F('MULTIPLY',ay,sa)));sl=F('MULTIPLY',an,-Rc)
    pr=Nn.new('ShaderNodeValue');pr.name='滚到';lane=lambda r,w:F('SUBTRACT',1,step(F('ABSOLUTE',F('ADD',F('SUBTRACT',ro,r),F('MULTIPLY',nz,.006))),w*.4,w))
    touch=step(F('ADD',F('SINE',F('MULTIPLY',sl,1/r1)),F('MULTIPLY',nz,2.6)),-.25,.55);fade=F('SUBTRACT',1,step(sl,.03,LEN*1.0))
    tr=F('MULTIPLY',F('MULTIPLY',F('MAXIMUM',lane(Rm,.0042),F('MULTIPLY',lane(Rm-x1+x2,.0030),.8)),touch),F('MULTIPLY',F('MULTIPLY',step(sl,.0,.012),F('SUBTRACT',1,step(F('SUBTRACT',sl,pr.outputs[0]),-.006,.0))),F('MULTIPLY',fade,.75)))
    w=F('MAXIMUM',F('MAXIMUM',F('MAXIMUM',k1,F('MULTIPLY',k2,.6)),F('MULTIPLY',i1,.22)),tr);w=F('MULTIPLY',w,step(z,.44,.45),cl=True)
    for t in(0,T0):pr.outputs[0].default_value=0;pr.outputs[0].keyframe_insert('default_value',frame=S.f(t))
    for f in range(S.f(T0),S.f(ft)+3):pr.outputs[0].default_value=dist((f-1)/30);pr.outputs[0].keyframe_insert('default_value',frame=f)
    mx=Nn.new('ShaderNodeMix');mx.data_type='RGBA';mx.blend_type='MULTIPLY';I(mx,0,w);bc=b.inputs['Base Color'];I(mx,6,bc.links[0].from_socket if bc.is_linked else tuple(bc.default_value));mx.inputs[7].default_value=(.40,.33,.23,1);L.new(mx.outputs[2],bc)
    ro_=b.inputs['Roughness'];mr=Nn.new('ShaderNodeMix');I(mr,0,w);I(mr,2,ro_.links[0].from_socket if ro_.is_linked else ro_.default_value);mr.inputs[3].default_value=.24;L.new(mr.outputs[0],ro_)
damp()
for i,g in((0,.7),(1,1.0)):R.pulse(i,'ripple',[(f/30,g*voice(f/30)) for f in range(S.f(5.5),S.f(12.6),2)])

TB=D['tablet_root'];TB['tilt']=0.;AN=math.radians(47);sc_=TB.matrix_world.to_scale().x
u=V((0,-math.cos(AN),math.sin(AN)));nn=V((0,math.sin(AN),math.cos(AN)));B3=M4((V((-1,0,0)),u,nn)).transposed()
TB.rotation_mode='QUATERNION';q=(M4.Rotation(math.radians(5),3,'Z')@B3@M4.Rotation(math.radians(-2.2),3,'Z')).to_quaternion();TB.rotation_quaternion=q
TB.location=V((.095,-2.515,.541))+q@V((0,.108*sc_,0));bpy.context.view_layer.update()
SCR=D['tablet_screen'];corn=[SCR.matrix_world@v.co for v in SCR.data.vertices];PC=sum(corn,V())/len(corn);NS=(q@V((0,0,1))).normalized();UP=(q@V((0,1,0))).normalized();sh_=max((c-PC).dot(UP) for c in corn)
DOT=PC-UP*sh_*2*.043;im=SCR.data.materials[0].node_tree.nodes['SCREEN'];im.image=bpy.data.images.load(os.path.join(H,'map.jpg'),check_existing=True)
ON=10.55
for t,v in((0,0),(ON,0),(ON+.10,.030),(ON+.34,.034),(ON+.95,.21),(15,.24)):SCR['screen_power']=float(v);SCR.keyframe_insert('["screen_power"]',frame=S.f(t))

def lamp(o,pairs):
    for t,v in pairs:o.data.energy=v;o.data.keyframe_insert('energy',frame=S.f(t))
    return o
lamp(R.key((-1.375,-2.880,.775),(-1.35,-2.68,.65),e=.2,size=(.05,.05)),[(0,.17),(2.8,.17),(3.8,.05),(5,0)])
lamp(R.key((-1.62,-2.28,.62),(-1.19,-2.45,.42),e=1.,size=(.10,.10)),[(0,0),(2.6,0),(3.4,.75),(4.6,.7),(5.4,.12),(6,0)])
lamp(R.key((-.30,-2.08,.30),(-1.0,-1.92,.02),e=1.6,size=(.10,.06)),[(0,0),(3.8,0),(4.7,1.5),(6.0,1.5),(6.8,.25),(7.4,0)])
CKL=lamp(R.key((.62,-2.12,.86),(.12,-1.46,.45),e=3.,size=(.12,.12)),[(0,0),(5.4,0),(6.4,2.6),(9.6,2.6),(11.0,.35),(15,.12)])
GL=lamp(R.glow((.05,-1.62,.62),(-.208,-1.385,.60),e=.2,size=(.10,.30)),[(0,0),(5.6,0),(6.4,.16),(8.5,.16),(10,.03),(11,0)])
CO=R._area('平板冷光',PC+NS*.012,PC+NS*.5,0,(.29,.21),(.42,.66,1.0));CO.visible_glossy=False;lamp(CO,[(0,0),(ON,0),(ON+.12,.03),(ON+.34,.035),(ON+.95,.20),(15,.20)])
S.dim('灯_台灯',[(0,.55),(9.4,.8),(11.2,.35),(15,.22)]);S.dim('灯_画灯',[(0,1),(9.4,1),(11.2,.25)]);S.dim('灯_壁灯',[(0,1),(9.4,1),(11.2,.3)])

OUT=(V((-1.3254,-2.5744,.7449))-G).normalized();END=(DOT+NS*.185,DOT)
K=[(0,(-1.3254,-2.5744,.7449),G,60,G),
 (1.3,G+OUT*.108+V((-.004,0,-.004)),(-1.3570,-2.6860,.6535),54,(-1.352,-2.681,.6535)),
 (2.5,G+OUT*.098+V((-.010,.002,-.006)),(-1.3600,-2.6850,.6540),52,(-1.352,-2.681,.6535)),
 (3.15,(-1.3200,-2.5150,.7700),(-1.2950,-2.5900,.6500),42,(-1.27,-2.56,.67)),
 (3.8,(-1.2650,-2.3300,.7450),(-1.2070,-2.4650,.5300),34,(-1.207,-2.475,.56)),
 (4.45,(-1.2800,-2.2350,.4000),(-1.1850,-2.4000,.1100),30,(-1.20,-2.44,.15)),
 (5.0,(-1.2500,-2.1950,.1350),(-1.0200,-2.0500,.0400),28,(-1.06,-2.09,.03)),
 (5.55,(-1.0600,-2.0150,.0800),(-.7300,-1.8050,.0450),28,(-.82,-1.89,.03)),
 (6.05,(-.8000,-1.7900,.1250),(-.3500,-1.5700,.2300),29,(-.52,-1.63,.03)),
 (6.6,(-.5700,-1.5300,.4600),(-.0500,-1.3700,.4650),32,(.08,-1.35,.47)),
 (7.2,(-.3700,-1.3500,.6350),(.0900,-1.3900,.4600),36,(.13,-1.38,.47)),
 (7.9,(-.2350,-1.3000,.6980),(.1300,-1.4750,.4560),38,(.165,-1.50,.47)),
 (8.6,(-.1750,-1.2950,.7000),(.1350,-1.5050,.4560),38,(.14,-1.55,.46)),
 (9.5,(-.1300,-1.3150,.6950),(.1220,-1.4200,.4560),43,(.112,-1.35,.456)),
 (10.1,(-.0950,-1.3500,.7000),(.1250,-1.5200,.4600),42,(.112,-1.35,.456)),
 (11.2,(.0100,-1.6300,.8150),(.0980,-2.3500,.6000),38,(.095,-2.55,.62)),
 (12.6,(.0500,-1.9300,.8500),(.0980,-2.5500,.6250),38,PC),
 (14.0,DOT+NS*.46+V((.015,.0,.01)),DOT+UP*.004,38,DOT),
 (15.0,*END,40,DOT)]
cam=S.camera(K,shake=.13,fstop=8,seed=4)
d=cam.data.dof
for t,v in((0,5.6),(1.3,13),(2.6,13),(3.8,6.3),(5,4.5),(6.2,4.5),(7.2,6.3),(9.6,6.3),(11.2,4.5),(13,5.6),(15,8)):d.aperture_fstop=v;d.keyframe_insert('aperture_fstop',frame=S.f(t))
if __name__!='take_probe':R.done(cam,skip=('CH_',))
