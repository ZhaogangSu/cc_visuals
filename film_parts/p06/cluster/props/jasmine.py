"""render script"""
import bpy,math,random
import numpy as np
from scipy.ndimage import gaussian_filter,maximum_filter,distance_transform_edt,map_coordinates
from h19 import *
MM=.001

class N:
    def __init__(s,name): s.m=bpy.data.materials.new(name);s.m.use_nodes=True;s.t=s.m.node_tree;s.b=s.t.nodes['Principled BSDF'];s.out=s.t.nodes['Material Output']
    def n(s,kind,**kw):
        x=s.t.nodes.new('ShaderNode'+kind)
        for a,v in kw.items():setattr(x,a,v)
        return x
    def put(s,k,v):
        if isinstance(v,(int,float)):k.default_value=v
        elif isinstance(v,tuple):k.default_value=(*v,1) if len(v)==3 and len(k.default_value)==4 else v
        else:s.t.links.new(v,k)
    def B(s,**kw):
        for k,v in kw.items():s.put(s.b.inputs[k.replace('_',' ')],v)
    def m2(s,op,a,b=0.,c=0.):
        x=s.n('Math',operation=op)
        for i,q in enumerate((a,b,c)):s.put(x.inputs[i],q)
        return x.outputs[0]
    def rng(s,v,a,b,c=0.,d=1.):
        x=s.n('MapRange',interpolation_type='SMOOTHSTEP')
        for i,q in enumerate((v,a,b,c,d)):s.put(x.inputs[i],q)
        return x.outputs[0]
    def mix(s,f,a,b): x=s.n('Mix',data_type='RGBA');s.put(x.inputs[0],f);s.put(x.inputs[6],a);s.put(x.inputs[7],b);return x.outputs[2]
    def at(s,name): return s.n('Attribute',attribute_name=name).outputs['Fac']
    def noise(s,scale,detail=4,vec=None,rough=.55):
        x=s.n('TexNoise');s.put(x.inputs['Scale'],float(scale));s.put(x.inputs['Detail'],float(detail));s.put(x.inputs['Roughness'],rough);s.put(x.inputs['Vector'],vec or s.n('TexCoord').outputs['Object']);return x.outputs[0]
    def bump(s,h,strength=.3,dist=.0001,nrm=None):
        b=s.n('Bump');s.put(b.inputs['Strength'],strength);s.put(b.inputs['Distance'],dist);s.put(b.inputs['Height'],h)
        if nrm is not None:s.put(b.inputs['Normal'],nrm)
        return b.outputs[0]
    def shmix(s,f,a,b): x=s.n('MixShader');s.put(x.inputs[0],f);s.t.links.new(a,x.inputs[1]);s.t.links.new(b,x.inputs[2]);return x.outputs[0]
def npmesh(name,V,F,mt,par,attrs=None,uv=None):
    me=bpy.data.meshes.new(name);V=np.asarray(V,np.float32);F=np.asarray(F,np.int32);k=F.shape[1]
    me.vertices.add(len(V));me.vertices.foreach_set('co',V.ravel());me.loops.add(F.size);me.loops.foreach_set('vertex_index',F.ravel())
    me.polygons.add(len(F));me.polygons.foreach_set('loop_start',np.arange(0,F.size,k,dtype=np.int32))
    if uv is not None:me.uv_layers.new(name='uv').data.foreach_set('uv',np.asarray(uv,np.float32)[F.ravel()].ravel())
    me.update(calc_edges=True);me.polygons.foreach_set('use_smooth',np.ones(len(F),bool))
    for a,v in (attrs or {}).items():me.attributes.new(a,'FLOAT','POINT').data.foreach_set('value',np.asarray(v,np.float32))
    o=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(o);o.parent=par
    if mt:me.materials.append(mt)
    return o
def quads(nx,ny,wrap=False):
    r,c=np.meshgrid(np.arange(ny-1),np.arange(nx if wrap else nx-1),indexing='ij');a=(r*nx+c).ravel();b=(r*nx+(c+1)%nx).ravel();return np.stack([a,b,b+nx,a+nx],1)
def ss(a,b,x): t=np.clip((np.asarray(x,float)-a)/(b-a),0,1);return t*t*(3-2*t)
def smax(a,b,k): h=np.clip(.5+.5*(a-b)/k,0,1);return b+(a-b)*h+k*h*(1-h)
def n1(x,seed):
    """render script"""
    g=np.random.default_rng(seed).uniform(-1,1,64);return map_coordinates(g,[np.asarray(x,float).ravel()+7],order=3,mode='grid-wrap').reshape(np.shape(x))
