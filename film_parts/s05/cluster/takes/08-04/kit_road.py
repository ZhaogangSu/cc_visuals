"""render script"""
import bpy,math,os,sys,random
import numpy as np
from mathutils import Vector,Matrix,Euler,noise as MN
try: HERE=os.path.dirname(os.path.abspath(__file__))
except NameError: HERE='/home/user/vrcg/s05/脚本/kit08'
def _find():
    d=HERE
    for _ in range(6):
        for p in(d+'/sets/kit08_road.blend',d+'/cluster/sets/kit08_road.blend'):
            if os.path.isdir(os.path.dirname(p)): return os.path.abspath(p)
        d=os.path.dirname(d)
BLEND=_find(); O=bpy.data.objects; PI=math.pi; TAU=2*PI

def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def pn(X,Y,lam,seed,per=(12,12),ly=None):
    """render script"""
    fx=max(1,round(per[0]/lam)); fy=max(1,round(per[1]/(ly or lam))); r=np.random.default_rng(seed); a=r.random((fy,fx))*TAU; gx=np.cos(a).astype('f4'); gy=np.sin(a).astype('f4')
    u=X*fx/per[0]; v=Y*fy/per[1]; i=np.floor(u).astype('i8'); j=np.floor(v).astype('i8'); u=(u-i); v=(v-j); i%=fx; j%=fy; i1=(i+1)%fx; j1=(j+1)%fy
    d=lambda jj,ii,uu,vv:gx[jj,ii]*uu+gy[jj,ii]*vv; s=u*u*u*(u*(u*6-15)+10); t=v*v*v*(v*(v*6-15)+10)
    p=d(j,i,u,v); q=d(j,i1,u-1,v); k=d(j1,i,u,v-1); l=d(j1,i1,u-1,v-1); return 1.55*((p+(q-p)*s)+((k+(l-k)*s)-(p+(q-p)*s))*t)
def fb(X,Y,lam,oct,seed,per,g=.5,bil=False):
    s=0;a=1;n=0
    for k in range(oct):
        q=pn(X,Y,lam/2**k,seed*31+k,per); s=s+a*((1-2.2*np.abs(q)) if bil else q); n+=a; a*=g
    return s/n
def worley(X,Y,lam,seed,per):
    """render script"""
    fx=max(1,round(per[0]/lam)); fy=max(1,round(per[1]/lam)); r=np.random.default_rng(seed); px,py,pv=[r.random((fy,fx)).astype('f4') for _ in range(3)]
    u=X*fx/per[0]; v=Y*fy/per[1]; i=np.floor(u).astype('i8'); j=np.floor(v).astype('i8'); F=np.full(np.broadcast(X,Y).shape,9.);G=F.copy();ID=F*0
    for dj in(-1,0,1):
        for di in(-1,0,1):
            a=(i+di)%fx;b=(j+dj)%fy; d=np.hypot(i+di+px[b,a]-u,j+dj+py[b,a]-v); m=d<F; G=np.where(m,F,np.minimum(G,d)); ID=np.where(m,pv[b,a],ID); F=np.where(m,d,F)
    return F,G-F,ID
def coords(a,b,near,fine,coarse,grow=.045):
    """render script"""
    x=a;L=[a]
    while x<b-1e-6:
        d=min([max(0,abs(x-c)-r) for c,r in near] or [9e9]); x+=min(coarse,fine+grow*d); L.append(x)
    L=np.array(L); return a+(L-a)*(b-a)/(L[-1]-a)

class Track:
    def __init__(s,pts,w=.235,depth=1.,fresh=1.,s0=0,tf=None): s.tf=tf;s.p=np.asarray(pts,float);s.w=w;s.depth=depth;s.fresh=fresh;s.s0=s0
def wheel_track(poses,wx,wy,w=.235,depth=1.,fresh=1.,step=.09,frames=None):
    """render script"""
    P=[];Z=[]
    for i,(x,y,a) in enumerate(poses):
        q=(x+wx*math.cos(a)-wy*math.sin(a),y+wx*math.sin(a)+wy*math.cos(a))
        if not P or math.dist(P[-1],q)>step: P.append(q);Z.append(frames[i] if frames else 0)
    if len(P)<2: P.append((P[0][0]+.01,P[0][1]));Z.append(Z[0])
    return Track(P,w,depth,fresh,tf=Z if frames else None)
def lane_tracks(cx,y0,y1,per,seed,n=3,half=.80):
    """render script"""
    r=random.Random(seed);T=[]
    for k in range(n):
        off=r.gauss(0,.16) if k else 0; a1,a2=r.uniform(.05,.16),r.uniform(.02,.05); p1,p2=r.random()*TAU,r.random()*TAU; m1=max(1,round(per/r.uniform(9,14))); m2=max(1,round(per/r.uniform(4,6)))
        for sgn in(-1,1):
            ys=np.arange(y0-.4,y1+.45,.12); xs=cx+off+sgn*(half-.03*k)+a1*np.sin(TAU*m1*ys/per+p1)+a2*np.sin(TAU*m2*ys/per+p2); T.append(Track(np.stack([xs,ys],1),.225-.012*k,[1,.72,.55,.5][k],[1,.45,.25,.15][k]))
    return T
def cross_tracks(x0,x1,y0,y1,seed,half=.78):
    """render script"""
    r=random.Random(seed);T=[];ys=np.arange(y0-.4,y1+.45,.12);t=ss(y0+(y1-y0)*.1,y1-(y1-y0)*.1,ys);c=x0+(x1-x0)*t
    for sg in(-1,1): T.append(Track(np.stack([c+sg*half,ys],1),.215,.8,.5))
    return T
def stamp(xs,ys,T,R=.42):
    """render script"""
    ny,nx=len(ys),len(xs); S=np.zeros((ny,nx))
    for t in T:
        d=np.full((ny,nx),9.); s_=S*0; w_=S*0; L=t.s0
        for a,b in zip(t.p[:-1],t.p[1:]):
            e=b-a; l=math.hypot(*e)
            if l<1e-5: continue
            i0,i1=np.searchsorted(xs,(min(a[0],b[0])-R,max(a[0],b[0])+R)); j0,j1=np.searchsorted(ys,(min(a[1],b[1])-R,max(a[1],b[1])+R))
            if i1>i0 and j1>j0:
                e=e/l; u=xs[i0:i1][None]-a[0]; v=ys[j0:j1][:,None]-a[1]; q=u*e[0]+v*e[1]; c=np.clip(q,0,l); w=e[0]*v-e[1]*u; dd=np.hypot(u-c*e[0],v-c*e[1]); W=(slice(j0,j1),slice(i0,i1)); m=dd<d[W]
                d[W]=np.where(m,dd,d[W]); s_[W]=np.where(m,L+q,s_[W]); w_[W]=np.where(m,w,w_[W])
            L+=l
        yield t,d,s_,w_

def field(xs,ys,tracks=(),kerbs=((6.,1),),gaps=(),per=(12.,12.),seed=8,manholes=(),paint=(),patches=(),cracks=3,amount=1.,wetness=1.,sidewalk=.15,flat=False):
    """render script"""
    X=xs[None].astype('f4'); Y=ys[:,None].astype('f4'); sh=(len(ys),len(xs)); N=lambda lam,o,k,g=.5,b=False:fb(X,Y,lam,o,seed*101+k,per,g,b)
    big=N(2.4,3,1); mid=N(.7,3,2); lum=N(.20,3,3,.6,True); fin=N(.055,2,4,.6,True); wob=N(.33,2,5); wob2=N(.09,2,6)

    A=.0045*N(1.9,2,10)+.0018*N(.35,2,11); tone=1+.10*N(3.5,2,12); tar=np.zeros(sh); crk=np.full(sh,.2)
    for cx,cy,w,h,rot,tn,dz in patches:
        ca,sa=math.cos(rot),math.sin(rot); wx=X-cx+.012*wob; wy=Y-cy+.012*wob2; u=ca*wx+sa*wy; v=-sa*wx+ca*wy; e=np.maximum(np.abs(u)-w/2,np.abs(v)-h/2); ins=e<0
        tone=np.where(ins,tn,tone); A=A+np.where(ins,dz,0)+.003*np.exp(-(e/.03)**2); tar=np.maximum(tar,ss(.036,.022,np.abs(e+.004*wob))); crk=np.minimum(crk,np.abs(e+.012))
    r=random.Random(seed*7+1)
    CL=[]
    for k in range(cracks):
        lon=k%2==0; p=[r.uniform(xs[0]+.5,xs[-1]-1.2),ys[0]-.3] if lon else [xs[0]-.3,r.uniform(ys[0]+1,ys[-1]-1)]; P=[tuple(p)]; q0=p[0 if lon else 1]; a=0
        while p[1 if lon else 0]<(ys[-1] if lon else xs[-1])+.3:
            a+=r.gauss(0,.035)-.25*a; p[1 if lon else 0]+=.07; p[0 if lon else 1]+=a*.6+.02*(q0-p[0 if lon else 1]); P.append(tuple(p))
        CL.append((Track(P),r.random()<.55))
    for (t,d,_,_),(_,sealed) in zip(stamp(xs,ys,[c for c,_ in CL],.2),CL):
        crk=np.minimum(crk,d)
        if sealed: tar=np.maximum(tar,ss(.050,.036,d+.012*wob))
    A=A-.005*np.exp(-(crk/.035)**2)+.0025*tar

    isl=N(1.25,3,60,.62)+.55*big+.22*wob+.10*wob2; cov=ss(-.42,-.02,isl); rgh=ss(-.25,.45,N(.95,2,61)); F1,E1,ID=worley(X+.05*wob+.02*wob2,Y+.05*wob2,.17,seed+5,per); F5,E5,I5=worley(X+.02*wob2,Y+.02*wob,.062,seed+6,per)
    H=cov*(.026+.016*np.clip(isl,-.3,1.2)+.010*mid)+cov*rgh*(.030*np.clip(ID-.45,0,1)*ss(.70,.35,F1)+.012*(I5-.3)*ss(.7,.3,F5)+.007*lum)+cov*(1-rgh)*(.0035*lum+.0015*fin)-(1-cov)*.012+(1-cov)*.020*np.clip(I5-.80,0,1)/.2*ss(.45,.2,F5)
    pack=np.zeros(sh); S_=np.zeros(sh); W_=np.zeros(sh)+.5; Fr=np.zeros(sh); best=np.zeros(sh); ridge=np.zeros(sh)
    for t,d,s,w in stamp(xs,ys,tracks):
        hw=t.w/2; dj=d+.030*wob+.016*wob2+.012*lum*ss(hw*.7,hw,d); inn=ss(hw*1.18,hw*.80,dj)*t.depth; out=np.exp(-((dj-hw*1.62)/(hw*.50))**2)*t.depth
        film=.0025+.014*np.clip(.45*mid+.5*wob+.12,0,1)*(1.35-t.fresh); H=H*(1-inn)+film*inn; ridge=np.maximum(ridge*(1-inn),out*(.6+.4*t.fresh)); m=inn>best*(1-.5*t.fresh); S_=np.where(m,s,S_); W_=np.where(m,w,W_); Fr=np.where(m,t.fresh,Fr); best=np.where(m,np.maximum(inn,best*(1-inn)),best); pack=np.maximum(pack,inn)
    F3,E3,I3=worley(X+.02*wob,Y+.02*wob2,.075,seed+9,per)
    H=H+ridge*ss(-.55,.15,mid+.5*wob+.4*big)*(.014+.022*np.clip(.4+mid+.5*big,0,1.6)+.010*lum+.034*np.clip(I3-.3,-.1,1)*ss(.75,.3,F3)+.020*np.clip(ID-.5,0,1)*ss(.7,.35,F1))
    H=H-.012*ss(.1,.8,N(1.1,2,20))*(1-ridge)
    H=(H-.004)*amount

    bank=np.zeros(sh); side=np.zeros(sh); crust=np.zeros(sh)
    for xk,sg in kerbs:
        u=(xk-X)*sg; n1=fb(X*0,Y,2.6,2,seed+int(xk*7)+300,per); n2=fb(X,Y,.55,3,seed+int(xk*7)+320,per); g=np.ones((len(ys),1))
        for a,b in gaps: g=g*(1-ss(a-1.3,a,Y)*ss(b+1.3,b,Y))
        hh=.30*np.clip(.62+.95*n1,.0,1.35)*g*amount; ft=1.05+.30*n1+.12*n2; sp=ss(ft,.42,u+.05*wob)*ss(-.95,-.05,u-.10*n2); F2,E2,I2=worley(X+.05*n2,Y+.05*wob,.21,seed+61,per); F4,E4,I4=worley(X+.02*wob,Y,.095,seed+62,per)
        b=hh*sp; k=ss(.02,.10,b); b=b*(1+.35*n2)+k*(.075*(I2-.45)*ss(.60,.32,F2)+.032*(I4-.4)*ss(.6,.3,F4)+.014*lum)

        b=b+k*.006*np.sin((u*55+3*n2)+.8*wob)*ss(.35,.6,u)*ss(ft,.8,u); H=np.maximum(H,0)*(1-k)+np.maximum(b,H*0)*k+np.minimum(H,0)*(1-k)
        bank=np.maximum(bank,k); on=ss(.0,-.012,u); side=np.maximum(side,on); A=A*(1-on)+on*(sidewalk+.002*mid); H=np.where((u<-.16),np.maximum(H,.022+.012*mid+.006*lum),H); crust=np.maximum(crust,k*ss(.15,-.15,n2+.4*n1))

        H=H-.03*np.exp(-((u-ft-.10)/.13)**2)*g*(.5+n1)
    for mx,my in manholes:
        q=np.hypot(X-mx,Y-my); H=H*ss(.40,.80,q+.10*wob+.05*wob2)-.012*ss(.62,.45,q); A=np.where(q<.445,-.07,A-.010*ss(.75,.45,q)); pack=pack*ss(.42,.6,q); ridge=ridge*ss(.45,.8,q)
    th=np.maximum(H,0); z=A+th; base=A-.0

    lvl=.0010+.0075*N(2.0,2,30)+.0045*N(.8,2,31)+.004*pack*(wetness-.3)-.02*(1-wetness)-.30*bank*0
    lvl=np.where(side>.5,-1,lvl)
    for mx,my in manholes: lvl=np.where(np.hypot(X-mx,Y-my)<.50,-1,lvl)
    gutter=0
    for xk,sg in kerbs: u=(xk-X)*sg; lvl=lvl+.010*np.exp(-((u-1.2)/.35)**2)*ss(-.3,.4,N(2.6,2,33))
    wd=np.maximum(lvl-z,0)*(bank<.35); zz=np.maximum(z,np.where(bank<.35,lvl,-1))
    dirt=np.clip(.46+.22*big+.20*mid+.25*pack+.10*ridge-.10*lum,0,1)*(1-bank)+bank*np.clip(.40+.55*crust+.25*N(.5,3,40)+.10*fin,0,1); dirt=np.where(side>.5,dirt*.45,dirt)
    pnt=np.full(sh,-1.)
    for a in paint:
        if a[0]=='y': _,px,w,on,off=a; e=w/2-np.abs(X-px); e=np.minimum(e+0*Y,(on/2-np.abs((Y%(on+off))-on/2))) if off else e+0*Y
        else: _,x0,x1,y0,y1=a; e=np.minimum(np.minimum(X-x0,x1-X),np.minimum(Y-y0,y1-Y))
        pnt=np.maximum(pnt,e)
    salt=ss(.15,.75,N(1.5,3,50)+.25*wob)
    return dict(z=zz,th=th,dirt=dirt,water=wd,pack=pack,s=S_,w=np.clip(W_,-.5,.5),fr=Fr,tar=tar,crk=crk,tone=tone+0*z,pnt=np.clip(pnt,-.2,.2),salt=salt+0*z,bank=bank,ridge=ridge)

