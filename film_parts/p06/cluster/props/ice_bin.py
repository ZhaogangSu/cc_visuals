"""render script"""
from h19 import *
import numpy as np
P_='冰箱_'; TV_=5; FONT='FilmSans.ttf'
L,W,HT,TW=.800,.600,.220,.028
IX,IY=L/2-TW,W/2-TW
GA=math.radians(-7); GC=(.004,.012)
_C={}

def ss(a,b,x):
    t=np.clip((np.asarray(x,float)-a)/(b-a),0,1); return t*t*(3-2*t)
def _h(i,j,s):
    n=(i.astype(np.int64)*374761393+j.astype(np.int64)*668265263+s*1274126177)&0xffffffff; n=((n^(n>>13))*1274126177)&0xffffffff; return ((n^(n>>16))&0xffffff)/0xffffff
def ns(x,y,s=0):
    x,y=np.asarray(x,float),np.asarray(y,float); i,j=np.floor(x),np.floor(y); u,v=x-i,y-j; u,v=u*u*(3-2*u),v*v*(3-2*v)
    return ((_h(i,j,s)*(1-u)+_h(i+1,j,s)*u)*(1-v)+(_h(i,j+1,s)*(1-u)+_h(i+1,j+1,s)*u)*v)*2-1
def _cell(x,y,s=0):
    """render script"""
    i,j=np.floor(x),np.floor(y); d=np.full(np.shape(x),9.); q=np.zeros(np.shape(x))
    for a in(-1,0,1):
        for b in(-1,0,1): t=np.hypot(i+a+_h(i+a,j+b,s)-x,j+b+_h(i+a,j+b,s+1)-y); k=t<d; d=np.where(k,t,d); q=np.where(k,_h(i+a,j+b,s+2),q)
    return d,q
def fbm(x,y,s=0,o=4,g=.5):
    r=0;a=1.;t=0.
    for k in range(o): r=r+a*ns(x*2**k+k*7.1,y*2**k-k*3.7,s+k);t+=a;a*=g
    return r/t
def pch(X,Y,x):
    """render script"""
    X,Y=np.asarray(X,float),np.asarray(Y,float); h=np.diff(X); d=np.diff(Y)/h; m=np.zeros(len(X)); m[0],m[-1]=d[0],d[-1]
    for i in range(1,len(X)-1):
        if d[i-1]*d[i]>0: w1,w2=2*h[i]+h[i-1],h[i]+2*h[i-1]; m[i]=(w1+w2)/(w1/d[i-1]+w2/d[i])
    x=np.clip(x,X[0],X[-1]); i=np.clip(np.searchsorted(X,x,side='right')-1,0,len(X)-2); t=(x-X[i])/h[i]
    return Y[i]*(1+2*t)*(1-t)**2+h[i]*m[i]*t*(1-t)**2+Y[i+1]*t*t*(3-2*t)+h[i]*m[i+1]*t*t*(t-1)
def seg(px,py,a,b):
    ax,ay=a; dx,dy=b[0]-ax,b[1]-ay; t=np.clip(((px-ax)*dx+(py-ay)*dy)/(dx*dx+dy*dy+1e-12),0,1); return np.hypot(px-ax-t*dx,py-ay-t*dy)
def pline(px,py,P):
    d=seg(px,py,P[0],P[1])
    for a,b in zip(P[1:-1],P[2:]): d=np.minimum(d,seg(px,py,a,b))
    return d
def sdf(px,py,P):
    """render script"""
    d=pline(px,py,list(P)+[P[0]]); ins=np.zeros(np.shape(px),bool)
    for (x0,y0),(x1,y1) in zip(P,list(P[1:])+[P[0]]):
        if y0==y1: continue
        c=((y0>py)!=(y1>py))&(px<(x1-x0)*(py-y0)/(y1-y0)+x0); ins^=c
    return np.where(ins,-d,d)

GUN=[(0,-2),(0,-22),(3,-26),(10,-27),(11,-36),(72,-37),(73,-51),(78,-63),(89,-70),(107,-70),(118,-66),(124,-63),(129,-80),(137,-105),(145,-131),(148,-138),(152,-140),(190,-134),(193,-130),(187,-105),(179,-75),(174,-55),(175,-45),(181,-38),(196,-34),(201,-29),(199,-25),(190,-24),(192,-16),(201,-11),(204,-5),(199,-1),(191,-6),(188,-4),(187,0),(183,0),(182,5),(172,5),(169,0),(17,0),(14,4.5),(9,4.5),(8,0),(2,0)]
HOLE=[(82,-39.5),(82.5,-49),(86,-55.5),(92,-59.5),(106,-59.5),(114,-57),(119,-50),(117.5,-39.5)]
TRIG=[(98.5,-36),(108.5,-36),(110,-46),(107,-55),(101.5,-57.5),(101.5,-48)]
def g_uv(x,y):
    """render script"""
    c,s=math.cos(GA),math.sin(GA); a,b=(x-GC[0])*1000,(y-GC[1])*1000; return a*c+b*s+102,-a*s+b*c-62
def g_xy(u,v):
    c,s=math.cos(GA),math.sin(GA); a,b=(u-102)/1000,(v+62)/1000; return a*c-b*s+GC[0],a*s+b*c+GC[1]
def gun_sd(u,v): return np.minimum(np.maximum(sdf(u,v,GUN),-sdf(u,v,HOLE)),sdf(u,v,TRIG))
def gun_depth(u,v):
    """render script"""
    d=np.full(np.shape(u),12.5); up=lambda c,w,D: np.maximum(d,12.5+(D-12.5)*(1-ss(-w,w,c)))
    slide=np.maximum(np.maximum(-24.5-v,v-0),np.maximum(-u,u-187)); d=up(slide,.7,17)
    frame=np.maximum(np.maximum(-36.5-v,v+24),np.maximum(10-u,u-181)); d=up(frame,.8,14)
    grip=np.maximum(np.maximum(-140-v,v+36),np.maximum((124+(-60-v)*.29)-u,u-(174+np.maximum(-55-v,0)*.24))); d=up(grip,1.2,14.5)
    pan=sdf(u,v,[(133,-52),(166,-46),(183,-126),(150,-131)]); d=d+2.4*(1-ss(-2.2,.4,pan))+.38*np.sin((u+v)*1.7)*np.sin((u-v)*1.7)*(1-ss(-4,-2,pan))*ss(-.35,.30,fbm(u*.05,v*.05,74,3))
    ser=(1-ss(-.4,.4,np.maximum(np.maximum(150-u,u-183),np.maximum(-23-v,v+2)))); d=d-1.5*ser*(.35+.65*ss(-.4,.2,fbm(u*.08,v*.08,75,2)))*ss(-.2,.5,np.sin((u+v*.12)*2*math.pi/4.4))
    port=sdf(u,v,[(66,-2),(108,-2),(108,-13),(103,-15),(66,-15)]); d=d-2.6*(1-ss(-.8,.6,port)); d=d-1.6*np.exp(-((v+24.6)/.8)**2)*(slide<3)*(u<184)*(u>4)
    for cx,cy,r,a in((93,-31,4.2,2.2),(152,-58,3.4,1.6),(166,-119,3.4,1.6),(131,-42,3,1.6)): d=d+a*(1-ss(r-.9,r+.5,np.hypot(u-cx,v-cy)))
    lever=np.minimum(seg(u,v,(93,-31),(112,-29))-2.4,seg(u,v,(166,-28),(180,-27))-2.6); return d+1.8*(1-ss(-.6,.6,lever))

FISH=[dict(c=(-.247,.004),rz=math.radians(97),k=1.0,seed=1,lift=-.006,bend=.010),dict(c=(.250,-.006),rz=math.radians(-86),k=.965,seed=2,lift=-.0085,bend=-.007)]
def H0(x,y):
    """render script"""
    return .206+.030*y/.27*.5+.020*(1-(x/IX)**2)*(1-(y/IY)**2)
PILE=[(-.055,.205,.060,.017),(.105,-.205,.050,.014),(-.115,-.215,.045,.010),(.02,-.175,.050,-.011),(.125,.10,.040,-.008),(-.115,.075,.040,.011),(.345,.2,.05,.012),(-.35,-.1,.04,.010)]
GLZ=[(-.080,-.150,.046,.032,.4),(.110,.150,.040,.052,-.3),(-.105,.175,.034,.024,1.),(.075,-.225,.052,.024,.1)]
def big(x,y):
    h=H0(x,y)+.0085*fbm(x*7,y*7,3,3)
    for a,b,q,k in PILE: h=h+k*np.exp(-((x-a)**2+(y-b)**2)/q**2)
    return h
BITE=[(57,3,9),(128,-90,8),(8,-29,6)]
def f_loc(F,x,y):
    c,s=math.cos(F['rz']),math.sin(F['rz']); a,b=x-F['c'][0],y-F['c'][1]; return (a*c+b*s)*1000/F['k']+205,(-a*s+b*c)*1000/F['k']
def H_(x,y,melt=0.):
    """render script"""
    u,v=g_uv(x,y); s=gun_sd(u,v); far=ss(6,60,s); h=H0(x,y); h=h+(big(x,y)-h)*far+.0045*fbm(x*15,y*15,3,3)+.0030*fbm(x*60,y*60,4,3)
    e=np.minimum(IX-np.abs(x),IY-np.abs(y)); h=h-.020*np.exp(-np.maximum(e,0)/.016)*(1+.5*ns(x*17,y*17,5))
    for F in FISH:
        u,v=f_loc(F,x,y); top,bot,w=prof(u); mid=(top+bot)/2; q=np.maximum(np.abs(v-mid)/np.maximum((top-bot)/2,1),0); ins=(u>-6)*(u<378); d=np.where(ins,(1-q)*(top-bot)/2,-30)
        h=h-.020*ss(-4,14,d)+(.0075+.0060*ns(x*24,y*24,83))*np.exp(-((d+8)/10)**2)*(1-ss(0,30,14-s))
    u,v=g_uv(x,y); s=s+(.35*fbm(u*.12,v*.12,8,3)+.55*fbm(u*.38,v*.38,81,3)*ss(-4,0,s)); m=melt; bt=np.zeros(np.shape(x))
    for a,b,q in BITE: bt=np.maximum(bt,np.exp(-((u-a)**2+(v-b)**2)/q**2))
    s=s-4.2*bt
    flat=1-ss(3,26,s); h=h-(.0030*fbm(x*60,y*60,4,3)+.0045*fbm(x*15,y*15,3,3))*flat*.8
    h=h+.0022*np.exp(-((s-3.4)/2.6)**2)*(.7+.5*ns(u*.09,v*.09,9))*(1-.6*m)
    S=1-ss(-2.7-1.3*m,1.6+1.9*m,s); dep=gun_depth(u,v)*(1-.16*m)*(1-.45*bt); h=h-S*dep/1000-.0008*S*fbm(u*.22,v*.22,10,3); c_,r_=_cell(u*.16,v*.16,82); h=h+.0009*(r_-.45)*(1-ss(.30,.62,c_))*ss(-7,-1,s)*(1-ss(6,16,s))
    if m>0:
        cu,cv=COL; r=np.hypot((u-cu)/13,(v-cv)/15)+.22*ns(u*.13,v*.13,12); out=ss(-2,3,s); b=1-ss(.45,1.,r); h=h-b*out*.013*m+b*(1-out)*.009*m
    return h,S,s,u,v
