import sys,os
ROOT=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..'));sys.path.insert(0,os.path.join(ROOT,'lib'))
from s23 import *
from s23 import _mat,_attr
import heapq
import numpy as np
from mathutils import Quaternion,kdtree
from look23 import look
import look as RL
from p23_summer import summer
from p23_liushen import liushen,part
from p23_tub import tub
from detail23 import dress_sill,window_frost,floor_wet,wet_marble,wear as wear23
END=420;begin(END);LK=look('day');tub(level=None);X=1.9
RB=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'滚落.json')))
PUSH,TIP,HIT,HIT2,ROLL,STOP=RB['push'],RB['tip'],RB['hit'],RB['hit2'],RB['roll'],RB['stop']
IN,CUT,OUT=216,233,254
Q=V((60,0,0))
r=rnd(2307)
NZ=lambda a,b,c:noise.noise((a,b,c))
def keyvis(o,pairs):
    for f,h in pairs:
        o.hide_render=o.hide_viewport=h;o.keyframe_insert('hide_render',frame=f);o.keyframe_insert('hide_viewport',frame=f)
    for c in fcurves(o):
        if c.data_path.startswith('hide'):
            for k in c.keyframe_points:k.interpolation='CONSTANT'
dress_sill(film=False);window_frost(snow=0);wear23();wet_marble(tub=False);floor_wet()
FROST=[o for o in D.objects if o.name.startswith('d_frost')]
for o in FROST:keyvis(o,[(0,False),(233,True)])

H=O('六神花露水_把手')
def raxis(a):return V((0,0,1)).rotation_difference(a.normalized())
def pose(f):
    """render script"""
    K=RB['rec'];i=max(0,min(len(K)-1,f-1));a=int(i);b=min(len(K)-1,a+1);u=i-a;p=V(K[a][:3]).lerp(V(K[b][:3]),u);q=Quaternion(K[a][3:]).slerp(Quaternion(K[b][3:]),u)
    if f>STOP:
        t=(f-STOP)/FPS;k=.10*math.sin(6.3*t)*math.exp(-1.5*t);ax=q@V((0,0,1));q=Quaternion(ax,k)@q;p=p+V((-ax.y,ax.x,0)).normalized()*-k*.0268
    return p,q@V((0,0,1)),q
H.rotation_mode='QUATERNION';last=None;AXE={}
def putkey(o,p,q,f,last):
    if last and q.dot(last)<0:q.negate()
    o.location=p;o.rotation_quaternion=q;o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_quaternion',frame=f);return q.copy()
LQ=link(D.objects.new('液_把手',None));LQ.rotation_mode='QUATERNION';l2=None
def flat(a):y=V((0,0,1)).cross(a).normalized();z=a.cross(y);return Matrix((a,y,z)).transposed().to_quaternion()
for f in range(0,CUT):
    p,a,q=pose(f);last=putkey(H,p,q,f,last)
    if f>=HIT:l2=putkey(LQ,p,flat(a),f,l2)
pA,aA,qA=pose(CUT);XC=pA+aA*.107;DX=V((XC.x-4.0345,XC.y-1.6823,0));NN=V((aA.y,-aA.x,0)).normalized();MO=pA+aA*.166;SHIFT=Q-V((MO.x,MO.y,.0002))
IB=lambda l,n,z:(pA.x+aA.x*l+NN.x*n,pA.y+aA.y*l+NN.y*n,z)
IQ=lambda x,y,z:(MO.x+x,MO.y+y,z)
for o,q in((H,qA),(LQ,flat(aA))):
    for f in(CUT-.52,CUT-.48,END+1):putkey(o,pA+(SHIFT if f>CUT-.5 else V((0,0,0))),q,f,o.rotation_quaternion)
for o in(H,LQ):interp(o)
def com(f):p,a,_=pose(f);return p+a*.07
for o in list(D.collections['六神花露水'].objects):
    if o.type in('MESH','FONT'):hide(o.name)
