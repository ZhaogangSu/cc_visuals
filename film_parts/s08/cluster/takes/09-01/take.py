import sys,os;R=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))));sys.path.insert(0,R+'/lib');from s09 import *
import s09,look,assets09 as A9,numpy as np,bmesh
N=360;begin(N);Z0=.4565

def kill(root):
    for o in [root,*root.children_recursive]:D.objects.remove(o,do_unlink=True)
for n in('pr_ice_bucket.001','pr_club.001','pr_fries.002','pr_paper.003','pr_pencil','pr_pen.002','pr_cloche','pr_tray','pr_salt','pr_ketchup'):
    if n in O:kill(O[n])
def put(n,x,y,z=None,rz=None):
    o=O[n];o.rotation_mode='XYZ';o.location.x=x;o.location.y=y
    if z is not None:o.location.z=z
    if rz is not None:o.rotation_euler.z=rz
    return o
if 'pr_napkin.002' in O:kill(O['pr_napkin.002'])
with D.libraries.load(R+'/hero/carlyle_kit.blend',link=False) as (a_,b_):b_.collections=['KIT_table']
S.collection.children.link(b_.collections[0]);OLD={o.name for o in O}
CX,CY,RT=.36,-1.33,.462
kill(O['pr_face_mask']);O['pr_drip.005'].hide_render=True
put('pr_coffee',.650,-1.432,Z0,math.radians(20))
put('pr_coffee.002',.432,-1.217,Z0,math.radians(200))
put('pr_coffee.004',.250,-1.000,Z0,math.radians(150))
c=O['pr_cup.006'];c.rotation_mode='XYZ';c.rotation_euler=(math.radians(97),0,math.radians(-62));c.location=V(c.location)+V((.012,.030,.052));O['pr_coffee.005'].hide_render=True
put('pr_latiao.001',.605,-1.222,Z0,math.radians(-32))
put('pr_ipad.001',.075,-1.215,Z0,math.radians(-10));bpy.context.view_layer.update()
from props09 import tablet as TABLET
PAD=TABLET.swap('pr_ipad.001',size=12.9,power=.27);TABLET.animate(PAD,[dict(name='灵车',color='蓝',path=[(0,('麦迪逊',68.5)),(12.1,('麦迪逊',70.7))],trail=('麦迪逊',62))],width=520,clock='0:26')

def pbr(name,c,rough=.4,metal=0.,emit=0.,ec=None,coat=0.,alpha=1.):
    m=D.materials.new(name);b=m.node_tree.nodes['Principled BSDF'].inputs;b['Base Color'].default_value=(*c,1);b['Roughness'].default_value=rough;b['Metallic'].default_value=metal;b['Emission Color'].default_value=(*(ec or c),1);b['Emission Strength'].default_value=emit;b['Coat Weight'].default_value=coat;b['Alpha'].default_value=alpha;return m
def ui(name,c,e=.16):return pbr('屏_'+name,(0,0,0),.6,0,e*.5,c)
def mesh(name,vs,fs,m,parent=None,smooth=False):
    me=D.meshes.new(name);me.from_pydata([tuple(v) for v in vs],[],fs);me.materials.append(m);o=O.new(name,me);S.collection.objects.link(o);o.parent=parent
    if smooth:me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    return o
def uitext(s,h,m,parent,x,y,z,align='CENTER',f='NotoSansSC-Bold.otf',rz=0):
    c=D.curves.new('屏字_'+s,'FONT');c.body=s;c.font=T3.font(f);c.size=h;c.align_x=align;c.materials.append(m);o=O.new('屏字_'+s,c);S.collection.objects.link(o);o.parent=parent;o.location=(x,y,z);o.rotation_euler.z=rz;return o
def rrect(w,h,r,n=8):
    return [(sx*(w/2-r)+r*math.cos(a),sy*(h/2-r)+r*math.sin(a)) for sx,sy,a0 in((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)) for a in[math.radians(a0+90*i/n) for i in range(n+1)]]
def flat(name,P,z,m,parent):return mesh(name,[(x,y,z) for x,y in P],[tuple(range(len(P)))],m,parent)
def disc(name,r,z,m,parent,n=40,r0=0):
    if r0:
        P=[(q*math.cos(2*math.pi*i/n),q*math.sin(2*math.pi*i/n),z) for q in(r0,r) for i in range(n)];return mesh(name,P,[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)],m,parent)
    return flat(name,[(r*math.cos(2*math.pi*i/n),r*math.sin(2*math.pi*i/n)) for i in range(n)],z,m,parent)

HIT=[(.10,1.),(.36,.8),(.66,.95),(1.16,1.2),(1.46,.7),(1.80,.9),
     (3.1,.18),(4.55,.22),
     (5.38,.35),(5.62,.8),(5.86,.65),(6.08,.35),
     (7.02,1.05),(7.28,.8),(7.60,1.15),(7.92,.6),
     (9.3,.16),(10.7,.2),(11.5,.16)]
