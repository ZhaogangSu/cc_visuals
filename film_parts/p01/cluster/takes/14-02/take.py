"""render script"""
import bpy,os,sys,math,random
import numpy as np
from mathutils import Vector,Matrix,Euler
from mathutils.bvhtree import BVHTree
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.join(HERE,'..','..','lib'))
import s14 as Z,st139 as S,text3d as T,dress14 as DR,look,real14 as RL,ice19
O=bpy.data.objects;sc=bpy.context.scene;N=390;R=random.Random(1402)
c=S.begin(N,.35,50)
S.state(place=14,toyota='撞后',amber=False,yukon=True,foil='whole',rear=0,hearse=True,snow=True)
S.hide('育空_弹孔')

PD=[(1.38,10.6),(1.30,7.4),(1.26,5.4),(1.24,2.6),(1.16,1.72)];PJ=[(-1.42,10.5),(-1.36,8.7),(-.50,7.75),(.16,6.95),(.22,6.36)]

GR=RL.real_ground(detail=None,crumbs=0);gm=GR.data;_n=len(gm.vertices);co=np.zeros(_n*3,'f');gm.vertices.foreach_get('co',co);co=co.reshape(-1,3)
AX=(-2.05,2.15);AY=(-.2,9.6);GZ=.030
_q=(co[:,0]>AX[0]+.45)&(co[:,0]<AX[1]-.45)&(co[:,1]>AY[0]+.45)&(co[:,1]<AY[1]-.45);co[_q,2]=-.10;gm.vertices.foreach_set('co',co.ravel());gm.update()
def pathdist(X,Y,P):
    d=np.full(np.shape(X),9.)
    for (ax,ay),(bx,by) in zip(P,P[1:]):
        l=(bx-ax)**2+(by-ay)**2;t=np.clip(((X-ax)*(bx-ax)+(Y-ay)*(by-ay))/l,0,1);d=np.minimum(d,np.hypot(X-ax-t*(bx-ax),Y-ay-t*(by-ay)))
    return d
_raw0=ice19._raw
def _raw(x,y,G):
    h,s,i,d=_raw0(x,y,G);k=.86*(1-ice19._ss(.24,.46,np.minimum(pathdist(x,y,PD),pathdist(x,y,PJ))+.09*ice19._fbm(x*3,y*3,77,3)))
    f=.046+.006*ice19._fbm(x*1.3,y*1.3,71,2)+.0022*ice19._fbm(x*9,y*9,72,3)+.0009*ice19._fbm(x*48,y*48,73,2);return h*(1-k)+f*k,s*(1-k)+k,i*(1-k),d*(1-.85*k)
ice19._raw=_raw
G=ice19.ground(((AX[0]+AX[1])/2,(AY[0]+AY[1])/2),(AX[1]-AX[0],AY[1]-AY[0]),z=GZ,hot=(-.75,1.65,.9,8.2),fine=(.0085,.0095),seed=5,path=1.2,ruts=[(-.20,.05,.4,.95)],old=0,hide=False)
gz=G.z

SOLE=[1.,1.,'boot'];_tile0=ice19._tile
def _sole(u,v):
    k,wd,kd=SOLE;a=u/k/wd;t=v/k;w=.050+.004*np.clip(t/.1,-1,1)
    toe=(np.hypot((a-.004)/w,(t-.066)/.108)-1)*.047;b=np.maximum(np.abs(a)-.037,np.where(t<-.105,np.hypot(np.maximum(np.abs(a)-.012,0),t+.105)-.043,t+.010));e=np.minimum(toe,b)
    if kd=='boot':lug=(np.sin((t+.55*np.abs(a))*2*np.pi/.034)>-.15)&(np.abs(a)>.006)&~((t<-.045)&(t>-.068))
    else:lug=np.sin((t+.004*np.sin(a*2*np.pi/.028))*2*np.pi/.021)>0
    LUG[0]=np.where(e<-.005,lug,0.)*(1-ice19._ss(-.012,-.005,e));return e*k,lug&(e<-.005)
LUG=[0.];ice19._sole=_sole;_fin0=ice19._finish
def _finish(G,t,name,states,after,when):
    out=[]
    for Z_ in states:
        d=Z_-t['H'];out.append(t['H']+np.where(d>0,.0085*np.tanh(d*.42/.0085),d-(.0045 if SOLE[2]=='boot' else .0025)*LUG[0]*t['w']))
    return _fin0(G,t,name,out,after,when)
