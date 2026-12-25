"""render script"""
import bpy,math,random
import numpy as np
from mathutils import Vector,Matrix,noise
D=bpy.data
_FINE=[]

def _sun():
    M=D.objects['太阳'].matrix_world if '太阳' in D.objects else Matrix();return (M.to_3x3()@Vector((0,0,-1))).normalized()
def _ob(name,V,F,mats,smooth=True,mi=None,parent=None,col=None):
    """render script"""
    me=D.meshes.new(name);V=np.asarray(V,np.float32).reshape(-1,3);me.vertices.add(len(V));me.vertices.foreach_set('co',V.ravel())
    F=[np.asarray(f,np.int32) for f in (F if isinstance(F,list) else [F]) if len(f)]
    lp=np.concatenate([f.ravel() for f in F]);sz=np.concatenate([np.full(len(f),f.shape[1],np.int32) for f in F]);st=np.r_[0,np.cumsum(sz)[:-1]].astype(np.int32)
    me.loops.add(len(lp));me.loops.foreach_set('vertex_index',lp);me.polygons.add(len(sz));me.polygons.foreach_set('loop_start',st)
    for m in mats:me.materials.append(m)
    if mi is not None:me.polygons.foreach_set('material_index',np.asarray(mi,np.int32))
    me.update(calc_edges=True)
    if smooth:me.shade_smooth()
    if col is not None:
        a=me.attributes.new('tint','FLOAT','POINT');a.data.foreach_set('value',np.asarray(col,np.float32))
    o=D.objects.new(name,me);bpy.context.scene.collection.objects.link(o)
    if parent:o.parent=parent
    return o
class _Acc:
    """render script"""
    def __init__(s):s.V=[];s.F3=[];s.F4=[];s.m3=[];s.m4=[];s.c=[];s.n=0
    def add(s,V,F,m=0,c=0.):
        V=np.asarray(V,float).reshape(-1,3);F=np.asarray(F,int)+s.n;s.V.append(V);s.n+=len(V);s.c.append(np.broadcast_to(np.asarray(c,float),(len(V),)))
        if F.shape[1]==3:s.F3.append(F);s.m3+=[m]*len(F)
        else:s.F4.append(F);s.m4+=[m]*len(F)
    def ob(s,name,mats,**k):
        F=([np.concatenate(s.F3)] if s.F3 else [])+([np.concatenate(s.F4)] if s.F4 else []);return _ob(name,np.concatenate(s.V),F,mats,mi=s.m3+s.m4,col=np.concatenate(s.c),**k)
def _quads(nu,nv,close=False):
    """render script"""
    I=np.arange(nu*nv).reshape(nv,nu);a=I[:-1];b=I[1:]
    if close:return np.stack([a,np.roll(a,-1,1),np.roll(b,-1,1),b],-1).reshape(-1,4)
    return np.stack([a[:,:-1],a[:,1:],b[:,1:],b[:,:-1]],-1).reshape(-1,4)
def _tube(P,R,k=7):
    """render script"""
    P=np.asarray(P,float);R=np.broadcast_to(np.asarray(R,float),(len(P),));T=np.gradient(P,axis=0);T/=np.linalg.norm(T,axis=1,keepdims=True)+1e-9
    u=np.cross(T[0],(0,0,1) if abs(T[0][2])<.9 else (1,0,0));u/=np.linalg.norm(u);a=np.arange(k)/k*2*math.pi;V=[]
    for p,t,r in zip(P,T,R):
        u=u-t*(u@t);u/=np.linalg.norm(u);w=np.cross(t,u);V.append(p+r*(np.cos(a)[:,None]*u+np.sin(a)[:,None]*w))
    return np.concatenate(V),_quads(k,len(P),True)
def _ss(a,b,x):t=np.clip((np.asarray(x,float)-a)/(b-a),0,1);return t*t*(3-2*t)
def _interp(ob,mode,path=None):
    ad=ob.animation_data
    if not ad or not ad.action:return
    try:cs=[c for l in ad.action.layers for s in l.strips for b in s.channelbags for c in b.fcurves]
    except Exception:cs=list(ad.action.fcurves)
    for c in cs:
        if path is None or c.data_path==path:
            for k in c.keyframe_points:k.interpolation=mode
def _hide(ob,keys):
    for f,v in keys:ob.hide_render=v;ob.keyframe_insert('hide_render',frame=int(f))
    _interp(ob,'CONSTANT','hide_render')
def _mat(name,color,rough=.6,**k):
    m=D.materials.get(name)
    if m:return m,m.node_tree.nodes['Principled BSDF']
    m=D.materials.new(name);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(*color,1);b.inputs['Roughness'].default_value=rough
    for a,v in k.items():b.inputs[a.replace('_',' ')].default_value=v
    return m,b
def _tinted(name,stops,rough=.6,trans=0.,bump=None,**k):
    """render script"""
    if D.materials.get(name):return D.materials[name]
    m,b=_mat(name,stops[0][1],rough,**k);nt=m.node_tree;N=nt.nodes;L=nt.links;a=N.new('ShaderNodeAttribute');a.attribute_name='tint';r=N.new('ShaderNodeValToRGB');e=r.color_ramp.elements
    e[0].position,e[0].color=stops[0][0],(*stops[0][1],1);e[1].position,e[1].color=stops[-1][0],(*stops[-1][1],1)
    for p,c in stops[1:-1]:x=e.new(p);x.color=(*c,1)
    L.new(a.outputs['Fac'],r.inputs[0]);L.new(r.outputs[0],b.inputs['Base Color'])
    if bump:
        t=N.new('ShaderNodeTexNoise');t.inputs['Scale'].default_value=bump[0];t.inputs['Detail'].default_value=3;c=N.new('ShaderNodeTexCoord');q=N.new('ShaderNodeBump');q.inputs['Distance'].default_value=bump[1];L.new(c.outputs['Object'],t.inputs['Vector']);L.new(t.outputs[0],q.inputs['Height']);L.new(q.outputs[0],b.inputs['Normal'])
    if trans:
        o=N['Material Output'];t=N.new('ShaderNodeBsdfTranslucent');x=N.new('ShaderNodeMixShader');x.inputs[0].default_value=trans;L.new(r.outputs[0],t.inputs['Color']);L.new(b.outputs[0],x.inputs[1]);L.new(t.outputs[0],x.inputs[2]);L.new(x.outputs[0],o.inputs['Surface'])
    return m
_G={}
def _grid():
    """render script"""
    if _G:return _G['g']
    me=D.objects['雪地'].data;n=len(me.vertices);co=np.empty(n*3,np.float32);me.vertices.foreach_get('co',co);co=co.reshape(-1,3);nx=int(np.argmax(np.diff(co[:,1])>1e-6))+1
    if n%nx or abs(co[nx:2*nx,0]-co[:nx,0]).max()>1e-3:_G['g']=None;return None
    ny=n//nx;d=np.empty(n,np.float32);me.attributes['dirt'].data.foreach_get('value',d);_G['g']=(co[:nx,0].astype(float),co[::nx,1].astype(float),co[:,2].reshape(ny,nx).astype(float),d.reshape(ny,nx).astype(float));return _G['g']
def _bil(gx,gy,Z,x,y):
    i=np.clip(np.searchsorted(gx,x)-1,0,len(gx)-2);j=np.clip(np.searchsorted(gy,y)-1,0,len(gy)-2);u=np.clip((x-gx[i])/(gx[i+1]-gx[i]),0,1);v=np.clip((y-gy[j])/(gy[j+1]-gy[j]),0,1)
    return (Z[j,i]*(1-u)+Z[j,i+1]*u)*(1-v)+(Z[j+1,i]*(1-u)+Z[j+1,i+1]*u)*v
def _ray(o,x,y):
    I=o.matrix_world.inverted();d=I.to_3x3()@Vector((0,0,-1));h=o.ray_cast(I@Vector((x,y,20)),d);return (o.matrix_world@h[1]).z if h[0] else None
def snow_z(x,y):
    """render script"""
    X=np.atleast_1d(np.asarray(x,float));Y=np.atleast_1d(np.asarray(y,float));g=_grid();r=None
    if g:r=_bil(*g[:3],X,Y)
    else:r=np.array([_ray(D.objects['雪地'],a,b) or 0. for a,b in zip(X,Y)])
    for fx,fy,Z in _FINE:
        q=(X>fx[0])&(X<fx[-1])&(Y>fy[0])&(Y<fy[-1])
        if q.any():v=_bil(fx,fy,Z,X[q],Y[q]);r[q]=np.where(np.isfinite(v),v,r[q])
    o=D.objects.get('雪地_脚印')
    if o and not _FINE:
        for k,(a,b) in enumerate(zip(X,Y)):
            z=_ray(o,a,b)
            if z is not None:r[k]=z
    return float(r[0]) if np.ndim(x)==0 else r

def _petal(t,phi,op,r,nu=15,nv=13,H=.050):
    """render script"""
    u=np.linspace(-1,1,nu)[None,:];v=np.linspace(0,1,nv)[:,None]**.8;U=np.repeat(u,nv,0);o=_ss(.38,1.,t);sk=r.uniform(-.25,.25)
    top=1-(.05+.30*o)*np.abs(U+sk*.3*o)**2.4+.05*o*np.exp(-((U-sk)/.13)**2);vv=v*top;aw=1.75-1.02*o+r.uniform(-.12,.12);A=phi+U*aw*(.40+.60*np.sin(np.minimum(v*1.5,1)*math.pi/2))+.10*sk*v
    R=.0035+.0135*min(t/.5,1.)**.9+(.0075+.006*op)*o;R*=r.uniform(.93,1.07);bel=np.sin(np.minimum(vv*1.6,1)*math.pi/2)**.62;close=(.42-.42*_ss(.15,.85,t))*vv**2.2;rad=.003+R*bel*(1-close)+.0016*U*(1-.5*o)
    fl=op*o*r.uniform(.6,1.4);rad=rad+fl*.016*vv**2.4;c0=r.uniform(.60,.78);x=np.clip((vv-c0)/(1-c0),0,1);cu=x**1.7*(o*(.45+.8*op)+.06)*r.uniform(.7,1.3);rad=rad+cu*.0125+o*.0050*np.abs(U)**3*vv
    h=(H+.001*(1-t)**3-.012*o-.006*op*o)*r.uniform(.93,1.05);z=h*vv**(1-.2*o)-cu*x*.0125-fl*.006*vv**2-o*.005*np.abs(U)**3*vv
    p1,p2,p3=(r.uniform(0,6.3) for _ in range(3));w=(.0013*np.sin(U*2.7+p1)+.0008*np.sin(U*6.1+p2)+.0004*np.sin(U*11+p3))*vv**2.5*(.12+1.25*o);rad=rad+w;z=z+w*.7
    return np.stack([rad*np.cos(A),rad*np.sin(A),z],-1).reshape(-1,3),_quads(nu,nv),(np.clip(vv*1.1+.05,0,1)*(.86+.14*t)).reshape(-1)
def _leaf(L,Wd,r,ns=33,serr=.035):
    """render script"""
    v=np.linspace(0,1,ns);w=Wd/2*np.sin(math.pi*v**.78)**.72*(1-.10*v);w=w*(1+serr*np.where(np.arange(ns)%2,1,-1));w[0]=w[-1]=0;U=np.linspace(-1,1,7);fold=r.uniform(.12,.32);bend=r.uniform(.05,.45)*r.choice((1,1,-.5));P=[]
    for vi,wi in zip(v,w):
        x=U*wi;P.append(np.stack([x*math.cos(fold*.6),np.full(7,vi*L),np.abs(x)*fold-bend*L*vi**2*.5+.0012*np.sin(vi*19+U*5)*np.abs(U)],-1))
    return np.concatenate(P),_quads(7,ns),np.tile(.35+.35*np.abs(U)**.5,ns)
def _frame(z,x=(0,0,1)):
    z=np.asarray(z,float);z/=np.linalg.norm(z);y=np.cross(z,x);y=y/np.linalg.norm(y) if np.linalg.norm(y)>1e-3 else np.array((0,1.,0));return np.stack([np.cross(y,z),y,z],1)
