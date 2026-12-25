"""render script"""
import mathutils
import bpy, sys, os, math, random, bmesh
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import common; PH=common.PH=os.environ.get('PHS',common.PH)
from mathutils import Vector
ROOT=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../..')); CY=8.2
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; R=random.Random(20)
A=coll('鱼箱'); W=coll('木匠房'); LG=coll('原木'); CR=coll('木箱'); TG=coll('货签'); SH=coll('刨花'); RC=coll('毛坯棺')

def scan(name,tid,val=1.,sat=1.,tint=(1,1,1),rough=1.,nor=1.,chisel=0,trans=0):
    """render script"""
    n=N(name); uv=n.n('UVMap',uv_map='G').outputs[0]; d=f'{PH}/{tid}/'; c=n.mix(1,n.rgb(n.tex(d+'Diffuse.jpg',uv).outputs[0],sat=sat,val=val),tint,'MULTIPLY')
    c=n.mix(1,c,n.ramp(n.noise(3.1,7,n.coord(),.7),(.32,.58),(.66,1.06)),'MULTIPLY')
    nm=n.n('NormalMap',{'Strength':nor},uv_map='G'); n.set(nm,'Color',n.tex(d+'nor_gl.jpg',uv,True).outputs[0]); q=nm.outputs[0]
    if chisel:
        w=n.n('TexNoise',{'Scale':6.,'Detail':2.}); n.set(w,'Vector',n.coord()); v=n.n('TexVoronoi',{'Scale':1.,'Randomness':.9},feature='SMOOTH_F1'); n.set(v,'Smoothness',.18); v2=n.n('VectorMath',operation='ADD'); n.set(v2,0,n.coord(scale=(30,13,30))); n.set(v2,1,n.mix(.45,(0.,0.,0.),w.outputs[1])); n.set(v,'Vector',v2.outputs[0])
        q=n.bump(n.math('MULTIPLY',v.outputs[0],v.outputs[0]),.0035*chisel,.8,q)
    n.P(Base_Color=c,Roughness=n.math('MULTIPLY',n.tex(d+'Rough.jpg',uv,True).outputs[0],rough,True),Normal=q,Specular_IOR_Level=.35)
    if trans: n.P(Transmission_Weight=0); n.p.inputs['Subsurface Weight'].default_value=trans; n.p.inputs['Subsurface Radius'].default_value=(.004,.002,.001); n.p.inputs['Subsurface Scale'].default_value=.4
    return n.m
CED=CEDX=CEDZ=scan('杉木板','hinoki_planks',.95,.95,(1.,.90,.80)); CURL=scan('刨花木','hinoki_planks',1.25,.85,(1.,.93,.82),1.,.4,0,.5)
DARKW=scan('旧木','brown_planks_09',.42,1.,(1.,.84,.70))
HB=[(i/13+.006,(i+1)/13-.006) for i in range(13)]; BB=[(.075,.200),(.215,.335),(.360,.485),(.510,.650),(.665,.785),(.800,.930)]
def plankuv(o,ax=None,cont=None):
    """render script"""
    me=o.data; co=[v.co for v in me.vertices]
    if ax is None: d=[max(c[i] for c in co)-min(c[i] for c in co) for i in range(3)]; ax=d.index(max(d))
    mats=[m.name for m in me.materials if m]; B=BB if any(m in('箱板','旧木') for m in mats) else HB; big=1.9 if B is BB else 1.75
    uv=me.uv_layers.get('G') or me.uv_layers.new(name='G'); u0=R.random(); a,b=R.choice(B); fl=R.choice((-1,1)); ot=[i for i in range(3) if i!=ax]; lo=[min(c[i] for c in co) for i in range(3)]; hi=[max(c[i] for c in co) for i in range(3)]
    for f in me.polygons:
        n=f.normal; nd=max(range(3),key=lambda i:abs(n[i]));
        if nd==ax: ac,al=ot
        else: ac=[i for i in ot if i!=nd][0]; al=ax
        for l in f.loop_indices:
            c=co[me.loops[l].vertex_index]
            if cont and nd!=ax: uv.data[l].uv=(c[ax]/cont[1]+u0,cont[0](c)/cont[1])
            else: t=(c[ac]-lo[ac])/max(1e-6,max(hi[ac]-lo[ac],.03)); uv.data[l].uv=(c[al]/big*(1 if nd!=ax else .3)+u0,a+(b-a)*min(1,max(0,t if hi[ac]-lo[ac]<.5 else c[ac]*2%1)))
WALLW=pbr('木匠房墙','damaged_plaster',2.6,.26,.8,(1,.82,.62),1,.55)
FLW=N('夯土地'); FLW.P(); d_=f'{PH}/'; v_=FLW.coord(scale=.55); v2_=FLW.coord(scale=1.1)
_m=FLW.ramp(FLW.math('ADD',FLW.noise(1.3,6,FLW.coord(),.68),FLW.math('MULTIPLY',FLW.noise(9,4,FLW.coord(),.6),.18)),(.50,0.),(.66,1.))
_c=FLW.mix(_m,FLW.mix(1,FLW.rgb(FLW.tex(d_+'dirt_floor/Diffuse.jpg',v_).outputs[0],sat=.6,val=.55),(1.,.92,.84),'MULTIPLY'),FLW.mix(1,FLW.rgb(FLW.tex(d_+'wood_chips/Diffuse.jpg',v2_).outputs[0],sat=.9,val=1.9),(1.,.85,.68),'MULTIPLY'))
FLW.P(Base_Color=FLW.mix(1,_c,FLW.ramp(FLW.noise(.8,6,FLW.coord(),.65),(.35,.5),(.65,1.05)),'MULTIPLY'),Roughness=.88,Specular_IOR_Level=.25,Normal=FLW.bump(FLW.mix(_m,FLW.tex(d_+'dirt_floor/Disp.jpg',v_,True).outputs[0],FLW.tex(d_+'wood_chips/Disp.jpg',v2_,True).outputs[0]),.02,.9)); FLW=FLW.m
def plain(name,col,rough=.4,metal=0,coat=0,emit=None,es=0):
    n=N(name); n.P(Base_Color=(*col,1),Roughness=rough,Metallic=metal,Coat_Weight=coat)
    if emit: n.P(Emission_Color=(*emit,1),Emission_Strength=es)
    return n.m
FOAM=plain('泡沫箱',(.30,.34,.35),.7); ICE=plain('碎冰',(.75,.85,.9),.12); TUBE=plain('灯管',(1,1,1),.4,0,0,(.80,.95,1.),14); BULB=plain('灯泡',(1,1,1),.4,0,0,(1,.55,.2),30); IRON=plain('黑铁',(.03,.03,.03),.45,.9)
def bark():
    n=N('树皮'); uv=n.n('UVMap',uv_map='G').outputs[0]; d=f'{PH}/chinese_cedar_bark/'; nm=n.n('NormalMap',{'Strength':1.3},uv_map='G'); n.set(nm,'Color',n.tex(d+'nor_gl.jpg',uv,True).outputs[0])
    c=n.mix(1,n.rgb(n.tex(d+'Diffuse.jpg',uv).outputs[0],sat=1.05,val=1.5),n.ramp(n.noise(2.3,6,n.coord(),.65),(.35,.65),(.65,1.1)),'MULTIPLY')
    n.P(Base_Color=c,Roughness=.9,Specular_IOR_Level=.2,Normal=n.bump(n.tex(d+'Disp.jpg',uv,True).outputs[0],.012,.8,nm.outputs[0])); return n.m
