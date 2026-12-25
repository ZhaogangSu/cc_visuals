import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','lib17')); from s17lib import *
import s17lib; s17lib.SQUEEZE=330/450; F=s17lib.F
import bmesh, numpy as np
N=330; HIT=.30
start(N,lid=0)
R=random.Random(17)
def lin(idb,path,index=-1):
    for fc in curves(idb):
        if fc.data_path==path:
            for k in fc.keyframe_points: k.interpolation='LINEAR'
def damped(t,A,f,tau,ph=0): return 0 if t<=0 else A*math.exp(-t/tau)*math.sin(2*math.pi*f*t+ph)

tb=ob('棺材钢台');tb.data=tb.data.copy();tb.shape_key_add(name='Basis');sk=tb.shape_key_add(name='sag')
for i,v in enumerate(tb.data.vertices):
    z=v.co.z
    if z>.65 and abs(v.co.x)<1.24: v.co.z=z=.63;tb.data.shape_keys.key_blocks[0].data[i].co.z=sk.data[i].co.z=.63
    if z>.5: sk.data[i].co.z-=.014
    elif z>.2: sk.data[i].co.z-=.006
fall=[(1,.030),(4,.027),(7,.018),(10,0)]
ring=[(f,-damped((f-10)/30,1.0,5.2,.16)) for f in range(11,40)]
root=ob('CASKET_ROOT');z0=root.location.z
for f,h in fall: root.location.z=z0+h;root.keyframe_insert('location',index=2,frame=f)
sk.value=0;sk.keyframe_insert('value',frame=10);sk.slider_min=-1
for f,h in ring:
    root.location.z=z0+h*.014;root.keyframe_insert('location',index=2,frame=f);sk.value=-h;sk.keyframe_insert('value',frame=f)
root.location.z=z0;root.keyframe_insert('location',index=2,frame=41);sk.value=0;sk.keyframe_insert('value',frame=41)
lin(root,'location');lin(tb.data.shape_keys,'key_blocks["sag"].value')

hb=ob('CASKET_HANDLE_BARS');hb.data=hb.data.copy();me=hb.data;hb.shape_key_add(name='Basis');par=list(range(len(me.vertices)))
def fd(a):
    while par[a]!=a: par[a]=par[par[a]];a=par[a]
    return a
for e in me.edges: par[fd(e.vertices[0])]=fd(e.vertices[1])
G={}
for i in range(len(par)): G.setdefault(fd(i),[]).append(i)
SW=math.radians(14)
for side,name in((1,'R'),(-1,'L')):
    k=hb.shape_key_add(name=name)
    for g in G.values():
        X=[abs(me.vertices[i].co.x) for i in g]
        if me.vertices[g[0]].co.x*side<0: continue
        if min(X)<.310 and len(g)!=420: continue
        for i in g:
            c=me.vertices[i].co;x=abs(c.x)-.310;z=c.z-.300;w=min(1,max(0,x/.012));a=SW*w
            k.data[i].co=(side*(.310+x*math.cos(a)-z*math.sin(a)),c.y,.300+x*math.sin(a)+z*math.cos(a))
    f0=11 if side>0 else 12;fr=1.55 if side>0 else 1.42
    for f in range(1,331,2):
        t=(f-f0)/30;k.value=0 if t<=0 else math.exp(-t/3.1)*(.5-.5*math.cos(2*math.pi*fr*t));k.keyframe_insert('value',frame=f)

for cx,cy,sn,A in((-5.05,6.15,'挂秤_Benny',1.4),(-4.9,3.6,'挂秤.007',2.0)):
    piv=link(D.objects.new('SCALE_PIVOT',None));piv.location=(cx,cy,6.6);upd()
    for o in list(D.objects):
        if o.type in('MESH','EMPTY') and o.parent is None and o is not piv and o.users_collection:
            l=o.matrix_world.translation
            if o.name==sn or(abs(l.x-cx)<.34 and abs(l.y-cy)<.3 and 1.02<l.z<1.6): o.parent=piv;o.matrix_parent_inverse=piv.matrix_world.inverted();print('#swing',o.name)
    for f in range(1,N+1,6):
        t=(f-1)/30;piv.rotation_euler=(math.radians(A)*math.exp(-t/14)*math.sin(1.33*t+.9+cx),math.radians(A*.6)*math.exp(-t/12)*math.sin(1.33*t+2.2+cx),0);piv.keyframe_insert('rotation_euler',frame=f)

