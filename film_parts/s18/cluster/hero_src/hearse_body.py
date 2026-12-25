"""render script"""
import bpy,math,os,sys
import numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import hearse_spec as SP,hearse_surface as S
from hearse_kit import *
from mathutils import Vector,Matrix
UNI=Cyl(.45,.95,lambda s:-22*S.pos(-2.2-s,2)+0*s)
UNI.squeeze(lambda q:1-.60*S.ss((q+2.52)/.2)+.35*S.ss((q-.25)/.35))
FEN=Cyl(.62,.70,lambda s:9*S.pos(s-2.15,2))
HX,HTILT=.945,.08
YF,YM,YR=S.YD;HANDLE=((YM+.15,.93),(YR+.15,.93))
OPEN={'DOOR_FL':-68,'DOOR_FR':68,'DOOR_RL':-70,'DOOR_RR':70,'DOOR_REAR':-105}

def empty(col,n,parent,loc=(0,0,0),R=None,size=.12):
    o=bpy.data.objects.get(n)
    if o:return o
    o=bpy.data.objects.new(n,None);o.empty_display_size=size;col.objects.link(o);M=Matrix.Translation(loc)
    if R is not None:M=M@R
    if parent:p=bpy.data.objects[parent];bpy.context.view_layer.update();o.parent=p;o.matrix_basis=p.matrix_world.inverted()@M
    else:o.matrix_basis=M
    bpy.context.view_layer.update();return o
def hinge_R(sx):
    z=Vector((-HTILT*sx,0,1)).normalized();y=Vector((0,1,0));x=y.cross(z).normalized();return Matrix((x,y,z)).transposed().to_4x4()
def rig(col):
    """render script"""
    r=empty(col,SP.ROOT,None,size=.4);empty(col,SP.BODY,SP.ROOT,(0,SP.AXR,.5),size=.3)
    for p in SP.LIGHT_PROPS:
        if p not in r:r[p]=0.;r.id_properties_ui(p).update(min=0.,max=1.,soft_min=0.,soft_max=1.)
    for sd,sx in(('L',-1),('R',1)):
        for k,y in(('F',YF-.072),('R',YM-.072)):
            h=empty(col,f'HINGE_{k}{sd}',SP.BODY,(HX*sx,y,.65),hinge_R(sx),.05);empty(col,f'DOOR_{k}{sd}',h.name,(HX*sx,y,.65),hinge_R(sx))
        empty(col,f'STEER_F{sd}',SP.ROOT,(sx*SP.TRACK/2,SP.AXF,SP.TYRE_R));empty(col,f'WHEEL_F{sd}',f'STEER_F{sd}',(sx*SP.TRACK/2,SP.AXF,SP.TYRE_R));empty(col,f'WHEEL_R{sd}',SP.ROOT,(sx*SP.TRACK/2,SP.AXR,SP.TYRE_R))
    empty(col,'DOOR_REAR',SP.BODY,(*SP.REAR_DOOR['hinge'],1.1))
    for k in 'LR':
        P,N,X=wiper_frame(k);z=Vector(N);x=(Vector(X)-z*Vector(X).dot(z)).normalized();y=z.cross(x);empty(col,'WIPERBASE_'+k,SP.BODY,P,Matrix((x,y,z)).transposed().to_4x4(),.04);empty(col,'WIPER_'+k,'WIPERBASE_'+k,P,Matrix((x,y,z)).transposed().to_4x4(),.08)

def ang(sz):return math.asin((sz-S.TYRE_R)/S.ARCH_R)
def arch(yc,z0,z1,n=160):
    """render script"""
    a=np.linspace(ang(z0),math.pi-ang(z1),n);y=yc+S.ARCH_R*np.cos(a);z=S.TYRE_R+S.ARCH_R*np.sin(a);x,_=S.side(y,z);return np.stack([x,y,z],-1)
def side3(yz):return S.lift('x',yz)[0]
def plin(pj,a,b,n=30):
    q=pj.to2(np.stack([a,b]));t=np.linspace(0,1,n)[:,None];return pj.lift(q[0]*(1-t)+q[1]*t)[0]