def loud(t):return min(1.2,sum(a*math.exp(-((t-h)/.11)**2) if t<h else a*math.exp(-(t-h)/.16) for h,a in HIT))

co=O['pr_coffee.001'];NR,NA,RC=56,96,.0378;zl=max(v.co.z for v in co.data.vertices)-.0022
P=[(0,0)]+[(RC*(i+1)/NR*math.cos(2*math.pi*j/NA),RC*(i+1)/NR*math.sin(2*math.pi*j/NA)) for i in range(NR) for j in range(NA)]
F=[(0,1+j,1+(j+1)%NA) for j in range(NA)]+[(1+i*NA+j,1+(i+1)*NA+j,1+(i+1)*NA+(j+1)%NA,1+i*NA+(j+1)%NA) for i in range(NR-1) for j in range(NA)]
cm=D.materials['pr_coffee'].copy();cm.name='water_咖啡';cb=cm.node_tree.nodes['Principled BSDF'].inputs;cb['Roughness'].default_value=.02
liq=mesh('凉咖啡',[(x,y,zl) for x,y in P],F,cm,co.parent,True);liq.matrix_parent_inverse=co.matrix_parent_inverse.copy();liq.location=co.location;liq.rotation_mode=co.rotation_mode;liq.rotation_euler=co.rotation_euler;co.hide_render=True
XY=np.array(P);T=np.arange(0,N+2)/FPS;H=np.zeros((len(P),len(T)));C,LAM=.058,.0088;W=2*math.pi*C/LAM
def src(cx,cy,g):
    d=np.hypot(XY[:,0]-cx,XY[:,1]-cy)
    for h,a in HIT:
        tau=T[None,:]-h-d[:,None]/C;q=np.clip(tau,0,None)
        H[:]+=g*a*np.sin(W*q)*(1-np.exp(-q/.03))*np.exp(-q/.30)*(1/(1+d[:,None]/.03))
src(.011,-.007,1.);src(.058,.040,.55);src(-.046,.050,.45)
H*=.00019
U,s_,Vt=np.linalg.svd(H,full_matrices=False);K=16;liq.shape_key_add(name='静')
base=np.array([(x,y,zl) for x,y in P]);base[:,2]+=.0012*np.exp(-(RC-np.hypot(XY[:,0],XY[:,1]))/.0013)
liq.data.vertices.foreach_set('co',base.ravel());liq.data.shape_keys.key_blocks[0].data.foreach_set('co',base.ravel())
nt=cm.node_tree;pb=nt.nodes['Principled BSDF'].inputs;tc=nt.nodes.new('ShaderNodeTexCoord');ln=nt.nodes.new('ShaderNodeVectorMath');ln.operation='LENGTH';sx=nt.nodes.new('ShaderNodeVectorMath');sx.operation='MULTIPLY';sx.inputs[1].default_value=(1,1,0);mr=nt.nodes.new('ShaderNodeMapRange');mr.inputs[1].default_value=RC-.0030;mr.inputs[2].default_value=RC-.0004;mx=nt.nodes.new('ShaderNodeMix');mx.data_type='RGBA';mx.inputs[6].default_value=(.0045,.0016,.0007,1);mx.inputs[7].default_value=(.16,.055,.014,1)
for a_,b_ in((tc.outputs['Object'],sx.inputs[0]),(sx.outputs[0],ln.inputs[0]),(ln.outputs['Value'],mr.inputs[0]),(mr.outputs[0],mx.inputs[0]),(mx.outputs[2],pb['Base Color'])):nt.links.new(a_,b_)
for k in range(K):
    kb=liq.shape_key_add(name=f'波{k}');A=np.abs(Vt[k]).max()*s_[k];c=base.copy();c[:,2]+=U[:,k]*A;kb.data.foreach_set('co',c.ravel());kb.slider_min=-1;kb.slider_max=1
    for f in range(N+2):kb.value=float(Vt[k,f]*s_[k]/A);kb.keyframe_insert('value',frame=f)
lin(liq.data.shape_keys)
c2=O['pr_coffee.003'];l2=O.new('凉咖啡2',liq.data);S.collection.objects.link(l2);l2.parent=c2.parent;l2.matrix_parent_inverse=c2.matrix_parent_inverse.copy();l2.location=c2.location+V((0,0,max(v.co.z for v in c2.data.vertices)-.0022-zl));l2.rotation_mode=c2.rotation_mode;l2.rotation_euler=c2.rotation_euler;l2.scale=(1.035,1.035,1);c2.hide_render=True

from props09 import phone
PH=phone.build('xiaoyu',power=.4);phone.lean(PH,(.424,-1.351,Z0),37,-7);phone.animate(PH,N,level=lambda t:min(1.15,loud(t)*1.6),t0='00:41')
p0=PH.location.copy()
bake(PH,N,lambda f:p0+V((noise.noise(V((f*1.9,0,0))),0,abs(noise.noise(V((0,f*1.9,5))))))*.0006*loud(f/FPS),('location',))
for f in range(0,N+2,2):phone.power(PH,.23+.11*min(1.,loud(f/FPS)),f)

