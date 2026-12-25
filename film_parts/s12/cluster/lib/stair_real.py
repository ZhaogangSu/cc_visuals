"""render script"""
import bpy,math,random,os
import numpy as np
from mathutils import Vector,Matrix,Euler
KIT=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'props','stair_kit.blend')
Z0,FH,CY=.65,3.,-3.4;X0,X1=-14.8,-13.3;EX=-17.91;S0,S1=-4.65,-2.15;TR,RS,N=.245,.1875,8;LX=X0-N*TR;TOP=2.84;DADO=1.42;WID=.87;HOL=.009

def vn(x,y,seed=0):
    """render script"""
    r=np.random.default_rng(seed).uniform(-1,1,(64,64));xi=np.floor(x).astype(int);yi=np.floor(y).astype(int);u=x-xi;v=y-yi;u=u*u*(3-2*u);v=v*v*(3-2*v);a,b,c,d=(xi&63,(xi+1)&63,yi&63,(yi+1)&63)
    return (r[a,c]*(1-u)+r[b,c]*u)*(1-v)+(r[a,d]*(1-u)+r[b,d]*u)*v
def fbm(x,y,seed=0,o=4):return sum(vn(x*2**k+k*7.3,y*2**k+k*3.1,seed+k)*.5**k for k in range(o))/1.6
class MB:
    ATT=('h','dirt','worn')
    def __init__(s):s.v=[];s.uv=[];s.a=[];s.f=[];s.mi=[];s.n=0
    def add(s,v,f,uv=None,m=0,**at):
        v=np.asarray(v,np.float32).reshape(-1,3);n=len(v);f=np.asarray(f,np.int32).reshape(-1,4)
        s.v.append(v);s.uv.append(np.zeros((n,2),np.float32) if uv is None else np.asarray(uv,np.float32).reshape(-1,2));A=np.zeros((n,3),np.float32)
        for k,q in at.items():A[:,s.ATT.index(k)]=np.asarray(q,np.float32).ravel() if np.ndim(q) else q
        s.a.append(A);s.f.append(f+s.n);s.mi.append(np.full(len(f),m,np.int32));s.n+=n
    def grid(s,P,uv=None,m=0,keep=None,wrap=False,flip=False,**at):
        """render script"""
        r,c=P.shape[:2];i=np.arange(r*c).reshape(r,c);j=np.concatenate([i,i[:,:1]],1) if wrap else i
        q=np.stack([j[:-1,:-1],j[:-1,1:],j[1:,1:],j[1:,:-1]],-1)
        if flip:q=q[...,::-1]
        q=q[keep] if keep is not None else q.reshape(-1,4);s.add(P,q,uv,m,**at)
    def box(s,a,b,m=0,c=.002,M=None,**at):
        """render script"""
        a,b=np.minimum(a,b).astype(float),np.maximum(a,b).astype(float);c=min(c,(b-a).min()*.45);V=[];ce=(a+b)/2;h=(b-a)/2
        for ax in range(3):
            for sg in(-1,1):
                for u,w in((-1,-1),(1,-1),(1,1),(-1,1)):
                    p=np.zeros(3);p[ax]=sg*h[ax];o=[(ax+1)%3,(ax+2)%3];p[o[0]]=u*(h[o[0]]-c);p[o[1]]=w*(h[o[1]]-c);V.append(p)
        V=np.array(V);F=[];ix=lambda ax,sg,u,w:ax*8+(4 if sg>0 else 0)+{(-1,-1):0,(1,-1):1,(1,1):2,(-1,1):3}[(u,w)]
        for ax in range(3):F+=[tuple(ax*8+4+k for k in range(4)),tuple(ax*8+k for k in(3,2,1,0))]
        def at_(ax,sg):return ix(ax,sg[ax],sg[(ax+1)%3],sg[(ax+2)%3])
        for ax in range(3):
            o1,o2=(ax+1)%3,(ax+2)%3
            for p in(-1,1):
                for q in(-1,1):
                    g=[0,0,0];g[o1]=p;g[o2]=q;lo,hi=list(g),list(g);lo[ax]=-1;hi[ax]=1;f=[at_(o1,lo),at_(o1,hi),at_(o2,hi),at_(o2,lo)];F.append(f if p*q<0 else f[::-1])
        for sx in(-1,1):
            for sy in(-1,1):
                for sz in(-1,1):
                    g=(sx,sy,sz);t=[at_(0,g),at_(1,g),at_(2,g)];t=t if sx*sy*sz>0 else t[::-1];F.append(t+[t[2]])
        V=V+ce;uv=np.stack([V[:,0]+V[:,1],V[:,2]],-1)
        if M is not None:V=np.array([M@Vector(p) for p in V])
        s.add(V,F,uv,m,**at)
    def lathe(s,pr,n=16,m=0,M=None,**at):
        pr=np.asarray(pr,float);t=np.arange(n)/n*2*np.pi;P=np.stack([pr[:,:1]*np.cos(t),pr[:,:1]*np.sin(t),np.repeat(pr[:,1:2],n,1)],-1);uv=np.stack([np.repeat(t[None]*.03,len(pr),0),np.repeat(pr[:,1:2],n,1)],-1)
        if M is not None:P=xf(P,M)
        s.grid(P,uv,m,wrap=True,**at)
    def sweep(s,pf,path,m=0,closed=True,up=(0,0,1),cap=True,u0=0,**at):
        """render script"""
        P=[Vector(p) for p in path];pf=np.asarray(pf,float);R=[];L=[u0]
        for i,p in enumerate(P):
            a=(p-P[i-1]).normalized() if i else None;b=(P[i+1]-p).normalized() if i<len(P)-1 else None;d=(a+b).normalized() if a and b else (a or b);U=Vector(up)
            if abs(d.dot(U))>.98:U=Vector((0,1,0)) if abs(d.y)<.9 else Vector((1,0,0))
            sd=d.cross(U).normalized();u=sd.cross(d).normalized();k=1/max(.4,math.sqrt((1+a.dot(b))/2)) if a and b else 1
            tn=(b-a) if a and b else None;tn=tn.normalized() if tn is not None and tn.length>1e-4 else None
            ring=[]
            for x,y in pf:
                o=sd*x+u*y
                if tn:o+=tn*o.dot(tn)*(k-1)
                ring.append(p+o)
            R.append(ring);L.append(L[-1]+((P[i+1]-p).length if b else 0))
        R=np.array([[tuple(q) for q in r] for r in R]);e=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(pf,axis=0),axis=1))]);uv=np.stack(np.meshgrid(L[:len(P)],e,indexing='ij'),-1);s.grid(R,uv,m,wrap=closed,flip=True,**at)
        if cap and closed:
            for r,fl in((R[0],0),(R[-1],1)):
                n=len(r);c=np.concatenate([r,r.mean(0)[None]]);F=[(j,(j+1)%n,n,n) if fl else ((j+1)%n,j,n,n) for j in range(n)];s.add(c,F,None,m,**{k:v for k,v in at.items() if not np.ndim(v)})
    def tube(s,path,r,n=8,m=0,**at):t=np.arange(n)/n*2*np.pi;s.sweep(np.stack([r*np.cos(t),r*np.sin(t)],-1),path,m,**at)
    def obj(s,name,mats,col=None,smooth=35):
        V,U,A,F,MI=(np.concatenate(q) if q else np.zeros((0,k)) for q,k in((s.v,3),(s.uv,2),(s.a,3),(s.f,4),(s.mi,1)));F=F.astype(np.int32);tri=F[:,3]==F[:,2];lt=np.where(tri,3,4);ls=np.concatenate([[0],np.cumsum(lt)[:-1]]);mask=np.ones(F.shape,bool);mask[tri,3]=False;lv=F[mask]
        me=bpy.data.meshes.new(name);me.vertices.add(len(V));me.vertices.foreach_set('co',V.ravel());me.loops.add(len(lv));me.loops.foreach_set('vertex_index',lv);me.polygons.add(len(F));me.polygons.foreach_set('loop_start',ls.astype(np.int32))
        for m in mats if isinstance(mats,(list,tuple)) else [mats]:me.materials.append(mat(m) if isinstance(m,str) else m)
        me.polygons.foreach_set('material_index',MI.ravel().astype(np.int32));me.uv_layers.new(name='UVMap').data.foreach_set('uv',U[lv].astype(np.float32).ravel())
        for i,k in enumerate(s.ATT):
            if A[:,i].any():me.attributes.new(k,'FLOAT','POINT').data.foreach_set('value',A[:,i].astype(np.float32))
        me.update(calc_edges=True);me.validate()
        if smooth:me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),bool))
        if smooth and smooth<180:me.set_sharp_from_angle(angle=math.radians(smooth))
        o=bpy.data.objects.new(name,me)
        if col:col.objects.link(o)
        return o
