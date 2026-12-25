"""render script"""
import sys,os;sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../lib'))
from kit21 import *
import numpy as np
from mathutils import Matrix
import text3d as T,dress_cem21 as DC,look,p21_mints as PM,footprints as FP,random
N=600;setup(N,.32);SWAP=106;Q=np.random.default_rng(2108);ss=DC._ss
D.objects['升降架_控制']['降']=1.0;D.objects['升降架_控制'].keyframe_insert('["降"]',frame=1)
hide('灌木_177','灌木_184','墓碑_3500')

look.lowkey(key=['太阳'],fill=.1)
wn=D.worlds[0].node_tree if S.world is None else S.world.node_tree;bg=next(n for n in wn.nodes if n.type=='BACKGROUND');lp=wn.nodes.new('ShaderNodeLightPath');mr=wn.nodes.new('ShaderNodeMapRange')
mr.inputs[3].default_value=.36;mr.inputs[4].default_value=.72;wn.links.new(lp.outputs['Is Camera Ray'],mr.inputs[0]);wn.links.new(mr.outputs[0],bg.inputs['Strength'])
if bg.inputs['Color'].links:
    hs=wn.nodes.new('ShaderNodeHueSaturation');l_=bg.inputs['Color'].links[0].from_socket;wn.links.new(l_,hs.inputs['Color']);wn.links.new(hs.outputs[0],bg.inputs['Color'])
    for f,v in((1,1.),(222,1.),(262,.62),(520,.62),(570,.85)):hs.inputs['Saturation'].default_value=v;hs.inputs['Saturation'].keyframe_insert('default_value',frame=f)

SUN=DC._sun();hz=Vector((SUN.x,SUN.y,0)).normalized();sd=Vector((-hz.y,hz.x,0));H=26.
q=np.linspace(-140,140,281);edge=.55*np.sin(q*.31)+.35*np.sin(q*.83+1)+.16*np.sin(q*2.3)
V=[tuple(sd*a+hz*b) for a,b in zip(q,edge)]+[tuple(sd*a-hz*160) for a in q];cl=DC._ob('云影',V,np.array([(i,i+1,i+282,i+281) for i in range(280)]),[],smooth=False)
for k in('camera','diffuse','glossy','transmission','volume_scatter'):setattr(cl,'visible_'+k,False)
for f in range(1,N+1):
    c=lerp([(1,1.15),(218,.95),(246,-.6),(335,-15.),(400,-34),(500,-75),(600,-125)],f);cl.location=hz*c-SUN*(H/-SUN.z);cl.keyframe_insert('location',frame=f)

h2=4.;ta,aa=np.meshgrid(np.arange(-12.4,-.85,.04),np.arange(-6.4,4.,.04));lit=np.zeros(ta.shape,bool)
for c0,w0,k in((.04,.33,1),(-1.10,.44,2),(-1.95,.13,3),(-3.0,.24,4),(-4.6,.30,5),(.85,.15,6),(1.9,.26,7),(3.2,.2,8)):lit|=abs(aa-c0-.05*np.sin(ta*1.1+k*2.1))<w0*(1+.28*np.sin(ta*.9+k*1.7)+.12*np.sin(ta*3.1+k))
for t0,sl,w0 in((-2.05,.35,.05),(-3.35,-.25,.09),(-5.0,.5,.04),(-5.55,.22,.10),(-8.3,-.3,.12),(-9.6,.4,.06)):lit&=~(abs(ta-t0-sl*aa)<w0)
ii,jj=np.nonzero(~lit[:-1,:-1]);nc=ta.shape[1];F_=np.c_[ii*nc+jj,ii*nc+jj+1,(ii+1)*nc+jj+1,(ii+1)*nc+jj]
up=-SUN*(h2/-SUN.z);V=[tuple(hz*t+sd*a+up) for t,a in zip(ta.ravel(),aa.ravel())];lane=DC._ob('光条',V,F_,[],smooth=False)
for k in('camera','diffuse','glossy','transmission','volume_scatter'):setattr(lane,'visible_'+k,False)

src=D.objects['橡树_主'];tr=D.objects.new('树_路南',src.data);S.collection.objects.link(tr);tr.location=(-21.6,-22.35,DC.snow_z(-21.6,-22.35)-.15);tr.rotation_euler=(0,0,2.1);tr.scale=(1.05,)*3

