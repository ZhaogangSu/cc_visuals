"""render script"""
import bpy,bmesh,math,os,random
import numpy as np
from mathutils import Vector
HERE=os.path.dirname(os.path.abspath(__file__));SETS=os.path.join(HERE,'..','..','sets');D=bpy.data;f4=np.float32
FLOOR,STRIPS='地面','排水沟和线'
WL=.0002;TX=4.55;TW=.10;VS=.025
POOLS=[(-1.0,5.15,1.0,.8,.0035),(-.30,4.30,.55,.65,.003),(-1.1,6.6,.5,.9,.003),(-1.35,11.6,.95,.8,.0035)]
LINES=[(-4.25,-96,-4.25,48,.10,.42),(4.25,-96,4.25,48,.10,.42),(-1.42,3.34,1.45,3.30,.10,.50),(-1.40,-3.3,-1.42,3.34,.10,.38),(1.42,-3.3,1.45,3.30,.10,.38)]
PATCHES=[(.62,4.42,.92,.66,.03,.55),(-2.65,9.75,1.35,.85,-.02,-.5),(-.75,14.35,.72,1.15,.015,.6),(-1.9,17.2,1.6,.7,.0,-.45),(1.9,1.2,1.1,.8,.02,.5)]
SLUSH=[(-.62,3.95,.62,.50,.006),(-1.9,4.55,.35,.45,.005),(-2.3,15.9,1.1,.9,.007)]
BLOOD=[([(-2.95,5.15),(-2.72,5.02),(-2.40,5.10),(-2.05,4.86),(-1.72,4.80)],.05,.8),([(-2.9,6.9),(-2.62,6.8),(-2.35,6.55),(-2.2,6.2)],.035,.6),([(-4.2,5.0),(-4.34,4.9),(-4.46,4.7)],.09,1),([(-4.3,6.6),(-4.42,6.5),(-4.47,6.3)],.06,.8),([(-3.6,4.5),(-3.5,4.1),(-3.75,3.6),(-4.1,3.3),(-4.46,3.15)],.07,.9)]
DRAINS=[(.52,5.30)]
CUR=None
def ss(x,a,b): t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)

def _hash(i,j,s):
    h=(i.astype(np.int64)*374761393+j.astype(np.int64)*668265263+s*1274126177)&0xffffffff;h=((h^(h>>13))*1103515245)&0xffffffff;h=((h^(h>>16))*668265263)&0xffffffff;return ((h^(h>>15))&0xffffff).astype(f4)/16777215
def _bs(t): return np.stack([(1-t)**3,3*t**3-6*t**2+4,-3*t**3+3*t**2+3*t+1,t**3])/6
class Grid:
    def __init__(s,x0,y0,x1,y1,px):
        s.px=px;s.nx=max(2,round((x1-x0)/px));s.ny=max(2,round((y1-y0)/px));s.x0,s.y0=x0,y0;s.x1=x0+s.nx*px;s.y1=y0+s.ny*px
        s.X=(x0+(np.arange(s.nx)+.5)*px);s.Y=(y0+(np.arange(s.ny)+.5)*px);s.shape=(s.ny,s.nx)
    def n(s,scale,seed,sy=None):
        """render script"""
        sy=sy or scale;u=s.X/scale+seed*.371;v=s.Y/sy+seed*.733;i=np.floor(u).astype(int);j=np.floor(v).astype(int)
        ii=np.arange(i[0]-1,i[-1]+3);jj=np.arange(j[0]-1,j[-1]+3);L=_hash(ii[None],jj[:,None],seed)-.5;wx=_bs(u-i).astype(f4);wy=_bs(v-j).astype(f4);i=i-i[0];j=j-j[0]
        A=sum(L[:,i+k]*wx[k] for k in range(4));return sum(A[j+k]*wy[k][:,None] for k in range(4))*7.2
    def fbm(s,scale,oc,seed,g=.5,sy=None):
        a=0;q=0
        for k in range(oc):
            if scale/2**k<s.px*1.2 and k: break
            a=a+s.n(scale/2**k,seed+k*17,None if sy is None else sy/2**k)*g**k;q+=g**(2*k)
        return a/math.sqrt(q)
    def win(s,x0,y0,x1,y1):
        i0=max(0,int((x0-s.x0)/s.px));i1=min(s.nx,int((x1-s.x0)/s.px)+2);j0=max(0,int((y0-s.y0)/s.px));j1=min(s.ny,int((y1-s.y0)/s.px)+2)
        if i1<=i0+1 or j1<=j0+1: return None
        return (slice(j0,j1),slice(i0,i1)),(s.X[i0:i1][None]).astype(f4),(s.Y[j0:j1][:,None]).astype(f4)
    def sub(s,w): g=Grid.__new__(Grid);g.px=s.px;g.X=s.X[w[1]];g.Y=s.Y[w[0]];g.nx,g.ny=len(g.X),len(g.Y);g.shape=(g.ny,g.nx);g.x0=g.X[0]-g.px/2;g.y0=g.Y[0]-g.px/2;return g

def _rotl(x,k): return ((x<<np.uint32(k))|(x>>np.uint32(32-k)))
def _h3(x,y,z):
    b0=np.uint32((0xdeadbeef+12+13)&0xffffffff);a=b0+x.astype(np.uint32);b=b0+y.astype(np.uint32);c=b0+z.astype(np.uint32)
    c=(c^b)-_rotl(b,14);a=(a^c)-_rotl(c,11);b=(b^a)-_rotl(a,25);c=(c^b)-_rotl(b,16);a=(a^c)-_rotl(c,4);b=(b^a)-_rotl(a,14);c=(c^b)-_rotl(b,24);return c
def _perlin(x,y,z):
    i,j,k=[np.floor(q).astype(np.int64) for q in(x,y,z)];fx,fy,fz=x-i,y-j,z-k;fd=lambda t:t*t*t*(t*(t*6-15)+10);u,v,w=fd(fx),fd(fy),fd(fz)
    def g(di,dj,dk):
        h=_h3(i+di,j+dj,k+dk)&np.uint32(15);X,Y,Z=fx-di,fy-dj,fz-dk;a=np.where(h<8,X,Y);b=np.where(h<4,Y,np.where((h==12)|(h==14),X,Z));return np.where(h&1,-a,a)+np.where(h&2,-b,b)
    P=lambda dk:(g(0,0,dk)*(1-u)+g(1,0,dk)*u)*(1-v)+(g(0,1,dk)*(1-u)+g(1,1,dk)*u)*v
    return P(0) if not np.any(fz) else P(0)*(1-w)+P(1)*w
def _off(seed):
    """render script"""
    def h(x,y):
        b0=np.uint32((0xdeadbeef+8+13)&0xffffffff);x,y=[np.array([v],f4).view(np.uint32) for v in(x,y)];c=np.array([b0],np.uint32);a=c+x;b=c+y
        c=(c^b)-_rotl(b,14);a=(a^c)-_rotl(c,11);b=(b^a)-_rotl(a,25);c=(c^b)-_rotl(b,16);a=(a^c)-_rotl(c,4);b=(b^a)-_rotl(a,14);c=(c^b)-_rotl(b,24);return float(c[0])/4294967295.
    return [100+100*h(seed,k) for k in range(3)]
def _bnoise(p,scale,detail,rough,lac,dist=0):
    p=[q*scale for q in p];f=1.;a=1.;m=0.;s=0.
    if dist: p=[p[k]+dist*.982*_perlin(*[p[j]+o for j,o in enumerate(_off(k))]) for k in range(3)]
    sn=lambda f:.982*_perlin(*[q*f for q in p])
    for _ in range(int(detail)+1): s=s+sn(f)*a;m+=a;a*=rough;f*=lac
    r=detail-int(detail);o=.5*s/m+.5
    return o if r==0 else o*(1-r)+r*(.5*(s+sn(f)*a)/(m+a)+.5)
def _eval(sock,P,memo):
    """render script"""
    key=(sock.node.name,sock.identifier)
    if key in memo: return memo[key]
    n=sock.node;I=n.inputs
    def inp(k):
        s=I[k]
        if s.is_linked: return _eval(s.links[0].from_socket,P,memo)
        v=s.default_value;return list(v)[:3] if hasattr(v,'__len__') else float(v)
    t=n.type
    if t=='NEW_GEOMETRY': r=P
    elif t=='MAPPING':
        v=inp(0);sc,ro,lo=inp('Scale'),inp('Rotation'),inp('Location')
        if abs(ro[0])+abs(ro[1])>1e-6: raise ValueError('mapping')
        x,y,z=[v[k]*sc[k] for k in range(3)];c,s=math.cos(ro[2]),math.sin(ro[2]);r=(x*c-y*s+lo[0],x*s+y*c+lo[1],z+lo[2])
    elif t=='TEX_NOISE':
        if n.noise_dimensions!='3D' or n.noise_type!='FBM' or not n.normalize: raise ValueError('noise')
        r=_bnoise(inp('Vector') if I['Vector'].is_linked else P,inp('Scale'),inp('Detail'),inp('Roughness'),inp('Lacunarity'),inp('Distortion'))
    elif t=='TEX_IMAGE':
        v=inp(0);i=n.image;w,h=i.size;a=np.empty(w*h*4,f4);i.pixels.foreach_get(a);a=a.reshape(h,w,4)[...,:3]
        if i.colorspace_settings.name!='Non-Color': a=np.where(a<.04045,a/12.92,((a+.055)/1.055)**2.4)
        a=a@np.array([.2126,.7152,.0722],f4);u=v[0]*w-.5;q=v[1]*h-.5;i0=np.floor(u).astype(int);j0=np.floor(q).astype(int);p=u-i0;q=q-j0;g=lambda x,y:a[y%h,x%w];r=(g(i0,j0)*(1-p)+g(i0+1,j0)*p)*(1-q)+(g(i0,j0+1)*(1-p)+g(i0+1,j0+1)*p)*q
    elif t=='MATH':
        a,b=inp(0),inp(1);r={'ABSOLUTE':lambda:np.abs(a),'POWER':lambda:np.power(a,b),'ADD':lambda:a+b,'SUBTRACT':lambda:a-b,'MULTIPLY':lambda:a*b,'MAXIMUM':lambda:np.maximum(a,b),'MINIMUM':lambda:np.minimum(a,b)}[n.operation]()
        if n.use_clamp: r=np.clip(r,0,1)
    elif t=='SEPXYZ': r=inp(0)['XYZ'.index(sock.name)]
    elif t=='MAP_RANGE' and n.data_type=='FLOAT' and n.interpolation_type in('LINEAR','SMOOTHSTEP'):
        x,a,b,c,e=[inp(k) for k in range(5)];r=(x-a)/(b-a)
        if n.interpolation_type=='SMOOTHSTEP': r=np.clip(r,0,1);r=r*r*(3-2*r)
        elif n.clamp: r=np.clip(r,0,1)
        r=c+r*(e-c)
    else: raise ValueError(t)
    memo[key]=r;return r
