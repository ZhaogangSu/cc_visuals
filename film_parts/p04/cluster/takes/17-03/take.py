import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','lib17')); from s17lib import *
import look
N=450
start(N,lid=0)
hide([ob('CRANK')],False)
S=sc()
def down(x,y,z=1.5,skip=()):
    """render script"""
    dg=bpy.context.evaluated_depsgraph_get();p=Vector((x,y,z))
    while True:
        h,q,n,_,o,_=S.ray_cast(dg,p,(0,0,-1),distance=2)
        if not h: return None
        if o.hide_render or o.name.startswith(('DROPS','THROW')+tuple(skip)): p=q-Vector((0,0,.0004));continue
        return q,n,o

dim([(0,.11),(6,.09),(10,.055),(15,.05)])

lamp=spot((-.84,8.35,1.98),(-1.24,6.4,1.10),64,1300,(1,.91,.78),'work_lamp',.5,.045);lamp.visible_camera=False

crank=ob('CRANK');crank.parent=ob('KEYHOLE_POS');crank.location=(0,-.018,0);crank.rotation_euler=(0,0,0)
def coast(w0,k=20.,c=1.15,cf=1.2):
    th,w,out=0.,w0,[];h=1/300
    for i in range(300*16):
        if i%10==0: out.append(th)
        a=k*math.sin(th)-c*w-cf*max(-1,min(1,w/.15));w+=a*h;th+=w*h
    return out