HE=[(-.98,-1.02,70),(-1.36,-2.1),(-1.95,-3.4),(-2.42,-4.5),(-2.76,-5.6),(-2.92,-6.50,-98),(-2.98,-7.9),(-2.86,-9.5),(-3.2,-10.55),(-4.5,-11.0),(-6.6,-11.10),(-9.3,-11.0),(-12.4,-10.8),(-15.4,-10.6)]
SHE=[(-.52,-.92,82),(-.86,-2.0),(-1.42,-3.4),(-1.88,-4.5),(-2.26,-5.6),(-2.50,-6.47,-116),(-2.40,-7.9),(-2.22,-9.5),(-1.85,-10.5),(-.7,-10.90),(.9,-11.0),(2.6,-10.9)]
rows=DC.footprints(HE,SHE,clean=.62,depth=(),crumbs=False,erase=(-9.6,-1.62,-11.4,-1.1))
def prints():
    """render script"""
    mesh=[o for o in D.objects if o.name in('雪地','雪地_脚印','雪地_真')];FP._groundfn=lambda g:lambda x,y:DC.snow_z(x.ravel(),y.ravel()).reshape(x.shape)
    old=FP._Strip._sink
    def sink(s_,g,sn,w):
        B=s_.B
        for o in mesh:s_.B=B-.02*w;old(s_,o,sn,w)
        s_.B=B-sn*w+.0015*w
    FP._Strip._sink=sink;mat=D.materials['雪地'];allst=[];WHO=[]
    for path,st,wd,shoe,size,dep,drag,sd in((HE,.74,.19,'dress',43,.046,.35,1),(SHE,.60,.15,'heel',38,.034,.30,2)):
        rd=random.Random(f'fp{sd}');L=FP.eu(size,shoe);G=[]
        for x,y,a,side,stand in FP._plan(path,st,wd,.35,rd,'left'):G.append((x,y,a,side,float(np.clip((.90 if stand else .74)+rd.gauss(0,.10),.45,1.)),0. if stand else L*rd.uniform(0,.5)*(rd.random()<.5)*(.4+drag),rd.random(),shoe,L,dep))
        WHO.append(G);allst+=G
    he,she=WHO;grp=[[he[i:i+5],[]] for i in range(0,len(he),5)];rest=[]
    for q in she:
        d,k=min((math.hypot(q[0]-h[0],q[1]-h[1]),k) for k,g in enumerate(grp) for h in g[0])
        (grp[k][1] if d<1.0 else rest).append(q)

    P=[[q[:2] for q in g[0]]+([he[k*5+5][:2]] if k*5+5<len(he) else [])+[q[:2] for q in g[1][::-1]] for k,g in enumerate(grp)]
    run=[]
    for q in rest:
        if run and math.hypot(q[0]-run[-1][0],q[1]-run[-1][1])>1.1 or len(run)>5:P.append([a[:2] for a in run]);run=run[-1:] if len(run)>5 else []
        run.append(q)
    if len(run)>1:P.append([a[:2] for a in run])
    clod=FP._clods((.80,.835,.88),.10,(.05,.05));out=[]
    for k,pts in enumerate(P):
        c=np.array(pts).mean(0);near=.0027 if -8.2<c[1]<-.6 and c[0]>-3.6 else .006
        F=FP._Strip(None,pts,.27,.075,.10,near,7,sink=True);n=0;rg=np.random.default_rng(70+k)
        for x,y,a,side,w,dr,cl,shoe,L,dep in allst:
            l=F.loc((x,y));m=L/2+.075+dr
            if not(F.xs[0]+m<l[0]<F.xs[-1]-m and F.ys[0]+m<l[1]<F.ys[-1]-m):continue
            FP._stamp(F,l[0],l[1],a-F.ang,side,shoe,L,dep,w,dr,cl,F.win(l[0]-m,l[0]+m,l[1]-m,l[1]+m));n+=1
        o,_=FP._mesh('鞋印_%d'%k,F,F.T,FP._keep(F.T),mat,FP._normals(F,F.B+F.T),True);out.append(o);FP._bits(F,'鞋印_碎雪_%d'%k,F.W,n*300,clod,rg,.0066)
        print('@@鞋印',k,n,'步 格%.1f毫米'%(F.near*1000),len(o.data.vertices))
    FP._Strip._sink=old;return allst

roll=PM.roll_on_stone(rot=-.26)
q=Matrix.Translation((0,0,PM.R0))@Matrix.Rotation(math.radians(18),4,'X')@Matrix.Translation((0,0,-PM.R0))
for o in roll.children:
    if not any(k in o.name for k in('雪窝','雪粒','冰粒','散雪','石上')):o.matrix_basis=q@o.matrix_basis
PM.tail_flutter(SWAP-4,N,roll)

