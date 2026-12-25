import sys,os
ROOT=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..'));sys.path.insert(0,os.path.join(ROOT,'lib'))
from s23 import *
from s23 import _mat,_attr
import numpy as np
import text3d as T,look as LK
from look23 import look as light23
from detail23 import _domes,_mesh,_band,_swab,_pin,_cap,_hair,_strand,_pile,HAIR
from mathutils.bvhtree import BVHTree
from p23_lastnight import corner
N_=450;begin(N_);light23('mirror');S.view_settings.exposure=.75
fr=lambda s:round(s*FPS)+1
Y=MIRROR_Y+.0012;C1,C2=123,330
def fog_nodes():
    """render script"""
    fog_mirror(1.0,rough=.15,milk=.50);ft=D.materials['雾镜'].node_tree;B=sorted((n for n in ft.nodes if n.type=='BSDF_PRINCIPLED'),key=lambda n:n.inputs['Roughness'].default_value)
    for n in ft.nodes:
        if n.type=='MAP_RANGE' and n.inputs['To Max'].default_value<.5:n.inputs['From Min'].default_value=.69;n.inputs['From Max'].default_value=.71
        if n.type=='MAP_RANGE' and n.inputs['To Min'].default_value>.9:n.inputs['To Min'].default_value=.975
    def fm(op,a,b=None,c=None):
        n=ft.nodes.new('ShaderNodeMath');n.operation=op
        for i,q in enumerate((a,b,c)):
            if q is None:continue
            if isinstance(q,(int,float)):n.inputs[i].default_value=q
            else:ft.links.new(q,n.inputs[i])
        return n.outputs[0]
    ge=ft.nodes.new('ShaderNodeNewGeometry');sx=ft.nodes.new('ShaderNodeSeparateXYZ');ft.links.new(ge.outputs['Position'],sx.inputs[0]);X_,_y,Z_=sx.outputs
    def fnoise(sc,det):n=ft.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=sc;n.inputs['Detail'].default_value=det;ft.links.new(ge.outputs['Position'],n.inputs['Vector']);return n.outputs[0]
    dist=fm('MINIMUM',fm('MINIMUM',fm('SUBTRACT',X_,4.97),fm('SUBTRACT',6.73,X_)),fm('MINIMUM',fm('SUBTRACT',Z_,1.02),fm('SUBTRACT',2.08,Z_)))
    mr=ft.nodes.new('ShaderNodeMapRange');mr.interpolation_type='SMOOTHSTEP';mr.inputs['From Min'].default_value=.004;mr.inputs['From Max'].default_value=.045;ft.links.new(fm('MULTIPLY_ADD',fm('SUBTRACT',fnoise(7,5),.5),.10,dist),mr.inputs['Value'])
    mxs=next(n for n in ft.nodes if n.type=='MIX_SHADER');old=mxs.inputs[0].links[0].from_socket;ft.links.new(fm('MULTIPLY',old,mr.outputs[0]),mxs.inputs[0]);B[0].inputs['Base Color'].default_value=(.62,.66,.68,1)
    cr=ft.nodes.new('ShaderNodeValToRGB');e=cr.color_ramp.elements;e[0].position=.34;e[0].color=(.34,.37,.39,1);e[1].position=.62;e[1].color=(.62,.64,.64,1);ft.links.new(fnoise(2.6,5),cr.inputs[0]);ft.links.new(cr.outputs[0],B[1].inputs['Base Color'])
fog_nodes()
only=D.collections.new('只照雾');only.objects.link(O('大镜子'))
def fogsun(at,to,e,size,col,name):
    l=area(at,to,e,size,col,name);l.visible_glossy=l.visible_transmission=l.visible_volume_scatter=False;l.light_linking.receiver_collection=only;return l
fogsun((6.42,.36,1.58),(6.02,.07,1.32),7,.20,(1,.50,.18),'雾光_壁0');fogsun((4.80,.5,1.70),(5.2,.07,1.45),3,.22,(1,.50,.18),'雾光_壁1')
for i,z_ in enumerate((1.20,2.02)):
    l=fogsun((5.02,2.9,z_),(5.02,0,z_),15,1.28,(.62,.80,1),'雾光_窗扇%d'%i);l.data.shape='RECTANGLE';l.data.size_y=.70;l.visible_glossy=True

def curve(P_,n=60):
    P_=[V((*p,0)) for p in P_];m=len(P_)-1
    return np.array([catmull([(i,p) for i,p in enumerate(P_)],m*j/n)[:2] for j in range(n+1)])
