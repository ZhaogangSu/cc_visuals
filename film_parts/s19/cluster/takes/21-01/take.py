"""render script"""
import sys,os;sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../lib'));from kit21 import *
import text3d as T,dress_church21 as DC,props21 as P21,hero21 as H21,p21_hats as PH,look
from mathutils import Matrix
N=360;setup(N)
R=random.Random(2101);TOP=1.056;PI=math.pi
exposure([(1,-1.0),(36,-.1),(70,.7),(260,.8),(300,.45),(360,.35)])

for n in('橡木门_左','橡木门_右'):D.objects[n].rotation_euler.z=0
cf=D.objects['COFFIN']
for o in [cf,*cf.children_recursive]:o.hide_render=True;o.hide_viewport=True
def off(*cs):
    for c in cs:
        for o in list(D.collections[c].all_objects):o.hide_render=True;o.hide_viewport=True
off('寿板_抬杠','街道','台阶','灯_太阳天空')

for o in D.collections['灯_彩窗'].objects:o.data.color=(.42,.62,1.);o.data.energy*=1.
for n in('楼厢下光','楼厢下光.001'):D.objects[n].data.energy=5
def nz(t,s):return noise.noise((t,s*7.31,.37))
for s in'左右':
    for i in range(7):
        la,li=D.objects[f'吊灯_{s}{i}'],D.objects[f'吊灯光_{s}{i}'];p0,l0=la.location.copy(),li.location.copy();r0=la.rotation_euler.copy();L=8.4
        k=R.uniform(0,9);w=2*PI/(5.8*30)
        for f in range(1,N+9,8):
            a=.011*math.sin(w*f+k);b=.007*math.sin(w*f*1.03+k*2)
            la.rotation_euler=(r0.x+a,r0.y+b,r0.z);d=Vector((-L*b,L*a,0));la.location=p0+d;li.location=l0+d
            la.keyframe_insert('rotation_euler',frame=f);la.keyframe_insert('location',frame=f);li.keyframe_insert('location',frame=f)
        e=li.data.energy*.30
        for f in range(1,N+5,4):li.data.energy=e*lerp([(1,.25),(100,1),(360,1)],f)*(1+.05*nz(f*.05,i+k));li.data.keyframe_insert('energy',frame=f)
for n in('祭坛射灯_左','祭坛射灯_右'):
    l=D.objects[n].data;e=l.energy;key(l,'energy',[(1,e*.02),(110,e*.06),(240,e*.08),(360,e*.10)])
l=D.objects['后殿灯槽'].data;key(l,'energy',[(1,l.energy*.1),(140,l.energy*.3),(360,l.energy*.5)])
DC.candle_life(1.)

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
COL=D.collections.new('21-01_道具');S.collection.children.link(COL)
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
wick=mat('芯',(.006,.005,.004),1,bump=1,bscale=1500);ember=mat('芯头',(.05,.01,.004),1,emit=5,ecol=(1,.16,.02))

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

H21.pew_wood()
if hasattr(H21,'carpet'):H21.carpet()
if hasattr(H21,'stone_floor'):H21.stone_floor()
RAIL={}
for s in'左右':
    for n in range(1,24):
        o=D.objects[f'长椅_{s}{n:02d}'];V=[o.matrix_world@v.co for v in o.data.vertices];t=[v.y for v in V if v.z>1.04];RAIL[s,n]=((min(t)+max(t))/2,min(v.x for v in V),max(v.x for v in V))

TAKEN=[];X=lambda n:RAIL['左',n][0]
def use(s,n,a,b):TAKEN.append((s,n,a,b))
def free(s,n,a,b):return not any(q==s and m==n and b>l and a<r for q,m,l,r in TAKEN)
def wave(n):return lerp([(1,-60),(13,36),(14,52),(15,88),(17,151),(18,162),(19,182),(21,222),(23,262)],n,False)
def topz(o):M=o.matrix_basis;return max((M@v.co).z for v in o.data.vertices)
def onrail(k,s,n,x,u=0,dx=0,rz=0,sx=1):
    y=RAIL[s,n][0];nr=s=='左' and n>=13 and x>-3.4
    if k=='大衣':DC.coat((x,y,TOP),0,'搭1' if int(u*97)%2 else '搭2',(0,0,1,0,0,2)[int(u*5.99)],sx<0,fuzz=nr);w=.33
    if k=='围巾':put(k,SCF[int(u*2.99)],(x,y,TOP),(0,0,rz));w=.10
    if k=='礼帽':PH.fedora((x,y,TOP+.002),rz,tone=int(rz*50)%2,tilt=(rz*.2,.05));w=.15
    if k=='手套':DC.gloves((x,y-.004,TOP+.002),rz,int(u<.35));w=.14
    use(s,n,x-w,x+w)

