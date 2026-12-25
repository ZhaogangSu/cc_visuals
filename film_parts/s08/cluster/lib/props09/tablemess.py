"""render script"""
import bpy,math,os,random,numpy as np
from mathutils import Matrix,Vector as V,noise
H=os.path.dirname(os.path.abspath(__file__));D=bpy.data;_N={};_Z=[0];pi=math.pi
def _root(n,loc,rot):
    e=D.objects.new('摆_'+n,None);e.empty_display_size=.02;bpy.context.scene.collection.objects.link(e);e.location=loc;e.rotation_euler=[math.radians(q) for q in((0,0,rot) if isinstance(rot,(int,float)) else rot)];return e
def _obj(n,vs,fs,m,parent=None,uv=None,smooth=True):
    k=D.meshes.new(n);k.from_pydata(np.asarray(vs,float).tolist(),[],[tuple(map(int,f)) for f in fs]);k.materials.append(m)
    if uv is not None:k.uv_layers.new(name='UV').data.foreach_set('uv',np.asarray(uv,'f4').ravel())
    if smooth:k.polygons.foreach_set('use_smooth',[True]*len(k.polygons))
    k.update();o=D.objects.new(n,k);bpy.context.scene.collection.objects.link(o);o.parent=parent;return o
def _join(L):
    vs=[];fs=[]
    for v,f in L:b=len(vs);vs+=[tuple(q) for q in v];fs+=[tuple(i+b for i in q) for q in f]
    return vs,fs
def _img(f,data=False):
    i=D.images.load(f'{H}/tex/tm_{f}.png',check_existing=True);i.colorspace_settings.name='Non-Color' if data else 'sRGB';return i
class _G:
    def __init__(s,name):
        s.m=D.materials.new(name)
        if not s.m.node_tree:s.m.use_nodes=True
        s.t=s.m.node_tree;s.b=s.t.nodes['Principled BSDF'].inputs;s.out=s.t.nodes['Material Output'].inputs
    def n(s,k,**a):
        q=s.t.nodes.new('ShaderNode'+k)
        for i,v in a.items():
            if i[0]=='_':setattr(q,i[1:],v)
            else:s.set(q.inputs[i.replace('_',' ')],v)
        return q
    def set(s,i,v):
        if isinstance(v,bpy.types.NodeSocket):s.t.links.new(v,i)
        else:i.default_value=v
    def tc(s,k='Object'):return s.n('TexCoord').outputs[k]
    def noise(s,sc,co=None,det=4,dist=0.):return s.n('TexNoise',Vector=co or s.tc(),Scale=sc,Detail=det,Distortion=dist).outputs[0]
    def ramp(s,x,a,b,c=0.,d=1.):
        q=s.n('MapRange',_interpolation_type='SMOOTHSTEP')
        for i,v in enumerate((x,a,b,c,d)):s.set(q.inputs[i],v)
        return q.outputs[0]
    def math(s,op,a,b=0.):
        q=s.n('Math',_operation=op);s.set(q.inputs[0],a);s.set(q.inputs[1],b);return q.outputs[0]
    def mix(s,f,a,b,mode='MIX'):
        q=s.n('Mix',_data_type='RGBA',_blend_type=mode);s.set(q.inputs[0],f)
        for i,v in((6,a),(7,b)):s.set(q.inputs[i],v if isinstance(v,bpy.types.NodeSocket) else (*v,1))
        return q.outputs[2]
    def bump(s,h,st,d,nrm=None):
        q=s.n('Bump',Strength=st,Distance=d,Height=h)
        if nrm:s.set(q.inputs['Normal'],nrm)
        return q.outputs[0]
def _cache(f):
    def g(*a):
        k='tm_'+f.__name__[3:]+''.join('_'+str(x) for x in a);return D.materials.get(k) or f(k,*a)
    return g
