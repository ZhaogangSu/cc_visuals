"""render script"""
import sys,os; R=os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path[:0]=[R+'/cluster/lib',R+'/cluster/props']; from dress19 import *; import look,time
import strip_curtain as SC, ice_bin as IB, swordfish as SW, statement_form as SF
_t=[time.time()]
def tick(n):print(f'用时 {n} {time.time()-_t[0]:.1f}',flush=True);_t[0]=time.time()
S=begin('19-04'); switch(19,'内'); D=bpy.data; O=D.objects; COL=S.collection; rnd=random.Random(1904); pi=math.pi; FAST=bool(os.environ.get('FAST'))
def hide_at(o,f,hide=True):
    """render script"""
    o.hide_render=not hide;o.keyframe_insert('hide_render',frame=0);o.hide_render=hide;o.keyframe_insert('hide_render',frame=f)
    for fc in fcurves(o):
        if fc.data_path=='hide_render':
            for k in fc.keyframe_points:k.interpolation='CONSTANT'

O['软帘1.5'].hide_render=True
for n in('旗鱼台','碎冰筐_枪坑','碎冰筐','龙虾_爬','龙虾箱','警车','门外东西','东门'):
    if n in D.collections:show(n,False)
hall(S,'bright','west',skip=('drip','wind'),flick=None,tubes=((0.,26.),(-6.,15.3),(6.,7.3),(0.,-10.)),warm=((-6.05,38.),(6.05,29.5),(-6.,19.6)))
import hero,hashlib
_p=f'{ROOT}/cluster/hero/hearse.blend';_d=open(_p,'rb').read();hero._got['hearse.blend']=(_p,hashlib.sha1(b'blob %d\0'%len(_d)+_d).hexdigest());del _d
HR=hero.add('hearse',at=(0,.73,0),rotz=180,lod=True)
tick('市场')

KIT=[f'{ROOT}/cluster/sets/{n}_1904.blend' for n in('props','forms')]; CACHED=all(map(os.path.exists,KIT)) and not os.environ.get('BUILD') and not FAST; _made=[]
def kit(name,fn):
    """render script"""
    if CACHED:return O[name]
    b=set(O);q=fn();q.name=name;_made.append((name,[o for o in O if o not in b]));return q
if CACHED:
    for p_,c_ in zip(KIT,('KIT_道具','KIT_单子')):
        with bpy.data.libraries.load(p_,link=False) as (a,b):b.collections=[c_]
        COL.children.link(D.collections[c_])
if not FAST:kit('K_门帘',lambda:SC.make(loc=SC.WEST,**SC.PRESET_19_04))
tick("门帘")
def dup(src,loc,rz=0,name=None):
    o=O[src].copy() if isinstance(src,str) else src.copy();o.animation_data_clear();o.parent=None;o.delta_location=(0,0,0);o.hide_render=False;COL.objects.link(o);o.location=loc;o.rotation_euler=(0,0,rz);o.name=name or o.name;return o
TZ=.838
dup('旗鱼钢台',(-1.84,42.02,0),pi/2,'鱼案'); dup('旗鱼钢台',(-1.80,45.42,0),pi/2+.02,'冰案')
ICE=kit('K_冰箱',lambda:IB.make(loc=(-1.72,45.15,TZ),rot=pi/2+.10,melt=[(1,.05),(450,.45)])); tick('冰箱')
FISH=kit('K_旗鱼',lambda:SW.make(loc=(-1.83,42.02,TZ+.002),rot=pi/2)); tick('旗鱼')
def crate(x,y,z,rz):
    for src in D.collections['件_wooden_crate_02'].objects:
        if 'lid' not in src.name:o=dup(src,(x,y,z),0,'木箱');o.rotation_mode='XYZ';o.rotation_euler=(Matrix.Rotation(rz,3,'Z')@src.matrix_basis.to_3x3().normalized()).to_euler();return o
C1=(-1.05,40.07); KR=[crate(C1[0]+a,C1[1]+b,z,pi/2+c) for a,b,z,c in((0,0,.01,.02),(-.03,.005,.455,-.015),(.01,0,.90,.012))]
crate(-1.72,40.12,.01,.1);crate(-1.70,39.4,.01,1.4)

bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get()
def front(x,z):
    best=-9
    for dx in(-.09,0,.09):
        for dz in(-.12,-.05,0,.05,.1):
            h=S.ray_cast(dg,Vector((x+dx,41.0,z+dz)),Vector((0,-1,0)),distance=1.2)
            if h[0]:best=max(best,h[1].y);print('  面',h[4].name,[round(v,3) for v in h[1]])
    return best