H=.245;Z0=1.155
ST=[(.745,[(-.13,.76),(-.02,.90),(.035,1.0),(.03,.72),(.005,.35),(-.005,0)],.0180),
    (.850,[(0,.70),(.02,.66)],.0165),(.852,[(0,.24),(.015,.19)],.0175),
    (.925,[(.10,.95),(.07,.74),(.05,.56),(.24,.62),(.44,.57),(.55,.38),(.50,.16),(.30,.02),(.03,.09)],.0150),(.925,[(.09,.965),(.32,.95),(.62,1.0)],.0135),
    (1.110,[(.50,1.04),(.27,.82),(.10,.50),(.07,.22),(.22,.01),(.44,.05),(.55,.25),(.44,.45),(.25,.45),(.10,.27)],.0150)]
u0,u1,z0,z1,RES=.42,1.42,1.022,1.62,.0016;nu,nz=int((u1-u0)/RES),int((z1-z0)/RES);U,Z=np.meshgrid(np.linspace(u0,u1,nu),np.linspace(z0,z1,nz));SD=np.full(U.shape,9.);LANE=np.zeros(U.shape)
for si,(ou,P_,w) in enumerate(ST):
    c=curve(P_)*H+np.array([ou,Z0]);n=len(c);bb=(U>c[:,0].min()-.05)&(U<c[:,0].max()+.05)&(Z>c[:,1].min()-.05)&(Z<c[:,1].max()+.05);pu,pz=U[bb],Z[bb];best=np.full(pu.shape,9.);ln=np.zeros(pu.shape)
    for i in range(n-1):
        a,b=c[i],c[i+1];d=b-a;L2=max(1e-12,d@d);t=np.clip(((pu-a[0])*d[0]+(pz-a[1])*d[1])/L2,0,1);dx,dz=pu-a[0]-t*d[0],pz-a[1]-t*d[1];r_=np.hypot(dx,dz);q=(i+t)/(n-1)
        ww=w*(1.12-.34*q+.20*np.sin(q*7+si*2.1)*q)*(1+.10*noise.noise((i*.13,si*3.3,0)));s_=r_-ww;m=s_<best;best[m]=s_[m];ln[m]=((dx*d[1]-dz*d[0])/math.sqrt(L2))[m]
    o_=SD[bb];m=best<o_;o_[m]=best[m];SD[bb]=o_;l_=LANE[bb];l_[m]=ln[m];LANE[bb]=l_
SR=np.full(U.shape,9.);BORN=np.full(U.shape,1e5)
W_=mat_water('珠')
def run(u,z,L,f0,f1,w,seed,head=1.9,last=None,wob=1.):
    """render script"""
    xs=lambda t:wob*w*(1.6*noise.noise((t*L*14,seed*3.7,1))+.5*noise.noise((t*L*45,seed,2)))-wob*w*(1.6*noise.noise((0,seed*3.7,1))+.5*noise.noise((0,seed,2)));E=[];M=0
    for f in range(f0,f1+1):q=(f-f0)/(f1-f0);e=.25*q+.75*q**1.5+.045*math.sin(q*19+seed)*(1-q)*min(1,q*4);M=max(M,min(1,e));E.append(M)
    zz=z-Z;t=np.clip(zz/L,0,1);tx=np.interp(t,np.linspace(0,1,80),[xs(i/79) for i in range(80)]);ww=w*(.72+.28*np.interp(t,np.linspace(0,1,80),[noise.noise((i*.1*L/.2,seed,4)) for i in range(80)]));s_=np.hypot(U-u-tx,zz-t*L)-ww;bf=np.interp(t,E,np.arange(f0,f1+1));m=(s_<SR)|((s_<0)&(bf<BORN));SR[m]=s_[m];BORN[m]=bf[m]
    b=blob('珠头',[((0,0,0),w*head),((0,0,w*head*.9),w*head*.72),((0,0,w*head*1.7),w*head*.4)],W_,w*.3)
    for f in range(max(0,f0-18),min(f1,N_+1)+1):
        g=sm((f-f0+18)/18);e=E[f-f0] if f>=f0 else 0;b.location=(6.73-u-xs(e),MIRROR_Y+.0008,z-e*L);b.scale=(g,.62*g,g);b.keyframe_insert('location',frame=f);b.keyframe_insert('scale',frame=f)
    interp(b);born(b,max(1,f0-17),f1+1 if last else None);return b
