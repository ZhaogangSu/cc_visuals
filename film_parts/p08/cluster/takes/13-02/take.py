
import bpy,bmesh,sys,os,math,random,numpy as np
HERE=os.path.dirname(os.path.abspath(__file__));ROOT=os.path.abspath(os.path.join(HERE,'..','..'));sys.path[:0]=[os.path.join(ROOT,'lib','props'),os.path.join(ROOT,'lib'),HERE]
import s12kit as K, text3d as T, s13kit as X, dress13 as DR, teaware as TW, tea
from mathutils import Vector,Matrix,Quaternion
D=bpy.data;N=300;S=K.start(N);R=random.Random(1302);TOP=.7355;G=9.81/900
HIT=145;CUT=160
X.state(spilled=False);bpy.context.view_layer.update()
TW.dress();bpy.context.view_layer.update();was=set(D.objects)
D.objects['账本2'].location.x+=.20;bpy.context.view_layer.update()
DR.table(avoid=[(.02,9.90,.085),(.03,9.80,.075),(.09,10.02,.10),(.10,10.24,.17),(.27,10.22,.17),(.32,9.96,.07),(.42,9.98,.14),(.55,9.94,.055),(-.27,9.93,.045),(.15,10.15,.09),(-.09,10.3,.08)])
LOOSE=[o for o in D.objects if o not in was and o.parent is None and not o.name.startswith(('碎屑','杯底印'))]
for o in D.objects:
    if o.name.startswith('收据') and .6<o.location.x<.75:o.location.x+=.07
TUBE,RIG=DR.tube((1.42,11.05,1.50),rz=-.65,power=50);DR.warm()
L1,L2=(RIG.location.copy(),-.65),(Vector((.80,10.70,RIG.location.z)),-.72)

SH=dict(shake=.35,seed=1302)
cam=K.camera(N,[
 (1,  (.870,9.400,.880),(.512,9.965,.768),88),
 (50, (.835,9.385,.876),(.480,9.975,.766),88),
 (100,(.770,9.360,.868),(.420,10.01,.768),82),
 (138,(.722,9.338,.862),(.372,10.08,.776),72),
 (147,(.712,9.326,.861),(.366,10.08,.794),62),
 (154,(.702,9.318,.864),(.355,10.08,.794),61),
 (CUT+8,(.690,9.312,.868),(.345,10.08,.790),61)],**SH)
cam2=K.camera(N,[
 (CUT,(.520,9.330,.884),(.120,9.990,.738),84),
 (204,(.550,9.256,.906),(.092,9.930,.737),76),
 (245,(.455,9.212,.915),(.050,9.845,.735),80),
 (300,(.372,9.165,.898),(.030,9.790,.726),82)],**SH)
for a,b in((cam,cam2),(cam.data,cam2.data)):
    B={(c.data_path,c.array_index):c for c in K.curves(b)}
    for c in K.curves(a):
        for k in c.keyframe_points:
            if k.co.x>=CUT:k.co.y=B[c.data_path,c.array_index].evaluate(k.co.x)
        c.update()
S.camera=cam;D.objects.remove(cam2)
T.shake_camera(cam,HIT,.012,14,7)
def hardcut(o):
    for c in K.curves(o):
        a,b=c.evaluate(CUT-1),c.evaluate(CUT)
        for f,v,i in((CUT-1,a,'CONSTANT'),(CUT-.5,b,'LINEAR'),(CUT,b,None)):
            k=c.keyframe_points.insert(f,v)
            if i:k.interpolation=i
        c.update()
FOCUS=[(1,(.55,9.925,.766)),(34,(.55,9.925,.766)),(66,(.42,9.955,.758)),(140,(.42,9.955,.758)),(150,(.30,10.10,.760)),(CUT-1,(.36,9.99,.765)),(CUT,(.12,9.995,.737)),(196,(.09,9.945,.737)),(215,(.05,9.905,.737)),(250,(.035,9.82,.736)),(N,(.030,9.772,.735))]
def rk(o,f,loc=None,rot=None):
    if loc is not None:o.location=loc;o.keyframe_insert('location',frame=f)
    if rot is not None:o.rotation_euler=rot;o.keyframe_insert('rotation_euler',frame=f)
