import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','lib17')); from s17lib import *
import bmesh,numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import noise as mn
N=540;start(N,lid=0);R=random.Random(1702)

c_=ob('运鱼推车');c_.location.y-=3.4;c_.location.x+=2.2
for n in('CASKET_MATTRESS','CASKET_THROW'): hide(D.collections[n].all_objects)
hide([o for o in D.objects if o.name.startswith(('TACK_','DROPS_')) or o.name=='VELVET_SHEET'])
def lin(idb):
    for fc in curves(idb):
        for k in fc.keyframe_points: k.interpolation='LINEAR'

upd();DG=bpy.context.evaluated_depsgraph_get();V=[];Fc=[]
for n in('LID_HEAD_SHELL','LID_FOOT_SHELL','LID_FOOT_FLANGE','CASKET_GASKET','CASKET_BODY','CASKET_BEAD'):
    o=ob(n);b=len(V);V+=[o.matrix_world@v.co for v in o.data.vertices];Fc+=[tuple(b+k for k in p.vertices) for p in o.data.polygons]
BR=BVHTree.FromPolygons(V,Fc);DIAG=Vector((0,1,1)).normalized()
def top(x,y):
    h=BR.ray_cast(Vector((x,y,2)),Vector((0,0,-1)));n=h[1];return h[0],(n if n.z>0 else -n)
def onv(x,v):
    p=Vector((x,5+v/2,5-v/2));h=BR.ray_cast(p,-DIAG);h=h if h[0] is not None else BR.find_nearest(p);n=h[1];return h[0],(n if n.dot(DIAG)>0 else -n)

KEY=ob('KEYHOLE_POS').matrix_world.translation.copy()
DROPS=[dict(t=14.10,x=-1.398,y=7.125,run=14.75,sp=.150,r=.0050,x1=-1.373,seed=1),
       dict(t=15.05,x=-1.447,y=7.165,run=15.55,sp=.135,r=.0046,x1=-1.432,seed=2),
       dict(t=15.90,x=-1.352,y=7.150,run=16.55,sp=.120,r=.0053,x1=-1.345,seed=3)]
for d in DROPS:
    q=random.Random(d['seed']);p,n=top(d['x'],d['y']);v=p.y-p.z;P=[];t=d['run'];x=d['x'];s=0;v0=v;pp=p;stall=q.uniform(.03,.05)
    a_,b_=q.uniform(0,6),q.uniform(0,6)
    while t<18.3 and v<6.42:
        u=min(1,(v-v0)/.30);x=d['x']+(d['x1']-d['x'])*ease(u)+.0035*math.sin(s*52+a_)*min(1,s*20)+.002*math.sin(s*131+b_)*min(1,s*20)
        p,n=onv(x,v);ds=(p-pp).length
        if ds>.02: ds=.02
        steep=1-max(0,n.z)*.8;t+=ds/(d['sp']*steep*(1+.5*math.sin(s*70+b_)));s+=ds;pp=p
        if s>stall: t+=q.uniform(.03,.16);stall+=q.uniform(.03,.07)
        P.append((t,p.copy(),n.copy(),x,v));v+=.0015
    d['P']=P;d['p0'],d['n0']=top(d['x'],d['y']);d['v0']=v0

PX=2048;U0,V0,SZ=-1.80,5.60,.80
u=U0+(np.arange(PX)+.5)/PX*SZ;v=V0+(np.arange(PX)+.5)/PX*SZ;UU,VV=np.meshgrid(u,v)
def nz(scale,seed,oct=4):
    r=np.random.default_rng(seed);out=np.zeros((PX,PX),np.float32);amp=1;tot=0
    for k in range(oct):
        g=max(3,int(SZ/scale*2**k)+3);G=r.random((g,g)).astype(np.float32);a=np.linspace(0,g-2.001,PX);i=a.astype(int);f=a-i;f=f*f*(3-2*f)
        A=G[i][:,i]*(1-f)+G[i][:,i+1]*f;B=G[i+1][:,i]*(1-f)+G[i+1][:,i+1]*f;out+=amp*(A*(1-f[:,None])+B*f[:,None]);tot+=amp;amp*=.5
    return out/tot

pc,_=top(-1.425,7.085);cv=pc.y-pc.z;ang=math.radians(17);dx=(UU+1.425);dy=-(VV-cv);fx=-(dx*math.cos(ang)-dy*math.sin(ang));fy=dx*math.sin(ang)+dy*math.cos(ang)
wob=(nz(.02,5)-.5)*.004;fx=fx+wob;fy=fy+(nz(.02,6)-.5)*.004
def cap(ax,ay,bx,by,ra,rb):
    bax,bay=bx-ax,by-ay;L=bax*bax+bay*bay;h=np.clip(((fx-ax)*bax+(fy-ay)*bay)/L,0,1);return np.hypot(fx-ax-bax*h,fy-ay-bay*h)-(ra+(rb-ra)*h)