def grid_mesh(name,xs,ys,F,datum=None,mat=None,keep=None):
    ny,nx=len(ys),len(xs); XX,YY=np.meshgrid(xs,ys); Z=F['z']+(datum(XX,YY) if callable(datum) else (datum or 0)); Q=lambda a,k:np.round(np.asarray(a,float)*k)/k
    a=(np.arange(ny-1)[:,None]*nx+np.arange(nx-1)[None]).ravel(); ff=np.stack([a,a+1,a+1+nx,a+nx],-1)
    me=bpy.data.meshes.new(name); me.vertices.add(nx*ny); me.vertices.foreach_set('co',np.stack([Q(XX,8192),Q(YY,8192),Q(Z,4096)],-1).astype('f4').ravel()); me.loops.add(ff.size); me.loops.foreach_set('vertex_index',ff.ravel().astype('i4')); me.polygons.add(len(ff)); me.polygons.foreach_set('loop_start',np.arange(0,ff.size,4,dtype='i4')); me.update(); me.shade_smooth()
    for n,cs in(('rdA',('th','dirt','water','pack')),('rdB',('s','w','fr','tar')),('rdC',('crk','tone','pnt','salt'))):
        at=me.attributes.new(n,'FLOAT_COLOR','POINT'); at.data.foreach_set('color',np.stack([Q(F[c],1024 if c in('th','water','crk','w','pnt') else 32 if c!='s' else 256) for c in cs],-1).astype('f4').ravel())
    if mat: me.materials.append(mat)
    o=O.new(name,me); return o,Z

class V_:
    """render script"""
    def __init__(s,g,k): s.g=g;s.k=k
    def __add__(a,b): return a.g.m('ADD',a,b)
    def __radd__(a,b): return a.g.m('ADD',b,a)
    def __sub__(a,b): return a.g.m('SUBTRACT',a,b)
    def __rsub__(a,b): return a.g.m('SUBTRACT',b,a)
    def __mul__(a,b): return a.g.m('MULTIPLY',a,b)
    def __rmul__(a,b): return a.g.m('MULTIPLY',b,a)
    def __truediv__(a,b): return a.g.m('DIVIDE',a,b)
    def __rtruediv__(a,b): return a.g.m('DIVIDE',b,a)
    def __pow__(a,b): return a.g.m('POWER',a,b)
    def __neg__(a): return a.g.m('MULTIPLY',a,-1)
class G:
    def __init__(s,mat,keep=False):
        mat.use_nodes=True; s.t=mat.node_tree; s.N=s.t.nodes; s.L=s.t.links; s.N.clear(); s.out=s.N.new('ShaderNodeOutputMaterial'); s._p=None
    def nd(s,ty,ins=None,**k):
        n=s.N.new(ty)
        for a,v in k.items(): setattr(n,a,v)
        for a,v in(ins or {}).items(): s.put(n.inputs[a],v)
        return n
    def put(s,i,v):
        if isinstance(v,V_): s.L.new(v.k,i)
        elif v is not None: i.default_value=v
    def m(s,op,*a,clamp=False):
        n=s.N.new('ShaderNodeMath'); n.operation=op; n.use_clamp=clamp
        for i,v in enumerate(a): s.put(n.inputs[i],v)
        return V_(s,n.outputs[0])
    def mx(s,a,b): return s.m('MAXIMUM',a,b)
    def mn(s,a,b): return s.m('MINIMUM',a,b)
    def cl(s,a): return s.m('ADD',a,0,clamp=True)
    def ss(s,a,b,x,c=0,d=1):
        n=s.N.new('ShaderNodeMapRange'); n.interpolation_type='SMOOTHSTEP'
        if not isinstance(a,V_) and not isinstance(b,V_) and a>b: a,b,c,d=b,a,d,c
        for i,v in enumerate((x,a,b,c,d)): s.put(n.inputs[i],v)
        return V_(s,n.outputs[0])
    def vm(s,op,a,b=None,out=0):
        n=s.N.new('ShaderNodeVectorMath'); n.operation=op; s.put(n.inputs[0],a)
        if b is not None: s.put(n.inputs[3 if op=='SCALE' else 1],b)
        return V_(s,n.outputs[out])
    def sep(s,v): n=s.N.new('ShaderNodeSeparateXYZ'); s.put(n.inputs[0],v); return [V_(s,o) for o in n.outputs]
    def xyz(s,x,y,z=0):
        n=s.N.new('ShaderNodeCombineXYZ')
        for i,v in enumerate((x,y,z)): s.put(n.inputs[i],v)
        return V_(s,n.outputs[0])
    def pos(s):
        if not s._p: s._p=V_(s,s.N.new('ShaderNodeNewGeometry').outputs['Position'])
        return s._p
    def obj(s): return V_(s,s.N.new('ShaderNodeTexCoord').outputs['Object'])
    def nz(s,v,sc,det=4,ro=.55,dist=0,w=None):
        n=s.N.new('ShaderNodeTexNoise');
        if w is not None: n.noise_dimensions='4D'; s.put(n.inputs['W'],w)
        s.put(n.inputs['Vector'],v); s.put(n.inputs['Scale'],sc); n.inputs['Detail'].default_value=det; n.inputs['Roughness'].default_value=ro; n.inputs['Distortion'].default_value=dist; return V_(s,n.outputs[0])
    def vo(s,v,sc,feat='F1',out='Distance',rnd=1,w=None):
        n=s.N.new('ShaderNodeTexVoronoi');
        if w is not None: n.voronoi_dimensions='4D'; s.put(n.inputs['W'],w)
        n.feature=feat; s.put(n.inputs['Vector'],v); s.put(n.inputs['Scale'],sc); n.inputs['Randomness'].default_value=rnd; return V_(s,n.outputs[out])
    def mix(s,f,a,b,mode='MIX'):
        n=s.N.new('ShaderNodeMix'); n.data_type='RGBA'; n.blend_type=mode; s.put(n.inputs[0],f)
        for i,v in((6,a),(7,b)): s.put(n.inputs[i],(*v,1) if isinstance(v,tuple) and len(v)==3 else v)
        return V_(s,n.outputs[2])
    def img(s,im,v,sc,rot=0,box=False):
        mp=s.nd('ShaderNodeMapping'); s.put(mp.inputs[0],v); mp.inputs['Scale'].default_value=(sc,)*3; mp.inputs['Rotation'].default_value=(0,0,rot); n=s.N.new('ShaderNodeTexImage'); n.image=im; s.L.new(mp.outputs[0],n.inputs[0])
        if box: n.projection='BOX'; n.projection_blend=.3
        return V_(s,n.outputs[0])
    def rgb(s,c): n=s.N.new('ShaderNodeSeparateColor'); s.put(n.inputs[0],c); return [V_(s,o) for o in n.outputs]
    def attr(s,n):
        a=s.N.new('ShaderNodeAttribute'); a.attribute_name=n; v=s.sep(V_(s,a.outputs['Vector'])); return (*v,V_(s,a.outputs['Alpha']))
    def val(s,name,v): n=s.N.new('ShaderNodeValue'); n.name=n.label=name; n.outputs[0].default_value=v; return V_(s,n.outputs[0])
    def bump(s,h,dist,nor=None,st=1): n=s.nd('ShaderNodeBump',{'Strength':st,'Distance':dist,'Height':h}); s.put(n.inputs['Normal'],nor); return V_(s,n.outputs[0])
    def bsdf(s,**k):
        n=s.N.new('ShaderNodeBsdfPrincipled')
        if 'Normal' in k and 'Coat_Weight' in k and 'Coat_Normal' not in k: k['Coat_Normal']=k['Normal']
        for a,v in k.items(): s.put(n.inputs[a.replace('_',' ')],(*v,1) if isinstance(v,tuple) and len(v)==3 and 'Color' in a else v)
        s.L.new(n.outputs[0],s.out.inputs[0]); return n
def newmat(n):
    m=bpy.data.materials.get(n)
    if m: bpy.data.materials.remove(m)
    return bpy.data.materials.new(n)