@_cache
def _m_纸巾(k,damp):
    g=_G(k);co=g.tc('UV');w=g.ramp(g.noise(3.1,co,5,.6),.60-.16*damp,.70-.12*damp);edge=g.math('MULTIPLY',g.ramp(g.noise(3.1,co,5,.6),.55-.16*damp,.61-.16*damp),g.math('SUBTRACT',1.,w))
    c=g.mix(w,(.63,.605,.56),(.40,.375,.33));c=g.mix(g.math('MULTIPLY',edge,.35),c,(.38,.30,.21));tl=g.mix(w,(.70,.63,.52),(.80,.70,.55))
    dot=g.n('TexVoronoi',Vector=co,Scale=95.,Randomness=.12).outputs[0];h=g.math('ADD',g.math('MULTIPLY',g.ramp(dot,.12,.42),.7),g.noise(330,co,3));n=g.bump(h,.45,.0003)
    a=g.n('BsdfDiffuse',Color=c,Normal=n).outputs[0];b=g.n('BsdfTranslucent',Color=tl,Normal=n).outputs[0];s=g.n('MixShader');g.set(s.inputs[0],g.ramp(w,0.,1.,.42,.58));g.set(s.inputs[1],a);g.set(s.inputs[2],b)
    q=g.n('MixShader');g.set(q.inputs[0],g.math('MULTIPLY',w,.05));g.set(q.inputs[1],s.outputs[0]);g.set(q.inputs[2],g.n('BsdfGlossy',Roughness=.42,Normal=n).outputs[0]);g.set(g.out[0],q.outputs[0]);return g.m
@_cache
def _m_膜(k,tex,sat,val,rough,inner,thin):
    g=_G(k);uv=g.tc('UV');t=g.n('TexImage',_image=_img(tex),Vector=uv,);c=g.n('HueSaturation',Color=t.outputs[0],Saturation=sat,Value=val).outputs[0];bf=g.n('NewGeometry').outputs['Backfacing'];c=g.mix(bf,c,inner);g.set(g.b['Base Color'],c)
    f=g.noise(9,uv,7,1.6);r=g.math('ABSOLUTE',g.math('SUBTRACT',f,.5));cr=g.ramp(r,.0,.035,1.,0.);v=g.n('TexVoronoi',Vector=uv,Scale=17.,_feature='DISTANCE_TO_EDGE').outputs[0];cr=g.math('MAXIMUM',cr,g.ramp(v,0.,.05,.7,0.))
    g.set(g.b['Roughness'],g.ramp(g.noise(5,uv,5),.3,.7,rough-.07,rough+.13));g.set(g.b['Normal'],g.bump(cr,.55,.0006,g.bump(g.noise(60,uv,4),.25,.0004)));g.set(g.b['Metallic'],g.math('MULTIPLY',bf,.55*(not thin)));g.b['Specular IOR Level'].default_value=.38
    if thin:g.b['Transmission Weight'].default_value=0;s=g.n('MixShader',Fac=.18);g.set(s.inputs[1],g.t.nodes['Principled BSDF'].outputs[0]);g.set(s.inputs[2],g.n('BsdfTranslucent',Color=c).outputs[0]);g.set(g.out[0],s.outputs[0])
    return g.m
@_cache
def _m_物(k,r_,g_,b_,rough,metal,worn):
    g=_G(k);c=(r_,g_,b_);n=g.noise(140,None,5,.8);w=g.ramp(g.noise(320,None,3),.60,.70,0.,worn);c=g.mix(g.ramp(n,.35,.7),tuple(x*.72 for x in c),c);g.set(g.b['Base Color'],g.mix(w,c,tuple(min(1,x*.5+.16) for x in(r_,g_,b_))))
    g.set(g.b['Roughness'],g.ramp(g.noise(90,None,4,1.5),.3,.7,max(.05,rough-.10),rough+.14));g.b['Metallic'].default_value=metal;g.b['Specular IOR Level'].default_value=.35;g.set(g.b['Normal'],g.bump(g.noise(900,None,3),.18,.0002));return g.m