T.speak('他','然后呢？',start=20,dur=38,light=False);T.speak('他','您外甥怎么办？',start=68,dur=54,light=False);T.speak('翁老板','我接他回家！我送他回福建长乐！',start=HIT+3,dur=101,width=18,light=False)

F=tea.field();WE=tea.end_front(F)

FRONT=[(CUT,.300),(HIT+38,.355),(HIT+54,.384),(HIT+72,.414),(HIT+92,.449),(HIT+110,WE-.034),(HIT+124,WE-.012),(HIT+134,WE-.002),(N,WE)]
f_=np.arange(1,N+1);v_=K._spline([a for a,_ in FRONT],[[b] for _,b in FRONT],np.maximum(f_,CUT).astype(float))[:,0]
v_=np.where(f_<CUT,np.interp(f_,(HIT+7,CUT),(-.03,.05)),v_);t_=(f_-HIT)/30;v_=v_+np.where(t_>.5,(.0032*np.sin(t_*5.1)*np.exp(-t_*.25)+.0016*np.sin(t_*11.7+1))*np.clip((t_-.5)*2,0,1)*np.clip((N-f_)/20,0,1),0)
W,F=tea.build([(int(f),float(v)) for f,v in zip(f_,v_) if f>=HIT-1],gain=[(HIT,2.1),(CUT,1.6),(HIT+30,1.3),(HIT+80,1.08),(N,1)],speed=[(HIT,.6),(CUT,.6),(HIT+90,.52),(N,.42)])
hardcut(W.modifiers['水'].node_group)
K.vis(W,[(1,False),(HIT+6,True)])
def FR(f):return float(v_[min(N,max(1,int(f)))-1])

C=D.collections['茶泼了_13场砸桌后'];C.hide_render=C.hide_viewport=False
for o in C.objects:
    if o.name.startswith(('茶水','桌沿水滴','湿纸巾')):o.hide_render=o.hide_viewport=True
bpy.context.view_layer.update()
M0=D.objects['盖碗'].matrix_world.copy();X.hide('盖碗','盖碗_盖')
def path(o,frames,fn):
    o.rotation_mode='QUATERNION';pq=None
    for f in frames:
        p,q=fn(f)
        if pq and q.dot(pq)<0:q.negate()
        pq=q.copy();o.location=p;o.rotation_quaternion=q;o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_quaternion',frame=f)
    K.interp(o)
def toss(o,A,B,f0,vz,ax,turns,bounce=.32,wob=.0,rad=.04,wt=9.,n=70,hz=5.,near=.86):
    """render script"""
    pa,qa=A.to_translation(),A.to_quaternion();pb,qb=B.to_translation(),B.to_quaternion()
    if qa.dot(qb)<0:qb.negate()
    g=G;v=vz/30;T1=(v+math.sqrt(max(0,v*v+2*g*(pa.z-pb.z))))/g;v2=(g*T1-v)*bounce;T2=2*v2/g;v3=v2*bounce;T3=2*v3/g;pm=pa.lerp(pb,near);pn=pa.lerp(pb,(near+1)/2+.02)
    def fn(f):
        t=f-f0
        if t<=0:return pa.copy(),qa.copy()
        w=Quaternion()
        if t<T1:u=t/T1;p=pa.lerp(pm,u);p.z=pa.z+v*t-.5*g*t*t;q=Quaternion(ax,-2*math.pi*turns*(1-u))@qa.slerp(qb,u)
        else:
            q=qb.copy();s=t-T1
            if s<T2:p=pm.lerp(pn,s/T2);p.z=pb.z+v2*s-.5*g*s*s
            elif s<T2+T3:s2=s-T2;p=pn.lerp(pb,s2/T3);p.z=pb.z+v3*s2-.5*g*s2*s2
            else:p=pb.copy()
            a=wob*math.exp(-s/wt)*min(1,s/2);ph=2*math.pi*hz*s/30*(1+s/40);w=Quaternion((math.cos(ph),math.sin(ph),0),a);p.z+=rad*math.sin(a)*.9
        return p,w@q
    path(o,[1]+list(range(f0,f0+n)),fn)