def mat_road(im):
    m=newmat('road_snow_slush'); g=G(m); P=g.pos(); th,dirt,wat,pack=g.attr('rdA'); s,w,fr,tar=g.attr('rdB'); crk,tone,pnt,salt=g.attr('rdC')
    FRESH=g.val('FRESH',.12); WET=g.val('WET',1.); DIRT=g.val('DIRT',1.)
    hA,hS,hC=g.rgb(g.img(im['road_heights'],P,1/2.0,.35)); _,hS2,_=g.rgb(g.img(im['road_heights'],P,1/.47,1.9)); cA=g.img(im['road_asphalt'],P,1/2.0,.35)
    n1=g.nz(P,1.7,5,.6); n2=g.nz(P,9,5,.62); n3=g.nz(P,55,4,.6); n4=g.nz(P,260,2,.6)

    th2=th+(n2-.5)*.010+(hS2-.45)*.010+(n3-.5)*.004; sl=g.ss(.0035,.0105,th2); wm=g.ss(.0002,.0016,wat+(n3-.5)*.0010)

    wetA=g.cl(g.ss(.28,.62,n1+(n2-.5)*.35)*WET+pack*.5); c=g.mix(1.0,cA,(.60,.62,.66),'MULTIPLY'); v=g.xyz(tone,tone,tone); c=g.mix(1.0,c,v,'MULTIPLY')
    al=g.vo(g.vm('ADD',P,g.xyz((n2-.5)*.05,(n3-.5)*.02)),7.5,'DISTANCE_TO_EDGE')
    alli=g.ss(.030,.006,al)*g.ss(.60,.68,g.nz(P,.8,2,.5)); ck=g.mx(g.ss(.0065,.0022,crk+(n3-.5)*.006),alli)*g.ss(.6,.2,tar)
    pm=g.ss(-.004,.004,pnt+(n3-.5)*.012)*g.ss(.40,.54,hA*.55+n2*.45+(n1-.5)*.4); c=g.mix(pm*.86,c,g.mix(g.ss(.35,.7,n2),(.40,.39,.36),(.22,.21,.195)))
    c=g.mix(tar*.92,c,(.012,.012,.013)); c=g.mix(ck*.95,c,(.006,.006,.006)); dry=1-wetA*.62; c=g.mix(1.0,c,g.xyz(dry,dry,dry),'MULTIPLY')
    sm=salt*g.ss(.62,.30,wetA)*g.ss(.42,.66,n3*.5+hS*.5); c=g.mix(sm*.55,c,(.46,.46,.45))
    rA=g.ss(0,1,wetA,.66,.13)+(hA-.35)*.20+(n3-.5)*.10; rA=rA-tar*.12+sm*.35

    aw=g.m('ABSOLUTE',w); wj=aw+(n3-.5)*.004; lug=g.m('SINE',(s+aw*.55+(n2-.5)*.008)*(TAU/.034)); gro=g.mx(g.ss(.0065,.0035,g.m('ABSOLUTE',wj-.026)),g.ss(.0060,.0032,g.m('ABSOLUTE',wj-.066))); trd=g.mx(gro,g.ss(.35,.75,lug)*g.ss(.03,.04,aw)); trd=trd*g.ss(.118,.104,aw)*g.ss(.2,.7,pack)*g.ss(.10,.8,fr)*g.ss(.35,.55,n1*.4+n2*.6)

    vj=g.vm('ADD',P,g.xyz((n3-.5)*.004,(n2-.5)*.012,(n3-.5)*.004)); q1=g.vo(vj,170,'F1'); q2=g.vo(vj,78,'F1'); qc=g.rgb(g.vo(vj,170,'F1','Color'))[0]; gran=g.ss(.30,.62,n1*.45+n2*.55)*(1-pack*.55)*g.ss(.004,.016,th)
    peb=((.55-q1)*.0036+(.55-q2)*.0058*g.ss(.45,.62,n2))*(.35+.65*gran)

    d=g.cl((dirt-.5)*1.15+.5+(n1-.5)*.75+(n2-.5)*.55+(hS-.45)*-.50+(n3-.5)*.25); d=g.cl(d*DIRT)
    cs=g.mix(g.ss(.05,.42,d),(.66,.69,.73),(.33,.335,.345)); cs=g.mix(g.ss(.38,.72,d),cs,(.125,.120,.115)); cs=g.mix(g.ss(.72,1.,d),cs,(.034,.032,.030))
    cs=g.mix(1.,cs,g.xyz(qc*.7*gran+1-.35*gran,qc*.7*gran+1-.35*gran,qc*.72*gran+1-.34*gran),'MULTIPLY'); cs=g.mix(g.ss(.25,.6,q2)*gran*.45,cs,(.05,.048,.046))
    gr=g.ss(.30,.18,g.vo(P,210,'F1'))*g.ss(.45,.65,n2*.6+d*.4); cs=g.mix(gr*.8,cs,(.022,.019,.016)); cs=g.mix(g.ss(.5,0,sl)*.6,cs,(.045,.043,.041))
    cs=g.mix(pack*g.ss(.02,.004,th)*.45,cs,(.10,.098,.096)); cs=g.mix(trd*.35,cs,(.045,.043,.040))
    nor=V_(g,g.N.new('ShaderNodeNewGeometry').outputs['Normal']); up=g.sep(nor)[2]
    fs=g.cl(FRESH*g.ss(.55,.95,up)*g.ss(.62-.0,.40,n2*.6+(1-hS)*.4)*2.2*g.ss(1.0,.2,pack)); cs=g.mix(fs,cs,(.72,.75,.80))
    satu=g.cl(g.ss(.045,.010,th)*.75+pack*.6+(n1-.5)*1.1)*WET
    rS=g.ss(0,1,satu,.74,.30)+(qc-.5)*.22*gran+(n3-.5)*.22+fs*.3

    ie=g.ss(.0042,.0008,wat)*g.ss(.46,.56,n1); vein=g.ss(.05,.0,g.vo(g.vm('ADD',P,g.xyz((n2-.5)*.06,(n2-.5)*.05)),14,'DISTANCE_TO_EDGE'))*ie
    cw=g.mix(g.cl(g.ss(.0,.006,wat)+.35),(.040,.037,.033),(.012,.0115,.011)); cw=g.mix(ie*.35,cw,(.13,.135,.14)); cw=g.mix(vein*.55,cw,(.36,.38,.40)); rW=.025+ie*(.10+.25*g.ss(.45,.65,n3))+vein*.2
    fl=g.ss(.66,.72,n3*.5+n2*.5); cw=g.mix(fl*.7,cw,(.17,.17,.17)); rW=rW+fl*.4
    col=g.mix(sl,c,cs); col=g.mix(wm,col,cw); ro=g.cl(rA*(1-sl)+rS*sl); ro=g.mx(ro*(1-wm)+rW*wm,.02)

    hAs=(hA-.35)*.0030+n4*.0006-ck*.007+pm*.0012+tar*(.0015-(hA-.35)*.0022); hSl=(hS-.45)*.011+(hS2-.45)*.0050+(n3-.5)*.0050+(n4-.5)*.0014+(n2-.5)*.006; hSl=hSl*(1-pack*.62)-trd*.0060+gr*.0012
    hW=(n1-.5)*.0009+(g.nz(P,24,2,.5)-.5)*.00022+vein*.0005+fl*.0015; hSl=hSl+peb; H=(hAs*(1-sl)+(hSl+.004)*sl)*(1-wm)+hW*wm
    NB=g.bump(H,1.0); b=g.bsdf(Base_Color=col,Roughness=ro,Normal=NB,Coat_Normal=NB,IOR=1.36,Coat_Weight=g.cl(satu*sl*.55*(1-wm)+wetA*(1-sl)*(1-wm)*.6),Coat_Roughness=.10+(n3-.5)*.12,Coat_IOR=1.33,Subsurface_Weight=g.cl(sl*(1-d)*.30*(1-wm)),Subsurface_Scale=.012); b.inputs['Subsurface Radius'].default_value=(.6,.8,1.); b.subsurface_method='BURLEY' if hasattr(b,'subsurface_method') else None
    m.displacement_method='BUMP'; return m
def mat_simple(im):
    M={}
    m=M['kerb']=newmat('road_kerb_granite'); g=G(m); P=g.pos(); o=g.obj(); n1=g.nz(P,2.2,5,.6);n2=g.nz(P,14,5,.65);n3=g.nz(P,140,3,.6); sp=g.vo(P,190,'F1','Color'); sr=g.rgb(sp)[0]
    c=g.mix(sr,(.20,.195,.185),(.36,.35,.335)); c=g.mix(g.ss(.70,.8,sr),c,(.035,.034,.033)); z=g.sep(o)[2]; grime=g.cl(g.ss(.02,-.14,z)*.75+(n1-.45)*.9); c=g.mix(grime*.85,c,(.040,.036,.032)); w=g.ss(.40,.62,n1+(n2-.5)*.4); c=g.mix(w*.45,c,(.04,.038,.036)); sm=g.ss(.60,.72,n2)*g.ss(.52,.40,n1); c=g.mix(sm*.45,c,(.50,.50,.49))
    g.bsdf(Base_Color=c,Roughness=g.cl(g.ss(0,1,w,.70,.20)+(n3-.5)*.2),Normal=g.bump((n2-.5)*.004+(n3-.5)*.0016,1.),Coat_Weight=w*.4,Coat_Roughness=.12)
    m=M['ice']=newmat('road_snow_ice'); g=G(m); P=g.pos(); oi=V_(g,g.N.new('ShaderNodeNewGeometry').outputs['Random Per Island']); n1=g.nz(P,30,5,.65); n2=g.nz(P,190,3,.6); d=g.cl(oi*.9+(n1-.5)*.9); c=g.mix(g.ss(.25,.6,d),(.62,.66,.70),(.30,.30,.30)); c=g.mix(g.ss(.6,.95,d),c,(.07,.064,.058))
    g.bsdf(Base_Color=c,Roughness=g.cl(.16+(n1-.4)*.7),IOR=1.31,Transmission_Weight=g.ss(.55,.10,d,0,.75),Normal=g.bump((n1-.5)*.006+(n2-.5)*.0012,1.),Coat_Weight=.5,Coat_Roughness=.08)
    m=M['salt']=newmat('road_snow_salt'); g=G(m); oi=V_(g,g.N.new('ShaderNodeNewGeometry').outputs['Random Per Island']); g.bsdf(Base_Color=g.mix(oi,(.78,.78,.76),(.42,.46,.52)),Roughness=.28,IOR=1.54,Transmission_Weight=.35)
    m=M['iron']=newmat('road_cast_iron'); g=G(m); P=g.obj(); x,y,z=g.sep(P); n1=g.nz(P,5,5,.6);n2=g.nz(P,34,5,.65);n3=g.nz(P,240,3,.6); ru=g.img(im['road_rust'],P,1.3,.7,True); top=g.ss(-.0022,-.0004,z+(n2-.5)*.0012); pol=top*g.ss(.35,.62,n1*.6+n2*.4); rst=g.cl(g.ss(.42,.62,n1*.5+n2*.5)*(1-pol*.85))
    c=g.mix(rst*.80,(.026,.025,.025),g.mix(1.,ru,(.42,.34,.30),'MULTIPLY')); c=g.mix(pol*.7,c,(.16,.155,.15)); muck=g.ss(-.0030,-.0052,z+(n2-.5)*.003); c=g.mix(muck*g.ss(.35,.55,n1),c,(.030,.027,.024)); w=g.ss(.42,.55,g.nz(P,7,4,.6))*muck
    g.bsdf(Base_Color=c,Metallic=g.cl(pol*.9+.15*(1-rst)*(1-muck)),Roughness=g.cl((.62-pol*.34+(n3-.5)*.25)*(1-w)+w*.06),Normal=g.bump(((n2-.5)*.0016+(n3-.5)*.0008)*(1-w),1.),Coat_Weight=(1-w)*.35,Coat_Roughness=.2)
    m=M['steel']=newmat('road_stack_steel'); g=G(m); P=g.obj(); n1=g.nz(P,3,5,.6);n2=g.nz(P,28,5,.65);n3=g.nz(P,190,3,.6); ru=g.img(im['road_rust'],P,1.1,.2,True); z=g.sep(P)[2]; r=g.cl(g.ss(.48,.60,n1*.5+n2*.5)+g.ss(.10,.0,z)*.5); c=g.mix(r,g.mix(n1,(.055,.054,.052),(.10,.098,.092)),g.mix(1.,ru,(.55,.42,.36),'MULTIPLY')); gm=g.ss(.16,.02,z+(n2-.5)*.1); c=g.mix(gm*.7,c,(.05,.046,.042))
    g.bsdf(Base_Color=c,Metallic=(1-r)*.55,Roughness=g.cl(.42+r*.35+(n3-.5)*.25),Normal=g.bump((n2-.5)*.002*r+(n3-.5)*.0008,1.),Coat_Weight=.35,Coat_Roughness=.16)
    m=M['rubber']=newmat('road_stack_boot'); g=G(m); P=g.obj(); n1=g.nz(P,6,5,.6);n2=g.nz(P,60,4,.6); z=g.sep(P)[2]; d=g.cl(g.ss(.55,.1,z)*.5+(n1-.45)*1.2); g.bsdf(Base_Color=g.mix(d,(.014,.014,.015),(.085,.080,.074)),Roughness=g.cl(.42+(n1-.4)*.6),Normal=g.bump((n2-.5)*.0012+(n1-.5)*.004,1.),Coat_Weight=.3,Coat_Roughness=.18)
    def plast(name,tape):
        m=M[name]=newmat('road_stack_'+name); g=G(m); P=g.obj(); x,y,z=g.sep(P); a=g.m('ARCTAN2',y,x); cy=g.xyz(a*.31,z,0); n1=g.nz(P,1.9,5,.6);n2=g.nz(P,13,5,.65);n3=g.nz(P,150,3,.6); st=g.nz(g.xyz(a*9,z*.55,3),1.,5,.65); scr=g.nz(g.xyz(a*2.2+z*1.3,z*30,1),1.,4,.7); scr2=g.nz(g.xyz(a*26+z*3,z*1.4,7),1.,3,.7)
        spl=g.vo(g.vm('ADD',cy,g.xyz((n2-.5)*.01,0)),75,'F1'); sz=g.ss(1.35,.15,z); spat=g.ss(.30,.16,spl/(sz*1.1+.02))*sz
        gr=g.cl(g.ss(1.0,.12,z+(n1-.5)*.7)*.80+g.ss(.50,.72,st)*.55+(n1-.5)*.5); sc=g.cl(g.ss(.66,.72,scr)*g.ss(.45,.6,n1)+g.ss(.70,.75,scr2)*g.ss(.5,.62,n2)); mouth=g.ss(2.45,3.0,z+(n1-.5)*.35)
        if tape:
            hx=g.vo(cy,185,'DISTANCE_TO_EDGE',rnd=0); cell=g.ss(.03,.09,hx); c=g.mix(cell,(.40,.41,.41),(.66,.67,.66)); worn=g.ss(.56,.66,n2*.6+n1*.4+(st-.5)*.3); c=g.mix(worn*.8,c,(.33,.31,.28)); c=g.mix(gr*.72,c,(.11,.10,.088)); c=g.mix(sc*.75,c,(.05,.047,.045)); rough=.20+worn*.35+gr*.28+(n3-.5)*.15; H=cell*.00025*1.+(n2-.5)*.0012-sc*.0003; me=g.cl(.45*(1-worn)*(1-gr))
        else:
            fade=g.ss(.35,.65,n1); c=g.mix(fade,(.70,.115,.012),(.58,.155,.045)); chalk=g.ss(.50,.75,n2*.5+st*.5); c=g.mix(chalk*.35,c,(.56,.30,.19)); c=g.mix(sc*.6,c,g.mix(n3,(.045,.03,.025),(.60,.34,.22))); c=g.mix(gr*.70,c,(.090,.072,.058)); rough=.36+chalk*.22+gr*.22+sc*.15+(n3-.5)*.12; H=(n3-.5)*.00035+(n2-.5)*.0016-sc*.0004; me=0
        c=g.mix(spat*.88,c,(.055,.050,.045)); c=g.mix(mouth*.55,c,(.17,.13,.095)); wt=g.ss(.60,.66,st)*g.ss(.45,.6,n2);
        g.bsdf(Base_Color=c,Metallic=me,Roughness=g.cl(rough*(1-wt*.6)),Normal=g.bump(H+spat*.0006,1.),Coat_Weight=g.cl(.12+wt*.6),Coat_Roughness=.08,Subsurface_Weight=0 if tape else .06,Subsurface_Scale=.01)
    plast('orange',False); plast('tape',True)
    m=M['bag']=newmat('road_bag_black'); g=G(m); P=g.obj(); n1=g.nz(P,5,5,.6);n2=g.nz(P,45,4,.6); d=g.ss(.52,.68,n1); g.bsdf(Base_Color=g.mix(d,(.009,.009,.010),(.075,.071,.067)),Roughness=g.cl(.20+d*.35+(n2-.5)*.2),Normal=g.bump((n2-.5)*.0022+g.m('ABSOLUTE',g.nz(P,17,3,.5)-.5)*.018,1.),Coat_Weight=.35,Coat_Roughness=.12)
    m=M['cup']=newmat('road_cup_paper'); g=G(m); P=g.obj(); x,y,z=g.sep(P); n1=g.nz(P,16,5,.6);n2=g.nz(P,90,3,.6); band=g.ss(.030,.0305,z)*g.ss(.0665,.066,z); zig=g.ss(.0,.0006,.0035-g.m('ABSOLUTE',z-.048-g.m('PINGPONG',g.m('ARCTAN2',y,x)*.036,.006)+.003)); c=g.mix(band,(.60,.575,.53),(.055,.10,.17)); c=g.mix(zig*band,c,(.56,.53,.47)); st=g.ss(.50,.64,n1); c=g.mix(st*.7,c,(.17,.115,.07)); g.bsdf(Base_Color=c,Roughness=g.cl(.55-st*.25+(n2-.5)*.2),Normal=g.bump((n1-.5)*.0015+(n2-.5)*.0003,1.))
    m=M['lid']=newmat('road_cup_lid'); g=G(m); P=g.obj(); n1=g.nz(P,20,5,.6); g.bsdf(Base_Color=g.mix(g.ss(.45,.7,n1),(.56,.56,.55),(.13,.115,.10)),Roughness=.30,Transmission_Weight=.1,Normal=g.bump((n1-.5)*.001,1.))
    m=M['card']=newmat('road_carton'); g=G(m); P=g.obj(); x,y,z=g.sep(P); n1=g.nz(P,6,5,.6);n2=g.nz(P,80,4,.6); fl=g.m('SINE',x*TAU/.007); c=g.mix(g.ss(.38,.62,n1),(.21,.135,.075),(.060,.040,.026)); g.bsdf(Base_Color=c,Roughness=g.cl(.75-g.ss(.45,.65,n1)*.45),Normal=g.bump(fl*.00025+(n2-.5)*.001,1.))
    m=M['butt']=newmat('road_butt'); g=G(m); y=g.sep(g.obj())[1]; g.bsdf(Base_Color=(.36,.27,.17),Roughness=.8)
    m=M['leaf']=newmat('road_leaf'); g=G(m); oi=V_(g,g.N.new('ShaderNodeNewGeometry').outputs['Random Per Island']); g.bsdf(Base_Color=g.mix(oi,(.05,.028,.014),(.13,.075,.03)),Roughness=.35)
    return M