BARK=bark()
def rings():
    n=N('年轮'); x=n.n('SeparateXYZ',{'Vector':n.coord()}).outputs; w=n.noise(4,3,n.coord(),.5)
    r=n.math('SQRT',n.math('ADD',n.math('POWER',n.math('ADD',x[0],.02),2.),n.math('POWER',n.math('SUBTRACT',x[2],.03),2.))); r2=n.math('ADD',r,n.math('MULTIPLY',w,.02))
    s=n.math('SINE',n.math('MULTIPLY',r2,520.)); ring=n.ramp(n.math('ADD',.5,n.math('MULTIPLY',s,.5)),(.55,(1,1,1)),(.95,(.55,.36,.22)))
    body=n.ramp(r,(.0,(.50,.22,.11)),(.17,(.56,.27,.13)),(.20,(.78,.56,.34)),(.29,(.80,.60,.38))); a=n.n('Math',operation='ARCTAN2'); n.set(a,0,x[2]); n.set(a,1,x[0])
    cr=n.ramp(n.noise(9,2,None,.4),(.4,1.),(.41,1.)); pass
    cra=n.ramp(n.math('ADD',n.math('MULTIPLY',n.math('ABSOLUTE',n.math('SINE',n.math('ADD',n.math('MULTIPLY',a.outputs[0],3.5),n.math('MULTIPLY',w,2.2)))),n.math('ADD',.35,n.math('MULTIPLY',r,2.4))),n.math('MULTIPLY',n.noise(30,4,n.coord(),.7),.05)),(.030,.10),(.055,1.))
    c=n.mix(1,n.mix(1,body,ring,'MULTIPLY'),cra,'MULTIPLY'); saw=n.noise(70,4,n.coord(scale=(.06,1,2.2)),.65)
    n.P(Base_Color=n.mix(1,c,n.ramp(saw,(.3,.72),(.7,1.08)),'MULTIPLY'),Roughness=.6,Specular_IOR_Level=.3,Normal=n.bump(n.math('MULTIPLY',saw,cra),.004,.8)); return n.m
RING=rings()
def cutface():
    n=N('锯面'); x=n.n('SeparateXYZ',{'Vector':n.coord()}).outputs; g=n.noise(3,7,n.coord(scale=(18,.7,18)),.65); ax=n.math('ADD',n.math('ABSOLUTE',x[0]),n.math('MULTIPLY',g,.05))
    c=n.mix(1,n.ramp(ax,(.17,(.50,.225,.10)),(.23,(.76,.54,.32))),n.ramp(g,(.3,.55),(.68,1.08)),'MULTIPLY'); n.P(Base_Color=c,Roughness=.55,Specular_IOR_Level=.35,Normal=n.bump(g,.0015,.6)); return n.m
CUT=cutface(); STEEL0=plain('刨刀',(.5,.5,.5),.3,1.)

S0=.70; SY=-2.5; SXC=.03; SZC=S0+.115
def filled(name,outs,c,mats,y0,y1,bev):
    cu=bpy.data.curves.new(name,'CURVE'); cu.dimensions='2D'; cu.fill_mode='BOTH'; cu.extrude=(y1-y0)/2-bev; cu.bevel_depth=bev; cu.bevel_resolution=4; cu.offset=-bev
    for P in outs:
        q=cu.splines.new('POLY'); q.points.add(len(P)-1); q.use_cyclic_u=True
        for i,p in enumerate(P): q.points[i].co=(p[0],p[1],0,1)
    o=bpy.data.objects.new(name,cu); sc.collection.objects.link(o); bpy.context.view_layer.update(); me=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o)
    co=np.empty(len(me.vertices)*3,'f'); me.vertices.foreach_get('co',co); co=co.reshape(-1,3); co=np.stack([co[:,0],(y0+y1)/2-co[:,2],co[:,1]],1); me.vertices.foreach_set('co',co.ravel()); me.update()
    me.materials.clear(); [me.materials.append(m) for m in mats]; me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(35)); k=bpy.data.objects.new(name,me); c.objects.link(k); return k
def rrect(x0,x1,z0,z1,r,n=10):
    P=[]
    for cx,cz,a in((x1-r,z1-r,0),(x0+r,z1-r,90),(x0+r,z0+r,180),(x1-r,z0+r,270)): P+=[(cx+r*math.cos(math.radians(a+90*k/n)),cz+r*math.sin(math.radians(a+90*k/n))) for k in range(n+1)]
    return P
def _unused_plastic():
    n=N('湿塑料箱'); o=n.coord(); sc_=n.noise(38,6,n.coord(scale=(1,5,5)),.75); d=n.noise(9,7,o,.7); f=n.noise(420,2,o)
    c=n.mix(1,n.ramp(d,(.3,(.17,.185,.19)),(.62,(.31,.33,.335))),n.ramp(sc_,(.30,.55),(.46,1.)),'MULTIPLY')
    wet=n.ramp(n.noise(17,5,o,.55),(.44,0.),(.52,1.)); r=n.math('ADD',.055,n.math('MULTIPLY',n.math('SUBTRACT',1.,wet),n.math('ADD',.22,n.math('MULTIPLY',sc_,.3))))
    n.P(Base_Color=c,Roughness=r,Specular_IOR_Level=.5,Normal=n.bump(n.math('ADD',n.math('MULTIPLY',f,n.math('SUBTRACT',1.,wet)),n.math('MULTIPLY',wet,.9)),.0005,.6)); return n.m
BLK=plain('黑',(.002,.002,.002),.9)
def lidwood():
    n=N('湿鱼箱板'); uv=n.n('UVMap',uv_map='G').outputs[0]; d=f'{PH}/lid/'; T_=lambda f,nc: n.tex(d+f,uv,nc,ext='MIRROR').outputs[0]
    o=n.coord(); wet=n.ramp(n.math('ADD',n.noise(7,5,o,.6),n.math('MULTIPLY',n.noise(60,3,n.coord(scale=(.25,1,1)),.6),.10)),(.50,0.),(.60,1.)); wet.node.name='湿'
    c=n.mix(1,n.rgb(T_('Diffuse.jpg',False),sat=.75,val=.62),(.93,.97,1.),'MULTIPLY'); c=n.mix(n.math('MULTIPLY',wet,.62),c,n.mix(1,c,(.20,.17,.15),'MULTIPLY'))
    nm=n.n('NormalMap',{'Strength':1.5},uv_map='G'); n.set(nm,'Color',T_('nor_gl.jpg',True)); n.set(nm,'Strength',n.math('SUBTRACT',1.5,n.math('MULTIPLY',wet,.7)))
    rr_=n.math('MULTIPLY',T_('Rough.jpg',True),1.); rr_=n.math('SUBTRACT',rr_,n.math('MULTIPLY',wet,n.math('ADD',.38,n.math('MULTIPLY',n.noise(140,3,o),.22))),True)
    n.P(Base_Color=c,Roughness=n.math('MAXIMUM',rr_,.09),Specular_IOR_Level=.5,Normal=n.bump(n.noise(900,2,o),.00015,.4,nm.outputs[0])); return n.m
