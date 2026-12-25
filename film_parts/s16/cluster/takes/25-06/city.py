"""render script"""
import bpy, math, sys, os, numpy as np
from mathutils import Vector
G=-95.0
LON=85.0;LA0,LA1=-75.0,60.0
R=np.random.default_rng(2876)
U=lambda a,b:float(R.uniform(a,b))
def pick(*a):return a[int(R.integers(len(a)))]
RL=np.random.default_rng(99)
class alt:
    def __enter__(s):
        global R;s.o=R;R=RL
    def __exit__(s,*a):
        global R;R=s.o
def YS(s):return (s-76)*80-25.0

class V:
    def __init__(s,t,k):s.t,s.k=t,k
    def _m(s,op,*a,clamp=False):
        n=s.t.nodes.new('ShaderNodeMath');n.operation=op;n.use_clamp=clamp
        for i,x in enumerate((s,)+a):
            if isinstance(x,V):s.t.links.new(x.k,n.inputs[i])
            else:n.inputs[i].default_value=x
        return V(s.t,n.outputs[0])
    def __add__(s,o):return s._m('ADD',o)
    __radd__=__add__
    def __mul__(s,o):return s._m('MULTIPLY',o)
    __rmul__=__mul__
    def __sub__(s,o):return s._m('SUBTRACT',o)
    def __rsub__(s,o):return (s*-1)+o
    def __truediv__(s,o):return s._m('DIVIDE',o)
    def __rtruediv__(s,o):return V(s.t,s._m('POWER',-1.0).k)*o
    def __gt__(s,o):return s._m('GREATER_THAN',o)
    def __lt__(s,o):return s._m('LESS_THAN',o)
    def __pow__(s,o):return s._m('POWER',o)
    def max(s,o):return s._m('MAXIMUM',o)
    def min(s,o):return s._m('MINIMUM',o)
    def abs(s):return s._m('ABSOLUTE')
    def sin(s):return s._m('SINE')
    def frac(s):return s._m('FRACT')
    def floor(s):return s._m('FLOOR')
    def sat(s):return s._m('ADD',0.0,clamp=True)
    def step(s,a,b):
        n=s.t.nodes.new('ShaderNodeMapRange');n.interpolation_type='SMOOTHSTEP';s.t.links.new(s.k,n.inputs[0])
        n.inputs[1].default_value=a;n.inputs[2].default_value=b;return V(s.t,n.outputs[0])
def mix(t,f,a,b):
    n=t.nodes.new('ShaderNodeMix');n.data_type='RGBA'
    for i,x in((0,f),(6,a),(7,b)):
        if isinstance(x,V):t.links.new(x.k,n.inputs[i])
        elif i==0:n.inputs[i].default_value=x
        else:n.inputs[i].default_value=(*x,1)
    return V(t,n.outputs[2])
def scale(t,c,f):
    n=t.nodes.new('ShaderNodeVectorMath');n.operation='SCALE';t.links.new(c.k,n.inputs[0])
    if isinstance(f,V):t.links.new(f.k,n.inputs[3])
    else:n.inputs[3].default_value=f
    return V(t,n.outputs[0])
def attr(t,name):
    n=t.nodes.new('ShaderNodeAttribute');n.attribute_name=name;s=t.nodes.new('ShaderNodeSeparateColor');t.links.new(n.outputs['Color'],s.inputs[0])
    return V(t,n.outputs['Color']),V(t,s.outputs[0]),V(t,s.outputs[1]),V(t,s.outputs[2]),V(t,n.outputs['Alpha'])
def xyz(t,sock):
    s=t.nodes.new('ShaderNodeSeparateXYZ');t.links.new(sock,s.inputs[0]);return [V(t,o) for o in s.outputs]
def noise(t,sc,vec=None,detail=3,stretch=None,dim=None):
    n=t.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=sc;n.inputs['Detail'].default_value=detail
    if vec is None:vec=t.nodes.new('ShaderNodeNewGeometry').outputs['Position']
    if stretch:
        m=t.nodes.new('ShaderNodeMapping');m.inputs['Scale'].default_value=stretch;t.links.new(vec,m.inputs[0]);vec=m.outputs[0]
    t.links.new(vec,n.inputs['Vector']);return V(t,n.outputs[0])
def newmat(name):
    m=bpy.data.materials.get(name)
    if m:bpy.data.materials.remove(m)
    m=bpy.data.materials.new(name);m.use_nodes=True;t=m.node_tree;t.nodes.clear();o=t.nodes.new('ShaderNodeOutputMaterial');return m,t,o
def princ(t,o,**k):
    b=t.nodes.new('ShaderNodeBsdfPrincipled');t.links.new(b.outputs[0],o.inputs[0])
    for a,x in k.items():
        i=b.inputs[a.replace('_',' ')]
        if isinstance(x,V):t.links.new(x.k,i)
        else:i.default_value=x
    return b

SNOW=(.80,.82,.86)
def mat_city():
    m,t,o=newmat('ext_city');g=t.nodes.new('ShaderNodeNewGeometry')
    c,_,_,_,sn=attr(t,'col');nz=xyz(t,g.outputs['Normal'])[2]
    big=noise(t,.13,detail=2);fine=noise(t,2.6,detail=2);streak=noise(t,1.0,stretch=(1.3,1.3,.09),detail=2)
    v=(big*.55+streak*.65+fine*.35)*1.05+.17
    base=scale(t,c,v)
    patch=noise(t,.33,detail=4)
    f=(nz>.45)*((patch*1.5+fine*.4+sn*1.3-1.05).step(.18,.42))*(sn>.01)
    dirt=(patch*.35+fine*.15+.72)._m('MINIMUM',1.0)
    sc=scale(t,mix(t,0.0,SNOW,SNOW),dirt)
    bc=mix(t,f,base,sc)
    b=princ(t,o,Base_Color=bc,Roughness=.85)
    bp=t.nodes.new('ShaderNodeBump');bp.inputs['Distance'].default_value=.12;bp.inputs['Strength'].default_value=.6
    h=noise(t,.9,detail=3)*f;t.links.new(h.k,bp.inputs['Height']);t.links.new(bp.outputs[0],b.inputs['Normal']);return m
def mat_glass(mode):
    """render script"""
    m,t,o=newmat('ext_glass');m.cycles.emission_sampling='NONE'
    g=t.nodes.new('ShaderNodeNewGeometry');uvn=t.nodes.new('ShaderNodeUVMap');uvn.uv_map='uv'
    u,v,_=xyz(t,uvn.outputs[0]);Nx,Ny,_=xyz(t,g.outputs['Normal']);Ix,Iy,Iz=xyz(t,g.outputs['Incoming'])
    w1,_,_,_,_=attr(t,'w1');_,cl,cr,sh,rnd=attr(t,'w2');_,ww,wh,_,mun=attr(t,'w3')
    dt=(Ix*Ny-Iy*Nx);dz=Iz*-1;dn=(Ix*Nx+Iy*Ny).max(.02)
    x0=u*ww;z0=v*wh+.75;a=.9;D=4.2
    tb=D/dn if isinstance(D,V) else V(t,(dn**-1.0).k)*D
    tz=((dz<0)*z0+(1-(dz<0))*(2.9-z0).max(.02))/dz.abs().max(.001)
    ts=((dt>0)*(ww+a-x0)+(1-(dt>0))*(x0+a))/dt.abs().max(.001)
    tt=tb.min(tz).min(ts)
    hx,hz,hd=x0+dt*tt,z0+dz*tt,dn*tt
    lx=(rnd*7.3).frac()*2.4-.6;ld=(rnd*13.7).frac()*2.8+.8
    dx,dzz,dd=hx-lx,hz-1.5,hd-ld
    fall=1.5/(dx*dx+dzz*dzz+dd*dd+.45)+.16
    isf=(tz<tb.min(ts))
    cb=t.nodes.new('ShaderNodeCombineXYZ')
    for i,q in enumerate((hx,hz,hd+rnd*90)):t.links.new(q.k,cb.inputs[i])
    furn=noise(t,1.1,cb.outputs[0],detail=2).step(.38,.58)*.75+.25
    room=fall*(1-isf*.55)*furn
    cur=((u<cl)._m('MAXIMUM',(1-u)<cr));fold=(u*ww*38+rnd*40).sin()*.22+.78
    shade=(1-v)<sh
    cov=cur.max(shade)
    covl=fold*.50*(1-v*.25)
    lum=(1-cov)*room+cov*covl
    fw=.055
    fr=((u<V(t,(ww**-1.0).k)*fw).max((1-u)<V(t,(ww**-1.0).k)*fw)).max((v<.045).max(v>.965)).max(((v-.5).abs()<.022)*(mun<.75)).max(((u-.5).abs()<.02)*(mun>.45))
    e=scale(t,w1,lum*(1-fr)*(1.0 if mode!='day' else .9))
    bc=mix(t,fr,mix(t,cov,(.02,.022,.025),(.52,.49,.43)),(.16,.15,.14))
    princ(t,o,Base_Color=bc,Roughness=.12,Emission_Color=e,Emission_Strength=1.0);return m
def mat_emit():
    m,t,o=newmat('ext_emit');m.cycles.emission_sampling='NONE';c=attr(t,'w1')[0];e=t.nodes.new('ShaderNodeEmission');t.links.new(c.k,e.inputs[0]);t.links.new(e.outputs[0],o.inputs[0]);return m