def sachet(x,y,rz,c,title,seed,z=0):
    w,h,n,m_=.092,.128,18,24;r=random.Random(seed);V0=[];tear=[noise.noise(V((i*.45,seed,0)))*.007 for i in range(n+1)]
    for side in(0,1):
        for j in range(m_+1):
            for i in range(n+1):
                u,v=i/n*2-1,j/m_;puff=.0065*(1-u**4)*min(1,v*7)*(.75+.6*v)
                Y=(v-.5)*h+(tear[i]+(.0 if side else -.006))*v**6;zz=puff*(1 if side else -.12)+.0011*noise.noise(V((u*3,v*4,seed+side)))+.0005
                if side:zz+=.012*max(0,v-.82)/.18*(1-u*u*.6)
                V0.append((u*w/2,Y,max(.0004,zz)+z))
    q=(n+1)*(m_+1);Fs=[(s*q+j*(n+1)+i,s*q+j*(n+1)+i+1,s*q+(j+1)*(n+1)+i+1,s*q+(j+1)*(n+1)+i) for s in(0,1) for j in range(m_) for i in range(n)]
    m=pbr('膜袋_'+title,c,.24,.55);nt=m.node_tree;b=nt.nodes['Principled BSDF'];g=nt.nodes.new('ShaderNodeNewGeometry');mx=nt.nodes.new('ShaderNodeMix');mx.data_type='RGBA';mx.inputs[6].default_value=(*c,1);mx.inputs[7].default_value=(.8,.8,.82,1);nt.links.new(g.outputs['Backfacing'],mx.inputs[0]);nt.links.new(mx.outputs[2],b.inputs['Base Color'])
    tx=nt.nodes.new('ShaderNodeTexNoise');tx.inputs['Scale'].default_value=55;tc=nt.nodes.new('ShaderNodeTexCoord');bp=nt.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.35;bp.inputs['Distance'].default_value=.003;nt.links.new(tc.outputs['Object'],tx.inputs[0]);nt.links.new(tx.outputs[0],bp.inputs['Height']);nt.links.new(bp.outputs[0],b.inputs['Normal'])
    o=mesh('面膜袋',V0,Fs,m,None,True);o.location=(x,y,Z0);o.rotation_euler.z=rz
    k=pbr('膜袋字',(.97,.95,.92),.4)
    for s,hh,yy in((title,.0155,-.012),('睡前敷一片',.0072,-.028)):
        t=uitext(s,hh,k,o,0,yy,.0125+z);t.data.resolution_u=3
    return o
sachet(.345,-1.655,math.radians(24),(.55,.16,.25),'补水面膜',3);sachet(.118,-1.575,math.radians(-28),(.08,.25,.31),'冰川面膜',8,.004)

tis=D.materials.new('纸巾_薄');nt=tis.node_tree;nt.nodes.clear();ou=nt.nodes.new('ShaderNodeOutputMaterial');mx=nt.nodes.new('ShaderNodeMixShader');mx.inputs[0].default_value=.46;df=nt.nodes.new('ShaderNodeBsdfDiffuse');df.inputs[0].default_value=(.84,.83,.80,1);tl=nt.nodes.new('ShaderNodeBsdfTranslucent');tl.inputs[0].default_value=(.90,.86,.78,1)
nx=nt.nodes.new('ShaderNodeTexNoise');nx.inputs['Scale'].default_value=420;nx.inputs['Detail'].default_value=3;tc=nt.nodes.new('ShaderNodeTexCoord');bp=nt.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.35;bp.inputs['Distance'].default_value=.0006
for a_,b_ in((tc.outputs['UV'],nx.inputs[0]),(nx.outputs[0],bp.inputs['Height']),(bp.outputs[0],df.inputs['Normal']),(df.outputs[0],mx.inputs[1]),(tl.outputs[0],mx.inputs[2]),(mx.outputs[0],ou.inputs[0])):nt.links.new(a_,b_)
def crumple(x,y,k,a,seed):
    """render script"""
    g=np.random.default_rng(900+seed);M=84;u=np.linspace(-.5,.5,M);X_,Y_=np.meshgrid(u,u);uv=np.stack([X_.ravel(),Y_.ravel()],1);Q_=np.stack([uv[:,0]*.20,uv[:,1]*.20,.0015*np.sin(uv[:,0]*23+seed)*np.cos(uv[:,1]*19)],1);tg=.0245*k
    for it in range(60):
        rad=np.linalg.norm(Q_,axis=1);m_=np.percentile(rad,95)
        if m_<tg:break
        far=Q_[g.choice(np.flatnonzero(rad>=np.percentile(rad,88)))];n=far/np.linalg.norm(far)+g.normal(0,.42,3);n/=np.linalg.norm(n);h=Q_@n;d=max(m_*g.uniform(.45,.72),tg*.72);ov=np.clip(h-d,0,None)
        Q_=Q_-np.outer(ov*g.uniform(1.75,1.95),n)+g.normal(0,1,3)*.0002;Q_-=np.median(Q_,axis=0)*.5
    w=np.array([[noise.noise(V((q[0]*70,q[1]*70,q[2]*70+seed+j*9))) for j in range(3)] for q in Q_]);Q_+=w*.0022;Q_[:,2]*=.80;Q_[:,2]-=np.percentile(Q_[:,2],1.2);Q_[:,2]=np.clip(Q_[:,2],.0001,None)
    o=mesh('摆_tissue团',Q_.tolist(),[(j*M+i,j*M+i+1,(j+1)*M+i+1,(j+1)*M+i) for j in range(M-1) for i in range(M-1)],tis,None,True);ul=o.data.uv_layers.new(name='UV');ul.data.foreach_set('uv',uv[[l.vertex_index for l in o.data.loops]].ravel());o.location=(x,y,Z0);o.rotation_euler.z=math.radians(a);return o
