"""render script"""
import sys,os,bpy,bmesh,math,random
HERE=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[os.path.dirname(HERE),os.path.join(HERE,'..','..','lib')]
import look,s15kit as K,text3d as T,s15_look as LOOK,s15_dress as DR,s15_props as PR,s15_roses as RO,s15_yukonx as YX,s15_hearsex as HX
from mathutils import Vector,Matrix,Euler,noise
N=357;S=K.start(N);D=bpy.data;rad=math.radians;V=1.016667
link=lambda o:(S.collection.objects.link(o),o)[1]
ease=K.ease;lerp=lambda a,b,t:a+(b-a)*t
def ramp(f,a,b):return ease((f-a)/(b-a))
H=lambda f:250-V*(f-1)

def keys(o,chan,f0=0,interp=1):
    """render script"""
    ad=o.animation_data or o.animation_data_create();a=ad.action
    if not a:
        a=D.actions.new(o.name);ad.action=a;sl=a.slots.new(o.id_type,o.name);ad.action_slot=sl;a.layers.new('L').strips.new(type='KEYFRAME')
    b=a.layers[0].strips[0].channelbag(ad.action_slot,ensure=True)
    for (p,i),v in chan.items():
        old=b.fcurves.find(p,index=i)
        if old:b.fcurves.remove(old)
        fc=b.fcurves.new(p,index=i);n=len(v);fc.keyframe_points.add(n);co=[0]*(2*n);co[0::2]=[float(f0+k) for k in range(n)];co[1::2]=v
        fc.keyframe_points.foreach_set('co',co);fc.keyframe_points.foreach_set('interpolation',[interp]*n);fc.update()
def xform(o,rows,f0=0):
    """render script"""
    ch={}
    for i in range(3):
        ch['location',i]=[r[0][i] for r in rows];ch['rotation_euler',i]=[r[1][i] for r in rows];ch['scale',i]=[r[2] for r in rows]
    keys(o,ch,f0)
def seen(o,a,b):K.show([o],a,b)

def fly(p0,v0,rnd,q0,sc,n,drag=.35,spin=9,floor=.06,slide=.72):
    """render script"""
    p=p0.copy();v=v0.copy();sp=Vector([rnd.uniform(-spin,spin) for _ in range(3)]);ang=Vector(q0);rows=[];dt=1/30
    for k in range(n):
        rows.append((p.copy(),tuple(ang),sc));v*=1-drag*dt;v.z-=9.81*dt;p+=v*dt;ang+=sp*dt
        if p.z<floor and v.z<0:p.z=floor;v.z*=-.33;v.x*=.6;v.y*=slide;sp*=slide
    return rows

hr=K.hearse();yk=K.yukon();yx=YX.apply(yk);hx_=HX.swap(hr,salt=.85,wet=.3,wear=.6,frost=.3);dist=lambda f:V*f
HX=[(0,-1.7),(34,-2.9),(74,-.3),(114,-2.9),(154,-.7),(194,-2.9),(232,-.8),(268,-2.9),(362,-2.9)]
hx=lambda f:K.smooth(HX,f)
def yaw(f):
    return 1.9*math.degrees(math.atan((hx(f+4)-hx(f+2))/2/V))+2.4*math.sin(f/7.4)+1.0*math.sin(f/3.3+1)
def hpose(f):
    a=(hx(f+2)-2*hx(f)+hx(f-2))*30;return Vector((hx(f),H(f),.004*math.sin(f*1.3))),(.22*math.sin(f*.53),max(-4.5,min(4.5,a*.9))+.5*math.sin(f/5.1),yaw(f))
