"""render script"""
import bpy,bmesh,math,os,sys,random
import numpy as np
from mathutils import Vector,Matrix,Euler,Quaternion,noise
HERE=os.path.dirname(os.path.abspath(__file__));CL=os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0,os.path.join(CL,'lib'))
import s03,text3d as T,look,dash_fx
N=600;D=bpy.data;S=s03.scene(N);R=random.Random(306);F=lambda s:1+s*30
O=lambda n:D.objects[n]
def link(o):S.collection.objects.link(o);return o
def new(n,me,parent=None,loc=(0,0,0),mat=None):
    o=link(D.objects.new(n,me));o.parent=parent;o.location=loc
    if mat:me.materials.clear();me.materials.append(mat)
    return o
def empty(n,parent=None,loc=(0,0,0)):return new(n,None,parent,loc)
def pbsdf(n,col,rough=.6,**k):
    m=D.materials.new(n);m.use_nodes=True;p=m.node_tree.nodes['Principled BSDF'];p.inputs['Base Color'].default_value=(*col,1);p.inputs['Roughness'].default_value=rough
    for a,v in k.items():p.inputs[a.replace('_',' ')].default_value=v
    return m
def mesh(n,v,f):
    m=D.meshes.new(n);m.from_pydata(v,[],f);m.update();return m
def box(v,f,lo,hi):
    b=len(v);v+=[(x,y,z) for x in(lo[0],hi[0]) for y in(lo[1],hi[1]) for z in(lo[2],hi[2])]
    f+=[tuple(b+i for i in q) for q in((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3))]

CG=s03.cargo(flowers=False)
with D.libraries.load(os.path.join(CL,'sets','hearse_cabin.blend'),link=False) as(f_,t_):t_.collections=['ROSES_FULL']
S.collection.children.link(t_.collections[0])
bpy.context.view_layer.update()
for o in[CG['HERO_CASKET'] if 'HERO_CASKET' in CG else O('HERO_CASKET'),O('ROSES_FULL_ROOT')]+[o for o in D.objects if o.name.startswith('CASKET_PIN_') and o.type=='EMPTY']:
    m_=o.matrix_world.copy();m_.translation.y+=.28;o.matrix_world=m_
s03.hide('纸杯_身','纸杯_底','纸杯_盖','纸杯_喝口','纸杯_气孔','纸巾团','纸巾团b','小票','硬币25分b','挡位P','挡位R','挡位N','挡位D')
for c in list(D.collections):
    if c.name.startswith('灯_'):
        for o in list(c.objects):
            if o and o.type=='LIGHT':o['cab']=1
s03.lamps('屏幕仪表:.35')
for n in D.materials['N_中控屏'].node_tree.nodes:
    for q in n.inputs:
        if q.name in('Strength','Emission Strength'):
            for l in list(q.links):D.materials['N_中控屏'].node_tree.links.remove(l)
            q.default_value=.12
for sgn,n in((1,'帘_留缝_左'),(-1,'帘_留缝_右')):
    h=empty(n+'_摆',None,(sgn*.028,.59,1.72))
    for k in(n,n+'_环'):
        o=O(k);m=o.matrix_world.copy();o.parent=h;o.matrix_parent_inverse.identity();o.matrix_basis=Matrix.Translation((0,-.59,-1.72))@m
    for f in range(1,N+2,6):
        h.rotation_euler=(math.radians(1.1*noise.noise((f*.021,sgn*3.1,.4))+(1.0*math.exp(-(f-542)/14)*math.sin((f-542)*.45) if f>542 else 0)),0,math.radians(.5*noise.noise((f*.017,sgn*5.7,2.))));h.keyframe_insert('rotation_euler',frame=f)
JOLT=541
def damp(f,t=5,w=1.5):return math.exp(-(f-JOLT)/t)*math.sin((f-JOLT+.6)*w) if f>=JOLT else 0.
rf=random.Random(61);RO=sorted([o for o in O('ROSES_FULL_ROOT').children_recursive if o.name.startswith('ROSE') and o.type=='MESH' and not o.name.startswith('ROSES')],key=lambda o:o.name)
for k,o in enumerate(RO):
    a=rf.random();sc_=rf.uniform(.50,.64) if a<.16 else rf.uniform(.76,1.14);o.scale=o.scale*sc_
    if a<.16:o.scale.x*=.74;o.scale.y*=.74;o.scale.z*=1.12
    o.rotation_euler=(o.rotation_euler.to_matrix()@Euler((math.radians(rf.gauss(0,17)),math.radians(rf.gauss(0,17)),rf.uniform(0,6.28))).to_matrix()).to_euler() if o.rotation_mode!='QUATERNION' else o.rotation_euler
O('ROSES_FULL_ROOT').location.z-=.024;bpy.context.view_layer.update()
for o in O('ROSES_FULL_ROOT').children_recursive:
    if o.name.startswith('GYP') and (o.matrix_world.translation.z<1.44 or o.matrix_world.translation.y<2.0):o.hide_render=o.hide_viewport=True
lv=[o for o in O('ROSES_FULL_ROOT').children_recursive if o.name.startswith('LEAF') and o.type=='MESH']
for k in range(34):
    a=math.pi+math.pi*(k+.5+rf.uniform(-.3,.3))/34;o=new('花底叶',rf.choice(lv).data,O('ROSES_FULL_ROOT'));o.matrix_world=Matrix.Translation((.262*math.cos(a),2.16+.36*math.sin(a)+rf.uniform(-.02,.02),1.352-.30*(.262*math.cos(a))**2*2.2+rf.uniform(0,.012)))@Euler((rf.uniform(-.35,.25),rf.uniform(-.35,.35),a-math.pi/2+rf.gauss(0,.45))).to_matrix().to_4x4()@Matrix.Scale(rf.uniform(.8,1.25),4)