def _source():
    """render script"""
    o=D.objects.get(FLOOR)
    if not o:
        with D.libraries.load(os.path.join(SETS,'market.blend')) as(a,b): b.objects=[n for n in(FLOOR,STRIPS) if n in a.objects]
        for q in b.objects: _link(q)
        o=D.objects[FLOOR]
    m=next(s.material for s in o.material_slots if s.material);R=_roles(m);return o,m,R['shore'],R['damp']
def _roles(m):
    """render script"""
    nt=m.node_tree;p=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');b=p.inputs['Normal'].links[0].from_node;mx=b.inputs['Height'].links[0].from_node;sh=mx.inputs[0].links[0].from_node
    if mx.type!='MIX' or sh.type!='MAP_RANGE': raise RuntimeError('wetfloor: the floor material of the set is built differently now')
    dm=next(l.to_node for l in sh.inputs[0].links[0].from_socket.links if l.to_node.type=='MAP_RANGE' and l.to_node!=sh);lv=next((i.links[0].from_socket for k,i in enumerate(mx.inputs) if k in(3,5,7) and i.is_linked),None);c=p.inputs['Base Color'].links[0].from_node
    flat=lambda q:q.type=='MIX' and q.inputs[0].is_linked and not q.inputs[7].is_linked;sc=c if flat(c) else None;k=c.inputs[6].links[0].from_node if sc and c.inputs[6].is_linked else None
    return dict(shore=sh,damp=dm,level=lv,scales=sc,scuffs=k if k and flat(k) else None)

def _seg(px,py,ax,ay,bx,by):
    dx,dy=bx-ax,by-ay;L2=dx*dx+dy*dy+1e-12;t=np.clip(((px-ax)*dx+(py-ay)*dy)/L2,0,1);return np.hypot(px-ax-t*dx,py-ay-t*dy),t
def _pathdist(g,pts,r):
    """render script"""
    xs=[p[0] for p in pts];ys=[p[1] for p in pts];w=g.win(min(xs)-r,min(ys)-r,max(xs)+r,max(ys)+r)
    if w is None: return None
    s,X,Y=w;d=np.full((Y.shape[0],X.shape[1]),9,f4);u=np.zeros_like(d);acc=0;h=g.sub(s)
    for a,b in zip(pts,pts[1:]):
        l=math.dist(a,b);q=h.win(min(a[0],b[0])-r,min(a[1],b[1])-r,max(a[0],b[0])+r,max(a[1],b[1])+r)
        if q: e,t=_seg(q[1],q[2],*a,*b);k=e<d[q[0]];d[q[0]]=np.where(k,e,d[q[0]]);u[q[0]]=np.where(k,acc+t*l,u[q[0]])
        acc+=l
    return s,h,d,u,acc
def _wander(a,b,rng,rough=.16,n=6):
    P=[Vector((*a,0)),Vector((*b,0))]
    for k in range(n):
        Q=[P[0]]
        for p,q in zip(P,P[1:]): m=(p+q)/2;d=q-p;m+=Vector((-d.y,d.x,0))*rng.gauss(0,rough*(.55+.45*(k%3==0))*.72**(k*.6));Q+=[m,q]
        P=Q
    return [(p.x,p.y) for p in P]
def _str(v,seed,n=4096):
    """render script"""
    t=(np.random.default_rng(seed).random(n)*2-1).astype(f4);u=v+n/2;i=np.floor(u).astype(int);f=u-i;f=f*f*(3-2*f);return (t[i%n]*(1-f)+t[(i+1)%n]*f).astype(f4)
def _cracks():
    r=random.Random(5);C=[(.62,4.09,-2.1,1.5,1.3),(-.35,3.9,1.9,2.3,1.0),(-1.6,8.9,-1.1,2.2,1.6),(-2.45,6.3,.5,1.4,.8),(.1,13.9,1.35,2.6,1.5),(-1.7,11.1,.3,1.6,.9),(-2.4,17.6,1.1,2.1,1.2),(1.1,1.5,2.4,2.0,1.4)]
    for k in range(230): C.append((r.uniform(-14,14),r.uniform(-90,46),r.uniform(0,6.28),r.uniform(.8,4.5),r.uniform(.5,2.2)))
    out=[]
    for x,y,a,l,w in C:
        e=(x+math.cos(a)*l,y+math.sin(a)*l);P=_wander((x,y),e,r);out.append((P,w*.001))
        if r.random()<.6: q=P[r.randrange(12,50)];b=a+r.choice((-1,1))*r.uniform(.5,1.2);m=l*r.uniform(.2,.5);out.append((_wander(q,(q[0]+math.cos(b)*m,q[1]+math.sin(b)*m),r,n=5),w*.0006))
    return out
def _tyres():
    r=random.Random(9);A=[(1.4,4.6,2.55,1.9,3.6,.85),(-4.4,2.2,3.3,-.35,1.15,.7),(.6,11.2,2.2,2.3,4.3,.9),(-3.8,14.6,2.9,-1.0,.9,.75),(1.6,17.9,3.0,2.5,4.0,.8),(-1.2,-1.0,2.4,.3,2.2,.7)]
    for k in range(75): a=r.uniform(0,6.28);A.append((r.uniform(-6.5,6.5),r.uniform(-90,46),r.uniform(1.6,4.5),a,a+r.uniform(.6,2.4),r.uniform(.3,.9)))
    return A
