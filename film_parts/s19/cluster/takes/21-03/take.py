"""render script"""
import sys,os;sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../lib'));sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));sys.dont_write_bytecode=True
from kit21 import *
import text3d as T,props as Q,props21 as P21,dress_church21 as DC,p21_hats as PH,hero21 as H,look
from mathutils import Matrix
N=540;setup(N);rnd=random.Random(2103);exposure([(1,-.85),(34,.1),(70,.35),(120,.4),(250,.35),(340,.3),(540,.45)])
cos,sin,pi=math.cos,math.sin,math.pi

V=.5/30;F1,F2=280,312;YE=27.9;Y0=YE-V*(F1-1)-V*(F2-F1)/2;ZB=.50;D0,D1=317,330
def walk(f):
    t=f-1;a=F1-1
    if f<=F1:s=V*t
    else:
        u=min(1,(f-F1)/(F2-F1));s=V*a+V*(F2-F1)*(u-u*u/2)
    amp=1-lerp([(F1,0.),(F2,1.)],f)
    return Y0+s+amp*.012*sin(2*pi*t/30),amp
KN=(452,460,465)
def quake(f):return sum(a*math.exp(-(f-k)/d)*sin((f-k)*1.55) for k,a,d in zip(KN,(.0036,.0013,.0006),(13,9,8)) if f>k)
CO=D.objects['COFFIN'];CO.rotation_mode='XYZ';POS={}
for f in range(-1,N+3):
    y,amp=walk(max(1,f)) if f>=1 else (Y0+V*(f-1),1);dz,dx=lock_step(f)

    hold=.075*lerp([(F1,0.),(D0,1.)],f) if f<=D0 else .075
    u=max(0,min(1,(f-D0)/(D1-D0)));settle=hold+(ZB-.52-hold)*u*u*(1.6-.6*u) if f>D0 else hold
    if f>D1:settle+=.0035*math.exp(-(f-D1)/4)*sin((f-D1)*1.5)
    p=Vector((dx*amp,y,.52+(dz-.006)*amp+settle));POS[f]=p
    CO.location=p;CO.rotation_euler=(math.radians(.18)*sin(2*pi*(f-1)/30)*amp,math.radians(.35)*sin(pi*(f-1)/30)*amp+quake(f),pi)
    CO.keyframe_insert('location',frame=f);CO.keyframe_insert('rotation_euler',frame=f)
CP=CO.location.copy()
hide('寿板_抬杠')
for o in CO.children_recursive:
    if '绳' in o.name or '红布' in o.name:o.hide_render=o.hide_viewport=True

LID=[(-1.12,.985),(-1.08,.98),(-1.,.964),(-.8,.926),(-.4,.865),(0,.819),(.4,.778),(.8,.754),(1.1,.753)]
OFF=[(1,(.42,1.828,-.505)),(14,(.37,1.698,-.42)),(28,(.23,1.41,.02)),(42,(.13,1.12,.125)),(60,(.13,.80,.085)),(84,(.20,.42,.075)),(110,(.22,.10,.075)),(140,(.21,-.22,.072)),(166,(.17,-.52,.105)),(182,(.13,-.66,.135)),(200,(.05,-.78,.12)),
      (222,(-.08,-.88,.08)),(250,(-.15,-.96,.085)),(270,(-.10,-1.00,.08)),(288,(.06,-1.02,.07)),(304,(.36,-1.03,-.02)),(321,(.70,-1.02,-.20)),(340,(.80,-1.00,-.33)),(362,(.79,-.93,-.37)),(388,(.75,-.84,-.385)),(440,(.70,-.70,-.40)),(490,(.665,-.585,-.415)),(540,(.635,-.49,-.425))]
YAW=[(1,154.),(16,157.),(40,155.),(62,140.),(92,117.),(120,95.),(140,74.),(160,53.),(184,31.),(204,8.),(224,-17.),(240,-36.),(254,-46.),(263,-48.),(276,-43.),(290,-28.),(306,-8.),(322,10.),(340,22.),(360,24.),(388,20.),(440,20.),(540,27.)]
PIT=[(1,-2.5),(14,-9.),(28,-20.),(42,-15.),(62,-12.),(92,-13.),(160,-13.),(184,-14.),(214,-9.),(250,-12.),(272,-17.),(290,-19.),(306,-20.),(322,-25.),(340,-25.),(356,-22.),(378,-12.),(440,-8.),(540,-8.)]
LENS=[(1,47.),(30,40.),(215,40.),(300,40.),(380,44.),(540,56.)]
def lidz(o):return lerp([(a*1000,b) for a,b in LID],-o*1000)
pos=[];aim=[]
for f in range(1,N+1):
    o=lerp(OFF,f);y=math.radians(lerp(YAW,f));p=math.radians(lerp(PIT,f));b=POS[f]
    P=Vector((b.x+o[0],b.y+o[1],b.z+lidz(o[1])+o[2]))
    pos.append((f,tuple(P)));aim.append((f,tuple(P+Vector((-sin(y)*cos(p),cos(y)*cos(p),sin(p)))*3)))
