"""render script"""
import bpy,bmesh,math,os,sys,re
import numpy as np
from mathutils import Vector,Matrix,noise
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.join(HERE,'..','lib'))
import cabin_fx as X
D=bpy.data;S=bpy.context.scene;rs=np.random.RandomState(11);C0=np.array((0,.675,0))
bpy.context.view_layer.update()
def msg(*a):print('打印',*a,flush=True)

_,_,f=X.glass_outer();fit=[float(v) for v in f.c]
KILL=('BODY','DOOR_','WHEEL_','CASKET','LID_','ROSE','LEAF','GYP','STEMS','TRAY','PINE','BOARD','TACK','FRAME','DROPS','MATTRESS','KEYHOLE','iPhone','圣卡','棺材把手','白玫瑰','花_','叶_','外后视镜','前门玻璃','风挡_水珠','风挡_雾气','育空','路灯','隧道','霓虹','橱窗','PHOTO','棺盖流光','纸杯_占','棺材','方向盘_盾徽','盾徽')
NEEDW=[o for o in D.objects if o.type in('MESH','CURVE','FONT','EMPTY')]
W={o.name:o.matrix_world.copy() for o in NEEDW}
keep=[]
for o in list(D.objects):
    n=o.name
    if o.type in('CAMERA','LIGHT') or n.startswith(KILL) and n not in('HEARSE_ROOT',):
        D.objects.remove(o)
for o in list(D.objects):
    if o.name!='HEARSE_ROOT':keep.append(o)

for o in keep:
    if o.parent is None:o.matrix_parent_inverse.identity();o.matrix_basis=W[o.name]
for o in [o for o in keep if o.type=='MESH' and not o.data.vertices]:keep.remove(o);D.objects.remove(o)
bpy.context.view_layer.update()
CAR=D.objects['HEARSE_ROOT'];CAR.name='HERO_cabin_CAR'
for c in list(D.collections):D.collections.remove(c)
HC=D.collections.new('HERO_cabin');S.collection.children.link(HC)
ROOT=D.objects.new('HERO_cabin_ROOT',None);ROOT.empty_display_size=.5;HC.objects.link(ROOT)
for o in list(S.collection.objects):S.collection.objects.unlink(o)
HC.objects.link(CAR)
for o in keep:
    HC.objects.link(o)
    if o.parent is None:m=o.matrix_world.copy();o.parent=CAR;o.matrix_parent_inverse.identity();o.matrix_basis=m
def put(o):
    if o.name not in HC.objects:
        for c in list(o.users_collection):c.objects.unlink(o)
        HC.objects.link(o)
    return o
_a=X.add
def add(name,data,parent=0,loc=(0,0,0)):return put(_a(name,data,parent,loc))
X.add=add
bpy.context.view_layer.update()
def rm(*names):
    for n in names:
        for o in [o for o in D.objects if o.name==n or re.fullmatch(re.escape(n)+r'\.\d{3}',o.name)]:D.objects.remove(o)
def M(n,*a,**k):return D.materials.get(n) or X.plain(n,*a,**k)
def grid(P,nu,nv,wrapu=False):
    F=[]
    for i in range(nu-(0 if wrapu else 1)):
        for j in range(nv-1):a=i*nv+j;b=((i+1)%nu)*nv+j;F.append((a,b,b+1,a+1))
    return F
def lathe(name,prof,mat,n=40,axis='z',loc=(0,0,0)):
    """render script"""
    V=[];m=len(prof)
    for i in range(n):
        a=2*math.pi*i/n
        for r,h in prof:p=(r*math.cos(a),r*math.sin(a),h);V.append(p if axis=='z' else (p[2],p[0],p[1]))
    return add(name,X.mesh(name,V,grid(None,n,m,True),mat),loc=loc)
def rbox(name,lo,hi,mat,r=.004,seg=3,loc=(0,0,0)):
    bm=bmesh.new();bmesh.ops.create_cube(bm,size=1)
    for v in bm.verts:v.co=Vector([(lo[i]+hi[i])/2+v.co[i]*(hi[i]-lo[i]) for i in range(3)])
    bmesh.ops.bevel(bm,geom=list(bm.edges),offset=r,segments=seg,profile=.5,affect='EDGES');m=D.meshes.new(name);bm.to_mesh(m);bm.free();m.polygons.foreach_set('use_smooth',[True]*len(m.polygons));m.materials.append(mat);return add(name,m,loc=loc)
def sweep(name,P,N,sec,mat,closed=False):
    """render script"""
    P=[Vector(p) for p in P];k=len(sec(0) if callable(sec) else sec);V=[];n=len(P)
    for i,p in enumerate(P):
        t=(P[(i+1)%n]-P[i-1]) if closed else (P[min(i+1,n-1)]-P[max(i-1,0)]);t.normalize();h=Vector(N[i]);h=(h-t*h.dot(t)).normalized();s=t.cross(h)
        V+=[p+s*a+h*b for a,b in (sec(i/(n-1)) if callable(sec) else sec)]
    F=[(i*k+j,i*k+(j+1)%k,((i+1)%n)*k+(j+1)%k,((i+1)%n)*k+j) for i in range(n if closed else n-1) for j in range(k)]
    if not closed:F+=[tuple(range(k))[::-1],tuple((n-1)*k+j for j in range(k))]
    return add(name,X.mesh(name,V,F,mat))
def oval(w,h,n=18,e=2.8):return [(w/2*math.copysign(abs(math.cos(a))**(2/e),math.cos(a)),h/2*math.copysign(abs(math.sin(a))**(2/e),math.sin(a))) for a in np.arange(n)*2*math.pi/n]

