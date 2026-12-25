

import sys,os;R=os.path.abspath(__file__).split('/cluster/')[0];[sys.path.insert(0,R+'/cluster/'+k) for k in('lib','parts','takes')]
from trap10 import *
from lib10 import _ip
import lib10,look as LK,carskin,street,road,air,city
from mathutils.bvhtree import BVHTree
N=540;begin(N,1.1);L,A,B,VAN=after_trap(door=0,slide=0,van_in=False);carskin.apply(van=False)
if '灯_车内' in D.collections:D.collections['灯_车内'].hide_render=False
RNG=random.Random(107);G=city.G;attr=city.attr
def fcs(o):return T._fc(o)

from radio10 import Radio
RAD_=Radio(VAN);RAD_.pose(RAD_.held,1,76);RAD_.tx(9)
blk=mat('线座黑',(.022,.022,.025),.42);chrome=mat('旧镀铬',(.6,.6,.62),.28,1.);CM=mat('馈线胶皮',(.020,.020,.022),.45)
def box(n,size,m,loc=(0,0,0),rot=(0,0,0),bev=.004,parent=None,seg=3):
    x,y,z=[a/2 for a in size];o=mesh(n,[(a*x,b*y,c*z) for a in(-1,1) for b in(-1,1) for c in(-1,1)],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)],m)
    if bev:q=o.modifiers.new('b','BEVEL');q.width=bev;q.segments=seg
    o.location=loc;o.rotation_euler=rot;o.parent=parent;return o
def spline(P,step):
    """render script"""
    P=[V(p) for p in P];Q=[P[0]*2-P[1],*P,P[-1]*2-P[-2]];o=[]
    for i in range(1,len(Q)-2):
        a,b,c,d=Q[i-1:i+3]
        for k in range(24):t=k/24;o.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    o.append(P[-1]);r=[o[0]];acc=0
    for a,b in zip(o,o[1:]):
        l=(b-a).length;p=0
        while acc+l-p>=step:p+=step-acc;acc=0;r.append(a+(b-a)*(p/l))
        acc+=l-p
    return r
def tube(n,P,r,s0=0.,m=None,seg=8,slen=None):
    v=[];f=[];s=[];up=V((0,0,1));acc=s0;k=len(P)
    for i,p in enumerate(P):
        t=(P[min(i+1,k-1)]-P[max(i-1,0)]).normalized();a=t.cross(up if abs(t.z)<.95 else V((1,0,0))).normalized();b=a.cross(t);acc+=(P[i]-P[i-1]).length*(slen or 1) if i else 0
        rr=r(i/(k-1)) if callable(r) else r
        for j in range(seg):q=j/seg*math.tau;v.append(tuple(p+(a*math.cos(q)+b*math.sin(q))*rr));s.append(acc)
        if i:f+=[((i-1)*seg+j,(i-1)*seg+(j+1)%seg,i*seg+(j+1)%seg,i*seg+j) for j in range(seg)]
    o=mesh(n,v,f,m,True);return o,acc

pil=spline([(-7.862,31.03,1.435),(-7.875,31.0,1.468),(-7.90,30.945,1.496),(-7.965,30.885,1.498),(-8.05,30.825,1.504),(-8.115,30.79,1.514),(-8.150,30.80,1.56),(-8.120,30.88,1.665),(-8.098,31.02,1.83),(-8.076,31.16,1.98),(-8.078,31.29,2.12),(-8.15,31.40,2.20),(-8.235,31.45,2.26),(-8.245,31.50,2.345),(-8.17,31.56,2.44),(-8.06,31.60,2.480),(-8.0,31.62,2.50)],.008)
_,s2=tube('馈线',pil,.0034,0.,CM)
for i in(12,30,52,72,92):
    if i<len(pil):o=box('线卡',(.020,.010,.012),mat('线卡',(.28,.28,.27),.5),pil[i],bev=.003);o.rotation_euler=(pil[i+1]-pil[i-1]).to_track_quat('Y','Z').to_euler()
AB=V((-8.0,31.62,2.478));TIP=V((-7.93,31.40,4.62))
def lathe(n,prof,m,loc,seg=20):
    v=[(r*math.cos(j/seg*math.tau),r*math.sin(j/seg*math.tau),z) for r,z in prof for j in range(seg)];f=[(i*seg+j,i*seg+(j+1)%seg,(i+1)*seg+(j+1)%seg,(i+1)*seg+j) for i in range(len(prof)-1) for j in range(seg)];o=mesh(n,v,f,m,True);o.location=loc;return o