LID=lidwood(); PB=[(.025,.288),(.305,.605),(.640,.960)]
def liduv(o,ax2,b,u0,flip=1,lo=None,hi=None):
    me=o.data; uv=me.uv_layers.new(name='G'); co=[v.co for v in me.vertices]; a,c=1-PB[b][1],1-PB[b][0]; lo=min(q[ax2] for q in co) if lo is None else lo; hi=max(q[ax2] for q in co) if hi is None else hi; ot=3-ax2
    for f in me.polygons:
        side=abs(f.normal[ax2])>.6
        for l in f.loop_indices: q=co[me.loops[l].vertex_index]; t=(q[ax2]-lo)/(hi-lo); t=min(1,max(0,t+(q[ot]*2 if side else 0)*.3)); uv.data[l].uv=(u0+flip*q[0]/.60,a+(c-a)*(t if flip>0 else 1-t))
def sagb(o,seed):
    q=random.Random(seed); a,b=q.uniform(-.0014,.0014),q.uniform(-.0016,.0016)
    o.location=(0,0,0); o.rotation_euler=(0,0,0)
    for v in o.data.vertices: v.co.z+=a*math.sin(v.co.x*4+seed)+b*(v.co.y%.14-.07)/.07
y=-3.392; seq=[1,0,2,1,2,0]
for k in range(6):
    w=(.132,.138,.134,.141,.133,.120)[k]
    bm=bmesh.new(); nx=40; g0=[[bm.verts.new((-.75+1.5*i/nx,y+(w if j else 0)+.0016*math.sin(i*1.3+k*2+j),z)) for i in range(nx+1)] for z in(S0-.018,S0) for j in(0,1)]
    for a,b_ in((1,0),(2,3),(0,2),(3,1)):
        for i in range(nx): bm.faces.new((g0[a][i],g0[a][i+1],g0[b_][i+1],g0[b_][i]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces); me=bpy.data.meshes.new('箱盖板'); bm.to_mesh(me); bm.free(); me.materials.append(LID); o=bpy.data.objects.new('箱盖板',me); A.objects.link(o); liduv(o,1,seq[k],.31+.37*k,1 if k%2 else -1); sagb(o,k); m=o.modifiers.new('b','BEVEL'); m.width=.0022; m.segments=3; m.limit_method='ANGLE'; me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); me.set_sharp_from_angle(angle=.6); y+=w+(.007,.009,.005,.008,.006,0)[k]
box('盖下',A,(-.74,-3.38,S0-.16),(.74,SY,S0-.10),BLK)
for x in(-.60,.62): box('盖撑',A,(x-.03,-3.38,S0-.045),(x+.03,SY-.02,S0-.020),LID).data.uv_layers.new(name='G')
HOLE=rrect(SXC-.066,SXC+.066,SZC-.024,SZC+.024,.0238,14)
def fboard(x0,x1,z0,z1,b,u0,hole=None,y=SY,th=.018):
    o=filled('箱端板',[rrect(x0,x1,z0,z1,.004,3)]+([hole] if hole else []),A,[LID],y,y+th,.0026); liduv(o,2,b,u0,1,z0,z1)
    for v in o.data.vertices: v.co.z+=.0012*math.sin(v.co.x*9+u0*7) if not hole or abs(v.co.x-SXC)>.10 else 0
    return o
def fcrate(cx,z,y,u,hole=None,w=.68):
    fboard(cx-w/2,cx+w/2,z,z+.046,0,u,None,y+.002); fboard(cx-w/2,cx+w/2,z+.050,z+.182,2,u+.45,hole,y); fboard(cx-w/2,cx+w/2,z+.187,z+.232,1,u+.8,None,y+.001)
    for sx in(-1,1):
        p=box('箱角木',A,(cx+sx*(w/2-.03)-.022,y-.016,z),(cx+sx*(w/2-.03)+.022,y,z+.232),LID,.003); q=p.data.uv_layers.new(name='G')
        for f in p.data.polygons:
            for l in f.loop_indices: c=p.data.vertices[p.data.loops[l].vertex_index].co; q.data[l].uv=(.2+u+(c.z)/.60,.45+(c.x-cx)*1.2+c.y)
        for zz in(z+.02,z+.09,z+.145,z+.21): n_=bpy.data.objects.new('箱钉',NAIL0); A.objects.link(n_); n_.location=(cx+sx*(w/2-.03)+R.uniform(-.006,.006),y-.0166,zz+R.uniform(-.006,.006)); n_.rotation_euler=(math.pi/2+R.gauss(0,.08),0,0)
        box('箱侧板',A,(cx+sx*w/2-.008,y+.018,z),(cx+sx*w/2+.008,y+.42,z+.232),DARKW)
bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=14,v_segments=8,radius=.0042)
for v in bm.verts: v.co.z*=.32
NAIL0=bpy.data.meshes.new('箱钉'); bm.to_mesh(NAIL0); bm.free(); NAIL0.materials.append(plain('锈钉',(.10,.045,.022),.7,.6)); NAIL0.polygons.foreach_set('use_smooth',[True]*len(NAIL0.polygons))
SZC_=SZC; fcrate(SXC,S0+.004,SY,.12,HOLE); fcrate(SXC+.015,S0+.240,SY+.010,.63); fcrate(SXC-.012,S0+.477,SY-.004,1.21)
fcrate(-.79,S0-.10,SY+.09,.9); fcrate(-.77,S0+.137,SY+.11,1.7); fcrate(.86,S0-.16,SY+.15,2.3)

box('黑道上',A,(-.62,SY+.02,1.32),(.62,-1.7,1.33),BLK); box('黑道下',A,(-.62,SY+.02,.30),(.62,-1.7,.31),BLK)
for s in(-1,1): box('黑道侧',A,(s*.62-.005,SY+.02,.30),(s*.62+.005,-1.7,1.33),BLK)

