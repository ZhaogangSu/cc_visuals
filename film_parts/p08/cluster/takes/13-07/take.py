"""render script"""
import bpy,sys,os,math,random,time,numpy as np
_t0=time.time()
def tick(n):
    if os.environ.get('TICK'):print('MSG',n,round(time.time()-_t0,1),flush=True)
HERE=os.path.dirname(os.path.abspath(__file__));ROOT=os.path.abspath(os.path.join(HERE,'..','..'));sys.path.insert(0,os.path.join(ROOT,'lib'))
import s12kit as K,text3d as T,s13kit as X
from mathutils import Vector,Matrix,Euler
D=bpy.data;N=360;S=K.start(N);F=lambda t:1+t*30;R=math.radians
X.state(spilled=True);X.hide('佟瑶的手机')
from props import clock as CKP
ce=CKP.dress();CKP.run(ce,1,56,0,frames=N)
import dress13 as Q,stack13
from props import teaware as TW
TW.dress();X.hide("账本2","盖碗_歪","盖碗盖_扣着","盖碗托_泼")
TB,TR=Q.tube();Q.warm(power=4)
S.frame_set(1);dg=bpy.context.evaluated_depsgraph_get();CK=D.objects['塑料钟'].matrix_world.translation.copy()
GRID={}
def survey():
    GRID.clear();S.view_layers[0].update()
    for o in S.objects:
        if o.type!='MESH' or o.hide_viewport or not o.visible_get() or not o.data.polygons:continue
        M=o.matrix_world;B=[M@Vector(c) for c in o.bound_box];x0,x1=min(v.x for v in B),max(v.x for v in B);y0,y1=min(v.y for v in B),max(v.y for v in B);it=(o,M.inverted_safe(),M.copy(),max(v.z for v in B))
        for a in range(max(-22,math.floor(x0*5)),min(22,math.floor(x1*5))+1):
            for b in range(max(28,math.floor(y0*5)),min(66,math.floor(y1*5))+1):GRID.setdefault((a,b),[]).append(it)
def down(x,y,z=1.9):
    best=(Vector((x,y,0.)),Vector((0,0,1)));e=Vector((x,y,-.5));p=Vector((x,y,z));dg_=bpy.context.evaluated_depsgraph_get()
    for o,I,M,top in GRID.get((math.floor(x*5),math.floor(y*5)),()):
        if top<best[0].z:continue
        a=I@p;d=I@e-a;L=d.length
        if L<1e-6:continue
        h=o.ray_cast(a,d/L,distance=L,depsgraph=dg_)
        if h[0]:
            w=M@h[1]
            if w.z>best[0].z:
                n=(I.to_3x3().transposed()@h[2]).normalized();best=(w,n if n.z>0 else -n)
    return best

BX=(-3.24,9.42);src=D.objects['纸箱.011']
for i in range(2):
    b=src.copy();S.collection.objects.link(b);b.location=(BX[0]+.012*i,BX[1]-.01*i,.306*i);b.rotation_euler=(0,0,R(90+(-2,3)[i]))
cb=D.objects['大白菜3'].copy();S.collection.objects.link(cb);cb.hide_render=cb.hide_viewport=False;cb.location=(-3.278,9.43,.618);cb.rotation_euler=(0,0,R(8));cb.scale=(.76,.88,.76)
c2=D.objects['大白菜3'].copy();S.collection.objects.link(c2);c2.hide_render=c2.hide_viewport=False;c2.location=(-3.27,9.64,.612);c2.rotation_euler=(R(6),0,R(60));c2.scale=(.62,.72,.62)