fm=D.materials['湿水泥地'];nt=fm.node_tree;NN=nt.nodes;LK=nt.links.new
def M(op,a,b=None,c=None):
    n=NN.new('ShaderNodeMath');n.operation=op
    for i,v in enumerate((a,b,c)):
        if v is None: continue
        if isinstance(v,(int,float)): n.inputs[i].default_value=v
        else: LK(v,n.inputs[i])
    return n.outputs[0]
geo=NN['Geometry'].outputs['Position'];sx=NN.new('ShaderNodeSeparateXYZ');LK(geo,sx.inputs[0]);X,Y=sx.outputs[0],sx.outputs[1]
def dist(cx,cy,ax=1,ay=1): return M('SQRT',M('ADD',M('POWER',M('MULTIPLY',M('SUBTRACT',X,cx),1/ax),2),M('POWER',M('MULTIPLY',M('SUBTRACT',Y,cy),1/ay),2)))
nz=NN.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=2.3;nz.inputs['Detail'].default_value=4;LK(geo,nz.inputs['Vector']);nv=M('MULTIPLY',M('SUBTRACT',nz.outputs[0],.5),1.9)
def blob(cx,cy,rx,ry): return M('SUBTRACT',1,dist(cx,cy,rx,ry))
bl=M('MAXIMUM',M('MAXIMUM',blob(-1.0,5.15,1.15,.95),blob(-.25,4.15,.75,.85)),blob(-1.1,6.6,.5,.9))
pud=NN.new('ShaderNodeMapRange');pud.interpolation_type='SMOOTHSTEP';pud.inputs['From Min'].default_value=.02;pud.inputs['From Max'].default_value=.16;LK(M('ADD',bl,nv),pud.inputs['Value']);pud=pud.outputs[0]
for src in('Map Range.001','Map Range.002'):
    s=NN[src].outputs[0];to=[l.to_socket for l in s.links];mx=M('MAXIMUM',s,pud)
    for d in to: LK(mx,d)
wet=M('MAXIMUM',NN['Map Range.001'].outputs[0],pud)
now=NN.new('ShaderNodeValue');now.name='clock'
now.outputs[0].default_value=0;now.outputs[0].keyframe_insert('default_value',frame=1);now.outputs[0].default_value=(N-1)/30;now.outputs[0].keyframe_insert('default_value',frame=N)
def ringsrc(cx,cy,times,A,lam=.035,c=.24,tau=.9):
    """render script"""
    v=NN.new('ShaderNodeValue');s=v.outputs[0]
    ks=[(1,-1.0)]
    for i,t in enumerate(times):
        f=round(t*30)+1;f1=(round(times[i+1]*30)+1) if i+1<len(times) else N+60
        if f>1: ks.append((f-1,-1.0 if i==0 else ks_age(times[i-1],f-1)))
        ks.append((f,.001))
        if i+1==len(times): ks.append((f1,(f1-f)/30))
    for f,a in ks: s.default_value=a;s.keyframe_insert('default_value',frame=f)
    r=dist(cx,cy);front=M('MULTIPLY',s,c);d=M('SUBTRACT',r,front);w=M('ADD',M('MULTIPLY',front,.38),lam*.8)
    env=M('EXPONENT',M('MULTIPLY',M('POWER',M('DIVIDE',d,w),2),-1));dec=M('MULTIPLY',M('EXPONENT',M('DIVIDE',M('MULTIPLY',s,-1),tau)),M('GREATER_THAN',s,0))
    return M('MULTIPLY',M('MULTIPLY',M('SINE',M('MULTIPLY',d,2*math.pi/lam)),env),M('MULTIPLY',dec,A))
def ks_age(t0,f): return (f-(round(t0*30)+1))/30

