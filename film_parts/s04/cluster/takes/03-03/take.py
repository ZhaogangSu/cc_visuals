"""render script"""
import bpy,math,os,re,sys,random
from mathutils import Vector,Matrix,Euler,Quaternion,noise
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.join(HERE,'..','..','lib'))
import s03,text3d as T,cabin_fx as X,look as K
D=bpy.data;N=510;S=s03.scene(N);R=random.Random(303);sp=s03.spline
S.view_settings.exposure=.9;S.view_settings.look='AgX - Medium High Contrast';S.cycles.max_bounces=7;S.cycles.transparent_max_bounces=20
smooth=lambda a,b,x:(lambda u:u*u*(3-2*u))(min(1,max(0,(x-a)/(b-a))))
def link(o,parent=None):
    S.collection.objects.link(o);o.parent=parent;return o
def dense(o,path,fn,step=2,a=0,b=N+2):
    for f in range(a,b,step):setattr(o,path,fn(f));o.keyframe_insert(path,frame=f)
    s03.interp(o)
def mesh(name,v,fc,mats,mi=None,smooth_=False):
    m=D.meshes.new(name);m.from_pydata(v,[],fc);[m.materials.append(x) for x in mats]
    if mi:m.polygons.foreach_set('material_index',mi)
    if smooth_:m.polygons.foreach_set('use_smooth',[True]*len(fc))
    m.update();return m
def mat(name,col,rough=.6,emit=0,metal=0,coat=0,ecol=None,sample=False):
    m=D.materials.new(name);m.use_nodes=True;p=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs
    p['Base Color'].default_value=(*col,1);p['Roughness'].default_value=rough;p['Metallic'].default_value=metal;p['Coat Weight'].default_value=coat
    if emit:p['Emission Color'].default_value=(*(ecol or col),1);p['Emission Strength'].default_value=emit
    if emit and not sample:m.cycles.emission_sampling='NONE'
    return m

R0=7.;T0,T1=194,258;THUD=210
def speed(f):return sp([(0,8.2),(130,8.2),(T0,5.4),(T1,5.2),(320,8.),(N+5,8.6)],f)
dist=[0.]
for f in range(1,N+8):dist.append(dist[-1]+speed(f)/30)
S0=dist[T0];ARC=dist[T1]-S0;R0=ARC/(math.pi/2);YB=-(S0+R0)
def bump(f,k):return noise.noise((f*.11,k*7.7,.3))+.5*noise.noise((f*.31,k*7.7,1.3))
def lean(f):return sp([(0,0),(T0-14,0),(T0+16,1),(T1-14,.95),(T1+12,-.28),(T1+34,.08),(T1+60,0),(N,0)],f)
def pose(f):
    f=max(0,min(N+6,f));s=dist[f]
    if s<S0:p,h=Vector((0,-s,0)),0
    elif s<S0+ARC:h=-(s-S0)/R0;p=Vector((-R0*(1-math.cos(h)),-S0+R0*math.sin(h),0))
    else:h=-math.pi/2;p=Vector((-R0-(s-S0-ARC),YB,0))
    return Matrix.Translation(p+Vector((0,0,.010*bump(f,1))))@Euler((math.radians(.28*bump(f,2)),math.radians(3.*lean(f)+.35*bump(f,3)),h),'XYZ').to_matrix().to_4x4()
ST=link(D.objects.new('STREET',None));ST.rotation_mode='QUATERNION';last=None
for f in range(0,N+3):
    M=pose(f).inverted();q=M.to_quaternion()
    if last and last.dot(q)<0:q=-q
    last=q.copy();ST.location=M.translation;ST.rotation_quaternion=q;ST.keyframe_insert('location',frame=f);ST.keyframe_insert('rotation_quaternion',frame=f)
s03.interp(ST)

def brick(name,a,b,mortar):
    m=mat(name,a,.85);t=m.node_tree;n=t.nodes.new;br=n('ShaderNodeTexBrick');tc=n('ShaderNodeTexCoord');mp=n('ShaderNodeMapping');mp.inputs['Rotation'].default_value=(math.pi/2,0,0)
    br.inputs['Scale'].default_value=4;br.inputs['Color1'].default_value=(*a,1);br.inputs['Color2'].default_value=(*b,1);br.inputs['Mortar'].default_value=(*mortar,1)
    P=next(x for x in t.nodes if x.type=='BSDF_PRINCIPLED');t.links.new(tc.outputs['Object'],mp.inputs[0]);t.links.new(mp.outputs[0],br.inputs[0]);t.links.new(br.outputs[0],P.inputs['Base Color']);return m
WALL=[brick('ST_砖红',(.16,.045,.03),(.11,.03,.022),(.10,.09,.08)),brick('ST_砖黄',(.26,.17,.09),(.19,.12,.06),(.14,.12,.10)),brick('ST_砖褐',(.09,.05,.035),(.13,.07,.045),(.08,.07,.06))]
ROOF=mat('ST_屋顶',(.03,.03,.035),.9);TRIM=mat('ST_白边',(.45,.44,.42),.6);DARK=mat('ST_黑窗',(.01,.012,.016),.08)
BC=[(1,.60,.24),(1,.03,.02),(.03,.8,.08),(1,.62,.26),(.06,.16,1),(1,.35,.03)]
BULB=[mat('ST_灯泡%d_%d'%(i,j),c,.4,e*k) for i,(c,e) in enumerate(zip(BC,(9,15,13,9,22,14))) for j,k in enumerate((.35,1.,1.9))]
def curtained(name,col,e):
    m=mat(name,(.02,.02,.02),.3,e,ecol=col);t=m.node_tree;n=t.nodes.new;L=t.links.new;P=next(x for x in t.nodes if x.type=='BSDF_PRINCIPLED');tc=n('ShaderNodeTexCoord');mp=n('ShaderNodeMapping');mp.inputs['Scale'].default_value=(.3,6,.35);a=n('ShaderNodeTexNoise');a.inputs['Detail'].default_value=2;a.inputs['Scale'].default_value=1;b=n('ShaderNodeTexNoise');b.inputs['Scale'].default_value=1.1;u=n('ShaderNodeMath');u.operation='MULTIPLY';mr=n('ShaderNodeMapRange');mr.inputs[1].default_value=.14;mr.inputs[2].default_value=.40;mr.inputs[3].default_value=.05*e;mr.inputs[4].default_value=1.3*e
    L(tc.outputs['Object'],mp.inputs[0]);L(mp.outputs[0],a.inputs[0]);L(tc.outputs['Object'],b.inputs[0]);L(a.outputs[0],u.inputs[0]);L(b.outputs[0],u.inputs[1]);L(u.outputs[0],mr.inputs[0]);L(mr.outputs[0],P.inputs['Emission Strength']);return m
