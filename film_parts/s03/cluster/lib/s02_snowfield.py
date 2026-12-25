"""render script"""
import bpy, math, random
import numpy as np
from mathutils import Vector, Euler, noise
from mathutils.bvhtree import BVHTree
D=bpy.data
EDGE=(-.95,.95,-2.35,3.75); POLE=(-1.8,4.9); PIT=(-1.72,4.49); DOOR=(-5.25,2.45)
ZW,ZR,XC=.148,-.020,-1.333
WHEELS=[(-.815,-1.36),(.855,-1.36),(-.815,2.843),(.855,2.843)]

_G=[np.random.default_rng(209+k).random((257,257)).astype('f') for k in range(8)]
for _g in _G: _g[256]=_g[0]; _g[:,256]=_g[:,0]
def vn(x,y,s,k=0):
    u=x*s+37.3*k+500; v=y*s+11.7*k+500; i=np.floor(u).astype('i4'); j=np.floor(v).astype('i4'); a=(u-i).astype('f'); b=(v-j).astype('f')
    a=a*a*a*(a*(a*6-15)+10); b=b*b*b*(b*(b*6-15)+10); g=_G[k%8]; i%=256; j%=256
    return 2*((g[i,j]*(1-a)+g[i+1,j]*a)*(1-b)+(g[i,j+1]*(1-a)+g[i+1,j+1]*a)*b)-1
def fbm(x,y,s,k=0,o=4,r=.55):
    c,sn=.8,.6; z=0; a=1
    for n in range(o): z=z+a*vn(x,y,s,k+n); x,y=c*x-sn*y,sn*x+c*y; s*=2.03; a*=r
    return z
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def rect(x,y,wob=True):
    """render script"""
    x0,x1,y0,y1=EDGE; r=.10; qx=np.abs(x-(x0+x1)/2)-(x1-x0)/2+r; qy=np.abs(y-(y0+y1)/2)-(y1-y0)/2+r
    d=np.hypot(np.maximum(qx,0),np.maximum(qy,0))+np.minimum(np.maximum(qx,qy),0)-r
    return d+(.010*fbm(x,y,2.6,1,2)+.0055*fbm(x,y,17,3,3)+.0022*fbm(x,y,75,5,2) if wob else 0)
def axis(*seg):
    """render script"""
    a=[]
    for x0,x1,s in seg: n=max(1,int(round((x1-x0)/s))); a+=list(np.linspace(x0,x1,n,endpoint=False))
    return np.array(a+[seg[-1][1]])

SOLE={
 'leather':(.047,.030,.033,.73,1.9,1.55,None,.27),'square':(.049,.032,.035,.84,3.4,2.4,'welt',.27),'round':(.051,.036,.037,.80,2.2,2.0,'rib',.28),
 'chevron':(.050,.037,.038,.79,2.1,1.9,'chev',.29),'lug':(.054,.042,.041,.82,2.4,2.1,'lug',.30),'galosh':(.056,.045,.043,.82,2.4,2.2,'dot',.30),'pump':(.039,.022,.015,.66,1.7,1.35,None,.11)}
_OUT={}
def outline(kind,L):
    k=(kind,round(L,4))
    if k in _OUT: return _OUT[k]
    b,w,h,tt,p,q,_,hl=SOLE[kind]; s=L/.300; t=np.linspace(0,1,90); th=.12 if kind!='pump' else .055
    kt=[0,.16,.30,.45,.64,.74,.88,1]
    def side(ball,waist,heel,big):
        v=np.interp(t,kt,[heel,heel,waist*1.04,waist,ball*.985,ball,ball*big,ball*big*.9]); v=np.convolve(np.pad(v,9,'edge'),np.hanning(19)/np.hanning(19).sum(),'valid')
        v=v*np.sqrt(np.clip(1-(np.clip(th-t,0,1)/th)**2,0,1)); u=np.clip((t-tt)/(1-tt),0,1); return v*np.clip(1-u**p,0,1)**(1/q)*s
    lat=side(b*1.03,w*1.10,h,.95); med=side(b*.97,w*.80,h,1.0); bend=.006*np.sin(np.pi*t)*s; y=(t-.5)*L
    P=np.concatenate([np.stack([lat-bend,y],1),np.stack([-med-bend,y],1)[::-1][1:-1]]); _OUT[k]=P; return P
def sdf(X,Y,P):
    A=P; B=np.roll(P,-1,0); best=np.full(X.shape,9.,'f'); ins=np.zeros(X.shape,bool)
    for (ax,ay),(bx,by) in zip(A,B):
        dx,dy=bx-ax,by-ay; u=np.clip(((X-ax)*dx+(Y-ay)*dy)/max(1e-9,dx*dx+dy*dy),0,1); best=np.minimum(best,(X-ax-u*dx)**2+(Y-ay-u*dy)**2)
        if abs(dy)>1e-9: ins^=((ay>Y)!=(by>Y))&(X<(bx-ax)*(Y-ay)/dy+ax)
    best=np.sqrt(best); return np.where(ins,-best,best)
class Field:
    """render script"""
    def __init__(s,xs,ys,sub):
        s.xs,s.ys=xs,ys; s.X,s.Y=[a.astype('f8') for a in np.meshgrid(xs,ys)]; s.S=sub(s.X,s.Y); n=s.X.shape; s.T,s.P,s.C,s.M,s.W=[np.zeros(n,'f') for _ in range(5)]
    def win(s,x0,x1,y0,y1):
        i=np.searchsorted(s.xs,(x0,x1)); j=np.searchsorted(s.ys,(y0,y1)); return (slice(max(0,j[0]-1),j[1]+1),slice(max(0,i[0]-1),i[1]+1))
    def hit(s,x,y,r): return s.xs[0]-r<x<s.xs[-1]+r and s.ys[0]-r<y<s.ys[-1]+r
def stamp(F,x,y,ang,side,kind='leather',L=.300,w=.8,drag=0.,sl=None,parts=False):
    """render script"""
    r=L/2+.06+drag
    if not F.hit(x,y,r): return None
    k=sl or F.win(x-r,x+r,y-r,y+r); X,Y=F.X[k]-x,F.Y[k]-y
    if X.size<9: return None
    c,s=math.cos(ang),math.sin(ang); v=X*c+Y*s; u=(X*s-Y*c)*side; gx,gy=F.X[k],F.Y[k]; T=F.T[k]; hl=SOLE[kind][7]; tr=SOLE[kind][6]
    n1=fbm(gx,gy,48,2,3); n2=vn(gx,gy,190,4); n3=fbm(gx,gy,14,5,2); n4=fbm(gx,gy,105,7,2); cl=.5+.5*math.sin(x*91+y*57); near=(np.abs(u)<.10)&(np.abs(v)<L/2+.04); T0=float(np.median(T[near])) if near.any() else .018
    if T0<.002: return None
    d=sdf(u,v,outline(kind,L)); t=v/L+.5; slump=ss(.25,.75,n3)
    dn=d+.0017*n1+.0010*n4+.0007*n2+.0012*n3; q=1-ss(-.0060,.0022+.009*slump,dn)
    heel=1-ss(hl-.012,hl+.012,t); fore=ss(hl+.08,hl+.13,t); arch=np.clip(1-heel-fore,0,1);
    if kind in('lug','galosh'): arch=arch*.55
    lo=T0*(.34-.17*w)+.0012*n1+.0005*n2; fl=lo*fore+(T0*(.15-.17*w)+.0011*n1+.0004*n2)*heel+T0*(.70-.12*w)*arch*(1+.12*n1)
    fl=fl+.0026*ss(.86,1.0,t)+.0010*(np.abs(u)/.05)**2; a=u/L*.3; b=v/L*.3; pt=0
    if tr=='rib': pt=.5+.5*np.sin(b*2*np.pi/.0095+.6*np.sin(a*60))
    elif tr=='chev': pt=.5+.5*np.sin((b+np.abs(np.mod(a+.5,.032)-.016)*.9)*2*np.pi/.0115)
    elif tr=='lug': pt=np.maximum(ss(.35,.8,np.sin(b*2*np.pi/.021+np.sign(a)*.9)),ss(.0045,.002,np.abs(a)))
    elif tr=='dot': pt=ss(.1,.8,np.sin(a*2*np.pi/.0125)*np.sin(b*2*np.pi/.0125))
    elif tr=='welt': pt=np.exp(-((d+.007)/.0016)**2)*.7
    fl=fl+.0030*pt*np.where(d<-.004,1,0)*(fore+.8*heel)*(.55+.45*w)*ss(-.75,.35,n3+.9*cl-.35)+T0*.22*np.clip(n4-.05,0,.8)*np.exp(-np.maximum(-d,0)/.010)+T0*.25*np.clip(n1-.62,0,.6); fl=np.maximum(fl,-.0015); new=np.minimum(T,fl); out=d>0
    rb=np.clip(.5+.75*n1+.25*n4,0,1.25); rim=T0*(.27*np.exp(-((d-.008-.003*n3)/(.0085+.003*rb))**2)*rb*(.45+.8*ss(-.5,.6,n3))+.07*np.exp(-np.maximum(d,0)/.022))*(.45+.55*w)*(d>-.001)*(1+.5*ss(.85,1.05,t)+.4*ss(.1,-.05,t))
    Tn=T*(1-q)+new*q+rim*(1-q);
    if drag>0:
        for sg,ln,wd in((-1,drag,.022),(1,drag*.75,.026)):
            z=sg*v-L/2+.02; g=(1-ss(wd*.55,wd*1.15,np.abs(u-.004*n3)+.004*n1))*ss(0,.012,z)*(1-ss(ln*.35,ln+.02,z)); Tn=Tn*(1-g*.55*(.6+.4*w)); Tn=Tn+T0*.22*np.exp(-((np.abs(u)-wd*1.1)/.007)**2)*ss(0,.02,z)*(1-ss(ln*.5,ln+.02,z))*np.clip(.4+n1,0,1.5); q=np.maximum(q,.45*g)
    F.T[k]=Tn; F.P[k]=np.maximum(F.P[k]*(1-.4*q),q); F.C[k]=np.maximum(F.C[k],.30*q*(.6+.5*n3)); F.W[k]+=((d>-.012)&(d<.030))*np.exp(-np.abs(d-.006)/.011)*w*(1+n3).astype('f')
    return heel if not parts else np.clip(heel+.5*arch*(t<hl+.05),0,1)