box('远墙',A,(-5,-1.02,-.2),(-.75,-1.,3.2),pbr('远墙','concrete_wall_006',1.6,.3,.5,(.8,.92,1.),.6,.4)); box('远墙',A,(.75,-1.02,-.2),(5,-1.,3.2),bpy.data.materials['远墙'])
box('远地',A,(-5,-6,-.05),(5,-1,-.0),pbr('远地','concrete_floor_worn_001',1.5,.3,.5,(.8,.92,1.),.25,.4))
for i,(x,z) in enumerate(((-1.35,1.62),(-2.2,1.48),(-3.0,1.36),(1.25,1.55),(2.05,1.42),(2.9,1.30))): box(f'远灯_{i}',A,(x-.16,-1.10,z),(x+.16,-1.07,z+.022),TUBE)
for i in range(9): x=R.choice((-1,1))*R.uniform(.95,2.6); box('远箱',A,(x-.25,-1.6,0),(x+.25,-1.2,R.uniform(.5,1.05)),FOAM,.02)

WAT=N('水'); WAT.P(Base_Color=(.9,.96,1.,1),Roughness=.02,IOR=1.33,Transmission_Weight=1.,Specular_IOR_Level=.5); WAT=WAT.m
bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=20,v_segments=12,radius=1.); bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=(0,0,0),plane_no=(0,0,1),clear_inner=True); dm=bpy.data.meshes.new('水珠'); bm.to_mesh(dm); bm.free(); dm.materials.append(WAT); dm.polygons.foreach_set('use_smooth',[True]*len(dm.polygons))
def puddle(cx,cy,r_,h,seed):
    q=random.Random(seed); ph=[q.uniform(0,6.28) for _ in range(5)]; V=[];nr,na=14,72
    for i in range(nr+1):
        p=i/nr
        for j in range(na):
            a=2*math.pi*j/na; rr_=r_*(1+.22*math.sin(2*a+ph[0])+.12*math.sin(3*a+ph[1])+.07*math.sin(5*a+ph[2])+.03*math.sin(9*a+ph[3]))*p; V.append((cx+rr_*math.cos(a)*1.5,cy+rr_*math.sin(a)*.62,S0+h*(1-p**5)-.0004))
    F=[(i*na+j,i*na+(j+1)%na,(i+1)*na+(j+1)%na,(i+1)*na+j) for i in range(nr) for j in range(na)]; mesh('水洼',V,F,A,WAT,True)
for q in((-.265,-2.905,.030,.0016,1),(-.060,-2.945,.013,.0013,2),(.165,-2.965,.026,.0016,3),(.215,-2.72,.034,.0017,4),(-.150,-2.74,.030,.0015,5),(-.02,-2.615,.030,.0016,6),(.10,-2.59,.018,.0013,7),(-.31,-3.06,.03,.0015,8),(.045,-3.045,.010,.0011,9)): puddle(*q)
for i in range(260):
    x,y=R.uniform(-.42,.40),R.uniform(-3.34,-2.53); r=min(.0065,max(.0008,R.lognormvariate(-6.2,.55)))
    if -.075<x<.135 and -2.95<y<-2.78: continue
    if -.225<x<-.115 and -3.10<y<-2.88: continue
    o=bpy.data.objects.new('水珠',dm); A.objects.link(o); o.location=(x,y,S0); o.scale=(r*R.uniform(.85,1.4),r*R.uniform(.85,1.3),r*R.uniform(.35,.55)); o.rotation_euler[2]=R.uniform(0,6)

LX=-.40; Y0,Y1=1.15,4.25; LZ=.63; rad=.30
def prof(a,y): return rad*(1+.035*math.sin(2*a+.7)+.022*math.sin(5*a+1.9+y*.5)+.012*math.sin(11*a+y*2.2))*(1-.045*(y-Y0)/(Y1-Y0))
_im=bpy.data.images.load(f'{PH}/chinese_cedar_bark/Disp.jpg'); _w,_h=_im.size; _px=np.empty(_w*_h*4,'f'); _im.pixels.foreach_get(_px); _px=_px.reshape(_h,_w,4)[:,:,0]; _mean=float(_px.mean())
def rel(a,y): u,v=(a*rad/1.1)%1,(y/1.1)%1; return float(_px[int(v*_h)%_h,int(u*_w)%_w])-_mean
cuts=[-.40,-.175,-.055,.065,.18,.40]; ny=300
for s in range(5):
    z0,z1=cuts[s],cuts[s+1]; V=[];F=[];mi=[]
    for i in range(ny):
        y=Y0+(Y1-Y0)*i/(ny-1)
        zs=[z0 if s else None, z1 if s<4 else None]
        def ang(z):
            lo,hi=-math.pi/2,math.pi/2
            for _ in range(26):
                m_=(lo+hi)/2
                if prof(m_,y)*math.sin(m_)<z: lo=m_
                else: hi=m_
            return lo
        def angL(z):
            lo,hi=math.pi/2,3*math.pi/2
            for _ in range(26):
                m_=(lo+hi)/2
                if prof(m_,y)*math.sin(m_)>z: lo=m_
                else: hi=m_
            return lo
        a0=ang(z0) if s else -math.pi/2; a1=ang(z1) if s<4 else math.pi/2; b1=angL(z1) if s<4 else math.pi/2; b0=angL(z0) if s else 3*math.pi/2
        nn=48; ring=[a0+(a1-a0)*k/(nn-1) for k in range(nn)]+[b1+(b0-b1)*k/(nn-1) for k in range(nn)]
        for a in ring:
            r=prof(a,y)+.030*rel(a,y); V.append((r*math.cos(a),y-Y0,r*math.sin(a)))
    n=96
    for i in range(ny-1):
        for j in range(n):
            q=(j+1)%n; F.append((i*n+j,i*n+q,(i+1)*n+q,(i+1)*n+j)[::-1]); mi.append(1 if j in(47,95) else 0)
    F.append(tuple(range(n))); mi.append(2); F.append(tuple((ny-1)*n+j for j in range(n))[::-1]); mi.append(2)
    o=mesh(f'原木_{s}',V,F,LG,[BARK,CUT,RING],True); g_=o.data.uv_layers.new(name='G'); co_=[v.co for v in o.data.vertices]
    for f in o.data.polygons:
        a0_=None
        for l in f.loop_indices:
            c=co_[o.data.loops[l].vertex_index]; a=math.atan2(c.z,c.x)%(2*math.pi)
            if a0_ is None: a0_=a
            if a-a0_>3: a-=2*math.pi
            elif a0_-a>3: a+=2*math.pi
            g_.data[l].uv=(a*rad/1.1,(c.y+Y0)/1.1)
    o.data.polygons.foreach_set('material_index',mi); o.data.set_sharp_from_angle(angle=math.radians(40)); o.location=(LX,Y0,LZ)
    bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(o.data); bm.free()
for k in range(4):
    for y in(1.55,2.7,3.85): o=box(f'垫木_{k}',LG,(-.24,-.016,-.011),(.24,.016,.011),CED,.002); o.location=(LX+R.uniform(-.02,.02),y+R.uniform(-.03,.03),LZ+cuts[k+1]+k*.024+.012)
for y in(1.75,3.65):
    box('马架',LG,(LX-.42,y-.07,.18),(LX+.42,y+.07,.30),DARKW,.006)
    for s in(-1,1):
        o=box('马架腿',LG,(-.035,-.04,0),(.035,.04,.36),DARKW,.004); o.location=(LX+s*.36,y,-.0); o.rotation_euler=(0,-s*.22,0); o=box('楔子',LG,(LX+s*.20-.05,y-.05,.30),(LX+s*.20+.05,y+.05,.37),CEDX,.003)