_c={}
def key():
    """render script"""
    if _c:return _c
    c=_c;D=S.resample(S.EDGES['door_f'][1],1600);R=S.resample(S.EDGES['door_r'][1],1600)

    on=np.abs(D[:,0]-YF)<1e-4;zK=D[on,1].min();up=D[(D[:,1]>zK)&(D[:,0]>YM+.05)];up=up[np.argsort(-(up[:,0]-.5*up[:,1]))]
    q=np.vstack([np.stack([np.full(60,YF-.0001),np.linspace(zK,D[on,1].max(),60)],1),up[up[:,1]>D[on,1].max()+.002]]);i=np.argmax(q[:,1]>1.078);c['front']=side3(q[:i+1]);c['J']=c['front'][-1];up=q[i:];c['K']=side3(A(YF-.0001,.365)[None])[0]
    dn=D[(D[:,1]<zK)&(D[:,0]>YM+.05)];dn=dn[dn[:,0]<YF-.036];dn=dn[np.argsort(dn[:,0])]
    r=R[R[:,0]<YM-.05];ang_=np.arctan2(r[:,1]-1.0,r[:,0]-YM+.05);ang_=np.where(ang_<0,ang_+2*math.pi,ang_);r=r[np.argsort(ang_)]
    c['open']=side3(np.vstack([up,r,dn,[(YF-.0001),.365]]))
    w=np.linspace(0,1,40);ws=np.vstack([np.stack([.625*w,S.WS_T(w)],1),np.stack([np.linspace(.625,.782,60)[1:],np.linspace(S.WS_T(1.),S.WS_B(1.),60)[1:]],1)]);c['ws']=S.lift('z',ws)[0];c['W']=c['ws'][-1]
    c['seamA']=plin(UNI,c['W'],c['J'])
    h=np.linspace(0,1,60);c['hoodside']=S.lift('z',np.stack([np.linspace(.800,.655,80),np.linspace(S.HOOD_R(1.),S.HOOD_F(1.),80)],1))[0]
    return c
def shell(col,lod):
    c=key();g=.13 if lod else .019;st=.115 if lod else .0160
    zb=.300;zr=.628;yA=SP.AXR+S.ARCH_R*math.cos(ang(zb));ar=arch(SP.AXR,zb,zr)
    K2=side3(A((YF-.0001),zb)[None])[0];sill=side3(np.stack([np.linspace((YF-.0001),yA,200),np.full(200,zb)],1))

    D=S.outline('rear_door',1600);D=D[D[:,0]>=0];D=D[D[:,1]>.9*zr];rd=D[(D[:,1]>=zr)];rd=rd[np.argsort(np.arctan2(rd[:,1]-1.1,rd[:,0]))]
    rd=rd[rd[:,0]>=0];d0=S.lift('y-',rd[:1])[0][0]
    y0=ar[-1,1];s1=side3(np.stack([np.linspace(y0,-2.30,60),np.full(60,zr)],1));o=A(.35,-2.30,zr);a1=math.atan2(d0[1]-o[1],d0[0]-o[0]);an=np.linspace(0,a1,160)[1:];d=np.stack([np.cos(an),np.sin(an),0*an],1);s2=S.ray(o+d*1.2,-d,1.2,60)[0]
    drear=S.lift('y-',rd)[0];drear[-1,0]=0
    t0=drear[-1];an=np.linspace(0,math.pi/2,70);o=A(0,-2.55,t0[2]);

    d=np.stack([0*an,-np.cos(an),np.sin(an)],1);back=S.ray(o+d*.9,-d,.9,60)[0];y=np.linspace(-2.55,S.WS_T(0.),300)[1:];z,_=S.top(0*y,y);roof=np.stack([0*y,y,z],1);mid=np.vstack([back,roof]);mid[:,0]=0
    j=lambda a,b:np.vstack([a,b])
    segs=[(c['ws'],'win'),(c['seamA'],'hem'),(c['open'],'jamb'),(np.stack([c['K'],K2]),'hem'),(sill,'sill'),(ar,'arch'),(j(s1,s2[:-1]),'cut'),(np.vstack([d0,drear]),'jamb_r'),(mid,None)]

    for a,b in zip(range(len(segs)),list(range(1,len(segs)))+[0]):
        P,q=segs[a][0],segs[b][0][0]
        if np.linalg.norm(P[-1]-q)>1e-6:segs[a]=(np.vstack([P,q]),segs[a][1])
    segs=[(P[np.r_[True,np.linalg.norm(np.diff(P,axis=0),axis=1)>1e-7]],k) for P,k in segs]
    lamp=S.edge('tail_lamp',400)[0];win=S.edge('win_side',600)[0]
    m=skin(UNI,segs,[(win,'win'),(lamp,'lamp')],g=g,step=st,gap=.0026,depth=None if lod else (lambda P,d:.030-.019*S.ss((P[:,1]-.30)/.35)*S.ss((P[:,2]-1.05)/.06)),lk=1)

    for q in range(len(m.V)):
        k=np.abs(m.V[q][:,0])<2e-4;m.V[q][k,0]=0;m.N[q][k,0]=0
    return m.obj('BODY_shell',col,['H_paint','H_plastic'],SP.BODY,both=True)