for i,(q,x,y,k,a) in enumerate(((0,.212,-1.405,.95,60),(0,.520,-1.590,.72,0),(1,.590,-1.648,.85,40),(1,.378,-1.655,.80,200),(0,.075,-1.565,.74,75),(2,.155,-1.680,.9,250),(1,.255,-1.095,1.,310),(2,.772,-1.340,1.,20),(1,.225,-1.695,.8,170),(0,.62,-1.09,.9,90),(2,.19,-1.05,1.,30))):crumple(x,y,k,a,i)
A9.place('tissue',(.735,-1.265,Z0+.0006),25,1.,'open0');A9.place('tissue',(.040,-1.430,Z0+.0006),-50,.85,'open1')
A9.place('tissue',(.292,-1.285,Z0+.0006),140,.62,'open1');A9.place('round_spectacles',(.285,-1.215,Z0),-150,.86);A9.place('office_notepads',(.585,-1.065,Z0+.0004),-24,.62,'yellow_pad');A9.place('stationery_supplies',(.595,-1.085,Z0+.0066),52,.9,'pen_blue')
def stain(x,y,r0,r1,c,al,seed):
    m=pbr('渍',c,.8);nt=m.node_tree;b=nt.nodes['Principled BSDF'].inputs;nx=nt.nodes.new('ShaderNodeTexNoise');nx.noise_dimensions='4D';nx.inputs['W'].default_value=seed;nx.inputs['Scale'].default_value=38;tc=nt.nodes.new('ShaderNodeTexCoord');mr=nt.nodes.new('ShaderNodeMapRange');mr.inputs[1].default_value=.36;mr.inputs[2].default_value=.66;mr.inputs[4].default_value=al
    nt.links.new(tc.outputs['Object'],nx.inputs['Vector']);nt.links.new(nx.outputs[0],mr.inputs[0]);nt.links.new(mr.outputs[0],b['Alpha']);o=disc('渍',r1,0,m,None,64,r0);o.location=(x,y,Z0+.0006);o.visible_shadow=False
for q in((.505,-1.500,.0265,.0292,(.10,.035,.012),.75,1),(.532,-1.482,.0262,.0286,(.10,.035,.012),.5,2),(.225,-1.480,.0262,.0290,(.10,.035,.012),.7,3)):stain(*q)

def lathe(name,prof,m,loc,rot=(0,0,0),n=40,sq=0):
    vs=[];fs=[]
    for x,z in prof:
        for i in range(n):
            a=2*math.pi*i/n;k=1/max(abs(math.cos(a)),abs(math.sin(a)))**sq if sq else 1;vs.append((x*k*math.cos(a),x*k*math.sin(a),z))
    L=len(prof)
    for j in range(L-1):fs+=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for i in range(n)]
    o=mesh(name,vs,fs,m,None,True);o.location=loc;o.rotation_euler=rot;return o
def wire(name,P,rad,m,cyc=False,res=10):
    c=D.curves.new(name,'CURVE');c.dimensions='3D';c.bevel_depth=rad;c.bevel_resolution=3;c.resolution_u=res;sp=c.splines.new('BEZIER');sp.bezier_points.add(len(P)-1);sp.use_cyclic_u=cyc
    for b,q in zip(sp.bezier_points,P):b.co=q;b.handle_left_type=b.handle_right_type='AUTO'
    c.materials.append(m);o=O.new(name,c);S.collection.objects.link(o);return o