good=[(w/10,coast(w/10)) for w in range(30,160,2)];good=[g for g in good if abs(g[1][-1]-3*math.pi)<.2]
w0,TH=good[len(good)//3];print('#crank w0',w0,'end turns',round(TH[-1]/2/math.pi,3),'still moving at s',[round(abs(TH[i+3]-TH[i])*10,2) for i in range(0,150,15)])
for f in range(1,N+1): key(crank,'rotation_euler',f,-TH[f-1],1)

gi=[i for i,m in enumerate(crank.data.materials) if m and 'grip' in m.name][0]
gv=[crank.data.vertices[v].co for p in crank.data.polygons if p.material_index==gi for v in p.vertices]
glo=[min(v[i] for v in gv) for i in range(3)];ghi=[max(v[i] for v in gv) for i in range(3)];gc=[(a+b)/2 for a,b in zip(glo,ghi)];gr=min(ghi[0]-glo[0],ghi[2]-glo[2])/2
print('#grip local',[round(x,4) for x in glo],[round(x,4) for x in ghi],'r',round(gr,4))
upd();KM=ob('KEYHOLE_POS').matrix_world.copy()
def grip_low(f,lag=0):
    q=Matrix.Rotation(-TH[max(0,f-1-lag)],4,'Y')@Vector((gc[0],ghi[1]-.010,gc[2]));return KM@(q+Vector((0,-.018,0)))-Vector((0,0,gr))
vs,fs=[],[];n1,n2=20,16
for j in range(n1+1):
    u=j/n1;z=-u;r=.5*math.sin(math.pi*u**1.35)*(.55+.55*u) if 0<j<n1 else 0
    r=max(r,.16*(1-u)*(j<n1))
    for i in range(n2): a=2*math.pi*i/n2;vs.append((r*math.cos(a),r*math.sin(a),z))
for j in range(n1):
    for i in range(n2): a,b=j*n2+i,j*n2+(i+1)%n2;fs.append((a,a+n2,b+n2,b))
def _water():
    m=D.materials.get('S16_water')
    if m:return m
    m=D.materials.new('S16_water');t=m.node_tree;t.nodes.clear();p=t.nodes.new('ShaderNodeBsdfPrincipled');u=t.nodes.new('ShaderNodeOutputMaterial');t.links.new(p.outputs[0],u.inputs[0])
    p.inputs['Base Color'].default_value=(.97,.985,1,1);p.inputs['Roughness'].default_value=.015;p.inputs['IOR'].default_value=1.33;p.inputs['Transmission Weight'].default_value=1;return m
drop=mesh('melt_drop',vs,fs,_water())
FALL=F(3.35)
for f in range(1,N+1):
    t=(f-1)/FPS
    if f<=FALL:
        p=grip_low(f);v=(grip_low(f)-grip_low(f,1))*FPS if f>1 else Vector();s=.0065+.0025*ease(t/3.2);st=1+.35*ease((t-2.5)/.85)+.07*math.sin(t*41)*math.exp(-max(0,t-1.2)*.7)
        drop.location=p+Vector((0,0,.0012));drop.scale=(s*.95/st**.4,s*.95/st**.4,s*st);drop.rotation_euler=(0,max(-.8,min(.8,v.x*1.3)),0)
    else:
        T_=(f-FALL)/FPS;p=grip_low(FALL);z=p.z-4.9*T_*T_
        drop.location=(p.x,p.y,max(z,.655));drop.scale=(.0085,.0085,.0095)
    for q in('location','scale','rotation_euler'): drop.keyframe_insert(q,frame=f)
vis(drop,1,True);vis(drop,FALL+9,False)

g=ob('CASKET_GASKET');lip=g.copy();lip.data=g.data;link(lip);lip.name='GASKET_LIP'
bb=[Vector(c) for c in g.bound_box];hx=max(abs(c.x) for c in bb);hy=max(abs(c.y) for c in bb);lip.scale=(g.scale[0]*(.3462/hx),g.scale[1]*(1.0462/hy),g.scale[2])

hinge=ob('LID_HEAD_HINGE')
def lidang(t):
    if t<6: return 0
    a=.42*(1-math.exp(-(t-6)/.10))+.25*ease((t-6.2)/.6)
    u=max(0,min(1,(t-6.7)/2.25));a+=91.5*(1-(1-u)**2.6)*ease(u/.22)
    if t>8.95: x=t-8.95;a-=2.0*math.exp(-x*3.6)*abs(math.sin(x*8.5))
    return a
for f in range(F(5.9),N+1): key(hinge,'rotation_euler',f,-math.radians(lidang((f-1)/FPS)),1)
key(hinge,'rotation_euler',1,0,1)

with D.libraries.load(os.path.join(SETS,'hearse_casket.blend')) as(a,b): b.objects=['PETAL_02']
pet=link(b.objects[0]);pet.hide_render=False;pet.scale=(1,1,.55)
PY=5.985
for t,x,z,ry,rz in((0,-1.285,1.092,0,.5),(6.45,-1.285,1.092,0,.5),(6.75,-1.262,1.096,.02,.62),(7.15,-1.224,1.0985,.10,.95),(7.8,-1.205,1.0985,.24,1.12),(8.6,-1.2005,1.098,.30,1.17),(15,-1.2,1.098,.31,1.18)):
    pet.location=(x,PY,z);pet.rotation_euler=(0,ry,rz);pet.keyframe_insert('location',frame=F(t));pet.keyframe_insert('rotation_euler',frame=F(t))
vis(pet,1,False);vis(pet,F(6.3),True)

setlid(1,('HEAD',));hinge.rotation_euler.y=-1.6;ad=hinge.animation_data.action;hinge.animation_data.action=None;hinge.rotation_euler.y=-1.6;upd()
prof=[(round(x,3),round(down(x,5.72)[0].z,4)) for x in [-1.205-.008*i for i in range(16)]];print('#rim profile y5.72',prof)
print('#pillow profile y5.62',[(round(x,3),round(down(x,5.62)[0].z,4)) for x in [-1.205-.012*i for i in range(14)]])
P=[]
for x,y in((-1.247,5.80),(-1.239,5.775),(-1.236,5.73),(-1.238,5.685),(-1.248,5.65),(-1.285,5.615),(-1.305,5.63),(-1.285,5.655),(-1.262,5.68),(-1.258,5.73),(-1.257,5.775)): q=down(x,y);P.append((x,y,q[0].z))
rosary(P,bead=.0036)

def thread(name,pts,rad,m,closed=False,parent=None):
    cu=D.curves.new(name,'CURVE');cu.dimensions='3D';cu.bevel_depth=rad;cu.bevel_resolution=2;sp=cu.splines.new('BEZIER');sp.bezier_points.add(len(pts)-1);sp.use_cyclic_u=closed;sp.resolution_u=8
    for b,p in zip(sp.bezier_points,pts): b.co=p;b.handle_left_type=b.handle_right_type='AUTO'
    cu.materials.append(m);o=link(D.objects.new(name,cu));o.parent=parent;return o
CORD=mat('cord',(.015,.013,.012),.8);thread('rosary_thread',[Vector(p)+Vector((0,0,.0036)) for p in P],.0005,CORD,True)

GL=Vector((-1.415,6.425,0));q,n,_=down(GL.x,GL.y);print('#glasses on',_.name,q)
gr_=D.objects.new('GLASSES',None);link(gr_);gr_.location=q+n*.0008;gr_.rotation_mode='QUATERNION';gr_.rotation_quaternion=Vector((0,0,1)).rotation_difference(n)@Quaternion((0,0,1),math.radians(33))
WIRE=mat('specs_wire',(.75,.56,.30),.22,1);TIP=mat('specs_tip',(.05,.018,.010),.25,coat=.6);GLASS=mat('glasses_lens',(1,1,1),.02,trans=1);GLASS.node_tree.nodes['Principled BSDF'].inputs['IOR'].default_value=1.45
def lens(cx,k=1):
    out=[]
    for i in range(28):
        a=2*math.pi*i/28;c_,s_=math.cos(a),math.sin(a);out.append(Vector((cx+.0245*k*math.copysign(abs(c_)**.82,c_),0,.0185+.0180*k*math.copysign(abs(s_)**.82,s_))))
    return out
for sx in(-1,1):
    thread('rim',lens(sx*.0335),.0010,WIRE,True,gr_)
    v=lens(sx*.0335,.985);V=[p+Vector((0,-.0007,0)) for p in v]+[p+Vector((0,.0007,0)) for p in v]+[Vector((sx*.0335,-.0022,.0185)),Vector((sx*.0335,-.0006,.0185))];m_=28
    Fs=[]
    for i in range(m_): j=(i+1)%m_;Fs+=[(i,j,56),(m_+j,m_+i,57),(j,i,m_+i,m_+j)]
    mesh('lens',V,Fs,GLASS,parent=gr_)
    y_=.0065 if sx<0 else .0100
    thread('hinge',[Vector((sx*.0575,0,.026)),Vector((sx*.0635,.001,.0262)),Vector((sx*.0645,.004,.0262)),Vector((sx*.061,y_,.026))],.0012,WIRE,parent=gr_)
    thread('temple',[Vector((sx*.061,y_,.026)),Vector((sx*.02,y_+.001,.0245)),Vector((-sx*.030,y_+.002,.021))],.0009,WIRE,parent=gr_)
    thread('temple_tip',[Vector((-sx*.026,y_+.0019,.0213)),Vector((-sx*.045,y_+.003,.019)),Vector((-sx*.058,y_+.004,.012)),Vector((-sx*.064,y_+.005,.0045))],.0019,TIP,parent=gr_)
thread('bridge',[Vector((-.0098,0,.024)),Vector((0,-.0012,.0275)),Vector((.0098,0,.024))],.0011,WIRE,parent=gr_)
upd();M_=gr_.matrix_world.copy();GLP=M_@Vector((0,0,.0185))
def lay(pts): return [down(x,y,skip=('rim','lens','hinge','temple','bridge','cord'))[0]+Vector((0,0,.0011)) for x,y in pts]
ea,eb=lay([(-1.352,6.336)])[0],lay([(-1.302,6.336)])[0]
ta=M_@Vector((.064,.0115,.006));tb=M_@Vector((-.064,.015,.006))
thread('cord',[ta]+lay([(ta.x+.03,ta.y+.012),(-1.325,6.43),(-1.318,6.38)])+[eb],.0010,CORD)
thread('cord',[tb]+lay([(tb.x+.01,tb.y+.03),(-1.42,6.50),(-1.372,6.475),(-1.350,6.39)])+[ea],.0010,CORD)
lp=D.objects.new('cord_swing',None);link(lp);mid=(ea+eb)/2;lp.location=mid
thread('cord',[ea-mid,Vector((ea.x-mid.x+.004,-.006,-.022)),Vector((-.012,-.007,-.066)),Vector((0,-.007,-.074)),Vector((.012,-.007,-.066)),Vector((eb.x-mid.x-.004,-.006,-.022)),eb-mid],.0010,CORD,parent=lp)
for f in range(1,N+1):
    t=(f-1)/FPS-8.0;lp.rotation_euler=(0,.30*math.exp(-max(0,t)*.33)*math.cos(t*2*math.pi/.62) if t>0 else 0,0);lp.keyframe_insert('rotation_euler',frame=f)
GO=[lp,gr_]+[o for o in D.objects if o.name.split('.')[0] in('rim','lens','hinge','temple','temple_tip','bridge','cord')]
for o in GO: vis(o,1,False);vis(o,F(7.6),True)
say('rosalie_papa',11.2,'爸爸，对不起，打扰你一下。','Papa, excuse me one minute.')

rd=random.Random(23);R_=[[] for _ in range(6)]
for i in range(3200):
    x=-1.2045-abs(rd.gauss(0,.013)) if rd.random()<.75 else rd.uniform(-1.262,-1.2025);y=6.33-abs(rd.gauss(0,.30)) if rd.random()<.6 else rd.uniform(5.45,6.33)
    q=down(x,y,1.3,skip=('rosary','ROSARY'))
    if q and q[0].z>1.07 and q[2].name.startswith(('CASKET','GASKET','LINING')): R_[rd.randrange(6)].append((q[0],q[1],min(.00055,.00013*math.exp(rd.gauss(.2,.5)))))
DUST=mat('powder_lie',(.86,.76,.68),.95)
for k,L_ in enumerate(R_):
    V=[];Fc=[]
    for q,n,s_ in L_:
        t1=n.orthogonal().normalized();t2=n.cross(t1);b=len(V);V+=[q+t1*s_*math.cos(a+rd.random()*.5)*rd.uniform(.7,1.2)+t2*s_*math.sin(a)*rd.uniform(.7,1.2) for a in(0,1.26,2.51,3.77,5.03)]+[q+n*s_*.8];Fc+=[(b+a,b+(a+1)%5,b+5) for a in range(5)]
    o=mesh('powder_lie',V,Fc,DUST);vis(o,1,False);vis(o,F(6.35+k*.42),True)
hinge.animation_data.action=ad
try: hinge.animation_data.action_slot=ad.slots[0]
except Exception as e: print('#slot',e)

import bmesh
rnd=random.Random(17);PM=mat('powder',(1,.90,.82),.95,emit=.04)
me=D.meshes.new('powder');bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=1,radius=1);bm.to_mesh(me);bm.free();me.materials.append(PM)
def grain(s,path,t0,grow):
    o=link(D.objects.new('grain',me),'POWDER');o.visible_shadow=False
    for t,v in((0,0),(t0,0),(t0+grow,s)):
        o.scale=(v,v,v*.7);o.keyframe_insert('scale',frame=F(t))
    t=t0
    while t<15.4: o.location=path(t-t0);o.keyframe_insert('location',frame=F(t));t+=.12 if t-t0<1.2 else .5