def addmesh(n,V,F,m=None,col=None,smooth=True,par=None):
    me=bpy.data.meshes.new(n); me.from_pydata([tuple(v) for v in V],[],[tuple(f) for f in F]); me.update()
    import bmesh; b=bmesh.new(); b.from_mesh(me); bmesh.ops.dissolve_degenerate(b,dist=1e-6,edges=b.edges); bmesh.ops.recalc_face_normals(b,faces=b.faces); b.to_mesh(me); b.free()
    if smooth: me.shade_smooth()
    for x in(m if isinstance(m,(list,tuple)) else [m] if m else []): me.materials.append(x)
    o=O.new(n,me); (col or bpy.context.scene.collection).objects.link(o)
    if par: o.parent=par
    return o
def lathe(pr,n,close=False,f=None,a0=0,a1=TAU):
    """render script"""
    full=abs(a1-a0-TAU)<1e-6; k=n if full else n+1; V=[];F=[]
    for i in range(k):
        a=a0+(a1-a0)*i/n
        for r,z in pr:
            q=f(a,r,z) if f else (r,z); V.append((q[0]*math.cos(a),q[0]*math.sin(a),q[1]))
    m=len(pr)
    for i in range(n):
        j=(i+1)%k
        for h in range(m if close else m-1): b=(h+1)%m; F.append((i*m+h,j*m+h,j*m+b,i*m+b))
    return V,F
def box(c,d,M=None,bev=.0):
    """render script"""
    x,y,z=[q/2 for q in d]; b=min(bev,x*.6,y*.6,z*.6); V=[];F=[]
    if b<=0:
        V=[(sx*x,sy*y,sz*z) for sx in(-1,1) for sy in(-1,1) for sz in(-1,1)]; F=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
    else:
        for sx in(-1,1):
            for sy in(-1,1):
                for sz in(-1,1): V+=[(sx*x,sy*(y-b),sz*(z-b)),(sx*(x-b),sy*y,sz*(z-b)),(sx*(x-b),sy*(y-b),sz*z)]
        I=lambda i,j,k,a:((i*2+j)*2+k)*3+a
        for a in(0,1): F+=[(I(a,0,0,0),I(a,1,0,0),I(a,1,1,0),I(a,0,1,0)),(I(0,a,0,1),I(1,a,0,1),I(1,a,1,1),I(0,a,1,1)),(I(0,0,a,2),I(1,0,a,2),I(1,1,a,2),I(0,1,a,2))]
        for a in(0,1):
            for c_ in(0,1): F+=[(I(a,c_,0,0),I(a,c_,1,0),I(a,c_,1,1),I(a,c_,0,1)),(I(a,0,c_,0),I(a,1,c_,0),I(a,1,c_,2),I(a,0,c_,2)),(I(0,a,c_,1),I(1,a,c_,1),I(1,a,c_,2),I(0,a,c_,2))]
            for c_ in(0,1):
                for e in(0,1): F.append((I(a,c_,e,0),I(a,c_,e,1),I(a,c_,e,2)))
    F=list(dict.fromkeys(F)); C=Vector(c); R=[(M@Vector(v) if M else Vector(v))+C for v in V]
    out=[]
    for f in F:
        p=[Vector(V[i]) for i in f]; nn=(p[1]-p[0]).cross(p[2]-p[0]); out.append(f if nn.dot(sum(p,Vector())/len(p))>0 else f[::-1])
    return R,out
def join(parts):
    V=[];F=[]
    for v,f in parts: n=len(V); V+=v; F+=[tuple(i+n for i in q) for q in f]
    return V,F
def cyl(p,r,h,n=12,axis=(0,0,1),bev=.001):
    b=min(bev,r*.4,h*.4); V,F=lathe([(0,0),(r-b*0,0),(r,h-b),(r-b,h),(0,h)],n); M=Vector((0,0,1)).rotation_difference(Vector(axis)).to_matrix(); return [M@Vector(v)+Vector(p) for v in V],F
def hexbolt(p,s=.012,axis=(0,0,1)): a=cyl(p,s*1.25,.0025,20,axis); b=cyl(Vector(p)+Vector(axis)*.0025,s,.009,6,axis,.0016); return join([a,b])

def manhole(M,col):
    """render script"""
    e=O.new('MANHOLE',None); col.objects.link(e); e.empty_display_size=.3; parts=[]; R=.381
    pr=[(0,-.006),(.02,-.006),(R-.030,-.006),(R-.026,-.0015),(R-.022,0),(R-.004,0),(R-.001,-.002),(R,-.006),(R-.002,-.040),(0,-.040)]; parts.append(lathe(pr,144)); r=random.Random(3)
    def lug(rad,a,dr,da,h=.0056,rot=0):
        M_=Matrix.Rotation(a+rot,3,'Z'); wd=rad*da; h*=r.uniform(.86,1.0); b=.0022; x,y=dr/2,wd/2; V=[Vector((sx*x,sy*y,-.0062)) for sx,sy in((-1,-1),(1,-1),(1,1),(-1,1))]+[Vector((sx*(x-b),sy*(y-b),h-.006-.0008)) for sx,sy in((-1,-1),(1,-1),(1,1),(-1,1))]+[Vector((sx*(x-b*1.7),sy*(y-b*1.7),h-.006)) for sx,sy in((-1,-1),(1,-1),(1,1),(-1,1))]; c=Vector((rad*math.cos(a),rad*math.sin(a),0)); F=[(8,9,10,11)]
        for q in(0,4): F+=[(q+i,q+(i+1)%4,q+4+(i+1)%4,q+4+i) for i in range(4)]
        return [M_@v+c for v in V],F
    slots=(0.0,PI)
    for k,(rad,n,dr,fill) in enumerate(((.100,12,.030,.62),(.148,18,.034,.66),(.200,24,.036,.68),(.252,30,.036,.68),(.304,36,.034,.70))):
        for i in range(n):
            a=TAU*(i+.5*(k%2))/n
            if k==4 and min(abs((a-s+PI)%TAU-PI) for s in slots)<.16: continue
            parts.append(lug(rad,a,dr,TAU/n*fill,rot=.0 if k%2 else .10))
    for i in range(72):
        a=TAU*i/72; parts.append(lug(.334,a,.018,TAU/72*.52,.0050,.55))
    for i in range(8): a=TAU*i/8; parts.append(lug(.044,a,.044,.34,.0056))
    parts.append(cyl((0,0,-.0062),.016,.0058,8,bev=.002))
    for rr in(.0745,): parts.append(lathe([(rr-.004,-.0062),(rr-.002,-.001),(rr+.002,-.001),(rr+.004,-.0062)],96))
    V,F=join(parts); o=addmesh('manhole_cover',V,F,M['iron'],col,False,e)
    sl=[]
    for s in slots: sl.append(box((.306*math.cos(s),.306*math.sin(s),-.0065),(.028,.060,.0035),Matrix.Rotation(s,3,'Z')))
    dk=newmat('road_hole_black'); g=G(dk); g.bsdf(Base_Color=(.002,.002,.002),Roughness=.6); V,F=join(sl); addmesh('manhole_pryslot',V,F,dk,col,False,o)
    V,F=lathe([(R+.0045,-.045),(R+.0045,-.004),(R+.008,-.0005),(.424,.0005),(.430,-.003),(.432,-.060)],144); addmesh('manhole_frame',V,F,M['iron'],col,True,e)
    V,F=lathe([(0,-.05),(.44,-.05)],48); addmesh('manhole_dark',V,F,dk,col,True,e); return e
