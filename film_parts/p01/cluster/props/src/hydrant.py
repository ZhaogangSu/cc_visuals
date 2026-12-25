"""render script"""
import sys;sys.path.insert(0,'/home/user/vrcg/cluster/props/src')
import numpy as np,math,time
try:import bpy
except ImportError:bpy=None
from bhc_util import *
D=P+'hydrant/tex/';HIDE='消防栓.001;消防栓_雪'
T0=time.time();ln=lambda *a:np.sqrt(sum(x*x for x in a))
def smin(a,b,k):h=np.maximum(k-np.abs(a-b),0)/k;return np.minimum(a,b)-h*h*k*.25
def smax(a,b,k):return -smin(-a,-b,k)
def cyl(a,r,lo,hi,R,rd):
    """render script"""
    q=np.stack([r-R+rd,np.abs(a-(lo+hi)/2)-(hi-lo)/2+rd]);return np.minimum(np.maximum(q[0],q[1]),0)+ln(*np.maximum(q,0))-rd
def poly(a,u,v,n,lo,hi,R,rd,tp=0.,ph=0.):
    """render script"""
    t=np.arctan2(v,u)+ph;s=2*np.pi/n;t=np.mod(t+s/2,s)-s/2;r=ln(u,v);x=r*np.cos(t);y=np.abs(r*np.sin(t));w=(R-tp*(a-lo));e=w*np.tan(np.pi/n)
    dx=x-w+rd;dy=np.maximum(y-e+rd*np.tan(np.pi/n),0);d=np.where(dx>0,ln(dx,dy),dx)-rd;q=np.stack([d+rd,np.abs(a-(lo+hi)/2)-(hi-lo)/2+rd]);return np.minimum(np.maximum(q[0],q[1]),0)+ln(*np.maximum(q,0))-rd
def torus(p,c,ax,R,r):
    q=[p[...,i]-c[i] for i in range(3)];a=q.pop(ax);return ln(ln(*q)-R,a)-r
def capsdf(a,u,v,R,L,seed):
    """render script"""
    r=ln(u,v);t=np.arctan2(v,u);rib=.0012*np.clip(np.cos(t*10+seed)*3-1.7,0,1)
    d=cyl(a,r-rib,0,L,R,.0050);d=smin(d,cyl(a,r,-.001,.0085,R+.0045,.0028),.003);d=smax(d,-(cyl(a,r,L-.0035,L+.05,R*.70,.003)),.004)
    d=smin(d,cyl(a,r,L-.006,L+.0035,.0245,.003),.006);return smin(d,poly(a,u,v,5,L-.004,L+.028,.0158,.0022,.08,.3+seed),.004)