def out_path(p0,v0,tau,sink,ph,lift):
    def f(t):
        e=tau*(1-math.exp(-t/tau));w=min(1,t/1.5)
        return p0+v0*e+Vector((.014*w*math.sin(t*.9+ph)+.004*t,.016*w*math.sin(t*.7+ph*2)+.012*t,.010*w*math.sin(t*1.1+ph*3)-sink*t+lift*ease(t/2.2)))
    return f
for i in range(1300):
    y=rnd.uniform(5.55,6.33);late=rnd.random()
    t0=6.0+abs(y-6.2)*.22+(rnd.expovariate(6) if late<.7 else rnd.uniform(.5,1.6))
    v=Vector((rnd.uniform(.12,.75)*(1 if late<.7 else .4),rnd.gauss(0,.16),rnd.gauss(.06,.15)))
    grain(min(.0009,.00022*math.exp(rnd.gauss(.35,.5))),out_path(Vector((-1.206,y,1.0965)),v,rnd.uniform(.12,.4),rnd.uniform(.003,.016),rnd.uniform(0,6.28),rnd.uniform(0,.12)),t0,.05)
for i in range(420):
    x,y=rnd.uniform(-1.45,-1.02),rnd.uniform(5.5,6.45);z=1.12+rnd.random()**.8*.42;s=rnd.uniform(.012,.040);ph=rnd.uniform(0,6.28)
    def f(t,x=x,y=y,z=z,s=s,ph=ph): return Vector((x+.02*math.sin(t*.8+ph),y+.02*math.sin(t*.6+ph*2)+.008*t,z-s*t))
    grain(min(.0006,.0002*math.exp(rnd.gauss(.3,.4))),f,8.0+rnd.random()*4,.8)