def crowd():
    q=random.Random(41); K=list(SOLE); PR=[]; ST=[]; x0,x1,y0,y1=EDGE
    def shoe(i):
        k=['leather','round','square','lug','leather','chevron','pump','galosh','leather','round','chevron','leather','square','round','lug'][i%15]
        return k,{'pump':.238,'lug':.315,'galosh':.325}.get(k,.285)+q.uniform(-.008,.018),q.uniform(.45,1.0)
    def pair(x,y,a,kd,L,w,fidget=0,gap=None,toe=None):
        """render script"""
        gap=gap or q.uniform(.095,.135)
        for f in range(fidget):
            bx=q.uniform(-.13,-.03); da=q.uniform(-.28,.28); sx=q.uniform(-.07,.07)
            for sd in(1,-1):
                if q.random()<.8: P1(x,y,a+da,sd,kd,L,w*.75,gap,bx+q.uniform(-.03,.03),sx,q.choice((0,0,.05)))
        for sd in(1,-1): P1(x,y,a,sd,kd,L,min(1,w+q.uniform(-.12,.12)),gap,q.uniform(-.014,.014)-(.05 if fidget and sd>0 else 0),0,0)
        ST.append((x,y,a,kd))
    def P1(x,y,a,sd,kd,L,w,gap,back,sx,drag):
        o=gap*sd+sx; PR.append(dict(x=x+o*math.sin(a)+back*math.cos(a),y=y-o*math.cos(a)+back*math.sin(a),ang=a-sd*math.radians(q.uniform(4,13)),side=sd,kind=kd,L=L,w=w,drag=drag))
    def trail(pts,kd,L,w,step=None,drag=.03):
        step=step or .60+q.uniform(-.06,.10); P=[Vector(p) for p in pts]; seg=[(b-a).length for a,b in zip(P,P[1:])]; tot=sum(seg); n=int((tot-.34)/step); sd=q.choice((1,-1)); s0=tot-.44-(n-1)*step
        for i in range(n):
            s=s0+i*step+q.uniform(-.05,.05); k=0
            while k<len(seg)-1 and s>seg[k]: s-=seg[k]; k+=1
            d=(P[k+1]-P[k]).normalized(); p=P[k]+d*s; a=math.atan2(d.y,d.x); sd=-sd
            if abs(p.x-XC)<.05 : p.x-=.09
            PR.append(dict(x=p.x+.08*sd*math.sin(a),y=p.y-.08*sd*math.cos(a),ang=a-sd*math.radians(q.uniform(2,12)),side=sd,kind=kd,L=L,w=w*q.uniform(.8,1.1),drag=max(0,q.uniform(-.02,2*drag))))
    dr=lambda:(DOOR[0]+.1,DOOR[1]+q.uniform(-.30,.30)); i=0

    for yy,da,fg in((-1.92,6,0),(-1.18,-4,1),(-.71,3,0),(.06,-2,2),(.52,-5,0),(1.10,2,1),(1.94,-3,0),(2.42,4,2),(3.22,-7,0)):
        kd,L,w=shoe(i); i+=1; a=math.radians(da+q.uniform(-3,3)); x=x0-.028-q.uniform(0,.030)-L/2*math.cos(a)
        trail([dr(),(-3.4,2.45+(yy-2.45)*.42+q.uniform(-.12,.12)),(-1.75,yy+q.uniform(-.06,.06)),(x,yy)],kd,L,w,drag=.07 if i in(3,6) else .025); pair(x,yy,a,kd,L,w,fg,gap=.06 if kd=='pump' else None)
    for xx in(-.50,.32):
        kd,L,w=shoe(i); i+=1; a=math.radians(90+q.uniform(-7,7)); y=y0-.035-L/2; trail([dr(),(-2.9,.2),(-1.7,-2.4),(xx-.15,-3.15),(xx,y)],kd,L,w); pair(xx,y,a,kd,L,w,1 if xx>0 else 0)
    for yy in(-.85,.62):
        kd,L,w=shoe(i); i+=1; a=math.radians(180+q.uniform(-7,7)); x=x1+.035+L/2; trail([dr(),(-2.7,-.4),(-1.8,-2.75),(.9,-3.35),(1.75,-1.9),(1.7,yy),(x,yy)],kd,L,w); pair(x,yy,a,kd,L,w,0)
    for xx in(-.42,.26):
        kd,L,w=shoe(i); i+=1; a=math.radians(-90+q.uniform(-7,7)); y=y1+.035+L/2; trail([dr(),(-1.72,2.80),(xx-.42,4.36),(xx,y+.35),(xx,y)],kd,L,w); pair(xx,y,a,kd,L,w,1 if xx<0 else 0)
    return PR,ST

def _stranger():
    S=[]; y=8.72
    for i in range(7): sd=1 if i%2 else -1; S.append((-2.42-.082*sd,y-.640*i,math.radians(-90)-sd*math.radians(6),sd))
    S.append((-2.23,4.62,math.radians(-24),1)); S[-2]=(-2.27,4.86,math.radians(-52),-1); return S
STEPS=_stranger(); UP=[(-1.90,3.80,math.radians(-112),1),(-1.67,3.76,math.radians(-96),-1)]
def pit(F):
    """render script"""
    k=F.win(PIT[0]-.62,PIT[0]+.50,PIT[1]-1.05,PIT[1]+.35); X,Y=F.X[k]-PIT[0],F.Y[k]-PIT[1]; T=F.T[k]; n=fbm(X,Y,20,3,3); nl=fbm(X,Y,6,6,2); nf=fbm(X,Y,75,1,2); T0=.026
    a=np.arctan2(Y-.05,X); r=np.hypot(X,Y-.05)
    hem=.33+.05*np.sin(a*3+1)+.045*nl+.03*np.cos(a)-.12*ss(.0,.9,np.sin(a)); co=1-ss(hem-.045,hem+.004,r+.007*n); fold=.5+.5*np.sin(a*13+2.2*nl+r*9)
    T1=T*(1-co)+np.minimum(T,T0*(.36+.34*fold*ss(.12,.28,r))+.0016*n)*co; edge=np.exp(-((r-hem-.010)/.011)**2)*np.clip(.5+n,0,1.6); T1=T1+.010*edge*(np.sin(a)<.75)
    seat=1-ss(.86,1.10,((np.abs(X-.01)/.185)**2.6+(np.abs(Y-.01)/.130)**2.6)**(1/2.6)+.07*n); T1=T1*(1-seat)+np.minimum(T1,.0036+.0022*n+.0010*nf)*seat; ps=np.maximum(.55*co,seat)
    c,s=math.cos(.35),math.sin(.35); hx,hy=X+.385,Y+.055; U=hx*c+hy*s; V=-hx*s+hy*c
    palm=np.hypot(U/.043,(V+.012)/.047); fin=np.maximum(np.abs(U+.002)/.041,np.abs(V+.075)/.050); fg=.0035*np.cos(U*2*np.pi/.0205); th=np.hypot((U-.050)/.017,(V+.030)/.036)
    g=1-ss(.80,1.15,np.minimum(np.minimum(palm,fin+(V<-.05)*fg*14),th)+.10*n); T1=T1*(1-g)+np.minimum(T1,.0065+.0016*n+fg*.25)*g+.006*np.exp(-((np.minimum(palm,fin)-1.25)/.14)**2)*np.clip(.4+n,0,1.5)*(1-co); ps=np.maximum(ps,.8*g)
    for sx,l,m in((-.105,.70,.20),(.12,.60,.13)):
        hx=X-sx-.10*(Y+l); g=np.clip((Y+l)/m,0,1.3); b=(1-ss(.62,1.12,np.hypot(hx/(.040-.012*g),np.minimum(Y+l-.03,0)/.032)+.16*n))*(1-ss(.35,1.15,g+.14*n))*(Y>-l-.02); T1=T1*(1-b)+np.minimum(T1,.0025+.0020*n)*b; T1=T1+.020*np.exp(-((hx/.048)**2+((Y+l+.045)/.026)**2))*np.clip(.8+.7*n,0,2); ps=np.maximum(ps,.85*b)
    T1=T1+.013*np.exp(-((Y-.16)/.05)**2-(X/.22)**2)*np.clip(.7+n,0,2)
    F.T[k]=T1; F.P[k]=np.maximum(F.P[k],ps); F.C[k]=np.maximum(F.C[k],.16*ps); F.W[k]+=(1.6*edge+.9*np.exp(-((r-.34)/.10)**2)+.25*co).astype('f')
def scuff(F,k):
    """render script"""
    X,Y=F.X[k]-PIT[0],F.Y[k]-PIT[1]; T=F.T[k]; n=fbm(X,Y,24,5,3); a=1-ss(.60,1.10,np.hypot((X+.27)/.15,(Y+.02)/.13)+.14*n); T1=T*(1-a)+np.minimum(T,.0050+.0020*n)*a
    b=(1-ss(.5,1.1,np.abs(X+.06-.25*Y)/.085+.16*n))*ss(-.44,-.36,Y)*(1-ss(-.20,-.12,Y)); T1=T1*(1-.62*b); T1=T1+.012*np.exp(-(((X+.17)/.10)**2+((Y+.44)/.03)**2))*np.clip(.6+n,0,2)+.008*np.exp(-((np.hypot((X+.27)/.15,(Y+.02)/.13)-1.15)/.10)**2)*np.clip(.3+n,0,2)
    F.T[k]=T1; F.P[k]=np.maximum(F.P[k],np.maximum(.8*a,.6*b)); F.W[k]+=(a+b).astype('f')