lm=D.materials['白菜叶'].copy();lm.name='白菜叶_近';t=lm.node_tree;nn=t.nodes;lk=t.links.new;mr=nn['Map Range']
ti=nn.new('ShaderNodeTexImage');ti.image=D.images.load(os.path.join(HERE,'leafvein.png'));ti.image.colorspace_settings.name='Non-Color';ti.image.pack();ti.extension='EXTEND';lk(nn['UV Map'].outputs[0],ti.inputs[0])
mu=nn.new('ShaderNodeMath');mu.operation='SUBTRACT';mu.inputs[0].default_value=1;lk(ti.outputs[0],mu.inputs[1]);cf=nn.new('ShaderNodeMapRange');cf.inputs[3].default_value=.35;lk(mu.outputs[0],cf.inputs[0])
mfac=next(i for i in nn['Mix'].inputs if i.is_linked and i.links[0].from_node==mr);b4=next(i for i in nn['Math.004'].inputs if i.is_linked and i.links[0].from_node==mr);lk(cf.outputs[0],mfac);lk(mu.outputs[0],b4)
nn['Bump'].inputs['Strength'].default_value=.38;nn['Principled BSDF'].inputs['Subsurface Weight'].default_value=.18;nn['Principled BSDF'].inputs['Subsurface Radius'].default_value=(.004,.007,.002)
me=cb.data.copy();cb.data=c2.data=me;nl=len(me.loops);u_=np.empty(nl*2);me.uv_layers[0].data.foreach_get('uv',u_);vi=np.empty(nl,int);me.loops.foreach_get('vertex_index',vi);nv=len(me.vertices);uv_=np.zeros((nv,2));uv_[vi]=u_.reshape(-1,2)
co=np.empty(nv*3);me.vertices.foreach_get('co',co);co=co.reshape(-1,3);nr=np.empty(nv*3);me.vertices.foreach_get('normal',nr);nr=nr.reshape(-1,3);e_=np.clip((uv_[:,0]-.62)/.38,0,1)**1.5*np.clip((uv_[:,1]-.25)/.3,0,1);ph_=co[:,2]*31+co[:,0]*23
co+=nr*(e_*(.0050*np.sin(uv_[:,1]*46+ph_)+.0028*np.sin(uv_[:,1]*97+ph_*1.7)))[:,None];me.vertices.foreach_set('co',co.ravel());me.update()
for o in(cb,c2):
    q=o.modifiers.new('细分','SUBSURF');q.levels=q.render_levels=1
    o.material_slots[0].link='OBJECT';o.material_slots[0].material=lm
PW,PH=.077,.1633
ph=D.objects.new('墙角的手机',None);S.collection.objects.link(ph);X.hide('翁老板的手机');ph.location=(-3.125,9.425,.612)
ph.rotation_euler=(Matrix.Rotation(R(90-6),3,'Z')@Matrix.Rotation(R(90-17),3,'X')).to_euler()
from props import redmi as RM
pe=RM.build((0,0,0),0,kind='weng',state='dial');pe.rotation_mode='QUATERNION';bpy.context.view_layer.update();pe.matrix_world=ph.matrix_world@Matrix.Translation((0,PH/2,-.0091));RM.show(pe,[(1,'dial')],end=N)
bpy.context.view_layer.update();PM=ph.matrix_world.copy();sl_=next(q for q in pe.children_recursive if q.name.startswith('听筒口')).matrix_world.copy();SLOT=sl_.translation.copy();NRM=(sl_.to_3x3()@Vector((0,0,1))).normalized()

for sx in(-1,1):
    l2=D.lights.new('叶上光','POINT');l2.color=(.45,.85,1);l2.energy=.035;l2.shadow_soft_size=.012;o=D.objects.new('叶上光',l2);S.collection.objects.link(o);o.location=PM@Vector((sx*.046,.095,.016));o.visible_camera=False;o.visible_glossy=False

tick('--- 机位')