EDGE=-1.068
DRIPS=[((EDGE,5.33),[.70,1.9,2.9,3.95,5.05,6.4]),((EDGE,5.72),[.74,2.4,3.6,4.9]),((-1.33,5.04),[.68,1.6,2.55,3.45,4.5,5.9]),((-1.72,5.04),[.72,2.1,3.3,4.7]),((EDGE,6.35),[.78,3.1,5.4])]
hs=[ringsrc(-1.145,5.12,[HIT],.0011,.055,.34,1.5),ringsrc(-1.955,5.12,[HIT],.0011,.055,.34,1.5),ringsrc(-1.145,7.48,[HIT],.001,.055,.34,1.3),ringsrc(-.33,4.60,[HIT+.03],.0009,.04,.26,1.4)]
hs+=[ringsrc(x,y,t,.0008) for(x,y),t in DRIPS]
h=hs[0]
for q in hs[1:]: h=M('ADD',h,q)
bp=NN.new('ShaderNodeBump');bp.inputs['Strength'].default_value=1;bp.inputs['Distance'].default_value=1;LK(M('MULTIPLY',h,wet),bp.inputs['Height']);LK(NN['Bump.001'].outputs[0],bp.inputs['Normal']);LK(bp.outputs[0],NN['Principled BSDF'].inputs['Normal'])
lin(nt,'');[setattr(k,'interpolation','LINEAR') for fc in curves(nt) for k in fc.keyframe_points]

WATER=mat('drop',(.93,.97,1),.02,trans=1);ICE=mat('chip',(.82,.92,.97),.16,trans=.55,coat=.6,bump=.4,scale=90)
def small(name,m,seed,sub=1,jag=.0):
    me=D.meshes.new(name);bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=sub,radius=1);r=random.Random(seed)
    for v in bm.verts: v.co*=1+r.uniform(-jag,jag)
    bm.to_mesh(me);bm.free();me.materials.append(m)
    if not jag: me.shade_smooth()
    return me
DROP=small('waterdrop',WATER,1,2);CH=[small(f'chip{i}',ICE,i+5,1,.42) for i in range(6)]
g=9.81
def fly(o,p,v,t0,floor=0.0,bounces=(),spin=None,after='stay',r=.003):
    """render script"""
    t=t0;pos=Vector(p);vel=Vector(v);bs=list(bounces);o.location=pos;o.keyframe_insert('location',frame=1);ang=Vector(o.rotation_euler);f=math.floor(t0*30)+1;o.keyframe_insert('location',frame=f)
    if spin: o.keyframe_insert('rotation_euler',frame=f)
    n=0
    while n<60:
        n+=1;f+=1;tt=(f-1)/30;dt=tt-t;fl=floor
        if callable(floor): fl=floor(pos)
        q=pos+vel*dt+Vector((0,0,-.5*g*dt*dt));vz=vel.z-g*dt
        if q.z<=fl+r and vz<0:
            q.z=fl+r
            if bs: e=bs.pop(0);vel=Vector((vel.x*.6,vel.y*.6,-vz*e))
            else:
                o.location=q;o.keyframe_insert('location',frame=f);break
        else: vel.z=vz
        pos=q;t=tt;o.location=pos;o.keyframe_insert('location',frame=f)
        if spin: ang+=Vector(spin)*dt;o.rotation_euler=ang;o.keyframe_insert('rotation_euler',frame=f)
    lin(o,'location')
    if after=='gone': vis(o,1,False);vis(o,math.floor(t0*30)+1,True);vis(o,f+1,False)
    return f
def obj(me,s,p,coll='SHOCK'):
    o=link(D.objects.new(me.name,me),coll);o.scale=s if isinstance(s,tuple) else(s,s,s);o.location=p;o.rotation_euler=[R.uniform(0,6) for _ in range(3)];return o
TOP=.66
def tabletop(p): return TOP if(-2.025<p.x<-1.075 and 5.05<p.y<7.55) else 0
def rim():
    if R.random()<.6: return Vector((R.uniform(-1.185,-1.085),R.uniform(5.1,7.3),TOP+.002)),Vector((1,0,0))
    return Vector((R.uniform(-1.98,-1.1),R.uniform(5.06,5.23),TOP+.002)),Vector((0,-1,0))
for i in range(70):
    p,out=rim();s=R.uniform(.004,.011);o=obj(CH[i%6],(s,s*R.uniform(.6,1),s*R.uniform(.4,.8)),p);p.z+=s*.4
    v=out*R.uniform(-.1,.45)+Vector((R.uniform(-.2,.2),R.uniform(-.2,.2),R.uniform(.45,1.15)));fly(o,p,v,HIT+R.uniform(0,.03),tabletop,(.35,.2),[R.uniform(-14,14) for _ in range(3)],r=s*.4)