def smin(a,b,k): h=np.clip(.5+.5*(b-a)/k,0,1);return b*(1-h)+a*h-k*h*(1-h)
sd=smin(cap(-.024,-.034,-.030,.024,.021,.017),cap(.022,-.036,.030,.004,.022,.017),.012)
sd=smin(sd,cap(-.032,.034,.030,.038,.013,.013),.010);sd=smin(sd,cap(-.008,-.03,.004,.03,.014,.016),.012)
sd=np.maximum(sd,-(cap(.000,-.004,-.004,.018,.007,.006)))
for (bx,by,an,ln,ra) in((-.036,.050,-13,.050,.0076),(-.0135,.057,-4,.068,.0088),(.0085,.058,3,.074,.0092),(.030,.053,11,.066,.0090),(.050,-.004,50,.054,.0105)):
    ex,ey=math.sin(math.radians(an)),math.cos(math.radians(an))
    for a,b,s in((.03,.30,.94),(.40,.63,.97),(.73,1.0,1.04)):
        sd=np.minimum(sd,cap(bx+ex*ln*a+ex*.003,by+ey*ln*a+ey*.003,bx+ex*ln*b-ex*.003,by+ey*ln*b-ey*.003,ra*s,ra*s*.97))
dep=-sd;IMG=np.zeros((PX,PX,4),np.float32);IMG[...,3]=1
IMG[...,0]=np.where(dep>0,1.0+dep/.0046*17+(nz(.012,8)-.5)*9,0)
cr=np.ones((PX,PX),np.float32)
for pts in([(.040,.020),(.012,.028),(-.014,.026),(-.042,.012)],[(.040,.012),(.010,.012),(-.012,.002),(-.034,-.016)],[(.034,.012),(.012,-.004),(.006,-.026),(.010,-.054)]):
    for a,b in zip(pts,pts[1:]): cr=np.minimum(cr,np.clip((cap(*a,*b,.0004,.0004))/.0010,0,1))
rid=.5+.5*np.sin((np.hypot(fx*1.0,fy*.8+.02)+.0016*(nz(.01,12)-.5))*2*np.pi/.00115)
IMG[...,2]=np.clip(cr*(.80+.20*rid)*(.72+.5*nz(.004,9)),0,1)
Gm=np.full((PX,PX),40.,np.float32)
def disc(x,v,r,t,grow=0):
    i0,i1=int((x-r*1.5-U0)/SZ*PX),int((x+r*1.5-U0)/SZ*PX)+1;j0,j1=int((v-r*1.5-V0)/SZ*PX),int((v+r*1.5-V0)/SZ*PX)+1
    if i0<0 or j0<0 or i1>PX or j1>PX: return
    d=np.hypot(UU[j0:j1,i0:i1]-x,VV[j0:j1,i0:i1]-v)/r;d=d*(1+.35*(NW[j0:j1,i0:i1]-.5));Gm[j0:j1,i0:i1]=np.where(d<1,np.minimum(Gm[j0:j1,i0:i1],t+grow*d*d),Gm[j0:j1,i0:i1])
NW=nz(.004,21,3);SPL=[]
for d in DROPS:
    disc(d['x'],d['v0'],.0135,d['t'],1.6);disc(d['x'],d['v0'],.0075,d['t'],.05)
    for t,p,n,x,v in d['P']: disc(x,v,d['r']*.62,t-.02,.05);disc(x,v,d['r']*.95,t,1.1)
    q=random.Random(d['seed']+40)
    for k in range(11):
        a=q.uniform(0,6.28);l=q.uniform(.010,.034);sx,sy=d['x']+math.cos(a)*l,d['y']+math.sin(a)*l;sp,sn=top(sx,sy);r=q.uniform(.0006,.0016);SPL.append((d,sp,sn,r,q.uniform(3,7)));disc(sx,sp.y-sp.z,r*1.9,d['t']+.15,.4)
IMG[...,1]=Gm
im=D.images.new('S17_field',PX,PX,float_buffer=True,is_data=True);im.pixels.foreach_set(IMG.ravel());im.update();im.pack()