WIN=[curtained('ST_窗%d'%i,c,e) for i,(c,e) in enumerate([((1,.50,.18),.30),((1,.60,.28),.20),((.45,.6,1),.10)])]
DOOR=mat('ST_木门',(.045,.012,.010),.45);PANE=mat('ST_门上小窗',(1,.55,.22),.4,.30)
STONE=mat('ST_石阶',(.22,.21,.2),.8);SNOW=mat('ST_残雪',(.6,.64,.7),.8);HEDGE=mat('ST_冬青',(.012,.03,.012),.9);BARK=mat('ST_树皮',(.05,.038,.03),.9)
class B:
    def __init__(s):s.v=[];s.f=[];s.i=[]
    def box(s,a,b,m):
        n=len(s.v);s.v+=[(x,y,z) for x in(a[0],b[0]) for y in(a[1],b[1]) for z in(a[2],b[2])]
        for q in((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)):s.f.append([n+k for k in q]);s.i.append(m)
    def bulb(s,p,m,r=.022):
        if m>=b0:m=b0+(m-b0)*3+R.choice((0,1,1,2))
        n=len(s.v);s.v+=[(p[0]+r*a,p[1]+r*b,p[2]+r*c) for a,b,c in((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1.3),(0,0,-1.3))]
        for q in((0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5)):s.f.append([n+k for k in q]);s.i.append(m)
    def string(s,pts,cols,gap=.21,sag=.05,r=.022):
        k=0
        for a,b in zip(pts,pts[1:]):
            a,b=Vector(a),Vector(b);n=max(1,int((b-a).length/gap))
            for i in range(n):
                u=i/n;p=a.lerp(b,u);p.z-=sag*abs(math.sin(u*math.pi*max(1,round((b-a).length/1.2))));p+=Vector([R.uniform(-.015,.015) for _ in range(3)])
                if R.random()>.06:s.bulb(p,cols[k%len(cols)],r)
                k+=1
MATS=[None,ROOF,TRIM,DARK]+WIN+[STONE,SNOW,HEDGE]+BULB+[DOOR,PANE];b0=10;DR=b0+len(BULB)
HOUSE=[]
for k in range(7):
    b=B();w=7.0;h=6.4+R.uniform(-.3,.6);b.box((0,-w/2,0),(9,w/2,h),0)
    if k%3==0:
        n=len(b.v);b.v+=[(-.3,-w/2-.2,h),(-.3,w/2+.2,h),(9.2,w/2+.2,h),(9.2,-w/2-.2,h),(-.3,0,h+2.2),(9.2,0,h+2.2)];b.f+=[[n,n+4,n+5,n+3],[n+1,n+2,n+5,n+4],[n,n+1,n+4],[n+3,n+5,n+2]];b.i+=[1,1,0,0];edge=[(-.36,-w/2-.2,h),(-.36,0,h+2.2),(-.36,w/2+.2,h)]
    else:b.box((-.25,-w/2,h),(.2,w/2,h+.5),2);b.box((0,-w/2,h),(9,w/2,h+.2),1);edge=[(-.32,-w/2,h+.25),(-.32,w/2,h+.25)]
    pal=[[b0],[b0+1,b0+2],[b0,b0+1],[b0+4,b0],[b0+1,b0+2,b0+5,b0+4],[b0],[b0+2,b0+1,b0]][k]
    b.string(edge,pal)
    if k%2:b.string([(-.3,-w/2+.1,h),(-.3,-w/2+.1,.6)],pal);b.string([(-.3,w/2-.1,.6),(-.3,w/2-.1,h)],pal)
    for fl in(0,1):
        for y in(-2.1,0,2.1):
            if fl==0 and y==0:continue
            z=1.3+fl*2.9;lit=R.random()<.62;b.box((-.06,y-.62,z-.08),(.05,y+.62,z+1.58),2);b.box((-.085,y-.5,z),(.0,y+.5,z+1.5),R.choice((4,4,5,6)) if lit else 3)
            b.box((-.1,y-.03,z),(-.07,y+.03,z+1.5),2);b.box((-.1,y-.5,z+.72),(-.07,y+.5,z+.78),2)
            if R.random()<.7:b.string([(-.13,y-.62,z),(-.13,y-.62,z+1.58),(-.13,y+.62,z+1.58),(-.13,y+.62,z)],[R.choice(pal)])
    b.box((-.1,-.55,.7),(.02,.55,2.9),2);b.box((-.14,-.44,.7),(-.05,.44,2.75),DR);[b.box((-.15,y-.13,2.15),(-.13,y+.13,2.55),DR+1) for y in(-.19,.19)];b.box((-1.5,-1,2.95),(0,1,3.1),1)
    for i in range(4):b.box((-1.5+.3*i-.3,-.9,0),(0,.9,.18*(i+1)),7)
    b.string([(-1.52,-1,3.02),(-1.52,1,3.02)],pal);[b.box((-1.45,y-.06,.7),(-1.33,y+.06,3),2) for y in(-.95,.95)];b.string([(-1.4,-.95,3),(-1.4,-.95,.8)],[b0]);b.string([(-1.4,.95,3),(-1.4,.95,.8)],[b0])
    for y in(-2.4,2.4):
        b.box((-1.3,y-.9,0),(-.4,y+.9,.95),9);b.box((-1.25,y-.8,.95),(-.45,y+.6,.99),8)
        for _ in range(70):b.bulb((-1.33+R.random()*.1,y+R.uniform(-.9,.9),R.uniform(.15,1.05)),R.choice(pal))
    if k in(1,4):
        for z,r in((.55,.55),(1.35,.4),(1.95,.27)):
            n=len(b.v)
            for i in range(7):
                for j in range(10):t=math.pi*i/6;a=2*math.pi*j/10;b.v.append((-2.1+r*math.sin(t)*math.cos(a),-1.9+r*math.sin(t)*math.sin(a),z+r*math.cos(t)))
            for i in range(6):
                for j in range(10):b.f.append([n+i*10+j,n+i*10+(j+1)%10,n+i*10+10+(j+1)%10,n+i*10+10+j]);b.i.append(5)
    m=mesh('ST_房%d'%k,b.v,b.f,[WALL[k%3]]+MATS[1:],b.i);HOUSE.append((m,pal))