onrail('大衣','左',13,-1.98,.0,rz=.06);onrail('手套','左',14,-1.42,.6,rz=.22);onrail('大衣','左',14,-2.62,.5,rz=-.04,sx=-1)
ROSY=DC.rosary((-1.93,X(14),TOP),.05,'short',1);use('左',14,-2.03,-1.83);DC.swing(ROSY,50,.30)
onrail('围巾','左',15,-2.55,.2,rz=.05);onrail('手套','左',15,-1.50,.1,rz=-.3)
q=1.18;BK=DC.missal((-2.04,X(15)-.118+.12*math.cos(q),.806+.12*math.sin(q)),.05,2,red=False,tilt=q);use('左',15,-2.24,-1.84);DC.missal_close(BK,92)
onrail('大衣','左',16,-2.62,.7,rz=.05);onrail('围巾','左',16,-1.55,.9,rz=-.12);use('左',16,-2.3,-1.7)
CA=DC.cane_in_pew('左',16,-1.90,'黑檀',4);CA.data=H21._cane_me();CX=CA.location.x;DC.cane_tip(CA,115,dur=36)
ROS2=DC.rosary((-1.43,X(19),TOP),.08,'short',1);use('左',19,-1.62,-1.25);DC.swing(ROS2,254,.24);B2=DC.missal((-1.76,X(19)-.118+.12*math.cos(q),.806+.12*math.sin(q)),-.05,2,red=True,tilt=q);DC.missal_close(B2,254);DC.card((-1.57,X(19)-.095,.812),(PI/2-.30,0,.06))
HAT=PH.mink((CX+.165,X(17)+.008,TOP-.030),.6,form='筒',tone=0,tilt=(-.05,.03));use('左',17,CX-.06,CX+.32);PH.nudge(HAT,152,(.75,.65),ang=.30,keep=.5)
onrail('大衣','左',17,CX-.46,.3,rz=.03)
R2=DC.rosary((-1.52,X(18),TOP),-.1,'short',2);use('左',18,-2.25,-1.25);DC.swing(R2,160,.24);onrail('大衣','左',18,-2.62,.9,rz=-.05);GA,GB=DC.gloves((-1.83,X(18)+.004,TOP+.002),.15,0);onrail('手套','左',19,-2.45,.6,rz=.4);use('左',19,-2.1,-1.2);use('左',20,-1.7,-1.2)
CHART=('左',18,-1.86);seats=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../sets/church_seats.json'),encoding='utf-8'))
BOOK=0
for q in seats:
    n=24-q['排'];s=q['边']
    if n<11:continue
    x=q['x']+R.uniform(-.09,.09);y,x0,x1=RAIL[s,n];k=R.random();u=R.random();near=s=='左' and x>-3.6
    if k<.46:
        if x-.33>x0-.03 and x+.33<x1+.03 and free(s,n,x-.33,x+.33):onrail('大衣',s,n,x,u,rz=R.uniform(-.09,.09),sx=R.choice((-1,1)))
    elif k<.56:
        if free(s,n,x-.12,x+.12):use(s,n,x-.08,x+.08);DC.swing(DC.rosary((x,y,TOP),R.uniform(-.2,.2),'short',int(u*3)),round(wave(n)+abs(x+1.9)*4),R.uniform(.12,.25))
    elif k<.66:
        if free(s,n,x-.16,x+.16):use(s,n,x-.16,x+.16);h=PH.mink((x,y+.01,TOP-.03),u*6,form=('筒','翻边','软')[int(u*7)%3],tone=(0,1,0,2)[int(u*4)%4],lod=.4 if near else .15,tilt=(R.uniform(-.14,.05),R.uniform(-.1,.1)));PH.nudge(h,round(wave(n)+6+abs(x+1.9)*4),(R.uniform(-1,1),.6),ang=R.uniform(.08,.2))
    elif k<.71 and free(s,n,x-.16,x+.16):onrail('礼帽',s,n,x,rz=R.uniform(-.5,.5))
    elif k<.79 and free(s,n,x-.12,x+.12):onrail('围巾',s,n,x,u,rz=R.uniform(-.12,.12))
    elif k<.87 and free(s,n,x-.15,x+.15):onrail('手套',s,n,x,u,rz=R.uniform(-.35,.35))
    if near and R.random()<.45 and not(n==15 and -2.5<x<-1.5):DC.card((x+.21,y-.095,.812),(PI/2-.30,0,R.uniform(-.14,.14)))

    if (s,n)==CHART[:2] and abs(x-CHART[2])<.62:continue
    zs=q['z']+.002;ys=y+.30;v=R.random();zz=zs;a_=R.uniform(-.45,.45);tn=(0,0,1,0,2)[int(u*4.99)]
    if v<.34:zz=topz(DC.coat((x,ys,zs),a_,'叠1' if u<.5 else '叠2',tn,fuzz=near and n>15))
    elif v<.62:DC.coat((x,y+.27,zs-.002),a_*.2,('堆1','堆2','堆3')[int(u*2.99)],tn,u<.4,fuzz=near and n>15)
    if v<.14:PH.mink((x+.03,ys-.03,zz-.008),u*6,form=('筒','翻边','软')[int(u*7)%3],tone=(0,1,0,2)[int(u*40)%4],lod=.4 if near else .15,tilt=(R.uniform(-.08,.08),R.uniform(-.1,.1)))
    elif v<.22:PH.fedora((x,ys,zz-.004),u*6,tone=int(u*30)%2,tilt=(.05,.04))
    elif v<.30:DC.gloves((x,ys,zz-.003),a_*3,int(u<.4))
    elif .62<=v<.76:DC.handbag((x-.03,ys-.04,zs),a_)
    if v>.70:
        k1=DC._closed((x+.12,ys+.02,zs),a_*1.6,int(u*8));z1=topz(k1)
        if u<.6:k2=DC._closed((x+.11,ys+.01,z1),-a_*1.3,int(u*8)+1);z1=topz(k2)
        if near and u>.25:DC.glasses((x+.12,ys-.05,z1),a_*1.5,int(u<.5))