for n_ in('仪表罩','仪表台_上软包','仪表罩缝线','除霜口','感应器盒'):
    o=X.ob(n_,'MESH')
    if not o:continue
    P=X.verts(o);z=f(P[:,0],P[:,1])-.022;k=(P[:,2]>z)&(P[:,1]>-1.3);msg('压到玻璃下',n_,int(k.sum()),round(float((P[k,2]-z[k]).max()) if k.any() else 0,3));P[k,2]=z[k];I=np.array(X.car(o).inverted());o.data.vertices.foreach_set('co',(P@I[:3,:3].T+I[:3,3]).astype(np.float32).ravel());o.data.update()
for n_ in('遮阳板_左','遮阳板_右','遮阳板杆_左','遮阳板杆_右'):
    o=D.objects[n_];o.location+=Vector((0,.045,-.006))

def ws(u,v):
    x=u*(.785-.158*v);yb=-1.17+.25*(np.abs(u)**2.4);yt=-.352+.068*u*u;return x,yb+(yt-yb)*v
nu,nv=61,41;U,Vv=np.meshgrid(np.linspace(-1,1,nu),np.linspace(0,1,nv),indexing='ij');gx,gy=ws(U.ravel(),Vv.ravel());out=X.surf(f,gx,gy);inn=X.surf(f,gx,gy,-.0054);n=len(out);G=grid(None,nu,nv)
rim=[i*nv for i in range(nu)]+[(nu-1)*nv+j for j in range(1,nv)]+[i*nv+nv-1 for i in range(nu-2,-1,-1)]+[j for j in range(nv-2,0,-1)]
F=G+[tuple(n+i for i in q[::-1]) for q in G]+[(rim[k],n+rim[k],n+rim[(k+1)%len(rim)],rim[(k+1)%len(rim)]) for k in range(len(rim))]
gm,t=X.shader('CAB_风挡玻璃');gl=t.n('BsdfGlossy');gl.inputs['Roughness'].default_value=.015;tr=t.n('BsdfTransparent');tr.inputs[0].default_value=(.955,.985,.965,1);fr=t.n('Fresnel');fr.inputs['IOR'].default_value=1.52;ge=t.n('NewGeometry');mx=t.n('MixShader')
fz=t.m('MINIMUM',fr.outputs[0],.85);t.put(mx.inputs[0],t.m('MULTIPLY',fz,t.m('SUBTRACT',1.,ge.outputs['Backfacing'])));t.L(tr.outputs[0],mx.inputs[1]);t.L(gl.outputs[0],mx.inputs[2])
eg=t.n('BsdfPrincipled');eg.inputs['Base Color'].default_value=(.03,.10,.075,1);eg.inputs['Roughness'].default_value=.25;m2=t.n('MixShader');at=t.n('Attribute',attribute_name='edge');t.L(at.outputs['Fac'],m2.inputs[0]);t.L(mx.outputs[0],m2.inputs[1]);t.L(eg.outputs[0],m2.inputs[2]);t.L(m2.outputs[0],t.out.inputs[0])
me=X.mesh('WINDSHIELD',np.r_[out,inn],F,gm);me['fit']=fit;me['outer']=n;a=me.attributes.new('edge','FLOAT','FACE');a.data.foreach_set('value',[0.]*(2*len(G))+[1.]*len(rim));wsd=add('WINDSHIELD',me)

nu2,nv2=121,81;U,Vv=np.meshgrid(np.linspace(-1,1,nu2),np.linspace(0,1,nv2),indexing='ij');gx,gy=ws(U.ravel(),Vv.ravel());P=X.surf(f,gx,gy,-.0060);sl=1.13
cand=np.stack([gx.reshape(nu2,nv2),gy.reshape(nu2,nv2)*sl],-1);mir=np.hypot(gx/.11,(gy+.41)/.085);e=[]
for nm,B in(('b',cand[:,0]),('t',cand[:,-1]),('s',np.r_[cand[0],cand[-1]])):e.append(np.sqrt(((np.stack([gx,gy*sl],-1)[:,None]-B[None])**2).sum(-1)).min(1))
wd={'b':.055,'t':.050,'s':.030};d=np.minimum.reduce([e[0]-wd['b'],e[1]-wd['t'],e[2]-wd['s'],(mir-1)*.085])
fm,t=X.shader('CAB_黑点带');tc=t.n('TexCoord').outputs['Object'];at=t.n('Attribute',attribute_name='d');sp=t.n('SeparateXYZ');t.L(tc,sp.inputs[0]);px=.0034
def cell(o1,o2):
    a=t.m('SUBTRACT',t.m('FRACT',t.m('ADD',t.m('DIVIDE',sp.outputs[0],px),o1)),.5);b=t.m('SUBTRACT',t.m('FRACT',t.m('ADD',t.m('DIVIDE',t.m('MULTIPLY',sp.outputs[1],sl),px*1.732),o2)),.5);b=t.m('MULTIPLY',b,1.732);return t.m('SQRT',t.m('ADD',t.m('MULTIPLY',a,a),t.m('MULTIPLY',b,b)))