G_=random.Random(77);U_=G_.uniform
cab=pbr('充电线皮',(.55,.54,.50),.45);zc=Z0+.0019
wire('充电线',[(.3990,-1.4075,Z0+.0036),(.412,-1.418,zc),(.455,-1.432,zc),(.520,-1.452,zc),(.553,-1.505,zc),(.500,-1.545,zc),(.440,-1.505,zc),(.470,-1.455,zc+.0036),(.535,-1.475,zc+.001),(.512,-1.525,zc+.0036),(.430,-1.560,zc),(.330,-1.520,zc),(.300,-1.450,zc),(.345,-1.425,zc),(.372,-1.480,zc),(.318,-1.530,zc+.0036),(.290,-1.640,zc),(.330,-1.710,zc),(.345,-1.770,zc),(.351,-1.803,Z0-.004),(.352,-1.812,Z0-.05),(.350,-1.816,Z0-.40)],.0017,cab)
plug=mesh('插头',[(x,y,z) for z in(0,.0062) for x,y in rrect(.0115,.021,.003,4)],[tuple(range(20)),tuple(range(20,40))]+[(i,(i+1)%20,20+(i+1)%20,20+i) for i in range(20)],cab);plug.location=(.3910,-1.4005,Z0+.0005);plug.rotation_euler.z=math.radians(49)
def polish(x,y,c,rot=None,rz=0):
    b=pbr('指甲油',c,.12,0,coat=1);k=pbr('瓶盖',(.012,.012,.013),.35);e=O.new('指甲油',None);S.collection.objects.link(e)
    for o in(lathe('瓶身',[(0,0),(.0095,0),(.0112,.0016),(.0116,.004),(.0116,.021),(.0105,.0245),(.0062,.027),(.0058,.0295)],b,(0,0,0),n=144,sq=.55),lathe('瓶盖',[(.0068,.0290),(.0070,.0295),(.0064,.052),(.0056,.0555),(0,.0560)],k,(0,0,0))):o.parent=e
    e.location=(x,y,Z0+(.0118 if rot else 0));e.rotation_euler=(math.radians(rot or 0),0,math.radians(rz));return e
polish(.522,-1.423,(.42,.006,.02));polish(.330,-1.405,(.30,.02,.10),90,55);polish(.335,-1.225,(.02,.025,.05));polish(.168,-1.378,(.50,.12,.10));polish(.470,-1.635,(.42,.006,.02),90,-130)
tie=[pbr('皮筋',c,.9) for c in((.010,.010,.012),(.16,.02,.035),(.05,.06,.10))]
for i,(x,y,q) in enumerate(((.348,-1.462,.017),(.590,-1.545,.020),(.236,-1.470,.016),(.085,-1.485,.021),(.505,-1.665,.018))):
    a0=U_(0,6);wire('皮筋',[(x+q*(1+U_(-.22,.22))*math.cos(a0+j*math.pi/4),y+q*(1+U_(-.22,.22))*math.sin(a0+j*math.pi/4),Z0+.0020+U_(0,.0022)) for j in range(8)],.0019,tie[i%3],True)
pin=pbr('发卡',(.03,.022,.018),.3,.8)
for x,y,a in((.300,-1.375,.5),(.312,-1.383,1.4),(.600,-1.585,2.6),(.225,-1.300,.1),(.05,-1.40,2.0)):
    q=lambda u,v:(x+u*math.cos(a)-v*math.sin(a),y+u*math.sin(a)+v*math.cos(a),Z0+.0012)
    wire('发卡',[q(-.024,.0016),q(-.012,.0005),q(-.004,.0016),q(.004,.0004),q(.024,.0012),q(.0262,0),q(.024,-.0012),q(-.025,-.0010)],.0007,pin)

def cotton(x,y,a,seed):
    m=pbr('化妆棉',(.8,.78,.74),1.);nt=m.node_tree;nx=nt.nodes.new('ShaderNodeTexNoise');nx.noise_dimensions='4D';nx.inputs['W'].default_value=seed;nx.inputs['Scale'].default_value=30;tc=nt.nodes.new('ShaderNodeTexCoord');mr=nt.nodes.new('ShaderNodeMapRange');mr.inputs[1].default_value=.52;mr.inputs[2].default_value=.62;mx=nt.nodes.new('ShaderNodeMix');mx.data_type='RGBA';mx.inputs[6].default_value=(.8,.78,.74,1);mx.inputs[7].default_value=(.45,.02,.05,1)
    nt.links.new(tc.outputs['Object'],nx.inputs['Vector']);nt.links.new(nx.outputs[0],mr.inputs[0]);nt.links.new(mr.outputs[0],mx.inputs[0]);nt.links.new(mx.outputs[2],nt.nodes['Principled BSDF'].inputs['Base Color'])
    o=lathe('化妆棉',[(0,0),(.027,0),(.0285,.0018),(.0275,.0036),(.015,.0042),(0,.0040)],m,(x,y,Z0+.0004),(math.radians(a),0,seed));return o
cotton(.700,-1.350,0,1.3);cotton(.722,-1.328,7,2.7);cotton(.105,-1.505,0,5.1)

