
import sys,os;sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../lib'))
from kit21 import *
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'../21-07'))
import numpy as np
import text3d as T,dress_cem21 as DC,look,cem_props as CP
N=300
setup(N,.12)

exposure([(1,.50),(8,.40),(26,.30),(60,.26),(130,.26),(215,.72),(N,.95)])

def smooth(keys,sig):
    n=len(keys[0][1]);g=lambda f:[lerp([(k,v[i]) for k,v in keys],f) for i in range(n)];a,b=g(1),g(N);a2,b2=g(2),g(N-1);R=int(sig*3);c={}
    for f in range(1-R,N+R+1):
        c[f]=g(f) if 1<=f<=N else [a[i]+(a2[i]-a[i])*(f-1) for i in range(n)] if f<1 else [b[i]+(b[i]-b2[i])*(f-N) for i in range(n)]
    W=[math.exp(-.5*(k/sig)**2) for k in range(-R,R+1)];s=sum(W)
    return [(f,tuple(sum(W[k+R]*c[f+k][i] for k in range(-R,R+1))/s for i in range(n))) for f in range(1,N+1)]
_h=lambda x,y,a:float(DC.snow_z(x,y))+.03+a
P=smooth([(1,(-5.55,8.50,_h(-5.55,8.5,.23))),(22,(-5.10,7.0,max(.50,_h(-5.1,7.0,.32)))),(45,(-4.55,4.9,.60)),(68,(-4.05,2.9,.80)),(86,(-3.6,1.1,1.02)),(101,(-2.75,-.10,1.15)),(118,(-1.72,-1.12,.88)),
          (139,(-.98,-1.30,.70)),(172,(-.66,-1.06,.61)),(205,(-.18,-.93,.565)),(250,(.30,-.77,.53)),(300,(.60,-.665,.505))],7)
def yp(p,a):d=Vector(a)-Vector(p);return math.degrees(math.atan2(d.y,d.x)),math.degrees(math.atan2(d.z,math.hypot(d.x,d.y)))
A=[(1,(-57,-25)),(10,(-57,-17)),(24,(-56,-8)),(45,(-51,-6)),(68,(-37,-6)),(86,(-17,-7)),(103,(2,-11))]
for f,a in((121,(-.45,-.14,.66)),(139,(-.27,-.14,.60)),(168,(-.22,-.14,.53)),(205,(.0,-.14,.51)),(250,(.09,-.14,.50)),(300,(.085,-.14,.498))):A.append((f,yp(P[f-1][1],a)))
Y=smooth(A,8);aim=[]
for (f,p),(_,(y,q)) in zip(P,Y):
    y,q=math.radians(y),math.radians(q);aim.append((f,(p[0]+math.cos(y)*math.cos(q),p[1]+math.sin(y)*math.cos(q),p[2]+math.sin(q))))

foc=[]
for (f,p),(_,a) in zip(P,aim):
    d=Vector(a)-Vector(p);foc.append((f,(-.14-p[1])/d.y if f>118 else 0))
g=foc[122][1];foc=[(f,v if f>=123 else lerp([(1,.50),(6,.62),(14,1.5),(28,3.0),(45,3.5),(64,3.2),(86,3.4),(102,2.3),(112,1.95),(123,g)],f)) for f,v in foc]
print('首帧离雪',[(f,round(P[f-1][1][2]-float(DC.snow_z(*P[f-1][1][:2])),2)) for f in(1,4,8,14,22,35)])
roll=[(1,0),(44,-1.2),(77,-2.4),(97,-3.6),(116,-2),(146,0),(N,0)]
lens=[(1,35),(76,35),(121,38),(174,48),(N,45)]
cam=camera(N,P,aim,lens=lens,fstop=5.6,focus=foc,shake=.55,roll=roll,seed=6)

o=D.objects['橡树_主']
for f in range(1,N+1,3):
    t=f/30;a=.0016*math.sin(t*1.7)+.0009*math.sin(t*3.1+1);b=.0014*math.sin(t*1.3+.6)
    o.rotation_euler=(a,b,0);o.keyframe_insert('rotation_euler',frame=f)

sun=D.objects['太阳'];sun.rotation_mode='QUATERNION';sun.data.color=(1,.82,.60);sun.data.energy*=1.5
AZ=[(1,-6),(90,-14),(215,-42),(N,-47)];EL=[(1,12),(100,13),(200,15),(N,15)]
def sund(f):
    a_=math.atan2(.7835,.4896)+math.radians(lerp(AZ,f));e=math.radians(lerp(EL,f));return Vector((math.cos(a_)*math.cos(e),math.sin(a_)*math.cos(e),-math.sin(e)))