class Mat:
    def __init__(s,name):
        s.m=D.materials.new(name); s.m.use_nodes=True; s.t=s.m.node_tree; s.b=next(n for n in s.t.nodes if n.type=='BSDF_PRINCIPLED').inputs; s.geo=s.n('ShaderNodeNewGeometry'); s.pos=s.geo.outputs['Position']
    def n(s,k,**p):
        n=s.t.nodes.new('ShaderNode'+k if not k.startswith('ShaderNode') else k)
        for a,v in p.items(): setattr(n,a,v)
        return n
    def put(s,i,v):
        if v is None: return
        if hasattr(v,'links'): s.t.links.new(v,i)
        else: i.default_value=(*v,1) if hasattr(v,'__len__') and len(i.default_value)==4 and len(v)==3 else v
    def att(s,a,kind='GEOMETRY'): return s.n('Attribute',attribute_name=a,attribute_type=kind).outputs['Fac']
    def op(s,o,a,b=None,c=None,cl=False):
        n=s.n('Math',operation=o,use_clamp=cl)
        for i,v in enumerate((a,b,c)): s.put(n.inputs[i],v)
        return n.outputs[0]
    def noise(s,sc,det=3,ro=.6,dist=0,vec=None):
        n=s.n('TexNoise'); s.put(n.inputs['Vector'],vec or s.pos); n.inputs['Scale'].default_value=sc; n.inputs['Detail'].default_value=det; n.inputs['Roughness'].default_value=ro; n.inputs['Distortion'].default_value=dist; return n.outputs[0]
    def ramp(s,x,a,b,c=0.,d=1.):
        n=s.n('MapRange',interpolation_type='SMOOTHSTEP')
        for i,v in enumerate((x,a,b,c,d)): s.put(n.inputs[i],v)
        return n.outputs[0]
    def mix(s,f,a,b):
        n=s.n('Mix',data_type='RGBA'); s.put(n.inputs[0],f); s.put(n.inputs[6],a); s.put(n.inputs[7],b); return n.outputs[2]
    def set(s,k,v): s.put(s.b[k],v)
    def bump(s,h,dist,st=1.0,nor=None):
        n=s.n('Bump'); s.put(n.inputs['Height'],h); n.inputs['Distance'].default_value=dist; s.put(n.inputs['Strength'],st); s.put(n.inputs['Normal'],nor); return n.outputs[0]
def snow_mat(name,const=None):
    """render script"""
    m=Mat(name); M=m.op
    if const: th,press,dirt,melt=const; m.pos=m.n('TexCoord').outputs['Object']
    else:
        ev=m.ramp(M('SUBTRACT',m.att('now','OBJECT'),m.att('when')),0,4); lerp=lambda a,b:M('ADD',M('MULTIPLY',a,M('SUBTRACT',1.,ev)),M('MULTIPLY',b,ev))
        th=lerp(m.att('th'),m.att('th1')); press=lerp(m.att('press'),m.att('press1')); dirt=m.att('dirt'); melt=m.att('melt')
    n3=m.noise(1150,2,.6); n2=m.noise(330,3,.65); n1=m.noise(75,4,.6); n0=m.noise(9,4,.6)
    te=M('ADD',th,M('ADD',M('MULTIPLY',M('SUBTRACT',n2,.5),.0050),M('MULTIPLY',M('SUBTRACT',n1,.5),.0040))); thin=m.ramp(te,.0095,.0022); wet=M('MAXIMUM',M('MULTIPLY',melt,m.ramp(n1,.25,.6,.55,1.)),M('MULTIPLY',thin,.85))
    c=m.mix(m.ramp(n0,.35,.7),(.80,.835,.88),(.875,.895,.92)); c=m.mix(M('MULTIPLY',press,m.ramp(n1,.3,.65,.45,.85)),c,(.50,.55,.61)); c=m.mix(M('MULTIPLY',wet,.80),c,(.20,.215,.23))
    c=m.mix(M('MULTIPLY',dirt,m.ramp(n1,.28,.70,.25,.95),cl=True),c,(.135,.115,.095)); sp=m.ramp(m.noise(520,1,.5),.70,.76); c=m.mix(M('MULTIPLY',sp,M('ADD',M('MULTIPLY',dirt,.9),.06),cl=True),c,(.035,.030,.026)); m.set('Base Color',c)
    ro=M('ADD',M('SUBTRACT',.68,M('MULTIPLY',press,m.ramp(n1,.30,.62,.10,.42))),M('MULTIPLY',wet,-.46)); m.set('Roughness',M('MAXIMUM',ro,.07)); m.set('IOR',1.31)
    m.set('Subsurface Weight',M('SUBTRACT',.92,M('MULTIPLY',M('MAXIMUM',wet,dirt),.62),cl=True)); m.b['Subsurface Radius'].default_value=(.80,.95,1.20); m.b['Subsurface Scale'].default_value=.0055 if not const else .003
    st=M('SUBTRACT',1.,M('MULTIPLY',M('MAXIMUM',M('MULTIPLY',press,.62),wet),.80)); h=M('ADD',M('MULTIPLY',n2,.62),M('ADD',M('MULTIPLY',n3,.30),M('MULTIPLY',n1,.55))); nb=m.bump(h,.0050,st); m.set('Normal',nb)
    v=m.n('TexVoronoi'); m.put(v.inputs['Vector'],m.pos); v.inputs['Scale'].default_value=760; sx=m.n('SeparateColor'); m.put(sx.inputs[0],v.outputs['Color'])
    a=m.n('VectorMath',operation='SUBTRACT'); m.put(a.inputs[0],v.outputs['Color']); a.inputs[1].default_value=(.5,.5,.5); b=m.n('VectorMath',operation='MULTIPLY_ADD'); m.put(b.inputs[0],a.outputs[0]); b.inputs[1].default_value=(1.5,1.5,1.5); m.put(b.inputs[2],nb); e=m.n('VectorMath',operation='NORMALIZE'); m.put(e.inputs[0],b.outputs[0])
    m.set('Coat Weight',M('MULTIPLY',M('GREATER_THAN',sx.outputs[0],.80),M('SUBTRACT',.75,M('MULTIPLY',press,.45)))); m.set('Coat Roughness',.16); m.set('Coat IOR',1.31); m.put(m.b['Coat Normal'],e.outputs[0])
    if not const: m.set('Alpha',m.ramp(te,-.0004,.0046))
    return m.m
def ice_mat(name,col,ro,tr):
    m=Mat(name); m.pos=m.n('TexCoord').outputs['Object']; m.set('Base Color',m.mix(m.ramp(m.noise(260,3),.4,.65),col,tuple(min(1,c*1.35+.05) for c in col))); m.set('Roughness',ro); m.set('IOR',1.31); m.set('Transmission Weight',tr); m.set('Normal',m.bump(m.noise(420,2),.0010)); return m.m
def _img(mat,key):
    m=D.materials.get(mat)
    for n in (m.node_tree.nodes if m else ()):
        if n.type=='TEX_IMAGE' and n.image and key in n.image.name: return n.image
def road_mat():
    m=Mat('snowfield_asphalt'); M=m.op; wet=m.att('wet'); oil=m.att('oil'); im=_img('asphalt_0297','Diffuse')
    if im:
        mp=m.n('Mapping'); m.put(mp.inputs[0],m.pos); mp.inputs['Scale'].default_value=(.40,)*3; mp.inputs['Location'].default_value=(.31,.12,0); tx=m.n('TexImage',image=im); m.put(tx.inputs[0],mp.outputs[0]); hs=m.n('HueSaturation'); m.put(hs.inputs['Color'],tx.outputs[0]); hs.inputs['Saturation'].default_value=.55; hs.inputs['Value'].default_value=.80; c=hs.outputs[0]
    else: c=(.075,.073,.070)
    v=m.n('TexVoronoi',feature='F1'); m.put(v.inputs['Vector'],m.pos); v.inputs['Scale'].default_value=165; sc=m.n('SeparateColor'); m.put(sc.inputs[0],v.outputs['Color']); stone=m.ramp(v.outputs['Distance'],.62,.30); big=m.noise(3.1,5,.62)
    c=m.mix(M('MULTIPLY',stone,m.ramp(sc.outputs[0],.55,1.,0,.55)),c,(.20,.19,.175)); c=m.mix(M('MULTIPLY',M('SUBTRACT',1.,stone),.28),c,(.028,.027,.026)); c=m.mix(m.ramp(big,.35,.68,0,.40),c,(.040,.038,.036))
    we=m.ramp(M('ADD',wet,M('MULTIPLY',M('SUBTRACT',m.noise(55,5,.7),.5),.55)),.32,.62); c=m.mix(M('MULTIPLY',we,.80),c,(.010,.010,.0105)); oe=m.ramp(M('ADD',oil,M('MULTIPLY',M('SUBTRACT',m.noise(24,5,.65),.5),.5)),.25,.75); c=m.mix(M('MULTIPLY',oe,.86),c,(.0075,.0065,.0055)); m.set('Base Color',c)
    r=M('ADD',.80,M('MULTIPLY',M('SUBTRACT',big,.5),.25)); r=M('SUBTRACT',r,M('MULTIPLY',we,m.ramp(m.noise(17,4),.35,.6,.38,.66))); r=M('SUBTRACT',r,M('MULTIPLY',oe,.40)); m.set('Roughness',M('MAXIMUM',r,.10))
    m.set('Normal',m.bump(M('ADD',M('MULTIPLY',stone,M('ADD',.45,M('MULTIPLY',sc.outputs[1],.55))),M('MULTIPLY',m.noise(700,2),.30)),.0015,M('SUBTRACT',.95,M('MULTIPLY',we,.45)))); return m.m