CV=(CK.x,12.45,CK.z);NM=RM.point(pe,.5,.54)[0]
P=[(0.0,(1.02,9.46,.905),(.503,10.055,.767),74),
   (1.3,(.94,9.41,.945),(.455,10.04,.765),70),
   (2.2,(.78,9.33,1.00),(.42,10.06,.79),62),
   (3.0,(.58,9.30,1.12),(.28,10.5,.86),52),
   (3.7,(.50,9.42,1.30),(.40,11.4,1.20),50),
   (4.4,(.56,9.70,1.56),(.90,12.3,1.88),62),
   (5.05,(.68,9.95,1.76),CV,94),
   (5.30,(.70,9.98,1.775),CV,100),
   (7.00,(.71,10.03,1.79),CV,101),
   (7.70,(.12,10.14,1.66),(-1.0,11.9,1.45),62),
   (8.35,(-.95,10.08,1.34),(-2.75,10.0,1.0),50),
   (8.95,(-1.80,9.86,1.08),(-3.08,9.52,.78),49),
   (9.45,(-2.38,9.65,.89),tuple(NM),48),
   (9.85,(-2.62,9.56,.812),tuple(NM),46),
   (12.03,(-2.70,9.52,.787),tuple(NM),44)]
f=np.arange(1,N+1);sh=np.interp(f,[1,60,F(4.8),F(5.3),F(7.0),F(7.6),F(9.3),F(10),N],[.45,.7,.6,.22,.22,.6,.5,.25,.2])
cam=K.camera(N,[(F(t),p,l,mm) for t,p,l,mm in P],shake=sh,fstop=3.2,seed=11);c=cam.data
loc={x.array_index:x for x in K.curves(cam) if x.data_path=='location'}
import look
look.camera(cam,focus=[(1,(.49,10.05,.755)),(60,(.49,10.05,.755)),(F(3.0),(.2,10.9,.9)),(F(4.4),CV),(F(7.1),CV),(F(8.5),tuple(NM)),(N,tuple(NM))],depth=.24,frames=(1,N))

tick('--- 手枪')

import json
PE=os.path.join(HERE,'..','13-06','pile_end.json');PE=json.load(open(PE)) if os.path.exists(PE) else None
GUN=Vector((.41,10.02,.735));RZ=-1.2
if PE:GUN=Vector((*PE['gun'][:2],.735));RZ=PE['gun'][2]
Q.pistol((GUN.x,GUN.y),RZ);GD=Vector((-math.sin(RZ),math.cos(RZ),0))
def barrel(x,y,r_=.055):
    return any(math.hypot(GUN.x+GD.x*q-x,GUN.y+GD.y*q-y)<r_ for q in(.0,.035,.07,.10))
Q.table(avoid=[(GUN.x,GUN.y,.12)],money=False)
EYE=[Vector(q_[1]) for q_ in P[:3]]
def sight(x,y):
    lim=np.full(np.shape(x),9.)
    for e_ in EYE:
        for q in(-.03,.0,.03,.06,.087):
            gx_0,gy_0=GUN.x+GD.x*q,GUN.y+GD.y*q;dx,dy=e_.x-gx_0,e_.y-gy_0;L_=math.hypot(dx,dy);dx/=L_;dy/=L_;a=(x-gx_0)*dx+(y-gy_0)*dy;b=np.abs(-(x-gx_0)*dy+(y-gy_0)*dx)
            lim=np.where((a>-.01)&(a<L_)&(b<.032),np.minimum(lim,.735+.006+np.maximum(a,0)*(e_.z-.741)/L_),lim)
    return lim

w=D.materials['茶水膜'].copy();D.objects['茶水'].material_slots[0].material=w;t=w.node_tree;wi=t.nodes['Principled BSDF'].inputs;wi['Coat Weight'].default_value=.15;nz=t.nodes.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=9;nz.inputs['Detail'].default_value=5;ge=t.nodes.new('ShaderNodeNewGeometry');t.links.new(ge.outputs['Position'],nz.inputs['Vector'])
for nm_,vv in(('Alpha',(.42,.60,.05,.42)),('Roughness',(.42,.60,.62,.12))):
    rp=t.nodes.new('ShaderNodeMapRange')
    for i,v in enumerate(vv):rp.inputs[i+1].default_value=v
    t.links.new(nz.outputs[0],rp.inputs[0]);t.links.new(rp.outputs[0],wi[nm_])