FACE=front(-1.05,1.13); print('木箱正面 y',FACE)
kit('K_单1',lambda:SF.make((-1.05,FACE+.003,1.275),pi,i=4,hero=not FAST,mount='nail',back=True,wind=dict(gust=[(0,.35),(9,.30),(11,.5)],dir=(-1,0,0),speed=9))); tick('第一张')
kit('K_单2',lambda:SF.make((-.30,39.70,1.50),pi-.10,i=1,mount='clip',px=300 if FAST else 1500,wind=dict(gust=[(0,.35),(13.4,.40),(13.9,1.2),(16,.8)],dir=(0,-1,0),speed=26)))
kit('K_单3',lambda:SF.make((-.88,39.02,1.40),pi+.16,i=10,mount='clip',px=300 if FAST else 1500,wind=dict(gust=[(0,.30),(13.4,.40),(13.9,1.2),(16,.8)],dir=(0,-1,0),speed=26))); tick('二三张')

PT=[];RV=[];RF=[]
def rope(y,z,X=7.4,step=.45,gap=.08,at=None):
    dz=rnd.uniform(-.16,.16);dy=rnd.uniform(-.25,.25);sag=rnd.uniform(.10,.26);p=lambda x:(x,y+dy*x/X,z+dz*x/X-sag*(1-(x/X)**2))
    SF._tube(RV,RF,[p(-X+2*X*i/36) for i in range(37)],.0030,6)
    x=-X+rnd.uniform(.2,.5)
    while x<X-.2:
        if rnd.random()>gap:a=p(x);PT.append((a[0],a[1],a[2]-.006,pi+rnd.gauss(0,.10)))
        x+=step*rnd.uniform(.72,1.35)
y=36.9
while y>10:rope(y,2.95+rnd.uniform(-.35,.40));y-=rnd.uniform(1.6,2.2)
while y>-60:rope(y,3.15+rnd.uniform(-.3,.35),6.6,.60);y-=rnd.uniform(4.2,5.8)

WP=lambda t,y,z,c:(-2.9+5.8*t,y,z+c*((t*2-1)**2))
def lowrope(y,xs,z):
    """render script"""
    c=.55;t0=(xs+2.9)/5.8;k=z-c*((t0*2-1)**2);f=lambda t:WP(t,y,k,c);SF._tube(RV,RF,[f(i/30) for i in range(31)],.0030,6)
    for x in(-2.1,-1.55,.32,.80,1.35,1.9):
        if abs(x-xs)>.45:a=f((x+2.9)/5.8);PT.append((a[0],a[1],a[2]-.006,pi+rnd.gauss(0,.12)))
lowrope(39.70,-.30,1.506);lowrope(39.02,-.88,1.406)
for o in D.collections['摊位'].objects:
    y0=o.location.y;s=1 if o.location.x>0 else -1
    if -30<y0<36:
        for k in range(4):PT.append(dict(p=(s*4.78,y0+rnd.uniform(-2,1.9),.92),rz=s*pi/2+(0 if s>0 else 0)+pi+rnd.uniform(-.2,.2),mount='clip',back=True))
mesh('晾单子的绳',RV,RF,mat('麻绳',(.33,.27,.18),.9,bump=.6,scale=200),smooth=True)
CROWD=kit('K_几百张',lambda:SF.many(PT,seed=3,res=48 if FAST else 512,wind=dict(gust=[(0,.22),(13.3,.25),(13.9,1.25),(14.8,.85),(16,.75),(17,.9)],dir=(0,-1,0),speed=26))); print('单子',len(PT)); tick('几百张')