def _rose_mats():
    P=_tinted('白玫瑰_瓣',[(0,(.55,.60,.30)),(.20,(.80,.78,.58)),(.5,(.88,.855,.765)),(1,(.90,.885,.85))],.48,trans=.45,bump=(700,.00016),Specular_IOR_Level=.35,Sheen_Weight=.2,Subsurface_Weight=.35,Subsurface_Scale=.004)
    G=_tinted('白玫瑰_梗叶',[(0,(.045,.085,.022)),(.35,(.022,.060,.016)),(.7,(.040,.095,.026)),(1,(.10,.035,.02))],.42,trans=.12,bump=(320,.00035));return [P,G]
def _rose(acc,base,axis,stem,r,op,floor=None):
    """render script"""
    n=r.randint(17,21);Q=_frame(axis);a0=r.uniform(0,6.3);sc=r.uniform(.84,1.0)
    for i in range(n):
        t=(i/(n-1));V,F,c=_petal(t,a0+i*2.39996+r.uniform(-.32,.32),op,r);V=base+(V*sc+(0,0,.004))@Q.T
        if floor is not None:z=floor(V[:,0],V[:,1])+.0012+.0016*(1-t);V[:,2]=z+np.logaddexp(0,(V[:,2]-z)/.0016)*.0016
        acc.add(V,F,0,c)
    z=np.linspace(-.008,.0055,7);k=9;a=np.arange(k)/k*6.2832;rr=np.array([.0030,.0052,.0066,.0070,.0062,.0045,.002]);V=np.stack([np.outer(rr,np.cos(a)),np.outer(rr,np.sin(a)),np.repeat(z[:,None],k,1)],-1).reshape(-1,3);acc.add(base+V@Q.T,_quads(k,7,True),1,.7)
    for i in range(5):
        L=r.uniform(.022,.031);v=np.linspace(0,1,8);w=.0042*(1-v)**.7*(.5+.9*np.sin(math.pi*np.minimum(v+.25,1)));cu=r.uniform(1.3,2.7);th=np.cumsum(np.full(8,cu/8))+.15
        d=np.cumsum(np.stack([np.sin(np.minimum(th,2.6)),np.cos(np.minimum(th,2.6))],-1)*L/8,0);b=a0+i*1.2566+r.uniform(-.15,.15);x=np.array((math.cos(b),math.sin(b),0));y=np.array((-math.sin(b),math.cos(b),0))
        V=np.concatenate([(.0055+d[j,0])*x+np.outer(np.array((-1,0,1))*w[j],y)+np.outer(np.array((.0008,0,.0008)),x)+(0,0,.002+d[j,1]*.8) for j in range(8)]);acc.add(base+V@Q.T,_quads(3,8),1,.62)
    S=np.asarray(stem);V,F=_tube(S,np.linspace(.0026,.0031,len(S)),7);acc.add(V,F,1,np.repeat(np.linspace(.6,.2,len(S)),7))
    V,F=_tube([S[-1]-(S[-1]-S[-2])*.02,S[-1]],[.0031,.0001],7);acc.add(V,F,1,.75)
    seg=np.r_[0,np.cumsum(np.linalg.norm(np.diff(S,axis=0),axis=1))];at=lambda q:np.array([np.interp(q,seg,S[:,i]) for i in range(3)])
    q=.05
    while q<seg[-1]-.02:
        T=at(q+.004)-at(q-.004);T/=np.linalg.norm(T);s=np.cross(T,(r.gauss(0,1),r.gauss(0,1),r.gauss(0,1)));s/=np.linalg.norm(s);h=r.uniform(.0035,.006);p=at(q);j=np.arange(5)
        V,F=_tube(np.array([p+s*.0018,p+s*(.0025+h*.4)+T*h*.12,p+s*(.0025+h*.75)+T*h*.38,p+s*(.0025+h)+T*h*.75]),[.0026,.0013,.0007,.0001],5);acc.add(V,F,1,np.repeat([.5,.8,1,1],5));q+=r.uniform(.022,.05)
    return seg,at