@_cache
def _m_织(k,r_,g_,b_):
    g=_G(k);uv=g.tc('UV');mp=g.n('Mapping',Vector=uv);mp.inputs['Scale'].default_value=(90,6,1);w=g.n('TexWave',Vector=mp.outputs[0],Scale=1.,Distortion=.6,_bands_direction='DIAGONAL').outputs[1];c=(r_,g_,b_)
    g.set(g.b['Base Color'],g.mix(g.math('MULTIPLY',w,g.noise(70)),tuple(x*.45 for x in c),tuple(x*1.6 for x in c)));g.b['Roughness'].default_value=.92;g.b['Sheen Weight'].default_value=.25;g.b['Specular IOR Level'].default_value=.2;g.set(g.b['Normal'],g.bump(w,.7,.0004));return g.m
@_cache
def _m_辣片(k):
    g=_G(k);n=g.noise(220,None,5);c=g.mix(g.ramp(n,.35,.65),(.13,.025,.008),(.33,.075,.018));g.set(g.b['Base Color'],g.mix(g.ramp(g.noise(700,None,2),.66,.72),c,(.30,.02,.005)));g.set(g.b['Roughness'],g.ramp(g.noise(120),.35,.65,.30,.62));g.set(g.b['Normal'],g.bump(n,.7,.0008));g.b['Subsurface Weight'].default_value=.15;g.b['Subsurface Radius'].default_value=(.002,.0006,.0002);return g.m
@_cache
def _m_糖(k):
    g=_G(k);g.b['Base Color'].default_value=(.74,.71,.65,1);g.b['Roughness'].default_value=.34;g.b['Subsurface Weight'].default_value=.6;g.b['Subsurface Radius'].default_value=(.0008,)*3;return g.m
@_cache
def _m_屑(k,r_,g_,b_):
    g=_G(k);rnd=g.n('NewGeometry').outputs['Random Per Island'];g.set(g.b['Base Color'],g.mix(rnd,(r_*.35,g_*.35,b_*.35),(r_,g_,b_)));g.b['Roughness'].default_value=.85;return g.m
@_cache
def _m_纸(k,tex):
    g=_G(k);uv=g.tc('UV');c=g.n('TexImage',_image=_img(tex),Vector=uv).outputs[0];g.set(g.b['Base Color'],c);g.b['Roughness'].default_value=.86;g.b['Specular IOR Level'].default_value=.25;g.set(g.b['Normal'],g.bump(g.noise(260,uv,4),.22,.0003));s=g.n('MixShader',Fac=.15);g.set(s.inputs[1],g.t.nodes['Principled BSDF'].outputs[0]);g.set(s.inputs[2],g.n('BsdfTranslucent',Color=c).outputs[0]);g.set(g.out[0],s.outputs[0]);return g.m
@_cache
def _m_印(k,tex,op,rough):
    g=_G(k);t=g.n('TexImage',_image=_img(tex),Vector=g.tc('UV'),_extension='CLIP');g.set(g.b['Base Color'],t.outputs[0]);g.set(g.b['Alpha'],g.math('MULTIPLY',t.outputs[1],op));g.b['Roughness'].default_value=rough;g.b['Specular IOR Level'].default_value=.3;return g.m

def _sheet(key,n,m,parent,tube=False,uvs=(1,1)):
    if not _N:
        z=np.load(H+'/tablemess_mesh.npz');_N.update({k:z[k] for k in z.files})
    A=_N[key];ny,nx=A.shape[:2];kk='tm_网_'+key+m.name;me=D.meshes.get(kk)
    if not me:
        c=nx if tube else nx-1;I,J=np.meshgrid(np.arange(c),np.arange(ny-1));I,J=I.ravel(),J.ravel();q=np.stack([I,(I+1),(I+1),I],1);r=np.stack([J,J,J+1,J+1],1);uv=np.stack([q/(nx if tube else nx-1)*uvs[0],r/(ny-1)*uvs[1]],2)
        o=_obj(n,A.reshape(-1,3),r*nx+q%nx,m,parent,uv);o.data.name=kk;return o
    o=D.objects.new(n,me);bpy.context.scene.collection.objects.link(o);o.parent=parent;return o
