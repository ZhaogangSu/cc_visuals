
import sys,os;R=os.path.abspath(__file__).split('/cluster/')[0];[sys.path.insert(0,R+'/cluster/'+k) for k in('parts','lib','takes')];import lib10,trap10,look as look_lib,road,carskin,street;from lib10 import *;from lib10 import _ip
from functools import partial;import numpy as np
begin(660,.8);R0=random.Random(1005)
L,A,B,VAN=cars(van=False);carskin.apply(van=False)
L['门_前右']=62.;L['刹车灯']=0.;L['近光']=.05;L.update_tag();slide_door('B',[(1,1),(2,1)])
HOLES=[(-1.5,5.0,.80,2.5),(-.2,-.05,3.1,.95),(2.6,12.,1.4,3.)]
LANE=[[(-2.6,5.0),(-3.4,5.9),*trap10.PATH[1:5],(-1.9,1.45)],[(.55,5.4),(.9,4.2),(1.3,2.7),(1.25,1.2)]]
road.apply_street();fresh_snow(-7.4,5.2,-3.4,13.5,cover=.86,holes=HOLES,clean=LANE)
lib10.step=trap10.step=partial(road.step,kind='运动鞋');trap10.guards()
def snow_z(x,y):
    p=road._patch(x,y);i=min(p.nx,max(0,int((x-p.x0)/p.c+.5)));j=min(p.ny,max(0,int((y-p.y0)/p.c+.5)));return float(p.F['Z'][j,i]+p.F['T'][j,i])
def show(o,f0,f1=None):
    for g,h in((1,True),(f0,False),*(((f1,True),) if f1 else ())):
        o.hide_render=o.hide_viewport=h;o.keyframe_insert('hide_render',frame=g);o.keyframe_insert('hide_viewport',frame=g)
def foot(x,y,h,f,left=True,drag=0.,kind='皮鞋',depth=.95):
    """render script"""
    road.step(x,y,h,f,left,scale=1.08,drag=drag,kind=kind,depth=depth);q=np.array([(R0.uniform(0,6.283),R0.uniform(.06,.21),R0.random(),R0.uniform(.0016,.0060)) for _ in range(46)]);z=snow_z(x,y)
    p=road.clods('溅雪',q[:,1]*np.cos(q[:,0]),q[:,1]*np.sin(q[:,0]),q[:,2]*.055*np.maximum(.1,1.2-q[:,1]*4.5),q[:,3],f);p.location=(x,y,z)
    for g,s,dz in((f,.25,0),(f+3,.9,.035),(f+6,1.15,.026),(f+12,1.35,-.02)):
        p.scale=(s,s,s*1.2);p.location.z=z+dz;p.keyframe_insert('scale',frame=g);p.keyframe_insert('location',frame=g)
    show(p,f,f+12)
def stroll(path,frames,first_left=True,limp=False):
    """render script"""
    P=[V((*p,0)) for p in path];Ls=[(P[i+1]-P[i]).length for i in range(len(P)-1)];tot=sum(Ls);n=len(frames)-1;left=first_left
    for k,f in enumerate(frames):
        d=tot*k/n;i=0
        while i<len(Ls)-1 and d>Ls[i]:d-=Ls[i];i+=1
        t=(P[i+1]-P[i]).normalized();q=P[i]+t*d+V((-t.y,t.x,0))*(.10 if left else -.10);h=math.atan2(t.x,-t.y)
        foot(q.x,q.y,h+(.12 if left else -.12),f,left,.26 if limp and not left else 0);left=not left

HX,HY=-3.42,5.90;HF=[(HX+.02,HY-.13,rad(-82),40,True),(HX-.03,HY+.13,rad(-98),56,False)]
foot(-2.93,5.22,rad(-70),10,True);foot(-3.08,5.62,rad(-58),24,False)
for a in HF:foot(*a)

def inside(x,y,k=1.):
    for px,py,h,f,l in HF:
        dx,dy=x-px,y-py;a=(dx*math.cos(h)+dy*math.sin(h))/1.3;b=(-dx*math.sin(h)+dy*math.cos(h))/1.18
        if abs(a)<.050*k and abs(b)<.150*k:return True
    return False