gx,gy=[-3.6+7.2*i/120 for i in range(121)],[.14+13.8*j/230 for j in range(231)]
def gz(x,y): return -.008+.016*mathutils.noise.noise(Vector((x*1.3,y*1.3,0)))+.007*mathutils.noise.noise(Vector((x*5,y*5,3)))
mesh('木匠房地板',[(x,y,gz(x,y)) for y in gy for x in gx],[(j*121+i,j*121+i+1,(j+1)*121+i+1,(j+1)*121+i) for j in range(230) for i in range(120)],W,FLW,True)
box('木匠房侧墙',W,(3.6,.14,0),(3.7,14,3.6),WALLW)
for lo,hi in(((.14,0),(6.9,3.6)),((9.7,0),(14,3.6)),((6.9,0),(9.7,1.0)),((6.9,2.35),(9.7,3.6))): box('木匠房侧墙',W,(-3.7,lo[0],lo[1]),(-3.6,hi[0],hi[1]),WALLW)
box('木匠房后墙',W,(-3.7,13.9,0),(3.7,14,3.6),WALLW); box('木匠房顶',W,(-3.7,.14,3.55),(3.7,14,3.62),DARKW); box('木匠房前墙里',W,(-3.7,.128,1.42),(3.7,.15,3.6),WALLW)
for y in(2.6,5.2,7.8,10.4): box('大梁',W,(-3.6,y-.09,2.95),(3.6,y+.09,3.18),DARKW,.01)

WX=-3.55; WY0,WY1,WZ0,WZ1=6.9,9.7,1.0,2.35
def paper():
    n=N('窗外天'); o=n.coord(); x=n.n('SeparateXYZ',{'Vector':o}).outputs; col=n.n('RGB'); col.name='天色'; val=n.n('Value'); val.name='天亮'
    cy=n.math('FLOOR',n.math('DIVIDE',n.math('SUBTRACT',x[1],WY0),(WY1-WY0)/14)); cz=n.math('FLOOR',n.math('DIVIDE',n.math('SUBTRACT',x[2],WZ0),(WZ1-WZ0)/6)); wn=n.n('TexWhiteNoise',{'Vector':n.n('CombineXYZ',{'X':cy,'Y':cz}).outputs[0]}).outputs[0]
    pane=n.math('ADD',.74,n.math('MULTIPLY',wn,.30)); fib=n.ramp(n.noise(26,7,n.coord(scale=(1,1,2.2)),.75),(.30,.86),(.70,1.04))
    tree=n.ramp(n.math('ADD',n.noise(1.5,3,n.coord(scale=(1,1.3,.75)),.55),n.math('MULTIPLY',n.math('SUBTRACT',x[2],1.65),.34)),(.40,.34),(.62,1.))
    stain=n.ramp(n.noise(3.2,5,n.coord(loc=(3,1,2)),.6),(.34,(.80,.70,.52)),(.55,(1.,.985,.95)))
    c=n.mix(1,n.mix(1,n.mix(1,col.outputs[0],stain,'MULTIPLY'),tree,'MULTIPLY'),n.mix(1,fib,pane,'MULTIPLY'),'MULTIPLY')
    n.P(Base_Color=(.20,.18,.14,1),Roughness=.95,Specular_IOR_Level=.1,Emission_Color=c,Emission_Strength=val.outputs[0]); return n.m
SKY=paper(); XP=WX-.0165; mesh('窗外天',[(XP,WY0,WZ0),(XP,WY1,WZ0),(XP,WY1,WZ1),(XP,WY0,WZ1)],[(0,1,2,3)],W,SKY)
for a,b in((WY0-.09,WY0),(WY1,WY1+.09),((WY0+WY1)/2-.04,(WY0+WY1)/2+.04)): box('窗框',W,(WX-.05,a,WZ0-.08),(WX+.10,b,WZ1+.08),DARKW,.005)
for a,b in((WZ0-.09,WZ0),(WZ1,WZ1+.09)): box('窗框',W,(WX-.05,WY0-.12,a),(WX+.12,WY1+.12,b),DARKW,.005)
for i in range(1,14): y=WY0+(WY1-WY0)*i/14; box('窗棂',W,(WX-.012,y-.011,WZ0),(WX+.012,y+.011,WZ1),DARKW,.002)
for i in range(1,6): z=WZ0+(WZ1-WZ0)*i/6; box('窗棂',W,(WX-.012,WY0,z-.010),(WX+.012,WY1,z+.010),DARKW,.002)
for i in [i for i in range(26) if i%2==0 or not 11<=i<=19]:
    s=-1 if i%2 else 1; y=1+i*.47+R.uniform(-.1,.1); w=R.uniform(.10,.17); h=R.uniform(1.7,2.9); o=box('靠墙杉板',W,(-.018,-w,0),(.018,w,h),R.choice((CEDZ,CEDZ,DARKW)),.003); o.location=(s*(3.55-h*.17),y,0); o.rotation_euler=(R.uniform(-.03,.03),s*.17,R.uniform(-.05,.05))
for i in range(9): o=box('码着的板',W,(-.55,-1.3,0),(.55,1.3,.045),CED,.003); o.location=(-2.55+R.uniform(-.04,.04),3.6+R.uniform(-.08,.08),.12+i*.062); o.rotation_euler[2]=R.uniform(-.02,.02)
for i in range(6): o=box('码着的板',W,(-.45,-1.2,0),(.45,1.2,.045),CED,.003); o.location=(2.7+R.uniform(-.04,.04),9.6+R.uniform(-.08,.08),.12+i*.062); o.rotation_euler[2]=R.uniform(-.02,.02)
model('wooden_stool_01',W,(1.55,9.9,0),.4); model('wooden_ladder',W,(-1.55,13.35,0),.2)
def stack(cx,cy,n,wx,ly,rz,mats=(CED,CED,DARKW)):
    for i in range(n):
        o=box('码着的板',W,(-wx/2,-ly/2,0),(wx/2,ly/2,.048),R.choice(mats),.003); o.location=(cx+R.gauss(0,.025),cy+R.gauss(0,.05),.10+i*.074); o.rotation_euler[2]=rz+R.gauss(0,.012)
        for u in(-.38,0,.38): q=box('垫条',W,(-wx/2-.02,-.018,0),(wx/2+.02,.018,.026),DARKW,.002); q.location=(cx-math.sin(rz)*u*ly,cy+math.cos(rz)*u*ly,.10+i*.074-.026); q.rotation_euler[2]=rz