for m in{q.material for q in CG['LID_HEAD_SHELL'].material_slots}|{q.material for q in CG['LID_FOOT_SHELL'].material_slots}:
    for b_ in[x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED' and x.name!='FOG']:
        i_=b_.inputs['Roughness'];x=m.node_tree.nodes.new('ShaderNodeMath');x.operation='MULTIPLY_ADD';x.inputs[1].default_value=.22;x.inputs[2].default_value=.06
        if i_.is_linked:m.node_tree.links.new(i_.links[0].from_socket,x.inputs[0])
        else:x.inputs[0].default_value=i_.default_value
        m.node_tree.links.new(x.outputs[0],i_)
for n,amp in(('CASKET_ROOT',.0022),('ROSES_FULL_ROOT',.0045)):
    o=O(n);p=o.location.copy();e=o.rotation_euler.copy()
    for f in list(range(1,JOLT-1,5))+list(range(JOLT-1,N+2)):
        o.location=p+Vector((0,0,amp*damp(f)));o.rotation_euler=(e[0]+math.radians(.10*noise.noise((f*.06,1.7,amp*900))+(.5*damp(f,7,1.1) if n[0]=='R' else 0)),e[1]+math.radians(.10*noise.noise((f*.05,8.7,amp*900))),e[2])
        o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_euler',frame=f)
for n in('LID_HEAD_HINGE','LID_FOOT_HINGE'):
    o=O(n);e=o.rotation_euler.copy()
    for f,a in((1,0),(JOLT-1,0),(JOLT+1,-.42),(JOLT+3,0),(JOLT+5,-.14),(JOLT+6,0)):
        o.rotation_euler=(e[0],e[1]+math.radians(a),e[2]);o.keyframe_insert('rotation_euler',frame=f)
    s03.interp(o)

V0=13.;dist=lambda t:V0*t+8.*(1-math.exp(-t/.8)) if t>0 else 21.*t
W=empty('OUTSIDE')
for f in range(0,N+2,1 if N<700 else 2):
    t=(f-1)/30;W.location=(0,dist(t),0);W.rotation_euler=(0,0,.016*math.exp(-max(t,0)/.65)*math.sin(t*4.6+.5));W.keyframe_insert('location',frame=f);W.keyframe_insert('rotation_euler',frame=f)
s03.interp(W);PASS=[.7+2.5*k for k in range(-2,12)]
wd=D.worlds.new('夜');S.world=wd;wd.use_nodes=True;bg=[n for n in wd.node_tree.nodes if n.type=='BACKGROUND'][0];bg.inputs[0].default_value=(.20,.30,.55,1);bg.inputs[1].default_value=.018
black=pbsdf('树影',(.012,.010,.009),.9);snow=pbsdf('雪地',(.50,.50,.53),.8);road=pbsdf('湿路',(.035,.035,.038),.28);conc=pbsdf('隔离墩',(.16,.15,.14),.85)
sod=pbsdf('钠灯头',(1,.4,.08),.5);p=sod.node_tree.nodes['Principled BSDF'];p.inputs['Emission Color'].default_value=(1,.36,.05,1);p.inputs['Emission Strength'].default_value=42
win=pbsdf('远处的窗',(1,.6,.3),.5);p=win.node_tree.nodes['Principled BSDF'];p.inputs['Emission Color'].default_value=(1,.55,.22,1);p.inputs['Emission Strength'].default_value=9
Y0,Y1=-430,90
new('路',mesh('路',[(-9,Y0,0),(4.2,Y0,0),(4.2,Y1,0),(-9,Y1,0)],[(0,1,2,3)]),W,mat=road)
v,f_=[],[];n=130
for x0,sg in((4.2,1),(-9,-1)):
    b=len(v)
    for i in range(n+1):
        for j in range(9):
            y=Y0+(Y1-Y0)*i/n;x=x0+sg*j*5.;v.append((x,y,.0+min(j,1)*.35+j*.12+.5*noise.noise((x*.2,y*.13,0))*min(j,1)))
    for i in range(n):
        for j in range(8):a=b+i*9+j;f_.append((a,a+1,a+10,a+9))
new('雪地',mesh('雪地',v,f_),W,mat=snow)
v,f_=[],[];y=Y0
while y<Y1:box(v,f_,(3.9,y,0),(4.15,y+3.6,.82));y+=3.7
new('隔离墩',mesh('墩',v,f_),W,mat=conc)
v,f_=[],[];h,g=[],[]
LAMPS=[-dist(t) for t in PASS]
for k,y in enumerate(LAMPS):
    for sx,yy in((1,y),(-1,y-19)):
        px=5.6 if sx>0 else -10.5;box(v,f_,(px-.07,yy-.07,0),(px+.07,yy+.07,8.2));box(v,f_,(min(px,px-sx*2.2),yy-.04,8.1),(max(px,px-sx*2.2),yy+.04,8.2))
        hx=px-sx*2.;box(h,g,(hx-.3,yy-.13,7.98),(hx+.3,yy+.13,8.08))
        l=D.lights.new('钠灯','POINT');l.color=(1,.42,.09);l.energy=(700 if sx>0 else 600)*(.85+.3*R.random());l.shadow_soft_size=.16
        o=new('钠灯',l,W,(hx,yy,7.85))
for k in range(14):
    t=-2+1.75*k+R.uniform(-.4,.4);y=-dist(t)-R.uniform(0,9);x=R.uniform(17,34);z=R.uniform(2.6,6.2)*x/22;box(v,f_,(x-.06,y-.06,0),(x+.06,y+.06,z));box(h,g,(x-.3,y-.3,z),(x+.1,y+.3,z+.2))
    l=D.lights.new('辅路灯','POINT');l.color=R.choice(((1,.40,.08),(1,.40,.08),(1,.62,.30)));l.energy=2600*R.uniform(.5,1.3);l.shadow_soft_size=.3;new('辅路灯',l,W,(x-.5,y,z-.1))
new('灯杆',mesh('杆',v,f_),W,mat=black);new('灯头',mesh('头',h,g),W,mat=sod)
for nm,cl,st_,num in(('远灯橙',(1,.38,.06),26,120),('远灯暖白',(1,.66,.34),20,46),('远灯红',(1,.03,.012),14,26),('远灯冷',(.55,.75,1.),14,20)):
    v,f_=[],[]
    for k in range(num):
        x=R.uniform(34,95);y=R.uniform(-330,30);z=1.35+x*R.uniform(-.045,.165);q=x*.0034*R.uniform(.7,1.25);b=len(v);v+=[(x,y+q*math.cos(i*math.tau/10),z+q*math.sin(i*math.tau/10)) for i in range(10)];f_.append(tuple(range(b,b+10)))
    m_=pbsdf(nm,(0,0,0),.6);p=m_.node_tree.nodes['Principled BSDF'];p.inputs['Emission Color'].default_value=(*cl,1);p.inputs['Emission Strength'].default_value=st_;m_.cycles.emission_sampling='NONE';new(nm,mesh(nm,v,f_),W,mat=m_)
def tree(seed):
    r=random.Random(seed);c=D.curves.new('树','CURVE');c.dimensions='3D';c.bevel_depth=1;c.bevel_resolution=0;c.use_fill_caps=False
    def br(p,d,L,rad,lv):
        n=4;pts=[(p,rad)]
        for i in range(n):
            d=(d+Vector((r.uniform(-.22,.22),r.uniform(-.22,.22),r.uniform(-.05,.16)))).normalized();p=p+d*L/n;pts.append((p,rad*(1-.55*(i+1)/n)))
            if lv<4 and i>=(1 if lv==0 else 0):
                for _ in range(2 if lv<3 else 1):
                    a=r.uniform(0,6.28);s=Vector((math.cos(a),math.sin(a),r.uniform(.2,.9)));br(p,(d*.55+s*.8).normalized(),L*r.uniform(.42,.66),pts[-1][1]*.62,lv+1)
        s=c.splines.new('POLY');s.points.add(n)
        for q,(a,b) in zip(s.points,pts):q.co=(*a,1);q.radius=max(b,.008)
    br(Vector((0,0,0)),Vector((0,0,1)),r.uniform(6,8.5),.17,0);o=link(D.objects.new('t',c));m=D.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()));D.objects.remove(o);D.curves.remove(c);m.materials.clear();m.materials.append(black);return m
