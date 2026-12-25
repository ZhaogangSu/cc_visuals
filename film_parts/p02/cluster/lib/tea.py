"""render script"""
import bpy,math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
D=bpy.data;PI=math.pi;TAU=2*PI
def _link(o,p=None):
    bpy.context.scene.collection.objects.link(o)
    if p: o.parent=p
    return o
def _ss(x,a,b): u=np.clip((x-a)/(b-a),0,1);return u*u*(3-2*u)
def _waves(seed,lo,hi,k=22):
    """render script"""
    R=np.random.default_rng(seed);lam=np.exp(R.uniform(math.log(lo),math.log(hi),k));a=R.uniform(0,TAU,k);p=R.uniform(0,TAU,k);w=(lam/hi)**.6;w/=math.sqrt((w*w).sum()/2)
    def f(x,y):
        o=np.zeros(np.broadcast(x,y).shape)
        for i in range(k): o+=w[i]*np.sin(TAU/lam[i]*(x*math.cos(a[i])+y*math.sin(a[i]))+p[i])
        return o*.6
    return f
def _union(x,y,B,k):
    """render script"""
    s=np.zeros(x.shape)
    for cx,cy,r in B:
        if r>0: s+=np.exp(np.clip((r-np.hypot(x-cx,y-cy))/k,-60,60))
    return k*np.log(s+1e-26)
def _soft(d,k):
    for _ in range(k):
        for ax in(0,1):q=np.pad(d,[(1,1) if i==ax else (0,0) for i in(0,1)],mode='edge');d=(np.take(q,range(0,d.shape[ax]),ax)+2*d+np.take(q,range(2,d.shape[ax]+2),ax))*.25
    return d
def _bake(name,F,frames,shape,m,parent=None,loc=None,rz=0.,keep=None):
    """render script"""
    fps=bpy.context.scene.render.fps;Vs=[np.asarray(shape((f-1)/fps),np.float32) for f in frames];F=np.asarray(F)
    if keep is not None:
        ok=keep(Vs);F=F[ok[F].any(1)];u=np.unique(F);re=np.zeros(len(ok),int);re[u]=np.arange(len(u));F=re[F];Vs=[v[u] for v in Vs]
    me=D.meshes.new(name);me.from_pydata(Vs[0].tolist(),[],F.tolist());me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));me.materials.append(m)
    o=_link(D.objects.new(name,me),parent)
    if loc is not None:o.location=loc
    o.rotation_euler=(0,0,rz)
    for i,v in enumerate(Vs): k=o.shape_key_add(name='%d'%frames[i],from_mix=False);k.interpolation='KEY_LINEAR';k.data.foreach_set('co',v.ravel())
    K=me.shape_keys;K.use_relative=False
    for f,kb in zip(frames,K.key_blocks): K.eval_time=kb.frame;K.keyframe_insert('eval_time',frame=f)
    _linear(K);f0=frames[0]
    for f,h in((1,True),(f0,False)):
        if f==1 and f0<=1:continue
        o.hide_render=h;o.keyframe_insert('hide_render',frame=f)
    return o
def _linear(idb):
    for l in idb.animation_data.action.layers:
        for s in l.strips:
            for cb in s.channelbags:
                for fc in cb.fcurves:
                    for k in fc.keyframe_points:k.interpolation='LINEAR'
class _N:
    """render script"""
    def __init__(s,nt):s.nt=nt
    def new(s,t,**k):
        n=s.nt.nodes.new('ShaderNode'+t)
        for a,v in k.items():setattr(n,a,v)
        return n
    def put(s,v,i):
        if hasattr(v,'links'):s.nt.links.new(v,i)
        else:i.default_value=v
    def m(s,op,*a):
        n=s.new('Math',operation=op)
        for i,v in enumerate(a):s.put(v,n.inputs[i])
        return n.outputs[0]
    def ss(s,x,a,b,c=0.,d=1.):
        n=s.new('MapRange',interpolation_type='SMOOTHSTEP')
        for i,v in enumerate((x,a,b,c,d)):s.put(v,n.inputs[i])
        return n.outputs[0]
    def mix(s,f,a,b):
        n=s.new('MixShader');s.put(f,n.inputs[0]);s.nt.links.new(a,n.inputs[1]);s.nt.links.new(b,n.inputs[2]);return n.outputs[0]
    def out(s,x):s.nt.links.new(x,s.new('OutputMaterial').inputs[0])