tick(' 塌下来的钱')

MON=stack13.meshes()
if PE:
    for m_i,x,y,z,*q in PE['bundles']:
        if not(-4<x<4 and 0<y<12.5 and z>-.02):continue
        o=D.objects.new('塌下来的钱',MON[int(m_i)]);S.collection.objects.link(o);o.rotation_mode='QUATERNION';o.location=(x,y,z);o.rotation_quaternion=q
else:
    survey()
    CE=.02;X0,Y0=-1.,8.3;NX,NY=170,125;H=np.zeros((NX,NY))
    for a in range(NX):
        for b in range(NY):
            H[a,b]=down(X0+(a+.5)*CE,Y0+(b+.5)*CE,1.25)[0].z
    rh=np.random.default_rng(19);gx_,gy_=np.meshgrid(np.linspace(-.076,.076,9),np.linspace(-.032,.032,5),indexing='ij')
    def drop(x,y,yaw,cap,clear=True):
        ca,sa=math.cos(yaw),math.sin(yaw);px=x+gx_*ca-gy_*sa;py=y+gx_*sa+gy_*ca;ia=((px-X0)/CE).astype(int);ib=((py-Y0)/CE).astype(int)
        if ia.min()<0 or ib.min()<0 or ia.max()>=NX or ib.max()>=NY:return False
        if clear:
            for q in(.0,.04,.08,.12):
                g=GUN+GD*q;dx,dy=g.x-x,g.y-y;lx,ly=dx*ca+dy*sa,-dx*sa+dy*ca
                if abs(lx)<.078+.026 and abs(ly)<.034+.026:return False
        h=H[ia,ib]
        if h.max()-h.min()>.12:return False
        A=np.stack([gx_.ravel(),gy_.ravel(),np.ones(gx_.size)],1);co=np.linalg.lstsq(A,h.ravel(),rcond=None)[0];co[:2]=np.clip(co[:2],-.55,.55);pl=(A@co).reshape(h.shape);z0=co[2]+np.quantile(h-pl,.88);top=z0+.0245+pl-co[2]
        if top.max()>cap or (clear and (top>sight(px,py)).any()):return False
        o=D.objects.new('塌下来的钱',MON[rh.integers(0,8)]);S.collection.objects.link(o);

        n_=(Matrix.Rotation(yaw,3,'Z')@Vector((-co[0],-co[1],1))).normalized();rm=Vector((0,0,1)).rotation_difference(n_).to_matrix()@Matrix.Rotation(yaw+(math.pi if rh.random()<.5 else 0),3,'Z')
        o.rotation_euler=rm.to_euler();o.location=Vector((x,y,z0))+n_*.0118;np.maximum.at(H,(ia,ib),top);return True
    gx0,gy0=GUN.x,GUN.y
    for x,y,a in((-.085,-.06,.35),(-.11,.035,-.6),(0,-.093,.15),(-.07,-.025,1.2),(-.13,-.055,-.2),(-.05,.035,.5)):drop(gx0+x,gy0+y,a,.86)
    k=t_=0
    while k<205 and t_<6000:
        t_+=1;x,y=rh.normal(.30,.30),rh.normal(9.99,.15)
        if not(-.38<x<1.02 and 9.80<y<10.33):continue
        k+=drop(x,y,rh.uniform(0,3.14),.735+.05+.145*math.exp(-((x-.26)/.36)**2-((y-10.0)/.20)**2))
    k=t_=0
    while k<260 and t_<9000:
        t_+=1;x,y=rh.normal(1.18,.42),rh.normal(9.12,.30)
        if not(-.7<x<2.1 and 8.4<y<9.66):continue
        k+=drop(x,y,rh.uniform(0,3.14),.05+.42*math.exp(-((x-1.45)/.34)**2-((y-9.02)/.30)**2)+.10*math.exp(-((x-.9)/.5)**2-((y-9.3)/.3)**2),False)
