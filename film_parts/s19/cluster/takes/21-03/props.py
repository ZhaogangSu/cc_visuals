"""render script"""
import sys,os
from kit21 import *
from mathutils import Matrix
import text3d as T
PI=math.pi
def mat(name,col,rough=.5,metal=0,emit=0,ecol=None,bump=0,bscale=200,coat=0,sheen=0,sss=0,trans=0,var=0,ior=None):
    m=D.materials.new('M01_'+name);m.use_nodes=True;nt=m.node_tree;b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');P=b.inputs
    P['Base Color'].default_value=(*col,1);P['Roughness'].default_value=rough;P['Metallic'].default_value=metal;P['Coat Weight'].default_value=coat
    P['Sheen Weight'].default_value=sheen;P['Sheen Roughness'].default_value=.45;P['Transmission Weight'].default_value=trans
    if ior:P['IOR'].default_value=ior
    if sss:P['Subsurface Weight'].default_value=sss;P['Subsurface Radius'].default_value=(.02,.008,.003);P['Subsurface Scale'].default_value=1
    if emit:P['Emission Color'].default_value=(*(ecol or col),1);P['Emission Strength'].default_value=emit
    if bump or var:
        tc=nt.nodes.new('ShaderNodeTexCoord');t=nt.nodes.new('ShaderNodeTexNoise');t.inputs['Scale'].default_value=bscale;t.inputs['Detail'].default_value=6;nt.links.new(tc.outputs['Object'],t.inputs['Vector'])
        if bump:
            u=nt.nodes.new('ShaderNodeBump');u.inputs['Strength'].default_value=bump;u.inputs['Distance'].default_value=.002;nt.links.new(t.outputs[0],u.inputs['Height']);nt.links.new(u.outputs[0],P['Normal'])
        if var:
            h=nt.nodes.new('ShaderNodeHueSaturation');h.inputs['Color'].default_value=(*col,1);mr=nt.nodes.new('ShaderNodeMapRange');mr.inputs[1].default_value=.3;mr.inputs[2].default_value=.7;mr.inputs[3].default_value=1-var;mr.inputs[4].default_value=1+var
            nt.links.new(t.outputs[0],mr.inputs[0]);nt.links.new(mr.outputs[0],h.inputs['Value']);nt.links.new(h.outputs[0],P['Base Color'])
    return m
def me(name,V,F,mats,idx=None,smooth=True):
    m=D.meshes.new(name);m.from_pydata([tuple(v) for v in V],[],F);m.update()
    for x in (mats if isinstance(mats,(list,tuple)) else [mats]):m.materials.append(x)
    if idx:m.polygons.foreach_set('material_index',idx)
    if smooth:m.polygons.foreach_set('use_smooth',[True]*len(m.polygons))
    return m
class G:
    """render script"""
    def __init__(s):s.V=[];s.F=[];s.I=[]
    def add(s,V,F,i=0,M=None):
        b=len(s.V);s.V+=[(M@Vector(v) if M else Vector(v)) for v in V];s.F+=[tuple(b+k for k in f) for f in F];s.I+=[i]*len(F);return s
    def lathe(s,prof,n=24,i=0,M=None):
        V=[(r*math.cos(2*PI*k/n),r*math.sin(2*PI*k/n),z) for r,z in prof for k in range(n)]
        F=[(a*n+k,a*n+(k+1)%n,(a+1)*n+(k+1)%n,(a+1)*n+k) for a in range(len(prof)-1) for k in range(n)];return s.add(V,F,i,M)
    def tube(s,pts,r,n=8,i=0,M=None,closed=False,flat=1.):
        P=[Vector(p) for p in pts];m=len(P);V=[];up=None
        for a in range(m):
            t=(P[(a+1)%m]-P[a-1]) if closed or 0<a<m-1 else (P[1]-P[0] if a==0 else P[-1]-P[-2]);t.normalize()
            if up is None:up=t.orthogonal().normalized()
            up=(up-t*up.dot(t)).normalized();q=t.cross(up);rr=r[a] if hasattr(r,'__len__') else r
            V+=[P[a]+rr*(up*math.cos(2*PI*k/n)+q*math.sin(2*PI*k/n)*flat) for k in range(n)]
        F=[(a*n+k,a*n+(k+1)%n,((a+1)%m)*n+(k+1)%n,((a+1)%m)*n+k) for a in range(m if closed else m-1) for k in range(n)]
        if not closed:F+=[tuple(range(n))[::-1],tuple((m-1)*n+k for k in range(n))]
        return s.add(V,F,i,M)
    def ball(s,c,r,i=0,n=10,sz=1.,M=None):
        pr=[(max(1e-5,r*math.sin(PI*k/n)),-r*sz*math.cos(PI*k/n)) for k in range(n+1)];m=Matrix.Translation(c);return s.lathe(pr,n+2,i,(M@m) if M else m)
    def box(s,c,d,i=0,M=None,bev=0):
        x,y,z=[v/2 for v in d];V=[(a*x,b*y,e*z) for e in(-1,1) for a,b in((-1,-1),(1,-1),(1,1),(-1,1))]
        F=[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)];m=Matrix.Translation(c);return s.add(V,F,i,(M@m) if M else m)
    def done(s,name,mats,smooth=True):return me(name,s.V,s.F,mats,s.I,smooth)