def tissue(loc=(0,0,0),rot=0,kind=1,damp=.55):e=_root('纸巾团',loc,rot);_sheet(f'tissue{kind}','纸巾团',_m_纸巾(damp),e);return e
def candy(loc=(0,0,0),rot=0,kind=1,flavor=1):e=_root('糖纸',loc,rot);_sheet(f'candy{kind}','糖纸',_m_膜(f'candy{flavor}',.72,.62,.52,(.42,.39,.33),True),e);return e
def _strip(L,w,h,seed):
    n,q=26,8;vs=[];S=seed*3.3
    for i in range(n+1):
        u=i/n;t=.9*noise.noise(V((u*1.6,S,0)));c=V((L*(u-.5),.010*noise.noise(V((u*1.8,S,5))),0));end=min(1,min(u,1-u)*9+.45)
        for j in range(q):a=2*pi*j/q;y,z=w/2*max(-1,min(1,1.25*math.cos(a)))*end,h/2*max(-1,min(1,1.3*math.sin(a)))*end;k=1+.22*noise.noise(V((u*14,j*.9,S)));vs.append((c.x,c.y+(y*math.cos(t)-z*math.sin(t))*k,(y*math.sin(t)+z*math.cos(t))*k+.0025*math.sin(u*5+S)))
    fs=[(i*q+j,i*q+(j+1)%q,(i+1)*q+(j+1)%q,(i+1)*q+j) for i in range(n) for j in range(q)]+[tuple(range(q))[::-1],tuple(range(n*q,n*q+q))];return _drop(vs),fs
def _drop(vs,z=0):m=min(v[2] for v in vs);return [(v[0],v[1],v[2]-m+z) for v in vs]
def latiao_bag(loc=(0,0,0),rot=0,kind=1,sticks=2):
    e=_root('辣片空袋',loc,rot);o=_sheet(f'bag{kind}','辣片空袋',_m_膜('bag',.72,.60,.42,(.36,.345,.32),False),e,True);y=max(c[1] for c in o.bound_box)
    for i in range(sticks):q=_obj('辣片',*_strip(.052+.013*i,.0105,.0036,i+kind*5),_m_辣片(),e);q.location=(-.022+.046*i,y+.018+.016*i,0);q.rotation_euler.z=.5+1.35*i+kind
    return e

def _lathe(prof,n=48,sq=0.):
    vs=[]
    for r,z in prof:
        for i in range(n):a=2*pi*i/n;c,s=math.cos(a),math.sin(a);k=1/(abs(c)**8+abs(s)**8)**(1/8)*sq+1-sq if sq else 1;vs.append((r*k*c,r*k*s,z))
    return vs,[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(len(prof)-1) for i in range(n)]
def lipstick(loc=(0,0,0),rot=0,stand=False,cap=True):
    e=_root('口红',loc,rot);b=_root('口红身',(0,0,0),0);b.parent=e;blk=_m_物(.030,.026,.025,.46,0.,.5);gd=_m_物(.36,.27,.16,.40,.9,.35);R=.0092
    _obj('口红座',*_lathe([(0,0),(R-.0008,0),(R,.0008),(R,.0280),(R-.0006,.0288),(.0070,.0290)],64,.8),blk,b);_obj('口红环',*_lathe([(.0074,.0285),(.0078,.0290),(.0078,.0420),(.0074,.0425),(.0066,.0425),(.0064,.0370)],64),gd,b)
    vs,fs=_lathe([(.0060,.0370)]+[(.0060,.0425+.0013*i) for i in range(13)]+[(.0060*math.cos(t),.0594+.0016*math.sin(t)) for t in np.linspace(.2,pi/2,6)],48)
    vs=[(x,y,z if z<.043 else min(z,.0535+.62*x+.0009*noise.noise(V((x*260,y*260,3)))-.0016*math.exp(-((y-.002)/.0018)**2-((x-.004)/.003)**2))) for x,y,z in vs];_obj('膏体',vs,fs,_m_物(.24,.045,.050,.44,0.,.12),b)
    if not stand:b.rotation_euler=(0,pi/2,0);b.location=(-.030,0,R)
    if cap:c=_obj('口红盖',*_lathe([(.0078,0),(.0092,0),(.0092,.0325),(.0084,.0335),(0,.0336)][::-1]+[(.0078,0),(.0078,.031),(0,.031)],64,.8),blk,e);c.rotation_euler=(pi/2,0,.7);c.location=(.012,.034,R)
    return e