for s,sg in(('左',-1),('右',1)):
    for n in range(12,23):
        if R.random()<.55 and (s,n) not in(('左',16),('左',17),('左',18),('左',19)):
            c=DC.cane_in_pew(s,n,R.uniform(1.6,3.4)*sg,R.choice(('黑檀','木','黑檀直把')),n)
            if R.random()<.5 and n>17:DC.cane_tip(c,round(wave(n))-20,dur=30)

def flamemat():
    m=D.materials.new('M01_焰');m.use_nodes=True;nt=m.node_tree;b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');nt.nodes.remove(b);A=nt.nodes.new;out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
    tc=A('ShaderNodeTexCoord');sp=A('ShaderNodeSeparateXYZ');cr=A('ShaderNodeValToRGB');mr=A('ShaderNodeMapRange');em=A('ShaderNodeEmission');tr=A('ShaderNodeBsdfTransparent');mx=A('ShaderNodeMixShader');lw=A('ShaderNodeLayerWeight');lw.inputs[0].default_value=.35;ca=A('ShaderNodeValToRGB');L=nt.links.new
    L(tc.outputs['Object'],sp.inputs[0]);L(sp.outputs['Z'],mr.inputs[0]);mr.inputs[1].default_value=-.004;mr.inputs[2].default_value=.046;L(mr.outputs[0],cr.inputs[0]);e=cr.color_ramp.elements
    e[0].position=0;e[0].color=(.03,.07,.55,1);e[1].position=1;e[1].color=(1,.36,.06,1)
    for p,c in((.16,(.25,.12,.18,1)),(.30,(1,.42,.10,1)),(.55,(1,.62,.24,1))):x=e.new(p);x.color=c
    ca.color_ramp.elements[0].position=.0;ca.color_ramp.elements[0].color=(1,1,1,1);ca.color_ramp.interpolation='EASE';ca.color_ramp.elements[1].position=.80;ca.color_ramp.elements[1].color=(0,0,0,1);q=ca.color_ramp.elements.new(.45);q.color=(.72,.72,.72,1)
    lo=A('ShaderNodeMapRange');lo.inputs[1].default_value=.002;lo.inputs[2].default_value=.016;lo.inputs[3].default_value=.22;lo.inputs[4].default_value=1;L(sp.outputs['Z'],lo.inputs[0]);mu=A('ShaderNodeMath');mu.operation='MULTIPLY';L(ca.outputs[0],mu.inputs[0]);L(lo.outputs[0],mu.inputs[1])
    st=A('ShaderNodeMapRange');st.inputs[1].default_value=0;st.inputs[2].default_value=.022;st.inputs[3].default_value=3;st.inputs[4].default_value=26;L(sp.outputs['Z'],st.inputs[0])
    L(cr.outputs[0],em.inputs[0]);L(st.outputs[0],em.inputs[1]);L(lw.outputs['Facing'],ca.inputs[0]);L(mu.outputs[0],mx.inputs[0]);L(tr.outputs[0],mx.inputs[1]);L(em.outputs[0],mx.inputs[2]);L(mx.outputs[0],out.inputs[0]);return m
