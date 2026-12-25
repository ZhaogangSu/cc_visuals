import bpy,os,sys,math,random
ROOT=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../..')); sys.path.insert(0,ROOT+'/cluster/lib')
import s22 as K, text3d as T, look
from mathutils import Vector as V,Matrix,Quaternion as Q,Euler
FR=K.init(240);S=bpy.context.scene;D=bpy.data.objects;pi=math.pi;T0=.763
CZ,TL,RT,FOOT=S['cup_z'],S['tea_l'],S['tea_r'],S['foot_r']

HITS=[(-7,1.0,.4),(9,.55,2.3),(23,.85,1.1),(41,.40,4.0),(56,.62,.2),(73,.22,3.0),  (190,1.35,.9),(203,.70,2.6),(221,.45,5.1)]
SUB=8
def since(f,k,p=1): return sum(A**p*math.exp(-k*(f-h)/30) for h,A,_ in HITS if f>=h)

bpy.context.scene.view_settings.exposure+=.5
D['DS_雪光'].data.energy*=2.1;D['DS_屋里暖'].data.energy*=2.2
bpy.data.materials['DS_窗外雪地'].node_tree.nodes['窗外亮度'].inputs[1].default_value*=1.7
D['老花镜'].location.x-=.016;D['老花镜'].location.y-=.006;D['老花镜'].rotation_euler.z=math.radians(188)
exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'props05.py'),encoding='utf8').read(),'props05.py','exec'))

g,sig,rho,dep=9.81,.060,1000.,.046
MODES={'r1':(3.8317,.12,1.5),'r2':(7.0156,.08,1.9),'r3':(10.1735,.035,2.6),'r4':(13.3237,.010,3.4),'r5':(16.4706,.0,4.),'x1':(1.8412,.09,1.2),'y1':(1.8412,.09,1.2),'x2':(5.3314,.035,2.0),'y2':(5.3314,.035,2.0),'c1':(3.0542,.04,1.6)}
te=D['茶面'];kb=te.data.shape_keys.key_blocks
def climb():
    import numpy as np
    n=len(te.data.vertices);b=np.empty(n*3)
    for k in [te.data.vertices]+[q.data for q in kb]:
        k.foreach_get('co',b);c=b.reshape(-1,3);q=np.hypot(c[:,0],c[:,1])/RT;c[:,2]+=.0010*np.exp(-np.clip(1.003-q,0,None)*RT/.0011)-.0008*np.clip((q-.965)/.035,0,None)**2;k.foreach_set('co',b)
climb();bpy.data.materials['DS_红茶_水'].node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.02
def freq(n): k=MODES[n][0]/RT;return math.sqrt((g*k+sig*k**3/rho)*math.tanh(k*dep))
def push(n,h,A,a):
    s={'x':math.cos(a),'y':math.sin(a)}.get(n[0],1);return MODES[n][1]*A*s
for n,(j,amp,dmp) in MODES.items():
    w=freq(n);q=v=0.;x0=-60;out={}
    for i in range((FR+2-x0)*SUB):
        f=x0+i/SUB;F=0.
        for h,A,a in HITS:
            t=(f-h)/30
            if 0<=t<.05: F+=push(n,h,A,a)*w*(math.sin(pi*t/.05)*pi/.1)

        F+=.9*amp*w*since(f,2.6)*K.noise(list(MODES).index(n)*2.7+11,f/30*w/2.6)
        if 172<=f<188 and n[0]=='r': F+=.10*amp*w*K.noise(MODES[n][0],f*.9)
        dt=1/30/SUB;v+=(F-2*dmp*v-w*w*q)*dt;q+=v*dt
        if i%SUB==0: out[round(f)]=q
    for f in range(0,FR+2): kb[n].value=out[f];kb[n].keyframe_insert('value',frame=f)

cup=D['杯'];sau=D['碟'];spn=D['勺'];gl=D['老花镜'];cr0=cup.rotation_euler.z;sr0=sau.location.copy();sp0=spn.location.copy();se0=spn.rotation_euler.copy();g0=gl.location.copy();ge0=gl.rotation_euler.copy()
def walk(f):
    x=y=r=0
    for h,A,a in HITS:
        u=K.smooth((f-h)/13);x+=.00100*A*math.cos(a+.8)*u;y+=.00100*A*math.sin(a+.8)*u;r+=.011*A*u*(1 if a<3 else -1)
    return x,y,r