TR=[tree(i) for i in range(4)]
for k in range(120):
    sg=1 if k%3 else -1;y=Y0+(Y1-Y0)*(k+R.random())/120
    o=new('树',R.choice(TR),W,(sg*R.uniform(10.5,20)-(2 if sg<0 else 0),y,.2));o.rotation_euler[2]=R.uniform(0,6.28);o.scale=(R.uniform(.8,1.3),)*3
v,f_=[],[]
for k in range(110):
    y=R.uniform(Y0,Y1);x=R.uniform(34,60);z=R.uniform(2,7);box(v,f_,(x,y,z),(x+.1,y+R.uniform(.3,.6),z+.6))
new('远窗',mesh('窗',v,f_),W,mat=win)
v,f_=[],[]
for k in range(1500):
    t=R.uniform(-1,21);x=R.choice((1,1,1,-1))*R.uniform(1.4,7);y=R.uniform(-9,6)-dist(t);z=R.uniform(.2,4.5);s=R.uniform(.004,.009)
    b=len(v);v+=[(x+s,y,z),(x-s,y,z),(x,y+s,z),(x,y-s,z),(x,y,z+s),(x,y,z-s)];f_+=[(b+i,b+j,b+q) for i,j,q in((0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5))]
new('雪花',mesh('雪',v,f_),W,mat=snow)

def sweep(f,lag=0.,w=.42):return max(math.exp(-(((f-1)/30-p-lag)/w)**2) for p in PASS)
def area(n,at,to_,size,fn,col=(1,.43,.11),size_y=None,gloss=True):
    l=D.lights.new(n,'AREA');l.color=col;l.size=size
    if size_y:l.shape='RECTANGLE';l.size_y=size_y
    o=new(n,l,None,at);o.rotation_euler=(Vector(to_)-Vector(at)).to_track_quat('-Z','Y').to_euler();o.visible_camera=False;o.visible_glossy=gloss
    for f in range(0,N+2,3):l.energy=fn(f);l.keyframe_insert('energy',frame=f)
    return o
ss=lambda a,b,x:(lambda u:u*u*(3-2*u))(max(0,min(1,(x-a)/(b-a))))
QT=lambda f,lo:1-(1-lo)*max(ss(292,312,f)*(1-ss(366,392,f)),ss(552,574,f))
for c in D.collections:
    if c.name=='灯_屏幕仪表':
        for o in c.objects:
            if o.type=='LIGHT':
                e=o.data.energy
                for f in range(0,N+2,3):o.data.energy=e*QT(f,.04)*(1-.75*ss(226,244,f));o.data.keyframe_insert('energy',frame=f)
area('窗外雪光',(2.3,-.5,2.3),(.73,.0,1.36),.8,lambda f:(6.5-5.6*ss(236,300,f))*QT(f,.10),col=(.42,.62,1.),gloss=False)
area('侧窗钠灯',(.60,.10,1.36),(-.03,-.12,.68),.16,lambda f:(.55+1.1*sweep(f,0,.45))*QT(f,.03))
area('椅缝逆光',(-.10,.44,.93),(-.045,-.08,.67),.10,lambda f:(.16+.16*sweep(f,.1,.45))*QT(f,.05),col=(1,.56,.24),gloss=False)

area('线头侧光',(.215,-.610,1.095),(.131,-.692,.990),.025,lambda f:.045*(1-ss(296,330,f)),col=(1,.62,.32),gloss=False)
area('花侧光',(.50,2.30,1.74),(-.06,2.21,1.46),.13,lambda f:2.5+.8*sweep(f,.18,.5),col=(1,.72,.45),gloss=False)
area('盖沿光',(-.40,1.78,1.72),(.05,1.44,1.33),.05,lambda f:.75+.5*sweep(f,.18,.5),col=(1,.60,.28),size_y=.5)
area('花背冷光',(-.45,2.95,1.77),(0,2.28,1.5),.30,lambda f:.8,col=(.50,.68,1.),gloss=False)

CC=D.collections.new('铜盖光_照谁');[CC.objects.link(o) for o in CG.values() if o.type=='MESH']
KC=lambda f:ss(366,392,f)*QT(f,0.)
for n_,at_,to_,sz,sy,w_,cl in(('盖弧光',(.18,2.30,1.66),(.06,1.47,1.32),.62,.09,.22,(1,.76,.50)),('盖沿暖线',(-.01,1.225,1.2185),(-.01,1.282,1.213),.26,.0035,.012,(1,.45,.12)),('盖沿冷线',(.005,1.225,1.190),(.005,1.282,1.198),.24,.0030,.006,(.74,.86,1.))):
    q=area(n_,at_,to_,sz,lambda f,w_=w_:w_*KC(f),col=cl,size_y=sy);q.light_linking.receiver_collection=CC;q.light_linking.blocker_collection=CC