def fender(col,lod):
    c=key();g=.13 if lod else .017;st=.115 if lod else .0160;H=c['hoodside'][-1]
    La=S.resample(S.edge('head_lamp',600)[0],1200)
    import importlib
    try:from hearse_front import fender_seam;se=fender_seam()
    except Exception as e:
        print('没有 fender_seam，用自己的',repr(e)[:80]);y=SP.AXF+math.sqrt(S.ARCH_R**2-(.70-S.TYRE_R)**2);b=side3(A(y,.70)[None])[0];a=La[np.argmax(La[:,0]-.35*La[:,2])];se=plin(FEN,a,b,40)
    i0=np.where(La[:,2]>.80,np.abs(La[:,0]-.655),9).argmin();i1=np.linalg.norm(La-se[0],axis=1).argmin();n=len(La)
    f=La[np.arange(i0,i0+(i1-i0)%n+1)%n];b=La[np.arange(i0,i0-(i0-i1)%n-1,-1)%n];lam=f if f[:,0].min()>b[:,0].min()+1e-4 else b
    down=plin(FEN,H,lam[0],14);ar=arch(SP.AXF,.70,.30)

    zb=.30;y1=ar[-1,1];bot=side3(np.stack([np.linspace(y1,(YF+.0001),90),np.full(90,zb)],1));fr=np.vstack([side3(np.stack([np.full(12,YF-.0001),np.linspace(zb,c['front'][0][2]-.002,12)],1)),c['front']])
    segs=[(c['hoodside'],'hem'),(down,'hem'),(lam,'lamp'),(se,'hem'),(ar,'arch'),(bot,'sill'),(fr,'hem_thin'),(c['seamA'][::-1],'hem'),(np.stack([c['W'],c['hoodside'][0]]),'hem')]
    o=[]
    for a in range(len(segs)):
        P,q=segs[a][0],segs[(a+1)%len(segs)][0][0]
        if np.linalg.norm(P[-1]-q)>1e-6:P=np.vstack([P,q])
        o.append((P[np.r_[True,np.linalg.norm(np.diff(P,axis=0),axis=1)>1e-7]],segs[a][1]))
    m=skin(FEN,o,g=g,step=st);return [m.obj('FENDER_'+k,col,'H_paint',SP.BODY,mirror=k=='L') for k in 'RL']
def hood(col,lod):
    q=np.linspace(-1,1,161);r=np.stack([.800*q,S.HOOD_R(q)],1);f=np.stack([.655*q[::-1],S.HOOD_F(q[::-1])],1);t=np.linspace(0,1,60)[:,None];L=lambda u:S.lift('z',u)[0]
    m=skin(Flat('z'),[(L(r),'hood'),(L(r[-1]*(1-t)+f[0]*t),'hood'),(L(f),'hood'),(L(f[-1]*(1-t)+r[0]*t),'hood')],g=.13 if lod else .019,step=.100 if lod else .0140,depth=None if lod else (lambda P,d:.020-.008*S.ss((P[:,1]-1.62)/.08)*S.ss((2.02-P[:,1])/.06)+.018*S.ss(d/.07)*S.ss((P[:,1]-1.95)/.12)),lk=1)
    m.obj('HOOD',col,['H_paint','H_plastic'],SP.BODY)
def lift_bottom(P):
    """render script"""
    P=P.copy();P[:,2]+=.005*S.ss((.425-P[:,2])/.05);return snap(P)[0]
def door(col,k,lod):
    """render script"""
    e='door_'+k.lower();P=lift_bottom(S.edge(e,1400)[0]);w=S.edge('win_'+k.lower(),700)[0]

    def dep(P,d):return .048+.062*S.ss((d-.026)/.035)*S.ss((1.045-P[:,2])/.05)
    m=skin(UNI,[(np.vstack([P,P[:1]]),'door')],[(w,'win')],g=.13 if lod else .017,step=.100 if lod else .0140,depth=None if lod else dep,lk=1)
    for s in 'RL':m.obj(f'DOOR_{k}{s}_panel',col,['H_paint','H_plastic'],f'DOOR_{k}{s}',mirror=s=='L')
    return m
def rear_door(col,lod):
    P=S.edge('rear_door',1600)[0];w=S.edge('rear_glass',700)[0];p=S.PR if hasattr(S,'PR') else None
    m=skin(Flat('y-'),[(np.vstack([P,P[:1]]),'door')],[(w,'win')],g=.13 if lod else .019,step=.100 if lod else .0140,depth=None if lod else (lambda P,d:.048+.012*S.ss((d-.03)/.03)),lk=1);m.obj('DOOR_REAR_panel',col,['H_paint','H_plastic'],'DOOR_REAR')

def on(pj,q,step=.02,closed=False):
    P=pj.lift(np.asarray(q,float))[0];return snap(rs(P,step,closed))
def bead(P,N,sec,closed=False,dn=0.):
    """render script"""
    T=nz(np.roll(P,-1,0)-np.roll(P,1,0) if closed else np.gradient(P,axis=0));return sweep(P+N*dn,np.cross(T,N),N,sec if LOD[0] else fillet(sec,.0016,1),closed)