hz=haze((-1.215,5.5,1.02),(-.98,6.4,1.24),1);t=hz.data.materials[0].node_tree;Nn,Lk=t.nodes.new,t.links.new
v=[n for n in t.nodes if n.type=='VOLUME_SCATTER'][0];v.inputs['Color'].default_value=(1,.93,.87,1);tc=Nn('ShaderNodeTexCoord')
mp=Nn('ShaderNodeMapping');Lk(tc.outputs['Object'],mp.inputs[0]);ln=Nn('ShaderNodeVectorMath');ln.operation='LENGTH';mp.inputs['Scale'].default_value=(1.9,1.9,2.0);Lk(mp.outputs[0],ln.inputs[0])
fo=Nn('ShaderNodeMapRange');fo.inputs[1].default_value=.95;fo.inputs[2].default_value=.15;Lk(ln.outputs['Value'],fo.inputs[0])
ns=Nn('ShaderNodeTexNoise');ns.noise_dimensions='4D';ns.inputs['Scale'].default_value=16;ns.inputs['Detail'].default_value=4;geo=Nn('ShaderNodeNewGeometry');mv=Nn('ShaderNodeMapping');Lk(geo.outputs['Position'],mv.inputs[0]);Lk(mv.outputs[0],ns.inputs['Vector'])
for s_,x_,w_ in((6,0,0),(6.6,-.12,.25),(8,-.17,.5),(15,-.24,1.1)):
    mv.inputs['Location'].default_value=(x_,0,-(s_-6)*.01);mv.inputs['Location'].keyframe_insert('default_value',frame=F(s_));ns.inputs['W'].default_value=w_;ns.inputs['W'].keyframe_insert('default_value',frame=F(s_))