Lo,Bo,To=D.objects['盖碗盖_扣着'],D.objects['盖碗_歪'],D.objects['盖碗托_泼'];B_L,B_B,B_T=[o.matrix_world.copy() for o in(Lo,Bo,To)]
toss(Lo,M0@Matrix.Translation((.0006,0,TW.LID)),B_L,HIT+1,1.08,Vector((.92,.30,.1)).normalized(),0,bounce=.26,wob=.34,rad=.050,wt=11,n=100,hz=4.6,near=1.06)
toss(Bo,M0,B_B,HIT+1,.60,Vector((.9,-.4,0)).normalized(),0,bounce=.34,wob=.07,rad=.030,wt=9,n=80,hz=4.)
toss(To,M0,B_T,HIT+1,.46,Vector((1,0,0)),0,bounce=.4,wob=.07,rad=.03,wt=7,n=60,hz=7.)

def rattle(n,off,vz,tilt,seed,wt=8.,hz=7.,rad=.02):
    o=D.objects[n];B=o.matrix_world.copy();A=B.copy();A.translation+=Vector((*off,0));toss(o,A,B,HIT+1,vz,Vector((1,0,0)),0,bounce=.45,wob=tilt,rad=rad,wt=wt,n=60,hz=hz)
rattle('茶杯_客1',(-.004,.012),.50,.13,1);rattle('茶杯_客2',(.013,.006),.56,.17,2,wt=11)
rattle('茶杯3',(.004,.006),.48,.16,3);rattle('茶杯4',(-.005,.003),.55,.15,4,hz=8);rattle('茶杯5',(.003,-.006),.42,.12,5);rattle('公道杯',(-.004,.002),.40,.05,6,rad=.042)
rattle('佟瑶的手机',(.003,.007),.33,.025,7,wt=4,hz=9);rattle('翁老板的手机',(-.003,.005),.36,.025,8,wt=4,hz=9);rattle('烟灰缸',(.002,.006),.35,.03,9,wt=5);rattle('茶叶罐',(.0,.004),.34,.05,10);rattle('茶盘',(0,.002),.2,.006,11,wt=4);rattle('电水壶',(0,.002),.22,.012,12,wt=6)

gun=DR.pistol((.42,9.98),.9);ga=np.array((.42,9.98));gb=np.array((.40,9.96));gv=.46/30;gT=2*gv/G;rk(gun,1,(*ga,.7352),(0,0,.9))
bpy.context.view_layer.update();gI=gun.matrix_world.inverted();gV=np.array([(gI@o.matrix_world@v.co)[:] for o in gun.children_recursive if o.type=='MESH' for v in o.data.vertices])
def lift(a,b):
    return -float((gV@np.array(Matrix.Rotation(b,3,'Y')@Matrix.Rotation(a,3,'X')).T)[:,2].min())
g00=lift(0,0)
for f in range(HIT,HIT+46):
    t=f-HIT-1
    if t<=0:rk(gun,f,(*ga,.7352),(0,0,.9));continue
    u=min(1,t/gT);q=1-math.exp(-max(0,t-gT)/5.5);s=.40*u+.60*q;s=min(1,s) if t<40 else 1
    p=ga+(gb-ga)*s;w=max(0,t-gT);z=gv*t-.5*G*t*t if t<gT else 0;v2=gv*.36;T2=2*v2/G
    if 0<=w<T2 and t>=gT:z=v2*w-.5*G*w*w

    a=.14*math.sin(math.pi*u)*(t<gT)+.055*math.exp(-w/6)*(t>=gT)*abs(math.sin(w*.75));b=.05*math.sin(math.pi*u)*(t<gT)+.03*math.exp(-w/5)*(t>=gT)*math.cos(w*2.1)
    rk(gun,f,(*p,.7352+.35*max(0,z)+lift(a,b)-g00),(a,b,.9+1.40*s))
