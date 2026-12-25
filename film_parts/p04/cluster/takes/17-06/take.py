
import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','lib17')); from s17lib import *
N=360
start(N,lid=1.0,mattress=False,velvet=False,hearse=False)
X0,Y0,Z0=TABLE;R=random.Random(6)
for c in('摊位','码箱','Benny摊','金枪鱼台','旗鱼台','地上东西','龙虾箱','龙虾_活','叉车','碎冰筐','坐的空箱','撞翻的空箱','杂物','蓝白咖啡杯'): D.collections[c].hide_render=True
dim([(0,.12),(4.6,.12),(7.4,.07),(12,.05)])

B=mat('blue_cloth',(.018,.036,.092),.95)
t=B.node_tree;n=t.nodes;l=t.links;p=n['Principled BSDF'];tc=n.new('ShaderNodeTexCoord');s=1500
wv=[];
for d in('X','Y'):
    w=n.new('ShaderNodeTexWave');w.wave_type='BANDS';w.bands_direction=d;w.inputs['Scale'].default_value=s/6.28;l.new(tc.outputs['Object'],w.inputs['Vector']);wv.append(w)
mx=n.new('ShaderNodeMath');mx.operation='MAXIMUM';l.new(wv[0].outputs['Fac'],mx.inputs[0]);l.new(wv[1].outputs['Fac'],mx.inputs[1]);bp=n.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.5;bp.inputs['Distance'].default_value=.0004;l.new(mx.outputs[0],bp.inputs['Height']);l.new(bp.outputs[0],p.inputs['Normal'])
from mathutils import noise
def cloth_z(x,y):
    w=max(0,1-max(abs(x-X0)/.13,abs(y-6.128)/.04)**4);z=_cz(x,y);return z*(1-w)+w*(_cz(X0,6.128)+(x-X0)*.03+.25*(z-_cz(X0,6.128)))
FOLDS=[(-.17,5.72,.9,.020,.016),(.19,5.80,-1.1,.017,.013),(-.20,6.22,.35,.022,.015),(.15,6.33,-.30,.018,.012),(.02,5.80,.12,.012,.011),(-.12,6.42,-.75,.016,.012),(.21,6.10,1.35,.015,.011),(-.09,5.88,1.0,.008,.008)]
def fold(x,y):
    h=0
    for a,b,ang,H,w in FOLDS:
        dx=x-X0-a;dy=y-b;u=dx*math.cos(ang)+dy*math.sin(ang);v=-dx*math.sin(ang)+dy*math.cos(ang)+.018*noise.noise(Vector((u*9,a*7,b)));k=v/(w*(.55 if v<0 else 1.7));h+=H*math.exp(-k*k)*math.exp(-(u/.16)**2)
    return h
def _cz(x,y): return .022+.012*noise.noise(Vector((x*5,y*5,1.3)))+fold(x,y)+.006*noise.noise(Vector((x*16+y*7,y*9,4.1)))+.0025*noise.noise(Vector((x*40,y*33,7.7)))
nx,ny=220,460;V=[(X0-.25+.5*i/nx,5.55+1.15*j/ny,0) for j in range(ny+1) for i in range(nx+1)];V=[(x,y,Z0+.012+cloth_z(x,y)) for x,y,_ in V]
Fa=[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i) for j in range(ny) for i in range(nx)]
cl=mesh('jacket_cloth',V,Fa,B)
def top(x,y): return Z0+.012+cloth_z(x,y)

WM=mat('print_white',(.62,.63,.60),.9,bump=.6,scale=900)
PY=6.115
for i,ch in enumerate('福旺蔬果批发'):
    c=D.curves.new('print','FONT');c.body=ch;c.font=T.font('NotoSansSC-Bold.otf');c.size=.026;c.align_x='CENTER';c.extrude=.00015;o=link(D.objects.new('PRINT_'+str(i),c));c.materials.append(WM);x=X0+.085-.030*i;o.location=(x,PY,max(top(x+a_,PY+b_) for a_ in(-.012,0,.012) for b_ in(0,.012,.024))+.0002)
    e=.008;nr=Vector((-(top(x+e,PY+.01)-top(x-e,PY+.01))/(2*e),-(top(x,PY+.01+e)-top(x,PY+.01-e))/(2*e),1));o.rotation_euler=Euler((-nr.y,nr.x,0)).to_matrix().to_4x4().__matmul__(Matrix.Rotation(math.pi,4,'Z')).to_euler();o.location.y=PY+.026