for n_,at_,sz,sy,w_,to_ in(('头光弧',(.30,.72,1.70),.30,.05,1.5,(-.02,1.36,1.24)),('头光把手',(-.42,.74,1.36),.05,.30,.9,(0,1.30,1.03))):area(n_,at_,to_,sz,lambda f,w_=w_:w_*ss(546,559,f)*(1-ss(570,580,f)),col=(1,.62,.32),size_y=sy)
area('前挡钠灯',(-.35,-1.05,1.50),(.02,1.6,1.32),.10,lambda f:(.05+.7*sweep(f,-.22,.4))*QT(f,.05))
area('仪表微光',(.12,-.60,1.02),(-.05,-.10,.70),.10,lambda f:.03*QT(f,.05),col=(.70,.85,1.))

UW,VW=.90,.50;UY,VZ=.30,1.15;PX,PY=1620,900
def uv(y,z):return np.array([(UY-y)*1000,(z-VZ)*1000])
gx,gy=np.meshgrid((np.arange(PX)+.5)/PX*UW*1000,(np.arange(PY)+.5)/PY*VW*1000)
rs=np.random.RandomState(306)
def smooth(k):
    a=rs.rand(PY//k+3,PX//k+3);yy=np.arange(PY)/k;xx=np.arange(PX)/k;i=yy.astype(int);j=xx.astype(int);u=(yy-i)[:,None];w=(xx-j)[None];u=u*u*(3-2*u);w=w*w*(3-2*w)
    A=a[i][:,j];B=a[i][:,j+1];C=a[i+1][:,j];E=a[i+1][:,j+1];return (A*(1-w)+B*w)*(1-u)+(C*(1-w)+E*w)*u
wob=(smooth(9)-.5)*3+(smooth(3)-.5)*1.6
class Layer:
    def __init__(s,a=0,b=0,k=1):s.map=lambda t:b+(t-a)*k;s.c=np.zeros((PY,PX),np.float32);s.r=np.zeros((PY,PX),np.float32);s.paths=[];s.t=np.full((PY,PX),2.,np.float32)
    def stroke(s,pts,rad,t0,t1,soft=1.6,streak=0,amt=1.):
        """render script"""
        P=np.array(pts,float);t0,t1=s.map(t0),s.map(t1);s.paths.append((P,rad,t0,t1))
        if len(P)==1:P=np.vstack([P,P+.01])
        L=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))];n=max(2,int(L[-1]/1.5));q=np.linspace(0,L[-1],n);X=np.interp(q,L,P[:,0]);Y=np.interp(q,L,P[:,1])
        m=rad+soft*3+8;x0,x1=[int(np.clip(a/UW/1000*PX,0,PX)) for a in(X.min()-m,X.max()+m)];y0,y1=[int(np.clip(a/VW/1000*PY,0,PY)) for a in(Y.min()-m,Y.max()+m)]
        if x1<=x0 or y1<=y0:return
        gX,gY=gx[y0:y1,x0:x1],gy[y0:y1,x0:x1];best=np.full(gX.shape,1e9);bt=np.zeros(gX.shape)
        for i in range(n):
            d=(gX-X[i])**2+(gY-Y[i])**2;k=d<best;best[k]=d[k];bt[k]=i/(n-1)
        d=np.sqrt(best)+wob[y0:y1,x0:x1]*(.45 if rad>4 else .25);c=np.clip((rad+soft-d)/(2*soft),0,1);c=c*c*(3-2*c)*amt
        if streak:c*=1-streak*np.clip(st[y0:y1,x0:x1],0,1)
        pp=pat[y0:y1,x0:x1];rg=np.exp(-((d-rad-soft*.9-.8*pp)/((.7+1.9*pp) if rad>4 else .8))**2)*(.04+.96*pp)*(0 if streak else 1);rr=s.r[y0:y1,x0:x1];rr[:]=np.maximum(rr,rg)
        tt=(t0+(t1-t0)*bt)/20.;cc=s.c[y0:y1,x0:x1];tm=s.t[y0:y1,x0:x1];tm[:]=np.where((c>.02)|(rg>.03),np.minimum(tm,tt),tm);cc[:]=np.maximum(cc,c)
    def image(s,name):
        im=D.images.new(name,PX,PY,alpha=True,float_buffer=True,is_data=True);a=np.ones((PY,PX,4),np.float32);a[...,0]=s.c;a[...,1]=s.t;a[...,2]=s.r*(1-s.c);im.pixels.foreach_set(a.ravel());im.update();im.pack();return im
st=smooth(4)*.6+np.repeat(rs.rand(PY,1),PX,1)*.55
pat=np.clip((smooth(30)*.65+smooth(11)*.35-.40)/.34,0,1)
CY=.004;hd,ch_,rt,lf=uv(CY,1.470),uv(CY+.002,1.300),uv(CY-.062,1.420),uv(CY+.064,1.418)
def bow(a,b,k,n=9):return [a+(b-a)*i/n+np.array([0,k*math.sin(math.pi*i/n)]) for i in range(n+1)]
A=Layer();B=Layer();Wp=Layer();Br=Layer();off=np.array

A.stroke(bow(rt+[6,-66],lf+[-4,-78],-5),6.8,2.55,2.95);A.stroke([hd+[7,-4],hd+[5,-60],ch_+[-6,62],ch_+[-9,3]],6.6,3.25,3.65)

Wp.stroke([hd+[-112,2],hd+[96,-14]],34,4.95,5.12,5,.55,.93);Wp.stroke([rt+[50,-46],lf+[-52,-54]],38,5.14,5.32,5,.55,.93);Wp.stroke([ch_+[-116,6],ch_+[98,-8]],38,5.34,5.50,5,.55,.93)

B.stroke([hd,(hd+ch_)/2+[1,0],ch_],7.,5.86,6.24);B.stroke([lf,(lf+rt)/2+[0,1.2],rt],7.,6.32,6.70)
DR=[(ch_+[2,-6],92,6.22,9.2),(ch_+[-4,-5],40,6.30,8.2),(lf+[-1,-6],66,6.34,9.0),(rt+[1,-6],74,6.70,9.8),((lf*.62+rt*.38)+[0,-6],52,6.48,8.6),((lf*.18+rt*.82)+[0,-6],38,6.62,8.8)]
DA=[(ch_+[-9,-3],52,3.68,6.6),(rt+[4,-73],40,3.0,6.2),(lf+[-3,-85],30,3.1,6.)]
def drip(p,L,k):return [p+off([2.2*math.sin(i*.9+k),-L*i/10]) for i in range(11)]
for k,(p,L,a,b) in enumerate(DR):B.stroke(drip(p,L,k),2.1,a,b,.8)
for k,(p,L,a,b) in enumerate(DA):A.stroke(drip(p,L,k+3),2.0,a,b,.8)