lathe('磁吸底座',[(.0,-.03),(.052,-.03),(.054,.006),(.047,.016),(.022,.026),(.013,.05),(.012,.075),(0,.076)],blk,AB)
sp=[AB+V((.0085*math.cos(i*.42),.0085*math.sin(i*.42),.076+i*.00085)) for i in range(90)];tube('天线弹簧',sp,.0019,0,chrome,6)
wh=spline([AB+V((0,0,.150)),AB+V((.004,-.03,.8)),AB+V((.03,-.10,1.5)),TIP],.03);tube('天线鞭',wh,lambda u:.0042-.0025*u,s2,CM)
lathe('天线珠',[(0,-.006),(.006,0),(0,.006)],chrome,TIP)

pos=[(1,(-7.70,31.52,1.775)),(26,(-7.74,31.50,1.70)),(50,(-7.95,31.47,1.83)),(66,(-8.30,31.62,2.03)),(86,(-8.78,32.10,2.75)),(112,(-8.62,34.6,4.4)),(146,(-7.6,39.6,8.2)),(188,(-6.4,43.6,13.4)),(228,(-4.6,45.4,17.8)),(262,(-2.4,49.0,21.6)),(300,(-.2,54.0,24.6)),(348,(2.2,57.2,25.6)),(400,(5.0,57.4,25.7)),(446,(8.6,57.2,25.7)),(N,(14,57,25.5))]
look=[(1,(-7.775,31.17,1.745)),(26,(-7.84,31.03,1.50)),(50,(-8.12,30.98,1.80)),(66,(-8.20,31.18,2.17)),(86,(-7.95,31.50,2.95)),(112,(-6.9,28.6,3.2)),(146,(-4.9,21,1.4)),(188,(-3.5,13,.6)),(228,(-2.4,6.4,.3)),(246,(-2.3,5.4,.4))]
YAW=[(246,3.),(266,9.),(306,58.),(350,103.),(374,107.5),(404,107.),(436,98.),(470,86.5),(500,83.6),(N,83.3)]
PIT=[(246,-22.5),(268,-19.),(306,-7.),(350,3.6),(404,4.4),(436,1.2),(470,-1.4),(500,-1.95),(N,-2.0)]
for f in range(250,N+3,4):
    y,p=rad(_ip(YAW,f)),rad(_ip(PIT,f));look.append((f,V(_ip(pos,f))+V((math.sin(y)*math.cos(p),-math.cos(y)*math.cos(p),math.sin(p)))*46))
lens=[(1,42),(50,30),(86,27),(146,28),(188,31),(230,42),(262,40),(300,35),(348,44),(404,54),(436,64),(462,98),(486,155),(510,235),(530,290),(N,300)]
foc=[(1,.34),(26,.47),(50,.50),(66,.62),(86,1.0),(112,2.4),(128,9),(188,36),(262,48),(300,40),(345,24),(425,24),(478,316),(N,316)]
_h0=lib10.hand;lib10.hand=lambda f,seed=0,amp=1.:_h0(f,seed,amp*min(1,(30/_ip(lens,f))**.9))
c=cam(pos,look,lens,shake=.42,focus=foc,fstop=4.,seed=7,name='CAM_10_07');lib10.hand=_h0
for f,v in((1,5.6),(66,5.6),(112,4.),(135,4.),(290,3.),(340,.55),(425,.55),(470,3.),(510,5.6)):c.data.dof.aperture_fstop=v;c.data.dof.keyframe_insert('aperture_fstop',frame=f)