def stack_build(M,col):
    """render script"""
    e=O.new('STACK',None); col.objects.link(e); e.empty_display_size=.5; r=random.Random(17); R=.305
    def oval(a,rr,z): d=.006*math.cos(2*a+.6+z*.4)+.0035*math.cos(3*a+z*1.7)-.016*math.exp(-((a-3.9)/.35)**2-((z-1.12)/.22)**2)-.010*math.exp(-((a-1.2)/.25)**2-((z-2.3)/.16)**2); return rr+d,z
    lean=Matrix.Rotation(math.radians(1.1),3,'Y')@Matrix.Rotation(math.radians(-.6),3,'X')
    def put(n,V,F,m,sm=True): return addmesh(n,[lean@Vector(v) for v in V],F,m,col,sm,e)
    def tube(z0,z1,r0,step=.03,lip=True):
        n=max(2,int((z1-z0)/step)); out=[(r0,z0+(z1-z0)*i/n) for i in range(n+1)]; pr=[(r0-.009,z0),(r0-.002,z0-.001)]+out; pr+=([(r0+.006,z1+.002),(r0+.010,z1+.008),(r0+.008,z1+.016),(r0,z1+.018),(r0-.008,z1+.014),(r0-.009,z1)] if lip else [(r0-.004,z1+.003),(r0-.009,z1)]); return pr+[(r0-.009,z1-(z1-z0)*i/6) for i in range(1,7)]
    V,F=lathe(tube(.34,1.66,R),160,f=oval); put('stack_tube_lower',V,F,M['orange'])
    V,F=lathe(tube(1.60,3.04,R-.0095),160,f=oval);
    pr=[(R+.0005,1.50),(R+.010,1.505),(R+.012,1.52),(R+.012,1.69),(R+.009,1.705),(R-.009,1.712)]; a=lathe(pr,160,f=oval); V,F=join([(V,F),a]); put('stack_tube_upper',V,F,M['orange'])

    parts=[]
    for z,h,rr in((.62,.20,R),(1.12,.20,R),(1.96,.20,R-.0095),(2.52,.20,R-.0095)):
        s=r.random()*TAU
        def ff(a,q,zz,z=z,s=s):
            q,zz=oval(a,q,zz); u=(a-s)/TAU; lift=.010*max(0,1-(1-u)*70)**2*(1 if zz>z else .25) if u>.98 else 0; return q+.0012+lift+.0009*max(0,min(1,(u-.965)*60)),zz+.003*math.sin(a+z*9)+(u-.5)*.006
        parts.append(lathe([(rr,z-h/2),(rr+.0004,z-h/2+.0004)]+[(rr+.0004,z-h/2+h*i/8) for i in range(1,8)]+[(rr+.0004,z+h/2-.0004),(rr,z+h/2)],200,f=ff,a0=s,a1=s+TAU+.10))
    V,F=join(parts); put('stack_tape',V,F,M['tape'])
    P=[]
    for k in range(8): a=TAU*k/8+.2; P.append(hexbolt(((R+.012)*math.cos(a),(R+.012)*math.sin(a),1.605),.009,(math.cos(a),math.sin(a),0)))
    for a in(.7,.7+PI): c=Vector((math.cos(a),math.sin(a),0)); P.append(box(c*(R+.006)+Vector((0,0,2.86)),(.012,.07,.05),Matrix.Rotation(a,3,'Z'),.003)); P.append(hexbolt(c*(R+.012)+Vector((0,0,2.86)),.010,c))
    V,F=join(P); put('stack_bolts',V,F,M['steel'],False)

    pr=[(R+.150,.075),(R+.146,.085)]+[(R+.140-.125*(i/18)+.010*math.sin(i*1.75),.09+.30*i/18) for i in range(19)]+[(R+.004,.40)]; V,F=lathe(pr,128,f=lambda a,q,z:(q+.010*MN.noise(Vector((math.cos(a)*2.5,math.sin(a)*2.5,z*7)))*(1 if z<.36 else .2),z)); put('stack_boot',V,F,M['rubber'])
    P=[]
    for z,q in((.375,R+.018),(.095,R+.150)): P.append(lathe([(q,z-.012),(q+.0025,z-.011),(q+.0025,z+.011),(q,z+.012)],96)); P.append(box((q*math.cos(.4)+.01,q*math.sin(.4)+.006,z),(.05,.022,.020),Matrix.Rotation(.4+PI/2,3,'Z'),.003))
    V,F=join(P); put('stack_clamps',V,F,M['steel'])

    P=[];w=.56
    for i in range(4):
        Rz=Matrix.Rotation(i*PI/2,3,'Z'); T=lambda c,d,b=.0015,X=None:P.append(box(Rz@Vector(c),d,Rz@X if X else Rz,b))
        T((0,w-.003,.040),(2*w,.006,.064)); T((0,w-.032,.070),(2*w-.012,.064,.006)); T((w-.045,w-.045,.004),(.15,.15,.008))
        T((0,w-.12,.070),(.05,.16,.006))
        for q in((w-.09,w-.02),(w-.02,w-.09)): P.append(hexbolt(Rz@Vector((*q,.008)),.011))
        for q in(-.3,0,.3): P.append(hexbolt(Rz@Vector((q,w-.036,.073)),.008))
        a=Rz@Vector((w-.06,w-.06,.075)); b=Rz@Vector((.245,.245,.60)); d=b-a; X=Vector((0,0,1)).rotation_difference(d.normalized()).to_matrix()@Matrix.Rotation(PI/4,3,'Z'); P.append(box((a+b)/2,(.032,.005,d.length),X,.0012)); P.append(box((a+b)/2+X@Vector((.0135,.0135,0)),(.005,.032,d.length),X,.0012)); P.append(hexbolt(b+Rz@Vector((.012,.012,-.02)),.008,Rz@Vector((.707,.707,0))))
    q=R+.0125; P.append(lathe([(q,.565),(q+.005,.566),(q+.005,.614),(q,.615)],96)); V,F=join(P); addmesh('stack_frame',V,F,M['steel'],col,False,e)

    sb=newmat('road_sandbag'); g=G(sb); p=g.obj(); wv=g.m('SINE',g.sep(p)[0]*TAU/.0042)*g.m('SINE',g.sep(p)[1]*TAU/.0042); n1=g.nz(p,7,5,.6); c=g.mix(g.ss(.35,.65,n1),(.20,.185,.15),(.050,.045,.038)); g.bsdf(Base_Color=c,Roughness=g.cl(.8-g.ss(.5,.7,n1)*.45),Normal=g.bump(wv*.0004+(n1-.5)*.006,1.))
    for k,(x,y,z,a) in enumerate(((-.60,.30,.155,1.45),(-.40,-.545,.150,.12))):
        V=[];F=[];n,m_=40,28
        for i in range(n+1):
            for j in range(m_):
                u=i/n*2-1;t=TAU*j/m_; L=.29; prof=(1-abs(u)**5)**.5*.95+.05; yy=.155*math.cos(t)*(prof*.75+.25); zz=.070*(abs(math.sin(t))**.7)*(1 if math.sin(t)>0 else -1)*prof; nn=MN.noise(Vector((u*2.2+k*7,yy*9,zz*9))); pk=.012*MN.noise(Vector((u*9,t*2,k*5)))*abs(u)**3; V.append(Vector((u*L*(1+.03*nn),yy*(1+.12*nn),zz*(1+.3*nn)+pk-.03*u*u*(1 if zz>0 else 0)+(.02*u if k else -.015*u))))
        for i in range(n):
            for j in range(m_): F.append((i*m_+j,i*m_+(j+1)%m_,(i+1)*m_+(j+1)%m_,(i+1)*m_+j))
        F+=[tuple(range(m_)),tuple(reversed(range(n*m_,n*m_+m_)))]; Rz=Matrix.Rotation(a,3,'Z'); V=[Rz@v+Vector((x,y,z)) for v in V]
        for v in V:
            o_=-(v.x if k==0 else v.y); v.z-=.075*float(ss(.50,.70,o_))+.02*float(ss(.5,.36,o_)); v.z=max(v.z,.004) if o_>.565 else v.z
        addmesh(f'stack_sandbag_{k+1}',V,F,sb,col,True,e)
    return e
def litter(M,col):
    r=random.Random(5); L=[]

    n,k=180,110;V=[];F=[]
    for j in range(k+1):
        v=j/k;ph=PI*(.02+.98*v)
        for i in range(n):
            a=TAU*i/n; d=Vector((math.cos(a)*math.sin(ph),math.sin(a)*math.sin(ph),math.cos(ph))); neck=math.exp(-(ph/.42)**2); pl=.055*neck*abs(MN.noise(Vector((math.cos(a)*5,math.sin(a)*5,ph*.7))))*2
            cr=0
            for q,(f,am) in enumerate(((2.3,.055),(5.1,.030),(10.7,.014),(23,.006))): cr+=am*(1-2.6*abs(MN.noise(d*f+Vector((q*7,3,1)))))
            rr=1+cr*(1-.7*neck); p=Vector((d.x*.27,d.y*.23,d.z*.20))*rr; s=1-.86*neck; p.x*=s+pl*3; p.y*=s+pl*3; p.z+=.13*neck*(.6+.4*math.exp(-(ph/.15)**2)); V.append(p)
    for j in range(k):
        for i in range(n): F.append((j*n+i,(j+1)*n+i,(j+1)*n+(i+1)%n,j*n+(i+1)%n))
    L.append(addmesh('trash_bag',V,F,M['bag'],col))

    R0,R1,h=.0275,.040,.108; pr=[(0,.004),(R0-.002,.004),(R0-.001,0),(R0,0)]+[(R0+(R1-R0)*i/22,h*i/22) for i in range(1,23)]+[(R1+.0022,h+.0004),(R1+.0030,h+.0020),(R1+.0018,h+.0036),(R1-.0004,h+.0030)]+[(R0-.0007+(R1-R0)*i/12,h*i/12+(.005 if i==0 else 0)) for i in range(12,-1,-1)]
    def crush(a,q,z): t=z/h; return q*(1-.42*math.exp(-((math.cos(a-.6)-1)/.35)**2)*ss(.15,.9,t)+.10*math.cos(2*a+.9)*t+.03*MN.noise(Vector((math.cos(a)*3,math.sin(a)*3,t*6)))),z-.012*t*max(0,math.cos(a-.6))**3
    V,F=lathe(pr,96,f=crush); L.append(addmesh('paper_cup',V,F,M['cup'],col))
    pr=[(0,.008),(.026,.008),(.030,.0085),(.031,.0125),(.0345,.0130),(.0365,.012),(.0372,.004),(.0405,.0025),(.0412,0),(.0402,-.0002),(.0395,.0016)]; V,F=lathe(pr,96,f=lambda a,q,z:(q*(1+.03*math.cos(2*a)),z+.004*math.cos(2*a+1)*q/.04)); L.append(addmesh('cup_lid',V,F,M['lid'],col))

    V=[];F=[];n=50
    for sd in(0,1):
        for i in range(n+1):
            for j in range(n+1):
                x,y=(i/n-.5)*.34,(j/n-.5)*.25; e=.006*MN.noise(Vector((x*30,y*30,2))); z=.016*MN.noise(Vector((x*7,y*7,1)))+.05*max(0,x-.09)**1.3*3+.005*MN.noise(Vector((x*25,y*25,4)))-sd*.0042; V.append(Vector((x+(e if i in(0,n) else 0),y+(e if j in(0,n) else 0),z)))
    q=(n+1)**2
    for i in range(n):
        for j in range(n): a=i*(n+1)+j; F+=[(a,a+n+1,a+n+2,a+1),(q+a,q+a+1,q+a+n+2,q+a+n+1)]
    for i in range(n):
        for a,b in((i,i+1),((i+1)*(n+1)+n,i*(n+1)+n),((i+1)*(n+1),i*(n+1))): F.append((a,b,q+b,q+a))
        a,b=n*(n+1)+i,n*(n+1)+i+1; F.append((b,a,q+a,q+b))
    L.append(addmesh('carton',V,F,M['card'],col)); return L

def _protos(n,seed,cuts=9,sub=2):
    """render script"""
    import bmesh
    r=random.Random(seed);L=[]
    for k in range(n):
        b=bmesh.new(); bmesh.ops.create_icosphere(b,subdivisions=sub,radius=1); sc=Vector((r.uniform(.8,1.2),r.uniform(.6,1),r.uniform(.45,.85))); pl=[(Vector((r.gauss(0,1),r.gauss(0,1),r.gauss(0,1))).normalized(),r.uniform(.42,.82)) for _ in range(cuts)]
        for v in b.verts:
            p=v.co.copy()
            for q,d in pl:
                e=p.dot(q)-d
                if e>0:p-=q*e
            p*=1+.10*MN.noise(p*2.1+Vector((k*5,0,0)))+.05*MN.noise(p*5+Vector((k*5,0,0))); v.co=Vector((p.x*sc.x,p.y*sc.y,p.z*sc.z))
        b.verts.ensure_lookup_table(); V=np.array([v.co for v in b.verts]); F=np.array([[v.index for v in f.verts] for f in b.faces]); b.free(); L.append((V,F))
    return L
def scatter(name,pts,protos,mat,col,seed,sink=.25):
    """render script"""
    r=np.random.default_rng(seed); VV=[];FF=[];n=0
    for x,y,z,s in pts:
        V,F=protos[r.integers(len(protos))]; M=np.array(Euler((r.normal(0,.5),r.normal(0,.5),r.random()*TAU)).to_matrix()); Q=(V@M.T)*s; Q[:,2]+=z-Q[:,2].min()-2*s*sink; Q[:,0]+=x; Q[:,1]+=y; VV.append(Q); FF.append(F+n); n+=len(V)
    if not VV: return None
    V=np.concatenate(VV).astype('f4');F=np.concatenate(FF).astype('i4'); me=bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set('co',V.ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index',F.ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start',np.arange(0,F.size,F.shape[1],dtype='i4')); me.update(); me.materials.append(mat); o=O.new(name,me); col.objects.link(o); return o