COL=(189,-84)

X_=[0,6,14,30,60,95,130,170,215,265,310,340,372]
TOP=[-15,-6,3,17,39,59,70,73.5,66,47,28.5,21,22.5]; BOT=[-21,-29,-34,-42,-53,-62,-67,-67,-61,-42,-25.5,-20,-21.5]; WID=[3,8,12.5,18.5,25.5,30,31,30,26,18,10.5,6.5,2.2]
def prof(x): return pch(X_,TOP,x),pch(X_,BOT,x),pch(X_,WID,x)
EYE=(58,13,12.6)
OPE=[(97,40),(112,33),(121,22),(126,9),(131,0),(127,-10),(122,-24),(110,-39),(92,-50),(66,-54),(40,-46)]
PRE=[(80,28),(87,10),(89,-8),(87,-24),(79,-36),(64,-41),(48,-39)]
MOU=[(-4,-18),(8,-20),(20,-24.5),(31,-30),(38,-35)]
MAX=[(16,-15),(28,-20.5),(38,-27),(43,-34),(39,-39),(33,-34)]
def body(x,th):
    """render script"""
    t,b,w=prof(x); mid,h=(t+b)/2,(t-b)/2; c,s=np.cos(th),np.sin(th); y=w*np.maximum(s,0)**.80*(1-.10*c*(c>0)); return mid+h*c,y,mid,h
def relief(x,z,seed=0):
    """render script"""
    D=np.zeros(np.shape(x)); o=pline(x,z,OPE); front=sdf(x,z,OPE+[(20,-20),(40,20)])<0
    D+=np.where(front,2.1*np.exp(-(o/14)**2),-1.9*np.exp(-(o/2.6)**2)); p=pline(x,z,PRE); pin=sdf(x,z,PRE+[(30,-30),(50,10)])<0
    D+=np.where(pin,.9*np.exp(-(p/8)**2),-.1+1.0*np.exp(-(p/2.4)**2)*.0-.45*np.exp(-(p/3.5)**2)+.1); m=pline(x,z,MOU); D+=-4.6*np.exp(-(m/1.5)**2)+1.0*np.exp(-((m-4)/2.2)**2)
    D+=1.0*(1-ss(-2,.6,sdf(x,z,MAX))); ex,ez,r=EYE; q=np.hypot(x-ex,z-ez); D+=-6*(1-ss(r-2.2,r+.4,q))+1.1*np.exp(-((q-r-1.8)/1.6)**2)
    for nx,nz in((27,6),(33,9.5)): D-=1.8*np.exp(-(np.hypot(x-nx,(z-nz)*1.3)/1.5)**2)
    return D
def scale_zone(x,z):
    """render script"""
    f=sdf(x,z,OPE+[(0,-60),(-20,0),(40,42),(75,58)]); cheek=sdf(x,z,[(70,-4),(84,8),(86,-22),(74,-34),(56,-30)]); oper=sdf(x,z,[(94,30),(112,28),(124,2),(116,-24),(96,-40),(94,-10)]); return np.clip(ss(-1,5,f)+.75*(1-ss(-3,1,cheek))+.8*(1-ss(-4,1,oper)),0,1)
def lat(x,mid,h): return mid+h*(.42-.42*ss(120,330,x))
def scales(x,th,sd=0):
    """render script"""
    z,y,mid,h=body(x,th); per=pch(X_,np.array([(t-b)*.5*1.22+w*.95 for t,b,w in zip(TOP,BOT,WID)]),x)
    g=.52+.48*np.clip(per/95,0,1); xs=np.linspace(0,372,800); gs=.52+.48*np.clip(pch(X_,np.array([(t-b)*.5*1.22+w*.95 for t,b,w in zip(TOP,BOT,WID)]),xs)/95,0,1)
    A=np.interp(x,xs,np.concatenate([[0],np.cumsum(np.diff(xs)/(5.7*(gs[1:]+gs[:-1])/2))])); tl=np.arccos(np.clip((lat(x,mid,h)-mid)/h,-1,1)); B=(th-tl)*per*.62/(4.6*g)
    A=A+.10*np.sin(B*.6)+B*.12; done=np.zeros(np.shape(x),bool); H=np.zeros(np.shape(x)); R=np.zeros(np.shape(x)); E=np.zeros(np.shape(x)); jb=np.floor(B)
    best=np.full(np.shape(x),1e9); lost=ss(.30,.46,fbm(x*.030,z*.045,45+sd,3))
    for dj in(-1,0,1,2):
        j=jb+dj; off=.5*(np.mod(j,2)); i0=np.floor(A-off)
        for di in(-1,0,1):
            i=i0+di; jx,jy=(_h(i,j,5+sd)-.5)*.26,(_h(i,j,6)-.5)*.22; dx=A-off-i-jx; dy=(B-j-jy); r=np.hypot((dx+.12)/1.22,dy/.86); ok=(r<1)&(i+off<best); best=np.where(ok,i+off,best)
            H=np.where(ok,np.clip(.30+.62*(dx+.3),0,1)-.35*ss(.88,1,r),H); R=np.where(ok,np.where(_h(i,j,8+sd)<.008+.17*lost,-1.,_h(i,j,7+sd)),R); E=np.where(ok,r,E)
    H=np.where(R<0,.04+.05*(E>.8),H); ll=np.exp(-((B)/.22)**2)*ss(112,135,x); return H,R,E,ll,z,y,mid,h
def _img(name,a,cs):
    h,w=a.shape[:2]; im=bpy.data.images.new(name,w,h,float_buffer=False,is_data=cs); im.colorspace_settings.name='Non-Color' if cs else 'sRGB'; q=np.ones((h,w,4),np.float32); q[...,:3]=a if a.ndim==3 else a[...,None]; im.pixels.foreach_set(q.ravel()); im.update(); im.pack(); return im
def fish_tex(q_):
    """render script"""
    if f'{P_}鱼_色{q_}' in bpy.data.images: return
    fs=[f'{ROOT}/cluster/props/tex/ice_bin_{TV_}_{k}{q_}.png' for k in('col','hgt')]
    if all(map(os.path.exists,fs)):
        for f,k,cs in zip(fs,('鱼_色','鱼_高'),('sRGB','Non-Color')): im=bpy.data.images.load(f); im.name=f'{P_}{k}{q_}'; im.colorspace_settings.name=cs
        return
    x,th=np.meshgrid(np.linspace(0,372,2048),np.linspace(0,math.pi,1024)); H,R,E,ll,z,y,mid,h=scales(x,th,100*q_); sz=scale_zone(x,z); t=(1-np.cos(th))/2
    n1=fbm(x*.03,z*.05,20+7*q_,4); n2=fbm(x*.22,z*.22,21+7*q_,4); n3=fbm(x*.9,z*.9,22+7*q_,3); k=t+.17*n1+.05*n2+.02*n3
    mix=lambda a,b,f: a+(np.asarray(b)-a)*f[...,None]
    c=np.zeros(x.shape+(3,))+np.array((.52,.085,.066)); c=mix(c,(.68,.20,.165),ss(.06,.26,k)); c=mix(c,(.79,.45,.40),ss(.24,.46,k)); c=mix(c,(.82,.66,.61),ss(.44,.64,k)); c=mix(c,(.82,.79,.765),ss(.60,.80,k))
    head=1-ss(-6,10,sdf(x,z,OPE+[(0,-60),(-20,0),(40,42),(75,58)])); hc=np.zeros_like(c)+np.array((.50,.075,.056)); hc=mix(hc,(.66,.20,.15),ss(.38,.62,k)); hc=mix(hc,(.76,.52,.46),ss(.66,.9,k)); c=c*(1-head[...,None])+hc*head[...,None]
    mis=(R<0)*sz; R=np.where(R<0,.5,R); v=(.74+.52*R)*sz+(1-sz); c=c*(1+(v-1)*.55)[...,None]; edge=ss(.70,.97,E)*sz; c=mix(c,c*np.array((1.15,1.35,1.35))+np.array((.05,.05,.05)),edge*.55*(1-ss(.98,1,E))); c=c*(1-.42*np.exp(-((H-.06)/.12)**2)*sz)[...,None]
    c=mix(c,(.70,.47,.42),mis*.55); c=mix(c,(.20,.05,.045),mis*.4*ss(.74,.95,E)); c=mix(c,(.86,.80,.77),.38*ss(.72,1.,_h(np.floor(x*.35),np.floor(z*.5),46))*sz*ss(.0,.5,n2))
    c=c*(1-.38*ll*sz)[...,None]; c=c*(1+.16*n2+.10*n3)[...,None]
    o=pline(x,z,OPE); fr=sdf(x,z,OPE+[(20,-20),(40,20)])<0; c=mix(c,(.17,.012,.010),np.where(fr,.0,.85*np.exp(-(o/2.0)**2))); c=mix(c,(.74,.34,.28),np.where(fr,.45*np.exp(-(o/2.6)**2),0)); c=mix(c,(.40,.05,.04),.22*np.exp(-(pline(x,z,PRE)/3.2)**2)); c=mix(c,(.10,.012,.010),.92*np.exp(-(pline(x,z,MOU)/1.2)**2)); c=mix(c,(.72,.42,.36),.5*np.exp(-((pline(x,z,MOU)-3.6)/2)**2))
    q=np.hypot(x-EYE[0],z-EYE[1]); c=mix(c,(.60,.30,.10),.5*np.exp(-((q-EYE[2]-2)/2.2)**2)); c=mix(c,(.05,.008,.008),1-ss(EYE[2]-2.5,EYE[2]-.4,q))
    for nx,nz in((27,6),(33,9.5)): c=mix(c,(.04,.008,.008),np.exp(-(np.hypot(x-nx,(z-nz)*1.3)/1.3)**2))
    bl=ss(.25,.75,fbm(x*.035,z*.04,30+7*q_,4)+.25)*np.exp(-((x-112)/46)**2)*ss(.45,.85,t); c=mix(c,(.36,.03,.025),.45*bl); br=ss(.42,.62,fbm(x*.05,z*.07,33+7*q_,4)); c=mix(c,(.40,.05,.05),.25*br)
    lin=np.clip(c,0,1); srgb=np.where(lin<.0031308,lin*12.92,1.055*lin**(1/2.4)-.055)
    pits=fbm(x*1.6,z*1.6,40+7*q_,3); hgt=np.clip(H*sz*.62+.18+(1-sz)*(.22+.10*pits)-.14*ll*sz+.03*n3+.03*np.sin(E*26)*sz*(E>.35),0,1)
    _img(f'{P_}鱼_色{q_}',srgb,False); _img(f'{P_}鱼_高{q_}',hgt,True)
    os.makedirs(os.path.dirname(fs[0]),exist_ok=True)
    for f,k in zip(fs,('鱼_色','鱼_高')): im=bpy.data.images[f'{P_}{k}{q_}']; im.file_format='PNG'; im.save(filepath=f)
