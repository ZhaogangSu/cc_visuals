

import bpy,sys,os,math,random
LIB=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','lib');sys.path.insert(0,LIB)
import fx01 as fx,text3d as T,look
CLU=os.path.normpath(os.path.join(LIB,'..'));sys.path.insert(0,os.path.join(CLU,'props_src'))
from mathutils import Vector as V,Matrix,Euler
from mathutils.bvhtree import BVHTree
D=bpy.data;O=D.objects;N=330;pi=math.pi;R=random.Random(105)
S=fx.init(N,ev=1.55)
sm=fx.smooth

DROP=6;SLAM=30;SCREEN=40;OPEN=60;DIAL=(85,90,95);TEMP=(70,72,75,79);HEAT=107;SHUT=228

for o in O:
    n=o.name
    if n=='小票':o.hide_render=True
for c in D.collections:
    if c.name.startswith('HERO_roses_far'):c.hide_render=c.hide_viewport=False
KEEP={'雪地反光':1,'屏幕仪表':1,'手机':1,'顶灯':1,'圣诞彩灯':1,'后厢垫光':1}
for c in D.collections:
    if c.name.startswith('灯_'):c.hide_render=c.name[2:] not in KEEP
for o in O:
    if o.type=='LIGHT' and o.users_collection and o.users_collection[0].name[2:] in KEEP:
        o.hide_render=False
for n,e in(('雪地反光前',22),('雪地反光左',16),('雪地反光右',26),('后厢垫光',.9)):O[n].data.energy=e

KEY=V((.03,.17,.755))
path=[(-24,(-1.26,-.62,1.30)),(1,(-.67,-.43,1.25)),(20,(-.46,-.39,1.075)),(44,(-.37,-.34,.965)),(80,(-.02,-.34,1.0)),(112,(.0,-.355,.99)),
      (132,(-.10,-.28,1.14)),(150,(-.10,-.31,1.185)),(170,(.14,-.235,1.165)),(186,(.36,-.175,1.15)),(204,(.40,-.205,1.165)),(222,(.33,-.25,1.150)),(240,(.20,-.32,1.135)),(253,(.075,-.385,1.095)),(262,(.050,-.40,1.082)),
      (281,(.045,-.50,.915)),(300,(.042,-.44,.912)),(330,(.036,-.345,.935)),(356,(.033,-.28,.945))]

aim=[(-24,(0,-.40,1.17)),(1,(-.02,-.26,1.02)),(20,(-.055,-.035,.735)),(48,(-.068,-.045,.70)),(82,(.108,-.66,.912)),(113,(.103,-.66,.913)),
     (132,(-.15,-1.05,1.25)),(152,(-.10,-1.05,1.27)),(171,(.36,-.90,1.13)),(187,(.485,-.80,1.09)),(222,(.683,.080,1.152)),(240,(.683,.085,1.150)),(254,(.0,1.0,1.180)),(263,(.0,1.0,1.165)),(283,(.012,.235,.793)),(300,(.012,.195,.782)),(330,(.012,.18,.760)),(356,(.012,.18,.757))]
def pchip(P,f):
    n=len(P)
    if f<=P[0][0]:return P[0][1]
    if f>=P[-1][0]:return P[-1][1]
    i=max(k for k in range(n-1) if P[k][0]<=f);dl=lambda k:(P[k+1][1]-P[k][1])/(P[k+1][0]-P[k][0])
    def m(k):
        if k in(0,n-1):return dl(0) if k==0 else dl(n-2)
        a,b=dl(k-1),dl(k);return 0 if a*b<=0 else 2*a*b/(a+b)
    h=P[i+1][0]-P[i][0];t=(f-P[i][0])/h;return P[i][1]*(2*t**3-3*t*t+1)+m(i)*h*(t**3-2*t*t+t)+P[i+1][1]*(3*t*t-2*t**3)+m(i+1)*h*(t**3-t*t)
YA=[];PI_=[];y_=None
for f,q in aim:
    d=V(q)-fx.hermite(path,f);y=math.atan2(d.y,d.x);y=y if y_ is None else y_+((y-y_+pi)%(2*pi)-pi);y_=y;YA.append((f,y));PI_.append((f,math.atan2(d.z,math.hypot(d.x,d.y))))
raw={f:(pchip(YA,f),pchip(PI_,f)) for f in range(-24,357)};g_=[math.exp(-(k/5.)**2/2) for k in range(-13,14)]
def ang(f):
    return [sum(raw[max(-24,min(356,f+k-13))][c]*w for k,w in enumerate(g_))/sum(g_) for c in(0,1)]
def look_at(f):
    a,b=ang(f);return fx.hermite(path,f)+V((math.cos(a)*math.cos(b),math.sin(a)*math.cos(b),math.sin(b)))*.6
look_=[(f,look_at(f)) for f in range(-2,N+5)]
foc=[(1,.80),(18,.62),(48,.50),(62,.46),(80,.365),(93,.335),(113,.337),(120,.50),(132,.85),(152,.80),(170,.72),(187,.64),(207,.72),(222,.485),(240,.63),(252,1.44),(258,1.50),(264,1.48),(281,.675),(300,.625),(330,.545)]
fst=[(1,5.0),(48,5.6),(113,5.6),(128,2.8),(160,2.8),(182,5.0),(222,5.6),(256,5.6),(282,6.3),(330,6.6)]
cam=fx.camera(N,path,look_,lens=[(1,30),(20,40),(48,48),(80,42),(112,46),(132,33),(152,33),(187,44),(217,78),(224,86),(238,94),(254,50),(263,50),(283,68),(300,70),(330,62)],focus=foc,fstop=2.8,shake=.40,seed=15);cam.data.dof.aperture_ratio=1.33

def bump(f0,a,n=26):
    for k in range(n+1):
        t=k/30;z=-a*math.exp(-5*t)*math.sin(2*pi*3.1*t);cam.delta_location=(a*.35*math.exp(-6*t)*math.sin(2*pi*4*t),0,z);cam.keyframe_insert('delta_location',frame=f0+k)
fx.key(cam.data.dof,'aperture_fstop',fst);cam.keyframe_insert('delta_location',frame=0);bump(SLAM,.011);bump(OPEN+2,.004,18);bump(SHUT,.008)

door=O['DOOR_FL'];r=math.radians;door.rotation_mode='XYZ'
fx.key(door,'rotation_euler',[(0,r(-24)),(12,r(-22)),(20,r(-14)),(25,r(-6)),(SLAM-1,r(-.8)),(SLAM,0),(OPEN,0),(OPEN+8,r(-13)),(OPEN+20,r(-30)),(OPEN+34,r(-34)),(150,r(-34.6)),(SHUT-28,r(-33)),(SHUT-14,r(-23)),(SHUT-5,r(-8)),(SHUT,0)],2,'LINEAR')