TH=mat('thread',(.30,.40,.58),.8);import bmesh as _b
me=D.meshes.new('stitch');bm=_b.new();_b.ops.create_uvsphere(bm,u_segments=8,v_segments=6,radius=1);bm.to_mesh(me);bm.free();me.materials.append(TH)
def stitch(x,y,a):
    o=link(D.objects.new('stitch',me),'STITCH');o.scale=(.0013,.00028,.00028);o.location=(x,y,top(x,y)+.0001);o.rotation_euler=(0,-math.atan((top(x+.004*math.cos(a),y+.004*math.sin(a))-top(x,y))/.004),a+R.gauss(0,.05))
for row in(0,.005):
    x=X0-.115-row
    while x<X0+.115+row: stitch(x,5.925-row+R.gauss(0,.0002),0);x+=.0037
    for sx in(-1,1):
        y=5.925-row
        while y<6.20: stitch(X0+sx*(.115+row),y,math.pi/2);y+=.0037

sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','lib17','kit'));import pine_tacks_hook as pth
pth.upgrade()

show_phone();screen(0,2.6);P=ob('PHONE_ROOT');P.rotation_mode='XYZ';py=6.01;P.location=(X0+.01,py,top(X0+.01,py)+.010);P.rotation_euler=(-.03,.05,math.radians(173))
for f in range(1,N+1,2):
    on=((f-1)/30)%1.6<.95;P.delta_location=(R.uniform(-1,1)*.0004*on,R.uniform(-1,1)*.0004*on,0);P.keyframe_insert('delta_location',frame=f)
