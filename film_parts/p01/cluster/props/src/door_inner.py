"""render script"""
import bpy,sys,os,json,math,random
import numpy as np
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE)
from nodekit import T,image,obj
bpy.ops.wm.read_factory_settings(use_empty=True)
OR=np.array([.7,1.14,.83]);J=json.load(open(HERE+'/door_inner_meas.json'));TX=HERE+'/door_inner_tex/';R=random.Random(1403);N_=np.random.default_rng(1403)
C=bpy.data.collections.new('door_inner');bpy.context.scene.collection.children.link(C);root=bpy.data.objects.new('door_inner',None);root.empty_display_size=.03;C.objects.link(root)
IM={n:image(TX+n+'.jpg',n) for n in('leather014_h','dust014_a','scratch003_a','finger009_a','lint013_a','trim_crack')};IM['trim']=image(TX+'trim_diff.jpg','trim_diff',True)
def O_(name,V,F,m,loc=None,**k):
    V=np.asarray(V,float);L=OR if loc is None else np.asarray(loc,float);return obj(name,V-L,F,m,root,C,loc=tuple(L-OR),**k)
def grid(n,m,wrap=False,flip=False):
    F=[]
    for i in range(n-1):
        for j in range(m if wrap else m-1):
            q=(i*m+j,i*m+(j+1)%m,(i+1)*m+(j+1)%m,(i+1)*m+j);F.append(q[::-1] if flip else q)
    return F
sm=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1))

def grime(t,p):
    d=t.tex(IM['dust014_a'],p,3.1);s=t.tex(IM['scratch003_a'],p,4.3);f=t.tex(IM['finger009_a'],p,6.);return d,s,f
def m_vinyl():
    t=T('人造革');p=t.obj();a=t.sep(t.attr('seam',True));y,sd,polish=a[0],a[1],a[2];d,s,f=grime(t,p);h=t.tex(IM['leather014_h'],p,5.4);h2=t.tex(IM['leather014_h'],p,13.)
    n=t.noise(p,7.,6.,.6);ad=t.m_('ABSOLUTE',sd)

    st=t.n('ShaderNodeCombineXYZ',{0:t.mul(y,182.),1:t.mul(sd,26.),2:0.});pk=t.noise(st,1.,2.,.5,.3);pk=t.mul(pk,t.r(ad,.0025,.017,1.,0.));wr=t.noise(t.n('ShaderNodeCombineXYZ',{0:t.mul(y,46.),1:t.mul(sd,17.),2:3.}),1.,3.,.5,.6);wr=t.mul(wr,t.r(ad,.004,.045,1.,.12))
    cr=t.t.nodes.new('ShaderNodeTexVoronoi');cr.feature='DISTANCE_TO_EDGE';cr.inputs['Scale'].default_value=170.;t.set(cr.inputs['Vector'],t.v('ADD',t.v('MULTIPLY',p,(1,.55,1.)),t.v('SCALE',t.n('ShaderNodeTexNoise',{'Vector':p,'Scale':60.},out=1),scale=.006)));crk=t.mul(t.r(cr.outputs[0],.035,.0),t.mul(t.r(n,.50,.68),t.r(ad,.05,.0,.25,1.)))
    du=t.mul(t.up(.1,.8),t.r(d,.15,.75));gut=t.r(ad,.0024,.0004)
    col=t.mix(t.r(n,.35,.7),(.0155,.0142,.0135),(.026,.0235,.0215));col=t.mix(t.mul(s,.22),col,(.12,.11,.10));col=t.mix(t.mul(crk,.7),col,(.085,.066,.05));col=t.mix(t.mul(du,.30),col,(.21,.19,.165));col=t.mix(t.mul(gut,t.r(n,.3,.6,.35,.85)),col,(.105,.092,.076))
    ro=t.add(t.r(n,.3,.7,.40,.55),t.mul(du,.25));ro=t.sub(ro,t.mul(polish,.17));ro=t.sub(ro,t.mul(t.mul(f,t.r(t.noise(p,14.,2.),.46,.6)),.13))
    hh=t.add(t.mul(h,t.sub(1.,t.mul(polish,.45))),t.mul(h2,.35));nb=t.bump(hh,.55,.0011);nb=t.bump(t.add(t.mul(pk,1.),t.mul(wr,1.1)),.75,.0016,nb);nb=t.bump(t.sub(0.,crk),.6,.0003,nb)
    return t.out(t.bsdf(Base_Color=col,Roughness=t.mx(ro,.2),Specular_IOR_Level=.42,Normal=nb))
def m_wood():
    t=T('木纹条');uv=t.n('ShaderNodeUVMap',uv_map='UV');c=t.tex(IM['trim'],uv,box=False,ext='EXTEND');k=t.sep(t.tex(IM['trim_crack'],uv,box=False,ext='EXTEND'));p=t.obj();d,s,f=grime(t,p);n=t.noise(p,8.,4.);du=t.mul(t.r(d,.3,.8),.16)
    col=t.mix(du,c,(.24,.21,.18));bare=t.mx(k[2],k[0]);ro=t.add(t.add(.10,t.mul(f,.16)),t.add(t.mul(d,.12),t.mul(s,.22)));ro=t.mx(ro,t.mul(bare,.75));h=t.sub(t.mul(k[1],.35),t.add(k[0],t.mul(k[2],.5)))
    wav=t.noise(t.v('MULTIPLY',p,(1,.35,1)),55.,3.);nb=t.bump(h,.9,.0007);cn=t.bump(t.add(t.mul(h,1.),t.mul(wav,.10)),.8,.0006)
    return t.out(t.bsdf(Base_Color=col,Roughness=t.add(.32,t.mul(bare,.4)),Specular_IOR_Level=.35,Normal=nb,Coat_Weight=t.sub(1.,bare),Coat_Roughness=ro,Coat_IOR=1.5,Coat_Normal=cn))
