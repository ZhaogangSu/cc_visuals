import sys,os
ROOT=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..'));sys.path.insert(0,os.path.join(ROOT,'lib'))
from s23 import *
import look
END=435;begin(END,exposure=.95);S.view_settings.look='AgX - Medium High Contrast'
finestone('浴窗石窗台','石墙北');O('铅笔').data.bevel_resolution=10
SILL=.8035;TAU=math.tau

def solid(n,col,rough=.3,metal=0,coat=0):
    m=D.materials.new(n);m.use_nodes=True;I=m.node_tree.nodes['Principled BSDF'].inputs;I['Base Color'].default_value=(*col,1);I['Roughness'].default_value=rough;I['Metallic'].default_value=metal;I['Coat Weight'].default_value=coat;return m
def glass(n,tint,ior=1.5,shadow=None):
    """render script"""
    m=mat_water(n,tint,ior);t=next(x for x in m.node_tree.nodes if x.type=='BSDF_TRANSPARENT');t.inputs[0].default_value=(*(shadow or [c**.6 for c in tint]),1);return m
WET=mat_water('wetdrop');CLEAR=glass('g_clear',(.97,.99,.98));BLACK=solid('g_black',(.012,.012,.014),.12);GOLD=solid('g_gold',(.83,.58,.27),.16,1);SILV=solid('g_silver',(.8,.81,.82),.14,1)
def wear(m,amt=1.0):
    """render script"""
    t=m.node_tree;b=next((n for n in t.nodes if n.type=='BSDF_PRINCIPLED'),None)
    if not b or b.inputs['Roughness'].is_linked or b.inputs['Normal'].is_linked:return
    r=b.inputs['Roughness'].default_value;N,L=t.nodes.new,t.links.new;tc=N('ShaderNodeNewGeometry');a=N('ShaderNodeTexNoise');a.inputs['Scale'].default_value=75;a.inputs['Detail'].default_value=7;a.inputs['Distortion'].default_value=1.2;L(tc.outputs['Position'],a.inputs['Vector'])
    mr=N('ShaderNodeMapRange');mr.inputs[1].default_value=.36;mr.inputs[2].default_value=.68;mr.inputs[3].default_value=max(.05,r*.6);mr.inputs[4].default_value=min(.75,r+.28*amt);L(a.outputs[0],mr.inputs[0]);L(mr.outputs[0],b.inputs['Roughness'])
    c=N('ShaderNodeTexNoise');c.inputs['Scale'].default_value=900;c.inputs['Detail'].default_value=2;L(tc.outputs['Position'],c.inputs['Vector']);u=N('ShaderNodeBump');u.inputs['Strength'].default_value=.10*amt;u.inputs['Distance'].default_value=.0004;L(c.outputs[0],u.inputs['Height']);L(u.outputs[0],b.inputs['Normal'])

def lathe(name,prof,mat,at,seg=56,rot=0):
    """render script"""
    vs=[];fs=[];n=len(prof)
    for r,z in prof:
        for k in range(seg):a=TAU*k/seg;vs.append((r*math.cos(a)/1000,r*math.sin(a)/1000,z/1000))
    for i in range(n-1):
        for k in range(seg):fs.append((i*seg+k,i*seg+(k+1)%seg,(i+1)*seg+(k+1)%seg,(i+1)*seg+k))
    for i,fl in((0,True),(n-1,False)):
        if prof[i][0]>.01:f=[i*seg+k for k in range(seg)];fs.append(f[::-1] if fl else f)
    me=D.meshes.new(name);me.from_pydata(vs,[],fs);me.materials.append(mat);me.polygons.foreach_set('use_smooth',[len(f)==4 for f in fs]);me.set_sharp_from_angle(angle=math.radians(38));o=link(D.objects.new(name,me));o.location=at;o.rotation_euler=(0,0,rot);return o
def rnded(r,z0,z1,b=1.5):return [(r-b,z0),(r-b*.3,z0+b*.3),(r,z0+b),(r,z1-b),(r-b*.3,z1-b*.3),(r-b,z1)]
NEW=[]
def polish(x,y,col,h=26,r=11,cap=BLACK):
    p=solid('nail',col,.12,.0,1);NEW.append(lathe('甲油',rnded(r,0,h,2.5)+[(5,h+1.5),(5,h+3)],CLEAR,(x,y,SILL)));lathe('甲油料',rnded(r-1.6,1.8,h-3,2),p,(x,y,SILL));lathe('甲油盖',rnded(5.6,h+2,h+30,.8),cap,(x,y,SILL))
def bottle(x,y,r,h,tint,liquid,cap,level=.7,caph=18,capr=None):
    c=capr or r*.55;NEW.append(lathe('玻瓶',rnded(r,0,h,3)[:-1]+[(r*.75,h+3),(c*.8,h+6),(c*.8,h+9)],glass('gb',tint),(x,y,SILL)));lathe('玻瓶液',rnded(r-1.6,2.5,h*level,2),glass('gl',liquid,1.36),(x,y,SILL));return lathe('玻瓶盖',rnded(c,h+7,h+7+caph,1),cap,(x,y,SILL))

def shift(pre,d):
    for o in D.objects:
        if o.name.startswith(pre) and not(o.parent and o.parent.name.startswith(pre)):o.location=o.location+V(d)