PZ,SZ=.475,.488;CAPY=.1335;CR,CL=.0485,.036
def und(p):return (fbm(p*62,5,3)-.5)*.0022+(fbm(p*230,9,2)-.5)*.0007
def body(p,open_=True):
    x,y,z=p[...,0],p[...,1],p[...,2];r=ln(x,y);t=np.arctan2(y,x)
    R=.0835+.0030*smooth(z,.30,.06)+.0165*smooth(z,.345,.415);seam=.0011*np.exp(-(np.minimum(np.abs(np.angle(np.exp(1j*(t-.80)))),np.abs(np.angle(np.exp(1j*(t-.80-np.pi)))))*.09/.0019)**2)
    d=cyl(z,r-seam,-.05,.60,R,.004);d=smin(d,cyl(z,r,.030,.052,.132,.004),.010);d=smin(d,cyl(z,r,.054,.077,.132,.004),.006)
    d=smin(d,cyl(z,r,.322,.338,.0925,.006),.008);d=smin(d,cyl(z,r,.572,.594,.1240,.0045),.014);d=smin(d,cyl(z,r,.5965,.6175,.1240,.0045),.0022)
    a,b=.1035,.112;zz=np.maximum(z-.616,0)/b;k=np.sqrt((r/a)**2+zz**2+1e-9);g=np.sqrt((r/a/a)**2+(zz/b)**2+1e-9);dome=k*(k-1)/g*1.;dome=np.maximum(dome,.600-z);d=smin(d,dome,.012)
    d=smin(d,cyl(z,r,.640,.650,a*np.sqrt(np.clip(1-((z-.616)/b)**2,.01,1))+.0030,.0025),.004)
    d=smin(d,cyl(z,r,.700,.738,.0400,.005),.012);d=smin(d,cyl(z,r,.734,.746,.0285,.003),.004);d=smin(d,poly(z,x,y,5,.742,.786,.0185,.0024,.13,.4),.003)
    for i in range(8):
        a0=(i+.5)*np.pi/4+.03;cx,cy=.1105*np.cos(a0),.1105*np.sin(a0);u,v=x-cx,y-cy
        d=smin(d,poly(z,u,v,6,.614,.6275,.0098,.0018,0,i*1.3),.0022);d=smin(d,cyl(z,ln(u,v),.62,.6335+.0015*(i%3),.0058,.0015),.002);d=smin(d,poly(z,u,v,6,.5610,.575,.0098,.0018,0,i*.7),.0022)
        d=smin(d,poly(z,u*1.,v*1.,6,.075,.090,.0098,.0018,0,i),.002)

    d=smin(d,cyl(-x,ln(y,z-PZ),.03,.126,.0690,.004),.026);d=smin(d,cyl(-x,ln(y,z-PZ),.112,.1275,.0775,.0035),.007);d=smin(d,capsdf(-x-.1290,y,z-PZ,.0745,.034,0.),.0016)

    d=smin(d,cyl(-y,ln(x,z-SZ),.03,.122,.0440,.004),.020);d=smin(d,cyl(-y,ln(x,z-SZ),.112,.1265,.0510,.003),.006);d=smin(d,capsdf(-y-.1285,x,z-SZ,CR,CL,1.),.0016)

    q=ln(x,z-SZ);d=smin(d,cyl(y,q,.03,.122,.0440,.004),.020);d=smin(d,cyl(y,q,.112,.1265,.0510,.003),.006)
    if open_:d=smax(d,-cyl(y,q,.045,.30,.0318,.002),.003)
    for c,ax in(((.0,-.0905,.405),0),((.034,.0905,.420),0),((-.0905,.052,.395),2)):d=smin(d,torus(p,c,ax,.0085,.0026),.003)
    return d+und(p)
def capd(p):
    a,u,v=p[...,1],p[...,0],p[...,2];d=capsdf(a,u,v,CR,CL,2.2);r=ln(u,v);d=smax(d,-cyl(a,r,-.03,.0225,.0392+.0009*np.abs(((a/.0034)%1)*2-1)*(a<.019),.001),.001)
    d=smin(d,torus(p,(.0,.012,-CR-.0105),0,.0085,.0026),.003);return d+und(p+3)*.8
def chunk(f,p,n=200000):
    s=p.reshape(-1,3);return np.concatenate([f(s[i:i+n]).astype(np.float32) for i in range(0,len(s),n)]).reshape(p.shape[:-1])
def grad(f,p,e=.0006):
    g=np.stack([chunk(f,p+np.eye(3)[i]*e)-chunk(f,p-np.eye(3)[i]*e) for i in range(3)],-1);return g/np.maximum(np.linalg.norm(g,axis=-1,keepdims=True),1e-9)
def nets(G,lo,vx):
    """render script"""
    I=G<0;n=np.array(G.shape)-1;C=np.zeros(n,np.int8);cs=[(i,j,k) for i in(0,1) for j in(0,1) for k in(0,1)]
    sl=lambda i,j,k:(slice(i,i+n[0]),slice(j,j+n[1]),slice(k,k+n[2]))
    for c in cs:C+=I[sl(*c)]
    cell=np.argwhere((C>0)&(C<8));idx=np.full(n,-1,np.int64);idx[tuple(cell.T)]=np.arange(len(cell));P_=np.zeros((len(cell),3));W=np.zeros(len(cell))
    for a in cs:
        for ax in range(3):
            if a[ax]:continue
            b=list(a);b[ax]=1;ga=G[tuple((cell+a).T)];gb=G[tuple((cell+b).T)];x=(ga<0)!=(gb<0);t=np.where(x,ga/np.where(x,ga-gb,1),0);p=np.array(a)+t[:,None]*np.eye(3)[ax];P_[x]+=p[x];W[x]+=1
    v=lo+(cell+P_/W[:,None])*vx;Q=[]
    for ax in range(3):
        d=np.eye(3,dtype=int)[ax];s0=[slice(None)]*3;s1=[slice(None)]*3;s0[ax]=slice(0,-1);s1[ax]=slice(1,None);A=I[tuple(s0)];B=I[tuple(s1)];e=np.argwhere(A!=B);u,w=(ax+1)%3,(ax+2)%3;ok=(e[:,u]>0)&(e[:,w]>0)&(e[:,u]<n[u])&(e[:,w]<n[w]);e=e[ok];U=np.eye(3,dtype=int)[u];Wd=np.eye(3,dtype=int)[w]
        q=np.stack([idx[tuple((e-o).T)] for o in(U+Wd,Wd,0*U,U)],-1);inn=A[tuple(e.T)];q[~inn]=q[~inn][:,::-1];Q.append(q)
    return v,np.concatenate(Q)