NOW=[]
def frost(m0,amount):
    m=m0.copy();m.name='S17_frost_'+m0.name;t=m.node_tree;NN,L=t.nodes.new,t.links.new
    def M(op,a,b=None,c=None,clamp=False):
        n=NN('ShaderNodeMath');n.operation=op;n.use_clamp=clamp
        for i,x in enumerate((a,b,c)):
            if x is None: continue
            if hasattr(x,'links'): L(x,n.inputs[i])
            else: n.inputs[i].default_value=x
        return n.outputs[0]
    def noise(scale,det,vec): n=NN('ShaderNodeTexNoise');n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=det;L(vec,n.inputs['Vector']);return n.outputs[0]
    out=next(n for n in t.nodes if n.type=='OUTPUT_MATERIAL');base=out.inputs['Surface'].links[0].from_socket
    g=NN('ShaderNodeNewGeometry');s=NN('ShaderNodeSeparateXYZ');L(g.outputs['Position'],s.inputs[0]);cb=NN('ShaderNodeCombineXYZ')
    L(M('DIVIDE',M('SUBTRACT',s.outputs[0],U0),SZ),cb.inputs[0]);L(M('DIVIDE',M('SUBTRACT',M('SUBTRACT',s.outputs[1],s.outputs[2]),V0),SZ),cb.inputs[1])
    ti=NN('ShaderNodeTexImage');ti.image=im;ti.extension='CLIP';ti.interpolation='Cubic';L(cb.outputs[0],ti.inputs[0]);sc_=NN('ShaderNodeSeparateColor');L(ti.outputs[0],sc_.inputs[0])
    now=NN('ShaderNodeValue');now.name='now';NOW.append((t,now))
    A=ti.outputs[1]
    pr=M('MULTIPLY',M('MULTIPLY',M('DIVIDE',M('SUBTRACT',sc_.outputs[0],now.outputs[0]),2.6,clamp=True),sc_.outputs[2]),A)
    wa=M('MULTIPLY',M('DIVIDE',M('SUBTRACT',now.outputs[0],sc_.outputs[1]),.12,clamp=True),M('GREATER_THAN',A,.5))
    P=g.outputs['Position'];big=noise(7,4,P);grain=noise(900,2,P);mid=noise(90,5,P)
    cover=M('MULTIPLY_ADD',big,1.5,M('MULTIPLY_ADD',M('SUBTRACT',s.outputs[1],7.0),.42,-.02));cover=M('MINIMUM',M('MAXIMUM',cover,.22),.98)
    cover=M('MULTIPLY',cover,M('MULTIPLY_ADD',grain,1.3,.35,clamp=True));cover=M('MULTIPLY',cover,M('MULTIPLY_ADD',mid,.9,.5,clamp=True))
    keep=M('MULTIPLY',M('SUBTRACT',1,pr),M('SUBTRACT',1,wa));fac=M('MULTIPLY',M('MULTIPLY',cover,keep),amount,clamp=True)
    f=NN('ShaderNodeBsdfPrincipled');f.inputs['Base Color'].default_value=(.60,.69,.78,1);f.inputs['Roughness'].default_value=.42;f.inputs['Specular IOR Level'].default_value=.6
    bp=NN('ShaderNodeBump');bp.inputs['Strength'].default_value=.8;bp.inputs['Distance'].default_value=.0007;L(M('ADD',M('MULTIPLY',grain,1),M('MULTIPLY',mid,1.2)),bp.inputs['Height']);L(bp.outputs[0],f.inputs['Normal'])
    mx=NN('ShaderNodeMixShader');L(fac,mx.inputs[0]);L(base,mx.inputs[1]);L(f.outputs[0],mx.inputs[2]);L(mx.outputs[0],out.inputs['Surface']);return m
FR={}
for n,a in(('LID_HEAD_SHELL',.95),('LID_FOOT_SHELL',.95),('LID_FOOT_FLANGE',.8),('LID_HEAD_FLANGE',.8),('CASKET_BODY',.85),('CASKET_BEAD',.7),('CASKET_HANDLE_BARS',.7),('CASKET_KEYHOLE',.6)):
    o=ob(n);o.data=o.data.copy()
    for i,m in enumerate(o.data.materials):
        if m and 'rubber' not in m.name: o.data.materials[i]=FR.setdefault((m.name,a),None) or FR.__setitem__((m.name,a),frost(m,a)) or FR[(m.name,a)]
for t,n in NOW:
    for f in(1,N+1): n.outputs[0].default_value=(f-1)/FPS;n.outputs[0].keyframe_insert('default_value',frame=f)
    lin(t)

rime=mat('rime',(.80,.88,.95),.25,trans=.35)
def spikes(name,pts):
    VV_,FF=[],[]
    for p,n,h,w in pts:
        a=n.orthogonal().normalized();b=n.cross(a);k=len(VV_);q=R.uniform(0,6);tipd=(n+a*R.uniform(-.5,.5)+b*R.uniform(-.5,.5)).normalized()
        for i in range(3): e=q+i*2.094;VV_.append(p-n*.0002+(a*math.cos(e)+b*math.sin(e))*w)
        VV_.append(p+tipd*h);FF+=[(k,k+1,k+3),(k+1,k+2,k+3),(k+2,k,k+3)]
    return mesh(name,VV_,FF,rime,smooth=False)