hide('花露水_倒地',True);BT=liushen(fill=.66,cap='loose');BT.parent=H
key(BT,'["fill"]',[(1,.66),(ROLL-3,.66),(STOP,.47),(IN,.36),(END,.33)])
for f in range(PUSH,CUT+1,2):
    z=lambda f0,a,w,k:a*math.sin((f-f0)/FPS*w)*math.exp(-(f-f0)/FPS*k) if f>f0 else 0
    BT['slosh_x']=z(PUSH,.05,17,2)+z(HIT,.22,21,2.2)+z(HIT2,-.14,21,2);BT['slosh_y']=z(PUSH,.04,14,2)+z(HIT,-.16,24,2.4)+z(STOP,.05,9,.9);[BT.keyframe_insert(k,frame=f) for k in('["slosh_x"]','["slosh_y"]')]
O('绿瓶_透光').data.energy=.55;key(O('绿瓶_透光').data,'energy',[(PUSH,.55),(TIP,.0)])
import bmesh

cap=part(BT,'盖');cm=cap.data.copy();cm.transform(Matrix.Translation((0,0,-.0127)));CP=link(D.objects.new('崩开的盖',cm));CP.rotation_mode='QUATERNION';keyvis(cap,[(0,False),(HIT+1,True)]);born(CP,HIT+1)
p,a,_=pose(HIT);c0=p+a*.162;FP=XC+V((.215,.145,0));PT=[(HIT,c0,0),(HIT+10,c0.lerp(FP,.34)*1,.136),(HIT+17,c0.lerp(FP,.52),.067),(HIT+66,FP,0)];[setattr(q[1],'z',.0171) for q in PT[1:]];l3=None
for f in range(HIT,HIT+67):
    for (fa,A,_),(fb,B,h) in zip(PT,PT[1:]):
        if fa<=f<=fb:u=(f-fa)/(fb-fa);u=u if fb<HIT+66 else 1-(1-u)**2;c=A.lerp(B,u);c.z+=4*h*u*(1-u);break
    ax=raxis(a).slerp(raxis(V((.88,.32,.0))),sm((f-HIT)/17));l3=putkey(CP,c,ax@Quaternion((0,0,1),(c0-c).length/.0155*(1 if f>HIT+10 else 1.6)),f,l3)
interp(CP)

def flood(name,x0,x1,y0,y1,z,res,src,cost,mat):
    nx,ny=int((x1-x0)/res),int((y1-y0)/res);P=[(x0+(x1-x0)*i/nx,y0+(y1-y0)*j/ny) for j in range(ny+1) for i in range(nx+1)];W=nx+1;INF=9e9;C_=[cost(*p) for p in P];Dm=[INF]*len(P);q=[]
    for sx,sy,d in src:
        i=round((sx-x0)/(x1-x0)*nx)+W*round((sy-y0)/(y1-y0)*ny);Dm[i]=d;q.append((d,i))
    heapq.heapify(q);NB=[(a,b,math.hypot(a,b)*res) for a in(-2,-1,0,1,2) for b in(-2,-1,0,1,2) if (a or b) and math.gcd(a,b)==1]
    while q:
        d,i=heapq.heappop(q)
        if d>Dm[i]:continue
        x,y=i%W,i//W
        for a,b,l in NB:
            u,w=x+a,y+b
            if 0<=u<W and 0<=w<=ny:
                k=w*W+u;e=d+l*.5*(C_[i]+C_[k])
                if e<Dm[k]-1e-9:Dm[k]=e;heapq.heappush(q,(e,k))
    for _ in range(2):Dm=[(Dm[i]*2+Dm[max(0,i-1)]+Dm[min(len(P)-1,i+1)]+Dm[max(0,i-W)]+Dm[i+W if i+W<len(P) else i])/6 for i in range(len(P))]
    me=D.meshes.new(name);me.from_pydata([(*p,z) for p in P],[],[(j*W+i,j*W+i+1,(j+1)*W+i+1,(j+1)*W+i) for j in range(ny) for i in range(nx)]);A=me.attributes.new('D','FLOAT','POINT');A.data.foreach_set('value',Dm);me.materials.append(mat);me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));return link(D.objects.new(name,me))