ice19._finish=_finish
def _tile(G,x0,x1,y0,y1,sub):
    x=(x0+x1)/2;y=y0+.30;hx,hy=(.20,.25) if SOLE[2]=='boot' else(.155,.178);return _tile0(G,x-hx,x+hx,y-hy,y+hy,sub)
ice19._tile=_tile

def walk(path,frames,stride,width,seed):
    r=random.Random(seed);P=[Vector(p) for p in path];sg=[(P[i],P[i+1],(P[i+1]-P[i]).length) for i in range(len(P)-1)];out=[]
    for i,f in enumerate(frames):
        d=i*stride
        for k,(a,b,l) in enumerate(sg):
            if d<=l or k==len(sg)-1:break
            d-=l
        d=min(d,l);t=(b-a).normalized();sd=1 if i%2 else -1;q=a+t*d+Vector((-t.y,t.x))*sd*width+Vector((r.uniform(-.02,.02),r.uniform(-.03,.03)))
        out.append((f,q.x,q.y,math.atan2(t.y,t.x)-math.pi/2+sd*-.13+r.uniform(-.07,.07),a+t*d,t))
    return out

DF=[60,80,100,119,138,157,176,195,232,252,272,291]
DOM=walk(PD,DF,.808,.115,5)
JF=[62+8*i for i in range(11)]
JOEY=walk(PJ,JF,.475,.075,8)
nj=len(JOEY)

for f,x,y,a in((156,-.20,6.44,-.3),):JOEY.append((f,x,y,math.pi+a,Vector((x,y)),Vector((0,-1))))
PUFF=[]
for f,x,y,a,m,t in DOM:PUFF.append((f,x,y,t,11,.011))
for f,x,y,a,m,t in JOEY:PUFF.append((f,x,y,t,5,.007))
SOLE[:]=[1.13,1.10,'boot'];ice19.footprints(G,[(f,x,y,-1 if i%2 else 1,a) for i,(f,x,y,a,m,t) in enumerate(DOM) if y<8.9],depth=1.22)
SOLE[:]=[.88,.92,'sneaker'];ice19.footprints(G,[(f,x,y,-1 if i%2 else 1,a) for i,(f,x,y,a,m,t) in enumerate(JOEY) if y<8.9 and x>-1.5],depth=.95)
ice19.grit(G,chunks=1200,salt=900,sand=900)

KEYS=[dict(f=1,pos=(.18,7.72,.145),look=(.34,8.9,.36),lens=50),
 dict(f=30,pos=(.42,7.02,.160),look=(.42,8.9,.66),lens=50),
 dict(f=62,pos=(.66,6.62,.18),look=(.30,8.3,.38),lens=50),
 dict(f=90,pos=(.64,6.62,.22),look=(-.10,7.6,.12),lens=50),
 dict(f=112,pos=(.62,6.58,.35),look=(-.16,7.36,.05),lens=50),
 dict(f=130,pos=(.76,6.26,.40),look=(.10,6.94,.05),lens=50),
 dict(f=141,pos=(.93,6.00,.38),look=(.19,6.43,.05),lens=50),
 dict(f=157,pos=(1.10,5.70,.38),look=(.80,6.50,.06),lens=50),
 dict(f=176,pos=(1.25,5.02,.40),look=(1.23,5.76,.05),lens=50),
 dict(f=196,pos=(1.29,4.21,.38),look=(1.23,4.96,.05),lens=50),
 dict(f=209,pos=(1.31,4.03,.22),look=(1.19,5.10,.21),lens=50),
 dict(f=219,pos=(1.32,3.94,.205),look=(1.19,5.00,.215),lens=50),
 dict(f=236,pos=(1.32,3.38,.36),look=(1.22,4.16,.05),lens=50),
 dict(f=252,pos=(1.34,2.60,.39),look=(1.22,3.34,.05),lens=50),
 dict(f=272,pos=(1.35,1.78,.40),look=(1.21,2.53,.05),lens=50),
 dict(f=291,pos=(1.33,.98,.42),look=(1.17,1.70,.05),lens=50),
 dict(f=314,pos=(1.32,.74,.80),look=(.80,1.92,.66),lens=54),
 dict(f=338,pos=(1.24,.76,1.30),look=(.55,1.80,1.38),lens=60),
 dict(f=362,pos=(1.17,.86,1.40),look=(.535,1.76,1.415),lens=66),
 dict(f=391,pos=(1.08,.98,1.42),look=(.53,1.75,1.42),lens=72)]