def chat(f,k=4.2): e=since(f,k);return e,math.sin(2*pi*11.3*f/30+.4*math.sin(f*.31)),math.sin(2*pi*9.1*f/30+1.7+.5*math.sin(f*.23))
def hop(f): e,a,b=chat(f,6);return .0009*e*abs(a)
def cupf(f):
    e,a,b=chat(f);x,y,r=walk(f);tx=.020*e*a;ty=.017*e*b;tilt=math.hypot(tx,ty)
    return dict(location=(x,y,CZ+hop(f)+FOOT*math.sin(tilt)),rotation_euler=(tx,ty,cr0+r+.004*e*a))
def sauf(f): e,a,b=chat(f,6);return dict(location=sr0+V((.0001*e*b,.0001*e*a,.0+hop(f))),rotation_euler=(.0022*e*b,.0022*e*a,.6+walk(f)[2]*.25))
def spf(f):
    z=0;rx=0;yw=0
    for h,A,a in HITS:
        t=(f-h)/30
        if t>0:
            v=.17*A;tt=t
            for _ in range(4):
                d=2*v/9.8
                if tt<d: z+=v*tt-4.9*tt*tt;break
                tt-=d;v*=.45
            rx+=.055*A*math.exp(-9*t)*math.sin(2*pi*8*t);yw+=.020*A*K.smooth(t*5)*(1 if a<2.5 else -1)
    return dict(location=sp0+V((.0004*since(f,1.2),0,z+hop(f))),rotation_euler=(se0.x+rx,se0.y+.35*rx,se0.z+yw))
def glf(f): e,a,b=chat(f,5);w=walk(f);return dict(location=g0+V((.16*w[0],.12*w[1],.00045*e*abs(b))),rotation_euler=(ge0.x+.0065*e*b,ge0.y+.004*e*a,ge0.z+.25*w[2]))
for o,fn in((cup,cupf),(sau,sauf),(spn,spf),(gl,glf)):
    o.rotation_mode='XYZ';K.bake(o,0,FR+1,fn)
for n,k,z in(('方糖3',5,.0011),('糖罐盖',4,.0006),('壶盖',4,.0005),('铅笔',6,.0008)):
    o=D.get(n)
    if o: l0=o.location.copy();r0=o.rotation_euler.copy();K.bake(o,0,FR+1,lambda f:dict(location=l0+V((0,0,z*since(f,k)*abs(math.sin(f*1.7+k)))),rotation_euler=(r0.x+.010*since(f,k)*math.sin(f*2.3),r0.y+.008*since(f,k)*math.sin(f*2.0+1),r0.z+walk(f)[2]*.5)))

ce=D['27吊灯']
def chf(f):
    x=y=0
    for h,A,a in HITS:
        t=(f-h)/30
        if t>0: e=.016*A*math.exp(-.45*t);x+=e*math.sin(2*pi*.62*t)*math.cos(a)+.0022*A*math.exp(-3*t)*math.sin(2*pi*7*t);y+=e*math.sin(2*pi*.58*t)*math.sin(a)
    return dict(rotation_euler=(x,y,.5*x))
K.bake(ce,0,FR+1,chf)

r=random.Random(150);dm=bpy.data.materials.new('墙灰_LOOK');dm.use_nodes=True;P=dm.node_tree.nodes['Principled BSDF'].inputs;P['Base Color'].default_value=(.82,.80,.76,1);P['Roughness'].default_value=1;P['Transmission Weight'].default_value=0;P['Subsurface Weight'].default_value=.4;P['Subsurface Radius'].default_value=(.002,.002,.002);P['Subsurface Scale'].default_value=.4
import bmesh
SH=[]
for i in range(6):
    bm=bmesh.new()
    for _ in range(10): bm.verts.new(V((r.gauss(0,1),r.gauss(0,1),r.gauss(0,.45))).normalized()*r.uniform(.6,1.1))
    bmesh.ops.convex_hull(bm,input=bm.verts[:]);me=bpy.data.meshes.new('灰%d'%i);bm.to_mesh(me);bm.free();me.materials.append(dm);SH.append(me)