def M_(l,r):return Matrix.Translation(l)@Euler([rad(a) for a in r]).to_matrix().to_4x4()
hM=lambda f:M_(*hpose(f))
K.path(hr,N,hpose)
GAP=62.;HIT1=306;HIT2=326;front=lambda f:H(f)+GAP-2.9
CART=Vector((1.45,front(HIT1),0));BAR=Vector((.95,front(HIT2),0))
nod=lambda f:sum(a*math.exp(-(f-h)/7)*math.cos((f-h)/3.2) for h,a in((HIT1,1.0),(HIT2,1.6)) if f>=h)
def ypose(f):return Vector((.6+.10*math.sin(f/29.),H(f)+GAP,.003*math.sin(f*1.4))),(.25*math.sin(f*.7)+nod(f),.4*math.sin(f/23.),.35*math.sin(f/29.+1.5))
K.path(yk,N,ypose)
K.wheels(hr,N,dist);K.wheels(yk,N,dist,.41)
dr=K.obj('DOOR_REAR')
z0=dr.rotation_euler.z;keys(dr,{('rotation_euler',2):[z0-rad(max(.6,5+2.2*math.sin(f/7.4+2.6)+1.8*math.sin(f*1.7)+1.0*math.sin(f*2.9))) for f in range(0,N+2)]})

LIT=284
beam=lambda f:0 if f<LIT else (.8 if f<LIT+2 else .12 if f<LIT+5 else min(1,.45+(f-LIT-5)/12))
done=set()
for o in yk.children_recursive:
    if o.type=='LIGHT' and '近光' in o.name and o.data.name not in done:
        done.add(o.data.name);o.data['beam']=1

DROP=256;TAU=54.
def cy(f):
    return K.smooth(CY,f)+H(f) if f<=DROP else H(DROP)+9-V*TAU*(1-math.exp(-(f-DROP)/TAU))
CY=[(1,5.4),(22,8.4),(46,12.4),(61,12.4),(83,11.8),(97,12.2),(122,11.8),(150,11.2),(190,11.6),(225,10.4),(240,9.2),(249,9.0),(DROP,9.0)]
CP=[(1,.75,.40),(22,.35,.32),(38,-3.0,.36),(46,-4.2,1.3),(51,-5.2,2.05),(61,-8.0,2.5),(72,-8.4,2.45),(83,-8.1,2.35),(97,-5.4,1.35),(116,-2.6,.55),(150,-1.3,.40),(188,.5,.36),(225,-.7,.38),(256,-.45,.42),(285,-.35,.40),(362,-.25,.34)]
CX=[(a,(b,c)) for a,b,c in CP]
def cpos(f):
    p=K.smooth([(a,Vector((b,c,0))) for a,(b,c) in CX],f);return Vector((p.x,cy(f),p.y))

RF=244
def rosep(f):
    t=(f-RF)/30;p0=hM(RF)@Vector((-.2,3.80,.92));z=max(.055,p0.z+.7*t-4.9*t*t)
    if z<=.056:tb=t-.51;z=max(.055,.055+1.5*tb-4.9*tb*tb) if tb>0 else .055
    return Vector((lerp(p0.x,.32,1-math.exp(-t/.5)),p0.y-V*47*(1-math.exp(-(f-RF)/47)),z))
TP=[(1,-1.05,-2.15,.42),(20,-1.6,-3.0,.62),(40,-2.6,-2.5,.8),(60,-1.0,-1.6,1.0),(76,.2,-.6,.95),(92,-1.0,-1.5,.95),(108,-2.4,-3.0,.85),(130,-2.0,-3.4,.75),(160,-1.4,-3.4,.75),(195,-2.8,-3.4,.75),(214,-1.0,-3.4,.75),(236,-1.5,-3.4,.75),(250,-2.2,-3.6,.72)]
TX=[(a,(b,-c,d)) for a,b,c,d in TP]
def ctgt(f):
    p=K.smooth(TX,f);a=Vector((.72*hx(f-3)-.45+.65*(1-ramp(f,1,24)),H(f)+p.y,p.z));b=rosep(f)+Vector((0,0,.12));c=Vector((.45,front(f)+.5,.95));return a,b,c