def mat_flood(name,tint,far,rim=.016,rip=.35):
    m,t,N,L=_mat(name);o=N('ShaderNodeOutputMaterial');T=_attr(N,'T');at=N('ShaderNodeAttribute');at.attribute_name='D'
    def mth(op,a,b=None,c=None):
        q=N('ShaderNodeMath');q.operation=op
        for i,x in enumerate((a,b,c)):
            if x is None:continue
            if isinstance(x,(int,float)):q.inputs[i].default_value=x
            else:L(x,q.inputs[i])
        return q.outputs[0]
    d=mth('SUBTRACT',T,at.outputs['Fac']);mr=N('ShaderNodeMapRange');mr.interpolation_type='SMOOTHERSTEP';mr.inputs[1].default_value=-.001;mr.inputs[2].default_value=rim;L(d,mr.inputs[0]);h=mr.outputs[0]
    g=N('ShaderNodeNewGeometry');no=N('ShaderNodeTexNoise');no.noise_dimensions='4D';no.inputs['Scale'].default_value=22;no.inputs['Detail'].default_value=2;L(g.outputs['Position'],no.inputs['Vector'])
    for f in(1,END):no.inputs['W'].default_value=f/FPS*.55;no.inputs['W'].keyframe_insert('default_value',frame=f)
    interp(t);hh=mth('MULTIPLY_ADD',no.outputs[0],rip,mth('MULTIPLY',h,2.2));b=N('ShaderNodeBump');b.inputs['Strength'].default_value=1;b.inputs['Distance'].default_value=.0016;L(hh,b.inputs['Height'])
    mc=N('ShaderNodeMix');mc.data_type='RGBA';mc.inputs[6].default_value=(*tint,1);mc.inputs[7].default_value=(*far,1);m2=N('ShaderNodeMapRange');m2.inputs[1].default_value=.15;m2.inputs[2].default_value=.9;L(at.outputs['Fac'],m2.inputs[0]);L(m2.outputs[0],mc.inputs[0])
    m3=N('ShaderNodeMix');m3.data_type='RGBA';m3.inputs[6].default_value=(1,1,1,1);L(h,m3.inputs[0]);L(mc.outputs[2],m3.inputs[7]);tr=N('ShaderNodeBsdfTransparent');L(m3.outputs[2],tr.inputs[0]);gl=N('ShaderNodeBsdfGlossy');gl.inputs['Roughness'].default_value=.012;gl.inputs['Color'].default_value=(1,1,1,1);L(b.outputs[0],gl.inputs['Normal']);fr=N('ShaderNodeFresnel');fr.inputs[0].default_value=1.40;L(b.outputs[0],fr.inputs['Normal'])
    lp=N('ShaderNodeLightPath');ff=mth('MULTIPLY',fr.outputs[0],mth('SUBTRACT',1,lp.outputs['Is Shadow Ray']));ff=mth('MULTIPLY',ff,mth('GREATER_THAN',d,0));mx=N('ShaderNodeMixShader');L(ff,mx.inputs[0]);L(tr.outputs[0],mx.inputs[1]);L(gl.outputs[0],mx.inputs[2]);L(mx.outputs[0],o.inputs[0]);return m
G_=.4310
def grout(x,y):
    u=(x-y-3.082)/G_;v=(x+y-5.691)/G_;return min(abs(u-round(u)),abs(v-round(v)))*G_/math.sqrt(2)
def cf(x,y):return (.30 if grout(x,y)<.0065 else 1)*(1+.85*NZ(x*6,y*6,3)+.5*NZ(x*19,y*19,7))
mouth=pA+aA*.166
GW=mat_flood('绿水',(.46,.86,.52),(.74,.94,.82),rim=.010)
W1=flood('绿水',max(3.47,mouth.x-.55),mouth.x+.60,mouth.y-.75,mouth.y+.45,.0026,.0034,[(mouth.x,mouth.y,0)],cf,GW)
def swell(o,h=.0021,edge=.0075):
    g=D.node_groups.new('水厚','GeometryNodeTree');g.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');g.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry');N,L=g.nodes.new,g.links.new;gi,go=N('NodeGroupInput'),N('NodeGroupOutput');A=N('GeometryNodeInputNamedAttribute');A.data_type='FLOAT';A.inputs['Name'].default_value='D';T=N('ShaderNodeValue');T.name='T'
    def m(op,a,b=None):
        q=N('ShaderNodeMath');q.operation=op;q.use_clamp=op=='DIVIDE'
        for i,x in enumerate((a,b)):
            if x is not None:(setattr(q.inputs[i],'default_value',x) if isinstance(x,(int,float)) else L(x,q.inputs[i]))
        return q.outputs[0]
    e=m('DIVIDE',m('SUBTRACT',T.outputs[0],A.outputs['Attribute']),edge);k=m('SUBTRACT',1,e);z=m('MULTIPLY',m('SQRT',m('SUBTRACT',1,m('MULTIPLY',k,k))),h);c=N('ShaderNodeCombineXYZ');L(z,c.inputs[2]);sp=N('GeometryNodeSetPosition');L(gi.outputs[0],sp.inputs['Geometry']);L(c.outputs[0],sp.inputs['Offset']);L(sp.outputs[0],go.inputs[0]);q=o.modifiers.new('水厚','NODES');q.node_group=g;return T.outputs[0]