def f_world(F,x,z,y):
    """render script"""
    k=F['k']/1000; a,b=(x-205)*k,z*k; c,s=math.cos(F['rz']),math.sin(F['rz']); X,Y=a*c-b*s+F['c'][0],a*s+b*c+F['c'][1]; t=(x-185)/185
    return np.stack([X,Y,H0(X,Y)+F['lift']+y*k+F['bend']*t*np.abs(t)+.003*t*t],-1)
def f_top(F,x,z):
    t,b,w=prof(x); mid,h=(t+b)/2,(t-b)/2; c=np.clip((z-mid)/h,-1,1); return w*np.sqrt(1-c*c)**.80*(1-.10*c*(c>0))
def grid_mesh(name,P,mt,col,uv=None,closed=False,at=None):
    n,m=P.shape[:2]; i,j=np.meshgrid(np.arange(n-1),np.arange(m if closed else m-1),indexing='ij'); k=(j+1)%m; f=np.stack([i*m+j,(i+1)*m+j,(i+1)*m+k,i*m+k],-1).reshape(-1,4)
    return np_mesh(name,P.reshape(-1,3),f,mt,col,None if uv is None else uv.reshape(-1,2),at)
def np_mesh(name,V,F,mt,col,uv=None,at=None,smooth=True):
    me=bpy.data.meshes.new(name); V=np.asarray(V,np.float32); F=np.asarray(F,np.int32); nf,k=F.shape; me.vertices.add(len(V)); me.vertices.foreach_set('co',V.ravel()); me.loops.add(nf*k); me.loops.foreach_set('vertex_index',F.ravel()); me.polygons.add(nf); me.polygons.foreach_set('loop_start',np.arange(nf,dtype=np.int32)*k); me.update(calc_edges=True)
    me.polygons.foreach_set('use_smooth',np.full(nf,smooth));
    if uv is not None: l=me.uv_layers.new(name='UV'); l.uv.foreach_set('vector',np.asarray(uv,np.float32)[F.ravel()].ravel())
    for q,v in (at or {}).items(): me.attributes.new(q,'FLOAT','POINT').data.foreach_set('value',np.asarray(v,np.float32).ravel())
    me.validate();
    for x in(mt if isinstance(mt,(list,tuple)) else [mt]): me.materials.append(x)
    o=bpy.data.objects.new(name,me); col.objects.link(o); return o
def make_fish(F,col,M):
    R=np.random.default_rng(F['seed']); out=[]; N=f'{P_}红鲷{F["seed"]}'
    xs=np.concatenate([np.linspace(0,140,150,endpoint=False)**1.0,np.linspace(140,372,140)]); th=np.linspace(0,math.pi,74); x,t=np.meshgrid(xs,th,indexing='ij'); H,Rn,E,ll,z,y,mid,h=scales(x,t,100*F['seed']); d=relief(x,z)+.55*(H-.4)*scale_zone(x,z)
    nz,ny=np.cos(t)*h.clip(4),0; ny=np.sin(t)*np.maximum(y,3); q=np.hypot(nz*.6,ny+1e-6); edge=ss(0,.18,np.sin(t)); z2=z+d*nz*.6/np.maximum(q,1)*edge*.6; y2=y+d*ny/np.maximum(q,1)*edge
    A=f_world(F,x,z2,y2); B=f_world(F,x,z,-y)[:,::-1]; UV=np.stack([x/372,t/math.pi],-1); V=np.concatenate([A,B[:,1:-1]],1); U=np.concatenate([UV,UV[:,::-1][:,1:-1]],1); out.append(grid_mesh(N,V[:,::-1],M[f'fish{F["seed"]}'],col,U[:,::-1],closed=True))

    ex,ez,r=EYE; a=np.linspace(0,2*math.pi,49)[:-1]; base=float(f_top(F,ex,ez))
    def disc(name,rs,zs,mt):
        rr,aa=np.meshgrid(rs,a,indexing='ij'); zz=np.repeat(np.array(zs)[:,None],48,1); px,pz=ex+rr*np.cos(aa)*1.04,ez+rr*np.sin(aa); return grid_mesh(name,f_world(F,px,pz,base+zz-.10*(px-ex)*-1*.9-.10*(pz-ez)),mt,col,closed=True,at={'r':(rr/r)})
    rs=np.linspace(.05,r-.3,22); q=rs/r; out.append(disc(N+'_虹膜',rs,-2.2+1.1*ss(.45,.62,q)-.9*q**4,M['iris'])); q=np.linspace(.01,1,16); out.append(disc(N+'_角膜',q*(r-.1),-2.6+5.6*np.sqrt(1-(q*.97)**2)**.9,M['cornea']))

    FV,FF,FT,FR=[],[],[],[]; TV,TF=[],[]; nb=[0,0]
    def fin(rays,zf,sub=5,nt=12,notch=.10,rad=.55,curl=0.):
        """render script"""
        rays=np.array(rays,float); nr=len(rays); T=np.linspace(0,1,nt); ph=R.uniform(0,6,nr)
        def ray(p,k):
            bx,bz,tx,tz=p[:4]; dx,dz=tx-bx,tz-bz; return bx+dx*T+dz*curl*T*(1-T),bz+dz*T-dx*curl*T*(1-T)
        S=[];tt=[];rr=[]
        for i in range(nr):
            for s in range(sub if i<nr-1 else 1):
                f=s/sub; p=rays[i]*(1-f)+rays[min(i+1,nr-1)]*f; X,Z=ray(p,i); cut=1-notch*math.sin(math.pi*f)*(1.6 if p[4]>.4 else .6)-(R.uniform(0,.05) if f else 0); X,Z=X[0]+(X-X[0])*cut,Z[0]+(Z-Z[0])*cut
                Y=zf(X,Z,T)-.7*math.sin(math.pi*f)*T**.5*(1 if i%2 else -.6); S.append(f_world(F,X,Z,Y)); tt.append(T); rr.append(np.full(nt,abs(f-.5)*2))
        S=np.array(S); n,m=S.shape[:2]; i,j=np.meshgrid(np.arange(n-1),np.arange(m-1),indexing='ij'); FF.append(np.stack([i*m+j,(i+1)*m+j,(i+1)*m+j+1,i*m+j+1],-1).reshape(-1,4)+nb[0]); FV.append(S.reshape(-1,3)); FT.append(np.ravel(tt)); FR.append(np.ravel(rr)); nb[0]+=n*m
        for i in range(nr):
            X,Z=ray(rays[i],i); hard=rays[i][4]; e=1.05 if hard else 1.0; X,Z=X[0]+(X-X[0])*e,Z[0]+(Z-Z[0])*e; C=f_world(F,X,Z,zf(X,Z,T)); w=(rad*(1.7 if hard else 1)*(1-T*(.93 if hard else .75)))/1000; ta=np.gradient(C,axis=0); ta/=np.linalg.norm(ta,axis=1)[:,None]+1e-9; up=np.array((0,0,1.)); sd=np.cross(ta,up); sd/=np.linalg.norm(sd,axis=1)[:,None]+1e-9; u2=np.cross(sd,ta)
            for a_ in range(6): TV.append(C+sd*(w*math.cos(a_*math.pi/3))[:,None]+u2*(w*math.sin(a_*math.pi/3))[:,None])
            for a_ in range(6):
                for j in range(nt-1): TF.append((nb[1]+a_*nt+j,nb[1]+((a_+1)%6)*nt+j,nb[1]+((a_+1)%6)*nt+j+1,nb[1]+a_*nt+j+1))
            nb[1]+=6*nt
    ice=lambda up:(lambda X,Z,T: up*ss(0,.5,T)+1.5*np.sin(X*.09+F['seed'])*T)
    hs=[13,25,35,40,40,38,35,31,28,26,27,29,30,31,31,31,30,29,27,25,22,19,16,12]; bx=np.concatenate([np.linspace(112,212,10),np.linspace(220,304,14)]); r_=[]
    for i,(b,hh) in enumerate(zip(bx,hs)): an=math.radians((44+i*1.0 if i<10 else 47+(i-10)*1.1)+R.uniform(-2.5,2.5)); tz=float(prof(b)[0])-2.5; r_.append((b,tz,b+(hh+3)*math.sin(an),tz+(hh+3)*math.cos(an),i<10))
    fin(r_,ice(4.5),notch=.20)
    hs=[13,24,27,33,34,32,29,26,22,18,13]; r_=[]
    for i,(b,hh) in enumerate(zip(np.linspace(246,304,11),hs)): an=math.radians(48+i*1.3+R.uniform(-2,2)); tz=float(prof(b)[1])+2.5; r_.append((b,tz,b+(hh+3)*math.sin(an),tz-(hh+3)*math.cos(an),i<3))
    fin(r_,ice(4),notch=.16)
    r_=[]
    for i in range(19): f=i/18*2-1; r_.append((362,1-20*f,424+30*abs(f)**1.5+R.uniform(-1.5,1.5),-60*f*abs(f)**.12+1,0))
    fin(r_[::-1],ice(3),notch=.03,rad=.6,sub=5,nt=16)
    fin([(126+i*1.8,-60+i*1.2,126+(66-i*4.5)*math.cos(.50-.045*i)+i*2,-61-(66-i*4.5)*math.sin(.50-.045*i),i==0) for i in range(6)],ice(5),notch=.10)
    pec=lambda X,Z,T: f_top(F,X,Z)+1.0+4.5*T*(1-.4*T)+1.2*T*np.sin(Z*.35)
    fin([(133-abs(i-7)*.15,-5-i*1.05,133+(100-i*4.6-9*(i<2)*(2-i))*math.cos(.02+.052*i),-5-i*1.05-(100-i*4.6)*math.sin(.02+.052*i),0) for i in range(15)],pec,notch=.03,rad=.45,sub=4,nt=16)
    FV=np.concatenate(FV); TV=np.concatenate(TV)
    for A_,g_ in((FV,.0016),(TV,.0019)): z_=H_(A_[:,0],A_[:,1])[0]+g_; A_[:,2]=np.where(A_[:,2]<z_+.004,np.maximum(A_[:,2],z_)+.0010*np.exp(-np.abs(A_[:,2]-z_)/.002),A_[:,2])
    out.append(np_mesh(N+'_鳍膜',FV,np.concatenate(FF),M['fin'],col,at={'t':np.concatenate(FT),'ray':np.concatenate(FR)})); out.append(np_mesh(N+'_鳍条',TV,TF,M['ray'],col)); return out