for f in range(1,N+1):
    k=sund(f).to_track_quat('-Z','Y')
    if f>1 and k.dot(sun.rotation_quaternion)<0:k.negate()
    sun.rotation_quaternion=k;sun.keyframe_insert('rotation_quaternion',frame=f)
for n in('灌木_184','树_01'):D.objects[n].visible_shadow=False

CP.polish();CP.rig_wear();CP.wreath();CP.flame(N)
for n,ph in(('树_01',0),('灌木_184',2)):
    o=D.objects[n];e0=o.rotation_euler.copy()
    for f in range(100,N+1,4):t=f/30;o.rotation_euler=(e0.x+.006*math.sin(t*1.5+ph)+.003*math.sin(t*3.3),e0.y+.005*math.sin(t*1.2+ph*2),e0.z);o.keyframe_insert('rotation_euler',frame=f)
for o in D.objects:
    if '4025' in o.name:o.hide_render=o.hide_viewport=True;print('藏',o.name)

for n in('大漆_朱红','大漆_朱红_寿字','金箔_寿','杉木_里子','不锈钢','木板','尼龙带'):
    m=D.materials.get(n)
    if not m:continue
    nt=m.node_tree;out=next(x for x in nt.nodes if x.type=='OUTPUT_MATERIAL' and x.is_active_output);src=out.inputs['Surface'].links[0].from_socket
    lp=nt.nodes.new('ShaderNodeLightPath');mu=nt.nodes.new('ShaderNodeMath');mu.operation='MULTIPLY';nt.links.new(lp.outputs['Is Glossy Ray'],mu.inputs[0])
    for f,v in((1,0.),(158,0.),(198,1.)):mu.inputs[1].default_value=v;mu.inputs[1].keyframe_insert('default_value',frame=f)
    tr=nt.nodes.new('ShaderNodeBsdfTransparent');mx=nt.nodes.new('ShaderNodeMixShader');nt.links.new(mu.outputs[0],mx.inputs[0]);nt.links.new(src,mx.inputs[1]);nt.links.new(tr.outputs[0],mx.inputs[2]);nt.links.new(mx.outputs[0],out.inputs['Surface'])

r=random.Random(5);cu=D.curves.new('影枝','CURVE');cu.dimensions='3D';cu.bevel_depth=1;cu.bevel_resolution=1
def twig(p,v,L,rad,lv):
    n=7;sp=cu.splines.new('POLY');sp.points.add(n);q=Vector(p);v=Vector(v).normalized()
    for i in range(n+1):
        sp.points[i].co=(*q,1);sp.points[i].radius=rad*(1-.75*i/n);v=(v+Vector((r.uniform(-.16,.16),r.uniform(-.1,.1),r.uniform(-.16,.16)))).normalized();q=q+v*L/n
        if lv and i in(2,4,5,6):
            s=1 if i%2 else -1;twig(q,(v.x*.75-s*v.z*.7,v.y+r.uniform(-.2,.2),v.z*.75+s*v.x*.7),L*r.uniform(.35,.55),rad*.45,lv-1)
twig((-.75,0,.25),(1,0,-.18),1.15,.0105,2)
tw=D.objects.new('影枝',cu);S.collection.objects.link(tw);cu.materials.append(D.materials['树皮'])
tw.visible_camera=False;tw.visible_glossy=False;tw.visible_diffuse=False
for f in range(1,N+1,2):
    t=f/30;x=lerp([(1,-1.6),(100,-1.0),(190,-.12),(300,.30)],f,)
    c=Vector((x,-.14,lerp([(1,.62),(N,.50)],f)+.008*math.sin(t*2.3)))-sund(f)*1.0
    tw.location=c;tw.rotation_euler=(0,.035*math.sin(t*1.9)+.02*math.sin(t*3.7),0);tw.keyframe_insert('location',frame=f);tw.keyframe_insert('rotation_euler',frame=f)

DC.footprints([(-4.75,8.40),(-4.20,7.20),(-3.75,5.90),(-3.50,4.60)],clean=.30)
DC.real_snow(area=(-6.3,-3.5,5.3,8.75),mm=.005,bits=False,grave=False)
DC.real_snow(area=(-1.95,2.45,-2.6,.62),mm=.010)
DC.graveside()