def xf(P,M):M=np.array(M);return P@M[:3,:3].T+M[:3,3]
def mat(n):return bpy.data.materials[n]
def hollow(w,d):
    """render script"""
    return HOL*np.exp(-((w-.44)/.19)**2)*(.35+.65*np.exp(-np.maximum(d,0)/.10))
def line(x,side):
    """render script"""
    t=np.clip((X0-x)/(X0-LX),0,1)*1.5;return Z0+(t if side=='S' else 3-t)
def surface(x,y,z,hw=.38):
    """render script"""
    if x>X0 or x<LX:return z
    if S0<y<CY-hw:k=(X0-x)/TR;return z-float(hollow((y-S0)*WID/(CY-hw-S0),(k-math.floor(k))*TR+.025))
    if CY+hw<y<S1:k=(x-LX)/TR;return z-float(hollow((S1-y)*WID/(S1-CY-hw),(k-math.floor(k))*TR+.025))
    return z
def step_z(x,y,f):
    """render script"""
    z=Z0+f*FH
    if x>X0:return z
    if y<CY and x>LX:return z+(math.floor((X0-x)/TR)+1)*RS
    if x<=LX:return z+1.5
    return z+1.5+(math.floor((x-LX)/TR)+1)*RS

def _kit():
    c=bpy.data.collections.get('stair_kit')
    if not c:
        with bpy.data.libraries.load(KIT,link=False) as (a,b):b.collections=['stair_kit']
        c=b.collections[0]
    return c
class Put:
    def __init__(s,kit,col):
        s.g={};s.col=col;s.new=[]
        for o in kit.all_objects:s.g.setdefault(o['grp'],[]).append(o)
    def __call__(s,g,loc=(0,0,0),rot=(0,0,0),scale=(1,1,1),parent=None,color=None,name=None):
        M=Matrix.Translation(loc)@Euler(rot).to_matrix().to_4x4()@Matrix.Diagonal((*((scale,)*3 if isinstance(scale,(int,float)) else scale),1));R=[]
        for o in s.g[g]:
            k=bpy.data.objects.new(name or 'SR_'+g,o.data);s.col.objects.link(k)
            if parent:k.parent=parent
            k.matrix_local=M@Matrix(o['m'] and [o['m'][i*4:i*4+4] for i in range(4)] or Matrix())
            if color:k.color=(*color,1)
            R.append(k);s.new.append(k)
        return R

HOLES_E=[(-7.1,-6.1),(-.7,.3)];HOLES_W=HOLES_E
def cols(a,b,extra,step):
    e=sorted({a,b,*[q for q in extra if a<q<b]});r=[]
    for p,q in zip(e,e[1:]):n=max(1,round((q-p)/step));r+=list(np.linspace(p,q,n+1)[:-1])
    return np.array(r+[b])