dome=[(0,1.),(SLAM+6,1.),(SLAM+18,.72),(SLAM+40,.04),(OPEN,.0),(OPEN+5,1.),(196,1.),(212,.30),(SHUT+5,.30),(SHUT+18,.16),(SHUT+34,.02),(SHUT+42,0),(N,0)]
for n in('顶灯-1','顶灯1'):O[n].location.z=1.538;fx.key(O[n].data,'energy',[(f,1.9*v) for f,v in dome],interp='LINEAR')
for m in D.materials:
    if '顶灯片' in m.name and m.use_nodes:
        for nd in m.node_tree.nodes:
            i=nd.inputs.get('Strength') or nd.inputs.get('Emission Strength')
            if i and not i.is_linked:fx.key(i,'default_value',[(f,5*v) for f,v in dome],interp='LINEAR')

def swing(f,ph=0,w=1.):
    """render script"""
    x=y=0
    for f0,a in((-22,.20),(SLAM,.24),(OPEN+3,.13),(SHUT,.26)):
        if f>=f0:
            t=(f-f0)/30;d=a*math.exp(-.95*t);x+=d*math.sin(6.6*w*t+ph);y+=.55*d*math.sin(5.9*w*t+ph+.6)
    h=sm((f-HEAT)/30);t=f/30;return x+.03*h*math.sin(5.2*w*t+ph),y+.045*h*(math.sin(4.1*w*t+ph)+.5*math.sin(6.9*w*t))
def pend(o,ph,w,k=1.):
    o.rotation_mode='XYZ';b=o.rotation_euler.copy()
    for f in range(0,N+2):
        a,c=swing(f,ph,w);o.rotation_euler=(b.x+c*k,b.y+a*k,b.z);o.keyframe_insert('rotation_euler',frame=f)
    fx.linear(o)
sw=O['圣卡_摆'];pend(sw,0,1.)
ro=O['圣卡_转'];ro.rotation_mode='XYZ';z0=ro.rotation_euler.z
fx.key(ro,'rotation_euler',[(f,z0+.95+.55*math.sin(f/30*1.35)*math.exp(-f/260)) for f in range(0,N+2,3)],2)
def beads():
    vs=[];fs=[]
    bm=D.meshes.new('念珠');import bmesh
    b=bmesh.new()
    def ball(p,rad):bmesh.ops.create_icosphere(b,subdivisions=2,radius=rad,matrix=Matrix.Translation(p))
    n=46;L=.215
    for i in range(n+1):
        t=i/n;a=pi*2*t;w=.020*math.sin(a)*(1-.25*math.cos(a));z=-L*(.5-.5*math.cos(a));big=i%11==0
        ball(V((w,.004*math.sin(3*a),z)),.0042 if big else .0030)
    for k in range(4):ball(V((0,0,-L-.008-.0085*k)),.0042 if k==0 else .003)
    zc=-L-.062
    for s in((.0052,.0026,.036),(.024,.0026,.0052)):bmesh.ops.create_cube(b,size=1,matrix=Matrix.Translation((0,0,zc+(.006 if s[0]>.01 else 0)))@Matrix.Diagonal((*s,1)))
    b.to_mesh(bm);b.free();bm.shade_smooth();o=fx.link(D.objects.new('念珠',bm));bm.materials.append(fx.mat('念珠_红玻璃',(.20,.012,.010),.16,trans=.35,ior=1.5));return o
be=beads();be.location=sw.matrix_world.translation+V((.012,-.012,0));pend(be,.9,1.09,1.15)

import phone_climate as PC
P=PC.install(os.path.join(CLU,'sets','props','phone_climate.blend'))
scr=[(0,1.),(SCREEN-10,1.),(SCREEN-8,.30),(SCREEN+4,.30),(SCREEN+7,0),(N,0)]
PC.screen(P,scr);PC.show_fan(P,1,2);PC.show_fan(P,HEAT-2,4);PC.show_fan(P,HEAT+4,5)
for q in P.ob.values():
    if '纸巾' in q.name:q.hide_render=True
ph=P.phone
for n in('KNOB_TEMP_L','KNOB_TEMP_R','vent_knob_base','vent_knob_base.001'):
    for q in[O[n],*O[n].children_recursive]:q.hide_render=q.hide_viewport=True
for q in ph.children_recursive:q.hide_render=q.hide_viewport=True
cp=O['cupphone'];cp.parent=ph;cp.matrix_parent_inverse=Matrix();cp.matrix_basis=Matrix(((1,0,0,0),(0,0,-1,.0078),(0,1,0,.0755),(0,0,0,1)))
cs=O['cupphone_screen'];cs.data.materials[0].node_tree.nodes['SCREEN'].image=next(i for i in D.images if i.name.startswith('PC_lock'))
for f,v in scr:cs['screen_power']=.55*v;cs.keyframe_insert('["screen_power"]',frame=f)
fx.linear(cs)

SEG={'0':'abcdef','1':'bc','2':'abged','5':'afgcd','7':'abc','9':'abcdfg','F':'afge'}
def seg7(chs,x,y,z=-1.55,w=6.3,h=11.6,t=1.35,gp=.17,pitch=8.9):
    vs,fs=[],[]
    for i,ch in enumerate(chs):
        ox=x+(i-(len(chs)-1)/2)*pitch;hw,hh=w/2-t/2,h/2-t/2;J={'a':((-hw,hh),(hw,hh)),'b':((hw,hh),(hw,0)),'c':((hw,0),(hw,-hh)),'d':((-hw,-hh),(hw,-hh)),'e':((-hw,0),(-hw,-hh)),'f':((-hw,hh),(-hw,0)),'g':((-hw,0),(hw,0))}
        for sg in SEG[ch]:
            A,B=(V((*q,0)) for q in J[sg]);u=(B-A).normalized();n=V((-u.y,u.x,0));A,B=A+u*gp,B-u*gp;e=t/2;i0=len(vs)
            vs+=[(ox+p.x+.12*p.y,y+p.y,z) for p in(A,A+u*e+n*e,B-u*e+n*e,B,B-u*e-n*e,A+u*e-n*e)];fs.append(tuple(range(i0+5,i0-1,-1)))
    return vs,fs