def taper(vf,k,ends=8):return vf
def pair(col,name,vf,m,parent,sharp=35):
    """render script"""
    emit(name.replace('#','R'),*vf,col,m,parent.replace('#','R'),sharp=sharp);emit(name.replace('#','L'),*mir(vf),col,m,parent.replace('#','L'),sharp=sharp)
def both(vf):return join([vf,mir(vf)])
def trims(col,lod):
    st=.25 if lod else .015;c=key()

    cr=[(-.0085,-.004),(-.0080,.0025),(-.0045,.0052),(0,.0060),(.0045,.0052),(.0080,.0025),(.0085,-.004)]
    def belt(y0,y1):
        n=max(4,int(abs(y1-y0)/st));P,N=snap(side3(np.stack([np.linspace(y0,y1,n),np.full(n,1.098)],1)));return bead(P,N,cr)
    pair(col,'TRIM_belt_side_#',belt(YR-.007,-2.80),'H_chrome',SP.BODY);pair(col,'TRIM_belt_R#',belt(YM-.007,YR+.007),'H_chrome','DOOR_R#');pair(col,'TRIM_belt_F#',belt(YF-.095,YM+.007),'H_chrome','DOOR_F#')

    y=np.linspace(-2.80,.50,int(3.3/st));zz=S.roof_c(y)-.110;P,N=snap(np.stack([S.up_side(y,np.minimum(zz,1.74))-.01,y,zz],1));pair(col,'TRIM_roof_#',bead(P,N,[(-.011,-.006),(-.011,.003),(-.007,.0075),(0,.009),(.007,.0075),(.011,.003),(.011,-.006)]),'H_chrome',SP.BODY)

    n=10 if lod else 130;a=UNI.to2(A([.88,-.709,1.112],[0,-.709,1.892]));P=UNI.lift(np.stack([np.linspace(a[0,0],a[1,0],n),np.linspace(a[0,1],a[1,1],n)],1))[0];P[-1,0]=0;P=np.vstack([P,(P[:-1]*A(-1,1,1))[::-1]]);P,N=snap(rs(P,.2 if lod else .02))
    emit('TRIM_bow',*bead(P,N,[(-.026,-.004),(-.026,.0035),(-.0235,.0062),(-.0205,.0068),(-.0135,.0068),(-.0110,.0052),(.0110,.0052),(.0135,.0068),(.0205,.0068),(.0235,.0062),(.026,.0035),(.026,-.004)]),col,'H_chrome',SP.BODY,sharp=50)

    for nm,e,par in(('SIDE_#','win_side',SP.BODY),('R#','win_r','DOOR_R#'),('F#','win_f','DOOR_F#')):
        P,N=snap(S.edge(e,24 if lod else 420 if 'SIDE' in nm else 300,.0065)[0]);pair(col,'TRIM_win_'+nm,bead(P,N,[(-.0055,-.003),(-.0055,.001),(-.003,.0028),(.003,.0028),(.0055,.001),(.0055,-.003)],True),'H_chrome',par,40)

    P,N=snap(side3(np.stack([np.linspace(1.57,-1.10,int(2.65/st)),np.full(int(2.65/st),.333)],1)))
    pair(col,'TRIM_sill_#',bead(P,N,[(-.009,-.004),(-.008,.003),(0,.005),(.008,.003),(.009,-.004)]),'H_chrome',SP.BODY)
def handle(col,lod):
    """render script"""
    for (yc,zc),k in zip(HANDLE,'FR'):
        L=.215;n=10 if lod else 36;t=np.linspace(-1,1,n);y=yc+t*L/2;z=zc+.004*(1-t*t);P,N=snap(side3(np.stack([y,z],1)));lift=.012+.026*np.clip(1-t**6,0,1)**.8
        T=nz(np.gradient(P+N*lift[:,None],axis=0));U=nz(np.cross(T,N));Q=P+N*lift[:,None];s=np.array(rrect(.027,.0115,.0052,2 if lod else 5));w=1-.18*np.abs(t)**3
        V=(Q[:,None]+U[:,None]*s[None,:,:1]*w[:,None,None]+N[:,None]*s[None,:,1:]).reshape(-1,3);_,F=sweep(Q,U,N,s);pair(col,f'HANDLE_{k}#',(V,F),'H_chrome',f'DOOR_{k}#',30)
        L_=[]
        for tt in(-.93,.93):
            p,nn=snap(side3(A(yc+tt*L/2,zc)[None]));u=nz(np.cross(A(0,1,0),nn[0]));f=np.cross(nn[0],u);L_.append(sweep(np.stack([p[0]-nn[0]*.004,p[0]+nn[0]*.004,p[0]+nn[0]*.011]),f,u,rrect(.034,.036,.012,3)))

        pair(col,f'HANDLE_{k}#_base',join(L_),'H_paint',f'DOOR_{k}#',30)
        p,nn=snap(side3(A(yc-L/2-.030,zc)[None]));u=nz(np.cross(A(0,1,0),nn[0]));f=np.cross(nn[0],u);pair(col,f'HANDLE_{k}#_lock',sweep(np.stack([p[0]-nn[0]*.004,p[0]+nn[0]*.0015,p[0]+nn[0]*.0025]),f,u,circ(.0085,10 if lod else 24)),'H_chrome',f'DOOR_{k}#',30)