def _mat(name):
    m=D.materials.new(name);m.use_nodes=True;m.node_tree.nodes.clear();return m,_N(m.node_tree)
def water(name='水_茶',pool=False,tint=(.965,.86,.62)):
    """render script"""
    m,n=_mat(name);L=n.nt.links.new;lp=n.new('LightPath');ge=n.new('NewGeometry')
    def col(depth):
        c=n.new('CombineColor')
        for i,v in enumerate(tint):n.put(n.m('POWER',v,depth),c.inputs[i])
        return c.outputs[0]
    if pool:
        tc=n.new('TexCoord');sp=n.new('SeparateXYZ');L(tc.outputs['Object'],sp.inputs[0]);dep=n.m('MULTIPLY',n.m('MAXIMUM',sp.outputs[2],0.),700.)
    else:dep=.45
    g=n.new('BsdfGlass');g.inputs['Roughness'].default_value=0.;g.inputs['IOR'].default_value=1.333;L(col(dep),g.inputs['Color'])
    t=n.new('BsdfTransparent')
    if pool:
        a=n.new('SeparateXYZ');b=n.new('SeparateXYZ');L(ge.outputs['Normal'],a.inputs[0]);L(ge.outputs['Incoming'],b.inputs[0])
        q=n.m('ADD',n.m('MULTIPLY',a.outputs[0],b.outputs[0]),n.m('MULTIPLY',a.outputs[1],b.outputs[1]))
        k=n.m('ADD',n.m('ADD',.92,n.ss(q,.03,.34,0.,1.7)),n.ss(q,-.34,-.03,-.45,0.));v=n.new('VectorMath',operation='SCALE');L(col(dep),v.inputs[0]);L(k,v.inputs['Scale']);L(v.outputs[0],t.inputs[0])
    else:t.inputs[0].default_value=(.95,.89,.76,1)
    L(n.mix(n.m('MAXIMUM',lp.outputs['Is Shadow Ray'],lp.outputs['Is Diffuse Ray']),g.outputs[0],t.outputs[0]),n.new('OutputMaterial').inputs[0]);return m
def wall_film(name='水_壁上茶'):
    """render script"""
    m,n=_mat(name);L=n.nt.links.new;tc=n.new('TexCoord');a=n.new('SeparateXYZ');L(tc.outputs['Object'],a.inputs[0]);cb=n.new('CombineXYZ');L(n.m('MULTIPLY',a.outputs[1],-1.),cb.inputs[0]);L(a.outputs[0],cb.inputs[1])
    nz=n.new('VectorMath',operation='NORMALIZE');L(cb.outputs[0],nz.inputs[0]);dt=n.new('VectorMath',operation='DOT_PRODUCT');L(nz.outputs[0],dt.inputs[0]);L(tc.outputs['Normal'],dt.inputs[1])
    c=n.new('Mix',data_type='RGBA');L(n.ss(n.m('ABSOLUTE',dt.outputs['Value']),.22,.60),c.inputs[0]);c.inputs[6].default_value=(.97,.91,.74,1);c.inputs[7].default_value=(.74,.58,.34,1)
    t=n.new('BsdfTransparent');L(c.outputs[2],t.inputs[0]);g=n.new('BsdfGlossy');g.inputs['Roughness'].default_value=.03;f=n.new('Fresnel');f.inputs[0].default_value=1.333
    s=n.new('BsdfTransparent');s.inputs[0].default_value=(.98,.95,.86,1);n.out(n.mix(n.new('LightPath').outputs['Is Shadow Ray'],n.mix(f.outputs[0],t.outputs[0],g.outputs[0]),s.outputs[0]));return m
def _bounce():
    c=bpy.context.scene.cycles;c.transparent_max_bounces=max(c.transparent_max_bounces,32);c.transmission_bounces=max(c.transmission_bounces,8);c.max_bounces=max(c.max_bounces,8)
def _grid(nu,nv): i,j=np.meshgrid(np.arange(nu-1),np.arange(nv-1),indexing='ij');a=(i*nv+j).ravel();return np.c_[a,a+nv,a+nv+1,a+1]
def _body(cup):
    """render script"""
    o=max([c for c in cup.children_recursive if c.type=='MESH' and '杯身' in c.name] or [c for c in cup.children_recursive if c.type=='MESH'],key=lambda c:max(c.dimensions));bpy.context.view_layer.update()
    M=cup.matrix_world.inverted()@o.matrix_world;v=np.empty(len(o.data.vertices)*3,np.float32);o.data.vertices.foreach_get('co',v);M=np.array(M);v=v.reshape(-1,3)@M[:3,:3].T+M[:3,3]
    return v,BVHTree.FromPolygons(v.tolist(),[tuple(p.vertices) for p in o.data.polygons])