_l=lerp
import kit21
PT=dict(pos);AT=dict(aim)
kit21.lerp=lambda k,f,e=True:PT[f] if k is pos else AT[f] if k is aim else _l(k,f,e)
CAM=camera(N,pos,aim,LENS,fstop=None,shake=.5,seed=23)
kit21.lerp=_l

RAIL={r:27.195-.885*(r-1) for r in range(1,24)};TOP=1.056
GARN=Q.mat('石榴石',(.35,.004,.01),.05,coat=1.);GLINT=Q.mat('旧金亮',(.95,.62,.20),.16,1);RED=Q.mat('弥撒本红',(.26,.012,.012),.42,coat=.3,bump=.3,bscale=220);DARK=Q.mat('墨镜片',(.004,.004,.005),.03,coat=1.)
def anim(o,path,i,fn,a=1,b=N,step=1):
    for f in range(a,b+1,step):
        v=fn(f)
        if i is None:setattr(o,path,v)
        else:getattr(o,path)[i]=v
        o.keyframe_insert(path,frame=f,index=-1 if i is None else i)
def ease(f,a,b,over=0):
    u=max(0,min(1,(f-a)/(b-a)));e=u*u*(3-2*u);return e+over*sin(pi*u)*u
def ring(f,a,amp,per,dec):return amp*math.exp(-(f-a)/dec)*sin(2*pi*(f-a)/per) if f>a else 0
def empty(n,loc,rot=(0,0,0)):
    o=D.objects.new(n,None);Q.COL.objects.link(o);o.location=loc;o.rotation_euler=rot;return o
def pinned(h,kind,sc):
    """render script"""
    g=Q.G();R0=.135 if kind=='貂' else .118;zc=.050 if kind=='貂' else .030;M=Matrix.Translation((0,-R0-.012,zc))@Matrix.Rotation(pi/2,4,'X')
    g.tube([(.02,-R0+.01,zc-.01),(.035,-R0-.012,zc+.04),(.055,-R0-.004,zc+.10),(.09,-R0+.01,zc+.145)],[.002,.010,.013,.002],8,1,flat=.25)
    if kind!='貂':g.lathe([(.0001,.008),(.016,.006),(.018,.0)],14,0,M)
    Q.put('帽花',g.done('帽花',[GLINT,GARN]),(0,0,0),parent=h,sc=1)
def hat(kind,r,x,f0,a,b,tone=0):
    """render script"""
    if kind=='貂':h=PH.mink((x,RAIL[r]+.01,TOP-.028),a,form='翻边',tone=tone,tilt=(-.10,.05),lod=.8);pinned(h,kind,1)
    else:h=PH.fedora((x,RAIL[r],TOP+.002),a,tone=2,tilt=(-.06,-.06))
    PH.turn(h,f0,b-a);return h

x,y=-1.42,RAIL[5]
bk=DC.missal((x,y+.025,TOP+.092),.30,2,True,1.30);DC.missal_lower(bk,70,1.22,26)
sp=Q.put('眼镜',Q.SPEC[0],(x-.005,y-.018,TOP+.004),(0,0,pi+.30),1.35);sp.data=sp.data.copy();sp.data.materials[0]=GLINT

hat('貂',4,-1.42,120,pi,pi/2+.15,1);hat('礼',3,-1.44,138,pi,pi/2-.15);hat('貂',2,-1.50,155,pi,pi/2-.55,0)

g=Q.G()
for s in(-1,1):g.tube([(s*.045*(1-t)**.8,-.062-.004*sin(t*9),.0-.115*t) for t in[k/16 for k in range(17)]],.0022,6,0)
g.tube([(-.045,-.062,0),(-.045,-.03,.014),(-.045,.03,.012),(-.045,.06,-.03)],.0022,6,0);g.tube([(.045,-.062,0),(.045,-.03,.014),(.045,.03,.012),(.045,.06,-.03)],.0022,6,0)
ce=empty('十字架_轴',(-1.236,RAIL[1]+.02,TOP+.002),(0,0,pi/2));Q.put('链子',g.done('链子',[GLINT]),(0,0,0),parent=ce)
g=Q.G();g.box((0,0,-.062),(.017,.009,.125),0);g.box((0,0,-.044),(.076,.009,.017),0)
for a,b in((-.038,-.044),(.038,-.044),(0,-.125),(0,.0)):g.ball((a,0,b),.0115,0,10)
g.lathe([(.0001,.010),(.010,.008),(.013,.0)],14,1,Matrix.Translation((0,-.004,-.044))@Matrix.Rotation(pi/2,4,'X'))
cr=Q.put('十字架',g.done('十字架',[GLINT,GARN]),(0,-.066,-.117),parent=ce,sc=1.15);Q.bev(cr)
sw=lambda f:.03*sin(f*.21)+ring(f,182,.42,25,46)
anim(ce,'rotation_euler',1,sw);anim(cr,'rotation_euler',1,lambda f:.55*sw(f-4));anim(cr,'rotation_euler',2,lambda f:-.75+.15*sin(f*.11)+ring(f,184,.7,33,40))