def m_chrome(name='镀铬',wear=1.,base=(.60,.605,.61),ro0=.07):
    t=T(name);p=t.obj();d,s,f=grime(t,p);n=t.noise(p,30.,5.,.6);pit=t.t.nodes.new('ShaderNodeTexVoronoi');pit.inputs['Scale'].default_value=750.;t.set(pit.inputs['Vector'],p);pits=t.mul(t.r(pit.outputs[0],.17,.09),t.r(t.noise(p,46.,3.),.56,.68))
    gm=t.t.nodes.new('ShaderNodeNewGeometry');cav=t.r(gm.outputs['Pointiness'],.485,.44);grim=t.mul(t.mx(cav,t.mul(pits,.9)),wear);sm_=t.mul(f,t.r(n,.42,.6));du=t.mul(t.up(.4,.95),t.r(d,.2,.8))
    col=t.mix(t.mul(grim,.75),base,(.055,.045,.034));col=t.mix(t.mul(du,.22*wear),col,(.22,.20,.17));ro=t.add(ro0,t.add(t.mul(sm_,.20*wear),t.add(t.mul(s,.25*wear),t.mul(grim,.4))));ro=t.add(ro,t.mul(du,.16))
    met=t.sub(1.,t.mul(grim,.55));sc=t.noise(t.v('MULTIPLY',p,(1.,1.,14.)),160.,2.);nb=t.bump(t.sub(t.mul(t.noise(p,26.,2.),.8),t.add(t.mul(s,.35),pits)),.22,.0006)
    return t.out(t.bsdf(Base_Color=col,Metallic=met,Roughness=ro,Normal=nb))
def m_plastic(name,base=(.016,.0155,.015),ro0=.42,gl=0.,dust=.35):
    t=T(name);p=t.obj();d,s,f=grime(t,p);n=t.noise(p,9.,5.,.6);v=t.t.nodes.new('ShaderNodeTexVoronoi');v.inputs['Scale'].default_value=1250.;t.set(v.inputs['Vector'],p);gm=t.t.nodes.new('ShaderNodeNewGeometry');cav=t.r(gm.outputs['Pointiness'],.49,.43);du=t.add(t.mul(t.up(.2,.95),t.mul(t.r(d,.1,.75),dust)),t.mul(cav,dust*1.2),cl=True)
    col=t.mix(t.r(n,.3,.7),base,tuple(q*1.5 for q in base));col=t.mix(t.mul(s,.30),col,(.16,.155,.145));col=t.mix(du,col,(.22,.20,.17));wear=t.r(gm.outputs['Pointiness'],.53,.60);ro=t.add(t.add(ro0,t.mul(s,.16)),t.add(t.mul(du,.4),t.mul(f,.17 if gl else -.10)));ro=t.sub(ro,t.mul(wear,.12))
    h=t.sub(t.mul(v.outputs[0],0. if gl else .25),t.mul(s,.3));return t.out(t.bsdf(Base_Color=col,Roughness=t.mx(ro,.05),Specular_IOR_Level=.45,Normal=t.bump(h,.45,.0005)))
def m_thread():
    t=T('缝线');p=t.obj();h=t.t.nodes.new('ShaderNodeTexWave');h.inputs['Scale'].default_value=420.;h.bands_direction='DIAGONAL';t.set(h.inputs['Vector'],p);n=t.noise(p,40.,3.);return t.out(t.bsdf(Base_Color=t.mix(t.r(n,.35,.65),(.115,.105,.092),(.058,.052,.046)),Roughness=.72,Sheen_Weight=.4,Normal=t.bump(h.outputs[1],.7,.0002)))
def m_rubber():
    t=T('密封胶条');p=t.obj();d,s,f=grime(t,p);n=t.noise(p,16.,6.,.65);salt=t.mul(t.r(n,.47,.62),t.r(t.noise(p,120.,3.),.35,.6));col=t.mix(t.mul(salt,.6),(.0125,.012,.0118),(.30,.29,.27));col=t.mix(t.mul(t.up(.3,.95),t.mul(t.r(d,.1,.7),.42)),col,(.17,.15,.125));wet=t.r(t.noise(p,21.,4.),.54,.60)
    return t.out(t.bsdf(Base_Color=t.mix(t.mul(wet,.6),col,(.008,.008,.008)),Roughness=t.r(wet,0.,1.,.72,.09),Normal=t.bump(t.add(t.noise(p,500.,3.),t.mul(n,.8)),.4,.0006)))