def settle(n=5200,f0=72,f1=272):
    Q=[]
    while len(Q)<n:
        px,py,h,_,l=HF[R0.randrange(2)];e=R0.uniform(0,6.283);t=len(Q)/n;out=abs(R0.gauss(0,.045+.075*t));a,b=(.052+out)*math.cos(e),(.150+out)*math.sin(e);x,y=px+a*math.cos(h)-b*math.sin(h),py+a*math.sin(h)+b*math.cos(h)
        if inside(x,y,.98):continue
        Q.append((x,y,snow_z(x,y)+.002+(.004+.022*t*math.exp(-(out/.06)**2))*R0.random()**.5,.0018+.0062*R0.random()**2))
    q=np.array(Q);o=road.clods('落在脚边的雪',q[:,0],q[:,1],q[:,2],q[:,3],77);m=o.modifiers.new('落','BUILD');m.frame_start=f0;m.frame_duration=f1-f0;m.use_random_order=False
settle()

foot(-4.52,5.70,1.5,284,True,kind='运动鞋',depth=.8);foot(-4.55,5.44,1.62,293,False,kind='运动鞋',depth=.8)

stroll([(-3.45,5.82),*trap10.PATH[1:5]],[275,289,302,315,327,339,351,362],True)
stroll([(1.35,2.7),(1.2,3.7),(1.02,4.75)],[372,386,400],True)
stroll([(.55,4.72),(.85,3.9),(1.10,2.5),(1.02,1.42)],[420,438,449,467,478,496,507],True,limp=True)
stroll([(1.22,4.3),(1.52,3.1),(1.50,1.95)],[488,502,516,530],False);foot(1.36,1.86,.1,541,False);foot(1.30,1.42,0,582,True)

prop(L,'车身侧倾',[(1,.9),(14,.9),(24,-.25),(34,.05),(44,0),(416,0),(422,.5),(434,-1.2),(446,.25),(458,0)]);ease(L)
prop(L,'门_前左',[(1,0),(394,0),(418,62)])
energy('L_INT_DOME',[(1,6.)])
z=CARZ;move(A,[(1,(-.2,-.05,z)),(506,(-.2,-.05,z)),(513,(-.2,-.045,z-.06)),(521,(-.2,-.05,z-.024)),(530,(-.2,-.05,z-.034)),(582,(-.2,-.05,z-.034)),(589,(-.2,-.045,z-.082)),(595,(-.2,-.05,z-.055)),(601,(-.2,-.05,z-.064)),(660,(-.2,-.05,z-.062))])
slide_door('A',[(1,1),(612,1),(626,.80),(654,.02),(658,0)]);energy('SPR_A_LAMP',[(1,45),(594,45),(597,12),(600,24),(606,0)]);energy('SPR_B_LAMP',[(1,5)]);D.objects['车灯反光'].data.energy=4.
bm=D.objects['货厢灯泡'].data.materials[0].copy();D.objects['货厢灯泡'].material_slots[0].link='OBJECT';D.objects['货厢灯泡'].material_slots[0].material=bm
for n in bm.node_tree.nodes:
    s=n.inputs.get('Emission Strength') or (n.inputs.get('Strength') if n.type=='EMISSION' else None)
    if s:
        e=s.default_value
        for f,v in((1,e),(594,e),(597,e*.27),(600,e*.53),(606,0)):s.default_value=v;s.keyframe_insert('default_value',frame=f)

look=[(1,(-3.12,5.45,.09)),(58,(-3.42,5.85,.12)),(84,(-3.45,5.85,.13)),(200,(-3.52,5.6,.52)),(262,(-3.56,5.55,.51)),(296,(-3.74,4.75,.16)),(320,(-3.52,3.6,.17)),(340,(-3.05,2.4,.24)),(366,(-1.7,2.8,.62)),(402,(.50,4.4,.70)),(462,(.62,4.1,.55)),(516,(.98,3.2,.36)),(574,(1.0,1.9,.62)),(660,(.42,1.2,1.0))]
lens=[(1,620),(58,600),(84,585),(200,300),(262,292),(296,440),(320,450),(340,420),(366,350),(402,408),(462,390),(516,350),(574,285),(660,214)]
def soft(K,sg=8.):
    """render script"""
    A=np.array([np.atleast_1d(_ip(K,f)) for f in range(1,661)],float);n=int(sg*3);w=np.exp(-.5*(np.arange(-n,n+1)/sg)**2);w/=w.sum();P=np.pad(A,((n,n),(0,0)),mode='edge');B=np.stack([np.convolve(P[:,i],w,'valid') for i in range(A.shape[1])],1)
    return [(f+1,tuple(map(float,b)) if len(b)>1 else float(b[0])) for f,b in enumerate(B)]