hat('礼',1,1.52,248,pi+.9,2*pi-1.05);hat('貂',1,1.90,263,pi-.9,-1.10+2*pi,0)

PX,PY=1.09,27.70
cn=empty('拐杖_轴',(PX,PY,.018));c0=H.ebony_cane((0,0,0),0.,(-1,0),pi);c0.parent=cn

def lean_contact():
    from mathutils.bvhtree import BVHTree
    M=Matrix.Translation(POS[500])@Matrix.Rotation(pi,4,'Z');Mi=CO.matrix_world.inverted();bv=[]
    for o in CO.children_recursive:
        if o.type=='MESH' and o.name in('寿板_左帮','寿板_盖','寿板_底','寿板_右帮'):
            T_=M@Mi@o.matrix_world;bv.append(BVHTree.FromPolygons([T_@v.co for v in o.data.vertices],[tuple(q.vertices) for q in o.data.polygons]))
    cm=[o for o in [c0,*c0.children_recursive] if o.type=='MESH'];ci=cn.matrix_world.inverted();vs=[(ci@o.matrix_world)@v.co for o in cm for v in o.data.vertices];vs=[v for v in vs if v.z>.45][::3]
    def gap(a):
        C=Matrix.LocRotScale(Vector((PX-.16,PY,.018)),__import__('mathutils').Euler((0,-a,-.10)),None);m=9
        for v in vs:
            p=C@v
            for b in bv:
                h=b.ray_cast(Vector((1.6,p.y,p.z)),Vector((-1,0,0)))[0]
                if h:m=min(m,p.x-h.x)
        return m
    lo,hi=.45,.85
    for _ in range(14):
        a=(lo+hi)/2
        if gap(a)>.0008:lo=a
        else:hi=a
    print('@@靠角',round(lo,4),'缝',round(gap(lo)*1000,2),'毫米');return lo
S.frame_set(1);bpy.context.view_layer.update();LEAN=lean_contact()
def lean(f):
    a=.035+.006*sin(f*.09)*(f<374)+.16*ease(f,292,304,.10)
    if f>374:
        u=min(1,(f-374)/13);a+=(LEAN-a)*u**2.4
        if f>387:a=LEAN-.030*abs(sin((f-387)*.42))*math.exp(-(f-387)/5)
        for t0,t1,h in((438,KN[0],.050),(KN[0],KN[1],.014),(KN[1],KN[2],.005)):
            if t0<f<t1:u=(f-t0)/(t1-t0);a-=h*4*u**1.6*(1-u**1.6)
    return -a
anim(cn,'location',0,lambda f:PX-.08*ease(f,292,304)-.08*ease(f,374,388));anim(cn,'rotation_euler',1,lean);anim(cn,'rotation_euler',2,lambda f:-.10*ease(f,374,388))

HX,HY,HZ=1.245,27.62,.664
g=Q.G();n=14
hv=[((i/n-.5)*.105+.004*noise.noise((i*.4,j*.4,1)),(j/n-.5)*.115+.004*noise.noise((i*.4,j*.4,5)),.004+.005*abs(noise.noise((i*.33,j*.33,9)))-max(0,abs(i/n-.5)-.36)*.35) for j in range(n+1) for i in range(n+1)]
g.add(hv,[(j*(n+1)+i,j*(n+1)+i+1,(j+1)*(n+1)+i+1,(j+1)*(n+1)+i) for j in range(n) for i in range(n)],0);hk=Q.put('手帕',g.done('手帕',[Q.mat('细麻布',(.62,.60,.55),.85,sheen=.3,bump=.5,bscale=900)]),(HX,HY,HZ),(0,0,.12));mm=hk.modifiers.new('s','SOLIDIFY');mm.thickness=.0018;hk.modifiers.new('u','SUBSURF').render_levels=2
ha=H.hearing_aid((HX,HY,HZ+.010),.6);ha.rotation_mode='XYZ'
anim(ha,'rotation_euler',2,lambda f:.6+.035*sin(f*2.4)*math.exp(-max(0,f-352)/7)*(f>=352),346,392)