bag=sachet(.545,-1.625,math.radians(62),(.42,.24,.03),'海盐薯片',21);bag.scale=(1.75,1.75,2.4)
chm=pbr('薯片',(.62,.34,.09),.55);nt=chm.node_tree;nx=nt.nodes.new('ShaderNodeTexNoise');nx.inputs['Scale'].default_value=55;nx.inputs['Detail'].default_value=6;tc=nt.nodes.new('ShaderNodeTexCoord');cr=nt.nodes.new('ShaderNodeValToRGB');cr.color_ramp.elements[0].position=.35;cr.color_ramp.elements[0].color=(.34,.13,.025,1);cr.color_ramp.elements[1].position=.6;cr.color_ramp.elements[1].color=(.70,.42,.12,1)
bp=nt.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.8;bp.inputs['Distance'].default_value=.002
for a,b in((tc.outputs['Object'],nx.inputs[0]),(nx.outputs[0],cr.inputs[0]),(cr.outputs[0],nt.nodes['Principled BSDF'].inputs['Base Color']),(nx.outputs[0],bp.inputs['Height']),(bp.outputs[0],nt.nodes['Principled BSDF'].inputs['Normal'])):nt.links.new(a,b)
def chip(x,y,z=0,k=1.,part=1.):
    vs=[(0,0,0)];n=28;sd=U_(0,99)
    for q in range(1,6):
        for i in range(n):
            a=2*math.pi*i/n;R0=.021*k*(1+.13*noise.noise(V((math.cos(a)*1.3,math.sin(a)*1.3,sd))))*q/5
            if part<1 and math.cos(a)>.1:R0*=.35+.25*noise.noise(V((a*3,sd,0)))
            u,v=R0*math.cos(a)*1.15,R0*math.sin(a)*.9;vs.append((u,v,(u*u-v*v)*9/k+.0010*noise.noise(V((u*90,v*90,sd)))))
    fs=[(0,1+i,1+(i+1)%n) for i in range(n)]+[(1+q*n+i,1+(q+1)*n+i,1+(q+1)*n+(i+1)%n,1+q*n+(i+1)%n) for q in range(4) for i in range(n)]
    o=mesh('薯片',vs,fs,chm,None,True);o.modifiers.new('厚','SOLIDIFY').thickness=.0012;o.location=(x,y,Z0+.0045*k+z);o.rotation_euler=(U_(-.22,.22),U_(-.22,.22),U_(0,6.28));return o
for x,y,z,k,q in((.612,-1.535,0,1,1),(.585,-1.562,.004,.95,1),(.640,-1.560,.006,1.05,1),(.552,-1.530,0,.9,.5),(.455,-1.590,0,.9,1),(.405,-1.590,0,.8,.5),(.365,-1.562,0,1,1),(.625,-1.590,.012,1,1),(.280,-1.505,0,.8,.5),(.145,-1.520,0,.9,.6)):chip(x,y,z,k,q)

from props09 import tablemess as M
M.oil((.522,-1.338,Z0),20,w=.05);M.crumbs((.522,-1.335,Z0),-30,4,n=260,kind='辣')
M.coffee_ring((.330,-1.395,Z0),40,2);M.crumbs((.318,-1.405,Z0),70,9,n=300,kind='饼')
M.dried((.345,-1.180,Z0),10,w=.06);M.sugar((.350,-1.175,Z0),120,3,n=900)
M.prints((.503,-1.432,Z0),-20)

A9.place('tumbler',(.385,-1.055,Z0),0,1,'low_water');TB=A9._load('tissue')[2][0]
for i,(x,y,c,k) in enumerate(((.345,-1.540,(.75,.55,.12),.34),(.215,-1.415,(.60,.10,.14),.30),(.555,-1.625,(.12,.35,.55),.30),(.02,-1.50,(.75,.55,.12),.36))):
    b=O.new(f'糖纸{i}',TB.data.copy());S.collection.objects.link(b);b.data.materials.clear();b.data.materials.append(pbr('糖纸',c,.22,.75));b.scale=(k*1.6,k*.9,k*.8);b.location=(x,y,Z0);b.rotation_euler.z=i*1.9
lathe('润唇膏',[(0,0),(.0078,0),(.0082,.0008),(.0082,.044),(.0078,.0445),(.0078,.0455),(.0082,.046),(.0082,.066),(.0076,.067),(0,.067)],pbr('唇膏壳',(.62,.50,.42),.35,coat=.5),(.395,-1.520,Z0+.0083),(math.radians(90),0,math.radians(118)))
kc=mesh('房卡',[(x,y,z) for z in(0,.0009) for x,y in rrect(.0856,.054,.0032,5)],[tuple(range(24))[::-1],tuple(range(24,48))]+[(i,(i+1)%24,24+(i+1)%24,24+i) for i in range(24)],pbr('房卡',(.035,.05,.045),.3,coat=.6));kc.location=(.200,-1.385,Z0+.003);kc.rotation_euler=(math.radians(2),math.radians(-3),math.radians(-37))
rp_=pbr('小票',(.74,.72,.66),.75);n=24;vs=[(x*.029,(j/n-.5)*.15,.0008+.020*max(0,j/n-.62)**1.6*2.6+.0012*math.sin(j*.9+x)) for j in range(n+1) for x in(-1,1)];tk=mesh('小票',vs,[(2*j,2*j+1,2*j+3,2*j+2) for j in range(n)],rp_,None,True);tk.location=(.285,-1.590,Z0+.0006);tk.rotation_euler.z=math.radians(17)
inkm=pbr('小票墨',(.08,.07,.09),.8)
for j in range(12):
    w_=.008+G_.random()*.034;y=-.066+j*.0068;mesh('小票字',[(-.024,y,.0022),(-.024+w_,y,.0022),(-.024+w_,y+.0021,.0022),(-.024,y+.0021,.0022)],[(0,1,2,3)],inkm,tk)