COL=D.collections.new('21-03_道具');S.collection.children.link(COL)
def put(name,data,loc,rot=(0,0,0),sc=1,parent=None):
    o=D.objects.new(name,data);COL.objects.link(o);o.location=loc;o.rotation_euler=rot;o.scale=(sc,)*3 if not hasattr(sc,'__len__') else sc;o.parent=parent;return o
def bev(o,w=.0015,s=2):
    m=o.modifiers.new('b','BEVEL');m.width=w;m.segments=s;m.limit_method='ANGLE';return o

wool=mat('黑呢',(.016,.015,.016),.92,sheen=.55,bump=.6,bscale=420,var=.3)
wool2=mat('炭灰呢',(.045,.045,.05),.92,sheen=.5,bump=.6,bscale=420,var=.3)
wool3=mat('驼呢',(.20,.115,.052),.9,sheen=.5,bump=.6,bscale=420,var=.2)
satin=mat('里子',(.10,.012,.018),.32,sheen=.4);btn=mat('扣子',(.012,.010,.009),.25,coat=.5)
fur=mat('貂毛',(.040,.021,.012),.42,sheen=.8);furin=mat('貂底',(.012,.007,.005),1)
leather=mat('黑皮',(.013,.011,.010),.38,bump=.5,bscale=260);brown=mat('棕皮',(.09,.035,.014),.42,bump=.5,bscale=260)
gold=mat('旧金',(.72,.46,.16),.28,1,bump=.1,bscale=90);silver=mat('银',(.62,.6,.56),.26,1,bump=.1,bscale=90)
ebony=mat('黑檀',(.012,.009,.008),.2,coat=.6);wood=mat('拐杖木',(.13,.05,.02),.3,coat=.5,var=.3,bscale=30)
bead=mat('珠',(.05,.008,.006),.18,coat=.7);bead2=mat('珍珠',(.72,.66,.58),.22,coat=.6);glass=mat('镜片',(.95,.97,.97),.02,trans=1,ior=1.35)
paper=mat('纸',(.70,.64,.53),.8,bump=.2,bscale=120,var=.05);ink=mat('墨',(.012,.012,.016),.6);gilt=mat('烫金',(.75,.48,.15),.3,1)
felt=mat('礼帽呢',(.03,.028,.028),.95,sheen=.4,bump=.4,bscale=500);ribbon=mat('帽带',(.008,.008,.009),.45);plaid=mat('围巾',(.16,.014,.016),.95,sheen=.4,bump=.8,bscale=300,var=.35)
wax=mat('蜡烛',(.80,.66,.42),.42,sss=.55,emit=.10,ecol=(1,.38,.10));wick=mat('芯',(.01,.008,.006),1)