rk(gun,HIT+46,(*gb,.7352),(0,0,2.30));K.interp(gun)

TW.ripple(1,only=['茶杯_客2','茶杯_客1'],kind='hum',until=66,hz=21,amp=.00030);TW.ripple(HIT,kind='knock',amp=.0022,slosh=(.6,1.))

DM=tea.material(const=.0005)
bm=bmesh.new();bmesh.ops.create_uvsphere(bm,u_segments=16,v_segments=10,radius=1);dm=D.meshes.new('水珠');bm.to_mesh(dm);bm.free();dm.polygons.foreach_set('use_smooth',[True]*len(dm.polygons));dm.materials.append(DM)
def tk(o,f,P,sc,Q):
    o.location=P;o.scale=sc;o.rotation_quaternion=Q;[o.keyframe_insert(q,frame=f) for q in('location','scale','rotation_quaternion')]
def drop(p,v,r,f0,stay=True,fly=True):
    """render script"""
    o=D.objects.new('水珠',dm);S.collection.objects.link(o);o.rotation_mode='QUATERNION';p=Vector(p);v=Vector(v)/30;t=0
    while t<60:
        P=p+v*t;P.z-=.5*G*t*t;V=v-Vector((0,0,G*t));on=-.87<P.x<1.17 and 9.744<P.y<10.66
        if (t>0 and P.z<TOP+r*.3 and on) or P.z<.35:break
        if not fly:t+=1;continue
        L=min(2.0,1+V.length*30*.35);tk(o,f0+t,P,(r/math.sqrt(L),r/math.sqrt(L),r*L),V.to_track_quat('Z','Y'));t+=1
    f=f0+t if fly else CUT;wet=on and F.at(F.E,P.x,P.y)>-.002 and F.at(F.S,P.x,P.y)<FR(f+14);I=Quaternion()
    if not fly:
        if P.z<.5 or wet:D.objects.remove(o);return
        el=1+min(1.4,math.hypot(v.x,v.y)*30*.8)*R.uniform(.3,1);tk(o,CUT,(P.x,P.y,TOP),(r*1.5*math.sqrt(el),r*1.5/math.sqrt(el),min(.0016,r*.55)),Quaternion((0,0,1),math.atan2(v.y,v.x)+R.gauss(0,.12)))
    if P.z<.5 or wet or not stay:tk(o,f,(P.x,P.y,P.z),(r*1.6,r*1.6,1e-5),I);K.vis(o,[(1,False),(f0,True),(f+1,False)])
    else:
        K.vis(o,[(1,False),(f0,True)])
        for d,a,z in((0,1.9,.12),(2,1.35,.55),(4,1.55,.34),(8,1.5,.40)):tk(o,f+d,(P.x,P.y,TOP),(r*a*(1.2 if d==0 else 1),r*a,r*z),I)
    K.interp(o)
b0=Vector((.17,10.355,.800));U=R.uniform
RAY=[(R.gauss(-math.pi/2,.85),U(.55,1.25),U(.8,2.0)) for _ in range(8)]
for i in range(120):
    a,s,z=RAY[int(8*R.random()**1.6)];a+=R.gauss(0,.10);s*=R.uniform(.72,1.22);q=min(.0062,.0004*math.exp(R.expovariate(1.25)));drop(b0+Vector((U(-.03,.03),U(-.03,.02),.01)),(s*math.cos(a),s*math.sin(a),z*R.uniform(.85,1.15)),q,HIT+1,fly=False)