def mesh(f,lo,hi,vx,proj=2):
    lo=np.array(lo,float);n=np.ceil((np.array(hi)-lo)/vx).astype(int)+1;K=5;m=(n-1)//K+2;ax=[np.arange(m[i])*K*vx+lo[i] for i in range(3)];g=chunk(f,np.stack(np.meshgrid(*ax,indexing='ij'),-1),200000)

    near=np.abs(g)<K*vx*1.9;e=[np.minimum(np.round(np.arange(n[i])/K).astype(int),m[i]-1) for i in range(3)];ix=np.ix_(*e);G=g[ix].astype(np.float32);w=np.argwhere(near[ix]);G[tuple(w.T)]=chunk(f,lo+w*vx,200000)
    v,q=nets(G,lo,vx)
    for _ in range(proj):v-=np.clip(chunk(f,v),-vx,vx)[:,None]*grad(f,v)
    N=grad(f,v);a=v[q];fn=np.cross(a[:,2]-a[:,0],a[:,3]-a[:,1]);
    bad=(fn*N[q[:,0]]).sum(1).sum()<0;q=q[:,::-1] if bad else q;print('mesh',len(q),round(time.time()-T0),'s',flush=True)
    return v,q,N
GEO={}
def tomesh(name,v,q,at={},mats=()):
    if bpy is None:
        L=[len(f) for f in q];GEO[name+'|v']=np.asarray(v,np.float32);GEO[name+'|n']=np.array(L,np.int8);GEO[name+'|q']=np.concatenate([np.asarray(f) for f in q]) if isinstance(q,list) else np.asarray(q).reshape(-1)
        for k,a in at.items():GEO[name+'|a_'+k]=np.asarray(a,np.float32)
        return
    v=GEO[name+'|v'];L=GEO[name+'|n'].astype(int);F=GEO[name+'|q'];o=np.r_[0,np.cumsum(L)];F=F.tolist();q=[F[a:b] for a,b in zip(o,o[1:])];at={k.split('|a_')[1]:GEO[k] for k in GEO if k.startswith(name+'|a_')}
    me=bpy.data.meshes.new(name);me.from_pydata(np.asarray(v).tolist(),[],np.asarray(q).tolist() if not isinstance(q,list) else q);me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    for k,a in at.items():x=me.attributes.new(k,'FLOAT','POINT');x.data.foreach_set('value',np.asarray(a,np.float32))
    for m in mats:me.materials.append(m)
    me.update();return me
def shade(f,v,N):
    ao=sum(np.clip(d-chunk(f,v+N*d),0,d)/d for d in(.004,.010,.022,.045))/4;ed=np.clip((chunk(f,v-N*.0045)+.0045)/.0045,0,1);return {'ao':ao,'edge':ed}

class G:
    def __init__(s,name):s.m=bpy.data.materials.new(name);s.m.use_nodes=True;s.nt=s.m.node_tree;s.b=s.nt.nodes['Principled BSDF']
    def n(s,t,i=None,**k):return nn(s.nt,'ShaderNode'+t,i,**k)
    def M(s,op,a,b=0.,c=False):return s.n('Math',{0:a,1:b},operation=op,use_clamp=c).outputs[0]
    def rng(s,x,a,b,c=0.,d=1.):return s.n('MapRange',{0:x,1:a,2:b,3:c,4:d},interpolation_type='SMOOTHSTEP').outputs[0]
    def mix(s,f,a,b,blend='MIX'):
        q=s.n('Mix',data_type='RGBA',blend_type=blend)
        for i,x in((0,f),(6,a),(7,b)):
            if hasattr(x,'is_output'):s.nt.links.new(x,q.inputs[i])
            else:q.inputs[i].default_value=x if i==0 else (*x,1)
        return q.outputs[2]
    def attr(s,k):return s.n('Attribute',attribute_name=k).outputs['Fac']
    def noise(s,v,sc,de=5.,ro=.55,di=0.):return s.n('TexNoise',{'Vector':v,'Scale':sc,'Detail':de,'Roughness':ro,'Distortion':di}).outputs[0]
