"""render script"""
import bpy,os,math,random
import numpy as np
from scipy.ndimage import map_coordinates,gaussian_filter
from scipy.spatial import cKDTree
from h19 import *
MM=.001;KEYS=10;CACHE=os.path.join(os.path.dirname(os.path.abspath(__file__)),'sandwich_film.npz');MCACHE=CACHE.replace('_film','_mesh')
R2=2**.5

_NG={}
def vn(x,y,z,s,seed=0):
    """render script"""
    if seed not in _NG:_NG[seed]=np.random.default_rng(1900+seed).uniform(-1,1,(24,24,24))
    x,y,z=np.broadcast_arrays(np.asarray(x,float),y,z);c=np.array([x.ravel()/s+seed*3.7,y.ravel()/s+seed*1.9,z.ravel()/s+.37])
    return (1.5*map_coordinates(_NG[seed],c,order=2,mode='grid-wrap')).reshape(x.shape)
def ss(a,b,x):
    t=np.clip((np.asarray(x,float)-a)/(b-a),0,1);return t*t*(3-2*t)
def smax(a,b,k):
    h=np.clip(.5+.5*(a-b)/k,0,1);return b+(a-b)*h+k*h*(1-h)
def smin(a,b,k):return -smax(-a,-b,k)

BITE=[(35,-17,17.5),(31.5,6,15.5),(31,30,18)]
def dcut(x,y):return -(y+24)+.5*vn(x,y,0,14,1)
def dcrust(x,y):
    a,b=-42-x+9,y-30+9;return np.hypot(np.maximum(a,0),np.maximum(b,0))+np.minimum(np.maximum(a,b),0)-9+.7*vn(x,y,0,11,2)
def dbite(x,y,teeth=1.):
    d=np.full(np.shape(x),-99.)
    for a,b,r in BITE:
        an=np.arctan2(y-b,x-a);d=np.maximum(d,r-np.hypot(x-a,y-b)-teeth*.75*np.abs(np.sin(an*r/7.6)))
    return d
def d2(x,y,teeth=1.):return smax(smax(dcut(x,y),dcrust(x,y),1.3),dbite(x,y,teeth),.8)
def heights(x,y):
    """render script"""
    c=squash(x,y);dl=(x+4)*.93-(y+24)*.37;g=np.exp(-(dl/2.2)**2);q=np.exp(-np.clip(-dbite(x,y,0),0,99)/3.5)
    b0=.6+.5*q;b1=b0+9.6-5.2*c-.4*g-1.*q+.45*vn(x,y,0,13,3)
    t0=b1+8.3-4.6*c-.5*g-.7*q+.4*vn(x,y,0,9,4);t1=t0+10.4-6.1*c-1.1*g-1.1*q+.8*vn(x,y,0,15,5)+.35*vn(x,y,0,5,6)-1.3*ss(-6,0,dcrust(x,y))**2
    return b0,b1,t0,t1
def squash(x,y):return ss(-20,13,x+.3*y+5*vn(x,y,0,22,22))
def lift(x,y):
    return 6.5*np.clip((30-(x+42+y+24)/R2)/30,0,1.1)**1.7

def grid(lo,hi,v):
    n=[int((b-a)/v)+1 for a,b in zip(lo,hi)];return np.meshgrid(*[np.linspace(a,a+(k-1)*v,k) for a,k in zip(lo,n)],indexing='ij',sparse=False)
def poly(sd,lo,v,iso=0.):
    import openvdb as V
    g=V.FloatGrid(9.);g.copyFromArray(np.ascontiguousarray(np.clip(sd,-9,9)).astype(np.float32));p,q=g.convertToQuads(iso)[:2]
    p=np.asarray(p,float)*v+np.array(lo);q=np.asarray(q)
    a=p[q];vol=np.einsum('ij,ij->',a[:,0],np.cross(a[:,1],a[:,2])+np.cross(a[:,2],a[:,3]))
    return p,(q if vol>0 else q[:,::-1])
def cull(p,q,keep):
    q=q[keep];u,i=np.unique(q,return_inverse=True);return p[u],i.reshape(q.shape)
def fnorm(p,q):
    n=np.cross(p[q[:,2]]-p[q[:,0]],p[q[:,3]]-p[q[:,1]]);return n/(np.linalg.norm(n,axis=1,keepdims=True)+1e-12)
def slab(name,which,mt,root,v=.30,seed=0):
    """render script"""
    lo=(-45,-27,-1.);X,Y,Z=grid(lo,(24,33,34),v);x,y=X[:,:,0],Y[:,:,0];h=heights(x,y);z0,z1=h[which*2],h[which*2+1]
    i0,i1=max(0,int((z0.min()-1.5-lo[2])/v)),int((np.where(d2(x,y)<1,z1,0).max()+1.5-lo[2])/v);X,Y,Z=X[:,:,i0:i1],Y[:,:,i0:i1],Z[:,:,i0:i1];lo=(lo[0],lo[1],lo[2]+i0*v)
    D=d2(x,y)[:,:,None];c=dcrust(x,y)[:,:,None];b=dbite(x,y)[:,:,None]
    torn=np.exp(-np.abs(b)/1.6)*(.8*vn(X,Y,Z,2.1,7)+.4*vn(X,Y,Z,.9,8));D=D+.45*vn(X,Y,Z*1.6,4.,9)+torn+.13*vn(X,Y,Z,.8,10)
    mid=((z0+z1)/2)[:,:,None];ha=((z1-z0)/2)[:,:,None];sd=smax(D,np.abs(Z-mid)-ha+.10*vn(X,Y,Z,1.1,11),1.5)
    rg=np.random.default_rng(77+which*5+seed);n=170000;P=np.c_[rg.uniform(-45,24,n),rg.uniform(-27,33,n),rg.uniform(lo[2],lo[2]+sd.shape[2]*v,n)]
    ix=((P-lo)/v).astype(int);ix=np.minimum(ix,np.array(sd.shape)-1);s=sd[ix[:,0],ix[:,1],ix[:,2]];cr=dcrust(P[:,0],P[:,1]);ok=(s<.25)&(s>-.75)&(cr<-2.4)
    side=ss(-3.2,-.8,np.maximum(dcut(P[:,0],P[:,1]),dbite(P[:,0],P[:,1])))
    r=np.minimum(.17*rg.uniform(.004,1,n)**-.42,.80)*(.78+.42*side)*(.75+.5*ss(-.5,.7,vn(P[:,0],P[:,1],P[:,2],7,19)));sq=squash(P[:,0],P[:,1]);r=r*(1-.35*sq);fl=(.62+.25*rg.uniform(0,1,n))*(1-.55*sq);P,r,fl,s=P[ok],r[ok],fl[ok],s[ok]
    an=rg.uniform(0,np.pi,len(r));el=rg.uniform(1,1.6,len(r));N=np.array(sd.shape)
    for k in range(len(r)):
        R=r[k]*el[k]+v;a=np.maximum(((P[k]-R-lo)/v).astype(int),0);e=np.minimum(((P[k]+R-lo)/v).astype(int)+2,N)
        if (e<=a).any():continue
        gx=(np.arange(a[0],e[0])*v+lo[0]-P[k,0])[:,None,None];gy=(np.arange(a[1],e[1])*v+lo[1]-P[k,1])[None,:,None];gz=(np.arange(a[2],e[2])*v+lo[2]-P[k,2])[None,None,:]
        ca,sa=math.cos(an[k]),math.sin(an[k]);dd=r[k]-np.sqrt(((gx*ca+gy*sa)/el[k])**2+(gx*sa-gy*ca)**2+(gz/fl[k])**2)
        S=sd[a[0]:e[0],a[1]:e[1],a[2]:e[2]];np.maximum(S,dd*.8,out=S)
    sd+=.085*vn(X,Y,Z*1.5,.75,20)+.05*vn(X,Y,Z,1.7,21)
    p,q=poly(sd,lo,v);f=p[q].mean(1);nz=fnorm(p,q)[:,2];deep=-d2(f[:,0],f[:,1],0);z0f,z1f=[heights(f[:,0],f[:,1])[which*2+i] for i in(0,1)]

    inner=(np.minimum(f[:,2]-z0f,z1f-f[:,2])>2.6)&(deep>4.4);hid=(deep>6)&((f[:,2]<(z0f+z1f)/2) if which else True);p,q=cull(p,q,~(inner|hid))
    x,y,z=p.T;_,_,_,_=h;hh=heights(x,y);z0,z1=hh[which*2],hh[which*2+1];c=dcrust(x,y)
    crust=ss(-2.1,-.7,c+.35*vn(x,y,z,2.5,12));out=np.maximum(dcut(x,y),dbite(x,y));t=(z-z0)/(z1-z0);fil=np.clip(1-t if which else t,0,1)
    dry=ss(-3.5,-.3,out)*(.5+.5*vn(x,y,z,5,13))*(1-crust);wet=np.clip(1-(1-fil)*(z1-z0)/(1.6+1.1*vn(x,y,0,6,14)),0,1)*(1-crust)
    hole=ss(.1,1.3,-d2(x,y)*1.)*0+ss(-.2,-1.3,smax(d2(x,y)+0.,np.abs(z-(z0+z1)/2)-(z1-z0)/2,.5))
    col=np.array([.78,.63,.40])*np.ones((len(p),1))
    def mx(a,c2,w):return a+(np.array(c2)-a)*np.clip(w,0,1)[:,None]
    col=mx(col,(.83,.70,.47),.5+.5*vn(x,y,z,7,15));sq=squash(x,y);col=mx(col,(.50,.44,.34),sq*(.45+.25*vn(x,y,z,4,23)));col=mx(col,(.70,.50,.27),dry*.4);col=mx(col,(.56,.42,.24),wet*.75);col=mx(col,(.66,.51,.32),hole*.35)
    col=mx(col,(.42,.40,.38),ss(.45,1.1,vn(x,y,z,6,16)+.4*vn(x,y,z,1.6,17))*.28)
    ck=np.clip(.5+.5*vn(x,y,z,3,18),0,1);cc=np.array([.42,.21,.075])*(1-ck[:,None])+np.array([.53,.30,.115])*ck[:,None];col=col*(1-crust[:,None])+cc*crust[:,None]
    o=tomesh(name,p,q,mt,root,col=col,wet=np.clip(wet*.8+crust*.2,0,1))
    return o