shift(('面霜',),(.613,.003,0));shift(('卸妆棉',),(-.004,.014,0));shift(('铅笔',),(.040,.0,0));shift(('发夹',),(.030,.012,0));O('香水_把手').rotation_euler.rotate_axis('Z',math.radians(26));shift(('小瓶.003','小瓶盖.003','瓶液.001'),(-.609,0,0));O('香水_把手').location+=V((.255,-.012,0));shift(('棉签',),(.112,.055,0));shift(('小瓶.002','小瓶盖.002'),(.708,.035,0))
JAR=V((4.688,2.968,.835));JO=V((4.42,2.968,.85));LS=V((3.965,2.965,SILL))
polish(4.532,2.962,(.42,.006,.02),28,11);polish(4.335,2.955,(.55,.09,.12),24,10.5,GOLD);polish(4.214,2.957,(.012,.035,.10),26,11);polish(4.026,2.990,(.62,.22,.20),23,9.5,GOLD);polish(4.752,3.052,(.30,.004,.05),26,10);polish(4.375,3.108,(.6,.3,.05),25,10);polish(4.118,3.105,(.35,.01,.02),25,10)
polish(4.905,2.945,(.72,.24,.26),25,11,SILV);polish(4.128,2.957,(.45,.01,.015),24,10)
bottle(4.722,3.090,19,96,(.93,.97,.99),(.45,.74,.90),SILV,.62,22);bottle(4.474,3.100,16,62,(.30,.085,.012),(.36,.12,.02),BLACK,.6,14,9);lathe('滴管头',[(7,0),(7.6,3),(7,12),(6,20),(4.5,25),(2,27.5),(.01,28)],solid('rub',(.02,.02,.02),.55),(4.474,3.100,SILL+.083))
bottle(4.226,3.052,20,70,(.98,.80,.80),(.93,.50,.48),GOLD,.55,24,13);bottle(4.362,3.050,19,56,(.95,.98,.96),(.86,.66,.22),BLACK,.72,16,11);bottle(4.600,3.100,15,74,(.94,.98,.96),(.80,.88,.50),GOLD,.5,18);bottle(4.092,3.052,17,88,(.96,.98,1),(.88,.52,.24),SILV,.58,20)
bottle(4.165,2.985,17,58,(.98,.95,.86),(.86,.55,.13),GOLD,.6,22,11)
for n in('小瓶.007','小瓶盖.007','瓶液.002'):O(n).location.x+=.075

def tube(x,y,h,mat,mat2,r=7.2):NEW.append(lathe('细管',rnded(r,0,h*.56,.7),mat,(x,y,SILL),rot=x*9));lathe('细管盖',rnded(r-.3,h*.56+.4,h,1.2),mat2,(x,y,SILL))
AMB=glass('amb',(.42,.15,.02))
polish(4.868,2.911,(.50,.02,.03),24,9,GOLD);NEW.append(lathe('小样',rnded(8,0,44,2)+[(5,46),(5,50)],AMB,(4.824,2.911,SILL)));lathe('小样盖',rnded(6,48,62,.8),BLACK,(4.824,2.911,SILL))
tube(4.612,2.911,72,GOLD,BLACK);tube(4.556,2.910,118,BLACK,GOLD,7);polish(4.302,2.911,(.42,.01,.02),25,9);NEW.append(lathe('小样',rnded(8,0,50,2)+[(5,52),(5,56)],AMB,(4.206,2.911,SILL)));lathe('小样盖',rnded(6,54,70,.8),SILV,(4.206,2.911,SILL));tube(4.098,2.910,104,solid('plum',(.10,.008,.03),.25),GOLD,7)

x,y=4.610,2.900
x,y=4.497,2.995;lathe('口红座',rnded(8.5,0,22,.8),BLACK,(x,y,SILL));lathe('口红管',rnded(7,22,40,.5),GOLD,(x,y,SILL));lp=lathe('口红',[(5.6,38),(5.6,51),(5.2,54),(4,57),(2,59),(.01,59.6)],solid('lip',(.50,.012,.02),.28,0,.3),(x,y,SILL))
for v in lp.data.vertices:
    if v.co.z>.050:v.co.z-=(v.co.x+.0056)*.55

hide(['面霜字1','面霜字2','香水字','香水字2','发圈.001'])
def fnt(n):
    f=next((f for f in D.fonts if f.get('src')==n),None)
    if not f:f=D.fonts.load(os.path.join(FONTS,n));f['src']=n;f.pack()
    return f
def wrap(text,c,r,z,size,az,mat,fn,track=.06,tilt=0):
    """render script"""
    g=glyphs(text,'标注',size=size,depth=0,bevel=0,mat=mat,at=(0,0,0),rot=(0,0,0),track=track,name='印字',fnt=fnt(fn),res=6);bpy.context.view_layer.update()
    for o in g:
        for v in o.data.vertices:
            x=v.co.x+o.location.x;y=v.co.y+o.location.y;x,y=x*math.cos(tilt)-y*math.sin(tilt),x*math.sin(tilt)+y*math.cos(tilt);a=az+x/r;v.co=(c[0]+r*math.cos(a),c[1]+r*math.sin(a),z+y)
        o.location=(0,0,0);o.data.update()
    return g