for a in((.985,1.150,.085,-60,50,.0021,2),(1.165,1.148,.12,-150,-20,.0026,3),(.935,1.165,.06,-30,75,.0017,4),(.856,1.188,.13,10,110,.0021,5),(1.232,1.20,.11,30,130,.0019,6),(1.03,1.158,.12,60,160,.0022,8),(.70,1.33,.20,-90,80,.0018,12),(1.36,1.55,.40,-60,200,.0020,13),(.56,1.60,.50,-160,120,.0022,14),
         (.955,1.165,.13,235,325,.0018,9),(1.20,1.42,.33,362,475,.0020,10),(.60,1.45,.35,330,455,.0017,15)):run(*a)
DROP=run(.7405,1.152,.128,fr(2.35),fr(3.55),.0044,21,last=True)
idx=np.arange(nu*nz).reshape(nz,nu);F_=np.stack([idx[:-1,:-1],idx[1:,:-1],idx[1:,1:],idx[:-1,1:]],-1).reshape(-1,4)
near=((np.minimum(SD,SR)<.012).ravel())[F_].any(1);F_=F_[near]
def mat_sheet():
    m,t,N,L=_mat('划开');
    def ma(op,a,b=None,c=None):
        n=N('ShaderNodeMath');n.operation=op
        for i,q in enumerate((a,b,c)):
            if q is None:continue
            if isinstance(q,(int,float)):n.inputs[i].default_value=q
            else:L(q,n.inputs[i])
        return n.outputs[0]
    def ga(n):a=N('ShaderNodeAttribute');a.attribute_name=n;return a.outputs['Fac']
    def ss(x,a,b):r=N('ShaderNodeMapRange');r.interpolation_type='SMOOTHSTEP';L(x,r.inputs['Value']);r.inputs['From Min'].default_value=a;r.inputs['From Max'].default_value=b;return r.outputs['Result']
    ge=N('ShaderNodeNewGeometry')
    def no(sc,de=2):n=N('ShaderNodeTexNoise');n.inputs['Scale'].default_value=sc;n.inputs['Detail'].default_value=de;L(ge.outputs['Position'],n.inputs['Vector']);return ma('SUBTRACT',n.outputs[0],.5)
    fv=N('ShaderNodeValue');fv.name='帧';hv=N('ShaderNodeValue');hv.name='蒙回'
    n1,n2=no(170,3),no(900,2);wob=ma('ADD',ma('MULTIPLY',n1,.0035),ma('MULTIPLY',n2,.0012))
    a=ss(ma('ADD',ga('sd'),wob),.0006,-.0006)
    ridge=ma('MULTIPLY',ss(ma('ADD',ma('SINE',ma('MULTIPLY',ga('lane'),1500)),ma('MULTIPLY',n1,7)),1.6,3.0),.30)
    fresh=ma('MULTIPLY',a,ma('SUBTRACT',1,ridge))
    drops=ma('ADD',ma('MULTIPLY',n2,1.5),ma('MULTIPLY',n1,.7));back=ss(ma('ADD',hv.outputs[0],ma('MULTIPLY',drops,.55)),.12,.88);A=ma('MULTIPLY',fresh,ma('SUBTRACT',1,ma('MULTIPLY',back,.96)))
    age=ma('SUBTRACT',fv.outputs[0],ga('born'));ra=ma('MULTIPLY',ss(ma('ADD',ga('sr'),ma('MULTIPLY',wob,.6)),.0004,-.0004),ma('GREATER_THAN',age,0));R_=ma('MULTIPLY',ra,ma('SUBTRACT',1,ma('MULTIPLY',ss(ma('ADD',age,ma('MULTIPLY',drops,200)),130,420),.9)))
    g=N('ShaderNodeBsdfPrincipled');I=g.inputs;I['Metallic'].default_value=1;I['Roughness'].default_value=.012;I['Base Color'].default_value=(.66,.70,.72,1)
    tr=N('ShaderNodeBsdfTransparent');mx=N('ShaderNodeMixShader');o=N('ShaderNodeOutputMaterial');L(ma('MAXIMUM',A,R_),mx.inputs[0]);L(tr.outputs[0],mx.inputs[1]);L(g.outputs[0],mx.inputs[2]);L(mx.outputs[0],o.inputs[0])
    skey(fv.outputs[0],[(0,0),(N_+1,N_+1)]);interp(t);skey(hv.outputs[0],[(1,.02),(C1,.05),(C2,.24),(fr(13),.60),(N_,.79)]);return m
_mesh('划痕',np.stack([6.73-U.ravel(),np.full(U.size,Y),Z.ravel()],1),F_,mat_sheet(),attrs={'sd':SD.ravel(),'lane':LANE.ravel(),'sr':SR.ravel(),'born':BORN.ravel()})