_REC={}
def srckey():
    import hashlib;t=open(__file__,encoding='utf-8').read();a,b=t.index('# ───────── 外形'),t.rindex('# ───────── 保鲜膜：');return hashlib.md5(t[a:b].encode()).hexdigest()
def solid(jobs,M,root):
    d=None
    if os.path.exists(MCACHE):
        z=np.load(MCACHE)
        if str(z['key'])==srckey():d=z
    out={}
    if d is not None:
        for n,fn,m in jobs:out[n]=tomesh(n,d[n+'p']/1000.,d[n+'q'],M[m],root,col=d[n+'c']/255.,wet=d[n+'w']/255.)
        return out
    _REC.clear()
    for n,fn,m in jobs:out[n]=fn(M[m],root)
    S={'key':srckey()}
    for n,_,_ in jobs:p,q,c,w=_REC[n];S[n+'p']=np.round(p*1000).astype(np.int32);S[n+'q']=q.astype(np.int32);S[n+'c']=np.round(np.clip(c,0,1)*255).astype(np.uint8);S[n+'w']=np.round(np.clip(w,0,1)*255).astype(np.uint8)
    np.savez_compressed(MCACHE,**S);_REC.clear();return out
def tomesh(name,p,q,mt,root,col=None,uv=None,smooth=True,**at):
    if name in('SW_bread_low','SW_bread_up','SW_turkey','SW_mayo','SW_lettuce'):_REC[name]=(np.asarray(p,float),np.asarray(q),np.asarray(col),np.asarray(at['wet']))
    me=bpy.data.meshes.new(name);p=np.asarray(p,float);q=np.asarray(q);k=q.shape[1];me.vertices.add(len(p));me.vertices.foreach_set('co',(p*MM).ravel());me.loops.add(q.size);me.loops.foreach_set('vertex_index',q.ravel().astype(np.int32))
    me.polygons.add(len(q));me.polygons.foreach_set('loop_start',np.arange(0,q.size,k,dtype=np.int32));me.update(calc_edges=True)
    if smooth:me.polygons.foreach_set('use_smooth',np.ones(len(q),bool))
    if col is not None:me.attributes.new('Col','FLOAT_COLOR','POINT').data.foreach_set('color',np.c_[np.clip(col,0,1),np.ones(len(p))].ravel())
    for n,a in at.items():me.attributes.new(n,'FLOAT','POINT').data.foreach_set('value',np.asarray(a,float).ravel())
    if uv is not None:me.uv_layers.new(name='UV').data.foreach_set('uv',np.asarray(uv)[q.ravel()].ravel())
    me.materials.append(mt);o=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(o);o.parent=root;return o
def k0(o,name,p):
    if not o.data.shape_keys:o.shape_key_add(name='Basis')
    s=o.shape_key_add(name=name);s.data.foreach_set('co',(np.asarray(p,float)*MM).ravel());s.value=0;return s
def drive(o,root,name,expr):
    f=o.data.shape_keys.key_blocks[name].driver_add('value');d=f.driver;d.type='SCRIPTED';v=d.variables.new();v.name='o';v.targets[0].id=root;v.targets[0].data_path='["open"]';d.expression=expr

def turkey(mt,root,v=.29):
    lo=(-45,-31,3.);X,Y,Z=grid(lo,(24,33,23),v);x,y=X[:,:,0],Y[:,:,0];h=heights(x,y);t=h[2]-h[1];sd=np.full(X.shape,9.);D=np.maximum(d2(x,y,.4),dcrust(x,y)+2.6)
    L=[(.07,.075,.8,31),(.22,.07,.2,32),(.36,.08,3.,33),(.51,.07,1.2,34),(.65,.07,2.4,35)]
    for m,ht,pr,s in L:
        prj=pr+1.2*vn(x,0,0,9,s)+.6*vn(x,y,0,3.2,s);out=np.clip(D+.3,0,9);z=h[1]+t*m+.38*vn(x,y,0,7,s+4)*np.minimum(t/5,1)+.28*vn(x,y,0,2.7,s+8)-out**1.45*(.30+.18*vn(x,0,0,8,s+3))
        hh=np.maximum(t*ht*(1+.35*vn(x,y,0,5,s+12)),.36)*(1-.35*ss(0,3.5,out));e=D-prj+.22*vn(x,y,0,.9,s)
        a=smax(e[:,:,None]+.25*vn(X,Y*.6,Z,1.0,s),np.abs(Z-z[:,:,None])-hh[:,:,None]+.055*vn(X*.35,Y,Z,.6,s+1),.55);sd=np.minimum(sd,a)

    sd+=.10*np.exp(-np.abs(D)/2.5)[:,:,None]*vn(X,Y*.25,Z,.7,36)
    p,q=poly(sd,lo,v);f=p[q].mean(1);p,q=cull(p,q,-d2(f[:,0],f[:,1],0)<3.6);x,y,z=p.T;hh=heights(x,y);t=(z-hh[1])/(hh[2]-hh[1])
    n=vn(x*.3,y,z*2,2.2,37);k=vn(x,y,z,8,38);col=np.array([.75,.545,.435])*np.ones((len(p),1));col+=n[:,None]*np.array([.06,.06,.05])+k[:,None]*np.array([.04,.055,.05])
    ed=ss(.2,3.4,d2(x,y,.4))*(.6+.4*vn(x,y,z,3,39));col+=(np.array([.40,.17,.085])-col)*np.clip(ed*.38,0,1)[:,None]
    fat=ss(.55,.95,vn(x*.5,y,z*1.4,3.4,40));col+=(np.array([.80,.66,.52])-col)*(fat*.6)[:,None]
    return tomesh('SW_turkey',p,q,mt,root,col=col,wet=np.clip(1-ed*.8+.2*n,0,1))