for i in range(80):
    p,out=rim();s=R.uniform(.0014,.0036);o=obj(DROP,(s,s,s*1.25),p);o.rotation_euler=(0,0,0)
    v=out*R.uniform(.2,.9)+Vector((R.uniform(-.25,.25),R.uniform(-.25,.25),R.uniform(.2,1.2)));fly(o,p,v,HIT+R.uniform(0,.05),0,(),after='gone',r=.001)
for i in range(110):
    a=R.uniform(0,6.28);d=R.uniform(.05,.9);p=Vector((-1.1+math.cos(a)*d*1.1,5.0+math.sin(a)*d,0));s=R.uniform(.004,.012);p.z=s*.4;o=obj(CH[i%6],(s,s*R.uniform(.6,1),s*R.uniform(.4,.8)),p)
    k=max(.05,1-d);fly(o,p,(R.uniform(-.06,.06),R.uniform(-.06,.06),R.uniform(.12,.42)*k),HIT+.02+d*.05,0,(.3,),[R.uniform(-6,6)*k for _ in range(3)],r=s*.4)
def drip(x,y,t):
    T0=t-math.sqrt(2*.615/g);o=obj(DROP,(.0026,.0026,.0036),(x,y,.615));o.rotation_euler=(0,0,0);fly(o,(x,y,.615),(0,0,0),T0,0,(),after='gone',r=.001)
    for i in range(5):
        a=i*1.256+R.uniform(0,1);s=R.uniform(.0008,.0016);q=obj(DROP,s,(x,y,.002));fly(q,(x,y,.002),(math.cos(a)*.16,math.sin(a)*.16,R.uniform(.45,.85)),t,0,(),after='gone',r=.0005)
for(x,y),ts in DRIPS:
    for t in ts: drip(x,y,t)

x0,x1,y0,y1,ST=-1.25,.75,3.25,5.0,.005
xs=np.arange(x0,x1,ST);ys=np.arange(y0,y1,ST);XX,YY=np.meshgrid(xs,ys)
rg=np.random.default_rng(17)
def vnoise(sc,seed):
    r=np.random.default_rng(seed);n=64;G_=r.random((n,n));u=XX/sc+20;v=YY/sc+20;i=np.floor(u).astype(int);j=np.floor(v).astype(int);a=u-i;b=v-j;a=a*a*(3-2*a);b=b*b*(3-2*b);g_=lambda p,q:G_[p%n,q%n];return (g_(i,j)*(1-a)+g_(i+1,j)*a)*(1-b)+(g_(i,j+1)*(1-a)+g_(i+1,j+1)*a)*b
H=(vnoise(.42,1)*.55+vnoise(.16,2)*.3+vnoise(.05,3)*.15-.55)*.026
H=np.minimum(H,.0045+vnoise(.02,4)*.002)+(vnoise(.013,5)-.5)*.0022+(vnoise(.0075,6)-.5)*.0012
def boot(cx,cy,ang,left,depth):
    global H
    c,s=math.cos(ang),math.sin(ang);u=(XX-cx)*c+(YY-cy)*s;v=-(XX-cx)*s+(YY-cy)*c;v=v*(1 if left else -1)
    wdt=np.where(u>0,.052-.35*np.clip(u-.07,0,1)**1.5*2,.036+.0*u);mid=np.where(u>-.02,.008,0)
    d=np.maximum(np.abs(v-mid)-wdt,np.abs(u)-.148);sole=d<0;waist=(u>-.055)&(u<-.02)
    lug=(np.sin(u*2*math.pi/.021+np.abs(v)*70)>.1)
    H=np.where(sole&~waist,np.where(lug,-.002,np.minimum(H,.0022)),H);rim=np.exp(-((d-.007)/.006)**2)*(d>=0)*depth;H=np.where(H>-.001,H+rim,H)
for lane in(-.42,.40):
    for man in range(3):
        for st in range(7):
            t=st/6;px=lane*(.8 if st<3 else 1)+(-.95)*t**1.6+R.uniform(-.03,.03);py=3.45+man*.17+st*.235+R.uniform(-.03,.03);ang=math.pi/2+.55*t+R.uniform(-.12,.12);l=(st+man)%2==0
            boot(px+(-.1 if l else .1)*math.cos(ang-math.pi/2),py+(-.1 if l else .1)*math.sin(ang-math.pi/2),ang,l,R.uniform(.002,.005))