cx=(hd+ch_)/2;d=np.hypot((gx-cx[0])/1.25,gy-cx[1])+wob*4;Br.c[:]=1;Br.t[:]=(5.44+.30*np.clip(d/175,0,1.6))/20
IM=[l.image(n) for l,n in((A,'雾_一'),(Wp,'雾_抹'),(Br,'雾_哈'),(B,'雾_二'))]
m=D.materials.new('车窗雾');m.use_nodes=True;nt=m.node_tree;nt.nodes.clear();ln=nt.links.new
def nd(t,**k):
    x=nt.nodes.new('ShaderNode'+t)
    for a,b in k.items():setattr(x,a,b)
    return x
def ma(op,a,b=None,c=None):
    x=nd('Math',operation=op)
    for i,q in enumerate((a,b,c)):
        if q is None:continue
        if hasattr(q,'links'):ln(q,x.inputs[i])
        else:x.inputs[i].default_value=q
    return x.outputs[0]
geo=nd('NewGeometry');sx=nd('SeparateXYZ');ln(geo.outputs['Position'],sx.inputs[0]);cb=nd('CombineXYZ');ln(ma('DIVIDE',ma('SUBTRACT',UY,sx.outputs[1]),UW),cb.inputs[0]);ln(ma('DIVIDE',ma('SUBTRACT',sx.outputs[2],VZ),VW),cb.inputs[1])
tv=nd('Value',label='秒/20').outputs[0];tn=tv.node;tv.default_value=0;tv.keyframe_insert('default_value',frame=1);tv.default_value=1;tv.keyframe_insert('default_value',frame=601);s03.interp(nt)
def cleared(im,sp=60.):
    x=nd('TexImage',image=im,interpolation='Linear',extension='EXTEND');ln(cb.outputs[0],x.inputs[0]);s=nd('SeparateColor');ln(x.outputs[0],s.inputs[0]);k=nd('Clamp');ln(ma('MULTIPLY',ma('SUBTRACT',tv,s.outputs[1]),20*sp),k.inputs[0]);return ma('MULTIPLY',s.outputs[0],k.outputs[0]),ma('MULTIPLY',s.outputs[2],k.outputs[0])
(a,ra_),(w,_),(b,_),(c,rb_)=cleared(IM[0]),cleared(IM[1]),cleared(IM[2],3.2),cleared(IM[3])
ridge=ma('MAXIMUM',ma('MULTIPLY',ra_,ma('MULTIPLY',ma('SUBTRACT',1,w),ma('SUBTRACT',1,b))),rb_)
old=ma('MULTIPLY',ma('MAXIMUM',a,w),ma('SUBTRACT',1,ma('MULTIPLY',b,.97)));clr=ma('MAXIMUM',old,c)
nz=nd('TexNoise');nz.inputs['Scale'].default_value=9;nz.inputs['Detail'].default_value=5;ln(geo.outputs['Position'],nz.inputs[0]);vo=nd('TexVoronoi');vo.inputs['Scale'].default_value=560;ln(geo.outputs['Position'],vo.inputs[0])
sm=nd('TexImage',image=D.images['smear.jpg']);ln(cb.outputs[0],sm.inputs[0]);bw=nd('RGBToBW');ln(sm.outputs[0],bw.inputs[0])
den=ma('ADD',ma('ADD',.70,ma('MULTIPLY',ma('SUBTRACT',nz.outputs[0],.5),.60)),ma('ADD',ma('MULTIPLY',ma('SUBTRACT',.42,vo.outputs[0]),.27),ma('MULTIPLY',bw.outputs[0],.10)))
edge=nd('MapRange');ln(sx.outputs[2],edge.inputs[0]);edge.inputs[1].default_value=1.17;edge.inputs[2].default_value=1.27;edge.inputs[3].default_value=1.12;edge.inputs[4].default_value=1.
fac=nd('Clamp');ln(ma('MULTIPLY',ma('MULTIPLY',den,edge.outputs[0]),ma('SUBTRACT',1,ma('MULTIPLY',clr,.94))),fac.inputs[0]);fac.inputs[2].default_value=.93
tr=nd('BsdfTransparent');tl=nd('BsdfTranslucent');df=nd('BsdfDiffuse');tl.inputs[0].default_value=(.72,.76,.80,1);df.inputs[0].default_value=(.06,.065,.07,1)
ad=nd('AddShader');rf=nd('BsdfRefraction');rf.inputs['Color'].default_value=(.9,.9,.9,1);rf.inputs['Roughness'].default_value=.42;rf.inputs['IOR'].default_value=1.20
vf=nd('TexVoronoi');vf.inputs['Scale'].default_value=1500;ln(geo.outputs['Position'],vf.inputs[0]);bz=nd('Bump',invert=True);bz.inputs['Strength'].default_value=.75;bz.inputs['Distance'].default_value=.0006;ln(ma('ADD',vo.outputs[0],ma('MULTIPLY',vf.outputs[0],.4)),bz.inputs['Height']);ln(bz.outputs[0],rf.inputs['Normal'])
m1=nd('MixShader');m1.inputs[0].default_value=.62;ln(tl.outputs[0],m1.inputs[1]);ln(rf.outputs[0],m1.inputs[2]);ln(m1.outputs[0],ad.inputs[0]);ln(df.outputs[0],ad.inputs[1])
mx=nd('MixShader');ln(fac.outputs[0],mx.inputs[0]);ln(tr.outputs[0],mx.inputs[1]);ln(ad.outputs[0],mx.inputs[2]);ot=nd('OutputMaterial')