INK=solid('ink_sea',(.006,.085,.075),.35);BLK=solid('ink_blk',(.01,.01,.012),.4);JC=V((4.688,2.9675,0))
wrap('LA MER',JC,.0345,.8255,.0108,math.radians(-50),INK,'NotoSerifSC-Regular.otf',.16);wrap('CRÈME DE LA MER',JC,.0345,.8178,.0036,math.radians(-50),INK,'NotoSansSC-Regular.otf',.14);wrap('60 ml    2 oz.',JC,.0345,.8118,.0028,math.radians(-50),INK,'NotoSansSC-Regular.otf',.10)
sg=O('香水签');bpy.context.view_layer.update();SM=sg.matrix_world.copy();lb=[V(c) for c in sg.bound_box];lc=sum(lb,V())/8;fy=min(v.y for v in lb);sg['w']=1
for t_,dz,sz,tk in(('JO MALONE',.0068,.0050,.10),('LONDON',.0022,.0026,.22),('ENGLISH PEAR',-.0032,.0030,.10),('& FREESIA',-.0068,.0030,.10),('30 ml',-.0106,.0021,.05)):
    g=glyphs(t_,'标注',size=sz,depth=0,bevel=0,mat=BLK,at=(0,0,0),rot=(0,0,0),track=tk,name='祖字',fnt=fnt('NotoSerifSC-Regular.otf'),res=6);q=SM.to_quaternion();g.root.rotation_mode='QUATERNION';g.root.rotation_quaternion=q@Euler((math.pi/2,0,0)).to_quaternion();g.root.location=SM@V((lc.x,fy-.00025,lc.z+dz-sz*.35))

from p23_liushen import liushen,part,rout
hide('六神花露水');LR=liushen(at=LS,rot=(0,0,.12),fill=.68,cap='loose',wet=1.0);RIM=.166
AZ=math.radians(-110);out=V((math.cos(AZ),math.sin(AZ),0));side=V((0,0,1)).cross(out)
bpy.context.view_layer.update();CAP=part(LR,'盖');CAP.matrix_world=Matrix.Translation(LS+V((0,0,RIM-.0030))-out*.0008)@Matrix.Rotation(math.radians(-12),4,side)@Matrix.Rotation(1.9,4,'Z')
def ls(r,z,a=AZ,off=0):return LS+V((math.cos(a)*(r+off),math.sin(a)*(r+off),z))
def rad(z):return float(rout(max(1.,min(164.8,z*1000))))/1000
def bead(name,R_,mat,tail,flat_):

    import bmesh
    b=bmesh.new();bmesh.ops.create_icosphere(b,subdivisions=5,radius=1)
    for v in b.verts:
        x,y,z=v.co;u=max(0,z);k=1-.62*tail*u**1.5;v.co=(x*k*R_,y*k*R_*flat_,(z+tail*.75*u*u)*R_)
    me=D.meshes.new(name);b.to_mesh(me);b.free();me.materials.append(mat);me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));return link(D.objects.new(name,me))
def poly(name,P,w,mat):
    c=D.curves.new(name,'CURVE');c.dimensions='3D';c.bevel_depth=w;c.bevel_resolution=2;c.use_fill_caps=True;s=c.splines.new('POLY');s.points.add(len(P)-1)
    for q,p in zip(s.points,P):q.co=(*p,1)
    c.materials.append(mat);return link(D.objects.new(name,c))
NEAR=glass('ls_drop',(.50,.86,.58),1.36,(.72,.95,.76))
wob=lambda z:AZ+.06*noise.noise((z*160,3.1,.2))+.035*noise.noise((z*420,1,.7))
F0,F1,F2=286,326,END+6;Z0,Z1=.1648,.0935
DR=bead('绿水珠',.0033,NEAR,1.0,.75);born(DR,F0);M=0;TR=[]
for f in range(F0,END+1):
    if f<=F1:u=sm((f-F0)/(F1-F0));z=Z0-.0012*u;s=.12+.88*u
    else:
        u=(f-F1)/(F2-F1);e=u*.55+.45*u*u+.028*math.sin(u*TAU*3.5)*(1-u);M=max(M,min(1,e));z=Z0-.0012-(Z0-.0012-Z1)*M;s=1-.18*M
    a=wob(z);DR.location=ls(rad(z),z,a,.0008);k=(rad(z-.001)-rad(z+.001))/.002;zz_=V((-k*math.cos(a),-k*math.sin(a),1)).normalized();yy_=V((math.cos(a),math.sin(a),0));yy_=(yy_-zz_*yy_.dot(zz_)).normalized();DR.rotation_euler=Matrix((yy_.cross(zz_),yy_,zz_)).transposed().to_euler();DR.scale=(s*.92,s*.92,s*(1+.25*min(1,M*4)));TR.append((f,z))
    for p in('location','rotation_euler','scale'):DR.keyframe_insert(p,frame=f)
interp(DR)