pts=[]
def clearof(x,v): return all(abs(x-q['x'])>.02 and abs(x-q['x1'])>.02 and not(min(q['x'],q['x1'])-.012<x<max(q['x'],q['x1'])+.012) for q in DROPS)
while len(pts)<7000:
    x=R.uniform(-1.80,-1.215);v=R.choice((R.gauss(6.195,.006),R.gauss(6.235,.010),R.gauss(6.27,.012),R.uniform(5.95,6.42)));p,n=onv(x,v)
    if p is None or not clearof(x,v) or mn.noise(p*28)<R.uniform(-.25,.35): continue
    h=R.uniform(.0006,.0019);pts.append((p,n,h,h*.16))
spikes('rime_rim',pts)

glass=mat('lens',(.98,.99,1),.02,trans=1);glass.node_tree.nodes['Principled BSDF'].inputs['IOR'].default_value=1.25
horn=mat('horn',(.10,.030,.012),.22,coat=.8,bump=.12,scale=120);gilt=mat('gilt',(.75,.52,.22),.25,1)
def tube(name,P,r,m,closed=False,parent=None,flat=1):
    cu=D.curves.new(name,'CURVE');cu.dimensions='3D';cu.bevel_depth=r;cu.bevel_resolution=3;cu.resolution_u=6;s=cu.splines.new('NURBS' if not closed else 'POLY');s.points.add(len(P)-1)
    for q,p in zip(s.points,P): q.co=(*p,1)
    s.use_cyclic_u=closed;s.use_endpoint_u=True;s.order_u=3;cu.materials.append(m);o=link(D.objects.new(name,cu));o.parent=parent;return o
def rest(o,x,y,rotz,lift):
    p,n=top(x,y);X=Vector((math.cos(rotz),math.sin(rotz),0));X=(X-n*X.dot(n)).normalized();o.matrix_world=Matrix.Translation(p+n*lift)@Matrix((X,n.cross(X),n)).transposed().to_4x4();return o
GL=link(D.objects.new('GLASSES',None))
def rim(cx,sg,k=1.0,n=56):
    out=[]
    for i in range(n):
        a=2*math.pi*i/n;c,s=math.cos(a),math.sin(a);e=.72;out.append((cx+.0255*k*math.copysign(abs(c)**e,c),.0195*k*math.copysign(abs(s)**e,s)+.0012*c*sg*k,0))
    return out
for sg in(1,-1):
    P=rim(.0335*sg,sg);tube('rim',P,.0019,horn,True,GL);n=len(P);VL=[];FL=[]
    for j,q in enumerate((1.0,.75,.45,.15)):
        for a,b,_ in rim(.0335*sg,sg,q): VL.append((a if q==1 else .0335*sg+(a-.0335*sg),b,.0016*(1-q*q)))
    for j in range(3):
        for i in range(n): FL.append((j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i))
    FL.append(tuple(3*n+i for i in range(n)));b=len(VL);VL+=[(a,c,-.0014) for a,c,_ in VL[:n]];FL.append(tuple(b+i for i in reversed(range(n))))
    for i in range(n): FL.append((b+i,b+(i+1)%n,(i+1)%n,i))
    mesh('lens',VL,FL,glass,parent=GL)
    x0=.0605*sg;tube('temple',[(x0,.011,.0005),(x0+.004*sg,.0115,-.002),(x0+.0035*sg,.0115,-.0055),(x0-.02*sg,.0105-.002*(sg>0),-.0072),(-.030*sg,.006-.005*(sg>0),-.0074),(-.052*sg,.001-.008*(sg>0),-.0078),(-.066*sg,-.016-.004*(sg>0),-.0082),(-.069*sg,-.024,-.0084)],.0017,horn,parent=GL)
    tube('hinge',[(x0-.002*sg,.011,.0021),(x0+.003*sg,.0112,.0021)],.0009,gilt,parent=GL)
tube('bridge',[(-.0092,.006,0),(-.004,.0098,.0012),(.004,.0098,.0012),(.0092,.006,0)],.0020,horn,parent=GL)
rest(GL,-1.445,6.735,math.radians(78),.0112)

cp=[(-1.462,6.677),(-1.49,6.64),(-1.47,6.60),(-1.42,6.60),(-1.375,6.635),(-1.36,6.70),(-1.345,6.765),(-1.36,6.815),(-1.405,6.822),(-1.436,6.795)];q_=[]
for i in range(len(cp)-1):
    a,b,c,d=[Vector((*cp[max(0,min(len(cp)-1,i+k))],0)) for k in(-1,0,1,2)]
    for k in range(40): s=k/40;q_.append(.5*((2*b)+(-a+c)*s+(2*a-5*b+4*c-d)*s*s+(-a+3*b-3*c+d)*s**3))
bm=bmesh.new();acc=0;pr_=q_[0]
for p in q_:
    acc+=(p-pr_).length;pr_=p
    if acc>.0026: acc=0;h,n=top(p.x,p.y);bmesh.ops.create_uvsphere(bm,u_segments=8,v_segments=6,radius=.0012,matrix=Matrix.Translation(h+n*.0012))