sw=D.objects['碑顶雪_拂开'];sv=np.empty(len(sw.data.vertices)*3,np.float32);sw.data.vertices.foreach_get('co',sv);sv=sv.reshape(-1,3);bv=np.empty(len(D.objects['主碑_碑身'].data.vertices)*3,np.float32);D.objects['主碑_碑身'].data.vertices.foreach_get('co',bv);bv=bv.reshape(-1,3)
from mathutils.bvhtree import BVHTree
TB=[BVHTree.FromPolygons([v.co for v in o.data.vertices],[tuple(q.vertices) for q in o.data.polygons]) for o in(sw,D.objects['主碑_碑身'])]
def topz(P):
    r=[]
    for x,y in P:
        h=-9
        for o in TB:
            a=o.ray_cast(Vector((x,y,2)),Vector((0,0,-1)))
            if a[0]:h=max(h,a[0].z)
        r.append(h)
    return np.array(r)
P=[]
for k in range(5):
    n=190;u=Q.random(n)**1.25;x=.115+.50*u;y=-.092+.044*k+.020*np.sin(u*2.6+.4)+Q.normal(0,.0028+.004*u,n);P.append(np.c_[x,y][Q.random(n)<(1.05-u)*(.7+.3*np.sin(u*31+k*2))])
n=900;P.append(np.c_[.075+np.abs(Q.normal(0,.045,n)),Q.uniform(-.118,.118,n)]);P.append(np.c_[Q.uniform(.12,.68,120),Q.uniform(-.115,.115,120)]);P=np.concatenate(P);P=P[(abs(P[:,1])<.119)&(P[:,0]<.69)];P=P[np.hypot(P[:,0]-.34,P[:,1])>.072]
R_=.00035+.0021*Q.random(len(P))**3.4;g1=DC._grains('碑顶_雪碴',np.c_[P,topz(P)+R_*.2],R_,Q)

def swap(o,a,b):o.hide_viewport=False;DC._hide(o,((1,a),(SWAP,b)))
swap(D.objects['碑顶雪_完整'],False,True);swap(sw,True,False);swap(g1,True,False);PM.show(roll,[(1,False),(SWAP,True)])

CX=roll.location+Vector((.012,.004,.0105));cx=tuple(CX)
POS=[(1,(.66,-1.00,1.27)),(28,(1.03,-.70,1.24)),(55,(1.27,-.16,1.20)),(82,(1.11,.44,1.12)),(98,(.84,.55,1.05)),(106,(.74,.50,.90)),(114,(.67,.44,1.045)),(136,(.60,.335,1.092)),(220,(.505,.250,1.060)),
  (244,(.30,.265,1.17)),(262,(.10,.13,1.22)),(284,(-.28,-.30,1.16)),(312,(-.72,-1.30,.92)),(350,(-1.42,-2.85,.72)),(396,(-2.28,-4.72,.70)),(420,(-2.40,-5.20,.78)),(472,(-2.40,-5.44,.84)),(512,(-2.02,-6.5,1.65)),(556,(.1,-8.2,3.2)),(600,(2.2,-9.0,4.1))]
AIM=[(1,(.0,0,1.04)),(28,(.08,0,1.045)),(55,(.09,.0,1.03)),(82,(.21,.03,.98)),(98,(.32,.08,.93)),(106,(.34,.12,.752)),(114,(.34,.05,.93)),(136,cx),(218,cx),
  (240,(-.25,-.85,.80)),(258,(-1.25,-2.4,.12)),(276,(-1.05,-1.95,.05)),(290,(-1.08,-1.85,.05)),(312,(-1.42,-2.95,.05)),(345,(-2.05,-4.7,.05)),(385,(-2.62,-6.35,.05)),(415,(-2.71,-6.46,.05)),(474,(-2.72,-6.52,.05)),(500,(-3.3,-8.3,.05)),(528,(-6.2,-10.4,.35)),(560,(-11.5,-9.8,1.3)),(600,(-18,-6.7,2.6))]
LENS=[(1,50),(66,50),(97,46),(115,52),(138,80),(220,86),(250,43),(290,40),(354,45),(402,50),(482,52),(520,42),(556,38),(600,42)]
def smooth(K,s=5):
    """render script"""
    w=np.exp(-.5*(np.arange(-3*s,3*s+1)/s)**2);w/=w.sum();A=np.array([np.atleast_1d(np.array(lerp(K,f)[:] if hasattr(lerp(K,f),'__len__') else lerp(K,f),float)) for f in range(1,N+1)]);A=np.pad(A,((3*s,3*s),(0,0)),mode='reflect',reflect_type='odd');A=np.stack([np.convolve(A[:,i],w,'valid') for i in range(A.shape[1])],-1)
    return [(f+1,tuple(map(float,a)) if len(a)>1 else float(a[0])) for f,a in enumerate(A)]