NP=240;ZP=[Z0-(Z0-Z1)*i/NP for i in range(NP+1)]
for i in range(0,NP,4):
    vs=[];fs=[]
    for k_ in range(i,i+5):
        z=ZP[k_];w_=.00135*(1+.45*noise.noise((k_*.06,7,1)))*(.75+.25*min(1,k_/20));r_=rad(z);a0=wob(z)
        for q in range(9):t_=q/4-1;vs.append(ls(r_,z,a0+t_*w_/r_,.00005+.00028*max(0,1-t_*t_)**.5))
    for k_ in range(4):
        for q in range(8):b=k_*9+q;fs.append((b,b+9,b+10,b+1))
    me=D.meshes.new('绿水膜');me.from_pydata(vs,[],fs);me.materials.append(NEAR);me.polygons.foreach_set('use_smooth',[True]*len(fs));born(link(D.objects.new('绿水膜',me)),next((f for f,z in TR if z<=ZP[i+4]),END+1) if ZP[i+4]>TR[-1][1] else END+1)

import numpy as np
bpy.context.view_layer.update();wd=part(LR,'水珠');me=wd.data;n=len(me.vertices);co=np.empty(n*3,np.float32);me.vertices.foreach_get('co',co);co=co.reshape(-1,3);ed=np.empty(len(me.edges)*2,np.int32);me.edges.foreach_get('vertices',ed);ed=ed.reshape(-1,2);lab=np.arange(n)
while True:
    m_=np.minimum(lab[ed[:,0]],lab[ed[:,1]]);l2=lab.copy();np.minimum.at(l2,ed[:,0],m_);np.minimum.at(l2,ed[:,1],m_);l2=l2[l2]
    if (l2==lab).all():break
    lab=l2
MW=np.array(wd.matrix_world);W_=co@MW[:3,:3].T+MW[:3,3]-np.array(LS);an=np.arctan2(W_[:,1],W_[:,0]);zz=W_[:,2];wz=np.linspace(Z1-.004,Z0,200);near=(zz>Z1-.004)&(np.abs(an-np.interp(zz,wz,[wob(z) for z in wz]))*np.hypot(W_[:,0],W_[:,1])<.0024);bad=np.zeros(n,bool);bad[lab[near]]=True
import bmesh
b=bmesh.new();b.from_mesh(me);b.verts.ensure_lookup_table();bmesh.ops.delete(b,geom=[b.verts[i] for i in np.nonzero(bad[lab])[0]],context='VERTS');b.to_mesh(me);b.free()

def ico(sub=2):
    import bmesh
    b=bmesh.new();bmesh.ops.create_icosphere(b,subdivisions=sub,radius=1);v=[x.co.copy() for x in b.verts];f=[[y.index for y in x.verts] for x in b.faces];b.free();return v,f
ICO={k:ico(k) for k in(1,2,3)};lod=lambda r,fine:(3 if r>.0016 else 2) if fine else (2 if r>.002 else 1)
def sprinkle(name,pts,mat=WET,grow=False,fine=True):
    """render script"""
    vs=[];fs=[]
    for p,n,r,sq in pts:
        IV,IF=ICO[lod(r,fine)];q=n.to_track_quat('Z','Y');b=len(vs)
        for v in IV:
            w=V((v.x*r,v.y*r,v.z*r*sq));w=q@w
            vs.append(p+w)
        fs+=[[b+i for i in f] for f in IF]
    me=D.meshes.new(name);me.from_pydata(vs,[],fs);me.materials.append(mat);me.polygons.foreach_set('use_smooth',[True]*len(fs));o=link(D.objects.new(name,me));_grow(o,pts) if grow else None;return o
def _grow(o,pts):

    o.shape_key_add(name='B');k=o.shape_key_add(name='G');n=0;r=rnd(3)
    for p,nn,q,_ in pts:
        g=r.uniform(1.25,1.9)
        m=len(ICO[lod(q,True)][0])
        for j in range(n,n+m):k.data[j].co=p+(k.data[j].co-p)*g
        n+=m
    for f,v in((1,0),(END,1)):k.value=v;k.keyframe_insert('value',frame=f)
def on(o,count,seed,rmin=.0003,rmax=.0013,box=None):
    r=rnd(seed);bpy.context.view_layer.update();me=o.data;mw=o.matrix_world;me.calc_loop_triangles();T=[]
    for t in me.loop_triangles:
        a,b,c=(mw@me.vertices[i].co for i in t.vertices);n=(b-a).cross(c-a);A=n.length
        if A<1e-12:continue
        n=n/A
        if n.y>.55 or n.z<-.2:continue
        T.append((A,a,b,c,n))
    import itertools
    W=list(itertools.accumulate(t[0] for t in T));P=[]
    for _ in range(count):
        _,a,b,c,n=T[min(len(T)-1,__import__('bisect').bisect(W,r.random()*W[-1]))];u,v=r.random(),r.random()
        if u+v>1:u,v=1-u,1-v
        P.append((a+(b-a)*u+(c-a)*v,n,rmin+(rmax-rmin)*r.random()**3.2,.55))
    return P
Q=[]
for i,(n,k) in enumerate((('洗发水四瓶',420),('小瓶.004',70),('小瓶.005',70),('软管霜.002',70),('小瓶.006',80),('小黄鸭',90),('面霜罐',95),('面霜盖',60),('香水瓶',80),('香水盖',30),('软管霜.001',60),('小瓶.002',60),('小瓶.001',60),('香槟杯',120),('软管霜',60),('小瓶.008',60),('小瓶.003',30))):Q+=on(O(n),k,i+5)
for i,o in enumerate(NEW):Q+=on(o,38,100+i)
sprinkle('水珠_瓶',Q,grow=True)
r=rnd(8);Q=[]
for i in range(520):
    x,y=r.uniform(3.82,5.40),r.uniform(2.905,3.12);R_=.0006+.0032*r.random()**4;Q.append((V((x,y,.8032)),V((0,0,1)),R_,.42))