def n2(x,y,seed):
    g=np.random.default_rng(seed).uniform(-1,1,(32,32));return map_coordinates(g,[np.asarray(x,float).ravel()+7,np.asarray(y,float).ravel()+7],order=3,mode='grid-wrap').reshape(np.shape(x))

def veins():
    im=bpy.data.images.get('LOOK茉莉脉')
    if im:return im
    H,W=1024,512;out=np.zeros((H,W*4),np.float32)
    for k in range(4):
        rg=random.Random(50+k);c=np.zeros((H,W));f=np.zeros((H,W))
        def draw(A,U,T,w):
            x=np.clip((U*.5+.5)*(W-1),0,W-1);y=np.clip(T*(H-1),0,H-1);np.add.at(A,(y.astype(int),x.astype(int)),w)
        L=[];t=np.linspace(0,1,3000)
        for j in range(-4,5):
            u0=j/4.7+rg.uniform(-.03,.03);U=u0*(.55+.45*ss(0,.35,t))+.022*n1(t*5,900+k*20+j)+.012*n1(t*17,300+k*20+j);end=1-.16*abs(j)/4-rg.uniform(0,.06);q=t<end;L.append((U,end));draw(c,U[q],t[q],(1.15-.13*abs(j))*(1-t[q]*.55))
        for (U,e) in L:
            for _ in range(13):
                a=rg.uniform(.12,e-.08);s=rg.choice((-1,1));ln=rg.uniform(.10,.24);v=np.linspace(0,1,700);i=(np.clip(a+ln*.75*v,0,.999)*2999).astype(int);draw(f,U[i]+s*ln*(v**1.25)*.85+.01*n1(v*6,int(a*9999)),a+ln*.75*v,.9*(1-.6*v))
        c=gaussian_filter(c,(2,1.7));f=gaussian_filter(f,(1.4,1.1));out[:,k*W:(k+1)*W]=np.clip(c/np.percentile(c[c>.02],88),0,1)*.95+np.clip(f/np.percentile(f[f>.02],92),0,1)*.42
    out=np.clip(out,0,1);im=bpy.data.images.new('LOOK茉莉脉',W*4,H,float_buffer=False);im.colorspace_settings.name='Non-Color'
    p=np.ones((H,W*4,4),np.float32);p[...,:3]=out[...,None];im.pixels.foreach_set(p.ravel());im.update();im.pack();return im

def petal_mat(wet):
    nm='LOOK茉莉瓣'+('湿' if wet else '干');m=bpy.data.materials.get(nm)
    if m:return m
    g=N(nm);tx=g.n('TexImage');tx.image=veins();tx.extension='EXTEND';vn=tx.outputs[0];t=g.at('t');e=g.at('e');br=g.at('br');blot=g.noise(260,3);cell=g.noise(5200,2);mid=g.noise(1100,3)
    soak=g.rng(blot,.42,.66)
    c=g.mix(g.rng(t,.0,.30),(.66,.63,.23),(.90,.86,.71) if wet else (.90,.89,.83));c=g.mix(g.m2('MULTIPLY',soak,.55 if wet else .15),c,(.80,.68,.42));c=g.mix(g.m2('MULTIPLY',vn,.55),c,(.60,.45,.19));c=g.mix(g.m2('MULTIPLY',g.rng(e,.80,1.),.45),c,(.62,.44,.20))
    c=g.mix(br,c,(.24,.12,.035))
    nb=g.bump(cell,.16,.00006);nb=g.bump(mid,.35,.00010,nb);nb=g.bump(vn,.8,-.00013,nb)
    g.B(Base_Color=c,Normal=nb,Roughness=g.rng(mid,.35,.7,.30,.52),IOR=1.40,Subsurface_Weight=.45,Subsurface_Scale=1.,Subsurface_Radius=(.0011,.0008,.0004));g.B(Coat_Weight=g.m2('MULTIPLY',g.rng(g.noise(620,4),.40,.60,.10,1.),g.m2('SUBTRACT',1.,g.m2('MULTIPLY',vn,.55))) if wet else .0,Coat_Roughness=g.rng(g.noise(1500,3),.35,.65,.05,.20),Coat_IOR=1.33,Coat_Normal=g.bump(vn,.7,-.00012,g.bump(g.noise(1700,3),.55,.00016)))
    tl=g.n('BsdfTranslucent');g.put(tl.inputs[0],g.mix(.35,c,(1.,.93,.72)));g.put(tl.inputs['Normal'],nb);s=g.shmix(.42 if wet else .34,g.b.outputs[0],tl.outputs[0])
    tp=g.n('BsdfTransparent');g.put(tp.inputs[0],(.97,.88,.66));op=g.m2('ADD',g.rng(e,.55,1.,0,.34 if wet else .1),g.m2('MULTIPLY',soak,.20 if wet else .0));op=g.m2('MULTIPLY',op,g.m2('SUBTRACT',1.,g.m2('MULTIPLY',vn,.6)));op=g.m2('MULTIPLY',op,g.rng(t,.1,.4));g.t.links.new(g.shmix(op,s,tp.outputs[0]),g.out.inputs[0]);return g.m