look,lens=soft(look),soft(lens)
c=cam([(1,(-7.3,31,2.95)),(330,(-7.22,30.8,2.98)),(660,(-7.3,30.5,2.92))],look,lens,shake=.13,fstop=5.6,seed=5);c.data.dof.aperture_ratio=1.33
for f,v in((1,5.6),(362,5.6),(398,3.2),(545,3.2),(600,5.)):c.data.dof.aperture_fstop=v;c.data.dof.keyframe_insert('aperture_fstop',frame=f)
look_lib.wear(.6,skip=('玻璃','雪','脚印'));street.night(key='truck')

KEY=[(1,1.),(594,1.),(597,.27),(600,.53),(606,0.)]
k1=light('主光_厢灯漏光','AREA',(-4.75,1.02,2.15),1,(1,.76,.50),.5,(-3.6,5.7,0));k1.data.shape='RECTANGLE';k1.data.size=.5;k1.data.size_y=.35;k1.data.spread=rad(120)
k2=light('主光_门洞','AREA',(.55,.98,2.2),1,(1,.76,.50),.6,(1.0,4.2,0));k2.data.shape='RECTANGLE';k2.data.size=1.2;k2.data.size_y=.4;k2.data.spread=rad(130)
energy(k1,[(f,15*v) for f,v in KEY]);energy(k2,[(f,13*v) for f,v in KEY])
D.objects['SPR_A_LAMP'].data.color=(1,.76,.50);[setattr(o,'visible_camera',False) for o in D.objects if o.type=='LIGHT' and o.name.startswith('L_')]

S.frame_set(440);CM=c.matrix_world.to_euler();fp=D.objects['FLIP_PHONE'];ph=fp.copy();ph.name='递出来的手机';ph.parent=None;ph.matrix_parent_inverse.identity();col().objects.link(ph)
bb=[V(q) for q in fp.bound_box];ce=sum(bb,V())/8
BK=mat('手机黑壳',(.012,.012,.014),.24);BK.node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value=.6;SC=mat('手机黑屏',(.004,.004,.005),.06);fp.data=fp.data.copy();ph.data=fp.data
for k,q in enumerate(fp.data.materials):
    if q and 'chrome' not in q.name:fp.data.materials[k]=SC if 'out' in q.name or 'gloss' in q.name else BK
hd=T._empty('手机_手里',None,(0,0,0));ph.parent=hd;ph.rotation_mode='XYZ';ph.rotation_euler=(0,0,0);ph.scale=(1.25,)*3;ph.location=-ce*1.25;hd.rotation_mode='XYZ'
move(hd,[(1,(.10,4.75,1.02)),(436,(.10,4.75,1.02)),(452,(.70,4.95,1.06)),(462,(.78,4.98,1.04)),(468,(.79,4.98,1.04)),(482,(1.42,4.75,.98)),(660,(1.42,4.75,.98))])
for f,v in((436,(1.2,.1,.5)),(456,(1.35,0,.15)),(468,(1.35,0,.12)),(482,(1.0,.2,-.4))):hd.rotation_euler=v;hd.keyframe_insert('rotation_euler',frame=f)
for f,h in((1,True),(438,False),(482,True)):ph.hide_render=h;ph.keyframe_insert('hide_render',frame=f)
for f,h in((1,False),(430,True)):fp.hide_render=h;fp.keyframe_insert('hide_render',frame=f)