o21=P.ob['温度_左_21'];q0_=seg7('21',-83.2,0)[0];v0=[v.co.copy() for v in o21.data.vertices];assert len(v0)==len(q0_)
import numpy as np
AF=np.linalg.lstsq(np.array([(a[0],a[1],1) for a in q0_]),np.array([tuple(b) for b in v0]),rcond=None)[0];LC=lambda v:V(np.array((v[0],v[1],1))@AF);print('段码误差',max((LC(a)-b).length for a,b in zip(q0_,v0)));assert max((LC(a)-b).length for a,b in zip(q0_,v0))<3e-5
def digit(name,cx,parts):
    vs,fs=[],[]
    for a,b in parts:fs+=[tuple(i+len(vs) for i in f) for f in b];vs+=a
    me=D.meshes.new(name);me.from_pydata([LC(v) for v in vs],[],fs);me.materials.append(o21.data.materials[0]);o=D.objects.new(name,me);o21.users_collection[0].objects.link(o);o.parent=o21.parent;o.matrix_parent_inverse=o21.matrix_parent_inverse.copy();o.matrix_basis=o21.matrix_basis.copy();return o
for n,q in P.ob.items():
    if n.startswith('温度_') and '暗段' not in n:q.hide_render=q.hide_viewport=True
ring=[(1.0*math.cos(k*pi/8),1.0*math.sin(k*pi/8)) for k in range(16)]
for nm,cx in(('左',-80),('右',80)):
    rv=[(cx+9.5+x*k_,4.6+y*k_,-1.55) for k_ in(1,.55) for x,y in ring];rf=[(i+16,(i+1)%16+16,(i+1)%16,i) for i in range(16)]
    digit('温度F_%s_单位'%nm,cx,[(rv,rf),seg7('F',cx+12.4,3.3,w=2.9,h=5.0,t=.75,gp=.08)])
    for k,t in enumerate(TEMP if nm=='左' else TEMP[:1]):
        o=digit('温度F_%s_%d'%(nm,t),cx,[seg7(str(t),cx-3.2,0)])
        if nm=='左':
            on=0 if k==0 else DIAL[k-1]+1;end=DIAL[k]+1 if k<3 else N+9
            for f in sorted({0,on,end}):
                o.hide_render=o.hide_viewport=not on<=f<end;o.keyframe_insert('hide_render',frame=f);o.keyframe_insert('hide_viewport',frame=f)
kn=P.knob[0];a_=0;kn.rotation_euler.y=0;kn.keyframe_insert('rotation_euler',index=1,frame=DIAL[0]-6)
for f,st in zip(DIAL,(15,30,45)):
    for g_f,v in((f-4,a_),(f-1,a_+st*.6),(f,a_+st*1.05),(f+2,a_+st)):kn.rotation_euler.y=math.radians(v);kn.keyframe_insert('rotation_euler',index=1,frame=g_f)
    a_+=st
ph.rotation_mode='QUATERNION';B0=ph.matrix_basis.copy();ax=(B0.to_3x3()@V((0,0,1))).normalized();q0=B0.to_quaternion();side=(B0.to_3x3()@V((1,0,0))).normalized()

for f,h,t in((0,.150,.16),(2,.146,.155),(DROP,.126,.12),(DROP+4,.086,.055),(DROP+7,.047,.018),(DROP+10,.012,.004),(DROP+11,0,0),(DROP+13,.0055,.006),(DROP+16,0,0),(SLAM-1,0,0),(SLAM+1,.0025,.004),(SLAM+4,0,0),(N,0,0)):
    ph.location=B0.translation+ax*h+side*(t*.05);ph.rotation_quaternion=Euler((0,0,0)).to_quaternion()@q0@Euler((0,t,0)).to_quaternion();ph.keyframe_insert('location',frame=f);ph.keyframe_insert('rotation_quaternion',frame=f)
bpy.context.view_layer.update();fw=(ph.matrix_world.to_3x3()@V((0,-1,0))).normalized()
gl=O['手机漏光'];gl.parent=None;gl.location=ph.matrix_world.translation+V((0,0,.085))+fw*.03;gl.rotation_euler=fw.to_track_quat('-Z','Y').to_euler();gl.visible_camera=False
fx.key(gl.data,'energy',[(f,.45*v) for f,v in scr],interp='LINEAR')
for n in('屏_车外温度','表_车外'):O[n].data.body='27°F'
O['屏_时间'].hide_render=True

kc=[o for o in D.collections['车钥匙'].objects]
kroot=O.get('车钥匙')
if kroot:
    p0,e0=kroot.location.copy(),kroot.rotation_euler.copy();kroot.rotation_mode='XYZ'
    for f in range(0,N+2):
        t=(f-(SHUT if f>=SHUT else SLAM))/30;j=.55*math.exp(-4*t) if t>=0 else 0;a=1+j*9;kroot.location=p0+V((fx.wob(f*.9,1)*.00030*a,fx.wob(f*.8,2)*.00030*a,abs(fx.wob(f*1.1,3))*.00025*a))
        kroot.rotation_euler=(e0.x,e0.y,e0.z+fx.wob(f*.7,4)*.010*a+.05*j)
        kroot.keyframe_insert('location',frame=f);kroot.keyframe_insert('rotation_euler',frame=f)
    fx.linear(kroot)
for o in kc:
    if o.parent==kroot and o.type=='MESH' and any(k in o.name for k in('环','圈','牌','链')):
        o.rotation_mode='XYZ';e=o.rotation_euler.copy()
        for f in range(0,N+2):
            t=(f-(SHUT if f>=SHUT else SLAM))/30;j=math.exp(-3*t) if t>=0 else 0;o.rotation_euler=(e.x+fx.wob(f*1.3,7)*(.030+.12*j),e.y+fx.wob(f*1.2,8)*(.030+.10*j),e.z);o.keyframe_insert('rotation_euler',frame=f)
        fx.linear(o)

import bmesh
S.frame_set(1);bpy.context.view_layer.update();dg0=bpy.context.evaluated_depsgraph_get()
arm=O['ARMREST']
def top(x,y):
    q=arm.matrix_world.inverted();h=arm.ray_cast(q@V((x,y,1.0)),q.to_3x3()@V((0,0,-1)));return (arm.matrix_world@h[1]).z if h[0] else .74