me=D.meshes.new('chain');bm.to_mesh(me);bm.free();me.shade_smooth();me.materials.append(gilt);link(D.objects.new('chain',me))
ck=ob('CRANK');ck.hide_render=False;ck.parent=None;bbx=[Vector(k) for k in ck.bound_box];cc=sum(bbx,Vector())/8;sx=max(k.x for k in bbx)-min(k.x for k in bbx)
p,n=top(-1.50,6.885);X=Vector((math.cos(math.radians(62)),math.sin(math.radians(62)),0));X=(X-n*X.dot(n)).normalized();B=Matrix((-n,X,X.cross(n)*1)).transposed()
if B.determinant()<0: B=Matrix((n,X,n.cross(X))).transposed()
ck.rotation_mode='QUATERNION';pos=p+n*(sx/2+.0005)
for f in range(1,76,2):
    t=(f-1)/30;a=.075*math.exp(-t/.55)*math.cos(2*math.pi*2.7*t);Q=(Matrix.Rotation(a,3,X)@B);ck.rotation_quaternion=Q.to_quaternion();ck.location=pos+n*abs(a)*.02-Q@cc
    ck.keyframe_insert('location',frame=f);ck.keyframe_insert('rotation_quaternion',frame=f)

icem=mat('ice',(.93,.97,1),.10,trans=.9,bump=.3,scale=80);icem.node_tree.nodes['Principled BSDF'].inputs['IOR'].default_value=1.31;ims=[]
for k in range(7):
    me=D.meshes.new('chip');bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=1,radius=1)
    for w in bm.verts: w.co=Vector((w.co.x*R.uniform(.5,1.2),w.co.y*R.uniform(.5,1.1),w.co.z*R.uniform(.4,.8)))
    bm.to_mesh(me);bm.free();me.materials.append(icem);ims.append(me)
def chip(p,s): o=link(D.objects.new('chip',R.choice(ims)),'ICE17');o.scale=(s,)*3;o.rotation_euler=[R.uniform(0,6) for _ in range(3)];o.location=p
for _ in range(46):
    x,y=R.uniform(-1.62,-1.25),R.uniform(6.5,7.1)
    if (x+1.425)**2+(y-7.08)**2<.13**2 or(abs(x+1.44)<.06 and abs(y-6.735)<.09) or(abs(x+1.5)<.08 and abs(y-6.885)<.12): continue
    s=R.choice((.002,.003,.004,.0065));p,n=top(x,y);chip(p+n*s*.45,s)
for _ in range(200): s=R.uniform(.004,.016);chip((R.uniform(-1.95,-1.12),R.gauss(7.47,.035),.662+s*.5),s) if True else 0

DC=Vector((-2.02,7.93,1.43));face=Vector((-1.02,7.62,1.50))-DC;zf=face.normalized();xf=Vector((0,0,1)).cross(zf).normalized();DM=Matrix.Translation(DC)@Matrix((xf,zf.cross(xf),zf)).transposed().to_4x4()@Matrix.Rotation(math.radians(-2.5),4,'Z')
TH=link(D.objects.new('THERMO',None));TH.matrix_world=DM
galv=mat('galv',(.24,.26,.27),.48,.9,bump=.35,scale=35);dark=mat('dialblack',(.012,.012,.013),.45);red=mat('dialred',(.45,.02,.012),.4)
en=D.materials.new('S17_enamel');t=en.node_tree;P=t.nodes['Principled BSDF'] if 'Principled BSDF' in t.nodes else None
tc=t.nodes.new('ShaderNodeTexCoord');n1=t.nodes.new('ShaderNodeTexNoise');n1.inputs['Scale'].default_value=16;n1.inputs['Detail'].default_value=8;cr_=t.nodes.new('ShaderNodeValToRGB');e=cr_.color_ramp.elements;e[0].position=.30;e[0].color=(.13,.075,.035,1);e[1].position=.52;e[1].color=(.62,.58,.47,1)
t.links.new(tc.outputs['Object'],n1.inputs['Vector']);t.links.new(n1.outputs[0],cr_.inputs[0]);t.links.new(cr_.outputs[0],P.inputs['Base Color']);P.inputs['Roughness'].default_value=.3;P.inputs['Coat Weight'].default_value=.5
def cyl(name,r,z0,z1,m,n=96,parent=TH):
    a=[2*math.pi*i/n for i in range(n)];VV_=[(r*math.cos(q),r*math.sin(q),z) for z in(z0,z1) for q in a];FF=[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]+[tuple(range(n,2*n)),tuple(reversed(range(n)))];return mesh(name,VV_,FF,m,smooth=False,parent=parent)