def conc_mat(name='snowfield_concrete',col=(.235,.225,.205)):
    m=Mat(name); M=m.op; a=m.noise(5,6,.65); b=m.noise(260,3,.65); wet=m.att('wet'); c=m.mix(m.ramp(a,.32,.70),col,tuple(k*.62 for k in col)); c=m.mix(m.ramp(b,.60,.70,0,.5),c,(.06,.055,.05)); c=m.mix(M('MULTIPLY',wet,.70),c,(.038,.036,.033)); m.set('Base Color',c)
    m.set('Roughness',M('SUBTRACT',.82,M('MULTIPLY',wet,m.ramp(m.noise(13,4),.35,.62,.34,.62)))); m.set('Normal',m.bump(M('ADD',b,m.noise(38,4)),.0022,.7)); return m.m

def link(o,col='S02_SNOWFIELD'):
    c=D.collections.get(col)
    if not c: c=D.collections.new(col); bpy.context.scene.collection.children.link(c)
    c.objects.link(o); return o
def normals(F,Z):
    gy=np.gradient(Z,F.ys,axis=0); gx=np.gradient(Z,F.xs,axis=1); n=np.stack([-gx,-gy,np.ones_like(Z)],-1); return (n/np.linalg.norm(n,axis=-1,keepdims=True)).astype('f')
def grid(name,F,Z,keep,mat,attrs,free=True,NR=None):
    ny,nx=Z.shape; idx=np.arange(nx*ny).reshape(ny,nx); q=np.stack([idx[:-1,:-1],idx[:-1,1:],idx[1:,1:],idx[1:,:-1]],-1)[keep]; us,inv=np.unique(q,return_inverse=True); q=inv.reshape(-1,4)
    me=D.meshes.new(name); me.vertices.add(len(us)); me.loops.add(q.size); me.polygons.add(len(q)); me.vertices.foreach_set('co',np.stack([F.X.ravel()[us],F.Y.ravel()[us],Z.ravel()[us]],1).astype('f').ravel())
    me.loops.foreach_set('vertex_index',q.ravel().astype('i')); me.polygons.foreach_set('loop_start',np.arange(0,q.size,4,dtype='i')); me.update(calc_edges=True); me.polygons.foreach_set('use_smooth',np.ones(len(q),bool)); me.materials.append(mat)
    for n,a in attrs.items(): me.attributes.new(n,'FLOAT','POINT').data.foreach_set('value',np.broadcast_to(a,Z.shape).ravel()[us].astype('f'))
    nr=(normals(F,Z) if NR is None else NR).reshape(-1,3)[us]
    if free: me.attributes.new('custom_normal','FLOAT_VECTOR','POINT').data.foreach_set('vector',nr.ravel())
    else: me.normals_split_custom_set_from_vertices(nr)
    o=link(D.objects.new(name,me)); o['now']=1e6; print('雪地',name,len(us)); return o,us
_ICO=None
def ico():
    global _ICO
    if _ICO is None:
        import bmesh; b=bmesh.new(); bmesh.ops.create_icosphere(b,subdivisions=3,radius=1); _ICO=([v.co.copy() for v in b.verts],[tuple(v.index for v in f.verts) for f in b.faces]); b.free()
    return _ICO
def lump(name,kind,seed,mat):
    """render script"""
    V,Fc=ico(); r=random.Random(seed);
    if kind=='clod':
        B=[(Vector((r.gauss(0,.42),r.gauss(0,.42),r.gauss(0,.28))),r.uniform(.38,.72)) for _ in range(r.randint(3,6))]; vs=[]
        for v in V:
            h=.25
            for c,rad in B: b=v.dot(c); q=b*b-c.length_squared+rad*rad; h=max(h,b+math.sqrt(q)) if q>0 else h
            h*=1+.20*noise.noise(v*3.1+Vector((seed,0,0)))+.13*noise.noise(v*8+Vector((0,seed,0))); vs.append(v*h)
    else:
        pl=[(Vector((r.gauss(0,1),r.gauss(0,1),r.gauss(0,1))).normalized(),r.uniform(.5,1)) for _ in range(11 if kind=='chip' else 7)]; sc=(1,.72,.30) if kind=='chip' else (1,.9,.8); vs=[]
        for v in V: h=min([d/max(1e-3,v.dot(p)) for p,d in pl if v.dot(p)>.05]+[1.35]); w=v*h*(1+.03*noise.noise(v*6)); vs.append(Vector((w.x*sc[0],w.y*sc[1],w.z*sc[2])))
    me=D.meshes.new(name); me.from_pydata(vs,[],Fc); me.materials.append(mat); me.polygons.foreach_set('use_smooth',[kind=='clod']*len(Fc)); return D.objects.new(name,me)
def scatter(name,P,S,objs,seed=1):
    """render script"""
    n=len(P)
    if not n: return
    R=np.random.default_rng(seed); me=D.meshes.new(name); me.vertices.add(n); me.vertices.foreach_set('co',np.asarray(P,'f').ravel()); o=link(D.objects.new(name,me))
    sc=np.asarray(S)[:,None]*R.uniform(.72,1.28,(n,3)); me.attributes.new('sc','FLOAT_VECTOR','POINT').data.foreach_set('vector',sc.astype('f').ravel()); me.attributes.new('rt','FLOAT_VECTOR','POINT').data.foreach_set('vector',(R.uniform(-1,1,(n,3))*(.7,.7,3.14)).astype('f').ravel()); me.attributes.new('ix','INT','POINT').data.foreach_set('value',R.integers(0,len(objs),n).astype('i'))
    cn='SNOWBITS_'+objs[0].name; c=D.collections.get(cn)
    if not c: c=D.collections.new(cn); [c.objects.link(x) for x in objs]
    g=D.node_groups.new(name,'GeometryNodeTree'); I=g.interface; I.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry'); I.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry'); N=g.nodes.new; L=g.links.new
    a=N('NodeGroupInput'); z=N('NodeGroupOutput'); ip=N('GeometryNodeInstanceOnPoints'); ci=N('GeometryNodeCollectionInfo'); ci.inputs['Collection'].default_value=c; ci.inputs['Separate Children'].default_value=True; ip.inputs['Pick Instance'].default_value=True
    def na(k,t): x=N('GeometryNodeInputNamedAttribute'); x.data_type=t; x.inputs['Name'].default_value=k; return next(s for s in x.outputs if s.enabled and s.name=='Attribute')
    mp=N('GeometryNodeMeshToPoints'); L(a.outputs[0],mp.inputs[0]); L(mp.outputs[0],ip.inputs['Points']); L(ci.outputs[0],ip.inputs['Instance']); L(na('ix','INT'),ip.inputs['Instance Index']); e=N('FunctionNodeEulerToRotation'); L(na('rt','FLOAT_VECTOR'),e.inputs[0]); L(e.outputs[0],ip.inputs['Rotation']); L(na('sc','FLOAT_VECTOR'),ip.inputs['Scale']); L(ip.outputs[0],z.inputs[0])
    o.modifiers.new('撒','NODES').node_group=g; return o
def leaf(name,seed,mat,size=.09):
    """render script"""
    r=random.Random(seed); na,nr=60,9; vs=[(0,0,0)]; uv=[(0,0)]; ph=r.uniform(0,6); cu=r.uniform(.25,.6)
    for j in range(1,nr+1):
        for i in range(na):
            a=2*math.pi*i/na; lobe=max(math.exp(-((math.remainder(a-c,2*math.pi))/w)**2)*l for c,w,l in((0,.30,1.),(.95,.28,.86),(-.95,.28,.86),(1.95,.30,.58),(-1.95,.30,.58))); R=(.30+.70*lobe)*(1+.05*math.sin(a*23)+.03*math.sin(a*41))*(1-.55*math.exp(-((math.remainder(a-math.pi,2*math.pi))/.28)**2)); q=j/nr; x,y=q*R*math.cos(a),q*R*math.sin(a)
            z=cu*(.45*q*q*math.sin(a*2+ph)+.35*q**3)+.05*math.sin(x*9+ph)*math.cos(y*8)-.05*math.exp(-(math.remainder(a*2.5,math.pi)/.25)**2)*q; vs.append((x*size,y*size,z*size)); uv.append((a,q))
    fs=[(0,1+i,1+(i+1)%na) for i in range(na)]+[(1+(j-1)*na+i,1+j*na+i,1+j*na+(i+1)%na,1+(j-1)*na+(i+1)%na) for j in range(1,nr) for i in range(na)]
    me=D.meshes.new(name); me.from_pydata(vs,[],fs); me.polygons.foreach_set('use_smooth',[True]*len(fs)); me.materials.append(mat)
    for k,i in(('la',0),('lq',1)): me.attributes.new(k,'FLOAT','POINT').data.foreach_set('value',[u[i] for u in uv])
    o=link(D.objects.new(name,me)); st=D.meshes.new(name+'_stem'); n=9; V=[];Fq=[]
    for i in range(n):
        t=i/(n-1)
        for k in range(5): b=2*math.pi*k/5; V.append((-t*size*.62,size*.10*t*t*math.sin(ph)+.0011*math.cos(b),size*.10*math.sin(t*2)+.0011*math.sin(b)))
    for i in range(n-1): Fq+=[(i*5+k,i*5+(k+1)%5,i*5+5+(k+1)%5,i*5+5+k) for k in range(5)]
    st.from_pydata(V,[],Fq); st.materials.append(mat); s=link(D.objects.new(name+'_stem',st)); s.parent=o; return o
def leaf_mat():
    m=Mat('snowfield_leaf'); M=m.op; m.pos=m.n('TexCoord').outputs['Object']; a=m.att('la'); vein=m.ramp(M('ABSOLUTE',M('SINE',M('MULTIPLY',a,3.3))),.0,.13,1.,0.); c=m.mix(m.ramp(m.noise(45,5,.7),.35,.68),(.115,.055,.022),(.035,.017,.009)); c=m.mix(M('MULTIPLY',vein,.55),c,(.20,.12,.055)); m.set('Base Color',c); m.set('Roughness',m.ramp(m.noise(70,3),.3,.7,.20,.55)); m.set('Normal',m.bump(M('ADD',vein,m.noise(160,4)),.0012,.8)); return m.m
def seg_hide(o,f):
    for k,h in((0,True),(f,False)): o.hide_render=h; o.keyframe_insert('hide_render',frame=k)