def mayo(mt,root,v=.2):
    rg=np.random.default_rng(5);B=[]
    for x0,n,w in((-31,6,1.1),(-19,9,1.45),(-5,7,1.2),(8,5,.8)):
        for i in range(n):
            x=x0+rg.normal(0,2.6);r=rg.uniform(.35,1.15)*w;B.append((x+rg.normal(0,1.5),-24.-rg.uniform(-1.2,.9)*w,r,rg.uniform(1.,2.1),rg.uniform(.45,.8),rg.normal(0,.35)))
    B+=[(-7.4,-25.4,.95,1.1,.95,-1.2),(-7.0,-25.9,.72,.9,1.3,-2.3),(-6.8,-26.0,.80,.9,1.,-3.3),(-20.4,-25.6,1.05,1.3,.9,-1.1),(-19.8,-26.2,.75,.9,1.3,-2.5),(-19.4,-26.5,.65,.9,1.4,-3.8),(-19.3,-26.6,.86,.9,1.1,-4.9)]
    lo=(-37,-31,4.);X,Y,Z=grid(lo,(16,-18,25),v);sd=np.full(X.shape,6.)
    for x,y,r,ex,ez,dz in B:
        h=heights(np.array(x),np.array(-23.));z=h[1]+(h[2]-h[1])*.93+dz;a=r*(1-0)-np.sqrt(((X-x)/ex)**2+(Y-y)**2+((Z-z)/ez)**2);sd=smin(sd,-a,.85)
    sd+=.09*vn(X,Y,Z,1.3,41)+.05*vn(X,Y,Z,.6,42);p,q=poly(sd,lo,v);x,y,z=p.T
    d=.5+.5*vn(x,y,z,2.2,43);col=np.array([.86,.78,.55])*(1-.18*d[:,None])*np.array([1,.97,.86]);return tomesh('SW_mayo',p,q,mt,root,col=col,wet=1-.5*d)

def edgepath():
    x=np.linspace(-39.5,17.2,210);P=[(a,-24.) for a in x]
    for a,b,r in BITE[:2]:
        for t in np.linspace(-2.7 if b<0 else -2.45,-3.75,60):
            p=(a+r*math.cos(t),b+r*math.sin(t))
            if p[1]>P[-1][1]+.02:P.append(p)
    P=np.array(P);P=np.c_[gaussian_filter(P[:,0],5,mode='nearest'),gaussian_filter(P[:,1],5,mode='nearest')];s=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))];return P,s
def lettuce(mt,root,a=1.,b=82.,seed=0,m=.82,pro=3.2):
    P,s=edgepath();b=min(b,s[-1]-1);ns=int((b-a)/.2);nw=72;S=np.linspace(a,b,ns);w=np.linspace(-11,1,nw);S2,W=np.meshgrid(S,w,indexing='ij')
    pr=(pro+1.3*vn(S,0,0,8,50+seed)+.8*vn(S,0,0,2.6,51+seed)+.35*vn(S,0,0,.9,52))*ss(0,6,S-a)*ss(0,5,b-S)*(.12+.88*ss(-.25,.35,vn(S,0,0,10.5,62)));U=np.where(W>0,W*pr[:,None],W);out=np.clip(U,0,None)
    px,py=np.interp(S2,s,P[:,0]),np.interp(S2,s,P[:,1]);tx,ty=np.gradient(np.interp(S,s,P[:,0])),np.gradient(np.interp(S,s,P[:,1]));l=np.hypot(tx,ty);nx,ny=gaussian_filter(ty/l,14)[:,None],gaussian_filter(-tx/l,14)[:,None]
    x=px+nx*U;y=py+ny*U;h=heights(x,y);ru=out/5
    z=h[1]+(h[2]-h[1])*m+.22*vn(S2,U,0,6,53)-out**1.5*(.20+.14*vn(S2,0,0,11,54))+ru*(1.5*vn(S2,U*.3,0,3.6,55+seed)+.55*vn(S2,U*.4,0,1.5,56));x=x+ru*.9*vn(S2,U*.4,1,2.6,57)

    v1=np.full(S2.shape,9.)
    for k,s0 in enumerate(np.arange(a-6,b+10,8.7)):
        c=s0+(U+11)*(.55-.12*(k%3))+.7*vn(U,k*3.,0,4,58);v1=np.minimum(v1,np.abs(S2-c)/(1.25-.055*(U+11)))
        for j,u0 in enumerate((-8,-5,-2.4,0.)):
            d=U-u0;c2=np.interp(u0,U[0],c[0])+d*(1.7 if j%2 else -.9);v1=np.minimum(v1,np.where(d>0,np.abs(S2-c2)/(.55-.03*d),9))
    pts=np.random.default_rng(6+seed).uniform((a,-11),(b,7),(int((b-a)*18/1.9),2));dd,_=cKDTree(pts).query(np.c_[S2.ravel(),U.ravel()],k=2);net=(dd[:,1]-dd[:,0]).reshape(S2.shape)
    vein=np.exp(-(v1/.30)**2);vv=np.maximum(vein,.45*np.exp(-(net/.13)**2));z=z+.20*vein+.05*vv-.0*net+.13*np.clip(net,0,.9)*-1*.6
    col=np.array([.17,.27,.045])*np.ones((*S2.shape,1));col=col+(.5+.5*vn(S2,U,0,7,59))[...,None]*np.array([.10,.12,.02]);col+=(np.array([.50,.56,.27])-col)*(vv*.9)[...,None]
    br=np.clip(ss(.35,1.,W)*(.55+.6*vn(S2,U,0,3.,60)),0,1);col+=(np.array([.11,.062,.016])-col)*(br*.6)[...,None];wt=ss(.2,.8,vn(S2,U,0,4.5,61))*(1-br);col*=(1-.35*wt)[...,None]
    i=np.arange(ns*nw).reshape(ns,nw);q=np.stack([i[:-1,:-1],i[1:,:-1],i[1:,1:],i[:-1,1:]],-1).reshape(-1,4);p=np.stack([x,y,z],-1).reshape(-1,3)
    o=tomesh('SW_lettuce',p,q,mt,root,col=col.reshape(-1,3),wet=(.45+.55*wt).ravel());return o

GU,GV=(-82,42),(-64,66);GS=.45
def hullsdf(v=.7):
    """render script"""
    lo=(-90,-68,-20);X,Y,Z=grid(lo,(62,80,46),v);x,y=X[:,:,0],Y[:,:,0];cx,cy=np.clip(x,-42,20),np.clip(y,-24,30);h=heights(cx,cy);D=d2(x,y,0)[:,:,None]
    sd=smax(D-.2,np.maximum(Z-h[3][:,:,None]-.1,.55-Z),2.);d=np.load(MCACHE);V=np.concatenate([d[n+'p']/1000. for n in('SW_turkey','SW_mayo','SW_lettuce','SW_bread_up','SW_bread_low')]);m=(sd>-1.)&(sd<9);q,_=cKDTree(V).query(np.c_[X[m],Y[m],Z[m]],workers=2);sd[m]=np.minimum(sd[m],q-.35)
    sd=gaussian_filter(sd,.75);return np.array(lo,float),v,sd,np.stack(np.gradient(sd,v),0)