class Ground:
    """render script"""
    def __init__(s,o,xs,ys,Z,F): s.obj=o;s.xs=xs;s.ys=ys;s.Z=Z;s.F=F;s.parts=[o]
    def _ij(s,x,y): return min(len(s.ys)-1,max(0,int(np.searchsorted(s.ys,y)))),min(len(s.xs)-1,max(0,int(np.searchsorted(s.xs,x))))
    def z(s,x,y): return float(s.Z[s._ij(x,y)])
    def at(s,k,x,y): return float(s.F[k][s._ij(x,y)])
def _grow(o,F0,Z0,Z1,tt):
    """render script"""
    me=o.data; Q=lambda a,k:np.round(np.asarray(a,float)*k)/k; add=lambda n,t,k,v:me.attributes.new(n,t,'POINT').data.foreach_set(k,np.asarray(v).astype('f4').ravel())
    add('tt','FLOAT','value',tt); add('dz','FLOAT','value',np.where(tt<1e8,Z0-Z1,0))
    for n,cs in(('rdA',('th','dirt','water','pack')),('rdB',('s','w','fr','tar')),('rdC',('crk','tone','pnt','salt'))): add(n+'0','FLOAT_COLOR','color',np.stack([F0[c] for c in cs],-1))
    ng=bpy.data.node_groups.new(o.name+'_grow','GeometryNodeTree'); [ng.interface.new_socket('Geometry',in_out=q,socket_type='NodeSocketGeometry') for q in('INPUT','OUTPUT')]
    g=G.__new__(G); g.t=ng; g.N=ng.nodes; g.L=ng.links; g._p=None; gi=g.N.new('NodeGroupInput'); go=g.N.new('NodeGroupOutput')
    def na(n,t): x=g.N.new('GeometryNodeInputNamedAttribute'); x.data_type=t; x.inputs['Name'].default_value=n; return V_(g,next(q for q in x.outputs if q.enabled))
    fr=g.m('ROUND',V_(g,g.N.new('GeometryNodeInputSceneTime').outputs['Frame'])); bef=g.m('LESS_THAN',fr,na('tt','FLOAT')); sp=g.N.new('GeometryNodeSetPosition'); g.L.new(gi.outputs[0],sp.inputs['Geometry']); g.put(sp.inputs['Offset'],g.xyz(0,0,na('dz','FLOAT')*bef)); k=sp.outputs[0]
    for n in('rdA','rdB','rdC'):
        x=g.N.new('GeometryNodeStoreNamedAttribute'); x.data_type='FLOAT_COLOR'; x.domain='POINT'; x.inputs['Name'].default_value=n; g.L.new(k,x.inputs['Geometry']); g.put(x.inputs['Selection'],bef); g.put(next(q for q in x.inputs if q.name=='Value' and q.enabled),na(n+'0','FLOAT_COLOR')); k=x.outputs[0]
    g.L.new(k,go.inputs[0]); o.modifiers.new('grow','NODES').node_group=ng; o.cycles.use_motion_blur=False
def dress(g,M,col,kerbs,near,seed,ice=1.,suffix='',salt_n=14000,litter_at=None):
    """render script"""
    r=random.Random(seed); xs,ys=g.xs,g.ys; big=_protos(9,seed,9,2); sml=_protos(7,seed+1,7,1); P=[];Q=[];S=[]
    area=(xs[-1]-xs[0])*(ys[-1]-ys[0]); tries=int(area*26*ice)
    for _ in range(tries):
        x,y=r.uniform(xs[0]+.05,xs[-1]-.05),r.uniform(ys[0]+.02,ys[-1]-.02); rid,bk,pk=g.at('ridge',x,y),g.at('bank',x,y),g.at('pack',x,y)
        if r.random()>.05+.55*rid+.60*bk-.5*pk or g.F['z'][g._ij(x,y)]<-.03: continue
        s=min(.075,.008+r.expovariate(1/(.011+.012*bk)))
        if near and min(math.hypot(x-c[0],y-c[1])-c[2] for c in near)>5 and (s<.020 or r.random()<.55): continue
        (P if s>.020 else Q).append((x,y,g.z(x,y),s))
    for cx,cy,rad in near:
        for _ in range(int(900*ice)):
            a=r.random()*TAU;q=rad*1.25*math.sqrt(r.random()); x,y=cx+q*math.cos(a),cy+q*math.sin(a)
            if not(xs[0]<x<xs[-1] and ys[0]<y<ys[-1]) or g.at('pack',x,y)>.5 and r.random()<.8 or g.F['z'][g._ij(x,y)]<-.03: continue
            Q.append((x,y,g.z(x,y),.003+r.expovariate(1/.0035)))
        for _ in range(salt_n):
            a=r.random()*TAU;q=rad*1.2*math.sqrt(r.random()); x,y=cx+q*math.cos(a),cy+q*math.sin(a)
            if not(xs[0]<x<xs[-1] and ys[0]<y<ys[-1]) or g.at('salt',x,y)<r.random()*.9 or g.at('water',x,y)>.002 or g.F['z'][g._ij(x,y)]<-.03: continue
            S.append((x,y,g.z(x,y),r.uniform(.0011,.0026)*(1.6 if r.random()<.08 else 1)))
    cube=[]; rr=random.Random(4)
    for _ in range(6): v,f=box((0,0,0),(2*rr.uniform(.7,1.2),2*rr.uniform(.6,1),2*rr.uniform(.5,.9))); cube.append((np.array([[q*rr.uniform(.8,1.1) for q in p] for p in v]),np.array(f)))
    for n,p,pr,m,sk in(('ice_chunks',P,big,M['ice'],.22),('ice_crumbs',Q,sml,M['ice'],.2),('salt_grains',S,cube,M['salt'],.1)):
        o=scatter(n+suffix,p,pr,m,col,seed,sk)
        if o:
            if n!='salt_grains': o.data.shade_smooth()
            g.parts.append(o)
def kerb_mesh(name,x,sg,ys,datum,seed,M,col,gaps=()):
    """render script"""
    r=random.Random(seed);V=[];F=[];y=ys[0]
    while y<ys[-1]-.02:
        l=min(r.uniform(1.5,2.4),ys[-1]-y); l=l if ys[-1]-y-l>.4 else ys[-1]-y; y1=y+l
        if not any(a<(y+y1)/2<b for a,b in gaps):
            dz,dx,tw=r.gauss(0,.003),r.gauss(0,.003),r.gauss(0,.0015); n=max(4,int(l/.035)); pr=[(0,-.22)]+[(.0,-.20+.185*i/7) for i in range(8)]+[(.003,-.006),(.010,-.0008),(.022,0)]+[(.022+.106*i/5,0) for i in range(1,6)]+[(.143,-.001),(.150,-.008),(.152,-.10)]; m=len(pr); b=len(V)
            for i in range(n+1):
                yy=y+.004+(l-.008)*i/n; e=min(i,n-i)*l/n
                for u,z in pr:
                    q=Vector((u*9+seed,yy*9,z*9)); c=max(0,MN.noise(q*.55+Vector((3,1,2)))-.18)*.045 if z>-.03 and u<.06 else 0; en=.010*max(0,1-e/.02)*(1 if z>-.02 else .4); rough=.0022*MN.noise(q*4)+.0035*MN.noise(q*1.3); V.append((x+sg*(u+c+rough+dx+tw*(i/n-.5)*8*0),yy,.152+z-c*.9-en*.5+rough*.7+dz+tw*(i/n-.5)+(datum(x,yy) if callable(datum) else datum or 0)))
            for i in range(n):
                for j in range(m-1): q=(b+i*m+j,b+(i+1)*m+j,b+(i+1)*m+j+1,b+i*m+j+1); F.append(q if sg<0 else q[::-1])
            F+=[tuple(range(b,b+m))[::(1 if sg<0 else -1)],tuple(range(b+n*m,b+n*m+m))[::(-1 if sg<0 else 1)]]
        y=y1
    return addmesh(name,V,F,M['kerb'],col)

def load(names=None):
    """render script"""
    if 'road_snow_slush' not in bpy.data.materials or 'manhole_cover' not in O:
        with bpy.data.libraries.load(BLEND,link=False) as(a,b): b.collections=['KIT_road']
    c=bpy.data.collections['KIT_road']; return {o.name.split('.')[0]:o for o in c.all_objects}
MATK={'kerb':'road_kerb_granite','ice':'road_snow_ice','salt':'road_snow_salt','iron':'road_cast_iron'}
def _col(n):
    c=bpy.data.collections.get(n) or bpy.data.collections.new(n)
    if n not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(c)
    return c
def _clone(root,col,at,rz=0,suffix=''):
    mp={}
    def rec(o,p):
        q=o.copy(); col.objects.link(q); mp[o]=q; q.parent=p; q.matrix_parent_inverse=o.matrix_parent_inverse.copy(); q.hide_render=q.hide_viewport=False
        for k in o.children: rec(k,q)
        return q
    q=rec(root,None); q.location=at; q.rotation_euler=(0,0,rz); return q
_CX=np.array([-8.6,-8.2,-7.5,-6.5,-5,-4,-3,-2,-1,0,1,2,3,4,5,6.5,7.5,8.2,8.6]);_CZ=np.array([.01,.006,.024,.048,.077,.093,.107,.113,.118,.122,.118,.113,.107,.093,.077,.048,.024,.006,.01])
def canal_z(x,y=0):
    """render script"""
    z=np.interp(x,_CX,_CZ)-.042; return float(z) if np.ndim(z)==0 else z
def bury(name,x,y,depth=.45,margin=.02):
    """render script"""
    o=O.get(name)
    if not o: print('NOTE 没有',name); return
    if o.data.users>1: o.data=o.data.copy()
    n=len(o.data.vertices); c=np.empty(n*3,'f4'); o.data.vertices.foreach_get('co',c); c=c.reshape(-1,3); M=np.array(o.matrix_world); w=c@M[:3,:3].T+M[:3,3]; k=(w[:,0]>x[0]-margin)&(w[:,0]<x[1]+margin)&(w[:,1]>y[0]+margin)&(w[:,1]<y[1]-margin); w[k,2]-=depth; c=(w-M[:3,3])@np.linalg.inv(M[:3,:3]).T; o.data.vertices.foreach_set('co',c.astype('f4').ravel()); o.data.update(); print('NOTE 压低',name,int(k.sum()))
OLD={'canal':['雪泥snow','冰碴snow','刹车印','车辙_','蒸汽烟囱','蒸汽_烟囱','蒸汽_漏','雪.','雪','water_manhole_cover.003'],'madison':['脏雪路','雪堆','雪花_街上','雪花_半空','雪花_窗前','近雪','贴镜雪']}
def hide_old(which):
    n=0
    for o in list(bpy.context.scene.objects):
        for k in OLD[which]:
            if o.name==k or (k.endswith(('.','_','印')) and o.name.startswith(k)): o.hide_render=o.hide_viewport=True; n+=1; break
    print('NOTE 藏掉旧物',which,n); return n