def m_simple(name,**k):t=T(name);return t.out(t.bsdf(**k))
def m_dirt():t=T('灰渣');p=t.obj();return t.out(t.bsdf(Base_Color=t.mix(t.r(t.noise(p,260.,2.),.4,.6),(.10,.082,.062),(.46,.44,.41)),Roughness=.85))
def m_ice():t=T('冰碴');p=t.obj();return t.out(t.bsdf(Base_Color=(.86,.90,.95),Roughness=t.r(t.noise(p,300.,3.),.3,.7,.12,.5),Transmission_Weight=.6,IOR=1.31,Subsurface_Weight=.25,Subsurface_Scale=.002,Normal=t.bump(t.noise(p,700.,4.),.8,.0005)))
VIN,WOOD,CHR,SAT=m_vinyl(),m_wood(),m_chrome(),m_chrome('缎面铬',.8,(.50,.50,.50),.26);PLA,PIA,THR,RUB=m_plastic('黑塑料'),m_plastic('钢琴黑',(.0045,.0045,.005),.075,1.,.20),m_thread(),m_rubber();DIRT,ICE=m_dirt(),m_ice();WAT=m_simple('雪水',Base_Color=(1.,1.,1.),Roughness=0.,Transmission_Weight=1.,IOR=1.333);INK=m_simple('按钮白字',Base_Color=(.55,.55,.52),Roughness=.5,Emission_Color=(.75,.85,1.),Emission_Strength=.015);RED=m_simple('红圈',Base_Color=(.42,.015,.010),Roughness=.35);BLK=m_simple('孔里黑',Base_Color=(.004,.004,.004),Roughness=.9);CONE=m_plastic('纸盆',(.010,.010,.010),.7)

pad=np.array([[p for p in r[1:]] for r in J['pad']]);py=np.array([r[0] for r in J['pad']]);pad=pad.copy();SEAMZ=pad[:,16,1].copy();pad[:,16]=(pad[:,15]*.5+pad[:,17]*.5)
for _ in range(2):pad[:,1:-1]=.25*pad[:,:-2]+.5*pad[:,1:-1]+.25*pad[:,2:]
def interp_y(y):
    i=np.clip(np.searchsorted(py,y)-1,0,len(py)-2);f=((y-py[i])/(py[i+1]-py[i]));return pad[i]*(1-f)[:,None,None]+pad[i+1]*f[:,None,None],SEAMZ[i]*(1-f)+SEAMZ[i+1]*f
def cat(Q,u):
    n=Q.shape[1];i=np.clip(np.floor(u).astype(int),0,n-2);f=(u-i)[None,:,None];a,b,c,d=Q[:,np.maximum(i-1,0)],Q[:,i],Q[:,i+1],Q[:,np.minimum(i+2,n-1)];return b+.5*f*(c-a+f*(2*a-5*b+4*c-d+f*(3*(b-c)+d-a)))
HC=np.array([1.3990,1.0150]);HH=np.array([.0655,.0195]);HR=.0185
def sdf(y,z,h=HH,r=HR,c=HC):qy=np.abs(y-c[0])-h[0]+r;qz=np.abs(z-c[1])-h[1]+r;return np.hypot(np.maximum(qy,0),np.maximum(qz,0))+np.minimum(np.maximum(qy,qz),0)-r
def nzf(y,z,s,seed=0):
    r=np.random.default_rng(seed);o=0
    for k in range(7):a=r.random()*6.28;w=r.uniform(.6,1.5)*s;o=o+np.sin(w*(y*math.cos(a)+z*math.sin(a))+r.random()*6.28)
    return o/7
def front(y,z):
    """render script"""
    y=np.asarray(y,float);z=np.asarray(z,float);sh=np.broadcast(y,z).shape;y,z=[np.broadcast_to(a,sh).ravel() for a in(y,z)];Q,_=interp_y(y);o=np.empty(len(y))
    for i in range(len(y)):q=Q[i,3:];o[i]=np.interp(z[i],q[::-1,1],q[::-1,0])
    return o.reshape(sh)
Yf=np.concatenate([np.arange(1.1455,1.30,.005),np.arange(1.30,1.95,.0024),np.arange(1.95,2.2845,.005)]);U=np.unique(np.round(np.concatenate([np.arange(0,33.001,.22),np.arange(14.8,17.2,.055)]),4));Q,sz=interp_y(Yf);G=cat(Q,U);YY=np.repeat(Yf[:,None],len(U),1);X,Z=G[...,0],G[...,1];SD=Z-sz[:,None]
top=sm((1.118-Z)/.02);X=X+.0034*np.exp(-(SD/.0017)**2)-.0009*np.exp(-((np.abs(SD)-.0055)/.0035)**2)
X=X+top*.0009*nzf(YY*1.0,Z*2.4,95,1)*np.exp(-np.abs(SD)/.03)+top*.0007*nzf(YY,Z,38,2)
hd=sdf(YY,Z);an=np.arctan2(Z-HC[1],YY-HC[0]);X=X-.0009*np.exp(-((hd-.010)/.006)**2)+.0008*np.sin(an*17+3*np.sin(an*3))*np.exp(-np.clip(hd-.004,0,1)/.010)*(hd>0)*top
V=np.stack([X,YY,Z],-1).reshape(-1,3);nu=len(U);F=[f for f in grid(len(Yf),nu) if sdf(V[f[0]][1],V[f[0]][2])>.0018 or V[f[0]][2]>1.1]
pd=O_('pad_upper',V,F,VIN);at=pd.data.attributes.new('seam','FLOAT_VECTOR','POINT');pol=np.exp(-(np.clip(hd,0,1)/.028)**2)+.55*np.exp(-((YY-1.70)/.16)**2-((Z-1.10)/.05)**2);at.data.foreach_set('vector',np.stack([YY,SD,np.clip(pol,0,1)],-1).reshape(-1).astype('f4'))