def coat(seed,mt,wd=.60,rear=.40,front=.30,lining=True):
    """render script"""
    r=random.Random(seed);g=G();ph=[r.uniform(0,6.28) for _ in range(6)];NU,NV=54,60
    def sheet(off,rr,ff,x0,x1,i,rag=0):
        A=rr+ff+.10;V=[];F=[]
        for b in range(NV+1):
            s=A*b/NV
            for a in range(NU+1):
                u=a/NU;x=x0+(x1-x0)*u;rl=rr+rag*math.sin(u*3+ph[0])+.012*math.sin(u*11+ph[1]);s2=s*(rl+ff+.10)/A
                if s2<rl:d=rl-s2;y=-.048-off;z=-d
                elif s2<rl+.10:t=(s2-rl)/.10*PI;y=-math.cos(t)*(.048+off);z=math.sin(t)*(.010+off);d=0
                else:d=s2-rl-.10;y=.050+off+.20*d;z=-d
                k=min(1,d/.16);fold=.013*math.sin(u*17+ph[2]+d*3)+.009*math.sin(u*31+ph[3]-d*5)+.02*noise.noise((u*3,d*4,seed+.3))
                y+=(-abs(fold)-.004 if s2<rl else abs(fold))*k*(1.6 if s2<rl else .8);x+=(.03*(u-.5)*-1*k+.012*noise.noise((u*2,d*5,seed+4.)))*k
                z+=.004*noise.noise((u*9,s*9,seed+9.));V.append((x,y,z))
        F=[(b*(NU+1)+a,b*(NU+1)+a+1,(b+1)*(NU+1)+a+1,(b+1)*(NU+1)+a) for b in range(NV) for a in range(NU)];g.add(V,F,i)
    sheet(0,rear-.035,front,-wd/2+.012,wd/2-.02,1 if lining else 0);sheet(.010,rear,front-.03,-wd/2,wd/2,0,.018);sheet(.019,rear-.13,front-.08,-wd/2+.02,wd*.16,0,.03)

    sx=wd*.30;L=rear+.05;pts=[(sx+.012*math.sin(t*5+ph[4]),(.02-.115*min(1,t*3)) if t<.33 else -.095-.012*math.sin(t*6),.030*(1-min(1,t*3))**.5 -L*max(0,t-.12)/.88) for t in[k/22 for k in range(23)]]
    g.tube(pts,[.060-.012*k/22+.004*math.sin(k*1.7+ph[5]) for k in range(23)],16,0,flat=.42)
    for k in range(3):g.lathe([(0.0001,.0),(.0085,.0),(.0095,.002),(.0085,.0042),(.005,.0034),(.0001,.0034)],14,2,Matrix.Translation((sx-.03,-.128,-L*.99+.035+.022*k))@Matrix.Rotation(PI/2,4,'X'))
    m=g.done(f'大衣{seed}',[mt,satin,btn]);return m
COATS=[coat(1,wool),coat(2,wool,.56,.46,.26),coat(3,wool2,.62,.36),coat(4,wool,.52,.31,.34),coat(5,wool3,.58,.42)]
def minkhat(seed,nh=26000):
    r=random.Random(seed);g=G();prof=[(.104,-.005),(.121,.0),(.131,.02),(.134,.045),(.130,.066),(.121,.072),(.117,.085),(.118,.105),(.108,.124),(.078,.134),(.035,.131),(.0001,.128)]
    g.lathe(prof,40,1);seg=[];tot=0
    for a,b in zip(prof[1:],prof[2:]):
        ar=math.hypot(b[0]-a[0],b[1]-a[1])*(a[0]+b[0]);tot+=ar;seg.append((tot,a,b))
    V=[];F=[]
    for _ in range(nh):
        q=r.random()*tot;_,a,b=next(x for x in seg if x[0]>=q);t=r.random();rr=a[0]+(b[0]-a[0])*t;z=a[1]+(b[1]-a[1])*t;th=r.uniform(0,2*PI)
        e=Vector((math.cos(th),math.sin(th),0));n=(e*(b[1]-a[1])+Vector((0,0,1))*(a[0]-b[0])).normalized();p=e*rr+Vector((0,0,z));sw=e.cross(Vector((0,0,1)))
        clump=noise.noise((th*3.1,z*42,seed));d=(n*.75+sw*(.55+.5*clump)+Vector((0,0,-.35))+Vector((r.gauss(0,.22),r.gauss(0,.22),r.gauss(0,.22)))).normalized();ln=r.uniform(.014,.026);w=d.cross(n).normalized()*r.uniform(.00035,.0006)
        i=len(V);V+=[p-w,p+w,p+d*ln*.6+w*.7-n*.001,p+d*ln-n*.004];F+=[(i,i+1,i+2),(i,i+2,i+3)]
    g.add(V,F,0);return g.done(f'貂皮帽{seed}',[fur,furin])