stack(-2.70,11.75,13,.62,2.5,.03); stack(-1.72,12.05,8,.55,2.3,-.05); stack(1.25,12.75,10,.60,2.2,1.52)
for i in range(30):
    x=-3.3+i*.225+R.uniform(-.07,.07)
    if -1.95<x<-1.15: continue
    w=R.uniform(.06,.13); h=R.uniform(1.5,3.0); o=box('靠墙杉板',W,(-w,-.017,0),(w,.017,h),R.choice((CEDZ,DARKW,DARKW)),.003); a=R.uniform(.10,.20); o.location=(x,13.87-h*a,0); o.rotation_euler=(-a,R.uniform(-.05,.05),R.uniform(-.06,.06))
for i in range(13):
    y=10.05+i*.27; w=R.uniform(.07,.14); h=R.uniform(1.6,2.8); o=box('靠墙杉板',W,(-.017,-w,0),(.017,w,h),R.choice((CEDZ,DARKW,DARKW)),.003); a=R.uniform(.09,.17); o.location=(-3.55+h*a,y,0); o.rotation_euler=(R.uniform(-.05,.05),-a,R.uniform(-.05,.05))
for y in(5.2,10.02,12.6): box('木柱',W,(-3.6,y-.08,0),(-3.44,y+.08,3.5),DARKW,.012)
for x in(-1.9,.2,2.3): box('木柱',W,(x-.08,13.76,0),(x+.08,13.9,3.5),DARKW,.012)
box('横木',W,(-3.6,.2,2.55),(-3.50,13.9,2.67),DARKW,.008); box('横木',W,(-3.6,13.80,2.55),(3.6,13.9,2.67),DARKW,.008)
model('tree_stump_01',W,(-2.0,10.15,0),.8); model('wooden_bucket_01',W,(-2.55,10.05,0),.6); model('wooden_bucket_02',W,(.35,12.9,0),1.1,.8)
RL=plain('桶漆',(.36,.007,.0045),.05,0,1.)
def bucket(mid,x,y,w,rot):
    model(mid,W,(x,y,0),rot); d=dims(mid); k=w/max(d[0],d[1]); o=[o for o in W.objects if o.data and o.name.startswith(mid)][-1]; o.scale=(k,)*3; return float(d[2]*k)
for i,(mid,x,y,w,rt) in enumerate((('wooden_bucket_02',1.05,7.30,.40,.4),('wooden_bucket_01',.95,6.70,.25,2.))):
    h=bucket(mid,x,y,w,rt); hh=h if i==0 else h*.62; q=mesh(f'漆面_{i}',[(w*.40*math.cos(a),w*.40*math.sin(a),0) for a in np.linspace(0,2*math.pi,48,endpoint=False)],[tuple(range(48))],W,RL); q.location=(x,y,hh*.8); q['h']=hh; print('LOG pot',h)
def brush(x,y,z,rz,tilt):
    e=bpy.data.objects.new('漆刷',None); W.objects.link(e); e.location=(x,y,z); e.rotation_euler=(0,tilt,rz)
    for lo,hi,m,b in(((-.17,-.026,-.005),(.04,.026,.005),CEDX,.003),((.03,-.028,-.007),(.055,.028,.007),IRON,.002),((.05,-.027,-.006),(.10,.027,.006),RL,.004)): o=box('漆刷',W,lo,hi,m,b); o.parent=e
brush(.72,7.05,.012,.5,.0)

for x,y,z in((-.9,3.0,2.45),(1.5,9.9,2.35)):
    bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=16,v_segments=10,radius=.035); me=bpy.data.meshes.new('泡'); bm.to_mesh(me); bm.free(); me.materials.append(BULB); o=bpy.data.objects.new('灯泡',me); W.objects.link(o); o.location=(x,y,z)
    bm=bmesh.new(); bmesh.ops.create_cone(bm,cap_ends=False,segments=32,radius1=.17,radius2=.035,depth=.10); me=bpy.data.meshes.new('罩'); bm.to_mesh(me); bm.free(); me.materials.append(IRON); o=bpy.data.objects.new('灯罩',me); W.objects.link(o); o.location=(x,y,z+.07); box('电线',W,(x-.004,y-.004,z+.11),(x+.004,y+.004,3.5),IRON)