def wall(B,org,ax,nrm,a,b,z0,z1,holes=(),ht=2.12,seed=0,hfun=None,flat=None,step=.05,amp=.010):
    """render script"""
    U=cols(a,b,[q for h in holes for q in h],step);Zs=cols(z0,z1,[z0+ht] if holes else [],step);u,z=np.meshgrid(U,Zs)
    e=np.minimum(np.minimum(u-a,b-u),np.minimum(z-z0,z1-z))
    for p,q in holes:e=np.minimum(e,np.hypot(np.maximum(np.maximum(p-u,u-q),0),np.maximum(z-z0-ht,0)))
    fade=np.clip(e/.10,0,1);d=np.clip(.45+.75*fbm(u*1.1+seed*3.7,z*.9,seed)+.25*vn(u*7,z*7,seed+5),0,1)
    bl=np.clip((vn(u*.8+9,z*.8,seed+9)-.25)*2,0,1);d=(d*(1-bl*.8)+.12*vn(u*14,z*14,seed+3)*bl)*amp*fade
    if flat:d*=np.clip(np.maximum(np.maximum(flat[0]-u,u-flat[1]),np.maximum(flat[2]-z,z-flat[3]))/.10,0,1)
    d=np.maximum(d,0);P=np.zeros((*u.shape,3));P[...,ax]=u;P[...,1-ax]=org-nrm*d;P[...,2]=z
    uc,zc=(U[:-1]+U[1:])/2,(Zs[:-1]+Zs[1:])/2;k=np.ones((len(zc),len(uc)),bool)
    for p,q in holes:k&=~((zc[:,None]<z0+ht)&(uc[None]>p)&(uc[None]<q))
    h=hfun(u,z) if hfun else z-z0;B.grid(P,np.stack([u+seed*1.37,z],-1),0,keep=k,flip=(nrm>0)==(ax==0),h=h)
OGEE=[(-.02,-.03),(.004,-.03),(.008,-.022),(.013,-.014),(.020,-.006),(.021,.004),(.014,.011),(.016,.018),(.010,.026),(-.02,.028)]
BASE=[(-.02,0),(.018,0),(.018,.118),(.014,.124),(.016,.134),(.010,.146),(.006,.150),(-.02,.152)]
def trim(B,pf,path,nrm,**k):
    """render script"""
    d=(Vector(path[1])-Vector(path[0]));sd=d.cross(Vector((0,0,1)));s=1 if sd.dot(Vector(nrm))>0 else -1;q=[(x*s,y) for x,y in pf];B.sweep(q if s>0 else q[::-1],path,**k)
def tiles(B,zt=.6518,box=(-15.9,-12.4,-4.4,-2.4),ground=True,sd=12,HXP=.0254):
    """render script"""
    r=np.random.default_rng(sd);ry=HXP*.8660254;xa,xb,ya,yb=box;I=np.arange(math.ceil(ya/ry),math.floor(yb/ry)+1);J=np.arange(math.ceil(xa/HXP),math.floor(xb/HXP)+1);i,j=np.meshgrid(I,J,indexing='ij');x=(j+.5*(i%2))*HXP;y=i*ry;x,y=x.ravel(),y.ravel()
    k=((x<X1-.012)&(y>-4.4)&(y<-2.4)|(x>=X1-.012)&(y>-4.186)&(y<-2.614))&~((x<X0+.01)&(y<CY-.40)) if ground else (x<xb-.012)&(x>xa+.012)
    n=vn(x*3,y*3,77);miss=(r.random(len(x))<.004)|((n>.82)&(r.random(len(x))<.55));k&=~miss;x,y=x[k],y[k];n=len(x)
    a=np.arange(6)*np.pi/3+np.pi/6;R=HXP/math.sqrt(3);rings=((.72,0),(.915,-.00005),(.955,-.0007),(.955,-.0035));rot=r.normal(0,.012,n);sz=1-np.abs(r.normal(0,.006,n));tx,ty=r.normal(0,.007,n),r.normal(0,.007,n);zz=zt+np.clip(r.normal(0,.00010,n),-.0002,.0002);V=np.zeros((n,24,3));chip=r.random(n)<.10;cc=r.integers(0,6,n);cs=r.uniform(.12,.42,n)
    for q,(rr,dz) in enumerate(rings):
        for c in range(6):
            s=rr*sz*np.where(chip&(cc==c),1-cs*(1 if q>1 else (.8 if q==1 else .25)),1);X=np.cos(a[c]+rot)*R*s;Y=np.sin(a[c]+rot)*R*s;e=q*6+c;V[:,e,0]=x+X;V[:,e,1]=y+Y;V[:,e,2]=zz+dz+np.clip(tx*X+ty*Y,-.0001,.0001)-np.where(chip&(cc==c)&(q<2),.0006*q+.0001,0)
    F=[(0,1,2,3),(0,3,4,5)]+[(q*6+(c+1)%6,q*6+c,(q+1)*6+c,(q+1)*6+(c+1)%6) for q in range(3) for c in range(6)];F=np.array(F)
    B.add(V,(F[None]+np.arange(n)[:,None,None]*24).reshape(-1,4),V[:,:,:2])