for i in range(46):
    a=R.gauss(-1.5,.8);q=U(.05,.12);s=U(.5,1.5);drop((.17+q*math.cos(a),10.30+q*math.sin(a),TOP+.004),(s*math.cos(a),s*math.sin(a),U(.35,1.1)),min(.0045,.0004*math.exp(R.expovariate(1.4))),HIT+6,fly=False)
for n,cx,cy in(('茶杯_客1',-.27,9.93),('茶杯_客2',.55,9.94),('茶杯3',.36,10.26),('茶杯4',.42,10.30)):
    for i in range(2):a=U(0,6.28);drop((cx+.012*math.cos(a),cy+.012*math.sin(a),TOP+(.034 if '客' in n else .069)),(.32*math.cos(a),.32*math.sin(a),U(.5,1.0)),R.choice((.0010,.0013,.0016)),HIT+1+R.randint(0,1))

gy_,gx_=np.gradient(F.S,F.h)
def trace(x,y):
    P=[(float(F.at(F.S,x,y)),x,y)]
    for _ in range(400):
        g=Vector((float(F.at(gx_,x,y)),float(F.at(gy_,x,y))))
        if g.length<1e-6 or math.hypot(x-tea.SRC[0],y-tea.SRC[1])<.02:break
        g.normalize();x-=g.x*.003;y-=g.y*.003;s=float(F.at(F.S,x,y))
        if s<P[-1][0]:P.append((s,x,y))
    return np.array(P[::-1])