energy('SPR_A_LAMP',[(1,0)]);energy('SPR_B_LAMP',[(1,0)])
prop(L,'刹车灯',[(1,0)]);prop(L,'近光',[(1,0)]);prop(L,'示宽尾灯',[(1,0)])
trk={'v':[],'f':[],'b':[],'e':[]}
def drive(root,start,th,path,sched,wf,wr,back=None,track=.84,w=.105):
    """render script"""
    P=spline([(*p,0) for p in path],.05);x,y=start;fw=lambda t:V((math.sin(t),-math.cos(t),0));wheels=[[] for _ in range(4)];steer=[]
    p0=V((x,y,0));ro=p0-fw(th)*wr;out={}
    f0=int(sched[0][0]);last=0
    for f in range(1,N+2):
        if back and f<f0:
            k=_ip([(back[0],0.),(back[1],back[2])],f);p=p0-fw(th)*k;ro=p-fw(th)*wr;t=th
        else:
            d=max(0,_ip(sched,f));i1=min(len(P)-1,int(d/.05))
            for i in range(last,i1+1):v=P[i]-ro;ro=P[i]-v.normalized()*(wf+wr)
            u=d/.05-i1;fr=P[i1].lerp(P[min(i1+1,len(P)-1)],u);v=(fr-ro).normalized();ro=fr-v*(wf+wr);last=i1;t=math.atan2(v.x,-v.y);p=ro+v*wr
        out[f]=(p,t)
        for i,(sx,sy) in enumerate(((1,1),(-1,1),(1,0),(-1,0))):
            q=p+(fw(t)*wf if sy else fw(t)*-wr)+V((math.cos(t),math.sin(t),0))*sx*track
            if not wheels[i] or (q-wheels[i][-1][0]).length>.16:wheels[i].append((q,f))
    root.animation_data_clear() if root is not L else None
    for f in range(1,N+2):
        p,t=out[f];root.location=(p.x,p.y,CARZ);root.rotation_euler=(0,0,t);root.keyframe_insert('location',frame=f);root.keyframe_insert('rotation_euler',frame=f)
    ease(root,'LINEAR')
    for W in wheels:
        W=[q for q in W if q[0].y>-70]
        for i,(q,f) in enumerate(W):
            if len(W)<3:break
            a=W[max(0,i-1)][0];b=W[min(i+1,len(W)-1)][0];s=(b-a).normalized().cross(V((0,0,1)));k=len(trk['v'])
            for o,h,e in((-1.75,-.01,0),(-1.05,.02,0),(-.9,.0,1),(.9,.0,1),(1.05,.02,0),(1.75,-.01,0)):r=q+s*w*o;trk['v'].append((r.x,r.y,road_z(q.x,q.y)+.036+h));trk['b'].append(f+3.);trk['e'].append(e)
            if i:trk['f']+=[(k-6+j,k-5+j,k+1+j,k+j) for j in range(5)]
    return out
drive(A,(-.2,-.05),rad(-90),[(-2.2,-.05),(-4.0,-.65),(-5.4,-1.9),(-6.1,-3.9),(-6.0,-6.6),(-5.1,-10),(-3.8,-14.5),(-2.9,-21),(-2.3,-34),(-2.0,-60),(-2.0,-190)],[(58,0.),(92,4.),(126,12.),(168,25.),(226,48.),(300,84.),(420,146.)],2.0,1.7)
th=rad(-29);bk=1.9;xb=1.78-math.sin(th)*bk+math.sin(th)*2.;yb=11.+math.cos(th)*bk-math.cos(th)*2.
drive(B,(1.78,11.0),th,[(xb,yb),(1.42,9.0),(1.62,6.4),(1.62,2.6),(1.0,-3.5),(-.3,-11),(-1.4,-20),(-2.0,-34),(-2.0,-60),(-2.0,-190)],[(112,0.),(146,4.5),(184,15.),(226,31.),(270,51.),(320,76.),(420,126.)],2.0,1.7,back=(72,104,bk))
tail=mat('菜车尾灯',(1,.03,.015),.3,emit=3.2);head=mat('菜车前灯',(1,.93,.8),.3,emit=9)
for r in(A,B):
    for s in(-1,1):
        box('菜车尾灯',(.11,.02,.36),tail,(s*.90,3.025,1.12),bev=.008,parent=r);box('菜车前灯',(.16,.03,.12),head,(s*.74,-2.93,.88),bev=.02,parent=r)
        q=light('菜车近光','SPOT',(s*.72,-3.06,.86),0,(1,.90,.74),.05,look=(s*.72,-12,.0),spot=62,parent=r);t0=48 if r is A else 66;energy(q,[(1,0),(t0,0),(t0+3,150)])
    q=light('菜车尾光','AREA',(0,3.3,1.1),12,(1,.05,.02),1.4,look=(0,8,.2),parent=r)