survey()

tick('--- 钞票')

bm_=stack13.bill_material(.22)
gx,gy=13,5;u_,v_=np.meshgrid(np.linspace(-1,1,gx),np.linspace(-1,1,gy),indexing='ij')
def bend(c1,c2,tw,m):
    z=c1*(u_**2-.33)*.02+c2*np.sin(u_*2.6+m)*.009+tw*u_*v_*.013+.0025*np.sin(u_*7+m)*v_;return np.stack([u_*.078*(1-.06*abs(c1)*u_**2),v_*.0332,z],-1).reshape(-1,3)
def note_mesh(nm,k,m,flex):
    r=np.random.default_rng(300+m);b0=r.uniform(-.8,.8,3)*k;me=D.meshes.new(nm);ii=np.arange(gx*gy).reshape(gx,gy);fc=np.stack([ii[:-1,:-1],ii[1:,:-1],ii[1:,1:],ii[:-1,1:]],-1).reshape(-1,4);co=bend(*b0,m);me.from_pydata(co.tolist(),[],fc.tolist())
    ul=me.uv_layers.new(name='UV');vi=np.empty(len(me.loops),int);me.loops.foreach_get('vertex_index',vi);ul.data.foreach_set('uv',np.stack([(u_+1)/2,(v_+1)/2],-1).reshape(-1,2)[vi].ravel());me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));me.materials.append(bm_)
    if flex:
        tmp=D.objects.new('_k',me);tmp.shape_key_add(name='Basis');k_=tmp.shape_key_add(name='屈');k_.data.foreach_set('co',bend(*(b0+r.uniform(.4,1.0,3)*np.where(r.random(3)<.5,1,-1)),m).astype('f').ravel());w_=r.uniform(1.4,2.4);p_=r.uniform(0,6)
        for f in range(1,N+6,3):k_.value=float(.5+.5*math.sin(f/30*w_*math.tau+p_));k_.keyframe_insert('value',frame=f)
        D.objects.remove(tmp)
    return me,float(-co[:,2].min())
bills=[note_mesh(f'落定的钞{m}',.38,m,False) for m in range(8)];fly=[note_mesh(f'飘着的钞{m}',.8,m,True) for m in range(8)]
rg=random.Random(7)
def lay(x,y,yaw):
    p,nn=down(x,y,1.55)
    if nn.z<.70 or p.z>1.05:return None
    return p,(Vector((0,0,1)).rotation_difference(nn).to_matrix()@Matrix.Rotation(yaw,3,'Z'))
def new(me,nm='钞'):
    o=D.objects.new(nm,me);S.collection.objects.link(o);return o
def free(x,y):
    return not barrel(x,y,.10) and not(y>9.72 and float(np.min(sight(np.array([x-.04,x,x+.04,x]),np.array([y,y,y,y+.04]))))<.80)
if PE:
    for x,y,z,*q in PE['bills']:
        q,m_i=q[:4],q[4];o=new(bills[int(m_i)%8][0]);o.rotation_mode='QUATERNION';o.location=(x,y,z);o.rotation_quaternion=q
    survey()
tick('LAN=[]')
PLAN=[];k=0
while not PE and k<190:
    a=rg.random()
    x,y=(rg.gauss(.6,.8),rg.gauss(9.1,.6)) if a<.42 else ((rg.uniform(-3,2.6),rg.uniform(6.6,12.0)) if a<.8 else (rg.gauss(.3,.42),rg.uniform(9.80,10.5)))
    if not free(x,y) or not(-3.9<x<3.4 and 6<y<12.3) or (abs(x-1.12)<.28 and abs(y-9.0)<.25):continue
    q=lay(x,y,rg.uniform(0,6.28))
    if not q:continue
    PLAN.append(q);k+=1