def surf(y,z):return float(front(y,z)-.0009*math.exp(-((abs(z-float(np.interp(y,py,SEAMZ)))-.0055)/.0035)**2))
def capsule(a,b,r,ax,n=6,fl=.7):
    a,b=np.array(a),np.array(b);d=b-a;L=np.linalg.norm(d);d/=L;s=np.cross(d,ax);s/=np.linalg.norm(s);w=np.cross(s,d);V=[];K=[(0,.25,-.9),(.07,.75,-.25),(.25,1.,.32),(.5,1.,.5),(.75,1.,.32),(.93,.75,-.25),(1,.25,-.9)]
    for t,k,h in K:
        c=a+d*L*t-w*0+np.array(ax)*r*h
        for j in range(n):q=6.2832*j/n;V.append(c+s*r*k*math.cos(q)+np.array(ax)*r*k*fl*math.sin(q))
    return V,grid(len(K),n,True)+[tuple(range(n))[::-1],tuple(range((len(K)-1)*n,len(K)*n))]
SV=[];SF=[]
for sgn in(1,-1):
    y=1.150+.0012*(sgn>0)
    while y<2.278:
        p=.0056+R.gauss(0,.00012);z0=float(np.interp(y,py,SEAMZ))+sgn*.0052+R.gauss(0,.00016);z1=float(np.interp(y+.0044,py,SEAMZ))+sgn*.0052+R.gauss(0,.00016)+.0005
        if R.random()>.012:
            n0=len(SV);lo=R.random()<.03;v,f=capsule((surf(y,z0)-(.0010 if lo else 0),y,z0),(surf(y+.0044,z1),y+.0044,z1),.00043,(-1,0,0));SV+=v;SF+=[tuple(i+n0 for i in q) for q in f]
        y+=p
O_('stitches',SV,SF,THR)

tr=np.array([[p for p in r[1:]] for r in J['trim']]);Yt=np.arange(1.1455,2.2846,.006);nt=26;zz=np.concatenate([[0,0,.004,.012,.028],np.linspace(.06,.94,nt-10),[.972,.988,.996,1,1]]);zt=.7995+(.9090-.7995)*zz;edge=np.minimum(zt-.7995,.9090-zt)
def tx(y,z):
    i=np.clip(np.searchsorted(py,y)-1,0,len(py)-2);f=(y-py[i])/(py[i+1]-py[i]);q=tr[i]*(1-f)+tr[i+1]*f;return np.interp(z,q[::-1,1],q[::-1,0])
V=np.array([[tx(y,z)-.0020*math.sqrt(max(0,min(1,e/.002)*(2-min(1,e/.002))))+(.004 if k in(0,len(zt)-1) else 0)-.0012*math.sin(math.pi*zz[k]),y,z] for y in Yt for k,(z,e) in enumerate(zip(zt,edge))]);w=O_('trim_wood',V,grid(len(Yt),len(zt),flip=True),WOOD);uv=w.data.uv_layers.new(name='UV')
for l in w.data.loops:v=w.data.vertices[l.vertex_index].co;uv.data[l.index].uv=((v.y+OR[1]-1.145)/1.14,(v.z+OR[2]-.797)/.114)
def tube(P,rad,n=10,sx=1.,sz=1.):
    V=[]
    for p in P:
        for j in range(n):a=6.2832*j/n;V.append((p[0]+rad*sx*math.cos(a),p[1],p[2]+rad*sz*math.sin(a)))
    return V,grid(len(P),n,True)
for nm,zc in(('bead_top',.9108),('bead_bottom',.7975)):
    v,f=tube([(tx(y,min(zc,.9100))-.0008,y,zc) for y in Yt],.0021,14,1.,.85);O_(nm,v,f,SAT)

def rr(h,r,n=20,cy=HC[0],cz=HC[1]):
    P=[]
    for k,(sy,sz_) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        for j in range(n):a=math.pi/2*(k+j/(n-1));P.append((cy+sy*(h[0]-r)+r*math.cos(a),cz+sz_*(h[1]-r)+r*math.sin(a)))
    return np.array(P)
def rings(L):
    V=[];n=None
    for d,dx in L:
        q=rr(HH+d,max(.0015,HR+d*(1 if d>-.012 else 1)));n=len(q);V+=[(x+dx,a,b) for x,(a,b) in zip(front(q[:,0],q[:,1]),q)]
    return np.array(V),n
v,n=rings([(.0040,.0022),(.0041,.0004),(.0038,-.0009),(.0029,-.0017),(.0018,-.0020),(.0006,-.0018),(-.0003,-.0011),(-.0008,.0002),(-.0009,.0030)]);O_('bezel',v,grid(9,n,True,True),CHR)
v,n=rings([(-.0008,.0012),(-.0011,.0045),(-.0019,.0105),(-.0036,.0150),(-.0065,.0176),(-.0100,.0188),(-.0140,.0193),(-.0178,.0194)]);O_('cup',v,grid(8,n,True,True)+[tuple(range(7*n,8*n))],PLA)

xs=float(front(1.449,1.015))+.0186;v=[];K=[(.0001,.0036),(-.0009,.0035),(-.0017,.0028),(-.0021,.0016)]
for dx,r in K:
    for j in range(28):a=6.2832*j/28;v.append((xs+dx,1.4490+r*math.cos(a),1.015+r*math.sin(a)))