def slosh(cup,t0,az=-.6,down=None,z=None,ml=3.,creep=.075,seed=3,dx=.00045,edge=1.,name='泼茶_'):
    _bounce();    fps=bpy.context.scene.render.fps;R=np.random.default_rng(seed);bpy.context.view_layer.update();W=cup.matrix_world;c=W.translation.copy();z=c.z if z is None else z
    down=az-.75 if down is None else down;dl=down-az;f0=int(round(1+t0*fps));S=(ml/3.)**.5
    v,bvh=_body(cup);r_=np.hypot(v[:,0],v[:,1]);H=float(v[:,2].max());RIM=float(r_[v[:,2]>H-.002].mean());FOOT=float(r_[v[:,2]<.0012].max())
    top=water('水_泼茶摊',True);thin=water('水_泼茶')

    n1,n2,n3=_waves(seed,.016,.05),_waves(seed+1,.016,.05),_waves(seed+2,.005,.010);dc=RIM+.021*S
    path=[];p=np.array([dc+.004,0.])+.012*S*np.array([math.cos(dl),math.sin(dl)]);a=dl*.6;ns=max(3,int(creep/.0045))
    for i in range(ns): a+=(dl-a)*.22+R.normal(0,.30);p=p+.0045*np.array([math.cos(a),math.sin(a)]);path.append((p[0],p[1],R.uniform(.85,1.12)))
    MAIN=[(dc,0,.0165*S,.095),(dc-.0135,.0065*S,.0125*S,.12),(dc-.018,-.008*S,.0110*S,.15),(dc+.013*S,-.0055,.0105*S,.13),(dc+.004,.014*S,.0085*S,.14),(FOOT+.004,.003,.0100,.17),(FOOT+.001,-.010,.0070,.30),(FOOT+.000,.011,.0065,.40)]
    def front(t): u=max(0.,t-.28);return ns*(1-math.exp(-u/3.4))*1.10
    def B(t):
        L=[]
        for cx,cy,r,tl in MAIN:
            u=t-tl
            if u>0:L.append((cx,cy,r*((1-math.exp(-u/.055))*.80+.20*(1-math.exp(-u/1.1)))))
        fr=front(t)
        for i,(x,y,k) in enumerate(path):
            u=fr-i
            if u>0:
                w=.0045*k*S**.5*(1-.25*i/ns);hd=math.exp(-((u-1.2)/1.6)**2);L.append((x,y,w*(1-math.exp(-u/1.1))*(1+.60*hd)*(1-.22*(1-math.exp(-u/9)))))
        return L
    BB=np.array([b for b in B(60.) if b[2]>0]);lo=(BB[:,:2]-BB[:,2:3]).min(0)-.008;hi=(BB[:,:2]+BB[:,2:3]).max(0)+.008
    X,Y=np.meshgrid(np.arange(lo[0],hi[0],dx),np.arange(lo[1],hi[1],dx),indexing='ij');Xw=X+.0021*n1(X,Y)+.00030*n3(X,Y);Yw=Y+.0021*n2(X,Y)+.00030*n3(Y,X);rc=np.hypot(X,Y);rl=np.hypot(X-dc,Y)
    T,LAM=.00135,.00165/edge
    def pool(t):
        t=t-t0;d=_soft(_union(Xw,Yw,B(t),.0024),10);h=np.where(d>0,T*(1-np.exp(-np.maximum(d,0)/LAM)),d*T/LAM)
        if t>0:
            wet=_ss(d,.0,.004);h=h+wet*.00034*math.exp(-t/.22)*np.sin(rl*TAU/.0085-t*TAU*13)*np.exp(-rl/.03)
            h=h+wet*.0009*np.exp(-np.maximum(rc-FOOT,0)/.0012)*(rc>FOOT-.004)
        return np.c_[X.ravel(),Y.ravel(),np.maximum(h,-.0014).ravel()]
    fr=sorted({f0+int(k) for k in [*range(1,24),*range(24,48,2),*range(48,96,5),*range(96,300,12)]})
    A=_bake(name+'摊',_grid(*X.shape),fr,pool,top,loc=(c.x,c.y,z),rz=az,keep=lambda V:np.max([q[:,2] for q in V],0)>-.0006)

    azl=az-W.to_euler().z;ro=lambda zz:float(np.interp(zz,PZ,PR));sel=np.abs((np.arctan2(v[:,1],v[:,0])-azl+PI)%TAU-PI)<.05
    PZ=np.linspace(0,H-.0006,60);oz,oy=v[sel,2],r_[sel];PR=np.array([oy[np.abs(oz-q)<.0009].max() for q in PZ]);iz=np.linspace(H-.0055,H-.0006,8);IR=np.array([oy[np.abs(oz-q)<.0009].min() for q in iz])
    lip=[(RIM_:=(IR[-1]+PR[-1])/2)-((PR[-1]-IR[-1])/2)*math.cos(PI*i/8) for i in range(1,8)];lz=[H-.0006+.0006*math.sin(PI*i/8) for i in range(1,8)]
    prof=np.r_[np.c_[IR,iz],np.c_[lip,lz],np.c_[PR,PZ][::-1]];arc=np.r_[0,np.cumsum(np.hypot(*np.diff(prof,axis=0).T))];nv=130;s=np.linspace(0,arc[-1],nv);pr=np.interp(s,arc,prof[:,0]);pz=np.interp(s,arc,prof[:,1]);s0=float(np.interp(.5,[0,1],[arc[8],arc[14]]));s=s-s0
    nu=130;th=np.linspace(-.62,.62,nu);TH,Sg=np.meshgrid(th,s,indexing='ij');Pn=np.stack([pr*np.cos(TH+azl),pr*np.sin(TH+azl),np.broadcast_to(pz,TH.shape)],-1).reshape(-1,3)
    tr,tz=np.gradient(pr),np.gradient(pz);l=np.hypot(tr,tz);nr,nz=-tz/l,tr/l;Nn=np.stack([nr*np.cos(TH+azl),nr*np.sin(TH+azl),np.broadcast_to(nz,TH.shape)],-1).reshape(-1,3)
    P0=np.empty_like(Pn)
    for i,q in enumerate(Pn):
        h=bvh.find_nearest(Vector(q),.004);P0[i]=h[0] if h[0] else q
    Hs=s[-1];U=TH*.026;m1=_waves(seed+5,.006,.02);Uw=U+.0011*m1(U,Sg);Sw=Sg+.0006*m1(Sg,U)
    RV=[(-.0052,-.0030,.0021,.0),(.0008,.0016,.0027,.012),(.0066,.0042,.0016,.05)];JT=[np.cumsum(R.normal(0,.0005,20)) for _ in RV];BD=[(k,R.uniform(.22,.93),R.uniform(.0008,.0016)) for k in(0,0,1,1,1,2,2)]
    def film(t):
        t=t-t0;L=[];g=_ss(t,-.03,.05);dr=math.exp(-max(0,t-.22)/.45)
        for q in np.linspace(-.0095,.0095,8):L.append((q*S,-.0012+.002*math.cos(q*160),(.0036*g)*(.30+.70*dr)))
        for k,(a,b,w,dl_) in enumerate(RV):
            u=max(0.,t-.01-dl_);hd=.16*u+3.2*u*u
            for i in range(44):
                q=(i+.5)/44*Hs;ii=q/Hs*19;jt=float(np.interp(ii,range(20),JT[k]))
                if hd>q:
                    nk=1+1.5*math.exp(-q/.008);L.append((a*S+(b-a)*(ii/19)+jt,q,w*nk*_ss(hd-q,0,.004)*(.34+.66*dr)*(1+.35*math.exp(-((hd-q)/.004)**2))))
        for k,q,w in BD:
            if t>.3:L.append((RV[k][0]*S+(RV[k][1]-RV[k][0])*q+JT[k][int(q*19)],q*Hs+.0016*(1-math.exp(-(t-.3)/2)),w*_ss(t,.3,.8)))
        d=_union(Uw,Sw,L,.0008);TT=.00026+.00052*dr;h=np.where(d>0,TT*(1-np.exp(-np.maximum(d,0)/.0009)),d*TT/.0009);h=np.maximum(h,-.0005).ravel()
        return P0+Nn*h[:,None]
    fw=sorted({f0+int(k) for k in [*range(0,22),*range(22,60,3),*range(60,200,14)]})
    Wl=_bake(name+'壁',_grid(nu,nv)[:,::-1],fw,film,wall_film(),parent=cup,keep=lambda V:np.max([((q-P0)*Nn).sum(1) for q in V],0)>-.0003)

    nu,nv=44,28;ph=np.arange(nv)/nv*TAU;j1=_waves(seed+7,.012,.03);TE=.085;ZR=H+.0018
    def tongue(t):
        t=t-t0;V=[];a=max(0.,min(t,TE));front_=0.
        for i in range(nu):
            q=i/(nu-1);te=a+(front_-a)*q;e=te/TE;vo=.27*(1-e*.62);vz=.30*(1-e*.9);u=max(0.,t-te);x=RIM-.003+vo*u;zz=ZR-.0015+vz*u-4.9*u*u
            tip=math.sqrt(max(0,1-max(0,(q-.80)/.20)**2));tail=1. if t<TE else math.sqrt(max(0,1-max(0,(.22-q)/.22)**2));g=min(1,max(0,t)/.03)*tip*tail
            pull=math.exp(-u/.10);wd=(.0032+.0068*pull*(1-.35*e))*S*g*(1+.20*float(j1(q*.05,t*.05)));hh=(.0011+.0016*q)*g*(1+.18*float(j1(q*.05+1,t*.08)));vx,vv=vo,vz-9.8*u;l=math.hypot(vx,vv)+1e-6;nx,nz=-vv/l,vx/l
            y=.0022*float(j1(q*.04+3,0))*u/.1
            for p in ph:sy,sn=wd*math.cos(p),hh*math.sin(p)*(1+.35*math.cos(p)**2);V.append((x+nx*sn,y+sy,max(-.012,zz+nz*sn)))
        return np.array(V)
    F=[(i*nv+j,i*nv+(j+1)%nv,(i+1)*nv+(j+1)%nv,(i+1)*nv+j) for i in range(nu-1) for j in range(nv)]
    To=_bake(name+'股',F,list(range(f0,f0+11)),tongue,thin,loc=(c.x,c.y,z),rz=az)

    ns_,nr_=24,12;ph=np.arange(ns_)/ns_*TAU;DR=[]
    for i in range(15):
        q=float(R.choice((.0006,.0008,.0011,.0015,.0021),p=(.26,.28,.24,.14,.08)));DR.append((R.normal(0,.55),R.uniform(.24,.62)*(1.1-q*170),R.uniform(.22,.50),R.uniform(0,.05),q,R.uniform(0,TAU),R.uniform(.05,.17)))
    def drops(t):
        t=t-t0;V=[]
        for a,vo,vz,te,q,pp,ec in DR:
            u=max(0,t-te);tf=(vz+math.sqrt(vz*vz+2*9.8*ZR))/9.8;k=_ss(u,tf,tf+.05);uu=min(u,tf);d=RIM+vo*uu;x,y=d*math.cos(a),d*math.sin(a);zz=(ZR+vz*uu-4.9*uu*uu)*(1-k);g=_ss(u,0,.012)
            for i in range(nr_):
                b=PI*i/(nr_-1);sr,cz=math.sin(b),math.cos(b)
                r=q*g*((1-k)*sr+k*1.45*(1+ec*np.cos(2*ph+pp)+ec*.5*np.cos(3*ph+pp*2))*sr**(.75 if cz>0 else 1));hh=q*g*((1-k)*cz+k*(.80*max(0,cz)**1.0+min(0,cz)*.12))
                V.append(np.c_[x+r*np.cos(ph),y+r*np.sin(ph),np.full(ns_,zz+hh)])
        return np.concatenate(V)
    F=[(o+i*ns_+j,o+(i+1)*ns_+j,o+(i+1)*ns_+(j+1)%ns_,o+i*ns_+(j+1)%ns_) for o in range(0,15*ns_*nr_,ns_*nr_) for i in range(nr_-1) for j in range(ns_)]
    Dr=_bake(name+'珠',F,list(range(f0,f0+13)),drops,thin,loc=(c.x,c.y,z),rz=az)
    print('泼茶：摊 %d 点，盖住 %.0f 平方厘米'%(len(A.data.vertices),(pool(t0+7)[:,2]>0).sum()*dx*dx*1e4));return {'摊':A,'壁':Wl,'股':To,'珠':Dr}