WT=swell(W1)
K=[]
for f in range(ROLL-3,CUT,3):
    s=(f-ROLL+3)/FPS;K.append((f,.235*(1-math.exp(-s*.52))+.010*max(0,math.sin(s*7.5))*math.exp(-s*.3)+.008*s))
K=[(1,-.05),(ROLL-3,-.004)]+K[1:];prop(W1,'T',K,'LINEAR');skey(WT,K);interp(WT.id_data);born(W1,ROLL-3,CUT)
clear=mat_water('splash',(.93,.985,.975))
def pw(K,f):
    f=max(K[0][0],min(K[-1][0],f));return next(a[1]+(b[1]-a[1])*sm((f-a[0])/(b[0]-a[0])) for a,b in zip(K,K[1:]) if a[0]<=f<=b[0])

GX,GY=560,150;gx=np.linspace(3.805,4.62,GX+1);gy=np.linspace(2.9005,3.115,GY+1);XX,YY=np.meshgrid(gx,gy)
def film(f):
    xf=float(np.interp(f,[1,8,16,24,34,46],[4.255,4.130,4.015,3.945,3.885,3.850]));t=f/30
    edge=xf+.020*np.sin(YY*31+.7+t*.5)+.010*np.sin(YY*74+2.1-t*.8)+.0035*np.sin(YY*171+t)+.7*np.clip(YY-3.03,0,1)
    d=XX-edge
    for cx,cy,rr in((4.075,2.965,.034),(4.105,2.965,.012),(4.165,2.98,.026),(4.305,3.05,.027),(4.43,3.045,.021)):
        d=d-.020*np.exp(-((YY-cy)/rr)**2)*np.exp(-np.clip(cx-XX,0,1)/.05)*(XX<cx+rr)
    d=np.minimum(d,(YY-2.9005)+.0003)
    e=np.clip(d/.0065,0,1);h=.0031*np.sqrt(np.clip(1-(1-e)**2,0,1))*(1+.10*np.sin(XX*60-t*9+YY*22)+.06*np.sin(XX*143+YY*91-t*13))
    p,a,_=pose(min(f,TIP));q=np.hypot(XX-p.x,YY-p.y)-.0262
    if f<TIP+2:h=h+np.where(e>0,.0016*np.exp(-np.clip(q,0,1)/.0028)*e,0)
    z=.80385+np.where(d>0,h,-.0020);return np.stack([XX,YY,z],-1).reshape(-1,3).astype(np.float32)
W_=GX+1;me=D.meshes.new('水膜');jj,ii=np.meshgrid(np.arange(GY),np.arange(GX),indexing='ij');b0=(jj*W_+ii).ravel();me.from_pydata(film(1).tolist(),[],np.stack([b0,b0+1,b0+W_+1,b0+W_],-1).tolist());me.materials.append(clear);me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));FO_=link(D.objects.new('水膜',me));FO_.shape_key_add(name='b')
for f in range(1,47):
    k=FO_.shape_key_add(name='f%d'%f);k.data.foreach_set('co',film(f).ravel())
    for g,x in((f-1,0),(f,1),(f+1,0 if f<46 else 1)):k.value=x;k.keyframe_insert('value',frame=g)