class Snowfield: pass
def build(fine=.0035,crumbs=1.0,pole=True,leaves=True,melt=1.0,hearse=False,clear=True,seed=209):
    SF=Snowfield(); SF.EDGE,SF.PIT,SF.POLE,SF.STEPS,SF.UP=EDGE,PIT,POLE,STEPS,UP; rng=np.random.default_rng(seed); bpy.context.view_layer.update(); f=fine
    if not hearse and 'HEARSE' in D.collections: D.collections['HEARSE'].hide_render=True
    can=D.objects.get('metal_trash_can.001')
    if clear and can and can.location.x>-3.2 and -2.6<can.location.y<4.5:
        cap=D.objects.get('snowcap_cans'); mw=can.matrix_world.copy()
        if cap and not cap.parent: w=cap.matrix_world.copy(); cap.parent=can; cap.matrix_parent_inverse=mw.inverted(); cap.matrix_basis=w
        can.location=(-4.35,-3.15,can.location.z)
    elif can and can.location.y<-5 and D.objects.get('snowcap_cans') and not D.objects['snowcap_cans'].parent: D.objects['snowcap_cans'].hide_render=True

    old={}
    for n in('walk','road'):
        o=D.objects.get(n)
        if not o: continue
        me=o.data; co=np.empty(len(me.vertices)*3,'f'); me.vertices.foreach_get('co',co); old[n]=(o,co.reshape(-1,3))
    def oldz(n,X,Y,dflt):
        """render script"""
        if n not in old: return np.full(X.shape,dflt)
        co=old[n][1]; h=.03; x0,y0=co[:,0].min(),-6.; nx,ny=int(14/h),int(18/h); g=np.full((nx,ny),np.nan); i=np.round((co[:,0]-x0)/h).astype(int); j=np.round((co[:,1]-y0)/h).astype(int); ok=(i>=0)&(i<nx)&(j>=0)&(j<ny); g[i[ok],j[ok]]=co[ok,2]
        for _ in range(3): b=np.nanmean(np.stack([np.roll(g,s,a) for a in(0,1) for s in(1,-1)]),0) if np.isnan(g).any() else g; g=np.where(np.isnan(g),b,g)
        g=np.where(np.isnan(g),dflt,g); u=np.clip((X-x0)/h,0,nx-2); v=np.clip((Y-y0)/h,0,ny-2); i=u.astype(int); j=v.astype(int); a=u-i; b=v-j; return (g[i,j]*(1-a)+g[i+1,j]*a)*(1-b)+(g[i,j+1]*(1-a)+g[i+1,j+1]*a)*b
    import warnings; warnings.simplefilter('ignore',RuntimeWarning)
    WX,WY=(-5.22,XC),(-4.0,9.3); RX,RY=(XC,2.6),(-4.4,9.2)

    subw=lambda X,Y: ZW+.024*ss(-5.09,-5.04,X)*ss(-3.91,-3.96,X)*ss(-1.94,-1.89,Y)*ss(-.31,-.36,Y)+.0010*fbm(X,Y,7,2,3)-.0045*np.maximum(np.exp(-((np.mod(X+1.50+.76,1.52)-.76)/.0045)**2),np.exp(-((np.mod(Y+.30,1.52)-.76)/.0045)**2))-.018*(1-np.sqrt(np.clip(1-(np.clip(X-(XC-.014),0,.014)/.014)**2,0,1)))
    W=Field(axis((WX[0],-3.6,f*4.5),(-3.6,-2.62,f*2.6),(-2.62,-2.38,f*1.6),(-2.38,XC,f)),axis((WY[0],-2.6,f*3.4),(-2.6,-2.2,f*2),(-2.2,5.05,f*1.08),(5.05,5.4,f*1.6),(5.4,WY[1],f*2)),subw)
    X,Y=W.X,W.Y; b=np.minimum(np.minimum(X-WX[0],Y-WY[0]),WY[1]-Y); bl=1-ss(.04,.45,b)
    T=.0215+.0042*fbm(X,Y,1.2,2,3)+.0021*fbm(X,Y,7,4,3)+.0007*fbm(X,Y,42,6,3)+.00035*fbm(X,Y,120,1,2); jn=lambda w_:np.maximum(np.exp(-((np.mod(X+1.50+.76,1.52)-.76)/w_)**2),np.exp(-((np.mod(Y+.30,1.52)-.76)/w_)**2)); T=T+.0045*jn(.0045)-.0011*jn(.016)*np.clip(.5+fbm(X,Y,3,1,2),0,1.3)
    r=np.hypot(X-POLE[0],Y-POLE[1]); T=T+.014*np.exp(-(np.maximum(r-.24,0)/.13)**2)*(1+.5*fbm(X,Y,9,1,2)); door=np.exp(-(((X-DOOR[0]-.3)/.75)**2+((Y-DOOR[1])/.60)**2)); T=T*(1-.45*door*(.7+.5*fbm(X,Y,11,3,3)))
    lipx=XC-.004-.007*(1+fbm(X,Y,9,3,3)); T=T*np.sqrt(np.clip((lipx-X)/.017,0,1)); T=np.where(X>lipx,-.004,T)
    T=np.maximum(T,np.where(X>lipx,-.004,.004)); W.T=T; W.C=(.05+.05*np.clip(fbm(X,Y,3,7,3),0,1)+.22*door+.16*np.exp(-((X-XC)/.07)**2)*np.clip(.6+fbm(X,Y,6,2,3),0,1.5)); W.M=.35*door

    disp=_img('asphalt_0297','Displacement'); DZ=None
    if disp:
        w,h=disp.size; px=np.empty(w*h*4,'f'); disp.pixels.foreach_get(px); g=px.reshape(h,w,4)[:,:,0]; k=16; lo=g.reshape(h//k,k,w//k,k).mean((1,3)); lo=np.repeat(np.repeat(lo,k,0),k,1)
        for a in(0,1): c=np.cumsum(np.concatenate([lo,lo.take(range(k),a)],a),a); lo=(c.take(range(k,k+lo.shape[a]),a)-c.take(range(lo.shape[a]),a))/k
        DZ=(g-lo)
    def subr(X,Y,smooth=False):
        z=ZR+.0035*fbm(X,Y,.9,2,2)+.0009*fbm(X,Y,30,3,3)+(.0+.012*np.exp(-((X-XC)/.12)**2))
        if DZ is not None and not smooth: u=((X+.31)*.40%1*DZ.shape[1]).astype(int)%DZ.shape[1]; v=((Y+.12)*.40%1*DZ.shape[0]).astype(int)%DZ.shape[0]; z=z+np.clip(DZ[v,u],-.35,.2)*.010
        return z
    R_=Field(axis((XC,-.80,f),(-.80,-.55,f*1.6),(-.55,.80,f*2.6),(.80,1.42,f*1.6),(1.42,RX[1],f*4)),axis((RY[0],-2.80,f*3),(-2.80,3.95,f*1.08),(3.95,4.4,f*1.7),(4.4,5.8,f*4),(5.8,RY[1],f*6)),subr)
    X,Y=R_.X,R_.Y; d=rect(X,Y); T=.0190+.0030*fbm(X,Y,1.6,3,3)+.0022*fbm(X,Y,8,5,3)+.0007*fbm(X,Y,45,1,3)+.0004*fbm(X,Y,120,2,2)+(subr(X,Y,True)-R_.S)
    T=T+.013*np.exp(-np.maximum(X-XC,0)/.045)*(1+.6*fbm(X,Y,7,2,3)); st=ss(1.35,2.3,X+.25*fbm(X,Y,1.3,1,2)); T=T*(1-.55*st)+.0045*st*np.clip(fbm(X,Y,11,6,3),0,1.5)

    ml=np.clip((fbm(X,Y,1.15,6,2)+.45*fbm(X,Y,5.5,2,2)+.05)*1.6,0,1)*melt; sw=(.004+.050*ml)*(1+.35*fbm(X,Y,13,1,3)); shelf=(.0036+.0022*fbm(X,Y,34,4,3)+.0012*vn(X,Y,120,2))*ss(-.014,.001,d+.006*fbm(X,Y,40,7,2)); wall=ss(0,.0075+.012*ml,d-sw+.0015*fbm(X,Y,110,3,2)+.0055*np.clip(fbm(X,Y,27,5,3,.65),-1,.35)); crust=.0032*np.exp(-((d-sw-.013)/.010)**2)*np.clip(.6+fbm(X,Y,22,1,3),0,2)
    T=np.where(d>-.02,shelf*(1-wall)+(T+crust)*wall,-.004); T=np.where(d<-.012,-.004,T); R_.M=np.clip((1-ss(.0,.045+.05*ml,d-sw))*(.25+.75*ml)+.6*np.exp(-np.maximum(X-XC,0)/.03)*np.clip(.3+fbm(X,Y,5,4,3),0,1),0,1).astype('f')
    q=random.Random(5)
    for _ in range(170):
        x0,x1,y0,y1=EDGE; t=q.random(); e=q.gauss(.034,.012)
        px,py=((x0-e,q.uniform(y0,y1)) if t<.42 else (x1+e,q.uniform(y0,y1)) if t<.84 else (q.uniform(x0,x1),y0-e) if t<.92 else (q.uniform(x0,x1),y1+e)); rr=.0022+.0055*q.random()**2; dp=q.uniform(.25,.8); k=R_.win(px-.03,px+.03,py-.03,py+.03); g=np.hypot(R_.X[k]-px,(R_.Y[k]-py)*q.uniform(.6,1.5))/rr+.55*fbm(R_.X[k],R_.Y[k],130,3,2); T[k]=np.where(T[k]>.004,T[k]*(1-dp*np.exp(-np.maximum(g,0)**1.7)),T[k])

    def trackx(y,x0): s=np.maximum(-y-1.36,0); return x0+.115*s*s
    tw=np.zeros_like(T); wetr=np.zeros_like(T)
    for wx,wy in WHEELS[:2]:
        u=X-trackx(Y,wx); on=(Y<wy+.0); e=(1-ss(.098,.108,np.abs(u)+.003*fbm(X,Y,30,2,2)))*on; ar=Y+.35*np.abs(u); tread=np.maximum.reduce([np.exp(-((np.abs(u)-g)/.0052)**2) for g in(.018,.060)]+[.7*ss(.55,.95,np.sin((ar)*2*np.pi/.031))*(np.abs(u)>.066)]); s=(d>-.012)*e; T=np.where(s>0,T*(1-s)+s*np.minimum(T,.0032+.0065*tread+.0014*fbm(X,Y,55,3,2)),T)+(d>.01)*on*.0075*np.exp(-((np.abs(u)-.119)/.010)**2)*np.clip(.5+1.1*fbm(X,Y,26,5,3),0,2); tw=np.maximum(tw,s)

    for i,(wx,wy) in enumerate(WHEELS):
        u,v=X-wx,Y-wy; cx,cy=np.abs(u)-.112,np.abs(v)-.105; dd=np.hypot(np.maximum(cx,0),np.maximum(cy,0))+np.minimum(np.maximum(cx,cy),0); a=fbm(X,Y,9,i,3); dq=dd+.010*np.clip(fbm(X,Y,13,i+1,3),-.1,1); pile=ss(-.001,.006,dq)*np.exp(-(np.maximum(dq-.010,0)/(.040+.022*np.clip(a,-1,1)))**1.5)*np.clip(.16+1.5*fbm(X,Y,5,i+2,2)+.55*ss(.06,.12,np.abs(v))+.35*np.clip(fbm(X,Y,31,i,2),0,1),0,1.5); z=.019*pile+.0075*fbm(X,Y,38,4,3)*np.minimum(pile,1)-.0045; run=(np.abs(u)<.10)*(v<-.10)*(1-ss(.0,.012,.10-np.abs(u)*0))
        z=np.where((np.abs(u)<.108)&(v<-.095),np.minimum(z,.0030+.003*np.sin(v*2*np.pi/.031)*(np.abs(u)>.06)),z); T=np.where(d<-.012,np.maximum(T,z),np.maximum(T,z*(d<.0))); R_.C=np.maximum(R_.C,(.72*np.clip(pile*1.4,0,1)).astype('f')); R_.M=np.maximum(R_.M,(.75*np.clip(pile*1.5,0,1)).astype('f')); wetr=np.maximum(wetr,np.exp(-np.maximum(dd,0)/.045)*ss(-.004,.004,dd)*(.9+.5*a)); wetr=np.maximum(wetr,.72*(np.abs(X-trackx(Y,wx))<.10)*(v<0)*np.exp(v/.75)*(.45+.55*(np.sin((v+.35*np.abs(u))*2*np.pi/.031)>-.2))*(np.abs(np.abs(u)-.040)>.006))
    R_.T=T.astype('f'); R_.P=(.75*tw).astype('f'); R_.C=np.clip(np.maximum(R_.C,.05+.42*np.exp(-np.maximum(d,0)/.045)*(d>-.02)*(.35+.65*ml)+.42*np.exp(-np.maximum(X-XC,0)/.06)*np.clip(.5+fbm(X,Y,5,3,3),0,1.4)+.40*st+.30*tw+.06*np.clip(fbm(X,Y,3.3,7,3),0,1)),0,1).astype('f')
    R_.W=(1.3*np.exp(-np.abs(d-.006)/.014)+.5*np.exp(-np.maximum(X-XC,0)/.03)+.12*((d<0)&(d>-.22))*np.exp(d/.05)).astype('f'); W.W=(.5*np.exp(-((r-.27)/.05)**2)).astype('f')

    PR,ST=crowd(); SF.PRINTS,SF.STAND=PR,ST
    for p in PR:
        for F in(W,R_): stamp(F,**p) if (p['x']<XC+.17 if F is W else p['x']>XC-.17) else None
    lx=XC-.004
    for p in PR:
        if abs(p['x']-XC)<.24 and p['side']>0:
            k=W.win(XC-.05,XC,p['y']-.12,p['y']+.12); n=fbm(W.X[k],W.Y[k],24,3,3); a=(1-ss(.05,.075,np.abs(W.Y[k]-p['y'])+.022*n))*ss(-.040,-.024,W.X[k]-XC+.010*n); W.T[k]=W.T[k]*(1-a)-.003*a; W.W[k]+=a.astype('f')
            k=R_.win(XC,XC+.10,p['y']-.16,p['y']+.16); g=np.exp(-((R_.Y[k]-p['y'])/.085)**2-((R_.X[k]-XC)/.045)**2)*np.clip(.55+.8*fbm(R_.X[k],R_.Y[k],20,4,3),0,1.4); R_.T[k]+=.010*g; R_.W[k]+=2*g.astype('f')
    pit(W)
    q=random.Random(12); salt=[]
    for F,n,xr,yr in((W,260,(-4.6,XC-.03),(-1.5,4.2)),(R_,120,(XC+.03,-.93),(-2.3,3.8))):
        for _ in range(int(n*min(1,crumbs))):
            px,py=q.uniform(*xr),q.uniform(*yr); k=F.win(px-.022,px+.022,py-.022,py+.022); g=np.maximum(np.hypot(F.X[k]-px,(F.Y[k]-py)*q.uniform(.7,1.4))/q.uniform(.003,.0065)+.5*fbm(F.X[k],F.Y[k],120,4,2),0)
            if g.size<16: continue
            F.T[k]=np.where(F.T[k]>.002,F.T[k]*(1-q.uniform(.2,.6)*np.exp(-g**1.6)),F.T[k]); F.M[k]=np.maximum(F.M[k],.7*np.exp(-(g/1.4)**2)); salt.append((px,py,float((F.S[k]+np.maximum(F.T[k],0)).ravel()[np.argmin(g)])+.0004))

    oz=oldz('walk',W.X,W.Y,.150)+.003; W.T=(W.T*(1-bl)+(oz-W.S)*bl).astype('f')
    X,Y=R_.X,R_.Y; b=np.minimum(np.minimum(RX[1]-X,Y-RY[0]),RY[1]-Y); br=1-ss(.03,.42,b); oz=oldz('road',X,Y,-.005)+.003; R_.T=(R_.T*(1-br)+np.maximum(oz-R_.S,.001)*br).astype('f')
    for n,(x0,x1),(y0,y1) in(('walk',WX,WY),('road',RX,RY)):
        if n in old:
            o,co=old[n]; m=((co[:,0]>x0+.05)|(n=='road'))&(co[:,1]>y0+.05)&(co[:,1]<y1-.05)&((co[:,0]<x1-.05)|(n=='walk'))|(n=='road')&(co[:,0]<XC+.06)&(co[:,1]>y0+.05)&(co[:,1]<y1-.05); co[m,2]=np.minimum(co[m,2],-.12); me=o.data
            me.vertices.foreach_set('co',co.ravel()); me.update()
    for n,box in(('slush_w',(-1.36,RX[1]-.1,RY[0]+.1,RY[1]-.1)),('curb',(-1.53,-1.32,-4.02,8.59))):
        o=D.objects.get(n)
        if o:
            for v in o.data.vertices:
                c=v.co
                if box[0]<c.x<box[1] and box[2]<c.y<box[3] and c.z<.25: c.z-=.25 if n=='slush_w' else .02; c.x-=0 if n=='slush_w' else .008
    SF.W,SF.R=W,R_
    def height(x,y):
        F=W if x<XC else R_; i=np.clip(np.searchsorted(F.xs,x),0,len(F.xs)-1); j=np.clip(np.searchsorted(F.ys,y),0,len(F.ys)-1); return float(F.S[j,i]+max(0,F.T[j,i]))
    SF.height=height

    SF.mat=snow_mat('snowfield_snow'); crumbm=snow_mat('snowfield_crumb',(.02,.05,.03,.04)); slushm=snow_mat('snowfield_slushcrumb',(.008,.3,.22,.55)); SF.crumbm=crumbm
    at=lambda F:dict(th=F.T,press=F.P,dirt=F.C,melt=F.M,when=9e6,th1=F.T,press1=F.P)
    ev=[('s',i,(x,y,a,sd)) for i,(x,y,a,sd) in enumerate(STEPS)]+[('k',8,None),('u',9,UP[0]),('u',10,UP[1])]; SF._ev=ev
    def box(e):
        if e[0]=='k': return (PIT[0]-.50,PIT[0]+.22,PIT[1]-.56,PIT[1]+.22)
        x,y=e[2][:2]; return (x-.235,x+.235,y-.235,y+.235)
    G=[]
    for e in ev:
        b=box(e); g=[e]
        for h in [h for h in G if h[0][0]<b[1]+.02 and h[0][1]>b[0]-.02 and h[0][2]<b[3]+.02 and h[0][3]>b[2]-.02]: G.remove(h); b=(min(b[0],h[0][0]),max(b[1],h[0][1]),min(b[2],h[0][2]),max(b[3],h[0][3])); g=h[1]+g
        G.append((b,g))
    keepW=np.maximum.reduce([W.T[:-1,:-1],W.T[:-1,1:],W.T[1:,1:],W.T[1:,:-1]])>-.0009; Z=W.S+W.T; NR=normals(W,Z); SF.patches=[]
    for b,g in G:
        k=W.win(*b); kc=(slice(k[0].start,k[0].stop-1),slice(k[1].start,k[1].stop-1)); m=np.zeros_like(keepW); m[kc]=True; o,us=grid(f'snowfield_step{len(SF.patches)}',W,Z,m&keepW,SF.mat,at(W),free=False,NR=NR); keepW&=~m; SF.patches.append((o,us,k,sorted(g,key=lambda e:e[1])))
    grid('snowfield_walk',W,Z,keepW,SF.mat,at(W),NR=NR)
    T=R_.T; keep=np.maximum.reduce([T[:-1,:-1],T[:-1,1:],T[1:,1:],T[1:,:-1]])>-.0009; grid('snowfield_road',R_,R_.S+T,keep,SF.mat,at(R_))

    G2=Field(W.xs[::3] if W.xs[::3][-1]==W.xs[-1] else np.append(W.xs[::3],W.xs[-1]),W.ys[::3],subw); grid('snowfield_concrete',G2,G2.S,np.ones((len(G2.ys)-1,len(G2.xs)-1),bool),conc_mat(),dict(wet=.55+.45*np.clip(.6+fbm(G2.X,G2.Y,2,3,3),0,1)))
    X,Y=R_.X,R_.Y; wk=.030+.045*np.clip(.5+fbm(X,Y,2.4,5,3),0,1.6); wet=np.maximum(ss(-wk*1.5,-wk*.35,d+.010*fbm(X,Y,19,2,4)),wetr); oil=np.zeros_like(d); q=random.Random(3)
    for ox,oy,rr,a in((.06,-1.55,.105,1.),(.15,-1.40,.060,.8),(-.03,-1.78,.045,.9),(.02,-.35,.05,.55),(.10,.75,.035,.6),(-.28,-1.30,.030,.7),(.04,2.55,.05,.35)): oil=np.maximum(oil,a*(1-ss(.35,1.15,np.hypot(X-ox,(Y-oy)*.86)/rr+.42*fbm(X,Y,17,int(rr*900),3))))
    for _ in range(55): ox,oy,rr=q.gauss(.05,.16),q.gauss(-1.45,.35),q.uniform(.003,.011); k=R_.win(ox-.02,ox+.02,oy-.02,oy+.02); oil[k]=np.maximum(oil[k],.85*(1-ss(.7,1.2,np.hypot(X[k]-ox,Y[k]-oy)/rr)))
    grid('snowfield_asphalt',R_,R_.S-.0002,np.ones((len(R_.ys)-1,len(R_.xs)-1),bool),road_mat(),dict(wet=wet,oil=oil))
    curb(conc_mat('snowfield_curb',(.30,.29,.265)))

    clod=[lump(f'snowbit_clod{i}','clod',i+1,crumbm) for i in range(9)]; sl=[lump(f'snowbit_slush{i}','clod',i+31,slushm) for i in range(5)]; chip=[lump(f'snowbit_chip{i}','chip',i+61,ice_mat(f'snowfield_ice{i}',(.42,.46,.50),.12+.05*i,.55)) for i in range(5)]; gr=Mat('snowfield_grit'); gr.set('Base Color',(.045,.038,.032)); gr.set('Roughness',.55); grit=[lump(f'snowbit_grit{i}','salt',i+90,gr.m) for i in range(4)]; sa=[lump(f'snowbit_salt{i}','salt',i+120,ice_mat(f'snowfield_salt{i}',(.70,.72,.74),.22,.45)) for i in range(3)]
    def pick(F,w,n):
        a=np.outer(np.gradient(F.ys),np.gradient(F.xs)); p=(np.maximum(w,0)*a).ravel().astype('f8'); i=rng.choice(p.size,int(n*crumbs),p=p/p.sum()); j=rng.uniform(-.5,.5,(len(i),2))*np.stack([np.gradient(F.xs)[i%len(F.xs)],np.gradient(F.ys)[i//len(F.xs)]],1); return np.stack([F.X.ravel()[i]+j[:,0],F.Y.ravel()[i]+j[:,1],(F.S+np.maximum(F.T,0)).ravel()[i]],1),i
    def sz(n,a,b,p): return a+(b-a)*rng.random(n)**p
    for nm,F,n1,n2 in(('w',W,15000,2600),('r',R_,15000,5200)):
        w=F.W.copy(); mm=F.M*(F.T>0); e=np.exp(-np.abs(rect(F.X,F.Y)-.015)/.03) if F is R_ else np.exp(-((F.X-XC)/.05)**2)
        P,i=pick(F,w+.0015,n1); s=sz(len(P),.0007,.0068,5); P[:,2]+=s*.25; scatter('snowfield_crumbs_'+nm,P,s,clod,1)
        P,i=pick(F,(mm+.02)*(w*.4+e),n2); s=sz(len(P),.0008,.0062,3.5); P[:,2]+=s*.15; scatter('snowfield_slush_'+nm,P,s,sl,2)
        P,i=pick(F,(mm+.05)*e,n2*.42); s=sz(len(P),.0012,.0085,3.0); P[:,2]+=s*.22; scatter('snowfield_chips_'+nm,P,s,chip,3)
        P,i=pick(F,.004+F.C**1.5*(.5+e),n1*.28); s=sz(len(P),.0003,.0013,3.5); P[:,2]+=s*.3; scatter('snowfield_grit_'+nm,P,s,grit,4)
    if salt: scatter('snowfield_salt',np.array(salt),sz(len(salt),.0012,.0030,1.5),sa,5)
    if leaves:
        lm=leaf_mat(); q=random.Random(8)
        for i,(x,y,s) in enumerate(((-1.262,.29,.062),(-1.07,2.17,.050),(-1.285,-1.52,.070),(-1.62,1.52,.058),(-2.15,2.75,.066),(-.70,2.30,.055),(-1.29,2.83,.048),(-2.05,5.42,.060),(-1.90,-.35,.055),(1.12,-.10,.06),(-1.24,-.42,.044),(-3.1,1.25,.07))): o=leaf(f'snowfield_leaf{i}',i,lm,s); o.location=(x,y,height(x,y)+.0035); o.rotation_euler=(q.gauss(0,.16),q.gauss(0,.16),q.uniform(0,6.3))
        bm_=Mat('snowfield_butt'); bm_.pos=bm_.n('TexCoord').outputs['Object']; sx=bm_.n('SeparateXYZ'); bm_.put(sx.inputs[0],bm_.pos); bm_.set('Base Color',bm_.mix(bm_.op('GREATER_THAN',sx.outputs[0],-.002),(.38,.19,.07),(.50,.48,.43))); bm_.set('Roughness',.7); bm_.set('Normal',bm_.bump(bm_.noise(500,3),.0008))
        for x,y,a in((-1.03,.33,.7),(-1.22,1.36,2.2),(-.90,-.92,1.1)):
            vs=[((i/12-.5)*.024,.0036*math.cos(2*math.pi*k/14)*(1+.10*math.sin(i*1.9+k)),.0029*math.sin(2*math.pi*k/14)*(1+.12*math.sin(i*1.3))) for i in range(13) for k in range(14)]; me=D.meshes.new('snowfield_butt'); me.from_pydata(vs,[],[(i*14+k,i*14+(k+1)%14,i*14+14+(k+1)%14,i*14+14+k) for i in range(12) for k in range(14)]+[tuple(range(13,-1,-1)),tuple(range(168,182))]); me.materials.append(bm_.m); me.polygons.foreach_set('use_smooth',[True]*168+[False]*2); o=link(D.objects.new('snowfield_butt',me)); o.location=(x,y,height(x,y)+.002); o.rotation_euler=(.4,.06,a)
    if pole: pole_snow(SF)
    SF.walk=lambda frames=None,rise=None,kick=1.0:walk(SF,frames,rise,kick); return SF
def curb(mat):
    """render script"""
    ys=np.arange(-4.4,9.3,.011); P=[(-.185,0)]+[(-.16+.02*i,0) for i in range(8)]+[(-.016+.016*math.sin(a),-.016+.016*math.cos(a)) for a in np.linspace(.2,math.pi/2,6)]+[(0,-.016-.014*i) for i in range(1,12)]; n=len(P); px=np.array([p[0] for p in P]); pz=np.array([p[1] for p in P]); S=np.cumsum(np.hypot(np.diff(px,prepend=px[0]),np.diff(pz,prepend=pz[0]))); Y,U=np.meshgrid(ys,S,indexing='ij'); nose=np.exp(-((U-S[11])/.02)**2)
    chip=np.clip(fbm(Y,U,5,3,4)-.55,0,1)*.030*nose; j=np.exp(-((np.mod(Y+.9,3.05)-1.5)/.005)**2)*.010; dx=.0010*fbm(Y,U,40,5,3)-chip-j; V=np.stack([XC+px[None]+dx*(px>-.02),Y,ZW+.0008*fbm(Y,U,30,2,2)+pz[None]-chip*.8-j*(pz>-.02)-.0012],-1)
    ny=len(ys); i=np.arange(ny*n).reshape(ny,n); q=np.stack([i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]],-1).reshape(-1,4); me=D.meshes.new('snowfield_curb'); me.from_pydata(V.reshape(-1,3).tolist(),[],q.tolist()); me.flip_normals(); me.polygons.foreach_set('use_smooth',[True]*len(q)); me.materials.append(mat); me.attributes.new('wet','FLOAT','POINT').data.foreach_set('value',np.clip(.55+.6*fbm(Y,U,3,2,3)+.3*(pz[None]<-.09),0,1).ravel().astype('f')); return link(D.objects.new('snowfield_curb',me))
def pole_snow(SF):
    """render script"""
    so=D.objects.get('street')
    if not so: return
    me=so.data; near=[p for p in me.polygons if me.materials[p.material_index].name.startswith('castgreen') and abs((so.matrix_world@p.center).x-POLE[0])<.4 and abs((so.matrix_world@p.center).y-POLE[1])<.4]
    if not near: return
    ids=sorted({i for p in near for i in p.vertices}); mp={i:k for k,i in enumerate(ids)}; bv=BVHTree.FromPolygons([so.matrix_world@me.vertices[i].co for i in ids],[tuple(mp[i] for i in p.vertices) for p in near]); zs=np.arange(.165,2.75,.0052); an=np.radians(np.arange(-200,55,1.7)); A,Z=np.meshgrid(an,zs); R=np.full(A.shape,np.nan)
    for j,z in enumerate(zs):
        for i,a in enumerate(an):
            c=Vector((math.cos(a),math.sin(a),0)); h=bv.ray_cast(Vector((*POLE,z))+c*.8,-c)
            if h[0]: R[j,i]=.8-h[3]
    ok=~np.isnan(R); R0=np.where(ok,R,.1); ar=A*.12; n1=fbm(ar,Z,9,1,4); n2=fbm(ar,Z,60,3,3); n3=fbm(ar*3,Z,2.4,5,3); u=(A+math.radians(82))*R0; wind=ss(-.15,.75,np.cos(A+math.radians(70))+.35*n1)
    T=.0125*wind*(1+.30*n1+.16*n2); hw=.105+.030*n3-.035*ss(1.25,1.62,Z); wv=np.abs(u+.022*np.sin(Z*3.1)+.012*fbm(Z*0,Z,5,2,3))-hw; wp=(1-ss(-.004,.004,wv+.006*n2))*ss(.27,.36,Z+.02*n1)*(1-ss(1.56,1.70,Z+.07*n3))
    T=T*(1-wp)+wp*(-.003+.0062*ss(.55,.95,fbm(ar*5,Z*.7,16,4,3)))+.0050*np.exp(-((wv-.008)/.007)**2)*(T>.004)*(Z>.3)*(Z<1.68)*np.clip(.4+n2,0,1.6)+.010*np.exp(-((Z-.27)/.035)**2)*(np.abs(u)<.16)*np.clip(.5+n1,0,1.5)
    T=np.where(ok,T,-.01); V=np.stack([POLE[0]+np.cos(A)*(R0+T),POLE[1]+np.sin(A)*(R0+T),Z+.0*T],-1); k=np.maximum.reduce([T[:-1,:-1],T[:-1,1:],T[1:,1:],T[1:,:-1]])>-.0005; k&=ok[:-1,:-1]&ok[1:,1:]&ok[:-1,1:]&ok[1:,:-1]; ny,nx=T.shape; i=np.arange(nx*ny).reshape(ny,nx); q=np.stack([i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]],-1)[k]; us,inv=np.unique(q,return_inverse=True)
    m=D.meshes.new('snowfield_pole'); m.from_pydata(V.reshape(-1,3)[us].tolist(),[],inv.reshape(-1,4).tolist()); m.materials.append(SF.mat); m.polygons.foreach_set('use_smooth',[True]*len(q)); t=T.ravel()[us]; z=np.zeros_like(t)
    for n,a in(('th',t),('th1',t),('press',.55*wp.ravel()[us]),('press1',.55*wp.ravel()[us]),('dirt',z+.04),('melt',z),('when',z+9e6)): m.attributes.new(n,'FLOAT','POINT').data.foreach_set('value',a.astype('f'))
    o=link(D.objects.new('snowfield_pole',m)); o['now']=1e6; SF.pole=o
def kickup(SF,f,x,y,n,dx,dy,up=.55,sp=.16,z=None,big=.0065,seed=0):
    """render script"""
    r=random.Random(f*13+seed); z=z if z is not None else SF.height(x,y); src=D.collections.get('SNOWBITS_snowbit_clod0'); ms=[o.data for o in src.objects]
    for k in range(n):
        o=link(D.objects.new('snowfield_kick',r.choice(ms))); s=.0014+big*r.random()**2.6; o.scale=(s*r.uniform(.7,1.3),s,s*r.uniform(.7,1.2)); vx,vy,vz=dx+r.gauss(0,sp),dy+r.gauss(0,sp),up*r.uniform(.25,1); x0,y0=x+r.gauss(0,.03),y+r.gauss(0,.03); T=2*vz/9.81; w=[r.uniform(-14,14) for _ in range(3)]
        for t in np.linspace(0,T,max(3,int(T*30)+1)): o.location=(x0+vx*t,y0+vy*t,(z+s*.4)+vz*t-4.905*t*t); o.rotation_euler=[a*t for a in w]; o.keyframe_insert('location',frame=f+t*30); o.keyframe_insert('rotation_euler',frame=f+t*30)
        x1,y1=x0+vx*T,y0+vy*T; o.location=(x1,y1,SF.height(x1,y1)+s*.25); o.keyframe_insert('location',frame=f+T*30+1); seg_hide(o,f)
def walk(SF,frames=None,rise=None,kick=1.0):
    """render script"""
    W=SF.W; n=len(STEPS)
    if frames is not None and len(frames)==2: frames=[round(frames[0]+(frames[1]-frames[0])*i/(n-1)) for i in range(n)]
    if frames is not None and len(frames)!=n: raise ValueError(f'要 {n} 个落脚帧')
    def when(e): return (frames[e[1]] if frames is not None else None) if e[0]=='s' else (rise[e[1]-8] if rise is not None else None)
    for o,us,k,g in SF.patches:
        me=o.data; pos=np.empty(len(us)*3,'f'); me.vertices.foreach_get('co',pos); pos=pos.reshape(-1,3); base=pos.copy(); fr=[(when(e),e) for e in g]; anim=any(f is not None for f,_ in fr); wh=np.full(len(us),9e6,'f'); T_=W.T.copy(); P_=W.P.copy(); C_=W.C.copy(); W_=W.W.copy()
        if anim: o.shape_key_add(name='Basis')
        zz=np.zeros(len(us),'f')
        for f,e in sorted(fr,key=lambda a:(a[0] is not None,a[0] or 0)):
            t0=W.T.copy()
            if e[0]=='k': scuff(W,k); hm=None
            else: x,y,a,sd=e[2]; hm=np.zeros_like(W.T); w=W.win(x-.21,x+.21,y-.21,y+.21); h=stamp(W,x,y,a,sd,'leather',.302,.92 if e[0]=='s' else 1.,0. if e[0]=='s' else .02,sl=w,parts=True); hm[w]=h
            m=np.zeros_like(W.T); xs,ys=W.xs[k[1]],W.ys[k[0]]; fx=np.minimum(xs-xs[0],xs[-1]-xs); fy=np.minimum(ys-ys[0],ys[-1]-ys); m[k]=ss(.0,.022,np.minimum(fx[None],fy[:,None])); W.T[:]=t0+(W.T-t0)*m; dz=(W.T-t0).ravel()[us]
            if f is None: base[:,2]+=dz; continue
            H=hm.ravel()[us] if hm is not None else None; parts=[('all',np.ones_like(dz),((f-1,0),(f+3,.35),(f+8,.55),(f+13,.94),(f+18,1)),0)] if hm is None else [('heel',H,((f-1,0),(f+1,.62),(f+3,1.04),(f+6,1)),0),('fore',1-H,((f+1,0),(f+3,.35),(f+6,.95),(f+9,1.03),(f+13,1)),3)]
            for nm,mk,ks,dl in parts:
                s=o.shape_key_add(name=f'{e[0]}{e[1]}_{nm}'); s.slider_max=1.5; s.value=0; zz_=base.copy(); zz_[:,2]+=dz*mk
                s.data.foreach_set('co',zz_.ravel())
                for ff,v in ks: s.value=v; s.keyframe_insert('value',frame=ff)
                c=(np.abs(dz)>.0006)&(mk>.5)&(wh>8e6); wh[c]=f+dl
        th1,p1=W.T.ravel()[us],W.P.ravel()[us]
        if anim:
            static=wh>8e6; wh[static]=9e6; me.shape_keys.key_blocks['Basis'].data.foreach_set('co',base.ravel()); o['now']=0.; o.keyframe_insert('["now"]',frame=0); o['now']=2000.; o.keyframe_insert('["now"]',frame=2000)
            for ly in o.animation_data.action.layers:
                for st in ly.strips:
                    for bg in st.channelbags:
                        for fc in bg.fcurves:
                            for kp in fc.keyframe_points: kp.interpolation='LINEAR'
        me.vertices.foreach_set('co',base.ravel()); me.update()
        if not anim: me.normals_split_custom_set_from_vertices(normals(W,W.S+W.T).reshape(-1,3)[us])
        st=(base[:,2]-W.S.ravel()[us])
        for nm,a in(('th1',th1),('press1',p1),('when',wh),('th',st if anim else th1),('press',P_.ravel()[us] if anim else p1)): me.attributes[nm].data.foreach_set('value',np.asarray(a,'f').ravel())

        rg=np.random.default_rng(7+g[0][1]); clod=list(D.collections['SNOWBITS_snowbit_clod0'].objects)
        for f,e in fr:
            wd=np.zeros_like(W.W)
            if e[0]=='k': wd[k]=np.exp(-((np.hypot(W.X[k]-PIT[0]+.12,W.Y[k]-PIT[1]+.22)-.22)/.12)**2); cnt=420
            else: x,y=e[2][:2]; wd[k]=np.exp(-(np.hypot(W.X[k]-x,W.Y[k]-y)/.12)**4)*np.clip(W.W[k]-W_[k],0,3); cnt=130
            p=(wd*np.outer(np.gradient(W.ys),np.gradient(W.xs))).ravel().astype('f8')
            if p.sum()<=0: continue
            i=rg.choice(p.size,int(cnt*kick),p=p/p.sum()); s=.0007+.0058*rg.random(len(i))**(4 if e[0]!='k' else 2.6); P=np.stack([W.X.ravel()[i]+rg.uniform(-.002,.002,len(i)),W.Y.ravel()[i]+rg.uniform(-.002,.002,len(i)),(W.S+np.maximum(W.T,0)).ravel()[i]+s*.25],1); c=scatter(f'snowfield_newcrumbs_{e[0]}{e[1]}',P,s,clod,e[1])
            if f is not None: seg_hide(c,f+(3 if e[0]!='k' else 9))
            if f is not None and kick:
                if e[0]=='k':
                    for q_,df in((9,2),(8,7),(9,12)): kickup(SF,f+df,PIT[0]-.20,PIT[1]-.12,int(q_*kick),-.10,-.25,.75,.17,z=ZW+.10,big=.009,seed=df)
                else: a=e[2][2]; c_,s_=math.cos(a),math.sin(a); kickup(SF,f+1,x-.13*c_,y-.13*s_,int(4*kick),-.10*c_,-.10*s_,.50); kickup(SF,f+5,x+.13*c_,y+.13*s_,int(5*kick),.22*c_,.22*s_,.60,seed=1)
    return SF
