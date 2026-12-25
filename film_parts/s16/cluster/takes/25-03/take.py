import sys,os;sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))));import s25lib as Z;s=Z.begin('25-03')
import bpy,math,random,json
import numpy as np
from mathutils import Vector,Quaternion,noise
f=Z.f;T=Z.T;R=random.Random(2503);C=Vector((1.25,0,0));pi=math.pi;D=bpy.data
END=780

Z.hide('窗外烟花','机位','兰花','购物袋','行李箱')
wt=s.world.node_tree
if wt.animation_data:wt.animation_data_clear()
for n in wt.nodes:
    if n.type=='COMBINE_COLOR':
        for i in range(3):n.inputs[i].default_value=0
for n in list(wt.nodes):
    if n.type=='TEX_ENVIRONMENT' and n.outputs[0].is_linked and n.outputs[0].links[0].to_node.type=='BACKGROUND':
        b_=n.outputs[0].links[0].to_socket;h_=wt.nodes.new('ShaderNodeHueSaturation');h_.inputs['Saturation'].default_value=.45;h_.inputs['Value'].default_value=.38;wt.links.new(n.outputs[0],h_.inputs['Color']);wt.links.new(h_.outputs[0],b_)
s.view_settings.exposure=2.25
for o in D.collections['地毯'].objects:
    if o.parent is None:o.location.y-=.80

def key(o,path,fr,v,i=-1):
    if i<0:setattr(o,path,v);o.keyframe_insert(path,frame=fr)
    else:getattr(o,path)[i]=v;o.keyframe_insert(path,index=i,frame=fr)
def lin(o,kind='LINEAR'):T._interp(o,kind)
def mat(n,col,rough=.5,metal=0,**k):
    m=D.materials.new(n);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(*col,1);b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal
    for a,v in k.items():b.inputs[a].default_value=v
    return m
def add(n,d,loc=(0,0,0),par=None):
    o=D.objects.new(n,d);s.collection.objects.link(o);o.location=loc;o.parent=par;return o

W1=[(1.44,'b'),(1.87,'c'),(2.29,'c'),(2.70,'B'),(3.12,'d'),(3.56,'d'),(3.94,'b'),(4.38,'c'),(4.79,'c'),(5.22,'B'),(5.65,'d'),(6.07,'d'),(6.48,'b'),(6.91,'c'),(7.32,'c'),
    (7.75,'B'),(8.17,'d'),(8.58,'d'),(9.00,'b'),(9.42,'c'),(9.84,'c'),(10.26,'B'),(10.69,'d'),(11.10,'d'),(11.52,'b'),(11.97,'c'),(12.43,'c'),(12.83,'B'),(13.31,'d')]
MEL={1.44:76,2.70:74,3.12:76,3.56:79,3.94:74,4.79:76,5.22:72,6.07:76,6.48:71,7.32:71,7.75:69,9.00:71,9.84:76,10.26:69,11.10:76,11.52:71,12.83:71,13.31:74}
LH={'b':[36],'B':[43],'c':[55,60,64,67,72],'d':[55,59,65,67,71]}
N=[]
for t,k in W1:
    N+=[(t,n,.95 if k in'bB' else .28) for n in LH[k]]
    if t in MEL:N.append((t,MEL[t],.55))
TW=[(14.68,72),(15.17,72),(15.71,79),(16.19,79),(16.70,81),(17.20,81),(17.69,79),(18.71,77),(19.21,77),(19.71,76),(20.21,76),(20.71,74),(21.22,74),(21.71,72),(22.71,72),(23.20,72),(23.70,79),(24.20,79),(24.69,81),(25.19,81),(25.72,79)]
N+=[(t+(.02 if i%2 else 0),n-d,.36) for t,n in TW for i,d in enumerate((0,12))]
PRESS={}
for t,n,h in sorted(N):PRESS.setdefault(n,[]).append((t,h))

for n,ev in PRESS.items():
    o=D.objects['pn_key_%03d'%n];r0=o.rotation_euler.x;last=-9
    for i,(t,h) in enumerate(ev):
        a=1+t*30;hold=min(h,(ev[i+1][0]-t-.16) if i+1<len(ev) else h)*30;hold=max(3,hold)
        for fr,v in((a-2.4,0),(a,.046),(a+1.5,.043),(a+hold,.043),(a+hold+3,-.002),(a+hold+5,0)):
            if fr>last:key(o,'rotation_euler',fr,r0+v,0);last=fr

HY=[3.2479,3.233,3.2245,3.2017,3.1922,3.1783,3.1644,3.1549,3.1321,3.1236,3.1087,3.0971,3.0854,3.0705,3.062,3.0392,3.0297,3.0158,3.0019,2.9924,2.9696,2.9611,2.9462,2.9345,2.9228,2.908,2.9052,2.882,2.8728,2.8589,2.845,2.8357,2.8125,2.8042,2.7893,2.7777,2.766,2.7511,2.7427,2.7194,2.7101,2.6961,2.682,2.6726,2.6492,2.6408,2.6257,2.6139,2.602,2.5869,2.5723,2.5489,2.5393,2.525,2.5108,2.5011,2.4776,2.4689,2.4537,2.4417,2.4298,2.4147,2.4064,2.3832,2.374,2.36,2.3461,2.3368,2.3056,2.2974,2.2825,2.2709,2.2593,2.2443,2.2361,2.2129,2.2036,2.1897,2.1758,2.1665,2.1433,2.135,2.1201,2.1085,2.0969,2.082,2.0737,2.0505]
Z.hide('pn_hammers','pn_hammer_wood')
def prism(P,hw,bev):
    n=len(P);cx=sum(p[0] for p in P)/n;cz=sum(p[1] for p in P)/n;V=[];F=[]
    for y,k in((-hw,1-bev),(-hw*.8,1),(hw*.8,1),(hw,1-bev)):V+=[(cx+(x-cx)*k,y,cz+(z-cz)*k) for x,z in P]
    for a in range(3):F+=[(a*n+i,a*n+(i+1)%n,(a+1)*n+(i+1)%n,(a+1)*n+i) for i in range(n)]
    return V,F+[tuple(range(n))[::-1],tuple(range(3*n,4*n))]