def mirror(col,lod):
    """render script"""
    nu,nv=(12,8) if lod else (56,36);c=A(1.030,1.300,1.205)

    U=np.linspace(0,2*np.pi,nu,endpoint=False);W=np.linspace(0,1,nv);se=lambda a,p:np.sign(np.cos(a))*np.abs(np.cos(a))**p
    V=[]
    for w in W:
        f=(1-w**2.6)**.5 if w<1 else 0;y=.012+.098*w
        for a in U:
            x=.122*se(a,.62)*f;z=.076*np.sign(np.sin(a))*abs(np.sin(a))**.70*f;V.append((c[0]+x-(.012*w),c[1]+y+.10*(-(x))*.35,c[2]+z+.010*w-(.10*x)*.25))
    V=np.array(V);F=[[j*nu+i,j*nu+(i+1)%nu,(j+1)*nu+(i+1)%nu,(j+1)*nu+i] for j in range(nv-1) for i in range(nu)];V=V[:]

    r0=V[:nu];ce=r0.mean(0);R1=ce+(r0-ce)*.985+A(0,-.012,0);R2=ce+(r0-ce)*.945+A(0,-.0135,0);R3=ce+(r0-ce)*.930+A(0,.004,0);b=len(V);V=np.vstack([V,R1,R2,R3]);pr=np.arange(nu)
    for k in range(3):
        cur=b+k*nu+pr
        for i in range(nu):q=(i+1)%nu;F.append([int(prev[i]) if k else int(pr[i]),int(cur[i]),int(cur[q]),int(prev[q]) if k else int(pr[q])])
        prev=cur
    pair(col,'MIRROR_F#',(V,F),'H_paint','DOOR_F#',50)
    g=ce+(r0-ce)*.935+A(0,-.004,0);pair(col,'MIRROR_F#_glass',(np.vstack([g,ce+A(0,-.0055,0)]),[[i,(i+1)%nu,nu] for i in range(nu)]),'H_chrome','DOOR_F#',60)

    p,_=snap(side3(A(1.345,1.085)[None]));a=p[0]+A(-.012,0,0);q=c+A(-.070,.045,-.066);P=spl([a,a+A(.045,.004,.012),q+A(-.02,0,-.012),q+A(.01,0,.030)],8 if lod else 24);T=nz(np.gradient(P,axis=0));u=np.tile(A(0,1,0),(len(P),1));u=nz(u-T*(u*T).sum(1,keepdims=True))
    pair(col,'MIRROR_F#_arm',sweep(P,u,np.cross(T,u),rrect(.062,.026,.012,3)),'H_plastic','DOOR_F#',40)
def wiper_frame(k):
    P,N=S.wiper_point(k,0.);Q,_=S.wiper_point(k,.3);return P,N,nz(Q-P)
def wipers(col,lod):
    """render script"""
    for k in 'LR':
        r0,r1=S.WIPERS[k]['r'];n=12 if lod else 60;R=np.linspace(r0,r1,n);G,N=S.wiper_point(k,R);T=nz(np.gradient(G,axis=0));B=nz(np.cross(N,T))
        parts=[];blade=sweep(G,B,N,[(-.0012,.0006),(.0012,.0006),(.0016,.007),(.005,.0085),(.005,.010),(-.005,.010),(-.005,.0085),(-.0016,.007)]);emit(f'WIPER_{k}_blade',*blade,col,'H_rubber','WIPER_'+k,sharp=30)
        t=np.linspace(0,1,n);h=.014+.010*(1-(2*t-1)**2);w=.0045+.004*(1-np.abs(2*t-1)**3);s=np.array([(-1,-.3),(1,-.3),(.55,.5),(-.75,.8)]);C=G+N*h[:,None];V=(C[:,None]+B[:,None]*s[None,:,:1]*w[:,None,None]+N[:,None]*s[None,:,1:]*.006).reshape(-1,3);_,F=sweep(C,B,N,s);parts.append((V,F))
        W=lambda r,l:S.wiper_point(k,r,0.,l)[0];nm=S.wiper_point(k,.3)[1];P=spl([W(0.,.020),W(.05,.026),W(.16,.033),W((r0+r1)*.5-.05,.034),W((r0+r1)*.5,.030)],8 if lod else 36);T=nz(np.gradient(P,axis=0));b=nz(np.cross(nm,T));m_=np.cross(T,b);wd=np.linspace(1.6,.75,len(P));s=np.array(rrect(.014,.007,.0025,1 if lod else 2));V=(P[:,None]+b[:,None]*s[None,:,:1]*wd[:,None,None]+m_[:,None]*s[None,:,1:]).reshape(-1,3);_,F=sweep(P,b,m_,s);parts.append((V,F))
        q,nn=S.wiper_point(k,0.);u=nz(np.cross(nn,A(0,1,0)));parts.append(sweep(np.stack([q-nn*.012,q+nn*.022,q+nn*.027]),u,np.cross(nn,u),circ(.013,10 if lod else 24)))
        emit(f'WIPER_{k}_arm',*join(parts),col,'H_plastic','WIPER_'+k,sharp=30)