cl=[Vector([loc[a].evaluate(i) for a in range(3)]) for i in range(1,N+1)]
tick('OBS=[]')
JOBS=[]
def falling(x,y,tland,seed,spin):
    """render script"""
    r=random.Random(seed);q=lay(x,y,r.uniform(0,6.28))
    if not q:return False
    p,M=q;me,h=r.choice(fly);yaw=M.to_euler().z;v=r.uniform(.50,.72);w=r.uniform(3.6,5.0);A=r.uniform(.10,.19);d=r.uniform(0,6.28);th=r.uniform(.55,.95);dx,dy=r.uniform(-.10,.10),r.uniform(-.10,.10);zc=2.30
    tf=(zc-p.z)/v;ks=[];sp=r.choice((-1,1))*r.uniform(7,10);pz=r.uniform(-.7,.7)
    f0=max(1,int(F(tland-tf)));f1=int(F(tland))
    if f1<8:return False
    for i in range(f0,min(N,f1)+1):
        s=tland-(i-1)/30;e=min(1,s/.42);e=e*e*(3-2*e);ph_=w*s
        if spin: sw=.035*math.sin(ph_);tilt=sp*s;dz=0
        else: sw=A*math.sin(ph_);tilt=-th*math.cos(ph_)*(1 if math.cos(d)>0 else -1);dz=.045*math.sin(2*ph_)
        zz=p.z+h*.75+(v*s+dz*e)*(1 if s>.3 else 1);zz=max(zz,p.z+h*.75+e*.02)
        sl_=.16*(1-math.exp(-s*3))
        xx=x+(sw*e+sl_)*math.cos(d)+dx*s;yy=y+(sw*e+sl_)*math.sin(d)+dy*s
        rot=Matrix.Rotation(yaw+pz*s,3,'Z')
        if spin: rr_=rot@Matrix.Rotation(tilt*1.0 if s>.42 else sp*.42*e*(s/.42),3,'X')
        else: rr_=Matrix.Rotation(tilt*e,3,Vector((-math.sin(d),math.cos(d),0)))@rot
        ks.append((i,Vector((xx,yy,zz)),rr_.to_quaternion()))
    if any((ks_p-cl[i-1]).length<.30 for i,ks_p,_ in ks):return False
    for i,q_,_ in ks:
        if F(4.9)<=i<=F(7.2):
            a_=cl[i-1];b_=Vector(CV)-a_;h_=max(0,min(1,(q_-a_).dot(b_)/b_.dot(b_)))
            if (a_+b_*h_-q_).length<.10+.20*h_:return False
    JOBS.append((me,ks,f0));return True
def make(me,ks,f0):
    o=new(me,'飘钞');o.rotation_mode='QUATERNION';pq=None
    for i,l_,q_ in ks:
        if pq and q_.dot(pq)<0:q_.negate()
        pq=q_.copy();o.location=l_;o.rotation_quaternion=q_;o.keyframe_insert('location',frame=i);o.keyframe_insert('rotation_quaternion',frame=i)
    if f0>1:K.vis(o,[(1,False),(f0,True)])
    K.interp(o);return True
k=0;s=100;NF=58
while k<NF:
    s+=1;u=(k+.5)/NF;tl=.35+12.8*u**1.25;r=random.Random(s)
    if tl<6.8:x,y=(r.uniform(-1.3,1.5),r.uniform(9.2,12.0)) if r.random()<.75 else (r.uniform(-.3,1.0),r.uniform(9.15,9.7))
    elif tl<9.4:x,y=r.uniform(-1.9,1.9),r.uniform(10.6,12.2)
    else:x,y=r.uniform(-3.0,-.9),r.uniform(9.5,11.9)
    if free(x,y) and falling(x,y,tl,s,r.random()<.34):k+=1