def _fields(g,F,V,lo,hi):
    """render script"""
    A=F.a;px=g.px;Z=lambda:np.zeros(g.shape,f4);mid=(lo+hi)/2;ed=np.minimum(np.minimum(g.X-g.x0,g.x1-g.X)[None],np.minimum(g.Y-g.y0,g.y1-g.Y)[:,None]).astype(f4);E=ss(ed,.03,.40);F.E=E
    h=(WL-(V-mid)*VS).astype(f4);wob=g.fbm(.34,4,80,.55);h+=E*(.00022*g.fbm(.33,3,40,.5)+.00012*g.fbm(.045,2,60)-.0011*A['wet'])
    for x,y,rx,ry,d in A['pools']:
        w=g.win(x-rx*1.6,y-ry*1.6,x+rx*1.6,y+ry*1.6)
        if w: s,X,Y=w;q=np.hypot((X-x)/rx,(Y-y)/ry)+wob[s]*.15;k=ss(q,1.15,.35)*E[s];h[s]=np.minimum(h[s],h[s]*(1-k)+k*(-d*.35-.00035*wob[s]))-k*k*d*.35
    for x,y,rx,ry in A['dry']:
        w=g.win(x-rx*1.6,y-ry*1.6,x+rx*1.6,y+ry*1.6)
        if w: s,X,Y=w;q=np.hypot((X-x)/rx,(Y-y)/ry)+wob[s]*.12;k=ss(q,1.2,.7)*E[s];h[s]=h[s]*(1-k)+k*np.maximum(h[s],.0014+.0004*wob[s])
    tone=.02*g.fbm(.09,3,120)*E;rub=Z();paint=Z();blood=Z();slush=Z();off=Z();film=Z();dirt=Z()
    for x,y,wx,wy,t,tn in A['patches']:
        R_=max(wx,wy)*.8;w=g.win(x-R_,y-R_,x+R_,y+R_)
        if not w: continue
        s,X,Y=w;c,sn=math.cos(t),math.sin(t);u=(X-x)*c+(Y-y)*sn;v=-(X-x)*sn+(Y-y)*c;e=np.maximum(np.abs(u)-wx/2,np.abs(v)-wy/2)+wob[s]*.0012;k=ss(e,.002,-.002-px)*E[s]
        h[s]=h[s]*(1-k)+k*(h[s]*.6+.0004*np.sign(tn)+u*.0006);tone[s]+=k*tn*.10;gp=np.exp(-(e/max(.0022,px*.7))**2)*ss(wob[s],-1.6,.2)*E[s];h[s]-=gp*.0022;tone[s]-=gp*.20
    lw=max(.0025,px*.6);chip=np.abs(g.fbm(.03,3,170))*.0016
    def joint(w,d): k=ss(d-chip[w],lw*1.6,lw*.7)*E[w];h[w]-=k*.0042;tone[w]-=k*.22
    for jx in(-12.4,-7.4,-2.47,2.47,7.4,12.4):
        w=g.win(jx-.05,g.y0,jx+.05,g.y1)
        if w: joint(w[0],np.abs(w[1]-jx))
    for m in range(-20,10):
        jy=3.95+m*4.98;w=g.win(g.x0,jy-.05,g.x1,jy+.05)
        if w: joint(w[0],np.abs(w[2]-jy))
    for P,wd in _cracks():
        q=_pathdist(g,P,max(.012,px*2))
        if not q: continue
        s,H,d,u,L=q;e=ss(u/L,0,.12)*ss(u/L,1,.7)*E[s];wv=wd*(.35+.65*e)*(1+.5*np.sin(u*41)*np.sin(u*97+2));W=np.maximum(wv,px*.55);k=np.exp(-(d/W)**2)*np.minimum(1,wv/W*1.3)*e;sp=np.exp(-(d/.006)**2)*e;h[s]-=k*.0022+sp*.00022;tone[s]-=k*.24+sp*.02
    for x,y,r0,a0,a1,st in _tyres():
        w=g.win(x-r0-1.2,y-r0-1.2,x+r0+1.2,y+r0+1.2)
        if not w: continue
        s,X,Y=w;d=np.hypot(X-x,Y-y);T=((np.arctan2(Y-y,X-x)-a0)%(2*math.pi))/(a1-a0);en=ss(T,0,.25)*ss(T,1,.55)
        for of,wt,k0 in((0,.135,1),(.86,.135,.75)):
            v=(d-r0-of)/(wt/2)+.06*np.sin(T*9+of);b=ss(np.abs(v),1.0,.86);al=np.sin(T*7+of*5)*.5+.5;q=.60+.17*(_str(v*7,31)*al+_str(v*7,32)*(1-al))+.12*_str(v*19+T*3,33)+.30*np.minimum(np.abs(v),1)**4;rub[s]=np.maximum(rub[s],np.clip(b*q*en*st*k0*(.85+.15*np.sin(T*(a1-a0)*r0*23+v*2)*ss(T,.6,1)),0,1))
    rub*=ss(g.fbm(.22,4,200,.6),-1.5,.4)*E
    for x0,y0,x1,y1,wd,left in A['lines']:
        q=_pathdist(g,[(x0,y0),(x1,y1)],wd*.6+px*2)
        if q: s,H,d,u,L=q;k=ss(d+wob[s]*.0009,wd/2+max(.0012,px*.5),wd/2-max(.0012,px*.5));paint[s]=np.maximum(paint[s],k*np.clip(left+.27*H.fbm(.55,3,230)+.17*H.fbm(.07,3,240)-.35*rub[s],.01,1)*(E[s] if abs(x0)<4 else 1))

    r=random.Random(21);S_=[(.3,2.9,-2.4,5.9,.30),(-2.3,6.8,.9,9.6,.35),(.9,9.8,-2.6,12.6,-.4),(-.2,13.0,-3.9,15.4,.5),(-3.6,17.2,.2,18.8,.4),(-3.2,2.8,-.9,3.5,.25)]
    for k in range(260): x=r.uniform(-3.8,3.8);y=r.uniform(-95,46);S_.append((x,y,x+math.copysign(r.uniform(1.5,3),r.random()-.5),y+r.uniform(-2.5,2.5),r.uniform(-.6,.6)))
    for x0,y0,x1,y1,bd in S_:
        L=math.dist((x0,y0),(x1,y1));mx,my=(x0+x1)/2,(y0+y1)/2;w=g.win(mx-L*.62-.5,my-L*.62-.5,mx+L*.62+.5,my+L*.62+.5)
        if not w: continue
        s,X,Y=w;tx,ty=(x1-x0)/L,(y1-y0)/L;u=(X-x0)*tx+(Y-y0)*ty;v=-(X-x0)*ty+(Y-y0)*tx-bd*u*(L-u)/L*.6;b=.30;k=ss(u,-.02,.15)*ss(u,L+.05,L-.5)*ss(np.abs(v),b+.01,b-.006)
        sd=int(abs(x0)*311)%97;ln=(.6*_str(v/.014,sd)+.4*_str(v/.0055,sd+1))*(.55+.45*np.sin(u*2.3+_str(v/.05,sd+2)*3))*.42;be=np.exp(-((np.abs(v)-b)/max(.007,px*.6))**2)*ss(u,0,.3)*ss(u,L,L*.6)*ss(np.sin(u*7+x0*9)+wob[s]*.6,-1.2,.3)
        film[s]=film[s]*(1-k*.75)+k*(ln*.55)+be*.42;dirt[s]+=be*.05-k*.012+k*ln*.06
    tone-=np.clip(dirt,-.06,.1)*E
    for pts,wd,st in A['blood']:
        r2=random.Random(len(pts)*7+int(wd*1000));P=[]
        for a,b in zip(pts,pts[1:]): P+=_wander(a,b,r2,.10,4)[:-1]
        P.append(pts[-1]);q=_pathdist(g,P,wd*3)
        if q: s,H,d,u,L=q;wv=wd*(.75+.35*H.fbm(.16,3,260))*(1+.7*np.exp(-u/.10));k=ss(d+wob[s]*.006,wv,wv*.55);e=ss(d,wv*1.9,wv*.7);blood[s]=np.maximum(blood[s],E[s]*st*np.clip((k*.8+e*.2)*(1-.55*u/L)*(.8+.25*wob[s]),0,1));film[s]+=k*.65*(1-.4*u/L)
    for x,y in A['drains']:
        w=g.win(x-1,y-1,x+1,y+1)
        if w: s,X,Y=w;d=np.maximum(np.abs(X-x),np.abs(Y-y));k=ss(np.hypot(X-x,Y-y),.62,.2);off[s]-=.0045*k;h[s]=h[s]*(1-k)+k*np.maximum(h[s],.0006);film[s]+=k*.25;tone[s]-=.09*ss(d,.30,.15);blood[s]=np.maximum(blood[s],.10*k)
    Vn=np.clip(mid-(h-WL)/VS,0,1)
    h=np.where(h>0,.0016*np.tanh(h/.0016),np.where(h<-.003,-.003+.004*np.tanh((h+.003)/.004),h))
    w=.24+.30*A['wet']+.62*ss(h,.0014,.0001)+E*(.13*g.fbm(.9,4,300,.55)+.10*g.fbm(.08,4,320,.6)+film)
    for x,y,rx,ry,am in A['slush']:
        q=g.win(x-rx*1.7,y-ry*1.7,x+rx*1.7,y+ry*1.7)
        if q:
            s,X,Y=q;H=g.sub(s);lump=(1-np.hypot((X-x)/rx,(Y-y)/ry))*1.1+wob[s]*.24+.10*H.fbm(.06,3,340);v=am*np.clip(lump,0,.9)*(1+.45*H.fbm(.05,3,350));gr=H.n(.009,361)*.0007+H.n(.005,362)*.0005
            slush[s]=np.maximum(slush[s],np.maximum(0,np.minimum(v,am*1.2)+gr*ss(v,.0003,.0015))*E[s]);w[s]+=.62*ss(lump,-.45,.1)*E[s];k=ss(slush[s],.0005,.002);h[s]=h[s]*(1-k)+k*np.maximum(h[s],-.0004);tone[s]*=1-k
    F.h,F.w,F.s,F.paint,F.rub,F.tone,F.blood,F.V,F.off=[q.astype(f4) for q in(h,np.clip(w,0,2.5),slush,paint,rub,tone+.5,blood,Vn,off)]

def _img(name,nx,ny,half=True):
    i=D.images.new(name,nx,ny,alpha=True,float_buffer=True,is_data=True);i.colorspace_settings.name='Non-Color';i.alpha_mode='CHANNEL_PACKED';i.use_half_precision=half;return i
def _put(i,ch):
    a=np.empty((*ch[0].shape,4),f4)
    for k in range(4): a[...,k]=ch[k]
    i.pixels.foreach_set(a.ravel());i.update()
def _load(n): i=D.images.load(os.path.join(HERE,'wetfloor_'+n+'.jpg'),check_existing=True);i.name='wetfloor_'+n;return i
def _gray(i,soft=0):
    w,h=i.size;a=np.empty(w*h*4,f4);i.pixels.foreach_get(a);a=a[0::4].reshape(h,w)
    for _ in range(soft): a=(np.roll(a,1,0)+2*a+np.roll(a,-1,0))/4;a=(np.roll(a,1,1)+2*a+np.roll(a,-1,1))/4
    return a
def _detail():
    i=D.images.get('wetfloor_detail')
    if i: return i
    L=[]
    for n,s in(('base_h',2),('base_rough',0),('agg_h',1),('agg_mask',0)): k=_load(n);k.colorspace_settings.name='Non-Color';L.append(_gray(k,s));D.images.remove(k)
    i=_img('wetfloor_detail',*L[0].shape[::-1]);_put(i,((L[0]-.65)/2.2*.0045,L[1]-.5,(L[2]-.5)/1.6*.006,L[3]));return i
def _j0(x): return np.cos(x[...,None]*np.sin((np.arange(48)+.5)*math.pi/48)).mean(-1).astype(f4)
RR,RT=1.2,3.6
def _rings(kind):
    """render script"""
    n='wetfloor_ring_'+kind;i=D.images.get(n)
    if i: return i
    f=os.path.join(HERE,'wetfloor_rings.npz')
    if os.path.exists(f): z=np.load(f)[kind].astype(f4)/30000;i=_img(n,z.shape[1],z.shape[0]);_put(i,(z,z,z,np.ones_like(z)));return i
    a=.0055 if kind=='drop' else .022;H=.004;g,sig,nu=9.81,.060e-3,1.6e-6;k=np.linspace(1,3.4/a,420);om=np.sqrt((g*k+sig*k**3)*np.tanh(k*H));ga=2*nu*k*k+k*np.sqrt(nu*om/2)/np.sinh(np.minimum(2*k*H,40))
    r=(np.arange(1024)+.5)/1024*RR;t=(np.arange(1024)+.5)/1024*RT;src=(1-(k*a)**2/6)*np.exp(-(k*a)**2/4)*k*a*a/2*(k[1]-k[0]);J=np.concatenate([_j0(np.outer(q,k)) for q in np.array_split(r,16)])
    hit=((0,1),) if kind=='drop' else((0,1),(.19,-.55),(.38,.3),(.57,-.15))
    C=sum(w*np.cos(np.outer(np.maximum(t-d,0),om))*np.exp(-np.outer(np.maximum(t-d,0),ga))*(t>=d)[:,None] for d,w in hit)*src
    z=(C@J.T).astype(f4);z*=ss(t,0,.02)[:,None]*ss(t,RT,RT*.6)[:,None]*ss(r,RR,RR*.8)[None];z/=np.abs(z[int(.15/RT*1024)]).max();i=_img(n,1024,1024);_put(i,(z,z,z,np.ones_like(z)));return i

class S_:
    def __init__(s,nt,k): s.nt,s.k=nt,k
    def m(s,op,*b,clamp=False):
        n=s.nt.nodes.new('ShaderNodeMath');n.operation=op;n.use_clamp=clamp
        for i,v in enumerate((s,)+b):
            if isinstance(v,S_): s.nt.links.new(v.k,n.inputs[i])
            else: n.inputs[i].default_value=v
        return S_(s.nt,n.outputs[0])
    def __add__(s,b): return s.m('ADD',b)
    __radd__=__add__
    def __mul__(s,b): return s.m('MULTIPLY',b)
    __rmul__=__mul__
    def __sub__(s,b): return s.m('SUBTRACT',b)
    def __rsub__(s,b): return s.m('MULTIPLY_ADD',-1.0,b)
    def max(s,b): return s.m('MAXIMUM',b)
    def min(s,b): return s.m('MINIMUM',b)
    def clip(s): return s.m('ADD',0.0,clamp=True)
    def ss(s,a,b,c=0.,d=1.):
        n=s.nt.nodes.new('ShaderNodeMapRange');n.interpolation_type='SMOOTHSTEP';s.nt.links.new(s.k,n.inputs[0])
        if a>b: a,b,c,d=b,a,d,c
        for i,v in enumerate((a,b,c,d)): n.inputs[i+1].default_value=v
        return S_(s.nt,n.outputs[0])
