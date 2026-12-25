import faulthandler;faulthandler.dump_traceback_later(70,exit=True)
import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','lib17')); import s17lib; from s17lib import *
import s17lib; s17lib.SQUEEZE=450/630; F=s17lib.F
import bmesh
from mathutils.bvhtree import BVHTree

start(450,lid=0,cart_dressed=True,hearse=False)
hide(D.collections['CASKET_WATERDROPS'].all_objects) if 'CASKET_WATERDROPS' in D.collections else None
R=random.Random(1708)
def smooth(a,b,x): return ease((x-a)/(b-a))

deps=bpy.context.evaluated_depsgraph_get()
def bvh(o):
    e=o.evaluated_get(deps);me=e.to_mesh();v=[o.matrix_world@p.co for p in me.vertices];f=[tuple(p.vertices) for p in me.polygons];e.to_mesh_clear();return BVHTree.FromPolygons(v,f)
SH=bvh(ob('LID_HEAD_SHELL'))
def surf(x,y):
    h=SH.ray_cast(Vector((x,y,2)),Vector((0,0,-1)))
    if h[0] is None: return None,None
    n=h[1];return h[0],(n if n.z>0 else -n)
CX,CY=-1.352,5.86; C,N0=surf(CX,CY)
U=Vector((-N0.z,0,N0.x)).normalized()
def on(s,v):
    return surf(CX+U.x*v,CY+s)
W_=.0088; VT,VB,HV,HL,HR=.036,-.034,.011,-.0255,.0245

T0,T1,T2,T3=4.5,5.85,6.35,7.4
def vend(t): return VT+(VB-VT)*smooth(T0+.12,T1,t)
def hend(t): return HL+(HR-HL)*smooth(T2+.10,T3,t)

BX0=CX+U.x*(VB-.0085)
path=[];x=BX0
while x<-1.199:
    y=CY+.0006+.0016*math.sin((x-BX0)*90)*min(1,(x-BX0)/.02);h=surf(x,y)
    if h[0] is None: break
    path.append((x,y,h[0].z,h[1]));x+=.0015
B0,B1=8.0,11.15
def run(t):
    k=[(B0,0),(8.5,.05),(8.75,.055),(9.35,.27),(9.6,.285),(10.25,.62),(10.45,.64),(B1,1)]
    if t<=B0: return 0
    if t>=B1: return 1
    for (a,p),(b,q) in zip(k,k[1:]):
        if t<=b: return p+(q-p)*((t-a)/(b-a))**1.25
def pathx(u): return path[min(len(path)-1,int(u*(len(path)-1)))]

class E:
    """render script"""
    def __init__(s,k): s.k=k
    def _(a,op,b=None,c=None):
        n=NT.nodes.new('ShaderNodeMath');n.operation=op
        for i,q in enumerate((a,b,c)):
            if q is None: continue
            if isinstance(q,E): NT.links.new(q.k,n.inputs[i])
            else: n.inputs[i].default_value=q
        return E(n.outputs[0])
    def __add__(a,b): return a._('ADD',b)
    def __sub__(a,b): return a._('SUBTRACT',b)
    def __mul__(a,b): return a._('MULTIPLY',b)
    __radd__=__add__;__rmul__=__mul__
    def __rsub__(a,b): return E.v(b)._('SUBTRACT',a)
    @staticmethod
    def v(x,name=None):
        n=NT.nodes.new('ShaderNodeValue');n.outputs[0].default_value=x
        if name: n.name=name
        return E(n.outputs[0])
    def ss(a,lo,hi):
        n=NT.nodes.new('ShaderNodeMapRange');n.interpolation_type='SMOOTHSTEP';NT.links.new(a.k,n.inputs['Value'])
        for nm,q in(('From Min',lo),('From Max',hi)):
            if isinstance(q,E): NT.links.new(q.k,n.inputs[nm])
            else: n.inputs[nm].default_value=q
        return E(n.outputs[0])
def anim(e,fn,t0,t1):
    s=e.k
    for f in range(F(t0)-1,F(t1)+2): s.default_value=fn((f-1)/FPS);s.keyframe_insert('default_value',frame=f)
def noise(vec,scale,detail=2,rough=.5):
    n=NT.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=detail;n.inputs['Roughness'].default_value=rough;NT.links.new(vec,n.inputs['Vector']);return E(n.outputs[0])
def comb(x,y,z):
    n=NT.nodes.new('ShaderNodeCombineXYZ')
    for i,q in enumerate((x,y,z)):
        if isinstance(q,E): NT.links.new(q.k,n.inputs[i])
        else: n.inputs[i].default_value=q
    return n.outputs[0]
import numpy as np
def vn(h,w,cell,seed,octv=1):
    g=np.random.default_rng(seed);o=np.zeros((h,w),np.float32);amp=1;tot=0
    for k in range(octv):
        c=max(1.01,cell/2**k);a=g.random((int(h/c)+3,int(w/c)+3)).astype(np.float32);yy=np.arange(h)/c;xx=np.arange(w)/c;y0=yy.astype(int);x0=xx.astype(int);fy=(yy-y0)[:,None];fx=(xx-x0)[None];fy=fy*fy*(3-2*fy);fx=fx*fx*(3-2*fx)
        o+=amp*((a[y0][:,x0]*(1-fx)+a[y0][:,x0+1]*fx)*(1-fy)+(a[y0+1][:,x0]*(1-fx)+a[y0+1][:,x0+1]*fx)*fy);tot+=amp;amp*=.5
    return (o/tot).astype(np.float32)
def sstep(x,a,b): q=np.clip((x-a)/(b-a),0,1);return q*q*(3-2*q)
def image(name,chan,flt):
    h,w=chan[0].shape;im=D.images.new(name,w,h,alpha=True,float_buffer=flt,is_data=True);im.alpha_mode='CHANNEL_PACKED';px=np.ones((h,w,4),np.float32)
    for i,c in enumerate(chan): px[...,i]=c
    im.pixels.foreach_set(px.ravel());im.update();im.pack();return im