def curl(turns,r_,w,seed):
    q=random.Random(seed); V=[];n=int(30*turns); pa=q.uniform(.08,.26); dr=q.uniform(-.5,.5); ph=q.uniform(0,6)
    for i in range(n+1):
        a=2*math.pi*i/30; t=i/n; rr_=r_*(1+pa*a/6.28)*(1+.07*math.sin(a*.7+ph)); wd=w*(.55+.45*min(1,t*4,(1-t)*5))*(1+.05*math.sin(i*1.7)); y=dr*w*a*.35
        for k in range(4): z=(k/3-.5)*wd; V.append(((rr_+.0016*math.sin(k*1.5))*math.cos(a),y+z,(rr_+.0016*math.sin(k*1.5))*math.sin(a)))
    F=[(4*i+k,4*i+k+1,4*i+k+5,4*i+k+4) for i in range(n) for k in range(3)]; me=bpy.data.meshes.new('刨花'); me.from_pydata(V,[],F); me.materials.append(CURL); me.polygons.foreach_set('use_smooth',[True]*len(F)); uv=me.uv_layers.new(name='G'); u0=q.random(); b0=q.randrange(13)/13
    for f in me.polygons:
        for l in f.loop_indices: v=me.loops[l].vertex_index; uv.data[l].uv=(u0+(v//4)/30*2*math.pi*r_/1.75,b0+.008+.055*(v%4)/3)
    o=bpy.data.objects.new('tmp',me); sc.collection.objects.link(o); m=o.modifiers.new('s','SOLIDIFY'); m.thickness=.0006; bpy.context.view_layer.update(); me2=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o); return me2
CM=[curl(R.choice((.45,.8,1.3,1.9,2.8,3.6)),R.uniform(.007,.022),R.uniform(.012,.042),i) for i in range(18)]
def heap(cx,cy,sp,n,h=0,z0=0.):
    for i in range(n):
        o=bpy.data.objects.new('地上刨花',R.choice(CM)); W.objects.link(o); x,y=R.gauss(cx,sp),R.gauss(cy,sp); d=math.hypot(x-cx,y-cy)/sp; o.location=(x,y,z0+.012+h*max(0,1-d*.6)*R.random()); o.rotation_euler=[R.uniform(0,6.28) for _ in range(3)]; o.scale=(R.uniform(.6,1.4),)*3
heap(-.95,1.9,.22,150,.10); heap(-1.3,1.95,.10,34,.03,.862); heap(.25,2.6,.45,170,.03); heap(.55,4.3,.5,150,.04); heap(-.6,6.2,.6,170,.05); heap(1.4,7.6,.6,150,.03); heap(0,8.4,.8,160,.02); heap(-2.85,9.75,.24,170,.30); heap(-1.2,11.2,.42,150,.16); heap(.6,11.9,.40,130,.14)
def fir(name,front=False):
    n=N(name); uv=n.n('UVMap',uv_map='G').outputs[0]; d=f'{PH}/lid/'; T_=lambda f,nc: n.tex(d+f,uv,nc,ext='MIRROR').outputs[0]; o=n.coord(); inf=n.n('ObjectInfo').outputs['Random']
    c=n.mix(1,n.rgb(T_('Diffuse.jpg',False),sat=1.05,val=1.02),(1.,.80,.57),'MULTIPLY'); c=n.mix(1,c,n.mix(inf,(.66,.63,.60),(1.08,1.,.92)),'MULTIPLY')
    c=n.mix(1,c,n.ramp(n.noise(4.5,6,o,.68),(.33,.42),(.60,1.04)),'MULTIPLY')
    u=n.n('SeparateXYZ',{'Vector':uv}).outputs; ph=n.math('ADD',n.math('MULTIPLY',u[0],.60*6.283/.0052),n.math('ADD',n.math('MULTIPLY',u[1],26.),n.math('MULTIPLY',n.noise(9,2,o),9.)))
    saw=n.math('MULTIPLY',n.math('SINE',ph),n.ramp(n.noise(11,3,n.coord(loc=(2,5,1)),.5),(.44,0.),(.60,1.)))
    c=n.mix(n.math('MULTIPLY',n.math('ADD',n.math('MULTIPLY',saw,.5),.5),.16),c,(.10,.065,.038))
    if front:
        p=n.n('SeparateXYZ',{'Vector':o}).outputs; ax=n.math('ABSOLUTE',p[0]); dx=n.math('MINIMUM',n.math('ABSOLUTE',n.math('ADD',p[0],.13)),n.math('ABSOLUTE',n.math('SUBTRACT',ax,.585))); dx=n.math('ADD',dx,n.math('MULTIPLY',n.math('SUBTRACT',n.noise(90,3,o),.5),.008)); st=0.
        for zn in(-.042,.0405):
            dz=n.math('SUBTRACT',p[2],zn); k=n.math('MULTIPLY',n.ramp(dx,(.001,1.),(.011,0.)),n.ramp(n.math('ADD',.5,n.math('MULTIPLY',dz,8.)),(.10,0.),(.46,1.),(.53,.85),(.57,0.))); st=k if st==0. else n.math('MAXIMUM',st,k)
        c=n.mix(n.math('MULTIPLY',st,.72),c,(.060,.022,.009))
        us=n.n('UVMap',uv_map='S').outputs[0]; ink=n.tex(d+'stencil.png',us,True,ext='CLIP').outputs[0]; ink=n.math('MULTIPLY',ink,n.ramp(n.noise(210,4,n.coord(scale=(.12,1,1)),.7),(.36,.25),(.58,1.))); c=n.mix(n.math('MULTIPLY',ink,.90),c,(.016,.015,.015))
    nm=n.n('NormalMap',{'Strength':2.},uv_map='G'); n.set(nm,'Color',T_('nor_gl.jpg',True)); q=n.bump(n.math('ADD',saw,n.math('MULTIPLY',n.noise(420,4,n.coord(scale=(.2,.2,1)),.7),1.2)),.00045,.8,nm.outputs[0])
    n.P(Base_Color=c,Roughness=n.math('ADD',n.math('MULTIPLY',T_('Rough.jpg',True),.4),.52,True),Specular_IOR_Level=.3,Normal=q); return n.m
PX=PY=PZ=fir('箱板'); PF=fir('箱前板',True)

X0,X1,Z0,Z1=-.60,.60,.13,1.56; YA,YB=CY-1.32,CY+1.28
def sawn(name,h,mat,c0):
    """render script"""
    d=sorted(range(3),key=lambda i:-h[i]); la,wi,th=d; q=random.Random(name); L=2*h[la]; n=max(8,int(L/.011)); V=[];F=[]; sd=q.uniform(0,90); nz=lambda t,k: mathutils.noise.noise(Vector((t,k*7.3,sd)))
    def pt(a,b,c_): p=[0,0,0]; p[la]=a; p[wi]=b; p[th]=c_; return p
    for i in range(n+1):
        a=-h[la]+L*i/n
        for k,(sw,st) in enumerate(((-1,-1),(1,-1),(1,1),(-1,1))):
            e=.0011*nz(a*5,sw)+.0006*nz(a*37,sw+4); ch=.0012+.0012*max(0,nz(a*23,k+9))+.010*max(0,nz(a*11,k+20)-.42)
            ch=min(ch,.6*h[th]); w_=sw*(h[wi]+e); t_=st*(h[th]+.0005*nz(a*6,st+30)); en=(.0022*nz(k*3.1+i,55)) if i in(0,n) else 0
            A_,B_=(w_,t_-st*ch),(w_-sw*ch*1.3,t_)
            for x in((B_,A_) if k in(1,3) else (A_,B_)): V.append(pt(a+en,*x))
    for i in range(n):
        for j in range(8): F.append((i*8+j,i*8+(j+1)%8,(i+1)*8+(j+1)%8,(i+1)*8+j))
    F+= [tuple(range(8))[::-1],tuple(n*8+j for j in range(8))]
    if name.startswith(('箱前','箱顶','箱右')):
        for _ in range(7):
            sw,sg=q.choice((-1,1)),q.choice((-1,1)); a=q.uniform(-.93,.93)*h[la]; l=q.uniform(.012,.042)*sg; b=len(V); out=(-1 if name.startswith('箱前') else 1)*h[th]*q.uniform(.2,.95); w_=q.uniform(.0008,.0019)
            V+=[pt(a,sw*(h[wi]-.001),out),pt(a+l*.15,sw*(h[wi]+.0004),out+w_),pt(a+l*.1,sw*(h[wi]-.0006),out-w_),pt(a+l,sw*(h[wi]+q.uniform(.0015,.005)),out*q.uniform(.9,1.08))]; F+=[(b,b+1,b+3),(b,b+3,b+2),(b+1,b+2,b+3),(b,b+2,b+1)]
    o=mesh(name,V,F,CR,mat); me=o.data; bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free(); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); me.set_sharp_from_angle(angle=.7)
    uv=me.uv_layers.new(name='G'); us=me.uv_layers.new(name='S'); u0=q.uniform(0,9); r0=q.choice(PB); a_,b_=1-r0[1],1-r0[0]; fl=q.choice((-1,1)); co=[v.co for v in me.vertices]
    for f in me.polygons:
        nd=max(range(3),key=lambda i:abs(f.normal[i]))
        for l in f.loop_indices:
            p=co[me.loops[l].vertex_index]
            if nd==la: uv.data[l].uv=(u0+p[wi]/.60*.25,a_+(p[th]+h[th])/.45)
            else: t=((p[wi] if nd==th else p[th]*.6)+h[wi])/(2*h[wi]); uv.data[l].uv=(u0+fl*p[la]/.60,a_+(b_-a_)*min(1,max(0,t)))
            us.data[l].uv=((c0[0]+p[0]-.17)/.30,(c0[2]+p[2]-.42)/.53)
    return o
