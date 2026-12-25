"""render script"""
import math, os, sys
import numpy as np
try: import bpy; from mathutils import Vector, Matrix
except ImportError: bpy=None
LIB=os.path.dirname(os.path.abspath(__file__)); BLEND=os.path.join(os.path.dirname(LIB),'sets','s02_handle.blend')
sp=lambda x:np.logaddexp(0,x)
def S(x): x=np.clip(x,0,1); return x*x*(3-2*x)
NO=dict(benz=0,esc2=1,esc=2,hearse=3)

CAR=dict(
 benz=dict(root='BENZ_ROOT',at=(.8935,-.060,.925),s0=-.012,prof=((-.30,.035,.03),(-.125,-.030,.02),(-.057,-.56,.0045),(.045,-.15,.018),(.100,-.5,.006)),seam=.166,lean=(.010,.06),
   belt=.113,kb=0,glass=-.50,L=.228,H=.0135,W=.034,n=2.5,cut=.835,dish=(.074,.034,.0165),strip=(-.0025,.0026),skin='bar',flake=.8,col=(.0045,.0055,.008),dust=.5,grime=1.0),
 esc2=dict(root='ESC2',at=(.9785,-.150,1.220),s0=-.03,prof=((-.36,.045,.02),(-.10,-.035,.02),(-.052,-.235,.006),(.040,.06,.012),(.086,-.65,.005)),seam=.215,lean=(-.015,.05),
   belt=.106,kb=.0,glass=-.29,L=.272,H=.0190,W=.041,n=4.2,cut=.86,dish=(.088,.041,.020),strip=None,skin='chrome',flake=.5,col=(.006,.006,.007),dust=.7,grime=1.1),
 esc=dict(root='ESC',at=(.9785,-.144,1.213),s0=-.03,prof=((-.36,.045,.02),(-.10,-.035,.02),(-.052,-.235,.006),(.040,.06,.012),(.086,-.65,.005)),seam=.215,lean=(-.015,.05),
   belt=.106,kb=.0,glass=-.29,L=.262,H=.0205,W=.039,n=5.0,cut=.80,plate=(.148,.043),dn=5.0,dish=(.080,.034,.024),strip=None,skin='grain',key='cap',flake=0,col=(.0045,.0042,.0042),dust=1.1,grime=1.3),
 hearse=dict(root='HEARSE_ROOT',door='DOOR_FL',at=(.9185,.090,1.080),s0=.10,prof=((-.37,-.24,.012),(-.31,.13,.012),(-.20,-.06,.03),(-.10,-.20,.02),(-.020,-.14,.02),(.040,-.42,.010)),seam=.2145,lean=(0,0),
   belt=.110,kb=.045,glass=-.37,L=.200,H=.0112,W=.036,n=1.75,cut=None,dish=(.064,.031,.015),strip=None,skin='chrome',key='door',flake=0,col=(.0030,.0030,.0034),dust=.3,grime=.8))
U0,U1,V0=-.62,.52,-.43
class C_: pass
def car(name):
    c=C_(); c.name=name; c.i=NO[name]; c.key=None; c.door=None; c.plate=None; c.dn=2.5; c.__dict__.update(CAR[name])
    def raw(v):
        w=c.s0*v
        for v0,d,k in c.prof: w=w+d*k*sp((v-v0)/k)
        return w
    z=raw(np.zeros(1))[0]; c.base=lambda u,v:raw(np.asarray(v,float))-z-.030*np.asarray(u,float)**2
    c.slope=float((raw(np.array([.008]))-raw(np.array([-.008])))[0]/.016); c.tilt=math.atan(-c.slope)
    a,b,d=c.dish
    def dish(u,v): r=(np.abs((u+.004)/a)**c.dn+np.abs(v/b)**c.dn)**(1/c.dn); return -d*S((1-r)/(.55 if c.dn<3 else .26))
    c.w=lambda u,v:c.base(u,v)+dish(np.asarray(u,float),np.asarray(v,float))
    c.vb=lambda u:c.belt+c.kb*np.asarray(u,float)
    c.warp=lambda v:c.lean[0]*np.asarray(v,float)+c.lean[1]*np.asarray(v,float)**2
    return c
def normals(c,u,v,e=.0008):
    n=np.stack([np.ones_like(u),-(c.w(u+e,v)-c.w(u-e,v))/(2*e),-(c.w(u,v+e)-c.w(u,v-e))/(2*e)],-1); return n/np.linalg.norm(n,axis=-1,keepdims=True)
def wavy(x,seed,sc):
    R=np.random.default_rng(seed); k=R.random(4096); q=(np.asarray(x,float)/sc+1000.); i=np.floor(q).astype(int); f=S(q-i); return k[i%4096]*(1-f)+k[(i+1)%4096]*f