rs=np.random.RandomState(4);J=np.argwhere((SD>.0004)&(SD<.0022));J=J[rs.choice(len(J),700,replace=False)];lowb=J[:,0];pu=U[J[:,0],J[:,1]];pz=Z[J[:,0],J[:,1]];R1=.0005+.0011*rs.rand(len(J))**3
q=2600;fu,fz=rs.uniform(.03,1.73,q),1.03+1.03*rs.rand(q)**1.3;R2=.0004+.0019*rs.rand(q)**7;iu=np.clip(((fu-u0)/(u1-u0)*(nu-1)).astype(int),0,nu-1);iz=np.clip(((fz-z0)/(z1-z0)*(nz-1)).astype(int),0,nz-1);ok=((np.minimum(SD,SR)[iz,iu]>.004)|(fu<u0)|(fu>u1)|(fz>z1))
fu,fz,R2=fu[ok],fz[ok],R2[ok];pp=np.concatenate([np.stack([6.73-pu,np.full(len(pu),MIRROR_Y+.0002),pz],1),np.stack([6.73-fu,np.full(len(fu),MIRROR_Y+.0002),fz],1)]);v,f=_domes(pp,np.tile([0,1.,0],(len(pp),1)),np.concatenate([R1,R2]),seed=6);_mesh('雾珠',v,f,W_)

HERE=os.path.dirname(os.path.abspath(__file__))
def img(n,data=False):
    q=D.images.load(os.path.join(HERE,n));q.colorspace_settings.name='Non-Color' if data else 'sRGB';return q
def scan_marble(rot=(0,0,.7)):
    """render script"""
    m,t,N,L=_mat('台面石');b=N('ShaderNodeBsdfPrincipled');o=N('ShaderNodeOutputMaterial');L(b.outputs[0],o.inputs[0]);ge=N('ShaderNodeNewGeometry');mp=N('ShaderNodeMapping');mp.inputs['Scale'].default_value=(1.55,1.55,1.55);mp.inputs['Rotation'].default_value=rot;L(ge.outputs['Position'],mp.inputs[0])
    c=N('ShaderNodeTexImage');c.image=img('marble012_color.jpg');L(mp.outputs[0],c.inputs[0]);ro=N('ShaderNodeTexImage');ro.image=img('marble012_rough.jpg',True);L(mp.outputs[0],ro.inputs[0])
    def no(sc,de):n=N('ShaderNodeTexNoise');n.inputs['Scale'].default_value=sc;n.inputs['Detail'].default_value=de;L(ge.outputs['Position'],n.inputs['Vector']);return n.outputs[0]
    def rg(x,a,b_,c0,d):r=N('ShaderNodeMapRange');r.interpolation_type='SMOOTHSTEP';L(x,r.inputs[0]);[setattr(r.inputs[i+1],'default_value',v) for i,v in enumerate((a,b_,c0,d))];return r.outputs[0]
    n1=no(13,4);wet=rg(n1,.555,.575,0,1);film=rg(no(60,5),.35,.7,.16,.42);mr=N('ShaderNodeMix');L(wet,mr.inputs[0]);L(film,mr.inputs[2]);mr.inputs[3].default_value=.02;L(mr.outputs[0],b.inputs['Roughness'])
    dk=N('ShaderNodeMix');dk.data_type='RGBA';dk.blend_type='MULTIPLY';dk.inputs[0].default_value=1;L(c.outputs[0],dk.inputs[6]);cr=N('ShaderNodeMix');cr.data_type='RGBA';L(wet,cr.inputs[0]);cr.inputs[6].default_value=(.60,.60,.60,1);cr.inputs[7].default_value=(.42,.42,.43,1);L(cr.outputs[2],dk.inputs[7]);L(dk.outputs[2],b.inputs['Base Color'])
    u=N('ShaderNodeBump');u.inputs['Distance'].default_value=.0016;u.inputs['Strength'].default_value=.55;L(rg(n1,.548,.60,0,1),u.inputs['Height']);u2=N('ShaderNodeBump');u2.inputs['Distance'].default_value=.0002;u2.inputs['Strength'].default_value=.3;L(no(420,3),u2.inputs['Height']);L(u.outputs[0],u2.inputs['Normal']);L(u2.outputs[0],b.inputs['Normal']);return m