def lay(x=(-8.4,8.4),y=(-9,38),datum=0.,tracks=(),lanes=(-2.0,2.7),kerbs=((-8.4,-1),(8.4,1)),gaps=(),fine=((0,0,3.),),step=.012,coarse=.075,bury_=None,manholes=(),seed=8,fresh=None,amount=1.,wetness=1.,litter_=None,name='ROAD',max_points=900000,**k):
    """render script"""
    bury_=k.pop('bury',bury_); KO=load(); col=_col('KIT_'+name); kc=bpy.data.collections['KIT_road']; m=bpy.data.materials['road_snow_slush']; M={a:bpy.data.materials[b] for a,b in MATK.items()}
    if fresh is not None: m.node_tree.nodes['FRESH'].outputs[0].default_value=fresh
    out=[1.05 if any(abs(kx-x[i])<.01 for kx,_ in kerbs) else 0 for i in(0,1)]; X0,X1=x[0]-out[0],x[1]+out[1];
    while True:
        xs=coords(X0,X1,[(c[0],c[2]) for c in fine],step,coarse); ys=coords(y[0],y[1],[(c[1],c[2]) for c in fine],step,coarse)
        if len(xs)*len(ys)<=max_points: break
        step*=1.12; coarse*=1.03
    per=(48.,48.); T=[]
    for i,c in enumerate(lanes): T+=lane_tracks(c,y[0],y[1],48.,seed*13+i)
    for q in np.arange(y[0]+2,y[1]-6,19.): T+=cross_tracks(lanes[0]+.3,lanes[-1]-.3,q,q+17,seed+int(q)) if len(lanes)>1 else []
    T+=list(tracks); r=random.Random(seed+3); pt=[(r.uniform(x[0]+1.5,x[1]-1.5),yy+r.uniform(0,3),r.uniform(.9,1.6),r.uniform(1.2,2.6),r.gauss(0,.04),r.choice([.62,.72,1.35]),r.gauss(0,.004)) for yy in np.arange(y[0]+1,y[1]-2,7.)]
    pnt_=[('y',(x[0]+x[1])/2+.35,.11,3.0,9.0)]; nck=2+2*int((y[1]-y[0])/12); F=field(xs,ys,T,kerbs,gaps,per,seed,manholes,pnt_,pt,nck,amount,wetness)
    if not callable(datum): dz=float(datum); datum=lambda a,b,dz=dz:a*0+dz
    dat=lambda a,b:datum(np.clip(a,x[0],x[1]),b); o,Z=grid_mesh(name+'_surface',xs,ys,F,dat,m); col.objects.link(o); g=Ground(o,xs,ys,Z,F)
    timed=[t for t in T if t.tf]
    if timed:
        F0=field(xs,ys,[t for t in T if not t.tf],kerbs,gaps,per,seed,manholes,pnt_,pt,nck,amount,wetness); tt=np.full(Z.shape,1e9)
        for t,d,s_,_ in stamp(xs,ys,timed): cum=np.r_[0,np.cumsum(np.hypot(*np.diff(t.p,axis=0).T))]; tt=np.where(d<t.w*1.75,np.minimum(tt,np.interp(s_,cum,t.tf)),tt)
        XX,YY=np.meshgrid(xs,ys); _grow(o,F0,F0['z']+dat(XX,YY),Z,tt); g.F0=F0
    for i,(kx,sg) in enumerate(kerbs): g.parts.append(kerb_mesh(f'{name}_kerb_{i}',kx,sg,ys,lambda a,b,q=float(dat(np.array(kx),0)):q,seed+i,M,col,gaps))
    dress(g,M,col,kerbs,fine,seed+20,suffix='_'+name)
    for i,(mx,my) in enumerate(manholes): g.parts.append(_clone(KO['MANHOLE'],col,(mx,my,float(dat(np.array(mx),my))-.004),r.random()*TAU))

    for kx,sg in kerbs:
        for yy in(litter_ if litter_ is not None else np.arange(y[0]+4,y[1]-1,9.)):
            yy=yy+r.uniform(-2,2)
            if any(a-1<yy<b+1 for a,b in gaps): continue
            for nm,du,sc,dz,rx in(('trash_bag',.30,1.,.02,.4),('paper_cup',.72,1.,.012,1.35),('cup_lid',.95,1.,.004,.3),('carton',.60,1.,.01,.25)):
                if nm!='trash_bag' and r.random()<.35: continue
                px,py=kx-sg*(du+r.uniform(-.12,.12)),yy+r.uniform(-.5,.5); q=KO[nm].copy(); col.objects.link(q); q.parent=None; q.hide_render=False; q.location=(px,py,g.z(px,py)+dz); q.rotation_euler=(rx+r.gauss(0,.2),r.gauss(0,.25),r.random()*TAU); g.parts.append(q)
    if bury_: bury(bury_,(x[0],x[1]),y)
    for q in [q for q in kc.all_objects if q]: q.hide_render=q.hide_viewport=True
    print('NOTE 路面',name,len(ys),'x',len(xs),'=',len(ys)*len(xs),'点'); return g
def stack(at=(0,0,0),rz=0): KO=load(); return _clone(KO['STACK'],_col('KIT_STACK'),at,rz)

def steam(f0,f1,wind=(-.9,.4),strength=1.,at=(0,0,3.06),r0=.27,rise=1.0,speed=1.9,height=5.5,spread=.235,curl=1.,density=9.,seed=1,name='steam',fps=None):
    """render script"""
    sc=bpy.context.scene; fps=fps or sc.render.fps; sc.cycles.volume_bounces=max(2,sc.cycles.volume_bounces); sc.cycles.transparent_max_bounces=max(16,sc.cycles.transparent_max_bounces)
    ws=math.hypot(*wind); W=Vector((wind[0]/ws,wind[1]/ws,0)) if ws>1e-4 else Vector((1,0,0)); end=W*(height*ws/max(.05,rise))+Vector((0,0,height)); end=end if end.length<9 else end*(9/end.length); L=end.length; D=end/L; U=(Vector((0,0,1))-D*D.z); U=U.normalized() if U.length>1e-3 else Vector((0,1,0)); Q=D.cross(U); tilt=math.sqrt(max(0,1-D.z**2)); B=.17*L*tilt
    R=lambda u:r0+spread*u*(1-.25*u/L); bow=lambda u:B*math.sin(PI*(max(u,0)/L)**.62)
    V=[];F=[];n1,n2=22,20
    for i in range(n1+1):
        u=-.04+(L+.04)*(i/n1)**1.3; r=R(max(u,0))*(1.12+.45*min(1,max(u,0)/(4*r0)))
        for j in range(n2): a=TAU*j/n2; p=D*u+U*(bow(u)+r*math.cos(a))+Q*r*math.sin(a); V.append((p.x,p.y,max(p.z,-at[2]+.03) if at[2]<1.5 else p.z))
    for i in range(n1):
        for j in range(n2): a,b=i*n2+j,i*n2+(j+1)%n2; F.append((a,b,b+n2,a+n2))
    F+=[tuple(reversed(range(n2))),tuple(range(n1*n2,n1*n2+n2))]
    m=bpy.data.materials.new(name+'_vol'); g=G(m); P=g.obj(); T=g.val('T',0.); A=g.val('AMP',1.)
    for f in(f0,f1): T.k.default_value=40+seed*17+(f-f0)/fps; T.k.keyframe_insert('default_value',frame=f)
    for f,v in(strength if isinstance(strength,(list,tuple)) else [(f0,strength)]): A.k.default_value=v; A.k.keyframe_insert('default_value',frame=f)
    act=m.node_tree.animation_data.action
    for c in [c for l in act.layers for s_ in l.strips for b_ in s_.channelbags for c in b_.fcurves]:
        for k in c.keyframe_points: k.interpolation='LINEAR'
        c.extrapolation='LINEAR' if len(c.keyframe_points)==2 and 'T' in c.data_path.split('"')[1::2] else 'CONSTANT'
    dot=lambda v:V_(g,g.vm('DOT_PRODUCT',P,tuple(v)).k.node.outputs['Value'])
    u=g.mx(dot(D),0); e=u/L; r=r0+spread*u*(1-.25*e); v=dot(U)-g.m('SINE',(e**.62)*PI)*B; w=dot(Q); h=u-T*speed

    lo=lambda off,sc_:g.nz(g.xyz(h*sc_+off,T*.13,seed*3.1),1.,2,.5)-.5
    far=g.ss(.3,L*.6,u); v=v+lo(3,.55)*r*1.5*far; w=w+lo(19,.5)*r*2.0*far; puff=g.ss(.30,.62,g.nz(g.xyz(h*(.42/r0*.27),0,seed*7.),1.,2,.5),.55,1.12)
    rho=g.m('SQRT',v*v+w*w)/r

    lam=2.6*r0; hh=h+w*.45+v*.20+lo(41,.9)*r0*2.4; ph=hh/lam; dh=(ph-g.m('FLOOR',ph)-.5)*lam/r; dr=rho-.74; q=(dh*dh+dr*dr)/.20; th=g.m('EXPONENT',-q)*(3.6*curl)*g.ss(.0,1.6*r0,u)*g.ss(L*.75,L*.25,u); co=g.m('COSINE',th); si=g.m('SINE',th)
    r2=.74+co*dr-si*dh; h2=h+(co*dh+si*dr-dh)*r; k=g.m('ABSOLUTE',r2)/g.mx(rho,.06); c=g.xyz(h2/r0,v*k/r0,w*k/r0)

    n0=g.N.new('ShaderNodeTexNoise'); n0.noise_dimensions='4D'; g.put(n0.inputs['Vector'],c); g.put(n0.inputs['W'],T*.22); n0.inputs['Scale'].default_value=.62; n0.inputs['Detail'].default_value=1.
    cw=g.vm('ADD',c,g.vm('SCALE',g.vm('SUBTRACT',V_(g,n0.outputs['Color']),(.5,.5,.5)),1.25+0*T))
    l1=1-g.vo(cw,1.15,'F1'); l2=1-g.vo(cw,2.7,'F1'); f1=g.nz(cw,1.35,4,.62); f2=g.nz(g.vm('ADD',cw,g.xyz(T*.10,7,T*.06)),.55,3,.60); l3=f2*1.15+.05
    nr=g.ss(5*r0,1.2*r0,u); lob=(l1*.70+l2*.35)*nr+(l3*.75+l1*.30)*(1-nr)
    sh=(1-g.mx(r2,rho*.72))+(lob-.62)*(.55+.55*far)+(f1-.5)*(.30+.55*far)+(f2-.5)*1.1*far-.10*far
    wd=.07+.26*far; a=g.ss(.16,.16+wd,sh)*g.ss(1.38,1.05,rho)
    core=.55+.9*g.ss(.2,.9,sh)*(f1*.8+.35); dn=a*core*(r0/r)**1.25*puff*g.ss(-.02,.05,dot(D))*g.ss(1.,.62,e+(f2-.5)*.5)*A*density
    vol=g.nd('ShaderNodeVolumeScatter',{'Color':(.985,.985,.985,1),'Density':dn,'Anisotropy':.52}); g.L.new(vol.outputs[0],g.out.inputs['Volume'])
    o=addmesh(name,V,F,m,_col('KIT_STEAM'),False); o.location=at; return o

def _flake(name,plates,arms,rad,seed,mat):
    """render script"""
    r=random.Random(seed);V=[];F=[]
    st=Vector((r.uniform(.7,1.25),r.uniform(.55,1.),r.uniform(.35,.7)))
    for k in range(plates):
        c=Vector((r.gauss(0,.26)*st.x,r.gauss(0,.26)*st.y,r.gauss(0,.24)*st.z)) if k else Vector(); M=Euler((r.gauss(0,.7),r.gauss(0,.7),r.random()*TAU)).to_matrix(); s=r.uniform(.22,.48) if plates>1 else .5; b=len(V); V.append(c)
        for i in range(arms*2): a=TAU*i/(arms*2); q=s*(r.uniform(.75,1.1) if i%2==0 else r.uniform(.30,.55))*(.35 if r.random()<.12 else 1); V.append(c+M@Vector((q*math.cos(a),q*math.sin(a),r.uniform(-.09,.09)*s)))
        F+=[(b,b+1+i,b+1+(i+1)%(arms*2)) for i in range(arms*2)]
    me=bpy.data.meshes.new(name); me.from_pydata([tuple(v*rad*2) for v in V],[],F); me.materials.append(mat); return O.new(name,me)
def _path(o,frames):
    """render script"""
    ch=[];p=o
    while p: ch.append(p); p=p.parent
    def fc(q):
        a=q.animation_data and q.animation_data.action
        return {(c.data_path,c.array_index):c for l in a.layers for s in l.strips for b in s.channelbags for c in b.fcurves if b.slot==q.animation_data.action_slot} if a else {}
    if any(q.constraints or (q.animation_data and len(q.animation_data.drivers)) for q in ch):
        sc=bpy.context.scene;now=sc.frame_current;R=[]
        for f in frames: sc.frame_set(f); R.append(o.matrix_world.copy())
        sc.frame_set(now); return R
    C=[fc(q) for q in ch]; R=[]
    for f in frames:
        W=Matrix()
        for q,c in reversed(list(zip(ch,C))):
            gv=lambda path,v:[c[path,i].evaluate(f) if (path,i) in c else x for i,x in enumerate(v)]
            from mathutils import Quaternion
            ro=Quaternion(gv('rotation_quaternion',q.rotation_quaternion)).normalized() if q.rotation_mode=='QUATERNION' else Euler(gv('rotation_euler',q.rotation_euler),q.rotation_mode if len(q.rotation_mode)==3 else 'XYZ').to_quaternion()
            W=W@(q.matrix_parent_inverse if q.parent else Matrix())@Matrix.LocRotScale(Vector(gv('location',q.location)),ro,Vector(gv('scale',q.scale)))
        R.append(W)
    return R