dd=t.m('MINIMUM',cell(0.,0.),cell(.5,.5));r=t.m('MULTIPLY',t.m('SUBTRACT',1.,t.m('DIVIDE',at.outputs['Fac'],.020)),.46);fac=t.m('MAXIMUM',t.m('LESS_THAN',at.outputs['Fac'],0.),t.m('MULTIPLY',t.m('LESS_THAN',at.outputs['Fac'],.020),t.m('LESS_THAN',dd,r)))
b=t.n('BsdfPrincipled');b.inputs['Base Color'].default_value=(.006,.006,.007,1);b.inputs['Roughness'].default_value=.35;X.over(t,fac,b.outputs[0]);fme=X.mesh('WINDSHIELD_FRIT',P,grid(None,nu2,nv2),fm);a=fme.attributes.new('d','FLOAT','POINT');a.data.foreach_set('value',d.astype(np.float32));add('WINDSHIELD_FRIT',fme)

hm,t=X.shader('CAB_内侧薄雾');tc=t.n('TexCoord').outputs['Object'];sp=t.n('SeparateXYZ');t.L(tc,sp.inputs[0]);sm=t.step(X._box(t,tc,'dust',.7,(.2,.1,1.1)),.05,.5);fi=t.step(X._box(t,tc,'finger',.24,(.1,.2,.3)),.2,.65);zone=t.step(t.noise(tc,3.3,3),.52,.68)
w=t.n('TexWave',wave_type='RINGS',rings_direction='Z');t.L(tc,w.inputs['Vector']);w.inputs['Scale'].default_value=5.5;w.inputs['Distortion'].default_value=3;w.inputs['Detail'].default_value=3;arc=t.step(w.outputs['Fac'],.55,.95)
fa=t.m('ADD',t.m('ADD',.006,t.m('MULTIPLY',sm,.030)),t.m('ADD',t.m('MULTIPLY',t.m('MULTIPLY',fi,zone),.055),t.m('MULTIPLY',t.m('MULTIPLY',arc,zone),.030)));tl=t.n('BsdfTranslucent');tl.inputs[0].default_value=(.7,.72,.74,1);X.over(t,fa,tl.outputs[0])
hz=add('WINDSHIELD_HAZE',X.mesh('WINDSHIELD_HAZE',X.surf(f,*ws(np.linspace(-1,1,31).repeat(21),np.tile(np.linspace(0,1,21),31)),-.0068),grid(None,31,21),hm));hz.visible_shadow=False
msg('风挡',me.vertices[0].co[:],'厚5.4mm')

cl=M('N_顶棚布',(.03,.03,.032),.95);pl=M('N_黑塑料细',(.02,.02,.02),.5);rb=M('N_橡胶',(.012,.012,.012),.75);soft=M('N_软塑',(.02,.02,.02),.6)
for s,k in((1,'L'),(-1,'R')):
    v=np.linspace(-.03,1.04,36);x,y=ws(np.full(36,s*.955),v);P=X.surf(f,x,y,-.026);nn=X.surf(f,x,y,1.)-X.surf(f,x,y,0.);sweep('A_PILLAR_'+k,P,nn,lambda u:oval(.098-.022*u,.030,22,3.2),cl)
    P=X.surf(f,*ws(np.full(36,s*1.004),v),-.004);sweep('A_PILLAR_SEAL_'+k,P,nn,oval(.013,.017,10),rb)

    def gp(y,z):return np.stack([s*(.812-.165*np.clip((z-1.14)/.51,0,1.2)**1.18-.012*((y+.25)/.55)**2),y,z],-1)
    top=lambda y:1.20+.44*np.clip((y+.86)/.70,0,1)**.62 if True else 0
    n1,n2=40,24;Y,T=np.meshgrid(np.linspace(-.80,.315,n1),np.linspace(0,1,n2),indexing='ij');zt=top(Y);Z=1.115+(zt-1.115)*T;A=gp(Y.ravel(),Z.ravel());B=A.copy();B[:,0]-=s*.0042;g=grid(None,n1,n2);r=[i*n2+n2-1 for i in range(n1)]
    F=g+[tuple(len(A)+i for i in q[::-1]) for q in g]+[(r[i],len(A)+r[i],len(A)+r[i+1],r[i+1]) for i in range(n1-1)];gm2=D.materials.get('CAB_门玻璃') or gm.copy();gm2.name='CAB_门玻璃';dm=X.mesh('DOOR_GLASS_'+k,np.r_[A,B],F,gm2);a=dm.attributes.new('edge','FLOAT','FACE');a.data.foreach_set('value',[0.]*(2*len(g))+[1.]*(n1-1));q=add('DOOR_GLASS_'+k,dm)
    ys=np.linspace(-.80,.315,46);path=[gp(y_,top(y_)+.004) for y_ in ys]+[gp(.322,z_) for z_ in np.linspace(1.62,1.14,16)];nr=[Vector((-s,0,.32))]*len(path);sweep('DOOR_FRAME_'+k,[Vector(p)-Vector((s*.016,0,-.012)) for p in path],nr,oval(.040,.030,16,3.4),pl);sweep('DOOR_SEAL_'+k,[Vector(p)-Vector((s*.006,0,.004)) for p in path],nr,oval(.012,.016,10),rb)
    sweep('BELT_SEAL_'+k,[gp(y_,1.142)-np.array((s*.007,0,0)) for y_ in np.linspace(-.80,.32,20)],[(0,0,1)]*20,oval(.012,.016,10),rb)

    z=np.linspace(.44,1.66,34);xx=np.where(z<1.12,.742,.742-.118*((z-1.12)/.54)**1.25);sweep('B_PILLAR_'+k,np.stack([s*(xx+.004),np.full(34,.398)+.012*(z-1),z],-1),[(-s,0,.12)]*34,lambda u:oval(.150-.02*u,.034,24,4.2),cl if 0 else soft)

    sweep('SILL_'+k,[(s*.655,y_,.452+.0*y_) for y_ in np.linspace(-.86,.34,24)],[(0,0,1)]*24,oval(.052,.016,14,4),pl)