def lip(q,cp,sz):
    f,x,y=q[:3];d=(Vector(cp)-Vector((x,y,.08)));d.z=0;d.normalize();return (x+d.x*sz*.42,y+d.y*sz*.42,gz(x,y))
_cp=lambda f:S._hermite([(k['f'],k['pos']) for k in KEYS],f)
FOCUS=[(1,(.40,8.35,.45)),(52,(.40,8.35,.45)),(74,(.05,7.55,.08))];_l=FOCUS[-1][1]
for q,sz in sorted([(q,.265) for q in JOEY if q[2]<8.1 and 100<q[0]<=153]+[(q,.345) for q in DOM if q[0]>170],key=lambda a:a[0][0]):
    f=q[0];p=lip(q,_cp(f+6),sz)
    if f>FOCUS[-1][0]+2:FOCUS+=[(max(f-1,FOCUS[-1][0]+1),_l),(f+6,p)];_l=p
FOCUS=[k for k in FOCUS if k[0]<=300]+[(301,_l),(334,(.55,1.76,1.40)),(391,(.535,1.75,1.415))]
S.camera_path(c,KEYS,hand=.45,seed=2)

root,spot,lens=Z.torch((0,0,1),(0,0,0),0)
for o in root.children:
    if o.type=='MESH':o.hide_render=True
spot.data.spot_size=math.radians(21);spot.data.spot_blend=.45;spot.data.shadow_soft_size=.012
BP=[(f,(m.x-.24,m.y+.30,.98)) for f,x,y,a,m,t in DOM];BP=[(50,(1.24,10.75,1.2))]+BP+[(312,(1.24,1.72,1.30)),(334,(1.22,2.00,1.52)),(391,(1.20,2.03,1.55))]
AIM=[(50,(1.2,9.7,.1)),(64,(.9,8.2,.07)),(78,(-.2,7.7,.07)),(92,(.35,7.4,.07)),(106,(-.45,7.6,.07)),(119,(-.28,7.5,.06)),(129,(-.02,7.15,.06)),(138,(.18,6.72,.06)),(146,(.30,6.36,.06))]
for i,(f,x,y,a,m,t) in enumerate(DOM):
    if f>150 and f<290:
        sd=1 if i%2 else -1
        if f not in(157,232):AIM.append((f-6,(m.x+.20*sd,m.y-.16,.06)))
        AIM.append((f+3,(x,y-.03,.04)))
        if f!=195:AIM.append((f+9,(x*.6+m.x*.4,y-.06,.04)))
        else:AIM+=[(203,(x,y-.02,.04)),(211,(.80,4.7,.45)),(217,(1.75,4.6,.10)),(223,(1.95,4.3,.45)),(229,(1.45,4.1,.07))]
AIM+=[(284,(1.0,1.6,.12)),(297,(.66,1.5,.9)),(312,(.55,1.70,1.40)),(334,(.5,1.70,1.38)),(349,(.5,1.80,1.42)),(372,(.5,1.70,1.36)),(391,(.5,1.86,1.40))]
from mathutils import noise
def near(f):return min((abs(f-q[0]),q[0]) for q in DOM)[1]
for f in range(48,N+2):
    p=Vector(S._hermite(BP,f));a=Vector(S._hermite(AIM,f));w=1-min(1,max(0,(f-291)/20))
    k=math.exp(-((f-near(f)-1)/3.2)**2)*w
    n=lambda i,s:noise.noise((f/30*s,i*7.3,4.1))
    a+=Vector((n(1,1.1)*.10,n(2,1.0)*.10,n(3,1.2)*.08-.10*k))*(.35+.65*w);p+=Vector((n(4,.8)*.02,0,-.03*k))
    for t0 in(350,362):
        if 0<=f-t0<8:a+=Vector((0,.05,-.035))*math.exp(-(f-t0)/2.5)
    root.location=p;q=(a-p).to_track_quat('-Y','Z');root.rotation_mode='QUATERNION';root.rotation_quaternion=q
    if f>48 and q.dot(QP)<0:root.rotation_quaternion=-q
    QP=root.rotation_quaternion.copy();root.keyframe_insert('location',frame=f);root.keyframe_insert('rotation_quaternion',frame=f)