class NT:
    def __init__(s,name):
        m=bpy.data.materials.new(P_+name); m.use_nodes=True; s.m=m; s.t=m.node_tree; s.N=s.t.nodes; s.L=s.t.links; s.b=s.N['Principled BSDF']; s.out=next(n for n in s.N if n.type=='OUTPUT_MATERIAL'); s.co=s.N.new('ShaderNodeTexCoord').outputs['Object']
    def set(s,n,k,v):
        i=n.inputs[k]
        if hasattr(v,'links'): s.L.new(v,i)
        elif v is not None: i.default_value=(*v,1) if isinstance(v,tuple) and len(v)==3 and i.type=='RGBA' else v
    def P(s,**k):
        for a,v in k.items(): s.set(s.b,a.replace('_',' '),v)
    def nd(s,t,**k):
        n=s.N.new('ShaderNode'+t)
        for a,v in k.items(): s.set(n,a.replace('_',' '),v)
        return n
    def M(s,op,a,b=None,c=None,cl=False):
        n=s.N.new('ShaderNodeMath'); n.operation=op; n.use_clamp=cl
        for i,v in enumerate((a,b,c)): s.set(n,i,v)
        return n.outputs[0]
    def noise(s,sc,det=4,ro=.55,v=None,dist=0.): n=s.nd('TexNoise',Vector=v or s.co,Scale=float(sc),Detail=float(det),Roughness=ro,Distortion=dist); return n.outputs[0]
    def vor(s,sc,feat='F1',out='Distance',v=None): n=s.N.new('ShaderNodeTexVoronoi'); n.feature=feat; s.set(n,'Vector',v or s.co); s.set(n,'Scale',float(sc)); return n.outputs[out]
    def ramp(s,x,a,b,c=0.,d=1.):
        n=s.N.new('ShaderNodeMapRange'); n.interpolation_type='SMOOTHSTEP'
        for i,v in enumerate((x,a,b,c,d)): s.set(n,i,v)
        return n.outputs[0]
    def mix(s,f,a,b):
        n=s.N.new('ShaderNodeMix'); n.data_type='RGBA'
        for i,v in((0,f),(6,a),(7,b)): s.set(n,i,v)
        return n.outputs[2]
    def attr(s,name,inst=False): n=s.N.new('ShaderNodeAttribute'); n.attribute_name=name; n.attribute_type='INSTANCER' if inst else 'GEOMETRY'; return n.outputs['Fac']
    def bump(s,h,dist,st=1.,nrm=None): n=s.nd('Bump',Height=h,Distance=dist,Strength=st,Normal=nrm); return n.outputs[0]
    def shadow_clear(s,surf,col,amt=1.):
        """render script"""
        tr=s.nd('BsdfTransparent',Color=col); lp=s.N.new('ShaderNodeLightPath'); x=s.N.new('ShaderNodeMixShader'); s.L.new(s.M('MULTIPLY',lp.outputs['Is Shadow Ray'],amt),x.inputs[0]); s.L.new(surf,x.inputs[1]); s.L.new(tr.outputs[0],x.inputs[2]); s.L.new(x.outputs[0],s.out.inputs['Surface'])
def ice_mats():
    """render script"""
    K=dict(ice='冰底',bit='冰粒',bub='冰泡',glaze='冻冰',water='水')
    if P_+'冻冰' in bpy.data.materials: return {k:bpy.data.materials[P_+v] for k,v in K.items()}
    M={}

    n=NT('冰底'); cav,oil,dep,bld=[n.attr(a) for a in('cav','oil','deep','blood')]; g=n.vor(120,out='Color'); gr=n.N.new('ShaderNodeSeparateColor'); n.L.new(g,gr.inputs[0]); cell=n.vor(120,'DISTANCE_TO_EDGE'); big=n.noise(38,4); c=n.mix(gr.outputs[0],(.89,.935,.945),(.97,.985,.99)); c=n.mix(n.ramp(cell,.10,.0,0,.45),c,(.93,.96,.97)); c=n.mix(n.M('MULTIPLY',dep,.80),c,(.46,.575,.59)); c=n.mix(n.M('MULTIPLY',bld,n.ramp(big,.35,.65,.35,1.)),c,(.42,.055,.045))
    fine=n.noise(420,5,.65); om=n.M('MULTIPLY',n.M('MULTIPLY',oil,1.15),n.ramp(n.noise(130,5,.65,dist=1.2),.45,.62,.0,1.),cl=True); c=n.mix(om,c,(.012,.011,.010)); rough=n.M('ADD',n.ramp(big,.3,.7,.10,.34),n.M('MULTIPLY',n.M('SUBTRACT',1.,cav),.12)); rough=n.M('MULTIPLY',rough,n.ramp(om,0.,1.,1.,.45))
    h=n.M('ADD',n.M('MULTIPLY',fine,.35),n.M('MULTIPLY',n.ramp(cell,0.,.22),n.ramp(cav,0.,1.,.9,.22))); h=n.M('ADD',h,n.M('MULTIPLY',n.noise(170,3),.6)); n.P(Base_Color=c,Roughness=rough,IOR=1.31,Subsurface_Weight=n.M('MULTIPLY',n.M('SUBTRACT',1.,om),.75),Subsurface_Radius=(.62,.90,1.),Subsurface_Scale=.007,Coat_Weight=n.ramp(cav,0.,1.,.25,.9),Coat_Roughness=.05,Coat_IOR=1.33,Normal=n.bump(h,.0011,.7)); M['ice']=n.m

    n=NT('冰粒'); mk=n.attr('milk',True); dp=n.attr('deep',True); bl=n.attr('blood',True); rnd=n.nd('ObjectInfo').outputs['Random']; w=n.noise(190,5,.6,dist=.8); cloud=n.ramp(w,.40,.66); edg=n.N.new('ShaderNodeLayerWeight'); edg.inputs['Blend'].default_value=.35; f=n.M('ADD',n.M('MULTIPLY',mk,.50),n.M('MULTIPLY',cloud,n.M('MULTIPLY',mk,.6)),cl=True); f=n.M('MAXIMUM',f,n.ramp(edg.outputs['Facing'],.72,1.,0.,.34))
    tint=n.mix(dp,(.985,.995,1.),(.94,.982,.985)); tint=n.mix(bl,tint,(.95,.55,.50)); hb=n.M('ADD',n.noise(260,4),n.M('MULTIPLY',n.noise(900,2),.25)); nb=n.bump(hb,.0006,.55); n.P(Base_Color=tint,Transmission_Weight=1.,Roughness=n.M('MULTIPLY',n.ramp(n.noise(120,4),.35,.7,.03,.22),n.ramp(mk,.02,.25,.2,1.)),IOR=1.31,Normal=nb)
    wh=n.nd('BsdfPrincipled'); wc=n.mix(dp,(.95,.97,.98),(.84,.905,.915)); wc=n.mix(bl,wc,(.72,.30,.27));
    for k,v in dict(Base_Color=wc,Roughness=n.ramp(n.noise(150,3),.3,.7,.12,.45),IOR=1.31,Subsurface_Weight=.8,Subsurface_Scale=.006,Normal=nb).items(): n.set(wh,k.replace('_',' '),v)
    wh.inputs['Subsurface Radius'].default_value=(.7,.92,1.); x=n.N.new('ShaderNodeMixShader'); n.L.new(f,x.inputs[0]); n.L.new(n.b.outputs[0],x.inputs[1]); n.L.new(wh.outputs[0],x.inputs[2]); n.shadow_clear(x.outputs[0],tint,.80); M['bit']=n.m
    n=NT('冰泡'); n.P(Base_Color=(1.,1.,1.),Roughness=.05,Transmission_Weight=.6,IOR=1.31); n.shadow_clear(n.b.outputs[0],(1.,1.,1.),1.); M['bub']=n.m
    n=NT('水'); n.P(Base_Color=(.97,.99,1.),Roughness=.015,Transmission_Weight=1.,IOR=1.333); n.shadow_clear(n.b.outputs[0],(.93,.96,.97)); M['water']=n.m
    n=NT('冻冰'); cr=n.ramp(n.vor(75,'DISTANCE_TO_EDGE',v=n.nd('Mapping',Vector=n.co,Scale=(1.,1.7,.6)).outputs[0]),.035,.0); cl=n.M('ADD',n.M('MULTIPLY',cr,n.ramp(n.noise(40,3),.45,.62,0.,.55)),n.ramp(n.noise(48,5,.6),.52,.72,.04,.6),cl=True); nb=n.bump(n.M('ADD',n.noise(60,3),n.M('MULTIPLY',n.noise(260,3),.18)),.0018,.6); n.P(Base_Color=(.97,.99,.99),Transmission_Weight=1.,Roughness=n.ramp(n.noise(70,3),.4,.7,.02,.12),IOR=1.31,Normal=nb); wh=n.nd('BsdfPrincipled',Base_Color=(.93,.96,.965),Roughness=.16,IOR=1.31,Normal=nb); x=n.N.new('ShaderNodeMixShader'); n.L.new(cl,x.inputs[0]); n.L.new(n.b.outputs[0],x.inputs[1]); n.L.new(wh.outputs[0],x.inputs[2]); n.shadow_clear(x.outputs[0],(.95,.98,.98),.9); M['glaze']=n.m
    return M