def rail(kind,r,x,rot=0,flip=1):
    y=RAIL[r]
    if kind=='衣':return Q.put('大衣',Q.COATS[int(abs(x*10))%5],(x,y,TOP),(0,0,rot),(flip,1,1))
    if kind=='珠':
        o=Q.put('念珠',Q.ROS[r%3],(x,y-.036,TOP+.001),(0,0,rot));anim(o,'rotation_euler',1,lambda f:.035*sin(2*pi*f/(41+r)+r),step=5);return o
    if kind=='貂':return PH.mink((x,y+.01,TOP-.028),rot,form=('筒','软')[r%2],tone=r%2,tilt=(-.08,.05),lod=.4 if r<8 else .15)
    if kind=='礼':return PH.fedora((x,y,TOP+.002),rot,tone=r%2,tilt=(.05,-.06),lod=.25)
    if kind=='巾':return Q.put('围巾',Q.SCF[r%3],(x,y,TOP),(0,0,rot))
    if kind=='套':return Q.put('手套',Q.GLV[r%2],(x,y-.004,TOP+.004),(.05,0,rot))
    if kind=='叠':Q.put('叠大衣',Q.PILE[r%3],(x,y+.33,.457),(0,0,rot));return Q.put('帽',Q.MINK[0] if r%2 else Q.FED,(x,y+.31,.60),(.05,.04,rot*3))
    if kind=='包':return Q.put('手提包',Q.BAG,(x,y+.28,.457),(-.12,0,rot))