def _mix(nt,f,a,b,mode='MIX'):
    n=nt.nodes.new('ShaderNodeMix');n.data_type='RGBA';n.blend_type=mode
    for q,v in((0,f),(6,a),(7,b)):
        if isinstance(v,S_): nt.links.new(v.k,n.inputs[q])
        elif isinstance(v,bpy.types.NodeSocket): nt.links.new(v,n.inputs[q])
        else: n.inputs[q].default_value=(*v,1) if q else v
    return n.outputs[2]
def _material(src,F):
    """render script"""
    m=src.copy();m.name='wetfloor_water_near';nt=m.node_tree;NN=nt.nodes;N=NN.new;L=nt.links.new;p=next(n for n in NN if n.type=='BSDF_PRINCIPLED');I=p.inputs
    geo=N('ShaderNodeNewGeometry').outputs['Position'];sx=N('ShaderNodeSeparateXYZ');L(geo,sx.inputs[0]);X,Y=S_(nt,sx.outputs[0]),S_(nt,sx.outputs[1])
    def comb(x,y): c=N('ShaderNodeCombineXYZ');L(x.k,c.inputs[0]);L(y.k,c.inputs[1]);return c.outputs[0]
    def tex(img,vec,cubic=False,ext='REPEAT'): t=N('ShaderNodeTexImage');t.image=img;t.extension=ext;t.interpolation='Cubic' if cubic else 'Linear';L(vec,t.inputs[0]);return t
    def split(s): c=N('ShaderNodeSeparateColor');L(s,c.inputs[0]);return [S_(nt,c.outputs[i]) for i in range(3)]
    def noise(sc,det=3,ro=.55,dist=0): n=N('ShaderNodeTexNoise');n.inputs['Scale'].default_value=sc;n.inputs['Detail'].default_value=det;n.inputs['Roughness'].default_value=ro;n.inputs['Distortion'].default_value=dist;L(geo,n.inputs['Vector']);return S_(nt,n.outputs[0])
    x0,y0,x1,y1=F.box;uv=comb((X-x0)*(1/(x1-x0)),(Y-y0)*(1/(y1-y0)));tA=tex(F.A,uv,True,'EXTEND');tB=tex(F.B,uv,False,'EXTEND');h,w,s=split(tA.outputs[0]);paint=S_(nt,tA.outputs[1]);rub,tone,blood=split(tB.outputs[0]);V=S_(nt,tB.outputs[1]);tone=tone-.5
    RO=_roles(m);lk=RO['shore'].inputs[0].links[0].from_socket
    for q in [l.to_socket for l in lk.links]: L(V.k,q)
    amb=None
    if RO['level']: amb=S_(nt,RO['level'])*.0014
    if RO['scales']: nt.links.remove(RO['scales'].inputs[0].links[0]);RO['scales'].inputs[0].default_value=0.
    if RO['scuffs']:
        k=RO['scuffs'].inputs[0];f=S_(nt,k.links[0].from_socket);e_=X.m('SUBTRACT',x0).min(x1-X).min(Y-y0).min(y1-Y).ss(.03,.35);L((f*(1-e_*(w.ss(.5,1.)*.25+.75).max(h.ss(.0004,0)))).k,k)
    cB=I['Base Color'].links[0].from_socket;rB=S_(nt,I['Roughness'].links[0].from_socket)
    dist=S_(nt,N('ShaderNodeCameraData').outputs['View Distance']);ex=X.m('SUBTRACT',x0).min(x1-X).min(Y-y0).min(y1-Y).ss(.03,.35);fade=dist.ss(4,14,1,0)*ex

    P=1.886;U1=comb(X*(1/P),Y*(1/P));U2=comb(Y*(1/P)+.37,X*(-1/P)+.61);big=noise(.75,2).ss(.47,.53);det=_detail();d1,d2=tex(det,U1,True),tex(det,U2,True);hf,ro,ha=split(_mix(nt,big,d1.outputs[0],d2.outputs[0]));ma=S_(nt,d1.outputs[1])*(1-big)+S_(nt,d2.outputs[1])*big
    def col(n): i=_load(n);return _mix(nt,big,tex(i,U1).outputs[0],tex(i,U2).outputs[0])
    def nor(n): i=_load(n);i.colorspace_settings.name='Non-Color';a=split(tex(i,U1).outputs[0]);b=split(tex(i,U2).outputs[0]);return (a[0]-.5)*(1-big)+(.5-b[1])*big,(a[1]-.5)*(1-big)+(b[0]-.5)*big
    worn=noise(1.1,4,.6);expo=(ma*.55+worn.ss(.42,.66)*.75).ss(.66,.96)*fade
    def scale(c,f):
        n=N('ShaderNodeVectorMath');n.operation='SCALE';L(c,n.inputs[0])
        if isinstance(f,S_): L(f.k,n.inputs['Scale'])
        else: n.inputs['Scale'].default_value=f
        return n.outputs[0]
    c=_mix(nt,fade*.85,cB,_mix(nt,1.,cB,scale(col('base_diff'),6.4),'MULTIPLY'))
    c=_mix(nt,expo*.6,c,_mix(nt,1.,cB,scale(col('agg_diff'),8.),'MULTIPLY'));c=scale(c,(tone*2.6+1.).max(.12));mott=noise(9,5,.65)
    fine=noise(55,5,.7);pm=(paint*1.25+(hf*260.)-expo*.18+(fine-.5)*.9-.5).ss(-.05,.06)*paint.ss(.005,.03);c=_mix(nt,pm*.93,c,_mix(nt,noise(14,4).ss(.35,.7),(.50,.315,.045),(.27,.19,.07)))
    rb=(rub*(1.15+hf*350.)*(.7+.6*noise(420,2,.5))).clip();c=_mix(nt,rb*.86,c,(.017,.016,.016))

    sm=N('ShaderNodeMath');sm.operation='ADD';sm.name='RIPPLE_IN';sm.inputs[0].default_value=0;sm.inputs[1].default_value=0;ring=S_(nt,sm.outputs[0])
    hc=h+hf*fade+ha*expo*.35;dep=WL-hc;sub=dep.ss(-.00012,.00022);deep=dep.ss(.0002,.0022);lvl=ring*deep+WL
    if amb: lvl=lvl+(amb-.0006)*sub*deep
    grain=(noise(900,2,.6)-.5)*.00012*fade;thick=((w-.80).max(0.)*.00042).min(.0011);k_=.00035;e=(k_-(hc-lvl).m('ABSOLUTE')).max(0.)*(1/k_);top=hc.max(lvl)+e*e*(k_*.25);film=(thick*(1/.00022)).max(sub).clip();sl=s.ss(.0004,.0016)
    gs=noise(260,3,.6);gl=N('ShaderNodeTexVoronoi');gl.feature='SMOOTH_F1';gl.inputs['Scale'].default_value=230;L(geo,gl.inputs['Vector']);gv=S_(nt,gl.outputs['Distance']);TOP=(top+thick).max(h+s)+((.5-gv)*.0021+(gs-.5)*.0011)*sl*fade
    n1,n2=nor('base_nor'),nor('agg_nor')
    def fineN(amt):
        q=N('ShaderNodeCombineXYZ');L(((n1[0]*(1-expo)+n2[0]*expo)*amt).k,q.inputs[0]);L(((n1[1]*(1-expo)+n2[1]*expo)*amt).k,q.inputs[1]);q.inputs[2].default_value=.5;v=N('ShaderNodeVectorMath');v.operation='NORMALIZE';L(q.outputs[0],v.inputs[0]);return v.outputs[0]
    def bump(ht,nrm): b=N('ShaderNodeBump');b.inputs['Strength'].default_value=1;b.inputs['Distance'].default_value=1;L(ht.k,b.inputs['Height']);L(nrm,b.inputs['Normal']);return b.outputs[0]
    Nbase=bump(h+grain,fineN((1-pm*.35)*fade*1.25));Ntop=bump(TOP,fineN((1-film).clip()*fade*.85))

    r2=RO['damp'];damp=((w-.18)*1.6).ss(0,1);theirs=V.ss(r2.inputs[1].default_value,r2.inputs[2].default_value);c=_mix(nt,(damp-theirs).clip()*.8*ex,c,scale(_mix(nt,1.,c,c,'MULTIPLY'),1.9))
    c=_mix(nt,(blood*(.35+film*.65)*(.75+mott*.5)).clip()*.8,c,(.17,.036,.030));c=_mix(nt,(blood*2-film*3).clip()*.35,c,(.055,.012,.009))
    ic=_mix(nt,(gs*.7+gv*.8).ss(.42,.85),(.50,.53,.55),(.15,.162,.168));ic=_mix(nt,(s.ss(.0065,.0012)*.75+noise(6,4,.6).ss(.42,.62)*.5).clip()*.9,ic,(.060,.063,.064));ic=_mix(nt,noise(23,4).ss(.52,.75)*.55,ic,(.17,.15,.125));c=_mix(nt,sl*(s.ss(.0008,.0045)*.55+.38),c,ic);L(c,I['Base Color'])
    rr=(rB+ro*1.4*fade+rb*.08-pm*.10-expo*.08).max(.05);rr=rr*(1-film*ex)+(film*ex)*(ro*1.6+.48);rr=rr*(1-sl)+sl*.42;L(rr.clip().k,I['Roughness']);L((1.5-film*ex*.33).k,I['IOR']);L(Nbase,I['Normal'])
    scum=noise(3.1,5,.6,.6).ss(.50,.78);L((film*.97).max((w-.55).ss(0,.45)*.55*ex).max(sl*.6).clip().k,I['Coat Weight']);I['Coat IOR'].default_value=1.333
    L((.17*(1-film)+.018+scum*.035+(1-fade)*.012+sl*.12+(1-deep)*.035).k,I['Coat Roughness']);L(Ntop,I['Coat Normal']);return m