def _tube(P,r,n=8,uvlen=1.,cyc=False,rf=None):
    P=[V(p) for p in P];m=len(P);T=[(P[(i+1)%m]-P[i-1] if cyc else P[min(i+1,m-1)]-P[max(i-1,0)]).normalized() for i in range(m)];N=T[0].cross(V((.13,.2,1))).normalized();vs=[]
    for i in range(m):
        N=(N-T[i]*N.dot(T[i])).normalized();B=T[i].cross(N)
        for j in range(n):a=2*pi*j/n;q=r*(rf(i,j) if rf else 1);vs.append(P[i]+N*math.cos(a)*q+B*math.sin(a)*q)
    fs=[(i*n+j,((i+1)%m)*n+j,((i+1)%m)*n+(j+1)%n,i*n+(j+1)%n) for i in range(m if cyc else m-1) for j in range(n)];uv=[c for i in range(m if cyc else m-1) for j in range(n) for c in((i/m,j/n),((i+1)/m,j/n),((i+1)/m,(j+1)/n),(i/m,(j+1)/n))]
    if not cyc:fs+=[tuple(range(n)),tuple(range((m-1)*n,m*n))[::-1]];uv+=[(0,0)]*(2*n)
    return vs,fs,uv
def _lay(Q,r,closed=False,z0=None,base=None):
    Q=np.asarray(Q,float);m=len(Q);L=np.linalg.norm(np.diff(Q,axis=0),axis=1).mean();z=np.full(m,r);w=int(9*r/L)+3;pre=np.zeros((0,3)) if base is None else base
    for i in range(m):
        S=[(Q[:max(0,i-w)],z[:max(0,i-w)])]+([(pre[:,:2],pre[:,2])] if len(pre) else [])
        if closed and i>m-w:S[0]=(Q[w:max(w,i-w)],z[w:max(w,i-w)])
        for A,zz in S:
            if len(A):
                d=np.linalg.norm(A-Q[i],axis=1);k=d<2.05*r
                if k.any():z[i]=max(z[i],(zz[k]+np.sqrt((2.08*r)**2-d[k]**2)).max())
    k=max(2,int(7*r/L));y=z.copy()
    for i in range(m):
        for j in range(max(0,i-2*k),min(m,i+2*k+1)):t=abs(i-j)/(2*k);y[j]=max(y[j],r+(z[i]-r)*(1-t*t*(3-2*t)))
    return np.column_stack([Q,y])
def _smooth(P,step):
    P=np.asarray(P,float);P=np.vstack([2*P[0]-P[1],P,2*P[-1]-P[-2]]);C=[]
    for i in range(1,len(P)-2):
        for t in np.linspace(0,1,24,endpoint=False):a,b,c,d=P[i-1:i+3];C.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    C=np.array(C+[P[-2]]);s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))];u=np.linspace(0,s[-1],int(s[-1]/step)+2);return np.column_stack([np.interp(u,s,C[:,k]) for k in range(C.shape[1])])
def _hair(rd,R):
    a=rd.uniform(0,6.28);c=V((math.cos(a),math.sin(a),0))*R;t=a+rd.uniform(.6,2.4);p=V((c.x,c.y,0));P=[]
    for i in range(26):t+=rd.uniform(-.25,.32);p=p+V((math.cos(t),math.sin(t),0))*.0032;P.append((p.x,p.y,.0004+max(0,.0032*(1-i/7))))
    return _tube(P,.000045,3)[:2]