def mat_steam(amb):
    m,t,o=newmat('ext_steam');uvn=t.nodes.new('ShaderNodeUVMap');uvn.uv_map='uv';u,v,_=xyz(t,uvn.outputs[0]);rnd=attr(t,'w2')[4]
    c=v**1.4*.5+.18;w=v*.26+.035;n=noise(t,.55,detail=6)
    al=(1-((u+(n-.5)*.25*v-c).abs()/w)).sat().step(0,.8)*(1-v)**.7*n.step(.32,.68)*.75*(v*30).sat()
    tr=t.nodes.new('ShaderNodeBsdfTransparent');e=t.nodes.new('ShaderNodeEmission');e.inputs[0].default_value=(*amb,1)
    x=t.nodes.new('ShaderNodeMixShader');t.links.new(al.k,x.inputs[0]);t.links.new(tr.outputs[0],x.inputs[1]);t.links.new(e.outputs[0],x.inputs[2]);t.links.new(x.outputs[0],o.inputs[0]);return m
def mat_tree():
    m,t,o=newmat('ext_tree');g=t.nodes.new('ShaderNodeNewGeometry');nz=xyz(t,g.outputs['Normal'])[2]
    oi=t.nodes.new('ShaderNodeObjectInfo');r=V(t,oi.outputs['Random'])
    n=noise(t,1.7,detail=2);f=nz.step(.25,.7)*(n+r*.25).step(.50,.72)*.38
    bc=mix(t,f,mix(t,r,(.030,.023,.018),(.060,.048,.040)),SNOW);princ(t,o,Base_Color=bc,Roughness=.9);return m
def mat_park(img):
    m,t,o=newmat('ext_park');uvn=t.nodes.new('ShaderNodeUVMap');uvn.uv_map='uv';im=t.nodes.new('ShaderNodeTexImage');im.image=img;im.extension='EXTEND';t.links.new(uvn.outputs[0],im.inputs[0])
    s=t.nodes.new('ShaderNodeSeparateColor');t.links.new(im.outputs[0],s.inputs[0]);road,path,lake=[V(t,x) for x in s.outputs[:3]]
    n=noise(t,.25,detail=4);n2=noise(t,.035,detail=3)
    sn=scale(t,mix(t,0.0,SNOW,SNOW),n*.35+.78)
    c=mix(t,(road*1.1*n.step(.2,.5)).sat()*.85,sn,(.085,.083,.085));c=mix(t,(path*n.step(.3,.6)).sat()*.7,c,(.22,.20,.19))
    leaf=noise(t,.09,detail=5).step(.60,.72)*.35;c=mix(t,leaf,c,(.12,.095,.07))
    ice=(n2+n*.25).step(.60,.72)
    c=mix(t,lake,c,mix(t,ice,(.012,.016,.020),(.42,.45,.50)))
    rough=(1-lake*(1-ice))*.72+.13
    b=princ(t,o,Base_Color=c,Roughness=rough)
    bp=t.nodes.new('ShaderNodeBump');bp.inputs['Distance'].default_value=.25;bp.inputs['Strength'].default_value=.35;h=noise(t,.7,detail=2,stretch=(1,.35,1))*(1-lake*.93);t.links.new(h.k,bp.inputs['Height']);t.links.new(bp.outputs[0],b.inputs['Normal']);return m

CITY,GLASS,EMIT,STEAM=0,1,2,3
class Acc:
    def __init__(s):s.P=[];s.C=[];s.M=[];s.UV=[];s.W=[[],[],[]]
    def q(s,P,col=(.4,.4,.4,.6),m=CITY,uv=None,w1=None,w2=None,w3=None):
        P=np.asarray(P,np.float32).reshape(-1,4,3);n=len(P)
        if not n:return
        s.P.append(P);c=np.broadcast_to(np.asarray(col,np.float32),(n,4));s.C.append(c);s.M.append(np.full(n,m,np.int32))
        s.UV.append(np.broadcast_to(np.array([[0,0],[1,0],[1,1],[0,1]],np.float32) if uv is None else uv,(n,4,2)))
        for L,w in zip(s.W,(w1,w2,w3)):L.append(np.broadcast_to(np.asarray((0,0,0,0) if w is None else w,np.float32),(n,4)))
    def box(s,x0,x1,y0,y1,z0,z1,col,yaw=0,m=CITY,w1=None,taper=0):
        a,b=x0+taper,x1-taper;c,d=y0+taper,y1-taper
        v=np.array([[x0,y0,z0],[x1,y0,z0],[x1,y1,z0],[x0,y1,z0],[a,c,z1],[b,c,z1],[b,d,z1],[a,d,z1]],np.float32)
        if yaw:
            k=np.array([(x0+x1)/2,(y0+y1)/2]);cs,sn=math.cos(yaw),math.sin(yaw);q=v[:,:2]-k;v[:,0]=q[:,0]*cs-q[:,1]*sn+k[0];v[:,1]=q[:,0]*sn+q[:,1]*cs+k[1]
        s.q(v[[[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7],[4,5,6,7]]],col,m,w1=w1)
    def cyl(s,x,y,z0,z1,r0,r1,col,n=12,cap=True,m=CITY,w1=None):
        a=np.linspace(0,2*np.pi,n+1);c,sn=np.cos(a),np.sin(a)
        p=lambda r,z:np.stack([x+r*c,y+r*sn,np.full(n+1,z)],1)
        A,B=p(r0,z0),p(r1,z1);s.q(np.stack([A[:-1],A[1:],B[1:],B[:-1]],1),col,m,w1=w1)
        if cap and r1>.02:
            k=np.broadcast_to(np.array([x,y,z1]),(n,3));s.q(np.stack([B[:-1],B[1:],k,k],1),col,m,w1=w1)
    def beam(s,a,b,r,col):
        a,b=np.array(a,float),np.array(b,float);d=b-a;d/=np.linalg.norm(d)+1e-9;u=np.cross(d,[0,0,1] if abs(d[2])<.9 else [1,0,0]);u/=np.linalg.norm(u);w=np.cross(d,u)
        k=[u*r,w*r,-u*r,-w*r];s.q([[a+k[i],a+k[(i+1)%4],b+k[(i+1)%4],b+k[i]] for i in range(4)],col)
    def make(s,name,mats,c):
        P=np.concatenate(s.P);n=len(P);me=bpy.data.meshes.new(name);me.vertices.add(n*4);me.vertices.foreach_set('co',P.ravel())
        me.loops.add(n*4);me.loops.foreach_set('vertex_index',np.arange(n*4,dtype=np.int32));me.polygons.add(n);me.polygons.foreach_set('loop_start',np.arange(0,n*4,4,dtype=np.int32))
        for x in mats:me.materials.append(x)
        me.polygons.foreach_set('material_index',np.concatenate(s.M));me.update(calc_edges=True)
        l=me.uv_layers.new(name='uv');l.data.foreach_set('uv',np.concatenate(s.UV).astype(np.float32).ravel())
        for k,d in zip(('col','w1','w2','w3'),[s.C]+s.W):me.attributes.new(k,'FLOAT_COLOR','FACE').data.foreach_set('color',np.concatenate(d).ravel())
        o=bpy.data.objects.new(name,me);c.objects.link(o);print(name,n,'quads');return o
A=None;LIGHTS=[];TM=[];PL=[];TR=[];WAYS={}
def light(x,y,z,col,e,r=.15):LIGHTS.append((x,y,z,col,e,r))

LIME,BUFF,TAN,RED,BROWN,GREY,WHITE,DKBR=(.47,.43,.36),(.38,.30,.20),(.42,.34,.25),(.21,.095,.065),(.15,.088,.065),(.31,.30,.28),(.50,.49,.46),(.12,.075,.055)
TEMPS=np.array([(1,.55,.20),(1,.62,.28),(1,.70,.38),(1,.80,.55),(1,.92,.80),(.80,.92,1.0),(.40,.58,1.0)]);TP=np.array([.20,.30,.23,.13,.07,.05,.02])
MODE='night'
def style(col=None,near=False,**k):
    s=dict(col=col or pick(LIME,BUFF,TAN,RED,GREY,BUFF,TAN),bw=U(2.3,4.0),ww=U(.95,1.5),wh=U(1.5,1.95),fh=U(3.0,3.6),sill=U(.7,.95),pair=R.random()<.4,lit=U(.07,.27),near=near,rec=U(.18,.4),
        band=int(R.integers(3,9)),bandc=None,pier=R.random()<.25,mun=U(0,1),gain=U(.6,1.35),blank=0.0,ac=R.random()<.5);s.update(k)
    c=np.array(s['col'])*U(.8,1.15);s['col']=tuple(c);s['trim']=tuple(np.minimum(np.array(LIME)*U(.8,1.1),.6)) if R.random()<.6 else tuple(c*1.12);return s