u=np.linspace(-.97,.97,50);x,y=ws(u,np.full(50,1.));sweep('WINDSHIELD_HEADER',X.surf(f,x,y+.002,-.017),[(0,-.5,.87)]*50,oval(.050,.016,16,3.4),cl)
u=np.linspace(-1,1,50);x,y=ws(u,np.full(50,0.));sweep('WINDSHIELD_COWL',X.surf(f,x,y+.022,-.012),[(0,-.5,.87)]*50,oval(.044,.008,14,4),pl)

st=M('N_不锈钢',(.55,.55,.55),.3);st0=st.copy();st0.name='CAB_不锈钢地板'
rm('后厢_底板');W2=.578;y0,y1=.644,3.428;nx=233;xs=np.linspace(-W2,W2,nx);prof=.0045*np.clip(np.sin(xs/.0415*2*math.pi)*2.4,-1,1)*np.clip((np.abs(xs)-.150)/.02,0,1)*np.clip((.555-np.abs(xs))/.01,0,1);ysx=np.linspace(y0,y1,73)
V=[]
for x_,p_ in zip(xs,prof):
    for y_ in ysx:e_=min(1,max(0,min(y_-y0-.03,y1-.03-y_)/.012));V.append((x_,y_,.6905+p_*e_*.75+.0007*noise.noise((x_*5,y_*4,2))))
o=add('DECK',X.mesh('DECK',V,grid(None,nx,73),st0));md=o.modifiers.new('厚','SOLIDIFY');md.thickness=.0025
rbox('DECK_BASE',(-W2,y0,.645),(W2,y1,.684),M('N_后厢地板',(.02,.02,.02),.7),.004)

sv=[];sf=[]
def screw(x,y,z,r=.0052):
    b=len(sv);a0=noise.noise((x*91,y*77,0))*6
    for r_,h_ in((r,0),(r*.92,.0011),(r*.55,.0019),(r*.36,.0019),(r*.33,.0004),(0.0001,.0004)):
        for i in range(12):
            a=a0+i*math.pi/6;rr=r_*(1 if r_>r*.37 or i%2 else .8);sv.append((x+rr*math.cos(a),y+rr*math.sin(a),z+h_))
    for k in range(5):
        for i in range(12):sf.append((b+k*12+i,b+k*12+(i+1)%12,b+k*12+12+(i+1)%12,b+k*12+12+i))
for x_ in(-.560,.560):
    for y_ in np.arange(.70,3.46,.245):screw(x_,y_,.6905)
for x_ in(-.12,.12,-.40,.40):
    for y_ in np.arange(.76,3.40,.33):screw(x_,y_,.7058,.004)
add('DECK_SCREWS',X.mesh('DECK_SCREWS',sv,sf,st))
bar=[o for o in D.objects if o.name.startswith(('后厢_钢条','后厢_孔板'))]
for o in bar:
    P=X.verts(o);nm='RAIL_'+re.search(r'-?0\.\d+',o.name).group();lo,hi=P.min(0),P.max(0);m_=o.data.materials[0];D.objects.remove(o);rbox(nm,lo,hi,m_,.0016,3)

rr=sorted([o for o in D.objects if re.match(r'滚轮_\d\d',o.name)],key=lambda o:o.name);k=0;rub=rb.copy();rub.name='CAB_滚轴胶'
for o in rr:
    if o.name[-2:] in('16','17'):D.objects.remove(o);continue
    P=X.verts(o);lo,hi=P.min(0),P.max(0);c=(lo+hi)/2;c[1]-=.024 if o.name.endswith('18') else 0;L=(hi[0]-lo[0])/2;R=(hi[2]-lo[2])/2;D.objects.remove(o);pr=[(R*.30,-L),(R*.62,-L),(R*.66,-L+.001),(R*.68,-L+.004),(R*.90,-L+.0045),(R*.975,-L+.0065),(R,-L+.011)];m_=max(2,int(L*2/.02))
    pr+=[(R-(.0007 if abs(q)<.0012 else 0),q) for q in np.linspace(-L+.014,L-.014,m_*2+1)];pr+=[(a,-b) for a,b in pr[:7][::-1]]
    o=lathe('ROLLER_%02d'%k,pr,rub,32,'x',tuple(c));o.data.materials.append(st);mi=[1 if pr[i%len(pr[:-1])][0]<R*.67 and pr[i%len(pr[:-1])+1][0]<R*.69 else 0 for i in range(len(o.data.polygons))];o.data.polygons.foreach_set('material_index',mi)
    lathe('ROLLER_%02d_axle'%k,[(.0001,-L-.012),(.0042,-L-.012),(.0050,-L-.010),(.0050,L+.010),(.0042,L+.012),(.0001,L+.012)],st,16,'x',tuple(c));k+=1
msg('滚轴',k)