def iron(name,loose=False):
    """render script"""
    g=G(name);tc=g.n('TexCoord').outputs['Object'];ao=g.attr('ao');ed=g.attr('edge');sil=g.attr('silver');wet=g.attr('pee');sx=g.n('SeparateXYZ',{0:tc});z=sx.outputs[2]
    st=g.n('Mapping',{0:tc,'Scale':(1,1,.10)}).outputs[0];A=g.noise(tc,34,8,.62);B_=g.noise(tc,130,6,.6);Cc=g.noise(tc,900,4,.6);run=g.noise(st,150,5,.6);run2=g.noise(st,38,4,.55)
    f=g.M('ADD',g.M('MULTIPLY',A,.62),g.M('MULTIPLY',B_,.38));f=g.M('ADD',f,g.M('MULTIPLY',ed,.150));f=g.M('ADD',f,g.M('MULTIPLY',wet,.11));f=g.M('ADD',f,g.M('MULTIPLY',g.rng(ao,.25,.7),.035))
    l1=g.rng(f,.622,.627);l2=g.rng(f,.641,.647);l3=g.rng(f,.657,.670)
    im=lambda n,nc:g.n('TexImage',{0:g.n('Mapping',{0:tc,'Scale':(6.5,6.5,6.5)}).outputs[0]},projection='BOX',projection_blend=.3,image=img(D+n,nc)).outputs[0]
    rust=g.mix(g.rng(B_,.4,.65),g.mix(.55,im('rust_diff.jpg',0),(.105,.036,.014)),(.036,.017,.010));rr=im('rust_rough.jpg',1)
    top=g.mix(g.rng(sil,.45,.55),g.mix(g.rng(A,.35,.65),(.0085,.0088,.0095),(.019,.019,.0195)),g.mix(g.rng(A,.35,.7),(.40,.405,.41),(.255,.255,.25)))
    und1=g.mix(g.rng(sil,.45,.55),g.mix(g.rng(run2,.42,.5),(.30,.30,.295),(.022,.060,.045)),(.016,.016,.017))
    c=g.mix(l1,top,und1);c=g.mix(l2,c,(.205,.052,.026));c=g.mix(l3,c,rust)

    bleed=g.M('MULTIPLY',g.rng(run,.53,.72),g.M('ADD',.18,g.rng(ao,.10,.45)),True);c=g.mix(g.M('MULTIPLY',bleed,.62),c,(.150,.055,.020))
    grime=g.M('MULTIPLY',g.rng(ao,.16,.55),g.rng(B_,.30,.62));c=g.mix(g.M('MULTIPLY',grime,.72),c,(.032,.026,.020))
    salt=g.M('MULTIPLY',g.rng(z,.50,.22),g.M('MULTIPLY',g.rng(run2,.42,.70),g.rng(Cc,.35,.62)));salt=g.M('MULTIPLY',salt,0. if loose else .42);c=g.mix(salt,c,(.40,.39,.37))
    pe=g.M('MULTIPLY',wet,g.rng(run,.34,.58));c=g.mix(g.M('MULTIPLY',pe,.60),c,(.33,.215,.060));c=g.mix(g.M('MULTIPLY',g.M('MULTIPLY',wet,g.rng(B_,.55,.68)),.6),c,(.52,.46,.30))

    nz=g.n('SeparateXYZ',{0:g.n('NewGeometry').outputs['Normal']}).outputs[2];fr=g.M('MULTIPLY',g.rng(g.M('ADD',g.M('MULTIPLY',nz,.42),g.M('MULTIPLY',A,.9)),.62,.92),g.rng(Cc,.38,.62));c=g.mix(g.M('MULTIPLY',fr,.62),c,(.70,.75,.82))
    L=g.nt.links.new;L(c,g.b.inputs['Base Color']);bare=g.M('MULTIPLY',l1,1.)
    ro=g.mix(g.rng(sil,.45,.55),(.20,)*3,(.40,)*3);ro=g.M('ADD',ro,g.M('MULTIPLY',g.rng(A,.3,.7),.16));ro=g.n('Mix',{0:l2,2:ro,3:.78},data_type='FLOAT').outputs[0];ro=g.M('ADD',ro,g.M('MULTIPLY',g.M('ADD',g.M('ADD',grime,salt),g.M('ADD',fr,pe)),.35),True);L(ro,g.b.inputs['Roughness'])
    me_=g.M('MULTIPLY',g.M('MULTIPLY',g.rng(sil,.45,.55),.55),g.M('SUBTRACT',1.,l1));L(g.M('MULTIPLY',me_,g.M('SUBTRACT',1.,g.M('MULTIPLY',grime,.8))),g.b.inputs['Metallic'])

    h=g.M('MULTIPLY',g.M('ADD',g.M('ADD',l1,l2),l3),-.00020);h=g.M('ADD',h,g.M('MULTIPLY',g.M('MULTIPLY',l3,B_),.0011));h=g.M('ADD',h,g.M('MULTIPLY',g.M('MULTIPLY',l3,Cc),.00045));h=g.M('ADD',h,g.M('MULTIPLY',g.rng(f,.575,.622),.00025));h=g.M('ADD',h,g.M('MULTIPLY',B_,.00055));h=g.M('ADD',h,g.M('MULTIPLY',run,.00026));h=g.M('ADD',h,g.M('MULTIPLY',Cc,.00005));h=g.M('ADD',h,g.M('MULTIPLY',fr,.00025))
    L(g.n('Bump',{'Height':h,'Strength':1.,'Distance':1.}).outputs[0],g.b.inputs['Normal']);return g.m