def mats():
    if P_+'标签油墨' in bpy.data.materials: return {**ice_mats(),**{k:bpy.data.materials[P_+v] for k,v in _MN.items()}}
    M=ice_mats()
    n=NT('血水'); n.P(Base_Color=n.mix(n.noise(30,3),(.80,.34,.28),(.62,.12,.09)),Roughness=.02,Transmission_Weight=1.,IOR=1.333); n.shadow_clear(n.b.outputs[0],(.80,.40,.34)); M['bwater']=n.m

    n=NT('泡沫箱'); chip,dirt,bld=[n.attr(a) for a in('chip','dirt','blood')]; e=n.vor(235,'DISTANCE_TO_EDGE'); cc=n.N.new('ShaderNodeSeparateColor'); n.L.new(n.vor(235,out='Color'),cc.inputs[0]); f1=n.vor(235); c=n.mix(cc.outputs[0],(.70,.70,.665),(.80,.80,.77)); c=n.mix(n.ramp(e,.07,.0,0.,.35),c,(.50,.49,.45)); st=n.noise(9,6,.65,dist=.7)
    mp=n.nd('Mapping',Vector=n.co); mp.inputs['Scale'].default_value=(30,30,2.2); run=n.noise(1.3,5,.6,v=mp.outputs[0]); c=n.mix(n.M('MULTIPLY',dirt,n.ramp(n.M('MULTIPLY',n.M('ADD',st,run),.5),.36,.56),cl=True),c,(.235,.205,.150)); c=n.mix(n.M('MULTIPLY',bld,n.ramp(run,.30,.62,.25,1.),cl=True),c,(.40,.085,.055))
    scf=n.nd('Mapping',Vector=n.co); scf.inputs['Scale'].default_value=(4,4,160); scf.inputs['Rotation'].default_value=(.12,.2,0); sc=n.ramp(n.noise(1.6,3,.6,v=scf.outputs[0]),.63,.74); c=n.mix(n.M('MULTIPLY',sc,.45),c,(.22,.21,.19))
    sp=n.N.new('ShaderNodeSeparateXYZ'); n.L.new(n.co,sp.inputs[0]); X,Y,Zc=sp.outputs; front=n.M('LESS_THAN',Y,-.285); jag=n.noise(75,5,.65); gl=None
    for x0,x1,z0,z1 in((.030,.142,.098,.168),(-.105,-.070,.050,.088)):
        e_=n.M('MINIMUM',n.M('MINIMUM',n.M('SUBTRACT',X,x0),n.M('SUBTRACT',x1,X)),n.M('MINIMUM',n.M('SUBTRACT',Zc,z0),n.M('SUBTRACT',z1,Zc))); e_=n.M('MULTIPLY',n.ramp(e_,0.,.0015),front); gl=e_ if gl is None else n.M('MAXIMUM',gl,e_)
    c=n.mix(n.M('MULTIPLY',gl,n.ramp(n.noise(150,4,.7),.36,.62,.12,.72)),c,(.24,.20,.13)); pap=n.M('MULTIPLY',gl,n.ramp(jag,.545,.560)); c=n.mix(pap,c,n.mix(n.noise(300,3),(.60,.57,.48),(.76,.74,.67)))
    ball=n.M('SUBTRACT',1.,n.M('MULTIPLY',f1,1.6)); h=n.M('ADD',n.M('MULTIPLY',n.ramp(e,0.,.09),.16),n.M('MULTIPLY',ball,n.M('MULTIPLY',chip,1.5))); h=n.M('ADD',n.M('SUBTRACT',h,n.M('MULTIPLY',sc,.18)),n.M('MULTIPLY',pap,.30)); n.P(Base_Color=c,Roughness=n.ramp(n.M('ADD',st,n.M('MULTIPLY',bld,-.3)),.3,.65,.28,.68),Subsurface_Weight=.35,Subsurface_Radius=(1.,.95,.85),Subsurface_Scale=.004,Specular_IOR_Level=.35,Normal=n.bump(h,.0016,.85)); M['eps']=n.m

    for q_ in(1,2):
        fish_tex(q_)
        n=NT(f'鱼皮{q_}'); uv=n.nd('TexCoord').outputs['UV']; a=n.N.new('ShaderNodeTexImage'); a.image=bpy.data.images[f'{P_}鱼_色{q_}']; b=n.N.new('ShaderNodeTexImage'); b.image=bpy.data.images[f'{P_}鱼_高{q_}']; [setattr(i,'extension','EXTEND') for i in(a,b)]; n.L.new(uv,a.inputs[0]); n.L.new(uv,b.inputs[0]); sl=n.noise(55,4,.6,dist=.6); sp=n.N.new('ShaderNodeSeparateXYZ'); n.L.new(uv,sp.inputs[0]); belly=n.ramp(sp.outputs[1],.25,.75)
        nb=n.bump(b.outputs[0],.00055,.9); film=n.bump(n.M('ADD',n.M('MULTIPLY',b.outputs[0],.35),n.M('ADD',n.noise(70,3),n.M('MULTIPLY',n.noise(330,3),.12))),.0011,.55)
        mot=n.noise(14,4,.6); hs=n.N.new('ShaderNodeHueSaturation'); n.L.new(a.outputs[0],hs.inputs['Color']); n.L.new(n.ramp(mot,.3,.7,.72,1.08),hs.inputs['Saturation']); n.L.new(n.ramp(n.noise(31,4,.6),.3,.7,.80,1.12),hs.inputs['Value']); n.P(Base_Color=hs.outputs[0],Metallic=n.ramp(belly,0.,1.,.10,.42),Roughness=n.ramp(sl,.3,.7,.24,.46),Subsurface_Weight=.22,Subsurface_Radius=(1.,.35,.22),Subsurface_Scale=.004,Normal=nb,Coat_Weight=n.ramp(sl,.30,.60,.55,1.),Coat_Roughness=n.ramp(sl,.35,.7,.03,.16),Coat_IOR=1.36,Coat_Normal=film,Anisotropic=.2); M[f'fish{q_}']=n.m
    n=NT('鱼鳍'); t=n.attr('t'); r=n.attr('ray'); c=n.mix(n.ramp(t,0.,.9),(.64,.15,.11),(.74,.34,.27)); c=n.mix(n.ramp(n.noise(60,4),.4,.7,0.,.5),c,(.36,.035,.03)); c=n.mix(n.ramp(t,.90,1.,0.,.35),c,(.22,.05,.045)); n.P(Base_Color=c,Roughness=.22,Coat_Weight=.7,Coat_Roughness=.06,Normal=n.bump(n.M('ADD',n.M('MULTIPLY',r,.8),n.noise(500,3)),.0004,.6)); tl=n.nd('BsdfTranslucent',Color=c); tp=n.nd('BsdfTransparent',Color=(.95,.72,.66)); x=n.N.new('ShaderNodeMixShader'); x.inputs[0].default_value=.42; n.L.new(n.b.outputs[0],x.inputs[1]); n.L.new(tl.outputs[0],x.inputs[2]); y=n.N.new('ShaderNodeMixShader'); n.L.new(n.M('MULTIPLY',n.ramp(t,.05,.7,.02,.34),n.M('SUBTRACT',1.,n.M('MULTIPLY',r,.6))),y.inputs[0]); n.L.new(x.outputs[0],y.inputs[1]); n.L.new(tp.outputs[0],y.inputs[2]); n.L.new(y.outputs[0],n.out.inputs['Surface']); M['fin']=n.m
    n=NT('鱼鳍条'); n.P(Base_Color=n.mix(n.noise(90,3),(.62,.18,.13),(.76,.42,.34)),Roughness=.3,Coat_Weight=.8,Coat_Roughness=.07,Subsurface_Weight=.3,Subsurface_Scale=.002); M['ray']=n.m
    n=NT('鱼虹膜'); r=n.attr('r'); c=n.mix(n.ramp(r,.44,.47),(.003,.003,.004),(.75,.50,.18)); c=n.mix(n.ramp(r,.49,.60),c,(.50,.045,.02)); c=n.mix(n.ramp(n.noise(420,4),.45,.7,0.,.6),c,n.mix(n.ramp(r,.44,.47),(.003,.003,.004),(.66,.22,.08))); c=n.mix(n.ramp(r,.86,.97),c,(.05,.01,.01)); n.P(Base_Color=c,Metallic=n.ramp(r,.45,.5,0.,.55),Roughness=.32,Normal=n.bump(n.noise(700,3),.0002,.5)); M['iris']=n.m
    n=NT('鱼角膜_水'); n.P(Base_Color=(1.,1.,1.),Roughness=.01,Transmission_Weight=1.,IOR=1.34); n.shadow_clear(n.b.outputs[0],(.97,.97,.97)); M['cornea']=n.m
    n=NT('湿标签纸'); wet=n.ramp(n.noise(26,5,.6,dist=.5),.46,.60); n.P(Base_Color=n.mix(wet,(.74,.73,.68),(.43,.42,.37)),Roughness=n.ramp(wet,0.,1.,.62,.24),Subsurface_Weight=.2,Subsurface_Scale=.001,Normal=n.bump(n.noise(260,4),.0003,.5)); M['paper']=n.m
    n=NT('标签油墨'); n.P(Base_Color=n.mix(n.ramp(n.noise(240,4,.65),.40,.72),(.025,.025,.028),(.30,.29,.28)),Roughness=.5); M['print']=n.m
    return M
_MN=dict(paper='湿标签纸',print='标签油墨',bwater='血水',eps='泡沫箱',fish1='鱼皮1',fish2='鱼皮2',fin='鱼鳍',ray='鱼鳍条',iris='鱼虹膜',cornea='鱼角膜_水')

def bits(M):
    import bmesh
    c=bpy.data.collections.get(P_+'冰形')
    if c: return c
    c=bpy.data.collections.new(P_+'冰形'); c.use_fake_user=True; R=np.random.default_rng(7); U=.010
    for i in range(18):
        flake=i%3==2; bm=bmesh.new(); ax=np.array((1.,R.uniform(.62,.95),R.uniform(.45,.85))) if not flake else np.array((1.15,R.uniform(.7,1.),R.uniform(.10,.17))); n=int(R.integers(9,16)) if not flake else 12
        for k in range(n):
            v=R.normal(size=3); v/=np.linalg.norm(v)
            if flake: a=k*2*math.pi/n*2+R.uniform(-.2,.2); q=R.uniform(.72,1.05); v=np.array((q*math.cos(a),q*math.sin(a),(-1)**(k>=n//2)*R.uniform(.7,1.)))
            bm.verts.new(v*ax*.55*(1 if flake else R.uniform(.82,1.08)))
        g=bmesh.ops.convex_hull(bm,input=bm.verts[:]); bmesh.ops.delete(bm,geom=[v for v in g['geom_interior'] if isinstance(v,bmesh.types.BMVert)],context='VERTS'); bmesh.ops.dissolve_limit(bm,angle_limit=.16,verts=bm.verts[:],edges=bm.edges[:])
        bmesh.ops.bevel(bm,geom=bm.edges[:],offset=.012 if flake else .035,segments=2,affect='EDGES',profile=.6,clamp_overlap=True); bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>4])
        if flake: bmesh.ops.subdivide_edges(bm,edges=[e for e in bm.edges if e.calc_length()>.25],cuts=2,use_grid_fill=True); bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>4])
        for v in bm.verts:
            p=v.co; n3=noise.noise(p*3+Vector((i*9,0,0))); v.co=p*(1+.07*n3)
            if flake: v.co.z+=.22*(p.x*p.x)-.05+.05*noise.noise(p*2.2+Vector((0,i*5,0)))
            v.co*=U
        me=bpy.data.meshes.new(f'{P_}冰形{i:02d}');
        for f in bm.faces: f.smooth=True
        if not flake and i%2==0:
            a=R.normal(size=3); a/=np.linalg.norm(a)
            for k in range(10):
                p=(a*R.uniform(-.33,.33)+R.normal(size=3)*.06)*ax*U; r=R.uniform(.010,.030)*U; q=bmesh.ops.create_icosphere(bm,subdivisions=1,radius=r,matrix=Matrix.Translation(Vector(p)))
                for f in {f for v in q['verts'] for f in v.link_faces}: f.material_index=1; f.smooth=True
        bm.to_mesh(me); bm.free(); me.materials.append(M['bit']); me.materials.append(M['bub'])
        try: me.set_sharp_from_angle(angle=.9)
        except Exception: pass
        o=bpy.data.objects.new(f'{P_}冰形{i:02d}',me); c.objects.link(o); o.location=(0,0,.1)
    return c
def drops(M):
    c=bpy.data.collections.get(P_+'水形')
    if c: return c
    c=bpy.data.collections.new(P_+'水形'); c.use_fake_user=True; R=random.Random(3)
    for i in range(4):
        n,m=20,9; V=[];
        for a in range(m):
            t=a/(m-1)*math.pi/2; r,z=math.cos(t)*(1 if a else .97),math.sin(t)
            for b in range(n):
                w=b/n*2*math.pi; x,y=r*math.cos(w),r*math.sin(w); k=1+.10*noise.noise(Vector((math.cos(w)*1.3+i*4,math.sin(w)*1.3,0)))
                if i>1 and y>0: y*=2.6; x*=1-.35*min(1,y/2.6)
                V.append((x*k*.001,y*k*.001,z*(.42 if i<2 else .5)*.001*(1 if i<2 or y<0 else 1-.55*min(1,y/2.6))))
        F=[(a*n+b,a*n+(b+1)%n,(a+1)*n+(b+1)%n,(a+1)*n+b) for a in range(m-1) for b in range(n)]; o=np_mesh(f'{P_}水形{i}',V,F,M['water'],c); o.location=(0,0,.1)
    return c