def settle(pre):
    from mathutils.bvhtree import BVHTree
    bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();CE=.002;X0,Y0=-.45,-1.80;Hf=np.full((800,520),Z0)
    def tree(rt):
        vs=[];fs=[]
        for o in [rt,*rt.children_recursive]:
            if o.type not in('MESH','CURVE') or o.hide_render:continue
            e=o.evaluated_get(dg);me=e.to_mesh();b=len(vs);vs+=[o.matrix_world@v.co for v in me.vertices];fs+=[tuple(b+i for i in q.vertices) for q in me.polygons];e.to_mesh_clear()
        return BVHTree.FromPolygons(vs,fs) if fs else None,vs
    def field(rt):
        t,vs=tree(rt)
        if not t:return []
        a=[min(v[k] for v in vs) for k in(0,1,2)];b=[max(v[k] for v in vs) for k in(0,1,2)];L=[]
        for ix in range(max(0,int((a[0]-X0)/CE)),min(799,int((b[0]-X0)/CE)+1)+1):
            for iy in range(max(0,int((a[1]-Y0)/CE)),min(519,int((b[1]-Y0)/CE)+1)+1):
                q=V((X0+ix*CE,Y0+iy*CE,0));lo=t.ray_cast(V((q.x,q.y,a[2]-.01)),V((0,0,1)))[0]
                if lo is None:continue
                hi=t.ray_cast(V((q.x,q.y,b[2]+.01)),V((0,0,-1)))[0];L.append((ix,iy,lo.z,(hi or lo).z))
        return L
    for n in('pr_coffee','pr_coffee.002','pr_coffee.004','pr_latiao.001',PAD.name,'充电线','插头'):
        for ix,iy,lo,hi in field(O[n]):
            if hi<Z0+.3:Hf[ix,iy]=max(Hf[ix,iy],hi)
    for ix,iy,lo,hi in field(PH):Hf[ix,iy]=max(Hf[ix,iy],hi)
    done=set();SP=sorted(((x,y) for x in range(-32,33,2) for y in range(-32,33,2)),key=lambda q:(math.hypot(*q),q))
    for k in pre:
        for o in [o for o in O if o.parent is None and o.name.startswith(k) and o.name not in done and '渣' not in o.name and o.name in S.objects]:
            done.add(o.name);L=field(o)
            if not L:continue
            I=np.array([q[0] for q in L]);J=np.array([q[1] for q in L]);lo=np.array([q[2] for q in L]);hi=np.array([q[3] for q in L]);best=None;rmax=float(np.hypot(X0+I*CE-CX,Y0+J*CE-CY).max())
            for dx,dy in SP:
                a,b=I+dx,J+dy
                if (dx or dy) and max(np.hypot(X0+a*CE-CX,Y0+b*CE-CY).max(),0)>max(rmax,RT):continue
                up=float((Hf[a,b]-lo).max());c=max(up,0)+.16*CE*math.hypot(dx,dy)
                if best is None or c<best[0]-1e-6:best=(c,dx,dy,up)
            _,dx,dy,up=best;up+=.0002;o.location+=V((dx*CE,dy*CE,up));np.maximum.at(Hf,(I+dx,J+dy),hi+up)
            if up>.012:print('打垫高',o.name,round(up,4),dx,dy)
settle(('摆_office','面膜袋','小票','房卡','化妆棉','摆_stationery','摆_tumbler','摆_tissue','摆_round','指甲油','润唇膏','薯片','皮筋','发卡','糖纸'))

S.view_settings.exposure=2.25
for m in D.materials:
    if m.name.startswith('屏_') or not m.node_tree:continue
    for n in m.node_tree.nodes:
        k=n.inputs.get('Emission Strength') or (n.inputs.get('Strength') if n.type=='EMISSION' else None)
        if k and k.default_value>0 and not k.is_linked:k.default_value*=.08 if m.name in('rm_灯泡','rm_烛泡') else .10