TEA=CZ+TL
def surf(f,x,y): return TEA+.0004*since(f,2)*math.sin(f*1.3+x*400)
def grain(i,t0,late):
    big=(i%13==0);s=(r.uniform(.00055,.0011) if big else abs(r.gauss(0,.00016))+.00010);vt=min(.62,.10+520*s*(1 if s<.0005 else .9))*r.uniform(.85,1.15)
    o=bpy.data.objects.new('墙灰',SH[i%6]);S.collection.objects.link(o);o.scale=(s,s,s*r.uniform(.5,1))

    rr=RT*(abs(r.gauss(0,.42)) if i%6 else r.uniform(1.0,1.9));an=r.uniform(0,2*pi);x,y=rr*math.cos(an)-.004,rr*math.sin(an)+.004;d=math.hypot(x,y)
    if .90<d/RT<1.14: x*=.8;y*=.8;d*=.8
    zl=TEA+.0001 if d<RT else T0+.0165 if d<.074 else T0+.004;z0=T0+.40;fl=(z0-zl)/vt*30;dx,dy=r.uniform(-.018,.018),r.uniform(-.018,.018);ph=r.uniform(0,6);sp=r.uniform(-7,7);f0=t0;f1=f0+fl
    A,B=r.uniform(-.006,.006),r.uniform(-.006,.006)
    def fn(f):
        u=max(0,min(1,(f-f0)/fl));w=(1-u);z=z0+(zl-z0)*u;t=(f-f0)/30
        X=x+dx*w+.0035*w*math.sin(t*3.1+ph);Y=y+dy*w+.0035*w*math.cos(t*2.6+ph)
        if u>=1 and d<RT:
            g_=(f-f1)/30;k=1-math.exp(-.8*g_);X+=A*k+.0009*since(f,2)*math.sin(f*1.1+ph);Y+=B*k+.0009*since(f,2)*math.cos(f*1.3+ph);z=surf(f,X,Y)
        return dict(location=(X,Y,z),rotation_euler=((sp*t,sp*.6*t,ph+t) if u<1 else (sp*fl/30*.0,.0,ph)))
    a=max(1,int(f0));K.bake(o,a,min(FR+1,int(f1)+2) if d>=RT else FR+1,fn);K.hide(o,0,a);
    if t0>FR: o.hide_render=True
for i in range(210): grain(i,150-22+abs(r.gauss(0,13))+(8 if i%13==0 else 0),0)
for i in range(70): grain(i+300,192+abs(r.gauss(0,9)),1)

SH_=.19;me=bpy.data.meshes.new('热气');bx=.075;me.from_pydata([(x,y,z) for x in(-bx,bx) for y in(-bx,bx) for z in(.0006,SH_)],[],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]);st=bpy.data.objects.new('热气',me);S.collection.objects.link(st);st.location=(0,0,TEA)
m=bpy.data.materials.new('热气_LOOK');m.use_nodes=True;nt=m.node_tree;nt.nodes.clear();N=nt.nodes;Lk=nt.links
def nd(t,**k):
    n=N.new('ShaderNode'+t)
    for a,b in k.items():
        if a in('operation','interpolation_type'): setattr(n,a,b)
    for a,b in k.items():
        if a in('operation','interpolation_type'): continue
        i=n.inputs[int(a[1:]) if a[0]=='_' else a.replace('_',' ')]
        if isinstance(b,bpy.types.NodeSocket): Lk.new(b,i)
        else: i.default_value=b
    return n