IY0,IY1,IX0,IX1=CY-.08,CY+.08,-1.42,-1.19;iw,ih=1600,2300
gy=(IY0+(np.arange(iw)+.5)/iw*(IY1-IY0)).astype(np.float32);gx=(IX0+(np.arange(ih)+.5)/ih*(IX1-IX0)).astype(np.float32)
prof=[(q[0].x,q[0].z) for q in (surf(-1.42+i*.002,CY)[0:1] for i in range(112)) if q[0] is not None];zz=np.interp(gx,[a for a,b in prof],[b for a,b in prof])
vv=((gx-C.x)*U.x+(zz-C.z)*U.z)[:,None]+(vn(ih,iw,120,1)-.5)*.0022;ss_=(gy-CY)[None,:]+(vn(ih,iw,170,2)-.5)*.0030
wob=(vn(ih,iw,46,3,3)-.5)*.0038
q=np.clip(vv,VB,VT);dv=np.hypot(ss_,vv-q)+wob-W_*(1+.10*np.sin((q-VT)*70)); ts=np.linspace(T0-.1,T1+.1,60);tv=np.interp(-q,[-vend(a) for a in ts],ts)
sl=ss_*1.0;q2=np.clip(sl,HL,HR);dh=np.hypot(vv-HV+ss_*.06,sl-q2)+wob-W_*(.95+.10*np.sin((q2-HL)*95+1));ts=np.linspace(T2-.1,T3+.1,60);th=np.interp(q2,[hend(a) for a in ts],ts)
d_=np.minimum(dv,dh);T_=np.where(dv<.0012,tv,th);cl=1-sstep(d_,-.0012,.0010)
xx=gx[:,None];tyy=gy[None]-(CY+.0006)-.0016*np.sin((xx-BX0)*90)*np.clip((xx-BX0)/.02,0,1);d3=np.abs(tyy)-.0019+(vn(ih,iw,34,4,2)-.5)*.0014;tr_=(1-sstep(d3,-.0006,.0006))*sstep(np.broadcast_to(xx,d3.shape),BX0-.003,BX0+.001)
ts=np.linspace(B0,B1,240);tb=np.interp(gx,[pathx(run(a))[0] for a in ts],ts)[:,None]
T_=np.where((tr_>cl)|((dv>.0012)&(dh>.0012)&(np.abs(tyy)<.004)&(xx>BX0)),np.broadcast_to(tb,T_.shape),T_)
rm_=np.exp(-((d_-.0011)/.0008)**2)*(.35+.9*vn(ih,iw,22,5))*(1-tr_)+.5*np.exp(-((d3-.0007)/.0005)**2)*(xx>BX0+.002)*(cl<.2)
fv=np.clip((np.abs(vn(ih,iw,9,6)-.5)*0+np.repeat(vn(1,iw,13,7,2),ih,0))-.5,0,1)*1.6;fh=np.clip(np.repeat(vn(ih,1,13,8,2),iw,1)-.5,0,1)*1.6;film=np.where(dh<0,fh,fv)*vn(ih,iw,90,9)
IM=image('S17_cross_time',(T_,np.maximum(cl,tr_),rm_,film),True)
m=ob('LID_HEAD_SHELL').data.materials[0].copy();m.name='S17_bronze_fogged';NT=m.node_tree
clean=next(n for n in NT.nodes if n.type=='BSDF_PRINCIPLED');out=next(n for n in NT.nodes if n.type=='OUTPUT_MATERIAL')
def geom():
    pos=NT.nodes.new('ShaderNodeNewGeometry').outputs['Position'];sp=NT.nodes.new('ShaderNodeSeparateXYZ');NT.links.new(pos,sp.inputs[0]);return pos,[E(o) for o in sp.outputs]
def pic(im,u,v):
    n=NT.nodes.new('ShaderNodeTexImage');n.image=im;n.extension='CLIP';NT.links.new(comb(u,v,0),n.inputs[0]);c=NT.nodes.new('ShaderNodeSeparateColor');NT.links.new(n.outputs[0],c.inputs[0]);return [E(o) for o in c.outputs]+[E(n.outputs[1])]
def clock(a=1,b=631):
    e=E.v(0);e.k.default_value=(a-1)/FPS;e.k.keyframe_insert('default_value',frame=a);e.k.default_value=(b-1)/FPS;e.k.keyframe_insert('default_value',frame=b)
    for fc in curves(NT):
        for q in fc.keyframe_points: q.interpolation='LINEAR'
    return e
pos,(X,Y,Z)=geom();iT,iC,iR,iF=pic(IM,(Y-IY0)*(1/(IY1-IY0)),(X-IX0)*(1/(IX1-IX0)))
done=(clock()-iT).ss(0,.10);clear=iC*done;rim=iR*done
fogv=noise(pos,9,3).ss(.18,.5)*.22+.74
fog=fogv*(1-clear)+clear*(iF+.02)
def drops(scale,rmin,rmax,seed):
    n=NT.nodes.new('ShaderNodeTexVoronoi');n.inputs['Scale'].default_value=scale;n.inputs['Randomness'].default_value=1;ma=NT.nodes.new('ShaderNodeVectorMath');ma.operation='ADD';ma.inputs[1].default_value=(seed,seed*2,seed*3);NT.links.new(pos,ma.inputs[0]);NT.links.new(ma.outputs[0],n.inputs['Vector'])
    c=NT.nodes.new('ShaderNodeSeparateColor');NT.links.new(n.outputs['Color'],c.inputs[0]);r=E(c.outputs[0])*(rmax-rmin)+rmin;q=E(n.outputs['Distance'])._('DIVIDE',r);return (1-q*q)._('MAXIMUM',0)._('SQRT')
dr=drops(1500,.18,.42,1.3)*.35+drops(520,.05,.40,4.1)
h=dr*(1-clear)+rim*.9
bmp=NT.nodes.new('ShaderNodeBump');bmp.inputs['Strength'].default_value=.75;bmp.inputs['Distance'].default_value=.0007;NT.links.new(h.k,bmp.inputs['Height'])
fg=NT.nodes.new('ShaderNodeBsdfPrincipled');fg.inputs['Base Color'].default_value=(.52,.47,.38,1);fg.inputs['Metallic'].default_value=.25;fg.inputs['Roughness'].default_value=.42;fg.inputs['Coat Weight'].default_value=.6;fg.inputs['Coat Roughness'].default_value=.12;NT.links.new(bmp.outputs[0],fg.inputs['Normal']);NT.links.new(bmp.outputs[0],fg.inputs['Coat Normal'])
mix=NT.nodes.new('ShaderNodeMixShader');NT.links.new(fog.k,mix.inputs[0]);NT.links.new(clean.outputs[0],mix.inputs[1]);NT.links.new(fg.outputs[0],mix.inputs[2]);NT.links.new(mix.outputs[0],out.inputs['Surface'])
for n in('LID_HEAD_SHELL','LID_FOOT_SHELL'): ob(n).data.materials[0]=m

WM=D.materials.new('S17_drop');t=WM.node_tree;p=t.nodes.get('Principled BSDF') or t.nodes.new('ShaderNodeBsdfPrincipled')
if not any(n.type=='OUTPUT_MATERIAL' for n in t.nodes): u=t.nodes.new('ShaderNodeOutputMaterial');t.links.new(p.outputs[0],u.inputs[0])
p.inputs['Base Color'].default_value=(.97,.985,1,1);p.inputs['Roughness'].default_value=.015;p.inputs['IOR'].default_value=1.33;p.inputs['Transmission Weight'].default_value=1
def frame_of(n):
    a=Vector((0,1,0));b=n.cross(a).normalized();a=b.cross(n);return Matrix((a,b,n)).transposed().to_4x4()