_im={}
def img(p,nc):
    if p not in _im:i=bpy.data.images.load(p);i.colorspace_settings.name='Non-Color' if nc else 'sRGB';i.pack();_im[p]=i
    return _im[p]
def simple(name,fn):g=G(name);fn(g);return g.m
def m_chain(g):
    tc=g.n('TexCoord').outputs['Object'];a=g.noise(tc,210,6,.65);c=g.mix(g.rng(a,.42,.62),(.115,.040,.015),(.030,.016,.010));c=g.mix(g.rng(g.noise(tc,90),.56,.62),c,(.20,.20,.20));L=g.nt.links.new;L(c,g.b.inputs[0]);g.b.inputs['Roughness'].default_value=.74;g.b.inputs['Metallic'].default_value=.25;L(g.n('Bump',{'Height':a,'Distance':.0011,'Strength':.9}).outputs[0],g.b.inputs['Normal'])
def m_bronze(g):
    tc=g.n('TexCoord').outputs['Object'];a=g.noise(tc,120,6,.62);c=g.mix(g.rng(a,.40,.62),(.42,.25,.10),(.085,.070,.045));c=g.mix(g.rng(g.noise(tc,75),.58,.66),c,(.10,.21,.17));L=g.nt.links.new;L(c,g.b.inputs[0]);g.b.inputs['Metallic'].default_value=.8;L(g.rng(a,.35,.65,.26,.62),g.b.inputs['Roughness']);L(g.n('Bump',{'Height':a,'Distance':.0005,'Strength':.8}).outputs[0],g.b.inputs['Normal'])
def m_snow(g):
    tc=g.n('TexCoord').outputs['Object'];a=g.noise(tc,260,7,.7);v=g.n('TexVoronoi',{'Vector':tc,'Scale':1100.}).outputs[0];ye=g.attr('pee');c=g.mix(ye,(.86,.89,.93),(.62,.40,.075));c=g.mix(g.M('MULTIPLY',g.rng(g.noise(tc,420,3),.66,.72),.55),c,(.10,.09,.08));L=g.nt.links.new;L(c,g.b.inputs[0]);g.b.inputs['Roughness'].default_value=.62;g.b.inputs['IOR'].default_value=1.31;g.b.inputs['Subsurface Weight'].default_value=.55;g.b.inputs['Subsurface Radius'].default_value=(.012,.016,.022);g.b.inputs['Subsurface Scale'].default_value=.6
    h=g.M('ADD',g.M('MULTIPLY',a,.0032),g.M('MULTIPLY',v,.0009));L(g.n('Bump',{'Height':h,'Distance':1.,'Strength':.8}).outputs[0],g.b.inputs['Normal'])
def m_ice(g):
    tc=g.n('TexCoord').outputs['Object'];a=g.noise(tc,95,4,.5);w=g.noise(tc,60,5,.6);g.b.inputs[0].default_value=(.90,.95,.98,1);g.b.inputs['IOR'].default_value=1.31;L=g.nt.links.new;L(g.rng(w,.45,.72,1.,.55),g.b.inputs['Transmission Weight']);L(g.rng(w,.40,.75,.03,.30),g.b.inputs['Roughness']);L(g.n('Bump',{'Height':a,'Distance':.0016,'Strength':.7}).outputs[0],g.b.inputs['Normal'])