if os.environ.get('BUILD'):
    for im in D.images:
        if im.source=='GENERATED' and im.is_dirty and not im.packed_file:im.pack()
    for p_,c_ in zip(KIT,('KIT_道具','KIT_单子')):
        kc=D.collections.new(c_)
        for n,os_ in _made:
            if ('单' in n or '几百' in n)==(c_=='KIT_单子'):
                for o in os_:kc.objects.link(o)
        D.libraries.write(p_,{kc},compress=True,fake_user=True); print('存好',p_,os.path.getsize(p_)//1024**2,'MB',len(kc.objects))
    tick('存盘')

PIT=ICE.matrix_basis@Vector(ICE['pit']); RDG=FISH.matrix_basis@Vector(FISH['ridge'])
TAG=(-1.72,42.31,1.115); P1=(-1.05,FACE,1.125); P2=(-.30,39.70,1.35); P3=(-.88,39.02,1.25)
P_=[(0,(.20,48.62,1.46)),(1.333,(.20,47.80,1.46)),(2.0,(.20,47.39,1.46)),(2.9,(-.30,46.35,1.62)),(3.7,(-.88,45.52,1.72)),(4.7,(-1.00,45.18,1.68)),(5.4,(-1.02,43.45,1.62)),(6.0,(-1.20,42.60,1.57)),(6.7,(-1.21,42.42,1.53)),(7.35,(-1.02,41.98,1.36)),(7.9,(-.84,41.55,1.30)),(8.5,(-.95,41.12,1.18)),(9.5,(-1.02,40.94,1.15)),(10.1,(-.42,40.78,1.33)),(10.7,(-.34,40.38,1.36)),(11.2,(-.45,40.08,1.36)),(11.8,(-.52,39.82,1.42)),(12.5,(-.15,39.45,2.05)),(13.2,(.08,39.15,3.0)),(14.0,(.16,38.95,3.75)),(15.1,(.18,38.75,4.05))]
L_=[(0,(.02,46,1.42)),(1.333,(-.25,44.4,1.30)),(2.0,(-.75,44.7,1.15)),(2.9,(-1.45,45.05,1.08)),(3.7,PIT),(4.7,PIT),(5.4,(-1.66,42.7,1.10)),(6.0,TAG),(6.7,(TAG[0]+.01,TAG[1]-.03,TAG[2]-.01)),(7.35,(-1.655,41.99,1.04)),(7.9,(-1.32,40.7,1.12)),(8.5,P1),(9.5,P1),(10.1,(-.42,39.75,1.34)),(10.7,P2),(11.2,(-.75,39.05,1.27)),(11.8,P3),(12.5,(-.40,33,2.0)),(13.2,(0,28,2.65)),(14.0,(0,24,2.75)),(15.1,(0,24,2.8))]
CAM=camera(P_,L_,lens=[(0,50),(1.333,45),(3.2,50),(4.7,55),(6.0,66),(6.7,70),(7.35,66),(8.5,58),(9.5,62),(10.7,52),(11.8,55),(12.6,44),(13.6,35),(15,34)],hand=.5,seed=4,roll=[(0,0),(3,-.03),(4.5,-.01),(6.5,.03),(8.5,0),(10.1,-.03),(11.2,.03),(12.5,0),(15,0)],clip=(.02,300))
FOC=[(1,(.1,47.96,1.45)),(sec(.7),(.1,47.96,1.45)),(sec(2.0),(-1.4,45.3,1.05)),(sec(3.4),PIT),(sec(5.0),PIT),(sec(5.8),TAG),(sec(6.8),TAG),(sec(7.15),(-1.655,42.0,1.04)),(sec(7.6),(-1.655,41.95,1.04)),(sec(8.3),P1),(sec(9.6),P1),(sec(10.3),P2),(sec(10.9),P2),(sec(11.4),P3),(sec(12.0),P3),(sec(13.2),(0,34,2.8)),(sec(15),(0,31,2.8))]
tick('相机')

def soft(n,loc,at,W,col,sx,sy=None):
    l=light(n,'AREA',loc,W,col,sx,at=at)
    if sy:l.data.shape='RECTANGLE';l.data.size_y=sy
    return l
COLD,WARM=(.76,.91,1.),(1.,.66,.34)
soft('KEY冰',(-2.75,45.55,1.62),PIT,20,COLD,.45,.10)
soft('KEY鱼',(-2.55,41.15,1.62),RDG,16,WARM,.30,.06); soft('KEY鱼冷边',(-2.45,43.6,1.9),(RDG.x,RDG.y,1.0),7,COLD,.4,.15)
soft('KEY单',(-2.05,40.95,1.72),P1,6.5,(1.,.80,.56),.22,.12)
soft('KEY背',(.45,38.45,2.1),(-.35,39.6,1.35),17,COLD,.35,.18); soft('KEY背暖',(-1.75,38.2,1.75),(-.85,39.0,1.25),9,WARM,.25,.15)
for i,(x,y,z,W,c) in enumerate(((-4.6,29.5,4.6,520,COLD),(4.8,23.5,4.4,480,WARM),(-3.0,16,4.8,700,COLD),(3.6,6,4.8,800,COLD),(-3,-8,4.8,1000,WARM),(2,-26,5,1300,COLD))):
    l=light(f'KEY透{i}','SPOT',(x,y,z),W,c,.12,at=(x*.25,y+9,2.6),angle=1.9)
for n,p,w,c in(('门外蓝',(-2.6,51.5,3.2),60,(.25,.42,1.)),('门外钠灯',(3.0,50.4,2.9),38,(1,.46,.13))):hide_at(soft(n,p,(0,47.9,1.4),w,c,.5),sec(2.6))
for o in snow((0,49.9,-.02),(6,3.4,3.4),900,1.0,(.25,-.3),(.002,.0045),19):hide_at(o,sec(1.6))
look.haze(.012,box=((-14.5,-95,.02),(14.5,47.5,7.4)),aniso=.6)
look.camera(CAM,focus=FOC,depth=.40,frames=(1,450)); tick('光和对焦')
T.narr('几百个人，都说只看见了鱼',sec(9.6),sec(12.2))
T.finish(CAM)