def nmat(name,base,rough,metal=0,wear=(.5,.5,.5),wearm=0,scr=1.,coat=0,bump=.15):
    """render script"""
    m=fx.mat(name,base,rough,metal);nt=m.node_tree;NN=nt.nodes;L=nt.links;b=fx.bsdf(m)
    def nd(t,**k):
        n=NN.new(t)
        for a,v in k.items():setattr(n,a,v)
        return n
    def M(op,a,c):
        n=nd('ShaderNodeMath',operation=op,use_clamp=True)
        for i,v in enumerate((a,c)):
            if isinstance(v,(int,float)):n.inputs[i].default_value=v
            else:L.new(v,n.inputs[i])
        return n.outputs[0]
    def rng(x,a,c,lo=0.,hi=1.):
        n=nd('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP');L.new(x,n.inputs[0])
        for i,v in enumerate((a,c,lo,hi)):n.inputs[i+1].default_value=v
        return n.outputs[0]
    tc=nd('ShaderNodeTexCoord').outputs['Object']
    def no(sc,det=4,st=None,rot=(0,0,0),dist=0):
        n=nd('ShaderNodeTexNoise');n.inputs['Scale'].default_value=sc;n.inputs['Detail'].default_value=det;n.inputs['Distortion'].default_value=dist;v=tc
        if st:mp=nd('ShaderNodeMapping');mp.inputs['Scale'].default_value=st;mp.inputs['Rotation'].default_value=rot;L.new(tc,mp.inputs[0]);v=mp.outputs[0]
        L.new(v,n.inputs['Vector']);return n.outputs[0]
    bv=nd('ShaderNodeBevel',samples=8);bv.inputs['Radius'].default_value=.0016;g=nd('ShaderNodeNewGeometry');dp=nd('ShaderNodeVectorMath',operation='DOT_PRODUCT');L.new(bv.outputs[0],dp.inputs[0]);L.new(g.outputs['Normal'],dp.inputs[1])
    edge=rng(dp.outputs['Value'],.93,.78);edge=M('MULTIPLY',edge,rng(no(260,5),.36,.60))
    s1=rng(no(70,3,(1,26,1),(0,0,.5)),.655,.70);s2=rng(no(90,3,(1,30,1),(0,0,-.9)),.665,.71);sc=M('MULTIPLY',M('ADD',s1,s2),scr)
    w=M('ADD',edge,M('MULTIPLY',sc,.35));mx=nd('ShaderNodeMix',data_type='RGBA');L.new(w,mx.inputs[0]);mx.inputs[6].default_value=(*base,1);mx.inputs[7].default_value=(*wear,1);L.new(mx.outputs[2],b.inputs['Base Color'])
    oil=no(55,5,dist=1.6);ring=no(95,1);rr=M('MULTIPLY',rng(ring,.60,.625),rng(ring,.665,.64))
    ro=M('ADD',M('ADD',rng(oil,.35,.68,rough*.7,min(1,rough+.28)),M('MULTIPLY',sc,.18)),M('MULTIPLY',rr,.22));L.new(ro,b.inputs['Roughness'])
    if wearm:L.new(M('MAXIMUM',w,metal),b.inputs['Metallic'])
    bp=nd('ShaderNodeBump');bp.inputs['Strength'].default_value=bump;bp.inputs['Distance'].default_value=.0002;hh=nd('ShaderNodeMath',operation='SUBTRACT');L.new(no(1500,2),hh.inputs[0]);L.new(sc,hh.inputs[1]);L.new(hh.outputs[0],bp.inputs['Height']);L.new(bv.outputs[0],bp.inputs['Normal']);L.new(bp.outputs[0],b.inputs['Normal']);b.inputs['Coat Weight'].default_value=coat;return m
def setm(n,m):
    for q in O[n].material_slots:q.link='OBJECT';q.material=m
FOB=nmat('匙壳_旧塑料',(.012,.012,.013),.30,wear=(.20,.19,.18),scr=1.,bump=.35);BTN=nmat('匙键_橡胶',(.020,.020,.021),.58,wear=(.13,.125,.12),scr=.5,bump=.6)
NIC=nmat('匙_镀镍',(.62,.60,.56),.20,1,wear=(.45,.36,.20),scr=1.,bump=.2);BRS=nmat('匙_黄铜',(.60,.40,.15),.30,1,wear=(.75,.58,.30),scr=1.,bump=.2)
setm('钥匙壳',FOB);setm('钥匙_亮边',NIC);setm('钥匙圈',NIC)
for k in range(4):setm('钥匙键%d'%k,BTN)
def flat(name,outline,holes,th,mt,M4,bev=.0003):
    cu=D.curves.new(name,'CURVE');cu.dimensions='2D';cu.fill_mode='BOTH';cu.extrude=th/2;cu.bevel_depth=bev;cu.bevel_resolution=2
    for ps in(outline,*holes):
        sp=cu.splines.new('POLY');sp.points.add(len(ps)-1);sp.use_cyclic_u=True
        for q,(x,y) in zip(sp.points,ps):q.co=(x,y,0,1)
    cu.materials.append(mt);o=fx.link(D.objects.new(name,cu));o.parent=kroot;o.matrix_local=M4;return o
circ=lambda cx,cy,rd,n=28:[(cx+rd*math.cos(2*pi*i/n),cy+rd*math.sin(2*pi*i/n)) for i in range(n)]

ICO=fx.mat('匙_图标',(.62,.62,.60),.55);ICR=fx.mat('匙_图标红',(.62,.03,.02),.5)
for k in range(4):
    y=.016-k*.0125;Mt=Matrix.Translation((0,y,.00865));q=.0011
    if k<2:
        flat('图标_锁体',[(-.0021,-.0024),(.0021,-.0024),(.0021,.0006),(-.0021,.0006)],[],.00016,ICO,Mt,.00004)
        dx=0 if k==0 else .0019;a=[(dx+.0015*math.cos(t),.0006+.0017*math.sin(t)) for t in[pi*i/12 for i in range(13)]];b_=[(dx+.0010*math.cos(t),.0006+.0012*math.sin(t)) for t in[pi*i/12 for i in range(12,-1,-1)]]
        flat('图标_锁梁',a+b_,[],.00016,ICO,Mt,.00003)
    elif k==2:flat('图标_喇叭',[(-.0026,-.0009),(-.0012,-.0009),(.0013,-.0022),(.0013,.0022),(-.0012,.0009),(-.0026,.0009)],[],.00016,ICR,Mt,.00004)
    else:flat('图标_后厢',[(-.0028,-.0012),(.0028,-.0012),(.0028,.0004),(.0010,.0006),(-.0002,.0024),(-.0016,.0024),(-.0014,.0019),(-.0005,.0019),(.0004,.0004),(-.0028,.0004)],[],.00016,ICO,Mt,.00004)
O['钥匙键2'].scale=(1,1,1)

def blade(name,L_,w,teeth,mt,ang,lift,tilt):
    hd=[(.0118*math.cos(t)*(1.08 if abs(math.cos(t))>.7 else 1),-.0105+.0108*math.sin(t)) for t in[-1.18+i*(2*pi-.78)/30 for i in range(31)]]
    hd=[(.0118*math.cos(t),-.0105+.0112*math.sin(t)) for t in[-pi/2+.38+i*(2*pi-.76)/34 for i in range(35)]]
    y0=-.0212;left=[(-w/2,y0-.001),(-w/2,-L_+.003),(-w*.15,-L_)];rt=[(w*.2,-L_)];n=len(teeth);span=L_-.006+y0
    yy=-L_+.002
    for d_ in teeth:rt+=[(w/2-d_,yy),(w/2-d_*.9,yy+.0016),(w/2-.0002,yy+.0030)];yy+=span/n*.92
    rt+=[(w/2,min(yy,y0-.004)),(w/2,y0-.001)]
    o=flat(name,hd+left+rt,[circ(0,-.0045,.0031)],.0020,mt,Matrix.Translation((0,.0600,-.006+lift))@Matrix.Rotation(ang,4,'Z')@Matrix.Rotation(tilt,4,'X'),.00028)
    for sx in(-.0012,.0011):
        g_=flat(name+'_槽',[(sx-.0004,-L_+.006),(sx+.0004,-L_+.006),(sx+.0004,y0+.002),(sx-.0004,y0+.002)],[],.00215,fx.mat('匙槽',(.05,.042,.03),.6,1),Matrix.Identity(4),.00002);g_.parent=o;g_.matrix_local=Matrix.Translation((0,0,.0002))
    return o