def _grate(name,xl,yl,solid,z,th,mat,bev=.0016):
    """render script"""
    bm=bmesh.new();V={}
    def v(i,j,k):
        if(i,j,k) not in V: V[i,j,k]=bm.verts.new((xl[i],yl[j],z-k*th))
        return V[i,j,k]
    nx,ny=len(xl)-1,len(yl)-1;so=lambda i,j:0<=i<nx and 0<=j<ny and solid(i,j)
    for i in range(nx):
        for j in range(ny):
            if not so(i,j): continue
            bm.faces.new([v(i,j,0),v(i+1,j,0),v(i+1,j+1,0),v(i,j+1,0)])
            for a,b,(p,q) in(((i,j),(i+1,j),(i,j-1)),((i+1,j),(i+1,j+1),(i+1,j)),((i+1,j+1),(i,j+1),(i,j+1)),((i,j+1),(i,j),(i-1,j))):
                if not so(p,q): bm.faces.new([v(*a,1),v(*b,1),v(*b,0),v(*a,0)])
    bmesh.ops.dissolve_limit(bm,angle_limit=.01,verts=bm.verts,edges=bm.edges);E=[e for e in bm.edges if len(e.link_faces)==2 and e.calc_face_angle(0)>.5 and max(q.co.z for q in e.verts)>z-1e-4]
    bmesh.ops.bevel(bm,geom=E,offset=bev,segments=2,affect='EDGES',clamp_overlap=True);me=D.meshes.new(name);bm.to_mesh(me);bm.free();me.materials.append(mat);me.shade_smooth();me.set_sharp_from_angle(angle=.7);return me
def _iron():
    m=D.materials.get('wetfloor_iron_water')
    if m: return m
    m=D.materials.new('wetfloor_iron_water');nt=m.node_tree;nt.nodes.clear();N=nt.nodes.new;L=nt.links.new;g=N('ShaderNodeNewGeometry');sx=N('ShaderNodeSeparateXYZ');L(g.outputs['Normal'],sx.inputs[0]);up=S_(nt,sx.outputs[2]).ss(.9,.995)
    def noise(sc,d=5,r=.65): n=N('ShaderNodeTexNoise');n.inputs['Scale'].default_value=sc;n.inputs['Detail'].default_value=d;n.inputs['Roughness'].default_value=r;L(g.outputs['Position'],n.inputs['Vector']);return S_(nt,n.outputs[0])
    a,b,c=noise(16),noise(130,4),noise(700,2);ru=(a*.6+b*.5-up*.16).ss(.42,.60);p=N('ShaderNodeBsdfPrincipled');I=p.inputs;col=_mix(nt,ru,(.16,.155,.15),_mix(nt,b.ss(.35,.65),(.030,.014,.008),(.095,.040,.016)));L(_mix(nt,(1-up)*.7,col,(.012,.009,.007)),I['Base Color'])
    L((1-ru*.9-(1-up)*.3).clip().k,I['Metallic']);L((.32+ru*.42+(b-.5)*.2).k,I['Roughness']);L((noise(5,3).ss(.45,.6)*up).k,I['Coat Weight']);I['Coat Roughness'].default_value=.06;I['Coat IOR'].default_value=1.33
    bp=N('ShaderNodeBump');bp.inputs['Strength'].default_value=1;bp.inputs['Distance'].default_value=1;L((b*ru*.0007+c*.00015+a*.0004).k,bp.inputs['Height']);L(bp.outputs[0],I['Normal']);o=N('ShaderNodeOutputMaterial');L(p.outputs[0],o.inputs[0]);return m
def _plain(name,col,ro,metal=0,coat=0,ior=1.5):
    m=D.materials.get(name)
    if m: return m
    m=D.materials.new(name);nt=m.node_tree;nt.nodes.clear();p=nt.nodes.new('ShaderNodeBsdfPrincipled');o=nt.nodes.new('ShaderNodeOutputMaterial');nt.links.new(p.outputs[0],o.inputs[0]);I=p.inputs;I['Base Color'].default_value=(*col,1);I['Roughness'].default_value=ro;I['Metallic'].default_value=metal;I['Coat Weight'].default_value=coat;I['Coat Roughness'].default_value=.05;I['IOR'].default_value=ior;return m
def _link(o):
    c=D.collections.get('WETFLOOR') or D.collections.new('WETFLOOR')
    if c.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(c)
    c.objects.link(o);return o
def _mesh(name,co,fa,mats,smooth=True):
    """render script"""
    me=D.meshes.new(name);co=np.asarray(co,f4);fa=np.asarray(fa,np.int32);k=fa.shape[1];me.vertices.add(len(co));me.vertices.foreach_set('co',co.ravel());me.loops.add(fa.size);me.loops.foreach_set('vertex_index',fa.ravel());me.polygons.add(len(fa));me.polygons.foreach_set('loop_start',np.arange(0,fa.size,k,dtype=np.int32));me.update(calc_edges=True)
    for m in(mats if isinstance(mats,(list,tuple)) else[mats]): me.materials.append(m)
    if smooth: me.shade_smooth()
    return me
def _pit(name,x0,y0,x1,y1,d):
    q=lambda z:[(x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z)];_link(D.objects.new(name,_mesh(name,q(-.0005)+q(-d),[(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0),(4,7,6,5)],_plain('wetfloor_pit_water',(.028,.024,.019),.35,coat=.6),False)));_link(D.objects.new(name+'_W',_mesh(name,q(-d*.62),[(0,1,2,3)],_plain('wetfloor_sump_water',(.012,.011,.009),.03,ior=1.33),False)))
def _rects(ex,ey,keep,z=0):
    co=[];fa=[]
    for a,b in zip(ex,ex[1:]):
        for c,e in zip(ey,ey[1:]):
            if b-a>1e-6 and e-c>1e-6 and keep((a+b)/2,(c+e)/2): k=len(co);co+=[(a,c,z),(b,c,z),(b,e,z),(a,e,z)];fa.append((k,k+1,k+2,k+3))
    return co,fa