def join(parts,name):
    V=[];F=[];M=[]
    for (v,g),m in parts:F+=[tuple(i+len(V) for i in q) for q in g];M+=[m]*len(g);V+=v
    me=D.meshes.new(name);me.from_pydata(V,[],F);me.polygons.foreach_set('material_index',M);me.polygons.foreach_set('use_smooth',[True]*len(F));me.update();return me
felt=D.materials['pn_felt_white'].copy();felt.name='h_felt'
fb=felt.node_tree.nodes['Principled BSDF'];fb.inputs['Sheen Weight'].default_value=.5
wood=mat('h_wood',(.50,.27,.11),.42);under=mat('h_under',(.30,.012,.02),.9);groove=mat('h_groove',(.16,.13,.10),.95)
def hammer(q):
    a=.0125-.0045*q;hgt=.036-.012*q;hw=.0053-.0012*q;egg=[]
    for i in range(20):
        t=i/20*2*pi;x=math.cos(t)*a*(1-.28*max(0,math.sin(t)));z=math.sin(t);egg.append((.13+x,-hgt*.5+z*hgt*.5))
    core=[(.13+(x-.13)*.52,-hgt*.60+(z+hgt*.5)*.62) for x,z in egg]
    tail=[(.1255,-hgt*.8),(.1345,-hgt*.8),(.1355,-.062),(.1245,-.062)]
    sh=[(0,-.052),(.127,-.050),(.127,-.055),(0,-.058)]
    marks=[(prism([(.13+dx-.0011,.00025),(.13+dx+.0011,.00025),(.13+dx+.0011,-.0012),(.13+dx-.0011,-.0012)],hw*.9,.02),3) for dx in(-.0028,0,.0028)]
    return join([(prism(egg,hw,.16),0),(prism(core,hw*1.03,.05),2),(prism(tail,hw*.8,.05),1),(prism(sh,.0024,.1),1)]+marks,'hm')
HM=[hammer(i/7) for i in range(8)]
for m in HM:
    for x in(felt,wood,under,groove):m.materials.append(x)