for n,a in(('台面',(0,0,.7)),('台面挡水',(math.pi/2,0,0))):q=O(n);q.data.materials.clear();q.data.materials.append(scan_marble(a))
for n in('手表','表带1','表带2','表盘','香皂','皂碟'):hide(n)
def towel(cx,cy,wx,wy,ang,seed,h=.022):
    """render script"""
    n=150;xs=np.linspace(-1,1,n);A,B=np.meshgrid(xs,xs);q=np.zeros((n,n));r_=rnd(seed)
    for i in range(7):
        a=r_.uniform(0,3.14);p=A*math.cos(a)+B*math.sin(a);w_=np.array([[noise.noise((A[j,k_]*1.3+seed,B[j,k_]*1.3,i*2.)) for k_ in range(0,n,10)] for j in range(0,n,10)]);w_=np.kron(w_,np.ones((10,10)))[:n,:n]
        for _ in range(9):w_=(np.roll(w_,3,0)+np.roll(w_,-3,0)+np.roll(w_,3,1)+np.roll(w_,-3,1)+w_)/5
        q+=np.exp(-((p-r_.uniform(-.7,.7)+w_*.55)/.13)**2)*r_.uniform(.45,1.)
    e=np.clip((1-np.maximum(abs(A),abs(B)))*5,0,1);z=.006+h*q*(.25+.75*e);X=cx+(A*math.cos(ang)*wx-B*math.sin(ang)*wy)*(1-.12*q);Y_=cy+(A*math.sin(ang)*wx+B*math.cos(ang)*wy)*(1-.12*q);z=np.where(np.maximum(abs(A),abs(B))>.985,0.,z)
    i=np.arange(n*n).reshape(n,n);F=np.stack([i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]],-1).reshape(-1,4);m,t,N,L=_mat('湿毛巾');b=N('ShaderNodeBsdfPrincipled');o=N('ShaderNodeOutputMaterial');L(b.outputs[0],o.inputs[0]);b.inputs['Base Color'].default_value=(.50,.47,.42,1);b.inputs['Roughness'].default_value=.9;b.inputs['Sheen Weight'].default_value=.4
    uv=N('ShaderNodeAttribute');uv.attribute_name='st';im=N('ShaderNodeTexImage');im.image=img('terry_cloth_Displacement.jpg',True);L(uv.outputs['Vector'],im.inputs[0]);bu=N('ShaderNodeBump');bu.inputs['Distance'].default_value=.0016;L(im.outputs[0],bu.inputs['Height']);L(bu.outputs[0],b.inputs['Normal'])
    k_=N('ShaderNodeMix');k_.data_type='RGBA';L(im.outputs[0],k_.inputs[0]);k_.inputs[6].default_value=(.24,.22,.19,1);k_.inputs[7].default_value=(.66,.63,.57,1);L(k_.outputs[2],b.inputs['Base Color'])
    o=_mesh('湿毛巾',np.stack([X,Y_,.8602+z],-1).reshape(-1,3),F,m);a=o.data.attributes.new('st','FLOAT_VECTOR','POINT');a.data.foreach_set('vector',np.stack([A*wx*2.2,B*wy*2.2,A*0],-1).astype(np.float32).ravel());bpy.context.view_layer.update();_pile('毛圈',o,26000,seed,(.56,.53,.47),up=True,length=.0030,rad=.00026);return o
towel(5.800,.545,.115,.085,.5,5);towel(6.115,.200,.10,.07,-.3,8,.026)
def lathe(name,P_,mat,at,rot=(0,0,0),n=64):
    Q=[(r_*math.cos(2*math.pi*j/n),r_*math.sin(2*math.pi*j/n),z) for r_,z in P_ for j in range(n)];F=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(len(P_)-1) for j in range(n)];o=_mesh(name,Q,F,mat);o['a']=1.0;o.location=at;o.rotation_euler=rot;return o
gold=mat_solid('口红金',(.78,.52,.22),.18,metal=1);blk=mat_solid('口红黑',(.012,.010,.012),.16,coat=.6);red=mat_solid('口红膏',(.36,.012,.022),.42,sss=.15)
def lipstick(x,y,a):
    r_=(math.pi/2,0,a);z=.8606+.0092;d=V((math.sin(a),-math.cos(a),0))
    lathe('口红座',[(0,0),(.0086,0),(.0092,.0006),(.0092,.030),(.0088,.0306),(.0076,.0306)],blk,(x,y,z),r_);lathe('口红管',[(.0076,.029),(.0076,.044),(.0072,.0446),(.0060,.0446)],gold,(x,y,z),r_)
    n=48;Q=[];K=[(.0058,.043),(.0058,.056),(.0056,.060),(.0048,.0635),(.0030,.0655),(.0001,.0662)]
    for r0,h in K:
        for j in range(n):b=2*math.pi*j/n;px,py=r0*math.cos(b),r0*math.sin(b);Q.append((px,py,h-max(0,(h-.054))*.55*(px/.0058+1)*.5))
    o=_mesh('口红膏',Q,[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(len(K)-1) for j in range(n)],red);o['a']=1.0;o.location=(x,y,z);o.rotation_euler=r_