r=random.Random(61);gm=DC._tinted('枯草茎',[(0,(.10,.065,.030)),(.6,(.27,.19,.095)),(1,(.40,.31,.18))],.7,trans=.2)
for gx,gy,k in((-5.355,7.86,14),(-5.02,7.42,9),(-5.45,7.0,10),(-4.55,6.55,9),(-4.95,5.2,8)):
    ac=DC._Acc()
    for i in range(k):
        a=r.gauss(.6,.8);h=r.uniform(.09,.24);le=r.uniform(.25,.75);b=np.array((r.gauss(0,.022),r.gauss(0,.022),-.03));t=np.linspace(0,1,10)[:,None];PT=b+np.array((math.cos(a),math.sin(a),0))*h*le*t**1.8+np.array((0,0,1))*(h+.03)*(t-.25*le*t**3)
        V,F=DC._tube(PT,np.linspace(.0013,.0004,10),5);ac.add(V,F,0,r.random())
        if r.random()<.5:
            for j in range(16):
                u=.72+.28*j/16;c=PT[min(9,int(u*9))]+np.array([r.gauss(0,.0022) for _ in range(3)])+np.array((0,0,.018*(j/16)));V,F=DC._tube(np.stack([c,c+np.array((math.cos(a+j*2.4)*.004,math.sin(a+j*2.4)*.004,.007))]),(.0012,.0002),4);ac.add(V,F,0,.5+.5*r.random())
    o=ac.ob('枯草丛',[gm]);o.location=(gx,gy,float(DC.snow_z(gx,gy)));ph=r.uniform(0,6)
    for f in range(1,72,2):t=f/30;w=.05+.05*math.sin(t*1.9+ph);o.rotation_euler=(-w*.6-.03*math.sin(t*9+ph),w+.03*math.sin(t*11+ph*2),0);o.keyframe_insert('rotation_euler',frame=f)
DC.snow_sparkle(near=[(P[f-1][1][0]+.5*math.cos(math.radians(Y[f-1][1][0])),P[f-1][1][1]+.5*math.sin(math.radians(Y[f-1][1][0]))) for f in range(1,70,6)])
DC.blowing_snow(cam,frames=(1,122),tops=False)

def card(name,V,F):
    me=D.meshes.new(name);me.from_pydata(V,[],F);o=D.objects.new(name,me);S.collection.objects.link(o)
    for a in('visible_camera','visible_glossy','visible_diffuse','visible_transmission','visible_volume_scatter'):setattr(o,a,False)
    return o
def edge(k,n=90):return [.012*noise.noise((i*.21,k*7.3,1))+.006*noise.noise((i*.7,k*7.3,5)) for i in range(n)]
for k,(ax,sg,lim,off) in enumerate(((0,-1,.018,1.1),(0,1,.440,.9),(1,1,.705,.7),(1,-1,.312,.6))):
    e=edge(k);n=len(e);V=[]
    for i in range(n):
        a=-2.2+4.4*i/(n-1);b=lim+e[i]*sg
        V+=[(b,0,a+.5) if ax==0 else (a,0,b),(lim+sg*3,0,a+.5) if ax==0 else (a,0,lim+sg*3)]
    o=card('影边_%d'%k,V,[(2*i,2*i+1,2*i+3,2*i+2) for i in range(n-1)])
    for f in range(196,N+1):
        u=lerp([(196,1.),(228,.55),(262,.06),(280,0.),(N,0.)],f)*off*sg;dd=sund(f)*(5.2+.4*k);sw=.004*math.sin(f/30*1.7+k);o.location=(u+sw if ax==0 else 0,-.14,u+sw if ax==1 else 0);o.location-=dd;o.keyframe_insert('location',frame=f)
    for f,h in((1,True),(196,False)):
        o.hide_render=o.hide_viewport=h;o.keyframe_insert('hide_render',frame=f);o.keyframe_insert('hide_viewport',frame=f)

nt=S.world.node_tree;bg=nt.nodes['Background'];bg.inputs['Strength'].default_value=.29;hs=nt.nodes.new('ShaderNodeHueSaturation');hs.inputs['Saturation'].default_value=.72
nt.links.new(nt.nodes['Environment Texture'].outputs[0],hs.inputs['Color']);nt.links.new(hs.outputs[0],bg.inputs['Color'])
look.lowkey(key=['太阳'],fill=.1)
look.wear(1.0,skip=('大漆','金箔','杉木','玫瑰','针叶','柏叶','草皮','主碑面'))
look.haze(.0026,box=((-60,-70,-1),(60,40,12)),color=(.90,.94,1))
look.camera(cam,focus=[(f,Vector(P[f-1][1])+(Vector(aim[f-1][1])-Vector(P[f-1][1]))*foc[f-1][1]) for f in range(1,N+1,6)],depth=.30,frames=(1,N))
T.narr('左边是妻子 Concetta。右边空了19年。',120,262)
T.finish(cam)