def link(M,L=.0290,W=.0175,w=.0023,op=0.):
    """render script"""
    n,m=40,10;h=L/2-W/2;R=W/2-w;V=[];s=np.linspace(0,1,n,endpoint=False)
    if op:s=np.linspace(.27+op*.5,1.27-op*.5,n)
    for t in s:
        t=t%1;pe=2*np.pi*R+4*h;d=t*pe
        if d<np.pi*R:a=d/R;c=(h+R*np.sin(a),R*np.cos(a));nr=(np.sin(a),np.cos(a))
        elif d<np.pi*R+2*h:c=(h-(d-np.pi*R),-R);nr=(0,-1)
        elif d<2*np.pi*R+2*h:a=(d-np.pi*R-2*h)/R;c=(-h-R*np.sin(a),-R*np.cos(a));nr=(-np.sin(a),-np.cos(a))
        else:c=(-h+(d-2*np.pi*R-2*h),R);nr=(0,1)
        bend=(op*.05*(1 if t>.27 else -1)*max(0,1-abs(t-.27)*3.) if op else 0)
        for k in range(m):b=2*np.pi*k/m;V.append((c[0]+nr[0]*w*np.cos(b),c[1]+nr[1]*w*np.cos(b),w*np.sin(b)+bend*.35))
    V=np.array(V)@M[:3,:3].T+M[:3,3];F=[(i*m+k,i*m+(k+1)%m,((i+1)%n)*m+(k+1)%m,((i+1)%n)*m+k) for i in range(n if not op else n-1) for k in range(m)]
    if op:F+=[tuple(range(m))[::-1],tuple((n-1)*m+k for k in range(m))]
    return V,F
def chain(a,b,sag,n,tw=0.):
    """render script"""
    a,b=np.array(a),np.array(b);t=np.linspace(0,1,400);p=a+(b-a)*t[:,None];p[:,2]-=sag*4*t*(1-t);s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))];M=[]
    for i in range(n):
        u=(i+.5)/n*s[-1];c=np.array([np.interp(u,s,p[:,k]) for k in range(3)]);e=np.array([np.interp(min(u+.004,s[-1]),s,p[:,k])-np.interp(max(u-.004,0),s,p[:,k]) for k in range(3)]);e/=np.linalg.norm(e);q=np.cross(e,(.3,.2,1.));q/=np.linalg.norm(q);w=np.cross(e,q);g=(i%2)*np.pi/2+tw+.25*np.sin(i*2.1);y=q*np.cos(g)+w*np.sin(g);m=np.eye(4);m[:3,0]=e;m[:3,1]=y;m[:3,2]=np.cross(e,y);m[:3,3]=c;M.append(m)
    return M,s[-1]
def joinm(ps):
    V=[];F=[];b=0
    for v,f in ps:V+=list(map(tuple,v));F+=[tuple(b+i for i in q) for q in f];b+=len(v)
    return V,F