class Floor: pass
def floor(area=(-2.2,2.6,1.2,7.8),px=None,res=None,wet=0,pools=None,dry=(),lines=None,patches=None,slush=None,blood=None,drains=None,trench=True,oil=False):
    global CUR
    F=Floor();x0,y0,x1,y1=[float(v) for v in area];d=lambda v,q:q if v is None else v;old,src,mw,md=_source();F.src=src
    if not oil:
        i=next(n for n in src.node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs['Thin Film Thickness'];[src.node_tree.links.remove(l) for l in list(i.links)];i.default_value=0
    F.a=dict(pools=d(pools,POOLS),dry=list(dry),lines=d(lines,LINES),patches=d(patches,PATCHES),slush=d(slush,SLUSH),blood=d(blood,BLOOD),wet=wet,drains=[p for p in d(drains,DRAINS) if x0+.5<p[0]<x1-.5 and y0+.5<p[1]<y1-.5])
    A=(x1-x0)*(y1-y0);px=px or max(.002,math.sqrt(A/7e6));res=res or max(.005,math.sqrt(A/1.1e6));F.g=g=Grid(x0,y0,x1,y1,px);x1,y1=g.x1,g.y1;F.box=(x0,y0,x1,y1);lo,hi=mw.inputs[1].default_value,mw.inputs[2].default_value
    c=Grid(x0-.02,y0-.02,x1+.02,y1+.02,max(.008,px))
    try: gx,gy=np.meshgrid(c.X,c.Y);V=np.broadcast_to(_eval(mw.inputs[0].links[0].from_socket,(gx,gy,gx*0),{}),c.shape).astype(f4);F.follows=True
    except Exception as e: print('#wetfloor: cannot read the wetness of the set floor, using my own puddles:',repr(e));V=(lo-.03+.035*c.fbm(1.9,4,1)).astype(f4);F.follows=False
    V=_up(c,V,g);_fields(g,F,V,lo,hi);F.A=_img('wetfloor_nearA',g.nx,g.ny,False);F.B=_img('wetfloor_nearB',g.nx,g.ny);F.m=_material(src,F)

    bb=[old.matrix_world@Vector(v) for v in old.bound_box];H=(min(v.x for v in bb),min(v.y for v in bb),max(v.x for v in bb),max(v.y for v in bb));tr=(-TX-TW,-TX+TW,TX-TW,TX+TW);old.hide_render=True;old.hide_viewport=True
    inb=lambda x,y:x0<x<x1 and y0<y<y1;gut=lambda x:trench and abs(abs(x)-TX)<TW
    co,fa=_rects(sorted({H[0],H[2],x0,x1,*(tr if trench else())}),[H[1],y0,y1,H[3]],lambda x,y:not inb(x,y) and not gut(x));F.fo=_link(D.objects.new('WETFLOOR_FAR',_mesh('WETFLOOR_FAR',co,fa,src,False)))
    sp=D.objects.get(STRIPS)
    if sp:
        sp.hide_render=True;sp.hide_viewport=True;M=sp.data.materials
        for pl in sp.data.polygons:
            mi=pl.material_index
            if '沟' in M[mi].name and trench: continue
            q=[sp.matrix_world@sp.data.vertices[k].co for k in pl.vertices];a,b=min(v.x for v in q),max(v.x for v in q);co,fa=_rects(sorted({a,b,min(max(x0,a),b),min(max(x1,a),b)}),[H[1],y0,y1,H[3]],lambda x,y:not inb(x,y),q[0].z)
            if fa: _link(D.objects.new('WETFLOOR_STRIP',_mesh('strip',co,fa,M[mi],False)))
    nx=round((x1-x0)/res)+1;ny=round((y1-y0)/res)+1;xs,ys=np.linspace(x0,x1,nx),np.linspace(y0,y1,ny)
    for p in F.a['drains']:
        for a,q in((xs,p[0]),(ys,p[1])):
            for e in(q-.138,q+.138): a[np.abs(a-e).argmin()]=e
    for e in tr:
        if trench and x0+.01<e<x1-.01: xs[np.abs(xs-e).argmin()]=e
    F.xs,F.ys=xs,ys;cx,cy=(xs[1:]+xs[:-1])/2,(ys[1:]+ys[:-1])/2;keep=np.ones((ny-1,nx-1),bool)
    if trench: keep&=~((np.abs(np.abs(cx)-TX)<TW)[None])
    for p in F.a['drains']: keep&=~((np.abs(cx-p[0])<.138)[None]&(np.abs(cy-p[1])<.138)[:,None])
    ii=np.arange(nx*ny).reshape(ny,nx);fa=np.stack([ii[:-1,:-1],ii[:-1,1:],ii[1:,1:],ii[1:,:-1]],-1)[keep];XX,YY=np.meshgrid(xs,ys);F.me=_mesh('WETFLOOR_NEAR',np.stack([XX,YY,XX*0],-1).reshape(-1,3),fa,F.m);F.ob=_link(D.objects.new('WETFLOOR_NEAR',F.me));F.edge=np.minimum(np.minimum(XX-x0,x1-XX),np.minimum(YY-y0,y1-YY))
    if trench:
        xl=[-.098,-.076,-.008,.008,.076,.098];yl=[-.249,-.234];y=-.234
        for _ in range(18): yl+=[y+.013,y+.026];y+=.026
        yl[-1]=.249;me=_grate('wetfloor_grate',xl,yl,lambda i,j:i in(0,2,4) or j%2==0,-.0008,.020,_iron());rng=random.Random(2)
        for sx_ in(-TX,TX):
            _pit('WETFLOOR_TRENCH',sx_-TW,H[1],sx_+TW,H[3],.16)
            for k in range(int((H[3]-H[1])/.5)):
                o=_link(D.objects.new('grate',me));o.location=(sx_+rng.uniform(-.0012,.0012),H[1]+.25+k*.5+rng.uniform(-.0006,.0006),rng.uniform(-.0012,0));o.rotation_euler=(rng.uniform(-.002,.002),rng.uniform(-.006,.006),rng.uniform(-.002,.002))
    for x,y in F.a['drains']:
        xl=[-.145,-.139,-.137,-.115];v=-.115
        for _ in range(10): xl+=[v+.0123,v+.023];v+=.023
        xl+=[.137,.139,.145];nb=len(xl)-1;yl=[-.145,-.139,-.137,-.115,-.040,-.024,.024,.040,.115,.137,.139,.145]
        def so(i,j,nb=nb):
            if i in(0,nb-1) or j in(0,10): return True
            if i in(1,nb-2) or j in(1,9): return False
            return i in(2,nb-3) or j in(2,4,6,8) or i%2==0
        o=_link(D.objects.new('WETFLOOR_DRAIN',_grate('wetfloor_drain',xl,yl,so,-.0039,.014,_iron())));o.location=(x,y,0);_pit('WETFLOOR_SUMP',x-.138,y-.138,x+.138,y+.138,.22)
    CUR=F;update(F);return F
def _top(F):
    k=.00035;e=np.maximum(k-np.abs(F.h-WL),0)/k;t=np.maximum(F.h,WL)+e*e*k*.25+np.clip((F.w-.80)*.00042,0,.0011);return np.maximum(t,F.h+F.s)
def _up(c,V,g):
    """render script"""
    def ax(a,x,x0,axis):
        u=(x-x0)/c.px-.5;i=np.floor(u).astype(int);t=(u-i).astype(f4);n=a.shape[axis];k=[np.clip(i+q,0,n-1) for q in(-1,0,1,2)];w=((-t+2*t*t-t**3)/2,(2-5*t*t+3*t**3)/2,(t+4*t*t-3*t**3)/2,(t**3-t*t)/2)
        return sum(np.take(a,k[q],axis)*(w[q] if axis else w[q][:,None]) for q in range(4))
    return ax(ax(V,g.X,c.x0,1),g.Y,c.y0,0).astype(f4)
def _sample(g,a,x,y):
    u=np.clip((np.asarray(x)-g.x0)/g.px-.5,0,g.nx-1.001);v=np.clip((np.asarray(y)-g.y0)/g.px-.5,0,g.ny-1.001);i=u.astype(int);j=v.astype(int);p=u-i;q=v-j
    return (a[j,i]*(1-p)+a[j,i+1]*p)*(1-q)+(a[j+1,i]*(1-p)+a[j+1,i+1]*p)*q
def update(F=None):
    """render script"""
    F=F or CUR;_put(F.A,(F.h,F.w,F.s,F.paint));_put(F.B,(F.rub,F.tone,F.blood,F.V));F.top=_top(F)
    XX,YY=np.meshgrid(F.xs,F.ys);z=_sample(F.g,F.top+F.off,XX,YY)*ss(F.edge,0,.12);F.me.vertices.foreach_set('co',np.stack([XX,YY,z],-1).astype(f4).ravel());F.me.update()
def _z(p):
    F=CUR;x0,y0,x1,y1=F.box;e=np.minimum(np.minimum(p[:,0]-x0,x1-p[:,0]),np.minimum(p[:,1]-y0,y1-p[:,1]));return np.where(e>0,_sample(F.g,F.top+F.off,p[:,0],p[:,1])*ss(e,0,.12),0.)
def height(x,y):
    """render script"""
    return float(_z(np.array([[x,y]],float))[0])
def depth(x,y):
    """render script"""
    return float(WL-_sample(CUR.g,CUR.h,x,y))

def ripple(center,frame,strength=1.0,kind='drop',reach=1.1):
    """render script"""
    F=CUR;fr=sorted(frame) if isinstance(frame,(list,tuple)) else[frame];img=_rings(kind);fps=bpy.context.scene.render.fps;cx,cy=center[0],center[1];amp=strength*(.00035 if kind=='drop' else .0008)
    x0,y0,x1,y1=F.box
    if not(x0<cx<x1 and y0<cy<y1): print('#wetfloor: ripple outside the box',center)
    nt=F.m.node_tree;N=nt.nodes.new;L=nt.links.new;geo=next(n for n in nt.nodes if n.type=='NEW_GEOMETRY').outputs['Position'];sx=N('ShaderNodeSeparateXYZ');L(geo,sx.inputs[0]);X,Y=S_(nt,sx.outputs[0])-cx,S_(nt,sx.outputs[1])-cy;r=(X*X+Y*Y).m('SQRT');tot=None
    for slot in(fr[0::2],fr[1::2]):
        if not slot: continue
        v=N('ShaderNodeValue');v.name='age';o=v.outputs[0];K=[(slot[0]-.01,-1.,'CONSTANT')]
        for a,b in zip(slot,slot[1:]+[None]):
            e=b-.02 if b else a+RT*fps;K+=[(a,0.,'LINEAR'),(e,(e-a)/fps,'CONSTANT')]
            if b is None: K.append((e+1,-1.,'CONSTANT'))
        for f,q,ip in K: o.default_value=q;o.keyframe_insert('default_value',frame=f)
        path=o.path_from_id('default_value')
        for ly in nt.animation_data.action.layers:
            for st in ly.strips:
                for cb in st.channelbags:
                    for fc in cb.fcurves:
                        if fc.data_path==path:
                            for kp,(f,q,ip) in zip(sorted(fc.keyframe_points,key=lambda k:k.co.x),K): kp.interpolation=ip
        age=S_(nt,o);c=N('ShaderNodeCombineXYZ');L((r*(1/RR)).min(.9995).k,c.inputs[0]);L((age*(1/RT)).max(.0005).min(.9995).k,c.inputs[1]);t=N('ShaderNodeTexImage');t.image=img;t.interpolation='Cubic';t.extension='EXTEND';L(c.outputs[0],t.inputs[0]);sc=N('ShaderNodeSeparateColor');L(t.outputs[0],sc.inputs[0])
        z=S_(nt,sc.outputs[0])*age.m('GREATER_THAN',0.)*amp;tot=z if tot is None else tot+z
    tot=tot*r.ss(reach*.7,reach,1,0);n=nt.nodes['RIPPLE_IN']
    if n.inputs[1].is_linked: tot=tot+S_(nt,n.inputs[1].links[0].from_socket)
    L(tot.k,n.inputs[1])

def _prof(L,p,q,soft=.007):
    """render script"""
    x=np.linspace(-L,L,401);y=np.interp(x,p,q);k=np.exp(-(np.arange(-40,41)*(x[1]-x[0])/soft)**2);y=np.convolve(np.pad(y,40,'edge'),k/k.sum(),'valid');return lambda b:np.interp(b,x,y)
def _sole(kind,a,b,size):
    """render script"""
    a=a/size;b=b/size
    if kind=='leather sole':
        L_=.150;half=_prof(L_,[-L_,-.12,-.085,-.03,.03,.075,.11,L_],[.032,.033,.033,.029,.043,.047,.044,.036])(b)*np.sqrt(np.clip(1-(np.clip(b-.085,0,1)/.065)**2,0,1))*np.sqrt(np.clip(1-(np.clip(-b-.118,0,1)/.032)**2,0,1));mid=_prof(L_,[-L_,-.05,.05,L_],[0,.004,.001,-.010],.02)(b);e=np.minimum(half-np.abs(a-mid),(L_-np.abs(b))*.9)
        body=ss(e,-.001,.002);gap=ss(b,-.083,-.079)*(1-ss(b+a*.35,-.022,0));line=np.exp(-((e-.006)/.0011)**2)*(b>-.02);nail=0
        for i in range(7): t=-math.pi/2+(i-3)*.42;nail=nail+np.exp(-(((a-math.cos(t)*.023)**2+(b+.110-math.sin(t)*.024)**2)/.0016**2))
        return e*size,np.clip(body*(1-gap)*(1-.6*line)-.7*nail,0,1),body*gap*.8+line*body*.5
    L_=.152;half=_prof(L_,[-L_,-.11,-.05,0,.06,.10,L_],[.040,.040,.036,.041,.052,.051,.046])(b)*np.sqrt(np.clip(1-(np.clip(b-.095,0,1)/.057)**2,0,1))*np.sqrt(np.clip(1-(np.clip(-b-.112,0,1)/.040)**2,0,1));mid=_prof(L_,[-L_,-.02,.06,L_],[0,.001,.004,-.004],.02)(b);q=a-mid;e=np.minimum(half-np.abs(q),(L_-np.abs(b))*.9);body=ss(e,-.001,.0015)
    waist=ss(b,-.056,-.052)*(1-ss(b,-.026,-.022));rim=ss(e,.0065,.0055);chev=np.mod(b+np.abs(q)*.62,.0205);lug=ss(chev,.0065,.0078)*ss(chev,.0205,.0195)*ss(np.abs(q),.0028,.0038)*ss(e,.0088,.0098);bars=ss(np.abs(np.mod(b,.0085)-.00425),.0022,.0014)*waist
    con=body*np.maximum(np.maximum(rim*(1-waist),lug*(1-waist)),bars*.7);return e*size,np.clip(con,0,1),np.clip(body-con,0,1)
def boot_prints(path,kind='rubber boot',step=.66,gauge=.10,first=1,strength=1.0,drag=.6,size=1.0,seed=1,do_update=True):
    F=CUR;g=F.g;r=random.Random(seed);P=[Vector((p[0],p[1],0)) for p in path];P=[2*P[0]-P[1]]+P+[2*P[-1]-P[-2]];dense=[]
    for a,b,c,d in zip(P,P[1:],P[2:],P[3:]):
        for k in range(60): u=k/60;dense.append(.5*(2*b+(c-a)*u+(2*a-5*b+4*c-d)*u*u+(3*b-a-3*c+d)*u*u*u))
    dense.append(P[-2]);acc=0;nx=0;out=[];sd=first
    for a,b in zip(dense,dense[1:]):
        acc+=(b-a).length
        if acc<nx: continue
        t=(b-a).normalized();c=b+Vector((t.y,-t.x,0))*sd*gauge*r.uniform(.8,1.2);out.append((c.x,c.y,math.atan2(-t.x,t.y)-sd*(.10 if kind=='leather sole' else .15)+r.gauss(0,.05),sd));nx+=step*r.uniform(.93,1.07);sd=-sd
    miss=0
    for k,(x,y,hd,sd) in enumerate(out):
        if not(g.x0+.27<x<g.x1-.27 and g.y0+.27<y<g.y1-.27): miss+=1;continue
        s,X,Y=g.win(x-.26,y-.26,x+.26,y+.26);c,sn=math.cos(hd),math.sin(hd);H=g.sub(s);n1=H.fbm(.03,3,seed*31+k*7+1);n2=H.fbm(.007,2,seed*31+k*7+2);ax=((X-x)*c+(Y-y)*sn)*sd+n1*.0006;al=-(X-x)*sn+(Y-y)*c+n2*.0005
        e,con,gr=_sole(kind,ax,al,size);load=np.clip(.86+r.uniform(-.5,.5)*ax/.05*.35+r.uniform(-.25,.45)*al/.15*.4+n1*.17+n2*.07,0,1)*strength
        w=F.w[s];sl=F.s[s];air=ss(F.h[s],-.0009,-.0002);thin=float(ss(np.float64(np.median(w)),.68,.80));q=con*load;wn=w*(1-q*(.90*thin+.1))+q*(1-thin)*.75*(.8+.35*n1.clip(-1,1))
        wn=wn+gr*load*(1.1*thin+.25*(1-thin))*(.75+.35*n1);rim=np.exp(-((e+.0032)/.0030)**2)*ss(n1+.5*n2,-.5,1.1);wn=wn+rim*load*(.60*thin+.22)
        if drag:
            ln=drag*r.uniform(.03,.11);st=_str(ax/.006+n1*.3,seed+k)
            for z0,sg in((-.146,-1),(.146,1)):
                if r.random()<.35: continue
                t=(al-z0*size)*sg;m=ss(np.abs(ax),.030*size,.021*size)*ss(t,-.004,.004)*ss(t,ln*(1.2+.35*n1.clip(-1,1)),0)*load;wn=wn*(1-m*.45*thin)+m*(.30+.26*st)
        F.w[s]=np.clip(w*(1-air)+wn*air,0,3);F.tone[s]+=(q*(.075*thin-.045*(1-thin))*(.75+.35*n1)-(gr*.085+rim*.05)*load*(.7+.4*n1))*air
        k_=ss(sl,.0003,.0015);press=np.where(e>0,np.minimum(sl,.0006+.0032*gr+.0003*n2),sl);F.s[s]=np.maximum(0,sl+(press-sl)*np.clip(load+.15,0,1)+rim*k_*.0022*(.7+.5*n1).clip(0,2));F.w[s]=np.maximum(F.w[s],k_*(e>0)*1.9)
    if miss: print('#wetfloor: prints outside the box left out:',miss,'of',len(out))
    if do_update: update(F)
    return out

def _pts(n,area,at,rng,seed):
    if at:
        W=np.array([q[2]**1.2 for q in at]);W/=W.sum();out=[]
        for k in rng.choice(len(at),n,p=W): x,y,r=at[k][:3];a=rng.uniform(0,6.283);d=abs(rng.normal(0,.5))*r;out.append((x+math.cos(a)*d,y+math.sin(a)*d))
        p=np.array(out)
    else:
        x0,y0,x1,y1=area or CUR.box;p=np.column_stack([rng.uniform(x0+.03,x1-.03,n*4),rng.uniform(y0+.03,y1-.03,n*4)]);v=np.sin(p[:,0]*3.1+seed)*np.sin(p[:,1]*2.3+seed*2)+.6*np.sin(p[:,0]*9+p[:,1]*7+seed);p=p[np.argsort(-(v+rng.normal(0,.7,len(v))))[:n]]
    ok=np.ones(len(p),bool)
    for x,y in CUR.a['drains']: ok&=np.maximum(np.abs(p[:,0]-x),np.abs(p[:,1]-y))>.15
    ok&=np.abs(np.abs(p[:,0])-TX)>TW+.01;return p[ok]
def _merge(name,shapes,pick,P,rot,scl,mat,rnd,sink=None):
    """render script"""
    CO=[];FA=[];RN=[];k=0
    for i,s in enumerate(pick): co,fa=shapes[s];CO.append((co*scl[i])@rot[i].T+P[i]);FA.append(fa+k);k+=len(co);RN.append(np.full(len(co),rnd[i],f4))
    if sink is not None:
        st=np.cumsum([0]+[len(c) for c in CO]);A=np.concatenate(CO);lo=np.minimum.reduceat(A[:,2]-_z(A[:,:2]),st[:-1]);A[:,2]-=np.repeat(lo+sink,np.diff(st));CO=[A]
    me=_mesh(name,np.concatenate(CO),np.concatenate(FA),mat);a=me.attributes.new('r','FLOAT','POINT');a.data.foreach_set('value',np.concatenate(RN));return _link(D.objects.new(name,me))
def _rot(yaw,rx,ry):
    c,s=math.cos(yaw),math.sin(yaw);Z=np.array([[c,-s,0],[s,c,0],[0,0,1]]);c,s=math.cos(rx),math.sin(rx);X=np.array([[1,0,0],[0,c,-s],[0,s,c]]);c,s=math.cos(ry),math.sin(ry);return Z@X@np.array([[c,0,s],[0,1,0],[-s,0,c]])
def _icemat():
    m=D.materials.get('wetfloor_ice_water')
    if m: return m
    m=D.materials.new('wetfloor_ice_water');nt=m.node_tree;nt.nodes.clear();N=nt.nodes.new;L=nt.links.new;at=N('ShaderNodeAttribute');at.attribute_name='r';r=S_(nt,at.outputs['Fac']);g=N('ShaderNodeNewGeometry').outputs['Position']
    def noise(sc,d=3): n=N('ShaderNodeTexNoise');n.inputs['Scale'].default_value=sc;n.inputs['Detail'].default_value=d;L(g,n.inputs['Vector']);return S_(nt,n.outputs[0])
    a=noise(170);p=N('ShaderNodeBsdfPrincipled');I=p.inputs;cl=((a-.5)*3.2+r*1.3-.25).ss(0,1.);L(_mix(nt,cl,(.90,.96,.98),(.74,.79,.82)),I['Base Color']);L((.95-cl*.72).k,I['Transmission Weight']);I['IOR'].default_value=1.31;L((.03+cl*.30).k,I['Roughness']);I['Coat Weight'].default_value=.5;I['Coat Roughness'].default_value=.02;I['Coat IOR'].default_value=1.33;I['Subsurface Weight'].default_value=.9;I['Subsurface Radius'].default_value=(1,1,1);I['Subsurface Scale'].default_value=.007
    b=N('ShaderNodeBump');b.inputs['Strength'].default_value=.6;b.inputs['Distance'].default_value=.0012;L((noise(120,2)*.8+a*.2).k,b.inputs['Height']);L(b.outputs[0],I['Normal']);o=N('ShaderNodeOutputMaterial');L(p.outputs[0],o.inputs[0]);return m
def _auto_ice():
    x0,y0,x1,y1=CUR.box;L=[(x,y,max(rx,ry)*1.15) for x,y,rx,ry,h in CUR.a['slush'] if x0<x<x1 and y0<y<y1];r=random.Random(4);return L+[(r.uniform(x0+.2,x1-.2),r.uniform(y0+.2,y1-.2),r.uniform(.12,.4)) for _ in range(max(3,int((x1-x0)*(y1-y0)/3)))]
def ice(n=1500,area=None,at=None,seed=3,size=(.0018,.011)):
    """render script"""
    rng=np.random.default_rng(seed);sh=[]
    for k in range(20):
        bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=2 if k<10 else 1,radius=1);co=np.array([v.co[:] for v in bm.verts]);fa=np.array([[v.index for v in f.verts] for f in bm.faces]);bm.free()
        for _ in range(9): d=rng.normal(size=3);d/=np.linalg.norm(d);co=co-np.outer(np.maximum(co@d-rng.uniform(.30,.72),0),d)*.99
        co*=rng.uniform(.5,1,3)*(1,1,.62);co*=(1+.05*np.sin(co@rng.normal(size=3)*4))[:,None];sh.append((co,fa))
    p=_pts(n,area,at or(None if area else _auto_ice()),rng,seed);n=len(p);s=size[0]+(size[1]-size[0])*rng.random(n)**3.2
    o=_merge('WETFLOOR_ICE',sh,rng.integers(0,10,n)+np.where(s<.0045,10,0),np.column_stack([p,_z(p)+s*rng.uniform(.18,.5,n)]),[_rot(rng.uniform(0,6.28),rng.normal(0,.5),rng.normal(0,.5)) for _ in range(n)],s,_icemat(),rng.random(n),s*rng.uniform(.10,.55,n));o.data.set_sharp_from_angle(angle=.62);return o