def _compound(acc,p,out,up,r,lift=None):
    """render script"""
    out=np.asarray(out,float);out/=np.linalg.norm(out);up=np.asarray(up,float);side=np.cross(out,up);side/=np.linalg.norm(side);up=np.cross(side,out);n=r.choice((3,5,5));L=.030+.018*(n//2);v=np.linspace(0,1,7)[:,None];P=p+out*L*v+up*(.010*np.sin(v*2.6))
    V,F=_tube(P,np.linspace(.0013,.0007,7),5);acc.add(V,F,1,.5);sl=[(1.,0.)]+[(1-.42*(k+1),s) for k in range(n//2) for s in(-1,1)]
    for q,s in sl:
        b=np.array([np.interp(q,v[:,0],P[:,i]) for i in range(3)]);d=out*(1 if s==0 else .35)+side*s*.95;d/=np.linalg.norm(d);sz=r.uniform(.85,1.1)*(1. if s==0 else .86);V,F,c=_leaf(.046*sz,.031*sz,r);w=np.cross(d,up);w/=np.linalg.norm(w);n_=np.cross(w,d)
        X=b+V[:,:1]*w+V[:,1:2]*d+V[:,2:]*n_;c=np.clip(c+r.uniform(-.1,.08),0,.7)
        if lift is not None:X[:,2]=np.maximum(X[:,2],lift(X[:,0],X[:,1])+.0015)
        acc.add(X,F,1,c)
def white_roses(n=6,y_range=(-.92,.10),front=.3,seed=2107,petals=((-.38,-2.75),(-.30,-3.05),(-.52,-2.30)),grains=True):
    """render script"""
    r=random.Random(seed);cof=D.objects['COFFIN'];lid=D.objects['寿板_盖'];bpy.context.view_layer.update();ML=cof.matrix_world.inverted()@lid.matrix_world;M=ML.inverted();xs=np.linspace(-.34,.34,69);ys=np.linspace(-1.2,1.1,116);H=np.full((len(ys),len(xs)),-9.)
    for j,y in enumerate(ys):
        for i,x in enumerate(xs):
            h=lid.ray_cast(M@Vector((x,y,2)),Vector((0,0,-1)))
            if h[0]:H[j,i]=(ML@h[1]).z
    top=H.copy();acc=_Acc();heads=[];stems=[];hz=lambda x,y:_bil(xs,ys,H,np.asarray(x,float),np.asarray(y,float));tz=lambda x,y:_bil(xs,ys,top,np.asarray(x,float),np.asarray(y,float));tries=0
    while len(heads)<n and tries<4000:
        tries+=1;yy=y_range[0]+(y_range[1]-y_range[0])*r.random()**(1+front);x=r.gauss(0,.085)
        if abs(x)>.19:continue
        th=(-math.pi/2 if r.random()<.72 else math.pi/2)+r.gauss(0,.42);d=np.array((math.cos(th),math.sin(th),0));L=r.uniform(.27,.40);op=r.choice((.10,.3,.45,.6,.8));hd=np.array((x,yy,0));tl=hd-d*L
        if abs(tl[0])>.27 or not -1.05<tl[1]<.95 or not -1.02<yy<.9:continue
        c=hd+d*.03
        if any(math.hypot(*(c-q)[:2])<.074 for q in heads):continue
        def seg(p,a,b):a,b,p=a[:2],b[:2],p[:2];t=np.clip((p-a)@(b-a)/((b-a)@(b-a)),0,1);return np.linalg.norm(p-a-t*(b-a))
        if any(seg(q,hd,tl)<.040 for q in heads) or any(seg(c,a,b)<.034 for a,b in stems):continue

        z0=float(hz(c[0],c[1]))+.030;v=np.linspace(0,1,26);lat=np.cross((0,0,1),d);bow=r.uniform(-.018,.018);P=hd-np.outer(v*L,d)+np.outer(np.sin(v*math.pi)*bow,lat);need=tz(P[:,0],P[:,1])+.0035;lo=None
        sag=-.012*np.sin(v*math.pi);zt=float(np.max((need-z0*(1-v)-sag)[3:]/v[3:]))
        P[:,2]=z0*(1-v)+zt*v+sag;tilt=r.uniform(.05,.30);ax=d*math.cos(tilt)+np.array((0,0,math.sin(tilt)));k=np.exp(-v*9)[:,None];P=P+0.
        P[1:5]=P[:1]-np.cumsum(np.linalg.norm(np.diff(P[:5],axis=0),axis=1))[:,None]*ax*np.array([.75,.5,.25,.08])[:,None]+(P[1:5]-P[:1])*np.array([.25,.5,.75,.92])[:,None]
        P[1:,2]=np.maximum(P[1:,2],need[1:]);sg,at=_rose(acc,P[0],ax,P,r,op,lambda a,b:hz(np.clip(a,-.28,.28),np.clip(b,-1.15,1.)));heads.append(c);stems.append((hd,tl))
        for q in sorted(r.uniform(.10,L-.06) for _ in range(r.choice((1,2,2,3)))):
            p=at(q);s=r.choice((-1,1));o_=lat*s*.8-d*r.uniform(-.3,.7)*-1+np.array((0,0,.12));_compound(acc,p,o_,(0,0,1),r,lambda a,b:tz(np.clip(a,-.3,.3),np.clip(b,-1.1,1.)))
        for p in P[4:]:
            i,j=np.abs(xs-p[0]).argmin(),np.abs(ys-p[1]).argmin();top[max(j-1,0):j+2,max(i-1,0):i+2]=np.maximum(top[max(j-1,0):j+2,max(i-1,0):i+2],p[2]+.003)
    mats=_rose_mats();o=acc.ob('白玫瑰_棺盖',mats,parent=cof);out=[o]
    if grains:
        q=np.random.default_rng(seed);m=900;cl=np.stack([q.normal(0,.10,9),q.uniform(-1,.8,9)],-1);k=q.integers(0,9,m);P=cl[k]+q.normal(0,1,(m,2))*np.array((.05,.11));P=P[np.abs(P[:,0])<.25];z=hz(P[:,0],P[:,1]);g=z>.5
        g=_grains('棺盖_雪粒',np.c_[P[g],z[g]],q.uniform(.0004,.0013,int(g.sum())),q);g.parent=cof;out.append(g)
    for i,(x,y) in enumerate(petals or ()):
        V,F,c=_petal(r.uniform(.72,1),0,.5,r);V=V-V.mean(0);e=np.linalg.svd(V,full_matrices=False)[2];V=V@e.T;V[:,2]*=(1 if V[len(V)//2,2]<0 else -1)*.8;a=r.uniform(0,6.3);R=np.array(((math.cos(a),-math.sin(a),0),(math.sin(a),math.cos(a),0),(0,0,1)));V=V@R.T
        V[:,2]+=.004;V[:,0]+=x;V[:,1]+=y;z=snow_z(V[:,0],V[:,1]);V[:,2]+=z.mean();V[:,2]+=max(0,float(np.quantile(z-V[:,2],.80)));out.append(_ob('玫瑰花瓣_%d'%i,V,F,mats[:1],col=np.clip(c+.1,0,1)))
    return out
def _grains(name,P,R,q,mat=None,smooth=True):
    """render script"""
    n=len(P);B=np.array(((1,0,0),(0,1,0),(-1,0,0),(0,-1,0),(0,0,1),(0,0,-1)),float);V=B[None]*q.uniform(.6,1.25,(n,6,1))*np.array((1.15,1.,.62))+q.normal(0,.22,(n,6,3));V=V*np.asarray(R)[:,None,None]+np.asarray(P)[:,None,:]+np.array((0,0,1))*np.asarray(R)[:,None,None]*.12
    T=np.array(((0,1,4),(1,2,4),(2,3,4),(3,0,4),(1,0,5),(2,1,5),(3,2,5),(0,3,5)));return _ob(name,V.reshape(-1,3),(T[None]+np.arange(n)[:,None,None]*6).reshape(-1,3),[mat or D.materials['雪']],smooth=smooth)

def snow_sparkle(amount=1.,near=(),radius=.9,crumbs=1.,relief=1.,mats=('雪','雪地')):
    """render script"""
    for n in mats:
        m=D.materials.get(n)
        if not m or m.get('dc_sparkle'):continue
        m['dc_sparkle']=1;nt=m.node_tree;N=nt.nodes;L=nt.links;b=N['Principled BSDF']
        def nd(t,**k):
            x=N.new('ShaderNode'+t)
            for a,v in k.items():setattr(x,a,v)
            return x
        def mth(op,a,b_=None,c=None):
            x=nd('Math',operation=op)
            for i,v in enumerate((a,b_,c)):
                if v is None:continue
                if hasattr(v,'node'):L.new(v,x.inputs[i])
                else:x.inputs[i].default_value=v
            return x.outputs[0]
        geo=nd('NewGeometry');pos=geo.outputs['Position'];cam=nd('CameraData');dist=cam.outputs['View Distance'];ray=nd('LightPath').outputs['Is Camera Ray']

        old=b.inputs['Normal'].links[0].from_socket if b.inputs['Normal'].links else None;h=None
        for sc,amp,det in((520,.00055,1),(85,.0016,3)):
            t=nd('TexNoise');t.inputs['Scale'].default_value=sc;t.inputs['Detail'].default_value=det;L.new(pos,t.inputs['Vector']);q=mth('MULTIPLY',t.outputs[0],amp*relief);h=q if h is None else mth('ADD',h,q)
        bp=nd('Bump');bp.inputs['Distance'].default_value=1;L.new(h,bp.inputs['Height'])
        fd=nd('MapRange');L.new(dist,fd.inputs['Value']);fd.inputs['From Min'].default_value=1.5;fd.inputs['From Max'].default_value=9;fd.inputs['To Min'].default_value=1;fd.inputs['To Max'].default_value=.1;L.new(fd.outputs[0],bp.inputs['Strength'])
        if old:L.new(old,bp.inputs['Normal'])
        L.new(bp.outputs[0],b.inputs['Normal'])

        mask=None;last=b.outputs[0];outs=[l.to_socket for l in b.outputs[0].links]
        for sc,thr,dot,far,wt in((620,.62,.42,3.5,.05),(170,.80,.20,14.,.09)):
            vo=nd('TexVoronoi');vo.inputs['Scale'].default_value=sc;L.new(pos,vo.inputs['Vector']);wn=nd('TexWhiteNoise',noise_dimensions='3D');L.new(vo.outputs['Color'],wn.inputs['Vector'])
            v1=nd('VectorMath',operation='SUBTRACT');L.new(vo.outputs['Color'],v1.inputs[0]);v1.inputs[1].default_value=(.5,.5,.5);v2=nd('VectorMath',operation='SCALE');L.new(v1.outputs[0],v2.inputs[0]);v2.inputs['Scale'].default_value=2.1
            v3=nd('VectorMath',operation='ADD');L.new(v2.outputs[0],v3.inputs[0]);L.new(geo.outputs['Normal'],v3.inputs[1]);v4=nd('VectorMath',operation='NORMALIZE');L.new(v3.outputs[0],v4.inputs[0])
            k=mth('MULTIPLY',mth('GREATER_THAN',wn.outputs['Value'],1-(1-thr)*min(amount,2.)),mth('LESS_THAN',vo.outputs['Distance'],dot));f=mth('SUBTRACT',1,mth('DIVIDE',dist,far));f.node.use_clamp=True
            k=mth('MULTIPLY',mth('MULTIPLY',k,f),mth('MULTIPLY',ray,wt));g=nd('BsdfAnisotropic') if hasattr(bpy.types,'ShaderNodeBsdfAnisotropic') else nd('BsdfGlossy');g.inputs['Roughness'].default_value=.24;L.new(v4.outputs[0],g.inputs['Normal'])
            cc=nd('CombineColor');[L.new(k,cc.inputs[i]) for i in range(3)];L.new(cc.outputs[0],g.inputs['Color']);ad=nd('AddShader');L.new(last,ad.inputs[0]);L.new(g.outputs[0],ad.inputs[1]);last=ad.outputs[0]
        for s in outs:L.new(last,s)
    if len(near) and crumbs>0:
        q=np.random.default_rng(2102);A=np.array([tuple(p)[:2] for p in near],float);n=int(26000*crumbs);c=A[q.integers(0,len(A),n)];a=q.uniform(0,6.2832,n);d=radius*np.sqrt(q.random(n));P=c+np.stack([np.cos(a)*d,np.sin(a)*d],-1)
        keep=np.array([noise.noise((x*7,y*7,3.1))+.55*noise.noise((x*23,y*23,1.7)) for x,y in P])+q.normal(0,.16,n)>-.02;P=P[keep];R=.0005+.0032*q.random(len(P))**5+.0009*q.random(len(P))
        P=P[~((P[:,0]>-.02)&(P[:,0]<1.3)&(P[:,1]>-3.5)&(P[:,1]<-.45))];R=R[:len(P)];z=snow_z(P[:,0],P[:,1]);return _grains('雪粒_近处',np.c_[P,z],R,q)

def _box(a,s):
    r=int(3*s);w=np.exp(-.5*(np.arange(-r,r+1)/s)**2);w/=w.sum()
    for ax in(0,1):
        p=np.pad(a,[(r,r) if i==ax else (0,0) for i in(0,1)],mode='edge');a=np.lib.stride_tricks.sliding_window_view(p,2*r+1,axis=ax)@w
    return a
def _walk(P,stride,gauge,toe,r,shuffle=2):
    """render script"""
    segs=[[]];
    for p in P:
        segs[-1].append(p)
        if len(p)>2:segs.append([p[:2]])
    O=[];sd=1
    for sg in segs:
        if len(sg)<2:continue
        stop=sg[-1][2] if len(sg[-1])>2 else None;p=np.array([q[:2] for q in sg],float);s=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))];t=np.linspace(0,s[-1],600);p=np.stack([np.interp(t,s,p[:,i]) for i in(0,1)],-1);k=max(3,int(.9/(s[-1]/600)))|1;k=min(k,299);e=np.pad(p,((k//2,k//2),(0,0)),mode='reflect',reflect_type='odd');p=np.stack([np.convolve(e[:,i],np.ones(k)/k,'valid') for i in(0,1)],-1)
        l=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))];at=lambda q:np.array([np.interp(q,l,p[:,0]),np.interp(q,l,p[:,1])]);m=max(2,round(l[-1]/stride));st=l[-1]/m
        for i in range(0 if not O else 1,m+(1 if stop is None else 0)):
            q=i*st;a,b=at(max(q-.12,0)),at(min(q+.12,l[-1]));h=math.atan2(b[1]-a[1],b[0]-a[0]);c=at(q);g=gauge*sd+r.gauss(0,.012);f=r.gauss(0,.024);O.append((c[0]-math.sin(h)*g+math.cos(h)*f,c[1]+math.cos(h)*g+math.sin(h)*f,h+toe*sd+r.gauss(0,.05),-sd,1.));sd=-sd
        if stop is not None:
            h=math.radians(stop);c=at(l[-1])
            for n in range(shuffle):
                for sd in(1,-1):g=(gauge*1.05+.004)*sd;f=r.gauss(0,.010)*(n+1);dx=r.gauss(0,.007)*n;O.append((c[0]-math.sin(h)*(g+dx)+math.cos(h)*f,c[1]+math.cos(h)*(g+dx)+math.sin(h)*f,h+toe*1.2*sd+r.gauss(0,.05)*n,-sd,.93+.10*n))
    return O
def _fbm(shape,cells,q,oct_=3,gain=.5):
    """render script"""
    o=np.zeros(shape,np.float32);a=1.
    for k in range(oct_):
        c=max(2.,cells/2**k);h,w=int(shape[0]/c)+3,int(shape[1]/c)+3;G=q.normal(0,1,(h,w));y=np.arange(shape[0])/c;x=np.arange(shape[1])/c;i=x.astype(int);j=y.astype(int);u=x-i;v=y-j;u=u*u*(3-2*u);v=v*v*(3-2*v);A=G[:,i]*(1-u)+G[:,i+1]*u;o+=(a*(A[j]*(1-v)[:,None]+A[j+1]*v[:,None])).astype(np.float32);a*=gain
    return o
def last_walk():
    """render script"""
    return ([(-1.35,-1.05),(-1.80,-2.4),(-2.35,-4.1),(-2.75,-5.6),(-2.94,-6.50,8),(-2.93,-7.9),(-2.80,-9.5),(-3.15,-10.55),(-4.5,-11.0),(-6.6,-11.10),(-9.3,-11.0)],
            [(-.62,-1.00),(-1.16,-2.4),(-1.86,-4.1),(-2.35,-5.6),(-2.595,-6.47,184),(-2.56,-7.9),(-2.42,-9.5),(-1.95,-10.5),(-.7,-10.90),(.9,-11.0),(2.6,-10.9)])
def footprints_last(**k):
    """render script"""
    return footprints(*last_walk(),**{**dict(clean=.62,erase=(-9.6,-1.62,-11.4,-1.1)),**k})
def _swap(name,fx,fy,FX,FY,ZF,DF,kx,ky,i0,j0,want,up,wet=None):
    """render script"""
    gx,gy,Z,DI=_grid();j1,i1=j0+len(ky),i0+len(kx);ni=np.r_[0,np.cumsum(kx)];nj=np.r_[0,np.cumsum(ky)]
    o=D.objects['雪地'];me=o.data;nl=len(me.loops);nf=len(me.polygons);lv=np.empty(nl,np.int32);me.loops.foreach_get('vertex_index',lv);ls=np.empty(nf,np.int32);me.polygons.foreach_get('loop_start',ls);lt=np.empty(nf,np.int32);me.polygons.foreach_get('loop_total',lt)
    low=np.minimum.reduceat(lv,ls);j,i=np.minimum(low//len(gx),len(gy)-2),np.minimum(low%len(gx),len(gx)-2);ex=np.zeros((len(gy)-1,len(gx)-1),bool);ex[j,i]=True;ex=ex[j0:j1,i0:i1]
    cell=np.maximum.reduceat(np.maximum.reduceat(want[:-1,:-1],nj[:-1],0),ni[:-1],1)&ex
    keep=np.zeros((j1-j0+1,i1-i0+1),bool)
    for a,b in((0,0),(0,1),(1,0),(1,1)):keep[a:a+j1-j0,b:b+i1-i0]|=~ex
    Z[j0:j1+1,i0:i1+1]=np.where(keep,Z[j0:j1+1,i0:i1+1],ZF[np.ix_(nj,ni)]);DI[j0:j1+1,i0:i1+1]=np.where(keep,DI[j0:j1+1,i0:i1+1],DF[np.ix_(nj,ni)]);zo=up(Z[j0:j1+1,i0:i1+1])
    gk=np.zeros((len(gy)-1,len(gx)-1),bool);gk[j0:j1,i0:i1]=cell;ok=~gk[j,i];lv=lv[np.repeat(ok,lt)];lt=lt[ok];co=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',co);co[2::3]=Z.ravel();mt=me.materials[0]
    m2=D.meshes.new('雪地_挖');m2.vertices.add(len(co)//3);m2.vertices.foreach_set('co',co);m2.loops.add(len(lv));m2.loops.foreach_set('vertex_index',lv);m2.polygons.add(len(lt));m2.polygons.foreach_set('loop_start',np.r_[0,np.cumsum(lt)[:-1]].astype(np.int32));m2.materials.append(mt);m2.update(calc_edges=True);m2.shade_smooth()
    m2.attributes.new('dirt','FLOAT','POINT').data.foreach_set('value',DI.astype(np.float32).ravel());o.data=m2;D.meshes.remove(me)
    I=np.arange(FX.size).reshape(FX.shape);q=np.repeat(np.repeat(cell,ky,0),kx,1);F=np.stack([I[:-1,:-1],I[:-1,1:],I[1:,1:],I[1:,:-1]],-1)[q];us=np.zeros(FX.size,bool);us[F]=True;ix=np.cumsum(us)-1
    ed=np.zeros(FX.shape,np.int8);ed[:-1,:-1]+=q;ed[1:,:-1]+=q;ed[:-1,1:]+=q;ed[1:,1:]+=q;b=(ed>0)&(ed<4);ZF=ZF.copy();ZF[b]=zo[b]
    p=_ob(name,np.stack([FX,FY,ZF],-1).reshape(-1,3)[us],ix[F],[mt])
    for n,a in(('dirt',DF),('wet',wet)):
        if a is not None:p.data.attributes.new(n,'FLOAT','POINT').data.foreach_set('value',a.reshape(-1)[us].astype(np.float32))
    ZF=ZF.astype(float);ZF[ed==0]=np.nan;_FINE.append((fx,fy,ZF));return p
def _tensor(x0,x1,y0,y1,mm,cap):
    gx,gy,Z,DI=_grid();i0,i1=np.searchsorted(gx,(x0,x1));j0,j1=np.searchsorted(gy,(y0,y1))
    while (gx[i1]-gx[i0])*(gy[j1]-gy[j0])/mm**2>cap:mm*=1.05
    kx=np.maximum(1,np.ceil(np.diff(gx[i0:i1+1])/mm).astype(int));ky=np.maximum(1,np.ceil(np.diff(gy[j0:j1+1])/mm).astype(int))
    f=lambda G,a,k:np.r_[np.concatenate([G[a+i]+(G[a+i+1]-G[a+i])*np.arange(n)/n for i,n in enumerate(k)]),G[a+len(k)]];fx,fy=f(gx,i0,kx),f(gy,j0,ky);FX,FY=np.meshgrid(fx.astype(np.float32),fy.astype(np.float32))
    def up(a):a=np.stack([np.interp(fx,gx[i0:i1+1],q) for q in a]);return np.stack([np.interp(fy,gy[j0:j1+1],a[:,k]) for k in range(a.shape[1])],1).astype(np.float32)
    return i0,i1,j0,j1,kx,ky,fx,fy,FX,FY,up
def footprints(path_a,path_b=None,clean=.55,stride=(.64,.52),depth=(.047,.034),seed=2105,crumbs=True,erase=None):
    """render script"""
    g=_grid();assert g,'雪地 已经被改过，footprints 要最先调';gx,gy,Z,DI=g;w3=lambda a,fn,r=4:fn(np.lib.stride_tricks.sliding_window_view(np.pad(a,r,mode='edge'),(2*r+1,2*r+1)),axis=(-1,-2))
    if erase:
        a0,a1=np.searchsorted(gx,erase[:2]);b0,b1=np.searchsorted(gy,erase[2:]);s_=np.s_[b0:b1,a0:a1];A_=Z[s_].copy();big=np.maximum(np.diff(gy)[b0:b1][:,None],np.diff(gx)[a0:a1][None])>.042;c_=np.where(big,w3(w3(A_,np.max,2),np.min,2),w3(w3(A_,np.max),np.min));m_=w3((c_-A_>.012).astype(float),np.max);m_=_box(m_,1.2);b_=_box(c_,2.2);e_=np.minimum(np.minimum(np.arange(b1-b0),np.arange(b1-b0)[::-1])[:,None],np.minimum(np.arange(a1-a0),np.arange(a1-a0)[::-1])[None]);m_=m_*np.clip(e_/5,0,1)
        Z[s_]=A_*(1-m_)+b_*m_
    r=random.Random(seed);rows=[]
    for p,st,ga,to in((path_a,stride[0],.080,.13),(path_b,stride[1],.055,.06)):rows.append(_walk(p,st,ga,to,r) if p else [])
    A=np.array([s[:2] for w in rows for s in w]);pad=clean+.35;i0,i1=np.searchsorted(gx,(A[:,0].min()-pad,A[:,0].max()+pad));j0,j1=np.searchsorted(gy,(A[:,1].min()-pad,A[:,1].max()+pad));mm=.0052
    while (gx[i1]-gx[i0])*(gy[j1]-gy[j0])/mm**2>9e6:mm*=1.1
    kx=np.maximum(1,np.ceil(np.diff(gx[i0:i1+1])/mm).astype(int));ky=np.maximum(1,np.ceil(np.diff(gy[j0:j1+1])/mm).astype(int))
    f=lambda G,a,k:np.r_[np.concatenate([G[a+i]+(G[a+i+1]-G[a+i])*np.arange(n)/n for i,n in enumerate(k)]),G[a+len(k)]];fx,fy=f(gx,i0,kx),f(gy,j0,ky);FX,FY=np.meshgrid(fx.astype(np.float32),fy.astype(np.float32))
    def up(a):a=np.stack([np.interp(fx,gx[i0:i1+1],q) for q in a]);return np.stack([np.interp(fy,gy[j0:j1+1],a[:,k]) for k in range(a.shape[1])],1).astype(np.float32)
    S=Z[j0:j1+1,i0:i1+1];sm=S.copy()
    sm=_box(w3(w3(sm,np.max),np.min),2.6)
    zo,zc=up(S),up(sm);dr=up(DI[j0:j1+1,i0:i1+1])

    dd=np.full(FX.shape,9.,np.float32)
    for w in rows:
        for a,b in zip(w,w[1:]):
            a,b=np.array(a[:2]),np.array(b[:2]);e=b-a;m=clean*1.5+.25;si,ci=np.searchsorted(fx,(min(a[0],b[0])-m,max(a[0],b[0])+m));sj,cj=np.searchsorted(fy,(min(a[1],b[1])-m,max(a[1],b[1])+m));s=np.s_[sj:cj,si:ci];X,Y=FX[s]-a[0],FY[s]-a[1]
            q=np.clip((X*e[0]+Y*e[1])/max(e@e,1e-6),0,1);dd[s]=np.minimum(dd[s],np.hypot(X-q*e[0],Y-q*e[1]))
    dn=np.full(FX.shape,9.,np.float32)
    for w in rows:
        for a in w:si,ci=np.searchsorted(fx,(a[0]-.34,a[0]+.34));sj,cj=np.searchsorted(fy,(a[1]-.34,a[1]+.34));s=np.s_[sj:cj,si:ci];dn[s]=np.minimum(dn[s],np.hypot(FX[s]-a[0],FY[s]-a[1]))
    fine=_ss(.285,.16,dn)
    wt=_ss(clean,clean*.40,dd+.06*_fbm(FX.shape,90,np.random.default_rng(5),2));edge=np.minimum(np.minimum(FX-fx[0],fx[-1]-FX),np.minimum(FY-fy[0],fy[-1]-FY));wt=wt*_ss(.02,.2,edge)
    for x0,x1,y0,y1 in((-.85,.85,-.21,.21),(-.02,1.35,-3.65,-.45)):
        wt=wt*_ss(.03,.20,np.hypot(np.maximum(np.maximum(x0-FX,FX-x1),0),np.maximum(np.maximum(y0-FY,FY-y1),0)))
    q=np.random.default_rng(seed);und=sum(np.sin((FX*math.cos(a)+FY*math.sin(a))*k+p)*h for a,k,p,h in zip(q.uniform(0,6.3,7),q.uniform(8,34,7),q.uniform(0,6.3,7),q.uniform(.0008,.0022,7)))
    und=und+.0011*_fbm(FX.shape,16,q,4,.62)*(.25+.75*fine)
    lump=_fbm(FX.shape,3.2,q,2,.6);Zb=zo*(1-wt)+(zc+und)*wt+.0003*lump*fine
    try:Zb=Zb+.034*_hmap('净',FX,FY,_SC['净'])*wt*(.25+.75*fine)*_ss(.02,.25,edge)
    except Exception as e:print('没有 cemdress21.blend，脚印旁边的雪不带扫描起伏',e)
    ZF=Zb.copy();DF=dr*(1-wt);bits=[]
    for w,(L,Wd),dep,flat in zip(rows,((.300,.108),(.240,.084)),depth,(False,True)):
        for n,(x,y,a,side,hv) in enumerate(w):
            R=.30;si,ci=np.searchsorted(fx,(x-R,x+R));sj,cj=np.searchsorted(fy,(y-R,y+R))
            if ci-si<8 or cj-sj<8:continue
            s=np.s_[sj:cj,si:ci];X=FX[s]-x;Y=FY[s]-y;u=(X*math.cos(a)+Y*math.sin(a))/L;v=(-X*math.sin(a)+Y*math.cos(a))*side;t=np.clip(u+.5,0,1)
            T=[0,.03,.08,.18,.28,.40,.52,.64,.76,.87,.95,1];hw=Wd/2*np.interp(t,T,[.20,.50,.66,.74,.70,.58,.64,.88,1,.84,.50,.12] if flat else [.30,.58,.74,.80,.76,.66,.74,.94,1,.86,.56,.20])
            ph=r.uniform(0,6.3);lm=lump[s];jag=.0022*np.sin(u*17+ph)+.0016*np.sin(u*41+v*90+ph*2)+.0014*lm;c=.10*Wd*np.sin(t*math.pi)
            d=np.where(np.abs(u)<.5,np.abs(v+c)-hw,np.hypot(np.maximum(np.abs(v+c)-hw*.6,0),(np.abs(u)-.5)*L))+jag
            dp=dep*r.uniform(.88,1.08)*hv;k=_ss(.013,-.011,d+.003*lm);arch=_ss(.26,.31,t)*_ss(.48,.40,t);floor=dp*(1-(.18 if flat else .42)*arch+.10*(t<.26)+.10*_ss(.7,1,t))
            tex=0 if flat else .0016*np.sign(np.sin(u*L*2*math.pi/.012))*(1-arch)
            tex=tex+.0007*np.sin(X*131+ph)*np.sin(Y*173)+.0007*np.sin(X*390+Y*120)*np.sin(Y*431+ph)
            if hv>.95 and n%7!=6:
                g_=np.exp(-((v+.004*side)/(.016 if flat else .024))**2)*_ss(-.50-(.20 if flat else .34),-.50,u)*(u<-.40)*dp*r.uniform(.25,.6);ZF[s]=np.minimum(ZF[s],Zb[s]-g_+.0012*lm*(g_>.002))
            b=Zb[s];ZF[s]=ZF[s]*(1-k)+np.minimum(ZF[s],b-floor+tex)*k

            rim=np.exp(-((d-.020)/.012)**2)*(d>-.004)*np.clip(.55+.5*np.sin(u*7+ph)+.35*np.sin(v*60+u*23+ph),.1,1.4)*(1+.7*_ss(.4,.55,u))*np.clip(.75+.55*lm,.1,2.2);ZF[s]+=(.0065 if flat else .0105)*rim
            DF[s]=np.maximum(DF[s],.05*k*(1-.5*flat));m=60 if not flat else 34
            e=np.array([(r.gauss(.5,.16)*L+.03,r.gauss(0,.045)) if r.random()<.6 else (r.uniform(-.55,.55)*L,r.choice((-1,1))*(Wd/2+abs(r.gauss(0,.022)))) for _ in range(m)]);bits.append(np.c_[x+e[:,0]*math.cos(a)-e[:,1]*math.sin(a),y+e[:,0]*math.sin(a)+e[:,1]*math.cos(a)])
    _swap('雪地_脚印',fx,fy,FX,FY,ZF,DF,kx,ky,i0,j0,dn<.29,up)
    if crumbs:
        B=np.concatenate(bits);q=np.random.default_rng(seed);R=.0010+.0075*q.random(len(B))**3.2;_grains('脚印_碎雪',np.c_[B,snow_z(B[:,0],B[:,1])-R*.25],R,q)
    return rows

_SC=dict(净=2.0,脏=1.55,泥=1.30)
def _scan(n):
    if n not in D.images:
        import os
        p=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../sets/cemdress21.blend')
        with D.libraries.load(p,link=False) as (a,b):b.images=[i for i in a.images if i not in D.images]
    return D.images[n]
def _hmap(n,X,Y,sc):
    """render script"""
    k='h'+n
    if k not in _G:im=_scan('扫_%s_高'%dict(净='雪净',脏='雪脏').get(n,n));w,h=im.size;a=np.empty(w*h*im.channels,np.float32);im.pixels.foreach_get(a);a=a[::im.channels].reshape(h,w);a=(a-np.median(a))/(np.percentile(a,98)-np.percentile(a,2));_G[k]=a.astype(np.float16)
    a=_G[k];h,w=a.shape;u=np.mod(X/sc,1)*w-.5;v=np.mod(Y/sc,1)*h-.5;i=np.floor(u).astype(int);j=np.floor(v).astype(int);u=u-i;v=v-j;g=lambda b,c:a[(j+b)%h,(i+c)%w].astype(np.float32)
    return ((g(0,0)*(1-u)+g(0,1)*u)*(1-v)+(g(1,0)*(1-u)+g(1,1)*u)*v).astype(np.float32)
def _snow_shader(name,flat=True):
    """render script"""
    m=D.materials[name]
    if m.get('dc_real'):return
    m['dc_real']=1;nt=m.node_tree;N=nt.nodes;L=nt.links;b=N['Principled BSDF']
    def nd(t,**k):
        x=N.new('ShaderNode'+t)
        for a,v in k.items():setattr(x,a,v)
        return x
    def M(op,a,b_=None,c=None,cl=False):
        x=nd('Math',operation=op,use_clamp=cl)
        for i,v in enumerate((a,b_,c)):
            if v is None:continue
            if hasattr(v,'node'):L.new(v,x.inputs[i])
            else:x.inputs[i].default_value=v
        return x.outputs[0]
    def rm(x,a,b_,c=0.,d=1.):
        r=nd('MapRange',interpolation_type='SMOOTHSTEP');L.new(x,r.inputs[0])
        for i,v in enumerate((a,b_,c,d)):r.inputs[i+1].default_value=v
        return r.outputs[0]
    def mx(f,a,c,mode='MIX'):
        x=nd('Mix',data_type='RGBA',blend_type=mode)
        for i,v in((0,f),(6,a),(7,c)):
            if hasattr(v,'node'):L.new(v,x.inputs[i])
            elif i:x.inputs[i].default_value=(*v,1)
            else:x.inputs[0].default_value=v
        return x.outputs[2]
    pos=nd('NewGeometry').outputs['Position']
    def tex(n,sc):
        v=nd('VectorMath',operation='SCALE');L.new(pos,v.inputs[0]);v.inputs['Scale'].default_value=1/sc;t=nd('TexImage',image=_scan(n),projection='FLAT' if flat else 'BOX')
        if not flat:t.projection_blend=.3
        L.new(v.outputs[0],t.inputs[0]);return t.outputs[0]
    def noi(sc,det=4,ro=.6):t=nd('TexNoise');t.inputs['Scale'].default_value=sc;t.inputs['Detail'].default_value=det;t.inputs['Roughness'].default_value=ro;L.new(pos,t.inputs['Vector']);return t.outputs[0]
    dirt=nd('Attribute',attribute_name='dirt').outputs['Fac'];wet=nd('Attribute',attribute_name='wet').outputs['Fac'];big=noi(1.3,4);mid=noi(6.,5,.65);grit=noi(95,3,.7)
    h1=tex('扫_雪净_高',_SC['净'])
    trod=rm(M('ADD',dirt,M('MULTIPLY',M('SUBTRACT',mid,.5),.30)),.04,.26);mud=rm(M('ADD',dirt,M('MULTIPLY',M('SUBTRACT',mid,.5),.75)),.40,.60)
    if not flat:trod=M('MULTIPLY',rm(mid,.56,.72),.35);mud=0.

    c=mx(rm(big,.34,.66),(.70,.745,.80),(.86,.875,.885));c=mx(M('MULTIPLY',rm(h1,.62,.44),.45),c,(.62,.685,.76));c=mx(M('MULTIPLY',rm(grit,.66,.80),.16),c,(.30,.27,.23))
    c=mx(M('MULTIPLY',trod,.55),c,(.47,.49,.51));h3=None;hm=None
    if flat:
        s3=tex('扫_雪脏_色',_SC['脏']);h3=tex('扫_雪脏_高',_SC['脏']);c=mx(M('MULTIPLY',trod,.80),c,s3)
        sm=tex('扫_泥_色',_SC['泥']);hm=tex('扫_泥_高',_SC['泥']);c=mx(mud,c,mx(1.,sm,(.30,.27,.235),'MULTIPLY'))
    c=mx(M('MULTIPLY',wet,.80),c,(.075,.078,.08));L.new(c,b.inputs['Base Color'])
    ice=M('MULTIPLY',rm(noi(3.1,5,.7),.54,.66),rm(h1,.50,.62));ro=M('SUBTRACT',.62,M('MULTIPLY',ice,.36));ro=M('ADD',ro,M('MULTIPLY',M('SUBTRACT',grit,.5),.25))
    if flat:
        rt=tex('扫_泥_糙',_SC['泥']);pud=rm(hm,.52,.36);ro=M('ADD',M('MULTIPLY',ro,M('SUBTRACT',1.,mud)),M('MULTIPLY',mud,M('MAXIMUM',M('SUBTRACT',M('MULTIPLY',rt,.62),M('MULTIPLY',pud,.38)),.07)));ro=M('SUBTRACT',ro,M('MULTIPLY',M('MULTIPLY',trod,rm(h3,.42,.28)),.28))
    ro=M('MAXIMUM',M('SUBTRACT',ro,M('MULTIPLY',wet,.42)),.08);L.new(ro,b.inputs['Roughness'])
    ss=M('MULTIPLY',.55,M('SUBTRACT',1.,wet))
    if flat:ss=M('MULTIPLY',ss,M('SUBTRACT',1.,mud))
    L.new(ss,b.inputs['Subsurface Weight']);b.inputs['Subsurface Radius'].default_value=(.42,.70,1.);b.inputs['Subsurface Scale'].default_value=.016;b.inputs['Specular IOR Level'].default_value=.42

    hh=M('ADD',M('MULTIPLY',h1,.016),M('MULTIPLY',grit,.0032));hh=M('ADD',hh,M('MULTIPLY',noi(28,4,.7),.007))
    if flat:hh=M('ADD',M('MULTIPLY',hh,M('SUBTRACT',1.,trod)),M('ADD',M('MULTIPLY',M('MULTIPLY',trod,M('SUBTRACT',1.,mud)),M('MULTIPLY',h3,.022)),M('MULTIPLY',mud,M('MULTIPLY',hm,.022))))
    bp=nd('Bump');bp.inputs['Distance'].default_value=1.;bp.inputs['Strength'].default_value=.8;L.new(hh,bp.inputs['Height']);x=b.inputs['Normal'];old=x.links[0].from_node if x.links else None
    if m.get('dc_sparkle') and old is not None:L.new(bp.outputs[0],old.inputs['Normal'])
    else:L.new(bp.outputs[0],x)
def _mud_shader():
    """render script"""
    m=D.materials['泥土']
    if m.get('dc_real'):return
    m['dc_real']=1;nt=m.node_tree;N=nt.nodes;L=nt.links;b=N['Principled BSDF'];g=N.new('ShaderNodeNewGeometry');v=N.new('ShaderNodeVectorMath');v.operation='SCALE';v.inputs['Scale'].default_value=1/.85;L.new(g.outputs['Position'],v.inputs[0]);o={}
    for k in('色','糙','高'):t=N.new('ShaderNodeTexImage');t.image=_scan('扫_泥_'+k);t.projection='BOX';t.projection_blend=.35;L.new(v.outputs[0],t.inputs[0]);o[k]=t.outputs[0]
    n=N.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=2.6;n.inputs['Detail'].default_value=5;L.new(g.outputs['Position'],n.inputs['Vector']);w=N.new('ShaderNodeMapRange');w.interpolation_type='SMOOTHSTEP';L.new(n.outputs[0],w.inputs[0])
    for i,x in enumerate((.40,.60,0.,1.)):w.inputs[i+1].default_value=x
    c=N.new('ShaderNodeMix');c.data_type='RGBA';L.new(w.outputs[0],c.inputs[0]);c.inputs[6].default_value=(.50,.45,.40,1);c.inputs[7].default_value=(.21,.18,.15,1);d=N.new('ShaderNodeMix');d.data_type='RGBA';d.blend_type='MULTIPLY';d.inputs[0].default_value=1;L.new(o['色'],d.inputs[6]);L.new(c.outputs[2],d.inputs[7]);L.new(d.outputs[2],b.inputs['Base Color'])
    r=N.new('ShaderNodeMath');r.operation='MULTIPLY';L.new(o['糙'],r.inputs[0]);q=N.new('ShaderNodeMapRange');L.new(w.outputs[0],q.inputs[0]);q.inputs[3].default_value=.95;q.inputs[4].default_value=.42;L.new(q.outputs[0],r.inputs[1]);L.new(r.outputs[0],b.inputs['Roughness'])
    p=N.new('ShaderNodeBump');p.inputs['Distance'].default_value=.035;p.inputs['Strength'].default_value=.9;L.new(o['高'],p.inputs['Height']);L.new(p.outputs[0],b.inputs['Normal'])
def _shards(name,P,Z,S_,q,mat,flat=.28,tilt=.5):
    """render script"""
    I=[(math.sin(t)*math.cos(p),math.sin(t)*math.sin(p),math.cos(t)) for t in(.02,.75,1.45,2.2,3.12) for p in np.arange(7)/7*6.2832];I=np.array(I);F=_quads(7,5,True);n=len(P);A=q.uniform(0,6.3,n);V=[];C_=[]
    for k in range(n):
        s=S_[k];o=q.normal(0,1,(35,3))*.10;v=(I+o)*np.array((q.uniform(.7,1.4),q.uniform(.5,1.),flat*q.uniform(.6,1.4)));v=np.sign(v)*np.abs(v)**.82;R=np.array(Matrix.Rotation(A[k],3,'Z')@Matrix.Rotation(q.normal(0,tilt),3,'X'));V.append(v*s@R.T+(P[k,0],P[k,1],Z[k]+s*flat*.35));C_.append(np.full(35,q.random()))
    return _ob(name,np.concatenate(V),(F[None]+np.arange(n)[:,None,None]*35).reshape(-1,4),[mat],smooth=False,col=np.concatenate(C_))
def real_snow(area=(-1.95,2.45,-5.0,.62),mm=.0060,height=1.,bits=True,sparkle=.8,cap=1.1e6,grave=True):
    """render script"""
    for n in('雪地','雪'):_snow_shader(n,n=='雪地')
    if grave:_mud_shader()
    out=[]
    if area:
        i0,i1,j0,j1,kx,ky,fx,fy,FX,FY,up=_tensor(*area,mm,cap);gx,gy,Z,DI=_grid();q=np.random.default_rng(2170);zo=up(Z[j0:j1+1,i0:i1+1]);d=up(DI[j0:j1+1,i0:i1+1]);nz=_fbm(FX.shape,26,q,4,.6)*.5;dd=d+nz*.10*(d>.01);trod=_ss(.04,.26,dd);mud=_ss(.40,.60,dd+nz*.12)
        e=np.minimum(np.minimum(FX-fx[0],fx[-1]-FX),np.minimum(FY-fy[0],fy[-1]-FY));w=_ss(.01,.22,e)
        if _FINE:
            k=np.zeros((j1-j0+1,i1-i0+1));CX,CY=np.meshgrid(gx[i0:i1+1],gy[j0:j1+1])
            for a_,b_,c_ in _FINE:
                v=(CX>=a_[0])&(CX<=a_[-1])&(CY>=b_[0])&(CY<=b_[-1]);k[v]=np.maximum(k[v],np.isfinite(_bil(a_,b_,c_,CX[v],CY[v])))
            w=w*(1-_ss(.0,.42,up(_box(k,2.6))))
        h=(1-trod)*(.034*_hmap('净',FX,FY,_SC['净'])+.0045*nz*_ss(0,.5,nz))+trod*(1-mud)*.040*_hmap('脏',FX,FY,_SC['脏'])+mud*.036*_hmap('泥',FX,FY,_SC['泥'])
        fr=np.exp(-((mud-.35)/.22)**2)*(trod>.5);h=h+fr*(.006+.006*nz)
        h=h+.0011*_fbm(FX.shape,3.,q,2,.6)*(1-.4*mud);wet=np.clip(fr*np.clip(nz*1.2,0,.55),0,1)
        for cx,cy,hx,hy in [(0,0,.845,.21)]+[(o.location.x,o.location.y,o.dimensions.x/2,o.dimensions.y/2) for o in D.objects if o.name.startswith('墓碑_') and fx[0]-1<o.location.x<fx[-1]+1 and fy[0]-1<o.location.y<fy[-1]+1]:
            r=np.hypot(np.maximum(np.abs(FX-cx)-hx,0),np.maximum(np.abs(FY-cy)-hy,0));s_=(.65+.35*(FY<cy))*np.clip(.75+.45*nz,.15,1.3);g=np.exp(-(r/(.024*s_+.006))**2);h=h-.045*g*s_;wet=np.maximum(wet,np.exp(-(r/(.036*s_+.006))**2)*np.clip(s_,0,1));h=h+.010*np.exp(-((r-.075)/.03)**2)*np.clip(.5+nz,0,1)
        zz=zo+h*w*height;p=_swap('雪地_真',fx,fy,FX,FY,zz,np.maximum(d,0),kx,ky,i0,j0,np.ones(FX.shape,bool),up,wet=wet*w);out.append(p)
    if bits and area:
        q=np.random.default_rng(2171);x0,x1,y0,y1=area;A=(x1-x0)*(y1-y0);g=_grid();pit=lambda P,m=0.:(P[:,0]>.10-m)&(P[:,0]<1.18+m)&(P[:,1]>-3.32-m)&(P[:,1]<-.62+m);base=lambda P:(np.abs(P[:,0])<.86)&(np.abs(P[:,1])<.22);dt=lambda P:_bil(g[0],g[1],g[3],P[:,0],P[:,1])
        rnd=lambda n:np.c_[q.uniform(x0+.05,x1-.05,n),q.uniform(y0+.05,y1-.05,n)]
        P=rnd(int(520*A));dv=dt(P);P=P[(q.random(len(P))<_ss(.05,.25,dv)*_ss(.75,.4,dv)*.42+.015)&~pit(P)&~base(P)];s_=.0025+.013*q.random(len(P))**3
        m,b=_mat('冰碴',(.70,.78,.84),.16,Transmission_Weight=.55,IOR=1.31,Subsurface_Weight=.25,Subsurface_Scale=.01);out.append(_shards('冰碴',P,snow_z(P[:,0],P[:,1]),s_,q,m,.30,.55))
        P=rnd(int(300*A));dv=dt(P);P=P[(q.random(len(P))<_ss(.30,.60,dv)*.55)&~pit(P,.01)&~base(P)];s_=.0022+.013*q.random(len(P))**3.5;m=_tinted('湿石子',[(0,(.050,.045,.040)),(.5,(.13,.115,.10)),(.85,(.20,.18,.16)),(1,(.34,.32,.29))],.30,bump=(300,.0006));out.append(_shards('石子',P,snow_z(P[:,0],P[:,1])-s_*.15,s_,q,m,.72,.3))

        r=random.Random(2172);acc=_Acc();P=rnd(int(75*A));cl=np.array([noise.noise((x*1.9,y*1.9,5.)) for x,y in P]);dv=dt(P);P=P[(q.random(len(P))<_ss(-.05,.35,cl)*(.35+.65*_ss(.02,.2,dv)))&~pit(P,.02)&~base(P)];Zp=snow_z(P[:,0],P[:,1])
        for (x,y),z in zip(P,Zp):
            for _ in range(r.choice((1,2,3,4))):
                L=r.uniform(.03,.11);a=r.uniform(0,6.3);t=np.linspace(0,1,6);ln=r.uniform(.3,1.5);hx=np.cumsum(np.sin(ln*t+.15))*L/6;hz=np.cumsum(np.cos(ln*t*1.25+.15))*L/6;bx,by=x+r.gauss(0,.012),y+r.gauss(0,.012);C0=np.c_[bx+hx*math.cos(a),by+hx*math.sin(a),z-.012+hz];w_=r.uniform(.0009,.0020)*(1-t**2*.92);sd=np.array((-math.sin(a),math.cos(a),0));V=np.concatenate([np.stack([p-sd*k,p+(0,0,-.3*k),p+sd*k]) for p,k in zip(C0,w_)]);acc.add(V,_quads(3,6),0,np.repeat(r.random()*.7+.3*t,3))
        if acc.n:out.append(acc.ob('草茎_冻住',[_tinted('枯草茎',[(0,(.12,.080,.032)),(.5,(.30,.22,.105)),(1,(.46,.37,.21))],.55,trans=.2)]))

        acc=_Acc()
        for _ in range(150 if grave else 0):
            sd=r.choice('WESN');u=r.random();x,y,nx_,ny_={'W':(.09,-3.3+2.65*u,1,0),'E':(1.19,-3.3+2.65*u,-1,0),'S':(.12+1.03*u,-3.33,0,1),'N':(.12+1.03*u,-.61,0,-1)}[sd];z=-abs(r.gauss(.02,.13));L=r.uniform(.03,.16);n=8;p=np.array((x,y,z));v=np.array((nx_*r.uniform(.5,1),ny_*r.uniform(.5,1),r.uniform(-.7,.1)))+np.array((abs(ny_),abs(nx_),0))*r.gauss(0,.6);C0=[p]
            for i in range(n):v=v/np.linalg.norm(v)+np.array((r.gauss(0,.28),r.gauss(0,.28),-.22+r.gauss(0,.2)));C0.append(C0[-1]+v/np.linalg.norm(v)*L/n)
            R0=r.choice((.0005,.0007,.0010,.0010,.0022));V,F=_tube(np.array(C0),R0*np.linspace(1,.25,n+1),5);acc.add(V,F,0,r.random())
        if acc.n:out.append(acc.ob('须根',[_tinted('须根',[(0,(.045,.026,.014)),(.6,(.13,.080,.042)),(1,(.28,.20,.12))],.6)]))
    snow_sparkle(sparkle,relief=.45);return out

def _powder_mat():
    if D.materials.get('雪沫_风'):return D.materials['雪沫_风']
    m,b=_mat('雪沫_风',(.93,.95,1.),.35);nt=m.node_tree;t=nt.nodes.new('ShaderNodeBsdfTranslucent');t.inputs['Color'].default_value=(1,.98,.95,1);x=nt.nodes.new('ShaderNodeMixShader');x.inputs[0].default_value=.6
    nt.links.new(b.outputs[0],x.inputs[1]);nt.links.new(t.outputs[0],x.inputs[2]);nt.links.new(x.outputs[0],nt.nodes['Material Output'].inputs['Surface']);return m
def _track(name,pos,rad,frames,step,q,mat):
    """render script"""
    n=len(rad(1));B=np.array(((1,0,-.5),(-.6,.85,-.4),(-.5,-.8,-.45),(0,.05,1)),float);B=B[None]*q.uniform(.6,1.35,(n,4,1))+q.normal(0,.12,(n,4,3))

    ax=q.normal(size=(n,3));ax/=np.linalg.norm(ax,axis=1,keepdims=True);w=q.uniform(-.10,.10,n);p0=q.uniform(0,6.3,n)
    def V(f):
        a=(p0+w*f)[:,None,None];k=ax[:,None,:];R=B*np.cos(a)+np.cross(np.broadcast_to(k,B.shape),B)*np.sin(a)+k*np.sum(k*B,-1,keepdims=True)*(1-np.cos(a));return (R*rad(f)[:,None,None]+pos(f)[:,None,:]).astype(np.float32).ravel()
    T=np.array(((0,1,3),(1,2,3),(2,0,3),(1,0,2)));fs=list(range(frames[0]-1,frames[1]+step+1,step));o=_ob(name,V(fs[0]).reshape(-1,3),(T[None]+np.arange(n)[:,None,None]*4).reshape(-1,3),[mat],smooth=False)
    for i,f in enumerate(fs):k=o.shape_key_add(name='k%d'%i,from_mix=False);k.data.foreach_set('co',V(f));k.interpolation='KEY_LINEAR'
    K=o.data.shape_keys;K.use_relative=False;tm=[k.frame for k in K.key_blocks]
    for f,t in((fs[0],tm[0]),(fs[-1],tm[-1])):K.eval_time=t;K.keyframe_insert('eval_time',frame=f)
    _interp(K,'LINEAR');o.visible_shadow=False;return o
def blowing_snow(cam=None,amount=1.,area=None,frames=None,wind=(.85,.52),tops=True,seed=2103,step=5):
    """render script"""
    S=bpy.context.scene;fr=frames or (S.frame_start,S.frame_end);q=np.random.default_rng(seed);W=np.array(wind,float)
    if area is None:
        C_=[];f0=S.frame_current
        for f in np.linspace(fr[0],fr[1],9).astype(int):
            S.frame_set(int(f));m=cam.matrix_world;p=np.array(m.translation)[:2];d=np.array(m.to_3x3()@Vector((0,0,-1)))[:2];d/=np.linalg.norm(d)+1e-6;C_.append((p,d))
        S.frame_set(f0)
    def spots(n):
        if area is not None:return np.stack([q.uniform(area[0],area[1],n),q.uniform(area[2],area[3],n)],-1)
        k=q.integers(0,len(C_),n);d=1.+8*q.random(n)**1.3;a=q.uniform(-.62,.62,n);D_=np.array([c[1] for c in C_])[k];P_=np.array([c[0] for c in C_])[k];return P_+np.stack([D_[:,0]*np.cos(a)-D_[:,1]*np.sin(a),D_[:,0]*np.sin(a)+D_[:,1]*np.cos(a)],-1)*d[:,None]
    n=int(5200*amount);m=max(6,int(30*amount));N=fr[1]-fr[0]+1;c=spots(m);wl=np.linalg.norm(W);wd=W/wl;wp=np.array((-wd[1],wd[0]))
    k=q.integers(0,m,n);life=q.uniform(45,100,n);t0=fr[0]+q.uniform(-90,0,m)[k]+q.normal(0,16,n)
    per=life+q.uniform(25,90,n);along=q.normal(0,.75,n);across=q.normal(0,.10,n)+.10*np.sin(along*2.2+k);sp=q.uniform(.65,1.25,n);hz_=.012+.13*q.random(n)**2.6;r0=.00045+.0011*q.random(n)**2.2;ph=q.uniform(0,6.3,(n,3))
    grd={}
    def st(f):
        a=(f-t0)/per;cyc=np.floor(a);return (a-cyc)*per/life,cyc
    def pos(f):
        u,cyc=st(f);uu=np.clip(u,0,1);s=(uu-.5)*life/30*wl*sp;jx=np.sin(cyc*12.9898+k*4.1)*.8;jy=np.sin(cyc*78.233+k*2.3)*.5
        X=c[k]+wd*(along+s+jx)[:,None]+wp*(across+jy+.05*np.sin(s*3.1+ph[:,0])+.02*np.sin(s*9+ph[:,1]))[:,None];z=snow_z(X[:,0],X[:,1]) if len(X) else 0
        return np.c_[X,z+.004+hz_*np.sin(np.pi*np.minimum(uu*1.15,1))**.8+.012*np.sin(uu*9+ph[:,2])*uu*(1-uu)*4]
    def rad(f):u,_=st(f);return r0*_ss(0,.18,u)*_ss(1,.75,u)
    out=[_track('雪沫_贴地',pos,rad,fr,step,q,_powder_mat())]
    if tops:
        S_=[(-.70,.70,-.10,.12,1.02)]
        for o in D.objects:
            if o.name.startswith('墓碑_') and math.hypot(o.location.x,o.location.y)<7:h=o.location.z+o.dimensions.z;w=o.dimensions.x*.42;S_.append((o.location.x-w,o.location.x+w,o.location.y-.1,o.location.y+.12,h))
        n2=int(700*amount);S_=np.array(S_)[q.integers(0,len(S_),n2)] if n2 else np.zeros((1,5));n2=len(S_);b=np.c_[q.uniform(S_[:,0],S_[:,1]),q.uniform(S_[:,2],S_[:,3]),S_[:,4]];l2=q.uniform(35,75,n2);g=np.round(q.uniform(0,6,n2));t2=fr[0]-80+g*23+q.normal(0,7,n2);p2=l2+q.uniform(60,200,n2);s2=q.uniform(.5,1.1,n2);r2=.0004+.0010*q.random(n2)**2;h2=q.uniform(-.02,.05,n2);p3=q.uniform(0,6.3,n2)
        def pos2(f):u=np.clip(np.mod(f-t2,p2)/l2,0,1);s=u*l2/30;return np.c_[b[:,0]+W[0]*s*s2+.03*np.sin(s*5+p3),b[:,1]+W[1]*s*s2+.02*np.sin(s*6+p3*2),b[:,2]+h2*np.sin(u*3.1)-.10*s*s-.06*s]
        def rad2(f):u=np.mod(f-t2,p2)/l2;return r2*_ss(0,.12,u)*_ss(1,.6,u)
        out.append(_track('雪沫_碑顶',pos2,rad2,fr,step,q,_powder_mat()))
    return out

def branch_shadow(start=(-.9,-.14,.60),end=(.35,-.14,.52),frames=None,dist=2.4,length=1.3,leaves=5,sway=1.,tree=False,seed=2104):
    """render script"""
    S=bpy.context.scene;fr=frames or (S.frame_start,S.frame_end);r=random.Random(seed);d=_sun();acc=_Acc();tips=[]
    q=Vector((0,0,0));ex=Vector((0,0,1)).cross(d).normalized();ez=d.cross(ex).normalized()
    def twig(p,a,L,R,lv):
        n=9;P=[Vector(p)];A=a
        for i in range(n):A+=r.gauss(0,.13)+(.05 if i%2 else -.05);P.append(P[-1]+(ex*math.cos(A)+ez*math.sin(A)+d*r.uniform(-.25,.25)).normalized()*L/n)
        V,F=_tube(np.array(P),R*np.linspace(1,.30,n+1)*(1+.14*np.sin(np.arange(n+1)*2.4)),6);acc.add(V,F);tips.append((P[-1],A,R*.35))
        if lv:
            for i in(2,4,5,7,8):
                if r.random()<.86:s=1 if i%2 else -1;twig(P[i],A*.6+a*.4+s*r.uniform(.6,1.05),L*r.uniform(.28,.50)*(1.1-i*.05),R*(1-.07*i)*.55,lv-1)
        for _ in range(3 if lv==0 else 1):acc.add(*_tube(np.array([P[-1],P[-1]+(ex*math.cos(A+r.gauss(0,.5))+ez*math.sin(A+r.gauss(0,.5)))*.012]),[R*.45,.0003],5))
    twig(-ex*length*.5,r.uniform(-.25,.05),length,.0085,2)
    for p,A,_ in r.sample(tips,min(leaves,len(tips))):
        V,F,c=_oak_leaf(r,.10);a=A+r.uniform(-1.2,.2);y=np.array(ex*math.cos(a)+ez*math.sin(a));x=np.array(ex*-math.sin(a)+ez*math.cos(a));z=np.array(d);t=r.uniform(-.9,.9);x,z=x*math.cos(t)+z*math.sin(t),z*math.cos(t)-x*math.sin(t);acc.add(np.array(p)+V[:,:1]*x+V[:,1:2]*y+V[:,2:]*z,F)
    o=acc.ob('枝影',[D.materials['树皮']]);A,B=Vector(start),Vector(end);o.rotation_mode='AXIS_ANGLE'
    for k in('visible_camera','visible_glossy','visible_diffuse','visible_transmission'):setattr(o,k,False)
    for f in range(fr[0],fr[1]+2,2):
        t=f/30;u=(f-fr[0])/max(1,fr[1]-fr[0]);g=.45+.55*max(0,noise.noise((t*.35,seed*.37,0))+.4);w=lambda s,h:noise.noise((t*h,s*5.7,seed*.11))
        o.location=A.lerp(B,u)-d*dist+(ex*w(1,.55)*.030+ez*w(2,.8)*.022)*g*sway;o.rotation_axis_angle=(w(3,.7)*.075*g*sway,*d);o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_axis_angle',frame=f)
    if tree:
        T=D.objects['橡树_主'];e=T.rotation_euler.copy()
        for f in range(fr[0],fr[1]+3,3):t=f/30;T.rotation_euler=(e.x+.0016*math.sin(t*1.7)+.0009*math.sin(t*3.1+1),e.y+.0014*math.sin(t*1.3+.6),e.z);T.keyframe_insert('rotation_euler',frame=f)
    return o
def snow_drop(frame,at,height=4.2,size=.05,seed=0,wind=(.35,.2)):
    """render script"""
    q=np.random.default_rng(2140+seed);n=620;gz=snow_z(*at);W=np.array(wind);big=q.random(n)<.10;rr=np.where(big,size*q.uniform(.07,.22,n),size*q.uniform(.008,.032,n));vt=np.where(big,q.uniform(5.,7.5,n),q.uniform(.9,3.4,n));o0=q.normal(0,1,(n,3))*size*np.array((.9,.6,.45));sp=q.normal(0,.10,(n,3))*np.where(big,.6,1.5)[:,None]
    z0=gz+height;T_=height/6*1.;dr=W*T_*.9
    def pos(f):
        t=max(0,(f-frame)/30);fall=vt**2/9.8*np.log(np.cosh(np.minimum(9.8*t/vt,30)));P=np.array((at[0]-dr[0],at[1]-dr[1],z0))+o0+sp*t*(1.5-.5*min(t,1));P[:,:2]+=W*(t*np.where(big,.55,1.15))[:,None];P[:,2]=np.maximum(z0+o0[:,2]-fall,gz+rr*.4);return P
    lt=q.uniform(26,62,n)
    def rad(f):t=f-frame;a=0. if t<0 else 1.;return rr*a*np.where(big,1,_ss(lt,lt*.55,np.full(n,float(t))))
    o=_track('枝头落雪_%d'%frame,pos,rad,(frame,frame+66),2,q,_powder_mat());o.visible_shadow=True;_hide(o,((bpy.context.scene.frame_start-1,True),(frame,False)));return o
def _oak_leaf(r,L=.11):
    """render script"""
    ns=41;v=np.linspace(0,1,ns);lob=.5+.5*np.cos(v*2*math.pi*4.3+math.pi);w=L*.34*np.sin(math.pi*np.clip(v*.96+.03,0,1)**.72)**.8*(.34+.66*lob**.6)*(.65+.5*v);w[0]=w[-1]=.0006;U=np.linspace(-1,1,9);c1,c2=r.uniform(.4,1.5),r.uniform(-.7,1.1);sk=r.uniform(-.25,.25);P=[]
    for i,(vi,wi) in enumerate(zip(v,w)):
        x=U*wi;y=vi*L+np.abs(U)**1.5*wi*.24;a=x/(L*.30)*c1;R=L*.30/max(c1,.05);z=R*(1-np.cos(a))+L*.18*c2*(vi-.4)**2+.0025*np.sin(U*4+vi*17)*np.abs(U)+sk*x*vi;P.append(np.stack([R*np.sin(a),y,z],-1))
    c=np.tile(.30+.35*np.abs(U),ns)+r.uniform(-.12,.25)+.12*np.repeat(np.sin(v*31),9)*0;c[np.arange(ns)*9+4]-=.22
    V=np.concatenate(P);F=_quads(9,ns);st,sf=_tube(np.array([(0,-L*.16,.004),(0,-L*.06,.001),(0,0,0),(0,L*.5,V[20*9+4,2]-.0006),(0,L*.9,V[36*9+4,2]-.0004)]),[.0013,.0010,.0010,.0007,.0003],5);return np.concatenate([V,st]),np.concatenate([F,sf+len(V)]),np.clip(np.r_[c,np.full(len(st),.05)],0,1)

def oak_leaves(spots,seed=2106,size=.105):
    """render script"""
    r=random.Random(seed);acc=_Acc()
    for x,y in spots:
        V,F,c=_oak_leaf(r,size*r.uniform(.72,1.15));a=r.uniform(0,6.3);t=r.uniform(-.28,.28);s=r.choice((1,1,-1));V=V*np.array((1,1,s));R=np.array(Matrix.Rotation(a,3,'Z')@Matrix.Rotation(t,3,'X')@Matrix.Rotation(r.uniform(-.3,.3),3,'Y'));V=V@R.T;V[:,0]+=x;V[:,1]+=y;z=snow_z(V[:,0],V[:,1]);V[:,2]+=float(np.quantile(z-V[:,2],.72));acc.add(V,F,0,c)
    m=_tinted('枯橡叶',[(0,(.045,.022,.010)),(.4,(.135,.062,.024)),(.75,(.24,.125,.050)),(1,(.32,.19,.085))],.55,trans=.18,bump=(160,.0012));return acc.ob('枯橡叶',[m])
def dirty_snow(center=(.64,-2.0),ring=(1.0,2.0),n=420,seed=2160):
    """render script"""
    q=np.random.default_rng(seed);a=q.uniform(0,6.2832,n);d=ring[0]+(ring[1]-ring[0])*q.random(n)**1.8;P=np.stack([center[0]+np.cos(a)*d,center[1]+np.sin(a)*d*1.35],-1)
    ok=~((P[:,0]>-.33)&(P[:,0]<3.75)&(P[:,1]>-3.72)&(P[:,1]<-.2))&~((np.abs(P[:,0])<.9)&(P[:,1]>-.25)&(P[:,1]<.25));P=P[ok];u=d[ok];R=.004+.022*q.random(len(P))**3.;z=snow_z(P[:,0],P[:,1]);acc=_Acc();oc=None
    I=np.array([(math.sin(t)*math.cos(p),math.sin(t)*math.sin(p),math.cos(t)) for t in np.linspace(.01,math.pi-.01,7) for p in np.arange(10)/10*2*math.pi]);F=_quads(10,7,True)
    for (x,y),zz,rr,dd in zip(P,z,R,u):
        s=q.uniform(0,50,3);nz=np.array([noise.noise(Vector(i*1.7)+Vector(s)) +.5*noise.noise(Vector(i*4.1)+Vector(s)) for i in I]);V=I*(1+.55*nz)[:,None]*rr*q.uniform(.7,1.3,3)*np.array((1,1,.75))+(x,y,zz+rr*.25);dt=np.clip(1.25-(dd-ring[0])/(ring[1]-ring[0])*1.1+q.normal(0,.25)+nz*.5-.35*I[:,2],0,1);acc.add(V,F,0,dt)
    m=_tinted('脏雪',[(0,(.80,.83,.88)),(.35,(.52,.49,.46)),(.7,(.17,.125,.09)),(1,(.07,.045,.03))],.65,bump=(260,.0025));return acc.ob('脏雪_疙瘩',[m])
def grass_folds(x=(-1.32,-.36),y=(-3.45,-.95),seed=2161):
    """render script"""
    r=random.Random(seed);nx=int((x[1]-x[0])/.011);ny=int((y[1]-y[0])/.011);u=np.linspace(0,1,nx);v=np.linspace(0,1,ny);U,V_=np.meshgrid(u,v);X=x[0]+(x[1]-x[0])*U;Y=y[0]+(y[1]-y[0])*V_
    X=X+.025*np.sin(Y*2.1+1)+.012*np.sin(Y*5.3)*(1-U);Y=Y+.03*np.sin(X*2.7+2)
    zs=snow_z(X.ravel(),Y.ravel()).reshape(X.shape);k=np.ones(15)/15
    for ax in(0,1):zs=np.apply_along_axis(lambda a:np.convolve(np.pad(a,7,mode='edge'),k,'valid'),ax,zs)
    h=np.zeros_like(X)
    for c0,sl,w,a,l0,l1 in((.24,.10,.020,.042,0,.72),(.47,-.13,.026,.055,.18,1),(.62,.22,.016,.030,.0,.45),(.80,.05,.022,.034,.45,1)):
        q=(V_-c0-sl*(U-.5)-.018*np.sin(U*7+c0*20))*(y[1]-y[0]);e=_ss(l0-.12,l0+.2,U)*_ss(l1+.12,l1-.2,U);s=q/w;h=np.maximum(h,a*e*np.exp(-np.abs(s+.35*np.sin(s))**1.7))
    edge=np.minimum(np.minimum(U,1-U)*(x[1]-x[0]),np.minimum(V_,1-V_)*(y[1]-y[0]));cr=np.hypot(U*(x[1]-x[0]),V_*(y[1]-y[0]));h=h+.055*_ss(.26,.0,cr)**1.5+.006*np.exp(-edge/.03)*(1+np.sin(Y*13+X*9))
    Z=zs+.012+h+.0015*np.sin(X*61)*np.sin(Y*57);o=_ob('假草皮_铺地',np.stack([X,Y,Z],-1).reshape(-1,3),_quads(nx,ny),[D.materials['人造草皮']]);md=o.modifiers.new('厚','SOLIDIFY');md.thickness=.008;md.offset=1

    q=np.random.default_rng(seed);n=42000;i=q.integers(0,nx*ny,n);P=np.stack([X.ravel()[i],Y.ravel()[i],Z.ravel()[i]+.008],-1)+np.c_[q.uniform(-.0055,.0055,(n,2)),np.zeros(n)];L=q.uniform(.006,.011,n);b=q.normal(0,.0045,(n,2));w=q.normal(0,1,(n,2));w=w/np.linalg.norm(w,axis=1,keepdims=True)*.0007
    T=np.stack([np.c_[P[:,:2]-w,P[:,2]-.001],np.c_[P[:,:2]+w,P[:,2]-.001],np.c_[P[:,:2]+b,P[:,2]+L]],1).reshape(-1,3);m=_tinted('假草_毛',[(0,(.012,.075,.028)),(1,(.035,.17,.06))],.35);g=_ob('假草皮_毛',T,np.arange(n*3).reshape(-1,3),[m],smooth=False,col=np.repeat(q.random(n),3))

    c=np.array([(r.uniform(*x),r.uniform(*y)) for _ in range(16)]);k=q.integers(0,16,5200);p=c[k]+q.normal(0,.075,(5200,2));p=p[(p[:,0]>x[0]+.04)&(p[:,0]<x[1]-.04)&(p[:,1]>y[0]+.05)&(p[:,1]<y[1]-.05)];ii=np.clip(((p[:,0]-x[0])/(x[1]-x[0])*(nx-1)).astype(int),0,nx-1);jj=np.clip(((p[:,1]-y[0])/(y[1]-y[0])*(ny-1)).astype(int),0,ny-1);R=.0008+.0065*q.random(len(p))**3.5;s=_grains('假草皮_雪',np.c_[p,Z[jj,ii]+.011],R,q)
    return [o,g,s]
def wreath_snow(name='花圈_主',depth=.010,seed=2162,n=5200):
    """render script"""
    o=D.objects[name];bpy.context.view_layer.update();bb=np.array([o.matrix_world@Vector(b) for b in o.bound_box]);q=np.random.default_rng(seed);M=o.matrix_world;I=M.inverted();d=(I.to_3x3()@Vector((0,0,-1))).normalized();P=[];z1=bb[:,2].max()+.1
    for _ in range(n):
        x,y=q.uniform(bb[:,0].min(),bb[:,0].max()),q.uniform(bb[:,1].min(),bb[:,1].max());h=o.ray_cast(I@Vector((x,y,z1)),d)
        if h[0]:
            p=M@h[1]
            if noise.noise(p*9+Vector((3,1,7)))+.35*noise.noise(p*31)>-.02:P.append(p)
    P=np.array(P)
    if not len(P):return None
    k=np.array([noise.noise(Vector(p)*9+Vector((3,1,7))) for p in P]);R=depth*(.25+1.1*np.clip(k+.15,0,.6)/.6)*q.uniform(.6,1.2,len(P));g=_grains('花圈_雪',P-(0,0,.001),R,q);md=g.modifiers.new('并','REMESH');md.mode='VOXEL';md.voxel_size=.0032;md.use_smooth_shade=True;g.parent=o;g.matrix_parent_inverse=o.matrix_world.inverted();return g
def _flag_image():
    im=D.images.get('国旗_小')
    if im:return im
    H,W=260,494;A=np.ones((H,W,4),np.float32);RED,WH,BL=(.40,.012,.022),(.80,.79,.75),(.012,.022,.10)
    for i in range(13):A[i*20:(i+1)*20,:,:3]=RED if i%2==0 else WH
    ch,cw=140,int(.76*260);A[:ch,:cw,:3]=BL;yy,xx=np.mgrid[0:H,0:W]
    for r in range(9):
        for c in range(6 if r%2==0 else 5):
            cx=cw/12*(1+2*c+(r%2));cy=ch/10*(r+1);dx,dy=xx-cx,yy-cy;a=np.arctan2(dx,-dy);R=np.hypot(dx,dy);s=np.mod(a+math.pi/5,2*math.pi/5)-math.pi/5;A[(R*np.cos(np.abs(s)-math.pi/5*0)<0)|(R<8.0*.382*math.cos(math.pi/5)/np.maximum(np.cos(math.pi/5-np.abs(s))*1.0,.05)*(1+1.62*np.clip(1-np.abs(s)/(math.pi/5),0,1)**1.25)),:3]=WH
    im=D.images.new('国旗_小',W,H,float_buffer=True,is_data=False);im.colorspace_settings.name='Linear Rec.709';im.pixels.foreach_set(A[::-1].ravel());im.pack();return im
def flag_marker(at=(-3.42,-.42),yaw=.25,seed=2163,frames=None,h=.74):
    """render script"""
    S=bpy.context.scene;fr=frames or (S.frame_start,S.frame_end);r=random.Random(seed);x,y=at;z=snow_z(x,y);br=D.materials['古铜'];wd,_=_mat('旗杆木',(.36,.21,.09),.45);acc=_Acc();c,s=math.cos(yaw),math.sin(yaw);RZ=np.array(((c,-s,0),(s,c,0),(0,0,1)))
    put=lambda V:np.asarray(V)@RZ.T+(x,y,z)
    V,F=_tube([(0,0,-.05),(0,0,.20),(0,0,.27)],[.007,.007,.0065],10);acc.add(put(V),F,0)
    a=np.linspace(0,2*math.pi,41);V,F=_tube(np.stack([.066*np.cos(a),np.zeros(41),.27+.066*np.sin(a)],-1),.0052,8);acc.add(put(V),F,0)
    k=10;pt=[((.060 if i%2==0 else .025)*math.sin(i*math.pi/5),(.060 if i%2==0 else .025)*math.cos(i*math.pi/5)) for i in range(k)];V=[(0,-.007,.27),(0,.005,.27)]+[(p,-.002,.27+q_) for p,q_ in pt]+[(p,.004,.27+q_) for p,q_ in pt];F=[(0,2+(i+1)%k,2+i) for i in range(k)]+[(1,12+i,12+(i+1)%k) for i in range(k)];acc.add(put(V),F,0);acc.add(put(V),[(2+i,2+(i+1)%k,12+(i+1)%k,12+i) for i in range(k)],0)
    V,F=_tube([(0,.012,.12),(0,.012,.235),(0,.012,.236),(0,.012,.12)],[.0085,.0085,.0062,.0062],12);acc.add(put(V),F,0);lean=.05
    P=np.array([(lean*q_*.6,.012+lean*q_*.3,.12+q_) for q_ in np.linspace(0,h,8)]);V,F=_tube(P,.0042,8);acc.add(put(V),F,1);V,F=_tube([P[-1],P[-1]+(0,0,.006),P[-1]+(0,0,.013),P[-1]+(0,0,.026)],[.0045,.0085,.0078,.0004],10);acc.add(put(V),F,2)
    gold,_=_mat('旗顶金漆',(.62,.40,.10),.3,Metallic=.8);o=acc.ob('国旗铜座',[br,wd,gold])

    fl,fh=.30*1.45,.30*.98;nu,nv=34,20;u=np.linspace(0,1,nu);v=np.linspace(0,1,nv);U,Vv=np.meshgrid(u,v);T=P[-1]-(0,0,.008)
    def cloth(f):
        t=f/30;g=.42+.30*noise.noise((t*.45,seed*.31,0));ph=t*4.2;w=.030*U**.8*np.sin(U*8.2-ph+Vv*1.3)+.016*U*np.sin(U*15-ph*1.5+Vv*2.6+1);dr=(1-g)*.80*U**1.25+.05*U*Vv;cx=np.cumsum(np.cos(np.gradient(dr*1.0,axis=1)*nu*.9),1)/nu;X=.004+fl*(cx-cx[:,:1])*(.80+.2*g);Y=w+.05*U*Vv*math.sin(t*.8);Z=-fh*Vv*(1-.06*U)-fl*dr*.62
        k=np.stack([X+(-.05*.6*fh)*Vv*.0,Y,Z],-1).reshape(-1,3)+T;return put(k).astype(np.float32).ravel()
    m=D.materials.get('国旗布')
    if not m:
        m,b=_mat('国旗布',(1,1,1),.75);nt=m.node_tree;L=nt.links;i=nt.nodes.new('ShaderNodeTexImage');i.image=_flag_image();t=nt.nodes.new('ShaderNodeBsdfTranslucent');X_=nt.nodes.new('ShaderNodeMixShader');X_.inputs[0].default_value=.4;L.new(i.outputs[0],b.inputs['Base Color']);L.new(i.outputs[0],t.inputs['Color']);L.new(b.outputs[0],X_.inputs[1]);L.new(t.outputs[0],X_.inputs[2]);L.new(X_.outputs[0],nt.nodes['Material Output'].inputs['Surface'])
    F=_quads(nu,nv);fo=_ob('国旗_布',cloth(fr[0]).reshape(-1,3),F,[m]);uv=fo.data.uv_layers.new(name='UV');q=np.stack([U,1-Vv],-1).reshape(-1,2);uv.data.foreach_set('uv',q[F.ravel()].astype(np.float32).ravel());st=3;fs=list(range(fr[0]-1,fr[1]+st+1,st))
    for i,f in enumerate(fs):k=fo.shape_key_add(name='k%d'%i,from_mix=False);k.data.foreach_set('co',cloth(f));k.interpolation='KEY_LINEAR'
    K=fo.data.shape_keys;K.use_relative=False;e=[k.frame for k in K.key_blocks]
    for f,t in((fs[0],e[0]),(fs[-1],e[-1])):K.eval_time=t;K.keyframe_insert('eval_time',frame=f)
    _interp(K,'LINEAR')
    q=np.random.default_rng(seed);a=q.uniform(0,6.3,260);d=np.abs(q.normal(0,.045,260));p=np.stack([x+np.cos(a)*d,y+np.sin(a)*d],-1);_grains('铜座_雪',np.c_[p,snow_z(p[:,0],p[:,1])],.003+.014*q.random(260)**2*np.exp(-d/.05),q);return [o,fo]
def graveside(leaves=((-.95,-3.95),(-1.55,-2.55),(-.62,-.72),(-1.9,-1.15),(-.15,-4.35),(-2.6,-3.35),(1.75,-4.2)),dirty=True,grass=False,wreath=True,flag=(-3.42,-.42)):
    """render script"""
    o=[]
    if grass:o+=grass_folds()
    if leaves:o.append(oak_leaves(leaves))
    if dirty:o.append(dirty_snow())
    if wreath:o.append(wreath_snow())
    if flag:o+=flag_marker(flag)
    return o