def simple(nm,fn):
    m=bpy.data.materials.get(nm)
    if m:return m
    g=N(nm);fn(g);return g.m
def _tube(g):
    q=g.at('q');n=g.noise(500,4);c=g.mix(q,(.60,.62,.26),(.27,.33,.075));c=g.mix(g.rng(n,.52,.72,0,.55),c,(.36,.24,.07));g.B(Base_Color=c,Roughness=.36,Subsurface_Weight=.4,Subsurface_Scale=1.,Subsurface_Radius=(.0009,.0008,.0003),Coat_Weight=.5,Coat_Roughness=.08,Normal=g.bump(n,.4,.0001))
def _anth(g): n=g.noise(2600,3);g.B(Base_Color=g.mix(n,(.78,.56,.12),(.60,.36,.06)),Roughness=.6,Subsurface_Weight=.3,Subsurface_Scale=1.,Subsurface_Radius=(.0005,.0004,.0001),Normal=g.bump(n,.6,.0001))
def _drop(g):
    g.B(Base_Color=(1.,.97,.90),Transmission_Weight=1.,Roughness=0.,IOR=1.33);tr=g.n('BsdfTransparent');lp=g.n('LightPath');g.t.links.new(g.shmix(lp.outputs['Is Shadow Ray'],g.b.outputs[0],tr.outputs[0]),g.out.inputs[0])

NU,NV=37,64
def flat(L,W,seed,claw=.46,wide=.54,stub=False):
    """render script"""
    t=1-(1-np.linspace(0,1,NV))**1.55;t=t*.9992;u=np.sin(np.linspace(-1,1,NU)*math.pi/2*.93)/math.sin(math.pi/2*.93);u,t=np.meshgrid(u,t)
    w=np.where(t<wide,claw+(1-claw)*ss(-.12,wide*1.05,t),np.sqrt(np.clip(1-(np.clip(t-wide,0,1)/(1-wide))**2.25,0,1)));w=w*W/2*(np.sqrt(np.clip(t/.10,.0004,1)*(2-np.clip(t/.10,0,1))) if stub else 1)
    s=np.sign(u);ed=1+.040*n1(t*4+s*9,seed)+.018*n1(t*13+s*5,seed+1);y=u*w*np.where(np.abs(u)>.4,1+(ed-1)*(np.abs(u)-.4)/.6,1.)
    x=t*L-(np.abs(u)**2.2)*L*.035*ss(.75,1,t);y=y+(.10*L*t**2)*(.5*math.sin(seed*2.1));return u,t,x,y,w