FM=flamemat();g=G();g.lathe([(.0001,-.004),(.0035,-.003),(.0062,.003),(.0072,.009),(.0066,.016),(.0050,.024),(.0030,.033),(.0013,.040),(.0001,.046)],20);FLM=g.done('焰',[FM])
def candlemesh(seed):
    r=random.Random(seed);n=36;g=G();H=r.uniform(.15,.21) if seed else .17;prof=[(.0155,0),(.0157,H*.5),(.0156,H-.012),(.0158,H-.003),(.0150,H),(.0132,H-.003),(.0105,H-.0065),(.005,H-.008),(.0001,H-.008)];g.lathe(prof,n,0)
    for v in g.V:
        a=math.atan2(v.y,v.x);
        if v.z>H-.013:v.z+=.0022*math.sin(a*2+seed)-.0015*max(0,math.sin(a+seed))
    for k in range(5):
        a=r.uniform(0,6.28);l=r.uniform(.02,.09);g.tube([(.0158*math.cos(a+.02*j),.0158*math.sin(a+.02*j),H-.001-l*j/8) for j in range(9)],[.0018+.0004*math.sin(j) for j in range(8)]+[.0034],8,0)
    g.tube([(0,0,H-.010),(.0002,0,H-.002),(.0006,.0002,H+.004),(.0016,.0005,H+.0085),(.0034,.0009,H+.0112),(.0052,.0012,H+.0113)],[.0011,.0011,.00105,.0010,.0009,.00075],10,1);g.ball((.0056,.0012,H+.0111),.0008,3,8)

    g.lathe([(.0001,-.022),(.012,-.022),(.013,-.016),(.018,-.010),(.0195,.004),(.021,.012),(.0225,.013),(.0205,.015),(.0170,.013),(.0165,0)],n,2);g.lathe([(.013,-.016),(.030,-.0145),(.040,-.0095),(.0415,-.008),(.040,-.0072),(.030,-.0125),(.013,-.013)],n,2)
    g.tube([(0,0,-.02),(0,0,-.045),(0,0,-.06),(0,-.002,-.10),(0,0,-.15)],[.006,.010,.006,.0055,.005],14,2);g.ball((0,0,-.045),.0115,2,10);g.ball((0,0,-.155),.009,2,10);g.tube([(0,0,-.115),(-.02,0,-.112),(-.045,0,-.116)],.005,10,2);g.box((-.052,0,-.116),(.010,.040,.075),2);return g.done(f'过道烛{seed}',[wax,wick,gold,ember]),H
def waxmat():
    """render script"""
    m=mat('蜂蜡',(.66,.54,.38),.38,sss=.22,bump=.25,bscale=160);nt=m.node_tree;b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');P=b.inputs;P['Subsurface Radius'].default_value=(.006,.0034,.0018);P['Subsurface Scale'].default_value=.6
    at=nt.nodes.new('ShaderNodeAttribute');at.attribute_name='dt'
    def M(op,x,y=0):
        n=nt.nodes.new('ShaderNodeMath');n.operation=op
        for i,v in enumerate((x,y)):
            if hasattr(v,'links'):nt.links.new(v,n.inputs[i])
            else:n.inputs[i].default_value=v
        return n.outputs[0]
    g=M('EXPONENT',M('MULTIPLY',at.outputs['Fac'],-140.));nt.links.new(M('MULTIPLY',g,1.5),P['Emission Strength'])
    cr=nt.nodes.new('ShaderNodeValToRGB');e=cr.color_ramp.elements;e[0].position=.05;e[0].color=(1,.24,.045,1);e[1].position=.9;e[1].color=(1,.46,.15,1);nt.links.new(g,cr.inputs[0]);nt.links.new(cr.outputs[0],P['Emission Color']);return m