ch=M('N_镀铬',(.8,.8,.8),.08);PIN=[('F1',-.26,.955),('F2',.26,.955),('B1',-.26,3.145),('B2',.26,3.145),('L1',.392,1.42),('L2',.392,2.66),('R1',-.392,1.42),('R2',-.392,2.66)]
for nm,x_,y_ in PIN:
    e=add('CASKET_PIN_'+nm,None,loc=(x_,y_,.7055));e.empty_display_size=.05
    for n_,pr,m_,sg in(('base',[(.0001,0),(.030,0),(.0312,.0008),(.0312,.0035),(.029,.0052),(.018,.0060),(.0165,.0075),(.0165,.018),(.0150,.0195),(.0085,.0195)],st,36),('post',[(.0085,.018),(.0085,.050),(.0098,.0512),(.0098,.054),(.0085,.0552),(.0085,.058)],ch,28),('cap',[(.0085,.056),(.0150,.0565),(.0172,.059),(.0176,.063),(.0176,.094),(.0168,.099),(.0135,.1035),(.0075,.1052),(.0001,.1055)],rub,32)):
        o=lathe(f'CASKET_PIN_{nm}_{n_}',pr,m_,sg);o.parent=e
    V=[];n_=60
    for i in range(n_):
        a=2*math.pi*i/n_;q=.0225+(.0011 if i%2 else 0)
        for r_,h_ in((.0165,.0062),(q-.001,.0062),(q,.0072),(q,.0142),(q-.001,.0152),(.0165,.0152)):V.append((r_*math.cos(a),r_*math.sin(a),h_))
    o=add(f'CASKET_PIN_{nm}_nut',X.mesh('nut',V,grid(None,n_,6,True),st,smooth=False));o.parent=e

def take(name,loc,rot,share=None):
    if share:src=share;new=False
    else:
        with D.libraries.load(os.path.join(HERE,'..','props',name+'.blend')) as(a,b):b.collections=[name]
        src=[(o,re.sub(r'\.\d{3}$','',o.name)) for o in b.collections[0].all_objects];new=True
    M_={};r=add('PROP_'+name,None,loc=loc);r.rotation_euler=rot;r.empty_display_size=.03
    for o,_n in src:M_[o]=o if new else o.copy()
    for o,_n in src:
        q=M_[o];put(q)
        if q.parent in M_:q.parent=M_[q.parent]
        else:q.parent=r
        if not new:
            for c_ in q.constraints:
                if getattr(c_,'target',None) in M_:c_.target=M_[c_.target]
            for m_ in q.modifiers:
                if getattr(m_,'object',None) in M_:m_.object=M_[m_.object]
    return r,{n_:M_[o] for o,n_ in src},src
def gone(*pre):
    for o in [o for o in D.objects if o.name.startswith(pre)]:D.objects.remove(o)
WM=X.car(X.ob('方向盘_转'));gone('方向盘_','拨杆_','转向柱');r,P_,_=take('wheel',(.405,-.435,1.0),(1.169,0,math.pi))
P_['wheel_turn'].name='WHEEL_TURN';P_['wheel_rim'].name='WHEEL_RIM';P_['wheel_stalk_turn'].name='STALK_SIGNAL';P_['wheel_stalk_wiper'].name='STALK_WIPER';r.name='WHEEL_COLUMN'
gone('中左出风口','中右出风口','旋钮_左温度','旋钮_右温度');src=None
for s_,k_ in((1,'L'),(-1,'R')):
    r,P_,q_=take('vent',(s_*.1355,-.7024,1.0105),(1.193,0,math.pi),src);src=src or q_;r.name='VENT_C'+k_;P_['vent_knob'].name='KNOB_TEMP_'+k_
    if k_=='R':
        P_['vent_knob_base'].location.x*=-1
        for n_ in(1,2):P_[f'vent_lint_{n_}'].hide_render=True
gone('后视镜_')
for n_ in('N_镜面',):
    if D.materials.get(n_):D.materials[n_].name='旧镜面'
r,P_,_=take('mirror',(0,-.385,1.422),(0,0,0));r.name='MIRROR';P_['后视镜_转'].name='MIRROR_BALL'
msg('并进 wheel vent mirror')

def reshape(o,fn):
    P=X.verts(o);P=fn(P);I=np.array(X.car(o).inverted());o.data.vertices.foreach_set('co',(P@I[:3,:3].T+I[:3,3]).astype(np.float32).ravel());o.data.update()
def cloth(P):P[:,2]=.62+(P[:,2]-.62)*.949;return P
def down(P):P[:,2]-=.055;return P
def hook(P):t_=P[:,2].max();b_=P[:,2].min();P[:,2]-=.055*(t_-P[:,2])/(t_-b_);return P
for o in [o for o in HC.objects if o.type=='MESH' and o.name.startswith('帘')]:
    if o.name.startswith('帘轨_吊码'):reshape(o,hook)
    elif '_环' in o.name or o.name.startswith('帘轨'):reshape(o,down)
    else:reshape(o,cloth)
for o in [o for o in HC.objects if o.name.startswith('顶灯') and o.type=='MESH']:reshape(o,lambda P:P-np.array((0,0,.010)))

cp=add('CUPHOLDER_LID',None,loc=(-.0485,-.0795,.6640));pi=M('N_钢琴黑',(.005,.005,.006),.08);V=0
for i in range(12):o=rbox(f'CUPHOLDER_LID_{i:02d}',(-.0405,-.0912+i*.0152,-.0016),(.0405,-.0912+i*.0152+.0146,.0012),pi,.0010,2);o.parent=cp
o=rbox('CUPHOLDER_LID_grip',(-.017,-.0885,.0012),(.017,-.0845,.0030),M('N_缎面铝',(.46,.46,.47),.3),.0008,2);o.parent=cp
cp['closed_y']=-.0795;cp['open_y']=.1055;cp.location.y=.1055;cp.location.z=.6560

def pivot(name,loc,names,ax=None):
    e=add(name,None,loc=loc);e.empty_display_size=.05;bpy.context.view_layer.update();I=X.car(e).inverted()
    for n_ in names:
        o=X.ob(n_)
        if o and o is not e:w=X.car(o);o.parent=e;o.matrix_parent_inverse.identity();o.matrix_basis=I@w
    return e