def hair_tie(loc=(0,0,0),rot=0,kind=1,seed=1):
    e=_root('发圈',loc,rot);rd=random.Random(seed*7+kind);R,r,m=.0205,.0019,150;P=[]
    for i in range(m):
        a=2*pi*i/m
        if kind==1:q=R*(1+.10*math.cos(2*a+.6)+.05*math.sin(3*a));P.append((q*math.cos(a),q*math.sin(a)*.9,r+.0009*max(0,math.sin(a*2+1))))
        else:P.append((.024*math.sin(a),.0145*math.sin(2*a)*(1+.2*math.sin(a)),r+(2.15*r*math.exp(-((a-pi)/.30)**2))))
    v,f,u=_tube(P,r,10,cyc=True,rf=lambda i,j:1+.10*math.sin(i*1.26+j*1.257)+(.16 if 0<=i<5 else 0));m_=_m_织(.020,.019,.021) if kind==1 else _m_织(.12,.045,.05);_obj('发圈',_drop(v),f,m_,e,u)
    _obj('掉的头发',*_join([_hair(rd,R*.95) for _ in range(4)]),_m_物(.018,.011,.008,.5,0.,0.),e);return e
def earphones(loc=(0,0,0),rot=0,seed=1):
    e=_root('耳机',loc,rot);rd=random.Random(seed*31);U=rd.uniform;r=.00115;c=_m_物(.36,.345,.31,.55,0.,.3);P=[]
    for i in range(15):a=1.1+i*2*pi/6.2;q=.042+.012*math.sin(i*1.9+seed)+U(-.006,.006);P.append((q*1.25*math.cos(a)+.004*i-.03,q*.85*math.sin(a)+U(-.004,.004)))
    d=math.atan2(P[-1][1]-P[-2][1],P[-1][0]-P[-2][0]);x,y=P[-1]
    for i in range(5):d+=U(-.55,.35);x+=.026*math.cos(d);y+=.026*math.sin(d);P.append((x,y))
    A=_lay(_smooth(P,.0028),r);S=V(P[-1]);out=[(A,r)];ends=[]
    for s in(1,-1):
        d2=d+s*.35;q=[tuple(S)];p=S.copy()
        for i in range(6):d2+=s*(.30 if i<2 else -.36)+U(-.25,.25);p=p+V((math.cos(d2),math.sin(d2)))*.020;q.append(tuple(p))
        B=_lay(_smooth(q,.0026),r*.8,base=np.vstack([o[0] for o in out])[:-9] if s==1 else np.vstack([A[:-9],out[1][0][12:]]));out.append((B,r*.8));ends.append((B[-1],d2))
    _obj('耳机线',*_join([_tube(q,w,7)[:2] for q,w in out]),c,e)
    k=_obj('分线扣',*_lathe([(0,0),(.0014,0),(.0021,.0010),(.0021,.0125),(.0014,.0135),(0,.0135)],24),c,e);k.rotation_euler=(0,pi/2,d);k.location=(S.x-.007*math.cos(d),S.y-.007*math.sin(d),.0021)
    tip=_m_物(.045,.043,.042,.62,0.,.1)
    for (p,a),s in zip(ends,(1,-1)):
        b=_root('耳塞',(p[0]+.004*math.cos(a),p[1]+.004*math.sin(a),0),0);b.parent=e;b.rotation_euler.z=a
        w=_obj('耳塞杆',*_lathe([(0,0),(.0016,0),(.0022,.002),(.0024,.013),(.0020,.0145),(0,.015)],24),c,b);w.rotation_euler=(0,pi/2,0);w.location=(-.004,0,.0026)
        h=_obj('耳塞头',*_lathe([(0,-.0046),(.0034,-.0042),(.0056,-.0024),(.0060,0),(.0053,.0028),(.0036,.0052),(.0025,.0060),(.0025,.0085)],40),c,b);h.rotation_euler=(pi/2*s*.92,0,0);h.location=(.0115,0,.0061)
        q=_obj('硅胶套',*_lathe([(.0022,.0062),(.0040,.0060),(.0058,.0066),(.0060,.0080),(.0050,.0110),(.0034,.0126),(.0022,.0126),(.0020,.0100)],40),tip,b);q.rotation_euler=h.rotation_euler;q.location=h.location
    a=math.atan2(P[0][1]-P[1][1],P[0][0]-P[1][0]);j=_obj('插头',*_lathe([(0,0),(.0014,0),(.0024,.003),(.0027,.005),(.0027,.017),(.0020,.0178),(0,.0178)],28),c,e);j.rotation_euler=(0,pi/2,a);j.location=(P[0][0],P[0][1],.0027)
    j=_obj('插头铁',*_lathe([(.00175,0),(.00175,.0098),(.0011,.0104),(.0016,.0122),(.0004,.0142),(0,.0142)],24),_m_物(.40,.37,.31,.35,1.,.2),e);j.rotation_euler=(0,pi/2,a);j.location=(P[0][0]+.0175*math.cos(a),P[0][1]+.0175*math.sin(a),.0027);return e