bw_=nd('Bump');bw_.inputs['Strength'].default_value=1.;bw_.inputs['Distance'].default_value=.0010;ln(ridge,bw_.inputs['Height']);wr=nd('BsdfRefraction');wr.inputs['Roughness'].default_value=.06;wr.inputs['IOR'].default_value=1.33;ln(bw_.outputs[0],wr.inputs['Normal'])
wg=nd('BsdfAnisotropic');wg.inputs['Roughness'].default_value=.08;ln(bw_.outputs[0],wg.inputs['Normal']);wm_=nd('MixShader');wm_.inputs[0].default_value=.12;ln(wr.outputs[0],wm_.inputs[1]);ln(wg.outputs[0],wm_.inputs[2])
mr_=nd('MixShader');ln(ma('MULTIPLY',ridge,.28),mr_.inputs[0]);ln(mx.outputs[0],mr_.inputs[1]);ln(wm_.outputs[0],mr_.inputs[2]);ln(mr_.outputs[0],ot.inputs[0])
gl=O('前门玻璃_左');fm=gl.data.copy();fm.materials.clear();fm.materials.append(m)
fog=link(D.objects.new('车窗雾',fm));fog.matrix_world=Matrix.Translation((-.006,0,0))@gl.matrix_world
P=np.array([gl.matrix_world@q.co for q in gl.data.vertices]);Q=np.c_[np.ones(len(P)),P[:,1],P[:,2],P[:,1]**2,P[:,2]**2,P[:,1]*P[:,2]];co=np.linalg.lstsq(Q,P[:,0],rcond=None)[0]
def onwin(q,dx=-.0085):y=UY-q[0]/1000;z=VZ+q[1]/1000;return Vector((float(np.dot(co,(1,y,z,y*y,z*z,y*z)))+dx,y,z))
water=pbsdf('水珠',(1,1,1),.03,Transmission_Weight=1.,IOR=1.33)
bm=bmesh.new();bmesh.ops.create_uvsphere(bm,u_segments=16,v_segments=10,radius=1)
for q in bm.verts:
    if q.co.z>0:q.co.x*=1-.45*q.co.z;q.co.y*=1-.45*q.co.z;q.co.z*=1.5
dm=D.meshes.new('水珠');bm.to_mesh(dm);bm.free();[setattr(q,'use_smooth',True) for q in dm.polygons]
for k,(p,L,a,b) in enumerate(DR+DA):
    path=drip(p,L,k if k<len(DR) else k-len(DR)+3);o=new('水珠',dm,mat=water)
    if k>=len(DR):s03.tin(o,round(F(a)),round(F(5.15)))
    for i in range(41):
        u=i/40;ff=F(a+(b-a)*u);j=min(9,int(u*10));q=path[j]+(path[j+1]-path[j])*(u*10-j);o.location=onwin(q);o.keyframe_insert('location',frame=ff)
        s=min(1,u*8)*.0036;o.scale=(s*.55,s,s*1.15);o.keyframe_insert('scale',frame=ff)

rb=random.Random(77);bm=bmesh.new()
for k in range(420):
    q=np.array([rb.uniform(90,560),rb.uniform(75,350)])
    if rb.random()>1.05-(q[1]-75)/330:continue
    c=onwin(q,-.0072);rr=.00045+.0011*rb.random()**3
    g=bmesh.ops.create_icosphere(bm,subdivisions=2,radius=1)['verts']
    for w_ in g:w_.co=Vector((w_.co.x*rr*.55,w_.co.y*rr*rb.uniform(.96,1.04),w_.co.z*rr*(1.15 if w_.co.z<0 else 1.)))+c
bd=D.meshes.new('凝珠');bm.to_mesh(bd);bm.free();[setattr(q,'use_smooth',True) for q in bd.polygons];new('水珠_凝',bd,mat=water)
def beads(paths,seed,t_off=None):
    rq=random.Random(seed)
    for P,rad,t0,t1 in paths:
        if rad<4:continue
        L_=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]
        for g in range(6):
            bm=bmesh.new()
            for _ in range(int(L_[-1]/6/3.6)):
                q=(g+rq.random())/6*L_[-1];c=np.array([np.interp(q,L_,P[:,0]),np.interp(q,L_,P[:,1])]);i_=min(len(P)-2,int(np.searchsorted(L_,q,'right')-1));d_=P[i_+1]-P[i_];d_=d_/np.hypot(*d_);n_=np.array([-d_[1],d_[0]]);sd=rq.choice((-1,1))
                if n_[1]*sd>.6 and rq.random()<.6:sd=-sd
                rr=.0004+.0019*rq.random()**2.6;c3=onwin(c+n_*sd*(rad+rq.uniform(.4,2.6)),-.0074)
                for w_ in bmesh.ops.create_icosphere(bm,subdivisions=2,radius=1)['verts']:w_.co=Vector((w_.co.x*rr*.6,w_.co.y*rr,w_.co.z*rr*(1.25 if w_.co.z<0 else 1.)))+c3
            me=D.meshes.new('脊珠');bm.to_mesh(me);bm.free();[setattr(q,'use_smooth',True) for q in me.polygons];o=new('脊珠',me,mat=water);s03.tin(o,round(F(t0+(t1-t0)*(g+1)/6)),round(F(t_off)) if t_off else N+5)
beads(A.paths,11,5.15);beads(B.paths,12)

TW=250
VENT=O('vent');dash_fx.lint(VENT,(196,340),[(196,1.),(TW-10,1.),(TW,.86),(TW+30,0.),(340,0.)],seed=3)

q=O('线头侧光');c_=D.collections.new('线头侧光_谁挡');[c_.objects.link(o) for o in VENT.children_recursive if o.type=='MESH' and ('lint' in o.name or 'vane' in o.name)];q.light_linking.blocker_collection=c_

def ray_z(x,y):
    bpy.context.view_layer.update();o=O('副驾座_座垫').evaluated_get(bpy.context.evaluated_depsgraph_get());im=o.matrix_world.inverted();ok,l,_,_=o.ray_cast(im@Vector((x,y,1.)),im.to_3x3()@Vector((0,0,-1)));return (o.matrix_world@l).z if ok else .68
with D.libraries.load(os.path.join(CL,'sets','wilson_cap.blend'),link=False) as(f_,t_):t_.objects=['cap_crown','cap_brim']
cap=empty('帽',None,(-.232,-.10,ray_z(-.232,-.10)+.004));CE=(4,-6,52);cap.rotation_euler=[math.radians(q) for q in CE]
for o in t_.objects:S.collection.objects.link(o);o.parent=cap
for f in range(280,N+2,3):cap.rotation_euler=(math.radians(CE[0]+.5*noise.noise((f*.05,2.,1.))+1.2*damp(f,8,.8)),math.radians(CE[1]+.6*noise.noise((f*.04,5.,1.))),math.radians(CE[2]));cap.keyframe_insert('rotation_euler',frame=f)

o=O('圣卡_摆');ce=o.rotation_euler.copy();tw=O('圣卡_转');te=tw.rotation_euler.copy()
for f in range(1,N+2,3):
    a=.35+2.6*math.exp(-f/110);o.rotation_euler=(ce[0]+math.radians(a*math.sin(f*.17)),ce[1]+math.radians(a*math.sin(f*.115+1)),ce[2]);o.keyframe_insert('rotation_euler',frame=f)