interp(me.shape_keys);born(FO_,1,110)
drops=[blob('dr%d'%i,[((0,0,0),.0045),((.002*i,.001,.004),.003)],clear,.0014) for i in range(3)]
for q in drops:q.hide_render=q.hide_viewport=True
for i in range(15):
    x=r.choice([3.90,3.98,4.03,4.08])+r.uniform(-.03,.03);f0=int(16+75*r.random()**1.6);o=link(D.objects.new('滴',drops[i%3].data));s=r.uniform(.32,.62);o.scale=(s,s*.75,s*1.35)
    for f in range(f0-6,f0+13):
        t=max(0,(f-f0)/FPS);o.location=(x,2.897,.800-.004*sm((f-f0+6)/6)-4.9*t*t);o.keyframe_insert('location',frame=f)
    interp(o);born(o,f0-6,f0+12)

green=mat_water('greendrop',(.45,.9,.55));gd=blob('gd',[((0,0,0),.005),((.003,.001,0),.004)],green,.0014);gd.hide_render=gd.hide_viewport=True
for i in range(26):
    f0=HIT+1 if i<14 else HIT2+1;p,a,_=pose(f0);p=p+a*.15;an=r.uniform(0,6.28);sp=r.uniform(.25,.9);v=V((math.cos(an)*sp,math.sin(an)*sp-.35,r.uniform(.5,1.5)));o=link(D.objects.new('绿滴',gd.data));s=r.uniform(.3,1);p.z=.03;x=V((s,s,s))
    for f in range(f0,f0+14):
        t=(f-f0)/FPS;q=p+v*t+V((0,0,-4.9*t*t))
        if q.z<.004:q.z=.0035;o.scale=(s*1.8,s*1.8,s*.35);o.location=q;o.keyframe_insert('location',frame=f);o.keyframe_insert('scale',frame=f);break
        o.scale=x;o.location=q;o.keyframe_insert('location',frame=f);o.keyframe_insert('scale',frame=f)
    interp(o);born(o,f0)

s_=[];NS,NR=14,10
for i in range(NS+1):
    u=i/NS;c=V((.026*u,0,-.0050-.0178*u*u));w=.0085*(1-.25*math.sin(u*3.1))+.012*u**3;h=.0042*(1-.45*u)
    for j in range(NR):t=6.2832*j/NR;s_.append((c.x,c.y+w*math.cos(t),c.z+h*math.sin(t)))
me=D.meshes.new('吐水');me.from_pydata(s_,[],[(i*NR+j,i*NR+(j+1)%NR,(i+1)*NR+(j+1)%NR,(i+1)*NR+j) for i in range(NS) for j in range(NR)]+[tuple(range(NR)),tuple(range(NS*NR,NS*NR+NR))]);me.materials.append(green);me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));SP=link(D.objects.new('吐水',me),LQ);SP.location=(.1655,0,0)
for f in range(ROLL,CUT+1,2):
    g=max(0,math.sin((f-ROLL+3)/FPS*7.5));k=.55+.45*g;k*=1-.45*sm((f-ROLL)/140);SP.scale=(.85+.15*g,k,k);SP.keyframe_insert('scale',frame=f)
born(SP,ROLL,CUT)

A,B=IN+7,CUT;W=S.world.node_tree.nodes;skey(W['日'].inputs['Strength'],[(A,W['日'].inputs['Strength'].default_value),(B-1,.3*W['日'].inputs['Strength'].default_value),(B,0)])
key(O('太阳').data,'energy',[(A,O('太阳').data.energy),(B,.3*O('太阳').data.energy)])
for n_,l in LK.items():
    if n_!='太阳':e=l.data.energy;key(l.data,'energy',[(A,e),(B,.3*e)])
def flatmat(name,c):
    m,t,N,L=_mat(name);o=N('ShaderNodeOutputMaterial');e=N('ShaderNodeEmission');e.inputs[0].default_value=(*c,1);L(e.outputs[0],o.inputs[0]);return m

wm=flatmat('水里的窗',(.72,.86,1));wm.node_tree.nodes['Emission'].inputs[1].default_value=4;skey(wm.node_tree.nodes['Emission'].inputs[1],[(A,4),(B,1.2)])
for a,b,c_,d_ in((3.60,3.81,.10,.40),(3.84,4.06,.10,.40),(3.60,3.81,.43,.80),(3.84,4.06,.43,.80)):
    me=D.meshes.new('水里的窗');me.from_pydata([(a,2.72,c_),(b,2.72,c_),(b,2.72,d_),(a,2.72,d_)],[],[(0,1,2,3)]);me.materials.append(wm);o=link(D.objects.new('水里的窗',me));o.visible_camera=o.visible_diffuse=o.visible_transmission=o.visible_shadow=o.visible_volume_scatter=False;born(o,HIT,CUT)