def ball(bm,M): bmesh.ops.create_uvsphere(bm,u_segments=12,v_segments=8,radius=1,matrix=M)
def dist(s,v): return min(math.hypot(s,v-max(VB,min(VT,v))),math.hypot(v-HV,s-max(HL,min(HR,s))))
bm=bmesh.new();ball(bm,Matrix());me1=D.meshes.new('drop1');bm.to_mesh(me1);bm.free();me1.shade_smooth();me1.materials.append(WM)
def drop(M,r,name='drop'):
    o=link(D.objects.new(name,me1));o.matrix_world=M@Matrix.Diagonal((r,r,r*.55,1));o.visible_shadow=False;return o
bm=bmesh.new();placed=[]
for i in range(1500):
    s0,v0=R.uniform(-.17,.17),R.uniform(-.13,.13);r=.00045+.0016*R.random()**4
    q,n=on(s0,v0)
    if q is None or any((q-a).length<(r+b)*1.05 for a,b in placed if b>.0009 or r>.0009): continue
    placed.append((q,r));M=Matrix.Translation(q)@frame_of(n);d=dist(s0,v0)
    if abs(s0)<.006 and v0<VB: continue
    if d<W_+r*.8:
        if math.hypot(s0,v0-max(VB,min(VT,v0)))<=W_+r: tt=next(a/30 for a in range(135,200) if vend(a/30)-W_*.8<=v0 or a>=199)
        else: tt=next(a/30 for a in range(190,240) if hend(a/30)+W_*.8>=s0 or a>=239)
        o=drop(M,r);S0=o.scale.copy();key(o,'scale',F(tt)-2,S0,interp='LINEAR');key(o,'scale',F(tt)+1,S0*.001,interp='CONSTANT')
    else: ball(bm,M@Matrix.Diagonal((r,r,r*.55,1)))
me=D.meshes.new('drops');bm.to_mesh(me);bm.free();me.shade_smooth();me.materials.append(WM);o=link(D.objects.new('LID_DROPS',me));o.visible_shadow=False
for i in range(64):
    if i%5<3: v0=R.uniform(VB-.004,VT+.002);s0=R.choice((-1,1))*(W_+.0012);tt=next((a/30 for a in range(135,200) if vend(a/30)-W_*.5<=v0),T1)
    else: s0=R.uniform(HL-.004,HR+.006);v0=HV+R.choice((-1,1))*(W_+.0010);tt=next((a/30 for a in range(190,240) if hend(a/30)+W_*.5>=s0),T3)
    if dist(s0,v0)<W_*.97: continue
    q,n=on(s0,v0);r=R.uniform(.0005,.00125);o=drop(Matrix.Translation(q)@frame_of(n),r);S0=o.scale.copy();f=F(tt)+2;key(o,'scale',f-1,S0*.001,interp='LINEAR');key(o,'scale',f+7,S0)

bead=link(D.objects.new('BEAD',me1));bead.rotation_mode='QUATERNION';bead.visible_shadow=False;FALL=B1+.42;g=9.81;ZT=.664;TF=FALL+math.sqrt(2*(1.092-ZT)/g)
qprev=None
for f in range(1,F(TF)+3):
    tm=(f-1)/FPS;gr=smooth(7.0,8.3,tm)
    if tm<B1:
        u=run(tm);x,y,z,n=pathx(u);sp_=min(1,(run(tm+.03)-run(tm-.03))/.06*1.2) if tm>B0 else 0;r=.0036*gr*(1-.12*u)
        M=Matrix.Translation(Vector((x,y,z))+n*r*.12)@frame_of(n);loc=M.translation;q=M.to_quaternion();sc_=(r*(1-.12*sp_),r*(1+.45*sp_),r*.62)
        if abs(sc_[0])<1e-6: sc_=(1e-6,)*3
    else:
        x,y,z,n=path[-1];k=smooth(B1,FALL,tm);l0=Vector((x+.004,y,1.098));q=Quaternion((1,0,0,0));drp=0 if tm<FALL else .5*g*(tm-FALL)**2;loc=l0-Vector((0,0,.006*k+drp));sc_=(.0030-.0004*k,.0030-.0004*k,.0030+.0022*k) if tm<FALL else (.0029,)*3
    if qprev and q.dot(qprev)<0: q.negate()
    qprev=q.copy();bead.location=loc;bead.rotation_quaternion=q;bead.scale=sc_
    for a in('location','rotation_quaternion','scale'): bead.keyframe_insert(a,frame=f)
vis(bead,1,True);vis(bead,F(TF)+1,False)
HIT=Vector((path[-1][0]+.004,path[-1][1],ZT))

for i in range(9):
    a=i*.7+R.uniform(-.2,.2);o=drop(Matrix.Translation(HIT),R.uniform(.0006,.0012),'spl');vx=R.uniform(.12,.3);vz=R.uniform(.7,1.25);T_=2*vz/g;f0=F(TF)
    vis(o,1,False);vis(o,f0,True);vis(o,F(TF+T_)+1,False)
    for f in range(f0,F(TF+T_)+2): tm=max(0,(f-1)/FPS-TF);o.location=HIT+Vector((math.cos(a)*vx*tm,math.sin(a)*vx*tm,max(0,vz*tm-.5*g*tm*tm)));o.keyframe_insert('location',frame=f)