o=mesh('雪上车辙',trk['v'],trk['f'],None,True);attr(o,'b',trk['b']);attr(o,'e',trk['e'])
g=G('车辙_雪');p=g.pos();e=g.at('e');n1=g.noise(p,5.,8.,.62);b=g.bsdf(g.mix(e,(.20,.20,.205),(.016,.016,.018)),g.op('MULTIPLY_ADD',e,-.38,.56),0.,g.noise(p,34.,4.,.6),.01,.5);g.put(b.inputs['Alpha'],g.op('MULTIPLY',g.op('MULTIPLY',g.op('GREATER_THAN',g.F,g.at('b')),g.ramp(n1,.40,.10)),g.op('MULTIPLY_ADD',e,.45,.40)));g.t.links.new(b.outputs[0],g.out.inputs[0]);o.data.materials.append(g.m);o.visible_shadow=False

walk([(-2.75,4.7),(-2.72,1.85),(-1.5,1.55),(.15,2.1),(.2,4.1)],1,0);walk([(.45,4.0),(.0,1.9),(-.7,1.25)],1,0);walk([(.15,4.5),(.55,2.5),(.1,1.3)],1,0,limp=True,stride=.46)

C=city.City(N);C.near_roofs();C.blocks();C.midtown();C.clouds()
H=C.Q;bldg=C.bldg;M_BR=city.brick('老公寓砖',(.135,.050,.032),(.075,.030,.022),(.15,.13,.115));M_SNOW,M_IRON,M_ZINC,M_TAR=C.SNOW,C.IRON,C.ZINC,C.TAR
M_STONE=C.STONE;M_SASH=city.plain('旧窗框漆',(.17,.16,.14),.6,0.,3.,.004);g=G('黑窗玻璃');b=g.bsdf((.006,.007,.009),.10,0.,g.noise(g.pos(),1.1,3.,.5),.02,.25);M_GLASS=g.haze(b.outputs[0])
HX=330.
def haze(g,sock,**k):return g.haze(sock,far=9000.)
def roof(x0,x1,y0,y1,z,*a,**k):C.simple_roof(x0,x1,y0,y1,z,False)
def tank(x,y,z,s=1.):C.tank(x,y,z,s,True)
CW,FL,WW,WH=2.7,3.25,1.12,1.86;NC,NF=17,6;Y0=20-8*CW-CW/2;LC,LF=8,4
Zs=lambda k:1.25+k*FL+.95
for i in range(NC):
    for k in range(NF):
        y=Y0+(i+.5)*CW;z=Zs(k);a,b_=y-CW/2,y+CW/2;c0,c1=y-WW/2,y+WW/2;z0=1.25+k*FL;z1=z0+FL;lit=(i,k)==(LC,LF);RV=.20
        q=[(HX,a,z0),(HX,b_,z0),(HX,b_,z1),(HX,a,z1),(HX,c0,z),(HX,c1,z),(HX,c1,z+WH),(HX,c0,z+WH)];q+=[(HX+RV,*p[1:]) for p in q[4:]];H.add(M_BR,q,[(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0),(4,8,9,5),(5,9,10,6),(6,10,11,7),(7,11,8,4)])
        H.box(M_STONE,(HX-.05,y,z-.08),(.30,WW+.30,.16));H.box(M_STONE,(HX-.02,y,z+WH+.13),(.10,WW+.36,.27))
        for s_ in range(3):H.box(M_SNOW,(HX-.06+.01*s_,y+(s_-1)*.42+RNG.uniform(-.05,.05),z+.035+RNG.uniform(-.01,.02)),(.24,.52,.085+RNG.uniform(0,.03)),RNG.uniform(-.06,.06))
        X=HX+RV-.05
        for yy,zz,sy,sz in((c0+.035,z+WH/2,.07,WH),(c1-.035,z+WH/2,.07,WH),(y,z+.045,WW,.09),(y,z+WH-.035,WW,.07),(y,z+WH*.5,WW,.065),(y,z+WH*.75,.028,WH*.5)):H.box(M_SASH,(X,yy,zz),(.06,sy,sz))
        if not lit:H.add(M_GLASS,[(HX+RV-.02,c0,z),(HX+RV-.02,c1,z),(HX+RV-.02,c1,z+WH),(HX+RV-.02,c0,z+WH)],[(0,3,2,1)])
        if not lit and RNG.random()<.55:hh=RNG.uniform(.3,1.1);H.box(M_STONE,(HX+RV-.026,y,z+WH-hh/2),(.004,WW-.12,hh))
        if not lit and RNG.random()<.13:H.box(M_ZINC,(HX-.12,y,z+.26),(.52,.62,.42));H.box(M_SNOW,(HX-.13,y,z+.51),(.55,.66,.09))