wax=waxmat()
CM=[candlemesh(k) for k in range(4)]
for m_,H_ in CM:
    q_=m_.attributes.new('dt','FLOAT','POINT');q_.data.foreach_set('value',[max(0,H_-.003-v.co.z) for v in m_.vertices]);HERO=None
for s,sg in(('左',-1),('右',1)):
    for n in(13,15,17,19,21,23):
        y=RAIL[s,n][0]+.06;xe=RAIL[s,n][2] if s=='左' else RAIL[s,n][1];m,H=CM[0 if (s,n)==('左',13) else 1+(n+(sg>0))%3];x=xe-sg*.055;z=TOP+.075
        put('过道烛',m,(x,y,z),(0,0,0 if s=='左' else PI));fl=put('火焰',FLM,(x,y,z+H+.004));fl.visible_shadow=False;fl.visible_diffuse=False
        ld=D.lights.new('烛光','POINT');ld.color=(1,.42,.13);ld.shadow_soft_size=.012;lo=put('烛光',ld,(0,0,.020),parent=fl);sd=n*3.1+(sg>0)*50
        if (s,n)==('左',13):HERO=fl
        E=(2.2 if n>20 else 8.) if n>13 or sg>0 else 5.5
        for f in range(1,N+1,2 if n>13 else 1):
            t=f/30;a=nz(t*2.6,sd);b=nz(t*2.1,sd+9);c=nz(t*4.5,sd+20);fl.rotation_euler=(.20*a,.20*b,0);fl.scale=(1-.12*c,1-.12*c,1+.30*c+.08*a);fl.keyframe_insert('rotation_euler',frame=f);fl.keyframe_insert('scale',frame=f);ld.energy=E*(1+.40*c);ld.keyframe_insert('energy',frame=f)
FP=HERO.location.copy()