def plank(name,lo,hi,mat):
    c=[(a+b)/2 for a,b in zip(lo,hi)]; o=sawn(name,[(b-a)/2 for a,b in zip(lo,hi)],mat,c); o.location=c; o.rotation_euler=[R.gauss(0,.004) for _ in range(3)]; o.scale=[1+R.gauss(0,.006) for _ in range(3)]
    d=[b-a for a,b in zip(lo,hi)]
    if name[:2] in('箱前','箱右','箱左','箱顶'):
        th=d.index(min(d)); la=d.index(max(d)); wi=3-th-la; out={'箱前':-1,'箱右':1,'箱左':-1,'箱顶':1}[name[:2]]
        for e_ in(-1,1):
            for w_ in(-.28,.27):
                p=[0,0,0]; p[la]=e_*(d[la]/2-(.055 if la==0 else .03)+R.uniform(-.006,.006)); p[wi]=w_*d[wi]+R.uniform(-.008,.008); p[th]=out*(d[th]/2+.0006); q=bpy.data.objects.new('钉',NAIL); CR.objects.link(q); q.parent=o; q.location=p; q.rotation_euler=((math.pi/2,0,0) if th==1 else (0,math.pi/2,0) if th==0 else (0,0,0)); q.rotation_euler.y+=R.gauss(0,.1); q.scale=(R.uniform(.85,1.2),)*3
        if name.startswith('箱前'):
            for w_ in(-.28,.27): q=bpy.data.objects.new('钉',NAIL); CR.objects.link(q); q.parent=o; q.location=(-.13,-(d[1]/2+.0005),w_*d[2]); q.rotation_euler=(math.pi/2,R.gauss(0,.1),0); q.scale=(R.uniform(.9,1.2),)*3
    return o
bm=bmesh.new(); bmesh.ops.create_cone(bm,cap_ends=True,segments=14,radius1=.0052,radius2=.0044,depth=.0022); NAIL=bpy.data.meshes.new('钉'); bm.to_mesh(NAIL); bm.free(); NAIL.materials.append(plain('钉铁',(.12,.10,.09),.42,1.))
for i,(x,y) in enumerate(((X0,YA),(X1,YA),(X0,YB),(X1,YB))): plank(f'箱柱_{i}',(x-.035,y-.035,.10),(x+.035,y+.035,Z1),PZ)
plank('箱柱_4',(-.165,YA-.036,.10),(-.095,YA+.02,Z1),PZ)
zs=[(.16,.31),(.38,.53),(.60,.75),(.82,.97),(1.04,1.19),(1.245,1.395),(1.43,1.56)]
for i,(a,b) in enumerate(zs):
    plank(f'箱前_{i}',(X0-.04,YA-.058,a),(X1+.04,YA-.036,b),PF); plank(f'箱后_{i}',(X0-.04,YB+.036,a),(X1+.04,YB+.058,b),PX)
    plank(f'箱右_{i}',(X1+.036,YA-.03,a),(X1+.058,YB+.03,b),PY); plank(f'箱左_{i}',(X0-.058,YA-.03,a),(X0-.036,YB+.03,b),PY)
for i in range(13): y=YA+.05+i*(YB-YA-.1)/12; plank(f'箱顶_{i}',(X0-.06,y-.075,Z1),(X1+.06,y+.075,Z1+.022),PX)
for i,x in enumerate((-.45,.45)): plank(f'箱托_{i}',(x-.05,YA-.04,.0),(x+.05,YB+.04,.10),PY)
for i in range(9): y=YA+.05+i*(YB-YA-.1)/8; plank(f'箱底_{i}',(X0-.02,y-.07,.10),(X1+.02,y+.07,.125),PX)
rp=N('箱绳'); f=rp.noise(90,5,rp.coord(),.8); wv=rp.n('TexWave',{'Scale':38.,'Distortion':1.},bands_direction='DIAGONAL').outputs[1]; rp.P(Base_Color=rp.ramp(f,(.3,(.22,.14,.06)),(.7,(.52,.38,.21))),Roughness=.95,Normal=rp.bump(rp.math('ADD',wv,rp.math('MULTIPLY',f,.4)),.004,1.))
def rope(name,pts,r,c,cyc=False):
    cu=bpy.data.curves.new(name,'CURVE'); cu.dimensions='3D'; cu.bevel_depth=r; cu.bevel_resolution=12; s=cu.splines.new('POLY'); s.points.add(len(pts)-1); s.use_cyclic_u=cyc
    for q,p in zip(s.points,pts): q.co=(*p,1)
    cu.materials.append(rp.m); o=bpy.data.objects.new(name,cu); c.objects.link(o); return o
e=.072; ZR=1.005
def sag(a,b,n=14,d=.006): return [(a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t,a[2]+(b[2]-a[2])*t-d*math.sin(math.pi*t)) for t in np.linspace(0,1,n,endpoint=False)]
P=[(X0-e,YA-e,ZR),(X1+e,YA-e,ZR),(X1+e,YB+e,ZR),(X0-e,YB+e,ZR)]; rope('箱绳_横',sum([sag(P[i],P[(i+1)%4]) for i in range(4)],[]),.0085,CR,True)
rope('箱绳_横2',[(p[0],p[1],p[2]-.019) for p in sum([sag(P[i],P[(i+1)%4],14,.012) for i in range(4)],[])],.0085,CR,True)
for x in(-.50,.50): rope('箱绳_竖',[(x,YA-e,.12),(x,YA-e,1.0),(x,YA-e,Z1+.033),(x,YB+e,Z1+.033),(x,YB+e,.12)],.0085,CR)
STEEL=plain('镀锌杆',(.42,.44,.45),.38,.9)
HD=coll('船舱')
for x,y,z,k,rt in((-1.75,8.6,0,1.5,.1),(1.9,9.0,0,1.6,-.15),(-1.6,8.7,.75,1.2,-.1),(2.0,10.4,0,1.7,.3),(-2.6,7.4,0,1.4,.2),(-.6,10.8,0,1.9,0)): model('wooden_crate_02',HD,(x,y,z),rt,k)

LA,LB=Vector((-.62,YA-.07,1.60)),Vector((1.95,5.62,.55)); tt=.246; LP=LA.lerp(LB,tt)
rope('绑绳',[tuple(p) for p in sag(LA,LB,30,.05)]+[tuple(LB)],.0095,TG); LP.z-=.05*math.sin(math.pi*tt)
piv=bpy.data.objects.new('货签_轴',None); TG.objects.link(piv); piv.location=LP

w=bpy.data.worlds.new('World'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.0015,.0017,.002,1)
sc.render.engine='CYCLES'; sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.render.fps=30; sc.cycles.max_bounces=8; sc.cycles.transparent_max_bounces=12; sc.cycles.caustics_reflective=False; sc.cycles.caustics_refractive=False
for _ in range(3): bpy.ops.outliner.orphans_purge(do_recursive=True)
out=ROOT+'/cluster/sets/yikou_s20.blend'; bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=out,compress=True); print('LOG saved %.1f MB'%(os.path.getsize(out)/1e6),len(bpy.data.objects))