YW=Y0+(LC+.5)*CW;ZW=Zs(LF);TOP=1.25+NF*FL
H.box(M_BR,(HX+.4,20,.6),(.8,NC*CW,1.3));H.box(M_BR,(HX+7,Y0-.02,TOP/2),(14,.05,TOP));H.box(M_BR,(HX+7,Y0+NC*CW+.02,TOP/2),(14,.05,TOP))
H.box(M_STONE,(HX-.22,20,TOP+.25),(.75,NC*CW+.5,.5));H.box(M_SNOW,(HX-.24,20,TOP+.56),(.82,NC*CW+.5,.16))
for i in range(int(NC*CW/.7)):H.box(M_STONE,(HX-.38,Y0+.3+i*.7,TOP-.13),(.32,.18,.30))
roof(HX+.1,HX+14,Y0,Y0+NC*CW,TOP+.05,1.,tk=False);tank(HX+6,YW+7.5,TOP+.2,1.1)
for i0 in(LC+3,LC-5):
    ya,yb=Y0+(i0)*CW+.2,Y0+(i0+2)*CW-.2
    for k in range(1,NF):
        z=Zs(k)-.32;H.box(M_IRON,(HX-.62,(ya+yb)/2,z),(1.05,yb-ya,.05));H.box(M_SNOW,(HX-.66,(ya+yb)/2+RNG.uniform(-.2,.2),z+.05),(.80,(yb-ya)*.86,.06))
        for zz in(.5,.95):H.box(M_IRON,(HX-1.13,(ya+yb)/2,z+zz),(.035,yb-ya,.035));H.box(M_IRON,(HX-.62,ya,z+zz),(1.05,.035,.035));H.box(M_IRON,(HX-.62,yb,z+zz),(1.05,.035,.035))
        H.box(M_SNOW,(HX-1.13,(ya+yb)/2,z+.98),(.05,yb-ya,.03))
        for j in range(int((yb-ya)/.14)):H.box(M_IRON,(HX-1.13,ya+j*.14,z+.48),(.014,.014,.96))
        if k<NF-1:
            for t in range(11):u_=t/10;yy=ya+.7+(yb-ya-1.6)*(u_ if k%2 else 1-u_);H.box(M_IRON,(HX-.62,yy,z+u_*FL),(.56,.22,.03));H.box(M_SNOW,(HX-.62,yy,z+u_*FL+.03),(.5,.2,.03))
bldg(HX+1.2,HX+15,Y0+NC*CW+.05,Y0+NC*CW+27,16.5,0.);roof(HX+1.2,HX+15,Y0+NC*CW+.05,Y0+NC*CW+27,16.5);bldg(HX+.8,HX+15,Y0-24,Y0-.05,18.2,0.);roof(HX+.8,HX+15,Y0-24,Y0-.05,18.2)