f=grid(4,28,True,True)
O_('screw',v+[(xs-.0010,1.449,1.015)],f+[(84+j,84+(j+1)%28,112) for j in range(28)],SAT)

HG=np.array([float(front(1.3455,1.015))+.0055,1.3455,1.0150])
def handle():
    V=[];ny=84;na=44;L=.1075
    for i in range(ny):
        s=i/(ny-1);y=-.0062+(L+.0062)*(.5-.5*math.cos(math.pi*s)) if 0 else -.0062+(L+.0062)*s
        e0=min(1,(y+.0062)/.0070);e1=min(1,(L-y)/.0072);e=math.sqrt(max(1e-4,1-(1-e0)**2))*math.sqrt(max(1e-4,1-(1-e1)**2))
        t=max(0,min(1,y/L));wz=(.0148-.0022*sm(np.array(t*1.3))+.0012*math.exp(-((t-.86)/.13)**2))*e*.98;tk=(.0052-.0010*t+.0018*math.exp(-(t/.12)**2))*(.35+.65*e)
        cx=float(front(HG[1]+y,1.015))-HG[0]-.0012-.0013*math.sin(math.pi*t)-.0030*sm(np.array((t-.80)/.2))**1.2
        for j in range(na):
            a=6.2832*j/na;c,s_=math.cos(a),math.sin(a);px=math.copysign(abs(c)**.72,c)*tk*(.55 if c>0 else 1.);pz=math.copysign(abs(s_)**.80,s_)*wz
            if c<0:px+=.0011*math.exp(-((t-.60)/.24)**2)*(1-min(1,abs(pz)/(wz+1e-6))**2)*1.
            if c>0:px-=.0016*(1-abs(pz)/(wz+1e-6))*sm(np.array(t*4))*sm(np.array((1-t)*6))
            V.append((cx+px,y,pz))
    F=grid(ny,na,True)+[tuple(range(na))[::-1],tuple(range((ny-1)*na,ny*na))];return np.array(V),F
V,F=handle();h=O_('handle',V+HG,F,CHR,loc=HG)
for k,x in dict(axis='Z',travel_deg=28.,rest_deg=0.,free_play_deg=2.5,latch_release_deg=19.,overshoot_deg=.8,spring_hz=8.5,spring_damping=.30,return_frames_30fps=5,pull_frames_30fps=12).items():h[k]=x
h['how']='rotation_euler.z：0 平贴，radians(28) 拉到底，约 19 度时锁舌脱开；松手 5 帧弹回并碰限位一小下。DA.pull 自带'
v=[]
for z in(-.0172,-.0165,.0165,.0172):
    for j in range(20):a=6.2832*j/20;r=.0022 if abs(z)>.017 else .0026;v.append((HG[0]+.0012+r*math.cos(a),HG[1]+r*math.sin(a),HG[2]+z))
O_('hinge_pin',v,grid(4,20,True)+[tuple(range(20))[::-1],tuple(range(60,80))],SAT)

LP=np.array([.4855,1.5200,0.]);LP[2]=float(cat(interp_y(np.array([LP[1]]))[0],np.linspace(0,4,30))[0,:,1].max())
def lathe(P,c,n=40,rib=0,cap=True):
    v=[]
    for r,z in P:
        for j in range(n):a=6.2832*j/n;q=r*(1-(rib if (j%2 and rib and r>.003) else 0));v.append((c[0]+q*math.cos(a),c[1]+q*math.sin(a),c[2]+z))
    return v,grid(len(P),n,True)+([tuple(range((len(P)-1)*n,len(P)*n))] if cap else [])
v,f=lathe([(.0086,-.0010),(.0086,.0004),(.0080,.0013),(.0066,.0017),(.0053,.0015),(.0049,.0006),(.0048,-.010)],LP,48,0,False);O_('lock_ferrule',v,f,SAT)
Pn=[(.0036,-.030),(.0036,.0010),(.0037,.0012),(.0037,.0040),(.0036,.0042),(.0038,.0046),(.0041,.0052)];nr=9
for i in range(nr):z=.0060+i*.00135;Pn+=[(.00425+.00002*i,z),(.00425,z+.0006),(.00395,z+.0008),(.00395,z+.0012)]
Pn+=[(.0043,.0186),(.0043,.0205),(.0041,.0215),(.0035,.0223),(.0024,.0228),(.0009,.02295)]
v,f=lathe(Pn,LP,40);mi=[1 if (len(Pn[0])and 3*40<=i<4*40 or 2*40<=i<3*40) else 0 for i in range(len(f))];lk=O_('lock_pin',v,f,[PLA,RED],loc=LP,mi=mi,auto=math.radians(35))
z0=float(LP[2]-OR[2]);lk['z_unlocked']=z0;lk['z_locked']=z0-.0155;lk['how']='location.z：z_unlocked 露出红圈=没锁；z_locked 沉下去=锁上。行程 15.5 毫米'