ed=np.minimum(np.minimum(XX-x0,x1-XX),np.minimum(YY-y0,y1-YY));H=H-np.clip(.16-ed,0,1)*.09
ny,nx=XX.shape;co=np.stack([XX,YY,np.maximum(H,-.004)],-1).reshape(-1,3);keep=(H>-.0025)
ii=np.arange(nx*ny).reshape(ny,nx);kq=keep[:-1,:-1]|keep[1:,:-1]|keep[:-1,1:]|keep[1:,1:];F_=np.stack([ii[:-1,:-1],ii[:-1,1:],ii[1:,1:],ii[1:,:-1]],-1)[kq]
SL=mat('slush',(.20,.215,.225),.2,trans=.45,coat=.5,bump=.5,scale=220)
me=D.meshes.new('slush');me.from_pydata(co.tolist(),[],F_.tolist());me.materials.append(SL);me.shade_smooth();sl=link(D.objects.new('SLUSH',me));print('#slush verts',len(co),'faces',len(F_))

SC=link(D.objects.new('DIAL',None));SC.location=(-.40,4.72,0);SC.rotation_euler=(0,0,math.radians(15))
PAINT=mat('scalepaint',(.50,.53,.50),.38,coat=.25,bump=.25,scale=30);STEEL=D.materials['不锈钢'];FACE=mat('dialface',(.80,.78,.70),.45);INK=mat('ink',(.02,.02,.02),.6);RED=mat('needle',(.55,.02,.015),.35)
def bm_obj(name,build,m,parent=SC,loc=(0,0,0),rot=(0,0,0),bev=0):
    me=D.meshes.new(name);bm=bmesh.new();build(bm);bm.to_mesh(me);bm.free();me.materials.append(m);o=link(D.objects.new(name,me));o.parent=parent;o.location=loc;o.rotation_euler=rot
    if bev: b=o.modifiers.new('b','BEVEL');b.width=bev;b.segments=3;b.limit_method='ANGLE'
    me.shade_smooth() if bev else None
    if bev: me.set_sharp_from_angle(angle=math.radians(40))
    return o
cube=lambda sx_,sy,sz,taper=1:(lambda bm:[setattr(v,'co',Vector((v.co.x*sx_*(taper if v.co.z>0 else 1),v.co.y*sy*(taper if v.co.z>0 else 1),v.co.z*sz))) for v in bmesh.ops.create_cube(bm,size=1)['verts']])
cyl=lambda r,d,n=64,r2=None:(lambda bm:bmesh.ops.create_cone(bm,cap_ends=True,segments=n,radius1=r,radius2=r2 or r,depth=d))
bm_obj('body',cube(.25,.19,.26,.86),PAINT,loc=(0,0,.15),bev=.016);bm_obj('foot',cube(.28,.22,.022),PAINT,loc=(0,0,.012),bev=.006)
bm_obj('neck',cyl(.035,.05,32),STEEL,loc=(0,0,.30),bev=.004);bm_obj('pan',cube(.34,.28,.010),STEEL,loc=(0,0,.327),bev=.004)
for sx_,sy,l,w in((0,.138,.34,.006),(0,-.138,.34,.006),(.168,0,.006,.28),(-.168,0,.006,.28)): bm_obj('lip',cube(l,w,.022),STEEL,loc=(sx_,sy,.338),bev=.002)
PAN=link(D.objects.new('PAN',None));PAN.parent=SC
for o in SC.children:
    if o.name.split('.')[0] in('neck','pan','lip'): o.parent=PAN
DF=link(D.objects.new('DIALFACE',None));DF.parent=SC;DF.location=(0,-.099,.152);DF.rotation_euler=(math.radians(90-4),0,0)
bm_obj('bezel',cyl(.108,.020,96,.104),STEEL,DF,(0,0,0),bev=.003);bm_obj('face',cyl(.097,.003,96),FACE,DF,(0,0,.0105))
def ticks(bm):
    for i in range(60):
        a=2*math.pi*i/60;l,w=(.015,.0022) if i%5==0 else(.008,.0011);bmesh.ops.create_cube(bm,size=1,matrix=Matrix.Rotation(-a,4,'Z')@Matrix.Translation((0,.090-l/2,0))@Matrix.Diagonal((w,l,.0006,1)))