g=G('纱帘');tc=g.new('TexCoord');sx=g.new('SeparateXYZ');g.t.links.new(tc.outputs['Object'],sx.inputs[0]);wy,wz=sx.outputs['Y'],sx.outputs['Z'];pl=g.op('MULTIPLY_ADD',g.op('SINE',g.op('ADD',g.op('MULTIPLY',wy,52.),g.op('MULTIPLY',g.op('SINE',g.op('MULTIPLY',wz,1.7)),1.2))),.16,.84)
gl=g.op('EXPONENT',g.op('MULTIPLY',g.op('ADD',g.op('POWER',g.op('SUBTRACT',wy,YW+.18),2.),g.op('MULTIPLY',g.op('POWER',g.op('SUBTRACT',wz,ZW+.72),2.),.8)),-1.7));fk=g.op('MULTIPLY_ADD',g.op('ADD',g.op('SINE',g.op('MULTIPLY',g.F,.083)),g.op('SINE',g.op('MULTIPLY',g.F,.197))),.03,1.)
e=g.new('Emission');e.inputs[0].default_value=(1,.50,.145,1);g.put(e.inputs[1],g.op('MULTIPLY',g.op('MULTIPLY',pl,fk),g.op('MULTIPLY_ADD',gl,1.55,.30)));haze(g,e.outputs[0],far=9000.)
X=HX+.20+.10
for s_,w_ in((-1,.50),(1,.50)):mesh('纱帘',[(X,YW+s_*WW/2,ZW),(X,YW+s_*(WW/2-w_),ZW),(X,YW+s_*(WW/2-w_*.92),ZW+WH),(X,YW+s_*WW/2,ZW+WH)],[(0,1,2,3)],g.m)
mesh('屋里墙',[(X+.6,YW-1.6,ZW-.6),(X+.6,YW+1.6,ZW-.6),(X+.6,YW+1.6,ZW+2.4),(X+.6,YW-1.6,ZW+2.4)],[(0,1,2,3)],g.m)
H.cyl(M_TAR,(HX+.12,YW-.27,ZW+.10),.075,.10,.17,12)
for i in range(16):a=i*2.4;H.box(M_TAR,(HX+.12+.05*math.cos(a),YW-.27+.10*math.sin(a),ZW+.34+.012*i),(.012,.055,.16),a)
energy(light('窗光',"AREA",(HX-.02,YW,ZW+WH*.5),5.5,(1,.52,.18),1.1,look=(HX-6,YW,ZW-1.2)),[(1,5.5)]);light('窗沿光','POINT',(HX+.10,YW+.1,ZW+.5),.9,(1,.52,.18),.06)
for i in range(9):
    y=-64+i*19+RNG.uniform(-3,3);h=RNG.uniform(3.4,5.2);w_=RNG.uniform(12,17);xx=292+RNG.uniform(-3,8);bldg(xx,xx+15,y,y+w_,h,0.);C.simple_roof(xx,xx+15,y,y+w_,h,False)
light('公寓_街灯','POINT',(HX-13,-9,7.6),900,(1,.43,.115),.2);light('公寓_街灯2','POINT',(HX-15,52,7.6),260,(1,.43,.115),.2)
C.done()

light('车里_仪表琥珀','AREA',(-7.30,31.62,1.98),.55,(1,.56,.26),.18,look=(-7.80,31.1,1.65));light('车里_窗外冷光','AREA',(-7.95,30.45,1.90),.8,(.60,.78,1.),.30,look=(-7.85,31.1,1.6))
light('车里_留着的灯','POINT',(-7.4,31.75,2.1),.5,(1,.62,.32),.05);light('车顶_街光','AREA',(-10.2,29.8,4.8),14,(1,.55,.22),.7,look=(-8.0,31.7,2.7))
SN=street.night(key='aerial',lamps={'街灯.010':.55,'街灯.011':.30})
for o in D.objects:
    if o.type=='LIGHT' and o.name.startswith('灯_'):o.data.energy*=0. if '天光' in o.name else .10
LK.wear(.6,skip=('玻璃','glass','雪','脚印','城','老公寓','旧窗框','纱帘','水晶','云','车辙','馈线','线座'))
air.snow2(c,(1,N),box=[((-8.4,29.5,-1),(-6.3,35.7,2.62))],wind=(.55,.3),far=60.)

def veil(g):
    s=g.new('SeparateXYZ');g.put(s.inputs[0],g.pos());wb=g.op('MULTIPLY',g.op('SINE',g.op('MULTIPLY_ADD',s.outputs[2],.35,g.op('MULTIPLY',g.F,.02))),.35)
    vo=g.new('TexVoronoi');vo.inputs['Scale'].default_value=1.05;g.put(vo.inputs['Vector'],g.xyz(g.op('ADD',g.op('MULTIPLY_ADD',g.F,.016,s.outputs[1]),wb),g.op('MULTIPLY_ADD',g.F,.042,s.outputs[2]),s.outputs[0]));return g.op('MULTIPLY',g.op('SUBTRACT',1.,g.ramp(vo.outputs['Distance'],.018,.030)),g.op('MULTIPLY',g.at('k'),.022))
vm=city.glow('雪幕',(1,.90,.80),veil)
for x_,a,b_ in((92,-70,170),(185,-70,170),(298,-20,70)):city.sheet('雪幕%d'%x_,[(x_,a,1),(x_,b_,1),(x_,b_,70),(x_,a,70)],[(0,1,2,3)],[1.]*4,vm)
T.narr('FBI 要求派特警。',37,127)
T.narr('值班主管说，人都调去时代广场了，最快也要90分钟。',295,475)
S.frame_set(1)
T.finish(c)