def scatter(name,Q,at,vec,col,root,src,mt=None):
    """render script"""
    me=bpy.data.meshes.new(name); me.vertices.add(len(Q[0])); me.vertices.foreach_set('co',np.asarray(Q[0],np.float32).ravel())
    for k,v in at.items():
        t='INT' if k=='idx' else 'FLOAT'; me.attributes.new(k,t,'POINT').data.foreach_set('value',np.asarray(v,np.int32 if k=='idx' else np.float32))
    for k,v in vec.items(): me.attributes.new(k,'FLOAT_VECTOR','POINT').data.foreach_set('vector',np.asarray(v,np.float32).ravel())
    o=bpy.data.objects.new(name,me); col.objects.link(o); K=len(Q)-1
    if K:
        o.shape_key_add(name='0')
        for k in range(K):
            s=o.shape_key_add(name=f'{k+1}'); s.data.foreach_set('co',np.asarray(Q[0]+Q[k+1]-Q[k],np.float32).ravel()); drive(s,'value',root,f'clamp(m*{K}-{k},0,1)' if K>1 else 'smoothstep(.30,.62,m)')
    g=bpy.data.node_groups.new(name,'GeometryNodeTree'); g.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry'); N=g.nodes; Lk=g.links; gi,go=N.new('NodeGroupInput'),N.new('NodeGroupOutput')
    def A(k,t): n=N.new('GeometryNodeInputNamedAttribute'); n.data_type=t; n.inputs['Name'].default_value=k; return n.outputs[0]
    ci=N.new('GeometryNodeCollectionInfo'); ci.inputs['Collection'].default_value=src; ci.inputs['Separate Children'].default_value=True; ci.inputs['Reset Children'].default_value=True
    ip=N.new('GeometryNodeInstanceOnPoints'); ip.inputs['Pick Instance'].default_value=True; Lk.new(gi.outputs[0],ip.inputs['Points']); Lk.new(ci.outputs[0],ip.inputs['Instance']); Lk.new(A('idx','INT'),ip.inputs['Instance Index'])
    va=N.new('ShaderNodeValue'); va.name='melt'; drive(va.outputs[0],'default_value',root,'smoothstep(.30,.62,m)',idb=g,path='nodes["melt"].outputs[0].default_value'); mu=N.new('ShaderNodeVectorMath'); mu.operation='MULTIPLY_ADD'; Lk.new(A('drot','FLOAT_VECTOR'),mu.inputs[0]); Lk.new(va.outputs[0],mu.inputs[1]); Lk.new(A('rot','FLOAT_VECTOR'),mu.inputs[2]); e=N.new('FunctionNodeEulerToRotation'); Lk.new(mu.outputs[0],e.inputs[0]); Lk.new(e.outputs[0],ip.inputs['Rotation']); Lk.new(A('scl','FLOAT_VECTOR'),ip.inputs['Scale']); Lk.new(ip.outputs[0],go.inputs[0])
    md=o.modifiers.new('撒','NODES'); md.node_group=g; return o
def drive(ob,prop,root,expr,idb=None,path=None):
    d=(idb.driver_add(path) if idb else ob.driver_add(prop)).driver; d.type='SCRIPTED'; v=d.variables.new(); v.name='m'; v.type='SINGLE_PROP'; v.targets[0].id=root; v.targets[0].data_path='["melt"]'; d.expression=expr
def eul(Z,Y):
    """render script"""
    out=[]
    for z,y in zip(Z,Y):
        z=Vector(z).normalized(); x=Vector(y).cross(z); x=x.normalized() if x.length>1e-6 else Vector((1,0,0)); out.append(Matrix((x,z.cross(x),z)).transposed().to_euler()[:])
    return np.array(out)

def rrect(hx,hy,r,n):
    """render script"""
    r=max(r,.0005); a,b=hx-r,hy-r; seg_=[('l',(a,-hy),(hx-0,0)) ]; S=[2*b,r*math.pi/2,2*a,r*math.pi/2]*2; tot=sum(S); P=[];Nn=[]
    for k in range(n):
        s=k/n*tot
        for q,Lq in enumerate(S):
            if s<Lq: break
            s-=Lq
        side=q//2; f=s/Lq
        if q%2==0: p,nn=[((hx,-b+s),(1,0)),((a-s,hy),(0,1)),((-hx,b-s),(-1,0)),((-a+s,-hy),(0,-1))][side]
        else: an=(side+f)*math.pi/2; cx,cy=[(a,b),(-a,b),(-a,-b),(a,-b)][side]; nn=(math.cos(an),math.sin(an)); p=(cx+r*nn[0],cy+r*nn[1])
        P.append(p);Nn.append(nn)
    return np.array(P),np.array(Nn)
DRAIN=(.205,.040,.0125)
def make_box(col,M):
    n=720; pr=[]
    line=lambda a,b,k:[tuple(a[i]+(b[i]-a[i])*q/k for i in range(5)) for q in range(k)]
    pr+=line((.20,0,.03,0,-1),(.012,0,.030,0,-1),6)+line((.012,0,.03,0,-1),(.004,.003,.034,.7,-.7),2)+line((.004,.003,.034,1,0),(0,.010,.036,1,0),2)+line((0,.010,.036,1,0),(0,HT-.004,.036,1,0),48)+line((0,HT-.004,.036,.7,.7),(.004,HT,.034,0,1),3)+line((.004,HT,.034,0,1),(.013,HT,.030,0,1),4)+line((.013,HT,.03,0,1),(.0145,HT-.008,.029,0,1),4)+line((.0145,HT-.008,.029,0,1),(TW-.003,HT-.008,.018,0,1),5)+line((TW-.003,HT-.008,.018,-.7,.7),(TW,HT-.011,.016,-1,0),2)+line((TW,HT-.011,.016,-1,0),(TW+.004,.034,.014,-1,0),34)+line((TW+.004,.034,.014,-.7,.7),(TW+.014,.026,.010,0,1),3)+[(TW+.014,.026,.010,0,1),(.20,.026,.01,0,1)]
    V=[];At={k:[] for k in('chip','dirt','blood')}
    for ins,z,r,no,nu in pr:
        p,nn=rrect(L/2-ins,W/2-ins,r,n); x,y=p.T; zz=np.full(n,z); wob=.0012*ns(x*5+z*3,y*5-z*4,60); out=np.abs(no)>.5; o_=np.sign(no) if out else 0
        hh=np.zeros(n)
        if no>.5:
            hh-=.013*(1-ss(.040,.052,np.abs(y)))*(np.abs(x)>L/2-.03)*ss(.105,.113,z)*(1-ss(.140,.148,z)); hh+=.0
            for sx in(-.27,-.09,.09,.27): hh-=.0030*(1-ss(.0035,.0065,np.abs(x-sx)))*(np.abs(y)>W/2-.03)*ss(.020,.030,z)*(1-ss(.176,.186,z))
        k1=fbm(x*22+z*9,y*22+z*23,61,3); near=ss(HT-.030,HT-.002,z); bad=ss(.20,.44,fbm(x*6.5+.3,y*6.5,62,2)+.16*k1)*near; crn=ss(.18,.40,fbm(x*9+z*13,y*9-z*11,63,3))*ss(.045,.0,np.minimum(L/2-abs(x),1)+np.minimum(W/2-abs(y),1))
        cut=np.clip(bad+.9*crn*(ins<.02),0,1); rough=.0011*fbm(x*230+z*170,y*230-z*190,64,2); d=(-.0060*cut+rough*cut*1.6+hh+wob)
        for bx,by,bz,br,bd in((-.40,-.21,.165,.030,.009),(.12,-.30,.205,.022,.007),(.34,-.30,.09,.024,.004),(-.17,-.30,.10,.019,.0035),(.40,.10,.05,.028,.006),(-.33,-.30,.03,.030,.008),(.05,-.30,.055,.012,.004),(.385,-.29,.21,.030,.012),(-.02,-.30,.217,.020,.008),(.27,-.30,.150,.015,.004),(-.08,-.30,.175,.010,.003),(.40,-.12,.19,.022,.007)):
            q=np.sqrt((x-bx)**2+(y-by)**2+(z-bz)**2)/br;
            if ins<.02: d=d-bd*(1-ss(.35,1.,q)); cut=np.maximum(cut,.55*(1-ss(.5,1.,q)))
        V.append(np.stack([x+nn[:,0]*(d*(no if abs(no)>.4 else 0)-(.003*cut if abs(no)<=.4 else 0)),y+nn[:,1]*(d*(no if abs(no)>.4 else 0)-(.003*cut if abs(no)<=.4 else 0)),zz+(d*1.1 if z>HT-.02 and nu>.4 else 0)],-1))
        dr=np.clip(.25+.6*ss(.10,.0,z)+.35*ss(HT-.03,HT,z)+.5*fbm(x*3+z*5,y*3-z*3,65,3),0,1); fr=(y<-W/2+.03); inn=no<-.4 or(ins>.0145 and nu>.4)
        b=.85*fr*np.exp(-((x-DRAIN[0]+.004*np.sin(z*160))/(.010+.10*max(0,DRAIN[1]-z)))**2)*(z<DRAIN[1]) if not inn else ss(.0,.5,fbm(x*8,y*8+z*4,66,3)+.35)*.75*np.ones(n)*(1-.6*ss(.17,.21,z))
        if not inn and no>.4:
            for sx,ln in((-.345,.11),(-.055,.16),(.018,.07),(.150,.13),(.335,.09)): b=np.maximum(b,.95*(y<-W/2+.03)*np.exp(-((x-sx-.004*np.sin(z*60+sx*40))/(.0045+.004*(z>HT-.02)))**2)*ss(HT-ln,HT-ln*.55,z))
        rim=ss(.35,.6,fbm(x*11,y*11,67,2))*.55*(z>HT-.05)*(no>.4 or nu>.4); At['chip'].append(cut); At['dirt'].append(dr); At['blood'].append(np.maximum(b,rim))
    V=np.array(V); m=len(V); vs=V.reshape(-1,3); c0,c1=len(vs),len(vs)+1; vs=np.concatenate([vs,[[0,0,.0],[0,0,.026]]]); i,j=np.meshgrid(np.arange(m-1),np.arange(n),indexing='ij'); k=(j+1)%n; F=np.stack([i*n+j,i*n+k,(i+1)*n+k,(i+1)*n+j],-1).reshape(-1,4)
    o=np_mesh(P_+'泡沫箱',vs,F,M['eps'],col,at={q:np.concatenate([np.ravel(v),[0,0]]) for q,v in At.items()})
    import bmesh; bm=bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table();
    for q in range(n): bm.faces.new((bm.verts[c0],bm.verts[(q+1)%n],bm.verts[q])); a=(m-1)*n; bm.faces.new((bm.verts[c1],bm.verts[a+q],bm.verts[a+(q+1)%n]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]); bm.to_mesh(o.data); bm.free(); o.data.polygons.foreach_set('use_smooth',[True]*len(o.data.polygons))
    c=lathe(P_+'钻头',[(0,-.05),(DRAIN[2]*1.12,-.05),(DRAIN[2],.0),(DRAIN[2],.05),(0,.05)],n=40); c.rotation_euler=(-math.pi/2,0,0); c.location=(DRAIN[0],-W/2+.012,DRAIN[1]); bpy.context.view_layer.update()
    b=o.modifiers.new('孔','BOOLEAN'); b.object=c; b.operation='DIFFERENCE'; b.solver='EXACT';
    if o.name not in bpy.context.view_layer.objects: bpy.context.scene.collection.objects.link(o); tmp=True
    else: tmp=False
    me=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); old=o.data; o.data=me; bpy.data.meshes.remove(old)
    if tmp: bpy.context.scene.collection.objects.unlink(o)
    bpy.data.objects.remove(c); return o