for a in (('貂', 1, -2.25, 2.19, -1),('衣', 1, -3.08, -0.02, -1),('叠', 1, -3.17, 0.03),('巾', 1, -4.06, 0.02, -1),('叠', 1, -4.77, -0.18),('礼', 1, 3.12, 0.38, -1),
          ('貂', 1, 3.95, 4.66, 1),('衣', 1, 4.74, 0.07, -1),('叠', 1, 4.74, 0.19),('珠', 2, -2.26, 0.06, -1),('包', 2, -3.12, 0.19),('巾', 2, -3.91, 0.02, 1),
          ('叠', 2, -3.82, -0.01),('衣', 2, -4.79, 0.05, 1),('叠', 2, -4.71, -0.08),('珠', 2, 1.66, 0.03, 1),('叠', 2, 1.58, -0.13),('叠', 2, 2.3, -0.11),
          ('貂', 2, 3.06, 3.3, 1),('珠', 2, 3.99, -0.06, -1),('叠', 2, 4.03, -0.24),('衣', 2, 4.83, -0.05, -1),('貂', 3, -2.4, 3.71, -1),('珠', 3, -3.96, -0.03, 1),
          ('衣', 3, -4.64, -0.07, -1),('包', 3, -4.73, -0.25),('衣', 3, 1.47, -0.03, -1),('叠', 3, 1.49, -0.18),('珠', 3, 2.29, -0.03, -1),('叠', 3, 2.39, -0.02),
          ('衣', 3, 3.15, -0.1, 1),('巾', 3, 3.94, 0.0, -1),('衣', 3, 4.76, 0.01, -1),('叠', 4, -1.5, 0.2),('衣', 4, -2.32, 0.01, 1),('衣', 4, -3.88, -0.02, -1),
          ('叠', 4, -3.91, -0.24),('衣', 4, -4.64, -0.06, 1),('衣', 4, 2.32, -0.07, -1),('叠', 4, 2.34, 0.2),('貂', 4, 3.23, 3.92, -1),('珠', 4, 3.86, 0.05, -1),
          ('包', 4, 4.65, -0.05),('叠', 5, -1.75, 0.05),('巾', 5, -2.34, 0.03, 1),('礼', 5, -3.11, 0.79, -1),('衣', 5, -4.0, 0.06, -1),('叠', 5, -4.9, 0.0),
          ('衣', 5, 1.61, 0.01, -1),('包', 5, 1.58, -0.02),('貂', 5, 3.25, 3.19, -1),('礼', 5, 4.02, 4.66, -1),('叠', 5, 4.04, -0.19),('巾', 5, 4.64, 0.01, 1),
          ('礼', 6, -1.46, 1.49, 1),('叠', 6, -1.45, 0.03),('貂', 6, -3.18, 3.07, 1),('貂', 6, -3.96, 5.65, 1),('衣', 6, -4.84, -0.01, 1),('叠', 6, -4.88, 0.09),
          ('衣', 6, 1.53, -0.05, -1),('巾', 6, 2.27, 0.04, -1),('叠', 6, 2.36, -0.14),('珠', 6, 3.26, -0.0, -1),('叠', 6, 3.36, -0.05),('珠', 6, 3.93, -0.1, 1),
          ('包', 6, 3.92, 0.1),('貂', 6, 4.72, 1.77, -1),('叠', 6, 4.82, -0.2),('衣', 7, -1.49, 0.07, 1),('珠', 7, -3.26, 0.01, 1),('衣', 7, -3.85, 0.05, 1),
          ('衣', 7, -4.69, -0.1, 1),('叠', 7, -4.78, 0.18),('衣', 7, 1.54, 0.01, 1),('巾', 7, 2.24, 0.11, -1),('叠', 7, 2.18, -0.09),('套', 7, 3.1, -0.05, -1),
          ('叠', 7, 3.2, -0.23),('貂', 7, 3.83, 5.87, 1),('叠', 7, 3.76, 0.16),('貂', 7, 4.73, 5.01, 1),('衣', 8, -1.5, -0.06, -1),('巾', 8, -2.4, -0.02, 1),
          ('衣', 8, -3.23, 0.03, 1),('巾', 8, -3.84, -0.03, 1),('衣', 8, -4.8, -0.08, 1),('衣', 8, 2.36, 0.11, 1),('叠', 8, 2.26, -0.06),('貂', 8, 3.14, 1.21, -1),
          ('叠', 8, 3.07, 0.04),('衣', 8, 3.92, 0.03, -1),('套', 8, 4.76, 0.04, 1),('貂', 9, -1.6, 1.71, -1),('包', 9, -1.52, 0.06),('包', 9, -2.36, 0.03),
          ('衣', 9, -3.23, 0.04, -1),('叠', 9, -3.3, -0.07),('礼', 9, -4.78, 4.08, 1),('叠', 9, -4.72, 0.12),('貂', 9, 1.55, 3.96, -1),('套', 9, 3.09, -0.06, 1),
          ('貂', 9, 3.92, 4.1, -1),('衣', 9, 4.78, -0.08, 1),('礼', 10, -1.6, 0.8, 1),('叠', 10, -1.5, -0.2),('貂', 10, -2.28, 4.25, 1),('衣', 10, -3.14, 0.09, -1),
          ('叠', 10, -3.05, -0.24),('衣', 10, -4.74, -0.07, -1),('叠', 10, -4.81, 0.01),('衣', 10, 1.66, 0.08, 1),('衣', 10, 2.4, 0.1, 1),('叠', 10, 2.3, -0.0),
          ('衣', 10, 3.14, -0.09, 1),('叠', 10, 3.21, -0.25),('叠', 10, 4.05, 0.2),('珠', 10, 4.7, -0.03, -1),('叠', 10, 4.75, 0.18),('衣', 11, -1.5, 0.04, -1),
          ('叠', 11, -1.51, -0.09),('套', 11, -3.04, -0.02, -1),('套', 11, -3.84, -0.01, -1),('衣', 11, -4.7, 0.1, -1),('叠', 11, -4.73, -0.1),('包', 11, 1.56, -0.01),
          ('衣', 11, 2.39, 0.03, -1),('叠', 11, 2.4, -0.02),('套', 11, 3.11, -0.02, -1),('叠', 11, 3.08, -0.2),('衣', 11, 3.89, 0.02, -1),('珠', 11, 4.73, 0.01, 1),
          ('叠', 11, 4.73, 0.04),('巾', 12, -1.52, 0.01, -1),('叠', 12, -1.54, 0.07),('衣', 12, -2.33, 0.08, -1),('叠', 12, -2.29, 0.2),('礼', 12, -3.14, 0.0, 1),
          ('貂', 12, -4.05, 2.81, 1),('叠', 12, -4.11, -0.17),('衣', 12, -4.86, 0.08, 1),('叠', 12, -4.96, -0.19),('衣', 12, 1.57, 0.05, -1),('貂', 12, 2.36, 4.58, -1),
          ('包', 12, 2.45, -0.15),('包', 12, 3.05, -0.02),('巾', 12, 4.06, 0.09, 1),('衣', 12, 4.76, -0.02, 1),('叠', 12, 4.76, 0.09),('衣', 13, -1.53, 0.04, 1),
          ('叠', 13, -1.49, 0.11),('珠', 13, -2.32, -0.12, 1),('衣', 13, -3.15, 0.11, 1),('貂', 13, -3.88, 1.59, 1),('包', 13, -3.88, -0.16),('珠', 13, -4.68, 0.04, -1),
          ('衣', 13, 1.44, 0.02, 1),('叠', 13, 1.38, -0.03),('衣', 13, 2.4, -0.09, -1),('衣', 13, 3.11, 0.1, 1),('包', 13, 3.15, 0.17),('貂', 13, 4.07, 0.65, -1),
          ('叠', 13, 4.05, 0.19),('套', 13, 4.76, -0.03, 1),('衣', 14, -1.53, -0.01, 1),('衣', 14, -2.34, 0.06, 1),('叠', 14, -2.39, 0.06),('珠', 14, -3.13, -0.01, -1),
          ('包', 14, -3.21, 0.05),('衣', 14, -3.92, 0.11, -1),('包', 14, -3.88, 0.21),('套', 14, -4.7, 0.02, -1),('叠', 14, -4.78, 0.11),('套', 14, 1.54, 0.07, 1),
          ('貂', 14, 2.26, 0.05, 1),('礼', 14, 3.22, 1.97, 1),('礼', 14, 4.02, 3.07, 1),('衣', 14, 4.69, -0.11, 1),('叠', 14, 4.77, 0.24),('衣', 15, -1.49, -0.1, 1),
          ('衣', 15, -2.46, -0.09, 1),('套', 15, -3.19, 0.08, -1),('衣', 15, -3.9, -0.06, 1),('衣', 15, -4.68, -0.06, -1),('包', 15, -4.74, -0.22),('衣', 15, 1.49, 0.01, -1),
          ('衣', 15, 2.47, -0.01, -1),('衣', 15, 3.25, -0.05, -1),('包', 15, 3.34, 0.04),('珠', 15, 4.05, 0.09, 1),('巾', 15, 4.82, -0.12, 1),('叠', 15, 4.78, -0.23),
          ('衣', 16, -1.67, 0.06, -1),('珠', 16, -2.43, -0.03, 1),('叠', 16, -2.37, 0.02),('衣', 16, -3.05, -0.03, -1),('衣', 16, -3.85, 0.05, 1),('珠', 16, -4.79, -0.11, 1),
          ('套', 16, 1.43, 0.07, -1),('叠', 16, 1.38, -0.25),('貂', 16, 2.45, 4.92, 1),('套', 16, 3.12, -0.09, -1),('包', 16, 4.07, 0.12),('珠', 16, 4.67, -0.08, -1)):rail(*a)