bm_obj('ticks',ticks,INK,DF,(0,0,.0123))
def num(s,x,y,h):
    cu=D.curves.new('num','FONT');cu.body=s;cu.font=T.font('NotoSansSC-Bold.otf');cu.size=h;cu.align_x='CENTER';cu.align_y='CENTER';cu.materials.append(INK);o=link(D.objects.new('num',cu));o.parent=DF;o.location=(x,y,.0126)
for i in range(12): a=2*math.pi*i/12;num(str(i*5),math.sin(a)*.064,math.cos(a)*.064,.019)
num('LB',0,-.030,.015)
def ndl(bm):
    v=[bm.verts.new(p) for p in((-.0035,-.022,0),(.0035,-.022,0),(.0022,.02,0),(.0006,.082,0),(-.0006,.082,0),(-.0022,.02,0))];f=bm.faces.new(v);r=bmesh.ops.extrude_face_region(bm,geom=[f]);bmesh.ops.translate(bm,verts=[q for q in r['geom'] if isinstance(q,bmesh.types.BMVert)],vec=(0,0,.0012))
nd=bm_obj('hand',ndl,RED,DF,(0,0,.0155));bm_obj('hub',cyl(.008,.006,32),STEEL,DF,(0,0,.017),bev=.001)
LBS=14.0
def pounds(t):
    v=LBS+damped(t,49,1.12,1.75)+damped(t,1.5,6.7,1.6)+damped(t,.35,3.1,7)
    if v<0: v=.5*abs(math.sin(t*31))*math.exp(-max(0,t)/2)
    return min(v,58.6)
for f in range(1,N+1):
    t=(f-1)/30-HIT-.03;v=pounds(t);nd.rotation_euler.z=-math.radians(v*6);nd.keyframe_insert('rotation_euler',index=2,frame=f)
    PAN.location.z=-.00016*(v-LBS);PAN.keyframe_insert('location',index=2,frame=f)
def fish(src,loc,yaw,length,roll,seed):
    o=ob(src).copy();o.animation_data_clear();link(o);o.parent=None;o.matrix_world=Matrix();me=o.data;n=len(me.vertices);co=np.empty(n*3);me.vertices.foreach_get('co',co);co=co.reshape(-1,3);c=(co.max(0)+co.min(0))/2;w_,vec=np.linalg.eigh(np.cov((co-c).T));ax=[Vector(vec[:,k]).normalized() for k in(2,1,0)]
    if ax[0].cross(ax[1]).dot(ax[2])<0: ax[2].negate()
    B=Matrix(ax).to_4x4();q=(co-c)@np.array([list(a) for a in ax]).T;k=length/(q[:,0].max()-q[:,0].min());zl=np.percentile(q[:,2],4)*k
    o.parent=PAN;o.matrix_parent_inverse=Matrix();M0=Matrix.Translation(Vector(loc)+Vector((0,0,-zl)))@Matrix.Rotation(yaw,4,'Z')@Matrix.Rotation(roll,4,'X')@Matrix.Scale(k,4)@B@Matrix.Translation(-Vector(c));o.matrix_basis=M0;o.hide_render=False
    p0=o.location.copy()
    for f in range(9,40):
        t=(f-1)/30-HIT;h=0
        if t>0: h=.020*max(0,math.sin(math.pi*t/.13)) if t<.13 else(.006*max(0,math.sin(math.pi*(t-.13)/.08)) if t<.21 else 0)
        o.location=p0+Vector((0,0,h));o.keyframe_insert('location',frame=f)
    print('#fish',src,round(k,3));return o
fish('筐里红鲷1',(.01,-.055,.333),math.radians(4),.44,math.radians(6),1)
fish('筐里红鲷2',(-.03,.06,.345),math.radians(176),.41,math.radians(-8),2)
for i in range(46):
    s=R.uniform(.006,.015);q=SC.matrix_world;upd();p=SC.matrix_world@Vector((R.uniform(-.15,.15),R.uniform(-.0,.12),.333+s*.4));o=obj(CH[i%6],(s,s*.8,s*.6),p);fly(o,p,(R.uniform(-.05,.05),R.uniform(-.05,.05),R.uniform(.1,.38)),HIT+.04,.333,(.3,),[R.uniform(-5,5) for _ in range(3)],r=s*.4)