def note(loc=(0,0,0),rot=0,kind=1):
    e=_root('便签',loc,rot);n=44;w=.076;vs=[];S=kind*4.7
    for j in range(n+1):
        for i in range(n+1):
            x,y=(i/n-.5)*w,(j/n-.5)*w;u=max(0,(.012-y+.25*x*(1 if kind==1 else -1))/w);z=.0002+.034*u**2.2+.0011*max(0,noise.noise(V((x*38,y*38,S))))*min(1,u*3+.25);cr=abs(x*.8+y*.5-.008*(3-2*kind));z+=.0013*math.exp(-(cr/.0022)**2);vs.append((x,y,z))
    f=[(j*(n+1)+i,j*(n+1)+i+1,(j+1)*(n+1)+i+1,(j+1)*(n+1)+i) for j in range(n) for i in range(n)];uv=[c for j in range(n) for i in range(n) for c in((i/n,j/n),((i+1)/n,j/n),((i+1)/n,(j+1)/n),(i/n,(j+1)/n))];_obj('便签',vs,f,_m_纸(f'note{kind}'),e,uv);return e

def _decal(n,loc,rot,w,m):
    _Z[0]+=1;e=_root(n,loc,rot);o=_obj(n,[(-w/2,-w/2,0),(w/2,-w/2,0),(w/2,w/2,0),(-w/2,w/2,0)],[(0,1,2,3)],m,e,[(0,0),(1,0),(1,1),(0,1)],False);o.location.z=.00012+.00003*(_Z[0]%16);o.visible_shadow=False;return e