bl1=blade('钥匙片_镍',.054,.0084,(.0026,.0014,.0030,.0018,.0024),NIC,-1.30,.0006,.05)
bl2=blade('钥匙片_铜',.047,.0078,(.0016,.0028,.0020,.0030),BRS,-.72+-1.45,.0030,.07)

b=bmesh.new();Q=random.Random(55)
for i in range(64):
    x,y=Q.gauss(.02,.05),Q.gauss(.15,.065)
    if abs(x)>.095 or not .075<y<.335 or (V((x,y,0))-V((.03,.165,0))).length<.036:continue
    rd=Q.choice((.0007,.001,.0013,.0018,.0025));bmesh.ops.create_icosphere(b,subdivisions=3,radius=rd,matrix=Matrix.Translation((x,y,top(x,y)-rd*.05))@Matrix.Diagonal((Q.uniform(.9,1.3),Q.uniform(.9,1.3),.55,1)))
me=D.meshes.new('水珠');b.to_mesh(me);b.free();me.shade_smooth();me.materials.append(fx.mat('水珠',(1,1,1),.0,trans=1,ior=1.333));fx.link(D.objects.new('水珠',me))
b=bmesh.new()
for i in range(420):
    x,y=Q.uniform(-.10,.10),Q.uniform(.07,.34);rd=Q.uniform(.00012,.0004);bmesh.ops.create_icosphere(b,subdivisions=1,radius=rd,matrix=Matrix.Translation((x,y,top(x,y)+rd*.4))@Matrix.Rotation(Q.uniform(0,6),4,'Z')@Matrix.Diagonal((Q.choice((1,1,1.8,5)),1,.7,1)))
me=D.meshes.new('灰粒');b.to_mesh(me);b.free();me.materials.append(fx.mat('灰粒',(.42,.39,.34),.9));fx.link(D.objects.new('灰粒',me))

lm=D.materials['N_黑皮'].copy();lm.name='N_黑皮_扶手'
for q in arm.material_slots:q.link='OBJECT';q.material=lm
nt=lm.node_tree;pb=fx.bsdf(lm);old=pb.inputs['Normal'].links[0].from_socket if pb.inputs['Normal'].is_linked else None
tc=nt.nodes.new('ShaderNodeTexCoord');vo=nt.nodes.new('ShaderNodeTexVoronoi');vo.feature='DISTANCE_TO_EDGE';vo.inputs['Scale'].default_value=620;n0=nt.nodes.new('ShaderNodeTexNoise');n0.inputs['Scale'].default_value=300;wp=nt.nodes.new('ShaderNodeVectorMath');wp.operation='MULTIPLY_ADD';nt.links.new(n0.outputs[1],wp.inputs[0]);wp.inputs[1].default_value=(.0016,)*3;nt.links.new(tc.outputs['Object'],wp.inputs[2]);nt.links.new(tc.outputs['Object'],n0.inputs['Vector']);nt.links.new(wp.outputs[0],vo.inputs['Vector'])
gr=nt.nodes.new('ShaderNodeMapRange');gr.interpolation_type='SMOOTHSTEP';gr.inputs[1].default_value=0;gr.inputs[2].default_value=.16;nt.links.new(vo.outputs['Distance'],gr.inputs[0])
b1=nt.nodes.new('ShaderNodeBump');b1.inputs['Strength'].default_value=.55;b1.inputs['Distance'].default_value=.00035;nt.links.new(gr.outputs[0],b1.inputs['Height'])
if old:nt.links.new(old,b1.inputs['Normal'])
n5=nt.nodes.new('ShaderNodeTexNoise');n5.inputs['Scale'].default_value=17;n5.inputs['Detail'].default_value=5;n5.inputs['Distortion'].default_value=2.2;nt.links.new(tc.outputs['Object'],n5.inputs['Vector']);rd_=nt.nodes.new('ShaderNodeMath');rd_.operation='ABSOLUTE';sb=nt.nodes.new('ShaderNodeMath');sb.operation='SUBTRACT';nt.links.new(n5.outputs[0],sb.inputs[0]);sb.inputs[1].default_value=.5;nt.links.new(sb.outputs[0],rd_.inputs[0]);cr=nt.nodes.new('ShaderNodeMapRange');cr.interpolation_type='SMOOTHSTEP';cr.inputs[1].default_value=0;cr.inputs[2].default_value=.045;nt.links.new(rd_.outputs[0],cr.inputs[0])
b2=nt.nodes.new('ShaderNodeBump');b2.inputs['Strength'].default_value=.28;b2.inputs['Distance'].default_value=.0008;nt.links.new(cr.outputs[0],b2.inputs['Height']);nt.links.new(b1.outputs[0],b2.inputs['Normal']);nt.links.new(b2.outputs[0],pb.inputs['Normal'])

for nm in('仪表台_上软包','仪表台_亮条','仪表台_亮条2','仪表台_饰条','仪表台_缝线','仪表台_缝线2'):
    pad=O[nm];pad.data=pad.data.copy();b=bmesh.new();b.from_mesh(pad.data);b.transform(pad.matrix_world);n0=len(b.verts)
    for co,no in(((.203,0,0),(1,0,0)),((.609,0,0),(1,0,0)),((0,0,1.012),(0,0,1)),((0,-.815,0),(0,1,0))):bmesh.ops.bisect_plane(b,geom=b.verts[:]+b.edges[:]+b.faces[:],plane_co=co,plane_no=no,dist=1e-5)
    kill=[q for q in b.faces if .203<q.calc_center_median().x<.609 and q.calc_center_median().y>-.815 and q.calc_center_median().z>1.012]
    bmesh.ops.delete(b,geom=kill,context='FACES');b.transform(pad.matrix_world.inverted());b.to_mesh(pad.data);b.free();print('挖开',nm,len(kill),'面')

nd=O['指针_转速'];nd.rotation_mode='XYZ';b=nd.rotation_euler.z
fx.key(nd,'rotation_euler',[(f,b+.035*fx.wob(f*.22,3)+.012*math.sin(f*1.9)-.16*sm((f-HEAT)/8)*math.exp(-max(0,f-HEAT)/45)) for f in range(0,N+2)],2,'LINEAR')