ph=O('iPhone');ph.rotation_mode='XYZ';ph.rotation_euler=(math.radians(2.5),math.radians(1.5),math.pi+math.radians(31));ph.location=(-.047,-.045,.70)
for q in ph.children_recursive:
    if 'screen_power' in q:q['screen_power']=0.
bpy.context.view_layer.update();ph.location.z+=.6645-min((q.matrix_world@v.co).z for q in ph.children_recursive if q.type=='MESH' for v in q.data.vertices)
bpy.context.view_layer.update();gl_=O('cupphone_glass');HV=gl_.matrix_world.copy();pc=[HV@q.co for q in gl_.data.vertices];PC=sum(pc,Vector())/len(pc)
PN=(HV.to_3x3()@max(gl_.data.polygons,key=lambda p:p.area).normal).normalized();PN=-PN if PN.z<0 else PN
UP=(Vector((0,1,.7))-PN*PN.dot(Vector((0,1,.7)))).normalized();RT=UP.cross(PN).normalized()

KP=[(1,(-.245,-.455,1.345)),(120,(-.205,-.435,1.342)),(214,(-.17,-.42,1.338)),(254,(-.120,-.425,1.072)),(286,(-.115,-.425,1.076)),(318,(-.285,-.44,1.105)),(334,(-.280,-.45,1.120)),(364,(-.130,-.465,1.165)),(392,(-.095,-.44,1.215)),(432,(-.062,-.385,1.268)),(547,(-.046,-.323,1.272)),(582,(-.060,-.370,.788)),(600,(-.060,-.366,.785))]

KL=[(1,(.735,-.012,1.392)),(120,(.735,.0,1.383)),(214,(.735,.002,1.377)),(255,(.136,-.690,.983)),(272,(.136,-.690,.982)),(286,(.135,-.689,.981)),(309,(-.080,-.530,.810)),(332,(-.090,-.33,.68)),(358,(-.100,-.07,.68)),(394,(-.100,.45,.98)),(432,(.0,1.58,1.425)),(546,(.0,1.58,1.433)),(581,(-.060,-.066,.664)),(600,(-.060,-.069,.660))]
FT=[(1,(.735,.0,1.38)),(216,(.735,.0,1.38)),(246,(.131,-.678,.990)),(262,(.131,-.678,.990)),(280,(.131,-.690,.985)),(288,(.131,-.690,.985)),(330,tuple(PC)),(362,tuple(PC)),(415,(.0,2.05,1.45)),(546,(.0,2.05,1.45)),(570,tuple(PC)),(600,tuple(PC))]
def mono(K_):
    F_=np.array([k for k,_ in K_],float);V_=np.array([tuple(v) for _,v in K_]);h=np.diff(F_)[:,None];d=np.diff(V_,axis=0)/h;m_=np.zeros_like(V_)
    same=d[:-1]*d[1:]>0;m_[1:-1][same]=(2*d[:-1]*d[1:]/np.where(same,d[:-1]+d[1:],1))[same];out=[]
    for f in range(0,N+4):
        x=min(max(f,F_[0]),F_[-1]);i=min(len(F_)-2,int(np.searchsorted(F_,x,'right')-1));H=F_[i+1]-F_[i];u=(x-F_[i])/H
        out.append((f,tuple(V_[i]*(2*u**3-3*u*u+1)+m_[i]*H*(u**3-2*u*u+u)+V_[i+1]*(3*u*u-2*u**3)+m_[i+1]*H*(u**3-u*u))))
    return out
KP,KL=mono(KP),mono(KL)
def ease(K_,f):
    i=max([k for k,(a,_) in enumerate(K_) if a<=f] or [0]);a,p0=K_[i]
    if i+1>=len(K_):return Vector(p0)
    return Vector(p0).lerp(Vector(K_[i+1][1]),ss(a,K_[i+1][0],f))
cam=s03.camera('CAM',N,pos=KP,look=KL,lens=[(1,72),(214,80),(255,67),(270,68),(286,68),(332,64),(356,65),(392,71),(432,76),(542,84),(560,79),(576,68),(588,62),(600,62)],
 focus=[(f,(ease(FT,f)-s03.spline(KP,f)).length) for f in range(0,N+4,2)],fstop=[(1,3.4),(216,3.4),(248,8.),(288,8.),(326,4.5),(425,6.5),(545,6.5),(574,11.),(600,11.)],
 roll=[(f,.9*math.exp(-f/18)*math.sin(f*.16+.6)) for f in range(1,80,4)]+[(600,0)],hand=.42,seed=6)
cam.data.dof.aperture_ratio=1.33
for f in range(JOLT-1,N+1):cam.delta_location=(0,0,.0016*damp(f,5,1.3));cam.keyframe_insert('delta_location',frame=f)

rt_=random.Random(8);pn=[(Vector((rt_.gauss(0,1),rt_.gauss(0,1),rt_.gauss(0,1))).normalized(),rt_.uniform(.70,1.)) for _ in range(46)];bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=6,radius=1)
for q in bm.verts:
    d=q.co.normalized();w=min([1.12]+[k/d.dot(n_) for n_,k in pn if d.dot(n_)>.2]);w-=.10*(1-min(1,abs(noise.noise(d*2.7+Vector((3,1,7))))*7))+.05*(1-min(1,abs(noise.noise(d*6.1))*6));q.co=d*w
tb=D.meshes.new('纸巾团');bm.to_mesh(tb);bm.free();[setattr(q,'use_smooth',True) for q in tb.polygons]
tis=new('揉皱的纸巾',tb,None,(-.060,-.136,.645),pbsdf('皱纸巾',(.74,.72,.68),.9,Sheen_Weight=.2));tis.scale=(.023,.021,.018)

with D.libraries.load(os.path.join(CL,'hero','roses.blend'),link=False) as(f_,t_):t_.objects=['PETAL_07']
pet=t_.objects[0];pet.name='花瓣';pet.parent=None;S.collection.objects.link(pet);pm=pet.data;PS=1.12;pet.scale=(PS,)*3;pet.rotation_mode='QUATERNION'
bpy.context.view_layer.update();lid=O('LID_HEAD_SHELL').evaluated_get(bpy.context.evaluated_depsgraph_get());im=lid.matrix_world.inverted()
ok,l,nn,_=lid.ray_cast(im@Vector((.040,1.365,1.6)),im.to_3x3()@Vector((0,0,-1)));lp=(lid.matrix_world@l) if ok else Vector((.04,1.365,1.35))
LAND=577;ER=(.20,.05,.58);LOW=-min((Euler(ER).to_matrix()@q.co).z for q in pm.vertices)*PS+.0005;Q=Matrix((RT,UP,PN)).transposed().to_quaternion();qr=lambda x,y,z:Q@Euler((x,y,z)).to_quaternion();on=PC+UP*.006-RT*.010