lipstick(6.030,.268,math.radians(118));lathe('口红盖',[(0,.034),(.0088,.034),(.0095,.0332),(.0095,.0006),(.0090,0),(.0080,0),(.0080,.031),(0,.031)],blk,(5.918,.352,.8606+.0095),(math.pi/2,0,.9))
sc=mat_solid('发圈绒',(.085,.012,.022),.85);sc.node_tree.nodes['Principled BSDF'].inputs['Sheen Weight'].default_value=.25
for q in(_band((5.985,.345,.8606),.021,sc,3),_band((5.935,.265,.8606),.019,D.materials['发圈'],7,False),_swab((5.935,.310,.8606),.4,True,2),_swab((6.045,.520,.8606),1.9,False,4),_cap((5.870,.350,.8606),.0085,.010,D.materials['白塑料'],0,True)):q['a']=1.0
_pin((6.018,.500,.8606),.9,2);_pin((5.930,.485,.8606),2.2,3)
for i,(x,y,l,c) in enumerate(((5.94,.33,.16,'dark'),(6.03,.47,.12,'dark'),(5.90,.50,.14,'brown'))):_hair('%d'%i,[(a,b,.8609+.0006*abs(math.sin(j*.5))) for j,(a,b) in enumerate(_strand(x,y,l,i+3))],HAIR[c],.00004)
def shift(names,d):
    for n in names:
        q=O(n)
        if not(q.parent and q.parent.name in names):q.location=q.location+V(d)
shift([o.name for o in D.objects if o.name.startswith(('漱口杯','牙刷'))],(.415,-.235,0))
shift([n for n in('小瓶.009','小瓶盖.009','泵嘴.002','小瓶.010','小瓶盖.010') if n in D.objects],(-.235,-.06,0))
r=np.random.RandomState(12);n=900;p=np.stack([r.uniform(5.66,6.06,n),r.uniform(.1,.6,n),np.full(n,.8602)],1);v,f=_domes(p,np.tile([0,0,1.],(n,1)),.0003+.0016*r.rand(n)**8,H=.4,seed=12);_mesh('台面水珠',v,f,W_)
tub_water(rings=[(5.0,2.55,60,1),(5.4,2.5,300,1)]);hide('浴室_蒸汽')

KEY=area((5.05,.95,1.32),(5.95,.40,.87),6.5,.42,(.70,.85,1),'雪光_侧');KEY.data.shape='RECTANGLE';KEY.data.size_y=.60;KEY.visible_volume_scatter=False
no_=D.collections.new('不照雾');no_.objects.link(O('大镜子'));KEY.light_linking.receiver_collection=no_;no_.collection_objects[0].light_linking.link_state='EXCLUDE'
LK.lowkey(key=['雪光_侧','雾光','窗_主光','浴_壁灯'],fill=.10);O('窗_主光').data.energy*=.55
LK.haze(.010,box=((3.5,.09,.05),(7.0,2.95,2.85)))
DAY=[o for o in S.objects if o.type=='LIGHT']