import bmesh
def cyl(name,p,rad,h,mt):
    b=bmesh.new();bmesh.ops.create_cone(b,cap_ends=True,segments=24,radius1=rad,radius2=rad*.92,depth=h,matrix=Matrix.Translation((0,0,h/2)));bmesh.ops.bevel(b,geom=[e for e in b.edges if abs(e.verts[0].co.z-e.verts[1].co.z)<1e-6],offset=rad*.22,segments=3)
    me=D.meshes.new(name);b.to_mesh(me);b.free();me.shade_smooth();me.materials.append(mt);o=fx.link(D.objects.new(name,me));o.parent=door;o.matrix_parent_inverse=door.matrix_world.inverted();o.location=p;return o
S.frame_set(45);bpy.context.view_layer.update()
LK=V((.683,.075,1.132));black=fx.mat('锁钮黑',(.02,.02,.022),.32)
cyl('锁钮座',LK,.0115,.009,D.materials['N_镀铬']);cyl('锁钮红圈',LK+V((0,0,.008)),.0052,.018,fx.mat('锁钮红',(.75,.02,.012),.35,emit=(1,.03,.015),strength=.25));cyl('锁钮帽',LK+V((0,0,.025)),.0072,.024,black);cyl('锁钮亮圈',LK+V((0,0,.0245)),.0080,.0032,D.materials['N_镀铬'])
ll=fx.area('锁钮光',(.545,.235,1.36),LK+V((0,0,.02)),.045,0,(1,.70,.40));ll.data.spread=math.radians(34);fx.key(ll.data,'energy',[(198,0),(214,.55),(238,.55),(250,0)]);ll.visible_camera=False
l2=fx.area('锁钮补',(.40,-.16,1.22),LK+V((0,0,.02)),.05,0,(.62,.74,1));l2.data.spread=math.radians(16);fx.key(l2.data,'energy',[(198,0),(214,.10),(238,.10),(250,0)]);l2.visible_camera=False

glass=O['WINDSHIELD_HAZE'];dg=bpy.context.evaluated_depsgraph_get();bv=BVHTree.FromObject(glass,dg);Mi=glass.matrix_world.inverted()
def ws(x,z):
    h=bv.ray_cast(Mi@V((x,-.1,z)),V((0,-1,0)));return glass.matrix_world@h[0]
tx,tz=-.22,1.31;trail=[(-.47,130),(-.335,140),(-.21,125),(-.085,146),(.06,134),(.19,154)]
def fog(name):
    m=D.materials.new(name);m.use_nodes=True;nt=m.node_tree;NN=nt.nodes;L=nt.links;NN.clear()
    def nd(t,**k):
        n=NN.new(t)
        for a,b in k.items():setattr(n,a,b)
        return n
    def M(op,a,b=None,c=None,clamp=False):
        n=nd('ShaderNodeMath',operation=op,use_clamp=clamp)
        for i,x in enumerate((a,b,c)):
            if x is None:continue
            if isinstance(x,(int,float)):n.inputs[i].default_value=x
            else:L.new(x,n.inputs[i])
        return n.outputs[0]
    def ss(x,a,b,lo=0.,hi=1.):
        n=nd('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP');L.new(x,n.inputs[0])
        for i,v in enumerate((a,b,lo,hi)):n.inputs[i+1].default_value=v
        return n.outputs[0]
    def V_(pts,interp='LINEAR'):
        n=nd('ShaderNodeValue');fx.key(n.outputs[0],'default_value',pts,interp=interp);return n.outputs[0]
    g=nd('ShaderNodeNewGeometry');sp=nd('ShaderNodeSeparateXYZ');L.new(g.outputs['Position'],sp.inputs[0]);x,y,z=sp.outputs
    def noise(sc,det=4):
        n=nd('ShaderNodeTexNoise');n.inputs['Scale'].default_value=sc;n.inputs['Detail'].default_value=det;L.new(g.outputs['Position'],n.inputs['Vector']);return n.outputs[0]
    n1=noise(5);n2=noise(38,3);n3=noise(260,2)

    arch=M('MULTIPLY',M('COSINE',M('MULTIPLY',M('ADD',x,.30),2*pi/.42)),.026)
    front=M('ADD',M('SUBTRACT',M('SUBTRACT',z,1.10),arch),M('ADD',M('MULTIPLY',M('SUBTRACT',n1,.5),.17),M('MULTIPLY',M('SUBTRACT',n2,.5),.035)))
    TT=V_([(0,-.02),(HEAT+2,-.015),(126,.05),(150,.14),(176,.24),(232,.36),(N,.5)],'BEZIER')
    d=M('SUBTRACT',front,TT);a=ss(d,0,.035);rim=M('MULTIPLY',ss(d,0,.012),ss(d,.012,.034,1,0))

    for i,(xi,f0) in enumerate(trail):
        ln=V_([(0,0),(f0,0),(f0+20,.045),(f0+60,.20)]);wx=M('ABSOLUTE',M('ADD',M('SUBTRACT',x,xi),M('MULTIPLY',M('SUBTRACT',n2,.5),.012)))
        wid=M('MULTIPLY',ss(M('SUBTRACT',tz+.03,z),0,.02),ss(M('SUBTRACT',M('SUBTRACT',z,tz+.03),M('MULTIPLY',ln,-1)),-.004,.006));hit=M('MULTIPLY',ss(wx,.006,.017,1,0),M('MULTIPLY',wid,M('GREATER_THAN',ln,.001)));a=M('MULTIPLY',a,M('SUBTRACT',1,M('MULTIPLY',hit,.9)))

    fr=V_([(0,.3),(OPEN,.3),(OPEN+34,1),(124,.9),(162,0)],'BEZIER')
    bx=M('MULTIPLY',ss(M('ABSOLUTE',M('SUBTRACT',x,tx)),.26,.40,1,0),ss(M('ABSOLUTE',M('SUBTRACT',z,tz+.005)),.045,.10,1,0));fr=M('MULTIPLY',fr,bx)
    dens=M('ADD',M('ADD',.84,M('MULTIPLY',M('SUBTRACT',n1,.5),.5)),M('ADD',M('MULTIPLY',fr,.30),M('MULTIPLY',M('SUBTRACT',n3,.5),M('ADD',.12,M('MULTIPLY',fr,.5)))))

    def ridge(sc,dist,rot,st):
        mp=nd('ShaderNodeMapping');mp.inputs['Rotation'].default_value=rot;mp.inputs['Scale'].default_value=st;L.new(g.outputs['Position'],mp.inputs[0])
        n=nd('ShaderNodeTexNoise');n.inputs['Scale'].default_value=sc;n.inputs['Detail'].default_value=5;n.inputs['Roughness'].default_value=.62;n.inputs['Distortion'].default_value=dist;L.new(mp.outputs[0],n.inputs['Vector'])
        return ss(M('ABSOLUTE',M('SUBTRACT',n.outputs[0],.5)),0,.055,1,0)
    fern=M('MAXIMUM',ridge(16,1.4,(0,0,.7),(1,.35,1)),M('MULTIPLY',ridge(44,.9,(0,0,-.6),(1,.30,1)),.8))
    edge=M('MAXIMUM',ss(z,1.24,1.46),ss(M('ABSOLUTE',x),.30,.62));ice=M('MULTIPLY',fern,M('ADD',.18,M('MULTIPLY',edge,.70)))
    al=M('MULTIPLY',M('MULTIPLY',a,dens,clamp=True),.30);al=M('MAXIMUM',al,M('MULTIPLY',a,M('MULTIPLY',ice,.95)));al=M('MAXIMUM',al,M('MULTIPLY',a,M('MULTIPLY',ss(n3,.60,.68),.55)));al=M('MAXIMUM',al,M('MULTIPLY',M('MULTIPLY',rim,ss(n3,.5,.62)),.8));al=M('MINIMUM',M('MAXIMUM',al,.012),.96)
    tl=nd('ShaderNodeBsdfTranslucent');tl.inputs[0].default_value=(.72,.80,.90,1);df=nd('ShaderNodeBsdfDiffuse');df.inputs[0].default_value=(.50,.57,.66,1)
    ae=nd('ShaderNodeMixShader');ae.inputs[0].default_value=.38;L.new(tl.outputs[0],ae.inputs[1]);L.new(df.outputs[0],ae.inputs[2]);rf=nd('ShaderNodeBsdfRefraction');rf.inputs['Roughness'].default_value=.62;rf.inputs['IOR'].default_value=1.05;rf.inputs[0].default_value=(.92,.96,1,1);ad=nd('ShaderNodeMixShader');ad.inputs[0].default_value=.62;L.new(ae.outputs[0],ad.inputs[1]);L.new(rf.outputs[0],ad.inputs[2])
    tp=nd('ShaderNodeBsdfTransparent');mx=nd('ShaderNodeMixShader');L.new(al,mx.inputs[0]);L.new(tp.outputs[0],mx.inputs[1]);L.new(ad.outputs[0],mx.inputs[2]);out=nd('ShaderNodeOutputMaterial');L.new(mx.outputs[0],out.inputs[0]);return m