bpy.context.view_layer.update();pivot('GLOVEBOX',(-.41,-.700,.780),['手套箱盖','手套箱拉手'])
RN={v:k for k,v in ()};RN.update(X.ALIAS);RN.update({'驾驶座':'SEAT_L','副驾座':'SEAT_R','驾驶座_靠背':'SEAT_L_BACK','副驾座_靠背':'SEAT_R_BACK','驾驶座_带扣':'BUCKLE_L','副驾座_带扣':'BUCKLE_R','副驾座_安全带':'BELT_R','驾驶座_安全带':'BELT_L_RETRACT','帘_束起_左_绑带':'CURTAIN_TIED_L_rope','帘_束起_右_绑带':'CURTAIN_TIED_R_rope','帘轨':'CURTAIN_ROD','侧帘轨_左':'CURTAIN_SIDE_ROD_L','侧帘轨_右':'CURTAIN_SIDE_ROD_R','左门_内饰':'DOOR_TRIM_L','右门_内饰':'DOOR_TRIM_R','顶棚':'HEADLINER','顶灯座':'DOME_LIGHT_F','后厢顶灯座':'DOME_LIGHT_R','遮阳板_左':'VISOR_L','遮阳板_右':'VISOR_R','中控台':'DASH_CENTER','副仪表台':'CONSOLE','扶手箱_软包':'ARMREST','左出风口':'VENT_L','右出风口':'VENT_R','中控屏':'SCREEN','仪表盘':'GAUGES'})
seatparts={s:[X.ob(f'{s}_{p}','MESH') for p in('座垫','座垫缝线','靠背','靠背缝线')] for s in('驾驶座','副驾座')}