def cowl(col,lod):
    """render script"""
    n,mv=(12,3) if lod else (240,24);t=np.linspace(-1,1,n);a=np.abs(t);V=[]
    for q in np.linspace(0,1,mv):
        y=(S.HOOD_R(a)+.027)*(1-q)+(S.WS_B(a)-.009)*q;x=(.792*(1-q)+.778*q)*t;z,_=S.top(x,y);zz=z-.0085-.013*(1-q)
        if not lod:zz=zz-.004*(np.abs(np.sin(x*math.pi/.011))**4)*S.ss((.82-np.abs(q-.5)*2)/.12)*S.ss((.92-a)/.03)
        V.append(np.stack([x,y,zz],1))
    v,f=grid(np.array(V)[::-1]);emit('COWL',v,f,col,'H_plastic',SP.BODY,sharp=50)

def jambs(col,lod):
    """render script"""
    zA=np.linspace(.35,1.02,8 if lod else 60)
    def post(rows,zs):
        """render script"""
        if not lod:rows=fillet(rows,.0028,4)
        V=[]
        for y,d in rows:
            p,nn=S.lift('x',np.stack([np.full(len(zs),y),zs],1));V.append(p-nn*d)
        return grid(np.array(V))
    pair(col,'BODY_post_A_#',post([(YF+d,q) for d,q in((.040,.012),(.014,.016),(.012,.088),(-.014,.090),(-.016,.094),(-.016,.17))],zA),'H_paint',SP.BODY)
    zB=np.linspace(.35,1.628,10 if lod else 90);pair(col,'BODY_post_B_#',post([(YM+d,q) for d,q in((.047,.128),(.046,.110),(.040,.106),(-.040,.106),(-.046,.110),(-.047,.128))],zB),'H_paint',SP.BODY)
    if lod:return
    for k,e in(('F','door_f'),('R','door_r')):
        P,N=S.edge(e,300,-.021);P=lift_bottom(P);T=nz(np.roll(P,-1,0)-np.roll(P,1,0));pair(col,f'DOOR_{k}#_seal',sweep(P-N*.0610,np.cross(T,N),N,[(.0065*math.cos(a),.0135*math.sin(a)) for a in np.linspace(0,2*math.pi,8,endpoint=False)],True),'H_rubber',f'DOOR_{k}#',60)

    for k,y0 in(('F',YF),('R',YM)):
        h=y0-.072;a=[];b=[];y0-=.007*(k=='R')
        for z in(.52,.90):
            xs=float(S.side(y0-.03,z)[0]);xh=min(HX-HTILT*(z-.65),xs-.012)
            a+=[box(xs-.104,xs-.026,y0-.004,y0+.005,z-.028,z+.028,.002),box(xh-.013,xh-.002,h-.006,y0+.004,z-.022,z+.022,.002),tube(np.stack([A(xh-.008,h,z-.034),A(xh-.008,h,z+.034)]),.0065,12)]
            b.append(box(xh-.030,xh-.018,h-.050,h+.012,z-.030,z+.030,.003))
            for q in(-.016,.016):a.append(sweep(np.stack([A(xs-.085,y0-.003,z+q),A(xs-.085,y0-.008,z+q)]),A(1,0,0),A(0,0,1),circ(.0065,6)))
        c=[]
        pair(col,f'HINGE_{k}#_body',join(a),'H_paint',SP.BODY);pair(col,f'HINGE_{k}#_door',join(b+c),'H_paint',f'DOOR_{k}#')

    for k,y0 in(('F',YM),('R',YR)):
        z=.80;p,nn=S.lift('x',A(y0+.02,z)[None]);x=p[0][0];pair(col,f'LATCH_{k}#',join([box(x-.100,x-.052,y0+.026,y0+.060,z-.045,z+.045,.004),box(x-.085,x-.070,y0+.020,y0+.030,z-.030,z+.030,.003)]),'H_chrome',f'DOOR_{k}#')
        q=A(x-.128,y0-.010 if k=='R' else y0-.004,z)