fm=fog('风挡_化雾')
for s in glass.material_slots:s.material=fm
glass.visible_shadow=False

S.frame_set(1)
fx.steam((.60,-.05,.98),OPEN+70,direction=(-1,-.35,-.25),speed=.55,rise=-.05,size=(.05,.34),life=48,rate=5,density=.5,color=(.78,.88,1),seed=5,start=OPEN+4,end=OPEN+46,name='冷气')
for i,x in enumerate((-.52,-.30,-.06)):fx.steam((x,-1.10,1.115),N,direction=(0,.25,1),speed=.16,rise=.08,size=(.02,.10),life=44,rate=7,density=.085,color=(1,.93,.85),seed=20+i,start=HEAT+4,end=190,name='暖气')

OUT=D.objects.new('窗外',None);fx.link(OUT)
def emi(name,col,st):
    m=D.materials.new(name);m.use_nodes=True;n=m.node_tree;n.nodes.clear();e=n.nodes.new('ShaderNodeEmission');e.inputs[0].default_value=(*col,1);e.inputs[1].default_value=st;n.links.new(e.outputs[0],n.nodes.new('ShaderNodeOutputMaterial').inputs[0]);return m
def put(me,name,loc,sc=(1,1,1)):
    o=fx.link(D.objects.new(name,me));o.location=loc;o.scale=sc;o.parent=OUT;return o
import bmesh
def ballmesh(name,pts,rad,mat):
    b=bmesh.new()
    for p in pts:bmesh.ops.create_icosphere(b,subdivisions=1,radius=rad,matrix=Matrix.Translation(p))
    me=D.meshes.new(name);b.to_mesh(me);b.free();me.materials.append(mat);return put(me,name,(0,0,0))
def boxm(name,c,s,mat):
    b=bmesh.new();bmesh.ops.create_cube(b,size=1,matrix=Matrix.Translation(c)@Matrix.Diagonal((*s,1)));me=D.meshes.new(name);b.to_mesh(me);b.free();me.materials.append(mat);return put(me,name,(0,0,0))
cols=[('红',(1,.045,.02),46),('金',(1,.52,.14),40),('绿',(.05,1,.16),26),('蓝',(.06,.22,1),52),('橙',(1,.24,.03),44),('粉',(1,.10,.32),38)]
pts={c[0]:[] for c in cols}
def strand(a,b,n,sag):
    a,b=V(a),V(b);k=R.randrange(6)
    for i in range(n+1):
        t=i/n;p=a.lerp(b,t);p.z-=sag*4*t*(1-t);p+=V((R.gauss(0,.03),R.gauss(0,.03),R.gauss(0,.03)));pts[cols[(i+k)%6][0]].append(p)
for y,z in((-7.5,3.1),(-10.5,3.6),(-14,4.2),(-19,5.0)):strand((-5.2,y,z),(5.4,y-.6,z+.2),17,.75)
for s in(-1,1):
    for z,y0 in((2.2,-22),(3.2,-20),(1.35,-16)):strand((s*5.0,y0,z),(s*4.7,6,z),44,.10)
for c in((-3.7,-5.8),(3.9,-8.2),(-3.8,-12.5)):
    for i in range(46):
        a=i*.9;h=i/46;pts[cols[i%6][0]].append(V((c[0]+math.cos(a)*(.75-.6*h),c[1]+math.sin(a)*(.75-.6*h),.5+2.1*h)))
for i in range(15):pts[cols[i%6][0]].append(V((2.15+.12*math.sin(i*1.7),-1.5+i*.24,.07+.05*(i%3))))
for i,(n,c,e) in enumerate(cols):
    o=ballmesh('彩灯_'+n,pts[n],.034,emi('彩灯_'+n,c,e));o.visible_diffuse=False
    st=o.active_material.node_tree.nodes['Emission'].inputs[1];fx.key(st,'default_value',[(f,e*(1+.32*fx.wob(f/13+i*3,i))) for f in range(0,N+2,4)])