def puddle(name,cx,cy,z,rx,ry,seed,rings=(),tint=(.018,.018,.017),alpha=.72):
    """render script"""
    r=random.Random(seed);ph=[r.uniform(0,6.28) for _ in range(6)];V=[(0,0,0)];FA=[];n=72;K=8
    for k in range(1,K+1):
        for i in range(n): a=i*2*math.pi/n;w=1+.16*math.sin(2*a+ph[0])+.11*math.sin(3*a+ph[1])+.07*math.sin(5*a+ph[2])+.04*math.sin(9*a+ph[3]);V.append((rx*w*k/K*math.cos(a),ry*w*k/K*math.sin(a),0))
    for i in range(n): FA.append((0,1+i,1+(i+1)%n))
    for k in range(K-1):
        for i in range(n): FA.append((1+k*n+i,1+(k+1)*n+i,1+(k+1)*n+(i+1)%n,1+k*n+(i+1)%n))
    global NT;m=D.materials.new('S17_'+name);NT=m.node_tree;NT.nodes.clear();G=NT.nodes.new('ShaderNodeNewGeometry').outputs['Position'];S=NT.nodes.new('ShaderNodeSeparateXYZ');NT.links.new(G,S.inputs[0]);X,Y=E(S.outputs[0]),E(S.outputs[1])
    a=NT.nodes.new('ShaderNodeAttribute');a.attribute_name='edge';ed=E(a.outputs['Fac'])
    p=NT.nodes.new('ShaderNodeBsdfPrincipled');p.inputs['Base Color'].default_value=(*tint,1);p.inputs['Roughness'].default_value=.02;p.inputs['IOR'].default_value=1.33
    hh=noise(G,5,2)*.0012
    for sec,x0,y0 in rings:
        tm=E.v(0);tm.k.default_value=0;tm.k.keyframe_insert('default_value',frame=F(sec));tm.k.default_value=6;tm.k.keyframe_insert('default_value',frame=F(sec+6))
        for fc in curves(NT):
            for q in fc.keyframe_points: q.interpolation='LINEAR'
        d=((X-x0)._('POWER',2)+(Y-y0)._('POWER',2))._('SQRT');fr=tm*.24;q=(d-fr)*1.0;env=(1-(q._('ABSOLUTE')*9).ss(0,1))*(1-(tm*.45).ss(.1,1))*tm.ss(0,.06);hh=hh+(q*150)._('SINE')*env*.0009
    b=NT.nodes.new('ShaderNodeBump');b.inputs['Strength'].default_value=1;b.inputs['Distance'].default_value=1;NT.links.new(hh.k,b.inputs['Height']);NT.links.new(b.outputs[0],p.inputs['Normal'])
    tr=NT.nodes.new('ShaderNodeBsdfTransparent');mx=NT.nodes.new('ShaderNodeMixShader');fac=(ed+(noise(G,22,3)-.5)*.5).ss(0,.16)*alpha;NT.links.new(fac.k,mx.inputs[0]);NT.links.new(tr.outputs[0],mx.inputs[1]);NT.links.new(p.outputs[0],mx.inputs[2]);u=NT.nodes.new('ShaderNodeOutputMaterial');NT.links.new(mx.outputs[0],u.inputs[0])
    o=mesh(name,V,FA,m,(cx,cy,z));at=o.data.attributes.new('edge','FLOAT','POINT')
    for i in range(len(V)): at.data[i].value=1-(0 if i==0 else ((i-1)//n+1)/K)
    o.visible_shadow=False;return o
puddle('table_water',HIT.x+.015,HIT.y+.02,ZT-.0015,.055,.16,3,[(TF,HIT.x,HIT.y)],alpha=.55)

BANK=[(-96,-36,.03),(-36,3,.05),(3,9.5,.13),(9.5,16,.26),(16,22,.17),(22,30,.13),(30,48,.10)];SIDE=[.15,.55,1.0,.45,.12];FILLV=.10
for i in range(5):
    o=ob(f'顶灯_{i}');l=o.data
    for j,(a,b,v) in enumerate(BANK):
        d=l.copy();n=link(D.objects.new(f'bank{i}_{j}',d));n.matrix_world=o.matrix_world.copy();n.location.y=(a+b)/2;d.size_y=b-a-.3;d.energy=l.energy*(b-a)/143*v*SIDE[i]
    o.hide_render=True
for nm in('灯管_冷白','灯管_暖白','灯箱','办公室窗亮','壁灯亮','远窗','红字显示'):
    mm=D.materials.get(nm);e=next((n for n in mm.node_tree.nodes if n.type=='EMISSION'),None) if mm else None
    if not e: continue
    NT=mm.node_tree;s_=e.inputs['Strength'];src=E(s_.links[0].from_socket) if s_.is_linked else E.v(s_.default_value)
    if '灯管' in nm:
        _p,(X,Y,Z)=geom();lv=E.v(0)
        for a,b,v in BANK: lv=lv+Y._('COMPARE',(a+b)/2,(b-a)/2)*v
        src=src*lv
    else: src=src*FILLV
    NT.links.new(src.k,s_)
for n in D.worlds['夜'].node_tree.nodes:
    if n.type=='BACKGROUND' and not n.inputs['Strength'].is_linked: n.inputs['Strength'].default_value*=.16
for n in('鱼台暖灯','灵车右暖灯'):
    if n in D.objects: D.objects[n].data.energy*=.12
lamp=area((-2.05,8.0,2.3),(-1.55,7.42,.7),.14,4,(1,.78,.52),'worklamp',spread=75)
LK=C+Vector((.34,-.30,.42));K=spot(LK,on(0,0)[0],17,4.5,(1,.56,.24),'CANDLE',.95,.018)
for f in range(1,421,4): K.data.energy=4.5*(1+.07*s17lib._noise(f/30*1.6,3));K.data.keyframe_insert('energy',frame=f)

from mathutils import noise as MN
PI=math.pi
_C={}
def inst(src,loc,rz=0,tilt=(0,0,0),parent=None,sit=True):
    """render script"""
    s=ob(src);K_=(src,tuple(tilt))
    if K_ not in _C:
        q=Euler(tilt).to_matrix().to_4x4()@s.matrix_world.to_3x3().to_4x4();b=[q@Vector(k) for k in s.bound_box];lo=[min(v[i] for v in b) for i in range(3)];hi=[max(v[i] for v in b) for i in range(3)];_C[K_]=(q,Vector(((lo[0]+hi[0])/2,(lo[1]+hi[1])/2,lo[2])),hi[2]-lo[2])
    q,c,h=_C[K_];o=link(D.objects.new('S17_'+src,s.data),'S17_PROPS');M=Matrix.Translation(Vector(loc))@Matrix.Rotation(rz,4,'Z')@Matrix.Translation(-c)@q
    for a,b in zip(o.material_slots,s.material_slots):
        if b.link=='OBJECT': a.link='OBJECT';a.material=b.material
    if parent: o.parent=parent;o.matrix_parent_inverse=parent.matrix_world.inverted()
    o.matrix_world=M;return o
def find(prefix,big=False):
    c=[o for o in D.objects if o.name.startswith(prefix) and o.type=='MESH' and not o.name.startswith('S17')];assert c,prefix
    return c[0].name
CUP=find('蓝白咖啡杯');HOOK=find('铁钩');GLOVE=find('garden_gloves_01');TRUCK=find('hand_truck');SCALE=find('挂秤');HOSE=find('garden_hose');PAL=find('托盘')
FOAMB=['泡沫箱2.126','泡沫箱2.127','泡沫箱2.128'];CART_=[find('黄纸箱1'),find('黄纸箱5'),find('黄纸箱7')];WAX=[find('蜡纸箱白2'),find('蜡纸箱白7')];TOTE=[find('空箱摞0')]

cloth=D.materials.new('S17_cloth');t=cloth.node_tree;P=next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED');N,L=t.nodes.new,t.links.new
oi=N('ShaderNodeObjectInfo');tc=N('ShaderNodeTexCoord');n1=N('ShaderNodeTexNoise');n1.inputs['Scale'].default_value=16;n1.inputs['Detail'].default_value=5;n2=N('ShaderNodeTexNoise');n2.inputs['Scale'].default_value=420;n2.inputs['Detail'].default_value=2
L(tc.outputs['Object'],n1.inputs['Vector']);L(tc.outputs['Object'],n2.inputs['Vector']);mr=N('ShaderNodeMapRange');mr.inputs[1].default_value=.35;mr.inputs[2].default_value=.65;mr.inputs[3].default_value=.35;mr.inputs[4].default_value=1.15;L(n1.outputs[0],mr.inputs[0])
mx=N('ShaderNodeVectorMath');mx.operation='SCALE';L(oi.outputs['Color'],mx.inputs[0]);L(mr.outputs[0],mx.inputs['Scale']);L(mx.outputs[0],P.inputs['Base Color'])
rr=N('ShaderNodeMapRange');rr.inputs[1].default_value=.35;rr.inputs[2].default_value=.65;rr.inputs[3].default_value=.38;rr.inputs[4].default_value=.95;L(n1.outputs[0],rr.inputs[0]);L(rr.outputs[0],P.inputs['Roughness'])
bp=N('ShaderNodeBump');bp.inputs['Strength'].default_value=.6;bp.inputs['Distance'].default_value=.0015;L(n2.outputs[0],bp.inputs['Height']);L(bp.outputs[0],P.inputs['Normal'])
def hatmesh(kind,seed):
    """render script"""
    V=[];Fc=[];na,nu=72,14
    rx,ry,h={0:(.112,.134,.062),1:(.104,.116,.105),2:(.088,.102,.118)}[kind];off=Vector((seed*7.3,seed*3.1,kind*5))
    for i in range(nu+1):
        u=i/nu;ph=u*PI/2
        for j in range(na):
            a=j*2*PI/na;c,s=math.cos(a),math.sin(a);R=math.cos(ph)**{0:.55,1:.75,2:.72}[kind];z=math.sin(ph)*h
            if kind==0:
                R*=1+.10*math.sin(min(1,u*2.2)*PI)*(1 if s<.5 else .5);z*=1-.42*max(0,s)*(R)+.10*max(0,-s)
            if kind==1:
                R*=1+.022*math.cos(a*36)*(1-u)
                if u<.34: R*=1.075+.03*math.sin(u/.34*PI)
            if kind==2: R*=1-.012*(abs(math.cos(a*3))>.985)
            q=Vector((rx*R*c,ry*R*s,z));k=MN.noise(q*{0:13,1:15,2:11}[kind]+off);k2=MN.noise(q*{0:30,1:32,2:26}[kind]+off)
            amp={0:.013,1:.021,2:.012}[kind]*min(1,u*3);q.z=max(0,q.z+k*amp*1.3-(.018 if kind==1 else 0)*u);q.x+=k2*amp*.6+(.018*u*u*MN.noise(off) if kind==1 else 0);q.y+=k*amp*.5
            V.append(q)
    for i in range(nu):
        for j in range(na): Fc.append((i*na+j,i*na+(j+1)%na,(i+1)*na+(j+1)%na,(i+1)*na+j))
    if kind!=1:
        half,out={0:(1.12,.043),2:(1.02,.074)}[kind];m=26;b0=len(V)
        for lay in(0,1):
            for i in range(6):
                for j in range(m+1):
                    e=(j/m*2-1);a=PI/2+e*half;w=out*(1-abs(e)**2.6)*i/5-.012*(i==0);c,s=math.cos(a),math.sin(a)
                    x=(rx+w*.55)*c;y=(ry+w)*s;z={0:.014-.10*w,2:.026-.12*w-2.2*x*x}[kind];V.append(Vector((x,y,max(.001,z)+lay*.0035+.0016*MN.noise(Vector((x*30,y*30,seed))))))
        n6=6*(m+1)
        for i in range(5):
            for j in range(m):
                q=b0+i*(m+1)+j;Fc.append((q,q+1,q+m+2,q+m+1));Fc.append((q+n6,q+n6+m+1,q+n6+m+2,q+n6+1))
        for j in range(m): q=b0+5*(m+1)+j;Fc.append((q,q+1,q+1+n6,q+n6))
    if kind==2:
        c0=len(V);top=max(V[:nu*na+na],key=lambda v:v.z)
        for k in range(8): V.append(top+Vector((.006*math.cos(k*PI/4),.006*math.sin(k*PI/4),.001)))
        V.append(top+Vector((0,0,.005)));Fc+=[(c0+k,c0+(k+1)%8,c0+8) for k in range(8)]
    me=D.meshes.new(f'hat{kind}_{seed}');me.from_pydata(V,[],Fc);me.materials.append(cloth);me.shade_smooth();return me
HM={k:[hatmesh(k,s) for s in(1,2,3)] for k in(0,1,2)}
COL={0:[(.11,.085,.06),(.13,.125,.12),(.06,.068,.085),(.19,.14,.085)],1:[(.035,.037,.045),(.025,.05,.13),(.05,.085,.05),(.42,.10,.022),(.19,.19,.18),(.22,.03,.025)],2:[(.03,.055,.15),(.24,.20,.13),(.04,.04,.042),(.28,.035,.028),(.12,.14,.10)]}
HR=random.Random(41);HATS=[]
def hat(x,y,z,rz=None,kind=None,seed=None,flip=None,parent=None):
    kind=HR.choice([0,1,1,2,2,0,1]) if kind is None else kind;o=link(D.objects.new('HAT',HM[kind][HR.randrange(3)]),'S17_HATS');s=HR.uniform(.97,1.10);o.scale=(s,s,s);o.color=(*[c*HR.uniform(.8,1.25) for c in HR.choice(COL[kind])],1)
    rz=HR.uniform(0,6.28) if rz is None else rz;o.location=(x,y,z+.002);o.rotation_euler=(HR.uniform(-.05,.05),HR.uniform(-.05,.05),rz)
    if parent: o.parent=parent;o.matrix_parent_inverse=parent.matrix_world.inverted()
    HATS.append(o);return o

PR=random.Random(9)
def stack(x,y,deg,cols,kind='foam',pallet=False):
    """render script"""
    a=math.radians(deg);ux=Vector((math.cos(a),math.sin(a),0));src,w,h={'foam':(FOAMB,.69,.331),'carton':(CART_,None,None),'wax':(WAX,None,None),'tote':(TOTE,None,None)}[kind]
    inst(src[0],(0,0,-50));q=_C[(src[0],(0,0,0))]
    if w is None:
        b=[q[0]@Vector(k) for k in ob(src[0]).bound_box];w=max(v.x for v in b)-min(v.x for v in b)+.015;h=q[2]*(.995)
    z0=0;out=[]
    if pallet: inst(PAL,(x,y,0),a);z0=.143
    for i,k in enumerate(cols):
        c=Vector((x,y,0))+ux*(i-(len(cols)-1)/2)*w
        for j in range(k):
            inst(src[(i*2+j)%len(src)],(c.x+PR.uniform(-.012,.012),c.y+PR.uniform(-.014,.014),z0+j*h),a+PR.uniform(-.035,.035)+(PI if PR.random()<.5 else 0))
        out.append((c.x,c.y,z0+k*h))
    return out
def top(tp,dx=0,dy=0): return (tp[0]+dx,tp[1]+dy,tp[2])
GREY=find('鱼箱_灰');BLUE=find('鱼箱_蓝')
def pile(tp,n,kinds=None,w=.30,d=.20):
    """render script"""
    done=[]
    for i in range(n):
        for _ in range(60):
            dx,dy=HR.uniform(-w,w),HR.uniform(-d,d)
            if all((dx-q[0])**2+(dy-q[1])**2>.215**2 for q in done): break
        near=min([math.hypot(dx-q[0],dy-q[1]) for q in done] or [9]);o=hat(tp[0]+dx,tp[1]+dy,tp[2]+(.045 if near<.215 else 0),kind=kinds[i%len(kinds)] if kinds else None)
        if near<.215: o.rotation_euler.x+=HR.choice((-.38,.38));o.rotation_euler.y+=HR.uniform(-.25,.25)
        done.append((dx,dy))
        last=o
    return last

a=stack(-2.95,9.0,-14,[1,2],'wax');pile(a[1],1,[0],.05,.05);inst(GLOVE,top(a[0],.05,.04),.6)
b_=stack(-.35,8.75,12,[1],'wax');inst(CUP,(-.10,9.22,0),.8);hat(*top(b_[0],.02,.03),rz=2.7,kind=1).color=(.022,.022,.028,1)
a=stack(-.15,10.9,19,[2,1],'carton');pile(a[0],2,[1,0],.14,.10);pile(a[1],2,[2,1],.14,.10)
a=stack(-3.05,11.7,-21,[2,2]);pile(a[0],3,[2,0,1]);pile(a[1],2,[1,0])
inst(GREY,(.35,12.6,0),.4);inst(GREY,(.32,12.63,.30),.47);pile((.32,12.63,.62),2,[1,2],.2,.12)
a=stack(-2.75,13.9,-9,[2],'wax');inst(CUP,top(a[0],-.1,.08),1);inst(CUP,top(a[0],.12,.02),4)
a=stack(-.10,14.5,15,[2,3],'foam');pile(a[0],3,[0,1,2]);pile(a[1],2,[1,2])
a=stack(-3.75,16.1,-24,[3,2],'carton',True);pile(a[1],2,[2,1],.15,.1)
a=stack(-.12,18.6,21,[2],'carton');pile(a[0],2,[0,2],.14,.1)
a=stack(-2.75,21.0,-17,[1,2],'foam');pile(a[1],3,[2,1,0]);pile(a[0],3,[1,0,1])
inst(GREY,(-.12,20.9,0),-.35);inst(GREY,(-.13,20.92,.30),-.28);pile((-.11,20.9,.62),2,[1,0],.2,.1)
PX,PY=-1.0,16.80
wx=inst(WAX[0],(PX+.03,PY+.10,0),PI/2+.10);wh=_C[(WAX[0],(0,0,0))][2];inst(WAX[1],(PX+.05,PY+.345,wh),PI/2-.05)
bbw=[ob(WAX[0]).matrix_world.to_3x3()@Vector(k) for k in ob(WAX[0]).bound_box];print('#wax',wh,[max(v[i] for v in bbw)-min(v[i] for v in bbw) for i in range(3)])

bm=bmesh.new()
def poly(pts,M,z=.0022): bm.faces.new([bm.verts.new(M@Vector((a,b,z))) for a,b in pts])
def sole(M,side):
    def width(b): return (.030+.017*math.sin(min(1,max(0,(b-.02)/.26))*math.pi*.92-.15)) if b>.10 else .030+.004*math.sin(b*30)
    b=.005
    while b<.285:
        if .092<b<.118: b+=.026;continue
        w=width(b)*(math.sqrt(max(.05,1-((b-.255)/.034)**2)) if b>.255 else 1)*(math.sqrt(max(.1,1-((.03-b)/.03)**2)) if b<.03 else 1);sh=.006*math.sin(b*9)*side
        for x0,x1 in((-1,-.12),(.06,1)):
            if R.random()<.07: continue
            j=R.uniform(-.0012,.0012);poly([(x0*w+sh,b+j),(x1*w+sh,b+j+.002),(x1*w+sh,b+.0085),(x0*w+sh,b+.0075)],M)
        b+=.0135
y=9.3;i=0
while y<15.0:
    sd=1 if i%2 else -1;cx=-1.35+.22*math.sin((y-9)*.5)+R.uniform(-.02,.02);poly_M=Matrix.Translation((cx+sd*.105,y,0))@Matrix.Rotation(-sd*.13-.11*math.cos((y-9)*.5)+R.uniform(-.05,.05),4,'Z');sole(poly_M,sd);y+=R.uniform(.60,.70);i+=1
me=D.meshes.new('prints');bm.to_mesh(me);bm.free();me.materials.append(mat('wetprint',(.012,.012,.011),.05,coat=1));o=link(D.objects.new('BOOTPRINTS',me));o.visible_shadow=False

SX0,SX1,SY0,SY1=-4.3,-.1,14.7,20.7;PXM=.002;sw,sh_=int((SX1-SX0)/PXM),int((SY1-SY0)/PXM)
gX=SX0+(np.arange(sw)+.5)*PXM;gY=SY0+(np.arange(sh_)+.5)*PXM
n1=vn(sh_,sw,420,21,4);n2=vn(sh_,sw,26,22,3);ex=sstep(gX,SX0,SX0+.5)*(1-sstep(gX,SX1-.5,SX1));ey=sstep(gY,SY0,SY0+.7)*(1-sstep(gY,SY1-1.5,SY1))
cov=sstep(n1+.22*(n2-.5)+.34*(ex[None]*ey[:,None])-.34,.22,.40).astype(np.float32)*(.72+.28*n2);SL=cov.copy();FT=np.ones_like(SL);SM=np.zeros_like(SL)
def stamp(cx,cy,hd,side,kind,t_=None):
    """render script"""
    i0,i1=int((cx-.24-SX0)/PXM),int((cx+.24-SX0)/PXM);j0,j1=int((cy-.24-SY0)/PXM),int((cy+.24-SY0)/PXM)
    if i0<0 or j0<0 or i1>=sw or j1>=sh_: return
    x_=gX[i0:i1][None]-cx;y_=gY[j0:j1][:,None]-cy;c,s=math.cos(hd),math.sin(hd);a=(x_*c+y_*s)*side;b=-x_*s+y_*c
    if kind=='shoe':
        L_=.150;half=np.interp(b,[-L_,-.142,-.12,-.085,-.03,.03,.075,.11,.135,.150],[0,.021,.031,.033,.030,.043,.047,.038,.022,0]);mid=np.interp(b,[-L_,-.05,.05,.15],[0,.004,.001,-.010])
        e=half-np.abs(a-mid);body=sstep(e,-.002,.003);gap=sstep(b,-.083,-.079)*(1-sstep(b+a*.35,-.022,.0));body=body*(1-gap*.97);body*=1-.35*(np.abs(b+.112)<.0015)
        press=body
    else:
        L_=.152;half=np.interp(b,[-L_,-.142,-.11,-.05,0,.06,.10,.135,L_],[0,.028,.039,.037,.041,.052,.050,.034,0]);e=half-np.abs(a-.002);inn=sstep(e,-.002,.003)
        lug=((np.mod(b+np.abs(a)*.55,.026)>.009)&(np.abs(a)>.004)).astype(np.float32);press=inn*(.45+.55*lug)*(1-.6*((b>-.052)&(b<-.028)))
    ridge=np.exp(-((e+.007)/.005)**2)*(.35 if kind=='boot' else .55);w=SL[j0:j1,i0:i1];wet=np.clip(cov[j0:j1,i0:i1]*1.5,0,1)
    w[:]=np.clip(w*(1-press*.93)+ridge*wet*.45,0,1)
    if kind=='shoe':
        k=body>.4;SM[j0:j1,i0:i1]=np.maximum(SM[j0:j1,i0:i1],body);f=FT[j0:j1,i0:i1];tt=(t_+np.clip(e,0,.045)/.045*2.6+(vn(*e.shape,30,int(cx*997)%9999)-.5)*1.4-14)/12;f[k]=np.clip(tt,0,1)[k]
BR=random.Random(77)
def walk(pts,kind,step,seed,t0=0,dt=0,gauge=.085):
    r=random.Random(seed);dense=[]
    P_=[Vector((*p,0)) for p in pts];P_=[2*P_[0]-P_[1]]+P_+[2*P_[-1]-P_[-2]]
    for i in range(1,len(P_)-2):
        a,b,c,d=P_[i-1:i+3]
        for k in range(40): u=k/40;dense.append(.5*((2*b)+(c-a)*u+(2*a-5*b+4*c-d)*u*u+(3*b-a-3*c+d)*u*u*u))
    acc=0;nx=0;n=0;res=[]
    for i in range(1,len(dense)):
        acc+=(dense[i]-dense[i-1]).length
        if acc>=nx:
            h=(dense[i]-dense[i-1]).normalized();sd=1 if n%2 else -1;hd=math.atan2(-h.x,h.y);g=gauge+r.uniform(-.012,.012);p=dense[i]+Vector((h.y,-h.x,0))*sd*g;stamp(p.x,p.y,hd-sd*(.12 if kind=='shoe' else .16)+r.uniform(-.05,.05),sd,kind,t0+dt*n);res.append((p.x,p.y));n+=1;nx+=step*r.uniform(.95,1.05)
    return res
for i in range(7): x0=-1.5+BR.uniform(-.75,.95);walk([(x0+BR.uniform(-.2,.2),14.4),(x0,16.4),(x0*.6-.55+BR.uniform(-.2,.2),18.6),(-1.05+BR.uniform(-.5,.5),21)],'boot',BR.uniform(.62,.74),i+1)
SHOES=walk([(-1.62,14.95),(-1.60,16.1),(-1.72,17.2),(-2.35,18.05),(-3.3,18.45),(-4.4,18.6)],'shoe',.60,50,t0=16.2,dt=.42,gauge=.055)
print('#shoes',[(round(a,2),round(b,2)) for a,b in SHOES])
IS=image('S17_slush',(SL,FT,SM),False)
m=D.materials.new('S17_slush');NT=m.node_tree;NT.nodes.clear();pos,(X,Y,Z)=geom();sR,sT,sM,_a=pic(IS,(X-SX0)*(1/(SX1-SX0)),(Y-SY0)*(1/(SY1-SY0)))
fill=(clock()-14-sT*12).ss(0,.35)*sM.ss(.35,.6)
gr=noise(pos,330,3);hh=(sR+(gr-.5)*.38*sR)*(1-fill)*.007;b=NT.nodes.new('ShaderNodeBump');b.inputs['Strength'].default_value=1;b.inputs['Distance'].default_value=1;NT.links.new(hh.k,b.inputs['Height'])
ic=NT.nodes.new('ShaderNodeBsdfPrincipled');ic.inputs['Base Color'].default_value=(.36,.40,.43,1);ic.inputs['Roughness'].default_value=.30;ic.inputs['IOR'].default_value=1.31;ic.inputs['Subsurface Weight'].default_value=0;NT.links.new(b.outputs[0],ic.inputs['Normal'])
wt=NT.nodes.new('ShaderNodeBsdfPrincipled');wt.inputs['Base Color'].default_value=(.010,.011,.012,1);wt.inputs['Roughness'].default_value=.015;wt.inputs['IOR'].default_value=1.33
tr=NT.nodes.new('ShaderNodeBsdfTransparent');mx=NT.nodes.new('ShaderNodeMixShader');NT.links.new((sR*(gr*.7+.75)).ss(.10,.42).k,mx.inputs[0]);NT.links.new(tr.outputs[0],mx.inputs[1]);NT.links.new(ic.outputs[0],mx.inputs[2])
m2=NT.nodes.new('ShaderNodeMixShader');NT.links.new((fill*.95).k,m2.inputs[0]);NT.links.new(mx.outputs[0],m2.inputs[1]);NT.links.new(wt.outputs[0],m2.inputs[2]);u=NT.nodes.new('ShaderNodeOutputMaterial');NT.links.new(m2.outputs[0],u.inputs[0])
o=mesh('SLUSH',[(SX0,SY0,.003),(SX1,SY0,.003),(SX1,SY1,.003),(SX0,SY1,.003)],[(0,1,2,3)],m,smooth=False);o.visible_shadow=False

sd=area((-6.4,18.75,1.5),(-2.6,18.2,0),.28,42,(.62,.78,1),'SIDEDOOR',spread=44);sd.visible_camera=False

PH=link(D.objects.new('PH9',None));PH.location=(PX,PY,wh+.004);PH.rotation_euler=(math.radians(-19),0,.10)
def rbox(w,h,d,r,m,name,y0):
    pts=[]
    for cx,cz_,a0 in((w/2-r,h-r,0),(-w/2+r,h-r,90),(-w/2+r,r,180),(w/2-r,r,270)):
        for k in range(9): a=math.radians(a0+k*90/8);pts.append((cx+r*math.cos(a),cz_+r*math.sin(a)))
    n=len(pts);V=[(a,y0,b) for a,b in pts]+[(a,y0+d,b) for a,b in pts];o=mesh(name,V,[tuple(range(n)),tuple(range(2*n-1,n-1,-1))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)],m,smooth=False,parent=PH);return o
body=rbox(.074,.160,.0085,.010,mat('ph_body',(.012,.013,.015),.32,coat=.5),'phone_body',0);bv=body.modifiers.new('b','BEVEL');bv.width=.0013;bv.segments=3;bv.limit_method='ANGLE'
rbox(.0705,.1565,.0003,.0085,mat('ph_glass',(.004,.0045,.006),.06,coat=1),'phone_glass',-.0004).location.z=.00175
wm=D.materials.new('S17_ph_lit');t=wm.node_tree;t.nodes.clear();em=t.nodes.new('ShaderNodeEmission');u=t.nodes.new('ShaderNodeOutputMaterial');t.links.new(em.outputs[0],u.inputs[0]);em.inputs[0].default_value=(1,.95,.88,1);em.inputs[1].default_value=2.6
rm=D.materials.new('S17_ph_red');t=rm.node_tree;t.nodes.clear();er=t.nodes.new('ShaderNodeEmission');u=t.nodes.new('ShaderNodeOutputMaterial');t.links.new(er.outputs[0],u.inputs[0]);er.inputs[0].default_value=(1,.05,.02,1);er.inputs[1].default_value=3
cu=D.curves.new('NINE','FONT');cu.body='9%';cu.font=T.font('NotoSansSC-Bold.otf');cu.size=.050;cu.align_x='CENTER';cu.materials.append(wm);o=link(D.objects.new('NINE',cu));o.parent=PH;o.location=(0,-.0009,.070);o.rotation_euler=(math.pi/2,0,0)
def quad(x0,x1,z0,z1,m): mesh('bat',[(x0,-.0009,z0),(x1,-.0009,z0),(x1,-.0009,z1),(x0,-.0009,z1)],[(0,1,2,3)],m,smooth=False,parent=PH)
bx0,bx1,bz0,bz1,lw=-.021,.018,.040,.057,.0012
for q in((bx0,bx1,bz0,bz0+lw),(bx0,bx1,bz1-lw,bz1),(bx0,bx0+lw,bz0,bz1),(bx1-lw,bx1,bz0,bz1),(bx1+.0008,bx1+.0032,bz0+.005,bz1-.005)): quad(*q,wm)
quad(bx0+.0022,bx0+.0060,bz0+.0022,bz1-.0022,rm)
glow=area(PH.location+Vector((0,-.03,.09)),PH.location+Vector((0,-1,.02)),.07,.10,(1,.93,.82),'PHGLOW');glow.visible_camera=False
puddle('aisle_water',-1.35,11.6,.0018,.95,.8,8,[(12.9,-1.15,11.5),(14.1,-1.6,11.9)])

for nm,col,ph in(('RED',(1,.03,.02),0),('BLUE',(.04,.12,1),1)):
    l=area((.9 if ph else -.9,47.0,2.4),(.2,30,0),.5,1,col,'POL_'+nm,spread=120);l.visible_camera=False
    for f in range(596,631): key(l.data,'energy',f,420*smooth(19.9,20.6,(f-1)/FPS)*(max(0,math.sin((f*.42)+ph*math.pi))**3))
    key(l.data,'energy',595,0)

_sp=s17lib.spoken
s17lib.spoken=lambda file,at:[({'九':'9','幺':'1'}.get(w,w),f) for w,f in _sp(file,at)]
T.narr('她送走过31位老人，每一位咽气以后，她都这样做。',F(5.5),F(10.5))
say('he_911',17.6,'玛姬，可以打911了。',loc=(PX,PY-.1,.5),rot=(PI/2,0,0),size=.05)

c0=on(0,0)[0]
def off(a,b,n_): return tuple(c0+Vector((0,1,0))*a+U*b+N0*n_)
E_=Vector((path[-1][0],path[-1][1],1.10))
camera([dict(t=0,p=off(-.085,-.055,.085),at=off(-.05,.03,0),mm=50,f=5.6),
 dict(t=2.6,p=off(-.055,-.095,.150),at=off(-.012,.012,0),mm=50,f=5.6),
 dict(t=5.2,p=off(-.020,-.125,.205),at=off(.0,.002,0),f=6.3),
 dict(t=7.8,p=off(.022,-.140,.215),at=off(.002,-.004,0),f=6.3),
 dict(t=9.6,p=off(.06,-.20,.23),at=(-1.285,CY+.004,1.185),mm=46,f=5.6),
 dict(t=11.2,p=(-.80,CY+.02,1.20),at=(-1.21,CY+.02,1.07),mm=36,f=4),
 dict(t=12.4,p=(-.72,7.1,1.12),at=(-1.0,8.9,.55),mm=28,f=4,focus=(-.35,8.75,.4)),
 dict(t=13.7,p=(-1.15,8.9,.98),at=(-1.0,11.6,.45),mm=27,f=4,focus=(-.2,10.9,.6)),
 dict(t=15.2,p=(-1.42,11.9,.86),at=(-1.2,14.9,.30),mm=28,f=4,focus=(-.6,14.4,.5)),
 dict(t=16.6,p=(-1.18,14.9,.66),at=(-1.03,16.85,.38),mm=31,f=4.5,focus=(PX,PY,wh+.08)),
 dict(t=17.9,p=(-1.02,16.10,.53),at=(-1.03,16.85,wh+.075),mm=33,f=6.3,focus=(PX,PY,wh+.08)),
 dict(t=19.1,p=(-1.10,16.02,.60),at=(-1.10,16.95,wh+.055),mm=32,f=7,focus=(PX,PY,wh+.08)),
 dict(t=20.2,p=(-1.30,15.55,.88),at=(-1.62,18.2,.20),mm=28,f=8,focus=(-1.5,17.4,.1)),
 dict(t=21,p=(-1.38,15.35,.98),at=(-1.78,18.6,.12),mm=27,f=8,focus=(-1.7,17.6,.1))],hand=.8,seed=8)
T.finish(sc().camera)