MINK=[minkhat(1),minkhat(2,20000)]
def fedora():
    g=G();n=48
    def ring(rx,ry,z,fn=None):return [(rx*math.cos(2*PI*k/n),ry*math.sin(2*PI*k/n),z+(fn(2*PI*k/n) if fn else 0)) for k in range(n)]
    curl=lambda a:.018*abs(math.cos(a))**2-.010*max(0,math.sin(a)*-1)
    rs=[ring(.132,.165,.002,curl),ring(.134,.167,.005,curl),ring(.115,.145,.004,lambda a:.4*curl(a)),ring(.093,.117,.006),ring(.090,.113,.03),ring(.087,.108,.06),ring(.080,.100,.09),ring(.066,.088,.108)]
    V=[p for x in rs for p in x];V+=[(x*.7,y*.8,.108-.022*(1-abs(x)/.066)-.004) for x,y,_ in rs[-1]];V.append((0,0,.085))
    F=[(a*n+k,a*n+(k+1)%n,(a+1)*n+(k+1)%n,(a+1)*n+k) for a in range(8) for k in range(n)]+[(8*n+k,8*n+(k+1)%n,9*n) for k in range(n)]
    g.add(V,F,0);g.add([p for x in(ring(.0945,.1185,.007),ring(.0915,.1145,.034)) for p in x],[(k,(k+1)%n,n+(k+1)%n,n+k) for k in range(n)],1);g.box((-.094,0,.021),(.006,.03,.022),1);return g.done('礼帽',[felt,ribbon])
FED=fedora()
def cane(mt,hd,seed):
    """render script"""
    g=G();r=.040;arc=[(-r*math.cos(a)*1.0,0,.012+r*math.sin(a)) for a in[PI*k/14 for k in range(15)]];pts=[(-r,0,-.045),(-r,0,-.015)]+arc+[(r,0,-z) for z in(.02,.06,.1,.3,.5,.72,.80)]
    g.tube(pts[:18],.0115,14,1);g.tube(pts[17:],[.0112,.0110,.0108,.0106,.010,.0092,.0088,.0086][-len(pts[17:]):],14,0);g.lathe([(.0001,-.845),(.013,-.845),(.0135,-.80),(.0088,-.792)],14,2,Matrix.Translation((r,0,0)));g.lathe([(.0128,-.055),(.0135,-.05),(.0135,-.035),(.0128,-.03)],14,3,Matrix.Translation((r,0,0)));return g.done(f'拐杖{seed}',[mt,hd,ribbon,gold])
CANES=[cane(ebony,ebony,1),cane(wood,wood,2),cane(ebony,silver,3)]
def rosary(mt,seed):
    """render script"""
    r=random.Random(seed);g=G();W=.030;H=.27;pts=[]
    for k in range(61):
        t=k/60*2*PI;x=W*math.sin(t)*(1.0+.25*math.cos(t));z=-H/2-H/2*math.cos(t);y=-.012-.004*math.sin(t*2)
        if z>-.035:u=(z+.035)/.035;y+=.055*u;z=-.035+.047*math.sin(u*PI/2)
        pts.append((x,y,z))
    pts=pts[:-1];pts=pts[30:]+pts[:30];g.tube(pts,.0007,5,1,closed=True)
    for k,p in enumerate(pts):g.ball(p,.0062 if k%11==5 else .0046,2 if k%11==5 else 0,8)
    z0=min(p[2] for p in pts);g.lathe([(.0001,-.0014),(.010,-.0014),(.011,0),(.010,.0014),(.0001,.0014)],18,1,Matrix.Translation((0,-.014,z0-.012))@Matrix.Rotation(PI/2,4,'X'))
    g.tube([(0,-.014,z0-.02),(0,-.014,z0-.085)],.0007,5,1)
    for k in range(4):g.ball((0,-.014,z0-.030-.014*k),.0046,0,8)
    c=z0-.105;g.box((0,-.014,c),(.0065,.0035,.046),1);g.box((0,-.014,c+.008),(.028,.0035,.0065),1)
    for q in((.014,c+.008),(-.014,c+.008),(0,c+.024),(0,c-.024)):g.ball((q[0],-.014,q[1]),.0042,1,8)
    return g.done(f'念珠{seed}',[mt,silver,gold])