def snow(cam,frames=(1,240),density=1.,wind=(-.8,.3),seed=8,avoid=(),ground=0.,streak=.35,near=1.,size=1.,fps=None,name='snow'):
    """render script"""
    sc=bpy.context.scene; fps=fps or sc.render.fps; col=_col('KIT_SNOW'); f0,f1=frames; fr=range(f0-1,f1+2); P=_path(cam,fr); H=[]
    for tag,dist,zh in(('cam',0,0),('far',17.,8.0),('mid',2.9,2.3),('near',.52,0)):
        e=O.new(f'{name}_hold_{tag}',None); col.objects.link(e); e.empty_display_size=.1; H.append(e)
        for f,M in zip(fr,P):
            e.location=M.translation+(M.to_3x3()@Vector((0,0,-1))).normalized()*dist; e.location.z=max(e.location.z,ground+zh) if zh else e.location.z; e.keyframe_insert('location',frame=f-.5)
        a=e.animation_data.action
        for c in [c for l in a.layers for s in l.strips for b in s.channelbags for c in b.fcurves]:
            for k in c.keyframe_points: k.interpolation='CONSTANT'
    mt=bpy.data.materials.get('snow_flake')
    if not mt:
        mt=bpy.data.materials.new('snow_flake'); g=G(mt); a=g.nd('ShaderNodeBsdfDiffuse',{'Color':(.88,.90,.93,1)}); b=g.nd('ShaderNodeBsdfTranslucent',{'Color':(.90,.92,.95,1)}); c=g.nd('ShaderNodeMixShader',{0:.62}); g.L.new(a.outputs[0],c.inputs[1]); g.L.new(b.outputs[0],c.inputs[2]); d=g.nd('ShaderNodeBsdfGlossy',{'Color':(.9,.92,.95,1),'Roughness':.25}); x=g.nd('ShaderNodeMixShader',{0:.07}); g.L.new(c.outputs[0],x.inputs[1]); g.L.new(d.outputs[0],x.inputs[2]); g.L.new(x.outputs[0],g.out.inputs[0])
    out=[]; wd=Vector((wind[0],wind[1],0)); r=np.random.default_rng(seed)

    for i,(tag,B,n,(s0,s1),(v0,v1),amp,dmin,(pl,ar)) in enumerate((('far',(42.,42.,17.),30000*density,(.0045,.0105),(.8,1.5),.09,5.5,(3,3)),('mid',(7.2,7.2,5.4),2300*density,(.0035,.0110),(.65,1.35),.05,.85,(6,3)),('near',(1.25,1.25,1.0),30*density*near,(.0045,.0130),(.55,1.15),.022,.13,(13,6)))):
        n=max(1,int(n)); pc=_col_hidden(f'{name}_proto_{tag}');
        for k in range(8): pc.objects.link(_flake(f'{name}_{tag}_{k}',max(1,pl+(k%3)-1),ar,.5,seed*100+i*10+k,mt))
        me=bpy.data.meshes.new(f'{name}_{tag}'); me.vertices.add(n); me.vertices.foreach_set('co',(r.random((n,3))*B).astype('f4').ravel())
        for a in('ra','rb'): at=me.attributes.new(a,'FLOAT_VECTOR','POINT'); at.data.foreach_set('vector',r.random((n,3)).astype('f4').ravel())
        o=O.new(f'{name}_{tag}',me); col.objects.link(o); ng=bpy.data.node_groups.new(f'{name}_{tag}','GeometryNodeTree'); ng.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry'); ng.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
        g=G.__new__(G); g.t=ng; g.N=ng.nodes; g.L=ng.links; g._p=None; gi=g.N.new('NodeGroupInput'); go=g.N.new('NodeGroupOutput')
        at=lambda nm:g.sep(V_(g,_na(g,nm)))
        def loc(ob): x=g.N.new('GeometryNodeObjectInfo'); x.transform_space='ORIGINAL'; x.inputs[0].default_value=ob; return V_(g,x.outputs['Location'])
        fm=V_(g,g.N.new('GeometryNodeInputSceneTime').outputs['Frame']); hold=g.m('ROUND',fm); t=(hold+(fm-hold)*streak)/fps
        a1,a2,a3=at('ra'); b1,b2,b3=at('rb'); big=a1**2.6; fall=(v0+(v1-v0)*(big*.6+a2*.4)); ws=.75+.5*a3
        gu=.55*g.m('SINE',t*.83+seed)+.32*g.m('SINE',t*1.91+seed*2.3)+.10*g.m('SINE',t*4.3)
        om=2.0+4.5*b1; fx=g.m('SINE',t*om+b2*TAU)*amp*(.3+a2); fy=g.m('COSINE',t*om*.83+b3*TAU)*amp*(.3+a3); fz=g.m('SINE',t*om*2+b2*TAU)*amp*.22
        X=wd.x*(t*ws+gu*.6)+fx; Y=wd.y*(t*ws+gu*.6)+fy; Z=fz-t*fall; p0=V_(g,g.N.new('GeometryNodeInputPosition').outputs[0]); pw=g.vm('ADD',p0,g.xyz(X,Y,Z)); ctr=loc(H[i+1]); hb=Vector(B)/2; wr=g.N.new('ShaderNodeVectorMath'); wr.operation='WRAP'; g.put(wr.inputs[0],g.vm('SUBTRACT',pw,ctr)); wr.inputs[1].default_value=hb; wr.inputs[2].default_value=-hb; rel=V_(g,wr.outputs[0])
        hc=loc(H[0]); shift=g.vm('SCALE',g.vm('SUBTRACT',loc(cam),hc),1-streak); pos=g.vm('ADD',rel,ctr)
        rx,ry,rz=g.sep(g.vm('ABSOLUTE',g.vm('DIVIDE',rel,tuple(hb)))); ed=g.ss(1.,.88,g.mx(rx,g.mx(ry,rz))); dc=V_(g,g.vm('DISTANCE',pos,hc).k.node.outputs['Value']); ed=ed*g.ss(dmin,dmin*1.25,dc)*g.ss(ground,ground+.03,g.sep(pos)[2])
        for ob,lo,hi in avoid:
            oi=g.N.new('GeometryNodeObjectInfo'); oi.transform_space='ORIGINAL'; oi.inputs[0].default_value=ob; iv=g.N.new('FunctionNodeInvertMatrix'); g.L.new(oi.outputs['Transform'],iv.inputs[0]); tp=g.N.new('FunctionNodeTransformPoint'); g.put(tp.inputs[0],pos); g.L.new(iv.outputs[0],tp.inputs[1]); lx,ly,lz=g.sep(V_(g,tp.outputs[0])); ins=1.
            for q,l_,h_ in zip((lx,ly,lz),lo,hi): ins=ins*g.m('GREATER_THAN',q,l_)*g.m('LESS_THAN',q,h_)
            ed=ed*(1-ins)
        sp=g.N.new('GeometryNodeSetPosition'); g.L.new(gi.outputs[0],sp.inputs['Geometry']); g.put(sp.inputs['Position'],g.vm('ADD',pos,shift))
        ci=g.N.new('GeometryNodeCollectionInfo'); ci.inputs[0].default_value=pc; ci.inputs['Separate Children'].default_value=True; ci.inputs['Reset Children'].default_value=True
        ip=g.N.new('GeometryNodeInstanceOnPoints'); g.L.new(sp.outputs[0],ip.inputs['Points']); g.L.new(ci.outputs[0],ip.inputs['Instance']); ip.inputs['Pick Instance'].default_value=True; g.put(ip.inputs['Instance Index'],g.m('FLOOR',b3*7.99))
        sg=lambda q:(q-.5)*2
        er=g.N.new('FunctionNodeEulerToRotation'); g.put(er.inputs[0],g.xyz(b1*TAU+t*sg(a2)*3.2,b2*TAU+t*sg(a3)*2.6,b3*TAU+t*sg(b1)*2.0)); g.L.new(er.outputs[0],ip.inputs['Rotation']); sz=(s0+(s1-s0)*big)*ed*size*(1+.25*sg(b2)); g.put(ip.inputs['Scale'],g.xyz(sz,sz,sz)); g.L.new(ip.outputs[0],go.inputs[0]); mo=o.modifiers.new('snow','NODES'); mo.node_group=ng; out.append(o)
    return out
def _na(g,nm): n=g.N.new('GeometryNodeInputNamedAttribute'); n.data_type='FLOAT_VECTOR'; n.inputs['Name'].default_value=nm; return next(o for o in n.outputs if o.enabled)
def _col_hidden(n): return bpy.data.collections.new(n)

SRC={'worn_asphalt':['Diffuse','Displacement'],'asphalt_02':['Displacement'],'snow_03':['Displacement'],'rust_coarse_01':['Diffuse']}
def _textures(tmp):
    import subprocess,json,urllib.request
    os.makedirs(tmp,exist_ok=True); get=lambda u:urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'kit-fetch/1.0'}),timeout=120).read()
    for k,ms in SRC.items():
        for q in ms:
            f=f'{tmp}/{k}_{q}.jpg'
            if not os.path.exists(f): d=json.loads(get('https://api.polyhaven.com/files/'+k)); open(f,'wb').write(get(d[q]['2k']['jpg']['url']))
    code="""import sys;from PIL import Image,ImageOps
t=sys.argv[1]+'/';L=lambda n:ImageOps.autocontrast(Image.open(t+n+'_Displacement.jpg').convert('L'),cutoff=.2)
Image.merge('RGB',(L('worn_asphalt'),L('snow_03'),L('asphalt_02'))).save(t+'road_heights.jpg',quality=80,subsampling=0)
Image.open(t+'worn_asphalt_Diffuse.jpg').convert('RGB').save(t+'road_asphalt.jpg',quality=72)
Image.open(t+'rust_coarse_01_Diffuse.jpg').convert('RGB').resize((1024,1024),3).save(t+'road_rust.jpg',quality=84)"""
    subprocess.check_call(['python3','-c',code,tmp],env={k:v for k,v in os.environ.items() if not k.startswith('PYTHON')}); im={}
    for n in('road_heights','road_asphalt','road_rust'):
        i=bpy.data.images.load(f'{tmp}/{n}.jpg'); i.name=n; i.colorspace_settings.name='Non-Color' if n=='road_heights' else 'sRGB'; i.pack(); im[n]=i
    return im
def build(tmp):
    global O; bpy.ops.wm.read_factory_settings(use_empty=True); O=bpy.data.objects; col=bpy.data.collections.new('KIT_road'); bpy.context.scene.collection.children.link(col); im=_textures(tmp); mr=mat_road(im); M=mat_simple(im)
    kb=((6.,1),); T=lane_tracks(-4.1,-6,6,12.,1)+lane_tracks(-.6,-6,6,12.,2)+lane_tracks(2.9,-6,6,12.,3,2)+cross_tracks(-1.6,1.1,-5.9,5.9,4); pt=[(-1.9,2.3,1.25,2.1,.02,.62,.004),(1.2,-2.6,1.7,1.1,-.03,1.38,-.005)]; mh=[(1.15,-.7)]; pn_=[('y',-2.35,.11,3.0,9.0),('y',4.35,.10,12.,0)]
    for nm,st,co,fi in(('road_tile',.017,.065,[(1.2,-1.0,1.9)]),('road_tile_far',.1,.1,[])):
        xs=coords(-6,7.05,[(c[0],c[2]) for c in fi],st,co); ys=coords(-6,6,[(c[1],c[2]) for c in fi],st,co); F=field(xs,ys,T,kb,(),(12.,12.),8,mh,pn_,pt); o,Z=grid_mesh(nm,xs,ys,F,0.,mr); col.objects.link(o)
        if nm=='road_tile': g=Ground(o,xs,ys,Z,F); dress(g,M,col,kb,[(1.2,-1.6,1.9)],21)
        else: o.hide_render=o.hide_viewport=True
    kerb_mesh('road_kerb',6.,1,np.array([-6.,6.]),0.,31,M,col); e=manhole(M,col); e.location=(1.15,-.7,-.004); s=stack_build(M,col); s.location=(-3.,0,.0)
    L=litter(M,col); D={o.name:o for o in L}
    def put(n,x,y,dz,rot): o=D[n]; o.location=(x,y,g.z(x,y)+dz); o.rotation_euler=rot
    put('trash_bag',5.62,-1.9,-.02,(.55,-.35,.8)); put('paper_cup',4.78,-2.15,.030,(1.42,.1,2.2)); put('cup_lid',4.45,-1.55,.004,(.12,.2,0)); put('carton',5.15,-.7,.012,(-.12,-.22,.6))
    t=bpy.data.texts.new('road.py'); t.from_string(open(os.path.abspath(__file__)).read())
    for o in col.all_objects: o['kit']='road'
    bpy.data.orphans_purge(do_recursive=True); nf=sum(len(o.data.polygons) for o in col.all_objects if o.type=='MESH'); bpy.ops.wm.save_as_mainfile(filepath=BLEND,compress=True,relative_remap=False); print('NOTE 面',nf,'MB',round(os.path.getsize(BLEND)/1e6,2))
    for o in sorted(col.all_objects,key=lambda o:-len(o.data.polygons) if o.type=='MESH' else 0): print('NOTE',o.name,o.type,len(o.data.polygons) if o.type=='MESH' else '',[round(q,3) for q in o.dimensions])
if __name__=='__main__' and '--' in sys.argv and 'build' in sys.argv: build(os.environ.get('KIT_TMP','/tmp/claude-0/s/198428652210/scratchpad/kit/road/ph'))