S.linear(root)
S.key(spot.data,'energy',[(48,0),(55,0),(56,420),(57,90),(59,900),(128,800),(146,330),(158,200),(290,190),(312,60),(334,30),(390,28)],'LINEAR')

LUMP=S.mat('散雪',(.78,.80,.84),.6,Subsurface_Weight=.4,Subsurface_Scale=.01)
def lumpmesh():
    import bmesh;b=bmesh.new();bmesh.ops.create_icosphere(b,subdivisions=2,radius=1);r=random.Random(3)
    for v in b.verts:v.co*=r.uniform(.72,1.2)
    m=bpy.data.meshes.new('雪块');b.to_mesh(m);b.free();m.materials.append(LUMP);return m
LM=lumpmesh()
def fall(f,p,v,r,gnd=None,name='雪块',me=None,drag=.0):
    o=O.new(name,me or LM);sc.collection.objects.link(o);p=Vector(p);v=Vector(v);o.scale=(0,0,0);o.keyframe_insert('scale',frame=f-1);o.scale=(r,r,r) if me else (r*R.uniform(.7,1.3),r*R.uniform(.7,1.3),r*R.uniform(.6,1));o.keyframe_insert('scale',frame=f)
    o.location=p;o.keyframe_insert('location',frame=f);o.rotation_euler=(1.5+R.uniform(-.2,.2),0,R.random()*6);t=0
    while t<70:
        v.z-=9.8/30;v*=(1-drag*.24);p=p+v/30
        t+=1;g=(gz(p.x,p.y) if gnd is None else gnd)
        if p.z<=g:p.z=g+r*.2;o.location=p;o.keyframe_insert('location',frame=f+t);break
        if t%2==0:o.location=p;o.keyframe_insert('location',frame=f+t)
    S.linear(o);return o
for f,x,y,t,n,r in PUFF:
    for _ in range(n):
        a=R.uniform(0,6.28);k=R.uniform(.25,.8)*(1.2 if n>6 else .8);fall(f+1,(x+math.cos(a)*.05,y+math.sin(a)*.12,gz(x,y)+.01),(math.cos(a)*k,math.sin(a)*k+t.y*.3,R.uniform(.5,1.25)*(1 if n>6 else .7)),r*R.uniform(.3,1))

for f,sd,n in((34,1,46),(50,-1,34)):
    for _ in range(n):
        fall(f+int(R.expovariate(.18)),(-.2+sd*R.uniform(.2,.98),8.44-R.uniform(0,.06),1.10+R.uniform(-.03,.05)),(R.uniform(-.1,.1),-R.uniform(.05,.35),0),R.uniform(.004,.016))
        x=-.2+sd*R.uniform(1.06,1.14);y=R.uniform(10.2,11.4);fall(f+R.randint(0,7),(x,y,R.uniform(1.1,1.9)),(sd*R.uniform(.05,.4),0,0),R.uniform(.008,.022),gnd=.06)

Yb=[o for o in O['育空_ROOT'].children if not o.name.startswith('育空_轮')]
def rock(ev):
    for f in range(18,125):
        z=a=0
        for f0,sd in ev:
            t=(f-f0)/30
            if t>=0:z-=.010*math.exp(-3.2*t)*math.sin(2*math.pi*1.9*t);a+=sd*.0085*math.exp(-3.*t)*math.sin(2*math.pi*1.6*t+.25)*min(1,t*12)
        for o in Yb:o.delta_location=(o.location.z*a,0,z-o.location.x*a);o.delta_rotation_euler=(0,a,0);o.keyframe_insert('delta_location',frame=f);o.keyframe_insert('delta_rotation_euler',frame=f)
rock(((22,-.6),(34,1),(38,.5),(50,-1)))

for _ in range(26):
    f=R.choice((166,167,168,203,204));fall(f+R.randint(0,3),(R.uniform(-.75,.35),5.90,R.uniform(.9,1.5)),(0,R.uniform(.02,.2),0),R.uniform(.004,.013))