nr=Nn('ShaderNodeMapRange');nr.inputs[1].default_value=.47;nr.inputs[2].default_value=.72;Lk(ns.outputs[0],nr.inputs[0])
m1=Nn('ShaderNodeMath');m1.operation='MULTIPLY';Lk(fo.outputs[0],m1.inputs[0]);Lk(nr.outputs[0],m1.inputs[1]);m2=Nn('ShaderNodeMath');m2.operation='MULTIPLY';Lk(m1.outputs[0],m2.inputs[0]);Lk(m2.outputs[0],v.inputs['Density'])
for s_,d_ in((5.97,0),(6.35,13),(7.4,7),(9.6,1.5),(11,.0)): m2.inputs[1].default_value=d_;m2.inputs[1].keyframe_insert('default_value',frame=F(s_))
vis(hz,1,False);vis(hz,F(5.97),True);vis(hz,F(11),False)

gl=grip_low(F(3));print('#grip rests at',[round(x,3) for x in gl])
g17=tuple(grip_low(F(1.7)));g3=tuple(grip_low(F(3)))
BE=(-1.250,5.715,1.096);SP=tuple(GLP)
camera([
 dict(t=0,   p=(-1.205,7.72,1.075),at=(-1.392,7.37,1.022),mm=43,f=8,focus=(-1.4,7.38,1.005)),
 dict(t=1.7, p=(-1.225,7.72,1.02),at=(-1.382,7.44,.982),mm=46,f=8,focus=g17),
 dict(t=3.0, p=(-1.245,7.665,.970),at=(-1.360,7.475,.940),mm=50,f=9,focus=tuple(Vector(g3)+Vector((0,.008,-.002)))),
 dict(t=4.2, p=(-1.095,7.42,1.110),at=(-1.222,7.17,1.090),mm=40,f=8,focus=(-1.205,7.20,1.092)),
 dict(t=5.1, p=(-1.078,6.90,1.120),at=(-1.208,6.61,1.094),mm=40,f=8,focus=(-1.205,6.65,1.092)),
 dict(t=6.1, p=(-1.075,6.46,1.114),at=(-1.212,6.20,1.096),mm=42,f=7,focus=(-1.205,6.22,1.095)),
 dict(t=7.4, p=(-1.055,6.10,1.118),at=(-1.222,5.965,1.100),mm=42,f=7,focus=(-1.212,5.985,1.099)),
 dict(t=8.9, p=(-1.045,5.72,1.150),at=(-1.240,5.80,1.098),mm=42,f=7,focus=(-1.240,5.785,1.097)),
 dict(t=10.4,p=(-1.035,5.38,1.158),at=(-1.262,5.88,1.128),mm=40,f=5,focus=BE),
 dict(t=11.5,p=(-1.035,5.30,1.160),at=(-1.280,5.92,1.146),mm=42,f=4,focus=SP),
 dict(t=12.8,p=(-1.042,5.32,1.158),at=(-1.280,5.92,1.142),mm=43,f=4,focus=SP),
 dict(t=13.8,p=(-1.052,5.365,1.154),at=(-1.274,5.89,1.130),mm=44,f=6.3,focus=BE),
 dict(t=15,  p=(-1.062,5.41,1.150),at=(-1.270,5.87,1.120),mm=45,f=7,focus=BE)],hand=.6,seed=3)
look.wear(.55,skip=('velvet','powder','petal','rosary','haze','specs','cord','drop'))
T.finish(sc().camera)
T.finish(sc().camera)