cam=camera([dict(t=0,p=(.10,2.98,.17),at=(-1.02,5.4,.42),mm=30,f=5.6,focus=(-.43,4.6,.16)),
 dict(t=1.2,p=(.02,3.50,.145),at=(-.92,5.4,.37),mm=30,f=4,focus=(-.43,4.6,.16)),
 dict(t=2.7,p=(-.10,3.92,.17),at=(-.70,5.2,.25),mm=32,f=3.2,focus=(-.43,4.6,.16)),
 dict(t=4.2,p=(-.46,4.02,.25),at=(-.72,5.2,.13),mm=31,f=3.2,focus=(-.45,4.65,.17)),
 dict(t=5.8,p=(-.80,4.22,.56),at=(-1.10,5.5,.64),mm=31,f=3.2,focus=(-1.1,5.35,.65)),
 dict(t=7.4,p=(-.94,4.40,1.04),at=(-1.33,5.75,.90),mm=30,f=3.5,focus=(-1.2,5.6,.9)),
 dict(t=9.4,p=(-1.07,4.50,1.46),at=(-1.44,5.85,1.08),mm=30,f=4,focus=(-1.45,5.5,1.2)),
 dict(t=11.6,p=(-1.08,4.62,1.70),at=(-1.50,5.95,1.13),mm=31,f=4.5,focus=(-1.42,5.6,1.25)),
 dict(t=13.3,p=(-.95,5.00,1.63),at=(-1.46,6.15,1.15),mm=33,f=4.3,focus=(-1.40,5.8,1.25)),
 dict(t=15,p=(-.90,5.80,1.52),at=(-1.47,6.52,1.23),mm=36,f=4,focus=(-1.44,6.5,1.26))],seed=17,hand=1.1)
T.shake_camera(cam,round(HIT*30)+1,.010,12,3)

T.narr('他们扛了半辈子的鱼，一箱有多重，上手一掂就知道。',F(5.6),F(10.2))
L=T.note('青铜棺材　3.8万美元',(-1.55,5.55,1.36),(-1.62,5.42,1.235),F(11.0),F(13.6),size=.06)

dim([(0,.34),(5,.32),(13,.17),(15,.16)])
k0=area((.6,3.9,2.9),(-1.2,6.0,.7),.35,34,(1,.95,.88),'front',120)
for t,w in((0,34),(6,30),(13.5,0)): key(k0.data,'energy',F(t),w)
LP=link(D.objects.new('LAMP_PIVOT',None));LP.location=(-2.55,6.35,6.45);upd()
kl=area((-2.55,6.35,2.15),(-1.45,6.95,1.2),.16,60,(.80,.90,1),'lamp',120);kl.visible_camera=False
for t,w in((0,60),(9,60),(14.5,26)): key(kl.data,'energy',F(t),w)
q=kl.rotation_euler.to_quaternion()
sh=bm_obj('shade',lambda bm:bmesh.ops.create_cone(bm,cap_ends=False,segments=48,radius1=.15,radius2=.035,depth=.12),mat('enamel',(.03,.07,.06),.3,coat=.6),None,Vector(kl.location)+q@Vector((0,0,.055)));sh.rotation_euler=kl.rotation_euler;sh.modifiers.new('s','SOLIDIFY').thickness=.003;sh.data.shade_smooth()
bb_=bm_obj('bulb',lambda bm:bmesh.ops.create_uvsphere(bm,u_segments=20,v_segments=12,radius=.032),mat('bulb',(.85,.93,1),.4,emit=9),None,Vector(kl.location)+q@Vector((0,0,.03)));bb_.visible_shadow=False;sh.visible_shadow=False
top=Vector(kl.location)+q@Vector((0,0,.12));L_=Vector((-2.55,6.35,6.45))-top
cd=bm_obj('cord',cyl(.004,L_.length,8),mat('cord',(.015,.015,.015),.6),None,top+L_/2);cd.rotation_euler=L_.to_track_quat('Z','Y').to_euler()
upd()
for o in(kl,sh,bb_,cd): o.parent=LP;o.matrix_parent_inverse=LP.matrix_world.inverted()
for f in range(1,N+1,4):
    t=(f-1)/30;a=math.exp(-t/16);LP.rotation_euler=(math.radians(2.4)*a*math.sin(1.52*t+.5),math.radians(1.5)*a*math.sin(1.52*t+1.4),0);LP.keyframe_insert('rotation_euler',frame=f)
T.finish(sc().camera)