G_=[(JOLT+1,lp+Vector((0,0,.003))),(JOLT+5,lp+Vector((.004,-.130,.036))),(JOLT+12,Vector((.020,.880,1.325))),(JOLT+19,Vector((.004,.500,1.200))),(JOLT+26,Vector((-.020,.190,.965))),(JOLT+32,on+Vector((.0,.045,.095))),(LAND,on+PN*LOW)]
r0=Euler((.10,0,.7)).to_quaternion();last=None
for f in [1]+list(range(JOLT-1,N+2)):
    if f<=JOLT:p_=lp+Vector((0,0,.003));q=r0.copy()
    elif f<=LAND:
        t=(f-JOLT)/30;u=(f-JOLT)/(LAND-JOLT);en=ss(0,.22,u)*(1-ss(.80,1,u));w=13.5*t+.6
        p_=s03.spline(G_,f)+Vector((.034*math.sin(w),0,.010*math.cos(2*w)))*en
        q=Euler((.55*math.sin(w*.83+.7)*en+.10,-.85*math.cos(w)*en,.7+1.9*u)).to_quaternion().slerp(qr(*ER),ss(.80,1,u))
    else:
        d=f-LAND;k=math.exp(-d/3.2);p_=on+PN*(LOW+.0016*k*abs(math.sin(d*1.05)))-UP*.0034*(1-math.exp(-d/5));q=qr(ER[0]+.13*k*math.sin(d*1.3),ER[1]+.10*k*math.sin(d*1.1),ER[2]-.02*(1-k))
    if last and last.dot(q)<0:q=-q
    last=q.copy();pet.location=p_;pet.rotation_quaternion=q;pet.keyframe_insert('location',frame=f);pet.keyframe_insert('rotation_quaternion',frame=f)
s03.interp(pet)

pl=area('手机侧光',(-.27,.10,.795),(-.05,-.06,.675),.03,lambda f:.20*(1-QT(f,0.)),col=(1,.55,.22),size_y=.14)
rc=D.collections.new('手机侧光_照谁');[rc.objects.link(o) for o in(*[q for q in ph.children_recursive if q.type=='MESH'],tis,O('副仪表台_面板'),O('面板_灰'))]
p2=area('花瓣光',(-.27,.10,.795),(-.05,-.03,.675),.05,lambda f:.075*(1-QT(f,0.)),col=(1,.74,.48),size_y=.10);c2=D.collections.new('花瓣光_照谁');c2.objects.link(pet);p2.light_linking.receiver_collection=c2;p2.light_linking.blocker_collection=c2
p3=area('手机右边光',(.20,.13,.76),(-.01,-.03,.672),.02,lambda f:.045*(1-QT(f,0.)),col=(.70,.82,1.),size_y=.10);c3=D.collections.new('手机右边光_照谁');[c3.objects.link(q) for q in ph.children_recursive if q.type=='MESH' and any(k in q.name for k in('frame','frontcam','earpiece','button'))];p3.light_linking.receiver_collection=c3;p3.light_linking.blocker_collection=c3
bc=D.collections.new('手机侧光_谁挡');[bc.objects.link(o) for o in(O('cupphone_frame'),O('cupphone_glass'),pet,tis)]

nc=D.collections.new('钠灯_不照');[nc.objects.link(o) for o in(*[q for q in ph.children_recursive if q.type=='MESH'],pet,tis,*[O(n_) for n_ in('副仪表台','副仪表台_面板','扶手箱_软包','旋钮_中控体','换挡杆','换挡杆_亮片','杯架_内壁','杯架_胶爪0','杯架_胶爪1')])]
for q in nc.collection_objects:q.light_linking.link_state='EXCLUDE'
for o in S.collection.all_objects:
    if o.type=='LIGHT' and o.name.startswith(('钠灯','辅路灯')):o.light_linking.receiver_collection=nc

EYE=Vector(KP[-1][1]);RD=(PC-EYE).normalized();RD=RD-2*RD.dot(PN)*PN
wl=area('屏上窗光',PC+RD*.5+Vector((.012,0,.006)),PC,.17,lambda f:.075*(1-QT(f,0.)),col=(.62,.76,1.),size_y=.085)
wl.data.use_nodes=True;nt=wl.data.node_tree;ln=nt.links.new;em=[x for x in nt.nodes if x.type=='EMISSION'][0];gp=nd('NewGeometry');sp_=nd('SeparateXYZ');ln(gp.outputs['Parametric'],sp_.inputs[0])
def soft(q):x=nd('MapRange');x.interpolation_type='SMOOTHSTEP';ln(ma('ABSOLUTE',ma('SUBTRACT',q,.5)),x.inputs[0]);x.inputs[1].default_value=.5;x.inputs[2].default_value=.12;return x.outputs[0]
ln(ma('MULTIPLY',soft(sp_.outputs[0]),soft(sp_.outputs[1])),em.inputs['Strength'])
wc=D.collections.new('屏上窗光_照谁');[wc.objects.link(q) for q in ph.children_recursive if q.type=='MESH' and any(k in q.name for k in('glass','screen','frontcam'))];wb=D.collections.new('屏上窗光_谁挡');wb.objects.link(pet);wl.light_linking.receiver_collection=wc;wl.light_linking.blocker_collection=wb
pl.light_linking.receiver_collection=rc;pl.light_linking.blocker_collection=bc

S.view_settings.exposure=1.0;S.cycles.max_bounces=8;S.cycles.transmission_bounces=8;S.cycles.transparent_max_bounces=24;S.cycles.sample_clamp_indirect=4
look.wear(.8,skip=('花瓣','雾','线头','vent','灯'))
T.speak('Wilson','对不起，真的对不起，先生。',"I'm so sorry, sir.",start=271,dur=105,loc=(0,.5,1.1))
T.speak('Wilson','我以为你是一辆凯雷德。','I thought you was an Escalade.',start=406,dur=105,loc=(0,.5,1.1))
T.finish(cam)