def chart():
    s,n,cx=CHART;cy=RAIL[s,n][0]+.30;W,H=.40,.31;e=put('座位图',None,(cx,cy,.4595),(math.radians(2.3),0,.07));g=G();NX,NY=40,30
    zf=lambda x,y:.0016+.004*max(0,abs(x)/(W/2)-.75)*4*max(0,y/(H/2))+.0022*math.exp(-abs(x)/.004)+.0015*noise.noise((x*9,y*9,2.))
    V=[(W*(a/NX-.5),H*(b/NY-.5),zf(W*(a/NX-.5),H*(b/NY-.5))) for b in range(NY+1) for a in range(NX+1)];g.add(V,[(b*(NX+1)+a,b*(NX+1)+a+1,(b+1)*(NX+1)+a+1,(b+1)*(NX+1)+a) for b in range(NY) for a in range(NX)],0)
    r=random.Random(7)
    def stroke(p,q,w,i,wob=.0007,lift=.0006,n=24):
        P=Vector((*p,0));Q=Vector((*q,0));d=(Q-P).normalized();o=Vector((-d.y,d.x,0));sd=r.uniform(0,99);V=[]
        for k in range(n+1):
            c=P.lerp(Q,k/n)+o*wob*2*noise.noise((k*.35,sd,0));ww=w*(1+.35*noise.noise((k*.8,sd,5)))
            for z in(-1,1):v=c+o*ww/2*z;V.append((v.x,v.y,zf(v.x,v.y)+lift))
        g.add(V,[(2*k,2*k+2,2*k+3,2*k+1) for k in range(n)],i)
    rows,cols=8,5;ch,cw=.026,.030;y0=.085
    for sd in(-1,1):
        x0=.020 if sd>0 else -.020-cols*cw
        for k in range(rows+1):stroke((x0-.004,y0-k*ch),(x0+cols*cw+.004,y0-k*ch+r.uniform(-.0015,.0015)),.0011,1)
        for k in range(cols+1):stroke((x0+k*cw,y0+.004),(x0+k*cw+r.uniform(-.001,.001),y0-rows*ch-.004),.0011,1)
        for a in range(rows):
            for b in range(cols):
                if r.random()<.16:continue
                c=2+(0 if a<3 and sd<0 else 1 if a<3 else 2 if a<5 else 3 if a<7 else r.randrange(4));px,py=x0+(b+.5)*cw+r.uniform(-.0025,.0025),y0-(a+.5)*ch+r.uniform(-.002,.002);rr=.0088;m=72;z=zf(px,py)+.0009
                g.add([(px+rr*math.cos(2*PI*k/m),py+rr*math.sin(2*PI*k/m),z+.0007*max(0,math.cos(2*PI*(k/m-.18)))**6) for k in range(m)],[tuple(range(m))],c)
    stroke((-.175,-.0195),(.178,-.0255),.0030,6,.0016,.0018,40);stroke((-.060,.112),(.060,.112),.0011,1);stroke((-.060,.136),(.060,.136),.0011,1);stroke((-.06,.112),(-.06,.136),.0011,1);stroke((.06,.112),(.06,.136),.0011,1)
    for k in range(3):stroke((-.0115+.0115*k,y0),(-.0115+.0115*k,y0-rows*ch),.0009,1)
    st=lambda n,c:mat('贴纸'+n,c,.45);o=put('座位图纸',g.done('座位图',[mat('图纸',(.74,.70,.60),.85,bump=.25,bscale=80,var=.05),mat('铅笔线',(.10,.10,.11),.55),st('红',(.62,.03,.025)),st('蓝',(.03,.12,.55)),st('绿',(.03,.33,.10)),st('黄',(.80,.50,.03)),mat('红笔',(.72,.012,.012),.5)],False),(0,0,0),parent=e)
    pn=mat('铅笔字',(.09,.09,.10),.55);rd=mat('红笔字',(.72,.012,.012),.5)
    put('图字',tmesh('ALTAR','LXGWWenKaiTC-Regular.ttf',.020,pn),(0,.117,.004),(0,0,.02),parent=e);put('图字',tmesh('NO','LXGWWenKaiTC-Regular.ttf',.052,rd,ext=.0001),(.150,-.017,.0052),(0,0,.10),parent=e).data.offset=.0011
    for k,t in enumerate(('1','2','3','4','5','6','7','8')):put('图字',tmesh(t,'LXGWWenKaiTC-Regular.ttf',.013,pn),(-.184,y0-(k+.68)*ch,.004),(0,0,R.uniform(-.1,.1)),parent=e)
    g=G();g.lathe([(.0001,-.085),(.0036,-.084),(.0036,-.072),(.0037,-.0719),(.0037,.070),(.0008,.086),(.0001,.0875)],6,0);pm=g.done('铅笔',[mat('铅笔黄',(.75,.36,.03),.35,coat=.4)],False);put('铅笔',pm,(-.09,-.143,.0072),(PI/2,0,-1.35),parent=e)
    g=G();g.lathe([(.0001,0),(.0092,0),(.0088,.0001),(.0001,.0003)],72,0);put('掉下的贴纸',g.done('散贴纸',[D.materials['M01_贴纸红']]),(.225,-.06,.004),parent=e)
    return Vector((cx,cy,.47))
CP=chart()
def drop(o,f0,end,rz):
    """render script"""
    p0=o.location.copy();r0=o.rotation_euler.copy();sl=12;fall=math.sqrt(2*(p0.z-end[2])/9.81)*30
    for f in range(1,N+1):
        t=f-f0;a=max(0,min(1,t/sl));b=max(0,min(1,(t-sl)/fall));e=a*a;y=p0.y+.045*e+(end[1]-p0.y-.045)*b;x=p0.x+(end[0]-p0.x)*b;z=p0.z-.010*e+(end[2]-p0.z+.010)*b*b
        o.location=(x,y,z);tl=-.55*e-1.0*math.sin(PI*b)*(1-.35*b);k=max(0,t-sl-fall);sq=1-.22*math.exp(-k/2.5)*math.sin(min(k,6)*.52) if k>0 else 1
        o.rotation_euler=(r0.x+(tl if b<1 else 0)+(0 if b<1 else .02),r0.y+.5*math.sin(PI*b),r0.z+(rz-r0.z)*b);o.scale.z=sq;o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_euler',frame=f);o.keyframe_insert('scale',frame=f)
drop(GB,199,(CP.x-.13,CP.y-.085,.4665),.75)