for p_,m_ in PLAN:me,h=rg.choice(bills);o=new(me);o.location=p_+Vector((0,0,h*.72+.001*rg.random()));o.rotation_euler=m_.to_euler()
for j_ in JOBS:make(*j_)

tick('--- 桌沿')

tea=D.objects['桌沿水滴'].data.materials[0];PX,PY=.80,9.733
vs=[(.0044*math.sin(math.pi*a/6)*math.cos(math.tau*b/12),.0044*math.sin(math.pi*a/6)*math.sin(math.tau*b/12),.0068*math.cos(math.pi*a/6)) for a in range(7) for b in range(12)]
dr=K.mesh('茶滴',vs,[(a*12+b,a*12+(b+1)%12,(a+1)*12+(b+1)%12,(a+1)*12+b) for a in range(6) for b in range(12)],tea,True)
for a,b in((0,.8),(1.6,3.1)):
    for t,sc,z in((a,.15,.700),(b-.25,.85,.696),(b,1,.692),(b+.12,.9,.692-.07),(b+.24,.9,.692-.28),(b+.36,.9,.692-.63)):
        dr.location=(PX,PY,z);dr.scale=(sc,sc,sc);dr.keyframe_insert('location',frame=F(t));dr.keyframe_insert('scale',frame=F(t))
    K.vis(dr,[(int(F(a)),True),(int(F(b+.36))+1,False)])
K.interp(dr)

tick('---- 灯')

KL=TB.data;e=KL.energy;tb=D.materials['灯管亮着']
ks=[(1,1.)]
for t in(1.75,4.3,7.35):
    g=int(F(t));ks+=[(g,.35),(g+2,.95),(g+3,.45),(g+5,1.)]
si=tb.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'] if tb else None;s0=si.default_value if si else 0
for g,v in ks:
    KL.energy=e*v;KL.keyframe_insert('energy',frame=g)
    if si:si.default_value=s0*v;si.keyframe_insert('default_value',frame=g)
K.interp(KL,'CONSTANT')
if tb:K.interp(tb.node_tree,'CONSTANT')

def leak(nm,at,to,e,size,col,sy=.05,cam=False):
    l=D.lights.new(nm,'AREA');l.shape='RECTANGLE';l.size=size;l.size_y=sy;l.energy=e;l.color=col;o=D.objects.new(nm,l);S.collection.objects.link(o);o.location=at;o.rotation_euler=(Vector(to)-Vector(at)).to_track_quat('-Z','Y').to_euler();o.visible_camera=False
leak('漏光_神龛低',(-.02,9.36,.98),tuple(GUN+GD*.06+Vector((0,0,.03))),9,.12,(1,.50,.22))
leak('漏光_擦墙',(-.55,12.22,2.34),(1.10,12.49,1.86),11,.35,(.82,.93,1.))
gc=Vector((.705,10.0,1.782));gq=CK+Vector((-.066,-.04,.064));gv=(gq-gc).normalized();gv.y=-gv.y
leak('漏光_钟罩',tuple(gq+gv*1.9),tuple(gq),.5,.20,(.86,.95,1.),.010)
X.hide('排水管.001')

T._W=type('W',(dict,),{'__contains__':lambda s,k:True,'__getitem__':lambda s,k:1.})()
T.speak('翁老板','我要先见他一面。',start=int(F(1.4)),dur=57,light=False)
T.speak('他','应该的。',start=int(F(3.6)),dur=40,light=False)
look.lowkey(key=['桌上灯管','暖边光','屏光','叶上光','漏光'],fill=.05);look.wear(.25,only=[m.name for m in D.materials if any(k in m.name for k in('瓷','盖碗','杯','桌面'))]);look.wear(.7,skip=('手机黑','手机边','听筒','拨号'));look.haze(.010)
T.finish(cam)