def sculpt(o,st_,amp,sit,seed,back):
    n_=len(o.data.vertices);P=X.verts(o);N=np.empty(n_*3);o.data.vertices.foreach_get('normal',N);R3=np.array(X.car(o))[:3,:3];N=N.reshape(-1,3)@R3.T;cx=.395*np.sign(P[:,0].mean());x=P[:,0]-cx
    d=np.zeros(n_);sv_=(P[:,2]-.60)/.60 if back else(P[:,1]+.17)/.28
    side=np.clip((np.abs(x)-.115)/.05,0,1)
    front=np.clip((.02-(P[:,1]+.33))/.06,0,1) if not back else np.clip((P[:,2]-1.02)/.08,0,1)*0
    L=P[:,2] if back else P[:,1]
    for i in range(n_):
        px_,py_,pz_=P[i];q=noise.noise((px_*9+seed,py_*9,pz_*9));w_=noise.noise((px_*24,py_*24+seed,pz_*24))
        a_=(L[i]+.028*q+.35*abs(x[i])*(.35))*2*math.pi/.030+w_*1.4;r_=1-abs(math.sin(a_/2));mask=max(0,min(1,(noise.noise((px_*6,seed*1.7,(pz_ if back else py_)*7))+.12)/.3))
        d[i]-=amp*(.0021*side[i]+.0013*front[i]+.0007)*r_**3*mask
        d[i]+=amp*.0011*side[i]*mask*w_
    if sit>0:
        if back:d-=sit*.011*np.exp(-((x)/.12)**2-((P[:,2]-.80)/.16)**2)
        else:
            for a_,b_,rx,ry in((-.07,-.02,.075,.13),(.07,-.02,.075,.13),(0,.02,.15,.10)):d=np.minimum(d,d*0-sit*.013*np.exp(-((x-a_)/rx)**2-((P[:,1]-b_)/ry)**2)+d*.4)
            d+=sit*.003*np.exp(-((np.abs(x)-.165)/.03)**2)*np.exp(-((P[:,1]+.05)/.2)**2)
    dv=N*d[:,None];I3=np.linalg.inv(R3);o.data.vertices.foreach_set('co',((P+dv-np.array(X.car(o))[:3,3])@I3.T).astype(np.float32).ravel());o.data.update()
    if st_:
        from mathutils.kdtree import KDTree
        kd=KDTree(n_//3+1)
        for i in range(0,n_,3):kd.insert(P[i],i)
        kd.balance();Q=X.verts(st_);dd=np.array([dv[kd.find(q)[1]] for q in Q]);A4=np.array(X.car(st_));st_.data.vertices.foreach_set('co',((Q+dd-A4[:3,3])@np.linalg.inv(A4[:3,:3]).T).astype(np.float32).ravel());st_.data.update()
for s,sit,sd,amp in(('驾驶座',1.,3,1.25),('副驾座',.35,9,.8)):
    a_,b_,c_,d_=seatparts[s];sculpt(a_,b_,amp,sit,sd,False);sculpt(c_,d_,amp,sit*.8,sd+20,True)
msg('座椅好了')

o=X.ob('顶棚','MESH');P=X.verts(o);d=np.array([.0035*noise.noise((p[0]*4,p[1]*3,1))-.004*max(0,1-(abs(p[0])/.45)**2) for p in P])*(P[:,2]>1.60);P[:,2]+=d;I=np.array(X.car(o).inverted());o.data.vertices.foreach_set('co',(P@I[:3,:3].T+I[:3,3]).astype(np.float32).ravel())

SZ=np.array((1.66,1.68,1.70,1.72,1.74,1.76,1.78,1.79,1.80,1.81));SY=np.array((-2.78,-2.7,-2.6,-2.4,-1.8,-.2,0,.1,.2,.3))
SXT=np.array(((.713,.704,.695,.686,.675,.661,.642,.627,.600,.530),(.717,.708,.699,.690,.679,.666,.649,.634,.613,.571),(.719,.711,.702,.693,.682,.670,.653,.641,.626,.595),(.724,.715,.707,.697,.687,.675,.659,.649,.634,.609),(.729,.721,.713,.703,.693,.680,.664,.655,.638,.613),(.729,.720,.712,.702,.692,.679,.663,.654,.637,.612),(.724,.716,.706,.697,.686,.674,.656,.646,.631,.605),(.721,.712,.702,.692,.681,.667,.650,.637,.620,.589),(.717,.707,.697,.687,.674,.659,.635,.615,.582,.513),(.712,.701,.691,.680,.665,.645,.612,.58,.54,.46)))
def shx(y,z):return float(np.interp(z,SZ,[np.interp(y,SY,SXT[:,k]) for k in range(len(SZ))]))
def skirt():
    o=X.ob('顶棚','MESH');P=X.verts(o);I=X.car(o).inverted();bm=bmesh.new();bm.from_mesh(o.data);bm.verts.ensure_lookup_table();K=13;cnt=0
    for sg in(-1,1):
        vs=sorted([v for v in bm.verts if v.is_boundary and abs(P[v.index][0]-sg*.6)<.004 and P[v.index][1]>.675-.29],key=lambda v:P[v.index][1]);rows=[]
        for v in vs:
            x0,yo,z0=P[v.index];x0=abs(x0);y=.675-yo;zt=min(1.700,z0-.030);zb=z0-.010
            pts=[(x0,z0)]+[(max(x0,shx(y,z)-.007),z) for z in np.linspace(zb,zt,24)];pts=np.array(pts)
            for _ in range(6):pts[1:-1]=(pts[:-2]+2*pts[1:-1]+pts[2:])/4
            q=np.r_[0,np.cumsum(np.hypot(*np.diff(pts,axis=0).T))];u=np.linspace(0,q[-1],K);xs=np.interp(u,q,pts[:,0]);zs=np.interp(u,q,pts[:,1])
            w=[.0012*noise.noise((yo*5,k*.35,sg*3)) *(k/K) for k in range(K)]
            r=[v]+[bm.verts.new(I@Vector((sg*(xs[k]-abs(w[k])),yo,zs[k]))) for k in range(1,K)]
            r+=[bm.verts.new(I@Vector((sg*(xs[-1]-dx),yo,zs[-1]-dz))) for dx,dz in((.0015,.004),(-.001,.0065),(-.004,.005))]
            rows.append(r)
        for a_,b_ in zip(rows,rows[1:]):
            for k in range(len(a_)-1):
                f_=bm.faces.new((a_[k],a_[k+1],b_[k+1],b_[k]));f_.smooth=True;cnt+=1
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(o.data);bm.free();o.data.update();msg('顶棚包边',cnt)
skirt()

def riser():
    sec=[(.215,.383),(.150,.383),(.095,.383),(.078,.386),(.067,.394),(.062,.408),(.061,.44),(.061,.50),(.061,.56),(.061,.62),(.060,.655),(.060,.668)];nx=161;V=[]
    for i in range(nx):
        x=-.80+1.60*i/(nx-1)
        for j,(y,z) in enumerate(sec):
            q=.0022*noise.noise((x*7,z*9,4.2));V.append((x,.675-y-(q if j>4 else 0),z+(q if j<=2 else 0)))
    o=add('地毯_后挡',X.mesh('地毯_后挡',V,grid(None,nx,len(sec)),D.materials['N_地毯']));o.data.polygons.foreach_set('use_smooth',[True]*len(o.data.polygons));m_=o.modifiers.new('厚','SOLIDIFY');m_.thickness=.006;m_.offset=0
    xs=np.linspace(-.802,.802,121);sweep('地毯_后挡_压边',[(x,.675-.060-.0022*noise.noise((x*7,.668*9,4.2)),.667) for x in xs],[(0,0,1)]*121,oval(.0095,.013,14),M('N_黑皮',(.02,.02,.02),.5))
riser()

for i in(0,1):X._wiper(i,f)
b_=X.belt();b_[0].name='BELT_L';b_[1].name='BELT_L_TONGUE'
for o in X.dust(.6):
    o.name='DIRT_dash';MD=X.car(o);b=bmesh.new();b.from_mesh(o.data)
    bmesh.ops.delete(b,geom=[v for v in b.verts if .675-(MD@v.co).y>1.768],context='VERTS');b.to_mesh(o.data);b.free()
for o in X.mats(.8):o.name='DIRT_mat'

for nm,loc,sz in(('DOME_LAMP_F',(0,-.19,1.544),.09),('DOME_LAMP_R',(0,2.05,1.795),.16)):
    l=D.lights.new(nm,'AREA');l.size=sz;l.energy=0;l.color=(1,.80,.58);o=add(nm,l,loc=loc);o['suggest_W']=4.

for nm,loc in(('MOUNT_casket',(0,2.05,.7505)),('MOUNT_phone',(-.0485,-.030,.6040)),('MOUNT_card',(0,-.432,1.438)),('MOUNT_wheel',(0,0,0)),('MOUNT_mirror',(0,-.41,1.425)),('MOUNT_driver_eye',(.385,.02,1.36))):
    e=add(nm,None,loc=loc);e.empty_display_type='ARROWS';e.empty_display_size=.1
    if nm=='MOUNT_wheel':e.matrix_basis=WM
    if nm in('MOUNT_phone',):e.rotation_euler=(math.radians(-14),0,0)
    e['deg']='+Z 朝上；casket：棺材头朝车头'

o=X.ob('面板_灰')
if o:o.hide_render=True
m_=X.ob('纸杯_盖','MESH').data.materials[0];m_.node_tree.nodes.clear();t=X.NT(m_.node_tree);t.out=t.n('OutputMaterial');tg_=t.n('Value');tg_.name='LOOK';tc=t.n('TexCoord');b_=t.n('BsdfPrincipled');L_=X.ob('纸杯_喝口');cc=t.n('TexCoord');cc.object=L_;ln_=t.n('VectorMath',operation='LENGTH');Lc=(X.verts(L_).min(0)+X.verts(L_).max(0))/2;off=t.n('VectorMath',operation='SUBTRACT');geo=t.n('TexCoord');geo.object=CAR;t.L(geo.outputs['Object'],off.inputs[0]);off.inputs[1].default_value=tuple(Lc);t.L(off.outputs[0],ln_.inputs[0])
nz=t.noise(tc.outputs['Object'],260,4);st_=t.m('MULTIPLY',t.m('SUBTRACT',1.,t.step(t.m('ADD',ln_.outputs['Value'],t.m('MULTIPLY',t.m('SUBTRACT',nz,.5),.012)),.009,.017)),.75)
c_=X._mixc(t,t.m('MULTIPLY',X._box(t,tc.outputs['Object'],'dust',.12),.55),(.30,.275,.24,1),(.16,.14,.115,1));c_=X._mixc(t,st_,c_,(.050,.024,.010,1));t.L(c_,b_.inputs['Base Color']);t.L(t.m('ADD',.42,t.m('MULTIPLY',X._box(t,tc.outputs['Object'],'finger',.09),.35)),b_.inputs['Roughness']);b_.inputs['Subsurface Weight'].default_value=.12;b_.inputs['Subsurface Radius'].default_value=(.004,.003,.002);t.L(b_.outputs[0],t.out.inputs[0])
X.materials(wear=.7,dust=.6,prints=.7)
for a_,b_ in RN.items():
    o=D.objects.get(a_)
    if o:o.name=b_
for o in HC.objects:
    if o.name.startswith('CURTAIN_TIED') or '拉开' in o.name:o.hide_render=True
for o in HC.objects:o.hide_viewport=False
CAR.rotation_euler=(0,0,math.pi);CAR.location=(0,.675,0);CAR.parent=ROOT
bpy.context.view_layer.update()
LC=D.collections.new('HERO_cabin_LOD');S.collection.children.link(LC);LR=D.objects.new('HERO_cabin_LOD_ROOT',None);LC.objects.link(LR);dg=bpy.context.evaluated_depsgraph_get();tot=0
SK=('DIRT','FX_','WINDSHIELD_HAZE','WINDSHIELD_FRIT','DECK_SCREWS','拨','屏_','空调键','音响键','温度','CASKET_PIN')
bm=bmesh.new();mats=[]
for o in list(HC.objects):
    if o.type!='MESH' or o.hide_render or o.name.startswith(SK) or '缝线' in o.name or max(o.dimensions)<.07:continue
    k=len(o.data.vertices);c=o.copy();c.data=o.data.copy();c.animation_data_clear()
    if c.data.shape_keys:c.shape_key_clear()
    S.collection.objects.link(c)
    if k>200:q=c.modifiers.new('d','DECIMATE');q.ratio=max(.004,170/k)
    bpy.context.view_layer.update();m_=D.meshes.new_from_object(c.evaluated_get(bpy.context.evaluated_depsgraph_get()));m_.transform(o.matrix_world);b0=len(bm.faces);idx=[]
    for x_ in(m_.materials[:] or [None]):
        if x_ not in mats:mats.append(x_)
        idx.append(mats.index(x_))
    for p in m_.polygons:p.material_index=idx[min(p.material_index,len(idx)-1)]
    for a__ in list(m_.attributes):
        if a__.name in('edge',):m_.attributes.remove(a__)
    bm.from_mesh(m_);D.objects.remove(c);D.meshes.remove(m_)
lm=D.meshes.new('HERO_cabin_LOD');bm.to_mesh(lm);bm.free();[lm.materials.append(x_) for x_ in mats];lo=D.objects.new('HERO_cabin_LOD_MESH',lm);LC.objects.link(lo);lo.parent=LR;msg('LOD 面',len(lm.polygons));LC.hide_render=True
for i in D.images:
    if i.users and not i.packed_file and i.source=='FILE':i.pack()
for w_ in list(D.worlds):D.worlds.remove(w_)
S.camera=None
H_={}
for i in list(D.images):
    if i.packed_file:
        k=(i.packed_file.size,tuple(i.size),i.colorspace_settings.name)
        if k in H_ and i.packed_file.data[:4000]==H_[k].packed_file.data[:4000]:i.user_remap(H_[k])
        else:H_[k]=i
for _ in range(4):D.orphans_purge(do_local_ids=True,do_recursive=True)
S.view_settings.exposure=0
msg('物体',len(HC.objects),'面',sum(len(o.data.polygons) for o in HC.objects if o.type=='MESH'),'图',[(i.name,i.packed_file.size//1024 if i.packed_file else 0) for i in D.images])
bad=[o.name for o in HC.objects if o.type=='MESH' and any(m_ and re.match('H_|S16_',m_.name) for m_ in o.data.materials)];msg('还用着外壳材质的',bad)
OUT=os.path.join(HERE,'hearse_cabin.blend');bpy.ops.wm.save_as_mainfile(filepath=OUT,compress=True);msg('存好',os.path.getsize(OUT)//1024//1024,'MB')