c=corner(at=(40,0,0),lamp=.36,key=.24,screen='BP_idle_156');prop(c.phone,'lcd',[(1,1.5),(fr(8.1),1.5),(fr(8.1)+9,.55),(N_,.55)],'LINEAR')
gk=next(o for o in c.objects if o.name.startswith('blackphone_键盘_call'));bpy.context.view_layer.update()
def on_key(nx=84,ny=50,hx=.0036,hy=.0020):
    """render script"""
    dg=bpy.context.evaluated_depsgraph_get();e=gk.evaluated_get(dg);me=e.to_mesh();M=c.phone.matrix_world.inverted()@gk.matrix_world;tr=BVHTree.FromPolygons([M@v.co for v in me.vertices],[tuple(p.vertices) for p in me.polygons]);e.to_mesh_clear();vs=[];st=[];hit={}
    for j in range(ny):
        for i in range(nx):
            x,y=(2*i/(nx-1)-1)*hx,(2*j/(ny-1)-1)*hy;h=tr.ray_cast(V((-.0103+x,.0016+y,.03)),V((0,0,-1)))
            if h[0] and h[0].z>.0105:hit[(i,j)]=len(vs);vs.append(tuple(h[0]+V((0,0,.000014))));st.append((x*1000,y*1000,0))
    F=[(hit[i,j],hit[i+1,j],hit[i+1,j+1],hit[i,j+1]) for j in range(ny-1) for i in range(nx-1) if all(k_ in hit for k_ in((i,j),(i+1,j),(i+1,j+1),(i,j+1)))]
    m,t,N,L=_mat('指印')
    def ma(op,a,b=None,q=None):
        n=N('ShaderNodeMath');n.operation=op
        for i,x in enumerate((a,b,q)):
            if x is None:continue
            if isinstance(x,(int,float)):n.inputs[i].default_value=x
            else:L(x,n.inputs[i])
        return n.outputs[0]
    at=N('ShaderNodeAttribute');at.attribute_name='st';sp=N('ShaderNodeSeparateXYZ');L(at.outputs['Vector'],sp.inputs[0]);no=N('ShaderNodeTexNoise');no.inputs['Scale'].default_value=.75;no.inputs['Detail'].default_value=1;L(at.outputs['Vector'],no.inputs['Vector']);fi=N('ShaderNodeTexNoise');fi.inputs['Scale'].default_value=7;fi.inputs['Detail'].default_value=3;L(at.outputs['Vector'],fi.inputs['Vector'])
    x=ma('SUBTRACT',sp.outputs[0],.35);y=ma('ADD',sp.outputs[1],.9);r_=ma('SQRT',ma('ADD',ma('MULTIPLY',ma('MULTIPLY',x,x),.75),ma('MULTIPLY',y,y)));ridge=ma('SINE',ma('MULTIPLY',ma('ADD',r_,ma('MULTIPLY',no.outputs[0],1.1)),2*math.pi/.40));ri=N('ShaderNodeMapRange');L(ma('ADD',ridge,ma('MULTIPLY',ma('SUBTRACT',fi.outputs[0],.5),3.4)),ri.inputs[0]);ri.inputs[1].default_value=-.75;ri.inputs[2].default_value=.95;bl=N('ShaderNodeTexNoise');bl.inputs['Scale'].default_value=.95;bl.inputs['Detail'].default_value=4;bl.inputs['Distortion'].default_value=.8;L(at.outputs['Vector'],bl.inputs['Vector']);pa=N('ShaderNodeMapRange');pa.interpolation_type='SMOOTHSTEP';L(bl.outputs[0],pa.inputs[0]);pa.inputs[1].default_value=.36;pa.inputs[2].default_value=.60;pa.inputs[3].default_value=.12
    el=ma('SQRT',ma('ADD',ma('POWER',ma('ABSOLUTE',ma('DIVIDE',sp.outputs[0],3.15)),2.),ma('POWER',ma('ABSOLUTE',ma('DIVIDE',sp.outputs[1],1.85)),2.)));dr=_attr(N,'dry');ed=N('ShaderNodeMapRange');L(ma('SUBTRACT',ma('MULTIPLY',dr,1.12),ma('ADD',el,ma('MULTIPLY',ma('SUBTRACT',fi.outputs[0],.5),.45))),ed.inputs[0]);ed.inputs[1].default_value=-.02;ed.inputs[2].default_value=.10
    al=ma('MULTIPLY',ma('MULTIPLY',ma('MULTIPLY',ma('MULTIPLY_ADD',ri.outputs[0],.58,.20),pa.outputs[0]),ed.outputs[0]),ma('MINIMUM',ma('MULTIPLY',dr,4),.52));b=N('ShaderNodeBsdfPrincipled');b.inputs['Base Color'].default_value=(.16,.24,.17,1);b.inputs['Roughness'].default_value=.34;b.inputs['Specular IOR Level'].default_value=.8;tr_=N('ShaderNodeBsdfTransparent');mx=N('ShaderNodeMixShader');o=N('ShaderNodeOutputMaterial');L(al,mx.inputs[0]);L(tr_.outputs[0],mx.inputs[1]);L(b.outputs[0],mx.inputs[2]);L(mx.outputs[0],o.inputs[0])
    o=_mesh('指印',vs,F,m);a=o.data.attributes.new('st','FLOAT_VECTOR','POINT');a.data.foreach_set('vector',np.array(st,np.float32).ravel());o.parent=c.phone;return o
pr=on_key();prop(pr,'dry',[(1,1),(fr(8.8),1),(fr(9.6),.82),(fr(10.3),.45),(fr(10.9),.08),(fr(11.1),0)]);print('指印面',len(pr.data.polygons))