def rear_bits(col,lod):
    """render script"""
    hx,hy=SP.REAR_DOOR['hinge'];a=[];b=[]
    for z in(.80,1.16,1.52):
        y=float(S.rear(-.70,z)[0]);a+=[tube(np.stack([A(hx,hy-.010,z-.055),A(hx,hy-.010,z-.0185)]),.0095,16),tube(np.stack([A(hx,hy-.010,z+.0185),A(hx,hy-.010,z+.055)]),.0095,16)]
        b.append(tube(np.stack([A(hx,hy-.010,z-.018),A(hx,hy-.010,z+.018)]),.0095,16))

        X=np.linspace(-.676,-.560,3 if lod else 14);yy=np.array([float(S.rear(x,z)[0]) for x in X]);P=np.stack([X,yy-.0065,np.full(len(X),z)],1);P[0,1]=min(P[0,1],hy-.006);w=np.linspace(1,.62,len(X));s=np.array(rrect(.030,.005,.0022,2));V=(P[:,None]+A(0,0,1)*s[None,:,:1]*w[:,None,None]+A(0,1,0)*s[None,:,1:]).reshape(-1,3);b.append((V,sweep(P,A(0,0,1),A(0,1,0),s)[1]))
        X=np.linspace(-.684,-.698,3);yy=np.array([float(S.rear(x,z)[0]) for x in X])
        for zz in(z-.036,z+.036):a.append(box(-.700,-.682,hy-.014,float(yy.max())+.006,zz-.016,zz+.016,.003))
    emit('HINGE_REAR_body',*join(a),col,'H_chrome',SP.BODY,sharp=35);emit('HINGE_REAR_door',*join(b),col,'H_chrome','DOOR_REAR',sharp=35)

    D=SP.DECK;L=[box(-.615,.615,-2.912,-2.858,D['z']-.040,D['z']-.002,.003)];emit('DECK_sill',*join(L),col,'H_chrome',SP.BODY,sharp=35)
    L=[box(-D['x'],D['x'],D['y'][1]+.012,D['y'][0]-.03,D['z']-.032,D['z']-.008,.003)]
    L+=[box(min(sx*.602,sx*.634),max(sx*.602,sx*.634),D['y'][1]+.012,D['y'][0]-.03,D['z']-.036,D['z']-.010,.002) for sx in(1,-1)];emit('DECK_edge',*join(L),col,'H_plastic',SP.BODY,sharp=35)
    if lod:return
    P,N=S.edge('rear_door',300,-.020);T=nz(np.roll(P,-1,0)-np.roll(P,1,0));emit('DOOR_REAR_seal',*sweep(P-N*.0510,np.cross(T,N),N,[(.0065*math.cos(a),.0055*math.sin(a)) for a in np.linspace(0,2*math.pi,8,endpoint=False)],True),col,'H_rubber','DOOR_REAR',sharp=60)

    y=lambda x,z:float(S.rear(x,z)[0])+.0605
    L=[]
    for x0,x1,z0,z1 in((-.50,.50,.74,1.00),):
        q=S.resample(S.rpoly([(x0,z0,.05),(x1,z0,.05),(x1,z1,.05),(x0,z1,.05)]),260);P=np.array([(a,y(a,c),c) for a,c in q]);T=nz(np.roll(P,-1,0)-np.roll(P,1,0));L.append(sweep(P,np.cross(T,A(0,1,0)),A(0,1,0),[(-.010,-.002),(-.006,.004),(0,.006),(.006,.004),(.010,-.002)],True))
    emit('DOOR_REAR_rib',*join(L),col,'H_plastic','DOOR_REAR',sharp=50)
    P=spl([(.42,y(.42,.90),.90),(.42,y(.42,.90)+.045,.905),(.42,y(.42,1.0)+.05,.96),(.42,y(.42,1.04)+.045,1.015),(.42,y(.42,1.02),1.02)],50);emit('DOOR_REAR_pull',*join([tube(P,.009,14),box(.585,.628,y(.6,.95)-.012,y(.6,.95)+.010,.90,1.01,.004),box(.600,.6245,y(.6,.95)-.030,y(.6,.95)-.008,.93,.98,.003)]),col,'H_chrome','DOOR_REAR',sharp=35)