def look_at(f):
    a,b,c=ctgt(f);p=cpos(f);g=min(f,262);b=p+(rosep(g)+Vector((0,0,.12))-cpos(g));g=min(f,338);c=p+(ctgt(g)[2]-cpos(g))
    def ang(q):d=q-p;return math.atan2(d.x,-d.y),math.atan2(d.z,math.hypot(d.x,d.y))
    A,B,C=ang(a),ang(b),ang(c);B=(B[0]%(2*math.pi) if f>=262 else B[0],B[1]);C=(C[0]%(2*math.pi),C[1]);u=ramp(f,246,258);w=ramp(f,259,287)
    y=lerp(lerp(A[0],B[0],u),C[0],w);e=lerp(lerp(A[1],B[1],u),C[1],w)-.012;return p+10*Vector((math.sin(y)*math.cos(e),-math.cos(y)*math.cos(e),math.sin(e)))
MM=[(1,50),(40,50),(61,55),(97,55),(150,65),(246,65),(262,50),(276,55),(296,85),(330,85),(362,70)]
foc=lambda f:(lambda p,a,b,c:lerp(lerp((a-p).length,max(1.6,(b-p).length),ramp(f,246,254)),(c-p).length,ramp(f,263,280)))(cpos(f),*ctgt(f))
jolt=lambda f:.02*math.exp(-(f-HIT2)/8)*(1-math.exp(-(f-HIT2)/2.5)) if f>=HIT2 else 0
cam=K.camera(N,cpos,look_at,mm=lambda f:K.smooth(MM,f),roll=lambda f:K.smooth([(1,-2),(20,3),(40,2),(56,-3),(74,0),(103,3),(118,2),(150,-2),(200,2.5),(225,-2),(256,1),(276,-4),(296,0),(362,-1.5)],f),shake=lambda f:lerp(.011,.004,ramp(f,262,300))+jolt(f),shake_hz=2.1,seed=4,dof=foc,fstop=2.0,clip=(.02,900))
fcs={(c.data_path,c.array_index):c for c in K.curves(cam)}
def cM(f):
    from mathutils import Quaternion
    g=lambda p,n:[fcs[p,i].evaluate(f) for i in range(n)]
    return Matrix.Translation(g('location',3))@Quaternion(g('rotation_quaternion',4)).normalized().to_matrix().to_4x4()

def lump(name,m,seed,sub=2,flat=1.):
    b=bmesh.new();bmesh.ops.create_icosphere(b,subdivisions=sub,radius=1)
    for v in b.verts:v.co*=1+.55*noise.noise(v.co*1.3+Vector((seed*3.1,0,0)))+.3*noise.noise(v.co*3.1+Vector((0,seed,0)));v.co.z*=flat
    me=D.meshes.new(name);b.to_mesh(me);b.free();me.materials.append(m);return me

for c in D.collections['库_购物车'].objects:
    if c.instance_collection:c.hide_render=c.hide_viewport=True
def stand(coll,p,rz=0):
    o=link(D.objects.new(coll[2:]+'_路上',None));o.instance_type='COLLECTION';o.instance_collection=D.collections[coll];o.location=(p[0],p[1],0);o.rotation_euler=(0,0,rad(rz));return o
stand('库_购物车',(-1.05,H(41)),35)
stand('库_火桶',(-1.95,H(77)))
f=118;tailw=hM(f)@Vector((-.95,3.3,.5))
CLIP=DR.knock('购物车',f,pos=(tailw.x-.22,tailw.y,0),vel=(-.7,-15,3.9),rot=80,seed=5,spill=False)
stand('库_火桶',(.95,H(160)));stand('库_购物车',(1.0,H(214)),120);stand('库_火桶',(3.9,H(150)));stand('库_购物车',(3.6,H(236)),70)
K1=DR.knock('购物车',HIT1,pos=CART,rot=15,seed=12,car=yk,spill=False)
K2=DR.knock('火桶',HIT2,pos=BAR,vel=(2.0,-37,5.2),seed=4,car=yk,burst=1.3)
for o in (*CLIP,*K1):
    if '垃圾' in o.name or 'trashbag' in o.name or 'cardboard' in o.name:o.hide_render=o.hide_viewport=True