mm=lambda op,a,b=0:nd('Math',operation=op,_0=a,_1=b).outputs[0]
oc=nd('TexCoord').outputs['Object'];xyz=nd('SeparateXYZ',Vector=oc);z=xyz.outputs[2]
rise=nd('Mapping',Vector=oc,Scale=(1,1,.42));warp=nd('TexNoise',Vector=rise.outputs[0],Scale=16.,Detail=1.);wv_=nd('VectorMath',operation='MULTIPLY_ADD',_0=nd('VectorMath',operation='SUBTRACT',_0=warp.outputs['Color'],_1=(.5,.5,.5)).outputs[0],_1=(.075,.075,.02),_2=oc)
rise2=nd('Mapping',Vector=wv_.outputs[0],Scale=(1,1,.30));ns=nd('TexNoise',Vector=rise2.outputs[0],Scale=52.,Detail=3.,Roughness=.5).outputs[0]
wx=nd('SeparateXYZ',Vector=wv_.outputs[0]);r2=mm('ADD',mm('POWER',mm('SUBTRACT',wx.outputs[0],.006),2),mm('POWER',wx.outputs[1],2));wd=mm('ADD',mm('MULTIPLY',z,.05),.026);env=nd('Math',operation='EXPONENT',_0=mm('MULTIPLY',mm('DIVIDE',r2,mm('MULTIPLY',wd,wd)),-1.)).outputs[0]
fade=mm('MULTIPLY',nd('MapRange',interpolation_type='SMOOTHSTEP',_0=z,_1=-.004,_2=.006,_3=0.,_4=1.).outputs[0],nd('MapRange',interpolation_type='SMOOTHSTEP',_0=z,_1=.06,_2=SH_*.97,_3=1.,_4=0.).outputs[0])
am=N.new('ShaderNodeValue');den=mm('MULTIPLY',mm('MULTIPLY',mm('MULTIPLY',nd('MapRange',interpolation_type='SMOOTHSTEP',_0=ns,_1=.50,_2=.74,_3=0.,_4=1.).outputs[0],env),fade),am.outputs[0])
vs=nd('VolumeScatter',Color=(.95,.97,1,1),Density=den,Anisotropy=.55);Lk.new(vs.outputs[0],nd('OutputMaterial').inputs['Volume']);me.materials.append(m)
up=0.
for f in range(0,FR+2):
    up+=(.085+.05*since(f,3))/30;rise.inputs['Location'].default_value=(.02*math.sin(f*.013),.015*math.sin(f*.017),-up*.42);rise2.inputs['Location'].default_value=(0,0,-up*.30);am.outputs[0].default_value=21*(1-.35*min(1,since(f,2.5)))
    for a in(rise.inputs['Location'],rise2.inputs['Location'],am.outputs[0]): a.keyframe_insert('default_value',frame=f)

cam=K.camera(lens=90,fstop=4.5)
aim0=V((-.022,.0,T0+.040));aim1=V((-.012,.0,T0+.047))
def camf(f):
    u=(f-1)/(FR-1);u=u*u*(3-2*u)*.55+u*.45;t=f/30;el=math.radians(20.0+1.6*u);d=.98-.15*u;az=math.radians(-3.0+4.5*u);a=aim0.lerp(aim1,u)
    p=a+V((-math.sin(az)*math.cos(el),-math.cos(az)*math.cos(el),math.sin(el)))*d
    p+=V((K.noise(1,t*.45),K.noise(2,t*.5),K.noise(3,t*.55)))*.0011
    for h,A,b in HITS:
        s=(f-h)/30
        if s>=0: e=A*math.exp(-9*s);p+=V((.00035*math.sin(2*pi*9*s+b),0,-.0011*math.sin(2*pi*7*s)))*e
    q=(a-p).to_track_quat('-Z','Y')@Euler((.0006*K.noise(4,t*.7),.0006*K.noise(5,t*.6),.0015*K.noise(6,t*.4))).to_quaternion();return p,q
pq=None
for f in range(0,FR+2):
    p,q=camf(f)
    if pq and pq.dot(q)<0: q.negate()
    pq=q.copy();cam.location=p;cam.rotation_quaternion=q;cam.keyframe_insert('location',frame=f);cam.keyframe_insert('rotation_quaternion',frame=f)
T.narr('楼下的客人大概又要投诉了',165,235)
S.frame_set(1);bpy.context.view_layer.update()
look.camera(cam,focus=(.0,-.030,T0+.062),frames=(1,FR),fstop=5.0)
look.wear(.55,skip=('DS_','round_spectacles_glass','Chandelier','croissant'),bevel=0)
glaze()
look.haze(.012,box=((-1.6,-.9,.5),(1.2,2.8,2.6)))
S.frame_set(1);bpy.context.view_layer.update()
T.finish(cam)