ballmesh('街灯',[V((3.6,-9,4.6)),V((-4.1,-17,4.8)),V((3.8,-27,5.0)),V((-4.2,7,4.6)),V((3.7,2.5,4.7))],.15,emi('街灯',(1,.42,.12),7))
wall=fx.mat('夜墙',(.055,.042,.038),.9);snowm=fx.mat('地雪',(.10,.105,.125),.8);warm=emi('窗光',(1,.42,.12),.9);cool=emi('电视光',(.25,.42,1),.6);boxm('街尽头',(0,-37,6),(40,.3,12),emi('夜雾',(.55,.26,.10),.05));boxm('车后夜',(0,24,6),(40,.3,12),D.materials['夜雾'])
boxm('地雪',(0,-4,-.06),(40,70,.1),snowm)
for s in(-1,1):
    y=-34
    while y<10:
        w=R.uniform(4,6);h=R.uniform(5.5,8.5);boxm('房',(s*8.2,y+w/2,h/2),(5.5,w-.2,h),wall)
        for q in range(4):
            if R.random()<.62:boxm('窗',(s*5.43,y+R.uniform(.8,w-.8),R.choice((1.7,1.9,4.3,4.6))),(.04,R.uniform(.6,1.0),R.uniform(.8,1.2)),warm if R.random()<.8 else cool)
        y+=w

cx,cy=-5.35,-6.2
boxm('会门框',(cx,cy,1.15),(.06,1.15,2.3),fx.mat('会门',(.05,.012,.008),.5));boxm('会门缝光',(cx+.04,cy+.05,1.2),(.03,.50,1.9),emi('会门缝光',(1,.40,.10),7))
ballmesh('会门灯',[V((cx+.28,cy,2.62))],.12,emi('会门灯',(1,.60,.24),12));boxm('会木牌',(cx+.04,cy,3.05),(.05,1.9,.42),emi('会木牌',(.75,.13,.05),1.1))
l=D.lights.new('会门灯光','POINT');l.energy=160;l.color=(1,.55,.22);l.shadow_soft_size=.12;lo=fx.link(D.objects.new('会门灯光',l));lo.location=(cx+.5,cy,2.5);lo.parent=OUT

for x,y in((-3.4,-9.5),(3.3,-6.5),(3.3,-12.5),(-3.4,-15.5)):boxm('停车',(x,y,.62),(1.8,4.5,.95),wall);boxm('停车雪',(x,y,1.22),(1.6,2.6,.5),snowm)
fx.snow((0,-7,2.6),(16,16,6),3600,fall=1.05,wind=(.4,.18),flake=.012,seed=8,glow=.55,avoid=(-1.05,1.05,-2.45,3.9,1.95),name='窗外雪')
fx.snow((2.0,-.2,1.6),(1.7,4,3.0),420,fall=.95,wind=(-.18,.05),flake=.0065,seed=9,glow=.35,avoid=(-1.05,1.05,-2.45,3.9,1.95),name='门外雪')

fx.key(OUT,'rotation_euler',[(0,0),(SLAM,0),(SLAM+3,.006),(SLAM+7,-.004),(SLAM+12,.002),(SLAM+18,0),(SHUT,0),(SHUT+3,.005),(SHUT+8,-.003),(SHUT+15,0)],1)

for n,dx in(('CURTAIN_FRONT_L',.042),('CURTAIN_FRONT_R',-.042)):
    for q in(n,n+'_rings'):O[q].location.x+=dx
    kb=O[n].data.shape_keys.key_blocks
    for f in range(0,N+2,3):
        t1=(f-SLAM)/30;t2=(f-SHUT)/30;v=(.35*math.exp(-1.3*t1)*math.sin(4*t1) if t1>0 else 0)+(.6*math.exp(-1.1*t2)*math.sin(4.2*t2) if t2>0 else 0)
        kb['前荡'].value=max(0,v);kb['后荡'].value=max(0,-v)
        for q in('前荡','后荡'):kb[q].keyframe_insert('value',frame=f)

g=fx.area('棺光',(-.30,.70,1.16),(0,1.02,1.0),.06,0,(1,.62,.30),.34);g.visible_camera=False
fx.key(g.data,'energy',[(SHUT-12,.2),(246,1.3),(264,1.3),(290,.7),(N,.7)])

for f in range(SHUT-8,N+2,2):
    g.location=(fx.lerp(-.30,.28,sm((f-236)/60)),.70,1.16);g.rotation_euler=(V((0,1.02,1.0))-g.location).to_track_quat('-Z','Y').to_euler();g.keyframe_insert('location',frame=f);g.keyframe_insert('rotation_euler',frame=f)
fx.linear(g)
fl=fx.area('花光',(.30,1.62,1.74),(0,1.36,1.45),.10,0,(1,.80,.58),0);fl.visible_camera=False;fl.data.spread=r(80);fx.key(fl.data,'energy',[(236,0),(250,.9),(266,.9),(284,0)])

WARM=(1,.56,.22)
kl=fx.area('主光_侧后暖',(.135,.475,.905),KEY+V((-.02,.0,0)),.07,0,WARM,.05);kl.visible_camera=False;kl.data.spread=r(75)
fx.key(kl.data,'energy',[(0,.5),(56,.5),(66,.05),(234,.05),(250,.9),(N,1.0)])
kr=fx.area('街光_冷',(-.70,-.42,1.42),KEY,.16,0,(.42,.62,1),.30);kr.visible_camera=False;kr.data.spread=r(50)
fx.key(kr.data,'energy',[(0,1.2),(60,.2),(240,.2),(262,.8),(N,.8)])
kg=fx.area('车灯扫光',(.12,.52,1.10),KEY,.02,0,(1,.90,.74),.20);kg.visible_camera=False;kg.data.spread=r(60)
fx.key(kg.data,'energy',[(262,0),(280,.18),(N,.18)])
for f in range(256,N+2,2):
    t=sm((f-264)/90);kg.location=(fx.lerp(.13,-.13,t),.50,1.06);kg.rotation_euler=(KEY-kg.location).to_track_quat('-Z','Y').to_euler();kg.keyframe_insert('location',frame=f);kg.keyframe_insert('rotation_euler',frame=f)
fx.linear(kg)

S.frame_set(100);bpy.context.view_layer.update();wd=P.ob['空调_窗片_左'];c_=wd.matrix_world@(sum((V(v) for v in wd.bound_box),V())/8)
T.note('21℃',c_+V((.115,0,-.022)),c_+V((.014,0,-.010)),72,DIAL[0]+2);T.note('26℃',c_+V((.115,0,-.022)),c_+V((.014,0,-.010)),DIAL[2]+1,117)
T.speak('Richie','他这辈子最怕冷。',en='He always hated the cold.',start=114,dur=60)
T.speak('他','开着吧。',en='Leave it on.',start=182,dur=38)
S.frame_set(1)
look.wear(.8,skip=('水珠','灰粒','雾','彩灯','街灯','会','窗光','STEAM','气','匙','PC_','扶手','LOOK','ROSE','S16','CAB_','DASH_'))
T.finish(cam)