RO.use()
def rose(f0,i,vx=0,x=.3):
    rnd=random.Random(400+i);o=RO.rose(i,'dropped');p=hM(f0)@Vector((-x,3.80,.92));e=(rnd.uniform(-1,1),rnd.uniform(-1,1),rnd.uniform(-3,3))
    xform(o,fly(p,Vector((vx+rnd.uniform(-.5,.5),-30.5+rnd.uniform(3,7),rnd.uniform(.4,1.6))),rnd,e,1.15,N+2-f0,.55,10,.055,.80),f0);seen(o,f0,None);return o
for i,(f0,vx,x) in enumerate([(8,.6,.3),(30,-.6,.4),(66,0,.5),(128,.7,.4),(141,-.5,.2),(163,.9,.5),(177,1.4,.1),(188,2.0,.0),(204,-.4,.3),(219,.9,.1),(231,-.9,.3),(250,.9,.2)]):rose(f0,i,vx,x)
hero=RO.rose(1,'hero');xform(hero,[(rosep(f),tuple(a*math.exp(-(f-RF)/16)+b for a,b in((7,.25),(-5,.35),(9,2.6))),1.2) for f in range(RF,N+2)],RF);seen(hero,RF,None)

em=K.mat('EMBER',(.05,.01,.0),.8,emit=26,ecol=(1,.30,.05));ash=K.mat('ASH',(.16,.15,.14),.95);sn=K.mat('CLOD',(.75,.78,.82),.8);coal=K.mat('COAL',(.004,.004,.004),.9,**{'Specular IOR Level':.1})
EM=lump('EM',em,1,1);AS=[lump('AS',ash,k,1,.15) for k in range(3)];SN=[lump('SN',sn,k+5,2) for k in range(3)];CO=[lump('CO',coal,k+9,2,.5) for k in range(5)]
rnd=random.Random(77)
def burst(n,mesh,smin,smax,vy,vz,vx,drag,life,name):
    for k in range(n):
        o=link(D.objects.new(name,rnd.choice(mesh)));fh=HIT2+rnd.choice((0,0,0,1,1,2));p=Vector((BAR.x+rnd.uniform(-.35,.35),front(fh)-.35,rnd.uniform(.3,1.25)));L=min(life,N+2-fh)
        xform(o,fly(p,Vector((rnd.gauss(-.6,vx),-rnd.uniform(*vy),rnd.uniform(*vz))),rnd,(0,0,0),rnd.uniform(smin,smax),L,drag,14,.03,.6),fh);seen(o,fh,None)
burst(150,AS,.015,.05,(24,44),(0,8),4,.9,37,'ash');burst(110,SN,.02,.075,(26,46),(0,7),4,.3,37,'snow')
wood=K.mat('BURNT',(.03,.018,.01),.9)
for k in range(6):
    o=K.box('wood',(.07,rnd.uniform(.3,.55),.06),wood if k%2 else em,(0,0,0),.008)
    if not k%2:o.data.materials.clear();o.data.materials.append(K.mat('GLOWWOOD',(.05,.02,.01),.9,emit=9,ecol=(1,.22,.03)))
    xform(o,fly(BAR+Vector((0,-.3,.9)),Vector((rnd.uniform(-4,3),-rnd.uniform(27,39),rnd.uniform(3,7))),rnd,(0,0,0),1,N+2-HIT2,.2,14),HIT2);seen(o,HIT2,None)

rnd=random.Random(99);gx,gy=9,6;cells=[(a,b) for a in range(gx) for b in range(gy)];rnd.shuffle(cells);cells.sort(key=lambda c:rnd.random()+.09*abs(c[1]-1));CMs={f:cM(f) for f in range(HIT2-1,N+2)}
hw=18/72*.5;hh=hw*9/16
for k,(a,b) in enumerate(cells):
    u=k/(len(cells)-1);d=.46+.0022*k;land=int(339+8.4*u**.6);end=Vector((((a+.5)/gx*2-1)*hw*1.12*d/.5,((b+.5)/gy*2-1)*hh*1.18*d/.5,-d));o=link(D.objects.new('lens',CO[k%5]));sz=.0295*rnd.uniform(1,1.25)
    fh=HIT2+rnd.randint(0,2);p0=Vector((BAR.x+rnd.uniform(-.3,.3),front(fh)-.4,rnd.uniform(.3,1.1)));p1=CMs[land]@end;Tt=(land-fh)/30;v=(p1-p0)/Tt+Vector((0,0,4.905*Tt));er=[rnd.uniform(-.2,.2),rnd.uniform(-.2,.2),rnd.uniform(-3,3)];sp=[rnd.uniform(-12,12) for _ in range(3)];rows=[]
    for f in range(fh,N+2):
        if f<land:
            t=(f-fh)/30;q=p0+v*t-Vector((0,0,4.905*t*t));q.z=max(q.z,.05);w=(land-f)/30;rows.append((CMs[f].inverted()@q,[er[j]+sp[j]*w for j in range(3)],sz*.75))
        else:g=min(1,(f-land)/2);rows.append((end+Vector((0,-.003*g,0)),er,sz*(.85+.35*g)))
    o.parent=cam;xform(o,rows,fh);seen(o,fh,None);o.visible_shadow=False