Q=[q for q in Q if not(3.99<q[0].x<4.68 and abs(q[0].y-2.9265)<.0055+q[2])];sprinkle('水珠_台',Q)
CR=solid('cream',(.86,.82,.72),.38);r=rnd(41);Q=[]
for (a0,a1,z,n) in((-64,-44,.8452,70),(-30,-18,.8449,26),(-118,-104,.8450,24)):
    for i in range(n):
        a=math.radians(a0+(a1-a0)*i/n);n_=V((math.cos(a),math.sin(a),.15)).normalized();Q.append((V((JC.x+.0335*math.cos(a),JC.y+.0335*math.sin(a),z+.0012*noise.noise((i*.12,a0,1)))),n_,r.uniform(.0004,.0010)*(.5+.5*math.sin(math.pi*i/n)),.5))
sprinkle('干了的面霜',Q,CR)

JP={}
for v in O('面霜罐').data.vertices:
    w=O('面霜罐').matrix_world@v.co;k=round(w.z,3);JP[k]=max(JP.get(k,0),(w.xy-JC.xy).length)
JP=sorted(JP.items());JP=[(z,q) for z,q in JP if q>.02]
def jr(z):
    if z<=JP[0][0]:return JP[0][1]
    for (a,p),(b,q) in zip(JP,JP[1:]):
        if a<=z<=b:return p+(q-p)*(z-a)/(b-a)
    return JP[-1][1]
JA=math.radians(-72);T0,T1,T2,T3=36,54,90,242;X0=JC.x+.0355*math.cos(math.radians(-72));zt,zb=.8445,.8072
run=lambda x:2.9265+.0022*noise.noise((x*19,2.2,.4))+.0012*noise.noise((x*60,7,1))
XK=[(T2,X0),(99,4.655),(111,4.585),(122,4.500),(134,4.440),(148,4.402),(166,4.300),(182,4.215),(199,4.140),(221,4.050),(T3,3.988)]
def ypath(x):
    k=sm((X0-x)/.03);y=(JC.y+(.034+.0015)*math.sin(JA))*(1-k)+run(x)*k;e=sm((4.02-x)/.03);return y*(1-e)+(2.965-.0305)*e
def BD_z(f):u=(f-T1)/(T2-T1);return zt+(zb-zt)*max(0,min(1,u*.45+.55*u**2.4+.035*math.sin(u*TAU*2.5)*(1-u)))
BD=bead('领路的水珠',.0040,WET,0,1);born(BD,T0)
for f in range(T0,END+1):
    if f<T2:
        if f<T1:u=sm((f-T0)/(T1-T0));z=zt;s_=.1+.8*u
        else:u=(f-T1)/(T2-T1);u=max(0,min(1,u*.45+.55*u**2.4+.035*math.sin(u*TAU*2.5)*(1-u)));z=zt+(zb-zt)*u;s_=.9
        a=JA+.05*noise.noise((z*200,1,1));q=jr(z);BD.location=(JC.x+q*math.cos(a),JC.y+q*math.sin(a),z);BD.rotation_euler=(0,0,a);BD.scale=(s_*.50,s_*.72,s_*(.9 if f<T1 else 1.05))
    else:
        x=catmull(XK,f);v=max(0,(catmull(XK,f-1)-catmull(XK,f+1))/2) if f<T3 else 0;y=ypath(x);y2=ypath(x-.002);s_=.92+.45*sm((X0-x)/.68);k=min(.55,v*90);w=.05*math.sin(f*1.1)*min(1,v*300+.15);fl=1 if f<T3+4 else max(.35,1-(f-T3-4)*.03)
        BD.location=(x,y,.8032+.0008*fl);BD.rotation_euler=(0,0,math.atan2(y2-y,-.002));BD.scale=(s_*(1+k*.6+w)*(1+(1-fl)*.5),s_*(1-k*.18)*(1+(1-fl)*.8),s_*(.78-w)*fl)
    for p in('location','rotation_euler','scale'):BD.keyframe_insert(p,frame=f)
interp(BD)
FILM,_t,_N,_L=__import__('s23')._mat('湿石头');_tr=_N('ShaderNodeBsdfTransparent');_tr.inputs[0].default_value=(.50,.52,.55,1);_gl=_N('ShaderNodeBsdfGlossy');_gl.inputs['Roughness'].default_value=.04;_fr=_N('ShaderNodeFresnel');_fr.inputs[0].default_value=1.33;_mx=_N('ShaderNodeMixShader');_o=_N('ShaderNodeOutputMaterial')
_L(_fr.outputs[0],_mx.inputs[0]);_L(_tr.outputs[0],_mx.inputs[1]);_L(_gl.outputs[0],_mx.inputs[2]);_L(_mx.outputs[0],_o.inputs[0])
def flat(name,P,W,h):

    n=len(P);vs=[];fs=[];M_=8
    for i,p in enumerate(P):
        t=(P[min(n-1,i+1)]-P[max(0,i-1)]).normalized();sd=V((-t.y,t.x,0))
        for j in range(M_+1):a=math.pi*j/M_;vs.append(p+sd*math.cos(a)*W[i]+V((0,0,math.sin(a)*h)))
    for i in range(n-1):
        for j in range(M_):k=i*(M_+1)+j;fs.append((k,k+M_+1,k+M_+2,k+1))
    me=D.meshes.new(name);me.from_pydata(vs,[],fs);me.materials.append(FILM);me.polygons.foreach_set('use_smooth',[True]*len(fs));return link(D.objects.new(name,me))