SM_=summer(at=tuple(Q),f0=CUT,f1=END);TIPC=V(SM_['火头']);NL=O(SM_['灯泡'])
EM_=TIPC-SHIFT
PATH=[(1,(4.225,2.655,1.000)),(20,(4.155,2.595,.985)),(34,(4.06,2.45,.955)),(42,(4.02,2.30,.88)),(48,(4.02,1.78,.60)),(53,(4.03,1.56,.30)),(60,(4.05,1.35,.15)),(70,(4.09,1.10,.10)),(84,(4.14,.94,.086)),(104,(4.20,.90,.080)),(140,(4.25,1.0,.070))]
PATH=[(f,tuple(V(p)+DX*sm((f-42)/14))) for f,p in PATH]+[(170,(3.87,1.62,.057)),(195,IB(.030,.250,.046)),(208,IB(.018,.085,.039)),(IN,IB(.017,.032,.0365)),(223,IB(.024,.006,.0375)),(CUT,IB(.060,0,.0380)),(246,IB(.128,0,.0340)),(OUT,IB(.166,0,.0315)),(262,IQ(.040,-.012,.034)),(284,IQ(.058,-.165,.052)),(320,IQ(.015,-.330,.088)),(365,IQ(.050,-.260,.082)),(END,IQ(.225,-.075,.066))]
vv=lambda L:[(f,V(p)) for f,p in L];ff=lambda L:[(f,float(p)) for f,p in L]

bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=1,radius=.0045);SM=D.meshes.new('雪');bm.to_mesh(SM);bm.free();SW=mat_solid('雪片',(.9,.95,1),rough=.8);SM.materials.append(SW)
for i in range(230):
    y=r.uniform(3.4,7);w=(y-3)*.6;x,z0=r.uniform(3.9-w,5.4+w),r.uniform(0,4.6);v=r.uniform(.45,.8);o=link(D.objects.new('雪',SM));o['a']=1.0;s=r.uniform(.6,1.5);o.scale=(s,s,s*.6);sd=i*1.3
    for f in range(0,CUT+7,6):
        z=.3+(z0-v*f/FPS)%4.6;o.location=(x+.18*NZ(sd,f*.012,0),y+.18*NZ(sd,f*.012,9),z);o.keyframe_insert('location',frame=f)
        if (z0-v*(f+6)/FPS)%4.6>(z0-v*f/FPS)%4.6:o.scale=(0,0,0)
        else:o.scale=(s,s,s*.6)
        o.keyframe_insert('scale',frame=f)
    interp(o);born(o,0,CUT)
TW=tub_water(res=.014,amp=.0011);born(TW,1)
hide('浴室_蒸汽')

TO2=[(104,tuple(V((4.03,1.69,.045))+DX)),(140,tuple(V((4.04,1.71,.05))+DX)),(170,IB(.085,0,.034)),(195,IB(.050,0,.033)),(208,IB(.046,-.010,.035)),(IN,IB(.060,-.030,.037)),(223,IB(.110,-.016,.036)),(CUT,IB(.190,0,.0330)),(246,IQ(.150,.030,.030)),(OUT,IQ(.260,.075,.030)),(262,IQ(.265,.085,.028)),(284,IQ(.165,.080,.030)),(320,IQ(.092,.065,.036)),(365,IQ(.170,.085,.034)),(END,tuple(EM_+V((0,0,.0054))))]
MMk=[(1,34),(20,38),(34,37),(48,36),(53,46),(60,54),(70,60),(104,65),(140,62),(170,54),(195,40),(208,30),(IN,24),(CUT,18),(OUT,20),(262,24),(284,30),(320,36),(365,42),(END,58)]
FO=[(104,tuple(V((4.03,1.67,.045))+DX)),(170,IB(.09,.027,.035)),(195,IB(.05,.027,.035)),(208,IB(.04,.02,.033)),(IN,IB(.07,0,.030)),(223,IB(.11,0,.028)),(CUT,IB(.160,0,.030)),(246,IQ(.12,.03,.02)),(OUT,tuple(EM_)),(END,tuple(EM_))]
FS=[(1,5),(48,4),(70,7),(104,10),(170,8),(195,8),(208,9),(IN,10),(CUT,9),(OUT,5.6),(284,4),(END,3.6)]
keys=[]
for f in sorted(set(range(1,186,3))|set(range(186,END,6))|{END}):
    a=catmull(vv(PATH),f)
    u=sm((f-STOP+14)/28);lag=com(max(1,f-.4)) if f>TIP else V((4.05,2.95,.838)).lerp(V((3.985,2.95,.858)),sm((f-1)/20))
    to,fo=lag.lerp(catmull(vv(TO2),f),u),(com(f)+V((0,-.02,0))).lerp(catmull(vv(FO),f),u)
    keys.append(dict(f=f,at=a,to=to,focus=fo,mm=catmull(ff(MMk),f),fstop=catmull(ff(FS),f),roll=5*math.exp(-((f-CUT)/16)**2)-3*math.exp(-((f-48)/9)**2)))