ROS=[rosary(bead,1),rosary(bead2,2),rosary(ebony,3)]
def glove(mt,seed):
    """render script"""
    r=random.Random(seed);g=G()
    def fin(p,q,w,h=.42):
        P=[Vector(p).lerp(Vector(q),t) for t in[k/9 for k in range(10)]]
        for k,v in enumerate(P):v.z+=.004*math.sin(k*.9+seed+w*300);v.y+=.003*math.sin(k*.6+w*500)
        g.tube(P,[w*(.96 if k<8 else .82 if k==8 else .35) for k in range(10)],12,0,flat=1.) if 0 else g.add(*flatten(P,w,h),0)
    def flatten(P,w,h):
        n=12;V=[]
        for k,v in enumerate(P):
            t=(P[min(k+1,9)]-P[max(k-1,0)]).normalized();q=Vector((-t.y,t.x,0)).normalized();ww=w*(1 if k<8 else .8 if k==8 else .3);V+=[v+q*ww*math.cos(2*PI*a/n)+Vector((0,0,1))*ww*h*math.sin(2*PI*a/n) for a in range(n)]
        F=[(k*n+a,k*n+(a+1)%n,(k+1)*n+(a+1)%n,(k+1)*n+a) for k in range(9) for a in range(n)]+[tuple(range(n))[::-1],tuple(9*n+a for a in range(n))];return V,F
    g.add(*flatten([Vector((-.13+.16*k/9,.0,.010+.002*math.sin(k))) for k in range(10)],.046,.24),0)
    for y,a,l,z in((.032,.10,.070,.010),(.011,.02,.082,.012),(-.011,-.05,.076,.010),(-.031,-.16,.060,.008)):fin((.012,y,z),(.012+l*math.cos(a),y+l*math.sin(a),z+r.uniform(-.004,.006)),.0115)
    fin((-.075,.035,.010),(-.018,.078,.012),.0125);g.add(*flatten([Vector((-.135+.012*k/9,0,.010)) for k in range(10)],.049,.27),1)
    for y in(-.012,0,.012):g.tube([(-.05,y,.0215),(-.02,y,.0218),(.005,y,.020)],.0011,5,0)
    return g.done(f'手套{seed}',[mt,ribbon])
GLV=[glove(leather,1),glove(brown,2)]
def glasses(mt,seed):
    g=G()
    for s in(-1,1):
        P=[(s*.034+.024*math.cos(a)*(1+.05*math.cos(2*a)),0,.022+.019*math.sin(a)) for a in[2*PI*k/28 for k in range(28)]];g.tube(P,.0014,7,0,closed=True)
        g.add([(p[0],0,p[2]) for p in P],[tuple(range(28))],1);g.tube([(s*.058,0,.030),(s*.064,.004,.030),(s*.066,.03,.029),(s*.05,.10,.018),(s*.045,.125,.004)],.0014,6,0);g.ball((s*.010,.006,.016),.003,1,6)
    g.tube([(-.011,0,.028),(-.004,-.002,.032),(.004,-.002,.032),(.011,0,.028)],.0013,6,0);return g.done(f'眼镜{seed}',[mt,glass])
SPEC=[glasses(gold,1),glasses(ebony,2)]
def bag():
    g=G();n=20;V=[];F=[]
    for k in range(9):
        t=k/8;w=.155-.02*t;d=.055*(1-.55*t**1.5);z=.19*t
        for a in range(n):
            c,s=math.cos(2*PI*a/n),math.sin(2*PI*a/n);V.append((w*math.copysign(abs(c)**.35,c),d*math.copysign(abs(s)**.5,s),z+.006*math.sin(a*2)*t))
    F=[(k*n+a,k*n+(a+1)%n,(k+1)*n+(a+1)%n,(k+1)*n+a) for k in range(8) for a in range(n)]+[tuple(8*n+a for a in range(n))];g.add(V,F,0)
    g.tube([(-.13,0,.19),(.13,0,.19)],.006,10,1);g.ball((-.008,0,.202),.008,1,8);g.ball((.010,0,.202),.008,1,8);g.tube([(-.09+.18*k/16,.0+.02*math.sin(k),.19+.12*math.sin(PI*k/16)) for k in range(17)],.0055,8,0);return g.done('手提包',[leather,gold])
BAG=bag()
def pile(mt,seed):
    """render script"""
    g=G();n=26
    for l in range(4):
        V=[];rx,ry=.20-.008*l,.155-.006*l;z0=.034*l
        for j,(q,z) in enumerate(((.92,.0),(1,.008),(1,.026),(.90,.036),(.45,.040),(.01,.041))):
            for a in range(n):c,s=math.cos(2*PI*a/n),math.sin(2*PI*a/n);V.append((rx*q*math.copysign(abs(c)**.32,c)+.01*noise.noise((a*.4,l,seed)),ry*q*math.copysign(abs(s)**.32,s)+.012*noise.noise((a*.5,l+5,seed)),z0+z+.010*noise.noise((c*q*3,s*q*3,seed+l))))
        g.add(V,[(j*n+a,j*n+(a+1)%n,(j+1)*n+(a+1)%n,(j+1)*n+a) for j in range(5) for a in range(n)],0)
    return g.done(f'叠大衣{seed}',[mt])