def scales(n=700,area=None,at=None,seed=5,size=(.0022,.0052)):
    """render script"""
    rng=np.random.default_rng(seed);sh=[]
    for k in range(6):
        nr,na=5,22;co=[(0,-.25,0)];fa=[]
        for i in range(1,nr+1):
            for j in range(na): a=2*math.pi*j/na;R=1+.05*math.cos(2*a)+(.06*math.cos(j*math.pi) if math.sin(a)<-.45 else 0)+rng.uniform(-.02,.02);x,y=math.cos(a)*R*i/nr,math.sin(a)*R*i/nr*.94-.25*(1-i/nr);co.append((x,y,.16*x*x*(.6+k*.12)+.07*y*y+(.012 if i%2 else 0)))
        for j in range(na): fa.append((0,1+j,1+(j+1)%na))
        for i in range(nr-1):
            for j in range(na): a,b=1+i*na+j,1+i*na+(j+1)%na;fa+=[(a,a+na,b+na),(a,b+na,b)]
        sh.append((np.array(co),np.array(fa)))
    m=D.materials.get('wetfloor_scale_water')
    if not m:
        m=D.materials.new('wetfloor_scale_water');nt=m.node_tree;nt.nodes.clear();N=nt.nodes.new;L=nt.links.new;at_=N('ShaderNodeAttribute');at_.attribute_name='r';r=S_(nt,at_.outputs['Fac']);p=N('ShaderNodeBsdfPrincipled');I=p.inputs
        L(_mix(nt,r.ss(.55,1),(.44,.43,.40),(.42,.30,.26)),I['Base Color']);I['Roughness'].default_value=.24;I['Coat Weight'].default_value=.8;I['Coat Roughness'].default_value=.05;I['Thin Film Thickness'].default_value=380;I['Thin Film IOR'].default_value=1.45;I['Metallic'].default_value=.12
        tr=N('ShaderNodeBsdfTransparent');mx=N('ShaderNodeMixShader');L((.16+r*r*.34).k,mx.inputs[0]);L(tr.outputs[0],mx.inputs[1]);L(p.outputs[0],mx.inputs[2]);o=N('ShaderNodeOutputMaterial');L(mx.outputs[0],o.inputs[0])
    if at: p=_pts(n,area,at,rng,seed)
    else: p=_pts(n*3,area,None,rng,seed);e=np.abs(_sample(CUR.g,CUR.h,p[:,0],p[:,1])-WL)+rng.random(len(p))*.0007+.0012*(np.sin(p[:,0]*5.3+1)*np.sin(p[:,1]*4.1)<.15);p=p[np.argsort(e)[:n]]
    n=len(p);st=rng.random(n)<.06;rot=[_rot(rng.uniform(0,6.28),rng.uniform(.4,1.2) if q else rng.normal(0,.05),rng.normal(0,.05)+(math.pi if rng.random()<.4 else 0)) for q in st];s=rng.uniform(*size,n);return _merge('WETFLOOR_SCALES',sh,rng.integers(0,6,n),np.column_stack([p,_z(p)+np.where(st,s*.45,s*.13+.0001)]),rot,s,m,rng.random(n),np.where(st,.0006,.00008))