def apply(hw=.38,props=True,seed=11,side=True):
    O=bpy.data.objects;C=bpy.data.collections;M=bpy.data.materials;sc=bpy.context.scene;rnd=random.Random(seed)
    if 'STAIR_REAL' in C:return bpy.app.driver_namespace.get('stair_real')
    kit=_kit();col=C.new('STAIR_REAL');par=C['楼道'];par.children.link(col);P=Put(kit,col);new=[];wscale=(1.25-hw)/WID
    def done(B,n,m,smooth=35,color=None):
        o=B.obj(n,m,col,smooth)
        if color:o.color=(*color,1)
        new.append(o);return o

    m1=O['楼道_1层'].data;z=[v.co.z for v in m1.vertices];assert abs(max(z)-4.70)<.02 and abs(min(z)-.49)<.01,'楼梯间的位置变了'

    KILL=('大理石踏步','踢面铁','黑漆铁','扶手木','灯座白','日光灯管','漆过的管子','门垫','碎纸','楼道墙','信箱铜','暗处','镀铬');SW={'楼道马赛克':'SR_hex','楼道天花':'SR_ceiling'};em={}
    import bmesh
    for f in range(1,7):
        t=M['日光灯管'].copy();t.name=f'灯管{f}';em[f]=t.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
    for f in(*range(1,7),0):
        ob=O[f'楼道_{f}层' if f else '楼道_进门'];me=ob.data
        if f:
            n=len(me.vertices);a=np.empty(n*3,np.float32);me.vertices.foreach_get('co',a);a=a.reshape(-1,3);k=(a[:,0]>-16.95)&(a[:,0]<-14.6)&(np.abs(a[:,1]-CY)<.3)
            if f==6:k&=a[:,0]<-14.8
            a[k,1]+=np.sign(a[k,1]-CY)*(hw-.12);me.vertices.foreach_set('co',a.ravel())
        dead={i for i,m in enumerate(me.materials) if m and m.name.startswith(KILL) and not(f==0 and m.name.startswith(('灯座','日光')))};b=bmesh.new();b.from_mesh(me);bmesh.ops.delete(b,geom=[q for q in b.faces if q.material_index in dead],context='FACES');b.to_mesh(me);b.free()
        for i,m in enumerate(me.materials):
            if m and m.name in SW:me.materials[i]=M[SW[m.name]]
            elif m and m.name=='日光灯管' and f:me.materials[i]=M[f'灯管{f}']
            elif m and m.name=='门框漆':me.materials[i]=M['SR_door']
        ob.color=(.055,.020,.014,1);me.update()

    B=MB();E0=(-4.2,-2.6)
    for f in range(6):
        z=Z0+f*FH;t=z+TOP
        wall(B,X1,1,-1,-8.,1.2,z,t,HOLES_E+([E0] if f==0 else []),seed=f*4+1)
        fl=(-5.7,-4.9,12.9,14.1) if f==4 else None
        wall(B,X0,1,1,-8.,S0,z,t,HOLES_W[:1],seed=f*4+2,flat=fl);wall(B,X0,1,1,S1,1.2,z,t,HOLES_W[1:],seed=f*4+3)
        wall(B,-8.,0,1,X0,X1,z,t,seed=f*4+4);wall(B,1.2,0,-1,X0,X1,z,t,seed=f*4+5)
    zt=Z0+5*FH+TOP
    for y,s,n in((S0,'S',1),(S1,'N',-1)):wall(B,y,0,n,EX,X0,Z0-.15,zt,seed=40+(n>0),hfun=lambda x,z,s=s:np.mod(z-line(x,s),3.))
    wall(B,EX,1,1,S0,S1,Z0-.15,zt,seed=45,hfun=lambda x,z:np.mod(z-Z0-1.5,3.))
    for y,n in((E0[0],1),(E0[1],-1)):wall(B,y,0,n,X1,-9.0,Z0,Z0+2.7,seed=50+n)
    for y in(S0,S1):
        a=np.arange(10)/10*2*np.pi;zs=np.arange(Z0,zt,.25);q=np.stack([np.repeat((X0-.011+.013*np.cos(a))[None],len(zs),0),np.repeat((y+(-.011 if y==S0 else .011)+.013*np.sin(a))[None],len(zs),0),np.repeat(zs[:,None],10,1)],-1);B.grid(q,q[...,1:]+q[...,:1],wrap=True,h=np.mod(q[...,2]-Z0,3.))
    done(B,'SR_墙','SR_wall',60)

    B=MB()
    def runs(a,b,H,g=0.):
        r=[];p=a
        for h0,h1 in H:r.append((p,h0-g));p=h1+g
        r.append((p,b));return r
    for f in range(6):
        z=Z0+f*FH;zz=z+DADO+.012
        for x,n,(a,b),H in((X1,(-1,0,0),(-8.,1.2),sorted(HOLES_E+([E0] if f==0 else []))),(X0,(1,0,0),(-8.,S0),HOLES_W[:1]),(X0,(1,0,0),(S1,1.2),HOLES_W[1:])):
            for p,q in runs(a,b,H):
                if q-p>.03:trim(B,OGEE,[(x,p,zz),(x,q,zz)],n,cap=False);trim(B,BASE,[(x,p,z-.004),(x,q,z-.004)],n,cap=False)
        for y,n in((-8.,(0,1,0)),(1.2,(0,-1,0))):trim(B,OGEE,[(X0,y,zz),(X1,y,zz)],n,cap=False);trim(B,BASE,[(X0,y,z-.004),(X1,y,z-.004)],n,cap=False)
        if f<5:
            trim(B,OGEE,[(X0,S0,zz),(LX,S0,zz+1.5),(EX,S0,zz+1.5)],(0,1,0),cap=False);trim(B,OGEE,[(EX,S1,zz+1.5),(LX,S1,zz+1.5),(X0,S1,zz+3)],(0,-1,0),cap=False);trim(B,OGEE,[(EX,S0,zz+1.5),(EX,S1,zz+1.5)],(1,0,0),cap=False)
            m_=z+1.496;trim(B,BASE,[(LX,S0,m_),(EX,S0,m_)],(0,1,0),cap=False);trim(B,BASE,[(LX,S1,m_),(EX,S1,m_)],(0,-1,0),cap=False);trim(B,BASE,[(EX,S0,m_),(EX,S1,m_)],(1,0,0),cap=False)
    for y,n in((E0[0],(0,1,0)),(E0[1],(0,-1,0))):trim(B,OGEE,[(X1,y,Z0+DADO+.012),(-10.3,y,Z0+DADO+.012)],n);trim(B,BASE,[(X1,y,Z0-.004),(-10.3,y,Z0-.004)],n)
    done(B,'SR_线脚','SR_door',40,(.060,.014,.010))

    ys_,yn_=CY-hw,CY+hw
    for f in range(5):
        z=Z0+f*FH
        for fl in range(2):
            for i in range(N):
                if fl==0:loc=(X0-i*TR,S0,z+(i+1)*RS);r=math.pi/2
                else:loc=(LX+i*TR,S1,z+1.5+(i+1)*RS);r=-math.pi/2
                k=rnd.randrange(6);P(f'tread{k}',loc,(0,0,r),(wscale,1,1));P(f'riser{(i+k)%2}',loc,(0,0,r),(wscale,1,1))
        for j in range(3):P(f'slab{(j+f)%3}',(EX,S0+j*2.5/3,z+1.5))

    B=MB();ST=[(-.015,-.12),(.015,-.12),(.019,-.114),(.019,-.104),(.013,-.098),(.011,-.088),(.011,.086),(.014,.096),(.020,.102),(.020,.114),(.014,.122),(-.014,.122),(-.020,.114),(-.020,.102),(-.014,.096),(-.011,.086),(-.011,-.088),(-.013,-.098),(-.019,-.104),(-.019,-.114)]
    FA=[(-.03,-.17),(.004,-.17),(.010,-.162),(.010,-.148),(.004,-.140),(.003,-.05),(.007,-.040),(.013,-.034),(.013,-.022),(.004,-.016),(-.03,-.016)]
    W=MB();a=np.linspace(0,2*np.pi,22,endpoint=False);RL=[(.0285*math.copysign(abs(math.cos(t))**.8,math.cos(t))*(1-.16*(-.75<math.sin(t)<-.05)),.0235*math.copysign(abs(math.sin(t))**.8,math.sin(t))) for t in a]
    gap=(-3.60,-3.20)
    def bal(x,y,z,h):P('baluster',(x,y,z),(0,0,rnd.choice((0,math.pi/2))+rnd.uniform(-.05,.05)),(1,1,h/.9))
    def newel(x,y,z):P('newel',(x,y,z),(rnd.uniform(-.004,.004),rnd.uniform(-.004,.004),rnd.uniform(-.02,.02)))
    ya,yb=CY-hw-.03,CY+hw+.03
    for f in range(5):
        z=Z0+f*FH
        for fl,(xa,za,dr,y0,y1,yr) in enumerate(((X0,z,-1,S0,ys_,ya),(LX,z+1.5,1,yn_,S1,yb))):
            for y in(y0+.015,y1-.015):B.sweep(ST,[(xa-dr*.05,y,za),(xa+dr*N*TR,y,za+1.48)])
            h=lambda x:za+(x-xa)*dr/TR*RS+RS*.5+.86
            for i in range(N*2):
                x=xa+dr*(i+.5)*TR/2;zb=za+(i//2+1)*RS
                if (f,fl,i) in((2,0,9),(0,1,4)):continue
                bal(x,yr,zb-.002,h(x)-zb-.012)
            a_,b_=xa-dr*.0245,xa+dr*(N*TR+.03);W.sweep(RL,[(a_,yr,h(a_)),(b_,yr,h(b_))],up=(0,0,1),u0=f*1.7+fl)
            newel(a_+dr*.0,yr,za);newel(b_,yr,za+1.5)

        B.sweep(FA,[(LX,ys_,z+1.5),(LX,yn_,z+1.5)],cap=False)
        W.sweep(RL,[(LX-.04,ya,z+1.5+.932),(LX-.04,yb,z+1.5+.932)],u0=3+f)
        for i in range(8):
            y=ya+(i+1)*(yb-ya)/9
            if not(f==3 and gap[0]-.02<y<gap[1]+.02):bal(LX-.04,y,z+1.5-.001,.912)

        zz=z+3;B.sweep([(-x,y) for x,y in FA][::-1],[(X0,ys_ if f<4 else S0,zz),(X0,yn_,zz)],cap=False)
        a0=ya if f<4 else S0+.02;W.sweep(RL,[(X0+.03,a0,zz+.932),(X0+.03,yb,zz+.932)],u0=5+f);nn=round((yb-a0)/.098)
        for i in range(nn-1):
            y=a0+(i+1)*(yb-a0)/nn
            if not(f in(0,3) and gap[0]-.02<y<gap[1]+.02):bal(X0+.03,y,zz-.001,.912)
        if f==4:newel(X0+.03,yb,zz)
    done(B,'SR_铁梁','SR_iron');done(W,'SR_扶手','SR_wood',60)

    B=MB();pf=np.array([(.079,-.020),(.0785,-.0006),(.077,.0002)]+[(q,.0004) for q in np.linspace(.070,.002,12)]+[(-.006,.0001),(-.0105,-.0014),(-.0135,-.0045),(-.0148,-.0085),(-.0150,-.0130),(-.0142,-.0175),(-.0115,-.0215),(-.006,-.0240),(.004,-.0245)])
    for f in range(1,6):
        z=Z0+f*FH;y0,y1=(ys_ if f<5 else S0)+.002,yn_-.002;rc=np.random.default_rng(300+f);ys=list(np.linspace(y0,y1,int((y1-y0)/.007)));ch=[]
        for k in range(int((y1-y0)*9)):c_=rc.uniform(y0,y1);s_=rc.uniform(.005,.024);ch.append((c_,s_,rc.uniform(.5,1.)));ys+=list(np.linspace(c_-s_*1.1,c_+s_*1.1,12))
        ys=np.unique(np.clip(ys,y0,y1));Y=np.repeat(ys[:,None],len(pf),1);X=np.repeat(pf[None,:,0],len(ys),0).copy();Zr=np.repeat(pf[None,:,1],len(ys),0).copy();nn=vn(Y*70,X*70+Zr*70,310+f);ex=np.clip((.055-X)/.07,0,1)
        Zr-=np.clip(Zr+.016,0,.016)/.016*ex*(.0025*np.exp(-((Y-CY-.05)/.26)**2)+.0006*np.clip(fbm(Y*7,X*7,320+f),0,1))
        cd=0*Y
        for c_,s_,a_ in ch:d=np.sqrt((Y-c_)**2+((X+.013)*1.1)**2+((Zr+.002)*1.1)**2)*(1+.25*nn);k=np.clip((s_-d)/s_,0,1)**.7*s_*a_;X+=k*.6*(1+.2*nn);Zr-=k*.55;cd=np.maximum(cd,np.clip(k/s_*6,0,1)*.6)
        B.grid(np.stack([X0+X,Y,z+Zr],-1),np.stack([Y+f*1.7,X],-1),dirt=np.clip(np.exp(-(.079-X)/.010)+.25+.5*np.clip(fbm(Y*4,X*12,330+f),0,1)+(Zr<-.012)*.5+cd,0,1),worn=np.exp(-((Y-CY)/.3)**2))
    done(B,'SR_井口石条','SR_marble')

    for n_,f,bx in(('SR_六角砖5',5,(X0+.079,X1,-7.35,-2.1)),('SR_六角砖2',2,(X0+.079,X1,-4.3,-1.2))):
        z=Z0+(f-1)*FH;B=MB();tiles(B,z,bx,False,20+f);done(B,n_,'SR_hex',50);B=MB();x0_,x1_,y0_,y1_=bx;B.add([(x0_,y0_,z-.0016),(x1_,y0_,z-.0016),(x1_,y1_,z-.0016),(x0_,y1_,z-.0016)],[(0,1,2,3)]);done(B,n_+'缝','SR_grout')
        me=O[f'楼道_{f}层'].data;n=len(me.vertices);a=np.empty(n*3,np.float32);me.vertices.foreach_get('co',a);a=a.reshape(-1,3);k=np.abs(a[:,2]-z)<.0005;k&=(a[:,0]>X0-.001);a[k,2]-=.002;me.vertices.foreach_set('co',a.ravel());me.update()
        for y0,y1 in((-8.,bx[2]),(bx[3],1.2)):B=MB();B.add([(X0+.079,y0,z),(X1,y0,z),(X1,y1,z),(X0+.079,y1,z)],[(0,1,2,3)]);done(B,f'SR_楼面{f}','SR_hex')
    B=MB();tiles(B);done(B,'SR_六角砖','SR_hex',50);B=MB();B.add([(-15.9,-4.4,.6503),(-12.4,-4.4,.6503),(-12.4,-2.4,.6503),(-15.9,-2.4,.6503)],[(0,1,2,3)],[(0,0),(3.5,0),(3.5,2),(0,2)]);done(B,'SR_砖缝','SR_grout')

    B=MB()
    for f in range(6):
        z=Z0+f*FH;t=z+TOP
        for y in(-7.95,1.15):
            B.tube([(X0+.12,y,z),(X0+.12,y,t)],.040,14);q=rnd.uniform(.5,1.9)
            for a_,b_,r_ in((0,.018,.075),(TOP-.018,TOP,.075),(q,q+.075,.047)):B.lathe([(.03,a_),(r_,a_),(r_*.97,b_),(.03,b_)],14,M=Matrix.Translation((X0+.12,y,z)))
        xp,yp=X1-.055,-3.02
        if f:
            B.tube([(xp,yp,z),(xp,yp,t)],.0215,12)
            for a_,b_,r_ in((0,.008,.048),(TOP-.008,TOP,.048),(1.1,1.135,.027)):B.lathe([(.02,a_),(r_,a_),(r_*.9,b_),(.02,b_)],14,M=Matrix.Translation((xp,yp,z)))
        yl,xl=CY+.15,X0+.56;ye=rnd.uniform(-2.35,-2.2) if f else -2.42;c=.0105;zc=t-c-.002
        zb=z+rnd.uniform(1.95,2.15);B.tube([(xl,yl+.62,zc),(xl,ye-.03,zc),(xl+.03,ye,zc),(X1-.045,ye,zc),(X1-c-.004,ye,zc-.04),(X1-c-.004,ye,zb)],c,8);P('jbox',(X1,ye,zb-.05),(0,0,-math.pi/2))
        for q in(z+2.6,z+2.3):B.box((X1-.026,ye-.022,q),(X1-.0,ye+.022,q+.016),c=.001)
        ys=[ye-.03]
        for k,(a_,b_) in enumerate(((ye,-.72),(ye,-6.08))):
            pt=[(X1-.007,ye+(b_-ye)*u_,z+1.62+.35*(1-u_)**6-.035*math.sin(u_*math.pi*3+f+k)**2+k*.02) for u_ in np.linspace(0,1,26)];B.tube(pt,.0035,6)
    B.tube([(EX+.013,-3.92,Z0),(EX+.013,-3.92,zt)],.0115,8)
    for q in np.arange(Z0+.4,zt,.95):B.box((EX,-3.945,q),(EX+.027,-3.895,q+.016),c=.001)
    done(B,'SR_管线','SR_pipe',50)

    for f in range(1,7):
        z=Z0+(f-1)*FH+TOP;c=(X0+.56,CY+.15,z);P('fixture',c)
        o=P('tube',(c[0],c[1],z-.085))[0]
        o.data=o.data.copy();o.data.materials[0]=M[f'灯管{f}'];o.name=f'SR_灯管{f}'
        if f==5:P('diffuser',(c[0],c[1],z-.050))
        if f==3:P('diffuser',(c[0],c[1]+.012,z-.050),(-.055,.10,.01),(1,1,1))
        if f in(1,6):P('diffuser_half',(c[0],c[1],z-.050))

    DC=[(.050,.030,.020),(.018,.034,.028),(.045,.040,.032),(.070,.018,.013),(.030,.024,.020)]
    stk=random.Random(5)
    for f in range(1,7):
        for a in'ABCD':
            d=O['门_%d%s'%(f,a)];fr=O['框%d%s'%(f,a)];c=(.060,.024,.016) if (f,a)==(5,'A') else (.022,.024,.025) if (f,a)==(2,'C') else stk.choice(DC);d.color=(*c,1);fr.color=(.058,.016,.011,1);me=d.data
            for o in(d,fr):
                for i,m in enumerate(o.data.materials):
                    if m and m.name.startswith(('门漆','门框漆')):o.data.materials[i]=M['SR_door']
                    elif m and m.name=='石门槛':o.data.materials[i]=M['SR_marble']
            k={i for i,m in enumerate(me.materials) if m and m.name.startswith('牌_')};b=bmesh.new();b.from_mesh(me);bmesh.ops.delete(b,geom=[q for q in b.faces if q.material_index in k],context='FACES');b.to_mesh(me);b.free()
            P('door_trim',parent=d,color=c);mid=-.426
            for j,ch in enumerate(f'{f}{a}'):P('ch_'+ch,(-.0232,mid+.027-.054*j+stk.uniform(-.002,.002),1.575+stk.uniform(-.003,.003)),(stk.uniform(-.05,.05) if (f,a) not in((2,'C'),(5,'A')) else .03*(j*2-1),0,0),parent=d)
            P('peephole',(-.0225,mid,1.5),parent=d)
            for j in range(stk.choice((0,1,1,2,3))):
                k=stk.choice((0,1,2,3,4,5,6,8,9,10,11,12,13,14,14,13));s=stk.uniform(.06,.10);y=mid+stk.uniform(-.17,.17);q=stk.uniform(1.18,1.44) if stk.random()<.6 else stk.uniform(.4,.85)
                if (f,a)!=(5,'A'):sticker(P,(-.0236,y,q),s,k,stk.uniform(-.25,.25),d)
            if (f,a)==(5,'A'):sticker(P,(-.0236,mid+.22,1.52),.075,0,.06,d);sticker(P,(-.0236,mid-.17,.70),.05,3,.3,d);sticker(P,(-.0236,mid-.05,.62),.045,1,-.4,d);sticker(P,(-.0236,mid+.09,.71),.05,6,.2,d)

    if props:_dress(P,O,M,done,rnd)
    sl={}
    if side:sl=_side(col,done,rnd)
    bpy.context.view_layer.update();new+=P.new
    info=dict(lamps={f:f'灯_楼道{f}' for f in range(1,7)},tubes={f:f'灯管{f}' for f in range(1,7)},emit=em,side=sl,objects=new);info['lamps'][0]='灯_门厅';bpy.app.driver_namespace['stair_real']=info;print('楼梯间',len(new),'个物体');return info
WARM=(3,4)
def _side(col,done,r):
    """render script"""
    d={}
    def L(n,loc,to,e,c,sx,sy):
        q=bpy.data.lights.new(n,'AREA');q.shape='RECTANGLE';q.size=sx;q.size_y=sy;q.energy=e;q.color=c;o=bpy.data.objects.new(n,q);col.objects.link(o);o.location=loc;o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler();o.visible_camera=False;return o
    for f in range(1,6):
        z=Z0+(f-1)*FH;w=f in WARM;d[f]=L(f'灯_侧{f}',(X1-.10,-1.75,z+1.72),(-15.2,-3.9,z+.75),3.2 if w else 4.5,(1,.56,.25) if w else (.74,1,.86),.10,.22).name
        if w:
            x,y,s=((X1,-.2,-1) if f==3 else (X0,-.2,1));L(f'灯_门下{f}',(x+s*.012,y,z+.020),(x+s*1.,y,z-.10),1.6,(1,.50,.19),.80,.012)
            B=MB();B.box((x-.02,y-.415,z+.0190),(x+.02,y+.415,z+.0285),c=.0005);m=bpy.data.materials.get('SR_门下光') or bpy.data.materials.new('SR_门下光');m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'];b.inputs['Emission Color'].default_value=(1,.46,.15,1);b.inputs['Emission Strength'].default_value=9;done(B,f'SR_门下光{f}',m,0)
    return d
def sticker(P,loc,s,k,a,parent=None,axis='door'):
    o=P(f'sticker{k}',loc,(a,0,0),(1,s,s),parent=parent);return o
def _dress(P,O,M,done,r):
    z=lambda f:Z0+(f-1)*FH

    for f,a,x,y in((1,'B',X0+.34,-6.55),(1,'C',X1-.34,-.16),(2,'A',X1-.33,-6.58),(2,'D',X0+.34,-.22),(3,'A',X1-.34,-6.6),(3,'B',X0+.35,-6.56),(3,'D',X0+.33,-.2),(4,'D',X0+.33,-.18),(4,'C',X1-.36,-.24),(5,'B',X0+.33,-6.72),(5,'C',X1-.34,-.15),(6,'B',X0+.34,-6.6),(6,'C',X1-.35,-.24)):P(f'mat{(f+ord(a))%2}',(x,y,z(f)+.001),(0,0,r.uniform(-.14,.14)+(math.pi if x<-14 else 0)))
    P('radiator',(X1-.150,-4.02,z(5)));B=MB();xp,yp,q=X1-.055,-3.02,z(5)+.095
    B.tube([(xp,yp,q),(xp-.03,yp-.06,q),(X1-.150,yp-.12,q),(X1-.150,-3.70,q)],.0135,10);done(B,'SR_暖气支管','SR_pipe',50)
    P('mopbucket',(-14.42,-3.78,z(3)),(0,0,2.2));P('sled',(X1-.155,-5.05,z(5)+.0),(0,0,0))
    P('trashbag',(-14.47,-7.62,z(5)),(0,0,.6),1.);P('trashbag',(-14.50,-7.50,z(3)),(0,0,2.4),.92);P('trashbag',(-14.15,-7.70,z(3)),(0,0,4.),.8);P('trashbag',(-14.47,.72,z(4)),(0,0,1.2),.95);P('trashbag',(-13.62,.80,z(2)),(0,0,3.3),.85)
    P('cardbox',(-13.62,-7.62,z(5)),(0,0,.35));P('cardbox',(-13.68,.82,z(1)),(0,0,1.9))
    P('boots',(X1-.17,.50,z(5)),(0,0,-1.75));P('boots',(X0+.17,-5.90,z(4)),(0,0,1.4))
    P('mailbox',(-12.4,-2.6,Z0+.95))
    P('note',(-12.3,-4.189,Z0+1.42),(0,.03,math.pi))

    for x,y,f,k,s in((-12.65,-3.95,1,0,0),(-12.3,-3.02,1,2,1),(-11.7,-3.70,1,5,2),(-11.35,-2.95,1,1,0),(-11.9,-2.86,1,3,1),(-10.9,-3.5,1,4,2),(-13.55,-4.95,1,6,0),(-13.75,-5.3,1,0,1),(-14.4,-1.55,1,3,2),(-13.6,-1.3,2,2,0),(-14.35,-5.1,2,0,2),(-13.62,-1.75,2,6,1),(-14.2,-1.6,3,1,1),(-13.6,-4.9,3,3,2),(-13.7,-2.6,4,4,0),(-14.3,-5.2,4,2,1),(-13.52,-3.35,5,3,2),(-14.55,-1.5,5,0,0),(-14.35,-7.15,5,2,1),(-17.62,-4.35,3.5,6,2),(-17.7,-2.4,2.5,0,1),(-17.6,-2.5,4.5,5,2)):
        a=r.uniform(0,6.28);P(f'flyer{k}_{s}',(x,y,z(f)+.003),(r.uniform(-.02,.02),r.uniform(-.02,.02),a))
    for f,x,y,k in((2,X1-.05,-6.45,0),(3,X0+.05,-6.75,3),(4,X1-.06,-6.5,1),(4,X0+.05,-.30,0),(5,X0+.06,-6.35,2),(3,X1-.05,-.1,6)):P(f'flyer{k}_0',(x,y,z(f)+.012),(0,0,r.uniform(1.2,1.9)))

    B=MB();rr=random.Random(4)
    for k in range(230):
        f=rr.randrange(0,5);u=rr.random()
        if u<.5:x=X0-rr.uniform(.0,1.96);y=rr.uniform(S0+.08,S0+.80)
        elif u<.7:x=rr.uniform(EX+.1,LX-.1);y=rr.uniform(S0+.15,S1-.15)
        else:x=rr.uniform(X0+.12,X1-.1);y=rr.uniform(-6,.0)
        if x>X0 and f==0 or f==4 and x>X0-.3:continue
        k_=((X0-x)/TR)%1
        if LX<x<X0 and not .12<k_<.9:continue
        q=surface(x,y,step_z(x,y,f));s=rr.uniform(.006,.013);w=rr.uniform(.6,1);a=rr.uniform(0,3);M_=Matrix.Translation((x,y,q-.0003))@Matrix.Rotation(a,4,'Z')@Matrix.Diagonal((1,w,1,1));B.lathe([(s,0),(s*.93,.0007),(s*.7,.0011),(s*.0,.0012)],11,M=M_)
    done(B,'SR_口香糖','SR_gum',80)
    n=2600;g=np.random.default_rng(6);t=g.random(n);x=np.where(t<.55,g.uniform(-13.2,-9.4,n),np.where(t<.75,g.uniform(-14.7,-13.3,n),g.uniform(-17.8,-16.9,n)));y=np.where(t<.55,np.where(g.random(n)<.6,-4.15+g.exponential(.10,n),-2.65-g.exponential(.10,n)),np.where(t<.75,np.clip(g.normal(-4.5,.5,n),-7,-2),np.where(g.random(n)<.6,-4.6+g.exponential(.12,n),-2.2-g.exponential(.12,n))));y=np.where(t<.55,np.clip(y,-4.15,-2.65),np.where(t<.75,y,np.clip(y,-4.6,-2.2)))
    k=~((x<-13.3)&(y>-4.35)&(t<.75));x,y,t=x[k],y[k],t[k];n=len(x);zz=np.where(t<.75,Z0+np.where((x<-12.4)&(y>-4.4),.0016,0),Z0+1.5+3*g.integers(0,2,n));s=g.uniform(.0007,.0022,n);D=np.array([(1,0,0),(0,1,0),(-1,0,0),(0,-1,0),(0,0,.8),(0,0,-.5)]);V=D[None]*s[:,None,None]*g.uniform(.6,1.2,(n,6,1));V+=np.stack([x,y,zz+s*.45],-1)[:,None];F=np.array([(0,1,4,4),(1,2,4,4),(2,3,4,4),(3,0,4,4),(1,0,5,5),(2,1,5,5),(3,2,5,5),(0,3,5,5)]);B=MB();B.add(V,(F[None]+np.arange(n)[:,None,None]*6).reshape(-1,4));done(B,'SR_盐粒','SR_salt',0)
    B=MB()
    def foot(x,y,q,yaw,left,front=1.,curve=None):
        v0=1-front;L,w=.29,.105;u,v=np.meshgrid(np.linspace(-1,1,6),np.linspace(v0,1,8));lx=(v-.5-v0/2)*L;ly=-u*w/2;a,b=math.cos(yaw),math.sin(yaw);X=x+a*lx-b*ly;Y=y+b*lx+a*ly;Z_=np.array([[surface(p,o,q) if curve else q for p,o in zip(m_,n_)] for m_,n_ in zip(X,Y)])+.0008;B.grid(np.stack([X,Y,Z_],-1),np.stack([(1-u)/2 if left else (1+u)/2,v],-1),flip=True)
    for i in range(9):foot(-9.6-i*.46,-3.36+(.1 if i%2 else -.1)-max(0,i-5)*.16,Z0+(.0022 if -9.6-i*.46<-12.4 else 0),math.pi+r.uniform(-.15,.15)+max(0,i-6)*.2,i%2==0)
    for f in range(3):
        for i in range(0,8):
            if r.random()<.8-f*.2:foot(X0-(i+.52)*TR,-4.25+(.1 if i%2 else -.1),z(f+1)+(i+1)*RS,math.pi+r.uniform(-.14,.14),i%2==0,.72,True)
            if r.random()<.75-f*.2:foot(LX+(i+.5)*TR,-2.6+(.1 if i%2 else -.1),z(f+1)+1.5+(i+1)*RS,r.uniform(-.14,.14),i%2==1,.72,True)
    done(B,'SR_湿脚印','SR_sole',0)