H.pew_wood();H.lacquer(prints=0,scratches=0,dust=0,brush=0,peel=0,deep=1.,snow=[(1,.85),(60,.6),(150,.25),(240,0.),(N,0.)],drops=.7)

S.view_settings.look='AgX - Medium High Contrast'
sun=D.objects['太阳'];sun.rotation_mode='XYZ';sun.rotation_euler=(pi/2-math.atan(3.25/9),0,-.012);key(sun.data,'energy',[(1,70),(40,26)])
for o in D.collections['街道'].objects:o.visible_shadow=False
def spot(n,loc,to,keys,col,deg,blend,rad,recv=None):
    l=D.lights.new(n,'SPOT');l.color=col;l.spot_size=math.radians(deg);l.spot_blend=blend;l.shadow_soft_size=rad
    o=D.objects.new(n,l);S.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler();key(l,'energy',keys)
    if recv is not None:o.light_linking.receiver_collection=recv
    return o
SHOU=D.collections.new('受侧光')
for o in CO.children_recursive:
    if o.type=='MESH' and not o.hide_render:SHOU.objects.link(o)
spot('寿字侧光',(-3.4,Y0+2.35,1.75),(-.16,Y0+1.08,.97),[(1,480),(16,420),(30,220),(46,0)],(1.,.70,.40),11,.55,.12,SHOU)