fc=D.curves.new('一根绒','CURVE');fc.dimensions='3D';fc.bevel_depth=.000024;fc.bevel_resolution=2;q=fc.splines.new('NURBS');q.points.add(8);q.use_endpoint_u=True
for i,p in enumerate(q.points):u=i/8;p.co=(.0034*(u-.5),.0011*math.sin(u*4.2),.0008*math.cos(u*5.),1)
fc.materials.append(D.materials['绒毛']);fb=link(D.objects.new('一根绒',fc))
for f in range(C1-1,C2+2):
    t=(f-C1)/(C2-C1);h=.0035+.034*max(0,1-t)**1.25;a=f/FPS;fb.location=c.key+V((.0045*math.sin(a*1.05+.6)*(1-.6*t),.004*math.cos(a*.8)*(1-.5*t),h));fb.rotation_euler=(.5*math.sin(a*.9),.45*math.sin(a*1.2+1),a*.55);fb.keyframe_insert('location',frame=f);fb.keyframe_insert('rotation_euler',frame=f)
interp(fb)

def step(idb,path,day,night):
    for f,v in((0,day),(C1-.5,night),(C2-.5,day)):setattr(idb,path,v);idb.keyframe_insert(path,frame=f)
    for q in fcurves(idb.id_data):
        if q.data_path.endswith(path):
            for k_ in q.keyframe_points:k_.interpolation='CONSTANT'
bg=S.world.node_tree.nodes['日'].inputs['Strength'];step(bg,'default_value',bg.default_value,0.)
for o in DAY:step(o.data,'energy',o.data.energy,0.)
for o in c.objects:
    if o.type=='LIGHT':step(o.data,'energy',0.,o.data.energy)

def k(t,at,to,mm,fo=None,fs=8):return dict(f=max(1,min(N_,fr(t))),at=tuple(at),to=tuple(to),mm=mm,focus=tuple(fo) if fo else None,fstop=fs)
p=c.pt;SCR,KY=c.screen,c.key
one=[k(0,(5.52,.90,1.40),(5.785,.07,1.255),42,fs=6),k(1.4,(5.66,.81,1.40),(5.830,.07,1.250),46,fs=6),k(2.5,(5.86,.70,1.33),(5.935,.075,1.150),54,(5.985,.075,1.16),7),k(3.4,(5.965,.68,1.21),(5.972,.09,1.010),58,(5.985,.08,1.04),8),k(3.75,(5.985,.68,1.16),(5.976,.17,.925),58,(5.985,.12,.98),9),k(4.1,(6.000,.68,1.10),(5.980,.33,.835),58,(5.985,.34,.87),11)]
two=[k(4.07,p(-.128,.262,.186),p(-.004,-.012,.030),85,SCR,14),k(4.55,p(-.122,.254,.158),p(-.004,-.006,.006),85,SCR,14),k(6.6,p(-.078,.215,.128),p(-.001,-.004,.006),92,SCR,16),k(8.4,p(-.022,.146,.096),p(-.0010,-.0080,.0085),100,KY,20),k(9.6,p(-.006,.108,.080),p(-.0022,-.0088,.0085),100,KY,22),k(11.0,p(.006,.094,.072),p(-.0024,-.0088,.0085),100,KY,22)]
three=[k(10.968,(5.850,.80,1.325),(5.850,.07,1.262),46,fs=6),k(12.6,(5.780,.86,1.350),(5.825,.07,1.262),46,fs=6),k(15,(5.655,.96,1.385),(5.800,.07,1.262),44,fs=6)]
cam=camera(one,hand=.22,seed=4)
for ks,f0,f1,hd in((two,C1,C2,.10),(three,C2,N_+2,.22)):
    q=camera(ks,hand=hd,seed=6)
    for A,B in((cam,q),(cam.data,q.data)):
        src={(x.data_path,x.array_index):x for x in fcurves(B)}
        for x in fcurves(A):
            y=src[(x.data_path,x.array_index)]
            for kp in x.keyframe_points:
                if f0<=round(kp.co.x)<f1:kp.co.y=y.evaluate(round(kp.co.x))
            x.update()
    d=q.data;D.objects.remove(q);D.cameras.remove(d)
for A in(cam,cam.data):
    for x in fcurves(A):
        for C in(C1,C2):
            x.keyframe_points.insert(C-.5,x.evaluate(C)).interpolation='LINEAR'
            for kp in x.keyframe_points:
                if abs(kp.co.x-(C-1))<.01:kp.interpolation='CONSTANT'
        x.update()
S.camera=cam
T.speak('维多利亚','要是我按晚了，你就回不来了',start=C1+6,dur=84)
T.speak('他','你等到了',start=fr(11.3),dur=48)
T.finish(cam)