def bake_film():
    lo,v,sd,gr=hullsdf();P=None
    def smp(P):
        c=((P-lo)/v).reshape(-1,3).T;return map_coordinates(sd,c,order=1,mode='nearest').reshape(P.shape[:2]),np.stack([map_coordinates(gr[k],c,order=1,mode='nearest') for k in range(3)],-1).reshape(P.shape)
    def rib(U,V,a,w,l,seed):return vn((U*math.cos(a)+V*math.sin(a))/w,(V*math.cos(a)-U*math.sin(a))/l,0,1.,seed)
    for lev,(gs,T) in enumerate(((.8,240),(GS,170))):
        u=np.arange(*GU,gs);w=np.arange(*GV,gs);U,V=np.meshgrid(u,w,indexing='ij')
        if P is None:P=np.stack([U,V,32.+.5*vn(U,V,0,5,70)+.3*vn(U,V,0,2.2,71)],-1)
        else:c=np.array([(U-GU[0])/.8,(V-GV[0])/.8]);P=np.stack([map_coordinates(P[...,k],c,order=3,mode='nearest') for k in range(3)],-1);n=gnorm(P);P=P+n*np.sign(n[len(n)//2,n.shape[1]//2,2])*(0*U+.1*vn(U,V,0,1.2,78))[...,None]*ss(-46,-40,U)[...,None]

        C=[];cr=.45+.55*ss(-.3,.5,vn(U,V,0,17,74));wx,wy=U+5*vn(U,V,0,16,70),V+5*vn(U,V,3,16,71);no=[(.06*vn(U,V,0,5.5,72)+.05*vn(U,V,0,1.9,73))*cr+.075*rib(wx,wy,.55,1.7,20,75)*ss(-.3,.4,vn(U,V,7,15,81))+.06*rib(wx,wy,-.95,1.5,16,76)*ss(-.1,.6,vn(U,V,5,13,79))]*4
        for q,(di,dj) in enumerate(((1,0),(0,1),(1,1),(1,-1))):
            L=gs*math.hypot(di,dj)
            for par in(0,1):
                a=slice(par,U.shape[0]-di,2) if di else slice(None);j=(slice(par,U.shape[1]-1,2) if not di else slice(0,U.shape[1]-abs(dj)))
                A=(a,j) if dj>=0 else (a,slice(1,None));ii,jj=np.arange(U.shape[0])[A[0]],np.arange(U.shape[1])[A[1]];B=(slice(ii[0]+di,ii[-1]+di+1,2) if di else A[0],slice(jj[0]+dj,jj[-1]+dj+1,2 if not di else 1))
                C.append((A,B,L*((1.07 if lev else 1.055)+no[q][A]),1. if di==0 or dj==0 else .8))
        Q=P.copy()
        for st in range(T):
            s,g=smp(P);vel=(P-Q)*.88;Q=P.copy();f=-g*(.012+.055*ss(.5,12,s))[...,None]*(min(1,st/60+.2) if not lev else .6);f[...,2]-=.05*(P[...,2]>.6)*(s>1.2);P=P+np.clip(vel,-.6*gs/.8,.6*gs/.8)+f
            for it in range(10):
                for A,B,l,k in C:
                    d=P[B]-P[A];n=np.sqrt((d*d).sum(-1))+1e-9;m=(n-l)/n;m*=np.where(m>0,.5,.36)*k;d*=m[...,None];P[A]+=d;P[B]-=d
                if it%2==0:L=.25*(P[2:,1:-1]+P[:-2,1:-1]+P[1:-1,2:]+P[1:-1,:-2])-P[1:-1,1:-1];P[1:-1,1:-1]+=L*(.03 if st<140 and not lev else .006)
                if it%3==0:s,g=smp(P);P+=g*(np.clip(.2-s,0,2.)/np.maximum((g*g).sum(-1),.3))[...,None]
            if st%60==0:print('保鲜膜',lev,st,round(float(np.abs(P-Q).max()),3),flush=True)
    s,_=smp(P);np.savez_compressed(CACHE,P=P.astype(np.float32),s=s.astype(np.float32));return P,s
def gnorm(P):
    n=np.cross(np.gradient(P,axis=0),np.gradient(P,axis=1));return n/(np.linalg.norm(n,axis=-1,keepdims=True)+1e-9)
TIP=np.array([-42.,-24.]);DIR=np.array([-.6,-.8])
def flap(U,V):
    """render script"""
    sv=U*DIR[0]+V*DIR[1];w=-U*DIR[1]+V*DIR[0];return sv,w,(w>-37+1.6*vn(sv,0,0,9,96)+.5*vn(sv,0,0,2,97)+.10*(sv-TIP@DIR))&(w<12+1.8*vn(sv,0,3,10,98)+.5*vn(sv,0,5,2,99)-.12*(sv-TIP@DIR))
def peel(P,o):
    """render script"""
    if o<=0:return P.copy()
    U,V=np.meshgrid(np.arange(*GU,GS),np.arange(*GV,GS),indexing='ij');E=np.array([-DIR[1],DIR[0]]);r=GS*.75
    s=np.arange(0,100,r);w=np.arange(-95,95,r);S,Wg=np.meshgrid(s,w,indexing='ij');s0=(TIP@DIR)-21+7.*(np.clip((Wg+14)/40,-1,1))**2+2.2*vn(Wg,0,0,14,75)
    A=(S+s0);uu=A*DIR[0]+Wg*E[0];vv=A*DIR[1]+Wg*E[1];c=np.array([(uu-GU[0])/GS,(vv-GV[0])/GS]);p=np.stack([map_coordinates(P[...,k],c.reshape(2,-1),order=1,mode='nearest').reshape(S.shape) for k in range(3)],-1)
    t=ss(0,1,np.clip(o*1.65-.65*(1-np.clip(S/46,0,1))+.04*vn(Wg,0,0,20,95)*(o<.99),0,1))
    ph=t*np.radians(148*ss(0,17,S)+112*ss(12,42,S)-35*ss(44,64,S)+26*vn(S,Wg,0,16,76)*ss(4,20,S)+13*vn(S,Wg,0,5,77)*ss(4,20,S));ax=np.array([-DIR[1],DIR[0],0.])*-1.

    d=np.diff(p,axis=0,prepend=p[:1]);ca,sa=np.cos(ph)[...,None],np.sin(ph)[...,None];rot=d*ca+np.cross(ax,d)*sa+ax*(d@ax)[...,None]*(1-ca);q=p[:1]+np.cumsum(rot,axis=0)
    dq=q-p;sv,wv,ins0=flap(U,V);s0v=np.interp(wv.ravel(),w,s0[0]).reshape(U.shape);ci=np.array([((sv-s0v)/r).ravel(),((wv-w[0])/r).ravel()])
    D=np.stack([map_coordinates(dq[...,k],ci,order=1,mode='nearest').reshape(U.shape) for k in range(3)],-1)*((sv>s0v)&ins0)[...,None];N=P+D;mv=(sv>s0v+1.5)&ins0;ins=ss(1.,-1.,d2(N[...,0],N[...,1],0))
    top=heights(np.clip(N[...,0],-42,20),np.clip(N[...,1],-24,30))[3]+lift(N[...,0],N[...,1])*float(ss(.35,1,o))-2.5+(3.2+.35*vn(U,V,0,3,78))*ss(1,9,sv-s0v);up=mv&(P[...,2]*0+N[...,2]>heights(np.clip(N[...,0],-42,20),np.clip(N[...,1],-24,30))[3]-7)&(ins>0);N[...,2]=np.where(up,np.maximum(N[...,2],top*ins+N[...,2]*(1-ins)),N[...,2])
    N[...,2]=np.maximum(N[...,2],.06);return N
def film(mt,root):
    z=np.load(CACHE) if os.path.exists(CACHE) else None;P,s=(z['P'],z['s']) if z else bake_film();P=P.astype(float);P[...,2]=np.maximum(P[...,2],.05);F=[peel(P,k/KEYS) for k in range(KEYS+1)]
    U,V=np.meshgrid(np.arange(*GU,GS),np.arange(*GV,GS),indexing='ij');n=gnorm(P)
    if n[len(n)//2,n.shape[1]//2,2]<0:n=-n;flip=True
    else:flip=False
    G=gaussian_filter(P,(.6,.6,0));cu=np.linalg.norm(4*G-np.roll(G,1,0)-np.roll(G,-1,0)-np.roll(G,1,1)-np.roll(G,-1,1),axis=-1)*.8/GS**2;cu[[0,-1]]=0;cu[:,[0,-1]]=0
    st=ss(.75,.3,s)*ss(-.25,.35,vn(U,V,0,7,80)+.5*vn(U,V,0,2.5,81));rim=4*st*(1-st);white=np.clip(.55*ss(.35,1.3,cu)+.25*rim*(.6+.4*vn(U,V,0,1.4,82))+.42*ss(.45,2.2,s)*(.75+.35*vn(U,V,0,2.6,82)),0,1)
    i=np.arange(U.size).reshape(U.shape);q=np.stack([i[:-1,:-1],i[1:,:-1],i[1:,1:],i[:-1,1:]],-1);r0=np.linalg.norm(P[1:,1:]-P[:-1,:-1],axis=-1)
    e=np.minimum.reduce([U-GU[0],GU[1]-U,V-GV[0],GV[1]-V])[:-1,:-1]+1.6*vn(U,V,0,9,83)[:-1,:-1]+.8*vn(U,V,0,2,84)[:-1,:-1];sv,_,I=flap(U,V);J=np.stack([I[:-1,:-1],I[1:,:-1],I[1:,1:],I[:-1,1:]],-1);cut=(J.any(-1)&~J.all(-1))&(np.abs(F[-1]-F[0]).max(-1)[:-1,:-1]+np.abs(F[-1]-F[0]).max(-1)[1:,1:]>.5);q=q[(e>2.6)&~cut].reshape(-1,4)
    if flip:q=q[:,::-1]
    uv=np.stack([(U-GU[0])/130,(V-GV[0])/130],-1).reshape(-1,2);o=tomesh('SW_film',P.reshape(-1,3),q,mt,root,uv=uv,white=white,stick=st)
    for k in range(1,KEYS+1):k0(o,f'o{k}',F[k].reshape(-1,3));drive(o,root,f'o{k}',HAT(k))

    ln=(U-6)*.52+(V+2)*.85+1.2*vn(U,V,0,13,91)+.35*vn(U,V,0,2.2,92);mk=(ln>0)&(np.abs(F[-1]-P).max(-1)<1e-6)&(P[...,2]>1.);P2=P+n*(.16+.30*np.clip(vn(U,V,0,3.2,93),0,1)+.9*np.exp(-ln.clip(0,9)/.8)*np.clip(vn(U,V,0,4.5,94)+.2,0,1))[...,None]
    qq=np.stack([i[:-1,:-1],i[1:,:-1],i[1:,1:],i[:-1,1:]],-1).reshape(-1,4);qq=qq[mk.ravel()[qq].all(1)];u2,ix=np.unique(qq,return_inverse=True);qq=ix.reshape(qq.shape);qq=qq[:,::-1] if flip else qq
    tomesh('SW_film2',P2.reshape(-1,3)[u2],qq,mt,root,uv=(uv*(1,-1)+(.37,.21))[u2],white=np.clip(white*.6+.5*np.exp(-ln.clip(0,9)/.35)+.25*rim,0,1).ravel()[u2],stick=st.ravel()[u2])
    return o,F,s,n,flip
def HAT(k):return f'max(0,1-abs(o*{KEYS}-{k}))' if k<KEYS else f'max(0,min(1,o*{KEYS}-{KEYS-1}))'
def stickon(name,mt,root,F,flip,items,**kw):
    """render script"""
    fr=[]
    for P in F:
        n=gnorm(P)*(-1 if flip else 1);t=np.gradient(P,axis=0);t-=n*(t*n).sum(-1,keepdims=True);t/=np.linalg.norm(t,axis=-1,keepdims=True)+1e-9;fr.append((P,t,np.cross(n,t),n))
    out=[];Q=[];b=0
    ij=[(min(max(int(round((u-GU[0])/GS)),1),F[0].shape[0]-2),min(max(int(round((v-GV[0])/GS)),1),F[0].shape[1]-2)) for u,v,_,_ in items]
    for _,_,lv,lf in items:Q.append(np.asarray(lf)+b);b+=len(lv)
    for P,t,bt,n in fr:out.append(np.concatenate([P[a]+lv@np.stack([t[a],bt[a],n[a]]) for a,(_,_,lv,_) in zip(ij,items)]))
    o=tomesh(name,out[0],np.concatenate(Q),mt,root,**kw)
    if any(np.abs(x-out[0]).max()>1e-4 for x in out[1:]):
        for k in range(1,len(out)):k0(o,f'o{k}',out[k]);drive(o,root,f'o{k}',HAT(k))
    return o
def ball(nu,nv,half=False):
    th=np.linspace(0,np.pi/(2 if half else 1),nv);V=np.array([(math.sin(a)*math.cos(b),math.sin(a)*math.sin(b),math.cos(a)) for a in th for b in np.arange(nu)*2*np.pi/nu]);F=[(k*nu+i,(k+1)*nu+i,(k+1)*nu+(i+1)%nu,k*nu+(i+1)%nu) for k in range(nv-1) for i in range(nu)];return V,np.array(F)
def fibre(rg,L,r,curl=1.):
    n=max(10,int(L*4));d=rg.uniform(-1,1,3)*(1,1,.25);d/=np.linalg.norm(d);p=np.zeros(3);A=[p];w=rg.normal(0,1,3)*.28*curl
    for i in range(n):
        w=w*.93+rg.normal(0,1,3)*.09*curl;d=d+np.cross(w,d);d[2]-=.10*(p[2]-.12);d/=np.linalg.norm(d);p=p+d*L/n;A.append(p)
    A=np.array(A);A-=A[n//2];A[:,2]-=A[:,2].min()-r;A[:,2]=np.minimum(A[:,2],1.6);t=np.gradient(A,axis=0);t/=np.linalg.norm(t,axis=1,keepdims=True);a=np.cross(t,(.31,.2,.93));a/=np.linalg.norm(a,axis=1,keepdims=True);b=np.cross(t,a)
    V=np.stack([A+r*(a*math.cos(k*2*math.pi/5)+b*math.sin(k*2*math.pi/5)) for k in range(5)],1).reshape(-1,3);F=[(i*5+k,i*5+(k+1)%5,i*5+5+(k+1)%5,i*5+5+k) for i in range(len(A)-1) for k in range(5)];return V,np.array(F)

def tagimage():
    if 'SW_tag' in bpy.data.images:return bpy.data.images['SW_tag']
    W,H=768,512;Y,X=np.mgrid[0:H,0:W]/H;ink=np.zeros((H,W))
    def arc(cx,cy,rx,ry,a,b,n=26):return [(cx+rx*math.cos(math.radians(t)),cy+ry*math.sin(math.radians(t))) for t in np.linspace(a,b,n)]
    G=[(arc(.24,.60,.075,.085,40,270)+arc(.23,.42,.085,.095,90,-140),.017),([(.245,.80),(.215,.23)],.013),
       (arc(.47,.655,.09,.10,150,-80)+arc(.47,.42,.115,.135,85,-150),.018),([(.665,.30),(.672,.292)],.026),([(.76,.745),(.95,.765),(.86,.50),(.815,.27)],.018),(arc(1.16,.64,.085,.10,20,350)+[(1.24,.70),(1.215,.28)],.018),
       ([(.13,.135),(.60,.165),(1.02,.13)],.010)]
    rg=np.random.default_rng(3)
    for L,r in G:
        L=np.array(L)+rg.normal(0,.0022,(len(L),2))
        for a,b in zip(L[:-1],L[1:]):
            d=b-a;t=np.clip(((X-a[0])*d[0]+(Y-a[1])*d[1])/(d@d+1e-9),0,1);ink=np.maximum(ink,ss(r+.004,r-.004,np.hypot(X-a[0]-t*d[0],Y-a[1]-t*d[1])))
    g=gaussian_filter(rg.normal(0,1,(H,W)),1.1);g/=g.std();G2=gaussian_filter(rg.normal(0,1,(H,W)),22);G2/=G2.std();fib=gaussian_filter(rg.normal(0,1,(H,W)),(.7,5));fib/=fib.std()
    ink*=np.clip(.86+.10*g+.10*G2,0,1);sm=gaussian_filter(np.roll(ink,14,1),(2,13))*.22;c=np.ones((H,W,3))*np.array([.80,.33,.055]);c*=(1+.025*g+.05*G2)[...,None]
    bd=ss(.012,.006,np.abs(np.minimum(np.minimum(X-.055,1.44-X),np.minimum(Y-.055,.945-Y))))[...,None]*.6;c+=(np.array([.12,.05,.02])-c)*bd
    c+=(np.array([.30,.22,.15])-c)*(np.clip(ss(.7,2.,G2),0,1)*.45)[...,None];k=np.clip(ink+sm,0,1)[...,None];c+=(np.array([.018,.020,.045])-c)*k*.94
    te=1.02+.10*np.sin(Y*7+.6)+.05*np.sin(Y*19)+.022*G2+.012*fib+.05*(Y-.5);pap=ss(-.02,.025,X-te+.02*g);c+=(np.array([.80,.76,.68])*(1+.07*fib+.04*g)[...,None]-c)*pap[...,None]
    al=ss(.085,.055,X-te+.02*fib+.03*np.sin(Y*31)*np.sin(Y*13));im=bpy.data.images.new('SW_tag',W,H,alpha=True);im.colorspace_settings.name='sRGB'
    s=np.clip(c,0,1);s=np.where(s<.0031308,s*12.92,1.055*s**(1/2.4)-.055);im.pixels.foreach_set(np.dstack([s,al]).astype(np.float32).ravel());im.pack();return im
def tag(mt,root,P,flip,cu=9.,cv=-23.5,a=-.05,w=19.5,h=12.6):
    nx,ny=76,50;X,Y=np.meshgrid(np.linspace(-.5,.5,nx)*w,np.linspace(-.5,.5,ny)*h,indexing='ij');u=cu+X*math.cos(a)-Y*math.sin(a);v=cv+X*math.sin(a)+Y*math.cos(a);G=np.stack([gaussian_filter(P[...,k],3.5) for k in range(3)],-1);n=gnorm(G)*(-1 if flip else 1)
    c=np.array([(u-GU[0])/GS,(v-GV[0])/GS]).reshape(2,-1);f=lambda A:np.stack([map_coordinates(A[...,k],c,order=1) for k in range(3)],-1);p=f(G)+f(n)*.9;p=p.reshape(nx,ny,3)
    t=ss(.1,.24,X/w)*(.5+.5*vn(Y,0,0,5,90))+.9*ss(-.36,-.5,X/w)*ss(.1,.5,Y/h);p+=f(n).reshape(nx,ny,3)*(1.1*np.clip(t,0,None)**1.4)[...,None]
    i=np.arange(nx*ny).reshape(nx,ny);q=np.stack([i[:-1,:-1],i[1:,:-1],i[1:,1:],i[:-1,1:]],-1).reshape(-1,4);uv=np.stack([X/w+.5,Y/h+.5],-1).reshape(-1,2);o=tomesh('SW_tag',p.reshape(-1,3),q,mt,root,uv=uv);return o

class NT:
    def __init__(s,name):
        s.m=bpy.data.materials.new(name);s.m.use_nodes=True;s.t=s.m.node_tree;s.N=s.t.nodes;s.L=s.t.links;s.b=s.N['Principled BSDF'];s.out=s.N['Material Output'];s.co=s.N.new('ShaderNodeTexCoord').outputs['Object']
    def n(s,k,**v):
        x=s.N.new('ShaderNode'+k)
        for a,b in v.items():setattr(x,a,b)
        return x
    def set(s,x,i,v):
        if hasattr(v,'links') and hasattr(v,'is_output'):s.L.new(v,x.inputs[i])
        else:x.inputs[i].default_value=v
    def M(s,op,a,b=0,c=0):
        x=s.n('Math',operation=op)
        for i,v in enumerate((a,b,c)):s.set(x,i,v)
        return x.outputs[0]
    def noise(s,mm,det=4,rough=.6,stretch=None,vec=None,dist=0):
        x=s.n('TexNoise');x.inputs['Scale'].default_value=1/(mm*MM);x.inputs['Detail'].default_value=det;x.inputs['Roughness'].default_value=rough;x.inputs['Distortion'].default_value=dist;v=vec or s.co
        if stretch:mp=s.n('Mapping');mp.inputs['Scale'].default_value=stretch;s.L.new(v,mp.inputs[0]);v=mp.outputs[0]
        s.L.new(v,x.inputs['Vector']);return x.outputs[0]
    def ramp(s,x,a,b,c=0,d=1):
        m=s.n('MapRange',interpolation_type='SMOOTHSTEP')
        for i,v in enumerate((x,a,b,c,d)):s.set(m,i,v)
        return m.outputs[0]
    def attr(s,n,o='Fac'):return s.n('Attribute',attribute_name=n).outputs[o]
    def bump(s,h,mm,st=1.,nrm=None):
        b=s.n('Bump');b.inputs['Strength'].default_value=st;b.inputs['Distance'].default_value=mm*MM;s.set(b,'Height',h)
        if nrm:s.set(b,'Normal',nrm)
        return b.outputs[0]
    def P(s,**k):
        for a,v in k.items():s.set(s.b,a.replace('_',' '),v if not isinstance(v,tuple) or len(v)!=3 or a=='Subsurface_Radius' else (*v,1))
    def mul(s,c,f):
        x=s.n('VectorMath',operation='SCALE');s.set(x,0,c);s.set(x,'Scale',f);return x.outputs[0]
def materials():
    D={};t=NT('LOOK_SW_bread');w=t.attr('wet');f=t.noise(.22,3,.7);g=t.noise(1.1,4)
    def cell(mm):
        x=t.n('TexVoronoi',feature='F1');x.inputs['Scale'].default_value=1/(mm*MM);wp=t.n('VectorMath',operation='ADD');nz=t.n('TexNoise');nz.inputs['Scale'].default_value=1/(mm*1.3*MM);t.L.new(t.co,nz.inputs['Vector']);t.L.new(t.co,wp.inputs[0]);t.L.new(t.mul(nz.outputs[1],mm*.9*MM),wp.inputs[1]);t.L.new(wp.outputs[0],x.inputs['Vector']);return x.outputs['Distance']
    pit=t.M('ADD',t.M('MULTIPLY',t.ramp(cell(.62),.12,.55),.6),t.M('MULTIPLY',t.ramp(cell(.30),.12,.55),.4))
    t.P(Base_Color=t.mul(t.attr('Col','Color'),t.M('MULTIPLY',t.ramp(f,.25,.75,.84,1.1),t.ramp(pit,.1,.7,.78,1.06))),Roughness=t.M('SUBTRACT',.92,t.M('MULTIPLY',w,.45)),Specular_IOR_Level=.35,Subsurface_Weight=.4,Subsurface_Radius=(1.,.62,.32),Subsurface_Scale=.0007,Normal=t.bump(t.M('ADD',t.M('MULTIPLY',f,.5),pit),.11,.8));D['bread']=t.m
    t=NT('LOOK_SW_turkey');w=t.attr('wet');fi=t.noise(.5,4,.6,(.16,1,1.5),dist=.5);p=t.noise(2.6,3);wt=t.M('MULTIPLY',w,t.ramp(p,.34,.58));mi=t.noise(.13,2)
    t.P(Base_Color=t.mul(t.attr('Col','Color'),t.ramp(fi,.3,.72,.78,1.13)),Roughness=t.M('SUBTRACT',.62,t.M('MULTIPLY',wt,.42)),Subsurface_Weight=.7,Subsurface_Radius=(1.,.42,.25),Subsurface_Scale=.0022,Coat_Weight=t.M('MULTIPLY',wt,.8),Coat_Roughness=.09,Normal=t.bump(t.M('ADD',fi,t.M('MULTIPLY',mi,.18)),.16,.85));D['turkey']=t.m
    t=NT('LOOK_SW_lettuce');w=t.attr('wet');c=t.noise(.35,3);col=t.mul(t.attr('Col','Color'),t.ramp(c,.3,.7,.85,1.12));t.P(Base_Color=col,Roughness=t.M('SUBTRACT',.60,t.M('MULTIPLY',w,.34)),Coat_Weight=t.M('MULTIPLY',w,.35),Coat_Roughness=.18,Normal=t.bump(c,.05,.7))
    tr=t.n('BsdfTranslucent');t.L.new(t.mul(col,1.7),tr.inputs[0]);mx=t.n('MixShader');mx.inputs[0].default_value=.38;t.L.new(t.b.outputs[0],mx.inputs[1]);t.L.new(tr.outputs[0],mx.inputs[2]);t.L.new(mx.outputs[0],t.out.inputs[0]);D['lettuce']=t.m
    t=NT('LOOK_SW_mayo');w=t.attr('wet');t.P(Base_Color=t.attr('Col','Color'),Roughness=t.M('SUBTRACT',.46,t.M('MULTIPLY',w,.22)),Subsurface_Weight=.8,Subsurface_Radius=(1.,.8,.5),Subsurface_Scale=.0011,Normal=t.bump(t.noise(.45,3),.06,.7));D['mayo']=t.m

    t=NT('LOOK_SW_film');uv=t.n('TexCoord').outputs['UV'];mp=t.n('Mapping');mp.inputs['Scale'].default_value=(130*MM,130*MM,1);t.L.new(uv,mp.inputs[0]);uv=mp.outputs[0]
    def cr(mm):
        a=t.n('TexVoronoi',feature='F1');b=t.n('TexVoronoi',feature='F2')
        for x in(a,b):x.inputs['Scale'].default_value=1/(mm*MM);t.L.new(uv,x.inputs['Vector'])
        return t.M('SUBTRACT',b.outputs['Distance'],a.outputs['Distance'])
    st=t.attr('stick');h=t.M('ADD',t.M('MULTIPLY',cr(3.1),.55),t.M('ADD',t.M('MULTIPLY',cr(1.2),.18),t.M('MULTIPLY',t.noise(5.,3,.5,(1,.35,1),uv),1.1)));nr=t.bump(h,.30,.55)
    lw=t.n('LayerWeight');lw.inputs[0].default_value=.5;t.L.new(nr,lw.inputs['Normal']);F=t.M('ADD',.075,t.M('MULTIPLY',.85,t.M('POWER',lw.outputs['Facing'],4.2)));gl=t.n('BsdfAnisotropic');gl.inputs['Roughness'].default_value=.11;t.L.new(nr,gl.inputs['Normal'])
    ro=t.ramp(t.noise(4.,4,.6,None,uv),.35,.7,.07,.20);t.set(gl,'Roughness',ro);tp=t.n('BsdfTransparent');tp.inputs[0].default_value=(.975,.98,.975,1);m1=t.n('MixShader');t.L.new(F,m1.inputs[0]);t.L.new(tp.outputs[0],m1.inputs[1]);t.L.new(gl.outputs[0],m1.inputs[2])
    df=t.n('BsdfDiffuse');df.inputs[0].default_value=(.80,.81,.80,1);tl=t.n('BsdfTranslucent');tl.inputs[0].default_value=(.80,.81,.80,1);m2=t.n('MixShader');m2.inputs[0].default_value=.5;t.L.new(df.outputs[0],m2.inputs[1]);t.L.new(tl.outputs[0],m2.inputs[2])
    wh=t.M('ADD',.018,t.M('MULTIPLY',t.attr('white'),t.ramp(t.noise(.8,4,.65,None,uv),.3,.7,.12,.5)));m3=t.n('MixShader');t.L.new(wh,m3.inputs[0]);t.L.new(m1.outputs[0],m3.inputs[1]);t.L.new(m2.outputs[0],m3.inputs[2]);t.L.new(m3.outputs[0],t.out.inputs[0]);D['film']=t.m
    t=NT('LOOK_SW_drop水');t.P(Base_Color=(1.,1.,1.),Roughness=.02,IOR=1.33,Transmission_Weight=1.);lp=t.n('LightPath');tp=t.n('BsdfTransparent');mx=t.n('MixShader');t.L.new(lp.outputs['Is Shadow Ray'],mx.inputs[0]);t.L.new(t.b.outputs[0],mx.inputs[1]);t.L.new(tp.outputs[0],mx.inputs[2]);t.L.new(mx.outputs[0],t.out.inputs[0]);D['drop']=t.m
    t=NT('LOOK_SW_tag');im=t.n('TexImage',image=tagimage(),extension='EXTEND');t.L.new(t.n('TexCoord').outputs['UV'],im.inputs[0]);t.P(Base_Color=im.outputs[0],Alpha=t.M('GREATER_THAN',im.outputs[1],.5),Roughness=t.ramp(t.noise(3,4),.3,.7,.42,.68),Specular_IOR_Level=.4,Normal=t.bump(t.M('ADD',t.noise(.12,3),t.noise(1.8,2)),.05,.8));D['tag']=t.m
    for k,c in(('lintA',(.030,.032,.040)),('lintB',(.028,.045,.095)),('lintC',(.55,.53,.50))):t=NT('LOOK_SW_'+k);t.P(Base_Color=c,Roughness=.75,Sheen_Weight=.4);D[k]=t.m
    t=NT('LOOK_SW_sand');n=t.noise(.5,4);t.P(Base_Color=t.mul((.62,.42,.22),t.ramp(n,.3,.7,.5,1.3)),Roughness=.28,Transmission_Weight=.35,IOR=1.54,Normal=t.bump(t.noise(.15,3),.04));D['sand']=t.m
    t=NT('LOOK_SW_lid');n=t.noise(30,6,.65);s1=t.noise(4,3,.6,(1,.03,1));s2=t.noise(5,3,.6,(.03,1,1));sc=t.M('MAXIMUM',t.ramp(s1,.64,.70),t.ramp(s2,.65,.71));g=t.noise(8,6,.7,dist=1.);c=t.n('Mix',data_type='RGBA');t.L.new(t.ramp(n,.35,.7),c.inputs[0]);c.inputs[6].default_value=(.155,.20,.215,1);c.inputs[7].default_value=(.25,.27,.255,1)
    c2=t.n('Mix',data_type='RGBA');t.L.new(t.M('MULTIPLY',t.ramp(g,.48,.72),.75),c2.inputs[0]);t.L.new(c.outputs[2],c2.inputs[6]);c2.inputs[7].default_value=(.055,.042,.030,1);c3=t.n('Mix',data_type='RGBA');t.L.new(t.M('MULTIPLY',sc,.35),c3.inputs[0]);t.L.new(c2.outputs[2],c3.inputs[6]);c3.inputs[7].default_value=(.42,.45,.45,1)
    t.P(Base_Color=c3.outputs[2],Roughness=t.M('ADD',t.ramp(t.noise(17,5,.6),.42,.6,.10,.42),t.M('MULTIPLY',sc,.25)),Subsurface_Weight=.12,Subsurface_Radius=(1.,1.,1.),Subsurface_Scale=.002,Normal=t.bump(t.M('SUBTRACT',t.noise(.7,4),t.M('MULTIPLY',sc,.9)),.10,.8));D['lid']=t.m
    return D
def fishlid(mt,root,W=340.,H=240.,T=12.):
    v=2.;x=np.arange(-W/2,W/2+.1,v);y=np.arange(-H/2,H/2+.1,v);X,Y=np.meshgrid(x,y,indexing='ij');q=np.maximum(np.abs(X)-W/2+16,0),np.maximum(np.abs(Y)-H/2+16,0);d=np.hypot(*q)-16
    d=np.maximum(d,np.maximum(np.abs(X)-W/2,np.abs(Y)-H/2));z=T-3.2+3.2*ss(-13,-10.5,d)*1.+.0;rib=np.maximum(np.exp(-((np.abs(X)-118)/2.2)**4),np.exp(-((np.abs(Y)-88)/2.2)**4))*ss(-18,-21,d);z+=1.6*rib-T*.92*ss(-2.6,-.2,d)**2
    z+=.35*vn(X,Y,0,60,95)+.12*vn(X,Y,0,9,96);cx,cy=X*(1-0),Y;s=np.where(d>0,1+(-d)/np.maximum(np.hypot(X,Y),1),1);p=np.stack([X*s,Y*s,np.maximum(z,0)],-1).reshape(-1,3);i=np.arange(X.size).reshape(X.shape)
    q=np.stack([i[:-1,:-1],i[1:,:-1],i[1:,1:],i[:-1,1:]],-1).reshape(-1,4);return tomesh('SW_lid',p,q,mt,root),T-3.2
def key_open(root,kv):
    """render script"""
    for f,v in kv:root['open']=float(v);root.keyframe_insert('["open"]',frame=f)
def make(loc=(0,0,0),rot=0,open=0.,lid=False,**kw):
    root=bpy.data.objects.new('SANDWICH',None);root.empty_display_size=.03;S=bpy.context.scene.collection.objects;S.link(root);root['open']=float(open);root.id_properties_ui('open').update(min=0.,max=1.,description='保鲜膜掀开 0..1');M=materials();body=bpy.data.objects.new('SW_body',None);body.empty_display_size=.01;S.link(body);body.parent=root
    if lid:_,z=fishlid(M['lid'],root);body.location=(0,0,(z+.25)*MM)
    B=solid([('SW_bread_low',lambda m,r:slab('SW_bread_low',0,m,r),'bread'),('SW_bread_up',lambda m,r:slab('SW_bread_up',1,m,r),'bread'),('SW_turkey',turkey,'turkey'),('SW_mayo',mayo,'mayo'),('SW_lettuce',lettuce,'lettuce')],M,body)
    up=B['SW_bread_up'];a=np.empty(len(up.data.vertices)*3,np.float32);up.data.vertices.foreach_get('co',a);x,y,z=(a.reshape(-1,3)/MM).T;w=lift(x,y);k0(up,'lift',np.c_[x+w*.16,y,z+w]);drive(up,root,'lift','smoothstep(0.35,1,o)')

    rf=np.random.default_rng(31);it=[]
    for k in range(2):
        o=B[('SW_bread_low','SW_bread_up')[k]];a=np.empty(len(o.data.vertices)*3,np.float32);o.data.vertices.foreach_get('co',a);a=a.reshape(-1,3)/MM;e=d2(a[:,0],a[:,1]);a=a[(e>-.5)&(dcrust(a[:,0],a[:,1])<-1.5)]
        for c in a[rf.choice(len(a),340)]:
            v,q=fibre(rf,rf.uniform(.35,1.15),rf.uniform(.012,.026),1.6);v=v@np.array(Euler(rf.uniform(-3.1,3.1,3)).to_matrix());v=v-v[0]+c;w=lift(v[:,0],v[:,1])*k;it.append((v,q,np.c_[v[:,0]+w*.16,v[:,1],v[:,2]+w]))
    b=np.cumsum([0]+[len(x[0]) for x in it]);v=np.concatenate([x[0] for x in it]);o=tomesh('SW_fuzz',v,np.concatenate([x[1]+c for x,c in zip(it,b)]),M['bread'],body,col=np.ones((len(v),1))*np.array([.84,.72,.50]),wet=np.zeros(len(v)));k0(o,'lift',np.concatenate([x[2] for x in it]));drive(o,root,'lift','smoothstep(0.35,1,o)')
    f,F,s,n,flip=film(M['film'],body)
    rg=np.random.default_rng(12);U,V=np.meshgrid(np.arange(*GU,GS),np.arange(*GV,GS),indexing='ij');P=F[0]

    pr=np.clip(vn(U,V,0,11,85)+.35,0,1)*ss(.35,.9,s)*(P[...,2]>3)*ss(-52,-46,U)*ss(24,16,U);pr=pr.ravel()/pr.sum();idx=rg.choice(U.size,1500,p=pr);HV,HF=ball(7,3,True);it=[]
    for i in idx:
        r=min(.075*rg.uniform(.02,1)**-.5,.42);lv=HV*np.array([r*rg.uniform(.85,1.2),r*rg.uniform(.85,1.2),-r*.62])+np.array([*rg.uniform(-.4,.4,2),-.02]);it.append((U.ravel()[i],V.ravel()[i],lv,HF[:,::-1]))
    stickon('SW_drops',M['drop'],body,F,flip,it)

    for k,cnt,L,r in(('lintA',30,(3,13),.017),('lintB',17,(3,9),.014),('lintC',10,(2,8),.012)):
        it=[];
        for i in range(cnt):
            a=rg.uniform(-46,14);b=rg.uniform(-30,16);it.append((a,b,*fibre(rg,rg.uniform(*L),r*rg.uniform(.8,1.3),rg.uniform(.5,1.5))))
        stickon('SW_'+k,M[k],body,F,flip,it)
    v,q=ball(20,13);v=v*(1+.22*vn(*(v*2.).T,1.4,86)+.10*vn(*(v*5.).T,1.4,87))[:,None]*np.array([.62,.48,.42]);v[:,2]+=.40;stickon('SW_sand',M['sand'],body,F,flip,[(-9.,-15.5,v,q)])
    tag(M['tag'],body,P,flip)
    for o in body.children:
        k=getattr(o.data,'shape_keys',None)
        if k and k.animation_data:
            for d in k.animation_data.drivers:d.driver.variables[0].targets[0].id=root

    v,q=ball(9,6);C=[];Q=[];b=0
    for i in range(46):
        r=rg.uniform(.12,.5);x=rg.uniform(-40,20);c=np.array([x,-26.-abs(rg.normal(0,2.2)),r*.6+.2]);C.append(v*(1+.35*vn(*(v*1.5+i*7).T,1.,88))[:,None]*r*np.array([1,rg.uniform(.6,1),.75])+c);Q.append(q+b);b+=len(v)
    C=np.concatenate(C);tomesh('SW_crumbs',C,np.concatenate(Q),M['bread'],body,col=np.ones((len(C),1))*np.array([.74,.60,.38]),wet=np.zeros(len(C)))
    root.location=loc;root.rotation_euler=(0,0,rot);return root