def build(L,W,az,prof,seed,open_=1.,r0=.85,z0=1.25,fold=None,nick=None,roll=0.,floor=-.38,top=None,rest=None,stub=False):
    """render script"""
    u,t,x,y,w=flat(L,W,seed,stub=stub)
    if nick:
        for tn,sd,dp in nick:k=np.exp(-((t-tn)/.034)**2)*np.clip(u*sd,0,1)**3;y=y*(1-dp*k)
    kz=0.*x
    if fold:
        tf,sl,ph,sg=fold;nx,ny=math.cos(sl),math.sin(sl);d=(x-tf*L)*nx+y*ny;rho=.34;fi=np.clip(d/rho,0,ph);q=d>0;b=np.where(q,rho*np.sin(fi)+np.clip(d-rho*ph,0,None)*np.cos(fi),d);kz=np.where(q,rho*(1-np.cos(fi))+np.clip(d-rho*ph,0,None)*np.sin(fi),0)*sg;x=x+(b-d)*nx;y=y+(b-d)*ny

    s=np.linspace(0,1,200);a=np.interp(s,[0,.18,.42,.70,.88,1],[prof[0],prof[0]*.6,prof[1],prof[1]*.25,prof[2]*.5,prof[2]]);a=gaussian_filter(a,9)+(1-open_)*1.25*(1-.45*s);X=np.cumsum(np.cos(a))/200*L;Z=np.cumsum(np.sin(a))/200*L
    if open_>.8 and rest is not None:Z=Z+(rest-z0-np.interp(.70,s,Z))*ss(.05,.62,s)
    tt=np.clip(x/L,0,1);x3=np.interp(tt,s,X)+r0;z=z0+np.interp(tt,s,Z);A=np.interp(tt,s,a);nz=np.cos(A);nx_=-np.sin(A)
    h=.16*W/2*(u*u)*ss(.05,.4,t)*(1.6-1.1*open_)+.26*n2(t*3.1,u*1.4,seed+3)*ss(.15,.5,t)+(.30*n1(t*6.5+np.sign(u)*3,seed+4)+.10*n1(t*15+np.sign(u)*3,seed+5))*np.abs(u)**4*ss(.2,.5,t)-.30*np.exp(-(u/.10)**2)*(1-ss(.35,.8,t))*.45
    h=h+roll*ss(.35,1,u*(1 if roll>0 else -1))**2*ss(.2,.55,t)*(1-.4*ss(.8,1,t))*np.sign(1.)*(1 if roll>0 else -1)
    x3=x3+nx_*(h+kz);z=z+nz*(h+kz)
    if open_>.8:
        zf=np.where(kz>0,z-kz,z);zf=smax(zf,floor+.10*n2(x3*.25+az,y*.25,seed+6),.35);z=zf+np.where(kz>0,kz,0)
    ca,sa=math.cos(az),math.sin(az);P=np.stack([x3*ca-y*sa,x3*sa+y*ca,z],2)
    if top is not None:
        need=np.clip(samp(top,P[...,0],P[...,1])+.27-(P[...,2]-np.where(kz>0,kz,0)),0,2.5)*ss(.0,.10,t);need=maximum_filter(need,(5,3));need=gaussian_filter(need,(1.6,1.3),mode='nearest');P[...,2]+=need
    return P,u,t
GS,GN=.13,216
def cellxy(x,y): return np.clip(np.stack([y,x])/GS+GN/2,0,GN-1.01)
def samp(T,x,y): c=cellxy(x,y);return T[np.rint(c[0]).astype(int),np.rint(c[1]).astype(int)]
def splat(T,P,op):
    """render script"""
    from scipy.ndimage import zoom
    Q=np.stack([zoom(P[...,i],3,order=1) for i in range(3)],2).reshape(-1,3);c=np.rint(cellxy(Q[:,0],Q[:,1])).astype(int);op.at(T,(c[0],c[1]),Q[:,2])