def sit(name,data,x,y,rz=0,z=0):
    o=link(D.objects.new(name,data),ST);o.location=(x,y,z);o.rotation_euler=(0,0,rz);return o
glow=0
def house(x,y,rz,i):
    global glow
    m,pal=HOUSE[(i*3+i//5)%7];sit('房',m,x,y,rz)
    L=D.lights.new('房光','AREA');L.shape='RECTANGLE';L.size=5;L.size_y=2.5;c=Vector((1,.5,.2))*.75+Vector(BC[pal[i%len(pal)]-b0])*.8;L.color=c;L.energy=24 if len(pal)>1 else 15
    d=Euler((0,0,rz)).to_matrix()@Vector((-1.7,0,3.2));o=sit('房光',L,x+d.x,y+d.y);o.rotation_euler=(d.xy.to_3d()+Vector((0,0,-.35))).to_track_quat('-Z','Y').to_euler();o.visible_camera=False;glow+=1
i=0;y=34.
while y>YB+13:house(9.6,y,0,i);house(-9.6,y-2,math.pi,i+2);y-=7.6;i+=1
x=34.
while x>-108:
    house(x,YB-9.6,-math.pi/2,i)
    if abs(x)>21:house(x-2,YB+9.6,math.pi/2,i+3)
    x-=7.6;i+=1

def ground():
    m=mat('ST_湿柏油',(.022,.023,.026),.35);t=m.node_tree;n=t.nodes.new;P=next(q for q in t.nodes if q.type=='BSDF_PRINCIPLED');tc=n('ShaderNodeTexCoord');a=n('ShaderNodeTexNoise');a.inputs['Scale'].default_value=.35;a.inputs['Detail'].default_value=5
    mr=n('ShaderNodeMapRange');mr.inputs[1].default_value=.42;mr.inputs[2].default_value=.62;mr.inputs[3].default_value=.06;mr.inputs[4].default_value=.42;b=n('ShaderNodeTexNoise');b.inputs['Scale'].default_value=40;bu=n('ShaderNodeBump');bu.inputs['Strength'].default_value=.12
    for q in(a,b):t.links.new(tc.outputs['Object'],q.inputs[0])
    t.links.new(a.outputs[0],mr.inputs[0]);t.links.new(mr.outputs[0],P.inputs['Roughness']);t.links.new(b.outputs[0],bu.inputs['Height']);t.links.new(bu.outputs[0],P.inputs['Normal']);return m
b=B();b.box((-150,YB-60,-.3),(60,70,-.12),0);A_=ground();sit('地',mesh('地',b.v,b.f,[A_],b.i),0,0,0,.12)
b=B()
for sx in(-1,1):b.box((sx*5 if sx>0 else -9.7,YB+5,0),(9.7 if sx>0 else -5,70,.14),0)
b.box((-150,YB-9.7,0),(60,YB-5,.14),0);b.box((-150,YB+5,0),(-5,YB+9.7,.14),0);b.box((5,YB+5,0),(60,YB+9.7,.14),0);sit('人行道',mesh('人行道',b.v,b.f,[STONE],b.i),0,0)

def parked(k):
    pr=[(-2.3,.35),(-2.3,.85),(-1.55,.98),(-.95,1.42),(.75,1.45),(1.6,1.0),(2.25,.88),(2.3,.35)];v=[];fc=[];mi=[]
    for j,(yy,ins) in enumerate(((-.88,0),(-.80,.0),(.80,0),(.88,0))):
        for a,z in pr:zz=z if j in(1,2) else min(z,.95);v.append((yy*(.86 if z>1.1 else 1),a,zz))
    n=len(pr)
    for j in range(3):
        for a in range(n-1):fc.append([j*n+a,j*n+a+1,(j+1)*n+a+1,(j+1)*n+a]);mi.append(1 if a in(2,4) or(a==3 and j!=1) else 0)
    b=B();b.v,b.f,b.i=v,fc,mi
    for yy in(-1.45,1.45):
        for s_ in(-.86,.78):b.box((s_,yy-.32,0),(s_+.1,yy+.32,.62),2)
    for s_ in(-.7,.45):b.box((s_,2.27,.68),(s_+.28,2.33,.78),3)
    b.box((-.7,-1.2,1.44),(.7,.6,1.5),4)
    return mesh('停车%d'%k,b.v,b.f,[mat('车漆%d'%k,c,.25,0,.3,1),DARK,ROOF,mat('反光片%d'%k,(.25,.01,.01),.2),SNOW],b.i)
C_=[None]*4
for k,c in enumerate(((.02,.025,.035),(.3,.31,.32),(.12,.01,.012),(.02,.05,.10))):C_[k]=parked(k)
yy=30.;k=0
while yy>YB+14:
    if R.random()<.8:sit('停车',C_[k%4],4.0+R.uniform(-.1,.1),yy,0)
    if R.random()<.8:sit('停车',C_[(k+2)%4],-4.0,yy-1,0)
    yy-=5.9;k+=1
xx=26.
while xx>-104:
    if abs(xx)>12:
        if R.random()<.8:sit('停车',C_[k%4],xx,YB+4.0,math.pi/2)
    if R.random()<.8 and not -14<xx<12:sit('停车',C_[(k+1)%4],xx-2,YB-4.0,math.pi/2)
    xx-=5.9;k+=1

b=B();b.i=[];prev=None
for z in range(0,5):b.box((-.11+.02*z,-.11+.02*z,z*.9),(.11-.02*z,.11-.02*z,z*.9+.9),0)
for _ in range(9):
    a=R.uniform(0,6.28);l=R.uniform(1.2,2.2)
    for s_ in range(8):u=s_/8;p=(math.cos(a)*l*u*.7,math.sin(a)*l*u*.7,3.4+l*u);b.box((p[0]-.03,p[1]-.03,p[2]),(p[0]+.03,p[1]+.03,p[2]+.3),0)
for z in range(110):
    a=z*.85;n=len(b.i);b.bulb((.17*math.cos(a),.17*math.sin(a),.3+z*.032),0);b.i[n:]=[1+z%3]*(len(b.i)-n)
TREE=mesh('ST_树',b.v,b.f,[BARK]+BULB[:3],b.i)

LAMP=[];XB=lambda f:-R0-(dist[f]-S0-ARC)
for j,f in enumerate((300,350,394,434,472,507)):LAMP.append(Vector((XB(min(f,N)),YB+(5.6 if j%2 else -5.6),0)))
LAMP+=[Vector((XB(N)-13*k,YB+(5.6 if k%2 else -5.6),0)) for k in(1,2,3)]+[Vector((14,YB-5.6,0))]
y=22.
while y>YB+12:LAMP.append(Vector((5.6 if len(LAMP)%2 else -5.6,y,0)));y-=19
b=B();b.box((-.07,-.07,0),(.07,.07,6.6),0);b.box((-1.5,-.04,6.55),(.05,.04,6.63),0);b.box((-1.7,-.12,6.46),(-1.1,.12,6.55),1);POLE=mesh('ST_灯杆',b.v,b.f,[mat('ST_杆',(.05,.055,.05),.6),mat('ST_灯头',(1,.6,.28),.4,40)],b.i)
for p in LAMP:
    toward=Vector((0,YB-p.y,0)) if p.y<YB+7 else Vector((-p.x,0,0));rz=math.atan2(toward.y,toward.x)+math.pi;sit('灯杆',POLE,p.x,p.y,rz)
    L=D.lights.new('路灯光','AREA');L.shape='DISK';L.size=.45;L.energy=520;L.color=(1,.55,.24);c=p+toward.normalized()*1.4;o=sit('路灯光',L,c.x,c.y,0,6.4);o.visible_camera=False
for j in range(26):
    if j<9:p=(R.choice((-6.4,6.4)),26-j*8.3)
    else:p=(-14-(j-9)*6.1,YB+R.choice((-6.5,6.5)))
    if j>=9 or p[1]>YB+10:sit('树',TREE,p[0],p[1],R.uniform(0,6))

b=B()
for _ in range(2600):
    u=R.uniform(-20,dist[N]+30);side=R.choice((-1,1))*R.uniform(1.35,6);z=R.uniform(.2,5)
    if u<S0:p=(side,-u,z)
    elif u<S0+ARC:continue
    else:p=(-R0-(u-S0-ARC),YB+side,z)
    b.bulb(p,0,R.uniform(.005,.011))
sit('细雪',mesh('细雪',b.v,b.f,[mat('ST_雪花',(.9,.93,1),.6,.25)],b.i),0,0)
W=D.worlds.new('夜空03');S.world=W;W.use_nodes=True;bg=next(n for n in W.node_tree.nodes if n.type=='BACKGROUND');bg.inputs[0].default_value=(.055,.04,.045,1);bg.inputs[1].default_value=.35

_c=s03.cargo();_c['SILVER_008'].hide_render=_c['SILVER_008'].hide_viewport=True
for o in D.objects:
    if o.type=='LIGHT' and o.name not in('房光','路灯光') and o.parent is not ST:o['cab']=1
s03.lamps('屏幕仪表:1.6,后厢垫光:.03')
for o in[o for n in('CASKET_WATERDROPS',) if n in D.collections for o in list(D.collections[n].all_objects)]:
    if o:o.hide_render=True;o.hide_viewport=True
for n in('帘_束起_左','帘_束起_左_绑带','帘_束起_右','帘_束起_右_绑带','屏_时间','屏_台名','屏_节目','iPhone_屏_来电','iPhone_字_来电_电量','iPhone_字_通话_电量','iPhone_字_通话_计时'):
    o=D.objects.get(n)
    if o:o.hide_render=True;o.hide_viewport=True
for n in('温度_左','温度_右'):D.objects[n].data.body='79'
D.objects['表_挡位'].data.body='D'
d=D.objects['屏_节目'];c=d.data.copy();c.body='79°F';c.size=d.data.size*3.6;o79=D.objects.new('屏_79',c);link(o79);o79.matrix_world=d.matrix_world.copy()

c.materials.clear();c.materials.append(mat('屏字琥珀',(1,.50,.16),.4,.17))
t=D.objects['中控屏'].data.materials[0].node_tree
for n in list(t.nodes):
    for q in n.inputs:
        if q.name=='Strength' and n.type=='EMISSION' or q.name=='Emission Strength':
            if q.links:mu=t.nodes.new('ShaderNodeMath');mu.operation='MULTIPLY';mu.inputs[1].default_value=.06;t.links.new(q.links[0].from_socket,mu.inputs[0]);t.links.new(mu.outputs[0],q)
            else:q.default_value*=.06
        if q.name in('Emission Color','Color') and n.type in('EMISSION','BSDF_PRINCIPLED') and q.links:
            mx=t.nodes.new('ShaderNodeVectorMath');mx.operation='MULTIPLY';mx.inputs[1].default_value=(1.25,.80,.42);t.links.new(q.links[0].from_socket,mx.inputs[0]);t.links.new(mx.outputs[0],q)
for n,k in(('屏漏光_中控',1.),('屏漏光_仪表',2.4),('屏漏光_空调',1.8),('屏漏光_脚窝左',1.2),('屏漏光_脚窝右',2)):q=D.objects[n].data;q.color=(1,.62,.32);q.energy*=k

for nm,loc,sz,e_,col_,rt in(('底光前',(0,-.05,1.54),(.9,.5),.16,(1,.70,.46),(0,0,0)),('盘光',(.62,-.30,1.42),(.06,.4),.8,(1,.62,.34),(0,.75,0)),('盖沿',(0,3.25,1.60),(.8,.05),.30,(.62,.74,1),(-1.05,0,0)),('花光',(-.12,1.62,1.70),(.12,.12),.08,(1,.90,.78),(1.05,0,-.15)),('帘光',(-.1,-.25,1.50),(.5,.1),.05,(1,.7,.46),(1.15,0,0))):
    L=D.lights.new(nm,'AREA');L.shape='RECTANGLE';L.size,L.size_y=sz;L.energy=e_;L.color=col_;o=link(D.objects.new(nm,L));o.location=loc;o.rotation_euler=rt;o.visible_camera=False;o.visible_glossy=False
for f,v in((0,.16),(205,.16),(245,.045)):D.lights['底光前'].energy=v;D.lights['底光前'].keyframe_insert('energy',frame=f)

L=D.lights.new('线头光','SPOT');L.energy=1.6;L.color=(1,.66,.36);L.spot_size=math.radians(26);L.spot_blend=.8;L.shadow_soft_size=.012;o=link(D.objects.new('线头光',L));o.location=(.40,-.62,1.24);o.rotation_euler=(Vector((.135,-.645,1.01))-o.location).to_track_quat('-Z','Y').to_euler()
for f,v in((0,1.6),(60,1.6),(110,.3)):L.energy=v;L.keyframe_insert('energy',frame=f)

def _wheel(f):return math.radians(sp([(0,0),(T0-26,0),(T0+8,-74),(T1-30,-80),(T1+14,7),(T1+40,0),(N,0)],f)+5.5*noise.noise((f*.045,3,1))+2.*noise.noise((f*.12,8,1))+2.2*math.sin(f*.105)*smooth(0,20,f)*(1-smooth(T0-40,T0-10,f)))
def wheel(f):
    if THUD+2<=f<=THUD+30:f=(THUD+2) if f<=THUD+15 else THUD+2+28*smooth(THUD+15,THUD+30,f)
    return _wheel(f)
w=D.objects['方向盘_转'];ax=Vector((0,0,1))
w.rotation_mode='QUATERNION'
dense(w,'rotation_quaternion',lambda f:Quaternion(ax,wheel(f)))

for n,k in(('指针_时速',.9),('指针_转速',1.4)):
    o=D.objects[n];o.rotation_mode='XYZ';b_=o.rotation_euler.copy();dense(o,'rotation_euler',lambda f,b_=b_,k=k:(b_.x,b_.y+math.radians((8.2-speed(max(0,f)))*3.*k+1.5*bump(f,5)),b_.z),3)

for nm,loc,sz,e_,to in(('仪表灯',(.405,-.735,1.178),(.30,.012),.16,(.405,-.80,1.07)),('仪表灯漏',(.405,-.775,1.05),(.26,.02),.10,(.33,-.60,1.17))):
    L=D.lights.new(nm,'AREA');L.shape='RECTANGLE';L.size,L.size_y=sz;L.energy=e_;L.color=(1,.60,.26);o=link(D.objects.new(nm,L));o.location=loc;o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler();o.visible_camera=False

amb=mat('键灯琥珀',(1,.52,.18),.4,1.6);b=B()
for x_ in(-.075,-.045,-.015,.015,.045,.075):b.box((x_-.004,-.0006,-.0007),(x_+.004,.0006,.0007),0)
o=link(D.objects.new('键灯',mesh('键灯',b.v,b.f,[amb],b.i)));o.location=(0,-.655,.935)

g=mat('仪表绿箭头',(.02,.9,.12),.4,7);ar=link(D.objects.new('右转箭头',mesh('右转箭头',[(-.011,0,0),(0,0,.008),(0,0,.0035),(.009,0,.0035),(.009,0,-.0035),(0,0,-.0035),(0,0,-.008)],[[0,1,2,3,4,5,6]],[g])));ar.location=(.352,-.792,1.146);ar.rotation_euler=(-.25,0,0)
ar.hide_render=True;ar.keyframe_insert('hide_render',frame=0)
for i in range(6):
    for f,h in((116+i*20,False),(126+i*20,True)):ar.hide_render=h;ar.keyframe_insert('hide_render',frame=f)
s03.interp(ar,'CONSTANT')

c1,c2=D.objects['圣卡_摆'],D.objects['圣卡_转']
for o in(c1,c2):o.rotation_mode='XYZ'
dense(c1,'rotation_euler',lambda f:(math.radians(5+5*noise.noise((f*.055,1,2))+2*math.sin(f*.21)),math.radians(-15*lean(f-3)+3.5*math.sin(f*.19+1)+3*noise.noise((f*.04,5,5))),0))
dense(c2,'rotation_euler',lambda f:(0,0,math.radians(74+12*noise.noise((f*.03,9,2))+6*math.sin(f*.26))))

X.materials(wear=.10,dust=.10,prints=.6)
X.threads(N,blow=[(0,1.),(90,.8),(150,1.)]);X.belt();X.dent()

def dashskin(name,base):
    m=D.materials.new(name);m.use_nodes=True;t=m.node_tree;n=t.nodes.new;L=t.links.new;P=next(x for x in t.nodes if x.type=='BSDF_PRINCIPLED');lk=n('ShaderNodeValue');lk.name='LOOK'
    def ma(op,a,b):
        q=n('ShaderNodeMath');q.operation=op
        for k,v in enumerate((a,b)):
            if isinstance(v,(int,float)):q.inputs[k].default_value=v
            else:L(v,q.inputs[k])
        return q.outputs[0]
    def rng(v,a,b):
        q=n('ShaderNodeMapRange');q.interpolation_type='SMOOTHSTEP';q.inputs[1].default_value=a;q.inputs[2].default_value=b;L(v,q.inputs[0]);return q.outputs[0]
    ge=n('ShaderNodeNewGeometry');sp_=n('ShaderNodeSeparateXYZ');L(ge.outputs['Position'],sp_.inputs[0]);nz=n('ShaderNodeSeparateXYZ');L(ge.outputs['Normal'],nz.inputs[0])
    vo=n('ShaderNodeTexVoronoi');vo.feature='DISTANCE_TO_EDGE';vo.inputs['Scale'].default_value=1/.0016;L(ge.outputs['Position'],vo.inputs['Vector']);gr=rng(vo.outputs[0],.02,.30)
    bu=n('ShaderNodeBump');bu.inputs['Strength'].default_value=.35;bu.inputs['Distance'].default_value=.00022;L(gr,bu.inputs['Height']);L(bu.outputs[0],P.inputs['Normal'])
    fi=n('ShaderNodeTexNoise');fi.inputs['Scale'].default_value=900;L(ge.outputs['Position'],fi.inputs['Vector'])
    du=ma('MULTIPLY',ma('MULTIPLY',rng(ma('MULTIPLY',sp_.outputs[1],-1),.90,1.12),rng(nz.outputs[2],.4,.95)),ma('ADD',.10,ma('MULTIPLY',fi.outputs[0],.12)))
    mx=n('ShaderNodeMix');mx.data_type='RGBA';mx.inputs[6].default_value=(*base,1);mx.inputs[7].default_value=(.22,.205,.185,1);L(du,mx.inputs[0]);L(mx.outputs[2],P.inputs['Base Color'])
    L(ma('ADD',ma('ADD',.50,ma('MULTIPLY',gr,-.05)),du),P.inputs['Roughness']);P.inputs['Specular IOR Level'].default_value=.45;return m
_up,_dn=dashskin('仪表台上皮',(.020,.0175,.0155)),dashskin('仪表台下皮',(.028,.0215,.0165))
for o in D.objects:
    if o.type!='MESH':continue
    if o.name in('仪表台_上软包','仪表罩'):o.data.materials.clear();o.data.materials.append(_up)
    if o.name=='仪表台_下软包':o.data.materials.clear();o.data.materials.append(_dn)
    if o.name.startswith(('DIRT_dash','仪表台_缝线2')):o.hide_render=o.hide_viewport=True

def fog(src,name,off,z0,z1,axis):
    s_=D.objects[src];o=s_.copy();o.data=s_.data.copy();o.name=name;link(o);o.parent=None;o.matrix_world=s_.matrix_world.copy();o.data.materials.clear();o.animation_data_clear()
    m=D.materials.new(name);m.use_nodes=True;t=m.node_tree;t.nodes.clear();n=t.nodes.new;L=t.links.new
    out=n('ShaderNodeOutputMaterial');mx=n('ShaderNodeMixShader');tr=n('ShaderNodeBsdfTransparent');tl=n('ShaderNodeBsdfTranslucent');df=n('ShaderNodeBsdfDiffuse');m2=n('ShaderNodeMixShader');m2.inputs[0].default_value=.35
    tl.inputs[0].default_value=df.inputs[0].default_value=(.8,.85,.9,1);geo=n('ShaderNodeNewGeometry');sx=n('ShaderNodeSeparateXYZ');no=n('ShaderNodeTexNoise');no.inputs['Scale'].default_value=9;no.inputs['Detail'].default_value=7
    h=n('ShaderNodeValue');h.name='高';ad=n('ShaderNodeMath');ad.operation='MULTIPLY_ADD';ad.inputs[1].default_value=.13;sb=n('ShaderNodeMath');sb.operation='SUBTRACT';mr=n('ShaderNodeMapRange');mr.interpolation_type='SMOOTHSTEP';mr.inputs[1].default_value=0;mr.inputs[2].default_value=.11;mr.inputs[3].default_value=0;mr.inputs[4].default_value=.80
    L(geo.outputs['Position'],sx.inputs[0]);L(geo.outputs['Position'],no.inputs[0]);L(no.outputs[0],ad.inputs[0]);L(h.outputs[0],ad.inputs[2]);L(ad.outputs[0],sb.inputs[0]);L(sx.outputs[2],sb.inputs[1]);L(sb.outputs[0],mr.inputs[0]);L(mr.outputs[0],mx.inputs[0]);L(tr.outputs[0],mx.inputs[1]);L(df.outputs[0],m2.inputs[1]);L(tl.outputs[0],m2.inputs[2]);L(m2.outputs[0],mx.inputs[2]);L(mx.outputs[0],out.inputs[0])
    for f,v in((1,z0),(300,z1)):h.outputs[0].default_value=v;h.outputs[0].keyframe_insert('default_value',frame=f)
    s03.interp(t);o.data.materials.append(m);o.location+=Vector(off);o.visible_shadow=False
fog('前门玻璃_左','侧窗雾_左',(-.004,0,0),1.12,1.29,0);fog('前门玻璃_右','侧窗雾_右',(.004,0,0),1.10,1.24,0);fog('风挡_雾气和油膜','风挡雾',(0,.004,-.002),1.04,1.20,0)

def reflect():
    s_=X.ob('WINDSHIELD','MESH');o=s_.copy();o.data=s_.data.copy();o.name='风挡反光';link(o);o.parent=None;o.matrix_world=s_.matrix_world.copy();o.animation_data_clear();o.location+=Vector((0,.006,-.004))
    m=D.materials.new('风挡反光 LOOK');m.use_nodes=True;m.cycles.emission_sampling='NONE';t=m.node_tree;t.nodes.clear();n=t.nodes.new;L=t.links.new
    out=n('ShaderNodeOutputMaterial');ad=n('ShaderNodeAddShader');tr=n('ShaderNodeBsdfTransparent');em=n('ShaderNodeEmission');geo=n('ShaderNodeNewGeometry');mp=n('ShaderNodeMapping');mp.vector_type='POINT';mp.inputs['Scale'].default_value=(5.5,3.2,0)
    vo=n('ShaderNodeTexVoronoi');vo.voronoi_dimensions='2D';vo.inputs['Scale'].default_value=1;vo.inputs['Randomness'].default_value=.9;mr=n('ShaderNodeMapRange');mr.interpolation_type='SMOOTHERSTEP';mr.inputs[1].default_value=.34;mr.inputs[2].default_value=.02;mr.inputs[3].default_value=0;mr.inputs[4].default_value=1
    sx=n('ShaderNodeSeparateColor');cr=n('ShaderNodeValToRGB');cr.color_ramp.interpolation='CONSTANT';e=cr.color_ramp.elements;e[0].color=(0,0,0,1);e[1].position=.42;e[1].color=(1,.55,.2,1)
    for p_,c_ in((.66,(1,.04,.02,1)),(.78,(.05,.75,.10,1)),(.90,(.08,.18,1,1))):q=e.new(p_);q.color=c_
    st=n('ShaderNodeMath');st.operation='MULTIPLY';st.inputs[1].default_value=.16
    L(geo.outputs['Position'],mp.inputs['Vector']);L(mp.outputs[0],vo.inputs['Vector']);L(vo.outputs['Distance'],mr.inputs[0]);L(vo.outputs['Color'],sx.inputs[0]);L(sx.outputs[0],cr.inputs[0]);L(cr.outputs[0],em.inputs[0]);L(mr.outputs[0],st.inputs[0]);L(st.outputs[0],em.inputs[1]);L(tr.outputs[0],ad.inputs[0]);L(em.outputs[0],ad.inputs[1]);L(ad.outputs[0],out.inputs[0])
    for f in range(0,N+3,2):mp.inputs['Location'].default_value=(.9*lean(f),-3.2*.055*dist[f],0);mp.inputs['Location'].keyframe_insert('default_value',frame=f)
    s03.interp(t);o.data.materials.clear();o.data.materials.append(m);o.visible_shadow=o.visible_diffuse=o.visible_glossy=False
reflect()

RING=lambda f:(math.exp(-(f-THUD)/42)*math.sin((f-THUD)*.17) if f>THUD else 0)
OPEN=lambda f:sp([(0,0),(384,0),(412,.5),(436,1.),(470,1.),(N,.9)],f)+.30*max(0,RING(f-2))
SWAY=lambda f:.45*lean(f-4)+.10*math.sin(f*.13)+.15*noise.noise((f*.04,4,4))+.9*RING(f)
import numpy as np
for sd in('左','右'):
    for ring in('','_环'):
        o=D.objects['帘_留缝_'+sd+ring];m=o.data;P=np.empty(len(m.vertices)*3);m.vertices.foreach_get('co',P);P=P.reshape(-1,3);sg=1 if sd=='左' else -1;hang=np.clip((1.71-P[:,2])/1.1,0,1)
        o.shape_key_add(name='B',from_mix=False)
        a=P.copy();a[:,0]=sg*.6-(sg*.6-P[:,0])*(.50+(0 if ring else .06)*np.sin(P[:,2]*7));inner=np.clip(1-(np.abs(P[:,0])-.09)/.3,0,1)
        if not ring:a[:,1]+=.05*inner*np.sin(np.clip((1.71-P[:,2])/.8,0,1)*np.pi)
        k=o.shape_key_add(name='开',from_mix=False);k.data.foreach_set('co',a.ravel())
        for f in range(0,N+3,2):k.value=max(0,OPEN(f));k.keyframe_insert('value',frame=f)
        if not ring:
            a=P.copy();a[:,0]+=.05*hang;a[:,1]+=.022*hang*np.sin(P[:,0]*9+1);k2=o.shape_key_add(name='晃',from_mix=False);k2.slider_min=-1;k2.data.foreach_set('co',a.ravel())
            for f in range(0,N+3,2):k2.value=max(-1,min(1,SWAY(f)));k2.keyframe_insert('value',frame=f)
        s03.interp(m.shape_keys)

rr=D.objects.get('ROSES_FULL_ROOT') or next(o for c in D.collections if c.get('hero')=='roses' for o in c.all_objects if o.parent is None);rr.rotation_mode='XYZ';e=rr.rotation_euler.copy();dense(rr,'rotation_euler',lambda f:(e.x+math.radians(.35*bump(f,7)),e.y-math.radians(0.5*lean(f-2)+.3*bump(f,8)),e.z))
def roof(x,y):
    o=D.objects['顶棚'];M=o.matrix_world.inverted();ok,l,_,_=o.ray_cast(M@Vector((x,y,1.40)),M.to_3x3()@Vector((0,0,1)));return (o.matrix_world@l).z if ok else 1.7

for p in LAMP:
    fr=[(f,(pose(f).inverted()@(p+Vector((0,0,6.4))))) for f in range(1,N+1)];fr=[(f,q) for f,q in fr if -3.<q.y<4.5 and abs(q.x)<9]
    if len(fr)<6:continue
    sd=1 if fr[len(fr)//2][1].x>0 else -1;mid=fr[len(fr)//2][0]

    J=[('扫前',(.35,.10),6 if mid<225 else .10,(-sd*.8,0,-.6),lambda u:(sd*.52,-.95+1.5*u,1.40))] if mid<290 else [('扫盖',(.05,.30),9,(-.78,-.42,-.42),lambda u:(.47,1.15+2.35*u,roof(.44,1.15+2.35*u)-.05)),('扫把手',(.40,.04),1.1,(.60,-.35,-.65),lambda u:(-.54,1.2+2.2*u,1.60))]
    for nm,sz,e_,dr,at in J:
        L=D.lights.new(nm,'AREA');L.shape='RECTANGLE';L.size,L.size_y=sz;L.color=(1,.60,.29);L.spread=math.radians(105);o=link(D.objects.new(nm,L));o.rotation_euler=Vector(dr).to_track_quat('-Z','Y').to_euler();o.visible_camera=False;L.energy=0;L.keyframe_insert('energy',frame=max(0,fr[0][0]-1))
        for f,q in fr:
            u=(q.y+3)/7.5;o.location=at(u);o.keyframe_insert('location',frame=f);L.energy=e_*math.sin(math.pi*u)**.8;L.keyframe_insert('energy',frame=f)
        s03.interp(o);s03.interp(L)
L=D.objects['盖沿'].data
for f,v in((0,.30),(372,.30),(396,2.6),(424,2.6),(456,.30)):L.energy=v;L.keyframe_insert('energy',frame=f)

for nm,loc,sz,e_,to in(('头光弧',(.30,.72,1.70),(.30,.05),1.5,(-.02,1.36,1.24)),('头光把手',(-.42,.74,1.36),(.05,.30),.9,(0,1.30,1.03))):
    L=D.lights.new(nm,'AREA');L.shape='RECTANGLE';L.size,L.size_y=sz;L.color=(1,.62,.32);L.spread=math.radians(110);o=link(D.objects.new(nm,L));o.location=loc;o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler();o.visible_camera=False
    for f,k in((0,0),(330,.12),(376,.35),(398,1),(420,1),(462,.12),(N,.1)):L.energy=e_*k;L.keyframe_insert('energy',frame=f)
    s03.interp(L)

def cargo():
    """render script"""
    R_=[o for c in D.collections if c.get('hero') in('casket','roses') for o in c.all_objects if o.parent is None]
    return R_+[D.objects['FRAME_ROOT']]
for o in D.objects:
    if re.fullmatch(r'CASKET_PIN_[FBLR]\d',o.name):o.location.y+=.28
for o in cargo():
    l=o.location.copy()+Vector((0,.28,0))
    for f,x in((0,0),(THUD-1,0),(THUD+3,.017),(THUD+6,.014),(N+2,.014)):o.location=l+Vector((x,0,0));o.keyframe_insert('location',frame=f)
    s03.interp(o)

pos=[(1,(.020,-.190,1.135)),(60,(.0,-.150,1.165)),(130,(-.03,-.105,1.20)),(212,(-.045,-.080,1.215)),(238,(-.04,-.115,1.225)),(266,(-.045,-.225,1.24)),(292,(-.075,-.29,1.25)),(320,(-.075,-.27,1.252)),(350,(-.075,-.17,1.254)),(378,(-.065,.04,1.26)),(408,(-.09,.355,1.28)),(438,(-.20,.58,1.30)),(474,(-.40,.72,1.30)),(N,(-.485,.79,1.285))]
_l0=[(1,(.265,-.66,1.012)),(34,(.255,-.64,1.045)),(90,(.175,-.57,1.125)),(134,(.155,-.56,1.150)),(196,(.140,-.56,1.155))]
_l1=[(306,(-.045,1.10,1.185)),(345,(-.045,1.12,1.185)),(378,(-.02,1.40,1.17)),(408,(-.04,1.60,1.15)),(440,(-.10,1.90,1.18)),(480,(-.12,2.06,1.21)),(N,(-.10,2.08,1.215))]

F0,F1=212,302;EA=22;yaw=lambda p,l:math.degrees(math.atan2(-(l[0]-p[0]),-(l[1]-p[1])))%360
A0=yaw(sp(pos,F0),sp(_l0,F0))-360;A1=yaw(sp(pos,F1),_l1[0][1])
def turn(f):
    t,T_=min(max(f-F0,0),F1-F0),F1-F0;v=1/(T_-EA);g=lambda x:EA*((x/EA)**3-.5*(x/EA)**4)
    return A0+(A1-A0)*v*(g(t) if t<EA else EA/2+(t-EA) if t<=T_-EA else (T_-EA)-g(T_-t))
look=[k for k in _l0]
for f in range(F0,F1+1,4):
    p,a=sp(pos,f),math.radians(turn(f));u=(f-F0)/(F1-F0);look.append((f,(p.x-math.sin(a)*.6,p.y-math.cos(a)*.6,sp([(F0,1.155),(246,1.19),(276,1.222),(F1,1.222)],f))))
_z=sp(pos,F1);look=[k for k in look if k[0]<F1-3]+[k if k[0]>F1 else k for k in _l1]
cam=s03.camera('CAM_0303',N,pos,look,[(1,50),(130,46),(196,42),(234,32),(284,32),(312,45),(345,48),(378,49),(408,45),(450,38),(N,36)],roll=[(0,0),(T0-10,0),(T0+20,-2.2),(T1-10,-2.),(T1+18,.8),(T1+44,0),(N,0)],hand=.6,seed=33)
for fc in s03.curves(cam.data):
    if fc.data_path.startswith('dof'):fc.keyframe_points.clear()
FP=[(1,(.135,-.645,1.012)),(44,(.135,-.645,1.012)),(88,(.25,-.46,1.12)),(212,(.25,-.46,1.12)),*[(f,tuple(sp(pos,f)+(sp(look,f)-sp(pos,f)).normalized()*(.50+(.86-.50)*smooth(214,290,f)))) for f in range(218,300,6)],(322,(-.09,.59,1.25)),(350,(0,1.33,1.12)),(388,(0,1.33,1.12)),(440,(-.2,1.45,1.22)),(500,(-.28,1.66,1.24)),(N,(-.28,1.66,1.24))]
K.camera(cam,focus=FP,frames=(1,N))
for fc in s03.curves(cam.data):
    if fc.data_path=='dof.aperture_fstop':
        fc.keyframe_points.clear()
        for f,v in((1,6.),(40,5.),(90,4.),(212,4.),(230,3.),(284,3.4),(330,4.),(440,4.),(486,5.6),(N,5.6)):fc.keyframe_points.insert(f,v)
for f,v in((0,(0,0,0)),(THUD,(0,0,0)),(THUD+4,(.002,.003,-.005)),(THUD+10,(-.001,-.001,.002)),(THUD+18,(0,0,0))):cam.delta_location=v;cam.keyframe_insert('delta_location',frame=f)
X.wipers(N,period=80,wet=.35,slush=.3,salt=.5)
K.wear(.11,skip=('ST_','车漆','反光片','停车','N_窗','N_风挡','N_镜片','FX_','雾','N_塑封','N_黑绒','N_雪水','N_指纹'))
X.motes(N,box=((-.52,.75,1.0),(.50,3.2,1.62)),n=360)
K.haze(.012,box=((-.60,-.95,.70),(.60,3.44,1.80)))

T.speak('Wilson','原来是加长版的凯雷德。',en='They got the extended one.',start=75,dur=90)
S.frame_set(1)
T.finish(cam)