def label(col,M,w=.112,h=.074,cx=-.225,cz=.128):
    """render script"""
    f=lambda u,v: (u*1.0+cx,-W/2-.0006-.0005*(1+ns(u*70,v*50,90))-.0007*np.exp(-((u*.8+v*.6-.012)/.0035)**2)-.016*ss(.035,.075,u-v*.9-.008)**1.6,v+cz+.05*u+.004*ss(.035,.075,u-v*.9))
    u,v=np.meshgrid(np.linspace(-w/2,w/2,90),np.linspace(-h/2,h/2,60),indexing='ij'); O=[grid_mesh(P_+'标签',np.stack(np.broadcast_arrays(*f(u,v)),-1),M['paper'],col)]; V=[];F=[]
    def put(vs,fs): b=len(V); q=np.array(vs,float); x,y,z=f(q[:,0],q[:,1]); V.extend(zip(x,y-.00008,z)); F.extend([tuple(b+i for i in t) for t in fs])
    fn=bpy.data.fonts.load(ROOT+'/cluster/fonts/'+FONT,check_existing=True) if FONT else None
    for t,x,y,s in(('RED SNAPPER',-.050,.021,.0150),('WHOLE  /  ON ICE',-.050,.010,.0072),('2 PC',-.050,-.004,.0115),('NET 4.1 LB',-.015,-.004,.0115),('LOT 0417-B    STALL 31',-.050,-.0135,.0056)):
        c=bpy.data.curves.new('t','FONT'); c.body=t; c.size=s; c.resolution_u=3
        if fn: c.font=fn
        o=bpy.data.objects.new('t',c); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update(); me=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); me.calc_loop_triangles(); put([(q.co.x+x,q.co.y+y) for q in me.vertices],[t_.vertices[:] for t_ in me.loop_triangles]); bpy.data.objects.remove(o); bpy.data.curves.remove(c); bpy.data.meshes.remove(me)
    R=random.Random(4); x=-.050
    while x<.030:
        b=R.choice((.0005,.0005,.0010,.0015)); put([(x,-.032),(x+b,-.032),(x+b,-.019),(x,-.019)],[(0,1,2,3)]); x+=b+R.choice((.0005,.0008,.0013))
    me=bpy.data.meshes.new(P_+'标签字'); me.from_pydata(V,[],F); me.materials.append(M['print']); o=bpy.data.objects.new(P_+'标签字',me); col.objects.link(o); return O+[o]
def seep(col,M):
    """render script"""
    a=np.linspace(0,2*math.pi,97)[:-1]; q=np.linspace(.02,1,26); qq,aa=np.meshgrid(q,a,indexing='ij'); r=1+.34*ns(np.cos(aa)*1.5+4,np.sin(aa)*1.5,91)+.14*ns(np.cos(aa)*4,np.sin(aa)*4+3,92); X=DRAIN[0]+.012+.092*qq*r*np.cos(aa); Y=-W/2-.026+.043*qq*r*np.sin(aa); O=[grid_mesh(P_+'血水滩',np.stack([X,Y,.0002+.0016*(1-qq**5)**.6],-1),M['bwater'],col,closed=True)]
    t,b=np.meshgrid(np.linspace(0,1,40),np.linspace(-1,1,13),indexing='ij'); z=DRAIN[1]-DRAIN[2]*.92-t*(DRAIN[1]-DRAIN[2]-.0012); wd=.0042*(1-.55*np.sin(t*2.6))+.001*ns(t*6,t*0,93)+.004*ss(.75,1,t); x=DRAIN[0]+.0028*ns(t*3,t*0+2,94)+wd*b; O.append(grid_mesh(P_+'血水道',np.stack([x,-W/2+.001-.0022*np.sqrt(np.maximum(1-b*b,0)),z],-1),M['bwater'],col)); return O