RD=.115;cyl('case',RD+.004,-.035,-.002,galv);cyl('dial',RD,-.002,0,en)
def ring(r,rr,z,m,n=96,k=12):
    VV_=[((r+rr*math.cos(b))*math.cos(a),(r+rr*math.cos(b))*math.sin(a),z+rr*math.sin(b)) for a in[2*math.pi*i/n for i in range(n)] for b in[2*math.pi*j/k for j in range(k)]]
    return mesh('bezel',VV_,[(i*k+j,((i+1)%n)*k+j,((i+1)%n)*k+(j+1)%k,i*k+(j+1)%k) for i in range(n) for j in range(k)],m,parent=TH)
ring(RD+.003,.0075,.004,galv)
A_=lambda f: math.radians(225-(f+20)/140*270)
VV_,FF=[],[]
def tick(a,r0,r1,w):
    c,s=math.cos(a),math.sin(a);k=len(VV_)
    for r,q in((r0,-w),(r1,-w),(r1,w),(r0,w)): VV_.append((r*c-q*s,r*s+q*c,.0004))
    FF.append((k,k+1,k+2,k+3))
for f in range(-20,121,2): tick(A_(f),.0985 if f%10 else .0925,.1045,.0004 if f%10 else .0009)
for c in range(-28,49,2): tick(A_(c*1.8+32),.0520,.0565 if c%10 else .0590,.0003 if c%10 else .0006)
def arc(r,w,m):
    n=120;a=[A_(-20+140*i/n) for i in range(n+1)];mesh('arc',[(q*math.cos(b),q*math.sin(b),.0003) for b in a for q in(r-w,r+w)],[(2*i,2*i+1,2*i+3,2*i+2) for i in range(n)],m,parent=TH,smooth=False)
arc(.1045,.0004,dark);arc(.0520,.0003,red);mesh('ticks',VV_,FF,dark,parent=TH,smooth=False)
def txt(s,x,y,h,m,font='NotoSansSC-Bold.otf'):
    cu=D.curves.new('DIAL_'+s,'FONT');cu.body=s;cu.font=T.font(font);cu.size=h;cu.align_x='CENTER';cu.align_y='CENTER';cu.extrude=.0001;cu.materials.append(m);o=link(D.objects.new('DIAL_'+s,cu));o.parent=TH;o.location=(x,y,.0004)
for f in range(-20,121,20): txt(str(f),.0785*math.cos(A_(f)),.0785*math.sin(A_(f)),.0215,dark)
for c in range(-20,41,20): txt(str(c),.0405*math.cos(A_(c*1.8+32)),.0405*math.sin(A_(c*1.8+32)),.0125,red)
txt('°F',0,-.080,.022,dark);txt('°C',0,-.046,.014,red)
nd=mesh('needle',[(-.022,-.0032,.004),(-.022,.0032,.004),(.0,.0030,.004),(.094,0,.004),(.0,-.0030,.004),(-.022,-.0032,.0052),(-.022,.0032,.0052),(0,.0030,.0052),(.094,0,.0048),(0,-.0030,.0052)],[(5,9,8,7,6),(0,1,2,3,4),(0,4,9,5),(4,3,8,9),(3,2,7,8),(2,1,6,7),(1,0,5,6)],dark,smooth=False,parent=TH);cyl('hub',.0065,.0,.0068,galv,32)
for f in range(1,N+1,4):
    s=(f-1)/30;nd.rotation_euler=(0,0,A_(40)+math.radians(.55*math.sin(s*7.1)*math.sin(s*1.9)+.25*math.sin(s*13.7)));nd.keyframe_insert('rotation_euler',frame=f)
def post(loc,size,m=galv):
    me=D.meshes.new('post');bm=bmesh.new();bmesh.ops.create_cube(bm,size=1,matrix=Matrix.Diagonal((*size,1)));bmesh.ops.bevel(bm,geom=bm.edges[:],offset=.004,segments=2,affect='EDGES');bm.to_mesh(me);bm.free();me.materials.append(m);o=link(D.objects.new('post',me));o.location=loc;return o
bk=DC-zf*.066;po=post((bk.x,bk.y,1.1),(.055,.055,2.2));post((bk.x,bk.y,.006),(.18,.18,.012));post((bk.x,bk.y,1.72),(.20,.018,.03))
pts=[]
for _ in range(2600):
    a=R.gauss(math.pi/2,1.15);b=R.uniform(-.4,2.4);n=Vector((math.cos(b)*math.cos(a),math.cos(b)*math.sin(a),math.sin(b)));p=Vector(((RD+.003)*math.cos(a),(RD+.003)*math.sin(a),.004))+n*.0075;h=R.uniform(.0008,.0030);pts.append((p,n,h,h*.18))
for _ in range(500):
    a=R.uniform(0,6.28);r=RD-abs(R.gauss(0,.005));h=R.uniform(.0005,.0016);pts.append((Vector((r*math.cos(a),r*math.sin(a),0)),Vector((0,0,1)),h,h*.3))
spikes('rime_dial',pts).parent=TH