m=D.materials.new('一口气');m.use_nodes=True;t=m.node_tree;t.nodes.clear();N=t.nodes.new;K=t.links.new
o_=N('ShaderNodeOutputMaterial');mx=N('ShaderNodeMixShader');tr=N('ShaderNodeBsdfTransparent');em=N('ShaderNodeEmission');em.inputs[0].default_value=(.80,.86,1,1);em.inputs[1].default_value=.10;oi=N('ShaderNodeObjectInfo');tc=N('ShaderNodeTexCoord');nz=N('ShaderNodeTexNoise');nz.noise_dimensions='4D';nz.inputs['Scale'].default_value=1.9;nz.inputs['Detail'].default_value=5
ln=N('ShaderNodeVectorMath');ln.operation='LENGTH';mr=N('ShaderNodeMapRange');mr.inputs[1].default_value=1;mr.inputs[2].default_value=.05;mr.interpolation_type='SMOOTHSTEP';n2=N('ShaderNodeMapRange');n2.inputs[1].default_value=.36;n2.inputs[2].default_value=.75
a1=N('ShaderNodeMath');a1.operation='MULTIPLY';a2=N('ShaderNodeMath');a2.operation='MULTIPLY';K(tc.outputs['Object'],ln.inputs[0]);K(ln.outputs['Value'],mr.inputs[0]);K(tc.outputs['Object'],nz.inputs['Vector']);K(oi.outputs['Random'],nz.inputs['W']);K(nz.outputs[0],n2.inputs[0]);K(mr.outputs[0],a1.inputs[0]);K(n2.outputs[0],a1.inputs[1]);K(a1.outputs[0],a2.inputs[0]);K(oi.outputs['Alpha'],a2.inputs[1]);K(a2.outputs[0],mx.inputs[0]);K(tr.outputs[0],mx.inputs[1]);K(em.outputs[0],mx.inputs[2]);K(mx.outputs[0],o_.inputs[0])
def puff(x,y,z,f,a=.55,big=.24,dur=46):
    o=mesh('气',[(-1,-1,0),(1,-1,0),(1,1,0),(-1,1,0)],[(0,1,2,3)],m);o.rotation_euler=CM;o.visible_shadow=False
    for g,s,al,dx,dz in((f,.04,0,0,0),(f+8,.12,a,-.05,.02),(f+dur*.5,big*.75,a*.5,-.12,.07),(f+dur,big,0,-.2,.14)):
        o.scale=(s,s*.75,1);o.location=(x+dx,y,z+dz);o.color=(1,1,1,al)
        for p in('scale','location','color'):o.keyframe_insert(p,frame=g)
    show(o,f,f+dur)
for x,y,z,f in((HX,HY,1.68,90),(HX,HY,1.68,158),(-3.9,5.3,1.60,176),(HX,HY,1.68,222),(-1.9,1.6,1.74,350),(-.7,1.7,1.74,366),(1.0,4.7,1.62,404),(.7,4.5,1.42,430),(1.45,1.8,1.66,548)):puff(x,y,z,f)

def tele_snow(n=15000,sp=1.0,w=.18,ya=1.3,yb=28.,r=(.0035,.0085),seed=55,em=.05):
    R=random.Random(seed);v=[];F=[];T1=S.frame_end/30;box=[(-2.55,-.45,3.7,7.7,1.62),(-.75,4.8,7.7,15.2,2.85),(-3.3,3.9,-1.3,1.2,2.85)]
    for k in range(n):
        y=R.uniform(ya,yb);s=(31-y)/26;x=-7.3+(2.0+R.uniform(0,6.8))*s-w*T1+R.uniform(0,1)*w*T1+.4;z=R.uniform(0,3.2+sp*T1);bad=False
        for x0,x1,y0,y1,zt in box:
            if y0<y<y1:
                xa=x+w*(z-zt)/sp;xb=x+w*z/sp
                if max(xa,xb)>x0 and min(xa,xb)<x1:bad=True
        if bad:continue
        c_=V((x,y,z));s=R.uniform(*r);E=Euler([R.uniform(0,6.28) for _ in range(3)]).to_matrix();b=len(v)
        v+=[tuple(c_+E@(V(p)*s)) for p in((1,0,0),(-.5,.87,0),(-.5,-.87,0),(0,0,.8),(0,0,-.8))];F+=[(b,b+1,b+3),(b+1,b+2,b+3),(b+2,b,b+3),(b+1,b,b+4),(b+2,b+1,b+4),(b,b+2,b+4)]
    o=mesh('SNOWFALL',v,F,mat(f'雪片{seed}',(.9,.92,.95),.6,emit=em));o.visible_shadow=False
    for g in(0,S.frame_end+1):o.location=(w*g/30,0,-sp*g/30);o.keyframe_insert('location',frame=g)
    ease(o,'LINEAR')