def solid(P,u,t,th=.23):
    """render script"""
    du=np.gradient(P,axis=1);dv=np.gradient(P,axis=0);n=np.cross(dv,du);n/=np.linalg.norm(n,axis=2,keepdims=True)+1e-9;n[-1]=n[-2]
    n=-n if n[NV//3,NU//2,2]<0 else n
    e=np.maximum(np.abs(u),ss(.80,1.,t)*np.sqrt(np.clip(t,0,1)));h=th/2*(1.25-.45*t)*np.sqrt(np.clip(1.02-np.clip(e,0,1)**5,.05,1));return P+n*h[...,None],P-n*h[...,None],e
def petal_obj(name,P,u,t,seed,mt,par,bruise=None):
    a,b,e=solid(P,u,t);V=np.concatenate([a.reshape(-1,3),b.reshape(-1,3)])*MM;f=quads(NU,NV);k=NU*NV;rim=np.concatenate([np.arange(NU),np.arange(1,NV)*NU+NU-1,(NV-1)*NU+np.arange(NU-2,-1,-1),np.arange(NV-2,0,-1)*NU]);r2=np.roll(rim,-1)
    F=np.concatenate([f,f[:,::-1]+k,np.stack([r2,rim,rim+k,r2+k],1)]);v0,v1,v2=V[f[k//2//NU*(NU-1)+NU//2]][:3]
    if np.cross(v1-v0,v2-v0)[2]<0:F=F[:,::-1]
    B=np.zeros(u.shape) if bruise is None else bruise(u,t);sl=seed%4;uv=np.stack([(u.ravel()*.485+.5+sl)/4,t.ravel()],1)
    return npmesh(name,V,F,mt,par,{'t':np.tile(t.ravel(),2),'e':np.tile(e.ravel(),2),'br':np.tile(B.ravel(),2)},np.tile(uv,(2,1)))
def drops(par,items,seed,n=13):
    """render script"""
    rg=random.Random(seed);V=[];F=[];mt=simple('LOOK茉莉水珠',_drop);used=[]
    for _ in range(400):
        if len(used)>=n:break
        P,u,t=rg.choice(items);
        if used and rg.random()<.6:j,i=used[-1][1:3];P,u,t=used[-1][3];j=min(NV-20,max(12,j+rg.randint(-6,6)));i=min(NU-11,max(10,i+rg.randint(-6,6)))
        else:j,i=rg.randint(16,NV-22),rg.randint(11,NU-12)
        p=P[j,i];nr=np.cross(P[j+1,i]-P[j-1,i],P[j,i+1]-P[j,i-1]);nr/=np.linalg.norm(nr);nr=nr if nr[2]>0 else -nr;r=rg.choice((.13,.16,.2,.24,.32,.44,.62))*rg.uniform(.85,1.15)
        if nr[2]<.75 or any(np.linalg.norm(p-q[0])<r+q[4]+.05 for q in used):continue
        used.append((p,j,i,(P,u,t),r));ex=np.cross(nr,(0,1,.1));ex/=np.linalg.norm(ex);ey=np.cross(nr,ex);b0=len(V)*0+sum(len(v) for v in V);na,nr_=28,9;A=np.linspace(0,2*math.pi,na,endpoint=False);q=np.linspace(1,.0,nr_)
        pts=[p+nr*(.09+.52*r*(1-k**2.2)-(.06 if k==1 else 0))+(ex*np.cos(A)[:,None]+ey*np.sin(A)[:,None]*(1+.0))*(r*max(k,.02)*(1+.07*np.sin(2*A+r*40)))[:,None] for k in q];V.append(np.concatenate(pts));F.append(quads(na,nr_,True)+b0)
    if V:
        o=npmesh('JAS_DROPS',np.concatenate(V)*MM,np.concatenate(F),mt,par);return o

def waterline(par,Ps,th=.23,lip=.17):
    """render script"""
    B=np.full((GN,GN),9.)
    for P in Ps:splat(B,P-np.array([0,0,th/2+.02]),np.minimum)
    from scipy.ndimage import minimum_filter
    B=np.where(B>8,minimum_filter(B,3),B);k=B<8;B=np.where(k,gaussian_filter(np.where(k,B,0),1.6)/np.maximum(gaussian_filter(k*1.,1.6),1e-6),B)
    wetc=B<.10;lap=(GS/2.7)**2;H=np.where(wetc,B,0.);C=wetc.astype(float)
    def relax(H,fix,val,lim=None):
        for it in range(700):
            Q=(np.roll(H,1,0)+np.roll(H,-1,0)+np.roll(H,1,1)+np.roll(H,-1,1))/(4+lap);Q[0]=Q[-1]=0;Q[:,0]=Q[:,-1]=0;H=np.where(fix,val,Q)
            if lim is not None:H=np.minimum(H,lim)
        return H
    H=relax(H,wetc,np.where(wetc,B,0),np.where(B<8,B,9.));C=relax(C,wetc,1.);H=gaussian_filter(H,1.7)-.03*gaussian_filter(wetc*1.,2.)
    d=distance_transform_edt(~wetc)*GS;H=H+lip*np.exp(-d/.42)*ss(9.,6.,d)*(1-.35*gaussian_filter(wetc*1.,1.))
    y,x=np.meshgrid((np.arange(GN)-GN/2)*GS,(np.arange(GN)-GN/2)*GS,indexing='ij');o=npmesh('JAS_H',np.stack([x,y,0*x],2).reshape(-1,3)*MM,quads(GN,GN),None,par,{'h':H.ravel()*MM,'c':C.ravel()});o.hide_render=True;o.display_type='BOUNDS';o.visible_shadow=False;return o
def pond(root,tea,wall=.0006,n=400):
    """render script"""
    me=tea.data;co=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',co);co=co.reshape(-1,3);R=float(np.hypot(co[:,0],co[:,1]).max());z=float(co[:,2].mean());mts=list(me.materials)
    if 'JAS_pond' not in tea:
        a=np.linspace(-1,1,n);X,Y=np.meshgrid(a,a);big=np.maximum(np.abs(X),np.abs(Y));f=np.where(big>0,big/np.maximum(np.hypot(X,Y),1e-9),0);k=big**3;f=f*k+(1-k);f=np.where(big>.999,1/np.maximum(np.hypot(X,Y),1e-9),f)
        t=npmesh('t',np.stack([X*f*R,Y*f*R,0*X+z],2).reshape(-1,3),quads(n,n),None,None);me=t.data;tea.data=me;bpy.data.objects.remove(t);me.name='TEA_fine'
        for m in mts:me.materials.append(m)
        tea['JAS_pond']=1
    ho=next(o for o in root.children if o.name.startswith('JAS_H'))
    ng=bpy.data.node_groups.new('JAS_POND','GeometryNodeTree');ng.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');ng.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry');W=ng.nodes;l=ng.links.new
    gi,go=W.new('NodeGroupInput'),W.new('NodeGroupOutput');oi=W.new('GeometryNodeObjectInfo');oi.transform_space='RELATIVE';oi.inputs['Object'].default_value=ho;pos=W.new('GeometryNodeInputPosition')
    def sample(name=None):
        s=W.new('GeometryNodeSampleNearestSurface');l(oi.outputs['Geometry'],s.inputs[0])
        if name:a=W.new('GeometryNodeInputNamedAttribute');a.data_type='FLOAT';a.inputs['Name'].default_value=name;src=a.outputs['Attribute']
        else:x=W.new('ShaderNodeSeparateXYZ');l(pos.outputs[0],x.inputs[0]);src=x.outputs[2]
        l(src,s.inputs['Value']);l(pos.outputs[0],s.inputs['Sample Position']);return s.outputs['Value']
    def M(op,a,b=0.):
        x=W.new('ShaderNodeMath');x.operation=op
        for i,q in enumerate((a,b)):
            if isinstance(q,(int,float)):x.inputs[i].default_value=q
            else:l(q,x.inputs[i])
        return x.outputs[0]
    zp=M('SUBTRACT',sample(),z);mr=W.new('ShaderNodeMapRange');l(M('ABSOLUTE',zp),mr.inputs[0])
    for i,v in enumerate((.0012,.0025,1.,0.)):mr.inputs[i+1].default_value=v
    off=M('MULTIPLY',M('ADD',sample('h'),M('MULTIPLY',sample('c'),zp)),mr.outputs[0])
    if wall and not any(m.name.startswith('弯月面') for m in tea.modifiers):
        ln=W.new('ShaderNodeVectorMath');ln.operation='LENGTH';sx=W.new('ShaderNodeSeparateXYZ');l(pos.outputs[0],sx.inputs[0]);cx=W.new('ShaderNodeCombineXYZ');l(sx.outputs[0],cx.inputs[0]);l(sx.outputs[1],cx.inputs[1]);l(cx.outputs[0],ln.inputs[0]);Rm=R*abs(tea.scale.x)
        off=M('ADD',off,M('MULTIPLY',M('EXPONENT',M('MULTIPLY',M('SUBTRACT',M('DIVIDE',ln.outputs['Value'],R),1.),Rm/.0019)),wall))
    cv=W.new('ShaderNodeCombineXYZ');l(off,cv.inputs[2]);sp=W.new('GeometryNodeSetPosition');l(gi.outputs[0],sp.inputs[0]);l(cv.outputs[0],sp.inputs['Offset']);l(sp.outputs[0],go.inputs[0]);md=tea.modifiers.new('弯月面','NODES');md.node_group=ng;return md

def tube(par,wet,seed=3):
    """render script"""
    na=40;prof=[(1.62,1.42),(1.30,1.36),(1.02,1.12),(.80,.70),(.66,.1),(.60,-1.2),(.60,-3.),(.66,-5.),(.78,-6.4),(1.0,-6.9),(1.08,-7.6),(.92,-8.3),(.45,-8.8),(.05,-8.9)];z=np.array([p[1] for p in prof]);r=np.array([p[0] for p in prof]);s=np.linspace(0,1,70);k=np.linspace(0,1,len(prof));r=gaussian_filter(np.interp(s,k,r),1.2);z=gaussian_filter(np.interp(s,k,z),1.2)
    A=np.linspace(0,2*math.pi,na,endpoint=False);d=np.clip(-z,0,None);bx=.030*d*d;by=.10*d*np.sin(d*.33);rr=r[:,None]*(1+.05*np.cos(5*A)[None]*ss(1.4,.3,z)[:,None]+.03*n1(A*2+s[:,None]*9,seed));V=np.stack([rr*np.cos(A)+bx[:,None],rr*np.sin(A)+by[:,None],z[:,None]-.10*bx[:,None]+0*A],2)
    mt=simple('LOOK茉莉筒',_tube);q=np.repeat(ss(-4.5,-7.,z),na);npmesh('JAS_TUBE',V.reshape(-1,3)*MM,quads(na,70,True)[:,::-1],mt,par,{'q':q})

    pr=[(1.58,1.44),(1.2,1.30),(.86,.95),(.62,.4),(.50,-.4),(.44,-1.6),(.02,-1.7)];V=np.array([[(a*math.cos(b),a*math.sin(b),c) for b in A] for a,c in pr]);npmesh('JAS_THROAT',V.reshape(-1,3)*MM,quads(na,len(pr),True),mt,par,{'q':np.repeat([0,0,.05,.2,.5,.8,1.],na)})

    for i,(x,y,tl) in enumerate(((.20,.10,.25),(-.22,-.08,-.35))):
        P=np.linspace(0,math.pi,14);V=np.array([[(x+.24*math.sin(p)*math.cos(a)*(1-.35*abs(math.cos(a))),y+.24*math.sin(p)*math.sin(a),.62-.85*math.cos(p)+.0*a) for a in np.linspace(0,2*math.pi,16,endpoint=False)] for p in P]).reshape(-1,3);V[:,0]+=(V[:,2]-.4)*tl*.4;npmesh('JAS_ANTHER',V*MM,quads(16,14,True),simple('LOOK茉莉药',_anth),par)
    rg=random.Random(seed);Vs=[];Fs=[]
    bx0=.030*7.4**2;by0=.10*7.4*math.sin(7.4*.33)
    for i in range(7):
        a=i*2*math.pi/7+rg.uniform(-.2,.2);ln=rg.uniform(2.1,3.4);sp=rg.uniform(.15,.55);m=14;w=np.linspace(0,1,m)
        for j in w:
            c=np.array((bx0+(1.0+sp*j**2*1.6)*math.cos(a),by0+(1.0+sp*j**2*1.6)*math.sin(a),-7.6+ln*j));rad=.17*(1-j)**.7+.03
            for b in np.linspace(0,2*math.pi,8,endpoint=False):Vs.append(c+np.array((math.cos(b),math.sin(b),0))*rad)
        Fs.append(quads(8,m,True)+i*m*8)
    npmesh('JAS_SEPAL',np.array(Vs)*MM,np.concatenate(Fs),mt,par,{'q':np.ones(len(Vs))})
def root_(name,loc,rot):
    r=bpy.data.objects.new(name,None);bpy.context.scene.collection.objects.link(r);r.location=loc;r.rotation_euler=rot if hasattr(rot,'__len__') else (0,0,rot);r.empty_display_size=.01;return r
def make(loc=(0,0,0),rot=0,open=1.0,wet=True,seed=7,size=1.0,**kw):
    r=root_('JASMINE',loc,rot);rg=random.Random(seed);mt=petal_mat(wet);T=np.full((GN,GN),-9.);Ps=[];it=[];o=open

    PL=[(10.6,7.9,  4,(.22,-.34,-.10),None,None,0.),
        (10.0,8.2,148,(.20,-.36,.30),None,((.80,1,.22),),0.),
        (11.0,7.5,291,(.24,-.33,-.25),None,None,.9),
        (10.3,8.0, 77,(.26,-.32,.15),(.70,.42,2.62,1),None,0.),
        (10.6,7.7,219,(.22,-.33,.45),None,None,-.7),
        ( 8.9,6.9, 40,(.42,-.20,-.42),None,None,.5),
        ( 8.3,6.7,170,(.46,-.16,-.55),None,((.62,-1,.15),),0.),
        ( 8.8,6.4,268,(.50,-.14,-.20),None,None,-.9)]

    def br(i):
        def f(u,t):
            b=np.zeros(u.shape);nz=.5+.5*n2(t*14,u*9,i+90)
            if PL[i][4]:b+=.75*np.exp(-((t-.72+u*.13)/.018)**2)*nz
            for q in PL[i][5] or ():b+=.8*np.exp(-((t-q[0])/.05)**2)*ss(.62,.98,u*q[1])
            if i in(2,6):b+=.55*ss(.90,1.,t+.05*nz*np.abs(u))*nz
            return np.clip(b+.25*ss(.93,1,np.abs(u))*ss(.55,.8,nz),0,1)
        return f
    for i,(L,W,az,pf,fo,ni,ro) in enumerate(PL):
        L,W=L*size,W*size;P,u,t=build(L,W,math.radians(az+rg.uniform(-3,3)),pf,seed*10+i,o,fold=fo if o>.8 else None,nick=ni,roll=ro,top=T if o>.8 else None,z0=1.25+.10*(i>4),rest=(-.55,.15)[i>4],r0=.85-.1*(i>4))
        splat(T,P,np.maximum);Ps.append(P);it.append((P,u,t));petal_obj(f'JAS_PETAL{i}',P,u,t,seed*10+i,mt,r,br(i))
    tube(r,wet)
    if wet:drops(r,[it[k] for k in(5,6,1,4)],seed)
    waterline(r,Ps);r['open']=float(o);return r
def petal(loc=(0,0,0),rot=0,wet=True,seed=3,**kw):
    """render script"""
    r=root_('JASMINE_PETAL',loc,rot);L=9.6;P,u,t=build(L,6.6,0,(-.10,.10,.42),seed,1.,r0=-L/2,z0=.05,roll=.8,stub=True,nick=((.7,-1,.2),));petal_obj('JAS_PETAL',P,u,t,seed,petal_mat(wet),r,lambda u,t:np.clip(.7*ss(.10,.0,t)+.5*np.exp(-((t-.7)/.05)**2)*ss(.6,1,-u),0,1))
    if wet:drops(r,[(P,u,t)],seed,4)
    waterline(r,[P]);return r
def bud(loc=(0,0,0),rot=0,wet=True,seed=5,**kw):
    """render script"""
    r=root_('JASMINE_BUD',loc,rot);na,nz=150,110;s=np.linspace(0,1,nz);A=np.linspace(0,2*math.pi,na,endpoint=False);R=np.interp(s,[0,.05,.2,.30,.42,.60,.78,.92,.98,1],[.62,.62,.68,1.1,2.35,3.0,2.55,1.25,.45,.03]);R=gaussian_filter(R,1.6);R[-1]=.02
    q=((A[None]*5/(2*math.pi)+1.15*ss(.25,1,s)[:,None]*1.3)%1);sp=ss(.28,.45,s)[:,None];lap=(q**1.5*(1-ss(.93,1,q)))*.17*sp;rr=R[:,None]*(1+lap+.03*n2(A[None]*1.1+0*s[:,None],s[:,None]*7+0*A[None],seed)*1.);x=(s-.55)*15.5;V=np.stack([x[:,None]+0*rr,rr*np.cos(A),rr*np.sin(A)*.93-.55+.35*((s-.5)**2)[:,None]*4],2)
    b=np.clip(.5*np.exp(-((q-.95)/.05)**2)*sp*(.5+.5*n2(s[:,None]*8+0*q,A[None]+0*q,3)),0,1);t=np.repeat(np.clip((s-.18)*1.6,0,.75),na);uv=np.stack([q.ravel()/4,np.repeat(s,na)],1);npmesh('JAS_BUD',V.reshape(-1,3)*MM,quads(na,nz,True)[:,::-1],petal_mat(wet),r,{'t':t,'e':(q*.75*sp).ravel(),'br':b.ravel()},uv)
    waterline(r,[V],0.);return r

def drift(root,f0,f1,to=(.0055,.0030),turn=1.15,drop=.15,fps=FPS):
    """render script"""
    L=Vector(root.location);R=Euler(root.rotation_euler);nf=max(3,math.ceil(math.sqrt(2*drop/9.8)*1.06*fps));D=f1-f0
    lin=[]
    for f in range(f0-nf,f1+1):
        s=(f-f0)/fps
        if s<0:
            q=-s/(nf/fps);z=drop*(1-(1-q)**2);e=q;loc=L+Vector((-to[0]*.35*q,-to[1]*.35*q,z));ro=(R.x+.62*e,R.y-.40*e,R.z-turn*.25*q)
        else:
            p=(f-f0)/D;k=(1-math.exp(-3.6*p))/(1-math.exp(-3.6));k=k+(p-k)*0+(-(p**6)*0);k=k*(1-ss(.8,1,p))+ss(.8,1,p)*1.;env=math.exp(-s*3.4)*(1-ss(.7,1,p))
            z=-.0011*math.sin(2*math.pi*3.1*s+.0)*env;loc=L+Vector((to[0]*k,to[1]*k,z));ro=(R.x+.085*math.sin(2*math.pi*2.3*s)*env,R.y-.065*math.sin(2*math.pi*2.0*s+.5*min(1,s*8))*env,R.z+turn*k)
        root.location=loc;root.rotation_euler=ro;root.keyframe_insert('location',frame=f);root.keyframe_insert('rotation_euler',frame=f)
    for fc in fcurves(root):
        for k in fc.keyframe_points:k.interpolation='LINEAR'
    for o in root.children_recursive:
        if o.name.startswith('JAS_H'):continue
        for f,v in((f0-nf-1,True),(f0-nf,False)):o.hide_render=v;o.keyframe_insert('hide_render',frame=f)
    return f0-nf