water=mat('sweat',(1,.985,.95),.015,trans=1);water.node_tree.nodes['Principled BSDF'].inputs['IOR'].default_value=1.33
def ball(name,seg=28,ring=18):
    me=D.meshes.new(name);bm=bmesh.new();bmesh.ops.create_uvsphere(bm,u_segments=seg,v_segments=ring,radius=1);bm.to_mesh(me);bm.free();me.shade_smooth();me.materials.append(water);return me
BALL=ball('drop');SND=[]
dome=D.meshes.new('dome');bm=bmesh.new();bmesh.ops.create_uvsphere(bm,u_segments=28,v_segments=18,radius=1)
for w in bm.verts:
    if w.co.z<0: w.co.z*=.12
    if w.co.y<0: w.co.x*=1-.40*w.co.y**2;w.co.y*=1.7;w.co.z*=1-.45*min(1,-w.co.y/1.7)
bm.to_mesh(dome);bm.free();dome.shade_smooth();dome.materials.append(water)
def frame_of(n,dn): dn=(dn-n*dn.dot(n)).normalized();return Matrix((dn.cross(n),dn,n)).transposed().to_quaternion()
for d in DROPS:
    f0=F(d['t']);r=d['r'];a=link(D.objects.new('falling',BALL));vis(a,1,False);nf=9
    for k in range(nf+1):
        t=k/30;z=.5*9.81*((nf/30)**2-t*t);a.location=d['p0']+Vector((0,0,z+r));a.keyframe_insert('location',frame=f0-nf+k)
    a.scale=(r*.72,r*.72,r*.95);lin(a);vis(a,f0-nf+1,True);vis(a,f0,False)
    b=link(D.objects.new('bead',dome));b.rotation_mode='QUATERNION';vis(b,1,False);vis(b,f0,True);q0=frame_of(d['n0'],Vector((0,1,-.3)));b.location=d['p0'];b.rotation_quaternion=q0;prev=q0
    b.keyframe_insert('location',frame=f0);b.keyframe_insert('rotation_quaternion',frame=f0)
    for df,w,l,h in((0,1.1,.75,.7),(1,2.1,1.25,.20),(2,2.3,1.35,.22),(4,1.35,.80,.62),(6,1.65,1.0,.42),(9,1.45,.9,.55),(13,1.52,.93,.50)): b.scale=(r*w*.75,r*l*.75,r*h);b.keyframe_insert('scale',frame=f0+df)
    PP=d['P'];fs=F(d['run']);b.keyframe_insert('location',frame=fs);b.keyframe_insert('rotation_quaternion',frame=fs);b.keyframe_insert('scale',frame=fs);i=0
    for f in range(fs+1,N+2):
        t=(f-1)/30
        while i<len(PP)-1 and PP[i][0]<t: i+=1
        k0,k1=max(0,i-4),min(len(PP)-1,i+4);n=sum((PP[k][2] for k in range(k0,k1+1)),Vector()).normalized();dn=PP[k1][1]-PP[k0][1];dn=dn if dn.length>1e-5 else Vector((0,.3,-1));q=frame_of(n,dn);q=prev.slerp(q,.45);prev=q
        sp=(PP[min(i+2,len(PP)-1)][1]-PP[max(0,i-2)][1]).length/max(.01,PP[min(i+2,len(PP)-1)][0]-PP[max(0,i-2)][0]);st=min(.6,sp*2.2);u=min(1,(f-fs)/12)
        b.location=PP[i][1];b.rotation_quaternion=q;b.scale=(r*(1.14-.32*u-.1*st),r*(.70+.25*u+.5*st),r*(.50+.16*u));b.keyframe_insert('location',frame=f);b.keyframe_insert('rotation_quaternion',frame=f);b.keyframe_insert('scale',frame=f)
        if i>=len(PP)-1: break
    lin(b);q=random.Random(d['seed']+9);s=0;nx=.012
    for i in range(1,len(PP)):
        s+=(PP[i][1]-PP[i-1][1]).length
        if s>nx and PP[i][0]<17.95:
            nx=s+q.uniform(.007,.026);g=q.uniform(.0007,.0017);o=link(D.objects.new('left',dome));o.rotation_mode='QUATERNION';o.rotation_quaternion=frame_of(PP[i][2],Vector((0,.4,-1)));o.location=PP[i][1]+Vector((q.uniform(-.001,.001),0,0));o.scale=(g,g*.8,g*.6);vis(o,1,False);vis(o,F(PP[i][0]+.05),True)
    SND+=[(d['t'],'warm drop hits frosted bronze lid, near, centre, one soft wet tick, .1 s'),(d['t']+.05,'very faint hiss/crackle of frost melting under it, near, .8 s'),(d['run'],f"drop lets go and runs down the metal, near, almost nothing, until {min(18,PP[-1][0]):.1f}")]