NX=480;PX=[X0-(X0-3.992)*i/NX for i in range(NX+1)];PP=[V((x,ypath(x),.8031)) for x in PX];WW=[(.0027+.0016*(i/NX))*(1+.55*noise.noise((i*.11,5,1))) for i in range(NX+1)];SEG=8
for i in range(0,NX,SEG):
    o=flat('水迹',PP[i:i+SEG+1],WW[i:i+SEG+1],.00042);f=next((f for f in range(T2,T3+1) if catmull(XK,f)<=PX[min(NX,i+SEG)]),T3);born(o,f)
r=rnd(19)
for i in range(30):
    x=r.uniform(4.02,4.65);y=ypath(x)+r.uniform(-.0025,.0025);q=r.uniform(.0009,.0021);o=sprinkle('路上水珠',[(V((x,y,.8032)),V((0,0,1)),q,.5)]);f=next(f for f in range(T2,T3+1) if catmull(XK,f)<=x+.0025);born(o,1,f)
NA=[jr(zt+(zb-zt)*i/40) for i in range(41)];PJ=[]
for i in range(41):z=zt+(zb-zt)*i/40;a=JA+.05*noise.noise((z*200,1,1));PJ.append(V((JC.x+(NA[i]+.0001)*math.cos(a),JC.y+(NA[i]+.0001)*math.sin(a),z)))
jt=poly('罐上水痕',PJ,.0007,WET);born(jt,T1)
for f in range(T1,T2+1):jt.data.bevel_factor_end=max(.002,(zt-BD_z(f))/(zt-zb));jt.data.keyframe_insert('bevel_factor_end',frame=f)
interp(jt.data)

D.materials['雾窗玻璃'].node_tree.nodes['窗雾量'].outputs[0].default_value*=.38
r=rnd(31)
for i in range(36):
    x=4.0+1.25*(i+.5)/36+r.uniform(-.015,.015);f0=r.randint(-160,330);L_=r.uniform(.22,.5);trickle((x,3.146,r.uniform(1.10,1.40)),L_,f0,f0+r.randint(130,260),width=r.uniform(.0016,.0030),normal=(0,-1,0),mat=WET,seed=40+i,head=1.7)
Q=[(V((r.uniform(3.99,5.25),3.1465,r.uniform(.88,1.45))),V((0,-1,0)),.0006+.0027*r.random()**3,.5) for i in range(1700)];sprinkle('水珠_窗',Q,fine=False)

def strip(at,to,e,sx,sy,spread,col,name):
    o=area(at,to,e,.1,col,name);o.data.shape='RECTANGLE';o.data.size=sx;o.data.size_y=sy;o.data.spread=math.radians(spread);return o
strip((4.75,3.115,1.32),(4.40,2.83,.80),2.6,1.15,.10,24,(.80,.90,1),'斜日')
sp=D.lights.new('六神逆光','SPOT');sp.energy=3.2;sp.color=(.90,.97,1);sp.spot_size=math.radians(13);sp.spot_blend=.5;sp.shadow_soft_size=.004;so=link(D.objects.new('六神逆光',sp));so.location=(4.20,3.115,1.27);so.rotation_euler=(LS+V((0,0,.07))-so.location).to_track_quat('-Z','Y').to_euler();so.visible_camera=False
strip((4.02,3.118,.93),(3.955,2.965,.90),.10,.13,.24,180,(.80,1,.90),'瓶后天光')
area((5.55,2.25,1.45),(4.55,2.94,.83),1.1,.16,(1,.60,.30),'壁灯的暖')
for n,k in(('浴_顶灯',0),('光口_浴',.35),('浴_壁灯0',1.6),('浴_壁灯1',1.6)):O(n).data.energy*=k

bk=D.materials.new('flag');bk.use_nodes=True;I=bk.node_tree.nodes['Principled BSDF'].inputs;I['Base Color'].default_value=(.004,.004,.004,1);I['Roughness'].default_value=1;I['Specular IOR Level'].default_value=0
me=D.meshes.new('flag');me.from_pydata([(3.46,2.10,0),(7.0,2.10,0),(7.0,2.10,2.88),(3.46,2.10,2.88)],[],[(0,1,2,3)]);me.materials.append(bk);fl=link(D.objects.new('flag',me));fl.visible_camera=fl.visible_glossy=fl.visible_transmission=fl.visible_shadow=fl.visible_volume_scatter=False

def emit(n):
    m,t,N,L=__import__('s23')._mat(n);e=N('ShaderNodeEmission');o=N('ShaderNodeOutputMaterial');L(e.outputs[0],o.inputs[0]);return m,t,N,L,e