PILE=[pile(wool,1),pile(wool2,2),pile(wool3,3)]
def scarf(seed,mt):
    r=random.Random(seed);g=G();W=.17;NU,NV=16,50;V=[]
    for b in range(NV+1):
        s=.80*b/NV
        for a in range(NU+1):
            u=a/NU
            if s<.36:y=-.052;z=-(.36-s);d=-z
            elif s<.46:t=(s-.36)/.1*PI;y=-math.cos(t)*.052;z=.014*math.sin(t);d=0
            else:d=s-.46;y=.055+.2*d;z=-d
            y+=(-1 if s<.4 else .7)*abs(.016*math.sin(u*13+seed)+.006*math.sin(u*23))*min(1,d/.1+.25);V.append(((u-.5)*W*(1-.25*min(1,d/.2)),y,z))
    g.add(V,[(b*(NU+1)+a,b*(NU+1)+a+1,(b+1)*(NU+1)+a+1,(b+1)*(NU+1)+a) for b in range(NV) for a in range(NU)],0)
    for a in range(0,NU+1):
        x,y,z=V[a]
        for k in range(2):g.tube([(x+.004*k,y,z),(x+.004*k+r.uniform(-.004,.004),y-.003,z-.05)],.0013,4,0)
    return g.done(f'围巾{seed}',[mt])
SCF=[scarf(1,plaid),scarf(2,wool3),scarf(3,bead2 and mat('米白围巾',(.55,.49,.40),.95,sheen=.4,bump=.8,bscale=300,var=.2))]
def tmesh(body,fn,size,mt,align='CENTER',ext=.0):
    c=D.curves.new('t','FONT');c.body=body;c.font=T.font(fn);c.size=size;c.align_x=align;c.extrude=ext;c.materials.append(mt);c.resolution_u=4;return c
def card(loc,rot,sc=1.):
    """render script"""
    e=put('弥撒卡',None,loc,rot,sc);W,H=.066,.110
    bev(put('卡纸',CARDM,(0,0,0),parent=e),.0004,1);put('卡字',CARDT[0],(0,.030,.0008),parent=e);put('卡字',CARDT[1],(0,.021,.0008),parent=e);put('卡字',CARDT[2],(0,.009,.0008),parent=e);return e
g=G();g.box((0,.055,0),(.066,.110,.0009),0);x,y=.0295,.0510
for a,b,c,d in((-x,x,-y,-y+.0008),(-x,x,y-.0008,y),(-x,-x+.0008,-y,y),(x-.0008,x,-y,y)):g.box(((a+b)/2,.055+(c+d)/2,.0006),(b-a,d-c,.0003),1)
g.box((0,.073,.0007),(.0034,.044,.0005),1);g.box((0,.080,.0007),(.022,.0034,.0005),1)
for k in range(12):a=2*PI*k/12+.26;g.box((0,0,0),(.0008,.007,.0004),1,Matrix.Translation((0,.080,.0007))@Matrix.Rotation(a,4,'Z')@Matrix.Translation((0,.0125,0)))
CARDM=g.done('弥撒卡',[paper,gilt],False);CARDT=[tmesh('Carmelo','NotoSerifSC-Bold.otf',.0100,ink),tmesh('Bonfiglio','NotoSerifSC-Bold.otf',.0100,ink),tmesh('1935 — 2026','NotoSerifSC-Regular.otf',.0066,ink)]
g=G();g.box((0,0,.014),(.115,.165,.022),0);g.box((0,0,.014),(.121,.170,.0012),1,Matrix.Translation((0,0,.012)));g.box((0,0,.014),(.121,.170,.0012),1,Matrix.Translation((0,0,-.012)));g.box((-.060,0,.014),(.002,.170,.026),1);g.box((0,.02,.0269),(.004,.07,.0004),2);g.box((0,.032,.0269),(.034,.004,.0004),2)
MISSAL=g.done('弥撒书',[paper,leather,gilt],False)