def liners(col,lod):
    """render script"""
    L=[];n=16 if lod else 64
    for yc,xi,z0 in((SP.AXF,.47,.30),(SP.AXR,.625,.30)):
        a=np.linspace(-.18,math.pi+.18,n);V=[];xs=[None,.90,.84,xi+.03,xi]
        for j,xx in enumerate(xs):
            r=S.ARCH_R+(.004 if j==0 else .012 if j<4 else -.02)+(0 if lod else .004)*0;y=yc+r*np.cos(a);z=S.TYRE_R+r*np.sin(a)
            if xx is None:p,nn=S.lift('x',np.stack([yc+(S.ARCH_R+.006)*np.cos(a),S.TYRE_R+(S.ARCH_R+.006)*np.sin(a)],1));x=p[:,0]-.014
            else:x=np.full(n,xx)
            V.append(np.stack([x,y,z],1))
        L.append(grid(np.array(V)[::-1]));b=V[-1];cy=np.stack([np.full(n,xi),yc+(b[:,1]-yc)*.25,np.maximum(S.TYRE_R+(b[:,2]-S.TYRE_R)*.25,.30)],1);L.append(grid(np.array([cy,b])))
    emit('BODY_liners',*both(join(L)),col,'H_plastic',SP.BODY,sharp=45)
def floor(col,lod):
    """render script"""
    L=[box(-.80,.80,-1.05,1.60,.325,.345,.003),box(-.62,.62,-2.90,-2.03,.40,.42,.003),box(-.60,.60,-2.05,-1.14,.600,.618,.003),box(-.60,.60,-1.16,-1.03,.33,.618,.003),box(-.60,.60,-2.05,-2.03,.40,.618,.003),box(-.46,.46,1.55,2.75,.30,.315,.003)]
    for sx in(1,-1):L+=[box(sx*.52-.035,sx*.52+.035,-1.15,1.60,.265,.33,.006),box(sx*.50-.03,sx*.50+.03,-2.85,-2.00,.335,.405,.006),box(sx*.50-.03,sx*.50+.03,-2.06,-2.00,.335,.600,.006),box(sx*.50-.03,sx*.50+.03,-2.06,-1.13,.562,.604,.006),box(sx*.805-.045,sx*.805+.045,-1.02,1.55,.300,.36,.006)]
    L+=[box(-.40,.10,-1.02,-.25,.235,.33,.03,4)];emit('CHASSIS',*join(L),col,'H_plastic',SP.BODY,sharp=35)
    k=8 if lod else 18;P=spl([(.16,1.45,.285),(.17,.6,.262),(.17,-.5,.262),(.20,-1.00,.275),(.27,-1.32,.47),(.31,-1.60,.505),(.34,-1.86,.47),(.40,-2.12,.36),(.50,-2.30,.335)],14 if lod else 90);emit('EXHAUST_pipe',*join([tube(P,.031,k),tube(spl([(.17,.75,.262),(.17,.72,.262),(.17,.70,.262)],4),.036,k),tube(np.stack([A(.17,.45,.262),A(.17,.40,.262),A(.17,-.02,.262),A(.17,-.07,.262)]),.05,k)]),col,'H_alloy',SP.BODY,sharp=35)
    return
    L=[tube(np.stack([A(-.66,SP.AXR,.36),A(.66,SP.AXR,.36)]),.035,k),box(-.11,.11,SP.AXR-.12,SP.AXR+.13,.27,.45,.03,3)]
    for sx in(1,-1):L.append(tube(spl([(sx*.34,1.98,.335),(sx*.50,2.03,.29),(sx*.655,2.10,.265)],12),.020,k));L.append(tube(np.stack([A(sx*.60,2.12,.40),A(sx*.56,2.14,.78)]),.036,k))
    emit('AXLES',*join(L),col,'H_plastic',SP.ROOT,sharp=35)
def under_bumper(col,lod):
    """render script"""
    a=np.linspace(-1,1,20 if lod else 90);V=[]
    for z in(.39,.62):
        x=.84*a;V.append(np.stack([x,-2.93+.10*np.abs(a)**4,np.full(len(a),z)],1))
    emit('BODY_rear_panel',*grid(np.array(V)),col,'H_paint',SP.BODY,sharp=40)
def build(col,lod=False,only=None):
    rig(col);LOD[0]=lod
    for f in(shell,fender,hood,lambda c,l:door(c,'F',l),lambda c,l:door(c,'R',l),rear_door,trims,handle,mirror,wipers,cowl,jambs,rear_bits,floor,under_bumper):f(col,lod)
    return col
if __name__=='__main__':
    import time;t=time.time()
    a=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [];[bpy.data.objects.remove(o) for o in list(bpy.data.objects)];c=bpy.data.collections.new('HERO_hearse');bpy.context.scene.collection.children.link(c);build(c,'lod' in a)
    print('用时',round(time.time()-t,1),'三角',sum(len(p.vertices)-2 for o in c.objects if o.type=='MESH' for p in o.data.polygons))
    for o in c.objects:
        if o.type=='MESH':print(f'{o.name:24s}{len(o.data.polygons):8d}')
    if a:bpy.data.orphans_purge(do_recursive=True);bpy.ops.wm.save_as_mainfile(filepath=a[0],compress=True)