def geo():
    v,q,N=mesh(body,(-.215,-.215,-.02),(.14,.15,.80),.00235);k=(v[:,2]>-.012);keep=k[q].all(1);q=q[keep]
    at=shade(body,v,N);wav=(fbm(v*45,71,3)-.5);x,y,z=v.T;sil=smooth(z+wav*.012,.5935,.5965);sil=np.maximum(sil,smooth(-x+wav*.006,.127,.1295));sil=np.maximum(sil,smooth(-y+wav*.006,.127,.1295));at['silver']=sil
    th=np.arctan2(y,x);at['pee']=np.clip(np.exp(-((th-.35-.2*wav)/.36)**2)*smooth(z+wav*.05,.415,.36)*1.1,0,1)*(ln(x,y)<.12);
    tomesh('body',v,q,at);print('body',len(q))

    v,q,N=mesh(capd,(-.064,-.006,-.076),(.064,.072,.064),.00150);at=shade(capd,v,N);inn=(v[:,1]<.0228)&(ln(v[:,0],v[:,2])<.0405);at['silver']=np.where(inn,0,1.);at['pee']=np.where(inn,.55,0.);tomesh('cap',v,q,at);print('cap',len(q))

    A=np.array((.034,.0905+.004,.4085));B=np.array((0,CAPY+.012,SZ-CR-.0195));M,l=chain(A,B,.115,0);n=int(round(l/.0212));M,l=chain(A,B,.115,n);cut=n//2-1
    v,f=joinm([link(m,op=.16 if i==cut else 0) for i,m in enumerate(M) if i<=cut]);tomesh('chain_body',v,f,{})
    v,f=joinm([link(m) for i,m in enumerate(M) if i>cut]);v=np.array(v)-np.array((0,CAPY,SZ));tomesh('chain_cap',v,f,{})
    pp=[]
    for a,b,s in(((0,-.0905-.004,.394),(0,-.1405,SZ-CR-.006),.10),((-.0905-.006,.052,.390),(-.141,.030,PZ-.078),.075)):
        M,l=chain(a,b,s,0);n=int(round(l/.0212));M,l=chain(a,b,s,n,.4);pp+=[link(m) for m in M]
    v,f=joinm(pp);tomesh('chains',v,f,{});print('chains',n)

    def snowf(bf,T,sd):
        def f(p):
            w=fbm(p*np.array((38,38,20)),sd,3)-.5;w2=(fbm(p*150,sd+4,3)-.5)*.004;d=1.
            for i,(t,e) in enumerate(((.25,.0060),(.5,.0070),(.75,.0105),(1.,.0165))):q=p.copy();q[...,2]-=T*t;b=bf(q)+e+.020*np.maximum(w,-.1);d=b if i==0 else smin(d,b,.007)
            return d+w2
        return f
    def cut_(v,q,N,bf,mg=-.0015):
        s=chunk(bf,v);k=(s>mg)[q].any(1);q=q[k];u=np.unique(q);m=np.full(len(v),-1);m[u]=np.arange(len(u));return v[u],m[q]
    sb=lambda p:body(p,False);sf=snowf(sb,.034,91);v,q,N=mesh(sf,(-.19,-.19,.30),(.15,.15,.84),.0030,1);v,q=cut_(v,q,N,sb);tomesh('snow',v,q,{'pee':np.zeros(len(v))});print('snow',len(q))
    sf=snowf(capd,.016,95);v,q,N=mesh(sf,(-.07,-.012,.0),(.07,.08,.085),.0022,1);v,q=cut_(v,q,N,capd);tomesh('snow_cap',v,q,{'pee':np.zeros(len(v))});print('snow_cap',len(q))

    def icef(p):
        t=np.arctan2(p[...,1],p[...,0]);s=np.stack([np.cos(t)*3.4,np.sin(t)*3.4,p[...,2]*5],-1);w=fbm(s*2.2,101,4);return sb(p)-(.0125*(w-.56)+.0012*(fbm(p*170,111,2)-.5))
    v,q,N=mesh(icef,(-.125,-.125,.30),(.125,.125,.60),.0026,1);v,q=cut_(v,q,N,sb,.0002);iv=[(v,[tuple(a) for a in q])]
    r=np.random.default_rng(17)
    def icicle(o,L,R):
        n,m=22,14;V=[];b=r.normal(0,.05,2)
        for i in range(n):
            t=i/(n-1);rr=R*((1-t)**.8*.93+.07)*(1+.09*np.sin(t*L*620+o[0]*90))*(1 if i else 1.15)*(np.sqrt(max(0,1-((t-.96)/.04)**2)) if t>.96 else 1)
            for k in range(m):a=2*np.pi*k/m;V.append((o[0]+rr*np.cos(a)*(1+.12*np.sin(2*a))+b[0]*L*t*t,o[1]+rr*np.sin(a)+b[1]*L*t*t,o[2]-L*t))
        iv.append((V,[(i*m+k,i*m+(k+1)%m,(i+1)*m+(k+1)%m,(i+1)*m+k)[::-1] for i in range(n-1) for k in range(m)]+[tuple(range(m))]))
    for _ in range(46):
        a=r.choice([.9,2.4,-.6,-2.4,.2])+r.normal(0,.28);L=.008+.062*r.random()**2.2;icicle((.1195*np.cos(a),.1195*np.sin(a),.575),L,.0016+.055*L)
    for _ in range(9):y=r.normal(0,.03);L=.008+.05*r.random()**1.6;icicle((-.1205-.012*r.random(),y,PZ-np.sqrt(.0775**2-y*y)+.004),L,.002+.05*L)
    for _ in range(4):y=r.normal(0,.018);L=.006+.022*r.random();icicle((y,.120,SZ-np.sqrt(.051**2-y*y)+.003),L,.0018+.05*L)
    v,f=joinm(iv);tomesh('ice',v,f,{});print('ice',len(f))

    n1,n2=150,54;V=[];F=[];pe=[];h=[]
    for j in range(n2):
        rr=.080+.150*(j/(n2-1))**1.3
        for i in range(n1):
            a=2*np.pi*i/n1;V.append((rr*np.cos(a),rr*np.sin(a),0))
    V=np.array(V);rr=ln(V[:,0],V[:,1]);a=np.arctan2(V[:,1],V[:,0]);w=fbm(np.c_[V[:,:2]*28,V[:,0]*0],121,5)-.5;w2=fbm(np.c_[V[:,:2]*130,V[:,0]*0],131,4)-.5
    hole=np.exp(-((a-.35)/.30)**2)*np.exp(-((rr-.118)/.020)**2);V[:,2]=.241-.30*V[:,0]+.034*np.exp(-((rr-.112)/.030)**2)-.020*np.exp(-((rr-.080)/.012)**2)+.034*w+.007*w2-.034*hole*(1+w2*3)-.05*smooth(rr,.165,.23)
    pe=np.clip(np.exp(-((a-.35)/.42)**2)*np.exp(-((rr-.112)/.036)**2)*1.35*(.7+1.3*(w+w2)),0,.95);F=[(j*n1+i,j*n1+(i+1)%n1,(j+1)*n1+(i+1)%n1,(j+1)*n1+i)[::-1] for j in range(n2-1) for i in range(n1)]
    tomesh('snow_base',V,F,{'pee':pe})