def mid(o):return sum((o.matrix_world@q.co for q in o.data.vertices),Vector())/len(o.data.vertices)
groups={}
for o in C.objects:
    if o.name.startswith('茉莉瓣'):groups.setdefault('M%d'%(int(o.name.split('.')[1])//5 if '.' in o.name else 0),[]).append(o)
    elif o.name.startswith('茶叶'):groups[o.name]=[o]
for i,(x,y) in enumerate(((.012,9.812),(.020,9.846),(-.018,9.885),(.030,9.905),(.075,9.985),(.318,9.935))):
    s=D.objects['茉莉瓣.0%02d'%(3*i+1)];o=s.copy();o.name='跟水的瓣%d'%i;C.objects.link(o);o.matrix_world=Matrix.Translation(Vector((x,y,.7392))-mid(s))@s.matrix_world;groups['X%d'%i]=[o]
bpy.context.view_layer.update()
for g,(k,os_) in enumerate(sorted(groups.items())):
    c=sum((mid(o) for o in os_),Vector())/len(os_);P=trace(c.x,c.y);sf=P[-1,0];rr=random.Random(g);k0=rr.uniform(.72,.96) if k[0]!='X' else .955;spin=rr.uniform(-2.6,2.6);ms=[o.matrix_world.copy() for o in os_]
    for f in [CUT-1]+list(range(CUT,N+1,2)):
        s=min(sf,max(0,(FR(max(f,CUT))-.006)*k0));u=min(1,s/max(sf,1e-3));x=float(np.interp(s,P[:,0],P[:,1]));y=float(np.interp(s,P[:,0],P[:,2]));t=max(0,(f-HIT)/30)
        z=.0012*max(0,1-t/3)+.0005*math.sin(t*6+g)*math.exp(-t*.5)
        Q=Matrix.Translation((x,y,z))@Matrix.Rotation(spin*(1-u)+.02*math.sin(t*2.3+g),4,'Z')@Matrix.Translation((-c.x,-c.y,0))
        for o,m in zip(os_,ms):
            o.rotation_mode='QUATERNION';l,q,_=(Q@m).decompose()
            if o.animation_data and q.dot(o.rotation_quaternion)<0:q.negate()
            o.location=l;o.rotation_quaternion=q;o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_quaternion',frame=f)
    for o in os_:K.interp(o);K.vis(o,[(1,False),(CUT,True)])

EX=tea.DRIP;zs=[.7345,.733,.730,.720,.705,.690,.672,.656];y0,ys=tea.edge(EX,zs);OV=HIT+118
cu=D.curves.new('桌沿水线','CURVE');cu.dimensions='3D';cu.bevel_depth=.0030;cu.bevel_resolution=4;cu.use_fill_caps=True;sp=cu.splines.new('POLY')
pts=[(EX,y0+.016,.7352,.7),(EX,y0+.008,.7356,1.25),(EX,y0+.002,.7354,1.5)]+[(EX+.0016*math.sin(i*1.3),y+.0004,z,r) for i,(y,z,r) in enumerate(zip(ys,zs,(1.45,1.35,1.15,.95,.8,.75,.85,1.15)))]
sp.points.add(len(pts)-1)
for q,(x,y,z,r) in zip(sp.points,pts):q.co=(x,y,z,1);q.radius=r
cu.materials.append(DM);ro=D.objects.new('桌沿水线',cu);S.collection.objects.link(ro)
for f,v in((1,0),(OV,.10),(OV+5,.22),(OV+9,.42),(OV+15,.78),(OV+20,1)):cu.bevel_factor_end=v;cu.keyframe_insert('bevel_factor_end',frame=f)
K.vis(ro,[(1,False),(OV,True)]);bx=pts[-1][0]
def drip(f,n):
    o=D.objects.new('桌沿的滴',dm);S.collection.objects.link(o);p=Vector((bx,ys[-1]+.0015,.6545))
    for k,s in((0,.0012),(int(n*.6),.0032),(n,.0040)):rk(o,f+k,p-Vector((0,0,s*.7)));o.scale=(s,s,s*1.18);o.keyframe_insert('scale',frame=f+k)
    for k in range(1,12):rk(o,f+n+k,p-Vector((0,0,.0028+.5*G*k*k)))
    K.interp(o);K.vis(o,[(1,False),(f,True),(f+n+11,False)])
drip(OV+18,7);drip(OV+27,8)

for i,(n,x,y,z,r,d) in enumerate((('a',-.268,9.935,TOP+.034,.021,5),('b',.55,9.94,TOP+.034,.022,7),('d',.38,10.30,TOP+.068,.030,6))):K.steam('热气_'+n,(x,y,z),h=.15,r=r,density=d,speed=.10,frames=N,seed=i*3.,amount=[(1,1),(HIT,1),(HIT+4,.25),(HIT+40,.8),(N,.7)])
K.steam('热气_盖碗',(.205,10.36,TOP+.075),h=.19,r=.030,density=8,speed=.11,frames=N,seed=11.,amount=[(1,1),(HIT,1),(HIT+3,0),(N,0)])
K.steam('热气_泼',(.13,10.22,TOP+.006),h=.20,r=.13,density=2.6,speed=.10,frames=N,seed=21.,amount=[(1,0),(CUT-1,0),(CUT,1.4),(HIT+60,.9),(N,.35)])

W0=2*math.pi*math.sqrt(9.81/.76)/(2*math.pi)
r0=RIG.rotation_euler.copy();e0=TUBE.data.energy;GL=D.materials['灯管亮着'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'];g0=GL.default_value;nr=K.noise(N,77,9)
for f in range(1,N+1):
    t=max(0,(f-HIT)/30);k=min(1,t*14);d=math.exp(-t*.16)
    a=math.radians(.25)*math.sin(.9*f/30)*(1-k)+k*d*math.radians(5.2)*math.sin(W0*t);b=k*d*math.radians(2.6)*math.sin(W0*1.07*t+.4);c=k*math.exp(-t*.3)*math.radians(4.)*math.sin(2*math.pi*.83*t)
    j=k*math.exp(-t*5)*math.radians(1.1)*math.sin(2*math.pi*7*t)
    lp,lz=L1 if f<CUT else L2;rk(RIG,f,lp,(r0.x+a+j,r0.y+b,lz+c))
    h=1+.012*nr[f-1];h*={1:.90,2:.38,3:1.06,4:.70,5:1.05,6:.96,11:.55,12:1.04}.get(f-HIT,1)
    TUBE.data.energy=e0*h;TUBE.data.keyframe_insert('energy',frame=f);GL.default_value=g0*h;GL.keyframe_insert('default_value',frame=f)
K.interp(RIG);hardcut(RIG);K.interp(TUBE.data);K.interp(D.materials['灯管亮着'].node_tree)

for n_,o in enumerate(LOOSE):
    q=random.Random(1000+n_);pap=o.name.startswith(('旧票','收据'));hv=(q.uniform(.12,.22) if pap or o.name.startswith('旧钞捆') else q.uniform(.22,.48))/30;l,e=o.location.copy(),o.rotation_euler.copy();T1=2*hv/G;v2=hv*.4;T2=2*v2/G;dx=Vector((q.gauss(0,.003),q.gauss(0,.003),0));dz=q.gauss(0,.12);tx,ty=q.gauss(0,.10),q.gauss(0,.10);o.rotation_mode='XYZ'
    for f in [1]+list(range(HIT,HIT+14)):
        t=max(0,f-HIT-.6);u=min(1,t/(T1+T2));z=hv*t-.5*G*t*t if t<T1 else max(0,v2*(t-T1)-.5*G*(t-T1)**2);y=math.sin(math.pi*min(1,t/T1))*(0 if pap else 1)
        rk(o,f,l-dx*(1-u)+Vector((0,0,max(0,z)+abs(y)*.004)),(e.x+tx*y,e.y+ty*y,e.z-dz*(1-u)))
    K.interp(o)

def only_on(n,loc,to,e,w,h,col,obs):
    l=D.lights.new(n,'AREA');l.shape='RECTANGLE';l.size=w;l.size_y=h;l.energy=e;l.color=col;o=D.objects.new(n,l);S.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','X').to_euler();o.visible_camera=False
    c=D.collections.new(n);[c.objects.link(q) for q in obs if q.type=='MESH'];o.light_linking.receiver_collection=c;return o
GUN=list(gun.children_recursive);C2=[D.objects['茶杯_客2']]+list(D.objects['茶杯_客2'].children_recursive)
def water_on(n,loc,to,e,w,h,col):
    l=D.lights.new(n,'AREA');l.shape='RECTANGLE';l.size=w;l.size_y=h;l.energy=e;l.color=col;o=D.objects.new(n,l);S.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler();o.visible_camera=False
    c=D.collections.new(n);[c.objects.link(q) for q in D.objects if q.name.startswith(('茶水_活','水珠','桌沿水线','桌沿的滴'))];o.light_linking.receiver_collection=c;o.light_linking.blocker_collection=c;return o
water_on('水边光',(.05,11.02,1.62),(.05,9.85,.736),18,1.2,.03,(.86,1,.90));water_on('水面倒影',(-.58,10.97,.985),(.06,9.93,.736),1.0,1.3,.25,(.94,1,.86))
only_on('枪边光',(.47,10.10,1.55),(.41,9.97,.75),2.6,.60,.05,(.86,.95,.93),GUN);only_on('枪背光',(1.05,10.95,1.12),(.40,9.98,.755),2.2,.5,.04,(.86,.95,.93),GUN);only_on('杯边光',(.80,10.75,1.20),(.55,9.94,.76),2.4,.40,.05,(.86,.95,.93),C2);only_on('近杯补光',(.95,9.55,1.35),(.55,9.94,.76),.8,.30,.30,(1,.93,.84),C2)
WM=W.modifiers['水'];WM.show_viewport=False
DR.finish(cam,FOCUS,N,keys=['水边光','水面倒影','枪边光','枪背光','杯边光','近杯补光']);hardcut(cam);import look
for f in(CUT-1,CUT):
    S.frame_set(f);look.camera(cam,focus=FOCUS);[cam.data.dof.keyframe_insert(q,frame=f) for q in('focus_distance','aperture_fstop')]
K.interp(cam.data);hardcut(cam.data)
S.frame_set(1);WM.show_viewport=True;T.finish(cam)