for d,p,n,r,k in SPL:
    f0=F(d['t']);o=link(D.objects.new('splash',BALL));vis(o,1,False);vis(o,f0+1,True);k=int(k);h=.006+.001*k
    for i in range(k+1): u=i/k;o.location=d['p0'].lerp(p,u)+n*(4*h*u*(1-u)+r*.3);o.keyframe_insert('location',frame=f0+i)
    o.scale=(r*.8,)*3;o.keyframe_insert('scale',frame=f0+k-1);o.scale=(r*1.15,r*1.15,r*.6);o.keyframe_insert('scale',frame=f0+k);lin(o)

dim([(0,.16),(9,.12),(18,.09)])
kl=area((-2.55,6.35,2.15),(-1.45,6.95,1.2),.16,26,(.80,.90,1),'lamp',120)
for f in range(1,N+1,6):
    t=(f-1)/30;kl.delta_location=(.035*math.sin(t*1.75)*math.exp(-t/22),.07*math.sin(t*1.75+.4)*math.exp(-t/22),0);kl.keyframe_insert('delta_location',frame=f)
wl=spot((-1.15,8.75,1.95),(-1.62,7.55,1.25),62,16,(1,.70,.42),'warm',.9,.05)

cam=camera([
 dict(t=0,   p=(-1.06,6.36,1.50),at=(-1.47,6.74,1.255),mm=38,f=4,focus=(-1.44,6.73,1.27)),
 dict(t=2.4, p=(-.99,6.72,1.545),at=(-1.47,6.82,1.250),mm=36,f=4,focus=(-1.46,6.80,1.27)),
 dict(t=4.4, p=(-.95,7.10,1.60),at=(-1.44,7.03,1.235),mm=34,f=4.5,focus=(-1.42,7.05,1.24)),
 dict(t=6.6, p=(-1.01,7.28,1.575),at=(-1.435,7.085,1.235),mm=35,f=4.5,focus=(-1.42,7.08,1.235)),
 dict(t=8.8, p=(-1.00,7.46,1.54),at=(-1.46,7.16,1.24),mm=35,f=4.5,focus=(-1.43,7.10,1.235)),
 dict(t=10.4,p=(-1.05,7.58,1.52),at=(-1.90,7.78,1.38),mm=36,f=4,focus=(-1.95,7.88,1.42)),
 dict(t=11.3,p=(-1.30,7.70,1.49),at=(-2.01,7.92,1.400),mm=38,f=4.5,focus=tuple(DC)),
 dict(t=12.5,p=(-1.33,7.74,1.48),at=(-1.98,7.90,1.395),mm=38,f=4.5,focus=tuple(DC)),
 dict(t=14.2,p=(-1.05,7.62,1.47),at=(-1.46,7.12,1.20),mm=38,f=5,focus=(-1.41,7.13,1.23)),
 dict(t=15.4,p=(-1.20,7.68,1.40),at=(-1.42,7.17,1.185),mm=42,f=5.6,focus=(-1.41,7.17,1.22)),
 dict(t=16.8,p=(-1.25,7.68,1.27),at=(-1.405,7.27,1.115),mm=46,f=5.6,focus=(-1.385,7.33,1.12)),
 dict(t=18,  p=(-1.27,7.68,1.19),at=(-1.40,7.30,1.075),mm=48,f=5.6,focus=(-1.385,7.33,1.07))],hand=.55,seed=17)

say('rosalie_open',.4,'打开吧。','Open it.')
say('anthony_no',2.9,'Rosalie，不行，你别这样，这是罪过！',"Rosalie, no. Come on. It's a sin!")
say('anthony_cant',7.1,'你不能当着这么多人的面，这样对他！',"You can't do that to him, in front of all these people—")
say('paul_sweat',11.0,'Anthony，你怎么出了这么多汗？这里只有4摄氏度。',"Anthony, why are you sweating? It's forty degrees in here.")
if os.path.isdir('/opt/s17/work/17-02'):
    ev=[(0,'cold-room fan, steady low hum, everywhere, far, whole take'),(0,'steel crank just laid on bronze: rocks, small metal ticks getting faster and softer, near centre, until 1.8'),(.1,'thin metal chain settles on bronze, near left, .5 s'),(0,'hanging lamp creaks on its hook, above left, every 1.8 s, softer and softer'),(3.4,'hand has just come off fogged metal: a last wet squeak, near, .2 s'),(5.0,'frost creeping back: tiny crackles, very near, until 9'),(9.4,'pointer of the big thermometer trembles: tin buzz, right, near, until 13.4'),(12.2,'ice settles on the steel table, one clink, low right')]+SND
    open('/opt/s17/work/17-02/sound.txt','w').write('\n'.join(f'{a:.2f} {b}' for a,b in sorted(ev))+'\n')
import look
look.wear(1.0,skip=('frost','rime','sweat','lens','ice','horn'))
T.finish(cam)