def settle():
    upd();pc=[ob('PHONE_CASE').matrix_world@v.co for v in ob('PHONE_CASE').data.vertices];lo=[q for q in pc if q.z<min(w.z for w in pc)+.006];gap=sorted(q.z-top(q.x,q.y) for q in lo);d=gap[len(gap)//3]+.0012;P.location.z-=d
    n_=P.rotation_euler.to_matrix()@Vector((0,0,1));c0=sum(lo,Vector())/len(lo);c0.z-=d;iR=P.rotation_euler.to_matrix().inverted()
    xs=[(iR@(q-c0-Vector((0,0,-d)))) for q in lo];hx=max(abs(q.x) for q in xs);hy=max(abs(q.y) for q in xs)
    for v in cl.data.vertices:
        r_=iR@(v.co-c0);o_=max(abs(r_.x)-hx,abs(r_.y)-hy)
        if o_<.02: zz=c0.z-((v.co.x-c0.x)*n_.x+(v.co.y-c0.y)*n_.y)/n_.z-.0004;f_=1 if o_<0 else (1-o_/.02)**2;v.co.z=v.co.z*(1-f_)+f_*(zz if o_<0 else min(v.co.z,zz+.4*o_+.001))
    print('# phone lowered',round(d,4),'half size',round(hx,3),round(hy,3))
settle()
pl=area((X0+.01,py,P.location.z+.012),(X0+.01,py,2),.06,.55,(.80,.90,1),'phone_glow');pl.data.shape='RECTANGLE';pl.data.size=.06;pl.data.size_y=.13;pl.visible_camera=False
for k in range(8):
    a=k*1.6
    for s,v in((a,.55),(a+.95,.55),(a+1.12,.10),(a+1.5,.10)): pl.data.energy=v*(.22 if a<4.5 else 1.2);pl.data.keyframe_insert('energy',frame=F(s))
    for s,v in((a,4),(a+.95,4),(a+1.12,.9),(a+1.5,.9)):
        if F(s)<F(6.6): screen(None,v,F(s))
screen(None,5.0,F(6.8));screen(None,5.0,F(12))

br=ob('PINE_BOARD_ROOT');base=br.location.copy();br.rotation_mode='XYZ'
def board(sec,deg,up=0,side=0):
    a=math.radians(deg);h=.275;br.rotation_euler=(0,-a,R.uniform(-.004,.004) if 0<deg<20 else 0);br.location=base+Vector((-h+h*math.cos(a)+side,0,h*math.sin(a)+up));br.keyframe_insert('rotation_euler',frame=F(sec));br.keyframe_insert('location',frame=F(sec))

for s,d,u,sd in((0,1.0,0,0),(2.15,1.0,0,0),(2.32,2.4,0,0),(2.75,1.9,0,0),(2.95,2.1,0,0),(3.15,4.6,0,0),(3.6,3.9,0,0),(4.0,4.4,0,0),(4.6,11,0,0),(5.3,24,.05,.02),(6.0,36,.30,.16),(6.8,48,.75,.60),(7.8,58,1.2,1.3)): board(s,d,u,sd)

NM=mat('nail_steel',(.42,.41,.39),.32,metal=1,bump=.25,scale=700);FM=mat('torn_pine',(.70,.47,.24),.85,bump=.5,scale=500);bpl=ob('PINE_BOARD')
def nail(x,y,ln,ax,ay):
    V=[];Fc=[];n=14;prof=[(.00155,.004),(.00155,-ln+.0055),(.0013,-ln+.0045),(.0004,-ln+.0004),(.00005,-ln)]
    for r,z in prof:
        for k in range(n): a=2*math.pi*k/n;q=r*(1 if z>-ln+.005 else (1.0 if k%4 else .82));V.append((q*math.cos(a),q*math.sin(a),z))
    for u in range(len(prof)-1):
        for k in range(n): Fc.append((u*n+k,u*n+(k+1)%n,(u+1)*n+(k+1)%n,(u+1)*n+k))
    o=mesh('nail',V,Fc,NM);o.name=f'HOLE_NAIL_{x:+.3f}';o.rotation_euler=(ax,ay,0);W=Matrix.Translation((X0+x,Y0+y,Z0+.2805));o.matrix_world=W@o.rotation_euler.to_matrix().to_4x4();upd();mw=o.matrix_world.copy();o.parent=br;o.matrix_parent_inverse=br.matrix_world.inverted();o.matrix_world=mw
    V=[];Fc=[]
    for k in range(16):
        a=R.uniform(0,6.28);r0=.0017;r1=R.uniform(.004,.0095);w=R.uniform(.0004,.0011);dz=-R.uniform(.001,.0065);u=Vector((math.cos(a),math.sin(a)*1.7,0));t=Vector((-u.y,u.x,0)).normalized()*w;b=len(V);V+=[tuple(u*r1+t),tuple(u*r1-t),tuple(u*r0+t*.6+Vector((0,0,dz))),tuple(u*r0-t*.6+Vector((0,0,dz))),tuple(u*(r0*.7)+Vector((0,0,dz*1.5)))];Fc+=[(b,b+1,b+3,b+2),(b+2,b+3,b+4)]
    q=mesh('nail_fibres',V,Fc,FM,smooth=False);q.matrix_world=W;upd();mw=q.matrix_world.copy();q.parent=br;q.matrix_parent_inverse=br.matrix_world.inverted();q.matrix_world=mw
sc().frame_set(1);upd()
for x,y,ln,ax,ay in((.012,.030,.031,.10,-.16),(-.085,-.045,.024,-.12,.08),(.185,.012,.036,.06,.20),(.205,-.21,.022,-.10,-.12),(.075,-.12,.027,.22,.05),(-.035,-.19,.020,.02,-.10),(.10,.10,.012,-.1,.2)): nail(x,y,ln,ax,ay)

SM=mat('sawdust',(.86,.62,.34),.8);import bmesh
me=D.meshes.new('chip');bm=bmesh.new();bmesh.ops.create_cube(bm,size=1);bm.to_mesh(me);bm.free();me.materials.append(SM)
for i in range(260):
    o=link(D.objects.new('chip',me),'DUST');s=R.uniform(.0004,.0013);o.scale=(s*R.uniform(1,3),s,s*.4);y=R.uniform(5.75,6.75);x=X0+R.choice((R.uniform(.12,.26),R.uniform(-.2,.26)));z1=Z0+.275
    t0=R.choice((R.uniform(.1,2.0),2.2+R.expovariate(3),3.2+R.expovariate(2),4.2+R.expovariate(1.2)));z0=top(x,y)+.001;T_=math.sqrt((z1-z0)*2/9.8)*R.uniform(1.0,3.2)
    o.location=(x,y,z1);vis(o,1,False);vis(o,F(t0),True);o.keyframe_insert('location',frame=F(t0));o.location=(x+R.gauss(0,.012),y+R.gauss(0,.012),z0);o.rotation_euler=[R.uniform(0,9) for _ in range(3)];o.keyframe_insert('location',frame=F(t0+T_));o.keyframe_insert('rotation_euler',frame=F(t0+T_))
    for fc in curves(o):
        if fc.data_path=='location' and fc.array_index==2: fc.keyframe_points[0].interpolation='QUAD';fc.keyframe_points[0].easing='EASE_IN'
motes((X0,6.2,Z0+.16),(.5,1.0,.22),110,seed=9,r=(.0002,.0006),drift=(.006,.006,.01),emit=0)

k=spot((X0+.72,6.45,3.5),(X0+.12,6.25,Z0+.05),44,1300,(.93,.98,1),'market_key',.3,.025)

sl=area((X0+.300,6.25,Z0+.335),(X0+.150,6.25,Z0+.200),.05,6,(1,.95,.86),'crack_light');sl.data.shape='RECTANGLE';sl.data.size=.012;sl.data.size_y=.60;sl.visible_camera=False
for s_,v in((0,6),(2.2,6),(2.32,14),(3.15,22),(4.6,30),(5.4,8),(6.4,0)): sl.data.energy=v;sl.data.keyframe_insert('energy',frame=F(s_))
sb=area((X0+.330,6.25,Z0+.50),(X0+.330,6.25,Z0+.30),.40,3,(1,.97,.90),'satin_bounce');sb.data.shape='RECTANGLE';sb.data.size=.08;sb.data.size_y=.9;sb.visible_camera=False
hz=haze((X0-.27,5.4,Z0+.02),(X0+.27,7.1,Z0+.277),.05)
hv=[q for q in hz.data.materials[0].node_tree.nodes if q.type=='VOLUME_SCATTER'][0].inputs['Density']
for s_,v in((0,.05),(3,.09),(4.8,.09),(6.0,.02),(8,.0)): hv.default_value=v;hv.keyframe_insert('default_value',frame=F(s_))
for s_,v in((0,3200),(4.2,3200),(5.2,900),(6.6,420),(8.4,170),(12,110)): k.data.energy=v;k.data.keyframe_insert('energy',frame=F(s_))
def nail_at(sec,x=.185,y=.012,z=.258):
    sc().frame_set(F(sec));upd();o=ob('HOLE_NAIL_+0.185');v=o.matrix_world@o.data.vertices[-1].co;return Vector(v)
n0,n1,n2,n3=[nail_at(q) for q in(0,2.2,3.2,4.4)];sc().frame_set(1)
off=Vector((-.150,.095,-.030));up_=Vector((.028,-.018,.004))
c=camera([dict(t=0,p=tuple(n0+off),at=tuple(n0+up_),mm=42,f=16,focus=tuple(n0)),
 dict(t=2.2,p=tuple(n1+off*1.10),at=tuple(n1+up_),mm=40,f=16,focus=tuple(n1)),
 dict(t=3.3,p=tuple(n1+off*1.25),at=tuple(n2+up_*.6),mm=36,f=16,focus=tuple(n2)),
 dict(t=4.2,p=tuple(n1+off*1.6+Vector((0,0,-.02))),at=tuple(n1+Vector((.02,-.03,.035))),mm=30,f=14,focus=tuple(n1+Vector((.05,-.03,.05)))),
 dict(t=6.9,p=(X0+.075,6.440,Z0+.150),at=(X0-.20,6.03,Z0+.44),mm=24,f=11,focus=(X0-.42,5.90,Z0+.72)),
 dict(t=8.9,p=(X0+.035,6.350,Z0+.215),at=(X0+.0,6.085,Z0+.055),mm=30,f=14,focus=(X0,6.10,Z0+.055)),
 dict(t=10.3,p=(X0+.005,6.160,Z0+.285),at=(X0+.008,6.02,Z0+.06),mm=35,f=11,focus=(X0+.01,6.00,Z0+.062)),
 dict(t=12,p=(X0+.014,6.060,Z0+.225),at=(X0+.012,5.975,Z0+.06),mm=42,f=11,focus=(X0+.012,5.97,Z0+.062))],hand=.5,seed=6)

import look
look.wear(.8,only=('S17_blue_cloth',))
T.finish(sc().camera)