spot('窗光一_左',(-6.75,25.8,6.3),(-.9,24.3,1.1),[(1,0),(30,2600),(60,5600),(196,5600),(246,0)],(1.,.80,.56),30,.45,.05)
spot('窗光一_右',(6.75,29.2,6.2),(1.0,27.7,.8),[(1,0),(204,0),(252,5000),(330,5200),(540,4800)],(1.,.80,.56),22,.45,.05)
def gobo(l,n,seed):
    """render script"""
    l.use_nodes=True;t=l.node_tree;t.nodes.clear();g=H._N.__new__(H._N);g.m=l;g.t=t;g.N=t.nodes;g.L=t.links
    v=g.n('TexCoord','Normal');sep=lambda k:g.n('SeparateXYZ',k,{0:v});z=sep(2);uv=g.n('CombineXYZ',0,{0:g.math('DIVIDE',sep(0),z),1:g.math('DIVIDE',sep(1),z),2:seed})
    def vor(feat,out):
        k=g.N.new('ShaderNodeTexVoronoi');k.voronoi_dimensions='2D';k.feature=feat;k.inputs['Scale'].default_value=n;g.L.new(uv,k.inputs['Vector']);return k.outputs[out]
    c=g.n('SeparateColor',0,{0:vor('F1','Color')});k=g.N.new('ShaderNodeValToRGB');k.color_ramp.interpolation='CONSTANT';E=k.color_ramp.elements
    cols=[(0,(1.,.62,.24)),(.26,(.75,.05,.03)),(.44,(.06,.13,.72)),(.62,(1.,.80,.50)),(.80,(.10,.38,.16)),(.90,(.85,.36,.07))]
    E[0].position,E[0].color=0,(*cols[0][1],1);E[1].position,E[1].color=cols[1][0],(*cols[1][1],1)
    for q,col in cols[2:]:E.new(q).color=(*col,1)
    g.L.new(c,k.inputs[0]);lead=g.rng(vor('DISTANCE_TO_EDGE','Distance'),.03,.07)
    e=g.N.new('ShaderNodeEmission');g.L.new(k.outputs[0],e.inputs[0]);g.put(e.inputs[1],lead);o=g.N.new('ShaderNodeOutputLight');g.L.new(e.outputs[0],o.inputs[0])
gobo(D.lights['窗光一_左'],17,3.);gobo(D.lights['窗光一_右'],22,8.)

for sg,ks in((-1,[(1,0),(36,0),(64,900),(300,900),(326,0)]),(1,[(1,0),(36,0),(64,420),(180,520),(214,900),(300,700),(326,0)])):
    o=spot('窗光一漆'+('左' if sg<0 else '右'),(sg*5.2,25.6,2.35),(sg*.2,25.4,.85),ks,(1.,.62,.40),60,.6,.5,SHOU);o.visible_glossy=False
look.lowkey(key=['太阳','寿字侧光','窗光一'],fill=0.)
CL=DC.candle_life(1.)

sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'../21-02'))
import aisle_candles as AC
AC.build(rows=range(3,24,2),wind=lambda y:-60,energy=5.5)
for o in D.objects:
    if o.name.startswith('过道烛光'):
        for fc in o.data.animation_data.action.layers[0].strips[0].channelbags[0].fcurves:
            for k in fc.keyframe_points:k.co.y*=lerp([(1,1.),(34,.52),(70,.36),(120,.32)],k.co.x)
            fc.update()
for o in CL['灯']:o.data.energy*=.6

for i,o in enumerate(o for o in D.objects if o.name.startswith('吊灯_')):
    b=o.location.copy();h=14.45-b.z
    for f in range(1,N+1,5):
        ax=.0065*sin(2*pi*f/172+i*.9);ay=.004*sin(2*pi*f/178+i*1.7);o.location=b+Vector((h*ay,h*ax,0));o.rotation_euler.x=ax;o.rotation_euler.y=-ay
        o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_euler',frame=f)

def rope():
    lid=D.objects['寿板_盖'];M=CO.matrix_world.inverted()@lid.matrix_world;Mi=M.inverted();L=-.70
    prof=[]
    for k in range(61):
        a=pi*k/60;d=Vector((-cos(a),0,sin(a)));ok,p,n,i=lid.ray_cast(Mi@(Vector((0,L,.60))+d*1.5),(Mi.to_3x3()@-d).normalized());q=M@p if ok else Vector((-.40*cos(a),L,.60))
        prof.append((q,d))
    prof=[(q,d) for q,d in prof if q.z>.56]
    prof=[(Vector((prof[0][0].x-.05,L,.30)),prof[0][1])]+prof+[(Vector((prof[-1][0].x+.05,L,.30)),prof[-1][1])]
    P=[prof[0][0]]
    fine=[]
    for a,b in zip(prof,prof[1:]):
        n=max(1,int((b[0]-a[0]).length/.006))
        for k in range(n):fine.append((a[0].lerp(b[0],k/n),a[1].lerp(b[1],k/n)))
    tot=len(fine)
    def shape(sl):
        out=[]
        for k,(p,d) in enumerate(fine):
            u=k/tot;b1=math.exp(-((u-.66)/.085)**2);b2=math.exp(-((u-.36)/.10)**2)
            out.append(p+d*(.0085+sl*(.050*b1+.016*b2))+Vector((0,sl*(.075*sin(u*7.5)*sin(pi*u)-.03*b1),0)))
        return out
    def mesh(c):
        V=[];F=[];ns=8
        for st in range(3):
            C=[]
            for k,p in enumerate(c):
                t=(c[min(k+1,len(c)-1)]-c[max(k-1,0)]).normalized();e=Vector((0,1,0));e=(e-t*e.dot(t)).normalized();q=t.cross(e);a=k*.42+st*2*pi/3
                C.append((p+(e*cos(a)+q*sin(a))*.0052,e,q))
            b=len(V)
            for p,e,q in C:V+=[p+(e*cos(2*pi*j/ns)+q*sin(2*pi*j/ns))*.0056 for j in range(ns)]
            F+=[(b+k*ns+j,b+k*ns+(j+1)%ns,b+(k+1)*ns+(j+1)%ns,b+(k+1)*ns+j) for k in range(len(C)-1) for j in range(ns)]
        return V,F
    V0,F=mesh(shape(0));V1,_=mesh(shape(1));o=D.objects.new('横绳',Q.me('横绳',V0,F,D.materials['粗麻绳']));Q.COL.objects.link(o);o.parent=CO
    o.shape_key_add(name='紧');k=o.shape_key_add(name='松')
    for i,v in enumerate(V1):k.data[i].co=v
    for f in range(D1-1,N+1):
        k.value=max(0,ease(f,D1,D1+9,.25)+ring(f,D1+9,.10,8,6));k.keyframe_insert('value',frame=f)