W=O['前门玻璃_左'];bpy.context.view_layer.update();mw=W.matrix_world.copy();fr=O.new('窗霜',W.data.copy());sc.collection.objects.link(fr)
me=fr.data;bv=BVHTree.FromPolygons([mw@v.co for v in me.vertices],[tuple(p.vertices) for p in me.polygons])
def onglass(y,z):h=bv.ray_cast(Vector((2,y,z)),Vector((-1,0,0)));return h[0]
nm=Vector((.94,-.02,.34));P1=onglass(1.79,1.43)+nm*.004;P2=onglass(1.715,1.405)+nm*.004
for v in me.vertices:v.co=mw@v.co+nm*.004
m=bpy.data.materials.new('窗霜');me.materials.clear();me.materials.append(m);m.use_nodes=True;nt=m.node_tree;Nn=nt.nodes;L=nt.links;b=Nn['Principled BSDF'];out=Nn['Material Output']
b.inputs['Base Color'].default_value=(.80,.84,.90,1);b.inputs['Roughness'].default_value=.55
def mth(op,a,b_=None,clamp=False):
    n=Nn.new('ShaderNodeMath');n.operation=op;n.use_clamp=clamp
    for i,v in enumerate((a,b_)):
        if v is None:continue
        if isinstance(v,(int,float)):n.inputs[i].default_value=v
        else:L.new(v,n.inputs[i])
    return n.outputs[0]
def rng(v,a,b_):
    if a>b_:return mth('SUBTRACT',1,rng(v,b_,a))
    n=Nn.new('ShaderNodeMapRange');n.interpolation_type='SMOOTHSTEP';L.new(v,n.inputs[0]);n.inputs[1].default_value=a;n.inputs[2].default_value=b_;return n.outputs[0]
geo=Nn.new('ShaderNodeNewGeometry');pos=geo.outputs['Position']
def noi(s,d,di=0):
    n=Nn.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=s;n.inputs['Detail'].default_value=d;n.inputs['Distortion'].default_value=di;L.new(pos,n.inputs['Vector']);return n.outputs[0]
sep=Nn.new('ShaderNodeSeparateXYZ');L.new(pos,sep.inputs[0])
cry=rng(noi(85,8,2.2),.38,.60);big=noi(7,4,.6);edge=mth('MAXIMUM',rng(sep.outputs['Z'],1.36,1.20),rng(sep.outputs['Z'],1.50,1.64));cov=Nn.new('ShaderNodeValue');cov.outputs[0].default_value=.30
S.key(cov.outputs[0],'default_value',[(349,.30),(352,.22),(361,.21),(364,.12),(391,.10)],'LINEAR')
body=mth('ADD',mth('MULTIPLY',big,.75),mth('ADD',mth('MULTIPLY',edge,.42),cov.outputs[0]));den=mth('MULTIPLY',rng(body,.62,1.05),mth('ADD',mth('MULTIPLY',cry,.72),.28))
ring=None;hole=None
for i,(P,f,rr) in enumerate(((P1,350,.030),(P2,362,.026))):
    d=Nn.new('ShaderNodeVectorMath');d.operation='DISTANCE';L.new(pos,d.inputs[0]);d.inputs[1].default_value=P;dn=mth('ADD',d.outputs['Value'],mth('MULTIPLY',mth('SUBTRACT',noi(75,6,.8),.5),.030))
    r=Nn.new('ShaderNodeValue');S.key(r.outputs[0],'default_value',[(f-1,0),(f,rr*.5),(f+2,rr*1.08),(f+5,rr)],'LINEAR');g=Nn.new('ShaderNodeValue');S.key(g.outputs[0],'default_value',[(f-1,0),(f,1)],'LINEAR')
    q_=mth('SUBTRACT',dn,r.outputs[0]);ins=mth('MULTIPLY',rng(q_,.001,-.003),g.outputs[0]);rg=mth('MULTIPLY',rng(mth('ABSOLUTE',mth('SUBTRACT',q_,.0012)),.0026,.0004),mth('MULTIPLY',g.outputs[0],mth('ADD',mth('MULTIPLY',cry,.6),.15)))
    ring=rg if ring is None else mth('MAXIMUM',ring,rg);hole=ins if hole is None else mth('MAXIMUM',hole,ins)