S.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.20
for o in O:
    if o.type=='LIGHT' and o.name.startswith('灯_'):
        o.data.energy*=.008 if '吊灯' in o.name else .15 if o.name=='灯_窗引导' else 0. if '窗' in o.name else .012
        if '窗' not in o.name:o.data.color=(1.,.60,.28)
kd=D.lights.new('台灯主光','AREA');kd.shape='DISK';kd.size=.16;kd.energy=4.2;kd.color=(1.,.60,.26);kd.spread=math.radians(85);kq=O.new('台灯主光',kd);S.collection.objects.link(kq);kq.visible_camera=False
kq.location=(CX+1.05,CY+.75,Z0+.62);kq.rotation_euler=(V((CX,CY-.02,Z0))-kq.location).to_track_quat('-Z','Y').to_euler()

rl=D.lights.new('咖啡倒影','AREA');rl.shape='RECTANGLE';rl.size,rl.size_y=.10,.037;rl.energy=.15;rl.color=(1.,.66,.34);ro=O.new('咖啡倒影',rl);S.collection.objects.link(ro);ro.visible_camera=ro.visible_diffuse=ro.visible_transmission=ro.visible_volume_scatter=False
lc=D.collections.new('只照咖啡');lc.objects.link(liq);ro.light_linking.receiver_collection=lc
for o in O:
    if o.name.startswith('烛泡'):o.visible_glossy=False
c_=V((.650,-1.432,Z0+.036));ro.location=c_+V((-.44,.74,1.23));ro.rotation_euler=(c_-ro.location).to_track_quat('-Z','Y').to_euler()

s=lambda t:t*FPS
cx,cy,cz=.650,-1.432,Z0+.036
ipx=.075
K=[
 (0,   (cx+.052,cy-.098,cz+.122),(cx-.002,cy+.002,cz),62),
 (1.0, (cx+.056,cy-.108,cz+.132),(cx-.004,cy+.004,cz),62),
 (2.1, (cx+.060,cy-.160,cz+.150),(cx-.022,cy+.012,cz-.002),58),
 (3.5, (.665,-1.750,Z0+.172),(.530,-1.400,Z0+.026),53),
 (4.7, (.570,-1.775,Z0+.180),(.448,-1.345,Z0+.034),52),
 (5.9, (.455,-1.755,Z0+.184),(.416,-1.325,Z0+.036),53),
 (7.0, (.365,-1.780,Z0+.180),(.372,-1.335,Z0+.036),52),
 (8.0, (.262,-1.800,Z0+.172),(.300,-1.340,Z0+.036),50),
 (9.1, (.200,-1.800,Z0+.170),(.190,-1.305,Z0+.054),50),
 (10.2,(.160,-1.768,Z0+.182),(.112,-1.250,Z0+.076),50),
 (N/30,(.138,-1.722,Z0+.198),(ipx+.004,-1.230,Z0+.090),50)]
CAM=camera(N,[(s(k[0]),k[1]) for k in K],[(s(k[0]),k[2]) for k in K],lens=[(s(k[0]),k[3]) for k in K],roll=[(0,-5),(s(3.4),-1.5),(s(7),1.2),(N,0)],shake=.28,seed=4,clip=(.004,300))

STAGE=O.new('整组',None);S.collection.objects.link(STAGE);TB_=O['KIT_table_root'].location
SM=Matrix.Translation((TB_.x,TB_.y,.7502))@Matrix.Rotation(math.pi/2,4,'Z')@Matrix.Translation((-CX,-CY,-Z0));STAGE.matrix_world=SM
for o in list(S.objects):
    if o is not STAGE and o.parent is None and (o.name not in OLD or o.name in('pr_coffee','pr_coffee.002','pr_coffee.004','pr_latiao.001')):o.parent=STAGE
bpy.context.view_layer.update();WP=lambda *q:SM@V(q)

for m in D.materials:
    if m.name.startswith('纸巾') and m is not tis and m.node_tree.nodes.get('Principled BSDF'):m.node_tree.nodes['Principled BSDF'].inputs['Subsurface Weight'].default_value=.7
look.wear(.8,skip=('渍','纸巾','糖纸','薯片','Text','tm_纸巾','tm_印'))
look.haze(.012,box=((-4.4,-3.4,.02),(4.4,3.4,2.9)))
look.camera(CAM,focus=[(1,WP(cx,cy,cz)),(66,WP(cx-.01,cy,cz)),(104,WP(.424,-1.31,Z0+.045)),(243,WP(.424,-1.31,Z0+.045)),(290,WP(ipx,-1.24,Z0+.08)),(N,WP(ipx,-1.24,Z0+.08))],fstop=8,frames=(1,N))
for fc in [x for l in CAM.data.animation_data.action.layers for st in l.strips for b in st.channelbags for x in b.fcurves if x.data_path.endswith('aperture_fstop')]:
    for k in fc.keyframe_points:k.co.y=k.handle_left.y=k.handle_right.y=13-5*sm(k.co.x,55,105)
s09.subs('09-01',CAM)