def make(loc=(0,0,0),rot=0,melt=0.,**kw):
    col=kw.get('col') or bpy.context.scene.collection; M=mats(); R=np.random.default_rng(19)
    root=bpy.data.objects.new(P_+'根',None); root.empty_display_size=.1; col.objects.link(root); root['melt']=0.; root.id_properties_ui('melt').update(min=0.,max=1.,soft_min=0.,soft_max=1.); O=[make_box(col,M)]+label(col,M)+(seep(col,M) if kw.get('puddle',True) else [])

    def axis(half,c,hw):
        a=[np.arange(-half,c-hw,.0032),np.arange(c-hw,c+hw,.00100),np.arange(c+hw,half,.0032),[half]]; return np.concatenate(a)
    gx,gy=axis(IX-.001,GC[0],.112),axis(IY-.001,GC[1]-.004,.086); x,y=np.meshgrid(gx,gy,indexing='ij'); h,S,s,u,v=H_(x,y); oil=np.zeros_like(x)
    n1=fbm(u*.07,v*.07,70,4); oil+=S*np.clip(.55*np.exp(-((v+24)/5)**2)*(u<186)+.9*np.exp(-(((u-88)/26)**2+((v+9)/8)**2))+.7*np.exp(-(((u-3)/10)**2+((v+12)/9)**2))+.6*np.exp(-(((u-190)/12)**2+((v+16)/12)**2))+.35*np.exp(-(((u-104)/9)**2+((v+46)/12)**2)),0,1)*ss(-.35,.35,n1); oil+=.75*(1-S)*np.exp(-(((u+9)/13)**2+((v+17)/8)**2))*ss(-.1,.4,n1)+.5*(1-S)*np.exp(-((s-2)/3)**2)*ss(.12,.5,fbm(u*.05,v*.05,71,3))
    oil+=.85*np.exp(-((s+2.2)/1.7)**2)*ss(-.20,.30,fbm(u*.045,v*.045,72,3)+.10); oil+=.45*S*ss(.05,.45,fbm(u*.06,v*.06,73,4))*(v<-36)
    bl=np.zeros_like(x);
    for F in FISH: uu,vv=f_loc(F,x,y); t,b,w=prof(uu); e=np.maximum(np.maximum(b-vv,vv-t),np.maximum(-uu,uu-380)); bl=np.maximum(bl,np.exp(-np.maximum(e,0)/16)*(.08+.75*np.exp(-((uu-105)/60)**2)*(vv<0)))
    ed=np.minimum(IX-np.abs(x),IY-np.abs(y)); deep=np.clip(S*(.55+.45*ss(9,17,gun_depth(u,v)))+.55*np.exp(-ed/.012),0,1)
    ice=grid_mesh(P_+'冰面',np.stack([x,y,h],-1),M['ice'],col,at={'cav':1-ss(0,9,s),'oil':np.clip(oil,0,1),'deep':deep,'blood':np.clip(bl,0,1)*.8}); O.append(ice)
    h1=H_(x,y,1.)[0]; ice.shape_key_add(name='0'); k=ice.shape_key_add(name='化'); k.data.foreach_set('co',np.stack([x,y,h1],-1).astype(np.float32).ravel()); drive(k,'value',root,'.35*m+.65*smoothstep(.30,.62,m)')
    for F in FISH: O+=make_fish(F,col,M)

    n=int(kw.get('n',15000)); px,py=R.uniform(-IX+.004,IX-.004,n*2),R.uniform(-IY+.004,IY-.004,n*2); sz=np.clip(R.lognormal(-.20,.50,n*2),.28,3.1)*10; lay=R.uniform(0,1,n*2); H,S,s,u,v=H_(px,py); keep=s>sz*.42+2.0; onf=np.full(n*2,-9.); inf=np.zeros(n*2); finz=np.zeros(n*2)
    for F in FISH:
        uu,vv=f_loc(F,px,py); t,b,w=prof(uu); ins=np.minimum(np.minimum(vv-b,t-vv),np.minimum(uu,372-uu)); creep=2+15*ss(-.05,.45,fbm(uu*.045,vv*.045,84,3))*ss(95,125,uu); keep&=ins<creep; onf=np.where(ins>-2,np.maximum(onf,f_world(F,uu,np.clip(vv,b+1,t-1),f_top(F,uu,np.clip(vv,b+1,t-1)))[...,2]),onf); inf=np.maximum(inf,np.exp(-np.abs(ins)/9)*(ins<4)); finz=np.maximum(finz,(sdf(uu,vv,[(108,55),(120,100),(240,100),(330,50),(365,25),(430,68),(462,66),(436,0),(462,-66),(430,-68),(365,-25),(330,-40),(250,-75),(195,-95),(120,-68)])<0)*1.)
    q=np.flatnonzero(keep)[:n]; px,py,sz,lay,H,s,inf,finz,onf=[a[q] for a in(px,py,sz,lay,H,s,inf,finz,onf)]; n=len(q); near=1-ss(2,24,s); sz=sz*(1-.42*near)
    up=(-.95+1.35*lay)*sz*.5; up=up-near*sz*.24-finz*(sz*.30+1.2)+inf*2.5; ed=np.minimum(IX-np.abs(px),IY-np.abs(py)); lim=np.minimum(sz*.62/1000,.016); px=np.where(IX-np.abs(px)<lim,np.sign(px)*(IX-lim),px); py=np.where(IY-np.abs(py)<lim,np.sign(py)*(IY-lim),py); gz=np.zeros(n)
    for a,b,p1,p2,an in GLZ: c_,s_=math.cos(an),math.sin(an); gz=np.maximum(gz,1-ss(.75,1.1,np.hypot(((px-a)*c_+(py-b)*s_)/p1,(-(px-a)*s_+(py-b)*c_)/p2)))
    pz=np.maximum(H+(up-gz*(sz*.30+1.))/1000,onf+sz*.12/1000)
    rot_=R.uniform(-math.pi,math.pi,(n,3)); idx=R.integers(0,18,n); fl=idx%3==2; rot_[fl,:2]*=.28; rot_[near>.5,:2]*=.5; sc=(sz/10)[:,None]*R.uniform(.85,1.15,(n,3)); sc[fl]*=1.25
    milk=np.clip(R.beta(1.5,1.5,n)+.25*near-.3*np.exp(-ed/.02),.04,.95); dp=np.clip(.75-lay*1.05+.35*np.exp(-ed/.02),0,.8); cl_=np.argsort(-(sz+8*lay)*(sz>17)*(lay>.55)*(gz<.2))[:70]; milk[cl_]=0.; dp[cl_]=0.; pz[cl_]+=sz[cl_]*.10/1000; bb=np.zeros(n)
    for F in FISH: uu,vv=f_loc(F,px,py); t,b,w=prof(uu); e=np.maximum(np.maximum(b-vv,vv-t),np.maximum(-uu,uu-380)); bb=np.maximum(bb,np.exp(-np.maximum(e,0)/14)*(.0+.62*np.exp(-((uu-105)/55)**2)*(vv<0))*R.uniform(.1,1.,n)**1.5)
    Q=np.stack([px,py,pz],-1); Q1=Q.copy(); dr=np.zeros((n,3)); uu,vv=g_uv(px,py); r=np.hypot((uu-COL[0])/12,(vv-COL[1])/15); fall=(r<1.)&(s<17); w=(1-ss(.5,1.,r))*fall; tx,ty=g_xy(uu-(9+13*w)*1.0*fall,vv+R.uniform(-5,3,n)); Q1[fall,0]=tx[fall]; Q1[fall,1]=ty[fall]; Q1[fall,2]=H_(tx,ty,1.)[0][fall]+sz[fall]*.32/1000; dr[fall]=R.uniform(-1.6,1.6,(int(fall.sum()),3)); sh=near*(1-fall); Q1[:,2]-=sh*.0012
    O.append(scatter(P_+'碎冰粒',[Q,Q1],dict(idx=idx,milk=milk,deep=dp,blood=bb),dict(rot=rot_,drot=dr,scl=sc),col,root,bits(M)))

    m=230; Fi=R.integers(0,2,m); a,b=R.uniform(20,350,m),np.zeros(m); Qs=np.zeros((m,3)); z0=R.uniform(3,7.5,m)*R.choice((.7,1,1.5),m)
    for i,F in enumerate(FISH): t,bo,w=prof(a); zz=(t+bo)/2+(t-bo)/2*R.uniform(-.85,.85,m); ey=np.hypot(a-EYE[0],zz-EYE[1])<20; a2=np.where(ey,a+120,a); Qi=f_world(F,a2,zz,f_top(F,a2,zz)+z0*.22); Qs[Fi==i]=Qi[Fi==i]
    pu,pv=R.uniform(20,175,26),R.uniform(-22,-3,26); pu[14:],pv[14:]=R.uniform(150,176,12),R.uniform(-128,-70,12); X,Y=g_xy(pu,pv); zc=R.uniform(1.5,4,26); Qs=np.concatenate([Qs,np.stack([X,Y,H_(X,Y)[0]+zc*.25/1000],-1)]); z0=np.concatenate([z0,zc]); m=len(z0)
    bu=[];bs=[]
    for a,b,q in BITE: k=11; w=R.uniform(0,1,k); ix,iy=(0,-1) if b>0 else((1,.1) if a>50 else (.3,1)); bu.append(np.stack([a+ix*(1+13*w)+R.normal(size=k)*4,b+iy*(1+13*w)+R.normal(size=k)*2.5],-1)); bs.append(R.uniform(4,10.5,k)*(1-.35*w))
    bu,bs=np.concatenate(bu),np.concatenate(bs); X,Y=g_xy(bu[:,0],bu[:,1]); Qs=np.concatenate([Qs,np.stack([X,Y,H_(X,Y)[0]+bs*.24/1000],-1)]); z0=np.concatenate([z0,bs])
    bc=np.array([(-.06,.19),(-.03,.215),(-.09,.21),(.10,-.19),(.13,-.215),(.085,-.18),(-.12,-.20),(.02,.18),(-.115,.07),(.06,.23),(.135,.03),(-.02,-.235),(.035,-.125),(-.13,-.06),(.125,-.14),(.05,.135)]); bs=R.uniform(22,38,len(bc)); Qs=np.concatenate([Qs,np.stack([bc[:,0],bc[:,1],H_(bc[:,0],bc[:,1])[0]+bs*.16/1000],-1)]); z0=np.concatenate([z0,bs])
    for a,b,p1,p2,an in GLZ:
        q,t_=np.meshgrid(np.linspace(.02,1.12,40),np.linspace(0,2*math.pi,97)[:-1],indexing='ij'); k=q*(1+.24*ns(np.cos(t_)*1.6+a*50,np.sin(t_)*1.6,86)+.08*ns(np.cos(t_)*5,np.sin(t_)*5+b*40,87)); c_,s_=math.cos(an),math.sin(an); X=np.clip(a+k*(p1*np.cos(t_)*c_-p2*np.sin(t_)*s_),-IX+.001,IX-.001); Y=np.clip(b+k*(p1*np.cos(t_)*s_+p2*np.sin(t_)*c_),-IY+.001,IY-.001); O.append(grid_mesh(P_+'冻冰',np.stack([X,Y,big(X,Y)+.0050*(1-ss(.70,1.1,q)*2.3)+.0011*fbm(X*55,Y*55,88,2)],-1),M['glaze'],col,closed=True))
    rp,_=rrect(L/2-.008,W/2-.008,.03,400); ri=R.integers(0,400,70); zc=R.uniform(1.8,7,70); Qs=np.concatenate([Qs,np.stack([rp[ri,0],rp[ri,1],HT-.001+zc*.22/1000],-1)]); z0=np.concatenate([z0,zc]); m=len(z0)
    O.append(scatter(P_+'碎冰渣',[Qs],dict(idx=R.integers(0,18,m),milk=np.where(z0>17,0.,R.uniform(.05,.5,m)),deep=np.zeros(m),blood=np.zeros(m)),dict(rot=R.uniform(-3,3,(m,3))*np.array((.35,.35,1)),drot=np.zeros((m,3)),scl=np.repeat(z0[:,None]/10,3,1)),col,root,bits(M)))

    K=8; D=[[] for _ in range(K+1)]; Z,Y_,sc_,id_=[],[],[],[]
    def slip(r):
        t=np.sort(r.uniform(0,1,3)); f=np.linspace(0,1,K+1); return sum(ss(a-.09,a+.09,f) for a in t)/3
    for i in range(330):
        side=0 if i<190 else int(R.integers(1,4)); a=R.uniform(-1,1); z=R.uniform(.015,.205); run=i%9==0; g=slip(R)*R.uniform(.03,.10)*run
        for k in range(K+1): zz=max(.008,z-g[k]) if run else z; D[k].append([(a*.36,-W/2-.0004,zz),(a*.36,W/2+.0004,zz),(L/2+.0004,a*.26,zz),(-L/2-.0004,a*.26,zz)][side])
        Z.append([(0,-1,0),(0,1,0),(1,0,0),(-1,0,0)][side]); Y_.append((0,0,1)); q=R.uniform(.9,1.6) if run else R.uniform(.35,1.5)*R.uniform(.5,1); sc_.append((q,q,q)); id_.append(2+i%2 if run else i%2)
    for i in range(420):
        F=FISH[i%2]; a=R.uniform(15,350); t,b,w=[float(q) for q in prof(a)]; f=R.uniform(-.8,.8); run=i%10==0; f=abs(f)*-1 if run else f; g=slip(R)*.42*run; P0=[]
        if abs(a-EYE[0])<17 and abs((t+b)/2+(t-b)/2*f-EYE[1])<17: a+=100; t,b,w=[float(q) for q in prof(a)]
        for k in range(K+1): zz=(t+b)/2+(t-b)/2*max(-.97,f-g[k]*.6); P0.append(f_world(F,np.array(a),np.array(zz),f_top(F,a,zz)+.4)); D[k].append(P0[-1])
        zz=(t+b)/2+(t-b)/2*f; p=[f_world(F,np.array(a+da),np.array(zz+dz),f_top(F,a+da,zz+dz)) for da,dz in((0,0),(2,0),(0,2))]; nn=np.cross(p[1]-p[0],p[2]-p[0]); Z.append(nn*np.sign(nn[2])); Y_.append(p[2]-p[0]); q=R.uniform(.5,1.9)*R.uniform(.5,1); sc_.append((q,q,q)); id_.append(2 if run else i%2)
    for i in range(70):
        uu,vv=[(R.uniform(12,165),0),(R.uniform(12,72),-36.5),(0,R.uniform(-22,-3)),(133+R.uniform(0,12),None),(180+R.uniform(0,9),None)][i%5];
        if vv is None: vv=-60-(uu-124)*3.4 if uu<150 else -75-(uu-180)*4
        nx,ny=[(0,-1),(0,1),(1,0),(.95,.3),(-.95,-.25)][i%5]; g=slip(R); d0=R.uniform(-.6,.6)
        for k in range(K+1): q=d0+3.0*g[k]; X,Y=g_xy(uu+nx*q,vv+ny*q); D[k].append((float(X),float(Y),float(H_(np.array(X),np.array(Y))[0])+.0003))
        c,s_=math.cos(GA),math.sin(GA); w=(nx*c-ny*s_,nx*s_+ny*c); Z.append((w[0],w[1],.45)); Y_.append((-w[0]*.4,-w[1]*.4,1)); q=R.uniform(.55,1.25); sc_.append((q,q,q)); id_.append(2+i%2)
    D=[np.array(d,float) for d in D]; m=len(Z); O.append(scatter(P_+'水珠',D,dict(idx=np.array(id_)),dict(rot=eul(Z,Y_),drot=np.zeros((m,3)),scl=np.array(sc_)),col,root,drops(M)))

    gu,gv=np.meshgrid(np.linspace(-6,210,109),np.linspace(-146,10,79),indexing='ij'); X,Y=g_xy(gu,gv); lv=float(H0(*GC))-.0158; w=np.stack([X,Y,np.full_like(X,lv)+.00012*ns(gu*.12,gv*.12,80)],-1); o=grid_mesh(P_+'坑底水',w,M['water'],col); O.append(o);
    d=o.driver_add('location',2).driver; d.type='SCRIPTED'; q=d.variables.new(); q.name='m'; q.targets[0].id=root; q.targets[0].data_path='["melt"]'; d.expression='.0045*m'
    for o in O: o.parent=root
    a=lambda F:f_world(F,np.array(float(EYE[0])),np.array(float(EYE[1])),f_top(F,EYE[0],EYE[1])+3.); root['eye_a'],root['eye_b']=[tuple(map(float,a(F))) for F in FISH]; root['pit']=(*GC,float(H0(*GC))); X,Y=g_xy(*COL); root['collapse']=(float(X),float(Y),float(H0(X,Y)))
    root.location=loc; root.rotation_euler=(0,0,rot)
    if isinstance(melt,(list,tuple)):
        for f,v_ in melt: root['melt']=float(v_); root.keyframe_insert('["melt"]',frame=f)
    else: root['melt']=float(melt)
    root.update_tag(); return root