def steam(loc,h=.17,w=.055,gain=.5,seed=1,n=600,cam=None,off=None,lean=.012,speed=.10,layers=6,parent=None,name='热气'):
    _bounce();    S=bpy.context.scene;cam=cam or S.camera;fps=S.render.fps;root=_link(D.objects.new(name,None),parent);root.location=loc;root.empty_display_size=.02;R=np.random.default_rng(seed);W=w*3.2
    for k in range(layers):
        m,N=_mat('%s_%d'%(name,k));L=N.nt.links.new;M=N.m;sd=float(R.uniform(0,50));tv=N.new('Value');to=tv.outputs[0]
        for f in(1,n):to.default_value=(f-1)/fps;to.keyframe_insert('default_value',frame=f)
        _linear(N.nt);uv=N.new('TexCoord');sp=N.new('SeparateXYZ');L(uv.outputs['UV'],sp.inputs[0]);v=sp.outputs[1];x=M('MULTIPLY',M('SUBTRACT',sp.outputs[0],.5),W);zz=M('MULTIPLY',v,h)
        rise=M('SUBTRACT',zz,M('MULTIPLY',to,speed*float(R.uniform(.85,1.15))))
        def noi(a,b,c,scale,det):
            cb=N.new('CombineXYZ');N.put(a,cb.inputs[0]);N.put(b,cb.inputs[1]);N.put(c,cb.inputs[2]);q=N.new('TexNoise');q.inputs['Scale'].default_value=scale;q.inputs['Detail'].default_value=det;q.inputs['Roughness'].default_value=.45;L(cb.outputs[0],q.inputs[0]);return M('SUBTRACT',q.outputs[0],.5)
        slow=M('ADD',M('MULTIPLY',to,.012),sd)
        sway=M('MULTIPLY',noi(sd,rise,slow,11.,1.),M('MULTIPLY',v,w*1.9))
        curl=M('MULTIPLY',noi(M('MULTIPLY',x,1.),rise,slow,26.,1.),M('ADD',.006,M('MULTIPLY',v,.040)))
        X=M('SUBTRACT',M('ADD',M('ADD',x,sway),curl),M('MULTIPLY',M('MULTIPLY',v,v),lean))
        a=noi(X,M('MULTIPLY',rise,.62),slow,34.,1.6);b=noi(M('ADD',X,.7),M('MULTIPLY',rise,.8),slow,15.,0.)
        body=M('MULTIPLY',N.ss(a,-.13,.27),N.ss(b,-.11,.17))
        of=float(R.uniform(-1,1));cx=M('MULTIPLY',w*.42*of,M('ADD',.35,v));wd=M('MULTIPLY',w,M('ADD',.27,M('MULTIPLY',v,.36)));e=M('DIVIDE',M('SUBTRACT',X,cx),wd);env=M('EXPONENT',M('MULTIPLY',M('MULTIPLY',e,e),-2.))
        ed=M('MULTIPLY',N.ss(sp.outputs[0],0.,.16),N.ss(sp.outputs[0],1.,.84))
        fade=M('MULTIPLY',M('MULTIPLY',N.ss(v,0.,.20),N.ss(v,1.,.18)),M('EXPONENT',M('MULTIPLY',M('MULTIPLY',v,v),-2.2)));f=M('MULTIPLY',M('MULTIPLY',M('MULTIPLY',body,env),fade),ed)
        if off:f=M('MULTIPLY',f,N.ss(M('SUBTRACT',to,M('DIVIDE',zz,speed)),off[0],off[1],1.,0.))
        lw=N.new('LayerWeight');lw.inputs[0].default_value=.5;f=M('MULTIPLY',f,N.ss(lw.outputs['Facing'],.85,.35))
        f=M('MINIMUM',M('MULTIPLY',f,.20*gain*6/layers),.9)
        tl=N.new('BsdfTranslucent');tl.inputs['Color'].default_value=(.93,.95,.97,1);tr=N.new('BsdfTransparent');N.out(N.mix(f,tr.outputs[0],tl.outputs[0]));m.node_tree.nodes[-1].name='出'
        me=D.meshes.new(name);me.from_pydata([(-W/2,0,0),(W/2,0,0),(W/2,0,h),(-W/2,0,h)],[],[(0,1,2,3)]);u=me.uv_layers.new()
        for i,c in enumerate(((0,0),(1,0),(1,1),(0,1))):u.data[i].uv=c
        me.materials.append(m);o=_link(D.objects.new('%s_面%d'%(name,k),me),root);o.visible_shadow=o.visible_diffuse=False
        p=(k-(layers-1)/2)/layers*w*.55;o.location=(p*float(R.uniform(-1,1)),p*float(R.uniform(-1,1)),0)
        if cam:c=o.constraints.new('LOCKED_TRACK');c.target=cam;c.track_axis='TRACK_NEGATIVE_Y';c.lock_axis='LOCK_Z'
    return root