def drops(c):
    R=np.random.default_rng(100+c.i); out=[]; runs=[]; grid={}
    def free(u,v,r):
        i,j=int(u//.012),int(v//.012)
        return all((q[0]-u)**2+(q[1]-v)**2>=(q[2]+r)**2*1.15 for a in range(i-1,i+2) for b in range(j-1,j+2) for q in grid.get((a,b),()))
    def add(u,v,r,t): out.append((u,v,r,t)); grid.setdefault((int(u//.012),int(v//.012)),[]).append((u,v,r))
    for k in range(13):
        u0=R.uniform(-.34,.36); v0=R.choice([c.belt-.012,-.026,-.06,R.uniform(-.2,.05)]); L=R.uniform(.03,.20); r=R.uniform(.0016,.0025)
        if abs(u0-c.seam)<.014: continue
        n=int(L/.0015); mm=np.cumsum(R.normal(0,.00022,n)); mm=np.convolve(mm,np.ones(7)/7,'same'); path=np.stack([u0+mm,v0-np.arange(n)*.0015],-1); runs.append((path,r)); add(path[-1,0],path[-1,1],r,2.6)
        for q in range(3,n-4):
            if R.random()<.10: add(path[q,0]+R.normal(0,.0003),path[q,1],r*R.uniform(.18,.5),R.uniform(1,1.7))
    tr=np.concatenate([p for p,_ in runs]); f=R.uniform(0,9,(6,2))
    def patch(u,v): return sum(math.sin(u*(14+9*k)*math.cos(f[k,0])+v*(14+9*k)*math.sin(f[k,0])+f[k,1]) for k in range(6))/6
    for big,num in((1,24),(0,2100)):
        for _ in range(num*3):
            u,v=R.uniform(-.42,.46),R.uniform(-.33,c.belt-.006); r=float(np.clip((.0022 if big else .00058)*math.exp(R.normal(0,.28 if big else .58)),.00020,.0032))
            if not big and patch(u,v)+R.uniform(-.5,.5)<-.06: continue
            if abs(u-c.seam-c.warp(v))<r+.0055 or not free(u,v,r): continue
            if c.plate and abs(u)<c.plate[0]+.004 and abs(v)<c.plate[1]+.004: continue
            if np.hypot(u/c.dish[0],v/c.dish[1])<1.05 and R.random()<.75: continue
            if np.min((tr[:,0]-u)**2+(tr[:,1]-v)**2)<(.0024+r)**2: continue
            add(u,v,r,1+max(0,r-.0011)*R.uniform(120,420)); num-=1
            if num<=0: break
    return np.array(out),runs

TEX,TU,TV,TN=.60,-.30,-.42,4096; FINE=.00085; FH=.0006
def textures(name,out):
    from scipy import ndimage as ni; from PIL import Image
    c=car(name); R=np.random.default_rng(7+c.i); N=TN; px=TEX/N; G=np.zeros((N,N),'f4'); Sa=np.zeros((N,N),'f4'); B=np.zeros((N,N),'f4')
    def noise(sz):
        n=max(3,int(TEX/sz)+3); a=ni.zoom(R.random((n,n)).astype('f4'),N/(n-2.0),order=3)[:N,:N]; return np.pad(a,((0,N-a.shape[0]),(0,N-a.shape[1])),'edge')
    big=noise(.07)*.6+noise(.02)*.4; mid=noise(.006)*.6+noise(.0022)*.4; where=S((noise(.11)*.7+noise(.035)*.3-.50)/.22); fine=ni.gaussian_filter(R.random((N,N)).astype('f4'),.9); fine=(fine-fine.mean())/fine.std()
    def patch(u,v,r):
        i0,i1=max(0,int((u-r-TU)/px)),min(N,int((u+r-TU)/px)+1); j0,j1=max(0,int((v-r-TV)/px)),min(N,int((v+r-TV)/px)+1)
        if i1-i0<3 or j1-j0<3: return None
        jj,ii=np.mgrid[j0:j1,i0:i1]; return (slice(j0,j1),slice(i0,i1)),ii*px+TU-u,jj*px+TV-v
    def streaks(s): a=ni.gaussian_filter1d(R.random(4096),s); return (a-a.min())/np.ptp(a)
    def finger(u,v,ang,size=1.0,drag=0.0,p=1.0):
        q=patch(u,v,.018*size+drag)
        if not q: return
        sl,du,dv=q; a=math.cos(ang)*du+math.sin(ang)*dv; b=-math.sin(ang)*du+math.cos(ang)*dv; a0=a.copy()
        if drag: a=np.where(a<0,a,np.maximum(0,a-drag))
        m=S((1.0-(a/(.0105*size))**2-(b/(.0072*size))**2)/.35); cu,cv=R.uniform(-.003,.003),R.uniform(-.002,.002); th=np.arctan2(b-cv,a-cu); rr=np.hypot((a-cu)*.75,b-cv)+.0004*np.sin(th*2+R.uniform(0,6))+.0005*(mid[sl]-.5)
        ridge=.5+.5*np.sin(2*np.pi*rr/.00052); press=S((big[sl]*.5+mid[sl]*.9-.35)/.5)
        if drag: st=streaks(1.2); m=m*np.where(a0>0,np.clip(1-a0/(drag+.01),0,1)*(.25+.9*st[np.clip((b/px+2048).astype(int),0,4095)]),1); ridge=np.where(a0>0,1,ridge)
        G[sl]=np.maximum(G[sl],(m*p*(.18+.82*ridge)*(.35+.65*press)).astype('f4'))
    a,b,_=c.dish; g=c.grime
    for k in range(int(7*g)): finger(R.uniform(-a,a),R.choice([1,1,-1])*R.uniform(b*.9,b*1.5),R.uniform(1.1,2.0),R.uniform(.85,1.15),0,R.uniform(.35,.9))
    for k in range(int(5*g)): finger(R.uniform(-a*.8,a*.8),R.uniform(-b*.2,b*.7),R.uniform(1.2,1.9),1,R.uniform(.012,.04),R.uniform(.4,.8))
    for k in range(int(5*g)): finger(c.seam-R.uniform(.008,.05),R.uniform(-.13,.09),R.uniform(-.5,.9),R.uniform(.9,1.2),0 if R.random()<.6 else R.uniform(.01,.03),R.uniform(.3,.75))
    for k in range(int(4*g)):
        q=patch(R.uniform(-.2,.2),R.uniform(-.16,.09),.07)
        if not q: continue
        sl,du,dv=q; t=R.uniform(-.5,.5); x=math.cos(t)*du+math.sin(t)*dv+.6*dv**2/.05; y=-math.sin(t)*du+math.cos(t)*dv; st=streaks(2.5)
        G[sl]=np.maximum(G[sl],(.42*S((1-(x/.06)**2-(y/.02)**2)/.7)*st[np.clip((y/px*.8+2048).astype(int),0,4095)]).astype('f4'))
    D_,runs=drops(c)
    for k in range(int(1500*c.dust)):
        u,v=R.uniform(-.3,.3),R.uniform(-.42,.18); wh=where[min(N-1,int((v-TV)/px)),min(N-1,int((u-TU)/px))]
        if R.random()>wh: continue
        r=float(np.clip(.0010*math.exp(R.normal(0,.6)),.0003,.0045)); q=patch(u,v,r*1.6)
        if not q: continue
        sl,du,dv=q; th=np.arctan2(dv,du); rr=np.hypot(du,dv)/(r*(1+.12*np.sin(2*th+R.uniform(0,6))+.09*np.sin(3*th+R.uniform(0,6)))); wd=max(.09,.00013/r)
        e=np.exp(-((rr-1)/wd)**2)*np.clip(.6-.5*np.sin(th)+.5*(mid[sl]-.5),0,1)+.10*(rr<1); Sa[sl]=np.maximum(Sa[sl],(e*R.uniform(.05,.42)*S((mid[sl]-.2)/.5)).astype('f4'))
    for k in range(3+int(7*c.dust)):
        u0,v0=R.uniform(-.3,.3),R.choice([c.belt-.01,-.02,-.06,R.uniform(-.3,.1)]); L=R.uniform(.02,.22)*R.uniform(.4,1); n=int(L/px/2); wdt=R.uniform(.0006,.0022); x=u0+np.cumsum(R.normal(0,.00007,n)); amp=R.uniform(.08,.50); br=wavy(np.arange(n)*2*px,int(R.integers(9999)),.012)
        for q in range(n):
            j=int((v0-q*2*px-TV)/px); i=(x[q]-TU)/px; h=int(wdt*2/px)
            if j<1 or j>=N-1 or i<h+1 or i>N-h-2: continue
            ii=np.arange(int(i)-h,int(i)+h+1); d=np.abs(ii-i)*px/wdt; Sa[j:j+2,ii]=np.maximum(Sa[j:j+2,ii],np.exp(-((d-.8)/.22)**2)*amp*min(1,(n-q)/20)*(.15+.85*q/n)*S((br[q]-.25)/.4)); B[j:j+2,ii]=np.maximum(B[j:j+2,ii],.5*(d<.7))
    for path,r in runs:
        ii=((path[:,0]-TU)/px).astype(int); jj=((path[:,1]-TV)/px).astype(int); h=int(r*.95/px); n=int(.0015/px)+2
        for i,j in zip(ii,jj):
            if h<i<N-h-1 and n<j<N-n: B[j-n:j+1,i-h:i+h+1]=1
    B=ni.gaussian_filter(B,1.6); Sa*=1-.9*B; G*=1-.6*B; Sa=np.clip(Sa*(1+.35*fine),0,1); G=np.clip(G*(1+.22*fine),0,1)
    H=np.zeros((N,N),'f4')
    for u,v,rd,_ in D_:
        if rd<FINE:
            q=patch(u,v,rd*1.4)
            if q: sl,du,dv=q; th=np.arctan2(dv,du); e=np.hypot(du,dv)/(rd*(1+.07*np.cos(2*th+rd*9e4)+.05*np.cos(3*th+rd*5e4))); H[sl]=np.maximum(H[sl],(rd*.56*np.clip(1-e**2,0,1)**.62).astype('f4'))
    os.makedirs(out,exist_ok=True); Image.fromarray((np.clip(H/FH,0,1)[::-1]*255).astype('u1')).save(f'{out}/hd_{name}_d.png',optimize=True); Image.fromarray((np.stack([G,Sa,B],-1)[::-1]*255).astype('u1')).save(f'{out}/hd_{name}.jpg',quality=84,subsampling=0)
    print('tex',name,'grease',round(float(G.mean()),4),'salt',round(float(Sa.mean()),4),'clean',round(float(B.mean()),4))
    if name=='benz':
        px=.30/N; n=int(.075/px); G=np.zeros((N,N),'f4')
        for k in range(26):
            u,v=R.uniform(.02,.28),R.uniform(.012,.065); ang=R.uniform(1.0,2.1); i0,j0=int(u/px),int(v/px); r=int(.013/px); sl=(slice(max(0,j0-r),min(N,j0+r)),slice(max(0,i0-r),min(N,i0+r))); jj,ii=np.mgrid[sl]; du,dv=ii*px-u,jj*px-v
            a=math.cos(ang)*du+math.sin(ang)*dv; b=-math.sin(ang)*du+math.cos(ang)*dv; m=S((1-(a/.010)**2-(b/.007)**2)/.35); rr=np.hypot(a*.75,b)+.0004*np.sin(2*np.arctan2(b,a)+k); smear=R.random()<.45
            G[sl]=np.maximum(G[sl],(m*R.uniform(.3,.95)*(.7 if smear else (.2+.8*(.5+.5*np.sin(2*np.pi*rr/.0005))))*(.3+.7*S((mid[sl]-.25)/.5))).astype('f4'))
        G=np.clip(G[:n]*(1+.25*fine[:n]),0,1); sc=ni.gaussian_filter1d(R.random((n,N)).astype('f4'),60,axis=1); sc=ni.gaussian_filter(sc,(.6,0)); sc=np.clip(((sc-sc.mean())/sc.std()-1.5)/1.5,0,1)
        Image.fromarray((np.stack([G,sc,mid[:n]],-1)[::-1]*255).astype('u1')).save(f'{out}/hd_bar.jpg',quality=88,subsampling=0)

def attrs(me,A):
    for k,a in A.items():
        a=np.asarray(a,'f4'); t=me.attributes.new(k,'FLOAT_VECTOR' if a.ndim==2 else 'FLOAT','POINT'); t.data.foreach_set('vector' if a.ndim==2 else 'value',a.ravel())
def mesh(name,V,F,mat,parent,attr=None,smooth=True):
    V=np.asarray(V,'f8').reshape(-1,3); V=np.round(V*2**20)/2**20; me=bpy.data.meshes.new(name); me.from_pydata(V.tolist(),[],[tuple(int(i) for i in f) for f in F]); me.materials.append(mat); attrs(me,attr or {})
    if smooth: me.shade_smooth()
    me.update(); o=bpy.data.objects.new(name,me); COL.objects.link(o); o.parent=parent; return o
def quads(n,m,wrap=False,off=0,flip=False):
    i,j=np.meshgrid(np.arange(n-1),np.arange(m if wrap else m-1),indexing='ij'); a=i*m+j; b=i*m+(j+1)%m; q=np.stack([a,b,b+m,a+m],-1).reshape(-1,4)+off; return (q[:,::-1] if flip else q).tolist()
def empty(name,parent=None,loc=(0,0,0)): o=bpy.data.objects.new(name,None); o.empty_display_size=.02; COL.objects.link(o); o.parent=parent; o.location=loc; return o
def tube(name,P,sec,m,parent,up=(0,0,1),**k):
    """render script"""
    P=np.asarray(P,float); T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True); U=np.tile(np.array(up,float),(len(P),1)); X=np.cross(T,U); X/=np.linalg.norm(X,axis=1,keepdims=True); U=np.cross(X,T)
    sec=np.asarray(sec,float)
    if sec.ndim==2: sec=np.tile(sec,(len(P),1,1))
    V=P[:,None]+X[:,None]*sec[...,0:1]+U[:,None]*sec[...,1:2]; n,s=V.shape[:2]
    return mesh(name,V,quads(n,s,True,flip=True)+[tuple(range(s)),tuple(range((n-1)*s,n*s))[::-1]],m,parent,**k)
def rrect(w,h,r,n=5):
    r=min(r,w/2*.99,h/2*.99); return [(sx*(w/2-r)+r*math.cos(a),sy*(h/2-r)+r*math.sin(a)) for sx,sy,a0 in((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)) for a in np.radians(np.linspace(a0,a0+90,n))]

class T_:
    """render script"""
    def __init__(s,m): m.use_nodes=True; s.t=m.node_tree; s.b=next(n for n in s.t.nodes if n.type=='BSDF_PRINCIPLED'); s.o=next(n for n in s.t.nodes if n.type=='OUTPUT_MATERIAL'); s.I=s.b.inputs
    def put(s,sock,v):
        if hasattr(v,'is_output'): s.t.links.new(v,sock)
        elif isinstance(v,tuple) and len(v)==3 and sock.type=='RGBA': sock.default_value=(*v,1)
        else: sock.default_value=v
    def n(s,kind,out=0,_=None,**k):
        n=s.t.nodes.new('ShaderNode'+kind)
        for a,v in(_ or {}).items(): setattr(n,a,v)
        for a,v in k.items(): s.put(n.inputs[int(a[1:]) if a[0]=='i' and a[1:].isdigit() else a.replace('_',' ')],v)
        return n.outputs[out]
    def m(s,op,a,b=0.0,clamp=False): return s.n('Math',0,{'operation':op,'use_clamp':clamp},i0=a,i1=b)
    def add(s,a,b): return s.m('ADD',a,b)
    def mul(s,a,b): return s.m('MULTIPLY',a,b)
    def inv(s,a): return s.m('SUBTRACT',1.0,a,True)
    def mix(s,f,a,b): return s.n('Mix',2,{'data_type':'RGBA'},i0=f,i6=a,i7=b)
    def ramp(s,x,a,b,c=0.0,d=1.0): return s.n('MapRange',0,{'interpolation_type':'SMOOTHSTEP'},i0=x,i1=a,i2=b,i3=c,i4=d)
    def vec(s,op,a,b=(0,0,0),c=(0,0,0)): return s.n('VectorMath',0,{'operation':op},i0=a,i1=b,**({'i2':c} if op=='MULTIPLY_ADD' else {}))
    def noise(s,v,sc,det=2.0,r=.5): return s.n('TexNoise',0,Vector=v,Scale=sc,Detail=det,Roughness=r)
    def attr(s,name,out): return s.n('Attribute',out,{'attribute_name':name})
    def img(s,path,v):
        i=bpy.data.images.load(path,check_existing=True); i.colorspace_settings.name='Non-Color'
        if not i.packed_file: i.pack()
        return s.n('SeparateColor',0,i0=s.n('TexImage',0,{'image':i,'extension':'CLIP'},Vector=v)).node.outputs
    def grey(s,path,v):
        i=bpy.data.images.load(path,check_existing=True); i.colorspace_settings.name='Non-Color'
        if not i.packed_file: i.pack()
        return s.n('TexImage',0,{'image':i,'extension':'CLIP','interpolation':'Cubic'},Vector=v)
    def bump(s,h,d=1e-6): return s.n('Bump',0,Height=h,Strength=1.0,Distance=d)
def new(name): m=bpy.data.materials.new(name); return m,T_(m)
def flat(name,col,rough,metal=0.0,**k):
    m,t=new(name); t.I['Base Color'].default_value=(*col,1); t.I['Roughness'].default_value=rough; t.I['Metallic'].default_value=metal
    for a,v in k.items(): t.put(t.I[a.replace('_',' ')],v)
    return m
def fade(t,shader):
    """render script"""
    t.t.links.new(t.n('MixShader',0,i0=t.attr('edge',2),i1=t.n('BsdfTransparent'),i2=shader),t.o.inputs[0])
BARMAP=lambda t,P,i:t.vec('MULTIPLY_ADD',P,(1/.30,1/.075,0),(.5+.02*i,.5,0))
def paint(c,tex,bar=False,name=None):
    """render script"""
    m,t=new(name or f'HD_paint_{c.name}'+('_bar' if bar else '')); P=t.attr('P',1); y=t.n('SeparateXYZ',1,i0=P); dirt=t.attr('dirt',2)
    off=t.vec('ADD',P,(c.i*3.1,c.i*1.7,0)); big=t.noise(off,9,6,.62); mid=t.noise(off,85,5,.62); grit=t.noise(off,1500,2,.6)
    if bar: grease,scr,_=t.img(f'{tex}/hd_bar.jpg',BARMAP(t,P,c.i))[:3]; salt=t.mul(t.ramp(mid,.60,.78),.08*c.dust); wash=0.0; bead=0.0
    else: uv=t.vec('MULTIPLY_ADD',P,(1/TEX,1/TEX,0),(-TU/TEX,-TV/TEX,0)); bead=t.grey(f'{tex}/hd_{c.name}_d.png',uv); dry=t.ramp(bead,.02,.12,1.0,0.0); grease,salt,wash=t.img(f'{tex}/hd_{c.name}.jpg',uv)[:3]; salt=t.mul(t.mul(salt,min(1.0,.55+.3*c.dust)),dry); grease=t.mul(grease,dry); wash=t.m('MAXIMUM',wash,t.inv(dry))
    low=t.ramp(y,.06,-.40,.10,1.0)
    film=t.mul(t.mul(t.ramp(big,.36,.72,.08,1.0),low),t.ramp(mid,.25,.75,.45,1.0)); film=t.mul(film,t.inv(t.mul(wash,.92))); film=t.mul(film,t.ramp(grit,.32,.62,.45,1.0)); film=t.m('MULTIPLY',film,.30*c.dust*(.6 if bar else 1),True)
    vo=t.n('TexVoronoi',1,Vector=off,Scale=2600.0); fl=t.mul(t.ramp(t.n('SeparateColor',0,i0=vo),.80,.86),c.flake)
    base=t.mix(fl,c.col,(.22,.25,.30)); base=t.mix(film,base,(.28,.265,.24)); base=t.mix(t.mul(salt,.80),base,(.56,.55,.53)); base=t.mix(t.m('MULTIPLY',dirt,1.0,True),base,(.013,.011,.009)); base=t.mix(t.mul(grease,.05),base,(.30,.29,.27))
    t.put(t.I['Base Color'],base); t.put(t.I['Metallic'],t.mul(fl,.9)); t.put(t.I['Roughness'],t.m('MAXIMUM',.34,t.mul(t.add(film,salt),1.4)))
    if c.flake: t.put(t.I['Normal'],t.vec('NORMALIZE',t.vec('ADD',t.n('NewGeometry',1),t.vec('MULTIPLY_ADD',vo,(.30*c.flake,)*3,(-.15*c.flake,)*3))))
    t.put(t.I['Coat Weight'],t.inv(t.add(t.mul(film,.9),t.add(t.mul(salt,.95),t.mul(dirt,.7))))); t.put(t.I['Coat IOR'],1.52)
    t.put(t.I['Coat Roughness'],t.add(t.add(t.add(.012,t.mul(grease,.26)),t.add(t.mul(film,.45),t.mul(t.ramp(mid,.45,.8),.02))),t.mul(salt,.4)))
    peel=t.add(t.mul(t.noise(off,210,1.5,.4),1.5),t.mul(t.noise(off,620,1.0,.4),.35)); h=t.add(t.add(peel,t.add(t.mul(salt,14.0),t.mul(grease,1.1))),t.mul(t.mul(film,grit),8.0))
    if not bar: h=t.add(h,t.mul(bead,FH*1e6))
    t.put(t.I['Coat Normal'],t.bump(h)); t.I['IOR'].default_value=1.45
    if not bar: fade(t,t.b.outputs[0])
    return m
def chrome(c,tex):
    old=c.name=='hearse'; m,t=new('HD_chrome_'+c.name); P=t.attr('P',1); gr,scr,_=t.img(f'{tex}/hd_bar.jpg',BARMAP(t,P,c.i*1.5))[:3]
    off=t.vec('ADD',P,(c.i*2.3,c.i*.7,0)); big=t.noise(off,40,5,.6); mid=t.noise(off,420,4,.6); dirt=t.attr('dirt',2); cell=lambda sc:(t.n('TexVoronoi',0,Vector=off,Scale=sc),t.n('SeparateColor',0,i0=t.n('TexVoronoi',1,Vector=off,Scale=sc)))
    wv,wc=cell(210.0); spot=t.mul(t.mul(t.ramp(wv,.20,.30),t.ramp(wv,.40,.31)),t.ramp(wc,.70,.95)); film=t.mul(t.mul(t.ramp(big,.38,.72),t.ramp(mid,.35,.65,.4,1.0)),.26*c.dust); film=t.m('MAXIMUM',t.add(film,t.mul(spot,.22*c.dust+.06)),t.mul(dirt,.8))
    col=t.mix(film,(.62,.625,.63),(.24,.23,.21)); h=t.add(t.mul(scr,-1.6 if old else -.8),t.add(t.mul(gr,.5),t.mul(t.noise(off,150,2,.5),4.0)))
    if old: pv,pc=cell(520.0); pits=t.mul(t.ramp(pv,.24,.10),t.ramp(pc,.90,.94)); col=t.mix(t.mul(pits,.8),col,(.05,.035,.025)); h=t.add(h,t.mul(pits,-20.0))
    t.put(t.I['Base Color'],col); t.put(t.I['Metallic'],t.inv(t.mul(film,.8))); t.put(t.I['Roughness'],t.add(t.add(.035,t.mul(gr,.20)),t.add(t.mul(film,.55),t.mul(scr,.14 if old else .07)))); t.put(t.I['Normal'],t.bump(h)); return m
def grain(c,tex):
    """render script"""
    m,t=new('HD_grain_'+c.name); P=t.attr('P',1); gr,scr,_=t.img(f'{tex}/hd_bar.jpg',BARMAP(t,P,c.i))[:3]; dirt=t.attr('dirt',2); big=t.noise(P,28,6,.65); cellv=t.n('TexVoronoi',0,{'feature':'DISTANCE_TO_EDGE'},Vector=t.vec('ADD',P,t.vec('MULTIPLY',t.n('TexNoise',1,Vector=P,Scale=600.0),(.0006,)*3)),Scale=900.0)
    x=t.n('SeparateXYZ',0,i0=P); rub=t.mul(t.ramp(t.m('ABSOLUTE',x),.085,.03),t.ramp(big,.3,.7,.4,1.0)); g=t.ramp(cellv,.02,.22); grey=t.mul(t.ramp(big,.42,.75),.5)
    col=t.mix(grey,(.013,.013,.014),(.055,.054,.052)); col=t.mix(t.m('MAXIMUM',t.mul(t.inv(g),t.mul(grey,.6)),t.mul(dirt,.5)),col,(.15,.14,.125)); t.put(t.I['Base Color'],col)
    t.put(t.I['Roughness'],t.add(t.m('SUBTRACT',.52,t.mul(rub,.24)),t.mul(gr,-.10))); t.put(t.I['Normal'],t.bump(t.add(t.mul(g,t.m('SUBTRACT',34.0,t.mul(rub,24.0))),t.mul(scr,-6.0)))); return m
def rubber(name,dust=.5,edge=False):
    m,t=new(name); P=t.n('TexCoord',3); a=t.noise(P,60,6,.65); b=t.noise(P,900,3,.6)
    t.put(t.I['Base Color'],t.mix(t.mul(t.ramp(a,.45,.72),.5*dust),(.011,.011,.011),(.20,.19,.17))); t.put(t.I['Roughness'],t.ramp(a,.3,.7,.42,.75)); t.put(t.I['Normal'],t.bump(t.mul(b,40.0)))
    if edge: fade(t,t.b.outputs[0])
    return m
def tint(c):
    m,t=new(f'HD_glass_{c.name}'); P=t.attr('P',1); d=t.mul(t.mul(t.ramp(t.noise(P,14,6,.65),.35,.75,.25,1.0),t.ramp(t.noise(P,400,4,.6),.3,.65,.4,1.0)),.13*c.dust+.02)
    k={'benz':.05,'esc2':.02,'esc':.02,'hearse':.35}[c.name]; g=t.n('BsdfAnisotropic',0,Color=(1,1,1),Roughness=t.add(.004,t.mul(d,.5))); body=t.n('MixShader',0,i0=t.n('Fresnel',0,IOR=1.52),i1=t.n('BsdfTransparent',0,Color=(k*.95,k,k*.97)),i2=g)
    fade(t,t.n('MixShader',0,i0=d,i1=body,i2=t.n('BsdfDiffuse',0,Color=(.3,.29,.27)))); return m
def steel():
    m,t=new('HD_steel'); P=t.n('TexCoord',3); g=t.ramp(t.noise(P,70,6,.65),.50,.66); b=t.noise(P,900,3,.6)
    t.put(t.I['Base Color'],t.mix(g,(.42,.40,.34),(.045,.036,.028))); t.put(t.I['Metallic'],t.inv(t.mul(g,.75))); t.put(t.I['Roughness'],t.add(.24,t.mul(g,.3))); t.put(t.I['Normal'],t.bump(t.mul(b,24.0))); return m
def snowmat():
    m,t=new('HD_snow'); P=t.attr('P',1); a=t.noise(P,900,3,.65); b=t.noise(P,2600,2,.6); wet=t.attr('dirt',2)
    t.put(t.I['Base Color'],t.mix(wet,(.80,.83,.87),(.42,.45,.49))); t.put(t.I['Roughness'],t.mix(wet,(.55,)*3,(.16,)*3)); t.I['Subsurface Weight'].default_value=.6; t.I['Subsurface Radius'].default_value=(1,1.1,1.25); t.I['Subsurface Scale'].default_value=.0022; t.put(t.I['Normal'],t.bump(t.add(t.mul(a,420.0),t.mul(b,120.0)))); return m

def half(c,side,M,parent):
    r,gap=.0026,.0020; sg=-1 if side=='F' else 1; base=[]; x=0.0
    while True:
        u=c.seam+sg*(gap+r+x)
        if (u<U0 if sg<0 else u>U1): break
        base.append(u); x+=.0010 if x<.004 else .0032 if abs(u)<c.dish[0]*1.25 else .0080 if x<.10 or abs(u)<.2 else .024
    base.append(U0 if sg<0 else U1); A=np.radians(np.linspace(90,0,9))[1:]
    cu=np.array(base[::-1]+[c.seam+sg*(gap+r-r*math.cos(a)) for a in A]+[c.seam+sg*gap]*4); cw=np.array([0]*len(base)+[-(r-r*math.sin(a)) for a in A]+[-.006,-.011,-.017,-.024]); cd=np.array([0]*len(base)+list(np.linspace(0,.8,8))+[1]*4)
    vb=c.belt-.004; v=np.unique(np.round(np.concatenate([np.arange(V0,-.12,.018),np.arange(-.12,-.072,.008),np.arange(-.072,-.048,.0016) if c.name!='hearse' else np.arange(-.072,-.048,.006),np.arange(-.048,.050,.0030),np.arange(.050,vb-.0045,.0040),[vb-.004]]),5)); nv=len(v); u,vv=np.meshgrid(cu,v); wx=np.tile(cw,(nv,1)); d=np.tile(cd,(nv,1))
    vv=vv+c.kb*u*S((vv+.05)/(vb+.05)); uu=u+c.warp(vv)*np.exp(-((u-c.seam)/.10)**2); w=c.w(uu,vv)+wx
    a=np.radians(np.linspace(0,90,6))[1:]; ex=[np.stack([w[-1]-.004*(1-math.cos(q)),uu[-1],vv[-1]+.004*math.sin(q)],-1) for q in a]+[np.stack([w[-1]-.018,uu[-1],vv[-1]+.004],-1)]
    V=np.concatenate([np.stack([w,uu,vv],-1)]+[e[None] for e in ex]); d=np.concatenate([d]+[np.maximum(d[-1:],.3+.1*k) for k in range(len(ex))])
    rr=((V[...,1]+.004)/(c.dish[0]))**2+(V[...,2]/c.dish[1])**2; d=np.maximum(d,.30*np.exp(-((np.sqrt(rr)-.55)/.35)**2)*(V[...,2]<0)); d=np.maximum(d,.55*np.exp(-np.maximum(0,(c.belt-.004+c.kb*V[...,1])-V[...,2])/.0035))
    e=S((V[...,1]-U0)/.05)*S((U1-V[...,1])/.05)*S((V[...,2]-V0)/.05); P=np.stack([V[...,1],V[...,2],0*e],-1)
    return mesh(f'HD_{c.name}_skin{side}',V,quads(*V.shape[:2],flip=sg>0),M['paint'],parent,{'P':P.reshape(-1,3),'dirt':d.ravel(),'edge':e.ravel()})
def ribbon(nm,top,nrm,side_,th,m,parent,seed):
    """render script"""
    R=np.random.default_rng(seed); n,k=th.shape; V=top+nrm*(th*(1+R.normal(0,.10,th.shape))-.00025)[...,None]+R.normal(0,.00010,(n,k,3)); wet=np.clip(1-th/.0012,0,1); F=np.array(quads(n,k)); F=F[(th.ravel()[F]>.00022).any(1)]
    if not len(F): F=np.array(quads(n,k))[:1]
    ix,inv_=np.unique(F,return_inverse=True); return mesh(nm,V.reshape(-1,3)[ix],inv_.reshape(-1,4).tolist(),m,parent,{'P':(V-V[0,0]).reshape(-1,3)[ix],'dirt':wet.ravel()[ix]})
def heap(x,seed,hmax):
    return hmax*S((wavy(x,seed,.055)*.65+wavy(x,seed+1,.017)*.35-.36)/.50)*(.72+.35*wavy(x,seed+2,.0045)+.16*wavy(x,seed+3,.0016))
def edge(x,k,seed):
    a,b=.45+.6*wavy(x,seed+5,.019)+.25*wavy(x,seed+6,.004),.35+.6*wavy(x,seed+7,.014)+.25*wavy(x,seed+8,.0035); q=np.where(k[None]<0,-k[None]/a[:,None],k[None]/b[:,None]); return np.clip(1-q**2.2,0,1)**.7
def upper(c,side,M,parent):
    """render script"""
    sg=-1 if side=='F' else 1; a,b=(U0,c.seam-.0024) if sg<0 else (c.seam+.0024,U1); us=np.linspace(a,b,34); wb=lambda u:c.base(u,c.vb(u)-.004)
    for nm,dv,dw,(sw,sh),r,m in(('moulding',.0030,.0012,(.0100,.0125),.0045,M['trim']),('lip',.0125,-.0045,(.0060,.0085),.0025,M['rub_e'])):
        o=tube(f'HD_{c.name}_{nm}{side}',np.stack([wb(us)+dw,us+c.warp(c.belt),c.vb(us)+dv],-1),rrect(sw,sh,r),m,parent); co=np.empty(len(o.data.vertices)*3,'f4'); o.data.vertices.foreach_get('co',co); co=co.reshape(-1,3)
        attrs(o.data,{'P':np.stack([co[:,1],co[:,2]+co[:,0],0*co[:,0]],-1),'edge':S((co[:,1]-U0)/.05)*S((U1-co[:,1])/.05),'dirt':.6*S((c.vb(co[:,1])-.0015-co[:,2])/.002)*(nm=='moulding')})
    x=np.arange(max(a,-.45)+.004,min(b,.45)-.004,.0013); k=np.linspace(-1,1,11); t=heap(x,40+c.i,.0040)[:,None]*edge(x,k,40+c.i); T=np.stack([(wb(x)-.0050)[:,None]+.0046*k,np.repeat((x+c.warp(c.belt))[:,None],11,1),(c.vb(x)+.0165)[:,None]-.0022*np.maximum(0,k)**2],-1); N=np.stack([.35*np.maximum(0,k)+0*x[:,None],0*t,1+0*t],-1)
    ribbon(f'HD_{c.name}_snowbelt{side}',T,N,None,t,M['snow'],parent,60+c.i+(side=='R')*7)
    def pane(nm,a,b,m,dw,top=.235):
        us=np.linspace(a,b,max(2,int(abs(b-a)/.02))); u,h=np.meshgrid(us,np.linspace(.004,top,24)); V=np.stack([wb(u)-.0085+dw+c.glass*h-.18*h*h,u,c.vb(u)+h],-1)
        mesh(f'HD_{c.name}_{nm}{side}',V,quads(*u.shape),m,parent,{'P':np.stack([V[...,1],V[...,2],0*u],-1).reshape(-1,3),'edge':(S((u-U0)/.05)*S((U1-u)/.05)*S((top-h)/.06)).ravel(),'dirt':0*u.ravel()})
    p=c.seam+sg*(.0024+.052); pane('glass',*((U0,p) if sg<0 else (p,U1)),M['glass'],-.001); pane('pillar',*((p-.001,c.seam-.0024) if sg<0 else (c.seam+.0024,p+.001)),M['gloss'],.0012)
    hs=np.linspace(.004,.235,20); o=tube(f'HD_{c.name}_run{side}',[(wb(p)-.0075+c.glass*h-.18*h*h,p,c.vb(p)+h) for h in hs],rrect(.004,.006,.0015),M['rub_e'],parent,up=(0,1,0)); attrs(o.data,{'edge':np.repeat(S((.235-hs)/.06),20)})

def lofts(c):
    """render script"""
    L,H,W,n_=c.L,c.H,c.W,c.n
    def prof(s):
        s=np.asarray(s,float); d=np.minimum(s,1-s)*L; rd=H*(.75 if n_>3 else 1.15); pl=np.sqrt(np.clip(1-(1-np.clip(d/rd,0,1))**2,0,1)); h=H*np.maximum(.03,pl)*(.86+.14*np.sin(np.pi*s)); rise=np.sin(np.pi/2*np.clip(d/(.042 if n_>3 else .060),0,1))**.75
        wo=.0022+(W*(.72+.28*np.clip(np.sin(np.pi*s),0,1)**.8)-.0022)*rise*np.maximum(.25,pl)**.5; g=S((s-.13)/.15)*S(((c.cut or .97)-.03-s)/.13); th=.0135 if n_>3 else .0125 if n_>2 else .0095; wo=wo if c.key!='door' else wo+.0085*(1-rise)*np.clip(pl*4,.12,1); wi=-.004+(np.maximum(wo-th,-.004)+.004)*g; return h,wo,wi
    def ring(s,n=96):
        h,wo,wi=prof(s); a=np.linspace(0,2*np.pi,n,endpoint=False); ca,sa=np.cos(a),np.sin(a); e=2/n_; x=np.sign(ca)*np.abs(ca)**e; y=np.sign(sa)*np.abs(sa)**(e if n_>2 else 1.0)
        return np.stack([((wo+wi)/2)[:,None]+((wo-wi)/2)[:,None]*x,np.repeat((np.asarray(s)*L-L/2)[:,None],n,1),h[:,None]*y],-1)
    def face(s,v):
        h,wo,wi=prof(s); q=np.clip(np.abs(v)/h,0,.999); return (wo+wi)/2+(wo-wi)/2*((1-q**n_)**(1/n_) if n_>2 else np.cos(np.arcsin(q))**(2/n_))
    return prof,ring,face
def ringnormals(Q):
    n=np.cross(np.roll(Q,-1,1)-np.roll(Q,1,1),np.gradient(Q,axis=0)); n/=np.linalg.norm(n,axis=-1,keepdims=True)+1e-12; return -n if n[len(n)//2,0,0]<0 else n
def handle(c,M,fixed):
    prof,ring,face=lofts(c); L=c.L; f0=empty(f'HD_{c.name}_seat',fixed); f0.rotation_euler=(0,-c.tilt,0); inv=np.array((.004,-L/2+.010,0)); mv=empty(f'HD_{c.name}_MOVE',f0,tuple(inv)); skin=M[c.skin]
    def body(nm,sa,sb,par,o):
        s=np.concatenate([np.linspace(sa,sb,int((sb-sa)*L/.0030)+2)]+[q+sg*np.linspace(0,.03 if e else .008,14) for q,sg,e in((sa,1,sa==0),(sb,-1,sb==1))]+([np.linspace(.655,.755,44)] if c.name=='benz' and nm=='bar' else [])); s=np.unique(np.round(s,6)); s=s[(s>=sa)&(s<=sb+1e-6)]
        V=ring(s,88); dirt=np.zeros(V.shape[:2])
        if c.name=='benz' and nm=='bar':
            du=(V[...,1]-(.705-.5)*L)/.0085; dv=(V[...,2]-.0052)/.0034; k=S((1-np.hypot(du,dv))/.35)*(V[...,0]>.015); rib=np.maximum(0,np.cos(du*2.5*2*np.pi)); V[...,0]-=k*(.0009-.00055*rib); dirt=np.maximum(dirt,.35*k*(1-rib))
        h,wo,wi=prof(s)
        for q in(sa,sb):
            if 0<q<1: k=np.abs(s-q)*L; f=.0007*(1-np.sqrt(np.clip(1-(1-np.clip(k/.0007,0,1))**2,0,1))); V[...,2]-=np.sign(V[...,2])*f[:,None]*.8; V[...,0]-=np.sign(V[...,0]-((wo+wi)/2)[:,None])*f[:,None]; dirt=np.maximum(dirt,np.exp(-k/.0008)[:,None]*.9)
        n,k=V.shape[:2]; dirt=np.maximum(dirt,.8*S((.0035-V[...,0])/.0035)); dirt=np.maximum(dirt,.25*(V[...,0]<((wo+wi)*.45)[:,None])); P=np.stack([V[...,1],V[...,2]*.9-V[...,0]*.35,V[...,0]*0],-1)
        return mesh(f'HD_{c.name}_{nm}',V-o,quads(n,k,True,flip=True)+[tuple(range(k)),tuple(range((n-1)*k,n*k))[::-1]],skin,par,{'P':P.reshape(-1,3),'dirt':dirt.ravel()})
    if c.plate:
        f0.location=(.0030*math.cos(c.tilt),0,.0030*math.sin(c.tilt)); a,b=c.plate; da,db,_=c.dish; q=np.linspace(0,2*np.pi,240,endpoint=False); e=2/6.5; cx,cy=np.sign(np.cos(q))*np.abs(np.cos(q))**e,np.sign(np.sin(q))*np.abs(np.sin(q))**e; rr=[(1,-.0012),(1,.0016)]+[(1-.0025*(1-math.cos(x))/b*.6,.0016+.0014*math.sin(x)) for x in np.linspace(.2,math.pi/2,6)]
        U=[]; Vv=[]; Wd=[]
        for k,h_ in rr: i=(1-k)*b; U.append((a-i)*cx); Vv.append((b-i)*cy); Wd.append(np.full(240,h_))
        i0=(1-rr[-1][0])*b
        for t in np.linspace(0,1,22)[1:]: U.append((a-i0)*cx*(1-t)+(da*.62*cx-.004)*t); Vv.append((b-i0)*cy*(1-t)+db*.62*cy*t); Wd.append(np.full(240,.0030))
        U,Vv,Wd=map(np.array,(U,Vv,Wd)); d_=np.zeros_like(U); d_[:3]=[[1],[.7],[.3]]; X=c.w(U,Vv)+Wd; mesh('HD_esc_surround',np.stack([X,U,Vv],-1),quads(*U.shape,True)+[tuple((len(U)-1)*240+np.arange(240))],skin,fixed,{'P':np.stack([U,Vv,0*U],-1).reshape(-1,3),'dirt':d_.ravel()})
        for u_,v_ in((-a+.010,b-.010),(a-.010,-b+.010)):
            k_=np.linspace(0,2*np.pi,24,endpoint=False); x0=float(c.base(u_,v_))+.0030; mesh('HD_esc_scr',[(x0+h_,u_+r_*math.cos(z),v_+r_*math.sin(z)) for r_,h_ in((.0046,-.0002),(.0046,.0006),(.0036,.0013),(.0016,.0014),(.0014,-.0002)) for z in k_],quads(5,24,True)+[tuple(range(96,120))],M['steel'],fixed)
    zero=np.zeros(3); cut=c.cut or 1.0; body('bar',0,cut,mv,inv)
    if c.cut: body('cap',cut+.0012/L,1,f0,zero)
    if c.strip:
        for nm,m,ex,up in(('hair',M['rub'],.00045,.00006),('strip',M['chrome'],0,.00055)):
            for sa,sb,par,o in((.045,cut-.004,mv,inv),(cut+.009,.965,f0,zero)):
                s=np.linspace(sa,sb,70); vc,hh=c.strip; tp=np.sqrt(np.clip(np.minimum(s-sa,sb-s)*L/.004+(.03 if nm=='hair' else 0),0,1)); k=np.linspace(-1,1,13); v=vc+(hh*tp+ex)[:,None]*k; rz=np.sqrt(np.clip(1-np.abs(k)**3,0,1))
                V=np.stack([face(s[:,None],v)+up*rz-.00022*(1-rz),np.repeat((s*L-L/2)[:,None],13,1),v],-1); mesh(f'HD_{c.name}_{nm}',V-o,quads(70,13,flip=True),m,par,{'P':np.stack([V[...,1],V[...,2],0*v],-1).reshape(-1,3),'dirt':(np.abs(v*0+k)**8*.5).ravel()})
    for sa,sb in((-.0014/L,.205),(cut-.12 if c.cut else .795,1+.0014/L)):
        s=np.linspace(sa,sb,40); d=np.minimum(s-sa,sb-s)*L; hh=(c.H*.95+.0016)*np.sqrt(np.clip(1-(1-np.clip(d/(c.H*1.05),0,1))**2,0.002,1)); tube(f'HD_{c.name}_gasket',[(.0002,q*L-L/2,0) for q in s],np.array([[(x*.0034,y*q) for x,y in((1,-.93),(1,.93),(.6,1),(-1,1),(-1,-1),(.6,-1))] for q in hh]),M['rub'],f0)
    if c.key=='door':
        def pad(nm,yc,w,h,rings,m,rad=.011):
            V=[]
            for k,x in rings: V+=[(x,yc+a,b) for a,b in rrect(w-2*k,h-2*k,max(.002,rad-k),9)]
            q=len(V)//len(rings); mesh(f'HD_{c.name}_{nm}',V,quads(len(rings),q,True)+[tuple(range((len(rings)-1)*q,len(rings)*q))],m,f0,{'P':np.array([(v[1],v[2],0) for v in V]),'dirt':np.repeat([.9 if j==0 else .35 if j<3 else 0 for j in range(len(rings))],q)})
        roll=lambda x0,x1,r_:[(0,x0),(0,x1-r_)]+[(r_*(1-math.cos(a)),x1-r_+r_*math.sin(a)) for a in np.linspace(.25,math.pi/2,7)]+[(r_+.0012,x1),(r_+.004,x1)]
        for sg in(-1,1):
            yc=sg*(L/2-.0145); pad(f'pad{sg}',yc,.0445,.0365,roll(-.004,.0016,.0009),M['rub'],.013); pad(f'padgap{sg}',yc,.0390,.0310,[(0,.001),(0,.0026)],M['hole']); pad(f'base{sg}',yc,.0410,.0330,roll(.0026,.0064,.0018),M['chrome'],.0115)
            pad(f'baseseam{sg}',sg*(L/2-.0135),.0290,2*c.H*.86+.0030,[(0,.004),(0,.00655)],M['hole'],.0100)
    su=cut-.055; wo_=float(prof([su])[1][0]); tube(f'HD_{c.name}_arm',np.array([(z,su*L-L/2,0) for z in np.linspace(-.035,wo_-.007,6)])-inv,rrect(.016,.012,.003),M['rub'],mv,up=(0,1,0))
    tube(f'HD_{c.name}_hole',[(z,su*L-L/2,0) for z in(.0002,.0046)],rrect(.022,.017,.005),M['hole'],f0,up=(0,1,0))
    if c.key:
        s=(cut+1)/2; cap=c.key=='cap'; org=np.array((float(face([s],np.zeros(1))[0])-.0008,s*L-L/2,0)) if cap else np.array((.0002,.1420,0)); R=.0064 if cap else .0088
        def lathe(nm,pts,m,dirt=None):
            a=np.linspace(0,2*np.pi,64,endpoint=False); V=np.array([[(x,r*math.cos(q),r*math.sin(q)) for q in a] for r,x in pts])+org; mesh(f'HD_{c.name}_{nm}',V,quads(len(pts),64,True)+[tuple(range((len(pts)-1)*64,len(pts)*64))],m,f0,{'P':V.reshape(-1,3)[:,[1,2,0]]*np.array([1,1,0]),'dirt':np.repeat(np.array(dirt or [0]*len(pts),float),64)})
        if cap:
            lathe('bezel',[(R*1.22,-.002),(R*1.22,.0010),(R*1.19,.0017),(R*1.12,.0021),(R*1.04,.0020),(R*.99,.0013),(R*.98,-.001)],M['chrome'],[1,.6,0,0,0,.6,1]); lathe('barrel',[(R*.97,-.001),(R*.95,.0009),(R*.90,.0012),(R*.55,.00125),(R*.05,.00125)],M['steel'])
            zz=np.linspace(-1,1,12); tube(f'HD_{c.name}_slot',[org+(.00115,0,z*R*.62) for z in zz],np.array([[(x*.0004,y*.00075*math.sqrt(max(.05,1-abs(z)**6))) for x,y in((1,1),(1,-1),(-1,-1),(-1,1))] for z in zz]),M['hole'],f0,up=(0,1,0))
        else:
            R=.0098; lathe('lockpad',[(R*1.42,-.003),(R*1.42,.0006),(R*1.38,.0011),(R*1.25,.0012)],M['rub']); lathe('bezel',[(R*1.28,.0005),(R*1.28,.0030),(R*1.26,.0040),(R*1.21,.0047),(R*1.14,.0050),(R*1.07,.0048),(R*1.02,.0042),(R*1.00,.0034),(R*.985,.0006)],M['chrome'],[1,.4,0,0,0,0,.3,.7,1])
            lathe('barrel',[(R*.985,.0004),(R*.93,.0005),(R*.90,.0010),(R*.86,.0013),(R*.55,.0014),(R*.05,.0014)],M['steel'],[1,1,.4,0,0,0])
            for nm,w,h,x,m in(('lip',.0040,.0135,.0021,M['steel']),('slot',.0023,.0116,.00225,M['hole'])):
                q=rrect(w,h,w*.49,6); n_=len(q); V=np.array([(x0,a*k,b*k if k==1 else b-math.copysign(w*.09,b)) for x0,k in((.0010,1),(x-.0003,1),(x,.82)) for a,b in q])+org; mesh(f'HD_{c.name}_{nm}',V,quads(3,n_,True)+[tuple(range(2*n_,3*n_))],m,f0,smooth=False)

    sn=np.linspace(.05,cut-.01,int((cut-.06)*L/.0011)); Q=ring(sn,96); N=ringnormals(Q); j=np.arange(9,37); j=j if c.n>2 else np.arange(6,34); k=np.linspace(-1,1,len(j)); t=heap(sn*L,20+c.i,.0032)[:,None]*edge(sn*L,k,20+c.i)
    up_=N[:,j]*.45+np.array((math.sin(c.tilt)*.55,0,math.cos(c.tilt)*.55)); cuts=[0,.13,.31,.48,.69,.85,1]
    for q in range(6): a,b=int(cuts[q]*len(sn)),min(len(sn),int(cuts[q+1]*len(sn))+1); ribbon(f'HD_{c.name}_snowbar{q}',Q[a:b][:,j]-inv,up_[a:b],None,t[a:b],M['snow'],mv,80+q+9*c.i)
    return f0,mv,inv

def beads(name,pos,nor,r,tail,m,parent,seed=0):
    """render script"""
    R=np.random.default_rng(seed); nor=np.asarray(nor,float); down=np.array((0,0,-1.))+nor*nor[:,2:3]; down/=np.linalg.norm(down,axis=1,keepdims=True)+1e-9; sd=np.cross(nor,down); Vs=[];Fs=[];k=0
    for lo,hi,nr,ns in((0,.00048,2,8),(.00048,.0009,3,10),(.0009,.0016,4,16),(.0016,9,7,28)):
        idx=np.where((r>=lo)&(r<hi))[0]
        if not len(idx): continue
        n=len(idx); q=np.sin(np.linspace(1,0,nr+1)[:-1]*np.pi/2); a=np.linspace(0,2*np.pi,ns,endpoint=False); r_=r[idx][:,None,None]; tl=tail[idx][:,None,None]-1; q_=q[None,:,None]
        wob=1+R.uniform(0,.10,(n,1,1))*np.cos(2*a+R.uniform(0,6,(n,1,1)))+R.uniform(0,.07,(n,1,1))*np.cos(3*a+R.uniform(0,6,(n,1,1)))
        A=np.cos(a)[None,None]*q_*r_*wob; Bb=np.sin(a)[None,None]*q_*r_*wob*(1-.10*np.clip(tl,0,2)); up_=np.clip(-np.cos(a),0,1)[None,None]*q_
        A=A-up_*r_*tl*1.15; Bb=Bb*(1-.45*np.clip(tl*.6,0,1)*up_)
        h=r_*(.56+.12*np.clip(tl,0,1))*np.clip(1-q_**2,0,1)**.62*(1+.35*np.clip(tl,0,1)*np.cos(a)[None,None]*q_)*(1-.55*np.clip(tl*.6,0,1)*up_)-r_*.10
        ex=lambda x:x[idx][:,None,None]; p=ex(pos)+ex(down)*A[...,None]+ex(sd)*Bb[...,None]+ex(nor)*h[...,None]; top=pos[idx]+nor[idx]*(r[idx]*(.46+.12*np.clip(tail[idx]-1,0,1)))[:,None]
        for j in range(n): Vs.append(np.concatenate([p[j].reshape(-1,3),top[j:j+1]])); b=k+(nr-1)*ns; Fs+=quads(nr,ns,True,k)+[(b+i,b+(i+1)%ns,k+nr*ns) for i in range(ns)]; k+=nr*ns+1
    return mesh(name,np.concatenate(Vs),Fs,m,parent) if Vs else None
def water(c,M,F,Rr,f0,mv,inv):
    d,_=drops(c); d=d[(d[:,2]>=np.where((d[:,0]>TU)&(d[:,0]<TU+TEX),FINE,.0014))]; u,v,r,t=d.T; pos=np.stack([c.w(u,v),u,v],-1); n=normals(c,u,v); R=np.random.default_rng(50+c.i)
    for side,par in(('F',F),('R',Rr)):
        k=(u<c.seam)==(side=='F'); beads(f'HD_{c.name}_water{side}',pos[k],n[k],r[k],t[k],M['drop'],par,c.i)
        m=230; gu=R.uniform(-.38,.42,m); h=R.uniform(.014,.19,m); gr=np.clip(.00075*np.exp(R.normal(0,.5,m)),.0004,.0026); k=((gu<c.seam)==(side=='F'))&(abs(gu-c.seam)>.06); gu,h,gr=gu[k],h[k],gr[k]
        nn=np.stack([np.ones_like(gu),0*gu,-(c.glass-.36*h)],-1); nn/=np.linalg.norm(nn,axis=1,keepdims=True); beads(f'HD_{c.name}_wglass{side}',np.stack([c.base(gu,c.vb(gu)-.004)-.0095+c.glass*h-.18*h*h,gu,c.vb(gu)+h],-1),nn,gr,1+np.maximum(0,gr-.0011)*400,M['drop'],par,9)
    prof,ring,face=lofts(c); s=np.linspace(.02,.98,200); Q=ring(s,96); nn=ringnormals(Q); clr=0 if c.skin!='grain' else .3
    for cap in(0,1):
        P_,N_,r_,t_=[],[],[],[]
        for _ in range(230):
            i,j=R.integers(0,200),R.integers(0,96); fix=bool(c.cut and s[i]>c.cut)
            if fix!=bool(cap) or (c.cut and abs(s[i]-c.cut)*c.L<.003) or nn[i,j,0]<-.25 or nn[i,j,2]>.75 or R.random()<clr: continue
            q=float(np.clip(.00055*math.exp(R.normal(0,.5)),.0002,.0016))
            if any(np.sum((Q[i,j]-a)**2)<(q+b)**2*1.1 for a,b in zip(P_,r_)): continue
            P_.append(Q[i,j]); N_.append(nn[i,j]); r_.append(q); t_.append(1+max(0,q-.0009)*500*max(0,nn[i,j,0]))
        if P_: beads(f'HD_{c.name}_wbar{cap}',np.array(P_)-(0 if cap else inv),np.array(N_),np.array(r_),np.array(t_),M['drop'],f0 if cap else mv,3)
    for q in range(5):
        si=[.36,.47,.555,.66,.74][q]+R.uniform(-.02,.02); h,wo,wi=[float(x[0]) for x in prof([si])]; rr=[.0017,.0024,.0013,.0021,.0015][q]; a=np.linspace(0,2*np.pi,24,endpoint=False); z=np.linspace(0,1,14)
        rad=rr*np.where(z<.35,1.05-.17*S(z/.35),0); zc=(z-.35)/.65; rad=np.where(z>=.35,rr*.88*np.sqrt(np.clip(1-np.clip(zc,0,1)**2.2,0,1)),rad); zz=-z*rr*(2.2 if q in(1,3) else 1.5); V=np.stack([rad[:,None]*np.cos(a),rad[:,None]*np.sin(a),np.repeat(zz[:,None],24,1)],-1)
        o=mesh(f'HD_{c.name}_hang{q}',V,quads(14,24,True,flip=True),M['drop'],mv); o.location=np.array(((wo+wi)/2+.002,si*c.L-c.L/2,-h+.0004))-inv; o.rotation_euler=(0,c.tilt,0)

def shut(c,M,F,Rr):
    g=.0021; vs=np.linspace(V0,c.belt-.002,48); w0=lambda v:c.base(c.seam,v)
    def ext(nm,sec,m,par,flip=False):
        sec=np.array(sec); V=np.stack([w0(vs)[:,None]+sec[None,:,1],np.repeat(c.seam+sec[None,:,0],len(vs),0),np.repeat(vs[:,None],len(sec),1)],-1); P=np.stack([V[...,0]+V[...,1],V[...,2],0*V[...,0]],-1)
        return mesh(f'HD_{c.name}_{nm}',V,quads(*V.shape[:2],flip=flip),m,par,{'P':P.reshape(-1,3),'dirt':np.tile(.10+.3*(sec[:,1]>-.03),len(vs)),'edge':S((V[...,2]-V0)/.05).ravel()})
    def soft(p,r=.003,n=4):
        o=[p[0]]
        for a,b,d in zip(p,p[1:],p[2:]):
            a,b,d=map(np.array,(a,b,d)); la,lb=np.linalg.norm(a-b),np.linalg.norm(d-b); q=min(r,la*.45,lb*.45); A,B=b+(a-b)/la*q,b+(d-b)/lb*q; o+=[tuple((1-t)**2*A+2*t*(1-t)*b+t*t*B) for t in np.linspace(0,1,n+1)]
        return o+[p[-1]]
    ext('edge',soft([(-g,-.022),(-g-.0035,-.0225),(-g-.013,-.0235),(-g-.0145,-.033),(-g-.0150,-.088),(-g-.024,-.092),(-g-.026,-.106)]),M['jamb'],F,True); ext('liner',soft([(-g-.026,-.100),(-g-.028,-.120),(-g-.050,-.128),(-.30,-.132),(-.60,-.130)],.008),M['plastic'],F,True)
    circ=lambda a,b,n,k=0:[(a*math.cos(q)*(1+k*math.cos(3*q)),b*math.sin(q)) for q in np.linspace(0,2*math.pi,n,endpoint=False)]
    tube(f'HD_{c.name}_seal1',[(w0(v)-.0925,c.seam-g-.0175,v) for v in vs],circ(.0055,.0062,18,.15),M['rub'],F,up=(0,1,0))
    ext('pillar',soft([(g,-.022),(g,-.036),(g-.004,-.040),(g-.005,-.094),(g-.010,-.100),(g-.042,-.102),(g-.046,-.106),(g-.046,-.150)]),M['jamb'],Rr); ext('trim',soft([(g-.044,-.108),(g-.050,-.112),(g-.050,-.160),(g+.10,-.17)]),M['plastic'],Rr)
    tube(f'HD_{c.name}_seal2',[(w0(v)-.1005,c.seam-.026,v) for v in vs],circ(.0085,.0070,22),M['rub'],Rr,up=(0,1,0))
    y,z=np.meshgrid(np.linspace(-.42,.10,30),np.linspace(-.46,.06,30)); q=np.maximum(abs(y+.16)/.26,abs(z+.20)/.26); x=-.30-.10*np.clip((q-.55)/.45,0,1)**2.5-.012*np.exp(-((y+.16)/.004)**2)
    mesh('HD_hearse_seat',np.stack([x,y,z],-1),quads(30,30),M['seat'],Rr)
    vl=-.030; ul=c.seam-g-.0150; W0=float(w0(vl))
    def plate(nm,u,wc,vc,w,h,th,m,par,r=.006):
        P=np.array(rrect(w,h,r,6)); V=[(wc+x*k,u+s*th,vc+y*k) for s,k in((0,1),(.8,1),(1,1-.0010/w)) for x,y in P]; n=len(P); mesh(f'HD_{c.name}_{nm}',V,quads(3,n,True)+[tuple(range(2*n,3*n))],m,par,smooth=False)
    plate('latch',ul,W0-.062,vl,.046,.082,.0030,M['steel'],F); plate('mouth',ul+.0031,W0-.070,vl+.004,.031,.0135,.0002,M['hole'],F,.0055); plate('latch2',ul+.0030,W0-.052,vl-.026,.020,.018,.0014,M['steel'],F,.003)
    tube(f'HD_{c.name}_fork',[(W0-.070+.0085*math.cos(a),ul+.0036,vl+.004+.0050*math.sin(a)) for a in np.linspace(.6,2*math.pi-.6,36)],rrect(.0030,.0022,.0008,3),M['steel'],F,up=(0,1,0))
    for dw,dv in((-.046,.031),(-.079,.029),(-.064,-.034)):
        for rad,ht,m,z,k in((.0052,.0026,M['steel'],.0030,28),(.0026,.0002,M['hole'],.0056,6)):
            a=np.linspace(0,2*np.pi,k,endpoint=False); mesh(f'HD_{c.name}_screw',[(W0+dw+q*rad*math.cos(x),ul+z+h_,vl+dv+q*rad*math.sin(x)) for q,h_ in((1,0),(1,ht*.7),(.85,ht)) for x in a],quads(3,k,True)+[tuple(range(2*k,3*k))],m,F,smooth=False)
    us=c.seam+g-.0045; plate('strikeplate',us+.0002,W0-.066,vl+.004,.050,.064,-.0030,M['steel'],Rr)
    tube(f'HD_{c.name}_striker',[(W0+a,us-b,vl+.004) for a,b in((-.054,.002),(-.054,.019),(-.0565,.0225),(-.0605,.024),(-.070,.024),(-.074,.0225),(-.0765,.019),(-.0765,.002))],circ(.0042,.0042,16),M['steel'],Rr); plate('sticker',ul+.0002,W0-.060,-.215,.044,.070,.0002,M['paper'],F,.002)

def build(tex):
    global COL
    for x in list(bpy.data.objects): bpy.data.objects.remove(x)
    sh=dict(rub=rubber('HD_rubber',.5),rub_e=rubber('HD_rubber_edge',.6,True),hole=flat('HD_hole',(.0015,.0015,.0015),.9),steel=steel(),plastic=rubber('HD_plastic',.25),paper=flat('HD_paper',(.42,.40,.34),.55),drop=flat('HD_drop',(1,1,1),0.0,Transmission_Weight=1.0,IOR=1.333),snow=snowmat(),seat=flat('HD_seat',(.30,.20,.12),.48))
    for name in CAR:
        c=car(name); COL=bpy.data.collections.new('HD_'+name); bpy.context.scene.collection.children.link(COL); M=dict(sh); M['paint']=paint(c,tex); M['chrome']=chrome(c,tex); M['bar']=paint(c,tex,True) if name=='benz' else None; M['grain']=grain(c,tex) if c.skin=='grain' else None
        M['trim']=M['chrome'] if name in('benz','hearse') else flat('HD_trim_'+name,(.008,.008,.008),.22,Coat_Weight=.6); M['glass']=tint(c); M['gloss']=paint(c,tex,name='HD_gloss_'+name); M['jamb']=paint(c,tex,name='HD_jamb_'+name)
        root=empty('HD_'+name); F=empty(f'HD_{name}_F',root); Rr=empty(f'HD_{name}_R',root)
        for s,p in(('F',F),('R',Rr)): half(c,s,M,p); upper(c,s,M,p)
        if name=='hearse': shut(c,M,F,Rr)
        else: tube(f'HD_{name}_gapseal',[(float(c.base(c.seam,min(v,c.belt)))-.0165+(c.glass*(v-c.belt) if v>c.belt else 0),c.seam+float(c.warp(v)),v) for v in np.linspace(V0+.03,c.belt+.2,60)],rrect(.005,.0085,.002),M['rub'],Rr,up=(0,1,0))
        f0,mv,inv=handle(c,M,F); water(c,M,F,Rr,f0,mv,inv); print('BUILT',name,'tilt',round(math.degrees(c.tilt),1),'faces',sum(len(o.data.polygons) for o in COL.objects if o.type=='MESH'))
    print({o.name:len(o.data.polygons) for o in bpy.data.objects if o.type=='MESH' and len(o.data.polygons)>2500 and 'benz' in o.name}); bpy.context.preferences.filepaths.save_version=0; bpy.data.orphans_purge(do_recursive=True); bpy.ops.wm.save_as_mainfile(filepath=BLEND+'.new',compress=True,copy=True); os.replace(BLEND+'.new',BLEND); print('SAVED',round(os.path.getsize(BLEND)/1e6,1),'MB')

PLACED={}
class Placed: pass
def _cut(c,root):
    """render script"""
    import bmesh
    L=(root.matrix_world@Matrix.Translation(Vector(c.at))).inverted(); u0,u1,v0,v1=U0+.055,U1-.055,V0+.055,c.belt+.20; n=0
    ref=lambda u,v:c.base(np.clip(u,-.6,.6),np.minimum(v,c.belt))+c.glass*np.maximum(0,v-c.belt)
    for o in [o for o in root.children_recursive if o.type=='MESH' and not o.name.startswith('HD_') and len(o.data.polygons)]:
        M=L@o.matrix_world; bb=np.array([M@Vector(q) for q in o.bound_box]); lo,hi=bb.min(0),bb.max(0)
        if hi[0]<-.10 or lo[1]>u1 or hi[1]<u0 or lo[2]>v1 or hi[2]<v0: continue
        me=o.data; N=len(me.vertices); co=np.empty(N*3,'f4'); me.vertices.foreach_get('co',co); co=co.reshape(-1,3)@np.array(M.to_3x3()).T+np.array(M.translation)
        if not (co[:,0]>ref(co[:,1],co[:,2])-.055).any(): continue
        bm=bmesh.new(); bm.from_mesh(me); I=M.inverted(); Mt=M.to_3x3().transposed()
        def box():
            out=[]
            for f in bm.faces:
                P=[M@v.co for v in f.verts]
                if max(p.y for p in P)>u0 and min(p.y for p in P)<u1 and max(p.z for p in P)>v0 and min(p.z for p in P)<v1 and max(p.x for p in P)>-.35: out.append(f)
            return out
        for q,no in(((0,u0,0),(0,1,0)),((0,u1,0),(0,1,0)),((0,0,v0),(0,0,1)),((0,0,v1),(0,0,1))):
            fs=box()
            if fs: bmesh.ops.bisect_plane(bm,geom=list({e for f in fs for e in(*f.verts,*f.edges)})+fs,plane_co=I@Vector(q),plane_no=(Mt@Vector(no)).normalized(),dist=1e-6)
        kill=[]
        for f in box():
            p=M@f.calc_center_median()
            if u0<p.y<u1 and v0<p.z<v1:
                r=float(ref(p.y,p.z))
                if p.x>r-.055 or (c.door and p.x>r-.16 and abs(p.y-c.seam)<.12): kill.append(f)
        if kill:
            if me.users>1: o.data=me=me.copy()
            bmesh.ops.delete(bm,geom=kill,context='FACES'); bm.to_mesh(me); n+=len(kill)
        bm.free()
    return n
def place(name,root='auto',loc=(0,0,0),yaw=0.0,cut=True,drops=True,snow=True,at=None,door=None):
    """render script"""
    c=car(name); D=bpy.data; h=Placed(); h.c=c; root=D.objects.get(c.root) if root=='auto' else D.objects.get(root) if isinstance(root,str) else root; alone=root is None; c.at=tuple(at or c.at)
    with D.libraries.load(BLEND,link=False) as(a,b): b.collections=['HD_'+name]
    col=b.collections[0]; bpy.context.scene.collection.children.link(col); ob={o.name.split('.')[0]:o for o in col.all_objects}; h.ob=ob; h.panel=ob['HD_'+name]; h.handle=ob[f'HD_{name}_MOVE']; h.objects=list(col.all_objects); h.col=col
    if alone:
        root=D.objects.new('HD_CAR_'+name,None); col.objects.link(root); root.location=loc; root.rotation_euler=(0,0,yaw)
        if c.door: door=D.objects.new('HD_DOOR',None); col.objects.link(door); door.parent=root; door.location=(.90,-.86,.80)
    elif c.door and not door: door=next((o for o in root.children_recursive if o.name.startswith(c.door)),None)
    elif isinstance(door,str): door=D.objects[door]
    bpy.context.view_layer.update(); h.root=root; h.alone=alone; h.door=door if c.door else None; A=root.matrix_world@Matrix.Translation(Vector(c.at)); h.cut=_cut(c,root) if cut and not alone else 0
    def hang(o,p): o.parent=p; o.matrix_parent_inverse=p.matrix_world.inverted(); o.matrix_basis=A
    hang(h.panel,root)
    if h.door: hang(ob[f'HD_{name}_F'],h.door)
    for o in h.objects:
        if (not drops and ('_w' in o.name or '_hang' in o.name)) or (not snow and '_snow' in o.name): o.hide_render=True
    bpy.context.view_layer.update(); R=A.to_3x3(); n=Vector((math.cos(c.tilt),0,math.sin(c.tilt))); h.out=(R@n).normalized(); h.eye=A@(n*c.W*.8); h.at=A; h.gap=A@Vector((0,c.seam,0)); h.pulls=[]; h.opens=None; h.light=None
    PLACED[name]=h; print('PV handle',name,'eye',tuple(round(x,3) for x in h.eye),'cut',h.cut); return h
def lift(t):
    """render script"""
    if t<=0: return 0.0
    if t<.10: return 1.05*math.sin(t/.10*math.pi/2)**1.4
    if t<.27: x=t-.10; return 1+.05*math.exp(-x*22)*math.cos(x*60)-.05*x/.17
    x=t-.27
    if x<.055: return .95*(1-(x/.055)**2)
    x-=.055
    for a,d in((.13,.060),(.050,.042),(.018,.030)):
        if x<d: return a*4*(x/d)*(1-x/d)
        x-=d
    return 0.0
STRIKE=10
def _key(o,path,index,fs,vs):
    for f,v in zip(fs,vs): getattr(o,path)[index]=v; o.keyframe_insert(path,index=index,frame=f)
    a=o.animation_data.action
    for q in (list(a.fcurves) if hasattr(a,'fcurves') else [q for l in a.layers for s in l.strips for b in s.channelbags for q in b.fcurves]):
        if q.data_path==path and q.array_index==index:
            for k in q.keyframe_points: k.interpolation='LINEAR'
def pull(name,frame,times=1,open=False,gap=13,deg=11.5,rock=1.0,angle=5.5,last=None,lamp=1.0):
    """render script"""
    h=PLACED[name] if isinstance(name,str) else name; c=h.c; h.pulls+=[frame+gap*k for k in range(times)] if isinstance(times,int) else [frame+k for k in times]; pl=sorted(h.pulls)
    if open: h.opens=(pl[-1]+3.0,angle)
    N=last or bpy.context.scene.frame_end; fs=sorted({*range(1,N+1),*[p+k/2 for p in pl for k in range(0,40)]}); keep=pl[-1] if h.opens else None
    def one(f,p):
        t=(f-p)/30
        return lift(t) if p!=keep else lift(t) if t<.10 else 1.0 if t<.55 else lift(.27+(t-.55)*.5)
    _key(h.handle,'rotation_euler',2,fs,[-math.radians(deg)*max(one(f,p) for p in pl) for f in fs])
    if not hasattr(h,'rest'): h.rest=(h.root.rotation_euler[1],h.root.location[2])
    def sag(f):
        a=b=0
        for p in pl:
            t=(f-p-2)/30; e=(f-p-STRIKE)/30
            if t>0: a+=math.exp(-t*3.4)*math.sin(t*12.5)
            if e>0: b+=math.exp(-e*3.8)*math.sin(e*11.5); a-=.5*math.exp(-e*4)*math.sin(e*12.5)
        return math.radians(.22)*a,-.0055*b
    h.sag=sag
    if rock: q=[sag(f) for f in fs]; _key(h.root,'rotation_euler',1,fs,[h.rest[0]+rock*x[0] for x in q]); _key(h.root,'location',2,fs,[h.rest[1]+rock*x[1] for x in q])
    fall=[(h.ob[f'HD_{c.name}_hang{(1,3)[k]}'],p,.10*(1-2*k)) for k,p in enumerate(pl[:2])]+[(h.ob[f'HD_{c.name}_snowbar{q}'],pl[0]+d,s) for q,d,s in((1,1,-.05),(4,0,.08))]+([(h.ob[f'HD_{c.name}_snowbar2'],pl[1]+1,.02)] if len(pl)>1 else [])
    for o,p,sd in fall:
        if 'z' in o: continue
        o['z']=1; z=o.location.copy()
        for f in range(p+1,p+16): t=max(0,(f-p-2)/30); o.location=z+Vector((.22*t,sd*t,-4.9*t*t)); o.keyframe_insert('location',frame=f)
        for f,x in((1,o.hide_render),(p+16,True)): o.hide_render=x; o.keyframe_insert('hide_render',frame=f)
    if h.opens and h.door:
        f0,ang=h.opens; h.rz=getattr(h,'rz',h.door.rotation_euler[2])
        def ajar(f):
            t=(f-f0)/30
            if t<=0: return 0
            x=min(1,max(0,(t-.20)/1.15)); return .9*(1-math.exp(-t*26))+.12*math.exp(-t*9)*math.sin(t*45)+(ang-.9)*(1-(1-x)**3)*x**.35-.05*math.exp(-max(0,t-1.35)*6)*math.sin(max(0,t-1.35)*16)
        _key(h.door,'rotation_euler',2,fs,[h.rz-math.radians(ajar(f)) for f in fs])
        if not h.light:
            h.light=[]
            for nm,e,size,p,to in(('HD_DOME',5,.10,(-.12,-.10,.24),(-.33,-.05,-.12)),('HD_LEAK',.45,.012,(-.022,c.seam-.0005,-.06),(.5,c.seam-.0005,-.06))):
                l=bpy.data.lights.new(nm,'AREA'); l.energy=0; l.color=(1,.60,.27); l.size=size
                if nm=='HD_LEAK': l.shape='RECTANGLE'; l.size_y=.40
                o=bpy.data.objects.new(nm,l); h.col.objects.link(o); o.visible_camera=False; o.parent=h.panel; o.location=p; o.rotation_euler=(Vector(to)-Vector(p)).to_track_quat('-Z','Y').to_euler(); h.light.append((l,e*lamp))
        for l,e in h.light:
            for f,k in((f0+1,0),(f0+2,.55),(f0+3,.12),(f0+4,.75),(f0+10,.93),(f0+22,1)): l.energy=e*k; l.keyframe_insert('energy',frame=f)
    return h
if __name__=='__main__':
    a=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
    if a[0]=='tex': [textures(n,a[1]) for n in(a[2:] or CAR)]
    elif a[0]=='build': build(os.path.abspath(a[1]))