tele_snow();tele_snow(2600,1.12,.26,8.,21.,(.008,.015),56,.10)

def shimmer(d=15.):
    m=D.materials.new('热气');m.use_nodes=True;t=m.node_tree;t.nodes.clear();N=t.nodes.new;K=t.links.new;o_=N('ShaderNodeOutputMaterial');g=N('ShaderNodeBsdfRefraction');g.inputs['Roughness'].default_value=0;g.inputs['IOR'].default_value=1.0022
    tc=N('ShaderNodeTexCoord');mp=N('ShaderNodeMapping');n=N('ShaderNodeTexNoise');n.noise_dimensions='4D';n.inputs['Scale'].default_value=7;n.inputs['Detail'].default_value=2.5;K(tc.outputs['Object'],mp.inputs[0]);K(mp.outputs[0],n.inputs['Vector'])
    for f,v in((1,0),(661,22*2.4)):n.inputs['W'].default_value=v;n.inputs['W'].keyframe_insert('default_value',frame=f);mp.inputs['Location'].default_value=(0,-v*.35,0);mp.inputs['Location'].keyframe_insert('default_value',frame=f)
    for fc in T._fc(t):
        for k in fc.keyframe_points:k.interpolation='LINEAR'
    b=N('ShaderNodeBump');b.inputs['Strength'].default_value=1;b.inputs['Distance'].default_value=.022;K(n.outputs[0],b.inputs['Height']);K(b.outputs[0],g.inputs['Normal']);K(g.outputs[0],o_.inputs['Surface'])
    o=mesh('热气',[(-3,-2,0),(3,-2,0),(3,2,0),(-3,2,0)],[(0,1,2,3)],m);o.parent=c;o.location=(0,0,-d)
    for a in('visible_shadow','visible_diffuse','visible_glossy','visible_transmission','visible_volume_scatter'):setattr(o,a,False)
shimmer()

o=mesh('柱边',[(-.5,-.5,0),(0,-.5,0),(.012,.5,0),(-.5,.5,0)],[(0,1,2,3)],mat('柱边黑',(.006,.006,.007),.9));o.parent=c
for a in('visible_shadow','visible_diffuse','visible_glossy'):setattr(o,a,False)
move(o,[(1,(-.056,0,-.8)),(168,(-.062,0,-.8)),(338,(-.055,0,-.8)),(516,(-.063,0,-.8)),(660,(-.058,0,-.8))],every=4)

for i,(x,y,z,cl,e) in enumerate(((-6.38,24.2,2.29,(1,.05,.03),.8),(-6.66,24.2,2.52,(1,.05,.03),1.),(-6.18,23.6,2.60,(.05,1,.35),.45),(-5.62,23.9,2.47,(1,.30,.05),.9),(-5.18,24.4,2.55,(1,.04,.16),.8),(-5.02,23.5,2.28,(.12,.5,1),.4))):
    N_=12;v=[(x+.009*math.cos(6.283*k/N_),y,z+.009*math.sin(6.283*k/N_)) for k in range(N_)];mm=mat(f'光斑{i}',(0,0,0),1,emit=.9*e,ecolor=cl);o=mesh('光斑',v,[tuple(range(N_))],mm)
    for a in('visible_shadow','visible_diffuse','visible_glossy'):setattr(o,a,False)
    s=mm.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'];g=1
    while g<=660:s.default_value=.9*e*R0.choice((1,1.1,.9,1.05,.6));s.keyframe_insert('default_value',frame=g);g+=R0.randint(3,16)

T.narr('他站直身体，把大衣扣子一颗一颗扣好。',79,214)
T.narr('上车以前，他朝拉车门的小伙子点了点头，好像在道谢。',487,631)
S.frame_set(1);T.finish(c)