ya=np.concatenate([1.452+.024*(1-np.cos(np.linspace(0,math.pi/2,12))),np.linspace(1.482,1.975,70),2.018-.03*(1-np.sin(np.linspace(0,math.pi/2,10)))]);V=[];na=56
ztop=lambda y:float(np.interp(y,[1.45,1.51,1.57,1.63,1.70,2.02],[.9115,.9115,.8990,.8862,.8800,.8800]))
kk=np.ones(5)/5;yt_=np.linspace(1.44,2.03,120);zt_=np.convolve(np.pad([ztop(y) for y in yt_],6,'edge'),np.ones(13)/13,'valid');arm_top=lambda y:float(np.interp(y,yt_,zt_))
for y in ya:
    e=min(1,(y-1.450)/.030);e2=min(1,(2.020-y)/.030);k=math.sqrt(max(.02,1-(1-e)**2))*math.sqrt(max(.02,1-(1-e2)**2));zt1=arm_top(y);bt=zt1-.066;cx,cz=.434,(zt1+bt)/2;hx,hz=.042,.033
    for j in range(na):
        a=6.2832*j/na;c,s=math.cos(a),math.sin(a);px=math.copysign(abs(c)**.42,c)*hx;pz=math.copysign(abs(s)**.42,s)*hz;V.append((cx+px*(k if px<0 else 1.),y,cz+(pz*(.55+.45*k))))
V=np.array(V);V[:,0]+=.0007*nzf(V[:,1],V[:,2],60,5);V[:,2]+=.0008*nzf(V[:,1],V[:,0]*2,55,6)
ar=O_('armrest',V,grid(len(ya),na,True,True)+[tuple(range(na)),tuple(range((len(ya)-1)*na,len(ya)*na))[::-1]],VIN);at=ar.data.attributes.new('seam','FLOAT_VECTOR','POINT')
at.data.foreach_set('vector',np.stack([V[:,1],V[:,0]-.4015,np.clip(np.exp(-((V[:,1]-1.80)/.10)**2)*(V[:,2]>.87),0,1)],-1).reshape(-1).astype('f4'))
SV=[];SF=[];y=1.490
def armz(x,y):
    c=min(1.,abs((x-.434)/.042)) ;return arm_top(y)-.033+.033*(1-c**(1/.42*1.0))**(.42) if c<1 else arm_top(y)-.033
while y<1.985:
    n0=len(SV);z=armz(.4015,y)+.0003;z1=armz(.4015,y+.0044)+.0003;v,f=capsule((.4015+R.gauss(0,.00014),y,z),(.4015+R.gauss(0,.00014),y+.0044,z1),.00043,(-.45,0,.893));SV+=v;SF+=[tuple(i+n0 for i in q) for q in f];y+=.0056