hide('外_楼群')
m,t,N,L,e=emit('雪云');g=N('ShaderNodeNewGeometry');sx=N('ShaderNodeSeparateXYZ');L(g.outputs['Position'],sx.inputs[0]);mr=N('ShaderNodeMapRange');mr.inputs[1].default_value=-60;mr.inputs[2].default_value=1900;L(sx.outputs[2],mr.inputs[0]);no=N('ShaderNodeTexNoise');no.inputs['Scale'].default_value=.0016;no.inputs['Detail'].default_value=6;mp=N('ShaderNodeMapping');mp.inputs['Scale'].default_value=(1,1,2.6);L(g.outputs['Position'],mp.inputs[0]);L(mp.outputs[0],no.inputs['Vector']);ad=N('ShaderNodeMath');ad.operation='MULTIPLY_ADD';ad.inputs[1].default_value=.55;L(no.outputs[0],ad.inputs[0]);L(mr.outputs[0],ad.inputs[2]);cr=N('ShaderNodeValToRGB');E=cr.color_ramp.elements;E[0].position=.18;E[0].color=(1,.86,.68,1);E[1].position=.95;E[1].color=(.27,.35,.44,1);q=E.new(.42);q.color=(.66,.75,.83,1);L(ad.outputs[0],cr.inputs[0]);L(cr.outputs[0],e.inputs[0]);e.inputs[1].default_value=SKY=2.2
vs=[];fs=[];n=40
for i in range(n+1):
    a=math.radians(10+175*i/n)
    for z in(-95,2600):vs.append((4.5+3600*math.cos(a),3+3600*math.sin(a),z))
for i in range(n):fs.append((2*i,2*i+2,2*i+3,2*i+1))
me=D.meshes.new('雪云');me.from_pydata(vs,[],fs);me.materials.append(m);sk=link(D.objects.new('雪云',me));sk.visible_diffuse=sk.visible_shadow=sk.visible_volume_scatter=False
def facade(n,wall,haze):

    m,t,N,L,e=emit(n);uv=N('ShaderNodeUVMap');br=N('ShaderNodeTexBrick');br.offset=0;I=br.inputs;I['Scale'].default_value=1;I['Mortar Size'].default_value=.9;I['Mortar Smooth'].default_value=0;I['Brick Width'].default_value=3.4;I['Row Height'].default_value=3.6;I['Color1'].default_value=(.045,.06,.08,1);I['Color2'].default_value=(.10,.125,.15,1);I['Mortar'].default_value=(*wall,1);L(uv.outputs[0],I['Vector'])
    ge=N('ShaderNodeNewGeometry');s2=N('ShaderNodeSeparateXYZ');L(ge.outputs['Normal'],s2.inputs[0]);up=N('ShaderNodeMath');up.operation='GREATER_THAN';up.inputs[1].default_value=.5;L(s2.outputs[2],up.inputs[0]);a=N('ShaderNodeMix');a.data_type='RGBA';L(up.outputs[0],a.inputs[0]);L(br.outputs[0],a.inputs[6]);a.inputs[7].default_value=(.86,.90,.95,1)
    b=N('ShaderNodeMix');b.data_type='RGBA';b.inputs[0].default_value=haze;b.inputs[7].default_value=(.80,.80,.78,1);L(a.outputs[2],b.inputs[6]);L(b.outputs[2],e.inputs[0]);e.inputs[1].default_value=1.35;return m
def city(name,mats,R0,R1,n,h0,h1,seed,twin=()):
    r=rnd(seed);vs=[];fs=[];uv=[];mi=[]
    def box(c,a,w,d,z0,z1,k):
        ca,sa=math.cos(a),math.sin(a);b=len(vs)
        for z in(z0,z1):
            for u,v in((-w,-d),(w,-d),(w,d),(-w,d)):vs.append((c[0]+u*sa-v*-ca*1,c[1]-u*ca+v*sa,z))
        for f,l in(((0,1,5,4),2*w),((1,2,6,5),2*d),((2,3,7,6),2*w),((3,0,4,7),2*d),((4,5,6,7),0)):fs.append([b+i for i in f]);mi.append(k);uv.extend([(0,z0),(l,z0),(l,z1),(0,z1)] if l else [(0,0)]*4)
    A=8
    for i in range(n):
        a=math.radians(A+(176-A)*(i+r.uniform(-.3,.3))/n);R_=r.uniform(R0,R1);c=(4.5+R_*math.cos(a),3+R_*math.sin(a));w=R_*math.radians(168)/n*.5*r.uniform(.75,1.15);d=w*r.uniform(.7,1.2);H=r.uniform(h0,h1)*(1 if r.random()<.75 else 1.35);k=r.randrange(len(mats));tw=i in twin
        if tw:H=h1*.95
        box(c,a,w,d,-95,H,k)
        if tw:
            for s_ in(-1,1):
                c2=(c[0]+s_*w*.6*math.sin(a),c[1]-s_*w*.6*math.cos(a));z=H
                for q,h in((.30,34),(.23,9),(.15,7),(.05,9)):box(c2,a,w*q,w*q,z,z+h,k);z+=h
        else:
            z=H
            for q in(.72,.45):
                if r.random()<.6:h=r.uniform(6,16);box(c,a,w*q,d*q,z,z+h,k);z+=h
            if r.random()<.6:box((c[0]+w*.3,c[1]),a,2.6,2.6,z,z+7,k)
    me=D.meshes.new(name);me.from_pydata(vs,[],fs);[me.materials.append(m) for m in mats];me.polygons.foreach_set('material_index',mi);u=me.uv_layers.new(name='UVMap');u.data.foreach_set('uv',[x for p in uv for x in p]);o=link(D.objects.new(name,me));o.visible_diffuse=o.visible_shadow=o.visible_volume_scatter=False;return o