z_=topz(DC.coat((CP.x-.44,CP.y+.01,.4575),.30,'叠1',0,fuzz=True));DC.gloves((CP.x-.38,CP.y+.02,z_-.003),1.2,1)
z_=topz(DC.coat((CP.x+.45,CP.y+.02,.4575),-.25,'叠2',2,fuzz=True));FH=PH.fedora((CP.x+.47,CP.y,z_-.004),.8,tone=1,tilt=(.05,-.04));PH.nudge(FH,258,(.7,.7),ang=.10,keep=.5)
WP=Vector((CP.x+.030,CP.y+.050,.4655));W_=P21.pocket_watch(WP,(math.radians(2.3),0,.34),9,28,6.)
BI=P21.bier((0,27.9,0));P21.wind(BI,[(1,.02),(360,.05)])

H=HAT.location.copy()
pos=[(1,(FP.x+.11,FP.y-.47,FP.z+.030)),(24,(FP.x+.05,FP.y-.36,FP.z+.045)),(55,(-1.62,18.40,1.38)),(85,(-1.88,19.02,1.38)),(112,(-1.93,19.70,1.36)),(140,(-1.91,20.42,1.35)),(165,(-1.89,21.02,1.36)),(190,(-1.87,21.76,1.41)),(207,(-1.86,22.32,1.46)),(221,(-1.855,22.72,1.36)),(236,(-1.85,22.885,1.04)),(248,(-1.84,22.90,.80)),(257,(-1.80,22.97,.80)),(272,(-1.54,23.15,.83)),(288,(-1.10,23.32,.85)),(305,(-.66,23.68,.82)),(322,(-.44,24.20,.76)),(341,(-.31,24.80,.70)),(360,(-.22,25.36,.655))]

LOOK=[(FP+Vector((-.012,0,.014)),1,24),(Vector((-1.93,X(14)-.02,.97)),52,68),(Vector((-2.04,X(15)-.08,.94)),92,104),(Vector((CX+.09,X(17)-.02,1.03)),128,162),(Vector((-1.80,X(18),1.05)),184,206),(CP+Vector((.0,-.02,0)),221,231),(WP+Vector((0,.002,.006)),239,250),(Vector((-1.43,X(19)-.02,.93)),272,276),(Vector((.95,X(21)+.06,1.10)),299,303),(Vector((.02,27.2,.575)),335,360)]
def ang(p,a):d=a-p;return math.atan2(-d.x,d.y),math.atan2(d.z,math.hypot(d.x,d.y))
YT=[]
for f in range(1,N+1):
    p=lerp(pos,f);i=max(k for k in range(len(LOOK)) if LOOK[k][1]<=f);y,t=ang(lerp(pos,min(f,LOOK[i][2])),LOOK[i][0])
    if f>LOOK[i][2] and i+1<len(LOOK):
        u=(f-LOOK[i][2])/(LOOK[i+1][1]-LOOK[i][2]);u=.5-.5*math.cos(PI*u);y2,t2=ang(p,LOOK[i+1][0]);y+=(y2-y)*u;t+=(t2-t)*u
    YT.append((y,t))
KG=[math.exp(-(k/4.5)**2/2) for k in range(-13,14)];aim=[]
for f in range(1,N+1):
    y,t=(sum(g*YT[max(0,min(N-1,f-1+k))][i] for k,g in zip(range(-13,14),KG))/sum(KG) for i in(0,1));p=lerp(pos,f);aim.append((f,p+Vector((-math.sin(y)*math.cos(t),math.cos(y)*math.cos(t),math.sin(t)))))
lens=[(1,75),(24,70),(55,55),(130,58),(165,60),(200,50),(225,50),(248,86),(255,85),(290,56),(318,46),(360,42)]
cam=camera(N,pos,aim,lens,fstop=None,shake=.5)
H=HAT.location+Vector((0,-.10,.06));CANT=Vector((CX,X(17)-.03,1.03))