def coffee_ring(loc=(0,0,0),rot=0,kind=1,d=.066,op=.85):return _decal('咖啡圈',loc,rot,d/.80,_m_印(f'ring{kind}',op,.42))
def prints(loc=(0,0,0),rot=0,w=.09,op=.30):return _decal('指印',loc,rot,w,_m_印('prints',op,.62))
def oil(loc=(0,0,0),rot=0,w=.09,op=.8):return _decal('红油',loc,rot,w,_m_印('oil',op,.22))
def dried(loc=(0,0,0),rot=0,w=.08,op=.7):return _decal('糖水印',loc,rot,w,_m_印('dried',op,.38))
_CUBE=np.array([(x,y,z) for z in(-1,1) for x,y in((-1,-1),(1,-1),(1,1),(-1,1))],float)*.5;_CF=np.array([(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
def _grains(n,g,heap,tail,far,size,blob):
    k=g.random(n);a=g.uniform(0,2*pi,n);r=np.abs(g.normal(0,heap,n))**1.0;X=np.column_stack([r*np.cos(a)*1.25,r*np.sin(a)]);h=np.maximum(0,.20*heap*(1.5-r/heap)*(.7 if blob else 1))*g.random(n)**.6
    t=(k>.56)&(k<=.94);q=g.exponential(tail*.42,n);X[t]=np.column_stack([q,.35*q**2/tail+g.normal(0,1,n)*(.0022+.16*q)])[t];h[t]=0;s=k>.94;X[s]=(g.normal(0,far,(n,2)))[s];h[s]=0
    S=np.clip(size*(.62+.35*g.pareto(3.2,n)),size*.55,size*(4.2 if blob else 1.9));Rz=g.uniform(0,2*pi,n);T=g.uniform(-.5,.5,(n,2))*(h>0)[:,None];sh=g.uniform(.65,1.2,(n,3))*(np.array([1,.8,.55]) if blob else 1);C=_CUBE[None]*(S[:,None]*sh)[:,None,:]
    if blob:C=C*(1+g.uniform(-.38,.25,(n,8,1)))
    c,s_=np.cos(Rz),np.sin(Rz);C[...,2]+=C[...,0]*T[:,:1]+C[...,1]*T[:,1:];x=C[...,0]*c[:,None]-C[...,1]*s_[:,None];C[...,1]=C[...,0]*s_[:,None]+C[...,1]*c[:,None];C[...,0]=x;C[...,2]+=h[:,None]-C[...,2].min(1,keepdims=True);C[...,:2]+=X[:,None];return C.reshape(-1,3),(_CF[None]+np.arange(n)[:,None,None]*8).reshape(-1,4)
def sugar(loc=(0,0,0),rot=0,seed=1,n=1500):e=_root('糖粒',loc,rot);_obj('糖粒',*_grains(n,np.random.default_rng(seed),.0062,.036,.030,.00042,False),_m_糖(),e,None,False);return e
def crumbs(loc=(0,0,0),rot=0,seed=1,n=420,kind='辣'):e=_root('碎屑',loc,rot);_obj('碎屑',*_grains(n,np.random.default_rng(seed+50),.0085,.045,.034,.00062,True),_m_屑(*((.36,.07,.018) if kind=='辣' else (.46,.29,.12))),e,None,False);return e

def cluster(loc=(0,0,0),rot=0,parts=('纸巾','糖纸','袋','口红','发圈','耳机','便签','印','碎')):
    e=_root('零碎一窝',loc,rot);L=[]
    def a(k,f,x,y,r,z=0,**q):
        if k in parts:o=f((x,y,z),r,**q);o.parent=e;L.append(o)
    a('印',coffee_ring,-.075,-.030,20,kind=1);a('印',coffee_ring,-.045,-.052,140,kind=2);a('印',coffee_ring,.135,-.105,250,kind=3);a('印',oil,.105,.030,10);a('印',prints,.030,-.110,-30);a('印',prints,-.150,-.105,40,w=.08);a('印',dried,.004,-.043,0,w=.07)
    a('袋',latiao_bag,.140,.090,155,kind=1);a('纸巾',tissue,-.155,.085,30,kind=2);a('纸巾',tissue,-.075,.105,200,kind=1,damp=.8);a('纸巾',tissue,-.165,-.045,80,kind=5);a('便签',note,.020,.072,-14,kind=1);a('糖纸',candy,.045,-.040,35,kind=1);a('糖纸',candy,-.025,-.115,110,kind=3,flavor=2);a('糖纸',candy,.200,-.030,70,kind=2)
    a('口红',lipstick,.095,-.085,-25);a('发圈',hair_tie,-.100,.015,0,kind=1);a('发圈',hair_tie,.170,-.120,40,kind=2);a('耳机',earphones,-.092,-.073,90,seed=2);a('碎',sugar,-.004,-.047,116);a('碎',crumbs,.081,.027,174);a('碎',crumbs,-.178,-.155,28,seed=3,n=260,kind='饼');return e
def check(root):
    """render script"""
    bpy.context.view_layer.update();iv=root.matrix_world.translation.z;R=[]
    for o in root.children_recursive:
        if o.type=='MESH':R.append((o.name,len(o.data.polygons),round((min((o.matrix_world@v.co).z for v in o.data.vertices)-iv)*1000,2)))
    return R