seal=K.box('seal',(.9,.6,.01),coal,(0,0,-.62),0,parent=cam);seen(seal,348,None)

wm=K.mat('SIGN_W',(.62,.62,.58),.45);bm_=K.mat('SIGN_K',(.01,.01,.01),.5)
for y,sx in((198,1),(180,-1),(144,1),(126,-1),(108,1),(90,-1),(54,1)):
    b=K.box('SIGN',(.61,.02,.76),wm,(sx*6.62,y+.56,2.5),.006);b.rotation_euler=(rad(y%5-2),rad((y*7%9)-4),0)
    for t,sz,z in(('SPEED',.15,.21),('LIMIT',.15,.06),('25',.38,-.30)):
        cu=D.curves.new('SG','FONT');cu.body=t;cu.font=T.font('NotoSansSC-Bold.otf');cu.size=sz;cu.align_x='CENTER';cu.extrude=.002;cu.materials.append(bm_);o=link(D.objects.new('SG',cu));o.parent=b;o.location=(0,.014,z);o.rotation_euler=(math.pi/2,0,math.pi)

PR.road('bruckner',250,-52,cam=cam,cars=[hr,yk])

for i,(x,y,k) in enumerate([(5.0,212,'箱子'),(-5.35,176,'垃圾'),(5.1,141,'桶'),(-5.2,122,'垃圾'),(5.0,104,'轮胎'),(-5.3,86,'箱子'),(5.2,68,'垃圾'),(-5.3,49,'桶'),(5.1,31,'工地'),(-5.2,14,'垃圾'),(5.2,-3,'箱子'),(-5.2,-20,'轮胎')]):PR.pile((x,y),k,seed=i+1)

K.snow_near(2.2);K.sparks()
for n in range(4):D.objects[f'ROSE_{n}'].hide_render=True
DR.tyre_spray(hr,N,f1=300);DR.tyre_spray(yk,N,seed=2,f0=LIT-10)
DR.drag_wake([hr,yk],N,cam=cam);DR.barrel_fire(N,[hr,yk],cam=cam);DR.sway(N,cars=[hr,yk],cam=cam)
for o in D.objects:
    for m in o.modifiers:
        if m.type=='NODES':m.show_viewport=False
look.wear(1.0,skip=('EMBER','LOOK','COAL','H_','HR_','HF_','HERO'))
LOOK.apply('bruckner',cam,cones=.4)
for o in yk.children_recursive:
    if o.type=='LIGHT' and o.data.get('beam'):e=o.data.energy*1.6;keys(o.data,{('energy',0):[e*beam(f) for f in range(N+2)]})
    if o.name.startswith('LOOK') or '光锥' in o.name or '光晕' in o.name:seen(o,LIT,None)
for mn in('育空_大灯','育空_日行灯'):
    b=next(n for n in D.materials[mn].node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs['Emission Strength'];e=b.default_value
    for f in range(LIT-1,LIT+20):b.default_value=e*beam(f);b.keyframe_insert('default_value',frame=f)
S.frame_set(1)
T.speak('Wilson','他们在后面！',en="They're behind us!",start=288,dur=45,rot=(1.57,0,0),loc=(0,0,-20))
T.finish(cam)