city('城_近',[facade('楼近1',(.30,.20,.15),.16),facade('楼近2',(.42,.36,.29),.18),facade('楼近3',(.25,.25,.26),.18)],430,560,30,2,52,5,(12,18,24))
city('城_远',[facade('楼远1',(.36,.32,.30),.52),facade('楼远2',(.30,.33,.37),.56)],900,1300,46,60,170,9,(20,))
SN=mat_solid('雪片',(.95,.97,1),.6);r=rnd(77);Q=[(V((r.uniform(2.2,7),3.55+3.2*r.random()**1.5,r.uniform(.2,9.5))),V((0,0,1)),r.uniform(.0018,.0048),.8) for i in range(900)];sf=sprinkle('雪片',Q,SN,fine=False);sf['a']=1.0;sf.visible_shadow=False
for f in range(1,END+31,30):sf.location=(.10*math.sin(f*.012)-.0006*f,0,-.0135*f);sf.keyframe_insert('location',frame=f)
interp(sf)
LT,_t,_N,_L,_e=emit('楼里的灯');_e.inputs[0].default_value=(1,.60,.25,1);_e.inputs[1].default_value=26
r=rnd(52);Q=[]
for i in range(210):a=math.radians(r.uniform(60,170));R_=r.uniform(395,425);z=-80+118*r.random()**1.3;Q.append((V((4.5+R_*math.cos(a),3+R_*math.sin(a),z)),V((0,0,1)),r.uniform(.7,1.7),1))
o=sprinkle('楼里的灯',Q,LT,fine=False);o.visible_diffuse=o.visible_shadow=False

from detail23 import window_frost,dress_sill
window_frost(amount=.8,fog=False,runs=False,snow=0)
dress_sill(nudge=0,items=False,film=True,beads=False,prints=True,avoid=[(4.70-.02*i,2.9265,.007) for i in range(37)])
tub_water(amp=.0010)
steam(.035,scale=3.0,rise=.16)

BP=lambda f:(catmull(XK,f),ypath(catmull(XK,f)),.802)
K=[dict(f=1,at=(5.130,2.735,.864),to=(4.860,2.965,.838),mm=75,roll=-1.2),
   dict(f=45,at=(4.985,2.735,.856),to=(4.715,2.965,.832),mm=75,roll=-.5),
   dict(f=78,at=(4.945,2.740,.850),to=(4.690,2.958,.829),mm=80,roll=0),
   dict(f=99,at=(4.885,2.735,.868),to=(4.645,2.935,.810),mm=80,roll=.4),
   dict(f=120,at=(4.765,2.730,.884),to=(4.520,2.945,.814),mm=77,roll=0),
   dict(f=143,at=(4.665,2.735,.886),to=(4.424,2.955,.822),mm=80,roll=.4),
   dict(f=170,at=(4.545,2.725,.886),to=(4.300,2.945,.813),mm=78,roll=0),
   dict(f=206,at=(4.350,2.700,.882),to=(4.120,2.945,.817),mm=78,roll=-.5),
   dict(f=243,at=(4.185,2.662,.866),to=(3.988,2.955,.828),mm=82,roll=0),
   dict(f=274,at=(4.045,2.630,.872),to=(3.968,2.955,.862),mm=85,roll=.5),
   dict(f=306,at=(3.925,2.628,.918),to=(3.962,2.955,.930),mm=90,roll=1),
   dict(f=340,at=(3.872,2.640,.952),to=(3.963,2.955,.949),mm=92,roll=1),
   dict(f=385,at=(3.836,2.668,.948),to=(3.962,2.955,.930),mm=94,roll=.6),
   dict(f=435,at=(3.800,2.705,.938),to=(3.962,2.955,.909),mm=96,roll=0)]
cam=camera(K,hand=.30,fstop=8,seed=4)
B_=lambda f:(catmull(XK,f),ypath(catmull(XK,f)),.803)
GD=lambda f:(lambda z:tuple(ls(rad(z),z)))(next((z for g,z in TR if g==f),TR[-1][1]))
look.camera(cam,focus=[(1,(4.900,2.945,.83)),(60,JC+V((.024,-.026,.828))),(88,JC+V((.018,-.029,.822))),(140,(4.434,2.944,.832)),(246,LS+V((.010,-.025,.045))),(310,GD(310)),(435,GD(435))],depth=float(os.environ.get('DEP',.16)),frames=(1,END))
look.wear(.10,only=[m.name for m in D.materials if m.name[:2] in('瓶身','软管','面霜') or m.name[:1]=='盖']);look.wear(.45,skip=('木作',))

import text3d as T
T.narr('小雨从重庆带来的六神花露水',8*30+1,11*30+1);T.finish(cam)