def facade(o,n,L,z0,z1,s):
    """render script"""
    n=np.array([*n,0.]);t=np.array([-n[1],n[0],0.]);o=np.array([o[0],o[1],0.]);k=np.array([0,0,1.]);col=(*s['col'],.7)
    H=z1-z0;mid=o+t*L/2
    P=lambda a,z,d:o+t*np.asarray(a)[...,None]+k*np.asarray(z)[...,None]-n*np.asarray(d)[...,None]
    def quad(a0,a1,b0,b1,d0,d1=None,d2=None,d3=None):
        d1=d0 if d1 is None else d1;d2=d0 if d2 is None else d2;d3=d0 if d3 is None else d3
        z=np.zeros_like(a0+b0+0.);return np.stack([P(a0+z,b0+z,d0+z),P(a1+z,b0+z,d1+z),P(a1+z,b1+z,d2+z),P(a0+z,b1+z,d3+z)],-2)
    if n@(mid+k*z1)>-0.0 or H<2.2 or L<2:
        A.q(quad(np.array([0.]),np.array([L]),np.array([z0]),np.array([z1]),0.),col);return
    nb=max(1,int(round(L/s['bw'])));nf=max(1,int(H/s['fh']));bw=L/nb;fh=H/nf
    j,i=np.meshgrid(np.arange(nf),np.arange(nb),indexing='ij');i=i.ravel();j=j.ravel();N=len(i)
    rb=np.random.default_rng(int(abs(o[0]*31+o[1]*77+z0*13+n[0]*5+n[1]*11)*10)%2**31)
    has=np.ones(N,bool)
    if s['blank']:has=rb.random(nb)[i]>s['blank'];
    a0=i*bw;b0=z0+j*fh
    A.q(quad(a0[~has],a0[~has]+bw,b0[~has],b0[~has]+fh,0.),col)
    i,j,a0,b0=i[has],j[has],a0[has],b0[has];N=len(i)
    if not N:return

    cw=np.minimum(np.where(rb.random(nb)<.22,s['ww']*.6,s['ww']*rb.uniform(.95,1.5,nb)),bw*.78)[i];cs=np.where(cw<s['ww']*.7,s['sill']+.35,s['sill'])
    off=(rb.random(nb)-.5)[i]*(bw-cw)*.35
    if s['pair']:off=np.where(i%2==0,1,-1)*(bw-cw)*.32
    wa=a0+(bw-cw)/2+off;wb=wa+cw;ha=b0+np.minimum(cs,fh*.3);hb=np.minimum(ha+s['wh'],b0+fh-.3);r=s['rec']
    cc=np.tile(np.array(col),(N,1));dark=np.array([.88,.88,.88,1]);sp=cc*dark if s['pier'] else cc
    A.q(quad(a0,wa,b0,b0+fh,0.),cc);A.q(quad(wb,a0+bw,b0,b0+fh,0.),cc);A.q(quad(wa,wb,b0,ha,0.),sp);A.q(quad(wa,wb,hb,b0+fh,0.),sp)
    A.q(quad(wa,wb,ha,ha,0.,0.,r,r),(*s['trim'],1.));A.q(quad(wa,wa,ha,hb,0.,r,r,0.),col);A.q(quad(wb,wb,ha,hb,r,0.,0.,r),col)
    if s['near']:A.q(quad(wa,wb,hb,hb,r,r,0.,0.),col);A.q(quad(wa-.08,wb+.08,ha-.14,ha,-.07),(*s['trim'],1.));A.q(quad(wa-.08,wb+.08,ha,ha,-.07,-.07,.02,.02),(*s['trim'],1.))

    g=rb.integers(1,4);gid=(j*977+(i+j%2)//max(g,1));_,gi=np.unique(gid,return_inverse=True);ng=gi.max()+1
    day=MODE=='day';p=s['lit']*(.35 if day else 1.1 if MODE=='nye' else 1)
    rb=np.random.default_rng(int(abs(o[0]*31+o[1]*77+z0*13+n[0]*5+n[1]*11)*10)%2**31+dict(night=1,day=2,nye=3)[MODE])
    lit=(rb.random(ng)<p)[gi]&(rb.random(N)<.82);T=TEMPS[rb.choice(7,ng,p=TP)][gi]
    e=np.exp(rb.normal(-.25,.85,ng))[gi]*rb.uniform(.6,1.25,N)*s['gain'];e=np.clip(e,.04,4.5)
    st=(i==rb.integers(nb)) if (nb>5 and rb.random()<.3) else np.zeros(N,bool);lit|=st&(rb.random(N)<.9);T[st]=(1,.80,.52);e[st]=.45
    w1=np.concatenate([T*(e*lit)[:,None]*(1.6 if not day else 1.2),lit[:,None]],1)
    rr=rb.random(N);cl=np.where(rr<.55,rb.uniform(.05,.4,N),0);cr=np.where(rr<.62,rb.uniform(.05,.4,N),0);cl[rr<.13]=1.
    sh=np.where(rb.random(N)<.5,rb.choice([.12,.25,.35,.5,.62,.8],N),0.)
    A.q(quad(wa,wb,ha,hb,r),(0,0,0,0),GLASS,w1=w1,w2=np.stack([cl,cr,sh,rb.random(N)],1),w3=np.stack([wb-wa,hb-ha,np.zeros(N),np.clip(s['mun']+rb.normal(0,.05,N),0,1)],1))
    if s['ac'] and s['near']:
        for q in np.flatnonzero((rb.random(N)<.10)&(cw>.8)):
            c=P(np.array([(wa[q]+wb[q])/2]),np.array([ha[q]]),np.array([-.1]))[0];A.box(c[0]-.32,c[0]+.32,c[1]-.32,c[1]+.32,c[2],c[2]+.4,(.45,.44,.41,1.))

    def strip(za,zb,d,c):
        a,b=np.array([-d]),np.array([L+d]);za,zb=np.array([za]),np.array([zb]);A.q(quad(a,b,za,zb,-d),(*c,1.));A.q(quad(a,b,zb,zb,-d,-d,0.,0.),(*c,1.))
    for f in range(1,nf):
        if f==1 or f%s['band']==0:strip(z0+f*fh-.2,z0+f*fh+.15,.16,s['trim'])
    if s['pier'] and nb>2:
        for q in range(0,nb+1,1 if bw>3 else 2):
            x=np.array([min(max(q*bw-.25,0),L-.5)]);A.q(quad(x,x+.5,np.array([z0]),np.array([z1]),-.22),(*s['col'],.7));A.q(quad(x,x,np.array([z0]),np.array([z1]),0.,-.22,-.22,0.),(*s['col'],.7));A.q(quad(x+.5,x+.5,np.array([z0]),np.array([z1]),-.22,0.,0.,-.22),(*s['col'],.7))
def mass(x0,x1,y0,y1,z0,z1,s,sides=None,cornice=.6,parapet=1.1,roof=True):
    """render script"""
    zt=z1+parapet;sd=sides or s
    facade((x1,y0),(1,0),y1-y0,z0,z1,s);facade((x0,y1),(-1,0),y1-y0,z0,z1,s);facade((x0,y0),(0,-1),x1-x0,z0,z1,sd);facade((x1,y1),(0,1),x1-x0,z0,z1,sd)
    if not roof:return
    c=(*s['col'],.8);w=.32;tr=(*s['trim'],1.)
    A.q([[(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]],(*pick((.10,.10,.10),(.17,.16,.15),(.20,.19,.18)),U(.62,1.0)))
    for a in((x0,x1,y0,y0+w),(x0,x1,y1-w,y1),(x0,x0+w,y0+w,y1-w),(x1-w,x1,y0+w,y1-w)):A.box(*a,z1-.02,zt,c)
    if cornice:
        d=cornice
        for a in((x1-.01,x1+d,y0-d*.6,y1+d*.6),(x0-d,x0+.01,y0-d*.6,y1+d*.6)):
            A.box(*a,z1-.55,z1+.12,tr);A.box((a[0]+(0 if a[0]>x0 else d*.5)),(a[1]-(d*.5 if a[0]>x0 else 0)),a[2]+d*.3,a[3]-d*.3,z1-1.0,z1-.55,tr)
def tank(x,y,z,s=1.):
    """render script"""
    r,h,l=1.75*s*U(.9,1.15),3.5*s*U(.9,1.1),U(2.2,5.5);w=(*pick((.11,.075,.05),(.16,.13,.105),(.075,.06,.05)),.9);st=(.05,.045,.045,1.)
    for a in range(4):
        q=math.pi/4+a*math.pi/2;b=q+math.pi/2;X=lambda q:(x+r*.85*math.cos(q),y+r*.85*math.sin(q))
        A.box(X(q)[0]-.1,X(q)[0]+.1,X(q)[1]-.1,X(q)[1]+.1,z,z+l,st);A.beam((*X(q),z+.2),(*X(b),z+l-.2),.05,st);A.beam((*X(b),z+.2),(*X(q),z+l-.2),.05,st)
    A.box(x-r,x+r,y-r,y+r,z+l,z+l+.22,st);A.cyl(x,y,z+l+.22,z+l+h,r,r*.95,w,16)
    for f in(.12,.3,.5,.72,.93):A.cyl(x,y,z+l+.2+h*f,z+l+.26+h*f,r*1.02,r*1.02,st,16,False)
    A.cyl(x,y,z+l+h,z+l+h+r*.62,r*1.1,.05,(.12,.11,.10,1.),16);A.beam((x+r,y,z),(x+r,y,z+l+h),.09,st)
def clutter(x0,x1,y0,y1,z,s,near=True,lamp=True):
    """render script"""
    W,D=x1-x0,y1-y0;m=1.0
    if W<3.5 or D<3.5:return
    rx=lambda w:U(x0+m,max(x0+m+.01,x1-m-w));ry=lambda w:U(y0+m,max(y0+m+.01,y1-m-w));area=W*D
    ws=dict(s);bh=U(2.6,3.4)
    big=area>240
    if big:
        w,d,h=min(W*.45,U(6,11)),min(D*.4,U(6,12)),U(3.5,7);x,y=rx(w),ry(d);b=style(tuple(np.array(s['col'])*.95),near,lit=.1,blank=.6,ac=False);mass(x,x+w,y,y+d,z,z+h,b,cornice=0,parapet=.5)
        if R.random()<.72:tank(x+w/2+U(-1,1),y+d/2+U(-1,1),z+h)
        if near:
            for _ in range(int(R.integers(1,4))):A.cyl(x+U(.5,w-.5),y+U(.5,d-.5),z+h,z+h+U(.6,1.4),.22,.22,(.3,.3,.3,1.),8)
    elif R.random()<(.12 if area<130 else .4):tank(U(x0+2.4,max(x0+2.5,x1-2.4)),U(y0+2.4,max(y0+2.5,y1-2.4)),z,.85)
    w,d=2.4,U(3,4.4);x,y=rx(w),ry(d);A.box(x,x+w,y,y+d,z,z+bh,(*s['col'],.9))
    A.box(x+w,x+w+.04,y+.6,y+1.5,z+.1,z+2.1,(.10,.10,.11,0))
    if lamp and R.random()<.33 and MODE!='day':
        with alt():c=pick((1,.62,.28),(1,.75,.45),(.85,.93,1));A.box(x+w+.05,x+w+.2,y+.9,y+1.15,z+2.3,z+2.45,(1,1,1,0),m=EMIT,w1=(*[q*9 for q in c],1));light(x+w+.6,y+1,z+2.4,c,U(8,28))
    if not near:return
    for _ in range(int(min(16,area/45)*U(.5,1.4))):
        ox,oy=rx(4),ry(1.2);c=U(.28,.5)
        for q in range(int(R.integers(1,4))):
            a=ox+q*1.25
            if a+1<x1-.5:A.box(a,a+.95,oy,oy+.9,z+.25,z+U(1.0,1.25),(c,c,c*.97,.75));A.cyl(a+.47,oy+.45,z+1.26,z+1.30,.36,.36,(.05,.05,.05,0),10)
    if area>150:
        for _ in range(int(R.integers(1,3))):
            ox,oy=rx(5),ry(2.4);h=U(1.5,2.4);c=U(.3,.45);A.box(ox,ox+U(3,5),oy,oy+2.2,z+.4,z+.4+h,(c,c,c,.85));A.box(ox-U(1.5,4),ox,oy+.7,oy+1.4,z+.6,z+1.3,(c*1.15,)*3+(.8,))
    for _ in range(int(area/110)):
        ox,oy=rx(8),ry(6);L=U(3,8);c=U(.1,.3);v=R.random()<.5;A.box(ox,min(ox+(L if v else .22),x1-.5),oy,min(oy+(.22 if v else L),y1-.5),z+.18,z+.42,(c,c,c,.8))
        ox,oy=rx(4),ry(4);A.box(ox,ox+U(.8,3.5),oy,oy+U(.8,3),z,z+.03,(.055,.055,.055,0.),yaw=0)
    if area>220:
        q=U(.3,.7);A.box(x0+W*q,x0+W*q+.35,y0+.3,y1-.3,z,z+.9,(*s['col'],.9))
    for _ in range(int(R.integers(1,4))):
        w,d=U(1,2.6),U(1.2,3);ox,oy=rx(w),ry(d);A.box(ox,ox+w,oy,oy+d,z,z+.35,(.2,.2,.2,1.));lit=R.random()<.16 and MODE!='day'
        A.box(ox+.08,ox+w-.08,oy+.08,oy+d-.08,z+.35,z+.62,(.28,.31,.33,.75 if not lit else 0),m=EMIT if lit else CITY,w1=(.45,.30,.16,1),taper=.25)
    for _ in range(int(R.integers(3,8)+area/70)):ox,oy=rx(.3),ry(.3);h=U(.4,1.6);A.cyl(ox,oy,z,z+h,.09,.09,(.18,.17,.16,1.),6);A.cyl(ox,oy,z+h,z+h+.18,.17,.14,(.2,.2,.2,1.),6)
    for _ in range(int(R.integers(1,3))):
        yy=pick(y0+.05,y1-1.0);ox=rx(1.6);h=U(1.8,3.4);A.box(ox,ox+U(1,1.9),yy,yy+.95,z,z+h,(*[c*.85 for c in s['col']],.9))
        for q in range(2):A.cyl(ox+.35+q*.5,yy+.45,z+h,z+h+.55,.15,.13,(.25,.12,.07,1.),7)
        if R.random()<.10:steam(ox+.5,yy+.4,z+h+.5)
    if R.random()<.18:
        ox,oy=rx(5),ry(4);A.box(ox,min(ox+5,x1-.6),oy,min(oy+4,y1-.6),z,z+.15,(.16,.11,.07,.55))
        for q in range(5):a,b=ox+U(0,4.4),oy+pick(0,3.4);A.box(a,a+.5,b,b+.5,z,z+.55,(.15,.09,.06,1.));A.cyl(a+.25,b+.25,z+.5,z+U(1,1.9),.3,.05,(.05,.07,.04,.8),7)
STEAMS=[]
def steam(x,y,z,s=None):
    s=s or U(6,13);d=np.array([-y,x,0.]);d/=np.linalg.norm(d)
    if d[1]>0:d=-d
    p=np.array([x,y,z]);a=p-d*s*.18;A.q([[a,a+d*s,a+d*s+[0,0,s*1.1],a+[0,0,s*1.1]]],(1,1,1,1),STEAM,w2=(0,0,0,R.random()))
def fire_escape(x,y0,z0,z1,fh):
    """render script"""
    c=(.028,.026,.026,.5);z=z0+fh;k=0
    while z<z1-1:
        A.box(x,x+1.15,y0,y0+3.4,z,z+.05,c)
        for q in(.5,1.0):
            for a,b in(((x+1.15,y0,z+q),(x+1.15,y0+3.4,z+q)),((x,y0,z+q),(x+1.15,y0,z+q)),((x,y0+3.4,z+q),(x+1.15,y0+3.4,z+q))):A.beam(a,b,.025,c)
        for q in np.linspace(0,3.4,12):A.beam((x+1.15,y0+q,z),(x+1.15,y0+q,z+1),.013,c)
        a,b=(y0+.4,y0+3) if k%2 else (y0+3,y0+.4)
        if z+fh<z1-1:
            for q in(.35,.85):A.beam((x+q,a,z),(x+q,b,z+fh),.035,c)
            for q in np.linspace(.05,.95,9):A.box(x+.35,x+.85,a+(b-a)*q-.1,a+(b-a)*q+.1,z+fh*q,z+fh*q+.03,(.03,.03,.03,1.))
        z+=fh;k+=1
def apartment(x0,x1,y0,y1,fl,near,base=G,col=None,st=None,setb=None):
    """render script"""
    s=st or style(col,near);fh=s['fh'];z=base;h=fl*fh
    sd=dict(s,blank=.55 if R.random()<.5 else 0.)
    if setb is None:setb=int(R.choice([0,1,2],p=[.45,.35,.2]))
    z1=z+h-setb*2*fh;mass(x0,x1,y0,y1,z,z1,s,sd)
    if setb==0:clutter(x0,x1,y0,y1,z1,s,near)
    for i in range(setb):
        if near:
            for q in range(3):a=U(y0+1,y1-2);A.box(x1-1.4,x1-.8,a,a+.8,z1,z1+U(.5,1.3),(.08,.07,.05,1.))
        z=z1;x0+=U(1.5,4);x1-=U(2.5,5);y0+=U(1.5,4);y1-=U(1.5,4);z1=z+2*fh
        if x1-x0<7 or y1-y0<7:break
        mass(x0,x1,y0,y1,z,z1,s,s,cornice=.35);
        if i==setb-1:clutter(x0,x1,y0,y1,z1,s,near)
    return s
def townhouse(x0,x1,y0,y1,front,near):
    """render script"""
    fl=int(R.choice([4,5,5,5,6]));s=style(pick(BROWN,BROWN,LIME,RED,LIME,GREY,WHITE,DKBR),near,bw=(x1-x0)/3.0,ww=U(.95,1.15),wh=U(1.6,2.1),fh=U(3.2,3.7),lit=U(.1,.3),pair=False,pier=False);h=fl*s['fh']
    b=y0+(0 if front<0 else U(0,3));e=y1-(0 if front>0 else U(0,3));z1=G+h
    sd=dict(s,blank=1.,col=tuple(np.array(pick(RED,TAN,GREY,WHITE))*.8));mass(x0,x1,b,e,G,z1,s,s,cornice=0,parapet=U(.4,1.0));
    f=e if front>0 else b;A.box(x0,x1,f-(.0 if front>0 else .7),f+(.7 if front>0 else 0),z1-.9,z1+.1,(*s['trim'],1.))
    if R.random()<.12:
        A.box(x0+.4,x1-.4,b+4,e-5,z1,z1+2.7,(.3,.3,.3,.9));A.q([[(x1-.39,b+4.3,z1+.4),(x1-.39,e-5.3,z1+.4),(x1-.39,e-5.3,z1+2.3),(x1-.39,b+4.3,z1+2.3)]],(0,0,0,0),GLASS,w1=(.8,.5,.24,1) if R.random()<.35 and MODE!='day' else (0,0,0,0),w2=(0,.2,.1,R.random()),w3=(e-b-9.6,1.9,0,1))
    else:clutter(x0,x1,b,e,z1,s,near)
def car(x,y,along,moving=0,snowy=1.):
    L,W=U(4.4,5.1),U(1.8,1.95);c=pick((.02,.02,.022),(.02,.02,.022),(.3,.3,.31),(.45,.45,.45),(.05,.06,.10),(.14,.02,.02),(.10,.10,.105))
    if moving and R.random()<.4:c=(.55,.33,.02)
    lx,ly=(L,W) if along=='x' else (W,L);S=(*c,snowy);z=G+.35;h=U(.55,.7)
    A.box(x-lx/2,x+lx/2,y-ly/2,y+ly/2,z,z+h,S,taper=.06);k=.55;ox,oy=(lx*.27,ly*.45) if along=='x' else (lx*.45,ly*.27);A.box(x-ox,x+ox,y-oy,y+oy,z+h,z+h+k,(*[q*.4 for q in c],snowy),taper=.16)
    if moving and MODE!='day':
        d=moving;p=lambda f,s:(x+f*lx/2*d,y+s*.65) if along=='x' else (x+s*.65,y+f*ly/2*d)
        for s in(-1,1):
            a=p(1.02,s);A.box(a[0]-.12,a[0]+.12,a[1]-.1,a[1]+.1,z+.25,z+.42,(1,1,1,0),m=EMIT,w1=(7,6.6,6,1));a=p(-1.02,s);A.box(a[0]-.14,a[0]+.14,a[1]-.1,a[1]+.1,z+.3,z+.42,(1,1,1,0),m=EMIT,w1=(4,.10,.05,1))
        a=p(2.6,0);light(a[0],a[1],z+.6,(1,.95,.86),120)
SOD=(1,.46,.13);LED=(1,.56,.22)
def lamp(x,y,h=9,e=260,c=SOD,arm=(0,0),r=.22,g=10):
    st=(.06,.06,.06,.5);A.cyl(x,y,G,G+h,.09,.06,st,6,False);X,Y=x+arm[0],y+arm[1]
    if arm!=(0,0):A.beam((x,y,G+h),(X,Y,G+h+.25),.04,st)
    if MODE!='day':A.cyl(X,Y,G+h+.0,G+h+.22,r,r*.7,(1,1,1,0),8,m=EMIT,w1=(*[q*g for q in c],1));light(X,Y,G+h-.25,c,e)
    else:A.cyl(X,Y,G+h,G+h+.22,r,r*.7,(.3,.3,.3,1.),8)

def tree_mesh(name,seed,m,H=15.,twigs=True,vase=.5):
    r=np.random.default_rng(seed);S=[]
    def br(p,d,L,rad,lv):
        n=3 if lv<2 else 2;q=p.copy();pts=[q]
        for i in range(n):
            d=d+r.normal(0,.13+.05*lv,3)+np.array([0,0,.10 if lv<3 else -.02]);d/=np.linalg.norm(d);q=q+d*L/n;pts.append(q)
        for i in range(n):S.append((pts[i],pts[i+1],rad*(1-.55*i/n),rad*(1-.55*(i+1)/n)))
        if lv>=4:return
        nc=[int(r.integers(6,9)),int(r.integers(5,8)),int(r.integers(5,7)),5][lv]
        for c in range(nc):
            f=(.42 if lv==0 else .25)+(.58 if lv==0 else .75)*(c+r.random())/nc;f=min(f,.999);k=min(int(f*n),n-1);b=pts[k]+(pts[k+1]-pts[k])*(f*n-k)
            a=r.uniform(0,2*np.pi);sp=r.uniform(.55,1.05)*(1.15 if lv else vase*2);u=np.cross(d,[.3,.5,.8]);u/=np.linalg.norm(u);w=np.cross(d,u);e=d+(u*np.cos(a)+w*np.sin(a))*sp;e/=np.linalg.norm(e)
            br(b,e,L*r.uniform(.5,.75)*(1.05 if lv==0 else .9),max(rad*.5,.011),lv+1)
    br(np.zeros(3),np.array([r.normal(0,.05),r.normal(0,.05),1.]),H*.52,H*.021,0)
    a=np.array([s[0] for s in S]);b=np.array([s[1] for s in S]);ra=np.array([s[2] for s in S])[:,None];rb=np.array([s[3] for s in S])[:,None]
    d=b-a;d/=np.linalg.norm(d,axis=1)[:,None];u=np.cross(d,[.31,.52,.79]);u/=np.linalg.norm(u,axis=1)[:,None];w=np.cross(d,u);Q=[]
    for k in range(3):
        t0,t1=k*2.0944,(k+1)*2.0944;e0,e1=u*math.cos(t0)+w*math.sin(t0),u*math.cos(t1)+w*math.sin(t1);Q.append(np.stack([a+e0*ra,a+e1*ra,b+e1*rb,b+e0*rb],1))
    P=np.concatenate(Q).astype(np.float32);n=len(P);me=bpy.data.meshes.new(name);me.vertices.add(n*4);me.vertices.foreach_set('co',P.ravel());me.loops.add(n*4);me.loops.foreach_set('vertex_index',np.arange(n*4,dtype=np.int32));me.polygons.add(n);me.polygons.foreach_set('loop_start',np.arange(0,n*4,4,dtype=np.int32));me.update(calc_edges=True);me.materials.append(m);return me

PX0,PX1,PY0,PY1=-1008.,-212.,-1380.,2100.;PR=.5
def ell(X,Y,cx,cy,a,b,rot=0):
    c,s=math.cos(rot),math.sin(rot);x,y=X-cx,Y-cy;return ((x*c+y*s)/a)**2+((-x*s+y*c)/b)**2
def wob(X,Y):return .16*np.sin(X*.047+Y*.031)+.13*np.sin(X*.019-Y*.063+1)+.08*np.sin(X*.13+2)+.08*np.sin(Y*.11)
def lakef(X,Y):
    w=wob(X,Y);f=np.minimum.reduce([ell(X,Y,-770,-190,125,60,.2),ell(X,Y,-880,-30,48,120,.15),ell(X,Y,-640,-120,85,38,-.3),ell(X,Y,-560,-215,60,45),ell(X,Y,-285,-115,28,58),ell(X,Y,-585,318,85,20,.1),ell(X,Y,-600,1230,270,330)]);return f+w-1
def lawnf(X,Y):return np.minimum.reduce([ell(X,Y,-585,500,95,140),ell(X,Y,-790,-640,115,120),ell(X,Y,-470,40,40,60),ell(X,Y,-900,620,40,90),ell(X,Y,-420,-420,45,60)])+wob(X,Y)*.6-1
def park(c,mtree):
    w,h=int((PX1-PX0)/PR),int((PY1-PY0)/PR);M=np.zeros((h,w,4),np.float32);M[...,3]=1;ways=[]
    def way(P,wd,ch,lampstep,cl):
        P=np.array(P,float);t=np.linspace(0,len(P)-1,int(np.linalg.norm(np.diff(P,axis=0),axis=1).sum()/2)+2);i=np.minimum(t.astype(int),len(P)-2);f=(t-i)[:,None]
        g=lambda k:P[np.clip(k,0,len(P)-1)];a,b,cc,d=g(i-1),g(i),g(i+1),g(i+2);Q=.5*((2*b)+(cc-a)*f+(2*a-5*b+4*cc-d)*f**2+(3*b-a-3*cc+d)*f**3)
        for x,y in Q:
            q=int(wd/PR)+3;ix,iy=int((x-PX0)/PR),int((y-PY0)/PR);x0,x1,y0,y1=max(ix-q,0),min(ix+q,w),max(iy-q,0),min(iy+q,h)
            if x1<=x0 or y1<=y0:continue
            Y,X=np.mgrid[y0:y1,x0:x1];e=np.hypot(X*PR+PX0-x,Y*PR+PY0-y);M[y0:y1,x0:x1,ch]=np.maximum(M[y0:y1,x0:x1,ch],np.clip((wd/2-e)/.8+.5,0,1))
        ways.append((Q,wd));D=0;last=None
        for k in range(1,len(Q)):
            D+=np.linalg.norm(Q[k]-Q[k-1])
            if lampstep and D>lampstep:
                D=U(-6,6);d=Q[k]-Q[k-1];nn=np.array([-d[1],d[0]])/(np.linalg.norm(d)+1e-6)*(wd/2+1.2)*pick(-1,1);x,y=Q[k]+nn
                if x>-.6*abs(y)*.15 or not(PX0<x<PX1) or lakef(x,y)<.05 or abs(y)>1500:continue
                PL.append((x,y));lamp(x,y,6.2,U(300,520),cl if R.random()<.8 else pick(SOD,(.92,.96,1)),r=.30,g=U(14,26))
        return Q
    E=way([(-300,-1380),(-330,-1000),(-290,-700),(-340,-420),(-318,-150),(-300,100),(-345,350),(-330,700),(-300,1000),(-290,1500),(-330,2100)],10,0,42,LED)
    W=way([(-900,-1380),(-930,-1000),(-905,-700),(-925,-400),(-955,-250),(-950,0),(-930,180),(-945,420),(-905,700),(-930,1000),(-940,1500),(-900,2100)],10,0,42,LED)
    X72=way([(-340,-420),(-430,-345),(-520,-320),(-640,-300),(-760,-318),(-860,-330),(-930,-390)],10,0,34,LED)
    for y,k in((800,30),(265,24),(-890,30)):way([(PX1,y),(-400,y+k),(-600,y-k),(-800,y+k*.6),(PX0,y)],9,0,55,SOD)
    for i in range(46):
        x,y=U(-960,-250),U(-1100,1100);P=[(x,y)];a=U(0,6.3)
        for _ in range(int(R.integers(3,8))):a+=U(-.8,.8);x+=math.cos(a)*65;y+=math.sin(a)*65;P.append((x,y))
        way(P,U(2.6,4.2),1,U(36,52),LED)
    way([(-990,-900),(-985,-300),(-992,0),(-984,300),(-992,900)],3.5,1,38,LED);way([(-228,-900),(-222,-300),(-228,0),(-222,300),(-228,900)],3.5,1,38,LED)
    yy=(np.arange(h)+.5)*PR+PY0;xx=(np.arange(w)+.5)*PR+PX0;X,Y=np.meshgrid(xx,yy);lk=np.clip(-lakef(X,Y)*18+.5,0,1).astype(np.float32);M[...,2]=lk;M[...,:2]*=(1-lk)[...,None]
    img=bpy.data.images.new('ext_parkmap',w,h,alpha=False,float_buffer=True);img.colorspace_settings.name='Non-Color';img.pixels.foreach_set(M.ravel())

    nx,ny=160,696;gx=np.linspace(PX0,PX1,nx+1);gy=np.linspace(PY0,PY1,ny+1);GX,GY=np.meshgrid(gx,gy)
    def hgt(X,Y):return np.where(lakef(X,Y)<.12,-1.2,np.clip(lakef(X,Y),0,1)*(2.2*np.sin(X*.017+Y*.011)+1.8*np.sin(Y*.023-X*.009+2)+1.0*np.sin(X*.06)*np.sin(Y*.05)+1.5))
    Z=G+hgt(GX,GY);v=np.stack([GX,GY,Z],-1).reshape(-1,3);k=(np.arange(ny)[:,None]*(nx+1)+np.arange(nx)[None]).ravel();f=np.stack([k,k+1,k+nx+2,k+nx+1],1)
    me=bpy.data.meshes.new('ext_park');me.from_pydata(v.tolist(),[],f.tolist());l=me.uv_layers.new(name='uv');uv=np.stack([(v[:,0]-PX0)/(PX1-PX0),(v[:,1]-PY0)/(PY1-PY0)],1)[f.ravel()];l.data.foreach_set('uv',uv.astype(np.float32).ravel());me.polygons.foreach_set('use_smooth',np.ones(len(f),bool))
    me.materials.append(mat_park(img));o=bpy.data.objects.new('ext_park',me);c.objects.link(o)

    tm=[tree_mesh(f'ext_tree{i}',90+i,mtree,H=a,vase=b) for i,(a,b) in enumerate(((16,.5),(18,.38),(13,.7),(15,.45),(11,.75),(19,.55)))]
    n=0;N=46000;xs=R.uniform(PX0+3,PX1-3,N);ys=R.uniform(-1370,1900,N);cl=.5+.5*np.sin(xs*.021+1.3*np.sin(ys*.017))*np.sin(ys*.019+xs*.006)
    ok=(lakef(xs,ys)>.10)&((lawnf(xs,ys)>0)|(R.random(N)<.02))&(R.random(N)<.45+.6*cl)&(-xs>.10*np.abs(ys))&~((xs>-345)&(ys>325)&(ys<665))
    ix=((xs-PX0)/PR).astype(int);iy=((ys-PY0)/PR).astype(int);ok&=(M[iy,ix,0]+M[iy,ix,1])<.1
    ok&=(R.random(N)<np.clip(1.6-np.hypot(xs,ys)/1500,.25,1))
    hh=hgt(xs,ys)
    for a,b in PL:ok&=~((np.abs(ys-b)<5)&(xs>a-4)&(xs<a+30))
    for x,y,z in zip(xs[ok],ys[ok],hh[ok]):
        k=int(R.integers(6));s=U(.7,1.3);r3=(U(-.05,.05),U(-.05,.05),U(0,6.3));TR.append((k,x,y,G+z-.1,*r3,s*U(.9,1.15),s*U(.9,1.15),s));n+=1
    print('trees',n)
    for x,y in [(U(-960,-400),U(-700,700)) for _ in range(60)]:
        if lakef(x,y)>.15:s=U(2,7);z=G+float(hgt(np.array(x),np.array(y)));A.box(x-s,x+s,y-s*.7,y+s*.7,z-1,z+s*.35,(.12,.115,.11,.72),yaw=U(0,3),taper=s*.28)
    WAYS.update(E=E,W=W,X=X72)
    return tm
def run_lights(X72,W):
    if 1:
        Q=np.concatenate([X72,W[(W[:,1]>-400)&(W[:,1]<60)]])
        for x,y in Q[::4]:
            e=U(5,13);x+=U(-.5,.5);A.cyl(x,y+6,G+4.6,G+5.0,.24,.24,(1,1,1,0),6,m=EMIT,w1=(e,e*.93,e*.82,1))
        for x,y in Q[::9]:light(x,y+5,G+6,(1,.93,.82),420)
        cs=[(1,.85,.6),(.6,.8,1),(.3,1,.4),(1,.3,.7),(1,1,1),(1,.2,.1)]
        for x,y in X72[R.integers(0,len(X72),2600)]:
            a,b=x+R.normal(0,5),y+R.normal(0,4.5);z=G+3+U(.8,1.9);q=cs[int(R.integers(6))];e=U(.5,4);A.box(a-.09,a+.09,b-.09,b+.09,z,z+.18,(1,1,1,0),m=EMIT,w1=(*[k*e for k in q],1))

def streets(tm,c):
    slush=(.13,.125,.125,.60);A.q([[(-3500,-4500,G-.3),(60,-4500,G-.3),(60,3500,G-.3),(-3500,3500,G-.3)]],(.12,.12,.12,.75))
    def road(x0,x1,y0,y1,along,walk=3.6):
        A.q([[(x0,y0,G),(x1,y0,G),(x1,y1,G),(x0,y1,G)]],slush)
        if along=='y':
            for a,b in((x0-walk,x0),(x1,x1+walk)):A.box(a,b,y0,y1,G-.2,G+.16,(.28,.27,.26,.9))
            for q in np.arange(x0+3.2,x1-3,3.1):
                ed=np.arange(y0,y1+1,14.);o=U(-.3,.3)+.35*np.sin(ed*.021+q)+R.normal(0,.10,len(ed));wd=U(.7,1.5);c0=U(.15,.26)
                A.q([[(q+o[i],ed[i],G+.012),(q+o[i]+wd,ed[i],G+.012),(q+o[i+1]+wd,ed[i+1],G+.012),(q+o[i+1],ed[i+1],G+.012)] for i in range(len(ed)-1)],(c0,c0*.97,c0*.96,.17))
        else:
            for a,b in((y0-walk,y0),(y1,y1+walk)):A.box(x0,x1-(.05 if x1<-40 else 4.6),a,b,G-.2,G+.13,(.28,.27,.26,.9))
            for q in(y0+3.2,y0+4.9,y1-4.3):A.q([[(x0,q,G+.012),(x1,q,G+.012),(x1,q+.6,G+.012),(x0,q+.6,G+.012)]],(.21,.20,.195,.17))
    road(-33,-18,-1500,1500,'y',4.5);road(-208,-192,-1500,1500,'y',4.0);road(-1034,-1016,-1500,2000,'y',4.0)
    for s in range(60,95):
        y=YS(s)
        if -1300<y<1300:road(-192,-33,y-5,y+5,'x')
        if abs(y)<750:
            for x in np.arange(-180,-40,31):
                lamp(x,y+(6.2 if int(x)%2 else -6.2),9,U(110,190),SOD if R.random()<.6 else LED,arm=(0,-2 if int(x)%2 else 2))
            for x in np.arange(-186,-40,6.1):
                for q in(-3.9,3.9):
                    if R.random()<.8:car(x+U(-.3,.3),y+q,'x')
            for x in np.arange(-170,-45,12):
                for q in(-6.6,6.6):
                    if R.random()<.6:i=int(R.integers(6));k=U(.4,.62);TR.append((i,x+U(-2,2),y+q,G,0,0,U(0,6),k,k,k))
    for y in np.arange(-1200,1200,30.):
        for x,a in((-17,-2.4),(-34,2.4)):lamp(x,y+U(-2,2),9.5,U(150,230),SOD if R.random()<.55 else LED,arm=(a,0))
        lamp(-209,y,9,260,SOD,arm=(2.2,0));lamp(-1015,y,9,300,SOD,arm=(-2.2,0),g=14)
        if R.random()<.8:car(-19.3,y+U(-3,3),'y')
        for x in(-31.6,-206.7,-193.3,-1032.5,-1017.5):
            for q in(-7,0,7,14):
                if R.random()<.7:car(x,y+q,'y')
    for x,n in((-24,7),(-27.5,6),(-200,8),(-1025,12)):
        for _ in range(n):car(x+U(-.5,.5),U(-900,900),'y',1 if x>-100 else -1,.35)
    for s in range(66,90):
        for X in(-33.5,-191.5,-1034.5):
            y=YS(s)+5.5;A.cyl(X,y,G,G+4.2,.07,.07,(.05,.05,.04,.5),6);q=pick((.1,1,.45),(1,.08,.04))
            if MODE!='day':A.box(X-.2,X+.2,y-.2,y+.2,G+3.6,G+3.95,(1,1,1,0),m=EMIT,w1=(*[k*5 for k in q],1))
    A.box(-213,-212.3,-1380,2000,G,G+1.3,(.20,.19,.18,1.))
def shops(y0,y1):
    """render script"""
    y=y0+.6
    while y<y1-3:
        w=min(U(4,9),y1-y-.4);c=np.array(pick((1,.86,.66),(1,.78,.5),(.95,.97,1),(1,.70,.38)))*U(.7,2.4)
        if R.random()<.85 and MODE!='day':
            with alt():A.q([[(-37.45,y+.3,G+.6),(-37.45,y+w-.3,G+.6),(-37.45,y+w-.3,G+3.5),(-37.45,y+.3,G+3.5)]],(0,0,0,0),GLASS,w1=(*c*2.2,1),w2=(0,0,0,R.random()),w3=(w,2.9,0,.9));light(-36.3,y+w/2,G+2.4,tuple(c/c.max()),U(12,38),.6)
        A.box(-37.5,-36.4,y+.2,y+w-.2,G+3.7,G+3.9,(*pick((.03,.03,.03),(.05,.09,.06),(.10,.02,.02),(.3,.28,.24)),.95));y+=w
def near_blocks():
    for s in range(67,87):
        ya,yb=YS(s)+8.8,YS(s+1)-8.8;near=abs((ya+yb)/2)<330;ym=(ya+yb)/2

        y=ya
        while y<yb-5:
            tall=R.random()<.30;w=U(19,31) if tall else U(8,16)
            if yb-(y+w)<7:w=yb-y
            d=U(22,30)
            if tall and abs(ym)<900:apartment(-38-d,-38,y,y+w-.05,int(R.integers(11,16)),near)
            else:
                fl=int(R.integers(4,7));st=style(pick(RED,BUFF,LIME,GREY,BROWN,WHITE),near,lit=U(.1,.3));z=G+fl*st['fh']+1;mass(-38-d,-38,y,y+w-.05,G,z,st,dict(st,blank=.85));clutter(-38-d,-38,y,y+w-.05,z,st,near)
                if R.random()<.3 and near:fire_escape(-38+.02,y+U(1,max(1.1,w-5)),G+4,z,st['fh'])
            if near:shops(y,y+w)
            y+=w

        for front,a,b in((-1,ya,ya+U(17,20)),(1,yb-U(17,20),yb)):
            x=-69.
            while x>-146:
                w=U(5.2,7.6)
                if R.random()<.07 and x>-125:w=U(14,19);apartment(x-w,x-.05,a,b,int(R.integers(8,13)),near)
                else:townhouse(x-w,x-.05,a,b,front,near)
                x-=w
        for x in np.arange(-145,-70,6.4):(R.random()<.7) and A.box(x,x+.2,ya+U(18,25),yb-U(18,25),G,G+U(1.6,2.4),(*pick((.14,.09,.07),(.2,.17,.13),(.24,.23,.22)),1.))
        A.box(-146,-70,ym-.15,ym+.15,G,G+2.5,(.15,.10,.08,1.))
        for x in np.arange(-143,-72,6.4):
            for a,b in((ya+18,ya+18+U(2,6)),(yb-18-U(2,6),yb-18)):
                if R.random()<.6:h=U(3.2,8);A.box(x,x+U(3.5,6),a,b,G,G+h,(*pick(RED,TAN,BROWN,GREY),.9))
            if near and R.random()<.92:i=int(R.integers(6));k=U(.55,1.);TR.append((i,x+2,ym+U(-7,7),G,0,0,U(0,6),k,k,k))
            if near and R.random()<.2 and MODE!='day':
                with alt():light(x+3,ym+pick(-9,9),G+3,(1,.7,.4),U(10,40))

        two=R.random()<.6 or s in(75,76,77);xs=-187.5
        for a,b in(((ya,ym-.4),(ym+.4,yb)) if two else ((ya,yb),)):
            lowk=(s,a==ya);fix={(76,True):10,(76,False):6,(75,True):12,(75,False):9,(77,True):8,(77,False):14,(74,False):13}.get(lowk)
            if fix==6 or (fix is None and R.random()<.14):st=style(LIME,near,wh=2.3,fh=4.2,ww=1.4);mass(xs,-152,a,b,G,G+18,st,cornice=1.);clutter(xs,-152,a,b,G+18,st,near)
            else:apartment(xs,xs+U(29,37),a,b,fix or int(R.integers(11,17)),near,col=pick(LIME,LIME,BUFF,TAN,TAN,GREY))
def tower(x0,x1,y0,y1,z,h,s,top):
    w=min(x1-x0,y1-y0);mass(x0,x1,y0,y1,z,z+h,s,cornice=.5);z+=h;cx,cy=(x0+x1)/2,(y0+y1)/2;t=(*s['trim'],.8)
    if top=='temple':
        A.box(cx-w*.36,cx+w*.36,cy-w*.36,cy+w*.36,z,z+6,t);A.cyl(cx,cy,z+6,z+8,w*.31,w*.31,t,16)
        for a in np.linspace(0,2*np.pi,11)[:-1]:A.cyl(cx+w*.25*math.cos(a),cy+w*.25*math.sin(a),z+8,z+14,.4,.4,t,6)
        A.cyl(cx,cy,z+8,z+14,w*.13,w*.13,t,10);A.cyl(cx,cy,z+14,z+15.2,w*.32,w*.30,t,16);A.cyl(cx,cy,z+15.2,z+19,w*.22,.5,(.16,.24,.20,.5),14);A.cyl(cx,cy,z+19,z+23,.35,.1,t,6);H=z+23
        if MODE!='day':light(cx+w*.5,cy,z+7.5,(1,.72,.42),900);
    elif top=='pyramid':A.box(cx-w*.42,cx+w*.42,cy-w*.42,cy+w*.42,z,z+4,t);A.box(cx-w*.42,cx+w*.42,cy-w*.42,cy+w*.42,z+4,z+13,(.13,.17,.14,.7),taper=w*.36);A.cyl(cx,cy,z+13,z+18,.4,.08,t,6);H=z+18
    elif top=='deco':
        for i in range(4):q=w*(.44-.1*i);A.box(cx-q,cx+q,cy-q,cy+q,z+i*2.6,z+(i+1)*2.6,t)
        H=z+10.4
        for q in(-.3,0,.3):A.box(cx+w*.38,cx+w*.5,cy+q*w-.5,cy+q*w+.5,z,z+5,t)
    else:clutter(x0,x1,y0,y1,z,s,False);H=z+6
    if MODE!='day' and top!='flat':A.cyl(cx,cy,H,H+.7,.35,.35,(1,1,1,0),6,m=EMIT,w1=(7,.25,.12,1))
def cpw():
    x1=-1040.
    def S(c,**k):return style(c,False,**{**dict(lit=U(.18,.33),bw=U(2.8,3.7),ww=U(1.3,1.65),wh=U(1.7,2.0),rec=.3,gain=U(1.2,2.3)),**k})
    done=set()
    def twin(s,c,h,tw,th,top,span=1):
        ya,yb=YS(s)+9,YS(s+span)-9;st=S(c);mass(x1-52,x1,ya,yb,G,G+h,st,cornice=.8);z=G+h
        mass(x1-46,x1-4,ya+3,yb-3,z,z+7,st,cornice=.4);z+=7
        for a in(ya+4,yb-4-tw):tower(x1-10-tw,x1-8,a,a+tw,z,th,st,top)
        clutter(x1-44,x1-8,ya+tw+7,yb-tw-7,z,st,False);done.update(range(s,s+span))
    twin(74,TAN,56,15,40,'temple');twin(71,BUFF,58,14,38,'deco');twin(62,BUFF,60,14,36,'deco');twin(90,TAN,56,14,42,'pyramid')
    ya,yb=YS(81)+9,YS(82)-9;st=S(TAN);mass(x1-55,x1,ya,yb,G,G+66,st,cornice=.8);z=G+66;tower(x1-18,x1-3,ya+2,ya+17,z,14,st,'pyramid');tower(x1-18,x1-3,yb-17,yb-2,z,14,st,'pyramid');tower(x1-52,x1-37,yb-17,yb-2,z,16,st,'pyramid');done.add(81)
    ya,yb=YS(72)+9,YS(73)-9;st=S(BUFF,fh=4.2,wh=2.4,bw=3.4);mass(x1-55,x1,ya,yb,G,G+27,st,cornice=.8)
    A.box(x1-54,x1-1,ya+1,yb-1,G+27,G+39,(.10,.10,.095,.45),taper=7)
    for y in np.linspace(ya+4,yb-4,6):A.box(x1-9,x1-2,y-1.7,y+1.7,G+27,G+33,(*BUFF,.5));A.box(x1-10,x1-1.8,y-1.9,y+1.9,G+33,G+36,(.10,.10,.095,.6),taper=1.6);A.box(x1-12,x1-10.5,y+3.5,y+5.5,G+36,G+43,(*RED,1.))
    done.add(72)
    ya,yb=YS(77)+9,YS(81)-9;st=S(BROWN,fh=6.5,wh=3.6,ww=2.2,bw=6,lit=.05);mass(x1-120,x1-22,ya+10,yb-10,G,G+25,st,cornice=1.);ym=(ya+yb)/2;A.box(x1-40,x1-12,ym-22,ym+22,G,G+31,(*LIME,.9));A.box(x1-12,x1-11.8,ym-8,ym+8,G+3,G+23,(.05,.045,.04,0));A.box(x1-12,x1-10.5,ym-22,ym+22,G+25.5,G+27,(*LIME,1.))
    for q in(-20.5,-15,-10,10,15,20.5):A.cyl(x1-10,ym+q,G+3,G+24,1.0,.85,(*LIME,.5),8);A.box(x1-11.2,x1-8.8,ym+q-1.4,ym+q+1.4,G+24,G+25.5,(*LIME,1.))
    for q in(-6.5,0,6.5):A.box(x1-12,x1-11.5,ym+q-.4,ym+q+.4,G+3,G+23,(*[c*.6 for c in LIME],0))
    A.box(x1-12,x1-3,ym-24,ym+24,G,G+2.6,(*LIME,1.))    ;A.box(x1-39,x1-16,ya+12,ya+30,G+25,G+36,(.12,.09,.08,.6),taper=6);A.box(x1-39,x1-16,yb-30,yb-12,G+25,G+36,(.12,.09,.08,.6),taper=6)
    for q in(-14,0,14):
        if MODE!='day':light(x1-6,(ya+yb)/2+q,G+4,(1,.75,.45),420)
    done.update(range(77,81))
    for s in range(60,98):
        if s in done:continue
        ya,yb=YS(s)+9,YS(s+1)-9;n=int(R.choice([1,2,2,3]));e=np.linspace(ya,yb,n+1)
        for a,b in zip(e[:-1],e[1:]):
            fl=int(R.choice([9,13,15,16,17,19,22,28],p=[.12,.14,.22,.18,.14,.1,.06,.04]));st=S(pick(TAN,BUFF,LIME,TAN,RED,GREY,WHITE,BUFF));apartment(x1-U(30,50),x1-U(0,1.5),a,b-.1,fl,False,st=st)

    for _ in range(330):
        x,y=U(-2250,-1110),U(-1700,2300)
        if -x<.09*abs(y):continue
        fl=int(np.clip(R.lognormal(2.2,.55),4,44));w,d=U(16,34),U(16,30);st=S(pick(TAN,BUFF,RED,GREY,WHITE,BROWN),lit=U(.08,.25),bw=U(3,4.5));mass(x-d,x,y,y+w,G,G+fl*3.1,st,cornice=0)
        if fl>7:clutter(x-d,x,y,y+w,G+fl*3.1,st,False)
        if fl>26 and MODE!='day':A.cyl(x-d/2,y+w/2,G+fl*3.1+8,G+fl*3.1+8.8,.4,.4,(1,1,1,0),6,m=EMIT,w1=(7,.25,.12,1))
def midtown():
    """render script"""
    gl=(.07,.085,.10)
    def sup(x,y,w,d,h,c=gl,lit=.16,top=None):
        st=style(c,False,bw=3.2,ww=2.5,wh=2.7,fh=4.,sill=.5,rec=.08,lit=lit,pier=False,band=99,pair=False,gain=1.2);st['trim']=c;n=int(R.integers(1,4));z=G
        for i in range(n):q=1-.13*i;hh=h/n;mass(x-w/2*q,x+w/2*q,y-d/2*q,y+d/2*q,z,z+hh,st,cornice=0,roof=i==n-1);z+=hh
        if MODE!='day':
            with alt():A.box(x-w*.2,x+w*.2,y+d*.36,y+d*.37,z-6,z+1,(1,1,1,0),m=EMIT,w1=(*np.array(pick((1,.8,.55),(.8,.9,1),(1,.6,.3)))*U(.4,1.4),1));A.cyl(x,y,z+3,z+4.4,.6,.6,(1,1,1,0),6,m=EMIT,w1=(8,.3,.15,1))
    for a in((-640,-1520,24,30,472),(-470,-1530,18,26,435),(-540,-1560,26,40,306),(-690,-1440,24,40,290,LIME),(-905,-1500,34,40,229),(-955,-1505,34,40,229),(-300,-1560,30,34,240),(-380,-1660,34,40,215)):sup(*a)
    for _ in range(170):
        x,y=U(-1500,-140),U(-3400,-1420)
        if -x<.085*abs(y):continue
        sup(x,y,U(20,48),U(20,48),float(np.clip(R.lognormal(4.55,.45),35,300)),pick(gl,GREY,LIME,BUFF,DKBR,gl),U(.05,.22))
    for s in np.arange(-1000,-215,31.):st=style(pick(LIME,BUFF,TAN),False,lit=.2);h=U(45,110);mass(s,s+30.5,-1435,-1400,G,G+h,st);clutter(s,s+30.5,-1435,-1400,G+h,st,False)
def hotel_and_met():
    st=style(BUFF,True,lit=.2);mass(-5.5,3,-12,46,G,G+52,st,cornice=.5)
    s=style(LIME,False,fh=7,wh=3.4,ww=1.8,bw=6,lit=.05);mass(-345,-222,335,655,G,G+21,s,cornice=1.2)
    for _ in range(14):x,y=U(-340,-245),U(345,630);A.box(x,x+U(8,20),y,y+U(8,24),G+21,G+21+U(2,6),(*pick(LIME,GREY),.8),taper=1.5)

def _gn(o,name):
    g=bpy.data.node_groups.new(name,'GeometryNodeTree');g.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');g.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    i=g.nodes.new('NodeGroupInput');u=g.nodes.new('NodeGroupOutput');m=o.modifiers.new(name,'NODES');m.node_group=g;return g,i.outputs[0],u.inputs[0]
def _na(g,name,vec=False):
    n=g.nodes.new('GeometryNodeInputNamedAttribute');n.data_type='FLOAT_VECTOR' if vec else 'FLOAT';n.inputs[0].default_value=name;k=next(x for x in n.outputs if x.enabled and x.name=='Attribute');return xyz(g,k) if vec else V(g,k)
def _comb(g,*a):
    n=g.nodes.new('ShaderNodeCombineXYZ')
    for i,x in enumerate(a):
        if isinstance(x,V):g.links.new(x.k,n.inputs[i])
        else:n.inputs[i].default_value=x
    return n.outputs[0]
def _time(g,f0):
    n=g.nodes.new('GeometryNodeInputSceneTime');return (V(g,n.outputs['Frame'])-f0)/30.0
def _pts(name,P,coll_,**at):
    me=bpy.data.meshes.new(name);me.vertices.add(len(P));me.vertices.foreach_set('co',np.asarray(P,np.float32).ravel())
    for k,d in at.items():
        d=np.asarray(d,np.float32);v=d.ndim==2;a=me.attributes.new(k,'FLOAT_VECTOR' if v else 'FLOAT','POINT');a.data.foreach_set('vector' if v else 'value',d.ravel())
    o=bpy.data.objects.new(name,me);coll_.objects.link(o);return o
def _a(t,n,o):
    a=t.nodes.new('ShaderNodeAttribute');a.attribute_name=n;return a.outputs[o]
def _faces(me,F):
    n=len(F);me.loops.add(n*4);me.loops.foreach_set('vertex_index',F.astype(np.int32).ravel());me.polygons.add(n);me.polygons.foreach_set('loop_start',np.arange(0,n*4,4,dtype=np.int32));me.update(calc_edges=True)
def _east():
    """render script"""
    for x0 in(38,92,150,215,290):
        y=-420.
        while y<420:
            w=U(17,34)
            if not(x0<60 and abs(y+w/2)<30):apartment(x0,x0+U(22,34),y,y+w-.6,int(np.clip(R.normal(15 if x0<200 else 21,6),5,38)),False)
            y+=w+(14 if R.random()<.25 else 0)
def instances(c,tm):
    a=np.array(TR,float)
    for k in range(6):
        b=a[a[:,0]==k];t=bpy.data.objects.new(f'ext_treesrc{k}',tm[k]);c.objects.link(t);t.hide_render=t.hide_viewport=True;t.location=(0,0,-400)
        o=_pts(f'ext_trees{k}',b[:,1:4],c,ro=b[:,4:7],sc=b[:,7:10]);g,gi,go=_gn(o,f'ext_trees{k}')
        m=g.nodes.new('GeometryNodeMeshToPoints');g.links.new(gi,m.inputs[0]);ip=g.nodes.new('GeometryNodeInstanceOnPoints');g.links.new(m.outputs[0],ip.inputs['Points'])
        oi=g.nodes.new('GeometryNodeObjectInfo');oi.inputs['Object'].default_value=t;oi.inputs['As Instance'].default_value=True;g.links.new(oi.outputs['Geometry'],ip.inputs['Instance'])
        e=g.nodes.new('FunctionNodeEulerToRotation');ro=_na(g,'ro',1);sc=_na(g,'sc',1);g.links.new(_comb(g,*ro),e.inputs[0]);g.links.new(e.outputs[0],ip.inputs['Rotation']);g.links.new(_comb(g,*sc),ip.inputs['Scale']);g.links.new(ip.outputs[0],go)
def build(c,extra=None):
    global A,MODE,R,RL;MODE='nye';R=np.random.default_rng(2876);RL=np.random.default_rng(99);LIGHTS.clear();PL.clear();TR.clear();A=Acc()
    tm=park(c,mat_tree());TM[:]=tm;streets(tm,c);near_blocks();cpw();midtown();hotel_and_met()
    for x,y,z in((-60,-70,-60),(-95,30,-72),(-165,60,-38),(-130,-130,-70),(-172,-180,-40)):steam(x,y,z,U(10,17))
    ms=[mat_city(),mat_glass('nye'),mat_emit(),mat_steam((.07,.055,.056))]
    if extra:extra()
    A.make('ext_city',ms,c);instances(c,tm);ld={};n=0
    for x,y,z,col,e,r in LIGHTS:
        if abs(y)>900 or x<-1200:continue
        k=(tuple(round(q,1) for q in col),round(math.log(e)*3),r);n+=1
        if k not in ld:l=bpy.data.lights.new('ext_l','POINT');l.color=col;l.energy=e*2.4;l.shadow_soft_size=r;ld[k]=l
        o=bpy.data.objects.new('ext_l',ld[k]);o.location=(x,y,z);c.objects.link(o)
    print('city lights',n);return ms