HX=-2.437-.13;HO={}
for i,y in enumerate(HY):
    n=21+i;zs=.9235 if y>2.915 else .9038;o=add('hm_%03d'%n,HM[min(7,i//11)],(HX,y,zs-.0172+R.uniform(-.0008,.0008)));o.rotation_euler=(R.uniform(-.012,.012),0,R.uniform(-.012,.012));HO[n]=o
for n,ev in PRESS.items():
    o=HO[n];last=-9;up=-math.asin(.0170/.13)
    for i,(t,h) in enumerate(ev):
        a=1+t*30
        for fr,v in((a-2.6,0),(a-.1,up),(a+.5,up*.96),(a+2.6,up*.42),(a+max(4,h*30),up*.42),(a+max(4,h*30)+4,0)):
            if fr>last:key(o,'rotation_euler',fr,v,1);last=fr

cb=join([(prism([(-2.470,.86),(-2.417,.86),(-2.417,.905),(-2.470,.905)],.625,0),0)],'cut');co=add('cut',cb,(0,2.65,0));co.hide_render=True;co.hide_viewport=True
for nm in('pn_plate','pn_ten_riser','pn_bass_riser'):
    b=D.objects[nm].modifiers.new('slot','BOOLEAN');b.object=co;b.operation='DIFFERENCE';b.solver='EXACT'
blk=mat('h_dark',(.012,.010,.009),.9);bx=add('slotfloor',join([(prism([(-2.60,.80),(-2.417,.80),(-2.417,.803),(-2.60,.803)],.64,0),0)],'sf'),(0,2.65,0));bx.data.materials.append(blk)

for nm in('pn_dampers','pn_damper_felt','pn_damper_wires'):
    o=D.objects[nm];z0=o.location.z;K=[(1,0),(26,0),(31,.0045)]
    for b in(2.70,3.94,5.22,6.48):K+=[(b*30-1,.0045),(b*30+2,.0006),(b*30+7,.0045)]
    for fr,v in K:key(o,'location',fr,z0+v,2)

b=D.objects['pn_bench'];bz=b.location.z;br=b.rotation_euler.copy();seat=D.objects['pn_seat'];sz=seat.scale.copy()
for fr,rx,ry in((1,0,0),(8,0,0),(12,.012,-.009),(17,-.004,.004),(24,.005,-.003),(40,.003,-.002),(92,.003,-.002),(99,.010,.006),(107,.001,-.004),(118,.004,-.001),(400,.003,-.001),(424,.012,.007),(431,-.003,-.004),(442,.004,.001)):
    b.rotation_euler=(br.x+rx,br.y+ry,br.z);b.keyframe_insert('rotation_euler',frame=fr)
cs=[seat.matrix_world@v.co for v in seat.data.vertices]
seat.shape_key_add(name='B');sk=seat.shape_key_add(name='sit');iv=seat.matrix_world.inverted()
for i,w in enumerate(cs):
    q=math.exp(-(((w.x+3.46)/.17)**2+((w.y-2.62)/.24)**2))*max(0,min(1,(w.z-.465)/.04));sk.data[i].co=iv@(w-Vector((0,0,.028*q)))
for fr,v in((1,0),(8,0),(12,1.15),(17,.9),(24,1),(412,1),(420,.15),(426,.15),(432,1.1),(438,.95),(446,1)):sk.value=v;sk.keyframe_insert('value',frame=fr)

def petal(k,R0,R1,Wd,ang,notch):
    """render script"""
    def g(u):
        p=2*pi*u;q=(1-math.cos(p))/2;x=R0+(R1-R0)*q-notch*math.exp(-((p-pi)/.33)**2);y=-Wd*math.sin(p)*(.50+.62*q)
        return C.x+x*math.cos(ang)-y*math.sin(ang),C.y+x*math.sin(ang)+y*math.cos(ang)
    return g
ANG0=math.radians(90-72*1)
IB=[2.70,3.94,5.22,6.48,7.75,9.02];OB=[14.20,15.70,17.20,18.70,20.20,21.70]
IN=[(IB[k],IB[k+1],petal(k,.17,.80,.30,math.radians(270-72*k),.07)) for k in range(5)]
OUT=[(OB[k],OB[k+1],petal(k,.60,1.43,.57,math.radians(162-72*k),.13)) for k in range(5)]
def dancer(t):
    for a,b_,g in IN+OUT:
        if a<=t<b_:return Vector((*g((t-a)/(b_-a)),0))
    return C.copy()
PX=3072;SPAN=3.5;MPP=SPAN/PX;x0=C.x-SPAN/2;y0=C.y-SPAN/2
rng=np.random.default_rng(2503)
L1=[np.zeros((PX,PX),np.float32),np.full((PX,PX),9.,np.float32)];L2=[a.copy() for a in L1];L3=[a.copy() for a in L1]
def stroke(L,pts,ts,wid,amp,hair=1.0,taper=True,shape=None,seed=0):
    """render script"""
    P=np.array(pts,np.float32);d=np.diff(P,axis=0);sl=np.r_[0,np.cumsum(np.hypot(d[:,0],d[:,1]))];TT=sl[-1];n=max(4,int(TT/.012));S=np.linspace(0,TT,n)
    P=np.c_[np.interp(S,sl,P[:,0]),np.interp(S,sl,P[:,1])];t=np.interp(S,sl,np.array(ts,np.float32));tg=np.gradient(P,axis=0);tg/=np.maximum(1e-6,np.hypot(tg[:,0],tg[:,1]))[:,None]
    m=wid*1.7;i0=max(0,int((P[:,0].min()-m-x0)/MPP));i1=min(PX,int((P[:,0].max()+m-x0)/MPP)+1);j0=max(0,int((P[:,1].min()-m-y0)/MPP));j1=min(PX,int((P[:,1].max()+m-y0)/MPP)+1)
    if i1<=i0 or j1<=j0:return
    X,Y=np.meshgrid(x0+(np.arange(i0,i1)+.5)*MPP,y0+(np.arange(j0,j1)+.5)*MPP);X=X.astype(np.float32);Y=Y.astype(np.float32)
    best=np.full(X.shape,1e9,np.float32);ix=np.zeros(X.shape,np.int32)
    for k in range(n):
        q=(X-P[k,0])**2+(Y-P[k,1])**2;w=q<best;best[w]=q[w];ix[w]=k
    dx=X-P[ix,0];dy=Y-P[ix,1];lat=-dx*tg[ix,1]+dy*tg[ix,0];al=S[ix]+dx*tg[ix,0]+dy*tg[ix,1];u=np.clip(al/TT,-.2,1.2)
    r=np.random.default_rng(seed+77);tab=r.random((64,256)).astype(np.float32)
    def look(a,b_):
        a=np.mod(a,63.);b_=np.mod(b_,255.);i=a.astype(int);j=b_.astype(int);fa=a-i;fb_=b_-j;return (tab[i,j]*(1-fb_)+tab[i,j+1]*fb_)*(1-fa)+(tab[i+1,j]*(1-fb_)+tab[i+1,j+1]*fb_)*fa
    thread=look(al*5,(lat/.0022)+128);clump=look(al*9+7,(lat/.011)+90)
    hw=wid*.5*(np.sqrt(np.clip(np.minimum(u/.10,(1-u)/.22),0,1)) if taper else np.ones_like(u))
    if shape is not None:hw=wid*.5*shape(u)
    edge=np.clip((hw-np.abs(lat))/(.0035+.10*wid),0,1);v=edge*(1-hair*.55+hair*.55*(.35*clump+.65*thread)*1.7)*amp;v=np.clip(v,0,1)*((al>-.01)&(al<TT+.01) if shape is None else 1)
    b_=t[ix];A,B=L[0][j0:j1,i0:i1],L[1][j0:j1,i0:i1];near=np.sqrt(best)<m
    fresh=near&((A<.06)&(v>=A));B[fresh]=b_[fresh];np.maximum(A,v,out=A)
def sole(u):
    e=np.sqrt(np.clip(1-((u-.5)/.5)**2,0,1));return np.clip(e*1.15,0,1)*(.74+.26*np.cos((u-.78)*6.2)-.10*np.exp(-((u-.40)/.12)**2))
def foot(L,x,y,h,t,ln,wd,amp,slip=.0,seed=0):
    a=np.array([[x-math.cos(h)*ln*.5,y-math.sin(h)*ln*.5],[x+math.cos(h)*ln*.5,y+math.sin(h)*ln*.5]]);stroke(L,a,[t,t+.10],wd,amp,1.35,shape=sole,seed=seed)
def along(g,ts,te,ta,tb,off,n=26):
    U=[(ta+(tb-ta)*i/(n-1)) for i in range(n)];pts=[]
    for t in U:
        u=(t-ts)/(te-ts);p=np.array(g(u));q=np.array(g(u+.004))-np.array(g(u-.004));q/=np.hypot(*q)+1e-9;pts.append(p+off*np.array([-q[1],q[0]]))
    return pts,U,q
SD=0
def dance(ts,te,g,steps,big,small,trail,wide):
    """render script"""
    global SD
    st=(te-ts)/steps
    for i in range(steps):
        a=ts+i*st;side=1 if i%2 else -1
        for L,off,(ln,wd),am in((L1,wide,big,1.0),(L2,-wide,small,.86)):
            SD+=1;o=off+side*wd*.30;pts,U,q=along(g,ts,te,a+.02,a+st*.96,o);stroke(L,pts,U,wd*R.uniform(.45,.85),trail*am*R.uniform(.7,1.25),1.35,seed=SD)
            k=len(pts)*3//4;h=math.atan2(pts[k][1]-pts[k-1][1],pts[k][0]-pts[k-1][0]);foot(L,*pts[k],h+R.uniform(-.14,.14)+side*.10,U[k]-.03,ln*R.uniform(.72,1),wd*R.uniform(.7,1),am*R.uniform(.35,.85),seed=SD+900)
for a,b_,g in IN:dance(a,b_,g,6,(.255,.088),(.205,.070),.50,.034)

SLIP=[(4.79,1),(6.07,2),(7.32,3),(8.58,4)]
for t,k in SLIP:
    a,b_,g=IN[k];c=np.array(g((t-a)/(b_-a)));rr=random.Random(k*31)
    foot(L1,c[0],c[1],rr.uniform(0,6),t-.02,.265,.095,1,seed=k*50)
    for j in range(7):
        h=rr.uniform(0,2*pi);p=c+np.array([math.cos(h),math.sin(h)])*rr.uniform(.02,.13);h2=rr.uniform(0,2*pi);tt=t+j*.055;l=rr.uniform(.10,.27);cv=rr.uniform(-1.4,1.4)
        Q=[p+l*np.array([math.cos(h2+cv*w)*w,math.sin(h2+cv*w)*w]) for w in np.linspace(0,1,12)]
        stroke(L2,Q,np.linspace(tt,tt+.13,12),rr.uniform(.045,.07),.95,1,seed=k*100+j)
        if j%2:foot(L2,*(p-.03),h2+.7,tt,.19,.068,.8,seed=k*100+j+50)

HB=[9.42,9.84,10.26,10.69,11.10,11.52,11.97,12.43,12.83,13.31,13.79]
for i in range(15):
    t=9.42+i*.31;h=math.radians(90-i*24);cc=np.array([C.x,C.y]);e=np.array([math.cos(h),math.sin(h)]);w=np.array([-e[1],e[0]])
    for L,ra,rb,wd,am in((L1,.075,.205,.040,.95),(L2,.02,.085,.034,.85)):
        Q=[cc+e*(ra+(rb-ra)*v)+w*.018*math.sin(v*3) for v in np.linspace(0,1,8)];stroke(L,Q,np.linspace(t,t+.30,8),wd,am,.7,seed=700+i)
for a,b_,g in OUT:dance(a,b_,g,8,(.270,.094),(.222,.074),.62,.046)

for a,b_,g in OUT:
    c=np.array([sum(g(i/24)[j] for i in range(24))/24 for j in(0,1)])
    for q,wd,am in((.70,.26,.42),(.36,.24,.34)):
        U=np.linspace(0,1,60);stroke(L3,[c+(np.array(g(u))-c)*q for u in U],a+U*(b_-a)+.10,wd,am,1.25,seed=int(a*10+q*100))
def image(n,ch):
    im=D.images.new(n,PX,PX,alpha=True,float_buffer=True);im.colorspace_settings.name='Non-Color';im.alpha_mode='CHANNEL_PACKED'
    im.pixels.foreach_set(np.stack(ch,-1).astype(np.float32).ravel());im.update();return im
TS=1/26.
Z1=np.zeros_like(L1[0]);im1=image('waltz_a',(L1[0],L1[1]*TS,L2[0],np.minimum(1,L2[1]*TS)));im2=image('waltz_b',(L3[0],L3[1]*TS,Z1,Z1+1))
del L1,L2,L3,Z1

fl=D.objects['木地板'];fm=fl.data.materials[0].copy();fl.data.materials[0]=fm;nt=fm.node_tree;NN=nt.nodes;LK=nt.links;P=NN['Principled BSDF']
def node(t,**k):
    n=NN.new(t)
    for a,v in k.items():setattr(n,a,v)
    return n
def math_(op,a,b_=None,c=None,clamp=False):
    n=node('ShaderNodeMath',operation=op,use_clamp=clamp)
    for i,v in enumerate((a,b_,c)):
        if v is None:continue
        if isinstance(v,(int,float)):n.inputs[i].default_value=v
        else:LK.new(v,n.inputs[i])
    return n.outputs[0]
tc=node('ShaderNodeTexCoord');mp=node('ShaderNodeMapping');mp.inputs['Scale'].default_value=(1/SPAN,1/SPAN,1);mp.inputs['Location'].default_value=(-x0/SPAN,-y0/SPAN,0);LK.new(tc.outputs['Object'],mp.inputs[0])
now=node('ShaderNodeValue');now.outputs[0].default_value=0;now.outputs[0].keyframe_insert('default_value',frame=1);now.outputs[0].default_value=26*TS;now.outputs[0].keyframe_insert('default_value',frame=781)
for l in nt.animation_data.action.layers:
    for st in l.strips:
        for cbg in st.channelbags:
            for fc in cbg.fcurves:
                for k in fc.keyframe_points:k.interpolation='LINEAR'
def layer(im):
    t=node('ShaderNodeTexImage',image=im,extension='CLIP',interpolation='Linear');LK.new(mp.outputs[0],t.inputs[0]);sp=node('ShaderNodeSeparateColor');LK.new(t.outputs[0],sp.inputs[0]);return sp.outputs,t.outputs[1]
def shown(st,bt,soft):return math_('MULTIPLY',st,math_('MULTIPLY',math_('SUBTRACT',now.outputs[0],bt),26/soft,clamp=True))
(a1,a2,a3),a4=layer(im1);(b1,b2,_),_=layer(im2)
sock=math_('MAXIMUM',shown(a1,a2,.12),shown(a3,a4,.12));hem=shown(b1,b2,.5);mark0=math_('MAXIMUM',sock,hem)

def tile(im,sc,rot):
    m=node('ShaderNodeMapping');m.inputs['Scale'].default_value=(sc,sc,1);m.inputs['Rotation'].default_value=(0,0,rot);LK.new(tc.outputs['Object'],m.inputs[0]);x=node('ShaderNodeTexImage',image=D.images[im]);LK.new(m.outputs[0],x.inputs[0]);b=node('ShaderNodeRGBToBW');LK.new(x.outputs[0],b.inputs[0]);return b.outputs[0]
def rng_(v,a,b,c=0.,d=1.):
    m=node('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP');LK.new(v,m.inputs[0])
    for i,x in enumerate((a,b,c,d)):m.inputs[i+1].default_value=x
    return m.outputs[0]
def noi(sc,det,dist=0,st=(1,1,1)):
    m=node('ShaderNodeMapping');m.inputs['Scale'].default_value=st;LK.new(tc.outputs['Object'],m.inputs[0]);x=node('ShaderNodeTexNoise');x.inputs['Scale'].default_value=sc;x.inputs['Detail'].default_value=det;x.inputs['Distortion'].default_value=dist;LK.new(m.outputs[0],x.inputs[0]);return x.outputs[0]
scr=math_('MAXIMUM',tile('scratch.png',.9,.4),math_('MULTIPLY',tile('scratch.png',.55,1.9),.8));smu=tile('smudge.png',.7,.8)
wax=noi(1.6,7,.8);patch=rng_(wax,.36,.66);pol=noi(7,4,1.2,(1,2.6,1))
gap=rng_(NN['Image Texture.002'].outputs[0],.10,.34,1,0);grime=math_('MULTIPLY',gap,rng_(noi(3.1,5),.3,.7,.35,1))
mark=math_('MULTIPLY',math_('MULTIPLY',mark0,math_('SUBTRACT',1,math_('MULTIPLY',gap,.85),clamp=True)),math_('MULTIPLY',rng_(noi(23,8,.6),.34,.62,.22,1),rng_(noi(3.7,4),.30,.62,.45,1)))
old_r=math_('ADD',math_('ADD',math_('MULTIPLY',patch,.13),math_('MULTIPLY',smu,.16)),math_('ADD',math_('MULTIPLY',scr,.30),math_('MULTIPLY',pol,.10)))

old=P.inputs['Roughness'].links[0].from_socket
LK.new(math_('ADD',math_('MULTIPLY',old,.42),math_('MULTIPLY',mark,.45),clamp=True),P.inputs['Roughness'])
P.inputs['Coat Weight'].default_value=.75;P.inputs['Coat IOR'].default_value=1.45
LK.new(math_('SUBTRACT',.75,math_('MULTIPLY',mark,.35),clamp=True),P.inputs['Coat Weight']);LK.new(math_('ADD',math_('ADD',.035,old_r),math_('MULTIPLY',mark,.62),clamp=True),P.inputs['Coat Roughness'])
cbp=node('ShaderNodeBump');cbp.inputs['Strength'].default_value=.22;cbp.inputs['Distance'].default_value=.004;LK.new(math_('ADD',math_('MULTIPLY',noi(5.5,3),1.0),math_('MULTIPLY',NN['Image Texture.002'].outputs[0],.30)),cbp.inputs['Height']);LK.new(cbp.outputs[0],P.inputs['Coat Normal'])
bc=P.inputs['Base Color'].links[0].from_socket
dk=node('ShaderNodeMix',data_type='RGBA',blend_type='MULTIPLY');dk.inputs[0].default_value=1;dk.inputs[7].default_value=(.62,.54,.47,1);LK.new(bc,dk.inputs[6])
hz=node('ShaderNodeMix',data_type='RGBA');hz.inputs[7].default_value=(.46,.40,.33,1);LK.new(dk.outputs[2],hz.inputs[6])
amt=node('ShaderNodeValue');amt.outputs[0].default_value=.30
for fr,v in((1,.26),(400,.30),(520,.34),(610,.56),(690,.74)):amt.outputs[0].default_value=v;amt.outputs[0].keyframe_insert('default_value',frame=fr)
LK.new(math_('MULTIPLY',mark,amt.outputs[0]),hz.inputs[0])
var=node('ShaderNodeMix',data_type='RGBA',blend_type='MULTIPLY');var.inputs[0].default_value=1;LK.new(hz.outputs[2],var.inputs[6]);vv=node('ShaderNodeCombineColor')
for i,(lo_,hi_) in enumerate(((.72,1.18),(.68,1.15),(.62,1.12))):LK.new(rng_(wax,.3,.7,hi_,lo_),vv.inputs[i])
LK.new(vv.outputs[0],var.inputs[7])
wh=node('ShaderNodeMix',data_type='RGBA');LK.new(math_('MULTIPLY',scr,.14),wh.inputs[0]);LK.new(var.outputs[2],wh.inputs[6]);wh.inputs[7].default_value=(.55,.47,.38,1)
dt=node('ShaderNodeMix',data_type='RGBA');LK.new(math_('MULTIPLY',grime,.85),dt.inputs[0]);LK.new(wh.outputs[2],dt.inputs[6]);dt.inputs[7].default_value=(.012,.008,.006,1);LK.new(dt.outputs[2],P.inputs['Base Color'])

def dim(prefix,keys):
    for o in D.objects:
        if o.type=='LIGHT' and o.name.startswith(prefix) and o.name!='灯_台灯.004':
            e=o.data.energy
            for fr,k in keys:o.data.energy=e*k;o.data.keyframe_insert('energy',frame=fr)
dim('灯_吊灯',((1,.42),(100,.42),(520,.40),(620,.38),(780,.36)));dim('灯_台灯',((1,.22),(520,.20),(630,.10),(780,.10)));dim('灯_画灯',((1,.14),(520,.12),(630,.05)));dim('灯_壁灯',((1,.14),(520,.12),(630,.05)))
dim('灯_门厅',((1,.4),(630,.3)));dim('灯_窗引导',((1,.3),(2,.3)))
RED=(1,.075,.050);SIL=(.86,.92,1);GRN=(.07,.55,.25)
def lamp(n,kind,col,size,ang=None,gloss=True):
    d=D.lights.new(n,kind);d.color=col;d.shadow_soft_size=size
    if ang:d.spot_size=math.radians(ang);d.spot_blend=1
    o=add(n,d);o.visible_glossy=gloss;o.rotation_mode='QUATERNION';return o
def aim(o,fr,p,l):
    o.location=p;q=(Vector(l)-Vector(p)).to_track_quat('-Z','Y')
    if o.get('_q') is not None:
        q0=Quaternion(o['_q'])
        if q.dot(q0)<0:q.negate()
    o['_q']=list(q);o.rotation_quaternion=q;o.keyframe_insert('location',frame=fr);o.keyframe_insert('rotation_quaternion',frame=fr)
def energy(o,K):
    for t,v in K:o.data.energy=v;o.data.keyframe_insert('energy',frame=1+t*30)
def gobo(o,build):
    d=o.data;d.use_nodes=True;t=d.node_tree;em=next(n for n in t.nodes if n.type=='EMISSION');build(t,em)
def skirt(rad,lobes,dps,ph0=0):
    """render script"""
    def go(t,em):
        n=lambda k,**kw:(lambda x:[setattr(x,a,v) for a,v in kw.items()] and x or x)(t.nodes.new(k));L=t.links.new
        def m(op,a,b_=None,c=None,cl=False):
            x=n('ShaderNodeMath');x.operation=op;x.use_clamp=cl
            for i,v in enumerate((a,b_,c)):
                if v is None:continue
                if isinstance(v,(int,float)):x.inputs[i].default_value=v
                else:L(v,x.inputs[i])
            return x.outputs[0]
        c=n('ShaderNodeTexCoord');s_=n('ShaderNodeSeparateXYZ');L(c.outputs['Normal'],s_.inputs[0]);X,Y,Zz=s_.outputs
        z=m('ABSOLUTE',Zz);x=m('DIVIDE',X,z);y=m('DIVIDE',Y,z);rr=m('DIVIDE',m('SQRT',m('ADD',m('MULTIPLY',x,x),m('MULTIPLY',y,y))),rad)
        v=n('ShaderNodeValue').outputs[0];v.default_value=ph0;v.keyframe_insert('default_value',frame=1);v.default_value=ph0-math.radians(dps*26);v.keyframe_insert('default_value',frame=781)
        for l in t.animation_data.action.layers:
            for st in l.strips:
                for cb_ in st.channelbags:
                    for fc in cb_.fcurves:
                        for k in fc.keyframe_points:k.interpolation='LINEAR'
        th=m('SUBTRACT',m('ARCTAN2',y,x),v)
        rim=m('ADD',m('ADD',1,m('MULTIPLY',m('SINE',m('MULTIPLY',th,lobes)),.10)),m('MULTIPLY',m('SINE',m('ADD',m('MULTIPLY',th,2),1.3)),.13))
        q=m('DIVIDE',rr,rim);edge=m('MULTIPLY',m('SUBTRACT',1.12,q),2.6,cl=True)
        fold=m('ADD',.62,m('MULTIPLY',m('SINE',m('ADD',m('MULTIPLY',th,lobes*2),m('MULTIPLY',rr,-3.2))),.38))
        body=m('ADD',m('MULTIPLY',fold,m('ADD',.35,m('MULTIPLY',q,.9))),m('MULTIPLY',m('SUBTRACT',1,q),.25))
        L(m('MULTIPLY',edge,body),em.inputs['Strength'])
    return go
red=lamp('红','SPOT',RED,.07,44,gloss=False);gobo(red,skirt(.205,5,143));grn=lamp('绿','SPOT',GRN,.08,46,gloss=False);gobo(grn,skirt(.225,4,120))
sil=lamp('银','POINT',SIL,.004,gloss=False)
def sequins(t,em):
    c=t.nodes.new('ShaderNodeTexCoord');m=t.nodes.new('ShaderNodeMapping');v=t.nodes.new('ShaderNodeTexVoronoi');v.inputs['Scale'].default_value=11;v.inputs['Randomness'].default_value=.85
    r=t.nodes.new('ShaderNodeMapRange');r.inputs[1].default_value=.24;r.inputs[2].default_value=.13;r.inputs[3].default_value=0;r.inputs[4].default_value=1
    sp=t.nodes.new('ShaderNodeSeparateColor');p=t.nodes.new('ShaderNodeMath');p.operation='POWER';p.inputs[1].default_value=2.2;q=t.nodes.new('ShaderNodeMath');q.operation='MULTIPLY'
    L=t.links.new;L(c.outputs['Normal'],m.inputs[0]);L(m.outputs[0],v.inputs['Vector']);L(v.outputs['Distance'],r.inputs[0]);L(v.outputs['Color'],sp.inputs[0]);L(sp.outputs[0],p.inputs[0]);L(p.outputs[0],q.inputs[0]);L(r.outputs[0],q.inputs[1]);L(q.outputs[0],em.inputs['Strength'])
    I=m.inputs['Rotation']
    for fr,a in((250,0),(300,.45),(400,.62),(470,.72),(560,1.4),(660,2.6),(780,3.3)):I.default_value=(.06*a,.09*a,a);I.keyframe_insert('default_value',frame=fr)
gobo(sil,sequins)

def on(th,r,z):th=math.radians(th);return (C.x+r*math.cos(th),C.y+r*math.sin(th),z)
K=[
 (0.0,(-2.490,2.275,1.008),(-2.437,2.545,.893),75,9),
 (1.2,(-2.488,2.238,1.008),(-2.437,2.508,.893),75,9),
 (2.0,(-2.490,2.150,1.022),(-2.437,2.455,.893),66,8),
 (2.5,(-2.520,2.020,1.075),(-2.480,2.400,.870),48,7),
 (3.0,(-2.580,1.860,1.200),(-2.680,2.370,.810),38,6),
 (3.6,(-2.740,1.580,1.350),(-2.350,2.280,.720),37,5),
 (4.05,(-2.300,1.300,1.270),(-1.400,1.650,.500),32,4),
 (4.6,(-1.250,1.020,1.020),(-.050,.500,.080),32,3.5)]
def ph(t):
    B=IB[1:]+[10.26,11.52,12.83]+OB+[23.2,24.7,26.2]
    for a,b_ in zip(B,B[1:]):
        if a<=t<b_:return (t-a)/(b_-a)
    return 0
for t,th,r,z,ll in((5.2,150,1.50,.80,.66),(6.0,104,1.40,.66,.66),(6.9,56,1.36,.60,.64),(7.8,8,1.36,.60,.62),(8.7,-42,1.36,.64,.60),(9.5,-84,1.28,.70,.30),(10.6,-116,1.12,.66,.10),(11.6,-140,1.12,.68,.06)):
    q=on(th+10,ll,.0);K.append((t,on(th,r,z),q,36 if t<9.5 else 40,2.8))
K+=[(12.5,(.02,-.42,.92),(.30,.45,.10),36,3.5),
 (13.2,(-.85,.40,1.02),(-1.85,1.75,.55),34,4),
 (13.9,(-2.00,1.06,1.16),(-2.60,2.10,.76),36,4),
 (14.6,(-2.74,1.66,1.27),(-2.86,2.34,.742),42,4),
 (15.5,(-2.82,1.74,1.20),(-2.865,2.42,.742),45,4),
 (16.2,(-2.56,1.56,1.22),(-2.10,2.12,.68),38,4),
 (17.0,(-1.30,1.14,1.12),(-.30,.90,.35),30,4),
 (17.9,on(118,1.66,1.05),on(100,.80,0),30,4),
 (18.8,on(62,1.75,1.36),on(50,.60,0),26,4),
 (19.7,on(2,1.62,1.82),on(0,.25,0),21,4),
 (20.6,on(-52,1.25,2.28),(1.25,0,0),17.5,3),
 (21.4,(1.20,-.62,2.62),(1.12,0,0),15.4,2),
 (22.2,(1.03,-.27,2.80),(1.02,0,0),14.3,1.4),
 (23.2,(1.00,-.14,2.86),(1.00,0,0),14,1.4),
 (24.4,(1.00,-.12,2.88),(1.00,0,0),14,1.4),
 (25.2,(1.00,-.12,2.89),(1.00,0,0),14,1.4),
 (26.0,(.90,-.21,2.895),(.90,-.09,0),14,1.4)]
cd=D.cameras.new('CAM25');cam=add('CAM25',cd);s.camera=cam;cd.sensor_width=36;cd.clip_start=.004;cd.clip_end=6000;cd.dof.use_dof=True;cd.dof.aperture_ratio=1.33;cam.rotation_mode='QUATERNION'
ts=[1+k[0]*30 for k in K];KP=[Vector(k[1]) for k in K];KL=[Vector(k[2]) for k in K];KF=[Vector((k[3],math.log(k[4]),0)) for k in K];CP={}
nz=lambda t,a,k:noise.noise((t*a+17.1,k*3.7,5.3))
def smooth(a,b_,x):x=max(0,min(1,(x-a)/(b_-a)));return x*x*(3-2*x)
yaw0=None
for fr in range(1,END+1):
    t=(fr-1)/30;p=Z._cr(KP,ts,fr);l=Z._cr(KL,ts,fr);fo=Z._cr(KF,ts,fr);d=(l-p).length
    dn=smooth(4.6,5.4,t)*(1-smooth(12.0,12.8,t))+smooth(16.6,17.6,t)*(1-smooth(20.6,22.0,t));am=dn*(1-.55*smooth(8.8,10.3,t)*(1-smooth(12.4,13.4,t)));u=ph(t)

    p+=Vector((math.cos(-2*pi*u)*.075,math.sin(-2*pi*u)*.075,-.055*math.cos(2*pi*(u-.08))))*am
    amp=min(1,d/1.2);p+=Vector((nz(t,.7,1),nz(t,.7,2),nz(t,.9,3)))*.009*amp;CP[fr]=p.copy()
    q=(l-p).to_track_quat('-Z','Y') if t<20 else None
    v=l-p;yw=math.atan2(v.y,v.x);pt=math.atan2(v.z,math.hypot(v.x,v.y))
    if yaw0 is not None:yw+=2*pi*round((yaw0-yw)/(2*pi))
    yaw0=yw
    roll=.045*am*math.sin(2*pi*u)+nz(t,.5,6)*.006
    pt+=(nz(t,1.1,4)*.006+nz(t,4,7)*.0012)*amp;yw+=(nz(t,1.0,5)*.006)*amp
    q=Quaternion((0,0,1),yw-pi/2)@Quaternion((1,0,0),pt+pi/2)@Quaternion((0,0,1),roll)
    if fr>1 and q.dot(ql)<0:q.negate()
    ql=q.copy();cam.location=p;cam.rotation_quaternion=q;cam.keyframe_insert('location',frame=fr);cam.keyframe_insert('rotation_quaternion',frame=fr)
    cd.lens=fo.x;cd.dof.aperture_fstop=math.exp(fo.y);cd.dof.focus_distance=d
    cd.shift_y=-.030*smooth(19.6,22.2,t);cd.shift_x=.034*smooth(20.4,22.2,t)
    if fr%2==1 or fr==END:cd.keyframe_insert('shift_y',frame=fr);cd.keyframe_insert('shift_x',frame=fr);cd.keyframe_insert('lens',frame=fr);cd.dof.keyframe_insert('aperture_fstop',frame=fr);cd.dof.keyframe_insert('focus_distance',frame=fr)

GP=[(12.3,(-3.15,1.55)),(12.9,(-2.75,1.35)),(13.5,(-1.75,1.12)),(14.0,(-.10,.62)),(14.2,OUT[0][2](0))]
for fr in range(1,END+1,2):
    t=(fr-1)/30
    if t<11:
        c=dancer(max(2.7,t-.13));aim(red,fr,c+Vector((.28,-.30,1.96)),c)
    if t>12.2:
        g=t-.13
        if g<14.2:q=Z._cr([Vector((*x,0)) for _,x in GP],[x for x,_ in GP],g)
        else:q=dancer(min(g,21.69))
        aim(grn,fr,q+Vector((.28,-.30,1.96)),q)
for o in(red,grn,sil):D.objects.remove(o)
for a,v in() and((1,(C.x,C.y,1.15)),(1+12.0*30,(C.x,C.y,1.15)),(1+14.0*30,(-3.30,1.95,1.10)),(1+16.5*30,(-3.30,1.95,1.10)),(1+18*30,(C.x,C.y,1.3))):key(sil,'location',a,v)

kl=lamp('花光','SPOT',(1,.86,.68),.30,105,gloss=False);aim(kl,1,(1.05,-.10,2.55),(1.25,0,0));energy(kl,[(0,0),(17.5,0),(21.8,20),(26,20)])
for nm,col,p_,sz,e in(('扫光_窗',(.60,.74,1),(-3.95,-1.35,.52),.42,420),('扫光_门厅',(1,.66,.36),(4.7,1.9,.60),.30,210)):
    o=lamp(nm,'SPOT',col,sz,74,gloss=True);aim(o,1,p_,(C.x,C.y,0));o.visible_camera=False;energy(o,[(0,e*.10),(4,e*.22),(17,e*.42),(21.5,e*1.7),(26,e*1.7)])

ph_=lamp('座机','POINT',(1,.66,.34),.05);ph_.location=(-1.95,-2.72,1.15);energy(ph_,[(0,0),(25.0,0),(25.17,60),(25.33,22),(25.5,85),(25.97,38)])

for i,y in enumerate((-1.65,1.65)):
    ld=D.lights.new('窗映','AREA');ld.shape='RECTANGLE';ld.size=1.7;ld.size_y=2.0;ld.color=(1,.80,.62) if i==0 else (.74,.83,1);lo=add('窗映',ld,(-4.40,y,1.45));lo.rotation_euler=(pi/2,0,-pi/2);lo.visible_diffuse=False;lo.visible_camera=False
    energy(lo,[(0,7),(18.5,7),(21.5,4)])

ld=D.lights.new('琴里','AREA');ld.size=.10;ld.color=(1,.70,.40);lo=add('琴里',ld,(-1.86,2.62,1.12));lo.rotation_euler=(Vector((-2.44,2.50,.90))-lo.location).to_track_quat('-Z','Y').to_euler();energy(lo,[(0,2.4),(3.0,2.0),(4.6,.6)]);lo.visible_camera=False
ld=D.lights.new('键灯','AREA');ld.size=.25;ld.color=(1,.80,.56);lo=add('键灯',ld,(-3.15,1.95,1.75));lo.rotation_euler=(Vector((-2.9,2.55,.74))-lo.location).to_track_quat('-Z','Y').to_euler();energy(lo,[(0,3.5)]);lo.visible_camera=False

import look
look.wear(1.0,skip=('人字拼','felt','烛','泡'))
look.haze(.035,box=((-2.72,1.98,.93),(-1.35,3.34,1.45)))
Z.narr('25-21_nar');Z.narr('25-21b_nar')
s.frame_set(1)
Z.finish(cam)