O_('armrest_stitches',SV,SF,THR)
def rbox(c,h,r,lift,tilt=0.,n=9,top=None):
    """render script"""
    V=[];L=[(0,0),(0,lift-r*.6),(-r*.12,lift-r*.28),(-r*.35,lift-r*.08),(-r*.7,lift),(-r*1.4,lift+.0002)];rc=min(h)*.32
    for d,z in L:
        for k,(sx,sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
            for j in range(n):
                a=math.pi/2*(k+j/(n-1));q=max(.0003,rc+d);x=sx*(h[0]+d-q)+q*math.cos(a);y=sy*(h[1]+d-q)+q*math.sin(a);V.append((x,y,z+(top(x,y) if (top and z>lift*.5) else 0)))
    m=4*n;V=np.array(V);F=grid(len(L),m,True)
    inner=[]
    for s in(.75,.5,.25):
        for i in range(m):p=V[(len(L)-1)*m+i];x,y=p[0]*s,p[1]*s;inner.append((x,y,lift+.0002+(top(x,y) if top else 0)))
    V=np.concatenate([V,np.array(inner),[[0,0,lift+.0002+(top(0,0) if top else 0)]]]);nr=len(L)+3;F=grid(nr,m,True)+[((nr-1)*m+i,(nr-1)*m+(i+1)%m,nr*m) for i in range(m)]
    c_,s_=math.cos(tilt),math.sin(tilt);W=V.copy();W[:,1]=V[:,1]*c_-V[:,2]*s_;W[:,2]=V[:,1]*s_+V[:,2]*c_;return W+np.array(c),F
yc=1.640;sl=math.atan((arm_top(1.70)-arm_top(1.58))/.12);PC=np.array([.4255,yc,max(arm_top(yc),(arm_top(1.575)+arm_top(1.705))/2)-.0005]);v,f=rbox(PC,(.0265,.066),.0016,.0042,sl);O_('switch_panel',v,f,PIA,auto=math.radians(50))
def onp(x,y,z):c_,s_=math.cos(sl),math.sin(sl);return PC+np.array([x,y*c_-z*s_,y*s_+z*c_])
for i,(x,y) in enumerate(((-.0118,-.022),(.0118,-.022),(-.0118,.010),(.0118,.010))):
    b=onp(x,y,.0036);v,f=rbox(b,(.0088,.0130),.0011,.0052,sl+[.0,.03,-.02,.0][i],top=lambda a,c:.0019*sm(np.array((-c-.004)/.007))+.0016*(c/.013)**2-.0008*(1-(a/.0088)**2));o=O_(f'win_switch_{i+1}',v,f,PLA,loc=b,auto=math.radians(55));o['how']='rotation_euler.x ±7 度：按下 / 提起'
    v,f=rbox(onp(x,y,.0031),(.0099,.0141),.0006,.0014,sl);O_(f'win_switch_well_{i+1}',v,f,BLK)

    P=[(-.0030,-.0016),(.0030,-.0016),(.0030,.0012),(.0010,.0024),(-.0030,.0024),(-.0030,-.0016)];vv=[];ff=[]
    for (a0,b0),(a1,b1) in zip(P,P[1:]):
        d=np.array([a1-a0,b1-b0]);d/=np.linalg.norm(d);q=np.array([-d[1],d[0]])*.00017;k=len(vv)
        for u,wv in((a0,b0),(a1,b1)):
            for s in(1,-1):xx,yy_=u+q[0]*s,wv+.0052+q[1]*s;vv.append(onp(x+yy_*0+xx,y+yy_,.0036+.0052+.00055+.0016*(yy_/.013)**2-.0008*(1-(xx/.0088)**2)))
        ff.append((k,k+1,k+3,k+2))
    O_(f'win_icon_{i+1}',vv,ff,INK)
b=onp(0,.044,.0036);v,f=rbox(b,(.0165,.0072),.0010,.0040,sl,top=lambda a,c:.0009*(a/.0165)**2*2);O_('lock_rocker',v,f,PLA,loc=b,auto=math.radians(55));v,f=rbox(onp(0,.044,.0031),(.0176,.0083),.0006,.0014,sl);O_('lock_rocker_well',v,f,BLK)

SC=np.array([.4458,1.34,.63]);RS=.0800;pit=.00305;rh=.00098;ns=10
def dome(y,z):return SC[0]-.0042*(1-((y-SC[1])**2+(z-SC[2])**2)/RS**2)
V=[];F=[];key={}
hx=[(pit/math.sqrt(3)*math.cos(math.radians(30+60*k)),pit/math.sqrt(3)*math.sin(math.radians(30+60*k))) for k in range(6)]
ny=int(RS/pit)+2
for i in range(-ny,ny+1):
    for j in range(-int(ny*1.2),int(ny*1.2)+1):
        a=(i+.5*(j%2))*pit;b=j*pit*math.sqrt(3)/2
        if math.hypot(a,b)>RS-.0012:continue
        k0=len(V);n6=12;out=[]
        for q in range(n6):
            p0,p1=hx[q//2],hx[(q//2+1)%6];u=.5*(q%2);yy,zz_=a+p0[0]*(1-u)+p1[0]*u,b+p0[1]*(1-u)+p1[1]*u;kk=(round(yy,6),round(zz_,6))
            if kk not in key:key[kk]=len(V);V.append((dome(SC[1]+yy,SC[2]+zz_),SC[1]+yy,SC[2]+zz_))
            out.append(key[kk])
        k1=len(V)
        for dx,rr_ in((.00012,rh),(.0009,rh*.93)):
            for q in range(n6):an_=math.radians(30+30*q);yy,zz_=SC[1]+a+rr_*math.cos(an_),SC[2]+b+rr_*math.sin(an_);V.append((dome(yy,zz_)+dx,yy,zz_))
        for q in range(n6):F+=[(out[q],k1+q,k1+(q+1)%n6,out[(q+1)%n6]),(k1+q,k1+n6+q,k1+n6+(q+1)%n6,k1+(q+1)%n6)]
O_('speaker_grille',V,F,PLA)
v=[];L=[(.0778,.0012),(.0790,-.0016),(.0806,-.0030),(.0828,-.0034),(.0848,-.0026),(.0858,-.0008),(.0860,.0050)]
for r,dx in L:
    for j in range(96):a=6.2832*j/96;v.append((SC[0]+dx,SC[1]+r*math.cos(a),SC[2]+r*math.sin(a)))
O_('speaker_ring',v,grid(len(L),96,True,True),SAT)
v=[]
for r,dx in((.079,.004),(.060,.007),(.030,.020),(.0135,.022),(.012,.016),(.005,.0135),(.0005,.0130)):
    for j in range(48):a=6.2832*j/48;v.append((SC[0]+dx,SC[1]+r*math.cos(a),SC[2]+r*math.sin(a)))
O_('speaker_cone',v,grid(7,48,True,True),CONE)

Ys=np.arange(1.150,2.283,.004);tpz=np.array([q[:,1].max() for q in interp_y(Ys)[0]]);V=[]
prof=[(.4985,-.012),(.5015,-.0030),(.5060,.0006),(.5130,.0012),(.5200,.0002),(.5230,-.0035),(.5250,-.0042),(.5275,-.0032),(.5310,.0004),(.5500,.0012),(.5700,.0006),(.5760,-.0010),(.5790,-.0045),(.5810,-.0050),(.5830,-.0020),(.5860,.0040),(.5890,.0075),(.5920,.0085),(.5945,.0070),(.5950,-.004)]
for y,zt1 in zip(Ys,tpz):
    for a,b in prof:V.append((a+.0004*math.sin(y*90),y,zt1-.0030+b+.0005*math.sin(y*37+a*200)))
O_('belt_seal',V,grid(len(Ys),len(prof),flip=True),RUB)
def topz(y):return float(np.interp(y,Ys,tpz))
def lump(c,r,seed,sq=.6,sub=1):
    import mathutils;q=random.Random(seed);import bmesh;bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=sub,radius=1.);v=[(c[0]+p.co.x*r*q.uniform(.62,1.1),c[1]+p.co.y*r*q.uniform(.62,1.1),c[2]+p.co.z*r*sq*q.uniform(.6,1.1)) for p in bm.verts];f=[tuple(x.index for x in g.verts) for g in bm.faces];bm.free();return v,f
def many(name,L,m,smooth=True):
    V=[];F=[]
    for v,f in L:k=len(V);V+=list(v);F+=[tuple(i+k for i in q) for q in f]
    return O_(name,V,F,m,smooth=smooth)
G=[];I=[]
for i in range(900):
    y=R.uniform(1.16,2.27);k=R.random();x=(R.gauss(.525,.0011) if k<.45 else R.gauss(.581,.0009) if k<.75 else R.uniform(.505,.590));z=topz(y)-.0030+float(np.interp(x,[a for a,_ in prof],[b for _,b in prof]));G.append(lump((x,y,z+.0002),abs(R.gauss(.00035,.0003))+.00015,i,.6,1 if i%4==0 else 0) if i%4==0 else lump((x,y,z+.0001),abs(R.gauss(.00022,.0002))+.0001,i,.6,0))
def icos(c,r,seed):
    v,f=lump(c,r,seed,.62,2);return v,f
for i in range(150):
    b=R.choice((1.30,1.47,1.62,1.66,1.90));y=R.gauss(b,.035);y=min(max(y,1.16),2.27);x=.5845-abs(R.gauss(0,.006)) if R.random()<.8 else R.uniform(.505,.575);z=topz(y)-.0030+float(np.interp(x,[a for a,_ in prof],[b_ for _,b_ in prof]));I.append(icos((x,y,z+.0005),R.uniform(.0006,.0028)*(1. if x>.57 else .55),i+5000))
many('grit',G,DIRT);many('ice_crumbs',I,ICE)
def bead(c,nrm,r,h,asp=1.,seed=0,n=18):
    """render script"""
    q=random.Random(seed);nrm=np.array(nrm,float);nrm/=np.linalg.norm(nrm);a=np.cross(nrm,(0,1,0) if abs(nrm[1])<.8 else (1,0,0));a/=np.linalg.norm(a);b=np.cross(nrm,a);ph=[q.random()*6.28 for _ in range(3)];V=[];K=[(1.,-.10),(1.02,.10),(.96,.34),(.80,.64),(.55,.86),(.27,.97)]
    for k,z in K:
        for j in range(n):t=6.2832*j/n;w=r*k*(1+.07*math.sin(2*t+ph[0])+.05*math.sin(3*t+ph[1]));V.append(np.array(c)+a*w*math.cos(t)*asp+b*w*math.sin(t)+nrm*h*z)
    V.append(np.array(c)+nrm*h);return V,grid(len(K),n,True)+[((len(K)-1)*n+j,(len(K)-1)*n+(j+1)%n,len(K)*n) for j in range(n)]
B=[]
def pn(y,z,e=.0015):
    x=front(y,z);return float(x),(-1.,float((front(y+e,z)-front(y-e,z))/(2*e)),float((front(y,z+e)-front(y,z-e))/(2*e)))
for i,(y0,zend) in enumerate(((1.472,1.052),(1.606,.955),(1.633,1.075),(1.871,1.02))):
    y=y0;z=1.128
    while z>zend:
        x,nn=pn(y,z);r=R.uniform(.0004,.0011);B.append(bead((x,y,z),nn,r,r*.62,R.uniform(1.,1.9),i*999+int(z*1e5)));z-=R.uniform(.0018,.0085);y+=R.gauss(0,.0006)
    x,nn=pn(y,z);B.append(bead((x,y,z),nn,.0021,.0015,1.45,i))
for i in range(190):
    y=R.choice((R.gauss(1.62,.05),R.gauss(1.47,.04),R.uniform(1.2,2.2)));z=1.132-abs(R.gauss(0,.022));
    if sdf(y,z)<.008:continue
    x,nn=pn(y,z);r=min(.0019,.0003+R.expovariate(2200));B.append(bead((x,y,z),nn,r,r*.60,R.uniform(1.,1.3),i+70))
for i in range(80):
    y=R.gauss(1.60,.12);x=R.uniform(.531,.573);z=topz(y)-.0030+float(np.interp(x,[a for a,_ in prof],[b_ for _,b_ in prof]));r=R.uniform(.0005,.0032);B.append(bead((x,y,z),(0,.0,1),r,r*.42,R.uniform(1.,1.5),i+900,22))
many('meltwater',B,WAT)

root['hide']=['左门_内拉手','左门_上','左门_饰条','左门_扶手','左门_开关面板','左门_窗键','左门_窗键.001','左门_窗键.002','左门_窗键.003','左门_缝线','左门_缝线b','左门_喇叭框','左门_喇叭网']
root['loc']="O['左门_内拉手'].matrix_world.translation（世界 .7,1.14,.83，门关着时），或 parent=O['左门_内饰']、loc=0 跟着门走";root['how']='door_anim.py：DA.hide(root)；DA.pull；DA.lock'
bpy.context.view_layer.update();tot=0
for o in root.children_recursive:
    if o.type=='MESH':tot+=len(o.data.polygons);print('  ',o.name,len(o.data.polygons),[round(x,4) for x in o.dimensions])
fp=os.path.join(HERE,'..','door_inner.blend');bpy.ops.wm.save_as_mainfile(filepath=fp,compress=True);print('PROP 面',tot,'MB',os.path.getsize(fp)/1e6)