def build():
    GEO.update(np.load(P+"hydrant/geo.npz"))
    c=fresh('hydrant');root=add(c,'hydrant',None);root.empty_display_size=.1;root['hide']=HIDE;root['place']='(5.15,11.2,.14)';root['note']='cap 飞出：局部 +Y；snow_base 是根部的雪堆和尿渍，可不要'
    mi=iron('铸铁多层旧漆');mc=iron('铸铁旧漆_盖',True);mch=simple('锈链',m_chain);mb=simple('旧青铜',m_bronze);ms=simple('栓上积雪',m_snow);mic=simple('挂冰',m_ice)
    add(c,'body',tomesh('body',0,0,{},[mi]),root)
    pr=[(.110,.0322),(.110,.0388),(.1265,.0388)]
    for i in range(9):pr+=[(.1275+i*.0034,.0372),(.1289+i*.0034,.0388),(.1295+i*.0034,.0388),(.1306+i*.0034,.0372)]
    pr+=[(.1572,.0368),(.1584,.0358),(.1586,.0335),(.1578,.0322),(.110,.0320)];nz=lathe_mesh('nozzle',pr,128,None,.0011);nz.transform(__import__('mathutils').Matrix.Rotation(np.pi,4,'Z'));nz.materials.append(mb);add(c,'nozzle',nz,root,(0,0,SZ))
    bk=bpy.data.meshes.new('bore');bk.from_pydata([(.031*np.cos(a),.050,.031*np.sin(a)) for a in np.linspace(0,2*np.pi,48,endpoint=False)],[],[tuple(range(48))]);bm_=bpy.data.materials.new('口里黑');bm_.use_nodes=True;bm_.node_tree.nodes['Principled BSDF'].inputs[0].default_value=(.004,.004,.004,1);bk.materials.append(bm_);add(c,'bore',bk,root,(0,0,SZ))
    cap=add(c,'cap',tomesh('cap',0,0,{},[mc]),root,(0,CAPY,SZ))
    add(c,'chain_body',tomesh('chain_body',0,0,{},[mch]),root)
    add(c,'chain_cap',tomesh('chain_cap',0,0,{},[mch]),cap)
    add(c,'chains',tomesh('chains',0,0,{},[mch]),root)
    add(c,'snow',tomesh('snow',0,0,{},[ms]),root)
    add(c,'snow_cap',tomesh('snow_cap',0,0,{},[ms]),cap)
    add(c,'ice',tomesh('ice',0,0,{},[mic]),root)
    add(c,'snow_base',tomesh('snow_base',0,0,{},[ms]),root)
    store('hydrant')
if __name__=='__main__':
    if bpy is None:geo();np.savez_compressed(P+'hydrant/geo.npz',**GEO);print({k:len(v) for k,v in GEO.items() if k.endswith('|n')})
    else:build()