al=mth('MAXIMUM',mth('MULTIPLY',den,mth('SUBTRACT',1,mth('MULTIPLY',hole,.93))),mth('MULTIPLY',ring,.7),clamp=True)
tr=Nn.new('ShaderNodeBsdfTransparent');mx=Nn.new('ShaderNodeMixShader');L.new(al,mx.inputs[0]);L.new(tr.outputs[0],mx.inputs[1]);L.new(b.outputs[0],mx.inputs[2]);L.new(mx.outputs[0],out.inputs[0])
bu=Nn.new('ShaderNodeBump');bu.inputs['Strength'].default_value=.6;bu.inputs['Distance'].default_value=.003;L.new(cry,bu.inputs['Height']);L.new(bu.outputs[0],b.inputs['Normal'])
for f,P,n in((350,P1,85),(362,P2,85)):
    for i in range(n):
        near=i<n*.45;y=P.y+(R.gauss(0,.022) if near else R.uniform(-.32,.32));z=P.z+(R.gauss(0,.022) if near else R.uniform(-.17,.17));h=onglass(y,z)
        if not h:continue
        fall(f+(0 if near else R.randint(0,5)),h+nm*.008,(R.uniform(.03,.32 if near else .12),R.uniform(-.12,.12),R.uniform(-.1,.25 if near else .02)),R.uniform(.0009,.0032),gnd=.9,drag=.35)

DR.frost('前门玻璃_左',[(1,.62),(349,.62),(353,.52),(361,.52),(366,.40),(390,.38)],frames=N)

DR.falling_snow(N,((-1.6,.6,0),(2.2,8.3,1.9)),520,avoid='hearse',size=.0045)
DR.breath((.10,8.62,.24),N,dir=(-.1,-1,.10),size=.07,length=1.0,density=.12,seed=3)
DR.breath((-.62,8.7,.22),N,dir=(.2,-1,.12),size=.07,length=.9,density=.12,seed=5)
DR.breath((1.12,2.02,1.62),N,start=318,dir=(-.8,-.25,-.1),size=.035,length=.5,life=34,n=5,density=.16,level=lambda f:1. if (f%44)<16 else 0.,seed=7)

_t=next(m for m in bpy.data.materials if '白汽' in m.name and m.name!='育空_白汽')
for n in _t.node_tree.nodes:
    if n.type=='TEX_NOISE' and n.inputs['Scale'].default_value<3:n.inputs['Scale'].default_value=2.4;n.inputs['Distortion'].default_value=2.6;n.inputs['Detail'].default_value=8
    if n.type=='MAP_RANGE' and abs(n.inputs[1].default_value-.36)<.001:n.inputs[1].default_value=.47;n.inputs[2].default_value=.80
S.hide('育空_白汽')

_n=bpy.data.materials.new('无');_n.use_nodes=True;_q=_n.node_tree;_q.nodes.clear();_q.links.new(_q.nodes.new('ShaderNodeBsdfTransparent').outputs[0],_q.nodes.new('ShaderNodeOutputMaterial').inputs[0])
_b=O['育空_车身'].data.materials;_b[_b.find('育空_GMC红')]=_n
_p=O['育空_牌照前'].data.materials;_d=S.mat('牌照_糊雪',(.03,.03,.032),.7)
for i in range(len(_p)):_p[i]=_d
WARM=(1.,.80,.56)
for o in O:
    if o.name.startswith('灯_育空_近光'):
        S.key(o.data,'energy',[(f,e*(.2 if o.name.endswith('R') else 1)) for f,e in((1,1100),(60,800),(90,800),(130,1100),(160,1800),(180,3600),(200,6000),(236,9500),(275,17000),(300,19000),(391,19000))],'LINEAR')
    if o.name.startswith('灯_育空_近光'):o.data.shadow_soft_size=.045;o.data.color=WARM
for k in('育空_大灯','育空_日行灯'):
    for n in bpy.data.materials[k].node_tree.nodes:
        if n.type=='BSDF_PRINCIPLED':n.inputs['Emission Color'].default_value=(*WARM,1)
spot.data.color=(.90,.95,1.)
O['灯_路灯0'].data.color=(1.,.42,.10);O['灯_路灯0'].data.energy*=8
for n,e in(('灯_路灯3',.7),('灯_路灯4',1.),('灯_路灯5',1.)):
    if n in O:O[n].data.color=(1.,.40,.09);O[n].data.energy*=e/.035
W_=sc.world.node_tree.nodes.get('Background') if sc.world and sc.world.node_tree else None
if W_:W_.inputs[1].default_value*=.15
look.wear(1.0);look.haze(.0035,box=((-2.6,-1.5,0),(3.2,8.5,2.6)))
look.lowkey(key=['灯_育空_近光','TORCH'],fill=.035)
look.camera(c,focus=FOCUS,depth=.13,frames=(1,N))
sc.frame_set(1)
T.finish(c)