def straps(n=9,area=None,seed=8,where=None):
    """render script"""
    rng=random.Random(seed);x0,y0,x1,y1=area or CUR.box;cols=[(.62,.62,.58),(.03,.10,.26),(.55,.36,.03)];out=[]
    W=where or [(rng.uniform(x0+.15,x1-.15),rng.uniform(y0+.15,y1-.15),rng.uniform(0,6.28),rng.uniform(.06,.26),rng.uniform(.05,.3),rng.choice((0,0,1,2))) for _ in range(n)]
    for x,y,yaw,ln,cr,cl in W:
        n_=max(12,int(ln/.0016));C=[];up=rng.random()<.6;tw=rng.uniform(-.5,.5);cur=rng.uniform(-2.5,2.5)
        for k in range(n_+1):
            t=k/n_;d=(t-.5)*ln;a=yaw+cur*d*2;x+=math.cos(a)*ln/n_;y+=math.sin(a)*ln/n_;C.append((x,y,min(.05,d*d/(2*cr)) if up else .0014*math.sin(t*9)+.0014,a,tw*(t-.5)*(1 if up else .15)))
        zf=_z(np.array([[c[0],c[1]] for c in C]));lift=max(zf[k]-C[k][2] for k in range(n_+1));co=[];fa=[]
        for k,(px,py,z,a,ro) in enumerate(C):
            for q,(sd,tz) in enumerate(((-1,0),(-.33,0),(.33,0),(1,0),(1,1),(.33,1),(-.33,1),(-1,1))): co.append((px-math.sin(a)*sd*.006,py+math.cos(a)*sd*.006,z+lift+.0002+tz*.0006+(.00012*(1 if (k+q)%2 else -1) if q in(5,6) else 0)+math.sin(ro)*sd*.006+abs(math.sin(ro))*.006))
        for k in range(n_):
            for q in range(8): a_,b=k*8+q,k*8+(q+1)%8;fa.append((a_,b,b+8,a_+8))
        for s in(0,n_*8): fa+=[(s,s+1,s+6,s+7),(s+1,s+2,s+5,s+6),(s+2,s+3,s+4,s+5)]
        o=_link(D.objects.new('WETFLOOR_STRAP',_mesh('strap',co,fa,_plain(f'wetfloor_strap_water{cl}',cols[cl],.30,coat=.35))));o.data.set_sharp_from_angle(angle=.9);out.append(o)
    return out
def pulp(n=12,area=None,seed=12,where=None):
    """render script"""
    rng=np.random.default_rng(seed);x0,y0,x1,y1=area or CUR.box;W=where or [(*q,rng.uniform(.012,.05)) for q in _pts(n,(x0+.15,y0+.15,x1-.15,y1-.15),None,rng,seed)];CO=[];FA=[];k0=0;N_=44;u=np.linspace(-1.15,1.15,N_);A,B=np.meshgrid(u,u)
    for x,y,sz in W:
        for lay in range(rng.integers(1,4)):
            ox,oy=rng.normal(0,sz*.3,2);yaw=rng.uniform(0,6.28);s=sz*rng.uniform(.55,1);G=Grid(-1.15,-1.15,1.15,1.15,2.3/N_);n1=G.fbm(.7,4,int(rng.integers(1,9999)),.6);n2=G.fbm(.13,2,int(rng.integers(1,9999)),.6)
            e=1-np.maximum(np.abs(A)*rng.uniform(.9,1.6),np.abs(B)*rng.uniform(.9,1.5))+n1*.075+n2*.035;c,q=math.cos(yaw),math.sin(yaw);p=np.column_stack([(x+ox+(A*c-B*q)*s).ravel(),(y+oy+(A*q+B*c)*s).ravel()])
            z=_z(p).reshape(A.shape)+.0004+lay*.0007+np.abs(n1)*.0011*min(1,sz/.03)+.0005*np.sin(A*s/.0075*2*math.pi)*(lay>0)+n2*.00018;z=np.where(e<.09,z-.0011*(1-np.clip(e,0,1)/.09),z);ok=e>0;kf=ok[:-1,:-1]&ok[1:,:-1]&ok[:-1,1:]&ok[1:,1:];ii=np.arange(N_*N_).reshape(N_,N_)+k0
            FA.append(np.stack([ii[:-1,:-1],ii[:-1,1:],ii[1:,1:],ii[1:,:-1]],-1)[kf]);CO.append(np.column_stack([p,z.ravel()]));k0+=N_*N_
    m=D.materials.get('wetfloor_pulp_water')
    if not m:
        m=D.materials.new('wetfloor_pulp_water');nt=m.node_tree;nt.nodes.clear();N=nt.nodes.new;L=nt.links.new;g=N('ShaderNodeNewGeometry').outputs['Position']
        def noise(sc,d=4): n=N('ShaderNodeTexNoise');n.inputs['Scale'].default_value=sc;n.inputs['Detail'].default_value=d;n.inputs['Roughness'].default_value=.65;L(g,n.inputs['Vector']);return S_(nt,n.outputs[0])
        a,b=noise(45),noise(900,3);p=N('ShaderNodeBsdfPrincipled');I=p.inputs;L(_mix(nt,(a*.7+b*.4).ss(.4,.72),(.040,.029,.020),(.098,.071,.048)),I['Base Color']);I['Roughness'].default_value=.62;L(noise(30).ss(.45,.6).k,I['Coat Weight']);I['Coat Roughness'].default_value=.14;I['Coat IOR'].default_value=1.33
        bp=N('ShaderNodeBump');bp.inputs['Strength'].default_value=1;bp.inputs['Distance'].default_value=.0006;L((b+a*.6).k,bp.inputs['Height']);L(bp.outputs[0],I['Normal']);o=N('ShaderNodeOutputMaterial');L(p.outputs[0],o.inputs[0])
    return _link(D.objects.new('WETFLOOR_PULP',_mesh('pulp',np.concatenate(CO),np.concatenate(FA),m)))
def bubbles(n=260,area=None,seed=15,at=None):
    """render script"""
    rng=np.random.default_rng(seed);p=_pts(4000,area,None,rng,seed);d=WL-_sample(CUR.g,CUR.h,p[:,0],p[:,1]);c=p[(d>.0004)&(d<.0014)];c=c[rng.permutation(len(c))][:max(6,n//16)]
    if at: c=np.array([q[:2] for q in at])
    if not len(c): return None
    bm=bmesh.new();bmesh.ops.create_uvsphere(bm,u_segments=16,v_segments=12,radius=1);bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=(0,0,0),plane_no=(0,0,1),clear_inner=True);bmesh.ops.triangulate(bm,faces=bm.faces);bm.verts.index_update();co=np.array([v.co[:] for v in bm.verts]);fa=np.array([[v.index for v in f.verts] for f in bm.faces]);bm.free();P=[];S=[]
    for _ in range(n*6):
        if len(P)>=n: break
        s=.0005+.0019*rng.random()**3;v=c[rng.integers(len(c))]+rng.normal(0,.006,2)
        if all((v[0]-a[0])**2+(v[1]-a[1])**2>(s+b)**2*.8 for a,b in zip(P,S)): P.append(v);S.append(s)
    P=np.array(P);S=np.array(S);m=D.materials.get('wetfloor_bubble_water')
    if not m:
        m=D.materials.new('wetfloor_bubble_water');nt=m.node_tree;nt.nodes.clear();N=nt.nodes.new;L=nt.links.new;f=N('ShaderNodeLayerWeight');f.inputs[0].default_value=.12;t=N('ShaderNodeBsdfTransparent');g=N('ShaderNodeBsdfGlossy');g.inputs['Roughness'].default_value=.02;x=N('ShaderNodeMixShader');L(f.outputs['Fresnel'],x.inputs[0]);L(t.outputs[0],x.inputs[1]);L(g.outputs[0],x.inputs[2]);o=N('ShaderNodeOutputMaterial');L(x.outputs[0],o.inputs[0])
    return _merge('WETFLOOR_BUBBLES',[(co,fa)],[0]*len(P),np.column_stack([P,_z(P)-S*.12]),[np.eye(3)]*len(P),S,m,[0]*len(P))
def debris(amount=1.0,seed=3):
    """render script"""
    x0,y0,x1,y1=CUR.box;A=(x1-x0)*(y1-y0)*amount;return dict(ice=ice(int(330*A),seed=seed),scales=scales(int(42*A),seed=seed+2),straps=straps(max(2,int(.45*A)),seed=seed+5),pulp=pulp(max(2,int(.7*A)),seed=seed+9),bubbles=bubbles(int(16*A),seed=seed+12))