FOC=[(FP+Vector((0,0,.015)),1,26),(Vector((-1.93,X(14)-.02,.96)),50,74),(Vector((-2.04,X(15)-.09,.93)),92,106),(CANT,128,148),(H,162,174),(Vector((-1.80,X(18),1.06)),188,207),(CP,219,232),(WP+Vector((0,0,.009)),242,253),(Vector((-1.43,X(19)-.03,.93)),266,278),(Vector((1.175,X(21)+.06,1.31)),297,304),(Vector((-.05,26.92,.47)),330,360)]
look.camera(cam,focus=WP,depth=.08)
def fdist(f,p):o=lerp(pos,f);d=(aim[f-1][1]-o).normalized();return max(.12,(p-o).dot(d))
dof=cam.data.dof
for f in range(1,N+1,2):
    i=max(k for k in range(len(FOC)) if FOC[k][1]<=f);z=math.log(fdist(f,FOC[i][0]))
    if f>FOC[i][2] and i+1<len(FOC):u=(f-FOC[i][2])/(FOC[i+1][1]-FOC[i][2]);u=.5-.5*math.cos(PI*u);z+=(math.log(fdist(f,FOC[i+1][0]))-z)*u
    dof.focus_distance=math.exp(z);dof.keyframe_insert('focus_distance',frame=f)
for f in range(1,N+1,3):dof.aperture_fstop=lerp([(1,4),(30,4),(52,4.5),(112,5),(165,5.6),(232,5.6),(250,9),(266,9),(300,4),(360,4.5)],f);dof.keyframe_insert('aperture_fstop',frame=f)

for n,e in(('窗光04',55),('窗光05',75),('窗光06',34)):D.objects[n].data.energy=e;D.objects[n].data.color=(.46,.66,1.)

def sliver(name,at,to,e,size,spread,only,up=None):
    l=D.lights.new(name,'AREA');l.shape='DISK';l.size=size;l.spread=math.radians(spread);l.color=(1,.47,.17);o=put(name,l,at);o.rotation_euler=(Vector(to)-Vector(at)).to_track_quat('-Z','Y').to_euler();o.visible_camera=False;c=D.collections.new(name)
    for q in only:
        for w in (q,*q.children_recursive):c.objects.link(w)
    o.light_linking.receiver_collection=c
    for f in range(1,N+3,3):l.energy=e*(1+.22*nz(f*.075,at[1]))*(lerp([(up[0],.02),(up[1],1)],f) if up else 1);l.keyframe_insert('energy',frame=f)
sliver('烛侧光珠',(-1.16,19.03,1.27),(-1.94,19.16,.95),3.0,.035,34,[ROSY],(24,48))
sliver('烛侧光书',(-1.42,20.50,1.52),(-2.05,19.97,.95),4.5,.05,32,[BK],(66,90))
sliver('烛侧光珠二',(-1.16,X(19)-.46,1.26),(-1.43,X(19)-.03,.93),2.0,.035,34,[ROS2,B2],(236,262))
sliver('烛侧光表',(-1.32,23.44,.90),WP,2.2,.03,30,[W_.root,D.objects['座位图纸']],(196,232))

_b=[BI.cloth,BI.fringe]
sliver('烛侧光架',(1.16,27.62,1.18),(.30,27.05,.42),7.0,.04,42,_b)
sliver('烛侧光架沿',(-1.16,27.50,.92),(-.30,27.0,.49),1.6,.04,30,_b)

for m in {m for o in D.objects if o.name.startswith('长椅_') and o.type=='MESH' for m in o.data.materials if m and m.use_nodes}:
    for q in [x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED']:
        c=q.inputs['Base Color'];h=m.node_tree.nodes.new('ShaderNodeHueSaturation');h.inputs['Hue'].default_value=.508;h.inputs['Saturation'].default_value=.70;h.inputs['Value'].default_value=.55
        if c.links:m.node_tree.links.new(c.links[0].from_socket,h.inputs['Color'])
        else:h.inputs['Color'].default_value=c.default_value
        m.node_tree.links.new(h.outputs[0],c)
for n in S.world.node_tree.nodes:
    if n.type=='BACKGROUND' and not n.inputs[1].is_linked:n.inputs[1].default_value*=.15
look.lowkey(key=['烛侧光','窗光04','窗光05','窗光06','烛光','祭坛射灯'],fill=.03)
look.wear(1.0,skip=('HERO','黑绒','P21','珐琅','表蒙','焰','火苗','彩窗','貂','图纸','贴纸'))
look.haze(.010,box=((-6.9,14,.02),(6.9,34,9)))
T.narr('早上9点20分，所有的长椅都坐满了。',30,30+110)
T.narr('消息早就传开了，说 Mel Bonfiglio 昨天晚上丢了。',170,170+130)
T.finish(cam)