cam=camera(keys,hand=.55,seed=7)
for fc in fcurves(cam):
    if fc.data_path=='location':
        d_=SHIFT[fc.array_index];a,b=fc.evaluate(CUT-.52),fc.evaluate(CUT-.48)+d_
        for k in fc.keyframe_points:
            if k.co[0]>=CUT:k.co[1]+=d_;k.handle_left[1]+=d_;k.handle_right[1]+=d_
        for x,y in((CUT-.52,a),(CUT-.48,b)):fc.keyframe_points.insert(x,y).interpolation='LINEAR'
        fc.update()
NL.data.color=(1,.63,.33);e=NL.data.energy*2.2;key(NL.data,'energy',[(CUT,.7*e),(CUT+10,e*1.15),(OUT+20,e),(390,e),(411,0)]);
for ob,pth,lo in((O(SM_['红光']).data,'energy',.06),(next(o for o in D.objects if o.name.startswith('夏_蚊香') and 'glow' in o),'glow',.9)):
    for c in fcurves(ob):
        if c.data_path.strip('[]"')==pth:
            for k in c.keyframe_points:m_=1-(1-lo)*sm((k.co[0]-388)/26);k.co[1]*=m_;k.handle_left[1]*=m_;k.handle_right[1]*=m_
            c.update()
prop(SM_,'远窗',[(CUT,.5),(CUT+14,1),(388,1),(411,0)])
KEEP=set(BT.children)|{BT,H,cam}
for o in list(S.objects):
    if o in KEEP or o.type in('EMPTY','CAMERA') or o.location.x>50 or o.matrix_world.translation.x>50 or o.hide_render:continue
    if any(c.data_path=='hide_render' for c in fcurves(o)):continue
    keyvis(o,[(0,False),(CUT,True)])

rb=rnd(88);BB=[]
for i in range(64):
    l=rb.uniform(.052,.128);c=(1 if rb.random()<.6 else -1)*(.0225-max(0,l-.105)*.45)*(1-.5*rb.random()**3);q=.0005+.0021*rb.random()**2.6;BB.append((l,c*(1-q/.03),q))
bm=bmesh.new()
for l,c,q in BB:
    for rr in(q,q*.965):
        g=bmesh.ops.create_icosphere(bm,subdivisions=3,radius=rr,matrix=Matrix.Translation(V(IB(l,c,.0224+.45*q))));
        if rr<q:bmesh.ops.reverse_faces(bm,faces=list({f for v_ in g['verts'] for f in v_.link_faces}))
for f in bm.faces:f.smooth=True
me=D.meshes.new('六神_浮泡');bm.to_mesh(me);bm.free();me.materials.append(mat_water('六神_浮泡',(.97,1,.98)));o=link(D.objects.new('六神_浮泡',me));o.location=(0,0,0)
for f,d_ in((CUT-1,V((0,0,0))),(CUT,SHIFT)):o.location=d_;o.keyframe_insert('location',frame=f)
for c in fcurves(o):
    for k in c.keyframe_points:k.interpolation='CONSTANT'
born(o,186)

RL.wear(1.0,skip=('六神','浴缸','搪瓷','萤','月','山','树影','灯火','蕉'))
RL.haze(.012,box=((3.47,.06,.012),(7.04,2.98,2.88)),color=(.90,.97,1))
cam.data.clip_start=.0005