BR=P21.bier((0,27.9,0));P21.wind(BR,[(1,.0),(D1-1,.0),(D1+2,.16),(D1+7,-.05),(D1+13,.05),(D1+24,.0),(N,.0)])
S.frame_set(1);rope()

T.speak('甲','那到底是什么？',en='What the hell is that?',start=60,dur=52)
T.speak('乙','是中国的。',en="It's Chinese.",start=120,dur=48)
T.speak('甲','那是真金吗？',en='Is that real gold?',start=180,dur=54)
T.speak('甲','Mel 改当中国人了？',en='Mel went Chinese?',start=243,dur=56)
T.speak('墨镜','这是在表明立场。跟关税有关系。',en="It's a statement. It's about tariffs.",start=299,dur=86)
T.speak('88岁老人','多少钱？',en='How much?',start=385,dur=46)
T.speak('Paul','你买不到的。要排队。',en="You can't get one. There's a waiting list.",start=440,dur=78)

look.wear(1.0,skip=('HERO','漆','金箔','杉木','貂','皮帽','帽','眼镜','镜片','旧金亮','石榴','火','焰','彩窗','P21','绒'))
hz=look.haze(.0055,box=((-7,6,0),(7,30,14)))
Wp=lambda f,z:tuple(Vector(AT[f])*0+Vector(PT[f])+(Vector(AT[f])-Vector(PT[f])).normalized()*z)
look.camera(CAM,focus=[(1,Wp(1,1.12)),(24,Wp(24,.9)),*[(f,Wp(f,.46)) for f in range(60,271,6)],(286,(1.05,PY,.9)),(306,(1.0,PY,.9)),(324,(.36,27.75,.52)),(350,(.36,27.75,.52)),(376,(.5,PY,.80)),(540,(.41,PY+.03,.79))],depth=.30,frames=(1,N))

dg=bpy.context.evaluated_depsgraph_get
S.frame_set(505);C=CAM.matrix_world.translation.copy();fr=[CAM.matrix_world@x for x in CAM.data.view_frame(scene=S)];rr=[]
for u,t,far in((.60,.86,1.15),(.80,.90,1.5),(.27,.80,1.3)):
    p=fr[2]*(1-u)*(1-t)+fr[1]*u*(1-t)+fr[3]*(1-u)*t+fr[0]*u*t;d=(p-C).normalized();h,q,n,_,o,_=S.ray_cast(dg(),C,d)
    if not h or '寿板' not in o.name:print('@@烛影 没打在漆上',u,t,o and o.name);continue
    n=n if n.dot(d)<0 else -n;e=(d-2*d.dot(n)*n).normalized();rr.append(q+e*far);print('@@烛影',o.name,[round(x,2) for x in q],'→',[round(x,2) for x in rr[-1]])
fm=DC._flame_mesh()
for i,q in enumerate(rr):
    o=D.objects.new('漆里烛火',fm);S.collection.objects.link(o);o.location=q;o.visible_camera=o.visible_shadow=o.visible_diffuse=False;o.color=(1,1,1,1)
    def fl(f,i=i):
        k=noise.noise((f*.055,i*9.,3.));j=sum(math.exp(-(f-t)/14) for t in KN if f>=t);w=noise.noise((f*.33,i*5.,8.))
        return(.16*k+.35*j*w,1.5*(1+.10*k-.22*j*abs(w)))
    anim(o,'rotation_euler',1,lambda f:fl(f)[0],340,N,2)
    for ax in(0,1,2):anim(o,'scale',ax,lambda f,ax=ax:1.35 if ax<2 else fl(f)[1],340,N,2)
S.frame_set(1)
T.finish(CAM)