POS,AIM,LENS=smooth(POS),smooth(AIM),smooth(LENS)
FOC=[]
for f in range(1,N+1):
    p=Vector(POS[f-1][1]);d=(Vector(AIM[f-1][1])-p).length;e=(Vector((p.x-.12,-.13,.99))-p).length;b=(Vector((-.75,-1.0,.0))-p).length
    FOC.append((f,lerp([(1,0),(224,0),(236,1),(258,1),(274,2),(286,2),(306,3),(600,3)],f)))
    k=FOC[-1][1];q=(d,e,b,d);i=min(2,int(k));FOC[-1]=(f,q[i]*(1-(k-i))+q[i+1]*(k-i))
cam=camera(N,POS,AIM,focus=FOC,lens=LENS,fstop=5.6,shake=.45,seed=8)
DEP=[(1,.22),(66,.25),(106,.5),(142,.026),(222,.022),(244,.16),(262,.30),(354,.45),(402,.40),(482,.40),(520,.9),(600,2.)]
for f in range(1,N+1,3):
    z=FOC[f-1][1];cam.data.dof.aperture_fstop=max(1.8,min(22,lerp(DEP,f)*lerp(LENS,f)**2/(50*z)));cam.data.dof.keyframe_insert('aperture_fstop',frame=f)

ac=DC._Acc();path=np.array([q[:2] for w in rows for q in w])
for k in range(420):
    c=path[Q.integers(len(path))]+Q.normal(0,.75,2);L_=.008+.055*Q.random()**2.5;a=Q.uniform(0,6.28);n=6;s_=np.linspace(-.5,.5,n);bend=Q.normal(0,.12);p=np.stack([c[0]+L_*(s_*math.cos(a)-bend*s_**2*math.sin(a)),c[1]+L_*(s_*math.sin(a)+bend*s_**2*math.cos(a))],-1);z=DC.snow_z(p[:,0],p[:,1])
    r0=.0004+.018*L_*Q.uniform(.6,1.2);V,F=DC._tube(np.c_[p,np.maximum(z,z.mean())+r0*.4+Q.normal(0,.0008,n)],np.linspace(r0,r0*.5,n),6);ac.add(V,F,0,Q.random())
ac.ob('碎枝_雪上',[DC._tinted('碎枝',[(0,(.030,.021,.015)),(1,(.13,.09,.06))],.8)])
DC.real_snow(area=(-4.6,1.2,-9.5,1.6))
for n in('雪地','雪'):
    b=D.materials[n].node_tree.nodes['Principled BSDF'].inputs;b['Subsurface Radius'].default_value=(.85,.93,1.);b['Subsurface Scale'].default_value=.004
steps=prints()
DC.graveside(leaves=((-.95,-3.95),(-1.55,-2.55),(-1.52,.32),(-2.35,-3.05),(-2.05,-5.1),(-3.35,-5.7),(-2.35,-6.75),(-3.2,-7.6),(-2.1,-8.6),(-3.6,-9.9),(-5.2,-10.4)))
DC.snow_sparkle(near=[(-2.7,-6.3),(-2.3,-4.6),(-1.9,-2.2)]);DC.blowing_snow(cam,1.2)
look.wear(.6,bevel=None,only=[m.name for m in D.materials if not m.library and not any(k in m.name for k in('锡纸','糖','大漆','冰','融水','金'))])
look.haze(.0007,box=((-1450,-700,-8),(60,800,60)))

tmp=D.scenes.new('量字')
with C.temp_override(scene=tmp,view_layer=tmp.view_layers[0]):
    for who,t,en in(('Rosalie','他跟我说，只见过你一面。们那次聊了些什么？','He told me he only met you once. What did you two talk about?'),('他','洋基队。基本上都是他在说。','The Yankees. He did most of the talking.')):
        for tx,k in((t,'font'),(en,'latin')):
            for ch in tx:T._advance(ch,T._font_for(ch,T.CAST[who][k]))
D.scenes.remove(tmp)
T.speak('Rosalie','他跟我说，他只见过你一面。',en='He told me he only met you once.',start=215,dur=80)
T.speak('Rosalie','你们那次聊了些什么？',en='What did you two talk about?',start=300,dur=70)
T.speak('他','洋基队。',en='The Yankees.',start=385,dur=46)
T.speak('他','基本上都是他在说。',en='He did most of the talking.',start=440,dur=70)
T.finish(cam)
